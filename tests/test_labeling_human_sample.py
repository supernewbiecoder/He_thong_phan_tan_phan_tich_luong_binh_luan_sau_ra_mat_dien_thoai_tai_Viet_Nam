"""Mục đích: Kiểm lấy mẫu người gán theo tầng, đợt hiệu chỉnh, chia hai người mỗi câu và phiếu trống (src/labeling/human_sample.py, docs/3-gan-nhan/dac-ta.md mục 4, 5) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-03."""

import json
from collections import Counter

import pytest

from src.labeling import check_sheet as CS
from src.labeling import human_sample as HS
from src.labeling.sample import _ghi_csv, doc_csv
from src.labeling.sheet import COT_PHIEU
from src.models.split import SPLIT_VERSION

NGUOI = ["an", "binh", "chi", "dung", "em"]


def nhan_cho(cid, video, i):
    """Nhãn LLM tự soạn theo số thứ tự câu trong video, để có đủ các tầng. Trả None: câu không có nhãn sạch."""
    k = i % 12
    d = {"comment_id": cid, "video_id": video, "nguon": "m1" if i % 2 else "m2", "tieng_viet": True,
         "lien_quan": "dien_thoai", "noi_ve": [{"aspect": "pin_sac", "thai_do": ["tich_cuc"]}], "muc_dich": ["danh_gia"]}
    if k == 0:   # bảo hành hiếm hơn pin: vào tầng bảo hành
        d["noi_ve"] = [{"aspect": "pin_sac", "thai_do": ["tieu_cuc"]}, {"aspect": "bao_hanh_sua_chua", "thai_do": ["tieu_cuc"]}]
    elif k == 1:
        d.update(lien_quan="khong_lien_quan", noi_ve=[], muc_dich=["dua"])
    elif k == 2:
        d.update(lien_quan="nguoi_binh_luan", noi_ve=[], muc_dich=["cong_kich"])
    elif k == 3:
        d.update(lien_quan="ngu_canh", noi_ve=[], muc_dich=["thong_tin"])
    elif k == 4:
        d.update(noi_ve=[{"aspect": "camera", "thai_do": ["tieu_cuc"]}], muc_dich=["bao_loi"])
    elif k == 5:
        d.update(lien_quan="ngu_canh", noi_ve=[], muc_dich=["minigame"])
    elif k == 6:
        d.update(lien_quan="khong_lien_quan", noi_ve=[], muc_dich=["quang_cao"])
    elif k == 7:
        d.update(tieng_viet=False, lien_quan="khong_xac_dinh", noi_ve=[], muc_dich=["khong_xac_dinh"])
    elif k == 8 and video.startswith("t"):   # chỉ video test có câu thiếu nhãn; video học phủ đủ để bốc hiệu chỉnh
        return None
    elif k == 9:
        d["noi_ve"] = [{"aspect": "camera", "thai_do": ["tich_cuc"]}]
    return d


def lam_du_lieu(thu_muc, so_test=100, so_hoc=100, cau_moi_video=12):
    """Video test t000…, video học h000…; mỗi video cau_moi_video câu. Câu số 10 của mỗi video luật gắn spam, câu
    số 11 luật gắn không phải tiếng Việt. Câu đầu mỗi video nhắc tên người, để kiểm phiếu đã che tên."""
    kho, nhan = [], []
    test = [f"t{i:03d}" for i in range(so_test)]
    hoc = [f"h{i:03d}" for i in range(so_hoc)]
    for v in test + hoc:
        for i in range(cau_moi_video):
            cid = f"{v}_{i:02d}"
            chu = f"câu {cid} @NguyenVanA pin trâu" if i == 0 else f"câu tự soạn {cid}"
            kho.append({"comment_id": cid, "video_id": v, "model": "s24u", "parent_id": None, "parent_text": None,
                        "text_clean": chu, "is_spam": i == 10, "is_vietnamese": i != 11,
                        "spam_reasons": ["lien_ket"] if i == 10 else []})
            x = nhan_cho(cid, v, i)
            if x:
                nhan.append(x)
    split = {"split_version": SPLIT_VERSION, "test_video_ids": test,
             "phan_hoc": {str(k + 1): hoc[k::5] for k in range(5)}}
    p = {"split": thu_muc / "split.json", "nhan": thu_muc / "nhan_sach.jsonl", "kho": thu_muc / "comments.jsonl"}
    p["split"].write_text(json.dumps(split), encoding="utf-8")
    for ten, dong in (("nhan", nhan), ("kho", kho)):
        p[ten].write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong), encoding="utf-8")
    danh_muc = thu_muc / "pipeline.yaml"
    danh_muc.write_text("models:\n  - name: s24u\n    title: Samsung Galaxy S24 Ultra\n    launch_date: '2024-01-31'\n",
                        encoding="utf-8")
    p["danh_muc"] = danh_muc
    return p


