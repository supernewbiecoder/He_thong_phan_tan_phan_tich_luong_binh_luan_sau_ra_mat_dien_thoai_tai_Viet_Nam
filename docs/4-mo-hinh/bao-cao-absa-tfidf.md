# Báo cáo mô hình mốc ABSA: TF-IDF + Hồi quy Logistic (`split-2.0`)

> Mục đích: Tổng hợp quy trình chuẩn bị dữ liệu 5 phần dùng chung theo `split-2.0`, thiết kế kiến trúc, chọn cấu hình và 56 ngưỡng bằng 5 vòng CV, huấn luyện bản chốt trên cả 5 phần, hiệu chỉnh trường `confidence`, kết quả Out-Of-Fold (số liệu minh họa) và **kết quả chấm chính thức 1 lần trên tập Test người gán** (`eval-1.0`, 1.002 câu) kèm phân tích lỗi cho mô hình mốc ABSA TF-IDF + hồi quy logistic (Công việc 8, 9 — GĐ3.2); cập nhật lần cuối: 2026-11-26.

> [!IMPORTANT]
> **Phân biệt rõ hai loại số liệu trong báo cáo này:**
> - **Mục 3–5 (5 vòng CV / Out-Of-Fold trên 149.398 câu):** chấm so với **nhãn LLM** (`nhan_sach.jsonl`), là **số liệu minh họa** chỉ dùng để chọn siêu tham số (`C`), phương án xử lý nhãn hiếm/minigame và 56 ngưỡng.
> - **Mục 6 (Tập Test người gán — 1.002 câu, 185 video, 23 tầng):** chấm đúng **1 lần duy nhất** bằng khung chung `src/models/evaluate.py` (`eval-1.0`) trên đáp án người gán (`nhan_binh_luan.jsonl`, không chỉnh lại tham số hay ngưỡng). Đây là **số liệu chính thức** dùng để đối chiếu giữa `rule-v1.1`, `absa-tfidf-2.0`, BERT và nhãn LLM.

---

## 1. Phạm vi và phiên bản dữ liệu

Mô hình ABSA đọc **cả bình luận** (kèm bình luận cha nếu là reply) và dự đoán đồng thời **14 nhãn chiều 2 × 4 thái độ** = **56 nhãn nhị phân độc lập** (hỗ trợ tự nhiên bình luận vừa khen vừa chê như `cam+-`), kèm bộ phân loại chiều 1 (`dien_thoai`), mục đích hiếm (`quang_cao`) và trường **`confidence` ∈ [0, 1]** đúng contract v3 ([aspect-mention.schema.json](../../contracts/aspect-mention.schema.json)).

| Thành phần | File | Số dòng / cỡ | SHA-256 (12 ký tự đầu) |
|---|---|---:|---|
| Nhãn LLM gộp gốc (git zip) | `data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv` | 184.040 | `acee93d293f2` |
| Nhãn LLM sạch (`clean-1.0`) | `data/labels/llm/lam_sach/nhan_sach.jsonl` | 181.290 | `725571ba1427` |
| Chia video test & 5 phần học (`split-2.0`) | `data/labels/split.json` | 270 video test · 5 phần học | `637fda04b8b6` |
| Bình luận tầng 2 (`processing-2.0`) | `data/processed/comments.jsonl` | 473.786 | `34190efabcf8` |
| Phần học 5 phần (`absa-dataset-2.0`, khớp 100% `train_valid.csv`) | `data/models/absa_tfidf/phan_hoc.jsonl` | 154.690 (1.474 video) | `7fe84b481eab` |
| Bản chốt train trên cả 5 phần (`absa-tfidf-2.0`) | `artifacts/absa_tfidf/model.joblib` | 77,7 MB | `30ae32fd479e` |
| Mẫu người gán theo tầng (`mau-gop-1.0`) | `data/labels/mau_gop.jsonl` | 1.002 (185 video, 23 tầng) | `e870c174386d` |
| Đáp án tập test người gán (`check_sheet gop`) | `data/labels/nhan_binh_luan.jsonl` | 1.002 (`label_source="human"`) | `6e4e6eea6b1d` |
| Dự đoán tập test (`absa-tfidf-2.0`, `predict_test.py`) | `data/models/absa_tfidf/test_predictions.jsonl` | 1.002 (650 câu có nhãn) | `283dda29b856` |

---

## 2. Chuẩn bị dữ liệu 5 phần chống rò rỉ (`clean_llm.py` + `train_data.py` + `dataset.py`)

1. **Làm sạch nhãn LLM chính thức (`python -m src.labeling.clean_llm`):**
   - Tự giải nén `toan_bo_merged_labelled_train.zip` (**184.040 dòng**) → giữ sạch **181.290 dòng** (trong đó cứu được **2.281** dòng chỉ hỏng phần máy `may_hong = 1`), bỏ **2.750 dòng** (`bi_bo.csv`), gắn cờ `nghi_van` ở **35.446 dòng**.
   - SHA-256 của `nhan_sach.jsonl` (`725571ba1427...`) khớp từng byte với bản ghi trong `data/labels/split.json`.
2. **Ghép 5 phần học dùng chung (`python -m src.models.absa.dataset`):**
   - Gọi trực tiếp `src.models.train_data.doc_phan_hoc()`: loại sạch **270 video test** (26.600 câu có nhãn LLM), giữ đúng **154.690 câu** thuộc **1.474 video**, chia sẵn đều 5 phần (`30.938 câu/phần`: phần 1 = 241 video, phần 2 = 324, phần 3 = 312, phần 4 = 293, phần 5 = 304).
   - Đối chiếu trực tiếp từng dòng với `train_valid.csv` trong `data/labels/train_valid/train_valid.zip`: **0 dòng khác `comment_id`, `video_id`, `phan`, `lien_quan` hay bất kỳ nhãn nào trong 56 nhãn**.
   - Ghép thêm văn bản chuẩn tầng 2 (`text_clean`, `text_norm`, `parent_text`, `is_spam_rule`, `is_vietnamese_rule`) từ `data/processed/comments.jsonl` (khớp 100%, không lưu `author_name` hay `author_hash`), gắn thêm cờ `la_minigame` (7.487 câu) và `la_quang_cao` (720 câu).
