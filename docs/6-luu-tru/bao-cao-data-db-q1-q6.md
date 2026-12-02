# Báo Cáo Tóm Tắt Dữ Liệu, Thiết Kế Database & Bộ Query Q1–Q6 (Agent Handoff)

> **Mục đích tài liệu:** Bản tóm tắt đầy đủ bối cảnh dữ liệu, các lỗ hổng/chú ý trong thiết kế MongoDB và bộ truy vấn chuẩn cho **Q1–Q6**, dùng để chuyển giao trực tiếp cho Agent khác (Backend / Data Engineer / ML Engineer).
> **Dự án:** Hệ thống phân tán phân tích luồng bình luận sau ra mắt điện thoại tại Việt Nam (`smartphone_analytics` — MongoDB).
> **Nguồn đối chiếu:** `eda_train.ipynb`, `eda_va_feasibility_q1_q6.md`, `docs/0-chung/muc-tieu.md`, `docs/0-chung/thiet-ke-du-lieu.md`, `docs/6-luu-tru/dac-ta.md`, `contracts/aspect-mention.schema.json`, `src/storage/init_db.py`, `src/storage/load_db.py`, `src/serving/api/store.py`.

---

## 1. Tóm Tắt Dữ Liệu Hiện Có

### 1.1. Tập Train (LLM-labelled) — `phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv`
- **Quy mô:** **136,473 dòng × 17 cột** (`comment_id` duy nhất 100%, 0 trùng lặp), trải phủ **1,314 video** và **121 dòng máy (`may_video`)**.
- **Bản chất nhãn:** **100% do LLM gán nhãn** (Silver labels): `gemini-3.5-flash-lite` (49.0%), các lô LLM lưu dưới mã thành viên `n01/n03/n05/n06` (35.1%), `gemini-4-hydrogen` lô `n02` (8.9% — đánh dấu `chua_chac` tới 13.39%), `gemini-2.5-flash` (6.4%), `claude-sonnet-5-5` (0.7%).
- **Đặc trưng văn bản & hội thoại:**
  - **Reply chiếm 39.46%** (`53,857` dòng có `la_reply = 'co'`, `53,817` dòng có `binh_luan_cha`).
  - **5.50%** bình luận ngắn `≤ 2 từ` (`7,510` dòng); **5,115 dòng** trùng văn bản ngắn (emoji, `"ok"`, `"Chuẩn"`, `"Cmt đầu"`).
  - Độ dài `(child + parent)`: median = 16 từ, p99 = **128 từ**, p99.9 = **220 từ** → `max_length = 256` token là tối ưu.
- **Phân bố 6 chiều nhãn & Mất cân bằng lớp (Class Imbalance):**
  - `tieng_viet`: 98.1% `co` vs 1.9% `khong` (~51:1).
  - `lien_quan` (Chiều 1): `dien_thoai (D)` **61.6%**, `khong_lien_quan (L)` chỉ **1.6%** (~38.7:1).
  - `da_dung` (Chiều 5): 92.0% `khong_ro` vs **8.0% `co`** (~11.5:1).
  - `may_nhac` (Chiều 6): `khong_nhac` 56.8%, `goi_ten_may` 23.9%, `chi_hang` 19.3%.
  - `muc_dich` (Chiều 3 — Multi-label, 13 nhãn): **33.4%** có ≥ 2 nhãn; lệch **102:1** (`danh_gia` 47.3% vs `quang_cao` 0.46% = 632 dòng, `bao_loi` 0.85% = 1,154 dòng).
  - `noi_ve_thai_do` (Chiều 2 × Chiều 4 — ABSA):
    - Nhóm dày (>10k mentions): `may_chung`, `thiet_ke`, `hieu_nang`, `gia`, `mua_ban`, `camera`.
    - Nhóm hiếm (long-tail): `do_ben` (~3k), `bao_hanh_sua_chua` (~718), `khac` (~148).
    - Thái độ: `tich_cuc` (~34%), `khong_danh_gia` (~33%), `tieu_cuc` (~27%), **`so_sanh` (~6.1%)**.
    - **Đa thái độ trên cùng 1 khía cạnh (`cam+-`, `pin+-`):** **995 lượt mention**.
  - `ten_may`: **2,669 giá trị duy nhất** (long-tail, nhiều biến thể viết tắt/gõ sai → không dùng closed-set classification, phải chuẩn hóa qua `models.aliases` / entity linking).
- **Lỗi dữ liệu BẮT BUỘC phải clean trước khi train/nạp DB:**
  - `113` dòng rỗng `binh_luan`; `85` dòng lỗi công thức Excel `#ERROR!` trong `noi_ve_thai_do`.
  - `1,094` dòng chứa `@?` trong `noi_ve_thai_do` (nếu dùng parser cũ sẽ mất oan `1,793` dòng `D`; cần strip `@?` để cứu `1,593` mentions).
  - `795` dòng lệch luật chéo (`231` dòng `D` nhưng trống `noi_ve_thai_do`; `564` dòng khác `D` nhưng có `noi_ve_thai_do`).
  - Sai mã đơn nhãn: `tieng_viet` (`k` → `khong`: 47 dòng), `may_nhac` (tên máy lọt vào: 3 dòng), `lien_quan`/`da_dung` (7–15 dòng NaN/gõ nhầm).

