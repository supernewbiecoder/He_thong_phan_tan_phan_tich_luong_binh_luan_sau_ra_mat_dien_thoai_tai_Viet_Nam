"""Mục đích: Kiểm bảng phân bố, lệch nhãn và độ phủ của nhãn LLM (src/labeling/label_coverage.py, docs/3-gan-nhan/dac-ta.md mục 3 "Phân bố, lệch nhãn và độ phủ") bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-02."""

import json
from collections import Counter

import pytest

from src.labeling import label_coverage as LC

DANH_MUC = [{"ma_may": "s24u", "ten": "Samsung Galaxy S24 Ultra", "ngay_ra_mat": "2024-01-17"},
            {"ma_may": "ip6", "ten": "iPhone 6", "ngay_ra_mat": "2014-09-19"}]


def nhan(cid, nguon="m1", lien_quan="dien_thoai", noi_ve=(("pin_sac", ("tich_cuc",)),), muc_dich=("danh_gia",),
         **k):
    d = {"comment_id": cid, "video_id": "v1", "may_video": "s24u", "la_reply": False, "label_source": "llm",
         "nguon": nguon, "annotator": None, "tieng_viet": True, "lien_quan": lien_quan,
         "noi_ve": [{"aspect": a, "thai_do": list(t), "may": None, "so_voi": None, "ben_hon": None}
                    for a, t in noi_ve] if lien_quan == "dien_thoai" else [],
         "muc_dich": list(muc_dich), "da_dung": "khong_ro", "may_nhac": "khong_nhac", "ten_may": [],
         "chua_chac": [], "ghi_chu": "", "may_hong": False, "ly_do_may_hong": None, "nghi_van": [], "da_sua": [],
         "phien_ban_lam_sach": "clean-1.0"}
    return {**d, **k}


def thong_ke(ds):
    return LC.thong_ke_nhan(ds, [LC.nhan_cua(x) for x in ds])


def test_dem_theo_cau_khong_theo_phan():
    # khen pin máy này, chê pin máy kia: phần pin tính một câu, mỗi cặp pin × thái độ một câu
    tk = thong_ke([nhan("a", noi_ve=(("pin_sac", ("tich_cuc",)), ("pin_sac", ("tieu_cuc",))))])
    c = tk["chieu"]
    assert c["phan"]["nhan"]["pin_sac"]["so_cau"] == 1
    assert c["cap"]["nhan"]["pin_sac|tich_cuc"]["so_cau"] == 1 and c["cap"]["nhan"]["pin_sac|tieu_cuc"]["so_cau"] == 1
    assert c["thai_do"]["nhan"]["tich_cuc"]["so_cau"] == 1 and c["thai_do"]["nhan"]["tieu_cuc"]["so_cau"] == 1


def test_nen_cua_tung_chieu():
    ds = [nhan("d1"), nhan("d2", muc_dich=("danh_gia", "hoi")), nhan("b", lien_quan="nguoi_binh_luan"),
          nhan("hong", may_hong=True, may_nhac="goi_ten_may")]
    tk = thong_ke(ds)
    c = tk["chieu"]
    assert tk["so_cau"] == 4 and tk["so_cau_D"] == 3 and tk["so_cau_may_hong"] == 1
    assert c["lien_quan"]["so_cau_nen"] == 4 and c["phan"]["so_cau_nen"] == 3
    assert c["phan"]["nhan"]["pin_sac"]["ti_le"] == 1.0                 # chiều 2 tính trên câu D
    assert c["phan"]["nhan"]["pin_sac"]["du_kien_test"] == 750.0        # nhưng test là mọi câu: 3/4 × 1.000
    # dòng sai phần máy không tính ở chiều 6
    assert c["may_nhac"]["so_cau_nen"] == 3 and c["may_nhac"]["nhan"]["goi_ten_may"]["so_cau"] == 0
    assert c["may_nhac"]["nhan"]["khong_nhac"]["du_kien_test"] == 1000.0
    assert tk["ti_le_nhieu_muc_dich"] == 0.25 and tk["nhan_ngoai_bo"] == {}
    assert thong_ke([nhan("x", da_dung="khong")])["nhan_ngoai_bo"] == {"da_dung": {"khong": 1}}


