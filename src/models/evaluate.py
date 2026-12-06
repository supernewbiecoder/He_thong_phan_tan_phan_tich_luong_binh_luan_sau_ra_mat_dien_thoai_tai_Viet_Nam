"""Mục đích: Khung chấm điểm chung (Công việc 7, docs/4-mo-hinh/dac-ta.md mục 5) cho luật mốc rule-v1.1, nhãn LLM, TF-IDF + LR, BERT: kiểm chống rò rỉ theo split.json, precision/recall/F1 từng nhãn chiều 2 và từng thái độ, macro-F1, micro-F1, có và không có trọng số tầng, khoảng tin cậy bootstrap phân tầng theo video, ma trận nhầm lẫn tổng và theo (máy của video, nhãn chiều 2); cập nhật lần cuối: 2026-12-06.

Chạy từ gốc repo:
    python -m src.models.evaluate --gold data/labels/nhan_binh_luan.jsonl --pred data/aspect_mentions.jsonl \
        --split data/labels/split.json --output data/danh_gia/rule-v1.1 [--mau data/labels/mau_gop.jsonl] \
        [--n-bootstrap 1000] [--seed 42] [--model-version rule-v1.1]

Đầu vào:
- `--gold`: nhãn người của tập test. Nhận `nhan_binh_luan.jsonl` (`check_sheet gop`, trường `noi_ve`) hay
  `gold_labels.jsonl` (thiết kế dữ liệu mục 7, trường `aspects`). Mọi dòng phải có `label_source = "human"`. Dòng
  `split` khác `test` và bình luận không thuộc mẫu gộp (vd 50 câu hiệu chỉnh) bị bỏ và được đếm.
- `--mau`: `mau_gop.jsonl` (src/labeling/human_sample.py): video, máy của video, tầng, N_h của từng bình luận.
- `--pred`: một trong bốn dạng: `aspect_mentions` theo contract v3 (mỗi dòng một `aspect`, `sentiment`; luật mốc và mô
  hình qua src/models/run.py); dòng có `noi_ve` (nhãn LLM sạch `nhan_sach.jsonl`); dòng có `aspects` (dạng
  `gold_labels`); CSV có `comment_id` và cột `kc__<nhãn chiều 2>__<thái độ>` 0/1 (dạng `nhan_sach.csv`).
  Bình luận của tập test không có dòng nào trong file dự đoán được tính là dự đoán rỗng (luật mốc bỏ qua spam và câu
  không phải tiếng Việt); số câu như vậy ghi ở metadata.
- `--split`: `split.json` bản `split-2.0`. Mọi bình luận được chấm phải thuộc video trong `test_video_ids`, không thì dừng.

Cách chấm (đã chốt với người giao việc 04/12):
- Nhãn chiều 2 (14 nhãn của `final_labels.DIM2_LABELS`): mỗi bình luận, có nhắc nhãn đó hay không.
- Thái độ (`tich_cuc`, `tieu_cuc`, `so_sanh`, `khong_danh_gia`): chỉ trên các cặp (bình luận, nhãn chiều 2) mà cả đáp
  án lẫn dự đoán đều có. Một cặp có thể vừa khen vừa chê, nên mỗi thái độ chấm như một nhãn nhị phân; ma trận nhầm lẫn
  đếm theo tổ hợp thái độ của cặp (vd `tich_cuc+tieu_cuc`).
- F1 = 2·TP / (2·TP + FP + FN): nhãn có đáp án dương mà dự đoán không bắt được ca nào có F1 = 0 (precision để trống).
  Nhãn không có cả đáp án dương lẫn dự đoán dương thì không tính và không vào macro-F1. Macro-F1 là trung bình F1 các
  nhãn tính được; micro-F1 cộng TP, FP, FN của mọi nhãn.
- Trọng số tầng N_h / n_h (src/labeling/weighted_metrics.py `stratum_weights`), n_h đếm lại trên các bình luận được
  chấm. Khoảng tin cậy 95%: bootstrap phân tầng theo cụm video (`cluster_resamples`), phân vị 2,5 và 97,5; dưới 90% lần
  rút tính được chỉ số thì không báo khoảng (như `bootstrap_ci`).
- Ma trận nhầm lẫn theo máy dùng máy của video (trường `model` của mẫu gộp), không dùng máy được nhắc, để không phụ thuộc
  cách đoán máy (quyết định 2, docs/0-chung/ke-hoach.md mục 3).

Đầu ra trong `--output`: `danh_gia.json` (chỉ số, khoảng tin cậy, ma trận nhầm lẫn, metadata), `tom_tat.md`,
`tom_tat.csv` (chỉ số dạng dài), `nham_lan_may_khia_canh.csv` (ma trận theo máy × nhãn chiều 2, cho phép kiểm sai số mô
hình ở Q2–Q4, docs/0-chung/muc-tieu.md mục 6). Mọi file ghi qua file tạm rồi đổi tên.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.io_utils import GOC, ghi_csv, sha256, tuong_doi
from src.labeling import final_labels as FL
from src.labeling.weighted_metrics import cluster_resamples, confusion, stratum_weights
from src.models.split import RA as SPLIT_MAC_DINH
from src.models.split import SPLIT_VERSION

EVAL_VERSION = "eval-1.0"
MAU_MAC_DINH = GOC / "data" / "labels" / "mau_gop.jsonl"
NHAN = FL.DIM2_LABELS            # 14 nhãn chiều 2
THAI_DO = FL.ATTITUDES           # 4 thái độ
MUC_TIN_CAY = 0.95
TOI_THIEU_LAN_RUT = 0.9          # như weighted_metrics.bootstrap_ci
KHONG_CO = "(không có)"          # tổ hợp thái độ rỗng trong ma trận nhầm lẫn


class LoiDanhGia(ValueError):
    """Đầu vào sai định dạng, rò rỉ video, hay không có gì để chấm."""


# ---- Đọc ----------------------------------------------------------------------------------------------------------
def _doc_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(d) for d in f if d.strip()]


def _them_cap(cap: set, aspect, thai_do, noi: str) -> None:
    if aspect not in NHAN:
        raise LoiDanhGia(f"{noi}: '{aspect}' không phải nhãn chiều 2 của bộ nhãn chốt")
    if thai_do not in THAI_DO:
        raise LoiDanhGia(f"{noi}: '{thai_do}' không phải thái độ của bộ nhãn chốt")
    cap.add((aspect, thai_do))


def cap_cua_dong(r: dict, noi: str) -> set[tuple[str, str]]:
    """Các cặp (nhãn chiều 2, thái độ) của một dòng JSON ở một trong ba dạng: `noi_ve`, `aspects`, mention."""
    cap: set[tuple[str, str]] = set()
    if "noi_ve" in r:
        for p in r["noi_ve"] or ():
            for t in p.get("thai_do") or ():
                _them_cap(cap, p.get("aspect"), t, noi)
    elif "aspects" in r:
        for p in r["aspects"] or ():
            _them_cap(cap, p.get("aspect"), p.get("sentiment"), noi)
    elif "aspect" in r and "sentiment" in r:
        _them_cap(cap, r["aspect"], r["sentiment"], noi)
    else:
        raise LoiDanhGia(f"{noi}: không nhận ra định dạng (cần `noi_ve`, `aspects`, hay `aspect` + `sentiment`)")
    return cap


def doc_gold(p: Path) -> tuple[dict[str, dict], Counter]:
    """{comment_id: {"cap": set, "video_id": str | None}} và số dòng bị bỏ theo lý do."""
    gold: dict[str, dict] = {}
    bo: Counter = Counter()
    for i, r in enumerate(_doc_jsonl(p), start=1):
        noi = f"{p.name} dòng {i}"
        if r.get("label_source") != "human":
            raise LoiDanhGia(f"{noi}: label_source là {r.get('label_source')!r}; tập test chỉ chứa nhãn người "
                             "(AGENTS.md mục 5)")
        if "split" in r and r["split"] != "test":
            bo["dòng split khác test"] += 1
            continue
        if not r.get("comment_id"):
            raise LoiDanhGia(f"{noi}: thiếu comment_id")
        if "noi_ve" not in r and "aspects" not in r:
            raise LoiDanhGia(f"{noi}: đáp án cần trường `noi_ve` (nhan_binh_luan.jsonl) hay `aspects` (gold_labels.jsonl)")
        x = gold.setdefault(r["comment_id"], {"cap": set(), "video_id": r.get("video_id")})
        x["cap"] |= cap_cua_dong(r, noi)            # gold_labels: một dòng mỗi (bình luận, máy, nhãn) → gộp
    return gold, bo


def _la_duong(v) -> bool:
    s = str(v).strip().lower()
    if s in ("", "0", "0.0", "false", "khong", "none"):
        return False
    if s in ("1", "1.0", "true", "co"):
        return True
    raise LoiDanhGia(f"giá trị '{v}' trong cột kc__ phải là 0 hay 1")


def doc_pred(p: Path) -> tuple[dict[str, set], dict]:
    """{comment_id: các cặp (nhãn chiều 2, thái độ)} và thông tin file (định dạng, model_version thấy trong file)."""
    pred: dict[str, set] = defaultdict(set)
    phien_ban: Counter = Counter()
    if p.suffix.lower() == ".csv":
        with open(p, encoding="utf-8-sig", newline="") as f:
            doc = csv.DictReader(f)
            cot = [c for c in doc.fieldnames or () if c.startswith("kc__")]
            if "comment_id" not in (doc.fieldnames or ()) or not cot:
                raise LoiDanhGia(f"{p.name}: CSV dự đoán cần cột comment_id và các cột kc__<nhãn>__<thái độ>")
            tach = {}
            for c in cot:
                _, a, t = (c.split("__") + ["", ""])[:3]
                _them_cap(set(), a, t, f"{p.name} cột {c}")
                tach[c] = (a, t)
            for r in doc:
                cap = pred[r["comment_id"]]
                cap.update(tach[c] for c in cot if _la_duong(r.get(c)))
                for k in ("model_version", "annotator"):
                    if r.get(k):
                        phien_ban[r[k]] += 1
                        break
        return dict(pred), {"dinh_dang": "csv kc__", "model_version_trong_file": sorted(phien_ban)}
    dang: Counter = Counter()
    for i, r in enumerate(_doc_jsonl(p), start=1):
        if not r.get("comment_id"):
            raise LoiDanhGia(f"{p.name} dòng {i}: thiếu comment_id")
        dang["noi_ve" if "noi_ve" in r else "aspects" if "aspects" in r else "aspect_mentions"] += 1
        pred[r["comment_id"]] |= cap_cua_dong(r, f"{p.name} dòng {i}")
        for k in ("model_version", "annotator", "nguon"):
            if r.get(k):
                phien_ban[r[k]] += 1
                break
    return dict(pred), {"dinh_dang": "+".join(sorted(dang)) or "rỗng", "model_version_trong_file": sorted(phien_ban)}


def doc_mau(p: Path) -> tuple[dict[str, dict], dict[str, int]]:
    """{comment_id: dòng mẫu gộp} và cỡ tầng {tầng: N_h}."""
    mau, N = {}, {}
    for i, r in enumerate(_doc_jsonl(p), start=1):
        for k in ("comment_id", "video_id", "tang", "N_h"):
            if r.get(k) in (None, ""):
                raise LoiDanhGia(f"{p.name} dòng {i}: thiếu {k}")
        if N.setdefault(r["tang"], int(r["N_h"])) != int(r["N_h"]):
            raise LoiDanhGia(f"{p.name}: tầng {r['tang']} có hai giá trị N_h khác nhau")
        mau[r["comment_id"]] = r
    return mau, N


def doc_split_test(p: Path) -> set[str]:
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    if d.get("split_version") != SPLIT_VERSION:
        raise LoiDanhGia(f"{p} là bản {d.get('split_version')!r}, cần {SPLIT_VERSION}")
    return set(d["test_video_ids"])


def kiem_ro_ri(gold: dict[str, dict], mau: dict[str, dict], test: set[str]) -> tuple[list[str], Counter]:
    """Giữ bình luận đáp án thuộc mẫu gộp; mọi video của chúng phải nằm trong tập test. Trả (mã bình luận, số bỏ)."""
    giu, bo, ro_ri = [], Counter(), []
    for cid in sorted(gold):
        if cid not in mau:
            bo["không thuộc mẫu gộp (vd câu hiệu chỉnh)"] += 1
            continue
        v = mau[cid]["video_id"]
        if gold[cid]["video_id"] not in (None, v):
            raise LoiDanhGia(f"{cid}: video_id trong đáp án ({gold[cid]['video_id']}) khác mẫu gộp ({v})")
        if v not in test:
            ro_ri.append(f"{cid} (video {v})")
        giu.append(cid)
    if ro_ri:
        raise LoiDanhGia(f"Rò rỉ: {len(ro_ri)} bình luận thuộc video không nằm trong tập test của {SPLIT_VERSION}, "
                         f"vd {ro_ri[:10]}. Không chấm.")
    if not giu:
        raise LoiDanhGia("Không có bình luận nào của đáp án thuộc mẫu gộp: không có gì để chấm")
    return giu, bo


# ---- Dựng mảng -----------------------------------------------------------------------------------------------------
class DuLieu:
    """Mảng nhị phân của tập chấm. Hàng là bình luận (xếp theo comment_id); cặp thái độ trỏ về hàng bình luận."""

    def __init__(self, cids: list[str], gold: dict[str, dict], pred: dict[str, set], mau: dict[str, dict]):
        self.cids = cids
        self.video = np.asarray([mau[c]["video_id"] for c in cids])
        self.tang = np.asarray([mau[c]["tang"] for c in cids])
        self.may = np.asarray([mau[c].get("model") or "(không rõ)" for c in cids])
        g = [gold[c]["cap"] for c in cids]
        d = [pred.get(c, set()) for c in cids]
        self.g_nhan = np.asarray([[any(a == x for x, _ in s) for a in NHAN] for s in g], dtype=bool).reshape(-1, len(NHAN))
        self.d_nhan = np.asarray([[any(a == x for x, _ in s) for a in NHAN] for s in d], dtype=bool).reshape(-1, len(NHAN))
        hang, nhan, gt, dt = [], [], [], []
        for i in range(len(cids)):
            for j, a in enumerate(NHAN):
                if self.g_nhan[i, j] and self.d_nhan[i, j]:
                    hang.append(i)
                    nhan.append(j)
                    gt.append([(a, t) in g[i] for t in THAI_DO])
                    dt.append([(a, t) in d[i] for t in THAI_DO])
        self.cap_hang = np.asarray(hang, dtype=int)
        self.cap_nhan = np.asarray(nhan, dtype=int)
        self.g_td = np.asarray(gt, dtype=bool).reshape(-1, len(THAI_DO))
        self.d_td = np.asarray(dt, dtype=bool).reshape(-1, len(THAI_DO))
        self.so_cap = np.bincount(self.cap_hang, minlength=len(cids))
        self.dau = np.concatenate([[0], np.cumsum(self.so_cap)[:-1]]).astype(int)   # cặp đã xếp theo hàng

    def cap_cua(self, index: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Chỉ số cặp và trọng số của các cặp thuộc những hàng bình luận được rút (có lặp)."""
        n = self.so_cap[index]
        if n.sum() == 0:
            return np.zeros(0, dtype=int), np.zeros(0)
        lap = np.repeat(np.arange(len(index)), n)
        bu = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        return self.dau[index][lap] + bu, w[lap]


