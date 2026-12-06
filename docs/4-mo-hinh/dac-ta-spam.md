# Đặc tả phát hiện spam (Công việc 11)

> Mục đích: Cách đo luật lọc spam và luật nhận tiếng Việt bằng nhãn người, cách so luật với một mô hình học máy, và khi nào thì thay luật; cập nhật lần cuối: 2026-11-28.

Trước khi đếm khen chê, chuỗi xử lý bỏ hai loại bình luận: spam (quảng cáo, mời liên hệ, lừa đảo, cờ bạc) và bình luận không phải tiếng Việt. Việc bỏ này làm bằng luật ở bước tiền xử lý ([đặc tả gắn cờ](../2-tien-xu-ly/dac-ta-gan-co.md), code `src/processing/flags.py`). Luật được viết theo hướng "chắc mới gắn cờ", vì gắn nhầm một bình luận thật là mất một lời khen chê thật. Nhưng chưa ai đo nó đúng bao nhiêu, bỏ sót bao nhiêu. Tài liệu này quy định cách đo, và cách thử xem một mô hình học máy có làm tốt hơn không.

Người làm: Nguyễn Lê Quân. Trạng thái (26/11): code hỗ trợ cả mẫu gộp (mặc định) và mẫu A cũ (fallback hoặc `--mau mau_a.jsonl`). Mô hình học trên nhãn Gemini của video train (`src/models/spam/train.py --gemini`). Khi mẫu gộp có nhãn thì chạy lại; nếu chỉ có mẫu A thì code tự dùng mẫu A.

## 1. Đo cái gì

- **Spam thật** là bình luận người gán ghi mục đích `quang_cao`. Bộ nhãn chốt gộp quảng cáo, mời liên hệ, lừa đảo, cờ bạc vào nhãn này. Bình luận xin quà dưới video minigame (`minigame`) không phải spam.
- **"Không phải tiếng Việt" thật** là cột `tieng_viet = khong` trên phiếu. Không gộp với spam: bình luận tiếng Anh không phải là spam.
- Spam rất hiếm, nên không dùng độ chính xác chung (accuracy): luật nói "không có gì là spam" cũng đúng gần 100%. Thay vào đó đo hai điều:
  - **precision**: luật gắn cờ thì đúng bao nhiêu phần trăm;
  - **recall**: trong mọi spam thật, luật bắt được bao nhiêu phần trăm.

## 2. Nhãn dùng để đo và để học

**Để đo (theo kế hoạch):** nhãn người của mẫu gộp, lấy từ video test ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)). Mẫu có ba tầng dành riêng cho việc này: tầng 1 là bình luận luật gắn cờ spam, tầng 2 là bình luận luật cho là không phải tiếng Việt, tầng 3 là bình luận Gemini nghi là spam hay ngoại ngữ mà luật bỏ qua. Mỗi bình luận có trọng số theo tầng.

**Để đo (đang dùng, 26/11):** code ưu tiên mẫu gộp (`mau_gop.jsonl`); nếu chưa có thì dùng mẫu A (`mau_a.jsonl`) làm fallback. Chọn tường minh bằng `--mau <tên_file>`. Mẫu A (lấy ngày 20/11, seed `20261120`; tầng A1 là bình luận luật gắn cờ spam, A2 là bình luận luật cho là không phải tiếng Việt, A3 là phần còn lại) vẫn hợp lệ vì luật không học từ dữ liệu nào. Riêng mô hình học máy thì chỉ chấm trên phần mẫu thuộc video test, để không chấm trên video nó đã học. Khi có mẫu gộp thì chạy lại và thay số.

**Để học:** nhãn Gemini của video train (mục đích `quang_cao`, cột `tieng_viet`). File nhãn Gemini có dạng phiếu (CSV hoặc .xlsx, cùng cột với phiếu gán nhãn), đặt trong `data/labels/gemini/`, không đặt trong `data/labels/phieu/`. Đọc bằng `src/labeling/gemini_labels.py`. Các dòng sau bị bỏ và được đếm theo lý do: thiếu `comment_id` hay `video_id`, trùng `comment_id`, bình luận rỗng, có lỗi công thức Excel `#ERROR!`, `tieng_viet` không phải `co`/`khong` (nhận cả `c`/`k`). Nhãn Gemini của video test không dùng.

640 nhãn LLM làm ngày 17/11 trên dữ liệu cũ không dùng nữa; xem lại ở commit `f26bd6b` nếu cần.

## 3. Đo luật

