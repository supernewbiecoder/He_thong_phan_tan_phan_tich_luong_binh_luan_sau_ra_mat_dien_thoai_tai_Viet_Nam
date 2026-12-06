# Bảng tình huống gán nhãn

> Mục đích: Tra nhanh cách gán nhãn cho từng kiểu câu, nhãn viết bằng lời kèm cách ghi trên phiếu, và cho biết mỗi tình huống đã có trong đặc tả hay chưa; cập nhật lần cuối: 2026-11-28.

File này **không đặt luật mới**. Luật nằm ở [đặc tả bộ nhãn](dac-ta-bo-nhan.md) và [hướng dẫn gán chính thức](huong-dan-gan-nhan-chinh-thuc.md). File này gom các tình huống đã có ở hai file đó thành bảng để dễ tra. Mục 8 là 10 tình huống gặp trong nhãn LLM mà trước đây đặc tả chưa nói, trưởng nhóm đã chốt ngày 24/11 (đặc tả bộ nhãn mục 7, điểm 10–19). Gặp tình huống mới chưa có ở đâu thì thêm vào mục 9 với nhãn "Chưa có", chờ chốt. Mọi câu ví dụ đều tự soạn hay đã sửa chữ, không chép nguyên bình luận thật.

## 0. Cách đọc bảng

**Cột "Nhãn"** ghi các chiều theo thứ tự, cách nhau bằng dấu `·`:

> Liên quan · Nói về phần nào: thái độ · Mục đích · (Đã dùng) · (Nhắc máy)

Chiều nào ở giá trị **mặc định** thì không ghi, cho bảng gọn. Mặc định là: tiếng Việt **có**, đã dùng **không rõ**, nhắc máy **không nhắc**. Bình luận không nói về điện thoại thì không có phần "nói về phần nào".

**Cột "Trên phiếu"** ghi đúng như trong file CSV, theo thứ tự `liên quan | nói về, thái độ | mục đích | đã dùng | nhắc máy | tên máy`.

**Cột "Đặc tả"**:
- **Có (ĐT 1)**: có sẵn trong [đặc tả bộ nhãn](dac-ta-bo-nhan.md) mục 1. **Có (HD 7)**: có trong [hướng dẫn gán](huong-dan-gan-nhan-chinh-thuc.md) mục 7.
- **Suy ra (ĐT 1)**: đặc tả không có đúng câu này, nhưng luật ở mục đó cho ra ngay kết quả.
- **Chưa có**: đặc tả chưa nói. Bảng ghi đề xuất; chưa được dùng như luật cho tới khi trưởng nhóm chốt (mục 9).

**Bảng ký hiệu trên phiếu**, để đọc file CSV:

| Cột | Ký hiệu → nghĩa |
|---|---|
| Liên quan | `D` điện thoại · `N` ngữ cảnh (video, người review, minigame, quà) · `B` người bình luận khác · `L` không liên quan · `X` không xác định |
| Phần (chiều 2) | `pin` pin & sạc · `man` màn hình · `hn` hiệu năng, gồm nóng máy · `cam` camera · `tk` thiết kế · `db` độ bền · `pm` phần mềm · `pc` phần cứng khác, gồm loa, mic, phụ kiện · `gia` giá · `mua` mua bán · `bh` bảo hành & sửa chữa · `mc` cả máy · `hang` hãng & người dùng · `khac` khác |
| Thái độ (chiều 4) | `+` khen · `-` chê · `=` so sánh · `0` không đánh giá (chỉ nhắc, hỏi, kể) |
| Mục đích (chiều 3) | `dg` đánh giá · `hoi` hỏi · `tt` thông tin · `dn` đề nghị · `bt` bản thân · `bl` báo lỗi · `tl` tranh luận · `dua` đùa · `ck` công kích · `mg` minigame · `qc` quảng cáo, lừa đảo · `xg` xã giao · `x` không xác định |
| Đã dùng (chiều 5) | `c` có · `k` không rõ |
| Nhắc máy (chiều 6) | `t` gọi tên máy · `h` chỉ hãng, dòng · `k` không nhắc |
| Ghi máy | `@s24u`: phần này nói về S24 Ultra · `=@s24u>ip15prm`: so sánh, S24 Ultra hơn · `=@s24u~ip15prm`: ngang nhau · `@?`: không thuộc máy nào được gọi tên |

## 1. Bình luận nói về cái gì (chiều 1) và cờ tiếng Việt

| # | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 1.1 | "pin máy này trâu ghê" | Điện thoại · Pin: khen · Đánh giá | `D \| pin+ \| dg \| k \| k \|` | Có ý về điện thoại | Có (ĐT 1) |
| 1.2 | "về VN giá bao nhiêu anh" | Điện thoại · Giá: không đánh giá · Hỏi | `D \| gia0 \| hoi \| k \| k \|` | Hỏi giá vẫn là ý về điện thoại | Có (ĐT 1) |
| 1.3 | "quay video máy này rung quá" | Điện thoại · Camera: chê · Đánh giá | `D \| cam- \| dg \| k \| k \|` | "Quay video" ở đây là chức năng camera của máy, không phải nói về video của kênh | Có (ĐT 1) |
| 1.4 | "anh review nói dễ hiểu ghê" | Ngữ cảnh · Đánh giá | `N \| \| dg \| k \| k \|` | Khen người review, không nói gì về máy | Có (ĐT 1); mục đích suy ra (ĐT 3) |
| 1.5 | "cảm ơn anh, video hay" | Ngữ cảnh · Xã giao, Đánh giá | `N \| \| xg, dg \| k \| k \|` | Cảm ơn là xã giao; "video hay" là khen video | Có (ĐT 1); mục đích suy ra (ĐT 3) |
| 1.6 | "áo anh mặc trong video đẹp" | Ngữ cảnh · Đánh giá | `N \| \| dg \| k \| k \|` | Người trong video thuộc ngữ cảnh | Có (ĐT 1) |
| 1.7 | "test pin kiểu này không thực tế" | Ngữ cảnh · Đánh giá | `N \| \| dg \| k \| k \|` | Bài test trong video: không gán khía cạnh | Có (ĐT 7 điểm 3, HD 3) |
| 1.8 | "đáp án C, số may mắn 123" | Ngữ cảnh · Minigame | `N \| \| mg \| k \| k \|` | Dự thi minigame | Có (ĐT 1, ĐT 3) |
| 1.9 | "Mình thích màn 120Hz, số may mắn 456" | Ngữ cảnh · Minigame | `N \| \| mg \| k \| k \|` | Câu mẫu dự thi; câu khen trong đó không phải ý kiến thật, không gán phần | Có (ĐT 7 điểm 8) |
| 1.10 | "thử với chip X đi anh" | Ngữ cảnh · Đề nghị | `N \| \| dn \| k \| k \|` | Yêu cầu test mà chỉ nêu tên thứ cần test. Chip không phải tên máy nên nhắc máy là `k`; thách test một máy có tên ("anh test drop máy X đi") thì nhắc máy là `t`, ghi mã máy đó (HD 7) | Có (ĐT 7 điểm 9) |
| 1.11 | "test xuất màn hình đi, con này cổng USB 3.0 xuất được HDMI" | Điện thoại · Phần cứng khác: không đánh giá · Đề nghị, Thông tin | `D \| pc0 \| dn, tt \| k \| k \|` | Yêu cầu test **kèm** một thông tin về máy thì là điện thoại | Có (ĐT 7 điểm 9); "thông tin" suy ra |
| 1.12 | reply "đúng rồi bạn" | Người bình luận · Tranh luận | `B \| \| tl \| k \| k \|` | Chỉ đồng ý với người khác, không tự nói gì về máy | Có (ĐT 1) |
| 1.13 | reply "suy nghĩ kiểu gì vậy" | Người bình luận · Công kích | `B \| \| ck \| k \| k \|` | Chê người bình luận khác | Có (ĐT 1, ĐT 3) |
| 1.14 | "tủ lạnh nhà mình cũng chỉnh kiểu đó" | Không liên quan · Bản thân | `L \| \| bt \| k \| k \|` | Chuyện đời, không về máy hay video | Có (ĐT 1); mục đích suy ra |
| 1.15 | "tư vấn máy tính bảng tầm 5 triệu" | Không liên quan · Hỏi | `L \| \| hoi \| k \| k \|` | Máy tính bảng không tính là điện thoại | Có (ĐT 7 điểm 6, HD 7) |
| 1.16 | "ốp này xịn ghê" | Điện thoại · Phần cứng khác: khen · Đánh giá | `D \| pc+ \| dg \| k \| k \|` | Phụ kiện của điện thoại là điện thoại | Có (ĐT 1, ĐT 2.1) |
| 1.17 | "máy này đỉnh thật" | Điện thoại · Cả máy: khen · Đánh giá | `D \| mc+ \| dg \| k \| k \|` | Có chữ "máy này" nên biết đang nói về máy | Có (ĐT 1) |
| 1.18 | "đỉnh thật" (một mình, không phải reply) | Không xác định · Đánh giá | `X \| \| dg \| k \| k \|` | Không biết cái gì đỉnh; không đoán từ tên video | Có (ĐT 1) |
| 1.19 | "nhìn chán ghê" | Không xác định · Đánh giá | `X \| \| dg \| k \| k \|` | Không rõ cái gì chán | Có (HD 7) |
| 1.20 | "@[người dùng] chưa" | Không xác định · Không xác định | `X \| \| x \| k \| k \|` | Không biết nói về gì, viết để làm gì | Có (ĐT 1, ĐT 3) |
| 1.21 | "." | Không xác định · Không xác định | `X \| \| x \| k \| k \|` | Chỉ có dấu câu | Có (ĐT 8, gộp "không nội dung"); mục đích suy ra |
| 1.22 | "kkk =)))" | Không xác định · Xã giao | `X \| \| xg \| k \| k \|` | Chỉ cười; cười thuộc xã giao | Có (HD 7) |
| 1.23 | "nice phone bro" | Tiếng Việt: không · Điện thoại · Cả máy: khen · Đánh giá | `tieng_viet = khong`; `D \| mc+ \| dg \| k \| k \|` | Không phải tiếng Việt nhưng hiểu được thì vẫn gán đủ các chiều | Có (ĐT 8.1, HD 9) |

## 2. Nói về phần nào, thái độ ra sao (chiều 2 và 4)

| # | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 2.1 | "S24 Ultra chụp đêm đẹp nhưng giá chát quá" | Điện thoại · Camera: khen; Giá: chê · Đánh giá · Gọi tên S24 Ultra | `D \| cam+, gia- \| dg \| k \| t \| s24u` | Hai phần, hai thái độ | Có (HD 7) |
| 2.2 | "cam ngày đẹp, đêm kém" | Điện thoại · Camera: khen và chê · Đánh giá | `D \| cam+- \| dg \| k \| k \|` | Một phần có thể vừa được khen vừa bị chê | Có (ĐT 4, HD 4) |
| 2.3 | "máy này đẹp thật" | Điện thoại · Thiết kế: khen · Đánh giá | `D \| tk+ \| dg \| k \| k \|` | Khen máy đẹp mà không nói phần nào thì là thiết kế | Có (ĐT 7 điểm 7, HD 7) |
| 2.4 | "S24 Ultra chụp đẹp" | Điện thoại · Camera: khen · Đánh giá · Gọi tên S24 Ultra | `D \| cam+ \| dg \| k \| t \| s24u` | "Đẹp" ở đây tả ảnh chụp | Có (ĐT 2.1) |
| 2.5 | "27 triệu là đẹp" | Điện thoại · Giá: khen · Đánh giá | `D \| gia+ \| dg \| k \| k \|` | "Đẹp" ở đây tả giá | Có (ĐT 2.1) |
| 2.6 | "S24 Ultra ngon, đỉnh" | Điện thoại · Cả máy: khen · Đánh giá · Gọi tên S24 Ultra | `D \| mc+ \| dg \| k \| t \| s24u` | "Ngon", "đỉnh", "tốt" mà không nêu phần nào thì là cả máy | Có (ĐT 2.2, ĐT 7 điểm 7) |
| 2.7 | "máy nặng quá" | Điện thoại · Thiết kế: chê · Đánh giá | `D \| tk- \| dg \| k \| k \|` | Trọng lượng thuộc thiết kế | Có (ĐT 2.1, ĐT 4) |
| 2.8 | "chơi game 30 phút nóng lắm" | Điện thoại · Hiệu năng: chê · Đánh giá | `D \| hn- \| dg \| k \| k \|` | Nóng máy đã gộp vào hiệu năng | Có (ĐT 8) |
| 2.9 | "sạc một lúc là máy nóng ran" | Điện thoại · Hiệu năng: chê · Đánh giá | `D \| hn- \| dg \| k \| k \|` | Chuyện chính là nóng máy, không phải pin | Có (ĐT 2.1, ĐT 8) |
| 2.10 | "loa to, rõ" | Điện thoại · Phần cứng khác: khen · Đánh giá | `D \| pc+ \| dg \| k \| k \|` | Loa, mic đã gộp vào phần cứng khác | Có (ĐT 8) |
| 2.11 | "miếng dán màn bị rộp" | Điện thoại · Phần cứng khác: chê · Đánh giá | `D \| pc- \| dg \| k \| k \|` | Miếng dán là phụ kiện, không phải màn hình | Có (ĐT 2.1) |
| 2.12 | "RAM 12GB chạy mượt" | Điện thoại · Hiệu năng: khen · Đánh giá | `D \| hn+ \| dg \| k \| k \|` | RAM, chip thuộc hiệu năng | Có (ĐT 2.1) |
| 2.13 | "bản 128GB là đủ dùng" | Điện thoại · Phần cứng khác: khen · Đánh giá | `D \| pc+ \| dg \| k \| k \|` | Bộ nhớ thuộc phần cứng khác; "đủ dùng" là khen nhẹ | Có (ĐT 2.1); thái độ suy ra (HD 4) |
| 2.14 | "rơi một lần là bung lưng" | Điện thoại · Độ bền: chê · Đánh giá | `D \| db- \| dg \| k \| k \|` | Rơi vỡ, bung thuộc độ bền | Có (ĐT 2.1) |
| 2.15 | "khung titan nhìn sang" | Điện thoại · Thiết kế: khen · Đánh giá | `D \| tk+ \| dg \| k \| k \|` | Chất liệu nhìn đẹp là thiết kế, không phải độ bền | Có (ĐT 2.1) |
| 2.16 | "lên bản mới bị giật" | Điện thoại · Phần mềm: chê · Đánh giá | `D \| pm- \| dg \| k \| k \|` | Cập nhật hệ điều hành thuộc phần mềm | Có (ĐT 2.1) |
| 2.17 | "không có tiếng Việt" | Điện thoại · Phần mềm: chê · Đánh giá | `D \| pm- \| dg \| k \| k \|` | Ngôn ngữ trong máy thuộc phần mềm | Có (ĐT 2.1) |
| 2.18 | "quảng cáo chèn trong video dài quá" | Ngữ cảnh · Đánh giá | `N \| \| dg \| k \| k \|` | Quảng cáo của video, không phải quảng cáo hiện trong máy | Có (ĐT 2.1) |
| 2.19 | "mua trả góp ở đâu" | Điện thoại · Mua bán: không đánh giá · Hỏi | `D \| mua0 \| hoi \| k \| k \|` | Chỗ mua, cách mua thuộc mua bán | Có (ĐT 2.1) |
| 2.20 | "xách tay hay chính hãng thì hơn" | Điện thoại · Mua bán: không đánh giá · Hỏi | `D \| mua0 \| hoi \| k \| k \|` | Chọn nguồn mua là mua bán, không phải so sánh máy | Có (ĐT 2.1) |
| 2.21 | "nên mua con nào giờ" | Điện thoại · Cả máy: không đánh giá · Hỏi | `D \| mc0 \| hoi \| k \| k \|` | Chọn máy nào là chuyện cả máy | Có (ĐT 2.1, ĐT 2.2) |
| 2.22 | "đời này nâng cấp được gì so với đời trước" | Điện thoại · Cả máy: không đánh giá · Hỏi | `D \| mc0 \| hoi \| k \| k \|` | Đời mới nâng cấp gì là cả máy, không phải mua bán | Có (ĐT 2.1, sửa 20/11) |
| 2.23 | "đợi giảm giá rồi mua" | Điện thoại · Mua bán: không đánh giá · Bản thân | `D \| mua0 \| bt \| k \| k \|` | Ý định mua thuộc mua bán | Có (ĐT 2.1, thêm 20/11) |
| 2.24 | "cuối năm chắc lên đời 16 pro max" | Điện thoại · Mua bán: không đánh giá · Bản thân · Gọi tên iPhone 16 Pro Max | `D \| mua0 \| bt \| k \| t \| ip16prm` | Lên đời là mua bán | Có (HD 7) |
| 2.25 | "thay màn hết mấy triệu" | Điện thoại · Bảo hành & sửa chữa: không đánh giá · Hỏi | `D \| bh0 \| hoi \| k \| k \|` | Thay linh kiện là sửa chữa | Có (ĐT 2.1) |
| 2.26 | "Xiaomi đỉnh thật" | Điện thoại · Hãng: khen · Đánh giá · Chỉ hãng | `D \| hang+ \| dg \| k \| h \|` | Nói hãng nói chung | Có (ĐT 2.2) |
| 2.27 | "Xiaomi 14 ngon" | Điện thoại · Cả máy: khen · Đánh giá · Gọi tên Xiaomi 14 | `D \| mc+ \| dg \| k \| t \| xiaomi14` | Có số đời là một máy cụ thể, nên là cả máy chứ không phải hãng | Có (ĐT 2.2) |
| 2.28 | "fan táo lúc nào cũng vậy" | Điện thoại · Hãng: không đánh giá · Công kích · Chỉ hãng | `D \| hang0 \| ck \| k \| h \|` | Cà khịa người, không phải chê máy | Có (ĐT 7 điểm 5, HD 7) |
| 2.29 | "pin bao nhiêu mAh vậy" | Điện thoại · Pin: không đánh giá · Hỏi | `D \| pin0 \| hoi \| k \| k \|` | Hỏi mà không nói tốt dở | Có (ĐT 4) |
| 2.30 | "pin được bao lâu, chắc yếu" | Điện thoại · Pin: chê · Hỏi, Đánh giá | `D \| pin- \| hoi, dg \| k \| k \|` | Có kèm đoán là yếu, nên là chê | Có (ĐT 4); mục đích suy ra |
| 2.31 | "pin hơi yếu nhưng chấp nhận được" | Điện thoại · Pin: chê · Đánh giá | `D \| pin- \| dg \| k \| k \|` | Chê nhẹ vẫn là chê | Có (ĐT 4, HD 4) |
| 2.32 | "tuyệt vời, 3 tiếng hết pin" | Điện thoại · Pin: chê · Đánh giá | `D \| pin- \| dg \| k \| k \|` | Mỉa mai rõ thì gán theo nghĩa thật | Có (ĐT 0, HD 1) |
| 2.33 | "pin trâu, iPhone cũng vậy" | Điện thoại · Pin: khen · Đánh giá · Chỉ hãng | `D \| pin+ \| dg \| k \| h \|` | Không nói bên nào hơn, nên không phải so sánh | Có (ĐT 4) |
| 2.34 | "chip mạnh lên, RAM khan hiếm nên giá tăng" | Điện thoại · Giá: không đánh giá · Thông tin | `D \| gia0 \| tt \| k \| k \|` | Chip, RAM chỉ là lý do; chỉ gán phần mà câu thật sự bàn | Có (HD 4); thái độ, mục đích suy ra |
| 2.35 | "máy mình sọc màn rồi" | Điện thoại · Màn hình: chê · Báo lỗi · Đã dùng: có | `D \| man- \| bl \| c \| k \|` | Lỗi máy của mình: báo lỗi, chê, đã dùng | Có (ĐT 3, ĐT 4) |
| 2.36 | "nghe nói máy này hay lỗi" | Điện thoại · Cả máy: chê · Đánh giá | `D \| mc- \| dg \| k \| k \|` | Không phải máy của mình, nên là đánh giá chứ không phải báo lỗi | Có (ĐT 3); phần suy ra |

