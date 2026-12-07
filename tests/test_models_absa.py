"""Mục đích: Kiểm thử toàn bộ khung dữ liệu (`train_valid.csv` và JSONL), chia phần 5-fold, chống rò rỉ, chấm validation, mô hình mốc TF-IDF+LR, mô hình BERT đa đầu ra (dùng cấu hình nhỏ chạy offline) và tích hợp suy luận contract v3 bằng câu tự soạn; cập nhật lần cuối: 2026-12-05."""

from __future__ import annotations

import json
from pathlib import Path
import re

import jsonschema
import numpy as np
import pytest

from src.models import run as suy_luan_run
from src.models.absa import KC_KEYS, KC_PAIRS, KC_TO_IDX, PURPOSES
from src.models.absa.baselines import MoHinhTfidfLR, du_doan_luat_moc, toi_uu_nguong
from src.models.absa.data import chia_theo_phan, chia_train_val, doc_nhan_sach, ma_hoa_nhan
from src.models.absa.metrics import danh_gia_toan_dien
from src.models.absa.train import chay_bert, chay_tfidf_lr, du_doan_tu_thu_muc
from src.processing import chuan_hoa, gan_co, lam_sach, tach_menh_de


class _TokenizerGia:
    """Tokenizer từ vựng nhỏ chạy hoàn toàn trong bộ nhớ, không cần tải mạng."""

    pad_token_id = 0

    def __init__(self, vocab_size: int = 256):
        self.vocab_size = vocab_size

    def _ma_hoa_mot(self, a: str, b: str | None, max_length: int) -> dict[str, list[int]]:
        tok_a = [2 + ( abs(hash(w)) % (self.vocab_size - 5) ) for w in re.findall(r"\w+", a.lower())][: max_length - 3]
        ids = [1, *tok_a, 2]
        tti = [0] * len(ids)
        if b:
            con = max(0, max_length - len(ids) - 1)
            tok_b = [2 + ( abs(hash(w)) % (self.vocab_size - 5) ) for w in re.findall(r"\w+", b.lower())][:con]
            ids.extend([*tok_b, 2])
            tti.extend([1] * (len(tok_b) + 1))
        return {"input_ids": ids[:max_length], "attention_mask": [1] * min(len(ids), max_length), "token_type_ids": tti[:max_length]}

    def __call__(self, ds_a: list[str], ds_b: list[str] | None = None, truncation: bool = True, max_length: int = 64, padding: bool = False):
        ket_qua = [
            self._ma_hoa_mot(a, None if ds_b is None else ds_b[i], max_length)
            for i, a in enumerate(ds_a)
        ]
        return {
            "input_ids": [x["input_ids"] for x in ket_qua],
            "attention_mask": [x["attention_mask"] for x in ket_qua],
            "token_type_ids": [x["token_type_ids"] for x in ket_qua],
        }

    def save_pretrained(self, thu_muc: Path) -> None:
        # Không ghi tokenizer giả để khi test nạp lại có thể truyền tokenizer_override hoặc kiểm trực tiếp
        pass


def _tao_ban_ghi(cid: str, vid: str, text: str, lien_quan: str, noi_ve: list[tuple[str, list[str]]],
                 muc_dich: list[str] | None = None, da_dung: str = "khong_ro", la_reply: bool = False, cha: str = "") -> dict:
    return {
        "comment_id": cid,
        "video_id": vid,
        "may_video": "s24u",
        "la_reply": la_reply,
        "binh_luan": text,
        "binh_luan_cha": cha,
        "label_source": "llm",
        "nguon": "gemini-flash",
        "annotator": "gemini-flash",
        "tieng_viet": True,
        "lien_quan": lien_quan,
        "noi_ve": [{"aspect": a, "thai_do": td, "may": None, "so_voi": None, "ben_hon": None} for a, td in noi_ve],
        "muc_dich": muc_dich or ["danh_gia"],
        "da_dung": da_dung,
        "may_nhac": "khong_nhac",
        "ten_may": [],
        "chua_chac": [],
        "ghi_chu": "",
        "may_hong": False,
        "ly_do_may_hong": None,
        "nghi_van": [],
        "da_sua": [],
        "phien_ban_lam_sach": "clean-1.0",
    }


