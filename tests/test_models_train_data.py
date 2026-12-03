"""Mục đích: Kiểm ghép train và validation từ nhãn LLM sạch và split.json, và gói zip cho nhóm mô hình (src/models/train_data.py, docs/4-mo-hinh/dac-ta.md mục 5) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-03."""

import csv
import io
import json
import zipfile
from collections import Counter

import pytest

from src.io_utils import nen, sha256
from src.models import train_data as TD
from src.models.split import SPLIT_VERSION

PHAN = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 1}   # t1, t2 là video test


def ghi_csv(p, cot, dong):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(dong)


def lam_du_lieu(thu_muc, them_jsonl=()):
    """Mỗi video 3 câu tự soạn. File gộp gốc có thêm một dòng hỏng của h1 và một dòng của video x (không có phần)."""
    cau = [(f"{v}_{i}", v) for v in ["t1", "t2", *PHAN] for i in range(3)] + list(them_jsonl)
    p = {"nhan": thu_muc / "nhan_sach.jsonl", "nhan_csv": thu_muc / "nhan_sach.csv", "gop": thu_muc / "gop.csv",
         "split": thu_muc / "split.json"}
    p["nhan"].write_text("".join(json.dumps({"comment_id": c, "video_id": v, "binh_luan": f"câu tự soạn {c}",
                                             "lien_quan": "dien_thoai"}, ensure_ascii=False) + "\n" for c, v in cau),
                         encoding="utf-8")
    ghi_csv(p["nhan_csv"], ["comment_id", "video_id", "binh_luan", "md__danh_gia"],
            [{"comment_id": c, "video_id": v, "binh_luan": f"câu tự soạn {c}", "md__danh_gia": 1} for c, v in cau])
    ghi_csv(p["gop"], ["stt", "comment_id", "video_id", "binh_luan", "lien_quan"],
            [{"stt": i, "comment_id": c, "video_id": v, "binh_luan": f"câu {c}", "lien_quan": "D"}
             for i, (c, v) in enumerate(cau + [("h1_hong", "h1"), ("x_0", "x")], start=1)])
    split = {"split_version": SPLIT_VERSION, "seed": 1, "nguon": {"nhan": {"sha256": sha256(p["nhan"])}},
             "test_video_ids": ["t1", "t2"],
             "phan_hoc": {str(k): sorted(v for v, f in PHAN.items() if f == k) for k in range(1, 6)}}
    p["split"].write_text(json.dumps(split), encoding="utf-8")
    return p


def doc_zip(p):
    with zipfile.ZipFile(p) as z:
        tep = {ten: z.read(ten) for ten in z.namelist()}
    bang = {ten: list(csv.DictReader(io.StringIO(tep[ten].decode("utf-8-sig")))) for ten in (TD.TEN_SACH, TD.TEN_GOC)}
    return tep, bang


def test_bo_video_test_va_gan_phan(tmp_path):
    p = lam_du_lieu(tmp_path)
    hoc = TD.doc_phan_hoc(p["nhan"], p["split"])
    assert len(hoc) == 18 and not any(x["video_id"].startswith("t") for x in hoc)
    assert all(x["phan"] == PHAN[x["video_id"]] for x in hoc)
    assert Counter(x["phan"] for x in hoc) == {1: 6, 2: 3, 3: 3, 4: 3, 5: 3}


def test_moi_vong_valid_la_mot_phan(tmp_path):
    p = lam_du_lieu(tmp_path)
    hoc = TD.doc_phan_hoc(p["nhan"], p["split"])
    for k in range(1, 6):
        train, valid = TD.chia_vong(hoc, k)
        assert valid and all(x["phan"] == k for x in valid) and all(x["phan"] != k for x in train)
        assert len(train) + len(valid) == len(hoc)
        assert not {x["video_id"] for x in train} & {x["video_id"] for x in valid}
    with pytest.raises(ValueError):
        TD.chia_vong(hoc, 0)


def test_file_nhan_khac_ban_da_chia_thi_bao_loi(tmp_path):
    p = lam_du_lieu(tmp_path)
    with open(p["nhan"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"comment_id": "h2_9", "video_id": "h2", "binh_luan": "câu thêm"}) + "\n")
    with pytest.raises(TD.LoiDuLieu):
        TD.doc_phan_hoc(p["nhan"], p["split"])
    assert len(TD.doc_phan_hoc(p["nhan"], p["split"], cho_lech=True)) == 19


