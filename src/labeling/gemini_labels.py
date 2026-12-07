"""Mục đích: Đọc file nhãn Gemini dạng phiếu (CSV hoặc .xlsx, cột như phiếu gán nhãn: comment_id, video_id, binh_luan, tieng_viet, muc_dich, …) lấy hai nhãn mà Công việc 11 cần: spam (mục đích quang_cao) và không phải tiếng Việt; bỏ dòng lỗi và đếm lý do (docs/4-mo-hinh/dac-ta-spam.md mục 2); cập nhật lần cuối: 2026-12-02.

Nhãn Gemini chỉ để HỌC và để so tạm; không thay nhãn người khi đo luật (docs/3-gan-nhan/dac-ta.md mục 2).
Đọc lỏng hơn check_sheet: mã lạ trong muc_dich bỏ qua (không làm hỏng dòng), tieng_viet nhận cả 'c'/'k'.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from . import final_labels as FL
from .check_sheet import doc_tep, tach

TIENG_VIET = {"co": True, "c": True, "khong": False, "k": False}
LOI_CONG_THUC = "#ERROR!"


def la_spam(muc_dich: str) -> bool:
    """muc_dich có quang_cao (viết tắt `qc` hay tên đầy đủ)."""
    for o in tach(muc_dich):
        x = o.strip()
        if FL.ABBR_PURPOSE.get(x.lower(), x.lower()) == FL.SPAM_PURPOSE:
            return True
    return False


def doc_gemini(p: Path) -> tuple[list[dict], Counter]:
    """-> (dòng hợp lệ {comment_id, video_id, spam, ngoai_ngu}, số dòng bỏ theo lý do).

    Một comment_id xuất hiện nhiều lần thì giữ lần đầu (đếm vào 'trung_comment_id')."""
    giu, bo, da_thay = [], Counter(), set()
    for d in doc_tep(p):
        cid, vid = (d.get("comment_id") or "").strip(), (d.get("video_id") or "").strip()
        tv = (d.get("tieng_viet") or "").strip().lower()
        if not cid or not vid:
            bo["thieu_comment_id_hoac_video_id"] += 1
        elif cid in da_thay:
            bo["trung_comment_id"] += 1
        elif not (d.get("binh_luan") or "").strip():
            bo["binh_luan_rong"] += 1
        elif any(LOI_CONG_THUC in (v or "") for v in d.values() if isinstance(v, str)):
            bo["loi_cong_thuc_excel"] += 1
        elif tv not in TIENG_VIET:
            bo["tieng_viet_khong_hop_le"] += 1
        else:
            da_thay.add(cid)
            giu.append({"comment_id": cid, "video_id": vid, "spam": la_spam(d.get("muc_dich")),
                        "ngoai_ngu": not TIENG_VIET[tv]})
    return giu, bo
