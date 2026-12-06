# Hướng dẫn tầng 4: huấn luyện, chấm điểm và suy luận mô hình ABSA

> Mục đích: Cách làm sạch nhãn LLM, huấn luyện các mô hình ABSA (`tfidf-lr`, `visobert`, `phobert`), chấm điểm kèm khoảng tin cậy theo cụm video, phân tích lỗi và chạy suy luận ra `aspect_mentions`; cập nhật lần cuối: 2026-11-27.

Đặc tả mô hình và quy tắc chống rò rỉ nằm ở [dac-ta.md](dac-ta.md). Quy tắc bước suy luận và chọn mệnh đề bằng chứng nằm ở [dac-ta-suy-luan.md](dac-ta-suy-luan.md). Mọi lệnh dưới đây đều chạy từ **thư mục gốc của repo** bằng Python 3.11.

## 1. Chuẩn bị môi trường

Cần Python 3.11 và GPU hỗ trợ CUDA (máy hiện có NVIDIA RTX 4060 8 GB chạy tốt cả `visobert` và `phobert` với mixed precision `bf16`).

```powershell
# Cài PyTorch có CUDA (ví dụ CUDA 12.6 trên Windows)
python -m pip install torch --index-url https://download.pytorch.org/whl/cu126

# Cài các thư viện cho tầng 4 và kiểm thử
python -m pip install transformers accelerate safetensors sentencepiece protobuf scikit-learn numpy scipy pyvi
python -m pip install -r src/analysis/requirements.txt -r src/serving/requirements.txt pytest
```

Cần `transformers` từ bản 5: tokenizer của mô hình đã lưu ghi theo định dạng của bản 5. Chỉ chạy suy luận thì không bắt buộc GPU, nhưng trên CPU chậm hơn nhiều.

## 2. Bước 1: làm sạch file nhãn LLM

Đặt file CSV nhãn LLM đã lọc bỏ video test vào `data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv` (hoặc truyền đường dẫn qua `--vao`), rồi chạy:

```powershell
python -m src.labeling.clean_llm
# Hoặc chỉ rõ đường dẫn file CSV của bạn:
python -m src.labeling.clean_llm --vao data/Du_lieu_da_loc_test.csv
```

Đầu ra ghi vào `data/labels/llm/lam_sach/` (ngoài git):
- `nhan_sach.jsonl`: nhãn đã chuẩn hóa của từng bình luận (dùng trực tiếp cho huấn luyện).
- `nhan_sach.csv`: bảng phẳng có sẵn 56 cột nhị phân `kc__<nhãn>__<thái_độ>` và 13 cột `md__<mục_đích>`.
- `bi_bo.csv`: các dòng lỗi không đọc được kèm lý do.
- `bao_cao.json`: thống kê số dòng giữ, bỏ, sửa tự động, cờ nghi vấn và SHA-256.

## 3. Bước 2: huấn luyện và so sánh mô hình

Script `src/models/absa/train.py` tự động:
1. Kiểm tra và loại bỏ mọi bình luận thuộc `test_video_ids` (nếu có `data/labels/split.json`).
2. Chia tập Train / Validation theo **cụm `video_id`** (mặc định 10% video vào Validation, phân tầng theo `may_video`) và loại khỏi Train mọi câu trùng nội dung với Validation.
3. Chấm luật từ khóa mốc `rule-v1.1` trên cùng tập Validation để đối chiếu.
4. Huấn luyện mô hình, tối ưu ngưỡng xác suất riêng cho từng nhãn trên Validation, và lưu mô hình kèm hồ sơ đầy đủ vào `artifacts/absa/`.

```powershell
# 1. Huấn luyện nhanh mô hình mốc TF-IDF + Hồi quy Logistic (~1–2 phút)
python -m src.models.absa.train --model tfidf-lr

# 2. Huấn luyện mô hình chính ViSoBERT đa đầu ra trên GPU (~8–12 phút cho 3 epoch trên RTX 4060)
python -m src.models.absa.train --model visobert --epochs 3 --batch-size 32

# 3. Huấn luyện PhoBERT đa đầu ra (tự động tách từ tiếng Việt bằng pyvi trước khi tokenize)
python -m src.models.absa.train --model phobert --epochs 3 --batch-size 32

# Hoặc chạy cả chuỗi (rule-v1.1 + tfidf-lr + visobert + phobert) trong một lệnh:
python -m src.models.absa.train --model all --epochs 3 --batch-size 64

# Dừng giữa chừng rồi chạy tiếp (tự lưu checkpoint_last.pt mỗi 500 bước và cuối mỗi epoch, bỏ qua mô hình đã xong):
python -m src.models.absa.train --model all --epochs 3 --batch-size 64 --resume --save-steps 500
```