Lệnh: `python -m src.labeling.estimate` (mặc định dùng mẫu gộp, fallback mẫu A) hoặc `python -m src.labeling.estimate --mau mau_a.jsonl` (dùng mẫu A tường minh), sau khi đã gộp phiếu và phân xử. Phiếu chỉ về được một phần thì trọng số mỗi tầng tính trên số bình luận đã có nhãn của tầng đó.

- Tỷ lệ spam, không phải tiếng Việt, từng nhãn chiều 1, có nhắc nhãn chiều 2, cho cả dữ liệu, kèm khoảng tin cậy 95%. Cách tính ở [đặc tả gán nhãn mục 9](../3-gan-nhan/dac-ta.md#9-ước-lượng-và-đo-từ-mẫu-gộp).
- Precision, recall, F1 của luật spam và luật tiếng Việt, quy về cả dữ liệu bằng trọng số tầng; khoảng tin cậy bằng cách rút lại theo video trong từng tầng.
- **Cận dưới của recall.** Tầng nào không thấy spam nào vẫn có thể có spam, chỉ là chưa bốc trúng. Coi mỗi tầng như vậy có spam ở mức cao nhất còn hợp lý (cận trên 95%, quy tắc `1 − 0,05^(1/n)`), rồi tính lại recall. Báo cả hai số.
- Công thức nằm trong `src/labeling/weighted_metrics.py`.

**So tạm với Gemini.** Lệnh `python -m src.labeling.estimate --gemini <file>` so cờ của luật với nhãn Gemini trên mọi bình luận của file. Kết quả ghi ở `data/labels/luat_vs_gemini.json`, kèm khoảng tin cậy (rút lại theo video) và danh sách `comment_id` để duyệt tay. Gemini cũng sai, nên đây là **số liệu minh họa**: nó cho biết luật và Gemini lệch nhau ở đâu, không dùng để quyết giữ hay đổi luật.

## 4. So với mô hình học máy

Mô hình học máy chỉ là phương án để so. Chỉ thay luật khi luật kém rõ rệt.

1. **Chia theo video** bằng `data/labels/split.json` (Công việc 7).
2. **Học trên nhãn Gemini của video train:** spam là bình luận Gemini gán mục đích `quang_cao`.
3. **Chọn mô hình trên phần train** (`python -m src.models.spam.train --gemini <file>`): thử 5 ứng viên trong `src/models/spam/model.py` (Naive Bayes và hồi quy logistic trên TF-IDF từ; hồi quy logistic trên TF-IDF ký tự; hồi quy logistic và SVM trên từ, ký tự và đặc trưng hình thức như có link, có số điện thoại). Chọn bằng kiểm tra chéo, chia nhóm theo video, tối đa 5 phần. Ngưỡng chọn theo F0,5 (ưu tiên precision). Không chọn gì trên mẫu người gán. Kết quả cross-validation của luật, mô hình và cách kết hợp, khi coi nhãn Gemini là đúng, cũng được ghi lại, nhưng chỉ là số liệu minh họa.
4. **Chấm một lần trên mẫu người gán** (mẫu gộp hoặc mẫu A, chỉ phần thuộc video test; chọn bằng `--mau`): luật, mô hình, và cách kết hợp (luật gắn cờ và mô hình cũng đồng ý). Báo precision, recall, F1 quy về cả dữ liệu, khoảng tin cậy, và kiểm định McNemar giữa luật với mô hình. Nếu mẫu có dưới 20 bình luận spam thật thì không đủ để so: chỉ báo cáo luật.
5. Kết quả ghi ở `data/labels/spam_ml_eval.json`; mô hình ở `artifacts/spam/spam-ml.joblib` (ngoài git).

## 5. Khi nào thay luật

- Khoảng tin cậy của mô hình chồng lên khoảng tin cậy của luật: chưa đủ bằng chứng mô hình tốt hơn, **giữ luật**.
- Chỉ chọn mô hình (hay cách kết hợp) khi nó tốt hơn luật có ý nghĩa (McNemar p < 0,05, F1 quy về cả dữ liệu cao hơn) **và** precision không giảm quá 5 điểm phần trăm.
- Ghi quyết định và số đo vào [kế hoạch mục 4](../0-chung/ke-hoach.md#4-tiến-độ). Đổi luật thì sửa `flags.py`, đặc tả gắn cờ và test, tăng `PIPELINE_VERSION`.

## 6. Kết quả (24/11)

**Dữ liệu.** Dữ liệu thô v4 (473.786 bình luận, SHA-256 `722d0e1e…2b45`), tầng 2 `processing-2.0` chạy lại ngày 24/11. Nhãn người: phiếu mẫu A của 7 người (n01–n05, n08, n09), tổng cộng 603 bình luận.
- 533 bình luận có nhãn chuẩn.
- 70 bình luận gán đôi còn lệch, chưa phân xử, nên chưa tính. Riêng hai cột dùng ở đây thì đồng thuận cao: spam kappa 0,79, tiếng Việt kappa 0,80.
- 16 dòng sai cách ghi máy ở cột khía cạnh (cách ghi `@?`, thêm 23/11) được bỏ trống trong bản gộp tạm. Người gán sửa xong thì gộp lại.

Nhãn Gemini: `toan_bo_merged_labelled_train.csv`, 136.473 dòng, SHA-256 `f2047319…`.

**Luật, đo bằng nhãn người** (`python -m src.labeling.estimate`). Chỉ số đã quy về cả dữ liệu bằng trọng số tầng.

| Đại lượng | Ước lượng | Khoảng tin cậy 95% |
|---|---|---|
| Tỷ lệ spam (cả dữ liệu) | 0,6% | 0,2–2,0% |
| Tỷ lệ không phải tiếng Việt | 2,7% | 1,3–4,2% |
| Precision luật spam | 14% (15 trên 106 bình luận luật gắn cờ trong mẫu) | 5–77% |
| Recall luật spam (cận dưới) | 53% (53%); trên mẫu: bắt 15 trên 17 | 20–100% |
| Precision, recall luật tiếng Việt | 58%, 21% | 47–75%, 12–44% |
| Mô hình so với luật | Chưa so được: phần mẫu A thuộc video test có 96 bình luận, chỉ 5 spam thật (cần ít nhất 20, mục 4.4) | — |

**Đọc kết quả.**
- **Luật spam gắn nhầm gần như toàn là minigame.** Trong 91 bình luận gắn nhầm, 87 là câu dự thi minigame ("Đáp án C, số may mắn …, link Facebook"), và 89 bình luận không nói về điện thoại. Bỏ chúng đi gần như không mất lời khen chê nào. Precision thấp là do định nghĩa "spam thật" không gồm minigame, không phải do luật làm mất dữ liệu.
- **Luật tiếng Việt bỏ sót chủ yếu là bình luận không có chữ** (emoji, số, "+1", "."), mà người gán ghi "không phải tiếng Việt". Các bình luận này không có ý kiến. Luật gắn nhầm thì chủ yếu là câu dự thi minigame (số và link).
- **So với Gemini (số liệu minh họa)**, đo bằng cross-validation trên 113.711 bình luận của video train, 551 spam theo Gemini:

  | | Precision | Recall | F1 |
  |---|---|---|---|
  | Luật | 13% | 65% | 0,22 |
  | Mô hình `lr-word+char+meta` | 73% | 58% | 0,64 |
  | Luật và mô hình cùng đồng ý | 75% | 54% | 0,63 |

  Mô hình hơn luật chủ yếu ở chỗ không gắn minigame, vì Gemini cũng không coi minigame là spam. Số này đo trên chính loại nhãn mô hình đã học, nên không dùng để quyết.

**Quyết định (24/11): giữ luật.** Mục 5 chỉ cho thay luật khi mô hình tốt hơn có ý nghĩa trên nhãn người. Hiện chưa đủ spam trong video test để so. Phần luật làm sai (minigame) không ảnh hưởng tới Q1–Q5.

**Đề xuất, để sau hạn nộp** ([kế hoạch, quyết định 15](../0-chung/ke-hoach.md#3-quyết-định), 28/11): tách minigame khỏi spam thành một cờ riêng `is_minigame` ở tầng 2. Làm vậy thì số đo spam sạch hơn, và Q6 (PR #2) cũng cần cờ này. Đổi thì theo mục 5: sửa `flags.py`, đặc tả gắn cờ, test, và tăng `PIPELINE_VERSION`.

**Cảnh báo cho người huấn luyện ABSA:** file Gemini "train" ở trên có dòng thuộc video test của `split.json`. Phải lọc bỏ các dòng này trước khi huấn luyện. Ví dụ cách lọc ở `src/models/spam/train.py`. Lưu ý: split-2.0 (270 video test) khác split-1.0 (940 video test), các số đo cũ theo split-1.0 đã cũ.

**Chạy lại khi có thêm nhãn:** chép phiếu vào `data/labels/phieu/`, chạy `python -m src.labeling.check_sheet gop`, rồi `python -m src.labeling.estimate` (tự chọn mẫu gộp hoặc A) và `python -m src.models.spam.train --gemini <file>` (cũng tự chọn mẫu).
