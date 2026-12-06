"""Mục đích: Phép đo khai thác thêm dùng lại nhãn PhoBERT đã chạy (số liệu minh họa): độ đủ dữ liệu theo máy, Net theo bốn cách đếm, like theo nhãn, phản bác trong chuỗi trả lời, mục đích bình luận, người đã dùng so với người chưa dùng (docs/5-phan-tich/dac-ta-kham-pha.md mục 3.5–3.9); cập nhật lần cuối: 2026-12-06."""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import median
from typing import NamedTuple

from src.analysis.explore_metadata import effective_units, share
from src.analysis.questions import InferenceSettings
from src.labeling.final_labels import ASPECTS

POS, NEG = "tich_cuc", "tieu_cuc"
MIN_UNITS_NET = 300        # mục 3.6
NET_GAP = 5.0
MIN_PAIRS = 100            # mục 3.7
MIN_UNITS_OWNER = 100      # mục 3.9
MIN_COMMENTS_BRAND = 1000  # mục 3.8
MIN_LIFT_PAIRS = 30
LIFT_PURPOSES = ("hoi", "de_nghi", "bao_loi")
ARGUE_PURPOSES = ("tranh_luan", "cong_kich")
TOP_LIKED = 10


class Unit(NamedTuple):
    """Một lượt khen hay chê: bộ (bình luận, máy được nhắc, nhãn, thái độ), kèm thông tin để đếm."""
    comment_id: str
    parent_id: str | None
    model: str               # máy được nhắc
    aspect: str
    sentiment: str           # tich_cuc | tieu_cuc
    author: int              # số thứ tự người viết trong bộ nhớ, không phải author_hash
    likes: int
    new_account: bool | None
    owner: bool
    video_id: str | None
    week: int | None         # tuần 1–4 kể từ ra mắt của máy được nhắc
    video_brand: str


def net(pos: float, neg: float) -> float | None:
    """Net = 100 × (khen − chê) / (khen + chê)."""
    return 100.0 * (pos - neg) / (pos + neg) if pos + neg > 0 else None


def _enough(per_video: Counter, s: InferenceSettings) -> bool:
    v = [x for x in per_video.values() if x > 0]
    return sum(v) >= s.min_count and len(v) >= s.min_videos and effective_units(v) + 1e-9 >= s.min_videos


def data_sufficiency(units: list[Unit], titles: dict, settings: InferenceSettings | None = None) -> dict:
    """Độ đủ dữ liệu theo máy (mục 3.5), cùng ngưỡng với code Q1–Q5."""
    s = settings or InferenceSettings()
    overall: dict[str, Counter] = defaultdict(Counter)
    by_aspect: dict[tuple, Counter] = defaultdict(Counter)
    by_week: dict[tuple, Counter] = defaultdict(Counter)
    by_half: dict[tuple, Counter] = defaultdict(Counter)
    for u in units:
        overall[u.model][u.video_id] += 1
        by_aspect[(u.model, u.aspect)][u.video_id] += 1
        if u.week:
            by_week[(u.model, u.week)][u.video_id] += 1
            by_half[(u.model, 1 if u.week <= 2 else 2)][u.video_id] += 1
    rows = []
    for m, per_video in overall.items():
        rows.append({
            "model": m, "title": titles.get(m), "units": sum(per_video.values()), "videos": len(per_video),
            "effective_videos": round(effective_units(per_video.values()), 2),
            "q1_overall": _enough(per_video, s),
            "weeks_ok": sum(_enough(by_week.get((m, w), Counter()), s) for w in (1, 2, 3, 4)),
            "halves_ok": all(_enough(by_half.get((m, h), Counter()), s) for h in (1, 2)),
            "aspects_ok": [a for a in ASPECTS if _enough(by_aspect.get((m, a), Counter()), s)],
        })
    rows.sort(key=lambda r: (-r["units"], r["model"]))
    return {
        "thresholds": {"min_count": s.min_count, "min_videos": s.min_videos, "min_effective_videos": s.min_videos},
        "models": len(rows),
        "q1_overall": sum(r["q1_overall"] for r in rows),
        "q1_all_weeks": sum(r["weeks_ok"] == 4 for r in rows),
        "q1_halves": sum(r["halves_ok"] for r in rows),
        "q2_at_least_6_aspects": sum(len(r["aspects_ok"]) >= 6 for r in rows),
        "q2_all_aspects": sum(len(r["aspects_ok"]) == len(ASPECTS) for r in rows),
        "rows": rows,
    }


