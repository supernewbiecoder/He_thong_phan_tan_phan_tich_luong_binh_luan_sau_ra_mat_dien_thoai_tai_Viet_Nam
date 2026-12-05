"""Mục đích: Xuất file dự đoán của mô hình ABSA TF-IDF + hồi quy logistic (và tùy chọn luật mốc rule-v1.1) trên tập test mẫu gộp theo đúng định dạng `noi_ve` JSONL để chấm bằng khung chung `src/models/evaluate.py`; cập nhật lần cuối: 2026-12-04.

Chạy từ gốc repo:
    python -m src.models.absa.predict_test
    python -m src.models.absa.predict_test --model artifacts/absa_tfidf/model.joblib \
        --output data/models/absa_tfidf/test_predictions.jsonl \
        --xuat-rule data/models/absa_tfidf/test_pred_rule_v1_1.jsonl

Đầu vào:
- `data/labels/mau_gop.jsonl`: danh sách bình luận tập test (comment_id, video_id).
- `data/processed/comments.jsonl`: văn bản đã qua tầng 2 (`text_clean`, `text_norm`, `parent_text`, `clauses`, cờ luật).
- `artifacts/absa_tfidf/model.joblib`: mô hình `MoHinhAbsaTfidf` đã huấn luyện trên 100% 5 phần học (`split-2.0`).

Đầu ra (ngoài git, không ghi trường PII như `author_name`/`author_hash`):
- `data/models/absa_tfidf/test_predictions.jsonl`: mỗi dòng một bình luận gồm `comment_id`, `video_id`,
  `model_version`, `p_dien_thoai`, `p_quang_cao`, `noi_ve` (đọc trực tiếp bởi `src/models/evaluate.py`).
- `data/models/absa_tfidf/test_pred_rule_v1_1.jsonl` (nếu bật `--xuat-rule`): dự đoán cùng tập câu bằng
  `src.models.run.suy_luan_binh_luan` (`rule-v1.1`) để đối chiếu mốc bắt buộc.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import joblib

from src.io_utils import GOC, sha256
from src.models import run as RULE_RUN
from src.models.absa import ABSA_TFIDF_VERSION
from src.models.absa.dataset import COMMENTS_MAC_DINH, RA_MAC_DINH
from src.models.absa.tfidf import ARTIFACT_DIR_MAC_DINH, MoHinhAbsaTfidf
from src.models.target_model import BoNhanMay, doc_danh_muc

MAU_MAC_DINH = GOC / "data" / "labels" / "mau_gop.jsonl"
MODEL_MAC_DINH = ARTIFACT_DIR_MAC_DINH / "model.joblib"
OUT_TFIDF_MAC_DINH = RA_MAC_DINH / "test_predictions.jsonl"
OUT_RULE_MAC_DINH = RA_MAC_DINH / "test_pred_rule_v1_1.jsonl"


def _doc_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(dong) for dong in f if dong.strip()]


def _ghi_jsonl(path: Path, ds: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tam = path.with_name(path.name + ".tam")
    with open(tam, "w", encoding="utf-8") as f:
        for r in ds:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tam, path)
    return sha256(path)


def doc_binh_luan_theo_id(comments_path: Path, can_ids: set[str]) -> dict[str, dict]:
    """Lọc đúng các bản ghi tầng 2 thuộc tập `can_ids` (tránh nạp cả file lớn vào RAM)."""
    if not comments_path.exists():
        raise FileNotFoundError(f"Chưa có {comments_path}. Cần chạy tầng 2 (src.processing.run) trước.")
    ket_qua: dict[str, dict] = {}
    with open(comments_path, encoding="utf-8") as f:
        for dong in f:
            if not dong.strip():
                continue
            r = json.loads(dong)
            cid = r.get("comment_id")
            if cid in can_ids:
                ket_qua[cid] = r
    return ket_qua


def gom_noi_ve(du_doan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Gom danh sách `{aspect, sentiment, confidence}` thành cấu trúc `noi_ve` cho `evaluate.py`."""
    theo_kc: dict[str, dict[str, float]] = defaultdict(dict)
    for item in du_doan:
        a = item["aspect"]
        s = item["sentiment"]
        theo_kc[a][s] = round(float(item["confidence"]), 6)
    ra = []
    for a in sorted(theo_kc):
        thai_do_map = theo_kc[a]
        ra.append({
            "aspect": a,
            "thai_do": sorted(thai_do_map),
            "confidences": {s: thai_do_map[s] for s in sorted(thai_do_map)},
        })
    return ra


