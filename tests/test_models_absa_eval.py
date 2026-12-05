"""Mục đích: Kiểm thử đơn vị cho module đánh giá Validation (src/models/absa/evaluate_val.py) và xuất dự đoán tập test (src/models/absa/predict_test.py) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-04."""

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


def test_xuat_du_doan_test_tuong_thich_evaluate(tmp_path: Path):
    import json
    import joblib
    from src.models.absa.predict_test import xuat_du_doan
    from src.models.absa.tfidf import MoHinhAbsaTfidf
    from src.models.evaluate import doc_pred

    # Dữ liệu tự soạn huấn luyện mô hình nhỏ
    train_rows = [
        {"text_clean": "Pin trâu sạc nhanh quá", "text_norm": "pin trâu sạc nhanh quá", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 1, "la_quang_cao": 0, "cap_nhan": [["pin_sac", "tich_cuc"]]},
        {"text_clean": "Pin máy này rất bền", "text_norm": "pin máy này rất bền", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 1, "la_quang_cao": 0, "cap_nhan": [["pin_sac", "tich_cuc"]]},
        {"text_clean": "Camera chụp mờ tối tệ", "text_norm": "camera chụp mờ tối tệ", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 1, "la_quang_cao": 0, "cap_nhan": [["camera", "tieu_cuc"]]},
        {"text_clean": "Camera chụp đêm rất tệ", "text_norm": "camera chụp đêm rất tệ", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 1, "la_quang_cao": 0, "cap_nhan": [["camera", "tieu_cuc"]]},
        {"text_clean": "Chúc anh sức khỏe nha", "text_norm": "chúc anh sức khỏe nha", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 0, "la_quang_cao": 0, "cap_nhan": []},
        {"text_clean": "Ủng hộ kênh mạnh mẽ", "text_norm": "ủng hộ kênh mạnh mẽ", "parent_text": "",
         "la_reply": False, "la_dien_thoai": 0, "la_quang_cao": 0, "cap_nhan": []},
    ]
    y_56 = np.zeros((len(train_rows), len(NHAN_56)), dtype=np.int8)
    for i, r in enumerate(train_rows):
        for a, s in r["cap_nhan"]:
            y_56[i, NHAN_56.index((a, s))] = 1
    y_dt = np.array([r["la_dien_thoai"] for r in train_rows], dtype=np.int8)
    mh = MoHinhAbsaTfidf(
        C=1.0,
        min_df_word=1,
        min_df_char=1,
        min_df_parent=1,
        max_features_word=500,
        max_features_char=500,
        n_jobs=1,
    ).fit(train_rows, y_56, y_dt)
    model_path = tmp_path / "model.joblib"
    joblib.dump(mh, model_path)

    mau_path = tmp_path / "mau_gop.jsonl"
    mau_path.write_text(
        "\n".join([
            json.dumps({"comment_id": "t1", "video_id": "v_test", "tang": "t06", "N_h": 100}),
            json.dumps({"comment_id": "t2", "video_id": "v_test", "tang": "t22", "N_h": 100}),
        ]) + "\n",
        encoding="utf-8",
    )
    comments_path = tmp_path / "comments.jsonl"
    comments_path.write_text(
        "\n".join([
            json.dumps({
                "comment_id": "t1", "video_id": "v_test", "model": "s24u", "source": "youtube",
                "parent_id": None, "parent_text": "", "author_hash": "abc", "author_is_creator": False,
                "published_at": "2024-02-01T00:00:00Z", "is_spam": False, "is_vietnamese": True,
                "text_clean": "Pin trâu sạc nhanh", "text_norm": "pin trâu sạc nhanh",
                "clauses": [{"text": "Pin trâu sạc nhanh", "text_norm": "pin trâu sạc nhanh"}],
            }),
            json.dumps({
                "comment_id": "t2", "video_id": "v_test", "model": "s24u", "source": "youtube",
                "parent_id": None, "parent_text": "", "author_hash": "def", "author_is_creator": False,
                "published_at": "2024-02-01T00:00:00Z", "is_spam": False, "is_vietnamese": True,
                "text_clean": "Chúc anh sức khỏe", "text_norm": "chúc anh sức khỏe",
                "clauses": [{"text": "Chúc anh sức khỏe", "text_norm": "chúc anh sức khỏe"}],
            }),
        ]) + "\n",
        encoding="utf-8",
    )

    out_tfidf = tmp_path / "pred_tfidf.jsonl"
    out_rule = tmp_path / "pred_rule.jsonl"
    kq = xuat_du_doan(
        mau_path=mau_path,
        comments_path=comments_path,
        model_path=model_path,
        output_path=out_tfidf,
        output_rule_path=out_rule,
    )
    assert kq["so_cau"] == 2

    # Kiểm tra cả hai file đọc được trực tiếp bởi src.models.evaluate.doc_pred và không rò rỉ PII
    pred_tfidf, meta_t = doc_pred(out_tfidf)
    pred_rule, meta_r = doc_pred(out_rule)
    assert set(pred_tfidf) == {"t1", "t2"}
    assert set(pred_rule) == {"t1", "t2"}
    assert meta_t["dinh_dang"] == "noi_ve"
    assert meta_r["dinh_dang"] == "noi_ve"
    assert ("pin_sac", "tich_cuc") in pred_rule["t1"]
    assert "author_hash" not in out_tfidf.read_text(encoding="utf-8")
    assert "author_hash" not in out_rule.read_text(encoding="utf-8")
