"""Mục đích: Kiểm luật chọn video test và chia 5 phần theo video (src/models/split.py, docs/4-mo-hinh/dac-ta.md mục 5 "Cách chia video") bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-03."""

import json
from collections import Counter

import pytest

from src.models import split as S

DANH_MUC = [{"ma_may": "cu", "ten": "Samsung Cu", "ngay_ra_mat": "2018-03-01"},
            {"ma_may": "moi", "ten": "Samsung Moi", "ngay_ra_mat": "2024-02-01"}]


def ghi_jsonl(p, dong):
    p.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong), encoding="utf-8")


def lam_du_lieu(thu_muc, video):
    """video: {mã: (máy, số câu có chữ, số câu có nhãn, nguồn gán)}. Video tên bắt đầu bằng 'h' có câu đầu mang nhãn
    bảo hành (nhãn hiếm). Trả (file nhãn, file kho)."""
    kho, nhan = [], []
    for v, (may, n, gan, nguon) in video.items():
        for i in range(n):
            cid = f"{v}_{i}"
            kho.append({"comment_id": cid, "video_id": v, "model": may, "text_clean": "câu tự soạn"})
            if i < gan:
                a = "bao_hanh_sua_chua" if v.startswith("h") and i == 0 else "pin_sac"
                nhan.append({"comment_id": cid, "video_id": v, "nguon": nguon, "lien_quan": "dien_thoai",
                             "noi_ve": [{"aspect": a, "thai_do": ["tieu_cuc"]}], "muc_dich": ["danh_gia"]})
    kho.append({"comment_id": "rong", "video_id": "x", "model": "cu", "text_clean": "  "})   # không có chữ: bỏ
    p_nhan, p_kho = thu_muc / "nhan_sach.jsonl", thu_muc / "comments.jsonl"
    ghi_jsonl(p_nhan, nhan)
    ghi_jsonl(p_kho, kho)
    return p_nhan, p_kho


def video_mau():
    """Máy cũ: 60 video gán đủ. Máy mới: 20 video gán đủ, 60 video chưa gán. Nên trong kho máy mới chiếm 57% câu,
    trong các video làm test được chỉ 25%. Thêm 10 video gán 90% (không làm test được) và 10 video có nhãn hiếm."""
    v = {f"c{i:02d}": ("cu", 50, 50, "A") for i in range(60)}
    v |= {f"m{i:02d}": ("moi", 50, 50, "A") for i in range(20)}
    v |= {f"u{i:02d}": ("moi", 50, 0, "A") for i in range(60)}
    v |= {f"t{i:02d}": ("cu", 50, 45, "A") for i in range(10)}
    v |= {f"h{i:02d}": ("cu", 20, 20, "A") for i in range(10)}
    return v


@pytest.fixture()
def du_lieu(tmp_path):
    p_nhan, p_kho = lam_du_lieu(tmp_path, video_mau())
    return p_nhan, p_kho, tmp_path / "labels" / "split.json"


def chay(du_lieu, **k):
    p_nhan, p_kho, ra = du_lieu
    return S.chay(p_nhan, p_kho, ra, danh_muc=DANH_MUC, **k)


def test_chi_chon_video_gan_du_lam_test(du_lieu):
    kq, _ = chay(du_lieu)
    test = set(kq["test_video_ids"])
    assert test and not any(v.startswith(("t", "u")) for v in test)       # gán 90%, chưa gán: không làm test được
    assert kq["tong_ket"]["video_lam_test_duoc"] == 90


def test_test_va_phan_hoc_tach_roi_moi_video_mot_phan(du_lieu):
    kq, _ = chay(du_lieu)
    test, hoc = set(kq["test_video_ids"]), set(kq["train_video_ids"])
    co_nhan = {v for v, (_, _, gan, _) in video_mau().items() if gan}
    assert not test & hoc and test | hoc == co_nhan                        # video chưa gán không vào đâu cả
    phan = [v for ds in kq["phan_hoc"].values() for v in ds]
    assert len(phan) == len(set(phan)) == len(hoc) and len(kq["phan_hoc"]) == S.SO_PHAN


def test_chay_lai_ra_file_giong_het(du_lieu):
    chay(du_lieu)
    lan_1 = du_lieu[2].read_bytes()
    _, trang_thai = chay(du_lieu)
    assert trang_thai == "khong_doi" and du_lieu[2].read_bytes() == lan_1


def test_can_theo_doi_may_cua_kho(du_lieu):
    kq, _ = chay(du_lieu)
    d = kq["tong_ket"]["doi_may"]
    kho, du, test = (d[k]["2023 trở đi"] for k in ("kho", "video_lam_test_duoc", "video_test"))
    assert kho == pytest.approx(4000 / 7700, abs=1e-3) and du < 0.3      # kho 52%, video làm test được 24%
    assert abs(test - kho) < 0.06 and test > du + 0.15                    # bốc thẳng thì chỉ khoảng 24%
    assert sum(o["video_chon"] for o in kq["o_chon"]) == len(kq["test_video_ids"])


