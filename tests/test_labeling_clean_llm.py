"""Mục đích: Kiểm thử bước làm sạch nhãn LLM (`src/labeling/clean_llm.py` và các hàm phụ trợ ở `check_sheet.py`) bằng câu tự soạn; cập nhật lần cuối: 2026-12-02."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.labeling import clean_llm
from src.labeling.check_sheet import LoiPhieu, bo_phan_may, chuan_hoa_may, doc_dong


def _dong_mau(**ghi_de) -> dict:
    goc = {
        "stt": "1",
        "comment_id": "c1",
        "video_id": "v1",
        "may_video": "s24u",
        "la_reply": "",
        "binh_luan": "Pin trâu, chụp đêm rất nét.",
        "binh_luan_cha": "",
        "nguoi_gan": "gemini:gemini-3.5-flash-lite",
        "tieng_viet": "co",
        "lien_quan": "D",
        "noi_ve_thai_do": "pin+, cam+",
        "muc_dich": "dg",
        "da_dung": "k",
        "may_nhac": "k",
        "ten_may": "",
        "chua_chac": "",
        "ghi_chu": "",
    }
    goc.update(ghi_de)
    return goc


def test_chuan_hoa_va_bo_phan_may():
    d = _dong_mau(
        may_nhac="t",
        ten_may="iphone 15 pro; s24 u",
        noi_ve_thai_do="pin=@s24 u > iphone 15 pro, cam+@s24 u",
    )
    d2 = chuan_hoa_may(d)
    assert d2["ten_may"] == "iphone15pro; s24u"
    assert d2["noi_ve_thai_do"] == "pin=@s24u>iphone15pro, cam+@s24u"
    assert bo_phan_may(d2["noi_ve_thai_do"]) == "pin=, cam+"


def test_doc_dong_bo_qua_may_giu_khen_che_va_bat_loi_dau_so_sanh():
    # Gọi tên hai máy nhưng quên gắn @mã máy: chế độ thường báo lỗi, chế độ bo_qua_may giữ lại khen chê
    d = _dong_mau(
        binh_luan="S24U chụp đẹp, iPhone 15 pin ổn.",
        may_nhac="t",
        ten_may="s24u; ip15prm",
        noi_ve_thai_do="cam+, pin+",
    )
    try:
        doc_dong(d, {"s24u", "ip15prm"}, bo_qua_may=False)
        assert False, "phải báo lỗi thiếu @mã máy"
    except LoiPhieu:
        pass

    nhan, _ = doc_dong(d, {"s24u", "ip15prm"}, bo_qua_may=True)
    assert nhan["ten_may"] == []
    assert [(p["aspect"], p["thai_do"], p["may"]) for p in nhan["noi_ve"]] == [
        ("camera", ["tich_cuc"], None),
        ("pin_sac", ["tich_cuc"], None),
    ]

    # Dùng dấu '>' với thái độ khen (+) là lỗi thái độ, kể cả khi bo_qua_may=True vẫn phải bác bỏ
    d_sai_ss = _dong_mau(
        may_nhac="t",
        ten_may="s24u; ip15prm",
        noi_ve_thai_do="pin+@s24u>ip15prm",
    )
    try:
        doc_dong(d_sai_ss, {"s24u", "ip15prm"}, bo_qua_may=True)
        assert False, "phải bác bỏ dấu > khi thái độ không phải ="
    except LoiPhieu as e:
        assert "thái độ không phải so sánh" in str(e)


def test_clean_llm_toan_luong_va_co_nghi_van(tmp_path: Path):
    cac_dong = [
        # 1. Hợp lệ, có dấu cách trong tên máy -> tự sửa bo_dau_cach_ten_may
        _dong_mau(
            comment_id="c1",
            binh_luan="S24 Ultra pin trâu hơn iPhone 15 Pro Max",
            may_nhac="t",
            ten_may="s24 u; ip15 prm",
            noi_ve_thai_do="pin=@s24 u>ip15 prm",
        ),
        # 2. Chỉ ghi tên hãng trong ten_may -> đổi thành chi_hang
        _dong_mau(
            comment_id="c2",
            binh_luan="Samsung năm nay làm màn đẹp hơn Apple",
            may_nhac="t",
            ten_may="samsung; apple",
            noi_ve_thai_do="man+@samsung, hang0@apple",
        ),
        # 3. Gọi tên 2 máy nhưng quên @mã -> giữ khen chê với may_hong=True
        _dong_mau(
            comment_id="c3",
            binh_luan="S24U với ip15prm cam đẹp nhưng máy hơi nóng",
            may_nhac="t",
            ten_may="s24u; ip15prm",
            noi_ve_thai_do="cam+, hn-",
        ),
        # 4. Cờ nghi vấn: câu ngắn D + da_dung không có chữ sở hữu
        _dong_mau(
            comment_id="c4",
            binh_luan="Đẹp lắm",
            noi_ve_thai_do="tk+",
            da_dung="c",
            nguoi_gan="n01",
        ),
        # 5. Dòng lỗi Excel #ERROR! -> bị bỏ
        _dong_mau(
            comment_id="c5",
            binh_luan="Máy chạy mượt",
            noi_ve_thai_do="#ERROR!",
        ),
    ]

    vao_csv = tmp_path / "in.csv"
    with open(vao_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cac_dong[0].keys()))
        w.writeheader()
        w.writerows(cac_dong)

    ra_dir = tmp_path / "out"
    bc = clean_llm.chay(vao=vao_csv, ra=ra_dir)
    assert bc["so_dong"] == {
        "vao": 5,
        "giu": 4,
        "giu_may_hong": 1,
        "bo": 1,
        "bo_theo_ly_do": {"loi_excel": 1},
    }
    assert bc["da_sua"]["bo_dau_cach_ten_may"] == 1
    assert bc["da_sua"]["ten_hang_thanh_chi_hang"] == 1

    giu = [json.loads(line) for line in (ra_dir / "nhan_sach.jsonl").read_text(encoding="utf-8").splitlines()]
    theo_id = {x["comment_id"]: x for x in giu}
    assert theo_id["c1"]["annotator"] == "gemini-3.5-flash-lite"
    assert theo_id["c2"]["may_nhac"] == "chi_hang" and theo_id["c2"]["ten_may"] == []
    assert theo_id["c3"]["may_hong"] is True
    assert set(theo_id["c4"]["nghi_van"]) >= {"cau_ngan_D", "da_dung_khong_chu"}
    assert theo_id["c4"]["annotator"] is None
