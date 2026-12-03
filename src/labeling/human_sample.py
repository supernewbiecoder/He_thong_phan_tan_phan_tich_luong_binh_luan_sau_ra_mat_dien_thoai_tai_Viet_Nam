"""Mục đích: Lấy mẫu người gán theo tầng từ video test (khoảng 1.000 câu) và đợt hiệu chỉnh 50 câu từ video không phải test, chia mỗi câu test cho hai người, xuất phiếu trống (docs/3-gan-nhan/dac-ta.md mục 4, 5, 10); cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo, sau python -m src.models.split:
    python -m src.labeling.human_sample                 # 11 người, mã n01…n11
    python -m src.labeling.human_sample --nguoi a,b,c   # mã người gán tự đặt (không dùng tên thật)
    python -m src.labeling.human_sample --ghi-de        # chỉ khi chấp nhận mất phần đã điền

Đầu ra (ngoài git):
    data/labels/mau_gop.jsonl, hieu_chinh_50.jsonl     câu được chọn: tầng, N_h, n_h, trọng số, ai gán, cờ luật, nguồn LLM
    data/labels/mau_gop.manifest.json                 seed, SHA-256 các file vào, bảng tầng, số dòng mỗi phiếu
    data/labels/phieu/mau_gop_<người>.csv|.xlsx       phiếu trống của từng người; mỗi câu test có đúng hai người
    data/labels/phieu/hieu_chinh_50.csv|.xlsx         50 câu cả nhóm cùng gán
    data/labels/phieu/danh_sach_nhan.csv, danh_muc_may.csv
Phiếu không có tầng, trọng số, cờ của luật hay nhãn LLM. Số thứ tự và thứ tự dòng đã trộn, nên không lộ tầng.
Không dùng giờ chạy: chạy lại trên cùng dữ liệu ra cùng mẫu.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from src.models.split import PHU_TOI_THIEU, SPLIT_VERSION
from src.models.split import RA as SPLIT

from . import final_labels as FL
from .check_sheet import da_dien, doc_tep
from .sample import GOC, _ghi_csv, _sha256
from .sheet import COT_PHIEU, DANH_MUC, RA, VAO, danh_muc_may, danh_sach_nhan, dong_phieu, ghi_xlsx

NHAN = RA / "llm" / "lam_sach" / "nhan_sach.jsonl"
MAU_VERSION = "mau-gop-1.0"
SEED = 20261203
CAP_VIDEO = 15            # mỗi video góp tối đa 15 câu vào mẫu test (đặc tả mục 4)
CAP_HIEU_CHINH = 2        # đợt hiệu chỉnh: tối đa 2 câu mỗi video, để 50 câu trải trên nhiều video
SO_HIEU_CHINH = 50
HIEU_CHINH_MOI_TANG = 2   # đợt hiệu chỉnh: mỗi tầng ít nhất 2 câu nếu tầng có
SO_KHIA_CANH = 45         # số câu định lấy của mỗi tầng khía cạnh
# Tầng xét từ trên xuống: câu rơi vào tầng đầu tiên có điều kiện đúng. (mã, câu nào, số định lấy)
TANG_TRUOC = (("t01", "luật gắn cờ spam", 60),
              ("t02", "luật gắn cờ không phải tiếng Việt", 40),
              ("t03", "LLM nói quảng cáo hay không phải tiếng Việt, luật bỏ sót", 40),
              ("t04", "LLM nói báo lỗi", 40),
              ("t05", "LLM nói minigame", 40))
TANG_KHIA_CANH = tuple((f"t{6 + i:02d}", a) for i, a in enumerate(FL.DIM2_LABELS))   # t06 pin_sac … t19 khac
TANG_SAU = (("t20", "LLM nói không liên quan", 40),
            ("t21", "LLM nói người bình luận", 40),
            ("t22", "LLM nói không về điện thoại, còn lại", 60),
            ("t23", "không có nhãn LLM sạch", 20))
SO_LAY = {t: n for t, _, n in TANG_TRUOC + TANG_SAU} | {t: SO_KHIA_CANH for t, _ in TANG_KHIA_CANH}
MO_TA = {t: m for t, m, _ in TANG_TRUOC + TANG_SAU} | {t: f"khía cạnh hiếm nhất là {a}" for t, a in TANG_KHIA_CANH}
MA_KHIA_CANH = {a: t for t, a in TANG_KHIA_CANH}
NGUOI = tuple(f"n{i:02d}" for i in range(1, 12))


class LoiMau(ValueError):
    """Không lấy mẫu được, hoặc sẽ ghi đè phiếu đã có người điền."""


def _ten(p: Path) -> str:
    try:
        return p.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return p.name


# ---- Đọc -----------------------------------------------------------------------------------------------------------
def doc_split(p: Path) -> tuple[set[str], set[str], dict]:
    """Trả (video test, video phần học, thông tin file). Chỉ nhận split.json bản SPLIT_VERSION."""
    if not p.exists():
        raise LoiMau(f"Không thấy {p}. Chạy trước: python -m src.models.split")
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("split_version") != SPLIT_VERSION:
        raise LoiMau(f"{p} là bản {d.get('split_version')}, cần {SPLIT_VERSION}: chạy python -m src.models.split --ghi-de")
    hoc = {v for ds in d["phan_hoc"].values() for v in ds}
    return set(d["test_video_ids"]), hoc, {"file": _ten(p), "sha256": _sha256(p), "split_version": SPLIT_VERSION}


def doc_nhan(p: Path, video: set[str]) -> dict[str, dict]:
    """Nhãn LLM sạch của các câu thuộc tập video cho trước, chỉ giữ phần cần để xếp tầng: {mã câu: {...}}."""
    ra = {}
    with open(p, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            x = json.loads(d)
            if x["video_id"] not in video:
                continue
            ra[x["comment_id"]] = {
                "video_id": x["video_id"], "lien_quan": x["lien_quan"], "tieng_viet": bool(x.get("tieng_viet")),
                "phan": sorted({q["aspect"] for q in x.get("noi_ve") or ()} & set(FL.DIM2_LABELS)),
                "muc_dich": sorted(set(x.get("muc_dich") or ())), "nguon": x.get("nguon") or "?"}
    return ra


def doc_khung(p: Path, video: set[str]) -> tuple[dict[str, list[dict]], Counter]:
    """Lượt đọc 1 file tiền xử lý: câu có chữ của các video cho trước, chỉ giữ mã câu, mã video và cờ của luật;
    kèm số câu có chữ của mọi video."""
    theo_video: dict[str, list[dict]] = defaultdict(list)
    so_cau: Counter = Counter()
    with open(p, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            r = json.loads(d)
            if not (r.get("text_clean") or "").strip():
                continue
            v = r["video_id"]
            so_cau[v] += 1
            if v in video:
                theo_video[v].append({"comment_id": r["comment_id"], "video_id": v, "is_spam": bool(r.get("is_spam")),
                                      "is_vietnamese": r.get("is_vietnamese") is not False,
                                      "spam_reasons": list(r.get("spam_reasons") or [])})
    return dict(theo_video), so_cau


def doc_chu(p: Path, cid: set[str]) -> dict[str, dict]:
    """Lượt đọc 2: chữ bình luận, bình luận cha và máy của video, chỉ cho các câu đã chọn."""
    ra = {}
    with open(p, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            r = json.loads(d)
            if r["comment_id"] in cid:
                ra[r["comment_id"]] = {k: r.get(k) for k in ("model", "parent_id", "parent_text", "text_clean")}
    return ra


# ---- Xếp tầng, bốc mẫu, chia người ------------------------------------------------------------------------------------
def tang_cua(r: dict, n: dict | None, hiem) -> str:
    """Tầng của một câu. r: cờ của luật; n: nhãn LLM sạch (None nếu không có); hiem(a): khóa sắp xếp, nhỏ là hiếm."""
    if r["is_spam"]:
        return "t01"
    if not r["is_vietnamese"]:
        return "t02"
    if n is None:
        return "t23"
    if "quang_cao" in n["muc_dich"] or not n["tieng_viet"]:
        return "t03"
    if "bao_loi" in n["muc_dich"]:
        return "t04"
    if "minigame" in n["muc_dich"]:
        return "t05"
    if n["lien_quan"] == "dien_thoai" and n["phan"]:
        return MA_KHIA_CANH[min(n["phan"], key=hiem)]
    if n["lien_quan"] == "khong_lien_quan":
        return "t20"
    if n["lien_quan"] == "nguoi_binh_luan":
        return "t21"
    return "t22"


def xep_tang(khung: list[dict], nhan: dict[str, dict]) -> tuple[dict[str, list[dict]], list[str]]:
    """Xếp mỗi câu vào đúng một tầng. "Hiếm nhất" đếm theo số câu LLM gán khía cạnh đó trong chính khung này.

    Trả (câu theo tầng, thứ tự bốc): tầng 1–5, rồi các tầng khía cạnh từ hiếm tới phổ biến, rồi tầng 20–23. Bốc tầng hiếm
    trước để giới hạn câu mỗi video không lấy mất chỗ của tầng hiếm."""
    dem = Counter(a for r in khung if (n := nhan.get(r["comment_id"])) for a in n["phan"])

    def hiem(a: str) -> tuple[int, str]:
        return (dem[a], a)

    tang: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(khung, key=lambda x: x["comment_id"]):     # thứ tự cố định, không phụ thuộc thứ tự file
        tang[tang_cua(r, nhan.get(r["comment_id"]), hiem)].append(r)
    thu_tu = ([t for t, _, _ in TANG_TRUOC] + [MA_KHIA_CANH[a] for a in sorted(FL.DIM2_LABELS, key=hiem)]
              + [t for t, _, _ in TANG_SAU])
    return dict(tang), thu_tu


def boc(tang: dict[str, list[dict]], thu_tu: list[str], so_lay: dict[str, int], seed: int, ten: str,
        cap: int) -> list[dict]:
    """Bốc ngẫu nhiên đơn trong từng tầng theo thứ tự cho trước; tầng ít hơn số định lấy thì lấy hết. Bỏ qua câu của
    video đã góp đủ `cap` câu. Mỗi câu chọn mang N_h (số câu của tầng), n_h (số câu lấy được), trọng số N_h / n_h."""
    moi_video: Counter = Counter()
    mau = []
    for t in thu_tu:
        ds = list(tang.get(t, ()))
        if not ds or not so_lay.get(t):
            continue
        random.Random(f"{seed}|{ten}|{t}").shuffle(ds)
        chon = []
        for r in ds:
            if len(chon) >= so_lay[t]:
                break
            if moi_video[r["video_id"]] >= cap:
                continue
            moi_video[r["video_id"]] += 1
            chon.append(r)
        mau += [{**r, "tang": t, "N_h": len(ds), "n_h": len(chon), "trong_so": round(len(ds) / len(chon), 6)}
                for r in chon]
    return mau


def so_lay_hieu_chinh(co: dict[str, int], thu_tu: list[str], tong: int = SO_HIEU_CHINH,
                      moi_tang: int = HIEU_CHINH_MOI_TANG) -> dict[str, int]:
    """Số câu lấy của từng tầng cho đợt hiệu chỉnh: mỗi tầng có câu được ít nhất moi_tang câu (đi lần lượt theo thu_tu,
    hết chỗ thì dừng), phần còn lại chia lần lượt cho các tầng đông nhất."""
    q = dict.fromkeys(thu_tu, 0)
    con = tong
    for _ in range(moi_tang):
        for t in thu_tu:
            if con and q[t] < co.get(t, 0):
                q[t] += 1
                con -= 1
    while con:
        them = [t for t in sorted(thu_tu, key=lambda t: (-co.get(t, 0), t)) if q[t] < co.get(t, 0)]
        if not them:
            break
        for t in them:
            if not con:
                break
            q[t] += 1
            con -= 1
    return q


def chia_nguoi(mau: list[dict], nguoi: list[str], seed: int) -> None:
    """Mỗi câu hai người khác nhau: đi theo số thứ tự, giao câu cho hai người đang ít câu nhất, hòa thì bốc thăm.
    Ghi vào r["nguoi_gan"] (danh sách hai mã, xếp theo chữ)."""
    if len(nguoi) < 2:
        raise LoiMau("cần ít nhất 2 người gán để mỗi câu có hai người")
    rng = random.Random(f"{seed}|nguoi")
    tai = Counter(dict.fromkeys(nguoi, 0))
    for r in sorted(mau, key=lambda x: x["stt"]):
        chon = sorted(nguoi, key=lambda n: (tai[n], rng.random()))[:2]
        r["nguoi_gan"] = sorted(chon)
        tai.update(chon)


# ---- Ghi -------------------------------------------------------------------------------------------------------------
COT_MAU = ("stt", "comment_id", "video_id", "model", "tang", "N_h", "n_h", "trong_so", "nguoi_gan", "is_spam",
           "is_vietnamese", "spam_reasons", "nguon_llm")


def _ghi_jsonl(p: Path, dong: list[dict]) -> None:
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8") as f:
        for r in dong:
            f.write(json.dumps({k: r.get(k) for k in COT_MAU}, ensure_ascii=False) + "\n")
    os.replace(tam, p)


def phieu_da_dien(phieu: Path) -> list[str]:
    """Các phiếu mẫu gộp hay hiệu chỉnh đã có người điền ít nhất một dòng."""
    if not phieu.exists():
        return []
    tep = sorted(p for p in phieu.iterdir() if p.suffix.lower() in (".csv", ".xlsx")
                 and p.stem.startswith(("mau_gop_", "hieu_chinh")))
    return [p.name for p in tep if any(da_dien(d) for d in doc_tep(p))]


def _bang_tang(tang: dict[str, list[dict]], thu_tu: list[str], so_lay: dict[str, int], mau: list[dict]) -> list[dict]:
    n_h = Counter(r["tang"] for r in mau)
    return [{"tang": t, "mo_ta": MO_TA[t], "N_h": len(tang.get(t, ())), "dinh_lay": so_lay.get(t, 0), "n_h": n_h[t]}
            for t in sorted(thu_tu)]


def chay(split: Path = SPLIT, nhan: Path = NHAN, kho: Path = VAO, ra: Path = RA, nguoi: list[str] | tuple = NGUOI,
         ghi_de: bool = False, danh_muc: Path = DANH_MUC, seed: int = SEED) -> dict:
    nguoi = list(nguoi)
    if len(set(nguoi)) != len(nguoi):
        raise LoiMau("mã người gán bị trùng")
    if len(nguoi) < 2:
        raise LoiMau("cần ít nhất 2 người gán")
    phieu = ra / "phieu"
    da = phieu_da_dien(phieu)
    if da and not ghi_de:
        raise LoiMau(f"Phiếu đã có người điền: {da}. Không ghi file nào. Thêm --ghi-de nếu thật sự muốn lấy mẫu lại "
                     "(phần đã điền sẽ mất).")
    test, hoc, nguon_split = doc_split(split)
    nhan_cau = doc_nhan(nhan, test | hoc)
    theo_video, so_cau = doc_khung(kho, test | hoc)

    khung = [r for v in sorted(test) for r in theo_video.get(v, ())]
    if not khung:
        raise LoiMau("các video test không có câu nào có chữ trong file tiền xử lý")
    tang, thu_tu = xep_tang(khung, nhan_cau)
    mau = boc(tang, thu_tu, SO_LAY, seed, "test", CAP_VIDEO)

    gan = Counter(x["video_id"] for x in nhan_cau.values())
    du_hc = sorted(v for v in hoc if so_cau.get(v) and gan[v] >= PHU_TOI_THIEU * so_cau[v])
    khung_hc = [r for v in du_hc for r in theo_video.get(v, ())]
    tang_hc, thu_tu_hc = xep_tang(khung_hc, nhan_cau)
    so_hc = so_lay_hieu_chinh({t: len(tang_hc.get(t, ())) for t in thu_tu_hc}, thu_tu_hc)
    hc = boc(tang_hc, thu_tu_hc, so_hc, seed, "hieu_chinh", CAP_HIEU_CHINH)

    rng = random.Random(f"{seed}|stt")                # trộn để số thứ tự và thứ tự dòng không lộ tầng
    rng.shuffle(hc)
    rng.shuffle(mau)
    for i, r in enumerate(hc + mau, start=1):
        r["stt"] = i
        r["nguon_llm"] = nhan_cau.get(r["comment_id"], {}).get("nguon")
    chia_nguoi(mau, nguoi, seed)
    for r in hc:
        r["nguoi_gan"] = ["ca_nhom"]
    chu = doc_chu(kho, {r["comment_id"] for r in hc + mau})
    for r in hc + mau:
        r.update(chu[r["comment_id"]])

    ra.mkdir(parents=True, exist_ok=True)
    _ghi_jsonl(ra / "mau_gop.jsonl", mau)
    _ghi_jsonl(ra / "hieu_chinh_50.jsonl", hc)
    phieu.mkdir(parents=True, exist_ok=True)
    for p in list(phieu.iterdir()):                    # bỏ phiếu cũ (đã kiểm: chưa ai điền, hoặc có --ghi-de)
        if p.suffix.lower() in (".csv", ".xlsx") and (p.stem.startswith("mau_gop_") or p.stem == "hieu_chinh_50"):
            p.unlink()
    nhan_ds, may = danh_sach_nhan(), danh_muc_may(danh_muc)
    so_dong = {}
    dong_hc = [dong_phieu(r) for r in hc]
    _ghi_csv(phieu / "hieu_chinh_50.csv", COT_PHIEU, dong_hc)
    ghi_xlsx(phieu / "hieu_chinh_50.xlsx", dong_hc, nhan_ds, may)
    so_dong["hieu_chinh_50"] = len(dong_hc)
    for n in nguoi:
        dong = []
        for r in sorted(mau, key=lambda x: x["stt"]):
            if n in r["nguoi_gan"]:
                d = dong_phieu(r)
                d["nguoi_gan"] = n
                dong.append(d)
        _ghi_csv(phieu / f"mau_gop_{n}.csv", COT_PHIEU, dong)
        ghi_xlsx(phieu / f"mau_gop_{n}.xlsx", dong, nhan_ds, may)
        so_dong[f"mau_gop_{n}"] = len(dong)
    _ghi_csv(phieu / "danh_sach_nhan.csv", ("cot", "viet_tat", "nhan", "y_nghia"), nhan_ds)
    _ghi_csv(phieu / "danh_muc_may.csv", ("ma_may", "ten", "ngay_ra_mat"), may)

    manifest = {
        "mau_version": MAU_VERSION, "seed": seed, "cap_video": CAP_VIDEO, "cap_hieu_chinh": CAP_HIEU_CHINH,
        "nguon": {"split": nguon_split, "nhan": {"file": _ten(nhan), "sha256": _sha256(nhan)},
                  "kho": {"file": _ten(kho), "sha256": _sha256(kho)}},
        "mau_gop": {"so_cau": len(mau), "so_video": len({r["video_id"] for r in mau}), "so_video_test": len(test),
                    "so_cau_khung": len(khung), "tang": _bang_tang(tang, thu_tu, SO_LAY, mau),
                    "nguon_llm": dict(sorted(Counter(r["nguon_llm"] or "không có nhãn" for r in mau).items()))},
        "hieu_chinh": {"so_cau": len(hc), "so_video": len({r["video_id"] for r in hc}), "so_cau_khung": len(khung_hc),
                       "tang": _bang_tang(tang_hc, thu_tu_hc, so_hc, hc)},
        "nguoi_gan": nguoi, "so_dong_moi_phieu": so_dong,
        "bo_nhan": "docs/3-gan-nhan/dac-ta-bo-nhan.md mục 8 (chốt 26/11)",
    }
    tam = ra / "mau_gop.manifest.json.tam"
    tam.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tam, ra / "mau_gop.manifest.json")
    return manifest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Lấy mẫu người gán theo tầng, đợt hiệu chỉnh 50 câu, xuất phiếu trống")
    p.add_argument("--split", type=Path, default=SPLIT, help="split.json bản 2 (python -m src.models.split)")
    p.add_argument("--nhan", type=Path, default=NHAN, help="nhãn LLM sạch (mặc định nhan_sach.jsonl)")
    p.add_argument("--kho", type=Path, default=VAO, help="file tiền xử lý (mặc định data/processed/comments.jsonl)")
    p.add_argument("--ra", type=Path, default=RA, help="thư mục ra (mặc định data/labels)")
    p.add_argument("--nguoi", default="", help="mã người gán, cách nhau bằng dấu phẩy (mặc định n01…n11)")
    p.add_argument("--ghi-de", action="store_true", help="lấy mẫu lại dù phiếu đã có người điền")
    a = p.parse_args(argv)
    nguoi = [x.strip() for x in a.nguoi.split(",") if x.strip()] or list(NGUOI)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        man = chay(a.split, a.nhan, a.kho, a.ra, nguoi, a.ghi_de)
    except (LoiMau, FileNotFoundError) as loi:
        print(f"Không lấy mẫu được: {loi}", file=sys.stderr)
        return 2
    m, h = man["mau_gop"], man["hieu_chinh"]
    print(f"mẫu gộp: {m['so_cau']} câu từ {m['so_video']} video (khung {m['so_cau_khung']:,} câu của "
          f"{m['so_video_test']} video test); hiệu chỉnh: {h['so_cau']} câu từ {h['so_video']} video\n"
          f"phiếu: {json.dumps(man['so_dong_moi_phieu'], ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
