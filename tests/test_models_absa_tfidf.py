"""Mục đích: Kiểm thử đơn vị cho mô hình ABSA TF-IDF + hồi quy logistic theo split-2.0 (src/models/absa/tfidf.py) bằng dữ liệu tự soạn; cập nhật lần cuối: 2026-12-03."""

from __future__ import annotations

import joblib
import numpy as np

from src.labeling import final_labels as FL
from src.models.absa.dataset import NHAN_56, vector_56
from src.models.absa.tfidf import (
    BoPhanLoaiNhiPhanLR,
    MoHinhAbsaTfidf,
    gioi_han_minigame_moi_video,
    tim_nguong_f1_tot_nhat,
)


def _tao_mau_tu_soan():
    """Tạo tập bình luận tự soạn đủ rõ tín hiệu cho pin, camera, giá, bảo hành, quảng cáo và minigame."""
    mau = []
    for i in range(12):
        mau.append({
            "video_id": "v1",
            "text_clean": f"Pin con này trâu thật sạc siêu nhanh dùng cả ngày {i}",
            "text_norm": f"pin con này trâu thật sạc siêu nhanh dùng cả ngày {i}",
            "parent_text": "", "la_reply": False,
            "la_dien_thoai": 1, "la_minigame": 0, "la_quang_cao": 0,
            "cap_nhan": [["pin_sac", "tich_cuc"]],
        })
    for i in range(12):
        mau.append({
            "video_id": "v2",
            "text_clean": f"Camera chụp đêm mờ xấu quá nhưng thiết kế khung viền đẹp {i}",
            "text_norm": f"camera chụp đêm mờ xấu quá nhưng thiết kế khung viền đẹp {i}",
            "parent_text": "", "la_reply": False,
            "la_dien_thoai": 1, "la_minigame": 0, "la_quang_cao": 0,
            "cap_nhan": [["camera", "tieu_cuc"], ["thiet_ke", "tich_cuc"]],
        })
    for i in range(6):
        mau.append({
            "video_id": "v3",
            "text_clean": f"Bảo hành hãng này sửa chữa rất nhanh và nhiệt tình {i}",
            "text_norm": f"bảo hành hãng này sửa chữa rất nhanh và nhiệt tình {i}",
            "parent_text": "", "la_reply": False,
            "la_dien_thoai": 1, "la_minigame": 0, "la_quang_cao": 0,
            "cap_nhan": [["bao_hanh_sua_chua", "tich_cuc"]],
        })
    for i in range(6):
        mau.append({
            "video_id": "v4",
            "text_clean": f"Nhận mở khóa icloud uy tín liên hệ zalo ngay hôm nay {i}",
            "text_norm": f"nhận mở khóa icloud uy tín liên hệ zalo ngay hôm nay {i}",
            "parent_text": "", "la_reply": False,
            "la_dien_thoai": 0, "la_minigame": 0, "la_quang_cao": 1,
            "cap_nhan": [],
        })
    for i in range(12):
        mau.append({
            "video_id": "v5",
            "text_clean": f"Em xin số may mắn 888 chúc kênh nhiều sub {i}",
            "text_norm": f"em xin số may mắn 888 chúc kênh nhiều sub {i}",
            "parent_text": "", "la_reply": False,
            "la_dien_thoai": 0, "la_minigame": 1, "la_quang_cao": 0,
            "cap_nhan": [],
        })
    y_56 = np.asarray([vector_56(r["cap_nhan"]) for r in mau], dtype=np.int8)
    y_d = np.asarray([r["la_dien_thoai"] for r in mau], dtype=np.int8)
    y_qc = np.asarray([r["la_quang_cao"] for r in mau], dtype=np.int8)
    return mau, y_56, y_d, y_qc


