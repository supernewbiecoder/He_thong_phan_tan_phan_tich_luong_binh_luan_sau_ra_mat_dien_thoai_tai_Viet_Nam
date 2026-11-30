"""Mục đích: Kiểm luật chia video train/test (src/models/split.py, docs/4-mo-hinh/dac-ta.md mục 5) bằng dữ liệu tự sinh; cập nhật lần cuối: 2026-12-01."""

import json
import tempfile
import unittest
from pathlib import Path

from src.models import split as S


def ghi_binh_luan(p: Path, video: dict[str, tuple[str, int]]) -> None:
    """video: {video_id: (máy, số bình luận)} → file JSONL giả, mỗi dòng một bình luận."""
    with open(p, "w", encoding="utf-8") as f:
        for v, (may, n) in video.items():
            for i in range(n):
                f.write(json.dumps({"comment_id": f"{v}_{i}", "video_id": v, "model": may, "text": "câu tự soạn"},
                                   ensure_ascii=False) + "\n")


class ChiaVideo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.vao = self.dir / "comments.jsonl"
        self.ra = self.dir / "labels" / "split.json"
        # máy "aaa": 50 video, số bình luận giảm dần 100, 99, …; máy "bbb": 3 video; video so sánh "aaa|bbb": 10 video
        self.video = {f"a{i:02d}": ("aaa", 100 - i) for i in range(50)}
        self.video |= {f"b{i}": ("bbb", 5) for i in range(3)}
        self.video |= {f"ab{i}": ("aaa|bbb", 2) for i in range(10)}
        ghi_binh_luan(self.vao, self.video)

    def tearDown(self):
        self.tmp.cleanup()

    def test_moi_video_nam_o_dung_mot_phia(self):
        kq, _ = S.chay(self.vao, self.ra)
        train, test = set(kq["train_video_ids"]), set(kq["test_video_ids"])
        self.assertFalse(train & test)
        self.assertEqual(train | test, set(self.video))

    def test_chay_lai_ra_file_giong_het(self):
        S.chay(self.vao, self.ra)
        lan_1 = self.ra.read_bytes()
        _, trang_thai = S.chay(self.vao, self.ra)
        self.assertEqual(trang_thai, "khong_doi")
        self.assertEqual(self.ra.read_bytes(), lan_1)

    def test_moi_nhom_may_dung_ty_le(self):
        kq, _ = S.chay(self.vao, self.ra)
        theo_may = kq["tong_ket"]["theo_may"]
        self.assertEqual(theo_may["aaa"]["video_test"], 10)        # 50 video × 20%
        self.assertEqual(theo_may["aaa|bbb"]["video_test"], 2)     # video nhiều máy là nhóm riêng
        self.assertIn(theo_may["bbb"]["video_test"], (0, 1))       # nhóm dưới 5 video có thể không có video test

    def test_video_lon_khong_don_ve_mot_phia(self):
        kq, _ = S.chay(self.vao, self.ra)
        test = set(kq["test_video_ids"])
        # danh sách đã xếp từ nhiều tới ít bình luận: mỗi khối 5 video liên tiếp có đúng 1 video test
        for dau in range(0, 50, 5):
            khoi = {f"a{i:02d}" for i in range(dau, dau + 5)}
            self.assertEqual(len(khoi & test), 1)

    def test_tong_ket_khop_so_binh_luan(self):
        kq, _ = S.chay(self.vao, self.ra)
        t = kq["tong_ket"]
        self.assertEqual(t["bl_train"] + t["bl_test"], sum(n for _, n in self.video.values()))
        self.assertEqual(kq["nguon"]["so_dong"], sum(n for _, n in self.video.values()))
        self.assertEqual(len(kq["nguon"]["sha256"]), 64)

    def test_khong_tu_ghi_de_khi_ket_qua_khac(self):
        S.chay(self.vao, self.ra)
        with self.assertRaises(S.LoiChia):
            S.chay(self.vao, self.ra, seed=1)                       # seed khác → cách chia khác
        _, trang_thai = S.chay(self.vao, self.ra, seed=1, ghi_de=True)
        self.assertEqual(trang_thai, "ghi_de")
        self.assertFalse(self.ra.with_name(self.ra.name + ".tmp").exists())

    def test_seed_khac_cho_cach_chia_khac(self):
        kq_1, _ = S.chay(self.vao, self.ra)
        kq_2, _ = S.chay(self.vao, self.dir / "khac.json", seed=7)
        self.assertNotEqual(kq_1["test_video_ids"], kq_2["test_video_ids"])

    def test_ty_le_sai_bi_tu_choi(self):
        with self.assertRaises(S.LoiChia):
            S.chia({"v": 1}, {"v": "aaa"}, ty_le_test=0.9)

    def test_co_truong_ma_code_spam_doc(self):
        kq, _ = S.chay(self.vao, self.ra)
        self.assertIn("test_video_ids", json.loads(self.ra.read_text(encoding="utf-8")))
        self.assertEqual(kq["split_version"], S.SPLIT_VERSION)


if __name__ == "__main__":
    unittest.main()