# ---- Chỉ số -------------------------------------------------------------------------------------------------------
def prf_o(tp: float, fp: float, fn: float) -> dict:
    """Precision, recall, F1 từ ô đếm (có thể có trọng số). Không có dương ở cả hai bên thì F1 = None."""
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None
    return {"precision": p, "recall": r, "f1": f}


def _khoi(y_true: np.ndarray, y_pred: np.ndarray, w: np.ndarray, ten: tuple) -> dict:
    """Chỉ số từng cột, macro-F1, micro-F1 cho ma trận nhị phân (hàng × nhãn)."""
    ra, f1, tong = {}, [], {"tp": 0.0, "fp": 0.0, "fn": 0.0}
    for j, a in enumerate(ten):
        o = confusion(y_true[:, j], y_pred[:, j], w)
        ra[a] = {**prf_o(o["tp"], o["fp"], o["fn"]), "duong_dap_an": o["tp"] + o["fn"], "duong_du_doan": o["tp"] + o["fp"]}
        if ra[a]["f1"] is not None:
            f1.append(ra[a]["f1"])
        for k in tong:
            tong[k] += o[k]
    micro = prf_o(tong["tp"], tong["fp"], tong["fn"])
    return {"theo_nhan": ra, "macro_f1": float(np.mean(f1)) if f1 else None, "so_nhan_tinh_macro": len(f1),
            "micro_precision": micro["precision"], "micro_recall": micro["recall"], "micro_f1": micro["f1"]}


