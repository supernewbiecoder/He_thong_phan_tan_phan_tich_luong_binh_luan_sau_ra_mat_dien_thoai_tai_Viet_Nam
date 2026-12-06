# Hướng dẫn tầng 7: API và dashboard

> Mục đích: Cách chạy API và dashboard đọc từ MongoDB (tab trả lời câu hỏi Q1–Q6, 4 tab theo kế hoạch và tab khai thác thêm), mỗi tab lấy dữ liệu ở đâu, quy tắc hiển thị số liệu minh họa; cập nhật lần cuối: 2026-11-28.

Dashboard không nhúng số liệu tĩnh. Trang web gọi API; API đọc MongoDB theo [thiết kế dữ liệu](../0-chung/thiet-ke-du-lieu.md) (contract aspect-mention v3). Dữ liệu vào DB bằng bước `nap_db` của chuỗi theo lô.

```mermaid
flowchart LR
    RUN["python -m src.run<br>tầng 2 → suy luận → Q1–Q5 → khai thác thêm"] --> F["data/processed/comments.jsonl<br>data/aspect_mentions.jsonl<br>data/aggregates/current/*"]
    RUN --> K["data/kham_pha/kham_pha.json<br>+ manifest"]
    F --> L["bước nap_db<br>src/storage/init_db.py + load_db.py"]
    K --> L
    L --> DB[(MongoDB)]
    DB --> API["API chỉ đọc<br>src/serving/api"]
    API --> UI["Dashboard 6 tab<br>src/serving/dashboard"]
```

## 1. Chạy thử

Cần Python 3.11, Docker (cho MongoDB) và dữ liệu thô v4 ở `src/ingest/data/raw/` ([cài đặt](../0-chung/cai-dat.md)). Chạy từ gốc repo.

```powershell
python -m pip install -r requirements.txt
docker run -d --rm --name mongodb-dev -p 27017:27017 mongo:7.0

python -m src.run --den nap_db                  # cả chuỗi rồi nạp DB; đã chạy chuỗi thì: --tu nap_db --den nap_db
python -m src.storage.verify_db                 # kiểm DB vừa nạp
python -m src.serving.api.app --port 8000       # mở http://localhost:8000/
```

Kết nối khác mặc định thì đặt `MONGO_URI`, `MONGO_DB` (mặc định `mongodb://localhost:27017`, `smartphone_analytics`). Xong thì tắt: `Ctrl+C` cho API, `docker stop mongodb-dev`.

Nạp từng phần riêng (ví dụ kết quả của một mô hình mới) bằng `python -m src.storage.load_db --mentions … --aggregates … --analysis …`. Mọi bản ghi được upsert theo khóa nên chạy lại không sinh bản trùng. Hai điều cần biết:

- **Phạm vi thay thế.** Với mention và aggregates, file được coi là toàn bộ dữ liệu của từng cặp (`model_version`, máy) có trong file: dòng cũ của cặp đó mà file mới không còn sẽ bị xóa. Máy khác và phiên bản khác không bị đụng tới.
- **Mỗi mention chỉ giữ được một phiên bản nhãn**, vì `mention_id` là khóa và không chứa `model_version`. File mới trùng `mention_id` với phiên bản khác đang có trong DB thì script dừng, không ghi gì; muốn thay hẳn thì thêm `--replace-other-versions`.

Khi nạp bình luận, `author_name` bị bỏ ([AGENTS.md mục 3](../../AGENTS.md)).

## 2. Mỗi tab đọc gì

