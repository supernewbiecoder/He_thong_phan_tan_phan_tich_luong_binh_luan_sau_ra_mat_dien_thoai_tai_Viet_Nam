"""Mục đích: Kiểm thử đơn vị cho module đánh giá Validation (src/models/absa/evaluate_val.py) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-02."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from src.models.absa.dataset import NHAN_56
from src.models.absa.evaluate_val import (
    bootstrap_ci_theo_video,
    danh_gia_calibration,
    danh_gia_tap,
    xuat_val_errors,
)


def test_danh_gia_tap_va_xuat_loi(tmp_path: Path):
    n = 12
    y_true = np.zeros((n, 56), dtype=np.int8)
    y_pred = np.zeros((n, 56), dtype=np.int8)
    probs = np.full((n, 56), 0.02, dtype=np.float64)

    idx_pin_pos = NHAN_56.index(("pin_sac", "tich_cuc"))
    idx_pin_neg = NHAN_56.index(("pin_sac", "tieu_cuc"))
    idx_cam_neg = NHAN_56.index(("camera", "tieu_cuc"))

    # 6 ca đúng hoàn toàn, 3 ca đúng khía cạnh sai thái độ, 3 ca bình luận không nói điện thoại
    for i in range(6):
        y_true[i, idx_pin_pos] = 1
        y_pred[i, idx_pin_pos] = 1
        probs[i, idx_pin_pos] = 0.85
    for i in range(6, 9):
        y_true[i, idx_pin_neg] = 1
        y_pred[i, idx_pin_pos] = 1
        probs[i, idx_pin_pos] = 0.72
        probs[i, idx_pin_neg] = 0.25
    # Ca 9: nhãn thật không phải điện thoại, mô hình đoán nhầm camera-
    y_pred[9, idx_cam_neg] = 1
    probs[9, idx_cam_neg] = 0.68

    vids = np.array([f"v{i // 2}" for i in range(n)])
    kq = danh_gia_tap(y_true, probs, y_pred, vids, n_boot=50, seed=42)
    assert kq["so_dong"] == n
    assert kq["so_video"] == 6
    assert 0.0 <= kq["khia_canh_14_nhan"]["micro_f1"] <= 1.0
    assert kq["thai_do_4_lop"]["tren_cap_khop_khia_canh"]["so_cap_don_thai_do_lap_ma_tran"] == 9
    assert len(kq["thai_do_4_lop"]["tren_cap_khop_khia_canh"]["ma_tran_nham_lan_4x4"]) == 4

    ci = bootstrap_ci_theo_video(y_true, y_pred, vids, n_boot=50, seed=42)
    assert ci["micro_f1_56"][0] <= ci["micro_f1_56"][1]

    cal = danh_gia_calibration(y_true, probs, y_pred)
    assert 0.0 <= cal["brier_56"] <= 1.0
    assert 0.0 <= cal["ece_10bin"] <= 1.0

    recs = [
        {"comment_id": f"c{i}", "video_id": f"v{i // 2}", "la_reply": False,
         "lien_quan": "dien_thoai" if i < 9 else "ngu_canh",
         "text_clean": f"Bình luận không tốt số {i}", "parent_text": ""}
        for i in range(n)
    ]
    out_csv = tmp_path / "val_errors.csv"
    tong_loi = xuat_val_errors(recs, y_true, probs, y_pred, out_csv, gioi_han=10)
    assert tong_loi == 4  # các dòng 6, 7, 8, 9
    with open(out_csv, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4
    assert all("do_lech_confidence" in r and "loai_loi_goi_y" in r for r in rows)
