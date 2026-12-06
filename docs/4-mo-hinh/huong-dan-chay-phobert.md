# Hướng dẫn chạy cả chuỗi bằng PhoBERT bản chốt

> Mục đích: Cách cài thư viện, lấy mô hình PhoBERT bản chốt, chạy cả chuỗi theo lô bằng mô hình này (từ crawler tới MongoDB), xem trên dashboard và quay lại luật mốc, kèm lỗi hay gặp; cập nhật lần cuối: 2026-12-06.

## Bối cảnh

Chuỗi theo lô (`python -m src.run`) mặc định gán khía cạnh và khen chê bằng luật từ khóa `rule-v1.1`. Từ 05/12, chuỗi chạy được bằng mô hình PhoBERT đa đầu ra của nhánh `xhquan/absa-bert` (`absa-phobert-v1.0`). PhoBERT là mô hình BERT tiếng Việt: nó đọc cả bình luận (kèm bình luận cha nếu là trả lời) rồi cho ra 56 xác suất, ứng với 14 nhãn chiều 2 nhân 4 thái độ.

Mô hình **chưa được chốt làm mặc định**. Muốn chốt phải chấm trên tập test người gán bằng script có trong repo, rồi chọn theo [đặc tả mô hình](dac-ta.md) mục 6. Vì vậy mọi số ra từ lần chạy bằng PhoBERT (số mention, aggregates, Q1–Q5) đều là **số liệu minh họa**.

File này chỉ nói cách chạy. Luật của từng bước nằm ở [đặc tả suy luận](dac-ta-suy-luan.md) (mục 9: thay luật bằng mô hình) và [luồng xử lý](../0-chung/luong-xu-ly.md). Cách huấn luyện lại mô hình nằm ở [hướng dẫn tầng 4](huong-dan.md).

## 1. Cần chuẩn bị gì

- **Python 3.11** và môi trường ảo `.venv` theo [cài đặt](../0-chung/cai-dat.md).
- **Ổ đĩa trống khoảng 8 GB:** PyTorch bản GPU chiếm khoảng 4,5 GB, mô hình 0,55 GB, kết quả của chuỗi khoảng 1,5 GB, DB riêng cho PhoBERT dưới 1 GB.
- **GPU NVIDIA**: không bắt buộc nhưng nên có. Đo ngày 05/12 trên GTX 1660 Ti 6 GB, PhoBERT chạy khoảng 170 bình luận/giây, bước suy luận mất 46 phút cho cả kho (khoảng 460 nghìn bình luận vào mô hình). Trên CPU 6 nhân chỉ khoảng 14 câu/giây (đo trên câu tự soạn), nên cả kho mất cỡ 9–10 giờ.
- **Dữ liệu thô** `src/ingest/data/raw/comments.jsonl`, hoặc file tầng 2 `data/processed/comments.jsonl` đã có.
- **MongoDB** đang chạy, nếu muốn xem dashboard.
- **Muốn chạy cả crawler** (bước 1, không bắt buộc): file `src/ingest/.env` có `YOUTUBE_API_KEY`, `AUTHOR_SALT` (xin trưởng nhóm) và `CRAWLER_WORKER`; file `src/ingest/data/state.db` chép từ máy đang cào, để crawler biết video nào đã cào và không cào lại từ đầu; thư viện của crawler cài vào cùng `.venv`: `pip install -r src/ingest/requirements.txt`. Chi tiết ở [hướng dẫn thu thập](../1-thu-thap/huong-dan.md) mục 1.

## 2. Cài thư viện cho PhoBERT

`requirements.txt` chưa có ba thư viện mà PhoBERT cần: PyTorch, `transformers` và `pyvi` (tách từ tiếng Việt, PhoBERT cần câu đã tách từ). Cài thêm sau khi đã cài `requirements.txt`:

```powershell
.venv\Scripts\Activate.ps1
pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cu126   # máy có GPU NVIDIA (driver hỗ trợ CUDA 12)
# pip install --no-cache-dir torch                                                    # máy chỉ có CPU: dùng dòng này thay dòng trên
pip install "transformers>=5" pyvi
python -c "import torch, transformers; print(torch.__version__, torch.cuda.is_available(), transformers.__version__)"
```

