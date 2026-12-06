"""Mục đích: Chuyển nhãn người cấp bình luận (phiếu gán đã kiểm bằng check_sheet) thành `aspect_mentions` đúng contract v3 với `label_source = "human"`, để nạp MongoDB và xem trên dashboard như mọi phiên bản nhãn khác (docs/3-gan-nhan/dac-ta.md mục 8.1); cập nhật lần cuối: 2026-12-06.

Chạy từ gốc repo:
    python -m src.labeling.human_mentions --phieu docs/test_labelled.xlsx \
        --comments "data/processed/tu_excel/ket_qua_truy_van (1).jsonl" --output data/tu_excel/human/aspect_mentions.jsonl
    ... --doan-may-video     # phần không gọi tên máy lấy máy của video (target_model_source = "video"), xem dưới

Luật (đặc tả gán nhãn mục 8.1):
- Mỗi bình luận phải có nhãn chuẩn: mọi người gán khớp nhau (cách so của `check_sheet.khoa_so_sanh`). Còn ca lệch thì
  dừng, không ghi gì: ca lệch phân xử bằng `check_sheet gop` trước.
- Bình luận người gán ghi không phải tiếng Việt, hay có mục đích `quang_cao` (spam thật), không tạo mention.
- Mỗi phần của `noi_ve` và mỗi thái độ của phần đó là một mention. `target_model` theo `@mã máy`, hay mã duy nhất ở
  `ten_may` (`target_model_source = "nguoi_gan"`); `@?`, không gọi tên máy, hay mã ngoài danh mục thì null (`khong_ro`).
  `--doan-may-video` thay null bằng máy của video khi video chỉ về một máy, ghi `video`, và đổi `model_version` thành
  `<PHIEN_BAN>-video`: cách đoán máy của quyết định 2 (kế hoạch mục 3, chốt 06/12), để so ngang với rule-v1.1, PhoBERT.
- Nhãn người không chỉ mệnh đề, nên `clause_idx` là mệnh đề bằng chứng **ước đoán**: mệnh đề đầu tiên có từ khóa của
  khía cạnh (src/models/aspect/keywords.py), không có thì mệnh đề đầu; trùng `mention_id` thì lấy mệnh đề kế tiếp
  chưa dùng. Hết mệnh đề thì mention bị bỏ và được đếm ở manifest.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from src.io_utils import GOC, sha256, tuong_doi
from src.models.aspect import keywords as KC
from src.models.run import CAC_TRUONG, SCHEMA_VERSION, TRUONG_BINH_LUAN_CV12, file_binh_luan_cv12
from src.models.target_model import doc_danh_muc, so_ngay_tu_ra_mat

from . import check_sheet as CS
from . import final_labels as FL

PHIEN_BAN = "human-test-v1"
DANH_MUC_MAC_DINH = GOC / "config" / "pipeline.yaml"
BEN_HON = {"ngang": "tie"}


class LoiNhanNguoi(ValueError):
    """Phiếu còn lỗi, còn ca lệch, hay bình luận không có trong file tầng 2."""


def nhan_chuan(phieu: list[Path], danh_muc: set[str]) -> dict[str, dict]:
    """{comment_id: nhãn chuẩn} từ các phiếu. Dừng nếu phiếu có lỗi hay hai người gán lệch nhau."""
    theo_bl: dict[str, list[dict]] = defaultdict(list)
    loi = []
    for p in phieu:
        nhan, l, _ = CS.kiem(Path(p), danh_muc)
        loi += l
        for x in nhan:
            theo_bl[x["comment_id"]].append(x)
    if loi:
        raise LoiNhanNguoi(f"phiếu còn {len(loi)} lỗi, sửa trước (python -m src.labeling.check_sheet kiem): {loi[0]}")
    ra, lech = {}, []
    for cid, ds in theo_bl.items():
        khoa = {json.dumps(CS.khoa_so_sanh(x), sort_keys=True) for x in ds}
        if len(khoa) > 1:
            lech.append(cid)
            continue
        ra[cid] = {**ds[0], "annotator": sorted(x["nguoi_gan"] for x in ds)}
    if lech:
        raise LoiNhanNguoi(f"{len(lech)} bình luận hai người gán lệch nhau, chưa có nhãn chuẩn: phân xử bằng "
                           "python -m src.labeling.check_sheet gop rồi mới chuyển")
    return ra


def _ma_trong_danh_muc(ma: str | None, thuong: dict[str, str]) -> str | None:
    """Mã máy trên phiếu (chữ thường) -> mã đúng trong danh mục, hoặc None nếu ngoài danh mục hay là '?'."""
    if not ma or ma == CS.KHONG_RO:
        return None
    return thuong.get(ma.lower())


def mention_cua_binh_luan(nhan: dict, rec: dict, danh_muc: dict[str, dict], *, doan_may_video: bool = False,
                          dem: Counter | None = None) -> list[dict]:
    """Các mention của một bình luận từ nhãn chuẩn `nhan` (dạng check_sheet.doc_dong) và bản ghi tầng 2 `rec`."""
    dem = dem if dem is not None else Counter()
    if not nhan["tieng_viet"]:
        dem["bỏ qua: không phải tiếng Việt"] += 1
        return []
    if FL.SPAM_PURPOSE in nhan["muc_dich"]:
        dem["bỏ qua: spam (quang_cao)"] += 1
        return []
    menh_de = rec.get("clauses") or []
    if nhan["noi_ve"] and not menh_de:
        dem["bỏ qua: bình luận không có mệnh đề"] += 1
        return []
    thuong = {m.lower(): m for m in danh_muc}
    ten_may = nhan["ten_may"]
    video = rec.get("model") or ""
    may_video = video if doan_may_video and "|" not in video and video in danh_muc else None
    phien_ban = f"{PHIEN_BAN}-video" if doan_may_video else PHIEN_BAN
    da_dung: set[tuple[int, str]] = set()
    ra = []
    for phan in nhan["noi_ve"]:
        aspect = phan["aspect"]
        ma = phan["may"] if phan["may"] is not None else (ten_may[0] if len(ten_may) == 1 else None)
        may = _ma_trong_danh_muc(ma, thuong)
        nguon = "nguoi_gan" if may else "khong_ro"
        if may is None and may_video:
            may, nguon = may_video, "video"
        so_voi = _ma_trong_danh_muc(phan["so_voi"], thuong)
        so_voi = so_voi if so_voi and so_voi != may else None
        thu_tu = [i for i, md in enumerate(menh_de) if aspect in KC.khia_canh(md["text"])]
        thu_tu += [i for i in range(len(menh_de)) if i not in thu_tu]
        for thai_do in phan["thai_do"]:
            i = next((i for i in thu_tu if (i, aspect) not in da_dung), None)
            if i is None:
                dem["bỏ mention: hết mệnh đề cho (bình luận, khía cạnh)"] += 1
                continue
            da_dung.add((i, aspect))
            co_so_sanh = thai_do == "so_sanh" and so_voi is not None
            hon = None
            if co_so_sanh:
                hon = BEN_HON.get(phan["ben_hon"]) or ("target" if phan["ben_hon"] == phan["may"] else "other")
            launch = danh_muc[may]["launch_date"] if may else None
            ra.append(dict(zip(CAC_TRUONG, (
                f"{rec['comment_id']}#{i}#{aspect}", rec["comment_id"], rec.get("parent_id"), i, menh_de[i]["text"],
                rec.get("source"), rec.get("video_id"), video, may, rec.get("author_hash"),
                rec.get("author_is_creator"), aspect, thai_do, None, True if nhan["da_dung"] == "co" else None,
                sorted(nhan["muc_dich"]), nhan["may_nhac"], nguon, None, so_voi if co_so_sanh else None, hon,
                rec.get("published_at"), so_ngay_tu_ra_mat(rec["published_at"], launch) if may else None,
                "human", phien_ban, SCHEMA_VERSION,
            ))))
            dem[f"máy lấy từ: {nguon}"] += 1
    return ra


def _ghi(p: Path, dong: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        for r in dong:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tam, p)


def chay(phieu: list[Path], comments: Path, ra: Path, danh_muc_p: Path = DANH_MUC_MAC_DINH,
         doan_may_video: bool = False) -> dict:
    """Ghi `ra` (mention), file bình luận cho Công việc 12 và manifest; trả manifest (chỉ số đếm, không có chữ)."""
    danh_muc = doc_danh_muc(danh_muc_p)
    nhan = nhan_chuan(phieu, set(danh_muc))
    ban_ghi = {}
    with open(comments, encoding="utf-8") as f:
        for dong in f:
            if dong.strip():
                r = json.loads(dong)
                ban_ghi[r["comment_id"]] = r
    thieu = [c for c in nhan if c not in ban_ghi]
    if thieu:
        raise LoiNhanNguoi(f"{len(thieu)} bình luận có nhãn mà không có trong {Path(comments).name} (vd {thieu[0]})")
    dem, mention, bl = Counter(), [], []
    for cid in sorted(nhan, key=lambda c: nhan[c]["stt"]):
        m = mention_cua_binh_luan(nhan[cid], ban_ghi[cid], danh_muc, doan_may_video=doan_may_video, dem=dem)
        if m:
            mention += m
            bl.append({k: ban_ghi[cid].get(k) for k in TRUONG_BINH_LUAN_CV12})
    ra = Path(ra)
    ra_bl = file_binh_luan_cv12(ra)
    _ghi(ra, mention)
    _ghi(ra_bl, bl)
    manifest = {
        "model_version": f"{PHIEN_BAN}-video" if doan_may_video else PHIEN_BAN, "label_source": "human",
        "schema_version": SCHEMA_VERSION, "doan_may_video": doan_may_video,
        "chay_luc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phieu": [{"file": tuong_doi(Path(p)), "sha256": sha256(Path(p))} for p in phieu],
        "binh_luan_tang_2": {"file": tuong_doi(Path(comments)), "sha256": sha256(Path(comments))},
        "danh_muc_may": {"file": tuong_doi(Path(danh_muc_p)), "sha256": sha256(Path(danh_muc_p))},
        "so_binh_luan_co_nhan": len(nhan),
        "so_nguoi_gan_moi_binh_luan": dict(Counter(len(x["annotator"]) for x in nhan.values())),
        "ra": {"file": tuong_doi(ra), "so_mention": len(mention), "sha256": sha256(ra)},
        "ra_binh_luan": {"file": tuong_doi(ra_bl), "so_binh_luan": len(bl), "sha256": sha256(ra_bl)},
        "dem": dict(sorted(dem.items())),
        "mention_theo_khia_canh": dict(sorted(Counter(m["aspect"] for m in mention).items())),
        "mention_theo_thai_do": dict(sorted(Counter(m["sentiment"] for m in mention).items())),
        "mention_theo_may_top20": dict(Counter(m["target_model"] or "(không rõ)" for m in mention).most_common(20)),
    }
    tam = ra.with_suffix(".manifest.json.tam")
    tam.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam, ra.with_suffix(".manifest.json"))
    return manifest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Nhãn người cấp bình luận -> aspect_mentions contract v3 (label_source=human)")
    p.add_argument("--phieu", type=Path, nargs="+", required=True, help="phiếu gán (.xlsx sheet 'phieu' hay .csv)")
    p.add_argument("--comments", type=Path, required=True, help="file tầng 2 có các bình luận của phiếu")
    p.add_argument("--output", type=Path, required=True, help="file mention JSONL")
    p.add_argument("--catalog", type=Path, default=DANH_MUC_MAC_DINH, help="danh mục máy (mặc định config/pipeline.yaml)")
    p.add_argument("--doan-may-video", action="store_true",
                   help="phần không gọi tên máy lấy máy của video (cách đoán của quyết định 2; model_version thêm -video)")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        man = chay(a.phieu, a.comments, a.output, a.catalog, a.doan_may_video)
    except (LoiNhanNguoi, OSError) as loi:
        print(f"Không chuyển được: {loi}", file=sys.stderr)
        return 2
    print(json.dumps(man, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