## 3. Máy được nhắc, tên máy, so sánh (chiều 6 và cách ghi máy)

| # | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 3.1 | "S24 Ultra đẹp" | … · Gọi tên S24 Ultra | `… \| t \| s24u` | Hãng hay dòng kèm số đời | Có (ĐT 6) |
| 3.2 | "Samsung đẹp" | … · Chỉ hãng | `… \| h \|` | Không có đời máy | Có (ĐT 6) |
| 3.3 | "dòng Pro Max pin trâu" | … · Chỉ hãng | `… \| h \|` | Dòng chung, không có đời | Có (HD 6) |
| 3.4 | "con này pin trâu" | … · Không nhắc | `… \| k \|` | "Con này", "máy này" không phải tên máy | Có (ĐT 6) |
| 3.5 | "máy này pin trâu" (dưới video về S24 Ultra) | … · Không nhắc | `D \| pin+ \| dg \| k \| k \|` | Không suy tên máy từ video | Có (ĐT 0, HD 6) |
| 3.6 | "HTC M8 hồi đó đỉnh" | … · Gọi tên HTC M8 | `D \| mc+ \| dg \| k \| t \| htcm8` | Máy ngoài danh mục: viết liền, chữ thường | Có (ĐT 6, sửa 24/11) |
| 3.7 | "Note 3 vẫn dùng tốt" | … · Gọi tên Galaxy Note 3 | `… \| t \| note3` | Ghi đúng đời máy được nhắc, không đổi sang máy gần giống có trong danh mục (vd `note10plus`) | Suy ra (ĐT 6) |
| 3.8 | "Vivo X100 Pro chụp đẹp" | … · Gọi tên Vivo X100 Pro | `… \| t \| vivox100p` | Mã máy không phân biệt hoa thường (danh mục ghi `vivoX100p`) | Có (ĐT 6, thêm 24/11) |
| 3.9 | "cam S24U đẹp, pin ip15 yếu" | Camera: khen, của S24U; Pin: chê, của iPhone 15 PM · Gọi tên 2 máy | `D \| cam+@s24u, pin-@ip15prm \| dg \| k \| t \| s24u; ip15prm` | Gọi tên từ hai máy thì mỗi phần ghi máy của nó | Có (ĐT 8.1, HD 9) |
| 3.10 | "pin S24U trâu hơn ip15 pro max nhiều" | Pin: so sánh, S24U hơn · Gọi tên 2 máy | `D \| pin=@s24u>ip15prm \| dg \| k \| t \| s24u; ip15prm` | Máy hơn đứng trước dấu `>` | Có (HD 7, HD 9) |
| 3.11 | "pin S24U với ip15 như nhau" | Pin: so sánh, ngang nhau | `D \| pin=@s24u~ip15prm \| dg \| k \| t \| s24u; ip15prm` | Ngang nhau dùng `~` | Có (ĐT 8.1, HD 9) |
| 3.12 | "Note 4 pin trâu hơn ip6, mà nói chung iOS vẫn mượt" | Pin: so sánh, Note 4 hơn; Phần mềm: khen, không thuộc máy nào được gọi tên | `D \| pin=@note4>ip6, pm+@? \| dg \| k \| t \| note4; ip6` | Phần nói chung về hệ điều hành ghi `@?` | Có (ĐT 8.1, thêm 23/11) |
| 3.13 | "S24U với ip15 đều đẹp, nhưng fan táo lúc nào cũng cãi" | Thiết kế: khen (S24U); Thiết kế: khen (ip15); Hãng: không đánh giá (`@?`) · Đánh giá, Công kích | `D \| tk+@s24u, tk+@ip15prm, hang0@? \| dg, ck \| k \| t \| s24u; ip15prm` | Phần về fan không thuộc máy nào | Có (ĐT 8.1) |
| 3.14 | "con này pin trâu hơn ip15, còn S24U thì cam đẹp" | Pin: so sánh, "con này" hơn ip15; Camera: khen (S24U) | `D \| pin=@?>ip15prm, cam+@s24u \| dg \| k \| t \| ip15prm; s24u` | So sánh với máy không gọi tên: bên đó ghi `?` | Có (ĐT 8.1) |
| 3.15 | "con này pin trâu hơn ip15" | Pin: so sánh (không ghi bên hơn) · Gọi tên iPhone 15 PM | `D \| pin= \| dg \| k \| t \| ip15prm` | Chỉ gọi tên một máy thì không ghi `@`, nên không ghi được bên hơn (hạn chế đã biết) | Có (HD 9, ĐT 9) |
| 3.16 | "con này cam đẹp, còn ip15 pin trâu" | Camera: khen; Pin: khen · Gọi tên iPhone 15 PM | `D \| cam+, pin+ \| dg \| k \| t \| ip15prm` | Gọi tên một máy: mọi phần tính cho máy đó, kể cả lời khen camera của "con này" (hạn chế đã biết) | Có (ĐT 9, HD 9) |

