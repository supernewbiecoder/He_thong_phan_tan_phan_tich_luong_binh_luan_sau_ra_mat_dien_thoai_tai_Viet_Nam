# Đánh giá absa-phobert-v1.0 trên tập test người gán

> Mục đích: Điểm của `absa-phobert-v1.0` trên mẫu người gán của video test, sinh bằng `python -m src.models.evaluate` (eval-1.0); cập nhật lần cuối: 2026-11-27.

**Nguồn của file này (thêm ngày 28/11).** Đây là bản chép nguyên đầu ra của `evaluate.py` mà trưởng nhóm gửi, tên gốc `tom_tat_bert.md`, SHA-256 `c05e8a129eea28c5b4e5fbef62e9395f98fbabce8560533da80a75263d944b10`. Ngoài đoạn này, không sửa chữ hay số nào. Lần chấm chạy ở máy khác ngày 27/11. File đáp án `tmp/test_phobert/gold.jsonl` và file dự đoán không có trong repo.

**Đáp án có giống đáp án đã chấm TF-IDF không.** Hai file đáp án khác SHA-256 (`fea5a43d…` ở đây, `6e4e6eea…` ở [bản chấm TF-IDF](bao-cao-cham-test-tfidf.md)). Nhưng cột "Dương (đáp án, số câu)" của cả 14 nhãn chiều 2 trùng khớp từng số giữa hai file. Cùng 1.002 bình luận, 185 video, 23 tầng; cùng file mẫu (`e870c174…`) và file chia video (`637fda04…`). Vậy nhiều khả năng hai đáp án có cùng nhãn chiều 2, chỉ khác cách ghi file. Chưa loại hẳn được khả năng khác nhãn thái độ, vì cột thái độ đếm trên các cặp mà cả đáp án lẫn dự đoán đều có, nên phụ thuộc mô hình. Đọc cùng [đánh giá PhoBERT](bao-cao-danh-gia-phobert.md) và [kế hoạch, quyết định 13](../0-chung/ke-hoach.md#3-quyết-định).

## Dữ liệu

| Mục | Giá trị |
|---|---|
| Bình luận được chấm | 1002 (từ 185 video, 23 tầng) |
| Cặp (bình luận, nhãn chiều 2) cả hai bên có, dùng chấm thái độ | 829 |
| Bình luận không có dòng dự đoán (tính là dự đoán rỗng) | 0 |
| Bình luận đáp án bị bỏ | {} |
| Định dạng dự đoán | csv kc__ |
| Bootstrap | 1000 lần, seed 42, phân tầng, rút theo video |
| SHA-256 `gold` | `fea5a43d5ce1dc4f12ab7c657b18e411917d3493281738ddce8a6b2a7636d1da` (tmp/test_phobert/gold.jsonl) |
| SHA-256 `pred` | `3b147996f64cf4adca7b1348bdc8d3c7eef58c586f7d00722ee3698979a43cb9` (tmp/test_phobert/phobert_pred.csv) |
| SHA-256 `split` | `637fda04b8b63ea2c8e48db5ff8068097eb5d852dfdbcdeaa55fbacca33a2861` (data/labels/split.json) |
| SHA-256 `mau` | `e870c174386d31eeb2e437fba95ebb0f2839de16317d14d9e1c2a41ac2f6dad5` (data/labels/mau_gop.jsonl) |

TS: trọng số tầng N_h/n_h. Mỗi video góp tối đa 15 câu vào mẫu nên trọng số chỉ gần đúng (đặc tả gán nhãn mục 4). Ô F1 '—': nhãn không có dương ở cả đáp án lẫn dự đoán. Không có khoảng [ ]: dưới 90% lần rút tính được chỉ số (nhãn dồn vào ít video), không báo khoảng.

## Nhãn chiều 2

| Nhãn chiều 2 | Dương (đáp án, số câu) | Precision có TS | Recall có TS | F1 có TS [CI 95%] | F1 không TS [CI 95%] |
|---|---|---|---|---|---|
| `pin_sac` (Pin & sạc) | 66 | 0.861 | 0.846 | 0.854 [0.760; 0.938] | 0.885 [0.828; 0.935] |
| `man_hinh` (Màn hình) | 72 | 0.866 | 0.756 | 0.807 [0.726; 0.891] | 0.815 [0.743; 0.879] |
| `hieu_nang` (Hiệu năng (gồm nóng máy)) | 96 | 0.789 | 0.929 | 0.853 [0.782; 0.912] | 0.860 [0.807; 0.906] |
| `camera` (Camera) | 72 | 0.786 | 0.856 | 0.819 [0.734; 0.891] | 0.824 [0.745; 0.883] |
| `thiet_ke` (Thiết kế) | 89 | 0.711 | 0.857 | 0.777 [0.694; 0.857] | 0.791 [0.720; 0.854] |
| `do_ben` (Độ bền) | 31 | 0.470 | 0.766 | 0.583 [0.395; 0.764] | 0.696 [0.556; 0.818] |
| `phan_mem` (Phần mềm) | 105 | 0.762 | 0.694 | 0.726 [0.649; 0.812] | 0.745 [0.673; 0.813] |
| `phan_cung_khac` (Phần cứng khác (gồm loa, mic, phụ kiện)) | 71 | 0.664 | 0.665 | 0.665 [0.555; 0.755] | 0.662 [0.560; 0.746] |
| `gia` (Giá) | 106 | 0.839 | 0.782 | 0.810 [0.737; 0.878] | 0.794 [0.732; 0.850] |
| `mua_ban` (Mua bán) | 146 | 0.649 | 0.600 | 0.624 [0.539; 0.703] | 0.646 [0.578; 0.707] |
| `bao_hanh_sua_chua` (Bảo hành & sửa chữa) | 37 | 0.601 | 0.456 | 0.518 [0.335; 0.742] | 0.750 [0.610; 0.857] |
| `may_chung` (Cả máy (không nêu phần nào)) | 173 | 0.674 | 0.613 | 0.642 [0.559; 0.717] | 0.630 [0.572; 0.682] |
| `hang_nguoi_dung` (Hãng & người dùng) | 101 | 0.629 | 0.430 | 0.511 [0.397; 0.609] | 0.497 [0.395; 0.590] |
| `khac` (Khác) | 0 | 0.000 | — | 0.000 [0.000; 0.000] | 0.000 [0.000; 0.000] |
| **Macro-F1** | | | | 0.656 [0.629; 0.684] | 0.685 [0.664; 0.704] |
| **Micro-F1** | | | | 0.718 [0.695; 0.742] | 0.724 [0.705; 0.743] |

## Thái độ (trên cặp cả hai bên có)

| Thái độ | Dương (đáp án, số câu) | Precision có TS | Recall có TS | F1 có TS [CI 95%] | F1 không TS [CI 95%] |
|---|---|---|---|---|---|
| `tich_cuc` (Khen) | 200 | 0.480 | 0.871 | 0.619 [0.558; 0.675] | 0.607 [0.554; 0.655] |
| `tieu_cuc` (Chê) | 220 | 0.599 | 0.854 | 0.704 [0.647; 0.755] | 0.719 [0.672; 0.761] |
| `so_sanh` (So sánh) | 121 | 0.711 | 0.498 | 0.586 [0.466; 0.681] | 0.522 [0.422; 0.613] |
| `khong_danh_gia` (Không đánh giá) | 377 | 0.850 | 0.772 | 0.809 [0.765; 0.849] | 0.816 [0.776; 0.850] |
| **Macro-F1** | | | | 0.679 [0.642; 0.712] | 0.666 [0.636; 0.694] |
| **Micro-F1** | | | | 0.702 [0.672; 0.731] | 0.701 [0.674; 0.727] |

## Ma trận nhầm lẫn tổ hợp thái độ (số cặp; có trọng số trong ngoặc)

Hàng là đáp án, cột là dự đoán.

| Đáp án \ Dự đoán | khong_danh_gia | so_sanh | so_sanh+khong_danh_gia | tich_cuc | tich_cuc+khong_danh_gia | tich_cuc+so_sanh | tich_cuc+so_sanh+khong_danh_gia | tich_cuc+tieu_cuc | tich_cuc+tieu_cuc+khong_danh_gia | tich_cuc+tieu_cuc+so_sanh | tich_cuc+tieu_cuc+so_sanh+khong_danh_gia | tieu_cuc | tieu_cuc+khong_danh_gia | tieu_cuc+so_sanh | tieu_cuc+so_sanh+khong_danh_gia |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| khong_danh_gia | 181 (4086.4) | 1 (34.1) | 10 (177.2) | 36 (707.1) | 68 (1522.2) | 1 (11.9) | 1 (31.2) | 7 (119.8) | 7 (138.3) | 0 | 0 | 30 (752.2) | 23 (520.3) | 1 (33.6) | 0 |
| so_sanh | 4 (74.9) | 9 (366.8) | 3 (70.6) | 29 (690.1) | 1 (11.9) | 15 (413.9) | 0 | 5 (59.2) | 0 | 4 (127.4) | 1 (29.3) | 11 (253.0) | 0 | 8 (140.7) | 1 (31.2) |
| tich_cuc | 3 (68.7) | 2 (44.4) | 0 | 109 (2717.0) | 5 (97.4) | 3 (56.4) | 0 | 15 (288.4) | 1 (34.1) | 1 (11.9) | 0 | 3 (70.5) | 0 | 0 | 1 (31.2) |
| tich_cuc+khong_danh_gia | 0 | 0 | 0 | 2 (95.0) | 0 | 0 | 0 | 0 | 0 | 1 (11.9) | 0 | 0 | 0 | 0 | 0 |
| tich_cuc+so_sanh | 0 | 1 (30.5) | 0 | 2 (12.9) | 0 | 0 | 0 | 0 | 0 | 1 (11.9) | 0 | 0 | 0 | 0 | 0 |
| tich_cuc+so_sanh+khong_danh_gia | 0 | 0 | 0 | 1 (29.3) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 (33.6) | 0 |
| tich_cuc+tieu_cuc | 2 (59.0) | 0 | 0 | 8 (231.1) | 1 (29.3) | 1 (35.6) | 0 | 14 (256.9) | 0 | 5 (126.4) | 0 | 7 (189.0) | 0 | 0 | 0 |
| tich_cuc+tieu_cuc+khong_danh_gia | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 (5.0) | 0 | 0 | 0 | 0 | 0 | 0 |
| tich_cuc+tieu_cuc+so_sanh | 0 | 0 | 0 | 1 (13.9) | 0 | 0 | 0 | 2 (43.1) | 0 | 2 (59.8) | 0 | 4 (92.5) | 0 | 0 | 0 |
| tieu_cuc | 5 (130.5) | 0 | 1 (1.0) | 5 (90.5) | 1 (26.1) | 0 | 0 | 13 (288.1) | 2 (14.3) | 0 | 0 | 110 (2091.4) | 15 (438.5) | 0 | 0 |
| tieu_cuc+khong_danh_gia | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 (90.0) | 1 (5.0) | 0 | 0 |
| tieu_cuc+so_sanh | 0 | 0 | 0 | 1 (27.7) | 0 | 2 (45.5) | 0 | 2 (65.3) | 0 | 3 (99.0) | 0 | 5 (127.7) | 0 | 2 (31.1) | 0 |

Ma trận theo (máy của video, nhãn chiều 2): `nham_lan_may_khia_canh.csv` và `danh_gia.json`.
