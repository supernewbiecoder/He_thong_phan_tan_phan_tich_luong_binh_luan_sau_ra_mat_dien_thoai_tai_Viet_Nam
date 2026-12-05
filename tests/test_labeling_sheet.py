"""Mục đích: Kiểm bộ nhãn chốt khớp contract v3, lấy mẫu A và xuất phiếu (src/labeling/sheet.py), kiểm và gộp phiếu (check_sheet.py), ước lượng mẫu A và đo luật (estimate.py), so luật với mô hình spam (src/models/spam/train.py); cập nhật lần cuối: 2026-12-04.

Chỉ dùng câu và dữ liệu tự soạn. Chạy: python -m pytest tests/test_labeling_sheet.py -q
"""

import json
import random

import pytest

from src.labeling import check_sheet as CS
from src.labeling import estimate as UL
from src.labeling import final_labels as FL
from src.labeling import sheet as SH
from src.io_utils import GOC, doc_csv, ghi_csv

MA_MAY = {"s24u", "ip15prm", "s23u"}


# ---------------------------------------------------------------- bộ nhãn và contract

def test_contract_enums_match_the_finalized_label_set():
    schema = json.loads((GOC / "contracts" / "aspect-mention.schema.json").read_text(encoding="utf-8"))
    p = schema["properties"]
    assert p["schema_version"] == {"const": 3}
    assert p["aspect"]["enum"] == list(FL.DIM2_LABELS)
    assert p["sentiment"]["enum"] == list(FL.ATTITUDES)
    assert p["purposes"]["items"]["enum"] == list(FL.PURPOSES)
    assert [x for x in p["model_mention"]["enum"] if x] == list(FL.MODEL_MENTION)
    assert p["defect_type"] == {"type": "null", "description": p["defect_type"]["description"]}
    assert len(FL.ASPECTS) == 11 and "nhiet_do" not in FL.DIM2_LABELS and "am_thanh" not in FL.DIM2_LABELS
    for old in ("BATTERY", "DISPLAY", "PERFORMANCE", "WARRANTY", "pos", "neg"):
        assert old not in json.dumps(p["aspect"]) + json.dumps(p["sentiment"])


# ---------------------------------------------------------------- lấy mẫu, phiếu

def binh_luan(i, spam=False, viet=True, video=None, text=None):
    return {"comment_id": f"c{i:04d}", "video_id": video or f"v{i % 40:02d}", "model": "s24u", "parent_id": None,
            "parent_text": None, "text_clean": text or f"bình luận số {i} @Nguyen Van A pin trâu",
            "is_spam": spam, "is_vietnamese": viet, "spam_reasons": ["lien_ket"] if spam else [],
            "pipeline_version": "processing-2.0"}


@pytest.fixture()
def du_lieu(tmp_path):
    rng = random.Random(1)
    dong = [binh_luan(i, spam=i < 300, viet=not (300 <= i < 360)) for i in range(2000)]
    dong.append({**binh_luan(9999), "text_clean": "  "})   # rỗng: ngoài khung
    rng.shuffle(dong)
    vao = tmp_path / "comments.jsonl"
    vao.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong), encoding="utf-8")
    return vao


def test_sample_a_strata_weights_and_assignment(du_lieu, tmp_path):
    man = SH.chay(du_lieu, tmp_path / "labels", nguoi=[f"n{i:02d}" for i in range(1, 12)])
    assert man["nguon"]["so_binh_luan_rong"] == 1
    assert man["tang"] == {"A1": {"N_h": 300, "n_h": 150}, "A2": {"N_h": 60, "n_h": 60},
                           "A3": {"N_h": 1640, "n_h": 600}}   # A2 ít hơn cỡ mẫu: lấy hết
    mau = UL.doc_jsonl(tmp_path / "labels" / "mau_a.jsonl")
    assert len(mau) == 810 and len({m["comment_id"] for m in mau}) == 810
    hc = [m for m in mau if m["hieu_chinh"]]
    assert len(hc) == 50 and not any(m["nguoi_gan"] for m in hc)
    doi = [m for m in mau if m["gan_doi"]]
    assert len(doi) == pytest.approx(200, abs=2)
    assert all(len(set(m["nguoi_gan"])) == 2 for m in doi)
    assert all(len(m["nguoi_gan"]) == 1 for m in mau if not m["gan_doi"] and not m["hieu_chinh"])
    tai = [sum(n in m["nguoi_gan"] for m in mau) for n in man["nguoi_gan"]]
    assert max(tai) - min(tai) <= 1                                       # chia đều
    # chạy lại ra đúng mẫu đó (seed cố định)
    SH.chay(du_lieu, tmp_path / "lai", nguoi=man["nguoi_gan"])
    assert UL.doc_jsonl(tmp_path / "lai" / "mau_a.jsonl") == mau


