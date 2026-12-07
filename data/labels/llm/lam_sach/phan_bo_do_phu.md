# Phân bố nhãn, lệch nhãn và độ phủ của nhãn LLM (tập train và validation)

> Sinh bởi `python -m src.labeling.label_coverage` (coverage-1.0). Nhãn: `data/labels/llm/lam_sach/nhan_sach.jsonl`, 181.290 dòng, SHA-256 `725571ba1427a151d0a439e149104a44d90369b35bcb8327d20e05b2f896660f`. Kho: `data/processed/comments.jsonl`, SHA-256 `ecdb9cdb6e63cd3f77cc7bfd01d0dd2706a46cee3b37fa4df75982436a633efe`.

> Nhãn LLM chưa đo trên nhãn người, nên mọi tỉ lệ nhãn ở đây là **số liệu minh họa**. Các ngưỡng là **đề xuất, chưa chốt** (đặc tả gán nhãn `docs/3-gan-nhan/dac-ta.md` mục 3).

## Cách đọc

- **Đủ để train** (theo số câu có nhãn): đủ từ 1.000; ít 300–999; rất ít 100–299; quá ít dưới 100.
- **Dự kiến trong test**: số câu có nhãn đó nếu tập test là 1.000 câu lấy ngẫu nhiên theo video. Chấm tốt từ 100 câu; chấm được nhưng sai số lớn 30–99; dưới 30 thì không chấm riêng được nhãn đó, phải chọn thêm câu có nhãn này khi lập test. Số trong ngoặc là sai số (nửa khoảng tin cậy 95%) nếu điểm thật của mô hình là 0,8.
- **Lệch** trong một chiều: nhãn nhiều nhất gấp mấy lần nhãn ít nhất. Dưới 3 lần khá cân bằng, 3–9 lần lệch vừa, từ 10 lần lệch nặng. Độ đều 1 là các nhãn bằng nhau, 0 là dồn hết vào một nhãn.
- **Độ phủ**: phần trăm câu trong kho đã có nhãn. **Hệ số đại diện** = tỉ lệ nhóm trong nhãn chia tỉ lệ nhóm trong kho: dưới 0,8 là nhãn thiếu nhóm đó, trên 1,25 là thừa. Nhóm dưới 1% kho không xét.
- Đếm theo câu: một câu nói pin hai lần chỉ tính một câu cho phần pin.

## 1. Bảng đánh giá tổng

| Mặt | Số liệu | Đánh giá |
|---|---|---|
| Lượng nhãn | 181.290 câu có nhãn sạch, phủ 38,3% của 473.739 câu có chữ | lô gán gần đủ: n08, n10; gán một phần: n01 (39,0%), n02 (29,1%), n03 (16,2%), n05 (42,9%), n06 (15,1%), n07 (21,9%), n09 (60,1%); chưa gán: n04, n11 |
| Chiều 1. Liên quan tới gì | nhiều nhất: Điện thoại (D) 60,4%; ít nhất: Không liên quan (L) 1,8% (3.228 câu) | lệch nặng (gấp 34 lần); nhãn ít nhất đủ để train, dự kiến 18 câu trong test (không chấm riêng được) |
| Chiều 2. Nói về phần nào | nhiều nhất: Cả máy (mc) 19,5%; ít nhất: Khác (khac) 0,15% (165 câu) | lệch nặng (gấp 130 lần); 2/14 nhãn dưới 1.000 câu (Khác (khac), Bảo hành & sửa chữa (bh)); 3/14 nhãn dự kiến dưới 30 câu trong test (Khác (khac), Bảo hành & sửa chữa (bh), Độ bền (db)) |
| Chiều 2 × 4. Phần và thái độ (lõi của ABSA) | 56 cặp: 40 đủ, 6 ít, 6 rất ít, 4 quá ít | 48/56 cặp dự kiến dưới 30 câu trong test, nên không chấm riêng từng cặp được; ít nhất: Khác · So sánh (2), Khác · Khen (2), Khác · Chê (13), Bảo hành & sửa chữa · So sánh (17), Độ bền · So sánh (130), Khác · Không đánh giá (149) |
| Chiều 3. Mục đích | nhiều nhất: Đánh giá (dg) 47,6%; ít nhất: Quảng cáo (qc) 0,45% (824 câu) | lệch nặng (gấp 105 lần); 1/13 nhãn dưới 1.000 câu (Quảng cáo (qc)); 2/13 nhãn dự kiến dưới 30 câu trong test (Quảng cáo (qc), Báo lỗi (bl)) |
| Chiều 4. Thái độ (gộp mọi phần) | nhiều nhất: Khen (+) 40,0%; ít nhất: So sánh (=) 9,1% (9.939 câu) | lệch vừa (gấp 4 lần); nhãn ít nhất đủ để train, dự kiến 55 câu trong test (chấm được, sai số lớn) |
| Chiều 5. Đã dùng máy | nhiều nhất: Không rõ (k) 91,8%; ít nhất: Có (c) 8,2% (14.869 câu) | lệch nặng (gấp 11 lần); nhãn ít nhất đủ để train, dự kiến 82 câu trong test (chấm được, sai số lớn) |
| Chiều 6. Nhắc máy | nhiều nhất: Không nhắc (k) 54,6%; ít nhất: Chỉ hãng (h) 22,2% (39.827 câu) | khá cân bằng (gấp 2 lần); nhãn ít nhất đủ để train, dự kiến 222 câu trong test (chấm tốt) |
| Cờ tiếng Việt | nhiều nhất: Có (co) 98,4%; ít nhất: Không (khong) 1,6% (2.910 câu) | lệch nặng (gấp 61 lần); nhãn ít nhất đủ để train, dự kiến 16 câu trong test (không chấm riêng được) |
| Lệch nhãn theo nguồn gán | 62 ô khác mức chung từ 1,5 lần, trong đó 24 ô từ 2 lần | lệch nhất: n03: Mục đích: tranh luận (tl) 2,7% so với 16,5% chung; n05: Liên quan: không xác định (X) 27,8% so với 6,2% chung; n05: Câu D chỉ nói cả máy (mc) 3,2% so với 13,8% chung; n05: Liên quan: người bình luận (B) 3,0% so với 11,3% chung; n05: Liên quan: ngữ cảnh (N) 5,5% so với 20,3% chung |
| Cờ chất lượng theo nguồn gán | 20 ô khác mức chung từ 1,5 lần, trong đó 16 ô từ 2 lần | lệch nhất: n01: Sai phần máy, đã bỏ phần máy 0,0% so với 1,3% chung; n03: LLM tự ghi chưa chắc 0,0% so với 1,8% chung; n03: Sai phần máy, đã bỏ phần máy 0,0% so với 1,3% chung; n08: Sai phần máy, đã bỏ phần máy 0,00% so với 1,3% chung; gemini-4-hydrogen: Sai phần máy, đã bỏ phần máy 0,03% so với 1,3% chung |
| Độ phủ theo video | 4.682 video: 1.332 gán gần đủ (từ 95%), 412 một phần, 2.938 chưa có câu nào | video gán dở có 70.506 câu trong kho, mới gán 40.639: mỗi video nằm trọn trong một lô, nên gán dở là do lô gán chưa hết video đó hay bước làm sạch bỏ dòng |
| Độ phủ theo máy | 148 máy: 22 chưa có câu nào, 17 phủ dưới 10%, 46 phủ từ 50% | câu D đã gán: 32 máy từ 1.000 câu, 34 máy 300–999, 32 máy 100–299, 50 máy dưới 100 |
| Đại diện theo hãng | độ phủ thấp nhất: Vivo 21,2%; cao nhất: ngoài danh mục 49,6% | thiếu: Vivo (0,55), Oppo (0,68); thừa: ngoài danh mục (1,30) |
| Đại diện theo đời máy (năm ra mắt) | độ phủ thấp nhất: 2023 trở đi 26,7%; cao nhất: ngoài danh mục 49,6% | thiếu: 2023 trở đi (0,70); thừa: 2016 trở về trước (1,26), 2020–2022 (1,27), ngoài danh mục (1,30) |
| Đại diện theo thời điểm bình luận so với ngày ra mắt máy của video | độ phủ thấp nhất: 7–29 ngày 36,4%; cao nhất: không rõ ngày 49,6% | thừa: không rõ ngày (1,30) |
| Đại diện theo reply hay bình luận gốc | độ phủ thấp nhất: reply 36,6%; cao nhất: bình luận gốc 39,5% | mọi nhóm đúng tỉ lệ |
| Đại diện theo độ dài câu (số từ sau làm sạch) | độ phủ thấp nhất: trên 40 từ 36,5%; cao nhất: 1–2 từ 38,9% | mọi nhóm đúng tỉ lệ |

