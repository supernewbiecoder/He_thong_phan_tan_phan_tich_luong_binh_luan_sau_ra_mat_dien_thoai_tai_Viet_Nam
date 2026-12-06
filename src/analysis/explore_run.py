"""Mục đích: Chạy mọi phép đo khai thác thêm (docs/5-phan-tich/dac-ta-kham-pha.md): đọc file tầng 2, file nhận xét của bước suy luận và danh mục máy, ghi data/kham_pha/kham_pha.json (chỉ số đếm), mau_duyet.json (comment_id để duyệt tay) và manifest; cập nhật lần cuối: 2026-12-06.

Chạy từ gốc repo:
    python -m src.analysis.explore_run
    python -m src.analysis.explore_run --limit 20000 --output data/thu/kham_pha    # chạy thử trên phần đầu các file
Sau đó vẽ hình cho báo cáo: python -m src.analysis.explore_figures
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from statistics import median

from src.analysis import explore_metadata as EM
from src.analysis import explore_opinions as EO
from src.analysis import explore_text as ET
from src.io_utils import GOC, sha256, tuong_doi
from src.models.target_model import BoNhanMay, doc_danh_muc

EXPLORE_VERSION = "explore-1.0"
DEFAULT_COMMENTS = GOC / "data" / "processed" / "comments.jsonl"
DEFAULT_MENTIONS = GOC / "data" / "aspect_mentions.jsonl"
DEFAULT_CATALOG = GOC / "config" / "pipeline.yaml"
DEFAULT_OUTPUT = GOC / "data" / "kham_pha"
REVIEW_SAMPLE = 50   # số comment_id mẫu cho mỗi luật cần duyệt tay


def read_jsonl(path: Path, limit: int | None = None):
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if limit is not None and i >= limit:
                break
            if line.strip():
                yield json.loads(line)


def write_json(path: Path, obj) -> None:
    """Ghi file tạm rồi đổi tên: chạy lỗi giữa chừng không để lại file dở."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tam")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def stable_sample(ids, n: int = REVIEW_SAMPLE) -> list[str]:
    """Mẫu cố định: n mã có băm md5 nhỏ nhất, chạy lại ra cùng mẫu, không thiên về đầu file."""
    return sorted(set(ids), key=lambda c: (hashlib.md5(c.encode()).hexdigest(), c))[:n]


def _week(days: object) -> int | None:
    return days // 7 + 1 if isinstance(days, int) and 0 <= days < 28 else None


