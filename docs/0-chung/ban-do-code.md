# Bản đồ code: file nào để làm gì

> Mục đích: Giải thích từng thư mục và file code để làm gì, đọc gì, ghi gì; dữ liệu nào nằm trong git, dữ liệu nào nằm ngoài; muốn sửa một thứ thì sửa ở đâu; cập nhật lần cuối: 2026-11-28.

Code chia theo các bước dữ liệu đi qua, mỗi bước một thư mục trong `src/`, đánh số giống thư mục tài liệu trong `docs/`. Đọc mục 1 để thấy bức tranh chung, mục 3 để tra một file cụ thể, mục 5 khi cần sửa một thứ mà không biết sửa ở đâu. Tài liệu có mục lục riêng ở [docs/README.md](../README.md).

Mọi lệnh chạy từ **gốc repo** bằng `python -m <module>`, trừ crawler (chạy từ `src/ingest`).

## 1. Dữ liệu đi qua những thư mục nào

| Tầng | Làm gì | Code | Đọc | Ghi | Trạng thái (25/11) |
|---|---|---|---|---|---|
| 1. Thu thập | Tìm video trên các kênh trong config, cào bình luận | `src/ingest/` | YouTube API, `config/pipeline.yaml` | `src/ingest/data/raw/` | Chạy được; dữ liệu v4 |
| 2. Tiền xử lý | Làm sạch, chuẩn hóa, tách mệnh đề, gắn cờ tiếng Việt và spam | `src/processing/` | file thô | `data/processed/comments.jsonl` | `processing-2.0`, đã chạy trên v4 (23/11) |
| 3. Gán nhãn | Bộ nhãn chốt dạng code; làm sạch nhãn LLM; lấy mẫu và xuất phiếu người gán; kiểm, gộp phiếu, đo đồng thuận | `src/labeling/` | nhãn LLM gộp, file tầng 2, phiếu | `data/labels/` | Nhãn LLM đã làm sạch; phiếu tập test đã xuất, chưa ai gán |
| 4. Mô hình, suy luận | Chia video train/test; ghép train/valid; chấm trên tập test người gán; mô hình ABSA (TF-IDF, BERT); suy luận theo cả bình luận → `aspect_mentions` | `src/models/` | file tầng 2, nhãn sạch, nhãn người | `data/labels/split.json`, `train_valid.zip`, `data/danh_gia/`, `artifacts/absa/`, `data/aspect_mentions.jsonl` | Suy luận mặc định bằng luật mốc `rule-v1.1`; chạy được bằng mô hình ABSA đã lưu (`--absa-dir`); chưa chốt mô hình |
| 5. Phân tích | Đếm khen chê, khoảng tin cậy, kiểm định Q1–Q5; khai thác thêm từ dữ liệu (like, chuỗi trả lời, người viết, giá, cụm lời chê) | `src/analysis/` | `aspect_mentions`, file tầng 2 | `data/aggregates/`, `data/kham_pha/` | Q1–Q5 chạy cho bộ S23 Ultra đã chốt 28/11 (quyết định 5), kiểm định là kết quả sơ bộ; khai thác thêm đã chạy trên v4 (28/11, số liệu minh họa) |
| 6. Lưu trữ | MongoDB 9 collection, nạp đầu ra chuỗi | `src/storage/` | đầu ra tầng 2, 4, 5 | MongoDB | Theo contract v3 |
| 7. Hiển thị | API chỉ đọc và dashboard 6 tab (tab đầu trả lời câu hỏi Q1–Q6, tab cuối khai thác thêm) | `src/serving/` | MongoDB | trang web | Chạy được; số dựa trên nhãn mô hình là số liệu minh họa |