def chay(p, ra, **k):
    return HS.chay(p["split"], p["nhan"], p["kho"], ra, k.pop("nguoi", NGUOI), danh_muc=p["danh_muc"], **k)


def doc_jsonl(p):
    return [json.loads(d) for d in p.read_text(encoding="utf-8").splitlines() if d.strip()]


@pytest.fixture()
def da_chay(tmp_path):
    p = lam_du_lieu(tmp_path)
    ra = tmp_path / "labels"
    man = chay(p, ra)
    return p, ra, man


def test_tang_xet_tu_tren_xuong():
    def r(spam=False, viet=True):
        return {"is_spam": spam, "is_vietnamese": viet}

    def n(**k):
        return {"lien_quan": "dien_thoai", "tieng_viet": True, "phan": ["pin_sac"], "muc_dich": ["danh_gia"]} | k

    hiem = {"pin_sac": (100, "pin_sac"), "bao_hanh_sua_chua": (3, "bao_hanh_sua_chua")}.get
    assert HS.tang_cua(r(spam=True, viet=False), n(), hiem) == "t01"           # luật spam trước mọi thứ
    assert HS.tang_cua(r(viet=False), n(), hiem) == "t02"
    assert HS.tang_cua(r(), None, hiem) == "t23"                                # không có nhãn LLM sạch
    assert HS.tang_cua(r(), n(muc_dich=["quang_cao", "bao_loi"]), hiem) == "t03"
    assert HS.tang_cua(r(), n(tieng_viet=False), hiem) == "t03"
    assert HS.tang_cua(r(), n(muc_dich=["bao_loi"]), hiem) == "t04"           # báo lỗi trước khía cạnh
    assert HS.tang_cua(r(), n(muc_dich=["minigame"]), hiem) == "t05"
    assert HS.tang_cua(r(), n(phan=["pin_sac", "bao_hanh_sua_chua"]), hiem) == HS.MA_KHIA_CANH["bao_hanh_sua_chua"]
    assert HS.tang_cua(r(), n(lien_quan="khong_lien_quan", phan=[]), hiem) == "t20"
    assert HS.tang_cua(r(), n(lien_quan="nguoi_binh_luan", phan=[]), hiem) == "t21"
    assert HS.tang_cua(r(), n(lien_quan="ngu_canh", phan=[]), hiem) == "t22"


def test_so_lay_dung_dinh_muc_va_trong_so(da_chay):
    _, ra, man = da_chay
    mau = doc_jsonl(ra / "mau_gop.jsonl")
    bang = {t["tang"]: t for t in man["mau_gop"]["tang"]}
    for t, x in bang.items():
        assert x["n_h"] == min(x["dinh_lay"], x["N_h"])                     # 12 câu mỗi video: giới hạn 15 không chạm
    assert bang["t01"]["N_h"] == bang["t02"]["N_h"] == 100                  # câu số 10, 11 của mỗi video
    assert bang["t23"]["N_h"] == 100 and bang["t23"]["n_h"] == 20
    assert bang[HS.MA_KHIA_CANH["bao_hanh_sua_chua"]]["n_h"] == 45
    for r in mau:
        x = bang[r["tang"]]
        assert r["N_h"] == x["N_h"] and r["n_h"] == x["n_h"] and r["trong_so"] == pytest.approx(x["N_h"] / x["n_h"])
        assert r["video_id"].startswith("t")
    assert len(mau) == man["mau_gop"]["so_cau"] == sum(x["n_h"] for x in bang.values())


def test_moi_video_toi_da_15_cau(tmp_path):
    p = lam_du_lieu(tmp_path, so_test=3, cau_moi_video=120)
    chay(p, tmp_path / "labels")
    mau = doc_jsonl(tmp_path / "labels" / "mau_gop.jsonl")
    assert len(mau) == 45 and max(Counter(r["video_id"] for r in mau).values()) == 15


def test_moi_cau_hai_nguoi_khac_nhau_va_chia_deu(da_chay):
    _, ra, man = da_chay
    mau = doc_jsonl(ra / "mau_gop.jsonl")
    assert all(len(r["nguoi_gan"]) == 2 and len(set(r["nguoi_gan"])) == 2 for r in mau)
    tai = Counter(n for r in mau for n in r["nguoi_gan"])
    assert max(tai.values()) - min(tai.values()) <= 1
    assert {k: v for k, v in man["so_dong_moi_phieu"].items() if k.startswith("mau_gop_")} == \
        {f"mau_gop_{n}": tai[n] for n in NGUOI}


