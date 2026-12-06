# Báo cáo khai thác thêm từ dữ liệu bình luận

> Mục đích: Kết quả lần chạy đầu của các phép đo khai thác thêm trên kho v4 (like, chuỗi trả lời, người viết, tuổi tài khoản, kênh người viết, thời gian, giá, lên đời, cụm lời chê), không huấn luyện mô hình mới: số đo được, ý nghĩa cho các quyết định đang chờ, giới hạn; cập nhật lần cuối: 2026-12-06.

Q1–Q5 chỉ dùng một phần nhỏ của dữ liệu: máy nào, khía cạnh nào, khen hay chê. Mỗi bình luận còn mang nhiều thông tin chưa ai dùng tới: bao nhiêu người bấm like, ai trả lời ai, một người viết dưới video của những máy nào, tài khoản được tạo bao lâu rồi, kênh của người viết có bao nhiêu video và người đăng ký, viết lúc mấy giờ, trong chữ có nhắc giá hay chuyện đổi máy không. Báo cáo này rút các thông tin đó ra thành số. Nhóm có thể dùng số này cho bốn việc: chọn phạm vi phân tích ([quyết định 5](../0-chung/ke-hoach.md#3-quyết-định-đang-chờ-trưởng-nhóm)), làm bộ loại lỗi cho Q5 (việc 4.4 trong kế hoạch), thêm phép thử độ nhạy cho Q1–Q5, và viết báo cáo cuối kỳ.

Không phép đo nào cần huấn luyện mô hình mới. Luật tính từng số nằm ở [đặc tả khai thác thêm](dac-ta-kham-pha.md). Báo cáo có hai loại số:
- **Số đếm trực tiếp** (mục 2–4): chỉ dùng thông tin của bình luận, không dùng nhãn mô hình.
- **Số liệu minh họa** (mục 5–12): dùng nhãn PhoBERT `absa-phobert-v1.0`, chưa kiểm chứng trên nhãn người ([đánh giá PhoBERT](../4-mo-hinh/bao-cao-danh-gia-phobert.md)), hay dùng luật trên chữ chưa duyệt tay. Các số này cho thấy hướng, chưa đủ để kết luận.

Báo cáo không trích chữ bình luận nào. Muốn dẫn bình luận mẫu thì người duyệt tra chữ theo `comment_id` trong `data/kham_pha/mau_duyet.json` trước ([đặc tả mục 5](dac-ta-kham-pha.md#5-quyền-riêng-tư)).

## Tóm tắt

1. **Chỉ dòng cao cấp của Apple và Samsung đủ dữ liệu để so theo khía cạnh.** Theo đúng ngưỡng của code Q1–Q5, 43 trong 137 máy đủ cho Q1 khi gộp 4 tuần. Chỉ 25 máy đủ từ 6 khía cạnh trở lên, và cả 25 đều là iPhone (9 máy) hay Samsung (16 máy). Chia theo tuần thì gần như không máy nào đủ: 1 máy đủ cả 4 tuần, 6 máy đủ cả hai nửa tháng (mục 5).
2. **Khán giả chung gom theo thời điểm ra mắt.** Trên bản đồ khán giả chung, mỗi khối gồm máy ra mắt cùng thời kỳ, thường của nhiều hãng. Trung bình 36,5% trong 5 "hàng xóm" gần nhất của một máy là máy cùng hãng. Các cặp đối thủ khai trong danh mục trùng khán giả khoảng 4 lần các cặp khác (mục 3).
3. **Net gần như không đổi khi đếm mỗi người một phiếu hay bỏ tài khoản mới, nhưng đổi nhiều khi tính theo like.** Chênh trung vị lần lượt là 1,0, 0,4 và 8,2 điểm. Theo like, 71 trong 100 máy lệch từ 5 điểm, 11 máy đổi dấu. Lý do: lời khen được bấm like nhiều hơn lời chê ở 12 trong 13 nhãn (mục 6).
4. **Người đã dùng máy khen nhiều hơn người còn lại, nhưng chê phần mềm, phần cứng khác và màn hình nặng hơn.** Người còn lại chê giá và hãng nặng hơn nhiều, chê độ bền cũng nặng hơn (mục 8).
5. **Lời chê của người đã dùng và của bình luận báo lỗi đã gom được thành các loại lỗi cụ thể**, như sạc chậm, tụt pin, sọc màn, bung nắp lưng, vân tay, sóng yếu, lag, nóng máy, lỗi vặt, lỗi sau khi lên iOS mới. Đây là điểm xuất phát cho bộ loại lỗi của Q5 (mục 11).
6. **Bình luận dồn vào tuần đầu và buổi tối.** Tuần đầu sau ra mắt chiếm 39,3% bình luận của 4 tuần đầu. Riêng khung 19–22 giờ chiếm 33,5% số bình luận (mục 4).
7. **Tài khoản mới ít:** 2,8% số bình luận, cao nhất 8,6% ở Vivo V21. Kênh trống (0 video, 0 người đăng ký) chiếm 24,3%, và 6 trong 10 máy có nhiều bình luận từ kênh trống nhất cũng nằm trong 10 máy có nhiều tài khoản mới nhất. Đây chỉ là dấu hiệu cho Q6, không phải kết luận có seeding. Bỏ tài khoản mới ra thì Net gần như không đổi (mục 4, 6).

## 1. Dữ liệu của lần chạy

| File | Số dòng | SHA-256 |
|---|---|---|
| `data/processed/comments.jsonl`: tầng 2 `processing-2.0`, chạy ngày 05/12 từ raw `722d0e1e…2b45` | 473.786 | `6fe90cbd…7f8a` |
| `data/aspect_mentions.jsonl`: nhãn PhoBERT `absa-phobert-v1.0`, chạy ngày 05/12 | 485.487 | `50703c68…89e9` |
| `config/pipeline.yaml`: danh mục 139 máy | | `2f66bf63…9e1f` |

Trong 473.786 bình luận có 448.486 bình luận hợp lệ (tiếng Việt, không spam, không phải chủ kênh), thuộc 4.682 video. Sau khi bỏ bộ trùng, nhãn PhoBERT cho 337.756 lượt khen chê.

Mỗi lượt khen chê gắn với một nhãn chiều 2 của bộ nhãn chốt: một trong 11 **khía cạnh** (pin & sạc, camera, giá…), hay một trong 2 nhãn ngoài khía cạnh là cả máy và hãng & người dùng ([thuật ngữ](../3-gan-nhan/dac-ta-bo-nhan.md#thuật-ngữ)). Báo cáo gọi chung 13 nhãn này là **nhãn**, còn chữ khía cạnh chỉ dùng cho 11 khía cạnh.

Chạy lại từ gốc repo:

```
python -m src.analysis.explore_run       # khoảng 2 phút, ghi data/kham_pha/
python -m src.analysis.explore_figures   # vẽ hình vào docs/5-phan-tich/hinh-kham-pha/
```

Lần chạy này dùng `explore-1.0` và ra `kham_pha.json` có SHA-256 `620add16…9c1f`. Chạy lại với cùng đầu vào thì ra cùng file. Manifest `kham_pha.manifest.json` ghi đủ SHA-256 của đầu vào và phiên bản thư viện.

## 2. Người viết và video

160.793 người viết ra 448.486 bình luận hợp lệ. Phần lớn chỉ viết một lần (63,8%), nhưng một nhóm nhỏ viết rất nhiều. 1% người viết nhiều nhất làm ra 21,1% số bình luận, 10% người viết nhiều nhất làm ra 52,4%. Người viết nhiều nhất có 814 bình luận.

Video cũng lệch như vậy. Có 4.626 video có bình luận hợp lệ, trung vị 50 bình luận một video. 10% video đông nhất chứa 42,4% số bình luận, video đông nhất có 5.789 bình luận.

Hai độ lệch này là lý do Q1–Q5 rút lại theo video khi tính khoảng tin cậy, và là lý do mục 6 thử cách đếm "mỗi người một phiếu".

## 3. Khán giả chung giữa các máy

Khán giả của một máy là những người có bình luận dưới video về máy đó. Độ trùng khán giả của hai máy đo bằng **Jaccard**: số người viết chung chia cho số người viết của cả hai máy gộp lại. Jaccard bằng 0 là không ai chung, bằng 1 là hai nhóm trùng hẳn.

Phép đo này bỏ video so sánh nhiều máy. Người bình luận dưới video "A vs B" tự động thành khán giả của cả A và B, nên hai máy trùng nhau một cách máy móc. Ở lần chạy đầu còn tính video so sánh, ba cặp đứng đầu và 5 trong 10 cặp đầu là cặp của video so sánh, dù bình luận dưới các video đó chỉ chiếm 1,5%. Đặc tả đã sửa theo phát hiện này.

![Khán giả chung giữa 25 máy nhiều người viết nhất](hinh-kham-pha/01_khan_gia_chung.png)

Bản đồ trên xếp máy theo phân cụm thứ bậc, nên các máy trùng khán giả nhiều nằm cạnh nhau. Các khối hiện rõ theo thời kỳ ra mắt:
- iPhone 7, 8, X với Galaxy S8, Note 7, Note 8 (2016–2017);
- Galaxy S10+, Note 10+, S20 Ultra với iPhone 11 Pro (2019–2020);
- iPhone 12 Pro Max, 13 Pro Max với Xiaomi Mi 11, Galaxy Z Fold3 (2020–2021);
- iPhone 14 Pro Max, 15 Pro Max, 16 Pro Max với Galaxy S23 Ultra, S24 Ultra, S25 Ultra (2022–2025);
- iPhone 17 Pro Max, 18 Pro Max, Galaxy S26 Ultra, Xiaomi 17 Pro Max, Vivo X300 Pro (2025–2026).

Tính trên 68 máy có từ 1.000 người viết:
- Trung bình chỉ 36,5% trong 5 hàng xóm gần nhất của một máy là máy cùng hãng.
- Đếm theo từng máy và chỉ tính đối thủ cũng có từ 1.000 người viết, danh mục khai 146 lượt đối thủ. 92 lượt (63%) nằm trong 5 hàng xóm gần nhất của máy đó.
- Trung vị Jaccard của các cặp đối thủ khai báo là 0,050, của các cặp còn lại là 0,012.

| Máy A | Máy B | Jaccard | Cùng hãng | Đối thủ khai báo |
|---|---|---|---|---|
| iPhone 17 Pro Max | Xiaomi 17 Pro Max | 0,131 | không | không |
| iPhone 7 | Samsung Galaxy Note 7 | 0,130 | không | có |
| Oppo Find X9 Ultra | Vivo X300 Ultra | 0,117 | không | có |
| Vivo X300 Pro | Oppo Find X9 Pro | 0,107 | không | có |
| Vivo X200 Ultra | Oppo Find X8 Ultra | 0,102 | không | không |
| Xiaomi 15 Ultra | Vivo X200 Ultra | 0,095 | không | có |
| Xiaomi 17 Pro Max | Vivo X300 Pro | 0,093 | không | có |
| Xiaomi 17 Ultra | Vivo X300 Ultra | 0,091 | không | không |
| Xiaomi 14T Pro | Redmi Note 14 Pro | 0,090 | có | không |
| Xiaomi 14T Pro | Vivo X200 Pro | 0,090 | không | có |

Theo hãng: 159.367 người có bình luận dưới video một máy, 19,6% trong số đó viết dưới video của từ 2 hãng. 23,2% người viết dưới video Apple cũng viết dưới video Samsung, chiều ngược lại là 21,6%. Người xem các hãng nhỏ hơn hay viết sang Apple và Samsung, một phần vì hai hãng này có nhiều video hơn. Ví dụ, trong người viết dưới video Vivo, 34,7% cũng viết dưới video Samsung, 32,8% dưới video Apple, 36,1% dưới video Xiaomi.

**Ý nghĩa.** Danh sách đối thủ trong `config/pipeline.yaml` khớp với hành vi người xem, và khi so máy (Q3, Q4) thì nên so các máy cùng thời kỳ. Việc 4.3 (đối thủ cùng thời điểm) có thể dùng bảng hàng xóm trong `kham_pha.json` để soát danh sách đối thủ.

**Giới hạn.** Hai máy cùng được một kênh review thì khán giả của kênh đó trùng sẵn. Kho chung chưa có `videos.jsonl`, nên chưa tách được ảnh hưởng của kênh.

## 4. Thời gian, chủ kênh, tuổi tài khoản và kênh người viết

![Phần bình luận theo giờ, thứ và tuần sau ra mắt](hinh-kham-pha/02_nhip_binh_luan.png)

- **Giờ** (giờ Việt Nam): đỉnh lúc 21 giờ (9,3% số bình luận), rồi 20 giờ (9,0%) và 22 giờ (7,6%). Khung 19–22 giờ chiếm 33,5%, khung 1–5 giờ sáng chỉ 4,5%.
- **Thứ:** thứ Sáu nhiều nhất (16,3%), thứ Ba ít nhất (12,6%).
- **Tuần sau ra mắt:** tuần 1 chiếm 39,3%, tuần 2 chiếm 27,8%, tuần 3 chiếm 19,2%, tuần 4 chiếm 13,7%. Trung vị là ngày thứ 9 sau ra mắt. Phép đo này chỉ tính bình luận dưới video một máy, và 441.246 trong 448.486 bình luận hợp lệ (98,4%) rơi vào 28 ngày đầu, tức gần như cả kho nằm trong 4 tuần đầu sau ra mắt.
- **Trả lời nhanh cỡ nào:** với 186.126 reply có bình luận gốc hợp lệ, trung vị là 5,2 giờ sau bình luận gốc. 22,5% reply đến trong 1 giờ, 77,9% trong 1 ngày, 96,4% trong 7 ngày.
- **Chủ kênh:** có 13.462 bình luận của chủ kênh, 86,7% là reply. 2.421 trong 4.682 video (51,7%) có chủ kênh bình luận, trung vị 2 bình luận một video.
- **Độ phủ reply:** crawler lấy được 202.411 reply, trên tổng 234.071 reply mà YouTube báo ở các bình luận gốc (86,5%). Mọi phép đo trên chuỗi trả lời (mục 7) chỉ thấy phần này.

![Tuổi tài khoản lúc viết và phần bình luận từ tài khoản mới](hinh-kham-pha/03_tuoi_tai_khoan.png)

**Tuổi tài khoản** là thời điểm viết bình luận trừ ngày tạo kênh của người viết. Có 447.990 bình luận biết tuổi tài khoản và 496 bình luận không biết. Trong số biết tuổi có 5 bình luận tuổi âm, coi là lỗi dữ liệu và không tính vào trung vị. Trung vị là 1.412 ngày, gần 4 năm, và 58,8% bình luận đến từ tài khoản trên 3 năm.

Tài khoản mới (dưới 30 ngày tuổi) chỉ chiếm 2,8% số bình luận. Trong 81 máy có từ 1.000 bình luận biết tuổi tài khoản, trung vị là 2,6%. Cao nhất là Vivo V21 (8,6%), rồi Galaxy Note 20 Ultra (6,9%), Galaxy A54 (6,6%), Galaxy A34 (6,4%) và Galaxy A52 (5,5%). Tỷ lệ cao chưa chứng minh có seeding: cần đọc thêm nội dung và thời điểm đăng của các bình luận đó.

**Kênh của người viết.** Crawler lấy kèm số người đăng ký và số video của kênh người viết. Trên 447.990 bình luận biết thông tin này (496 không biết), 30,0% đến từ kênh không có người đăng ký nào và 51,9% từ kênh chưa đăng video nào. Chỉ 0,1% đến từ kênh có từ 100.000 người đăng ký, vì chủ kênh của video đã bị loại khỏi bình luận hợp lệ. **Kênh trống**, tức 0 video và 0 người đăng ký, chiếm 24,3% số bình luận.

Theo máy (81 máy có từ 1.000 bình luận biết thông tin kênh), trung vị phần bình luận từ kênh trống là 25,5%. Cao nhất là Galaxy S24 FE (38,1%), Vivo V21 (34,5%), Redmi Note 13 Pro (32,2%), Xiaomi 17 Ultra (32,0%) và Galaxy A55 (31,7%). Sáu trong 10 máy có nhiều bình luận từ kênh trống nhất cũng nằm trong 10 máy có nhiều tài khoản mới nhất: Vivo V21, Galaxy Note 20 Ultra, Galaxy A52, Galaxy A55, Oppo Reno5, Redmi Note 13 Pro. Hai dấu hiệu cùng chỉ về một nhóm máy là chỗ nên xem kỹ khi làm Q6. Một mình chúng chưa chứng minh seeding, vì phần lớn người xem YouTube cũng không đăng video nào.

Ba cờ seeding (trùng câu, dán nhiều video, đăng dồn) nằm ở PR #2. Tuổi tài khoản và kênh trống có thể thành cờ thứ tư, thứ năm nếu nhóm muốn.

## 5. Dữ liệu có đủ cho Q1–Q5 không (số liệu minh họa)

Phép đo dùng đúng ngưỡng của code Q1–Q5 (`InferenceSettings`): một ô (máy, khía cạnh, tuần…) đủ khi có ít nhất 30 lượt khen chê, 20 video và 20 **video hiệu dụng**. Số video hiệu dụng tính bằng (Σ nᵥ)² / Σ nᵥ², với nᵥ là số lượt khen chê ở video v. Nếu một video chiếm gần hết số lượt thì số này gần bằng 1, dù máy có hàng trăm video.

Trong 137 máy được nhắc:
- 43 máy đủ cho Q1 khi gộp 4 tuần;
- 1 máy đủ ở cả 4 tuần (iPhone 18 Pro Max);
- 6 máy đủ ở cả hai nửa, tức tuần 1–2 và tuần 3–4 (Galaxy S23 Ultra, S25 Ultra, iPhone 12 Pro Max, 14 Pro Max, 15 Pro Max, 18 Pro Max);
- 25 máy đủ từ 6 trong 11 khía cạnh trở lên, 1 máy đủ cả 11 khía cạnh (Galaxy S25 Ultra).

12 máy nhiều lượt khen chê nhất:

| Máy | Lượt khen chê | Video | Video hiệu dụng | Đủ Q1 (4 tuần) | Số tuần đủ | Đủ hai nửa | Khía cạnh đủ |
|---|---|---|---|---|---|---|---|
| Samsung Galaxy S23 Ultra | 14.475 | 522 | 82,9 | có | 1/4 | có | 9/11 |
| iPhone 14 Pro Max | 13.564 | 490 | 73,3 | có | 2/4 | có | 10/11 |
| iPhone 15 Pro Max | 12.213 | 302 | 56,3 | có | 2/4 | có | 8/11 |
| iPhone 17 Pro Max | 11.231 | 244 | 38,3 | có | 2/4 | không | 8/11 |
| Samsung Galaxy S25 Ultra | 10.848 | 370 | 61,2 | có | 0/4 | có | 11/11 |
| Samsung Galaxy S24 Ultra | 10.789 | 422 | 71,1 | có | 2/4 | không | 9/11 |
| Samsung Galaxy Note 10+ | 9.994 | 600 | 51,3 | có | 0/4 | không | 8/11 |
| iPhone 13 Pro Max | 9.522 | 395 | 66,0 | có | 1/4 | không | 10/11 |
| Samsung Galaxy S20 Ultra | 8.879 | 161 | 23,7 | có | 0/4 | không | 6/11 |
| iPhone 12 Pro Max | 8.459 | 372 | 61,1 | có | 1/4 | có | 9/11 |
| Samsung Galaxy S10+ | 8.392 | 425 | 43,8 | có | 0/4 | không | 9/11 |
| iPhone 16 Pro Max | 8.007 | 275 | 36,0 | có | 0/4 | không | 8/11 |

25 máy đủ từ 6 khía cạnh, xếp theo số khía cạnh đủ: Galaxy S25 Ultra (11); iPhone 14 Pro Max, iPhone 13 Pro Max, iPhone 18 Pro Max, Galaxy S22 Ultra (10); Galaxy S23 Ultra, S24 Ultra, iPhone 12 Pro Max, Galaxy S10+, Z Fold3, iPhone 6 (9); iPhone 15 Pro Max, 17 Pro Max, 16 Pro Max, Galaxy Note 10+, Note 7, S26 Ultra, Note 8, Z Fold4 (8); Galaxy S8, iPhone 7, Galaxy Z Fold7, Z Fold5, Note 5 (7); Galaxy S20 Ultra (6).

Trong 25 máy này, khía cạnh mua bán đủ ở cả 25 máy và giá ở 24 máy. Camera và hiệu năng chỉ đủ ở 16 máy. Bảo hành & sửa chữa chỉ đủ ở 3 máy.

**Ý nghĩa cho quyết định 5.** Nếu giữ ngưỡng hiện tại, phạm vi so được theo khía cạnh là dòng cao cấp của Apple và Samsung: Pro Max, Ultra, Note, Fold. Q1 theo từng tuần gần như không làm được, nên so hai nửa tháng hay gộp cả 4 tuần. Muốn có hãng khác thì phải hạ ngưỡng, hay gộp máy theo dòng hoặc theo hãng.

## 6. Net theo nhiều cách đếm (số liệu minh họa)

**Net** = 100 × (khen − chê) / (khen + chê), đi từ −100 (toàn chê) tới +100 (toàn khen). Với 100 máy có từ 300 lượt khen chê, Net được tính theo bốn cách:
1. **bình thường;**
2. **mỗi người một phiếu:** một người khen một máy ở cùng một nhãn nhiều lần cũng chỉ tính một lần;
3. **theo like:** mỗi lượt có trọng số 1 + số like, tức người viết cộng những người bấm like;
4. **bỏ tài khoản mới.**

![Net bình thường và Net theo lượt thích của 25 máy nhiều lượt khen chê nhất](hinh-kham-pha/04_net_theo_luot_thich.png)

| Cách đếm (so với cách 1) | Chênh trung vị | Chênh lớn nhất | Số máy chênh từ 5 điểm | Máy đổi dấu |
|---|---|---|---|---|
| Mỗi người một phiếu | 1,0 | 14,4 (Galaxy A52) | 1/100 | Vivo X Fold5, Xiaomi 15 Ultra |
| Theo like | 8,2 | 37,9 (Huawei Mate 60 Pro) | 71/100 | 11 máy, gồm iPhone X, iPhone 17 Pro Max, Galaxy S25 Ultra |
| Bỏ tài khoản mới | 0,4 | 3,9 (Galaxy Note 20 Ultra) | 0/100 | Vivo X Fold5 |

Like trung bình trên một lượt khen và một lượt chê, theo nhãn:

| Nhãn | Like TB một lượt khen | Like TB một lượt chê |
|---|---|---|
| Cả máy | 2,07 | 1,45 |
| Thiết kế | 2,16 | 1,36 |
| Camera | 1,95 | 1,46 |
| Hiệu năng | 1,54 | 1,12 |
| Mua bán | 1,77 | 1,61 |
| Giá | 1,51 | 1,31 |
| Màn hình | 1,58 | 1,27 |
| Phần mềm | 1,55 | 1,24 |
| Pin & sạc | 1,42 | 1,24 |
| Hãng & người dùng | 2,34 | 1,39 |
| Phần cứng khác | 1,69 | 1,21 |
| Độ bền | 1,39 | 1,47 |
| Bảo hành & sửa chữa | 1,33 | 1,28 |

**Ý nghĩa.** Người viết nhiều và tài khoản mới không kéo lệch Net: hai cách đếm đó chỉ đổi Net khoảng 1 điểm. Like thì kéo lệch nhiều. Lời khen được like nhiều hơn lời chê ở 12 trong 13 nhãn (trừ độ bền), nên ở phần lớn máy, Net theo like cao hơn Net thường (hình trên). Like là con số ở thời điểm lấy dữ liệu, và bình luận viết sớm có nhiều thời gian tích like hơn. Vì vậy không nên dùng like làm trọng số chính. Có thể báo Net theo like như một phép thử độ nhạy, nếu trưởng nhóm đồng ý thêm phép thử này vào Q1–Q5.

## 7. Chuỗi trả lời và mục đích bình luận (số liệu minh họa)

Phép đo xét các cặp (reply, bình luận gốc) mà cả hai bên cùng khen hay chê một máy ở cùng một nhãn. Hai bên ngược thái độ thì gọi là **phản bác**, cùng thái độ là **đồng tình**, một bên vừa khen vừa chê là **lẫn**. Đây là cách đo gần đúng, vì reply có thể cãi lý do mà không cãi thái độ.

![Tỷ lệ reply phản bác bình luận gốc, theo nhãn](hinh-kham-pha/05_phan_bac.png)

Có 41.183 cặp (reply, bình luận gốc) như vậy. Một cặp có thể được so ở nhiều (máy, nhãn), nên tổng cộng có 44.529 lượt so: 13.140 phản bác, 22.573 đồng tình, 8.816 lẫn. Tỷ lệ phản bác (phản bác chia cho phản bác cộng đồng tình) là 36,8%. Phần mềm và pin & sạc gây tranh cãi nhiều nhất (41%), mua bán ít nhất (25%), rồi độ bền (30%). Theo hãng của video, tỷ lệ chỉ dao động từ 35,2% (Apple) tới 39,2% (Vivo).

**Mục đích bình luận** là nhãn cấp bình luận của PhoBERT. Một bình luận có thể có nhiều mục đích. Trong 289.758 bình luận có nhãn mục đích:
- đánh giá chiếm 70,4%;
- kể chuyện bản thân (kể, khoe, than, định mua) 13,5%;
- hỏi 12,1%;
- tranh luận 7,0%;
- cung cấp thông tin 6,9%;
- đề nghị 1,4%;
- công kích 1,3%;
- báo lỗi 0,5%.

| Hãng của video | Bình luận | Đánh giá | Hỏi | Kể chuyện bản thân | Tranh luận | Công kích |
|---|---|---|---|---|---|---|
| Samsung | 106.589 | 71,6% | 11,2% | 14,7% | 7,3% | 1,2% |
| Apple | 84.829 | 69,2% | 11,7% | 15,3% | 6,5% | 1,4% |
| Xiaomi | 50.500 | 68,2% | 14,5% | 10,8% | 7,2% | 1,3% |
| Vivo | 14.289 | 71,1% | 12,7% | 11,3% | 7,6% | 0,8% |
| Oppo | 11.162 | 72,3% | 12,5% | 11,4% | 6,8% | 1,2% |
| Google | 8.464 | 75,1% | 10,3% | 10,6% | 6,8% | 0,6% |
| Huawei | 8.362 | 74,0% | 10,7% | 8,1% | 6,4% | 1,5% |
| Realme | 1.966 | 58,9% | 21,4% | 8,7% | 4,3% | 0,5% |
| LG | 1.815 | 73,7% | 11,5% | 11,2% | 7,5% | 0,7% |

Tranh luận gần như chỉ có ở reply: 17,0% số reply, so với 0,01% số bình luận gốc. Điều này khớp với định nghĩa của nhãn, vốn cần chữ tỏ đồng ý hay phản đối ai đó. Công kích ở reply là 2,2%, ở bình luận gốc là 0,6%.

**Nhãn nào hay được hỏi, được đề nghị, bị báo lỗi.** Độ nâng của một nhãn bằng phần của nó trong các bình luận có mục đích đó, chia cho phần của nó trong mọi bình luận. Độ nâng lớn hơn 1 nghĩa là nhãn đó xuất hiện nhiều hơn mức chung.
- Hỏi: mua bán 1,99, phần cứng khác 1,51, giá 1,46.
- Đề nghị: mua bán 2,33, pin & sạc 1,48, cả máy 1,48.
- Báo lỗi: bảo hành & sửa chữa 5,07 (chỉ 66 cặp), phần mềm 2,93, độ bền 2,91, màn hình 2,41, phần cứng khác 2,27.

Báo lỗi tập trung vào phần mềm, độ bền, màn hình. Phần mềm và màn hình cũng là hai khía cạnh mà người đã dùng chê nặng hơn người còn lại (mục 8). Độ bền thì ngược lại: người còn lại chê nặng hơn.

## 8. Người đã dùng và người còn lại (số liệu minh họa)

PhoBERT đoán người viết đã dùng máy hay chưa (đầu `dd`). Đầu này chưa được chấm trên nhãn người, nên mục này là số liệu minh họa ở mức thấp nhất.

![Net của người đã dùng máy và của người còn lại, theo nhãn](hinh-kham-pha/06_nguoi_da_dung.png)

Tính chung, người đã dùng có Net +19 (45.768 lượt), người còn lại +7 (291.988 lượt).

| Nhãn | Lượt của người đã dùng | Net người đã dùng | Lượt của người còn lại | Net người còn lại | Chênh |
|---|---|---|---|---|---|
| Phần mềm | 4.081 | −5 | 20.010 | +9 | −14 |
| Phần cứng khác | 2.946 | −14 | 16.822 | −1 | −13 |
| Màn hình | 3.419 | −12 | 21.188 | −4 | −8 |
| Bảo hành & sửa chữa | 326 | −32 | 1.958 | −24 | −8 |
| Pin & sạc | 4.467 | +9 | 16.984 | +12 | −3 |
| Camera | 3.302 | +10 | 32.474 | +13 | −3 |
| Hiệu năng | 5.099 | +10 | 27.965 | +10 | 0 |
| Mua bán | 4.950 | +56 | 23.251 | +51 | +5 |
| Thiết kế | 3.386 | +15 | 36.078 | +1 | +13 |
| Độ bền | 1.822 | −11 | 8.260 | −26 | +15 |
| Cả máy | 9.388 | +59 | 41.199 | +33 | +26 |
| Giá | 1.676 | −11 | 26.058 | −42 | +31 |
| Hãng & người dùng | 906 | +37 | 19.741 | −4 | +41 |

**Ý nghĩa.** Hai nhóm chê những thứ khác nhau. Người đã dùng chê nặng hơn ở phần mềm, phần cứng khác, màn hình, là những thứ thường chỉ lộ ra khi dùng. Người còn lại chê nặng hơn ở giá và hãng, là những thứ nhìn từ ngoài vào, và cả ở độ bền. Vì vậy, lời chê của người đã dùng hợp làm đầu vào cho Q5 (lỗi sau ra mắt), như cách chọn tài liệu cho cụm lời chê ở mục 11. Muốn dựa hẳn vào điều này thì phải chấm đầu `dd` trên nhãn người trước.

## 9. Giá được nhắc (số liệu minh họa)

Luật tìm giá chạy trên chữ: số đi với đơn vị triệu ("25tr", "30 triệu", "20 củ", "1tr5"), số đủ ba nhóm nghìn ("33.990.000"), số nghìn ("33990k"). Chỉ giữ giá từ 1 tới 100 triệu. Mỗi bình luận lấy một mức giá (trung vị các số tìm được), rồi gán cho máy được gọi tên, hay cho máy của video nếu bình luận không gọi tên máy nào.

Có 21.102 bình luận hợp lệ nhắc giá (4,7%), 20.323 bình luận gán được máy, và 88 máy có từ 30 bình luận có giá.

![Mức giá được nhắc theo ngày ra mắt của máy](hinh-kham-pha/07_gia_theo_ngay_ra_mat.png)

| Máy | Ra mắt | Bình luận có giá | Phân vị 25 | Trung vị | Phân vị 75 |
|---|---|---|---|---|---|
| iPhone 13 Pro Max | 2021-09-24 | 827 | 4,5 | 10,0 | 24,0 |
| Samsung Galaxy S23 Ultra | 2023-02-02 | 733 | 7,8 | 17,0 | 23,0 |
| iPhone 12 Pro Max | 2020-11-13 | 694 | 6,1 | 15,0 | 30,0 |
| iPhone 14 Pro Max | 2022-09-16 | 666 | 6,0 | 15,0 | 30,0 |
| Samsung Galaxy Note 10+ | 2019-08-07 | 616 | 6,0 | 12,0 | 23,1 |
| Xiaomi Mi 11 | 2020-12-28 | 587 | 6,0 | 12,0 | 16,0 |
| iPhone 15 Pro Max | 2023-09-12 | 586 | 7,0 | 16,0 | 30,0 |
| iPhone 17 Pro Max | 2025-09-15 | 582 | 8,0 | 20,0 | 35,0 |
| Samsung Galaxy Z Fold3 | 2021-08-11 | 549 | 4,9 | 10,0 | 36,0 |
| Xiaomi 14T Pro | 2024-09-26 | 539 | 5,0 | 10,0 | 14,0 |

Đơn vị là triệu đồng. Giá được nhắc là một hỗn hợp: giá máy mới, giá máy cũ, giá sửa, giá máy khác, ngân sách của người viết. Ví dụ trung vị của iPhone 13 Pro Max chỉ 10 triệu, phân vị 25 là 4,5 triệu, thấp xa giá bán máy mới. Trên hình, máy ra mắt gần đây có mức giá được nhắc cao hơn, nhưng mỗi máy phân tán rất rộng. Trước khi dùng các số này, cần duyệt 50 bình luận mẫu trong `mau_duyet.json` để biết bao nhiêu phần đúng là giá của máy đó.

## 10. Lên đời và máy được nhắc cùng nhau (số liệu minh họa)

**Lên đời.** Luật bắt câu kiểu "từ A lên/sang/qua B" và "bỏ A sang B", rồi tìm tên máy hay tên hãng ở mỗi bên.

![Lên đời theo hãng](hinh-kham-pha/08_len_doi_theo_hang.png)

Luật tìm được 392 lần nhắc có đủ hãng ở cả hai bên, 48,5% trong đó là đổi hãng. Từ Apple sang Samsung có 73 lần, từ Samsung sang Apple có 35 lần. Ở lại hãng cũ: Apple 89 lần, Samsung 86 lần. Cặp có tên máy ở cả hai bên chỉ có 107 lần nhắc, rải trên 80 cặp khác nhau, và chỉ một cặp đạt 5 lần (Galaxy S10+ lên Galaxy Note 10+). Số quá ít để kết luận. Luật mới bắt được vài cách viết, nên chắc chắn bỏ sót nhiều câu nói chuyện đổi máy.

**Máy được nhắc cùng nhau.** Đếm theo cặp, có 8.772 lượt hai máy được gọi tên trong cùng một bình luận, trên 1.006 cặp khác nhau. Bình luận gọi tên ba máy thì tính ba cặp. Trong 20 cặp nhiều nhất, 60% là cặp cùng hãng và 30% là cặp đối thủ khai báo. Riêng các bình luận có nhận xét so sánh (4.231 lượt, 710 cặp), 20 cặp đầu có 50% cùng hãng, 35% là đối thủ khai báo.

| Máy A | Máy B | Số bình luận | Cùng hãng | Đối thủ khai báo |
|---|---|---|---|---|
| Samsung Galaxy S23 Ultra | Samsung Galaxy S24 Ultra | 301 | có | không |
| iPhone 7 | Samsung Galaxy Note 7 | 280 | không | có |
| Samsung Galaxy S22 Ultra | Samsung Galaxy S23 Ultra | 273 | có | không |
| Samsung Galaxy S24 Ultra | Samsung Galaxy S25 Ultra | 254 | có | không |
| Samsung Galaxy Note 10+ | Samsung Galaxy S10+ | 240 | có | không |
| iPhone 8 | Samsung Galaxy Note 8 | 181 | không | không |
| iPhone 14 Pro Max | Samsung Galaxy S23 Ultra | 172 | không | có |
| Samsung Galaxy Note 8 | Samsung Galaxy S8 | 170 | có | không |

**Ý nghĩa.** Người xem nhắc một máy cùng với đời trước của nó (S23 Ultra với S24 Ultra, S22 Ultra với S23 Ultra) nhiều ngang với nhắc cùng đối thủ khác hãng. Q3 có thể thêm câu "so với đời trước", và danh mục máy cần thêm trường đời trước (việc 4.3). Phép đo chỉ đếm cặp, không biết bên nào hơn: câu hỏi bên nào hơn (Q3b) vẫn chờ Công việc 10.

## 11. Cụm lời chê, gợi ý bộ loại lỗi cho Q5 (số liệu minh họa)

Tài liệu đầu vào là các lời chê của người đã dùng, hay của bình luận có mục đích báo lỗi, ở 10 nhãn có thể có lỗi: 9 khía cạnh (trừ giá, mua bán) và cả máy. Mỗi cặp (bình luận, nhãn) là một tài liệu, nội dung là mệnh đề chứa lời chê. Code gom các tài liệu của từng nhãn thành cụm bằng TF-IDF và NMF. Đây là cách gom theo từ hay đi cùng nhau, không cần nhãn. Cụm từ đặc trưng là những từ nặng nhất của cụm, đếm trên ít nhất 5 tài liệu, nên không phải câu của một người cụ thể.

| Nhãn | Tài liệu | Các cụm: cỡ và cụm từ đặc trưng |
|---|---|---|
| Pin & sạc | 2.047 | 934: không, pin không, chơi, game · 359: sạc chậm, nóng, sạc nhanh · 200: nhanh hết, hết pin, mau hết · 195: tụt pin, tụt nhanh · 193: pin hẻo, hơi yếu · 123: pin yếu, yếu sinh, sinh lý |
| Màn hình | 1.943 | 861: không, sáng, độ sáng · 333: màn hình, hình cong, vỡ, vàng · 246: sọc, sọc màn · 200: thay màn, bảo hành, hết bảo · 165: màn cong, dán, khó chịu · 118: lỗi màn, xanh màn, lỗi sọc |
| Hiệu năng | 2.322 | 877: không, mượt, chip · 480: lag, giật, giật lag · 435: nóng, nhanh nóng, hơi nóng · 274: game, chơi game, game nặng · 134: liên quân, fps, pubg, tụt · 117: hiệu năng, bóp, bóp hiệu, giảm |
| Phần mềm | 2.178 | 1.205: không, android, app, ứng dụng · 239: ios, lên ios, ios lỗi · 208: lỗi vặt, ios lỗi, miui · 163: thông báo, chậm, trễ · 159: cập nhật, bản cập, nhật lên · 155: phần mềm, phần cứng, ưu, tốt |
| Phần cứng khác | 1.693 | 797: không, sạc, sim, bút · 208: vân tay, nhạy · 206: loa ngoài, loa tệ · 190: sóng, wifi, sóng yếu, bắt sóng · 147: âm thanh, phím, âm lượng · 124: tai nghe, cắm tai |
| Độ bền | 1.018 | 315: không bền, xước, nước, trầy · 190: bung nắp, nắp lưng · 186: hỏng, hư, rớt · 143: rơi vỡ, vỡ kính, vỡ màn · 91: màn hình, xước, hư màn · 64: sọc màn, đổi |
| Camera | 1.512 | 349: không đẹp, rung · 332: chụp hình, xấu, thua · 275: cam trước, cụm cam, tệ · 250: camera, nóng, lag · 148: chụp ảnh, chán · 141: quay video, giật, quay phim |
| Thiết kế | 1.448 | 595: không, nhìn, chán, viền · 303: cầm, cấn, cầm nắm · 149: thiết kế, kế xấu · 129: pro max, to, max nặng · 125: xấu, nhìn xấu · 118: nặng, to, dày |
| Bảo hành & sửa chữa | 217 | 59: không bảo, hãng, chính, sửa · 56: cửa hàng, gói bảo · 47: thay màn, sọc màn · 37: hết bảo, năm, hư |
| Cả máy | 1.938 | 810: mua, sài, lỗi · 424: không đáng, nâng cấp · 205: năm nay, năm ngoái · 176: nhàm chán, nhìn chán · 151: thua xa · 88: thất vọng |

Đây mới là đọc sơ bộ, chưa phải bộ loại lỗi. Ở phần lớn các nhãn, cụm lớn nhất gom các câu có từ chung chung như "không", "mua", và phải đọc mẫu mới biết nói gì. Các cụm còn lại đã khá rõ:
- pin & sạc: sạc chậm, nhanh hết pin, tụt pin, pin yếu;
- màn hình: sọc màn, màn cong khó dán, lỗi màn xanh, thay màn khi hết bảo hành;
- độ bền: bung nắp lưng, rơi vỡ kính hay màn, trầy xước, chống nước;
- phần cứng khác: vân tay, loa ngoài, sóng và wifi yếu, tai nghe, âm thanh;
- hiệu năng: lag giật, nóng máy, chơi game nặng tụt khung hình, bị bóp hiệu năng;
- phần mềm: lỗi sau khi lên iOS mới, lỗi vặt, thông báo chậm, cập nhật;
- camera: camera trước, quay video bị giật, chụp xấu.

Vài cụm lẫn chữ đùa: cụm "pin yếu" có "yếu sinh lý", và các từ đặc trưng xếp sau của cụm "tụt pin" (không hiện trong bảng) có "tụt quần". Vậy dữ liệu vẫn lẫn câu đùa. Việc 4.4 cần người đặt tên và chốt bộ loại lỗi: đọc 5 bình luận mẫu của mỗi cụm trong `mau_duyet.json`, rồi gán thử trên một mẫu riêng các bình luận báo lỗi.

## 12. Emoji

61.556 bình luận hợp lệ có emoji (13,7%). 😂 đứng đầu với 45.683 lần, rồi đến 🤣 (10.809) và 😅 (8.804). 😂 cũng đứng đầu ở cả bình luận chỉ khen (8.493 lần) lẫn bình luận chỉ chê (11.103 lần), nên riêng emoji này không cho biết bình luận khen hay chê.

## 13. Giới hạn

- **Nhãn chưa được kiểm chứng.** Mục 5–12 dùng nhãn PhoBERT. PhoBERT chưa được chốt làm mô hình chính thức, và đầu đoán người đã dùng chưa được chấm. Khi có mô hình chính thức thì chạy lại hai lệnh ở mục 1.
- **Luật chưa duyệt tay.** Luật giá và luật lên đời chưa đo độ đúng. `mau_duyet.json` có sẵn mẫu để duyệt: 50 bình luận có giá, mẫu của từng cặp lên đời nhiều nhất, mẫu của từng cụm lời chê, các lời chê nhiều like nhất.
- **Chỉ mô tả, không kiểm định.** Báo cáo không có khoảng tin cậy hay kiểm định, nên không có kết luận theo nghĩa của [mục tiêu mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu).
- **Like là ảnh chụp ở thời điểm lấy dữ liệu.** Bình luận cũ có nhiều thời gian tích like hơn, nên chỉ so các cách đếm trong cùng một máy.
- **Khán giả chung chưa tách được ảnh hưởng của kênh,** vì chưa có `videos.jsonl`.
- **Chuỗi trả lời chỉ thấy 86,5% số reply** mà YouTube báo.

## 14. Việc tiếp theo

1. Duyệt tay mẫu trong `mau_duyet.json`, đo tỷ lệ đúng của luật giá và luật lên đời trước khi dùng các số đó.
2. Quyết định 5: dùng bảng độ đủ dữ liệu (mục 5) và bảng hàng xóm (mục 3) để chọn bộ máy và cặp so sánh.
3. Việc 4.4: lấy các cụm lời chê (mục 11) làm điểm xuất phát cho bộ loại lỗi của Q5.
4. Phép thử độ nhạy cho Q1–Q5: Net theo like, mỗi người một phiếu, bỏ tài khoản mới. Muốn thêm thì sửa đặc tả Q1–Q5 trước, cần trưởng nhóm đồng ý.
5. Các số này đã lên dashboard ngày 06/12, ở tab "Khai thác thêm" ([hướng dẫn dashboard](../7-hien-thi/huong-dan.md)). Nhóm chưa chọn phép đo nào dùng chính thức nên tab hiện đủ cả. Số dựa trên nhãn mô hình hay luật trên chữ mang chip "Số liệu minh họa".