| Tab | Endpoint | Nguồn | Nội dung |
|---|---|---|---|
| Trả lời câu hỏi | `/api/questions` | `aggregates`, `aspect_mentions`, `comments`, `analysis_results` | Mỗi câu Q1–Q6: đo bằng gì, lấy từ đâu, máy X có bao nhiêu dữ liệu, Công việc 12 làm được bao nhiêu kiểm định và vì sao, điều kiện, đánh giá khả thi (đề xuất, [báo cáo mục 7](bao-cao.md#7-tab-trả-lời-câu-hỏi-và-khả-thi-q1q6-2411)). Q6 gọi `/api/q6` (PR #2, cắt khỏi bản nộp 28/11); chưa có endpoint thì ghi "Cắt khỏi bản nộp" |
| Theo dõi ra mắt | `/api/launch` | `aggregates`, `aspect_mentions`, `alerts`, `analysis_results` | Q1: Net theo tuần của X, đời trước, đối thủ. Q2: khen, chê theo 11 khía cạnh, bình luận mẫu. Q5: lời chê của người đã dùng máy, theo khía cạnh. Cảnh báo |
| So sánh mẫu máy | `/api/compare` | như trên | Q3a: ma trận khía cạnh × máy. Q3b: so sánh trực tiếp (thái độ `so_sanh`). Q4: đời trước → đời này |
| Sức khỏe hệ thống | `/api/system` | mọi collection | Số bản ghi, kết quả lọc spam theo lý do của `src/processing/flags.py`, nguồn nhãn đang phục vụ, độ trễ đo thật của API |
| Tổng quan dữ liệu | `/api/overview` | `comments`, `models` | Số bình luận, video, theo hãng, theo máy, theo giờ Việt Nam |
| Khai thác thêm | `/api/explore` | `explore_results` | Số của [báo cáo khai thác thêm](../5-phan-tich/bao-cao-kham-pha.md) mục 2–12. Số đếm trực tiếp: người viết và video, khán giả chung, người viết theo hãng, nhịp thời gian, reply và chủ kênh, tuổi tài khoản, kênh người viết. Số liệu minh họa: độ đủ dữ liệu, Net theo bốn cách đếm, like theo nhãn, phản bác, mục đích, người đã dùng, giá, lên đời, máy được nhắc cùng nhau, cụm lời chê, emoji |

Ngoài ra: `/api/meta` (máy, phiên bản nhãn, tên 11 khía cạnh), `/api/health`, tài liệu tự sinh ở `/api/docs`. Tham số chung của ba tab đầu: `model` (máy X) và `model_version`. Tab khai thác thêm tính trên mọi máy nên không có bộ lọc.

Tên khía cạnh lấy từ `src/labeling/final_labels.py`, không chép tay. Q5 hiển thị theo khía cạnh vì bộ loại lỗi chưa chốt (kế hoạch tổng thể bước 2.6).

## 3. Quy tắc hiển thị

- **Một công thức.** Mọi tỷ lệ đi qua `src/serving/api/metrics.py`: % khen = khen / (khen + chê), Net = % khen − % chê. Không đánh giá (`n_neu`) và so sánh (`n_cmp`) không vào mẫu số. Gộp nhiều video bằng cách cộng số đếm rồi mới chia.
- **Ít dữ liệu.** Ô có khen + chê < 30 được vẽ mờ, ghi "ít dữ liệu", không kèm kết luận ([muc-tieu.md mục 6](../0-chung/muc-tieu.md)).
- **Cửa sổ.** Chỉ tính tuần 1–4 kể từ `launch_date` của từng máy. Mention của chủ kênh không tính.
- **Số liệu minh họa.** Trang hiện băng "SỐ LIỆU MINH HỌA" và gắn chip lên từng biểu đồ khi có bất kỳ điều nào sau: nhãn có nguồn `rule` hoặc `llm` (luật mốc `rule-v1.1` hiện là `rule`); có mention không ghi nguồn nhãn, hoặc không có mention nào; chưa có kết quả kiểm định; kết quả kiểm định không khớp số đếm trong DB; Công việc 12 nêu lý do chặn công bố; dữ liệu là fixture. Băng luôn liệt kê đúng các lý do đó.
- **Kiểm định không tính ở đây.** Khoảng tin cậy, p-value và câu kết luận lấy nguyên từ kết quả Công việc 12, và chỉ gắn vào khi số đếm khớp với DB.
- **Tab khai thác thêm.** API đọc document `explore_results` nạp gần nhất, trả nguyên số trong `kham_pha.json`, không tính lại. API chỉ gắn thêm bốn thứ:
  - tên nhãn chiều 2 (từ `src/labeling/final_labels.py`) và tên mục đích (ở `settings.py`, theo bảng chiều 3 của [bộ nhãn](../3-gan-nhan/dac-ta-bo-nhan.md));
  - loại số của từng phần, theo `number_kinds` của file (phần nào không khai trong `number_kinds` thì API không trả, để số nào hiện ra cũng biết là số đếm trực tiếp hay số liệu minh họa);
  - phiên bản phép đo, phiên bản nhãn, phiên bản tầng 2, giờ nạp, và ba trường bộ nạp lấy từ manifest: giờ tính (`computed_at`), cờ chạy thử (`limit`), số dòng đã đọc của file vào (`inputs`) ([đặc tả lưu trữ mục 4.9](../6-luu-tru/dac-ta.md#49-collection-explore_results-kết-quả-khai-thác-thêm-thêm-2811));
  - ngưỡng "ít dữ liệu" (`min_n`, chính là `min_opinionated` của các tab khác, mặc định 30).

  Thẻ của phần nằm trong `number_kinds.illustrative` mang chip "Số liệu minh họa". Trang hiện băng "SỐ LIỆU MINH HỌA" kèm lý do: nhãn mô hình chưa kiểm chứng trên nhãn người, luật trên chữ chưa duyệt tay, và lần tính là chạy thử khi `limit` có giá trị. Dòng dưới tiêu đề ghi các phiên bản, giờ tính và giờ nạp. Giờ tính cho biết số theo dữ liệu tới lúc nào: nạp lại một file cũ thì giờ nạp mới nhưng giờ tính vẫn cũ. Không có manifest khớp với file thì dòng này ghi "chưa rõ giờ tính". Chưa nạp gì thì tab hiện lệnh cần chạy, không báo lỗi.

  Hai quy tắc khi dữ liệu ít, ví dụ khi kho mới cào được vài ngày:
  - **Ít dữ liệu.** Tỷ lệ, trung bình hay trung vị tính trên dưới `min_n` đơn vị mang chip "ít dữ liệu". Đơn vị là thứ mà số đó chia cho: người viết với tỷ lệ người viết một lần, lượt phản bác và đồng tình với tỷ lệ phản bác, bình luận hợp lệ với tỷ lệ có emoji, số máy với trung vị theo máy. Chip đứng ngay sau số đó; trong câu ghi chú thì đứng sau số đếm nền. Số vẫn hiện, không bị ẩn.
  - **Chưa đủ dữ liệu.** Phần không có hàng nào vượt ngưỡng của [đặc tả khai thác thêm](../5-phan-tich/dac-ta-kham-pha.md) (vd chưa máy nào có từ 300 lượt khen chê cho Net bốn cách) thì thay bảng hay biểu đồ bằng dòng "Chưa đủ dữ liệu" kèm ngưỡng, không vẽ bảng chỉ có tiêu đề. Ngưỡng mà file ghi sẵn (`min_units`, `min_pairs`, `min_comments`, `min_count`, `min_authors`) lấy từ file; ngưỡng file không ghi thì chép từ đặc tả, nằm ở hằng `SPEC_MIN` trong `explore.js`. Đổi ngưỡng ở đặc tả thì sửa cả hằng này.
- **Kết luận.** Không có ý nghĩa thống kê thì ghi "Chưa đủ bằng chứng", không ghi "bằng nhau".
- **Không bịa số.** Chưa có luồng Kafka/Spark thì tab hệ thống ghi rõ là chưa triển khai, không hiện thông lượng hay consumer lag giả.
- **Giao diện sáng, tối.** Nút ở góc phải đổi lần lượt Tự động (theo máy), Sáng, Tối; lựa chọn lưu trong trình duyệt (`localStorage`).

## 4. File

| File | Vai trò |
|---|---|
| `src/serving/api/app.py` | Ứng dụng FastAPI: các endpoint, đo độ trễ, phục vụ trang dashboard |
| `src/serving/api/store.py` | Đọc MongoDB, dựng dữ liệu từng tab, đối chiếu với kết quả Công việc 12; đọc kết quả khai thác thêm (`explore`) |
| `src/serving/api/questions.py` | Mô tả cố định của Q1–Q6 cho tab trả lời câu hỏi và đánh giá khả thi (đề xuất, sửa cùng bảng ở báo cáo mục 7) |
| `src/serving/api/metrics.py` | Công thức tỷ lệ dùng chung |
| `src/serving/api/settings.py` | Cấu hình, tên khía cạnh và nhãn chiều 2 (từ bộ nhãn chốt), tên mục đích |
| `src/serving/dashboard/` | `index.html`, `app.js` (khung trang, 5 tab đầu, hàm vẽ dùng chung), `explore.js` (tab khai thác thêm, nạp sau `app.js`), `styles.css`. Không dùng thư viện ngoài nên chạy được khi mất mạng |
| `src/storage/load_db.py`, `init_db.py`, `verify_db.py` | Nạp, tạo collection và index, kiểm DB ([tầng 6](../6-luu-tru/huong-dan.md)) |

## 5. Kiểm thử

```powershell
python -m pytest tests/test_serving_api.py tests/test_serving_explore.py -q   # dùng mongomock, không cần MongoDB
$env:TEST_MONGO_URI = "mongodb://localhost:27017"             # chạy lại đúng các test đó trên MongoDB thật
python -m pytest tests/test_serving_api.py tests/test_serving_explore.py -q
```

Với `TEST_MONGO_URI`, mỗi test dùng một database tạm tên `test_cv13_…` (hay `test_explore_…`) và xóa sau khi chạy.

## 6. Chưa làm

- Word cloud của bản nháp EDA: không có trong DB nên không đưa vào tab tổng quan.
- Sinh cảnh báo: tab chỉ đọc collection `alerts`; phần tính cảnh báo thuộc luồng streaming (để sau).
- Q1–Q5 kiểm định cho một bộ 4 máy ở `config/analysis.yaml`. Ngày 28/11 chốt giữ bộ S23 Ultra đang có; mọi máy khác chỉ đếm và xem ([kế hoạch, quyết định 5](../0-chung/ke-hoach.md#3-quyết-định)). Khối Q3b, Q6 cắt khỏi bản nộp (quyết định 9).
- Xác thực người dùng: API chỉ đọc, dùng trong mạng nội bộ của nhóm.
- Tab khai thác thêm chỉ hiện lần nạp mới nhất, chưa chọn được lần nạp cũ hơn. Nhóm chưa chọn phép đo nào dùng chính thức, nên tab hiện đủ các phép đo của đặc tả khai thác thêm.
