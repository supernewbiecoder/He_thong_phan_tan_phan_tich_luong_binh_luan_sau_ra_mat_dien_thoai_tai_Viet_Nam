"""Mục đích: Huấn luyện và chọn cấu hình mô hình mốc ABSA TF-IDF + hồi quy logistic theo quy trình split-2.0 (docs/4-mo-hinh/dac-ta.md mục 5–6): chạy 5 vòng CV trên 5 phần học dùng chung (khử trùng văn bản từng vòng), chọn C, thử trọng số lớp cho nhãn hiếm (bh, qc, khac) và giới hạn câu minigame mỗi video, tối ưu 56 ngưỡng trên OOF, xuất confidence ∈ [0, 1], rồi train bản chốt trên cả 5 phần; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo (sau `python -m src.models.absa.dataset`):
    python -m src.models.absa.tfidf
    python -m src.models.absa.tfidf --cs 0.3,1.0,3.0 --cap-minigame 30

Đầu ra (ngoài git):
    artifacts/absa_tfidf/model.joblib          # bản chốt train trên cả 5 phần (100% phần học)
    artifacts/absa_tfidf/metadata.json         # phiên bản, SHA-256, điểm mean ± std 5 vòng CV, 56 ngưỡng
    artifacts/absa_tfidf/oof_predictions.npz   # dự đoán out-of-fold 5 vòng để evaluate_val phân tích chi tiết

Lưu ý: Điểm ở 5 vòng CV so với nhãn LLM chỉ dùng để chọn cấu hình và ngưỡng (số liệu minh họa),
không thay cho điểm thi 1 lần duy nhất trên tập Test người gán (~1.002 bình luận).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from joblib import Parallel, delayed
from scipy import sparse
from scipy.special import expit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, f1_score

from src.io_utils import GOC, sha256
from src.labeling import final_labels as FL
from src.models.absa import ABSA_TFIDF_VERSION
from src.models.absa.dataset import (
    NHAN_56,
    TEN_NHAN_56,
    loc_trung_vong,
    vector_56,
)
from src.models.split import SO_PHAN

DATA_DIR_MAC_DINH = GOC / "data" / "models" / "absa_tfidf"
ARTIFACT_DIR_MAC_DINH = GOC / "artifacts" / "absa_tfidf"
SEED = 20261203
SO_DUONG_TOI_THIEU = 2  # Nhãn có < 2 mẫu dương dùng bộ phân loại hằng 0.0

# Các khía cạnh hiếm được nhóm yêu cầu thử trọng số lớp (bh, khac; cộng thêm qc ở bộ phân loại phụ)
NHAN_HIEM_CHIEU_2 = ("bao_hanh_sua_chua", "khac")
CHI_SO_NHAN_HIEM_56: tuple[int, ...] = tuple(
    j for j, (a, _) in enumerate(NHAN_56) if a in NHAN_HIEM_CHIEU_2
)


class BoPhanLoaiHang:
    """Bộ phân loại an toàn cho nhãn siêu hiếm (< 2 mẫu dương), luôn trả xác suất cố định."""

    def __init__(self, xac_suat: float = 0.0):
        self.xac_suat = float(np.clip(xac_suat, 0.0, 1.0))

    def du_doan_xac_suat(self, X) -> np.ndarray:
        return np.full(X.shape[0], self.xac_suat, dtype=np.float64)


class BoPhanLoaiNhiPhanLR:
    """Bọc LogisticRegression nhị phân kèm hiệu chỉnh prior-odds khi dùng class_weight='balanced'.

    Khi class_weight='balanced', log-odds của LogisticRegression bị dịch lên +log(N_neg / N_pos).
    Trừ đúng đại lượng dịch này đưa xác suất (confidence) về đúng xác suất thật trong [0, 1]
    mà giữ nguyên thứ tự xếp hạng (PR-AUC và F1 tối ưu ngưỡng không đổi).
    """

    def __init__(
        self,
        C: float = 1.0,
        class_weight: str | None = None,
        max_iter: int = 500,
        seed: int = SEED,
    ):
        self.C = float(C)
        self.class_weight = class_weight
        self.max_iter = int(max_iter)
        self.seed = int(seed)
        self.lr_: LogisticRegression | None = None
        self.hang_: BoPhanLoaiHang | None = None
        self.prior_shift_: float = 0.0
        self.so_duong_: int = 0
        self.so_mau_: int = 0

    def fit(self, X, y: np.ndarray, sample_weight: np.ndarray | None = None) -> "BoPhanLoaiNhiPhanLR":
        y = np.asarray(y, dtype=np.int8)
        self.so_mau_ = int(len(y))
        self.so_duong_ = int(y.sum())
        if self.so_duong_ < SO_DUONG_TOI_THIEU or self.so_duong_ == self.so_mau_:
            p0 = (self.so_duong_ / self.so_mau_) if self.so_mau_ > 0 else 0.0
            self.hang_ = BoPhanLoaiHang(0.0 if self.so_duong_ < SO_DUONG_TOI_THIEU else p0)
            self.lr_ = None
            self.prior_shift_ = 0.0
            return self

        lr = LogisticRegression(
            C=self.C,
            class_weight=self.class_weight,
            solver="liblinear",
            max_iter=self.max_iter,
            random_state=self.seed,
        )
        lr.fit(X, y, sample_weight=sample_weight)
        self.lr_ = lr
        self.hang_ = None

        if self.class_weight == "balanced":
            if sample_weight is not None:
                w = np.asarray(sample_weight, dtype=np.float64)
                w_pos = float(w[y == 1].sum())
                w_neg = float(w[y == 0].sum())
            else:
                w_pos = float(self.so_duong_)
                w_neg = float(self.so_mau_ - self.so_duong_)
            self.prior_shift_ = float(np.log(w_neg / max(w_pos, 1e-12)))
        else:
            self.prior_shift_ = 0.0
        return self

    def du_doan_xac_suat(self, X) -> np.ndarray:
        """Trả xác suất đã hiệu chỉnh trong [0, 1] để dùng làm confidence."""
        if self.hang_ is not None:
            return self.hang_.du_doan_xac_suat(X)
        assert self.lr_ is not None
        if self.prior_shift_ != 0.0:
            scores = self.lr_.decision_function(X)
            return np.asarray(expit(scores - self.prior_shift_), dtype=np.float64)
        return np.asarray(self.lr_.predict_proba(X)[:, 1], dtype=np.float64)


class BoTrichDacTrungTfidf:
    """Trích đặc trưng TF-IDF tách 2 nhánh (bình luận con + bình luận cha) kèm cờ la_reply."""

    def __init__(
        self,
        truong_chu: str = "text_norm",
        max_features_word: int = 100_000,
        max_features_char: int = 80_000,
        max_features_parent: int = 30_000,
        min_df_word: int = 3,
        min_df_char: int = 5,
        min_df_parent: int = 3,
    ):
        self.truong_chu = truong_chu
        self.max_features_word = max_features_word
        self.max_features_char = max_features_char
        self.max_features_parent = max_features_parent
        self.min_df_word = min_df_word
        self.min_df_char = min_df_char
        self.min_df_parent = min_df_parent

        self.vec_child_word = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=min_df_word,
            max_features=max_features_word,
            sublinear_tf=True,
            lowercase=True,
            dtype=np.float32,
        )
        self.vec_child_char = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            min_df=min_df_char,
            max_features=max_features_char,
            sublinear_tf=True,
            lowercase=True,
            dtype=np.float32,
        )
        self.vec_parent_word = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=min_df_parent,
            max_features=max_features_parent,
            sublinear_tf=True,
            lowercase=True,
            dtype=np.float32,
        )
        self.co_parent_vocab_: bool = False

    def _tach_dau_vao(self, records: list[dict]) -> tuple[list[str], list[str], np.ndarray]:
        child = [(r.get(self.truong_chu) or r.get("text_clean") or "").strip() for r in records]
        parent = [(r.get("parent_text") or "").strip() for r in records]
        la_reply = np.asarray(
            [1.0 if (r.get("la_reply") or bool(p)) else 0.0 for r, p in zip(records, parent)],
            dtype=np.float32,
        ).reshape(-1, 1)
        return child, parent, la_reply

    def fit_transform(self, records: list[dict]) -> sparse.csr_matrix:
        child, parent, la_reply = self._tach_dau_vao(records)
        x_cw = self.vec_child_word.fit_transform(child)
        x_cc = self.vec_child_char.fit_transform(child)
        khoi = [x_cw, x_cc]
        try:
            x_pw = self.vec_parent_word.fit_transform(parent)
            self.co_parent_vocab_ = x_pw.shape[1] > 0
            if self.co_parent_vocab_:
                khoi.append(x_pw)
        except ValueError:
            self.co_parent_vocab_ = False
        khoi.append(sparse.csr_matrix(la_reply, dtype=np.float32))
        return sparse.hstack(khoi, format="csr", dtype=np.float32)

    def transform(self, records: list[dict]) -> sparse.csr_matrix:
        child, parent, la_reply = self._tach_dau_vao(records)
        khoi = [
            self.vec_child_word.transform(child),
            self.vec_child_char.transform(child),
        ]
        if self.co_parent_vocab_:
            khoi.append(self.vec_parent_word.transform(parent))
        khoi.append(sparse.csr_matrix(la_reply, dtype=np.float32))
        return sparse.hstack(khoi, format="csr", dtype=np.float32)

    def thong_tin(self) -> dict:
        return {
            "truong_chu": self.truong_chu,
            "so_dac_trung_child_word": len(self.vec_child_word.vocabulary_),
            "so_dac_trung_child_char": len(self.vec_child_char.vocabulary_),
            "so_dac_trung_parent_word": len(self.vec_parent_word.vocabulary_) if self.co_parent_vocab_ else 0,
            "tong_so_dac_trung": (
                len(self.vec_child_word.vocabulary_)
                + len(self.vec_child_char.vocabulary_)
                + (len(self.vec_parent_word.vocabulary_) if self.co_parent_vocab_ else 0)
                + 1
            ),
        }


def gioi_han_minigame_moi_video(
    records: list[dict],
    indices: list[int],
    max_per_video: int | None,
    seed: int = SEED,
) -> list[int]:
    """Giới hạn tối đa `max_per_video` bình luận minigame cho mỗi video trong tập huấn luyện.

    Không đụng tới bình luận không phải minigame và không bao giờ áp dụng lên tập valid.
    """
    if max_per_video is None or max_per_video <= 0:
        return list(indices)
    giu: list[int] = []
    mg_theo_vid: dict[str, list[int]] = defaultdict(list)
    for i in indices:
        if records[i].get("la_minigame"):
            mg_theo_vid[records[i]["video_id"]].append(i)
        else:
            giu.append(i)
    for vid in sorted(mg_theo_vid):
        ds = mg_theo_vid[vid]
        if len(ds) <= max_per_video:
            giu.extend(ds)
        else:
            rng = random.Random(f"mg|{seed}|{vid}")
            giu.extend(rng.sample(ds, max_per_video))
    giu.sort()
    return giu


def tim_nguong_f1_tot_nhat(
    y_true: np.ndarray,
    probs: np.ndarray,
    min_thr: float = 0.05,
    max_thr: float = 0.95,
    mac_dinh: float = 0.5,
) -> tuple[float, float]:
    """Quét chính xác ngưỡng tối ưu F1 trong [min_thr, max_thr] cho 1 nhãn nhị phân (lấy điểm giữa tạo biên an toàn)."""
    y = np.asarray(y_true, dtype=np.int8)
    p = np.asarray(probs, dtype=np.float64)
    tong_duong = int(y.sum())
    if tong_duong == 0:
        return float(mac_dinh), 0.0

    thu_tu = np.argsort(-p, kind="mergesort")
    p_sx = p[thu_tu]
    y_sx = y[thu_tu]
    tp = np.cumsum(y_sx)
    du_doan = np.arange(1, len(y_sx) + 1)
    cuoi = np.r_[p_sx[1:] != p_sx[:-1], True]
    p_u_all, tp_u_all, dd_u_all = p_sx[cuoi], tp[cuoi], du_doan[cuoi]

    hop_le_idx = np.flatnonzero((p_u_all >= min_thr) & (p_u_all <= max_thr))
    if len(hop_le_idx) == 0:
        f_def = float(f1_score(y, (p >= mac_dinh).astype(int), zero_division=0))
        return float(mac_dinh), f_def

    mau = dd_u_all[hop_le_idx] + tong_duong
    f1_arr = np.where(mau > 0, 2.0 * tp_u_all[hop_le_idx] / mau, 0.0)
    best_rel = int(np.argmax(f1_arr))
    if float(f1_arr[best_rel]) <= 0.0:
        return float(mac_dinh), 0.0
    best_abs = int(hop_le_idx[best_rel])
    if best_abs + 1 < len(p_u_all):
        thr_giua = 0.5 * (float(p_u_all[best_abs]) + float(p_u_all[best_abs + 1]))
    else:
        thr_giua = float(p_u_all[best_abs])
    return float(np.clip(thr_giua, min_thr, max_thr)), float(f1_arr[best_rel])


def tinh_chi_so_nhanh(
    y_true_56: np.ndarray,
    probs_56: np.ndarray,
    thresholds: np.ndarray,
    p_dien_thoai: np.ndarray | None = None,
    thr_dien_thoai: float | None = None,
) -> dict[str, float]:
    """Tính nhanh các chỉ số cốt lõi trên 56 nhãn, 14 khía cạnh, nhãn hiếm (bh, khac) và Brier score."""
    y_pred_56 = (probs_56 >= thresholds[None, :]).astype(np.int8)
    if p_dien_thoai is not None and thr_dien_thoai is not None:
        cong = (p_dien_thoai >= thr_dien_thoai).astype(np.int8)[:, None]
        y_pred_56 = y_pred_56 * cong

    micro_f1_56 = float(f1_score(y_true_56.ravel(), y_pred_56.ravel(), zero_division=0))
    f1_tung_56 = [
        float(f1_score(y_true_56[:, j], y_pred_56[:, j], zero_division=0))
        for j in range(y_true_56.shape[1])
        if y_true_56[:, j].sum() > 0
    ]
    macro_f1_56 = float(np.mean(f1_tung_56)) if f1_tung_56 else 0.0

    n_rows = y_true_56.shape[0]
    y_true_14 = y_true_56.reshape(n_rows, len(FL.DIM2_LABELS), len(FL.ATTITUDES)).max(axis=2)
    y_pred_14 = y_pred_56.reshape(n_rows, len(FL.DIM2_LABELS), len(FL.ATTITUDES)).max(axis=2)
    micro_f1_14 = float(f1_score(y_true_14.ravel(), y_pred_14.ravel(), zero_division=0))
    f1_14 = [
        float(f1_score(y_true_14[:, a], y_pred_14[:, a], zero_division=0))
        for a in range(len(FL.DIM2_LABELS))
        if y_true_14[:, a].sum() > 0
    ]
    macro_f1_14 = float(np.mean(f1_14)) if f1_14 else 0.0

    # Theo dõi riêng F1 2 nhãn hiếm bh & khac (chiều 2)
    idx_bh = FL.DIM2_LABELS.index("bao_hanh_sua_chua")
    idx_khac = FL.DIM2_LABELS.index("khac")
    f1_bh = float(f1_score(y_true_14[:, idx_bh], y_pred_14[:, idx_bh], zero_division=0))
    f1_khac = float(f1_score(y_true_14[:, idx_khac], y_pred_14[:, idx_khac], zero_division=0))

    micro_ap_56 = float(average_precision_score(y_true_56.ravel(), probs_56.ravel()))
    brier_56 = float(brier_score_loss(y_true_56.ravel(), np.clip(probs_56.ravel(), 0.0, 1.0)))

    return {
        "micro_f1_56": micro_f1_56,
        "macro_f1_56_active": macro_f1_56,
        "micro_f1_14": micro_f1_14,
        "macro_f1_14": macro_f1_14,
        "f1_bao_hanh": f1_bh,
        "f1_khac": f1_khac,
        "micro_ap_56": micro_ap_56,
        "brier_56": brier_56,
    }


def _fit_mot_nhan(X, y_col, C: float, class_weight: str | None, sample_weight, seed: int) -> BoPhanLoaiNhiPhanLR:
    return BoPhanLoaiNhiPhanLR(C=C, class_weight=class_weight, seed=seed).fit(X, y_col, sample_weight=sample_weight)


class MoHinhAbsaTfidf:
    """Mô hình ABSA TF-IDF + 56 bộ LR nhị phân (+ bộ LR chiều 1 dien_thoai & quảng cáo), xuất confidence ∈ [0, 1]."""

    def __init__(
        self,
        truong_chu: str = "text_norm",
        C: float = 1.0,
        class_weight: str | None = None,
        rare_balanced: bool = False,
        dung_cong_dien_thoai: bool = False,
        thr_dien_thoai: float = 0.5,
        max_features_word: int = 100_000,
        max_features_char: int = 80_000,
        max_features_parent: int = 30_000,
        min_df_word: int = 3,
        min_df_char: int = 5,
        min_df_parent: int = 3,
        n_jobs: int = 4,
        seed: int = SEED,
    ):
        self.model_version = ABSA_TFIDF_VERSION
        self.truong_chu = truong_chu
        self.C = float(C)
        self.class_weight = class_weight
        self.rare_balanced = bool(rare_balanced)
        self.dung_cong_dien_thoai = bool(dung_cong_dien_thoai)
        self.thr_dien_thoai = float(thr_dien_thoai)
        self.n_jobs = int(n_jobs)
        self.seed = int(seed)

        self.bo_dac_trung = BoTrichDacTrungTfidf(
            truong_chu=truong_chu,
            max_features_word=max_features_word,
            max_features_char=max_features_char,
            max_features_parent=max_features_parent,
            min_df_word=min_df_word,
            min_df_char=min_df_char,
            min_df_parent=min_df_parent,
        )
        self.bo_lr_56: list[BoPhanLoaiNhiPhanLR] = []
        self.bo_lr_dien_thoai: BoPhanLoaiNhiPhanLR | None = None
        self.bo_lr_quang_cao: BoPhanLoaiNhiPhanLR | None = None
        self.thresholds_56: np.ndarray = np.full(len(NHAN_56), 0.5, dtype=np.float64)
        self.thr_quang_cao: float = 0.5

    def _cw_cho_nhan(self, j: int) -> str | None:
        if self.rare_balanced and j in CHI_SO_NHAN_HIEM_56:
            return "balanced"
        return self.class_weight

    def fit_tu_ma_tran(
        self,
        X,
        y_56: np.ndarray,
        y_dien_thoai: np.ndarray | None = None,
        y_quang_cao: np.ndarray | None = None,
        sample_weight: np.ndarray | None = None,
    ) -> "MoHinhAbsaTfidf":
        """Huấn luyện 56 bộ LR (+ bộ LR chiều 1 và quảng cáo) trên ma trận đặc trưng X đã tạo sẵn."""
        if self.n_jobs > 1:
            self.bo_lr_56 = Parallel(n_jobs=self.n_jobs, prefer="threads")(
                delayed(_fit_mot_nhan)(X, y_56[:, j], self.C, self._cw_cho_nhan(j), sample_weight, self.seed + j)
                for j in range(len(NHAN_56))
            )
        else:
            self.bo_lr_56 = [
                _fit_mot_nhan(X, y_56[:, j], self.C, self._cw_cho_nhan(j), sample_weight, self.seed + j)
                for j in range(len(NHAN_56))
            ]

        if y_dien_thoai is not None:
            self.bo_lr_dien_thoai = BoPhanLoaiNhiPhanLR(
                C=self.C, class_weight=self.class_weight, seed=self.seed + 999
            ).fit(X, y_dien_thoai, sample_weight=sample_weight)
        else:
            self.bo_lr_dien_thoai = None

        if y_quang_cao is not None:
            # Quảng cáo là nhãn hiếm (~691 câu) -> luôn dùng class_weight='balanced' kèm hiệu chỉnh prior-odds
            self.bo_lr_quang_cao = BoPhanLoaiNhiPhanLR(
                C=self.C, class_weight="balanced", seed=self.seed + 1999
            ).fit(X, y_quang_cao, sample_weight=sample_weight)
        else:
            self.bo_lr_quang_cao = None
        return self

    def fit(
        self,
        records: list[dict],
        y_56: np.ndarray,
        y_dien_thoai: np.ndarray | None = None,
        y_quang_cao: np.ndarray | None = None,
        sample_weight: np.ndarray | None = None,
    ) -> "MoHinhAbsaTfidf":
        X = self.bo_dac_trung.fit_transform(records)
        return self.fit_tu_ma_tran(
            X, y_56, y_dien_thoai=y_dien_thoai, y_quang_cao=y_quang_cao, sample_weight=sample_weight
        )

    def predict_proba_tu_ma_tran(self, X) -> tuple[np.ndarray, np.ndarray | None, np.ndarray | None]:
        probs_56 = np.column_stack([clf.du_doan_xac_suat(X) for clf in self.bo_lr_56])
        p_d = self.bo_lr_dien_thoai.du_doan_xac_suat(X) if self.bo_lr_dien_thoai is not None else None
        p_qc = self.bo_lr_quang_cao.du_doan_xac_suat(X) if self.bo_lr_quang_cao is not None else None
        return probs_56, p_d, p_qc

    def predict_proba(self, records: list[dict]) -> tuple[np.ndarray, np.ndarray | None, np.ndarray | None]:
        X = self.bo_dac_trung.transform(records)
        return self.predict_proba_tu_ma_tran(X)

    def toi_uu_nguong(
        self,
        y_val_56: np.ndarray,
        probs_val_56: np.ndarray,
        y_val_d: np.ndarray | None = None,
        p_val_d: np.ndarray | None = None,
        y_val_qc: np.ndarray | None = None,
        p_val_qc: np.ndarray | None = None,
    ) -> dict:
        """Tối ưu 56 ngưỡng trên dự đoán OOF (và thử bật/tắt cổng lọc chiều 1 + ngưỡng quảng cáo)."""
        nguong = np.full(len(NHAN_56), 0.5, dtype=np.float64)
        for j in range(len(NHAN_56)):
            thr, _ = tim_nguong_f1_tot_nhat(y_val_56[:, j], probs_val_56[:, j])
            nguong[j] = thr
        self.thresholds_56 = nguong

        if y_val_qc is not None and p_val_qc is not None:
            thr_qc, _ = tim_nguong_f1_tot_nhat(y_val_qc, p_val_qc)
            self.thr_quang_cao = float(thr_qc)

        diem_khong_cong = tinh_chi_so_nhanh(y_val_56, probs_val_56, self.thresholds_56)
        ket_qua_cong = {"bat_cong": False, "thr_dien_thoai": None, "khong_cong": diem_khong_cong}

        if y_val_d is not None and p_val_d is not None:
            best_thr_d = None
            best_diem = diem_khong_cong
            for thr_d in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
                diem = tinh_chi_so_nhanh(y_val_56, probs_val_56, self.thresholds_56, p_val_d, thr_d)
                if diem["micro_f1_56"] > best_diem["micro_f1_56"] + 1e-4:
                    best_diem = diem
                    best_thr_d = thr_d
            if best_thr_d is not None:
                self.dung_cong_dien_thoai = True
                self.thr_dien_thoai = float(best_thr_d)
                ket_qua_cong.update({"bat_cong": True, "thr_dien_thoai": float(best_thr_d), "co_cong": best_diem})
            else:
                self.dung_cong_dien_thoai = False
                self.thr_dien_thoai = 0.5
        return ket_qua_cong

    def predict(self, records: list[dict]) -> list[dict[str, Any]]:
        """Dự đoán các cặp (aspect, sentiment, confidence) với confidence ∈ [0, 1] đúng contract v3."""
        if not records:
            return []
        probs_56, p_d, p_qc = self.predict_proba(records)
        ket_qua = []
        for i in range(len(records)):
            prob_d = float(np.clip(p_d[i], 0.0, 1.0)) if p_d is not None else 1.0
            prob_qc = float(np.clip(p_qc[i], 0.0, 1.0)) if p_qc is not None else 0.0
            qua_cong = (not self.dung_cong_dien_thoai) or (prob_d >= self.thr_dien_thoai)
            du_doan = []
            if qua_cong:
                for j, (aspect, sentiment) in enumerate(NHAN_56):
                    conf = float(np.clip(probs_56[i, j], 0.0, 1.0))
                    if conf >= float(self.thresholds_56[j]):
                        du_doan.append({
                            "aspect": aspect,
                            "sentiment": sentiment,
                            "confidence": round(conf, 4),
                        })
            ket_qua.append({
                "la_dien_thoai": bool(du_doan) if not self.dung_cong_dien_thoai else (qua_cong and bool(du_doan)),
                "p_dien_thoai": round(prob_d, 4),
                "p_quang_cao": round(prob_qc, 4),
                "la_quang_cao": bool(p_qc is not None and prob_qc >= self.thr_quang_cao),
                "du_doan": du_doan,
            })
        return ket_qua


def doc_phan_hoc_jsonl(path: Path) -> tuple[list[dict], np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Đọc phan_hoc.jsonl -> (records, y_56, y_dien_thoai, y_quang_cao, phan, video_ids)."""
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    y_56 = np.asarray([vector_56(r["cap_nhan"]) for r in records], dtype=np.int8)
    y_d = np.asarray([int(r["la_dien_thoai"]) for r in records], dtype=np.int8)
    y_qc = np.asarray([int(r.get("la_quang_cao", 0)) for r in records], dtype=np.int8)
    phan = np.asarray([int(r["phan"]) for r in records], dtype=np.int8)
    vids = np.asarray([r["video_id"] for r in records])
    return records, y_56, y_d, y_qc, phan, vids


