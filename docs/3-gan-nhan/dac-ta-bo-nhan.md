# Đặc tả bộ nhãn

> Mục đích: Bộ nhãn 6 chiều của dự án, rút từ mã hóa mở 600 bình luận ở bước khám phá nhãn: thuật ngữ, định nghĩa từng nhãn, ví dụ thuộc và dễ nhầm, các điểm trưởng nhóm đã quyết, bộ nhãn chốt (mục 8) và cách ghi khi gán chính thức (mục 8.1); cập nhật lần cuối: 2026-12-06.

**Trạng thái: CHỐT ngày 26/11 (B8, mục 8); sửa cách ghi máy ngày 01/12 (`@?`, mục 8.1) và 02/12 (tên máy viết liền, mã máy không phân biệt hoa thường, mục 6); thêm 10 quyết định ngày 02/12 (mục 7, điểm 10–19); thêm điểm 20 ngày 06/12 (quảng cáo).** Ngày 03/12 viết lại mục 1, 2 theo bộ nhãn chốt (ba nhãn của bộ khám phá đã gộp theo bảng ở mục 8), không đổi luật nào. Bộ nhãn rút từ mã tự do mà Claude (người mã hóa A) ghi ở bước khám phá nhãn; câu chuyện của bước đó ở [báo cáo thí nghiệm mục 4](../0-chung/bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611), bản gốc của đặc tả, hướng dẫn và các báo cáo số ở commit `e6f8215` (thư mục `docs/ho-so/kham-pha-nhan/`).

- **Bộ nhãn chốt dạng code:** `src/labeling/final_labels.py`. Sửa nhãn ở file này thì sửa code, contract và test trong cùng lần sửa. Ánh xạ mã tự do → nhãn của bước khám phá (`src/labeling/label_set.py`) đã gỡ ngày 03/12, còn ở commit `e6f8215`.
- **Số đếm, lô gặp lần đầu, bão hòa:** báo cáo bộ nhãn do code sinh (commit `e6f8215`, `docs/ho-so/kham-pha-nhan/bao-cao-bo-nhan.md`); tóm tắt ở [báo cáo thí nghiệm mục 4](../0-chung/bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611). File này không chép số, để hai nơi không lệch nhau.
- **Bão hòa đạt:** lô 2, 4, 5 không có nhãn mới; lô 3 có 2 (`khong_noi_dung`, `minigame`). Theo luật bão hòa của đặc tả khám phá nhãn (mục 6 của file đó, commit `e6f8215`), không cần mã thêm lô dự trữ.
- Ví dụ trong file này đã sửa chữ, không chép nguyên bình luận thật.

## Thuật ngữ

Cả dự án dùng bốn từ dưới đây theo một nghĩa duy nhất (trưởng nhóm thống nhất ngày 24/11). Các từ chỉ dùng lúc khám phá nhãn (*mã*: ghi chú tự do khi đọc, dạng `đối tượng: hành vi`; *đối tượng*: bình luận nói về cái gì, bằng chữ của bình luận; *hành vi*: người viết làm gì, như khen, chê, hỏi) nằm ở đặc tả khám phá nhãn (commit `e6f8215`).

| Từ | Nghĩa | Ví dụ |
|---|---|---|
| **Chiều** | Một câu hỏi về bình luận. Bộ nhãn có 6 chiều, mỗi chiều có danh sách nhãn riêng | chiều 3: "viết để làm gì?" |
| **Nhãn** | Một câu trả lời trong danh sách của một chiều. Mỗi nhãn thuộc đúng một chiều | `pin_sac` (chiều 2), `hoi` (chiều 3), `co` (chiều 5) |
| **Khía cạnh** | Một bộ phận hay tính chất của điện thoại, hay một việc khi mua và dùng máy (giá, mua bán, bảo hành). Mỗi khía cạnh là một nhãn của chiều 2 (mục 2.1) | `pin_sac`, `camera`, `gia` |
| **Nhãn ngoài khía cạnh** | Nhãn của chiều 2 nói về điện thoại mà không nêu phần nào (mục 2.2) | `may_chung`, `hang_nguoi_dung` |

Vậy mọi khía cạnh đều là nhãn, nhưng không phải nhãn nào cũng là khía cạnh: `hoi`, `tich_cuc`, `may_chung` là nhãn, không phải khía cạnh. Khi đếm thì nói rõ, ví dụ "14 nhãn của chiều 2, trong đó 11 khía cạnh".

## 0. Cách dùng

