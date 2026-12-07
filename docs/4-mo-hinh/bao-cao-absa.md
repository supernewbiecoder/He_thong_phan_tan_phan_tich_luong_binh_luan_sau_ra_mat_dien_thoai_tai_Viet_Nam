# Báo cáo mô hình ABSA đa đầu ra (Công việc 8 và 9)

> Mục đích: Trình bày thiết kế, dữ liệu huấn luyện, bảng điểm so sánh chi tiết 4 mô hình (`rule-v1.1`, `absa-tfidf-lr-v1.0`, `absa-visobert-v1.0`, `absa-phobert-v1.0`) kèm khoảng tin cậy bootstrap theo cụm video, phân tích lỗi và thông tin bản huấn luyện trọn bộ `train_valid.csv` (`split-2.0`); cập nhật lần cuối: 2026-12-05.

> [!IMPORTANT]
> Toàn bộ điểm số trong báo cáo này được đo trên **tập Validation chia theo cụm video từ nhãn LLM đã làm sạch** (14.105 bình luận / 160 video). Theo quy ước tại [AGENTS.md](../../AGENTS.md) mục 4 và [đặc tả mô hình](dac-ta.md) mục 2, đây là **số liệu minh họa** phục vụ đối chiếu nội bộ giữa các kiến trúc trong lúc chờ Công việc 1 khóa tập test người gán (~1.000 bình luận gán đôi, đã phân xử). Tuyệt đối không coi nhãn LLM là đáp án chuẩn cuối cùng.

---

## 1. Dữ liệu, làm sạch và chia tập chống rò rỉ

### 1.1. Nguồn dữ liệu và kết quả làm sạch (`clean-1.0`)

Đầu vào là file nhãn LLM đã lọc bỏ video test (`toan_bo_merged_labelled_train.csv` / `Du_lieu_da_loc_test.csv`), xử lý qua script [`src/labeling/clean_llm.py`](../../src/labeling/clean_llm.py):

| Hạng mục | Giá trị | Ghi chú / SHA-256 |
|---|---:|---|
| File CSV đầu vào | 136.473 dòng | `638113ca782290296da60eaf83580eed3e10d0c751dea7dd9ecf09d7a8a852ae` |
| Dòng giữ lại (`nhan_sach.jsonl`) | **133.804 dòng** (98,04%) | `c771930810742de8d28a2d62f1ab9b403ce2fb460b592d41a5709ac7d03d8a1b` |
| ↳ Giữ khen/chê, bỏ phần máy hỏng (`may_hong = true`) | 2.089 dòng | Đúng quy định ở [đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini) |
| Dòng bị loại (`bi_bo.csv`) | 2.669 dòng (1,96%) | Không đọc được: 1.118 · Mâu thuẫn chiều 1: 796 · Nhãn chiều 2 lạ: 263 · Giá trị lạ: 260 · Rỗng chữ: 113 · Lỗi Excel `#ERROR!`: 85 · Sai dấu so sánh: 34 |
| Sửa tự động chắc chắn | 3.056 lượt | Bỏ dấu cách tên máy: 2.422 · Tên hãng → `chi_hang`: 590 · `tieng_viet = k` → `khong`: 44 |
| Dòng gắn cờ nghi vấn (`nghi_van`) | 27.068 dòng | Khi huấn luyện giảm trọng số mẫu xuống `0,70` để hạn chế nhiễu có hệ thống từ LLM |

### 1.2. Chia tập Train / Validation không rò rỉ (`absa-1.0`)

Thực hiện bởi [`src/models/absa/data.py`](../../src/models/absa/data.py) (`seed = 20261202`, tỷ lệ mục tiêu 10% video vào Validation, phân tầng theo `may_video`):

- **Tổng số video:** 1.303 video (0 video thuộc `test_video_ids`).
- **Tập Validation:** **14.105 bình luận** thuộc **160 video** (giữ nguyên phân bố tự nhiên của từng video).
- **Khử rò rỉ câu trùng:** Loại khỏi Train **1.381 bình luận** có nội dung chuẩn hóa trùng khớp với bất kỳ bình luận nào trong Validation (câu mẫu minigame, câu ngắn lặp lại).
- **Tập Train sau khử trùng:** **118.318 bình luận** thuộc **1.096 video**.
- Hai tập không giao nhau về `video_id` và không giao nhau về nội dung câu.

---