### 1.2. Tập Kiểm Chứng Người Gán (Human Consensus) — `eda_va_feasibility_q1_q6.md`
- **Quy mô:** **603 bình luận duy nhất** (7 thành viên, 442 video, 88 `may_video`).
- **3 Insight sống còn ảnh hưởng trực tiếp tới Thiết kế DB & Query Q1–Q6:**
  1. **Nhiễu & Bẫy URL Minigame:** **45.6%** là nhiễu (`N/B/L/X`). **Minigame chiếm 16.6%**, lớn gấp **4× spam thật (`qc` = 4.0%)**. Trong 111 bình luận có URL, **79.3% là link Facebook minigame**, chỉ 17.1% là quảng cáo → **BẮT BUỘC tách cờ `is_minigame` khỏi `is_spam`**, nếu không Q6 sẽ bắt nhầm toàn bộ minigame thành bot seeding.
  2. **Bẫy gán mặc định `target_model = may_video`:** Trong các bình luận gọi tên máy cụ thể, **74.0% nhắc tới máy KHÁC `may_video`** và **28.5% nhắc ≥ 2 máy trong cùng 1 bình luận** → mọi thống kê Q1–Q5 bắt buộc group theo `target_model` (tách biệt với `video_model`) và lưu `target_model_source`.
  3. **Mật độ dữ liệu cực thưa cho Q3b & Q5:**
     - Q3b (so sánh trực tiếp có cặp `@a>b`): chỉ chiếm **~2.5%** tổng mẫu.
     - Q5 (người đã dùng `da_dung = co` + `bao_loi`): chỉ **0.66%** (4/603); nếu mở rộng sang `is_owner = true` + `sentiment = tieu_cuc` tăng lên **2.65%** (gấp 4×).

---

## 2. Đánh Giá & Các Chú Ý Quan Trọng Trong Thiết Kế Database (MongoDB)

Hệ thống hiện có **8 collections** trong DB `smartphone_analytics`: `models`, `videos`, `comments`, `aspect_mentions`, `aggregates`, `alerts`, `gold_labels`, `analysis_results`.

### 2.1. Các Điểm Đang Tốt (Giữ Nguyên)
- **Nguyên tắc lưu số đếm (Additive Counts) ở `aggregates`:** Chỉ lưu `n_pos`, `n_neg`, `n_neu`, `n_cmp`, `n_total`, `n_opinionated` — **tuyệt đối không lưu %** để cộng gộp chính xác theo mọi chiều và tính `% khen = n_pos / (n_pos + n_neg)`, `Net = (n_pos - n_neg) / (n_pos + n_neg) * 100` ở tầng truy vấn.
- **Giữ `video_id` trong khóa `aggregates`:** Cho phép thực hiện **Video-level Cluster Bootstrap** để tính khoảng tin cậy 95% đúng thống kê (vì các bình luận cùng video không độc lập).
- **Idempotent Upsert:** Dùng khóa định danh tất định (`comment_id`, `mention_id`, `agg_id`, `analysis_id`) với `UpdateOne(..., upsert=True)` để replay pipeline an toàn.
- **Ẩn danh hóa:** Loại bỏ `author_name` khi nạp DB (`COMMENT_FIELDS_DROPPED`), chỉ dùng `author_hash` (SHA-256).

### 2.2. Các Lỗ Hổng / Xung Đột Thiết Kế CẦN SỬA NGAY