## 4. Viết để làm gì (chiều 3)

| # | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 4.1 | "có bản 5G chưa" | Điện thoại · Phần cứng khác: không đánh giá · Hỏi | `D \| pc0 \| hoi \| k \| k \|` | Hỏi thông tin | Có (ĐT 3) |
| 4.2 | "ai cho xin link mua" | Điện thoại · Mua bán: không đánh giá · Hỏi | `D \| mua0 \| hoi \| k \| k \|` | Xin link là hỏi | Có (ĐT 3) |
| 4.3 | "chỗ mua uy tín là cửa hàng X nhé" (trả lời) | Điện thoại · Mua bán: không đánh giá · Thông tin | `D \| mua0 \| tt \| k \| k \|` | Trả lời, chỉ chỗ | Có (ĐT 3) |
| 4.4 | "xách tay nên không có bảo hành hãng" | Điện thoại · Mua bán; Bảo hành: không đánh giá · Thông tin | `D \| mua0, bh0 \| tt \| k \| k \|` | Giải thích | Có (ĐT 3); phần suy ra |
| 4.5 | "đi đường dài thì chọn iPhone" | Điện thoại · Hãng: khen · Đề nghị · Chỉ hãng | `D \| hang+ \| dn \| k \| h \|` | Khuyên người khác | Có (ĐT 3); phần, thái độ suy ra |
| 4.6 | "anh test thử dưới nước đi" | Ngữ cảnh · Đề nghị | `N \| \| dn \| k \| k \|` | Yêu cầu người review | Có (ĐT 3) |
| 4.7 | "đố anh trên tay được máy Việt nào" | Ngữ cảnh · Đề nghị | `N \| \| dn \| k \| k \|` | Thách người review là đề nghị, không phải đùa | Có (ĐT 3, HD 5) |
| 4.8 | "mình đang định mua" | Điện thoại · Mua bán: không đánh giá · Bản thân | `D \| mua0 \| bt \| k \| k \|` | Kể chuyện mình, ý định mua | Có (ĐT 3, ĐT 2.1) |
| 4.9 | "máy tao xanh màn, đang chờ bảo hành" | Điện thoại · Màn hình: chê; Bảo hành: không đánh giá · Báo lỗi · Đã dùng: có | `D \| man-, bh0 \| bl \| c \| k \|` | Lỗi máy của mình | Có (ĐT 3) |
| 4.10 | reply "chuẩn, mình cũng thấy vậy" | Người bình luận · Tranh luận | `B \| \| tl \| k \| k \|` | Có chữ "chuẩn" | Có (ĐT 3) |
| 4.11 | reply "chưa chắc đâu, bản nội địa còn mạnh hơn" | Điện thoại · Hiệu năng: so sánh · Tranh luận, Đánh giá | `D \| hn= \| tl, dg \| k \| k \|` | Có chữ "chưa chắc"; kèm nhận xét về máy | Có (ĐT 3); phần suy ra |
| 4.12 | reply nói ngược ý cha: "hàng xách tay bản quốc tế không có ứng dụng rác đâu" | Điện thoại · Phần mềm: không đánh giá · Thông tin (**không** tranh luận) | `D \| pm0 \| tt \| k \| k \|` | Không có chữ tỏ đồng ý hay phản đối thì gán theo nội dung | Có (ĐT 3, luật 20/11) |
| 4.13 | reply "làm sao có chống nước được" | … · Tranh luận, Đánh giá | `… \| tl, dg \| …` | "Làm sao có… được" là cách nói phản bác, cùng nghĩa "làm gì có" | Suy ra (ĐT 3: danh sách chữ là ví dụ) |
| 4.14 | reply "thế 6s+ thì sao?" (hỏi thật) | … · Hỏi | `… \| hoi \| …` | Có chữ "thì sao" nhưng dùng để hỏi, không phải để cãi | Suy ra (ĐT 3) |
| 4.15 | "màu này hợp rơi tự do" | … · Đùa | `… \| dua \| …` | Cố ý gây cười, ví von | Có (ĐT 3) |
| 4.16 | "ông hoàng phá máy" | … · Đùa | `… \| dua \| …` | Đặt biệt danh để cười | Có (ĐT 3) |
| 4.17 | "pin trâu :))" | Điện thoại · Pin: khen · Đánh giá (không đùa) | `D \| pin+ \| dg \| k \| k \|` | Emoji cười một mình chưa đủ là đùa | Có (ĐT 3, HD 5) |
| 4.18 | "nhận tiền nên khen chứ gì" | Ngữ cảnh · Công kích | `N \| \| ck \| k \| k \|` | Mỉa người review | Có (ĐT 3) |
| 4.19 | "trêu anh review tí thôi" | Ngữ cảnh · Đùa | `N \| \| dua \| k \| k \|` | Trêu nhẹ, vô hại | Có (ĐT 3) |
| 4.20 | "cho em xin một suất" | Ngữ cảnh · Minigame | `N \| \| mg \| k \| k \|` | Xin quà | Có (ĐT 3) |
| 4.21 | "cảm ơn anh vì minigame" | Ngữ cảnh · Xã giao | `N \| \| xg \| k \| k \|` | Cảm ơn, không dự thi | Có (ĐT 3) |
| 4.22 | "lên đời trợ giá 5 triệu, link ở đây" | Ngữ cảnh · Quảng cáo | `N \| \| qc \| k \| k \|` | Quảng cáo bán hàng: `N`, không gán phần nào dù có nhắc giá (chốt 28/11, xem 9.1) | Có (ĐT 3; ĐT 7 điểm 20) |
| 4.23 | "ib zalo nhận máy free" | Ngữ cảnh · Quảng cáo | `N \| \| qc \| k \| k \|` | Lừa đảo gộp vào quảng cáo | Có (HD 7, ĐT 8) |
| 4.24 | "mua ở cửa hàng X rẻ hơn đấy" | Điện thoại · Mua bán; Giá: không đánh giá · Thông tin | `D \| mua0, gia0 \| tt \| k \| k \|` | Người dùng chỉ chỗ mua, không phải quảng cáo | Có (ĐT 3); phần suy ra |
| 4.25 | "cảm ơn, nhưng pin yếu quá" | Điện thoại · Pin: chê · Xã giao, Đánh giá | `D \| pin- \| xg, dg \| k \| k \|` | Hai mục đích | Có (ĐT 3) |
| 4.26 | "chúc kênh ngày càng phát triển" | Ngữ cảnh · Xã giao | `N \| \| xg \| k \| k \|` | Chúc là xã giao | Có (HD 5) |