## 2. Phân bố nhãn từng chiều

181.290 câu, trong đó 109.503 câu D (nói về điện thoại). 2.281 câu sai phần máy không tính ở chiều 6. 31,6% số câu có từ hai mục đích trở lên.

### 2.1 Chiều 1. Liên quan tới gì

Nền: 181.290 câu (mọi câu). Lệch: lệch nặng, nhãn nhiều nhất gấp 34 lần nhãn ít nhất; độ đều 0,69.

| Nhãn | Số câu | % mọi câu | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Điện thoại (D) | 109.503 | 60,4 | đủ | 604 | chấm tốt (±0,03) |
| Ngữ cảnh (N) | 36.786 | 20,3 | đủ | 203 | chấm tốt (±0,06) |
| Người bình luận (B) | 20.576 | 11,3 | đủ | 114 | chấm tốt (±0,07) |
| Không liên quan (L) | 3.228 | 1,8 | đủ | 18 | không chấm riêng được (±0,18) |
| Không xác định (X) | 11.197 | 6,2 | đủ | 62 | chấm được, sai số lớn (±0,10) |

### 2.2 Chiều 2. Nói về phần nào

Nền: 109.503 câu (câu D). Lệch: lệch nặng, nhãn nhiều nhất gấp 130 lần nhãn ít nhất; độ đều 0,93.

| Nhãn | Số câu | % câu D | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Pin & sạc (pin) | 8.237 | 7,5 | đủ | 45 | chấm được, sai số lớn (±0,12) |
| Màn hình (man) | 9.576 | 8,7 | đủ | 53 | chấm được, sai số lớn (±0,11) |
| Hiệu năng (hn) | 16.664 | 15,2 | đủ | 92 | chấm được, sai số lớn (±0,08) |
| Camera (cam) | 13.465 | 12,3 | đủ | 74 | chấm được, sai số lớn (±0,09) |
| Thiết kế (tk) | 15.598 | 14,2 | đủ | 86 | chấm được, sai số lớn (±0,08) |
| Độ bền (db) | 3.547 | 3,2 | đủ | 20 | không chấm riêng được (±0,17) |
| Phần mềm (pm) | 10.050 | 9,2 | đủ | 55 | chấm được, sai số lớn (±0,10) |
| Phần cứng khác (pc) | 11.137 | 10,2 | đủ | 61 | chấm được, sai số lớn (±0,10) |
| Giá (gia) | 15.466 | 14,1 | đủ | 85 | chấm được, sai số lớn (±0,08) |
| Mua bán (mua) | 13.783 | 12,6 | đủ | 76 | chấm được, sai số lớn (±0,09) |
| Bảo hành & sửa chữa (bh) | 954 | 0,87 | ít | 5 | không chấm riêng được (±0,29) |
| Cả máy (mc) | 21.395 | 19,5 | đủ | 118 | chấm tốt (±0,07) |
| Hãng & người dùng (hang) | 9.758 | 8,9 | đủ | 54 | chấm được, sai số lớn (±0,11) |
| Khác (khac) | 165 | 0,15 | rất ít | 1 | không chấm riêng được (±0,40) |

### 2.3 Chiều 2 × 4. Phần và thái độ (lõi của ABSA)

Mỗi ô là số câu D có cặp phần × thái độ đó. Chữ trong ngoặc là mức đủ để train khi dưới 1.000 câu. Cột cuối: trong số câu khen hay chê phần này, câu khen chiếm bao nhiêu (câu vừa khen vừa chê tính cả hai bên). Lệch ở cột này có thể là thật (người ta hay chê giá), không hẳn là lỗi nhãn.