def test_sheets_hide_strata_mask_names_and_carry_dropdowns(du_lieu, tmp_path):
    from openpyxl import load_workbook

    SH.chay(du_lieu, tmp_path / "labels", nguoi=["an", "binh"])
    phieu = tmp_path / "labels" / "phieu"
    dong = doc_csv(phieu / "mau_a_an.csv")
    assert list(dong[0]) == list(SH.COT_PHIEU)
    assert not {"tang", "trong_so", "is_spam", "author_hash", "author_name"} & set(dong[0])
    assert all("Nguyen" not in d["binh_luan"] and "@[người dùng]" in d["binh_luan"] for d in dong)
    assert {d["nguoi_gan"] for d in dong} == {"an"}
    wb = load_workbook(phieu / "mau_a_an.xlsx")
    assert wb.sheetnames == ["phieu", "danh_sach_nhan", "danh_muc_may"]
    ds = wb["phieu"].data_validations.dataValidation
    assert any('"D,N,B,L,X"' == v.formula1 for v in ds)
    assert any("danh_muc_may!" in v.formula1 and not v.showErrorMessage for v in ds)   # ten_may: gợi ý, không chặn
    nhan = doc_csv(phieu / "danh_sach_nhan.csv")
    assert {"pin_sac", "may_chung", "quang_cao", "tich_cuc"} <= {d["nhan"] for d in nhan}


def test_sheets_are_not_overwritten_once_someone_has_filled_them(du_lieu, tmp_path):
    SH.chay(du_lieu, tmp_path / "labels", nguoi=["an", "binh"])
    p = tmp_path / "labels" / "phieu" / "mau_a_an.csv"
    dong = doc_csv(p)
    dong[0]["lien_quan"] = "D"
    ghi_csv(p, SH.COT_PHIEU, dong)
    with pytest.raises(SystemExit, match="đã có người điền"):
        SH.chay(du_lieu, tmp_path / "labels", nguoi=["an", "binh"])


# ---------------------------------------------------------------- đọc, kiểm phiếu

def phieu(**k):
    d = {"stt": "1", "comment_id": "c1", "nguoi_gan": "an", "tieng_viet": "co", "lien_quan": "D",
         "noi_ve_thai_do": "cam+", "muc_dich": "dg", "da_dung": "k", "may_nhac": "k", "ten_may": "",
         "chua_chac": "", "ghi_chu": ""}
    return {**d, **k}


def test_reads_abbreviations_full_names_models_and_comparisons():
    x, _ = CS.doc_dong(phieu(noi_ve_thai_do="cam+-, gia0", muc_dich="dg, hoi"), MA_MAY)
    assert x["noi_ve"] == [{"aspect": "camera", "thai_do": ["tich_cuc", "tieu_cuc"], "may": None, "so_voi": None,
                            "ben_hon": None},
                           {"aspect": "gia", "thai_do": ["khong_danh_gia"], "may": None, "so_voi": None, "ben_hon": None}]
    assert x["muc_dich"] == ["danh_gia", "hoi"] and x["tieng_viet"] is True
    x, _ = CS.doc_dong(phieu(noi_ve_thai_do="pin=@s24u>ip15prm, cam+@s24u", may_nhac="t", ten_may="s24u; ip15prm"),
                       MA_MAY)
    assert x["noi_ve"][0] == {"aspect": "pin_sac", "thai_do": ["so_sanh"], "may": "s24u", "so_voi": "ip15prm",
                              "ben_hon": "s24u"}
    x, _ = CS.doc_dong(phieu(noi_ve_thai_do="camera:tich_cuc", lien_quan="dien_thoai", muc_dich="danh_gia"), MA_MAY)
    assert x["noi_ve"][0]["aspect"] == "camera"


