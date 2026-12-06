# Đánh giá absa-tfidf-2.0 trên tập test người gán

> Mục đích: Điểm của `absa-tfidf-2.0` trên mẫu người gán của video test, sinh bằng `python -m src.models.evaluate` (eval-1.0); cập nhật lần cuối: 2026-12-04.

**Nguồn của file này (thêm ngày 06/12).** Đây là bản chép nguyên đầu ra của `evaluate.py` mà trưởng nhóm gửi, tên gốc `tom_tat (1).md`, SHA-256 `3e19ca9b93d751f141313e334ae8ce93454ff6f1f11df1e8d320a238964159be`. Ngoài đoạn này, không sửa chữ hay số nào. Báo cáo của người làm mô hình: [bao-cao-absa-tfidf.md](bao-cao-absa-tfidf.md). Bảng so với PhoBERT: [bao-cao-cham-test-phobert.md](bao-cao-cham-test-phobert.md), và [kế hoạch, quyết định 13](../0-chung/ke-hoach.md#3-quyết-định).

## Dữ liệu

| Mục | Giá trị |
|---|---|
| Bình luận được chấm | 1002 (từ 185 video, 23 tầng) |
| Cặp (bình luận, nhãn chiều 2) cả hai bên có, dùng chấm thái độ | 712 |
| Bình luận không có dòng dự đoán (tính là dự đoán rỗng) | 0 |
| Bình luận đáp án bị bỏ | {} |
| Định dạng dự đoán | noi_ve |
| Bootstrap | 1000 lần, seed 42, phân tầng, rút theo video |
| SHA-256 `gold` | `6e4e6eea6b1d1641f36af5354d2c0343b9691a62d851e03b3ad04779405822ac` (data/labels/nhan_binh_luan.jsonl) |
| SHA-256 `pred` | `283dda29b85669d17f5d71b187d9e37c37c95b31d7aaf5b5fad176736f452fcc` (data/models/absa_tfidf/test_predictions.jsonl) |
| SHA-256 `split` | `637fda04b8b63ea2c8e48db5ff8068097eb5d852dfdbcdeaa55fbacca33a2861` (data/labels/split.json) |
| SHA-256 `mau` | `e870c174386d31eeb2e437fba95ebb0f2839de16317d14d9e1c2a41ac2f6dad5` (data/labels/mau_gop.jsonl) |

TS: trọng số tầng N_h/n_h. Mỗi video góp tối đa 15 câu vào mẫu nên trọng số chỉ gần đúng (đặc tả gán nhãn mục 4). Ô F1 '—': nhãn không có dương ở cả đáp án lẫn dự đoán. Không có khoảng [ ]: dưới 90% lần rút tính được chỉ số (nhãn dồn vào ít video), không báo khoảng.

## Nhãn chiều 2

| Nhãn chiều 2 | Dương (đáp án, số câu) | Precision có TS | Recall có TS | F1 có TS [CI 95%] | F1 không TS [CI 95%] |
|---|---|---|---|---|---|
| `pin_sac` (Pin & sạc) | 66 | 0.843 | 0.632 | 0.722 [0.585; 0.829] | 0.741 [0.630; 0.827] |
| `man_hinh` (Màn hình) | 72 | 0.731 | 0.644 | 0.685 [0.552; 0.821] | 0.682 [0.573; 0.792] |
| `hieu_nang` (Hiệu năng (gồm nóng máy)) | 96 | 0.671 | 0.815 | 0.736 [0.651; 0.813] | 0.747 [0.677; 0.809] |
| `camera` (Camera) | 72 | 0.777 | 0.748 | 0.762 [0.670; 0.837] | 0.769 [0.679; 0.841] |
| `thiet_ke` (Thiết kế) | 89 | 0.550 | 0.614 | 0.580 [0.474; 0.685] | 0.633 [0.540; 0.716] |
| `do_ben` (Độ bền) | 31 | 0.594 | 0.616 | 0.604 [0.409; 0.755] | 0.590 [0.435; 0.730] |
| `phan_mem` (Phần mềm) | 105 | 0.592 | 0.436 | 0.502 [0.396; 0.603] | 0.560 [0.468; 0.648] |
| `phan_cung_khac` (Phần cứng khác (gồm loa, mic, phụ kiện)) | 71 | 0.442 | 0.634 | 0.521 [0.397; 0.616] | 0.554 [0.447; 0.640] |
| `gia` (Giá) | 106 | 0.807 | 0.735 | 0.770 [0.688; 0.843] | 0.708 [0.641; 0.766] |
| `mua_ban` (Mua bán) | 146 | 0.643 | 0.596 | 0.619 [0.523; 0.694] | 0.595 [0.522; 0.657] |
| `bao_hanh_sua_chua` (Bảo hành & sửa chữa) | 37 | 0.930 | 0.364 | 0.523 [0.306; 0.730] | 0.632 [0.444; 0.767] |
| `may_chung` (Cả máy (không nêu phần nào)) | 173 | 0.555 | 0.529 | 0.542 [0.456; 0.624] | 0.545 [0.478; 0.605] |
| `hang_nguoi_dung` (Hãng & người dùng) | 101 | 0.582 | 0.516 | 0.547 [0.438; 0.644] | 0.500 [0.413; 0.578] |
| `khac` (Khác) | 0 | — | — | — | — |
| **Macro-F1** | | | | 0.624 [0.589; 0.655] | 0.635 [0.604; 0.660] |
| **Micro-F1** | | | | 0.624 [0.595; 0.652] | 0.624 [0.599; 0.646] |

## Thái độ (trên cặp cả hai bên có)

| Thái độ | Dương (đáp án, số câu) | Precision có TS | Recall có TS | F1 có TS [CI 95%] | F1 không TS [CI 95%] |
|---|---|---|---|---|---|
| `tich_cuc` (Khen) | 177 | 0.438 | 0.845 | 0.577 [0.511; 0.635] | 0.543 [0.488; 0.594] |
| `tieu_cuc` (Chê) | 187 | 0.451 | 0.804 | 0.578 [0.515; 0.634] | 0.597 [0.539; 0.649] |
| `so_sanh` (So sánh) | 104 | 0.562 | 0.495 | 0.526 [0.405; 0.629] | 0.440 [0.341; 0.526] |
| `khong_danh_gia` (Không đánh giá) | 331 | 0.681 | 0.829 | 0.748 [0.703; 0.791] | 0.757 [0.716; 0.794] |
| **Macro-F1** | | | | 0.607 [0.571; 0.637] | 0.584 [0.552; 0.611] |
| **Micro-F1** | | | | 0.636 [0.609; 0.662] | 0.626 [0.602; 0.652] |

## Ma trận nhầm lẫn tổ hợp thái độ (số cặp; có trọng số trong ngoặc)

Hàng là đáp án, cột là dự đoán.

| Đáp án \ Dự đoán | khong_danh_gia | so_sanh | so_sanh+khong_danh_gia | tich_cuc | tich_cuc+khong_danh_gia | tich_cuc+so_sanh | tich_cuc+so_sanh+khong_danh_gia | tich_cuc+tieu_cuc | tich_cuc+tieu_cuc+khong_danh_gia | tich_cuc+tieu_cuc+so_sanh | tich_cuc+tieu_cuc+so_sanh+khong_danh_gia | tieu_cuc | tieu_cuc+khong_danh_gia | tieu_cuc+so_sanh | tieu_cuc+so_sanh+khong_danh_gia |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| khong_danh_gia | 143 (3644.7) | 2 (68.1) | 4 (75.0) | 25 (483.9) | 50 (881.1) | 2 (41.6) | 1 (34.1) | 4 (77.5) | 43 (863.1) | 0 | 5 (152.0) | 15 (377.5) | 25 (630.6) | 1 (33.6) | 1 (29.3) |
| so_sanh | 8 (190.7) | 7 (241.6) | 1 (34.1) | 9 (206.9) | 2 (42.4) | 10 (368.6) | 4 (94.3) | 11 (177.1) | 5 (59.9) | 7 (174.7) | 1 (33.6) | 8 (133.5) | 0 | 4 (117.1) | 0 |
| tich_cuc | 6 (148.5) | 0 | 0 | 58 (1440.3) | 17 (384.9) | 1 (23.6) | 2 (38.7) | 13 (346.8) | 9 (221.0) | 2 (52.2) | 4 (96.6) | 5 (127.8) | 0 | 0 | 1 (31.2) |
| tich_cuc+khong_danh_gia | 0 | 0 | 0 | 2 (95.0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 (11.9) | 0 | 0 |
| tich_cuc+so_sanh | 0 | 0 | 0 | 3 (42.2) | 0 | 0 | 0 | 1 (11.9) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tich_cuc+so_sanh+khong_danh_gia | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 (29.3) | 0 | 0 | 0 | 0 | 0 | 1 (33.6) | 0 |
| tich_cuc+tieu_cuc | 2 (59.0) | 0 | 0 | 3 (32.1) | 3 (68.9) | 1 (1.0) | 0 | 10 (240.4) | 4 (141.2) | 2 (51.3) | 4 (129.8) | 8 (215.6) | 3 (37.2) | 0 | 0 |
| tich_cuc+tieu_cuc+khong_danh_gia | 0 | 0 | 0 | 0 | 1 (5.0) | 0 | 0 | 0 | 0 | 1 (5.0) | 0 | 0 | 0 | 0 | 0 |
| tich_cuc+tieu_cuc+so_sanh | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 (56.9) | 1 (29.3) | 2 (58.2) | 1 (31.2) | 0 | 0 | 0 | 0 |
| tieu_cuc | 13 (269.6) | 0 | 0 | 6 (141.6) | 5 (120.8) | 0 | 0 | 14 (199.3) | 7 (154.7) | 1 (2.5) | 3 (91.0) | 59 (993.8) | 13 (391.3) | 0 | 0 |
| tieu_cuc+khong_danh_gia | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 (27.7) | 0 | 0 | 0 | 1 (33.6) | 1 (5.0) | 0 | 0 |
| tieu_cuc+so_sanh | 0 | 0 | 0 | 2 (67.3) | 0 | 0 | 0 | 3 (67.3) | 2 (63.4) | 2 (39.1) | 0 | 4 (71.8) | 0 | 0 | 0 |

Ma trận theo (máy của video, nhãn chiều 2): `nham_lan_may_khia_canh.csv` và `danh_gia.json`.
