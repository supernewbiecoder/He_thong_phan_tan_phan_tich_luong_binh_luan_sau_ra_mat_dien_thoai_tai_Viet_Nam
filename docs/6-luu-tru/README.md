# Thiết Kế Schema MongoDB, Bộ Query Q1–Q6 & Hướng Dẫn Setup/Load Dữ Liệu

> **Database:** `smartphone_analytics` (MongoDB 7.0+)  
> **Cập nhật:** 2026-11-24 (Bổ sung schema & index cho Q6, tách `is_minigame`, tối ưu compound index theo ESR rule cho `init_db.py`, `load_db.py`, và endpoint `/api/q6` trong `src/serving/api/`).

---

## 1. Hướng Dẫn Setup MongoDB Trên Windows (Từng Bước)

Bạn có **2 cách** dựng MongoDB. Máy của bạn đã có sẵn **Docker**, nên **Cách 1** là nhanh và sạch nhất (mất ~1 phút).

### Cách 1 (Khuyên dùng): Chạy MongoDB bằng Docker
1. Mở **Docker Desktop** và đợi biểu tượng Docker báo *Running*.
2. Mở PowerShell tại thư mục gốc repo `He_thong_phan_tan_phan_tich_luong_binh_luan_sau_ra_mat_dien_thoai_tai_Viet_Nam-main` và chạy **1 trong 2 lệnh**:
   ```powershell
   # Option A: Dùng docker-compose có sẵn trong repo
   docker compose -f src/ingest/docker-compose.dev.yml up -d mongodb

   # Option B: Chạy container MongoDB 7.0 độc lập (có volume lưu dữ liệu không bị mất khi tắt máy)
   docker run -d --name smartphone-mongo -p 27017:27017 -v smartphone_mongo_data:/data/db mongo:7.0
   ```
3. Kiểm tra MongoDB đã chạy chưa:
   ```powershell
   docker ps
   ```
   Thấy container đang `Up` ở cổng `0.0.0.0:27017->27017/tcp` là thành công.

### Cách 2 (Không dùng Docker): Cài trực tiếp MongoDB Community Server
1. Tải **MongoDB Community Server** (bản `.msi` cho Windows) tại trang chủ MongoDB và bấm Next (giữ mặc định *Install MongoD as a Service*).
2. Tải thêm **MongoDB Compass** (giao diện trực quan giống DBeaver/Workbench cho MongoDB).
3. Mở MongoDB Compass → dán chuỗi kết nối:
   ```text
   mongodb://localhost:27017
   ```
   → bấm **Connect**.

---

## 2. Hiểu Luồng & Cách Load Dữ Liệu Vào MongoDB

MongoDB không cần tạo bảng SQL trước như MySQL/PostgreSQL, nhưng dự án này có **3 bước chuẩn** để đảm bảo schema sạch, có index nhanh và chống trùng dữ liệu (idempotent upsert):

```mermaid
flowchart LR
    A[1. Khởi tạo DB<br/>init_db.py] --> B[2. Nạp dữ liệu<br/>load_db.py / src.run]
    B --> C[3. Kiểm tra DB<br/>verify_db.py]
    C --> D[4. Chạy API Q1-Q6<br/>src.serving.api.app]
```

### Bước 1: Cài thư viện Python cần thiết (nếu môi trường chưa có)
```powershell
pip install -r src/storage/requirements.txt
pip install -r src/serving/requirements.txt
```

### Bước 2: Khởi tạo 8 Collection, JSON Validator và Index
Chạy tại thư mục gốc repo `He_thong_phan_tan_phan_tich_luong_binh_luan_sau_ra_mat_dien_thoai_tai_Viet_Nam-main`:
```powershell
python -m src.storage.init_db --uri mongodb://localhost:27017 --db smartphone_analytics
```
*(Nếu muốn test thử không cần bật MongoDB thật: thêm cờ `--mock`. Nếu muốn xóa sạch làm lại từ đầu: thêm `--drop`.)*

### Bước 3: Nạp dữ liệu vào MongoDB (`load_db.py`)
Có **2 cách nạp**:

**Cách A — Chạy toàn bộ pipeline rồi tự nạp vào DB:**
```powershell
python -m src.run --den nap_db
```

