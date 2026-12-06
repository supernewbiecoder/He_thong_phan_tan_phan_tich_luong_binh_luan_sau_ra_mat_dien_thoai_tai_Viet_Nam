# Đọc hiểu dự án từ đầu

> Mục đích: Giúp người chưa theo dự án hiểu được từng phần trong một lần đọc: dự án hỏi gì, dữ liệu đi qua những bước nào, mỗi quyết định dựa vào số nào và nguồn ở đâu, kết quả nói được gì, điểm yếu nào phải tự nói trước, và trả lời các câu hỏi khó; cập nhật lần cuối: 2026-11-28.

Tài liệu này viết cho người sắp trình bày dự án trước thầy, hay người mới vào nhóm. Đọc từ trên xuống mất khoảng 40 phút. Nó không đặt luật mới. Luật nằm ở các đặc tả; ở đây chỉ kể lại, kèm số và đường dẫn tới chỗ gốc.

Mỗi con số trong tài liệu đều có nguồn: một file trong repo, hay một mục trong tài liệu khác. Số nào chưa ai chạy thì không ghi. Muốn kiểm một số, mở đúng nguồn ghi bên cạnh.

## 1. Dự án làm gì, trong một trang

**Bài toán.** Một hãng vừa ra mắt điện thoại X và muốn biết người dùng Việt Nam đánh giá X thế nào. Nhóm đọc bình luận tiếng Việt dưới video YouTube (review, đập hộp, so sánh) để trả lời năm câu ([mục tiêu](muc-tieu.md)):

| Câu | Hỏi gì | Đo bằng gì | Bản nộp 28/11 |
|---|---|---|---|
| Q1 | X được đón nhận tốt hay dở? | Net = % khen − % chê, theo tuần 1–4 sau ra mắt | Có, kiểm định sơ bộ |
| Q2 | X có ưu, nhược điểm gì? | % chê từng khía cạnh so với mức chê chung của X | Có, kiểm định sơ bộ |
| Q3 | So với đối thủ, X mạnh, yếu ở đâu? | (a) ma trận khía cạnh × máy; (b) câu so sánh trực tiếp | (a) có; (b) cắt |
| Q4 | Đời trước bị chê gì, đời này sửa chưa? | % chê từng khía cạnh, đời trước → đời này | Có, nhưng đời trước thiếu dữ liệu |
| Q5 | Lỗi gì cần sửa trước? | Lời chê của người đã dùng máy, theo khía cạnh | Có, chủ yếu mô tả |
| Q6 | Có tài khoản ảo làm méo kết quả không? | Dấu hiệu phối hợp | Cắt |

**Phạm vi bản nộp.** Mọi máy trong danh mục đều được đếm và xem trên dashboard. Một bộ máy được kiểm định đầy đủ: **Galaxy S23 Ultra** (X), đời trước Galaxy S22 Ultra, hai đối thủ iPhone 14 Pro Max và Xiaomi 13 Ultra. Cửa sổ là 4 tuần kể từ ngày ra mắt của từng máy. Lý do chọn bộ này ở [mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-2811).

**Đơn vị đếm.** Một bộ (bình luận, máy, khía cạnh). "Cam đẹp nhưng pin yếu" là 2 đơn vị: camera khen, pin chê. "Pin tốt, pin trâu, sạc nhanh" chỉ là 1 đơn vị pin khen: người viết nhiều dấu phẩy không được nhiều phiếu hơn.

**Hệ thống.** Một lệnh chạy cả chuỗi theo lô: tiền xử lý → mô hình PhoBERT gán khía cạnh và thái độ → đếm và kiểm định → khai thác thêm → nạp MongoDB → dashboard 6 tab. Cách chạy cho buổi demo: [hướng dẫn demo](huong-dan-demo.md).

## 2. Ba loại số

Thầy sẽ hỏi "số này ở đâu ra, tin được tới đâu". Trước khi đọc tiếp, cần phân biệt ba loại số. Quy ước này ghi ở [AGENTS.md mục 4](../../AGENTS.md).

1. **Số đếm trực tiếp.** Đếm thẳng trên dữ liệu, không qua mô hình. Ví dụ: kho có 473.786 bình luận; 1% người viết nhiều nhất làm ra 21,1% số bình luận. Chạy lại code là ra đúng số đó.
2. **Số đo chất lượng mô hình.** Điểm của mô hình trên tập test người gán, kèm khoảng tin cậy 95%. Ví dụ: micro-F1 của PhoBERT là 0,718 [0,695; 0,742]. Đây là bằng chứng duy nhất cho biết nhãn của mô hình đúng tới đâu.
3. **Số liệu minh họa.** Tính từ nhãn của mô hình, nhãn LLM hay luật mà chưa kiểm đủ trên nhãn người. **Mọi số Q1–Q5 trên dashboard thuộc loại này**, và kiểm định của chúng là **kết quả sơ bộ**. Lý do: mô hình đã chấm trên tập test, nhưng chưa ai kiểm xem sai số của nó có khác nhau giữa các máy, các khía cạnh không ([mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)). Dashboard tự hiện băng "SỐ LIỆU MINH HỌA" vì vậy.

Khi nói một số trước thầy, nói kèm nó thuộc loại nào.

## 3. Các quyết định lớn, theo thời gian

Bảng dưới là xương sống của dự án. Mỗi dòng ghi quyết định, nó dựa vào số hay bằng chứng nào, và nguồn. Chi tiết từng ngày: [báo cáo thí nghiệm](bao-cao-thi-nghiem.md).