def run(comments_path: Path = DEFAULT_COMMENTS, mentions_path: Path = DEFAULT_MENTIONS,
        catalog_path: Path = DEFAULT_CATALOG, output_dir: Path = DEFAULT_OUTPUT, limit: int | None = None) -> dict:
    """Chạy cả luồng, ghi ba file vào `output_dir`, trả kết quả (dict của kham_pha.json)."""
    t0 = time.time()
    catalog = doc_danh_muc(catalog_path)
    titles = {m: v.get("title") for m, v in catalog.items()}
    launch = {m: v.get("launch_date") for m, v in catalog.items()}
    rival_pairs = EM.read_rival_pairs(catalog_path)
    matcher = BoNhanMay(catalog)

    # Lượt 1, file nhận xét: mệnh đề nào là tài liệu của cụm lời chê (mục 3.13).
    defect_keys: dict[str, set] = defaultdict(set)
    model_version = None
    for m in read_jsonl(mentions_path, limit):
        model_version = model_version or m.get("model_version")
        if (m.get("sentiment") == EO.NEG and m.get("aspect") in ET.DEFECT_ASPECTS and not m.get("author_is_creator")
                and (m.get("is_owner") is True or "bao_loi" in (m.get("purposes") or []))):
            defect_keys[m["comment_id"]].add((m.get("clause_idx"), m["aspect"]))

    # Lượt 2, file tầng 2: mọi phép đo trên thông tin của bình luận và trên chữ.
    authors: dict[str, int] = {}

    def author_id(h: str | None) -> int:
        return authors.setdefault(h or "", len(authors))

    n_all = n_valid = 0
    pipeline_version = None
    per_author, per_video = Counter(), Counter()
    audience: dict[str, set] = defaultdict(set)
    brands_by_author: dict[int, set] = defaultdict(set)
    age_buckets, ages, age_unknown = Counter(), [], 0
    age_by_model: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    hours, weekdays, weeks, days = Counter(), Counter(), Counter(), []
    top_time: dict[str, float] = {}
    reply_times: list[tuple[str, float]] = []
    creator_n = creator_replies = 0
    creator_by_video = Counter()
    videos_all = set()
    reply_count_sum = replies_fetched = 0
    meta: dict[str, tuple[int, bool | None]] = {}
    sub_buckets, video_buckets, n_empty, channel_unknown = Counter(), Counter(), 0, 0
    empty_by_model: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    prices_by_model: dict[str, list[float]] = defaultdict(list)
    price_cids, n_price = [], 0
    upgrade_pairs, upgrade_cids, upgrade_brands = Counter(), defaultdict(list), Counter()
    pair_counts, pairs_by_cid = Counter(), {}
    emoji_all, n_emoji, emojis_by_cid = Counter(), 0, {}
    defect_docs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for r in read_jsonl(comments_path, limit):
        n_all += 1
        pipeline_version = pipeline_version or r.get("pipeline_version")
        cid, vid, pid = r["comment_id"], r.get("video_id"), r.get("parent_id")
        videos_all.add(vid)
        if pid:
            replies_fetched += 1
        else:
            reply_count_sum += int(r.get("reply_count") or 0)
        if r.get("author_is_creator"):
            creator_n += 1
            creator_replies += bool(pid)
            creator_by_video[vid] += 1
        if not EM.is_valid_comment(r):
            continue
        n_valid += 1
        a = author_id(r.get("author_hash"))
        per_author[a] += 1
        per_video[vid] += 1
        models = EM.video_models(r.get("model"))
        only = EM.single_model(models)
        if only:   # video so sánh làm khán giả hai máy trùng nhau một cách máy móc (mục 3.2)
            audience[only].add(a)
            brands_by_author[a].add(EM.brand_of(titles.get(only)))
        t = EM.parse_time(r.get("published_at"))
        if t is not None:
            tv = t.astimezone(EM.VN)
            hours[tv.hour] += 1
            weekdays[tv.weekday()] += 1
            if only and launch.get(only):
                d = (tv.date() - date.fromisoformat(launch[only])).days
                if 0 <= d < 28:
                    weeks[d // 7 + 1] += 1
                    days.append(d)
            if pid:
                reply_times.append((pid, t.timestamp()))
            else:
                top_time[cid] = t.timestamp()
        age = EM.account_age_days(r.get("published_at"), r.get("author_channel_created_at"))
        new = None
        if age is None:
            age_unknown += 1
        else:
            age_buckets[EM.age_bucket(age)] += 1
            ages.append(age)
            new = 0 <= age < EM.NEW_ACCOUNT_DAYS
            for mm in models:
                age_by_model[mm][0] += 1
                age_by_model[mm][1] += new
        meta[cid] = (int(r.get("like_count") or 0), new)
        subs, uploads = EM.channel_bucket(r.get("author_subscriber_count")), EM.channel_bucket(r.get("author_video_count"))
        if subs is None or uploads is None:
            channel_unknown += 1
        else:
            sub_buckets[subs] += 1
            video_buckets[uploads] += 1
            empty = subs == "0" and uploads == "0"   # kênh trống (mục 3.3)
            n_empty += empty
            for mm in models:
                empty_by_model[mm][0] += 1
                empty_by_model[mm][1] += empty

        text_clean = r.get("text_clean") or ""
        named = matcher.tim(text_clean)
        prices = ET.find_prices(r.get("text_norm"))
        if prices:
            n_price += 1
            target = ET.price_target(named, models)
            if target:
                prices_by_model[target].append(float(median(prices)))
                price_cids.append(cid)
        phone_pairs, brand_pairs = ET.find_upgrades(text_clean, matcher, titles)
        for pair in phone_pairs:
            upgrade_pairs[pair] += 1
            upgrade_cids[pair].append(cid)
        upgrade_brands.update(brand_pairs)
        if len(set(named)) >= 2:
            pp = ET.pairs_named(named)
            pair_counts.update(pp)
            pairs_by_cid[cid] = pp
        em = r.get("emojis") or []
        if em:
            n_emoji += 1
            emoji_all.update(em)
            emojis_by_cid[cid] = tuple(em)
        if cid in defect_keys:
            clauses = r.get("clauses") or []
            for idx, aspect in defect_keys[cid]:
                if isinstance(idx, int) and 0 <= idx < len(clauses):
                    text = clauses[idx].get("text_norm") or clauses[idx].get("text") or ""
                    if text.strip():
                        defect_docs[aspect].append((cid, text))

    # Lượt 3, file nhận xét: lượt khen chê, mục đích, câu so sánh.
    units: list[EO.Unit] = []
    seen_units = set()
    comment_purposes: dict[str, tuple] = {}
    purpose_cache: dict[tuple, frozenset] = {}
    aspect_pairs = set()
    aspect_counts, aspect_by_purpose = Counter(), defaultdict(Counter)
    compare_cids = set()
    n_mentions = 0
    for m in read_jsonl(mentions_path, limit):
        n_mentions += 1
        if m.get("author_is_creator"):
            continue
        cid, aspect, sentiment = m["comment_id"], m.get("aspect"), m.get("sentiment")
        video_brand = EM.brand_of(titles.get(next(iter(EM.video_models(m.get("video_model"))), None)))
        purposes = m.get("purposes") or []
        if cid not in comment_purposes:
            key = tuple(sorted(purposes))
            comment_purposes[cid] = (purpose_cache.setdefault(key, frozenset(key)), video_brand, bool(m.get("parent_id")))
        if (cid, aspect) not in aspect_pairs:
            aspect_pairs.add((cid, aspect))
            aspect_counts[aspect] += 1
            for p in EO.LIFT_PURPOSES:
                if p in purposes:
                    aspect_by_purpose[p][aspect] += 1
        if sentiment == "so_sanh":
            compare_cids.add(cid)
        target = m.get("target_model")
        if sentiment in (EO.POS, EO.NEG) and target:
            k = (cid, target, aspect, sentiment)
            if k in seen_units:
                continue
            seen_units.add(k)
            likes, new = meta.get(cid, (0, None))
            units.append(EO.Unit(cid, m.get("parent_id"), target, aspect, sentiment, author_id(m.get("author_hash")),
                                 likes, new, m.get("is_owner") is True, m.get("video_id"),
                                 _week(m.get("days_since_launch")), video_brand))
    del seen_units, aspect_pairs

    # Tính.
    delays = [(t - top_time[p]) / 3600 for p, t in reply_times if p in top_time]
    polarity: dict[str, set] = defaultdict(set)
    for u in units:
        polarity[u.comment_id].add(u.sentiment)
    emoji_pos, emoji_neg = Counter(), Counter()
    for cid, s in polarity.items():
        em = emojis_by_cid.get(cid)
        if em and s == {EO.POS}:
            emoji_pos.update(em)
        elif em and s == {EO.NEG}:
            emoji_neg.update(em)
    pair_counts_compare = Counter()
    for cid, pp in pairs_by_cid.items():
        if cid in compare_cids:
            pair_counts_compare.update(pp)
    clusters, cluster_review = ET.defect_clusters(defect_docs)
    top_upgrades = ET.upgrade_summary(upgrade_pairs, upgrade_brands, titles)

    result = {
        "explore_version": EXPLORE_VERSION, "model_version": model_version, "pipeline_version": pipeline_version,
        "number_kinds": {
            "direct": ["authors", "videos", "shared_audience", "brand_overlap", "account_age", "author_channels",
                       "rhythm", "reply_delay", "creators", "reply_coverage"],
            "illustrative": ["data_sufficiency", "net_variants", "likes_by_aspect", "rebuttal", "purposes",
                             "owner_gap", "prices", "upgrades", "co_mentions", "defect_clusters", "emoji"]},
        "data": {"comments": n_all, "valid_comments": n_valid, "mentions": n_mentions, "opinion_units": len(units),
                 "videos": len(videos_all)},
        "authors": EM.concentration(per_author.values()),
        "videos": EM.concentration(per_video.values()),
        "shared_audience": EM.shared_audience(audience, titles, rival_pairs),
        "brand_overlap": EM.brand_overlap(brands_by_author),
        "account_age": EM.account_age_summary(age_buckets, ages, age_unknown, age_by_model, titles),
        "author_channels": EM.channel_summary(sub_buckets, video_buckets, n_empty, channel_unknown, empty_by_model,
                                              titles),
        "rhythm": EM.rhythm_summary(hours, weekdays, weeks, days),
        "reply_delay": EM.reply_delay_summary(delays),
        "creators": EM.creator_summary(creator_n, creator_replies, len(videos_all), creator_by_video),
        "reply_coverage": EM.reply_coverage(reply_count_sum, replies_fetched),
        "data_sufficiency": EO.data_sufficiency(units, titles),
        "net_variants": EO.net_variants(units, titles),
        "likes_by_aspect": EO.likes_by_aspect(units),
        "rebuttal": EO.rebuttal(units),
        "purposes": EO.purposes_summary(comment_purposes, aspect_counts, aspect_by_purpose),
        "owner_gap": EO.owner_gap(units),
        "prices": ET.price_summary(prices_by_model, titles, launch, n_price, n_valid),
        "upgrades": top_upgrades,
        "co_mentions": ET.co_mention_summary(pair_counts, pair_counts_compare, titles, rival_pairs),
        "defect_clusters": clusters,
        "emoji": ET.emoji_summary(emoji_all, n_emoji, n_valid, emoji_pos, emoji_neg),
    }
    review = {
        "note": "Chỉ có comment_id. Tra chữ trong data/processed/comments.jsonl; không chép chữ ra file trong git.",
        "prices": stable_sample(price_cids),
        "upgrades": {f"{p['from']}>{p['to']}": stable_sample(upgrade_cids[(p["from"], p["to"])], 5)
                     for p in top_upgrades["top_pairs"]},
        "co_mentions_compare": stable_sample([c for c in pairs_by_cid if c in compare_cids]),
        "defect_clusters": cluster_review,
        "top_liked_negative": EO.top_liked(units),
    }
    output_dir = Path(output_dir)
    write_json(output_dir / "kham_pha.json", result)
    write_json(output_dir / "mau_duyet.json", review)
    import numpy, scipy, sklearn   # ghi phiên bản thư viện vào manifest
    manifest = {
        "explore_version": EXPLORE_VERSION, "model_version": model_version, "pipeline_version": pipeline_version,
        "run_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "seconds": round(time.time() - t0, 1),
        "limit": limit,
        "inputs": {
            "comments": {"file": tuong_doi(Path(comments_path)), "lines_read": n_all, "sha256": sha256(Path(comments_path))},
            "mentions": {"file": tuong_doi(Path(mentions_path)), "lines_read": n_mentions,
                         "sha256": sha256(Path(mentions_path))},
            "catalog": {"file": tuong_doi(Path(catalog_path)), "sha256": sha256(Path(catalog_path))},
        },
        "outputs": {name: {"file": tuong_doi(output_dir / name), "sha256": sha256(output_dir / name)}
                    for name in ("kham_pha.json", "mau_duyet.json")},
        "libraries": {"numpy": numpy.__version__, "scipy": scipy.__version__, "scikit-learn": sklearn.__version__,
                      "python": sys.version.split()[0]},
    }
    write_json(output_dir / "kham_pha.manifest.json", manifest)
    return result


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Khai thác thêm từ dữ liệu bình luận (docs/5-phan-tich/dac-ta-kham-pha.md)")
    p.add_argument("--comments", type=Path, default=DEFAULT_COMMENTS, help="file tầng 2")
    p.add_argument("--mentions", type=Path, default=DEFAULT_MENTIONS, help="file nhận xét của bước suy luận")
    p.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG, help="danh mục máy")
    p.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="thư mục ghi kết quả")
    p.add_argument("--limit", type=int, help="chỉ đọc N dòng đầu mỗi file (chạy thử)")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for f in (a.comments, a.mentions, a.catalog):
        if not Path(f).exists():
            print(f"Thiếu file: {f}", file=sys.stderr)
            return 2
    res = run(a.comments, a.mentions, a.catalog, a.output, a.limit)
    d = res["data"]
    print(f"{EXPLORE_VERSION}: {d['comments']:,} bình luận ({d['valid_comments']:,} hợp lệ), {d['mentions']:,} nhận xét, "
          f"{d['opinion_units']:,} lượt khen chê. Ghi vào {tuong_doi(Path(a.output))}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