| Phần | Khen | Chê | So sánh | Không đánh giá | Khen / (khen + chê) |
|---|---|---|---|---|---|
| Pin & sạc (pin) | 3.146 | 2.843 | 742 (ít) | 1.804 | 52,5% |
| Màn hình (man) | 3.152 | 3.967 | 817 (ít) | 2.014 | 44,3% |
| Hiệu năng (hn) | 6.082 | 5.187 | 2.202 | 3.767 | 54,0% |
| Camera (cam) | 5.614 | 4.316 | 1.465 | 2.853 | 56,5% |
| Thiết kế (tk) | 6.549 | 5.885 | 1.328 | 2.647 | 52,7% |
| Độ bền (db) | 1.151 | 1.461 | 130 (rất ít) | 879 (ít) | 44,1% |
| Phần mềm (pm) | 3.398 | 3.317 | 544 (ít) | 3.073 | 50,6% |
| Phần cứng khác (pc) | 3.582 | 3.394 | 630 (ít) | 3.749 | 51,3% |
| Giá (gia) | 2.662 | 5.532 | 1.038 | 6.475 | 32,5% |
| Mua bán (mua) | 3.442 | 1.416 | 209 (rất ít) | 8.913 | 70,9% |
| Bảo hành & sửa chữa (bh) | 289 (rất ít) | 367 (ít) | 17 (quá ít) | 295 (rất ít) | 44,1% |
| Cả máy (mc) | 11.818 | 3.993 | 2.144 | 4.186 | 74,7% |
| Hãng & người dùng (hang) | 2.682 | 2.219 | 266 (rất ít) | 4.730 | 54,7% |
| Khác (khac) | 2 (quá ít) | 13 (quá ít) | 2 (quá ít) | 149 (rất ít) | 13,3% |

### 2.4 Chiều 3. Mục đích

Nền: 181.290 câu (mọi câu). Lệch: lệch nặng, nhãn nhiều nhất gấp 105 lần nhãn ít nhất; độ đều 0,82.

| Nhãn | Số câu | % mọi câu | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Đánh giá (dg) | 86.307 | 47,6 | đủ | 476 | chấm tốt (±0,04) |
| Hỏi (hoi) | 22.268 | 12,3 | đủ | 123 | chấm tốt (±0,07) |
| Thông tin (tt) | 20.980 | 11,6 | đủ | 116 | chấm tốt (±0,07) |
| Đề nghị (dn) | 14.400 | 7,9 | đủ | 79 | chấm được, sai số lớn (±0,09) |
| Bản thân (bt) | 23.127 | 12,8 | đủ | 128 | chấm tốt (±0,07) |
| Báo lỗi (bl) | 1.420 | 0,78 | đủ | 8 | không chấm riêng được (±0,26) |
| Tranh luận (tl) | 29.865 | 16,5 | đủ | 165 | chấm tốt (±0,06) |
| Đùa (dua) | 11.094 | 6,1 | đủ | 61 | chấm được, sai số lớn (±0,10) |
| Công kích (ck) | 14.371 | 7,9 | đủ | 79 | chấm được, sai số lớn (±0,09) |
| Minigame (mg) | 7.557 | 4,2 | đủ | 42 | chấm được, sai số lớn (±0,12) |
| Quảng cáo (qc) | 824 | 0,45 | ít | 4 | không chấm riêng được (±0,29) |
| Xã giao (xg) | 6.371 | 3,5 | đủ | 35 | chấm được, sai số lớn (±0,13) |
| Không xác định (x) | 6.887 | 3,8 | đủ | 38 | chấm được, sai số lớn (±0,13) |

### 2.5 Chiều 4. Thái độ (gộp mọi phần)

Nền: 109.503 câu (câu D). Lệch: lệch vừa, nhãn nhiều nhất gấp 4 lần nhãn ít nhất; độ đều 0,93.

| Nhãn | Số câu | % câu D | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Khen (+) | 43.763 | 40,0 | đủ | 241 | chấm tốt (±0,05) |
| Chê (-) | 36.684 | 33,5 | đủ | 202 | chấm tốt (±0,06) |
| So sánh (=) | 9.939 | 9,1 | đủ | 55 | chấm được, sai số lớn (±0,10) |
| Không đánh giá (0) | 36.265 | 33,1 | đủ | 200 | chấm tốt (±0,06) |

### 2.6 Chiều 5. Đã dùng máy

Nền: 181.290 câu (mọi câu). Lệch: lệch nặng, nhãn nhiều nhất gấp 11 lần nhãn ít nhất; độ đều 0,41.

| Nhãn | Số câu | % mọi câu | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Có (c) | 14.869 | 8,2 | đủ | 82 | chấm được, sai số lớn (±0,09) |
| Không rõ (k) | 166.421 | 91,8 | đủ | 918 | chấm tốt (±0,03) |

### 2.7 Chiều 6. Nhắc máy

Nền: 179.009 câu (câu còn phần máy). Lệch: khá cân bằng, nhãn nhiều nhất gấp 2 lần nhãn ít nhất; độ đều 0,91.

| Nhãn | Số câu | % câu còn phần máy | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Gọi tên máy (t) | 41.499 | 23,2 | đủ | 232 | chấm tốt (±0,05) |
| Chỉ hãng (h) | 39.827 | 22,2 | đủ | 222 | chấm tốt (±0,05) |
| Không nhắc (k) | 97.683 | 54,6 | đủ | 546 | chấm tốt (±0,03) |

### 2.8 Cờ tiếng Việt

Nền: 181.290 câu (mọi câu). Lệch: lệch nặng, nhãn nhiều nhất gấp 61 lần nhãn ít nhất; độ đều 0,12.

| Nhãn | Số câu | % mọi câu | Đủ để train | Dự kiến trong test | Chấm trên test |
|---|---|---|---|---|---|
| Có (co) | 178.380 | 98,4 | đủ | 984 | chấm tốt (±0,03) |
| Không (khong) | 2.910 | 1,6 | đủ | 16 | không chấm riêng được (±0,18) |