def _tom_tat_5_vong(
    y_56: np.ndarray,
    probs_oof: np.ndarray,
    phan: np.ndarray,
    hop_le_oof: np.ndarray,
    thresholds: np.ndarray,
    p_d_oof: np.ndarray | None = None,
    thr_d: float | None = None,
) -> dict[str, Any]:
    """Tính điểm trên từng vòng (1..5), mean ± std của 5 vòng, và điểm gộp OOF (chỉ trên dòng không trùng)."""
    tung_vong = {}
    for k in range(1, SO_PHAN + 1):
        m = (phan == k) & hop_le_oof
        if not np.any(m):
            continue
        tung_vong[str(k)] = tinh_chi_so_nhanh(
            y_56[m],
            probs_oof[m],
            thresholds,
            p_d_oof[m] if p_d_oof is not None else None,
            thr_d,
        )

    cac_khoa = ("micro_f1_56", "macro_f1_56_active", "micro_f1_14", "macro_f1_14",
                "f1_bao_hanh", "f1_khac", "micro_ap_56", "brier_56")
    mean_std = {}
    for key in cac_khoa:
        vals = [v[key] for v in tung_vong.values()]
        mean_std[key] = {
            "mean": round(float(np.mean(vals)), 5),
            "std": round(float(np.std(vals)), 5),
        }

    oof_gop = tinh_chi_so_nhanh(
        y_56[hop_le_oof],
        probs_oof[hop_le_oof],
        thresholds,
        p_d_oof[hop_le_oof] if p_d_oof is not None else None,
        thr_d,
    )
    return {
        "oof_gop": {k: round(v, 5) for k, v in oof_gop.items()},
        "trung_binh_5_vong": mean_std,
        "theo_vong": {fk: {k: round(v, 5) for k, v in fv.items()} for fk, fv in tung_vong.items()},
    }


