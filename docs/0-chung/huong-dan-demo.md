# Hướng dẫn demo bản nộp

> Mục đích: Chạy và trình bày bản nộp ngày 06/12: chuẩn bị máy, mở dashboard trên DB của PhoBERT, đi qua 6 tab theo một kịch bản có số và nguồn, xử lý khi gặp sự cố; cập nhật lần cuối: 2026-12-06.

Buổi demo **không chạy lại mô hình**. Cả chuỗi (tiền xử lý, PhoBERT, phân tích) đã chạy ngày 05/12 trên kho v4 và mất 54 phút, nên không làm trước mặt thầy được. Kết quả đã nạp sẵn vào MongoDB, trong DB riêng `smartphone_analytics_phobert`. Buổi demo chỉ cần bật API rồi mở dashboard. Trên máy đã có DB, việc chuẩn bị mất khoảng 5 phút.

Mọi số trên dashboard là **số liệu minh họa**, và kiểm định Q1–Q5 là **kết quả sơ bộ**. Lý do: nhãn PhoBERT đã chấm trên tập test người gán, nhưng chưa kiểm sai số theo từng máy × khía cạnh ([mục tiêu mục 6](muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)). Dashboard tự hiện băng vàng "SỐ LIỆU MINH HỌA". Đó là cố ý, không phải lỗi. Khi trình bày, nói rõ điều này trước khi thầy hỏi.

## 1. Chuẩn bị (làm trước buổi demo 30 phút)

Mở PowerShell ở thư mục gốc repo, bằng môi trường Python đã dùng chạy chuỗi PhoBERT ngày 05/12.

**Bước 1. Kiểm Python và thư viện.**

```powershell
python --version                                  # cần 3.11
python -c "import fastapi, pymongo; print('ok')"
```

Thiếu thư viện thì cài: `python -m pip install -r requirements.txt`.

**Bước 2. Kiểm MongoDB đang chạy.** Máy này dùng dịch vụ MongoDB của Windows, tự bật khi khởi động máy.

```powershell
Get-Service MongoDB                               # cột Status phải là Running
```

Nếu là `Stopped`: mở PowerShell bằng quyền Administrator rồi chạy `Start-Service MongoDB`.

**Bước 3. Chọn DB của PhoBERT và kiểm DB.**

```powershell
$env:MONGO_DB = "smartphone_analytics_phobert"
python -m src.storage.verify_db
```

Phải ra 6 dòng PASS: đủ collection, đủ index, `aggregates` chỉ chứa số đếm, mention đúng contract v3, bình luận đủ trường, danh mục máy đủ ngày ra mắt. Đã chạy ngày 06/12: cả 6 mục PASS. Biến `MONGO_DB` chỉ có hiệu lực trong cửa sổ PowerShell này. Mở cửa sổ mới thì phải đặt lại, không thì dashboard đọc DB của luật mốc.

**Bước 4 (nên làm). Chạy toàn bộ test.** Mất khoảng 1–2 phút (79 giây khi chạy ngày 06/12).

```powershell
$env:CUDA_MODULE_LOADING = "LAZY"                 # máy có driver NVIDIA cũ cần dòng này, không thì một test BERT hỏng
python -m pytest tests -q
```

Kết quả đúng: `583 passed`. Máy chưa cài PyTorch thì ra `582 passed, 1 skipped` (test BERT tự bỏ qua); máy không có Node.js thì thêm hai test vẽ tab tự bỏ qua. Chụp màn hình kết quả để đưa vào slide.

**Bước 5. Bật API và mở dashboard.**

```powershell
python -m src.serving.api.app --port 8000
```

Để cửa sổ này mở suốt buổi demo. Mở trình duyệt:

```
http://localhost:8000/#tab=questions&model=s23u&version=absa-phobert-v1.0
```

**Bước 6. Kiểm nhanh đúng DB chưa.** Dòng đầu trang phải ghi "Samsung Galaxy S23 Ultra … nhãn absa-phobert-v1.0", ô chọn máy ghi "Samsung Galaxy S23 Ultra (16.097 mention)". Tab "Trả lời câu hỏi" phải ra đúng bảng dưới (số đo ngày 06/12):

