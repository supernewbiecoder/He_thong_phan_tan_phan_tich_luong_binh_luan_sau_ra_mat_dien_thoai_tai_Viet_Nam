# Đặc tả gán nhãn

> Mục đích: Nhãn của dự án lấy từ đâu (Gemini cho huấn luyện, người gán cho tập test), lấy mẫu người gán thế nào, gán đôi, phân xử, đo đồng thuận, và tính tỷ lệ kèm khoảng tin cậy từ nhãn người; cập nhật lần cuối: 2026-12-02.

Muốn dạy máy nhận ra khía cạnh và khen chê, phải có nhiều bình luận đã gắn nhãn để nó học. Muốn biết nó học có đúng không, phải có thêm một bộ bình luận đã biết đáp án để chấm. Hai việc này cần hai loại nhãn khác nhau, và tài liệu này quy định cả hai. Định nghĩa từng nhãn nằm ở [đặc tả bộ nhãn](dac-ta-bo-nhan.md); cách gán một bình luận cụ thể nằm ở [hướng dẫn gán chính thức](huong-dan-gan-nhan-chinh-thuc.md).

Trạng thái (30/11): nhãn Gemini đã có, chưa có hồ sơ. Phần người gán chưa bắt đầu. Code xuất phiếu, kiểm và gộp phiếu dùng được; code lấy mẫu theo thiết kế ở mục 4 chưa viết (mục 10).

## 1. Vì sao cần nhãn người

Code đã chạy được cả chuỗi bằng luật từ khóa tạm thời `rule-v1.1`, và nhóm đã có nhãn Gemini cho gần như toàn bộ dữ liệu. Nhưng chưa ai biết luật đúng bao nhiêu, Gemini đúng bao nhiêu. Không thể dùng Gemini để chấm chính Gemini, cũng không thể dùng mô hình để chấm chính nó. Cần một mốc độc lập, và mốc đó là nhãn do người gán.

Nhãn người dùng vào ba việc:
1. Chấm nhãn Gemini, luật mốc và các mô hình: đoán khía cạnh, khen chê đúng bao nhiêu.
2. Chấm luật lọc spam và luật nhận tiếng Việt, đồng thời ước lượng cả bộ dữ liệu có bao nhiêu spam, bao nhiêu bình luận không liên quan, bao nhiêu không phải tiếng Việt.
3. Sau này, khi trả lời Q1–Q6, đo xem sai số của mô hình có làm đổi kết luận không ([muc-tieu.md mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)).

## 2. Hai nguồn nhãn

**Nhãn Gemini** (`label_source = "llm"`): Gemini gán theo hướng dẫn gán chính thức cho khoảng 400 nghìn bình luận. Đây là dữ liệu để huấn luyện mô hình. Khi huấn luyện chỉ dùng bình luận thuộc video train, và nhãn này không bao giờ được dùng làm đáp án.

**Nhãn người** (`label_source = "human"`): cả nhóm gán tay khoảng 1.000 bình luận, lấy từ video test. Đây là đáp án để chấm. Mỗi bình luận do hai người gán độc lập, chỗ nào lệch thì người thứ ba quyết. Trước đó cả nhóm gán chung 50 bình luận của video train để thống nhất cách hiểu (đợt hiệu chỉnh).

Kế hoạch cũ (20/11) có hai mẫu người gán: mẫu A lấy từ dữ liệu chưa lọc, để đo luật lọc spam; mẫu B lấy từ dữ liệu đã lọc, để làm tập test. Ngày 30/11 nhóm gộp làm một. Lý do: nay đã có nhãn Gemini cho mọi bình luận, nên có thể chọn mẫu một cách có chủ đích ngay trên dữ liệu chưa lọc. Một mẫu chọn khéo làm được cả hai việc, và bớt cho nhóm một đợt gán.

## 3. Nhãn LLM (Gemini)