Dòng cuối phải in `True` nếu muốn chạy trên GPU. Lần chạy ngày 05/12 dùng `torch 2.14.1+cu126` và `transformers 5.26.0`. Phải có `transformers` từ bản 5, vì tokenizer của mô hình được lưu theo định dạng của bản 5.

## 3. Lấy mô hình

Mô hình không có trong git: thư mục `artifacts/` bị chặn trong `.gitignore`, vì file trọng số nặng hàng trăm MB và `val_eval.json` có câu bình luận mẫu. Nhóm chia sẻ mô hình qua hai file zip trên Drive: `artifacts-…-001.zip` và `artifacts-…-002.zip`. Gộp lại khoảng 3,8 GB, gồm cả các vòng kiểm tra chéo.

Chạy cả chuỗi chỉ cần thư mục bản chốt. Đặt hai file zip ở gốc repo rồi chỉ giải nén thư mục đó:

```powershell
python -c "import sys, zipfile; [(z := zipfile.ZipFile(f)).extractall(members=[n for n in z.namelist() if n.startswith('artifacts/absa/full_train/phobert/')]) for f in sys.argv[1:]]" artifacts-20261205T060555Z-1-001.zip artifacts-20261205T060555Z-1-002.zip
```

Giải nén xong, thư mục phải có đủ các file sau:

```text
artifacts/absa/full_train/phobert/
  weights.pt          trọng số (≈ 540 MB)
  tokenizer/          bpe.codes, vocab.txt, tokenizer_config.json, added_tokens.json
  encoder_config/     config.json
  thresholds.json     56 ngưỡng xác suất (trung bình của 3 vòng đã chạy) và ngưỡng cổng "nói về điện thoại"
  metadata.json       phiên bản, dữ liệu học (SHA-256), siêu tham số, SHA-256 của trọng số
```

So mã SHA-256 của trọng số với trường `weights_sha256` trong `metadata.json`. Khớp thì file không hỏng:

```powershell
(Get-FileHash artifacts\absa\full_train\phobert\weights.pt -Algorithm SHA256).Hash   # 204C178AE9BC…FBB2384C
```

## 4. Chạy cả chuỗi

```powershell
python -m src.run --absa-dir artifacts/absa/full_train/phobert
```

Lệnh chạy bốn bước nối nhau và in tiến độ ra màn hình (bước thứ tư, khai thác thêm, có từ 06/12). Chạy **trọn vòng**, từ cào bình luận mới tới nạp MongoDB, thì thêm bước đầu và bước cuối:

```powershell
python -m src.run --tu thu_thap --den nap_db --absa-dir artifacts/absa/full_train/phobert
```

| Bước | Làm gì | Ghi ra | Thời gian (05/12, GTX 1660 Ti) |
|---|---|---|---|
| `thu_thap` (chỉ khi có `--tu thu_thap`) | Crawler một lượt: `discover` tìm video mới theo kênh, rồi `crawl` cào bình luận. Gọi YouTube API, tốn hạn mức | ghi nối vào `src/ingest/data/raw/comments.jsonl` | chưa chạy |
| `tien_xu_ly` | Làm sạch, tách mệnh đề, gắn cờ spam và tiếng Việt | `data/processed/comments.jsonl` | 3 phút |
| `suy_luan` | PhoBERT đọc từng bình luận không spam, là tiếng Việt; ghi mỗi (máy, nhãn, thái độ) một dòng kèm mệnh đề bằng chứng | `data/aspect_mentions.jsonl`, `.comments.jsonl`, `.manifest.json` | 46 phút |
| `phan_tich` | Đếm aggregates và trả lời Q1–Q5 cho bộ 4 máy ở `config/analysis.yaml` | `data/aggregates/current/` | 5 phút |
| `kham_pha` (từ 06/12) | Các phép đo khai thác thêm trên file tầng 2 và file nhận xét vừa ghi ([đặc tả](../5-phan-tich/dac-ta-kham-pha.md)) | `data/kham_pha/` | 85 giây (đo ngày 06/12 khi chạy riêng, không dùng GPU) |