def tinh(du: DuLieu, index: np.ndarray, w: np.ndarray) -> dict:
    """Mọi chỉ số chính trên các hàng `index` (có thể lặp) với trọng số `w`."""
    ci, cw = du.cap_cua(index, w)
    return {"khia_canh": _khoi(du.g_nhan[index], du.d_nhan[index], w, NHAN),
            "thai_do": _khoi(du.g_td[ci], du.d_td[ci], cw, THAI_DO)}


def _phang(d: dict, tien_to: str = "") -> dict[str, float | None]:
    """Làm phẳng chỉ số để gom qua các lần rút: chỉ giữ precision, recall, F1, macro, micro."""
    ra = {}
    for k, v in d.items():
        if isinstance(v, dict):
            ra.update(_phang(v, f"{tien_to}{k}."))
        elif k in ("precision", "recall", "f1", "macro_f1", "micro_precision", "micro_recall", "micro_f1"):
            ra[tien_to + k] = v
    return ra


def khoang_tin_cay(du: DuLieu, N: dict[str, int], n_boot: int, seed: int) -> dict[str, dict]:
    """{"co_trong_so": {khóa: [dưới, trên] | None}, "khong_trong_so": {...}} bằng bootstrap phân tầng theo video."""
    rut = {"co_trong_so": defaultdict(list), "khong_trong_so": defaultdict(list)}
    for index, w in cluster_resamples(du.tang, N, du.video, n_boot, seed):
        for kieu, ww in (("co_trong_so", w), ("khong_trong_so", np.ones(len(index)))):
            for k, v in _phang(tinh(du, index, ww)).items():
                if v is not None:
                    rut[kieu][k].append(v)
    duoi, tren = (1 - MUC_TIN_CAY) / 2 * 100, (1 + MUC_TIN_CAY) / 2 * 100
    ra = {}
    for kieu, theo_khoa in rut.items():
        ra[kieu] = {k: ([float(np.percentile(v, duoi)), float(np.percentile(v, tren))]
                        if len(v) >= TOI_THIEU_LAN_RUT * n_boot else None) for k, v in theo_khoa.items()}
    return ra


