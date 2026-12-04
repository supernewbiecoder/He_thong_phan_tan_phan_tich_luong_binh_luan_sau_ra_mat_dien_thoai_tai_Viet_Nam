"""Mục đích: Kiểm khung chấm điểm chung (src/models/evaluate.py, docs/4-mo-hinh/dac-ta.md mục 5) bằng dữ liệu tự soạn đủ nhỏ để tính tay: F1 từng nhãn, macro, micro, có và không có trọng số tầng, thái độ chỉ trên cặp cả hai bên có, ba dạng file dự đoán, chặn rò rỉ và nhãn không phải người; cập nhật lần cuối: 2026-12-04."""

import csv
import json

import pytest

from src.labeling import final_labels as FL
from src.models import evaluate as EV
from src.models.split import SPLIT_VERSION

N_BOOT = 50

# 4 bình luận của 3 video test, 2 tầng. Tầng s1 (N_h = 100) có c1, c2 → trọng số 50; tầng s2 (N_h = 10) có c3, c4 → 5.
MAU = [
    {"comment_id": "c1", "video_id": "t1", "tang": "s1", "N_h": 100, "model": "m1"},
    {"comment_id": "c2", "video_id": "t1", "tang": "s1", "N_h": 100, "model": "m1"},
    {"comment_id": "c3", "video_id": "t2", "tang": "s2", "N_h": 10, "model": "m2"},
    {"comment_id": "c4", "video_id": "t3", "tang": "s2", "N_h": 10, "model": "m2"},
]
# Đáp án (nhãn người, dạng nhan_binh_luan.jsonl). hc1 là câu hiệu chỉnh, không thuộc mẫu gộp.
GOLD = {
    "c1": [{"aspect": "pin_sac", "thai_do": ["tich_cuc"]}],
    "c2": [{"aspect": "pin_sac", "thai_do": ["tieu_cuc"]}, {"aspect": "camera", "thai_do": ["tich_cuc"]}],
    "c3": [],
    "c4": [{"aspect": "camera", "thai_do": ["tich_cuc", "tieu_cuc"]}],
    "hc1": [{"aspect": "gia", "thai_do": ["tieu_cuc"]}],
}
# Dự đoán: c4 không có dòng nào (tính là dự đoán rỗng).
PRED = {
    "c1": [{"aspect": "pin_sac", "thai_do": ["tieu_cuc"]}],
    "c2": [{"aspect": "pin_sac", "thai_do": ["tieu_cuc"]}],
    "c3": [{"aspect": "camera", "thai_do": ["tich_cuc"]}],
}


def ghi_jsonl(p, dong):
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dong), encoding="utf-8")
    return p


def du_lieu(tmp_path, gold=None, mau=None, split_version=SPLIT_VERSION):
    gold = GOLD if gold is None else gold
    p = {"gold": ghi_jsonl(tmp_path / "nhan_binh_luan.jsonl",
                           [{"comment_id": c, "label_source": "human", "noi_ve": v} for c, v in gold.items()]),
         "mau": ghi_jsonl(tmp_path / "mau_gop.jsonl", MAU if mau is None else mau),
         "split": tmp_path / "split.json"}
    p["split"].write_text(json.dumps({"split_version": split_version, "test_video_ids": ["t1", "t2", "t3"],
                                      "train_video_ids": ["v9"]}), encoding="utf-8")
    return p


def pred_noi_ve(tmp_path):
    return ghi_jsonl(tmp_path / "pred_noi_ve.jsonl", [{"comment_id": c, "noi_ve": v} for c, v in PRED.items()])


def pred_mention(tmp_path):
    return ghi_jsonl(tmp_path / "aspect_mentions.jsonl",
                     [{"comment_id": c, "aspect": x["aspect"], "sentiment": t, "model_version": "rule-thu"}
                      for c, v in PRED.items() for x in v for t in x["thai_do"]])


def pred_csv(tmp_path):
    p = tmp_path / "pred.csv"
    cot = [f"kc__{a}__{t}" for a in FL.DIM2_LABELS for t in FL.ATTITUDES]
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["comment_id", *cot])
        w.writeheader()
        for c, v in PRED.items():
            cap = {(x["aspect"], t) for x in v for t in x["thai_do"]}
            w.writerow({"comment_id": c, **{k: int(tuple(k.split("__")[1:]) in cap) for k in cot}})
    return p


def cham(p, pred, ra, **kw):
    return EV.chay(p["gold"], pred, p["split"], ra, p["mau"], kw.pop("n_boot", N_BOOT), kw.pop("seed", 7), **kw)


def gia_tri(kq, kieu, nhom, nhan=None, chi_so="f1"):
    k = kq["chi_so"][kieu][nhom]
    return (k["theo_nhan"][nhan][chi_so] if nhan else k[chi_so])["gia_tri"]


