# Đặc tả mô hình

> Mục đích: Mô hình ABSA làm gì, học từ dữ liệu nào, chấm thế nào, dựng ra sao, và đưa vào chuỗi xử lý thế nào; cập nhật lần cuối: 2026-12-06.

Mô hình ABSA đọc một bình luận và cho biết bình luận nói về những khía cạnh nào của điện thoại (pin, camera, giá…), khen hay chê từng khía cạnh. Hiện chuỗi xử lý làm việc này bằng luật từ khóa tạm thời `rule-v1.1`. Luật đó chưa được đo, và bỏ sót nhiều cách nói không có từ khóa. Tài liệu này quy định cách làm một mô hình thay cho nó.

Hướng làm (chốt 30/11, [kế hoạch](../0-chung/ke-hoach.md#2-lộ-trình)): mô hình học từ nhãn Gemini của video train, và được chấm trên tập bình luận do nhóm gán tay của video test. Mô hình chính là BERT tiếng Việt. Nhưng nó luôn được đặt cạnh những cách đơn giản hơn và cạnh chính Gemini, để biết cái phức tạp có đáng không.

## 1. Mô hình làm những gì

| Việc | Đầu vào | Đầu ra | Công việc |
|---|---|---|---|
| Khía cạnh | cả bình luận | các nhãn chiều 2: 11 khía cạnh, `may_chung`, `hang_nguoi_dung`, `khac` (một bình luận có thể có nhiều nhãn, hay không có nhãn nào) | 8 |
| Khen chê | (bình luận, nhãn chiều 2) | `tich_cuc`, `tieu_cuc`, `so_sanh`, `khong_danh_gia`; một khía cạnh có thể vừa được khen vừa bị chê | 9 |
| Máy được nhắc | từng nhận xét, cả bình luận, bình luận cha, máy của video | `target_model`, `compare_with`, `compare_winner` | 10, làm sau ABSA |
| Spam | bình luận | spam hay không | 11 ([đặc tả spam](dac-ta-spam.md)) |
| Đã dùng máy | bình luận | `is_owner` | luật mốc, nâng cấp nếu kịp |

Hai việc đầu làm chung trong **một mô hình ABSA** (mục 6). Đơn vị luôn là cả bình luận, không phải từng câu ([đặc tả suy luận mục 2](dac-ta-suy-luan.md#2-đơn-vị-và-quy-tắc-gộp)). Mã nhãn theo [thiết kế dữ liệu](../0-chung/thiet-ke-du-lieu.md#danh-mục-mã).

**Mốc so sánh bắt buộc.** Mọi mô hình báo cáo cạnh ba thứ, chấm trên cùng tập test:
- luật từ khóa `rule-v1.1` ([đặc tả suy luận mục 3–6](dac-ta-suy-luan.md#3-khía-cạnh));
- TF-IDF + hồi quy logistic, học trên nhãn Gemini;
- chính nhãn Gemini.

Mô hình học từ nhãn Gemini thì khó giỏi hơn Gemini, nên điểm của Gemini cho biết mô hình còn cách "trần" bao xa. Phân cụm (clustering) không dùng làm mô hình khía cạnh: các cụm không khớp với khía cạnh định trước, và mỗi bình luận chỉ vào được một cụm.

## 2. Học từ dữ liệu nào

| Nguồn | Dùng để | Huấn luyện? | Chấm điểm? |
|---|---|---|---|
| Nhãn LLM (phần lớn Gemini) của bình luận YouTube, tới 03/12 có 181.290 câu đã làm sạch ([đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini)) | Nguồn huấn luyện chính, đúng loại dữ liệu cần làm | Có, chỉ bình luận của video train | **Không** |
| Nhãn người, khoảng 1.000 bình luận của video test ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)) | Đáp án | Không | **Có**, đây là tập test |
| 50 bình luận hiệu chỉnh, người gán, video train | Chọn ngưỡng, xem lại mô hình | Không | Không |
| UIT-ViSD4SA (dữ liệu ngoài) | Thử nghiệm chuyển miền (mục 3) | Tùy chọn | Chỉ tập test riêng của nó |
| Bình luận YouTube chưa nhãn | Chạy mô hình để lấy kết quả | Không | Không |

## 3. Dữ liệu có nhãn từ bên ngoài

Trước 30/11, nhóm định mượn dữ liệu có nhãn sẵn để huấn luyện. Khi đọc kỹ dữ liệu YouTube thì thấy hai loại khác nhau nhiều: đánh giá trên sàn bán hàng ngắn gọn và nói về sản phẩm đã mua, còn bình luận YouTube nhiều teencode, mỉa mai, so sánh, và khoảng một phần ba không nói về điện thoại. Vì vậy dữ liệu ngoài giờ chỉ dùng cho một thí nghiệm phụ (ưu tiên thấp, Công việc 5): xem nó giúp được bao nhiêu khi chuyển sang YouTube.

**UIT-ViSD4SA** có nhãn theo đoạn chữ (vị trí bắt đầu, kết thúc, khía cạnh, thái độ). Script [`src/models/external_absa.py`](../../src/models/external_absa.py) chuyển nó về bộ nhãn chốt và ghi vào `data/external/normalized/` (ngoài git), mỗi dòng dạng:

```json
{"text": "Máy đẹp, pin trâu.", "labels": [[0, 7, "thiet_ke#tich_cuc"], [9, 17, "pin_sac#tich_cuc"]]}
```

Đoạn có vị trí sai bị bỏ và được đếm trong `report.json`. Script còn tạo trang `features_review.html` với 50 mẫu để nhóm quyết nhãn `FEATURES` của dữ liệu gốc là phần cứng hay phần mềm (quyết định 6 trong kế hoạch); trong lúc chờ, `FEATURES` không được xuất. Chạy từ gốc repo: `python src/models/external_absa.py`.

**UIT-ViSFD** chỉ có nhãn cho cả đánh giá, không có vị trí đoạn chữ, nên chỉ dùng để tham khảo cách ánh xạ:

| UIT-ViSFD | Bộ nhãn chốt | Ghi chú |
|---|---|---|
| BATTERY, CAMERA, SCREEN, PERFORMANCE, PRICE | `pin_sac`, `camera`, `man_hinh`, `hieu_nang`, `gia` | khớp |
| DESIGN | `thiet_ke` | gần khớp; bộ chốt tách độ bền ra `do_ben` |
| STORAGE | `phan_cung_khac` | gộp |
| FEATURES | `phan_cung_khac` hay `phan_mem` | mơ hồ, chờ duyệt mẫu |
| SER&ACC | `bao_hanh_sua_chua` | gần khớp; phụ kiện thuộc `phan_cung_khac` |
| GENERAL | `may_chung` | gần khớp |
| OTHERS | | bỏ |
| | `phan_mem`, `do_ben`, `mua_ban`, `hang_nguoi_dung` | dữ liệu ngoài không có, chỉ nhãn YouTube mới có |

**ViSpamReviews** định nghĩa spam là "đánh giá giả", khác spam trên YouTube (link, cờ bạc), nên chỉ để tham khảo. Dữ liệu ngoài thường chỉ cho phép dùng để nghiên cứu: ghi nguồn trong báo cáo.

**Thí nghiệm chuyển miền** (nên có trong báo cáo): học trên UIT-ViSD4SA rồi chấm trên tập test YouTube; học trên UIT-ViSD4SA cộng nhãn Gemini rồi chấm lại; so hai kết quả.

## 4. Nhãn

Toàn bộ quy định ở [đặc tả gán nhãn](../3-gan-nhan/dac-ta.md). Những điều người làm mô hình cần nhớ:
- Nhãn huấn luyện là nhãn Gemini (`label_source = "llm"`), có hồ sơ lần gán. Muốn biết Gemini đúng bao nhiêu thì chấm nó trên tập test người gán.
- Tập test do người gán, mỗi bình luận hai người gán độc lập, có phân xử, đã khóa bằng SHA-256. Mẫu được chọn theo tầng, nên mỗi bình luận có một trọng số; mọi điểm phải tính có trọng số.
- Hướng dẫn gán đổi sau đợt hiệu chỉnh thì nhãn Gemini phần bị ảnh hưởng phải gán lại, để học và chấm theo cùng một bản luật.

## 5. Chia tập và chấm điểm

Khung chung cho mọi mô hình là Công việc 7:
- **Chia theo video.** File `data/labels/split.json` (bản `split-2.0`) ghi video test và chia các video còn lại có nhãn LLM thành 5 phần. Không bình luận nào của một video nằm ở cả hai phía, vì bình luận cùng video giống nhau và sẽ làm điểm cao giả: trên nhãn LLM, ICC (hệ số tương quan nội nhóm) theo video là 5–28 tùy nhãn, theo máy chỉ 0–10 ([notebook EDA nhãn, Phần 8](../../notebooks/3_eda_labeled_data.ipynb)).
- **Phần học và 5 vòng.** Phần học là mọi câu có nhãn LLM không thuộc video test. Trong từng loại mô hình, chọn siêu tham số và ngưỡng bằng 5 vòng: mỗi vòng học trên 4 phần, chấm trên phần còn lại, báo trung bình và độ dao động của 5 điểm. Chọn xong thì học lại trên cả 5 phần. Bình luận giống hệt nhau (câu mẫu xin quà, câu đăng lại) chỉ nằm ở một phía của mỗi vòng. Mô hình nặng (BERT) chạy bao nhiêu vòng: mặc định 5; bản nộp 06/12 giữ 3 vòng cho PhoBERT ([kế hoạch, quyết định 14](../0-chung/ke-hoach.md#3-quyết-định)). Code ghép dùng chung: `src/models/train_data.py` (`doc_phan_hoc`, `chia_vong`); lệnh `python -m src.models.train_data --xuat data/labels/train_valid` ghi gói zip cho nhóm mô hình, gồm `train_valid.csv` có cột `phan`. Gói có sẵn trong git (`data/labels/train_valid/train_valid.zip`, 154.690 câu, mỗi phần 30.938 câu).
- **Test** là mẫu người gán. Mỗi mô hình đã chốt chấm đúng một lần; không dùng để chọn tham số hay ngưỡng. Chọn giữa các loại mô hình (luật, TF-IDF, BERT) theo điểm trên tập test, bằng luật ở mục 6.
- **Chấm gì:**
  - khía cạnh: precision, recall, F1 từng nhãn chiều 2, kèm micro-F1 và macro-F1;
  - khen chê: tính trên từng cặp (bình luận, nhãn chiều 2): macro-F1, F1 từng lớp, ma trận nhầm lẫn;
  - mọi điểm có khoảng tin cậy, tính bằng cách rút lại theo video;
  - kèm 20–30 ví dụ đoán sai, chia theo nguyên nhân (phủ định, mỉa mai, so sánh, reply).

### Cách chia video

Code: `src/models/split.py` (lệnh `python -m src.models.split`), test ở `tests/test_models_split.py`, phiên bản luật là hằng `SPLIT_VERSION` (`split-2.0`, đổi 03/12, trưởng nhóm duyệt). Bản `split-1.0` ngày 01/12 chia 20% mọi video của kho, nên phần lớn video test chưa có nhãn LLM để xếp tầng khi lấy mẫu người gán; bản đó đã bỏ.

Đầu vào: nhãn LLM đã làm sạch (`data/labels/llm/lam_sach/nhan_sach.jsonl`, [đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini)), file tiền xử lý (để đếm câu có chữ và lấy máy của từng video), danh mục máy (năm ra mắt). Ba bước:

1. **Video làm test được:** nhãn LLM sạch phủ từ 95% số câu có chữ của video.
2. **Chọn video test.** Chia các video đó thành ô theo (đời máy, nguồn gán chính của video). Đời máy theo năm ra mắt, cùng nhóm với bảng độ phủ: 2016 trở về trước, 2017–2019, 2020–2022, 2023 trở đi, ngoài danh mục. Mỗi ô có một tỉ lệ chọn riêng, tính bằng co giãn lặp (*raking*) cho khớp ba mục tiêu:
   - câu của video test chiếm 20% câu của các video làm test được;
   - cơ cấu đời máy giống cả kho, vì phần đã gán thiếu máy ra mắt từ 2023;
   - mỗi nguồn gán lớn (từ 2.000 câu trong các video làm test được) chiếm ít nhất 8%, để chấm riêng được từng nguồn trên tập test.

   Trong mỗi ô, xếp video từ nhiều câu tới ít rồi lấy cách quãng với điểm đầu ngẫu nhiên (seed cố định). Như vậy mỗi video có đúng xác suất bằng tỉ lệ của ô, và phần chọn có cả video lớn lẫn video nhỏ. Vì phải lấy trọn video, tỉ lệ đạt được chỉ gần mục tiêu; số đạt thật ghi trong file ra.
3. **Chia 5 phần** mọi video còn lại có nhãn LLM sạch, kể cả video gán dở. Video có nhãn hiếm (bảo hành, khác, quảng cáo, báo lỗi, không liên quan, minigame) xếp trước, vào phần đang có ít nhãn đó nhất; video còn lại xếp từ nhiều câu tới ít, vào phần đang ít câu nhất. Một video không tách được, nên nhãn dồn vào vài video (như minigame) vẫn lệch giữa các phần.

Thông số: seed `20261203`, tỉ lệ test 20%, ngưỡng phủ 95%, nguồn lớn từ 2.000 câu, tối thiểu 8% mỗi nguồn lớn, 5 phần.

File ra `data/labels/split.json` ghi: phiên bản luật, seed, thông số, SHA-256 của file nhãn và file tiền xử lý, `test_video_ids`, `phan_hoc` (mã video của từng phần), `train_video_ids` (mọi video phần học, để code cũ còn đọc được), bảng các ô chọn, và tổng kết: số video, số câu, cơ cấu đời máy và nguồn gán của kho, của các video làm test được và của video test, số câu và số nhãn hiếm từng phần. File chỉ có mã video và số đếm, không có chữ bình luận, không ghi giờ chạy: chạy lại trên cùng dữ liệu ra file giống hệt. File có trong git ([AGENTS.md mục 3](../../AGENTS.md#3-dữ-liệu-và-bí-mật)).

**Chạy lại khi có thêm nhãn.** Video test giữ nguyên, video cũ giữ phần cũ; chỉ video mới có nhãn được xếp thêm vào 5 phần. Thay `split.json` bản khác (vd `split-1.0`) phải thêm `--ghi-de`. Chọn lại video test phải thêm `--chon-lai --ghi-de`: một khi đã lấy mẫu người gán từ video test, đổi video test là làm hỏng tập test. Bản bị thay luôn được cất vào `data/labels/ban_cu/`.

Thư mục dữ liệu (đánh dấu `[git]` là file có trong git, còn lại ngoài git):

```text
data/
├── processed/comments.jsonl                          # tiền xử lý (Công việc 6)
├── aspect_mentions.jsonl                             # kết quả bước suy luận
├── danh_gia/<model_version>/                         # kết quả chấm trên tập test (evaluate.py)
├── external/                                         # dữ liệu ngoài đã chuẩn hóa (tùy chọn)
└── labels/
    ├── split.json                                    # [git] video test, 5 phần học (Công việc 7)
    ├── phieu_toan_bo_labelled/toan_bo_merged_labelled_train.zip   # [git] nhãn LLM đã gộp
    ├── llm/lam_sach/nhan_sach.jsonl                  # nhãn LLM đã làm sạch (tạo lại bằng clean_llm)
    ├── train_valid/train_valid.zip                   # [git] gói train/valid cho nhóm mô hình
    ├── mau_gop.jsonl                                 # mẫu người gán: tầng, trọng số, ai gán (đặc tả gán nhãn mục 4)
    └── gold_labels.jsonl                             # nhãn người: tập test, hiệu chỉnh (chưa có)
```

### Cách chấm

Code: `src/models/evaluate.py` (lệnh `python -m src.models.evaluate`), test ở `tests/test_models_evaluate.py`, phiên bản cách chấm là hằng `EVAL_VERSION` (`eval-1.0`, chốt 04/12). Mọi mô hình chấm bằng cùng file này, kể cả luật mốc `rule-v1.1` và chính nhãn LLM, để điểm so được với nhau.

```bash
python -m src.models.evaluate --gold data/labels/nhan_binh_luan.jsonl --pred data/aspect_mentions.jsonl \
    --output data/danh_gia/rule-v1.1
```

File đưa vào:
- **Đáp án:** nhãn người đã phân xử của tập test, là `nhan_binh_luan.jsonl` do `check_sheet gop` ghi hay `gold_labels.jsonl` ([thiết kế dữ liệu mục 7](../0-chung/thiet-ke-du-lieu.md#7-gold_labels)). Gặp một dòng không phải `label_source = "human"` thì dừng.
- **Mẫu người gán** `mau_gop.jsonl` ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)): video, máy của video, tầng và N_h của từng bình luận.
- **Dự đoán**, một trong ba dạng: `aspect_mentions` theo contract v3 (luật mốc và mô hình qua `src/models/run.py`), nhãn LLM sạch (`nhan_sach.jsonl` hay `nhan_sach.csv`), hay CSV có `comment_id` và các cột `kc__<nhãn chiều 2>__<thái độ>` 0/1.
- **`split.json`** bản `split-2.0`.

Luật chấm:
1. Chỉ chấm bình luận thuộc mẫu gộp. Câu hiệu chỉnh và dòng có `split` khác `test` bị bỏ và được đếm. Có bình luận thuộc video ngoài `test_video_ids` thì dừng, không chấm.
2. Bình luận của tập test không có dòng dự đoán nào thì tính là dự đoán rỗng, vì luật mốc bỏ qua spam và câu không phải tiếng Việt.
3. **Nhãn chiều 2:** với mỗi bình luận và mỗi nhãn trong 14 nhãn, chỉ xét có nhắc hay không.
4. **Thái độ:** chỉ chấm trên các cặp (bình luận, nhãn chiều 2) mà cả đáp án và dự đoán đều có. Một cặp có thể vừa khen vừa chê, nên mỗi thái độ chấm như một nhãn có hay không. Ma trận nhầm lẫn đếm theo tổ hợp thái độ của cặp (vd `tich_cuc+tieu_cuc`).
5. F1 = 2·TP / (2·TP + FP + FN). Nhãn có đáp án dương mà dự đoán không bắt được ca nào thì F1 = 0. Nhãn không có dương ở cả đáp án lẫn dự đoán thì không tính và không vào macro-F1. Micro-F1 cộng TP, FP, FN của mọi nhãn.
6. Mỗi chỉ số báo hai bản: có trọng số tầng N_h / n_h (quy về mọi câu của video test, n_h đếm trên các bình luận được chấm) và không trọng số. Khoảng tin cậy 95% tính bằng bootstrap 1.000 lần, rút video có hoàn lại trong từng tầng. Dưới 90% lần rút tính được chỉ số thì không báo khoảng.
7. Ma trận nhầm lẫn theo (máy, nhãn chiều 2) dùng máy của video, không dùng máy được nhắc, để điểm chấm không phụ thuộc cách đoán máy (quyết định 2, [kế hoạch mục 3](../0-chung/ke-hoach.md#3-quyết-định)). Bảng này dùng cho phép kiểm sai số mô hình ở Q2–Q4.

File ra trong thư mục `--output` (ngoài git): `danh_gia.json` (chỉ số, khoảng tin cậy, ma trận nhầm lẫn, metadata có SHA-256 của bốn file vào), `tom_tat.md`, `tom_tat.csv` (chỉ số dạng dài), `nham_lan_may_khia_canh.csv`. Code chưa làm phần 20–30 ví dụ đoán sai chia theo nguyên nhân: phần này cần đọc chữ bình luận nên làm tay.

## 6. Huấn luyện và lưu mô hình

**Đi từ đơn giản lên.** Luật từ khóa, rồi TF-IDF + hồi quy logistic, rồi BERT tiếng Việt. Chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không khác kết luận của mô hình tốt nhất ([muc-tieu.md mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)). F1 cao hơn mà kết luận không đổi thì không cần mô hình phức tạp hơn.

**Bản nộp 06/12 dùng PhoBERT** (`absa-phobert-v1.0`, [kế hoạch, quyết định 13](../0-chung/ke-hoach.md#3-quyết-định)). Căn cứ là điểm trên tập test người gán: micro-F1 nhãn chiều 2 là 0,718, so với 0,624 của TF-IDF và 0,533 của luật mốc, khoảng tin cậy không chồng nhau ([chấm test PhoBERT](bao-cao-cham-test-phobert.md), [chấm test TF-IDF](bao-cao-cham-test-tfidf.md)). **Luật "đơn giản nhất" ở trên chưa áp được**: máy chạy chuỗi không có file mô hình TF-IDF đã huấn luyện, nên chưa chạy Q1–Q5 bằng TF-IDF để so kết luận. Đây là chỗ lệch đặc tả, ghi là hạn chế. Mặc định của code vẫn là luật mốc `rule-v1.1`.

**Mô hình ABSA dựng thế nào:**
- **Đầu vào** là chữ của cả bình luận (`text_clean`). Nếu là reply thì đưa thêm bình luận cha làm đoạn thứ hai, giống như người gán được xem.
- **Đầu ra bắt buộc:** với mỗi nhãn chiều 2 (14 nhãn), bốn xác suất độc lập cho khen, chê, so sánh, không đánh giá. Dùng xác suất độc lập (sigmoid) vì một khía cạnh có thể vừa được khen vừa bị chê. Không thái độ nào vượt ngưỡng nghĩa là bình luận không nói về nhãn đó.
- **Đầu ra nên có**, dùng chung phần đọc chữ: tiếng Việt hay không, chiều 1 (bình luận nói về điện thoại hay về thứ khác), mục đích, đã dùng máy. Chiều 1 dùng để bỏ những bình luận không nói về điện thoại trước khi đếm khen chê.
- **Không nằm trong mô hình:** máy được nhắc và bên hơn trong câu so sánh. Phần này vẫn dùng luật tra danh mục máy, đo riêng sau ABSA (Công việc 10).
- **Bản BERT:** thử PhoBERT (cần tách từ tiếng Việt trước khi đưa vào) và ViSoBERT (huấn luyện sẵn trên chữ mạng xã hội tiếng Việt, hợp với teencode). Chọn bằng điểm trên tập test, không mặc định bản nào.
- **Ngưỡng** cho từng nhãn chọn bằng 5 vòng trên phần học (hay trên 50 bình luận hiệu chỉnh), không chọn trên tập test.

**Mỗi mô hình lưu kèm:** phiên bản dữ liệu (số dòng, SHA-256), lần gán Gemini đã dùng để học (SHA-256), `guideline_version`, cách tiền xử lý và tách từ, danh sách nhãn, siêu tham số, điểm đánh giá, file mô hình kèm checksum, ngày huấn luyện, `model_version`. Code huấn luyện và suy luận nằm ở `src/models/absa/` (`ABSA_PIPELINE_VERSION = "absa-1.0"`), khung chấm điểm dùng chung ở `src/models/evaluate.py` (`EVAL_VERSION = "eval-1.0"`). File mô hình để ở `artifacts/absa/`, không vào git.

## 7. Đưa mô hình vào chuỗi xử lý

Bước suy luận `src/models/run.py` đọc file tiền xử lý, bỏ bình luận spam và bình luận không phải tiếng Việt, rồi với mỗi bình luận ghi ra các dòng `aspect_mentions`: một dòng cho mỗi (máy, nhãn chiều 2, thái độ), kèm mệnh đề làm bằng chứng. Khi chạy với `--absa-dir artifacts/absa/<mô-hình>`, lệnh nạp mô hình đã lưu, ghi `label_source = "model"` và `confidence`; chạy cả chuỗi bằng mô hình: `python -m src.run --absa-dir artifacts/absa/<mô-hình>`. Sau khi có tập test người gán và chốt mô hình theo [đặc tả suy luận mục 9](dac-ta-suy-luan.md#9-thay-luật-bằng-mô-hình), đổi hằng mặc định `MODEL_VERSION` và chạy lại cả chuỗi bằng `python -m src.run`.

## 8. Vì sao vẫn cần mô hình khi đã có nhãn Gemini

Cách làm này gọi là thầy–trò (teacher–student): Gemini là thầy, nhãn của nó là bài mẫu; mô hình ABSA là trò. Trò học theo thầy nên thường không giỏi hơn thầy. Lỗi ngẫu nhiên của thầy có thể được trò lọc bớt, nhưng lỗi có quy luật thì trò học theo y nguyên.

Vẫn cần trò vì: chạy hằng ngày trên toàn bộ dữ liệu mà không tốn tiền gọi Gemini; chạy được trong luồng streaming, nơi không được gọi LLM ([luồng xử lý mục 3](../0-chung/luong-xu-ly.md#3-giai-đoạn-2-streaming-để-sau)); chạy lại ra đúng kết quả cũ, điều Gemini không bảo đảm khi Google đổi phiên bản. Còn Q1–Q6 dùng nhãn của thầy hay của trò thì quyết bằng luật chọn mô hình, trên tập test người gán.

## 9. Không để dữ liệu rò rỉ

- Không để bình luận của cùng một video nằm ở cả train và test.
- LLM đã gán cả bình luận của video test: bỏ hết chúng khỏi phần học.
- Bình luận giống hệt nhau không nằm ở cả hai phía của một vòng.
- Người gán tập test không được xem nhãn Gemini.
- Không dùng tập test để chọn tham số hay ngưỡng.
- Không coi nhãn luật hay nhãn Gemini là đáp án.
- Đổi tiền xử lý hay mô hình thì tăng phiên bản và chấm lại.