3. **Khử trùng văn bản trong từng vòng CV:**
   - Ở mỗi vòng `k ∈ {1..5}`, mọi dòng ở phía valid (`phan == k`) có `text_clean` hoặc `text_norm` trùng y hệt một câu ở phía train (`phan != k`) được loại khỏi đánh giá OOF của vòng đó → loại tổng cộng **5.292 câu lặp**, còn **149.398 câu OOF hợp lệ** (1.355 video).

---

## 3. Kiến trúc mô hình, kết quả 5 vòng CV và bản chốt 100% (`src/models/absa/tfidf.py`)

### 3.1 Kiến trúc

- **Trích đặc trưng TF-IDF trên `text_norm` (bản chốt 194.598 đặc trưng):**
  - Bình luận con: `word` n-gram (1–2, `min_df=3`, `sublinear_tf=True`) = **100.000** đặc trưng + `char_wb` n-gram (2–5, `min_df=5`, `sublinear_tf=True`) = **64.597** đặc trưng.
  - Bình luận cha (`parent_text`): `word` n-gram (1–2, `min_df=3`, tách nhánh riêng) = **30.000** đặc trưng + **1** cờ nhị phân `la_reply`.
- **Phân loại (dùng chung 1 ma trận đặc trưng thưa `X`):**
  - **56 bộ `LogisticRegression(solver="liblinear")`** nhị phân độc lập cho 14 nhãn chiều 2 × 4 thái độ.
  - **1 bộ `LogisticRegression` chiều 1** (`la_dien_thoai`) làm cổng lọc tùy chọn + **1 bộ `LogisticRegression` cho nhãn hiếm `quang_cao`** (`class_weight="balanced"` kèm hiệu chỉnh prior-odds).
  - **Trường `confidence` ∈ [0, 1]:** xác suất tự nhiên của Logistic Regression (với lớp dùng `class_weight="balanced"`, trừ độ dịch prior-odds $\log\frac{N_-}{N_+}$ trước hàm sigmoid để bảo toàn xác suất thật).

### 3.2 Chọn `C` bằng 5 vòng CV trên 5 phần dùng chung

| Giá trị `C` | 5-fold Micro-AP (mean ± std) | 5-fold Brier score ↓ (mean ± std) |
|---:|---:|---:|
| `0.3` | `0.2995 ± 0.0393` | `0.01262 ± 0.00026` |
| **`1.0`** *(chọn)* | **`0.3142 ± 0.0362`** | **`0.01248 ± 0.00024`** |
| `3.0` | `0.3122 ± 0.0320` | `0.01262 ± 0.00026` |

### 3.3 Thử nghiệm xử lý nhãn hiếm (`bh`, `qc`, `khac`) & giới hạn minigame (5 vòng CV, `C = 1.0`, số liệu minh họa)

| Cấu hình | 5-fold Micro-F1 (56) | 5-fold Macro-F1 (14) | F1 `bao_hanh` | F1 `khac` | F1 `quang_cao` | Brier ↓ |
|---|---:|---:|---:|---:|---:|---:|
| `norm_base` | `0.3726 ± 0.0209` | `0.5313 ± 0.0217` | 0.451 | 0.000 | **0.603** | **0.01248** |
| `norm_rare_balanced` *(trọng số lớp `bh`, `khac`)* | `0.3724 ± 0.0209` | `0.5196 ± 0.0224` | 0.286 | 0.000 | 0.603 | 0.01248 |
| **`norm_cap_minigame_30`** *(chọn — ≤ 30 minigame/video)* | **`0.3731 ± 0.0218`** | **`0.5331 ± 0.0221`** | **0.455** | 0.000 | 0.563 | 0.01249 |

**Nhận xét chính:**
1. **Giới hạn tối đa 30 câu minigame/video trong tập train** (cắt 6.868 câu minigame dồn cục ở vài video lớn) cải thiện đồng thời cả Micro-F1 (56), Macro-F1 (14) lẫn nhãn hiếm `bao_hanh_sua_chua` (`0.455`).
2. **Đặt `class_weight="balanced"` cho `bao_hanh_sua_chua`** làm giảm mạnh F1 của chính nhãn đó (`0.451 → 0.286`); giữ `class_weight=None` kết hợp tối ưu ngưỡng riêng trên OOF tốt hơn rõ rệt.
3. **Bản chốt `artifacts/absa_tfidf/model.joblib`** được huấn luyện lại 1 lần trên **toàn bộ 5 phần học** (**147.822 câu** sau giới hạn 30 minigame/video, **1.474 video**, 0 video test), kèm cổng lọc `P(dien_thoai) >= 0.30`, bộ `quang_cao` (ngưỡng `0.2198`) và 56 ngưỡng tối ưu trên OOF.

---

## 4. Kết quả đánh giá Out-Of-Fold 5 vòng (149.398 câu hợp lệ — số liệu minh họa)

### 4.1 So sánh với luật mốc `rule-v1.1` trên đúng 149.398 câu OOF

