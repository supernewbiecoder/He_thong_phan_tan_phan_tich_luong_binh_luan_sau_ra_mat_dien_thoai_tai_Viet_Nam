# Mục lục tài liệu

> Mục đích: Danh sách mọi tài liệu của dự án, nên đọc gì trước, và quy tắc đặt tên khi thêm tài liệu hay code mới; cập nhật lần cuối: 2026-11-28.

Tài liệu chia theo các bước dữ liệu đi qua: thu thập, tiền xử lý, gán nhãn, mô hình, phân tích, lưu trữ, hiển thị. Mỗi bước một thư mục, đánh số theo thứ tự đó và ứng với một thư mục code trong `src/`. Thư mục `0-chung/` chứa những gì cả nhóm cùng dùng.

**Mới vào thì đọc theo thứ tự:** [đọc hiểu dự án](0-chung/huong-dan-doc-du-an.md) (cả dự án trong một lần đọc: từng quyết định dựa vào số nào, nguồn ở đâu) → [README của repo](../README.md) → [báo cáo thí nghiệm](0-chung/bao-cao-thi-nghiem.md) (dự án đã đi qua những gì, vì sao) → [kế hoạch](0-chung/ke-hoach.md) mục 1–3 → [mục tiêu](0-chung/muc-tieu.md) → tài liệu của phần mình phụ trách. Sắp trình bày thì đọc thêm [hướng dẫn demo](0-chung/huong-dan-demo.md).

## 1. Tài liệu

**`0-chung/`: dùng chung**
- [huong-dan-doc-du-an.md](0-chung/huong-dan-doc-du-an.md): đọc hiểu cả dự án từ đầu: ba loại số, dòng thời gian các quyết định kèm căn cứ, 7 bước dữ liệu, vì sao bộ nhãn như vậy, chọn mô hình, kết quả Q1–Q5 sơ bộ, điểm yếu, câu hỏi thầy có thể hỏi.
- [huong-dan-demo.md](0-chung/huong-dan-demo.md): chạy và trình bày bản nộp 28/11: chuẩn bị máy, kịch bản 15 phút qua 6 tab có số và nguồn, lệnh không được chạy, xử lý sự cố, ảnh dự phòng.
- [bao-cao-thi-nghiem.md](0-chung/bao-cao-thi-nghiem.md): nhật ký dự án theo ngày, từ 21/10 tới nay: làm gì, kết quả, giải thích, vấn đề, hướng giải quyết.
- [ke-hoach.md](0-chung/ke-hoach.md): đang ở đâu, làm gì tiếp, ai làm gì, các quyết định kèm lý do và nguồn. **Chỗ duy nhất ghi tiến độ.**
- [muc-tieu.md](0-chung/muc-tieu.md): câu hỏi Q1–Q6, đo bằng gì, khi nào được kết luận, quy ước thống kê; phạm vi máy chốt 28/11 và lý do.
- [thiet-ke-du-lieu.md](0-chung/thiet-ke-du-lieu.md): các bảng, các trường, mã nhãn (contract v3). File khóa: muốn đổi thì đề xuất.
- [luong-xu-ly.md](0-chung/luong-xu-ly.md): sơ đồ và chuỗi chạy theo lô; phần streaming để sau.
- [cai-dat.md](0-chung/cai-dat.md): dựng môi trường; dữ liệu nào có trong git, dữ liệu nào phải xin hay tạo lại.
- [ban-do-code.md](0-chung/ban-do-code.md): file code nào để làm gì, muốn sửa một thứ thì sửa ở đâu.

**`1-thu-thap/`: thu thập bình luận YouTube** (code: `src/ingest/`)
- [dac-ta.md](1-thu-thap/dac-ta.md): crawler lấy video nào, bình luận nào, ghi trường gì, lưu ở đâu; bản dữ liệu v4 và các phiên bản.
- [huong-dan.md](1-thu-thap/huong-dan.md): chạy crawler, hạn mức API, thêm máy và kênh, chia việc cho hai máy, phát lại dữ liệu.
- [bao-cao-kiem-tra-du-lieu.md](1-thu-thap/bao-cao-kiem-tra-du-lieu.md): số liệu cấu trúc của v4 (trùng, rỗng, theo máy, kênh, reply) và cách chạy lại.

**`2-tien-xu-ly/`: làm sạch, chuẩn hóa, tách mệnh đề, gắn cờ** (code: `src/processing/`)
- [dac-ta.md](2-tien-xu-ly/dac-ta.md): tổng quan cả bước, đầu vào, đầu ra, phiên bản, quyết định của nhóm. Mỗi bước con một đặc tả: [làm sạch](2-tien-xu-ly/dac-ta-lam-sach.md), [chuẩn hóa](2-tien-xu-ly/dac-ta-chuan-hoa.md), [tách mệnh đề](2-tien-xu-ly/dac-ta-tach-menh-de.md), [gắn cờ spam, tiếng Việt](2-tien-xu-ly/dac-ta-gan-co.md).
- [huong-dan.md](2-tien-xu-ly/huong-dan.md): lệnh chạy, notebook. [bao-cao.md](2-tien-xu-ly/bao-cao.md): đã làm gì, số liệu trên v4.

