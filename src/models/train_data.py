"""Mục đích: Ghép dữ liệu train và validation từ nhãn LLM sạch và split.json (bỏ trọn video test, gắn số phần 1–5 cho từng câu), trả train và valid của từng vòng, và xuất gói dữ liệu cho nhóm mô hình (docs/4-mo-hinh/dac-ta.md mục 5); cập nhật lần cuối: 2026-12-03.

Dùng trong code (chạy từ gốc repo):
    from src.models import train_data as TD
    hoc = TD.doc_phan_hoc()               # mọi câu của phần học, mỗi câu có thêm khóa "phan" (1–5)
    train, valid = TD.chia_vong(hoc, 1)    # vòng 1: valid là phần 1, train là bốn phần còn lại

Chạy từ gốc repo:
    python -m src.models.train_data                                  # kiểm khớp, in số câu từng phần
    python -m src.models.train_data --xuat data/labels/train_valid   # ghi train_valid.zip cho nhóm mô hình (có trong git)

Hàm báo lỗi chứ không tự đoán khi: split.json không phải bản split-2.0; file nhãn khác bản đã dùng để chia
(SHA-256 ghi trong split.json); có video của phần học chưa được xếp phần (gán thêm nhãn mà chưa chạy lại
python -m src.models.split).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

from src.io_utils import GOC, LoiGiaiNen, ghi_zip, giai_nen, sha256
from src.models.split import NHAN, SO_PHAN, SPLIT_VERSION
from src.models.split import RA as SPLIT

NHAN_CSV = NHAN.with_suffix(".csv")
GOP = GOC / "data" / "labels" / "phieu_toan_bo_labelled" / "toan_bo_merged_labelled_train.csv"
RA = GOC / "data" / "labels" / "train_valid"
TEN_ZIP = "train_valid.zip"
TEN_SACH = "train_valid.csv"
TEN_GOC = "toan_bo_merged_labelled_train_bo_test.csv"


class LoiDuLieu(ValueError):
    """split.json, file nhãn và cách chia không khớp nhau."""


def _ten(p: Path) -> str:
    try:
        return p.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return p.name


# ---- Đọc và kiểm -------------------------------------------------------------------------------------------------
def doc_split(p: Path = SPLIT) -> dict:
    """Đọc split.json; chỉ nhận bản SPLIT_VERSION."""
    if not p.exists():
        raise LoiDuLieu(f"Không thấy {p}. Chạy trước: python -m src.models.split")
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("split_version") != SPLIT_VERSION:
        raise LoiDuLieu(f"{p} là bản {d.get('split_version')}, cần {SPLIT_VERSION}: chạy python -m src.models.split --ghi-de")
    return d


def phan_cua_video(split: dict) -> dict[str, int]:
    """{mã video: số phần} của mọi video phần học."""
    return {v: int(k) for k, ds in split["phan_hoc"].items() for v in ds}


def kiem_sha(nhan: Path, split: dict, cho_lech: bool = False) -> str:
    """So SHA-256 của file nhãn với bản đã dùng để chia (split.json, nguon.nhan.sha256). Trả SHA của file nhãn."""
    sha = sha256(nhan)
    can = (split.get("nguon") or {}).get("nhan", {}).get("sha256")
    if sha != can and not cho_lech:
        raise LoiDuLieu(f"{nhan.name} có SHA-256 {sha[:12]}…, khác bản đã dùng để chia ({str(can)[:12]}…). Vừa gán thêm "
                        "nhãn thì chạy lại python -m src.models.split (video test giữ nguyên); còn không thì tạo lại "
                        "file nhãn bằng python -m src.labeling.clean_llm.")
    return sha


def doc_phan_hoc(nhan: Path = NHAN, split_p: Path = SPLIT, cho_lech: bool = False) -> list[dict]:
    """Mọi câu có nhãn LLM sạch không thuộc video test, mỗi câu thêm khóa "phan" (1–SO_PHAN). Câu của video test bị bỏ
    hết. Video phần học chưa được xếp phần thì báo lỗi, không bỏ qua im lặng."""
    split = doc_split(split_p)
    kiem_sha(nhan, split, cho_lech)
    test, phan = set(split["test_video_ids"]), phan_cua_video(split)
    hoc, thieu = [], set()
    with open(nhan, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            x = json.loads(d)
            v = x["video_id"]
            if v in test:
                continue
            if v not in phan:
                thieu.add(v)
                continue
            x["phan"] = phan[v]
            hoc.append(x)
    if thieu:
        raise LoiDuLieu(f"{len(thieu)} video có nhãn mà chưa được xếp phần (vd {sorted(thieu)[:3]}). "
                        "Chạy lại python -m src.models.split.")
    return hoc


def chia_vong(hoc: list[dict], k: int) -> tuple[list[dict], list[dict]]:
    """Vòng k: valid là các câu có phan == k, train là các câu còn lại."""
    if not 1 <= k <= SO_PHAN:
        raise ValueError(f"vòng phải từ 1 tới {SO_PHAN}")
    return [x for x in hoc if x["phan"] != k], [x for x in hoc if x["phan"] == k]


# ---- Xuất gói cho nhóm mô hình ---------------------------------------------------------------------------------------
def _loc_csv(vao: Path, test: set[str], phan: dict[str, int], bat_buoc_co_phan: bool) -> tuple[bytes, Counter, set[str]]:
    """Đọc một file CSV nhãn, bỏ dòng của video test, thêm cột phan ngay sau cột video_id.

    Trả (nội dung CSV dạng UTF-8 có BOM, số đếm, mã câu đã giữ). Dòng của video không có phần: bat_buoc_co_phan thì báo
    lỗi, không thì để trống cột phan (vd dòng hỏng của video mà bước làm sạch đã bỏ hết)."""
    dem: Counter = Counter()
    giu: set[str] = set()
    ra = io.StringIO()
    with open(vao, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        cot = list(r.fieldnames or [])
        if "video_id" not in cot:
            raise LoiDuLieu(f"{vao.name} không có cột video_id")
        i = cot.index("video_id") + 1
        w = csv.DictWriter(ra, fieldnames=cot[:i] + ["phan"] + cot[i:])
        w.writeheader()
        for d in r:
            v = d["video_id"]
            if v in test:
                dem["bo_dong_video_test"] += 1
                continue
            if v in phan:
                d["phan"] = phan[v]
                dem[f"phan_{phan[v]}"] += 1
            elif bat_buoc_co_phan:
                raise LoiDuLieu(f"{vao.name}: video {v} có nhãn mà chưa được xếp phần. Chạy lại python -m src.models.split.")
            else:
                d["phan"] = ""
                dem["khong_co_phan"] += 1
            dem["so_dong"] += 1
            giu.add(d.get("comment_id") or "")
            w.writerow(d)
    return ("﻿" + ra.getvalue()).encode("utf-8"), dem, giu


def _ma_cau_jsonl(nhan: Path, test: set[str]) -> set[str]:
    """Mã câu của file nhãn JSONL, trừ câu thuộc video test."""
    ra = set()
    with open(nhan, encoding="utf-8") as f:
        for d in f:
            if d.strip():
                x = json.loads(d)
                if x["video_id"] not in test:
                    ra.add(x["comment_id"])
    return ra


def _n(x: int) -> str:
    """Số kiểu Việt: 154690 -> "154.690"."""
    return f"{x:,}".replace(",", ".")


def _readme(man: dict) -> str:
    s, g = man["ra"][TEN_SACH], man["ra"][TEN_GOC]
    theo_phan = ", ".join(f"phần {k}: {_n(n)}" for k, n in s["theo_phan"].items())
    return f"""# Gói dữ liệu train và validation