## 3. Lệch theo nguồn gán

Mỗi ô là tỉ lệ của nguồn đó. ↑ ↓ là cao hơn hay thấp hơn mức chung từ 1,5 lần; ↑↑ ↓↓ từ 2 lần. Nguồn dưới 500 câu không đánh dấu. Các lô chia theo video nên khác nhau một phần do nội dung; lệch lớn là chỗ cần xem lại prompt hay model, chưa phải bằng chứng nhãn sai. Ba dòng cuối là cờ chất lượng, không phải nhãn.

| Chỉ số | Chung | n08 (43.067) | gemini-3.5-flash-lite (41.589) | gemini:gemini-3.5-flash-lite (25.869) | n05 (18.490) | n01 (16.814) | gemini-4-hydrogen (12.107) | gemini-2.5-flash (8.417) | n03 (6.997) | n06 (6.511) | claude-sonnet-5-5 (999) | gemini-flash (430) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Liên quan: điện thoại (D) | 60,4% | 57,2% | 71,2% | 58,9% | 63,1% | 46,1% | 52,9% | 63,2% | 62,6% | 56,5% | 56,5% | 59,1% |
| Liên quan: ngữ cảnh (N) | 20,3% | 17,6% | 15,0% | 26,0% | 5,5% ↓↓ | 44,4% ↑↑ | 32,5% ↑ | 12,3% ↓ | 9,0% ↓↓ | 27,0% | 27,7% | 27,4% |
| Liên quan: người bình luận (B) | 11,3% | 19,9% ↑ | 9,8% | 9,2% | 3,0% ↓↓ | 4,6% ↓↓ | 8,6% | 15,5% | 15,0% | 11,1% | 6,2% ↓ | 9,8% |
| Liên quan: không liên quan (L) | 1,8% | 2,3% | 1,4% | 2,2% | 0,63% ↓↓ | 1,1% ↓ | 1,4% | 3,4% ↑ | 2,2% | 2,9% ↑ | 0,90% | 0,93% |
| Liên quan: không xác định (X) | 6,2% | 3,1% ↓ | 2,6% ↓↓ | 3,6% ↓ | 27,8% ↑↑ | 3,8% ↓ | 4,5% | 5,6% | 11,1% ↑ | 2,4% ↓↓ | 8,7% | 2,8% |
| Câu D nói từ hai phần trở lên — trên câu D | 25,2% | 20,1% | 16,8% ↓ | 18,1% | 43,9% ↑ | 37,9% ↑ | 35,6% | 31,2% | 32,1% | 34,5% | 20,7% | 49,6% |
| Câu D chỉ nói cả máy (mc) — trên câu D | 13,8% | 16,6% | 16,6% | 14,8% | 3,2% ↓↓ | 8,4% ↓ | 11,5% | 12,5% | 22,4% ↑ | 9,2% | 6,6% ↓↓ | 9,1% |
| Câu D có khen (+) — trên câu D | 40,0% | 40,7% | 43,5% | 50,4% | 34,1% | 33,9% | 32,3% | 38,4% | 24,1% ↓ | 31,1% | 24,3% ↓ | 37,4% |
| Câu D có chê (-) — trên câu D | 33,5% | 37,4% | 38,3% | 35,2% | 23,6% | 26,4% | 34,0% | 34,3% | 13,3% ↓↓ | 31,4% | 29,3% | 34,3% |
| Câu D có so sánh (=) — trên câu D | 9,1% | 11,8% | 9,2% | 7,8% | 3,9% ↓↓ | 3,8% ↓↓ | 14,0% ↑ | 5,1% ↓ | 14,3% ↑ | 11,8% | 11,0% | 26,8% |
| Câu D có phần không đánh giá (0) — trên câu D | 33,1% | 21,3% ↓ | 18,5% ↓ | 17,8% ↓ | 66,9% ↑↑ | 56,0% ↑ | 45,8% | 45,8% | 69,0% ↑↑ | 51,7% ↑ | 47,9% | 49,6% |
| Mục đích: đánh giá (dg) | 47,6% | 49,2% | 54,2% | 47,7% | 51,0% | 32,4% | 42,6% | 49,7% | 33,8% | 47,0% | 38,6% | 50,5% |
| Mục đích: hỏi (hoi) | 12,3% | 12,2% | 11,0% | 10,0% | 15,0% | 11,8% | 13,3% | 16,8% | 10,5% | 16,6% | 17,3% | 14,7% |
| Mục đích: thông tin (tt) | 11,6% | 12,0% | 12,1% | 6,9% ↓ | 6,0% ↓ | 10,4% | 12,1% | 13,2% | 37,2% ↑↑ | 11,2% | 16,0% | 11,9% |
| Mục đích: tranh luận (tl) | 16,5% | 13,3% | 22,3% | 18,3% | 6,7% ↓↓ | 13,4% | 19,0% | 29,1% ↑ | 2,7% ↓↓ | 23,4% | 10,0% ↓ | 22,1% |
| Mục đích: bản thân (bt) | 12,8% | 12,8% | 13,6% | 12,9% | 13,5% | 9,1% | 14,1% | 17,2% | 3,7% ↓↓ | 15,6% | 10,6% | 19,3% |
| Mục đích: xã giao (xg) | 3,5% | 3,5% | 2,8% | 4,1% | 3,3% | 5,1% | 4,2% | 1,6% ↓↓ | 1,3% ↓↓ | 5,3% ↑ | 2,1% ↓ | 5,3% |
| Đã dùng máy: có (c) | 8,2% | 9,1% | 7,6% | 7,6% | 5,2% ↓ | 16,1% ↑ | 6,7% | 6,4% | 4,7% ↓ | 6,1% | 3,4% ↓↓ | 10,7% |
| Nhắc máy: gọi tên (t) | 23,8% | 27,0% | 21,2% | 23,3% | 22,3% | 20,6% | 25,6% | 30,4% | 17,3% | 26,7% | 28,6% | 33,5% |
| Nhắc máy: chỉ hãng (h) | 22,2% | 30,1% | 25,6% | 19,4% | 21,2% | 12,9% ↓ | 14,7% ↓ | 14,6% ↓ | 18,7% | 16,4% | 9,7% ↓↓ | 14,2% |
| LLM tự ghi chưa chắc | 1,8% | 0,06% ↓↓ | 1,3% | 0,27% ↓↓ | 2,5% | 3,1% ↑ | 13,4% ↑↑ | 0,13% ↓↓ | 0,0% ↓↓ | 0,60% ↓↓ | 1,6% | 15,1% |
| Có cờ nghi vấn khi làm sạch | 19,6% | 17,2% | 24,7% | 22,1% | 6,4% ↓↓ | 23,5% | 19,4% | 29,5% ↑ | 3,0% ↓↓ | 25,0% | 11,4% ↓ | 23,7% |
| Sai phần máy, đã bỏ phần máy | 1,3% | 0,00% ↓↓ | 2,0% ↑ | 0,07% ↓↓ | 0,33% ↓↓ | 0,0% ↓↓ | 0,03% ↓↓ | 11,3% ↑↑ | 0,0% ↓↓ | 6,2% ↑↑ | 0,70% | 0,0% |

