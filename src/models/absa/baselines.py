"""Mục đích: Bộ bọc luật từ khóa mốc `rule-v1.1`, mô hình mốc TF-IDF + Hồi quy Logistic đa đầu ra và hàm tối ưu ngưỡng xác suất trên tập validation (Công việc 8, 9; docs/4-mo-hinh/dac-ta.md mục 1, 6); cập nhật lần cuối: 2026-12-02."""

from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from src.models.aspect import keywords as KC
from src.models.owner_defect import da_dung_may
from src.models.sentiment import rules as CX
from src.processing import chuan_hoa, tach_menh_de

from . import (
    ASPECTS,
    ATTITUDES,
    KC_PAIRS,
    KC_TO_IDX,
    PURPOSES,
    RELEVANCE,
    RELEVANCE_TO_IDX,
)
from .data import chuoi_cho_tfidf, ma_hoa_nhan


def du_doan_luat_moc(dong: list[dict]) -> dict[str, np.ndarray]:
    """Chạy luật từ khóa `rule-v1.1` ở cấp bình luận (cùng quy tắc gộp với `src/models/run.py`) để chấm điểm so sánh."""
    n = len(dong)
    kc_pred = np.zeros((n, len(KC_PAIRS)), dtype=np.int32)
    lq_pred = np.full(n, RELEVANCE_TO_IDX["khong_xac_dinh"], dtype=np.int64)
    dd_pred = np.zeros(n, dtype=np.int32)

    for i, r in enumerate(dong):
        text_clean = (r.get("binh_luan") or "").strip()
        if not text_clean:
            continue
        menh_de = tach_menh_de(text_clean)
        nhom: dict[str, set[str]] = {}
        for md in menh_de:
            cac_kc = KC.khia_canh(md["text"])
            if not cac_kc:
                continue
            cx = CX.cam_xuc(md.get("text_norm") or "")
            for ma_kc in cac_kc:
                nhom.setdefault(ma_kc, set()).add(cx)

        if nhom:
            lq_pred[i] = RELEVANCE_TO_IDX["dien_thoai"]
        for ma_kc, tap_cx in nhom.items():
            giu = {c for c in tap_cx if c != CX.NEU} or tap_cx
            for cx in giu:
                idx = KC_TO_IDX.get((ma_kc, cx))
                if idx is not None:
                    kc_pred[i, idx] = 1
        if da_dung_may(chuan_hoa(text_clean)):
            dd_pred[i] = 1

    return {"kc": kc_pred, "lq": lq_pred, "dd": dd_pred}


def _f1_nhanh(yt: np.ndarray, yp: np.ndarray) -> float:
    tp = float(np.sum((yt == 1) & (yp == 1)))
    fp = float(np.sum((yt == 0) & (yp == 1)))
    fn = float(np.sum((yt == 1) & (yp == 0)))
    mau = 2.0 * tp + fp + fn
    return (2.0 * tp / mau) if mau > 0 else 0.0