def gan_ci(diem: dict, ci: dict[str, list | None], tien_to: str = "") -> dict:
    """Thay mỗi chỉ số chính x bằng {"gia_tri": x, "ci95": [dưới, trên] | None}."""
    ra = {}
    for k, v in diem.items():
        khoa = tien_to + k
        if isinstance(v, dict):
            ra[k] = gan_ci(v, ci, khoa + ".")
        elif khoa in _phang({k: v}, tien_to):
            ra[k] = {"gia_tri": v, "ci95": ci.get(khoa)}
        else:
            ra[k] = v
    return ra


# ---- Ma trận nhầm lẫn ---------------------------------------------------------------------------------------------
def _to_hop(hang: np.ndarray) -> str:
    return "+".join(t for t, co in zip(THAI_DO, hang) if co) or KHONG_CO


def _o(y_true, y_pred, w) -> dict:
    """Ô 2×2: số câu (không trọng số) và số có trọng số."""
    so = confusion(y_true, y_pred)
    tw = confusion(y_true, y_pred, w)
    return {k: int(so[k]) for k in so} | {f"{k}_trong_so": round(tw[k], 6) for k in tw}


def nham_lan(du: DuLieu, w: np.ndarray, rows: np.ndarray | None = None) -> dict:
    """Ma trận nhầm lẫn trên các hàng `rows` (mặc định mọi hàng): 2×2 từng nhãn chiều 2, 2×2 từng thái độ trên cặp,
    và bảng tổ hợp thái độ đáp án × dự đoán."""
    rows = np.arange(len(du.cids)) if rows is None else rows
    chon = np.isin(du.cap_hang, rows)
    to_hop: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(lambda: {"so_cap": 0, "trong_so": 0.0}))
    for g, d, h in zip(du.g_td[chon], du.d_td[chon], du.cap_hang[chon]):
        o = to_hop[_to_hop(g)][_to_hop(d)]
        o["so_cap"] += 1
        o["trong_so"] = round(o["trong_so"] + float(w[h]), 6)
    return {"khia_canh": {a: _o(du.g_nhan[rows, j], du.d_nhan[rows, j], w[rows]) for j, a in enumerate(NHAN)},
            "thai_do": {t: _o(du.g_td[chon, j], du.d_td[chon, j], w[du.cap_hang[chon]]) for j, t in enumerate(THAI_DO)},
            "thai_do_to_hop": {g: dict(sorted(v.items())) for g, v in sorted(to_hop.items())}}


