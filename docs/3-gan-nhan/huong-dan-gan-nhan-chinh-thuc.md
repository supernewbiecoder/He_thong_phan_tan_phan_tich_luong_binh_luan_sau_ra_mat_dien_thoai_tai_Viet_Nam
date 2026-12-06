# Hướng dẫn gán nhãn chính thức

> Mục đích: Cách gán nhãn một bình luận theo bộ nhãn chốt: thứ tự quyết, bảng tra nhanh, từng chiều, ví dụ, lỗi hay gặp, cách ghi máy và câu so sánh, cách điền phiếu; cập nhật lần cuối: 2026-11-28.

Bạn sẽ đọc từng bình luận YouTube và trả lời sáu câu hỏi về nó, gọi là sáu **chiều**:
1. Bình luận nói về cái gì: điện thoại, video, người khác…?
2. Nếu về điện thoại thì nói về phần nào: pin, camera, giá…?
3. Người viết viết để làm gì: đánh giá, hỏi, đùa, xin quà…?
4. Với từng phần ở câu 2: khen, chê, so sánh hay chỉ nhắc tới?
5. Người viết có nói rõ là máy của mình không?
6. Bình luận có gọi tên máy cụ thể nào không?

Nhãn bạn gán là **đáp án** dùng để chấm Gemini và các mô hình, nên cần gán đúng chữ người ta viết, không đoán thêm. Định nghĩa đầy đủ của từng nhãn nằm ở [đặc tả bộ nhãn](dac-ta-bo-nhan.md); nếu hai file nói khác nhau thì theo đặc tả và báo lại cho trưởng nhóm. Lấy mẫu nào, ai gán, phân xử thế nào nằm ở [đặc tả gán nhãn](dac-ta.md). Mọi ví dụ trong file này đều tự soạn, không chép bình luận thật.

