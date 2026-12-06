# Phân tích bình luận sau ra mắt điện thoại tại Việt Nam

> Mục đích: Giới thiệu dự án cho người mới vào: làm gì, đang ở đâu, dữ liệu đi qua những bước nào, bắt đầu thế nào và đọc gì tiếp; cập nhật lần cuối: 2026-11-28.

Đồ án môn Khoa học dữ liệu của nhóm 11 người, đề tài "Hệ thống phân tán phân tích luồng bình luận sau ra mắt điện thoại tại Việt Nam".

## Dự án làm gì

Mỗi khi một hãng ra mắt điện thoại mới, họ muốn biết người dùng Việt Nam nghĩ gì về nó: khen gì, chê gì, so với đời trước và với máy đối thủ thì ra sao. Dự án lấy câu trả lời từ bình luận tiếng Việt dưới các video review, đập hộp, so sánh trên YouTube.

Với mỗi bình luận, cần biết ba điều: nó nói về phần nào của máy (pin, camera, giá…), khen hay chê phần đó, và đang nói về máy nào. Việc này gọi là phân tích cảm xúc theo khía cạnh, viết tắt **ABSA** (*aspect-based sentiment analysis*). Từ kết quả ABSA của hàng trăm nghìn bình luận, nhóm trả lời năm câu hỏi:

| | Câu hỏi |
|---|---|
| Q1 | Máy được đón nhận tốt hay dở, và thay đổi thế nào qua 4 tuần đầu? |
| Q2 | Người dùng khen gì, chê gì ở máy? |
| Q3 | So với máy đối thủ, máy mạnh, yếu ở đâu? |
| Q4 | Điểm bị chê ở đời trước, đời này đã sửa chưa? |
| Q5 | Người đã dùng máy báo lỗi gì, lỗi nào nên sửa trước? |
| Q6 | Có tài khoản ảo seeding/phối hợp không, và nó làm lệch kết quả bao nhiêu? (`GET /api/q6`) |

Câu Q6 (có tài khoản ảo làm méo kết quả không) cắt khỏi bản nộp 28/11 (có sẵn endpoint thử nghiệm `GET /api/q6`). Mỗi câu đo bằng gì và khi nào mới được kết luận: [mục tiêu](docs/0-chung/muc-tieu.md); chi tiết dữ liệu, DB và truy vấn Q1–Q6 ở [báo cáo tầng lưu trữ](docs/6-luu-tru/bao-cao-data-db-q1-q6.md). Phạm vi: chỉ YouTube, chỉ bình luận tiếng Việt, mỗi máy xét 4 tuần đầu kể từ ngày công bố. Không lưu tên thật người bình luận, chỉ lưu mã băm.

## Dự án đang ở đâu (28/11/2026, ngày nộp)

- **Dữ liệu:** bản v4 gồm 473.786 bình luận của 127 dòng máy, 44 kênh YouTube, cào từ 19/10 tới 01/11/2026.
- **Bộ nhãn:** chốt ngày 20/11 sau khi đọc 600 bình luận ngẫu nhiên: 6 chiều, trong đó 11 khía cạnh (pin và sạc, màn hình, hiệu năng, camera, thiết kế, độ bền, phần mềm, phần cứng khác, giá, mua bán, bảo hành và sửa chữa).
- **Nhãn:** LLM (phần lớn Gemini) gán nhãn để làm dữ liệu huấn luyện; đã làm sạch 181.290 câu. Tập test là 1.002 bình luận của 185 video test do người gán, mỗi câu hai người, chỉ dùng để chấm.
- **Mô hình:** PhoBERT (`absa-phobert-v1.0`) là mô hình chính. Trên tập test người gán, micro-F1 nhãn chiều 2 là 0,718, so với 0,624 của TF-IDF + hồi quy logistic và 0,533 của luật từ khóa.
- **Hệ thống:** một lệnh chạy cả chuỗi từ dữ liệu thô tới dashboard 6 tab (54 phút với PhoBERT trên GTX 1660 Ti); 583 test qua. Mọi số trên dashboard là **số liệu minh họa** và kiểm định Q1–Q5 là **kết quả sơ bộ**, vì chưa kiểm sai số mô hình theo từng máy × khía cạnh.
- **Phạm vi:** mọi máy được đếm; bộ Galaxy S23 Ultra, đời trước S22 Ultra, đối thủ iPhone 14 Pro Max và Xiaomi 13 Ultra được kiểm định đầy đủ. Q3b và Q6 cắt khỏi bản nộp.
- **Demo:** [hướng dẫn demo](docs/0-chung/huong-dan-demo.md). Hiểu cả dự án, từng quyết định dựa vào đâu: [đọc hiểu dự án](docs/0-chung/huong-dan-doc-du-an.md).

