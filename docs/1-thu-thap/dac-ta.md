# Đặc tả thu thập dữ liệu (crawler YouTube) và dữ liệu v4

> Mục đích: Quy định crawler lấy video nào, bình luận nào, ghi trường gì, lưu ở đâu; mô tả bản dữ liệu v4 đang dùng (file, trường, phiên bản) và những điều phải nhớ khi đọc nó; cập nhật lần cuối: 2026-11-28.

Mọi phân tích của dự án bắt đầu từ bình luận YouTube do crawler trong `src/ingest/crawler/` cào về. File này là luật crawler phải theo, và là bản mô tả bộ dữ liệu v4 mà cả nhóm đang dùng. Cách chạy lệnh nằm ở [hướng dẫn thu thập](huong-dan.md); định dạng từng trường nằm ở contract [comment-event](../../contracts/comment-event.schema.json). Số liệu kiểm cấu trúc dữ liệu (trùng, rỗng, theo máy, theo kênh…) nằm ở [báo cáo kiểm tra dữ liệu](bao-cao-kiem-tra-du-lieu.md).

Các tham số (`window_weeks`, `video_window_before_days`, danh sách máy, kênh, hạn mức) đều nằm trong [config/pipeline.yaml](../../config/pipeline.yaml). Đặc tả này chỉ nêu tên tham số, không chép giá trị.

## 1. Nguồn

