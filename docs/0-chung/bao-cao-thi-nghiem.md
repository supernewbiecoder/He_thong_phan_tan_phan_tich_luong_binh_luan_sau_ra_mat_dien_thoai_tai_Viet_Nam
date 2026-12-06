# Báo cáo thí nghiệm: nhật ký dự án từ ngày đầu tới 06/12/2026

> Mục đích: Kể lại theo ngày dự án đã làm gì, ra kết quả gì, kết quả đó nghĩa là gì, gặp vấn đề gì và xử lý ra sao, để người mới vào (và người chấm) hiểu vì sao dự án có hình dạng như hiện nay; cập nhật lần cuối: 2026-12-06.

Dự án muốn biết người Việt Nam khen gì, chê gì ở một chiếc điện thoại vừa ra mắt, bằng cách đọc bình luận tiếng Việt dưới các video review trên YouTube. Đọc tay vài trăm nghìn bình luận thì không ai làm nổi, nên phải dạy máy đọc. Báo cáo này ghi lại con đường đi tới đó: lúc đầu nhóm nghĩ gì, đo được gì, chỗ nào sai, và vì sao kế hoạch đổi hai lần.

Mỗi mục là một ngày (hay vài ngày liền nhau), viết theo cùng một mạch: **làm gì**, **kết quả**, **giải thích** kết quả đó, rồi **vấn đề** lộ ra và **hướng giải quyết**. Số nào cũng có nguồn ở cuối báo cáo (mục 8). Số tính từ nhãn do máy gán (luật từ khóa, LLM) là **số liệu minh họa**: nó cho biết máy đã gán gì, chưa cho biết máy gán đúng bao nhiêu.

## 1. Từ ngữ dùng trong báo cáo

| Từ | Nghĩa |
|---|---|
| ABSA | Phân tích cảm xúc theo khía cạnh (*aspect-based sentiment analysis*): với mỗi bình luận, tìm nó nói về phần nào của máy và khen hay chê phần đó |
| Khía cạnh | Một phần hay một tính chất của điện thoại (pin, camera…), hay một việc khi mua và dùng (giá, bảo hành). Có 11 khía cạnh |
| Nhãn, chiều | Nhãn là một câu trả lời có định nghĩa; chiều là một câu hỏi về bình luận ("nói về cái gì?", "viết để làm gì?"). Bộ nhãn có 6 chiều. Mọi khía cạnh là nhãn của chiều 2, nhưng không phải nhãn nào cũng là khía cạnh |
| LLM | Mô hình ngôn ngữ lớn (Gemini, Claude…). Nhóm dùng LLM để gán nhãn hàng loạt |
| Nhãn người, nhãn LLM | Nhãn do thành viên gán tay, và nhãn do LLM gán. Chỉ nhãn người được dùng làm "đáp án" để chấm |
| Kappa (κ) | Mức hai người gán đồng ý với nhau, sau khi trừ phần trùng do may rủi. 1 là trùng hoàn toàn, 0 là trùng ngang may rủi; từ 0,6 coi là dùng được |
| Khoảng tin cậy 95% | Khoảng mà tỉ lệ thật nhiều khả năng nằm trong. Mẫu càng lớn thì khoảng càng hẹp |
| Bootstrap theo video | Cách tính khoảng tin cậy bằng cách bốc lại cả video nhiều lần. Cần vì bình luận cùng video giống nhau hơn bình luận ngẫu nhiên |
| ICC | Hệ số tương quan nội nhóm: biết bình luận thuộc nhóm nào (video, máy…) thì đoán nhãn của nó dễ hơn bao nhiêu |
| Tập test, train, validation | Test là bộ "đề thi" có đáp án người gán, chỉ dùng để chấm. Train là dữ liệu cho mô hình học. Validation là phần tách ra từ train để chọn tham số |
| SHA-256 | Dấu vân tay của một file. Hai file cùng SHA-256 thì giống nhau từng byte |

## 2. Tóm tắt một trang

| Ngày | Việc | Kết quả chính | Vấn đề lộ ra |
|---|---|---|---|
| 21/10–01/11 | Viết crawler, cào bình luận YouTube | Bản v4: 473.786 bình luận, 127 máy, 44 kênh | Bộ nhãn 9 khía cạnh được đặt trước khi đọc dữ liệu |
| 27/10–17/11 | Chia 15 công việc, mỗi người dựng một mảnh | DB, contract dữ liệu, mô hình đầu, phân tích Q1–Q5, dashboard | Các mảnh dùng định dạng và bộ nhãn khác nhau |
| 11–22/11 | Kiểm cấu trúc dữ liệu | Dữ liệu sạch về kỹ thuật; 42,7% là reply; 5 kênh chiếm 62,7% | Video tặng quà kéo về rất nhiều bình luận "xin suất" |
| 16–20/11 | Tiền xử lý thành module; chốt đơn vị là cả bình luận | 4 bước, 39 test | Chưa biết bình luận thật nói những gì |
| 22–26/11 | Khám phá nhãn: đọc 600 bình luận, rút bộ nhãn | Bộ nhãn 6 chiều, 41 nhãn; κ lô kiểm mù 0,72–0,92 | Khoảng 1/3 bình luận không nói về điện thoại; nhãn do AI gán sai 17% |
| 30/11 | Đổi hướng | Tự gán nhãn cho chính YouTube: LLM gán để train, người gán để chấm; làm ABSA trước | |
| 01/12 | Tiền xử lý toàn bộ v4; chia video lần 1 | 848.133 mệnh đề; 940 video test | Video test phần lớn chưa có nhãn LLM, không chọn mẫu theo tầng được |
| 02/12 | Làm sạch nhãn LLM, đo độ phủ | Nhãn sạch phủ 38,3% kho | Thiếu máy ra mắt từ 2023; 50,3% số dòng không rõ model nào gán |
| 03/12 | Gộp thêm lô, EDA nhãn, chọn lại tập test, lấy mẫu người gán, xuất gói train/valid | 270 video test; 1.002 câu cho người gán; 154.690 câu train/valid chia 5 phần | Nhãn gắn chặt với video (ICC theo video gấp nhiều lần theo máy) |
| 04–05/12 | Chấm TF-IDF trên tập test người gán; gộp ba nhánh mô hình, chạy cả chuỗi bằng PhoBERT | TF-IDF micro-F1 0,624; chuỗi PhoBERT 54 phút, 485.487 nhận xét | Điểm test của PhoBERT chấm ở máy khác |
| 06/12 | Khai thác thêm; chốt 16 quyết định; chọn PhoBERT; chuẩn bị demo | PhoBERT micro-F1 0,718; mọi máy được đếm, bộ S23 Ultra được kiểm định đủ; 583 test | Kiểm định Q1–Q5 còn sơ bộ: chưa kiểm sai số mô hình theo máy × khía cạnh |

