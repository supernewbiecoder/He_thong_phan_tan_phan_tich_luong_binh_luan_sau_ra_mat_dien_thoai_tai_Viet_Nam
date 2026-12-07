"""Mục đích: Chia toàn bộ bình luận có chữ trong file tiền xử lý cho 11 người theo video, xuất mỗi người một phiếu Excel cùng cột với phiếu chính thức (docs/3-gan-nhan/dac-ta.md mục 10.1); cập nhật lần cuối: 2026-12-03.

Chạy từ gốc repo, sau tầng 2:
    python -m src.labeling.full_sheets                 # 11 người, mã n01…n11
    python -m src.labeling.full_sheets --nguoi a,b,c   # mã người gán tự đặt (không dùng tên thật)
    python -m src.labeling.full_sheets --ghi-de        # chỉ khi chấp nhận mất phần đã điền

Đầu ra (ngoài git): data/labels/phieu_toan_bo/toan_bo_<người>.xlsx và chia_viec.json.
Mỗi video nằm trọn trong phiếu của một người; video lớn giao trước cho người đang ít bình luận nhất. Không dùng số
ngẫu nhiên nên chạy lại ra cùng cách chia. Phiếu không có thông tin người viết; tên người được nhắc đã che.
"""

from __future__ import annotations

import argparse
import heapq
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

from src.io_utils import sha256

from .check_sheet import da_dien, doc_tep
from .sheet import DANH_MUC, RA, VAO, danh_muc_may, danh_sach_nhan, dong_phieu, ghi_xlsx

RA_TOAN_BO = RA / "phieu_toan_bo"
NGUOI = tuple(f"n{i:02d}" for i in range(1, 12))


class LoiPhieu(ValueError):
    """Không xuất được, hoặc sẽ ghi đè phiếu đã có người điền."""


def doc_binh_luan(vao: Path) -> tuple[dict[str, list[dict]], list[str], int]:
    """Trả (bình luận theo video, thứ tự video theo lần đầu gặp, số dòng file vào). Bỏ bình luận rỗng."""
    theo_video: dict[str, list[dict]] = defaultdict(list)
    thu_tu: list[str] = []
    so_dong = 0
    with open(vao, encoding="utf-8") as f:
        for dong in f:
            if not dong.strip():
                continue
            so_dong += 1
            r = json.loads(dong)
            if not (r.get("text_clean") or "").strip():
                continue
            v = r["video_id"]
            if v not in theo_video:
                thu_tu.append(v)
            theo_video[v].append({k: r.get(k) for k in ("comment_id", "video_id", "model", "parent_id",
                                                        "parent_text", "text_clean")})
    return dict(theo_video), thu_tu, so_dong


def chia_video(so_bl: dict[str, int], nguoi: tuple[str, ...]) -> dict[str, list[str]]:
    """Giao video lớn trước cho người đang ít bình luận nhất (hòa thì theo thứ tự trong danh sách người)."""
    if not nguoi:
        raise LoiPhieu("cần ít nhất một người gán")
    dong = [(0, i) for i in range(len(nguoi))]
    heapq.heapify(dong)
    ket_qua: dict[str, list[str]] = {n: [] for n in nguoi}
    for v in sorted(so_bl, key=lambda x: (-so_bl[x], x)):
        tong, i = heapq.heappop(dong)
        ket_qua[nguoi[i]].append(v)
        heapq.heappush(dong, (tong + so_bl[v], i))
    return ket_qua


def _da_co_nguoi_dien(p: Path) -> bool:
    return p.exists() and any(da_dien(d) for d in doc_tep(p))


def chay(vao: Path = VAO, ra: Path = RA_TOAN_BO, nguoi: tuple[str, ...] = NGUOI, ghi_de: bool = False,
         danh_muc: Path = DANH_MUC) -> dict:
    theo_video, thu_tu, so_dong = doc_binh_luan(vao)
    if not theo_video:
        raise LoiPhieu(f"{vao} không có bình luận nào có chữ")
    tep = {n: ra / f"toan_bo_{n}.xlsx" for n in nguoi}
    da_dien_san = [str(p) for p in tep.values() if _da_co_nguoi_dien(p)]
    if da_dien_san and not ghi_de:
        raise LoiPhieu(f"phiếu đã có người điền: {da_dien_san}. Chắc chắn muốn ghi đè thì thêm --ghi-de")

    so_bl = {v: len(ds) for v, ds in theo_video.items()}
    giao = chia_video(so_bl, nguoi)
    vi_tri = {v: i for i, v in enumerate(thu_tu)}
    nhan, may = danh_sach_nhan(), danh_muc_may(danh_muc)
    tong_ket = {}
    for n in nguoi:
        video = sorted(giao[n], key=vi_tri.__getitem__)          # trong phiếu: theo thứ tự video trong file nguồn
        dong = []
        for v in video:
            for r in theo_video[v]:
                dong.append({**dong_phieu({**r, "stt": len(dong) + 1}), "nguoi_gan": n})
        ghi_xlsx(tep[n], dong, nhan, may)
        tong_ket[n] = {"file": tep[n].name, "so_video": len(video), "so_binh_luan": len(dong), "video_ids": video}
        print(f"  {n}: {len(video):,} video, {len(dong):,} bình luận → {tep[n].name}", file=sys.stderr)

    ket_qua = {"nguon": {"file": vao.name, "sha256": sha256(vao), "so_dong": so_dong},
               "so_binh_luan_co_chu": sum(so_bl.values()), "so_video": len(so_bl), "nguoi": tong_ket}
    tam = ra / "chia_viec.json.tam"
    tam.write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tam, ra / "chia_viec.json")
    return ket_qua


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Phiếu toàn bộ dữ liệu cho 11 người (docs/3-gan-nhan/dac-ta.md mục 10.1)")
    p.add_argument("--vao", type=Path, default=VAO)
    p.add_argument("--ra", type=Path, default=RA_TOAN_BO)
    p.add_argument("--nguoi", default="", help="mã người gán, cách nhau bằng dấu phẩy (mặc định n01…n11)")
    p.add_argument("--ghi-de", action="store_true")
    a = p.parse_args(argv)
    nguoi = tuple(x.strip() for x in a.nguoi.split(",") if x.strip()) or NGUOI
    try:
        kq = chay(a.vao, a.ra, nguoi, a.ghi_de)
    except (LoiPhieu, FileNotFoundError) as loi:
        print(f"Không xuất được: {loi}", file=sys.stderr)
        return 2
    print(f"Xong: {kq['so_binh_luan_co_chu']:,} bình luận, {kq['so_video']:,} video, {len(nguoi)} người → {a.ra}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