| Ngày | Quyết định | Dựa vào đâu | Nguồn |
|---|---|---|---|
| 21/10 | Đặt trước bộ 9 khía cạnh. **Sau này bỏ** | Lúc đó tưởng bình luận YouTube giống đánh giá trên sàn bán hàng. Đây là sai lầm đầu tiên: đặt nhãn trước khi đọc dữ liệu | [Báo cáo thí nghiệm mục 7](bao-cao-thi-nghiem.md#7-bài-học) |
| 15/11 | **Đếm theo cả bình luận**, không theo mệnh đề (phương án A) | Đếm theo mệnh đề thì "pin tốt, pin trâu, sạc nhanh" thành 3 phiếu: người viết dài được nhiều phiếu hơn. Mệnh đề chỉ còn dùng để chỉ chỗ làm bằng chứng | [Báo cáo thí nghiệm, 12–15/11](bao-cao-thi-nghiem.md#3-giai-đoạn-1-dựng-nền-21102011); [mục tiêu mục 4](muc-tieu.md#4-phạm-vi) |
| 15/11 | **Chạy theo lô mỗi ngày**, streaming để sau | Câu hỏi đo theo tuần sau ra mắt, không cần kết quả từng giây | [Kế hoạch mục 3](ke-hoach.md#3-quyết-định) |
| 15/11 | Thêm ba luật thống kê: kiểm sai số mô hình, thử độ nhạy, chọn mô hình đơn giản nhất | Bootstrap chỉ tính sai số do lấy mẫu, coi nhãn mô hình là đúng; cần thêm phép kiểm cho sai số của chính mô hình | [Mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu) |
| 16/11 | **Đọc 600 bình luận chọn ngẫu nhiên** trước khi đặt nhãn (seed `20261122`) | Muốn đo một tỷ lệ với sai số ±4% ở mức tin cậy 95% thì cần n = 1,96² × 0,25 / 0,04² ≈ 600. Không cần đọc cả 473 nghìn | [Báo cáo thí nghiệm, 16/11](bao-cao-thi-nghiem.md#1611-đọc-bao-nhiêu-là-đủ-lấy-mẫu-600-bình-luận) |
| 16–20/11 | **Rút bộ nhãn từ dữ liệu**: mã hóa mở, gom 843 mã thành bộ nhãn 6 chiều, 41 nhãn | Lô 2, 4, 5 không còn nhãn mới (bão hòa). Hai người gán mù độc lập 100 bình luận chưa ai đọc: κ 0,72–0,92 | [Báo cáo thí nghiệm mục 4](bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611); mục 5 dưới đây |
| 20/11 | **Tập test chỉ dùng nhãn người** | Kiểm 100 bình luận AI đã gán: phải sửa 17 bình luận, 17,0% [10,9%; 25,5%]. Lỗi dồn vào chiều mục đích và chiều 1 | [Báo cáo thí nghiệm, 20/11](bao-cao-thi-nghiem.md#2011-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố) |
| 20/11 | Chốt bộ nhãn (bản B8); **bỏ bộ 4 máy chọn trước** | Bộ nhãn đã bão hòa và đạt đồng thuận. Bộ 4 máy chọn trước (S26 Ultra…) không dựa trên dữ liệu: máy nào đủ dữ liệu thì phân tích | [Đặc tả bộ nhãn mục 8](../3-gan-nhan/dac-ta-bo-nhan.md#8-bộ-nhãn-chốt-b8-2611) |
| 22/11 | **Đổi hướng**: tự gán nhãn cho YouTube. LLM (phần lớn Gemini) gán để huấn luyện; người gán khoảng 1.000 bình luận để chấm. Làm mô hình ABSA trước | Khoảng một phần ba bình luận không nói về điện thoại; nhiều teencode, mỉa mai, so sánh. Mô hình học từ đánh giá trên sàn sẽ đoán sai trên YouTube. Không thể dùng Gemini để chấm chính Gemini | [Báo cáo thí nghiệm, 22/11](bao-cao-thi-nghiem.md#2211-vì-sao-đổi-hướng) |
| 23/11 | Bỏ cách chia tập lần 1 (`split-1.0`) | Đã chọn video test trước khi có nhãn LLM, nên không chọn mẫu theo tầng được | [Báo cáo thí nghiệm mục 7](bao-cao-thi-nghiem.md#7-bài-học) |
| 25/11 | **Chia tập `split-2.0`**: video test là khoảng 20% số câu của các video đã gán đủ; phần học chia 5 phần theo video | Chia theo video để câu của cùng một video không nằm cả hai phía (rò rỉ). Cân đời máy: máy ra mắt từ 2023 chiếm 45,8% câu của video test, kho là 42,6% | [Đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm); `data/labels/split.json` |
| 25/11 | **Mẫu người gán 1.002 bình luận, 23 tầng**, mỗi câu hai người gán | Nhiều khía cạnh rất hiếm: bảo hành và sửa chữa chỉ 1,3% bình luận về điện thoại (5 trên 395 ở mẫu khám phá). Lấy ngẫu nhiên thì gần như không có câu nào để chấm nhãn đó | [Đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp) |
| 26–27/11 | Chấm TF-IDF, rồi PhoBERT trên tập test; chạy cả chuỗi bằng PhoBERT | Xem mục 6 | [Chấm test TF-IDF](../4-mo-hinh/bao-cao-cham-test-tfidf.md), [chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md) |
| 28/11 | **16 quyết định chốt trước hạn nộp** (bảng dưới) | Trưởng nhóm chốt 9–12; giao Claude chốt phần còn lại theo tiêu chí "dự án chạy ổn nhất", ghi lý do và căn cứ từng điểm | [Kế hoạch mục 3](ke-hoach.md#3-quyết-định) |

Các quyết định ngày 28/11 (lý do đầy đủ ở [kế hoạch mục 3](ke-hoach.md#3-quyết-định)):

| # | Chốt gì | Căn cứ chính |
|---|---|---|
| 9 | Hạn nộp 28/11; cắt Q3b và Q6 | Q3b chưa có dữ liệu: bước suy luận chưa ghi máy được so sánh. Q6 cần cờ minigame chưa có |
| 10 | Không bắt buộc phần phân tán; chạy theo lô | Môn không bắt buộc |
| 11 | Không phân công thêm | |
| 12 | Quảng cáo, lừa đảo: chiều 1 là `N`; không gán lại nhãn LLM | Phần nhãn LLM lệch luật này khoảng 255 câu, dưới 0,2% của 154.690 câu huấn luyện |
| 5 | Phạm vi máy: mọi máy được đếm, bộ S23 Ultra được kiểm định đủ | S23 Ultra nhiều lượt khen chê nhất kho: 14.475 lượt, 82,9 video hiệu dụng |
| 2 | Bình luận không nêu tên máy: lấy máy của video khi video chỉ về một máy | Bỏ thì mất 76,1% số nhận xét |
| 1 | Không lấy bình luận trước ngày ra mắt | Đề tài hỏi về giai đoạn sau ra mắt |
| 3 | `author_name` không ra khỏi máy người chạy | Quyền riêng tư; DB, dashboard, git không có tên |
| 8 | Về một khóa API; không cào thêm trước hạn | Chính sách YouTube |
| 6 | Không dùng dữ liệu ngoài | Khác hẳn bình luận YouTube |
| 7 | Q1 tính cả lời khen chê về "cả máy" | "Máy ngon", "đáng mua" là tín hiệu trực tiếp nhất cho Q1 |
| 13 | Mô hình chính là PhoBERT | Cao nhất trên tập test, khoảng tin cậy tách hẳn TF-IDF và luật |
| 14 | Giữ 3 vòng validation | PhoBERT đứng đầu cả 3 vòng; chạy thêm mất nhiều giờ GPU |
| 15 | Chưa thêm cờ `is_minigame` | Phải đổi đầu ra tầng 2 và chạy lại cả chuỗi |
| 16 | Số khai thác thêm chỉ là căn cứ phụ | Phần lớn là số liệu minh họa |
| Tầng 2 | Giữ cả 8 điểm của tiền xử lý như code đang chạy | Đổi điểm nào cũng phải chạy lại chuỗi; PhoBERT đã học trên chữ ra từ đúng các luật này ([đặc tả tầng 2 mục 7](../2-tien-xu-ly/dac-ta.md#7-quyết-định-của-nhóm)) |

## 4. Dữ liệu đi qua những bước nào

Bảy bước, mỗi bước có đặc tả, code và test riêng ([bản đồ code](ban-do-code.md)). Số dưới đây là số của bản nộp.

**Bước 1. Thu thập.** Crawler gọi YouTube Data API, theo danh mục 139 máy và danh sách kênh. Bản dữ liệu v4 có 473.786 bình luận; 127 máy có bình luận; 44 kênh. File có SHA-256 để ai cũng kiểm được mình dùng đúng bản ([đặc tả thu thập mục 7](../1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu)). Kiểm dữ liệu gốc cho thấy vài điều ảnh hưởng tới cách phân tích ([báo cáo kiểm tra dữ liệu](../1-thu-thap/bao-cao-kiem-tra-du-lieu.md)):
- 5 trong 44 kênh chiếm 62,7% số bình luận, riêng một kênh 22,85%. Vì vậy khoảng tin cậy phải tính theo video, không coi từng bình luận là độc lập (mục 6).
- 42,7% là trả lời (reply). Vì vậy bước tìm máy có xét bình luận cha.
- 4 trong 5 video đông nhất là video tặng quà, cộng lại 15.998 bình luận (3,38%); số thật còn cao hơn. Vì vậy bộ nhãn có nhãn riêng cho câu dự minigame.
- Tuần 1 có 38,3% số bình luận, tuần 4 chỉ 13,3%. Số liệu tuần 4 mỏng hơn hẳn.

**Bước 2. Tiền xử lý.** Làm sạch, chuẩn hóa chữ, tách mệnh đề, gắn cờ spam và tiếng Việt bằng luật (`processing-2.0`). 10,99% bình luận phải sửa lỗi lưu trữ (khoảng trắng, ký tự vô hình). Luật gắn cờ spam 10.471 bình luận (2,21%), cờ không phải tiếng Việt 5.163 (1,09%). Bình luận spam và không phải tiếng Việt không đi vào mô hình. Nguồn: [báo cáo tầng 2](../2-tien-xu-ly/bao-cao.md). Tám điểm còn bàn ở tầng này chốt ngày 28/11 là giữ nguyên ([đặc tả tầng 2 mục 7](../2-tien-xu-ly/dac-ta.md#7-quyết-định-của-nhóm)).

**Bước 3. Gán nhãn.** Hai đường, mỗi đường một việc (mục 5):
- **Nhãn LLM để huấn luyện.** Bản gộp 184.040 dòng; làm sạch giữ 181.290 dòng, bỏ 2.750 dòng không đọc được hay tự mâu thuẫn (ví dụ 1.136 dòng ghi ký hiệu không đọc được, 824 dòng có chiều 1 mâu thuẫn với phần khía cạnh), gắn cờ nghi vấn 35.446 dòng (không sửa nhãn). Nhãn sạch phủ 38,3% kho ([báo cáo thí nghiệm, 23–24/11](bao-cao-thi-nghiem.md#5-giai-đoạn-3-tự-gán-nhãn-cho-youtube-làm-mô-hình-absa-trước-30110312)).
- **Nhãn người để chấm.** 1.002 bình luận của 185 video test, chọn theo 23 tầng, mỗi câu hai người gán độc lập, gán mù (không thấy nhãn LLM hay tầng). Mỗi video góp tối đa 15 câu.

**Bước 4. Chia tập (`split-2.0`).** 270 video test (26.756 câu có chữ). Phần học 1.474 video (154.690 câu có nhãn LLM), chia 5 phần theo video để chọn tham số và ngưỡng. Tập test chấm mỗi mô hình đúng một lần. Nguồn: `data/labels/split.json`, [đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm).

**Bước 5. Mô hình.** Ba mô hình đi từ đơn giản lên: luật từ khóa, TF-IDF + hồi quy logistic, PhoBERT. Chọn PhoBERT (mục 6).

**Bước 6. Suy luận và phân tích.** PhoBERT đọc 473.786 bình luận (trừ spam, không phải tiếng Việt), ghi 485.487 nhận xét từ 294.636 bình luận. Mỗi nhận xét ghi máy được nhắc và nguồn của thông tin máy. Bước phân tích đếm khen, chê theo máy × khía cạnh × tuần, rồi kiểm định Q1–Q5 cho bộ S23 Ultra. Nguồn: `data/aspect_mentions.manifest.json`, `data/aggregates/current/business_questions.json`.

**Bước 7. Lưu trữ và hiển thị.** MongoDB 9 collection, API chỉ đọc, dashboard 6 tab. Lệnh kiểm DB qua cả 6 mục. Nguồn: [đặc tả lưu trữ](../6-luu-tru/dac-ta.md), [hướng dẫn tầng 7](../7-hien-thi/huong-dan.md).

## 5. Bộ nhãn: quyết thế nào, dựa vào đâu

Đây là phần thầy hay hỏi nhất: "nhãn này ở đâu ra".

**Không đặt nhãn trước.** Bộ 9 khía cạnh đặt ngày 21/10 đã bỏ, vì nó giả định mọi bình luận đều đánh giá một phần của máy. Nhóm làm ngược lại: đọc dữ liệu trước, rút nhãn từ dữ liệu.

**Cách rút nhãn** ([báo cáo thí nghiệm mục 4](bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611)):
1. Bốc ngẫu nhiên bình luận với seed cố định `20261122`. 500 câu để đọc (lô 1–5), 100 câu giấu kín để kiểm sau (lô K). 600 câu đủ đo tỷ lệ với sai số ±4%.
2. Mã hóa mở: đọc từng câu, ghi tự do câu đó nói gì. Được 843 mã. Một người thứ hai kiểm độc lập.
3. Gom mã thành nhãn bằng code (luật từ khóa trên mã), để số đếm chạy lại được.
4. Kiểm bão hòa: lô 2, 4, 5 không có nhãn mới, lô 3 có 2 nhãn. Đọc thêm không làm bộ nhãn đổi.
5. Gán mù lô K: hai người gán 100 câu chưa ai đọc theo bộ nhãn, không xem của nhau. κ từ 0,72 tới 0,92 tùy chiều. Vài nhãn có κ thấp thì sửa định nghĩa rồi gán mù lại 50 câu (lô D2): mọi chiều đạt κ 0,66–0,93.

κ (kappa) đo hai người gán giống nhau tới đâu sau khi trừ phần giống do may rủi. Từ 0,6 trở lên thường coi là đồng thuận khá; 1 là giống hoàn toàn.

**Kết quả: 6 chiều, 41 nhãn** ([đặc tả bộ nhãn mục 8](../3-gan-nhan/dac-ta-bo-nhan.md#8-bộ-nhãn-chốt-b8-2611), dạng code ở `src/labeling/final_labels.py`). Mỗi chiều có mặt vì dữ liệu cần nó:

| Chiều | Hỏi gì | Số nhãn | Vì sao cần (đo trên mẫu 600, KTC 95%) |
|---|---|---|---|
| 1 | Bình luận nói về cái gì: điện thoại, ngữ cảnh (video, minigame), người bình luận khác, không liên quan, không xác định | 5 | Chỉ 65,8% [61,5; 69,9] nói về điện thoại; 18,5% [14,9; 22,4] nói về video, người review. Không có chiều này thì một phần ba bình luận bị ép vào khía cạnh |
| 2 | Nói về phần nào: 11 khía cạnh, cả máy (`may_chung`), hãng và người dùng, khác | 14 | Nhiều câu khen chê cả máy ("máy ngon") mà không nêu phần nào, nên có `may_chung` |
| 3 | Viết để làm gì: đánh giá, hỏi, báo lỗi, quảng cáo, minigame… | 13 | Q5 cần `bao_loi`; lọc spam cần `quang_cao`; minigame phải tách khỏi ý kiến thật |
| 4 | Thái độ với từng phần: khen, chê, so sánh, không đánh giá | 4 | 46,8% [42,0; 51,8] bình luận về điện thoại không khen không chê. Thiếu nhãn "không đánh giá" thì câu hỏi bị đếm thành khen hay chê |
| 5 | Đã dùng máy chưa: có, không rõ | 2 | Q5 chỉ tính lời chê của người đã dùng |
| 6 | Có nhắc máy không: gọi tên máy, chỉ nhắc hãng, không nhắc | 3 | 57,0% [52,7; 61,4] không gọi tên máy nào, nên phải có luật tìm máy (quyết định 2) |

**Khi gặp ca khó thì ai quyết.** Người gán bất đồng, hay nhãn LLM chia nhiều ngả, thì trưởng nhóm chốt một luật và ghi vào [đặc tả bộ nhãn mục 7](../3-gan-nhan/dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-1911) kèm ví dụ: 9 điểm ngày 19/11, 10 điểm ngày 24/11, 1 điểm ngày 28/11. Ví dụ điểm 20 (28/11): câu quảng cáo "lên đời trợ giá 5 triệu, link ở đây" có nhắc giá, nên theo thứ tự ở chiều 1 thì là `dien_thoai`. Nhưng quảng cáo không phải ý kiến người dùng; gán `dien_thoai` thì nó bị đếm vào khía cạnh giá. Nhãn LLM đang chia ba ngả trên 824 câu quảng cáo: 48% `N`, 31% `D`, 19% `L`. Trưởng nhóm chọn `N`, giống cách đã làm với câu dự minigame (điểm 8). Không gán lại nhãn LLM cũ: phần lệch khoảng 255 câu, dưới 0,2% số câu huấn luyện.

**Mọi nhãn đi qua máy kiểm.** Lệnh `check_sheet` bắt lỗi cú pháp, mã nhãn sai, mã máy ngoài danh mục trên mọi phiếu ([đặc tả gán nhãn](../3-gan-nhan/dac-ta.md)). Nhãn LLM đi qua cùng bộ kiểm khi làm sạch.

## 6. Mô hình và thống kê

### 6.1. Ba mô hình, chấm trên cùng một tập test

Mọi mô hình học trên nhãn LLM của 1.474 video phần học, chọn ngưỡng bằng các vòng chia theo video, rồi chấm **một lần** trên 1.002 bình luận người gán của video test, bằng cùng một code chấm (`src/models/evaluate.py`, `eval-1.0`).

| Mô hình | Micro-F1 nhãn chiều 2 | Macro-F1 thái độ | Precision khen | Precision chê |
|---|---|---|---|---|
| Luật từ khóa `rule-v1.1` | 0,533 [0,502; 0,567] | 0,399 [0,359; 0,439] | | |
| TF-IDF + hồi quy logistic `absa-tfidf-2.0` | 0,624 [0,595; 0,652] | 0,607 [0,571; 0,637] | 0,438 | 0,451 |
| **PhoBERT `absa-phobert-v1.0`** | **0,718 [0,695; 0,742]** | **0,679 [0,642; 0,712]** | **0,480** | **0,599** |
| Nhãn LLM (mốc tham chiếu) | 0,681 [0,652; 0,708] | 0,648 [0,603; 0,686] | | |

Nguồn: [chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md), [chấm test TF-IDF](../4-mo-hinh/bao-cao-cham-test-tfidf.md) (bản sau có cả điểm luật và nhãn LLM: [báo cáo thí nghiệm, 26/11](bao-cao-thi-nghiem.md#5-giai-đoạn-3-tự-gán-nhãn-cho-youtube-làm-mô-hình-absa-trước-30110312)).

Đọc bảng:
- **F1** gộp hai câu hỏi: mô hình nói "có" thì đúng bao nhiêu (precision), và cái đúng thì bắt được bao nhiêu (recall). **Micro-F1** tính gộp mọi nhãn, nên nhãn nhiều câu nặng hơn. **Macro-F1** lấy trung bình từng nhãn, nên nhãn hiếm nặng như nhãn phổ biến.
- **Vì sao chọn PhoBERT.** Cao nhất ở cả bốn chỉ số chính, và khoảng tin cậy không chồng với TF-IDF hay luật. Ở cả 3 vòng validation, thứ tự luôn là PhoBERT, ViSoBERT, TF-IDF, luật ([đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md)).
- **So với Gemini: chưa đủ bằng chứng.** Khoảng của PhoBERT và của nhãn LLM chồng nhau, và chưa làm phép kiểm cặp. Không được nói "PhoBERT giỏi hơn Gemini". Mô hình vẫn cần vì chạy nhanh, rẻ, chạy lại ra cùng kết quả.
- **Điểm yếu thấy ngay:** khi PhoBERT nói "khen", chỉ 48% là đúng. Nó có xu hướng gán khen cho câu không đánh giá. Nhãn hãng và người dùng (F1 0,511), bảo hành (0,518) là yếu nhất.
- **Một chỗ lệch đặc tả.** Luật "chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không đổi" chưa áp được: máy chạy chuỗi không có file mô hình TF-IDF đã huấn luyện, nên chưa so kết luận ([kế hoạch, quyết định 13](ke-hoach.md#3-quyết-định)).

### 6.2. Cách chấm điểm

- **Trọng số tầng.** Tập test chọn theo tầng, cố ý lấy nhiều câu hiếm. Nếu tính F1 thẳng thì câu hiếm nặng quá tay. Mỗi câu nhân trọng số N_h / n_h (số câu của tầng đó trong cả tập test chia cho số câu đã lấy), để điểm đại diện cho cả 270 video test. Cột "có TS" trong báo cáo chấm là cột này.
- **Khoảng tin cậy theo video.** Bootstrap 1.000 lần, mỗi lần rút lại theo video (không theo từng câu), phân tầng, seed 42. Rút theo video vì câu cùng video giống nhau, coi chúng độc lập sẽ làm khoảng hẹp giả. Theo ước tính, 1.000 câu từ khoảng 185 video chỉ có giá trị như khoảng 740 câu độc lập ([báo cáo thí nghiệm, 25/11](bao-cao-thi-nghiem.md#2511-chiều-chọn-tập-test-trong-phần-đã-gán-split-20-lấy-mẫu-người-gán)).

### 6.3. Thống kê cho Q1–Q5

Quy ước ở [mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu), code ở `src/analysis/questions.py`:
- **% khen = khen / (khen + chê)**, **Net = % khen − % chê**. Câu không đánh giá không vào mẫu số.
- **Ngưỡng 30 lượt khen + chê.** Dưới 30 thì ghi "ít dữ liệu", không kết luận. Ở 30 lượt, nửa độ rộng khoảng tin cậy 95% của một tỷ lệ quanh 50% đã khoảng ±18 điểm (1,96 × √(0,25/30)), nên ít hơn nữa thì gần như không nói được gì.
- **Bootstrap theo video, 2.000 lần.** Lý do chọn 2.000 ghi ngay trong code: p nhỏ nhất bootstrap cho ra là 1/(B+1). Q3 có 55 phép kiểm; với B = 1.000 thì sau hiệu chỉnh Holm p nhỏ nhất là 55/1.001 > 0,05, không phép nào có ý nghĩa được.
- **Ít nhất 20 video và 20 video hiệu dụng.** Video hiệu dụng = (tổng lượt)² / tổng bình phương số lượt từng video. 50 video mà gần hết lượt nằm ở 2 video thì chỉ như có khoảng 2 video.
- **Hiệu chỉnh Holm trong từng câu**, mức 0,05. Làm 11 phép kiểm cùng lúc thì dù không có khác biệt thật, khả năng có ít nhất một phép "có ý nghĩa" do may rủi là 1 − 0,95¹¹ ≈ 43%. Holm giữ khả năng đó dưới 5%.
- **Q3 có thêm một cổng.** Phép so từng cặp máy chỉ được tính khi phép kiểm chung của cả 4 máy ở khía cạnh đó có ý nghĩa.
- **Không có ý nghĩa thì viết "chưa đủ bằng chứng"**, không viết "bằng nhau".

## 7. Kết quả Q1–Q5 cho Galaxy S23 Ultra (sơ bộ)

Nguồn của mọi số ở mục này: `data/aggregates/current/business_questions.json` (`cv12-questions-v4-contract3`, nhãn `absa-phobert-v1.0`), cũng là số dashboard hiện. Tất cả là **kết quả sơ bộ**: bước phân tích tự chặn chữ "kết luận" vì nhãn chưa kiểm sai số theo máy × khía cạnh (`label_accuracy_not_verified`). Cả bộ có 26 phép kiểm làm được, 5 phép có ý nghĩa.

**Q1. Đón nhận tốt hay dở.** Trong 4 tuần đầu, S23 Ultra có 7.226 lượt khen, 4.642 lượt chê, 2.728 nhận xét không đánh giá.

| Máy | % khen [KTC 95%] | Net [KTC 95%] | So với S23 Ultra (sau Holm) |
|---|---|---|---|
| Galaxy S23 Ultra | 60,9% [58,1; 64,6] | +21,8 [16,1; 29,1] | So với mốc 50%: cao hơn 10,9 điểm [8,0; 14,4], p = 0,002 |
| Galaxy S22 Ultra (đời trước) | 61,3% [56,6; 66,9] | +22,5 [13,2; 33,8] | Chênh −0,4 điểm [−6,5; 5,5], p = 1,000: chưa đủ bằng chứng |
| iPhone 14 Pro Max | 52,1% [49,5; 54,8] | +4,2 [−1,1; 9,6] | S23 Ultra cao hơn 8,8 điểm [4,8; 13,2], p = 0,003 |
| Xiaomi 13 Ultra | 54,7% | +9,3 | Không kiểm định được: bình luận dồn vào ít video |

Nói được (sơ bộ): S23 Ultra được khen nhiều hơn chê, và được khen nhiều hơn iPhone 14 Pro Max trong 4 tuần đầu của mỗi máy. Chưa đủ bằng chứng nó hơn hay kém S22 Ultra.

**Q2. Ưu, nhược điểm.** Mức chê chung của S23 Ultra là 39,1%. So từng khía cạnh với mức đó (11 phép, hiệu chỉnh Holm):
- **Bị chê nhiều hơn, có ý nghĩa:** giá (62,8% chê, 871 lượt, cao hơn 23,7 điểm [20,2; 27,0], p = 0,0055) và độ bền (60,2%, 251 lượt, cao hơn 21,0 điểm [15,3; 26,5], p = 0,0055).
- **Bị chê ít hơn, có ý nghĩa:** mua bán (14,3%, 888 lượt, chênh −24,8 điểm [−28,2; −20,7], p = 0,0055).
- **Chưa đủ bằng chứng:** hiệu năng (44,8%, cao hơn 5,7 điểm, khoảng chưa hiệu chỉnh [2,1; 9,8] không chứa 0, nhưng sau Holm p = 0,084), phần cứng khác (p = 0,06), camera, thiết kế, phần mềm.
- **Không kiểm định được** (dồn vào ít video): pin và sạc, màn hình, bảo hành.

**Q3a. So với đối thủ.** 6 trên 55 phép kiểm làm được, đều là so với iPhone 14 Pro Max. Giá và mua bán có p sau Holm 0,027, nhưng không qua cổng phép kiểm chung: ở cả 11 khía cạnh đều có ít nhất một máy dưới 20 video hiệu dụng. Kết quả: chưa phép nào có ý nghĩa.

**Q4. Đời trước → đời này.** S22 Ultra chỉ có 2.303 lượt khen chê trong 4 tuần đầu, rải ra 11 khía cạnh thì không khía cạnh nào đủ điều kiện. 0 trên 11 phép kiểm làm được.

**Q5. Lỗi cần sửa.** 503 lời chê của người đã dùng máy ở 11 khía cạnh, nhiều nhất là pin và sạc (73), màn hình (68), hiệu năng (65). 9 trên 11 phép kiểm xu hướng làm được, không phép nào có ý nghĩa, nên mọi khía cạnh chỉ là "gợi ý" (P2) hay "theo dõi" (P3).

## 8. Điểm yếu phải tự nói trước

Thầy để ý số liệu, nên tự nói các điểm này trước khi bị hỏi. Mỗi điểm ghi vì sao bản nộp vẫn chấp nhận, và cách sửa.

| # | Điểm yếu | Vì sao vẫn chấp nhận ở bản nộp | Sửa thế nào |
|---|---|---|---|
| 1 | Kiểm định Q1–Q5 là sơ bộ: chưa kiểm sai số mô hình theo máy × khía cạnh | Dashboard và bước phân tích tự ghi "sơ bộ", không giấu | Dùng bảng nhầm lẫn theo (máy, nhãn) mà lần chấm test đã ghi để chỉnh tỷ lệ, xem kết luận còn đứng không |
| 2 | 76,1% nhận xét chỉ biết máy nhờ máy của video; tỷ lệ đoán đúng chưa đo | Bỏ thì mất ba phần tư dữ liệu. Mỗi nhận xét ghi nguồn của máy, nên tách riêng được | Gán tay một mẫu xem máy đoán đúng không; chạy lại Q1–Q5 khi bỏ phần đoán theo video |
| 3 | Precision khen của PhoBERT 0,480 | Vẫn cao hơn TF-IDF (0,438). Khi so hai máy, lỗi này có thể bù nhau một phần, nhưng chưa đo | Chỉnh ngưỡng thái độ; kiểm sai số (điểm 1) |
| 4 | Điểm test của PhoBERT chấm ở máy khác; file đáp án và file dự đoán không có trong repo | Hai file đáp án khác SHA-256 nhưng số câu dương của cả 14 nhãn khớp từng số, cùng file mẫu và file chia video | Đưa file đáp án vào chỗ dùng chung, chấm lại bằng `evaluate.py` trong repo |
| 5 | Repo chưa có số đồng thuận (κ) của tập test người gán | Quy trình gán đôi, phân xử có code; số chỉ nằm ở máy người gộp phiếu | Chạy `python -m src.labeling.check_sheet gop` trên máy có phiếu, ghi κ vào báo cáo |
| 6 | 50,3% nhãn LLM không rõ model nào gán | Chỉ dùng để huấn luyện, không dùng để chấm | Bổ sung hồ sơ lần gán |
| 7 | Nhãn LLM phủ 38,3% kho; máy ra mắt từ 2023 thiếu (hệ số đại diện 0,70), Vivo, Oppo thiếu | Tập test cân đời máy theo kho, nên điểm test vẫn đại diện | Gán thêm cho phần thiếu |
| 8 | Chưa áp luật "chọn mô hình đơn giản nhất" | Thiếu file mô hình TF-IDF ở máy chạy chuỗi | Chạy Q1–Q5 bằng TF-IDF, so kết luận |
| 9 | Chưa chạy các phép thử độ nhạy cho từng kết luận | Khai thác thêm đã thử "mỗi người một phiếu" ở mức Net mọi máy (số liệu minh họa) | Chạy đủ danh sách ở mục tiêu mục 6 |
| 10 | Cửa sổ tính từ ngày công bố toàn cầu, nên ít người ở Việt Nam đã dùng máy trong 4 tuần đầu | Đề tài hỏi về giai đoạn ra mắt | Q5 chỉ mô tả |
| 11 | Q3b, Q6 cắt; không có dữ liệu ngoài YouTube; không có luồng streaming | Quyết định 9, 10 | Làm sau hạn nộp |

## 9. Thầy có thể hỏi gì

**"Nhãn ở đâu ra, dựa vào đâu?"** Rút từ dữ liệu: đọc 600 bình luận ngẫu nhiên (đủ cho sai số ±4%), mã hóa mở được 843 mã, gom thành 6 chiều 41 nhãn, bão hòa từ lô 2. Hai người gán mù 100 câu chưa ai đọc: κ 0,72–0,92. Mỗi chiều có số chứng minh cần nó (bảng mục 5). Nguồn: [báo cáo thí nghiệm mục 4](bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611), [đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md).

**"Sao không gán tay hết mà dùng Gemini?"** 473 nghìn bình luận, nhóm 11 người không gán tay hết được. Gemini gán dữ liệu huấn luyện; người gán tập test. Nhãn Gemini không bao giờ vào tập test, vì kiểm 100 câu AI gán thì phải sửa 17%.

**"Tập test có đáng tin không?"** 1.002 bình luận của 185 video không nằm trong phần học, mỗi câu hai người gán mù, chọn theo 23 tầng để đủ câu cho nhãn hiếm, chấm có trọng số tầng. Phải nói thêm: số đồng thuận κ của tập test chưa có trong repo (mục 8, điểm 5).

**"Vì sao chọn PhoBERT?"** Bảng mục 6.1: cao nhất ở mọi chỉ số chính, khoảng tin cậy tách hẳn TF-IDF và luật; đứng đầu cả 3 vòng validation. Nói luôn chỗ lệch: luật "đơn giản nhất" chưa áp được.

**"PhoBERT có hơn Gemini không?"** Chưa đủ bằng chứng. Khoảng tin cậy chồng nhau (0,718 [0,695; 0,742] và 0,681 [0,652; 0,708]) và chưa làm phép kiểm cặp. Chồng nhau không chứng minh hai bên bằng nhau; nó chỉ cho biết chưa thấy khác.

**"Vì sao khoảng tin cậy tính theo video?"** Bình luận cùng video giống nhau (cùng chủ đề, cùng khán giả), và dữ liệu dồn: 5 trên 44 kênh chiếm 62,7% bình luận. Coi từng bình luận là độc lập thì khoảng hẹp giả và dễ "có ý nghĩa" giả.

**"Vì sao phải hiệu chỉnh Holm?"** Q2 làm 11 phép kiểm, Q3 làm 55. Không hiệu chỉnh thì với 11 phép, khả năng gặp ít nhất một "có ý nghĩa" do may rủi khoảng 43%. Ví dụ thật: hiệu năng của S23 Ultra có khoảng chưa hiệu chỉnh không chứa 0, nhưng sau Holm p = 0,084, nên ghi "chưa đủ bằng chứng".

**"Ngưỡng 30, ngưỡng 20 video lấy ở đâu?"** Quy ước ở mục tiêu mục 6, code ở `InferenceSettings`. Ở 30 lượt, khoảng tin cậy của một tỷ lệ đã rộng khoảng ±18 điểm. Ngưỡng 20 video hiệu dụng giữ cho bootstrap theo video có đủ cụm.

**"Sao lại chọn S23 Ultra, máy năm 2023?"** Vì nó có nhiều lượt khen chê nhất kho (14.475 lượt, 522 video, 82,9 video hiệu dụng) và là một trong 6 máy đủ dữ liệu ở cả hai nửa tháng đầu. Máy mới nhất chưa đủ dữ liệu theo khía cạnh. Đổi lại, kết luận nói về giai đoạn ra mắt năm 2023. Nguồn: [mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-2811).

**"Bình luận không nêu tên máy thì tính cho máy nào?"** Xét lần lượt: mệnh đề, mệnh đề trước, cả bình luận, bình luận cha, rồi máy của video nếu video chỉ về một máy ([đặc tả suy luận mục 5](../4-mo-hinh/dac-ta-suy-luan.md#5-máy-được-nhắc)). 76,1% nhận xét lấy máy của video; độ đúng chưa đo. Nói rõ đây là hạn chế.

**"Spam, quảng cáo xử lý thế nào?"** Luật ở tầng 2 gắn cờ 10.471 bình luận (2,21%), các bình luận này không vào mô hình. Luật chỉ đúng 14% khi gắn cờ, nhưng gần như mọi chỗ gắn nhầm là câu dự minigame không nói về điện thoại, nên bỏ nhầm không làm mất ý kiến về máy ([đặc tả spam mục 6](../4-mo-hinh/dac-ta-spam.md#6-kết-quả-2411)). Quảng cáo trong nhãn: quyết định 12.

**"Q1 nói gì?"** Đọc bảng Q1 ở mục 7, và luôn kèm chữ "sơ bộ".

**"Hệ thống phân tán ở chỗ nào?"** Bản nộp chạy theo lô (quyết định 10; môn không bắt buộc phần phân tán). Dữ liệu nằm ở MongoDB, API tách khỏi phần tính toán. Kafka một máy chỉ là phần thử; tab "Sức khỏe hệ thống" ghi rõ "chưa triển khai", không hiện số giả.

**"Chạy lại có ra đúng số không?"** Có. Mỗi bản dữ liệu có SHA-256; mỗi bước ghi phiên bản (`processing-2.0`, `absa-phobert-v1.0`, `explore-1.0`…) vào manifest; lấy mẫu và bootstrap có seed cố định; mỗi lần chạy ghi đè, không cộng dồn. Có 583 test, chạy bằng `python -m pytest tests -q`.

**"Dữ liệu cá nhân thì sao?"** Chỉ dùng `author_hash` (băm có muối). Tên người viết không vào DB, dashboard, báo cáo hay git ([AGENTS.md mục 3](../../AGENTS.md), quyết định 3).

## 10. Đọc tiếp theo thứ tự nào

1. [Mục tiêu](muc-tieu.md): câu hỏi, phạm vi, quy ước thống kê.
2. [Kế hoạch](ke-hoach.md) mục 1 và 3: đang ở đâu, các quyết định kèm căn cứ.
3. [Báo cáo thí nghiệm](bao-cao-thi-nghiem.md): kể lại cả dự án theo ngày, mỗi mục có làm gì, kết quả, vấn đề.
4. [Luồng xử lý](luong-xu-ly.md) và [bản đồ code](ban-do-code.md): dữ liệu đi đâu, code nằm đâu.
5. [Đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md) và [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md).
6. [Chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md) và [đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md).
7. [Báo cáo khai thác thêm](../5-phan-tich/bao-cao-kham-pha.md): các phép đo phụ, phần lớn là số liệu minh họa.
8. [Hướng dẫn demo](huong-dan-demo.md).