**Đang ở đâu (06/12, ngày nộp).** Chuỗi chạy từ dữ liệu thô tới dashboard bằng PhoBERT, mô hình được chọn bằng điểm trên tập test người gán. Mọi quyết định còn chờ đã chốt, kèm lý do và căn cứ ([kế hoạch mục 3](ke-hoach.md#3-quyết-định)). Số Q1–Q5 vẫn là số liệu minh họa và kiểm định là kết quả sơ bộ, vì chưa kiểm sai số mô hình theo từng máy × khía cạnh (mục 6).

## 3. Giai đoạn 1: dựng nền (21/10–20/11)

### 21/10–01/11. Viết crawler, cào bình luận

**Làm gì.** Viết kịch bản dự án, một danh sách 9 khía cạnh (pin, màn hình, camera…) do nhóm nghĩ ra, và một crawler gọi YouTube Data API. Crawler quét danh sách video của các kênh công nghệ khai trong `config/pipeline.yaml`, giữ video có tiêu đề nhắc tên máy và đăng gần ngày ra mắt, rồi lấy mọi bình luận và reply trong 4 tuần đầu sau ngày ra mắt máy. Tên người viết được băm thành `author_hash`, không lưu tên thật vào dữ liệu chia sẻ.

**Kết quả.** Bản đầu (v1.0) có 109.344 bình luận. Cào tiếp tới 01/11 thành bản **v4**: 473.786 bình luận, 127 dòng máy có bình luận (trên 139 máy trong danh mục), 44 kênh. Mỗi bản phát hành ghi số dòng và SHA-256 để ai cũng kiểm được mình dùng đúng bản.

**Giải thích.** Crawler không dùng tính năng tìm kiếm của YouTube (100 đơn vị hạn mức mỗi lần gọi), mà đi qua danh sách video của từng kênh (1 đơn vị mỗi trang). Nhờ vậy hạn mức 10.000 đơn vị mỗi ngày đủ dùng.

**Vấn đề.** Bộ 9 khía cạnh được đặt **trước khi đọc dữ liệu**. Chưa ai biết bình luận YouTube thật có những loại nội dung nào. Ngoài ra, để chạy nhanh hơn, nhóm dùng hai khóa API ở hai project; chính sách YouTube không cho mở nhiều project để tăng hạn mức.

**Hướng giải quyết.** Bộ nhãn được làm lại từ dữ liệu ở giai đoạn 2. Chuyện hai khóa API thành quyết định 8 trong [kế hoạch](ke-hoach.md#3-quyết-định); ngày 06/12 chốt về một khóa.

### 27/10–17/11. Chia việc, mỗi người dựng một mảnh

**Làm gì.** Ngày 28/10 nhóm viết lộ trình 15 công việc (CV1–CV15) và chốt: chạy theo lô mỗi ngày là bắt buộc, chạy liên tục theo luồng (streaming) để sau. Rồi mỗi người nhận một mảnh: định dạng dữ liệu chung (contract, CV4), cơ sở dữ liệu MongoDB (CV3, Việt), chuẩn hóa dữ liệu có nhãn bên ngoài UIT-ViSD4SA (CV5), mô hình khía cạnh (CV8) và cảm xúc (CV9), đếm và kiểm định để trả lời Q1–Q5 (CV12, Hải Minh), lọc spam và dashboard (CV11, CV13, Nguyễn Lê Quân). Ngày 16/11 trưởng nhóm gộp 6 nhánh vào `main`.

**Kết quả.** Có đủ các khối của hệ thống. Dashboard 4 tab đọc MongoDB qua API (17/11) qua 61 test, và khớp số đếm với code phân tích ở 1.573/1.573 dòng tổng hợp. Mọi biểu đồ tự gắn chữ "số liệu minh họa" khi nhãn chưa được đo.

**Vấn đề.** Các mảnh được viết song song nên lệch nhau: mô hình CV8, CV9 dùng bộ 9 khía cạnh cũ; code phân tích chỉ nhận đúng một bộ 4 máy (máy X, đời trước, hai đối thủ); dữ liệu v1.0 thiếu trường `author_is_creator` mà contract đòi.

**Hướng giải quyết.** Ngày 26/11, khi có bộ nhãn chốt, contract lên v3 và DB, dashboard được sửa theo (mục 4). Mô hình CV8, CV9 theo bộ nhãn cũ bị gỡ khỏi `main`, sẽ làm lại.

### 11/11–22/11. Kiểm cấu trúc dữ liệu v4

**Làm gì.** Chạy notebook `1_raw_audit` trên v4: chưa đọc nội dung, chỉ đếm "hình dạng" của dữ liệu (trùng, rỗng, độ dài, ngôn ngữ, theo máy, theo kênh, reply…). Chạy hai lần (11/11 và 22/11) ra đúng cùng con số.

**Kết quả.**

| Thấy gì | Số |
|---|---|
| Trùng `comment_id` / bình luận rỗng | 0 / 47 |
| Trùng nội dung với bình luận khác | 4,12% |
| Reply (trả lời bình luận khác) | 42,7% |
| 5 trên 44 kênh chiếm | 62,7% số bình luận (riêng một kênh 22,85%) |
| Video tặng quà trong 5 video đông nhất | 4 trên 5, cộng lại 15.998 bình luận (3,38%) |
| Bình luận của chủ kênh | 2,84% |
| Tiếng Việt có dấu (đoán bằng luật) | 93,96% |
| Lượt bình luận tuần 1 / tuần 4 sau ra mắt | 38,3% / 13,3% |

**Giải thích.** Dữ liệu sạch về kỹ thuật, có thể lấy mẫu thẳng từ file gốc. Gần một nửa là reply, nên muốn hiểu một reply ("đúng rồi") thì phải đọc kèm bình luận cha. Dữ liệu dồn vào vài kênh, nên tỉ lệ nào cũng phải xem có bị một kênh kéo lệch không.

**Vấn đề.** Video tặng quà là nguồn nhiễu lớn nhất: hàng nghìn bình luận "em xin một suất". Bộ từ khóa nhận video tặng quà sai cả hai chiều: bỏ sót hai video đông nhất (tiêu đề ghi "[GA]"), lại bắt nhầm "giá trừ quà", "quà đặt trước".

**Hướng giải quyết.** Không sửa từ khóa. Đo bình luận dự minigame bằng nhãn (nhãn `minigame` ở chiều 3) thay vì đoán theo tiêu đề. Giữ hay loại các bình luận này khi phân tích là quyết định 3 ở [đặc tả tầng 2](../2-tien-xu-ly/dac-ta.md#7-quyết-định-của-nhóm); ngày 06/12 chốt là giữ. Chi tiết: [báo cáo kiểm tra dữ liệu](../1-thu-thap/bao-cao-kiem-tra-du-lieu.md).

### 16–20/11. Tiền xử lý thành module; chốt "đơn vị là cả bình luận"

**Làm gì.** Chuyển code làm sạch từ notebook thành module (`src/processing/`), thêm chuẩn hóa (chữ thường, dấu thanh, từ điển 64 từ viết tắt…), tách mệnh đề, và gắn cờ spam, tiếng Việt bằng luật. Mỗi bước có đặc tả, test bằng câu tự soạn, và một notebook xem trước → sau.

**Kết quả.** 4 bước, 39 test tầng 2, phiên bản `processing-2.0`. Chạy trên 3.000 bình luận giả cùng định dạng thì không lỗi; ước tính khoảng 2 phút cho cả v4.

**Quyết định 20/11 (phương án A).** Đếm khen chê theo **cả bình luận**, không theo từng mệnh đề. Ví dụ "Pin tốt, pin trâu, sạc nhanh" là **một** lời khen pin, không phải ba: người viết nhiều dấu phẩy không được nhiều phiếu hơn. Mệnh đề chỉ còn dùng để chỉ chỗ làm bằng chứng. Đơn vị đếm là bộ (bình luận, máy, khía cạnh).

**Vấn đề.** Code đã sẵn, nhưng vẫn chưa ai biết bình luận thật nói những gì để đặt nhãn cho đúng.

## 4. Giai đoạn 2: khám phá nhãn, đọc dữ liệu trước khi đặt nhãn (22–26/11)

Ý tưởng của giai đoạn này: thay vì đặt sẵn các "ngăn tủ" rồi nhét bình luận vào, hãy bốc ngẫu nhiên vài trăm bình luận ra đọc, xem có những loại gì, rồi mới đóng ngăn. Người đọc thứ nhất (A) là Claude; người kiểm và người quyết (B) là trưởng nhóm. Mọi nhãn A gán được coi là nhãn của AI cho tới khi B kiểm.

### 22/11. Đọc bao nhiêu là đủ: lấy mẫu 600 bình luận

**Làm gì.** Tính cỡ mẫu theo hai mục đích. Để **thấy** được một loại nội dung hiếm chiếm tỉ lệ `p`, xác suất gặp nó ít nhất một lần trong `n` bình luận là `1 − (1 − p)^n`. Để **đo** tỉ lệ với sai số ±4%, cần `n = 1,96² · 0,25 / 0,04² ≈ 600`. Bốc ngẫu nhiên 800 bình luận với seed cố định `20261122`, chia lô: 500 để đọc (lô 1–5), 100 giấu kín để kiểm sau (lô K), 200 dự trữ.

**Kết quả.** Với 500 bình luận, loại nội dung từ 0,5% trở lên có 92% khả năng xuất hiện; từ 1% thì 99,3%. Mẫu 600 bình luận thuộc 507 video, nhiều nhất 5 bình luận một video.

**Giải thích.** 500 + 100 = 600 vừa đủ để tìm nhãn và đo tỉ lệ với sai số ±4% ở trường hợp xấu nhất. Không cần đọc cả 473 nghìn.

### 22–23/11. Mã hóa mở, và một người kiểm độc lập

**Làm gì.** A đọc 600 bình luận và ghi **mã tự do** dạng `đối tượng: hành vi`, đối tượng ghi bằng chính chữ của bình luận ("pin trâu, cam đêm hơi nhòe" → `pin: khen; cam đêm: chê`). Không chọn từ danh sách có sẵn, để thấy cả những loại không ai ngờ tới. Sau đó B tự mã lại cả 600 bình luận mà không xem mã của A, và code so hai bên.

**Kết quả.** 843 mã; riêng lô 1–5 có 412 đối tượng khác nhau, 346 đối tượng chỉ gặp một lần. Hai bên đồng ý tốt (κ ≥ 0,6) ở 21 trên 32 hành vi: hỏi 0,88, khen 0,77, chê 0,74. Lệch nhiều ở "nhắc" (0,18), "trêu" (0,22), "kể" (0,37).

**Giải thích.** Ở hành vi "nhắc", hai bên giống nhau tới 97% số bình luận chỉ vì cả hai gần như không dùng nó; kappa trừ phần trùng do may rủi đi nên chỉ còn 0,18. Đọc các ca lệch thì phần lớn do **luật mơ hồ**, không phải ai sai.

**Hướng giải quyết.** Sửa bảng hành vi ngay trong ngày ("kể" chỉ là kể; định mua là "mong muốn"; "báo lỗi" thành hành vi riêng). Bỏ ý định cho người chấm danh sách ứng viên khía cạnh do thuật toán HAC tìm trên cả bộ dữ liệu, vì danh sách đó nhiều mảnh từ và teencode.

### 23–25/11. Gom mã thành bộ nhãn 6 chiều

**Làm gì.** Gom 843 mã thành nhãn bằng code (luật từ khóa trên đối tượng), để số đếm chạy lại được và ai cũng đọc được luật mà cãi. Mỗi chiều là một câu hỏi về bình luận.

**Kết quả.** Bộ nhãn nháp 6 chiều, 43 nhãn. Số nhãn **mới** xuất hiện ở lô 1, 2, 3, 4, 5 lần lượt là 37, 0, 2, 0, 0. Áp cùng luật gom lên 797 mã của B thì chỉ 36 mã chưa xếp được, phần lớn là từ đồng nghĩa ("tản nhiệt", "tần số quét").

**Giải thích.** Đọc thêm không ra loại mới nữa (gọi là **bão hòa**), nên không cần đọc lô dự trữ. So với bộ 9 khía cạnh đặt sẵn, bộ mới có thêm hẳn một chiều "viết để làm gì", và các nhãn bộ cũ không có: mua bán, cả máy nói chung, hãng và người dùng.

**Vấn đề → hướng giải quyết.** Hai chữ *nhãn* và *khía cạnh* bị dùng lẫn trong tài liệu; ngày 24/11 thống nhất bảng thuật ngữ (mục 1). Luật chốt "nhãn mới từ 3% thì thêm" không nói 3% của cái gì; ngày 25/11 ghi rõ mẫu số cho từng chiều.

### 26/11. Gán mù lô K, kiểm nhãn AI, đo phân bố

**Làm gì.** A và B gán theo bộ nhãn 100 bình luận lô K mà chưa ai đọc, không xem của nhau. Rồi B kiểm nhãn A đã gán cho 500 bình luận lô 1–5.

**Kết quả gán mù lô K** (n = 100):

| Chiều | Đồng ý thô | κ |
|---|---|---|
| 1. Nói về cái gì | 87,0% | 0,72 |
| 2. Nói về phần nào | 70,8% trùng cả tập nhãn | 0,81 |
| 3. Viết để làm gì | 76,0% trùng cả tập nhãn | 0,83 |
| 4. Thái độ | 86,1% trùng cả tập nhãn | 0,77–0,86 |
| 5. Đã dùng máy | 97,0% | 0,83 |
| 6. Gọi tên máy | 95,0% | 0,92 |

**Kết quả kiểm nhãn AI.** Trong 100 bình luận chọn ngẫu nhiên, B phải sửa 17 bình luận: 17,0%, khoảng tin cậy 95% là 10,9%–25,5%. Lỗi dồn vào chiều mục đích và chiều 1.

**Phân bố trên 600 bình luận** (khoảng tin cậy bằng bootstrap theo video; riêng hai dòng khen và chỉ nhận xét dùng khoảng Wilson, trên 395 bình luận về điện thoại):

| Nhãn | % | KTC 95% |
|---|---|---|
| Nói về điện thoại | 65,8 | 61,5–69,9 |
| Nói về video, người review (ngữ cảnh) | 18,5 | 14,9–22,4 |
| Nói về người bình luận khác | 8,0 | 5,9–10,3 |
| Không gọi tên máy nào | 57,0 | 52,7–61,4 |
| Có ít nhất một lời khen, trong bình luận về điện thoại | 19,5 | 15,9–23,7 |
| Chỉ nhận xét, không khen không chê, trong bình luận về điện thoại | 46,8 | 42,0–51,8 |
| Nói về bảo hành, sửa chữa (khía cạnh hiếm nhất), trong bình luận về điện thoại | 1,3 | 0,3–2,5 |
| Báo lỗi máy mình đang dùng | 1,3 | 0,5–2,3 |
| Quảng cáo, spam | 0,3 | 0,0–0,8 |

**Giải thích.** Bộ nhãn rõ ràng với người mới: mọi chiều đạt κ ≥ 0,6. Nhưng nhãn do AI gán sai có quy luật, nên B kiểm **toàn bộ** 500 bình luận chứ không chỉ 100. Cứ 3 bình luận thì khoảng 1 không nói về điện thoại; nhiễu chính là chuyện ngoài lề và cãi nhau, không phải quảng cáo. Hơn một nửa không gọi tên máy nào. Gần một nửa bình luận về điện thoại không khen cũng không chê, nên chỉ có hai lớp "tích cực, tiêu cực" là không đủ.

**Vấn đề.** Câu Q5 (lỗi do người đã dùng máy báo) gần như không có dữ liệu: chỉ 8 trên 600 bình luận báo lỗi. Mỗi khía cạnh có dưới 30 lượt khen cộng chê, nên mẫu này không đủ để nói khía cạnh nào bị chê nhiều hơn.

**Hướng giải quyết.** Ba nhãn yếu ở lô K (`khong_xac_dinh` κ −0,03, `dua` 0,42, `mua_ban` 0,57) được sửa định nghĩa, rồi gán mù lại 50 bình luận lô D2: mọi chiều đạt κ 0,66–0,93, `khong_xac_dinh` lên 0,78. Câu Q5 sẽ cần một mẫu riêng các bình luận báo lỗi.

### 26/11. Chốt bộ nhãn, bỏ bộ 4 máy, bàn giao về `main`

**Làm gì.** So ba nguồn (bộ nhãn từ dữ liệu, ứng viên HAC, bộ 9 khía cạnh đặt sẵn) và áp luật chốt cho từng nhãn.

**Kết quả.** Bộ nhãn chốt **6 chiều, 41 nhãn**: 22 nhãn giữ, 19 nhãn thêm, 3 nhãn gộp (nóng máy vào hiệu năng, âm thanh vào phần cứng khác, "không có nội dung" vào "không xác định"). Báo lỗi chỉ 1,3% nhưng vẫn giữ riêng vì Q5 cần. Trong 100 ứng viên HAC đầu không có khía cạnh nào bộ nhãn chưa có. Trong ngày, bộ nhãn được đưa vào code (`src/labeling/final_labels.py`), contract dữ liệu lên v3, luật từ khóa tạm thời lên `rule-v1.1`, DB và dashboard sửa theo; mô hình CV8, CV9 theo bộ nhãn cũ bị gỡ.

**Quyết định cùng ngày.** **Bỏ bộ 4 máy.** Thay vì chỉ phân tích một máy X cùng đời trước và hai đối thủ, máy nào có đủ dữ liệu thì phân tích. Phân tích bao nhiêu máy, đặt lại Q1–Q6 thế nào thì quyết sau khi có mô hình (quyết định 5).

**Giới hạn còn lại.** A là AI và chính A đã soạn bộ 9 khía cạnh cũ, nên có thể bị nó dẫn dắt. B gán theo hướng dẫn do A viết, nên kappa có thể cao hơn hai người độc lập thật. Các ngưỡng 3%, 1% và κ ≥ 0,6 là ngưỡng tự đặt. Định nghĩa từng nhãn: [đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md); cách gán: [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md).

## 5. Giai đoạn 3: tự gán nhãn cho YouTube, làm mô hình ABSA trước (30/11–03/12)

### 30/11. Vì sao đổi hướng

**Vấn đề.** Kế hoạch cũ là mượn dữ liệu có nhãn sẵn (đánh giá trên sàn bán hàng) để huấn luyện. Nhưng giai đoạn 2 cho thấy bình luận YouTube khác hẳn: nhiều teencode, mỉa mai, so sánh, và khoảng một phần ba không nói về điện thoại. Mô hình học từ đánh giá trên sàn sẽ đoán sai nhiều trên YouTube.

**Quyết định của trưởng nhóm.**
- **Tự gán nhãn cho chính dữ liệu YouTube**, theo hai đường. LLM (phần lớn là Gemini) gán toàn bộ bình luận để làm dữ liệu huấn luyện. Cả nhóm gán tay khoảng 1.000 bình luận làm "đáp án" để chấm, vì không thể dùng LLM để chấm chính LLM.
- **Làm mô hình ABSA trước**, phạm vi phân tích quyết sau.
- **Mô hình chính là BERT tiếng Việt**, nhưng luôn đặt cạnh cách đơn giản hơn (luật từ khóa, TF-IDF + hồi quy logistic) và cạnh chính nhãn LLM. Mô hình học từ nhãn LLM khó giỏi hơn LLM; nó vẫn cần vì chạy nhanh, rẻ, chạy lại ra cùng kết quả và chạy được trong luồng streaming.
- Hai mẫu người gán của kế hoạch cũ (mẫu A để đo luật lọc spam, mẫu B làm tập test) gộp làm một.

### 01/12. Tiền xử lý toàn bộ v4, chạy thử luật mốc, chia video lần 1

**Làm gì.** Chạy tầng 2 trên cả 473.786 bình luận, phát hành một file chung cho nhóm. Chạy tiếp bước suy luận bằng luật từ khóa `rule-v1.1`. Chia 20% số video vào phần test (`split-1.0`). Chia toàn bộ bình luận có chữ cho 11 người, mỗi người một phiếu Excel, để đưa cho LLM gán.

**Kết quả.**

| Đo gì | Số |
|---|---|
| File tiền xử lý | 473.786 dòng, 848.133 mệnh đề, SHA-256 `ecdb9cdb…3efe` |
| Bình luận bước làm sạch phải sửa (lỗi lưu trữ: khoảng trắng, ký tự vô hình…) | 10,99% |
| Luật gắn cờ spam | 10.471 bình luận (2,21%), trong đó 10.140 có lý do là chứa link |
| Luật gắn cờ "không phải tiếng Việt" | 5.163 bình luận (1,09%) |
| Luật mốc: số nhận xét (bình luận, máy, khía cạnh) | 307.557 |
| Trong đó máy chỉ biết nhờ đoán theo máy của video | 238.401 (77,5%) |
| `split-1.0` | 940 video test |

**Giải thích.** Ba phần tư nhận xét không gọi tên máy, chỉ biết máy nhờ đoán theo video. Bỏ bước đoán này thì Q1–Q5 mất phần lớn dữ liệu; giữ thì phải đo xem đoán đúng bao nhiêu (quyết định 2). Luật spam có thể gắn nhầm bình luận dự minigame có dán link, vì theo bộ nhãn chốt minigame không phải spam.

**Vấn đề.** `split-1.0` chọn video test trong **toàn bộ** kho, nên phần lớn video test chưa có nhãn LLM. Muốn chọn mẫu người gán theo tầng (để có đủ câu cho nhãn hiếm) thì phải biết trước nhãn LLM của từng câu.

**Hướng giải quyết.** Ngày 02/12 nhóm bỏ `split-1.0`: sẽ gán LLM trước, rồi chọn tập test **bên trong** phần đã có nhãn (03/12).

### 01–02/12. LLM gán nhãn, làm sạch nhãn

**Làm gì.** Các thành viên cho LLM điền phiếu toàn bộ, mỗi lô một người phụ trách. Trưởng nhóm gộp các lô thành một file. Viết bước làm sạch (`src/labeling/clean_llm.py`): đọc mọi dòng bằng đúng bộ kiểm phiếu của người gán, sửa ba chỗ chắc chắn sai, bỏ dòng hỏng, gắn cờ nghi vấn. Ngày 02/12 thêm luật: tên máy viết liền, không dấu cách (`htc m8` → `htcm8`).

**Kết quả** (bản gộp 03/12, 184.040 dòng):

| Bước | Số dòng |
|---|---|
| Giữ | 181.290, trong đó 2.281 chỉ giữ phần khen chê vì phần "máy nào" sai |
| Bỏ | 2.750: không đọc được ký hiệu 1.136; chiều 1 mâu thuẫn với phần khía cạnh 824; khía cạnh lạ 272; giá trị lạ 271; không có chữ 114; ô lỗi Excel 88; ghi so sánh sai 45 |
| Sửa chắc chắn | bỏ dấu cách trong tên máy 2.507; ô tên máy chỉ có tên hãng 661; `k` thành `khong` 46 |
| Có cờ nghi vấn (không đổi nhãn) | 35.446 |

**Giải thích.** Bộ kiểm dừng ở lỗi đầu tiên của mỗi dòng, nên không đoán được loại lỗi từ thông báo đầu tiên. Vì vậy dòng sai được thử lại sau khi bỏ phần máy: còn đúng mọi luật khác thì vẫn giữ khía cạnh và khen chê, vì mô hình ABSA không cần phần máy.

**Vấn đề.** 50,3% số dòng thuộc các lô chỉ ghi mã người phụ trách (`n01`, `n03`, `n05`, `n06`, `n08`), không ghi model, prompt hay bản hướng dẫn đã dùng. Nhãn LLM chỉ dùng được khi biết nó sinh ra thế nào.

**Hướng giải quyết.** Người phụ trách từng lô ghi hồ sơ lần gán (việc 1.3 trong [kế hoạch](ke-hoach.md#gđ1-dữ-liệu-nền-và-nhãn-gemini)).

### 02/12. Bảng phân bố và độ phủ

**Làm gì.** Viết `src/labeling/label_coverage.py`: đếm mỗi nhãn có bao nhiêu câu, đủ để train chưa, nhãn lệch nhau tới đâu, và phần đã gán có đại diện cho cả kho không (theo lô, video, hãng, đời máy, thời điểm, reply, độ dài).

**Kết quả** (số liệu minh họa, vì là nhãn LLM):
- Nhãn sạch phủ **38,3%** trong 473.739 câu có chữ. 1.332 video đã gán gần đủ (từ 95% số câu), 412 video gán dở, 2.938 video chưa có câu nào. Lô `n04`, `n11` chưa gán.
- **Máy ra mắt từ 2023 bị thiếu**: độ phủ 26,7%, hệ số đại diện 0,70 (dưới 0,8 là thiếu). Vivo (0,55) và Oppo (0,68) cũng thiếu.
- Nhãn rất lệch: ở chiều 2, nhãn nhiều nhất gấp 130 lần nhãn ít nhất. "Khác" chỉ có 165 câu, bảo hành dưới 1.000 câu, quảng cáo 824 câu.

**Giải thích.** Lấy tập test ngẫu nhiên từ phần đã gán thì máy đời mới bị thiếu (29,5% số câu so với 42,6% của cả kho), và nhãn hiếm sẽ có quá ít câu trong test để chấm riêng.

### 03/12 sáng. Gộp thêm lô, EDA nhãn LLM

**Làm gì.** Gộp thêm lô `n08` (43.067 dòng) và phần `Test_co_nhan` (4.500 dòng nhãn LLM), ghi hồ sơ lần gộp vào `gop.json`. Chạy notebook `3_eda_labeled_data`: kiểm nhãn bằng bộ kiểm, đo nhất quán, độ dài, phân bố, và nhãn gắn với nhóm nào.

**Kết quả** (số liệu minh họa):
- Lỗi dồn vào vài nguồn: `gemini-2.5-flash` sai luật 16,8% số dòng, `n06` 8,2%, `gemini-3.5-flash-lite` 5,3%, `n05` 2,9%; các nguồn khác dưới 1%. `gemini-4-hydrogen` tự đánh dấu "chưa chắc" ở 13,4% số dòng.
- Trên các câu ngắn lặp lại nhiều lần, 15,8% số dòng có nhãn chiều 1 khác nhãn đa số; 20,4% ở mục đích; 8,6% ở khía cạnh và khen chê. Lệch nhiều ở câu khen ngắn ("đẹp", "hay", "ngon").
- Cột tên máy có 2.593 mã khác nhau; chỉ 63,7% lượt nhắc dùng mã có trong danh mục.
- **Nhãn gắn với video mạnh hơn nhiều so với máy.** ICC × 100 theo video: ngữ cảnh 28, điện thoại 17, khía cạnh 3–13. Theo máy: 10, 5 và 0–4.

**Giải thích.** Bình luận cùng video giống nhau vì chủ đề riêng của video đó, không chỉ vì cùng máy. Nếu chia train và test theo từng câu, câu test sẽ có "anh em" cùng video nằm trong train, và điểm sẽ cao giả. Theo ước tính trong notebook, 1.000 câu lấy từ 187 video chỉ có giá trị bằng khoảng 740 câu độc lập.

**Hướng giải quyết.** Chia mọi tập theo `video_id`; giới hạn mỗi video góp tối đa 15 câu vào tập test. Đưa luật câu ngắn vào prompt cho lần gán sau. Cân nhắc gán lại lô `gemini-2.5-flash`. Tên máy cần một bảng chuẩn hóa (CV2) trước khi trả lời các câu hỏi theo máy.

### 03/12 chiều. Chọn tập test trong phần đã gán (`split-2.0`), lấy mẫu người gán

**Làm gì.** Thử 200 lần trên nhãn LLM để so các cách lấy mẫu, rồi trưởng nhóm duyệt cách mới:
- chỉ video có nhãn LLM phủ từ 95% số câu mới được làm video test;
- lấy khoảng 20% số câu của các video đó, chọn có cân theo đời máy (để giống cả kho) và theo nguồn gán (mỗi nguồn lớn ít nhất 8%);
- phần còn lại chia 5 phần theo video để chọn tham số;
- mẫu người gán chọn **theo tầng** trong video test: 23 tầng, gồm thêm 4 tầng mới (báo lỗi, minigame, không liên quan, người bình luận), vì cách cũ chỉ cho khoảng 9 câu minigame, 12 câu báo lỗi, 15 câu "không liên quan" (dưới 30 câu thì không chấm riêng được).

**Kết quả.**

| Đo gì | Số |
|---|---|
| Video test | 270, gồm 26.756 câu có chữ (26.600 câu có nhãn LLM) |
| Máy ra mắt từ 2023 trong video test | 45,8% số câu (cả kho 42,6%; phần gán đủ chỉ 29,5%) |
| Nguồn gán trong video test | từ 6,3% (`n01`) tới 25,7% (`n08`); 5 trong 9 nguồn lớn dưới mức 8% |
| Phần học | 1.474 video, 154.690 câu, chia 5 phần, mỗi phần 30.938 câu |
| Mẫu người gán | 1.002 câu từ 185 video; mỗi câu do 2 người gán; mỗi người 182–183 câu |
| Đợt hiệu chỉnh | 50 câu từ 48 video của phần học (không phải video test) |

**Giải thích.** Cân theo đời máy làm tập test giống cả kho hơn phần đã gán. Mức tối thiểu 8% mỗi nguồn chỉ đạt gần đúng, vì phải lấy trọn từng video và cân cùng lúc theo đời máy; số đạt thật được ghi trong `split.json`. Mỗi câu trong mẫu mang một trọng số (tầng càng được bốc dày thì trọng số càng nhỏ), nên tỉ lệ tính cho cả dữ liệu không bị lệch theo cách chọn.

**Vấn đề.** Với nhãn hiếm, những ca LLM bỏ sót nằm rải ở các tầng lớn và mang trọng số lớn, nên "LLM bắt được bao nhiêu phần trăm" (recall) của nhãn hiếm sẽ có khoảng tin cậy rộng. Video test chọn một lần rồi khóa: chọn lại là làm hỏng tập test đã giao cho người gán.

**Hướng giải quyết.** Báo cáo khoảng tin cậy đúng như nó rộng. Code không cho chọn lại video test nếu không có hai cờ `--chon-lai --ghi-de`.

### 03/12 tối. Gói train/valid, sắp xếp lại repo

**Làm gì.** Viết `src/models/train_data.py`: bỏ trọn câu của video test, gắn số phần 1–5 cho từng câu, xuất gói `train_valid.zip` cho nhóm mô hình. Sau đó sắp xếp lại repo để đưa lên GitHub:
- gom các hàm đọc, ghi file (SHA-256, CSV, zip) vào `src/io_utils.py`; trước đó riêng hàm băm SHA-256 đã bị chép ở 4 file;
- gỡ code khám phá nhãn đã xong (lấy mẫu chia lô, HAC, mã hóa mở, lô K, B7, B8) cùng test và notebook của nó;
- gộp 4 file thư viện thành một `requirements.txt`;
- đưa file nhãn gộp (45,7 MB, nén còn 12,0 MB) và gói train/valid (20,9 MB) lên git dạng zip; code tự giải nén;
- gộp tài liệu, viết báo cáo này.

**Kết quả.** Gói train/valid có 154.690 câu; không còn câu nào của video test. Sau khi sắp xếp lại, chạy lại bước làm sạch nhãn, chia video, bảng phân bố và lấy mẫu người gán: mọi file ra **giống hệt từng byte** bản trước (so SHA-256). Gói train/valid tạo lại có dữ liệu giống hệt, chỉ đổi một câu trong README của gói (gói nay nằm trong git). 445 test qua.

**Giải thích.** "Giống hệt từng byte" nghĩa là việc sắp xếp lại không đổi kết quả nào; số trong các báo cáo trước vẫn đúng với code hiện tại.

### 04/12 tối. Huấn luyện lại theo `split-2.0` và chấm mô hình mốc ABSA TF-IDF + hồi quy logistic trên tập test người gán

**Làm gì.** Xây dựng lại toàn bộ mô hình mốc ABSA TF-IDF + 56 bộ hồi quy logistic (`absa-tfidf-2.0`, Công việc 8–9) trên 5 phần học dùng chung của `split-2.0` (154.690 câu, 1.474 video, khớp 100% `train_valid.zip`, khử trùng văn bản từng vòng CV), huấn luyện bản chốt trên cả 5 phần (`artifacts/absa_tfidf/model.joblib`, 147.822 câu sau giới hạn ≤ 30 câu minigame/video, `C = 1.0`, `P(dien_thoai) >= 0.30`), rồi chấm đúng 1 lần bằng khung chung `src/models/evaluate.py` (`eval-1.0`) trên 1.002 câu tập test người gán (`nhan_binh_luan.jsonl`, 185 video, 23 tầng, bootstrap 1.000 lần theo video) cùng hai mốc bắt buộc `rule-v1.1` và `llm-gemini-clean` ([báo cáo chi tiết](../4-mo-hinh/bao-cao-absa-tfidf.md)).

**Kết quả (có trọng số tầng `N_h/n_h`, CI 95%):**

| Mô hình | Nhãn chiều 2 Macro-F1 | Nhãn chiều 2 Micro-F1 | Thái độ 4 lớp Macro-F1 | Thái độ 4 lớp Micro-F1 | Cặp khớp khía cạnh |
|---|---:|---:|---:|---:|---:|
| Luật mốc `rule-v1.1` | 0,531 [0,497; 0,567] | 0,533 [0,502; 0,567] | 0,399 [0,359; 0,439] | 0,539 [0,491; 0,590] | 523 |
| **TF-IDF + LR (`absa-tfidf-2.0`)** | **0,624 [0,589; 0,655]** | **0,624 [0,595; 0,652]** | **0,607 [0,571; 0,637]** | **0,636 [0,609; 0,662]** | **712** |
| Nhãn LLM (`llm-gemini-clean`) | 0,639 [0,612; 0,665]* | 0,681 [0,652; 0,708] | 0,648 [0,603; 0,686] | 0,690 [0,652; 0,729] | 743 |

*\*`khac` có 0 câu dương trong tập test; `llm-gemini-clean` có dương giả nên chia 14 nhãn (13 nhãn có dương là 0,688).*

**Giải thích.** Mô hình mốc tuyến tính vượt rõ `rule-v1.1` ở cả 4 chỉ số tổng (khoảng tin cậy 95% tách rời hoàn toàn; riêng thái độ Macro-F1 tăng `+0,208`), đạt ~92% trần LLM mà chạy trên CPU dưới 1 giây, không quá khớp so với 5 vòng CV và xuất trường `confidence` hiệu chuẩn tốt (`ECE = 0,0019` trên OOF).

**Vấn đề.** Precision của thái độ `tich_cuc` (`0,438`) và `tieu_cuc` (`0,451`) vẫn thấp hơn nhiều so với trần LLM (`0,628` / `0,656`) do đặc trưng túi từ hay bật đồng thời nhiều thái độ trên bình luận nhiều vế, phủ định hoặc mỉa mai; nhãn hiếm `bao_hanh_sua_chua` có Recall thấp (`0,364`, Precision `0,930`).

**Hướng giải quyết.** Giữ nguyên điểm chấm 1 lần của `absa-tfidf-2.0` (không chỉnh ngưỡng theo tập test) làm mốc đối chiếu trực tiếp cho mô hình BERT tiếng Việt (GĐ3.3) trên cùng `evaluate.py`.

### 05/12. Gộp ba nhánh mô hình, chạy cả chuỗi bằng PhoBERT

**Làm gì.** Gộp ba nhánh `nlquan`, `kien/absa-tfidf` và `xhquan/absa-bert` vào nhánh `gop-bert-pipeline` (chưa vào `main`). Bộ chấm validation của nhánh BERT chuyển sang `src/models/absa/val_metrics.py`, để `src/models/evaluate.py` của `main` vẫn là khung chấm duy nhất trên tập test. Lệnh chạy cả chuỗi có thêm hai tùy chọn: `--absa-dir` để suy luận bằng mô hình ABSA đã lưu, và bước `thu_thap` để chạy crawler một lượt (chỉ chạy khi ghi rõ `--tu thu_thap`). Sau đó chạy cả chuỗi bằng PhoBERT bản chốt trên kho v4, nạp vào một DB riêng và mở dashboard. Viết thêm [hướng dẫn chạy PhoBERT](../4-mo-hinh/huong-dan-chay-phobert.md) và [đánh giá PhoBERT đã dùng được tới đâu](../4-mo-hinh/bao-cao-danh-gia-phobert.md).

**Kết quả (số liệu minh họa).** Chuỗi chạy hết trong 54 phút trên GTX 1660 Ti: tiền xử lý 3 phút, suy luận 46 phút (khoảng 170 bình luận/giây), phân tích 5 phút. PhoBERT ghi 485.487 nhận xét từ 294.636 bình luận. Bước phân tích tự chặn công bố Q1–Q5 vì độ chính xác nhãn chưa được kiểm (`label_accuracy_not_verified`). Nạp vào DB riêng `smartphone_analytics_phobert` mất 14 phút. Lệnh kiểm DB qua cả 6 mục: đủ collection, đủ index, aggregates chỉ chứa số đếm, mention đúng contract v3, bình luận đủ trường, danh mục máy đủ ngày ra mắt. Dashboard đọc được cả 5 tab ([ảnh chụp](../4-mo-hinh/huong-dan-chay-phobert.md#dashboard-sau-lần-chạy-thử-ngày-0512)). Bộ test có 506 test, tất cả đều qua.

**Giải thích.** Hệ thống đã chạy thông từ dữ liệu thô tới dashboard bằng mô hình học máy, không chỉ bằng luật từ khóa. Đổi mô hình chỉ cần đổi `--absa-dir`. Như vậy việc chọn mô hình có thể làm sau mà không phải sửa chuỗi.

**Vấn đề.**
- Máy có driver NVIDIA 528 (CUDA 12.0) không chạy được PyTorch bản CUDA 12.6, trừ khi đặt `CUDA_MODULE_LOADING=LAZY`. Lỗi này cũng làm hỏng một test BERT.
- `mention_id` không chứa phiên bản mô hình, nên mỗi DB chỉ giữ được nhận xét của một phiên bản. Vì thế phải nạp PhoBERT vào DB riêng thì mới còn so được với luật mốc.
- Điểm test của PhoBERT (file `tom_tat_bert.md`) chưa chạy lại được bằng code trong repo. File đáp án dùng để chấm điểm này cũng khác mã SHA-256 với file đã dùng để chấm TF-IDF.
- Mỗi lần chạy, bước suy luận đọc lại cả kho. Với PhoBERT, việc này mất khoảng 45 phút.

**Hướng giải quyết.**
- Chấm lại PhoBERT bằng `evaluate.py` trên file nhận xét của lần chạy này, khi có đúng file đáp án.
- Trưởng nhóm quyết hai việc: chạy 3 hay 5 vòng, và phạm vi máy (quyết định 5).
- Sau đó so kết luận Q1–Q5 giữa luật mốc, TF-IDF và PhoBERT ([đánh giá PhoBERT mục 4](../4-mo-hinh/bao-cao-danh-gia-phobert.md#4-việc-cần-làm-để-chốt)).
- Nếu chạy PhoBERT hằng ngày, có thể chỉ suy luận bình luận mới. Việc này phải ghi vào đặc tả trước.

### 06/12. Khai thác thêm từ dữ liệu chưa dùng, không huấn luyện mô hình mới

**Làm gì.** Tối 05/12, nhánh `gop-bert-pipeline` và nhánh `tien/nhan-nguoi-mention` vào `main`. Sang 06/12, nhóm khai thác những thông tin dữ liệu v4 có sẵn mà Q1–Q5 chưa dùng: lượt like, chuỗi trả lời, một người viết dưới video của những máy nào, tuổi tài khoản, số video và người đăng ký của kênh người viết, giờ đăng, giá và chuyện đổi máy trong chữ. Phần này có [đặc tả khai thác thêm](../5-phan-tich/dac-ta-kham-pha.md) và code `src/analysis/explore_*.py`. Số được rút ra theo ba cách: đếm thẳng, dùng lại nhãn PhoBERT của lần chạy 05/12, hay dùng luật trên chữ và phép gom cụm không cần nhãn. Chạy trên cả kho v4 mất khoảng 2 phút. Kết quả đầy đủ ở [báo cáo khai thác thêm](../5-phan-tich/bao-cao-kham-pha.md).

**Kết quả.** Số đếm trực tiếp:
- có 160.793 người viết, 1% người viết nhiều nhất làm ra 21,1% số bình luận;
- tài khoản mới chiếm 2,8% số bình luận, kênh trống (0 video, 0 người đăng ký) chiếm 24,3%;
- tuần 1 chiếm 39,3% số bình luận của 4 tuần đầu sau ra mắt;
- reply đến sau bình luận gốc trung vị 5,2 giờ;
- crawler lấy được 86,5% số reply mà YouTube báo.

Số liệu minh họa:
- 43 trong 137 máy đủ cho Q1 khi gộp 4 tuần; 25 máy đủ từ 6 khía cạnh, và cả 25 đều là iPhone hay Samsung;
- tính theo like thì Net lệch trung vị 8,2 điểm (71 trong 100 máy lệch từ 5 điểm); đếm mỗi người một phiếu thì lệch 1,0 điểm, bỏ tài khoản mới thì lệch 0,4 điểm;
- ở những (máy, nhãn) mà reply và bình luận gốc cùng nói tới, 36,8% lượt so là phản bác (tính trên phản bác và đồng tình);
- người đã dùng máy có Net +19, người còn lại +7;
- cụm lời chê tách được các loại lỗi như sạc chậm, tụt pin, sọc màn, bung nắp lưng, sóng yếu, lag, nóng máy.

Bộ test có 549 test, trong đó 37 test mới cho phần này, tất cả đều qua.

**Giải thích.** Kết quả giúp ngay ba việc đang chờ:
- Với ngưỡng hiện tại, phạm vi so được theo khía cạnh là dòng cao cấp Apple và Samsung (quyết định 5).
- Trên nhãn PhoBERT, Net gần như không đổi khi đếm mỗi người một phiếu hay bỏ tài khoản mới, nhưng đổi nhiều khi tính theo like. Đây là gợi ý cho phép thử độ nhạy của Q1–Q5, chưa phải kết luận.
- Cụm lời chê của người đã dùng và của bình luận báo lỗi là điểm xuất phát cho bộ loại lỗi của Q5 (việc 4.4).

**Vấn đề.**
- Lần chạy đầu tính cả video so sánh vào phép đo khán giả chung. Người bình luận dưới video "A vs B" tự thành khán giả của cả hai máy, nên ba cặp đứng đầu đều là cặp của video so sánh. Đã sửa đặc tả và code: khán giả chung và trùng hãng chỉ dùng video một máy.
- Lúc chạy thử trên 20.000 bình luận, luật lên đời chỉ bắt được 1 câu, vì luật đòi động từ đứng trước "từ" và đòi tên máy có chữ số. Đã nới luật: không bắt buộc động từ, nhận từ chỉ hãng, và bên chỉ ghi số đời thì ghép thêm chữ đầu trong tên máy của bên kia. Dù vậy, cả kho cũng chỉ có 392 lần nhắc có đủ hãng ở hai bên.
- Giá được nhắc là hỗn hợp: giá máy mới, giá máy cũ, giá sửa, ngân sách. Ví dụ trung vị của iPhone 13 Pro Max chỉ 10 triệu.
- Luật giá, luật lên đời và các cụm lời chê chưa được duyệt tay.

**Hướng giải quyết.**
- Duyệt tay mẫu trong `data/kham_pha/mau_duyet.json` (file chỉ có `comment_id`), đo tỷ lệ đúng của hai luật trước khi dùng các số đó.
- Trưởng nhóm quyết hai việc: có dùng bảng độ đủ dữ liệu cho quyết định 5 không, và có thêm Net theo like, mỗi người một phiếu, bỏ tài khoản mới làm phép thử độ nhạy cho Q1–Q5 không.
- Khi có mô hình chính thức, chạy lại `explore_run` và `explore_figures`.

### 06/12, phần 2. Đưa số khai thác thêm lên dashboard

**Làm gì.** Sau mục trên, số khai thác thêm mới chỉ nằm trong `kham_pha.json` và trong báo cáo, người xem dashboard không thấy. Phần này đưa các số đó lên dashboard thành tab thứ 6, "Khai thác thêm". File được nạp vào MongoDB thành collection thứ 9 là `explore_results`, mỗi cặp (phiên bản phép đo, phiên bản nhãn) một document ([đặc tả lưu trữ mục 4.9](../6-luu-tru/dac-ta.md#49-collection-explore_results-kết-quả-khai-thác-thêm-thêm-0612)). Bước `nap_db` của chuỗi tự nạp file khi có. Lệnh riêng là `python -m src.storage.load_db --explore data/kham_pha/kham_pha.json`. API `/api/explore` trả nguyên số trong file, không tính lại, chỉ gắn thêm tên nhãn, tên mục đích và các phiên bản ([hướng dẫn dashboard](../7-hien-thi/huong-dan.md)).

**Kết quả.** Tab chia thẻ thành hai nhóm theo trường `number_kinds` của file. Nhóm số đếm trực tiếp có 7 thẻ, không gắn chip. Nhóm số liệu minh họa có 11 thẻ, mỗi thẻ gắn chip "Số liệu minh họa", và đầu trang có băng nêu lý do. Chưa nạp gì thì tab hiện lệnh cần chạy. Đã nạp file thật vào mongomock (bản MongoDB giả lập chạy trong bộ nhớ) rồi xem trang ở cả giao diện sáng và tối. Bộ test có 567 test, trong đó 18 test mới cho phần này, tất cả đều qua.

**Giải thích.** Người xem không phải mở báo cáo mới thấy các số này. Họ cũng luôn biết số nào đếm thẳng, số nào dựa trên nhãn mô hình hay luật chưa duyệt. Bộ nạp từ chối file có trường chữ bình luận hay định danh (`comment_id`, `author_hash`, `text`…) ở mọi mức lồng nhau, nên `mau_duyet.json`, file chứa `comment_id` để duyệt tay, không lọt vào DB được.

**Vấn đề.**
- Lúc soát chữ cho thẻ phản bác, thấy mục 7 của báo cáo khai thác thêm viết "41.183 cặp: 13.140 phản bác, 22.573 đồng tình, 8.816 lẫn". Ba số sau cộng lại là 44.529, không phải 41.183. Lý do: một cặp (reply, bình luận gốc) có thể được so ở nhiều (máy, nhãn). Đã sửa câu trong báo cáo, và câu "36,8% reply phản bác" ở mục trên. Không số nào đổi.
- Chưa chạy tab trên MongoDB thật, vì Docker chưa bật trên máy làm.

**Hướng giải quyết.** Chạy `python -m src.run --tu nap_db --den nap_db` trên MongoDB thật, mở tab và so số với báo cáo khai thác thêm.

### 06/12, phần 3. Khai thác thêm chạy trong chuỗi, tab báo khi dữ liệu ít

**Làm gì.** Sau phần 2 còn hai chỗ hở. Thứ nhất, `explore_run` là lệnh riêng, không nằm trong chuỗi theo lô. Bước `nap_db` nạp lại `kham_pha.json` đang có và ghi giờ nạp mới. Vì vậy sau khi cào thêm dữ liệu, tab có thể trông như mới mà số vẫn là số cũ. Thứ hai, với kho nhỏ (vd máy mới ra được vài ngày), nhiều phần không có hàng nào vượt ngưỡng: tab vẽ bảng chỉ có tiêu đề, viết "gồm 0 máy", và hiện "100% phản bác" tính trên 1 lượt mà không cảnh báo gì. Phần này sửa cả hai:
- Chuỗi `python -m src.run` có thêm bước `kham_pha`, đứng giữa phân tích và nạp DB. Bước này chạy trên đúng file tầng 2 và file nhận xét mà các bước trước vừa ghi. Lệnh mặc định giờ dừng sau bước này, thay vì sau bước phân tích ([luồng xử lý](luong-xu-ly.md#2-giai-đoạn-1-theo-lô)).
- Bộ nạp đọc thêm `kham_pha.manifest.json` cạnh file. Nó chỉ lấy giờ tính, cờ chạy thử (`limit`) và số dòng đầu vào khi SHA-256 của `kham_pha.json` ghi trong manifest khớp với file ([đặc tả lưu trữ mục 4.9](../6-luu-tru/dac-ta.md#49-collection-explore_results-kết-quả-khai-thác-thêm-thêm-0612)). Tab ghi "Tính lúc … trên N dòng tầng 2 và M dòng nhận xét". Lần tính là chạy thử thì băng cảnh báo ghi thêm một lý do.
- Tỷ lệ, trung bình hay trung vị tính trên dưới 30 đơn vị mang chip "ít dữ liệu", cùng ngưỡng với các tab khác. Phần không có hàng nào vượt ngưỡng thì ghi "Chưa đủ dữ liệu" kèm ngưỡng ([hướng dẫn dashboard mục 3](../7-hien-thi/huong-dan.md#3-quy-tắc-hiển-thị)).

**Kết quả.** Bộ test có 583 test, tất cả đều qua. Trong đó có 16 test mới: 5 cho bước `kham_pha`, 11 cho bộ nạp, API và cách vẽ tab. Hai test vẽ tab chạy thật `app.js` và `explore.js` bằng Node.js; máy không có Node.js thì hai test này được bỏ qua. Đã nạp `kham_pha.json` thật vào mongomock và xem trang. Tab ghi "Tính lúc 2026-12-06 01:21 UTC trên 473.786 dòng tầng 2 và 485.487 dòng nhận xét". Trang không có chip "ít dữ liệu" hay dòng "Chưa đủ dữ liệu" nào, vì mọi số đếm nền đều từ 30 trở lên. Với 6 bình luận tự soạn về 2 máy không có thật, mọi phần trống đều ghi rõ ngưỡng, và các tỷ lệ tính trên vài bình luận đều mang chip. Thẻ phản bác giờ ghi tỷ lệ chung "trên 35.713 lượt phản bác hay đồng tình", đúng mẫu số của tỷ lệ, thay cho "trên 44.529 lượt so" như trước.

**Giải thích.** Lệnh mặc định dừng sau khai thác thêm vì bước này không cần MongoDB hay khóa API, và chỉ tốn 85 giây trên v4 (theo manifest ngày 06/12). Lịch chạy mỗi ngày dùng lệnh mặc định, nên số khai thác thêm luôn theo cùng dữ liệu với các bước khác. Giờ tính lấy từ manifest chứ không lấy giờ nạp: nạp lại một file cũ thì giờ nạp mới, nhưng giờ tính vẫn cũ, nhìn vào là biết. Phải kiểm SHA-256 để manifest của một lần chạy khác không gán nhầm giờ tính cho file này.

**Vấn đề.**
- Bước `kham_pha` mới chạy trong test với hàm giả, chưa chạy trong cả chuỗi trên dữ liệu thật. Phép đo bên trong thì đã chạy riêng trên v4 sáng 06/12.
- Chạy lệnh mặc định bằng luật mốc sẽ tính lại và ghi đè `data/kham_pha/`. Số trong báo cáo khai thác thêm là của lần chạy bằng nhãn PhoBERT lúc 01:21 UTC ngày 06/12 (SHA-256 của `kham_pha.json` bắt đầu bằng `620add16b7bb`). Luật mốc không gán mục đích bình luận, nên lần chạy đó sẽ để thẻ "Mục đích bình luận" ghi "Chưa đủ dữ liệu". Hướng dẫn chạy PhoBERT đã ghi lời nhắc chép thư mục này ra trước khi chạy.
- Một số ngưỡng không có trong `kham_pha.json` (1.000 bình luận cho bảng theo máy và theo hãng, 30 cặp cho độ nâng, 100 tài liệu cho cụm lời chê). `explore.js` phải chép các ngưỡng này từ đặc tả vào hằng `SPEC_MIN`. Đổi ngưỡng ở đặc tả thì phải sửa cả hằng này.

**Hướng giải quyết.**
- Khi bật được MongoDB thật, chạy `python -m src.run --tu kham_pha --den nap_db`. Lệnh này không gọi lại mô hình: bước `kham_pha` đọc file nhận xét đang có (hiện là của PhoBERT, chạy ngày 05/12). Không thêm `--absa-dir`, vì lệnh sẽ dừng khi các bước sắp chạy không có bước suy luận.
- Lần tới tăng `EXPLORE_VERSION`, ghi các ngưỡng còn thiếu vào `kham_pha.json` để bỏ hằng `SPEC_MIN`.

### 06/12, phần 4. Chốt các quyết định, chọn PhoBERT, chuẩn bị bản nộp

**Làm gì.** Hạn nộp là 06/12. Trưởng nhóm tự chốt bốn quyết định (hạn nộp; không bắt buộc phần phân tán; không phân công thêm; câu quảng cáo gán `N`), và giao Claude chốt các quyết định còn lại với tiêu chí "dự án chạy ổn nhất". Mỗi quyết định ghi lý do và căn cứ vào [kế hoạch mục 3](ke-hoach.md#3-quyết-định); đặc tả liên quan sửa theo: phạm vi máy ([mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-0612)), luật quảng cáo ([đặc tả bộ nhãn mục 7](../3-gan-nhan/dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-2511), điểm 20), 8 điểm của tiền xử lý ([đặc tả tầng 2 mục 7](../2-tien-xu-ly/dac-ta.md#7-quyết-định-của-nhóm)). Hai lần chấm test (TF-IDF, PhoBERT) mà trưởng nhóm gửi được chép nguyên vào repo, kèm SHA-256 của file gốc. Ngoài ra:
- Sửa để máy chưa cài PyTorch vẫn chạy được: bộ test không còn dừng khi thiếu PyTorch (test BERT tự bỏ qua); suy luận bằng mô hình TF-IDF không còn nạp module BERT. Đầu ra không đổi, nên không tăng phiên bản.
- Sửa chữ cố định của dashboard theo quyết định: điều kiện của Q1, Q3a, Q3b, Q6; lý do chặn công bố; thẻ Q6 ghi "Cắt khỏi bản nộp"; dòng Q5 ở tab đầu nói rõ đếm mọi nhãn (552 = 503 lời chê ở 11 khía cạnh + 41 về cả máy + 8 về hãng).
- Viết [hướng dẫn demo](huong-dan-demo.md) và [đọc hiểu dự án](huong-dan-doc-du-an.md); chụp lại 6 tab từ DB của PhoBERT làm ảnh dự phòng.

**Kết quả.**
- **Chọn PhoBERT** (quyết định 13): trên tập test người gán, micro-F1 nhãn chiều 2 là 0,718 [0,695; 0,742], so với 0,624 [0,595; 0,652] của TF-IDF và 0,533 [0,502; 0,567] của luật; khoảng tin cậy không chồng nhau ([chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md)).
- **Phạm vi máy** (quyết định 5): bộ S23 Ultra đang có ở `config/analysis.yaml` là bộ đủ dữ liệu nhất, nên không phải sửa code. Trên bộ này, bước phân tích làm được 26 phép kiểm, 5 phép có ý nghĩa sau hiệu chỉnh Holm (kết quả sơ bộ, [đọc hiểu dự án mục 7](huong-dan-doc-du-an.md#7-kết-quả-q1q5-cho-galaxy-s23-ultra-sơ-bộ)).
- **Quảng cáo** (quyết định 12): chọn `N` không cần gán lại nhãn LLM hay huấn luyện lại. Phần nhãn LLM lệch luật mới khoảng 255 câu, dưới 0,2% của 154.690 câu huấn luyện.
- Dashboard chạy trên MongoDB thật với DB `smartphone_analytics_phobert`: lệnh kiểm DB qua cả 6 mục; 8 endpoint đều trả 200, tab "Sức khỏe hệ thống" mất khoảng 7 giây, các tab khác dưới 1 giây.
- Bộ test: 583 test. Máy không có PyTorch: 582 qua, 1 bỏ qua.

**Giải thích.** Phần lớn quyết định chọn cách giữ nguyên thứ đang chạy, vì mọi thay đổi ở tầng 2 hay ở nhãn đều phải chạy lại cả chuỗi (54 phút) và có thể làm lệch chữ mà PhoBERT đã học. Chỗ nào bản nộp chưa theo đúng đặc tả thì ghi thẳng là hạn chế: luật "chọn mô hình đơn giản nhất" chưa áp được vì máy chạy chuỗi không có file mô hình TF-IDF; kiểm định Q1–Q5 chưa qua phép kiểm sai số mô hình.

**Vấn đề.**
- Lúc kiểm demo, máy có hai MongoDB cùng cổng 27017: dịch vụ Windows (nghe ở 127.0.0.1) và một container Docker. Lệnh nạp thử ghi nhầm vào DB mặc định của dịch vụ Windows: 473.786 bình luận được ghi đè bằng file tầng 2 cùng phiên bản `processing-2.0`, chạy lại ngày 05/12 trên cùng dữ liệu v4, và 56.219 dòng aggregates của PhoBERT bị nạp nhầm. Đã xóa đúng 56.219 dòng đó theo `model_version`; 41.831 dòng của luật mốc còn nguyên. Mention không bị ghi gì vì lệnh nạp tự dừng khi trùng phiên bản khác. Container Docker và hai volume của nó đã xóa.
- File đáp án của tập test và số đồng thuận (κ) của người gán chưa có trong repo.

**Hướng giải quyết.** Việc sau hạn nộp theo thứ tự ở [kế hoạch](ke-hoach.md#làm-gì-sau-hạn-nộp): kiểm sai số mô hình cho Q2–Q4; chấm lại PhoBERT bằng file đáp án đưa vào repo; hồ sơ lần gán LLM; Q3b và Q6. Khi demo chỉ dùng một MongoDB ([hướng dẫn demo mục 3](huong-dan-demo.md#3-những-lệnh-không-được-chạy-trong-buổi-demo)).

## 6. Đang ở đâu, làm gì tiếp

**Đã có (06/12):** dữ liệu v4 và file tiền xử lý chung; bộ nhãn chốt và hướng dẫn gán; 181.290 câu nhãn LLM đã làm sạch; tập test 1.002 bình luận người gán; điểm của luật, TF-IDF, nhãn LLM và PhoBERT trên tập test; PhoBERT làm mô hình chính; chuỗi chạy theo lô từ dữ liệu thô tới dashboard 6 tab; mọi quyết định chốt kèm căn cứ; 583 test.

**Chưa có:** phép kiểm sai số mô hình theo máy × khía cạnh (nên kiểm định Q1–Q5 là sơ bộ); file đáp án của tập test và số đồng thuận người gán trong repo; hồ sơ lần gán cho một nửa nhãn LLM; Q3b, Q6.

**Việc tiếp theo, sau hạn nộp:** theo thứ tự ở [kế hoạch](ke-hoach.md#làm-gì-sau-hạn-nộp). Điểm yếu và cách sửa từng điểm: [đọc hiểu dự án mục 8](huong-dan-doc-du-an.md#8-điểm-yếu-phải-tự-nói-trước).

## 7. Bài học

| Ngày | Sai | Vì sao | Sửa, bài học |
|---|---|---|---|
| 21/10 | Đặt bộ 9 khía cạnh trước khi đọc dữ liệu | Tưởng bình luận YouTube giống đánh giá trên sàn | Đọc một mẫu ngẫu nhiên trước, rút nhãn từ dữ liệu |
| 22/11 | Chạy lại code lấy mẫu có thể xóa phiếu đã có người điền | Code ghi đè không hỏi | Phiếu đã có chữ thì giữ; muốn ghi đè phải nói rõ `--ghi-de` |
| 22/11 | Câu ví dụ của HAC đổi mỗi lần chạy | Duyệt một tập hợp không có thứ tự | Sắp xếp trước; kiểm bằng hai lần chạy khác nhau |
| 23/11 | Một ô phiếu thành `#NAME?` | Excel hiểu ô bắt đầu bằng `+` là công thức | Mở CSV bằng Data → From Text/CSV |
| 23/11 | Kappa thấp ở vài hành vi | Luật mơ hồ | Sửa định nghĩa; đo đồng thuận bằng kappa, không bằng % giống nhau |
| 26/11 | 17% nhãn AI phải sửa | Lỗi có quy luật | Kiểm toàn bộ, không chỉ 100 mẫu; tập test chỉ dùng nhãn người |
| 01/12 | Chọn video test trước khi có nhãn LLM | Chưa tính tới việc chọn mẫu theo tầng | Gán LLM trước, chọn test trong phần đã gán |
| 02/12 | Lỗi phần máy che mất lỗi khác của cùng dòng | Bộ kiểm dừng ở lỗi đầu tiên | Bỏ phần máy rồi kiểm lại mọi luật còn lại |
| 03/12 | Nhiều lô nhãn không rõ model nào gán | Không có mẫu hồ sơ bắt buộc từ đầu | Mỗi lần gán LLM phải ghi model, prompt, bản hướng dẫn, ngày |

## 8. Nguồn số liệu

Mọi số trong báo cáo chạy lại được từ code trong repo; riêng số của giai đoạn khám phá nhãn (mục 4) chạy lại từ code ở commit `e6f8215`, vì code đó đã gỡ khỏi bản hiện tại. File dữ liệu thô và file tiền xử lý nằm ngoài git (có tên người viết); file nhãn dùng chung nằm trong git.

| Mục | Nguồn | Phiên bản |
|---|---|---|
| Dữ liệu v4 | [đặc tả thu thập mục 7](../1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu) | 473.786 dòng, SHA-256 `722d0e1e…2b45` |
| Kiểm cấu trúc dữ liệu | notebook `1_raw_audit`, [báo cáo kiểm tra dữ liệu](../1-thu-thap/bao-cao-kiem-tra-du-lieu.md) | v4 |
| Tiền xử lý | `data/processed/comments.manifest.json`, [báo cáo tầng 2](../2-tien-xu-ly/bao-cao.md) | `processing-2.0`, SHA-256 `ecdb9cdb…3efe` |
| Luật mốc trên v4 | `data/aspect_mentions.manifest.json` | `rule-v1.1`, chạy 01/12 |
| Khám phá nhãn (mục 4) | code và báo cáo gốc ở commit `e6f8215` (thư mục `docs/ho-so/kham-pha-nhan/`, `src/labeling/`) và nhánh `kham-pha-nhan` | mẫu 600 bình luận, seed `20261122` |
| Làm sạch nhãn LLM | `data/labels/llm/lam_sach/bao_cao.json` | vào SHA-256 `acee93d2…1ad2`, ra `nhan_sach.jsonl` SHA-256 `725571ba…660f` |
| Phân bố và độ phủ | `data/labels/llm/lam_sach/phan_bo_do_phu.md` | `coverage-1.0` |
| EDA nhãn LLM | notebook `3_eda_labeled_data` (phần 3–9) | bản gộp 184.040 dòng |
| Chọn tập test | `data/labels/split.json` (trường `tong_ket`) | `split-2.0`, seed `20261203` |
| Mẫu người gán | `data/labels/mau_gop.manifest.json` (ngoài git, để người gán không thấy tầng) | `mau-gop-1.0` |
| Gói train/valid | `manifest.json` trong `data/labels/train_valid/train_valid.zip` | |
| Chấm tập test (`absa-tfidf-2.0`, `rule-v1.1`, `llm-gemini-clean`) | `data/danh_gia/<mô hình>/tom_tat.md`, [báo cáo ABSA TF-IDF](../4-mo-hinh/bao-cao-absa-tfidf.md) | `eval-1.0`, `gold` SHA-256 `6e4e6eea…22ac`, `mau` SHA-256 `e870c174…dad5` |
| Chạy cả chuỗi bằng PhoBERT (05/12) | `data/aspect_mentions.manifest.json`, `data/processed/comments.manifest.json` | `absa-phobert-v1.0`, đầu ra 485.487 dòng, SHA-256 `50703c68…789e9` |
| Chấm tập test (`absa-phobert-v1.0`, 05/12) | [chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md) (bản chép, file gốc SHA-256 `c05e8a12…4b10`) | `eval-1.0`, `gold` SHA-256 `fea5a43d…d1da`, `mau` SHA-256 `e870c174…dad5` |
| Kết quả Q1–Q5 của PhoBERT | `data/aggregates/current/business_questions.json` (lần chạy 05/12) | `cv12-questions-v4-contract3`, SHA-256 `52a9a131…4aa6` |
| Khai thác thêm (06/12) | `data/kham_pha/kham_pha.manifest.json`, [báo cáo khai thác thêm](../5-phan-tich/bao-cao-kham-pha.md) | `explore-1.0`; vào `comments.jsonl` SHA-256 `6fe90cbd…7f8a` (tầng 2 chạy lại 05/12), `aspect_mentions.jsonl` SHA-256 `50703c68…89e9`; ra `kham_pha.json` SHA-256 `620add16…9c1f` |
| Lịch sử làm việc | `git log` | |
