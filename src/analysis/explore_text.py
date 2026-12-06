"""Mục đích: Phép đo khai thác thêm dựa trên chữ bình luận, không huấn luyện mô hình (số liệu minh họa): luật bắt giá được nhắc, luật bắt chuyện lên đời, cặp máy được nhắc cùng nhau, cụm lời chê để gợi ý bộ loại lỗi cho Q5, emoji (docs/5-phan-tich/dac-ta-kham-pha.md mục 3.10–3.14); cập nhật lần cuối: 2026-12-06."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np

from src.analysis.explore_metadata import brand_of, share
from src.models.target_model import gap_chu

PRICE_MIN, PRICE_MAX = 1.0, 100.0   # triệu đồng
MIN_PRICE_COMMENTS = 30
MIN_UPGRADE_PAIR = 5
TOP_CO_MENTIONS = 20
TOP_EMOJI, TOP_EMOJI_POLARITY = 10, 5
DEFECT_ASPECTS = ("pin_sac", "man_hinh", "hieu_nang", "camera", "thiet_ke", "do_ben", "phan_mem", "phan_cung_khac",
                  "bao_hanh_sua_chua", "may_chung")
TOP_TERMS = 8
REVIEW_PER_CLUSTER = 5

# Mục 3.10. "25tr", "30 triệu", "20 củ", "33,9 triệu"; số dính sau đơn vị là phần lẻ: "1tr5" = 1,5.
_PRICE_UNIT = re.compile(r"(?<![\d.,])(\d{1,3})(?:[.,](\d{1,2}))?\s?(?:tr|triệu|trieu|củ)(\d{1,3})?(?![^\W\d_])")
_PRICE_FULL = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){2})(?![.,]?\d)")     # 33.990.000
_PRICE_THOUSAND = re.compile(r"(?<![\d.,])(\d{4,6})\s?k(?![^\W\d_])")           # 33990k

# Mục 3.11, chạy trên chữ đã bỏ dấu. Động từ đứng trước "từ" không bắt buộc ("mình từ ip11 lên 15 pro max").
_SEGMENT = r"([a-z0-9+ ]{1,40}?)"
_UPGRADE = re.compile(r"\b(?:(?:len doi|doi|chuyen|nang cap|up|nhay)\s+)?(?:may\s+)?tu\s+" + _SEGMENT
                      + r"\s+(?:len doi|len|sang|qua)\s+([a-z0-9+ ]{1,40})")
_DROP = re.compile(r"\bbo\s+" + _SEGMENT + r"\s+(?:sang|qua)\s+([a-z0-9+ ]{1,40})")
# Bên không có tên máy thì lấy hãng theo từ chỉ hãng; "ip11" vẫn nhận "ip" vì sau nó là số.
BRAND_WORDS = {"iphone": "Apple", "ip": "Apple", "apple": "Apple", "samsung": "Samsung", "ss": "Samsung",
               "galaxy": "Samsung", "xiaomi": "Xiaomi", "redmi": "Xiaomi", "poco": "Xiaomi", "oppo": "Oppo",
               "vivo": "Vivo", "pixel": "Google", "google": "Google", "huawei": "Huawei", "honor": "Honor",
               "realme": "Realme", "oneplus": "OnePlus", "sony": "Sony", "xperia": "Sony", "lg": "LG", "htc": "HTC"}
_BRAND_WORD = re.compile(r"(?<![a-z])(" + "|".join(sorted(BRAND_WORDS, key=len, reverse=True)) + r")(?![a-z])")

# Mục 3.13: từ dừng (âm tiết hư, đại từ, trợ từ, từ chung như "máy", "dùng", tên hãng) và token thay thế của bước
# chuẩn hóa. Giữ "không", "chưa": lỗi hay được tả bằng phủ định ("không sạc được").
STOPWORDS = frozenset("""
là thì mà và của có cho với này kia đó ấy thế nào được bị đã đang sẽ rồi cũng vẫn còn nữa lại ra vào một những các
cái con người mình tôi tao mày bạn anh em chị ông bà nó họ chúng ta ai gì đâu sao vì nên nếu khi để như từ trong
trên dưới về theo đến tới hay hoặc nhưng thôi luôn rất quá lắm hơn nhất chỉ mới vừa đều cứ ạ à ơi nhé nha nhỉ đi
làm thấy biết nói muốn cần phải thật vậy kiểu chứ mấy nhiều ít bao giờ lúc vãi máy dùng xài điện thoại
iphone ip apple samsung ss galaxy xiaomi redmi oppo vivo pixel huawei
url email phone user
""".split())


def find_prices(text_norm: str | None) -> list[float]:
    """Các mức giá (triệu đồng, từ 1 tới 100) trong một bình luận đã chuẩn hóa (mục 3.10)."""
    text = text_norm or ""
    out = []
    for m in _PRICE_UNIT.finditer(text):
        whole, dec, tail = m.groups()
        if dec and tail:   # "33,9tr5": không rõ nghĩa
            continue
        frac = dec or tail
        out.append(int(whole) + (int(frac) / 10 ** len(frac) if frac else 0.0))
    out += [int(re.sub(r"[.,]", "", m.group(1))) / 1e6 for m in _PRICE_FULL.finditer(text)]
    out += [int(m.group(1)) / 1000 for m in _PRICE_THOUSAND.finditer(text)]
    return [round(v, 3) for v in out if PRICE_MIN <= v <= PRICE_MAX]


def price_target(named: list[str], video_models: list[str]) -> str | None:
    """Máy của mức giá (mục 3.10): máy duy nhất được gọi tên; không gọi tên máy nào thì máy của video một máy."""
    if len(named) == 1:
        return named[0]
    if not named and len(video_models) == 1:
        return video_models[0]
    return None


def price_summary(prices_by_model: dict[str, list[float]], titles: dict, launch: dict, comments_with_price: int,
                  valid_comments: int, *, min_comments: int = MIN_PRICE_COMMENTS) -> dict:
    rows = []
    for m, v in prices_by_model.items():
        if len(v) < min_comments:
            continue
        q = np.quantile(v, [0.25, 0.5, 0.75])
        rows.append({"model": m, "title": titles.get(m), "brand": brand_of(titles.get(m)), "launch_date": launch.get(m),
                     "comments": len(v), "p25": float(q[0]), "median": float(q[1]), "p75": float(q[2])})
    rows.sort(key=lambda r: (-r["comments"], r["model"]))
    return {"comments_with_price": comments_with_price, "share_of_valid": share(comments_with_price, valid_comments),
            "comments_assigned": sum(len(v) for v in prices_by_model.values()), "min_comments": min_comments,
            "rows": rows}


def brand_word(segment: str) -> str | None:
    """Hãng theo từ chỉ hãng đầu tiên trong một đoạn chữ đã bỏ dấu."""
    m = _BRAND_WORD.search(segment)
    return BRAND_WORDS[m.group(1)] if m else None


def _starts_with_number(segment: str) -> bool:
    return bool(re.match(r"\s*\d", segment))


def _with_other_name(segment: str, other: list[str], matcher, titles: dict) -> list[str]:
    """Bên chỉ ghi số đời ("15 pro max"): ghép chữ đầu tên máy bên kia ("iphone 15 pro max") rồi tìm lại."""
    if not other or not _starts_with_number(segment):
        return []
    first = gap_chu(titles.get(other[0]) or "").split()[:1]
    return matcher.tim(f"{first[0]} {segment}") if first else []


def find_upgrades(text: str | None, matcher, titles: dict) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Câu kiểu "lên đời từ A lên B", "bỏ A sang B" (mục 3.11). Trả (các cặp máy cũ → mới, các cặp hãng cũ → mới).
    Cặp máy cần cả hai bên có tên máy; cặp hãng lấy hãng của máy, bên nào không có tên máy thì theo từ chỉ hãng,
    bên chỉ ghi số đời thì coi là cùng hãng với bên kia."""
    g = gap_chu(text or "")
    phones, brands = [], []
    for pattern in (_UPGRADE, _DROP):
        for m in pattern.finditer(g):
            sa, sb = m.group(1), m.group(2)
            a, b = matcher.tim(sa), matcher.tim(sb)
            a = a or _with_other_name(sa, b, matcher, titles)
            b = b or _with_other_name(sb, a, matcher, titles)
            if a and b and a[0] == b[0]:
                continue
            if a and b:
                phones.append((a[0], b[0]))
            ba = brand_of(titles.get(a[0])) if a else brand_word(sa)
            bb = brand_of(titles.get(b[0])) if b else brand_word(sb)
            ba = ba or (bb if _starts_with_number(sa) else None)
            bb = bb or (ba if _starts_with_number(sb) else None)
            if ba and bb:
                brands.append((ba, bb))
    return list(dict.fromkeys(phones)), list(dict.fromkeys(brands))


