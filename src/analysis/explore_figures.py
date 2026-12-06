"""Mục đích: Vẽ hình cho báo cáo khai thác thêm từ data/kham_pha/kham_pha.json, chỉ dùng số tổng hợp (docs/5-phan-tich/dac-ta-kham-pha.md mục 4); cập nhật lần cuối: 2026-12-06.

Chạy từ gốc repo:
    python -m src.analysis.explore_figures

Đầu ra: docs/5-phan-tich/hinh-kham-pha/, tên file ở FIGURES. Phần nào không có số thì không vẽ, và xóa hình cũ cùng tên.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib_cache"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.transforms import ScaledTranslation

from src.io_utils import GOC, tuong_doi
from src.labeling.final_labels import NAMES

DEFAULT_INPUT = GOC / "data" / "kham_pha" / "kham_pha.json"
DEFAULT_OUTPUT = GOC / "docs" / "5-phan-tich" / "hinh-kham-pha"

# Màu theo bảng mặc định của cách vẽ đã chọn (nền sáng). Ba ô đầu của bảng màu phân loại qua kiểm mù màu
# cho mọi cặp; cam và xanh ngọc dưới 3:1 so với nền nên mọi số đều có trong bảng của báo cáo.
SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS, NEUTRAL = "#e7e7e7", "#c2c2c2", "#efefef"
SERIES = ("#257de0", "#f47230", "#00b894")
BLUE_LIGHT, BLUE_DARK = "#84b9f3", "#1b64be"      # hai bậc của một màu, cho hình quả tạ
BLUE_RAMP = ("#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e")
TOP_ROWS = 25                                     # hình Net: 25 máy nhiều lượt khen chê nhất
FLOW_BRANDS = 5                                   # hình lên đời: 5 hãng nhiều lần nhắc nhất, còn lại gộp
ILLUSTRATIVE = "Số liệu minh họa"
AGE_LABELS = (("duoi_7_ngay", "Dưới 7 ngày"), ("7_30_ngay", "7–30 ngày"), ("30_ngay_1_nam", "30 ngày – 1 năm"),
              ("1_3_nam", "1–3 năm"), ("tren_3_nam", "Trên 3 năm"))
WEEKDAY_LABELS = (("thu_2", "T2"), ("thu_3", "T3"), ("thu_4", "T4"), ("thu_5", "T5"), ("thu_6", "T6"),
                  ("thu_7", "T7"), ("chu_nhat", "CN"))


# ---------------------------------------------------------------- định dạng và khung chung

def _num(x: float, digits: int = 0) -> str:
    """Số kiểu Việt Nam: chấm ngăn nghìn, phẩy thập phân."""
    return f"{x:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _pct(x: float | None, digits: int = 0) -> str:
    return "–" if x is None else _num(100 * x, digits) + "%"


def _signed(x: float | None) -> str:
    return "–" if x is None else ("+" if x > 0 else "") + _num(x)


def _short(title: str | None) -> str:
    return (title or "?").replace("Samsung Galaxy ", "Galaxy ")


def _aspect(code: str) -> str:
    return NAMES.get(code, code).split(" (")[0]


def _style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
        "font.size": 9, "axes.titlesize": 9.5, "axes.titleweight": "normal", "axes.titlelocation": "left",
        "axes.titlecolor": INK, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0,
        "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "text.color": INK, "legend.frameon": False, "legend.fontsize": 8.5,
        "figure.dpi": 150, "savefig.dpi": 150,
    })


def _header(fig, title: str, subtitle: str) -> None:
    """Tên hình và dòng giải thích đặt trên vùng vẽ; lúc lưu, khung cắt sát sẽ gồm cả hai."""
    up = lambda pt: fig.transFigure + ScaledTranslation(0, pt / 72, fig.dpi_scale_trans)
    lines = subtitle.count("\n") + 1
    fig.text(0, 1, subtitle, transform=up(6), ha="left", va="bottom", fontsize=8.5, color=INK2, linespacing=1.3)
    fig.text(0, 1, title, transform=up(12 + 11.5 * lines), ha="left", va="bottom", fontsize=12, fontweight="bold",
             color=INK)


def _footer(fig, result: dict) -> None:
    down = fig.transFigure + ScaledTranslation(0, -6 / 72, fig.dpi_scale_trans)
    fig.text(0, 0, f"Nguồn: kham_pha.json · {result.get('explore_version')} · nhãn {result.get('model_version')} · "
                   f"tầng 2 {result.get('pipeline_version')}", transform=down, ha="left", va="top", fontsize=7,
             color=INK2)


def _percent_axis(axis) -> None:
    """Vạch ở số phần trăm tròn (bước 1, 2, 5, 10...), nhãn không làm tròn lệch khỏi vạch."""
    axis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    axis.set_major_formatter(FuncFormatter(lambda v, _: _pct(v, 0 if abs(v * 100 - round(v * 100)) < 1e-9 else 1)))


def _end_labels(ax, ys, values, fmt, pad: float) -> None:
    for y, v in zip(ys, values):
        ax.text(v + pad, y, fmt(v), va="center", ha="left", fontsize=8, color=INK)


def _ring(**kw) -> dict:
    """Điểm có viền màu nền để tách khỏi đường nối và điểm khác."""
    return {"edgecolors": SURFACE, "linewidths": 1.5, "zorder": 3, **kw}


# ---------------------------------------------------------------- các hình

def fig_shared_audience(res: dict):
    m = (res.get("shared_audience") or {}).get("matrix") or {}
    titles, values = m.get("titles") or [], m.get("values") or []
    n = len(titles)
    if n < 2:
        return None
    v = np.array(values, dtype=float)
    np.fill_diagonal(v, np.nan)
    cmap = LinearSegmentedColormap.from_list("xanh", BLUE_RAMP).with_extremes(bad=NEUTRAL)
    side = 0.29 * n + 2.2
    fig, ax = plt.subplots(figsize=(side + 1.3, side), layout="constrained")
    im = ax.imshow(v, cmap=cmap, vmin=0, vmax=float(np.nanmax(v)) or 1.0, interpolation="nearest")
    labels = [_short(t) for t in titles]
    ax.set_xticks(range(n), labels, rotation=60, ha="right", rotation_mode="anchor", fontsize=7.5)
    ax.set_yticks(range(n), labels, fontsize=7.5)
    ax.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=1.5)
    ax.grid(which="major", visible=False)
    ax.tick_params(which="both", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.55, pad=0.02, format=FuncFormatter(lambda x, _: _num(x, 2)))
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=7.5, colors=INK2)
    cb.set_label("Jaccard = người viết chung / người viết của cả hai máy", color=INK2, fontsize=8)
    _header(fig, "Khán giả chung giữa các máy",
            f"{n} máy nhiều người viết nhất, chỉ tính video nói về một máy. Thứ tự theo phân cụm thứ bậc; ô chéo để trống.")
    return fig


def fig_rhythm(res: dict):
    r = res.get("rhythm") or {}
    hours = r.get("hour_share") or []
    if len(hours) != 24:
        return None
    weekday = r.get("weekday_share") or {}
    weeks = r.get("week_share") or {}
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3), layout="constrained",
                             gridspec_kw={"width_ratios": [3.3, 1.5, 1.1]})
    ax = axes[0]
    ax.bar(range(24), hours, width=0.7, color=SERIES[0])
    peak = int(np.argmax(hours))
    ax.annotate(_pct(hours[peak], 1), (peak, hours[peak]), xytext=(0, 3), textcoords="offset points",
                ha="center", fontsize=8, color=INK)
    ax.set_xticks(range(0, 24, 3), [f"{h}h" for h in range(0, 24, 3)])
    ax.set_title("Theo giờ trong ngày (giờ Việt Nam)")
    ax = axes[1]
    wd = [weekday.get(k) or 0 for k, _ in WEEKDAY_LABELS]
    ax.bar(range(7), wd, width=0.6, color=SERIES[0])
    ax.set_xticks(range(7), [lbl for _, lbl in WEEKDAY_LABELS])
    ax.set_title("Theo thứ trong tuần")
    ax = axes[2]
    wk = [weeks.get(str(i)) or 0 for i in range(1, 5)]
    ax.bar(range(4), wk, width=0.6, color=SERIES[0])
    for i, x in enumerate(wk):
        ax.annotate(_pct(x), (i, x), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8, color=INK)
    ax.set_xticks(range(4), [f"Tuần {i}" for i in range(1, 5)])
    ax.set_title("Theo tuần sau ra mắt")
    for ax in axes:
        _percent_axis(ax.yaxis)
        ax.yaxis.grid(True)
        ax.set_ylim(0, max(ax.get_ylim()[1], 0) * 1.08)
    data = res.get("data") or {}
    _header(fig, "Khi nào người xem bình luận",
            f"Phần bình luận hợp lệ ({_num(data.get('valid_comments') or 0)} bình luận). Hình tuần chỉ tính "
            f"{_num(r.get('comments_with_launch') or 0)} bình luận dưới video một máy, trong 28 ngày đầu sau ra mắt.")
    return fig


def fig_account_age(res: dict):
    a = res.get("account_age") or {}
    buckets = a.get("bucket_share") or {}
    if not buckets:
        return None
    top = a.get("top_models") or []
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), layout="constrained", gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    vals = [buckets.get(k) or 0 for k, _ in AGE_LABELS]
    y = np.arange(len(vals))
    ax.barh(y, vals, height=0.6, color=SERIES[0])
    _end_labels(ax, y, vals, lambda v: _pct(v, 1), max(vals) * 0.02)
    ax.set_yticks(y, [lbl for _, lbl in AGE_LABELS])
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * 1.18)
    ax.set_title("Tuổi tài khoản lúc viết", pad=14)
    ax = axes[1]
    if top:
        vals = [t["new_account_share"] for t in top]
        y = np.arange(len(top))
        ax.barh(y, vals, height=0.6, color=SERIES[0])
        _end_labels(ax, y, vals, lambda v: _pct(v, 1), max(vals) * 0.02)
        ax.set_yticks(y, [_short(t["title"]) for t in top])
        ax.invert_yaxis()
        overall = a.get("new_account_share")
        if overall is not None:
            ax.axvline(overall, color=INK2, linewidth=0.8, zorder=2)
            ax.annotate(f"chung {_pct(overall, 1)}", (overall, -0.65), xytext=(3, 0), textcoords="offset points",
                        fontsize=8, color=INK2, va="center", annotation_clip=False)
        ax.set_xlim(0, max(vals) * 1.2)
        ax.set_title(f"Phần bình luận từ tài khoản mới: {len(top)} máy cao nhất", pad=14)
    else:
        ax.set_visible(False)
    for ax in axes:
        _percent_axis(ax.xaxis)
        ax.xaxis.grid(True)
    _header(fig, "Tuổi tài khoản của người bình luận",
            f"Tài khoản mới là dưới 30 ngày tuổi lúc viết. Hình bên phải xét máy có từ 1.000 bình luận biết tuổi tài khoản "
            f"({a.get('models_considered') or 0} máy). Đây chỉ là dấu hiệu, không kết luận có seeding.")
    return fig


def fig_net_variants(res: dict):
    nv = res.get("net_variants") or {}
    rows = sorted((r for r in nv.get("rows") or [] if r.get("net_like") is not None),
                  key=lambda r: (-r["units"], r["model"]))[:TOP_ROWS]
    if not rows:
        return None
    rows.sort(key=lambda r: (r["net"], r["model"]))
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(8.8, 0.3 * len(rows) + 1.4), layout="constrained")
    for i, r in enumerate(rows):
        ax.plot([r["net"], r["net_like"]], [i, i], color=GRID, linewidth=2, solid_capstyle="round", zorder=1)
    ax.scatter([r["net"] for r in rows], y, s=36, marker="o", color=SERIES[0], label="Bình thường", **_ring())
    ax.scatter([r["net_like"] for r in rows], y, s=36, marker="D", color=SERIES[1],
               label="Theo lượt thích (trọng số 1 + like)", **_ring())
    ax.axvline(0, color=AXIS, linewidth=0.8, zorder=0)
    ax.set_yticks(y, [_short(r["title"]) for r in rows])
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.xaxis.grid(True)
    ax.set_xlabel("Net = 100 × (khen − chê) / (khen + chê)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, handletextpad=0.2, columnspacing=1.2,
              borderaxespad=0.2)
    summary = nv.get("summary") or {}
    diff = lambda k: _num((summary.get(k) or {}).get("median_abs_diff") or 0, 1)
    _header(fig, "Net bình thường và Net theo lượt thích",
            f"{ILLUSTRATIVE}: nhãn PhoBERT chưa kiểm trên nhãn người. {len(rows)} máy nhiều lượt khen chê nhất.\n"
            f"Chênh trung vị so với cách bình thường: theo lượt thích {diff('net_like')} điểm; mỗi người một phiếu "
            f"{diff('net_one_vote')} điểm và bỏ tài khoản mới {diff('net_without_new_accounts')} điểm (hai cách này không vẽ).")
    return fig


def fig_rebuttal(res: dict):
    rb = res.get("rebuttal") or {}
    by = rb.get("by_aspect") or {}
    if not by:
        return None
    items = sorted(by.items(), key=lambda kv: (kv[1]["rebuttal_share"], kv[0]))
    vals = [v["rebuttal_share"] for _, v in items]
    y = np.arange(len(items))
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(items) + 1.3), layout="constrained")
    ax.barh(y, vals, height=0.6, color=SERIES[0])
    _end_labels(ax, y, vals, _pct, max(vals) * 0.01)
    overall = (rb.get("overall") or {}).get("rebuttal_share")
    if overall is not None:
        ax.axvline(overall, color=INK2, linewidth=0.8, zorder=2)
        ax.annotate(f"chung {_pct(overall)}", (overall, len(items) - 0.35), xytext=(3, 0),
                    textcoords="offset points", fontsize=8, color=INK2, va="center", annotation_clip=False)
    ax.set_yticks(y, [_aspect(a) for a, _ in items])
    ax.set_ylim(-0.6, len(items) - 0.1)
    ax.set_xlim(0, max(vals) * 1.15)
    _percent_axis(ax.xaxis)
    ax.xaxis.grid(True)
    _header(fig, "Reply phản bác bình luận gốc, theo nhãn",
            f"{ILLUSTRATIVE}. Cặp (reply, bình luận gốc) cùng máy, cùng nhãn; tỷ lệ = phản bác / (phản bác + đồng tình).\n"
            f"{_num(rb.get('replies_compared') or 0)} cặp; chỉ vẽ nhãn có từ {rb.get('min_pairs')} cặp.")
    return fig


def fig_owner_gap(res: dict):
    og = res.get("owner_gap") or {}
    by = og.get("by_aspect") or {}
    if not by:
        return None
    items = sorted(by.items(), key=lambda kv: (kv[1]["diff"], kv[0]))
    y = np.arange(len(items))
    fig, ax = plt.subplots(figsize=(8.8, 0.34 * len(items) + 1.4), layout="constrained")
    for i, (_, v) in enumerate(items):
        ax.plot([v["other_net"], v["owner_net"]], [i, i], color=GRID, linewidth=2, solid_capstyle="round", zorder=1)
    ax.scatter([v["other_net"] for _, v in items], y, s=40, color=BLUE_LIGHT, label="Người còn lại", **_ring())
    ax.scatter([v["owner_net"] for _, v in items], y, s=40, color=BLUE_DARK, label="Người đã dùng máy", **_ring())
    ax.axvline(0, color=AXIS, linewidth=0.8, zorder=0)
    ax.set_yticks(y, [_aspect(a) for a, _ in items])
    ax.set_ylim(-0.7, len(items) - 0.3)
    ax.xaxis.grid(True)
    ax.set_xlabel("Net = 100 × (khen − chê) / (khen + chê)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, handletextpad=0.2, borderaxespad=0.2)
    o = og.get("overall") or {}
    _header(fig, "Người đã dùng máy so với người còn lại, theo nhãn",
            f"{ILLUSTRATIVE}: đầu đoán người đã dùng của PhoBERT chưa được chấm. Tính chung: người đã dùng "
            f"{_signed(o.get('owner_net'))}, người còn lại {_signed(o.get('other_net'))}.\n"
            f"Xếp theo chênh lệch; chỉ vẽ nhãn mà mỗi bên có từ {og.get('min_units')} lượt.")
    return fig


def fig_prices(res: dict):
    pr = res.get("prices") or {}
    rows = [r for r in pr.get("rows") or [] if r.get("launch_date") and r.get("median") is not None]
    if not rows:
        return None
    group = lambda r: r["brand"] if r["brand"] in ("Apple", "Samsung") else "Hãng khác"
    fig, ax = plt.subplots(figsize=(9.5, 4.8), layout="constrained")
    for (name, marker), color in zip((("Apple", "o"), ("Samsung", "s"), ("Hãng khác", "D")), SERIES):
        sel = sorted((r for r in rows if group(r) == name), key=lambda r: (r["launch_date"], r["model"]))
        if not sel:
            continue
        xs = [date.fromisoformat(r["launch_date"]) for r in sel]
        ax.vlines(xs, [r["p25"] for r in sel], [r["p75"] for r in sel], color=color, alpha=0.22, linewidth=1.0,
                  zorder=1)
        ax.scatter(xs, [r["median"] for r in sel], s=30, marker=marker, color=color, label=name, **_ring())
    ax.set_ylabel("Triệu đồng")
    ax.set_ylim(0, None)
    ax.yaxis.grid(True)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, handletextpad=0.2, borderaxespad=0.2)
    _header(fig, "Mức giá được nhắc trong bình luận, theo ngày ra mắt của máy",
            f"{ILLUSTRATIVE}: luật giá chưa duyệt tay; giá được nhắc gồm cả giá máy cũ, giá sửa, ngân sách người viết.\n"
            f"Điểm là trung vị, vạch là phân vị 25–75. {len(rows)} máy có từ {pr.get('min_comments')} bình luận có giá; "
            f"tên máy và số ở bảng của báo cáo.")
    return fig


def fig_upgrades(res: dict):
    up = res.get("upgrades") or {}
    flows = up.get("brand_flows") or []
    if not flows:
        return None
    totals = Counter()
    for f in flows:
        totals[f["from"]] += f["count"]
        totals[f["to"]] += f["count"]
    keep = [b for b, _ in sorted(totals.items(), key=lambda kv: (-kv[1], kv[0])) if b != "Khác"][:FLOW_BRANDS]
    names = keep + ["Hãng khác"]
    pos = {b: i for i, b in enumerate(keep)}
    mat = np.zeros((len(names), len(names)), dtype=int)
    for f in flows:
        mat[pos.get(f["from"], len(keep)), pos.get(f["to"], len(keep))] += f["count"]
    if not mat[-1].any() and not mat[:, -1].any():
        mat, names = mat[:-1, :-1], names[:-1]
    n = len(names)
    fig, ax = plt.subplots(figsize=(0.75 * n + 2.6, 0.62 * n + 1.4), layout="constrained")
    cmap = LinearSegmentedColormap.from_list("xanh", BLUE_RAMP)
    top = max(int(mat.max()), 1)
    ax.imshow(np.where(mat > 0, mat, np.nan), cmap=cmap, vmin=0, vmax=top)
    for i in range(n):
        for j in range(n):
            if mat[i, j]:
                ax.text(j, i, str(mat[i, j]), ha="center", va="center", fontsize=8.5,
                        color=SURFACE if mat[i, j] > 0.45 * top else INK)
    ax.set_xticks(range(n), names, rotation=30, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(n), names)
    ax.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.grid(which="major", visible=False)
    ax.tick_params(which="both", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_facecolor(NEUTRAL)
    ax.set_xlabel("Sang hãng")
    ax.set_ylabel("Từ hãng")
    _header(fig, "Lên đời: từ hãng nào sang hãng nào",
            f"{ILLUSTRATIVE}: luật bắt câu \"từ A lên/sang B\" chưa duyệt tay.\n"
            f"{_num(up.get('brand_mentions') or 0)} lần nhắc, {_pct(up.get('brand_switch_share'))} là đổi hãng. "
            f"Ô trống là 0.")
    return fig


FIGURES = (
    ("01_khan_gia_chung.png", fig_shared_audience),
    ("02_nhip_binh_luan.png", fig_rhythm),
    ("03_tuoi_tai_khoan.png", fig_account_age),
    ("04_net_theo_luot_thich.png", fig_net_variants),
    ("05_phan_bac.png", fig_rebuttal),
    ("06_nguoi_da_dung.png", fig_owner_gap),
    ("07_gia_theo_ngay_ra_mat.png", fig_prices),
    ("08_len_doi_theo_hang.png", fig_upgrades),
)


def _save(fig, path: Path) -> None:
    """Ghi file tạm rồi đổi tên; bỏ dòng phiên bản phần mềm để chạy lại ra cùng file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fig.savefig(tmp, format="png", bbox_inches="tight", pad_inches=0.2, metadata={"Software": None})
    plt.close(fig)
    os.replace(tmp, path)


def draw_all(result: dict, out_dir: Path = DEFAULT_OUTPUT) -> list[Path]:
    """Vẽ mọi hình có số; hình không vẽ được thì xóa file cũ cùng tên. Trả danh sách file đã ghi."""
    _style()
    made = []
    for name, make in FIGURES:
        path = Path(out_dir) / name
        fig = make(result)
        if fig is None:
            path.unlink(missing_ok=True)
            continue
        _footer(fig, result)
        _save(fig, path)
        made.append(path)
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Vẽ hình cho báo cáo khai thác thêm từ kham_pha.json.")
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = ap.parse_args(argv)
    if not args.input.exists():
        print(f"Không thấy {args.input}. Chạy python -m src.analysis.explore_run trước.", file=sys.stderr)
        return 2
    result = json.loads(args.input.read_text(encoding="utf-8"))
    for path in draw_all(result, args.output):
        print(tuong_doi(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
