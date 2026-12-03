# Mục lục tài liệu

> Mục đích: Danh sách tài liệu của dự án, đọc gì trước, tài liệu nào đang dùng và tài liệu nào chỉ là hồ sơ, kèm quy tắc đặt tên; cập nhật lần cuối: 2026-12-02.

Tài liệu chia theo các bước dữ liệu đi qua: thu thập, tiền xử lý, gán nhãn, mô hình, phân tích, lưu trữ, hiển thị. Mỗi bước có một thư mục, đánh số theo thứ tự đó, và ứng với một thư mục code trong `src/`. Thư mục `0-chung/` chứa những gì cả nhóm cùng dùng.

Riêng `ho-so/` chứa tài liệu của những việc đã xong. Đọc chúng khi muốn biết vì sao một quyết định được đưa ra; còn làm việc hằng ngày thì theo các tài liệu đang dùng ở mục 1.

**Mới vào thì đọc theo thứ tự này:** [README của repo](../README.md) → [kế hoạch](0-chung/ke-hoach.md) mục 1–3 → [mục tiêu](0-chung/muc-tieu.md) → tài liệu của phần mình phụ trách.

## 1. Tài liệu đang dùng

**`0-chung/`: dùng chung**
- [ke-hoach.md](0-chung/ke-hoach.md): dự án đang ở đâu, làm gì tiếp, ai làm gì, quyết định đang chờ. Chỗ duy nhất ghi tiến độ.
- [muc-tieu.md](0-chung/muc-tieu.md): các câu hỏi Q1–Q6, đo bằng gì, khi nào được kết luận, quy ước thống kê.
- [thiet-ke-du-lieu.md](0-chung/thiet-ke-du-lieu.md): các bảng, các trường, mã nhãn (contract v3). File khóa: muốn đổi thì đề xuất.
- [luong-xu-ly.md](0-chung/luong-xu-ly.md): chuỗi xử lý theo lô, phần streaming để sau. Sơ đồ: [kien-truc.mmd](0-chung/kien-truc.mmd), [kien-truc.svg](0-chung/kien-truc.svg).
- [cai-dat.md](0-chung/cai-dat.md): dựng môi trường, đặt dữ liệu, chạy test.
- [ban-do-code.md](0-chung/ban-do-code.md): file code nào để làm gì, muốn sửa một thứ thì sửa ở đâu.
- [huong-dan-su-co-streaming.md](0-chung/huong-dan-su-co-streaming.md): kịch bản xử lý sự cố cho phần streaming (chưa dựng).

**`1-thu-thap/`: thu thập bình luận YouTube** (code: `src/ingest/`)
- [dac-ta.md](1-thu-thap/dac-ta.md): crawler lấy video nào, bình luận nào, lưu ở đâu, các phiên bản dữ liệu.
- [dac-ta-du-lieu-v4.md](1-thu-thap/dac-ta-du-lieu-v4.md): dữ liệu v4 gồm gì, điều phải nhớ khi đọc.
- [huong-dan.md](1-thu-thap/huong-dan.md), [huong-dan-crawl-2-may.md](1-thu-thap/huong-dan-crawl-2-may.md): cách chạy crawler, chia việc cho 2 máy.
- [huong-dan-kiem-tra-du-lieu.md](1-thu-thap/huong-dan-kiem-tra-du-lieu.md), [bao-cao-kiem-tra-du-lieu.md](1-thu-thap/bao-cao-kiem-tra-du-lieu.md): kiểm tra cấu trúc dữ liệu v4 và kết quả.

**`2-tien-xu-ly/`: làm sạch, chuẩn hóa, tách mệnh đề, gắn cờ** (code: `src/processing/`)
- [dac-ta.md](2-tien-xu-ly/dac-ta.md): tổng quan cả bước. Mỗi bước con một đặc tả: [làm sạch](2-tien-xu-ly/dac-ta-lam-sach.md), [chuẩn hóa](2-tien-xu-ly/dac-ta-chuan-hoa.md), [tách mệnh đề](2-tien-xu-ly/dac-ta-tach-menh-de.md), [gắn cờ spam, tiếng Việt](2-tien-xu-ly/dac-ta-gan-co.md).
- [huong-dan.md](2-tien-xu-ly/huong-dan.md): lệnh chạy, notebook. [bao-cao.md](2-tien-xu-ly/bao-cao.md): đã làm gì, số liệu.