| # | Vấn đề phát hiện trong code hiện tại | Tác động thực tế | Cách khắc phục khuyến nghị |
|---|---|---|---|
| **1** | **Khóa `mention_id` bị đụng độ trong 3 kịch bản thật:**<br>Hiện tại `mention_id = <comment_id>#<clause_idx>#<aspect>` (không có `target_model`, `sentiment`, `model_version`). | - **995 ca đa thái độ** (`cam+-` cùng bình luận) không lưu được cả 2 dòng `tich_cuc` & `tieu_cuc` nếu cùng mệnh đề.<br>- **28.5% câu gọi ≥ 2 máy** nhắc cùng 1 khía cạnh cho 2 máy trong 1 mệnh đề sẽ đụng khóa.<br>- Không thể lưu song song 2 `model_version` (vd `rule-v1.1` vs `phobert-v1`) trong `aspect_mentions`. | Đổi khóa `mention_id` lên **schema v4**:<br>`<model_version>#<comment_id>#<clause_idx>#<target_model_or_null>#<aspect>#<sentiment>`<br>(Hoặc ít nhất thêm `target_model` + `sentiment` vào `mention_id` và giữ unique index `(model_version, mention_id)`). |
| **2** | **Lệch Compound Index giữa `init_db.py` và Query thật ở `store.py`:**<br>- `init_db.py` tạo `idx_mentions_owner_defect` trên `(target_model, is_owner, defect_type)` trong khi v3 `defect_type` **luôn `null`**!<br>- Mọi query `aspect_mentions` trong `store.py` đều filter `model_version` + `author_is_creator` + `days_since_launch`, nhưng index trong `init_db.py` không có `model_version` đứng đầu. | Collection scan khi dữ liệu đạt ~473k bình luận (~1M+ mentions); index Q5 hiện tại vô dụng vì `defect_type` toàn `null`. | Cập nhật bộ index trong `init_db.py` (ESR rule: Equality → Sort → Range):<br>- `aspect_mentions`:<br>  1. `(model_version, target_model, aspect, author_is_creator, days_since_launch)` (Q2 samples)<br>  2. `(model_version, target_model, is_owner, sentiment, author_is_creator, days_since_launch)` (Q5)<br>  3. `(model_version, compare_with, target_model, days_since_launch)` (Q3b)<br>  4. `(model_version, author_hash, published_at)` (Q6 & sensitivity 1-user-1-vote)<br>- `aggregates`:<br>  `(model_version, target_model, week_since_launch, aspect)` |
| **3** | **Thiếu hoàn toàn Schema & Index phục vụ Q6 (Seeding / Phối hợp) và phân tách Minigame:**<br>`comments` chỉ có `is_spam` và `spam_reasons`, chưa có `is_minigame`, `text_hash`, `q6_flags`, `is_suspected_coordinated`. | Không thể chạy Q6 trên DB; nếu gộp minigame vào spam/seeding sẽ làm sai lệch nghiêm trọng kết quả (79.3% URL là minigame). | Bổ sung vào `comments`:<br>- `is_minigame: bool` (tách khỏi `is_spam`)<br>- `text_hash: string` (SHA-256 của `text_norm` đã chuẩn hóa khoảng trắng)<br>- `author_channel_created_at: datetime\|null` (nếu crawler lấy được)<br>- `q6_flags: string[]` (`["dup_text", "burst", "cross_video", "new_account"]`)<br>- `is_suspected_coordinated: bool`<br>Thêm index trên `comments`: `(text_hash, author_hash)`, `(video_id, published_at)`, `(author_hash, published_at)`, `(is_minigame, is_spam)`.<br>Đồng bộ cờ `is_suspected_coordinated` và `is_minigame` sang `aspect_mentions` (hoặc thêm vào khóa `aggregates` nếu muốn bật/tắt lọc Q6 tức thời trên Dashboard). |
| **4** | **Lệch tên trường giữa Docs, `init_db.py` và `load_db.py`:**<br>- `videos`: `init_db.py` khai báo `video_model`, còn `dac-ta.md` và ERD ghi `model`.<br>- `aggregates`: `thiet-ke-du-lieu.md` định nghĩa `n_opinionated`, nhưng `load_db.py` (`check_aggregate`) chỉ tự tính `n_total`, **quên tính `n_opinionated = n_pos + n_neg`**.<br>- Kiểu thời gian `published_at` đang lưu dạng ISO `string` thay vì BSON `Date`. | Lỗi query khi filter `videos.model` vs `videos.video_model`; `n_opinionated` có thể thiếu nếu upstream không điền; range query thời gian (`$gte`/`$lt`) trên ISO string phụ thuộc chặt vào format UTC chuẩn `Z`. | - Thống nhất `videos.video_model` (hoặc `model`) ở cả docs + validator + loader.<br>- Bổ sung `row["n_opinionated"] = row["n_pos"] + row["n_neg"]` trong `load_db.py`.<br>- Chuẩn hóa `published_at` thành BSON `Date` (hoặc đảm bảo 100% UTC ISO-8601 có `Z` nếu giữ string). |
| **5** | **Nút thắt hiệu năng ở `store.py` (`_comment_stats`):**<br>Hiện đang `db.comments.find({})` kéo toàn bộ collection về Python loop để đếm theo giờ/tháng/hãng. | Với 473,786 bình luận bản v4, mỗi lần hết cache sẽ gây nghẽn RAM & CPU phía API. | Chuyển `_comment_stats()` sang MongoDB `$facet` Aggregation Pipeline chạy phía DB (hoặc pre-compute vào collection `system_stats` khi chạy `load_db.py`). |
| **6** | **Kiểm soát Độ nhạy (Sensitivity Analysis — `muc-tieu.md` mục 6):**<br>Yêu cầu chạy lại Q1–Q5 khi: (1) bỏ video/kênh lớn nhất, (2) mỗi `author_hash` chỉ 1 phiếu, (3) bỏ reply (`parent_id != null`), (4) bỏ video tặng quà/minigame, (5) bỏ bình luận dính cờ Q6. | Collection `aggregates` hiện tại đã mất thông tin `author_hash`, `parent_id`, `is_suspected_coordinated` nên **chỉ trả lời được sensitivity theo `video_id`**, không chạy được sensitivity theo `author_hash` / `parent_id` / Q6 từ `aggregates`. | Các phép sensitivity cấp tác giả / reply / Q6 **bắt buộc query trực tiếp trên `aspect_mentions`** (và đảm bảo `aspect_mentions` có sẵn `parent_id`, `author_hash`, `is_suspected_coordinated`, `target_model_source`). |

