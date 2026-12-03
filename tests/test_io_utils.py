"""Mục đích: Kiểm các hàm đọc, ghi file dùng chung (src/io_utils.py): SHA-256, CSV có BOM, zip chạy lại ra cùng byte, nén và giải nén file dữ liệu để trong git dạng zip, và bước làm sạch nhãn LLM đọc được file gộp chỉ có bản zip; cập nhật lần cuối: 2026-12-03.

Chỉ dùng dữ liệu tự soạn.
"""

import csv
import zipfile

import pytest

from src import io_utils as IO
from src.labeling import clean_llm as CL


def test_sha256_cua_file(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(b"abc")
    assert IO.sha256(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_ghi_csv_co_bom_bo_cot_thua_va_doc_lai(tmp_path):
    p = tmp_path / "con" / "phieu.csv"
    IO.ghi_csv(p, ("stt", "binh_luan"), [{"stt": 1, "binh_luan": "pin trâu, cam đẹp", "thua": "x"}])
    assert p.read_bytes().startswith("﻿".encode("utf-8"))
    assert IO.doc_csv(p) == [{"stt": "1", "binh_luan": "pin trâu, cam đẹp"}]
    assert not list(p.parent.glob("*.tam"))


def test_ghi_zip_cung_noi_dung_thi_cung_byte(tmp_path):
    IO.ghi_zip(tmp_path / "a.zip", {"x.csv": b"a,b\n1,2\n", "README.md": "# Gói\n".encode("utf-8")})
    IO.ghi_zip(tmp_path / "b.zip", {"x.csv": b"a,b\n1,2\n", "README.md": "# Gói\n".encode("utf-8")})
    assert (tmp_path / "a.zip").read_bytes() == (tmp_path / "b.zip").read_bytes()
    with zipfile.ZipFile(tmp_path / "a.zip") as z:
        assert z.namelist() == ["x.csv", "README.md"] and z.getinfo("x.csv").date_time == IO.NGAY_ZIP


def test_khong_co_zip_thi_giai_nen_khong_lam_gi(tmp_path):
    p = tmp_path / "gop.csv"
    assert IO.giai_nen(p) == p and not p.exists()


def test_nen_roi_giai_nen_ra_dung_noi_dung(tmp_path):
    p = tmp_path / "gop.csv"
    noi_dung = "comment_id,binh_luan\r\na,pin trâu\r\n".encode("utf-8-sig")
    p.write_bytes(noi_dung)
    zp = IO.nen(p)
    assert zp == tmp_path / "gop.zip"
    p.unlink()
    assert IO.giai_nen(p) == p and p.read_bytes() == noi_dung   # giữ nguyên từng byte, kể cả BOM và \r\n
    assert IO.giai_nen(p) == p                                   # có cả hai và khớp: dùng luôn


def test_csv_khac_zip_thi_bao_loi_khong_ghi_de(tmp_path):
    p = tmp_path / "gop.csv"
    p.write_text("a\n1\n", encoding="utf-8")
    IO.nen(p)
    p.write_text("a\n1\n2\n", encoding="utf-8")                  # gộp thêm nhãn mà chưa nén lại
    with pytest.raises(IO.LoiGiaiNen, match="khác nội dung"):
        IO.giai_nen(p)
    assert p.read_text(encoding="utf-8") == "a\n1\n2\n"
    assert IO.main(["giai-nen", str(p)]) == 2
    assert IO.main(["nen", str(p)]) == 0 and IO.giai_nen(p) == p


def test_zip_sai_dang_thi_bao_loi(tmp_path):
    p = tmp_path / "gop.csv"
    IO.ghi_zip(tmp_path / "gop.zip", {"a.csv": b"1", "b.csv": b"2"})
    with pytest.raises(IO.LoiGiaiNen, match="đúng một file"):
        IO.giai_nen(p)
    IO.ghi_zip(tmp_path / "gop.zip", {"khac.csv": b"1"})
    with pytest.raises(IO.LoiGiaiNen, match="không phải gop.csv"):
        IO.giai_nen(p)


def _ghi_nhan_llm(p):
    cot = ["stt", "comment_id", "video_id", "may_video", "la_reply", "binh_luan", "binh_luan_cha", "nguoi_gan",
           "tieng_viet", "lien_quan", "noi_ve_thai_do", "muc_dich", "da_dung", "may_nhac", "ten_may", "chua_chac",
           "ghi_chu"]
    dong = [{"stt": i, "comment_id": f"c{i}", "video_id": "v1", "may_video": "s24u", "la_reply": "",
             "binh_luan": "pin trâu ghê", "binh_luan_cha": "", "nguoi_gan": "gemini-3.5-flash-lite",
             "tieng_viet": "co", "lien_quan": "D", "noi_ve_thai_do": "pin+", "muc_dich": "dg", "da_dung": "k",
             "may_nhac": "k", "ten_may": "", "chua_chac": "", "ghi_chu": ""} for i in range(1, 4)]
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(dong)


def test_lam_sach_doc_file_gop_chi_co_ban_zip(tmp_path):
    vao = tmp_path / "gop.csv"
    _ghi_nhan_llm(vao)
    bc_csv = CL.chay(vao, tmp_path / "ra_csv")
    IO.nen(vao)
    vao.unlink()
    bc_zip = CL.chay(vao, tmp_path / "ra_zip")
    assert bc_zip == bc_csv and bc_zip["nguon"]["sha256"] == IO.sha256(vao)   # SHA của CSV, không phải của zip
    vao.write_text("hỏng", encoding="utf-8")
    with pytest.raises(CL.LoiLamSach, match="khác nội dung"):
        CL.chay(vao, tmp_path / "ra_zip")