def net_variants(units: list[Unit], titles: dict, *, min_units: int = MIN_UNITS_NET, gap: float = NET_GAP) -> dict:
    """Net theo bốn cách đếm (mục 3.6): bình thường, mỗi người một phiếu, theo like, bỏ tài khoản mới."""
    by: dict[str, Counter] = defaultdict(Counter)
    votes = set()
    for u in units:
        k = "pos" if u.sentiment == POS else "neg"
        r = by[u.model]
        r[k] += 1
        r[k + "_like"] += 1 + max(0, u.likes or 0)
        if u.new_account is not True:
            r[k + "_old"] += 1
        votes.add((u.author, u.model, u.aspect, u.sentiment))
    one = Counter((m, "pos" if s == POS else "neg") for _, m, _, s in votes)
    rows = []
    for m, r in by.items():
        if r["pos"] + r["neg"] < min_units:
            continue
        rows.append({"model": m, "title": titles.get(m), "units": r["pos"] + r["neg"], "net": net(r["pos"], r["neg"]),
                     "net_one_vote": net(one[(m, "pos")], one[(m, "neg")]),
                     "net_like": net(r["pos_like"], r["neg_like"]),
                     "net_without_new_accounts": net(r["pos_old"], r["neg_old"])})
    rows.sort(key=lambda x: (-x["units"], x["model"]))
    summary = {}
    for key in ("net_one_vote", "net_like", "net_without_new_accounts"):
        diffs = sorted(((abs(r[key] - r["net"]), r["model"]) for r in rows if r[key] is not None),
                       key=lambda x: (-x[0], x[1]))
        summary[key] = {
            "models": len(diffs),
            "median_abs_diff": float(median(d for d, _ in diffs)) if diffs else None,
            "max_abs_diff": diffs[0][0] if diffs else None, "max_model": diffs[0][1] if diffs else None,
            "models_diff_ge_gap": sum(d >= gap for d, _ in diffs),
            "sign_flips": sorted(r["model"] for r in rows if r[key] is not None and r["net"] * r[key] < 0),
        }
    return {"min_units": min_units, "gap": gap, "rows": rows, "summary": summary}


def likes_by_aspect(units: list[Unit]) -> dict:
    """Like trung bình của một lượt khen và một lượt chê, theo nhãn (mục 3.6)."""
    acc: dict[str, Counter] = defaultdict(Counter)
    for u in units:
        k = "pos" if u.sentiment == POS else "neg"
        acc[u.aspect][k] += 1
        acc[u.aspect][k + "_likes"] += max(0, u.likes or 0)
        acc[u.aspect][k + "_liked"] += (u.likes or 0) > 0
    return {a: {"pos": c["pos"], "neg": c["neg"],
                "mean_likes_pos": share(c["pos_likes"], c["pos"]), "mean_likes_neg": share(c["neg_likes"], c["neg"]),
                "liked_share_pos": share(c["pos_liked"], c["pos"]), "liked_share_neg": share(c["neg_liked"], c["neg"])}
            for a, c in sorted(acc.items())}


def top_liked(units: list[Unit], sentiment: str = NEG, per_aspect: int = TOP_LIKED) -> dict[str, list[str]]:
    """comment_id của các lượt (mặc định: chê) nhiều like nhất theo nhãn, để người duyệt tay."""
    best: dict[str, dict[str, int]] = defaultdict(dict)
    for u in units:
        if u.sentiment == sentiment and u.likes > 0:
            best[u.aspect][u.comment_id] = max(u.likes, best[u.aspect].get(u.comment_id, 0))
    return {a: [c for c, _ in sorted(d.items(), key=lambda x: (-x[1], x[0]))[:per_aspect]]
            for a, d in sorted(best.items())}