def test_nguon_lon_bi_thieu_duoc_nang_toi_muc_toi_thieu():
    o = {("e1", "A"): 9000, ("e1", "B"): 500, ("e2", "A"): 500}           # B chỉ chiếm 5%
    p = S.ti_le_chon(o, {"e1": 0.9, "e2": 0.1}, ty_le=0.2, nguon_lon=100, nguon_toi_thieu=0.08)
    chon = {c: p[c] * n for c, n in o.items()}
    tong = sum(chon.values())
    assert tong == pytest.approx(0.2 * 10000, rel=0.01)
    assert chon[("e1", "B")] / tong == pytest.approx(0.08, abs=0.005)
    assert (chon[("e2", "A")]) / tong == pytest.approx(0.1, abs=0.005)
    assert all(0 <= x <= 1 for x in p.values())


def test_lay_cach_quang_dung_so_video_va_co_ca_video_lon_nho():
    so_cau = {f"v{i:03d}": 1000 - i for i in range(100)}
    chon = S.chon_trong_o(list(so_cau), so_cau, 0.25, 1, ("e", "A"))
    assert len(chon) == 25                                                 # 100 × 0,25
    thu_hang = sorted(so_cau, key=lambda v: -so_cau[v])
    for dau in range(0, 100, 4):                                           # mỗi khối 4 video liền nhau có đúng 1
        assert len(set(thu_hang[dau:dau + 4]) & set(chon)) == 1


def test_nhan_hiem_rai_deu_cac_phan():
    video = {f"h{i}": {"so_cau": 20, "hiem": Counter({"bao_hanh_sua_chua": 1})} for i in range(10)}
    video |= {f"n{i}": {"so_cau": 50, "hiem": Counter()} for i in range(20)}
    phan = S.chia_phan(video, 5, seed=1)
    assert Counter(phan[f"h{i}"] for i in range(10)) == Counter({k: 2 for k in range(1, 6)})
    so_cau = Counter()
    for v, k in phan.items():
        so_cau[k] += video[v]["so_cau"]
    assert max(so_cau.values()) - min(so_cau.values()) <= 50               # chênh nhau không quá một video


def test_them_video_moi_giu_video_test_va_phan_cu(du_lieu, tmp_path):
    kq_1, _ = chay(du_lieu)
    v = video_mau() | {f"x{i:02d}": ("moi", 30, 30, "B") for i in range(5)}
    p_nhan, p_kho = lam_du_lieu(tmp_path, v)
    kq_2, trang_thai = S.chay(p_nhan, p_kho, du_lieu[2], danh_muc=DANH_MUC)
    assert trang_thai == "cap_nhat" and kq_2["test_video_ids"] == kq_1["test_video_ids"]
    cu = {v: k for k, ds in kq_1["phan_hoc"].items() for v in ds}
    moi = {v: k for k, ds in kq_2["phan_hoc"].items() for v in ds}
    assert all(moi[v] == k for v, k in cu.items())
    assert {f"x{i:02d}" for i in range(5)} <= set(moi)


def test_khong_tu_thay_ban_cu_va_cat_ban_cu(du_lieu):
    ra = du_lieu[2]
    ra.parent.mkdir(parents=True)
    ra.write_text(json.dumps({"split_version": "split-1.0", "test_video_ids": ["c00"]}), encoding="utf-8")
    with pytest.raises(S.LoiChia):
        chay(du_lieu)
    kq, trang_thai = chay(du_lieu, ghi_de=True)
    assert trang_thai == "ghi_de" and kq["split_version"] == S.SPLIT_VERSION
    assert json.loads((ra.parent / "ban_cu" / "split_split-1.0.json").read_text(encoding="utf-8"))["test_video_ids"] == ["c00"]
    assert not ra.with_name(ra.name + ".tmp").exists()


def test_chon_lai_can_ghi_de(du_lieu):
    chay(du_lieu)
    with pytest.raises(S.LoiChia):
        chay(du_lieu, chon_lai=True)
    _, trang_thai = chay(du_lieu, chon_lai=True, ghi_de=True)
    assert trang_thai == "ghi_de" and (du_lieu[2].parent / "ban_cu" / "split_split-2.0.json").exists()


def test_co_truong_ma_code_spam_doc(du_lieu):
    kq, _ = chay(du_lieu)
    d = json.loads(du_lieu[2].read_text(encoding="utf-8"))
    assert d["test_video_ids"] == kq["test_video_ids"] and d["split_version"] == S.SPLIT_VERSION
    assert "câu tự soạn" not in du_lieu[2].read_text(encoding="utf-8")    # không có chữ bình luận
