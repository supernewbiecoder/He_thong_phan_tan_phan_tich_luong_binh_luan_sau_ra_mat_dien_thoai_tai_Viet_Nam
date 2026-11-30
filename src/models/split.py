"""Mục đích: Chia video thành phần train và phần test (Công việc 7), ghi data/labels/split.json theo docs/4-mo-hinh/dac-ta.md mục 5 "Cách chia video"; cập nhật lần cuối: 2026-12-01.

Chạy từ gốc repo:
    python -m src.models.split              # đọc file thô v4, ghi data/labels/split.json
    python -m src.models.split --ghi-de     # chấp nhận thay split.json đã có bằng một kết quả khác

Mỗi video nằm trọn ở một phía. Trong mỗi nhóm video cùng máy (trường `model`), xếp video từ nhiều bình luận tới ít,
cứ K = round(1 / tỷ lệ test) video thì lấy một video vào test; vị trí bắt đầu chọn ngẫu nhiên bằng seed. File ra
không ghi giờ chạy, nên chạy lại trên cùng dữ liệu ra file giống hệt từng byte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
VAO = GOC / "src" / "ingest" / "data" / "raw" / "comments.jsonl"
RA = GOC / "data" / "labels" / "split.json"
SPLIT_VERSION = "split-1.0"
SEED = 20261201
TY_LE_TEST = 0.2


class LoiChia(ValueError):
    """Không chia được, hoặc không được phép ghi đè."""


def _ten(p: Path) -> str:
    try:
        return p.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return p.name


def dem_video(vao: Path) -> tuple[dict[str, int], dict[str, str], dict]:
    """Đọc file bình luận; trả (số bình luận mỗi video, máy của mỗi video, thông tin file vào).

    Máy của video lấy theo trường `model`; nếu các bình luận của cùng video ghi khác nhau (không nên xảy ra),
    lấy giá trị gặp nhiều nhất, hòa thì theo thứ tự chữ.
    """
    so_bl: Counter = Counter()
    may: dict[str, Counter] = defaultdict(Counter)
    h = hashlib.sha256()
    so_dong = 0
    with open(vao, "rb") as f:
        for dong in f:
            h.update(dong)
            if not dong.strip():
                continue
            so_dong += 1
            r = json.loads(dong)
            v = r["video_id"]
            so_bl[v] += 1
            may[v][r.get("model") or ""] += 1
    may_video = {v: min(c.items(), key=lambda x: (-x[1], x[0]))[0] for v, c in may.items()}
    return dict(so_bl), may_video, {"file": _ten(vao), "sha256": h.hexdigest(), "so_dong": so_dong}


def chia(so_bl: dict[str, int], may_video: dict[str, str], seed: int = SEED,
         ty_le_test: float = TY_LE_TEST) -> set[str]:
    """Trả tập video thuộc phần test."""
    if not 0 < ty_le_test <= 0.5:
        raise LoiChia("tỷ lệ test phải trong (0; 0,5]")
    k = round(1 / ty_le_test)
    nhom: dict[str, list[str]] = defaultdict(list)
    for v, m in may_video.items():
        nhom[m].append(v)
    test: set[str] = set()
    for m in sorted(nhom):
        ds = sorted(nhom[m], key=lambda v: (-so_bl[v], v))
        bat_dau = random.Random(f"{seed}|{m}").randrange(k)   # seed dạng chuỗi: như nhau trên mọi máy
        test.update(v for i, v in enumerate(ds) if i % k == bat_dau)
    return test


def ket_qua(so_bl: dict[str, int], may_video: dict[str, str], test: set[str], nguon: dict,
            seed: int, ty_le_test: float) -> dict:
    theo_may: dict[str, dict[str, int]] = {}
    for v, m in may_video.items():
        t = theo_may.setdefault(m, {"video_train": 0, "video_test": 0, "bl_train": 0, "bl_test": 0})
        phia = "test" if v in test else "train"
        t[f"video_{phia}"] += 1
        t[f"bl_{phia}"] += so_bl[v]
    tong = {k: sum(t[k] for t in theo_may.values()) for k in ("video_train", "video_test", "bl_train", "bl_test")}
    return {
        "split_version": SPLIT_VERSION,
        "seed": seed,
        "ty_le_test": ty_le_test,
        "nguon": nguon,
        "tong_ket": {**tong, "theo_may": dict(sorted(theo_may.items()))},
        "train_video_ids": sorted(set(may_video) - test),
        "test_video_ids": sorted(test),
    }


def ghi(kq: dict, ra: Path, ghi_de: bool = False) -> str:
    """Ghi file tạm rồi đổi tên. Trả 'moi', 'khong_doi' hoặc 'ghi_de'; file cũ khác mà không có ghi_de thì báo lỗi."""
    noi_dung = json.dumps(kq, ensure_ascii=False, indent=1) + "\n"
    trang_thai = "moi"
    if ra.exists():
        if ra.read_text(encoding="utf-8") == noi_dung:
            return "khong_doi"
        if not ghi_de:
            raise LoiChia(f"{ra} đã có và khác kết quả mới. Đổi cách chia sẽ làm hỏng tập test đã lấy từ video "
                          "test; chắc chắn muốn đổi thì chạy lại với --ghi-de.")
        trang_thai = "ghi_de"
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_name(ra.name + ".tmp")
    tam.write_text(noi_dung, encoding="utf-8")
    os.replace(tam, ra)
    return trang_thai


def chay(vao: Path = VAO, ra: Path = RA, seed: int = SEED, ty_le_test: float = TY_LE_TEST,
         ghi_de: bool = False) -> tuple[dict, str]:
    so_bl, may_video, nguon = dem_video(vao)
    if not so_bl:
        raise LoiChia(f"{vao} không có bình luận nào")
    test = chia(so_bl, may_video, seed, ty_le_test)
    kq = ket_qua(so_bl, may_video, test, nguon, seed, ty_le_test)
    return kq, ghi(kq, ra, ghi_de)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Chia video train/test (docs/4-mo-hinh/dac-ta.md mục 5)")
    p.add_argument("--vao", type=Path, default=VAO, help="file bình luận (mặc định: file thô v4)")
    p.add_argument("--ra", type=Path, default=RA)
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--ty-le-test", type=float, default=TY_LE_TEST)
    p.add_argument("--ghi-de", action="store_true", help="cho phép thay split.json đã có bằng kết quả khác")
    a = p.parse_args(argv)
    try:
        kq, trang_thai = chay(a.vao, a.ra, a.seed, a.ty_le_test, a.ghi_de)
    except (LoiChia, FileNotFoundError) as loi:
        print(f"Không chia được: {loi}", file=sys.stderr)
        return 2
    t = kq["tong_ket"]
    tong_bl = t["bl_train"] + t["bl_test"]
    print(f"{trang_thai}: {a.ra}\n"
          f"  video: train {t['video_train']:,}, test {t['video_test']:,}\n"
          f"  bình luận: train {t['bl_train']:,}, test {t['bl_test']:,} ({t['bl_test'] / tong_bl:.1%})\n"
          f"  nhóm máy: {len(t['theo_may'])}, nhóm không có video test: "
          f"{sum(1 for x in t['theo_may'].values() if x['video_test'] == 0)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