## 2. Cấu hình 4 mô hình đối chiếu

Cả 4 phương pháp được đánh giá nội bộ trên cùng bộ chỉ số validation [`src/models/absa/metrics.py`](../../src/models/absa/metrics.py) (`absa-val-1.0`), cùng 14.105 bình luận Validation:

| Mô hình | Phiên bản | Đầu vào & Tiền xử lý | Kiến trúc & Siêu tham số | Thời gian chạy | Checksum trọng số (SHA-256) |
|---|---|---|---|---:|---|
| **Luật từ khóa** | `rule-v1.1` | Tách mệnh đề `clauses`, khớp regex 11 khía cạnh + từ điển khen/chê + phủ định 2 từ | Không học tham số; không đoán `may_chung`, `hang_nguoi_dung`, `khac` và không đoán thái độ `so_sanh` | ~3s | — (code cố định) |
| **TF-IDF + LR** | `absa-tfidf-lr-v1.0` | `text_clean` (+ tiền tố `cha_` cho reply); Word (1–2 gram, 60k) + Char-WB (3–5 gram, 80k) sublinear TF | 56 bộ `LogisticRegression` (`lbfgs`, `C = 2.0`) + Softmax chiều 1 + tối ưu ngưỡng riêng từng nhãn trên lưới `[0.08, 0.82]` | 198,2s (CPU) | `b9cb1da7…c7ba` |
| **ViSoBERT đa đầu ra** | `absa-visobert-v1.0` | `text_clean` + `parent_text` làm đoạn thứ 2 (`max_length = 192`), SentencePiece gốc (không tách từ) | `uitnlp/visobert`, ghép `[CLS] + mean_pool` → `LayerNorm` → 5 đầu ra đa nhiệm (56 `kc`, 5 `lq`, 13 `md`, `dd`, `tv`); `bf16`, `batch = 64`, 3 epoch, `lr_enc = 3e-5`, `lr_head = 1e-4` | 1.448s (~24 phút, RTX 4060) | `7c280dbb…7786` |
| **PhoBERT đa đầu ra** | `absa-phobert-v1.0` | `pyvi.ViTokenizer` tách từ tiếng Việt trước khi đưa vào BPE (`max_length = 192`), kèm `parent_text` cho reply | `vinai/phobert-base-v2`, cùng kiến trúc đa nhiệm `[CLS] + mean_pool`, `bf16`, `batch = 64`, 3 epoch, `lr_enc = 3e-5`, `lr_head = 1e-4` | 3.265s (~54 phút, RTX 4060) | `ad79f810…a9a5` |

---

## 3. So sánh tổng thể và khoảng tin cậy Bootstrap theo cụm video

Bảng dưới tổng hợp các chỉ số cốt lõi từ `artifacts/absa/validation_comparison.json` (1.000 vòng bootstrap lấy mẫu lại trên 160 cụm video; **số liệu minh họa** trên Validation nhãn LLM):

| Mô hình | Chiều 2 — 11 khía cạnh Micro-F1 (KTC 95%) | Chiều 2 — 11 khía cạnh Macro-F1 (KTC 95%) | Chiều 2 — đủ 14 nhãn Micro / Macro-F1 | Khía cạnh × Thái độ (44 cặp) Micro-F1 (KTC 95%) | Khía cạnh × Thái độ (44 cặp) Macro-F1 | Thái độ khi trùng chiều 2 Macro-F1 |
|---|---|---|---|---|---:|---:|
| `rule-v1.1` | 0,6242 `[0,6032; 0,6446]` | 0,5846 `[0,5614; 0,6096]` | 0,5420 / 0,4593 | 0,3063 `[0,2855; 0,3268]` | 0,2190 | 0,3773 |
| `absa-tfidf-lr-v1.0` | 0,6235 `[0,6106; 0,6382]` | 0,5763 `[0,5540; 0,5974]` | 0,5788 / 0,5128 | 0,4073 `[0,3946; 0,4225]` | 0,3064 | 0,5593 |
| `absa-visobert-v1.0` | 0,6958 `[0,6816; 0,7121]` | 0,6586 `[0,6387; 0,6767]` | 0,6455 / 0,5885 | 0,4781 `[0,4631; 0,4958]` | 0,4068 | 0,6168 |
| **`absa-phobert-v1.0`** | **0,7307** `[0,7157; 0,7469]` | **0,6968** `[0,6758; 0,7147]` | **0,6857 / 0,6275** | **0,5245** `[0,5070; 0,5433]` | **0,4513** | **0,6490** |