def _bo_du_lieu_gia() -> list[dict]:
    mau = []
    for k in range(1, 7):
        vid = f"vid_{k}"
        mau.extend(
            [
                _tao_ban_ghi(f"c_{k}_1", vid, f"Pin dùng trâu lắm, sạc siêu nhanh đợt {k}", "dien_thoai", [("pin_sac", ["tich_cuc"])]),
                _tao_ban_ghi(f"c_{k}_2", vid, f"Camera chụp đêm mờ, giá lại quá chát tập {k}", "dien_thoai", [("camera", ["tieu_cuc"]), ("gia", ["tieu_cuc"])]),
                _tao_ban_ghi(f"c_{k}_3", vid, f"Máy mình dùng 2 tháng không lag chút nào bản {k}", "dien_thoai", [("hieu_nang", ["tich_cuc"])], muc_dich=["danh_gia"], da_dung="co"),
                _tao_ban_ghi(f"c_{k}_4", vid, f"Tuyệt vời quá, sạc 3 tiếng mới đầy pin luôn số {k}", "dien_thoai", [("pin_sac", ["tieu_cuc"])], muc_dich=["danh_gia", "dua"]),
                _tao_ban_ghi(f"c_{k}_5", vid, f"Màn S24U sáng hơn iPhone 15 Pro Max rõ rệt {k}", "dien_thoai", [("man_hinh", ["so_sanh"])]),
                _tao_ban_ghi(f"c_{k}_6", vid, f"Cảm ơn anh làm video review rất dễ hiểu phần {k}", "ngu_canh", [], muc_dich=["xa_giao"]),
                _tao_ban_ghi(f"c_{k}_7", vid, "Đúng rồi, chụp thiếu sáng bị bệt thật", "dien_thoai", [("camera", ["tieu_cuc"])], muc_dich=["tranh_luan", "danh_gia"], la_reply=True, cha="Con này chụp tối chán lắm"),
            ]
        )
    # Câu mẫu trùng hệt nhau xuất hiện ở nhiều video để kiểm tra khử rò rỉ câu trùng
    mau.append(_tao_ban_ghi("dup_1", "vid_1", "Câu mẫu xin quà giống hệt nhau", "ngu_canh", [], muc_dich=["minigame"]))
    mau.append(_tao_ban_ghi("dup_2", "vid_2", "Câu mẫu xin quà giống hệt nhau", "ngu_canh", [], muc_dich=["minigame"]))
    mau.append(_tao_ban_ghi("dup_3", "vid_6", "Câu mẫu xin quà giống hệt nhau", "ngu_canh", [], muc_dich=["minigame"]))
    return mau


def test_chong_ro_ri_video_test_va_trung_cau(tmp_path: Path):
    ds = _bo_du_lieu_gia()
    tep_nhan = tmp_path / "nhan_sach.jsonl"
    tep_nhan.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ds) + "\n", encoding="utf-8")

    tep_split = tmp_path / "split.json"
    tep_split.write_text(json.dumps({"test_video_ids": ["vid_6"]}), encoding="utf-8")

    giu, tk = doc_nhan_sach(tep_nhan, split_path=tep_split)
    assert tk["bo_video_test"] == 8
    assert all(r["video_id"] != "vid_6" for r in giu)

    tr, va, tk_chia = chia_train_val(giu, ty_le_val=0.25, seed=20261202)
    vid_tr = {r["video_id"] for r in tr}
    vid_va = {r["video_id"] for r in va}
    assert vid_tr and vid_va
    assert vid_tr.isdisjoint(vid_va), "video không được nằm ở cả train và val"

    chu_tr = {r["binh_luan"].lower().strip() for r in tr if not r["la_reply"]}
    chu_va = {r["binh_luan"].lower().strip() for r in va if not r["la_reply"]}
    assert chu_tr.isdisjoint(chu_va), "câu trùng nội dung không được nằm ở cả train và val"
    assert tk_chia["bo_trung_chu_voi_val"] >= 0