**Cách B — Nạp thủ công từng file đã có sẵn (phần nào có file thì truyền cờ phần đó):**
```powershell
python -m src.storage.load_db `
  --uri mongodb://localhost:27017 `
  --db smartphone_analytics `
  --models config/pipeline.yaml `
  --comments data/processed/comments.jsonl `
  --mentions data/aspect_mentions.jsonl `
  --aggregates data/aggregates/current/aggregates.jsonl `
  --analysis data/aggregates/current/business_questions.json
```

**Chuyện gì xảy ra bên trong `load_db.py`?**
| Cờ lệnh | File đầu vào | Collection đích | Xử lý tự động của `load_db.py` |
|---|---|---|---|
| `--models` | `config/pipeline.yaml` | `models` | Làm phẳng máy chính & đối thủ `rivals`, upsert theo `model_id`. |
| `--comments` | `comments.jsonl` | `comments` | Bỏ `author_name` (ẩn danh), tự tính **`text_hash` (SHA-256)** và mặc định **`is_minigame=false`** phục vụ Q6, upsert theo `comment_id`. |
| `--mentions` | `aspect_mentions.jsonl` | `aspect_mentions` | Validate từng dòng theo `contracts/aspect-mention.schema.json` (v3); sai 1 dòng dừng ngay không ghi bẩn. |
| `--aggregates` | `aggregates.jsonl` | `aggregates` | Cấm tuyệt đối trường `%`; tự tính `n_total` và **`n_opinionated = n_pos + n_neg`**, upsert theo `agg_id`. |
| `--analysis` | `business_questions.json` | `analysis_results` | Lưu kết quả thống kê CI 95% + kiểm định Holm cho Q1–Q5 kèm SHA-256 file nguồn. |

> **Lưu ý về file CSV tập train (`toan_bo_merged_labelled_train.csv`):**
> File CSV này là dữ liệu **huấn luyện mô hình ML** (dạng bảng phẳng 17 cột phiếu gán nhãn), **KHÔNG nạp thẳng** vào `aspect_mentions` vì chưa có metadata `published_at`, `author_hash`, `days_since_launch`. Thay vào đó, mô hình ML học từ tập CSV này, sau đó chạy inference trên `comments.jsonl` để sinh ra `aspect_mentions.jsonl` (đúng contract v3) và `aggregates.jsonl` rồi nạp bằng `load_db.py`.

### Bước 4: Kiểm tra DB & Chạy API test Q1–Q6
```powershell
# 1. Kiểm tra toàn vẹn DB (đủ collection, index, aggregates không có %, mention đúng contract)
python -m src.storage.verify_db --uri mongodb://localhost:27017 --db smartphone_analytics

# 2. Bật FastAPI Server đọc từ MongoDB
python -m src.serving.api.app --port 8000
```
Mở trình duyệt vào `http://localhost:8000/api/docs` để test trực tiếp các endpoint:
- `GET /api/launch?model=s23u` → **Q1, Q2, Q5**
- `GET /api/compare?model=s23u` → **Q3a, Q3b, Q4**
- `GET /api/q6?model=s23u` → **Q6 (3 tín hiệu phối hợp + độ nhạy Net Sentiment)**
- `GET /api/overview` & `GET /api/system` → Tổng quan dữ liệu & trạng thái DB

---

## 3. Thiết Kế Schema Đầy Đủ (8 Collections & Bộ Index Chuẩn)

### 3.1. Sơ đồ quan hệ (Logical ERD)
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

### 3.2. Chi tiết Schema & Index từng Collection

#### 1. `models` (Danh mục máy)
- **Khóa chính:** `model_id` (unique) — vd: `"s26u"`, `"ip17prm"`.
- **Trường chính:** `model_id`, `title`, `brand`, `segment`, `launch_date` (`YYYY-MM-DD`), `predecessor_id` (cho Q4), `rivals: string[]` (cho Q3), `aliases: string[]` (chuẩn hóa 2,669 biến thể `ten_may`).
- **Indexes:** `{ model_id: 1 }` (unique), `{ brand: 1 }`.

#### 2. `videos` (Metadata video nguồn)
- **Khóa chính:** `video_id` (unique).
- **Trường chính:** `video_id`, `video_model`, `channel_id`, `channel_name`, `title`, `published_at`, `source`.
- **Indexes:** `{ video_id: 1 }` (unique), `{ video_model: 1, published_at: -1 }`.

