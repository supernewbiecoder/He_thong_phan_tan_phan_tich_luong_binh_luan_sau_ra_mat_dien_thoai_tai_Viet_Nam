# Hướng dẫn tầng 4: huấn luyện, chấm điểm và suy luận mô hình ABSA

> Mục đích: Cách làm sạch nhãn LLM, huấn luyện các mô hình ABSA (`tfidf-lr`, `visobert`, `phobert`) theo `train_valid.zip` (`split-2.0`), chấm điểm trên tập test người gán bằng `src/models/evaluate.py` và chạy suy luận ra `aspect_mentions`; cập nhật lần cuối: 2026-12-05.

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

## 2. Bước 1: chuẩn bị dữ liệu train/validation (`split-2.0`)

Gói dữ liệu chính thức `data/labels/train_valid/train_valid.zip` có sẵn trong git (tạo bởi `python -m src.models.train_data --xuat`, đã bỏ trọn 270 video test của `data/labels/split.json` và gắn cột `phan` 1–5 cho 154.690 câu). Khi chạy `src.models.absa.train`, file `train_valid.csv` được tự động giải nén nếu chưa có.

Nếu cần tạo lại nhãn sạch từ file gộp gốc:

```powershell
python -m src.labeling.clean_llm
python -m src.models.train_data --xuat data/labels/train_valid
```

## 3. Bước 2: huấn luyện theo 5 vòng (`--fold 1..5`) và trọn bộ (`--full-train`)

Script `src/models/absa/train.py` đọc mặc định `data/labels/train_valid/train_valid.csv`:

```powershell
# 1. Huấn luyện và chọn tham số / ngưỡng theo từng phần validation 1..5
python -m src.models.absa.train --fold 1 --model all --epochs 3 --batch-size 64 --resume

# 2. Huấn luyện trọn bộ trên cả 5 phần (lấy ngưỡng trung bình từ các fold đã chạy)
python -m src.models.absa.train --full-train --model phobert --epochs 3 --batch-size 64 --resume
```

Muốn chạy thử nhanh trên vài nghìn dòng để kiểm tra máy trước khi chạy thật, thêm `--limit 3000 --epochs 1`.

Mỗi mô hình lưu tại `artifacts/absa/<tên-mô-hình>/` gồm:
- `weights.pt` + `encoder_config/` + `tokenizer/` (với BERT) hoặc `model.joblib` (với TF-IDF + LR).
- `thresholds.json`: 56 ngưỡng xác suất tối ưu trên Validation và ngưỡng cổng `dien_thoai`.
- `metadata.json`: phiên bản mô hình, SHA-256 dữ liệu vào, SHA-256 trọng số, siêu tham số, lịch sử từng epoch.
- `val_eval.json`: bảng điểm chi tiết từng khía cạnh, từng thái độ, khoảng tin cậy 95% bootstrap theo video và phân tích lỗi (phủ định, mỉa mai/đùa, so sánh, reply).

Bảng tổng hợp đặt các mô hình cạnh `rule-v1.1` nằm ở `artifacts/absa/validation_comparison.json`.

## 4. Bước 3: chấm điểm độc lập trên tập Test người gán (khi có)

Khi nhóm khóa tập test người gán (`nhan_binh_luan.jsonl` và `mau_gop.jsonl`), chạy suy luận bằng mô hình bản `full_train` rồi chấm một lần bằng khung chính thức `src/models/evaluate.py` (`eval-1.0`):

```powershell
# Suy luận bằng bản PhoBERT full-train (split-2.0) ra aspect_mentions
python -m src.models.run `
  --absa-dir artifacts/absa/full_train/phobert `
  --output data/aspect_mentions.phobert.jsonl

# Chấm trên tập test người gán kèm trọng số tầng và bootstrap phân tầng theo video
python -m src.models.evaluate `
  --gold data/labels/nhan_binh_luan.jsonl `
  --pred data/aspect_mentions.phobert.jsonl `
  --split data/labels/split.json `
  --mau data/labels/mau_gop.jsonl `
  --output data/danh_gia/absa-phobert-v1.0
```

## 5. Bước 4: chạy suy luận ra `aspect_mentions` (contract v3)

Sau khi có file tiền xử lý tầng 2 (`data/processed/comments.jsonl`), chạy suy luận bằng mô hình đã huấn luyện:

```powershell
python -m src.models.run --absa-dir artifacts/absa/full_train/phobert
```

Đầu ra `data/aspect_mentions.jsonl` tuân thủ đầy đủ `contracts/aspect-mention.schema.json` (v3) với `label_source = "model"`, xác suất `confidence` thật và `purposes`.