## 5. Đã dùng máy (chiều 5)

| # | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 5.1 | "đang xài S23U, pin ổn" | Điện thoại · Pin: khen · Đánh giá · Đã dùng: có · Gọi tên S23 Ultra | `D \| pin+ \| dg \| c \| t \| s23u` | "Đang xài" là nói rõ. Kể chuyện mình để khen chê thì mục đích chỉ là đánh giá, không thêm "bản thân" | Có (ĐT 5, HD 5) |
| 5.2 | "con em mua chưa được tháng đã chết màn" | … · Màn hình: chê · Báo lỗi · Đã dùng: có | `D \| man- \| bl \| c \| k \|` | Máy của người nhà cũng tính | Có (ĐT 5) |
| 5.3 | "dùng 2 năm rồi vẫn ngon" | … · Cả máy: khen · Đánh giá · Đã dùng: có | `D \| mc+ \| dg \| c \| k \|` | "Dùng 2 năm" là nói rõ | Có (ĐT 5) |
| 5.4 | "nghe bạn bảo máy này nóng" | … · Hiệu năng: chê · Đánh giá · Đã dùng: không rõ | `D \| hn- \| dg \| k \| k \|` | Nghe người khác kể | Có (ĐT 5) |
| 5.5 | "xài thực tế mình thấy chả khác gì" | … · Đã dùng: có | `… \| c \| …` | "Mình xài" là nói rõ | Suy ra (ĐT 5) |
| 5.6 | "đặt S22 Ultra rồi, đang chờ ship" | … · Mua bán: không đánh giá · Bản thân · Đã dùng: không rõ | `D \| mua0 \| bt \| k \| t \| s22u` | Chưa dùng thì gộp vào "không rõ" | Có (ĐT 8: "chưa dùng" gộp vào `khong_ro`) |

## 6. Reply và bình luận cha

