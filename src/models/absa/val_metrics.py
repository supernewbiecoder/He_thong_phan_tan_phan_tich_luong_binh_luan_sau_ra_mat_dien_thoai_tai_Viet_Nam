"""Mục đích: Bộ chấm validation của mô hình ABSA đa nhiệm (BERT, TF-IDF đa đầu ra, luật mốc): điểm từng nhãn chiều 2,
thái độ, khoảng tin cậy bootstrap theo video và phân tích lỗi, dùng trong src/models/absa/train.py để chọn epoch, ngưỡng
và so sánh trên phần validation (nhãn LLM, số liệu minh họa). Chuyển nguyên từ src/models/evaluate.py của nhánh
xhquan/absa-bert khi gộp ngày 05/12, vì src/models/evaluate.py là khung chấm chung trên tập test người gán
(docs/4-mo-hinh/dac-ta.md mục 5). Không dùng file này để chấm tập test; cập nhật lần cuối: 2026-12-05."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

import numpy as np

from src.models.absa import (
    ASPECTS,
    ATTITUDES,
    ATTITUDE_TO_IDX,
    DIM2_LABELS,
    DIM2_TO_IDX,
    KC_PAIRS,
    KC_TO_IDX,
    NAMES,
    PURPOSES,
    RELEVANCE,
    RELEVANCE_TO_IDX,
)
from src.models.absa.data import ma_hoa_nhan

# Giữ nguyên giá trị của nhánh gốc để val_eval.json của artifacts đã huấn luyện vẫn khớp. Trùng chữ với eval-1.0
# của src/models/evaluate.py nhưng là bộ chấm khác (chờ người viết đặt tên riêng).
EVAL_VERSION = "eval-1.0"

_PHU_DINH_RE = re.compile(
    r"(?<!\w)(?:không|ko|k|chẳng|chả|chưa|không hề|chẳng hề|đâu có|hết|đỡ|bớt)(?!\w)",
    re.IGNORECASE,
)
_SO_SANH_RE = re.compile(
    r"(?<!\w)(?:hơn|thua|ăn đứt|vượt trội|kém hơn|tốt hơn|ngon hơn|trâu hơn|mượt hơn|rẻ hơn|đắt hơn|ngang)(?!\w)",
    re.IGNORECASE,
)
_KHEN_MIA_RE = re.compile(
    r"(?<!\w)(?:tuyệt vời|đỉnh cao|xuất sắc|quá đỉnh|siêu phẩm|ông hoàng|chúa tể)(?!\w)",
    re.IGNORECASE,
)


def kc_sang_khia_canh(kc_bin: np.ndarray) -> np.ndarray:
    """Từ ma trận `(N, 56)` cặp `(aspect, attitude)` suy ra ma trận `(N, 14)` có nhắc nhãn chiều 2 hay không."""
    n = kc_bin.shape[0]
    ra = kc_bin.reshape(n, len(DIM2_LABELS), len(ATTITUDES))
    return (ra.sum(axis=2) > 0).astype(np.int32)


def prf_co_trong_so(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    weights: np.ndarray | None = None,
) -> dict[str, float]:
    """Tính precision, recall, F1 có trọng số trên mảng nhị phân 1D (hoặc đã làm phẳng)."""
    yt = y_true.astype(np.float64).ravel()
    yp = y_pred.astype(np.float64).ravel()
    w = np.ones_like(yt) if weights is None else np.broadcast_to(weights, y_true.shape).astype(np.float64).ravel()

    tp = float(np.sum(w * yt * yp))
    fp = float(np.sum(w * (1.0 - yt) * yp))
    fn = float(np.sum(w * yt * (1.0 - yp)))
    support = float(np.sum(w * yt))
    support_tho = int(np.sum(yt > 0.5))

    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2.0 * p * r / (p + r) if (p + r) > 0 else 0.0
    return {
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
        "support": support_tho,
        "weighted_support": round(support, 2),
    }


def cham_chieu_2(
    aspect_true: np.ndarray,
    aspect_pred: np.ndarray,
    weights: np.ndarray | None = None,
) -> dict:
    """Chấm nhận diện nhãn chiều 2 (11 khía cạnh chính và toàn bộ 14 nhãn chiều 2)."""
    tung_nhan: dict[str, dict] = {}
    for j, nhan in enumerate(DIM2_LABELS):
        tung_nhan[nhan] = {
            "ten": NAMES.get(nhan, nhan),
            "la_khia_canh": nhan in ASPECTS,
            **prf_co_trong_so(aspect_true[:, j], aspect_pred[:, j], weights),
        }

    idx_11 = [DIM2_TO_IDX[a] for a in ASPECTS]
    w_mat_11 = None if weights is None else weights[:, None]
    micro_11 = prf_co_trong_so(aspect_true[:, idx_11], aspect_pred[:, idx_11], w_mat_11)
    micro_14 = prf_co_trong_so(aspect_true, aspect_pred, None if weights is None else weights[:, None])

    f1_11 = [tung_nhan[a]["f1"] for a in ASPECTS]
    f1_11_co_mau = [tung_nhan[a]["f1"] for a in ASPECTS if tung_nhan[a]["support"] > 0]
    f1_14 = [tung_nhan[a]["f1"] for a in DIM2_LABELS]
    f1_14_co_mau = [tung_nhan[a]["f1"] for a in DIM2_LABELS if tung_nhan[a]["support"] > 0]

    return {
        "micro_11_khia_canh": micro_11,
        "macro_f1_11_khia_canh": round(float(np.mean(f1_11)), 4),
        "macro_f1_11_co_mau": round(float(np.mean(f1_11_co_mau)), 4) if f1_11_co_mau else 0.0,
        "micro_14_nhan": micro_14,
        "macro_f1_14_nhan": round(float(np.mean(f1_14)), 4),
        "macro_f1_14_co_mau": round(float(np.mean(f1_14_co_mau)), 4) if f1_14_co_mau else 0.0,
        "tung_nhan": tung_nhan,
    }


def cham_thai_do(
    kc_true: np.ndarray,
    kc_pred: np.ndarray,
    weights: np.ndarray | None = None,
) -> dict:
    """Chấm thái độ trên 56 cặp `(nhãn chiều 2, thái độ)` và trên các cặp có nhắc nhãn chiều 2."""
    n = kc_true.shape[0]
    gt_3d = kc_true.reshape(n, len(DIM2_LABELS), len(ATTITUDES))
    pr_3d = kc_pred.reshape(n, len(DIM2_LABELS), len(ATTITUDES))
    w_2d = None if weights is None else np.repeat(weights[:, None], len(DIM2_LABELS), axis=1)

    # 1. Điểm theo từng lớp thái độ trên toàn không gian (bình luận × nhãn chiều 2)
    theo_lop_toan_cuc: dict[str, dict] = {}
    for k, td in enumerate(ATTITUDES):
        theo_lop_toan_cuc[td] = prf_co_trong_so(gt_3d[:, :, k], pr_3d[:, :, k], w_2d)

    # 2. Điểm thái độ khi cả đáp án và mô hình cùng nhận ra nhãn chiều 2 đó
    cung_nhac = (gt_3d.sum(axis=2) > 0) & (pr_3d.sum(axis=2) > 0)
    theo_lop_khi_trung: dict[str, dict] = {}
    ma_tran_nham_lan = np.zeros((len(ATTITUDES), len(ATTITUDES)), dtype=int)
    if np.any(cung_nhac):
        gt_sub = gt_3d[cung_nhac]
        pr_sub = pr_3d[cung_nhac]
        w_sub = None if w_2d is None else w_2d[cung_nhac]
        for k, td in enumerate(ATTITUDES):
            theo_lop_khi_trung[td] = prf_co_trong_so(gt_sub[:, k], pr_sub[:, k], w_sub)
        # Ma trận nhầm lẫn trên các cặp đơn thái độ ở cả hai phía
        don = (gt_sub.sum(axis=1) == 1) & (pr_sub.sum(axis=1) == 1)
        if np.any(don):
            gt_cls = np.argmax(gt_sub[don], axis=1)
            pr_cls = np.argmax(pr_sub[don], axis=1)
            for g, p in zip(gt_cls, pr_cls):
                ma_tran_nham_lan[int(g), int(p)] += 1
    else:
        for td in ATTITUDES:
            theo_lop_khi_trung[td] = prf_co_trong_so(np.zeros(0), np.zeros(0))

    # 3. Điểm gộp toàn bộ 56 đầu ra (nhãn chiều 2 × thái độ) và riêng 44 đầu ra của 11 khía cạnh
    idx_44 = [KC_TO_IDX[(a, t)] for a in ASPECTS for t in ATTITUDES]
    micro_56 = prf_co_trong_so(kc_true, kc_pred, None if weights is None else weights[:, None])
    micro_44 = prf_co_trong_so(kc_true[:, idx_44], kc_pred[:, idx_44], None if weights is None else weights[:, None])
    tung_cap = {
        f"{a}__{t}": prf_co_trong_so(kc_true[:, KC_TO_IDX[(a, t)]], kc_pred[:, KC_TO_IDX[(a, t)]], weights)
        for a, t in KC_PAIRS
    }
    f1_44_co_mau = [tung_cap[f"{a}__{t}"]["f1"] for a in ASPECTS for t in ATTITUDES if tung_cap[f"{a}__{t}"]["support"] > 0]
    f1_td_toan_cuc = [theo_lop_toan_cuc[t]["f1"] for t in ATTITUDES if theo_lop_toan_cuc[t]["support"] > 0]
    f1_td_khi_trung = [theo_lop_khi_trung[t]["f1"] for t in ATTITUDES if theo_lop_khi_trung[t]["support"] > 0]

    return {
        "joint_44_khia_canh_thai_do": {
            **micro_44,
            "macro_f1_co_mau": round(float(np.mean(f1_44_co_mau)), 4) if f1_44_co_mau else 0.0,
        },
        "joint_56_cap": micro_56,
        "theo_thai_do_toan_cuc": theo_lop_toan_cuc,
        "macro_f1_thai_do_toan_cuc": round(float(np.mean(f1_td_toan_cuc)), 4) if f1_td_toan_cuc else 0.0,
        "so_cap_cung_nhac_chieu_2": int(np.sum(cung_nhac)),
        "theo_thai_do_khi_trung_chieu_2": theo_lop_khi_trung,
        "macro_f1_thai_do_khi_trung": round(float(np.mean(f1_td_khi_trung)), 4) if f1_td_khi_trung else 0.0,
        "thu_tu_ma_tran_nham_lan": list(ATTITUDES),
        "ma_tran_nham_lan_don_nhan": ma_tran_nham_lan.tolist(),
    }


def bootstrap_theo_video(
    kc_true: np.ndarray,
    kc_pred: np.ndarray,
    video_ids: list[str],
    weights: np.ndarray | None = None,
    so_lan: int = 1000,
    seed: int = 42,
) -> dict:
    """Tính khoảng tin cậy 95% bằng cách rút lại theo cụm `video_id` (vector hóa theo tổng từng cụm video)."""
    if so_lan <= 0 or len(video_ids) == 0:
        return {}
    videos_duy_nhat, chi_so_cum = np.unique(video_ids, return_inverse=True)
    so_cum = len(videos_duy_nhat)
    if so_cum < 2:
        return {}

    yt_kc = kc_true.astype(np.float64)
    yp_kc = kc_pred.astype(np.float64)
    yt_asp = kc_sang_khia_canh(kc_true).astype(np.float64)
    yp_asp = kc_sang_khia_canh(kc_pred).astype(np.float64)
    w = np.ones((len(video_ids), 1), dtype=np.float64) if weights is None else weights.astype(np.float64)[:, None]

    idx_11 = [DIM2_TO_IDX[a] for a in ASPECTS]
    idx_44 = [KC_TO_IDX[(a, t)] for a in ASPECTS for t in ATTITUDES]

    def _gop_theo_cum(arr: np.ndarray) -> np.ndarray:
        ra = np.zeros((so_cum, arr.shape[1]), dtype=np.float64)
        np.add.at(ra, chi_so_cum, arr)
        return ra

    tp_asp = _gop_theo_cum(w * yt_asp[:, idx_11] * yp_asp[:, idx_11])
    fp_asp = _gop_theo_cum(w * (1.0 - yt_asp[:, idx_11]) * yp_asp[:, idx_11])
    fn_asp = _gop_theo_cum(w * yt_asp[:, idx_11] * (1.0 - yp_asp[:, idx_11]))

    tp_j44 = _gop_theo_cum(w * yt_kc[:, idx_44] * yp_kc[:, idx_44])
    fp_j44 = _gop_theo_cum(w * (1.0 - yt_kc[:, idx_44]) * yp_kc[:, idx_44])
    fn_j44 = _gop_theo_cum(w * yt_kc[:, idx_44] * (1.0 - yp_kc[:, idx_44]))

    rng = np.random.default_rng(seed)
    mau_micro_asp = np.empty(so_lan, dtype=np.float64)
    mau_macro_asp = np.empty(so_lan, dtype=np.float64)
    mau_micro_j44 = np.empty(so_lan, dtype=np.float64)

    for b in range(so_lan):
        chon = rng.integers(0, so_cum, size=so_cum)
        tpa, fpa, fna = tp_asp[chon].sum(axis=0), fp_asp[chon].sum(axis=0), fn_asp[chon].sum(axis=0)
        denom_a = 2.0 * tpa + fpa + fna
        f1_tung_a = np.where(denom_a > 0, 2.0 * tpa / np.maximum(denom_a, 1e-12), 0.0)
        co_mau = (tpa + fna) > 0
        mau_macro_asp[b] = float(np.mean(f1_tung_a[co_mau])) if np.any(co_mau) else 0.0
        tot_a = float(2.0 * tpa.sum() + fpa.sum() + fna.sum())
        mau_micro_asp[b] = float(2.0 * tpa.sum() / tot_a) if tot_a > 0 else 0.0

        tpj, fpj, fnj = tp_j44[chon].sum(), fp_j44[chon].sum(), fn_j44[chon].sum()
        tot_j = float(2.0 * tpj + fpj + fnj)
        mau_micro_j44[b] = float(2.0 * tpj / tot_j) if tot_j > 0 else 0.0

    def _ktc(m: np.ndarray) -> list[float]:
        return [round(float(np.percentile(m, 2.5)), 4), round(float(np.percentile(m, 97.5)), 4)]

    return {
        "so_cum_video": so_cum,
        "so_lan_bootstrap": so_lan,
        "micro_f1_11_khia_canh": _ktc(mau_micro_asp),
        "macro_f1_11_co_mau": _ktc(mau_macro_asp),
        "joint_micro_f1_44": _ktc(mau_micro_j44),
    }


def nhom_nguyen_nhan_loi(r: dict, gt_row: np.ndarray, pr_row: np.ndarray) -> list[str]:
    """Gắn các nhãn nguyên nhân tiềm năng cho một bình luận đoán lệch (phủ định, mỉa mai/đùa, so sánh, reply)."""
    chu = (r.get("binh_luan") or "").strip()
    md = set(r.get("muc_dich") or [])
    idx_ss = [KC_TO_IDX[(a, "so_sanh")] for a in DIM2_LABELS]
    idx_neg = [KC_TO_IDX[(a, "tieu_cuc")] for a in DIM2_LABELS]

    nhom: list[str] = []
    if _PHU_DINH_RE.search(chu):
        nhom.append("phu_dinh")
    if "dua" in md or "cong_kich" in md or (np.any(gt_row[idx_neg] > 0) and _KHEN_MIA_RE.search(chu)):
        nhom.append("mia_mai_dua")
    if np.any(gt_row[idx_ss] > 0) or np.any(pr_row[idx_ss] > 0) or _SO_SANH_RE.search(chu):
        nhom.append("so_sanh")
    if r.get("la_reply"):
        nhom.append("reply")
    if not nhom:
        nhom.append("khac")
    return nhom


def _tom_tat_cap(vec: np.ndarray) -> list[str]:
    return [f"{a}:{t}" for i, (a, t) in enumerate(KC_PAIRS) if vec[i] > 0.5]


def phan_tich_loi(
    dong: list[dict],
    kc_true: np.ndarray,
    kc_pred: np.ndarray,
    so_mau_toi_da: int = 30,
) -> dict:
    """Thống kê điểm trên từng lát cắt khó (phủ định, mỉa mai/đùa, so sánh, reply) và trích các ca sai tiêu biểu."""
    n = len(dong)
    idx_44 = [KC_TO_IDX[(a, t)] for a in ASPECTS for t in ATTITUDES]
    gt_b = (kc_true > 0.5).astype(np.int32)
    pr_b = (kc_pred > 0.5).astype(np.int32)

    # Mặt nạ lát cắt trên toàn tập để biết mô hình mạnh/yếu ở hiện tượng ngôn ngữ nào
    mask_phu_dinh = np.array([bool(_PHU_DINH_RE.search(r.get("binh_luan") or "")) for r in dong], dtype=bool)
    mask_mia_mai = np.array(
        [
            ("dua" in (r.get("muc_dich") or []))
            or ("cong_kich" in (r.get("muc_dich") or []))
            or bool(_KHEN_MIA_RE.search(r.get("binh_luan") or ""))
            for r in dong
        ],
        dtype=bool,
    )
    idx_ss = [KC_TO_IDX[(a, "so_sanh")] for a in DIM2_LABELS]
    mask_so_sanh = np.array(
        [
            bool(np.any(gt_b[i, idx_ss]) or _SO_SANH_RE.search(dong[i].get("binh_luan") or ""))
            for i in range(n)
        ],
        dtype=bool,
    )
    mask_reply = np.array([bool(r.get("la_reply")) for r in dong], dtype=bool)

    diem_theo_lat_cat: dict[str, dict] = {}
    for ten, m in (
        ("phu_dinh", mask_phu_dinh),
        ("mia_mai_dua", mask_mia_mai),
        ("so_sanh", mask_so_sanh),
        ("reply", mask_reply),
    ):
        if np.any(m):
            diem_theo_lat_cat[ten] = {
                "so_binh_luan": int(np.sum(m)),
                **prf_co_trong_so(gt_b[m][:, idx_44], pr_b[m][:, idx_44]),
            }
        else:
            diem_theo_lat_cat[ten] = {"so_binh_luan": 0, "precision": 0.0, "recall": 0.0, "f1": 0.0, "support": 0}

    dem_nguyen_nhan: Counter[str] = Counter()
    mau_theo_nhom: dict[str, list[dict]] = {k: [] for k in ("phu_dinh", "mia_mai_dua", "so_sanh", "reply", "khac")}
    so_dong_sai = 0
    quota_moi_nhom = max(4, so_mau_toi_da // 4)

    for i, r in enumerate(dong):
        if np.array_equal(gt_b[i, idx_44], pr_b[i, idx_44]):
            continue
        so_dong_sai += 1
        nhom = nhom_nguyen_nhan_loi(r, gt_b[i], pr_b[i])
        for nh in nhom:
            dem_nguyen_nhan[nh] += 1
        nh_chinh = nhom[0]
        if len(mau_theo_nhom[nh_chinh]) < quota_moi_nhom:
            mau_theo_nhom[nh_chinh].append(
                {
                    "comment_id": r.get("comment_id"),
                    "video_id": r.get("video_id"),
                    "la_reply": bool(r.get("la_reply")),
                    "nguyen_nhan": nhom,
                    "binh_luan": (r.get("binh_luan") or "")[:300],
                    "binh_luan_cha": ((r.get("binh_luan_cha") or "")[:180] if r.get("la_reply") else ""),
                    "dap_an": _tom_tat_cap(gt_b[i]),
                    "du_doan": _tom_tat_cap(pr_b[i]),
                }
            )

    mau_gop: list[dict] = []
    for nh in ("phu_dinh", "mia_mai_dua", "so_sanh", "reply", "khac"):
        for m in mau_theo_nhom[nh]:
            if len(mau_gop) < so_mau_toi_da:
                mau_gop.append(m)

    return {
        "so_binh_luan_doan_lech_44": so_dong_sai,
        "ty_le_doan_lech_44": round(so_dong_sai / n, 4) if n else 0.0,
        "so_loi_theo_nguyen_nhan": dict(dem_nguyen_nhan.most_common()),
        "diem_joint_44_theo_lat_cat": diem_theo_lat_cat,
        "vi_du_sai": mau_gop,
    }


def danh_gia_toan_dien(
    dong: list[dict],
    du_doan: dict[str, np.ndarray],
    ten_mo_hinh: str,
    weights: np.ndarray | None = None,
    so_lan_bootstrap: int = 1000,
    seed: int = 42,
    so_mau_loi: int = 30,
) -> dict:
    """Chấm một mô hình (hay luật mốc) trên danh sách bản ghi chuẩn `dong`."""
    dich = ma_hoa_nhan(dong)
    kc_true = (dich["kc"] > 0.5).astype(np.int32)
    kc_pred = (du_doan["kc"] > 0.5).astype(np.int32)
    asp_true = dich["aspect"]
    asp_pred = kc_sang_khia_canh(kc_pred)

    phu: dict[str, dict] = {}
    if "lq" in du_doan and du_doan["lq"] is not None:
        lq_true = dich["lq"]
        lq_pred = du_doan["lq"].astype(np.int64)
        idx_dt = RELEVANCE_TO_IDX["dien_thoai"]
        phu["lien_quan"] = {
            "accuracy": round(float(np.mean(lq_true == lq_pred)), 4) if len(lq_true) else 0.0,
            "dien_thoai": prf_co_trong_so((lq_true == idx_dt).astype(int), (lq_pred == idx_dt).astype(int), weights),
        }
    if "md" in du_doan and du_doan["md"] is not None:
        phu["muc_dich_micro"] = prf_co_trong_so(
            dich["md"], (du_doan["md"] > 0.5).astype(int), None if weights is None else weights[:, None]
        )
    if "dd" in du_doan and du_doan["dd"] is not None:
        phu["da_dung"] = prf_co_trong_so(dich["dd"], (du_doan["dd"] > 0.5).astype(int), weights)

    return {
        "eval_version": EVAL_VERSION,
        "ten_mo_hinh": ten_mo_hinh,
        "so_binh_luan": len(dong),
        "so_video": len({r["video_id"] for r in dong}),
        "co_trong_so_tang": weights is not None,
        "chieu_2": cham_chieu_2(asp_true, asp_pred, weights),
        "thai_do": cham_thai_do(kc_true, kc_pred, weights),
        "dau_ra_phu": phu,
        "ktc95_bootstrap_video": bootstrap_theo_video(
            kc_true, kc_pred, [r["video_id"] for r in dong], weights=weights, so_lan=so_lan_bootstrap, seed=seed
        ),
        "phan_tich_loi": phan_tich_loi(dong, kc_true, kc_pred, so_mau_toi_da=so_mau_loi),
    }


def doc_tap_danh_gia(duong_dan: Path) -> tuple[list[dict], np.ndarray | None]:
    """Đọc tập đánh giá định dạng `nhan_sach.jsonl` (hoặc mẫu gộp có cột `trong_so`)."""
    dong: list[dict] = []
    with open(duong_dan, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                dong.append(json.loads(line))
    if dong and all(r.get("trong_so") is not None for r in dong):
        w = np.array([float(r["trong_so"]) for r in dong], dtype=np.float64)
        return dong, w
    return dong, None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Chấm điểm các mô hình ABSA và luật mốc (Công việc 7, 8, 9)")
    p.add_argument("--data", type=Path, required=True, help="file JSONL nhãn đánh giá (val hoặc tập test người gán)")
    p.add_argument("--model-dirs", nargs="*", type=Path, default=[], help="các thư mục mô hình trong artifacts/absa/")
    p.add_argument("--kem-luat-moc", action="store_true", help="chấm kèm luật từ khóa rule-v1.1")
    p.add_argument("--bootstrap", type=int, default=1000, help="số lần bootstrap theo video (mặc định 1000)")
    p.add_argument("--output", type=Path, default=None, help="file JSON ghi kết quả đầy đủ")
    a = p.parse_args(argv)

    dong, weights = doc_tap_danh_gia(a.data)
    ket_qua: list[dict] = []

    if a.kem_luat_moc:
        from src.models.absa.baselines import du_doan_luat_moc

        ket_qua.append(
            danh_gia_toan_dien(dong, du_doan_luat_moc(dong), "rule-v1.1", weights=weights, so_lan_bootstrap=a.bootstrap)
        )

    for thu_muc in a.model_dirs:
        from src.models.absa.train import du_doan_tu_thu_muc

        ten, pred = du_doan_tu_thu_muc(thu_muc, dong)
        ket_qua.append(
            danh_gia_toan_dien(dong, pred, ten, weights=weights, so_lan_bootstrap=a.bootstrap)
        )

    goi = {"eval_version": EVAL_VERSION, "data": str(a.data), "ket_qua": ket_qua}
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        tam = a.output.with_name(a.output.name + ".tam")
        tam.write_text(json.dumps(goi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tam.replace(a.output)

    for kq in ket_qua:
        c2 = kq["chieu_2"]
        td = kq["thai_do"]
        print(
            f"[{kq['ten_mo_hinh']}] 11-khía-cạnh Micro-F1={c2['micro_11_khia_canh']['f1']:.4f} "
            f"Macro-F1={c2['macro_f1_11_co_mau']:.4f} | "
            f"44-(khía cạnh×thái độ) Micro-F1={td['joint_44_khia_canh_thai_do']['f1']:.4f} "
            f"Macro-F1={td['joint_44_khia_canh_thai_do']['macro_f1_co_mau']:.4f} | "
            f"Thái độ khi trùng KC Macro-F1={td['macro_f1_thai_do_khi_trung']:.4f}",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