| Chỉ số (149.398 câu, 1.355 video — *số liệu minh họa so với LLM*) | Luật mốc `rule-v1.1` | TF-IDF + LR (`absa-tfidf-2.0`) | Chênh lệch |
|---|---:|---:|---:|
| **56 nhãn — Micro-F1** (95% CI bootstrap video) | 0.2516 `[0.2373, 0.2644]` | **0.3733** `[0.3516, 0.3860]` | **+0.1217 (+48,4%)** |
| **56 nhãn — Macro-F1** (56/56 nhãn có mẫu dương) | 0.1576 `[0.1520, 0.1694]` | **0.2901** `[0.2822, 0.3069]` | **+0.1325 (+84,1%)** |
| **14 nhãn chiều 2 — Micro-F1** (95% CI) | 0.5241 `[0.4945, 0.5411]` | **0.5796** `[0.5577, 0.5924]` | **+0.0555** |
| **14 nhãn chiều 2 — Macro-F1** (95% CI) | 0.4453 `[0.4228, 0.4624]` | **0.5317** `[0.5125, 0.5457]` | **+0.0864 (+19,4%)** |
| **4 thái độ (trên cặp khớp khía cạnh) — Macro-F1** | 0.3675 | **0.5564** | **+0.1889 (+51,4%)** |

*(Trên lát cắt OOF sau bộ lọc tầng 2 `is_spam=False, is_vietnamese!=False` gồm 145.229 dòng, điểm tăng nhẹ: Micro-F1 56 nhãn = `0.3745`, Micro-F1 14 khía cạnh = `0.5815`, Macro-F1 14 khía cạnh = `0.5333`.)*

### 4.2 Chi tiết 14 nhãn chiều 2

![F1 từng nhãn chiều 2 (split-2.0): TF-IDF + LR so với rule-v1.1](hinh-absa-tfidf/01_f1_14_khia_canh.png)

| Nhãn chiều 2 | Support | Precision | Recall | F1 (TF-IDF + LR) | F1 (`rule-v1.1`) |
|---|---:|---:|---:|---:|---:|
| `pin_sac` | 6.929 | 0.8386 | 0.7170 | 0.7730 | 0.8357 |
| `gia` | 12.811 | 0.6907 | 0.6725 | **0.6815** | 0.6679 |
| `hieu_nang` | 14.226 | 0.6908 | 0.6590 | 0.6745 | 0.6829 |
| `camera` | 11.287 | 0.6490 | 0.6729 | 0.6607 | 0.6994 |
| `thiet_ke` | 12.989 | 0.6666 | 0.6287 | **0.6471** | 0.4493 |
| `man_hinh` | 7.892 | 0.5724 | 0.6560 | 0.6114 | 0.6622 |
| `phan_mem` | 8.330 | 0.5768 | 0.5233 | **0.5488** | 0.4877 |
| `phan_cung_khac` | 9.249 | 0.5296 | 0.5565 | **0.5427** | 0.5102 |
| `mua_ban` | 11.110 | 0.4740 | 0.6132 | **0.5347** | 0.2904 |
| `may_chung` | 17.780 | 0.4359 | 0.5177 | **0.4733** | 0.0000 |
| `do_ben` | 2.947 | 0.5043 | 0.4191 | **0.4577** | 0.4541 |
| `bao_hanh_sua_chua` | 802 | 0.5948 | 0.3716 | 0.4574 | 0.4939 |
| `hang_nguoi_dung` | 8.032 | 0.2973 | 0.5327 | **0.3817** | 0.0000 |
| `khac` | 126 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

### 4.3 Đánh giá 4 thái độ và ma trận nhầm lẫn

![Ma trận nhầm lẫn 4 thái độ trên cặp khớp khía cạnh (split-2.0)](hinh-absa-tfidf/02_ma_tran_nham_lan_4_thai_do.png)

Trên **72.223 cặp `(bình luận, nhãn chiều 2)`** đơn thái độ khớp khía cạnh (Macro-F1 = **0.5564**):
- `tich_cuc`: Precision `0.6543` · Recall `0.7058` · **F1 = `0.6791`** (support 25.612)
- `tieu_cuc`: Precision `0.6683` · Recall `0.6673` · **F1 = `0.6678`** (support 20.446)
- `khong_danh_gia`: Precision `0.6196` · Recall `0.6702` · **F1 = `0.6439`** (support 20.565)
- **`so_sanh`**: Precision `0.4571` · Recall `0.1579` · **F1 = `0.2347`** (support 5.600 — cải thiện từ `0.1997` ở bản cũ nhờ thêm dữ liệu, nhưng vẫn là điểm yếu đặc trưng của bag-of-words).
- **Ca đa thái độ cùng khía cạnh (`cam+-`, `pin+-`):** bắt đúng đủ cả hai thái độ ở **568 / 3.761 ca** (so với chỉ 102 / 3.761 ở `rule-v1.1`).

### 4.4 Kiểm định chất lượng trường `confidence`

![Biểu đồ hiệu chỉnh độ tin cậy trường confidence (split-2.0)](hinh-absa-tfidf/03_calibration_confidence.png)

- **Brier score (56 nhãn):** `0.012488` · **ECE (10-bin):** `0.001944` (~0,19% sai lệch hiệu chỉnh).
- Trên 206.171 dự đoán dương xuất ra: `confidence` trung bình **`0.3056`** gần như khớp tuyệt đối với tỷ lệ đúng thực tế **`0.3029`** (trung vị `0.2329`, khoảng tứ phân vị `[0.1484, 0.4039]`, tối đa `0.9998`).
- Tỷ lệ đúng thực tế tăng **đơn điệu hoàn toàn** qua cả 10 khoảng xác suất (`0.0074` ở `[0.0, 0.1)` → `0.6896` ở `[0.9, 1.0]`).

### 4.5 Đường cong học (vòng 1: valid = phần 1, train = 25% / 50% / 75% / 100% số video của phần 2–5)

![Đường cong học theo số video train (split-2.0)](hinh-absa-tfidf/04_learning_curve.png)

