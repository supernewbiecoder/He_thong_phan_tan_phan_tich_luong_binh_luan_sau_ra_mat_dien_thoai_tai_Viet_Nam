"""Mục đích: Chọn video test trong phần dữ liệu đã có nhãn LLM và chia phần còn lại thành 5 phần theo video (Công việc 7), ghi data/labels/split.json theo docs/4-mo-hinh/dac-ta.md mục 5 "Cách chia video"; cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo, sau bước làm sạch nhãn LLM (python -m src.labeling.clean_llm):
    python -m src.models.split                      # lần đầu: chọn video test và chia 5 phần
                                                    # lần sau: giữ video test, giữ phần của video cũ, xếp thêm video mới
    python -m src.models.split --ghi-de             # thay split.json bản cũ (split-1.x); bản cũ cất vào data/labels/ban_cu/
    python -m src.models.split --chon-lai --ghi-de  # chọn lại video test từ đầu: làm hỏng tập test đã lấy mẫu

Ba bước:
1. Video làm test được: nhãn LLM sạch phủ từ 95% số câu có chữ của video, để lúc lấy mẫu người gán câu nào cũng
   có nhãn LLM mà xếp tầng.
2. Chọn video test: chia các video đó thành ô theo (đời máy, nguồn gán chính của video). Mỗi ô có một tỉ lệ chọn riêng,
   tính bằng co giãn lặp sao cho câu của video test chiếm khoảng 20% câu của các video làm test được, cơ cấu đời máy
   giống cả kho, và mỗi nguồn gán lớn chiếm ít nhất 8%. Trong ô, xếp video từ nhiều câu tới ít rồi lấy cách quãng
   với điểm đầu ngẫu nhiên, nên mỗi video có đúng xác suất bằng tỉ lệ của ô.
3. Chia 5 phần mọi video có nhãn LLM sạch, trừ video test. Video có nhãn hiếm xếp trước, vào phần đang ít nhãn đó nhất;
   video còn lại xếp từ nhiều câu tới ít, vào phần đang ít câu nhất.

File ra chỉ có mã video và số đếm, không có chữ bình luận, và không ghi giờ chạy: chạy lại trên cùng dữ liệu ra file
giống hệt từng byte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from src.labeling.label_coverage import may_theo_ma, nhom_doi_may
from src.labeling.sample import _sha256
from src.labeling.sheet import VAO as KHO
from src.labeling.sheet import danh_muc_may

GOC = Path(__file__).resolve().parents[2]
NHAN = GOC / "data" / "labels" / "llm" / "lam_sach" / "nhan_sach.jsonl"
RA = GOC / "data" / "labels" / "split.json"
SPLIT_VERSION = "split-2.0"
SEED = 20261203
PHU_TOI_THIEU = 0.95      # video làm test được: nhãn LLM sạch phủ từ 95% số câu có chữ
TY_LE_TEST = 0.20         # câu của video test ≈ 20% câu của các video làm test được
SO_PHAN = 5               # số phần của phần học (chạy 5 vòng)
NGUON_LON = 2000          # nguồn có từ 2.000 câu trong các video làm test được mới tính là nguồn lớn
NGUON_TOI_THIEU = 0.08    # mỗi nguồn lớn chiếm ít nhất 8% câu của video test (≈ 80 câu trong mẫu 1.000 câu)
SO_VONG = 200             # số vòng co giãn khi tính tỉ lệ chọn của từng ô
NHAN_HIEM = ("bao_hanh_sua_chua", "khac", "quang_cao", "bao_loi", "khong_lien_quan", "minigame")  # cân giữa các phần
NGOAI = "ngoài danh mục"


class LoiChia(ValueError):
    """Không chia được, hoặc không được phép ghi đè."""


def _ten(p: Path) -> str:
    try:
        return p.resolve().relative_to(GOC).as_posix()
    except ValueError:
        return p.name


# ---- Đọc -----------------------------------------------------------------------------------------------------------
def nhan_hiem_cua(x: dict) -> set[str]:
    """Các nhãn hiếm (NHAN_HIEM) mà một câu có theo nhãn LLM sạch, vd {"bao_hanh_sua_chua", "bao_loi"}."""
    co = set(x.get("muc_dich") or ()) & {"quang_cao", "bao_loi", "minigame"}
    co |= {p["aspect"] for p in x.get("noi_ve") or ()} & {"bao_hanh_sua_chua", "khac"}
    if x.get("lien_quan") == "khong_lien_quan":
        co.add("khong_lien_quan")
    return co


def doc_nhan(p: Path) -> tuple[dict[str, dict], dict]:
    """Đọc nhan_sach.jsonl (đầu ra của clean_llm), gom theo video.

    Trả ({mã video: {"so_cau": số câu có nhãn, "nguon": Counter nguồn gán, "hiem": Counter nhãn hiếm}}, thông tin file)."""
    video: dict[str, dict] = {}
    so_dong = 0
    with open(p, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            so_dong += 1
            x = json.loads(d)
            v = video.setdefault(x["video_id"], {"so_cau": 0, "nguon": Counter(), "hiem": Counter()})
            v["so_cau"] += 1
            v["nguon"][x.get("nguon") or "?"] += 1
            v["hiem"].update(nhan_hiem_cua(x))
    return video, {"file": _ten(p), "sha256": _sha256(p), "so_dong": so_dong}


def doc_kho(p: Path) -> tuple[dict[str, int], dict[str, str], dict]:
    """Đọc file tiền xử lý từng dòng: số câu có chữ (text_clean khác rỗng) và máy (trường model) của từng video.

    Máy của video lấy giá trị gặp nhiều nhất; hòa thì theo thứ tự chữ."""
    so_cau: Counter = Counter()
    may: dict[str, Counter] = defaultdict(Counter)
    with open(p, encoding="utf-8") as f:
        for d in f:
            if not d.strip():
                continue
            r = json.loads(d)
            if not (r.get("text_clean") or "").strip():
                continue
            so_cau[r["video_id"]] += 1
            may[r["video_id"]][r.get("model") or ""] += 1
    may_video = {v: min(c.items(), key=lambda x: (-x[1], x[0]))[0] for v, c in may.items()}
    return dict(so_cau), may_video, {"file": _ten(p), "sha256": _sha256(p), "so_cau_co_chu": sum(so_cau.values())}


def doi_may_video(may_video: dict[str, str], danh_muc: list[dict]) -> dict[str, str]:
    """Đời máy của từng video theo năm ra mắt (cùng nhóm với bảng độ phủ); máy không có trong danh mục, kể cả video
    so sánh nhiều máy như "ip15prm|s24u", thì là "ngoài danh mục"."""
    bang = may_theo_ma(danh_muc)
    ra = {}
    for v, m in may_video.items():
        t = bang.get(m) or bang.get(m.lower())
        ra[v] = nhom_doi_may(t["ngay_ra_mat"]) if t else NGOAI
    return ra


def nguon_chinh(c: Counter) -> str:
    """Nguồn gán nhiều câu nhất của video; hòa thì theo thứ tự chữ."""
    return min(c.items(), key=lambda x: (-x[1], x[0]))[0]


# ---- Bước 2: chọn video test -----------------------------------------------------------------------------------
def ti_le_chon(o: dict[tuple[str, str], int], muc_doi: dict[str, float], ty_le: float = TY_LE_TEST,
               nguon_lon: int = NGUON_LON, nguon_toi_thieu: float = NGUON_TOI_THIEU,
               so_vong: int = SO_VONG) -> dict[tuple[str, str], float]:
    """Tỉ lệ chọn của từng ô (đời máy, nguồn), từ 0 tới 1.

    o: số câu của mỗi ô. muc_doi: tỉ lệ câu từng đời máy trong cả kho. Mục tiêu:
    - tổng số câu chọn = ty_le × tổng số câu;
    - theo đời máy: chia tổng đó theo muc_doi (chỉ trên các đời có trong o);
    - theo nguồn: nguồn lớn (từ nguon_lon câu) mà chiếm dưới nguon_toi_thieu thì nâng lên đúng nguon_toi_thieu;
      các nguồn khác chia phần còn lại theo số câu sẵn có.
    Cách tính: bắt đầu từ cùng một tỉ lệ cho mọi ô, rồi lặp: co giãn các ô cho khớp tổng từng đời máy, co giãn cho khớp
    tổng từng nguồn, không cho ô nào vượt số câu nó có (co giãn lặp, tiếng Anh là raking). Hai mục tiêu không khớp
    được hết thì kết quả là gần đúng; số đạt thật ghi trong split.json."""
    N = sum(o.values())
    if N == 0:
        raise LoiChia("không có video nào làm test được")
    T = ty_le * N
    cac_doi = sorted({e for e, _ in o})
    cac_nguon = sorted({s for _, s in o})
    w = {e: muc_doi.get(e, 0.0) for e in cac_doi}
    if not sum(w.values()):
        w = {e: sum(n for (e2, _), n in o.items() if e2 == e) for e in cac_doi}
    A = {e: T * w[e] / sum(w.values()) for e in cac_doi}
    N_s = {s: sum(n for (_, s2), n in o.items() if s2 == s) for s in cac_nguon}
    nang = {s for s in cac_nguon if N_s[s] >= nguon_lon and N_s[s] / N < nguon_toi_thieu}
    phan_nang = nguon_toi_thieu * len(nang)
    if phan_nang >= 1:
        raise LoiChia("tỉ lệ tối thiểu mỗi nguồn quá lớn so với số nguồn cần nâng")
    con = sum(N_s[s] for s in cac_nguon if s not in nang) or 1
    B = {s: T * (nguon_toi_thieu if s in nang else (1 - phan_nang) * N_s[s] / con) for s in cac_nguon}
    t = {c: n * T / N for c, n in o.items()}
    for _ in range(so_vong):
        for nhom, muc, vi_tri in ((cac_doi, A, 0), (cac_nguon, B, 1)):
            hien = defaultdict(float)
            for c, v in t.items():
                hien[c[vi_tri]] += v
            for c in t:
                if hien[c[vi_tri]] > 0:
                    t[c] *= muc[c[vi_tri]] / hien[c[vi_tri]]
        t = {c: min(v, o[c]) for c, v in t.items()}
    return {c: (t[c] / o[c] if o[c] else 0.0) for c in o}


def chon_trong_o(video: list[str], so_cau: dict[str, int], p: float, seed: int, o: tuple[str, str]) -> list[str]:
    """Lấy cách quãng trong một ô: xếp video từ nhiều câu tới ít, rồi đi dọc danh sách, cộng dồn p; mỗi lần tổng vượt
    qua một số nguyên thì lấy video đó. Điểm đầu ngẫu nhiên theo seed và tên ô, nên mỗi video có đúng xác suất p được
    chọn, và phần chọn có cả video lớn lẫn video nhỏ."""
    if p <= 0:
        return []
    if p >= 1:
        return sorted(video)
    ds = sorted(video, key=lambda v: (-so_cau[v], v))
    u = random.Random(f"{seed}|{o[0]}|{o[1]}").random()   # seed dạng chuỗi: như nhau trên mọi máy
    return [v for i, v in enumerate(ds) if math.floor(u + (i + 1) * p) > math.floor(u + i * p)]


def chon_video_test(du: list[str], so_cau: dict[str, int], doi: dict[str, str], nguon: dict[str, str],
                    muc_doi: dict[str, float], seed: int = SEED, ty_le: float = TY_LE_TEST,
                    nguon_lon: int = NGUON_LON, nguon_toi_thieu: float = NGUON_TOI_THIEU) -> tuple[set[str], list[dict]]:
    """Trả (tập video test, bảng các ô: số video, số câu, tỉ lệ chọn, số video và số câu đã chọn)."""
    o_video: dict[tuple[str, str], list[str]] = defaultdict(list)
    for v in du:
        o_video[(doi[v], nguon[v])].append(v)
    o = {c: sum(so_cau[v] for v in ds) for c, ds in o_video.items()}
    p = ti_le_chon(o, muc_doi, ty_le, nguon_lon, nguon_toi_thieu)
    test: set[str] = set()
    bang = []
    for c in sorted(o_video):
        chon = chon_trong_o(o_video[c], so_cau, p[c], seed, c)
        test.update(chon)
        bang.append({"doi_may": c[0], "nguon": c[1], "so_video": len(o_video[c]), "so_cau": o[c],
                     "ti_le_chon": round(p[c], 4), "video_chon": len(chon), "cau_chon": sum(so_cau[v] for v in chon)})
    return test, bang


# ---- Bước 3: chia 5 phần --------------------------------------------------------------------------------------------
def chia_phan(video: dict[str, dict], so_phan: int = SO_PHAN, seed: int = SEED,
              cu: dict[str, int] | None = None) -> dict[str, int]:
    """Xếp video của phần học vào so_phan phần, trả {mã video: số phần 1..so_phan}.

    video: {mã video: {"so_cau": n, "hiem": Counter nhãn hiếm}}, đã bỏ video test. cu: phần đã xếp ở lần chạy trước;
    video còn trong phần học thì giữ nguyên phần cũ, chỉ xếp video mới.
    Video có nhãn hiếm xếp trước, theo thứ tự góp nhiều nhất (so với tổng của nhãn đó) tới ít; mỗi video vào phần đang
    có ít nhất nhãn hiếm mà nó góp nhiều nhất. Video không có nhãn hiếm xếp từ nhiều câu tới ít, vào phần đang ít câu
    nhất. Hòa thì vào phần ít câu hơn, rồi phần số nhỏ hơn. Thứ tự giữa các video bằng nhau theo băm (seed, mã video)."""
    khoa = ("so_cau",) + NHAN_HIEM

    def gia_tri(x: dict, k: str) -> int:
        return x["so_cau"] if k == "so_cau" else x["hiem"][k]

    tong = {k: sum(gia_tri(x, k) for x in video.values()) for k in khoa}
    ra = {v: k for v, k in (cu or {}).items() if v in video and 1 <= k <= so_phan}
    tai = [Counter() for _ in range(so_phan)]
    for v, k in ra.items():
        for kk in khoa:
            tai[k - 1][kk] += gia_tri(video[v], kk)

    def bam(v: str) -> str:
        return hashlib.sha256(f"{seed}|{v}".encode()).hexdigest()

    def hiem_chinh(v: str) -> tuple[float, str] | None:
        co = [(video[v]["hiem"][k] / tong[k], k) for k in NHAN_HIEM if video[v]["hiem"][k] and tong[k]]
        return max(co) if co else None

    def thu_tu(v: str) -> tuple:
        h = hiem_chinh(v)
        return (0, -h[0], bam(v)) if h else (1, -video[v]["so_cau"], bam(v))

    for v in sorted((v for v in video if v not in ra), key=thu_tu):
        h = hiem_chinh(v)
        k = h[1] if h else "so_cau"
        f = min(range(so_phan), key=lambda i: (tai[i][k], tai[i]["so_cau"], i))
        ra[v] = f + 1
        for kk in khoa:
            tai[f][kk] += gia_tri(video[v], kk)
    return ra


# ---- Kết quả và ghi -----------------------------------------------------------------------------------------------
def _ti_le(c: Counter) -> dict[str, float]:
    t = sum(c.values())
    return {k: round(v / t, 4) for k, v in sorted(c.items())} if t else {}


def ket_qua(video_nhan: dict, so_cau: dict, doi: dict, du: list[str], test: set[str], phan: dict[str, int],
            o_chon: list[dict], nguon_file: dict, seed: int) -> dict:
    doi_kho, doi_du, doi_test = Counter(), Counter(), Counter()
    for v, n in so_cau.items():
        doi_kho[doi.get(v, NGOAI)] += n
    for v in du:
        doi_du[doi.get(v, NGOAI)] += so_cau[v]
    for v in test:
        doi_test[doi.get(v, NGOAI)] += so_cau.get(v, 0)
    ng_du, ng_test = Counter(), Counter()
    for v in du:
        ng_du.update(video_nhan[v]["nguon"])
    for v in test:
        ng_test.update(video_nhan[v]["nguon"])
    cac_phan = []
    for k in range(1, SO_PHAN + 1):
        ds = [v for v, f in phan.items() if f == k]
        hiem = Counter()
        for v in ds:
            hiem.update(video_nhan[v]["hiem"])
        cac_phan.append({"phan": k, "so_video": len(ds), "so_cau_nhan": sum(video_nhan[v]["so_cau"] for v in ds),
                         **{h: hiem[h] for h in NHAN_HIEM}})
    return {
        "split_version": SPLIT_VERSION,
        "seed": seed,
        "tham_so": {"phu_toi_thieu": PHU_TOI_THIEU, "ty_le_test": TY_LE_TEST, "so_phan": SO_PHAN,
                    "nguon_lon": NGUON_LON, "nguon_toi_thieu": NGUON_TOI_THIEU},
        "nguon": nguon_file,
        "tong_ket": {
            "video_co_nhan": len(video_nhan),
            "video_lam_test_duoc": len(du),
            "cau_kho_video_lam_test_duoc": sum(so_cau[v] for v in du),
            "video_test": len(test),
            "cau_kho_video_test": sum(so_cau.get(v, 0) for v in test),
            "cau_nhan_video_test": sum(video_nhan[v]["so_cau"] for v in test if v in video_nhan),
            "video_phan_hoc": len(phan),
            "cau_nhan_phan_hoc": sum(video_nhan[v]["so_cau"] for v in phan),
            "doi_may": {"kho": _ti_le(doi_kho), "video_lam_test_duoc": _ti_le(doi_du), "video_test": _ti_le(doi_test)},
            "nguon_gan": {"video_lam_test_duoc": _ti_le(ng_du), "video_test": _ti_le(ng_test)},
            "phan_hoc": cac_phan,
        },
        "o_chon": o_chon,
        "test_video_ids": sorted(test),
        "train_video_ids": sorted(phan),
        "phan_hoc": {str(k): sorted(v for v, f in phan.items() if f == k) for k in range(1, SO_PHAN + 1)},
    }


def doc_cu(ra: Path) -> dict | None:
    """split.json đã có: trả nội dung; chưa có thì None."""
    return json.loads(ra.read_text(encoding="utf-8")) if ra.exists() else None


def cat_ban_cu(ra: Path, cu: dict) -> Path:
    """Cất split.json hiện có vào thư mục ban_cu/ cạnh nó, tên theo phiên bản; trùng tên thì thêm số."""
    thu_muc = ra.parent / "ban_cu"
    thu_muc.mkdir(parents=True, exist_ok=True)
    goc = f"split_{cu.get('split_version', 'khong_ro')}"
    dich = thu_muc / f"{goc}.json"
    i = 2
    while dich.exists():
        dich = thu_muc / f"{goc}_{i}.json"
        i += 1
    os.replace(ra, dich)
    return dich


def ghi(kq: dict, ra: Path) -> str:
    """Ghi file tạm rồi đổi tên. Trả 'moi', 'khong_doi' hoặc 'cap_nhat'."""
    noi_dung = json.dumps(kq, ensure_ascii=False, indent=1) + "\n"
    if ra.exists() and ra.read_text(encoding="utf-8") == noi_dung:
        return "khong_doi"
    trang_thai = "cap_nhat" if ra.exists() else "moi"
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_name(ra.name + ".tmp")
    tam.write_text(noi_dung, encoding="utf-8")
    os.replace(tam, ra)
    return trang_thai


def chay(nhan: Path = NHAN, kho: Path = KHO, ra: Path = RA, seed: int = SEED, ghi_de: bool = False,
         chon_lai: bool = False, danh_muc: list[dict] | None = None) -> tuple[dict, str]:
    """Cả ba bước. Lần đầu chọn video test; lần sau giữ video test và phần của video cũ, chỉ xếp thêm video mới.

    split.json bản khác (vd split-1.0) chỉ được thay khi ghi_de; chọn lại video test chỉ khi chon_lai và ghi_de.
    Bản bị thay được cất vào ban_cu/ trước khi ghi. danh_muc chỉ truyền khi test (danh mục máy tự soạn)."""
    cu = doc_cu(ra)
    if cu is not None and cu.get("split_version") != SPLIT_VERSION and not ghi_de:
        raise LoiChia(f"{ra} là bản {cu.get('split_version')}, khác {SPLIT_VERSION}. Chạy lại với --ghi-de để thay; "
                      "bản cũ sẽ được cất vào ban_cu/.")
    if chon_lai and cu is not None and not ghi_de:
        raise LoiChia("Chọn lại video test làm hỏng tập test đã lấy mẫu; chắc chắn thì thêm --ghi-de.")
    giu = cu is not None and cu.get("split_version") == SPLIT_VERSION and not chon_lai

    video_nhan, nguon_nhan = doc_nhan(nhan)
    if not video_nhan:
        raise LoiChia(f"{nhan} không có dòng nhãn nào")
    so_cau, may_video, nguon_kho = doc_kho(kho)
    doi = doi_may_video(may_video, danh_muc_may() if danh_muc is None else danh_muc)
    du = sorted(v for v, x in video_nhan.items() if so_cau.get(v) and x["so_cau"] >= PHU_TOI_THIEU * so_cau[v])
    if giu:
        seed = cu["seed"]
        test = set(cu["test_video_ids"])
        o_chon = cu["o_chon"]
        phan_cu = {v: int(k) for k, ds in cu["phan_hoc"].items() for v in ds}
    else:
        if not du:
            raise LoiChia("không có video nào có nhãn LLM sạch phủ từ 95% số câu")
        muc_doi = Counter()
        for v, n in so_cau.items():
            muc_doi[doi.get(v, NGOAI)] += n
        tong = sum(muc_doi.values())
        test, o_chon = chon_video_test(du, so_cau, doi, {v: nguon_chinh(video_nhan[v]["nguon"]) for v in du},
                                       {e: n / tong for e, n in muc_doi.items()}, seed)
        phan_cu = None
    hoc = {v: x for v, x in video_nhan.items() if v not in test}
    phan = chia_phan(hoc, SO_PHAN, seed, phan_cu)
    kq = ket_qua(video_nhan, so_cau, doi, du, test, phan, o_chon, {"nhan": nguon_nhan, "kho": nguon_kho}, seed)
    if cu is not None and not giu:
        cat_ban_cu(ra, cu)
    trang_thai = ghi(kq, ra)
    return kq, ("ghi_de" if cu is not None and not giu else trang_thai)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Chọn video test và chia 5 phần theo video (docs/4-mo-hinh/dac-ta.md mục 5)")
    p.add_argument("--nhan", type=Path, default=NHAN, help="nhãn LLM sạch (mặc định nhan_sach.jsonl của clean_llm)")
    p.add_argument("--kho", type=Path, default=KHO, help="file tiền xử lý (mặc định data/processed/comments.jsonl)")
    p.add_argument("--ra", type=Path, default=RA)
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--ghi-de", action="store_true", help="cho thay split.json bản cũ hay chọn lại video test")
    p.add_argument("--chon-lai", action="store_true", help="chọn lại video test từ đầu (cần thêm --ghi-de)")
    a = p.parse_args(argv)
    try:
        kq, trang_thai = chay(a.nhan, a.kho, a.ra, a.seed, a.ghi_de, a.chon_lai)
    except (LoiChia, FileNotFoundError) as loi:
        print(f"Không chia được: {loi}", file=sys.stderr)
        return 2
    t = kq["tong_ket"]
    print(f"{trang_thai}: {a.ra}\n"
          f"  video có nhãn {t['video_co_nhan']:,}, làm test được {t['video_lam_test_duoc']:,}\n"
          f"  video test {t['video_test']:,}: {t['cau_kho_video_test']:,} câu có chữ, {t['cau_nhan_video_test']:,} câu có nhãn\n"
          f"  phần học {t['video_phan_hoc']:,} video, {t['cau_nhan_phan_hoc']:,} câu có nhãn, chia {SO_PHAN} phần",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