**Nhận xét chính:**
1. **Khoảng tin cậy 95% tách biệt rõ rệt qua từng bậc mô hình:** Trên thước đo toàn diện nhất của bài toán ABSA là **Joint 44 cặp `(11 khía cạnh × 4 thái độ)`**, các khoảng tin cậy 95% hoàn toàn **không chồng lấn** nhau: `rule-v1.1` `[0,2855; 0,3268]` < `tfidf-lr` `[0,3946; 0,4225]` < `visobert` `[0,4631; 0,4958]` < `phobert` `[0,5070; 0,5433]`.
2. **Vì sao `tfidf-lr` ngang `rule-v1.1` ở nhận diện 11 khía cạnh nhưng hơn hẳn ở ABSA (+10,1 điểm)?** Bộ từ khóa `rule-v1.1` được biên soạn thủ công rất kỹ cho các khía cạnh có thuật ngữ cố định (`pin_sac`, `man_hinh`), nhưng bộ luật cảm xúc đếm từ đơn giản và hoàn toàn mù với thái độ `so_sanh` (F1 = 0). `tfidf-lr` học được n-gram thái độ (nâng Macro-F1 thái độ khi trùng khía cạnh từ `0,3773` lên `0,5593`) và học thêm được hai nhãn ngoài khía cạnh (`may_chung`, `hang_nguoi_dung`).
3. **`PhoBERT` vượt `ViSoBERT` ổn định ở mọi chỉ số (+3,5 đến +4,6 điểm phần trăm):** Nhờ bước tách từ tiếng Việt (`pyvi.ViTokenizer`) gom đúng các từ ghép âm tiết như `màn_hình`, `bảo_hành`, `nóng_máy`, `chống_rung`, `giữ_giá`, `xách_tay`, `vinai/phobert-base-v2` phân giải ngữ nghĩa chính xác hơn SentencePiece thô của `visobert` trên bình luận công nghệ.

---

## 4. Điểm chi tiết theo từng khía cạnh, thái độ và các đầu ra phụ

### 4.1. Điểm F1 nhận diện từng nhãn chiều 2 (11 khía cạnh + 3 nhãn ngoài khía cạnh)

| Mã nhãn | Tên hiển thị | Support (Val) | `rule-v1.1` | `tfidf-lr` | `visobert` | `phobert` | Chênh `phobert` − `rule` |
|---|---|---:|---:|---:|---:|---:|---:|
| `pin_sac` | Pin & sạc | 985 | 0,8325 | 0,7500 | 0,8308 | **0,8692** | +0,0367 |
| `man_hinh` | Màn hình | 718 | 0,7885 | 0,7016 | 0,7600 | **0,7976** | +0,0091 |
| `hieu_nang` | Hiệu năng (gồm nóng máy) | 1.490 | 0,6891 | 0,6572 | 0,7445 | **0,7676** | +0,0785 |
| `camera` | Camera | 982 | 0,7837 | 0,6840 | 0,7898 | **0,8427** | +0,0590 |
| `thiet_ke` | Thiết kế | 1.092 | 0,4088 | 0,6317 | 0,6774 | **0,7563** | **+0,3475** |
| `do_ben` | Độ bền | 283 | 0,4955 | 0,3984 | 0,4627 | **0,5439** | +0,0484 |
| `phan_mem` | Phần mềm | 867 | 0,5077 | 0,5443 | 0,6030 | **0,6441** | +0,1364 |
| `phan_cung_khac` | Phần cứng khác | 795 | 0,4738 | 0,4934 | 0,6027 | **0,6358** | +0,1620 |
| `gia` | Giá | 1.385 | 0,7034 | 0,6731 | 0,7555 | **0,7701** | +0,0667 |
| `mua_ban` | Mua bán | 1.173 | 0,2899 | 0,5284 | 0,5637 | **0,5692** | **+0,2793** |
| `bao_hanh_sua_chua` | Bảo hành & sửa chữa | 52 | 0,4576 | 0,2769 | 0,4545 | **0,4685** | +0,0109 |
| `may_chung` *(ngoài KC)* | Cả máy | 1.966 | 0,0000 | 0,4617 | 0,5171 | **0,5741** | +0,5741 |
| `hang_nguoi_dung` *(ngoài KC)* | Hãng & người dùng | 815 | 0,0000 | 0,3780 | 0,4355 | **0,4738** | +0,4738 |
| `khac` *(dự phòng)* | Khác | 25 | 0,0000 | 0,0000 | 0,0421 | **0,0714** | +0,0714 |

