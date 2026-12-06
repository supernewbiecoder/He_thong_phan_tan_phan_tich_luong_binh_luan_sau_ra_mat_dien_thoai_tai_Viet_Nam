# Kế hoạch dự án

> Mục đích: Dự án đang ở đâu, làm gì tiếp, ai làm gì, quyết định nào đang chờ, tiến độ và yêu cầu của từng công việc; cập nhật lần cuối: 2026-11-28.

Đây là chỗ duy nhất ghi tiến độ của dự án. Trưởng nhóm cập nhật mục 1–3 mỗi tuần. Ai mở PR thì sửa dòng công việc của mình ở mục 4 trong cùng PR đó. Luật chi tiết của từng phần không nằm ở đây, mà ở đặc tả của phần đó ([mục lục tài liệu](../README.md)).

## 1. Tình hình

### Đang có gì (28/11, ngày nộp)

Nhóm đã có dữ liệu bản v4: 473.786 bình luận YouTube, kèm SHA-256 để ai cũng kiểm được mình đang dùng đúng bản ([đặc tả thu thập mục 7](../1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu)). Bộ nhãn đã chốt ngày 20/11, kèm [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md).

Hệ thống chạy cả chuỗi theo lô bằng một lệnh: tiền xử lý, suy luận bằng mô hình PhoBERT (`absa-phobert-v1.0`), đếm và kiểm định Q1–Q5, khai thác thêm, nạp MongoDB, rồi xem trên dashboard 6 tab. Cách chạy cho buổi demo: [hướng dẫn demo](huong-dan-demo.md). Toàn bộ 583 test qua.

Nhãn có hai đường. 181.290 câu nhãn LLM (phần lớn do Gemini gán) đã làm sạch, dùng để huấn luyện. Tập test 1.002 bình luận của 185 video test do người gán, dùng để chấm. Trên tập test, PhoBERT đứng đầu các mô hình: micro-F1 nhãn chiều 2 là 0,718, so với 0,624 của TF-IDF và 0,533 của luật từ khóa (quyết định 13 ở mục 3).

Những thứ còn thiếu, phải nói rõ khi nộp:
- chưa kiểm sai số mô hình theo máy × khía cạnh, nên số Q1–Q5 là **kết quả sơ bộ**, và dashboard vẫn tự chặn chữ "kết luận";
- điểm test của PhoBERT chấm ở máy khác, file đáp án chưa có trong repo;
- một nửa số nhãn LLM chưa có hồ sơ lần gán;
- Q3b (so sánh trực tiếp) và Q6 (seeding) cắt khỏi bản nộp (quyết định 9).

Câu chuyện từ đầu tới giờ: [báo cáo thí nghiệm](bao-cao-thi-nghiem.md). Đọc hiểu cả dự án, từng quyết định và nguồn số liệu: [đọc hiểu dự án](huong-dan-doc-du-an.md).

### Ngày 22/11 nhóm đổi hướng thế nào, vì sao