## 4. Độ phủ so với kho

Kho: 473.739 câu có chữ, 4.682 video. Đã gán: 181.290 câu (38,3%).

### 4.1 Theo lô chia việc

| Lô | Câu trong kho | Đã gán | Độ phủ | Nguồn gán |
|---|---|---|---|---|
| n01 | 43.068 | 16.814 | 39,0% | n01 (16.814) |
| n02 | 43.068 | 12.537 | 29,1% | gemini-4-hydrogen (12.107), gemini-flash (430) |
| n03 | 43.067 | 6.997 | 16,2% | n03 (6.997) |
| n04 | 43.067 | 0 | 0,0% | — |
| n05 | 43.067 | 18.490 | 42,9% | n05 (18.490) |
| n06 | 43.067 | 6.511 | 15,1% | n06 (6.511) |
| n07 | 43.067 | 9.416 | 21,9% | gemini-2.5-flash (8.417), claude-sonnet-5-5 (999) |
| n08 | 43.067 | 43.067 | 100,0% | n08 (43.067) |
| n09 | 43.067 | 25.869 | 60,1% | gemini:gemini-3.5-flash-lite (25.869) |
| n10 | 43.067 | 41.589 | 96,6% | gemini-3.5-flash-lite (41.589) |
| n11 | 43.067 | 0 | 0,0% | — |

### 4.2 Theo video

| Độ phủ của video | Số video | Câu trong kho | Đã gán |
|---|---|---|---|
| chưa có câu nào | 2.938 | 261.684 | 0 |
| dưới 50% | 163 | 26.376 | 2.937 |
| 50–94% | 249 | 44.130 | 37.702 |
| từ 95% | 1.332 | 141.549 | 140.651 |

### 4.3 Hãng

| Nhóm | Câu trong kho | % kho | Đã gán | % nhãn | Độ phủ | Hệ số đại diện | Đánh giá |
|---|---|---|---|---|---|---|---|
| Samsung | 181.523 | 38,3 | 67.882 | 37,4 | 37,4% | 0,98 | đúng tỉ lệ |
| Apple | 141.980 | 30,0 | 65.112 | 35,9 | 45,9% | 1,20 | đúng tỉ lệ |
| Xiaomi | 72.557 | 15,3 | 25.714 | 14,2 | 35,4% | 0,93 | đúng tỉ lệ |
| Vivo | 22.093 | 4,7 | 4.679 | 2,6 | 21,2% | 0,55 | thiếu |
| Oppo | 15.766 | 3,3 | 4.100 | 2,3 | 26,0% | 0,68 | thiếu |
| Huawei | 12.568 | 2,7 | 4.000 | 2,2 | 31,8% | 0,83 | đúng tỉ lệ |
| Google | 12.394 | 2,6 | 4.089 | 2,3 | 33,0% | 0,86 | đúng tỉ lệ |
| ngoài danh mục | 7.087 | 1,5 | 3.513 | 1,9 | 49,6% | 1,30 | thừa |
| Realme | 2.666 | 0,56 | 619 | 0,34 | 23,2% | 0,61 | nhóm nhỏ, không xét |
| LG | 2.168 | 0,46 | 843 | 0,46 | 38,9% | 1,02 | nhóm nhỏ, không xét |
| HTC | 1.554 | 0,33 | 448 | 0,25 | 28,8% | 0,75 | nhóm nhỏ, không xét |
| OnePlus | 647 | 0,14 | 153 | 0,08 | 23,6% | 0,62 | nhóm nhỏ, không xét |
| Sony | 492 | 0,10 | 138 | 0,08 | 28,0% | 0,73 | nhóm nhỏ, không xét |
| Honor | 244 | 0,05 | 0 | 0,0 | 0,0% | 0,00 | nhóm nhỏ, không xét |

### 4.4 Đời máy (năm ra mắt)

| Nhóm | Câu trong kho | % kho | Đã gán | % nhãn | Độ phủ | Hệ số đại diện | Đánh giá |
|---|---|---|---|---|---|---|---|
| 2016 trở về trước | 32.917 | 6,9 | 15.874 | 8,8 | 48,2% | 1,26 | thừa |
| 2017–2019 | 88.520 | 18,7 | 38.579 | 21,3 | 43,6% | 1,14 | đúng tỉ lệ |
| 2020–2022 | 143.471 | 30,3 | 69.525 | 38,4 | 48,5% | 1,27 | thừa |
| 2023 trở đi | 201.744 | 42,6 | 53.799 | 29,7 | 26,7% | 0,70 | thiếu |
| ngoài danh mục | 7.087 | 1,5 | 3.513 | 1,9 | 49,6% | 1,30 | thừa |

### 4.5 Thời điểm bình luận so với ngày ra mắt máy của video

