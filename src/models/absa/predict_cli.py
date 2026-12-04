"""Mục đích: Công cụ dòng lệnh cho phép nhập tay bình luận (và bình luận cha tùy chọn) để thử trực tiếp mô hình ABSA TF-IDF + Logistic Regression đã huấn luyện, tự động chạy chuẩn hóa tầng 2 trước khi suy luận; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo (môi trường conda `khdl`):
    # 1. Thử nhanh 1 câu:
    python -m src.models.absa.predict_cli "Pin con này trâu nhưng cam chụp đêm hơi mờ"

    # 2. Thử câu reply kèm bình luận cha:
    python -m src.models.absa.predict_cli "Đúng rồi tụt nhanh lắm" --cha "Pin máy này có ổn không?"

    # 3. Chế độ tương tác (gõ nhiều câu liên tiếp, gõ `q` hoặc Ctrl+C để thoát):
    python -m src.models.absa.predict_cli
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import joblib
import numpy as np

from src.labeling import final_labels as FL
from src.models.absa.dataset import NHAN_56
from src.models.absa.tfidf import ARTIFACT_DIR_MAC_DINH, MoHinhAbsaTfidf
from src.processing import chuan_hoa, lam_sach

MODEL_MAC_DINH = ARTIFACT_DIR_MAC_DINH / "model.joblib"


def chuan_bi_ban_ghi(cau: str, cha: str = "") -> dict:
    """Chạy tiền xử lý tầng 2 (lam_sach + chuan_hoa) để khớp đầu vào lúc huấn luyện."""
    tc = lam_sach(cau or "")
    tn = chuan_hoa(tc) if tc else ""
    cha_sach = lam_sach(cha or "")
    return {
        "text_clean": tc,
        "text_norm": tn,
        "parent_text": cha_sach,
        "la_reply": bool(cha_sach),
    }


def in_ket_qua(mh: MoHinhAbsaTfidf, cau: str, cha: str = "", top_k: int = 5) -> None:
    rec = chuan_bi_ban_ghi(cau, cha)
    probs_56, _, _ = mh.predict_proba([rec])
    kq = mh.predict([rec])[0]

    print(f"  Bình luận gốc   : {cau}")
    if cha:
        print(f"  Bình luận cha   : {cha}")
    print(f"  Sau tầng 2      : {rec['text_norm']}")
    print(
        f"  P(điện thoại)   : {kq['p_dien_thoai']:.4f} "
        f"(ngưỡng cổng: {mh.thr_dien_thoai if mh.dung_cong_dien_thoai else 'tắt'}) | "
        f"P(quảng cáo): {kq.get('p_quang_cao', 0.0):.4f}"
    )

    du_doan = sorted(kq["du_doan"], key=lambda x: -x["confidence"])
    if du_doan:
        print("  Nhãn dự đoán    :")
        for item in du_doan:
            ten_a = FL.NAMES.get(item["aspect"], item["aspect"])
            ten_s = FL.NAMES.get(item["sentiment"], item["sentiment"])
            j = NHAN_56.index((item["aspect"], item["sentiment"]))
            print(
                f"    - {item['aspect']:<18} | {item['sentiment']:<15} "
                f"({ten_a} — {ten_s}) | confidence = {item['confidence']:.4f} "
                f"(ngưỡng {mh.thresholds_56[j]:.3f})"
            )
    else:
        print("  Nhãn dự đoán    : (không có nhãn nào vượt ngưỡng / không nói về điện thoại)")

    if top_k > 0:
        row = probs_56[0]
        idx_top = np.argsort(-row)[:top_k]
        top_str = ", ".join(f"{NHAN_56[j][0]}:{NHAN_56[j][1]}={row[j]:.3f}" for j in idx_top)
        print(f"  Top {top_k} xác suất : {top_str}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Thử tay mô hình ABSA TF-IDF + Logistic Regression")
    p.add_argument("cau", nargs="?", default=None, help="Bình luận cần thử (bỏ trống để vào chế độ gõ liên tiếp)")
    p.add_argument("--cha", default="", help="Bình luận cha (nếu là reply)")
    p.add_argument("--model", type=Path, default=MODEL_MAC_DINH)
    p.add_argument("--top", type=int, default=5, help="Số nhãn có xác suất cao nhất muốn in thêm (0 để ẩn)")
    a = p.parse_args(argv)

    if not a.model.exists():
        print(f"Chưa thấy {a.model}. Hãy chạy `python -m src.models.absa.tfidf` trước.", file=sys.stderr)
        return 2

    mh: MoHinhAbsaTfidf = joblib.load(a.model)

    if a.cau is not None:
        in_ket_qua(mh, a.cau, a.cha, top_k=a.top)
        return 0

    print("Chế độ thử tay ABSA TF-IDF + LR (gõ bình luận rồi Enter; gõ `q` để thoát).")
    print("Mẹo: muốn thử reply thì gõ dạng `bình luận con || bình luận cha`.\n")
    while True:
        try:
            dong = input("Nhập bình luận > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nThoát.")
            break
        if not dong or dong.lower() in ("q", "quit", "exit"):
            break
        if "||" in dong:
            cau, cha = [x.strip() for x in dong.split("||", 1)]
        else:
            cau, cha = dong, ""
        in_ket_qua(mh, cau, cha, top_k=a.top)
        print("-" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