- Chỉ YouTube, qua YouTube Data API v3. Nguồn khác là Công việc 15.
- Chỉ các kênh khai ở mục `channels` của config, có `enabled: true`.
- Mỗi kênh có thể ghi `owner`. Máy crawl có `CRAWLER_WORKER` (trong `.env`) bằng `owner` thì mới quét kênh đó; kênh không ghi `owner` thuộc `workers.default_owner`. Cách chia hai máy: [hướng dẫn mục 9](huong-dan.md#9-chia-việc-cho-hai-máy).
- **Không dùng tìm kiếm YouTube** (`search.list`, 100 đơn vị hạn mức mỗi lần) để tìm video. Tìm kiếm chỉ dùng để gợi ý kênh (`find-channels`, `resolve-names`).

## 2. Chọn video

Crawler quét danh sách video đã đăng (playlist `uploads`) của từng kênh và lưu **mọi** video quét được vào bảng `uploads` của `state.db`. Một video được chọn khi thỏa cả 3 điều kiện:

1. **Tiêu đề chứa một tên gọi** ở `aliases` của máy (không có `aliases` thì dùng `title` và mã máy). So sánh sau khi bỏ dấu, chữ thường, theo kiểu chứa chuỗi con.
2. **Tiêu đề không chứa** cụm nào ở `exclude` của máy đó.
3. **Ngày đăng video** nằm trong khoảng từ `launch_date − video_window_before_days` ngày tới `launch_date + window_weeks` tuần của máy.

Khớp nhiều máy thì `model` là các mã máy xếp A–Z nối bằng `|` (vd `ip15prm|s24u`). Máy không có `launch_date` thì quét video 365 ngày gần nhất; config phải điền đủ để tránh trường hợp này. `video_type` (`review`, `unbox`, `compare`, `long_term`) đoán từ tiêu đề, **chỉ để thống kê**, không dùng làm nhãn. `launch_date` là ngày công bố đầu tiên (toàn cầu, hay Trung Quốc với máy ra mắt ở đó trước), không phải ngày bán ở Việt Nam.

## 3. Chọn bình luận

- Lấy bình luận gốc và **toàn bộ reply** của video được chọn; reply mang `parent_id` và `parent_text` của bình luận gốc.
- Chỉ giữ bình luận đăng từ `launch_date` tới `launch_date + window_weeks` tuần của máy (video nhiều máy thì lấy hợp các khoảng). Khoảng này **bắt đầu từ ngày ra mắt**: không có bình luận nào trước `launch_date`, nên không so trước và sau ra mắt được (quyết định 1 trong [kế hoạch](../0-chung/ke-hoach.md#3-quyết-định)).
- Mỗi `comment_id` chỉ ghi một lần (bảng `seen`). Video tắt bình luận bị bỏ.
- `like_count`, `reply_count` là ảnh chụp lúc lấy (`fetched_at`), không cập nhật lại.

## 4. Trường ghi ra và quyền riêng tư

Mỗi bình luận ghi đúng các trường của [contracts/comment-event.schema.json](../../contracts/comment-event.schema.json), hiện là **schema 3**. Danh sách trường trong code ở `crawler/schema.py`. Đổi trường thì đổi cả hai chỗ, tăng `schema_version` và báo cả nhóm.

### 4.1 Một bình luận (`comments.jsonl`, 21 trường)

| Trường | Nghĩa | Lưu ý khi phân tích |
|---|---|---|
| `comment_id` | Mã bình luận | Không trùng |
| `video_id` | Video chứa bình luận | Nối với `videos.jsonl` |
| `parent_id`, `parent_text` | Mã và nội dung bình luận gốc, chỉ có ở reply | "Đúng rồi" chỉ hiểu được khi đọc kèm bình luận cha |
| `model` | Mã máy **của video**; video nhiều máy nối bằng `\|` | **Không phải máy được nhắc trong bình luận** (mục 8) |
| `source` | Nguồn | Hiện luôn là `youtube` |
| `text` | Nội dung chữ | Chưa làm sạch: còn ký tự vô hình, HTML entity, khoảng trắng thừa |
| `text_norm` | Crawler để rỗng | Tầng 2 điền |
| `author_hash` | SHA-256(`AUTHOR_SALT` + mã kênh người viết) | Gộp theo người viết. Cả nhóm dùng chung một salt; đổi salt thì không gộp được giữa các lần crawl |
| `published_at` | Thời điểm đăng, UTC | Giờ Việt Nam là UTC+7 |
| `like_count`, `reply_count` | Số like, tổng số reply theo YouTube lúc lấy | `reply_count` có thể lớn hơn số reply lấy được, vì reply ngoài cửa sổ bị bỏ |
| `fetched_at`, `ingested_at` | Lúc API trả số liệu; lúc ghi vào file | |
| `schema_version` | Phiên bản định dạng | `3` |
| `author_name` | Tên hiển thị người viết | **Dữ liệu cá nhân**. Chờ quyết định 3 (bỏ khỏi file chia sẻ hay không) |
| `author_channel_created_at`, `author_video_count`, `author_subscriber_count` | Ngày tạo kênh, số video, số người đăng ký của người viết | Dùng cho Q6 (tài khoản tạo sát ngày ra mắt) |
| `author_is_creator` | `true` nếu người viết là chủ kênh của video | Chủ kênh trả lời khán giả, không phải ý kiến người dùng |
| `author_fetched_at` | Lúc lấy các trường `author_*` | Chính sách YouTube: làm mới hay xóa sau 30 ngày |

### 4.2 Một video (`videos.jsonl`, 13 trường)

`video_id`, `channel_id`, `channel_title`, `title`, `published_at`, `model`, `video_type`, `source`, `view_count`, `like_count`, `comment_count`, `fetched_at`, `schema_version`. Mỗi lần chụp số liệu là một dòng, nên một video có thể có nhiều dòng: dùng dòng có `fetched_at` mới nhất.

### 4.3 Danh mục máy (`models.json`)

Do lệnh `models` của crawler sinh từ `config/pipeline.yaml`: 63 nhóm (máy chính và đối thủ), 139 máy. Mỗi máy có mã (`name`), `title`, `aliases`, `exclude`, `launch_date`, `window_start` (00:00 giờ Việt Nam ngày ra mắt, ghi theo UTC) và `window_end` (4 tuần sau đó).

### 4.4 Quyền riêng tư

- Mã kênh và tên thật của người viết **chỉ** nằm trong `state.db` (bảng `comment_authors`, `authors`), không chia sẻ ra ngoài máy crawl.
- `author_name` hiện vẫn nằm trong dữ liệu chia sẻ: không in ra báo cáo, không đưa vào phiếu gán nhãn, không commit output notebook có trường này.
- Chính sách YouTube API: dữ liệu lấy qua API phải làm mới hay xóa sau 30 ngày. Kết thúc đồ án thì xóa các bản sao không cần nữa.

## 5. Hạn mức API

- Đếm đơn vị **trước** mỗi lần gọi (lỗi cũng tính), lưu trong `state.db`; ngày tính theo giờ Thái Bình Dương (giờ YouTube reset hạn mức).
- Ba lớp chặn: tổng mỗi ngày `quota.daily_limit × quota.safety_ratio`; ngân sách mỗi lần chạy `discover.run_budget_units`, `crawl.run_budget_units`; số lần tìm kiếm mỗi ngày `quota.search_daily_cap`.
- Chính sách YouTube không cho mở nhiều project để tăng hạn mức. Dữ liệu v4 lấy bằng hai khóa ở hai project. Quyết định 8 trong [kế hoạch](../0-chung/ke-hoach.md#3-quyết-định) (28/11): cào tiếp thì về một khóa; không cào thêm trước hạn nộp.

## 6. Nơi lưu

Mọi dữ liệu crawl nằm trong `src/ingest/data/` (ngoài git). Đây là **chỗ duy nhất** mọi code khác đọc dữ liệu thô:

| File | Chứa gì | Cỡ (v4) |
|---|---|---|
| `raw/comments.jsonl` | Bình luận (bố cục `output.layout: single`; `daily` thì mỗi ngày một file `comments-YYYY-MM-DD.jsonl`) | 473.786 dòng, khoảng 388 MB |
| `raw/videos.jsonl` | Ảnh chụp số liệu video | khoảng 2,2 MB |
| `models.json` | Danh mục máy và cửa sổ thời gian | khoảng 80 KB |
| `state.db` | Trạng thái crawl: kênh, mọi video của kênh, video được chọn, bình luận đã ghi, hạn mức, tài khoản người viết | Có tên thật người viết: không chia sẻ |

Muốn có dữ liệu thì xin trưởng nhóm, đặt đúng các đường dẫn trên, rồi kiểm phiên bản theo mục 7.

## 7. Phiên bản dữ liệu

Một phiên bản là số dòng cộng SHA-256 của `comments.jsonl`. Kiểm, từ gốc repo:

```bash
wc -l src/ingest/data/raw/comments.jsonl
sha256sum src/ingest/data/raw/comments.jsonl          # PowerShell: Get-FileHash src/ingest/data/raw/comments.jsonl -Algorithm SHA256
```

| Phiên bản | Số dòng | SHA-256 | Ghi chú |
|---|---|---|---|
| v1.0 (cũ) | 109.344 | `976eb7e9686b2a91459422760bfea4a11e0f2e23f050eb78eaea1e4806e68950` | schema 2 |
| **v4 (đang dùng)** | 473.786 | `722d0e1e8547566b0462ccff78b17c9ce43bac3960dc4170e6f4fa3df0652b45` | schema 3; crawl 19/10–01/11/2026 bằng đúng `config/pipeline.yaml` hiện tại |

Số dòng hay SHA-256 khác bảng trên nghĩa là đang dùng file khác bản chung của nhóm; mọi con số tính từ file đó **không** so được với số trong tài liệu. Phát hành phiên bản mới thì thêm một dòng vào bảng, kèm config đã dùng.

## 8. Điều phải nhớ khi đọc dữ liệu

1. **`model` là máy của video, không phải máy được nhắc.** Dưới video S26 Ultra, một bình luận có thể đang nói về iPhone. Máy được nhắc xác định ở bước suy luận ([đặc tả suy luận mục 5](../4-mo-hinh/dac-ta-suy-luan.md#5-máy-được-nhắc)).
2. **Cửa sổ bắt đầu từ ngày ra mắt**, không có bình luận trước đó.
3. **Dữ liệu trải từ 11/04/2014 tới 20/10/2026 và 139 máy.** Phân bố tính trên cả bộ không đại diện riêng cho một máy nào; muốn số của một máy thì lọc trước.
4. **Dữ liệu chưa lọc gì:** có spam, bình luận tiếng nước ngoài, bình luận chỉ có emoji, bình luận xin quà dưới video tặng quà.
5. **Bình luận không độc lập.** Bình luận cùng video, cùng người viết giống nhau hơn bình luận ngẫu nhiên; tính khoảng tin cậy phải rút lại theo video.
6. `like_count`, `reply_count` là ảnh chụp lúc lấy dữ liệu, không phải số cuối cùng.

## 9. Luật ↔ code

| Luật | File | Hàm, chỗ |
|---|---|---|
| Kênh và chia máy (mục 1) | `crawler/discover.py` | `resolve_channels`, `my_channel_ids` |
| Quét `uploads`, chọn video (mục 2) | `crawler/discover.py`, `crawler/models.py` | `run_discover`; `classify`, `specs` |
| Khoảng ngày video và bình luận (mục 2–3) | `crawler/models.py` | `specs` (`start`, `end`), `window` |
| Lấy bình luận, reply, chống trùng (mục 3) | `crawler/crawl.py` | `crawl_video`, `make_record` |
| Danh sách trường (mục 4) | `crawler/schema.py` | `COMMENT_FIELDS`, `VIDEO_FIELDS`, `check` |
| `author_hash`, `author_*` (mục 4) | `crawler/crawl.py`, `crawler/authors.py` | `author_hash`; `attach`, `backfill-authors` … `apply-authors` |
| Hạn mức (mục 5) | `crawler/quota.py`, `crawler/youtube.py` | `QuotaLedger` |
| Nơi lưu (mục 6) | `crawler/config.py`, `crawler/sinks.py`, `crawler/store.py` | `RAW_DIR`, `raw_path`; `Sink`; `connect` |
