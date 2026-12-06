# Hướng dẫn tải khung báo cáo LaTeX lên Overleaf & làm việc nhóm

## 1. Cách tải lên Overleaf
1. Nén toàn bộ thư mục `latex/report/` thành file `.zip` (bên trong có `main.tex`, `preamble.tex`, `references.bib`, thư mục `sections/` và `figures/`).
2. Trên Overleaf chọn **New Project → Upload Project**, tải file `.zip` lên.
3. Trong **Menu** (góc trên bên trái Overleaf):
   - **Compiler**: giữ mặc định `pdfLaTeX` (đã cấu hình sẵn `\usepackage[utf8]{vietnam}` tương thích tiếng Việt hoàn toàn).
   - **Main document**: chọn `main.tex`.
4. Nhấn **Recompile** để xuất PDF.

## 2. Cấu trúc tách file để làm chung không xung đột
Mỗi nhóm nhỏ chỉ cần chỉnh sửa đúng file phụ trách trong `sections/`:

| File | Nội dung phụ trách |
|---|---|
| `sections/00_cover.tex` | Trang bìa (điền tên nhóm, MSSV 11 thành viên, GVHD) |
| `sections/01_gioi_thieu.tex` | Chương 1: Giới thiệu đề tài & bảng phân công |
| `sections/02_du_lieu.tex` | Chương 2: Thu thập, tiền xử lý, gán nhãn, EDA, phân chia dữ liệu |
| `sections/03a_kien_truc_he_thong.tex` | Mục 3.1: Kiến trúc hệ thống 7 tầng & MongoDB |
| `sections/03b_mo_hinh_ml.tex` | Mục 3.2: Luật mốc (`rule-v1.1`) & mô hình học máy |
| `sections/03c_mo_hinh_dl.tex` | Mục 3.3: Mô hình học sâu (PhoBERT/ViSoBERT) & phân tích lỗi |
| `sections/03d_phan_tich_q1_q6.tex` | Mục 3.4: Phân tích thống kê Q1–Q6 & Dashboard |
| `sections/04_kho_khan.tex` | Chương 4: Khó khăn và thách thức |
| `sections/05_ket_luan.tex` | Chương 5: Kết luận và hướng phát triển |
| `sections/06_phu_luc.tex` | Phụ lục |
| `references.bib` | Danh mục tài liệu tham khảo |

## 3. Quy ước khi điền nội dung
- Tìm các từ khóa `% TODO` và khung `\todobox{...}` để điền văn bản, rồi xóa lệnh `\todobox{...}` sau khi hoàn thành.
- Tải ảnh/biểu đồ (`.png`, `.pdf`) vào thư mục `figures/`, sau đó thay `\placeholderfig[...]{...}` bằng `\includegraphics[width=0.9\textwidth]{ten_file.png}`.
- Không sửa `preamble.tex` và `main.tex` nếu không thống nhất trước với trưởng nhóm.
