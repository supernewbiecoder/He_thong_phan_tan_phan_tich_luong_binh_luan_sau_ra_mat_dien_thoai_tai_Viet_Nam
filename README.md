# Phân tích bình luận sau ra mắt điện thoại tại Việt Nam

> Mục đích: Giới thiệu dự án cho người mới vào: làm gì, đang ở đâu, dữ liệu đi qua những bước nào, đọc gì tiếp và bắt đầu thế nào; cập nhật lần cuối: 2026-11-30.

Đồ án môn Khoa học dữ liệu của nhóm 11 người, đề tài "Hệ thống phân tán phân tích luồng bình luận sau ra mắt điện thoại tại Việt Nam". Đọc file này để có bức tranh chung trong vài phút. Muốn biết ai đang làm gì và việc nào làm tiếp, đọc [kế hoạch](docs/0-chung/ke-hoach.md).

## Dự án làm gì

Mỗi khi một hãng ra mắt điện thoại mới, họ muốn biết người dùng Việt Nam nghĩ gì về nó: khen gì, chê gì, so với đời trước và với máy đối thủ thì ra sao. Dự án lấy câu trả lời từ bình luận tiếng Việt dưới các video review, đập hộp, so sánh trên YouTube.

Với mỗi bình luận, nhóm cần biết ba điều: nó nói về phần nào của máy (pin, camera, giá…), khen hay chê phần đó, và đang nói về máy nào. Việc này gọi là phân tích cảm xúc theo khía cạnh, viết tắt ABSA (*aspect-based sentiment analysis*). Từ kết quả ABSA của hàng trăm nghìn bình luận, nhóm trả lời năm câu hỏi:

| | Câu hỏi |
|---|---|
| Q1 | Máy được đón nhận tốt hay dở, và thay đổi thế nào qua 4 tuần đầu? |
| Q2 | Người dùng khen gì, chê gì ở máy? |
| Q3 | So với máy đối thủ, máy mạnh, yếu ở đâu? |
| Q4 | Điểm bị chê ở đời trước, đời này đã sửa chưa? |
| Q5 | Người đã dùng máy báo lỗi gì, lỗi nào nên sửa trước? |
| Q6 | Có tài khoản ảo seeding/phối hợp không, và nó làm lệch kết quả bao nhiêu? (`GET /api/q6`) |

Mục đích, mục tiêu và chi tiết từng câu hỏi: [mục tiêu và câu hỏi](docs/0-chung/muc-tieu.md) và [báo cáo dữ liệu, DB & query Q1–Q6](docs/6-luu-tru/bao-cao-data-db-q1-q6.md).

Phạm vi: chỉ YouTube, chỉ bình luận tiếng Việt, mỗi máy xét 4 tuần đầu kể từ ngày công bố. Không xử lý hình và tiếng trong video. Không lưu tên thật người bình luận, chỉ lưu mã băm `author_hash`.

## Dự án đang ở đâu

**Dữ liệu** đã có: bản v4 gồm 473.786 bình luận, crawl từ 19/10 đến 01/11/2026, thuộc 127 dòng máy và 44 kênh YouTube ([đặc tả dữ liệu v4](docs/1-thu-thap/dac-ta-du-lieu-v4.md)).

