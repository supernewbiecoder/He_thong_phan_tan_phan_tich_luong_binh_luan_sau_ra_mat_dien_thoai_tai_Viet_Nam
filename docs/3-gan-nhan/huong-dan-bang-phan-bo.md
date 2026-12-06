# Bảng phân bố, lệch nhãn và độ phủ được tính thế nào

> Mục đích: Giải thích cách `src/labeling/label_coverage.py` tính bảng phân bố, lệch nhãn và độ phủ của nhãn LLM: đi qua từng bước, một ví dụ tính tay, các hàm, các giả định, cách tự kiểm lại số; cập nhật lần cuối: 2026-11-25.

Luật (nền tính %, các ngưỡng) ghi ở [đặc tả gán nhãn mục 3](dac-ta.md#3-nhãn-llm-gemini). File này không đặt luật mới, chỉ giải thích code làm theo luật đó thế nào.

## 1. Bảng trả lời câu hỏi gì

Sau bước làm sạch, nhóm có các câu đã gán nhãn bằng LLM để train và validation (số câu của từng lần chạy ghi ở `bao_cao.json`). Trước khi train, cần biết ba điều:

1. **Phân bố:** mỗi nhãn có bao nhiêu câu.
2. **Lệch:** nhãn nào quá ít để mô hình học, hay quá ít để chấm trên tập test; các nguồn gán (model, người chạy prompt) có gán cùng một kiểu không.
3. **Độ phủ:** phần đã gán chiếm bao nhiêu trong toàn bộ bình luận (gọi là *kho*), và có giống kho không, hay nghiêng về một số máy, hãng, đời máy.

Chạy `python -m src.labeling.label_coverage` từ gốc repo, sau bước làm sạch. Lệnh đọc bốn thứ:

| Đọc | Là gì |
|---|---|
| `data/labels/llm/lam_sach/nhan_sach.jsonl` | nhãn sạch, đầu ra của bước làm sạch |
| `data/processed/comments.jsonl` | kho: mọi bình luận sau tầng 2 |
| `data/labels/phieu_toan_bo/chia_viec.json` | video nào thuộc lô nào (`n01`…`n11`) |
| danh mục máy trong `config/pipeline.yaml` | hãng và ngày ra mắt của từng máy |

Lệnh ghi `phan_bo_do_phu.md` (để đọc) và `phan_bo_do_phu.json` (cùng số, cho code khác dùng) cạnh nhãn sạch. Hai file chỉ có số đếm, tên nhãn, mã máy, mã lô và tên nguồn; không có chữ bình luận, mã bình luận hay mã video.

## 2. Đi qua một lượt

```
nhan_sach.jsonl ── doc_nhan ──► nhan_cua ──┬──► thong_ke_nhan ──► phần 2: phân bố, lệch từng chiều
                                           └──► lech_nguon ─────► phần 3: lệch theo nguồn gán
comments.jsonl ─── doc_kho ─────┐
chia_viec.json ─── doc_chia ────┼──► do_phu ────────────────────► phần 4: độ phủ
danh mục máy ───── may_theo_ma ─┘
                              phần 2, 3, 4 ──► tong_ket ──► phần 1: bảng đánh giá tổng ──► viet_md, chay: ghi file
```

**Bước 1. Đổi nhãn thành tập.** `nhan_cua` biến nhãn của mỗi câu thành các tập nhãn, mỗi chiều một tập. Dùng tập để một nhãn chỉ tính một lần trong một câu. Câu "pin con này trâu, pin con kia yếu" nhắc pin hai lần, nhưng phần pin chỉ tính một câu; câu đó được tính là có khen, và cũng có chê.

**Bước 2. Đếm và chấm** (`thong_ke_nhan`). Với mỗi nhãn, bảng ghi: số câu; tỉ lệ trên nền; mức đủ để train (theo số câu); số câu dự kiến trong tập test 1.000 câu và sai số khi chấm riêng nhãn đó. Với mỗi chiều, bảng ghi nhãn nhiều nhất gấp mấy lần nhãn ít nhất.

Nền (mẫu số của %) khác nhau theo chiều. Chiều 2, chiều 4 và cặp phần × thái độ tính trên câu D, vì chỉ câu D mới có phần. Chiều 6 bỏ các câu sai phần máy, vì bước làm sạch đã bỏ phần "máy nào" của các câu này. Các chiều còn lại tính trên mọi câu. Riêng số câu dự kiến trong test thì chia cho mọi câu (trừ chiều 6), vì tập test gồm mọi loại câu chứ không chỉ câu D.

**Bước 3. So nguồn** (`lech_nguon`). Nguồn là giá trị cột `nguoi_gan` gốc, vd `n05` hay `gemini-2.5-flash`. Có 23 chỉ số: tỉ lệ từng nhãn chiều 1, tỉ lệ câu D có khen, có chê, tỉ lệ một số mục đích, và ba cờ chất lượng. Với mỗi chỉ số, lệnh tính tỉ lệ của từng nguồn và tỉ lệ chung (mọi nguồn gộp lại), rồi lấy tỉ lệ của nguồn chia tỉ lệ chung. Cao hơn từ 1,5 lần thì đánh dấu ↑, từ 2 lần thì ↑↑; thấp hơn thì ↓, ↓↓. Nguồn dưới 500 câu không đánh dấu.

**Bước 4. Độ phủ** (`do_phu`). Lệnh đi qua kho từng câu một. Với mỗi câu:

- tra mã câu trong nhãn sạch để biết câu đã gán chưa;
- lấy máy của video, ngày đăng, có phải reply không, số từ, từ chính kho;
- tra lô từ chia việc, hãng và ngày ra mắt từ danh mục máy;
- cộng vào từng nhóm hai con số: số câu trong kho, số câu đã gán.

Mọi thuộc tính dùng để chia nhóm đều lấy từ kho, không lấy từ nhãn, nên câu đã gán và câu chưa gán được chia nhóm cùng một cách. Từ hai con số của mỗi nhóm:

- **độ phủ** = số câu đã gán / số câu trong kho;
- **hệ số đại diện** = (tỉ lệ của nhóm trong phần đã gán) / (tỉ lệ của nhóm trong kho). Hệ số 1 là đúng tỉ lệ; dưới 0,8 là phần đã gán thiếu nhóm đó; trên 1,25 là thừa.

**Bước 5. Tóm tắt và ghi** (`tong_ket`, `viet_md`, `chay`). `tong_ket` chỉ chọn và viết lại số của bước 2–4 thành bảng đánh giá tổng, không tính số mới. File ra ghi kèm SHA-256 của nhãn và kho, để biết bảng tính trên bản dữ liệu nào. Lệnh không ghi giờ chạy, không dùng số ngẫu nhiên, nên chạy lại trên cùng dữ liệu ra đúng từng byte.

## 3. Ví dụ tính tay

Kho có 6 câu thuộc 3 video và 2 máy; 4 câu đã gán. Ví dụ này cũng là test `test_vi_du_trong_huong_dan` trong `tests/test_labeling_label_coverage.py`: code đổi làm số ở đây sai thì test báo lỗi.

**Kho:**

| Câu | Video, lô | Máy của video | Loại | Ngày đăng |
|---|---|---|---|---|
| c1 | v1, lô n01 | s24u (Samsung, ra mắt 17/01/2024) | gốc | 20/01/2024 |
| c2 | v1, lô n01 | s24u | reply | 20/01/2024 |
| c3 | v1, lô n01 | s24u | gốc | 20/01/2024 |
| c4 | v2, lô n02 | ip6 (Apple, ra mắt 19/09/2014) | gốc | 01/10/2014 |
| c5 | v2, lô n02 | ip6 | gốc | 01/10/2014 |
| c6 | v3, lô n02 | ip6 | gốc | 01/10/2014 |

**Nhãn sạch** (c5, c6 chưa gán):

| Câu | Nguồn | Liên quan | Phần, thái độ | Mục đích | Đã dùng | Nhắc máy | Sai phần máy |
|---|---|---|---|---|---|---|---|
| c1 | A | điện thoại (D) | pin khen, pin chê | đánh giá | không rõ | gọi tên | không |
| c2 | A | ngữ cảnh (N) | — | hỏi | không rõ | không nhắc | không |
| c3 | B | điện thoại (D) | camera khen | đánh giá, hỏi | có | không nhắc | không |
| c4 | B | điện thoại (D) | giá chê | đánh giá | không rõ | gọi tên | **có** |

**Phần 2, phân bố:**

| Con số | Tính tay | Kết quả |
|---|---|---|
| Số câu; số câu D | c1–c4; D là c1, c3, c4 | 4; 3 |
| Liên quan: điện thoại | 3 / 4 câu | 75% |
| Phần pin | chỉ c1; nhắc pin hai lần vẫn tính 1 câu; nền là 3 câu D | 1 câu, 33,3% câu D |
| Pin dự kiến trong test | 1.000 × 1 / 4 (chia cho mọi câu, không chỉ câu D) | 250 câu |
| Cặp pin · khen; pin · chê | cùng là c1 | mỗi cặp 1 câu |
| Thái độ khen; chê | khen: c1, c3; chê: c1, c4 (c1 vào cả hai) | 2 câu; 2 câu |
| Mục đích đánh giá; hỏi | đánh giá: c1, c3, c4; hỏi: c2, c3 | 3 câu (75%); 2 câu (50%) |
| Câu có từ hai mục đích | chỉ c3 | 1 / 4 = 25% |
| Nhắc máy: gọi tên | bỏ c4 (sai phần máy), nền còn 3 câu; gọi tên chỉ còn c1 | 1 câu, 33,3%; dự kiến 1.000 × 1 / 3 ≈ 333 câu trong test |
| Lệch chiều 1 | người bình luận, không liên quan, không xác định đều 0 câu | "có nhãn chưa có câu nào" |
| Đủ để train | mọi nhãn dưới 100 câu | "quá ít" |

**Phần 3, lệch theo nguồn** (chỉ số "liên quan: điện thoại"). Mức chung 3 / 4 = 75%. Nguồn A có c1, c2, một câu D: 50%, hệ số 0,5 / 0,75 = 0,67. Nguồn B có c3, c4, đều D: 100%, hệ số 1,33. Không ô nào được đánh dấu, vì mỗi nguồn chỉ có 2 câu, dưới mức 500.

**Phần 4, độ phủ:**

| Con số | Tính tay | Kết quả |
|---|---|---|
| Độ phủ chung | 4 / 6 | 66,7% |
| Lô n01; lô n02 | n01: c1, c2, c3 đều đã gán, 3 / 3; n02: chỉ c4, 1 / 3 | 100%; 33,3% |
| Nguồn của lô n01 | c1, c2 từ A; c3 từ B | A (2 câu), B (1 câu) |
| Hãng Samsung | trong kho 3 / 6 = 50%; trong phần đã gán 3 / 4 = 75%; hệ số 75 / 50 | 1,5: thừa |
| Hãng Apple | trong kho 50%; trong phần đã gán 1 / 4 = 25%; hệ số 25 / 50 | 0,5: thiếu |
| Bình luận gốc | trong kho 5 / 6 = 83,3%; trong phần đã gán c1, c3, c4 = 75%; hệ số 0,9 | đúng tỉ lệ |
| Reply | trong kho 1 / 6 = 16,7%; trong phần đã gán c2 = 25%; hệ số 1,5 | thừa |
| Thời điểm sau ra mắt | s24u: 20/01 − 17/01 = 3 ngày; ip6: 01/10 − 19/09 = 12 ngày | nhóm 0–6 ngày: 3 câu, gán 3; nhóm 7–29 ngày: 3 câu, gán 1 |
| Video | v1: 3 / 3; v2: 1 / 2 = 50%; v3: 0 / 1 | từ 95%; 50–94%; chưa có câu nào |
| Máy s24u; máy ip6 | s24u: gán 3, câu D là c1, c3; ip6: gán 1, câu D là c4 | 3 câu gán, 2 câu D; 1 câu gán, 1 câu D |

Hệ số đại diện so *tỉ lệ*, không so *số câu*. Samsung phủ 100%, Apple phủ 33,3%; trong phần đã gán, Samsung chiếm 75% trong khi ở kho chỉ chiếm 50%. Mô hình train trên phần đã gán sẽ thấy Samsung nhiều hơn thực tế.

## 4. Các hàm

| Hàm | Làm gì |
|---|---|
| `doc_nhan` | Đọc nhãn sạch, bỏ chữ bình luận ngay khi đọc |
| `doc_kho` | Đọc kho từng dòng; bỏ câu không còn chữ; giữ mã câu, video, máy, reply, số từ, ngày đăng |
| `doc_chia` | Bảng tra video → lô, từ `chia_viec.json` |
| `may_theo_ma` | Bảng tra mã máy → hãng (chữ đầu tên máy; iPhone → Apple; Redmi, Poco → Xiaomi) và ngày ra mắt |
| `nhan_cua` | Một câu → tập nhãn theo từng chiều |
| `thong_ke_nhan` | Phần 2: đếm, gọi `dong_nhan` cho từng nhãn và `do_lech` cho từng chiều |
| `dong_nhan` | Một nhãn: số câu, tỉ lệ, đủ để train chưa, số câu dự kiến trong test, sai số |
| `muc` | Tra mức theo bảng ngưỡng (vd 679 câu → "ít") |
| `sai_so` | Sai số khi chấm một nhãn có e câu trong test: nửa khoảng tin cậy 95% (Wilson), giả sử điểm thật 0,8 |
| `do_lech` | Nhãn nhiều nhất gấp mấy lần nhãn ít nhất, và độ đều |
| `lech_nguon` | Phần 3: tỉ lệ 23 chỉ số theo từng nguồn, so với mức chung |
| `dau_lech` | Đánh dấu ↑ ↓ cho một ô; bỏ qua nguồn nhỏ |
| `do_phu` | Phần 4: đi qua kho, cộng số câu trong kho và số câu đã gán theo từng nhóm |
| `bang_dai_dien`, `dai_dien` | Một bảng độ phủ: độ phủ, hệ số đại diện, thiếu hay thừa |
| `nhom_sau_ra_mat`, `nhom_doi_may`, `nhom_do_dai` | Xếp một câu vào nhóm thời điểm, đời máy, độ dài |
| `tong_ket` | Phần 1: rút số của phần 2–4 thành bảng đánh giá tổng |
| `viet_md` | Viết báo cáo markdown |
| `chay`, `main` | Chạy cả bước và ghi hai file; lệnh dòng lệnh |

Các hàm có tên bắt đầu bằng `_` chỉ để định dạng số và bảng, vd `_n` đổi 133807 thành "133.807". Mỗi hàm có lời giải thích và ví dụ ngay trong code.

## 5. Bảng giả định gì

1. **Tỉ lệ là của nhãn LLM, không phải sự thật.** Nhãn LLM chưa đo trên nhãn người, nên mọi tỉ lệ là số liệu minh họa. Bảng nói "LLM gán bao nhiêu câu là X", không nói "có bao nhiêu câu thật sự là X".
2. **Đếm theo câu, không theo lần nhắc.** Câu khen pin máy này, chê pin máy kia tính một câu cho phần pin, và tính vào cả khen lẫn chê.
3. **Số câu dự kiến trong test giả sử test là 1.000 câu lấy ngẫu nhiên.** Test thật lấy theo video, nên nhãn dồn vào ít video (quảng cáo, minigame) có thể lệch xa con số dự kiến. Sai số giả sử điểm thật của mô hình là 0,8.
4. **Nguồn gán là cột `nguoi_gan` gốc.** Một nguồn có thể gồm nhiều lần chạy prompt. `gemini-3.5-flash-lite` và `gemini:gemini-3.5-flash-lite` là hai lô khác nhau dù cùng model. Các lô chia theo video nên nội dung khác nhau một phần; lệch theo nguồn là chỗ cần xem lại, chưa phải bằng chứng nhãn sai.
5. **Hãng lấy từ chữ đầu tên máy trong danh mục.** Video so sánh hai máy có mã kiểu `galaxys24fe|xiaomi14tpro`, không có trong danh mục, nên vào nhóm "ngoài danh mục" và "không rõ ngày".
6. **Ngưỡng là đề xuất.** Muốn đổi ngưỡng thì sửa đặc tả và hằng ở đầu `label_coverage.py` cùng lúc.

## 6. Tự kiểm lại

**Chạy test:** `python -m pytest tests/test_labeling_label_coverage.py -q`. Các test dùng dữ liệu tự soạn, trong đó có ví dụ ở mục 3.

**Đếm lại bằng đường khác.** Đoạn dưới không dùng `label_coverage.py`. Nó đếm lại từ `nhan_sach.csv`, nơi các cột 0/1 do bước làm sạch sinh theo đường code riêng, và từ `chia_viec.json`, do bước chia phiếu sinh. Sau đó nó so với `phan_bo_do_phu.json`. Chạy từ gốc repo; mọi dòng phải bắt đầu bằng `khớp`.

```python
import json
import pandas as pd

kq = json.load(open("data/labels/llm/lam_sach/phan_bo_do_phu.json", encoding="utf-8"))
chia = json.load(open("data/labels/phieu_toan_bo/chia_viec.json", encoding="utf-8"))
df = pd.read_csv("data/labels/llm/lam_sach/nhan_sach.csv", dtype={"video_id": str}, low_memory=False,
                 usecols=lambda c: c not in ("binh_luan", "binh_luan_cha"))
C = kq["nhan"]["chieu"]


def so(ten, lai, bao_cao):
    print("khớp" if int(lai) == int(bao_cao) else "LỆCH", ten, int(lai), int(bao_cao))


so("số câu", len(df), kq["nhan"]["so_cau"])
for k, v in df["lien_quan"].value_counts().items():
    so(f"liên quan {k}", v, C["lien_quan"]["nhan"][k]["so_cau"])
for m in C["muc_dich"]["nhan"]:
    so(f"mục đích {m}", df[f"md__{m}"].sum(), C["muc_dich"]["nhan"][m]["so_cau"])
for cap in C["cap"]["nhan"]:
    a, t = cap.split("|")
    so(f"cặp {cap}", df[f"kc__{a}__{t}"].sum(), C["cap"]["nhan"][cap]["so_cau"])
so("câu trong kho", chia["so_binh_luan_co_chu"], kq["do_phu"]["so_cau_kho"])
lo_cua = {v: lo for lo, x in chia["nguoi"].items() for v in x["video_ids"]}
gan = df["video_id"].map(lo_cua).value_counts()
for d in kq["do_phu"]["nhom"]["lo"]["dong"]:
    if d["nhom"] in chia["nguoi"]:
        so(f"lô {d['nhom']} trong kho", chia["nguoi"][d["nhom"]]["so_binh_luan"], d["kho"])
        so(f"lô {d['nhom']} đã gán", gan.get(d["nhom"], 0), d["da_gan"])
```

Có dòng `LỆCH` nghĩa là một trong hai đường đếm sai. Báo lại cho người phụ trách bước làm sạch hay bảng này, đừng tự chọn bên nào đúng.
