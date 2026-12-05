"""Mục đích: Đánh giá chi tiết kết quả Out-Of-Fold (5 vòng CV theo split-2.0) của mô hình ABSA TF-IDF + Logistic Regression theo docs/4-mo-hinh/dac-ta.md mục 5 (PRF 14 khía cạnh, Macro-F1 và ma trận nhầm lẫn 4 thái độ, khoảng tin cậy 95% bootstrap theo video_id, kiểm calibration trường confidence, so sánh cùng tập với rule-v1.1, xuất val_errors.csv, và đường cong học); cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo (sau `python -m src.models.absa.tfidf`):
    python -m src.models.absa.evaluate_val
    python -m src.models.absa.evaluate_val --learning-curve

Đầu ra (ngoài git):
    artifacts/absa_tfidf/val_metrics.json
    artifacts/absa_tfidf/rule_v1_val_baseline.json
    artifacts/absa_tfidf/val_errors.csv
    artifacts/absa_tfidf/learning_curve.json (khi bật --learning-curve)

LƯU Ý: Toàn bộ chỉ số trên 5 vòng CV dùng nhãn LLM là SỐ LIỆU MINH HỌA (chỉ dùng để chọn mô hình/ngưỡng),
không thay cho điểm thi 1 lần trên tập Test người gán (~1.002 bình luận).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import brier_score_loss, confusion_matrix, f1_score, precision_recall_fscore_support

from src.labeling import final_labels as FL
from src.models.absa.dataset import NHAN_56, VI_TRI_56, loc_trung_vong
from src.models.absa.tfidf import (
    ARTIFACT_DIR_MAC_DINH,
    DATA_DIR_MAC_DINH,
    SEED,
    MoHinhAbsaTfidf,
    doc_phan_hoc_jsonl,
    gioi_han_minigame_moi_video,
)
from src.models.aspect import keywords as KC
from src.models.sentiment import rules as CX
from src.models.split import SO_PHAN
from src.processing.clauses import tach_menh_de

MAU_PHU_DINH = re.compile(r"\b(không|ko|k|chẳng|chả|đâu có|chưa|hết|thiếu|kém)\b", re.IGNORECASE)
MAU_SO_SANH = re.compile(r"\b(hơn|bằng|ngang|thua|so với|vs|ăn đứt|tuổi gì|đập chết)\b", re.IGNORECASE)
MAU_MIA_MAI = re.compile(r"(\bhaha\b|\bhihi\b|\bkk+\b|😂|🤣|🤡|đỉnh thật|quá đỉnh|tuyệt vời quá|xịn quá)", re.IGNORECASE)


def _ap_dung_nguong(
    probs_56: np.ndarray,
    thresholds_56: np.ndarray,
    p_d: np.ndarray | None,
    dung_cong: bool,
    thr_d: float,
) -> np.ndarray:
    y_pred = (probs_56 >= thresholds_56[None, :]).astype(np.int8)
    if dung_cong and p_d is not None:
        y_pred = y_pred * (p_d >= thr_d).astype(np.int8)[:, None]
    return y_pred


def _prf_nhi_phan(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    yt = y_true.astype(bool)
    yp = y_pred.astype(bool)
    tp = int((yt & yp).sum())
    fp = int((~yt & yp).sum())
    fn = int((yt & ~yp).sum())
    support = int(yt.sum())
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else None
    if rec is None:
        f1 = None
    elif prec + rec == 0:
        f1 = 0.0
    else:
        f1 = 2.0 * prec * rec / (prec + rec)
    return {
        "support": support,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(prec, 4) if (tp + fp) > 0 else 0.0,
        "recall": round(rec, 4) if rec is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
    }


def bootstrap_ci_theo_video(
    y_true_56: np.ndarray,
    y_pred_56: np.ndarray,
    video_ids: np.ndarray,
    n_boot: int = 500,
    seed: int = SEED,
) -> dict[str, list[float]]:
    """Tính khoảng tin cậy 95% bằng bootstrap rút có hoàn lại theo cụm video_id (vectorized theo video)."""
    n_labels = y_true_56.shape[1]
    n_aspects = len(FL.DIM2_LABELS)
    n_att = len(FL.ATTITUDES)

    y_true_14 = y_true_56.reshape(-1, n_aspects, n_att).max(axis=2)
    y_pred_14 = y_pred_56.reshape(-1, n_aspects, n_att).max(axis=2)

    vids_duy_nhat = np.unique(video_ids)
    n_vid = len(vids_duy_nhat)
    tp56 = np.zeros((n_vid, n_labels), dtype=np.int64)
    fp56 = np.zeros((n_vid, n_labels), dtype=np.int64)
    fn56 = np.zeros((n_vid, n_labels), dtype=np.int64)
    tp14 = np.zeros((n_vid, n_aspects), dtype=np.int64)
    fp14 = np.zeros((n_vid, n_aspects), dtype=np.int64)
    fn14 = np.zeros((n_vid, n_aspects), dtype=np.int64)

    vid_to_idx = {v: i for i, v in enumerate(vids_duy_nhat)}
    v_idx = np.asarray([vid_to_idx[v] for v in video_ids], dtype=np.int64)

    for i in range(n_vid):
        mask = v_idx == i
        yt56, yp56 = y_true_56[mask].astype(bool), y_pred_56[mask].astype(bool)
        tp56[i] = (yt56 & yp56).sum(axis=0)
        fp56[i] = (~yt56 & yp56).sum(axis=0)
        fn56[i] = (yt56 & ~yp56).sum(axis=0)

        yt14, yp14 = y_true_14[mask].astype(bool), y_pred_14[mask].astype(bool)
        tp14[i] = (yt14 & yp14).sum(axis=0)
        fp14[i] = (~yt14 & yp14).sum(axis=0)
        fn14[i] = (yt14 & ~yp14).sum(axis=0)

    rng = np.random.default_rng(seed)
    draws = {"micro_f1_56": [], "macro_f1_56_active": [], "micro_f1_14": [], "macro_f1_14": []}
    for _ in range(n_boot):
        pick = rng.integers(0, n_vid, size=n_vid)
        t56, f_p56, f_n56 = tp56[pick].sum(axis=0), fp56[pick].sum(axis=0), fn56[pick].sum(axis=0)
        denom_micro56 = 2 * t56.sum() + f_p56.sum() + f_n56.sum()
        draws["micro_f1_56"].append(float(2 * t56.sum() / denom_micro56) if denom_micro56 > 0 else 0.0)

        active56 = (t56 + f_n56) > 0
        denom56 = 2 * t56[active56] + f_p56[active56] + f_n56[active56]
        f1_56 = np.where(denom56 > 0, 2 * t56[active56] / denom56, 0.0)
        draws["macro_f1_56_active"].append(float(f1_56.mean()) if len(f1_56) else 0.0)

        t14, f_p14, f_n14 = tp14[pick].sum(axis=0), fp14[pick].sum(axis=0), fn14[pick].sum(axis=0)
        denom_micro14 = 2 * t14.sum() + f_p14.sum() + f_n14.sum()
        draws["micro_f1_14"].append(float(2 * t14.sum() / denom_micro14) if denom_micro14 > 0 else 0.0)

        active14 = (t14 + f_n14) > 0
        denom14 = 2 * t14[active14] + f_p14[active14] + f_n14[active14]
        f1_14 = np.where(denom14 > 0, 2 * t14[active14] / denom14, 0.0)
        draws["macro_f1_14"].append(float(f1_14.mean()) if len(f1_14) else 0.0)

    return {
        k: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]
        for k, v in draws.items()
    }


def danh_gia_calibration(
    y_true_56: np.ndarray, probs_56: np.ndarray, y_pred_56: np.ndarray, n_bins: int = 10
) -> dict:
    """Đo chất lượng xác suất trường confidence: Brier score, ECE 10-bin và phân vị confidence."""
    yt = y_true_56.ravel().astype(np.float64)
    pr = np.clip(probs_56.ravel().astype(np.float64), 0.0, 1.0)
    brier = float(brier_score_loss(yt, pr))

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_info = []
    n_total = len(yt)
    for b in range(n_bins):
        lo, hi = edges[b], edges[b + 1]
        mask = (pr >= lo) & (pr <= hi if b == n_bins - 1 else pr < hi)
        cnt = int(mask.sum())
        if cnt == 0:
            continue
        conf_tb = float(pr[mask].mean())
        acc_tb = float(yt[mask].mean())
        ece += (cnt / n_total) * abs(acc_tb - conf_tb)
        bins_info.append({
            "khoang": f"[{lo:.1f}, {hi:.1f}{']' if b == n_bins - 1 else ')'}",
            "so_luong": cnt,
            "confidence_tb": round(conf_tb, 4),
            "ty_le_dung_thuc_te": round(acc_tb, 4),
        })

    conf_xuat = probs_56[y_pred_56 == 1]
    if len(conf_xuat) > 0:
        phan_vi = {
            "so_du_doan_duong": int(len(conf_xuat)),
            "min": round(float(np.min(conf_xuat)), 4),
            "p25": round(float(np.percentile(conf_xuat, 25)), 4),
            "median": round(float(np.median(conf_xuat)), 4),
            "p75": round(float(np.percentile(conf_xuat, 75)), 4),
            "max": round(float(np.max(conf_xuat)), 4),
            "ty_le_dung_khi_xuat": round(float(y_true_56[y_pred_56 == 1].mean()), 4),
            "confidence_tb_khi_xuat": round(float(conf_xuat.mean()), 4),
        }
    else:
        phan_vi = {"so_du_doan_duong": 0}

    return {
        "brier_56": round(brier, 6),
        "ece_10bin": round(float(ece), 6),
        "phan_bo_confidence_khi_du_doan_duong": phan_vi,
        "bang_calibration_10bin": bins_info,
    }


def danh_gia_thai_do(y_true_56: np.ndarray, y_pred_56: np.ndarray, probs_56: np.ndarray) -> dict:
    """Đánh giá 4 thái độ: end-to-end trên mọi cặp và ma trận nhầm lẫn 4×4 trên cặp khớp khía cạnh."""
    n_rows = y_true_56.shape[0]
    n_asp = len(FL.DIM2_LABELS)
    n_att = len(FL.ATTITUDES)
    yt = y_true_56.reshape(n_rows, n_asp, n_att)
    yp = y_pred_56.reshape(n_rows, n_asp, n_att)
    pr = probs_56.reshape(n_rows, n_asp, n_att)

    theo_thai_do_tong = {}
    f1_4 = []
    for k, att in enumerate(FL.ATTITUDES):
        res = _prf_nhi_phan(yt[:, :, k].ravel(), yp[:, :, k].ravel())
        theo_thai_do_tong[att] = res
        if res["f1"] is not None:
            f1_4.append(res["f1"])

    yt_cls, yp_cls = [], []
    so_cap_khop_khia_canh = 0
    so_cap_da_thai_do_that = 0
    so_cap_da_thai_do_bat_du = 0
    for i in range(n_rows):
        for a in range(n_asp):
            t_vec = yt[i, a]
            p_vec = yp[i, a]
            n_t = int(t_vec.sum())
            if n_t >= 2:
                so_cap_da_thai_do_that += 1
                if np.array_equal(t_vec, p_vec):
                    so_cap_da_thai_do_bat_du += 1
            if n_t > 0 and int(p_vec.sum()) > 0:
                so_cap_khop_khia_canh += 1
                if n_t == 1:
                    t_idx = int(np.argmax(t_vec))
                    p_scores = np.where(p_vec == 1, pr[i, a], -1.0)
                    p_idx = int(np.argmax(p_scores))
                    yt_cls.append(t_idx)
                    yp_cls.append(p_idx)

    if yt_cls:
        cm = confusion_matrix(yt_cls, yp_cls, labels=[0, 1, 2, 3]).tolist()
        p_arr, r_arr, f_arr, s_arr = precision_recall_fscore_support(
            yt_cls, yp_cls, labels=[0, 1, 2, 3], zero_division=0
        )
        chi_tiet_khop = {
            att: {
                "support": int(s_arr[k]),
                "precision": round(float(p_arr[k]), 4),
                "recall": round(float(r_arr[k]), 4),
                "f1": round(float(f_arr[k]), 4),
            }
            for k, att in enumerate(FL.ATTITUDES)
        }
        macro_f1_khop = round(
            float(f1_score(yt_cls, yp_cls, average="macro", labels=[0, 1, 2, 3], zero_division=0)), 4
        )
    else:
        cm = [[0] * 4 for _ in range(4)]
        chi_tiet_khop = {}
        macro_f1_khop = 0.0

    return {
        "end_to_end_theo_thai_do": {
            "macro_f1_4_thai_do": round(float(np.mean(f1_4)), 4) if f1_4 else 0.0,
            "tung_lop": theo_thai_do_tong,
        },
        "tren_cap_khop_khia_canh": {
            "so_cap_khop_khia_canh": so_cap_khop_khia_canh,
            "so_cap_don_thai_do_lap_ma_tran": len(yt_cls),
            "macro_f1_4_thai_do": macro_f1_khop,
            "tung_lop": chi_tiet_khop,
            "thu_tu_ma_tran": list(FL.ATTITUDES),
            "ma_tran_nham_lan_4x4": cm,
        },
        "ca_da_thai_do_cung_khia_canh": {
            "so_ca_that": so_cap_da_thai_do_that,
            "so_ca_bat_dung_du": so_cap_da_thai_do_bat_du,
        },
    }


def danh_gia_tap(
    y_true_56: np.ndarray,
    probs_56: np.ndarray,
    y_pred_56: np.ndarray,
    video_ids: np.ndarray,
    n_boot: int = 500,
    seed: int = SEED,
) -> dict:
    """Chạy toàn bộ chỉ số đánh giá cho một tập dữ liệu."""
    n_rows = y_true_56.shape[0]
    n_asp = len(FL.DIM2_LABELS)
    n_att = len(FL.ATTITUDES)
    y_true_14 = y_true_56.reshape(n_rows, n_asp, n_att).max(axis=2)
    y_pred_14 = y_pred_56.reshape(n_rows, n_asp, n_att).max(axis=2)

    tung_14 = {}
    f1_14_active = []
    for a, ten in enumerate(FL.DIM2_LABELS):
        res = _prf_nhi_phan(y_true_14[:, a], y_pred_14[:, a])
        tung_14[ten] = res
        if res["support"] > 0 and res["f1"] is not None:
            f1_14_active.append(res["f1"])

    micro_14 = _prf_nhi_phan(y_true_14.ravel(), y_pred_14.ravel())
    micro_56 = _prf_nhi_phan(y_true_56.ravel(), y_pred_56.ravel())
    f1_56_active = [
        _prf_nhi_phan(y_true_56[:, j], y_pred_56[:, j])["f1"]
        for j in range(len(NHAN_56))
        if y_true_56[:, j].sum() > 0
    ]
    f1_56_active = [x for x in f1_56_active if x is not None]

    return {
        "so_dong": int(n_rows),
        "so_video": int(len(set(video_ids))),
        "tong_quan_56_nhan": {
            "micro_precision": micro_56["precision"],
            "micro_recall": micro_56["recall"],
            "micro_f1": micro_56["f1"],
            "macro_f1_active": round(float(np.mean(f1_56_active)), 4) if f1_56_active else 0.0,
            "so_nhan_co_mau_duong": len(f1_56_active),
        },
        "khia_canh_14_nhan": {
            "micro_precision": micro_14["precision"],
            "micro_recall": micro_14["recall"],
            "micro_f1": micro_14["f1"],
            "macro_f1": round(float(np.mean(f1_14_active)), 4) if f1_14_active else 0.0,
            "tung_nhan": tung_14,
        },
        "thai_do_4_lop": danh_gia_thai_do(y_true_56, y_pred_56, probs_56),
        "khoang_tin_cay_95_bootstrap_video": bootstrap_ci_theo_video(
            y_true_56, y_pred_56, video_ids, n_boot=n_boot, seed=seed
        ),
        "calibration_confidence": danh_gia_calibration(y_true_56, probs_56, y_pred_56),
    }


def danh_gia_luat_moc_rule_v1(
    records: list[dict], y_true_56: np.ndarray, vids: np.ndarray, n_boot: int = 500, seed: int = SEED
) -> dict:
    """Chấm luật mốc rule-v1.1 trên cùng tập OOF để so trực tiếp với TF-IDF + LR."""
    y_pred_rule = np.zeros_like(y_true_56)
    for i, r in enumerate(records):
        if r.get("is_spam_rule") or r.get("is_vietnamese_rule") is False:
            continue
        mds = tach_menh_de(r["text_clean"], r["text_norm"])
        nhom: dict[str, set[str]] = {}
        for md in mds:
            kcs = KC.khia_canh(md["text"])
            if not kcs:
                continue
            cx = CX.cam_xuc(md.get("text_norm") or "")
            for kc in kcs:
                nhom.setdefault(kc, set()).add(cx)
        for kc, cxs in nhom.items():
            giu = {c for c in cxs if c != CX.NEU} or cxs
            for cx in giu:
                idx = VI_TRI_56.get((kc, cx))
                if idx is not None:
                    y_pred_rule[i, idx] = 1
    return danh_gia_tap(y_true_56, y_pred_rule.astype(np.float64), y_pred_rule, vids, n_boot=n_boot, seed=seed)


def _goi_y_nguyen_nhan(rec: dict, cap_that: set[tuple[str, str]], cap_doan: set[tuple[str, str]]) -> str:
    ly_do = []
    chu = rec.get("text_clean") or ""
    if rec.get("la_reply"):
        ly_do.append("reply")
    if MAU_PHU_DINH.search(chu):
        ly_do.append("phu_dinh")
    if MAU_SO_SANH.search(chu) or any(t == "so_sanh" for _, t in cap_that | cap_doan):
        ly_do.append("so_sanh")
    if MAU_MIA_MAI.search(chu):
        ly_do.append("mia_mai_nghi_ngo")
    asp_that = {a for a, _ in cap_that}
    asp_doan = {a for a, _ in cap_doan}
    if asp_that == asp_doan and cap_that != cap_doan:
        ly_do.append("dung_khia_canh_sai_thai_do")
    elif not asp_that and asp_doan:
        ly_do.append("khong_phai_dien_thoai_nhung_doan_nham")
    elif asp_that and not asp_doan:
        ly_do.append("bo_sot_hoan_toan")
    else:
        ly_do.append("lech_khia_canh")
    return ";".join(ly_do)


def xuat_val_errors(
    va_records: list[dict],
    y_va_56: np.ndarray,
    probs_va_56: np.ndarray,
    y_pred_56: np.ndarray,
    ra_csv: Path,
    gioi_han: int = 500,
) -> int:
    """Xuất các ca đoán sai trên OOF vào val_errors.csv (ưu tiên các lỗi confidence lệch cao nhất)."""
    loi = []
    for i, rec in enumerate(va_records):
        if np.array_equal(y_va_56[i], y_pred_56[i]):
            continue
        cap_that = {NHAN_56[j] for j in np.flatnonzero(y_va_56[i])}
        cap_doan = {NHAN_56[j] for j in np.flatnonzero(y_pred_56[i])}
        khac = np.flatnonzero(y_va_56[i] != y_pred_56[i])
        max_conf_sai = float(np.max(np.abs(probs_va_56[i, khac] - y_va_56[i, khac])))
        ds_that = ", ".join(f"{a}:{t}" for a, t in sorted(cap_that))
        ds_doan = ", ".join(
            f"{a}:{t}({probs_va_56[i, NHAN_56.index((a, t))]:.2f})" for a, t in sorted(cap_doan)
        )
        loi.append({
            "comment_id": rec["comment_id"],
            "video_id": rec["video_id"],
            "phan": rec.get("phan", ""),
            "la_reply": int(bool(rec.get("la_reply"))),
            "lien_quan_llm": rec.get("lien_quan", ""),
            "text_clean": rec.get("text_clean", ""),
            "parent_text": (rec.get("parent_text") or "")[:300],
            "nhan_llm": ds_that,
            "du_doan_model": ds_doan,
            "do_lech_confidence": round(max_conf_sai, 4),
            "loai_loi_goi_y": _goi_y_nguyen_nhan(rec, cap_that, cap_doan),
            "ghi_chu_phan_tich": "",
        })

    loi.sort(key=lambda x: (-x["do_lech_confidence"], x["comment_id"]))
    loi_ghi = loi[:gioi_han]
    tam = ra_csv.with_name(ra_csv.name + ".tmp")
    cot = [
        "comment_id", "video_id", "phan", "la_reply", "lien_quan_llm", "text_clean", "parent_text",
        "nhan_llm", "du_doan_model", "do_lech_confidence", "loai_loi_goi_y", "ghi_chu_phan_tich",
    ]
    with open(tam, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(loi_ghi)
    os.replace(tam, ra_csv)
    return len(loi)


def chay_learning_curve(
    records: list[dict],
    y_56: np.ndarray,
    y_d: np.ndarray,
    y_qc: np.ndarray,
    phan: np.ndarray,
    mo_hinh_goc: MoHinhAbsaTfidf,
    meta: dict,
    seed: int = SEED,
) -> dict:
    """Đường cong học trên vòng 1 (valid = phần 1 đã khử trùng, train lấy 25/50/75/100% số video của phần 2–5)."""
    cap_mg = (meta.get("cau_hinh_chon") or {}).get("cap_minigame_moi_video")
    idx_tr_all = [i for i in range(len(records)) if phan[i] != 1]
    idx_va_all = [i for i in range(len(records)) if phan[i] == 1]
    mask_va, _ = loc_trung_vong([records[i] for i in idx_tr_all], [records[i] for i in idx_va_all])
    idx_va = [i for i, ok in zip(idx_va_all, mask_va) if ok]
    va_rows = [records[i] for i in idx_va]
    y_va_56, y_va_d, y_va_qc = y_56[idx_va], y_d[idx_va], y_qc[idx_va]

    vids_tr = sorted({records[i]["video_id"] for i in idx_tr_all})
    random.Random(seed).shuffle(vids_tr)
    ket_qua = {}
    for frac in (0.25, 0.50, 0.75, 1.00):
        giu_v = set(vids_tr[: max(1, int(len(vids_tr) * frac))])
        idx_sub = [i for i in idx_tr_all if records[i]["video_id"] in giu_v]
        idx_sub = gioi_han_minigame_moi_video(records, idx_sub, cap_mg, seed=seed)
        mh = MoHinhAbsaTfidf(
            truong_chu=mo_hinh_goc.truong_chu,
            C=mo_hinh_goc.C,
            class_weight=mo_hinh_goc.class_weight,
            rare_balanced=mo_hinh_goc.rare_balanced,
            n_jobs=mo_hinh_goc.n_jobs,
            seed=seed,
        )
        mh.fit([records[i] for i in idx_sub], y_56[idx_sub], y_d[idx_sub], y_qc[idx_sub])
        pr56, pd, pqc = mh.predict_proba(va_rows)
        cong = mh.toi_uu_nguong(y_va_56, pr56, y_va_d, pd, y_va_qc, pqc)
        diem = cong.get("co_cong") if cong["bat_cong"] else cong["khong_cong"]
        nhan = f"{int(frac * 100)}%"
        ket_qua[nhan] = {
            "so_video_train": len(giu_v),
            "so_dong_train": len(idx_sub),
            **{k: round(v, 5) for k, v in diem.items()},
        }
        print(
            f"  [Learning curve {nhan:>4}] {len(giu_v):4d} video ({len(idx_sub):6,d} dòng) → "
            f"micro-F1(56)={diem['micro_f1_56']:.4f} | macro-F1(14)={diem['macro_f1_14']:.4f} | "
            f"micro-AP={diem['micro_ap_56']:.4f}",
            file=sys.stderr,
            flush=True,
        )
    return ket_qua


def chay(
    data_dir: Path = DATA_DIR_MAC_DINH,
    artifact_dir: Path = ARTIFACT_DIR_MAC_DINH,
    n_boot: int = 500,
    learning_curve: bool = False,
    seed: int = SEED,
) -> dict:
    model_path = artifact_dir / "model.joblib"
    oof_path = artifact_dir / "oof_predictions.npz"
    meta_path = artifact_dir / "metadata.json"
    if not model_path.exists() or not oof_path.exists():
        raise FileNotFoundError(f"Chưa có {model_path} hoặc {oof_path}. Chạy `python -m src.models.absa.tfidf` trước.")

    mh: MoHinhAbsaTfidf = joblib.load(model_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    records, y_56, y_d, y_qc, phan, vids = doc_phan_hoc_jsonl(data_dir / "phan_hoc.jsonl")

    oof = np.load(oof_path)
    probs_56 = oof["probs_56"].astype(np.float64)
    p_d = oof["p_dien_thoai"].astype(np.float64)
    hop_le = oof["hop_le_oof"].astype(bool)

    # Chỉ đánh giá trên các dòng OOF hợp lệ (không trùng văn bản với train-fold của vòng đó)
    idx_ok = np.flatnonzero(hop_le)
    recs_ok = [records[i] for i in idx_ok]
    y_ok = y_56[idx_ok]
    pr_ok = probs_56[idx_ok]
    pd_ok = p_d[idx_ok]
    vids_ok = vids[idx_ok]
    y_pred_ok = _ap_dung_nguong(pr_ok, mh.thresholds_56, pd_ok, mh.dung_cong_dien_thoai, mh.thr_dien_thoai)

    toan_bo_val = danh_gia_tap(y_ok, pr_ok, y_pred_ok, vids_ok, n_boot=n_boot, seed=seed)

    # Lát cắt OOF sau bộ lọc tầng 2 (không spam, tiếng Việt — khớp đầu vào src/models/run.py)
    mask_t2 = np.asarray(
        [(not r.get("is_spam_rule")) and (r.get("is_vietnamese_rule") is not False) for r in recs_ok],
        dtype=bool,
    )
    sau_loc_t2 = danh_gia_tap(
        y_ok[mask_t2], pr_ok[mask_t2], y_pred_ok[mask_t2], vids_ok[mask_t2], n_boot=n_boot, seed=seed
    )

    # Chấm luật mốc rule-v1.1 trên chính tập OOF hợp lệ để so trực tiếp
    rule_res = danh_gia_luat_moc_rule_v1(recs_ok, y_ok, vids_ok, n_boot=n_boot, seed=seed)
    rule_path = artifact_dir / "rule_v1_val_baseline.json"
    tam_r = rule_path.with_name(rule_path.name + ".tmp")
    tam_r.write_text(json.dumps(rule_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam_r, rule_path)

    tong_loi = xuat_val_errors(recs_ok, y_ok, pr_ok, y_pred_ok, artifact_dir / "val_errors.csv")

    ket_qua = {
        "model_version": mh.model_version,
        "split_version": meta.get("split_version", "split-2.0"),
        "LUU_Y": (
            "Đánh giá Out-Of-Fold trên 5 phần học dùng nhãn LLM — ĐÂY LÀ SỐ LIỆU MINH HỌA "
            "(chỉ dùng để chọn mô hình và ngưỡng), không thay cho điểm thi 1 lần trên tập Test người gán (~1.002 câu)."
        ),
        "toan_bo_val": toan_bo_val,
        "val_sau_bo_loc_tang_2": sau_loc_t2,
        "so_sanh_rule_v1_tom_tat": {
            "micro_f1_56": rule_res["tong_quan_56_nhan"]["micro_f1"],
            "micro_f1_14": rule_res["khia_canh_14_nhan"]["micro_f1"],
            "macro_f1_14": rule_res["khia_canh_14_nhan"]["macro_f1"],
            "macro_f1_4_thai_do_khop": rule_res["thai_do_4_lop"]["tren_cap_khop_khia_canh"]["macro_f1_4_thai_do"],
        },
        "tong_so_binh_luan_co_loi_tren_val": tong_loi,
        "file_loi": "val_errors.csv",
    }

    if learning_curve:
        print("\nChạy learning curve trên vòng 1 (25/50/75/100% số video của phần 2–5)...", file=sys.stderr, flush=True)
        lc = chay_learning_curve(records, y_56, y_d, y_qc, phan, mh, meta, seed=seed)
        ket_qua["learning_curve"] = lc
        lc_path = artifact_dir / "learning_curve.json"
        tam_lc = lc_path.with_name(lc_path.name + ".tmp")
        tam_lc.write_text(json.dumps(lc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tam_lc, lc_path)

    out_path = artifact_dir / "val_metrics.json"
    tam_out = out_path.with_name(out_path.name + ".tmp")
    tam_out.write_text(json.dumps(ket_qua, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam_out, out_path)
    return ket_qua


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Đánh giá chi tiết OOF 5 vòng CV (split-2.0) cho ABSA TF-IDF + LR")
    p.add_argument("--data-dir", type=Path, default=DATA_DIR_MAC_DINH)
    p.add_argument("--artifact-dir", type=Path, default=ARTIFACT_DIR_MAC_DINH)
    p.add_argument("--n-boot", type=int, default=500)
    p.add_argument("--learning-curve", action="store_true")
    p.add_argument("--seed", type=int, default=SEED)
    a = p.parse_args(argv)
    kq = chay(a.data_dir, a.artifact_dir, n_boot=a.n_boot, learning_curve=a.learning_curve, seed=a.seed)
    tv = kq["toan_bo_val"]
    ci = tv["khoang_tin_cay_95_bootstrap_video"]
    rl = kq["so_sanh_rule_v1_tom_tat"]
    print(
        f"\nĐánh giá OOF 5 vòng (SỐ LIỆU MINH HỌA so với LLM) → {a.artifact_dir / 'val_metrics.json'}\n"
        f"  56 nhãn      : Micro-F1 = {tv['tong_quan_56_nhan']['micro_f1']:.4f} (95% CI {ci['micro_f1_56']}) "
        f"| rule-v1.1 = {rl['micro_f1_56']:.4f}\n"
        f"  14 khía cạnh : Micro-F1 = {tv['khia_canh_14_nhan']['micro_f1']:.4f} (95% CI {ci['micro_f1_14']}) | "
        f"Macro-F1 = {tv['khia_canh_14_nhan']['macro_f1']:.4f} (95% CI {ci['macro_f1_14']}) "
        f"| rule-v1.1 = {rl['micro_f1_14']:.4f}/{rl['macro_f1_14']:.4f}\n"
        f"  4 thái độ    : Macro-F1 (khớp khía cạnh) = {tv['thai_do_4_lop']['tren_cap_khop_khia_canh']['macro_f1_4_thai_do']:.4f} "
        f"| rule-v1.1 = {rl['macro_f1_4_thai_do_khop']:.4f}\n"
        f"  Confidence   : Brier = {tv['calibration_confidence']['brier_56']:.6f} | "
        f"ECE (10-bin) = {tv['calibration_confidence']['ece_10bin']:.6f}\n"
        f"  Lỗi xuất ra  : {kq['tong_so_binh_luan_co_loi_tren_val']:,} bình luận lệch (ghi top 500 vào val_errors.csv)",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
