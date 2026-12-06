"""Mục đích: Cấu hình của API dashboard: biến môi trường (cùng tên với src/storage), tên khía cạnh và nhãn chiều 2 lấy từ bộ nhãn chốt, tên mục đích, ngưỡng "ít dữ liệu" (docs/7-hien-thi/huong-dan.md); cập nhật lần cuối: 2026-12-06."""
import os
from dataclasses import dataclass
from pathlib import Path

from src.labeling.final_labels import ASPECTS as FINAL_ASPECTS, DIM2_LABELS, NAMES

REPO_ROOT = Path(__file__).resolve().parents[3]
DASHBOARD_DIR = REPO_ROOT / "src" / "serving" / "dashboard"

# 11 khía cạnh của bộ nhãn chốt, theo thứ tự hiển thị (src/labeling/final_labels.py)
ASPECTS = {aspect: NAMES[aspect] for aspect in FINAL_ASPECTS}
# Mọi nhãn chiều 2 (11 khía cạnh và các nhãn ngoài khía cạnh), cho tab khai thác thêm
LABEL_NAMES = {label: NAMES[label] for label in DIM2_LABELS}
# Tên mục đích (chiều 3) để hiển thị, theo bảng chiều 3 của docs/3-gan-nhan/dac-ta-bo-nhan.md.
# Mã phải trùng PURPOSES của src/labeling/final_labels.py (tests/test_serving_explore.py kiểm).
PURPOSE_NAMES = {
    "danh_gia": "Đánh giá", "hoi": "Hỏi", "thong_tin": "Cung cấp thông tin", "de_nghi": "Đề nghị",
    "ban_than": "Kể chuyện bản thân", "bao_loi": "Báo lỗi", "tranh_luan": "Tranh luận", "dua": "Đùa",
    "cong_kich": "Công kích", "minigame": "Minigame", "quang_cao": "Quảng cáo", "xa_giao": "Xã giao",
    "khong_xac_dinh": "Không xác định",
}
# Nhãn từ các nguồn này chưa qua mô hình đã đánh giá: số liệu chỉ để minh họa.
UNVERIFIED_LABEL_SOURCES = {"rule": "Nhãn sinh từ luật từ khóa, chưa qua mô hình đã đánh giá",
                            "llm": "Nhãn do AI gán, chưa có người duyệt",
                            "unknown": "Có mention không ghi nguồn nhãn"}


@dataclass(frozen=True)
class Settings:
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "smartphone_analytics"
    window_weeks: int = 4          # khớp window_weeks trong config/pipeline.yaml
    min_opinionated: int = 30      # muc-tieu.md mục 6: khen + chê < 30 thì "ít dữ liệu"
    timezone_offset_hours: int = 7  # giờ Việt Nam, dùng cho phân bố theo giờ
    cache_seconds: float = 30.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mongo_uri=os.getenv("MONGO_URI", cls.mongo_uri),
            mongo_db=os.getenv("MONGO_DB", cls.mongo_db),
            window_weeks=int(os.getenv("WINDOW_WEEKS", cls.window_weeks)),
            min_opinionated=int(os.getenv("MIN_OPINIONATED", cls.min_opinionated)),
        )
