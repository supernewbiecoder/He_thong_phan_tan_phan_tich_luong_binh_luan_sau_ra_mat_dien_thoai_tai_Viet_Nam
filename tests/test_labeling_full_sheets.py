"""Mục đích: Kiểm việc xuất phiếu toàn bộ dữ liệu cho nhiều người (src/labeling/full_sheets.py, docs/3-gan-nhan/dac-ta.md mục 10.1) bằng câu tự soạn; cập nhật lần cuối: 2026-12-01."""

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from src.labeling import full_sheets as F
from src.labeling.check_sheet import doc_tep
from src.labeling.sheet import COT_PHIEU


def ghi_tang_2(p: Path, video: dict[str, int]) -> None:
    """File tầng 2 giả: video_id → số bình luận; thêm một bình luận rỗng và một reply có nhắc tên."""
    with open(p, "w", encoding="utf-8") as f:
        for v, n in video.items():
            for i in range(n):
                f.write(json.dumps({"comment_id": f"{v}_{i}", "video_id": v, "model": "s24u", "parent_id": None,
                                    "parent_text": None, "text_clean": f"pin máy {v} trâu {i}",
                                    "author_name": "Tên Thật", "author_hash": "abc"}, ensure_ascii=False) + "\n")
        f.write(json.dumps({"comment_id": "rong", "video_id": "v1", "model": "s24u", "text_clean": ""}) + "\n")
        f.write(json.dumps({"comment_id": "rep", "video_id": "v1", "model": "s24u", "parent_id": "v1_0",
                            "parent_text": "@Minh pin trâu", "text_clean": "@Lan đúng rồi"}, ensure_ascii=False) + "\n")


class PhieuToanBo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.vao = self.dir / "comments.jsonl"
        self.video = {"v1": 30, "v2": 20, "v3": 20, "v4": 10, "v5": 10, "v6": 5}
        ghi_tang_2(self.vao, self.video)
        self.ra = self.dir / "phieu_toan_bo"
        self.nguoi = ("n01", "n02", "n03")

    def tearDown(self):
        self.tmp.cleanup()

    def test_moi_video_trong_mot_phieu_va_khong_mat_binh_luan(self):
        kq = F.chay(self.vao, self.ra, self.nguoi)
        tat_ca = [v for n in self.nguoi for v in kq["nguoi"][n]["video_ids"]]
        self.assertEqual(sorted(tat_ca), sorted(self.video))                 # mỗi video đúng một lần
        tong = sum(kq["nguoi"][n]["so_binh_luan"] for n in self.nguoi)
        self.assertEqual(tong, sum(self.video.values()) + 1)                 # + reply, bỏ bình luận rỗng
        ids = [d["comment_id"] for n in self.nguoi for d in doc_tep(self.ra / f"toan_bo_{n}.xlsx")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("rong", ids)

    def test_chia_deu(self):
        kq = F.chay(self.vao, self.ra, self.nguoi)
        so = sorted(kq["nguoi"][n]["so_binh_luan"] for n in self.nguoi)
        self.assertLessEqual(so[-1] - so[0], 10)

    def test_phieu_dung_cot_khong_co_nguoi_viet_va_da_che_ten(self):
        F.chay(self.vao, self.ra, self.nguoi)
        wb = load_workbook(self.ra / "toan_bo_n01.xlsx", read_only=True)
        self.assertEqual(wb.sheetnames, ["phieu", "danh_sach_nhan", "danh_muc_may"])
        wb.close()
        hang = [d for n in self.nguoi for d in doc_tep(self.ra / f"toan_bo_{n}.xlsx")]
        self.assertEqual(list(hang[0].keys()), list(COT_PHIEU))
        noi_dung = json.dumps(hang, ensure_ascii=False)
        self.assertNotIn("Tên Thật", noi_dung)
        self.assertNotIn("Lan", noi_dung)
        self.assertNotIn("Minh", noi_dung)
        rep = next(d for d in hang if d["comment_id"] == "rep")
        self.assertEqual(rep["la_reply"], "co")
        self.assertTrue(all(d["nguoi_gan"] in self.nguoi for d in hang))
        self.assertTrue(all(d["lien_quan"] == "" for d in hang))             # cột người gán để trống

    def test_chay_lai_cung_cach_chia(self):
        kq_1 = F.chay(self.vao, self.ra, self.nguoi)
        kq_2 = F.chay(self.vao, self.ra, self.nguoi)
        self.assertEqual(kq_1, kq_2)

    def test_khong_ghi_de_phieu_da_dien(self):
        F.chay(self.vao, self.ra, self.nguoi)
        p = self.ra / "toan_bo_n01.xlsx"
        wb = load_workbook(p)
        ws = wb["phieu"]
        ws.cell(row=2, column=list(COT_PHIEU).index("lien_quan") + 1, value="D")
        wb.save(p)
        with self.assertRaises(F.LoiPhieu):
            F.chay(self.vao, self.ra, self.nguoi)
        F.chay(self.vao, self.ra, self.nguoi, ghi_de=True)

    def test_chia_video_lon_truoc(self):
        giao = F.chia_video({"a": 100, "b": 60, "c": 50}, ("n01", "n02"))
        self.assertEqual(giao, {"n01": ["a"], "n02": ["b", "c"]})


if __name__ == "__main__":
    unittest.main()