**`3-gan-nhan/`: gán nhãn** (code: `src/labeling/`)
- [dac-ta-bo-nhan.md](3-gan-nhan/dac-ta-bo-nhan.md): bộ nhãn 6 chiều, định nghĩa từng nhãn, thuật ngữ; bộ nhãn chốt ở mục 8.
- [huong-dan-gan-nhan-chinh-thuc.md](3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md): cách gán từng bình luận. Người gán đọc file này.
- [huong-dan-tinh-huong.md](3-gan-nhan/huong-dan-tinh-huong.md): bảng tình huống để tra nhanh: câu ví dụ, nhãn viết bằng lời, cách ghi trên phiếu, tình huống đã có trong đặc tả hay chưa. Không đặt luật mới.
- [huong-dan-bang-phan-bo.md](3-gan-nhan/huong-dan-bang-phan-bo.md): bảng phân bố, lệch nhãn và độ phủ của nhãn LLM được tính thế nào: từng bước, ví dụ tính tay, các hàm, giả định, cách tự kiểm lại số.
- [dac-ta.md](3-gan-nhan/dac-ta.md): nhãn Gemini dùng để huấn luyện, mẫu người gán dùng làm tập test, cách lấy mẫu, phân xử, đo đồng thuận.

**`4-mo-hinh/`: mô hình** (code: `src/models/`)
- [dac-ta.md](4-mo-hinh/dac-ta.md): mô hình ABSA, dữ liệu huấn luyện, chia tập, cách chấm.
- [dac-ta-suy-luan.md](4-mo-hinh/dac-ta-suy-luan.md): bước biến bình luận thành bảng `aspect_mentions`, luật từ khóa tạm thời `rule-v1.1`.
- [dac-ta-spam.md](4-mo-hinh/dac-ta-spam.md): đo luật lọc spam, so với mô hình học máy.

**`5-phan-tich/`: trả lời Q1–Q5** (code: `src/analysis/`)
- [huong-dan.md](5-phan-tich/huong-dan.md): cách chạy, cách đọc kết quả. Định nghĩa câu hỏi nằm ở `0-chung/muc-tieu.md`.

**`6-luu-tru/`: cơ sở dữ liệu MongoDB** (code: `src/storage/`)
- [dac-ta.md](6-luu-tru/dac-ta.md), [huong-dan.md](6-luu-tru/huong-dan.md).

**`7-hien-thi/`: API và dashboard** (code: `src/serving/`)
- [huong-dan.md](7-hien-thi/huong-dan.md): chạy dashboard, mỗi tab đọc gì. [bao-cao.md](7-hien-thi/bao-cao.md): đã làm gì, hình ở `hinh-dashboard/`.

Ngoài `docs/`: định dạng dữ liệu (JSON Schema) ở `contracts/`, cấu hình ở `config/`, luật cho trợ lý AI ở [AGENTS.md](../AGENTS.md).

## Hồ sơ: việc đã xong

Không cập nhật nữa, không làm theo như luật đang dùng. Đọc khi cần biết vì sao.