Muốn biết vì sao dự án đi tới đây: đọc [báo cáo thí nghiệm](docs/0-chung/bao-cao-thi-nghiem.md), kể lại theo ngày đã làm gì, ra kết quả gì, gặp vấn đề gì. Ai đang làm gì và việc nào làm tiếp: [kế hoạch](docs/0-chung/ke-hoach.md).

## Dữ liệu đi qua những bước nào

Bảy bước, ứng với bảy thư mục trong `src/` và trong `docs/`:

```mermaid
flowchart LR
    YT[YouTube] --> C[1. Thu thập<br>src/ingest]
    C --> P[2. Tiền xử lý<br>src/processing]
    P --> M[4. Mô hình ABSA<br>src/models]
    L[3. Gán nhãn<br>LLM và người<br>src/labeling] --> M
    M --> A[5. Phân tích Q1–Q5<br>src/analysis]
    A --> DB[(6. MongoDB<br>src/storage)]
    DB --> D[7. Dashboard<br>src/serving]
```

Tiền xử lý làm sạch chữ, tách câu, gắn cờ spam và bình luận tiếng nước ngoài. Mô hình ghi ra bảng `aspect_mentions`: mỗi dòng là nhận xét của một bình luận về một khía cạnh của một máy. Bước phân tích đếm khen chê, tính khoảng tin cậy, kiểm định, rồi trả lời Q1–Q5. Cả chuỗi chạy theo lô mỗi ngày; phần chạy liên tục bằng Kafka và Spark để sau ([luồng xử lý](docs/0-chung/luong-xu-ly.md)).

## Bắt đầu

```powershell
git clone <repo> ; cd <thư mục repo>
python -m venv .venv ; .venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests -q                              # 583 test, chỉ dùng câu tự soạn; máy thiếu PyTorch hay Node.js thì vài test tự bỏ qua
```

Sau đó, tùy việc:

```powershell
python -m src.labeling.clean_llm                   # làm sạch nhãn LLM (file gộp trong git dạng zip, tự giải nén)
python -m src.models.train_data                    # kiểm nhãn sạch khớp cách chia train, validation, test
python -m src.run                                  # cả chuỗi: tiền xử lý → suy luận → Q1–Q5 → khai thác thêm (cần dữ liệu v4)
python -m src.run --den nap_db                     # thêm bước nạp MongoDB
python -m src.serving.api.app --port 8000          # dashboard ở http://localhost:8000/
```

**Nhóm làm mô hình** chỉ cần `data/labels/train_valid/train_valid.zip`: nhãn LLM sạch của mọi câu không thuộc video test, cột `phan` từ 1 tới 5 để chọn tham số bằng 5 vòng ([đặc tả mô hình mục 5](docs/4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm)).

**Dữ liệu thô** (bình luận v4) không nằm trong git vì quá lớn và có tên người viết: xin trưởng nhóm rồi đặt theo [hướng dẫn cài đặt](docs/0-chung/cai-dat.md). Các file nhãn nhóm cần dùng chung thì có sẵn trong git.

Làm việc trên nhánh riêng, mở PR vào `main`, nhờ ít nhất một người review. Dùng trợ lý AI thì AI phải theo [AGENTS.md](AGENTS.md).

## Cấu trúc thư mục

```text
config/           danh mục máy, kênh, cửa sổ thời gian (pipeline.yaml); bộ máy cho phân tích (analysis.yaml)
contracts/        định dạng dữ liệu bắt buộc (JSON Schema) của một bình luận thô và một nhận xét
data/labels/      nhãn dùng chung có trong git (zip nhãn LLM, train_valid.zip, split.json…); phần còn lại của data/ ngoài git
docs/             tài liệu, mỗi bước một thư mục (0-chung, 1-thu-thap … 7-hien-thi)
notebooks/        notebook xem dữ liệu qua từng bước
src/ingest/       1. crawler YouTube; dữ liệu thô ở src/ingest/data/ (ngoài git)
src/processing/   2. tiền xử lý
src/labeling/     3. bộ nhãn dạng code, làm sạch nhãn LLM, lấy mẫu và phiếu người gán, kiểm phiếu, đo đồng thuận
src/models/       4. chia train/test, ghép train/valid, suy luận, mô hình
src/analysis/     5. đếm, kiểm định, trả lời Q1–Q5
src/storage/      6. MongoDB
src/serving/      7. API và dashboard
src/run.py        lệnh chạy cả chuỗi
src/io_utils.py   hàm đọc, ghi file dùng chung (SHA-256, CSV, zip)
tests/            test, chỉ dùng câu tự soạn
```