@pytest.mark.parametrize("sua, loi", [
    ({"tieng_viet": ""}, "tieng_viet"),
    ({"lien_quan": "N"}, "khác D thì để trống"),
    ({"noi_ve_thai_do": ""}, "phải có noi_ve_thai_do"),
    ({"noi_ve_thai_do": "cam"}, "không đọc được"),
    ({"noi_ve_thai_do": "nd+"}, "không phải nhãn chiều 2"),          # nhiet_do đã gộp vào hieu_nang
    ({"muc_dich": ""}, "muc_dich không được trống"),
    ({"may_nhac": "t"}, "phải ghi ten_may"),
    ({"ten_may": "s24u"}, "khác t thì để trống"),
    ({"noi_ve_thai_do": "cam+@s24u", "may_nhac": "t", "ten_may": "ip15prm"}, "phải có trong ten_may"),
    ({"noi_ve_thai_do": "cam+, pin-", "may_nhac": "t", "ten_may": "s24u;ip15prm"}, "phải ghi @mã máy"),
    ({"noi_ve_thai_do": "pin+@s24u>ip15prm", "may_nhac": "t", "ten_may": "s24u;ip15prm"}, "không phải so sánh"),
])
def test_self_check_rules_of_the_guideline(sua, loi):
    with pytest.raises(CS.LoiPhieu, match=loi):
        CS.doc_dong(phieu(**sua), MA_MAY)


def test_warnings_do_not_block():
    _, cb = CS.doc_dong(phieu(muc_dich="bl", may_nhac="t", ten_may="iphone99", noi_ve_thai_do="pin-"), MA_MAY)
    assert any("không có trong danh mục" in c for c in cb) and any("bao_loi" in c for c in cb)


def test_model_names_are_written_without_spaces():
    # đặc tả bộ nhãn mục 6 (02/12): tên máy ngoài danh mục viết liền; có dấu cách thì phiếu người gán bị báo lỗi
    with pytest.raises(CS.LoiPhieu, match="viết liền"):
        CS.doc_dong(phieu(may_nhac="t", ten_may="htc m8"), MA_MAY)
    # nhãn LLM cũ: bước gộp bỏ dấu cách ở ten_may và ở phần máy sau @, rồi mới kiểm
    cu = phieu(noi_ve_thai_do="hn=@ip6>htc m8, cam + @ ip6", may_nhac="t", ten_may="ip6; htc m8")
    x, _ = CS.doc_dong(CS.chuan_hoa_may(cu), MA_MAY)
    assert x["ten_may"] == ["htcm8", "ip6"]
    assert x["noi_ve"][0] == {"aspect": "hieu_nang", "thai_do": ["so_sanh"], "may": "ip6", "so_voi": "htcm8",
                              "ben_hon": "ip6"}
    assert CS.chuan_hoa_may(phieu())["noi_ve_thai_do"] == "cam+" and CS.chuan_hoa_may(phieu())["ten_may"] == ""


def test_brand_names_are_not_model_names():
    # đặc tả bộ nhãn mục 7, điểm 19 (02/12): tên hãng, tên dòng không ghi vào ten_may
    with pytest.raises(CS.LoiPhieu, match="tên hãng"):
        CS.doc_dong(phieu(may_nhac="t", ten_may="iphone"), MA_MAY)
    with pytest.raises(CS.LoiPhieu, match="tên hãng"):
        CS.doc_dong(phieu(noi_ve_thai_do="cam+@s24u, pin-@xiaomi", may_nhac="t", ten_may="s24u; Xiaomi"), MA_MAY)
    x, _ = CS.doc_dong(phieu(noi_ve_thai_do="tk+", may_nhac="h"), MA_MAY)          # chỉ hãng: để trống ten_may
    assert x["may_nhac"] == "chi_hang" and x["ten_may"] == []
    x, _ = CS.doc_dong(phieu(may_nhac="t", ten_may="ipse"), MA_MAY)                # điểm 13: máy cụ thể không có số
    assert x["ten_may"] == ["ipse"]
    x, _ = CS.doc_dong(phieu(may_nhac="t", ten_may="pixel"), {"pixel"})            # có trong danh mục thì là tên máy
    assert x["ten_may"] == ["pixel"]


def test_model_codes_ignore_case():
    # danh mục có mã chữ hoa (vivoX100p); ghi chữ thường vẫn là máy trong danh mục, không bị cảnh báo
    _, cb = CS.doc_dong(phieu(may_nhac="t", ten_may="vivox100p"), {"vivoX100p"})
    assert not any("không có trong danh mục" in c for c in cb)
    x, _ = CS.doc_dong(phieu(noi_ve_thai_do="cam+@VivoX100p, pin-@S24U", may_nhac="t", ten_may="vivoX100p; s24u"),
                       {"vivoX100p", "s24u"})
    assert [p["may"] for p in x["noi_ve"]] == ["vivox100p", "s24u"]