#### 3. `comments` (Bình luận đã tiền xử lý tầng 2 + cờ Q6)
- **Khóa chính:** `comment_id` (unique).
- **Trường chính:**
  - Raw + Tiền xử lý: `comment_id`, `video_id`, `parent_id`, `model`, `source`, `text`, `text_clean`, `text_norm`, `like_count`, `published_at`, `is_spam`, `spam_reasons[]`, `is_vietnamese`, `clauses[]`, `pipeline_version`, `processed_at`.
  - **Trường bổ sung cho Q6 & Minigame:**
    - `author_hash`: SHA-256 ẩn danh (tuyệt đối không lưu `author_name`).
    - `text_hash` (`string`): SHA-256 của `text_norm` đã chuẩn hóa khoảng trắng (**tự tính trong `load_db.py`**).
    - `is_minigame` (`bool`): **Trường dự phòng tách khỏi `is_spam`** — *lưu ý: hiện chưa có luật nào ở tầng 2 tự tính trường này (`load_db.py` chỉ `setdefault("is_minigame", False)`).* Khi tầng 2 bổ sung luật minigame, Q6 sẽ tự động bỏ qua các bình luận `is_minigame=true`.
    - `author_channel_created_at` (`string|null`): Ngày tạo kênh nếu crawler có lấy (hiện chưa có dữ liệu).
    - `q6_flags` (`string[]`) & `is_suspected_coordinated` (`bool`): **Trường dự phòng schema — hiện chưa có bước nào trong pipeline tự ghi 2 trường này.** Endpoint `/api/q6` hiện tính trực tiếp 3 tín hiệu từ `comments` và lọc `aspect_mentions` theo `comment_id`.
- **Indexes:**
  - `{ comment_id: 1 }` (unique)
  - `{ model: 1, published_at: 1 }`
  - `{ video_id: 1, published_at: 1 }` (Q6 burst 5 phút)
  - `{ text_hash: 1, author_hash: 1 }` (Q6 trùng câu nhiều tài khoản)
  - `{ author_hash: 1, published_at: 1 }` (Q6 cross-video & hành vi tác giả)
  - `{ is_minigame: 1, is_spam: 1 }` (lọc nhiễu)

#### 4. `aspect_mentions` (Hạt nhân ABSA — Đúng Contract v3)
- **Khóa chính hiện tại (v3):** `mention_id = "<comment_id>#<clause_idx>#<aspect>"` (unique). Giữ nguyên **100% đúng `contracts/aspect-mention.schema.json` (v3, `additionalProperties: false`)**, không thêm trường ngoài contract.
- **Đề xuất tách riêng cho tương lai (v4 — chưa áp dụng trong PR này, chờ trưởng nhóm quyết định):** EDA tập train ghi nhận **995 ca đa thái độ** (`cam+-`, `pin+-`) và **28.5%** câu nhắc ≥ 2 máy cùng lúc; nếu nâng cấp contract v4 có thể cân nhắc mở rộng khóa `mention_id`.
- **Trường chính:** `mention_id`, `comment_id`, `parent_id`, `clause_idx`, `clause_text`, `source`, `video_id`, `video_model`, `target_model` (luôn dùng `target_model`, KHÔNG dùng `video_model` cho Q1–Q5 vì 74% câu nhắc máy khác video), `author_hash`, `author_is_creator`, `aspect` (14 nhãn: 11 khía cạnh + `may_chung`, `hang_nguoi_dung`, `khac`), `sentiment` (`tich_cuc`, `tieu_cuc`, `so_sanh`, `khong_danh_gia`), `confidence`, `is_owner`, `purposes[]`, `model_mention`, `target_model_source`, `defect_type` (`null` ở v3), `compare_with`, `compare_winner` (`target`/`other`/`tie`), `published_at`, `days_since_launch`, `label_source`, `model_version`, `schema_version`.
- **Compound Indexes (đặt `model_version` đứng đầu theo ESR rule):**
  - `{ mention_id: 1 }` (unique)
  - `{ model_version: 1, target_model: 1, aspect: 1, days_since_launch: 1 }` (Q2 mẫu trích dẫn)
  - `{ model_version: 1, target_model: 1, is_owner: 1, sentiment: 1, days_since_launch: 1 }` (Q5 — thay index `defect_type` cũ vốn luôn `null`)
  - `{ model_version: 1, compare_with: 1, target_model: 1 }` (Q3b đối đầu 2 chiều)
  - `{ model_version: 1, author_hash: 1, published_at: 1 }` (Q6 & sensitivity 1-người-1-phiếu)
  - `{ comment_id: 1 }`