def test_tfidf_lr_evaluate_va_suy_luan_contract_v3(tmp_path: Path):
    ds = _bo_du_lieu_gia()
    tr, va, tk_chia = chia_train_val(ds, ty_le_val=0.25, seed=7)

    # 1. Chấm luật mốc
    kq_rule = danh_gia_toan_dien(va, du_doan_luat_moc(va), "rule-v1.1", so_lan_bootstrap=50)
    assert kq_rule["chieu_2"]["micro_11_khia_canh"]["f1"] >= 0.0
    assert set(kq_rule["phan_tich_loi"]["diem_joint_44_theo_lat_cat"]) == {"phu_dinh", "mia_mai_dua", "so_sanh", "reply"}

    # 2. Huấn luyện, lưu và nạp lại TF-IDF + LR
    ra_artifacts = tmp_path / "artifacts"
    eval_lr = chay_tfidf_lr(
        tr, va, ra_artifacts, {"file": "synthetic", "sha256": "0" * 64}, tk_chia, seed=7, so_lan_bootstrap=50
    )
    assert (ra_artifacts / "tfidf-lr" / "metadata.json").exists()
    ten, pred_nap = du_doan_tu_thu_muc(ra_artifacts / "tfidf-lr", va)
    assert ten == "absa-tfidf-lr-v1.0"
    assert pred_nap["kc"].shape == (len(va), len(KC_PAIRS))
    assert eval_lr["so_binh_luan"] == len(va)

    # 3. Tích hợp với src/models/run.py --absa-dir phải ra đúng JSON Schema contract v3
    tep_tang_2 = tmp_path / "processed.jsonl"
    dong_t2 = []
    for idx, text in enumerate(
        [
            "Pin S23 Ultra trâu lắm, chụp đêm hơi mờ.",
            "Máy mình đang dùng sạc nhanh cực kỳ ổn.",
        ]
    ):
        tc = lam_sach(text)
        co = gan_co(tc)
        dong_t2.append(
            {
                "comment_id": f"cm_{idx}",
                "video_id": "vid_t2",
                "parent_id": None,
                "parent_text": None,
                "model": "s23u",
                "source": "youtube",
                "text": text,
                "text_clean": tc,
                "text_norm": chuan_hoa(tc),
                "emojis": [],
                "clauses": tach_menh_de(tc),
                "author_hash": "a" * 64,
                "author_is_creator": False,
                "published_at": "2023-02-10T03:15:00Z",
                "fetched_at": "2023-02-11T00:00:00Z",
                "pipeline_version": "processing-2.0",
                **co,
            }
        )
    tep_tang_2.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in dong_t2) + "\n", encoding="utf-8")

    ra_mention = tmp_path / "aspect_mentions.jsonl"
    man = suy_luan_run.chay(tep_tang_2, ra_mention, absa_dir=ra_artifacts / "tfidf-lr", in_tien_do=False)
    assert man["label_source"] == "model"
    assert man["model_version"] == "absa-tfidf-lr-v1.0"

    schema = json.loads(Path("contracts/aspect-mention.schema.json").read_text(encoding="utf-8"))
    cac_mention = [json.loads(d) for d in ra_mention.read_text(encoding="utf-8").splitlines() if d.strip()]
    mention_ids = [m["mention_id"] for m in cac_mention]
    assert len(mention_ids) == len(set(mention_ids)), "mention_id không được trùng"
    for m in cac_mention:
        jsonschema.validate(m, schema)