def test_hieu_chinh_lay_tu_video_hoc_moi_tang_it_nhat_hai(da_chay):
    _, ra, man = da_chay
    hc = doc_jsonl(ra / "hieu_chinh_50.jsonl")
    assert len(hc) == 50 and all(r["video_id"].startswith("h") for r in hc)
    assert max(Counter(r["video_id"] for r in hc).values()) <= HS.CAP_HIEU_CHINH
    for x in man["hieu_chinh"]["tang"]:
        assert x["n_h"] >= min(2, x["N_h"])
    test_ids = {r["comment_id"] for r in doc_jsonl(ra / "mau_gop.jsonl")}
    assert not test_ids & {r["comment_id"] for r in hc}


def test_phieu_khong_lo_tang_nhan_llm_va_ten_nguoi(da_chay):
    _, ra, _ = da_chay
    phieu = ra / "phieu"
    dong = doc_csv(phieu / "mau_gop_an.csv")
    assert dong and list(dong[0]) == list(COT_PHIEU)
    assert all(d["nguoi_gan"] == "an" for d in dong)
    noi_dung = (phieu / "mau_gop_an.csv").read_text(encoding="utf-8")
    assert "NguyenVanA" not in noi_dung and "@[người dùng]" in noi_dung    # tên người được nhắc đã che
    assert not {"tang", "trong_so", "N_h", "nguon_llm"} & set(dong[0]) and "bao_hanh" not in noi_dung
    assert [int(d["stt"]) for d in dong] == sorted(int(d["stt"]) for d in dong)
    mau = sorted(doc_jsonl(ra / "mau_gop.jsonl"), key=lambda r: r["stt"])
    tang = [r["tang"] for r in mau]
    assert tang != sorted(tang)                                                # số thứ tự đã trộn, không theo tầng
    assert (phieu / "mau_gop_an.xlsx").exists() and (phieu / "hieu_chinh_50.xlsx").exists()
    assert (phieu / "danh_sach_nhan.csv").exists() and (phieu / "danh_muc_may.csv").exists()


def test_chay_lai_ra_cung_mau(da_chay):
    p, ra, _ = da_chay
    lan_1 = (ra / "mau_gop.jsonl").read_bytes(), (ra / "mau_gop.manifest.json").read_bytes()
    chay(p, ra)
    assert ((ra / "mau_gop.jsonl").read_bytes(), (ra / "mau_gop.manifest.json").read_bytes()) == lan_1


def dien_phieu(p, ham):
    dong = doc_csv(p)
    for d in dong:
        d.update(ham(d))
    _ghi_csv(p, COT_PHIEU, dong)
    p.with_suffix(".xlsx").unlink()                                            # chỉ còn CSV đã điền


NHAN_DIEN = {"tieng_viet": "co", "lien_quan": "D", "noi_ve_thai_do": "pin+", "muc_dich": "dg", "da_dung": "k",
             "may_nhac": "k", "ten_may": ""}


def test_khong_ghi_de_phieu_da_dien(da_chay):
    p, ra, _ = da_chay
    dien_phieu(ra / "phieu" / "mau_gop_an.csv", lambda d: NHAN_DIEN)
    with pytest.raises(HS.LoiMau):
        chay(p, ra)
    chay(p, ra, ghi_de=True)
    assert not any(CS.da_dien(d) for d in doc_csv(ra / "phieu" / "mau_gop_an.csv"))


def test_lenh_gop_doc_phieu_mau_gop(da_chay):
    p, ra, man = da_chay
    for n in NGUOI:
        dien_phieu(ra / "phieu" / f"mau_gop_{n}.csv", lambda d: NHAN_DIEN)
    kq = CS.gop(ra / "phieu", ra, p["danh_muc"])
    assert kq["so_binh_luan_co_nhan"] == man["mau_gop"]["so_cau"]
    assert kq["so_nhan_chuan"] == man["mau_gop"]["so_cau"] and kq["so_ca_lech_chua_phan_xu"] == 0


def test_split_ban_cu_bi_tu_choi(tmp_path):
    p = lam_du_lieu(tmp_path)
    p["split"].write_text(json.dumps({"split_version": "split-1.0", "test_video_ids": []}), encoding="utf-8")
    with pytest.raises(HS.LoiMau):
        chay(p, tmp_path / "labels")
