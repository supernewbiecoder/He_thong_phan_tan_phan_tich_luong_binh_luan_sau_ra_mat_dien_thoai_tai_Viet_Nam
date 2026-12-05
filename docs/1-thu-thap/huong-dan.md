# Hướng dẫn thu thập: chạy crawler, chia việc hai máy, phát lại dữ liệu

> Mục đích: Cách cài và chạy crawler YouTube (tìm video, cào bình luận, chạy theo lịch), quản lý hạn mức API, thêm máy và kênh, lấy thông tin tài khoản người viết, chia việc cho hai máy và phát lại dữ liệu qua Kafka; cập nhật lần cuối: 2026-12-05.

Crawler nằm ở `src/ingest/crawler/`. Nó ghi bình luận ra file JSONL trong `src/ingest/data/raw/` (và đẩy vào Kafka nếu bật). Luật crawler phải theo (lấy video nào, bình luận nào, trường gì) nằm ở [đặc tả thu thập](dac-ta.md); file này chỉ nói cách chạy.

**Mọi lệnh `python -m crawler.main …` chạy từ thư mục `src/ingest`.** Code tự đọc cấu hình chung ở `config/pipeline.yaml` (gốc repo); `.env`, `state.db` và dữ liệu nằm trong `src/ingest`.

## 1. Chuẩn bị (làm một lần)

1. **Khóa API.** Vào https://console.cloud.google.com, tạo project, bật **YouTube Data API v3** (*APIs & Services → Library*), rồi tạo khóa (*Credentials → Create credentials → API key*). Nên giới hạn khóa chỉ cho YouTube Data API v3. Không cần OAuth vì chỉ đọc bình luận công khai.
2. **Môi trường** (Python 3.11):

   ```powershell
   cd src\ingest
   python -m venv .venv; .venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   Copy-Item .env.example .env                            # macOS/Linux: cp .env.example .env
   ```

   Mở `.env` và điền `YOUTUBE_API_KEY`, `AUTHOR_SALT` (**xin trưởng nhóm**, cả nhóm dùng chung), `CRAWLER_WORKER` (`p1` nếu chỉ một máy). Để trống `KAFKA_BOOTSTRAP` thì crawler chỉ ghi file, vẫn dùng được. `.env` không bao giờ commit.
3. **Kafka (tùy chọn, chỉ khi thử streaming):**

   ```bash
   docker compose -f docker-compose.dev.yml up -d
   docker exec kafka-dev /opt/kafka/bin/kafka-topics.sh --create --topic raw_comments --partitions 3 --bootstrap-server localhost:9092
   ```

## 2. Quy trình chạy

```bash
# (a) Chốt kênh. Tìm kênh ứng viên (mỗi lần tìm tốn 100 đơn vị, mặc định tối đa 3 lần):
python -m crawler.main find-channels "review <tên máy>" "so sánh <máy A> <máy B>"
#     hay tra mã kênh từ tên có sẵn trong config (~100 đơn vị/kênh), ghi gợi ý ra config/channels.suggested.yaml:
python -m crawler.main resolve-names
#     PHẢI mở link kiểm từng kênh, rồi điền channel_id, name, enabled vào config/pipeline.yaml

# (b) Tìm video: đi qua danh sách video của kênh, KHÔNG dùng tìm kiếm
python -m crawler.main discover
python -m crawler.main models        # danh mục máy, cửa sổ thời gian, số video mỗi máy; ghi data/models.json
python -m crawler.main status        # số video mỗi máy, hạn mức đã dùng

# (c) Cào thử một lần, rồi chạy tự động
python -m crawler.main crawl
python -m crawler.main snapshot-videos    # chụp lượt xem, like, số bình luận của video
python -m crawler.main run                # theo lịch: discover 6h, snapshot 7h (giờ VN), crawl mỗi 30 phút

# (d) Phát lại dữ liệu đã cào vào Kafka (demo, đo hệ thống)
python -m crawler.main replay --speed 10 --dry-run         # in thử, không đẩy Kafka
python -m crawler.main replay --speed 1 --model ip15prm    # đo độ trễ ở tốc độ thật
python -m crawler.main replay --speed 10 --strip-stats     # bỏ like, reply "của tương lai"
python -m crawler.main replay --group ip15prm --speed 10   # máy chính cùng mọi đối thủ
```

Chạy một lượt `discover` rồi `crawl` nối thẳng vào chuỗi theo lô (từ gốc repo, không cần `cd`): `python -m src.run --tu thu_thap` ([luồng xử lý](../0-chung/luong-xu-ly.md) mục 2).

Chạy bền trên Linux, macOS: `nohup python -m crawler.main run > crawler.log 2>&1 &` hay dùng `tmux`. Trên Windows: để cửa sổ PowerShell mở, hay đặt lịch bằng Task Scheduler.

Sau khi cào, kiểm nhanh dữ liệu (dòng hỏng, trùng, sai schema, ngoài cửa sổ, phân bố theo máy): `python check_data.py`.

## 3. Schema v3 (nguồn sự thật: `crawler/schema.py`)