#### 5. `aggregates` (Số đếm tổng hợp — CHỈ LƯU SỐ ĐẾM, CẤM LƯU %)
- **Khóa chính:** `agg_id = "agg_" + sha256([target_model, aspect, week_since_launch, video_id, source, model_version])` (unique).
- **Trường chính:** `target_model`, `aspect`, `week_since_launch` (`1..4`), `video_id` (giữ lại để **bootstrap theo video**), `source`, `model_version`, `n_pos`, `n_neg`, `n_neu`, `n_cmp`, `n_total`, `n_opinionated` (`n_pos + n_neg`), `updated_at`.
- **Indexes:**
  - `{ agg_id: 1 }` (unique)
  - `{ model_version: 1, target_model: 1, week_since_launch: 1, aspect: 1 }` (Q1, Q2, Q3a, Q4)

#### 6. `alerts`, `gold_labels`, `analysis_results`
- `alerts`: lưu cảnh báo spike tiêu cực (`alert_id`, `target_model`, `aspect`, `severity`, `sample_mention_ids[]`, `created_at`).
- `gold_labels`: tập chuẩn người gán (`clause_id` + `annotator` unique, `split: "train"|"test"` chia theo `video_id`, tập `test` chỉ chứa `label_source: "human"`).
- `analysis_results`: kết quả kiểm định thống kê Q1–Q5 (`analysis_id = "<target_model>|<model_version>"`, `result`, `source_sha256`, `loaded_at`).

---

## 4. Tóm Tắt Ánh Xạ Query Q1–Q6

| Câu hỏi | Collection nguồn | API Endpoint | Ghi chú kỹ thuật bắt buộc |
|---|---|---|---|
| **Q1** (Đón nhận 4 tuần) | `aggregates` | `GET /api/launch` | Lọc `week_since_launch: 1..4`; `Net = (n_pos - n_neg) / n_opinionated * 100`; đánh dấu `low_data` nếu `n_opinionated < 30`. |
| **Q2** (Ưu/nhược 11 khía cạnh) | `aggregates` + `aspect_mentions` | `GET /api/launch` | Chỉ lấy 11 khía cạnh cốt lõi (bỏ `may_chung`, `hang_nguoi_dung`, `khac`); trích mẫu khen/chê có `confidence` cao và `author_is_creator != true`. |
| **Q3a** (Ma trận 4 máy) | `aggregates` | `GET /api/compare` | Group theo `(aspect, target_model)` cho `{X, P, R1, R2}`. |
| **Q3b** (So sánh trực tiếp) | `aspect_mentions` | `GET /api/compare` | Lọc `$or` cả 2 chiều `(target=X, compare_with=R)` và `(target=R, compare_with=X)`, đảo chiều `compare_winner` khi viết từ phía `R`. |
| **Q4** (Đời trước P → X) | `models` + `aggregates` | `GET /api/compare` | Tra `models.predecessor_id`; so `% chê = n_neg / n_opinionated * 100` giữa `P` và `X`. |
| **Q5** (Lỗi từ người đã dùng) | `aspect_mentions` | `GET /api/launch` | Lọc `is_owner: true`, `sentiment: "tieu_cuc"`, chia tuần 1–2 vs 3–4 để phân hạng `P1 / P2 / P3`. |
| **Q6** (Seeding & Độ nhạy) | `comments` + `aspect_mentions` | `GET /api/q6` | Loại câu `< 20` ký tự và bỏ qua `is_minigame: true` *(nếu đã được gán ở tầng 2 — hiện chưa có luật tự tính)*; gom 3 tín hiệu (trùng `text_hash` ≥ 3 tác giả, 1 tác giả dán ≥ 3 video, burst ≥ 15 cmt/5 phút), lọc `aspect_mentions` theo `comment_id` để đo độ nhạy `with_q6` vs `without_q6`. Cần duyệt tay các cụm bị gắn cờ để tách minigame khỏi seeding. |

*(Chi tiết toàn bộ MongoDB Aggregation Pipelines chạy trực tiếp trong `mongosh` / Compass và báo cáo EDA dữ liệu xem tại [`bao-cao-data-db-q1-q6.md`](bao-cao-data-db-q1-q6.md)).*