def test_video_chua_xep_phan_thi_bao_loi(tmp_path):
    p = lam_du_lieu(tmp_path, them_jsonl=[("moi_0", "moi")])     # SHA khớp nhưng video "moi" chưa có phần
    with pytest.raises(TD.LoiDuLieu, match="chưa được xếp phần"):
        TD.doc_phan_hoc(p["nhan"], p["split"])


def test_split_ban_cu_bi_tu_choi(tmp_path):
    p = lam_du_lieu(tmp_path)
    p["split"].write_text(json.dumps({"split_version": "split-1.0", "test_video_ids": ["t1"]}), encoding="utf-8")
    with pytest.raises(TD.LoiDuLieu):
        TD.doc_phan_hoc(p["nhan"], p["split"])


def test_goi_zip_khong_co_cau_test_va_co_cot_phan(tmp_path):
    p = lam_du_lieu(tmp_path)
    man = TD.xuat_goi(tmp_path / "ra", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
    tep, bang = doc_zip(tmp_path / "ra" / TD.TEN_ZIP)
    assert set(tep) == {TD.TEN_SACH, TD.TEN_GOC, "manifest.json", "README.md"}
    sach, goc = bang[TD.TEN_SACH], bang[TD.TEN_GOC]
    cot = list(sach[0])
    assert cot[cot.index("video_id") + 1] == "phan"
    assert len(sach) == 18 and Counter(d["phan"] for d in sach) == {"1": 6, "2": 3, "3": 3, "4": 3, "5": 3}
    assert not any(d["video_id"].startswith("t") for d in sach + goc)              # không còn câu của video test
    assert len(goc) == 20 and {d["comment_id"]: d["phan"] for d in goc}["x_0"] == ""  # video x không có phần
    assert {d["comment_id"]: d["phan"] for d in goc}["h1_hong"] == "1"
    assert man["ra"][TD.TEN_SACH]["bo_dong_video_test"] == 6 and man["ra"][TD.TEN_GOC]["khong_co_phan"] == 1
    assert json.loads(tep["manifest.json"]) == man
    readme = tep["README.md"].decode("utf-8")
    assert "phần 1: 6" in readme and "bỏ dòng hỏng, sửa chỗ chắc chắn" in readme


def test_xuat_lai_ra_zip_giong_het(tmp_path):
    p = lam_du_lieu(tmp_path)
    TD.xuat_goi(tmp_path / "ra", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
    lan_1 = (tmp_path / "ra" / TD.TEN_ZIP).read_bytes()
    TD.xuat_goi(tmp_path / "ra", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
    assert (tmp_path / "ra" / TD.TEN_ZIP).read_bytes() == lan_1
    assert not (tmp_path / "ra" / (TD.TEN_ZIP + ".tam")).exists()


def test_file_gop_chi_co_ban_zip_van_xuat_duoc(tmp_path):
    p = lam_du_lieu(tmp_path)
    TD.xuat_goi(tmp_path / "ra_csv", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
    nen(p["gop"])                                    # như trong git: chỉ có gop.zip
    p["gop"].unlink()
    TD.xuat_goi(tmp_path / "ra_zip", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
    assert (tmp_path / "ra_zip" / TD.TEN_ZIP).read_bytes() == (tmp_path / "ra_csv" / TD.TEN_ZIP).read_bytes()
    with open(p["gop"], "a", encoding="utf-8") as f:   # CSV đã giải nén bị sửa mà chưa nén lại: báo lỗi
        f.write("99,x_9,x,câu thêm,D\n")
    with pytest.raises(TD.LoiDuLieu, match="khác nội dung"):
        TD.xuat_goi(tmp_path / "ra_zip", p["nhan"], p["nhan_csv"], p["gop"], p["split"])


def test_csv_va_jsonl_khong_cung_lan_lam_sach_thi_bao_loi(tmp_path):
    p = lam_du_lieu(tmp_path)
    with open(p["nhan_csv"], encoding="utf-8-sig", newline="") as f:
        dong = list(csv.DictReader(f))
    ghi_csv(p["nhan_csv"], list(dong[0]), [d for d in dong if d["comment_id"] != "h3_0"])
    with pytest.raises(TD.LoiDuLieu, match="không cùng một lần làm sạch"):
        TD.xuat_goi(tmp_path / "ra", p["nhan"], p["nhan_csv"], p["gop"], p["split"])
