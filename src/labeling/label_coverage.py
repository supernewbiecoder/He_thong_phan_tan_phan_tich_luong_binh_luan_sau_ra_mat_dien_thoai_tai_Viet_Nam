"""Mục đích: Bảng phân bố nhãn, lệch nhãn và độ phủ của nhãn LLM đã làm sạch (tập train và validation) so với toàn bộ bình luận sau tầng 2 (docs/3-gan-nhan/dac-ta.md mục 3, "Phân bố, lệch nhãn và độ phủ"); cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo, sau bước làm sạch (src/labeling/clean_llm.py):
    python -m src.labeling.label_coverage
    python -m src.labeling.label_coverage --nhan <nhan_sach.jsonl> --kho <comments.jsonl> --chia <chia_viec.json> --ra <thư mục>

Cách chạy bên trong (giải thích dài, ví dụ tính tay và cách tự kiểm: docs/3-gan-nhan/huong-dan-bang-phan-bo.md):
    1. doc_nhan đọc nhãn sạch; nhan_cua đổi mỗi câu thành tập nhãn theo từng chiều.
    2. thong_ke_nhan đếm số câu của mỗi nhãn, chấm đủ để train chưa, dự kiến bao nhiêu câu trong test, lệch bao
       nhiêu (phần 2 của báo cáo).
    3. lech_nguon so tỉ lệ một số nhãn của từng nguồn gán với mức chung (phần 3).
    4. do_phu đọc kho từng câu, xem câu đó đã có nhãn chưa, cộng theo lô, hãng, đời máy, thời điểm, reply, độ dài,
       video, máy (phần 4).
    5. tong_ket rút mỗi mặt một dòng cho bảng đánh giá tổng (phần 1); viet_md viết markdown; chay ghi hai file.

Đầu ra (ngoài git, cạnh file nhãn sạch): phan_bo_do_phu.md để đọc, phan_bo_do_phu.json cùng số để code khác dùng.
File ra chỉ có số đếm, tên nhãn, mã máy, mã lô và tên nguồn gán; không có chữ bình luận, mã bình luận hay mã video.
Nhãn LLM chưa đo trên nhãn người nên mọi tỉ lệ nhãn là số liệu minh họa. Các ngưỡng là đề xuất, chưa chốt.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from datetime import date
from pathlib import Path

from src.io_utils import GOC, sha256

from . import final_labels as FL
from .sheet import VAO as KHO
from .sheet import danh_muc_may
from .stats import wilson

PHIEN_BAN = "coverage-1.0"
NHAN = GOC / "data" / "labels" / "llm" / "lam_sach" / "nhan_sach.jsonl"
CHIA = GOC / "data" / "labels" / "phieu_toan_bo" / "chia_viec.json"
TEN_RA = "phan_bo_do_phu"

# ---- Ngưỡng: đề xuất, chưa chốt (đặc tả gán nhãn mục 3) ------------------------------------------------------
# Mỗi bảng ngưỡng đọc từ trên xuống: x đạt mức nào trước thì lấy mức đó (hàm muc).
CO_TEST = 1000                 # cỡ tập test dự kiến (AGENTS.md mục 6)
DIEM_GIA_DINH = 0.8            # điểm giả định của mô hình, để tính sai số khi chấm riêng một nhãn trên test
NGUONG_TRAIN = ((1000, "đủ"), (300, "ít"), (100, "rất ít"), (0, "quá ít"))           # theo số câu có nhãn
NGUONG_TEST = ((100, "chấm tốt"), (30, "chấm được, sai số lớn"), (0, "không chấm riêng được"))  # số câu dự kiến
NGUONG_LECH = ((10, "lệch nặng"), (3, "lệch vừa"), (0, "khá cân bằng"))   # nhãn nhiều nhất gấp mấy lần ít nhất
DAI_DIEN = (0.8, 1.25)         # hệ số đại diện dưới mức đầu là thiếu, trên mức sau là thừa
NHOM_TOI_THIEU = 0.01          # nhóm chiếm dưới 1% kho thì không xét đại diện (quá nhỏ, hệ số dao động)
LECH_NGUON = (1.5, 2.0)        # khác mức chung từ 1,5 lần thì đánh dấu, từ 2 lần thì đánh dấu đậm
NGUON_TOI_THIEU = 500          # nhóm câu của một nguồn ít hơn chừng này thì không đánh dấu
SO_CAU_TOI_THIEU = 20          # cả số câu thấy lẫn số câu chờ đợi đều dưới chừng này thì không đánh dấu


# ---- Tên hiển thị -----------------------------------------------------------------------------------------------
def _dao(bang: dict[str, str]) -> dict[str, str]:
    """Đảo bảng viết tắt của final_labels, vd {"D": "dien_thoai"} thành {"dien_thoai": "D"}, để in tên kèm viết tắt."""
    return {ma: vt for vt, ma in bang.items()}


TEN_NGAN = {
    "lien_quan": {"dien_thoai": "Điện thoại", "ngu_canh": "Ngữ cảnh", "nguoi_binh_luan": "Người bình luận",
                  "khong_lien_quan": "Không liên quan", "khong_xac_dinh": "Không xác định"},
    "muc_dich": {"danh_gia": "Đánh giá", "hoi": "Hỏi", "thong_tin": "Thông tin", "de_nghi": "Đề nghị",
                 "ban_than": "Bản thân", "bao_loi": "Báo lỗi", "tranh_luan": "Tranh luận", "dua": "Đùa",
                 "cong_kich": "Công kích", "minigame": "Minigame", "quang_cao": "Quảng cáo", "xa_giao": "Xã giao",
                 "khong_xac_dinh": "Không xác định"},
    "phan": {a: FL.NAMES[a].split(" (")[0] for a in FL.DIM2_LABELS},
    "thai_do": {t: FL.NAMES[t] for t in FL.ATTITUDES},
    "da_dung": {"co": "Có", "khong_ro": "Không rõ"},
    "may_nhac": {"goi_ten_may": "Gọi tên máy", "chi_hang": "Chỉ hãng", "khong_nhac": "Không nhắc"},
    "tieng_viet": {"co": "Có", "khong": "Không"},
}
VIET_TAT = {"lien_quan": _dao(FL.ABBR_RELEVANCE), "muc_dich": _dao(FL.ABBR_PURPOSE), "phan": _dao(FL.ABBR_DIM2),
            "thai_do": _dao(FL.ABBR_ATTITUDE), "da_dung": _dao(FL.ABBR_OWNER),
            "may_nhac": _dao(FL.ABBR_MODEL_MENTION), "tieng_viet": {"co": "co", "khong": "khong"}}

# 14 phần × 4 thái độ = 56 cặp, ghi dạng "phần|thái độ", vd "pin_sac|tich_cuc"
CAP = tuple(f"{a}|{t}" for a in FL.DIM2_LABELS for t in FL.ATTITUDES)
# (khóa, tên chiều, các nhãn, nền để tính %): nền "tat_ca" là mọi câu, "D" là câu D, "con_may" là câu còn phần máy.
# Danh sách nhãn lấy thẳng từ final_labels, nên nhãn nào 0 câu vẫn hiện ra với số 0, không bị mất khỏi bảng.
CHIEU = (
    ("lien_quan", "Chiều 1. Liên quan tới gì", FL.RELEVANCE, "tat_ca"),
    ("phan", "Chiều 2. Nói về phần nào", FL.DIM2_LABELS, "D"),
    ("cap", "Chiều 2 × 4. Phần và thái độ (lõi của ABSA)", CAP, "D"),
    ("muc_dich", "Chiều 3. Mục đích", FL.PURPOSES, "tat_ca"),
    ("thai_do", "Chiều 4. Thái độ (gộp mọi phần)", FL.ATTITUDES, "D"),
    ("da_dung", "Chiều 5. Đã dùng máy", FL.OWNER, "tat_ca"),
    ("may_nhac", "Chiều 6. Nhắc máy", FL.MODEL_MENTION, "con_may"),
    ("tieng_viet", "Cờ tiếng Việt", ("co", "khong"), "tat_ca"),
)
TEN_NEN = {"tat_ca": "% mọi câu", "D": "% câu D", "con_may": "% câu còn phần máy"}


def ten_nhan(chieu: str, ma: str) -> str:
    """Tên để in ra bảng, vd ten_nhan("lien_quan", "dien_thoai") = "Điện thoại (D)";
    ten_nhan("cap", "pin_sac|tich_cuc") = "Pin & sạc · Khen"."""
    if chieu == "cap":
        a, t = ma.split("|")
        return f"{TEN_NGAN['phan'][a]} · {TEN_NGAN['thai_do'][t]}"
    return f"{TEN_NGAN[chieu][ma]} ({VIET_TAT[chieu][ma]})"


# ---- Đọc ---------------------------------------------------------------------------------------------------------
def doc_nhan(p: Path) -> list[dict]:
    """Đọc nhan_sach.jsonl (đầu ra của bước làm sạch): mỗi dòng là một câu đã có nhãn.

    Bỏ ngay chữ bình luận (binh_luan, binh_luan_cha): bảng chỉ đếm nhãn, bỏ chữ thì nhẹ bộ nhớ và file ra không thể
    lộ chữ bình luận."""
    with open(p, encoding="utf-8") as f:
        return [{k: v for k, v in json.loads(d).items() if k not in ("binh_luan", "binh_luan_cha")}
                for d in f if d.strip()]


def doc_kho(p: Path) -> Iterator[dict]:
    """Đọc file tiền xử lý (toàn bộ bình luận, gọi là kho) từng dòng một, không nạp cả file vào bộ nhớ.

    Bỏ câu không còn chữ sau làm sạch (text_clean rỗng), giống lúc chia phiếu, nên tổng khớp số câu của
    chia_viec.json (473.739 câu trong lần chạy 02/12). Mỗi câu chỉ giữ: mã câu, mã video, máy của video,
    có phải reply không (có parent_id), số từ, ngày đăng."""
    with open(p, encoding="utf-8") as f:
        for dong in f:
            if not dong.strip():
                continue
            r = json.loads(dong)
            chu = (r.get("text_clean") or "").strip()
            if not chu:
                continue
            yield {"comment_id": r["comment_id"], "video_id": r["video_id"], "may": r.get("model") or "",
                   "la_reply": bool(r.get("parent_id")), "so_tu": len(chu.split()),
                   "ngay": (r.get("published_at") or "")[:10]}


def doc_chia(p: Path | None) -> dict[str, str]:
    """Đọc chia_viec.json (file chia phiếu cho 11 người, do src/labeling/full_sheets.py ghi) thành bảng tra
    video -> lô, vd {"<mã video>": "n01"}. Không có file thì trả bảng rỗng: mọi câu vào nhóm "ngoài chia việc"."""
    if p is None or not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    return {v: lo for lo, x in d.get("nguoi", {}).items() for v in x.get("video_ids", [])}


HANG_GOP = {"iphone": "Apple", "redmi": "Xiaomi", "poco": "Xiaomi"}


def may_theo_ma(danh_muc: list[dict]) -> dict[str, dict]:
    """Bảng tra mã máy -> hãng và ngày ra mắt, từ danh mục máy (config/pipeline.yaml, qua sheet.danh_muc_may).

    Hãng là chữ đầu của tên máy: "Samsung Galaxy A52" -> Samsung; gộp "iPhone" -> Apple, "Redmi", "Poco" -> Xiaomi.
    Thêm cả mã viết thường để tra không phân biệt hoa thường. Mã không có trong danh mục (vd video so sánh hai máy
    ghi "galaxys24fe|xiaomi14tpro") không tra được, nên ở các bảng thành "ngoài danh mục"."""
    ra: dict[str, dict] = {}
    for m in danh_muc:
        dau = (m.get("ten") or "").split()
        thong_tin = {"hang": HANG_GOP.get(dau[0].lower(), dau[0]) if dau else "không rõ",
                     "ngay_ra_mat": m.get("ngay_ra_mat") or ""}
        ra[m["ma_may"]] = thong_tin
        ra.setdefault(m["ma_may"].lower(), thong_tin)
    return ra


# ---- Nhóm --------------------------------------------------------------------------------------------------------
NHOM_SAU_RA_MAT = ("trước ngày ra mắt", "0–6 ngày", "7–29 ngày", "30–89 ngày", "90–364 ngày", "1–2 năm",
                   "trên 2 năm", "không rõ ngày")
NHOM_DOI_MAY = ("2016 trở về trước", "2017–2019", "2020–2022", "2023 trở đi", "ngoài danh mục")
NHOM_DO_DAI = ("1–2 từ", "3–5 từ", "6–15 từ", "16–40 từ", "trên 40 từ")
NHOM_LOAI = ("bình luận gốc", "reply")
NHOM_VIDEO = ("chưa có câu nào", "dưới 50%", "50–94%", "từ 95%")
NHOM_PHU_MAY = ("chưa có câu nào", "dưới 10%", "10–49%", "từ 50%")
NHOM_D_MAY = ("từ 1.000", "300–999", "100–299", "1–99", "0")


def nhom_sau_ra_mat(ngay_bl: str, ngay_ra: str) -> str:
    """Bình luận đăng sau ngày ra mắt máy của video bao nhiêu ngày, xếp vào nhóm.

    Vd máy ra 2024-01-17: đăng 2024-01-16 -> "trước ngày ra mắt"; 2024-01-17 -> "0–6 ngày"; 2024-01-24 (7 ngày)
    -> "7–29 ngày". Thiếu ngày đăng hay ngày ra mắt (máy ngoài danh mục) -> "không rõ ngày"."""
    try:
        d = (date.fromisoformat(ngay_bl[:10]) - date.fromisoformat(ngay_ra)).days
    except (TypeError, ValueError):
        return "không rõ ngày"
    if d < 0:
        return "trước ngày ra mắt"
    for tran, ten in ((7, "0–6 ngày"), (30, "7–29 ngày"), (90, "30–89 ngày"), (365, "90–364 ngày"),
                      (730, "1–2 năm")):
        if d < tran:
            return ten
    return "trên 2 năm"


def nhom_doi_may(ngay_ra: str) -> str:
    """Đời máy theo năm ra mắt: 2016 trở về trước, 2017–2019, 2020–2022, 2023 trở đi; không có ngày thì
    "ngoài danh mục"."""
    if not ngay_ra:
        return "ngoài danh mục"
    nam = int(ngay_ra[:4])
    for tran, ten in ((2016, "2016 trở về trước"), (2019, "2017–2019"), (2022, "2020–2022")):
        if nam <= tran:
            return ten
    return "2023 trở đi"


def nhom_do_dai(so_tu: int) -> str:
    """Độ dài câu theo số từ (tách theo khoảng trắng trên text_clean): 1–2, 3–5, 6–15, 16–40, trên 40 từ."""
    for tran, ten in ((2, "1–2 từ"), (5, "3–5 từ"), (15, "6–15 từ"), (40, "16–40 từ")):
        if so_tu <= tran:
            return ten
    return "trên 40 từ"


def _nhom_phu_may(kho: int, gan: int) -> str:
    """Một máy, theo phần trăm câu đã gán: chưa có câu nào, dưới 10%, 10–49%, từ 50%."""
    p = gan / kho if kho else 0.0
    return "chưa có câu nào" if gan == 0 else "dưới 10%" if p < 0.1 else "10–49%" if p < 0.5 else "từ 50%"


def _nhom_video(kho: int, gan: int) -> str:
    """Một video, theo phần trăm câu đã gán: chưa có câu nào, dưới 50%, 50–94%, từ 95%."""
    p = gan / kho if kho else 0.0
    return "chưa có câu nào" if gan == 0 else "dưới 50%" if p < 0.5 else "50–94%" if p < 0.95 else "từ 95%"


def _nhom_d_may(d: int) -> str:
    """Một máy, theo số câu D (nói về điện thoại) đã gán: 0, 1–99, 100–299, 300–999, từ 1.000."""
    return "từ 1.000" if d >= 1000 else "300–999" if d >= 300 else "100–299" if d >= 100 else "1–99" if d else "0"


# ---- Phân bố và lệch nhãn ----------------------------------------------------------------------------------------
def nhan_cua(x: dict) -> dict[str, set[str]]:
    """Đổi nhãn của một câu thành tập (set) nhãn theo từng chiều, để mỗi nhãn chỉ tính một lần trong một câu.

    Vd câu "pin con này trâu, pin con kia yếu" gán `pin+@a, pin-@b`, mục đích `dg`:
        phan     = {pin_sac}                           -> phần pin tính 1 câu, dù nhắc hai lần
        thai_do  = {tich_cuc, tieu_cuc}                -> câu này được tính là có khen, và cũng có chê
        cap      = {pin_sac|tich_cuc, pin_sac|tieu_cuc}
        muc_dich = {danh_gia}
    Câu không phải D có noi_ve rỗng, nên phan, thai_do, cap đều rỗng."""
    noi_ve = x.get("noi_ve") or []
    return {
        "lien_quan": {x["lien_quan"]},
        "phan": {p["aspect"] for p in noi_ve},
        "cap": {f"{p['aspect']}|{t}" for p in noi_ve for t in p["thai_do"]},
        "muc_dich": set(x.get("muc_dich") or ()),
        "thai_do": {t for p in noi_ve for t in p["thai_do"]},
        "da_dung": {x["da_dung"]},
        "may_nhac": {x["may_nhac"]},
        "tieng_viet": {"co" if x.get("tieng_viet") else "khong"},
    }


def muc(x: float, nguong: tuple) -> str:
    """Tra mức theo bảng ngưỡng, đọc từ trên xuống, gặp mức đầu tiên mà x đạt thì lấy.

    Vd muc(679, NGUONG_TRAIN) = "ít", vì 679 chưa tới 1.000 nhưng từ 300 trở lên."""
    for tran, ten in nguong:
        if x >= tran:
            return ten
    return nguong[-1][1]


def sai_so(e: float) -> float | None:
    """Sai số khi chấm riêng một nhãn có e câu trong test: nửa khoảng tin cậy 95% theo công thức Wilson
    (src/labeling/stats.py), giả sử điểm thật của mô hình là DIEM_GIA_DINH = 0,8.

    Vd e = 100 -> 0,078; e = 30 -> 0,14; e = 5 -> 0,29. Đọc là: chấm trên 30 câu thì điểm đo được có thể lệch
    điểm thật khoảng ±0,14. Dưới 1 câu thì không tính (trả None)."""
    n = round(e)
    if n < 1:
        return None
    _, duoi, tren = wilson(round(DIEM_GIA_DINH * n), n)
    return round((tren - duoi) / 2, 3)


def dong_nhan(n: int, nen: int, nen_test: int) -> dict:
    """Một dòng của bảng phân bố, cho một nhãn.

    n là số câu có nhãn; nen là mẫu số để tính %; nen_test là mẫu số để ước số câu có trong test.
    Vd (lần chạy 02/12) phần pin: n = 6.382, nen = 82.099 câu D -> 7,8% câu D. nen_test = 133.807 (mọi câu, vì test gồm mọi loại câu,
    không chỉ câu D) -> dự kiến 1.000 × 6.382 / 133.807 ≈ 48 câu pin trong test 1.000 câu."""
    e = CO_TEST * n / nen_test if nen_test else 0.0
    return {"so_cau": n, "ti_le": round(n / nen, 6) if nen else 0.0, "train": muc(n, NGUONG_TRAIN),
            "du_kien_test": round(e, 1), "sai_so_test": sai_so(e), "test": muc(e, NGUONG_TEST)}


def do_lech(dem: Counter, cac_nhan: tuple) -> dict:
    """Độ lệch giữa các nhãn trong một chiều.

    gap = số câu của nhãn nhiều nhất / số câu của nhãn ít nhất; vd chiều 1 lần chạy 02/12: 82.099 / 2.168 ≈ 38 lần -> lệch nặng.
    do_deu = entropy chuẩn hóa: 1 khi các nhãn bằng nhau, 0 khi dồn hết vào một nhãn.
    Có nhãn 0 câu thì không chia được, ghi "có nhãn chưa có câu nào". Hòa thì lấy nhãn đứng trước trong bộ nhãn."""
    so = [dem.get(m, 0) for m in cac_nhan]
    i_lon = max(range(len(so)), key=lambda i: (so[i], -i))      # hòa thì lấy nhãn đứng trước
    i_nho = min(range(len(so)), key=lambda i: (so[i], i))
    tong = sum(so)
    deu = (-sum(v / tong * math.log(v / tong) for v in so if v) / math.log(len(so))
           if tong and len(so) > 1 else None)
    gap = so[i_lon] / so[i_nho] if so[i_nho] else None
    return {"nhieu_nhat": cac_nhan[i_lon], "it_nhat": cac_nhan[i_nho],
            "gap": None if gap is None else round(gap, 1), "do_deu": None if deu is None else round(deu, 3),
            "muc": "có nhãn chưa có câu nào" if gap is None else muc(gap, NGUONG_LECH)}


def thong_ke_nhan(ds: list[dict], nhan: list[dict[str, set[str]]]) -> dict:
    """Phần 2 của báo cáo: đếm số câu của mỗi nhãn ở mọi chiều, rồi gọi dong_nhan cho từng nhãn, do_lech cho từng
    chiều. ds là các câu đã đọc, nhan là kết quả nhan_cua của từng câu (cùng thứ tự).

    Mẫu số (nền): chiều 2, chiều 4 và cặp phần × thái độ tính trên câu D, vì chỉ câu D mới có phần. Chiều 6 bỏ các câu
    sai phần máy (may_hong): bước làm sạch đã bỏ phần "máy nào" của các câu đó. Các chiều khác tính trên mọi câu.
    Nhãn không có trong bộ nhãn chốt được đếm riêng ở nhan_ngoai_bo để lộ ra, không bị bỏ qua im lặng."""
    tong = len(ds)
    dem: dict[str, Counter] = defaultdict(Counter)
    so_D = so_may_hong = nhieu_md = 0
    for x, n in zip(ds, nhan):
        so_D += x["lien_quan"] == "dien_thoai"
        so_may_hong += bool(x.get("may_hong"))
        nhieu_md += len(n["muc_dich"]) > 1
        for k, tap in n.items():
            if k == "may_nhac" and x.get("may_hong"):      # dòng sai phần máy: chiều 6 không dùng được
                continue
            dem[k].update(tap)
    nen = {"tat_ca": tong, "D": so_D, "con_may": tong - so_may_hong}
    chieu, nhan_la = {}, {}
    for k, ten, cac_nhan, loai_nen in CHIEU:
        nen_test = nen["con_may"] if loai_nen == "con_may" else tong
        chieu[k] = {"ten": ten, "nen": loai_nen, "so_cau_nen": nen[loai_nen],
                    "nhan": {m: dong_nhan(dem[k][m], nen[loai_nen], nen_test) for m in cac_nhan},
                    "lech": do_lech(dem[k], cac_nhan)}
        la = sorted(set(dem[k]) - set(cac_nhan))
        if la:
            nhan_la[k] = {m: dem[k][m] for m in la}
    return {"so_cau": tong, "so_cau_D": so_D, "so_cau_may_hong": so_may_hong,
            "ti_le_nhieu_muc_dich": round(nhieu_md / tong, 6) if tong else 0.0, "nhan_ngoai_bo": nhan_la,
            "chieu": chieu}


# ---- Lệch theo nguồn gán -----------------------------------------------------------------------------------------
# Mỗi chỉ số là tỉ lệ câu thỏa điều kiện. Chỉ số "chỉ tính trên câu D" lấy mẫu số là số câu D của chính nguồn đó.
# x là câu đã đọc, n là tập nhãn của câu (nhan_cua).
CHI_SO = (  # (khóa, tên, chỉ tính trên câu D, điều kiện)
    ("lq_D", "Liên quan: điện thoại (D)", False, lambda x, n: x["lien_quan"] == "dien_thoai"),
    ("lq_N", "Liên quan: ngữ cảnh (N)", False, lambda x, n: x["lien_quan"] == "ngu_canh"),
    ("lq_B", "Liên quan: người bình luận (B)", False, lambda x, n: x["lien_quan"] == "nguoi_binh_luan"),
    ("lq_L", "Liên quan: không liên quan (L)", False, lambda x, n: x["lien_quan"] == "khong_lien_quan"),
    ("lq_X", "Liên quan: không xác định (X)", False, lambda x, n: x["lien_quan"] == "khong_xac_dinh"),
    ("D_2_phan", "Câu D nói từ hai phần trở lên", True, lambda x, n: len(n["phan"]) >= 2),
    ("D_chi_mc", "Câu D chỉ nói cả máy (mc)", True, lambda x, n: n["phan"] == {"may_chung"}),
    ("D_khen", "Câu D có khen (+)", True, lambda x, n: "tich_cuc" in n["thai_do"]),
    ("D_che", "Câu D có chê (-)", True, lambda x, n: "tieu_cuc" in n["thai_do"]),
    ("D_ss", "Câu D có so sánh (=)", True, lambda x, n: "so_sanh" in n["thai_do"]),
    ("D_0", "Câu D có phần không đánh giá (0)", True, lambda x, n: "khong_danh_gia" in n["thai_do"]),
    ("md_dg", "Mục đích: đánh giá (dg)", False, lambda x, n: "danh_gia" in n["muc_dich"]),
    ("md_hoi", "Mục đích: hỏi (hoi)", False, lambda x, n: "hoi" in n["muc_dich"]),
    ("md_tt", "Mục đích: thông tin (tt)", False, lambda x, n: "thong_tin" in n["muc_dich"]),
    ("md_tl", "Mục đích: tranh luận (tl)", False, lambda x, n: "tranh_luan" in n["muc_dich"]),
    ("md_bt", "Mục đích: bản thân (bt)", False, lambda x, n: "ban_than" in n["muc_dich"]),
    ("md_xg", "Mục đích: xã giao (xg)", False, lambda x, n: "xa_giao" in n["muc_dich"]),
    ("dd_c", "Đã dùng máy: có (c)", False, lambda x, n: x["da_dung"] == "co"),
    ("mn_t", "Nhắc máy: gọi tên (t)", False, lambda x, n: x["may_nhac"] == "goi_ten_may"),
    ("mn_h", "Nhắc máy: chỉ hãng (h)", False, lambda x, n: x["may_nhac"] == "chi_hang"),
    ("chua_chac", "LLM tự ghi chưa chắc", False, lambda x, n: bool(x.get("chua_chac"))),
    ("nghi_van", "Có cờ nghi vấn khi làm sạch", False, lambda x, n: bool(x.get("nghi_van"))),
    ("may_hong", "Sai phần máy, đã bỏ phần máy", False, lambda x, n: bool(x.get("may_hong"))),
)


CHAT_LUONG = {"chua_chac", "nghi_van", "may_hong"}   # cờ chất lượng, không phải nhãn


def dau_lech(ti_le: float | None, chung: float, nen: int, dem: int) -> tuple[str, float | None]:
    """Đánh dấu một ô của bảng lệch theo nguồn. he_so = tỉ lệ của nguồn / tỉ lệ chung.

    Từ 1,5 lần trở lên (hay xuống 1/1,5 trở xuống) là ↑ (↓); từ 2 lần là ↑↑ (↓↓). Vd lần chạy 02/12: n05 gán X 27,8% trong
    khi chung 7,1% -> hệ số 3,9 -> ↑↑. Không đánh dấu khi nền của nguồn (số câu, hay số câu D với chỉ số tính trên câu D)
    dưới 500, hoặc khi cả số câu thấy (dem) lẫn số câu chờ đợi theo mức chung (chung × nen) đều dưới 20."""
    if ti_le is None or chung <= 0:
        return "", None
    he_so = ti_le / chung
    if nen < NGUON_TOI_THIEU or max(dem, chung * nen) < SO_CAU_TOI_THIEU:
        return "", round(he_so, 2)
    nho, lon = LECH_NGUON
    dau = ("↑↑" if he_so >= lon else "↑" if he_so >= nho else "↓↓" if he_so <= 1 / lon
           else "↓" if he_so <= 1 / nho else "")
    return dau, round(he_so, 2)


def lech_nguon(ds: list[dict], nhan: list[dict[str, set[str]]]) -> dict:
    """Phần 3 của báo cáo: với từng nguồn gán (cột nguon của nhãn sạch, tức giá trị nguoi_gan gốc) và từng chỉ số
    trong CHI_SO, tính tỉ lệ của nguồn và tỉ lệ chung (mọi nguồn gộp lại), rồi gọi dau_lech.

    Trong vòng lặp, khóa "" là mức chung: mỗi câu được cộng hai lần, một lần vào "" và một lần vào nguồn của nó."""
    dem: dict[str, Counter] = defaultdict(Counter)
    nen: dict[str, Counter] = defaultdict(Counter)
    so_dong: Counter = Counter()
    for x, n in zip(ds, nhan):
        for g in ("", x.get("nguon") or "(không ghi nguồn)"):      # "" là mức chung
            so_dong[g] += 1
            for k, _, chi_D, dieu_kien in CHI_SO:
                if chi_D and x["lien_quan"] != "dien_thoai":
                    continue
                nen[g][k] += 1
                dem[g][k] += bool(dieu_kien(x, n))
    nguon = sorted((g for g in so_dong if g), key=lambda g: (-so_dong[g], g))
    chi_so = []
    for k, ten, chi_D, _ in CHI_SO:
        chung = dem[""][k] / nen[""][k] if nen[""][k] else 0.0
        theo = {}
        for g in nguon:
            b = nen[g][k]
            tl = dem[g][k] / b if b else None
            dau, he_so = dau_lech(tl, chung, b, dem[g][k])
            theo[g] = {"ti_le": None if tl is None else round(tl, 6), "he_so": he_so, "dau": dau, "nen": b}
        chi_so.append({"khoa": k, "ten": ten, "chi_D": chi_D, "la_co_chat_luong": k in CHAT_LUONG,
                       "chung": round(chung, 6), "theo_nguon": theo})
    return {"nguon": [{"ten": g, "so_cau": so_dong[g]} for g in nguon], "chi_so": chi_so}


# ---- Độ phủ so với kho ------------------------------------------------------------------------------------------
NHOM = (  # (khóa, tên, thứ tự: bộ nhóm cố định, "ten" theo tên, None theo số câu trong kho)
    ("lo", "Lô chia việc", "ten"),
    ("hang", "Hãng", None),
    ("doi_may", "Đời máy (năm ra mắt)", NHOM_DOI_MAY),
    ("sau_ra_mat", "Thời điểm bình luận so với ngày ra mắt máy của video", NHOM_SAU_RA_MAT),
    ("loai", "Reply hay bình luận gốc", NHOM_LOAI),
    ("do_dai", "Độ dài câu (số từ sau làm sạch)", NHOM_DO_DAI),
)


def dai_dien(he_so: float | None, ti_le_kho: float = 1.0) -> str:
    """Đánh giá một nhóm theo hệ số đại diện: dưới 0,8 thiếu, trên 1,25 thừa, còn lại đúng tỉ lệ.
    Nhóm chiếm dưới 1% kho thì không xét, vì nhóm nhỏ thì hệ số dao động mạnh."""
    if he_so is None:
        return ""
    if ti_le_kho < NHOM_TOI_THIEU:
        return "nhóm nhỏ, không xét"
    return "thiếu" if he_so < DAI_DIEN[0] else "thừa" if he_so > DAI_DIEN[1] else "đúng tỉ lệ"


def bang_dai_dien(o: dict[str, list[int]], tong_kho: int, tong_gan: int, thu_tu) -> list[dict]:
    """Các dòng của một bảng độ phủ (theo hãng, đời máy…). o là {nhóm: [số câu trong kho, số câu đã gán]}.

    Vd (lần chạy 02/12) Apple: 141.980 câu trong kho (30,0% kho), đã gán 52.830 (39,5% số câu đã gán) -> độ phủ 52.830 / 141.980
    = 37,2%; hệ số đại diện 39,5 / 30,0 = 1,32 -> thừa: trong nhãn, Apple chiếm nhiều hơn tỉ lệ thật trong kho."""
    if thu_tu == "ten":
        khoa = sorted(o)
    elif thu_tu is None:
        khoa = sorted(o, key=lambda u: (-o[u][0], u))
    else:
        khoa = [k for k in thu_tu if k in o] + sorted(set(o) - set(thu_tu))
    hang = []
    for k in khoa:
        kho, gan = o[k]
        tl_kho = kho / tong_kho if tong_kho else 0.0
        tl_gan = gan / tong_gan if tong_gan else 0.0
        he_so = round(tl_gan / tl_kho, 2) if tl_kho and tong_gan else None
        hang.append({"nhom": k, "kho": kho, "ti_le_kho": round(tl_kho, 6), "da_gan": gan,
                     "ti_le_gan": round(tl_gan, 6), "do_phu": round(gan / kho, 6) if kho else 0.0,
                     "he_so": he_so, "danh_gia": dai_dien(he_so, tl_kho)})
    return hang


def do_phu(kho: Iterable[dict], ds: list[dict], chia: dict[str, str], may: dict[str, dict]) -> dict:
    """Phần 4 của báo cáo: đi qua kho từng câu một, tra mã câu trong nhãn sạch để biết câu đó đã có nhãn chưa, rồi
    cộng vào các nhóm: lô, hãng, đời máy, thời điểm sau ra mắt, reply hay gốc, độ dài, video, máy.

    Mọi thuộc tính dùng để chia nhóm (máy, ngày, reply, độ dài) lấy từ kho, không lấy từ nhãn, nên câu đã gán và
    chưa gán được chia nhóm theo cùng một cách. Câu có nhãn mà không thấy trong kho đếm ở khong_co_trong_kho."""
    theo_id = {x["comment_id"]: x for x in ds}
    o = {k: defaultdict(lambda: [0, 0]) for k, _, _ in NHOM}
    theo_may: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])     # câu trong kho, đã gán, câu D đã gán
    theo_video: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    nguon_lo: dict[str, Counter] = defaultdict(Counter)
    thay: set[str] = set()
    tong = 0
    for r in kho:
        tong += 1
        x = theo_id.get(r["comment_id"])
        if x is not None:
            thay.add(r["comment_id"])
        m = may.get(r["may"]) or may.get(r["may"].lower())
        ngay_ra = m["ngay_ra_mat"] if m else ""
        lo = chia.get(r["video_id"], "ngoài chia việc")
        nhom = {"lo": lo, "hang": m["hang"] if m else "ngoài danh mục", "doi_may": nhom_doi_may(ngay_ra),
                "sau_ra_mat": nhom_sau_ra_mat(r["ngay"], ngay_ra),
                "loai": "reply" if r["la_reply"] else "bình luận gốc", "do_dai": nhom_do_dai(r["so_tu"])}
        for k, v in nhom.items():
            o[k][v][0] += 1
            o[k][v][1] += x is not None
        tm = theo_may[r["may"] or "không rõ"]
        tv = theo_video[r["video_id"]]
        tm[0] += 1
        tv[0] += 1
        if x is not None:
            tm[1] += 1
            tv[1] += 1
            tm[2] += x["lien_quan"] == "dien_thoai"
            nguon_lo[lo][x.get("nguon") or "(không ghi nguồn)"] += 1
    gan = len(thay)
    bang = {k: {"ten": ten, "dong": bang_dai_dien(o[k], tong, gan, thu_tu)} for k, ten, thu_tu in NHOM}
    for d in bang["lo"]["dong"]:
        d["nguon"] = [{"ten": g, "so_cau": s} for g, s in sorted(nguon_lo[d["nhom"]].items(),
                                                                key=lambda u: (-u[1], u[0]))]
    video = {k: {"so_video": 0, "kho": 0, "da_gan": 0} for k in NHOM_VIDEO}
    for k_v, g_v in theo_video.values():
        b = video[_nhom_video(k_v, g_v)]
        b["so_video"] += 1
        b["kho"] += k_v
        b["da_gan"] += g_v
    cac_may = []
    for ma, (k_m, g_m, d_m) in sorted(theo_may.items(), key=lambda u: (-u[1][0], u[0])):
        m = may.get(ma) or may.get(ma.lower())
        cac_may.append({"may": ma, "hang": m["hang"] if m else "ngoài danh mục",
                        "ngay_ra_mat": m["ngay_ra_mat"] if m else "", "kho": k_m, "da_gan": g_m,
                        "do_phu": round(g_m / k_m, 6) if k_m else 0.0, "cau_D": d_m})
    phu_may = Counter(_nhom_phu_may(r["kho"], r["da_gan"]) for r in cac_may)
    d_may = Counter(_nhom_d_may(r["cau_D"]) for r in cac_may)
    return {"so_cau_kho": tong, "so_cau_da_gan": gan, "khong_co_trong_kho": len(theo_id) - gan,
            "do_phu": round(gan / tong, 6) if tong else 0.0, "so_video": len(theo_video), "video": video,
            "nhom": bang, "may": cac_may,
            "tom_may": {"so_may": len(cac_may), "do_phu": {k: phu_may.get(k, 0) for k in NHOM_PHU_MAY},
                        "cau_D": {k: d_may.get(k, 0) for k in NHOM_D_MAY}}}


# ---- Bảng đánh giá tổng -----------------------------------------------------------------------------------------
def _n(x: float) -> str:
    """Số nguyên có dấu chấm hàng nghìn: 133807 -> "133.807"."""
    return f"{round(x):,}".replace(",", ".")


def _so(x: float, le: int = 1) -> str:
    """Số thập phân dấu phẩy: 7.8 -> "7,8"."""
    return f"{x:.{le}f}".replace(".", ",")


def _pt(x: float) -> str:
    """Tỉ lệ ra phần trăm (không kèm dấu %): 0.078 -> "7,8"; dưới 1% thì hai chữ số lẻ: 0.0016 -> "0,16"."""
    return _so(100 * x, 2 if 0 < x < 0.01 else 1)


def _liet_ke(ten: list[str], toi_da: int = 6) -> str:
    """Nối tối đa 6 tên, còn lại ghi "và N nhãn khác"."""
    return ", ".join(ten[:toi_da]) + (f" và {len(ten) - toi_da} nhãn khác" if len(ten) > toi_da else "")


def _danh_gia_chieu(k: str, c: dict) -> tuple[str, str]:
    """Một dòng của bảng đánh giá tổng cho một chiều: nhãn nhiều nhất, ít nhất, mức lệch, nhãn nào chưa đủ để train
    hay để chấm. Riêng cặp phần × thái độ: đếm số cặp ở từng mức, vì tỉ số nhiều nhất / ít nhất của 56 cặp không
    nói lên gì."""
    lech, nhan = c["lech"], c["nhan"]
    lon, nho = nhan[lech["nhieu_nhat"]], nhan[lech["it_nhat"]]
    so_lieu = (f"nhiều nhất: {ten_nhan(k, lech['nhieu_nhat'])} {_pt(lon['ti_le'])}%; ít nhất: "
               f"{ten_nhan(k, lech['it_nhat'])} {_pt(nho['ti_le'])}% ({_n(nho['so_cau'])} câu)")
    muc_lech = lech["muc"] + ("" if lech["gap"] is None else f" (gấp {_n(lech['gap'])} lần)")
    duoi = [m for m, d in nhan.items() if d["train"] != "đủ"]
    khong_cham = [m for m, d in nhan.items() if d["test"] == "không chấm riêng được"]
    if len(nhan) <= 5:
        phan_sau = (f"nhãn ít nhất {nho['train']} để train, dự kiến {_so(nho['du_kien_test'], 0)} câu trong test "
                    f"({nho['test']})")
    else:
        ten = [ten_nhan(k, m) for m in sorted(duoi, key=lambda m: nhan[m]["so_cau"])]
        phan_sau = (f"{len(duoi)}/{len(nhan)} nhãn dưới 1.000 câu" + (f" ({_liet_ke(ten)})" if ten else "")
                    + f"; {len(khong_cham)}/{len(nhan)} nhãn dự kiến dưới 30 câu trong test"
                    + (f" ({_liet_ke([ten_nhan(k, m) for m in sorted(khong_cham, key=lambda m: nhan[m]['so_cau'])])})"
                       if khong_cham else ""))
    if k == "cap":                     # 56 cặp: tỉ số nhiều nhất / ít nhất không nói lên gì, đếm số cặp theo mức
        muc_cap = Counter(d["train"] for d in nhan.values())
        so_lieu = f"{len(nhan)} cặp: " + ", ".join(f"{muc_cap.get(t, 0)} {t}" for _, t in NGUONG_TRAIN)
        it_nhat = sorted(nhan, key=lambda m: (nhan[m]["so_cau"], m))[:6]
        phan_sau = (f"{len(khong_cham)}/{len(nhan)} cặp dự kiến dưới 30 câu trong test, nên không chấm riêng từng "
                    "cặp được; ít nhất: " + ", ".join(f"{ten_nhan(k, m)} ({_n(nhan[m]['so_cau'])})" for m in it_nhat))
        return so_lieu, phan_sau
    return so_lieu, f"{muc_lech}; {phan_sau}"


def _danh_gia_nhom(dong: list[dict]) -> str:
    """Liệt kê nhóm thiếu và nhóm thừa của một bảng độ phủ, kèm hệ số, vd "thiếu: Vivo (0,42); thừa: Apple (1,32)"."""
    thieu = [f"{d['nhom']} ({_so(d['he_so'], 2)})" for d in dong if d["danh_gia"] == "thiếu"]
    thua = [f"{d['nhom']} ({_so(d['he_so'], 2)})" for d in dong if d["danh_gia"] == "thừa"]
    if not thieu and not thua:
        return "mọi nhóm đúng tỉ lệ"
    return "; ".join(x for x in (f"thiếu: {', '.join(thieu)}" if thieu else "",
                                 f"thừa: {', '.join(thua)}" if thua else "") if x)


def tong_ket(tk: dict, ln: dict, dp: dict) -> list[dict]:
    """Phần 1 của báo cáo (bảng đánh giá tổng): từ kết quả phần 2 (tk), phần 3 (ln) và phần 4 (dp), rút mỗi mặt một
    dòng gồm "số liệu" và "đánh giá". Không tính thêm số mới, chỉ chọn và viết lại số đã có."""
    hang = []
    lo = [d for d in dp["nhom"]["lo"]["dong"] if d["nhom"] != "ngoài chia việc"]
    du = [d["nhom"] for d in lo if d["do_phu"] >= 0.95]
    mot_phan = [f"{d['nhom']} ({_pt(d['do_phu'])}%)" for d in lo if 0 < d["do_phu"] < 0.95]
    chua = [d["nhom"] for d in lo if d["da_gan"] == 0]
    hang.append({"mat": "Lượng nhãn",
                 "so_lieu": f"{_n(dp['so_cau_da_gan'])} câu có nhãn sạch, phủ {_pt(dp['do_phu'])}% của "
                            f"{_n(dp['so_cau_kho'])} câu có chữ",
                 "danh_gia": f"lô gán gần đủ: {', '.join(du) or 'không có'}; gán một phần: "
                             f"{', '.join(mot_phan) or 'không có'}; chưa gán: {', '.join(chua) or 'không có'}"})
    for k, _, _, _ in CHIEU:
        so_lieu, danh_gia = _danh_gia_chieu(k, tk["chieu"][k])
        hang.append({"mat": tk["chieu"][k]["ten"], "so_lieu": so_lieu, "danh_gia": danh_gia})
    for co_cl, mat in ((False, "Lệch nhãn theo nguồn gán"), (True, "Cờ chất lượng theo nguồn gán")):
        o_lech = [(abs(math.log(max(v["he_so"], 1e-9))), g, c, v) for c in ln["chi_so"]
                  if c["la_co_chat_luong"] == co_cl for g, v in c["theo_nguon"].items() if v["dau"]]
        dam = sum(v["dau"] in ("↑↑", "↓↓") for *_, v in o_lech)
        noi_bat = [f"{g}: {c['ten']} {_pt(v['ti_le'])}% so với {_pt(c['chung'])}% chung"
                   for _, g, c, v in sorted(o_lech, key=lambda u: (-u[0], u[1], u[2]["khoa"]))[:5]]
        hang.append({"mat": mat, "so_lieu": f"{len(o_lech)} ô khác mức chung từ 1,5 lần, trong đó {dam} ô từ 2 lần",
                     "danh_gia": ("lệch nhất: " + "; ".join(noi_bat)) if noi_bat else "không nguồn nào lệch rõ"})
    v = dp["video"]
    mot_phan_v = v["50–94%"]["so_video"] + v["dưới 50%"]["so_video"]
    hang.append({"mat": "Độ phủ theo video",
                 "so_lieu": f"{_n(dp['so_video'])} video: {_n(v['từ 95%']['so_video'])} gán gần đủ (từ 95%), "
                            f"{_n(mot_phan_v)} một phần, {_n(v['chưa có câu nào']['so_video'])} chưa có câu nào",
                 "danh_gia": f"video gán dở có {_n(v['50–94%']['kho'] + v['dưới 50%']['kho'])} câu trong kho, mới "
                             f"gán {_n(v['50–94%']['da_gan'] + v['dưới 50%']['da_gan'])}: mỗi video nằm trọn trong một "
                             "lô, nên gán dở là do lô gán chưa hết video đó hay bước làm sạch bỏ dòng"
                             if mot_phan_v else "mỗi video hoặc đã gán đủ, hoặc chưa gán"})
    tm = dp["tom_may"]
    hang.append({"mat": "Độ phủ theo máy",
                 "so_lieu": f"{tm['so_may']} máy: {tm['do_phu']['chưa có câu nào']} chưa có câu nào, "
                            f"{tm['do_phu']['dưới 10%']} phủ dưới 10%, {tm['do_phu']['từ 50%']} phủ từ 50%",
                 "danh_gia": f"câu D đã gán: {tm['cau_D']['từ 1.000']} máy từ 1.000 câu, "
                             f"{tm['cau_D']['300–999']} máy 300–999, {tm['cau_D']['100–299']} máy 100–299, "
                             f"{tm['cau_D']['1–99'] + tm['cau_D']['0']} máy dưới 100"})
    for k, ten, _ in NHOM[1:]:
        xet = [d for d in dp["nhom"][k]["dong"] if d["danh_gia"] not in ("", "nhóm nhỏ, không xét")]
        thap = min(xet, key=lambda d: (d["do_phu"], d["nhom"]), default=None)
        cao = max(xet, key=lambda d: (d["do_phu"], d["nhom"]), default=None)
        hang.append({"mat": f"Đại diện theo {ten[0].lower() + ten[1:]}",
                     "so_lieu": "" if thap is None else f"độ phủ thấp nhất: {thap['nhom']} {_pt(thap['do_phu'])}%; "
                                                        f"cao nhất: {cao['nhom']} {_pt(cao['do_phu'])}%",
                     "danh_gia": _danh_gia_nhom(dp["nhom"][k]["dong"])})
    return hang


# ---- Viết báo cáo -----------------------------------------------------------------------------------------------
def _bang(cot: list[str], hang: list[list]) -> list[str]:
    """Một bảng markdown: dòng tiêu đề, dòng kẻ, các dòng dữ liệu, một dòng trống."""
    return ["| " + " | ".join(cot) + " |", "|" + "---|" * len(cot)] \
        + ["| " + " | ".join(str(o) for o in h) + " |" for h in hang] + [""]


def _o_test(d: dict) -> str:
    """Ô "chấm trên test": mức kèm sai số, vd "chấm được, sai số lớn (±0,11)"."""
    return d["test"] + ("" if d["sai_so_test"] is None else f" (±{_so(d['sai_so_test'], 2)})")


def _bang_chieu(k: str, c: dict) -> list[str]:
    """Bảng phân bố của một chiều (phần 2): một câu tóm tắt nền và độ lệch, rồi mỗi nhãn một dòng."""
    hang = [[ten_nhan(k, m), _n(d["so_cau"]), _pt(d["ti_le"]), d["train"], _so(d["du_kien_test"], 0), _o_test(d)]
            for m, d in c["nhan"].items()]
    l = c["lech"]
    return ([f"Nền: {_n(c['so_cau_nen'])} câu ({TEN_NEN[c['nen']][2:]}). Lệch: {l['muc']}"
             + ("" if l["gap"] is None else f", nhãn nhiều nhất gấp {_n(l['gap'])} lần nhãn ít nhất")
             + ("" if l["do_deu"] is None else f"; độ đều {_so(l['do_deu'], 2)}") + ".", ""]
            + _bang(["Nhãn", "Số câu", TEN_NEN[c["nen"]], "Đủ để train", "Dự kiến trong test", "Chấm trên test"],
                    hang))


def _bang_cap(c: dict) -> list[str]:
    """Bảng cặp phần × thái độ: mỗi phần một dòng, mỗi thái độ một cột, cột cuối là phần khen trong khen + chê."""
    hang = []
    for a in FL.DIM2_LABELS:
        o = [c["nhan"][f"{a}|{t}"] for t in FL.ATTITUDES]
        o_txt = [_n(d["so_cau"]) + ("" if d["train"] == "đủ" else f" ({d['train']})") for d in o]
        khen, che = o[0]["so_cau"], o[1]["so_cau"]
        hang.append([ten_nhan("phan", a)] + o_txt + [f"{_pt(khen / (khen + che))}%" if khen + che else "—"])
    return (["Mỗi ô là số câu D có cặp phần × thái độ đó. Chữ trong ngoặc là mức đủ để train khi dưới 1.000 câu. "
             "Cột cuối: trong số câu khen hay chê phần này, câu khen chiếm bao nhiêu (câu vừa khen vừa chê tính cả "
             "hai bên). Lệch ở cột này có thể là thật (người ta hay chê giá), không hẳn là lỗi nhãn.", ""]
            + _bang(["Phần"] + [TEN_NGAN["thai_do"][t] for t in FL.ATTITUDES] + ["Khen / (khen + chê)"], hang))


def viet_md(kq: dict) -> str:
    """Viết cả báo cáo markdown từ kq (cùng số với file json): cách đọc, phần 1 tổng, phần 2 từng chiều,
    phần 3 theo nguồn, phần 4 độ phủ."""
    v, tk, ln, dp = kq["vao"], kq["nhan"], kq["lech_nguon"], kq["do_phu"]
    L = ["# Phân bố nhãn, lệch nhãn và độ phủ của nhãn LLM (tập train và validation)", "",
         f"> Sinh bởi `python -m src.labeling.label_coverage` ({kq['phien_ban']}). "
         f"Nhãn: `{v['nhan']['file']}`, {_n(v['nhan']['so_dong'])} dòng, SHA-256 `{v['nhan']['sha256']}`. "
         f"Kho: `{v['kho']['file']}`, SHA-256 `{v['kho']['sha256']}`.", "",
         "> Nhãn LLM chưa đo trên nhãn người, nên mọi tỉ lệ nhãn ở đây là **số liệu minh họa**. Các ngưỡng là "
         "**đề xuất, chưa chốt** (đặc tả gán nhãn `docs/3-gan-nhan/dac-ta.md` mục 3).", "",
         "## Cách đọc", "",
         "- **Đủ để train** (theo số câu có nhãn): đủ từ 1.000; ít 300–999; rất ít 100–299; quá ít dưới 100.",
         f"- **Dự kiến trong test**: số câu có nhãn đó nếu tập test là {_n(CO_TEST)} câu lấy ngẫu nhiên theo video. "
         "Chấm tốt từ 100 câu; chấm được nhưng sai số lớn 30–99; dưới 30 thì không chấm riêng được nhãn đó, phải "
         "chọn thêm câu có nhãn này khi lập test. Số trong ngoặc là sai số (nửa khoảng tin cậy 95%) nếu điểm thật "
         f"của mô hình là {_so(DIEM_GIA_DINH, 1)}.",
         "- **Lệch** trong một chiều: nhãn nhiều nhất gấp mấy lần nhãn ít nhất. Dưới 3 lần khá cân bằng, 3–9 lần "
         "lệch vừa, từ 10 lần lệch nặng. Độ đều 1 là các nhãn bằng nhau, 0 là dồn hết vào một nhãn.",
         "- **Độ phủ**: phần trăm câu trong kho đã có nhãn. **Hệ số đại diện** = tỉ lệ nhóm trong nhãn chia tỉ lệ "
         "nhóm trong kho: dưới 0,8 là nhãn thiếu nhóm đó, trên 1,25 là thừa. Nhóm dưới 1% kho không xét.",
         "- Đếm theo câu: một câu nói pin hai lần chỉ tính một câu cho phần pin.", "",
         "## 1. Bảng đánh giá tổng", ""]
    L += _bang(["Mặt", "Số liệu", "Đánh giá"], [[h["mat"], h["so_lieu"], h["danh_gia"]] for h in kq["tong_ket"]])
    if tk["nhan_ngoai_bo"]:
        L += [f"Có nhãn ngoài bộ nhãn chốt: `{json.dumps(tk['nhan_ngoai_bo'], ensure_ascii=False)}`.", ""]
    L += ["## 2. Phân bố nhãn từng chiều", "",
          f"{_n(tk['so_cau'])} câu, trong đó {_n(tk['so_cau_D'])} câu D (nói về điện thoại). "
          f"{_n(tk['so_cau_may_hong'])} câu sai phần máy không tính ở chiều 6. "
          f"{_pt(tk['ti_le_nhieu_muc_dich'])}% số câu có từ hai mục đích trở lên.", ""]
    for i, (k, ten, _, _) in enumerate(CHIEU, 1):
        L += [f"### 2.{i} {ten}", ""]
        L += _bang_cap(tk["chieu"][k]) if k == "cap" else _bang_chieu(k, tk["chieu"][k])
    L += ["## 3. Lệch theo nguồn gán", "",
          "Mỗi ô là tỉ lệ của nguồn đó. ↑ ↓ là cao hơn hay thấp hơn mức chung từ 1,5 lần; ↑↑ ↓↓ từ 2 lần. Nguồn "
          f"dưới {NGUON_TOI_THIEU} câu không đánh dấu. Các lô chia theo video nên khác nhau một phần do nội dung; "
          "lệch lớn là chỗ cần xem lại prompt hay model, chưa phải bằng chứng nhãn sai. Ba dòng cuối là cờ chất "
          "lượng, không phải nhãn.", ""]
    cot = ["Chỉ số", "Chung"] + [f"{g['ten']} ({_n(g['so_cau'])})" for g in ln["nguon"]]
    L += _bang(cot, [[c["ten"] + (" — trên câu D" if c["chi_D"] else ""), f"{_pt(c['chung'])}%"]
                     + ["—" if o["ti_le"] is None else f"{_pt(o['ti_le'])}% {o['dau']}".strip()
                        for o in c["theo_nguon"].values()] for c in ln["chi_so"]])
    L += ["## 4. Độ phủ so với kho", "",
          f"Kho: {_n(dp['so_cau_kho'])} câu có chữ, {_n(dp['so_video'])} video. Đã gán: {_n(dp['so_cau_da_gan'])} câu "
          f"({_pt(dp['do_phu'])}%)." + (f" {_n(dp['khong_co_trong_kho'])} câu có nhãn mà không thấy trong kho."
                                        if dp["khong_co_trong_kho"] else ""), "",
          "### 4.1 Theo lô chia việc", ""]
    L += _bang(["Lô", "Câu trong kho", "Đã gán", "Độ phủ", "Nguồn gán"],
               [[d["nhom"], _n(d["kho"]), _n(d["da_gan"]), f"{_pt(d['do_phu'])}%",
                 ", ".join(f"{g['ten']} ({_n(g['so_cau'])})" for g in d["nguon"]) or "—"]
                for d in dp["nhom"]["lo"]["dong"]])
    L += ["### 4.2 Theo video", ""]
    L += _bang(["Độ phủ của video", "Số video", "Câu trong kho", "Đã gán"],
               [[k, _n(x["so_video"]), _n(x["kho"]), _n(x["da_gan"])] for k, x in dp["video"].items()])
    for i, (k, ten, _) in enumerate(NHOM[1:], 3):
        L += [f"### 4.{i} {ten}", ""]
        L += _bang(["Nhóm", "Câu trong kho", "% kho", "Đã gán", "% nhãn", "Độ phủ", "Hệ số đại diện", "Đánh giá"],
                   [[d["nhom"], _n(d["kho"]), _pt(d["ti_le_kho"]), _n(d["da_gan"]), _pt(d["ti_le_gan"]),
                     f"{_pt(d['do_phu'])}%", "—" if d["he_so"] is None else _so(d["he_so"], 2), d["danh_gia"]]
                    for d in dp["nhom"][k]["dong"]])
    tm = dp["tom_may"]
    L += [f"### 4.{len(NHOM) + 2} Theo máy của video", "",
          "Số máy theo độ phủ: " + "; ".join(f"{k}: {x}" for k, x in tm["do_phu"].items()) + ".",
          "Số máy theo số câu D đã gán: " + "; ".join(f"{k}: {x}" for k, x in tm["cau_D"].items()) + ".", ""]
    L += _bang(["Máy", "Hãng", "Ra mắt", "Câu trong kho", "Đã gán", "Độ phủ", "Câu D đã gán"],
               [[m["may"], m["hang"], m["ngay_ra_mat"] or "—", _n(m["kho"]), _n(m["da_gan"]),
                 f"{_pt(m['do_phu'])}%", _n(m["cau_D"])] for m in dp["may"]])
    return "\n".join(L)


# ---- Chạy -------------------------------------------------------------------------------------------------------
def _ten_tep(p: Path) -> str:
    """Đường dẫn tính từ gốc repo, để ghi vào báo cáo; file ngoài repo thì chỉ ghi tên file."""
    try:
        return p.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return p.name


def _ghi(p: Path, noi_dung: str) -> None:
    """Ghi ra file tạm rồi đổi tên, để chạy lỗi giữa chừng không để lại file dở."""
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        f.write(noi_dung)
    os.replace(tam, p)


def chay(nhan_p: Path = NHAN, kho_p: Path = KHO, chia_p: Path | None = CHIA, ra: Path | None = None,
         danh_muc: list[dict] | None = None) -> dict:
    """Chạy cả bước: đọc nhãn, đếm (phần 2), so nguồn (phần 3), đọc kho tính độ phủ (phần 4), tóm tắt (phần 1),
    rồi ghi phan_bo_do_phu.json và .md vào thư mục ra (mặc định: cạnh file nhãn).

    Ghi kèm SHA-256 của các file vào, để biết bảng tính trên bản dữ liệu nào. Không ghi giờ chạy, không dùng số
    ngẫu nhiên, nên chạy lại trên cùng dữ liệu ra đúng từng byte. danh_muc chỉ truyền khi test (dùng danh mục tự soạn)."""
    ra = ra or nhan_p.parent
    ds = doc_nhan(nhan_p)
    nhan = [nhan_cua(x) for x in ds]
    may = may_theo_ma(danh_muc_may() if danh_muc is None else danh_muc)
    tk = thong_ke_nhan(ds, nhan)
    ln = lech_nguon(ds, nhan)
    dp = do_phu(doc_kho(kho_p), ds, doc_chia(chia_p), may)
    kq = {"phien_ban": PHIEN_BAN,
          "vao": {"nhan": {"file": _ten_tep(nhan_p), "sha256": sha256(nhan_p), "so_dong": len(ds),
                           "phien_ban_lam_sach": dict(Counter(x.get("phien_ban_lam_sach") or "" for x in ds))},
                  "kho": {"file": _ten_tep(kho_p), "sha256": sha256(kho_p)},
                  "chia": None if chia_p is None or not chia_p.exists() else
                  {"file": _ten_tep(chia_p), "sha256": sha256(chia_p)}},
          "nguong": {"co_test": CO_TEST, "diem_gia_dinh": DIEM_GIA_DINH, "train": NGUONG_TRAIN,
                     "test": NGUONG_TEST, "lech": NGUONG_LECH, "dai_dien": DAI_DIEN, "lech_nguon": LECH_NGUON,
                     "nguon_toi_thieu": NGUON_TOI_THIEU, "so_cau_toi_thieu": SO_CAU_TOI_THIEU},
          "tong_ket": tong_ket(tk, ln, dp), "nhan": tk, "lech_nguon": ln, "do_phu": dp}
    ra.mkdir(parents=True, exist_ok=True)
    _ghi(ra / f"{TEN_RA}.json", json.dumps(kq, ensure_ascii=False, indent=1) + "\n")
    _ghi(ra / f"{TEN_RA}.md", viet_md(kq))
    return kq


def main(argv: list[str] | None = None) -> int:
    """Lệnh dòng lệnh: python -m src.labeling.label_coverage [--nhan …] [--kho …] [--chia …] [--ra …]."""
    p = argparse.ArgumentParser(description="Phân bố nhãn, lệch nhãn và độ phủ của nhãn LLM đã làm sạch "
                                            "(docs/3-gan-nhan/dac-ta.md mục 3)")
    p.add_argument("--nhan", type=Path, default=NHAN, help="nhan_sach.jsonl của bước làm sạch")
    p.add_argument("--kho", type=Path, default=KHO, help="file tiền xử lý (toàn bộ bình luận)")
    p.add_argument("--chia", type=Path, default=CHIA, help="chia_viec.json của phiếu toàn bộ (không có thì bỏ qua)")
    p.add_argument("--ra", type=Path, default=None, help="thư mục ghi (mặc định: cạnh file nhãn)")
    a = p.parse_args(argv)
    for tep in (a.nhan, a.kho):
        if not tep.exists():
            print(f"Không thấy {tep}", file=sys.stderr)
            return 2
    kq = chay(a.nhan, a.kho, a.chia, a.ra)
    dp = kq["do_phu"]
    print(f"{dp['so_cau_da_gan']:,} câu có nhãn / {dp['so_cau_kho']:,} câu trong kho → "
          f"{(a.ra or a.nhan.parent) / (TEN_RA + '.md')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