def _chuan_bi_5_vong(
    records: list[dict],
    phan: np.ndarray,
    truong_chu: str = "text_norm",
    cap_minigame: int | None = None,
    seed: int = SEED,
) -> tuple[list[dict], np.ndarray]:
    """Chuẩn bị chỉ số train/valid, khử trùng văn bản từng vòng và fit ma trận TF-IDF đúng 1 lần mỗi vòng."""
    n = len(records)
    hop_le_oof = np.zeros(n, dtype=bool)
    cac_vong = []
    for k in range(1, SO_PHAN + 1):
        idx_tr_goc = [i for i in range(n) if phan[i] != k]
        idx_va = [i for i in range(n) if phan[i] == k]
        tr_rows_goc = [records[i] for i in idx_tr_goc]
        va_rows = [records[i] for i in idx_va]
        mask_va, tk_trung = loc_trung_vong(tr_rows_goc, va_rows)
        for i_g, ok in zip(idx_va, mask_va):
            hop_le_oof[i_g] = ok

        idx_tr = gioi_han_minigame_moi_video(records, idx_tr_goc, cap_minigame, seed=seed + k)
        bo_dt = BoTrichDacTrungTfidf(truong_chu=truong_chu)
        x_tr = bo_dt.fit_transform([records[i] for i in idx_tr])
        x_va = bo_dt.transform(va_rows)
        cac_vong.append({
            "k": k,
            "idx_tr": np.asarray(idx_tr, dtype=np.int64),
            "idx_va": np.asarray(idx_va, dtype=np.int64),
            "x_tr": x_tr,
            "x_va": x_va,
            "khu_trung": tk_trung,
            "so_train_sau_cap": len(idx_tr),
        })
    return cac_vong, hop_le_oof