| Nhóm | Câu trong kho | % kho | Đã gán | % nhãn | Độ phủ | Hệ số đại diện | Đánh giá |
|---|---|---|---|---|---|---|---|
| trước ngày ra mắt | 941 | 0,20 | 528 | 0,29 | 56,1% | 1,47 | nhóm nhỏ, không xét |
| 0–6 ngày | 180.609 | 38,1 | 73.484 | 40,5 | 40,7% | 1,06 | đúng tỉ lệ |
| 7–29 ngày | 285.000 | 60,2 | 103.723 | 57,2 | 36,4% | 0,95 | đúng tỉ lệ |
| 30–89 ngày | 102 | 0,02 | 42 | 0,02 | 41,2% | 1,08 | nhóm nhỏ, không xét |
| không rõ ngày | 7.087 | 1,5 | 3.513 | 1,9 | 49,6% | 1,30 | thừa |

### 4.6 Reply hay bình luận gốc

| Nhóm | Câu trong kho | % kho | Đã gán | % nhãn | Độ phủ | Hệ số đại diện | Đánh giá |
|---|---|---|---|---|---|---|---|
| bình luận gốc | 271.338 | 57,3 | 107.269 | 59,2 | 39,5% | 1,03 | đúng tỉ lệ |
| reply | 202.401 | 42,7 | 74.021 | 40,8 | 36,6% | 0,96 | đúng tỉ lệ |

### 4.7 Độ dài câu (số từ sau làm sạch)

| Nhóm | Câu trong kho | % kho | Đã gán | % nhãn | Độ phủ | Hệ số đại diện | Đánh giá |
|---|---|---|---|---|---|---|---|
| 1–2 từ | 26.180 | 5,5 | 10.189 | 5,6 | 38,9% | 1,02 | đúng tỉ lệ |
| 3–5 từ | 62.945 | 13,3 | 24.484 | 13,5 | 38,9% | 1,02 | đúng tỉ lệ |
| 6–15 từ | 219.064 | 46,2 | 85.246 | 47,0 | 38,9% | 1,02 | đúng tỉ lệ |
| 16–40 từ | 132.956 | 28,1 | 49.479 | 27,3 | 37,2% | 0,97 | đúng tỉ lệ |
| trên 40 từ | 32.594 | 6,9 | 11.892 | 6,6 | 36,5% | 0,95 | đúng tỉ lệ |

### 4.8 Theo máy của video

Số máy theo độ phủ: chưa có câu nào: 22; dưới 10%: 17; 10–49%: 63; từ 50%: 46.
Số máy theo số câu D đã gán: từ 1.000: 32; 300–999: 34; 100–299: 32; 1–99: 23; 0: 27.