# ---------------------------------------------------------------- gộp, phân xử, ước lượng

def dien(p, theo_id):
    dong = doc_csv(p)
    for d in dong:
        d.update(theo_id(d))
    ghi_csv(p, SH.COT_PHIEU, dong)


def nhan_that(i_so):
    """Nhãn 'thật' tự đặt: bình luận số chia hết cho 7 là spam, 300–359 là ngoại ngữ."""
    spam = i_so % 7 == 0
    return {"tieng_viet": "khong" if 300 <= i_so < 360 else "co", "lien_quan": "N" if spam else "D",
            "noi_ve_thai_do": "" if spam else "pin+", "muc_dich": "qc" if spam else "dg", "da_dung": "k",
            "may_nhac": "k", "ten_may": ""}


def test_merge_agreements_disagreements_and_adjudication(du_lieu, tmp_path, monkeypatch):
    ra = tmp_path / "labels"
    SH.chay(du_lieu, ra, nguoi=["an", "binh", "chi"])
    phieu_dir = ra / "phieu"
    for p in phieu_dir.glob("mau_a_*.csv"):
        ten = p.stem.split("_")[-1]

        def gan(d, ten=ten):
            x = nhan_that(int(d["comment_id"][1:]))
            if ten == "chi" and int(d["stt"]) % 5 == 0:
                x["muc_dich"] = "dg, hoi"                       # chi lệch ở một số dòng
            return x
        dien(p, gan)
        p.with_suffix(".xlsx").unlink()                         # chỉ còn CSV đã điền
    dien(phieu_dir / "hieu_chinh_50.csv", lambda d: {**nhan_that(int(d["comment_id"][1:])), "nguoi_gan": "ca_nhom"})
    (phieu_dir / "hieu_chinh_50.xlsx").unlink()
    danh_muc = tmp_path / "pipeline.yaml"
    danh_muc.write_text("models:\n  - name: s24u\n    title: Samsung Galaxy S24 Ultra\n    launch_date: '2024-01-31'\n",
                        encoding="utf-8")
    kq = CS.gop(phieu_dir, ra, danh_muc)
    assert kq["so_ca_lech_chua_phan_xu"] > 0
    assert kq["so_nhan_chuan"] + kq["so_ca_lech_chua_phan_xu"] == kq["so_binh_luan_co_nhan"] == 810
    so_px = doc_csv(ra / "so_phan_xu.csv")
    for d in so_px:                                              # người thứ ba quyết
        d.update({f"px_{k}": v for k, v in nhan_that(int(d["comment_id"][1:])).items()}, px_nguoi_phan_xu="dung")
    ghi_csv(ra / "so_phan_xu.csv", CS.COT_PX, so_px)
    kq = CS.gop(phieu_dir, ra, danh_muc)
    assert kq["so_ca_lech_chua_phan_xu"] == 0 and kq["so_nhan_chuan"] == 810
    assert kq["dong_thuan"]["lien_quan"]["dong_y_tho"] == 1.0
    nhan = UL.doc_jsonl(ra / "nhan_binh_luan.jsonl")
    assert all(x["label_source"] == "human" for x in nhan) and any(x["phan_xu"] for x in nhan)

    kq = UL.uoc_luong(UL.doc_jsonl(ra / "mau_a.jsonl"), nhan)
    that_spam = sum(1 for i in range(2000) if i % 7 == 0) / 2000
    assert kq["ty_le"]["spam"]["ktc95"][0] <= that_spam <= kq["ty_le"]["spam"]["ktc95"][1]
    assert kq["ty_le"]["khong_phai_tieng_viet"]["uoc_luong"] == pytest.approx(60 / 2000)
    luat = kq["luat_spam"]["quy_ve_ca_du_lieu"]
    # luật gắn 300 bình luận đầu; spam thật là số chia hết cho 7 => precision ≈ 43/300
    assert luat["precision"] == pytest.approx(sum(1 for i in range(300) if i % 7 == 0) / 300, abs=0.05)
    assert kq["luat_tieng_viet"]["quy_ve_ca_du_lieu"]["precision"] == 1.0


# ---------------------------------------------------------------- nhãn Gemini, mô hình spam (CV11, đặc tả 01/12)