Muốn chạy thử nhanh trên vài nghìn dòng để kiểm tra máy trước khi chạy thật, thêm `--limit 3000 --epochs 1`.

**Theo `split-2.0` (cách đã dùng cho mô hình chốt).** Đọc gói `train_valid.csv` (giải nén từ `data/labels/train_valid/train_valid.zip`): vòng `k` lấy phần `k` làm validation; bản chốt học trên cả 5 phần, ngưỡng là trung bình ngưỡng của các vòng đã chạy:

```powershell
python -m src.models.absa.train --input data/labels/train_valid/train_valid.csv --fold 1 --model all --epochs 3 --batch-size 64   # lặp lại với --fold 2..5
python -m src.models.absa.train --input data/labels/train_valid/train_valid.csv --full-train --model phobert --epochs 3 --batch-size 64
```

Kết quả ghi vào `artifacts/absa/fold_<k>/<mô hình>/` và `artifacts/absa/full_train/<mô hình>/`.

Mỗi mô hình lưu tại `artifacts/absa/<tên-mô-hình>/` gồm:
- `weights.pt` + `encoder_config/` + `tokenizer/` (với BERT) hoặc `model.joblib` (với TF-IDF + LR).
- `thresholds.json`: 56 ngưỡng xác suất tối ưu trên Validation và ngưỡng cổng `dien_thoai`.
- `metadata.json`: phiên bản mô hình, SHA-256 dữ liệu vào, SHA-256 trọng số, siêu tham số, lịch sử từng epoch.
- `val_eval.json`: bảng điểm chi tiết từng khía cạnh, từng thái độ, khoảng tin cậy 95% bootstrap theo video và phân tích lỗi (phủ định, mỉa mai/đùa, so sánh, reply).

Bảng tổng hợp đặt các mô hình cạnh `rule-v1.1` nằm ở `artifacts/absa/validation_comparison.json`.

## 4. Bước 3: chấm điểm

**Trên validation** (chọn epoch, ngưỡng, so các mô hình; nhãn LLM nên là số liệu minh họa): bộ chấm nằm ở `src/models/absa/val_metrics.py`. Trước khi gộp (27/11) file này là `src/models/evaluate.py` của nhánh `xhquan/absa-bert`:

```powershell
python -m src.models.absa.val_metrics `
  --data <file nhãn validation .jsonl> `
  --kem-luat-moc `
  --model-dirs artifacts/absa/fold_1/tfidf-lr artifacts/absa/fold_1/phobert `
  --output artifacts/absa/val_evaluation.json
```

**Trên tập test người gán** (mỗi mô hình chấm đúng một lần): dùng khung chấm chung `src/models/evaluate.py` (`eval-1.0`, [đặc tả mô hình](dac-ta.md) mục 5) trên file dự đoán của mô hình (`aspect_mentions.jsonl`, hay CSV có cột `kc__<nhãn>__<thái độ>`):

```powershell
python -m src.models.evaluate --gold data/labels/nhan_binh_luan.jsonl --pred <file dự đoán> --output data/danh_gia/absa-phobert-v1.0
```

Script xuất file dự đoán của BERT trên tập test chưa có trong repo (chờ bổ sung).

## 5. Bước 4: chạy suy luận ra `aspect_mentions` (contract v3)

Sau khi có file tiền xử lý tầng 2 (`data/processed/comments.jsonl`), chạy suy luận bằng mô hình đã huấn luyện:

```powershell
python -m src.models.run --absa-dir artifacts/absa/full_train/phobert
# hoặc chạy cả chuỗi (tiền xử lý → suy luận → phân tích) bằng mô hình này:
python -m src.run --absa-dir artifacts/absa/full_train/phobert
```

Từng bước từ cài đặt tới xem kết quả trên dashboard: [hướng dẫn chạy cả chuỗi bằng PhoBERT](huong-dan-chay-phobert.md).

Đầu ra `data/aspect_mentions.jsonl` tuân thủ đầy đủ `contracts/aspect-mention.schema.json` (v3) với `label_source = "model"`, xác suất `confidence` thật và `purposes`.
