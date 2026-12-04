"""Mục đích: Chuẩn bị tập phần học 5 phần dùng chung cho mô hình ABSA TF-IDF + hồi quy logistic theo docs/4-mo-hinh/dac-ta.md mục 5 và 9 (split-2.0): đọc phần học qua src/models/train_data.py (bỏ trọn 270 video test, tự kiểm SHA-256), ghép văn bản chuẩn tầng 2 (comments.jsonl), lưu kèm số phần 1–5 và cờ minigame/quảng cáo; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo:
    python -m src.models.absa.dataset

Đầu ra (ngoài git):
    data/models/absa_tfidf/phan_hoc.jsonl
    data/models/absa_tfidf/dataset_manifest.json

Không bao giờ chứa bình luận của video test; không lưu thông tin định danh người viết (author_name, author_hash).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

from src.io_utils import GOC, sha256
from src.labeling import final_labels as FL
from src.models import train_data as TD
from src.models.split import NHAN as NHAN_SACH_MAC_DINH
from src.models.split import RA as SPLIT_MAC_DINH
from src.models.split import SO_PHAN

DATASET_VERSION = "absa-dataset-2.0"
COMMENTS_MAC_DINH = GOC / "data" / "processed" / "comments.jsonl"
RA_MAC_DINH = GOC / "data" / "models" / "absa_tfidf"

# Danh sách cố định 56 cặp (nhãn chiều 2, thái độ) theo thứ tự bộ nhãn chốt
NHAN_56: tuple[tuple[str, str], ...] = tuple(
    (a, t) for a in FL.DIM2_LABELS for t in FL.ATTITUDES
)
TEN_NHAN_56: tuple[str, ...] = tuple(f"{a}__{t}" for a, t in NHAN_56)
VI_TRI_56: dict[tuple[str, str], int] = {cap: i for i, cap in enumerate(NHAN_56)}


def khoa_van_ban(chu: str) -> str:
    """Chuẩn hóa nhẹ để phát hiện bình luận lặp y hệt giữa 2 phía của một vòng CV."""
    return re.sub(r"\s+", " ", (chu or "").strip().lower())


def vector_56(cap_nhan: list[list[str]] | list[tuple[str, str]]) -> list[int]:
    """Chuyển danh sách cặp [aspect, attitude] thành vector nhị phân 56 phần tử."""
    v = [0] * len(NHAN_56)
    for a, t in cap_nhan:
        idx = VI_TRI_56.get((a, t))
        if idx is not None:
            v[idx] = 1
    return v


def doc_tien_xu_ly(path: Path, can_ids: set[str]) -> dict[str, dict]:
    """Đọc chỉ các bình luận có comment_id trong can_ids từ file tầng 2 (không lưu PII)."""
    if not path.exists():
        raise FileNotFoundError(f"Chưa có {path}. Cần chạy tầng 2 (src.processing.run) trước.")
    ket_qua = {}
    with open(path, encoding="utf-8") as f:
        for dong in f:
            if not dong.strip():
                continue
            r = json.loads(dong)
            cid = r.get("comment_id")
            if cid in can_ids:
                ket_qua[cid] = {
                    "text_clean": (r.get("text_clean") or "").strip(),
                    "text_norm": (r.get("text_norm") or "").strip(),
                    "parent_text": (r.get("parent_text") or "").strip(),
                    "is_spam": bool(r.get("is_spam", False)),
                    "is_vietnamese": r.get("is_vietnamese"),
                    "model": (r.get("model") or "").strip(),
                }
    return ket_qua


def loc_trung_vong(train_rows: list[dict], val_rows: list[dict]) -> tuple[list[bool], dict[str, int]]:
    """Đánh dấu dòng hợp lệ ở phía valid của một vòng CV: bỏ dòng trùng text_clean hoặc text_norm với phía train.

    Đảm bảo luật mục 5 & 9 (docs/4-mo-hinh/dac-ta.md): bình luận giống hệt nhau chỉ nằm ở một phía của mỗi vòng.
    Trả (mặt nạ bool cùng độ dài val_rows, thống kê số dòng bị loại).
    """
    khoa_clean_tr = {khoa_van_ban(r["text_clean"]) for r in train_rows if khoa_van_ban(r["text_clean"])}
    khoa_norm_tr = {khoa_van_ban(r["text_norm"]) for r in train_rows if khoa_van_ban(r["text_norm"])}

    hop_le: list[bool] = []
    trung_clean = 0
    trung_norm_them = 0
    for r in val_rows:
        kc = khoa_van_ban(r["text_clean"])
        kn = khoa_van_ban(r["text_norm"])
        if kc and kc in khoa_clean_tr:
            hop_le.append(False)
            trung_clean += 1
        elif kn and kn in khoa_norm_tr:
            hop_le.append(False)
            trung_norm_them += 1
        else:
            hop_le.append(True)
    return hop_le, {
        "val_tong": len(val_rows),
        "bo_trung_text_clean": trung_clean,
        "bo_trung_text_norm_them": trung_norm_them,
        "val_hop_le": sum(hop_le),
    }


def _ghi_jsonl(path: Path, ds: list[dict]) -> str:
    tam = path.with_name(path.name + ".tmp")
    with open(tam, "w", encoding="utf-8") as f:
        for r in ds:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tam, path)
    return sha256(path)


def _ghi_json(path: Path, data: dict) -> None:
    tam = path.with_name(path.name + ".tmp")
    tam.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam, path)


def _dem_56_nhan(ds: list[dict]) -> dict[str, int]:
    dem = Counter()
    for r in ds:
        for a, t in r["cap_nhan"]:
            dem[f"{a}__{t}"] += 1
    return {ten: int(dem.get(ten, 0)) for ten in TEN_NHAN_56}


def _dem_14_khia_canh(ds: list[dict]) -> dict[str, int]:
    dem = Counter()
    for r in ds:
        for a in {cap[0] for cap in r["cap_nhan"]}:
            dem[a] += 1
    return {a: int(dem.get(a, 0)) for a in FL.DIM2_LABELS}


def chay(
    nhan_sach_path: Path = NHAN_SACH_MAC_DINH,
    split_path: Path = SPLIT_MAC_DINH,
    comments_path: Path = COMMENTS_MAC_DINH,
    ra: Path = RA_MAC_DINH,
    cho_lech_sha: bool = False,
) -> dict:
    """Đọc phần học qua train_data.doc_phan_hoc, ghép tầng 2 và ghi phan_hoc.jsonl + dataset_manifest.json."""
    split = TD.doc_split(split_path)
    test_vids = set(split["test_video_ids"])
    hoc_tho = TD.doc_phan_hoc(nhan_sach_path, split_path, cho_lech=cho_lech_sha)

    can_ids = {r["comment_id"] for r in hoc_tho}
    txl = doc_tien_xu_ly(comments_path, can_ids)

    ban_ghi: list[dict] = []
    thieu_txl = 0
    rong_text_clean = 0
    for r in hoc_tho:
        cid = r["comment_id"]
        c = txl.get(cid)
        if c is None:
            thieu_txl += 1
            continue
        if not c["text_clean"]:
            rong_text_clean += 1
            continue
        assert r["video_id"] not in test_vids, "Lỗi nghiêm trọng: video test lọt vào phần học!"
        cap_nhan = sorted({(p["aspect"], td) for p in r.get("noi_ve") or [] for td in p.get("thai_do") or []})
        muc_dich = list(r.get("muc_dich") or [])
        parent_text = c["parent_text"] or (r.get("binh_luan_cha") or "").strip()
        ban_ghi.append({
            "comment_id": cid,
            "video_id": r["video_id"],
            "phan": int(r["phan"]),
            "may_video": r.get("may_video") or c["model"],
            "la_reply": bool(r.get("la_reply") or parent_text),
            "text_clean": c["text_clean"],
            "text_norm": c["text_norm"],
            "parent_text": parent_text,
            "is_spam_rule": c["is_spam"],
            "is_vietnamese_rule": c["is_vietnamese"],
            "tieng_viet": bool(r["tieng_viet"]),
            "lien_quan": r["lien_quan"],
            "la_dien_thoai": int(r["lien_quan"] == "dien_thoai"),
            "la_minigame": int("minigame" in muc_dich),
            "la_quang_cao": int(FL.SPAM_PURPOSE in muc_dich),
            "cap_nhan": [list(cap) for cap in cap_nhan],
            "may_hong": bool(r.get("may_hong", False)),
            "nghi_van": list(r.get("nghi_van") or []),
            "chua_chac": list(r.get("chua_chac") or []),
            "nguon": r.get("nguon", ""),
            "annotator": r.get("annotator"),
        })

    # Kiểm chéo: mỗi video nằm trọn trong đúng 1 phần (1..5), không trùng test
    phan_theo_vid: dict[str, set[int]] = {}
    for r in ban_ghi:
        phan_theo_vid.setdefault(r["video_id"], set()).add(r["phan"])
    assert all(len(s) == 1 for s in phan_theo_vid.values()), "Rò rỉ: một video xuất hiện ở nhiều phần!"
    assert not (set(phan_theo_vid) & test_vids), "Rò rỉ: video test lọt vào phần học!"

    ra.mkdir(parents=True, exist_ok=True)
    sha_out = _ghi_jsonl(ra / "phan_hoc.jsonl", ban_ghi)

    theo_phan = {}
    for k in range(1, SO_PHAN + 1):
        tr_k = [r for r in ban_ghi if r["phan"] != k]
        va_k = [r for r in ban_ghi if r["phan"] == k]
        _, tk_trung = loc_trung_vong(tr_k, va_k)
        theo_phan[str(k)] = {
            "so_dong": len(va_k),
            "so_video": len({r["video_id"] for r in va_k}),
            "so_dien_thoai": sum(r["la_dien_thoai"] for r in va_k),
            "so_minigame": sum(r["la_minigame"] for r in va_k),
            "so_quang_cao": sum(r["la_quang_cao"] for r in va_k),
            "khu_trung_oof": tk_trung,
        }

    dem_56 = _dem_56_nhan(ban_ghi)
    manifest = {
        "dataset_version": DATASET_VERSION,
        "split_version": split["split_version"],
        "seed_split": split.get("seed"),
        "so_phan": SO_PHAN,
        "nguon": {
            "nhan_sach": {"file": nhan_sach_path.name, "sha256": sha256(nhan_sach_path)},
            "split": {"file": split_path.name, "sha256": sha256(split_path), "so_video_test": len(test_vids)},
            "comments_tang_2": {"file": comments_path.name, "sha256": sha256(comments_path)},
        },
        "ghep_tang_2": {
            "vao_tu_train_data": len(hoc_tho),
            "thieu_trong_comments_jsonl": thieu_txl,
            "rong_text_clean": rong_text_clean,
            "giu_sau_ghep": len(ban_ghi),
        },
        "tong_ket": {
            "so_dong": len(ban_ghi),
            "so_video": len(phan_theo_vid),
            "so_dien_thoai": sum(r["la_dien_thoai"] for r in ban_ghi),
            "so_reply": sum(r["la_reply"] for r in ban_ghi),
            "so_minigame": sum(r["la_minigame"] for r in ban_ghi),
            "so_quang_cao": sum(r["la_quang_cao"] for r in ban_ghi),
            "so_co_nghi_van": sum(bool(r["nghi_van"]) for r in ban_ghi),
            "so_co_chua_chac": sum(bool(r["chua_chac"]) for r in ban_ghi),
        },
        "theo_phan": theo_phan,
        "phan_bo_14_khia_canh": _dem_14_khia_canh(ban_ghi),
        "phan_bo_56_nhan": dem_56,
        "canh_bao_nhan_hiem_duoi_20": {k: v for k, v in dem_56.items() if v < 20},
        "ra": {"phan_hoc.jsonl": {"sha256": sha_out, "so_dong": len(ban_ghi)}},
    }
    _ghi_json(ra / "dataset_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Ghép dữ liệu 5 phần dùng chung (split-2.0) cho ABSA TF-IDF")
    p.add_argument("--nhan-sach", type=Path, default=NHAN_SACH_MAC_DINH)
    p.add_argument("--split", type=Path, default=SPLIT_MAC_DINH)
    p.add_argument("--comments", type=Path, default=COMMENTS_MAC_DINH)
    p.add_argument("--ra", type=Path, default=RA_MAC_DINH)
    p.add_argument("--cho-lech-sha", action="store_true")
    a = p.parse_args(argv)
    m = chay(a.nhan_sach, a.split, a.comments, a.ra, cho_lech_sha=a.cho_lech_sha)
    t = m["tong_ket"]
    dong_phan = {k: v["so_dong"] for k, v in m["theo_phan"].items()}
    print(
        f"Đã ghi {a.ra / 'phan_hoc.jsonl'} ({m['split_version']})\n"
        f"  Tổng phần học : {t['so_dong']:,} dòng ({t['so_video']:,} video, "
        f"{t['so_dien_thoai']:,} dòng D, {t['so_minigame']:,} minigame, {t['so_quang_cao']:,} quảng cáo)\n"
        f"  Theo 5 phần   : {dong_phan}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
