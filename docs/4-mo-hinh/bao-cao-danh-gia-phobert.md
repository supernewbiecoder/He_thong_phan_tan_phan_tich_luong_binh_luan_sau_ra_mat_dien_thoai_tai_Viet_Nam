# PhoBERT bản chốt đã dùng được tới đâu

> Mục đích: Trả lời câu hỏi "PhoBERT đã ổn để làm tiếp chưa": đã có bằng chứng gì, còn thiếu gì, cần làm gì trước khi chốt PhoBERT làm mô hình chính thức; cập nhật lần cuối: 2026-11-28.

**Ghi chú 28/11.** Báo cáo này viết ngày 27/11, trước khi chốt. Ngày 28/11 PhoBERT được chọn làm mô hình chính của bản nộp ([kế hoạch, quyết định 13](../0-chung/ke-hoach.md#3-quyết-định)), giữ 3 vòng validation (quyết định 14), phạm vi máy chốt là bộ S23 Ultra đang có (quyết định 5). Điểm test của PhoBERT nay có bản chép ở [chấm test PhoBERT](bao-cao-cham-test-phobert.md). Phần còn thiếu ở mục 4 vẫn đúng: chưa chấm lại bằng file đáp án trong repo, chưa so kết luận Q1–Q5 giữa các mô hình. Số trong báo cáo không sửa.

## Trả lời ngắn

Câu hỏi "PhoBERT đã ổn chưa" thật ra gồm hai câu, và mỗi câu có một câu trả lời riêng.

**Dùng PhoBERT để làm tiếp hệ thống: được.** Làm tiếp ở đây là nối PhoBERT vào chuỗi theo lô, chạy trên cả kho, nạp MongoDB và dựng dashboard. Mục đích là kiểm hệ thống chạy thông, và cho nhóm có số liệu minh họa để xem. PhoBERT học đúng dữ liệu, được chọn đúng cách, và đứng đầu các mô hình ở mọi bảng điểm đang có (mục 2).

**Chốt PhoBERT làm mô hình chính thức: chưa.** Tức là chưa đổi `MODEL_VERSION` mặc định sang PhoBERT, và chưa dùng số của nó để kết luận Q1–Q5. Còn thiếu bốn điều (mục 3):
- điểm trên tập test chưa chạy lại được bằng code trong repo;
- chưa so kết luận Q1–Q5 với mô hình đơn giản hơn, như đặc tả yêu cầu;
- mới chạy 3 trong 5 vòng;
- chưa kiểm sai số mô hình.

Làm tiếp bằng PhoBERT không ép nhóm phải giữ PhoBERT. Muốn đổi mô hình thì chạy lại chuỗi với thư mục mô hình khác. Bỏ `--absa-dir` thì chuỗi quay về luật mốc.

## 1. Vì sao phải tách hai câu hỏi

[Đặc tả mô hình](dac-ta.md) mục 6 chọn mô hình theo một luật: chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không khác kết luận của mô hình tốt nhất. Vậy F1 cao hơn là chưa đủ. Nếu TF-IDF cho cùng kết luận về các máy thì phải chọn TF-IDF, vì nó rẻ hơn, nhanh hơn và dễ giải thích hơn. Đặc tả mục 5 thêm hai điều. Một là chọn giữa các loại mô hình bằng điểm trên tập test người gán. Hai là mỗi mô hình chỉ chấm trên tập test đúng một lần.

Dựng hệ thống thì không phải chờ những điều đó. Hệ thống chỉ cần một mô hình cho ra đúng định dạng (contract v3).

## 2. Bằng chứng đang có

### 2.1. File còn nguyên, học đúng dữ liệu

- SHA-256 của `weights.pt` khớp với số ghi trong `metadata.json` (`204c178a…384c`). Code nạp trọng số ở chế độ an toàn (`weights_only=True`), nên file tải về không chạy được mã lạ.
- Mô hình học trên gói `train_valid.csv` chính thức: 154.690 câu của 1.474 video, SHA-256 `0923adb8…aa42b`, trùng với bản trong git. Không câu nào thuộc video test.
- Bản chốt học 3 epoch trên cả 5 phần vào ngày 26/11, mất 69 phút trên GPU.

### 2.2. Được chọn đúng cách, đứng đầu ở cả ba vòng đã chạy

Validation là phần dữ liệu có nhãn Gemini được giữ lại, không cho mô hình học, để chấm và chọn mô hình. Mỗi vòng giữ lại một trong 5 phần (30.938 câu, 241–324 video) và học trên 4 phần còn lại. Ở cả ba vòng đã chạy, và ở cả bốn chỉ số chính, thứ tự luôn là: PhoBERT, ViSoBERT, TF-IDF, cuối cùng là luật từ khóa.

Bảng dưới là micro-F1 của 14 nhãn chiều 2. F1 là điểm từ 0 tới 1, cân giữa đoán đúng và bắt đủ. TF-IDF ở bảng này là bản trong khung đa đầu ra của nhánh `xhquan/absa-bert` (`absa-tfidf-lr-v1.0`), khác bản `absa-tfidf-2.0` chấm trên tập test ở mục 2.3.

| Vòng | Luật `rule-v1.1` | TF-IDF | ViSoBERT | PhoBERT |
|---|---|---|---|---|
| 1 | 0,473 | 0,511 | 0,593 | 0,609 |
| 2 | 0,540 | 0,572 | 0,646 | 0,669 |
| 3 | 0,527 | 0,558 | 0,630 | 0,663 |

Chỉ số khó nhất đòi đúng cả khía cạnh lẫn thái độ (44 cặp: 11 khía cạnh × 4 thái độ). Ở chỉ số này, PhoBERT cũng hơn ViSoBERT ở cả ba vòng. Khoảng tin cậy 95% của hai mô hình tách nhau ở vòng 2 và 3, còn ở vòng 1 thì chồng nhau.

Đây là **số liệu minh họa**, vì đáp án là nhãn Gemini, không phải nhãn người. 56 ngưỡng xác suất của bản chốt là trung bình của ngưỡng chọn ở ba vòng này. Tập test không được dùng để chọn gì.

### 2.3. Trên tập test người gán, PhoBERT hơn TF-IDF và luật mốc

Tập test gồm 1.002 bình luận của 185 video test, do người gán đôi rồi phân xử. Mô hình chưa thấy video nào trong số này. Điểm của luật mốc, TF-IDF và nhãn Gemini lấy từ [báo cáo TF-IDF](bao-cao-absa-tfidf.md) mục 6. Điểm của PhoBERT lấy từ file `tom_tat_bert.md` (ngày 27/11, để ở gốc repo, chưa vào git). Mục 3 nói rõ vì sao điểm này chưa chạy lại được. Cả hai nguồn đều chấm bằng `src/models/evaluate.py` (`eval-1.0`), có trọng số tầng.

| Mô hình | Nhãn chiều 2, micro-F1 [KTC 95%] | Thái độ, macro-F1 [KTC 95%] | Số cặp chấm thái độ |
|---|---|---|---|
| Luật `rule-v1.1` | 0,533 [0,502; 0,567] | 0,399 [0,359; 0,439] | 523 |
| TF-IDF `absa-tfidf-2.0` | 0,624 [0,595; 0,652] | 0,607 [0,571; 0,637] | 712 |
| Nhãn Gemini | 0,681 [0,652; 0,708] | 0,648 [0,603; 0,686] | 743 |
| PhoBERT `absa-phobert-v1.0` | 0,718 [0,695; 0,742] | 0,679 [0,642; 0,712] | 829 |

Cách đọc bảng:
- **PhoBERT hơn TF-IDF và luật mốc.** Ở nhãn chiều 2, khoảng tin cậy của PhoBERT không chồng với khoảng của TF-IDF hay luật mốc. Kết luận này chỉ đứng được khi điểm của PhoBERT được xác nhận (mục 3).
- **Chưa đủ bằng chứng PhoBERT tốt hơn nhãn Gemini.** PhoBERT học theo chính nhãn Gemini, và khoảng tin cậy của hai bên chồng nhau.
- **So cột thái độ phải dè dặt.** Thái độ chỉ chấm trên những cặp (bình luận, nhãn) mà cả đáp án lẫn dự đoán đều có. Vì vậy mỗi dòng chấm trên một tập cặp khác nhau (cột cuối). Khoảng tin cậy của PhoBERT và TF-IDF ở cột này tách nhau, nhưng hai bên không chấm trên cùng một tập cặp.
- **Macro-F1 0,656 trong `tom_tat_bert.md` thấp hơn thực chất.** PhoBERT đoán nhầm vài câu thành `khac`, mà tập test không có câu `khac` nào, nên nhãn này bị tính F1 bằng 0. Tính trên 13 nhãn còn lại thì PhoBERT được khoảng 0,707, TF-IDF 0,624, nhãn Gemini 0,688.

### 2.4. Điểm yếu cần nhớ khi đọc dashboard

Các số dưới đây cũng lấy từ `tom_tat_bert.md`.

- **Khen thừa.** Với những khía cạnh người gán ghi là được khen, PhoBERT bắt được 87%. Nhưng trong những lần PhoBERT nói "khen", chỉ khoảng một nửa là đúng (precision 0,480). Chỗ thừa nhiều nhất rơi vào những cặp người gán ghi "không đánh giá", tức có nhắc khía cạnh nhưng không khen chê. Đứng thứ hai là các cặp "so sánh". Vì vậy số lời khen trên dashboard có thể bị thổi lên. TF-IDF cũng mắc lỗi này, còn nặng hơn: precision của khen là 0,438 và của chê là 0,451, so với 0,480 và 0,599 của PhoBERT.
- **Bỏ sót so sánh.** PhoBERT chỉ bắt được một nửa số câu so sánh (recall 0,498).
- **Có ba nhãn yếu.** `hang_nguoi_dung` có F1 0,511. `bao_hanh_sua_chua` có F1 0,518, khoảng tin cậy rất rộng vì ít câu. `do_ben` có precision 0,470.

Những lỗi này có thể làm lệch số khen chê theo máy. Vì thế phải kiểm trước khi dùng số để kết luận (mục 3, điều 4).

### 2.5. Chạy trơn trong chuỗi (27/11)

- Ngày 27/11, lệnh `python -m src.run --absa-dir artifacts/absa/full_train/phobert` chạy hết trên kho v4 (473.786 bình luận) trong 54 phút trên GTX 1660 Ti: tiền xử lý 3 phút, suy luận 46 phút, phân tích 5 phút. PhoBERT đọc mọi bình luận trừ 10.471 spam, 3.340 bình luận không phải tiếng Việt và bình luận trống, rồi ghi 485.487 nhận xét (mention) từ 294.636 bình luận (số liệu minh họa). Bước phân tích qua kiểm tra đầu vào, nhưng tự chặn công bố Q1–Q5 vì độ chính xác nhãn chưa được kiểm (`label_accuracy_not_verified`), đúng như thiết kế. Kết quả nạp vào một DB riêng (`smartphone_analytics_phobert`), còn DB của luật mốc giữ nguyên. Lệnh kiểm DB (`src.storage.verify_db`) qua cả 6 mục, và dashboard đọc được cả 5 tab. Ảnh chụp nằm ở [hướng dẫn chạy PhoBERT](huong-dan-chay-phobert.md#dashboard-sau-lần-chạy-thử-ngày-2711).
- Bộ test của repo có 506 test, tất cả đều qua. Máy có driver NVIDIA cũ phải đặt `CUDA_MODULE_LOADING=LAZY`, nếu không sẽ hỏng một test BERT ([hướng dẫn chạy PhoBERT](huong-dan-chay-phobert.md) mục 7).

## 3. Vì sao chưa chốt

1. **Điểm test của PhoBERT chưa chạy lại được bằng code trong repo**, trong khi [AGENTS.md](../../AGENTS.md) mục 4 đòi mọi con số phải chạy lại được.
   - Script tạo file dự đoán `tmp/test_phobert/phobert_pred.csv` không có trong repo. `tom_tat_bert.md` cũng không ghi file dự đoán ra từ bản trọng số nào.
   - File đáp án dùng để chấm PhoBERT (`tmp/test_phobert/gold.jsonl`, SHA-256 `fea5a43d5ce1…`) khác mã với file đáp án đã dùng để chấm TF-IDF (`data/labels/nhan_binh_luan.jsonl`, `6e4e6eea6b1d…`). Có thể hai file chỉ khác cách ghi, cũng có thể khác nhãn; hiện chưa biết. Nếu khác nhãn thì dòng PhoBERT và dòng TF-IDF ở bảng mục 2.3 không so thẳng được với nhau.
2. **Chưa so kết luận Q1–Q5.** Đây chính là luật chọn của đặc tả mục 6. Hiện Q1–Q5 chỉ nhận đúng bộ 4 máy trong `config/analysis.yaml`, và bộ này đã bỏ từ 20/11. Phạm vi máy là quyết định 5, đang chờ trưởng nhóm ([kế hoạch mục 3](../0-chung/ke-hoach.md#3-quyết-định)). Chưa có phạm vi thì chưa so được.
3. **Mới chạy 3 trong 5 vòng.** Theo đặc tả mục 5, mô hình nặng chạy bao nhiêu vòng là do trưởng nhóm quyết, mặc định là 5. Ngưỡng của bản chốt hiện là trung bình của 3 vòng.
4. **Chưa kiểm sai số mô hình.** [AGENTS.md](../../AGENTS.md) mục 4 đòi mọi kết luận phải đứng được qua phép kiểm sai số mô hình và độ nhạy. Lỗi khen thừa ở mục 2.4 có thể đổi kết luận, nếu nó nặng nhẹ khác nhau giữa các máy.

## 4. Việc cần làm để chốt

1. **Chấm lại PhoBERT bằng code trong repo.** Xin người chấm TF-IDF (nhánh `kien/absa-tfidf`) đúng hai file đã dùng: đáp án `nhan_binh_luan.jsonl` (`6e4e6eea6b1d…`) và mẫu gộp `mau_gop.jsonl` (`e870c174386d…`). Bản `mau_gop.jsonl` trên máy chạy ngày 27/11 có mã khác (`4d7a61502b16…`). Sau đó chấm thẳng file mention của lần chạy cả chuỗi:

   ```powershell
   python -m src.models.evaluate --gold data/labels/nhan_binh_luan.jsonl --mau data/labels/mau_gop.jsonl --split data/labels/split.json --pred data/aspect_mentions.jsonl --model-version absa-phobert-v1.0 --output data/danh_gia/absa-phobert-v1.0
   ```

   Cách này chấm đúng thứ dashboard dùng. Bình luận spam và bình luận không phải tiếng Việt được tính là dự đoán rỗng, giống khi chấm luật mốc. Vì vậy điểm có thể hơi khác `tom_tat_bert.md`. Mô hình vẫn là bản cũ, không chỉnh gì theo tập test, nên không phạm luật "mỗi mô hình chấm đúng một lần". Dù vậy, nên để trưởng nhóm đồng ý trước khi chạy.
2. **Trưởng nhóm quyết 3 hay 5 vòng.** Nếu chọn 5 thì chạy thêm vòng 4 và 5 cho PhoBERT, tính lại ngưỡng, rồi học lại bản chốt ([hướng dẫn tầng 4](huong-dan.md)).
3. **Quyết phạm vi máy** (quyết định 5). Sau đó chạy Q1–Q5 bằng luật mốc, TF-IDF và PhoBERT, rồi so kết luận. Nếu TF-IDF cho cùng kết luận với PhoBERT thì theo đặc tả mục 6 phải chọn TF-IDF.
4. **Kiểm sai số mô hình** cho Q2–Q4 bằng bảng nhầm lẫn theo (máy, nhãn) mà `evaluate.py` ghi ra (`nham_lan_may_khia_canh.csv`).
5. **Đổi mô hình mặc định.** Chọn xong thì đổi `MODEL_VERSION` mặc định, chạy lại cả chuỗi, rồi ghi kết quả vào [báo cáo thí nghiệm](../0-chung/bao-cao-thi-nghiem.md) (việc 3.5 của kế hoạch).

## 5. Nguồn số liệu

| Số liệu | Lấy từ | Chạy lại bằng |
|---|---|---|
| Thông tin bản chốt: dữ liệu học, SHA-256, thời gian học | `artifacts/absa/full_train/phobert/metadata.json` (ngoài git) | |
| Điểm validation từng vòng | `artifacts/absa/fold_{1,2,3}/validation_comparison.json` trong hai file `artifacts-20261205T060555Z-1-001.zip` và `-002.zip` (ngoài git); dữ liệu `train_valid.csv` SHA-256 `0923adb8…aa42b` | `python -m src.models.absa.train --input data/labels/train_valid/train_valid.csv --fold <k> --model all --epochs 3 --batch-size 64` |
| Điểm test của luật mốc, TF-IDF và nhãn Gemini | [Báo cáo TF-IDF](bao-cao-absa-tfidf.md) mục 6 | Các lệnh ở mục 7 của báo cáo đó |
| Điểm test của PhoBERT | `tom_tat_bert.md` (ngoài git) | Chưa chạy lại được (mục 3) |
| Lần chạy cả chuỗi ngày 27/11 | `data/aspect_mentions.manifest.json` (ngoài git): đầu vào `data/processed/comments.jsonl` 473.786 dòng, đầu ra 485.487 dòng, SHA-256 `50703c68…789e9` | `python -m src.run --absa-dir artifacts/absa/full_train/phobert` |