def test_chi_so_khop_tinh_tay(tmp_path):
    p = du_lieu(tmp_path)
    kq = cham(p, pred_noi_ve(tmp_path), tmp_path / "ra")
    # Nhãn chiều 2. pin_sac: TP c1, c2. camera: FP c3, FN c2, c4. Nhãn khác không có dương ở hai bên: không tính.
    for kieu in ("khong_trong_so", "co_trong_so"):
        assert gia_tri(kq, kieu, "khia_canh", "pin_sac") == 1.0
        assert gia_tri(kq, kieu, "khia_canh", "camera") == 0.0
        assert gia_tri(kq, kieu, "khia_canh", "gia") is None
        assert gia_tri(kq, kieu, "khia_canh", chi_so="macro_f1") == 0.5
        assert kq["chi_so"][kieu]["khia_canh"]["so_nhan_tinh_macro"] == 2
    # Micro: không trọng số TP 2, FP 1, FN 2; có trọng số TP 100, FP 5, FN 50 + 5.
    assert gia_tri(kq, "khong_trong_so", "khia_canh", chi_so="micro_f1") == pytest.approx(4 / 7)
    assert gia_tri(kq, "co_trong_so", "khia_canh", chi_so="micro_f1") == pytest.approx(200 / 260)
    # Thái độ chỉ trên cặp cả hai bên có: (c1, pin_sac) đáp án +, đoán −; (c2, pin_sac) đáp án −, đoán −.
    # (c2, camera) và (c4, camera) không có ở dự đoán nên không vào phần thái độ.
    assert kq["metadata"]["so_cap_thai_do"] == 2
    for kieu in ("khong_trong_so", "co_trong_so"):
        assert gia_tri(kq, kieu, "thai_do", "tich_cuc") == 0.0
        assert gia_tri(kq, kieu, "thai_do", "tich_cuc", "precision") is None
        assert gia_tri(kq, kieu, "thai_do", "tieu_cuc") == pytest.approx(2 / 3)
        assert gia_tri(kq, kieu, "thai_do", "so_sanh") is None
        assert gia_tri(kq, kieu, "thai_do", chi_so="macro_f1") == pytest.approx(1 / 3)
    to_hop = kq["nham_lan"]["tong"]["thai_do_to_hop"]
    assert to_hop["tich_cuc"]["tieu_cuc"]["so_cap"] == 1 and to_hop["tieu_cuc"]["tieu_cuc"]["so_cap"] == 1


def test_metadata_va_file_ra(tmp_path):
    p = du_lieu(tmp_path)
    kq = cham(p, pred_mention(tmp_path), tmp_path / "ra")
    md = kq["metadata"]
    assert (md["so_binh_luan"], md["so_video"], md["so_tang"]) == (4, 3, 2)
    assert md["so_binh_luan_khong_co_du_doan"] == 1                       # c4
    assert md["bo_khoi_dap_an"] == {"không thuộc mẫu gộp (vd câu hiệu chỉnh)": 1}   # hc1
    assert md["model_version"] == "rule-thu" and md["split_version"] == SPLIT_VERSION
    assert set(md["nguon"]) == {"gold", "pred", "split", "mau"} and all(len(x["sha256"]) == 64
                                                                         for x in md["nguon"].values())
    ra = tmp_path / "ra"
    assert sorted(x.name for x in ra.iterdir()) == ["danh_gia.json", "nham_lan_may_khia_canh.csv", "tom_tat.csv",
                                                     "tom_tat.md"]
    assert json.loads((ra / "danh_gia.json").read_text(encoding="utf-8"))["chi_so"] == kq["chi_so"]
    assert (ra / "tom_tat.md").read_text(encoding="utf-8").startswith("# Đánh giá rule-thu")
    with open(ra / "nham_lan_may_khia_canh.csv", encoding="utf-8-sig", newline="") as f:
        o = {(r["may"], r["nhan"], r["loai"]): r for r in csv.DictReader(f)}
    assert o[("m1", "pin_sac", "khia_canh")]["tp"] == "2"
    assert (o[("m2", "camera", "khia_canh")]["fp"], o[("m2", "camera", "khia_canh")]["fn"]) == ("1", "1")
    assert ("m2", "pin_sac", "khia_canh") not in o                         # ô không có dương ở hai bên bị bỏ


def test_ba_dang_du_doan_ra_cung_diem(tmp_path):
    p = du_lieu(tmp_path)
    diem = [cham(p, f(tmp_path), tmp_path / f.__name__)["chi_so"] for f in (pred_noi_ve, pred_mention, pred_csv)]
    assert diem[0] == diem[1] == diem[2]