---

## 3. Bộ Query Chuẩn MongoDB Cho Q1–Q6

> **Quy ước chung áp dụng cho mọi query:**
> - Tham số đầu vào: `MODEL_VERSION` (vd `"phobert-v1"`), `TARGET_X` (vd `"s26u"`), `PREDECESSOR_P` (vd `"s25u"`), `MODELS_4 = [X, P, R1, R2]`, `WINDOW_WEEKS = 4` (`days_since_launch` trong `[0, 28)`), `MIN_OPINIONATED = 30`.
> - **11 khía cạnh chính (`CORE_ASPECTS`):** `["pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke", "do_ben", "phan_mem", "phan_cung_khac", "gia", "mua_ban", "bao_hanh_sua_chua"]` (loại `may_chung`, `hang_nguoi_dung`, `khac` khi phân tích Q2–Q5 theo 11 khía cạnh).
> - Mọi query trên `aspect_mentions` đều lọc: `author_is_creator: { $ne: true }`, `days_since_launch: { $gte: 0, $lt: 28 }`.

### Q1. X được đón nhận tốt hay dở? (Net Sentiment theo tuần 1–4, so sánh 4 máy)
**Nguồn:** `aggregates` (nhóm theo `target_model`, `week_since_launch`; giữ nguyên `video_id` nếu cần lấy dữ liệu thô cho bootstrap).

```javascript
// Q1: Net sentiment theo (máy, tuần 1..4), gộp mọi khía cạnh
db.aggregates.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: { $in: ["s26u", "s25u", "ip17prm", "xiaomi17u"] },
      week_since_launch: { $gte: 1, $lte: 4 }
    }
  },
  {
    $group: {
      _id: { target_model: "$target_model", week: "$week_since_launch" },
      n_pos: { $sum: "$n_pos" },
      n_neg: { $sum: "$n_neg" },
      n_neu: { $sum: "$n_neu" },
      n_cmp: { $sum: { $ifNull: ["$n_cmp", 0] } },
      n_videos: { $addToSet: "$video_id" }
    }
  },
  {
    $addFields: {
      n_opinionated: { $add: ["$n_pos", "$n_neg"] },
      n_total: { $add: ["$n_pos", "$n_neg", "$n_neu", "$n_cmp"] },
      video_count: { $size: "$n_videos" }
    }
  },
  {
    $project: {
      _id: 0,
      target_model: "$_id.target_model",
      week_since_launch: "$_id.week",
      video_count: 1,
      n_pos: 1, n_neg: 1, n_neu: 1, n_cmp: 1, n_opinionated: 1, n_total: 1,
      low_data: { $lt: ["$n_opinionated", 30] },
      praise_pct: {
        $cond: [{ $gt: ["$n_opinionated", 0] }, { $multiply: [{ $divide: ["$n_pos", "$n_opinionated"] }, 100] }, null]
      },
      criticism_pct: {
        $cond: [{ $gt: ["$n_opinionated", 0] }, { $multiply: [{ $divide: ["$n_neg", "$n_opinionated"] }, 100] }, null]
      },
      net_sentiment: {
        $cond: [
          { $gt: ["$n_opinionated", 0] },
          { $multiply: [{ $divide: [{ $subtract: ["$n_pos", "$n_neg"] }, "$n_opinionated"] }, 100] },
          null
        ]
      }
    }
  },
  { $sort: { target_model: 1, week_since_launch: 1 } }
]);
```

---

### Q2. X có ưu, nhược điểm gì? (% Khen / % Chê theo 11 khía cạnh + Bình luận mẫu)
**Nguồn:** `aggregates` (thống kê 11 khía cạnh) + `aspect_mentions` (trích mẫu khen/chê có `confidence` cao).