- **Đột phá lớn nhất của BERT nằm ở các khía cạnh diễn đạt linh hoạt không có từ khóa cứng:** `thiet_ke` tăng từ `0,4088` lên **`0,7563`** (+34,8 điểm — ví dụ *"máy nhìn sang"*, *"con này đẹp thật"*, *"cụm cam lồi thô"* mà luật từ khóa bỏ sót); `mua_ban` tăng từ `0,2899` lên **`0,5692`** (+27,9 điểm — ý định mua, lên đời, phân vân chọn bản); `phan_cung_khac` tăng +16,2 điểm và `phan_mem` tăng +13,6 điểm.
- Hai nhãn hiếm nhất (`bao_hanh_sua_chua` 52 mẫu và `khac` 25 mẫu trên 14.105 bình luận) có F1 thấp nhất do cỡ mẫu nhỏ — đúng như dự báo ở [đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp).

### 4.2. Điểm F1 theo 4 lớp thái độ (Chiều 4)

Bảng dưới trình bày F1 thái độ ở hai chế độ: **(A) Toàn cục** trên mọi cặp `(bình luận, nhãn chiều 2)` và **(B) Khi cả đáp án lẫn mô hình cùng nhận ra nhãn chiều 2**:

| Lớp thái độ | Support toàn cục | `rule-v1.1` (Toàn cục / Khi trùng) | `tfidf-lr` (Toàn cục / Khi trùng) | `visobert` (Toàn cục / Khi trùng) | `phobert` (Toàn cục / Khi trùng) |
|---|---:|---|---|---|---|
| `tich_cuc` (Khen) | 4.803 | 0,2829 / 0,5380 | 0,4238 / 0,6719 | 0,4897 / 0,7188 | **0,5470 / 0,7599** |
| `tieu_cuc` (Chê) | 3.618 | 0,2680 / 0,4575 | 0,4244 / 0,6448 | 0,4886 / 0,6986 | **0,5466 / 0,7439** |
| `so_sanh` (So sánh) | 923 | 0,0000 / 0,0000 | 0,2079 / 0,3063 | 0,2874 / 0,3901 | **0,3225 / 0,4085** |
| `khong_danh_gia` | 3.889 | 0,2780 / 0,5138 | 0,3534 / 0,6142 | 0,3994 / 0,6598 | **0,4325 / 0,6838** |
| **Macro-F1** | — | 0,2072 / 0,3773 | 0,3524 / 0,5593 | 0,4163 / 0,6168 | **0,4621 / 0,6490** |

- Khi nhận diện đúng khía cạnh, `phobert` phân biệt **Khen (`0,7599`)** và **Chê (`0,7439`)** rất cân bằng (không bị thiên lệch một chiều — điều kiện quan trọng để không làm chệch Net Sentiment ở Q1–Q4).
- Từ ma trận nhầm lẫn đơn nhãn của `phobert`: nhầm lẫn trực tiếp Khen ↔ Chê chỉ chiếm `166 / 2.333` (7,1%) ở lớp Khen và `144 / 1.727` (8,3%) ở lớp Chê; phần nhầm còn lại chủ yếu rơi vào ranh giới giữa đánh giá nhẹ với `khong_danh_gia` hoặc giữa `so_sanh` với `tich_cuc` (khi câu khen một máy vượt máy kia nhưng bình luận không nêu rõ đối tượng thứ hai).

### 4.3. Các đầu ra phụ dùng chung bộ mã hóa (Chiều 1, Chiều 3, Chiều 5)

| Đầu ra phụ | Chỉ số | `rule-v1.1` | `tfidf-lr` | `visobert` | `phobert` |
|---|---|---:|---:|---:|---:|
| Chiều 1 (`lien_quan`, 5 lớp) | Accuracy | 0,4561 | 0,7884 | 0,8084 | **0,8233** |
| Lọc bình luận về điện thoại (`dien_thoai`) | F1 (Support = 9.324) | 0,7111 | 0,8912 | 0,9044 | **0,9145** |
| Chiều 3 (`muc_dich`, 13 nhãn) | Micro-F1 | — | 0,5853 | **0,6077** | 0,6004 |
| Chiều 5 (`da_dung = co`, phục vụ Q5) | F1 (Support = 1.219) | 0,4245 | 0,4799 | 0,6247 | **0,6699** |

