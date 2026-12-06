# Đặc tả khai thác thêm từ dữ liệu bình luận

> Mục đích: Quy định các phép đo khai thác thêm từ dữ liệu đã có (like, chuỗi trả lời, người viết, tuổi tài khoản, thời gian, chữ bình luận, nhãn PhoBERT) mà không huấn luyện mô hình mới: đo gì, tính thế nào, ngưỡng, đầu ra, giới hạn; cập nhật lần cuối: 2026-11-28.

Dữ liệu v4 có nhiều thông tin mà Q1–Q5 chưa dùng tới: lượt like, chuỗi trả lời, một người viết dưới video của những máy nào, tuổi tài khoản, giờ đăng, giá được nhắc trong chữ. Đặc tả này quy định cách rút các thông tin đó ra thành số. Không phép đo nào cần huấn luyện mô hình. Có ba cách làm:
- đếm thẳng trên thông tin của bình luận;
- dùng lại nhãn PhoBERT đã chạy;
- dùng luật trên chữ, hay phép gom cụm không cần nhãn.

Phần này không thay Q1–Q5. Kết quả dùng vào bốn việc: chọn phạm vi phân tích (quyết định 5), gợi ý bộ loại lỗi cho Q5, thêm phép thử độ nhạy, và viết báo cáo. Kết quả lần chạy nằm ở [báo cáo khai thác thêm](bao-cao-kham-pha.md).

## 1. Đầu vào

| File | Lấy gì |
|---|---|
| `data/processed/comments.jsonl` (đầu ra tầng 2) | `like_count`, `reply_count`, `parent_id`, `author_hash`, `author_channel_created_at`, `author_subscriber_count`, `author_video_count`, `author_is_creator`, `published_at`, `model` (máy của video), `video_id`, `text_clean`, `text_norm`, `clauses`, `emojis`, `is_spam`, `is_vietnamese` |
| `data/aspect_mentions.jsonl` (đầu ra bước suy luận) | Mỗi nhận xét: máy được nhắc, nhãn chiều 2 (`aspect`), thái độ, mục đích, người đã dùng, `clause_idx`, `days_since_launch` |
| `config/pipeline.yaml` | Tên máy, ngày ra mắt, đối thủ khai báo (`rivals`) |

Code không đọc `author_name`. Lệnh chạy ghi số dòng và SHA-256 của từng file vào manifest.

**Bình luận hợp lệ:** có `is_vietnamese = true`, `is_spam = false` và `author_is_creator = false`. Mọi phép đo chỉ dùng bình luận hợp lệ. Có hai ngoại lệ đếm trên mọi bình luận: chủ kênh trả lời và độ phủ reply (mục 3.4).

**Hãng của máy** lấy theo chữ đầu tiên trong tên máy ở danh mục:
- iPhone → Apple;
- Samsung, Galaxy → Samsung;
- Xiaomi, Redmi, Poco → Xiaomi;
- Google, Pixel → Google;
- Oppo, Vivo, Huawei, Honor, Realme, OnePlus, Sony, LG, HTC giữ nguyên tên;
- chữ khác, hay máy không có tên → `Khác`.

**Máy của video** có thể gồm nhiều máy (`a|b`), ở video so sánh. Tuổi tài khoản và giá thì tính cho từng máy. Khán giả chung, trùng hãng (mục 3.2) và tuần kể từ ra mắt (mục 3.4) chỉ dùng video một máy. Hãng của video lấy theo máy đầu tiên.

## 2. Hai loại số

- **Số đếm trực tiếp** (mục 3.1–3.4): chỉ dùng thông tin của bình luận, không dùng nhãn mô hình. Số vẫn phụ thuộc cờ spam và cờ tiếng Việt của tầng 2, mà hai cờ này là luật.
- **Số liệu minh họa** (mục 3.5–3.14): dùng nhãn PhoBERT `absa-phobert-v1.0`, chưa kiểm chứng trên nhãn người, hay dùng luật trên chữ chưa duyệt tay. Báo cáo phải ghi đúng chữ "số liệu minh họa".

Đơn vị khen chê giống Q1–Q5: một bộ (bình luận, máy được nhắc, nhãn, thái độ), trong đó thái độ là `tich_cuc` hay `tieu_cuc`. Bộ trùng chỉ tính một lần. Nhận xét không có máy được nhắc thì bỏ.