def nham_lan_may_khia_canh(du: DuLieu, w: np.ndarray) -> tuple[list[dict], dict]:
    """Ma trận theo (máy của video, nhãn chiều 2): dòng phẳng cho CSV và dạng lồng cho JSON. Chỉ giữ ô có ít nhất một
    dương ở đáp án hay dự đoán."""
    dong, long = [], defaultdict(dict)
    for may in sorted(set(du.may)):
        rows = np.flatnonzero(du.may == may)
        for j, a in enumerate(NHAN):
            g, d = du.g_nhan[rows, j], du.d_nhan[rows, j]
            if not (g.any() or d.any()):
                continue
            o_kc = _o(g, d, w[rows])
            chon = np.isin(du.cap_hang, rows) & (du.cap_nhan == j)
            o_td = {t: _o(du.g_td[chon, k], du.d_td[chon, k], w[du.cap_hang[chon]]) for k, t in enumerate(THAI_DO)}
            long[may][a] = {"khia_canh": o_kc, "thai_do": o_td, "so_cap_thai_do": int(chon.sum())}
            dong.append({"may": may, "nhan": a, "loai": "khia_canh", **o_kc})
            dong += [{"may": may, "nhan": a, "loai": f"thai_do:{t}", **o} for t, o in o_td.items()]
    return dong, dict(long)


