"""Mục đích: Kiểm các hàm dùng chung của tầng gán nhãn: làm sạch nhẹ và che tên trên phiếu (light_clean.py), công thức thống kê (stats.py), nhận phiếu đã có người điền (sheet.py); cập nhật lần cuối: 2026-12-03.

Test của code khám phá nhãn (lấy mẫu chia lô, HAC, mã hóa mở, lô K, B7, B8) gỡ cùng code ngày 03/12; bản cũ ở commit e6f8215.
Chỉ dùng câu tự soạn. Chạy từ gốc repo: python -m pytest tests/test_labeling.py -q
"""

import unittest

from src.labeling import stats as T
from src.labeling.light_clean import an_nhac_ten, lam_sach_nhe
from src.labeling.sheet import da_co_nguoi_dien


class LamSachNhe(unittest.TestCase):
    def test_cac_buoc(self):
        self.assertEqual(lam_sach_nhe("Tom &amp; Jerry"), "Tom & Jerry")
        self.assertEqual(lam_sach_nhe("​pin​ trâu"), "pin trâu")      # ký tự vô hình
        self.assertEqual(lam_sach_nhe("dòng 1\r\ndòng 2"), "dòng 1\ndòng 2")
        self.assertEqual(lam_sach_nhe("  pin   trâu \t quá  "), "pin trâu quá")
        self.assertEqual(lam_sach_nhe("a\n\n\n\nb"), "a\n\nb")
        self.assertEqual(lam_sach_nhe("👨‍👩"), "👨‍👩")                # giữ ký tự nối emoji
        self.assertEqual(lam_sach_nhe(None), "")
        self.assertEqual(lam_sach_nhe("​ ​"), "")

    def test_an_nhac_ten(self):
        self.assertEqual(an_nhac_ten("@user-ab12c3 pin trâu"), "@[người dùng] pin trâu")
        self.assertEqual(an_nhac_ten("đúng rồi @Tuan.Anh_99 ạ"), "đúng rồi @[người dùng] ạ")
        self.assertEqual(an_nhac_ten("@nguyễnvăn đẹp"), "@[người dùng] đẹp")       # tên có dấu
        self.assertEqual(an_nhac_ten("@ab-1@cd_2 chuẩn"), "@[người dùng] chuẩn")     # hai tên dính liền
        self.assertEqual(an_nhac_ten("10 @ 20"), "10 @ 20")                         # @ đứng riêng: giữ
        self.assertEqual(an_nhac_ten(None), "")

    def test_an_nhac_ten_kieu_cong(self):                                            # +Tên Họ thời Google+ (đặc tả mục 2)
        self.assertEqual(an_nhac_ten("+Lan Hoang bác nói sai rồi"), "@[người dùng] bác nói sai rồi")
        self.assertEqual(an_nhac_ten("+Đức 5s ra 3 năm rồi"), "@[người dùng] 5s ra 3 năm rồi")    # chữ thường, số: dừng
        self.assertEqual(an_nhac_ten("chuẩn +Trần Văn Bình An ạ"), "chuẩn @[người dùng] ạ")       # tối đa 4 chữ
        self.assertEqual(an_nhac_ten("+Lan Hoang, đúng đấy"), "@[người dùng], đúng đấy")          # dấu phẩy: dừng
        self.assertEqual(an_nhac_ten("+1 cho bạn"), "+1 cho bạn")                                 # không phải tên: giữ
        self.assertEqual(an_nhac_ten("S20+ Ultra"), "S20+ Ultra")                                 # + dính chữ trước: giữ
        self.assertEqual(an_nhac_ten("a + b"), "a + b")
        self.assertEqual(an_nhac_ten("@ab +Lan Hoang ơi"), "@[người dùng] @[người dùng] ơi")


class CongThuc(unittest.TestCase):
    def test_xac_suat_gap(self):
        self.assertAlmostEqual(T.xac_suat_gap(0.01, 500), 0.9934, places=4)
        self.assertAlmostEqual(T.xac_suat_gap(0.005, 300), 0.778, places=3)

    def test_co_mau_can(self):
        self.assertEqual(T.co_mau_can(0.04), 601)   # 1,96² · 0,25 / 0,04² = 600,25

    def test_wilson(self):
        p, lo, hi = T.wilson(120, 1000)
        self.assertAlmostEqual(p, 0.12)
        self.assertAlmostEqual(lo, 0.1013, places=3)
        self.assertAlmostEqual(hi, 0.1416, places=3)
        p, lo, hi = T.wilson(0, 600)
        self.assertEqual((p, lo), (0.0, 0.0))
        self.assertGreater(hi, 0)

    def test_quy_tac_ba(self):
        self.assertAlmostEqual(T.quy_tac_ba(600), 0.005)

    def test_kappa_va_dong_y_duong(self):
        a = [True] * 80 + [True] * 40 + [False] * 30 + [False] * 350
        b = [True] * 80 + [False] * 40 + [True] * 30 + [False] * 350
        self.assertAlmostEqual(T.kappa(a, b), 0.605, places=3)   # p_o = 0,86; p_e = 0,6456
        self.assertAlmostEqual(T.dong_y_duong(a, b), 160 / 230)
        self.assertEqual(T.kappa(["x", "y"], ["x", "y"]), 1.0)
        self.assertIsNone(T.dong_y_duong([False, False], [False, False]))

    def test_bootstrap_theo_cum(self):
        co = [True, False, False, True, False, False, True, False]
        cum = ["v1", "v1", "v2", "v3", "v3", "v4", "v5", "v5"]
        p, lo, hi = T.bootstrap_theo_cum(co, cum, so_lan=500)
        self.assertAlmostEqual(p, 3 / 8)
        self.assertLessEqual(lo, p)
        self.assertGreaterEqual(hi, p)
        self.assertEqual(T.bootstrap_theo_cum(co, cum, so_lan=500), (p, lo, hi))   # cùng seed thì cùng kết quả

    def test_he_so_va_precision(self):
        self.assertAlmostEqual(T.he_so_thiet_ke(0.08, 0.04), 4.0)
        self.assertEqual(T.precision_at_n([True, False, True, True], 2), 0.5)
        with self.assertRaises(ValueError):
            T.precision_at_n([True], 2)


class PhieuDaDien(unittest.TestCase):
    def test_da_co_nguoi_dien(self):
        cot_code = {"stt", "comment_id", "binh_luan"}
        trong = [{"stt": "1", "comment_id": "a", "binh_luan": "pin trâu", "lien_quan": ""}]
        self.assertFalse(da_co_nguoi_dien(trong, cot_code))                           # chỉ cột code có chữ
        self.assertFalse(da_co_nguoi_dien([{**trong[0], "lien_quan": "  "}], cot_code))  # khoảng trắng không tính
        self.assertTrue(da_co_nguoi_dien([{**trong[0], "lien_quan": "D"}], cot_code))
        self.assertTrue(da_co_nguoi_dien([{**trong[0], "ghi_chu_kiem": "sửa"}], cot_code))  # cột thêm sau cũng tính


if __name__ == "__main__":
    unittest.main()
