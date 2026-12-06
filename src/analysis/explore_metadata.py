"""Mục đích: Phép đo khai thác thêm chỉ dùng thông tin của bình luận, không dùng nhãn mô hình: hãng của máy, bình luận hợp lệ, đối thủ khai báo, mức tập trung người viết và video, khán giả chung giữa các máy, tuổi tài khoản, kênh của người viết, nhịp thời gian, chủ kênh trả lời, độ phủ reply (docs/5-phan-tich/dac-ta-kham-pha.md mục 1, 3.1–3.4); cập nhật lần cuối: 2026-12-06."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

import numpy as np

from src.models.target_model import gap_chu

VN = timezone(timedelta(hours=7))   # Việt Nam không đổi giờ theo mùa
OTHER_BRAND = "Khác"
BRAND_BY_FIRST_WORD = {
    "iphone": "Apple", "samsung": "Samsung", "galaxy": "Samsung", "xiaomi": "Xiaomi", "redmi": "Xiaomi",
    "poco": "Xiaomi", "google": "Google", "pixel": "Google", "oppo": "Oppo", "vivo": "Vivo", "huawei": "Huawei",
    "honor": "Honor", "realme": "Realme", "oneplus": "OnePlus", "sony": "Sony", "lg": "LG", "htc": "HTC",
}
MIN_AUTHORS_AUDIENCE = 1000   # mục 3.2: chỉ xét máy có từ 1.000 người viết
MATRIX_SIZE = 25              # bản đồ nhiệt: 25 máy nhiều người viết nhất
NEIGHBORS = 5
TOP_PAIRS = 15
NEW_ACCOUNT_DAYS = 30         # mục 3.3: tài khoản mới
MIN_COMMENTS_AGE = 1000
TOP_AGE_MODELS = 10
AGE_BUCKETS = ((0, 7, "duoi_7_ngay"), (7, 30, "7_30_ngay"), (30, 365, "30_ngay_1_nam"),
               (365, 3 * 365, "1_3_nam"), (3 * 365, math.inf, "tren_3_nam"))
NEGATIVE_AGE = "am"
CHANNEL_BUCKETS = ((0, 1, "0"), (1, 10, "1_9"), (10, 100, "10_99"), (100, 1000, "100_999"),
                   (1000, 100000, "1k_99k"), (100000, math.inf, "tu_100k"))   # mục 3.3: kênh người viết
WEEKDAYS = ("thu_2", "thu_3", "thu_4", "thu_5", "thu_6", "thu_7", "chu_nhat")


def brand_of(title: str | None) -> str:
    """Hãng theo chữ đầu tiên của tên máy (mục 1); chữ lạ hay không có tên thì `Khác`."""
    words = gap_chu(title or "").split()
    return BRAND_BY_FIRST_WORD.get(words[0], OTHER_BRAND) if words else OTHER_BRAND


def is_valid_comment(r: dict) -> bool:
    """Bình luận hợp lệ (mục 1): tiếng Việt, không spam, không phải chủ kênh."""
    return bool(r.get("is_vietnamese")) and not r.get("is_spam") and not r.get("author_is_creator")


def video_models(model_field: str | None) -> list[str]:
    """Các máy của video, từ trường `model` dạng `a|b` (mục 1)."""
    return [x for x in (model_field or "").split("|") if x]


def single_model(models: list[str]) -> str | None:
    """Máy duy nhất của video; video so sánh nhiều máy thì None. Khán giả chung, trùng hãng (mục 3.2) và
    tuần kể từ ra mắt (mục 3.4) chỉ dùng video một máy."""
    return models[0] if len(models) == 1 else None


def read_rival_pairs(path: str | Path) -> set[frozenset]:
    """Các cặp (máy chính, đối thủ) khai ở `rivals` của config/pipeline.yaml."""
    import yaml   # chỉ cần khi đọc danh mục

    data = yaml.safe_load(Path(path).read_text(encoding="utf-8-sig")) or {}
    pairs = set()
    for item in data.get("models") or []:
        if not isinstance(item, dict):
            continue
        for rival in item.get("rivals") or []:
            name = rival if isinstance(rival, str) else (rival or {}).get("name")
            if name and name != item.get("name"):
                pairs.add(frozenset((item["name"], name)))
    return pairs


def share(part: float, whole: float) -> float | None:
    return part / whole if whole else None


def parse_time(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def time_parts(published_at: str | None) -> tuple[int, int] | None:
    """(giờ, thứ) theo giờ Việt Nam; thứ: 0 là thứ Hai."""
    t = parse_time(published_at)
    if t is None:
        return None
    t = t.astimezone(VN)
    return t.hour, t.weekday()


def concentration(counts) -> dict:
    """Mức tập trung (mục 3.1): `counts` là số bình luận của từng người viết, hay của từng video."""
    v = sorted((int(x) for x in counts), reverse=True)
    n, total = len(v), sum(v)
    if not n or not total:
        return {"units": n, "comments": total}

    def top(frac: float) -> float:
        return sum(v[:max(1, int(n * frac))]) / total

    return {"units": n, "comments": total, "share_single": sum(x == 1 for x in v) / n,
            "top1pct_share": top(0.01), "top10pct_share": top(0.10), "median": float(median(v)), "max": v[0]}


def effective_units(counts) -> float:
    """Số đơn vị hiệu dụng (Σn)² / Σn²: 20 video đều nhau thì ra 20, một video chiếm hết thì ra gần 1."""
    v = [x for x in counts if x > 0]
    q = sum(x * x for x in v)
    return sum(v) ** 2 / q if q else 0.0


def jaccard(a: set, b: set) -> float:
    inter = len(a & b)
    union = len(a) + len(b) - inter
    return inter / union if union else 0.0


def cluster_order(models: list[str], jac: dict[tuple[str, str], float]) -> list[str]:
    """Thứ tự máy theo phân cụm thứ bậc (average linkage trên 1 − Jaccard), để máy giống nhau nằm cạnh nhau."""
    if len(models) < 3:
        return list(models)
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform

    d = np.array([[0.0 if a == b else 1.0 - jac[(a, b)] for b in models] for a in models])
    return [models[i] for i in leaves_list(linkage(squareform(d, checks=False), method="average"))]


def shared_audience(audience: dict[str, set], titles: dict[str, str | None], rival_pairs: set[frozenset], *,
                    min_authors: int = MIN_AUTHORS_AUDIENCE, matrix_size: int = MATRIX_SIZE,
                    neighbors: int = NEIGHBORS, top_pairs: int = TOP_PAIRS) -> dict:
    """Khán giả chung giữa các máy (mục 3.2). `audience`: {mã máy: tập mã người viết}."""
    models = sorted((m for m, s in audience.items() if len(s) >= min_authors), key=lambda m: (-len(audience[m]), m))
    jac: dict[tuple[str, str], float] = {}
    for i, a in enumerate(models):
        for b in models[i + 1:]:
            jac[(a, b)] = jac[(b, a)] = jaccard(audience[a], audience[b])
    brand = {m: brand_of(titles.get(m)) for m in models}
    pairs = sorted(((a, b) for i, a in enumerate(models) for b in models[i + 1:]), key=lambda p: (-jac[p], p))
    near = {a: sorted((b for b in models if b != a), key=lambda b: (-jac[(a, b)], b))[:neighbors] for a in models}
    same_brand = [sum(brand[b] == brand[a] for b in near[a]) / len(near[a]) for a in models if near[a]]
    rival_rows = []
    for a in models:
        declared = sorted(next(iter(p - {a})) for p in rival_pairs if a in p and len(p) == 2 and (p - {a}) <= set(models))
        if declared:
            rival_rows.append({"model": a, "title": titles.get(a), "declared_rivals": len(declared),
                               "in_top_neighbors": sum(r in near[a] for r in declared)})
    rival_j = [jac[p] for p in pairs if frozenset(p) in rival_pairs]
    other_j = [jac[p] for p in pairs if frozenset(p) not in rival_pairs]
    order = cluster_order(models[:matrix_size], jac)
    return {
        "min_authors": min_authors, "models_considered": len(models),
        "authors_by_model": {m: len(audience[m]) for m in models},
        "top_pairs": [{"a": a, "b": b, "title_a": titles.get(a), "title_b": titles.get(b), "jaccard": jac[(a, b)],
                       "same_brand": brand[a] == brand[b], "declared_rivals": frozenset((a, b)) in rival_pairs}
                      for a, b in pairs[:top_pairs]],
        "neighbors": {a: [{"model": b, "jaccard": jac[(a, b)]} for b in near[a]] for a in models},
        "same_brand_neighbor_share": float(np.mean(same_brand)) if same_brand else None,
        "declared_rivals": {"models_with_rivals": len(rival_rows),
                            "declared": sum(r["declared_rivals"] for r in rival_rows),
                            "in_top_neighbors": sum(r["in_top_neighbors"] for r in rival_rows), "rows": rival_rows},
        "jaccard_median_rival_pairs": float(median(rival_j)) if rival_j else None,
        "jaccard_median_other_pairs": float(median(other_j)) if other_j else None,
        "rival_pairs_considered": len(rival_j),
        "matrix": {"models": order, "titles": [titles.get(m) for m in order],
                   "values": [[1.0 if a == b else round(jac[(a, b)], 4) for b in order] for a in order]},
    }


def brand_overlap(brands_by_author: dict, *, min_authors: int = MIN_AUTHORS_AUDIENCE) -> dict:
    """Người viết qua nhiều hãng (mục 3.2): `brands_by_author` là {mã người viết: tập hãng của video}."""
    authors_by_brand: dict[str, set] = defaultdict(set)
    multi = 0
    for a, brands in brands_by_author.items():
        named = {b for b in brands if b != OTHER_BRAND}
        multi += len(named) >= 2
        for b in named:
            authors_by_brand[b].add(a)
    brands = sorted((b for b, s in authors_by_brand.items() if len(s) >= min_authors),
                    key=lambda b: (-len(authors_by_brand[b]), b))
    return {
        "authors": len(brands_by_author), "authors_multi_brand": multi,
        "multi_brand_share": share(multi, len(brands_by_author)),
        "authors_by_brand": {b: len(authors_by_brand[b]) for b in brands},
        "also_wrote_under": {a: {b: len(authors_by_brand[a] & authors_by_brand[b]) / len(authors_by_brand[a])
                                 for b in brands if b != a} for a in brands},
    }


def account_age_days(published_at: str | None, created_at: str | None) -> float | None:
    """Tuổi tài khoản lúc viết, tính bằng ngày (mục 3.3)."""
    p, c = parse_time(published_at), parse_time(created_at)
    if p is None or c is None:
        return None
    return (p - c).total_seconds() / 86400


def age_bucket(days: float | None) -> str | None:
    if days is None:
        return None
    if days < 0:
        return NEGATIVE_AGE
    return next(name for lo, hi, name in AGE_BUCKETS if lo <= days < hi)


def account_age_summary(buckets: Counter, ages: list[float], unknown: int, by_model: dict[str, list[int]],
                        titles: dict[str, str | None], *, min_comments: int = MIN_COMMENTS_AGE,
                        top: int = TOP_AGE_MODELS) -> dict:
    """`by_model`: {mã máy: [số bình luận biết tuổi tài khoản, số bình luận từ tài khoản mới]}."""
    known = sum(buckets.values())
    valid = [a for a in ages if a >= 0]
    rows = [{"model": m, "title": titles.get(m), "comments": n, "new_account_share": new / n}
            for m, (n, new) in by_model.items() if n >= min_comments]
    rows.sort(key=lambda r: (-r["new_account_share"], r["model"]))
    new_total = buckets.get("duoi_7_ngay", 0) + buckets.get("7_30_ngay", 0)
    return {
        "known": known, "unknown": unknown, "negative": buckets.get(NEGATIVE_AGE, 0),
        "bucket_share": {name: share(buckets.get(name, 0), known) for _, _, name in AGE_BUCKETS},
        "median_days": float(median(valid)) if valid else None,
        "new_account_days": NEW_ACCOUNT_DAYS, "new_account_share": share(new_total, known),
        "models_considered": len(rows),
        "median_model_new_share": float(median(r["new_account_share"] for r in rows)) if rows else None,
        "top_models": rows[:top],
    }


def channel_bucket(count: int | float | None) -> str | None:
    """Nhóm của số người đăng ký hay số video của kênh người viết (mục 3.3); không biết hay âm thì None."""
    if count is None or count < 0:
        return None
    return next(name for lo, hi, name in CHANNEL_BUCKETS if lo <= count < hi)


def channel_summary(subscriber_buckets: Counter, video_buckets: Counter, empty: int, unknown: int,
                    by_model: dict[str, list[int]], titles: dict[str, str | None], *,
                    min_comments: int = MIN_COMMENTS_AGE, top: int = TOP_AGE_MODELS) -> dict:
    """Kênh của người viết (mục 3.3). `by_model`: {mã máy: [số bình luận biết thông tin kênh, số từ kênh trống]}."""
    known = sum(subscriber_buckets.values())
    rows = [{"model": m, "title": titles.get(m), "comments": n, "empty_share": e / n}
            for m, (n, e) in by_model.items() if n >= min_comments]
    rows.sort(key=lambda r: (-r["empty_share"], r["model"]))
    return {
        "known": known, "unknown": unknown,
        "subscriber_share": {name: share(subscriber_buckets.get(name, 0), known) for _, _, name in CHANNEL_BUCKETS},
        "video_share": {name: share(video_buckets.get(name, 0), known) for _, _, name in CHANNEL_BUCKETS},
        "empty_share": share(empty, known), "models_considered": len(rows),
        "median_model_empty_share": float(median(r["empty_share"] for r in rows)) if rows else None,
        "top_models": rows[:top],
    }


def rhythm_summary(hours: Counter, weekdays: Counter, weeks: Counter, days: list[int]) -> dict:
    """Giờ, thứ (giờ Việt Nam) và tuần kể từ ra mắt (mục 3.4)."""
    nh, nw, nk = sum(hours.values()), sum(weekdays.values()), sum(weeks.values())
    return {
        "hour_share": [share(hours.get(h, 0), nh) for h in range(24)],
        "peak_hours": [h for h, _ in sorted(hours.items(), key=lambda x: (-x[1], x[0]))[:3]],
        "weekday_share": {WEEKDAYS[d]: share(weekdays.get(d, 0), nw) for d in range(7)},
        "comments_with_launch": nk,
        "week_share": {str(w): share(weeks.get(w, 0), nk) for w in (1, 2, 3, 4)},
        "median_day": float(median(days)) if days else None,
    }


def reply_delay_summary(delays_hours: list[float]) -> dict:
    """Độ trễ trả lời tính bằng giờ (mục 3.4); trễ âm là lỗi dữ liệu, đếm riêng."""
    ok = sorted(d for d in delays_hours if d >= 0)
    n = len(ok)
    if not n:
        return {"replies": 0, "negative": len(delays_hours)}
    q = np.quantile(ok, [0.5, 0.75, 0.9])
    return {"replies": n, "negative": len(delays_hours) - n, "median_hours": float(q[0]),
            "p75_hours": float(q[1]), "p90_hours": float(q[2]),
            "within_1h": sum(d <= 1 for d in ok) / n, "within_24h": sum(d <= 24 for d in ok) / n,
            "within_7d": sum(d <= 168 for d in ok) / n}


def creator_summary(creator_comments: int, creator_replies: int, videos_with_comments: int,
                    creator_by_video: Counter) -> dict:
    """Chủ kênh trả lời (mục 3.4), đếm trên mọi bình luận."""
    return {"creator_comments": creator_comments, "reply_share": share(creator_replies, creator_comments),
            "videos_with_comments": videos_with_comments, "videos_with_creator": len(creator_by_video),
            "video_share": share(len(creator_by_video), videos_with_comments),
            "median_per_video": float(median(creator_by_video.values())) if creator_by_video else None}


def reply_coverage(reply_count_sum: int, replies_fetched: int) -> dict:
    """Độ phủ reply (mục 3.4): reply lấy được so với `reply_count` YouTube báo ở bình luận gốc."""
    return {"reply_count_reported": reply_count_sum, "replies_fetched": replies_fetched,
            "coverage": share(replies_fetched, reply_count_sum)}