```javascript
// Q2a: % Khen / % Chê theo 11 khía cạnh của máy X + so với mức chung của X
db.aggregates.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: "s26u",
      week_since_launch: { $gte: 1, $lte: 4 },
      aspect: {
        $in: [
          "pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke",
          "do_ben", "phan_mem", "phan_cung_khac", "gia", "mua_ban", "bao_hanh_sua_chua"
        ]
      }
    }
  },
  {
    $group: {
      _id: "$aspect",
      n_pos: { $sum: "$n_pos" },
      n_neg: { $sum: "$n_neg" },
      n_neu: { $sum: "$n_neu" },
      n_cmp: { $sum: { $ifNull: ["$n_cmp", 0] } }
    }
  },
  {
    $addFields: {
      n_opinionated: { $add: ["$n_pos", "$n_neg"] }
    }
  },
  {
    $project: {
      _id: 0,
      aspect: "$_id",
      n_pos: 1, n_neg: 1, n_neu: 1, n_cmp: 1, n_opinionated: 1,
      low_data: { $lt: ["$n_opinionated", 30] },
      praise_pct: {
        $cond: [{ $gt: ["$n_opinionated", 0] }, { $multiply: [{ $divide: ["$n_pos", "$n_opinionated"] }, 100] }, null]
      },
      criticism_pct: {
        $cond: [{ $gt: ["$n_opinionated", 0] }, { $multiply: [{ $divide: ["$n_neg", "$n_opinionated"] }, 100] }, null]
      },
      net_sentiment: {
        $cond: [
          { $gt: ["$n_opinionated", 0] },
          { $multiply: [{ $divide: [{ $subtract: ["$n_pos", "$n_neg"] }, "$n_opinionated"] }, 100] },
          null
        ]
      }
    }
  },
  { $sort: { low_data: 1, net_sentiment: -1 } }
]);

// Q2b: Trích 3 bình luận mẫu khen + 3 mẫu chê cho 1 khía cạnh của máy X (ưu tiên target_model_source != "video")
db.aspect_mentions.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: "s26u",
      aspect: "camera",
      sentiment: { $in: ["tich_cuc", "tieu_cuc"] },
      author_is_creator: { $ne: true },
      days_since_launch: { $gte: 0, $lt: 28 }
    }
  },
  { $sort: { confidence: -1, mention_id: 1 } },
  {
    $group: {
      _id: "$sentiment",
      samples: {
        $push: {
          mention_id: "$mention_id",
          comment_id: "$comment_id",
          clause_text: "$clause_text",
          confidence: "$confidence",
          is_owner: "$is_owner",
          target_model_source: "$target_model_source",
          label_source: "$label_source"
        }
      }
    }
  },
  { $project: { _id: 0, sentiment: "$_id", samples: { $slice: ["$samples", 3] } } }
]);
```

---

### Q3. So với đối thủ, X mạnh, yếu ở đâu?
#### Q3a: Ma trận 11 khía cạnh × 4 máy (từ `aggregates`)
```javascript
db.aggregates.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: { $in: ["s26u", "s25u", "ip17prm", "xiaomi17u"] },
      week_since_launch: { $gte: 1, $lte: 4 },
      aspect: {
        $in: [
          "pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke",
          "do_ben", "phan_mem", "phan_cung_khac", "gia", "mua_ban", "bao_hanh_sua_chua"
        ]
      }
    }
  },
  {
    $group: {
      _id: { aspect: "$aspect", target_model: "$target_model" },
      n_pos: { $sum: "$n_pos" },
      n_neg: { $sum: "$n_neg" },
      n_neu: { $sum: "$n_neu" },
      n_cmp: { $sum: { $ifNull: ["$n_cmp", 0] } }
    }
  },
  { $addFields: { n_opinionated: { $add: ["$n_pos", "$n_neg"] } } },
  {
    $project: {
      _id: 0,
      aspect: "$_id.aspect",
      target_model: "$_id.target_model",
      n_pos: 1, n_neg: 1, n_opinionated: 1,
      low_data: { $lt: ["$n_opinionated", 30] },
      praise_pct: {
        $cond: [{ $gt: ["$n_opinionated", 0] }, { $multiply: [{ $divide: ["$n_pos", "$n_opinionated"] }, 100] }, null]
      }
    }
  },
  { $sort: { aspect: 1, target_model: 1 } }
]);
```