> Mục đích: nhãn LLM để train và chọn mô hình ABSA, đã bỏ trọn các video test; tạo bằng `python -m src.models.train_data --xuat`, cách chia `{man["split_version"]}`.

Gói này gồm các câu đã gán nhãn bằng LLM, trừ mọi câu thuộc {man["so_video_test"]} video test. Câu của video test để dành cho tập test do người gán, không được dùng để train hay chọn tham số.

## File

| File | Dùng làm gì |
|---|---|
| `{TEN_SACH}` | **File để train.** Nhãn đã làm sạch: bỏ dòng hỏng, sửa chỗ chắc chắn. Mỗi mục đích (`md__…`) và mỗi cặp phần × thái độ (`kc__<phần>__<thái độ>`) có sẵn một cột 0/1. {_n(s["so_dong"])} dòng. |
| `{TEN_GOC}` | Đúng dạng file gộp gốc `toan_bo_merged_labelled_train.csv`, chỉ bỏ dòng của video test. Còn cả dòng hỏng chưa làm sạch: để đối chiếu, không dùng để train. {_n(g["so_dong"])} dòng. |
| `manifest.json` | Số dòng, SHA-256 của file vào và file ra, phiên bản cách chia. |

## Cột `phan` và validation

Mỗi video nằm trọn trong một phần, từ 1 tới {SO_PHAN} ({theo_phan} dòng). Chọn tham số và ngưỡng bằng {SO_PHAN} vòng: ở vòng k, valid là các dòng có `phan == k`, train là các phần còn lại. Chọn xong thì train lại trên cả {SO_PHAN} phần, rồi chấm một lần trên tập test người gán.

Không chia lại theo từng câu: câu cùng video giống nhau, chia theo câu sẽ làm điểm valid cao giả. Trong file dạng gốc, dòng của video không có câu nào qua bước làm sạch thì cột `phan` để trống ({_n(g["khong_co_phan"])} dòng).

## Lưu ý

