"""Mục đích: Từ nhãn người của mẫu gộp (hoặc mẫu A cũ), ước lượng cho cả dữ liệu tỷ lệ spam, không phải tiếng Việt, từng loại "liên quan", có nhãn chiều 2, kèm khoảng tin cậy; và đo precision, recall của luật gắn cờ spam và luật tiếng Việt (src/processing/flags.py) (docs/3-gan-nhan/dac-ta.md mục 9; docs/4-mo-hinh/dac-ta-spam.md mục 3; Công việc 11). Thêm chế độ so luật với nhãn Gemini (số tạm, không phải nhãn người); cập nhật lần cuối: 2026-12-04.

Chạy từ gốc repo, sau `python -m src.labeling.check_sheet gop`:
    python -m src.labeling.estimate                     # mặc định mẫu gộp, ghi uoc_luong.json
    python -m src.labeling.estimate --mau mau_a.jsonl   # dùng mẫu A cũ
    python -m src.labeling.estimate --gemini data/labels/gemini/<file>.csv   # so luật với Gemini

Nhãn spam thật = mục đích có `quang_cao` (bộ nhãn chốt gộp lừa đảo, cờ bạc vào đây). Luật nói spam = cờ `is_spam`
lúc lấy mẫu (ghi trong mau_gop.jsonl hoặc mau_a.jsonl). Không dùng accuracy: spam hiếm.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

from . import final_labels as FL
from .sheet import RA, VAO
from .weighted_metrics import bootstrap_ci, cluster_resamples, prf, recall_lower_bound, stratum_weights

Z95 = 1.96
SO_LAN_BOOTSTRAP = 2000
SEED = 20261120


def doc_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(d) for d in f if d.strip()]


def ghep(mau: list[dict], nhan: list[dict]) -> list[dict]:
    """Dòng mẫu (gộp hoặc A) có nhãn chuẩn, kèm các đại lượng 0/1 cần ước lượng."""
    theo_id = {x["comment_id"]: x for x in nhan}
    ra = []
    for r in mau:
        x = theo_id.get(r["comment_id"])
        if x is None:
            continue
        ra.append({**r, "spam": FL.SPAM_PURPOSE in x["muc_dich"], "ngoai_ngu": not x["tieng_viet"],
                   "lien_quan": x["lien_quan"], "co_nhan_chieu_2": bool(x["noi_ve"]),
                   "luat_spam": bool(r["is_spam"]), "luat_ngoai_ngu": r["is_vietnamese"] is False})
    return ra


def ty_le(dong: list[dict], cot: str, tong_the: dict[str, int]) -> dict:
    """p̂ = Σ W_h p̂_h, phương sai có hiệu chỉnh tổng thể hữu hạn (đặc tả mục 3). Tầng có p̂_h bằng 0 hay 1, hay
    dưới 5 ca, thì khoảng tin cậy lấy bằng bootstrap trong tầng (theo cụm video), không dùng công thức xấp xỉ."""
    N = sum(tong_the.values())
    p_hat = var = 0.0
    can_bootstrap = False
    theo_tang = {}
    for t, N_h in tong_the.items():
        ds = [r[cot] for r in dong if r["tang"] == t]
        n_h = len(ds)
        if not n_h:
            continue
        p_h = sum(ds) / n_h
        W = N_h / N
        p_hat += W * p_h
        var += W ** 2 * p_h * (1 - p_h) / n_h * (1 - n_h / N_h if N_h else 0)
        can_bootstrap |= p_h in (0.0, 1.0) or sum(ds) < 5
        theo_tang[t] = {"n_h": n_h, "N_h": N_h, "so_ca": sum(ds), "ty_le": p_h}
    if can_bootstrap:
        tang = [r["tang"] for r in dong]
        gia_tri = np.array([r[cot] for r in dong], dtype=float)
        rut = [float(np.sum(w * gia_tri[i]) / np.sum(w))
               for i, w in cluster_resamples(tang, tong_the, [r["video_id"] for r in dong], SO_LAN_BOOTSTRAP, SEED)]
        ktc, cach = [float(np.percentile(rut, 2.5)), float(np.percentile(rut, 97.5))], "bootstrap phân tầng theo video"
    else:
        nua = Z95 * math.sqrt(var)
        ktc, cach = [max(0.0, p_hat - nua), min(1.0, p_hat + nua)], "công thức phân tầng"
    return {"uoc_luong": p_hat, "ktc95": ktc, "cach_tinh_ktc": cach, "so_binh_luan_uoc_luong": p_hat * N,
            "so_binh_luan_ktc95": [ktc[0] * N, ktc[1] * N], "theo_tang": theo_tang}


def do_luat(dong: list[dict], that: str, luat: str, tong_the: dict[str, int]) -> dict:
    """Precision, recall của một luật gắn cờ, quy về cả dữ liệu bằng trọng số tầng; kèm cận recall xấu nhất."""
    y = [int(r[that]) for r in dong]
    yhat = [int(r[luat]) for r in dong]
    tang = [r["tang"] for r in dong]
    return {"tren_mau": prf(y, yhat),
            "quy_ve_ca_du_lieu": prf(y, yhat, stratum_weights(tang, tong_the)),
            "ktc95": bootstrap_ci(y, yhat, tang, tong_the, clusters=[r["video_id"] for r in dong],
                                  n_boot=SO_LAN_BOOTSTRAP, seed=SEED),
            "recall_can_duoi": recall_lower_bound(y, yhat, tang, tong_the)}


def uoc_luong(mau: list[dict], nhan: list[dict], *, ten_mau: str = "mau_gop") -> dict:
    tong_the = {}
    for r in mau:
        tong_the[r["tang"]] = r["N_h"]
    dong = ghep(mau, nhan)
    if not dong:
        raise SystemExit("Chưa có bình luận mẫu nào có nhãn chuẩn. Chạy python -m src.labeling.check_sheet gop trước.")
    for t in FL.RELEVANCE:
        for r in dong:
            r[f"lq_{t}"] = r["lien_quan"] == t
    return {
        "ten_mau": ten_mau, "so_binh_luan_mau": len(mau), "so_co_nhan": len(dong),
        "chua_du_nhan": len(dong) < len(mau),
        "ty_le": {"spam": ty_le(dong, "spam", tong_the), "khong_phai_tieng_viet": ty_le(dong, "ngoai_ngu", tong_the),
                  "co_nhan_chieu_2": ty_le(dong, "co_nhan_chieu_2", tong_the),
                  **{f"lien_quan_{t}": ty_le(dong, f"lq_{t}", tong_the) for t in FL.RELEVANCE}},
        "luat_spam": do_luat(dong, "spam", "luat_spam", tong_the),
        "luat_tieng_viet": do_luat(dong, "ngoai_ngu", "luat_ngoai_ngu", tong_the),
        "ghi_chu": ["Spam thật = muc_dich có quang_cao; luật = is_spam của src/processing/flags.py lúc lấy mẫu.",
                    "Tầng không thấy ca dương nào vẫn có thể có: xem recall_can_duoi và khoảng tin cậy rộng."],
    }


def co_luat(vao: Path, can: set[str]) -> dict[str, dict]:
    """Cờ của luật tầng 2 (is_spam, is_vietnamese) cho các comment_id cần, đọc từ file tiền xử lý."""
    ra = {}
    with open(vao, encoding="utf-8") as f:
        for d in f:
            if d.strip():
                r = json.loads(d)
                if r.get("comment_id") in can:
                    ra[r["comment_id"]] = {"is_spam": bool(r.get("is_spam")), "is_vietnamese": r.get("is_vietnamese")}
    return ra


def vi_du(dong: list[dict], that: str, luat: str, so: int = 10) -> dict:
    """comment_id để duyệt tay: luật gắn mà Gemini không gán, và Gemini gán mà luật bỏ sót (bốc cố định theo seed)."""
    rng = np.random.default_rng(SEED)
    lay = {"luat_co_gemini_khong": [r["comment_id"] for r in dong if r[luat] and not r[that]],
           "gemini_co_luat_khong": [r["comment_id"] for r in dong if r[that] and not r[luat]]}
    return {k: sorted(rng.choice(v, size=min(so, len(v)), replace=False).tolist()) if v else [] for k, v in lay.items()}


def so_voi_gemini(gemini: list[dict], luat: dict[str, dict], bo: dict | None = None) -> dict:
    """Precision, recall, F1 của luật spam và luật tiếng Việt khi coi nhãn Gemini là đúng.

    Đây là SỐ TẠM: Gemini cũng sai, nên số này chỉ cho biết luật và Gemini lệch nhau bao nhiêu. Mọi dòng một tầng,
    trọng số bằng nhau; khoảng tin cậy rút lại theo video. Bình luận không có trong file tiền xử lý thì bỏ."""
    dong = [{**g, "luat_spam": luat[g["comment_id"]]["is_spam"],
             "luat_ngoai_ngu": luat[g["comment_id"]]["is_vietnamese"] is False, "tang": "gemini"}
            for g in gemini if g["comment_id"] in luat]
    if not dong:
        raise SystemExit("Không bình luận nào trong file Gemini khớp comment_id của file tiền xử lý.")
    tong_the = {"gemini": len(dong)}

    def do(that, l):
        y, yhat = [int(r[that]) for r in dong], [int(r[l]) for r in dong]
        return {"so_that": sum(y), "so_luat_gan": sum(yhat), "so_ca_hai": sum(a and b for a, b in zip(y, yhat)),
                **prf(y, yhat), "ktc95": bootstrap_ci(y, yhat, [r["tang"] for r in dong], tong_the,
                                                      clusters=[r["video_id"] for r in dong],
                                                      n_boot=SO_LAN_BOOTSTRAP, seed=SEED),
                "vi_du_duyet_tay": vi_du(dong, that, l)}

    return {"LUU_Y": "So với nhãn Gemini, KHÔNG phải nhãn người: số liệu minh họa, không dùng để quyết giữ hay đổi luật.",
            "so_dong_gemini": len(gemini), "so_khop_tien_xu_ly": len(dong), "so_video": len({r["video_id"] for r in dong}),
            "dong_bo_qua": dict(bo or {}),
            "luat_spam": do("spam", "luat_spam"), "luat_tieng_viet": do("ngoai_ngu", "luat_ngoai_ngu")}


def ghi_json(p: Path, kq: dict) -> None:
    tam = p.with_suffix(p.suffix + ".tmp")
    tam.write_text(json.dumps(kq, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tam.replace(p)


def _tim_mau(ten: str | None, ra: Path | None = None) -> tuple[Path, str]:
    """Tìm file mẫu: mặc định mau_gop.jsonl, fallback mau_a.jsonl."""
    thu_muc = ra or RA
    if ten:
        p = thu_muc / ten if not Path(ten).is_absolute() else Path(ten)
        if not p.exists():
            raise SystemExit(f"Không tìm thấy file mẫu: {p}")
        return p, p.stem
    for n in ("mau_gop.jsonl", "mau_a.jsonl"):
        if (thu_muc / n).exists():
            return thu_muc / n, Path(n).stem
    raise SystemExit(f"Không tìm thấy mau_gop.jsonl hay mau_a.jsonl trong {thu_muc}.")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Ước lượng từ nhãn mẫu gộp (hoặc mẫu A) và đo luật gắn cờ")
    p.add_argument("--mau", type=str, default=None,
                   help="file mẫu (.jsonl): mặc định mau_gop.jsonl, fallback mau_a.jsonl")
    p.add_argument("--ra", type=Path, default=None)
    p.add_argument("--gemini", type=Path, default=None, help="file nhãn Gemini (CSV/xlsx dạng phiếu): so luật với Gemini")
    p.add_argument("--vao", type=Path, default=VAO, help="file tiền xử lý (cờ của luật)")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.gemini:
        from .gemini_labels import doc_gemini

        gemini, bo = doc_gemini(a.gemini)
        kq = so_voi_gemini(gemini, co_luat(a.vao, {g["comment_id"] for g in gemini}), bo)
        ghi_json(a.ra or RA / "luat_vs_gemini.json", kq)
        print(json.dumps({k: kq[k] for k in ("LUU_Y", "so_dong_gemini", "so_khop_tien_xu_ly", "dong_bo_qua")} |
                         {t: {m: kq[t][m] for m in ("so_that", "so_luat_gan", "so_ca_hai", "precision", "recall", "f1")}
                          for t in ("luat_spam", "luat_tieng_viet")}, ensure_ascii=False, indent=2))
        return
    mau_path, ten_mau = _tim_mau(a.mau)
    kq = uoc_luong(doc_jsonl(mau_path), doc_jsonl(RA / "nhan_binh_luan.jsonl"), ten_mau=ten_mau)
    ra = a.ra or RA / f"uoc_luong_{ten_mau}.json"
    ghi_json(ra, kq)
    print(json.dumps({k: kq[k] for k in ("ten_mau", "so_binh_luan_mau", "so_co_nhan")} |
                     {"spam": kq["ty_le"]["spam"]["uoc_luong"],
                      "precision_luat_spam": kq["luat_spam"]["quy_ve_ca_du_lieu"]["precision"],
                      "recall_luat_spam": kq["luat_spam"]["quy_ve_ca_du_lieu"]["recall"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