#### Q3b: So sánh đối đầu trực tiếp (Head-to-Head) từ `aspect_mentions`
*(Chú ý: phải xử lý cả 2 chiều `target_model = X, compare_with = R` VÀ `target_model = R, compare_with = X` rồi đảo chiều `compare_winner` về góc nhìn của X).*
```javascript
db.aspect_mentions.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      sentiment: "so_sanh",
      compare_winner: { $in: ["target", "other", "tie"] },
      author_is_creator: { $ne: true },
      days_since_launch: { $gte: 0, $lt: 28 },
      $or: [
        { target_model: "s26u", compare_with: { $in: ["s25u", "ip17prm", "xiaomi17u"] } },
        { target_model: { $in: ["s25u", "ip17prm", "xiaomi17u"] }, compare_with: "s26u" }
      ]
    }
  },
  {
    $project: {
      aspect: 1,
      rival: {
        $cond: [{ $eq: ["$target_model", "s26u"] }, "$compare_with", "$target_model"]
      },
      outcome_for_x: {
        $switch: {
          branches: [
            { case: { $eq: ["$compare_winner", "tie"] }, then: "tie" },
            {
              case: {
                $or: [
                  { $and: [{ $eq: ["$target_model", "s26u"] }, { $eq: ["$compare_winner", "target"] }] },
                  { $and: [{ $ne: ["$target_model", "s26u"] }, { $eq: ["$compare_winner", "other"] }] }
                ]
              },
              then: "x_win"
            }
          ],
          default: "x_loss"
        }
      }
    }
  },
  {
    $group: {
      _id: { rival: "$rival", aspect: "$aspect" },
      n_x_win: { $sum: { $cond: [{ $eq: ["$outcome_for_x", "x_win"] }, 1, 0] } },
      n_x_loss: { $sum: { $cond: [{ $eq: ["$outcome_for_x", "x_loss"] }, 1, 0] } },
      n_tie: { $sum: { $cond: [{ $eq: ["$outcome_for_x", "tie"] }, 1, 0] } }
    }
  },
  {
    $addFields: { n_decisive: { $add: ["$n_x_win", "$n_x_loss"] } }
  },
  {
    $project: {
      _id: 0,
      rival: "$_id.rival",
      aspect: "$_id.aspect",
      n_x_win: 1, n_x_loss: 1, n_tie: 1, n_decisive: 1,
      low_data: { $lt: ["$n_decisive", 30] },
      x_win_pct: {
        $cond: [{ $gt: ["$n_decisive", 0] }, { $multiply: [{ $divide: ["$n_x_win", "$n_decisive"] }, 100] }, null]
      }
    }
  },
  { $sort: { rival: 1, n_decisive: -1 } }
]);
```
*(Gợi ý từ EDA: Vì câu so sánh trực tiếp chỉ ~2.5% tổng mẫu, nên cung cấp thêm phiên bản gom theo `rival` ở cấp toàn máy — bỏ `aspect` khỏi `_id` — để đạt ngưỡng `n_decisive >= 30`).*

---

### Q4. Đời trước P bị chê gì, đời này X đã sửa chưa?
**Nguồn:** `models` (tra `predecessor_id`) + `aggregates` (so sánh `% chê = n_neg / (n_pos + n_neg)` giữa P và X; có thể chạy song song thêm cặp đối chứng vd `ip16prm → ip17prm`).

```javascript
// Q4: So sánh % chê từng khía cạnh giữa đời trước P (s25u) và đời này X (s26u)
db.aggregates.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: { $in: ["s25u", "s26u"] },
      week_since_launch: { $gte: 1, $lte: 4 },
      aspect: {
        $in: [
          "pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke",
          "do_ben", "phan_mem", "phan_cung_khac", "gia", "mua_ban", "bao_hanh_sua_chua"
        ]
      }
    }
  },
  {
    $group: {
      _id: { aspect: "$aspect", target_model: "$target_model" },
      n_pos: { $sum: "$n_pos" },
      n_neg: { $sum: "$n_neg" }
    }
  },
  {
    $group: {
      _id: "$_id.aspect",
      p_pos: { $sum: { $cond: [{ $eq: ["$_id.target_model", "s25u"] }, "$n_pos", 0] } },
      p_neg: { $sum: { $cond: [{ $eq: ["$_id.target_model", "s25u"] }, "$n_neg", 0] } },
      x_pos: { $sum: { $cond: [{ $eq: ["$_id.target_model", "s26u"] }, "$n_pos", 0] } },
      x_neg: { $sum: { $cond: [{ $eq: ["$_id.target_model", "s26u"] }, "$n_neg", 0] } }
    }
  },
  {
    $addFields: {
      p_opinionated: { $add: ["$p_pos", "$p_neg"] },
      x_opinionated: { $add: ["$x_pos", "$x_neg"] }
    }
  },
  {
    $addFields: {
      p_criticism_pct: {
        $cond: [{ $gt: ["$p_opinionated", 0] }, { $multiply: [{ $divide: ["$p_neg", "$p_opinionated"] }, 100] }, null]
      },
      x_criticism_pct: {
        $cond: [{ $gt: ["$x_opinionated", 0] }, { $multiply: [{ $divide: ["$x_neg", "$x_opinionated"] }, 100] }, null]
      }
    }
  },
  {
    $project: {
      _id: 0,
      aspect: "$_id",
      p_opinionated: 1, x_opinionated: 1,
      p_criticism_pct: 1, x_criticism_pct: 1,
      delta_criticism_pct: {
        $cond: [
          { $and: [{ $ne: ["$p_criticism_pct", null] }, { $ne: ["$x_criticism_pct", null] }] },
          { $subtract: ["$x_criticism_pct", "$p_criticism_pct"] },
          null
        ]
      },
      low_data: { $or: [{ $lt: ["$p_opinionated", 30] }, { $lt: ["$x_opinionated", 30] }] }
    }
  },
  { $sort: { low_data: 1, delta_criticism_pct: 1 } }
]);
```

---

