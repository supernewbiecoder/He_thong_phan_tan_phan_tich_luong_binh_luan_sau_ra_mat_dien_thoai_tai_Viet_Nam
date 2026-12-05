"""Mục đích: Kiểm chuyển nhãn người cấp bình luận thành aspect_mentions (src/labeling/human_mentions.py) bằng phiếu và câu tự soạn: đúng contract v3, máy theo @mã và ten_may, cờ đoán máy của video, so sánh, chọn mệnh đề bằng chứng, bỏ spam và câu không phải tiếng Việt, dừng khi hai người gán lệch; cập nhật lần cuối: 2026-12-05."""

import json
from collections import Counter
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

from src.io_utils import GOC
from src.labeling import human_mentions as HM
from src.labeling.sheet import COT_PHIEU
from src.models.target_model import doc_danh_muc

DANH_MUC = doc_danh_muc(GOC / "config" / "pipeline.yaml")
SCHEMA = Draft7Validator(json.loads((GOC / "contracts" / "aspect-mention.schema.json").read_text(encoding="utf-8")))
H = "b" * 64


def nhan(noi_ve=(), *, tv=True, muc_dich=("danh_gia",), da_dung="khong_ro", may_nhac="khong_nhac", ten_may=()):
    return {"tieng_viet": tv, "lien_quan": "dien_thoai" if noi_ve else "khong_lien_quan", "noi_ve": list(noi_ve),
            "muc_dich": list(muc_dich), "da_dung": da_dung, "may_nhac": may_nhac, "ten_may": list(ten_may)}


def phan(aspect, *thai_do, may=None, so_voi=None, ben_hon=None):
    return {"aspect": aspect, "thai_do": list(thai_do), "may": may, "so_voi": so_voi, "ben_hon": ben_hon}


def rec(cid="c1", clauses=("pin trâu lắm", "camera thì hơi tệ"), model="s23u"):
    return {"comment_id": cid, "parent_id": None, "source": "youtube", "video_id": "v1", "model": model,
            "author_hash": H, "author_is_creator": False, "published_at": "2023-02-10T03:15:00Z",
            "clauses": [{"text": t} for t in clauses]}


def test_dung_contract_va_may_theo_ten_may():
    ra = HM.mention_cua_binh_luan(
        nhan([phan("pin_sac", "tich_cuc"), phan("camera", "tieu_cuc")], may_nhac="goi_ten_may", ten_may=["s23u"],
             da_dung="co"), rec(), DANH_MUC)
    assert [m for m in ra if list(SCHEMA.iter_errors(m))] == []
    assert [(m["aspect"], m["sentiment"], m["clause_idx"]) for m in ra] == [("pin_sac", "tich_cuc", 0),
                                                                         ("camera", "tieu_cuc", 1)]
    m = ra[0]
    assert (m["target_model"], m["target_model_source"], m["label_source"], m["confidence"]) == \
        ("s23u", "nguoi_gan", "human", None)
    assert m["is_owner"] is True and m["model_version"] == HM.PHIEN_BAN and m["days_since_launch"] == 8
    assert m["mention_id"] == "c1#0#pin_sac" and m["clause_text"] == "pin trâu lắm"


def test_khong_goi_ten_may_de_trong_tru_khi_bat_co():
    n = nhan([phan("pin_sac", "tich_cuc")])
    m = HM.mention_cua_binh_luan(n, rec(), DANH_MUC)[0]
    assert (m["target_model"], m["target_model_source"], m["days_since_launch"]) == (None, "khong_ro", None)
    m = HM.mention_cua_binh_luan(n, rec(), DANH_MUC, doan_may_video=True)[0]
    assert (m["target_model"], m["target_model_source"], m["model_version"]) == ("s23u", "video", "human-test-v1-video")
    # video nhiều máy thì không đoán
    m = HM.mention_cua_binh_luan(n, rec(model="s23u|s22u"), DANH_MUC, doan_may_video=True)[0]
    assert m["target_model"] is None


