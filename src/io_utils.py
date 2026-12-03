"""Mục đích: Hàm đọc, ghi file dùng chung cho mọi tầng: gốc repo, SHA-256, đọc và ghi CSV, ghi zip chạy lại ra cùng từng byte, nén và giải nén file dữ liệu lớn để trong git dưới dạng zip; cập nhật lần cuối: 2026-12-03.

File dữ liệu lớn (vd file nhãn LLM gộp, 45 MB) để trong git dưới dạng zip cạnh nó: cùng tên, đuôi `.zip`, bên trong
đúng một file. Code đọc file đó thì gọi `giai_nen(đường_dẫn_csv)` trước: chưa có CSV thì giải nén, có rồi thì kiểm
CSV còn đúng nội dung trong zip không. Lệch thì báo lỗi chứ không tự chọn bản nào, vì cả hai đều có thể là bản mới:
vừa `git pull` (zip mới hơn) hay vừa gộp thêm nhãn vào CSV (CSV mới hơn).

Chạy từ gốc repo:
    python -m src.io_utils nen data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv   # trước khi commit
    python -m src.io_utils giai-nen data/labels/phieu_toan_bo_labelled/toan_bo_merged_labelled_train.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
import zipfile
import zlib
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]   # gốc repo
NGAY_ZIP = (2026, 12, 3, 0, 0, 0)           # giờ ghi cố định cho mọi file trong zip, để cùng nội dung thì ra cùng zip
KHOI = 1 << 20


class LoiGiaiNen(RuntimeError):
    """File CSV và bản zip của nó không khớp, hay zip không đúng dạng."""


def sha256(p: Path) -> str:
    """SHA-256 của một file, đọc từng khối 1 MB."""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(KHOI), b""):
            h.update(khoi)
    return h.hexdigest()


def tuong_doi(p: Path) -> str:
    """Đường dẫn tính từ gốc repo (để ghi vào manifest); file ngoài repo thì giữ nguyên."""
    try:
        return Path(p).resolve().relative_to(GOC).as_posix()
    except ValueError:
        return str(p)


def doc_csv(p: Path) -> list[dict]:
    """Đọc CSV (UTF-8, có hay không có BOM) thành danh sách dict."""
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ghi_csv(p: Path, cot, dong: list[dict]) -> None:
    """Ghi CSV UTF-8 có BOM (Excel mở đúng dấu tiếng Việt) qua file tạm rồi đổi tên; cột thừa trong dict bị bỏ."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        w.writerows(dong)
    os.replace(tam, p)


def ghi_zip(p: Path, tep: dict[str, bytes]) -> None:
    """Ghi zip qua file tạm rồi đổi tên. Giờ ghi cố định nên cùng nội dung thì ra cùng từng byte
    (trên cùng phiên bản zlib; máy khác có thể nén ra byte khác, nội dung giải nén vẫn như nhau)."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    with zipfile.ZipFile(tam, "w") as z:
        for ten, noi_dung in tep.items():
            zi = zipfile.ZipInfo(ten, date_time=NGAY_ZIP)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, noi_dung)
    os.replace(tam, p)


def _mot_file(z: zipfile.ZipFile, zp: Path) -> zipfile.ZipInfo:
    tep = [i for i in z.infolist() if not i.is_dir()]
    if len(tep) != 1:
        raise LoiGiaiNen(f"{zp.name} phải có đúng một file bên trong, đang có {len(tep)}")
    return tep[0]


def _crc_va_co(p: Path) -> tuple[int, int]:
    crc, co = 0, 0
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(KHOI), b""):
            crc = zlib.crc32(khoi, crc)
            co += len(khoi)
    return crc, co


def giai_nen(p: Path) -> Path:
    """Bảo đảm có file `p` đúng nội dung bản zip cạnh nó (`p` đổi đuôi thành .zip); trả `p`.

    - Không có zip: không làm gì (file chỉ có ở dạng thường, như trong test).
    - Có zip, chưa có `p`: giải nén ra `p` qua file tạm.
    - Có cả hai: so CRC-32 và cỡ; khớp thì dùng `p`, lệch thì báo lỗi kèm cách xử lý.
    """
    p = Path(p)
    zp = p.with_suffix(".zip")
    if not zp.exists():
        return p
    with zipfile.ZipFile(zp) as z:
        info = _mot_file(z, zp)
        if info.filename != p.name:
            raise LoiGiaiNen(f"{zp.name} chứa {info.filename}, không phải {p.name}")
        if p.exists():
            if _crc_va_co(p) != (info.CRC, info.file_size):
                raise LoiGiaiNen(
                    f"{p.name} khác nội dung trong {zp.name}. Vừa git pull thì xóa {p.name} rồi chạy lại để giải nén "
                    f"bản mới; vừa gộp thêm nhãn vào {p.name} thì nén lại trước: python -m src.io_utils nen {tuong_doi(p)}")
            return p
        tam = p.with_name(p.name + ".tam")
        with z.open(info) as vao, open(tam, "wb") as ra:
            for khoi in iter(lambda: vao.read(KHOI), b""):
                ra.write(khoi)
    os.replace(tam, p)
    return p


def nen(p: Path) -> Path:
    """Nén `p` thành zip cạnh nó (cùng tên, đuôi .zip), một file bên trong; trả đường dẫn zip."""
    p = Path(p)
    zp = p.with_suffix(".zip")
    ghi_zip(zp, {p.name: p.read_bytes()})
    return zp


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Nén, giải nén file dữ liệu để trong git dưới dạng zip")
    ap.add_argument("lenh", choices=("nen", "giai-nen"))
    ap.add_argument("file", type=Path, nargs="+", help="đường dẫn file thường (CSV), không phải file zip")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        for p in a.file:
            if a.lenh == "nen":
                zp = nen(p)
                print(f"đã nén {tuong_doi(p)} ({p.stat().st_size / 1e6:.1f} MB) → {zp.name} ({zp.stat().st_size / 1e6:.1f} MB), "
                      f"SHA-256 nội dung {sha256(p)[:12]}…")
            else:
                giai_nen(p)
                print(f"{tuong_doi(p)} khớp bản zip, SHA-256 {sha256(p)[:12]}…")
    except (LoiGiaiNen, FileNotFoundError, zipfile.BadZipFile) as loi:
        print(f"Lỗi: {loi}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