def test_dap_an_dang_gold_labels_gop_theo_binh_luan(tmp_path):
    """gold_labels: mỗi dòng một (bình luận, máy, nhãn), `aspects` rỗng khi không có nhãn → gộp lại như noi_ve."""
    p = du_lieu(tmp_path)
    dong = [{"comment_id": c, "label_source": "human", "split": "test",
             "aspects": [{"aspect": x["aspect"], "sentiment": t} for t in x["thai_do"]]}
            for c, v in GOLD.items() for x in v]
    dong += [{"comment_id": "c3", "label_source": "human", "split": "test", "aspects": []},
             {"comment_id": "c9", "label_source": "human", "split": "train", "aspects": []}]
    p_gl = dict(p, gold=ghi_jsonl(tmp_path / "gold_labels.jsonl", dong))
    a = cham(p, pred_noi_ve(tmp_path), tmp_path / "a")
    b = cham(p_gl, pred_noi_ve(tmp_path), tmp_path / "b")
    assert a["chi_so"] == b["chi_so"]
    assert b["metadata"]["bo_khoi_dap_an"]["dòng split khác test"] == 1


def test_khoang_tin_cay_va_chay_lai(tmp_path):
    p = du_lieu(tmp_path)
    a = cham(p, pred_noi_ve(tmp_path), tmp_path / "a")
    b = cham(p, pred_noi_ve(tmp_path), tmp_path / "b")
    assert a["chi_so"] == b["chi_so"]                                       # cùng seed, cùng khoảng
    # t1 là video duy nhất của tầng s1 nên lần rút nào cũng có c1, c2: F1 pin_sac luôn bằng 1.
    assert a["chi_so"]["co_trong_so"]["khia_canh"]["theo_nhan"]["pin_sac"]["f1"]["ci95"] == [1.0, 1.0]
    lo, hi = a["chi_so"]["khong_trong_so"]["khia_canh"]["micro_f1"]["ci95"]
    assert 0 <= lo <= 4 / 7 <= hi <= 1


def test_du_doan_dung_het(tmp_path):
    p = du_lieu(tmp_path)
    dung = ghi_jsonl(tmp_path / "dung.jsonl", [{"comment_id": c, "noi_ve": v} for c, v in GOLD.items() if c != "hc1"])
    kq = cham(p, dung, tmp_path / "ra")
    for kieu in ("khong_trong_so", "co_trong_so"):
        for nhom in ("khia_canh", "thai_do"):
            assert gia_tri(kq, kieu, nhom, chi_so="macro_f1") == 1.0
            assert gia_tri(kq, kieu, nhom, chi_so="micro_f1") == 1.0


def test_chan_ro_ri_video_ngoai_tap_test(tmp_path):
    mau = MAU + [{"comment_id": "c5", "video_id": "v9", "tang": "s2", "N_h": 10}]
    p = du_lieu(tmp_path, gold={**GOLD, "c5": []}, mau=mau)
    with pytest.raises(EV.LoiDanhGia, match="Rò rỉ"):
        cham(p, pred_noi_ve(tmp_path), tmp_path / "ra")
    assert not (tmp_path / "ra").exists()


def test_chi_nhan_nhan_nguoi(tmp_path):
    p = du_lieu(tmp_path)
    p["gold"].write_text(json.dumps({"comment_id": "c1", "label_source": "llm", "noi_ve": []}) + "\n",
                         encoding="utf-8")
    with pytest.raises(EV.LoiDanhGia, match="label_source"):
        cham(p, pred_noi_ve(tmp_path), tmp_path / "ra")


def test_chan_split_khac_phien_ban(tmp_path):
    p = du_lieu(tmp_path, split_version="split-1.0")
    with pytest.raises(EV.LoiDanhGia, match=SPLIT_VERSION):
        cham(p, pred_noi_ve(tmp_path), tmp_path / "ra")


def test_chan_nhan_la(tmp_path):
    p = du_lieu(tmp_path)
    la = ghi_jsonl(tmp_path / "la.jsonl", [{"comment_id": "c1", "aspect": "pin", "sentiment": "tich_cuc"}])
    with pytest.raises(EV.LoiDanhGia, match="không phải nhãn chiều 2"):
        cham(p, la, tmp_path / "ra")
    la = ghi_jsonl(tmp_path / "la2.jsonl", [{"comment_id": "c1", "aspect": "pin_sac", "sentiment": "+"}])
    with pytest.raises(EV.LoiDanhGia, match="không phải thái độ"):
        cham(p, la, tmp_path / "ra")


def test_dong_lenh(tmp_path, capsys):
    p = du_lieu(tmp_path)
    chung = ["--gold", str(p["gold"]), "--split", str(p["split"]), "--mau", str(p["mau"]), "--n-bootstrap", "20"]
    assert EV.main(chung + ["--pred", str(pred_csv(tmp_path)), "--output", str(tmp_path / "ra"),
                            "--model-version", "tfidf-thu"]) == 0
    assert "tfidf-thu" in capsys.readouterr().out
    assert EV.main(chung + ["--pred", str(tmp_path / "khong_co.jsonl"), "--output", str(tmp_path / "ra2")]) == 2
    assert "Không chấm được" in capsys.readouterr().err