| Tỷ lệ video Train (phần 2–5) | Số video | Số dòng | Micro-F1 (56) | Macro-F1 (14) | Micro-F1 (14) | F1 `bao_hanh` | Micro-AP (56) | Brier ↓ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25% | 308 | 31.448 | 0.3121 | 0.4625 | 0.5163 | 0.2540 | 0.1926 | 0.01293 |
| 50% | 616 | 63.342 | 0.3262 | 0.4768 | 0.5238 | 0.3122 | 0.2052 | 0.01299 |
| 75% | 924 | 91.089 | 0.3332 | 0.4914 | 0.5344 | 0.4000 | 0.2206 | 0.01275 |
| 100% | 1.233 | 121.039 | **0.3352** | **0.4928** | 0.5324 | **0.4388** | **0.2396** | **0.01242** |

Đáng chú ý nhất là nhãn hiếm **`bao_hanh_sua_chua`** tăng vọt từ `0.2540` (25%) → **`0.4388`** (100%), và **`Micro-AP`** tiếp tục tăng rõ từ `0.2206 → 0.2396` cho thấy thêm nhãn LLM cho các lô còn lại (như `n04`, `n11`) sẽ tiếp tục giúp ích trực tiếp cho nhãn hiếm và thứ hạng xác suất.

---

## 5. Phân tích lỗi trên OOF 5 vòng (24 ví dụ, số liệu minh họa — đã che tên `@[người dùng]`)

Qua đọc các ca sai trong `artifacts/absa_tfidf/val_errors.csv`, các lỗi tập trung vào **5 nhóm nguyên nhân**:

| Nhóm nguyên nhân | Số ví dụ | Ví dụ tiêu biểu (rút gọn) | Nhãn LLM | Dự đoán TF-IDF + LR | Nhận xét |
|---|---:|---|---|---|---|
| **1. So sánh ngầm giữa 2 máy / 2 đời** | 5 | *"...nếu ip67 ip7 hơn ip68 ss .. thì nói làm mẹ gì nữa .. ip68 là hoàn thiện nhất rồi"* | `do_ben:so_sanh` | `do_ben:tich_cuc` | Bag-of-words bắt từ khen *"hoàn thiện nhất"*, mất quan hệ so sánh 2 chuẩn IP. |
| | | *"Đang ở iphone 11 thấy ổn và chưa muốn nâng cấp lên series iphone 12"* | `may_chung:+, mua_ban:=` | `may_chung:0, mua_ban:0` | So sánh ý định nâng cấp ẩn, không có từ khóa so sánh trực tiếp. |
| | | *"Chuẩn luôn Hàn xẻng ko bao giờ hơn Mỹ đc"* (reply) | `hang_nguoi_dung:so_sanh` | *(trống)* | Dùng tiếng lóng *"Hàn xẻng", "Mỹ"* thay cho tên hãng. |
| | | *"...ngâm này nọ là chết đấy chứ đùa ... s7 nó bá quá nên v thôi"* | `do_ben:so_sanh` | *(trống)* | Vừa đùa vừa so sánh ngầm khả năng chống nước. |
| | | *"...cũng giá đó chờ thêm 1 năm là có iphone 11, tiếc mỗi cái giá nó bằng nhau mà ip11 trên 1 đời"* | `gia:-, mua_ban:=` | `gia:0/+/−/=`, `mua_ban:0` | Bắt được `gia:so_sanh` nhưng đoán dư thái độ khác. |
| **2. Phủ định, bóng gió, mỉa mai** | 5 | *"Khổ thân ông review 🤣🤣 vớ phải con máy tận 3 res"* | `man_hinh:tieu_cuc` | *(trống)* | Từ lóng kỹ thuật *"3 res"*, không có từ *"màn hình"* hay *"lỗi"*. |
| | | *"qua mặt nhưng được cái an tâm. còn hơn ifan biết là bị qua mặt mà vẫn chịu đựng 😂😂"* | `bao_hanh:+, hang:-` | *(trống)* | Mỉa mai + phụ thuộc bối cảnh vụ việc trong video. |
| | | *"nổ thì khắc phục. ko bik nói chi hơn cứ đem cái vụ này ra ss 😂😂 sony phế vler"* | `hang:-, pin_sac:0` | *(trống)* | *"nổ"* ám chỉ pin nhưng không xuất hiện từ *"pin"*. |
| | | *"Mình ofan 10 năm nay và oppo là một hệ tư tưởng không bỏ được"* | `hang_nguoi_dung:so_sanh` | *(trống)* | Ẩn dụ *"hệ tư tưởng"*, không khớp từ khóa đánh giá thông thường. |
| | | *"Theo mình nghĩ những ng bỏ gần 50tr mua 1 chiếc đt họ k dùng đến tận 7,8 năm..."* | `do_ben:so_sanh` | `gia:-, mua_ban:0` | Phủ định dài; tín hiệu *"50tr mua"* lấn át ngữ cảnh độ bền từ câu cha. |
| **3. Reply ngắn lệ thuộc bình luận cha** | 4 | *"200000 lần đó cha nội"* (cha hỏi: *"fold 3 gập được cỡ bao lần"*) | `do_ben:so_sanh` | *(trống)* | Câu con chỉ có con số; nhánh `parent_text` chưa đủ kéo xác suất vượt ngưỡng. |
| | | *"Mới ra mấy ngày phải chờ update chứ"* (cha chê 90fps chưa tối ưu) | `phan_mem:so_sanh` | `phan_mem:0` | Bắt đúng `phan_mem`, lệch thái độ tranh luận giữa 2 câu. |
| | | *"Hoàng Hà chuẩn không cần chỉnh nhá bác. Mỹ ăn tất rồi hàn sao giám so đo"* | `hang_nguoi_dung:so_sanh` | *(trống)* | Reply ngắn theo mạch tranh luận trước đó. |
| | | *"@[người dùng] b k tin tưởng hay tiếc tiền có thể k mua..."* (cha lo màn gập lún) | `do_ben:so_sanh` | *(trống)* | Câu con chỉ phản bác người bình luận, ý độ bền nằm ở câu cha. |
| **4. Đoán dư nhiều thái độ trên 1 khía cạnh** | 4 | *"@[người dùng] xr em 500 lần sạc pin 90%"* | `mua_ban:=, pin_sac:+` | `pin_sac:0/+/−` | Do 56 bộ sigmoid độc lập có ngưỡng thấp, từ khóa mạnh kích hoạt đồng thời cả khen/chê/0. |
| | | *"Cam máy này chụp ngày thì ngon, nma chụp đêm thì như cc"* (câu tự kiểm) | `camera:+-` | `camera:+ (0.93), - (0.74), 0, =` | Bắt trúng `+-` ở top 2 confidence cao nhất, nhưng dư `khong_danh_gia` và `so_sanh`. |
| | | *"Ko xem mi 11 kìa giá khó cạnh tranh lắm"* | `gia:-, hang:=` | `gia:0, gia:-` | Bắt đúng `gia:tieu_cuc`, dư `gia:khong_danh_gia`. |
| | | *"@[người dùng] iPhone, vivo, Samsung, oppo, xiaomi... tui xài tổng 10 chiếc đt"* | `khac:0` | `hang:0/+, may_chung:0/+` | Liệt kê nhiều hãng kích hoạt đồng thời `hang_nguoi_dung` và `may_chung`. |
| **5. Nhiễu từ chính nhãn LLM (model đoán sát thực tế hơn)** | 6 | *"Màn hình iphone x do samsung sản xuất mà nhà máy sdv v3"* | `phan_cung_khac:so_sanh` | `man_hinh:0, hang:0` | Câu nêu thông tin màn hình, không so sánh; TF-IDF đoán sát thực tế hơn LLM. |
| | | *"Bỏ đi bro, pin siêu yếu luôn ngày sạc 2 lần với máy nóng vl"* | `hieu_nang:=, pin_sac:=` | `hieu_nang:-, pin_sac:-` | LLM gán nhầm `so_sanh` dù câu thuần chê; TF-IDF đoán đúng cả 2 khía cạnh lẫn chê. |
| | | *"Cao vậy..bỏ đi 😅😅"* (cha hỏi giá 12,5tr) | `gia:so_sanh` | `gia:tieu_cuc` | LLM gán nhầm `so_sanh`; TF-IDF đoán đúng `gia:tieu_cuc`. |
| | | *"Càng mỏng thì càng nóng, đánh đổi thôi 🥲"* | `hieu_nang:so_sanh` | `hieu_nang:tieu_cuc` | LLM gán `so_sanh`; TF-IDF đoán `tieu_cuc` hợp lý hơn. |
| | | *"anh Triều:))"* (cha đùa hỏi máy nứt do ai) | `do_ben:tieu_cuc` | *(trống)* | LLM bị lây nhãn từ câu cha; câu con không nói về điện thoại, TF-IDF bỏ trống là đúng. |
| | | *"mà bác mua kiểu gì 100% thế, nguyên seal à"* | `do_ben:0, gia:0` | `mua_ban:0` | Hỏi cách mua nguyên seal thuộc `mua_ban`, TF-IDF đoán đúng hơn LLM. |