| # | Bình luận cha | Bình luận con | Nhãn của con | Vì sao | Đặc tả |
|---|---|---|---|---|---|
| 6.1 | "pin máy này trâu" | "chuẩn bạn ơi" | Người bình luận · Tranh luận | Con không tự nói gì về máy; chủ đề của cha không tính cho con | Có (HD 3, lỗi hay gặp nhất) |
| 6.2 | "cam máy này xấu" | "chuẩn, đồng ý" | Người bình luận · Tranh luận | Như trên | Có (HD 7) |
| 6.3 | "pin máy này yếu" | "đúng rồi, pin nó yếu thật" | Điện thoại · Pin: chê · Tranh luận, Đánh giá | Có chữ "đúng rồi"; con tự nói về pin, nên là điện thoại chứ không phải người bình luận | Có (ĐT 1) |
| 6.4 | "S24U pin trâu" | "nó sạc chậm lắm" | Điện thoại · Pin: chê · Đánh giá · Không nhắc | Đọc cha để hiểu "nó" là máy; nhưng con không gọi tên máy, nên nhắc máy là "không nhắc" | Suy ra (ĐT 0, ĐT 6) |
| 6.5 | "cam con này đẹp" | "mua ở đâu vậy bạn" | Điện thoại · Mua bán: không đánh giá · Hỏi | Lời khen camera là của cha, không gán cho con | Có (HD 1, HD 8) |
| 6.6 | "S24U pin trâu" | "của mình thì tụt nhanh lắm" | Điện thoại · Pin: chê · Báo lỗi · Đã dùng: có | Máy của mình đang bị tụt pin | Suy ra (ĐT 3, ĐT 5) |
| 6.7 | "S24U đẹp" | "đẹp" | Điện thoại · Thiết kế: khen · Đánh giá | Con nói tiếp đúng chuyện của cha, nên biết "đẹp" là nói máy | Có (ĐT 1, phép thử của `khong_xac_dinh`) |

## 7. Câu ngắn hay gặp trong dữ liệu

Các câu dưới đây lặp lại nhiều lần trong file nhãn LLM đợt 24/11 và hay bị gán mỗi lần một kiểu (xem notebook `notebooks/3_eda_labeled_data.ipynb` phần 4). Bảng ghi nhãn đúng khi câu **đứng một mình, không phải reply**.

| # | Câu | Nhãn đúng | Trên phiếu | LLM hay gán | Đặc tả |
|---|---|---|---|---|---|
| 7.1 | "đẹp", "đẹp quá", "quá đẹp" | Không xác định · Đánh giá | `X \| \| dg` | Điện thoại + thiết kế khen, hoặc điện thoại + cả máy khen | Có (ĐT 2.2: "đẹp quá" không rõ cái gì) |
| 7.2 | "ngon", "tuyệt", "đỉnh" | Không xác định · Đánh giá | `X \| \| dg` | Điện thoại + cả máy khen | Suy ra (ĐT 1: "đỉnh thật" là `X`) |
| 7.3 | "hay", "hay quá" | Không xác định · Đánh giá | `X \| \| dg` | Lúc không xác định, lúc ngữ cảnh | Suy ra (ĐT 1, phép thử). Có chữ "video hay" thì mới là ngữ cảnh |
| 7.4 | "ok", "hi", "wow" | Không xác định · Xã giao | `X \| \| xg` | Khá ổn | Suy ra (ĐT 3) |
| 7.5 | ".", "😂", "=)))" | Không xác định; "." là mục đích không xác định, emoji cười là xã giao | `X \| \| x` hay `X \| \| xg` | Ổn | Có (ĐT 8, HD 7) |
| 7.6 | "cmt đầu", "xem đầu", "cmt 1" | Ngữ cảnh · Bản thân (khoe) | `N \| \| bt` | Ngữ cảnh + xã giao, đôi khi không xác định | Có (ĐT 7 điểm 16, chốt 24/11) |
| 7.7 | "249g" (chỉ một con số) | Không xác định · Không xác định | `X \| \| x` | Điện thoại + thiết kế | Suy ra (ĐT 1: không đoán từ video) |
| 7.8 | "ước mơ" | Không xác định · Bản thân | `X \| \| bt` | Điện thoại + mua bán | Suy ra (ĐT 1) |

## 8. Quyết thêm ngày 24/11

Mười tình huống dưới đây gặp nhiều trong nhãn LLM đợt 24/11 mà trước đó đặc tả chưa nói. Trưởng nhóm chốt ngày 24/11; luật đầy đủ ở [đặc tả bộ nhãn mục 7](dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-1911), điểm 10–19, và đã đưa vào hướng dẫn gán.

