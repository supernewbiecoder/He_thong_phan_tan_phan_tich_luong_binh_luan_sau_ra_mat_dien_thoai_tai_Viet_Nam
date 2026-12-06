# Kế hoạch dự án

> Mục đích: Dự án đang ở đâu, làm gì tiếp, ai làm gì, quyết định nào đang chờ, tiến độ và yêu cầu của từng công việc; cập nhật lần cuối: 2026-12-06.

Đây là chỗ duy nhất ghi tiến độ của dự án. Trưởng nhóm cập nhật mục 1–3 mỗi tuần. Ai mở PR thì sửa dòng công việc của mình ở mục 4 trong cùng PR đó. Luật chi tiết của từng phần không nằm ở đây, mà ở đặc tả của phần đó ([mục lục tài liệu](../README.md)).

## 1. Tình hình

### Đang có gì

Nhóm đã có dữ liệu bản v4: 473.786 bình luận YouTube, kèm SHA-256 để ai cũng kiểm được mình đang dùng đúng bản ([đặc tả thu thập mục 7](../1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu)). Bộ nhãn đã chốt ngày 26/11, kèm [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md).

Code đã chạy được cả chuỗi: tiền xử lý, gán nhãn bằng luật từ khóa tạm thời (`rule-v1.1`), trả lời Q1–Q5, nạp MongoDB, dashboard. Toàn bộ test qua. Ngày 01/12 đã chạy tiền xử lý trên v4, ra file chung cho cả nhóm ([đặc tả tầng 2 mục 6](../2-tien-xu-ly/dac-ta.md#6-phiên-bản)). Nhãn LLM (phần lớn do Gemini gán) đã gộp được 184.040 dòng, khoảng 38,8% số bình luận có chữ; lô `n04`, `n11` chưa gán. Ngày 03/12 đã chọn video test trong phần đã có nhãn LLM, chia phần còn lại thành 5 phần (`data/labels/split.json` bản `split-2.0`), lấy mẫu người gán, xuất phiếu, và xuất gói train/valid cho nhóm mô hình (`data/labels/train_valid/train_valid.zip`). Cùng ngày repo được sắp xếp lại để đưa lên GitHub: file nhãn dùng chung vào git dạng zip, code khám phá nhãn đã xong được gỡ, tài liệu gộp lại. Câu chuyện từ đầu tới giờ: [báo cáo thí nghiệm](bao-cao-thi-nghiem.md).

Những thứ còn thiếu: một nửa số nhãn LLM chưa có hồ sơ lần gán; chưa ai gán tay tập test; chưa có mô hình theo bộ nhãn mới trên `main` (bốn nhánh đẩy lên ngày 02/12 đang chờ review, xem mục 4). Vì luật từ khóa chưa được đo, mọi con số hiện có đều là **số liệu minh họa**.

### Ngày 30/11 nhóm đổi hướng thế nào, vì sao

Khi đọc kỹ dữ liệu ở nhánh khám phá nhãn, nhóm thấy bình luận YouTube khác hẳn các bộ dữ liệu đánh giá sản phẩm có sẵn: khoảng một phần ba không nói gì về điện thoại, nhiều bình luận là cãi nhau, đùa, xin quà ([báo cáo thí nghiệm, ngày 26/11](bao-cao-thi-nghiem.md#2611-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)). Mô hình học từ dữ liệu có sẵn sẽ đoán sai nhiều trên YouTube. Từ đó trưởng nhóm quyết:

- **Tự gán nhãn cho chính dữ liệu YouTube.** Gemini gán nhãn toàn bộ bình luận để làm dữ liệu huấn luyện. Cả nhóm gán tay khoảng 1.000 bình luận để làm "đáp án" chấm điểm. Đáp án phải do người gán, vì không thể dùng Gemini để chấm chính Gemini.
- **Làm mô hình ABSA trước.** Mô hình đọc một bình luận và cho biết nó nói về khía cạnh nào, khen hay chê. Chọn phân tích bao nhiêu dòng máy thì để sau, khi có mô hình (quyết định 5).
- **Mô hình chính là BERT tiếng Việt**, nhưng luôn đặt cạnh những cách đơn giản hơn (luật từ khóa, TF-IDF + hồi quy logistic) và cạnh chính Gemini. Mô hình học từ nhãn Gemini thì khó giỏi hơn Gemini. Mô hình vẫn cần vì nó chạy nhanh, rẻ, chạy lại ra cùng kết quả, và chạy được trong luồng streaming.
- **Không mở lại các nhánh cũ.** `xhquan/cong-viec-8`, `kien/cong-viec-9`, `task12` và các nhánh trước 26/11 viết theo bộ nhãn cũ: không merge.

### Đang vướng ở đâu

Các việc nối nhau thành một chuỗi, chậm một việc là chậm cả mô hình:
1. Muốn chấm mô hình thì phải có tập test người gán.
2. Muốn lấy mẫu cho tập test thì phải chia video thành phần train và phần test trước, để không bình luận nào của video test lọt vào dữ liệu huấn luyện.
3. Muốn chia video và lấy mẫu thì phải có file tiền xử lý chạy trên v4.

Bước 3 xong ngày 01/12 (1.1). Chia video và lấy mẫu người gán xong ngày 03/12 (1.2, 2.2). Việc phải làm ngay bây giờ là đợt hiệu chỉnh (2.3), song song với hồ sơ lần gán LLM (1.3).

### Rủi ro

- **Gemini sai có quy luật thì mô hình học theo.** Ở nhánh khám phá nhãn, trưởng nhóm phải sửa nhãn do AI gán ở 17% số bình luận được kiểm ([báo cáo thí nghiệm, ngày 26/11](bao-cao-thi-nghiem.md#2611-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)). Chỉ tập test người gán mới cho biết Gemini sai ở đâu, nên càng làm sớm càng tốt.
- **Phần "máy nào" trong nhãn Gemini chưa dùng ngay được.** Trong hai phiếu thử do Gemini gán, bên hơn trong câu so sánh thường bị ghi bằng chữ tự do, tên máy mỗi chỗ viết một kiểu. Mô hình ABSA không cần phần này, nhưng Q3, Q4 thì cần. Phải kiểm trên cả 400 nghìn nhãn (1.3).
- **Chưa biết hạn nộp và chưa biết có bắt buộc streaming không** (quyết định 9, 10). Tên đề tài có chữ "hệ thống phân tán" và "luồng". Nếu bắt buộc, phần streaming là khối việc lớn chưa ai bắt đầu.

## 2. Lộ trình

Có năm giai đoạn. Ba giai đoạn đầu dẫn tới mô hình ABSA; giai đoạn cuối chờ quyết định phạm vi phân tích. Trong một giai đoạn, việc nào không chờ việc nào thì làm song song. Ai nhận việc thì điền tên vào cột "Ai".

### GĐ0. Nền móng

Đưa bộ nhãn mới vào code và tài liệu, để cả nhóm làm trên cùng một nền.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 0.1 | Đưa `main` lên GitHub | Trưởng nhóm | Xong |
| 0.2 | Bộ nhãn chốt, hướng dẫn gán, contract v3, luật mốc `rule-v1.1`, DB và dashboard theo bộ nhãn mới | Trưởng nhóm, Nguyễn Lê Quân | Xong 26/11 |
| 0.3 | Sửa và sắp xếp lại tài liệu theo hướng mới | Trưởng nhóm | Xong 03/12: tài liệu gộp lại, hồ sơ cũ thay bằng [báo cáo thí nghiệm](bao-cao-thi-nghiem.md) |

### GĐ1. Dữ liệu nền và nhãn Gemini

Chuẩn bị mọi thứ mà tập test và mô hình cần. Không cần nhãn người, làm được ngay.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 1.1 | Chạy tiền xử lý trên v4 (`python -m src.run --den suy_luan`), phát hành một file chung kèm SHA-256, điền số vào [báo cáo tầng 2](../2-tien-xu-ly/bao-cao.md) (CV6) | Trưởng nhóm (Claude chạy) | Xong 01/12. Còn: đưa file lên kho chung của nhóm; chạy notebook để điền nốt báo cáo |
| 1.2 | Chia video thành train và test theo `video_id`, khoảng 20–25% số video vào test, ghi `data/labels/split.json` (CV7) | Trưởng nhóm (Claude viết code) | Xong 01/12 (`split-1.0`, 940 video test). Thay 03/12 bằng `split-2.0`: 270 video test chọn trong phần đã có nhãn LLM, phần học chia 5 phần |
| 1.3 | Lập hồ sơ lần gán Gemini (model, prompt, bản hướng dẫn đã dùng, ngày); đưa nhãn về định dạng chung; đếm dòng lỗi ([đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini)) (CV1) | ___ | Biết bao nhiêu nhãn dùng được, lỗi loại gì |

### GĐ2. Tập test người gán

Cả nhóm gán tay khoảng 1.000 bình luận của video test. Đây là đáp án dùng để chấm mọi thứ về sau.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 2.1 | Sửa chỗ hướng dẫn gán lệch đặc tả về cách ghi câu so sánh | Trưởng nhóm | Xong 30/11 |
| 2.2 | Viết code: lấy mẫu người gán, xuất phiếu hiệu chỉnh, nhập nhãn Gemini, ghi bảng `gold_labels` (CV1, CV11) | Trưởng nhóm (Claude viết code); `gold_labels`: ___ | Lấy mẫu người gán và phiếu: xong 03/12 (`src/labeling/human_sample.py`, có test). Nhập nhãn LLM: `clean_llm.py` (02/12). Còn: ghi bảng `gold_labels` |
| 2.3 | Hiệu chỉnh: cả nhóm gán chung 50 bình luận, họp về chỗ lệch, sửa hướng dẫn thành bản `v1.0`. Hướng dẫn đổi thì cho Gemini gán lại phần bị ảnh hưởng. **Trước đó:** viết code đo đồng thuận cho nhiều người cùng gán và kappa khen chê (code hiện chưa có, [đặc tả gán nhãn mục 10](../3-gan-nhan/dac-ta.md#10-file-và-script)); chốt quyết định 12 | Cả nhóm; code đồng thuận: ___ | Hai người bất kỳ gán khá giống nhau (kappa ≥ 0,6) |
| 2.4 | Gán khoảng 1.000 bình luận, mỗi bình luận hai người gán độc lập, người thứ ba phân xử chỗ lệch, rồi khóa lại | Cả nhóm | Có tập test kèm SHA-256 |

### GĐ3. Mô hình ABSA

Huấn luyện trên nhãn Gemini của video train, chấm trên tập test.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 3.1 | Viết `evaluate.py` dùng chung: điểm từng nhãn, khoảng tin cậy. Viết khung ngay bằng dữ liệu giả (CV7) | ___ | Chấm được luật mốc và nhãn Gemini trên tập test |
| 3.2 | Mô hình mốc TF-IDF + hồi quy logistic (CV8, CV9) | B1 | Có bảng điểm trên tập test |
| 3.3 | Mô hình BERT tiếng Việt nhiều đầu ra ([đặc tả mô hình mục 6](../4-mo-hinh/dac-ta.md#6-huấn-luyện-và-lưu-mô-hình)) (CV8, CV9) | B1, B2 | Có bảng điểm, có phân tích lỗi phủ định, mỉa mai, so sánh |
| 3.4 | Đo luật lọc spam và tiếng Việt; thử mô hình spam ([đặc tả spam](../4-mo-hinh/dac-ta-spam.md)) (CV11) | Nguyễn Lê Quân | Quyết giữ hay đổi luật, có số đo |
| 3.5 | Chọn mô hình, đưa vào bước suy luận `src/models/run.py`, đổi `MODEL_VERSION` (CV8, CV9) | B1, B2 | Chạy lại cả chuỗi, test qua |

Huấn luyện thử 3.2 và 3.3 bắt đầu được ngay khi có 1.1 và 1.2; chỉ phần chấm điểm phải chờ tập test.

### GĐ4. Sau ABSA

Chưa lên chi tiết, vì còn chờ quyết định phạm vi phân tích (quyết định 5). Thứ tự dự kiến:

| # | Việc |
|---|---|
| 4.1 | Quyết phân tích bao nhiêu dòng máy, đặt lại Q1–Q6 (đề xuất ở [mục tiêu mục 7](muc-tieu.md#7-đề-xuất-đặt-lại-q1q6-khi-không-có-bộ-4-máy)); sửa `muc-tieu.md` và code phân tích, hiện chỉ nhận đúng bộ 4 máy (CV12) |
| 4.2 | Máy được nhắc, câu so sánh, chuẩn hóa tên máy; xem lại luật cho máy không gọi tên (CV10) |
| 4.3 | Danh mục máy: nguồn ngày ra mắt, đời trước, đối thủ cùng thời điểm (CV2) |
| 4.4 | Bộ loại lỗi cho Q5, làm trên một mẫu riêng các bình luận báo lỗi (CV1) |
| 4.5 | Trả lời Q1–Q6, kèm phép kiểm sai số mô hình và độ nhạy (CV12) |
| 4.6 | DB và dashboard với nhãn thật; streaming nếu môn bắt buộc (CV3, CV13) |
| 4.7 | Báo cáo, slide, kiểm tái lập (CV14). Viết dần từ bây giờ |

## 3. Quyết định đang chờ trưởng nhóm

Theo [AGENTS.md](../../AGENTS.md), không ai (kể cả trợ lý AI) được tự chọn thay những quyết định dưới đây. Số thứ tự giữ nguyên vì tài liệu khác dẫn theo số; quyết định 4 đã giải quyết.

| # | Cần quyết | Vì sao quan trọng |
|---|---|---|
| 9 | **Hạn nộp đồ án và hạn từng giai đoạn** (cần ngay) | Không có hạn thì không biết phải cắt phần nào. Q3b (so sánh trực tiếp) và Q6 là hai phần cắt được |
| 10 | **Môn có bắt buộc phần hệ thống phân tán (Kafka, Spark streaming) không** (cần ngay) | Tên đề tài có chữ "hệ thống phân tán", "luồng". Hiện mới có Kafka 1 máy để thử |
| 11 | **Ai nhận việc nào** (cần ngay) | Cột "Ai" ở mục 2 gần như trống |
| 5 | Phân tích bao nhiêu dòng máy, đặt lại Q1–Q6 thế nào (thay cho bộ 4 máy, đã bỏ ngày 26/11) | Quyết sau khi xong ABSA. Ảnh hưởng `muc-tieu.md`, code phân tích, dashboard |
| 2 | Bình luận không nêu tên máy: lấy máy của video, hay bỏ trống | Hơn một nửa bình luận rơi vào trường hợp này. Khi chạy luật mốc trên v4 (01/12, số liệu minh họa), 238.401 trên 307.557 nhận xét (77,5%) chỉ biết máy nhờ đoán theo video. Bỏ bước này thì Q1–Q5 mất khoảng ba phần tư dữ liệu; giữ thì phải đo đoán đúng bao nhiêu. Chờ đo ở CV10 |
| 1 | Có lấy bình luận 7 ngày trước ra mắt không | Crawler hiện bắt đầu từ ngày ra mắt; muốn có thì phải sửa crawler và crawl lại |
| 3 | Có bỏ `author_name` khỏi file dữ liệu chia sẻ không | Tên hiển thị là dữ liệu cá nhân, README hứa không lưu |
| 8 | Tiếp tục crawl bằng 2 khóa API ở 2 project, hay về 1 khóa và xin tăng hạn mức | Chính sách YouTube không cho mở nhiều project để tăng hạn mức ([hướng dẫn thu thập mục 9](../1-thu-thap/huong-dan.md#9-chia-việc-cho-hai-máy)) |
| 6 | Nhãn `FEATURES` của dữ liệu ngoài xếp vào phần cứng hay phần mềm | Ưu tiên thấp, vì dữ liệu ngoài giờ chỉ dùng để thử nghiệm |
| 7 | Q1 có tính cả lời khen chê chung về cả máy (`may_chung`) không | Đổi cách tính Q1 |
| 12 | **Bình luận quảng cáo, lừa đảo có nhắc mua bán, giá điện thoại: chiều 1 là `N` (không gán phần nào) hay `D` (gán `mua`, `gia`)** (cần trước đợt hiệu chỉnh) | Đặc tả chưa có luật. Nhãn LLM đang chia ba ngả (N 48%, D 31%, L 19% trên 824 câu, số liệu minh họa); mẫu người gán có khoảng 100 câu ở các tầng spam. Đề xuất ở [bảng tình huống 9.1](../3-gan-nhan/huong-dan-tinh-huong.md#9-tình-huống-mới-chưa-có-trong-đặc-tả) |

Quyết định riêng của bước tiền xử lý (kiểu dấu thanh, từ điển viết tắt, video tặng quà…) nằm ở [đặc tả tầng 2 mục 7](../2-tien-xu-ly/dac-ta.md#7-quyết-định-đang-chờ-nhóm).

**Đã quyết:**
- **20/11:** đơn vị phân tích là cả bình luận, đếm theo (bình luận, máy, khía cạnh); chạy theo lô mỗi ngày, streaming để sau.
- **26/11:** chốt bộ nhãn; contract dữ liệu lên v3, giữ chiều mục đích; bỏ bộ 4 máy.
- **30/11:** làm ABSA trước; nhãn Gemini dùng để huấn luyện, không bao giờ dùng làm tập test; tập test là một mẫu khoảng 1.000 bình luận do người gán, thay cho hai mẫu A và B của kế hoạch cũ ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)); mô hình chính là BERT, chấm cùng luật mốc `rule-v1.1`, TF-IDF + hồi quy logistic và nhãn Gemini (giải quyết quyết định 4); luật gán máy cho nhận xét về máy không gọi tên giữ nguyên, xem lại ở CV10; lộ trình gộp về file này.
- **03/12:** tập test lấy trong phần đã có nhãn LLM: video test là khoảng 20% số câu của các video gán đủ, cân đời máy theo kho, mỗi nguồn gán lớn ít nhất 8% (`split-2.0`); mẫu người gán thêm 4 tầng (báo lỗi, minigame, không liên quan, người bình luận); phần học chia 5 phần theo video để chọn tham số, tập test chấm mỗi mô hình một lần ([đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm), [đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)).

## 4. Tiến độ

✅ đã có trên `main` · ⚠️ có nhưng còn phải sửa · ❌ chưa có, hoặc bản cũ đã gỡ.

| CV | Việc | | Đang có | Còn thiếu |
|---|---|---|---|---|
| 1 | Gán nhãn | ⚠️ | Bộ nhãn chốt, hướng dẫn gán (trưởng nhóm, 26/11). Code xuất phiếu, kiểm và gộp phiếu, đo đồng thuận (Nguyễn Lê Quân, 26/11). Nhãn LLM đã gộp, trong git dạng zip (`toan_bo_merged_labelled_train.zip`, 03/12). Làm sạch nhãn LLM đã gộp: `src/labeling/clean_llm.py` + test (02/12); 03/12 gộp thêm lô `n08` (43.067 dòng) và `Test_co_nhan` (4.500 dòng nhãn LLM tách từ các video đã gán), hồ sơ lần gộp ở `data/labels/phieu_toan_bo_labelled/gop.json`: bản gộp 184.040 dòng (SHA-256 `acee93d2…1ad2`) giữ 181.290 dòng, trong đó 2.281 dòng chỉ giữ khen chê. Bảng phân bố, lệch nhãn, độ phủ: `src/labeling/label_coverage.py` + test (02/12); nhãn sạch phủ 38,3% kho, lô `n04`, `n11` chưa gán, máy ra mắt từ 2023 thiếu (hệ số 0,70), Vivo, Oppo thiếu | Hồ sơ lần gán cho các lô chỉ ghi mã người (`n01`, `n03`, `n05`, `n06`, `n08`). Lô `n02` ghi hai tên model (`gemini-4-hydrogen` trong bản gộp cũ, `gemini-flash` trong `Test_co_nhan`). Chưa hiệu chỉnh, chưa có tập test: phiếu mẫu gộp (1.002 câu, 11 người, mỗi câu hai người) và phiếu hiệu chỉnh 50 câu đã xuất 03/12 (`src/labeling/human_sample.py` + test), chưa ai gán. Code đồng thuận mới tính cho câu hai người gán: chưa tính được đợt hiệu chỉnh, kappa khen chê, đồng ý về máy, kappa người–LLM. Hồ sơ lần gán chưa có nên nhãn sạch chưa có `guideline_version` |
| 2 | Danh mục máy | ⚠️ | `config/pipeline.yaml`: 139 máy, 50 kênh, mọi máy có ngày ra mắt | Chưa ghi nguồn ngày ra mắt, chưa có đời trước. Làm sau ABSA |
| 3 | Cơ sở dữ liệu | ✅ ⚠️ | MongoDB 9 collection, script tạo, nạp, kiểm (Việt, 07/11; Nguyễn Lê Quân sửa 26/11). Lệnh nạp bình luận từ file Excel `load_xlsx` + test (04/12). Collection thứ 9 `explore_results` cho kết quả khai thác thêm + test (06/12) | Chưa nạp bảng `videos` |
| 4 | Contract dữ liệu | ✅ | `aspect-mention` v3, `comment-event` v3 | `author_name` (quyết định 3) |
| 5 | Dữ liệu ngoài | ⚠️ | Chuẩn hóa UIT-ViSD4SA về bộ nhãn chốt (phudatdam, 09/11; sửa 26/11) | Ưu tiên thấp, chỉ để thử nghiệm |
| 6 | Tiền xử lý | ✅ ⚠️ | Đủ bước, có test, đặc tả, báo cáo (trưởng nhóm, 16–20/11). Đã chạy trên v4 ngày 01/12, file chung SHA-256 `ecdb9cdb…3efe` | File chưa đưa lên kho chung; báo cáo còn ô chờ notebook; 8 quyết định ở đặc tả tầng 2 mục 7 |
| 7 | Khung đánh giá | ⚠️ | Chia video `split-2.0` (03/12): `src/models/split.py` + test; `data/labels/split.json` (có trong git; nhãn sạch SHA-256 `725571ba…660f`): 270 video test (26.756 câu có chữ), phần học 1.474 video (154.690 câu có nhãn) chia 5 phần; máy ra mắt từ 2023 chiếm 45,8% câu của video test (kho 42,6%). Bản `split-1.0` (01/12, 940 video test) đã bỏ. Ghép train và validation: `src/models/train_data.py` + test (03/12); gói `data/labels/train_valid/train_valid.zip` (154.690 câu, cột `phan` 1–5) có trong git. Khung chấm `src/models/evaluate.py` (`eval-1.0`, 04/12) + test, chạy thử trên dữ liệu giả | Chưa chấm mô hình nào: chờ nhãn người của tập test |
| 8 | Mô hình khía cạnh | ⚠️ | Bản cũ đã gỡ khỏi `main`; nhánh `xhquan/cong-viec-8` theo bộ nhãn cũ, không merge. Hai nhánh theo bộ nhãn chốt đã gộp ở nhánh `gop-bert-pipeline` (vào `main` tối 05/12, không qua PR): `kien/absa-tfidf` (TF-IDF + hồi quy logistic, `absa-tfidf-2.0`, đã chấm tập test người gán, [báo cáo](../4-mo-hinh/bao-cao-absa-tfidf.md)) và `xhquan/absa-bert` (mô hình đa đầu ra `absa-1.0`: TF-IDF, ViSoBERT, PhoBERT; ViSoBERT và PhoBERT mới chạy 3/5 vòng; PhoBERT bản chốt học trên cả 5 phần, file ở `artifacts/absa/`, ngoài git) | Review phần đã gộp (vào `main` chưa qua review); chấm PhoBERT trên tập test bằng script có trong repo; chọn mô hình theo [đặc tả mô hình](../4-mo-hinh/dac-ta.md) mục 6. Bằng chứng đang có và việc cần làm để chốt: [đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md) |
| 9 | Mô hình cảm xúc | ⚠️ | Bản cũ đã gỡ; nhánh `kien/cong-viec-9` không merge. Làm chung mô hình ABSA với CV8 (56 đầu ra nhãn chiều 2 × thái độ) | Như CV8 |
| 10 | Máy được nhắc | ⚠️ | Luật mốc nhận tên máy (trưởng nhóm, 20/11) | Chưa đo, chưa nhận câu so sánh. Làm sau ABSA |
| 11 | Spam | ✅ ⚠️ | Đo luật bằng 533 nhãn người mẫu A; mô hình học trên nhãn Gemini của video train (Nguyễn Lê Quân, 02/12; gộp vào `main` 04/12). **Quyết giữ luật** (precision 14%, gắn nhầm gần như toàn minigame không nói về điện thoại; [đặc tả spam mục 6](../4-mo-hinh/dac-ta-spam.md#6-kết-quả-0212)) | Chưa so được mô hình với luật trên nhãn người (5 spam trong video test, tính theo `split-1.0` cũ). Đề xuất cờ `is_minigame`. Đo lại theo `split-2.0` khi có mẫu gộp |
| 12 | Phân tích Q1–Q5 | ✅ ⚠️ | Đếm, khoảng tin cậy, kiểm định, có test (Hải Minh, 09/11; sửa 26/11). Chế độ chỉ đếm mọi máy `--all-models` + test (04/12): ra `aggregates` cho dashboard, không tính Q1–Q5 | Q1–Q5 chỉ nhận đúng bộ 4 máy. Chờ quyết định 5 |
| 13 | Dashboard | ✅ ⚠️ | API và dashboard đọc MongoDB (Nguyễn Lê Quân, 17/11, sửa 26/11). Thêm tab trả lời câu hỏi Q1–Q6 với bảng khả thi (đề xuất, chờ Việt góp ý và trưởng nhóm duyệt); đã chạy trên v4 (02/12, [báo cáo mục 7](../7-hien-thi/bao-cao.md#7-tab-trả-lời-câu-hỏi-và-khả-thi-q1q6-0212)); gộp vào `main` 04/12 | Số trên dashboard là số liệu minh họa. Khối Q6 chờ API Q6 ở nhánh `viet/mongodb-schema-q6-api` (PR #2): chờ review |
| 14 | Báo cáo | ⚠️ | Báo cáo tầng 2, báo cáo kiểm tra dữ liệu, báo cáo dashboard; [báo cáo thí nghiệm](bao-cao-thi-nghiem.md) kể lại cả dự án theo ngày (03/12) | Báo cáo tầng 2 còn thiếu số; chưa có báo cáo kết quả Q1–Q5 |
| 15 | Nguồn ngoài YouTube | ❌ | | |
| — | Chuỗi chạy theo lô | ✅ ⚠️ | `python -m src.run` (trưởng nhóm, 20/11). Đã chạy tới bước suy luận trên v4 (01/12). Nhánh `gop-bert-pipeline` (vào `main` tối 05/12) thêm hai tùy chọn: `--absa-dir` (suy luận bằng mô hình ABSA đã lưu) và bước `thu_thap` (crawler một lượt, chỉ chạy khi ghi rõ `--tu thu_thap`). Ngày 05/12 đã chạy cả chuỗi bằng PhoBERT trên v4, nạp vào DB riêng tới dashboard (số liệu minh họa, [ảnh](../4-mo-hinh/huong-dan-chay-phobert.md#dashboard-sau-lần-chạy-thử-ngày-0512)). Ngày 06/12 thêm bước `kham_pha` (khai thác thêm) giữa phân tích và nạp DB; lệnh mặc định giờ dừng sau bước này | Chưa chạy thử bước `thu_thap` với khóa API thật. Bước `kham_pha` chưa chạy trong cả chuỗi trên dữ liệu thật (mới có test). Q1–Q5 vẫn chỉ nhận bộ 4 máy cũ (quyết định 5) |
| — | Khai thác thêm từ dữ liệu | ✅ ⚠️ | Các phép đo không cần huấn luyện mô hình mới: mức tập trung người viết, khán giả chung giữa các máy, tuổi tài khoản và kênh người viết, nhịp thời gian, độ đủ dữ liệu theo ngưỡng Q1–Q5, Net bốn cách đếm, phản bác trong chuỗi trả lời, mục đích, người đã dùng, giá được nhắc, lên đời, cụm lời chê (`src/analysis/explore_*.py` + test, [đặc tả](../5-phan-tich/dac-ta-kham-pha.md)). Đã chạy trên v4 với nhãn PhoBERT (06/12, [báo cáo](../5-phan-tich/bao-cao-kham-pha.md), phần lớn là số liệu minh họa). Đẩy thẳng lên `main` theo yêu cầu của người giao việc. Cũng ngày 06/12 đưa lên dashboard: collection thứ 9 `explore_results`, `load_db --explore` (tự nạp trong `nap_db` khi có file), API `/api/explore`, tab "Khai thác thêm" có chip số liệu minh họa + test; đã xem trên mongomock với file thật. Sau đó cùng ngày: thành bước `kham_pha` của chuỗi, tab ghi giờ tính (đọc ở manifest), gắn chip "ít dữ liệu" khi tỷ lệ tính trên dưới 30 đơn vị và ghi "Chưa đủ dữ liệu" kèm ngưỡng ([báo cáo thí nghiệm](bao-cao-thi-nghiem.md#0612-phần-3-khai-thác-thêm-chạy-trong-chuỗi-tab-báo-khi-dữ-liệu-ít)) | Chưa duyệt tay luật giá, luật lên đời và mẫu cụm lời chê (`data/kham_pha/mau_duyet.json`). Tab mới chưa chạy trên MongoDB thật. Dùng vào quyết định 5, việc 4.4 và phép thử độ nhạy Q1–Q5 thì cần trưởng nhóm quyết |
| — | Crawler | ✅ ⚠️ | Code, config, dữ liệu v4 | Quyết định 1, 8 |

## 5. Ai làm gì

| Nhóm | Số người | Phụ trách |
|---|---|---|
| Trưởng nhóm | 1 | Chốt quyết định, review PR, giữ tài liệu thống nhất, điều phối gán nhãn |
| A. Dữ liệu và DB | 3 | CV2, CV3, CV5, CV6 |
| B. Mô hình | 6 | CV8, CV9, CV10, CV11 (B1: khía cạnh, B2: thái độ, B3: lọc và máy được nhắc) |
| C. Tích hợp và đánh giá | 2 | CV7, CV12, CV13, CV14 |
| Cả nhóm | 11 | Gán nhãn (CV1) |

Thứ tự phụ thuộc chính: tiền xử lý (CV6) → chia video (CV7) → tập test (CV1) → mô hình ABSA (CV8, CV9) → phân tích (CV12) → dashboard, báo cáo (CV13, CV14). Nhãn Gemini đi thẳng vào mô hình. CV15 làm sau khi CV6 xong.

## 6. Yêu cầu từng công việc

Mỗi công việc điền người phụ trách và hạn trước khi bắt đầu.

### Công việc 1: Gán nhãn dữ liệu YouTube
Phụ trách: cả nhóm, trưởng nhóm điều phối · Hạn: ___ · Ưu tiên: rất cao

Có hai nguồn nhãn. Nhãn LLM (phần lớn Gemini) cho toàn bộ bình luận, dùng để huấn luyện (tới 03/12 đã gộp 184.040 dòng): cần lập hồ sơ lần gán và kiểm định dạng. Nhãn người cho khoảng 1.000 bình luận của video test, dùng làm đáp án: gán theo [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md), hiệu chỉnh 50 bình luận trước, mỗi bình luận hai người gán độc lập trên phiếu trống (không xem nhãn Gemini), người thứ ba phân xử. Cách làm chi tiết: [đặc tả gán nhãn](../3-gan-nhan/dac-ta.md). Sau ABSA còn phần bộ loại lỗi cho Q5.

### Công việc 2: Danh mục máy
Phụ trách: ___ · Hạn: ___ · Ưu tiên: trung bình, làm sau ABSA

Mỗi máy cần mã, tên, hãng, ngày ra mắt có nguồn dẫn, đời trước (`predecessor`), đối thủ cùng thời điểm. Sửa các lỗi đã biết trong `config/pipeline.yaml`: Note 20 Ultra khai hai tên (`notefive`, `note20u`); vài cặp đối thủ không cùng thời điểm (iPhone 11 Pro với Note 20 Ultra, iPhone 18 Pro Max với Vivo X100 Pro). Thêm bảng chuẩn hóa tên máy từ cột `ten_may` của nhãn Gemini, để mỗi máy chỉ có một mã.

### Công việc 3: Cơ sở dữ liệu
Phụ trách: ___ · Hạn: ___ · Ưu tiên: trung bình

Các collection theo [thiết kế dữ liệu](thiet-ke-du-lieu.md). Bảng `aggregates` chỉ lưu số đếm, không lưu phần trăm. Có index cho Q3b và Q5. Nạp lại bao nhiêu lần cũng không sinh bản trùng.

### Công việc 4: Contract dữ liệu
Phụ trách: trưởng nhóm · Ưu tiên: đã xong

Định dạng dữ liệu mà mọi phần phải theo ([contracts/](../../contracts/aspect-mention.schema.json), [thiết kế dữ liệu](thiet-ke-du-lieu.md)). Đổi trường nào cũng phải tăng `schema_version` và báo cả nhóm.

### Công việc 5: Dữ liệu ngoài có nhãn
Phụ trách: ___ · Hạn: ___ · Ưu tiên: thấp

UIT-ViSD4SA đã chuẩn hóa về bộ nhãn chốt. Vì bình luận YouTube khác hẳn đánh giá trên sàn bán hàng, dữ liệu ngoài chỉ dùng để thử xem nó giúp được bao nhiêu khi chuyển sang YouTube, không thay nhãn YouTube và không làm tập test ([đặc tả mô hình mục 3](../4-mo-hinh/dac-ta.md#3-dữ-liệu-có-nhãn-từ-bên-ngoài)).

### Công việc 6: Tiền xử lý
Phụ trách: ___ · Hạn: ___ · Ưu tiên: rất cao

Code đã đủ (`processing-2.0`). Việc còn lại là chạy trên v4, ghi số dòng và SHA-256 vào [bảng phiên bản](../2-tien-xu-ly/dac-ta.md#6-phiên-bản), phát hành một file chung cho cả nhóm.

### Công việc 7: Khung đánh giá chung
Phụ trách: ___ · Hạn: ___ · Ưu tiên: rất cao

Hai thứ dùng chung cho mọi mô hình. Một là file chia video `split.json`: video test và 5 phần học, chia theo `video_id`, seed cố định, phải có trước khi lấy mẫu người gán và trước khi huấn luyện (bản `split-2.0` xong 03/12). Hai là `evaluate.py`: tính precision, recall, F1 từng nhãn và cho thái độ, có trọng số của mẫu người gán, khoảng tin cậy theo video. Tập test không được dùng để chọn tham số.

### Công việc 8 và 9: Mô hình ABSA (khía cạnh và thái độ)
Phụ trách: B1 (khía cạnh), B2 (thái độ) · Hạn: ___ · Ưu tiên: rất cao

Một mô hình đọc cả bình luận, cho biết bình luận nói về những khía cạnh nào và khen hay chê từng khía cạnh. Một khía cạnh có thể vừa được khen vừa bị chê. Học trên nhãn Gemini của video train. Đi từ đơn giản tới phức tạp: luật mốc, TF-IDF + hồi quy logistic, rồi BERT tiếng Việt. Chấm tất cả cùng nhãn Gemini trên tập test, chọn mô hình đơn giản nhất mà kết luận không đổi ([đặc tả mô hình](../4-mo-hinh/dac-ta.md)).

### Công việc 10: Máy được nhắc
Phụ trách: B3 · Hạn: ___ · Ưu tiên: cao, làm sau ABSA

Xác định mỗi nhận xét nói về máy nào. Đã có luật mốc (`src/models/target_model.py`). Còn phải: đo luật trên tập test; quyết có lấy máy của video khi bình luận không nêu tên (quyết định 2); nhận câu so sánh và bên hơn; dùng bảng chuẩn hóa tên máy của CV2; xem lại luật cho máy không gọi tên ([đặc tả bộ nhãn mục 9](../3-gan-nhan/dac-ta-bo-nhan.md#9-hạn-chế)).

### Công việc 11: Phát hiện spam
Phụ trách: Nguyễn Lê Quân · Hạn: ___ · Ưu tiên: trung bình

Đo luật lọc spam và luật nhận tiếng Việt bằng nhãn người của mẫu gộp, rồi so với một mô hình học máy học trên nhãn Gemini. Chỉ thay luật khi mô hình tốt hơn rõ rệt ([đặc tả spam](../4-mo-hinh/dac-ta-spam.md)).

### Công việc 12: Phân tích Q1–Q5
Phụ trách: C · Hạn: ___ · Ưu tiên: trung bình, làm sau ABSA

Đếm khen, chê từ bảng `aspect_mentions`, trả lời các câu hỏi theo [muc-tieu.md](muc-tieu.md): khoảng tin cậy bằng cách rút lại theo video, hiệu chỉnh Holm cho từng câu, chỉ kết luận khi có ý nghĩa thống kê, kèm phép kiểm sai số mô hình và độ nhạy. Code hiện chỉ nhận bộ 4 máy; sửa khi có quyết định 5.

### Công việc 13: Dashboard
Phụ trách: Nguyễn Lê Quân · Hạn: ___ · Ưu tiên: trung bình

Dashboard đọc MongoDB qua API. Chỗ nào còn số liệu minh họa thì phải ghi rõ.

### Công việc 14: Báo cáo và slide
Phụ trách: C và mỗi người phần mình · Hạn: ___ · Ưu tiên: làm liên tục

Mỗi công việc xong thì nộp một đoạn: đã làm gì, kết quả, hạn chế. Không dồn vào tuần cuối. Cuối cùng một người không làm phần đó chạy lại từ dữ liệu v4, phải ra đúng số trong báo cáo.

### Công việc 15: Bổ sung nguồn dữ liệu ngoài YouTube
Phụ trách: ___ · Hạn: ___ · Ưu tiên: trung bình (khảo sát), thấp (thu thập)

YouTube có rất ít bình luận của người đã dùng máy, mà Q2, Q5 cần loại này. Bước 1, khảo sát trong một tuần: mục đánh giá trên trang bán hàng (TGDĐ, CellphoneS, FPT Shop), rồi diễn đàn (Tinh tế, Voz); với mỗi nguồn xem điều khoản có cho lấy không, có dữ liệu trong cửa sổ ra mắt không, mỗi máy bao nhiêu bình luận, có nhãn "đã mua" hay số sao không; chốt một nguồn. Bước 2, viết crawler cho nguồn đó: ghi đúng schema bình luận hiện có (`source` là tên nguồn, `video_id` hiểu là id trang gốc, dùng chung `AUTHOR_SALT`), giới hạn tốc độ crawl. Không làm Facebook, TikTok, Shopee. Khi phân tích, báo cáo từng nguồn trước rồi mới gộp.

### Để sau: streaming
Chạy theo lô trước (chốt 20/11). Streaming làm khi đã có Q1–Q5 trên dữ liệu thật: phát lại dữ liệu qua Kafka, xử lý bằng Spark, ghi vào MongoDB ([luồng xử lý mục 3](luong-xu-ly.md#3-giai-đoạn-2-streaming-để-sau)). Có bắt buộc hay không: quyết định 10.

## 7. Quy tắc chung

- Dùng trợ lý AI thì AI phải theo [AGENTS.md](../../AGENTS.md); người dùng AI chịu trách nhiệm kiểm lại kết quả.
- Mỗi người làm trên nhánh riêng, mở PR vào `main`, có ít nhất một người review.
- Số nào đưa vào báo cáo cũng phải chạy lại được từ code trong repo, ghi rõ phiên bản dữ liệu.
- Không sửa dữ liệu thô. Dữ liệu đã xử lý luôn có phiên bản mới.
- Biểu đồ dùng nhãn chưa được đo trên tập test phải ghi "số liệu minh họa".
- Một công việc chỉ tính là xong khi: chạy lại được bằng một lệnh; nếu có luật hay mô hình thì có số đo trên tập test chung, so với luật mốc; đặc tả, test và dòng ở mục 4 được sửa trong cùng PR.