---

## 6. Kết quả chấm chính thức trên tập Test người gán (`eval-1.0`, 1.002 câu)

Chấm **đúng 1 lần** bằng khung chung [`src/models/evaluate.py`](../../src/models/evaluate.py) (`eval-1.0`, bootstrap 1.000 lần phân tầng theo video, seed `42`, kiểm chống rò rỉ theo `split-2.0`: `0` bình luận bị bỏ, `0` video rò rỉ). Toàn bộ bản chốt `artifacts/absa_tfidf/model.joblib` và 56 ngưỡng được giữ cố định từ 5 vòng CV, **không tinh chỉnh lại trên tập test**.

### 6.1 Bảng tổng hợp 3 mốc bắt buộc (có trọng số tầng `N_h/n_h` & không trọng số)

| Mô hình | Cặp khớp khía cạnh | Nhãn chiều 2 Macro-F1 (có TS) | Nhãn chiều 2 Micro-F1 (có TS) | Thái độ 4 lớp Macro-F1 (có TS) | Thái độ 4 lớp Micro-F1 (có TS) | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| Luật mốc `rule-v1.1` | 523 | `0.531` `[0.497; 0.567]` | `0.533` `[0.502; 0.567]` | `0.399` `[0.359; 0.439]` | `0.539` `[0.491; 0.590]` | Không bắt `may_chung`, `hang_nguoi_dung`, `so_sanh` |
| **TF-IDF + LR (`absa-tfidf-2.0`)** | **712** | **`0.624`** `[0.589; 0.655]` | **`0.624`** `[0.595; 0.652]` | **`0.607`** `[0.571; 0.637]` | **`0.636`** `[0.609; 0.662]` | Vượt `rule-v1.1` ở cả 4 chỉ số (CI tách rời); đạt **~92% trần LLM** |
| PhoBERT / ViSoBERT | ___ | ___ | ___ | ___ | ___ | Chờ chấm bằng `evaluate.py` (GĐ3.3) |
| Nhãn LLM (`llm-gemini-clean`, mốc trần) | 743 | `0.639` `[0.612; 0.665]`* | `0.681` `[0.652; 0.708]` | `0.648` `[0.603; 0.686]` | `0.690` `[0.652; 0.729]` | 22 câu không có nhãn LLM sạch (tính rỗng) |

