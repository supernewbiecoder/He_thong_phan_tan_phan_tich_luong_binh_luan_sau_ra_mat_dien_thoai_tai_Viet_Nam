"""Mục đích: Hằng số, không gian nhãn và phiên bản dùng chung cho gói mô hình ABSA: mô hình đa nhiệm BERT, TF-IDF
(Công việc 8, 9) và mô hình mốc TF-IDF + hồi quy logistic theo split-2.0 (docs/4-mo-hinh/dac-ta.md); cập nhật lần cuối: 2026-12-05."""

from __future__ import annotations

from src.labeling.final_labels import (
    ASPECTS,
    ATTITUDES,
    COMPARISON,
    DIM2_LABELS,
    NAMES,
    NEGATIVE,
    NO_OPINION,
    NON_ASPECTS,
    OWNER,
    POSITIVE,
    PURPOSES,
    RELEVANCE,
    RESERVE,
    SPAM_PURPOSE,
)

ABSA_PIPELINE_VERSION = "absa-1.0"

# Mô hình mốc TF-IDF + hồi quy logistic theo split-2.0 (src/models/absa/tfidf.py, 5 phần học dùng chung)
ABSA_TFIDF_VERSION = "absa-tfidf-2.0"

# 14 nhãn chiều 2 × 4 thái độ = 56 đầu ra nhị phân độc lập (sigmoid)
KC_PAIRS: tuple[tuple[str, str], ...] = tuple(
    (aspect, attitude) for aspect in DIM2_LABELS for attitude in ATTITUDES
)
KC_KEYS: tuple[str, ...] = tuple(f"{a}__{t}" for a, t in KC_PAIRS)

KC_TO_IDX: dict[tuple[str, str], int] = {cap: i for i, cap in enumerate(KC_PAIRS)}
DIM2_TO_IDX: dict[str, int] = {nhan: i for i, nhan in enumerate(DIM2_LABELS)}
ATTITUDE_TO_IDX: dict[str, int] = {td: i for i, td in enumerate(ATTITUDES)}
RELEVANCE_TO_IDX: dict[str, int] = {nhan: i for i, nhan in enumerate(RELEVANCE)}
PURPOSE_TO_IDX: dict[str, int] = {nhan: i for i, nhan in enumerate(PURPOSES)}

# Các backbone BERT tiếng Việt được hỗ trợ chính thức (docs/4-mo-hinh/dac-ta.md mục 6)
BACKBONE_ALIASES: dict[str, str] = {
    "visobert": "uitnlp/visobert",
    "phobert": "vinai/phobert-base-v2",
}

__all__ = [
    "ABSA_PIPELINE_VERSION",
    "ABSA_TFIDF_VERSION",
    "ASPECTS",
    "ATTITUDES",
    "ATTITUDE_TO_IDX",
    "BACKBONE_ALIASES",
    "COMPARISON",
    "DIM2_LABELS",
    "DIM2_TO_IDX",
    "KC_KEYS",
    "KC_PAIRS",
    "KC_TO_IDX",
    "NAMES",
    "NEGATIVE",
    "NON_ASPECTS",
    "NO_OPINION",
    "OWNER",
    "POSITIVE",
    "PURPOSES",
    "PURPOSE_TO_IDX",
    "RELEVANCE",
    "RELEVANCE_TO_IDX",
    "RESERVE",
    "SPAM_PURPOSE",
]
