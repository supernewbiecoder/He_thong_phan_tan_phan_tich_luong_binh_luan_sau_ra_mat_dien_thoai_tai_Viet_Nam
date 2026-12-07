"""Mục đích: Đọc nhãn LLM đã làm sạch (`train_valid.csv` tự giải nén từ `train_valid.zip`, hoặc `nhan_sach.jsonl`), kiểm tra không rò rỉ video test, chia tập train/validation theo cụm video hoặc cột `phan` và loại trùng câu, mã hóa vector đích đa nhiệm (docs/4-mo-hinh/dac-ta.md mục 2, 5, 9); cập nhật lần cuối: 2026-12-05."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import random
import re
from typing import Callable

import numpy as np

from src.io_utils import giai_nen

from . import (
    DIM2_LABELS,
    DIM2_TO_IDX,
    KC_PAIRS,
    KC_TO_IDX,
    PURPOSES,
    PURPOSE_TO_IDX,
    RELEVANCE_TO_IDX,
)

GOC_REPO = Path(__file__).resolve().parents[3]
NHAN_SACH_MAC_DINH = GOC_REPO / "data" / "labels" / "llm" / "lam_sach" / "nhan_sach.jsonl"
TRAIN_VALID_MAC_DINH = GOC_REPO / "data" / "labels" / "train_valid" / "train_valid.csv"
SPLIT_MAC_DINH = GOC_REPO / "data" / "labels" / "split.json"

SEED_CHIA_VAL = 20261202
TY_LE_VAL_MAC_DINH = 0.10
TRONG_SO_NGHI_VAN = 0.70

_KHOANG_TRANG = re.compile(r"\s+")


def sha256_tep(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def khoa_noi_dung(r: dict) -> str:
    """Khóa chuẩn hóa nội dung để chặn bình luận giống hệt nhau nằm ở cả train và validation."""
    chinh = _KHOANG_TRANG.sub(" ", (r.get("binh_luan") or "").lower()).strip()
    if r.get("la_reply") and (r.get("binh_luan_cha") or "").strip():
        cha = _KHOANG_TRANG.sub(" ", (r.get("binh_luan_cha") or "").lower()).strip()
        return f"{chinh}||cha:{cha}"
    return chinh


def _la_mot(gia_tri: str | None) -> bool:
    return (gia_tri or "").strip().lower() in {"1", "true", "co", "yes"}


def _chuyen_dong_csv(row: dict[str, str]) -> dict:
    """Chuyển một dòng từ `train_valid.csv` sang đúng cấu trúc bản ghi chuẩn của pipeline ABSA."""
    phan_str = (row.get("phan") or "").strip()
    phan = int(phan_str) if phan_str.isdigit() else None

    muc_dich = [m for m in PURPOSES if _la_mot(row.get(f"md__{m}"))]
    theo_kc: dict[str, list[str]] = defaultdict(list)
    for a, t in KC_PAIRS:
        if _la_mot(row.get(f"kc__{a}__{t}")):
            theo_kc[a].append(t)
    noi_ve = [{"aspect": a, "thai_do": ds_td} for a, ds_td in theo_kc.items()]

    nghi_van_raw = (row.get("nghi_van") or "").strip()
    nghi_van = bool(nghi_van_raw) and nghi_van_raw.lower() not in {"0", "false"}

    tv_raw = (row.get("tieng_viet") or "").strip()
    tieng_viet = True if not tv_raw else _la_mot(tv_raw)

    return {
        "comment_id": (row.get("comment_id") or "").strip(),
        "video_id": (row.get("video_id") or "").strip(),
        "phan": phan,
        "may_video": (row.get("may_video") or "").strip(),
        "la_reply": _la_mot(row.get("la_reply")),
        "binh_luan": row.get("binh_luan") or "",
        "binh_luan_cha": row.get("binh_luan_cha") or "",
        "nguon": (row.get("nguon") or "").strip(),
        "tieng_viet": tieng_viet,
        "lien_quan": (row.get("lien_quan") or "").strip() or "khong_xac_dinh",
        "da_dung": (row.get("da_dung") or "").strip(),
        "muc_dich": muc_dich,
        "noi_ve": noi_ve,
        "nghi_van": nghi_van,
    }


def doc_nhan_sach(
    duong_dan: Path = TRAIN_VALID_MAC_DINH,
    split_path: Path | None = SPLIT_MAC_DINH,
    bo_ngoai_ngu: bool = False,
) -> tuple[list[dict], dict]:
    """Đọc file `train_valid.csv` (tự giải nén từ `train_valid.zip` nếu cần) hoặc `nhan_sach.jsonl` và lọc bỏ mọi bình luận thuộc video test."""
    duong_dan = Path(duong_dan)
    if not duong_dan.exists() and duong_dan.suffix.lower() == ".csv" and duong_dan.with_suffix(".zip").exists():
        duong_dan = giai_nen(duong_dan)
    if not duong_dan.exists():
        raise FileNotFoundError(
            f"Không thấy file nhãn sạch: {duong_dan}. Kiểm tra lại đường dẫn --input."
        )

    video_test: set[str] = set()
    thong_tin_split: dict | None = None
    if split_path is not None and Path(split_path).exists():
        sp = json.loads(Path(split_path).read_text(encoding="utf-8"))
        video_test = set(sp.get("test_video_ids") or [])
        thong_tin_split = {
            "file": str(Path(split_path)),
            "sha256": sha256_tep(Path(split_path)),
            "so_video_test": len(video_test),
        }

    giu: list[dict] = []
    so_dong = bo_test = bo_rong = bo_nn = 0
    la_csv = duong_dan.suffix.lower() == ".csv"

    if la_csv:
        with open(duong_dan, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for raw in reader:
                so_dong += 1
                r = _chuyen_dong_csv(raw)
                if not (r.get("binh_luan") or "").strip():
                    bo_rong += 1
                    continue
                if r.get("video_id") in video_test:
                    bo_test += 1
                    continue
                if bo_ngoai_ngu and not r.get("tieng_viet", True):
                    bo_nn += 1
                    continue
                giu.append(r)
    else:
        with open(duong_dan, encoding="utf-8") as f:
            for dong in f:
                if not dong.strip():
                    continue
                so_dong += 1
                r = json.loads(dong)
                if not (r.get("binh_luan") or "").strip():
                    bo_rong += 1
                    continue
                if r.get("video_id") in video_test:
                    bo_test += 1
                    continue
                if bo_ngoai_ngu and not r.get("tieng_viet", True):
                    bo_nn += 1
                    continue
                giu.append(r)

    thong_ke = {
        "file": str(duong_dan),
        "dinh_dang": "csv" if la_csv else "jsonl",
        "sha256": sha256_tep(duong_dan),
        "so_dong_vao": so_dong,
        "so_dong_giu": len(giu),
        "bo_video_test": bo_test,
        "bo_rong": bo_rong,
        "bo_ngoai_ngu": bo_nn,
        "so_video": len({r["video_id"] for r in giu}),
        "split": thong_tin_split,
    }
    return giu, thong_ke


def chia_theo_phan(
    dong: list[dict],
    phan_val: int,
    khu_trung: bool = True,
) -> tuple[list[dict], list[dict], dict]:
    """Chia tập train/validation theo cột `phan` (1..5) có sẵn trong `train_valid.csv`."""
    if phan_val not in {1, 2, 3, 4, 5}:
        raise ValueError("phan_val phải là số nguyên từ 1 đến 5")
    if not dong:
        raise ValueError("danh sách bình luận rỗng, không chia được theo phần")

    val = [r for r in dong if r.get("phan") == phan_val]
    if not val:
        raise ValueError(f"Không có dòng nào có phan == {phan_val}. Kiểm tra cột `phan` trong file CSV.")

    chu_val = {khoa_noi_dung(r) for r in val} if khu_trung else set()

    train: list[dict] = []
    bo_trung_chu = 0
    bo_thieu_phan = 0
    for r in dong:
        p = r.get("phan")
        if p is None:
            bo_thieu_phan += 1
            continue
        if p == phan_val:
            continue
        if khu_trung and khoa_noi_dung(r) in chu_val:
            bo_trung_chu += 1
            continue
        train.append(r)

    thong_ke = {
        "cach_chia": "theo_cot_phan",
        "phan_val": phan_val,
        "khu_trung": khu_trung,
        "so_video_train": len({r["video_id"] for r in train}),
        "so_video_val": len({r["video_id"] for r in val}),
        "so_dong_train": len(train),
        "so_dong_val": len(val),
        "bo_trung_chu_voi_val": bo_trung_chu,
        "bo_thieu_phan": bo_thieu_phan,
    }
    return train, val, thong_ke


def chia_train_val(
    dong: list[dict],
    ty_le_val: float = TY_LE_VAL_MAC_DINH,
    seed: int = SEED_CHIA_VAL,
) -> tuple[list[dict], list[dict], dict]:
    """Chia tập train và validation theo cụm `video_id` (phân tầng theo `may_video`) và khử trùng câu giữa hai bên."""
    if not 0 < ty_le_val < 0.5:
        raise ValueError("ty_le_val phải nằm trong khoảng (0, 0.5)")
    if not dong:
        raise ValueError("danh sách bình luận rỗng, không chia được train/val")

    so_bl: Counter[str] = Counter()
    may_cua_video: dict[str, Counter[str]] = defaultdict(Counter)
    for r in dong:
        v = r["video_id"]
        so_bl[v] += 1
        may_cua_video[v][r.get("may_video") or ""] += 1

    nhom_may: dict[str, list[str]] = defaultdict(list)
    for v, dem_m in may_cua_video.items():
        may_chinh = min(dem_m.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        nhom_may[may_chinh].append(v)

    k = max(2, round(1.0 / ty_le_val))
    val_videos: set[str] = set()
    for m in sorted(nhom_may):
        ds = sorted(nhom_may[m], key=lambda v: (-so_bl[v], v))
        if len(ds) < 2:
            continue
        bat_dau = random.Random(f"{seed}|{m}").randrange(min(k, len(ds)))
        val_videos.update(v for i, v in enumerate(ds) if i % k == bat_dau)

    if not val_videos and len(so_bl) >= 2:
        val_videos.add(min(so_bl, key=lambda v: (so_bl[v], v)))

    val = [r for r in dong if r["video_id"] in val_videos]
    chu_val = {khoa_noi_dung(r) for r in val}

    train: list[dict] = []
    bo_trung_chu = 0
    for r in dong:
        if r["video_id"] in val_videos:
            continue
        if khoa_noi_dung(r) in chu_val:
            bo_trung_chu += 1
            continue
        train.append(r)

    thong_ke = {
        "cach_chia": "tu_chia_video",
        "seed": seed,
        "ty_le_val_muc_tieu": ty_le_val,
        "so_video_train": len({r["video_id"] for r in train}),
        "so_video_val": len({r["video_id"] for r in val}),
        "so_dong_train": len(train),
        "so_dong_val": len(val),
        "bo_trung_chu_voi_val": bo_trung_chu,
    }
    return train, val, thong_ke


def ma_hoa_nhan(
    dong: list[dict],
    trong_so_nghi_van: float = TRONG_SO_NGHI_VAN,
) -> dict[str, np.ndarray]:
    """Biến danh sách bản ghi nhãn thành các mảng đích numpy cho huấn luyện và chấm điểm."""
    n = len(dong)
    kc = np.zeros((n, len(KC_PAIRS)), dtype=np.float32)
    aspect = np.zeros((n, len(DIM2_LABELS)), dtype=np.int32)
    lq = np.zeros(n, dtype=np.int64)
    md = np.zeros((n, len(PURPOSES)), dtype=np.float32)
    tv = np.ones(n, dtype=np.float32)
    dd = np.zeros(n, dtype=np.float32)
    sample_weight = np.ones(n, dtype=np.float32)

    for i, r in enumerate(dong):
        nhan_lq = r.get("lien_quan") or "khong_xac_dinh"
        lq[i] = RELEVANCE_TO_IDX.get(nhan_lq, RELEVANCE_TO_IDX["khong_xac_dinh"])
        tv[i] = 1.0 if r.get("tieng_viet", True) else 0.0
        dd[i] = 1.0 if r.get("da_dung") == "co" else 0.0
        for m in r.get("muc_dich") or []:
            if m in PURPOSE_TO_IDX:
                md[i, PURPOSE_TO_IDX[m]] = 1.0
        for p in r.get("noi_ve") or []:
            a = p.get("aspect")
            if a not in DIM2_TO_IDX:
                continue
            aspect[i, DIM2_TO_IDX[a]] = 1
            for t in p.get("thai_do") or []:
                idx = KC_TO_IDX.get((a, t))
                if idx is not None:
                    kc[i, idx] = 1.0
        if r.get("nghi_van"):
            sample_weight[i] = trong_so_nghi_van

    return {
        "kc": kc,
        "aspect": aspect,
        "lq": lq,
        "md": md,
        "tv": tv,
        "dd": dd,
        "sample_weight": sample_weight,
    }


def tao_ham_tach_tu(can_tach_tu: bool) -> Callable[[str], str]:
    """Trả hàm tách từ tiếng Việt (dùng pyvi cho PhoBERT); không cần tách từ thì trả hàm đồng nhất."""
    if not can_tach_tu:
        return lambda s: s
    from pyvi import ViTokenizer

    return lambda s: ViTokenizer.tokenize(s) if s else ""


def cap_van_ban(r: dict, ham_tach_tu: Callable[[str], str] | None = None) -> tuple[str, str | None]:
    """Trả `(binh_luan, binh_luan_cha)` cho một bình luận; chỉ gắn `binh_luan_cha` khi là reply."""
    bien_doi = ham_tach_tu or (lambda s: s)
    chinh = bien_doi((r.get("binh_luan") or "").strip())
    cha_goc = (r.get("binh_luan_cha") or "").strip() if r.get("la_reply") else ""
    cha = bien_doi(cha_goc) if cha_goc else None
    return chinh, cha


def chuoi_cho_tfidf(r: dict) -> str:
    """Ghép chữ bình luận (và bình luận cha với tiền tố phân biệt nếu là reply) cho mô hình TF-IDF."""
    chinh = (r.get("binh_luan") or "").strip()
    if r.get("la_reply") and (r.get("binh_luan_cha") or "").strip():
        cha = (r.get("binh_luan_cha") or "").strip()
        tu_cha = " ".join(f"cha_{w}" for w in cha.split()[:40])
        return f"{chinh} __cha__ {tu_cha}"
    return chinh