def _chay_oof_5_vong(
    cac_vong: list[dict],
    y_56: np.ndarray,
    y_d: np.ndarray,
    y_qc: np.ndarray,
    C: float,
    rare_balanced: bool = False,
    n_jobs: int = 4,
    seed: int = SEED,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chạy đủ 5 vòng trên ma trận TF-IDF đã dựng sẵn, trả (probs_oof_56, p_d_oof, p_qc_oof)."""
    n = len(y_56)
    probs_oof = np.zeros((n, len(NHAN_56)), dtype=np.float64)
    p_d_oof = np.zeros(n, dtype=np.float64)
    p_qc_oof = np.zeros(n, dtype=np.float64)
    for v in cac_vong:
        mh = MoHinhAbsaTfidf(C=C, rare_balanced=rare_balanced, n_jobs=n_jobs, seed=seed + v["k"] * 100)
        mh.fit_tu_ma_tran(v["x_tr"], y_56[v["idx_tr"]], y_d[v["idx_tr"]], y_qc[v["idx_tr"]])
        pr56, pd, pqc = mh.predict_proba_tu_ma_tran(v["x_va"])
        probs_oof[v["idx_va"]] = pr56
        if pd is not None:
            p_d_oof[v["idx_va"]] = pd
        if pqc is not None:
            p_qc_oof[v["idx_va"]] = pqc
    return probs_oof, p_d_oof, p_qc_oof


def chay(
    data_dir: Path = DATA_DIR_MAC_DINH,
    artifact_dir: Path = ARTIFACT_DIR_MAC_DINH,
    cs: list[float] | None = None,
    cap_minigame: int = 30,
    n_jobs: int = 4,
    seed: int = SEED,
) -> dict:
    """Chạy đầy đủ Bước 3 (5-fold CV trên phan_hoc) và Bước 4 (train bản chốt trên cả 5 phần)."""
    t0 = time.time()
    cs = cs or [0.3, 1.0, 3.0]
    hoc_path = data_dir / "phan_hoc.jsonl"
    manifest_path = data_dir / "dataset_manifest.json"
    records, y_56, y_d, y_qc, phan, vids = doc_phan_hoc_jsonl(hoc_path)

    print(
        f"Nạp phần học ({hoc_path.name}): {len(records):,} câu ({len(set(vids)):,} video, {SO_PHAN} phần dùng chung)",
        file=sys.stderr,
        flush=True,
    )

    # ---- Giai đoạn 1: Dựng ma trận TF-IDF 5 vòng (1 lần duy nhất) & chọn C ∈ cs -----------------------
    print(f"\n[1/4] Dựng ma trận TF-IDF cho {SO_PHAN} phần (khử trùng văn bản từng vòng) và quét C ∈ {cs}...",
          file=sys.stderr, flush=True)
    vong_goc, hop_le_oof = _chuan_bi_5_vong(records, phan, truong_chu="text_norm", cap_minigame=None, seed=seed)
    print(
        f"  OOF hợp lệ (sau khử trùng từng vòng): {int(hop_le_oof.sum()):,} / {len(records):,} câu "
        f"(loại {int((~hop_le_oof).sum()):,} câu lặp giữa train-fold và val-fold)",
        file=sys.stderr,
        flush=True,
    )

    cv_theo_c: dict[str, dict] = {}
    oof_theo_c: dict[float, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    best_c = cs[0]
    best_ap = -1.0

    for C in cs:
        pr56, pd, pqc = _chay_oof_5_vong(vong_goc, y_56, y_d, y_qc, C=C, rare_balanced=False, n_jobs=n_jobs, seed=seed)
        oof_theo_c[C] = (pr56, pd, pqc)
        # Tính AP và Brier theo từng vòng (không phụ thuộc ngưỡng)
        aps, briers = [], []
        for k in range(1, SO_PHAN + 1):
            m = (phan == k) & hop_le_oof
            aps.append(float(average_precision_score(y_56[m].ravel(), pr56[m].ravel())))
            briers.append(float(brier_score_loss(y_56[m].ravel(), np.clip(pr56[m].ravel(), 0.0, 1.0))))
        mean_ap = float(np.mean(aps))
        cv_theo_c[str(C)] = {
            "micro_ap_56_mean": round(mean_ap, 5),
            "micro_ap_56_std": round(float(np.std(aps)), 5),
            "brier_56_mean": round(float(np.mean(briers)), 5),
            "brier_56_std": round(float(np.std(briers)), 5),
        }
        print(
            f"  [5-fold CV] C={C:<4} → micro-AP = {mean_ap:.4f} ± {np.std(aps):.4f} | "
            f"Brier = {np.mean(briers):.5f} ± {np.std(briers):.5f}",
            file=sys.stderr,
            flush=True,
        )
        if mean_ap > best_ap:
            best_ap = mean_ap
            best_c = C
    print(f"→ Chọn C = {best_c}", file=sys.stderr, flush=True)

    # ---- Giai đoạn 2: So sánh 3 phương án xử lý nhãn hiếm & minigame trên đúng 5 vòng -----------------
    print(
        f"\n[2/4] So sánh xử lý nhãn hiếm (bh, khac) và giới hạn minigame (≤ {cap_minigame}/video) trên 5 vòng...",
        file=sys.stderr,
        flush=True,
    )
    pr_base, pd_base, pqc_base = oof_theo_c[best_c]

    # Biến thể 2: rare_balanced — chỉ fit lại đúng 8 nhãn của bao_hanh_sua_chua và khac (tái sử dụng 48 nhãn còn lại!)
    pr_rare = pr_base.copy()
    for v in vong_goc:
        for j in CHI_SO_NHAN_HIEM_56:
            clf = BoPhanLoaiNhiPhanLR(C=best_c, class_weight="balanced", seed=seed + v["k"] * 100 + j)
            clf.fit(v["x_tr"], y_56[v["idx_tr"], j])
            pr_rare[v["idx_va"], j] = clf.du_doan_xac_suat(v["x_va"])

    # Biến thể 3: cap_minigame — giới hạn số câu minigame mỗi video trong train-fold (không đụng val-fold)
    vong_cap, _ = _chuan_bi_5_vong(records, phan, truong_chu="text_norm", cap_minigame=cap_minigame, seed=seed)
    pr_cap, pd_cap, pqc_cap = _chay_oof_5_vong(
        vong_cap, y_56, y_d, y_qc, C=best_c, rare_balanced=False, n_jobs=n_jobs, seed=seed
    )

    ung_vien = [
        ("norm_base", False, None, pr_base, pd_base, pqc_base),
        ("norm_rare_balanced", True, None, pr_rare, pd_base, pqc_base),
        (f"norm_cap_minigame_{cap_minigame}", False, cap_minigame, pr_cap, pd_cap, pqc_cap),
    ]

    so_sanh_cv: dict[str, dict] = {}
    chon = None
    best_score = -1.0

    for ten, rare_bal, cap_mg, pr56, pd, pqc in ung_vien:
        mh_tam = MoHinhAbsaTfidf(C=best_c, rare_balanced=rare_bal, n_jobs=n_jobs, seed=seed)
        cong = mh_tam.toi_uu_nguong(
            y_56[hop_le_oof], pr56[hop_le_oof], y_d[hop_le_oof], pd[hop_le_oof], y_qc[hop_le_oof], pqc[hop_le_oof]
        )
        thr_d = mh_tam.thr_dien_thoai if mh_tam.dung_cong_dien_thoai else None
        tk = _tom_tat_5_vong(y_56, pr56, phan, hop_le_oof, mh_tam.thresholds_56, pd, thr_d)
        tb = tk["trung_binh_5_vong"]
        # Điểm quảng cáo (nhãn hiếm qc) trên OOF
        f1_qc = float(f1_score(y_qc[hop_le_oof], (pqc[hop_le_oof] >= mh_tam.thr_quang_cao).astype(int), zero_division=0))

        so_sanh_cv[ten] = {
            "rare_balanced": rare_bal,
            "cap_minigame": cap_mg,
            "bat_cong_dien_thoai": mh_tam.dung_cong_dien_thoai,
            "thr_dien_thoai": thr_d,
            "thr_quang_cao": round(mh_tam.thr_quang_cao, 4),
            "f1_quang_cao_oof": round(f1_qc, 5),
            **tk,
        }
        print(
            f"  {ten:<24} → 5-fold micro-F1(56)={tb['micro_f1_56']['mean']:.4f}±{tb['micro_f1_56']['std']:.4f} | "
            f"macro-F1(14)={tb['macro_f1_14']['mean']:.4f}±{tb['macro_f1_14']['std']:.4f} | "
            f"bh={tb['f1_bao_hanh']['mean']:.3f} | khac={tb['f1_khac']['mean']:.3f} | "
            f"qc={f1_qc:.3f} | Brier={tb['brier_56']['mean']:.5f}",
            file=sys.stderr,
            flush=True,
        )
        diem_chon = 0.6 * tb["micro_f1_56"]["mean"] + 0.4 * tb["macro_f1_14"]["mean"]
        if diem_chon > best_score:
            best_score = diem_chon
            chon = {
                "ten": ten,
                "rare_balanced": rare_bal,
                "cap_minigame": cap_mg,
                "thresholds_56": mh_tam.thresholds_56.copy(),
                "dung_cong_dien_thoai": mh_tam.dung_cong_dien_thoai,
                "thr_dien_thoai": mh_tam.thr_dien_thoai,
                "thr_quang_cao": mh_tam.thr_quang_cao,
                "probs_oof": pr56,
                "p_d_oof": pd,
                "p_qc_oof": pqc,
                "tom_tat": so_sanh_cv[ten],
            }

    assert chon is not None
    print(f"\n[3/4] Chọn cấu hình tốt nhất ở 5 vòng CV: {chon['ten']}", file=sys.stderr, flush=True)

    # ---- Giai đoạn 3 (Bước 4 của nhóm): Train bản chốt trên CẢ 5 PHẦN (100% phần học) ----------------
    print(f"[4/4] Train bản chốt trên cả {SO_PHAN} phần ({len(records):,} câu, {len(set(vids)):,} video)...",
          file=sys.stderr, flush=True)
    idx_all = gioi_han_minigame_moi_video(records, list(range(len(records))), chon["cap_minigame"], seed=seed)
    records_final = [records[i] for i in idx_all]

    mo_hinh_chot = MoHinhAbsaTfidf(
        truong_chu="text_norm",
        C=best_c,
        class_weight=None,
        rare_balanced=chon["rare_balanced"],
        dung_cong_dien_thoai=chon["dung_cong_dien_thoai"],
        thr_dien_thoai=chon["thr_dien_thoai"],
        n_jobs=n_jobs,
        seed=seed,
    )
    mo_hinh_chot.fit(records_final, y_56[idx_all], y_d[idx_all], y_qc[idx_all])
    mo_hinh_chot.thresholds_56 = chon["thresholds_56"]
    mo_hinh_chot.thr_quang_cao = chon["thr_quang_cao"]

    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_dir / "model.joblib"
    tam_model = model_path.with_name(model_path.name + ".tmp")
    joblib.dump(mo_hinh_chot, tam_model, compress=3)
    os.replace(tam_model, model_path)

    # Lưu dự đoán OOF của cấu hình thắng để evaluate_val phân tích chi tiết 14 khía cạnh / 4 thái độ / lỗi
    oof_path = artifact_dir / "oof_predictions.npz"
    tam_oof = artifact_dir / "oof_predictions.tmp.npz"
    np.savez_compressed(
        tam_oof,
        probs_56=chon["probs_oof"].astype(np.float32),
        p_dien_thoai=chon["p_d_oof"].astype(np.float32),
        p_quang_cao=chon["p_qc_oof"].astype(np.float32),
        hop_le_oof=hop_le_oof,
        phan=phan,
    )
    os.replace(tam_oof, oof_path)

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    metadata = {
        "model_version": ABSA_TFIDF_VERSION,
        "split_version": manifest_data.get("split_version", "split-2.0"),
        "ngay_huan_luyen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "thoi_gian_chay_giay": round(time.time() - t0, 1),
        "LUU_Y": (
            "Điểm 5 vòng CV so với nhãn LLM chỉ dùng để chọn cấu hình và 56 ngưỡng (số liệu minh họa), "
            "không thay cho điểm thi 1 lần trên tập Test người gán (~1.002 bình luận). "
            "Bản model.joblib cuối cùng đã train lại trên toàn bộ 5 phần học."
        ),
        "du_lieu": {
            "dataset_version": manifest_data.get("dataset_version"),
            "phan_hoc_jsonl": {"so_dong": len(records), "so_video": len(set(vids)), "sha256": sha256(hoc_path)},
            "so_dong_train_ban_chot": len(records_final),
            "so_dong_oof_hop_le": int(hop_le_oof.sum()),
            "so_dong_loai_do_trung_oof": int((~hop_le_oof).sum()),
            "nguon_tu_manifest": manifest_data.get("nguon", {}),
        },
        "cau_hinh_chon": {
            "ten": chon["ten"],
            "C": best_c,
            "truong_chu": "text_norm",
            "class_weight": None,
            "rare_balanced_bh_khac": chon["rare_balanced"],
            "quang_cao_balanced": True,
            "cap_minigame_moi_video": chon["cap_minigame"],
            "hieu_chinh_xac_suat": "natural_logistic_proba + prior_odds_correction_cho_lop_balanced",
            "dung_cong_dien_thoai": mo_hinh_chot.dung_cong_dien_thoai,
            "thr_dien_thoai": mo_hinh_chot.thr_dien_thoai if mo_hinh_chot.dung_cong_dien_thoai else None,
            "thr_quang_cao": round(mo_hinh_chot.thr_quang_cao, 4),
            "dac_trung_tfidf": mo_hinh_chot.bo_dac_trung.thong_tin(),
            "seed": seed,
        },
        "chon_C_5_vong_cv": cv_theo_c,
        "so_sanh_5_vong_cv_minh_hoa": so_sanh_cv,
        "ket_qua_chon_5_vong_minh_hoa": chon["tom_tat"],
        "danh_sach_56_nhan": list(TEN_NHAN_56),
        "nguong_56": {ten: round(float(thr), 4) for ten, thr in zip(TEN_NHAN_56, mo_hinh_chot.thresholds_56)},
        "model_file": {
            "file": model_path.name,
            "sha256": sha256(model_path),
            "size_bytes": model_path.stat().st_size,
        },
    }
    meta_path = artifact_dir / "metadata.json"
    tam_meta = meta_path.with_name(meta_path.name + ".tmp")
    tam_meta.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam_meta, meta_path)
    return metadata


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="5-fold CV (split-2.0) và train bản chốt ABSA TF-IDF + LR")
    p.add_argument("--data-dir", type=Path, default=DATA_DIR_MAC_DINH)
    p.add_argument("--artifact-dir", type=Path, default=ARTIFACT_DIR_MAC_DINH)
    p.add_argument("--cs", default="0.3,1.0,3.0")
    p.add_argument("--cap-minigame", type=int, default=30)
    p.add_argument("--n-jobs", type=int, default=4)
    p.add_argument("--seed", type=int, default=SEED)
    a = p.parse_args(argv)
    cs = [float(x.strip()) for x in a.cs.split(",") if x.strip()]
    meta = chay(a.data_dir, a.artifact_dir, cs=cs, cap_minigame=a.cap_minigame, n_jobs=a.n_jobs, seed=a.seed)
    tb = meta["ket_qua_chon_5_vong_minh_hoa"]["trung_binh_5_vong"]
    print(
        f"\nHoàn tất 5-fold CV + train bản chốt ({meta['thoi_gian_chay_giay']}s) → {a.artifact_dir}\n"
        f"  Cấu hình chọn : {meta['cau_hinh_chon']['ten']} (C={meta['cau_hinh_chon']['C']}, "
        f"cổng_D={meta['cau_hinh_chon']['dung_cong_dien_thoai']})\n"
        f"  5-fold (minh họa): micro-F1(56)={tb['micro_f1_56']['mean']:.4f}±{tb['micro_f1_56']['std']:.4f} | "
        f"macro-F1(14)={tb['macro_f1_14']['mean']:.4f}±{tb['macro_f1_14']['std']:.4f} | "
        f"Brier={tb['brier_56']['mean']:.5f}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    # Gọi main qua module đã import đầy đủ để mọi lớp lưu trong model.joblib mang đường dẫn
    # `src.models.absa.tfidf.*` (không phải `__main__.*`), bảo đảm joblib.load() luôn chạy ở mọi script khác.
    from src.models.absa.tfidf import main as _main

    raise SystemExit(_main())
