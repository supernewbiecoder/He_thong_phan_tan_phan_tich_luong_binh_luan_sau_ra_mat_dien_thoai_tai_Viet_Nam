"""Mục đích: Kiểm nạp bình luận thô từ file Excel vào collection comments (src/storage/load_xlsx.py) bằng file Excel tự tạo, câu tự soạn: giờ Việt Nam đổi đúng về UTC, bỏ author_name, chạy tầng 2 như file raw, nạp lại không trùng, báo lỗi khi sai cột; cập nhật lần cuối: 2026-12-04."""

import json
from datetime import datetime

import mongomock
import pytest
from openpyxl import Workbook

from src.processing import PIPELINE_VERSION
from src.processing.run import xu_ly_ban_ghi
from src.storage import load_xlsx as LX

COT = ["comment_id", "video_id", "parent_id", "parent_text", "model", "source", "text", "text_norm", "author_hash",
       "published_at", "like_count", "reply_count", "fetched_at", "ingested_at", "schema_version", "author_name",
       "author_channel_created_at", "author_video_count", "author_subscriber_count", "author_is_creator",
       "author_fetched_at"]
H = "a" * 64


def dong(cid, text, gio, *, parent=None, author="Ten That", creator=False, like=3):
    return [cid, "vid1", parent, "cau cha tu soan" if parent else None, "s23u", "youtube", text, None, H, gio, like,
            None if parent else 1, datetime(2026, 10, 19, 16, 34, 1), datetime(2026, 10, 19, 16, 34, 1), 3, author,
            datetime(2014, 3, 17, 21, 11, 39), 12, 40, creator, datetime(2026, 11, 6, 20, 10, 6)]


DONG = [dong("k1", "Pin trâu, chụp ảnh đẹp nhưng hơi nóng", datetime(2023, 2, 10, 10, 15, 0)),
        dong("k2", "Mình dùng 2 tuần rồi, ổn áp", datetime(2023, 2, 11, 1, 30, 0), parent="k1", creator=True),
        dong("k3", "giá bao nhiêu vậy shop", datetime(2023, 2, 12, 23, 59, 59), like=0)]


def ghi_xlsx(p, dong_du_lieu=DONG, cot=COT, sheet="ket_qua"):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(cot)
    for d in dong_du_lieu:
        ws.append(d)
    wb.save(p)
    return p


def doc_jsonl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def test_doi_gio_viet_nam_ve_utc_va_bo_author_name(tmp_path):
    raw = LX.doc_excel(ghi_xlsx(tmp_path / "a.xlsx"))
    assert [r["published_at"] for r in raw] == ["2023-02-10T03:15:00Z", "2023-02-10T18:30:00Z", "2023-02-12T16:59:59Z"]
    assert raw[0]["fetched_at"] == "2026-10-19T09:34:01Z" and raw[0]["author_channel_created_at"] == "2014-03-17T14:11:39Z"
    assert all("author_name" not in r for r in raw)
    assert raw[1]["author_is_creator"] is True and raw[1]["parent_id"] == "k1" and raw[1]["reply_count"] is None
    assert raw[0]["parent_id"] is None and raw[0]["like_count"] == 3 and raw[0]["schema_version"] == 3


def test_binh_luan_mo_dau_bang_dau_bang_giu_nguyen_chu(tmp_path):
    # Excel lưu ô bắt đầu bằng "=" thành công thức; phải đọc lại đúng chữ gốc, không ra ô trống.
    raw = LX.doc_excel(ghi_xlsx(tmp_path / "a.xlsx", [dong("k9", "=)) máy này pin tốt", datetime(2023, 2, 10, 10, 0))]))
    assert raw[0]["text"] == "=)) máy này pin tốt"


def test_tang_2_giong_chay_tu_file_raw(tmp_path):
    p = ghi_xlsx(tmp_path / "a.xlsx")
    LX.chay(p, tmp_path / "ra.jsonl")
    ra = doc_jsonl(tmp_path / "ra.jsonl")
    raw = LX.doc_excel(p)
    for r, x in zip(ra, raw):
        mong_doi = xu_ly_ban_ghi(dict(x), r["processed_at"])
        assert r == mong_doi
        assert r["pipeline_version"] == PIPELINE_VERSION and isinstance(r["clauses"], list)
        assert isinstance(r["text_norm"], str) and "author_name" not in r


def test_nap_vao_db_va_nap_lai_khong_trung(tmp_path):
    db = mongomock.MongoClient()["thu"]
    p = ghi_xlsx(tmp_path / "a.xlsx")
    tt = LX.chay(p, tmp_path / "ra.jsonl", db=db)
    assert tt["so_binh_luan"] == 3 and tt["comments_trong_db"] == 3
    LX.chay(p, tmp_path / "ra.jsonl", db=db)
    assert db.comments.count_documents({}) == 3
    k1 = db.comments.find_one({"comment_id": "k1"}, {"_id": 0})
    assert "author_name" not in k1 and k1["published_at"] == "2023-02-10T03:15:00Z"
    assert db.comments.find_one({"author_name": {"$exists": True}}) is None


def test_bao_loi_khi_sai_cot_trung_id_hay_sai_author_hash(tmp_path):
    with pytest.raises(LX.LoiExcel, match="thiếu cột"):
        LX.doc_excel(ghi_xlsx(tmp_path / "a.xlsx", [d[:-1] for d in DONG],
                              [c if c != "published_at" else "ngay" for c in COT]))
    with pytest.raises(LX.LoiExcel, match="trùng comment_id"):
        LX.doc_excel(ghi_xlsx(tmp_path / "b.xlsx", DONG + [DONG[0]]))
    sai = [list(DONG[0])]
    sai[0][COT.index("author_hash")] = "khong-phai-hash"
    with pytest.raises(LX.LoiExcel, match="author_hash"):
        LX.doc_excel(ghi_xlsx(tmp_path / "c.xlsx", sai))
    with pytest.raises(LX.LoiExcel, match="không có sheet"):
        LX.doc_excel(ghi_xlsx(tmp_path / "d.xlsx"), sheet="khac")


def test_dong_lenh_chi_ghi_file_khong_in_chu_binh_luan(tmp_path, capsys):
    p = ghi_xlsx(tmp_path / "a.xlsx")
    assert LX.main([str(p), "--chi-ghi-file", "--ra", str(tmp_path / "ra.jsonl")]) == 0
    out = capsys.readouterr().out
    tom_tat = json.loads(out)
    assert tom_tat["so_binh_luan"] == 3 and "nap_db" not in tom_tat
    assert "Pin trâu" not in out and "Ten That" not in out
    assert LX.main([str(tmp_path / "khong_co.xlsx"), "--chi-ghi-file"]) == 2