*\*Lưu ý về nhãn `khac`: tập test có `0` câu dương cho `khac`. Cả `rule-v1.1` và `absa-tfidf-2.0` đều không đoán nhầm `khac` nên Macro-F1 chiều 2 chia cho 13 nhãn; `llm-gemini-clean` có dương giả `khac` nên `evaluate.py` tính `F1(khac) = 0.000` và chia cho 14 nhãn (nếu tính riêng trên 13 nhãn có dương thì Macro-F1 chiều 2 của LLM là `0.688`).*

Bản **không trọng số** trên đúng 1.002 câu:
- `rule-v1.1`: Chiều 2 Macro-F1 `0.553` / Micro-F1 `0.554` · Thái độ Macro-F1 `0.409` / Micro-F1 `0.544`.
- **`absa-tfidf-2.0`**: Chiều 2 Macro-F1 **`0.635`** `[0.604; 0.660]` / Micro-F1 **`0.624`** `[0.599; 0.646]` · Thái độ Macro-F1 **`0.584`** `[0.552; 0.611]` / Micro-F1 **`0.626`** `[0.602; 0.652]`.
- `llm-gemini-clean`: Chiều 2 Macro-F1 `0.642` / Micro-F1 `0.659` · Thái độ Macro-F1 `0.638` / Micro-F1 `0.689`.

### 6.2 Chi tiết 14 nhãn chiều 2 trên tập Test (có trọng số tầng)

| Nhãn chiều 2 | Dương (số câu) | P (`absa-tfidf-2.0`) | R (`absa-tfidf-2.0`) | F1 `absa-tfidf-2.0` [CI 95%] | F1 `rule-v1.1` | F1 `llm-gemini-clean` |
|---|---:|---:|---:|---:|---:|---:|
| `pin_sac` | 66 | 0.843 | 0.632 | `0.722` `[0.585; 0.829]` | 0.817 | 0.895 |
| `man_hinh` | 72 | 0.731 | 0.644 | `0.685` `[0.552; 0.821]` | 0.769 | 0.835 |
| `hieu_nang` | 96 | 0.671 | 0.815 | `0.736` `[0.651; 0.813]` | 0.727 | 0.812 |
| `camera` | 72 | 0.777 | 0.748 | `0.762` `[0.670; 0.837]` | 0.768 | 0.787 |
| `thiet_ke` | 89 | 0.550 | 0.614 | `0.580` `[0.474; 0.685]` | 0.498 | 0.757 |
| `do_ben` | 31 | 0.594 | 0.616 | `0.604` `[0.409; 0.755]` | 0.582 | 0.632 |
| `phan_mem` | 105 | 0.592 | 0.436 | `0.502` `[0.396; 0.603]` | 0.577 | 0.673 |
| `phan_cung_khac` | 71 | 0.442 | 0.634 | `0.521` `[0.397; 0.616]` | 0.524 | 0.666 |
| `gia` | 106 | 0.807 | 0.735 | **`0.770`** `[0.688; 0.843]` | 0.681 | 0.801 |
| `mua_ban` | 146 | 0.643 | 0.596 | **`0.619`** `[0.523; 0.694]` | 0.372 | 0.560 |
| `bao_hanh_sua_chua` | 37 | 0.930 | 0.364 | `0.523` `[0.306; 0.730]` | 0.588 | 0.555 |
| `may_chung` | 173 | 0.555 | 0.529 | **`0.542`** `[0.456; 0.624]` | 0.000 | 0.526 |
| `hang_nguoi_dung` | 101 | 0.582 | 0.516 | **`0.547`** `[0.438; 0.644]` | 0.000 | 0.452 |
| `khac` | 0 | — | — | — | — | 0.000 |

### 6.3 Chi tiết 4 lớp thái độ trên cặp khớp khía cạnh (có trọng số tầng)

| Thái độ | Dương (số câu, TF-IDF) | P (`absa-tfidf-2.0`) | R (`absa-tfidf-2.0`) | F1 `absa-tfidf-2.0` [CI 95%] | F1 `rule-v1.1` | F1 `llm-gemini-clean` |
|---|---:|---:|---:|---:|---:|---:|
| `tich_cuc` (Khen) | 177 | 0.438 | 0.845 | `0.577` `[0.511; 0.635]` | 0.477 | 0.696 |
| `tieu_cuc` (Chê) | 187 | 0.451 | 0.804 | `0.578` `[0.515; 0.634]` | 0.445 | 0.705 |
| `so_sanh` (So sánh) | 104 | 0.562 | 0.495 | **`0.526`** `[0.405; 0.629]` | 0.000 | 0.442 |
| `khong_danh_gia` (Không đánh giá) | 331 | 0.681 | 0.829 | `0.748` `[0.703; 0.791]` | 0.675 | 0.749 |
| **Macro-F1 / Micro-F1** | **712 cặp** | | | **`0.607` / `0.636`** | `0.399` / `0.539` | `0.648` / `0.690` |