**Phải ghi lại lần gán.** Nhãn LLM chỉ dùng được khi biết nó sinh ra thế nào. Với mỗi lần gán, ghi: tên và phiên bản model, nhiệt độ, prompt đầy đủ, bản hướng dẫn gán đã đưa vào prompt (`guideline_version`), ngày chạy, số bình luận gửi đi và nhận về, cùng đầu ra thô kèm SHA-256. Khi Google đổi phiên bản model, không ai chạy lại ra y hệt được nữa, nên đầu ra thô là thứ duy nhất để kiểm lại. Chỉ gửi chữ của bình luận (và bình luận cha), không gửi thông tin người viết ([AGENTS.md](../../AGENTS.md) mục 3). Lần gán khoảng 400 nghìn bình luận hiện chưa có hồ sơ: ___ (chờ điền).

**Đưa về định dạng chung.** Nhãn Gemini ghi theo đúng các cột mà người gán điền trên phiếu (mục 5), để đọc được bằng cùng bộ kiểm phiếu `src/labeling/check_sheet.py`. Đọc xong thì ghi ra `data/labels/llm/<lần gán>/nhan_llm.jsonl`, cùng định dạng với nhãn người đã gộp, thêm `label_source = "llm"`, `annotator` là tên model và `guideline_version`.

Không để nhãn Gemini trong `data/labels/phieu/`, và không ghi mã người gán (`n01`…`n11`) vào cột `nguoi_gan`. Lệnh gộp phiếu coi mọi phiếu trong thư mục đó là của người, nên nhãn Gemini đặt nhầm chỗ sẽ thành "nhãn người" và lọt vào đáp án.

**Làm sạch trước khi dùng (`src/labeling/clean_llm.py`, `clean-1.0`).** Đọc file CSV nhãn LLM đã gộp, bỏ dòng rỗng và dòng trùng `comment_id`, sửa các chỗ chắc chắn (bỏ dấu cách trong `ten_may` và sau `@`, đổi `tieng_viet = k` thành `khong`, đổi dòng chỉ ghi tên hãng ở `ten_may` thành `chi_hang`), rồi kiểm bằng `src/labeling/check_sheet.py`. Dòng chỉ sai phần nối máy (`bo_qua_may = True`) vẫn giữ khía cạnh và thái độ với cờ `may_hong = true`, phần máy bỏ trống; dòng sai nhãn hay mâu thuẫn thái độ bị ghi riêng vào `bi_bo.csv`. Gắn cờ nghi vấn (`nghi_van`: `tl_khong_chu`, `da_dung_khong_chu`, `cau_ngan_D`, `khac_da_so`, `bl_khong_da_dung`, `ss_thieu_ben_hon`, `minigame_D`), xuất `nhan_sach.jsonl`, bảng phẳng `nhan_sach.csv` và `bao_cao.json` vào `data/labels/llm/lam_sach/`.

**Dùng thế nào.**
- Dữ liệu huấn luyện và validation chỉ lấy bình luận thuộc video train, theo file chia video `split.json`.
- Validation chia theo video chứ không chia theo bình luận. Bình luận giống hệt nhau (câu mẫu xin quà, câu đăng lại) chỉ được nằm ở một bên, không thì điểm validation cao giả.
- Nhãn Gemini của bình luận thuộc video test chỉ dùng vào hai việc: chọn mẫu người gán (mục 4) và đo chính Gemini.

**Đổi hướng dẫn thì gán lại.** Nếu đợt hiệu chỉnh làm đổi hướng dẫn gán (lên bản `v1.0`), phần nhãn Gemini bị ảnh hưởng phải gán lại. Không thì mô hình học theo một bản luật mà lại bị chấm theo bản luật khác.

**Điều đã biết về lần gán 400 nghìn.** Lần gán này làm trước khi sửa một chỗ lệch trong hướng dẫn gán (30/11). Trong hai phiếu thử do Gemini gán, bên hơn trong câu so sánh phần lớn được ghi bằng chữ tự do ở cột `ghi_chu`, và tên máy mỗi chỗ viết một kiểu, nhiều máy không có trong danh mục. Mô hình ABSA không dùng hai phần này. Trước khi dùng nhãn Gemini cho phần "máy nào" và cho Q3b thì phải chuẩn hóa tên máy và gán lại phần so sánh. Cần kiểm lại trên cả 400 nghìn nhãn.

## 4. Mẫu người gán gộp

**Lấy từ đâu.** Mọi bình luận thuộc video test (theo `split.json`) có chữ, kể cả spam và tiếng nước ngoài. Không lọc trước, vì một trong các việc của mẫu là đo luật lọc.

