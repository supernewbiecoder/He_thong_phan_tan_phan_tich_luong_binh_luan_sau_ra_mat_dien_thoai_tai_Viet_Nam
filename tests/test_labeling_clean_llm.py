"""Mục đích: Kiểm bước làm sạch nhãn LLM (src/labeling/clean_llm.py, docs/3-gan-nhan/dac-ta.md mục 3 "Làm sạch") bằng câu tự soạn; cập nhật lần cuối: 2026-12-02."""

import csv
import json

import pytest

from src.labeling import check_sheet as CS
from src.labeling import clean_llm as CL

COT = ["stt", "comment_id", "video_id", "may_video", "la_reply", "binh_luan", "binh_luan_cha", "nguoi_gan",
       "tieng_viet", "lien_quan", "noi_ve_thai_do", "muc_dich", "da_dung", "may_nhac", "ten_may", "chua_chac", "ghi_chu"]
MA_MAY = {"s24u", "ip15prm", "ip6", "vivoX100p"}


def dong(cid, chu="pin trâu ghê", **k):
    d = {"stt": "1", "comment_id": cid, "video_id": "v1", "may_video": "s24u", "la_reply": "", "binh_luan": chu,
         "binh_luan_cha": "", "nguoi_gan": "gemini-3.5-flash-lite", "tieng_viet": "co", "lien_quan": "D",
         "noi_ve_thai_do": "pin+", "muc_dich": "dg", "da_dung": "k", "may_nhac": "k", "ten_may": "",
         "chua_chac": "", "ghi_chu": ""}
    return {**d, **k}


def theo_id(giu):
    return {x["comment_id"]: x for x in giu}


def test_bo_phan_may_van_bat_loi_thai_do():
    # chế độ bo_qua_may bỏ phần máy nhưng không được che lỗi thái độ
    x, _ = CS.doc_dong(dong("a", noi_ve_thai_do="hn=@ip7plus>s8"), MA_MAY, bo_qua_may=True)
    assert x["noi_ve"] == [{"aspect": "hieu_nang", "thai_do": ["so_sanh"], "may": None, "so_voi": None, "ben_hon": None}]
    assert x["ten_may"] == []
    with pytest.raises(CS.LoiPhieu, match="không phải so sánh"):
        CS.doc_dong(dong("a", noi_ve_thai_do="pin+@s24u>ip15prm"), MA_MAY, bo_qua_may=True)


def test_giu_dong_dung_va_ghi_nguon():
    giu, bo = CL.lam_sach([dong("a"), dong("b", nguoi_gan="n05"), dong("c", nguoi_gan="gemini:gemini-2.5-flash")],
                          MA_MAY)
    g = theo_id(giu)
    assert not bo and g["a"]["label_source"] == "llm" and g["a"]["annotator"] == "gemini-3.5-flash-lite"
    assert g["b"]["annotator"] is None and g["b"]["nguon"] == "n05"            # lô chỉ ghi mã người: chưa biết model
    assert g["c"]["annotator"] == "gemini-2.5-flash"
    assert not g["a"]["may_hong"] and g["a"]["da_sua"] == []


def test_sua_cho_chac_chan():
    giu, bo = CL.lam_sach([
        dong("cach", noi_ve_thai_do="hn=@ip6>htc m8", may_nhac="t", ten_may="ip6; htc m8"),
        dong("tv", tieng_viet="k"),
        dong("hang", noi_ve_thai_do="gia+", may_nhac="t", ten_may="iphone"),
        dong("hoa", may_nhac="t", ten_may="VivoX100p"),
    ], MA_MAY)
    g = theo_id(giu)
    assert not bo
    assert g["cach"]["ten_may"] == ["htcm8", "ip6"] and "bo_dau_cach_ten_may" in g["cach"]["da_sua"]
    assert g["cach"]["noi_ve"][0]["so_voi"] == "htcm8" and not g["cach"]["may_hong"]
    assert g["tv"]["tieng_viet"] is False and g["tv"]["da_sua"] == ["tieng_viet_k_thanh_khong"]
    assert g["hang"]["may_nhac"] == "chi_hang" and g["hang"]["ten_may"] == []
    assert g["hang"]["da_sua"] == ["ten_hang_thanh_chi_hang"]
    assert g["hoa"]["ten_may"] == ["vivox100p"] and g["hoa"]["da_sua"] == []      # hoa thường không phải lỗi


def test_chi_sai_phan_may_thi_giu_khen_che():
    giu, bo = CL.lam_sach([
        dong("may1", noi_ve_thai_do="hn=@ip7plus>s8"),                                   # máy không có trong ten_may
        dong("may2", noi_ve_thai_do="cam+, pin-", may_nhac="t", ten_may="s24u; ip15prm"),  # hai máy mà không ghi @
    ], MA_MAY)
    g = theo_id(giu)
    assert not bo and g["may1"]["may_hong"] and g["may2"]["may_hong"]
    assert "ten_may" in g["may1"]["ly_do_may_hong"]
    assert [p["aspect"] for p in g["may2"]["noi_ve"]] == ["camera", "pin_sac"] and g["may2"]["ten_may"] == []


