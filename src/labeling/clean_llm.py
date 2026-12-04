"""Mục đích: Làm sạch file nhãn LLM đã gộp theo docs/3-gan-nhan/dac-ta.md mục 3 ("Làm sạch"): bỏ dòng không dùng được, sửa chỗ chắc chắn, kiểm bằng checker, giữ khía cạnh và thái độ của dòng chỉ sai phần máy, gắn cờ nghi vấn, ghi bảng phẳng cho đội mô hình; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo:
    python -m src.labeling.clean_llm
    python -m src.labeling.clean_llm --vao <file.csv> --ra <thư mục>

Đầu vào mặc định nằm trong git dưới dạng zip (toan_bo_merged_labelled_train.zip): lệnh tự giải nén khi chưa có
CSV, và báo lỗi khi CSV đã có mà khác bản zip (src/io_utils.py, hàm giai_nen).
Đầu ra: data/labels/llm/lam_sach/nhan_sach.jsonl, nhan_sach.csv (ngoài git, tạo lại bằng lệnh này), bi_bo.csv,
bao_cao.json (có trong git).
Không sửa file đầu vào, không chia train và validation, không đổi nhãn theo đa số. Chạy lại ra cùng kết quả.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from src.io_utils import GOC, LoiGiaiNen, giai_nen, sha256
from src.models.target_model import doc_danh_muc

from . import final_labels as FL
from .check_sheet import TEN_HANG, LoiPhieu, bo_phan_may, chuan_hoa_may, doc_dong, tach
from .sheet import DANH_MUC

PHIEN_BAN = "clean-1.0"
VAO = GOC / "data" / "labels" / "phieu_toan_bo_labelled" / "toan_bo_merged_labelled_train.csv"
RA = GOC / "data" / "labels" / "llm" / "lam_sach"

COT_BINH_LUAN = ("comment_id", "video_id", "may_video", "la_reply", "binh_luan", "binh_luan_cha")
COT_NHAN = ("tieng_viet", "lien_quan", "noi_ve_thai_do", "muc_dich", "da_dung", "may_nhac", "ten_may", "chua_chac",
            "ghi_chu")
TAT_PHAN = {v: k for k, v in FL.ABBR_DIM2.items()}
TAT_THAI_DO = {v: k for k, v in FL.ABBR_ATTITUDE.items()}

# ---- Từ khóa cho cờ nghi vấn (chỉ để đánh dấu, không để sửa nhãn) -------------------------------------------
# Chữ tỏ đồng ý hay phản đối (đặc tả bộ nhãn mục 3, `tranh_luan`): danh sách ở đặc tả là ví dụ, đây thêm cách viết hay gặp
CHU_TRANH_LUAN = re.compile(
    r"\b(đúng|chuẩn|công nhận|chính xác|đồng ý|sai|nhầm|không phải|ko phải|k phải|hông phải|chưa chắc|chưa hẳn|"
    r"không hẳn|làm gì có|làm sao có|đâu có|có đâu|thì sao|xạo|điêu|bịa)\b")
# Chữ nói rõ máy của mình hay người nhà (đặc tả bộ nhãn mục 5 và mục 7 điểm 14)
CHU_SO_HUU = re.compile(
    r"\b(máy|con|đt|điện thoại|ip|iphone)\s+(của\s+)?(mình|tôi|tao|tớ|em|tui)\b|\bcủa\s+(mình|tôi|tao|tớ|tui)\b|"
    r"\b(mình|tôi|tao|tớ|em|tui)\s+(cũng\s+)?(đang\s+)?(xài|dùng|sài|sử dụng)\b|\bđang\s+(xài|dùng|sài)\b|"
    r"\bmua\s+về\b|\b(dùng|xài|sài)\s+(được\s+)?\d+\s*(năm|tháng|tuần|ngày)\b|\bnhà\s+(mình|em|tôi|tao)\b|"
    r"\b(vợ|chồng|bố|mẹ|ba|má|con trai|con gái|em trai|em gái|anh trai|chị gái)\s+(mình|em|tôi|tao|tớ)\b")
DAU_MINIGAME = re.compile(r"số may mắn|\bsmm\b|đáp án|giveaway|mini ?game")

# Loại lỗi của dòng bị bỏ, đọc từ thông báo của checker (sau khi đã bỏ phần máy)
LOAI_BO = (
    (r"#error!", "loi_excel"),
    (r"không đọc được", "khong_doc_duoc"),
    (r"không phải nhãn chiều 2", "phan_la"),
    (r"thiếu hay sai ký hiệu thái độ", "thieu_thai_do"),
    (r"thái độ không phải so sánh", "dau_so_sanh_sai"),
    (r"lien_quan là D", "lien_quan_mau_thuan"),
    (r"muc_dich không được trống", "muc_dich_trong"),
    (r"^(tieng_viet|lien_quan|muc_dich|da_dung|may_nhac):", "gia_tri_la"),
)


class LoiLamSach(ValueError):
    """Không đọc được file đầu vào."""


def doc_vao(p: Path) -> list[dict]:
    csv.field_size_limit(2**31 - 1)
    with open(p, encoding="utf-8-sig", newline="") as f:
        dong = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    thieu = [c for c in ("comment_id", "binh_luan", "nguoi_gan", *COT_NHAN[:7]) if dong and c not in dong[0]]
    if thieu:
        raise LoiLamSach(f"{p.name} thiếu cột {thieu}")
    return dong


def model_cua(nguon: str) -> str | None:
    """Lô ghi tên model thì trả tên model; lô chỉ ghi mã người (n01…) thì chưa biết model."""
    return None if re.fullmatch(r"n\d{2}", nguon) else nguon.split(":")[-1]


def sua_chac_chan(r: dict, ma_may_thuong: set[str]) -> tuple[dict, list[str]]:
    """Bước 2: chỉ sửa chỗ chắc chắn; trả (dòng đã sửa, các loại sửa)."""
    sua = []
    if any(re.search(r"\s", m) for m in tach(r.get("ten_may"))) or \
            any(re.search(r"\s", x.partition("@")[2].strip()) for x in tach(r.get("noi_ve_thai_do"))):
        sua.append("bo_dau_cach_ten_may")
    r2 = chuan_hoa_may(r)
    if r2.get("tieng_viet", "").lower() == "k":
        r2["tieng_viet"] = "khong"
        sua.append("tieng_viet_k_thanh_khong")
    tm = [m.lower() for m in tach(r2["ten_may"])]
    if tm and all(m in TEN_HANG and m not in ma_may_thuong for m in tm):
        r2["ten_may"], r2["may_nhac"] = "", "h"
        r2["noi_ve_thai_do"] = bo_phan_may(r2["noi_ve_thai_do"])
        sua.append("ten_hang_thanh_chi_hang")
    return r2, sua


def loai_bo(thong_bao: str) -> str:
    for mau, ten in LOAI_BO:
        if re.search(mau, thong_bao, re.IGNORECASE):
            return ten
    return "khac"


def viet_tat(noi_ve: list[dict]) -> str:
    """Nhãn chiều 2, 4 viết lại như trên phiếu: 'pin=@s24u>ip15prm, cam+'."""
    ra = []
    for p in noi_ve:
        x = TAT_PHAN[p["aspect"]] + "".join(TAT_THAI_DO[t] for t in p["thai_do"])
        if p["may"]:
            x += "@" + p["may"]
        if p["so_voi"]:
            x += ("~" if p["ben_hon"] == "ngang" else ">") + p["so_voi"]
        ra.append(x)
    return ", ".join(ra)


def co_nghi_van(r: dict, n: dict) -> list[str]:
    """Bước 4: cờ nghi vấn của một dòng đã giữ (trừ khac_da_so, tính trên cả tập)."""
    chu = r["binh_luan"].lower()
    reply = bool(r.get("la_reply") or r.get("binh_luan_cha"))
    co = []
    if "tranh_luan" in n["muc_dich"] and not CHU_TRANH_LUAN.search(chu):
        co.append("tl_khong_chu")
    if not reply and len(chu.split()) <= 2 and n["lien_quan"] == "dien_thoai" and n["may_nhac"] == "khong_nhac":
        co.append("cau_ngan_D")
    if "bao_loi" in n["muc_dich"] and n["da_dung"] != "co":
        co.append("bl_khong_da_dung")
    if n["da_dung"] == "co" and not CHU_SO_HUU.search(chu):
        co.append("da_dung_khong_chu")
    if len(n["ten_may"]) >= 2 and any("so_sanh" in p["thai_do"] and not p["ben_hon"] for p in n["noi_ve"]):
        co.append("ss_thieu_ben_hon")
    if DAU_MINIGAME.search(chu) and n["lien_quan"] == "dien_thoai":
        co.append("minigame_D")
    return co


def danh_dau_khac_da_so(giu: list[dict], toi_thieu: int = 3) -> None:
    """Cờ khac_da_so: câu không phải reply lặp từ `toi_thieu` lần, lien_quan khác nhãn đa số (hòa thì không xét)."""
    nhom = defaultdict(list)
    for x in giu:
        if not x["la_reply"]:
            nhom[re.sub(r"\s+", " ", x["binh_luan"].lower()).strip()].append(x)
    for ds in nhom.values():
        if len(ds) < toi_thieu:
            continue
        dem = Counter(x["lien_quan"] for x in ds).most_common()
        if len(dem) < 2 or dem[0][1] == dem[1][1]:
            continue
        for x in ds:
            if x["lien_quan"] != dem[0][0]:
                x["nghi_van"].append("khac_da_so")


def lam_sach(dong: list[dict], ma_may: set[str]) -> tuple[list[dict], list[dict]]:
    """Trả (dòng giữ, dòng bỏ). Dòng giữ là nhãn đã đọc kèm cờ; dòng bỏ là dòng gốc kèm lý do."""
    ma_may_thuong = {m.lower() for m in ma_may}
    giu, bo, da_gap = [], [], set()
    for r in dong:
        if not r.get("binh_luan"):
            bo.append({**r, "ly_do": "khong_co_chu", "thong_bao": ""})
            continue
        if r["comment_id"] in da_gap:
            bo.append({**r, "ly_do": "trung_comment_id", "thong_bao": ""})
            continue
        da_gap.add(r["comment_id"])
        r2, sua = sua_chac_chan(r, ma_may_thuong)
        ly_do_may = None
        try:
            n, _ = doc_dong(r2, ma_may)
        except LoiPhieu as loi_1:
            try:
                n, _ = doc_dong(r2, ma_may, bo_qua_may=True)   # bước 3: chỉ sai phần máy thì vẫn giữ khen chê
                ly_do_may = str(loi_1)
            except LoiPhieu as loi_2:
                bo.append({**r, "ly_do": loai_bo(str(loi_2)), "thong_bao": str(loi_2)})
                continue
        x = {k: r.get(k, "") for k in COT_BINH_LUAN}
        x["la_reply"] = bool(r.get("la_reply") or r.get("binh_luan_cha"))
        x.update({"label_source": "llm", "nguon": r["nguoi_gan"], "annotator": model_cua(r["nguoi_gan"]),
                  "tieng_viet": n["tieng_viet"], "lien_quan": n["lien_quan"], "noi_ve": n["noi_ve"],
                  "muc_dich": n["muc_dich"], "da_dung": n["da_dung"], "may_nhac": n["may_nhac"],
                  "ten_may": n["ten_may"], "chua_chac": n["chua_chac"], "ghi_chu": n["ghi_chu"],
                  "may_hong": ly_do_may is not None, "ly_do_may_hong": ly_do_may,
                  "nghi_van": co_nghi_van(r, n), "da_sua": sua, "phien_ban_lam_sach": PHIEN_BAN})
        giu.append(x)
    danh_dau_khac_da_so(giu)
    return giu, bo


def dong_phang(x: dict) -> dict:
    """Một dòng của nhan_sach.csv: nhãn đọc được bằng mắt, cộng mỗi mục đích và mỗi cặp phần × thái độ một cột 0/1."""
    cap = {(p["aspect"], t) for p in x["noi_ve"] for t in p["thai_do"]}
    d = {k: x[k] for k in COT_BINH_LUAN}
    d.update({"la_reply": int(x["la_reply"]), "nguon": x["nguon"], "annotator": x["annotator"] or "",
              "tieng_viet": int(x["tieng_viet"]), "lien_quan": x["lien_quan"], "noi_ve": viet_tat(x["noi_ve"]),
              "muc_dich": ";".join(x["muc_dich"]), "da_dung": x["da_dung"], "may_nhac": x["may_nhac"],
              "ten_may": ";".join(x["ten_may"]), "chua_chac": ";".join(x["chua_chac"]),
              "may_hong": int(x["may_hong"]), "nghi_van": ";".join(x["nghi_van"])})
    d.update({f"md__{m}": int(m in x["muc_dich"]) for m in FL.PURPOSES})
    d.update({f"kc__{a}__{t}": int((a, t) in cap) for a in FL.DIM2_LABELS for t in FL.ATTITUDES})
    return d


def _ghi(p: Path, viet) -> None:
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8", newline="") as f:
        viet(f)
    os.replace(tam, p)


def _ghi_csv(p: Path, cot: list[str], dong: list[dict]) -> None:
    def viet(f):
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        w.writerows(dong)
    _ghi(p, viet)


def chay(vao: Path = VAO, ra: Path = RA, danh_muc: Path = DANH_MUC) -> dict:
    try:
        vao = giai_nen(vao)   # file gộp để trong git dạng zip: giải nén khi chưa có CSV, kiểm khớp khi đã có
    except LoiGiaiNen as loi:
        raise LoiLamSach(str(loi)) from loi
    if not vao.exists():
        raise LoiLamSach(f"không thấy {vao}")
    dong = doc_vao(vao)
    giu, bo = lam_sach(dong, set(doc_danh_muc(danh_muc)))
    ra.mkdir(parents=True, exist_ok=True)

    _ghi(ra / "nhan_sach.jsonl",
         lambda f: f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in giu))
    phang = [dong_phang(x) for x in giu]
    _ghi_csv(ra / "nhan_sach.csv", list(phang[0]) if phang else list(COT_BINH_LUAN), phang)
    _ghi_csv(ra / "bi_bo.csv", ["comment_id", "video_id", "nguoi_gan", "ly_do", "thong_bao", "binh_luan",
                                "binh_luan_cha", *COT_NHAN], bo)

    theo_nguon = defaultdict(lambda: {"vao": 0, "giu": 0, "giu_may_hong": 0, "bo": 0, "bo_theo_ly_do": Counter()})
    for r in dong:
        theo_nguon[r.get("nguoi_gan", "")]["vao"] += 1
    for x in giu:
        theo_nguon[x["nguon"]]["giu"] += 1
        theo_nguon[x["nguon"]]["giu_may_hong"] += x["may_hong"]
    for r in bo:
        theo_nguon[r.get("nguoi_gan", "")]["bo"] += 1
        theo_nguon[r.get("nguoi_gan", "")]["bo_theo_ly_do"][r["ly_do"]] += 1
    bao_cao = {
        "phien_ban": PHIEN_BAN,
        "nguon": {"file": vao.name, "sha256": sha256(vao), "so_dong": len(dong)},
        "so_dong": {"vao": len(dong), "giu": len(giu), "giu_may_hong": sum(x["may_hong"] for x in giu),
                    "bo": len(bo), "bo_theo_ly_do": dict(Counter(r["ly_do"] for r in bo).most_common())},
        "da_sua": dict(Counter(s for x in giu for s in x["da_sua"]).most_common()),
        "nghi_van": dict(Counter(c for x in giu for c in x["nghi_van"]).most_common()),
        "dong_co_nghi_van": sum(bool(x["nghi_van"]) for x in giu),
        "llm_tu_danh_dau_chua_chac": sum(bool(x["chua_chac"]) for x in giu),
        "theo_nguon": {k: {**v, "bo_theo_ly_do": dict(v["bo_theo_ly_do"].most_common())}
                       for k, v in sorted(theo_nguon.items(), key=lambda kv: -kv[1]["vao"])},
        "ra": {ten: {"sha256": sha256(ra / ten)} for ten in ("nhan_sach.jsonl", "nhan_sach.csv", "bi_bo.csv")},
    }
    _ghi(ra / "bao_cao.json", lambda f: f.write(json.dumps(bao_cao, ensure_ascii=False, indent=1) + "\n"))
    return bao_cao


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Làm sạch nhãn LLM đã gộp (docs/3-gan-nhan/dac-ta.md mục 3)")
    p.add_argument("--vao", type=Path, default=VAO)
    p.add_argument("--ra", type=Path, default=RA)
    a = p.parse_args(argv)
    try:
        bc = chay(a.vao, a.ra)
    except LoiLamSach as loi:
        print(f"Không làm sạch được: {loi}", file=sys.stderr)
        return 2
    s = bc["so_dong"]
    print(f"Vào {s['vao']:,} dòng → giữ {s['giu']:,} (trong đó {s['giu_may_hong']:,} chỉ giữ khen chê, bỏ phần máy), "
          f"bỏ {s['bo']:,}; {bc['dong_co_nghi_van']:,} dòng có cờ nghi vấn → {a.ra}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
