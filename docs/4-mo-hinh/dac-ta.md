# Đặc tả mô hình

> Mục đích: Mô hình ABSA làm gì, học từ dữ liệu nào, chấm thế nào, dựng ra sao, và đưa vào chuỗi xử lý thế nào; cập nhật lần cuối: 2026-12-02.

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
| Nhãn Gemini, khoảng 400 nghìn bình luận YouTube ([đặc tả gán nhãn mục 3](../3-gan-nhan/dac-ta.md#3-nhãn-llm-gemini)) | Nguồn huấn luyện chính, đúng loại dữ liệu cần làm | Có, chỉ bình luận của video train | **Không** |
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
- **Chia theo video.** File `data/labels/split.json` chia video thành train và test. Không bình luận nào của một video nằm ở cả hai phía, vì bình luận cùng video giống nhau và sẽ làm điểm cao giả.
- **Train và validation** lấy từ nhãn Gemini của video train. Validation cũng chia theo video. Bình luận giống hệt nhau (câu mẫu xin quà, câu đăng lại) chỉ nằm ở một phía.
- **Test** là mẫu người gán. Chỉ dùng để chấm, không dùng để chọn tham số hay ngưỡng.
- **Chấm gì:**
  - khía cạnh: precision, recall, F1 từng nhãn chiều 2, kèm micro-F1 và macro-F1;
  - khen chê: tính trên từng cặp (bình luận, nhãn chiều 2): macro-F1, F1 từng lớp, ma trận nhầm lẫn;
  - mọi điểm có khoảng tin cậy, tính bằng cách rút lại theo video;
  - kèm 20–30 ví dụ đoán sai, chia theo nguyên nhân (phủ định, mỉa mai, so sánh, reply).

### Cách chia video

Code: `src/models/split.py` (lệnh `python -m src.models.split`), test ở `tests/test_models_split.py`, phiên bản luật là hằng `SPLIT_VERSION`.

Mỗi video nằm trọn ở một phía. Việc chia làm riêng trong từng nhóm video cùng máy (trường `model` của video; video so sánh nhiều máy như `ip15prm|s24u` là một nhóm riêng), để dòng máy nào cũng có video ở phần test. Trong mỗi nhóm, xếp video từ nhiều bình luận tới ít, rồi cứ 5 video lấy 1 video vào test. Video đầu tiên được lấy là một trong 5 video đầu danh sách, chọn ngẫu nhiên bằng seed cố định. Lấy cách quãng trên danh sách đã xếp như vậy thì phần test có cả video lớn lẫn video nhỏ, nên tỷ lệ bình luận ở phần test cũng gần 20%, không bị lệch vì vài video tặng quà rất đông. Nhóm có ít hơn 5 video có thể không có video nào ở phần test.

Thông số: seed `20261201`, tỷ lệ test 20%. Kế hoạch cho phép 20–25%; chọn 20% vì tập test chỉ cần khoảng 1.000 bình luận, còn lại để học. Đầu vào là file thô v4 (chỉ đọc `video_id` và `model`), nên cách chia không phụ thuộc phiên bản tiền xử lý.

File ra `data/labels/split.json` ghi: phiên bản luật, seed, tỷ lệ, SHA-256 và số dòng của file vào, hai danh sách `train_video_ids`, `test_video_ids`, và bảng tổng kết số video, số bình luận mỗi phía theo từng máy. File không ghi giờ chạy, nên chạy lại trên cùng dữ liệu ra file giống hệt.

**Không tự ghi đè.** Nếu `split.json` đã có mà kết quả mới khác, lệnh dừng và báo lỗi; chỉ ghi đè khi thêm `--ghi-de`. Một khi đã lấy mẫu người gán từ video test, đổi cách chia là làm hỏng tập test, nên đổi phải có chủ ý.

Thư mục dữ liệu (ngoài git):

```text
data/
├── processed/comments.jsonl            # tiền xử lý (Công việc 6)
├── aspect_mentions.jsonl               # kết quả bước suy luận
├── external/                           # dữ liệu ngoài đã chuẩn hóa (tùy chọn)
└── labels/
    ├── split.json                      # video train, video test (Công việc 7)
    ├── llm/<lần gán>/nhan_llm.jsonl    # nhãn Gemini và hồ sơ lần gán
    └── gold_labels.jsonl               # nhãn người: tập test, hiệu chỉnh
```

## 6. Huấn luyện và lưu mô hình

**Đi từ đơn giản lên.** Luật từ khóa, rồi TF-IDF + hồi quy logistic, rồi BERT tiếng Việt. Chọn mô hình đơn giản nhất mà kết luận Q1–Q5 không khác kết luận của mô hình tốt nhất ([muc-tieu.md mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)). F1 cao hơn mà kết luận không đổi thì không cần mô hình phức tạp hơn.

**Mô hình ABSA dựng thế nào:**
- **Đầu vào** là chữ của cả bình luận (`text_clean`). Nếu là reply thì đưa thêm bình luận cha làm đoạn thứ hai, giống như người gán được xem.
- **Đầu ra bắt buộc:** với mỗi nhãn chiều 2 (14 nhãn), bốn xác suất độc lập cho khen, chê, so sánh, không đánh giá. Dùng xác suất độc lập (sigmoid) vì một khía cạnh có thể vừa được khen vừa bị chê. Không thái độ nào vượt ngưỡng nghĩa là bình luận không nói về nhãn đó.
- **Đầu ra nên có**, dùng chung phần đọc chữ: tiếng Việt hay không, chiều 1 (bình luận nói về điện thoại hay về thứ khác), mục đích, đã dùng máy. Chiều 1 dùng để bỏ những bình luận không nói về điện thoại trước khi đếm khen chê.
- **Không nằm trong mô hình:** máy được nhắc và bên hơn trong câu so sánh. Phần này vẫn dùng luật tra danh mục máy, đo riêng sau ABSA (Công việc 10).
- **Bản BERT:** thử PhoBERT (cần tách từ tiếng Việt trước khi đưa vào) và ViSoBERT (huấn luyện sẵn trên chữ mạng xã hội tiếng Việt, hợp với teencode). Chọn bằng điểm trên tập test, không mặc định bản nào.
- **Ngưỡng** cho từng nhãn chọn trên validation hay trên 50 bình luận hiệu chỉnh, không chọn trên tập test.

**Mỗi mô hình lưu kèm:** phiên bản dữ liệu (số dòng, SHA-256), lần gán Gemini đã dùng để học (SHA-256), `guideline_version`, cách tiền xử lý và tách từ, danh sách nhãn, siêu tham số, điểm đánh giá, file mô hình kèm checksum, ngày huấn luyện, `model_version`. Code huấn luyện và suy luận nằm ở `src/models/absa/` (`ABSA_PIPELINE_VERSION = "absa-1.0"`), khung chấm điểm dùng chung ở `src/models/evaluate.py` (`EVAL_VERSION = "eval-1.0"`). File mô hình để ở `artifacts/absa/`, không vào git.

## 7. Đưa mô hình vào chuỗi xử lý

Bước suy luận `src/models/run.py` đọc file tiền xử lý, bỏ bình luận spam và bình luận không phải tiếng Việt, rồi với mỗi bình luận ghi ra các dòng `aspect_mentions`: một dòng cho mỗi (máy, nhãn chiều 2, thái độ), kèm mệnh đề làm bằng chứng. Khi chạy với `--absa-dir artifacts/absa/<mô-hình>`, lệnh nạp mô hình đã lưu, ghi `label_source = "model"` và `confidence`. Sau khi có tập test người gán và chốt mô hình theo [đặc tả suy luận mục 9](dac-ta-suy-luan.md#9-thay-luật-bằng-mô-hình), đổi hằng mặc định `MODEL_VERSION` và chạy lại cả chuỗi bằng `python -m src.run`.

## 8. Vì sao vẫn cần mô hình khi đã có nhãn Gemini

Cách làm này gọi là thầy–trò (teacher–student): Gemini là thầy, nhãn của nó là bài mẫu; mô hình ABSA là trò. Trò học theo thầy nên thường không giỏi hơn thầy. Lỗi ngẫu nhiên của thầy có thể được trò lọc bớt, nhưng lỗi có quy luật thì trò học theo y nguyên.

Vẫn cần trò vì: chạy hằng ngày trên toàn bộ dữ liệu mà không tốn tiền gọi Gemini; chạy được trong luồng streaming, nơi không được gọi LLM ([luồng xử lý mục 3](../0-chung/luong-xu-ly.md#3-giai-đoạn-2-streaming-để-sau)); chạy lại ra đúng kết quả cũ, điều Gemini không bảo đảm khi Google đổi phiên bản. Còn Q1–Q6 dùng nhãn của thầy hay của trò thì quyết bằng luật chọn mô hình, trên tập test người gán.

## 9. Không để dữ liệu rò rỉ

- Không để bình luận của cùng một video nằm ở cả train và test.
- Gemini đã gán cả bình luận của video test: bỏ hết chúng khỏi train và validation.
- Bình luận giống hệt nhau không nằm ở cả train và validation.
- Người gán tập test không được xem nhãn Gemini.
- Không dùng tập test để chọn tham số hay ngưỡng.
- Không coi nhãn luật hay nhãn Gemini là đáp án.
- Đổi tiền xử lý hay mô hình thì tăng phiên bản và chấm lại.