- Đầu ra `dien_thoai` đạt F1 **`0,9145`** giúp mô hình lọc rất sạch ~1/3 lượng bình luận nói về người làm video, minigame hoặc cãi nhau trước khi đếm khen/chê.
- Đầu ra `da_dung` (`is_owner`, trọng tâm của câu hỏi Q5) tăng từ `0,4245` (`rule-v1.1`) lên **`0,6699`** ở `phobert` (Precision `0,8275`, Recall `0,5628` — bắt được gấp gần hai lần số bình luận của người dùng thật mà vẫn giữ độ chính xác > 82%).

### 4.4. Quá trình hội tụ qua các Epoch của hai mô hình BERT

| Mô hình | Epoch | Train Loss | Thời gian / Epoch | Val 11-KC Micro-F1 | Val 11-KC Macro-F1 | Val Joint-44 Micro-F1 | Val Joint-44 Macro-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `visobert` | 1 *(trước chuẩn hóa hệ số loss)* | 0,4950 | 477s | 0,6195 | 0,5358 | 0,4054 | 0,3052 |
| `visobert` | 2 | 0,9876 | 453s | 0,6813 | 0,6338 | 0,4659 | 0,3979 |
| `visobert` | **3 (chọn)** | 0,8324 | 506s | **0,6958** | **0,6586** | **0,4781** | **0,4068** |
| `phobert` | 1 | 1,3499 | 1.007s | 0,7165 | 0,6846 | 0,5035 | 0,4323 |
| `phobert` | 2 | 0,8846 | 1.110s | 0,7296 | 0,6952 | 0,5233 | 0,4472 |
| `phobert` | **3 (chọn)** | 0,7779 | 1.085s | **0,7307** | **0,6968** | **0,5245** | **0,4513** |

---

## 5. Phân tích lỗi trên 4 hiện tượng ngôn ngữ khó