**Đọc nhanh bảng kết quả & ma trận nhầm lẫn tập test (`data/danh_gia/absa-tfidf-2.0/`):**
1. **Không bị quá khớp (overfit):** điểm trên tập test người gán (`Macro-F1 14 = 0.624`, `Thái độ Macro-F1 = 0.607`) cao hơn hẳn OOF 5 vòng trên nhãn LLM (`0.532` và `0.556`), không có nhãn nào trong 13 nhãn có mặt bị sập về 0.
2. **Vượt trội luật mốc ở các nhãn ngữ nghĩa mở & câu so sánh:** `absa-tfidf-2.0` giải quyết nhóm nhãn luật bỏ trắng (`may_chung` `0.542`, `hang_nguoi_dung` `0.547`, `so_sanh` `0.526`) và thậm chí nhỉnh hơn nhãn LLM ở 4 nhãn (`mua_ban`, `may_chung`, `hang_nguoi_dung`, `so_sanh`) nhờ học gom thống kê ổn định qua nhiều lô LLM khác nhau.
3. **Điểm yếu rõ nhất để đối chiếu với BERT ở GĐ3.3:** trong 712 cặp khớp khía cạnh, Precision của `tich_cuc` (`0.438`) và `tieu_cuc` (`0.451`) thấp hơn đáng kể so với trần LLM (`0.628` / `0.656`) dù Recall rất cao (`0.845` / `0.804`). Ma trận tổ hợp thái độ cho thấy 50 cặp `khong_danh_gia` bị đoán thành `tich_cuc+khong_danh_gia` và 43 cặp bị đoán thành `tich_cuc+tieu_cuc+khong_danh_gia` — hậu quả đặc trưng của 56 bộ phân loại độc lập trên đặc trưng túi từ khi bình luận có nhiều vế.
4. **Ma trận theo máy × khía cạnh** để phục vụ phép kiểm sai số mô hình ở Q2–Q4 được xuất đầy đủ tại `data/danh_gia/absa-tfidf-2.0/nham_lan_may_khia_canh.csv` (ngoài git).

### 6.4 Phân tích 24 ví dụ đoán sai trên tập Test người gán (đã che tên `@[người dùng]`)