def test_muc_va_sai_so():
    assert [LC.muc(n, LC.NGUONG_TRAIN) for n in (1000, 999, 300, 100, 99, 0)] == \
        ["đủ", "ít", "ít", "rất ít", "quá ít", "quá ít"]
    assert [LC.muc(e, LC.NGUONG_TEST) for e in (100, 99.9, 30, 29.9)] == \
        ["chấm tốt", "chấm được, sai số lớn", "chấm được, sai số lớn", "không chấm riêng được"]
    assert LC.sai_so(100) == pytest.approx(0.078, abs=0.002) and LC.sai_so(30) == pytest.approx(0.14, abs=0.01)
    assert LC.sai_so(0.4) is None


def test_do_lech():
    l = LC.do_lech(Counter({"a": 100, "b": 10, "c": 50}), ("a", "b", "c"))
    assert (l["nhieu_nhat"], l["it_nhat"], l["gap"], l["muc"]) == ("a", "b", 10.0, "lệch nặng")
    deu = LC.do_lech(Counter({"a": 5, "b": 5}), ("a", "b"))
    assert deu["do_deu"] == 1.0 and deu["muc"] == "khá cân bằng" and deu["nhieu_nhat"] == "a"
    assert LC.do_lech(Counter({"a": 5}), ("a", "b"))["muc"] == "có nhãn chưa có câu nào"


def test_chia_nhom():
    ra_mat = "2024-01-17"
    assert [LC.nhom_sau_ra_mat(n, ra_mat) for n in ("2024-01-16", "2024-01-17T03:00:00Z", "2024-01-24",
                                                    "2025-01-17", "2026-03-01", "")] == \
        ["trước ngày ra mắt", "0–6 ngày", "7–29 ngày", "1–2 năm", "trên 2 năm", "không rõ ngày"]
    assert LC.nhom_sau_ra_mat("2024-01-20", "") == "không rõ ngày"
    assert [LC.nhom_doi_may(x) for x in ("2016-12-31", "2017-01-01", "2023-02-01", "")] == \
        ["2016 trở về trước", "2017–2019", "2023 trở đi", "ngoài danh mục"]
    assert [LC.nhom_do_dai(n) for n in (1, 2, 3, 40, 41)] == ["1–2 từ", "1–2 từ", "3–5 từ", "16–40 từ", "trên 40 từ"]
    may = LC.may_theo_ma(DANH_MUC + [{"ma_may": "redmi13", "ten": "Redmi 13", "ngay_ra_mat": "2024-06-01"}])
    assert may["ip6"]["hang"] == "Apple" and may["redmi13"]["hang"] == "Xiaomi" and may["s24u"]["hang"] == "Samsung"


def test_lech_nguon_danh_dau():
    ds = ([nhan(f"a{i}", nguon="A") for i in range(600)]
          + [nhan(f"b{i}", nguon="B", lien_quan="dien_thoai" if i < 120 else "khong_xac_dinh") for i in range(600)]
          + [nhan(f"c{i}", nguon="C", lien_quan="khong_xac_dinh") for i in range(100)])
    ln = LC.lech_nguon(ds, [LC.nhan_cua(x) for x in ds])
    assert [g["ten"] for g in ln["nguon"]] == ["A", "B", "C"]
    D = next(c for c in ln["chi_so"] if c["khoa"] == "lq_D")
    assert D["chung"] == pytest.approx(720 / 1300, abs=1e-6)
    assert D["theo_nguon"]["A"]["dau"] == "↑" and D["theo_nguon"]["B"]["dau"] == "↓↓"
    assert D["theo_nguon"]["C"]["dau"] == ""                            # nguồn dưới 500 câu không đánh dấu
    assert not D["la_co_chat_luong"]
    assert {c["khoa"] for c in ln["chi_so"] if c["la_co_chat_luong"]} == {"chua_chac", "nghi_van", "may_hong"}
    khen = next(c for c in ln["chi_so"] if c["khoa"] == "D_khen")
    assert khen["chi_D"] and khen["theo_nguon"]["B"]["nen"] == 120 and khen["theo_nguon"]["C"]["ti_le"] is None