Theo [thuật ngữ của bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md#thuật-ngữ), *nhãn* ở đặc tả này là nhãn chiều 2: 11 **khía cạnh** (`ASPECTS` trong `src/labeling/final_labels.py`) và 2 nhãn ngoài khía cạnh `may_chung`, `hang_nguoi_dung`. Chữ *khía cạnh* chỉ dùng cho 11 khía cạnh.

**Net** = 100 × (khen − chê) / (khen + chê), đi từ −100 tới +100.

## 3. Các phép đo

### 3.1 Mức tập trung người viết và video

Đếm số bình luận hợp lệ của từng người viết (theo `author_hash`), và của từng video. Báo các số sau:
- số người viết, hay số video;
- tỷ lệ người viết chỉ có 1 bình luận;
- phần bình luận thuộc về 1% và 10% người viết (hay video) nhiều bình luận nhất;
- trung vị và số lớn nhất.

Không ghi `author_hash` ra file.

### 3.2 Khán giả chung giữa các máy

Khán giả của máy m là tập người viết có ít nhất một bình luận hợp lệ dưới video **chỉ nói về m**. Chỉ xét máy có từ 1.000 người viết.

Video so sánh nhiều máy bị bỏ ở mục này. Người bình luận dưới video "A vs B" tự động thành khán giả của cả A và B, nên hai máy trùng nhau một cách máy móc. Ở lần chạy đầu (còn tính video so sánh), ba cặp đứng đầu và 5 trong 10 cặp đầu là cặp của video so sánh, dù bình luận dưới video nhiều máy chỉ chiếm 1,5%.

Độ trùng của hai máy tính bằng **Jaccard**: số người viết chung chia cho số người viết của cả hai máy gộp lại (|A ∩ B| / |A ∪ B|). Báo các số sau:
- 15 cặp máy trùng nhiều nhất.
- 5 máy trùng nhiều nhất với mỗi máy, gọi là "hàng xóm", và tỷ lệ hàng xóm cùng hãng.
- Với máy khai đối thủ trong `rivals`: bao nhiêu đối thủ khai báo nằm trong 5 hàng xóm. Kèm trung vị Jaccard của các cặp đối thủ khai báo so với các cặp còn lại.
- Bản đồ nhiệt cho 25 máy nhiều người viết nhất. Thứ tự máy trên bản đồ lấy theo phân cụm thứ bậc: kiểu average linkage, khoảng cách là 1 − Jaccard.
- Theo hãng:
  - tỷ lệ người viết bình luận dưới video của ít nhất 2 hãng (không tính `Khác`), cũng chỉ tính video một máy;
  - với các hãng có từ 1.000 người viết: phần trăm người viết của hãng A cũng viết dưới video hãng B.

Giới hạn: hai máy cùng được một kênh review thì khán giả của kênh đó trùng sẵn. Kho chung chưa có `videos.jsonl`, nên chưa tách được ảnh hưởng của kênh.

### 3.3 Tuổi tài khoản và kênh của người viết

Tuổi tài khoản là `published_at` trừ `author_channel_created_at`, tính bằng ngày. Chia thành các nhóm: dưới 7 ngày, 7–30 ngày, 30 ngày tới 1 năm, 1–3 năm, trên 3 năm. Tuổi âm đếm riêng, coi là lỗi dữ liệu.

**Tài khoản mới:** dưới 30 ngày tuổi lúc viết bình luận. Báo các số sau:
- phân bố chung và tuổi trung vị;
- theo máy của video, với máy có từ 1.000 bình luận biết tuổi tài khoản: tỷ lệ bình luận từ tài khoản mới, kèm 10 máy có tỷ lệ cao nhất.

**Kênh của người viết:** số người đăng ký (`author_subscriber_count`) và số video (`author_video_count`) của kênh người viết, lấy lúc crawler chạy. Chia mỗi số thành các nhóm: 0, 1–9, 10–99, 100–999, 1.000–99.999, từ 100.000. **Kênh trống** là kênh có 0 video và 0 người đăng ký. Báo các số sau:
- phân bố hai số trên bình luận biết thông tin kênh;
- phần bình luận từ kênh trống;
- theo máy của video, với máy có từ 1.000 bình luận biết thông tin kênh: tỷ lệ bình luận từ kênh trống, kèm 10 máy có tỷ lệ cao nhất.

Tuổi tài khoản và kênh trống chỉ là dấu hiệu cho Q6. Không gắn cờ, không kết luận có seeding.

### 3.4 Nhịp thời gian, chủ kênh, độ phủ reply

- **Giờ và thứ trong tuần** theo giờ Việt Nam (UTC+7).
- **Ngày kể từ ra mắt:** chỉ xét video một máy, máy có ngày ra mắt. Báo phần bình luận theo tuần 1–4 và ngày trung vị.
- **Độ trễ trả lời:** thời điểm reply trừ thời điểm bình luận gốc, tính bằng giờ. Chỉ xét reply có bình luận gốc hợp lệ trong dữ liệu. Báo trung vị, phân vị 75 và 90, và tỷ lệ reply trong 1 giờ, 1 ngày, 7 ngày.
- **Chủ kênh trả lời** (đếm trên mọi bình luận có `author_is_creator = true`): số bình luận, phần là reply, số video có chủ kênh trả lời trên số video có bình luận, trung vị số bình luận của chủ kênh trong các video đó.
- **Độ phủ reply** (đếm trên mọi bình luận): số reply lấy được chia cho tổng `reply_count` của các bình luận gốc.

### 3.5 Độ đủ dữ liệu theo máy

Dùng đúng ngưỡng của code Q1–Q5 (`InferenceSettings` trong `src/analysis/questions.py`): ít nhất 30 lượt khen chê, 20 video, và 20 **video hiệu dụng**. Số video hiệu dụng = (Σ nᵥ)² / Σ nᵥ², với nᵥ là số lượt khen chê ở video v. Một video chiếm gần hết thì số này gần bằng 1.

Với mỗi máy được nhắc, báo:
- số lượt khen chê, số video, số video hiệu dụng;
- có đủ cho Q1 khi gộp 4 tuần không;
- bao nhiêu tuần trong 4 tuần đủ, với tuần = `days_since_launch` // 7 + 1;
- hai nửa (tuần 1–2 và 3–4) có cùng đủ không;
- khía cạnh nào trong 11 khía cạnh đủ.

Hai máy cùng đủ ở một khía cạnh thì so được ở khía cạnh đó (Q3, Q4). Số này chỉ để bàn quyết định 5, không đổi code Q1–Q5.

### 3.6 Net theo bốn cách đếm

Với máy được nhắc có từ 300 lượt khen chê, tính Net theo bốn cách:
1. **bình thường;**
2. **mỗi người một phiếu:** mỗi bộ (người viết, máy, nhãn, thái độ) chỉ tính một lần;
3. **theo like:** mỗi lượt có trọng số 1 + `like_count`, tức người viết cộng những người bấm like;
4. **bỏ tài khoản mới** (mục 3.3). Bình luận không biết tuổi tài khoản thì giữ.

Báo các số sau:
- Net theo cả bốn cách;
- với mỗi cách 2, 3, 4: trung vị và lớn nhất của chênh lệch tuyệt đối so với cách 1, số máy chênh từ 5 điểm trở lên, danh sách máy đổi dấu;
- theo nhãn: like trung bình của một lượt khen và của một lượt chê, cùng tỷ lệ lượt có ít nhất 1 like.

Giới hạn: like là con số lúc lấy dữ liệu, bình luận cũ có nhiều thời gian tích like hơn. Vì vậy chỉ so các cách đếm trong cùng một máy, không so like giữa các máy.

### 3.7 Phản bác trong chuỗi trả lời

Xét các cặp (reply, bình luận gốc) cùng có lượt khen chê về cùng một (máy, nhãn):
- **đồng tình:** mỗi bên chỉ có một thái độ, và hai bên cùng thái độ;
- **phản bác:** mỗi bên chỉ có một thái độ, và hai bên ngược thái độ;
- **lẫn:** một bên vừa khen vừa chê.

Tỷ lệ phản bác = phản bác / (phản bác + đồng tình). Báo chung, theo nhãn và theo hãng của video, chỉ báo những nhóm có từ 100 cặp. Đây là cách gần đúng: reply có thể phản bác lý do mà không phản bác thái độ.

### 3.8 Mục đích bình luận

Mục đích là nhãn cấp bình luận của PhoBERT (đầu `md`). Nhãn này chỉ có ở bình luận có ít nhất một nhận xét. Báo các số sau:
- Theo hãng của video (hãng có từ 1.000 bình luận): phần bình luận có từng mục đích.
- `tranh_luan` và `cong_kich`: tỷ lệ ở reply so với ở bình luận gốc.
- `hoi`, `de_nghi`, `bao_loi`: **độ nâng** theo nhãn.
  - Cách tính: lấy phần của nhãn đó trong các cặp (bình luận, nhãn) có mục đích đó, chia cho phần của nhãn trong mọi cặp.
  - Độ nâng lớn hơn 1 nghĩa là nhãn đó được hỏi (hay được đề nghị, bị báo lỗi) nhiều hơn mức chung.
  - Chỉ báo nhãn có từ 30 cặp mang mục đích đó.

### 3.9 Người đã dùng và người chưa dùng

Theo nhãn, tính Net của các lượt do người đã dùng viết (`is_owner = true`) và Net của các lượt còn lại. Chỉ báo nhãn mà mỗi bên có từ 100 lượt. Đầu `dd` của PhoBERT, phần đoán người đã dùng, chưa được chấm trên nhãn người.

### 3.10 Giá được nhắc

Luật chạy trên `text_norm` (chữ thường, giữ số và đơn vị):
- số đi với đơn vị triệu: `25tr`, `30 triệu`, `20 củ`, `33,9 triệu`. Số dính liền sau đơn vị là phần lẻ: `1tr5` = 1,5;
- số đủ ba nhóm nghìn: `33.990.000` = 33,99;
- số nghìn từ 4 chữ số trở lên: `33990k` = 33,99;
- chỉ giữ giá từ 1 tới 100 triệu.

Mỗi bình luận chỉ có một mức giá: lấy trung vị các số tìm được trong bình luận. Máy của mức giá xác định như sau:
- bình luận gọi tên đúng một máy (bộ nhận tên `BoNhanMay`): máy đó;
- không gọi tên máy nào: máy của video, nếu video chỉ về một máy;
- gọi tên từ 2 máy: không gán.

Báo theo máy có từ 30 bình luận có giá: số bình luận, trung vị, phân vị 25 và 75. Giá được nhắc có thể là giá cũ, giá của máy khác, hay ngân sách của người viết. Luật này chưa được duyệt tay.

### 3.11 Lên đời

Luật chạy trên chữ đã bỏ dấu (`gap_chu`), có hai mẫu:
- "[lên đời | đổi | chuyển | nâng cấp | up | nhảy] [máy] từ A (lên đời | lên | sang | qua) B". Động từ đứng trước "từ" không bắt buộc, để bắt cả câu "mình từ ip11 lên 15 pro max";
- "bỏ A sang/qua B".

A và B mỗi bên tối đa 40 ký tự, chỉ gồm chữ, số, dấu cách và dấu "+". Mỗi bên lấy máy đầu tiên mà `BoNhanMay` tìm thấy. Bên chỉ ghi số đời (vd "từ ip11 lên 15 pro max") thì ghép thêm chữ đầu trong tên máy của bên kia ("iphone 15 pro max") rồi tìm lại. Hai bên ra cùng một máy thì bỏ câu đó.
- **Cặp máy (A → B):** cần cả hai bên có tên máy.
- **Cặp hãng:** lấy hãng của máy. Bên nào không có tên máy thì lấy hãng theo từ chỉ hãng đầu tiên trong đoạn đó: iphone, ip, apple → Apple; samsung, ss, galaxy → Samsung; xiaomi, redmi, poco → Xiaomi; pixel, google → Google; tên các hãng khác giữ nguyên. Nhờ vậy câu "chuyển từ iphone sang samsung" vẫn được tính vào bảng hãng. Bên chỉ ghi số đời mà vẫn không ra máy thì coi là cùng hãng với bên kia.

Báo:
- các cặp máy có từ 5 lần;
- bảng hãng → hãng, và phần đổi hãng.

### 3.12 Máy được nhắc cùng nhau

Xét các bình luận gọi tên từ 2 máy trở lên (`BoNhanMay`). Mỗi cặp máy tính một lần mỗi bình luận. Báo:
- 20 cặp nhiều nhất, phần cặp cùng hãng, phần cặp là đối thủ khai báo;
- như trên, nhưng riêng các bình luận có nhận xét `so_sanh`.

Phép đo này chỉ đếm cặp, không biết bên nào hơn. Q3b vẫn chờ Công việc 10.

### 3.13 Cụm lời chê, gợi ý bộ loại lỗi cho Q5

**Tài liệu đầu vào:**
- Lấy các lượt chê (`tieu_cuc`) do người đã dùng viết, hay của bình luận có mục đích `bao_loi`.
- Chỉ lấy 10 nhãn: 9 khía cạnh `pin_sac`, `man_hinh`, `hieu_nang`, `camera`, `thiet_ke`, `do_ben`, `phan_mem`, `phan_cung_khac`, `bao_hanh_sua_chua`, và nhãn `may_chung`.
- Mỗi cặp (bình luận, nhãn) là một tài liệu, nội dung là `text_norm` của mệnh đề bằng chứng (`clauses[clause_idx]`).

**Cách gom, làm riêng cho từng nhãn:**
1. Đổi chữ thành vector bằng TF-IDF: từ 1–2 âm tiết, bỏ số, `min_df` 5, `max_df` 0,5. Bỏ các từ dừng (`STOPWORDS` trong code): âm tiết hư, đại từ, trợ từ, từ chung như "máy", "dùng", tên hãng, và token thay thế (`url`, `email`, `phone`, `user`). Giữ "không", "chưa", vì lỗi hay được tả bằng phủ định ("không sạc được").
2. Gom cụm bằng NMF, khởi tạo `nndsvd`, `random_state` 0.
3. Số cụm: 6 nếu có từ 500 tài liệu, 4 nếu có 200–499, 3 nếu có 100–199. Dưới 100 tài liệu thì bỏ nhãn đó.
4. Mỗi tài liệu vào cụm có trọng số lớn nhất.

Báo cỡ cụm và 8 cụm từ đặc trưng của mỗi cụm. Đây chỉ là gợi ý để người đặt tên và chốt bộ loại lỗi (việc 4.4 trong kế hoạch), chưa phải bộ loại lỗi.

### 3.14 Emoji

Báo:
- phần bình luận hợp lệ có emoji;
- 10 emoji gặp nhiều nhất;
- 5 emoji gặp nhiều nhất ở bình luận chỉ khen, và ở bình luận chỉ chê (theo nhãn PhoBERT).

## 4. Đầu ra

Phần này là bước `kham_pha` của chuỗi theo lô (`python -m src.run`, sau bước phân tích, trước bước nạp DB; [luồng xử lý](../0-chung/luong-xu-ly.md)). Bước đó chạy trên đúng file tầng 2 và file nhận xét của chuỗi. Chạy riêng thì dùng `python -m src.analysis.explore_run`. Cả hai cách ghi vào `data/kham_pha/` (nằm ngoài git):

| File | Có gì |
|---|---|
| `kham_pha.json` | Mọi số ở mục 3. Chỉ có số đếm, mã và tên máy, hãng, nhãn, cụm từ. Không có chữ bình luận, `author_hash` hay `comment_id` |
| `mau_duyet.json` | Danh sách `comment_id` để duyệt tay: mẫu giá, mẫu lên đời, mẫu của từng cụm lời chê, các lời chê nhiều like nhất |
| `kham_pha.manifest.json` | Giờ tính (`run_at`), file vào (số dòng, SHA-256), SHA-256 của hai file ra, phiên bản, tham số (`limit`), phiên bản thư viện |

Lệnh `python -m src.analysis.explore_figures` vẽ hình từ `kham_pha.json` vào `docs/5-phan-tich/hinh-kham-pha/`. Hình chỉ chứa số tổng hợp, nên được commit.

`kham_pha.json` được nạp vào collection `explore_results` của MongoDB, bằng bước `nap_db` của `python -m src.run` (khi file đã có) hay `python -m src.storage.load_db --explore …` ([tầng 6 mục 4.9](../6-luu-tru/dac-ta.md#49-collection-explore_results-kết-quả-khai-thác-thêm-thêm-2811)). Bộ nạp đọc thêm manifest cạnh file, nếu SHA-256 của `kham_pha.json` ghi trong manifest khớp với file, để dashboard ghi giờ tính, số dòng đầu vào và cờ chạy thử (`limit`). Tab "Khai thác thêm" của dashboard hiện nguyên các số đó ([tầng 7](../7-hien-thi/huong-dan.md)). Trường `number_kinds` của file quyết định thẻ nào mang chip "Số liệu minh họa".

Chạy lại cùng đầu vào thì ra cùng kết quả, trừ thời điểm chạy ghi trong manifest.

## 5. Quyền riêng tư

- Không đọc `author_name`. `author_hash` chỉ được đổi thành số thứ tự trong bộ nhớ để đếm, không ghi ra file.
- Không ghi chữ bình luận ra file.
  - File mẫu duyệt chỉ có `comment_id`. Người duyệt tự tra chữ trong file tầng 2.
  - Muốn đưa bình luận mẫu vào báo cáo thì phải có người duyệt trước, như Q2.
- Cụm từ đặc trưng của cụm lời chê là thống kê trên ít nhất 5 tài liệu, không phải câu của một người.
- Chỉ `kham_pha.json` được nạp vào MongoDB. `mau_duyet.json` không được nạp. Bộ nạp từ chối file có trường chữ bình luận hay định danh (`comment_id`, `author_hash`, `text`…).

## 6. Ngoài phạm vi

- Không tính Q1–Q5, không sửa `config/analysis.yaml` hay code Công việc 12 (quyết định 5 chốt 28/11 là giữ bộ đang có).
- Không gắn cờ Q6. Ba cờ trùng câu, dán nhiều video và đăng dồn đã có ở PR #2 (`/api/q6`).
- Dashboard không tính thêm phép đo nào ngoài các phép đo ở mục 3. Nhóm chưa chọn phép đo nào dùng chính thức, nên tab "Khai thác thêm" hiện đủ cả.
- Không dùng thông tin kênh hay lượt xem, vì `videos.jsonl` chưa có trong kho chung.

## 7. Phiên bản

Hằng `EXPLORE_VERSION` nằm trong `src/analysis/explore_run.py`, hiện là `explore-1.0`. Đổi kết quả của dù chỉ một số thì tăng số nhỏ. Đổi trường đầu ra thì tăng số lớn.

## 8. Luật ↔ code

| Mục | File | Hàm |
|---|---|---|
| 1 (hãng, bình luận hợp lệ, đối thủ, máy của video) | `src/analysis/explore_metadata.py` | `brand_of`, `is_valid_comment`, `read_rival_pairs`, `video_models`, `single_model` |
| 3.1 | `src/analysis/explore_metadata.py` | `concentration` |
| 3.2 | `src/analysis/explore_metadata.py` | `shared_audience`, `brand_overlap` |
| 3.3 | `src/analysis/explore_metadata.py` | `account_age_days`, `age_bucket`, `account_age_summary`, `channel_bucket`, `channel_summary` |
| 3.4 | `src/analysis/explore_metadata.py` | `time_parts`, `rhythm_summary`, `reply_delay_summary`, `creator_summary` |
| 3.5 | `src/analysis/explore_opinions.py` | `data_sufficiency` |
| 3.6 | `src/analysis/explore_opinions.py` | `net`, `net_variants`, `likes_by_aspect` |
| 3.7 | `src/analysis/explore_opinions.py` | `rebuttal` |
| 3.8 | `src/analysis/explore_opinions.py` | `purposes_summary` |
| 3.9 | `src/analysis/explore_opinions.py` | `owner_gap` |
| 3.10 | `src/analysis/explore_text.py` | `find_prices`, `price_target`, `price_summary` |
| 3.11 | `src/analysis/explore_text.py` | `find_upgrades`, `brand_word`, `upgrade_summary` |
| 3.12 | `src/analysis/explore_text.py` | `pairs_named`, `co_mention_summary` |
| 3.13 | `src/analysis/explore_text.py` | `defect_clusters` |
| 3.14 | `src/analysis/explore_text.py` | `emoji_summary` |
| 4 | `src/analysis/explore_run.py`, `src/analysis/explore_figures.py` | `run`, `main`; `draw_all` |
| 4 (bước trong chuỗi) | `src/run.py` | `chay`, bước `kham_pha` |