COT_GEMINI = ("stt", "comment_id", "video_id", "may_video", "la_reply", "binh_luan", "binh_luan_cha", "nguoi_gan",
              "tieng_viet", "lien_quan", "noi_ve_thai_do", "muc_dich", "da_dung", "may_nhac", "ten_may", "chua_chac",
              "ghi_chu")


def ghi_gemini(p, dong):
    import csv

    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT_GEMINI)
        w.writeheader()
        for d in dong:
            w.writerow({c: "" for c in COT_GEMINI} | d)


def gemini_dong(i, spam=False, tv="co", video=None, **k):
    return {"comment_id": f"c{i:04d}", "video_id": video or f"v{i % 40:02d}", "binh_luan": f"bình luận {i}",
            "tieng_viet": tv, "lien_quan": "N" if spam else "D", "muc_dich": "qc" if spam else "dg"} | k


def test_gemini_reader_takes_spam_and_language_and_skips_broken_rows(tmp_path):
    from src.labeling.gemini_labels import doc_gemini, la_spam

    assert la_spam("qc") and la_spam("dg, quang_cao") and la_spam("QC; tt")
    assert not la_spam("dg, mg") and not la_spam("ma_la, dg") and not la_spam("")
    p = tmp_path / "g.csv"
    ghi_gemini(p, [gemini_dong(1, spam=True), gemini_dong(2, tv="k"), gemini_dong(3, tv="khong"),
                   gemini_dong(4, binh_luan="  "), gemini_dong(5, noi_ve_thai_do="#ERROR!"), gemini_dong(6, tv="?"),
                   gemini_dong(1), gemini_dong(7, video_id="")])
    dong, bo = doc_gemini(p)
    assert [(d["comment_id"], d["spam"], d["ngoai_ngu"]) for d in dong] == [
        ("c0001", True, False), ("c0002", False, True), ("c0003", False, True)]
    assert dict(bo) == {"binh_luan_rong": 1, "loi_cong_thuc_excel": 1, "tieng_viet_khong_hop_le": 1,
                        "trung_comment_id": 1, "thieu_comment_id_hoac_video_id": 1}


def test_rule_versus_gemini_counts_match_a_hand_example(tmp_path):
    # 10 bình luận: Gemini gán spam 0..3; luật gắn 2..5 => tp 2, fp 2, fn 2 => P = R = 0,5
    gemini = [{"comment_id": f"c{i}", "video_id": f"v{i % 3}", "spam": i < 4, "ngoai_ngu": i == 9} for i in range(10)]
    luat = {f"c{i}": {"is_spam": 2 <= i < 6, "is_vietnamese": i not in (8, 9)} for i in range(10)}
    luat.pop("c7")   # không có trong file tiền xử lý: bỏ
    kq = UL.so_voi_gemini(gemini, luat, {"binh_luan_rong": 1})
    assert kq["so_khop_tien_xu_ly"] == 9 and "KHÔNG phải nhãn người" in kq["LUU_Y"]
    s = kq["luat_spam"]
    assert (s["so_that"], s["so_luat_gan"], s["so_ca_hai"]) == (4, 4, 2)
    assert s["precision"] == pytest.approx(0.5) and s["recall"] == pytest.approx(0.5)
    assert set(s["vi_du_duyet_tay"]["luat_co_gemini_khong"]) == {"c4", "c5"}
    assert set(s["vi_du_duyet_tay"]["gemini_co_luat_khong"]) == {"c0", "c1"}
    v = kq["luat_tieng_viet"]
    assert v["precision"] == pytest.approx(0.5) and v["recall"] == pytest.approx(1.0)


def test_threshold_search_prefers_precision_and_respects_the_rule_gate():
    from src.models.spam.train import nguong_tot

    y = [1, 1, 0, 1, 0, 0]
    diem = [0.9, 0.8, 0.7, 0.6, 0.2, 0.1]
    assert nguong_tot(y, diem) == pytest.approx(0.8)            # P = 1, R = 2/3: F0,5 cao nhất
    cong = [True, False, True, True, True, True]
    assert nguong_tot(y, diem, cong=cong) == pytest.approx(0.9)  # 0,8 bị chặn: 0,9 (P 1, R 1/3) hơn 0,6 (P 2/3, R 2/3)