| # | Tình huống | Câu ví dụ | Nhãn | Trên phiếu | Vì sao | Đặc tả |
|---|---|---|---|---|---|---|
| 8.1 | Hỏi chọn giữa hai máy | "nên mua Note 3 hay S5 giờ" | Điện thoại · Cả máy: không đánh giá, cho từng máy · Hỏi · Gọi tên Note 3, S5 | `D \| mc0@note3, mc0@s5 \| hoi \| k \| t \| note3; s5` | Chưa nói bên nào hơn nên không phải so sánh. LLM hay gán `mc=` | Có (ĐT 7 điểm 10) |
| 8.1b | … và nói rõ bên hơn | "Note 3 hơn S5 nhiều" | Điện thoại · Cả máy: so sánh, Note 3 hơn · Đánh giá | `D \| mc=@note3>s5 \| dg \| k \| t \| note3; s5` | Có bên hơn thì mới là so sánh | Có (ĐT 7 điểm 10) |
| 8.2 | So sánh hệ điều hành, không gọi tên máy | "iOS mượt hơn Android nhiều" | Điện thoại · Phần mềm: so sánh · Đánh giá · Chỉ hãng | `D \| pm= \| dg \| k \| h \|` | So sánh hãng hay hệ điều hành vẫn là so sánh; không có máy nên không ghi `@` | Có (ĐT 7 điểm 11) |
| 8.2b | So sánh hãng | "Samsung bền hơn Xiaomi" | Điện thoại · Độ bền: so sánh · Đánh giá · Chỉ hãng | `D \| db= \| dg \| k \| h \|` | Như trên | Có (ĐT 7 điểm 11) |
| 8.3 | Reply so sánh với máy chỉ có ở bình luận cha | cha: "S24U pin trâu"; con: "ip15 còn trâu hơn" | Điện thoại · Pin: so sánh · Đánh giá · Gọi tên iPhone 15 PM | `D \| pin= \| dg \| k \| t \| ip15prm` | Tên máy chỉ lấy từ chính bình luận con; không ghi được bên hơn | Có (ĐT 7 điểm 12) |
| 8.4 | Máy cụ thể mà tên không có số đời | "iPhone SE nhỏ gọn dễ cầm" | Điện thoại · Thiết kế: khen · Đánh giá · Gọi tên iPhone SE | `D \| tk+ \| dg \| k \| t \| ipse` | iPhone SE, iPhone Air, Pixel Fold là một máy cụ thể, không phải cả dòng | Có (ĐT 7 điểm 13) |
| 8.4b | … còn tên dòng một mình | "Pixel chụp đẹp" | Điện thoại · Camera: khen · Đánh giá · Chỉ hãng | `D \| cam+ \| dg \| k \| h \|` | "Pixel", "iPhone", "dòng Pro Max" một mình là cả dòng | Có (ĐT 7 điểm 13) |
| 8.5 | Ngầm cho biết là máy của mình | "có nên bán ip7+ để lên đời không" | Điện thoại · Mua bán: không đánh giá · Hỏi · Đã dùng: **không rõ** · Gọi tên iPhone 7 Plus | `D \| mua0 \| hoi \| k \| t \| ip7plus` | Chiều 5 chỉ gán "có" khi nói rõ ("máy mình", "đang xài") | Có (ĐT 7 điểm 14) |
| 8.5b | … kể lỗi đang gặp mà không nói rõ máy mình | "lên bản mới tụt pin nhanh quá" | Điện thoại · Pin: chê; Phần mềm: chê · Báo lỗi · Đã dùng: **không rõ** | `D \| pin-, pm- \| bl \| k \| k \|` | Mục đích vẫn là báo lỗi theo mục 3; chiều 5 vẫn đòi nói rõ | Có (ĐT 7 điểm 14) |
| 8.6 | So sánh hai phiên bản của cùng máy | "bản nội địa mạnh hơn bản quốc tế" | Điện thoại · Hiệu năng: so sánh · Đánh giá | `D \| hn= \| dg \| k \| k \|` | Hai bên không phải hai máy trong `ten_may`, nên không ghi bên hơn | Có (ĐT 7 điểm 15) |
| 8.7 | Khoe xem sớm | "cmt đầu nè" | Ngữ cảnh · Bản thân | `N \| \| bt \| k \| k \|` | Xem sớm thuộc ngữ cảnh; khoe là bản thân | Có (ĐT 7 điểm 16) |
| 8.8 | Tiếng Việt không dấu, teencode | "pin trau that"; "ko bít mua con nào" | Tiếng Việt: **có** · … gán các chiều như thường | `tieng_viet = co`; `D \| pin+ \| dg \| k \| k \|` | Vẫn là tiếng Việt | Có (ĐT 7 điểm 17) |
| 8.9 | Khen chê tiếng, hình của video | "hôm nay thu âm nhỏ khó nghe quá"; "video mờ quá" | Ngữ cảnh · Đánh giá | `N \| \| dg \| k \| k \|` | Không phải lỗi máy, nên không phải báo lỗi. LLM hay gán `bl` | Có (ĐT 7 điểm 18) |
| 8.10 | Tên hãng ghi vào cột tên máy | "iPhone giữ giá ghê" | Điện thoại · Giá: khen · Đánh giá · Chỉ hãng | `D \| gia+ \| dg \| k \| h \|` (**không** ghi `ten_may = iphone`) | Chỉ nhắc hãng thì để trống tên máy. Lệnh kiểm phiếu báo lỗi nếu `ten_may` là `iphone`, `xiaomi`, `samsung`… | Có (ĐT 7 điểm 19) |

## 9. Tình huống mới, chưa có trong đặc tả

| # | Tình huống | Câu ví dụ | Đề xuất | Trên phiếu | Vì sao còn phải chốt | Đặc tả |
|---|---|---|---|---|---|---|
| 9.1 | Quảng cáo, lừa đảo có nhắc chuyện mua bán, giá điện thoại | "lên đời trợ giá 5 triệu, link ở đây"; "thu cũ đổi mới giá cao, ib" | Ngữ cảnh · Quảng cáo, không gán phần nào: như câu mẫu dự minigame (ĐT 7 điểm 8), quảng cáo không phải ý kiến của người dùng | `N \| \| qc \| k \| k \|` | Theo thứ tự ở chiều 1 thì câu có ý về mua bán, giá là `D` (gán `mua`, `gia`), nên đề xuất này là một luật mới. Nhãn LLM đang chia ba ngả: 824 câu có mục đích quảng cáo thì 48% là `N`, 31% là `D`, 19% là `L` (số liệu minh họa, `nhan_sach.jsonl` ngày 25/11). Mẫu người gán có khoảng 100 câu ở các tầng spam | **Có từ 28/11**: trưởng nhóm chọn `N` (ĐT 7 điểm 20; [kế hoạch, quyết định 12](../0-chung/ke-hoach.md#3-quyết-định)). Nhãn LLM cũ không gán lại |

Gặp tình huống nào bảng trên chưa có thì ghi vào đây: câu ví dụ (tự soạn hay đã sửa chữ), đề xuất nhãn, lý do, nhãn "Chưa có". Trưởng nhóm chốt xong thì đưa vào đặc tả bộ nhãn, hướng dẫn gán, và chuyển dòng lên mục phù hợp.