### Q5. Lỗi gì cần sửa, sửa cái nào trước? (Lời chê do người đã dùng X báo)
**Nguồn:** `aspect_mentions` (`is_owner: true`, `sentiment: "tieu_cuc"`, chia nửa đầu Tuần 1–2 vs nửa sau Tuần 3–4 để tính xu hướng tăng/giảm và phân loại P1/P2/P3).

```javascript
// Q5: Lời chê của người đã dùng X theo khía cạnh × nửa đầu (tuần 1-2) vs nửa sau (tuần 3-4)
db.aspect_mentions.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: "s26u",
      is_owner: true,
      sentiment: "tieu_cuc",
      author_is_creator: { $ne: true },
      days_since_launch: { $gte: 0, $lt: 28 },
      aspect: {
        $in: [
          "pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke",
          "do_ben", "phan_mem", "phan_cung_khac", "gia", "mua_ban", "bao_hanh_sua_chua"
        ]
      }
    }
  },
  {
    $addFields: {
      week: { $add: [{ $floor: { $divide: ["$days_since_launch", 7] } }, 1] },
      is_explicit_bug: { $in: ["bao_loi", { $ifNull: ["$purposes", []] }] }
    }
  },
  {
    $group: {
      _id: "$aspect",
      n_total_owner_neg: { $sum: 1 },
      n_explicit_bug: { $sum: { $cond: ["$is_explicit_bug", 1, 0] } },
      n_first_half: { $sum: { $cond: [{ $lte: ["$week", 2] }, 1, 0] } },
      n_second_half: { $sum: { $cond: [{ $gte: ["$week", 3] }, 1, 0] } },
      unique_authors: { $addToSet: "$author_hash" },
      sample_clauses: { $push: { mention_id: "$mention_id", text: "$clause_text", confidence: "$confidence" } }
    }
  },
  {
    $project: {
      _id: 0,
      aspect: "$_id",
      n_total_owner_neg: 1,
      n_explicit_bug: 1,
      n_unique_owners: { $size: "$unique_authors" },
      n_first_half: 1,
      n_second_half: 1,
      priority_candidate: {
        $cond: [
          { $lt: ["$n_total_owner_neg", 20] },
          "P3_theo_doi",
          { $cond: [{ $gt: ["$n_second_half", "$n_first_half"] }, "P1_tang_can_kiem_dinh", "P2_on_dinh"] }
        ]
      },
      samples: { $slice: ["$sample_clauses", 3] }
    }
  },
  { $sort: { n_total_owner_neg: -1 } }
]);
```

---

### Q6. Phát hiện dấu hiệu tài khoản ảo / seeding phối hợp & Kiểm tra độ nhạy Q1–Q5
*(Phần này hiện **CHƯA CÓ** trong `store.py` và `dac-ta.md`. BẮT BUỘC loại bỏ `is_minigame: true` và câu quá ngắn `< 20 ký tự` như `"ok"`, `"hay"`, `"😂"` trước khi chạy để tránh false positive!)*

#### Q6a: Phát hiện 3 tín hiệu phối hợp có sẵn trong `comments`
```javascript
// Tín hiệu 1: Cùng một câu (text_hash) được dán bởi >= 3 tài khoản khác nhau (loại minigame & câu ngắn)
db.comments.aggregate([
  {
    $match: {
      model: "s26u",
      is_vietnamese: true,
      is_minigame: { $ne: true },
      $expr: { $gte: [{ $strLenCP: { $ifNull: ["$text_norm", ""] } }, 20] }
    }
  },
  {
    $group: {
      _id: "$text_hash",
      sample_text: { $first: "$text_clean" },
      n_comments: { $sum: 1 },
      authors: { $addToSet: "$author_hash" },
      videos: { $addToSet: "$video_id" },
      comment_ids: { $push: "$comment_id" }
    }
  },
  {
    $project: {
      _id: 0,
      text_hash: "$_id",
      sample_text: 1,
      n_comments: 1,
      n_unique_authors: { $size: "$authors" },
      n_videos: { $size: "$videos" },
      comment_ids: 1
    }
  },
  { $match: { n_unique_authors: { $gte: 3 } } },
  { $sort: { n_unique_authors: -1 } }
]);

// Tín hiệu 2: Một tài khoản dán cùng câu (text_hash) lên >= 3 video khác nhau (cross-video seeding)
db.comments.aggregate([
  {
    $match: {
      is_vietnamese: true,
      is_minigame: { $ne: true },
      $expr: { $gte: [{ $strLenCP: { $ifNull: ["$text_norm", ""] } }, 20] }
    }
  },
  {
    $group: {
      _id: { author_hash: "$author_hash", text_hash: "$text_hash" },
      sample_text: { $first: "$text_clean" },
      videos: { $addToSet: "$video_id" },
      comment_ids: { $push: "$comment_id" }
    }
  },
  { $addFields: { n_videos: { $size: "$videos" } } },
  { $match: { n_videos: { $gte: 3 } } },
  { $sort: { n_videos: -1 } }
]);

// Tín hiệu 3: Đăng dồn bất thường theo cửa sổ 5 phút (burst window) trên cùng video (loại minigame)
// Yêu cầu: published_at là BSON Date (hoặc dùng $dateFromString)
db.comments.aggregate([
  {
    $match: {
      model: "s26u",
      is_vietnamese: true,
      is_minigame: { $ne: true }
    }
  },
  {
    $addFields: {
      pub_dt: { $toDate: "$published_at" }
    }
  },
  {
    $group: {
      _id: {
        video_id: "$video_id",
        bucket_5m: {
          $dateTrunc: { date: "$pub_dt", unit: "minute", binSize: 5 }
        }
      },
      n_comments: { $sum: 1 },
      unique_authors: { $addToSet: "$author_hash" }
    }
  },
  { $addFields: { n_authors: { $size: "$unique_authors" } } },
  { $match: { n_comments: { $gte: 15 } } }, // Ngưỡng burst tinh chỉnh theo baseline từng video
  { $sort: { n_comments: -1 } }
]);
```