- Nhãn LLM chưa đo trên nhãn người: điểm chấm trên valid là điểm so với nhãn LLM, chưa phải độ đúng thật.
- Đầu vào mô hình: chữ bình luận (`binh_luan`), cộng bình luận cha (`binh_luan_cha`) nếu là reply.
- Gói này có trong git (`data/labels/train_valid/train_valid.zip`). Tạo lại: `python -m src.labeling.clean_llm`, rồi `python -m src.models.train_data --xuat data/labels/train_valid`; so SHA-256 trong `manifest.json`.
"""


def xuat_goi(ra: Path = RA, nhan: Path = NHAN, nhan_csv: Path = NHAN_CSV, gop: Path = GOP, split_p: Path = SPLIT,
             cho_lech: bool = False) -> dict:
    """Ghi ra/train_valid.zip gồm train_valid.csv (nhãn sạch), file gộp gốc đã bỏ video test, manifest.json, README.md.
    Trả manifest."""
    split = doc_split(split_p)
    sha_nhan = kiem_sha(nhan, split, cho_lech)
    test, phan = set(split["test_video_ids"]), phan_cua_video(split)
    ma_jsonl = _ma_cau_jsonl(nhan, test)
    sach, dem_sach, ma_sach = _loc_csv(nhan_csv, test, phan, bat_buoc_co_phan=True)
    if ma_sach != ma_jsonl:
        raise LoiDuLieu(f"{nhan_csv.name} và {nhan.name} không cùng một lần làm sạch: chạy lại python -m src.labeling.clean_llm")
    try:
        gop = giai_nen(gop)   # file gộp để trong git dạng zip: giải nén khi chưa có CSV, kiểm khớp khi đã có
    except LoiGiaiNen as loi:
        raise LoiDuLieu(str(loi)) from loi
    goc, dem_goc, _ = _loc_csv(gop, test, phan, bat_buoc_co_phan=False)
    man = {
        "tao_boi": "python -m src.models.train_data --xuat",
        "split_version": split["split_version"], "seed": split.get("seed"), "so_video_test": len(test),
        "vao": {"nhan_sach.jsonl": {"file": _ten(nhan), "sha256": sha_nhan},
                "nhan_sach.csv": {"file": _ten(nhan_csv), "sha256": sha256(nhan_csv)},
                "toan_bo_merged_labelled_train.csv": {"file": _ten(gop), "sha256": sha256(gop)},
                "split.json": {"file": _ten(split_p), "sha256": sha256(split_p)}},
        "ra": {TEN_SACH: {"so_dong": dem_sach["so_dong"], "bo_dong_video_test": dem_sach["bo_dong_video_test"],
                          "theo_phan": {str(k): dem_sach[f"phan_{k}"] for k in range(1, SO_PHAN + 1)},
                          "sha256": hashlib.sha256(sach).hexdigest()},
               TEN_GOC: {"so_dong": dem_goc["so_dong"], "bo_dong_video_test": dem_goc["bo_dong_video_test"],
                         "khong_co_phan": dem_goc["khong_co_phan"], "sha256": hashlib.sha256(goc).hexdigest()}},
    }
    tep = {TEN_SACH: sach, TEN_GOC: goc,
           "manifest.json": (json.dumps(man, ensure_ascii=False, indent=1) + "\n").encode("utf-8"),
           "README.md": _readme(man).encode("utf-8")}
    ghi_zip(ra / TEN_ZIP, tep)
    return man


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Ghép train và validation từ nhãn LLM sạch và split.json")
    p.add_argument("--nhan", type=Path, default=NHAN, help="nhãn LLM sạch dạng JSONL (mặc định nhan_sach.jsonl)")
    p.add_argument("--nhan-csv", type=Path, default=NHAN_CSV, help="nhãn LLM sạch dạng CSV (mặc định nhan_sach.csv)")
    p.add_argument("--gop", type=Path, default=GOP, help="file nhãn gộp gốc (toan_bo_merged_labelled_train.csv)")
    p.add_argument("--split", type=Path, default=SPLIT)
    p.add_argument("--xuat", type=Path, default=None, help="thư mục ghi train_valid.zip")
    p.add_argument("--cho-lech-sha", action="store_true", help="vẫn chạy khi file nhãn khác bản đã dùng để chia")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if a.xuat:
            man = xuat_goi(a.xuat, a.nhan, a.nhan_csv, a.gop, a.split, a.cho_lech_sha)
            s, g = man["ra"][TEN_SACH], man["ra"][TEN_GOC]
            print(f"đã ghi {a.xuat / TEN_ZIP}\n  {TEN_SACH}: {s['so_dong']:,} dòng, theo phần {s['theo_phan']}, "
                  f"bỏ {s['bo_dong_video_test']:,} dòng video test\n  {TEN_GOC}: {g['so_dong']:,} dòng, "
                  f"bỏ {g['bo_dong_video_test']:,} dòng video test, {g['khong_co_phan']:,} dòng không có phần")
        else:
            hoc = doc_phan_hoc(a.nhan, a.split, a.cho_lech_sha)
            print(f"phần học: {len(hoc):,} câu; theo phần: {dict(sorted(Counter(x['phan'] for x in hoc).items()))}")
    except (LoiDuLieu, FileNotFoundError) as loi:
        print(f"Không ghép được: {loi}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