def kho(cid, video, may="s24u", reply=False, so_tu=5, ngay="2024-01-20"):
    return {"comment_id": cid, "video_id": video, "may": may, "la_reply": reply, "so_tu": so_tu, "ngay": ngay}


def test_do_phu_va_he_so_dai_dien():
    k = [kho("c1", "v1"), kho("c2", "v1", reply=True), kho("c3", "v1"), kho("c4", "v2", may="ip6", ngay="2015-01-01"),
         kho("c5", "v2", may="ip6"), kho("c6", "v3", may="xyz")]
    ds = [nhan("c1", nguon="A"), nhan("c2", nguon="A", lien_quan="ngu_canh"), nhan("c6", nguon="B"), nhan("lac")]
    dp = LC.do_phu(k, ds, {"v1": "n01", "v2": "n02"}, LC.may_theo_ma(DANH_MUC))
    assert (dp["so_cau_kho"], dp["so_cau_da_gan"], dp["khong_co_trong_kho"], dp["do_phu"]) == (6, 3, 1, 0.5)
    lo = {d["nhom"]: d for d in dp["nhom"]["lo"]["dong"]}
    assert (lo["n01"]["kho"], lo["n01"]["da_gan"], lo["n02"]["da_gan"]) == (3, 2, 0)
    assert lo["n01"]["nguon"] == [{"ten": "A", "so_cau": 2}] and lo["ngoài chia việc"]["nguon"][0]["ten"] == "B"
    hang = {d["nhom"]: d for d in dp["nhom"]["hang"]["dong"]}
    assert hang["Samsung"]["he_so"] == pytest.approx(1.33, abs=0.01) and hang["Samsung"]["danh_gia"] == "thừa"
    assert hang["Apple"]["he_so"] == 0 and hang["Apple"]["danh_gia"] == "thiếu"
    assert hang["ngoài danh mục"]["kho"] == 1
    assert {d["nhom"]: d["kho"] for d in dp["nhom"]["loai"]["dong"]} == {"bình luận gốc": 5, "reply": 1}
    assert dp["video"]["50–94%"]["so_video"] == 1 and dp["video"]["chưa có câu nào"]["so_video"] == 1
    assert dp["video"]["từ 95%"]["so_video"] == 1
    may = {m["may"]: m for m in dp["may"]}
    assert (may["s24u"]["da_gan"], may["s24u"]["cau_D"], may["ip6"]["da_gan"]) == (2, 1, 0)
    assert dp["tom_may"]["do_phu"]["chưa có câu nào"] == 1
    sau = {d["nhom"]: d["kho"] for d in dp["nhom"]["sau_ra_mat"]["dong"]}
    assert sau["0–6 ngày"] == 3 and sau["trên 2 năm"] == 1 and sau["không rõ ngày"] == 1


def test_nhom_nho_khong_xet_dai_dien():
    o = {"lon": [990, 300], "nho": [10, 10]}                           # nhóm nhỏ chiếm 1% kho, dưới mức thì không xét
    hang = {d["nhom"]: d for d in LC.bang_dai_dien(o, 1000, 310, None)}
    assert hang["lon"]["danh_gia"] == "đúng tỉ lệ" and hang["nho"]["danh_gia"] == "thừa"
    o = {"lon": [995, 300], "nho": [5, 5]}
    hang = {d["nhom"]: d for d in LC.bang_dai_dien(o, 1000, 305, None)}
    assert hang["nho"]["danh_gia"] == "nhóm nhỏ, không xét" and hang["nho"]["he_so"] > 1.25