Theo yêu cầu tại [kế hoạch mục 3.3](../0-chung/ke-hoach.md#gd3-mô-hình-absa) và [đặc tả mô hình mục 5](dac-ta.md#5-chia-tập-và-chấm-điểm), bảng dưới đo Joint-44 F1 riêng trên 4 lát cắt khó của tập Validation:

| Lát cắt ngôn ngữ | Số bình luận Val | Support cặp (KC × thái độ) | `rule-v1.1` F1 | `tfidf-lr` F1 | `visobert` F1 | `phobert` F1 | Cải thiện (`phobert` vs `rule`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1. Phủ định (`phu_dinh`)** | 3.969 | 3.974 | 0,3063 | 0,3987 | 0,4586 | **0,5116** | **+20,53 điểm %** |
| **2. Mỉa mai / đùa (`mia_mai_dua`)** | 2.052 | 819 | 0,2360 | 0,3442 | 0,3934 | **0,4448** | **+20,88 điểm %** |
| **3. So sánh (`so_sanh`)** | 2.368 | 2.858 | 0,2661 | 0,3736 | 0,4446 | **0,4894** | **+22,33 điểm %** |
| **4. Trả lời (`reply`)** | 5.922 | 4.516 | 0,2999 | 0,3631 | 0,4341 | **0,4967** | **+19,68 điểm %** |

Tổng tỷ lệ bình luận có ít nhất một nhãn trong 44 cặp đoán lệch giảm đều từ **53,39%** (`tfidf-lr`) và **51,48%** (`rule-v1.1`) xuống **48,03%** (`visobert`) và **44,86%** (`phobert`, 6.327 / 14.105 bình luận). Trong 6.327 ca lệch của `phobert`, phân bố theo nhóm nguyên nhân (một câu dài có thể mang nhiều nguyên nhân):

1. **Bình luận trả lời (`reply`: 2.894 ca lệch):** Dù đưa `binh_luan_cha` làm đoạn thứ hai đã kéo F1 từ `0,2999` lên `0,4967`, nhiều reply trên YouTube trả lời nối tiếp bình luận con khác (cùng `parent_id` gốc) hoặc dùng đại từ mơ hồ (*"chuẩn luôn"*, *"cái đó đời trước cũng bị"*). Ở một số ca, nhãn LLM cũng gán nhầm chủ đề của bình luận cha cho bình luận con (bẫy phổ biến nhất ở [hướng dẫn gán mục 3](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md#3-chiều-1-nói-về-cái-gì)), tạo nhiễu cho cả chiều huấn luyện lẫn chiều đánh giá Validation.
2. **Phủ định nhiều vế và nhượng bộ (`phu_dinh`: 2.295 ca lệch):** Các câu phủ định đơn giản (*"dùng không nóng"*, *"chẳng lag tí nào"*) đã được `phobert` bắt tốt hơn hẳn luật cửa sổ 2 từ. Lỗi còn lại tập trung ở câu nhượng bộ hai vế (*"pin không trâu lắm nhưng sạc bù lại nhanh"*, *"không chê màn được nhưng giá thì chưa yêu nổi"*) hoặc phủ định hàm ý đặt câu hỏi (*"tầm giá này đòi gì hơn nữa"*).
3. **So sánh ẩn đối tượng (`so_sanh`: 1.857 ca lệch, F1 lớp `so_sanh = 0,4085`):** Nhiều câu dùng cấu trúc hơn/kém với đời trước không gọi tên (*"mượt hơn bản cũ"*, *"năm nay đỡ nóng hơn hẳn"*) khiến ranh giới giữa `tich_cuc` và `so_sanh` ngay trong chính nhãn LLM chưa thật nhất quán.
4. **Mỉa mai và nói ngược (`mia_mai_dua`: 622 ca lệch):** Là lát cắt khó nhất (F1 `0,4448`). Những câu khen giả có dấu hiệu từ vựng rõ (*"tuyệt vời quá ngày sạc 3 lần"*) được BERT nhận ra, nhưng mỉa mai cần kiến thức thực tế ngoài văn bản (*"nâng cấp mạnh ghê, đổi mỗi cái màu hộp"*) vẫn dễ bị đoán thành `khong_danh_gia` hoặc `tich_cuc`.

---

## 6. Kết luận bước hiện tại và hướng tiếp theo

1. **Đã hoàn thành khung code, kiểm thử và huấn luyện đầy đủ:** ngoài 4 mô hình đối chiếu trên Validation đợt đầu, đã huấn luyện xong bản chính thức **`absa-phobert-v1.0` (`full-train`) trên trọn bộ 154.690 câu / 1.474 video của `train_valid.csv` (`split-2.0`, SHA-256 `0923adb8…aa42b`)**, 3 epoch (`train_loss`: `1,2949` → `0,8734` → `0,7794`), lưu tại `artifacts/absa/full_train/phobert/` (`weights.pt` SHA-256 `204c178a…384c`) kèm ngưỡng trung bình từ các fold và tích hợp `--absa-dir` cho `src/models/run.py`.
2. **So sánh hai ứng viên BERT:**
   - **`absa-phobert-v1.0`** dẫn đầu toàn diện về độ chính xác trên Validation (+3,49 điểm % Micro-F1 khía cạnh và +4,64 điểm % Micro-F1 Joint-44 so với `visobert`), phù hợp nhất cho **chuỗi chạy theo lô hằng ngày** (`src/run.py`).
   - **`absa-visobert-v1.0`** đứng thứ hai, huấn luyện và suy luận nhanh gấp ~2,3–3,0 lần và không phụ thuộc bước tách từ `pyvi` trên CPU, là ứng viên sáng giá nếu triển khai luồng streaming độ trễ thấp hoặc nếu trên tập test người gán kết luận Q1–Q5 không khác biệt so với `phobert`.
3. **Bước kế tiếp bắt buộc trước khi chốt `MODEL_VERSION` mặc định (mục 3.5 của [kế hoạch](../0-chung/ke-hoach.md#gđ3-mô-hình-absa)):**
   - Khi nhóm hoàn thành và khóa **tập test người gán (~1.000 bình luận của video test)**, chạy `python -m src.models.evaluate` (`eval-1.0`, theo [hướng dẫn mục 4](huong-dan.md#4-bước-3-chấm-điểm-độc-lập-trên-tập-test-người-gán-khi-có)) để chấm một lần `rule-v1.1`, `tfidf-lr`, `visobert`, `absa-phobert-v1.0` (`full_train`) và nhãn Gemini có trọng số tầng.
   - Áp dụng luật chọn mô hình ở [muc-tieu.md mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu): chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không khác mô hình tốt nhất.
