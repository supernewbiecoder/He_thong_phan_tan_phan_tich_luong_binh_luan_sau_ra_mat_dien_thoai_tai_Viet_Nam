"""Mục đích: Lệnh chạy cả chuỗi xử lý theo lô (docs/0-chung/luong-xu-ly.md mục 2): tùy chọn một lượt crawler, tầng 2 → suy luận → aggregates và Q1–Q5 → khai thác thêm, và tùy chọn nạp MongoDB cho dashboard; cập nhật lần cuối: 2026-12-06.

Chạy từ gốc repo, mỗi ngày một lần sau khi crawler đã lấy thêm dữ liệu (hoặc bất cứ khi nào cần số mới):
    python -m src.run                          # cả 4 bước, từ tầng 2 tới khai thác thêm
    python -m src.run --tu suy_luan            # bỏ qua tầng 2 (file tầng 2 đã có và không đổi)
    python -m src.run --den suy_luan           # dừng trước bước phân tích
    python -m src.run --den nap_db             # thêm bước nạp MongoDB (MONGO_URI, MONGO_DB) cho dashboard
    python -m src.run --tu kham_pha --den nap_db   # chỉ tính lại khai thác thêm rồi nạp DB
    python -m src.run --tu nap_db --den nap_db # chỉ nạp lại DB từ kết quả đã có
    python -m src.run --absa-dir artifacts/absa/full_train/phobert   # suy luận bằng mô hình ABSA đã lưu thay luật mốc
    python -m src.run --tu thu_thap --den nap_db --absa-dir artifacts/absa/full_train/phobert   # trọn vòng, có crawler

Mặc định bắt đầu từ tầng 2 và dừng sau bước khai thác thêm, để máy không có MongoDB vẫn chạy được chuỗi; bước nap_db
phải gọi rõ. Bước thu_thap (crawler một lượt: discover rồi crawl, chạy trong src/ingest như hướng dẫn tầng 1) cũng
phải gọi rõ bằng --tu thu_thap: nó gọi YouTube API bằng khóa trong src/ingest/.env và tốn hạn mức. Crawler chỉ ghi
nối vào src/ingest/data/raw/ và giữ khóa ghi, nên không chạy chồng lên `python -m crawler.main run` đang chạy.

Mỗi bước ghi đè kết quả của lần chạy trước (không cộng dồn), nên chạy lại bao nhiêu lần cũng ra cùng kết quả
với cùng dữ liệu vào. Bước phân tích là code của Công việc 12, đọc bộ 4 máy ở config/analysis.yaml, và chỉ đếm
mention của phiên bản ghi trong manifest của file mention (luật mốc: MODEL_VERSION; mô hình: phiên bản trong
metadata.json của mô hình), nên chạy --tu phan_tich sau một lần suy luận bằng mô hình vẫn đếm đúng phiên bản đó.
Bước kham_pha tính lại các phép đo khai thác thêm (docs/5-phan-tich/dac-ta-kham-pha.md) trên chính file tầng 2 và
file mention vừa ghi, để tab Khai thác thêm của dashboard theo cùng dữ liệu với các tab khác.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

GOC_REPO = Path(__file__).resolve().parents[1]
INGEST = GOC_REPO / "src" / "ingest"
RAW = INGEST / "data" / "raw" / "comments.jsonl"
DA_XU_LY = GOC_REPO / "data" / "processed" / "comments.jsonl"
MENTION = GOC_REPO / "data" / "aspect_mentions.jsonl"
AGG_DIR = GOC_REPO / "data" / "aggregates" / "current"
DANH_MUC = GOC_REPO / "config" / "pipeline.yaml"
KHAM_PHA = GOC_REPO / "data" / "kham_pha" / "kham_pha.json"   # kết quả bước kham_pha; manifest nằm cạnh
CAC_BUOC = ("thu_thap", "tien_xu_ly", "suy_luan", "phan_tich", "kham_pha", "nap_db")
MAC_DINH_TU = "tien_xu_ly"   # thu_thap gọi YouTube API, chỉ chạy khi ghi rõ --tu thu_thap
MAC_DINH_DEN = "kham_pha"    # nap_db cần MongoDB, chỉ chạy khi ghi rõ --den nap_db
LENH_THU_THAP = ("discover", "crawl")   # tìm video mới theo kênh, rồi cào bình luận (docs/1-thu-thap/huong-dan.md mục 2)


def thu_thap() -> int:
    """Chạy crawler một lượt: `python -m crawler.main discover` rồi `crawl`, trong src/ingest. Crawler tự đọc .env,
    state.db, config/pipeline.yaml và ghi nối vào src/ingest/data/raw/. Trả mã thoát của lệnh lỗi đầu tiên, 0 nếu xong."""
    import subprocess
    if not (INGEST / ".env").exists():
        print(f"Thiếu {INGEST / '.env'} (khóa YouTube API, AUTHOR_SALT). Xem docs/1-thu-thap/huong-dan.md mục 1.",
              file=sys.stderr)
        return 2
    for lenh in LENH_THU_THAP:
        print(f"   python -m crawler.main {lenh}", file=sys.stderr)
        ma = subprocess.run([sys.executable, "-m", "crawler.main", lenh], cwd=INGEST).returncode
        if ma != 0:
            print(f"Crawler dừng ở lệnh {lenh} (mã {ma}): đọc log ở trên. Các bước sau không chạy.", file=sys.stderr)
            return ma
    return 0


def kham_pha() -> int:
    """Chạy các phép đo khai thác thêm trên đúng file tầng 2, file mention và danh mục máy của chuỗi. Ghi đè
    kham_pha.json, mau_duyet.json và kham_pha.manifest.json trong data/kham_pha/. Trả 2 nếu thiếu file vào."""
    from src.analysis import explore_run
    thieu = [str(p) for p in (DA_XU_LY, MENTION, DANH_MUC) if not p.exists()]
    if thieu:
        print(f"Thiếu file cho bước khai thác thêm: {thieu}. Chạy các bước trước.", file=sys.stderr)
        return 2
    kq = explore_run.run(DA_XU_LY, MENTION, DANH_MUC, KHAM_PHA.parent)
    so = kq.get("data") or {}
    print(f"   {kq.get('explore_version')}: {so.get('comments', 0):,} bình luận ({so.get('valid_comments', 0):,} hợp lệ), "
          f"{so.get('opinion_units', 0):,} lượt khen chê của nhãn {kq.get('model_version')} → {KHAM_PHA.parent}",
          file=sys.stderr)
    return 0


def nap_db() -> int:
    """Tạo collection, index (init_db) rồi nạp danh mục máy, bình luận tầng 2, mention, aggregates, Q1–Q5, và kết quả
    khai thác thêm nếu đã có `data/kham_pha/kham_pha.json`, kèm giờ tính trong manifest (docs/6-luu-tru/huong-dan.md mục 4.2)."""
    import os

    from pymongo import MongoClient
    from pymongo.errors import PyMongoError

    from src.storage import init_db, load_db
    uri, ten_db = os.getenv("MONGO_URI", "mongodb://localhost:27017"), os.getenv("MONGO_DB", "smartphone_analytics")
    can = [DA_XU_LY, MENTION, AGG_DIR / "aggregates.jsonl", AGG_DIR / "business_questions.json"]
    thieu = [str(p) for p in can if not p.exists()]
    if thieu:
        print(f"Thiếu kết quả để nạp: {thieu}. Chạy các bước trước.", file=sys.stderr)
        return 2
    file_kham_pha = KHAM_PHA if KHAM_PHA.exists() else None
    if file_kham_pha is None:
        print(f"   Chưa có {KHAM_PHA.relative_to(GOC_REPO).as_posix()}: tab Khai thác thêm sẽ trống "
              "(chạy python -m src.run --tu kham_pha --den nap_db).", file=sys.stderr)
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")   # không có MongoDB thì dừng, không âm thầm ghi vào bộ nhớ
        init_db.init_database(client, db_name=ten_db)
        for dong in load_db.load_all(client[ten_db], models=DANH_MUC, comments=DA_XU_LY, mentions=MENTION,
                                     aggregates=AGG_DIR / "aggregates.jsonl",
                                     analysis=AGG_DIR / "business_questions.json", explore=file_kham_pha):
            print(f"   {dong}", file=sys.stderr)
    except PyMongoError as loi:
        print(f"Không nạp được MongoDB ({type(loi).__name__}). Kiểm MONGO_URI và MongoDB đã chạy chưa.",
              file=sys.stderr)
        return 2
    except ValueError as loi:
        print(f"Dữ liệu không nạp được: {loi}", file=sys.stderr)
        return 2
    return 0


def phien_ban_mention(mention: Path = MENTION) -> str:
    """`model_version` của file mention đang có, đọc ở manifest bước suy luận ghi cạnh file. Không có manifest (file
    cũ) thì là `MODEL_VERSION` của luật mốc. Bước phân tích chỉ đếm mention của phiên bản này."""
    from src.models.run import MODEL_VERSION
    man = mention.with_suffix(".manifest.json")
    if man.exists():
        phien_ban = json.loads(man.read_text(encoding="utf-8")).get("model_version")
        if phien_ban:
            return phien_ban
    return MODEL_VERSION


def chay(tu: str = MAC_DINH_TU, den: str = MAC_DINH_DEN, absa_dir: Path | None = None) -> int:
    """Chạy các bước từ `tu` tới `den`; trả mã thoát (0 là xong). `absa_dir`: thư mục mô hình ABSA đã lưu, bước
    suy luận dùng mô hình này thay luật mốc."""
    buoc = CAC_BUOC[CAC_BUOC.index(tu):CAC_BUOC.index(den) + 1]
    if not buoc:
        print(f"--tu {tu} đứng sau --den {den}: không có bước nào để chạy", file=sys.stderr)
        return 2
    if absa_dir is not None:
        if "suy_luan" not in buoc:
            print("--absa-dir chỉ dùng cho bước suy_luan, mà các bước sắp chạy không có bước này", file=sys.stderr)
            return 2
        if not (Path(absa_dir) / "metadata.json").exists():   # dừng trước khi chạy tầng 2 hàng phút
            print(f"Không thấy mô hình ABSA: thiếu {Path(absa_dir) / 'metadata.json'}", file=sys.stderr)
            return 2
    for ten in buoc:
        t0 = time.time()
        print(f"== {ten} ==", file=sys.stderr)
        if ten == "thu_thap":
            ma = thu_thap()
            if ma != 0:
                return ma
        elif ten == "tien_xu_ly":
            from src.processing import run as tang_2
            if not RAW.exists():
                print(f"Không thấy dữ liệu raw: {RAW}", file=sys.stderr)
                return 2
            man = tang_2.chay(RAW, DA_XU_LY)
            print(f"   {man['ra']['so_dong']:,} bình luận → {DA_XU_LY}", file=sys.stderr)
        elif ten == "suy_luan":
            from src.models import run as suy_luan
            if not DA_XU_LY.exists():
                print(f"Không thấy file tầng 2: {DA_XU_LY}. Chạy bước tien_xu_ly trước.", file=sys.stderr)
                return 2
            man = suy_luan.chay(DA_XU_LY, MENTION, absa_dir=absa_dir)
            print(f"   {man['ra']['so_mention']:,} mention ({man['model_version']}) từ "
                  f"{man['ra_binh_luan']['so_binh_luan']:,} bình luận → {MENTION}", file=sys.stderr)
        elif ten == "kham_pha":
            ma = kham_pha()
            if ma != 0:
                return ma
        elif ten == "nap_db":
            ma = nap_db()
            if ma != 0:
                return ma
        else:
            from src.analysis import build_aggregates
            from src.models.run import file_binh_luan_cv12
            phien_ban = phien_ban_mention(MENTION)
            print(f"   đếm mention của phiên bản {phien_ban}", file=sys.stderr)
            ma = build_aggregates.main(["--mentions", str(MENTION), "--comments", str(file_binh_luan_cv12(MENTION)),
                                        "--model-version", phien_ban])
            if ma != 0:
                print("Bước phân tích dừng. Hay gặp nhất: bộ 4 máy trong config/analysis.yaml không có mention nào. "
                      "Đọc thông báo lỗi JSON ở trên.", file=sys.stderr)
                return ma
        print(f"   xong sau {time.time() - t0:.0f} giây", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Chạy cả chuỗi xử lý theo lô (docs/0-chung/luong-xu-ly.md)")
    p.add_argument("--tu", choices=CAC_BUOC, default=MAC_DINH_TU,
                   help=f"bắt đầu từ bước nào (mặc định {MAC_DINH_TU}; thu_thap gọi YouTube API, cần src/ingest/.env)")
    p.add_argument("--den", choices=CAC_BUOC, default=MAC_DINH_DEN,
                   help=f"dừng sau bước nào (mặc định {MAC_DINH_DEN}, tức khai thác thêm; nap_db cần MongoDB)")
    p.add_argument("--absa-dir", type=Path, default=None,
                   help="thư mục mô hình ABSA đã lưu (vd artifacts/absa/full_train/phobert); mặc định suy luận bằng luật mốc")
    a = p.parse_args(argv)
    return chay(a.tu, a.den, a.absa_dir)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