**Vì sao không lấy ngẫu nhiên.** Nhiều khía cạnh rất hiếm. Ví dụ `bao_hanh_sua_chua` chỉ chiếm 1,3% số bình luận về điện thoại ([báo cáo phân bố](../ho-so/kham-pha-nhan/bao-cao-phan-bo-nhan.md#2-nói-về-phần-nào-của-điện-thoại-nhiều-nhãn)). Muốn có 55 bình luận về bảo hành bằng cách bốc ngẫu nhiên thì phải bốc khoảng 4.200 bình luận về điện thoại. Vì vậy mẫu được chọn theo nhóm, gọi là **tầng**: chia bình luận thành nhiều tầng theo nhãn Gemini và theo cờ của luật lọc, rồi bốc ngẫu nhiên một số bình luận trong mỗi tầng. Tầng hiếm được bốc nhiều hơn tỷ lệ thật của nó. Mỗi bình luận mang một **trọng số** (tầng càng được bốc dày thì trọng số càng nhỏ), nên khi tính tỷ lệ cho cả dữ liệu, kết quả không bị lệch theo cách chọn.

**Các tầng.** Mỗi bình luận rơi vào đúng một tầng: xét từ trên xuống, gặp điều kiện đúng đầu tiên thì dừng.

| Tầng | Bình luận nào | Lấy khoảng | Để đo |
|---|---|---|---|
| 1 | Luật gắn cờ spam | 60 | Luật spam đúng bao nhiêu |
| 2 | Luật gắn cờ "không phải tiếng Việt" | 40 | Luật tiếng Việt đúng bao nhiêu |
| 3 | Gemini nói là spam (mục đích `quang_cao`) hay không phải tiếng Việt, mà luật bỏ qua | 40 | Spam, ngoại ngữ mà luật bỏ sót |
| 4–17 | Gemini gán ít nhất một nhãn chiều 2: xếp vào nhãn hiếm nhất mà bình luận có. Mỗi nhãn chiều 2 một tầng (11 khía cạnh, `may_chung`, `hang_nguoi_dung`, `khac`) | 55 mỗi tầng | Từng nhãn khía cạnh đúng bao nhiêu, khen chê đúng bao nhiêu |
| 18 | Gemini nói bình luận không về điện thoại | 80 | Khía cạnh mà Gemini và mô hình bỏ sót |
| 19 | Nhãn Gemini đọc không được | 20, hay lấy hết nếu ít hơn | |

Tổng khoảng 1.000 bình luận. Thêm mấy quy định:
- "Hiếm nhất" tính theo số bình luận Gemini gán nhãn đó trong phần video test.
- Tầng nào có ít bình luận hơn số định lấy thì lấy hết. Số lấy của từng tầng chốt lại khi biết cỡ thật, và ghi vào file mẫu.
- Mỗi video góp tối đa 15 bình luận, để mẫu không dồn vào vài video lớn. Vì giới hạn này, trọng số chỉ là gần đúng; báo cáo phải ghi rõ.
- Bốc ngẫu nhiên trong từng tầng với seed cố định. Ghi seed và SHA-256 của file tiền xử lý, file nhãn Gemini, file `split.json` vào file mẫu.
- Mọi bình luận gán đôi, phân xử xong thì khóa lại kèm SHA-256. Sửa nhãn sau khi khóa thì mọi mô hình phải chấm lại.

**Vì sao trọng số vẫn chưa cứu hết các nhãn hiếm.** Với nhãn hiếm, những ca Gemini bỏ sót nằm rải rác ở các tầng lớn và có trọng số lớn. Vì vậy ước lượng "Gemini bắt được bao nhiêu phần trăm" (recall) của nhãn hiếm sẽ có khoảng tin cậy rộng. Báo cáo đúng như vậy, không giấu.

**Đợt hiệu chỉnh 50 bình luận.** Lấy từ video train, theo cùng cách chia tầng, mỗi tầng ít nhất 2 bình luận nếu có. Cả nhóm cùng gán rồi họp thống nhất. Nhãn thống nhất của 50 bình luận này thành một tập dev nhỏ: dùng để chọn ngưỡng và xem lại mô hình, không bao giờ vào tập test.

## 5. Phiếu gán nhãn

Mỗi người gán một phiếu riêng. Phiếu là một bảng tính, xuất sẵn hai dạng: CSV (UTF-8) và Excel. Bản Excel có danh sách thả xuống cho các cột chọn một giá trị và gợi ý mã máy, kèm hai trang tra cứu: danh sách nhãn và danh mục máy (cũng xuất thành `danh_sach_nhan.csv`, `danh_muc_may.csv`). Người gán không xem phiếu của người kia cho tới khi cả hai xong. Cách điền và tự kiểm: [hướng dẫn gán chính thức mục 10](huong-dan-gan-nhan-chinh-thuc.md#10-phiếu-và-cách-làm).

| Cột | Ai điền | Nội dung |
|---|---|---|
| `stt`, `comment_id`, `video_id` | Script | Số thứ tự, mã bình luận, mã video |
| `may_video` | Script | Máy của video (trường `model`), không phải máy được nhắc |
| `la_reply` | Script | `co` nếu là trả lời của một bình luận khác |
| `binh_luan` | Script | Chữ của bình luận đã làm sạch; tên người được nhắc đã che thành `@[người dùng]` |
| `binh_luan_cha` | Script | Bình luận được trả lời (nếu là reply), cắt ở 600 ký tự, đã che tên |
| `nguoi_gan` | Người gán | Mã người gán, đã điền sẵn |
| `tieng_viet` | Người gán | `co` hay `khong`, gán đầu tiên |
| `lien_quan` | Người gán | Chiều 1: `D` `N` `B` `L` `X` |
| `noi_ve_thai_do` | Người gán | Chiều 2 và 4, vd `cam+-, gia0`; gọi tên hai máy thì thêm `@mã máy`; so sánh `pin=@s24u>ip15prm` |
| `muc_dich` | Người gán | Chiều 3, nhiều nhãn, vd `dg, hoi`; spam là `qc` |
| `da_dung`, `may_nhac`, `ten_may` | Người gán | Chiều 5, chiều 6 và mã máy |
| `chua_chac`, `ghi_chu` | Người gán | Chiều còn phân vân; chỗ khó, đề xuất sửa hướng dẫn |

Phiếu không có thông tin gì về người viết bình luận (`author_name`, `author_hash`). Phiếu cũng không có tầng, trọng số, cờ của luật hay nhãn Gemini, để người gán không bị dẫn dắt; các thông tin đó chỉ nằm trong file mẫu `data/labels/mau_gop.jsonl`.

Không đưa cho người gán phiếu đã điền sẵn nhãn Gemini để "sửa lại". Người ta có xu hướng giữ nguyên cái có sẵn, và khi đó đáp án nghiêng về phía Gemini, làm điểm của Gemini và của mô hình cao giả.

## 6. Quy trình

1. **Chuẩn bị:** có file chia video `split.json`, file tiền xử lý trên v4, hồ sơ và kết quả kiểm nhãn Gemini (mục 3), script lấy mẫu và kiểm phiếu (mục 10).
2. **Hiệu chỉnh:** cả nhóm gán 50 bình luận của video train. Tính mức đồng ý giữa người với người và giữa người với Gemini (mục 7). Họp về các chỗ lệch, sửa hướng dẫn, đặt tên bản mới là `v1.0`. Nếu đồng thuận chưa đạt ngưỡng thì làm thêm một vòng 50 bình luận khác.
3. **Gán lại bằng Gemini nếu cần:** hướng dẫn đổi ở bước 2 thì cho Gemini gán lại phần bị ảnh hưởng (mục 3).
4. **Gán mẫu gộp:** khoảng 1.000 bình luận, mỗi bình luận hai người gán độc lập; kiểm phiếu; phân xử; khóa lại.
5. **Đo:** tính các ước lượng ở mục 9; chấm luật, Gemini và mô hình bằng `evaluate.py` dùng chung.
6. **Báo cáo** vào `docs/3-gan-nhan/bao-cao.md`: mỗi người gán bao nhiêu, mức đồng thuận, các ước lượng, những chỗ hướng dẫn đã sửa.

Việc chia đều cho mọi người. Đo thời gian gán một bình luận ở đợt hiệu chỉnh, rồi dùng số đó để chia việc.

## 7. Đo đồng thuận

Hai người gán cùng một bình luận mà ra nhãn khác nhau là chuyện bình thường. Câu hỏi là khác nhau nhiều tới đâu. Với mỗi loại nhãn, báo cáo ba con số:
- **tỷ lệ đồng ý thô**: phần trăm ca hai người gán giống nhau;
- **Cohen's kappa**: tỷ lệ đồng ý sau khi trừ phần giống nhau do may rủi. Kappa từ 0,6 trở lên coi là khá;
- **phân bố nhãn của từng người**: để thấy ai hay gán lệch về phía nào.

Với nhãn hiếm như spam, kappa dao động mạnh, nên báo thêm tỷ lệ đồng ý dương: số ca cả hai cùng gán nhãn đó, chia cho số ca có ít nhất một người gán.

| Loại nhãn | So trên đơn vị nào | Chỉ số |
|---|---|---|
| `tieng_viet`, spam (`muc_dich` có `quang_cao`), `lien_quan`, `da_dung`, `may_nhac` | bình luận | đồng ý thô, kappa; spam thêm đồng ý dương |
| Có nhắc một nhãn chiều 2 hay không | (bình luận, nhãn chiều 2), bỏ qua máy | kappa từng nhãn, đồng ý dương |
| Khen chê | (bình luận, nhãn chiều 2) mà cả hai cùng gán | kappa |
| Máy | các bộ nhãn khớp nhau về khía cạnh và khen chê | đồng ý thô |
| Bên hơn trong so sánh | các bộ nhãn khớp nhau | đồng ý thô (thường ít ca, chỉ báo số) |

**Ngưỡng:** kappa ≥ 0,6 cho "có nhắc nhãn chiều 2" và cho khen chê. Chưa đạt thì dừng, sửa hướng dẫn, hiệu chỉnh lại, chưa gán tiếp. Kappa cao chỉ cho thấy hai người nhất quán với nhau, không chứng minh nhãn đúng, nên vẫn phải đọc các ca lệch.

Trên đợt hiệu chỉnh và trên mẫu gộp, báo thêm kappa giữa nhãn người (sau phân xử) và nhãn Gemini. Đặt cạnh kappa người–người để biết Gemini gán gần mức người tới đâu.

## 8. Phân xử và nhãn chuẩn

- Lệnh `python -m src.labeling.check_sheet gop` gộp mọi phiếu. Bình luận nào hai người gán khớp nhau thì nhãn đó thành **nhãn chuẩn**. Chỗ nào lệch thì được ghi vào sổ phân xử `data/labels/so_phan_xu.csv`.
- Mỗi bình luận có chỗ lệch do một người thứ ba (không phải một trong hai người gán) đọc cả hai phiếu và quyết. Người đó điền các cột `px_*` trong sổ rồi chạy lại lệnh gộp. Kết quả phân xử là nhãn chuẩn.
- Ghi lại từng chỗ lệch và cách quyết. Một kiểu lệch lặp lại từ 3 lần thì thêm ví dụ vào hướng dẫn gán.
- Nhãn chuẩn được ghi ra bảng `gold_labels` theo đúng [thiết kế dữ liệu mục 7](../0-chung/thiet-ke-du-lieu.md#7-gold_labels):
  - mỗi bộ (bình luận, máy, nhãn chiều 2) một dòng, gồm `clause_id = <comment_id>#<mệnh đề làm bằng chứng>`, `aspects = [{aspect, sentiment}]` theo mã của contract v3, cùng `target_model`, `is_owner`, `model_mention`, `compare_with`, `compare_winner` (lấy từ cách ghi `@a>b`, `@a~b`);
  - `split` là `test` cho mẫu gộp, `train` cho 50 bình luận hiệu chỉnh;
  - `label_source = "human"`, `annotator` là người phân xử hoặc người gán.
- `target_model` lấy theo cột `ten_may` và cách ghi `@mã máy`; phần ghi `@?` (không thuộc máy nào được gọi tên, [đặc tả bộ nhãn mục 8.1](dac-ta-bo-nhan.md#81-cách-ghi-nhãn-khi-gán-chính-thức-trưởng-nhóm-duyệt-2611)) thì để trống. Bình luận không gọi tên máy nào thì để trống: người gán không đoán theo video (hướng dẫn gán mục 9). Có coi những bình luận này là nói về máy của video hay không là việc của lúc phân tích (quyết định 2 trong kế hoạch).
- Các nhãn của cả bình luận (`tieng_viet`, `lien_quan`, `muc_dich`, `da_dung`, `may_nhac`, `ten_may`) không nằm trong `gold_labels`. Chúng ghi riêng ở `data/labels/nhan_binh_luan.jsonl`, mỗi bình luận một dòng, kèm cột `noi_ve` để dựng `gold_labels`.

## 9. Ước lượng và đo từ mẫu gộp

**Ước lượng tỷ lệ cho cả dữ liệu** (tỷ lệ spam, không liên quan, không phải tiếng Việt, có nhắc ít nhất một nhãn chiều 2). Ý tưởng: tính tỷ lệ trong từng tầng, rồi cộng lại theo độ lớn thật của tầng:

```text
p̂ = Σ_h W_h · p̂_h                          W_h = N_h / N  (N_h: số bình luận của tầng h trong khung)
Var(p̂) = Σ_h W_h² · p̂_h (1 − p̂_h) / n_h · (1 − n_h / N_h)
khoảng tin cậy 95%: p̂ ± 1,96 · √Var(p̂)
```

- Tầng có tỷ lệ bằng 0 hoặc 1, hay có dưới 5 ca, thì tính khoảng tin cậy bằng bootstrap phân tầng theo video (2.000 lần), không dùng công thức gần đúng ở trên.
- Mẫu chỉ lấy từ video test, nhưng video test là một phần video được chọn ngẫu nhiên, nên ước lượng vẫn đại diện cho cả dữ liệu. Bình luận cùng video giống nhau hơn bình luận ngẫu nhiên, nên khoảng tin cậy chính tính bằng cách rút lại theo video (bootstrap theo video).
- **Spam thật** là bình luận người gán ghi mục đích `quang_cao` (`qc`). Bộ nhãn chốt gộp lừa đảo, cờ bạc vào đây.

**Đo luật lọc** (Công việc 11, [đặc tả spam](../4-mo-hinh/dac-ta-spam.md)):
- Luật spam đúng bao nhiêu khi nó gắn cờ (precision): tỷ lệ spam thật trong tầng 1. Luật tiếng Việt: tỷ lệ "không phải tiếng Việt" thật trong tầng 2.
- Luật bắt được bao nhiêu phần trăm spam thật (recall): tính có trọng số trên mọi tầng. Tầng 3 gom các ca Gemini nghi là spam mà luật bỏ qua, để có đủ ca mà tính.
- Báo thêm cận dưới của recall: tầng không thấy ca spam nào vẫn có thể có spam, nên khoảng tin cậy của recall sẽ rộng. Báo đúng như vậy.

**Chấm Gemini, luật mốc và mô hình:** precision, recall, F1 từng nhãn chiều 2 và cho khen chê, có trọng số tầng, bằng `evaluate.py` dùng chung (Công việc 7).

**Báo cáo:** bảng tỷ lệ kèm khoảng tin cậy; điểm của luật lọc; điểm của Gemini; mức đồng thuận (mục 7); 20–30 ví dụ luật và Gemini gán sai, chia theo nguyên nhân.

## 10. File và script

| File | Nội dung | Có chưa |
|---|---|---|
| `data/labels/split.json` | Video nào thuộc train, video nào thuộc test (trường `test_video_ids`), Công việc 7 | Có (01/12, `src/models/split.py`) |
| `data/labels/phieu_toan_bo/` | Phiếu của toàn bộ dữ liệu chia cho 11 người (mục 10.1), kèm `chia_viec.json` | Có code (`full_sheets.py`) |
| `data/labels/llm/<lần gán>/` | Nhãn Gemini: đầu ra thô, `nhan_llm.jsonl`, hồ sơ lần gán, kết quả kiểm | Nhãn có (ngoài git); hồ sơ và `nhan_llm.jsonl` chưa |
| `data/labels/mau_gop.jsonl` và manifest | Bình luận của mẫu gộp: tầng, trọng số, ai gán, cờ của luật, nhãn Gemini; seed và SHA-256 các file nguồn | Chưa |
| `data/labels/phieu/` | Phiếu trống: `hieu_chinh_50`, `mau_gop_<người gán>`, `danh_sach_nhan.csv`, `danh_muc_may.csv` | `sheet.py` xuất được phiếu, nhưng còn lấy theo mẫu A cũ |
| `data/labels/so_phan_xu.csv` | Chỗ lệch, cột `px_*` cho người phân xử | Có code (`check_sheet.py gop`) |
| `data/labels/nhan_binh_luan.jsonl`, `dong_thuan.json` | Nhãn chuẩn sau phân xử; đồng thuận mục 7 | Có code (`check_sheet.py gop`) |
| `data/labels/gold_labels.jsonl` | Bảng `gold_labels` | Chưa có code |
| `data/labels/uoc_luong.json` | Các ước lượng, điểm của luật ở mục 9 | Có code (`estimate.py`), nhưng còn đọc file mẫu A và ghi `uoc_luong_mau_a.json` |

| Script | Làm gì | Tình trạng |
|---|---|---|
| `src/labeling/sheet.py` | Lấy mẫu, đợt hiệu chỉnh, xuất phiếu; không ghi đè phiếu đã có người điền | **Phải sửa:** lấy mẫu gộp theo mục 4 thay cho mẫu A; hiệu chỉnh 50 lấy từ video train |
| `src/labeling/check_sheet.py` | `kiem`: bắt lỗi cú pháp, mã nhãn, `@mã máy`, các luật tự kiểm. `gop`: gộp phiếu, sổ phân xử, đồng thuận | Dùng được |
| `src/labeling/estimate.py`, `weighted_metrics.py` | Ước lượng và đo luật ở mục 9 | Công thức dùng được; phải đổi file đầu vào |
| `src/labeling/clean_llm.py` | Làm sạch nhãn LLM đã gộp, giữ khen chê của dòng chỉ hỏng phần máy, gắn cờ nghi vấn, ghi `nhan_sach.jsonl`, `nhan_sach.csv`, `bao_cao.json` | Có (02/12, `clean-1.0`) |
| Script ghi `gold_labels` | Từ `nhan_binh_luan.jsonl` | Chưa có |
| `src/labeling/full_sheets.py` | Xuất phiếu của toàn bộ dữ liệu cho 11 người (mục 10.1) | Có (01/12) |

### 10.1 Phiếu toàn bộ dữ liệu

Thêm ngày 01/12 theo yêu cầu của trưởng nhóm: chia mọi bình luận có chữ trong file tiền xử lý cho 11 người, mỗi người một phiếu Excel cùng cột với phiếu chính thức (mục 5), để gán lại toàn bộ.

- **Chia theo video:** mỗi video nằm trọn trong phiếu của một người, để reply và bình luận cha ở cùng chỗ. Video xếp từ nhiều bình luận tới ít, lần lượt giao cho người đang có ít bình luận nhất, nên số bình luận mỗi người gần bằng nhau. Không dùng số ngẫu nhiên: chạy lại trên cùng dữ liệu ra cùng cách chia.
- **Trong một phiếu:** bình luận xếp theo video, giữ thứ tự như trong file nguồn.
- **Không lọc** spam hay ngoại ngữ, vì luật lọc chưa đo; phiếu có cột `tieng_viet` và nhãn `qc` để gán.
- **Ghi ra** `data/labels/phieu_toan_bo/toan_bo_<người>.xlsx` và `chia_viec.json` (SHA-256 file nguồn, số video, số bình luận mỗi người, video của từng người). Không ghi vào `data/labels/phieu/`, vì lệnh gộp coi mọi phiếu ở đó là nhãn người. Phiếu đã có người điền thì không ghi đè, trừ khi thêm `--ghi-de`.
- **Nguồn gốc nhãn:** nếu phiếu được đưa cho LLM gán, file kết quả phải ghi người gán là tên model và xử lý như nhãn LLM (mục 3), không ghi mã `n01`…`n11`.

`data/` không vào git. Phiếu và nhãn chia sẻ qua kho chung của nhóm, kèm SHA-256 ghi trong báo cáo. Test của các script ở `tests/test_labeling_sheet.py`.
