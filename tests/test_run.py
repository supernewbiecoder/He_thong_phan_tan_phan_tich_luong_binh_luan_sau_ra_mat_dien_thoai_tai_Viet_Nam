"""Mục đích: Kiểm lệnh chạy cả chuỗi (src/run.py): `--absa-dir` đi xuống bước suy luận, bước phân tích đếm mention của phiên bản ghi trong manifest của file mention, dừng sớm khi thiếu mô hình; bước thu_thap gọi crawler (discover rồi crawl) chỉ khi ghi rõ; bước kham_pha chạy trên đúng file của chuỗi, giữa phân tích và nạp DB, và là bước cuối của lệnh mặc định; cập nhật lần cuối: 2026-12-06.

Không chạy mô hình, crawler, phép đo khai thác thêm hay dữ liệu thật: các bước được thay bằng hàm giả. Chạy: python -m pytest tests/test_run.py
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import run as CHUOI
from src.models.run import MODEL_VERSION


class TestPhienBanMention(unittest.TestCase):
    def test_doc_phien_ban_trong_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            mention = Path(d) / "aspect_mentions.jsonl"
            mention.with_suffix(".manifest.json").write_text(json.dumps({"model_version": "absa-gia-v1.0"}),
                                                             encoding="utf-8")
            self.assertEqual(CHUOI.phien_ban_mention(mention), "absa-gia-v1.0")

    def test_khong_co_manifest_thi_la_luat_moc(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(CHUOI.phien_ban_mention(Path(d) / "aspect_mentions.jsonl"), MODEL_VERSION)


class TestChayBangMoHinh(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        goc = Path(self.tmp.name)
        self.da_xu_ly = goc / "comments.jsonl"
        self.da_xu_ly.write_text("{}\n", encoding="utf-8")
        self.mention = goc / "aspect_mentions.jsonl"
        self.mo_hinh = goc / "mo_hinh"
        self.mo_hinh.mkdir()
        (self.mo_hinh / "metadata.json").write_text(json.dumps({"model_version": "absa-gia-v1.0"}), encoding="utf-8")
        self.va = [mock.patch.object(CHUOI, "DA_XU_LY", self.da_xu_ly), mock.patch.object(CHUOI, "MENTION", self.mention)]
        for v in self.va:
            v.start()

    def tearDown(self):
        for v in self.va:
            v.stop()
        self.tmp.cleanup()

    def _chay(self, tu, den, absa_dir):
        goi = {}

        def suy_luan_gia(vao, ra, absa_dir=None):
            goi["absa_dir"] = absa_dir
            phien_ban = "absa-gia-v1.0" if absa_dir else MODEL_VERSION
            ra.write_text("", encoding="utf-8")
            ra.with_suffix(".manifest.json").write_text(json.dumps({"model_version": phien_ban}), encoding="utf-8")
            return {"model_version": phien_ban, "ra": {"so_mention": 0}, "ra_binh_luan": {"so_binh_luan": 0}}

        def phan_tich_gia(argv):
            goi["phien_ban"] = argv[argv.index("--model-version") + 1]
            return 0

        with mock.patch("src.models.run.chay", side_effect=suy_luan_gia) as sl, \
                mock.patch("src.analysis.build_aggregates.main", side_effect=phan_tich_gia):
            ma = CHUOI.chay(tu, den, absa_dir=absa_dir)
        return ma, goi, sl

    def test_absa_dir_di_xuong_suy_luan_va_phan_tich_dem_dung_phien_ban(self):
        ma, goi, _ = self._chay("suy_luan", "phan_tich", self.mo_hinh)
        self.assertEqual(ma, 0)
        self.assertEqual(goi["absa_dir"], self.mo_hinh)
        self.assertEqual(goi["phien_ban"], "absa-gia-v1.0")

    def test_khong_co_absa_dir_thi_van_la_luat_moc(self):
        ma, goi, _ = self._chay("suy_luan", "phan_tich", None)
        self.assertEqual(ma, 0)
        self.assertIsNone(goi["absa_dir"])
        self.assertEqual(goi["phien_ban"], MODEL_VERSION)

    def test_absa_dir_ma_khong_chay_buoc_suy_luan_thi_dung(self):
        ma, _, sl = self._chay("phan_tich", "phan_tich", self.mo_hinh)
        self.assertEqual(ma, 2)
        sl.assert_not_called()

    def test_thieu_metadata_thi_dung_truoc_moi_buoc(self):
        ma, _, sl = self._chay("suy_luan", "phan_tich", self.mo_hinh / "khong_co")
        self.assertEqual(ma, 2)
        sl.assert_not_called()


class TestThuThap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ingest = Path(self.tmp.name)
        self.va = mock.patch.object(CHUOI, "INGEST", self.ingest)
        self.va.start()

    def tearDown(self):
        self.va.stop()
        self.tmp.cleanup()

    @staticmethod
    def _ket_qua(*ma):
        ds = list(ma)
        return lambda lenh, cwd: subprocess.CompletedProcess(lenh, ds.pop(0))

    def test_mac_dinh_khong_chay_crawler(self):
        with mock.patch.object(CHUOI, "chay", return_value=0) as chay:
            CHUOI.main([])
        chay.assert_called_once_with("tien_xu_ly", "kham_pha", None)

    def test_goi_discover_roi_crawl_trong_src_ingest(self):
        (self.ingest / ".env").write_text("", encoding="utf-8")
        with mock.patch("subprocess.run", side_effect=self._ket_qua(0, 0)) as run:
            self.assertEqual(CHUOI.thu_thap(), 0)
        self.assertEqual([c.args[0] for c in run.call_args_list],
                         [[sys.executable, "-m", "crawler.main", "discover"], [sys.executable, "-m", "crawler.main", "crawl"]])
        self.assertTrue(all(c.kwargs["cwd"] == self.ingest for c in run.call_args_list))

    def test_crawler_loi_thi_dung_ca_chuoi(self):
        (self.ingest / ".env").write_text("", encoding="utf-8")
        with mock.patch("subprocess.run", side_effect=self._ket_qua(3)) as run, \
                mock.patch("src.processing.run.chay") as tang_2:
            self.assertEqual(CHUOI.chay("thu_thap", "tien_xu_ly"), 3)
        self.assertEqual(run.call_count, 1)
        tang_2.assert_not_called()

    def test_thieu_env_thi_dung_truoc_khi_goi_api(self):
        with mock.patch("subprocess.run") as run:
            self.assertEqual(CHUOI.thu_thap(), 2)
        run.assert_not_called()


class TestKhaiThacThem(unittest.TestCase):
    """Bước kham_pha (docs/0-chung/luong-xu-ly.md mục 2): tính lại khai thác thêm trên file mà các bước trước vừa ghi."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        goc = Path(self.tmp.name)
        self.duong = {"DA_XU_LY": goc / "comments.jsonl", "MENTION": goc / "aspect_mentions.jsonl",
                      "DANH_MUC": goc / "pipeline.yaml", "KHAM_PHA": goc / "kham_pha" / "kham_pha.json"}
        for ten in ("DA_XU_LY", "MENTION", "DANH_MUC"):
            self.duong[ten].write_text("{}\n", encoding="utf-8")
        self.va = [mock.patch.object(CHUOI, ten, duong) for ten, duong in self.duong.items()]
        for v in self.va:
            v.start()

    def tearDown(self):
        for v in self.va:
            v.stop()
        self.tmp.cleanup()

    @staticmethod
    def _ket_qua_gia(*_args, **_kwargs):
        return {"explore_version": "explore-gia", "model_version": "absa-gia-v1.0",
                "data": {"comments": 3, "valid_comments": 2, "opinion_units": 1}}

    def test_dung_giua_phan_tich_va_nap_db_va_la_buoc_cuoi_mac_dinh(self):
        self.assertEqual(CHUOI.CAC_BUOC, ("thu_thap", "tien_xu_ly", "suy_luan", "phan_tich", "kham_pha", "nap_db"))
        self.assertEqual(CHUOI.MAC_DINH_DEN, "kham_pha")

    def test_tinh_tren_dung_file_cua_chuoi(self):
        with mock.patch("src.analysis.explore_run.run", side_effect=self._ket_qua_gia) as tinh:
            self.assertEqual(CHUOI.chay("kham_pha", "kham_pha"), 0)
        tinh.assert_called_once_with(self.duong["DA_XU_LY"], self.duong["MENTION"], self.duong["DANH_MUC"],
                                     self.duong["KHAM_PHA"].parent)

    def test_thieu_file_vao_thi_dung_khong_tinh(self):
        self.duong["MENTION"].unlink()
        with mock.patch("src.analysis.explore_run.run") as tinh:
            self.assertEqual(CHUOI.chay("kham_pha", "kham_pha"), 2)
        tinh.assert_not_called()

    def test_chay_sau_phan_tich_truoc_nap_db(self):
        thu_tu = []
        with mock.patch("src.analysis.build_aggregates.main", side_effect=lambda argv: thu_tu.append("phan_tich") or 0), \
                mock.patch("src.analysis.explore_run.run",
                           side_effect=lambda *a, **k: thu_tu.append("kham_pha") or self._ket_qua_gia()), \
                mock.patch.object(CHUOI, "nap_db", side_effect=lambda: thu_tu.append("nap_db") or 0):
            self.assertEqual(CHUOI.chay("phan_tich", "nap_db"), 0)
        self.assertEqual(thu_tu, ["phan_tich", "kham_pha", "nap_db"])

    def test_khai_thac_them_loi_thi_khong_nap_db(self):
        self.duong["DANH_MUC"].unlink()
        with mock.patch.object(CHUOI, "nap_db") as nap:
            self.assertEqual(CHUOI.chay("kham_pha", "nap_db"), 2)
        nap.assert_not_called()


if __name__ == "__main__":
    unittest.main()