def rebuttal(units: list[Unit], *, min_pairs: int = MIN_PAIRS) -> dict:
    """Phản bác trong chuỗi trả lời (mục 3.7): reply và bình luận gốc nói về cùng (máy, nhãn)."""
    stance: dict[str, dict[tuple, set]] = defaultdict(lambda: defaultdict(set))
    parent, brand = {}, {}
    for u in units:
        stance[u.comment_id][(u.model, u.aspect)].add(u.sentiment)
        if u.parent_id:
            parent[u.comment_id] = u.parent_id
        brand[u.comment_id] = u.video_brand
    total, by_aspect, by_brand = Counter(), defaultdict(Counter), defaultdict(Counter)
    replies = 0
    for cid, pid in parent.items():
        p = stance.get(pid)
        if not p:
            continue
        compared = False
        for key, rs in stance[cid].items():
            ps = p.get(key)
            if not ps:
                continue
            compared = True
            kind = "mixed" if len(ps) > 1 or len(rs) > 1 else ("same" if ps == rs else "opposite")
            total[kind] += 1
            by_aspect[key[1]][kind] += 1
            by_brand[brand[cid]][kind] += 1
        replies += compared

    def pack(c: Counter) -> dict:
        return {"opposite": c["opposite"], "same": c["same"], "mixed": c["mixed"],
                "rebuttal_share": share(c["opposite"], c["opposite"] + c["same"])}

    def keep(groups: dict) -> dict:
        return {g: pack(c) for g, c in sorted(groups.items()) if c["opposite"] + c["same"] >= min_pairs}

    return {"replies_compared": replies, "overall": pack(total), "by_aspect": keep(by_aspect),
            "by_brand": keep(by_brand), "min_pairs": min_pairs}


def purposes_summary(comment_purposes: dict[str, tuple], aspect_counts: Counter,
                     aspect_by_purpose: dict[str, Counter], *, min_comments: int = MIN_COMMENTS_BRAND,
                     min_lift_pairs: int = MIN_LIFT_PAIRS) -> dict:
    """Mục đích bình luận (mục 3.8). `comment_purposes`: {comment_id: (tập mục đích, hãng của video, là reply)};
    `aspect_counts`: số cặp (bình luận, nhãn) theo nhãn; `aspect_by_purpose`: như trên, riêng từng mục đích."""
    by_brand: dict[str, Counter] = defaultdict(Counter)
    n_brand = Counter()
    overall = Counter()
    argue = {"reply": Counter(), "top": Counter()}
    for purposes, brand, is_reply in comment_purposes.values():
        n_brand[brand] += 1
        group = argue["reply" if is_reply else "top"]
        group["n"] += 1
        for p in purposes:
            by_brand[brand][p] += 1
            overall[p] += 1
            group[p] += 1
    n = len(comment_purposes)
    all_purposes = sorted(overall)
    total_pairs = sum(aspect_counts.values())
    lift = {}
    for p in LIFT_PURPOSES:
        c = aspect_by_purpose.get(p, Counter())
        tp = sum(c.values())
        lift[p] = {a: {"pairs": c[a], "lift": (c[a] / tp) / (aspect_counts[a] / total_pairs)}
                   for a in sorted(aspect_counts) if c[a] >= min_lift_pairs and tp and aspect_counts[a]}
    return {
        "comments": n, "overall_share": {p: overall[p] / n for p in all_purposes} if n else {},
        "by_brand": {b: {"comments": n_brand[b], "share": {p: by_brand[b][p] / n_brand[b] for p in all_purposes}}
                     for b in sorted(n_brand, key=lambda b: (-n_brand[b], b)) if n_brand[b] >= min_comments},
        "argue_reply_vs_top": {p: {"reply": share(argue["reply"][p], argue["reply"]["n"]),
                                   "top": share(argue["top"][p], argue["top"]["n"])} for p in ARGUE_PURPOSES},
        "lift": lift,
    }


def owner_gap(units: list[Unit], *, min_units: int = MIN_UNITS_OWNER) -> dict:
    """Net của người đã dùng so với người còn lại, theo nhãn (mục 3.9)."""
    acc: dict[tuple, Counter] = defaultdict(Counter)
    for u in units:
        acc[(u.aspect, u.owner)]["pos" if u.sentiment == POS else "neg"] += 1
    rows = {}
    for a in sorted({k[0] for k in acc}):
        o, x = acc.get((a, True), Counter()), acc.get((a, False), Counter())
        if o["pos"] + o["neg"] >= min_units and x["pos"] + x["neg"] >= min_units:
            no, nx = net(o["pos"], o["neg"]), net(x["pos"], x["neg"])
            rows[a] = {"owner_units": o["pos"] + o["neg"], "owner_net": no,
                       "other_units": x["pos"] + x["neg"], "other_net": nx, "diff": no - nx}
    po = sum(c["pos"] for (a, ow), c in acc.items() if ow)
    no_ = sum(c["neg"] for (a, ow), c in acc.items() if ow)
    px = sum(c["pos"] for (a, ow), c in acc.items() if not ow)
    nx_ = sum(c["neg"] for (a, ow), c in acc.items() if not ow)
    return {"overall": {"owner_units": po + no_, "owner_net": net(po, no_), "other_units": px + nx_,
                        "other_net": net(px, nx_)}, "by_aspect": rows, "min_units": min_units}