def upgrade_summary(pairs: Counter, brand_pairs: Counter, titles: dict, *, min_count: int = MIN_UPGRADE_PAIR) -> dict:
    """`pairs`: số lần mỗi cặp máy (cũ, mới); `brand_pairs`: số lần mỗi cặp hãng (cũ, mới), gồm cả cặp chỉ có hãng."""
    total_brand = sum(brand_pairs.values())
    switch = sum(n for (ba, bb), n in brand_pairs.items() if ba != bb)
    top = sorted(((a, b, n) for (a, b), n in pairs.items() if n >= min_count), key=lambda x: (-x[2], x[0], x[1]))
    return {"phone_mentions": sum(pairs.values()), "distinct_phone_pairs": len(pairs),
            "brand_mentions": total_brand, "brand_switch_share": share(switch, total_brand),
            "top_pairs": [{"from": a, "to": b, "from_title": titles.get(a), "to_title": titles.get(b), "count": n}
                          for a, b, n in top],
            "brand_flows": [{"from": ba, "to": bb, "count": n}
                            for (ba, bb), n in sorted(brand_pairs.items(), key=lambda x: (-x[1], x[0]))],
            "min_count": min_count}


def pairs_named(named: list[str]) -> list[tuple[str, str]]:
    """Các cặp máy (xếp A–Z) trong một bình luận gọi tên từ 2 máy (mục 3.12)."""
    return list(combinations(sorted(set(named)), 2))