def toi_uu_nguong(
    kc_true: np.ndarray,
    kc_prob: np.ndarray,
    lq_prob: np.ndarray | None = None,
    so_ca_toi_thieu: int = 5,
) -> dict:
    """Tìm ngưỡng xác suất riêng cho từng đầu ra trong 56 đầu ra và cổng lọc `dien_thoai` trên tập validation.

    Không bao giờ chạy hàm này trên tập test (docs/4-mo-hinh/dac-ta.md mục 6, 9).
    """
    yt = (kc_true > 0.5).astype(np.int32)
    luoi = np.linspace(0.08, 0.82, 38)
    nguong_kc = np.full(kc_prob.shape[1], 0.50, dtype=np.float32)

    for j in range(kc_prob.shape[1]):
        if int(yt[:, j].sum()) < so_ca_toi_thieu:
            continue
        tot_nhat_f1 = -1.0
        tot_nhat_t = 0.50
        cot_p = kc_prob[:, j]
        cot_y = yt[:, j]
        for t in luoi:
            diem = _f1_nhanh(cot_y, (cot_p >= t).astype(np.int32))
            if diem > tot_nhat_f1 or (abs(diem - tot_nhat_f1) < 1e-9 and abs(t - 0.5) < abs(tot_nhat_t - 0.5)):
                tot_nhat_f1 = diem
                tot_nhat_t = float(t)
        nguong_kc[j] = tot_nhat_t

    nguong_dt = 0.0
    if lq_prob is not None:
        idx_dt = RELEVANCE_TO_IDX["dien_thoai"]
        p_dt = lq_prob[:, idx_dt]
        idx_44 = [KC_TO_IDX[(a, t)] for a in ASPECTS for t in ATTITUDES]
        nen = (kc_prob >= nguong_kc[None, :]).astype(np.int32)
        f1_khong_cong = _f1_nhanh(yt[:, idx_44].ravel(), nen[:, idx_44].ravel())
        tot_f1 = f1_khong_cong
        for t_dt in (0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
            co_cong = nen.copy()
            co_cong[p_dt < t_dt] = 0
            f1_moi = _f1_nhanh(yt[:, idx_44].ravel(), co_cong[:, idx_44].ravel())
            if f1_moi > tot_f1 + 1e-5:
                tot_f1 = f1_moi
                nguong_dt = float(t_dt)

    return {
        "nguong_kc": [round(float(x), 4) for x in nguong_kc],
        "nguong_dien_thoai": round(float(nguong_dt), 4),
    }


def ap_nguong(
    kc_prob: np.ndarray,
    cau_hinh_nguong: dict,
    lq_prob: np.ndarray | None = None,
) -> np.ndarray:
    """Biến xác suất `(N, 56)` thành nhãn nhị phân `(N, 56)` theo bộ ngưỡng đã chọn trên validation."""
    nguong_kc = np.asarray(cau_hinh_nguong["nguong_kc"], dtype=np.float32)
    ra = (kc_prob >= nguong_kc[None, :]).astype(np.int32)
    nguong_dt = float(cau_hinh_nguong.get("nguong_dien_thoai") or 0.0)
    if lq_prob is not None and nguong_dt > 0.0:
        idx_dt = RELEVANCE_TO_IDX["dien_thoai"]
        ra[lq_prob[:, idx_dt] < nguong_dt] = 0
    return ra


class _BoPhanLoaiNhiPhan:
    """Bộ phân loại nhị phân chịu được nhãn hằng (0 ca dương hoặc toàn bộ ca dương trên tập nhỏ)."""

    def __init__(self, c: float = 2.0, seed: int = 42):
        self.c = c
        self.seed = seed
        self.hang_so: float | None = None
        self.clf: LogisticRegression | None = None

    def fit(self, x, y: np.ndarray, sample_weight: np.ndarray | None = None) -> "_BoPhanLoaiNhiPhan":
        yb = (y > 0.5).astype(np.int32)
        so_duong = int(yb.sum())
        if so_duong == 0:
            self.hang_so = 0.0
        elif so_duong == len(yb):
            self.hang_so = 1.0
        else:
            self.clf = LogisticRegression(
                C=self.c,
                solver="lbfgs",
                max_iter=600,
                random_state=self.seed,
            )
            self.clf.fit(x, yb, sample_weight=sample_weight)
        return self

    def predict_proba_pos(self, x) -> np.ndarray:
        if self.hang_so is not None:
            return np.full(x.shape[0], self.hang_so, dtype=np.float32)
        assert self.clf is not None
        return self.clf.predict_proba(x)[:, 1].astype(np.float32)


class MoHinhTfidfLR:
    """Mô hình mốc TF-IDF (từ 1–2 gram + ký tự 3–5 gram) + Hồi quy Logistic cho toàn bộ đầu ra ABSA."""

    def __init__(self, c: float = 2.0, max_features_word: int = 60000, max_features_char: int = 80000, seed: int = 42):
        self.c = c
        self.max_features_word = max_features_word
        self.max_features_char = max_features_char
        self.seed = seed
        self.vectorizer = FeatureUnion(
            [
                (
                    "word",
                    TfidfVectorizer(
                        analyzer="word",
                        ngram_range=(1, 2),
                        min_df=2,
                        max_features=max_features_word,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "char",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        min_df=3,
                        max_features=max_features_char,
                        sublinear_tf=True,
                    ),
                ),
            ]
        )
        self.kc_models: list[_BoPhanLoaiNhiPhan] = []
        self.md_models: list[_BoPhanLoaiNhiPhan] = []
        self.dd_model: _BoPhanLoaiNhiPhan | None = None
        self.lq_model: LogisticRegression | None = None
        self.lq_classes: np.ndarray | None = None
        self.nguong: dict = {"nguong_kc": [0.5] * len(KC_PAIRS), "nguong_dien_thoai": 0.0}

    def fit(self, train_rows: list[dict], val_rows: list[dict] | None = None) -> dict:
        van_ban_tr = [chuoi_cho_tfidf(r) for r in train_rows]
        # Với dữ liệu giả rất nhỏ trong unit test, nới min_df về 1 nếu cần
        if len(van_ban_tr) < 20:
            for _, vec in self.vectorizer.transformer_list:
                vec.min_df = 1
        x_tr = self.vectorizer.fit_transform(van_ban_tr)
        dich_tr = ma_hoa_nhan(train_rows)
        sw = dich_tr["sample_weight"]

        self.kc_models = [
            _BoPhanLoaiNhiPhan(c=self.c, seed=self.seed).fit(x_tr, dich_tr["kc"][:, j], sample_weight=sw)
            for j in range(len(KC_PAIRS))
        ]
        self.md_models = [
            _BoPhanLoaiNhiPhan(c=self.c, seed=self.seed).fit(x_tr, dich_tr["md"][:, j], sample_weight=sw)
            for j in range(len(PURPOSES))
        ]
        self.dd_model = _BoPhanLoaiNhiPhan(c=self.c, seed=self.seed).fit(x_tr, dich_tr["dd"], sample_weight=sw)

        lop_co_mat = np.unique(dich_tr["lq"])
        self.lq_classes = lop_co_mat
        if len(lop_co_mat) >= 2:
            self.lq_model = LogisticRegression(
                C=self.c,
                solver="lbfgs",
                max_iter=600,
                random_state=self.seed,
            )
            self.lq_model.fit(x_tr, dich_tr["lq"], sample_weight=sw)

        if val_rows:
            prob_val = self.predict_proba(val_rows)
            dich_val = ma_hoa_nhan(val_rows)
            self.nguong = toi_uu_nguong(dich_val["kc"], prob_val["kc"], prob_val["lq"])
        return self.nguong

    def predict_proba(self, rows: list[dict]) -> dict[str, np.ndarray]:
        n = len(rows)
        if n == 0:
            return {
                "kc": np.zeros((0, len(KC_PAIRS)), dtype=np.float32),
                "lq": np.zeros((0, len(RELEVANCE)), dtype=np.float32),
                "md": np.zeros((0, len(PURPOSES)), dtype=np.float32),
                "dd": np.zeros(0, dtype=np.float32),
            }
        x = self.vectorizer.transform([chuoi_cho_tfidf(r) for r in rows])
        kc_p = np.column_stack([m.predict_proba_pos(x) for m in self.kc_models]).astype(np.float32)
        md_p = np.column_stack([m.predict_proba_pos(x) for m in self.md_models]).astype(np.float32)
        assert self.dd_model is not None
        dd_p = self.dd_model.predict_proba_pos(x)

        lq_p = np.zeros((n, len(RELEVANCE)), dtype=np.float32)
        if self.lq_model is not None and self.lq_classes is not None:
            raw_p = self.lq_model.predict_proba(x)
            for idx_cot, lop in enumerate(self.lq_classes):
                lq_p[:, int(lop)] = raw_p[:, idx_cot]
        elif self.lq_classes is not None and len(self.lq_classes) == 1:
            lq_p[:, int(self.lq_classes[0])] = 1.0
        return {"kc": kc_p, "lq": lq_p, "md": md_p, "dd": dd_p}

    def predict(self, rows: list[dict]) -> dict[str, np.ndarray]:
        prob = self.predict_proba(rows)
        kc_bin = ap_nguong(prob["kc"], self.nguong, prob["lq"])
        lq_cls = np.argmax(prob["lq"], axis=1).astype(np.int64)
        md_bin = (prob["md"] >= 0.5).astype(np.int32)
        dd_bin = (prob["dd"] >= 0.5).astype(np.int32)
        return {
            "kc": kc_bin,
            "kc_prob": prob["kc"],
            "lq": lq_cls,
            "lq_prob": prob["lq"],
            "md": md_bin,
            "dd": dd_bin,
        }

    def save(self, thu_muc: Path, metadata: dict) -> None:
        thu_muc = Path(thu_muc)
        thu_muc.mkdir(parents=True, exist_ok=True)
        tep_model = thu_muc / "model.joblib"
        tam_model = thu_muc / "model.joblib.tam"
        joblib.dump(self, tam_model)
        os.replace(tam_model, tep_model)

        tep_nguong = thu_muc / "thresholds.json"
        tam_nguong = thu_muc / "thresholds.json.tam"
        tam_nguong.write_text(json.dumps(self.nguong, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tam_nguong, tep_nguong)

        tep_meta = thu_muc / "metadata.json"
        tam_meta = thu_muc / "metadata.json.tam"
        tam_meta.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tam_meta, tep_meta)

    @staticmethod
    def load(thu_muc: Path) -> tuple["MoHinhTfidfLR", dict]:
        thu_muc = Path(thu_muc)
        mh: MoHinhTfidfLR = joblib.load(thu_muc / "model.joblib")
        meta = json.loads((thu_muc / "metadata.json").read_text(encoding="utf-8"))
        if (thu_muc / "thresholds.json").exists():
            mh.nguong = json.loads((thu_muc / "thresholds.json").read_text(encoding="utf-8"))
        return mh, meta