def test_so_sanh_va_dau_hoi():
    n = nhan([phan("camera", "so_sanh", may="s23u", so_voi="ip14prm", ben_hon="s23u"),
              phan("pin_sac", "so_sanh", may="s23u", so_voi="ip14prm", ben_hon="ngang"),
              phan("gia", "tieu_cuc", may="?")], may_nhac="goi_ten_may", ten_may=["s23u", "ip14prm"])
    ra = {m["aspect"]: m for m in HM.mention_cua_binh_luan(n, rec(), DANH_MUC)}
    assert (ra["camera"]["compare_with"], ra["camera"]["compare_winner"]) == ("ip14prm", "target")
    assert ra["pin_sac"]["compare_winner"] == "tie"
    assert ra["gia"]["target_model"] is None and ra["gia"]["compare_with"] is None
    assert all(not list(SCHEMA.iter_errors(m)) for m in ra.values())


def test_vua_khen_vua_che_dung_hai_menh_de_va_het_menh_de_thi_bo():
    dem = Counter()
    ra = HM.mention_cua_binh_luan(nhan([phan("camera", "tich_cuc", "tieu_cuc")]), rec(), DANH_MUC, dem=dem)
    assert sorted(m["clause_idx"] for m in ra) == [0, 1]
    assert ra[0]["clause_idx"] == 1   # mệnh đề có từ khóa camera được chọn trước
    ra = HM.mention_cua_binh_luan(nhan([phan("camera", "tich_cuc", "tieu_cuc")]), rec(clauses=("camera ổn",)),
                                  DANH_MUC, dem=dem)
    assert len(ra) == 1 and dem["bỏ mention: hết mệnh đề cho (bình luận, khía cạnh)"] == 1


def test_bo_spam_va_khong_phai_tieng_viet():
    dem = Counter()
    assert HM.mention_cua_binh_luan(nhan([phan("gia", "tich_cuc")], muc_dich=["quang_cao"]), rec(), DANH_MUC,
                                    dem=dem) == []
    assert HM.mention_cua_binh_luan(nhan([phan("gia", "tich_cuc")], tv=False), rec(), DANH_MUC, dem=dem) == []
    assert dem["bỏ qua: spam (quang_cao)"] == 1 and dem["bỏ qua: không phải tiếng Việt"] == 1


def _phieu(p: Path, dong: list[dict]) -> Path:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "phieu"
    ws.append(list(COT_PHIEU))
    for d in dong:
        ws.append([d.get(c, "") for c in COT_PHIEU])
    wb.save(p)
    return p


def _dong(stt, nguoi, noi_ve="pin+"):
    return {"stt": stt, "comment_id": "c1", "video_id": "v1", "nguoi_gan": nguoi, "tieng_viet": "co",
            "lien_quan": "D", "noi_ve_thai_do": noi_ve, "muc_dich": "dg", "da_dung": "k", "may_nhac": "k"}


def test_chay_ghi_file_va_dung_khi_lech(tmp_path):
    bl = tmp_path / "bl.jsonl"
    bl.write_text(json.dumps({**rec(), "is_spam": False, "is_vietnamese": True}, ensure_ascii=False) + "\n",
                  encoding="utf-8")
    p = _phieu(tmp_path / "phieu.xlsx", [_dong(1, "n01"), _dong(1, "n02")])
    man = HM.chay([p], bl, tmp_path / "ra" / "m.jsonl")
    assert man["ra"]["so_mention"] == 1 and man["so_nguoi_gan_moi_binh_luan"] == {2: 1}
    assert (tmp_path / "ra" / "m.comments.jsonl").exists() and (tmp_path / "ra" / "m.manifest.json").exists()
    lech = _phieu(tmp_path / "lech.xlsx", [_dong(1, "n01"), _dong(1, "n02", "pin-")])
    with pytest.raises(HM.LoiNhanNguoi, match="lệch"):
        HM.chay([lech], bl, tmp_path / "ra2" / "m.jsonl")
    assert not (tmp_path / "ra2").exists()
