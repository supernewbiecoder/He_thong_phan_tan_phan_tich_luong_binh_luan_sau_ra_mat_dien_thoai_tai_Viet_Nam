"""Mục đích: Nạp bình luận thô từ một file Excel kết quả truy vấn (cùng cột với file raw của crawler) vào collection `comments` của MongoDB: khôi phục kiểu dữ liệu, đổi giờ Excel (giờ Việt Nam, mất múi giờ) về UTC, chạy tầng 2, bỏ `author_name`, ghi file JSONL trung gian rồi nạp bằng `load_db.load_comments` (docs/6-luu-tru/huong-dan.md mục 4.5); cập nhật lần cuối: 2026-12-04.

Chạy từ gốc repo:
    python -m src.storage.load_xlsx ket_qua_truy_van.xlsx
    python -m src.storage.load_xlsx ket_qua_truy_van.xlsx --chi-ghi-file      # chỉ ghi JSONL, không nạp DB

Biến môi trường như load_db: MONGO_URI (mặc định mongodb://localhost:27017), MONGO_DB (smartphone_analytics).
File JSONL trung gian mặc định ở data/processed/tu_excel/<tên file>.jsonl (ngoài git). Chạy lại ra cùng bản ghi (trừ
`processed_at`) và upsert theo `comment_id`, nên không sinh bản trùng.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from src.io_utils import GOC, sha256, tuong_doi

# Cột bắt buộc (như raw của crawler, crawler/schema.py) và cột thời gian cần đổi về UTC.
COT_BAT_BUOC = ("comment_id", "video_id", "model", "source", "text", "author_hash", "published_at", "author_is_creator")
COT_THOI_GIAN = ("published_at", "fetched_at", "ingested_at", "author_channel_created_at", "author_fetched_at")
COT_SO_NGUYEN = ("like_count", "reply_count", "schema_version", "author_video_count", "author_subscriber_count")
COT_BO = ("author_name",)   # không đưa tên người viết vào DB hay file trung gian (AGENTS.md mục 3)
MUI_GIO_EXCEL = "Asia/Ho_Chi_Minh"
RA_MAC_DINH = GOC / "data" / "processed" / "tu_excel"


class LoiExcel(ValueError):
    """File Excel không đọc được hay sai cột, sai kiểu."""


def gio_utc(v, mui_gio: ZoneInfo, noi: str) -> str | None:
    """Giờ trong ô Excel -> chuỗi UTC dạng 2023-02-10T03:15:00Z. Giờ không có múi giờ coi là giờ `mui_gio`."""
    if v is None or v == "":
        return None
    if isinstance(v, str):
        try:
            v = datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
        except ValueError as loi:
            raise LoiExcel(f"{noi}: '{v}' không phải ngày giờ") from loi
    elif isinstance(v, date) and not isinstance(v, datetime):
        v = datetime(v.year, v.month, v.day)
    if not isinstance(v, datetime):
        raise LoiExcel(f"{noi}: kiểu {type(v).__name__} không phải ngày giờ")
    if v.tzinfo is None:
        v = v.replace(tzinfo=mui_gio)
    return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def so_nguyen(v, noi: str) -> int | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        raise LoiExcel(f"{noi}: cần số nguyên, gặp giá trị đúng/sai")
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, str) and re.fullmatch(r"-?\d+", v.strip()):
        return int(v)
    raise LoiExcel(f"{noi}: '{v}' không phải số nguyên")


def dung_sai(v, noi: str) -> bool:
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "1"):
        return True
    if s in ("false", "0"):
        return False
    raise LoiExcel(f"{noi}: '{v}' không phải true/false")


def doc_excel(p: Path, sheet: str | None = None, mui_gio: str = MUI_GIO_EXCEL) -> list[dict]:
    """Đọc một sheet thành bản ghi raw: đúng kiểu, giờ UTC, không có `author_name`."""
    from openpyxl import load_workbook

    tz = ZoneInfo(mui_gio)
    # data_only=False: bình luận mở đầu bằng "=" bị Excel lưu thành công thức; đọc giá trị tính sẵn sẽ ra ô trống,
    # đọc công thức thì ra đúng chữ gốc. Cột số và ngày giờ không có công thức (nếu có, bước đổi kiểu sẽ báo lỗi).
    wb = load_workbook(p, read_only=True, data_only=False)
    try:
        ws = wb[sheet] if sheet else wb.worksheets[0]
    except KeyError as loi:
        raise LoiExcel(f"{p.name}: không có sheet '{sheet}' (có {wb.sheetnames})") from loi
    dong = ws.iter_rows(values_only=True)
    cot = [str(c).strip() if c is not None else "" for c in next(dong, ())]
    thieu = [c for c in COT_BAT_BUOC if c not in cot]
    if thieu:
        raise LoiExcel(f"{p.name}: thiếu cột {thieu}")
    if len(set(c for c in cot if c)) != len([c for c in cot if c]):
        raise LoiExcel(f"{p.name}: tên cột bị trùng")
    ra, da_thay = [], set()
    for i, gia_tri in enumerate(dong, start=2):
        if all(v in (None, "") for v in gia_tri):
            continue
        r = {c: v for c, v in zip(cot, gia_tri) if c and c not in COT_BO}
        noi = f"{p.name} dòng {i}"
        for c in COT_BAT_BUOC:
            if r.get(c) in (None, "") and c != "author_is_creator":
                raise LoiExcel(f"{noi}: trống cột {c}")
        for c in ("comment_id", "video_id", "model", "source", "author_hash", "parent_id"):
            if r.get(c) not in (None, ""):
                r[c] = str(r[c]).strip()
        if not re.fullmatch(r"[0-9a-f]{64}", r["author_hash"]):
            raise LoiExcel(f"{noi}: author_hash phải là 64 ký tự hex thường")
        if r["comment_id"] in da_thay:
            raise LoiExcel(f"{noi}: trùng comment_id {r['comment_id']}")
        da_thay.add(r["comment_id"])
        for c in COT_THOI_GIAN:
            if c in r:
                r[c] = gio_utc(r[c], tz, f"{noi} cột {c}")
        for c in COT_SO_NGUYEN:
            if c in r:
                r[c] = so_nguyen(r[c], f"{noi} cột {c}")
        r["author_is_creator"] = dung_sai(r["author_is_creator"], f"{noi} cột author_is_creator")
        for c in ("parent_id", "parent_text", "text_norm"):
            if c in r and r[c] == "":
                r[c] = None
        ra.append(r)
    if not ra:
        raise LoiExcel(f"{p.name}: không có dòng dữ liệu")
    return ra


def ghi_jsonl(p: Path, ban_ghi: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        for r in ban_ghi:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tam, p)


def chay(vao: Path, ra: Path | None = None, sheet: str | None = None, mui_gio: str = MUI_GIO_EXCEL, db=None) -> dict:
    """Excel -> tầng 2 -> JSONL trung gian -> (nếu có `db`) collection `comments`. Trả tóm tắt chỉ có số đếm."""
    from src.processing.run import xu_ly_ban_ghi

    vao = Path(vao)
    ra = Path(ra) if ra else RA_MAC_DINH / f"{vao.stem}.jsonl"
    raw = doc_excel(vao, sheet, mui_gio)
    processed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    xu_ly = [xu_ly_ban_ghi(r, processed_at) for r in raw]
    ghi_jsonl(ra, xu_ly)
    tom_tat = {"file_vao": tuong_doi(vao), "sha256_vao": sha256(vao), "file_trung_gian": tuong_doi(ra),
               "so_binh_luan": len(xu_ly), "so_video": len({r["video_id"] for r in xu_ly}),
               "so_may": len({r["model"] for r in xu_ly}), "is_spam": sum(r["is_spam"] for r in xu_ly),
               "khong_phai_tieng_viet": sum(not r["is_vietnamese"] for r in xu_ly),
               "da_bo_cot": list(COT_BO), "mui_gio_excel": mui_gio}
    if db is not None:
        from src.storage import load_db

        load_db.ensure_indexes(db)
        tom_tat["nap_db"] = load_db.load_comments(db, ra)
        tom_tat["comments_trong_db"] = db.comments.count_documents({})
    return tom_tat


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Nạp bình luận thô từ file Excel vào collection comments (qua tầng 2)")
    p.add_argument("vao", type=Path, help="file .xlsx, cùng cột với raw của crawler")
    p.add_argument("--sheet", default=None, help="tên sheet (mặc định sheet đầu)")
    p.add_argument("--ra", type=Path, default=None, help="file JSONL trung gian (mặc định data/processed/tu_excel/)")
    p.add_argument("--mui-gio", default=MUI_GIO_EXCEL, help="múi giờ của các ô ngày giờ không ghi múi giờ")
    p.add_argument("--uri", default=os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    p.add_argument("--db", default=os.getenv("MONGO_DB", "smartphone_analytics"))
    p.add_argument("--chi-ghi-file", action="store_true", help="chỉ ghi JSONL trung gian, không nạp MongoDB")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    db = None
    try:
        if not a.chi_ghi_file:
            from pymongo import MongoClient

            client = MongoClient(a.uri, serverSelectionTimeoutMS=5000)
            client.admin.command("ping")
            db = client[a.db]
        tom_tat = chay(a.vao, a.ra, a.sheet, a.mui_gio, db)
    except (LoiExcel, ValueError, OSError) as loi:
        print(f"Không nạp được: {loi}", file=sys.stderr)
        return 2
    except Exception as loi:   # lỗi kết nối MongoDB: không in URI vì có thể chứa mật khẩu
        print(f"Không nạp được MongoDB ({type(loi).__name__}). Kiểm MongoDB đã chạy chưa.", file=sys.stderr)
        return 2
    print(json.dumps(tom_tat, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