Lịch sử: trưởng nhóm duyệt bản này ngày 20/11. Ngày 22/11 sửa cách ghi câu so sánh cho khớp đặc tả bộ nhãn: bên hơn ghi ngay trong nhãn (`pin=@s24u>ip15prm`), không ghi ở cột ghi chú nữa. Cùng ngày viết lại câu chữ cho dễ đọc, không đổi luật nào. Nhãn Gemini đã gán trước ngày 22/11 theo bản cũ ([đặc tả gán nhãn mục 3](dac-ta.md#3-nhãn-llm-gemini)). Ngày 23/11 thêm cách ghi `@?` cho phần không thuộc máy nào được gọi tên, trong bình luận gọi tên từ hai máy (mục 9). Những dòng gán trước đó mà gọi tên từ hai máy thì nên xem lại phần máy. Ngày 24/11: tên máy ngoài danh mục viết liền, không dấu cách (`htcm8`); mã máy không phân biệt hoa thường (mục 6). Cũng ngày 24/11 thêm 10 quyết định cho các ca gặp trong nhãn LLM ([đặc tả bộ nhãn mục 7](dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-1911), điểm 10–19), đã đưa vào các mục 3–9 dưới đây. Ngày 25/11 thêm bước cờ tiếng Việt vào thứ tự quyết (mục 1), dòng `tieng_viet` vào bảng tra (mục 2) và cách làm phiếu hiệu chỉnh (mục 10); không đổi luật nào. Tra nhanh theo kiểu câu ở [bảng tình huống](huong-dan-tinh-huong.md).

## 1. Gán một bình luận: thứ tự quyết

Làm theo thứ tự này cho mỗi bình luận:

1. **Đọc bình luận.** Nếu là trả lời của một bình luận khác (reply), đọc thêm bình luận cha, nhưng **chỉ để hiểu** "nó", "cái đó", "con số đó" là gì. Nhãn là của chính bình luận đang gán: lời khen, chê, so sánh nằm ở bình luận cha thì không tính cho bình luận con.
2. **Cờ tiếng Việt** (cột `tieng_viet`): `co` hay `khong`. Không dấu, viết tắt, teencode vẫn là `co`. Không phải tiếng Việt mà vẫn hiểu được thì vẫn gán đủ các chiều dưới đây.
3. **Chiều 1** (chọn một): bình luận nói về cái gì? Xét theo thứ tự ở mục 3, gặp cái đúng đầu tiên thì dừng.
4. **Chiều 2 và 4** (chỉ khi chiều 1 là `D`): bình luận nói về phần nào của máy, và với từng phần thì khen, chê, so sánh hay không đánh giá.
5. **Chiều 3** (chọn nhiều): người viết viết để làm gì.
6. **Chiều 5:** người viết có nói rõ máy là của mình hay của người nhà không.
7. **Chiều 6 và tên máy:** có gọi tên máy cụ thể không; có thì ghi tên máy.
8. **Chưa chắc chiều nào** thì ghi số của chiều đó vào cột `chua_chac`, lý do vào `ghi_chu`. Đừng bỏ trống để "tính sau".

Hai quy tắc dùng cho mọi chiều:
- **Gán theo chữ viết, không đoán.** Không suy từ tên video, không suy từ chuyện hay xảy ra.
- **Mỉa mai rõ thì gán theo nghĩa thật.** "Tuyệt vời, 3 tiếng hết pin" là chê pin.

## 2. Bảng tra nhanh

Trên phiếu, gõ chữ viết tắt hay tên đầy đủ đều được, chữ hoa hay thường đều được. Riêng cột `tieng_viet` chỉ nhận `co` hay `khong`, không viết tắt.

| Cột | Chọn | Viết tắt |
|---|---|---|
| `tieng_viet` | một | `co` · `khong` (ghi đủ chữ; `c`, `k` bị lệnh kiểm phiếu báo lỗi) |
| `lien_quan` (chiều 1) | một | `D` điện thoại · `N` video, kênh, minigame · `B` người bình luận khác · `L` không liên quan · `X` không xác định |
| `noi_ve_thai_do` (chiều 2 và 4) | nhiều | Viết phần được nói tới, liền sau là thái độ: `+` khen · `-` chê · `=` so sánh · `0` không đánh giá. Ví dụ `cam+-, gia0` |
| `muc_dich` (chiều 3) | nhiều | `dg` đánh giá · `hoi` hỏi · `tt` thông tin · `dn` đề nghị · `bt` bản thân · `bl` báo lỗi · `tl` tranh luận · `dua` đùa · `ck` công kích · `mg` minigame · `qc` quảng cáo, lừa đảo · `xg` xã giao · `x` không xác định |
| `da_dung` (chiều 5) | một | `c` nói rõ đã dùng · `k` không rõ |
| `may_nhac` (chiều 6) | một | `t` gọi tên máy · `h` chỉ nhắc hãng, dòng · `k` không nhắc |
| `ten_may` | nhiều | Mã máy, cách nhau bằng `;`, mỗi mã viết liền không dấu cách. Chỉ điền khi `may_nhac` là `t` |

Các phần của điện thoại (chiều 2):

| Viết tắt | Nhãn | Gồm |
|---|---|---|
| `pin` | `pin_sac` | pin, thời lượng, tụt pin, sạc, củ sạc |
| `man` | `man_hinh` | màn hình, tần số quét, độ sáng, tai thỏ, lỗ khoét, lỗi màn |
| `hn` | `hieu_nang` | chip, RAM, điểm số, game, độ mượt, đa nhiệm, **nóng máy, tản nhiệt** |
| `cam` | `camera` | chụp, quay, zoom, chống rung, màu ảnh, app camera |
| `tk` | `thiet_ke` | ngoại hình, màu máy, chất liệu, trọng lượng, kích thước; **máy đẹp, xấu nói chung** |
| `db` | `do_ben` | độ bền, rơi vỡ, chống nước, bung, nứt |
| `pm` | `phan_mem` | hệ điều hành, giao diện, cập nhật, ứng dụng, AI, thông báo, bản đồ, ngôn ngữ trong máy, quảng cáo hiện trong máy |
| `pc` | `phan_cung_khac` | bộ nhớ, SIM, 5G, wifi, vân tay, Face ID, bút, cổng, **loa, mic**, phụ kiện |
| `gia` | `gia` | giá bán, giá về Việt Nam, giữ giá, rớt giá, khuyến mãi |
| `mua` | `mua_ban` | mua ở đâu, khi nào, trả góp, xách tay, bán máy cũ, lên đời, **ý định mua** |
| `bh` | `bao_hanh_sua_chua` | bảo hành, sửa chữa, thay linh kiện, đổi trả |
| `mc` | `may_chung` | cả máy mà không nêu phần nào ("ngon", "đỉnh"); máy nên mua; đời mới nâng cấp gì |
| `hang` | `hang_nguoi_dung` | hãng, thương hiệu, fan, nhóm người mua |
| `khac` | `khac` | phần của máy chưa có ở trên (rất hiếm; ghi rõ ở `ghi_chu`) |

## 3. Chiều 1: nói về cái gì

Đi từ trên xuống, gặp dòng đúng đầu tiên thì dừng:

| Thứ tự | Nhãn | Khi nào |
|---|---|---|
| 1 | `D` `dien_thoai` | Có ít nhất một ý về điện thoại, tức là gán được ít nhất một nhãn ở chiều 2 |
| 2 | `N` `ngu_canh` | Nói về video, người làm video, người trong video, bài test trong video, minigame, quà |
| 3 | `B` `nguoi_binh_luan` | Chỉ nói với, hay nói về, một người bình luận khác (đồng ý, cãi, chửi), không có ý gì về máy |
| 4 | `L` `khong_lien_quan` | Chính trị, lịch sử, chuyện đời; **máy tính bảng, máy tính** |
| 5 | `X` `khong_xac_dinh` | Không biết nói về cái gì; chỉ có emoji, dấu câu, tiếng cười |

**Hai ngoại lệ của thứ tự trên.** Câu mẫu dự minigame và **quảng cáo, lừa đảo** là `N`, không gán phần nào ở chiều 2, kể cả khi câu khen một tính năng hay nhắc giá, mua bán ("lên đời trợ giá 5 triệu, link ở đây" → `N | | qc | k | k |`). Lý do: đó không phải ý kiến của người dùng ([đặc tả bộ nhãn mục 7](dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-1911), điểm 8 và điểm 20; điểm 20 chốt 28/11).

Khi phân vân có phải `X` không, tự hỏi: "bình luận này nói về cái gì?". Nếu câu trả lời không nằm trong chữ của bình luận (hay của bình luận cha, khi bình luận này nói tiếp đúng chuyện đó) thì là `X`.

Ba cái bẫy hay gặp nhất:

| Bẫy | Ví dụ tự soạn | Đúng | Hay gán sai thành |
|---|---|---|---|
| Reply chỉ đồng ý hay cãi, còn bình luận cha nói về máy | cha: "pin máy này trâu"; con: "chuẩn bạn ơi" | `B`, mục đích `tl` | `D`, vì lấy chủ đề của cha. Đây là lỗi nhiều nhất khi kiểm nhãn |
| Câu cụt, không rõ nói về cái gì | "nhìn chán thật"; "chỉ một từ: xấu" | `X` | `D`, vì đoán là nói về máy |
| Yêu cầu test mà chỉ nêu tên thứ cần test | "thử với chip X đi anh"; "thách drop test máy Y" | `N`, `dn` | `D`. Phải có một nhận xét hay thông tin về máy mới là `D`, như "test xuất màn hình đi, con này xuất được HDMI" |

Thêm mấy trường hợp:
- **Câu mẫu dự minigame**, kể cả khi có khen tính năng máy ("Mình thích màn 120Hz, số may mắn 123"), là `N` với mục đích `mg`. Không gán chiều 2 và 4, vì đó là câu theo mẫu, không phải ý kiến thật.
- **Bài test trong video** ("test pin kiểu này không thực tế") là `N`, không gán khía cạnh.
- **Khen chê tiếng, hình, cách làm của video** ("hôm nay thu âm nhỏ khó nghe quá", "video mờ quá") là `N`, mục đích `dg`. Không phải `bl`, vì không phải lỗi của máy.
- **"Cmt đầu", "xem đầu", "cmt 1"** là `N`, mục đích `bt` (khoe).
- **Câu một hai chữ** ("đẹp", "ngon", "hay", "tuyệt") đứng một mình, không phải reply, là `X`: không biết cái gì đẹp, cái gì ngon.

## 4. Chiều 2 và 4: phần nào, thái độ ra sao

**Chiều 2: phần nào của máy.**
- Gán đủ mọi phần mà bình luận tự nói tới, mỗi phần một nhãn.
- Phần chỉ được nêu ra làm lý do hay làm ví dụ thì không tách thành nhãn riêng. "Chip mạnh lên, RAM khan hiếm nên giá tăng" chỉ là `gia`.
- Với chữ "đẹp", "xấu", xem nó tả cái gì: "máy này đẹp" là `tk`, "chụp đẹp" là `cam`, "giá này đẹp" là `gia`. Còn "ngon", "đỉnh", "tốt" mà không nêu phần nào thì là `mc`.
- `mua` hay `mc`: chuyện người dùng mua hay đổi máy (mua ở đâu, lúc nào, lên đời, định mua) là `mua`. Chuyện đời máy mới **nâng cấp gì** so với đời trước là `mc`.
- `hang` hay `mc`: nói về hãng, fan, người mua nói chung là `hang`. Nói về một máy cụ thể là `mc` (hay phần cụ thể của máy đó).

**Chiều 4: thái độ với từng phần.**

| Ký hiệu | Khi nào | Không phải |
|---|---|---|
| `+` khen | Nói phần đó tốt, kể cả khen nhẹ | |
| `-` chê | Nói phần đó dở, hay báo lỗi | "pin hơi yếu nhưng chấp nhận được" vẫn là `-` |
| `=` so sánh | So với máy khác, hãng khác ("iOS mượt hơn Android") hay phiên bản khác của cùng máy ("bản nội địa mạnh hơn"), và **nói rõ bên nào hơn** hay ngang nhau. Nếu cả hai máy đều được gọi tên, ghi bên hơn ngay trong nhãn: `=@máy hơn>máy kém`, ngang nhau thì `=@a~b` (mục 9). **Không** ghi bên hơn ở `ghi_chu` | "pin trâu, iPhone cũng vậy" (không nói bên nào hơn) là `+`; "nên mua Note 3 hay S5" (chỉ hỏi chọn) là `0`, mục đích `hoi` |
| `0` không đánh giá | Hỏi, nhắc, giải thích, dự đoán mà không nói tốt hay dở; cà khịa hay bênh hãng mà không kèm lời khen chê | "pin được bao lâu, chắc yếu" là `-` |

Một phần vừa được khen vừa bị chê ("cam ngày đẹp, đêm kém") thì ghi cả hai: `cam+-`.

## 5. Chiều 3: viết để làm gì

Gán mọi mục đích có trong bình luận, có thể nhiều cái.

| Nhãn | Khi nào | Cẩn thận |
|---|---|---|
| `dg` đánh giá | Khen, chê, nhận xét, so sánh, dự đoán | Không gán chỉ vì có tên máy. Câu chỉ hỏi thì là `hoi` |
| `hoi` hỏi | Hỏi thông tin, xin link | |
| `tt` thông tin | Giải thích, trả lời câu hỏi, nhắc một thông tin | |
| `dn` đề nghị | Khuyên, góp ý, yêu cầu, **thách người review làm gì** | Thách người review không phải `dua` |
| `bt` bản thân | Kể chuyện mình, khoe, than, mong muốn, định mua, lo ngại; khoe xem sớm ("cmt đầu") | Kể để khen chê thì chỉ `dg`. Lỗi máy của mình thì `bl` |
| `bl` báo lỗi | Lỗi, hỏng hóc của máy mình hay của người nhà | Nghe nói máy hay lỗi thì là `dg` |
| `tl` tranh luận | Đồng ý, phản bác, bênh, cãi. **Phải có chữ tỏ thái độ**: "đúng", "chuẩn", "công nhận", "sai", "không phải", "chưa chắc", "làm gì có", "thì sao" | Nói khác ý cha mà không có những chữ đó thì gán theo nội dung (`tt`, `dg`) |
| `dua` đùa | **Cố ý gây cười**: chơi chữ, nói quá, ví von, đặt biệt danh, kể chuyện để cười | Emoji cười hay ":))" một mình chưa đủ. Có ý chính khác thì gán cả hai |
| `ck` công kích | Cà khịa, chửi, mỉa mai nhắm vào người hay nhóm người | Trêu nhẹ, vô hại thì là `dua` |
| `mg` minigame | Dự thi, xin quà, xin suất | Cảm ơn vì có minigame thì là `xg` |
| `qc` quảng cáo | Quảng cáo bán hàng, mời liên hệ ngoài, **lừa đảo, cờ bạc, kiếm tiền online** | Người dùng chỉ chỗ mua rẻ thì là `tt` |
| `xg` xã giao | Chào, cảm ơn, chúc, chỉ cười | |
| `x` không xác định | Không hiểu viết để làm gì | |

## 6. Chiều 5, 6 và tên máy

**Chiều 5, cột `da_dung`.** Gán `c` khi bình luận **nói rõ** máy là của mình hay của người nhà: "máy mình", "đang xài", "mua về", "dùng 2 năm". Còn lại là `k`, kể cả khi đoán được người viết có dùng: "có nên bán ip7+ để lên đời", "lên bản mới tụt pin nhanh quá" đều là `k`, vì không nói rõ máy của mình. Câu thứ hai vẫn có mục đích `bl` nếu đang kể lỗi gặp phải.

**Chiều 6, cột `may_nhac`:**

| Nhãn | Khi nào | Ví dụ |
|---|---|---|
| `t` | Có tên một máy cụ thể: hãng hay dòng **kèm số đời**, hay tên riêng của một máy không có số | "S24 Ultra", "14 pro max", "Note 10", "Redmi Note 13 Pro"; "iPhone SE", "iPhone Air" |
| `h` | Chỉ có hãng hay dòng chung, không có đời | "Samsung", "iPhone", "dòng Pro Max", "Redmi" |
| `k` | Không nhắc máy hay hãng nào | "con này", "máy này" |

**Cột `ten_may`.** Khi `may_nhac` là `t`, ghi **mọi máy được gọi tên**, cách nhau bằng `;`. Dùng mã trong danh mục, tức trường `name` của `config/pipeline.yaml` (vd `s24u`, `ip15prm`, `note10plus`, `xiaomi14`). Máy không có trong danh mục thì ghi hãng hay dòng kèm số đời, **viết liền, chữ thường, không dấu cách**: "HTC M8" ghi `htcm8`, "Zenfone 5" ghi `zenfone5`. Tên có dấu cách không ghi được sau `@` (mục 9), nên lệnh kiểm phiếu báo lỗi. Chữ hoa hay thường đều được: `vivoX100p` và `vivox100p` là một máy. **Không ghi tên hãng hay dòng** (`iphone`, `xiaomi`, `samsung`) vào `ten_may`: chỉ nhắc hãng thì `may_nhac` là `h` và để trống cột này; lệnh kiểm phiếu báo lỗi nếu gặp. **Không suy tên máy từ video.**

Hãy chọn mã từ danh sách thả xuống trên phiếu, đừng gõ tự do. Ở lô gán thử D2, hai người chỉ khớp tên máy 9 trên 12 lần, phần lớn vì mỗi người viết một kiểu ("note20ultra" với `note20u`).

## 7. Ví dụ đủ cột

Cột theo thứ tự: `lien_quan` | `noi_ve_thai_do` | `muc_dich` | `da_dung` | `may_nhac` | `ten_may`.

| Bình luận | Nhãn | Vì sao |
|---|---|---|
| "S24 Ultra chụp đêm đẹp nhưng giá chát quá" | `D` \| `cam+, gia-` \| `dg` \| `k` \| `t` \| `s24u` | Hai phần, hai thái độ |
| "pin S24U trâu hơn ip15 pro max nhiều" | `D` \| `pin=@s24u>ip15prm` \| `dg` \| `k` \| `t` \| `s24u; ip15prm` | So sánh có bên hơn: máy hơn đứng trước `>` |
| "máy mình dùng 2 tháng, sạc là nóng ran" | `D` \| `hn-` \| `bl` \| `c` \| `k` \| | Nóng máy thuộc `hn`; lỗi máy của mình là `bl` |
| "con này bao nhiêu tiền vậy shop" | `D` \| `gia0` \| `hoi` \| `k` \| `k` \| | Hỏi giá, không đánh giá |
| "cuối năm chắc lên đời 16 pro max" | `D` \| `mua0` \| `bt` \| `k` \| `t` \| `ip16prm` | Ý định mua, lên đời là `mua` |
| "máy này đẹp thật" | `D` \| `tk+` \| `dg` \| `k` \| `k` \| | Máy đẹp nói chung là `tk` |
| "fan táo lúc nào cũng vậy" | `D` \| `hang0` \| `ck` \| `k` \| `h` \| | Cà khịa người, nên thái độ `0` |
| cha: "cam máy này xấu"; con: "chuẩn, đồng ý" | `B` \| \| `tl` \| `k` \| `k` \| | Bình luận con không tự nói gì về máy |
| "nhìn chán ghê" | `X` \| \| `dg` \| `k` \| `k` \| | Không rõ cái gì chán |
| "anh test drop máy X đi" | `N` \| \| `dn` \| `k` \| `t` \| (mã máy X) | Yêu cầu test, chỉ nêu tên máy |
| "Mình thích camera 108MP, số may mắn 456" | `N` \| \| `mg` \| `k` \| `k` \| | Câu mẫu dự minigame |
| "ib zalo nhận máy free" | `N` \| \| `qc` \| `k` \| `k` \| | Quảng cáo, lừa đảo |
| "kkk =)))" | `X` \| \| `xg` \| `k` \| `k` \| | Chỉ cười |
| "tư vấn máy tính bảng tầm 5 triệu" | `L` \| \| `hoi` \| `k` \| `k` \| | Máy tính bảng là `L` |
| "nên mua Note 3 hay S5 giờ" | `D` \| `mc0@note3, mc0@s5` \| `hoi` \| `k` \| `t` \| `note3; s5` | Chỉ hỏi chọn, chưa nói bên hơn, nên không phải so sánh. Note 3 ngoài danh mục, ghi liền `note3` |
| "iOS mượt hơn Android nhiều" | `D` \| `pm=` \| `dg` \| `k` \| `h` \| | So sánh hệ điều hành, không gọi tên máy: `=` không có `@` |
| "iPhone SE nhỏ gọn dễ cầm" | `D` \| `tk+` \| `dg` \| `k` \| `t` \| `ipse` | Máy cụ thể dù tên không có số |
| "cmt đầu nè" | `N` \| \| `bt` \| `k` \| `k` \| | Khoe xem sớm |
| "hôm nay thu âm nhỏ khó nghe quá" | `N` \| \| `dg` \| `k` \| `k` \| | Chê tiếng của video, không phải lỗi máy |
| "pin trau that" | `D` \| `pin+` \| `dg` \| `k` \| `k` \| | Không dấu vẫn là tiếng Việt: `tieng_viet` là `co` |

## 8. Lỗi hay gặp

Những lỗi dưới đây rút từ các lần gán thử ở nhánh khám phá nhãn: lần kiểm 500 bình luận (gọi là B7), lô K (100 bình luận hai người gán độc lập) và lô D2 (50 bình luận). Kappa (κ) đo hai người gán giống nhau tới đâu: dưới 0,6 là còn lệch nhiều.

| Lỗi | Gặp ở đâu | Cách tránh |
|---|---|---|
| Reply chỉ đồng ý hay cãi mà gán `D` | B7: 21 lần, lỗi nhiều nhất | Hỏi: chính bình luận này có tự nói gì về máy không? |
| Đoán đối tượng cho câu cụt | Lô K: κ của `khong_xac_dinh` gần 0 | Dùng câu hỏi "nói về cái gì?" ở mục 3 |
| Gán `dg` thừa | B7: 12 lần | Hỏi, kể, giải thích mà không khen chê thì không phải `dg` |
| Gán `dua` vì có emoji cười | Lô K: κ 0,42 | Phải cố ý gây cười |
| Gán `tl` mà không có chữ tỏ thái độ | Lô D2: κ 0,26 | Phải có chữ đồng ý hay phản đối |
| Thiếu `mua` khi người viết định mua | Lô D2: κ 0,45 | Ý định mua là `mua` |
| Gán thừa `hang`, `mc`, `pm` ở chiều 2 | B7: 7–8 lần mỗi nhãn | Chỉ gán phần bình luận tự nói tới; lý do, ví dụ không tách |
| Lấy lời khen chê của bình luận cha gán cho con | Lô K | Bình luận cha chỉ để hiểu "nó", "cái đó" |
| Tên máy mỗi người gõ một kiểu | Lô D2: khớp 9 trên 12 | Chọn mã từ danh sách |
| Gán `tl` cho reply chỉ bổ sung thông tin, không có chữ đồng ý hay phản đối | Nhãn LLM đợt 24/11 | Không có chữ đó thì gán theo nội dung (`tt`, `dg`) |
| Gán `=` cho câu hỏi "nên mua A hay B" | Nhãn LLM đợt 24/11 | Chưa nói bên nào hơn thì là `0`, mục đích `hoi` |
| Gán `D` cho câu một hai chữ ("đẹp", "ngon", "tuyệt") | Nhãn LLM đợt 24/11 | Không rõ nói về cái gì thì là `X` |
| Ghi tên hãng (`iphone`, `xiaomi`) vào `ten_may` | Nhãn LLM đợt 24/11 | Chỉ nhắc hãng thì `may_nhac` là `h`, để trống `ten_may` |

## 9. Ghi máy, so sánh, cờ tiếng Việt (duyệt 20/11)

Luật gốc nằm ở [đặc tả bộ nhãn mục 8.1](dac-ta-bo-nhan.md#81-cách-ghi-nhãn-khi-gán-chính-thức-trưởng-nhóm-duyệt-2611). Bảng dưới để tra nhanh:

| Trường hợp | Ghi thế nào | Ví dụ |
|---|---|---|
| Gọi tên một máy | Không cần `@` | "S24U chụp đẹp" → `cam+`, `ten_may`: `s24u` |
| Gọi tên từ hai máy trở lên | Mỗi nhãn chiều 2 thêm `@mã máy` | "cam S24U đẹp, pin ip15 yếu" → `cam+@s24u, pin-@ip15prm` |
| Gọi tên từ hai máy trở lên, có phần nói chung về hãng, hệ điều hành, hay về máy không gọi tên | Phần đó ghi `@?` thay cho mã máy (thêm 23/11) | "Note 4 pin trâu hơn ip6, mà nói chung iOS vẫn mượt" → `pin=@note4>ip6, pm+@?`; "S24U với ip15 đều đẹp, nhưng fan táo thì lúc nào cũng cãi" → `tk+@s24u, tk+@ip15prm, hang0@?`; "con này pin trâu hơn ip15, còn s24u thì cam đẹp" → `pin=@?>ip15prm, cam+@s24u` |
| So sánh có bên hơn | `=@máy hơn>máy kém` | "pin S24U trâu hơn ip15" → `pin=@s24u>ip15prm` |
| So sánh ngang nhau | `=@máy~máy` | "pin hai con như nhau" → `pin=@s24u~ip15prm` |
| Không gọi tên máy nào | Không ghi máy, không đoán theo video | "con này pin trâu" → `pin+` |
| Gọi tên một máy, nói thêm về một máy không gọi tên | Coi như gọi tên một máy, không cần `@`. So sánh với máy không gọi tên thì chỉ ghi `=`, không ghi bên hơn | "con này pin trâu hơn ip15" → `pin=`, `ten_may`: `ip15prm` |
| Reply so sánh với máy chỉ có tên ở bình luận cha | `ten_may` chỉ ghi máy được gọi tên trong chính bình luận; `=` không ghi bên hơn | cha "S24U pin trâu", con "ip15 còn trâu hơn" → `pin=`, `ten_may`: `ip15prm` |
| So sánh hãng, hệ điều hành, hay hai phiên bản của cùng máy | `=`, không ghi `@` | "iOS mượt hơn Android" → `pm=`, `may_nhac`: `h`; "bản nội địa mạnh hơn bản quốc tế" → `hn=` |
| Hỏi chọn giữa hai máy | Không phải so sánh: `0`, mục đích `hoi`; mỗi phần ghi máy của nó | "nên mua Note 3 hay S5" → `mc0@note3, mc0@s5` |
| Cờ tiếng Việt | Cột `tieng_viet`: `co` hay `khong`, gán đầu tiên. Không dấu, viết tắt, teencode vẫn là `co` | "nice phone bro" → `khong`; "pin trau that" → `co` |

**Khi nào dùng `@?`.** Chỉ dùng trong bình luận gọi tên từ hai máy trở lên. Lúc đó mỗi phần ở `noi_ve_thai_do` phải có `@mã máy` hoặc `@?`; thiếu cả hai thì lệnh kiểm phiếu báo lỗi, để bắt trường hợp quên ghi máy. Đừng ép phần nói chung về hãng hay hệ điều hành vào một máy, cũng đừng tự thêm máy theo video để né lỗi. Hãng, thương hiệu, fan thì ghi nhãn `hang`; hệ điều hành (iOS, Android) thì ghi `pm`. Hai bên của một câu so sánh không được cùng là `?`.

**Một hạn chế đã biết.** Ở dòng "gọi tên một máy, nói thêm về máy không gọi tên", mọi nhận xét đều bị tính cho máy được gọi tên. Ví dụ "con này cam đẹp, còn ip15 pin trâu": lời khen camera của "con này" cũng bị tính cho `ip15prm`, và câu so sánh với "con này" không ghi được bên hơn. Ngày 22/11 trưởng nhóm quyết giữ luật này, vì nhãn Gemini đã gán theo nó và mô hình ABSA (khía cạnh, khen chê) không bị ảnh hưởng. Sẽ xem lại khi làm phần máy được nhắc ([đặc tả bộ nhãn mục 9](dac-ta-bo-nhan.md#9-hạn-chế)).

Loại lỗi kỹ thuật (cho câu Q5) chưa gán ở đợt này.

## 10. Phiếu và cách làm

**Bạn điền các cột:** `nguoi_gan` (phiếu mẫu gộp đã điền sẵn mã của bạn; phiếu hiệu chỉnh thì tự điền, xem cuối mục), `tieng_viet`, `lien_quan`, `noi_ve_thai_do`, `muc_dich`, `da_dung`, `may_nhac`, `ten_may`, và khi cần thì `chua_chac`, `ghi_chu`.

**Mở phiếu.** Nên dùng file Excel (`.xlsx`): các cột `tieng_viet`, `lien_quan`, `da_dung`, `may_nhac` có sẵn danh sách thả xuống, cột `ten_may` có gợi ý mã máy, và có hai trang tra cứu: danh sách nhãn và danh mục máy. Nếu phải dùng file CSV thì đừng bấm đúp để mở, vì Excel sẽ làm hỏng chữ. Mở qua *Data → From Text/CSV*: *File Origin* chọn `65001: Unicode (UTF-8)`, *Data Type Detection* chọn *Do not detect data types*, bấm **Transform Data**; trong Power Query bấm *Home → Use First Row as Headers*, xóa bước *Changed Type* nếu có, rồi *Close & Load*. Sau đó *Table Design → Convert to Range* và lưu thành `.xlsx` để làm tiếp. Bình luận xuống dòng làm số dòng sai thì ở bước *Source* chọn *Line breaks: Ignore quoted line breaks*.

**Tự kiểm trước khi nộp:**
- `lien_quan` là `D` thì phải có `noi_ve_thai_do`; khác `D` thì để trống cột đó.
- Phần nào ghi ở `noi_ve_thai_do` cũng phải có ký hiệu thái độ.
- `muc_dich` không được trống; nhiều mục đích thì cách nhau bằng dấu phẩy.
- `may_nhac` là `t` thì phải có `ten_may`; khác `t` thì để trống `ten_may`. Mỗi mã ở `ten_may` viết liền, không dấu cách.
- Dòng có `bl` (báo lỗi) thì xem lại `da_dung`: thường là `c`.

Lệnh kiểm phiếu của nhóm (`check_sheet.py kiem`) cũng bắt các lỗi này.

**Gán đôi.** Mỗi bình luận có hai người gán độc lập. Không bàn với nhau trước khi nộp. Chỗ nào hai người gán khác nhau thì một người thứ ba phân xử ([đặc tả gán nhãn mục 8](dac-ta.md#8-phân-xử-và-nhãn-chuẩn)).

**Phiếu hiệu chỉnh** (`hieu_chinh_50`: 50 câu cả nhóm cùng gán, trước khi gán tập test). Cả nhóm nhận cùng một file, cột `nguoi_gan` để trống. Mỗi người lưu một bản riêng tên `hieu_chinh_50_<mã của bạn>.xlsx` (vd `hieu_chinh_50_n03.xlsx`), điền mã của mình vào cột `nguoi_gan` ở cả 50 dòng, rồi gán độc lập, không bàn với nhau trước buổi họp. Để trống `nguoi_gan` thì lệnh gộp không biết dòng nào của ai; từ hai người để trống trở lên là lệnh dừng, báo "một người gán hai lần".
