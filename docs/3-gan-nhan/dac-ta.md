# Đặc tả gán nhãn

> Mục đích: Nhãn của dự án lấy từ đâu (Gemini cho huấn luyện, người gán cho tập test), lấy mẫu người gán thế nào, gán đôi, phân xử, đo đồng thuận, và tính tỷ lệ kèm khoảng tin cậy từ nhãn người, chuyển nhãn người thành mention cho dashboard; cập nhật lần cuối: 2026-12-05.

Muốn dạy máy nhận ra khía cạnh và khen chê, phải có nhiều bình luận đã gắn nhãn để nó học. Muốn biết nó học có đúng không, phải có thêm một bộ bình luận đã biết đáp án để chấm. Hai việc này cần hai loại nhãn khác nhau, và tài liệu này quy định cả hai. Định nghĩa từng nhãn nằm ở [đặc tả bộ nhãn](dac-ta-bo-nhan.md); cách gán một bình luận cụ thể nằm ở [hướng dẫn gán chính thức](huong-dan-gan-nhan-chinh-thuc.md).

Trạng thái (03/12): nhãn LLM đã gộp và làm sạch, hồ sơ lần gán còn thiếu (mục 3). Đã chọn video test, lấy mẫu người gán và xuất phiếu (mục 4, 10); phần người gán chưa bắt đầu.

## 1. Vì sao cần nhãn người

Code đã chạy được cả chuỗi bằng luật từ khóa tạm thời `rule-v1.1`, và nhóm đã có nhãn Gemini cho gần như toàn bộ dữ liệu. Nhưng chưa ai biết luật đúng bao nhiêu, Gemini đúng bao nhiêu. Không thể dùng Gemini để chấm chính Gemini, cũng không thể dùng mô hình để chấm chính nó. Cần một mốc độc lập, và mốc đó là nhãn do người gán.