**`3-gan-nhan/`: gán nhãn** (code: `src/labeling/`)
- [dac-ta-bo-nhan.md](3-gan-nhan/dac-ta-bo-nhan.md): bộ nhãn 6 chiều, định nghĩa từng nhãn, thuật ngữ; bộ nhãn chốt ở mục 8.
- [huong-dan-gan-nhan-chinh-thuc.md](3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md): cách gán từng bình luận. **Người gán đọc file này.**
- [huong-dan-tinh-huong.md](3-gan-nhan/huong-dan-tinh-huong.md): bảng tình huống để tra nhanh: câu ví dụ, nhãn viết bằng lời, cách ghi trên phiếu. Không đặt luật mới.
- [dac-ta.md](3-gan-nhan/dac-ta.md): nhãn LLM dùng để huấn luyện, mẫu người gán dùng làm tập test, cách lấy mẫu, phân xử, đo đồng thuận.
- [huong-dan-bang-phan-bo.md](3-gan-nhan/huong-dan-bang-phan-bo.md): bảng phân bố, lệch nhãn và độ phủ của nhãn LLM được tính thế nào, kèm ví dụ tính tay.

**`4-mo-hinh/`: mô hình** (code: `src/models/`)
- [dac-ta.md](4-mo-hinh/dac-ta.md): mô hình ABSA, dữ liệu huấn luyện, chia tập, cách chấm.
- [dac-ta-suy-luan.md](4-mo-hinh/dac-ta-suy-luan.md): bước biến bình luận thành bảng `aspect_mentions`; luật từ khóa tạm thời `rule-v1.1` và cách chạy bằng mô hình đã lưu (`--absa-dir`).
- [huong-dan.md](4-mo-hinh/huong-dan.md): lệnh huấn luyện mô hình ABSA đa đầu ra (TF-IDF + LR, ViSoBERT, PhoBERT), chấm trên validation và chạy suy luận bằng mô hình đã lưu.
- [huong-dan-chay-phobert.md](4-mo-hinh/huong-dan-chay-phobert.md): chạy cả chuỗi bằng PhoBERT bản chốt: cài thư viện, lấy mô hình, chạy, nạp MongoDB, xem dashboard, lỗi hay gặp.
- [bao-cao-absa.md](4-mo-hinh/bao-cao-absa.md): kết quả huấn luyện và so sánh `rule-v1.1`, `tfidf-lr`, `visobert`, `phobert` trên phần validation (số liệu minh họa), phân tích lỗi.
- [bao-cao-danh-gia-phobert.md](4-mo-hinh/bao-cao-danh-gia-phobert.md): PhoBERT bản chốt đã dùng được tới đâu: bằng chứng đang có (validation, tập test người gán), vì sao chưa chốt làm mô hình chính thức, việc cần làm để chốt.
- [dac-ta-spam.md](4-mo-hinh/dac-ta-spam.md): đo luật lọc spam, so với mô hình học máy.
- [bao-cao-cham-test-phobert.md](4-mo-hinh/bao-cao-cham-test-phobert.md): điểm của PhoBERT `absa-phobert-v1.0` trên tập test người gán (đầu ra `evaluate.py`, chép nguyên, kèm nguồn).
- [bao-cao-cham-test-tfidf.md](4-mo-hinh/bao-cao-cham-test-tfidf.md): điểm của TF-IDF `absa-tfidf-2.0` trên tập test người gán (đầu ra `evaluate.py`, chép nguyên, kèm nguồn).
- [bao-cao-absa-tfidf.md](4-mo-hinh/bao-cao-absa-tfidf.md): mô hình mốc ABSA TF-IDF + hồi quy logistic theo `split-2.0` (CV8, CV9), kết quả 5 vòng CV minh họa, hiệu chỉnh `confidence`, đường cong học và phân tích lỗi; hình ở `hinh-absa-tfidf/`.

**`5-phan-tich/`: trả lời Q1–Q5, khai thác thêm từ dữ liệu** (code: `src/analysis/`)
- [huong-dan.md](5-phan-tich/huong-dan.md): cách chạy, cách đọc kết quả. Định nghĩa câu hỏi nằm ở `0-chung/muc-tieu.md`.
- [dac-ta-kham-pha.md](5-phan-tich/dac-ta-kham-pha.md): các phép đo khai thác thêm mà không huấn luyện mô hình mới (like, chuỗi trả lời, người viết, tuổi tài khoản, kênh người viết, thời gian, giá, lên đời, cụm lời chê): đo gì, tính thế nào, đầu ra, quyền riêng tư.
- [bao-cao-kham-pha.md](5-phan-tich/bao-cao-kham-pha.md): kết quả lần chạy đầu trên kho v4 với nhãn PhoBERT (phần lớn là số liệu minh họa), ý nghĩa cho quyết định 5, bộ loại lỗi Q5 và phép thử độ nhạy; hình ở `hinh-kham-pha/`.