def test_vi_du_trong_huong_dan():
    # Ví dụ tính tay ở docs/3-gan-nhan/huong-dan-bang-phan-bo.md mục 3: đổi số ở đây thì sửa cả hướng dẫn
    k = [kho("c1", "v1"), kho("c2", "v1", reply=True), kho("c3", "v1"),
         kho("c4", "v2", may="ip6", ngay="2014-10-01"), kho("c5", "v2", may="ip6", ngay="2014-10-01"),
         kho("c6", "v3", may="ip6", ngay="2014-10-01")]
    ds = [nhan("c1", nguon="A", noi_ve=(("pin_sac", ("tich_cuc",)), ("pin_sac", ("tieu_cuc",))),
               may_nhac="goi_ten_may"),
          nhan("c2", nguon="A", lien_quan="ngu_canh", muc_dich=("hoi",)),
          nhan("c3", nguon="B", noi_ve=(("camera", ("tich_cuc",)),), muc_dich=("danh_gia", "hoi"), da_dung="co"),
          nhan("c4", nguon="B", noi_ve=(("gia", ("tieu_cuc",)),), may_nhac="goi_ten_may", may_hong=True)]
    tk = thong_ke(ds)
    c = tk["chieu"]
    assert (tk["so_cau"], tk["so_cau_D"], tk["so_cau_may_hong"], tk["ti_le_nhieu_muc_dich"]) == (4, 3, 1, 0.25)
    assert c["lien_quan"]["nhan"]["dien_thoai"]["ti_le"] == 0.75
    assert c["lien_quan"]["lech"]["muc"] == "có nhãn chưa có câu nào"
    pin = c["phan"]["nhan"]["pin_sac"]
    assert (pin["so_cau"], pin["ti_le"], pin["du_kien_test"], pin["train"]) == (1, 0.333333, 250.0, "quá ít")
    assert [c["cap"]["nhan"][m]["so_cau"] for m in ("pin_sac|tich_cuc", "pin_sac|tieu_cuc", "camera|tich_cuc",
                                                    "gia|tieu_cuc", "gia|tich_cuc")] == [1, 1, 1, 1, 0]
    assert c["thai_do"]["nhan"]["tich_cuc"]["so_cau"] == 2 and c["thai_do"]["nhan"]["tieu_cuc"]["so_cau"] == 2
    assert c["muc_dich"]["nhan"]["danh_gia"]["so_cau"] == 3 and c["muc_dich"]["nhan"]["hoi"]["ti_le"] == 0.5
    assert c["da_dung"]["nhan"]["co"]["ti_le"] == 0.25
    t = c["may_nhac"]["nhan"]["goi_ten_may"]
    assert (c["may_nhac"]["so_cau_nen"], t["so_cau"], t["ti_le"], t["du_kien_test"]) == (3, 1, 0.333333, 333.3)
    ln = LC.lech_nguon(ds, [LC.nhan_cua(x) for x in ds])
    D = next(x for x in ln["chi_so"] if x["khoa"] == "lq_D")
    assert D["chung"] == 0.75 and D["theo_nguon"]["A"]["ti_le"] == 0.5 and D["theo_nguon"]["B"]["he_so"] == 1.33
    assert D["theo_nguon"]["A"]["dau"] == "" and D["theo_nguon"]["B"]["dau"] == ""     # nguồn dưới 500 câu
    dp = LC.do_phu(k, ds, {"v1": "n01", "v2": "n02", "v3": "n02"}, LC.may_theo_ma(DANH_MUC))
    assert (dp["so_cau_kho"], dp["so_cau_da_gan"], dp["do_phu"], dp["khong_co_trong_kho"]) == (6, 4, 0.666667, 0)
    lo = {d["nhom"]: d for d in dp["nhom"]["lo"]["dong"]}
    assert (lo["n01"]["da_gan"], lo["n01"]["do_phu"], lo["n02"]["da_gan"], lo["n02"]["do_phu"]) == (3, 1.0, 1, 0.333333)
    assert lo["n01"]["nguon"] == [{"ten": "A", "so_cau": 2}, {"ten": "B", "so_cau": 1}]
    hang = {d["nhom"]: d for d in dp["nhom"]["hang"]["dong"]}
    assert (hang["Samsung"]["he_so"], hang["Samsung"]["danh_gia"]) == (1.5, "thừa")
    assert (hang["Apple"]["he_so"], hang["Apple"]["danh_gia"]) == (0.5, "thiếu")
    loai = {d["nhom"]: d for d in dp["nhom"]["loai"]["dong"]}
    assert (loai["bình luận gốc"]["he_so"], loai["bình luận gốc"]["danh_gia"]) == (0.9, "đúng tỉ lệ")
    assert (loai["reply"]["he_so"], loai["reply"]["danh_gia"]) == (1.5, "thừa")
    sau = {d["nhom"]: (d["kho"], d["da_gan"]) for d in dp["nhom"]["sau_ra_mat"]["dong"]}
    assert sau == {"0–6 ngày": (3, 3), "7–29 ngày": (3, 1)}
    assert {k_: v["so_video"] for k_, v in dp["video"].items()} == \
        {"chưa có câu nào": 1, "dưới 50%": 0, "50–94%": 1, "từ 95%": 1}
    assert [(m["may"], m["kho"], m["da_gan"], m["cau_D"]) for m in dp["may"]] == [("ip6", 3, 1, 1), ("s24u", 3, 3, 2)]