**Bộ nhãn** đã chốt ngày 26/11. Thay vì đặt nhãn trước rồi mới đọc dữ liệu, nhóm đọc 600 bình luận ngẫu nhiên trước, rồi rút bộ nhãn từ chính những gì người dùng viết. Việc đọc này cho thấy bình luận YouTube khác hẳn các bộ dữ liệu đánh giá sản phẩm có sẵn trên mạng: khoảng một phần ba không nói gì về điện thoại (mà nói về video, người review, hoặc cãi nhau), và hơn một nửa không nhắc tới máy hay hãng nào ([báo cáo phân bố nhãn](docs/ho-so/kham-pha-nhan/bao-cao-phan-bo-nhan.md)). Bộ nhãn có 6 chiều, trong đó 11 khía cạnh: pin và sạc, màn hình, hiệu năng (gồm nóng máy), camera, thiết kế, độ bền, phần mềm, phần cứng khác (gồm loa, mic), giá, mua bán, bảo hành và sửa chữa ([đặc tả bộ nhãn](docs/3-gan-nhan/dac-ta-bo-nhan.md#8-bộ-nhãn-chốt-b8-2611)).

Vì dữ liệu có sẵn bên ngoài không giống YouTube, nhóm tự gán nhãn cho chính dữ liệu YouTube, theo hai đường:
- Gemini gán nhãn khoảng 400 nghìn bình luận. Đây là dữ liệu để huấn luyện mô hình.
- Cả nhóm tự gán tay khoảng 1.000 bình luận. Đây là "đáp án" để chấm xem Gemini và mô hình đúng tới đâu.

**Việc trước mắt** (từ 30/11) là làm xong mô hình ABSA. Phân tích bao nhiêu dòng máy thì quyết sau.

**Code** đã chạy được cả chuỗi, từ dữ liệu thô tới dashboard. Nhưng phần gán nhãn trong chuỗi hiện dùng luật từ khóa tạm thời, chưa được đo đúng sai. Vì vậy mọi con số trên dashboard lúc này là **số liệu minh họa**, chưa dùng để kết luận.

## Dữ liệu đi qua những bước nào

Bảy bước, ứng với bảy thư mục trong `docs/` và trong `src/`:

```mermaid
flowchart LR
    YT[YouTube] --> C[1. Thu thập<br>src/ingest]
    C --> P[2. Tiền xử lý<br>src/processing]
    P --> M[4. Mô hình ABSA<br>src/models]
    L[3. Gán nhãn<br>Gemini và người<br>src/labeling] --> M
    M --> A[5. Phân tích Q1–Q5<br>src/analysis]
    A --> DB[(6. MongoDB<br>src/storage)]
    DB --> D[7. Dashboard<br>src/serving]
```

Tiền xử lý làm sạch chữ, tách câu, gắn cờ spam và bình luận tiếng nước ngoài. Mô hình ghi kết quả ra bảng `aspect_mentions`: mỗi dòng là nhận xét của một bình luận về một khía cạnh của một máy. Bước phân tích đếm khen, chê, tính khoảng tin cậy và kiểm định, rồi trả lời Q1–Q5.

Cả chuỗi chạy theo lô bằng một lệnh, mỗi ngày một lần, từ gốc repo:

```powershell
python -m src.run                              # tiền xử lý → gán nhãn bằng luật tạm → Q1–Q5
python -m src.run --den nap_db                 # thêm bước nạp MongoDB cho dashboard
python -m src.serving.api.app --port 8000      # mở dashboard ở http://localhost:8000/
```

Phần chạy liên tục theo luồng (streaming bằng Kafka, Spark) để sau ([luồng xử lý](docs/0-chung/luong-xu-ly.md)).

## Thiết kế Cơ sở Dữ liệu MongoDB (ERD & Schema Q1–Q6)

Hệ thống lưu trữ dùng **MongoDB (`smartphone_analytics`, 8 collections)**. Xem chi tiết JSON Schema, bộ Compound Index theo ESR rule, hướng dẫn setup Docker/Compass & nạp dữ liệu tại **[docs/6-luu-tru/README.md](docs/6-luu-tru/README.md)** và báo cáo EDA + bộ truy vấn MongoDB cho Q1–Q6 tại **[docs/6-luu-tru/bao-cao-data-db-q1-q6.md](docs/6-luu-tru/bao-cao-data-db-q1-q6.md)**.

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
| `analysis_results` | `analysis_id` | Kết quả kiểm định CI 95% + hiệu chỉnh Holm cho Q1–Q5 (`business_questions.json`). |

## Đọc gì tiếp

| Muốn | Đọc |
|---|---|
| Biết đang làm gì, ai làm gì, việc tiếp theo | [Kế hoạch](docs/0-chung/ke-hoach.md) |
| Hiểu các câu hỏi và khi nào được kết luận | [Mục tiêu](docs/0-chung/muc-tieu.md) |
| Dựng môi trường, đặt dữ liệu | [Cài đặt](docs/0-chung/cai-dat.md) |
| Tham gia gán nhãn | [Hướng dẫn gán nhãn](docs/3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md) |
| Tìm một file code | [Bản đồ code](docs/0-chung/ban-do-code.md) |
| Xem mọi tài liệu | [Mục lục](docs/README.md) |
| Dùng trợ lý AI (Claude, ChatGPT…) trong repo | [AGENTS.md](AGENTS.md) |

## Bắt đầu làm

1. Clone repo, tạo nhánh riêng: `git checkout -b <tên>/<việc>`.
2. Dựng môi trường theo [hướng dẫn cài đặt](docs/0-chung/cai-dat.md), rồi chạy `python -m pytest tests -q` để chắc mọi thứ chạy được.
3. Xin trưởng nhóm bộ dữ liệu v4 (link: ___), đặt vào `src/ingest/data/raw/comments.jsonl`. Kiểm số dòng và SHA-256 theo [đặc tả thu thập mục 7](docs/1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu). Dữ liệu không bao giờ vào git.
4. Tìm việc của mình trong [kế hoạch](docs/0-chung/ke-hoach.md). Đọc đặc tả của phần đó trước khi sửa code.
5. Xong thì mở PR vào `main` và nhờ ít nhất một người review. Không push thẳng `main`.

## Cấu trúc thư mục

```text
config/           cấu hình: danh mục máy, kênh, cửa sổ thời gian (pipeline.yaml); bộ máy cho phân tích (analysis.yaml)
contracts/        định dạng dữ liệu bắt buộc (JSON Schema) của một bình luận thô và một nhận xét
docs/             tài liệu, mỗi bước một thư mục (0-chung, 1-thu-thap … 7-hien-thi); hồ sơ việc đã xong ở docs/ho-so/
src/ingest/       1. crawler YouTube; dữ liệu thô ở src/ingest/data/ (ngoài git)
src/processing/   2. tiền xử lý
src/labeling/     3. bộ nhãn dạng code, lấy mẫu, phiếu gán, kiểm phiếu, đo đồng thuận
src/models/       4. mô hình và bước suy luận
src/analysis/     5. đếm, kiểm định, trả lời Q1–Q5
src/storage/      6. MongoDB
src/serving/      7. API và dashboard
src/run.py        lệnh chạy cả chuỗi
notebooks/        notebook xem dữ liệu qua từng bước
tests/            test, chỉ dùng câu tự soạn, không dùng dữ liệu thật
data/             dữ liệu đã xử lý, nhãn, kết quả (ngoài git)
```

Từng file code để làm gì: [bản đồ code](docs/0-chung/ban-do-code.md).
