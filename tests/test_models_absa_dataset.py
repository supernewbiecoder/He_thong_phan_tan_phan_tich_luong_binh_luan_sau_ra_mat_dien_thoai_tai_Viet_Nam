"""Mục đích: Kiểm thử đơn vị cho Bước ghép phần học 5 phần dùng chung theo split-2.0 (src/models/absa/dataset.py) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-03."""

from __future__ import annotations

import json
from pathlib import Path

from src.io_utils import sha256
from src.models.absa.dataset import NHAN_56, chay, loc_trung_vong, vector_56
from src.models.split import SPLIT_VERSION


def _viet_jsonl(p: Path, ds: list[dict]) -> None:
    p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in ds) + "\n", encoding="utf-8")


def test_vector_56():
    v = vector_56([["camera", "tich_cuc"], ["camera", "tieu_cuc"], ["pin_sac", "tich_cuc"]])
    assert len(v) == 56
    assert sum(v) == 3
    assert v[NHAN_56.index(("camera", "tich_cuc"))] == 1
    assert v[NHAN_56.index(("camera", "tieu_cuc"))] == 1
    assert v[NHAN_56.index(("pin_sac", "tich_cuc"))] == 1


def test_ghep_5_phan_split_2_va_khu_trung_vong(tmp_path: Path):
    # Tạo 2 video test và 10 video học chia đúng 5 phần (mỗi phần 2 video)
    nhan_sach = []
    comments = []

    def them(cid: str, vid: str, may: str, text_clean: str, text_norm: str,
             lq: str = "dien_thoai", noi_ve: list | None = None, muc_dich: list | None = None, parent: str = ""):
        nhan_sach.append({
            "comment_id": cid, "video_id": vid, "may_video": may, "la_reply": bool(parent),
            "binh_luan": text_clean, "binh_luan_cha": parent, "tieng_viet": True,
            "lien_quan": lq, "noi_ve": noi_ve if noi_ve is not None else (
                [{"aspect": "pin_sac", "thai_do": ["tich_cuc"]}] if lq == "dien_thoai" else []
            ),
            "muc_dich": muc_dich or ["danh_gia"],
            "may_hong": False, "nghi_van": [], "chua_chac": [], "nguon": "gemini-test", "annotator": "gemini-test",
        })
        comments.append({
            "comment_id": cid, "video_id": vid, "model": may,
            "text_clean": text_clean, "text_norm": text_norm, "parent_text": parent,
            "is_spam": False, "is_vietnamese": True,
            "author_name": "TEN_BI_MAT_KHONG_DUOC_LUU",
            "author_hash": "0" * 64,
        })

    # Video test phải bị loại sạch
    them("ct1", "v_test_1", "ip15prm", "Pin trâu quá trời", "pin trâu quá trời")
    them("ct2", "v_test_2", "s24u", "Camera nét lắm", "camera nét lắm")

    phan_hoc = {str(k): [] for k in range(1, 6)}
    for i in range(1, 11):
        vid = f"v{i}"
        k = ((i - 1) % 5) + 1
        phan_hoc[str(k)].append(vid)
        them(f"c{i}_1", vid, "ip15prm", f"Bình luận riêng số {i} khen pin tốt", f"bình luận riêng số {i} khen pin tốt")
        # Chèn câu minigame lặp y hệt ở mọi phần để kiểm tra loc_trung_vong
        them(f"c{i}_2", vid, "ip15prm", "Em xin số may mắn 123 ạ", "em xin số may mắn 123 ạ",
             lq="ngu_canh", noi_ve=[], muc_dich=["minigame"])
        them(f"c{i}_3", vid, "ip15prm", f"Quảng cáo shop {i}", f"quảng cáo shop {i}",
             lq="khong_lien_quan", noi_ve=[], muc_dich=["quang_cao"])

    p_nhan = tmp_path / "nhan_sach.jsonl"
    p_comments = tmp_path / "comments.jsonl"
    p_split = tmp_path / "split.json"
    _viet_jsonl(p_nhan, nhan_sach)
    _viet_jsonl(p_comments, comments)
    p_split.write_text(json.dumps({
        "split_version": SPLIT_VERSION,
        "seed": 20261203,
        "nguon": {"nhan": {"sha256": sha256(p_nhan)}},
        "test_video_ids": ["v_test_1", "v_test_2"],
        "train_video_ids": [f"v{i}" for i in range(1, 11)],
        "phan_hoc": phan_hoc,
    }), encoding="utf-8")

    ra = tmp_path / "out"
    m = chay(p_nhan, p_split, p_comments, ra)

    assert m["tong_ket"]["so_dong"] == 30
    assert m["tong_ket"]["so_video"] == 10
    assert m["tong_ket"]["so_minigame"] == 10
    assert m["tong_ket"]["so_quang_cao"] == 10
    for k in range(1, 6):
        assert m["theo_phan"][str(k)]["so_dong"] == 6
        # Câu minigame lặp phải bị loại khỏi phía valid ở mọi vòng
        assert m["theo_phan"][str(k)]["khu_trung_oof"]["bo_trung_text_clean"] == 2

    rows = [json.loads(x) for x in (ra / "phan_hoc.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(r["video_id"] not in {"v_test_1", "v_test_2"} for r in rows)
    assert all("author_name" not in r and "author_hash" not in r for r in rows)

    tr1 = [r for r in rows if r["phan"] != 1]
    va1 = [r for r in rows if r["phan"] == 1]
    mask, tk = loc_trung_vong(tr1, va1)
    assert tk["bo_trung_text_clean"] == 2
    assert sum(mask) == 4
