"""Mục đích: Tên cũ, giữ để code cũ còn import được; code mới không dùng file này; cập nhật lần cuối: 2026-12-03.

Code lấy mẫu khám phá nhãn (22–26/11) đã gỡ ngày 03/12 khi sắp xếp lại repo; bản đầy đủ ở commit e6f8215 và nhánh
`kham-pha-nhan` trên GitHub. Hàm dùng chung chuyển sang `src/io_utils.py` (GOC, doc_csv, ghi_csv, sha256) và
`src/labeling/sheet.py` (da_co_nguoi_dien). Các nhánh mở trước 03/12 (ABSA, spam, dashboard) còn import từ đây;
gộp xong các nhánh đó thì đổi import của chúng rồi xóa file này.
"""

from src.io_utils import GOC, doc_csv
from src.io_utils import ghi_csv as _ghi_csv
from src.io_utils import sha256 as _sha256

from .sheet import da_co_nguoi_dien

__all__ = ["GOC", "doc_csv", "_ghi_csv", "_sha256", "da_co_nguoi_dien"]