def chuan_bi_train(tmp_path, monkeypatch, so_spam):
    from src.models.spam import train as TR

    monkeypatch.setattr(TR, "RA", tmp_path)
    monkeypatch.setattr(TR, "MO_HINH", tmp_path / "artifacts" / "spam-ml.joblib")
    monkeypatch.setattr(TR, "GOC", tmp_path)
    monkeypatch.setattr(TR, "KET_QUA", tmp_path / "spam_ml_eval.json")
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"test_video_ids": ["v00", "v01"]}), encoding="utf-8")
    monkeypatch.setattr(TR, "SPLIT", split)
    dong_g, dong_bl = [], []
    for i in range(400):
        spam = (i % 10 == 3) and i < so_spam * 10 + 3 if so_spam else False
        chu = f"inbox zalo 09{i:08d} nhận quà miễn phí" if spam else f"máy này pin trâu camera đẹp lần {i}"
        dong_g.append(gemini_dong(i, spam=spam))
        dong_bl.append(binh_luan(i, spam=spam and i % 20 == 3, text=chu))
    g = tmp_path / "g.csv"
    ghi_gemini(g, dong_g)
    vao = tmp_path / "comments.jsonl"
    vao.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong_bl), encoding="utf-8")
    return TR, g, vao


def test_spam_model_refuses_to_train_without_enough_gemini_spam(tmp_path, monkeypatch):
    TR, g, vao = chuan_bi_train(tmp_path, monkeypatch, so_spam=5)
    with pytest.raises(SystemExit, match="Chưa huấn luyện"):
        TR.chay(g, vao)


def test_spam_model_learns_on_train_videos_only_and_waits_for_human_labels(tmp_path, monkeypatch):
    TR, g, vao = chuan_bi_train(tmp_path, monkeypatch, so_spam=39)
    kq = TR.chay(g, vao)
    # video v00, v01 là video test: 2/40 video, 20 trên 400 dòng bị bỏ, không học
    assert kq["nguon_nhan_hoc"]["dong_bo_qua"]["thuoc_video_test"] == 20
    assert kq["so_train"] == 380 and kq["so_spam_gemini_train"] == sum(
        1 for i in range(400) if i % 10 == 3 and i < 393 and i % 40 not in (0, 1))
    assert set(kq["chon_mo_hinh_cv"]) == set(TR.build_candidates())
    assert "minh họa" in kq["cv_so_voi_gemini"]["LUU_Y"]
    assert kq["cv_so_voi_gemini"]["ml"]["recall"] > 0.5        # spam giả rất dễ nhận
    assert kq["cham_nhan_nguoi_video_test"]["trang_thai"] == "chua_co_nhan_nguoi"
    assert (tmp_path / "artifacts" / "spam-ml.joblib").exists()
    assert json.loads((tmp_path / "spam_ml_eval.json").read_text(encoding="utf-8"))["mo_hinh_chon"] == kq["mo_hinh_chon"]


# ---------------------------------------------------------------- _tim_mau fallback (CV11, 04/12)

def test_tim_mau_prefers_mau_gop_over_mau_a(tmp_path):
    (tmp_path / "mau_gop.jsonl").write_text("{}\n", encoding="utf-8")
    (tmp_path / "mau_a.jsonl").write_text("{}\n", encoding="utf-8")
    p, ten = UL._tim_mau(None, ra=tmp_path)
    assert p == tmp_path / "mau_gop.jsonl" and ten == "mau_gop"


def test_tim_mau_falls_back_to_mau_a(tmp_path):
    (tmp_path / "mau_a.jsonl").write_text("{}\n", encoding="utf-8")
    p, ten = UL._tim_mau(None, ra=tmp_path)
    assert p == tmp_path / "mau_a.jsonl" and ten == "mau_a"


def test_tim_mau_explicit_name_overrides_default(tmp_path):
    (tmp_path / "mau_gop.jsonl").write_text("{}\n", encoding="utf-8")
    (tmp_path / "mau_a.jsonl").write_text("{}\n", encoding="utf-8")
    p, ten = UL._tim_mau("mau_a.jsonl", ra=tmp_path)
    assert p == tmp_path / "mau_a.jsonl" and ten == "mau_a"


def test_tim_mau_raises_when_no_sample_found(tmp_path):
    with pytest.raises(SystemExit, match="Không tìm thấy"):
        UL._tim_mau(None, ra=tmp_path)


def test_tim_mau_raises_when_explicit_file_missing(tmp_path):
    with pytest.raises(SystemExit, match="Không tìm thấy file mẫu"):
        UL._tim_mau("khong_co.jsonl", ra=tmp_path)