Khi đọc kỹ dữ liệu ở nhánh khám phá nhãn, nhóm thấy bình luận YouTube khác hẳn các bộ dữ liệu đánh giá sản phẩm có sẵn: khoảng một phần ba không nói gì về điện thoại, nhiều bình luận là cãi nhau, đùa, xin quà ([báo cáo thí nghiệm, ngày 20/11](bao-cao-thi-nghiem.md#2011-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)). Mô hình học từ dữ liệu có sẵn sẽ đoán sai nhiều trên YouTube. Từ đó trưởng nhóm quyết:

- **Tự gán nhãn cho chính dữ liệu YouTube.** Gemini gán nhãn toàn bộ bình luận để làm dữ liệu huấn luyện. Cả nhóm gán tay khoảng 1.000 bình luận để làm "đáp án" chấm điểm. Đáp án phải do người gán, vì không thể dùng Gemini để chấm chính Gemini.
- **Làm mô hình ABSA trước.** Mô hình đọc một bình luận và cho biết nó nói về khía cạnh nào, khen hay chê. Chọn phân tích bao nhiêu dòng máy thì để sau, khi có mô hình (quyết định 5).
- **Mô hình chính là BERT tiếng Việt**, nhưng luôn đặt cạnh những cách đơn giản hơn (luật từ khóa, TF-IDF + hồi quy logistic) và cạnh chính Gemini. Mô hình học từ nhãn Gemini thì khó giỏi hơn Gemini. Mô hình vẫn cần vì nó chạy nhanh, rẻ, chạy lại ra cùng kết quả, và chạy được trong luồng streaming.
- **Không mở lại các nhánh cũ.** `xhquan/cong-viec-8`, `kien/cong-viec-9`, `task12` và các nhánh trước 20/11 viết theo bộ nhãn cũ: không merge.

### Làm gì sau hạn nộp

Không còn việc nào chặn bản nộp. Nếu làm tiếp thì theo thứ tự:
1. **Kiểm sai số mô hình** cho Q2–Q4 bằng bảng nhầm lẫn theo (máy, nhãn) mà `evaluate.py` ghi ra. Qua được thì bỏ chữ "sơ bộ" ([mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)).
2. **Chấm lại PhoBERT bằng file đáp án đưa vào repo**, và đếm xem đáp án có câu quảng cáo nào ghi `D` không (quyết định 12).
3. **Hồ sơ lần gán LLM** (1.3), rồi đo phần "máy nào" trong nhãn LLM.
4. **Q3b và Q6**: cần bước suy luận ghi được bên được so sánh, và PR #2 sửa theo review.

### Rủi ro

- **Gemini sai có quy luật thì mô hình học theo.** Ở nhánh khám phá nhãn, trưởng nhóm phải sửa nhãn do AI gán ở 17% số bình luận được kiểm ([báo cáo thí nghiệm, ngày 20/11](bao-cao-thi-nghiem.md#2011-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)). Trên tập test người gán, chưa đủ bằng chứng PhoBERT tốt hơn hay kém hơn chính nhãn Gemini, vì khoảng tin cậy của hai bên chồng nhau (quyết định 13). Lỗi khen thừa thì thấy rõ: trong những lần PhoBERT nói "khen", chỉ khoảng một nửa là đúng (precision 0,480).
- **Phần "máy nào" trong nhãn Gemini chưa dùng ngay được.** Trong hai phiếu thử do Gemini gán, bên hơn trong câu so sánh thường bị ghi bằng chữ tự do, tên máy mỗi chỗ viết một kiểu. Mô hình ABSA không cần phần này, nhưng Q3, Q4 thì cần. Phải kiểm trên cả 400 nghìn nhãn (1.3).
- **Ba phần tư số nhận xét chỉ biết máy nhờ máy của video.** Với PhoBERT là 76,1% (quyết định 2). Tỷ lệ đoán đúng chưa đo.

## 2. Lộ trình

Có năm giai đoạn. Ba giai đoạn đầu dẫn tới mô hình ABSA; giai đoạn cuối phân tích theo phạm vi máy chốt ngày 28/11 (quyết định 5). Trong một giai đoạn, việc nào không chờ việc nào thì làm song song. Ai nhận việc thì điền tên vào cột "Ai".

### GĐ0. Nền móng

Đưa bộ nhãn mới vào code và tài liệu, để cả nhóm làm trên cùng một nền.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 0.1 | Đưa `main` lên GitHub | Trưởng nhóm | Xong |
| 0.2 | Bộ nhãn chốt, hướng dẫn gán, contract v3, luật mốc `rule-v1.1`, DB và dashboard theo bộ nhãn mới | Trưởng nhóm, Nguyễn Lê Quân | Xong 20/11 |
| 0.3 | Sửa và sắp xếp lại tài liệu theo hướng mới | Trưởng nhóm | Xong 25/11: tài liệu gộp lại, hồ sơ cũ thay bằng [báo cáo thí nghiệm](bao-cao-thi-nghiem.md) |

### GĐ1. Dữ liệu nền và nhãn Gemini

Chuẩn bị mọi thứ mà tập test và mô hình cần. Không cần nhãn người, làm được ngay.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 1.1 | Chạy tiền xử lý trên v4 (`python -m src.run --den suy_luan`), phát hành một file chung kèm SHA-256, điền số vào [báo cáo tầng 2](../2-tien-xu-ly/bao-cao.md) (CV6) | Trưởng nhóm (Claude chạy) | Xong 23/11. Còn: đưa file lên kho chung của nhóm; chạy notebook để điền nốt báo cáo |
| 1.2 | Chia video thành train và test theo `video_id`, khoảng 20–25% số video vào test, ghi `data/labels/split.json` (CV7) | Trưởng nhóm (Claude viết code) | Xong 23/11 (`split-1.0`, 940 video test). Thay 25/11 bằng `split-2.0`: 270 video test chọn trong phần đã có nhãn LLM, phần học chia 5 phần |
| 1.3 | Lập hồ sơ lần gán Gemini (model, prompt, bản hướng dẫn đã dùng, ngày); đưa nhãn về định dạng chung; đếm dòng lỗi ([đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini)) (CV1) | Sau hạn nộp | Biết bao nhiêu nhãn dùng được, lỗi loại gì. Đã làm phần làm sạch và đếm dòng lỗi (24–25/11); còn thiếu hồ sơ của các lô chỉ ghi mã người |

### GĐ2. Tập test người gán

Cả nhóm gán tay khoảng 1.000 bình luận của video test. Đây là đáp án dùng để chấm mọi thứ về sau.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 2.1 | Sửa chỗ hướng dẫn gán lệch đặc tả về cách ghi câu so sánh | Trưởng nhóm | Xong 22/11 |
| 2.2 | Viết code: lấy mẫu người gán, xuất phiếu hiệu chỉnh, nhập nhãn Gemini, ghi bảng `gold_labels` (CV1, CV11) | Trưởng nhóm (Claude viết code); `gold_labels`: ___ | Lấy mẫu người gán và phiếu: xong 25/11 (`src/labeling/human_sample.py`, có test). Nhập nhãn LLM: `clean_llm.py` (24/11). Còn: ghi bảng `gold_labels` |
| 2.3 | Hiệu chỉnh: cả nhóm gán chung 50 bình luận, họp về chỗ lệch, sửa hướng dẫn thành bản `v1.0`. Hướng dẫn đổi thì cho Gemini gán lại phần bị ảnh hưởng. **Trước đó:** viết code đo đồng thuận cho nhiều người cùng gán và kappa khen chê (code hiện chưa có, [đặc tả gán nhãn mục 10](../3-gan-nhan/dac-ta.md#10-file-và-script)); chốt quyết định 12 | Cả nhóm; code đồng thuận: ___ | Hai người bất kỳ gán khá giống nhau (kappa ≥ 0,6) |
| 2.4 | Gán khoảng 1.000 bình luận, mỗi bình luận hai người gán độc lập, người thứ ba phân xử chỗ lệch, rồi khóa lại | Cả nhóm | Có tập test kèm SHA-256. Đã có trước 26/11: 1.002 bình luận của 185 video, `data/labels/nhan_binh_luan.jsonl` SHA-256 `6e4e6eea…`, dùng chấm TF-IDF (26/11) và PhoBERT (27/11). File chưa có trong repo |

### GĐ3. Mô hình ABSA

Huấn luyện trên nhãn Gemini của video train, chấm trên tập test.

| # | Việc | Ai | Xong khi |
|---|---|---|---|
| 3.1 | Viết `evaluate.py` dùng chung: điểm từng nhãn, khoảng tin cậy. Viết khung ngay bằng dữ liệu giả (CV7) | Trưởng nhóm (Claude viết code) | Xong 26/11: `src/models/evaluate.py` (`eval-1.0`) |
| 3.2 | Mô hình mốc TF-IDF + hồi quy logistic (CV8, CV9) | B1 | Xong 26/11: `absa-tfidf-2.0`, [bảng điểm trên tập test](../4-mo-hinh/bao-cao-cham-test-tfidf.md) |
| 3.3 | Mô hình BERT tiếng Việt nhiều đầu ra ([đặc tả mô hình mục 6](../4-mo-hinh/dac-ta.md#6-huấn-luyện-và-lưu-mô-hình)) (CV8, CV9) | B1, B2 | Xong 27/11: PhoBERT `absa-phobert-v1.0`, 3 trong 5 vòng (quyết định 14), [bảng điểm trên tập test](../4-mo-hinh/bao-cao-cham-test-phobert.md). Chưa có phân tích lỗi phủ định, mỉa mai |
| 3.4 | Đo luật lọc spam và tiếng Việt; thử mô hình spam ([đặc tả spam](../4-mo-hinh/dac-ta-spam.md)) (CV11) | Nguyễn Lê Quân | Xong 24/11: giữ luật, có số đo |
| 3.5 | Chọn mô hình, đưa vào bước suy luận `src/models/run.py`, đổi `MODEL_VERSION` (CV8, CV9) | B1, B2 | Xong 28/11: chọn PhoBERT (quyết định 13), chạy bằng `--absa-dir`. `MODEL_VERSION` mặc định của code vẫn là `rule-v1.1`, để máy không có file mô hình vẫn chạy được |

Huấn luyện thử 3.2 và 3.3 bắt đầu được ngay khi có 1.1 và 1.2; chỉ phần chấm điểm phải chờ tập test.

### GĐ4. Sau ABSA

Phạm vi máy đã chốt ngày 28/11 (quyết định 5). Trước hạn nộp chỉ làm 4.1; các việc còn lại để sau.

| # | Việc |
|---|---|
| 4.1 | Quyết phân tích bao nhiêu dòng máy, đặt lại Q1–Q6 ([mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-2811)). Xong 28/11: mọi máy được đếm, bộ S23 Ultra được kiểm định đủ. Bộ này trùng với cấu hình đang có, nên không phải sửa code (CV12) |
| 4.2 | Máy được nhắc, câu so sánh, chuẩn hóa tên máy; xem lại luật cho máy không gọi tên (CV10) |
| 4.3 | Danh mục máy: nguồn ngày ra mắt, đời trước, đối thủ cùng thời điểm (CV2) |
| 4.4 | Bộ loại lỗi cho Q5, làm trên một mẫu riêng các bình luận báo lỗi (CV1) |
| 4.5 | Trả lời Q1–Q6, kèm phép kiểm sai số mô hình và độ nhạy (CV12) |
| 4.6 | DB và dashboard với nhãn thật; streaming nếu môn bắt buộc (CV3, CV13) |
| 4.7 | Báo cáo, slide, kiểm tái lập (CV14). Viết dần từ bây giờ |

## 3. Quyết định

Theo [AGENTS.md](../../AGENTS.md), chỉ trưởng nhóm được chốt các quyết định dưới đây; không ai, kể cả trợ lý AI, tự chọn thay. Ngày 28/11 là hạn nộp. Hôm đó trưởng nhóm tự chốt các quyết định 9–12. Các quyết định còn lại trưởng nhóm giao cho Claude chốt, với tiêu chí "dự án chạy ổn nhất". Mỗi dòng ghi lý do và căn cứ, để ai đọc cũng kiểm lại được. Số thứ tự giữ nguyên vì tài liệu khác dẫn theo số. Quyết định 4 đã xong ngày 22/11; các quyết định 13–16 mới phát sinh.

**Không còn quyết định nào chờ trước hạn nộp.**

### Chốt ngày 28/11

| # | Quyết định | Vì sao | Căn cứ, nguồn |
|---|---|---|---|
| 9 | **Hạn nộp là 28/11.** Không làm tính năng mới. Cắt Q3b (so sánh trực tiếp) và Q6 (seeding) khỏi bản nộp; PR #2 (API Q6) chưa gộp | Hạn trong ngày. Q3b chưa có dữ liệu: bước suy luận chưa ghi bên được so sánh. Q6 cần thêm trường mà đặc tả chưa có, và cần cờ `is_minigame` chưa quyết (quyết định 15). Gộp một PR chưa review ngay ngày nộp dễ làm hỏng bản demo | Trưởng nhóm chốt. [Đặc tả suy luận mục 5](../4-mo-hinh/dac-ta-suy-luan.md#5-máy-được-nhắc), phần "Chưa làm": `compare_with`, `compare_winner` luôn trống. Gộp thử PR #2 vào `main` ngày 28/11: 584 test qua, nhưng PR thêm 4 trường vào `comments` mà đặc tả lưu trữ không có |
| 10 | **Không bắt buộc phần hệ thống phân tán.** Bản nộp chạy theo lô (`python -m src.run`). Kafka một máy trong `src/ingest/docker-compose.dev.yml` chỉ là phần thử thêm | Môn không bắt buộc | Trưởng nhóm chốt. Khớp quyết định 15/11 ("chạy theo lô, streaming để sau") |
| 11 | **Không phân công thêm.** Việc để sau hạn nộp thì cột "Ai" ghi "Sau hạn nộp" | | Trưởng nhóm chốt |
| 12 | **Quảng cáo, lừa đảo có nhắc mua bán hay giá máy: chiều 1 là `N`** (ngữ cảnh), mục đích `qc`, không gán phần nào. Không gán lại nhãn LLM, không huấn luyện lại | Quảng cáo không phải ý kiến của người dùng. Nếu gán `D` thì quảng cáo bị đếm vào khía cạnh giá, mua bán của Q2–Q4. Cách này giống cách gán câu dự minigame. Phần nhãn LLM lệch luật mới rất nhỏ: 31% của 824 câu quảng cáo ghi `D`, tức khoảng 255 câu, dưới 0,2% của 154.690 câu huấn luyện (kể cả khi mọi câu đó đều nằm trong phần học). Câu ghi `L` cũng không có nhãn khía cạnh nào, nên với mô hình thì giống `N` | Trưởng nhóm chọn `N`. Tỷ lệ N 48%, D 31%, L 19% trên 824 câu: [bảng tình huống 9.1](../3-gan-nhan/huong-dan-tinh-huong.md#9-tình-huống-mới-chưa-có-trong-đặc-tả) (số liệu minh họa, `nhan_sach.jsonl` 25/11). Luật ghi ở [đặc tả bộ nhãn mục 7](../3-gan-nhan/dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-1911), điểm 20 |
| 5 | **Phạm vi máy.** (a) Mọi máy trong danh mục đều được đếm và xem được trên dashboard; ô dưới ngưỡng ghi "ít dữ liệu", không kết luận. (b) Kiểm định Q1–Q5 đầy đủ (bootstrap theo video, hiệu chỉnh Holm) cho một bộ trình bày sâu: Galaxy S23 Ultra, đời trước Galaxy S22 Ultra, hai đối thủ iPhone 14 Pro Max và Xiaomi 13 Ultra. (c) So theo khía cạnh giữa nhiều máy thì chỉ dùng 25 máy đủ dữ liệu từ 6 khía cạnh trở lên | S23 Ultra có nhiều lượt khen chê nhất kho: 14.475 lượt, 522 video, 82,9 video hiệu dụng, đủ cả hai nửa tháng, đủ 9/11 khía cạnh. iPhone 14 Pro Max đứng thứ hai (13.564 lượt). S22 Ultra đủ cho Q1 (4.372 lượt). Danh mục máy khai 5 đối thủ cho S23 Ultra; ngoài iPhone 14 Pro Max, không máy nào đủ ngưỡng. Xiaomi 13 Ultra gần nhất (1.622 lượt, 18,7 video hiệu dụng, ngưỡng là 20), nên phần so với Xiaomi chỉ mô tả; Pixel 7 Pro, Oppo Find X6 Pro, Vivo X90 Pro Plus còn xa hơn (11,0; 7,0; 3,2 video hiệu dụng). Bộ này trùng `config/analysis.yaml`, nên không phải sửa code phân tích | Giao Claude chốt. [Báo cáo khai thác thêm mục 5](../5-phan-tich/bao-cao-kham-pha.md#5-dữ-liệu-có-đủ-cho-q1q5-không-số-liệu-minh-họa) và `data/kham_pha/kham_pha.json`, phần `data_sufficiency` (`explore-1.0`, nhãn PhoBERT). Ngưỡng 30 lượt, 20 video, 20 video hiệu dụng là của code Q1–Q5 (`InferenceSettings`). [Mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-2811) |
| 2 | **Bình luận không nêu tên máy: lấy máy của video khi video chỉ về một máy.** Video về nhiều máy thì để trống | Bỏ thì mất ba phần tư dữ liệu: với PhoBERT, 369.226 trên 485.487 nhận xét (76,1%) chỉ biết máy nhờ máy của video. Mỗi nhận xét ghi nguồn của máy (`target_model_source`), nên tách được phần đoán theo video ra để thử độ nhạy. Tỷ lệ đoán đúng chưa đo, phải ghi là hạn chế | Giao Claude chốt. `data/aspect_mentions.manifest.json`, mục `may_duoc_nhac_lay_tu` (lần chạy 27/11). [Đặc tả suy luận mục 5](../4-mo-hinh/dac-ta-suy-luan.md#5-máy-được-nhắc) |
| 1 | **Không lấy bình luận trước ngày ra mắt** | Đề tài hỏi về giai đoạn sau ra mắt. Muốn lấy thì phải sửa crawler và cào lại | Giao Claude chốt |
| 3 | **`author_name` không ra khỏi máy người chạy.** DB, dashboard, báo cáo và git đều không có tên người viết. File tầng 2 vẫn chép cột này từ raw, nhưng nằm trong `data/`, không lên git. Bỏ hẳn cột ở tầng 2 thì để sau hạn nộp | Bỏ cột là đổi trường đầu ra, phải lên `processing-3.0` và chạy lại cả chuỗi (ngày 27/11 mất 54 phút chạy chuỗi và 14 phút nạp DB) | Giao Claude chốt. Lệnh nạp bỏ `author_name` ([hướng dẫn tầng 7 mục 1](../7-hien-thi/huong-dan.md#1-chạy-thử)); AGENTS.md mục 3 |
| 8 | **Về một khóa API** khi cào tiếp; không cào thêm trước hạn nộp | Chính sách YouTube không cho mở nhiều project để tăng hạn mức. Dữ liệu v4 đã đủ cho bản nộp | Giao Claude chốt. [Hướng dẫn thu thập mục 9](../1-thu-thap/huong-dan.md#9-chia-việc-cho-hai-máy) |
| 6 | **Không dùng dữ liệu ngoài (UIT-ViSD4SA) trong bản nộp**; giữ nguyên cách xếp nhãn `FEATURES` đang có trong code | Dữ liệu ngoài khác hẳn bình luận YouTube (lý do đổi hướng ngày 22/11), nên không dùng để huấn luyện hay chấm | Giao Claude chốt |
| 7 | **Q1 tính cả lời khen chê về cả máy (`may_chung`)**, đúng như code đang làm | Q1 hỏi máy được đón nhận tốt hay dở, mà "máy ngon", "đáng mua" là tín hiệu trực tiếp nhất. Code Q1–Q5 đã cho mọi nhận xét vào Q1, nên không phải sửa | Giao Claude chốt. `src/analysis/validation.py` (`eligible_q1` luôn đúng) |
| 13 | **Mô hình chính là PhoBERT `absa-phobert-v1.0`.** Chạy bằng `--absa-dir artifacts/absa/full_train/phobert`. Mặc định của code vẫn là luật mốc `rule-v1.1`, để máy không có GPU, không có file mô hình vẫn chạy được chuỗi và test | Trên tập test người gán (1.002 bình luận, 185 video), PhoBERT cao nhất trong ba mô hình ở cả bốn chỉ số chính. Micro-F1 nhãn chiều 2: PhoBERT 0,718 [0,695; 0,742], TF-IDF 0,624 [0,595; 0,652], luật 0,533 [0,502; 0,567]; khoảng tin cậy không chồng nhau. Lời khen, lời chê PhoBERT đưa ra cũng đúng hơn: precision 0,480 và 0,599, so với 0,438 và 0,451 của TF-IDF. Ở cả 3 vòng validation, thứ tự luôn là PhoBERT, ViSoBERT, TF-IDF, luật. So với chính nhãn Gemini thì chưa đủ bằng chứng hơn hay kém | Giao Claude chốt. [Chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md), [chấm test TF-IDF](../4-mo-hinh/bao-cao-cham-test-tfidf.md), [đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md). **Lệch luật chọn:** [đặc tả mô hình mục 6](../4-mo-hinh/dac-ta.md#6-huấn-luyện-và-lưu-mô-hình) đòi chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không đổi. Chưa so được, vì máy chạy chuỗi không có file mô hình TF-IDF. Ghi là hạn chế |
| 14 | **Giữ 3 vòng validation cho PhoBERT**, không chạy thêm vòng 4, 5 | Vòng chỉ dùng để chọn ngưỡng xác suất. Bản chốt đã học trên cả 5 phần và đã chấm trên tập test. Ở cả 3 vòng, PhoBERT đứng đầu mọi chỉ số chính. Chạy thêm 2 vòng rồi học lại bản chốt mất nhiều giờ GPU (riêng bản chốt học 69 phút), không kịp hạn | Giao Claude chốt. [Đánh giá PhoBERT mục 2.1–2.2](../4-mo-hinh/bao-cao-danh-gia-phobert.md#22-được-chọn-đúng-cách-đứng-đầu-ở-cả-ba-vòng-đã-chạy) |
| 15 | **Chưa thêm cờ `is_minigame`** | Phải đổi đầu ra tầng 2 rồi chạy lại cả chuỗi. Chỉ Q6 (đã cắt) cần cờ này ngay | Giao Claude chốt. Đề xuất ở [đặc tả spam](../4-mo-hinh/dac-ta-spam.md) |
| 16 | **Số khai thác thêm là căn cứ phụ, không dùng để kết luận.** Bảng đủ dữ liệu làm căn cứ cho quyết định 5. Phép đếm "mỗi người một phiếu" làm một phép thử độ nhạy ở mức Net | Đây là phép đo mô tả, phần lớn là số liệu minh họa. [Mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu) có liệt kê "mỗi tác giả chỉ tính một phiếu" là một phép thử độ nhạy | Giao Claude chốt. [Báo cáo khai thác thêm mục 5, 6](../5-phan-tich/bao-cao-kham-pha.md#6-net-theo-nhiều-cách-đếm-số-liệu-minh-họa) |

**Quyết định riêng của bước tiền xử lý** (8 điểm, [đặc tả tầng 2 mục 7](../2-tien-xu-ly/dac-ta.md#7-quyết-định-của-nhóm)): chốt ngày 28/11 là giữ đúng như code đang chạy. Lý do từng điểm ghi ở đó.

**Đã quyết trước đó:**
- **15/11:** đơn vị phân tích là cả bình luận, đếm theo (bình luận, máy, khía cạnh); chạy theo lô mỗi ngày, streaming để sau.
- **20/11:** chốt bộ nhãn; contract dữ liệu lên v3, giữ chiều mục đích; bỏ bộ 4 máy.
- **22/11:** làm ABSA trước; nhãn Gemini dùng để huấn luyện, không bao giờ dùng làm tập test; tập test là một mẫu khoảng 1.000 bình luận do người gán, thay cho hai mẫu A và B của kế hoạch cũ ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)); mô hình chính là BERT, chấm cùng luật mốc `rule-v1.1`, TF-IDF + hồi quy logistic và nhãn Gemini (giải quyết quyết định 4); luật gán máy cho nhận xét về máy không gọi tên giữ nguyên, xem lại ở CV10; lộ trình gộp về file này.
- **25/11:** tập test lấy trong phần đã có nhãn LLM: video test là khoảng 20% số câu của các video gán đủ, cân đời máy theo kho, mỗi nguồn gán lớn ít nhất 8% (`split-2.0`); mẫu người gán thêm 4 tầng (báo lỗi, minigame, không liên quan, người bình luận); phần học chia 5 phần theo video để chọn tham số, tập test chấm mỗi mô hình một lần ([đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm), [đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)).

## 4. Tiến độ

✅ đã có trên `main` · ⚠️ có nhưng còn phải sửa · ❌ chưa có, hoặc bản cũ đã gỡ.

| CV | Việc | | Đang có | Còn thiếu |
|---|---|---|---|---|
| 1 | Gán nhãn | ⚠️ | Bộ nhãn chốt, hướng dẫn gán (trưởng nhóm, 20/11). Code xuất phiếu, kiểm và gộp phiếu, đo đồng thuận (Nguyễn Lê Quân, 20/11). Nhãn LLM đã gộp, trong git dạng zip (`toan_bo_merged_labelled_train.zip`, 25/11). Làm sạch nhãn LLM đã gộp: `src/labeling/clean_llm.py` + test (24/11); 25/11 gộp thêm lô `n08` (43.067 dòng) và `Test_co_nhan` (4.500 dòng nhãn LLM tách từ các video đã gán), hồ sơ lần gộp ở `data/labels/phieu_toan_bo_labelled/gop.json`: bản gộp 184.040 dòng (SHA-256 `acee93d2…1ad2`) giữ 181.290 dòng, trong đó 2.281 dòng chỉ giữ khen chê. Bảng phân bố, lệch nhãn, độ phủ: `src/labeling/label_coverage.py` + test (24/11); nhãn sạch phủ 38,3% kho, lô `n04`, `n11` chưa gán, máy ra mắt từ 2023 thiếu (hệ số 0,70), Vivo, Oppo thiếu. Phiếu mẫu gộp (1.002 câu, 11 người, mỗi câu hai người) xuất 25/11 (`src/labeling/human_sample.py` + test). Tập test người gán đã gán xong và dùng để chấm TF-IDF (26/11), PhoBERT (27/11); đổi thành `aspect_mentions` cho dashboard (`human-test-v1`, 27/11) | Hồ sơ lần gán cho các lô chỉ ghi mã người (`n01`, `n03`, `n05`, `n06`, `n08`). Lô `n02` ghi hai tên model (`gemini-4-hydrogen` trong bản gộp cũ, `gemini-flash` trong `Test_co_nhan`). File đáp án (`nhan_binh_luan.jsonl`), sổ phân xử và số đồng thuận (`dong_thuan.json`) nằm ở máy người chấm, chưa vào repo: chưa kiểm lại được độ đồng thuận (kappa) của tập test. Code đồng thuận mới tính cho câu hai người gán: chưa tính được đợt hiệu chỉnh, kappa khen chê, đồng ý về máy, kappa người–LLM. Hồ sơ lần gán chưa có nên nhãn sạch chưa có `guideline_version` |
| 2 | Danh mục máy | ⚠️ | `config/pipeline.yaml`: 139 máy, 50 kênh, mọi máy có ngày ra mắt | Chưa ghi nguồn ngày ra mắt. Đời trước mới ghi cho bộ trình bày sâu (`config/analysis.yaml`: S22 Ultra là đời trước của S23 Ultra) |
| 3 | Cơ sở dữ liệu | ✅ ⚠️ | MongoDB 9 collection, script tạo, nạp, kiểm (Việt, 07/11; Nguyễn Lê Quân sửa 20/11). Lệnh nạp bình luận từ file Excel `load_xlsx` + test (26/11). Collection thứ 9 `explore_results` cho kết quả khai thác thêm + test (28/11) | Chưa nạp bảng `videos` |
| 4 | Contract dữ liệu | ✅ | `aspect-mention` v3, `comment-event` v3 | Bỏ `author_name` khỏi file tầng 2: sau hạn nộp (quyết định 3) |
| 5 | Dữ liệu ngoài | ⚠️ | Chuẩn hóa UIT-ViSD4SA về bộ nhãn chốt (phudatdam, 09/11; sửa 20/11) | Ưu tiên thấp, chỉ để thử nghiệm |
| 6 | Tiền xử lý | ✅ ⚠️ | Đủ bước, có test, đặc tả, báo cáo (trưởng nhóm, 12–15/11). Đã chạy trên v4 ngày 23/11, file chung SHA-256 `ecdb9cdb…3efe`; chạy lại trong chuỗi PhoBERT ngày 27/11 (cùng `processing-2.0`, SHA-256 `6fe90cbd…7f8a`; SHA khác lần 23/11 vì mỗi dòng ghi giờ chạy `processed_at`). 8 quyết định ở đặc tả tầng 2 mục 7 chốt 28/11: giữ như code đang chạy | File chưa đưa lên kho chung; báo cáo còn ô chờ notebook |
| 7 | Khung đánh giá | ⚠️ | Chia video `split-2.0` (25/11): `src/models/split.py` + test; `data/labels/split.json` (có trong git; nhãn sạch SHA-256 `725571ba…660f`): 270 video test (26.756 câu có chữ), phần học 1.474 video (154.690 câu có nhãn) chia 5 phần; máy ra mắt từ 2023 chiếm 45,8% câu của video test (kho 42,6%). Bản `split-1.0` (23/11, 940 video test) đã bỏ. Ghép train và validation: `src/models/train_data.py` + test (25/11); gói `data/labels/train_valid/train_valid.zip` (154.690 câu, cột `phan` 1–5) có trong git. Khung chấm `src/models/evaluate.py` (`eval-1.0`, 26/11) + test. Đã chấm trên tập test người gán: luật mốc, TF-IDF, nhãn LLM (26/11) và PhoBERT (27/11), bản chép ở [chấm test TF-IDF](../4-mo-hinh/bao-cao-cham-test-tfidf.md) và [chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md) | Điểm PhoBERT chấm ở máy khác; file đáp án, file dự đoán chưa có trong repo. Chưa dùng bảng nhầm lẫn theo (máy, nhãn) để kiểm sai số ([mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)) |
| 8 | Mô hình khía cạnh | ⚠️ | Bản cũ đã gỡ khỏi `main`; nhánh `xhquan/cong-viec-8` theo bộ nhãn cũ, không merge. Hai nhánh theo bộ nhãn chốt đã gộp ở nhánh `gop-bert-pipeline` (vào `main` tối 27/11, không qua PR): `kien/absa-tfidf` (TF-IDF + hồi quy logistic, `absa-tfidf-2.0`, đã chấm tập test người gán, [báo cáo](../4-mo-hinh/bao-cao-absa-tfidf.md)) và `xhquan/absa-bert` (mô hình đa đầu ra `absa-1.0`: TF-IDF, ViSoBERT, PhoBERT; ViSoBERT và PhoBERT mới chạy 3/5 vòng; PhoBERT bản chốt học trên cả 5 phần, file ở `artifacts/absa/`, ngoài git). 28/11 chọn PhoBERT `absa-phobert-v1.0` làm mô hình chính (quyết định 13) | Review phần đã gộp (vào `main` chưa qua review). Chấm lại PhoBERT bằng file đáp án có trong repo. Luật "chọn mô hình đơn giản nhất" chưa áp được vì thiếu file mô hình TF-IDF ở máy chạy chuỗi (quyết định 13). Bằng chứng: [đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md) |
| 9 | Mô hình cảm xúc | ⚠️ | Bản cũ đã gỡ; nhánh `kien/cong-viec-9` không merge. Làm chung mô hình ABSA với CV8 (56 đầu ra nhãn chiều 2 × thái độ) | Như CV8 |
| 10 | Máy được nhắc | ⚠️ | Luật mốc nhận tên máy (trưởng nhóm, 15/11). 28/11 chốt: bình luận không nêu tên máy thì lấy máy của video khi video chỉ về một máy (quyết định 2) | Chưa đo tỷ lệ đúng; với PhoBERT, 76,1% nhận xét lấy máy của video. Chưa ghi máy được so sánh, nên Q3b cắt khỏi bản nộp (quyết định 9) |
| 11 | Spam | ✅ ⚠️ | Đo luật bằng 533 nhãn người mẫu A; mô hình học trên nhãn Gemini của video train (Nguyễn Lê Quân, 24/11; gộp vào `main` 26/11). **Quyết giữ luật** (precision 14%, gắn nhầm gần như toàn minigame không nói về điện thoại; [đặc tả spam mục 6](../4-mo-hinh/dac-ta-spam.md#6-kết-quả-2411)) | Chưa so được mô hình với luật trên nhãn người (5 spam trong video test, tính theo `split-1.0` cũ). Cờ `is_minigame` để sau hạn nộp (quyết định 15). Đo lại theo `split-2.0` bằng mẫu gộp |
| 12 | Phân tích Q1–Q5 | ✅ ⚠️ | Đếm, khoảng tin cậy, kiểm định, có test (Hải Minh, 09/11; sửa 20/11). Chế độ chỉ đếm mọi máy `--all-models` + test (26/11): ra `aggregates` cho dashboard, không tính Q1–Q5 | Q1–Q5 chỉ nhận một bộ 4 máy; 28/11 chốt đó là bộ S23 Ultra đang có trong cấu hình, mọi máy khác chỉ đếm (quyết định 5). Còn thiếu: kiểm sai số mô hình và các phép thử độ nhạy ([mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)), nên kiểm định là kết quả sơ bộ; bộ loại lỗi cho Q5 (việc 4.4) |
| 13 | Dashboard | ✅ ⚠️ | API và dashboard đọc MongoDB (Nguyễn Lê Quân, 17/11, sửa 20/11). Thêm tab trả lời câu hỏi Q1–Q6 với bảng khả thi (đề xuất, chờ Việt góp ý và trưởng nhóm duyệt); đã chạy trên v4 (24/11, [báo cáo mục 7](../7-hien-thi/bao-cao.md#7-tab-trả-lời-câu-hỏi-và-khả-thi-q1q6-2411)); gộp vào `main` 26/11. Tab "Khai thác thêm" (28/11). Chữ điều kiện của từng câu sửa theo quyết định 5, 9, 13; cả 6 tab đã chạy trên MongoDB thật với DB PhoBERT (28/11, [hướng dẫn demo](huong-dan-demo.md)) | Số trên dashboard là số liệu minh họa, kiểm định là kết quả sơ bộ. Khối Q6 cắt khỏi bản nộp (quyết định 9); API Q6 ở PR #2 chưa gộp |
| 14 | Báo cáo | ⚠️ | Báo cáo tầng 2, báo cáo kiểm tra dữ liệu, báo cáo dashboard; [báo cáo thí nghiệm](bao-cao-thi-nghiem.md) kể lại cả dự án theo ngày. 28/11: [hướng dẫn demo](huong-dan-demo.md), [đọc hiểu dự án](huong-dan-doc-du-an.md) | Báo cáo tầng 2 còn thiếu số. Chưa có báo cáo kết quả Q1–Q5 riêng: số Q1–Q5 xem trên dashboard và là kết quả sơ bộ. Slide chưa có trong repo |
| 15 | Nguồn ngoài YouTube | ❌ | | |
| — | Chuỗi chạy theo lô | ✅ ⚠️ | `python -m src.run` (trưởng nhóm, 15/11). Đã chạy tới bước suy luận trên v4 (23/11). Nhánh `gop-bert-pipeline` (vào `main` tối 27/11) thêm hai tùy chọn: `--absa-dir` (suy luận bằng mô hình ABSA đã lưu) và bước `thu_thap` (crawler một lượt, chỉ chạy khi ghi rõ `--tu thu_thap`). Ngày 27/11 đã chạy cả chuỗi bằng PhoBERT trên v4, nạp vào DB riêng tới dashboard (số liệu minh họa, [ảnh](../4-mo-hinh/huong-dan-chay-phobert.md#dashboard-sau-lần-chạy-thử-ngày-2711)). Ngày 28/11 thêm bước `kham_pha` (khai thác thêm) giữa phân tích và nạp DB; lệnh mặc định giờ dừng sau bước này | Chưa chạy thử bước `thu_thap` với khóa API thật (không cào thêm trước hạn nộp, quyết định 8). Bước `kham_pha` chưa chạy qua lệnh chuỗi trên dữ liệu thật: file `kham_pha.json` đang dùng do lệnh khai thác chạy riêng (28/11). Lệnh mặc định chạy luật mốc và ghi đè đầu ra PhoBERT ([hướng dẫn demo](huong-dan-demo.md)) |
| — | Khai thác thêm từ dữ liệu | ✅ ⚠️ | Các phép đo không cần huấn luyện mô hình mới: mức tập trung người viết, khán giả chung giữa các máy, tuổi tài khoản và kênh người viết, nhịp thời gian, độ đủ dữ liệu theo ngưỡng Q1–Q5, Net bốn cách đếm, phản bác trong chuỗi trả lời, mục đích, người đã dùng, giá được nhắc, lên đời, cụm lời chê (`src/analysis/explore_*.py` + test, [đặc tả](../5-phan-tich/dac-ta-kham-pha.md)). Đã chạy trên v4 với nhãn PhoBERT (28/11, [báo cáo](../5-phan-tich/bao-cao-kham-pha.md), phần lớn là số liệu minh họa). Đẩy thẳng lên `main` theo yêu cầu của người giao việc. Cũng ngày 28/11 đưa lên dashboard: collection thứ 9 `explore_results`, `load_db --explore` (tự nạp trong `nap_db` khi có file), API `/api/explore`, tab "Khai thác thêm" có chip số liệu minh họa + test; đã xem trên mongomock với file thật. Sau đó cùng ngày: thành bước `kham_pha` của chuỗi, tab ghi giờ tính (đọc ở manifest), gắn chip "ít dữ liệu" khi tỷ lệ tính trên dưới 30 đơn vị và ghi "Chưa đủ dữ liệu" kèm ngưỡng ([báo cáo thí nghiệm](bao-cao-thi-nghiem.md#2811-phần-3-khai-thác-thêm-chạy-trong-chuỗi-tab-báo-khi-dữ-liệu-ít)) | Chưa duyệt tay luật giá, luật lên đời và mẫu cụm lời chê (`data/kham_pha/mau_duyet.json`). 28/11 đã nạp vào DB PhoBERT và xem tab trên MongoDB thật. Chỉ là căn cứ phụ: bảng đủ dữ liệu dùng cho quyết định 5, không dùng để kết luận (quyết định 16) |
| — | Crawler | ✅ ⚠️ | Code, config, dữ liệu v4 | Không lấy bình luận trước ngày ra mắt, không cào thêm trước hạn nộp, về một khóa API (quyết định 1, 8) |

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

Có hai nguồn nhãn. Nhãn LLM (phần lớn Gemini) cho toàn bộ bình luận, dùng để huấn luyện (tới 25/11 đã gộp 184.040 dòng): cần lập hồ sơ lần gán và kiểm định dạng. Nhãn người cho khoảng 1.000 bình luận của video test, dùng làm đáp án: gán theo [hướng dẫn gán chính thức](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md), hiệu chỉnh 50 bình luận trước, mỗi bình luận hai người gán độc lập trên phiếu trống (không xem nhãn Gemini), người thứ ba phân xử. Cách làm chi tiết: [đặc tả gán nhãn](../3-gan-nhan/dac-ta.md). Sau ABSA còn phần bộ loại lỗi cho Q5.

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

Hai thứ dùng chung cho mọi mô hình. Một là file chia video `split.json`: video test và 5 phần học, chia theo `video_id`, seed cố định, phải có trước khi lấy mẫu người gán và trước khi huấn luyện (bản `split-2.0` xong 25/11). Hai là `evaluate.py`: tính precision, recall, F1 từng nhãn và cho thái độ, có trọng số của mẫu người gán, khoảng tin cậy theo video. Tập test không được dùng để chọn tham số.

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
Chạy theo lô trước (chốt 15/11). Streaming làm khi đã có Q1–Q5 trên dữ liệu thật: phát lại dữ liệu qua Kafka, xử lý bằng Spark, ghi vào MongoDB ([luồng xử lý mục 3](luong-xu-ly.md#3-giai-đoạn-2-streaming-để-sau)). Có bắt buộc hay không: quyết định 10.

## 7. Quy tắc chung

- Dùng trợ lý AI thì AI phải theo [AGENTS.md](../../AGENTS.md); người dùng AI chịu trách nhiệm kiểm lại kết quả.
- Mỗi người làm trên nhánh riêng, mở PR vào `main`, có ít nhất một người review.
- Số nào đưa vào báo cáo cũng phải chạy lại được từ code trong repo, ghi rõ phiên bản dữ liệu.
- Không sửa dữ liệu thô. Dữ liệu đã xử lý luôn có phiên bản mới.
- Biểu đồ dùng nhãn chưa được đo trên tập test phải ghi "số liệu minh họa".
- Một công việc chỉ tính là xong khi: chạy lại được bằng một lệnh; nếu có luật hay mô hình thì có số đo trên tập test chung, so với luật mốc; đặc tả, test và dòng ở mục 4 được sửa trong cùng PR.