Trên 1.002 câu tập test, `absa-tfidf-2.0` khớp tuyệt đối toàn bộ tập nhãn ở **283/1.002 câu (28,2%)** và có sai khác ít nhất 1 cặp `(khía cạnh, thái độ)` ở **719 câu**. Dưới đây là **24 ví dụ thật tiêu biểu** chia theo 5 nhóm nguyên nhân (theo [đặc tả mô hình mục 5](dac-ta.md#5-chia-tập-và-chấm-điểm)):

| Nhóm nguyên nhân | Số ví dụ | Ví dụ thật trên tập test (rút gọn, đã che tên) | Đáp án người (`gold`) | Dự đoán `absa-tfidf-2.0` | Giải thích |
|---|---:|---|---|---|---|
| **1. Phủ định & 2 vế đối lập** | 5 | *"note 5 rất tốt nhưng màn hình tràn ra viền ko thix chút nào :3"* | `man_hinh:-, may_chung:+` | `man_hinh:0, man_hinh:+` | Từ *"rất tốt"* ở vế 1 lây sang `man_hinh:+`, mất phủ định *"ko thix"*. |
| | | *"iphone 7 mà zị thoii ko mua đâu... xấu tệ... có cấu hình mạnh hơn cũng ko mua"* | `mua_ban:0, thiet_ke:-` | `hieu_nang:+, mua_ban:-` | Giả định *"cấu hình mạnh hơn cũng ko mua"* bị đọc nhầm thành khen hiệu năng. |
| | | *"re hn dc xu nao ko anh hay tien ve may bay lo luon"* | `gia:0` | *(trống)* | Viết không dấu *"re hn"* kèm câu hỏi tu từ, mất tín hiệu `gia`. |
| | | *"Công nhận SS dạo này lười update cấu hình cho Note thật :3 chắc để dồn nguyên 1 series..."* | `hang:-, hieu_nang:-` | *(trống)* | Chê gián tiếp bằng *"lười update cấu hình"*, không dùng từ chê quen thuộc. |
| | | *"@[người dùng] 1280 ra lâu r nhưng vẫn quá tốt k có hiện tượng giật lag gì... 1 like cho nokia :v"* | `hang:+, hieu_nang:+, may_chung:+` | `hieu_nang:+, may_chung:+` | Bắt đúng phủ định kép *"k có giật lag"* nhưng sót `hang_nguoi_dung:+`. |
| **2. Mỉa mai, đùa, câu ngoài điện thoại** | 5 | *"mua nhiu đó có 2ngan đô rẻ vãi"* | *(không xác định)* | `gia:0/+/−` | Mỉa mai *"2 ngàn đô rẻ vãi"*, bật đồng thời cả 3 thái độ của `gia`. |
| | | *"Chỉ có ưu điểm là bám vân tay còn lại là hoàn hảo !!!!"* | *(không xác định)* | `may_chung:+` | Đảo nghĩa châm biếm *"ưu điểm là bám vân tay"*. |
| | | *"@[người dùng] đâj là í kiến của 1 ifan đâj s kkkkkk"* | *(người bình luận)* | `hang:0` | Cà khịa người bình luận khác nhưng từ *"ifan"* vẫn kích hoạt `hang_nguoi_dung`. |
| | | *"vãi màu vàng viền mà bạc có nhầm ko v..."* | `thiet_ke:0` | `thiet_ke:0, thiet_ke:-` | Câu hỏi ngạc nhiên có từ cảm thán *"vãi"* kéo thêm nhãn chê. |
| | | *"Sao có cái ứng dụng 1.1.1.1 dị ta"* | *(ngữ cảnh)* | `phan_mem:0` | Nhắc ứng dụng trong video, không phải đánh giá phần mềm máy. |
| **3. So sánh ngầm & trộn túi từ** | 4 | *"khong con nao qua con 1100"* | `may_chung:=` | *(trống)* | So sánh nhất không dấu *"khong con nao qua"*. |
| | | *"cũng như iphone lock thôi"* (cha: *"tuột nhanh vậy :(("*) | `pin_sac:=` | *(trống)* | Vừa so sánh *"cũng như"* vừa lệ thuộc ngữ cảnh pin ở câu cha. |
| | | *"mat du iphone 7 plus mat hon samsung galaxy s8... nhung iphone 7 plus no chay nhanh hon, muot ma hon..."* | `gia:=, hieu_nang:=` | `hang:0, hieu_nang:=/+, may_chung:0/=/+, thiet_ke:=` | Câu so sánh dài không dấu kích hoạt tràn 4 khía cạnh và 7 nhãn. |
| | | *"quan trọng ip nó dùng ổn định hơn anroid phần mềm tối ưu hơn. thiết kế cao cấp. linh kiện phụ tùng nó đại trà"* | `bao_hanh:+, hieu_nang:=, phan_mem:=, thiet_ke:+` | `hieu_nang:+, phan_mem:+, thiet_ke:+` | Bắt từ khen *"ổn định, tối ưu"* thay vì `so_sanh`, bỏ sót `bao_hanh`. |
| **4. Reply lệ thuộc bình luận cha** | 4 | *"@[người dùng] của bác dark phải ko :v"* (cha: *"note 3 lên 6.0.1 rồi nhé"*) | `phan_mem:0` | *(trống)* | `P(điện thoại) = 0.09`; nhánh `parent_text` chưa đủ kéo qua cổng `0.30`. |
| | | *"@[người dùng] ios là độc quyền của nhà táo rồi thì thế méo nào chạy được.."* | `phan_mem:0` | `hang:0` | Cụm *"nhà táo"* lấn át tín hiệu *"ios"* trong ngữ cảnh tranh luận. |
| | | *"Mở bằng passcode, không thích thì đem sửa"* (cha hỏi *"nhỡ camera bị hư"*) | `bao_hanh:0, phan_mem:0` | *(trống)* | Câu con ngắn, từ *"passcode"* ít gặp trong tập học. |
| | | *"@[người dùng] uk mà ở hàn giá note 7 củg chác lắm ."* (cha hỏi giá bên Hàn) | `gia:-` | *(trống)* | Teencode/sai chính tả *"củg chác"* (ý *"cũng chát"*). |
| **5. Bật thừa đa thái độ & nhãn hiếm `bao_hanh`** | 6 | *"ae đừng mua hàng của Click buy ko sẽ hối hận đó"* | `mua_ban:-` | `may_chung:-, mua_ban:0, mua_ban:-` | Đúng `mua_ban:-` nhưng bật thừa `mua_ban:0` và `may_chung:-`. |
| | | *"giờ e mới biết độ phân giải màn hình có thể thay đổi tuỳ thích được ất =)))"* | `man_hinh:0` | `man_hinh:0, man_hinh:+` | Biểu cảm `=)))` kéo thêm `man_hinh:+` trên câu thuần nhận xét. |
| | | *"vậy tính ra Samsung cũng thương VN mình chút chút."* | `hang:+` | `hang:0, hang:+` | Bật đồng thời `0` và `+` — nguyên nhân trực tiếp kéo Precision Khen xuống `0.438`. |
| | | *"ở VN bán là chính hãng bạn à, có galaxy gift BH rơi vỡ này nọ..."* | `bao_hanh:+, gia:0, mua_ban:0` | `hang:0, mua_ban:0` | Viết tắt *"BH rơi vỡ"* bị sót do mẫu dương `bao_hanh_sua_chua` rất ít. |
| | | *"apple đổi trả 12 tháng mà, clickbuy ra chương trình đó thì được đổi 2 con không :))" * | `bao_hanh:0` | `mua_ban:0` | Chính sách *"đổi trả 12 tháng"* nhầm sang `mua_ban`. |
| | | *"bóc được cái kính camera của iphone là cả vấn đề rồi. T thợ thay lưng còn chối vãi chưởng ra"* | `bao_hanh:-` | `camera:+, camera:-, thiet_ke:-` | Ngữ cảnh thợ sửa máy bị từ khóa *"kính camera"* kéo sang `camera`/`thiet_ke`. |

---

## 7. Hướng dẫn chạy tái lập từ đầu (`split-2.0` + `eval-1.0`)

Chạy từ thư mục gốc repo (môi trường `conda activate khdl`):

```zsh
# 1. Làm sạch nhãn LLM từ bản zip trong git -> data/labels/llm/lam_sach/ (181.290 dòng)
python -m src.labeling.clean_llm

# 2. Ghép 5 phần học dùng chung (split-2.0) + văn bản tầng 2 -> data/models/absa_tfidf/phan_hoc.jsonl (154.690 dòng)
python -m src.models.absa.dataset

# 3. Chạy 5 vòng CV chọn C, xử lý nhãn hiếm/minigame, tối ưu 56 ngưỡng & train bản chốt 100% -> artifacts/absa_tfidf/
python -m src.models.absa.tfidf --cs 0.3,1.0,3.0 --cap-minigame 30 --n-jobs 4

# 4. Đánh giá OOF 5 vòng (số liệu minh họa), bootstrap CI 95%, learning curve & xuất val_errors.csv
python -m src.models.absa.evaluate_val --learning-curve --n-boot 500

# 5. Vẽ lại 4 biểu đồ OOF vào docs/4-mo-hinh/hinh-absa-tfidf/
python -m src.models.absa.make_figures

# 6. Xuất dự đoán của absa-tfidf-2.0 (và rule-v1.1) trên 1.002 câu tập test -> data/models/absa_tfidf/
python -m src.models.absa.predict_test

# 7. Chấm chính thức trên tập test người gán bằng khung chung eval-1.0 -> data/danh_gia/
python -m src.models.evaluate --gold data/labels/nhan_binh_luan.jsonl --mau data/labels/mau_gop.jsonl \
  --split data/labels/split.json --pred data/models/absa_tfidf/test_predictions.jsonl \
  --model-version absa-tfidf-2.0 --output data/danh_gia/absa-tfidf-2.0

# 8. Thử tay mô hình bản chốt trên bình luận bất kỳ & chạy toàn bộ test
python -m src.models.absa.predict_cli
python -m pytest tests -q
```
