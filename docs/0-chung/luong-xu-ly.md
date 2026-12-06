# Luồng xử lý dữ liệu

> Mục đích: Dữ liệu đi qua những bước nào từ YouTube tới dashboard, chạy cả chuỗi theo lô mỗi ngày bằng một lệnh thế nào, và phần chạy liên tục theo luồng (streaming) sẽ dựng ra sao khi tới lượt; cập nhật lần cuối: 2026-11-28.

Dự án chạy theo hai giai đoạn. Giai đoạn 1 chạy **theo lô**: mỗi ngày chạy lại cả chuỗi trên toàn bộ dữ liệu đã cào để có số mới; phần này đang dùng (chốt 15/11). Giai đoạn 2 chạy **theo luồng** bằng Kafka và Spark, xử lý từng bình luận gần như ngay khi nó tới; phần này để sau, khi giai đoạn 1 đã trả lời được Q1–Q5 trên nhãn thật. Hai giai đoạn dùng chung định dạng dữ liệu ([thiết kế dữ liệu](thiet-ke-du-lieu.md)) và chung code xử lý từng bình luận; giai đoạn 2 chỉ đổi cách dữ liệu chảy qua các bước.

Đơn vị phân tích là **cả bình luận** (phương án A, chốt 15/11): mô hình đọc cả bình luận, đếm theo bộ (bình luận, máy, nhãn chiều 2). Lý do ở [mục tiêu mục 4](muc-tieu.md#4-phạm-vi).

## 1. Sơ đồ

Nét liền là phần đang chạy; nét đứt là phần để sau.

```mermaid
flowchart LR
    YT[YouTube Data API] --> C[1. Thu thập<br>src/ingest]
    C --> RAW[(Bình luận thô<br>JSONL)]
    RAW --> P[2. Tiền xử lý<br>src/processing]
    P --> M[4. Suy luận ABSA<br>src/models]
    L[3. Gán nhãn<br>LLM và người<br>src/labeling] -. huấn luyện, chấm .-> M
    M --> A[5. Đếm, kiểm định Q1–Q5<br>src/analysis]
    P --> E[5. Khai thác thêm<br>src/analysis/explore_*]
    M --> E
    P --> DB[(6. MongoDB<br>src/storage)]
    M --> DB
    A --> DB
    E --> DB
    DB --> D[7. API, dashboard<br>src/serving]
    RAW -. phát lại .-> K[Kafka<br>raw_comments]
    K -. Spark Streaming .-> P
```

## 2. Giai đoạn 1: theo lô

| Bước | Làm gì | Ghi ra | Trạng thái |
|---|---|---|---|
| 1. Thu thập | Crawler cào bình luận theo lịch riêng của nó (`crawler.main run`), hay một lượt trong chuỗi bằng `--tu thu_thap` (discover rồi crawl) ([hướng dẫn](../1-thu-thap/huong-dan.md)) | `src/ingest/data/raw/comments.jsonl` | Chạy được; dữ liệu v4 |
| 2. Tiền xử lý | Làm sạch, chuẩn hóa, tách mệnh đề, gắn cờ tiếng Việt và spam | `data/processed/comments.jsonl` | Chạy được (`processing-2.0`); đã chạy trên v4 ngày 23/11 |
| 3. Suy luận | Mỗi bình luận không spam, là tiếng Việt: tìm khía cạnh, khen chê, máy được nhắc, đã dùng máy | `data/aspect_mentions.jsonl` (contract v3) | Mặc định luật từ khóa tạm thời `rule-v1.1`; chạy được bằng mô hình ABSA đã lưu (`--absa-dir`), chưa chốt mô hình |
| 4. Tổng hợp, phân tích | Đếm theo máy × khía cạnh × tuần × video; trả lời Q1–Q5 bằng khoảng tin cậy bootstrap theo video và hiệu chỉnh Holm | `data/aggregates/` | Chạy được. Q1–Q5 kiểm định cho bộ S23 Ultra chốt 28/11 (quyết định 5); mọi máy khác chỉ đếm (`--all-models`) |
| 5. Khai thác thêm | Các phép đo không huấn luyện mô hình mới, trên file tầng 2 và file nhận xét của bước suy luận ([đặc tả](../5-phan-tich/dac-ta-kham-pha.md)) | `data/kham_pha/kham_pha.json` và manifest | Chạy được (`explore-1.0`); 85 giây trên v4 ngày 28/11 (theo manifest) |
| 6. Nạp DB | Danh mục máy, bình luận (bỏ `author_name`), nhận xét, số đếm, kết quả Q1–Q5, kết quả khai thác thêm | MongoDB | Chạy được; chưa nạp bảng `videos` |
| 7. Hiển thị | API chỉ đọc và dashboard 6 tab (tab đầu trả lời câu hỏi Q1–Q6, tab cuối khai thác thêm) | Trang web | Chạy được; số dựa trên nhãn mô hình là số liệu minh họa |

Bước 2–6 chạy bằng **một lệnh**, từ gốc repo; thêm `--tu thu_thap` thì lệnh chạy cả bước 1:

```powershell
python -m src.run                              # tiền xử lý → suy luận → aggregates, Q1–Q5 → khai thác thêm
python -m src.run --tu suy_luan                # file tầng 2 đã có: chạy lại từ bước suy luận
python -m src.run --den suy_luan               # dừng trước bước phân tích
python -m src.run --absa-dir artifacts/absa/full_train/phobert   # suy luận bằng mô hình ABSA đã lưu thay luật mốc
python -m src.run --tu thu_thap --den nap_db --absa-dir artifacts/absa/full_train/phobert   # trọn vòng: crawler → … → MongoDB
python -m src.run --den nap_db                 # thêm bước nạp MongoDB (đặt MONGO_URI, MONGO_DB)
python -m src.run --tu kham_pha --den nap_db   # chỉ tính lại khai thác thêm rồi nạp DB
python -m src.serving.api.app --port 8000      # mở dashboard ở http://localhost:8000/
```

Mặc định lệnh bắt đầu từ tiền xử lý và dừng sau bước khai thác thêm, để máy không có MongoDB hay khóa YouTube API vẫn chạy được. Mỗi bước ghi đè kết quả lần trước (không cộng dồn) và ghi một manifest cạnh file ra (số dòng, SHA-256, phiên bản code): chạy lại trên cùng dữ liệu ra cùng kết quả.

Vài điều cần nhớ ở từng bước:
- **Thu thập trong chuỗi** (`--tu thu_thap`) chạy `python -m crawler.main discover` rồi `crawl` trong `src/ingest`, cần `src/ingest/.env` và tốn hạn mức API. Crawler chỉ ghi nối vào `src/ingest/data/raw/` và giữ khóa ghi, nên lệnh này dừng (không ghi chồng) khi `crawler.main run` đang chạy. Crawler lỗi thì các bước sau không chạy.
- **Tiền xử lý** tạo `text_clean`, `text_norm`, `clauses`, `is_vietnamese`, `is_spam`, `spam_reasons` ([đặc tả tầng 2](../2-tien-xu-ly/dac-ta.md)). Trường `model` của bình luận là máy **của video**, không phải máy được nhắc.
- **Suy luận** xác định máy được nhắc theo thứ tự: mệnh đề → mệnh đề trước → cả bình luận → bình luận cha → máy của video, ghi nguồn ở `target_model_source` ([đặc tả suy luận](../4-mo-hinh/dac-ta-suy-luan.md)). Chạy bằng mô hình ABSA đã lưu thì thêm `--absa-dir <thư mục mô hình>`: mention ghi `label_source = "model"` và phiên bản của mô hình, bước phân tích tự đếm theo `model_version` trong manifest của file mention. Chốt mô hình mặc định thì đổi `MODEL_VERSION`.
- **Phân tích** đọc bộ máy ở `config/analysis.yaml` ([hướng dẫn tầng 5](../5-phan-tich/huong-dan.md)). Bộ 4 máy đã bỏ ngày 20/11, nên số của bước này hiện chỉ để thử chuỗi.
- **Khai thác thêm** đọc đúng file tầng 2 và file nhận xét mà các bước trước vừa ghi, nên số luôn theo dữ liệu mới nhất của chuỗi. Bước này ghi `kham_pha.json`, `mau_duyet.json` (chỉ có `comment_id`, không nạp DB) và manifest có giờ tính, số dòng và SHA-256 của file vào. Bước phân tích lỗi thì chuỗi dừng trước bước này. Bước này lỗi thì chuỗi cũng dừng, không nạp DB; file của các bước trước vẫn còn.
- **Nạp DB** upsert theo khóa, nạp lại không sinh bản trùng. Phần khai thác thêm nạp kèm giờ tính trong manifest, nên chạy riêng `--tu nap_db` mà không tính lại thì dashboard vẫn ghi giờ tính cũ, nhìn là biết số chưa theo dữ liệu mới ([hướng dẫn tầng 6](../6-luu-tru/huong-dan.md), [hướng dẫn tầng 7](../7-hien-thi/huong-dan.md)).

**Chạy mỗi ngày.** Trên Windows đặt lịch bằng Task Scheduler, vd 7 giờ sáng (sau giờ crawler tìm video mới):

```powershell
schtasks /Create /SC DAILY /ST 07:00 /TN "chuoi-theo-lo" `
  /TR "cmd /c cd /d <gốc repo> && .venv\Scripts\python.exe -m src.run >> data\chuoi-theo-lo.log 2>&1"
```

Xem log và manifest trước khi dùng số. Số trong báo cáo chính thức phải ghi ngày chạy và SHA-256 của file vào.

## 3. Giai đoạn 2: streaming (để sau)

Chỉ làm khi giai đoạn 1 xong. Có bắt buộc hay không là quyết định 10 trong [kế hoạch](ke-hoach.md#3-quyết-định): tên đề tài có chữ "hệ thống phân tán" và "luồng". Phương án A hợp với streaming: mỗi tin nhắn Kafka là một bình luận, xử lý độc lập.

```text
replay (src/ingest) → Kafka raw_comments (khóa video_id)
   → Spark Structured Streaming: kiểm schema, bỏ trùng theo comment_id, tiền xử lý, suy luận (nạp mô hình theo model_version)
   → upsert aspect_mentions, aggregates
   → cửa sổ trượt (vd 1 giờ, bước 10 phút) trên số lời chê theo (máy, khía cạnh)
   → vượt mức nền → Kafka alerts → collection alerts
```

Ba điều kiện phải giữ:
1. **LLM không nằm trên đường chạy liên tục.** LLM chỉ gán nhãn offline; luồng dùng mô hình đã huấn luyện, khóa bằng `model_version`.
2. **Mô hình chạy theo lô nhỏ:** mỗi worker nạp mô hình một lần, suy luận cả micro-batch. Đo độ trễ và consumer lag (độ trễ giữa tin nhắn mới nhất và tin nhắn đang xử lý) ở tốc độ phát lại 1x và 10x.
3. **Thống kê không chạy trong luồng:** bootstrap, kiểm định, Holm chạy theo lô định kỳ trên `aggregates`.

Thêm vài điểm thiết kế:
- **Phát lại** dữ liệu đã cào theo `published_at` với hệ số tốc độ (`replay --speed 10`), bỏ like, reply "của tương lai" bằng `--strip-stats`.
- **Chạy lại không sinh bản trùng:** mọi chỗ ghi đều upsert theo `comment_id`, `mention_id` hay khóa aggregate. Bình luận bị sửa thì xóa mọi nhận xét của `comment_id` đó rồi ghi lại.
- **Cảnh báo:** ngưỡng tham khảo là tỉ lệ chê trong cửa sổ vượt trung bình cộng 2 độ lệch chuẩn của 24 giờ trước; phải hiệu chỉnh trên dữ liệu thật và chỉ áp dụng khi cửa sổ đủ số nhận xét.
- **Chịu lỗi:** topic Kafka đặt hệ số nhân bản 2–3 để một broker chết thì luồng chỉ khựng vài giây; Spark thêm worker khi consumer lag tăng. Kịch bản demo sự cố viết khi dựng xong cụm.
- **Cờ Q6** (cùng câu từ nhiều tài khoản, đăng dồn) cần cửa sổ trên nhiều bình luận, có thể tới sau khi bình luận đã được tính: lọc lúc truy vấn, không lọc lúc ghi.

Hạ tầng hiện có: Kafka một node và MongoDB để thử trên máy (`src/ingest/docker-compose.dev.yml`). Cụm nhiều broker và Spark **chưa dựng**.
