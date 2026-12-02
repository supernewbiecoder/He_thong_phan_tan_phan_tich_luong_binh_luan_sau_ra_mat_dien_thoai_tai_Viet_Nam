# Đặc tả phát hiện spam (Công việc 11)

> Mục đích: Cách đo luật lọc spam và luật nhận tiếng Việt bằng nhãn người, cách so luật với một mô hình học máy, và khi nào thì thay luật; cập nhật lần cuối: 2026-12-02.

Trước khi đếm khen chê, chuỗi xử lý bỏ hai loại bình luận: spam (quảng cáo, mời liên hệ, lừa đảo, cờ bạc) và bình luận không phải tiếng Việt. Việc bỏ này làm bằng luật ở bước tiền xử lý ([đặc tả gắn cờ](../2-tien-xu-ly/dac-ta-gan-co.md), code `src/processing/flags.py`). Luật được viết theo hướng "chắc mới gắn cờ", vì gắn nhầm một bình luận thật là mất một lời khen chê thật. Nhưng chưa ai đo nó đúng bao nhiêu, bỏ sót bao nhiêu. Tài liệu này quy định cách đo, và cách thử xem một mô hình học máy có làm tốt hơn không.

Người làm: Nguyễn Lê Quân. Trạng thái (02/12): code đã sửa theo đặc tả này. Mô hình học trên nhãn Gemini của video train (`src/models/spam/train.py --gemini`). Luật đo trên nhãn người của **mẫu A**, vì mẫu gộp chưa có (xem mục 2).

## 1. Đo cái gì

- **Spam thật** là bình luận người gán ghi mục đích `quang_cao`. Bộ nhãn chốt gộp quảng cáo, mời liên hệ, lừa đảo, cờ bạc vào nhãn này. Bình luận xin quà dưới video minigame (`minigame`) không phải spam.
- **"Không phải tiếng Việt" thật** là cột `tieng_viet = khong` trên phiếu. Không gộp với spam: bình luận tiếng Anh không phải là spam.
- Spam rất hiếm, nên không dùng độ chính xác chung (accuracy): luật nói "không có gì là spam" cũng đúng gần 100%. Thay vào đó đo hai điều:
  - **precision**: luật gắn cờ thì đúng bao nhiêu phần trăm;
  - **recall**: trong mọi spam thật, luật bắt được bao nhiêu phần trăm.

## 2. Nhãn dùng để đo và để học

**Để đo (theo kế hoạch):** nhãn người của mẫu gộp, lấy từ video test ([đặc tả gán nhãn mục 4](../3-gan-nhan/dac-ta.md#4-mẫu-người-gán-gộp)). Mẫu có ba tầng dành riêng cho việc này: tầng 1 là bình luận luật gắn cờ spam, tầng 2 là bình luận luật cho là không phải tiếng Việt, tầng 3 là bình luận Gemini nghi là spam hay ngoại ngữ mà luật bỏ qua. Mỗi bình luận có trọng số theo tầng.

**Để đo (đang dùng, 02/12):** mẫu gộp chưa có code lấy mẫu, và tập test của nhóm chưa xong. Vì vậy luật đo trên nhãn người của **mẫu A** (lấy ngày 26/11, seed `20261120`; tầng A1 là bình luận luật gắn cờ spam, A2 là bình luận luật cho là không phải tiếng Việt, A3 là phần còn lại). Đo luật bằng mẫu A vẫn đúng, vì luật không học từ dữ liệu nào, và mẫu A có tầng dành riêng cho spam và ngoại ngữ. Riêng mô hình học máy thì chỉ chấm trên phần mẫu A thuộc video test, để không chấm trên video nó đã học. Khi có mẫu gộp thì chạy lại và thay số.

**Để học:** nhãn Gemini của video train (mục đích `quang_cao`, cột `tieng_viet`). File nhãn Gemini có dạng phiếu (CSV hoặc .xlsx, cùng cột với phiếu gán nhãn), đặt trong `data/labels/gemini/`, không đặt trong `data/labels/phieu/`. Đọc bằng `src/labeling/gemini_labels.py`. Các dòng sau bị bỏ và được đếm theo lý do: thiếu `comment_id` hay `video_id`, trùng `comment_id`, bình luận rỗng, có lỗi công thức Excel `#ERROR!`, `tieng_viet` không phải `co`/`khong` (nhận cả `c`/`k`). Nhãn Gemini của video test không dùng.

640 nhãn LLM làm ngày 17/11 trên dữ liệu cũ không dùng nữa; xem lại ở commit `f26bd6b` nếu cần.

## 3. Đo luật

Lệnh: `python -m src.labeling.estimate`, sau khi đã gộp phiếu và phân xử. Phiếu mẫu A chỉ về được một phần thì trọng số mỗi tầng tính trên số bình luận đã có nhãn của tầng đó.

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
4. **Chấm một lần trên mẫu người gán** (hiện là mẫu A, chỉ phần thuộc video test): luật, mô hình, và cách kết hợp (luật gắn cờ và mô hình cũng đồng ý). Báo precision, recall, F1 quy về cả dữ liệu, khoảng tin cậy, và kiểm định McNemar giữa luật với mô hình. Nếu mẫu có dưới 20 bình luận spam thật thì không đủ để so: chỉ báo cáo luật.
5. Kết quả ghi ở `data/labels/spam_ml_eval.json`; mô hình ở `artifacts/spam/spam-ml.joblib` (ngoài git).

## 5. Khi nào thay luật

- Khoảng tin cậy của mô hình chồng lên khoảng tin cậy của luật: chưa đủ bằng chứng mô hình tốt hơn, **giữ luật**.
- Chỉ chọn mô hình (hay cách kết hợp) khi nó tốt hơn luật có ý nghĩa (McNemar p < 0,05, F1 quy về cả dữ liệu cao hơn) **và** precision không giảm quá 5 điểm phần trăm.
- Ghi quyết định và số đo vào [kế hoạch mục 4](../0-chung/ke-hoach.md#4-tiến-độ). Đổi luật thì sửa `flags.py`, đặc tả gắn cờ và test, tăng `PIPELINE_VERSION`.

## 6. Kết quả

Chờ chạy, cần nhãn người của mẫu gộp.

| Đại lượng | Ước lượng | Khoảng tin cậy 95% |
|---|---|---|
| Tỷ lệ spam (cả dữ liệu) | ___ | ___ |
| Tỷ lệ không phải tiếng Việt | ___ | ___ |
| Precision luật spam | ___ | ___ |
| Recall luật spam (cận dưới) | ___ (___) | ___ |
| Precision, recall luật tiếng Việt | ___ | ___ |
| Mô hình so với luật | ___ | ___ |