- [ho-so/kham-pha-nhan/](ho-so/kham-pha-nhan/huong-dan-tom-tat.md): nhánh khám phá nhãn (22–26/11), nơi nhóm đọc 600 bình luận và rút ra bộ nhãn. Nên đọc trước bản [giải thích dễ hiểu](ho-so/kham-pha-nhan/huong-dan-tom-tat.md). Trong đó có [kế hoạch nhánh](ho-so/kham-pha-nhan/ke-hoach-kham-pha-nhan.md), [đặc tả](ho-so/kham-pha-nhan/dac-ta-kham-pha-nhan.md), [sổ ghi chép từng đợt](ho-so/kham-pha-nhan/bao-cao-qua-trinh.md) và các báo cáo: [mã hóa mở](ho-so/kham-pha-nhan/bao-cao-ma-hoa-mo.md), [bộ nhãn](ho-so/kham-pha-nhan/bao-cao-bo-nhan.md), [lô K](ho-so/kham-pha-nhan/bao-cao-lo-k.md), [lô D2](ho-so/kham-pha-nhan/bao-cao-lo-d2.md), [phân bố nhãn](ho-so/kham-pha-nhan/bao-cao-phan-bo-nhan.md), [chốt bộ nhãn](ho-so/kham-pha-nhan/bao-cao-kham-pha-nhan.md).
- [ho-so/ke-hoach-tong-the.md](ho-so/ke-hoach-tong-the.md): lộ trình đề xuất ngày 26/11, đã gộp vào kế hoạch ngày 30/11.

## 2. Quy tắc đặt tên

**Tài liệu** (`docs/`): tiếng Việt không dấu, chữ thường, nối bằng gạch ngang. Chỉ có ba loại:

| Loại | Tên file | Nội dung |
|---|---|---|
| Đặc tả | `dac-ta.md`, `dac-ta-<bước>.md` | Luật của một bước: đầu vào, đầu ra, phiên bản. Là nguồn chân lý: sửa đặc tả thì sửa code theo, và ngược lại |
| Hướng dẫn | `huong-dan.md`, `huong-dan-<việc>.md` | Cách chạy, cách làm, lỗi hay gặp. Không chép lại luật của đặc tả |
| Báo cáo | `bao-cao.md`, `bao-cao-<việc>.md` | Đã làm gì, số liệu, điều rút ra. Hình để ở `hinh-<việc>/` cạnh báo cáo |

Mọi file `.md` mở đầu bằng `# Tiêu đề` rồi dòng `> Mục đích: …; cập nhật lần cuối: YYYY-MM-DD.`

Một việc xong hẳn thì chuyển tài liệu của nó vào `docs/ho-so/<việc>/`, sửa mọi link trỏ tới, và ghi một dòng vào mục "Hồ sơ" ở trên.

**Code:** tiếng Anh, chữ thường, nối bằng gạch dưới, đặt theo việc file làm (`clean.py`, `clauses.py`), không đặt theo số công việc (`task9.py`).

| Thứ | Ở đâu | Tên |
|---|---|---|
| Code một bước | `src/<bước>/` | `ingest`, `processing`, `labeling`, `models`, `analysis`, `storage`, `serving` (bước 1–7) |
| Lệnh chạy | trong thư mục bước | `run.py`, hoặc tên theo việc (`train.py`) |
| Tài nguyên code đọc | `src/<bước>/resources/` | vd `abbreviations.tsv` |
| Test | `tests/` | `test_<bước>.py`, `test_<bước>_<module>.py` |
| Notebook | `notebooks/` | `<bước>[_<bước con>]_<việc>.ipynb`, vd `2_2_normalize.ipynb`; hàm dùng chung ở `notebooks/helpers.py` |
| Dữ liệu, kết quả | `data/` (ngoài git) | vd `data/processed/comments.jsonl` |
| Mô hình đã huấn luyện | `artifacts/` (file mô hình ngoài git) | |

Thư mục code không để README dài: cách chạy viết ở `docs/<bước>/huong-dan.md`, mục đích từng file viết ở docstring đầu file.

## 3. Thêm tài liệu mới

1. Chọn bước, đặt file vào `docs/<bước>/` theo bảng ở mục 2.
2. Thêm một dòng vào mục 1 của file này.
3. Thêm code mới thì ghi vào [bản đồ code](0-chung/ban-do-code.md).
4. Tiến độ chỉ ghi ở [kế hoạch](0-chung/ke-hoach.md) mục 4, không lập bảng trạng thái ở chỗ khác.