# ---- Ghi ----------------------------------------------------------------------------------------------------------
def _ghi_chu(p: Path, noi_dung: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    tam.write_text(noi_dung, encoding="utf-8")
    os.replace(tam, p)


def _so(x, ci=None) -> str:
    if x is None:
        return "—"
    s = f"{x:.3f}"
    return s + (f" [{ci[0]:.3f}; {ci[1]:.3f}]" if ci else "")


def _dong_dai(chi_so: dict) -> list[dict]:
    """Chỉ số dạng dài cho tom_tat.csv."""
    ra = []
    for kieu in ("co_trong_so", "khong_trong_so"):
        for nhom in ("khia_canh", "thai_do"):
            k = chi_so[kieu][nhom]
            muc = [(a, m, v) for a, x in k["theo_nhan"].items() for m, v in x.items() if isinstance(v, dict)]
            muc += [("(tổng)", m, k[m]) for m in ("macro_f1", "micro_precision", "micro_recall", "micro_f1")]
            for nhan, m, v in muc:
                ci = v["ci95"] or [None, None]
                ra.append({"kieu": kieu, "nhom": nhom, "nhan": nhan, "chi_so": m, "gia_tri": v["gia_tri"],
                           "ci95_duoi": ci[0], "ci95_tren": ci[1]})
    return ra


def _bang_md(chi_so: dict, nhom: str, dem: dict) -> list[str]:
    cw, cu = chi_so["co_trong_so"][nhom], chi_so["khong_trong_so"][nhom]
    ten = "Nhãn chiều 2" if nhom == "khia_canh" else "Thái độ"
    ra = [f"| {ten} | Dương (đáp án, số câu) | Precision có TS | Recall có TS | F1 có TS [CI 95%] | F1 không TS [CI 95%] |",
          "|---|---|---|---|---|---|"]
    for a in cw["theo_nhan"]:
        w, u = cw["theo_nhan"][a], cu["theo_nhan"][a]
        ra.append(f"| `{a}` ({FL.NAMES.get(a, a)}) | {int(dem[a])} | {_so(w['precision']['gia_tri'])} | "
                  f"{_so(w['recall']['gia_tri'])} | {_so(w['f1']['gia_tri'], w['f1']['ci95'])} | "
                  f"{_so(u['f1']['gia_tri'], u['f1']['ci95'])} |")
    for m, nhan in (("macro_f1", "Macro-F1"), ("micro_f1", "Micro-F1")):
        ra.append(f"| **{nhan}** | | | | {_so(cw[m]['gia_tri'], cw[m]['ci95'])} | {_so(cu[m]['gia_tri'], cu[m]['ci95'])} |")
    return ra


def tom_tat_md(kq: dict) -> str:
    md, cs, nl = kq["metadata"], kq["chi_so"], kq["nham_lan"]["tong"]
    dem_kc = {a: o["tp"] + o["fn"] for a, o in nl["khia_canh"].items()}
    dem_td = {t: o["tp"] + o["fn"] for t, o in nl["thai_do"].items()}
    dong = [f"# Đánh giá {md['model_version']} trên tập test người gán", "",
            f"> Mục đích: Điểm của `{md['model_version']}` trên mẫu người gán của video test, sinh bằng "
            f"`python -m src.models.evaluate` ({EVAL_VERSION}); cập nhật lần cuối: {md['ngay_chay'][:10]}.", "",
            "## Dữ liệu", "",
            "| Mục | Giá trị |", "|---|---|",
            f"| Bình luận được chấm | {md['so_binh_luan']} (từ {md['so_video']} video, {md['so_tang']} tầng) |",
            f"| Cặp (bình luận, nhãn chiều 2) cả hai bên có, dùng chấm thái độ | {md['so_cap_thai_do']} |",
            f"| Bình luận không có dòng dự đoán (tính là dự đoán rỗng) | {md['so_binh_luan_khong_co_du_doan']} |",
            f"| Bình luận đáp án bị bỏ | {json.dumps(md['bo_khoi_dap_an'], ensure_ascii=False)} |",
            f"| Định dạng dự đoán | {md['pred']['dinh_dang']} |",
            f"| Bootstrap | {md['n_bootstrap']} lần, seed {md['seed']}, phân tầng, rút theo video |"]
    dong += [f"| SHA-256 `{k}` | `{x['sha256']}` ({x['file']}) |" for k, x in md["nguon"].items()]
    dong += ["", "TS: trọng số tầng N_h/n_h. Mỗi video góp tối đa 15 câu vào mẫu nên trọng số chỉ gần đúng "
             "(đặc tả gán nhãn mục 4). Ô F1 '—': nhãn không có dương ở cả đáp án lẫn dự đoán. Không có khoảng [ ]: "
             "dưới 90% lần rút tính được chỉ số (nhãn dồn vào ít video), không báo khoảng.", "",
             "## Nhãn chiều 2", ""] + _bang_md(cs, "khia_canh", dem_kc)
    dong += ["", "## Thái độ (trên cặp cả hai bên có)", ""] + _bang_md(cs, "thai_do", dem_td)
    dong += ["", "## Ma trận nhầm lẫn tổ hợp thái độ (số cặp; có trọng số trong ngoặc)", "",
             "Hàng là đáp án, cột là dự đoán.", ""]
    th = nl["thai_do_to_hop"]
    cot = sorted({d for v in th.values() for d in v})
    dong += ["| Đáp án \\ Dự đoán | " + " | ".join(cot) + " |", "|---" * (len(cot) + 1) + "|"]
    for g, v in th.items():
        dong.append(f"| {g} | " + " | ".join(f"{v[d]['so_cap']} ({v[d]['trong_so']:.1f})" if d in v else "0"
                                              for d in cot) + " |")
    dong += ["", "Ma trận theo (máy của video, nhãn chiều 2): `nham_lan_may_khia_canh.csv` và `danh_gia.json`.", ""]
    return "\n".join(dong)


# ---- Chạy ---------------------------------------------------------------------------------------------------------
def chay(gold_p: Path, pred_p: Path, split_p: Path, ra: Path, mau_p: Path = MAU_MAC_DINH, n_boot: int = 1000,
         seed: int = 42, model_version: str | None = None) -> dict:
    for ten, p in (("gold", gold_p), ("pred", pred_p), ("split", split_p), ("mau", mau_p)):
        if not Path(p).exists():
            raise LoiDanhGia(f"Không thấy file {ten}: {p}")
    if n_boot < 1:
        raise LoiDanhGia("--n-bootstrap phải từ 1")
    gold, bo = doc_gold(gold_p)
    mau, N = doc_mau(mau_p)
    cids, bo_mau = kiem_ro_ri(gold, mau, doc_split_test(split_p))
    pred, thong_tin_pred = doc_pred(pred_p)

    du = DuLieu(cids, gold, pred, mau)
    w = stratum_weights(du.tang, N)
    mot = np.ones(len(cids))
    tat_ca = np.arange(len(cids))
    ci = khoang_tin_cay(du, N, n_boot, seed)
    chi_so = {"co_trong_so": gan_ci(tinh(du, tat_ca, w), ci["co_trong_so"]),
              "khong_trong_so": gan_ci(tinh(du, tat_ca, mot), ci["khong_trong_so"])}
    dong_may, long_may = nham_lan_may_khia_canh(du, w)

    phien_ban = model_version or ", ".join(thong_tin_pred["model_version_trong_file"]) or "không rõ"
    metadata = {
        "eval_version": EVAL_VERSION, "model_version": phien_ban, "split_version": SPLIT_VERSION,
        "ngay_chay": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nguon": {k: {"file": tuong_doi(Path(p)), "sha256": sha256(Path(p))}
                  for k, p in (("gold", gold_p), ("pred", pred_p), ("split", split_p), ("mau", mau_p))},
        "pred": thong_tin_pred,
        "so_binh_luan": len(cids), "so_video": len(set(du.video)), "so_tang": len(set(du.tang)),
        "so_cap_thai_do": int(len(du.cap_hang)),
        "so_binh_luan_khong_co_du_doan": sum(c not in pred for c in cids),
        "so_binh_luan_du_doan_ngoai_tap_cham": len(set(pred) - set(cids)),
        "bo_khoi_dap_an": dict(bo + bo_mau),
        "n_bootstrap": n_boot, "seed": seed, "muc_tin_cay": MUC_TIN_CAY,
        "nhan_chieu_2": list(NHAN), "thai_do": list(THAI_DO),
        "cach_cham": {"thai_do": "chỉ cặp (bình luận, nhãn chiều 2) cả đáp án và dự đoán đều có",
                      "may": "máy của video (trường model của mẫu gộp)",
                      "trong_so": "N_h từ mẫu gộp, n_h đếm trên bình luận được chấm",
                      "f1": "2TP/(2TP+FP+FN); None khi không có dương ở cả hai bên"},
    }
    kq = {"metadata": metadata, "chi_so": chi_so,
          "nham_lan": {"tong": nham_lan(du, w), "theo_may_khia_canh": long_may}}

    ra = Path(ra)
    _ghi_chu(ra / "danh_gia.json", json.dumps(kq, ensure_ascii=False, indent=1) + "\n")
    _ghi_chu(ra / "tom_tat.md", tom_tat_md(kq))
    ghi_csv(ra / "tom_tat.csv", ("kieu", "nhom", "nhan", "chi_so", "gia_tri", "ci95_duoi", "ci95_tren"),
            _dong_dai(chi_so))
    cot_o = ("tp", "fp", "fn", "tn", "tp_trong_so", "fp_trong_so", "fn_trong_so", "tn_trong_so")
    ghi_csv(ra / "nham_lan_may_khia_canh.csv", ("may", "nhan", "loai") + cot_o, dong_may)
    return kq


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Chấm một bộ dự đoán trên tập test người gán (docs/4-mo-hinh/dac-ta.md mục 5)")
    p.add_argument("--gold", type=Path, required=True, help="nhan_binh_luan.jsonl hay gold_labels.jsonl (nhãn người)")
    p.add_argument("--pred", type=Path, required=True, help="aspect_mentions.jsonl, nhan_sach.jsonl, hay CSV kc__")
    p.add_argument("--split", type=Path, default=SPLIT_MAC_DINH, help="split.json bản split-2.0")
    p.add_argument("--mau", type=Path, default=MAU_MAC_DINH, help="mau_gop.jsonl (tầng, N_h, máy của video)")
    p.add_argument("--output", type=Path, required=True, help="thư mục ghi kết quả")
    p.add_argument("--n-bootstrap", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--model-version", default=None, help="tên phiên bản mô hình ghi vào metadata (mặc định đọc từ file)")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        kq = chay(a.gold, a.pred, a.split, a.output, a.mau, a.n_bootstrap, a.seed, a.model_version)
    except (LoiDanhGia, json.JSONDecodeError) as loi:
        print(f"Không chấm được: {loi}", file=sys.stderr)
        return 2
    md, cs = kq["metadata"], kq["chi_so"]["co_trong_so"]
    print(f"{md['model_version']}: {md['so_binh_luan']} bình luận, {md['so_video']} video | nhãn chiều 2 macro-F1 "
          f"{_so(cs['khia_canh']['macro_f1']['gia_tri'], cs['khia_canh']['macro_f1']['ci95'])} | thái độ macro-F1 "
          f"{_so(cs['thai_do']['macro_f1']['gia_tri'], cs['thai_do']['macro_f1']['ci95'])} (có trọng số) → {a.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
