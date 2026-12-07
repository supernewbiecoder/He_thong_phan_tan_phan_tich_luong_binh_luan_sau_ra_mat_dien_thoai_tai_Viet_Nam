# Cài đặt môi trường

> Mục đích: Từng bước dựng môi trường để chạy chuỗi xử lý, notebook và bộ test trên máy mình; dữ liệu nào có sẵn trong git, dữ liệu nào phải xin hay tạo lại; các lỗi hay gặp; cập nhật lần cuối: 2026-12-03.

Làm theo thứ tự. Lệnh viết cho **PowerShell trên Windows**, chạy từ gốc repo; dùng macOS hay Linux thì xem ghi chú ở từng bước. Chỉ người chạy crawler mới cần mục 4.

## 1. Python và môi trường ảo

Cần **Python 3.11**. Tạo môi trường ảo `.venv` ở gốc repo (đã có trong `.gitignore`, không bao giờ commit) rồi cài thư viện:

```powershell
python --version                                  # 3.11.x
python -m venv .venv
.venv\Scripts\Activate.ps1                        # macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt                   # chuỗi xử lý, notebook, test
pip install -r src/ingest/requirements.txt        # chỉ khi chạy crawler
```

- PowerShell báo "running scripts is disabled" khi kích hoạt thì chạy một lần `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, rồi kích hoạt lại.
- `confluent-kafka` (trong file của crawler) chỉ cần khi bật Kafka. Cài lỗi thì bỏ qua; crawler vẫn ghi file JSONL.

## 2. Kiểm cài đặt

```powershell
python -m pytest tests -q
```

Toàn bộ test dùng câu tự soạn, không cần dữ liệu thật. Mọi test qua là xong.

## 3. Dữ liệu

Dữ liệu chia ba loại: có sẵn trong git, tạo lại được bằng lệnh, và phải xin trưởng nhóm.

**Có sẵn trong git** (danh sách và lý do ở [AGENTS.md mục 3](../../AGENTS.md#3-dữ-liệu-và-bí-mật)):

| File | Là gì |
|---|---|
| `data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.zip` | Nhãn LLM đã gộp (184.040 dòng). Code tự giải nén ra `.csv` cạnh nó khi cần |
| `data/labels/phieu_toan_bo_labelled/gop.json` | Hồ sơ các lần gộp |
| `data/labels/train_valid/train_valid.zip` | **Gói cho nhóm mô hình**: nhãn sạch của phần học, cột `phan` từ 1 tới 5, không có câu nào của video test |
| `data/labels/split.json` | Video test và 5 phần học |
| `data/labels/llm/lam_sach/bao_cao.json`, `bi_bo.csv`, `phan_bo_do_phu.md`, `.json` | Báo cáo làm sạch nhãn, dòng bị bỏ, bảng phân bố và độ phủ |
| `data/labels/phieu_toan_bo/chia_viec.json` | Chia toàn bộ bình luận cho 11 người |

**Tạo lại bằng lệnh** (không cần dữ liệu thô):

```powershell
python -m src.labeling.clean_llm                                   # → data/labels/llm/lam_sach/nhan_sach.jsonl, nhan_sach.csv
python -m src.models.train_data                                    # kiểm nhãn sạch khớp split.json, in số câu từng phần
```

So SHA-256 của `nhan_sach.jsonl` với `bao_cao.json` (`725571ba…660f` ở bản 03/12). Muốn giải nén tay file nhãn gộp: `python -m src.io_utils giai-nen data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv`.

**Phải xin trưởng nhóm** (không bao giờ vào git, vì quá lớn hay có tên người viết):

```text
src/ingest/data/raw/comments.jsonl    bình luận thô bản v4 (bắt buộc nếu chạy lại từ đầu)
src/ingest/data/raw/videos.jsonl      tên video, kênh, ngày đăng
src/ingest/data/models.json           danh mục máy và cửa sổ thời gian
data/processed/comments.jsonl         file tiền xử lý chung (hay tự tạo: python -m src.run --den suy_luan)
```

Kiểm đúng bản: số dòng và SHA-256 phải khớp [đặc tả thu thập mục 7](../1-thu-thap/dac-ta.md#7-phiên-bản-dữ-liệu) và [đặc tả tầng 2 mục 6](../2-tien-xu-ly/dac-ta.md#6-phiên-bản). `state.db` của crawler có mã kênh và tên thật người bình luận: **không gửi tiếp cho ai, không đưa lên mạng**.

**Gộp thêm nhãn LLM mới** (người giữ file gộp): gộp vào `toan_bo_merged_labelled_train.csv`, ghi hồ sơ vào `gop.json`, chạy `python -m src.io_utils nen data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv` để cập nhật bản zip, rồi chạy lại `clean_llm`, `python -m src.models.split`, `python -m src.models.train_data --xuat data/labels/train_valid` và `python -m src.labeling.label_coverage`. Commit bản zip và các file kết quả, không commit `.csv`.

## 4. File bí mật `.env` (chỉ người chạy crawler)

```powershell
Copy-Item src/ingest/.env.example src/ingest/.env
```

Mở `src/ingest/.env` và điền:
- `YOUTUBE_API_KEY`: khóa YouTube Data API v3 của mình;
- `AUTHOR_SALT`: **xin trưởng nhóm**. Cả nhóm dùng chung một giá trị; sai thì `author_hash` không gộp được với dữ liệu cũ;
- `CRAWLER_WORKER`: `p1` hay `p2`, xem [hướng dẫn thu thập mục 9](../1-thu-thap/huong-dan.md#9-chia-việc-cho-hai-máy).

Không dán nội dung file này vào chat, issue hay PR. Kiểm crawler: `cd src/ingest; python -m crawler.main status; cd ../..`.

## 5. Lỗi hay gặp

| Hiện tượng | Cách sửa |
|---|---|
| `UnicodeEncodeError: 'charmap' codec…` khi chạy lệnh trong terminal Windows | Chạy `$env:PYTHONIOENCODING="utf-8"` trong cửa sổ đó rồi chạy lại |
| `ModuleNotFoundError: src` | Phải chạy từ gốc repo, bằng `python -m src.<…>` |
| `ModuleNotFoundError: crawler` | Phải `cd src/ingest` trước, rồi `python -m crawler.main …` |
| `ModuleNotFoundError: jsonschema` (hay `scipy`, `fastapi`…) | Chưa kích hoạt `.venv`, hay chưa `pip install -r requirements.txt` |
| `… khác nội dung trong … .zip` khi chạy `clean_llm` hay `train_data` | File `.csv` đã giải nén khác bản zip trong git. Vừa `git pull` thì xóa file `.csv` rồi chạy lại; vừa gộp thêm nhãn thì nén lại (mục 3) |
| Sơ đồ Mermaid không hiện trong Markdown preview của VS Code | `Ctrl+Shift+P` → **Markdown: Refresh Preview**; trên GitHub thì tải lại trang |