Một vài điều nên biết:
- Mention ghi `label_source = "model"`, `model_version = "absa-phobert-v1.0"` và `confidence` là xác suất của mô hình. Manifest của file mention cũng ghi phiên bản này. Bước phân tích đọc manifest để chỉ đếm đúng phiên bản đó.
- Crawler không bao giờ ghi đè dữ liệu thô, chỉ ghi nối. Nó giữ khóa ghi, nên nếu `python -m crawler.main run` (crawler chạy theo lịch) đang chạy thì bước `thu_thap` dừng, và cả chuỗi dừng theo.
- Mỗi lần chạy, các bước từ tiền xử lý trở đi **ghi đè** kết quả lần trước. Muốn giữ bản của luật mốc để so, hãy chép ba file `data/aspect_mentions*` (và thư mục `data/kham_pha/`) sang chỗ khác trước khi chạy.
- File tầng 2 đã có và không đổi thì bỏ bước đầu: `python -m src.run --tu suy_luan --absa-dir artifacts/absa/full_train/phobert`.
- Chạy thử trên 2.000 bình luận để kiểm máy trước: `python -m src.models.run --absa-dir artifacts/absa/full_train/phobert --limit 2000 --output data/thu/aspect_mentions.jsonl`.
- Bộ 4 máy ở `config/analysis.yaml` (Galaxy S23 Ultra, S22 Ultra, iPhone 14 Pro Max, Xiaomi 13 Ultra) là bộ trình bày sâu chốt ngày 06/12 ([kế hoạch, quyết định 5](../0-chung/ke-hoach.md#3-quyết-định)): bước `phan_tich` kiểm định Q1–Q5 cho bộ này. Muốn có số đếm của **mọi máy** cho dashboard thì chạy thêm lệnh dưới. Thư mục ra để riêng, khỏi đè số đếm của luật mốc ở `data/aggregates/all_models/`:

```powershell
python -m src.analysis.build_aggregates --all-models --model-version absa-phobert-v1.0 --output data/aggregates/all_models_phobert
```

Lệnh này mất khoảng 12 phút (đo ngày 05/12).

## 5. Nạp MongoDB và xem dashboard

Trong DB, khóa `mention_id` không chứa phiên bản mô hình. Một mention chỉ giữ được một phiên bản: nạp mention của PhoBERT vào DB đang có mention `rule-v1.1` thì lệnh nạp dừng lại, báo "file sẽ ghi đè mention của phiên bản nhãn khác", và chưa ghi gì. Có hai cách.

**Cách 1: nạp vào một DB riêng (nên dùng khi còn muốn so với luật mốc).** DB của luật mốc (`smartphone_analytics`) giữ nguyên:

```powershell
$env:MONGO_DB = "smartphone_analytics_phobert"
python -m src.run --tu nap_db --den nap_db                                    # danh mục máy, bình luận, mention, aggregates, Q1–Q5, khai thác thêm
python -m src.storage.load_db --aggregates data/aggregates/all_models_phobert/aggregates.jsonl   # số đếm mọi máy
python -m src.serving.api.app --port 8000                                      # mở http://localhost:8000/#version=absa-phobert-v1.0
```

Biến `MONGO_DB` chỉ có hiệu lực trong cửa sổ PowerShell đó. Mở cửa sổ mới thì dashboard lại đọc DB mặc định. Xóa DB riêng khi không cần: `python -c "from pymongo import MongoClient; MongoClient().drop_database('smartphone_analytics_phobert')"`.

**Cách 2: thay hẳn luật mốc trong DB chung.** Chỉ làm khi nhóm đã thống nhất. Lệnh dưới xóa **toàn bộ** mention `rule-v1.1` trong DB trước khi nạp mention của PhoBERT:

```powershell
python -m src.storage.load_db --mentions data/aspect_mentions.jsonl --replace-other-versions
```

Trên dashboard, ô chọn phiên bản nhãn ở đầu trang cho đổi giữa các phiên bản có trong DB. Gắn `#version=absa-phobert-v1.0` vào cuối địa chỉ để mở thẳng phiên bản của PhoBERT. Ý nghĩa từng tab: [hướng dẫn tầng 7](../7-hien-thi/huong-dan.md) mục 2.

### Dashboard sau lần chạy thử ngày 05/12

Các ảnh dưới đây chụp dashboard sau lần chạy cả chuỗi bằng PhoBERT ngày 05/12. Lần chạy dùng cách 1 (DB riêng). Máy X là Samsung Galaxy S23 Ultra, một máy trong bộ 4 máy cũ ở `config/analysis.yaml`.

Mọi con số trong ảnh là **số liệu minh họa**, vì PhoBERT chưa được chốt ([đánh giá PhoBERT](bao-cao-danh-gia-phobert.md)). Chính dashboard cũng hiện băng vàng "Số liệu minh họa — chưa dùng được để kết luận về sản phẩm". Ảnh chỉ có số đếm, vì các phần bình luận mẫu đang thu gọn.

Thời gian của lần này: nạp DB mất khoảng 14 phút, phần lớn là nạp bình luận và mention. Nạp số đếm mọi máy mất dưới 1 phút. Lần đầu mở tab "Sức khỏe hệ thống" mất khoảng 12 giây, vì API đếm thẳng trong DB.

**Tab Trả lời câu hỏi.** Bảng đầu tab cho biết từng câu Q1–Q6 có làm được với dữ liệu hiện có không, và làm được bao nhiêu phép kiểm định. Q3b chưa làm được. PhoBERT có đoán ra thái độ "so sánh" (42.654 nhận xét), nhưng không nói so với máy nào (trường `compare_with` trống). Phần đó thuộc Công việc 10. Dòng giải thích trên thẻ Q3b vẫn nhắc `rule-v1.1`, vì chữ này được viết từ khi chuỗi chỉ chạy bằng luật. Q6 còn chờ API ở nhánh `viet/mongodb-schema-q6-api`.

![Tab Trả lời câu hỏi, số liệu minh họa của PhoBERT](hinh-chay-phobert/1-tra-loi-cau-hoi.png)

**Tab Theo dõi ra mắt.** Tab này có ba phần:
- Q1: chỉ số Net theo tuần, tức % khen trừ % chê, của máy X, đời trước và hai đối thủ.
- Q2: % khen và % chê theo từng khía cạnh.
- Q5: lỗi do người đã dùng máy báo.

Ở phần kiểm định, những phép có p nhỏ vẫn ghi "Chưa đủ điều kiện kết luận: nhãn chưa được kiểm chứng". Đây là chốt chặn đúng thiết kế, vì nhãn của PhoBERT chưa được kiểm trên tập test bằng code trong repo.

![Tab Theo dõi ra mắt, số liệu minh họa của PhoBERT](hinh-chay-phobert/2-theo-doi-ra-mat.png)

**Tab So sánh mẫu máy.** Q3a cho % khen của máy X, đời trước và đối thủ theo từng khía cạnh. Ô gạch chéo là ô có dưới 30 lượt khen cộng chê. Q4 đặt % chê của đời trước cạnh % chê của máy X.

![Tab So sánh mẫu máy, số liệu minh họa của PhoBERT](hinh-chay-phobert/3-so-sanh-mau-may.png)

**Tab Sức khỏe hệ thống.** Tab này cho biết số bản ghi trong DB riêng (473.786 bình luận, 485.487 mention, 56.219 dòng aggregates), cờ spam và cờ tiếng Việt của tầng 2, phiên bản nhãn đang phục vụ (`absa-phobert-v1.0`) và độ trễ của API. Mở tab này để kiểm nhanh lần nạp đã đủ chưa.

![Tab Sức khỏe hệ thống sau khi nạp DB riêng](hinh-chay-phobert/4-suc-khoe-he-thong.png)

**Tab Tổng quan dữ liệu.** Số trong tab này đếm thẳng từ bình luận, không qua mô hình: theo hãng, theo nhóm máy của video và theo giờ trong ngày. Vì vậy tab này giống nhau ở mọi phiên bản nhãn.

![Tab Tổng quan dữ liệu](hinh-chay-phobert/5-tong-quan-du-lieu.png)

## 6. Quay lại luật mốc

Chạy lại không có `--absa-dir`. Chuỗi dùng lại `rule-v1.1` và ghi đè kết quả của PhoBERT, kể cả `data/kham_pha/` (khai thác thêm tính lại theo nhãn luật mốc; luật mốc không gán mục đích bình luận, nên thẻ "Mục đích bình luận" của dashboard sẽ ghi "Chưa đủ dữ liệu"):

```powershell
python -m src.run
```

## 7. Lỗi hay gặp

| Lỗi | Nguyên nhân và cách sửa |
|---|---|
| `CUDA error: CUDA-capable device(s) is/are busy or unavailable` dù `torch.cuda.is_available()` là `True` | Driver NVIDIA cũ hơn bản CUDA của PyTorch (gặp ngày 05/12: driver 528, hỗ trợ CUDA 12.0, chạy PyTorch bản CUDA 12.6). Đặt `$env:CUDA_MODULE_LOADING = "LAZY"` trước khi chạy, hoặc cập nhật driver. Khi chạy `pytest`, lỗi này làm hỏng `test_bert_absa_da_dau_ra_offline`; cách sửa như trên |
| `ModuleNotFoundError: No module named 'torch'` (hay `transformers`, `pyvi`) | Chưa cài thư viện ở mục 2, hoặc chưa kích hoạt `.venv` |
| `Thiếu …\src\ingest\.env` khi chạy `--tu thu_thap` | Máy chưa có khóa API: tạo `.env` theo mục 1. Lệnh dừng trước khi gọi API |
| `ModuleNotFoundError: No module named 'apscheduler'` (hay `dotenv`, `requests`) khi chạy `--tu thu_thap` | `pip install -r src/ingest/requirements.txt` |
| Lỗi khi đọc tokenizer | `transformers` dưới bản 5: `pip install -U "transformers>=5"` |
| `Không thấy mô hình ABSA: thiếu …/metadata.json` | Sai đường dẫn `--absa-dir`, hoặc chưa giải nén đủ thư mục ở mục 3 |
| `--absa-dir chỉ dùng cho bước suy_luan…` | Đã chọn `--tu phan_tich` hay `--tu nap_db`: các bước đó không chạy mô hình, bỏ `--absa-dir` đi |
| Bước suy luận rất chậm | Đang chạy trên CPU. Kiểm `torch.cuda.is_available()`; không có GPU thì chạy qua đêm |
| Nạp DB dừng: "file sẽ ghi đè mention của phiên bản nhãn khác" | DB đang có mention của luật mốc: xem mục 5 |

## 8. Các tài liệu liên quan

| Tài liệu | Đọc khi |
|---|---|
| [Cài đặt môi trường](../0-chung/cai-dat.md) | Lần đầu dựng `.venv`, lấy dữ liệu |
| [Luồng xử lý](../0-chung/luong-xu-ly.md) mục 2 | Cần biết các bước của chuỗi theo lô và cách đặt lịch chạy mỗi ngày |
| [Hướng dẫn tầng 4](huong-dan.md) | Huấn luyện lại, chấm trên validation, chấm trên tập test |
| [Đặc tả suy luận](dac-ta-suy-luan.md) mục 9 | Luật chọn mệnh đề bằng chứng khi mô hình đọc cả bình luận |
| [Hướng dẫn tầng 5](../5-phan-tich/huong-dan.md) | Ý nghĩa aggregates, Q1–Q5, chế độ mọi máy |
| [Hướng dẫn tầng 6](../6-luu-tru/huong-dan.md), [tầng 7](../7-hien-thi/huong-dan.md) | Nạp DB, kiểm DB, dashboard |