def test_nhan_sieu_hiem_va_confidence_trong_doan_0_1():
    X = np.array([[0.0], [1.0], [0.1], [0.9], [0.2], [0.8]])
    for y in (np.array([0, 0, 0, 0, 0, 0]), np.array([0, 1, 0, 0, 0, 0])):
        clf = BoPhanLoaiNhiPhanLR(C=1.0, class_weight="balanced").fit(X, y)
        assert np.all(clf.du_doan_xac_suat(X) == 0.0)

    rng = np.random.default_rng(42)
    X_big = rng.normal(size=(200, 3))
    y_imb = np.zeros(200, dtype=int)
    y_imb[:10] = 1
    X_big[:10, 0] += 2.5
    clf_bal = BoPhanLoaiNhiPhanLR(C=1.0, class_weight="balanced").fit(X_big, y_imb)
    p_cal = clf_bal.du_doan_xac_suat(X_big)
    assert np.all((p_cal >= 0.0) & (p_cal <= 1.0))
    assert p_cal.mean() < 0.25


def test_gioi_han_minigame_moi_video():
    mau, _, _, _ = _tao_mau_tu_soan()
    # v5 có 12 câu minigame -> giới hạn tối đa 3 câu/video chỉ giảm đúng 9 câu của v5
    giu = gioi_han_minigame_moi_video(mau, list(range(len(mau))), max_per_video=3, seed=20261203)
    assert len(giu) == len(mau) - 9
    assert sum(mau[i]["la_minigame"] for i in giu) == 3
    # Giữ nguyên mọi câu không phải minigame
    assert sum(1 - mau[i]["la_minigame"] for i in giu) == sum(1 - r["la_minigame"] for r in mau)


def test_tim_nguong_an_toan_khi_khong_co_mau_duong():
    thr, f1 = tim_nguong_f1_tot_nhat(np.zeros(20, dtype=int), np.linspace(0.01, 0.9, 20))
    assert thr == 0.5
    assert f1 == 0.0


def test_huan_luyen_rare_balanced_quang_cao_va_joblib(tmp_path):
    mau, y_56, y_d, y_qc = _tao_mau_tu_soan()
    mh = MoHinhAbsaTfidf(
        truong_chu="text_norm",
        C=2.0,
        rare_balanced=True,
        min_df_word=1,
        min_df_char=1,
        min_df_parent=1,
        n_jobs=1,
    )
    mh.fit(mau, y_56, y_dien_thoai=y_d, y_quang_cao=y_qc)
    probs_56, p_d, p_qc = mh.predict_proba(mau)
    assert probs_56.shape == (len(mau), 56)
    assert p_d is not None and p_qc is not None
    assert np.all((probs_56 >= 0.0) & (probs_56 <= 1.0))
    assert np.all((p_qc >= 0.0) & (p_qc <= 1.0))

    mh.toi_uu_nguong(y_56, probs_56, y_d, p_d, y_qc, p_qc)
    idx_khac = NHAN_56.index(("khac", "so_sanh"))
    assert mh.thresholds_56[idx_khac] == 0.5

    du_doan = mh.predict([
        {"text_norm": "pin trâu sạc siêu nhanh dùng cả ngày", "parent_text": "", "la_reply": False},
        {"text_norm": "bảo hành hãng này sửa chữa rất nhanh", "parent_text": "", "la_reply": False},
        {"text_norm": "em xin số may mắn 888 chúc kênh", "parent_text": "", "la_reply": False},
        {"text_norm": "nhận mở khóa icloud uy tín liên hệ zalo", "parent_text": "", "la_reply": False},
    ])
    for kq in du_doan:
        assert 0.0 <= kq["p_dien_thoai"] <= 1.0
        assert 0.0 <= kq["p_quang_cao"] <= 1.0
        for item in kq["du_doan"]:
            assert item["aspect"] in FL.DIM2_LABELS
            assert item["sentiment"] in FL.ATTITUDES
            assert 0.0 <= item["confidence"] <= 1.0

    assert ("pin_sac", "tich_cuc") in {(x["aspect"], x["sentiment"]) for x in du_doan[0]["du_doan"]}
    assert ("bao_hanh_sua_chua", "tich_cuc") in {(x["aspect"], x["sentiment"]) for x in du_doan[1]["du_doan"]}
    assert du_doan[2]["du_doan"] == []
    assert du_doan[3]["la_quang_cao"] is True

    # Lưu & nạp lại model.joblib phải cho dự đoán giống hệt
    p = tmp_path / "model.joblib"
    joblib.dump(mh, p)
    mh2 = joblib.load(p)
    assert mh2.predict([mau[0]]) == mh.predict([mau[0]])