def test_chay_khong_lo_chu_va_chay_lai_giong_nhau(tmp_path):
    bi_mat = "CHỮ BÍ MẬT pin trâu"
    with open(tmp_path / "nhan.jsonl", "w", encoding="utf-8") as f:
        for x in (nhan("cid_bi_mat_1"), nhan("cid_bi_mat_2", lien_quan="khong_lien_quan")):
            f.write(json.dumps({**x, "video_id": "vid_bi_mat", "binh_luan": bi_mat, "binh_luan_cha": ""},
                               ensure_ascii=False) + "\n")
    with open(tmp_path / "kho.jsonl", "w", encoding="utf-8") as f:
        for cid in ("cid_bi_mat_1", "cid_bi_mat_2", "cid_bi_mat_3"):
            f.write(json.dumps({"comment_id": cid, "video_id": "vid_bi_mat", "model": "s24u", "parent_id": None,
                                "published_at": "2024-01-20T00:00:00Z", "text_clean": bi_mat},
                               ensure_ascii=False) + "\n")
        f.write(json.dumps({"comment_id": "rong", "video_id": "vid_bi_mat", "text_clean": "  "}) + "\n")
    (tmp_path / "chia.json").write_text(json.dumps({"nguoi": {"n01": {"video_ids": ["vid_bi_mat"]}}}),
                                        encoding="utf-8")
    ra = tmp_path / "ra"
    kq = LC.chay(tmp_path / "nhan.jsonl", tmp_path / "kho.jsonl", tmp_path / "chia.json", ra, DANH_MUC)
    assert kq["do_phu"]["so_cau_kho"] == 3 and kq["do_phu"]["so_cau_da_gan"] == 2       # câu rỗng không tính
    assert kq["tong_ket"][0]["mat"] == "Lượng nhãn"
    lan_1 = {p.name: p.read_bytes() for p in ra.iterdir()}
    assert set(lan_1) == {"phan_bo_do_phu.md", "phan_bo_do_phu.json"}
    for noi_dung in lan_1.values():
        chu = noi_dung.decode("utf-8")
        assert "BÍ MẬT" not in chu and "cid_bi_mat" not in chu and "vid_bi_mat" not in chu
    md = lan_1["phan_bo_do_phu.md"].decode("utf-8")
    assert "## 1. Bảng đánh giá tổng" in md and "### 4.1 Theo lô chia việc" in md
    LC.chay(tmp_path / "nhan.jsonl", tmp_path / "kho.jsonl", tmp_path / "chia.json", ra, DANH_MUC)
    assert lan_1 == {p.name: p.read_bytes() for p in ra.iterdir()}