Cả chuỗi tầng 2 → 4 → 5 (và tầng 6 khi gọi rõ) chạy bằng `python -m src.run` ([luồng xử lý](luong-xu-ly.md#2-giai-đoạn-1-theo-lô)).

## 2. File không phải code nhưng code đọc trực tiếp

Sửa các file này là đổi hành vi của code.

| File | Chứa gì | Ai đọc |
|---|---|---|
| `config/pipeline.yaml` | Danh mục 139 máy (mã, tên gọi, `launch_date`, đối thủ), 50 kênh, cửa sổ thời gian, hạn mức API | Crawler; bước suy luận (nhận tên máy, tính `days_since_launch`); phân tích; phiếu gán nhãn |
| `config/analysis.yaml` | Bộ 4 máy, cửa sổ, phiên bản nhãn cần phân tích | `src/analysis/` |
| `contracts/*.schema.json` | Định dạng bắt buộc của một bình luận thô (`comment-event` v3) và một nhận xét (`aspect-mention` v3, nhãn lấy từ `src/labeling/final_labels.py`); `aspect-mention.example.json` là ví dụ | Crawler (`crawler/schema.py` phải khớp), phân tích, DB, test |
| `src/ingest/.env` (tự tạo từ `.env.example`, không commit) | Khóa API YouTube, salt băm tác giả, địa chỉ Kafka, tên máy crawl | Crawler |
| `requirements.txt`, `src/ingest/requirements.txt` | Thư viện của chuỗi xử lý, notebook, test; thư viện riêng của crawler | `pip install -r` ([cài đặt](cai-dat.md)) |

## 3. Từng thư mục

### `src/`: dùng chung

| File | Để làm gì |
|---|---|
| `run.py` | Lệnh chạy cả chuỗi theo lô: tùy chọn một lượt crawler (`--tu thu_thap`), tầng 2 → suy luận → aggregates và Q1–Q5 → khai thác thêm (bước `kham_pha`, bước cuối của lệnh mặc định), tùy chọn nạp MongoDB (`--tu`, `--den`); `--absa-dir` suy luận bằng mô hình ABSA đã lưu |
| `io_utils.py` | Hàm đọc, ghi file dùng chung: gốc repo (`GOC`), SHA-256, đọc và ghi CSV có BOM qua file tạm, ghi zip chạy lại ra cùng byte, nén và giải nén file dữ liệu để trong git dạng zip (`nen`, `giai_nen`). Lệnh: `python -m src.io_utils nen|giai-nen <file.csv>` |

### `src/ingest/`: tầng 1, crawler YouTube

Chạy từ `src/ingest/` bằng `python -m crawler.main <lệnh>`. [Đặc tả](../1-thu-thap/dac-ta.md), [hướng dẫn](../1-thu-thap/huong-dan.md).

| File | Để làm gì |
|---|---|
| `crawler/main.py` | Cửa vào: `discover`, `crawl`, `run` (theo lịch), `status`, `models`, `snapshot-videos`, `replay`, `dedupe`, `relabel`, `repair-missing`, các lệnh `*-authors`, `worker-init`, `resolve-names`, `find-channels` |
| `crawler/discover.py` | Quét danh sách video của từng kênh (không dùng tìm kiếm), giữ video có tiêu đề chứa tên máy và đăng trong khoảng cho phép; đoán `video_type` |
| `crawler/models.py` | Đọc danh mục máy từ config: tên gọi, `launch_date`, cửa sổ thời gian; ghi `data/models.json` |
| `crawler/crawl.py` | Cào bình luận từng video, dừng và tiếp tục được, chỉ giữ bình luận trong cửa sổ, băm tác giả thành `author_hash` |
| `crawler/youtube.py`, `crawler/quota.py` | Gọi YouTube Data API, thử lại khi lỗi; đếm hạn mức trước mỗi lần gọi |
| `crawler/store.py`, `crawler/sinks.py`, `crawler/lock.py` | `state.db` (kênh, video, bình luận đã thấy, tài khoản, hạn mức); ghi JSONL và Kafka; không cho hai tiến trình cùng ghi |
| `crawler/schema.py` | Danh sách trường của bình luận, video và `SCHEMA_VERSION` |
| `crawler/config.py`, `crawler/timeutil.py` | Đọc config và `.env`; thời gian, bỏ dấu khi so tiêu đề |
| `crawler/authors.py` | 6 trường `author_*`: tra kênh người viết, ngày tạo kênh, số video, số người đăng ký |
| `crawler/replay.py` | Phát lại bình luận đã lưu vào Kafka theo đúng thứ tự thời gian (streaming, tùy chọn) |
| `crawler/dedupe.py`, `relabel.py`, `repair_labels.py`, `repair_missing.py` | Dọn dữ liệu đã cào: bỏ trùng; đổi nhãn máy cũ; gắn lại nhãn máy sau khi đổi config; cào lại bình luận "mồ côi" |
| `check_data.py` | Kiểm nhanh dữ liệu vừa cào: dòng hỏng, trùng, sai schema, ngoài cửa sổ, phân bố theo máy |
| `docker-compose.dev.yml` | Kafka một node và MongoDB để thử trên máy |

### `src/processing/`: tầng 2, tiền xử lý

[Đặc tả](../2-tien-xu-ly/dac-ta.md), [hướng dẫn](../2-tien-xu-ly/huong-dan.md). Lệnh: `python -m src.processing.run`.

| File | Để làm gì | Đặc tả |
|---|---|---|
| `__init__.py` | Gom hàm dùng chung (`lam_sach`, `chuan_hoa`, `tach_menh_de`, `gan_co`…) và giữ `PIPELINE_VERSION` | `dac-ta.md` mục 6 |
| `clean.py` | 2.1 làm sạch kỹ thuật B1–B7 → `text_clean` | `dac-ta-lam-sach.md` |
| `normalize.py` | 2.2 chuẩn hóa N1–N7 → `text_norm`; tách emoji | `dac-ta-chuan-hoa.md` |
| `clauses.py` | 2.3 tách mệnh đề → `clauses` | `dac-ta-tach-menh-de.md` |
| `flags.py` | 2.4 gắn cờ → `is_vietnamese`, `is_spam`, `spam_reasons` | `dac-ta-gan-co.md` |
| `resources/abbreviations.tsv` | Từ điển 64 từ viết tắt; đầu file ghi các mục cố ý chưa đưa vào | `dac-ta-chuan-hoa.md` mục 6 |
| `run.py` | Chạy cả file thô, ghi `data/processed/comments.jsonl` và manifest | `dac-ta.md` mục 2 |

### `src/labeling/`: tầng 3, gán nhãn

[Đặc tả gán nhãn](../3-gan-nhan/dac-ta.md), [đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md). Lệnh: `python -m src.labeling.<tên>`. Thứ tự dùng: `clean_llm` → `label_coverage` → (`src.models.split`) → `human_sample` → người gán điền phiếu → `check_sheet gop`.

| File | Để làm gì |
|---|---|
| `final_labels.py` | **Bộ nhãn chốt dạng hằng**: 11 khía cạnh, nhãn ngoài khía cạnh, thái độ, mục đích, chữ viết tắt trên phiếu. Nguồn duy nhất cho contract v3, luật mốc, phân tích, DB, dashboard, phiếu |
| `clean_llm.py` | Làm sạch file nhãn LLM đã gộp (tự giải nén bản zip trong git): bỏ dòng hỏng, sửa chỗ chắc chắn, kiểm bằng bộ kiểm phiếu, giữ khen chê của dòng chỉ sai phần máy, gắn cờ nghi vấn; ghi `data/labels/llm/lam_sach/` (`nhan_sach.jsonl`, bảng phẳng `nhan_sach.csv`, `bi_bo.csv`, `bao_cao.json`) |
| `label_coverage.py` | Bảng phân bố nhãn, lệch nhãn và độ phủ của nhãn LLM so với cả kho; ghi `phan_bo_do_phu.md`, `.json` ([cách tính](../3-gan-nhan/huong-dan-bang-phan-bo.md)) |
| `human_sample.py` | Mẫu người gán: khoảng 1.000 câu của video test theo 23 tầng, mỗi video tối đa 15 câu, trọng số theo tầng; đợt hiệu chỉnh 50 câu; mỗi câu giao cho hai người; xuất phiếu trống. Không ghi đè phiếu đã có người điền |
| `check_sheet.py` | `kiem`: kiểm phiếu theo luật tự kiểm của hướng dẫn gán. `gop`: gộp phiếu thành nhãn chuẩn, ghi ca lệch vào sổ phân xử, tính đồng thuận |
| `human_mentions.py` | Nhãn người cấp bình luận (phiếu đã khớp hay đã phân xử) thành `aspect_mentions` contract v3, `label_source = "human"`, để nạp DB và xem trên dashboard; cờ `--doan-may-video` (cách đoán máy của quyết định 2, chốt 28/11). Lệnh: `python -m src.labeling.human_mentions --phieu … --comments … --output …` |
| `sheet.py` | Hàm xuất phiếu dùng chung (cột phiếu, che tên, Excel có danh sách thả xuống, danh sách nhãn, danh mục máy); còn giữ cách lấy mẫu A cũ cho tới khi Công việc 11 sửa `estimate.py` và mô hình spam |
| `full_sheets.py` | Chia toàn bộ bình luận có chữ cho 11 người theo video, xuất mỗi người một phiếu Excel (để LLM gán), kèm `chia_viec.json` |
| `estimate.py`, `weighted_metrics.py` | Ước lượng tỉ lệ spam, không phải tiếng Việt… kèm khoảng tin cậy; precision, recall có trọng số tầng, bootstrap theo video, McNemar. `estimate.py --gemini` so luật với nhãn Gemini (số liệu minh họa); nhãn người ưu tiên mẫu gộp (`mau_gop.jsonl`), fallback mẫu A (`mau_a.jsonl`), chọn tường minh bằng `--mau` |
| `gemini_labels.py` | Đọc file nhãn Gemini dạng phiếu, lấy nhãn spam (`quang_cao`) và không phải tiếng Việt, bỏ dòng lỗi (Công việc 11) |
| `light_clean.py` | Làm sạch nhẹ chữ hiện trên phiếu; che tên `@…`, `+Tên Họ` |
| `stats.py` | Công thức thống kê: khoảng Wilson, kappa, đồng ý dương, bootstrap theo cụm video, cỡ mẫu |
| `sample.py` | Tên cũ, chỉ để các nhánh mở trước 25/11 còn import được; code mới dùng `src/io_utils.py` |

Code khám phá nhãn (16–20/11: lấy mẫu chia lô, HAC, mã hóa mở, lô K, B7, B8) đã gỡ ngày 25/11 vì bộ nhãn đã chốt; bản đầy đủ ở commit `e6f8215` và nhánh `kham-pha-nhan`. Câu chuyện của giai đoạn đó ở [báo cáo thí nghiệm mục 4](bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611).

### `src/models/`: tầng 4, mô hình và suy luận

[Đặc tả mô hình](../4-mo-hinh/dac-ta.md), [đặc tả suy luận](../4-mo-hinh/dac-ta-suy-luan.md), [đặc tả spam](../4-mo-hinh/dac-ta-spam.md).

| File | Để làm gì |
|---|---|
| `split.py` | Công việc 7 (`split-2.0`): chọn video test trong các video có nhãn LLM phủ từ 95%, cân đời máy theo kho và nguồn gán; chia phần còn lại thành 5 phần, cân nhãn hiếm; ghi `data/labels/split.json`. Chạy lại thì giữ video test và phần cũ, chỉ xếp video mới |
| `train_data.py` | Ghép train và validation: bỏ trọn video test, gắn số phần 1–5 (`doc_phan_hoc`, `chia_vong`); `--xuat` ghi `data/labels/train_valid/train_valid.zip` cho nhóm mô hình |
| `evaluate.py` | Khung chấm chung (Công việc 7, `eval-1.0`): chấm một file dự đoán (luật mốc, nhãn LLM, TF-IDF, BERT) trên nhãn người của tập test; dừng khi có bình luận ngoài video test của `split.json`; precision, recall, F1 từng nhãn chiều 2 và từng thái độ, macro, micro, có và không có trọng số tầng, khoảng tin cậy rút lại theo video, ma trận nhầm lẫn theo máy × nhãn; ghi `data/danh_gia/<phiên bản>/` |
| `run.py` | Bước suy luận theo cả bình luận: đọc file tầng 2, ghi `data/aspect_mentions.jsonl` (contract v3), file bình luận cho phân tích và manifest; giữ `MODEL_VERSION` (hiện `rule-v1.1`). `--absa-dir <thư mục>`: suy luận bằng mô hình ABSA đã lưu (`suy_luan_lo_mo_hinh`), ghi `label_source = "model"`, `confidence` và phiên bản của mô hình |
| `aspect/keywords.py` | Từ khóa 11 khía cạnh cho luật mốc; dùng chung với notebook `3_aspect_keywords` |
| `sentiment/rules.py` | Luật mốc khen, chê, không đánh giá: cụm khen chê, phủ định, câu hỏi |
| `target_model.py` | Nhận tên máy theo danh mục, xác định máy được nhắc cho từng nhận xét, tính `days_since_launch`; mẫu nhận tên hãng và tên máy có số đời (`HANG`, `MAY_CU_THE`) cho chiều 6 |
| `owner_defect.py` | Luật mốc "đã dùng máy" (`is_owner`) cho Q5 |
| `spam/model.py`, `spam/train.py` | Công việc 11: mô hình ML phát hiện spam học trên nhãn Gemini của video train (`--gemini`), chọn bằng cross-validation chia nhóm theo video, chấm một lần trên nhãn người (mẫu gộp hoặc mẫu A, `--mau`) thuộc video test; ghi `data/labels/spam_ml_eval.json`, model ở `artifacts/spam/`. Dừng nếu dưới 20 spam Gemini trong video train; dưới 20 spam người trong video test thì không so với luật ([đặc tả](../4-mo-hinh/dac-ta-spam.md) mục 2) |
| `external_absa.py` | Công việc 5: chuẩn hóa UIT-ViSD4SA về bộ nhãn chốt (thí nghiệm phụ) |
| `absa/dataset.py` | Ghép 5 phần học dùng chung (`split-2.0`) qua `train_data.doc_phan_hoc`, gắn `text_clean`/`text_norm`/`parent_text` tầng 2 và cờ `la_minigame`, `la_quang_cao`; cung cấp `loc_trung_vong` khử trùng từng vòng (không lưu PII) |
| `absa/tfidf.py` | Mô hình mốc ABSA TF-IDF + 56 bộ hồi quy logistic (+ chiều 1 `dien_thoai` & `quang_cao`), chạy 5 vòng CV trên `phan_hoc`, chọn `C`, xử lý nhãn hiếm/minigame, tối ưu 56 ngưỡng, xuất `confidence ∈ [0, 1]`, train bản chốt trên cả 5 phần (`ABSA_TFIDF_VERSION` ở `absa/__init__.py`) |
| `absa/evaluate_val.py`, `absa/make_figures.py`, `absa/predict_cli.py`, `absa/predict_test.py` | Đánh giá OOF 5 vòng (14 khía cạnh, 4 thái độ, ma trận 4×4, 95% CI bootstrap theo video, calibration `confidence`, so với `rule-v1.1`, learning curve, `val_errors.csv`), sinh 4 biểu đồ vào `docs/4-mo-hinh/hinh-absa-tfidf/`, CLI thử tay bình luận, và xuất dự đoán tập test cho `evaluate.py`. [Báo cáo](../4-mo-hinh/bao-cao-absa-tfidf.md) |
| `absa/__init__.py` | Hằng dùng chung của gói: 56 cặp (nhãn chiều 2, thái độ) `KC_PAIRS`, chỉ số nhãn, backbone BERT, `ABSA_PIPELINE_VERSION` (`absa-1.0`), `ABSA_TFIDF_VERSION` (`absa-tfidf-2.0`) |
| `absa/data.py` | Mô hình đa đầu ra (`absa-1.0`): đọc `train_valid.csv` hay `nhan_sach.jsonl`, chặn video test, chia vòng theo cột `phan`, khử câu trùng, mã hóa 56 đầu ra và đầu ra phụ, tách từ `pyvi` cho PhoBERT |
| `absa/baselines.py` | Bộ bọc `rule-v1.1` cấp bình luận, mô hình `tfidf-lr` đa đầu ra, tối ưu ngưỡng trên validation |
| `absa/bert_model.py`, `absa/train.py` | BERT tiếng Việt đa đầu ra (`vinai/phobert-base-v2` kèm `pyvi`, `uitnlp/visobert`): huấn luyện mixed-precision, `--fold`, `--full-train` (ngưỡng là trung bình các vòng), lưu và nạp `artifacts/absa/`; bộ suy luận `BoSuyLuanBertABSA` cho `run.py --absa-dir` |
| `absa/val_metrics.py` | Bộ chấm validation của `absa/train.py` (điểm từng nhãn, thái độ, bootstrap theo video, ví dụ sai); chuyển từ `evaluate.py` của nhánh `xhquan/absa-bert` khi gộp (27/11). Không dùng để chấm tập test |

Mô hình ABSA (Công việc 8, 9) có hai bộ code trong `src/models/absa/`, gộp ngày 27/11: mô hình mốc TF-IDF + hồi quy logistic (`absa-tfidf-2.0`, nhánh `kien/absa-tfidf`) và mô hình đa đầu ra (`absa-1.0`: `tfidf-lr`, `visobert`, `phobert`, nhánh `xhquan/absa-bert`). Chạy BERT cần cài thêm `torch`, `transformers` (từ bản 5) và `pyvi` ([hướng dẫn](../4-mo-hinh/huong-dan.md)).

### `src/analysis/`: tầng 5, aggregates và Q1–Q5

[Hướng dẫn](../5-phan-tich/huong-dan.md). Lệnh: `python -m src.analysis.build_aggregates` (thêm `--demo` để chạy bằng dữ liệu mẫu trong `tests/fixtures/`; thêm `--all-models --model-version …` để chỉ đếm mọi máy, không tính Q1–Q5). Khai thác thêm: bước `kham_pha` của `python -m src.run`, hay chạy riêng `python -m src.analysis.explore_run`; vẽ hình cho báo cáo bằng `python -m src.analysis.explore_figures` ([đặc tả](../5-phan-tich/dac-ta-kham-pha.md), [báo cáo](../5-phan-tich/bao-cao-kham-pha.md)).

| File | Để làm gì |
|---|---|
| `validation.py`, `validate_inputs.py` | Kiểm từng nhận xét theo contract v3 và đối chiếu với bình luận nguồn; lệnh chẩn đoán đầu vào. `AllModelsConfig`: phạm vi mọi máy có ngày ra mắt, không có máy X |
| `aggregation.py` | Đếm theo máy × khía cạnh × tuần × video × nguồn × phiên bản (`n_pos`, `n_neg`, `n_neu`, `n_cmp`) |
| `questions.py` | Q1–Q5: tỉ lệ, khoảng tin cậy bootstrap theo cụm video, kiểm định, hiệu chỉnh Holm, điều kiện được kết luận |
| `build_aggregates.py` | Chạy cả luồng, ghi `aggregates.jsonl`, `business_questions.json`, `aggregation_manifest.json`. `--all-models`: chỉ đếm mọi máy, ghi `data/aggregates/all_models/` (không có `business_questions.json`) |
| `explore_metadata.py` | Khai thác thêm, số đếm trực tiếp: hãng của máy, bình luận hợp lệ, mức tập trung người viết và video, khán giả chung (Jaccard, chỉ video một máy), tuổi tài khoản, kênh của người viết, nhịp thời gian, chủ kênh trả lời, độ phủ reply |
| `explore_opinions.py` | Khai thác thêm, số dựa trên nhãn: độ đủ dữ liệu theo ngưỡng Q1–Q5, Net bốn cách đếm, like theo nhãn, phản bác trong chuỗi trả lời, mục đích và độ nâng, người đã dùng so với người còn lại |
| `explore_text.py` | Khai thác thêm, luật trên chữ và gom cụm: giá được nhắc, lên đời, máy được nhắc cùng nhau, cụm lời chê (TF-IDF + NMF), emoji |
| `explore_run.py` | Chạy cả phần khai thác thêm (`explore-1.0`), ghi `data/kham_pha/kham_pha.json` (chỉ số tổng hợp), `mau_duyet.json` (`comment_id` để duyệt tay), manifest |
| `explore_figures.py` | Vẽ 8 hình từ `kham_pha.json` vào `docs/5-phan-tich/hinh-kham-pha/` |

### `src/storage/`: tầng 6, MongoDB

[Đặc tả](../6-luu-tru/dac-ta.md), [hướng dẫn](../6-luu-tru/huong-dan.md).

| File | Để làm gì |
|---|---|
| `init_db.py` | Tạo 9 collection, validator, index theo contract v3 |
| `load_db.py` | Nạp danh mục máy, bình luận tầng 2 (bỏ `author_name`), nhận xét, aggregates, kết quả Q1–Q5, kết quả khai thác thêm (`--explore`, từ chối file có chữ bình luận hay định danh; đọc kèm giờ tính ở manifest khi SHA-256 khớp); upsert theo khóa. Gọi qua `python -m src.run --den nap_db` |
| `verify_db.py` | Kiểm một DB đã nạp: đủ collection (`explore_results` được phép trống), index, nhận xét đúng contract, aggregates chỉ có số đếm |
| `load_xlsx.py` | Nạp bình luận từ file Excel cùng cột với raw: đổi giờ Việt Nam về UTC, bỏ `author_name`, chạy tầng 2, ghi `data/processed/tu_excel/`, rồi nạp `comments`. Lệnh: `python -m src.storage.load_xlsx <file.xlsx>` |

### `src/serving/`: tầng 7, API và dashboard

[Hướng dẫn](../7-hien-thi/huong-dan.md). Lệnh: `python -m src.serving.api.app --port 8000`, sau khi nạp DB.

| File | Để làm gì |
|---|---|
| `api/app.py` | Ứng dụng FastAPI: endpoint của 6 tab, đo độ trễ, phục vụ trang dashboard |
| `api/store.py` | Đọc MongoDB, dựng dữ liệu từng tab, đối chiếu với kết quả phân tích; tab khai thác thêm trả nguyên số của `explore_results` |
| `api/questions.py` | Mô tả cố định Q1–Q6 cho tab trả lời câu hỏi: đo bằng gì, nguồn, điều kiện, đánh giá khả thi (đề xuất) |
| `api/metrics.py`, `api/settings.py` | Công thức duy nhất cho % khen, % chê, Net; biến môi trường, tên khía cạnh và nhãn, tên mục đích, ngưỡng "ít dữ liệu" |
| `dashboard/` | `index.html`, `app.js` (khung trang, 5 tab đầu, hàm vẽ dùng chung), `explore.js` (tab khai thác thêm: giờ tính, chip "ít dữ liệu", dòng "Chưa đủ dữ liệu" kèm ngưỡng), `styles.css`; không dùng thư viện ngoài |

### `notebooks/`

Notebook không ghi file nào. Trước khi commit, xóa output (*Clear All Outputs*) vì output có chữ bình luận thật. Riêng `3_eda_labeled_data` giữ output để đọc được trên GitHub (file nhãn nó đọc không có cột nào về người viết).

| File | Để làm gì |
|---|---|
| `helpers.py` | Hàm dùng chung: tìm gốc repo, đọc JSONL và manifest, đọc bộ máy từ `config/analysis.yaml`, in bảng trước → sau |
| `1_raw_audit.ipynb` | Tầng 1: kiểm cấu trúc dữ liệu thô (Level 0), theo máy, kênh, loại video, reply, like |
| `2_1_clean.ipynb`, `2_2_normalize.ipynb`, `2_3_clauses.ipynb` | Tầng 2: từng bước làm sạch, chuẩn hóa, tách mệnh đề, trước → sau; tự kiểm file khớp code |
| `3_eda_labeled_data.ipynb` | Tầng 3: EDA nhãn LLM (nguồn nhãn, lỗi, nhất quán, độ dài, phân bố, nhãn theo video). Đọc file nhãn gộp (tự giải nén bản zip); chạy được trên Colab |
| `3_aspect_keywords.ipynb` | Khía cạnh theo từ khóa của luật mốc |

### `tests/`

Chạy hết: `python -m pytest tests -q` (583 test, khoảng 2–3 phút). Mọi test dùng câu tự soạn, không dùng dữ liệu thật.

| File | Kiểm tra gì |
|---|---|
| `test_io_utils.py` | SHA-256, CSV có BOM, zip cùng byte, nén và giải nén, báo lỗi khi CSV khác zip, làm sạch nhãn đọc được bản zip |
| `test_processing.py`, `test_processing_clauses.py`, `test_processing_flags.py` | Tầng 2: làm sạch, chuẩn hóa, từ điển, emoji, lệnh chạy; tách mệnh đề; gắn cờ |
| `test_labeling.py` | Làm sạch nhẹ, che tên, công thức thống kê, nhận phiếu đã có người điền |
| `test_labeling_sheet.py` | Bộ nhãn chốt khớp contract v3; phiếu, kiểm và gộp phiếu, ước lượng; mô hình spam từ chối khi thiếu nhãn |
| `test_labeling_clean_llm.py` | Làm sạch nhãn LLM: sửa chỗ chắc chắn, kiểm lại sau khi bỏ phần máy, lý do bỏ dòng, cờ nghi vấn, chạy lại ra cùng kết quả |
| `test_labeling_human_mentions.py` | Nhãn người thành mention: đúng contract v3, máy theo `@mã` và `ten_may`, cờ đoán máy của video, so sánh, chọn mệnh đề bằng chứng, bỏ spam và câu không phải tiếng Việt, dừng khi hai người gán lệch |
| `test_labeling_label_coverage.py` | Bảng phân bố và độ phủ: đếm theo câu, mức đủ để train, lệch theo nguồn, hệ số đại diện, file ra không có chữ bình luận |
| `test_labeling_human_sample.py` | Mẫu người gán: thứ tự tầng, trọng số, tối đa 15 câu mỗi video, hai người mỗi câu, phiếu không lộ nhãn LLM, chạy lại ra cùng mẫu |
| `test_labeling_full_sheets.py` | Phiếu toàn bộ dữ liệu: mỗi video một phiếu, chia đều, che tên, không ghi đè |
| `test_models_split.py` | `split-2.0`: chỉ chọn video gán đủ, test và 5 phần tách rời, cân đời máy, chạy lại ra file giống hệt, không tự thay bản cũ |
| `test_models_train_data.py` | Ghép train và validation: bỏ video test, mỗi vòng valid là một phần, báo lỗi khi lệch SHA-256, gói zip đúng, đọc được file gộp dạng zip |
| `test_models_evaluate.py` | Khung chấm: F1 khớp tính tay (có và không trọng số), thái độ chỉ trên cặp cả hai bên có, ba dạng file dự đoán ra cùng điểm, chặn rò rỉ video, nhãn không phải người, `split.json` khác phiên bản |
| `test_models_absa_dataset.py`, `test_models_absa_tfidf.py`, `test_models_absa_eval.py` | Mô hình mốc ABSA TF-IDF + LR (`split-2.0`): ghép 5 phần & khử trùng từng vòng, giới hạn minigame, `rare_balanced` + `quang_cao`, dự đoán `confidence ∈ [0, 1]`, lưu/nạp `model.joblib`, đánh giá OOF & bootstrap CI (dữ liệu tự soạn) |
| `test_models_absa.py` | Mô hình đa đầu ra (`absa-1.0`): chống rò rỉ video test và câu trùng, bộ chấm validation, `tfidf-lr`, BERT đa đầu ra chạy offline, suy luận `--absa-dir` khớp contract v3 |
| `test_models_run.py`, `test_models_external_absa.py` | Bước suy luận: từng luật mốc, quy tắc gộp, đúng contract v3, chạy thông tới aggregates; chuẩn hóa UIT-ViSD4SA |
| `test_run.py` | Lệnh chạy cả chuỗi: `--absa-dir` đi xuống bước suy luận, bước phân tích đếm theo phiên bản trong manifest, dừng sớm khi thiếu mô hình; bước crawler chỉ chạy khi ghi rõ, gọi discover rồi crawl, lỗi thì dừng cả chuỗi; bước khai thác thêm chạy trên đúng file của chuỗi, giữa phân tích và nạp DB, là bước cuối của lệnh mặc định, lỗi thì không nạp DB |
| `test_analysis_*.py` + `fixtures/` | Tầng 5: kiểm đầu vào, đếm aggregates, khoảng tin cậy, Holm; chế độ chỉ đếm mọi máy (`test_analysis_all_models.py`); khai thác thêm (`test_analysis_explore.py`: từng phép đo, luật giá, luật lên đời, cụm lời chê, chạy cả luồng không lộ chữ hay mã người viết, chạy lại ra cùng file, vẽ hình). `fixtures/` cũng là dữ liệu cho `--demo` |
| `test_serving_api.py` | Tầng 6–7: nạp DB và API; chạy bằng mongomock, hay MongoDB thật khi có `TEST_MONGO_URI` |
| `test_serving_explore.py` | Tầng 6–7, tab khai thác thêm: nạp `kham_pha.json` tự soạn (chạy lại không cộng dồn, thiếu trường hay có chữ bình luận, định danh thì từ chối), `init_db` và `verify_db` với `explore_results`, API trả nguyên số kèm loại số và tên nhãn, trang có tab và `explore.js`; giờ tính đọc ở manifest chỉ khi SHA-256 khớp, chạy thử hiện trên băng; vẽ tab bằng Node.js (dữ liệu ít thì ghi "Chưa đủ dữ liệu" kèm ngưỡng và gắn chip "ít dữ liệu", dữ liệu đủ thì không), máy không có Node.js thì bỏ qua hai test này |
| `test_storage_load_xlsx.py` | Nạp từ Excel: đổi giờ Việt Nam về UTC, bỏ `author_name`, giữ chữ mở đầu bằng `=`, ra giống tầng 2 chạy trên raw, nạp lại không trùng, báo lỗi khi sai cột, không in chữ bình luận |

## 4. Dữ liệu: trong git và ngoài git

**Trong git** (danh sách chính thức ở [AGENTS.md mục 3](../../AGENTS.md#3-dữ-liệu-và-bí-mật)): file nhãn LLM gộp dạng zip và hồ sơ gộp, gói `train_valid.zip`, `split.json`, `chia_viec.json`, báo cáo làm sạch, dòng bị bỏ, bảng phân bố và độ phủ.

**Ngoài git** (`.gitignore`):

| Thư mục, file | Chứa gì | Xóa được không |
|---|---|---|
| `.venv/` | Môi trường Python | Được; tạo lại theo [cài đặt](cai-dat.md) |
| `src/ingest/data/` | Dữ liệu thô v4, `state.db` (có tên thật người bình luận), `models.json` | **Không**: bản dữ liệu duy nhất trên máy |
| `src/ingest/.env` | Khóa API và `AUTHOR_SALT` | **Không**, và không gửi cho ai ngoài nhóm |
| `data/processed/` | Đầu ra tầng 2 và manifest | Được, chạy lại lệnh (nhưng bản phát hành chung thì giữ) |
| `data/danh_gia/` | Kết quả chấm từng mô hình trên tập test | Được, chạy lại `python -m src.models.evaluate` |
| `data/aspect_mentions*.jsonl`, `data/aggregates/` | Đầu ra suy luận và phân tích | Được, chạy lại `python -m src.run --tu suy_luan` |
| `data/kham_pha/` | Kết quả khai thác thêm: số tổng hợp, `comment_id` để duyệt tay, manifest | Được, chạy lại `python -m src.run --tu kham_pha` (hay `python -m src.analysis.explore_run`). `mau_duyet.json` không đưa lên git |
| `data/labels/llm/lam_sach/nhan_sach.*` | Nhãn sạch | Được, chạy lại `python -m src.labeling.clean_llm` |
| `data/labels/phieu_toan_bo_labelled/*.csv`, `nguon/` | File gộp đã giải nén; các file nguồn của lần gộp 25/11 | `.csv` được (giải nén lại từ zip); `nguon/` giữ làm chứng |
| `data/labels/mau_gop.*`, `hieu_chinh_50.jsonl`, `phieu/` | Mẫu người gán (có tầng, lộ nhãn LLM) và phiếu trống | **Không**: tập test đã chọn; người gán không được thấy tầng |
| `data/labels/phieu_toan_bo/*.xlsx` | Phiếu toàn bộ dữ liệu cho 11 người | Được, chạy lại `full_sheets.py` |
| `data/external/` | Dữ liệu ngoài đã chuẩn hóa | Được |
| `artifacts/` (file mô hình) | Mô hình đã huấn luyện | Được, huấn luyện lại |

## 5. Muốn làm việc này thì sửa ở đâu

| Muốn | Sửa ở | Rồi |
|---|---|---|
| Thêm cách gọi tên một máy ("táo", "s26u") | `aliases` của máy đó trong `config/pipeline.yaml` | Crawler dùng để chọn video (chạy lại `discover`); bước suy luận dùng các tên **có chữ số** để nhận máy (chạy lại `python -m src.run --tu suy_luan`) |
| Sửa `launch_date`, thêm máy, thêm đối thủ, thêm kênh | `config/pipeline.yaml` (Công việc 2) | Dữ liệu đã cào theo ngày cũ không tự đổi; xem `crawler/repair_labels.py` |
| Đổi định dạng dữ liệu | `contracts/*.schema.json` + `src/ingest/crawler/schema.py`, tăng `schema_version` | Báo cả nhóm |
| Thêm, bỏ một từ viết tắt; đổi luật làm sạch, chuẩn hóa, tách mệnh đề | `src/processing/resources/abbreviations.tsv`, `clean.py`, `normalize.py`, `clauses.py` + đặc tả con + test | Tăng `PIPELINE_VERSION`, chạy lại tầng 2 ([hướng dẫn tầng 2 mục 5](../2-tien-xu-ly/huong-dan.md#5-sửa-từ-điển-hay-luật)) |
| Sửa luật spam, nhận tiếng Việt | `src/processing/flags.py` + [đặc tả gắn cờ](../2-tien-xu-ly/dac-ta-gan-co.md) + test | Tăng `PIPELINE_VERSION`, chạy lại cả chuỗi |
| Sửa từ khóa khía cạnh, luật khen chê, luật nhận máy, luật đã dùng máy | `src/models/aspect/keywords.py`, `sentiment/rules.py`, `target_model.py`, `owner_defect.py` + [đặc tả suy luận](../4-mo-hinh/dac-ta-suy-luan.md) + `tests/test_models_run.py` | Đổi `MODEL_VERSION`, chạy lại `python -m src.run --tu suy_luan` |
| Thêm, bỏ, đổi tên một nhãn chốt | `src/labeling/final_labels.py` + `contracts/aspect-mention.schema.json` (tăng `schema_version`) + [thiết kế dữ liệu](thiet-ke-du-lieu.md) + test | `tests/test_labeling_sheet.py` báo nếu contract lệch; báo cả nhóm |
| Đổi định nghĩa nhãn hay cách gán | [Đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md) trước, rồi [hướng dẫn gán](../3-gan-nhan/huong-dan-gan-nhan-chinh-thuc.md) | Nhãn đã gán bằng bản cũ phải xem lại; nhãn LLM bị ảnh hưởng phải gán lại |
| Gộp thêm nhãn LLM | File gộp `.csv` + `gop.json`, rồi `python -m src.io_utils nen …` | Chạy lại `clean_llm`, `split`, `train_data --xuat`, `label_coverage` ([cài đặt mục 3](cai-dat.md#3-dữ-liệu)) |
| Chấm một mô hình trên tập test | `python -m src.models.evaluate --gold … --pred … --output data/danh_gia/<phiên bản>` | Mỗi mô hình đã chốt chấm đúng một lần; đổi cách chấm thì sửa [đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#cách-chấm) và tăng `EVAL_VERSION` |
| Đổi bộ máy cho phân tích | `config/analysis.yaml` (bộ hiện tại chốt 28/11, quyết định 5) | Chạy lại `python -m src.run --tu phan_tich` |
| Thêm, đổi một phép đo khai thác thêm | [Đặc tả khai thác thêm](../5-phan-tich/dac-ta-kham-pha.md) trước, rồi `src/analysis/explore_*.py` + `tests/test_analysis_explore.py` | Tăng `EXPLORE_VERSION`, chạy lại `explore_run` và `explore_figures`, cập nhật [báo cáo](../5-phan-tich/bao-cao-kham-pha.md) |
| Nạp DB, xem dashboard | `python -m src.run --den nap_db`, rồi `python -m src.serving.api.app` | [Hướng dẫn dashboard](../7-hien-thi/huong-dan.md) |