#### Q6b: Kiểm tra độ nhạy (Sensitivity) — Net Sentiment của X khi GIỮ vs khi BỎ bình luận nghi vấn Q6
```javascript
// So sánh Net Sentiment máy X: All vs Excluding Q6 suspected coordinated mentions
db.aspect_mentions.aggregate([
  {
    $match: {
      model_version: "phobert-v1",
      target_model: "s26u",
      author_is_creator: { $ne: true },
      days_since_launch: { $gte: 0, $lt: 28 },
      sentiment: { $in: ["tich_cuc", "tieu_cuc"] }
    }
  },
  {
    $facet: {
      with_q6: [
        {
          $group: {
            _id: null,
            n_pos: { $sum: { $cond: [{ $eq: ["$sentiment", "tich_cuc"] }, 1, 0] } },
            n_neg: { $sum: { $cond: [{ $eq: ["$sentiment", "tieu_cuc"] }, 1, 0] } }
          }
        }
      ],
      without_q6: [
        { $match: { is_suspected_coordinated: { $ne: true } } },
        {
          $group: {
            _id: null,
            n_pos: { $sum: { $cond: [{ $eq: ["$sentiment", "tich_cuc"] }, 1, 0] } },
            n_neg: { $sum: { $cond: [{ $eq: ["$sentiment", "tieu_cuc"] }, 1, 0] } }
          }
        }
      ]
    }
  }
]);
```

---

## 4. Checklist Bàn Giao Cho Agent Tiếp Theo

1. **Data / ETL Agent:**
   - Viết script clean tập train (`136,473` dòng): drop `113` dòng rỗng `binh_luan`, xử lý `85` dòng `#ERROR!`, strip `@?` để cứu `1,593` mentions, fix lệch mã đơn nhãn (`tieng_viet: k -> khong`, `may_nhac: <tên máy> -> t`).
   - Tách riêng bộ lọc **`is_minigame`** (từ khóa `đáp án`, `smm`, `số may mắn`, link `facebook.com`) khỏi **`is_spam` (`qc`)**.
   - Tính `text_hash = sha256(text_norm)` khi tiền xử lý tầng 2 để nạp vào `comments`.
2. **Database / Backend Agent:**
   - Nâng cấp `aspect_mentions` lên schema v4 (hoặc sửa khóa `mention_id` có chứa `target_model`, `sentiment`, `model_version` để không mất 995 ca đa thái độ `+-` và hỗ trợ lưu đa phiên bản mô hình).
   - Cập nhật lại compound index trong `src/storage/init_db.py` (đưa `model_version` lên đầu, sửa index Q5 từ `defect_type` sang `sentiment`, thêm index Q6 trên `comments`).
   - Sửa `src/storage/load_db.py`: tính tự động `n_opinionated = n_pos + n_neg` trong `check_aggregate()`, đồng nhất tên trường `videos.video_model`.
   - Cài đặt module query Q6 (3 tín hiệu phối hợp + bảng độ nhạy Q1–Q5) và thay thế full-scan `_comment_stats()` trong `src/serving/api/store.py` bằng MongoDB Aggregation Pipeline.
3. **ML / Analytics Agent:**
   - Dùng **Multi-Task Learning** (PhoBERT-v2 / XLM-R, `max_length = 256`, input ghép `may_video + binh_luan + binh_luan_cha`).
   - Chia validation bằng **StratifiedGroupKFold theo `video_id`** (không chia theo bình luận).
   - Thiết kế head ABSA dạng **56 nhãn nhị phân multi-label** (`14 aspects × 4 attitudes`) để hỗ trợ tự nhiên 995 ca đa thái độ `+-`.
   - Chấm mô hình và chạy kiểm định thống kê (Video-level Bootstrap CI 95% + Holm correction) trên tập test **Human gold-standard**.
