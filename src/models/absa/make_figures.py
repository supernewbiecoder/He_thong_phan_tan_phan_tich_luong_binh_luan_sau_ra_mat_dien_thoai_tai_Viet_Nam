"""Mục đích: Sinh bộ biểu đồ PNG cho báo cáo mô hình ABSA TF-IDF + Logistic Regression (split-2.0) từ val_metrics.json, rule_v1_val_baseline.json và learning_curve.json; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo:
    python -m src.models.absa.make_figures

Đầu ra: docs/4-mo-hinh/hinh-absa-tfidf/
    01_f1_14_khia_canh.png
    02_ma_tran_nham_lan_4_thai_do.png
    03_calibration_confidence.png
    04_learning_curve.png
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.io_utils import GOC
from src.labeling import final_labels as FL
from src.models.absa import ABSA_TFIDF_VERSION
from src.models.absa.tfidf import ARTIFACT_DIR_MAC_DINH

HINH_DIR_MAC_DINH = GOC / "docs" / "4-mo-hinh" / "hinh-absa-tfidf"

TEN_NGAN_14 = {
    "pin_sac": "Pin & sạc",
    "man_hinh": "Màn hình",
    "hieu_nang": "Hiệu năng",
    "camera": "Camera",
    "thiet_ke": "Thiết kế",
    "do_ben": "Độ bền",
    "phan_mem": "Phần mềm",
    "phan_cung_khac": "Phần cứng khác",
    "gia": "Giá",
    "mua_ban": "Mua bán",
    "bao_hanh_sua_chua": "Bảo hành & sửa chữa",
    "may_chung": "Cả máy (chung)",
    "hang_nguoi_dung": "Hãng & người dùng",
    "khac": "Khác",
}

TEN_THAI_DO = {
    "tich_cuc": "Khen (+)",
    "tieu_cuc": "Chê (-)",
    "so_sanh": "So sánh (=)",
    "khong_danh_gia": "Không đánh giá (0)",
}


def _setup_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def ve_f1_14_khia_canh(val_metrics: dict, rule_metrics: dict | None, out_path: Path) -> None:
    tung = val_metrics["toan_bo_val"]["khia_canh_14_nhan"]["tung_nhan"]
    ver = val_metrics.get("model_version", ABSA_TFIDF_VERSION)
    items = []
    for k in FL.DIM2_LABELS:
        f1 = tung[k]["f1"] or 0.0
        sup = tung[k]["support"]
        f1_rule = (rule_metrics["khia_canh_14_nhan"]["tung_nhan"][k]["f1"] or 0.0) if rule_metrics else None
        items.append((k, f1, sup, f1_rule))
    items.sort(key=lambda x: x[1])

    labels = [f"{TEN_NGAN_14[k]} (n={sup:,})" for k, _, sup, _ in items]
    f1_tfidf = [x[1] for x in items]
    y = np.arange(len(items))

    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    if rule_metrics is not None:
        f1_rule = [x[3] for x in items]
        h = 0.38
        bars_t = ax.barh(y + h / 2, f1_tfidf, height=h, color="#2563eb", label=f"TF-IDF + LR ({ver})")
        bars_r = ax.barh(y - h / 2, f1_rule, height=h, color="#94a3b8", label="Luật mốc rule-v1.1")
        for b, val in zip(bars_t, f1_tfidf):
            ax.text(val + 0.01, b.get_y() + b.get_height() / 2, f"{val:.3f}", va="center", fontsize=8.5, color="#1e3a8a")
        for b, val in zip(bars_r, f1_rule):
            ax.text(val + 0.01, b.get_y() + b.get_height() / 2, f"{val:.3f}", va="center", fontsize=8, color="#475569")
        ax.legend(loc="lower right", frameon=True)
    else:
        bars_t = ax.barh(y, f1_tfidf, height=0.6, color="#2563eb")
        for b, val in zip(bars_t, f1_tfidf):
            ax.text(val + 0.01, b.get_y() + b.get_height() / 2, f"{val:.3f}", va="center", fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 0.92)
    ax.set_xlabel("F1-score Out-Of-Fold 5 vòng (số liệu minh họa so với nhãn LLM)")
    ax.set_title("F1 từng nhãn chiều 2 (14 nhãn, split-2.0): TF-IDF + LR vs rule-v1.1")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def ve_ma_tran_thai_do(val_metrics: dict, out_path: Path) -> None:
    td = val_metrics["toan_bo_val"]["thai_do_4_lop"]["tren_cap_khop_khia_canh"]
    cm = np.asarray(td["ma_tran_nham_lan_4x4"], dtype=int)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_pct = np.where(row_sums > 0, cm / np.maximum(row_sums, 1) * 100.0, 0.0)
    names = [TEN_THAI_DO[a] for a in td["thu_tu_ma_tran"]]

    fig, ax = plt.subplots(figsize=(7.2, 5.8))
    im = ax.imshow(cm_pct, cmap="Blues", vmin=0, vmax=80)
    ax.set_xticks(range(len(names)))
    ax.set_yticks(range(len(names)))
    ax.set_xticklabels(names, rotation=20, ha="right")
    ax.set_yticklabels(names)
    ax.set_xlabel("Thái độ mô hình dự đoán (confidence cao nhất)")
    ax.set_ylabel("Thái độ nhãn LLM")
    ax.set_title(
        f"Ma trận nhầm lẫn 4 thái độ trên {td['so_cap_don_thai_do_lap_ma_tran']:,} cặp khớp khía cạnh\n"
        f"(Macro-F1 = {td['macro_f1_4_thai_do']:.4f} — OOF 5 vòng, số liệu minh họa)"
    )
    ax.grid(False)

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            color = "white" if cm_pct[i, j] >= 45 else "#0f172a"
            ax.text(j, i, f"{cm[i, j]:,}\n({cm_pct[i, j]:.1f}%)", ha="center", va="center", color=color, fontsize=9)

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Tỷ lệ theo hàng (%)")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def ve_calibration_confidence(val_metrics: dict, out_path: Path) -> None:
    cal = val_metrics["toan_bo_val"]["calibration_confidence"]
    ver = val_metrics.get("model_version", ABSA_TFIDF_VERSION)
    bins = cal["bang_calibration_10bin"]
    xs = [b["confidence_tb"] for b in bins]
    ys = [b["ty_le_dung_thuc_te"] for b in bins]
    ns = [b["so_luong"] for b in bins]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.5, 6.6), gridspec_kw={"height_ratios": [3, 1.3]}, sharex=True)
    ax1.plot([0, 1], [0, 1], "--", color="#64748b", linewidth=1.2, label="Hiệu chỉnh hoàn hảo (y = x)")
    ax1.plot(xs, ys, "-o", color="#2563eb", linewidth=2, markersize=6, label=f"TF-IDF + LR ({ver})")
    for x, y in zip(xs, ys):
        if x >= 0.1:
            ax1.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    ax1.set_ylabel("Tỷ lệ đúng thực tế (theo nhãn LLM)")
    ax1.set_ylim(-0.02, 1.02)
    ax1.set_xlim(-0.02, 1.02)
    ax1.set_title(
        f"Biểu đồ độ tin cậy trường confidence (10 khoảng OOF 5 vòng)\n"
        f"Brier = {cal['brier_56']:.6f} | ECE = {cal['ece_10bin']:.6f} (số liệu minh họa)"
    )
    ax1.legend(loc="upper left", frameon=True)

    centers = [0.05 + 0.1 * i for i in range(len(bins))]
    ax2.bar(centers, ns, width=0.08, color="#93c5fd", edgecolor="#2563eb")
    ax2.set_yscale("log")
    ax2.set_xlabel("Xác suất dự đoán (confidence)")
    ax2.set_ylabel("Số cặp (log)")

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def ve_learning_curve(lc: dict, out_path: Path) -> None:
    keys = sorted(lc.keys(), key=lambda s: int(s.rstrip("%")))
    x_vids = [lc[k]["so_video_train"] for k in keys]
    f1_56 = [lc[k]["micro_f1_56"] for k in keys]
    f1_14 = [lc[k]["micro_f1_14"] for k in keys]
    m_14 = [lc[k]["macro_f1_14"] for k in keys]
    ap_56 = [lc[k]["micro_ap_56"] for k in keys]

    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    ax.plot(x_vids, f1_14, "-o", color="#2563eb", linewidth=2, label="14 khía cạnh — Micro-F1")
    ax.plot(x_vids, m_14, "-s", color="#0891b2", linewidth=2, label="14 khía cạnh — Macro-F1")
    ax.plot(x_vids, f1_56, "-^", color="#16a34a", linewidth=2, label="56 nhãn (khía cạnh × thái độ) — Micro-F1")
    ax.plot(x_vids, ap_56, "--d", color="#d97706", linewidth=1.8, label="56 nhãn — Micro-AP (PR-AUC)")

    for x, a, b, c in zip(x_vids, f1_14, f1_56, ap_56):
        ax.annotate(f"{a:.3f}", (x, a), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color="#1e3a8a")
        ax.annotate(f"{b:.3f}", (x, b), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color="#166534")
        ax.annotate(f"{c:.3f}", (x, c), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8, color="#92400e")

    ax.set_xticks(x_vids)
    ax.set_xticklabels([f"{k}\n({lc[k]['so_video_train']} video\n{lc[k]['so_dong_train']:,} dòng)" for k in keys])
    ax.set_ylim(0.14, 0.68)
    ax.set_xlabel("Kích thước tập Train (vòng 1, theo tỷ lệ số video của phần 2–5)")
    ax.set_ylabel("Điểm trên phần 1 cố định (minh họa)")
    ax.set_title("Đường cong học (Learning Curve, split-2.0) — TF-IDF + Logistic Regression")
    ax.legend(loc="upper center", ncol=2, frameon=True, fontsize=9)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def chay(artifact_dir: Path = ARTIFACT_DIR_MAC_DINH, hinh_dir: Path = HINH_DIR_MAC_DINH) -> list[Path]:
    _setup_style()
    hinh_dir.mkdir(parents=True, exist_ok=True)
    val_metrics = json.loads((artifact_dir / "val_metrics.json").read_text(encoding="utf-8"))
    rule_p = artifact_dir / "rule_v1_val_baseline.json"
    rule_metrics = json.loads(rule_p.read_text(encoding="utf-8")) if rule_p.exists() else None
    lc_p = artifact_dir / "learning_curve.json"
    lc = json.loads(lc_p.read_text(encoding="utf-8")) if lc_p.exists() else val_metrics.get("learning_curve")

    da_ve = []
    p1 = hinh_dir / "01_f1_14_khia_canh.png"
    ve_f1_14_khia_canh(val_metrics, rule_metrics, p1)
    da_ve.append(p1)

    p2 = hinh_dir / "02_ma_tran_nham_lan_4_thai_do.png"
    ve_ma_tran_thai_do(val_metrics, p2)
    da_ve.append(p2)

    p3 = hinh_dir / "03_calibration_confidence.png"
    ve_calibration_confidence(val_metrics, p3)
    da_ve.append(p3)

    if lc:
        p4 = hinh_dir / "04_learning_curve.png"
        ve_learning_curve(lc, p4)
        da_ve.append(p4)
    return da_ve


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Sinh biểu đồ báo cáo cho mô hình ABSA TF-IDF + LR")
    p.add_argument("--artifact-dir", type=Path, default=ARTIFACT_DIR_MAC_DINH)
    p.add_argument("--hinh-dir", type=Path, default=HINH_DIR_MAC_DINH)
    a = p.parse_args(argv)
    ds = chay(a.artifact_dir, a.hinh_dir)
    print(f"Đã vẽ {len(ds)} biểu đồ vào {a.hinh_dir}: {[p.name for p in ds]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
