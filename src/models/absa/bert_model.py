"""Mục đích: Mô hình BERT tiếng Việt nhiều đầu ra (ViSoBERT / PhoBERT) cho bài toán ABSA cấp bình luận, kèm vòng lặp huấn luyện mixed-precision, tối ưu ngưỡng trên validation, hỗ trợ full-train và lưu/nạp checkpoint an toàn (Công việc 8, 9; docs/4-mo-hinh/dac-ta.md mục 6); cập nhật lần cuối: 2026-12-05."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.utils.data import BatchSampler, DataLoader, Dataset
from transformers import AutoConfig, AutoModel, AutoTokenizer, PretrainedConfig

from .metrics import cham_chieu_2, cham_thai_do, kc_sang_khia_canh

from . import (
    BACKBONE_ALIASES,
    KC_PAIRS,
    PURPOSES,
    RELEVANCE,
)
from .baselines import ap_nguong, toi_uu_nguong
from .data import cap_van_ban, ma_hoa_nhan, tao_ham_tach_tu


def can_tach_tu_cho_backbone(ten_backbone: str) -> bool:
    """PhoBERT cần tách từ tiếng Việt (ghép dấu `_`) trước khi đưa vào tokenizer; ViSoBERT dùng SentencePiece không cần."""
    ten = ten_backbone.lower()
    return "phobert" in ten


class MultiTaskBertABSA(nn.Module):
    """Kiến trúc BERT chia sẻ bộ mã hóa văn bản, dự đoán đồng thời 56 đầu ra `(aspect, sentiment)` và các chiều phụ.

    Ghép `[CLS]` và trung bình có mặt nạ (`mean_pool`) của các token để vừa nắm ý toàn cục (chiều 1, mục đích),
    vừa không bỏ sót các khía cạnh nằm ở cuối bình luận dài.
    """

    def __init__(
        self,
        backbone_name_or_config: str | PretrainedConfig,
        dropout: float = 0.2,
        tu_pretrained: bool = True,
    ):
        super().__init__()
        if isinstance(backbone_name_or_config, PretrainedConfig):
            self.encoder = AutoModel.from_config(backbone_name_or_config)
            hidden_size = backbone_name_or_config.hidden_size
        elif tu_pretrained:
            self.encoder = AutoModel.from_pretrained(backbone_name_or_config)
            hidden_size = self.encoder.config.hidden_size
        else:
            cfg = AutoConfig.from_pretrained(backbone_name_or_config)
            self.encoder = AutoModel.from_config(cfg)
            hidden_size = cfg.hidden_size

        feat_dim = hidden_size * 2
        self.norm = nn.LayerNorm(feat_dim)
        self.drop = nn.Dropout(dropout)
        self.head_kc = nn.Linear(feat_dim, len(KC_PAIRS))
        self.head_lq = nn.Linear(feat_dim, len(RELEVANCE))
        self.head_md = nn.Linear(feat_dim, len(PURPOSES))
        self.head_dd = nn.Linear(feat_dim, 1)
        self.head_tv = nn.Linear(feat_dim, 1)

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
        token_type_ids: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        kwargs: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if token_type_ids is not None and getattr(self.encoder.config, "type_vocab_size", 0) > 1:
            kwargs["token_type_ids"] = token_type_ids
        out = self.encoder(**kwargs)
        seq = out.last_hidden_state
        cls_vec = seq[:, 0, :]
        mask = attention_mask.unsqueeze(-1).to(seq.dtype)
        mean_vec = (seq * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
        chung = self.drop(self.norm(torch.cat([cls_vec, mean_vec], dim=-1)))
        return {
            "kc": self.head_kc(chung),
            "lq": self.head_lq(chung),
            "md": self.head_md(chung),
            "dd": self.head_dd(chung).squeeze(-1),
            "tv": self.head_tv(chung).squeeze(-1),
        }


class TapDuLieuABSA(Dataset):
    """Dataset tiền mã hóa token một lần trong RAM để các epoch trên GPU không bị nghẽn CPU."""

    def __init__(
        self,
        dong: list[dict],
        tokenizer: Any,
        max_length: int = 192,
        tach_tu: bool = False,
        co_nhan: bool = True,
    ):
        self.so_luong = len(dong)
        ham_tach = tao_ham_tach_tu(tach_tu)
        cap = [cap_van_ban(r, ham_tach) for r in dong]
        ds_chinh = [c[0] for c in cap]
        ds_cha = [c[1] for c in cap]

        # Mã hóa theo lô nhanh bằng Rust tokenizer (hoặc Python tokenizer như PhoBERT)
        self.encodings: list[dict[str, list[int]]] = []
        co_lo = 4096
        for start in range(0, len(dong), co_lo):
            sub_a = ds_chinh[start : start + co_lo]
            sub_b = ds_cha[start : start + co_lo]
            idx_ko_cha = [i for i, b in enumerate(sub_b) if b is None]
            idx_co_cha = [i for i, b in enumerate(sub_b) if b is not None]
            ket_qua_lo: list[dict[str, list[int]] | None] = [None] * len(sub_a)
            if idx_ko_cha:
                enc0 = tokenizer(
                    [sub_a[i] for i in idx_ko_cha],
                    truncation=True,
                    max_length=max_length,
                    padding=False,
                )
                for k, vi_tri in enumerate(idx_ko_cha):
                    ket_qua_lo[vi_tri] = {ten: enc0[ten][k] for ten in enc0}
            if idx_co_cha:
                enc1 = tokenizer(
                    [sub_a[i] for i in idx_co_cha],
                    [sub_b[i] for i in idx_co_cha],
                    truncation=True,
                    max_length=max_length,
                    padding=False,
                )
                for k, vi_tri in enumerate(idx_co_cha):
                    ket_qua_lo[vi_tri] = {ten: enc1[ten][k] for ten in enc1}
            self.encodings.extend(x for x in ket_qua_lo if x is not None)

        self.dich = ma_hoa_nhan(dong) if co_nhan else None

    def __len__(self) -> int:
        return self.so_luong

    def __getitem__(self, i: int) -> dict[str, Any]:
        muc: dict[str, Any] = dict(self.encodings[i])
        if self.dich is not None:
            muc["kc"] = self.dich["kc"][i]
            muc["lq"] = self.dich["lq"][i]
            muc["md"] = self.dich["md"][i]
            muc["dd"] = self.dich["dd"][i]
            muc["tv"] = self.dich["tv"][i]
            muc["sw"] = self.dich["sample_weight"][i]
        return muc


class BatchSamplerTheoDoDai(BatchSampler):
    """Nhóm theo độ dài trong từng cửa sổ ngẫu nhiên (tương đương `group_by_length=True` của Trainer) để giảm đệm thừa."""

    def __init__(self, do_dai: list[int], batch_size: int, seed: int = 42):
        self.do_dai = do_dai
        self.batch_size = batch_size
        self.seed = seed
        self.so_lan_lap = 0

    def __iter__(self):
        rng = np.random.default_rng(self.seed + self.so_lan_lap)
        self.so_lan_lap += 1
        chi_so = rng.permutation(len(self.do_dai)).tolist()
        cua_so = self.batch_size * 32
        cac_lo: list[list[int]] = []
        for s in range(0, len(chi_so), cua_so):
            cum = sorted(chi_so[s : s + cua_so], key=lambda idx: self.do_dai[idx], reverse=True)
            for b in range(0, len(cum), self.batch_size):
                cac_lo.append(cum[b : b + self.batch_size])
        thu_tu_lo = rng.permutation(len(cac_lo)).tolist()
        for idx_lo in thu_tu_lo:
            yield cac_lo[idx_lo]

    def __len__(self) -> int:
        return math.ceil(len(self.do_dai) / self.batch_size)


def tao_ham_gom_lo(pad_token_id: int):
    """Đệm động (`dynamic padding`) theo câu dài nhất trong từng batch để tăng tốc GPU 3–4 lần."""

    def _gom(batch: list[dict[str, Any]]) -> dict[str, torch.Tensor]:
        max_len = max(len(x["input_ids"]) for x in batch)
        n = len(batch)
        input_ids = torch.full((n, max_len), pad_token_id, dtype=torch.long)
        attention_mask = torch.zeros((n, max_len), dtype=torch.long)
        co_type = "token_type_ids" in batch[0]
        token_type_ids = torch.zeros((n, max_len), dtype=torch.long) if co_type else None

        for i, x in enumerate(batch):
            l = len(x["input_ids"])
            input_ids[i, :l] = torch.tensor(x["input_ids"], dtype=torch.long)
            attention_mask[i, :l] = torch.tensor(x["attention_mask"], dtype=torch.long)
            if co_type and token_type_ids is not None:
                token_type_ids[i, :l] = torch.tensor(x["token_type_ids"], dtype=torch.long)

        ra: dict[str, torch.Tensor] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if token_type_ids is not None:
            ra["token_type_ids"] = token_type_ids
        if "kc" in batch[0]:
            ra["kc"] = torch.tensor(np.stack([x["kc"] for x in batch]), dtype=torch.float32)
            ra["lq"] = torch.tensor([x["lq"] for x in batch], dtype=torch.long)
            ra["md"] = torch.tensor(np.stack([x["md"] for x in batch]), dtype=torch.float32)
            ra["dd"] = torch.tensor([x["dd"] for x in batch], dtype=torch.float32)
            ra["tv"] = torch.tensor([x["tv"] for x in batch], dtype=torch.float32)
            ra["sw"] = torch.tensor([x["sw"] for x in batch], dtype=torch.float32)
        return ra

    return _gom


def tinh_pos_weight(kc_targets: np.ndarray, mu: float = 0.30, tran: float = 5.0) -> torch.Tensor:
    """Trọng số dương giảm chấn `(N_neg / max(N_pos, 1)) ** mu` để khía cạnh hiếm có gradient rõ mà không nổ FP."""
    n = float(len(kc_targets))
    pos = kc_targets.sum(axis=0).astype(np.float64)
    neg = np.maximum(n - pos, 1.0)
    ty_so = np.where(pos > 0, (neg / np.maximum(pos, 1.0)) ** mu, 1.0)
    return torch.tensor(np.clip(ty_so, 1.0, tran), dtype=torch.float32)


@torch.no_grad()
def suy_luan_xac_suat_bert(
    model: MultiTaskBertABSA,
    loader: DataLoader,
    device: torch.device,
    dung_amp: bool = True,
) -> dict[str, np.ndarray]:
    model.eval()
    ds_kc, ds_lq, ds_md, ds_dd, ds_tv = [], [], [], [], []
    amp_dtype = torch.bfloat16 if (device.type == "cuda" and torch.cuda.is_bf16_supported()) else torch.float16
    for batch in loader:
        inp = batch["input_ids"].to(device, non_blocking=True)
        att = batch["attention_mask"].to(device, non_blocking=True)
        tti = batch["token_type_ids"].to(device, non_blocking=True) if "token_type_ids" in batch else None
        with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=(dung_amp and device.type == "cuda")):
            out = model(inp, att, tti)
        ds_kc.append(torch.sigmoid(out["kc"]).float().cpu().numpy())
        ds_lq.append(torch.softmax(out["lq"], dim=-1).float().cpu().numpy())
        ds_md.append(torch.sigmoid(out["md"]).float().cpu().numpy())
        ds_dd.append(torch.sigmoid(out["dd"]).float().cpu().numpy())
        ds_tv.append(torch.sigmoid(out["tv"]).float().cpu().numpy())

    if not ds_kc:
        return {
            "kc": np.zeros((0, len(KC_PAIRS)), dtype=np.float32),
            "lq": np.zeros((0, len(RELEVANCE)), dtype=np.float32),
            "md": np.zeros((0, len(PURPOSES)), dtype=np.float32),
            "dd": np.zeros(0, dtype=np.float32),
            "tv": np.zeros(0, dtype=np.float32),
        }
    return {
        "kc": np.concatenate(ds_kc, axis=0),
        "lq": np.concatenate(ds_lq, axis=0),
        "md": np.concatenate(ds_md, axis=0),
        "dd": np.concatenate(ds_dd, axis=0),
        "tv": np.concatenate(ds_tv, axis=0),
    }


def _luu_checkpoint_an_toan(obj: Any, duong_dan: Path) -> None:
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    tam = duong_dan.with_name(duong_dan.name + ".tam")
    torch.save(obj, tam)
    os.replace(tam, duong_dan)


def huan_luyen_bert(
    train_rows: list[dict],
    val_rows: list[dict],
    thu_muc_ra: Path,
    backbone: str = "visobert",
    epochs: int = 3,
    batch_size: int = 32,
    grad_accum: int = 1,
    lr_encoder: float = 3e-5,
    lr_head: float = 1e-4,
    weight_decay: float = 0.01,
    max_length: int = 192,
    dropout: float = 0.2,
    seed: int = 20261202,
    thiet_bi: str | None = None,
    resume: bool = False,
    save_steps: int = 500,
    xoa_ckpt_khi_xong: bool = True,
    nguong_co_dinh: dict | None = None,
    tokenizer_override: Any = None,
    config_override: PretrainedConfig | None = None,
) -> dict:
    """Huấn luyện mô hình BERT đa đầu ra, lưu bản tốt nhất theo điểm validation (hoặc lưu cuối mỗi epoch khi full-train)."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    ten_hf = BACKBONE_ALIASES.get(backbone, backbone)
    tach_tu = can_tach_tu_cho_backbone(ten_hf)
    device = torch.device(thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu"))

    print(
        f"[BERT-ABSA] Backbone={ten_hf} | tach_tu={tach_tu} | device={device} "
        f"({torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'})",
        file=sys.stderr,
    )
    t_tok = time.time()
    tokenizer = tokenizer_override or AutoTokenizer.from_pretrained(ten_hf)
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else 0

    co_val = len(val_rows) > 0
    ds_train = TapDuLieuABSA(train_rows, tokenizer, max_length=max_length, tach_tu=tach_tu, co_nhan=True)
    ds_val = TapDuLieuABSA(val_rows, tokenizer, max_length=max_length, tach_tu=tach_tu, co_nhan=True) if co_val else None
    print(
        f"[BERT-ABSA] Đã mã hóa token train={len(ds_train):,}, val={len(ds_val) if ds_val else 0:,} trong {time.time() - t_tok:.1f}s",
        file=sys.stderr,
    )

    gom_lo = tao_ham_gom_lo(pad_id)
    do_dai_tr = [len(x["input_ids"]) for x in ds_train.encodings]
    train_loader = DataLoader(
        ds_train,
        batch_sampler=BatchSamplerTheoDoDai(do_dai_tr, batch_size=batch_size, seed=seed),
        collate_fn=gom_lo,
        pin_memory=(device.type == "cuda"),
    )
    thu_tu_val: list[int] = []
    val_loader_nhanh = None
    if co_val and ds_val is not None:
        do_dai_val = [len(x["input_ids"]) for x in ds_val.encodings]
        thu_tu_val = sorted(range(len(ds_val)), key=lambda idx: do_dai_val[idx])
        val_batches = [thu_tu_val[i : i + batch_size * 2] for i in range(0, len(thu_tu_val), batch_size * 2)]
        val_loader_nhanh = DataLoader(
            ds_val,
            batch_sampler=val_batches,
            collate_fn=gom_lo,
            pin_memory=(device.type == "cuda"),
        )

    if config_override is not None:
        model = MultiTaskBertABSA(config_override, dropout=dropout, tu_pretrained=False)
    else:
        model = MultiTaskBertABSA(ten_hf, dropout=dropout, tu_pretrained=True)
    model.to(device)

    assert ds_train.dich is not None
    if co_val:
        assert ds_val is not None and ds_val.dich is not None

    pos_w = tinh_pos_weight(ds_train.dich["kc"]).to(device)
    bce_kc = nn.BCEWithLogitsLoss(pos_weight=pos_w, reduction="none")
    ce_lq = nn.CrossEntropyLoss(reduction="none")
    bce_md = nn.BCEWithLogitsLoss(reduction="none")
    bce_don = nn.BCEWithLogitsLoss(reduction="none")

    tham_so_enc = list(model.encoder.parameters())
    id_enc = {id(p) for p in tham_so_enc}
    tham_so_head = [p for p in model.parameters() if id(p) not in id_enc]
    optimizer = torch.optim.AdamW(
        [
            {"params": tham_so_enc, "lr": lr_encoder, "weight_decay": weight_decay},
            {"params": tham_so_head, "lr": lr_head, "weight_decay": weight_decay},
        ]
    )

    tong_buoc = max(1, math.ceil(len(train_loader) / max(1, grad_accum)) * epochs)
    buoc_warmup = max(1, int(0.08 * tong_buoc))

    def _he_so_lr(buoc: int) -> float:
        if buoc < buoc_warmup:
            return float(buoc + 1) / float(buoc_warmup)
        tien_do = float(buoc - buoc_warmup) / float(max(1, tong_buoc - buoc_warmup))
        return max(0.05, 0.5 * (1.0 + math.cos(math.pi * tien_do)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, _he_so_lr)

    dung_amp = device.type == "cuda"
    ho_tro_bf16 = dung_amp and torch.cuda.is_bf16_supported()
    amp_dtype = torch.bfloat16 if ho_tro_bf16 else torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=(dung_amp and not ho_tro_bf16))

    thu_muc_ra = Path(thu_muc_ra)
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    tep_ckpt = thu_muc_ra / "checkpoint_last.pt"
    tep_weights = thu_muc_ra / "weights.pt"

    lich_su: list[dict] = []
    diem_tot_nhat = -1.0
    nguong_tot_nhat: dict = nguong_co_dinh or {"nguong_kc": [0.5] * len(KC_PAIRS), "nguong_dien_thoai": 0.0}
    epoch_tot_nhat = 0
    ep_bat_dau = 1
    buoc_bo_qua_ep_dau = 0
    tong_loss_khoi_phuc = 0.0
    so_mau_khoi_phuc = 0

    if resume and tep_ckpt.exists():
        ckpt = torch.load(tep_ckpt, map_location="cpu", weights_only=False)
        model.load_state_dict(ckpt["model"])
        optimizer.load_state_dict(ckpt["optimizer"])
        scheduler.load_state_dict(ckpt["scheduler"])
        if scaler.is_enabled() and ckpt.get("scaler"):
            scaler.load_state_dict(ckpt["scaler"])
        lich_su = list(ckpt.get("lich_su") or [])
        diem_tot_nhat = float(ckpt.get("diem_tot_nhat", -1.0))
        nguong_tot_nhat = dict(ckpt.get("nguong_tot_nhat") or nguong_tot_nhat)
        epoch_tot_nhat = int(ckpt.get("epoch_tot_nhat", 0))
        if ckpt.get("hoan_tat_epoch", False):
            ep_bat_dau = int(ckpt["epoch"]) + 1
        else:
            ep_bat_dau = int(ckpt["epoch"])
            buoc_bo_qua_ep_dau = int(ckpt.get("step_idx", 0))
            tong_loss_khoi_phuc = float(ckpt.get("tong_loss", 0.0))
            so_mau_khoi_phuc = int(ckpt.get("so_mau", 0))
        print(
            f"[BERT-ABSA] Khôi phục từ checkpoint_last.pt → tiếp tục từ Epoch {ep_bat_dau}/{epochs}, "
            f"bước {buoc_bo_qua_ep_dau + 1}/{len(train_loader)}",
            file=sys.stderr,
        )
    elif resume and tep_weights.exists():
        state_cu = torch.load(tep_weights, map_location="cpu", weights_only=True)
        model.load_state_dict(state_cu)
        if (thu_muc_ra / "thresholds.json").exists():
            nguong_tot_nhat = json.loads((thu_muc_ra / "thresholds.json").read_text(encoding="utf-8"))
        so_buoc_1_ep = max(1, math.ceil(len(train_loader) / max(1, grad_accum)))
        for _ in range(so_buoc_1_ep):
            scheduler.step()
        ep_bat_dau = 2
        epoch_tot_nhat = 1
        print(
            f"[BERT-ABSA] Khôi phục trọng số Epoch 1 có sẵn từ {tep_weights.name} → tiếp tục từ Epoch {ep_bat_dau}/{epochs}",
            file=sys.stderr,
        )

    for ep in range(1, epochs + 1):
        if ep < ep_bat_dau:
            _ = list(iter(train_loader.batch_sampler))
            continue

        model.train()
        t_ep = time.time()
        bo_qua = buoc_bo_qua_ep_dau if ep == ep_bat_dau else 0
        tong_loss = tong_loss_khoi_phuc if ep == ep_bat_dau else 0.0
        so_mau = so_mau_khoi_phuc if ep == ep_bat_dau else 0
        optimizer.zero_grad(set_to_none=True)

        for step_idx, batch in enumerate(train_loader, start=1):
            if step_idx <= bo_qua:
                continue
            inp = batch["input_ids"].to(device, non_blocking=True)
            att = batch["attention_mask"].to(device, non_blocking=True)
            tti = batch["token_type_ids"].to(device, non_blocking=True) if "token_type_ids" in batch else None
            y_kc = batch["kc"].to(device, non_blocking=True)
            y_lq = batch["lq"].to(device, non_blocking=True)
            y_md = batch["md"].to(device, non_blocking=True)
            y_dd = batch["dd"].to(device, non_blocking=True)
            y_tv = batch["tv"].to(device, non_blocking=True)
            sw = batch["sw"].to(device, non_blocking=True)

            with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=dung_amp):
                out = model(inp, att, tti)
                l_kc = 8.0 * (bce_kc(out["kc"], y_kc).mean(dim=1) * sw).mean()
                l_lq = (ce_lq(out["lq"], y_lq) * sw).mean()
                l_md = (bce_md(out["md"], y_md).mean(dim=1) * sw).mean()
                l_dd = (bce_don(out["dd"], y_dd) * sw).mean()
                l_tv = (bce_don(out["tv"], y_tv) * sw).mean()
                loss = (l_kc + 0.40 * l_lq + 0.25 * l_md + 0.15 * l_dd + 0.10 * l_tv) / max(1, grad_accum)

            if scaler.is_enabled():
                scaler.scale(loss).backward()
            else:
                loss.backward()

            bs = inp.size(0)
            tong_loss += float(loss.item()) * max(1, grad_accum) * bs
            so_mau += bs

            if step_idx % max(1, grad_accum) == 0 or step_idx == len(train_loader):
                if scaler.is_enabled():
                    scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                if scaler.is_enabled():
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)

            if save_steps > 0 and step_idx % save_steps == 0 and step_idx < len(train_loader):
                _luu_checkpoint_an_toan(
                    {
                        "epoch": ep,
                        "step_idx": step_idx,
                        "hoan_tat_epoch": False,
                        "tong_loss": tong_loss,
                        "so_mau": so_mau,
                        "model": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                        "optimizer": optimizer.state_dict(),
                        "scheduler": scheduler.state_dict(),
                        "scaler": scaler.state_dict() if scaler.is_enabled() else None,
                        "lich_su": lich_su,
                        "diem_tot_nhat": diem_tot_nhat,
                        "nguong_tot_nhat": nguong_tot_nhat,
                        "epoch_tot_nhat": epoch_tot_nhat,
                    },
                    tep_ckpt,
                )

            if step_idx % 500 == 0 or step_idx == len(train_loader):
                print(
                    f"  Epoch {ep}/{epochs} | step {step_idx:,}/{len(train_loader):,} | "
                    f"loss={tong_loss / max(1, so_mau):.4f} | {time.time() - t_ep:.0f}s",
                    file=sys.stderr,
                )

        if co_val and val_loader_nhanh is not None and ds_val is not None and ds_val.dich is not None:
            prob_val_sx = suy_luan_xac_suat_bert(model, val_loader_nhanh, device, dung_amp=dung_amp)
            nghich_dao = np.argsort(np.asarray(thu_tu_val, dtype=np.int64))
            prob_val = {k: v[nghich_dao] for k, v in prob_val_sx.items()}
            nguong_ep = toi_uu_nguong(ds_val.dich["kc"], prob_val["kc"], prob_val["lq"])
            kc_val_bin = ap_nguong(prob_val["kc"], nguong_ep, prob_val["lq"])
            c2_val = cham_chieu_2(ds_val.dich["aspect"], kc_sang_khia_canh(kc_val_bin))
            td_val = cham_thai_do((ds_val.dich["kc"] > 0.5).astype(np.int32), kc_val_bin)

            j44 = td_val["joint_44_khia_canh_thai_do"]
            diem_ep = 0.5 * float(j44["f1"]) + 0.5 * float(j44["macro_f1_co_mau"])
            dong_ls = {
                "epoch": ep,
                "train_loss": round(tong_loss / max(1, so_mau), 5),
                "thoi_gian_giay": round(time.time() - t_ep, 1),
                "val_11_khia_canh_micro_f1": c2_val["micro_11_khia_canh"]["f1"],
                "val_11_khia_canh_macro_f1": c2_val["macro_f1_11_co_mau"],
                "val_joint_44_micro_f1": j44["f1"],
                "val_joint_44_macro_f1": j44["macro_f1_co_mau"],
                "val_chon_checkpoint": round(diem_ep, 4),
            }
            lich_su.append(dong_ls)
            print(
                f"== Kết thúc Epoch {ep}: loss={dong_ls['train_loss']:.4f} | "
                f"Val KC(11) Micro={dong_ls['val_11_khia_canh_micro_f1']:.4f} Macro={dong_ls['val_11_khia_canh_macro_f1']:.4f} | "
                f"Val Joint(44) Micro={dong_ls['val_joint_44_micro_f1']:.4f} Macro={dong_ls['val_joint_44_macro_f1']:.4f}",
                file=sys.stderr,
            )
            luu_ban_nay = diem_ep >= diem_tot_nhat
        else:
            diem_ep = 0.0
            nguong_ep = nguong_co_dinh or {"nguong_kc": [0.5] * len(KC_PAIRS), "nguong_dien_thoai": 0.0}
            dong_ls = {
                "epoch": ep,
                "train_loss": round(tong_loss / max(1, so_mau), 5),
                "thoi_gian_giay": round(time.time() - t_ep, 1),
                "che_do": "full_train",
            }
            lich_su.append(dong_ls)
            print(
                f"== Kết thúc Epoch {ep}/{epochs} (full-train): loss={dong_ls['train_loss']:.4f} | {dong_ls['thoi_gian_giay']}s",
                file=sys.stderr,
            )
            luu_ban_nay = True

        if luu_ban_nay:
            diem_tot_nhat = diem_ep
            nguong_tot_nhat = nguong_ep
            epoch_tot_nhat = ep
            state_cpu = {k: v.detach().cpu() for k, v in model.state_dict().items()}
            _luu_checkpoint_an_toan(state_cpu, tep_weights)
            model.encoder.config.save_pretrained(thu_muc_ra / "encoder_config")
            if hasattr(tokenizer, "save_pretrained"):
                tokenizer.save_pretrained(thu_muc_ra / "tokenizer")
            tam_ng = thu_muc_ra / "thresholds.json.tam"
            tam_ng.write_text(json.dumps(nguong_tot_nhat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tam_ng, thu_muc_ra / "thresholds.json")

        _luu_checkpoint_an_toan(
            {
                "epoch": ep,
                "step_idx": len(train_loader),
                "hoan_tat_epoch": True,
                "tong_loss": 0.0,
                "so_mau": 0,
                "model": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict(),
                "scaler": scaler.state_dict() if scaler.is_enabled() else None,
                "lich_su": lich_su,
                "diem_tot_nhat": diem_tot_nhat,
                "nguong_tot_nhat": nguong_tot_nhat,
                "epoch_tot_nhat": epoch_tot_nhat,
            },
            tep_ckpt,
        )

    if xoa_ckpt_khi_xong and tep_ckpt.exists():
        tep_ckpt.unlink(missing_ok=True)

    return {
        "backbone": ten_hf,
        "tach_tu": tach_tu,
        "device": str(device),
        "amp_dtype": str(amp_dtype) if dung_amp else "fp32",
        "epoch_tot_nhat": epoch_tot_nhat,
        "diem_val_tot_nhat": round(diem_tot_nhat, 4),
        "nguong": nguong_tot_nhat,
        "lich_su": lich_su,
    }


class BoSuyLuanBertABSA:
    """Bộ nạp mô hình BERT đã lưu trong `artifacts/absa/<tên>` để chấm điểm hoặc chạy suy luận theo lô."""

    def __init__(self, thu_muc: Path, thiet_bi: str | None = None, batch_size: int = 64):
        self.thu_muc = Path(thu_muc)
        self.meta = json.loads((self.thu_muc / "metadata.json").read_text(encoding="utf-8"))
        tep_nguong = self.thu_muc / "thresholds.json"
        self.nguong = (
            json.loads(tep_nguong.read_text(encoding="utf-8"))
            if tep_nguong.exists()
            else {"nguong_kc": [0.5] * len(KC_PAIRS), "nguong_dien_thoai": 0.0}
        )
        self.max_length = int(self.meta.get("hyperparameters", {}).get("max_length", 192))
        self.tach_tu = bool(self.meta.get("tach_tu", False))
        self.batch_size = batch_size
        self.device = torch.device(thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu"))

        tok_dir = self.thu_muc / "tokenizer"
        self.tokenizer = AutoTokenizer.from_pretrained(tok_dir if tok_dir.exists() else self.meta["backbone"])
        cfg = AutoConfig.from_pretrained(self.thu_muc / "encoder_config")
        dropout = float(self.meta.get("hyperparameters", {}).get("dropout", 0.2))
        self.model = MultiTaskBertABSA(cfg, dropout=dropout, tu_pretrained=False)
        state = torch.load(self.thu_muc / "weights.pt", map_location="cpu", weights_only=True)
        self.model.load_state_dict(state)
        self.model.to(self.device)
        self.model.eval()

    def predict_proba(self, rows: list[dict]) -> dict[str, np.ndarray]:
        if not rows:
            return {
                "kc": np.zeros((0, len(KC_PAIRS)), dtype=np.float32),
                "lq": np.zeros((0, len(RELEVANCE)), dtype=np.float32),
                "md": np.zeros((0, len(PURPOSES)), dtype=np.float32),
                "dd": np.zeros(0, dtype=np.float32),
                "tv": np.zeros(0, dtype=np.float32),
            }
        pad_id = self.tokenizer.pad_token_id if self.tokenizer.pad_token_id is not None else 0
        ds = TapDuLieuABSA(rows, self.tokenizer, max_length=self.max_length, tach_tu=self.tach_tu, co_nhan=False)
        do_dai = [len(x["input_ids"]) for x in ds.encodings]
        thu_tu = sorted(range(len(ds)), key=lambda idx: do_dai[idx])
        cac_lo = [thu_tu[i : i + self.batch_size] for i in range(0, len(thu_tu), self.batch_size)]
        loader = DataLoader(
            ds,
            batch_sampler=cac_lo,
            collate_fn=tao_ham_gom_lo(pad_id),
            pin_memory=(self.device.type == "cuda"),
        )
        prob_sx = suy_luan_xac_suat_bert(self.model, loader, self.device, dung_amp=(self.device.type == "cuda"))
        nghich_dao = np.argsort(np.asarray(thu_tu, dtype=np.int64))
        return {k: v[nghich_dao] for k, v in prob_sx.items()}

    def predict(self, rows: list[dict]) -> dict[str, np.ndarray]:
        prob = self.predict_proba(rows)
        kc_bin = ap_nguong(prob["kc"], self.nguong, prob["lq"])
        return {
            "kc": kc_bin,
            "kc_prob": prob["kc"],
            "lq": np.argmax(prob["lq"], axis=1).astype(np.int64),
            "lq_prob": prob["lq"],
            "md": (prob["md"] >= 0.5).astype(np.int32),
            "dd": (prob["dd"] >= 0.5).astype(np.int32),
            "tv": (prob["tv"] >= 0.5).astype(np.int32),
        }