def co_mention_summary(pair_counts: Counter, pair_counts_compare: Counter, titles: dict, rival_pairs: set[frozenset],
                       *, top: int = TOP_CO_MENTIONS) -> dict:
    def pack(counter: Counter) -> dict:
        best = sorted(counter.items(), key=lambda x: (-x[1], x[0]))[:top]
        rows = [{"a": a, "b": b, "title_a": titles.get(a), "title_b": titles.get(b), "count": n,
                 "same_brand": brand_of(titles.get(a)) == brand_of(titles.get(b)),
                 "declared_rivals": frozenset((a, b)) in rival_pairs} for (a, b), n in best]
        return {"comments_pairs": sum(counter.values()), "distinct_pairs": len(counter),
                "same_brand_share_top": share(sum(r["same_brand"] for r in rows), len(rows)),
                "declared_rival_share_top": share(sum(r["declared_rivals"] for r in rows), len(rows)), "top": rows}

    return {"all": pack(pair_counts), "comparison": pack(pair_counts_compare)}


def n_clusters(n_docs: int) -> int:
    """Số cụm theo số tài liệu (mục 3.13)."""
    return 6 if n_docs >= 500 else 4 if n_docs >= 200 else 3 if n_docs >= 100 else 0


def defect_clusters(docs_by_aspect: dict[str, list[tuple[str, str]]], *, min_df: int = 5, max_df: float = 0.5,
                    seed: int = 0, top_terms: int = TOP_TERMS,
                    per_cluster: int = REVIEW_PER_CLUSTER) -> tuple[dict, dict]:
    """Cụm lời chê theo nhãn (mục 3.13). `docs_by_aspect`: {nhãn: [(comment_id, chữ mệnh đề)]}.
    Trả (kết quả chỉ có số đếm và cụm từ, {nhãn: {cụm: [comment_id để duyệt tay]}})."""
    from sklearn.decomposition import NMF
    from sklearn.feature_extraction.text import TfidfVectorizer

    result, review = {}, {}
    for aspect in sorted(docs_by_aspect):
        docs = sorted(set(docs_by_aspect[aspect]))
        k = n_clusters(len(docs))
        if not k:
            continue
        vec = TfidfVectorizer(lowercase=True, token_pattern=r"(?u)\b[^\W\d_]{2,}\b", ngram_range=(1, 2),
                              min_df=min_df, max_df=max_df, sublinear_tf=True, stop_words=sorted(STOPWORDS))
        try:
            x = vec.fit_transform([t for _, t in docs])
        except ValueError:   # không còn từ nào sau khi lọc
            continue
        if x.shape[1] < k:
            continue
        nmf = NMF(n_components=k, init="nndsvd", random_state=seed, max_iter=500)
        w = nmf.fit_transform(x)
        terms = vec.get_feature_names_out()
        label = np.where(w.max(axis=1) > 0, w.argmax(axis=1), -1)
        clusters = []
        for i in range(k):
            idx = np.flatnonzero(label == i)
            clusters.append({"cluster": i + 1, "size": int(len(idx)), "share": len(idx) / len(docs),
                             "top_terms": [str(terms[j]) for j in nmf.components_[i].argsort()[::-1][:top_terms]]})
            best = sorted(idx, key=lambda d: (-w[d, i], docs[d][0]))[:per_cluster]
            review.setdefault(aspect, {})[str(i + 1)] = [docs[d][0] for d in best]
        clusters.sort(key=lambda c: (-c["size"], c["cluster"]))
        result[aspect] = {"documents": len(docs), "clusters": clusters, "unassigned": int((label == -1).sum())}
    return result, review


def emoji_summary(all_emoji: Counter, comments_with_emoji: int, valid_comments: int, positive_only: Counter,
                  negative_only: Counter) -> dict:
    """Emoji (mục 3.14): đếm theo lần xuất hiện."""
    def top(c: Counter, n: int) -> list[dict]:
        return [{"emoji": e, "count": k} for e, k in sorted(c.items(), key=lambda x: (-x[1], x[0]))[:n]]

    return {"comments_with_emoji": comments_with_emoji, "share_of_valid": share(comments_with_emoji, valid_comments),
            "top": top(all_emoji, TOP_EMOJI), "top_positive_only": top(positive_only, TOP_EMOJI_POLARITY),
            "top_negative_only": top(negative_only, TOP_EMOJI_POLARITY)}
