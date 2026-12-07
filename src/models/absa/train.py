"""Mục đích: Lệnh huấn luyện, lưu trữ hồ sơ mô hình và so sánh các mô hình ABSA (`tfidf-lr`, `visobert`, `phobert`) đặt cạnh luật mốc `rule-v1.1` theo cụm video, theo từng vòng `--fold 1..5`, hoặc huấn luyện trọn bộ `--full-train` trên `train_valid.csv`; cập nhật lần cuối: 2026-12-05.

Chạy từ gốc repo:
    python -m src.models.absa.train --input data/labels/train_valid/train_valid.csv --fold 1 --model all --epochs 3 --batch-size 64 --resume
    python -m src.models.absa.train --input data/labels/train_valid/train_valid.csv --full-train --model phobert --epochs 3 --batch-size 64 --resume
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from .metrics import danh_gia_toan_dien

from . import (
    ABSA_PIPELINE_VERSION,
    ATTITUDES,
    BACKBONE_ALIASES,
    DIM2_LABELS,
    KC_KEYS,
    PURPOSES,
    RELEVANCE,
)
from .baselines import MoHinhTfidfLR, du_doan_luat_moc
from .data import (
    GOC_REPO,
    NHAN_SACH_MAC_DINH,
    SEED_CHIA_VAL,
    SPLIT_MAC_DINH,
    TRAIN_VALID_MAC_DINH,
    TY_LE_VAL_MAC_DINH,
    chia_theo_phan,
    chia_train_val,
    doc_nhan_sach,
    sha256_tep,
)

ARTIFACTS_MAC_DINH = GOC_REPO / "artifacts" / "absa"
GUIDELINE_VERSION = "huong-dan-gan-nhan-chinh-thuc-2026-12-01"


def _ghi_json_an_toan(duong_dan: Path, du_lieu: dict) -> None:
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    tam = duong_dan.with_name(duong_dan.name + ".tam")
    tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam, duong_dan)


def du_doan_tu_thu_muc(
    thu_muc: Path,
    dong: list[dict],
    thiet_bi: str | None = None,
    batch_size: int = 64,
) -> tuple[str, dict[str, np.ndarray]]:
    """Nạp mô hình ABSA bất kỳ (`tfidf-lr` hoặc `bert`) từ thư mục artifact và dự đoán trên danh sách bình luận."""
    thu_muc = Path(thu_muc)
    meta = json.loads((thu_muc / "metadata.json").read_text(encoding="utf-8"))
    loai = meta["model_family"]
    ten = meta["model_version"]
    if loai == "tfidf-lr":
        mh, _ = MoHinhTfidfLR.load(thu_muc)
        return ten, mh.predict(dong)
    if loai == "bert":
        from .bert_model import BoSuyLuanBertABSA

        bo = BoSuyLuanBertABSA(thu_muc, thiet_bi=thiet_bi, batch_size=batch_size)
        return ten, bo.predict(dong)
    raise ValueError(f"Không nhận ra loại mô hình '{loai}' trong {thu_muc}")


def _thong_tin_nhan() -> dict:
    return {
        "dim2_labels": list(DIM2_LABELS),
        "attitudes": list(ATTITUDES),
        "kc_keys": list(KC_KEYS),
        "relevance": list(RELEVANCE),
        "purposes": list(PURPOSES),
    }


def _tinh_nguong_trung_binh_tu_folds(thu_muc_goc: Path, ten_thu_muc_mh: str) -> tuple[dict | None, list[int]]:
    ds_kc = []
    ds_dt = []
    folds_tim_thay = []
    for fold in range(1, 6):
        tep = thu_muc_goc / f"fold_{fold}" / ten_thu_muc_mh / "thresholds.json"
        if tep.exists():
            ng = json.loads(tep.read_text(encoding="utf-8"))
            ds_kc.append(np.asarray(ng["nguong_kc"], dtype=np.float64))
            ds_dt.append(float(ng.get("nguong_dien_thoai", 0.0)))
            folds_tim_thay.append(fold)
    if not ds_kc:
        return None, []
    return {
        "nguong_kc": [round(float(x), 4) for x in np.mean(ds_kc, axis=0)],
        "nguong_dien_thoai": round(float(np.mean(ds_dt)), 4),
    }, folds_tim_thay


def chay_tfidf_lr(
    train_rows: list[dict],
    val_rows: list[dict],
    thu_muc_ra: Path,
    thong_tin_nguon: dict,
    thong_tin_chia: dict,
    c: float = 2.0,
    seed: int = SEED_CHIA_VAL,
    so_lan_bootstrap: int = 1000,
) -> dict:
    t0 = time.time()
    print("== Huấn luyện mốc TF-IDF + Hồi quy Logistic ==", file=sys.stderr)
    mh = MoHinhTfidfLR(c=c, seed=seed)
    nguong = mh.fit(train_rows, val_rows)
    thoi_gian = round(time.time() - t0, 1)

    model_version = "absa-tfidf-lr-v1.0"
    thu_muc = Path(thu_muc_ra) / "tfidf-lr"
    pred_val = mh.predict(val_rows)
    eval_val = danh_gia_toan_dien(
        val_rows, pred_val, model_version, so_lan_bootstrap=so_lan_bootstrap, seed=seed
    )

    meta_tam = {
        "model_version": model_version,
        "model_family": "tfidf-lr",
        "pipeline_version": ABSA_PIPELINE_VERSION,
        "guideline_version": GUIDELINE_VERSION,
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "training_seconds": thoi_gian,
        "tach_tu": False,
        "tien_xu_ly": "text_clean + word(1,2) + char_wb(3,5) sublinear TF-IDF",
        "data_source": thong_tin_nguon,
        "split_summary": thong_tin_chia,
        "hyperparameters": {
            "C": c,
            "max_features_word": mh.max_features_word,
            "max_features_char": mh.max_features_char,
            "seed": seed,
        },
        "thresholds": nguong,
        "labels": _thong_tin_nhan(),
    }
    mh.save(thu_muc, meta_tam)
    meta_tam["weights_file"] = "model.joblib"
    meta_tam["weights_sha256"] = sha256_tep(thu_muc / "model.joblib")
    meta_tam["val_summary"] = {
        "micro_f1_11_khia_canh": eval_val["chieu_2"]["micro_11_khia_canh"]["f1"],
        "macro_f1_11_co_mau": eval_val["chieu_2"]["macro_f1_11_co_mau"],
        "joint_44_micro_f1": eval_val["thai_do"]["joint_44_khia_canh_thai_do"]["f1"],
        "joint_44_macro_f1": eval_val["thai_do"]["joint_44_khia_canh_thai_do"]["macro_f1_co_mau"],
        "macro_f1_thai_do_khi_trung": eval_val["thai_do"]["macro_f1_thai_do_khi_trung"],
    }
    _ghi_json_an_toan(thu_muc / "metadata.json", meta_tam)
    _ghi_json_an_toan(thu_muc / "val_eval.json", eval_val)
    print(f"   Đã lưu {model_version} ({thoi_gian}s) → {thu_muc}", file=sys.stderr)
    return eval_val


def chay_bert(
    ten_ngan: str,
    train_rows: list[dict],
    val_rows: list[dict],
    thu_muc_ra: Path,
    thong_tin_nguon: dict,
    thong_tin_chia: dict,
    epochs: int = 3,
    batch_size: int = 32,
    grad_accum: int = 1,
    lr_encoder: float = 3e-5,
    lr_head: float = 1e-4,
    max_length: int = 192,
    dropout: float = 0.2,
    seed: int = SEED_CHIA_VAL,
    thiet_bi: str | None = None,
    so_lan_bootstrap: int = 1000,
    resume: bool = False,
    save_steps: int = 500,
    nguong_co_dinh: dict | None = None,
    tokenizer_override=None,
    config_override=None,
) -> dict:
    from .bert_model import BoSuyLuanBertABSA, huan_luyen_bert

    ten_thu_muc = ten_ngan.replace("/", "_")
    thu_muc = Path(thu_muc_ra) / ten_thu_muc
    model_version = f"absa-{ten_thu_muc}-v1.0"

    if resume and (thu_muc / "metadata.json").exists():
        meta_cu = json.loads((thu_muc / "metadata.json").read_text(encoding="utf-8"))
        if len(meta_cu.get("lich_su_epoch") or []) >= epochs:
            if val_rows and (thu_muc / "val_eval.json").exists():
                print(f"== {model_version} đã hoàn tất đủ {epochs} epoch trước đó, dùng lại kết quả (--resume) ==", file=sys.stderr)
                return json.loads((thu_muc / "val_eval.json").read_text(encoding="utf-8"))
            if not val_rows:
                print(f"== {model_version} (full-train) đã hoàn tất đủ {epochs} epoch trước đó (--resume) ==", file=sys.stderr)
                return {"ten_mo_hinh": model_version, "full_train": True, "thu_muc": str(thu_muc)}

    t0 = time.time()
    print(f"== Huấn luyện BERT đa đầu ra: {model_version} ==", file=sys.stderr)

    kq_train = huan_luyen_bert(
        train_rows=train_rows,
        val_rows=val_rows,
        thu_muc_ra=thu_muc,
        backbone=ten_ngan,
        epochs=epochs,
        batch_size=batch_size,
        grad_accum=grad_accum,
        lr_encoder=lr_encoder,
        lr_head=lr_head,
        max_length=max_length,
        dropout=dropout,
        seed=seed,
        thiet_bi=thiet_bi,
        resume=resume,
        save_steps=save_steps,
        nguong_co_dinh=nguong_co_dinh,
        tokenizer_override=tokenizer_override,
        config_override=config_override,
    )
    thoi_gian = round(time.time() - t0, 1)

    hyper = {
        "epochs": epochs,
        "batch_size": batch_size,
        "grad_accum": grad_accum,
        "lr_encoder": lr_encoder,
        "lr_head": lr_head,
        "max_length": max_length,
        "dropout": dropout,
        "seed": seed,
    }
    meta = {
        "model_version": model_version,
        "model_family": "bert",
        "backbone": kq_train["backbone"],
        "pipeline_version": ABSA_PIPELINE_VERSION,
        "guideline_version": GUIDELINE_VERSION,
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "training_seconds": thoi_gian,
        "device": kq_train["device"],
        "amp_dtype": kq_train["amp_dtype"],
        "tach_tu": kq_train["tach_tu"],
        "tien_xu_ly": "pyvi.ViTokenizer + text_clean (+ parent_text)" if kq_train["tach_tu"] else "text_clean (+ parent_text)",
        "data_source": thong_tin_nguon,
        "split_summary": thong_tin_chia,
        "hyperparameters": hyper,
        "epoch_tot_nhat": kq_train["epoch_tot_nhat"],
        "lich_su_epoch": kq_train["lich_su"],
        "weights_file": "weights.pt",
        "weights_sha256": sha256_tep(thu_muc / "weights.pt"),
        "labels": _thong_tin_nhan(),
    }
    _ghi_json_an_toan(thu_muc / "metadata.json", meta)

    if not val_rows:
        print(f"   Đã lưu {model_version} (full-train, {thoi_gian}s) → {thu_muc}", file=sys.stderr)
        return {"ten_mo_hinh": model_version, "full_train": True, "thu_muc": str(thu_muc)}

    bo = BoSuyLuanBertABSA(thu_muc, thiet_bi=thiet_bi, batch_size=batch_size * 2)
    pred_val = bo.predict(val_rows)
    eval_val = danh_gia_toan_dien(
        val_rows, pred_val, model_version, so_lan_bootstrap=so_lan_bootstrap, seed=seed
    )
    meta["val_summary"] = {
        "micro_f1_11_khia_canh": eval_val["chieu_2"]["micro_11_khia_canh"]["f1"],
        "macro_f1_11_co_mau": eval_val["chieu_2"]["macro_f1_11_co_mau"],
        "joint_44_micro_f1": eval_val["thai_do"]["joint_44_khia_canh_thai_do"]["f1"],
        "joint_44_macro_f1": eval_val["thai_do"]["joint_44_khia_canh_thai_do"]["macro_f1_co_mau"],
        "macro_f1_thai_do_khi_trung": eval_val["thai_do"]["macro_f1_thai_do_khi_trung"],
    }
    _ghi_json_an_toan(thu_muc / "metadata.json", meta)
    _ghi_json_an_toan(thu_muc / "val_eval.json", eval_val)
    print(f"   Đã lưu {model_version} ({thoi_gian}s) → {thu_muc}", file=sys.stderr)
    return eval_val


def huan_luyen_va_so_sanh(
    lua_chon_mo_hinh: str = "all",
    duong_dan_nhan: Path = NHAN_SACH_MAC_DINH,
    split_path: Path | None = SPLIT_MAC_DINH,
    thu_muc_ra: Path = ARTIFACTS_MAC_DINH,
    ty_le_val: float = TY_LE_VAL_MAC_DINH,
    phan_val: int | None = None,
    full_train: bool = False,
    epochs: int = 3,
    batch_size: int = 32,
    grad_accum: int = 1,
    lr_encoder: float = 3e-5,
    lr_head: float = 1e-4,
    max_length: int = 192,
    limit: int | None = None,
    seed: int = SEED_CHIA_VAL,
    thiet_bi: str | None = None,
    so_lan_bootstrap: int = 1000,
    resume: bool = False,
    save_steps: int = 500,
) -> dict:
    dong, thong_tin_nguon = doc_nhan_sach(duong_dan_nhan, split_path=split_path)
    if limit is not None and limit < len(dong):
        dong = dong[:limit]
        thong_tin_nguon["chi_chay_thu_limit"] = limit

    bao_cao_clean = Path(duong_dan_nhan).parent / "bao_cao.json"
    if bao_cao_clean.exists():
        thong_tin_nguon["bao_cao_lam_sach_sha256"] = sha256_tep(bao_cao_clean)

    thu_muc_goc = Path(thu_muc_ra)
    thu_muc_ra = Path(thu_muc_ra)
    if full_train:
        train_rows = dong
        val_rows = []
        thong_tin_chia = {
            "che_do": "full_train",
            "so_binh_luan_train": len(dong),
            "so_video_train": thong_tin_nguon["so_video"],
            "so_binh_luan_val": 0,
            "so_video_val": 0,
            "bo_trung_chu_voi_val": 0,
        }
        if thu_muc_ra.name != "full_train":
            thu_muc_ra = thu_muc_ra / "full_train"
    elif phan_val is not None:
        train_rows, val_rows, thong_tin_chia = chia_theo_phan(dong, phan_val=phan_val)
        ten_fold = f"fold_{phan_val}"
        if thu_muc_ra.name != ten_fold:
            thu_muc_ra = thu_muc_ra / ten_fold
    else:
        train_rows, val_rows, thong_tin_chia = chia_train_val(dong, ty_le_val=ty_le_val, seed=seed)

    nhan_chia = (
        "Full-Train (100%)"
        if full_train
        else (f"Fold {phan_val}/5" if phan_val is not None else f"Val {ty_le_val:.0%}")
    )
    print(
        f"[Dữ liệu - {nhan_chia}] Giữ {len(dong):,} bình luận ({thong_tin_nguon['so_video']:,} video; bỏ video test={thong_tin_nguon['bo_video_test']}) "
        f"→ Train: {len(train_rows):,} ({thong_tin_chia['so_video_train']:,} video) | "
        f"Val: {len(val_rows):,} ({thong_tin_chia['so_video_val']:,} video; khử {thong_tin_chia['bo_trung_chu_voi_val']:,} câu trùng)",
        file=sys.stderr,
    )

    thu_muc_ra.mkdir(parents=True, exist_ok=True)

    bang_so_sanh: list[dict] = []
    if not full_train:
        tep_rule = thu_muc_ra / "rule_v1_1_val_eval.json"
        if resume and tep_rule.exists():
            print("== Dùng lại kết quả luật mốc rule-v1.1 đã lưu (--resume) ==", file=sys.stderr)
            eval_rule = json.loads(tep_rule.read_text(encoding="utf-8"))
        else:
            print("== Chấm luật từ khóa mốc rule-v1.1 trên tập Validation ==", file=sys.stderr)
            eval_rule = danh_gia_toan_dien(
                val_rows, du_doan_luat_moc(val_rows), "rule-v1.1", so_lan_bootstrap=so_lan_bootstrap, seed=seed
            )
            _ghi_json_an_toan(tep_rule, eval_rule)
        bang_so_sanh.append(eval_rule)

    cac_mo_hinh = (
        ["tfidf-lr", "visobert", "phobert"]
        if lua_chon_mo_hinh == "all"
        else [m.strip() for m in lua_chon_mo_hinh.split(",") if m.strip()]
    )

    for mh_ten in cac_mo_hinh:
        if mh_ten == "tfidf-lr":
            tep_lr_eval = thu_muc_ra / "tfidf-lr" / "val_eval.json"
            tep_lr_meta = thu_muc_ra / "tfidf-lr" / "metadata.json"
            if resume and tep_lr_eval.exists() and tep_lr_meta.exists():
                print("== absa-tfidf-lr-v1.0 đã hoàn tất trước đó, cập nhật lại ngưỡng rộng hơn (--resume) ==", file=sys.stderr)
                from .baselines import toi_uu_nguong
                from .data import ma_hoa_nhan

                mh_lr, meta_lr = MoHinhTfidfLR.load(thu_muc_ra / "tfidf-lr")
                prob_val = mh_lr.predict_proba(val_rows)
                dich_val = ma_hoa_nhan(val_rows)
                mh_lr.nguong = toi_uu_nguong(dich_val["kc"], prob_val["kc"], prob_val["lq"])
                eval_lr = danh_gia_toan_dien(
                    val_rows, mh_lr.predict(val_rows), meta_lr["model_version"], so_lan_bootstrap=so_lan_bootstrap, seed=seed
                )
                meta_lr["thresholds"] = mh_lr.nguong
                meta_lr["val_summary"] = {
                    "micro_f1_11_khia_canh": eval_lr["chieu_2"]["micro_11_khia_canh"]["f1"],
                    "macro_f1_11_co_mau": eval_lr["chieu_2"]["macro_f1_11_co_mau"],
                    "joint_44_micro_f1": eval_lr["thai_do"]["joint_44_khia_canh_thai_do"]["f1"],
                    "joint_44_macro_f1": eval_lr["thai_do"]["joint_44_khia_canh_thai_do"]["macro_f1_co_mau"],
                    "macro_f1_thai_do_khi_trung": eval_lr["thai_do"]["macro_f1_thai_do_khi_trung"],
                }
                _ghi_json_an_toan(thu_muc_ra / "tfidf-lr" / "thresholds.json", mh_lr.nguong)
                _ghi_json_an_toan(tep_lr_meta, meta_lr)
                _ghi_json_an_toan(tep_lr_eval, eval_lr)
                bang_so_sanh.append(eval_lr)
            else:
                bang_so_sanh.append(
                    chay_tfidf_lr(
                        train_rows, val_rows, thu_muc_ra, thong_tin_nguon, thong_tin_chia,
                        seed=seed, so_lan_bootstrap=so_lan_bootstrap,
                    )
                )
        else:
            nguong_co_dinh = None
            if full_train:
                nguong_co_dinh, folds_dung = _tinh_nguong_trung_binh_tu_folds(thu_muc_goc, mh_ten.replace("/", "_"))
                print(f"[full-train] Dùng ngưỡng trung bình từ folds {folds_dung} cho {mh_ten}", file=sys.stderr)
            bang_so_sanh.append(
                chay_bert(
                    mh_ten, train_rows, val_rows, thu_muc_ra, thong_tin_nguon, thong_tin_chia,
                    epochs=epochs, batch_size=batch_size, grad_accum=grad_accum,
                    lr_encoder=lr_encoder, lr_head=lr_head, max_length=max_length,
                    seed=seed, thiet_bi=thiet_bi, so_lan_bootstrap=so_lan_bootstrap,
                    resume=resume, save_steps=save_steps, nguong_co_dinh=nguong_co_dinh,
                )
            )

    if full_train:
        return {
            "pipeline_version": ABSA_PIPELINE_VERSION,
            "full_train": True,
            "bang_diem_validation": bang_so_sanh,
        }

    tom_tat = {
        "pipeline_version": ABSA_PIPELINE_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "luu_y": "Điểm trên tập validation nhãn LLM (chia theo cụm video, đã khử trùng câu). Là số liệu minh họa nội bộ cho tới khi chấm trên tập test người gán.",
        "data_source": thong_tin_nguon,
        "split_summary": thong_tin_chia,
        "bang_diem_validation": [
            {
                "ten_mo_hinh": kq["ten_mo_hinh"],
                "chieu_2_11_micro_f1": kq["chieu_2"]["micro_11_khia_canh"]["f1"],
                "chieu_2_11_macro_f1": kq["chieu_2"]["macro_f1_11_co_mau"],
                "chieu_2_14_micro_f1": kq["chieu_2"]["micro_14_nhan"]["f1"],
                "chieu_2_14_macro_f1": kq["chieu_2"]["macro_f1_14_co_mau"],
                "joint_44_micro_f1": kq["thai_do"]["joint_44_khia_canh_thai_do"]["f1"],
                "joint_44_macro_f1": kq["thai_do"]["joint_44_khia_canh_thai_do"]["macro_f1_co_mau"],
                "thai_do_khi_trung_macro_f1": kq["thai_do"]["macro_f1_thai_do_khi_trung"],
                "ktc95_bootstrap_video": kq["ktc95_bootstrap_video"],
                "diem_theo_lat_cat_kho": kq["phan_tich_loi"]["diem_joint_44_theo_lat_cat"],
            }
            for kq in bang_so_sanh
        ],
    }
    _ghi_json_an_toan(thu_muc_ra / "validation_comparison.json", tom_tat)
    return tom_tat


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Huấn luyện và so sánh các mô hình ABSA (Công việc 8, 9)")
    p.add_argument(
        "--model",
        default="visobert",
        help="mô hình cần huấn luyện: tfidf-lr | visobert | phobert | all, hoặc danh sách phẩy (vd tfidf-lr,visobert)",
    )
    p.add_argument("--input", type=Path, default=TRAIN_VALID_MAC_DINH, help="file train_valid.csv (tự giải nén từ zip) hoặc nhan_sach.jsonl")
    p.add_argument("--split", type=Path, default=SPLIT_MAC_DINH, help="file split.json để kiểm tra loại bỏ video test")
    p.add_argument("--output-dir", type=Path, default=ARTIFACTS_MAC_DINH, help="thư mục lưu mô hình và kết quả")
    p.add_argument("--fold", type=int, default=None, choices=[1, 2, 3, 4, 5], help="chọn phần validation (1..5) theo cột `phan` trong train_valid.csv")
    p.add_argument("--full-train", action="store_true", help="huấn luyện trên 100% dữ liệu (không tách val) và dùng ngưỡng trung bình từ các fold")
    p.add_argument("--val-ratio", type=float, default=TY_LE_VAL_MAC_DINH)
    p.add_argument("--epochs", type=int, default=3)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--grad-accum", type=int, default=1)
    p.add_argument("--lr-encoder", type=float, default=3e-5)
    p.add_argument("--lr-head", type=float, default=1e-4)
    p.add_argument("--max-length", type=int, default=192)
    p.add_argument("--bootstrap", type=int, default=1000)
    p.add_argument("--limit", type=int, default=None, help="chỉ đọc N dòng đầu để chạy thử nhanh")
    p.add_argument("--seed", type=int, default=SEED_CHIA_VAL)
    p.add_argument("--device", default=None, help="cuda hoặc cpu (mặc định tự nhận cuda)")
    p.add_argument("--resume", action="store_true", help="tiếp tục từ checkpoint_last.pt (hoặc weights.pt) và bỏ qua mô hình đã huấn luyện xong")
    p.add_argument("--save-steps", type=int, default=500, help="lưu checkpoint_last.pt mỗi N bước trong một epoch (0 để tắt)")
    a = p.parse_args(argv)

    tom_tat = huan_luyen_va_so_sanh(
        lua_chon_mo_hinh=a.model,
        duong_dan_nhan=a.input,
        split_path=a.split,
        thu_muc_ra=a.output_dir,
        ty_le_val=a.val_ratio,
        phan_val=a.fold,
        full_train=a.full_train,
        epochs=a.epochs,
        batch_size=a.batch_size,
        grad_accum=a.grad_accum,
        lr_encoder=a.lr_encoder,
        lr_head=a.lr_head,
        max_length=a.max_length,
        limit=a.limit,
        seed=a.seed,
        thiet_bi=a.device,
        so_lan_bootstrap=a.bootstrap,
        resume=a.resume,
        save_steps=a.save_steps,
    )
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(tom_tat["bang_diem_validation"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())