| Câu | Dữ liệu của máy X | Kiểm định làm được |
|---|---|---|
| Q1 | 4/4 tuần (T1 4.787, T2 3.576, T3 2.233, T4 1.272 lượt khen + chê) | 3/4 |
| Q2 | 11/11 khía cạnh | 8/11 |
| Q3a | 31/33 ô; iPhone 14 Pro Max 11.446 lượt, Xiaomi 13 Ultra 1.577 lượt | 6/55 |
| Q3b | 0 nhận xét | chung với Q3a |
| Q4 | Galaxy S22 Ultra 2.303 lượt | 0/11 |
| Q5 | 552 lời chê của người đã dùng máy | 9/11 |
| Q6 | 16.929 bình luận | – (cắt khỏi bản nộp) |

Bấm qua đủ 6 tab một lượt trước giờ demo. Tab "Sức khỏe hệ thống" mất khoảng 7 giây vì đếm mọi collection; các tab khác dưới 1 giây.

## 2. Kịch bản trình bày (khoảng 15 phút)

Mỗi phần ghi: mở gì, nói gì, số nào, nguồn ở đâu. Câu hỏi khó có sẵn câu trả lời ở [đọc hiểu dự án mục 9](huong-dan-doc-du-an.md#9-thầy-có-thể-hỏi-gì).

### Phần 1. Bài toán (1 phút)

Nói: Một hãng vừa ra mắt máy X và muốn biết người Việt đánh giá X thế nào. Nhóm đọc bình luận tiếng Việt dưới video YouTube để trả lời 5 câu: X được đón nhận tốt hay dở (Q1), ưu nhược điểm (Q2), hơn kém đối thủ ở đâu (Q3), đời trước bị chê gì và đời này đã sửa chưa (Q4), lỗi nào cần sửa trước (Q5). Bản nộp phân tích sâu **Galaxy S23 Ultra**, so với đời trước Galaxy S22 Ultra và hai đối thủ iPhone 14 Pro Max, Xiaomi 13 Ultra.

Nguồn: [mục tiêu](muc-tieu.md). Vì sao chọn S23 Ultra: [mục tiêu mục 7](muc-tieu.md#7-phạm-vi-máy-chốt-0612).

### Phần 2. Dữ liệu và đường đi của nó (2 phút)

Mở [luồng xử lý](luong-xu-ly.md) nếu cần hình. Nói theo thứ tự:

1. **Thu thập.** 473.786 bình luận YouTube (dữ liệu bản v4, có SHA-256 để kiểm đúng bản), từ 44 kênh; 127 trong 139 máy của danh mục có bình luận.
2. **Tiền xử lý.** Làm sạch, chuẩn hóa, tách mệnh đề, gắn cờ spam và tiếng Việt. Luật gắn cờ spam 10.471 bình luận (2,21%).
3. **Suy luận.** PhoBERT đọc từng bình luận và ghi ra 485.487 nhận xét, mỗi nhận xét là một bộ (bình luận, máy, khía cạnh, thái độ). Chúng đến từ 294.636 bình luận.
4. **Phân tích.** Đếm khen, chê theo máy × khía cạnh × tuần, rồi kiểm định Q1–Q5 bằng bootstrap theo video và hiệu chỉnh Holm.
5. **Lưu trữ, hiển thị.** MongoDB 9 collection, API, dashboard 6 tab.

Cả chuỗi chạy bằng một lệnh, `python -m src.run --absa-dir artifacts/absa/full_train/phobert`, mất 54 phút trên GTX 1660 Ti (tiền xử lý 3, suy luận 46, phân tích 5).

Nguồn: [báo cáo thí nghiệm, 05/12](bao-cao-thi-nghiem.md#0512-gộp-ba-nhánh-mô-hình-chạy-cả-chuỗi-bằng-phobert), `data/aspect_mentions.manifest.json`.

### Phần 3. Nhãn và mô hình (3 phút)

Nói ba ý.

**Bộ nhãn rút từ dữ liệu, không đặt trước.** Nhóm đọc 600 bình luận chọn ngẫu nhiên (đủ đo tỷ lệ với sai số ±4%), mã hóa mở rồi gom thành bộ nhãn 6 chiều. Lý do: khoảng một phần ba bình luận không nói về điện thoại, nên một bộ nhãn chỉ có khía cạnh sẽ ép sai. Hai người gán mù độc lập 100 bình luận chưa ai đọc, đạt κ 0,72–0,92. Nguồn: [báo cáo thí nghiệm mục 4](bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611).

**Hai nguồn nhãn, mỗi nguồn một việc.** 181.290 câu nhãn LLM (phần lớn Gemini gán) dùng để huấn luyện. 1.002 bình luận của 185 video test do người gán, mỗi câu hai người, dùng để chấm. Không bao giờ dùng nhãn LLM để chấm, vì không thể dùng Gemini để chấm chính Gemini. Video test không có câu nào trong phần học.

**Chọn PhoBERT bằng điểm trên tập test người gán.**

| Mô hình | Micro-F1 nhãn chiều 2 [KTC 95%] | Macro-F1 thái độ [KTC 95%] |
|---|---|---|
| Luật từ khóa `rule-v1.1` | 0,533 [0,502; 0,567] | 0,399 [0,359; 0,439] |
| TF-IDF + hồi quy logistic | 0,624 [0,595; 0,652] | 0,607 [0,571; 0,637] |
| **PhoBERT** | **0,718 [0,695; 0,742]** | **0,679 [0,642; 0,712]** |
| Nhãn LLM (mốc tham chiếu) | 0,681 [0,652; 0,708] | 0,648 [0,603; 0,686] |

Khoảng tin cậy của PhoBERT không chồng với TF-IDF và luật. So với chính nhãn Gemini thì khoảng chồng nhau, nên chỉ nói "chưa đủ bằng chứng PhoBERT hơn hay kém Gemini". Nguồn: [chấm test PhoBERT](../4-mo-hinh/bao-cao-cham-test-phobert.md), [chấm test TF-IDF](../4-mo-hinh/bao-cao-cham-test-tfidf.md), [kế hoạch, quyết định 13](ke-hoach.md#3-quyết-định).

### Phần 4. Dashboard (6 phút)

**Tab "Trả lời câu hỏi".** Bảng đầu trang cho biết với dữ liệu đang có, mỗi câu trả lời được tới đâu. Chỉ vào cột "Kiểm định làm được": Q1 làm được 3/4 phép, Q4 làm được 0/11 vì đời trước ít dữ liệu. Q3b và Q6 cắt khỏi bản nộp (quyết định 9), thẻ ghi rõ lý do.

![Tab Trả lời câu hỏi](hinh-demo/1-tra-loi-cau-hoi.png)

**Tab "Theo dõi ra mắt" (Q1, Q2, Q5).** Nói kèm chữ "sơ bộ":
- **Q1.** Trong 4 tuần đầu, S23 Ultra có 7.226 lượt khen, 4.642 lượt chê: 60,9% khen [58,1; 64,6], Net +21,8 [16,1; 29,1]. Tỷ lệ khen cao hơn 50% có ý nghĩa sau hiệu chỉnh Holm (p = 0,002). Cao hơn iPhone 14 Pro Max (52,1% khen) 8,8 điểm, có ý nghĩa (p = 0,003). So với đời trước S22 Ultra (61,3%): chưa đủ bằng chứng (p = 1,000). So với Xiaomi 13 Ultra: không đủ dữ liệu để kiểm định.
- **Q2.** Mức chê chung của S23 Ultra là 39,1%. Hai khía cạnh bị chê nhiều hơn mức chung một cách có ý nghĩa: **giá** (63% chê, 871 lượt) và **độ bền** (60%, 251 lượt). **Mua bán** bị chê ít hơn hẳn (14%, 888 lượt). Hiệu năng chê 45%, khoảng tin cậy chưa hiệu chỉnh không chứa mức chung, nhưng sau hiệu chỉnh Holm p = 0,084, nên vẫn là "chưa đủ bằng chứng". Ví dụ này cho thấy vì sao phải hiệu chỉnh khi làm 11 phép kiểm cùng lúc.
- **Q5.** 503 lời chê của người đã dùng máy ở 11 khía cạnh, nhiều nhất là pin và sạc (73), màn hình (68), hiệu năng (65). 9 khía cạnh có từ 20 lời chê đều xếp P2 (gợi ý), vì chưa phép nào có ý nghĩa; mua bán (19) và bảo hành (10) dưới ngưỡng 20 nên là P3. Số 552 ở tab đầu lớn hơn 503 vì tính cả 41 lời chê về cả máy và 8 lời chê về hãng.

![Tab Theo dõi ra mắt](hinh-demo/2-theo-doi-ra-mat.png)

**Tab "So sánh mẫu máy" (Q3a, Q4).** Ma trận khía cạnh × máy. 6 trên 55 phép kiểm làm được, chưa phép nào có ý nghĩa. Nếu thầy hỏi vì sao giá và mua bán của S23 Ultra so với iPhone có p sau Holm là 0,027 mà vẫn "không có ý nghĩa": quy trình đòi phép kiểm chung của cả 4 máy ở khía cạnh đó có ý nghĩa trước, rồi mới xét từng cặp. Phép chung cần mọi máy đủ 20 video hiệu dụng ở khía cạnh đó. Ở cả 11 khía cạnh đều có ít nhất một máy không đủ (Xiaomi 13 Ultra thì không đủ ở mọi khía cạnh), nên không phép chung nào làm được. Nguồn: `src/analysis/questions.py` (cổng `passes_omnibus_gate`), `data/aggregates/current/business_questions.json` (phần `q3a.omnibus`).

![Tab So sánh mẫu máy](hinh-demo/3-so-sanh-mau-may.png)

**Tab "Tổng quan dữ liệu".** Số bình luận theo hãng, theo máy, theo giờ Việt Nam. Đây là số đếm trực tiếp, không qua mô hình.

![Tab Tổng quan dữ liệu](hinh-demo/5-tong-quan-du-lieu.png)

**Tab "Khai thác thêm".** Các phép đo không cần huấn luyện mô hình mới: người viết, chuỗi trả lời, khán giả chung giữa các máy, độ đủ dữ liệu. Nói: bảng "độ đủ dữ liệu" là căn cứ chọn bộ S23 Ultra (quyết định 5). Ví dụ đáng nói: 1% người viết nhiều nhất làm ra 21,1% số bình luận, nên khoảng tin cậy phải tính theo video và có phép thử "mỗi người một phiếu".

![Tab Khai thác thêm](hinh-demo/6-khai-thac-them.png)

**Tab "Sức khỏe hệ thống".** Số bản ghi từng collection, số bình luận bị lọc theo từng lý do spam, nguồn nhãn đang phục vụ, độ trễ API đo thật. Phần luồng Kafka ghi "chưa triển khai", không hiện số giả: hệ thống phân tán không bắt buộc (quyết định 10).

![Tab Sức khỏe hệ thống](hinh-demo/4-suc-khoe-he-thong.png)

### Phần 5. Hạn chế (2 phút)

Tự nói trước, đừng chờ hỏi. Đủ năm ý:
1. Kiểm định Q1–Q5 là **sơ bộ**: chưa kiểm sai số mô hình theo máy × khía cạnh.
2. 76,1% nhận xét chỉ biết máy nhờ máy của video (quyết định 2). Tỷ lệ đoán đúng chưa đo.
3. Khi PhoBERT nói "khen", chỉ khoảng một nửa là đúng (precision 0,480).
4. Điểm test của PhoBERT chấm ở máy khác; file đáp án chưa có trong repo.
5. Q3b và Q6 cắt khỏi bản nộp.

Chi tiết từng ý, và việc làm tiếp: [đọc hiểu dự án mục 8](huong-dan-doc-du-an.md#8-điểm-yếu-phải-tự-nói-trước).

## 3. Những lệnh không được chạy trong buổi demo

| Lệnh | Vì sao không |
|---|---|
| `python -m src.run` (không có `--absa-dir`) | Mặc định của chuỗi là luật mốc. Lệnh ghi đè `data/aspect_mentions.jsonl`, `data/aggregates/current/` và `data/kham_pha/` bằng kết quả luật mốc. DB không đổi (lệnh mặc định dừng trước bước nạp DB), nhưng muốn lấy lại file của PhoBERT thì phải chạy lại chuỗi 54 phút |
| `python -m src.run --absa-dir …` | Đúng lệnh, nhưng mất 54 phút |
| `python -m src.storage.load_db … --replace-other-versions` | Xóa mention của phiên bản khác trong DB |
| `docker run … -p 27017:27017 mongo` khi dịch vụ MongoDB đang chạy | Hai server cùng cổng 27017; lệnh có thể kết nối nhầm server, đọc hay ghi nhầm DB |

Muốn cho thầy thấy code chạy thật mà nhanh: chạy test (bước 4 ở mục 1), hoặc mở `http://localhost:8000/api/docs` để xem các endpoint của API.

## 4. Khi có sự cố

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| Dashboard trống, ghi chưa có dữ liệu, hay không có phiên bản `absa-phobert-v1.0` | Cửa sổ chạy API chưa đặt `MONGO_DB` | `Ctrl+C`, đặt `$env:MONGO_DB = "smartphone_analytics_phobert"`, chạy lại API |
| `verify_db` báo không kết nối được | MongoDB chưa chạy | `Start-Service MongoDB` (PowerShell Administrator) |
| API báo cổng 8000 đã dùng | Có chương trình khác giữ cổng | Thêm `--port 8001`, mở `http://localhost:8001/…` |
| Tab "Sức khỏe hệ thống" chờ lâu | Bình thường, khoảng 7 giây | Chờ |
| Máy hỏng, không bật được | | Trình bày bằng 6 ảnh ở mục 2 (chụp ngày 06/12 từ đúng DB này) |

Dashboard không cần internet: mọi file giao diện nằm trong repo, không tải từ ngoài.

## 5. Chạy trên máy khác

Chỉ cần khi máy này không dùng được. Dữ liệu không có trong git, phải chép bằng USB:
- `data/processed/comments.jsonl` (file tầng 2, **có tên người viết**: không gửi qua mạng, không đưa lên đâu);
- `data/aspect_mentions.jsonl` và hai file `data/aspect_mentions.*` đi kèm;
- thư mục `data/aggregates/current/`, `data/aggregates/all_models_phobert/`, `data/kham_pha/`.

Máy mới cần Python 3.11 và Docker. Chạy từ gốc repo:

```powershell
python -m pip install -r requirements.txt
docker run -d --rm --name mongodb-dev -p 27017:27017 mongo:7.0
$env:MONGO_DB = "smartphone_analytics_phobert"
python -m src.run --tu nap_db --den nap_db          # danh mục máy, bình luận, mention, Q1–Q5, khai thác thêm; khoảng 14 phút
python -m src.storage.load_db --aggregates data/aggregates/all_models_phobert/aggregates.jsonl   # số đếm mọi máy
python -m src.storage.verify_db
python -m src.serving.api.app --port 8000
```

Bước nạp không chạy mô hình, nên máy không cần GPU hay PyTorch. Lệnh nạp bỏ `author_name`: DB không có tên người viết.

Muốn chạy lại cả chuỗi từ đầu (cần GPU, file mô hình ở `artifacts/absa/full_train/phobert/`): [hướng dẫn chạy PhoBERT](../4-mo-hinh/huong-dan-chay-phobert.md).