**`6-luu-tru/`: cơ sở dữ liệu MongoDB** (code: `src/storage/`)
- [dac-ta.md](6-luu-tru/dac-ta.md): các collection, quan hệ, index, cách ghi chống trùng. [huong-dan.md](6-luu-tru/huong-dan.md): dựng MongoDB, nạp và kiểm DB.

**`7-hien-thi/`: API và dashboard** (code: `src/serving/`)
- [huong-dan.md](7-hien-thi/huong-dan.md): chạy dashboard, mỗi tab đọc gì. [bao-cao.md](7-hien-thi/bao-cao.md): đã làm gì, kiểm chứng ra sao; hình ở `hinh-dashboard/`.

Ngoài `docs/`: định dạng dữ liệu (JSON Schema) ở `contracts/`, cấu hình ở `config/`, luật cho trợ lý AI ở [AGENTS.md](../AGENTS.md).

**Tài liệu cũ.** Hồ sơ của nhánh khám phá nhãn (16–20/11: kế hoạch, đặc tả, hướng dẫn, sổ ghi chép từng đợt, các báo cáo số) và kế hoạch tổng thể ngày 20/11 đã gỡ khỏi `docs/` ngày 25/11; nội dung chính nằm trong báo cáo thí nghiệm. Bản gốc xem ở commit `e6f8215` (thư mục `docs/ho-so/`) hay nhánh `kham-pha-nhan` trên GitHub.

## 2. Quy tắc đặt tên

**Tài liệu** (`docs/`): tiếng Việt không dấu, chữ thường, nối bằng gạch ngang. Chỉ có ba loại:

| Loại | Tên file | Nội dung |
|---|---|---|
| Đặc tả | `dac-ta.md`, `dac-ta-<bước>.md` | Luật của một bước: đầu vào, đầu ra, phiên bản. Là nguồn chân lý: sửa đặc tả thì sửa code theo, và ngược lại |
| Hướng dẫn | `huong-dan.md`, `huong-dan-<việc>.md` | Cách chạy, cách làm, lỗi hay gặp. Không chép lại luật của đặc tả |
| Báo cáo | `bao-cao.md`, `bao-cao-<việc>.md` | Đã làm gì, số liệu, điều rút ra. Hình để ở `hinh-<việc>/` cạnh báo cáo |

Mọi file `.md` mở đầu bằng `# Tiêu đề` rồi dòng `> Mục đích: …; cập nhật lần cuối: YYYY-MM-DD.` Viết như người kể: bối cảnh trước, câu ngắn, giải thích từ viết tắt lần đầu dùng.

**Code:** tiếng Anh, chữ thường, nối bằng gạch dưới, đặt theo việc file làm (`clean.py`, `clauses.py`), không đặt theo số công việc (`task9.py`).

| Thứ | Ở đâu | Tên |
|---|---|---|
| Code một bước | `src/<bước>/` | `ingest`, `processing`, `labeling`, `models`, `analysis`, `storage`, `serving` (bước 1–7) |
| Hàm dùng chung mọi bước | `src/` | `io_utils.py` (đọc, ghi file), `run.py` (chạy cả chuỗi) |
| Lệnh chạy | trong thư mục bước | `run.py`, hay tên theo việc (`train.py`) |
| Tài nguyên code đọc | `src/<bước>/resources/` | vd `abbreviations.tsv` |
| Test | `tests/` | `test_<bước>.py`, `test_<bước>_<module>.py` |
| Notebook | `notebooks/` | `<bước>[_<bước con>]_<việc>.ipynb`, vd `2_2_normalize.ipynb`; hàm dùng chung ở `notebooks/helpers.py` |
| Dữ liệu, kết quả | `data/` (ngoài git, trừ file nhãn dùng chung) | vd `data/processed/comments.jsonl` |
| Mô hình đã huấn luyện | `artifacts/` (file mô hình ngoài git) | |

Thư mục code không để README dài: cách chạy viết ở `docs/<bước>/huong-dan.md`, mục đích từng file viết ở docstring đầu file.

## 3. Thêm tài liệu mới

1. Chọn bước, đặt file vào `docs/<bước>/` theo bảng ở mục 2.
2. Thêm một dòng vào mục 1 của file này.
3. Thêm code mới thì ghi vào [bản đồ code](0-chung/ban-do-code.md).
4. Tiến độ chỉ ghi ở [kế hoạch](0-chung/ke-hoach.md) mục 4, không lập bảng trạng thái ở chỗ khác.
5. Một việc xong hẳn thì tóm tắt nó vào [báo cáo thí nghiệm](0-chung/bao-cao-thi-nghiem.md) (ngày, việc, kết quả, vấn đề); tài liệu quá trình không cần giữ thì gỡ, ghi commit chứa bản gốc.