def test_bert_absa_da_dau_ra_offline(tmp_path: Path):
    torch = pytest.importorskip("torch")
    if not hasattr(torch, "nn"):
        pytest.skip("torch chưa được cài đầy đủ")
    transformers = pytest.importorskip("transformers")
    BertConfig = transformers.BertConfig
    from src.models.absa.bert_model import MultiTaskBertABSA, huan_luyen_bert

    ds = _bo_du_lieu_gia()
    tr, va, _ = chia_train_val(ds, ty_le_val=0.25, seed=11)
    cfg_nho = BertConfig(
        vocab_size=256,
        hidden_size=32,
        num_hidden_layers=1,
        num_attention_heads=4,
        intermediate_size=64,
        max_position_embeddings=128,
    )
    tok_gia = _TokenizerGia(vocab_size=256)
    ra_bert = tmp_path / "tiny_bert"

    kq = huan_luyen_bert(
        train_rows=tr,
        val_rows=va,
        thu_muc_ra=ra_bert,
        backbone="tiny-bert",
        epochs=2,
        batch_size=8,
        max_length=48,
        thiet_bi="cpu",
        tokenizer_override=tok_gia,
        config_override=cfg_nho,
    )
    assert kq["epoch_tot_nhat"] in (1, 2)
    assert (ra_bert / "weights.pt").exists()
    assert (ra_bert / "thresholds.json").exists()

    # Kiểm tra nạp lại state_dict khớp tuyệt đối
    mh_nap = MultiTaskBertABSA(cfg_nho, tu_pretrained=False)
    import torch

    mh_nap.load_state_dict(torch.load(ra_bert / "weights.pt", map_location="cpu", weights_only=True))
    out = mh_nap(torch.ones((2, 10), dtype=torch.long), torch.ones((2, 10), dtype=torch.long))
    assert out["kc"].shape == (2, len(KC_PAIRS))
    assert out["lq"].shape == (2, 5)

    # Kiểm tra dừng giữa chừng (giữ checkpoint_last.pt sau epoch 1) rồi chạy tiếp tới epoch 2 bằng resume=True
    ra_resume = tmp_path / "resume_bert"
    kq1 = huan_luyen_bert(
        train_rows=tr,
        val_rows=va,
        thu_muc_ra=ra_resume,
        backbone="tiny-bert",
        epochs=1,
        batch_size=4,
        max_length=48,
        thiet_bi="cpu",
        save_steps=2,
        xoa_ckpt_khi_xong=False,
        tokenizer_override=tok_gia,
        config_override=cfg_nho,
    )
    assert (ra_resume / "checkpoint_last.pt").exists()
    assert len(kq1["lich_su"]) == 1

    kq2 = huan_luyen_bert(
        train_rows=tr,
        val_rows=va,
        thu_muc_ra=ra_resume,
        backbone="tiny-bert",
        epochs=2,
        batch_size=4,
        max_length=48,
        thiet_bi="cpu",
        resume=True,
        save_steps=2,
        xoa_ckpt_khi_xong=True,
        tokenizer_override=tok_gia,
        config_override=cfg_nho,
    )
    assert len(kq2["lich_su"]) == 2
    assert [d["epoch"] for d in kq2["lich_su"]] == [1, 2]
    assert not (ra_resume / "checkpoint_last.pt").exists()


def test_doc_train_valid_csv_va_chia_5_phan(tmp_path: Path):
    import csv

    ds = _bo_du_lieu_gia()
    tep_csv = tmp_path / "train_valid.csv"
    cot = [
        "comment_id", "video_id", "phan", "may_video", "la_reply", "binh_luan", "binh_luan_cha",
        "nguon", "tieng_viet", "lien_quan", "da_dung", "nghi_van",
        *(f"md__{m}" for m in PURPOSES),
        *(f"kc__{k}" for k in KC_KEYS),
    ]
    with open(tep_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        for idx, r in enumerate(ds):
            phan = (idx % 5) + 1
            dong_csv = {
                "comment_id": r["comment_id"],
                "video_id": r["video_id"],
                "phan": str(phan),
                "may_video": r["may_video"],
                "la_reply": "1" if r["la_reply"] else "0",
                "binh_luan": r["binh_luan"],
                "binh_luan_cha": r["binh_luan_cha"],
                "nguon": r["nguon"],
                "tieng_viet": "1",
                "lien_quan": r["lien_quan"],
                "da_dung": r["da_dung"],
                "nghi_van": "",
            }
            for m in PURPOSES:
                dong_csv[f"md__{m}"] = "1" if m in r["muc_dich"] else "0"
            cap_co = {(p["aspect"], t) for p in r["noi_ve"] for t in p["thai_do"]}
            for k in KC_KEYS:
                a, t = k.split("__", 1)
                dong_csv[f"kc__{k}"] = "1" if (a, t) in cap_co else "0"
            w.writerow(dong_csv)

    tep_split = tmp_path / "split.json"
    tep_split.write_text(json.dumps({"test_video_ids": ["vid_6"]}), encoding="utf-8")

    giu, tk = doc_nhan_sach(tep_csv, split_path=tep_split)
    assert tk["dinh_dang"] == "csv"
    assert all(r["video_id"] != "vid_6" for r in giu)

    tr, va, tk_phan = chia_theo_phan(giu, phan_val=1)
    assert tk_phan["phan_val"] == 1
    assert all(r["phan"] == 1 for r in va)
    assert all(r["phan"] != 1 for r in tr)