## Thiết kế Cơ sở Dữ liệu MongoDB (ERD & Schema Q1–Q6)

Hệ thống lưu trữ dùng **MongoDB (`smartphone_analytics`, 9 collections)**. Xem chi tiết JSON Schema, bộ Compound Index theo ESR rule, hướng dẫn setup Docker/Compass & nạp dữ liệu tại **[docs/6-luu-tru/README.md](docs/6-luu-tru/README.md)** và báo cáo EDA + bộ truy vấn MongoDB cho Q1–Q6 tại **[docs/6-luu-tru/bao-cao-data-db-q1-q6.md](docs/6-luu-tru/bao-cao-data-db-q1-q6.md)**.

```mermaid
erDiagram
    MODELS ||--o{ VIDEOS : "model_id -> video_model"
    MODELS |o--o| MODELS : "model_id -> predecessor_id (Q4)"
    MODELS ||--o{ ASPECT_MENTIONS : "model_id -> target_model / compare_with"
    MODELS ||--o{ AGGREGATES : "model_id -> target_model"
    MODELS ||--o{ ALERTS : "model_id -> target_model"
    VIDEOS ||--o{ COMMENTS : "video_id"
    VIDEOS ||--o{ AGGREGATES : "video_id (Cluster Bootstrap)"
    COMMENTS ||--o{ ASPECT_MENTIONS : "comment_id"
    COMMENTS ||--o{ GOLD_LABELS : "comment_id"
```

| Collection | Khóa chính | Vai trò & Lưu ý thiết kế |
|---|---|---|
| `models` | `model_id` | Danh mục máy, `launch_date`, `predecessor_id` (Q4), `rivals[]` (Q3), `aliases[]`. |
| `videos` | `video_id` | Metadata video review/so sánh nguồn YouTube. |
| `comments` | `comment_id` | Bình luận tầng 2 (bỏ `author_name`), kèm `text_hash` (tự tính khi nạp) và các trường dự phòng `is_minigame`, `q6_flags`, `is_suspected_coordinated` cho **Q6** *(hiện chưa có bước nào tự động tính 3 cờ này; `load_db` mặc định `is_minigame=false`)*. |
| `aspect_mentions` | `mention_id` | Mệnh đề ABSA **đúng contract v3** (`target_model`, `aspect`, `sentiment`, `is_owner`, `compare_with`, `compare_winner`, `days_since_launch`) phục vụ **Q2 mẫu, Q3b, Q5, Q6** (lọc theo `comment_id`). |
| `aggregates` | `agg_id` | **Chỉ lưu số đếm** (`n_pos`, `n_neg`, `n_neu`, `n_cmp`, `n_total`, `n_opinionated`), giữ `video_id` để Video-cluster Bootstrap cho **Q1, Q2, Q3a, Q4**. |
| `alerts` | `alert_id` | Nhật ký cảnh báo spike tiêu cực bất thường. |
| `gold_labels` | `clause_id + annotator` | Tập chuẩn người gán (`split: test` chỉ chứa `human`). |
| `analysis_results` | `analysis_id` | Kết quả kiểm định KTC 95% + hiệu chỉnh Holm cho Q1–Q5 (`business_questions.json`). |
| `explore_results` | `explore_id` | Kết quả khai thác thêm `explore-1.0` (`kham_pha.json`) phục vụ tab Khai thác thêm. |

## Đọc gì tiếp

| Muốn | Đọc |
|---|---|
| Hiểu dự án đã đi qua những gì, vì sao | [Báo cáo thí nghiệm](docs/0-chung/bao-cao-thi-nghiem.md) |
| Biết đang làm gì, ai làm gì, quyết định nào đang chờ | [Kế hoạch](docs/0-chung/ke-hoach.md) |
| Hiểu các câu hỏi và khi nào được kết luận | [Mục tiêu](docs/0-chung/muc-tieu.md) |
| Dựng môi trường, đặt dữ liệu | [Cài đặt](docs/0-chung/cai-dat.md) |
| Tìm một file code | [Bản đồ code](docs/0-chung/ban-do-code.md) |
| Tham gia gán nhãn | [Hướng dẫn gán nhãn](docs/3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md) |
| Xem mọi tài liệu | [Mục lục](docs/README.md) |
