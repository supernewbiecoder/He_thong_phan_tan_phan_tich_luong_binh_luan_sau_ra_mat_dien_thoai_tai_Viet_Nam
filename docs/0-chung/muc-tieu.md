# Mục tiêu và câu hỏi của đề tài

> Mục đích: Nói rõ đề tài làm để làm gì, phải giao ra cái gì, và từng câu hỏi cần trả lời: đo bằng gì, cần dữ liệu gì, ra kết quả gì, khi nào được kết luận; cập nhật lần cuối: 2026-12-06.

**Trạng thái (06/12, bản nộp):** phạm vi máy đã chốt ở mục 7 ([kế hoạch, quyết định 5](ke-hoach.md#3-quyết-định)). Tiến độ: [kế hoạch](ke-hoach.md).
- Mục 3–5 gọi máy vừa ra mắt là X, đời trước là P, hai đối thủ là R1, R2. Trong bản nộp: X là Galaxy S23 Ultra, P là Galaxy S22 Ultra, R1 là iPhone 14 Pro Max, R2 là Xiaomi 13 Ultra. Đây cũng là bộ máy code Q1–Q5 (Công việc 12) đọc ở `config/analysis.yaml`. Mọi máy khác vẫn được đếm và xem trên dashboard.
- Q3b (câu so sánh trực tiếp) và Q6 (tài khoản ảo) cắt khỏi bản nộp ([kế hoạch, quyết định 9](ke-hoach.md#3-quyết-định)). Phần viết về hai câu này ở mục 5 giữ lại để làm sau hạn.
- Mục 6 (quy ước thống kê, luật chọn mô hình) dùng cho mọi câu. Chỗ nào bản nộp chưa làm đủ thì mục 6 ghi ngay tại chỗ.

## 1. Bài toán

Một hãng điện thoại vừa ra mắt **máy X** và muốn biết người dùng Việt Nam đánh giá X thế nào so với đời trước và các đối thủ. Nhóm lấy bình luận tiếng Việt dưới các video review, đập hộp, so sánh trên YouTube để trả lời.

## 2. Mục đích

Kết quả phải giúp người làm sản phẩm và marketing của hãng trả lời được:

- X đang được đón nhận tốt hay dở, và đang tốt lên hay xấu đi qua từng tuần;
- người dùng thích gì, ghét gì ở X;
- X hơn, kém đối thủ ở điểm nào;
- điểm yếu của đời trước đã được sửa chưa;
- lỗi nào cần sửa trước;
- phần bình luận có bị tài khoản ảo làm méo hay không, để không ra quyết định dựa trên số liệu đã bị thao túng.

## 3. Mục tiêu (phải giao ra)

1. Trả lời Q1–Q5 cho **bộ trình bày sâu** ở mục 7 (X là Galaxy S23 Ultra). Mỗi kết luận kèm khoảng tin cậy, và chỉ đưa ra khi chênh lệch có ý nghĩa thống kê. Mọi máy khác được đếm và xem trên dashboard; ô dưới ngưỡng ghi "ít dữ liệu".
2. Mô hình gắn nhãn cho từng bình luận: các bộ (máy được nhắc, khía cạnh, khen/chê). Đo độ chính xác trên tập test gán tay, so với luật từ khóa làm mốc.
3. Q6: cắt khỏi bản nộp 06/12 (quyết định 9). Khi làm: tỷ lệ bình luận có dấu hiệu phối hợp, và kết quả Q1–Q5 lệch bao nhiêu khi bỏ chúng.
4. Dashboard và báo cáo. Mọi con số chạy lại được từ code trong repo, ghi rõ phiên bản dữ liệu.

## 4. Phạm vi

- **Bộ trình bày sâu (chốt 06/12, lý do ở mục 7):**
  - **X**: máy vừa ra mắt, là Galaxy S23 Ultra;
  - **P**: đời trước của X, là Galaxy S22 Ultra;
  - **R1, R2**: hai đối thủ cùng phân khúc, ra mắt gần cùng thời điểm, là iPhone 14 Pro Max và Xiaomi 13 Ultra.

  Bản đầu (20/11) định chọn trước một bộ 4 máy mới nhất, ví dụ S26 Ultra, S25 Ultra, iPhone 17 Pro Max, Xiaomi 17 Ultra. Ngày 26/11 trưởng nhóm bỏ cách đó: máy nào đủ dữ liệu thì phân tích.
- **Cửa sổ:** 4 tuần kể từ `launch_date` của từng máy. `launch_date` là ngày công bố đầu tiên (toàn cầu, hoặc Trung Quốc với máy ra mắt ở đó trước), không phải ngày bán ở Việt Nam.
- **Nguồn:** YouTube. Nguồn khác là Công việc 15.
- **11 khía cạnh** (bộ nhãn chốt 26/11): Pin & sạc, Màn hình, Hiệu năng (gồm nóng máy), Camera, Thiết kế, Độ bền, Phần mềm, Phần cứng khác (gồm loa, mic), Giá, Mua bán, Bảo hành & sửa chữa. Thêm hai nhãn ngoài khía cạnh: cả máy (`may_chung`), hãng và người dùng (`hang_nguoi_dung`). Mã và định nghĩa ở [thiết kế dữ liệu](thiet-ke-du-lieu.md#danh-mục-mã) và [đặc tả bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md#8-bộ-nhãn-chốt-b8-2611).
- **Đơn vị đếm:** bộ (bình luận, máy, khía cạnh): một bình luận nói về một khía cạnh của một máy. Chốt 20/11 (phương án A); trước đó đơn vị là mệnh đề.
  - "Cam đẹp nhưng pin yếu" là 2 đơn vị: Camera–khen, Pin–chê.
  - "Pin tốt, pin trâu, sạc nhanh" là **1** đơn vị Pin–khen, không phải 3: người viết nhiều dấu phẩy không được nhiều phiếu hơn.
  - Vừa khen vừa chê cùng khía cạnh ("cam ngày đẹp, đêm kém") tính 1 khen và 1 chê.
- **Máy được tính:** máy mà nhận xét nhắc tới, xét cả bình luận, không phải máy của video. Dưới video S26 Ultra, "iPhone thì pin trâu, camera đẹp" tính cả pin lẫn camera cho iPhone.
- **Ngoài phạm vi:**
  - hình ảnh, âm thanh, nội dung của video;
  - bình luận không phải tiếng Việt;
  - tên thật người bình luận (chỉ dùng `author_hash`).

## 5. Các câu hỏi

| # | Câu hỏi | Đầu ra chính |
|---|---|---|
| Q1 | X được đón nhận tốt hay dở? | Net cảm xúc theo tuần, 4 máy |
| Q2 | X có ưu, nhược điểm gì? | % khen/chê theo 11 khía cạnh của X, kèm bình luận thật |
| Q3 | So với đối thủ, X mạnh, yếu ở đâu? | Ma trận khía cạnh × máy (Q3a); tỷ lệ thắng trong câu so sánh trực tiếp (Q3b, cắt khỏi bản nộp) |
| Q4 | Đời trước bị chê gì, đời này đã sửa chưa? | % chê từng khía cạnh, P → X |
| Q5 | Lỗi gì cần sửa, sửa cái nào trước? | Bảng lời chê do người đã dùng báo, theo khía cạnh (chờ bộ loại lỗi), xếp ưu tiên |
| Q6 | Có tài khoản ảo seeding, quậy phá không, và nó làm lệch kết quả bao nhiêu? (cắt khỏi bản nộp) | Tỷ lệ bình luận nghi vấn; Q1–Q5 khi giữ và khi bỏ chúng |

### Q1. X được đón nhận tốt hay dở?

| | |
|---|---|
| **Ý nghĩa** | Nhìn tổng thể, người dùng khen hay chê X nhiều hơn, so với P, R1, R2, và thay đổi qua từng tuần |
| **Đo bằng** | Net cảm xúc theo (máy, tuần 1–4), gộp mọi khía cạnh |
| **Đầu ra** | Biểu đồ đường 4 tuần, mỗi máy một đường, có dải khoảng tin cậy; bảng Net cả 4 tuần |
| **Kết luận khi** | "X được đón nhận tốt/kém hơn R1" chỉ khi chênh lệch có ý nghĩa; không thì ghi "chưa đủ bằng chứng" |

### Q2. X có ưu, nhược điểm gì?

| | |
|---|---|
| **Ý nghĩa** | Trong 11 khía cạnh của X, cái nào được khen nhiều (ưu), cái nào bị chê nhiều (nhược). Chỉ xét X |
| **Đo bằng** | % khen, % chê theo khía cạnh, với máy được nhắc là X |
| **Đầu ra** | Thanh hai chiều (chê bên trái, khen bên phải), sắp theo Net; 2–3 bình luận mẫu mỗi khía cạnh, có người duyệt trước khi đưa vào báo cáo |
| **Kết luận khi** | Nhược điểm là khía cạnh có % chê cao hơn mức chê chung của X một cách có ý nghĩa; ưu điểm thì ngược lại |

### Q3. So với đối thủ, X mạnh, yếu ở đâu?

| | |
|---|---|
| **Ý nghĩa** | X hơn hay kém từng đối thủ ở khía cạnh nào |
| **Đo bằng** | (a) % khen của 11 khía cạnh × 4 máy. (b) Câu so sánh trực tiếp, vd "S23U chụp đêm hơn iPhone": % X thắng theo khía cạnh. Phần (b) cắt khỏi bản nộp: bước suy luận chưa ghi máy được so sánh (`compare_with`) |
| **Đầu ra** | Bảng tô màu khía cạnh × máy; thanh 100% "X thắng / đối thủ thắng" kèm số câu |
| **Kết luận khi** | Ô tốt nhất chỉ in đậm khi hơn có ý nghĩa; không có ý nghĩa thì ghi "chưa phân định" |

### Q4. Đời trước bị chê gì, đời này đã sửa chưa?

| | |
|---|---|
| **Ý nghĩa** | Điểm yếu của P có còn ở X không |
| **Đo bằng** | % chê từng khía cạnh của P và của X, cùng công thức với Q2 |
| **Đầu ra** | Biểu đồ dốc: mỗi khía cạnh một đường P → X, đường có ý nghĩa vẽ đậm |
| **Kết luận khi** | Chỉ dùng 3 nhãn: "Đã cải thiện" (giảm có ý nghĩa), "Tệ hơn" (tăng có ý nghĩa), "Chưa đủ bằng chứng" |
| **Đối chứng** | So thêm một cặp đời máy khác (vd iPhone 16 → 17). Cặp đối chứng thay đổi y hệt thì đó là xu hướng chung, không phải công riêng của X |

### Q5. Lỗi gì cần sửa, sửa cái nào trước?

| | |
|---|---|
| **Ý nghĩa** | Lỗi kỹ thuật do **người đã dùng X** báo, xếp ưu tiên cho đội kỹ thuật |
| **Đo bằng** | Mỗi khía cạnh: số lời chê do người đã dùng X viết (`is_owner = true`, `tieu_cuc`), và tỷ lệ nửa đầu so với nửa sau cửa sổ. Bộ loại lỗi chưa chốt (việc 4.4 trong [kế hoạch](ke-hoach.md#gđ4-sau-absa)); có bộ đó thì Q5 đổi lại theo loại lỗi |
| **Đầu ra** | Bảng: khía cạnh · số lần nhắc · tăng/giảm · mức ưu tiên · bình luận mẫu |
| **Luật ưu tiên** | P1: từ 20 lần nhắc và tăng có ý nghĩa. P2: từ 20 lần nhắc, xu hướng không có ý nghĩa. P3: dưới 20 lần ("theo dõi, chưa đủ dữ liệu"). Ngưỡng 20 chốt lại sau khi biết số thật |
| **Rủi ro** | Cửa sổ tính từ ngày công bố toàn cầu, nên trong 4 tuần đầu có thể rất ít người ở Việt Nam đã dùng máy |

### Q6. Có tài khoản ảo seeding, quậy phá không? (cắt khỏi bản nộp 06/12)

Phần dưới là thiết kế để làm sau hạn nộp. Bản nộp không có số Q6 ([kế hoạch, quyết định 9 và 15](ke-hoach.md#3-quyết-định)).


| | |
|---|---|
| **Ý nghĩa** | Phần bình luận có dấu hiệu phối hợp chiếm bao nhiêu, và nó làm méo kết quả Q1–Q5 tới đâu |
| **Đo bằng** | Bình luận gắn cờ khi: cùng một câu từ nhiều tài khoản; đăng dồn trong vài phút; tài khoản tạo ngay trước ngày ra mắt; một tài khoản dán cùng câu lên nhiều video. Tỷ lệ gắn cờ theo máy, tuần; Net của X khi giữ và khi bỏ chúng |
| **Đầu ra** | Bảng tỷ lệ nghi vấn; phép thử độ nhạy của Q1–Q5; độ chính xác của luật gắn cờ, đo bằng cách duyệt tay các trường hợp bị gắn cờ |
| **Kết luận khi** | Chỉ dùng từ "dấu hiệu". Không ghi hãng nào "thuê bot": dữ liệu không nối được tài khoản với công ty, viết vậy là cáo buộc không có căn cứ |

## 6. Quy ước dùng chung cho mọi câu

- Chỉ đếm các đơn vị có máy được nhắc thuộc máy đang xét (bộ trình bày sâu ở mục 7, hoặc máy đang chọn trên dashboard), nằm trong cửa sổ, của bình luận không phải spam.
- **% khen** = khen / (khen + chê); **% chê** = chê / (khen + chê); **Net** = % khen − % chê, từ −100 tới +100. Nhận xét trung tính không vào mẫu số, chỉ báo cáo số lượng kèm theo.
- Ô có khen + chê dưới 30 thì ghi "ít dữ liệu", không kết luận.
- Mọi tỷ lệ kèm khoảng tin cậy 95%, tính bằng cách rút lại theo video (bootstrap theo video), vì các bình luận cùng video không độc lập.
- Một câu hỏi có nhiều phép kiểm định thì hiệu chỉnh Holm trong câu đó; mức ý nghĩa 0,05 sau hiệu chỉnh.
- Không có ý nghĩa thì viết "chưa đủ bằng chứng", **không** viết "bằng nhau". Không ngoại suy, không dự báo từ vài điểm dữ liệu.
- **Sai số của mô hình (thêm 20/11).** Bootstrap theo video chỉ tính sai số do lấy mẫu; nó coi nhãn của mô hình là đúng. Vì vậy:
  - Công việc 7 đo ma trận nhầm lẫn trên tập test người gán, **theo từng máy × khía cạnh**;
  - mỗi kết luận Q2–Q4 phải qua phép kiểm: chỉnh tỷ lệ khen/chê theo ma trận đó, kết luận còn đứng không;
  - không đứng thì ghi "chưa đủ bằng chứng". Mô hình bắt chê ở máy này kém hơn ở máy kia sẽ làm lệch Q3 một cách có hệ thống.
  - **Bản nộp 06/12 chưa làm phép kiểm này.** Lần chấm test đã ghi bảng nhầm lẫn theo (máy của video, nhãn chiều 2), nhưng chưa ai dùng nó chỉnh tỷ lệ. Vì vậy dashboard ghi kiểm định là "sơ bộ" ([kế hoạch, việc sau hạn nộp](ke-hoach.md#làm-gì-sau-hạn-nộp)).
- **Độ nhạy (thêm 20/11).** Mỗi kết luận chạy lại khi:
  - bỏ video lớn nhất, kênh lớn nhất;
  - mỗi tác giả chỉ tính một phiếu;
  - chỉ lấy bình luận gốc, bỏ reply;
  - bỏ video tặng quà;
  - bỏ bình luận bị gắn cờ Q6.

  Kết luận đổi chiều ở phép nào thì ghi rõ trong báo cáo. Riêng Q6: thêm bình luận giả lập để biết cần bao nhiêu bình luận seeding thì kết luận đảo chiều.

  **Bản nộp 06/12** chưa chạy các phép này cho từng kết luận Q1–Q5. Bước khai thác thêm mới đếm lại Net của mọi máy theo vài cách (mỗi tác giả một phiếu, bỏ tài khoản mới, theo lượt thích) làm số liệu minh họa ([kế hoạch, quyết định 16](ke-hoach.md#3-quyết-định)). Phép "bỏ bình luận bị gắn cờ Q6" chưa làm được vì Q6 bị cắt.
- **Chọn mô hình (thêm 20/11).** Chọn mô hình **đơn giản nhất** mà kết luận Q1–Q5 không khác kết luận của mô hình tốt nhất. F1 cao hơn mà kết luận không đổi thì không cần mô hình phức tạp hơn.
  - **Bản nộp 06/12 chưa áp dụng được luật này.** Máy chạy chuỗi không có file mô hình TF-IDF đã huấn luyện, nên không chạy được Q1–Q5 bằng TF-IDF để so kết luận. Nhóm chọn PhoBERT theo điểm trên tập test và ghi rõ chỗ lệch này ([kế hoạch, quyết định 13](ke-hoach.md#3-quyết-định)).

Dữ liệu mỗi câu cần lấy từ bảng nào: [thiết kế dữ liệu mục 8](thiet-ke-du-lieu.md#8-câu-hỏi--dữ-liệu). Số liệu mô tả dữ liệu (số bình luận, độ dài, ngôn ngữ, thời gian…) không phải câu hỏi chính. Chúng nằm ở bước kiểm tra dữ liệu gốc (`notebooks/1_raw_audit.ipynb`) và đưa vào phụ lục báo cáo.

## 7. Phạm vi máy (chốt 06/12)

Ngày 26/11 trưởng nhóm bỏ bộ 4 máy chọn trước: máy nào đủ dữ liệu thì phân tích. Ngày 06/12 trưởng nhóm giao chốt phạm vi ([kế hoạch, quyết định 5](ke-hoach.md#3-quyết-định)). Chốt ba điều:

1. **Mọi máy đều được đếm.** Dashboard cho chọn mọi máy trong danh mục. Ô có khen cộng chê dưới 30 ghi "ít dữ liệu", không kết luận (mục 6).
2. **Một bộ được kiểm định đầy đủ** (bootstrap theo video, hiệu chỉnh Holm): X = Galaxy S23 Ultra (`s23u`), P = Galaxy S22 Ultra (`s22u`), R1 = iPhone 14 Pro Max (`ip14prm`), R2 = Xiaomi 13 Ultra (`xiaomi13u`). Bộ này đã nằm sẵn ở `config/analysis.yaml`, nên không phải sửa code.
3. **So nhiều máy theo khía cạnh** chỉ dùng các máy đủ dữ liệu ở từ 6 khía cạnh trở lên. Có 25 máy như vậy.

**Vì sao chọn bộ này.** Bảng dưới lấy từ `data/kham_pha/kham_pha.json`, phần `data_sufficiency` (bước khai thác thêm `explore-1.0`, nhãn `absa-phobert-v1.0`, chạy ngày 06/12). Đây là **số liệu minh họa**: nhãn mô hình đã chấm trên tập test, nhưng chưa kiểm sai số theo từng máy. Ngưỡng một máy "đủ cho Q1": từ 30 lượt khen cộng chê, từ 20 video, từ 20 video hiệu dụng. Cả ba là ngưỡng của code Q1–Q5 (`InferenceSettings` ở `src/analysis/questions.py`: `min_count = 30`, `min_videos = 20` áp cho cả số video lẫn số video hiệu dụng). "Video hiệu dụng" bằng (tổng lượt)² chia cho tổng bình phương số lượt của từng video. Nó đo độ dồn: 50 video mà gần hết lượt nằm ở 2 video thì chỉ như có khoảng 2 video. Bootstrap theo video cần nhiều video thật sự đóng góp thì khoảng tin cậy mới đáng tin.

| Máy | Vai trò | Lượt khen + chê | Video | Video hiệu dụng | Đủ cho Q1? | Số khía cạnh đủ |
|---|---|---|---|---|---|---|
| Galaxy S23 Ultra | X | 14.475 | 522 | 82,9 | Đủ, cả hai nửa tháng | 9/11 |
| iPhone 14 Pro Max | R1 | 13.564 | 490 | 73,3 | Đủ, cả hai nửa tháng | 10/11 |
| Galaxy S22 Ultra | P | 4.372 | 386 | 71,2 | Đủ cả tháng, không đủ từng nửa | 10/11 |
| Xiaomi 13 Ultra | R2 | 1.622 | 53 | 18,7 | Không (dưới 20 video hiệu dụng) | 0/11 |
| Google Pixel 7 Pro | đối thủ khai trong danh mục | 1.345 | 42 | 11,0 | Không | |
| Oppo Find X6 Pro | đối thủ khai trong danh mục | 626 | 42 | 7,0 | Không | |
| Vivo X90 Pro Plus | đối thủ khai trong danh mục | 288 | 12 | 3,2 | Không | |

Đọc bảng:
- S23 Ultra có nhiều lượt khen chê nhất kho, và là một trong 6 máy đủ dữ liệu ở cả hai nửa của tháng đầu. Trong 137 máy, 43 máy đủ cho Q1 gộp cả tháng, chỉ 1 máy đủ ở cả 4 tuần.
- Đời trước S22 Ultra đủ cho Q4.
- Danh mục máy (`config/pipeline.yaml`) khai 5 đối thủ cho S23 Ultra. Chỉ iPhone 14 Pro Max đủ ngưỡng. Xiaomi 13 Ultra gần ngưỡng nhất nên được giữ làm R2, nhưng mọi phép so với Xiaomi chỉ là mô tả.
- Chọn một máy đời 2023 thay vì máy mới nhất là vì máy mới nhất chưa đủ dữ liệu theo khía cạnh. Đổi lại, kết luận nói về giai đoạn ra mắt năm 2023, không nói về thị trường hiện nay.

Bảng cũ của bản đề xuất 26/11 (mỗi máy đủ dữ liệu đều trả lời Q1–Q6) không dùng nữa. Bản gốc ở commit `21f6001`.