- *Nhãn*, *khía cạnh* dùng theo [thuật ngữ](#thuật-ngữ) ở trên.
- Mỗi **chiều** là một câu hỏi về bình luận. Chiều ghi rõ **một nhãn** hay **nhiều nhãn** mỗi bình luận.
- Gán theo **những gì được viết**: không suy từ tên video, không đoán ý người viết ([hướng dẫn gán chính thức mục 1](huong-dan-gan-nhan-chinh-thuc.md#1-gán-một-bình-luận-thứ-tự-quyết)).
- Reply thì đọc kèm bình luận cha để hiểu "nó", "cái đó", nhưng nhãn là của chính bình luận.
- Mỉa mai rõ thì gán theo nghĩa thật ("tuyệt vời, 3 tiếng hết pin" là chê pin).
- Chưa chắc chiều nào thì ghi số của chiều đó vào cột `chua_chac` của phiếu, lý do vào `ghi_chu`. Dấu `?` chỉ dùng trong cách ghi máy `@?` (mục 8.1).

## 1. Liên quan tới gì (một nhãn)

Câu hỏi: bình luận nói về điện thoại, hay về thứ khác? Xét theo thứ tự trong bảng, gặp dòng đầu tiên đúng thì dừng.

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc | Mã đã gom |
|---|---|---|---|---|
| `dien_thoai` | Có ít nhất một ý về điện thoại, tức là có ít nhất một nhãn của chiều 2 | "pin máy này trâu ghê"; "về VN giá bao nhiêu anh" | "anh review nói dễ hiểu ghê" → `ngu_canh` | Mọi mã có đối tượng thuộc chiều 2 |
| `ngu_canh` | Không có ý về điện thoại; nói về video, người làm video, người trong video, bài test trong video, minigame, quà | "cảm ơn anh, video hay"; "đáp án C, số may mắn 123" | "quay video máy này rung quá" → `dien_thoai` (camera) | `người review`, `video`, `kênh`, `bài test…`, `speedtest`, `xem sớm`, `nhạc nền`, `minigame` |
| `nguoi_binh_luan` | Chỉ nói với hay về một người bình luận khác (đồng ý, cãi, chửi), không có ý về máy | "đúng rồi bạn"; "suy nghĩ kiểu gì vậy" | "đúng rồi, pin nó yếu thật" → `dien_thoai` | `bình luận cha`, `người khác` |
| `khong_lien_quan` | Không về điện thoại, video hay người bình luận: chính trị, lịch sử, chuyện đời; **máy tính bảng** | "tủ lạnh nhà mình cũng chỉnh kiểu đó"; "10k mua được 2 ổ bánh mì"; "tư vấn máy tính bảng 4 triệu" | "áo anh mặc trong video đẹp" → `ngu_canh`; phụ kiện của điện thoại (ốp, tai nghe) → `dien_thoai` | `lịch sử`, `tủ đá`, `giá bánh mì`, ghi chú "Không liên quan điện thoại" |
| `khong_xac_dinh` | Có chữ nhưng không biết nói về cái gì, **hay chỉ có dấu câu, emoji, tiếng cười** (gộp nhãn `khong_noi_dung` của bộ khám phá, mục 8). **Phép thử (sửa 26/11):** hỏi "nói về cái gì?"; nếu câu trả lời không nằm trong chữ của bình luận (hay của bình luận cha, khi bình luận này nói tiếp đúng chuyện đó) thì là `khong_xac_dinh`. **Không đoán** từ tên video hay từ chuyện hay gặp. Câu cụt một tính từ ("xấu", "nhìn tù vãi"), một danh từ ("Sliver rồi"), một cảm thán ("ngồi nhìn load từng giây") mà không chỉ ra máy, video hay người thì thuộc nhãn này | "@[người dùng] chưa"; "đỉnh thật"; "nhìn tù vãi"; "chỉ một từ: xấu"; "."; "=)))" | "máy này đỉnh thật" → `dien_thoai`; reply "đúng rồi bạn" → `nguoi_binh_luan`; "kkk pin trâu thật" → `dien_thoai` | `không hiểu`, `không rõ`, `không nội dung` |

## 2. Nói về phần nào của điện thoại (nhiều nhãn)

Câu hỏi: bình luận nói về phần nào của điện thoại? Chỉ gán khi chiều 1 là `dien_thoai`. Một bình luận nói nhiều phần thì gán đủ.

Nhãn của chiều này có hai loại ([thuật ngữ](#thuật-ngữ)): **khía cạnh** (mục 2.1) và **nhãn ngoài khía cạnh** (mục 2.2).

### 2.1 Khía cạnh

11 khía cạnh, và nhãn dự phòng `khac` (chưa gặp ở bước khám phá). Nóng máy nằm trong `hieu_nang`; loa, mic nằm trong `phan_cung_khac` (gộp ở B8, mục 8).

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc | Mã đã gom (ví dụ) |
|---|---|---|---|---|
| `pin_sac` | Pin, thời lượng dùng, tụt pin, sạc, củ sạc, công suất sạc | "pin trâu, dùng 2 ngày mới sạc"; "củ 67w mà sạc chậm" | "sạc một lúc là máy nóng ran" → `hieu_nang` (nóng máy) | `pin`, `tụt pin`, `sạc nhanh`, `cục sạc 67w` |
| `man_hinh` | Màn hình: độ sáng, tần số quét, màu màn, độ phân giải, tai thỏ, lỗ khoét, lỗi màn (sọc, xanh, kẻ) | "màn 120hz lướt mượt"; "tai thỏ to quá" | "miếng dán màn bị rộp" → `phan_cung_khac` | `màn hình`, `kẻ màn`, `tai thỏ`, `viên thuốc`, `màn oled` |
| `hieu_nang` | Chip, RAM, điểm số, chơi game, độ mượt, đa nhiệm, độ ổn định; **máy nóng, quá nhiệt, tản nhiệt** | "chip này chơi game ổn"; "antutu cao mà vẫn giật"; "chơi game 30 phút nóng lắm" | "pin tụt nhanh" → `pin_sac` | `chip`, `exynos`, `ram`, `điểm antutu`, `chơi game`, `đa nhiệm`, `nóng máy`, `quá nhiệt` |
| `camera` | Chụp, quay, zoom, chống rung, cảm biến, màu ảnh, app camera | "chụp đêm đẹp"; "quay video rung" | "cụm camera lồi xấu" → `thiet_ke` | `camera`, `chụp đêm`, `quay phim`, `zoom`, `cảm biến` |
| `thiet_ke` | Ngoại hình, màu máy, chất liệu, trọng lượng, kích thước, viền, mặt lưng, hình dáng cụm camera. Nói một máy **đẹp, xấu** mà không chỉ phần nào cũng là ngoại hình | "màu tím đẹp"; "S24 Ultra đẹp vãi"; "nhìn xấu hơn ip11" | "rơi một lần là bung lưng" → `do_ben`; "S24 Ultra chụp đẹp" → `camera`; "27 triệu là đẹp" → `gia` | `màu máy`, `trọng lượng`, `ngoại hình`, `cụm cam to`, `khung viền titan` |
| `do_ben` | Độ bền, chống nước, rơi vỡ, bung, nứt | "rơi mấy lần vẫn không sao"; "IP68 mà vẫn vào nước" | "khung titan nhìn sang" → `thiet_ke` | `độ bền`, `kháng nước ip68`, `chống nước` |
| `phan_mem` | Hệ điều hành, giao diện, cập nhật, ứng dụng, AI, thông báo, ngôn ngữ, quảng cáo hiện trong máy | "lên bản mới bị giật"; "không có tiếng Việt" | "quảng cáo chèn trong video dài" → không gán nhãn chiều 2 (`ngu_canh`) | `hệ điều hành`, `ios`, `hyper 2`, `cập nhật`, `thông báo`, `ai trên iphone` |
| `phan_cung_khac` | Bộ nhớ, SIM, 5G, wifi, rung, vân tay, Face ID, bút, cổng; **loa, mic, thu âm, khử ồn**; phụ kiện (ốp, miếng dán, cường lực, tai nghe, đồng hồ) | "bản 128g là đủ"; "có 5G chưa anh"; "loa to, rõ" | "RAM 12GB chạy mượt" → `hieu_nang` | `bộ nhớ`, `5g`, `face id`, `bút s pen`, `loa`, `mic`, `ốp`, `dán màn hình` |
| `gia` | Giá bán, giá về Việt Nam, tiền mua máy, rớt giá, giữ giá, khuyến mãi | "về VN giá bao nhiêu"; "đắt quá, chưa có tiền" | "mua trả góp ở đâu" → `mua_ban` | `giá`, `tiền mua máy`, `giá xách tay`, `giá máy cũ` |
| `mua_ban` | Việc mua, đổi máy của người dùng: mua ở đâu, khi nào, trả góp, xách tay hay chính hãng, bán máy cũ, lên đời sang máy khác, bản theo thị trường. Nói đời máy mới **nâng cấp gì** so với đời trước thì là `may_chung` (sửa 26/11, vì κ lô K 0,57). **Ý định mua, chọn mua** ("chắc chắn lấy Oppo", "chắc mua lấy le", "đợi giảm giá rồi mua") cũng là `mua_ban` (thêm 26/11, sau lô D2) | "mua chỗ nào uy tín"; "xách tay hay chính hãng thì hơn" | "nên mua con nào" → `may_chung` | `chỗ mua`, `trả góp`, `xách tay`, `thời điểm mua`, `bản mỹ` |
| `bao_hanh_sua_chua` | Bảo hành, sửa chữa, thay linh kiện, đổi trả, hoàn tiền | "thay màn hết mấy triệu"; "có được đổi trả không" | "giá máy chính hãng" → `gia` | `bảo hành`, `thay màn`, `đổi trả`, `cách sửa` |
| `khac` | Phần của điện thoại chưa có ở trên | Chưa gặp trong lô 1–5 | | |

### 2.2 Ngoài khía cạnh

2 nhãn. Bình luận nói về điện thoại mà **không nêu phần nào** của nó: nói cả máy, hay nói về hãng và người dùng. Hai nhãn này vẫn có thái độ ở chiều 4, nhưng **không gọi là khía cạnh**.

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc | Mã đã gom (ví dụ) |
|---|---|---|---|---|
| `may_chung` | Nói về cả máy mà không nêu phần nào: máy nên mua, đời máy, nâng cấp, trải nghiệm chung, gọi tên máy | "S24 Ultra ngon, đỉnh"; "nên mua con nào giờ" | "S24 Ultra đẹp vãi" → `thiet_ke`; "đẹp quá" (không rõ cái gì) → chiều 1 `khong_xac_dinh` | `máy (chung)`, `máy nên mua`, `nâng cấp`, tên máy (`s23u`, `14prm`) |
| `hang_nguoi_dung` | Hãng nói chung, thương hiệu, fan, nhóm người mua, chuyện công ty. Không tách hãng và fan | "Xiaomi đỉnh thật"; "fan táo lại cay rồi" | "Xiaomi 14 ngon" (gọi tên một máy) → `may_chung` | `samsung (chung)`, `fan iphone`, `thương hiệu`, `người mua`, `máy trung quốc` |

## 3. Mục đích (nhiều nhãn)

Câu hỏi: người viết bình luận để làm gì? Suy từ **hành vi** của mã (bảng hành vi của hướng dẫn khám phá nhãn, commit `e6f8215`). Ánh xạ đóng: mỗi hành vi thuộc đúng một mục đích.

| Nhãn | Hành vi gom vào | Ví dụ thuộc | Dễ nhầm, không thuộc |
|---|---|---|---|
| `danh_gia` | `khen`, `chê`, `nhận xét`, `so sánh`, `dự đoán` | "pin trâu, cam đêm hơi nhòe"; "chắc về VN giá gấp đôi" | "giá về VN bao nhiêu" → `hoi` |
| `hoi` | `hỏi` (kể cả xin link) | "có bản 5G chưa"; "ai cho xin link mua" | "chỗ mua uy tín là X nhé" (trả lời) → `thong_tin` |
| `thong_tin` | `giải thích`, `trả lời`, `nhắc` | "xách tay nên không có bảo hành hãng"; "ngày 23 ra mắt bạn ạ" | "đúng rồi bạn" (chỉ đồng ý) → `tranh_luan` |
| `de_nghi` | `khuyên`, `góp ý`, `yêu cầu` | "đi đường dài thì chọn iPhone"; "anh test thử dưới nước đi" | "mình đang định mua" → `ban_than` |
| `ban_than` | `kể`, `khoe`, `than`, `mong muốn` (cả định mua), `lo ngại` | "cuối năm lên 16 pro max"; "chưa có lúa để mua" | "máy mình bị sọc màn" → `bao_loi` |
| `bao_loi` | `báo lỗi`: lỗi, hỏng hóc của máy mình hay người nhà đang dùng | "máy tao xanh màn, đang chờ bảo hành"; "lên bản mới tụt pin nhanh" | "nghe nói máy này hay lỗi" (không phải máy mình) → `danh_gia` |
| `tranh_luan` | `đồng tình`, `phản bác`, `bênh`, `cãi nhau`. **Giữ luật (26/11, sau lô D2):** chỉ gán khi có chữ tỏ đồng ý hay phản đối ("đúng", "chuẩn", "công nhận", "sai", "không phải", "chưa chắc", "làm gì có", "thì sao"). Reply nói khác ý cha mà không có chữ đó thì gán theo nội dung (`thong_tin`, `danh_gia`…) | "chuẩn, mình cũng thấy vậy"; "chưa chắc đâu, bản nội địa còn mạnh hơn" | "fan táo cay rồi" (khích) → `cong_kich` |
| `dua` | `đùa`, `trêu`. **Sửa 26/11:** chỉ gán khi câu **cố ý gây cười**: chơi chữ ("Ốc pồ"), nói quá, ví von để cười, đặt biệt danh, kể chuyện để cười. Emoji cười, ":))" một mình **không đủ**. Câu có ý chính khác (đánh giá, kể, đề nghị) mà có thêm ý đùa rõ thì gán cả hai | "màu này hợp rơi tự do"; "ông hoàng phá máy"; "sang năm bảo đảm dời nút xuống 1cm, hốt tiền nâng cấp" (cùng `danh_gia`) | "nhận tiền nên khen" (mỉa người review) → `cong_kich`; "đố anh trên tay được máy Việt nào" (thách người review làm gì) → `de_nghi`; "pin trâu :))" → chỉ `danh_gia` |
| `cong_kich` | `cà khịa`, `chửi` | "fan táo lúc nào cũng vậy"; "suy nghĩ chẳng ra gì" | "trêu anh review tí thôi" → `dua` |
| `minigame` | `dự thi`, `xin` (quà, máy) | "đáp án C, số may mắn 123"; "cho em xin một suất" | "cảm ơn anh vì minigame" → `xa_giao` |
| `quang_cao` | `quảng cáo`, `mời` (liên hệ ngoài) | "lên đời trợ giá 5 triệu, link…"; "ib zalo nhận máy free" | "mua ở cửa hàng X rẻ hơn" (người dùng chỉ chỗ) → `thong_tin` |
| `xa_giao` | `chào`, `cảm ơn`, `cười` | "cảm ơn anh"; "=)))" | "cảm ơn, nhưng pin yếu quá" → thêm cả `danh_gia` |
| `khong_xac_dinh` | `không hiểu: ?` | "ao"; "@[người dùng] bup" | |

## 4. Thái độ (nhiều nhãn, theo từng nhãn chiều 2)

Câu hỏi: với mỗi nhãn chiều 2 của bình luận (khía cạnh, và cả `may_chung`, `hang_nguoi_dung`), người viết nghĩ tốt hay xấu? Gán cho từng cặp (bình luận, nhãn chiều 2). Một bình luận có thể khen camera chụp ngày, chê camera chụp đêm: cặp `camera` có cả hai.

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc |
|---|---|---|---|
| `tich_cuc` | Khen (`khen`) | "pin trâu" | "pin trâu hơn iPhone" → `so_sanh` |
| `tieu_cuc` | Chê (`chê`), hay báo lỗi (`báo lỗi`) | "máy nặng quá"; "máy mình sọc màn" | "pin hơi yếu nhưng chấp nhận được" → vẫn `tieu_cuc` |
| `so_sanh` | So với máy khác, hãng khác hay phiên bản khác của cùng máy (`so sánh`), **nói rõ bên nào hơn** hay ngang nhau; cách ghi bên hơn ở mục 8.1 (sửa 02/12, điểm 11, 15 mục 7) | "pin S26U trâu hơn iPhone 17"; "iOS mượt hơn Android" | "pin trâu, iPhone cũng vậy" (không nói bên nào hơn) → `tich_cuc`; "nên mua Note 3 hay S5" (chỉ hỏi) → `khong_danh_gia` (điểm 10 mục 7) |
| `khong_danh_gia` | Hỏi, nhắc, giải thích… về phần đó mà không nói tốt hay xấu. Cà khịa, bênh một hãng hay nhóm người mà không kèm lời khen, chê thì cũng ở đây | "pin bao nhiêu mAh vậy" | "pin được bao lâu, chắc yếu" → `tieu_cuc` |

## 5. Đã dùng máy (một nhãn)

Câu hỏi: người viết (hay người nhà) có đang dùng, đã dùng máy mình nói tới không? Phục vụ Q5 ("người đã dùng X báo lỗi gì"). Trưởng nhóm quyết giữ chiều này ngày 23/11.

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc |
|---|---|---|---|
| `co` | Bình luận nói rõ là máy của mình hay người nhà: "máy mình", "đang xài", "mua về", "dùng 2 năm" | "đang xài S23U, pin ổn"; "con em mua chưa được tháng đã chết màn" | "nghe bạn bảo máy này nóng" → `khong_ro` |
| `khong_ro` | Không nói rõ | "pin máy này yếu" | |

## 6. Máy được nhắc (một nhãn)

Câu hỏi: bình luận có gọi tên máy cụ thể không? Để biết nhãn ở chiều 2–5 thuộc về máy nào. Không suy tên máy từ video.

**Trường `ten_may` (thêm 26/11, cho Q3, Q4):** khi chiều 6 là `goi_ten_may`, ghi **mọi máy được gọi tên**, cách nhau bằng `;`, theo mã máy trong danh mục (trường `name` của `config/pipeline.yaml`, vd `s24u`, `ip15prm`, `xiaomi14`). Máy không có trong danh mục thì ghi hãng hay dòng kèm số đời như bình luận viết, **viết liền, chữ thường, không dấu cách**: "HTC M8" ghi `htcm8`, "Zenfone 5" ghi `zenfone5` (sửa 02/12: tên có dấu cách không ghi được sau `@` ở mục 8.1). Nhãn khác `goi_ten_may` thì để trống.

**Mã máy không phân biệt hoa thường** (thêm 02/12). Danh mục có vài mã chữ hoa (`vivoX100p`, `oppofindX8p`); ghi `vivox100p` vẫn là máy đó. Code nào so mã máy (kiểm phiếu, gộp nhãn, phân tích) thì đưa cả hai bên về chữ thường trước khi so. Trường này chỉ liệt kê máy; nhận xét nào thuộc máy nào thì ghi theo mục 8.1.

| Nhãn | Định nghĩa | Ví dụ thuộc | Dễ nhầm, không thuộc |
|---|---|---|---|
| `goi_ten_may` | Có tên một máy cụ thể: hãng hay dòng kèm số đời ("S23U", "14 pro max", "Note 10", "Redmi Note 13 Pro"), hay tên riêng của một máy không có số ("iPhone SE", "iPhone Air"; điểm 13 mục 7) | "S24 Ultra đẹp"; "iPhone SE nhỏ gọn" | "Samsung đẹp" → `chi_hang` |
| `chi_hang` | Chỉ nhắc hãng hay dòng chung, không có đời máy ("Samsung", "iPhone", "Xiaomi") | "iPhone giữ giá hơn" | "iPhone 15 giữ giá" → `goi_ten_may` |
| `khong_nhac` | Không nhắc máy hay hãng nào ("con này", "máy này") | "con này pin trâu" | |

## 7. Trưởng nhóm đã quyết khi duyệt (25/11)

1. **Nhãn hiếm:** để riêng tới B8 (`nhiet_do`, `bao_hanh_sua_chua`, `bao_loi`, `quang_cao`, `khong_lien_quan`, `khong_noi_dung`). Gộp về sau thì chỉ cần đổi tên nhãn; gộp bây giờ mà sau mới muốn tách thì phải gán lại cả mẫu.
2. **`hang_nguoi_dung`:** không tách hãng và fan. Đề tài nói về máy, không nói về hãng.
3. **Bài test trong video:** giữ `ngu_canh`, không gán thêm khía cạnh.
4. **`dua` và `cong_kich`:** tách, để sau lọc bình luận độc hại.
5. **Cà khịa hãng, fan** ("fan iPhone lỏ"): không tính là chê, giữ `khong_danh_gia`, vì nhắm vào người, không vào máy.
6. **Máy tính bảng:** không tính là `dien_thoai`, xếp `khong_lien_quan`.
7. **"Đẹp", "xấu":** xem chữ đó tả cái gì (máy, ảnh chụp, màn, giá). Nói một máy đẹp hay xấu mà không chỉ phần nào thì là `thiet_ke`; nói "ngon", "đỉnh", "tốt" thì là `may_chung`.


**Sau khi so lô K (26/11):**

8. **Câu mẫu dự minigame** (câu viết theo mẫu kèm số may mắn, đáp án, hashtag) là `ngu_canh` với mục đích `minigame`, **kể cả khi câu mẫu khen một tính năng máy** ("Mình thích màn hình 120Hz, SMM 572"). Không gán chiều 2, 4: câu mẫu không phải ý kiến thật.
9. **Yêu cầu làm bài test kèm một thông tin hay nhận xét riêng về máy** ("test xuất màn hình đi, con này USB 3.0 xuất được HDMI") là `dien_thoai`, gán nhãn chiều 2 của phần đó, mục đích có `de_nghi`. Chỉ yêu cầu test, không nói gì về máy, thì vẫn `ngu_canh` (điều 3). **Làm rõ 26/11 (sau lô D2):** chỉ **nêu tên** máy, chip hay phần cần test ("thử với snap650 đi", "thách drop test doogee s98") chưa phải thông tin về máy, vẫn là `ngu_canh`; phải có một nhận xét hay một thông tin về máy đó ("con này USB 3.0 xuất được HDMI") mới là `dien_thoai`.

**Quyết thêm ngày 02/12** (các ca gặp trong nhãn LLM đợt 02/12; bảng tra nhanh ở [bảng tình huống mục 8](huong-dan-tinh-huong.md#8-quyết-thêm-ngày-0212)):

10. **Hỏi chọn giữa hai máy không phải so sánh.** "Nên mua Note 3 hay S5" chưa nói bên nào hơn, nên thái độ là `khong_danh_gia`, mục đích `hoi`. Gọi tên hai máy thì mỗi phần ghi máy của nó: `mc0@note3, mc0@s5`. Nói rõ bên hơn ("Note 3 hơn S5 nhiều") mới là `so_sanh`.
11. **So sánh hãng hay hệ điều hành mà không gọi tên máy** ("iOS mượt hơn Android", "Samsung bền hơn Xiaomi") vẫn là `so_sanh`, ở phần được so (`phan_mem`, `do_ben`…). Không ghi `@`; chiều 6 là `chi_hang`. Ví dụ: "iOS mượt hơn Android" → `pm=`, `h`.
12. **Reply so sánh với máy chỉ có tên ở bình luận cha.** Cha: "S24U pin trâu"; con: "ip15 còn trâu hơn". `ten_may` chỉ ghi máy được gọi tên trong chính bình luận con (`ip15prm`). Thái độ `so_sanh`, không ghi bên hơn, như trường hợp gọi tên một máy và so với máy không gọi tên (mục 8.1): `pin=`.
13. **Máy cụ thể mà tên không có số đời** (iPhone SE, iPhone Air, Pixel Fold) là `goi_ten_may`; `ten_may` viết liền: `ipse`, `iphoneair`, `pixelfold`. "iPhone", "Pixel", "dòng Pro Max" một mình vẫn là `chi_hang`.
14. **Ngầm cho biết là máy của mình mà không nói rõ** ("có nên bán ip7+ để lên đời", "lên bản mới tụt pin nhanh quá") thì chiều 5 là `khong_ro`. Chỉ gán `co` khi có chữ nói rõ máy của mình hay người nhà ("máy mình", "của mình", "đang xài", "dùng 2 năm"). Chiều 3 vẫn gán theo mục 3: kể lỗi đang gặp thì vẫn là `bao_loi`.
15. **So sánh hai phiên bản của cùng một máy** ("bản nội địa mạnh hơn bản quốc tế", "bản Snapdragon mát hơn bản Exynos") là `so_sanh` ở phần được so, không ghi bên hơn, vì hai bên không phải hai máy trong `ten_may`. Ví dụ: `hn=`.
16. **"Cmt đầu", "xem đầu", "cmt 1"** là `ngu_canh` (xem sớm), mục đích `ban_than` (khoe).
17. **Tiếng Việt không dấu, viết tắt, teencode** ("pin trau that", "ko bít mua con nào") vẫn là tiếng Việt: cột `tieng_viet` là `co`.
18. **Chê hay khen tiếng, hình, cách làm của video** ("hôm nay thu âm nhỏ khó nghe quá", "video mờ quá") là `ngu_canh`, mục đích `danh_gia`. Không phải `bao_loi`, vì không phải lỗi của máy.
19. **Tên hãng, tên dòng không ghi vào `ten_may`.** "iPhone", "Xiaomi", "Samsung" một mình là `chi_hang`, để trống `ten_may`. Lệnh kiểm phiếu báo lỗi khi một mã trong `ten_may` chỉ là tên hãng hay dòng (danh sách `TEN_HANG` trong `src/labeling/check_sheet.py`) mà không có trong danh mục máy.
20. **Quảng cáo, lừa đảo** ("lên đời trợ giá 5 triệu, link ở đây", "thu cũ đổi mới giá cao, ib") là `ngu_canh` với mục đích `quang_cao`, không gán phần nào ở chiều 2, **kể cả khi câu có nhắc mua bán hay giá máy**. Đây là ngoại lệ của thứ tự ở chiều 1, cùng lý do với điểm 8 (câu mẫu dự minigame): quảng cáo không phải ý kiến của người dùng. Gán `dien_thoai` thì quảng cáo bị đếm vào khía cạnh giá, mua bán của Q2–Q4. Trưởng nhóm chốt ngày 06/12 ([kế hoạch, quyết định 12](../0-chung/ke-hoach.md#3-quyết-định)).
    - Nhãn LLM gán trước ngày này **không gán lại**. Trong 824 câu nhãn LLM có mục đích quảng cáo, 31% ghi `dien_thoai`, tức khoảng 255 câu, dưới 0,2% của 154.690 câu huấn luyện (số liệu minh họa, `nhan_sach.jsonl` ngày 03/12).
    - Lệnh kiểm phiếu (`check_sheet.py`) và bước làm sạch nhãn LLM (`clean_llm.py`) chưa kiểm luật này. Thêm cờ vào bước làm sạch là đổi đầu ra `nhan_sach.jsonl`, nên để sau hạn nộp.

**Ánh xạ mã cũ không theo hết được điều 7:** mã `s24 ultra: khen` không ghi là khen đẹp hay khen ngon, nên ánh xạ tự động của bước khám phá (`label_set.py`, đã gỡ) vẫn xếp `may_chung`. Nhãn B7 gán từ chữ bình luận nên theo đúng điều 7.

## 8. Bộ nhãn chốt (B8, 26/11)

Trưởng nhóm duyệt đề xuất ở báo cáo khám phá nhãn ngày 26/11; luật quyết ở đặc tả khám phá nhãn mục 9. Tỷ lệ, kappa và lý do từng nhãn nằm trong báo cáo đó (commit `e6f8215`, `docs/ho-so/kham-pha-nhan/bao-cao-kham-pha-nhan.md`), file này không chép số; tóm tắt ở [báo cáo thí nghiệm mục 4](../0-chung/bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611).

**Gộp** (nhãn khám phá → nhãn chốt; ghi lại để tra ở `MERGED_FROM_EXPLORATION` trong `src/labeling/final_labels.py`; mục 1, 2 ở trên đã viết theo bộ chốt):

| Nhãn khám phá | Gộp vào | Định nghĩa nhãn chốt thêm |
|---|---|---|
| `nhiet_do` | `hieu_nang` | máy nóng, quá nhiệt, tản nhiệt (như bộ đặt sẵn "Hiệu năng, gồm nóng máy") |
| `am_thanh` | `phan_cung_khac` | loa, mic, thu âm, khử ồn |
| `khong_noi_dung` | `khong_xac_dinh` (chiều 1) | bình luận chỉ có emoji, dấu câu, tiếng cười; code nhận ra được |
| Spam đặt sẵn "lừa đảo, cờ bạc" | `quang_cao` | lừa đảo, cờ bạc, kiếm tiền online |

**Các nhãn còn lại giữ hay thêm, không đổi tên.** `mua_ban` được thêm, định nghĩa sửa ở mục 2.1.

**Bộ nhãn chốt:**

| Chiều | Nhãn |
|---|---|
| 1. Liên quan tới gì (một) | `dien_thoai` · `ngu_canh` · `nguoi_binh_luan` · `khong_lien_quan` · `khong_xac_dinh` |
| 2. Nói về phần nào (nhiều): 11 khía cạnh | `pin_sac` · `man_hinh` · `hieu_nang` · `camera` · `thiet_ke` · `do_ben` · `phan_mem` · `phan_cung_khac` · `gia` · `mua_ban` · `bao_hanh_sua_chua` |
| 2. Nói về phần nào: ngoài khía cạnh, dự phòng | `may_chung` · `hang_nguoi_dung` · `khac` |
| 3. Mục đích (nhiều) | `danh_gia` · `hoi` · `thong_tin` · `de_nghi` · `ban_than` · `bao_loi` · `tranh_luan` · `dua` · `cong_kich` · `minigame` · `quang_cao` · `xa_giao` · `khong_xac_dinh` |
| 4. Thái độ (theo cặp) | `tich_cuc` · `tieu_cuc` · `so_sanh` · `khong_danh_gia` |
| 5. Đã dùng máy (một) | `co` · `khong_ro` |
| 6. Máy được nhắc (một) | `goi_ten_may` · `chi_hang` · `khong_nhac` |

**Nhãn đặt sẵn không đưa vào:** "spam khác", "chưa dùng" (gộp vào `khong_ro`), "chỉ suy được máy từ video" (trái quy tắc gán theo chữ viết). **9 loại lỗi** để tầng sau: mẫu 600 chỉ có 8 bình luận `bao_loi`, nên gán loại lỗi trên một mẫu riêng các bình luận báo lỗi.

**Phải làm trước khi gán chính thức:**
- Sửa định nghĩa `dua` và `khong_xac_dinh` (chiều 1): κ lô K 0,42 và gần 0. **Đã sửa 26/11** (mục 1, 3), theo các ca lệch ở lô K. `mua_ban` đã sửa ở mục 2.1. **Đã kiểm lại trên 50 bình luận lô D2 (26/11, [báo cáo thí nghiệm](../0-chung/bao-cao-thi-nghiem.md#2611-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)):** mọi chiều đạt κ ≥ 0,6 (chiều 1: 0,66). `khong_xac_dinh` chiều 1 lên 0,78 (lô K gần 0); `dua` 0,66 nhưng chỉ 1–2 ca. Lô D2 lộ ba chỗ còn lệch; trưởng nhóm quyết 26/11 theo đề xuất: luật 9 làm rõ (chỉ nêu tên máy, chip khi yêu cầu test vẫn là `ngu_canh`); `tranh_luan` giữ luật phải có chữ tỏ thái độ; ý định mua là `mua_ban`.
- Thêm trường **tên máy** cho chiều 6. **Đã thêm 26/11** (`ten_may`, mục 6); thử lần đầu ở lô D2. Nối từng khía cạnh với máy (Q3) còn chờ guideline gán chính thức.

### 8.1 Cách ghi nhãn khi gán chính thức (trưởng nhóm duyệt 26/11)

Ba điểm bộ nhãn khám phá không cần nhưng gán chính thức cần, để tổng hợp theo máy và lọc dữ liệu. Bộ kiểm phiếu `src/labeling/check_sheet.py` đọc và kiểm đúng các điểm này.

1. **Nối nhận xét với máy.** Bình luận gọi tên **từ hai máy trở lên** thì mỗi nhãn chiều 2 ghi thêm `@` và mã máy: `camera:tich_cuc@s24u; pin_sac:tieu_cuc@ip15prm` (viết tắt `cam+@s24u, pin-@ip15prm`). Mã sau `@` phải có trong `ten_may`. Gọi tên **một máy** thì không cần `@`: mọi nhãn chiều 2 thuộc máy đó. **Không gọi tên máy nào** (`may_nhac` là `khong_nhac` hay `chi_hang`) thì không ghi máy và không đoán theo video; lúc phân tích, nhóm quyết có coi là máy của video hay không.

   **Phần không thuộc máy nào được gọi tên** (thêm 01/12, trưởng nhóm duyệt). Trong bình luận gọi tên từ hai máy trở lên, có khi xen một phần nói chung về hãng, về hệ điều hành, hay về một máy không gọi tên ("con này"). Phần đó không thuộc máy nào trong `ten_may`, nên ghi `@?` thay cho mã máy:
   - "Note 4 pin trâu hơn ip6, mà nói chung iOS vẫn mượt" → `pin=@note4>ip6, pm+@?`;
   - "S24U với ip15 đều đẹp, nhưng fan táo thì lúc nào cũng cãi" → `tk+@s24u, tk+@ip15prm, hang0@?`;
   - so sánh với máy không gọi tên: "con này pin trâu hơn ip15, còn s24u thì cam đẹp" → `pin=@?>ip15prm, cam+@s24u`.

   `@?` nghĩa là không xác định máy: lúc dựng dữ liệu, `target_model` của phần đó để trống, như bình luận không gọi tên máy nào. Chỉ dùng `@?` khi gọi tên từ hai máy trở lên. Gọi tên một máy thì vẫn theo luật cũ, không cần `@` (hạn chế ở mục 9). Hai bên của một câu so sánh không được cùng là `?`.
2. **So sánh ghi bên hơn.** Thái độ `so_sanh` có hai máy thì ghi máy hơn đứng trước: `pin_sac:so_sanh@s24u>ip15prm`; ngang nhau thì dùng `~`: `@s24u~ip15prm`. Không ghi bên hơn ở `ghi_chu` nữa.
3. **Cờ tiếng Việt.** Thêm cột `tieng_viet`: `co` hay `khong`, gán trước chiều 1. Bình luận không phải tiếng Việt vẫn gán đủ các chiều nếu hiểu được.

**Để sau:** loại lỗi (cho Q5). Mẫu 600 chỉ có 8 bình luận `bao_loi`, chưa chia loại được; làm trên một mẫu riêng các bình luận báo lỗi, bằng mã hóa mở như B4–B5.

**Bỏ so với guideline v1 trên `main`:** số mệnh đề bằng chứng, và mã `video` ở cột máy (thay bằng điểm 1).

## 9. Hạn chế

- **Mỏ neo:** người gom (Claude) đã soạn bộ nhãn đặt sẵn trên `main`, nên chiều 2 có thể bị nó dẫn dắt. Ba nhãn không có trong bộ đặt sẵn (`mua_ban`, `hang_nguoi_dung`, `may_chung`), và `do_ben` được tách khỏi "thiết kế & độ bền" của bộ đặt sẵn (`nhiet_do`, `am_thanh` cũng tách ở bước khám phá rồi gộp lại ở B8). Việc so với bộ đặt sẵn đã làm ở B8.
- **Số đếm từ mã của A,** do AI mã, chưa ai kiểm từng mã. Ánh xạ là luật từ khóa nên có thể xếp nhầm vài mã.
- **Độ phủ trên phiếu B:** áp cùng ánh xạ cho mã của trưởng nhóm thì 36/797 mã chưa xếp được (báo cáo bộ nhãn mục 8, commit `e6f8215`). Phần lớn là từ đồng nghĩa của nhãn đã có: "tản nhiệt" → `nhiet_do`, "tần số quét" → `man_hinh`, "trang phục reviewer" → `ngu_canh`, "chính trị" → `khong_lien_quan`. Không thấy loại nội dung nào bộ nhãn thiếu.
- **Chiều 5, 6** đếm gần đúng ở B5. Số thật chỉ có ở B7.
- **Máy không gọi tên trong bình luận có gọi tên một máy khác** (thêm 30/11, sửa 01/12). Bình luận gọi tên từ hai máy trở lên thì từ 01/12 đã có cách ghi: phần không thuộc máy nào được gọi tên ghi `@?` (điểm 1 mục 8.1). Còn bình luận chỉ gọi tên **một** máy thì vẫn theo luật cũ: mọi nhãn chiều 2 thuộc máy đó. Vì vậy "con này cam đẹp, còn ip15 pin trâu" tính cả lời khen camera cho `ip15prm`, và câu so sánh với "con này" không ghi được bên hơn. Trưởng nhóm quyết giữ luật này ngày 30/11, vì nhãn LLM đã gán theo nó và mô hình ABSA (khía cạnh, thái độ) không bị ảnh hưởng. Xem lại khi làm phần máy được nhắc (Công việc 10).

## 10. Sau khi duyệt

B6 (hai người gán mù lô K) và B7 (A gán lại 600 bình luận, B kiểm, tính phân bố) đã làm ngày 26/11; kết quả ở [báo cáo thí nghiệm mục 4](../0-chung/bao-cao-thi-nghiem.md#4-giai-đoạn-2-khám-phá-nhãn-đọc-dữ-liệu-trước-khi-đặt-nhãn-222611).