def test_kiem_lai_sau_khi_bo_phan_may():
    # lỗi đầu tiên checker báo là lỗi phần máy, nhưng bỏ phần máy rồi vẫn sai luật chiều 1: phải bỏ dòng
    giu, bo = CL.lam_sach([
        dong("x", lien_quan="X", noi_ve_thai_do="gia-@s24u"),
        dong("err", noi_ve_thai_do="#ERROR!"),
        dong("thieu", noi_ve_thai_do="mua, gia+"),
        dong("cot", muc_dich="mua"),
        dong("ss", noi_ve_thai_do="pin+@s24u>ip15prm", may_nhac="t", ten_may="s24u; ip15prm"),
        dong("rong", chu=""),
        dong("x2", chu="câu khác"), dong("x2", chu="trùng mã"),
    ], MA_MAY)
    ly_do = {r["comment_id"]: r["ly_do"] for r in bo}
    assert ly_do == {"x": "lien_quan_mau_thuan", "err": "loi_excel", "thieu": "khong_doc_duoc", "cot": "gia_tri_la",
                     "ss": "dau_so_sanh_sai", "rong": "khong_co_chu", "x2": "trung_comment_id"}
    assert [x["comment_id"] for x in giu] == ["x2"] and giu[0]["binh_luan"] == "câu khác"


def test_co_nghi_van_khong_sua_nhan():
    giu, _ = CL.lam_sach([
        dong("tl", chu="hàng quốc tế không có ứng dụng rác", muc_dich="tl, tt", noi_ve_thai_do="pm0",
             la_reply="co", binh_luan_cha="xách tay hay lỗi"),
        dong("tl_ok", chu="chuẩn, pin yếu thật", muc_dich="tl, dg", noi_ve_thai_do="pin-",
             la_reply="co", binh_luan_cha="pin yếu"),
        dong("ngan", chu="Tuyệt", noi_ve_thai_do="mc+"),
        dong("bl", chu="lên bản mới tụt pin", muc_dich="bl", noi_ve_thai_do="pin-"),
        dong("dd", chu="pin ổn áp", da_dung="c"),
        dong("dd_ok", chu="máy mình pin ổn", da_dung="c"),
        dong("mg", chu="mình thích pin trâu, số may mắn 123"),
    ], MA_MAY)
    g = theo_id(giu)
    assert g["tl"]["nghi_van"] == ["tl_khong_chu"] and g["tl_ok"]["nghi_van"] == []
    assert g["tl"]["muc_dich"] == ["thong_tin", "tranh_luan"]                     # cờ không đổi nhãn
    assert g["ngan"]["nghi_van"] == ["cau_ngan_D"]
    assert g["bl"]["nghi_van"] == ["bl_khong_da_dung"]
    assert g["dd"]["nghi_van"] == ["da_dung_khong_chu"] and g["dd_ok"]["nghi_van"] == []
    assert g["mg"]["nghi_van"] == ["minigame_D"]


def test_khac_da_so_tren_cau_lap():
    hay = [dong(f"h{i}", chu="Hay", lien_quan=lq, noi_ve_thai_do="", muc_dich="dg") for i, lq in enumerate("XXN")]
    hoa = [dong(f"k{i}", chu="ok", lien_quan=lq, noi_ve_thai_do="", muc_dich="xg") for i, lq in enumerate("XNXN")]
    giu, _ = CL.lam_sach(hay + hoa, MA_MAY)
    g = theo_id(giu)
    assert [g[f"h{i}"]["nghi_van"] for i in range(3)] == [[], [], ["khac_da_so"]]
    assert all(g[f"k{i}"]["nghi_van"] == [] for i in range(4))                   # hòa thì không xét


def ghi_vao(p, ds):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT)
        w.writeheader()
        w.writerows(ds)


def test_chay_ghi_du_file_va_chay_lai_ra_cung_ket_qua(tmp_path):
    vao = tmp_path / "vao.csv"
    ghi_vao(vao, [dong("a", noi_ve_thai_do="cam+-, gia0", muc_dich="dg, hoi"),
                  dong("b", noi_ve_thai_do="hn=@ip7plus>s8"), dong("c", noi_ve_thai_do="#ERROR!")])
    bc = CL.chay(vao, tmp_path / "ra")
    assert bc["so_dong"] == {"vao": 3, "giu": 2, "giu_may_hong": 1, "bo": 1, "bo_theo_ly_do": {"loi_excel": 1}}
    assert bc["theo_nguon"]["gemini-3.5-flash-lite"]["vao"] == 3
    with open(tmp_path / "ra" / "nhan_sach.csv", encoding="utf-8") as f:
        phang = {r["comment_id"]: r for r in csv.DictReader(f)}
    assert phang["a"]["kc__camera__tich_cuc"] == "1" and phang["a"]["kc__camera__tieu_cuc"] == "1"
    assert phang["a"]["kc__gia__khong_danh_gia"] == "1" and phang["a"]["kc__pin_sac__tich_cuc"] == "0"
    assert phang["a"]["md__hoi"] == "1" and phang["a"]["noi_ve"] == "cam+-, gia0" and phang["b"]["may_hong"] == "1"
    with open(tmp_path / "ra" / "bi_bo.csv", encoding="utf-8") as f:
        assert [r["comment_id"] for r in csv.DictReader(f)] == ["c"]
    lan_1 = {p.name: p.read_bytes() for p in (tmp_path / "ra").iterdir()}
    CL.chay(vao, tmp_path / "ra")
    assert lan_1 == {p.name: p.read_bytes() for p in (tmp_path / "ra").iterdir()}
    assert json.loads((tmp_path / "ra" / "nhan_sach.jsonl").read_text(encoding="utf-8").splitlines()[0])["comment_id"] == "a"
