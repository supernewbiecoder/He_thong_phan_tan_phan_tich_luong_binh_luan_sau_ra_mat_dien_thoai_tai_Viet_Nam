"""Mục đích: So luật gắn cờ spam (src/processing/flags.py) với mô hình ML theo đặc tả (docs/4-mo-hinh/dac-ta-spam.md mục 4): học trên nhãn Gemini của video train, chọn mô hình bằng cross-validation chia nhóm theo video, chấm MỘT lần trên nhãn người thuộc video test; cập nhật lần cuối: 2026-12-04.

Chạy từ gốc repo (cần data/processed/comments.jsonl, data/labels/split.json):
    python -m src.models.spam.train --gemini data/labels/gemini/<file>.csv

Ghi data/labels/spam_ml_eval.json và mô hình artifacts/spam/spam-ml.joblib (không vào git).
- Chia theo video bằng data/labels/split.json (Công việc 7). Dòng Gemini thuộc video test bị bỏ, không học.
- Spam hiếm: chưa đủ MIN_SPAM ca spam Gemini trong video train thì dừng, không huấn luyện.
- Ngoài phần chấm trên nhãn người, ghi thêm so sánh luật và mô hình trên phần cross-validation, coi nhãn Gemini là
  đúng: đó là số liệu minh họa, không dùng để quyết giữ hay đổi luật.
- Nhãn người: mẫu gộp (mau_gop.jsonl, mặc định) hoặc mẫu A cũ (mau_a.jsonl) + nhan_binh_luan.jsonl (sau
  check_sheet gop), chỉ lấy video test. Dưới MIN_SPAM ca spam thật thì không so mô hình với luật, chỉ báo luật.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from src.labeling.estimate import _tim_mau, co_luat, doc_jsonl, ghep, ghi_json
from src.labeling.sheet import RA, VAO
from src.labeling.weighted_metrics import average_precision, bootstrap_ci, mcnemar_exact, prf, stratum_weights

from .model import SEED, build_candidates, scores

GOC = Path(__file__).resolve().parents[3]
SPLIT = RA / "split.json"
MO_HINH = GOC / "artifacts" / "spam" / "spam-ml.joblib"
KET_QUA = RA / "spam_ml_eval.json"
MIN_SPAM = 20
BETA = 0.5            # F0,5: ưu tiên precision (gắn nhầm một bình luận thật là mất một lời khen chê thật)


def video_test(split: Path | None = None) -> tuple[set[str], str]:
    split = split or SPLIT
    if not split.exists():
        raise SystemExit(f"Chưa có {split}. Chạy python -m src.models.split trước (Công việc 7).")
    raw = split.read_bytes()
    return set(json.loads(raw)["test_video_ids"]), f"{split.name} (sha256 {hashlib.sha256(raw).hexdigest()[:12]})"


def doc_chu(vao: Path, can: set[str]) -> dict[str, str]:
    chu = {}
    with open(vao, encoding="utf-8") as f:
        for d in f:
            if d.strip():
                r = json.loads(d)
                if r.get("comment_id") in can:
                    chu[r["comment_id"]] = r.get("text_clean") or ""
    return chu


def nguong_tot(y, diem, w=None, cong=None) -> float:
    """Ngưỡng cho F0,5 (có trọng số) cao nhất; hòa thì lấy ngưỡng cao hơn. `cong`: chỉ dòng luật cũng gắn cờ mới được
    đoán spam (cách kết hợp luật và mô hình). Tính một lượt trên điểm đã sắp xếp, chạy được với hàng trăm nghìn dòng."""
    y, diem = np.asarray(y, dtype=bool), np.asarray(diem, dtype=float)
    w = np.ones(len(y)) if w is None else np.asarray(w, dtype=float)
    mo = np.ones(len(y), dtype=bool) if cong is None else np.asarray(cong, dtype=bool)
    tong_that = float(w[y].sum())
    s, yy, ww = diem[mo], y[mo], w[mo]
    if not len(s) or tong_that == 0:
        return float(diem.max()) if len(diem) else 0.0
    thu_tu = np.argsort(-s, kind="mergesort")
    s, yy, ww = s[thu_tu], yy[thu_tu], ww[thu_tu]
    tp, tat_ca = np.cumsum(ww * yy), np.cumsum(ww)
    cuoi = np.r_[s[1:] != s[:-1], True]          # dòng cùng điểm tính chung một ngưỡng
    p, r = tp[cuoi] / tat_ca[cuoi], tp[cuoi] / tong_that
    mau = BETA ** 2 * p + r
    f = np.where(mau > 0, (1 + BETA ** 2) * p * r / np.where(mau > 0, mau, 1), 0.0)
    return float(s[cuoi][int(np.argmax(f))])      # argmax lấy vị trí đầu = ngưỡng cao nhất khi hòa


def mo_ta(y, du_doan, tang, tong_the, video) -> dict:
    return {"tren_mau": prf(y, du_doan), "quy_ve_ca_du_lieu": prf(y, du_doan, stratum_weights(tang, tong_the)),
            "ktc95": bootstrap_ci(y, du_doan, tang, tong_the, clusters=video, n_boot=2000, seed=SEED)}


def cham_nhan_nguoi(mo_hinh, nguong_ml: float, nguong_kh: float, test_v: set[str], vao: Path,
                    mau_ten: str | None = None) -> dict:
    """Chấm luật, mô hình, kết hợp trên nhãn người thuộc video test. Chưa đủ nhãn thì ghi lý do."""
    try:
        mau_path, ten = _tim_mau(mau_ten, ra=RA)
    except SystemExit:
        return {"trang_thai": "chua_co_nhan_nguoi",
                "ly_do": "Chưa có mau_gop.jsonl hay mau_a.jsonl (chạy python -m src.labeling.human_sample)."}
    if not (RA / "nhan_binh_luan.jsonl").exists():
        return {"trang_thai": "chua_co_nhan_nguoi",
                "ly_do": "Chưa có nhan_binh_luan.jsonl (chạy python -m src.labeling.check_sheet gop)."}
    mau = doc_jsonl(mau_path)
    tong_the = {r["tang"]: r["N_h"] for r in mau}
    test = [r for r in ghep(mau, doc_jsonl(RA / "nhan_binh_luan.jsonl")) if r["video_id"] in test_v]
    yt = np.array([int(r["spam"]) for r in test])
    kq = {"ten_mau": ten, "so_mau_co_nhan_trong_video_test": len(test), "so_spam_that": int(yt.sum())}
    if yt.sum() < MIN_SPAM:
        return {**kq, "trang_thai": "khong_du_spam_de_so",
                "ly_do": f"Dưới {MIN_SPAM} bình luận spam thật trong video test: chỉ báo luật "
                         "(python -m src.labeling.estimate), không so mô hình với luật."}
    chu = doc_chu(vao, {r["comment_id"] for r in test})
    tang, video = [r["tang"] for r in test], [r["video_id"] for r in test]
    luat = np.array([int(r["luat_spam"]) for r in test])
    diem = scores(mo_hinh, [chu.get(r["comment_id"], "") for r in test])
    ml = (diem >= nguong_ml).astype(int)
    kh = ((diem >= nguong_kh) & luat.astype(bool)).astype(int)
    return {**kq, "trang_thai": "da_cham",
            "luat_flags": mo_ta(yt, luat, tang, tong_the, video), "ml": mo_ta(yt, ml, tang, tong_the, video),
            "ket_hop_luat_va_ml": mo_ta(yt, kh, tang, tong_the, video),
            "mcnemar_luat_vs_ml": mcnemar_exact(yt, luat, ml), "mcnemar_luat_vs_ket_hop": mcnemar_exact(yt, luat, kh),
            "ghi_chu": "quy_ve_ca_du_lieu dùng trọng số tầng N_h/n_h của mẫu A; McNemar tính trên mẫu, không trọng số."}


def chay(gemini: Path, vao: Path = VAO, mau_ten: str | None = None) -> dict:
    from sklearn.base import clone
    from sklearn.model_selection import StratifiedGroupKFold

    from src.labeling.gemini_labels import doc_gemini

    dong, bo = doc_gemini(gemini)
    test_v, cach_chia = video_test()
    train = [r for r in dong if r["video_id"] not in test_v]
    bo = dict(bo) | {"thuoc_video_test": len(dong) - len(train)}
    chu = doc_chu(vao, {r["comment_id"] for r in train})
    bo["khong_co_trong_tien_xu_ly"] = sum(r["comment_id"] not in chu for r in train)
    train = [r for r in train if r["comment_id"] in chu]
    co_cua_luat = co_luat(vao, {r["comment_id"] for r in train})
    y = np.array([int(r["spam"]) for r in train])
    if y.sum() < MIN_SPAM:
        raise SystemExit(f"Chỉ có {int(y.sum())} bình luận spam (nhãn Gemini) trong video train, cần ít nhất "
                         f"{MIN_SPAM}. Chưa huấn luyện; báo cáo luật bằng python -m src.labeling.estimate.")
    X = [chu[r["comment_id"]] for r in train]
    video = [r["video_id"] for r in train]
    luat = np.array([int(co_cua_luat[r["comment_id"]]["is_spam"]) for r in train])

    cv = StratifiedGroupKFold(n_splits=max(2, min(5, int(y.sum()))), shuffle=True, random_state=SEED)
    phan = list(cv.split(X, y, groups=video))
    chon = {}
    for ten, mo_hinh in build_candidates().items():
        diem = np.zeros(len(y))
        for tr, te in phan:
            m = clone(mo_hinh).fit([X[i] for i in tr], y[tr])
            diem[te] = scores(m, [X[i] for i in te])
        chon[ten] = {"ap_cv": average_precision(y, diem), "diem": diem}
        print(f"  {ten}: AP (cross-validation, so với Gemini) = {chon[ten]['ap_cv']:.4f}", flush=True)
    ten_tot = max(chon, key=lambda k: chon[k]["ap_cv"] or -1)
    diem_cv = chon[ten_tot]["diem"]
    nguong_ml = nguong_tot(y, diem_cv)
    nguong_kh = nguong_tot(y, diem_cv, cong=luat.astype(bool))
    ml_cv = (diem_cv >= nguong_ml).astype(int)
    kh_cv = ((diem_cv >= nguong_kh) & luat.astype(bool)).astype(int)
    mo_hinh = clone(build_candidates()[ten_tot]).fit(X, y)

    import joblib

    MO_HINH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": mo_hinh, "threshold": nguong_ml, "hybrid_threshold": nguong_kh, "name": ten_tot}, MO_HINH)
    tang_cv = ["cv"] * len(y)

    def cv_mo_ta(du_doan):
        return {**prf(y, du_doan), "ktc95": bootstrap_ci(y, du_doan, tang_cv, {"cv": len(y)}, clusters=video,
                                                          n_boot=1000, seed=SEED)}

    kq = {
        "nguon_nhan_hoc": {"file": gemini.name, "sha256": hashlib.sha256(gemini.read_bytes()).hexdigest(),
                           "so_dong_hop_le": len(dong), "dong_bo_qua": bo},
        "cach_chia_train_test": cach_chia, "so_train": len(train), "so_spam_gemini_train": int(y.sum()),
        "so_video_train": len(set(video)),
        "chon_mo_hinh_cv": {k: v["ap_cv"] for k, v in chon.items()}, "mo_hinh_chon": ten_tot,
        "nguong_ml": nguong_ml, "nguong_ket_hop": nguong_kh,
        "cv_so_voi_gemini": {
            "LUU_Y": "Coi nhãn Gemini là đúng, dự đoán ngoài phần học của cross-validation: số liệu minh họa.",
            "luat_flags": cv_mo_ta(luat), "ml": cv_mo_ta(ml_cv), "ket_hop_luat_va_ml": cv_mo_ta(kh_cv),
            "mcnemar_luat_vs_ml": mcnemar_exact(y, luat, ml_cv)},
        "cham_nhan_nguoi_video_test": cham_nhan_nguoi(mo_hinh, nguong_ml, nguong_kh, test_v, vao, mau_ten),
        "mo_hinh_file": MO_HINH.relative_to(GOC).as_posix(),
    }
    ghi_json(KET_QUA, kq)
    return kq


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Học mô hình spam trên nhãn Gemini, so với luật gắn cờ")
    p.add_argument("--gemini", type=Path, required=True, help="file nhãn Gemini dạng phiếu (CSV hoặc .xlsx)")
    p.add_argument("--vao", type=Path, default=VAO, help="file tiền xử lý")
    p.add_argument("--mau", type=str, default=None,
                   help="file mẫu người gán (.jsonl): mặc định mau_gop.jsonl, fallback mau_a.jsonl")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    kq = chay(a.gemini, a.vao, a.mau)
    cv = kq["cv_so_voi_gemini"]
    print(json.dumps({k: kq[k] for k in ("mo_hinh_chon", "so_train", "so_spam_gemini_train", "cach_chia_train_test")}
                     | {f"cv_{k}": {m: cv[k][m] for m in ("precision", "recall", "f1")}
                        for k in ("luat_flags", "ml", "ket_hop_luat_va_ml")}
                     | {"nhan_nguoi": kq["cham_nhan_nguoi_video_test"].get("trang_thai")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