| Máy | Hãng | Ra mắt | Câu trong kho | Đã gán | Độ phủ | Câu D đã gán |
|---|---|---|---|---|---|---|
| ip14prm | Apple | 2022-09-16 | 22.007 | 10.710 | 48,7% | 5.638 |
| s20ultra | Samsung | 2020-02-11 | 19.207 | 9.737 | 50,7% | 3.754 |
| ip15prm | Apple | 2023-09-12 | 17.514 | 6.060 | 34,6% | 4.033 |
| s23u | Samsung | 2023-02-02 | 17.019 | 7.120 | 41,8% | 4.982 |
| ip13prm | Apple | 2021-09-24 | 15.137 | 9.047 | 59,8% | 4.983 |
| ipx | Apple | 2017-11-03 | 14.302 | 7.017 | 49,1% | 3.627 |
| ip17prm | Apple | 2025-09-15 | 14.196 | 3.935 | 27,7% | 2.552 |
| ip11pro | Apple | 2019-09-20 | 13.516 | 9.567 | 70,8% | 5.910 |
| s24u | Samsung | 2024-01-17 | 13.378 | 3.001 | 22,4% | 1.904 |
| s25u | Samsung | 2025-01-22 | 12.363 | 6.196 | 50,1% | 4.314 |
| s10plus | Samsung | 2019-02-20 | 12.098 | 970 | 8,0% | 557 |
| note7 | Samsung | 2016-08-02 | 11.579 | 2.895 | 25,0% | 1.525 |
| ip12prm | Apple | 2020-11-13 | 11.347 | 7.935 | 69,9% | 5.052 |
| note10plus | Samsung | 2019-08-07 | 11.184 | 3.231 | 28,9% | 2.116 |
| ip16prm | Apple | 2024-09-09 | 10.005 | 481 | 4,8% | 320 |
| ip7 | Apple | 2016-09-16 | 9.879 | 5.182 | 52,5% | 2.708 |
| note8 | Samsung | 2017-09-15 | 9.614 | 4.930 | 51,3% | 1.388 |
| xiaomi17promax | Xiaomi | 2025-09-25 | 9.246 | 362 | 3,9% | 224 |
| zfold3 | Samsung | 2021-08-11 | 9.125 | 2.161 | 23,7% | 1.318 |
| s8 | Samsung | 2017-04-21 | 8.362 | 4.962 | 59,3% | 3.050 |
| s26u | Samsung | 2026-02-25 | 8.041 | 2.155 | 26,8% | 1.508 |
| ip18prm | Apple | 2026-09-15 | 7.906 | 1.957 | 24,8% | 1.214 |
| mi11 | Xiaomi | 2020-12-28 | 7.747 | 5.472 | 70,6% | 3.785 |
| xiaomi14tpro | Xiaomi | 2024-09-26 | 5.928 | 504 | 8,5% | 348 |
| ip8 | Apple | 2017-09-22 | 5.134 | 2.663 | 51,9% | 1.216 |
| vivox200pro | Vivo | 2024-10-14 | 5.134 | 769 | 15,0% | 551 |
| a52 | Samsung | 2021-03-17 | 5.088 | 1.206 | 23,7% | 753 |
| vivox300pro | Vivo | 2025-10-13 | 4.986 | 1.610 | 32,3% | 1.155 |
| xiaomi14u | Xiaomi | 2024-02-22 | 4.876 | 2.756 | 56,5% | 2.067 |
| s7edge | Samsung | 2016-03-11 | 4.735 | 4.058 | 85,7% | 2.105 |
| xiaomi15u | Xiaomi | 2025-02-25 | 4.576 | 1.340 | 29,3% | 953 |
| mate30pro | Huawei | 2019-09-19 | 4.454 | 613 | 13,8% | 282 |
| mi11ultra | Xiaomi | 2021-03-29 | 4.337 | 3.299 | 76,1% | 2.292 |
| zfold7 | Samsung | 2025-07-09 | 4.328 | 1.175 | 27,1% | 821 |
| vivox200ultra | Vivo | 2025-04-21 | 4.311 | 889 | 20,6% | 582 |
| zfold5 | Samsung | 2023-07-26 | 4.242 | 518 | 12,2% | 354 |
| pixel6pro | Google | 2021-10-19 | 4.232 | 2.093 | 49,5% | 1.424 |
| zfold4 | Samsung | 2022-08-10 | 4.206 | 592 | 14,1% | 305 |
| s22u | Samsung | 2022-02-25 | 3.962 | 2.649 | 66,9% | 1.526 |
| note20u | Samsung | 2020-08-21 | 3.709 | 2.302 | 62,1% | 1.697 |
| mi10pro | Xiaomi | 2020-02-13 | 3.647 | 220 | 6,0% | 176 |
| findx9pro | Oppo | 2025-10-16 | 3.549 | 510 | 14,4% | 377 |
| xiaomi13pro | Xiaomi | 2022-12-11 | 3.446 | 1.521 | 44,1% | 944 |
| galaxya56 | Samsung | 2025-03-02 | 3.214 | 199 | 6,2% | 137 |
| redminote14pro | Xiaomi | 2024-09-26 | 3.179 | 827 | 26,0% | 560 |
| s21u | Samsung | 2021-01-29 | 3.151 | 2.101 | 66,7% | 1.185 |
| redminote13pro | Xiaomi | 2023-09-21 | 2.863 | 1.130 | 39,5% | 889 |
| p40pro | Huawei | 2020-03-26 | 2.778 | 2.332 | 83,9% | 1.674 |
| galaxya55 | Samsung | 2024-03-11 | 2.766 | 282 | 10,2% | 241 |
| xiaomi12u | Xiaomi | 2022-07-04 | 2.750 | 2.035 | 74,0% | 1.495 |
| vivov21 | Vivo | 2021-04-27 | 2.711 | 193 | 7,1% | 148 |
| mi8 | Xiaomi | 2018-05-31 | 2.689 | 1.549 | 57,6% | 862 |
| findx9ultra | Oppo | 2026-04-21 | 2.677 | 325 | 12,1% | 226 |
| ip8|note8 | ngoài danh mục | — | 2.641 | 1.717 | 65,0% | 1.055 |
| xiaomi14 | Xiaomi | 2023-10-26 | 2.476 | 185 | 7,5% | 127 |
| vivox300ultra | Vivo | 2026-03-30 | 2.370 | 419 | 17,7% | 263 |
| pixel9pro | Google | 2024-08-13 | 2.365 | 445 | 18,8% | 338 |
| xiaomi13u | Xiaomi | 2023-04-18 | 2.355 | 988 | 42,0% | 735 |
| xiaomi17u | Xiaomi | 2025-12-25 | 2.309 | 135 | 5,8% | 82 |
| galaxya54 | Samsung | 2023-03-15 | 2.229 | 1.033 | 46,3% | 728 |
| findn5 | Oppo | 2025-02-20 | 2.022 | 488 | 24,1% | 326 |
| xiaomi12pro | Xiaomi | 2021-12-28 | 1.991 | 332 | 16,7% | 225 |
| p50pro | Huawei | 2021-07-29 | 1.762 | 203 | 11,5% | 91 |
| findx8ultra | Oppo | 2025-04-10 | 1.755 | 316 | 18,0% | 207 |
| note5 | Samsung | 2015-08-21 | 1.731 | 1.102 | 63,7% | 534 |
| pixel8pro | Google | 2023-10-04 | 1.685 | 554 | 32,9% | 363 |
| lgv30 | LG | 2017-08-31 | 1.666 | 776 | 46,6% | 521 |
| pixel7pro | Google | 2022-10-06 | 1.581 | 198 | 12,5% | 142 |
| xiaomi18promax | Xiaomi | 2026-09-23 | 1.574 | 185 | 11,8% | 96 |
| htcu11 | HTC | 2017-05-16 | 1.554 | 448 | 28,8% | 257 |
| mi11lite | Xiaomi | 2021-03-29 | 1.475 | 268 | 18,2% | 198 |
| reno5 | Oppo | 2020-12-30 | 1.459 | 911 | 62,4% | 587 |
| realmegt7pro | Realme | 2024-11-04 | 1.405 | 397 | 28,3% | 264 |
| galaxys24fe | Samsung | 2024-09-26 | 1.377 | 443 | 32,2% | 389 |
| findx2pro | Oppo | 2020-03-06 | 1.360 | 609 | 44,8% | 380 |
| s9plus | Samsung | 2018-03-16 | 1.300 | 590 | 45,4% | 340 |
| findx3pro | Oppo | 2021-03-11 | 1.262 | 304 | 24,1% | 206 |
| galaxya34 | Samsung | 2023-03-15 | 1.215 | 599 | 49,3% | 449 |
| xiaomi15pro | Xiaomi | 2024-10-29 | 1.144 | 495 | 43,3% | 375 |
| note4 | Samsung | 2014-10-17 | 1.129 | 920 | 81,5% | 414 |
| pixel10pro | Google | 2025-08-20 | 1.100 | 696 | 63,3% | 553 |
| ip6 | Apple | 2014-09-19 | 1.037 | 558 | 53,8% | 337 |
| pura70ultra | Huawei | 2024-04-18 | 990 | 186 | 18,8% | 136 |
| mi5 | Xiaomi | 2016-03-01 | 989 | 668 | 67,5% | 364 |
| mate60pro | Huawei | 2023-08-29 | 952 | 488 | 51,3% | 373 |
| vivox500pro | Vivo | 2026-09-21 | 943 | 351 | 37,2% | 259 |
| mi10ultra | Xiaomi | 2020-08-11 | 937 | 53 | 5,7% | 36 |
| pura80ultra | Huawei | 2025-06-11 | 903 | 174 | 19,3% | 143 |
| galaxys24fe|xiaomi14tpro | ngoài danh mục | — | 898 | 0 | 0,0% | 0 |
| findx6pro | Oppo | 2023-03-21 | 851 | 211 | 24,8% | 152 |
| redminote10pro | Xiaomi | 2021-03-24 | 793 | 699 | 88,1% | 539 |
| minote10 | Xiaomi | 2019-11-06 | 732 | 353 | 48,2% | 271 |
| lgv30|note8 | ngoài danh mục | — | 673 | 352 | 52,3% | 242 |
| oneplus10pro | OnePlus | 2022-01-11 | 647 | 153 | 23,6% | 92 |
| ip11pro|mate30pro | ngoài danh mục | — | 638 | 420 | 65,8% | 251 |
| realmegt8pro | Realme | 2025-10-21 | 606 | 169 | 27,9% | 123 |
| note7fe | Samsung | 2017-07-07 | 604 | 471 | 78,0% | 232 |
| pixel4xl | Google | 2019-10-15 | 578 | 31 | 5,4% | 25 |
| s5 | Samsung | 2014-04-11 | 567 | 284 | 50,1% | 167 |
| lgg3 | LG | 2014-05-28 | 502 | 67 | 13,3% | 32 |
| mi6 | Xiaomi | 2017-04-28 | 498 | 338 | 67,9% | 184 |
| vivoxfold5 | Vivo | 2025-06-25 | 498 | 312 | 62,7% | 196 |
| xperiaz3 | Sony | 2014-09-03 | 492 | 138 | 28,0% | 80 |
| mate40pro | Huawei | 2020-10-22 | 460 | 0 | 0,0% | 0 |
| vivoX100p | Vivo | 2023-11-13 | 381 | 43 | 11,3% | 33 |
| x90proplus | Vivo | 2022-11-22 | 358 | 93 | 26,0% | 74 |
| realme11pro | Realme | 2023-05-10 | 341 | 28 | 8,2% | 23 |
| findx8ultra|vivox200ultra | ngoài danh mục | — | 326 | 3 | 0,92% | 0 |
| oppofindX8p | Oppo | 2024-10-24 | 282 | 201 | 71,3% | 143 |
| mi10pro|s20ultra | ngoài danh mục | — | 278 | 0 | 0,0% | 0 |
| pixelxl | Google | 2016-10-04 | 277 | 2 | 0,72% | 0 |
| galaxya34|galaxya54 | ngoài danh mục | — | 273 | 159 | 58,2% | 121 |
| x70proplus | Vivo | 2021-09-09 | 271 | 0 | 0,0% | 0 |
| pixel11pro | Google | 2026-08-12 | 265 | 0 | 0,0% | 0 |
| findx5pro | Oppo | 2022-02-24 | 224 | 97 | 43,3% | 61 |
| pixel2xl | Google | 2017-10-04 | 224 | 70 | 31,2% | 40 |
| findx7u | Oppo | 2024-01-08 | 219 | 102 | 46,6% | 84 |
| a52|redminote10pro | ngoài danh mục | — | 205 | 182 | 88,8% | 153 |
| ip18prm|xiaomi18promax | ngoài danh mục | — | 203 | 150 | 73,9% | 72 |
| ip16prm|xiaomi14tpro | ngoài danh mục | — | 170 | 0 | 0,0% | 0 |
| realmegt2pro | Realme | 2022-01-04 | 169 | 0 | 0,0% | 0 |
| p60pro | Huawei | 2023-03-23 | 162 | 3 | 1,9% | 0 |
| honormagicv5 | Honor | 2025-07-02 | 145 | 0 | 0,0% | 0 |
| note8|pixel2xl | ngoài danh mục | — | 136 | 123 | 90,4% | 87 |
| ip14prm|pixel7pro | ngoài danh mục | — | 132 | 132 | 100,0% | 103 |
| ip6|xperiaz3 | ngoài danh mục | — | 122 | 122 | 100,0% | 98 |
| realme13proplus | Realme | 2024-07-30 | 121 | 25 | 20,7% | 12 |
| ip18prm|vivox500pro | ngoài danh mục | — | 114 | 1 | 0,88% | 0 |
| matex6 | Huawei | 2024-11-26 | 106 | 1 | 0,94% | 0 |
| honor400 | Honor | 2025-05-22 | 98 | 0 | 0,0% | 0 |
| htcu11|s8 | ngoài danh mục | — | 95 | 95 | 100,0% | 41 |
| pixel7a | Google | 2023-05-10 | 87 | 0 | 0,0% | 0 |
| redminote14pro|xiaomi14tpro | ngoài danh mục | — | 85 | 0 | 0,0% | 0 |
| vivox50pro | Vivo | 2020-06-01 | 78 | 0 | 0,0% | 0 |
| reno13 | Oppo | 2024-11-25 | 70 | 0 | 0,0% | 0 |
| vivox80pro | Vivo | 2022-04-25 | 52 | 0 | 0,0% | 0 |
| ip15prm|redminote13pro | ngoài danh mục | — | 38 | 0 | 0,0% | 0 |
| ip6|note4 | ngoài danh mục | — | 26 | 25 | 96,2% | 22 |
| reno10 | Oppo | 2023-05-24 | 26 | 26 | 100,0% | 23 |
| mi6|s8 | ngoài danh mục | — | 18 | 18 | 100,0% | 14 |
| realme12proplus | Realme | 2024-01-29 | 17 | 0 | 0,0% | 0 |
| ip12prm|mate40pro | ngoài danh mục | — | 14 | 14 | 100,0% | 13 |
| reno10xzoom | Oppo | 2019-04-10 | 10 | 0 | 0,0% | 0 |
| realme8pro | Realme | 2021-03-24 | 5 | 0 | 0,0% | 0 |
| ipx|pixel2xl | ngoài danh mục | — | 2 | 0 | 0,0% | 0 |
| realme14proplus | Realme | 2025-01-16 | 2 | 0 | 0,0% | 0 |
| honor90 | Honor | 2023-05-29 | 1 | 0 | 0,0% | 0 |
| mate10pro | Huawei | 2017-10-16 | 1 | 0 | 0,0% | 0 |