Danh sách trường và ý nghĩa từng trường ở [đặc tả thu thập mục 4](dac-ta.md#4-trường-ghi-ra-và-quyền-riêng-tư); định dạng bắt buộc ở `contracts/comment-event.schema.json`. Những điểm chỉ người chạy crawler cần biết:

- Khóa Kafka là `video_id`; ghi vào MongoDB thì **upsert** theo `comment_id`, để xử lý lại không sinh bản trùng.
- `text` lấy từ `textDisplay` (chữ trơn) vì khóa API không đọc được `textOriginal`. Đầu reply có thể còn `@tên`.
- `ingested_at` do bộ ghi điền lúc ghi; `replay` ghi đè trường này khi phát lại, còn `fetched_at` giữ nguyên.
- `like_count`, `reply_count` là ảnh chụp lần cào đầu. Khi phát lại dữ liệu cũ, đó là số "của tương lai": demo thì dùng `replay --strip-stats`.
- `author_is_creator = true` (khoảng 2,8%) là chủ kênh, hãng hay shop trả lời: nên loại khỏi phân tích ý kiến người dùng.

## 4. Hạn mức (quota)

| Phương thức | Chi phí | Dùng để |
|---|---|---|
| `commentThreads.list` | 1 mỗi trang 100 bình luận | Cào bình luận |
| `comments.list` | 1 mỗi trang | Lấy đủ reply của một bình luận |
| `playlistItems.list`, `videos.list`, `channels.list` | 1 | Tìm video, lấy số bình luận, tra kênh |
| `search.list` | **100** | Chỉ để tìm kênh ứng viên |

Mặc định 10.000 đơn vị mỗi ngày mỗi project, đặt lại lúc nửa đêm giờ Thái Bình Dương (khoảng 14h–15h giờ Việt Nam). Ước tính: 20.000 bình luận tốn 200–400 đơn vị; quét 20 kênh dưới 100 đơn vị. Tránh `search.list` là đủ dùng.

Trong code (`crawler/quota.py`): đếm đơn vị **trước** mỗi lần gọi và lưu SQLite, nên khởi động lại không mất; gặp lỗi `quotaExceeded` thì coi như hết hạn mức cả ngày; cào dừng giữa chừng được vì `page_token` được lưu sau mỗi trang. Không mở thêm project để lách hạn mức; thiếu thì điền form xin tăng của Google.

## 5. Thêm máy, đối thủ, kênh (không sửa code)

```yaml
models:
  - name: ip15prm                      # mã máy ghi vào trường `model`
    aliases: ["iPhone 15 Pro Max", "ip15 pro max"]
    launch_date: "2023-09-12"
    rivals:                            # mỗi máy chính có thể có nhiều đối thủ
      - name: s24u
        aliases: ["Galaxy S24 Ultra", "S24 Ultra"]
        launch_date: "2024-01-10"      # bỏ trống thì dùng ngày của máy chính
```

- Sửa `config/pipeline.yaml` là đủ. Lệnh `run` đang chạy thì **không cần khởi động lại**: mỗi lần chạy, các việc đều nạp lại config. Muốn chạy ngay: `discover` rồi `crawl`.
- Video chỉ được nhận khi đăng trong cửa sổ của máy (ngày ra mắt trừ `video_window_before_days`, tới hết `window_weeks` tuần). Muốn đối thủ cùng cửa sổ với máy chính thì bỏ trống `launch_date` của đối thủ.
- Video đã cào giữ nguyên nhãn máy cũ khi thêm tên gọi hay máy mới; chỉ video còn `pending` mới được gắn lại. Sửa dữ liệu cũ sau khi đổi config: `crawler/repair_labels.py`, `crawler/repair_missing.py`.
- Đổi nhãn máy của dữ liệu rất cũ (`main`/`rival` thời đầu): `python -m crawler.main relabel … --files <file> --dry-run`. **Luôn ghi rõ `--files`**: đổi hàng loạt sẽ gắn nhầm. File gốc được sao lưu vào `data/raw_backup/`.

## 6. File dữ liệu, bình luận trùng, khóa ghi

- **File dữ liệu không bao giờ bị ghi đè**: crawler chỉ ghi nối vào cuối file. `output.layout: single` ghi mọi thứ vào một `comments.jsonl` (và `videos.jsonl`); `daily` thì mỗi ngày một file, tên theo ngày giờ `timezone` trong config.
- **Chỉ một tiến trình ghi một lúc.** Các lệnh ghi (`discover`, `crawl`, `run`, `snapshot-videos`, `relabel`, `dedupe`…) xin khóa `data/crawler.lock`; có tiến trình khác thì dừng ngay và báo PID. `status`, `models`, `replay` không cần khóa.
- **Mỗi bình luận chỉ ghi một lần.** Trước khi ghi, crawler giữ chỗ `comment_id` trong bảng `seen` bằng một lệnh nguyên tử, và mọi thứ nằm trong một giao dịch: Kafka lỗi thì quay lui, không sinh bản trùng. Kafka được gửi trước, file ghi sau.
- Dọn dữ liệu cũ bị trùng: `python -m crawler.main dedupe --dry-run`, rồi `dedupe` (hay `dedupe --merge` để gộp mọi file thành một `comments.jsonl`). File gốc được sao lưu.

## 7. Thông tin tài khoản người bình luận

Mã kênh và tên thật chỉ lưu trong `state.db`; dữ liệu chung chỉ có `author_hash` và 6 trường `author_*`. Bình luận cào **mới** được gắn ngay lúc cào. Bình luận **cũ** phải tra ngược:

```bash
python -m crawler.main backfill-authors          # bình luận → kênh, tên (1 đơn vị/50 bình luận; 473 nghìn ≈ 9.500 đơn vị)
python -m crawler.main enrich-authors            # kênh → ngày tạo, số video, số người đăng ký (1 đơn vị/50 kênh)
python -m crawler.main apply-authors --dry-run   # xem độ phủ
python -m crawler.main apply-authors             # ghi vào data/raw/comments*.jsonl (có sao lưu)
```

Hết hạn mức giữa chừng thì hôm sau chạy lại đúng lệnh đó, nó làm tiếp. `apply-authors` báo **hash lệch salt** nếu `AUTHOR_SALT` khác lúc cào: khi đó mọi người phải dùng chung một salt.

## 8. Những điều cần biết khi dùng dữ liệu crawler

- Video có 0 bình luận vẫn được cào (video mới đăng); chỉ video tắt bình luận bị bỏ.
- Theo dõi trực tiếp chỉ bắt bình luận gốc mới; reply mới dưới bình luận cũ không được bắt. Với đề tài này chấp nhận được.
- Đọc *YouTube API Services Developer Policies* trước khi công bố bất kỳ bộ dữ liệu nào.

## 9. Chia việc cho hai máy

Dùng khi muốn chia khối lượng cho hai khóa API. Máy `p1` là máy **tổng hợp**: giữ dữ liệu chính, nhận dữ liệu của `p2` và ghi vào bộ dữ liệu. Lưu ý: chính sách YouTube coi việc chạy một crawler bằng hai project để nhân đôi hạn mức là vùng xám (quyết định 8 của [kế hoạch](../0-chung/ke-hoach.md#3-quyết-định-đang-chờ-trưởng-nhóm)); cách tuân thủ là một khóa, chạy lâu hơn, hay xin tăng hạn mức.

**Phải giống nhau giữa hai máy:** cùng commit code, cùng `config/pipeline.yaml`, **cùng `AUTHOR_SALT`** (khác salt thì không gộp được người viết), cùng múi giờ, `window_weeks`, `output.layout: single`.

**Khác nhau:**

| | p1 | p2 |
|---|---|---|
| `YOUTUBE_API_KEY` | khóa của p1 | khóa của p2 (project riêng) |
| `CRAWLER_WORKER` | `p1` | `p2` |
| Kênh phụ trách | kênh không ghi `owner` | kênh có `owner: p2` |
| `KAFKA_BOOTSTRAP` | theo pipeline của nhóm | để trống; p1 đẩy Kafka sau khi gộp |

Đổi cách chia thì sửa `owner:` trong `config/pipeline.yaml`, commit, cả hai `git pull`. Một kênh chỉ có **một** owner.

**Cài máy p2 (một lần):** làm như mục 1 với `CRAWLER_WORKER=p2`, chép `data/state.db` từ máy p1 sang (để không cào lại từ đầu), rồi chạy `python -m crawler.main worker-init` (xóa sổ hạn mức của p1 trong bản sao, in danh sách kênh p2 phụ trách) và `status`.

**Việc A: tra tài khoản cho bình luận cũ, chia đôi.** p1 gửi p2 file `comments.jsonl` (chỉ để đọc mã bình luận; không đặt vào `data/raw/` của p2):

```bash
# máy p2
python -m crawler.main backfill-authors --part 2/2 --ids-from share/comments_p1.jsonl
python -m crawler.main enrich-authors
python -m crawler.main authors-export                 # → data/raw/authors-export-p2.jsonl, gửi cho p1
# máy p1, song song
python -m crawler.main backfill-authors --part 1/2
python -m crawler.main enrich-authors
python -m crawler.main authors-import <đường dẫn>/authors-export-p2.jsonl
python -m crawler.main apply-authors --dry-run && python -m crawler.main apply-authors
```

**Việc B: cào hằng ngày.** Trên p2, `discover`, `crawl`, `snapshot-videos` (hay `run`) chỉ đụng tới kênh `owner: p2`.

**Gộp về p1** (mỗi tuần, hay trước khi phân tích): p2 gửi `comments.jsonl` và `videos.jsonl`; p1 chép vào `data/raw/` với tên có hậu tố (`comments-p2.jsonl`, `videos-p2.jsonl`), chạy `python -m crawler.main dedupe --merge` rồi `python check_data.py`. Gộp xong, p2 đổi tên file của mình để lần sau chỉ gửi phần mới. **Chỉ máy p1** chạy `apply-authors`, `dedupe --merge`, `repair-missing`, `relabel` trên dữ liệu chính.