Nhãn người dùng vào ba việc:
1. Chấm nhãn Gemini, luật mốc và các mô hình: đoán khía cạnh, khen chê đúng bao nhiêu.
2. Chấm luật lọc spam và luật nhận tiếng Việt, đồng thời ước lượng cả bộ dữ liệu có bao nhiêu spam, bao nhiêu bình luận không liên quan, bao nhiêu không phải tiếng Việt.
3. Sau này, khi trả lời Q1–Q6, đo xem sai số của mô hình có làm đổi kết luận không ([muc-tieu.md mục 6](../0-chung/muc-tieu.md#6-quy-ước-dùng-chung-cho-mọi-câu)).

## 2. Hai nguồn nhãn

**Nhãn LLM** (`label_source = "llm"`, phần lớn do Gemini gán): LLM gán theo hướng dẫn gán chính thức cho toàn bộ bình luận; tới 03/12 đã gộp 184.040 dòng (khoảng 38,8% số bình luận có chữ). Đây là dữ liệu để huấn luyện mô hình. Khi huấn luyện chỉ dùng bình luận thuộc video train, và nhãn này không bao giờ được dùng làm đáp án.

**Nhãn người** (`label_source = "human"`): cả nhóm gán tay khoảng 1.000 bình luận, lấy từ video test. Đây là đáp án để chấm. Mỗi bình luận do hai người gán độc lập, chỗ nào lệch thì người thứ ba quyết. Trước đó cả nhóm gán chung 50 bình luận của video train để thống nhất cách hiểu (đợt hiệu chỉnh).

Kế hoạch cũ (20/11) có hai mẫu người gán: mẫu A lấy từ dữ liệu chưa lọc, để đo luật lọc spam; mẫu B lấy từ dữ liệu đã lọc, để làm tập test. Ngày 30/11 nhóm gộp làm một. Lý do: nay đã có nhãn Gemini cho mọi bình luận, nên có thể chọn mẫu một cách có chủ đích ngay trên dữ liệu chưa lọc. Một mẫu chọn khéo làm được cả hai việc, và bớt cho nhóm một đợt gán.

## 3. Nhãn LLM (Gemini)

**Phải ghi lại lần gán.** Nhãn LLM chỉ dùng được khi biết nó sinh ra thế nào. Với mỗi lần gán, ghi: tên và phiên bản model, nhiệt độ, prompt đầy đủ, bản hướng dẫn gán đã đưa vào prompt (`guideline_version`), ngày chạy, số bình luận gửi đi và nhận về, cùng đầu ra thô kèm SHA-256. Khi Google đổi phiên bản model, không ai chạy lại ra y hệt được nữa, nên đầu ra thô là thứ duy nhất để kiểm lại. Chỉ gửi chữ của bình luận (và bình luận cha), không gửi thông tin người viết ([AGENTS.md](../../AGENTS.md) mục 3). Lần gán khoảng 400 nghìn bình luận hiện chưa có hồ sơ: ___ (chờ điền).

**Đưa về định dạng chung.** Nhãn Gemini ghi theo đúng các cột mà người gán điền trên phiếu (mục 5), để đọc được bằng cùng bộ kiểm phiếu `src/labeling/check_sheet.py`. Trước khi kiểm, bỏ dấu cách trong tên máy (cột `ten_may` và phần máy sau `@`) bằng hàm `chuan_hoa_may` của `check_sheet.py`: nhãn LLM gán trước 02/12 ghi tên máy ngoài danh mục có dấu cách (`htc m8`), trái luật mới ở [đặc tả bộ nhãn mục 6](dac-ta-bo-nhan.md#6-máy-được-nhắc-một-nhãn). Ghi vào hồ sơ số dòng đã đổi. Phiếu người gán thì không bỏ dấu cách hộ: lệnh kiểm phiếu báo lỗi để người gán sửa. Đọc xong thì ghi nhãn cùng định dạng với nhãn người đã gộp, thêm `label_source = "llm"`, `annotator` là tên model và `guideline_version`. Hiện bước làm sạch (dưới đây) ghi các nhãn này vào `data/labels/llm/lam_sach/nhan_sach.jsonl`; trường `guideline_version` **chưa có**, vì chưa lô nào có hồ sơ lần gán ghi bản hướng dẫn đã dùng. Có hồ sơ thì bổ sung trường này.

Không để nhãn Gemini trong `data/labels/phieu/`, và không ghi mã người gán (`n01`…`n11`) vào cột `nguoi_gan`. Lệnh gộp phiếu coi mọi phiếu trong thư mục đó là của người, nên nhãn Gemini đặt nhầm chỗ sẽ thành "nhãn người" và lọt vào đáp án.

**Kiểm trước khi dùng.** Đếm có bao nhiêu dòng đọc được, bao nhiêu dòng lỗi và lỗi loại gì, rồi ghi vào hồ sơ. Có một loại lỗi vẫn dùng được cho mô hình ABSA: dòng gọi tên hai máy nhưng không ghi nhận xét nào thuộc máy nào. Khía cạnh và khen chê vẫn đúng, chỉ phần máy bỏ trống.

**Làm sạch** (`python -m src.labeling.clean_llm`, thêm 02/12). Lệnh đọc file nhãn LLM đã gộp (mặc định `data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv`; trong git file này ở dạng zip cùng tên, lệnh tự giải nén và báo lỗi khi `.csv` khác bản zip), không sửa file đó, và đi qua năm bước:

1. **Bỏ dòng không dùng được:** bình luận không có chữ; dòng trùng `comment_id` (giữ dòng đầu).
2. **Sửa chỗ chắc chắn, có ghi sổ:** bỏ dấu cách trong tên máy (`chuan_hoa_may`, xem đoạn trên); `tieng_viet = k` đổi thành `khong`; `ten_may` chỉ gồm tên hãng hay dòng (vd `iphone`, `xiaomi`) thì để trống `ten_may`, đổi `may_nhac` thành `h` và bỏ phần máy sau `@` ([đặc tả bộ nhãn mục 7 điểm 19](dac-ta-bo-nhan.md#7-trưởng-nhóm-đã-quyết-khi-duyệt-2511)). Không sửa gì khác.
3. **Kiểm bằng checker.** Dòng qua thì giữ. Dòng không qua thì bỏ phần máy (phần sau `@` ở `noi_ve_thai_do`, cột `ten_may`) rồi kiểm lại **mọi luật còn lại** (`doc_dong(..., bo_qua_may=True)`). Qua thì giữ khía cạnh, thái độ và các chiều 1, 3, 5, gắn cờ `may_hong`: phần "máy nào" của dòng này không dùng được, kể cả `may_nhac`. Không qua thì bỏ dòng, ghi lý do. Không đoán loại lỗi từ thông báo đầu tiên của checker, vì checker dừng ở lỗi đầu tiên: dòng `X` có `gia-@s24u` mà `ten_may` trống báo lỗi phần máy trước, nhưng bỏ phần máy rồi vẫn sai luật chiều 1.
4. **Gắn cờ nghi vấn, không sửa nhãn.** Cờ là gợi ý để đội mô hình bỏ bớt hay giảm trọng số, và để người kiểm xem; luật dò bằng từ khóa nên có dòng bị đánh dấu oan. Gồm: `tl_khong_chu` (có `tranh_luan` mà không có chữ tỏ đồng ý hay phản đối); `cau_ngan_D` (câu 1–2 chữ, không phải reply, không gọi máy mà gán `D`); `bl_khong_da_dung` (có `bao_loi` mà `da_dung` không phải `c`); `da_dung_khong_chu` (`da_dung = c` mà không có chữ nói rõ máy của mình, điểm 14); `ss_thieu_ben_hon` (gọi tên từ hai máy, có so sánh mà không ghi bên hơn); `minigame_D` (có dấu hiệu câu mẫu minigame mà gán `D`); `khac_da_so` (câu không phải reply lặp từ 3 lần, `lien_quan` khác nhãn đa số). Cột `chua_chac` của LLM giữ nguyên.
5. **Ghi ra** `data/labels/llm/lam_sach/`: `nhan_sach.jsonl` (mỗi bình luận giữ lại một dòng, nhãn đã đọc, `label_source = "llm"`, `nguon` là lô, `annotator` là tên model hay để trống khi lô chỉ ghi mã người, các cờ, các chỗ đã sửa); `nhan_sach.csv` (bảng phẳng cho đội mô hình: mỗi mục đích và mỗi cặp phần × thái độ một cột 0/1); `bi_bo.csv` (dòng bị bỏ, lý do, để người phụ trách lô gán lại); `bao_cao.json` (SHA-256 và số dòng đầu vào, số dòng mỗi bước, theo từng lô). Chạy lại trên cùng đầu vào ra cùng kết quả.

Bước này không chia train và validation, không đổi nhãn theo đa số, không bỏ lô nào: các việc đó quyết sau, dựa trên báo cáo.

**Phân bố, lệch nhãn và độ phủ** (`python -m src.labeling.label_coverage`, thêm 02/12). Chạy sau bước làm sạch. Lệnh đọc `nhan_sach.jsonl` (tập train và validation) và file tiền xử lý `data/processed/comments.jsonl` (toàn bộ bình luận, gọi là *kho*), rồi ghi `phan_bo_do_phu.md` (để đọc) và `phan_bo_do_phu.json` (cùng số) cạnh nhãn sạch. Cách tính từng con số, ví dụ tính tay và cách tự kiểm: [huong-dan-bang-phan-bo.md](huong-dan-bang-phan-bo.md). Bảng gồm bốn phần:

1. **Phân bố nhãn từng chiều**, đếm theo câu: một câu có nhiều phần cùng loại chỉ tính một lần. Chiều 2 và cặp phần × thái độ tính trên câu `D`, các chiều khác trên mọi câu.
2. **Lệch nhãn.** Trong mỗi chiều, nhãn nhiều nhất gấp mấy lần nhãn ít nhất. Với từng nhãn, ghi số câu có đủ để train không, và số câu dự kiến có trong tập test 1.000 câu (tỉ lệ nhãn nhân 1.000) có đủ để chấm riêng nhãn đó không.
3. **Lệch theo nguồn gán:** một số chỉ số (tỉ lệ từng nhãn chiều 1, tỉ lệ câu `D` có khen, có chê…) của từng nguồn so với mức chung. Các lô chia theo video nên khác nhau một phần do nội dung; lệch lớn là chỗ cần xem lại prompt hay model, chưa phải bằng chứng nhãn sai.
4. **Độ phủ so với kho:** phần trăm câu đã có nhãn theo lô chia việc, video, hãng, đời máy (năm ra mắt), thời điểm bình luận so với ngày ra mắt, reply hay bình luận gốc, độ dài câu, và từng máy. Hệ số đại diện là tỉ lệ một nhóm trong nhãn chia cho tỉ lệ của nhóm đó trong kho.

Ngưỡng là đề xuất, chưa chốt; khi có mô hình thì thay ngưỡng train bằng đường học (điểm theo số câu train).

| Đo gì | Mức |
|---|---|
| Đủ để train (số câu có nhãn) | đủ từ 1.000; ít 300–999; rất ít 100–299; quá ít dưới 100 |
| Chấm trên test 1.000 câu (số câu dự kiến) | chấm tốt từ 100 (sai số khoảng ±0,08 nếu điểm thật 0,8); chấm được nhưng sai số lớn 30–99 (đến ±0,14); dưới 30 không chấm riêng được, phải chọn thêm câu khi lập test |
| Lệch giữa các nhãn trong một chiều | khá cân bằng dưới 3 lần; lệch vừa 3–9 lần; lệch nặng từ 10 lần |
| Hệ số đại diện | thiếu dưới 0,8; đúng tỉ lệ 0,8–1,25; thừa trên 1,25; nhóm chiếm dưới 1% kho không xét (quá nhỏ, hệ số dao động) |
| Lệch theo nguồn | đánh dấu khi khác mức chung từ 1,5 lần, đánh dấu đậm từ 2 lần; không đánh dấu khi nhóm câu của nguồn dưới 500 câu, hay khi cả số câu thấy lẫn số câu chờ đợi theo mức chung đều dưới 20 |

Nhãn LLM chưa đo trên nhãn người, nên mọi tỉ lệ nhãn trong bảng là số liệu minh họa. File ra chỉ có số đếm, tên nhãn, mã máy, mã lô và tên nguồn; không có chữ bình luận, mã bình luận hay mã video.

**Dùng thế nào.**
- Dữ liệu huấn luyện chỉ lấy bình luận không thuộc video test (trường `test_video_ids` của `split.json` bản `split-2.0`, mục 4). Thay cho một tập validation, phần còn lại chia sẵn 5 phần theo video (trường `phan_hoc`) để chọn mô hình bằng 5 vòng ([đặc tả mô hình mục 5](../4-mo-hinh/dac-ta.md#5-chia-tập-và-chấm-điểm)).
- Các phần chia theo video chứ không chia theo bình luận. Bình luận giống hệt nhau (câu mẫu xin quà, câu đăng lại) chỉ được nằm ở một bên của mỗi vòng, không thì điểm cao giả.
- Nhãn Gemini của bình luận thuộc video test chỉ dùng vào hai việc: chọn mẫu người gán (mục 4) và đo chính Gemini.

**Đổi hướng dẫn thì gán lại.** Nếu đợt hiệu chỉnh làm đổi hướng dẫn gán (lên bản `v1.0`), phần nhãn Gemini bị ảnh hưởng phải gán lại. Không thì mô hình học theo một bản luật mà lại bị chấm theo bản luật khác.

**Điều đã biết về các lần gán LLM đầu tiên.** Lần gán này làm trước khi sửa một chỗ lệch trong hướng dẫn gán (30/11). Trong hai phiếu thử do Gemini gán, bên hơn trong câu so sánh phần lớn được ghi bằng chữ tự do ở cột `ghi_chu`, và tên máy mỗi chỗ viết một kiểu, nhiều máy không có trong danh mục. Mô hình ABSA không dùng hai phần này. Trước khi dùng nhãn Gemini cho phần "máy nào" và cho Q3b thì phải chuẩn hóa tên máy và gán lại phần so sánh. Cần kiểm lại trên cả 400 nghìn nhãn.

## 4. Mẫu người gán gộp

**Lấy từ đâu.** Mọi bình luận có chữ thuộc video test, kể cả spam và tiếng nước ngoài. Không lọc trước, vì một trong các việc của mẫu là đo luật lọc. Video test ghi ở trường `test_video_ids` của `data/labels/split.json` bản `split-2.0`.

**Chọn video test** (đổi 03/12, trưởng nhóm duyệt; code `src/models/split.py`, chi tiết ở [đặc tả mô hình, Cách chia video](../4-mo-hinh/dac-ta.md#cách-chia-video)). Bản `split-1.0` ngày 01/12 chia 20% mọi video của kho; từ 02/12 nhóm bỏ cách đó, vì muốn xếp tầng thì video test phải có sẵn nhãn LLM. Cách mới:
- Chỉ video có nhãn LLM sạch cho ít nhất 95% số câu có chữ mới được làm video test.
- Lấy khoảng 20% số câu của các video đó, chọn có cân. Cơ cấu đời máy của video test giống cả kho, vì phần đã gán thiếu máy ra mắt từ 2023 (29,5% số câu, trong khi kho có 42,6%). Mỗi nguồn gán lớn chiếm ít nhất khoảng 8% số câu, để đủ câu chấm riêng từng nguồn.
- Video test chọn một lần rồi giữ nguyên. Nhãn LLM gán thêm về sau chỉ đi vào phần học.

**Vì sao không lấy ngẫu nhiên.** Nhiều khía cạnh rất hiếm. Ví dụ `bao_hanh_sua_chua` chỉ chiếm 1,3% số bình luận về điện thoại (5 trên 395 bình luận của mẫu khám phá nhãn, [báo cáo thí nghiệm](../0-chung/bao-cao-thi-nghiem.md#2611-gán-mù-lô-k-kiểm-nhãn-ai-đo-phân-bố)). Muốn có 45 bình luận về bảo hành (số câu mỗi tầng khía cạnh, bảng dưới) bằng cách bốc ngẫu nhiên thì phải bốc khoảng 3.500 bình luận về điện thoại. Vì vậy mẫu được chọn theo nhóm, gọi là **tầng**: chia bình luận thành nhiều tầng theo nhãn Gemini và theo cờ của luật lọc, rồi bốc ngẫu nhiên một số bình luận trong mỗi tầng. Tầng hiếm được bốc nhiều hơn tỷ lệ thật của nó. Mỗi bình luận mang một **trọng số** (tầng càng được bốc dày thì trọng số càng nhỏ), nên khi tính tỷ lệ cho cả dữ liệu, kết quả không bị lệch theo cách chọn.

**Các tầng.** Mỗi bình luận rơi vào đúng một tầng: xét từ trên xuống, gặp điều kiện đúng đầu tiên thì dừng.

| Tầng | Bình luận nào | Lấy khoảng | Để đo |
|---|---|---|---|
| 1 | Luật gắn cờ spam | 60 | Luật spam đúng bao nhiêu |
| 2 | Luật gắn cờ "không phải tiếng Việt" | 40 | Luật tiếng Việt đúng bao nhiêu |
| 3 | LLM nói là spam (mục đích `quang_cao`) hay không phải tiếng Việt, mà luật bỏ qua | 40 | Spam, ngoại ngữ mà luật bỏ sót |
| 4 | LLM gán mục đích báo lỗi (`bao_loi`) | 40 | Báo lỗi đúng bao nhiêu |
| 5 | LLM gán mục đích minigame (`minigame`) | 40 | Minigame đúng bao nhiêu |
| 6–19 | LLM gán ít nhất một nhãn chiều 2: xếp vào nhãn hiếm nhất mà bình luận có. Mỗi nhãn chiều 2 một tầng (11 khía cạnh, `may_chung`, `hang_nguoi_dung`, `khac`) | 45 mỗi tầng | Từng nhãn khía cạnh đúng bao nhiêu, khen chê đúng bao nhiêu |
| 20 | LLM nói không liên quan (`L`) | 40 | `L` đúng bao nhiêu |
| 21 | LLM nói về người bình luận (`B`) | 40 | `B` đúng bao nhiêu |
| 22 | Các bình luận không về điện thoại còn lại | 60 | Khía cạnh mà LLM và mô hình bỏ sót |
| 23 | Không có nhãn LLM sạch (dòng bước làm sạch đã bỏ) | 20, hay lấy hết nếu ít hơn | |

Tổng khoảng 1.000 bình luận. Thêm mấy quy định:
- "Hiếm nhất" tính theo số bình luận LLM gán nhãn đó trong phần video test.
- Tầng nào có ít bình luận hơn số định lấy thì lấy hết. Bốc theo thứ tự: tầng 1–5, các tầng khía cạnh từ hiếm tới phổ biến, rồi tầng 20–23, để giới hạn mỗi video (quy định dưới) không lấy mất chỗ của tầng hiếm. Số lấy được của từng tầng ghi vào manifest của file mẫu.
- Mỗi video góp tối đa 15 bình luận, để mẫu không dồn vào vài video lớn. Vì giới hạn này, trọng số chỉ là gần đúng; báo cáo phải ghi rõ.
- Bốc ngẫu nhiên trong từng tầng với seed cố định (`20261203`). Ghi seed và SHA-256 của `split.json`, file nhãn LLM sạch và file tiền xử lý vào manifest của file mẫu. Số thứ tự trên phiếu đã trộn, nên không đoán được tầng.
- Mọi bình luận gán đôi, phân xử xong thì khóa lại kèm SHA-256. Sửa nhãn sau khi khóa thì mọi mô hình phải chấm lại.

- Code: `src/labeling/human_sample.py` (lệnh `python -m src.labeling.human_sample`), test ở `tests/test_labeling_human_sample.py`, phiên bản `MAU_VERSION`. Phiếu đã có người điền thì không ghi đè, trừ khi thêm `--ghi-de`.

**Vì sao có tầng 4, 5, 20, 21** (thêm 03/12). Với bảng tầng cũ (mỗi tầng khía cạnh 55 câu, mọi câu không về điện thoại chung một tầng 80 câu), mô phỏng 200 lần trên nhãn LLM ngày 03/12 cho thấy mẫu chỉ có khoảng 9 câu minigame, 12 câu báo lỗi, 15 câu `L` và 37 câu `B`: dưới 30 câu thì không chấm riêng nhãn đó được. Thêm bốn tầng 40 câu, bớt mỗi tầng khía cạnh còn 45 câu và tầng câu không về điện thoại còn 60 câu, thì mỗi nhãn đó có 40–50 câu, còn khía cạnh ít nhất vẫn có khoảng 47 câu.

**Vì sao trọng số vẫn chưa cứu hết các nhãn hiếm.** Với nhãn hiếm, những ca Gemini bỏ sót nằm rải rác ở các tầng lớn và có trọng số lớn. Vì vậy ước lượng "Gemini bắt được bao nhiêu phần trăm" (recall) của nhãn hiếm sẽ có khoảng tin cậy rộng. Báo cáo đúng như vậy, không giấu.

**Đợt hiệu chỉnh 50 bình luận.** Lấy từ video phần học (không phải video test) có nhãn LLM phủ từ 95%, theo cùng cách chia tầng, mỗi tầng ít nhất 2 bình luận nếu có, mỗi video tối đa 2 bình luận. Cả nhóm cùng gán rồi họp thống nhất. Nhãn thống nhất của 50 bình luận này thành một tập dev nhỏ: dùng để chọn ngưỡng và xem lại mô hình, không bao giờ vào tập test.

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

Phiếu không có thông tin gì về người viết bình luận (`author_name`, `author_hash`). Phiếu cũng không có tầng, trọng số, cờ của luật hay nhãn Gemini, để người gán không bị dẫn dắt; các thông tin đó chỉ nằm trong file mẫu `data/labels/mau_gop.jsonl`. Mỗi người một phiếu `mau_gop_<người>`; mỗi câu của mẫu gộp nằm trong phiếu của đúng hai người, chia đều.

Không đưa cho người gán phiếu đã điền sẵn nhãn Gemini để "sửa lại". Người ta có xu hướng giữ nguyên cái có sẵn, và khi đó đáp án nghiêng về phía Gemini, làm điểm của Gemini và của mô hình cao giả.

## 6. Quy trình

1. **Chuẩn bị:** có `split.json` bản `split-2.0` (video test và 5 phần học), file tiền xử lý trên v4, nhãn LLM đã làm sạch và hồ sơ lần gán (mục 3), script lấy mẫu và kiểm phiếu (mục 10).
2. **Hiệu chỉnh:** cả nhóm gán 50 bình luận của video train, mỗi người một bản phiếu riêng ([hướng dẫn gán mục 10](huong-dan-gan-nhan-chinh-thuc.md#10-phiếu-và-cách-làm)). Tính mức đồng ý giữa người với người và giữa người với Gemini (mục 7). Họp về các chỗ lệch, sửa hướng dẫn, đặt tên bản mới là `v1.0`. Nếu đồng thuận chưa đạt ngưỡng thì làm thêm một vòng 50 bình luận khác.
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

### 8.1 Nhãn người thành mention cho dashboard (thêm 05/12)

Lệnh `python -m src.labeling.human_mentions --phieu <phiếu> --comments <file tầng 2> --output <file mention>` đổi nhãn chuẩn cấp bình luận thành `aspect_mentions` theo contract v3, để nạp MongoDB (`load_db --mentions`) và xem trên dashboard như mọi phiên bản nhãn khác. Phiên bản: hằng `PHIEN_BAN` trong `src/labeling/human_mentions.py` (hiện `human-test-v1`), ghi vào `model_version`.

- Mọi người gán của một bình luận phải khớp nhau (so như lệnh `gop`). Còn ca lệch thì lệnh dừng, không ghi gì; phân xử trước theo mục 8.
- Không tạo mention cho bình luận người gán ghi không phải tiếng Việt hay có mục đích `quang_cao`.
- Mỗi phần của `noi_ve_thai_do` và mỗi thái độ của phần đó là một mention: `label_source = "human"`, `confidence = null`, `is_owner` từ `da_dung`, `purposes` từ `muc_dich`, `model_mention` từ `may_nhac`. `compare_with`, `compare_winner` lấy từ `@a>b`, `@a~b` và chỉ ghi ở mention có thái độ `so_sanh`.
- `target_model` theo `@mã máy`, không có `@` thì theo mã duy nhất ở `ten_may` (`target_model_source = "nguoi_gan"`). Phần ghi `@?`, bình luận không gọi tên máy, hay mã ngoài danh mục máy thì để `null` (`khong_ro`).
- Cờ `--doan-may-video`: phần có `target_model = null` lấy máy của video khi video chỉ về một máy (`target_model_source = "video"`), và `model_version` thêm đuôi `-video`. Đây là quyết định 2 đang chờ ([kế hoạch mục 3](../0-chung/ke-hoach.md#3-quyết-định-đang-chờ-trưởng-nhóm)); cờ chỉ để so ngang với `rule-v1.1` vốn đoán như vậy, không phải lựa chọn của nhóm.
- Nhãn người không chỉ mệnh đề, nên `clause_idx` là mệnh đề bằng chứng **ước đoán**: mệnh đề đầu tiên có từ khóa của khía cạnh (`src/models/aspect/keywords.py`), không có thì mệnh đề đầu; trùng `mention_id` (vd vừa khen vừa chê một khía cạnh) thì lấy mệnh đề kế tiếp chưa dùng. Hết mệnh đề thì mention bị bỏ và được đếm trong manifest. Đừng dùng `clause_idx` của nhãn người để chấm vị trí bằng chứng.
- Bước này không thay `gold_labels` (vẫn chưa có code) và không đổi cách chấm của `evaluate.py`, vốn đọc thẳng `noi_ve`.

## 9. Ước lượng và đo từ mẫu gộp

**Ước lượng tỷ lệ cho cả dữ liệu** (tỷ lệ spam, không liên quan, không phải tiếng Việt, có nhắc ít nhất một nhãn chiều 2). Ý tưởng: tính tỷ lệ trong từng tầng, rồi cộng lại theo độ lớn thật của tầng:

```text
p̂ = Σ_h W_h · p̂_h                          W_h = N_h / N  (N_h: số bình luận của tầng h trong khung)
Var(p̂) = Σ_h W_h² · p̂_h (1 − p̂_h) / n_h · (1 − n_h / N_h)
khoảng tin cậy 95%: p̂ ± 1,96 · √Var(p̂)
```

- Tầng có tỷ lệ bằng 0 hoặc 1, hay có dưới 5 ca, thì tính khoảng tin cậy bằng bootstrap phân tầng theo video (2.000 lần), không dùng công thức gần đúng ở trên.
- Mẫu chỉ lấy từ video test. Video test chọn trong phần đã có nhãn LLM gần đủ, có cân để cơ cấu đời máy giống cả kho (mục 4), nên ước lượng đại diện cho cả dữ liệu với một giả định: trong cùng một đời máy, video đã gán không khác video chưa gán. Video chưa gán không thể vào mẫu. Báo cáo ghi rõ giả định này. Bình luận cùng video giống nhau hơn bình luận ngẫu nhiên, nên khoảng tin cậy chính tính bằng cách rút lại theo video (bootstrap theo video).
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
| `data/labels/split.json` | Video test (trường `test_video_ids`), 5 phần học (`phan_hoc`), bảng chọn theo ô đời máy × nguồn gán; Công việc 7 | Có (03/12, `src/models/split.py`, bản `split-2.0`; có trong git). Bản `split-1.0` ngày 01/12 đã bỏ |
| `data/labels/phieu_toan_bo/` | Phiếu của toàn bộ dữ liệu chia cho 11 người (mục 10.1), kèm `chia_viec.json` | Có code (`full_sheets.py`) |
| `data/labels/phieu_toan_bo_labelled/` | Nhãn LLM đã gộp (`toan_bo_merged_labelled_train.zip`) và hồ sơ các lần gộp (`gop.json`) | Có (03/12, trong git) |
| `data/labels/llm/lam_sach/` | Nhãn LLM đã làm sạch (`nhan_sach.jsonl`, `nhan_sach.csv`, ngoài git), dòng bị bỏ, báo cáo làm sạch, bảng phân bố và độ phủ (trong git) | Có (02–03/12, `clean_llm.py`, `label_coverage.py`) |
| `data/labels/train_valid/train_valid.zip` | Gói cho nhóm mô hình: nhãn sạch của phần học, cột `phan` 1–5, không có câu của video test | Có (03/12, `src/models/train_data.py`, trong git) |
| `data/labels/llm/<lần gán>/` | Hồ sơ từng lần gán LLM: model, prompt, bản hướng dẫn, ngày, đầu ra thô | Chưa: một nửa số dòng thuộc các lô chỉ ghi mã người |
| `data/labels/mau_gop.jsonl`, `hieu_chinh_50.jsonl` và `mau_gop.manifest.json` | Bình luận của mẫu gộp và đợt hiệu chỉnh: tầng, trọng số, ai gán, cờ của luật, nguồn nhãn LLM (nhãn LLM nối theo `comment_id` với file nhãn sạch có SHA-256 trong manifest); seed, SHA-256 các file nguồn, bảng tầng | Có (03/12, `human_sample.py`) |
| `data/labels/phieu/` | Phiếu trống: `hieu_chinh_50`, `mau_gop_<người gán>`, `danh_sach_nhan.csv`, `danh_muc_may.csv` | Có (03/12, `human_sample.py`) |
| `data/labels/so_phan_xu.csv` | Chỗ lệch, cột `px_*` cho người phân xử | Có code (`check_sheet.py gop`) |
| `data/labels/nhan_binh_luan.jsonl`, `dong_thuan.json` | Nhãn chuẩn sau phân xử; đồng thuận mục 7 | Có code (`check_sheet.py gop`), nhưng đồng thuận mới đủ **một phần** mục 7: chỉ tính trên câu có đúng hai người gán ở mẫu gộp (đồng ý thô và kappa của `tieng_viet`, `lien_quan`, `da_dung`, `may_nhac`, spam; kappa và đồng ý dương có hay không từng nhãn chiều 2). **Chưa có:** đồng thuận của đợt hiệu chỉnh (nhiều người cùng gán một câu), kappa khen chê, đồng ý về máy và bên hơn, kappa người–LLM. Phải có trước buổi họp hiệu chỉnh, vì ngưỡng κ ≥ 0,6 tính trên chính các số này |
| `data/labels/gold_labels.jsonl` | Bảng `gold_labels` | Chưa có code |
| `data/labels/uoc_luong.json` | Các ước lượng, điểm của luật ở mục 9 | Có code (`estimate.py`), nhưng còn đọc file mẫu A và ghi `uoc_luong_mau_a.json` |

| Script | Làm gì | Tình trạng |
|---|---|---|
| `src/labeling/human_sample.py` | Lấy mẫu gộp theo mục 4, đợt hiệu chỉnh 50 câu, chia hai người mỗi câu, xuất phiếu trống; không ghi đè phiếu đã có người điền | Có (03/12) |
| `src/labeling/sheet.py` | Lấy mẫu A cũ và đợt hiệu chỉnh cũ; các hàm ghi phiếu (`dong_phieu`, `ghi_xlsx`) dùng chung | Phần lấy mẫu đã thay bằng `human_sample.py` |
| `src/labeling/check_sheet.py` | `kiem`: bắt lỗi cú pháp, mã nhãn, `@mã máy`, các luật tự kiểm. `gop`: gộp phiếu (`mau_gop_*`, `hieu_chinh*`, cả `mau_a_*` cũ), sổ phân xử, đồng thuận | Dùng được |
| `src/labeling/estimate.py`, `weighted_metrics.py` | Ước lượng và đo luật ở mục 9 | Công thức dùng được; phải đổi file đầu vào |
| `src/labeling/clean_llm.py` | Đọc nhãn LLM đã gộp bằng bộ kiểm của `check_sheet.py`, làm sạch, ghi `nhan_sach.jsonl` và báo cáo (mục 3) | Có (02/12) |
| Script ghi `gold_labels` | Từ `nhan_binh_luan.jsonl` | Chưa có |
| `src/labeling/human_mentions.py` | Nhãn người thành `aspect_mentions` cho dashboard (mục 8.1) | Có (05/12) |
| `src/labeling/full_sheets.py` | Xuất phiếu của toàn bộ dữ liệu cho 11 người (mục 10.1) | Có (01/12) |

### 10.1 Phiếu toàn bộ dữ liệu

Thêm ngày 01/12 theo yêu cầu của trưởng nhóm: chia mọi bình luận có chữ trong file tiền xử lý cho 11 người, mỗi người một phiếu Excel cùng cột với phiếu chính thức (mục 5), để gán lại toàn bộ.

- **Chia theo video:** mỗi video nằm trọn trong phiếu của một người, để reply và bình luận cha ở cùng chỗ. Video xếp từ nhiều bình luận tới ít, lần lượt giao cho người đang có ít bình luận nhất, nên số bình luận mỗi người gần bằng nhau. Không dùng số ngẫu nhiên: chạy lại trên cùng dữ liệu ra cùng cách chia.
- **Trong một phiếu:** bình luận xếp theo video, giữ thứ tự như trong file nguồn.
- **Không lọc** spam hay ngoại ngữ, vì luật lọc chưa đo; phiếu có cột `tieng_viet` và nhãn `qc` để gán.
- **Ghi ra** `data/labels/phieu_toan_bo/toan_bo_<người>.xlsx` và `chia_viec.json` (SHA-256 file nguồn, số video, số bình luận mỗi người, video của từng người). Không ghi vào `data/labels/phieu/`, vì lệnh gộp coi mọi phiếu ở đó là nhãn người. Phiếu đã có người điền thì không ghi đè, trừ khi thêm `--ghi-de`.
- **Nguồn gốc nhãn:** nếu phiếu được đưa cho LLM gán, file kết quả phải ghi người gán là tên model và xử lý như nhãn LLM (mục 3), không ghi mã `n01`…`n11`.

`data/` không vào git, trừ các file ghi ở [AGENTS.md mục 3](../../AGENTS.md#3-dữ-liệu-và-bí-mật), trong đó có `split.json`. Phiếu và nhãn chia sẻ qua kho chung của nhóm, kèm SHA-256 ghi trong báo cáo. Test của các script ở `tests/test_labeling_sheet.py`.