def gom_noi_ve_rule(mentions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Gom danh sách mention của `rule-v1.1` thành cấu trúc `noi_ve` cho một bình luận."""
    theo_kc: dict[str, set[str]] = defaultdict(set)
    for m in mentions:
        theo_kc[m["aspect"]].add(m["sentiment"])
    return [{"aspect": a, "thai_do": sorted(theo_kc[a])} for a in sorted(theo_kc)]


def xuat_du_doan(
    mau_path: Path = MAU_MAC_DINH,
    comments_path: Path = COMMENTS_MAC_DINH,
    model_path: Path = MODEL_MAC_DINH,
    output_path: Path = OUT_TFIDF_MAC_DINH,
    output_rule_path: Path | None = OUT_RULE_MAC_DINH,
    danh_muc_path: Path = RULE_RUN.DANH_MUC_MAC_DINH,
) -> dict[str, Any]:
    """Chạy `model.joblib` (và tùy chọn `rule-v1.1`) trên đúng tập câu của `mau_gop.jsonl`."""
    if not mau_path.exists():
        raise FileNotFoundError(f"Chưa có {mau_path}. Hãy chạy `python -m src.labeling.human_sample` trước.")
    if not model_path.exists():
        raise FileNotFoundError(f"Chưa có {model_path}. Hãy chạy `python -m src.models.absa.tfidf` trước.")

    mau = _doc_jsonl(mau_path)
    can_ids = {r["comment_id"] for r in mau}
    txl = doc_binh_luan_theo_id(comments_path, can_ids)

    thieu = [r["comment_id"] for r in mau if r["comment_id"] not in txl]
    if thieu:
        raise ValueError(f"Thiếu {len(thieu)} bình luận của mẫu gộp trong {comments_path}, vd {thieu[:5]}")

    ban_ghi_tfidf: list[dict[str, Any]] = []
    for m in mau:
        c = txl[m["comment_id"]]
        parent_text = (c.get("parent_text") or "").strip()
        ban_ghi_tfidf.append({
            "comment_id": m["comment_id"],
            "video_id": m["video_id"],
            "text_clean": (c.get("text_clean") or "").strip(),
            "text_norm": (c.get("text_norm") or "").strip(),
            "parent_text": parent_text,
            "la_reply": bool(c.get("parent_id") or parent_text),
        })

    mh: MoHinhAbsaTfidf = joblib.load(model_path)
    kq_tfidf = mh.predict(ban_ghi_tfidf)

    dong_ra_tfidf: list[dict[str, Any]] = []
    so_co_nhan_tfidf = 0
    tong_cap_tfidf = 0
    for m, kq in zip(mau, kq_tfidf):
        nv = gom_noi_ve(kq["du_doan"])
        if nv:
            so_co_nhan_tfidf += 1
            tong_cap_tfidf += sum(len(x["thai_do"]) for x in nv)
        dong_ra_tfidf.append({
            "comment_id": m["comment_id"],
            "video_id": m["video_id"],
            "model_version": ABSA_TFIDF_VERSION,
            "p_dien_thoai": round(float(kq["p_dien_thoai"]), 6),
            "p_quang_cao": round(float(kq.get("p_quang_cao", 0.0)), 6),
            "noi_ve": nv,
        })

    sha_tfidf = _ghi_jsonl(output_path, dong_ra_tfidf)
    tom_tat: dict[str, Any] = {
        "so_cau": len(mau),
        "model_version": ABSA_TFIDF_VERSION,
        "model_sha256": sha256(model_path),
        "output_tfidf": str(output_path),
        "output_tfidf_sha256": sha_tfidf,
        "so_cau_co_nhan_tfidf": so_co_nhan_tfidf,
        "tong_cap_tfidf": tong_cap_tfidf,
    }

    if output_rule_path is not None:
        nhan_may = BoNhanMay(doc_danh_muc(danh_muc_path))
        dong_ra_rule: list[dict[str, Any]] = []
        so_co_nhan_rule = 0
        tong_cap_rule = 0
        for m in mau:
            c = txl[m["comment_id"]]
            mentions = RULE_RUN.suy_luan_binh_luan(c, nhan_may)
            nv = gom_noi_ve_rule(mentions)
            if nv:
                so_co_nhan_rule += 1
                tong_cap_rule += sum(len(x["thai_do"]) for x in nv)
            dong_ra_rule.append({
                "comment_id": m["comment_id"],
                "video_id": m["video_id"],
                "model_version": RULE_RUN.MODEL_VERSION,
                "noi_ve": nv,
            })
        sha_rule = _ghi_jsonl(output_rule_path, dong_ra_rule)
        tom_tat.update({
            "rule_version": RULE_RUN.MODEL_VERSION,
            "output_rule": str(output_rule_path),
            "output_rule_sha256": sha_rule,
            "so_cau_co_nhan_rule": so_co_nhan_rule,
            "tong_cap_rule": tong_cap_rule,
        })

    return tom_tat


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Xuất dự đoán tập test cho khung chấm chung src/models/evaluate.py")
    p.add_argument("--mau", type=Path, default=MAU_MAC_DINH)
    p.add_argument("--comments", type=Path, default=COMMENTS_MAC_DINH)
    p.add_argument("--model", type=Path, default=MODEL_MAC_DINH)
    p.add_argument("--output", type=Path, default=OUT_TFIDF_MAC_DINH)
    p.add_argument("--xuat-rule", type=Path, default=OUT_RULE_MAC_DINH)
    p.add_argument("--khong-rule", action="store_true", help="Chỉ xuất dự đoán TF-IDF, không xuất mốc rule-v1.1")
    a = p.parse_args(argv)

    kq = xuat_du_doan(
        mau_path=a.mau,
        comments_path=a.comments,
        model_path=a.model,
        output_path=a.output,
        output_rule_path=None if a.khong_rule else a.xuat_rule,
    )
    print(json.dumps(kq, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
