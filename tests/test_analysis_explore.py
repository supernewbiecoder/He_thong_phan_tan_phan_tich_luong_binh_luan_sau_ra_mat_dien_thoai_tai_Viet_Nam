"""Mục đích: Kiểm các phép đo khai thác thêm (docs/5-phan-tich/dac-ta-kham-pha.md) bằng dữ liệu tự soạn: hãng của máy, mức tập trung, khán giả chung, tuổi tài khoản, kênh người viết, nhịp thời gian, độ đủ dữ liệu, Net bốn cách đếm, phản bác, mục đích, người đã dùng, luật giá, luật lên đời, cặp máy, cụm lời chê, emoji; chạy cả luồng không lộ chữ, mã người viết hay comment_id, chạy lại ra cùng kết quả, vẽ hình; cập nhật lần cuối: 2026-12-06."""

import json
from collections import Counter

import pytest

from src.analysis import explore_metadata as EM
from src.analysis import explore_opinions as EO
from src.analysis import explore_text as ET
from src.analysis.explore_run import run
from src.models.target_model import BoNhanMay

CATALOG = {
    "ip91p": {"title": "iPhone 91 Pro", "launch_date": "2030-01-10", "aliases": ["iPhone 91 Pro", "ip91 pro"]},
    "ip92p": {"title": "iPhone 92 Pro", "launch_date": "2031-01-10", "aliases": ["iPhone 92 Pro", "ip92 pro"]},
    "s91u": {"title": "Samsung Galaxy S91 Ultra", "launch_date": "2030-01-05", "aliases": ["Galaxy S91 Ultra", "s91 ultra"]},
}
TITLES = {m: v["title"] for m, v in CATALOG.items()}


def unit(cid, model, aspect, sentiment, *, author=1, likes=0, new=False, owner=False, parent=None, video="v1",
         week=1, brand="Apple"):
    return EO.Unit(cid, parent, model, aspect, sentiment, author, likes, new, owner, video, week, brand)


# ---------------------------------------------------------------- thông tin của bình luận (mục 1, 3.1–3.4)

def test_hang_theo_chu_dau_cua_ten_may():
    assert EM.brand_of("iPhone 15 Pro Max") == "Apple"
    assert EM.brand_of("Samsung Galaxy S24 Ultra") == "Samsung"
    assert EM.brand_of("Redmi Note 13 Pro") == "Xiaomi"
    assert EM.brand_of("Google Pixel 9 Pro") == "Google"
    assert EM.brand_of("Máy lạ 1") == EM.OTHER_BRAND
    assert EM.brand_of(None) == EM.OTHER_BRAND


def test_binh_luan_hop_le_bo_spam_tieng_nuoc_ngoai_chu_kenh():
    ok = {"is_vietnamese": True, "is_spam": False, "author_is_creator": False}
    assert EM.is_valid_comment(ok)
    assert not EM.is_valid_comment({**ok, "is_spam": True})
    assert not EM.is_valid_comment({**ok, "is_vietnamese": False})
    assert not EM.is_valid_comment({**ok, "author_is_creator": True})


def test_doi_thu_khai_bao_doc_tu_pipeline_yaml(tmp_path):
    p = tmp_path / "pipeline.yaml"
    p.write_text("models:\n  - name: a1\n    rivals:\n      - name: b1\n      - c1\n  - name: d1\n", encoding="utf-8")
    assert EM.read_rival_pairs(p) == {frozenset(("a1", "b1")), frozenset(("a1", "c1"))}


def test_muc_tap_trung():
    r = EM.concentration([5, 1, 1, 1])
    assert (r["units"], r["comments"], r["share_single"], r["median"], r["max"]) == (4, 8, 0.75, 1.0, 5)
    assert r["top1pct_share"] == pytest.approx(5 / 8)   # ít người quá thì 1% vẫn là 1 người
    assert EM.effective_units([10, 10]) == pytest.approx(2.0)
    assert EM.effective_units([100, 1, 1]) == pytest.approx(102 ** 2 / 10002)


def test_khan_gia_chung_jaccard_hang_xom_va_doi_thu():
    audience = {"ip91p": {1, 2, 3, 4}, "s91u": {3, 4, 5}, "ip92p": {1, 2}, "it_nguoi": {9}}
    r = EM.shared_audience(audience, TITLES, {frozenset(("ip91p", "s91u"))}, min_authors=2, matrix_size=3)
    assert r["models_considered"] == 3                       # "it_nguoi" dưới ngưỡng
    assert r["top_pairs"][0] == {"a": "ip91p", "b": "ip92p", "title_a": "iPhone 91 Pro", "title_b": "iPhone 92 Pro",
                                 "jaccard": 0.5, "same_brand": True, "declared_rivals": False}
    assert [n["model"] for n in r["neighbors"]["ip91p"]] == ["ip92p", "s91u"]
    assert r["neighbors"]["ip91p"][1]["jaccard"] == pytest.approx(0.4)
    assert r["declared_rivals"]["declared"] == 2 and r["declared_rivals"]["in_top_neighbors"] == 2
    assert sorted(r["matrix"]["models"]) == ["ip91p", "ip92p", "s91u"]
    assert all(r["matrix"]["values"][i][i] == 1.0 for i in range(3))


def test_may_cua_video_va_video_mot_may():
    assert EM.video_models("ip91p|s91u") == ["ip91p", "s91u"]
    assert EM.video_models(None) == [] and EM.video_models("") == []
    assert EM.single_model(["ip91p"]) == "ip91p"
    assert EM.single_model(["ip91p", "s91u"]) is None and EM.single_model([]) is None


def test_nguoi_viet_qua_nhieu_hang():
    r = EM.brand_overlap({1: {"Apple", "Samsung"}, 2: {"Apple"}, 3: {"Samsung", EM.OTHER_BRAND}}, min_authors=1)
    assert r["multi_brand_share"] == pytest.approx(1 / 3)
    assert r["also_wrote_under"]["Apple"]["Samsung"] == pytest.approx(0.5)


def test_tuoi_tai_khoan_va_nhom():
    assert EM.account_age_days("2024-01-31T00:00:00Z", "2024-01-01T00:00:00Z") == pytest.approx(30.0)
    assert EM.age_bucket(30.0) == "30_ngay_1_nam"
    assert EM.age_bucket(29.5) == "7_30_ngay"
    assert EM.age_bucket(3.0) == "duoi_7_ngay"
    assert EM.age_bucket(-1.0) == EM.NEGATIVE_AGE
    assert EM.age_bucket(None) is None and EM.account_age_days(None, "2024-01-01T00:00:00Z") is None
    s = EM.account_age_summary(Counter({"duoi_7_ngay": 1, "7_30_ngay": 1, "tren_3_nam": 2}), [3, 20, 2000, 2500], 1,
                               {"ip91p": [4, 2]}, TITLES, min_comments=4)
    assert s["new_account_share"] == pytest.approx(0.5) and s["unknown"] == 1
    assert s["top_models"][0]["new_account_share"] == pytest.approx(0.5)


def test_kenh_cua_nguoi_viet_va_kenh_trong():
    assert [EM.channel_bucket(x) for x in (0, 9, 10, 999, 1000, 99999, 100000)] ==         ["0", "1_9", "10_99", "100_999", "1k_99k", "1k_99k", "tu_100k"]
    assert EM.channel_bucket(None) is None and EM.channel_bucket(-1) is None
    r = EM.channel_summary(Counter({"0": 3, "1_9": 1}), Counter({"0": 4}), empty=3, unknown=2,
                           by_model={"ip91p": [4, 3], "it": [1, 0]}, titles=TITLES, min_comments=2)
    assert (r["known"], r["unknown"], r["empty_share"]) == (4, 2, 0.75)
    assert r["subscriber_share"]["0"] == 0.75 and r["video_share"]["0"] == 1.0 and r["video_share"]["tu_100k"] == 0
    assert r["models_considered"] == 1 and r["top_models"][0] == {"model": "ip91p", "title": "iPhone 91 Pro",
                                                                  "comments": 4, "empty_share": 0.75}


def test_gio_viet_nam_va_nhip():
    assert EM.time_parts("2024-01-01T14:00:00Z") == (21, 0)   # 21 giờ thứ Hai giờ Việt Nam
    assert EM.time_parts("2024-01-01T20:00:00Z") == (3, 1)    # qua nửa đêm: 3 giờ sáng thứ Ba
    r = EM.rhythm_summary(Counter({21: 3, 9: 1}), Counter({0: 4}), Counter({1: 3, 4: 1}), [0, 2, 3, 25])
    assert r["peak_hours"][0] == 21 and r["hour_share"][21] == pytest.approx(0.75)
    assert r["week_share"]["1"] == pytest.approx(0.75) and r["median_day"] == 2.5
    d = EM.reply_delay_summary([0.5, 2, 30, 200, -1])
    assert (d["replies"], d["negative"], d["median_hours"]) == (4, 1, 16.0)
    assert (d["within_1h"], d["within_24h"], d["within_7d"]) == (0.25, 0.5, 0.75)


def test_chu_kenh_va_do_phu_reply():
    c = EM.creator_summary(4, 3, 10, Counter({"v1": 3, "v2": 1}))
    assert c["reply_share"] == 0.75 and c["video_share"] == 0.2 and c["median_per_video"] == 2.0
    assert EM.reply_coverage(10, 8)["coverage"] == 0.8


# ---------------------------------------------------------------- nhãn PhoBERT (mục 3.5–3.9)

def test_do_du_du_lieu_cung_nguong_q1_q5():
    units = [unit(f"a{i}", "ip91p", "pin_sac", EO.POS, video=f"v{i}", week=1) for i in range(40)]
    units += [unit(f"b{i}", "s91u", "pin_sac", EO.NEG, video="v_mot", week=1) for i in range(100)]
    r = EO.data_sufficiency(units, TITLES)
    rows = {x["model"]: x for x in r["rows"]}
    assert rows["ip91p"]["q1_overall"] and rows["ip91p"]["weeks_ok"] == 1 and not rows["ip91p"]["halves_ok"]
    assert rows["ip91p"]["aspects_ok"] == ["pin_sac"] and rows["ip91p"]["effective_videos"] == 40.0
    assert not rows["s91u"]["q1_overall"]                      # 100 lượt nhưng chỉ 1 video
    assert (r["q1_overall"], r["q1_all_weeks"], r["q2_at_least_6_aspects"]) == (1, 0, 0)


def test_net_bon_cach_dem():
    units = [unit("c1", "ip91p", "pin_sac", EO.POS, author=1), unit("c2", "ip91p", "pin_sac", EO.POS, author=1),
             unit("c3", "ip91p", "pin_sac", EO.POS, author=1),
             unit("c4", "ip91p", "pin_sac", EO.NEG, author=2, likes=9, new=True)]
    r = EO.net_variants(units, TITLES, min_units=1)
    row = r["rows"][0]
    assert row["net"] == pytest.approx(50.0)                   # 3 khen, 1 chê
    assert row["net_one_vote"] == pytest.approx(0.0)           # người 1 chỉ còn một phiếu khen
    assert row["net_like"] == pytest.approx(100 * (3 - 10) / 13)   # lời chê có 9 like: trọng số 10
    assert row["net_without_new_accounts"] == pytest.approx(100.0)
    assert r["summary"]["net_like"]["sign_flips"] == ["ip91p"]
    assert EO.net(0, 0) is None
    assert EO.net_variants(units, TITLES, min_units=5)["rows"] == []


def test_like_theo_khia_canh_va_loi_che_nhieu_like():
    units = [unit("c1", "ip91p", "pin_sac", EO.POS, likes=0), unit("c2", "ip91p", "pin_sac", EO.NEG, likes=4),
             unit("c3", "ip91p", "pin_sac", EO.NEG, likes=10)]
    r = EO.likes_by_aspect(units)["pin_sac"]
    assert r["mean_likes_neg"] == 7.0 and r["mean_likes_pos"] == 0.0 and r["liked_share_neg"] == 1.0
    assert EO.top_liked(units) == {"pin_sac": ["c3", "c2"]}


def test_phan_bac_trong_chuoi_tra_loi():
    units = [unit("p1", "ip91p", "pin_sac", EO.POS),
             unit("r1", "ip91p", "pin_sac", EO.NEG, parent="p1"),     # ngược thái độ: phản bác
             unit("r2", "ip91p", "pin_sac", EO.POS, parent="p1"),     # cùng thái độ: đồng tình
             unit("r3", "s91u", "pin_sac", EO.NEG, parent="p1"),      # khác máy: không so
             unit("p2", "ip91p", "camera", EO.POS), unit("p2", "ip91p", "camera", EO.NEG),
             unit("r4", "ip91p", "camera", EO.NEG, parent="p2")]      # bình luận gốc vừa khen vừa chê: lẫn
    r = EO.rebuttal(units, min_pairs=1)
    assert r["overall"] == {"opposite": 1, "same": 1, "mixed": 1, "rebuttal_share": 0.5}
    assert r["replies_compared"] == 3
    assert r["by_aspect"]["pin_sac"]["rebuttal_share"] == 0.5


def test_muc_dich_theo_hang_reply_va_do_nang():
    cp = {"c1": (frozenset({"hoi"}), "Apple", False), "c2": (frozenset({"tranh_luan"}), "Apple", True),
          "c3": (frozenset({"danh_gia"}), "Samsung", False), "c4": (frozenset({"tranh_luan", "hoi"}), "Samsung", True)}
    aspects = Counter({"pin_sac": 50, "camera": 50})
    by_purpose = {"hoi": Counter({"pin_sac": 30, "camera": 10})}
    r = EO.purposes_summary(cp, aspects, by_purpose, min_comments=2, min_lift_pairs=30)
    assert r["overall_share"]["hoi"] == 0.5
    assert r["by_brand"]["Apple"]["share"]["tranh_luan"] == 0.5
    assert r["argue_reply_vs_top"]["tranh_luan"] == {"reply": 1.0, "top": 0.0}
    assert r["lift"]["hoi"]["pin_sac"]["lift"] == pytest.approx(1.5)
    assert "camera" not in r["lift"]["hoi"]                    # dưới 30 cặp


def test_nguoi_da_dung_so_voi_nguoi_con_lai():
    units = [unit("o1", "ip91p", "pin_sac", EO.POS, owner=True)] + \
            [unit(f"o{i}", "ip91p", "pin_sac", EO.NEG, owner=True) for i in range(2, 5)] + \
            [unit(f"x{i}", "ip91p", "pin_sac", EO.POS) for i in range(3)] + [unit("x9", "ip91p", "pin_sac", EO.NEG)]
    r = EO.owner_gap(units, min_units=1)
    assert r["by_aspect"]["pin_sac"]["owner_net"] == pytest.approx(-50.0)
    assert r["by_aspect"]["pin_sac"]["other_net"] == pytest.approx(50.0)
    assert r["by_aspect"]["pin_sac"]["diff"] == pytest.approx(-100.0)


# ---------------------------------------------------------------- luật trên chữ (mục 3.10–3.14)

@pytest.mark.parametrize("text, expected", [
    ("giá 25tr là ngon", [25.0]), ("tầm 30 triệu", [30.0]), ("hơn 20 củ", [20.0]), ("1tr5 thôi", [1.5]),
    ("33,9 triệu", [33.9]), ("33.990.000 đ", [33.99]), ("33990k", [33.99]), ("ốp 500k", []), ("pin 5000mah", []),
    ("25 trước khi ra mắt", []), ("giá 150 triệu", []), ("ip15 mà 12tr", [12.0]),
])
def test_luat_gia(text, expected):
    assert ET.find_prices(text) == expected


def test_may_cua_muc_gia():
    assert ET.price_target(["ip91p"], ["s91u"]) == "ip91p"
    assert ET.price_target([], ["s91u"]) == "s91u"
    assert ET.price_target([], ["s91u", "ip91p"]) is None
    assert ET.price_target(["ip91p", "s91u"], ["s91u"]) is None


def test_luat_len_doi():
    m = BoNhanMay(CATALOG)
    assert ET.find_upgrades("Vừa lên đời từ ip91 pro lên s91 ultra", m, TITLES) == ([("ip91p", "s91u")],
                                                                                    [("Apple", "Samsung")])
    assert ET.find_upgrades("mình từ ip91 pro lên 92 pro thấy ổn", m, TITLES) == ([("ip91p", "ip92p")],
                                                                                 [("Apple", "Apple")])
    assert ET.find_upgrades("chuyển từ iphone sang samsung được 2 năm", m, TITLES) == ([], [("Apple", "Samsung")])
    assert ET.find_upgrades("bỏ ip91 pro qua s91 ultra", m, TITLES)[0] == [("ip91p", "s91u")]
    assert ET.find_upgrades("từ sáng lên chiều vẫn đầy pin", m, TITLES) == ([], [])
    assert ET.find_upgrades("đổi từ s91 ultra sang s91 ultra", m, TITLES) == ([], [])
    r = ET.upgrade_summary(Counter({("ip91p", "s91u"): 6, ("ip91p", "ip92p"): 2}),
                           Counter({("Apple", "Samsung"): 7, ("Apple", "Apple"): 3}), TITLES)
    assert [p["to"] for p in r["top_pairs"]] == ["s91u"] and r["brand_switch_share"] == pytest.approx(0.7)


def test_cap_may_duoc_nhac_cung_nhau():
    assert ET.pairs_named(["s91u", "ip91p", "s91u"]) == [("ip91p", "s91u")]
    assert ET.pairs_named(["ip91p"]) == []
    r = ET.co_mention_summary(Counter({("ip91p", "s91u"): 3, ("ip91p", "ip92p"): 1}), Counter({("ip91p", "s91u"): 2}),
                              TITLES, {frozenset(("ip91p", "s91u"))})
    assert r["all"]["top"][0]["declared_rivals"] and r["all"]["same_brand_share_top"] == 0.5
    assert r["comparison"]["comments_pairs"] == 2


def test_cum_loi_che_tach_hai_chu_de_va_chay_lai_ra_cung_ket_qua():
    hao = ["hao pin nhanh", "pin hao kinh khủng", "hao pin quá nhanh", "pin tụt nhanh hao", "hao pin khi chơi game"]
    sac = ["sạc chậm lắm", "sạc rất chậm", "sạc chậm và nóng", "củ sạc chậm", "sạc lâu chậm"]
    docs = {"pin_sac": [(f"h{i}", hao[i % 5] + f" lần {i}") for i in range(60)]
                       + [(f"s{i}", sac[i % 5] + f" lần {i}") for i in range(60)]}
    r1, review1 = ET.defect_clusters(docs, min_df=2)
    r2, review2 = ET.defect_clusters(docs, min_df=2)
    assert (r1, review1) == (r2, review2)
    clusters = r1["pin_sac"]["clusters"]
    assert r1["pin_sac"]["documents"] == 120 and len(clusters) == 3        # 100–199 tài liệu: 3 cụm
    for c in clusters:   # mỗi cụm chỉ gom một chủ đề (mã "h…" là hao pin, "s…" là sạc chậm)
        ids = review1["pin_sac"][str(c["cluster"])]
        assert len({i[0] for i in ids}) <= 1
    terms = {t for c in clusters for t in c["top_terms"]}
    assert {"hao", "sạc"} <= terms and "lần" not in terms   # "lần" có ở mọi tài liệu: max_df bỏ
    assert ET.defect_clusters({"camera": [("c1", "mờ")] * 50}) == ({}, {})   # dưới 100 tài liệu: bỏ


def test_emoji():
    r = ET.emoji_summary(Counter({"😂": 3, "👍": 1}), 2, 4, Counter({"👍": 1}), Counter({"😡": 2}))
    assert r["share_of_valid"] == 0.5 and r["top"][0] == {"emoji": "😂", "count": 3}
    assert r["top_negative_only"] == [{"emoji": "😡", "count": 2}]


# ---------------------------------------------------------------- chạy cả luồng (mục 4, 5)

def _comment(cid, video, model, author, published, text, *, parent=None, likes=0, created="2020-01-01T00:00:00Z",
             spam=False, creator=False, emojis=(), subscribers=5, uploads=0):
    return {"comment_id": cid, "video_id": video, "parent_id": parent, "model": model, "author_hash": author,
            "published_at": published, "author_channel_created_at": created, "like_count": likes,
            "author_subscriber_count": subscribers, "author_video_count": uploads,
            "reply_count": 1 if parent is None else None, "author_is_creator": creator, "is_spam": spam,
            "is_vietnamese": True, "text_clean": text, "text_norm": text.lower(), "emojis": list(emojis),
            "clauses": [{"idx": 0, "text": text, "text_norm": text.lower()}], "pipeline_version": "processing-thu"}


def _mention(cid, video, model, author, aspect, sentiment, *, parent=None, owner=None, purposes=("danh_gia",),
             days=3):
    return {"mention_id": f"{cid}#0#{aspect}", "comment_id": cid, "parent_id": parent, "clause_idx": 0,
            "video_id": video, "video_model": model, "target_model": model, "author_hash": author,
            "author_is_creator": False, "aspect": aspect, "sentiment": sentiment, "is_owner": owner,
            "purposes": list(purposes), "days_since_launch": days, "model_version": "absa-thu"}


@pytest.fixture
def inputs(tmp_path):
    cat = tmp_path / "pipeline.yaml"
    cat.write_text(
        "models:\n"
        "  - name: ip91p\n    title: iPhone 91 Pro\n    aliases: [\"iPhone 91 Pro\", \"ip91 pro\"]\n"
        "    launch_date: \"2030-01-10\"\n    rivals:\n"
        "      - name: s91u\n        title: Samsung Galaxy S91 Ultra\n        aliases: [\"s91 ultra\"]\n"
        "        launch_date: \"2030-01-05\"\n", encoding="utf-8")
    comments = [
        _comment("cmtAAA1", "vidA", "ip91p", "hashAAA1", "2030-01-11T14:00:00Z", "Pin ip91 pro trâu thật, giá 25tr"),
        _comment("cmtAAA2", "vidA", "ip91p", "hashAAA2", "2030-01-11T14:30:00Z", "Pin yếu xìu, xài nửa ngày hết",
                 parent="cmtAAA1", likes=7, created="2030-01-01T00:00:00Z", subscribers=0),   # kênh trống
        _comment("cmtAAA3", "vidB", "s91u", "hashAAA1", "2030-01-12T02:00:00Z",
                 "Mình lên đời từ ip91 pro lên s91 ultra 😂", emojis=["😂"]),
        _comment("cmtAAA4", "vidA", "ip91p", "hashCREATOR", "2030-01-11T16:00:00Z", "Cảm ơn bạn đã xem",
                 parent="cmtAAA1", creator=True),
        _comment("cmtAAA5", "vidB", "s91u", "hashSPAM", "2030-01-12T03:00:00Z", "Nhận quà tại link", spam=True),
        _comment("cmtAAA6", "vidC", "ip91p|s91u", "hashAAA2", "2030-01-12T05:00:00Z", "Hai máy đều ổn"),   # video so sánh
    ]
    mentions = [
        _mention("cmtAAA1", "vidA", "ip91p", "hashAAA1", "pin_sac", "tich_cuc"),
        _mention("cmtAAA2", "vidA", "ip91p", "hashAAA2", "pin_sac", "tieu_cuc", parent="cmtAAA1", owner=True,
                 purposes=("bao_loi", "tranh_luan")),
        _mention("cmtAAA3", "vidB", "s91u", "hashAAA1", "camera", "so_sanh"),
    ]
    cp, mp = tmp_path / "comments.jsonl", tmp_path / "mentions.jsonl"
    cp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in comments), encoding="utf-8")
    mp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in mentions), encoding="utf-8")
    return cp, mp, cat, comments


def test_chay_ca_luong_khong_lo_chu_va_ma_nguoi_viet(inputs, tmp_path):
    cp, mp, cat, comments = inputs
    out = tmp_path / "ra"
    res = run(cp, mp, cat, out)
    assert res["data"] == {"comments": 6, "valid_comments": 4, "mentions": 3, "opinion_units": 2, "videos": 3}
    # video so sánh không làm hashAAA2 thành người viết hai hãng (mục 3.2): chỉ hashAAA1 viết dưới video hai hãng
    assert res["brand_overlap"]["authors"] == 2 and res["brand_overlap"]["authors_multi_brand"] == 1
    assert res["creators"]["creator_comments"] == 1 and res["reply_coverage"]["replies_fetched"] == 2
    assert res["rebuttal"]["overall"]["opposite"] == 1
    assert res["prices"]["comments_with_price"] == 1
    assert res["upgrades"]["phone_mentions"] == 1 and res["upgrades"]["brand_flows"][0]["from"] == "Apple"
    assert res["account_age"]["known"] == 4 and res["account_age"]["bucket_share"]["7_30_ngay"] == pytest.approx(1 / 4)
    assert res["rhythm"]["peak_hours"][0] == 21 and res["rhythm"]["hour_share"][21] == pytest.approx(2 / 4)
    assert res["rhythm"]["comments_with_launch"] == 3   # bình luận dưới video so sánh không vào tuần kể từ ra mắt
    assert res["author_channels"]["known"] == 4 and res["author_channels"]["empty_share"] == pytest.approx(1 / 4)
    text = (out / "kham_pha.json").read_text(encoding="utf-8")
    for c in comments:   # không lộ chữ, mã người viết, comment_id
        assert c["text_clean"] not in text and c["author_hash"] not in text and c["comment_id"] not in text
    review = json.loads((out / "mau_duyet.json").read_text(encoding="utf-8"))
    review_text = json.dumps(review, ensure_ascii=False)
    for c in comments:
        assert c["text_clean"] not in review_text and c["author_hash"] not in review_text
    assert review["prices"] == ["cmtAAA1"]
    manifest = json.loads((out / "kham_pha.manifest.json").read_text(encoding="utf-8"))
    assert manifest["explore_version"] == "explore-1.0" and manifest["model_version"] == "absa-thu"
    assert manifest["inputs"]["comments"]["lines_read"] == 6 and len(manifest["inputs"]["comments"]["sha256"]) == 64


def test_chay_lai_ra_cung_ket_qua(inputs, tmp_path):
    cp, mp, cat, _ = inputs
    run(cp, mp, cat, tmp_path / "lan1")
    run(cp, mp, cat, tmp_path / "lan2")
    for name in ("kham_pha.json", "mau_duyet.json"):
        assert (tmp_path / "lan1" / name).read_bytes() == (tmp_path / "lan2" / name).read_bytes()


# ---------------------------------------------------------------- hình (mục 4)

def _so_tong_hop():
    """Kết quả giả, đủ mọi phần mà hình cần, toàn số tự đặt."""
    return {
        "explore_version": "explore-1.0", "model_version": "absa-thu", "pipeline_version": "processing-thu",
        "data": {"valid_comments": 100},
        "shared_audience": {"matrix": {"models": ["ip91p", "s91u"], "titles": [TITLES["ip91p"], TITLES["s91u"]],
                                       "values": [[1.0, 0.2], [0.2, 1.0]]}},
        "rhythm": {"hour_share": [1 / 24] * 24, "weekday_share": {"thu_2": 0.5, "chu_nhat": 0.5},
                   "week_share": {"1": 0.6, "2": 0.4}, "comments_with_launch": 80},
        "account_age": {"bucket_share": {"duoi_7_ngay": 0.1, "tren_3_nam": 0.9}, "new_account_share": 0.1,
                        "models_considered": 1,
                        "top_models": [{"model": "ip91p", "title": TITLES["ip91p"], "comments": 50,
                                        "new_account_share": 0.1}]},
        "net_variants": {"rows": [{"model": "ip91p", "title": TITLES["ip91p"], "units": 300, "net": 10.0,
                                   "net_one_vote": 9.0, "net_like": 30.0, "net_without_new_accounts": 10.0}],
                         "summary": {}},
        "rebuttal": {"overall": {"rebuttal_share": 0.3}, "by_aspect": {"pin_sac": {"rebuttal_share": 0.4}},
                     "replies_compared": 120, "min_pairs": 100},
        "owner_gap": {"overall": {"owner_net": 20.0, "other_net": 5.0}, "min_units": 100,
                      "by_aspect": {"camera": {"owner_net": 20.0, "other_net": 5.0, "diff": 15.0}}},
        "prices": {"min_comments": 30, "rows": [{"model": "ip91p", "title": TITLES["ip91p"], "brand": "Apple",
                                                 "launch_date": "2030-01-10", "comments": 40, "p25": 20.0,
                                                 "median": 25.0, "p75": 30.0}]},
        "upgrades": {"brand_flows": [{"from": "Apple", "to": "Samsung", "count": 3}], "brand_mentions": 3,
                     "brand_switch_share": 1.0},
    }


def test_ve_hinh_tu_so_tong_hop_chay_lai_giong_het_va_xoa_hinh_cu(tmp_path):
    from src.analysis import explore_figures as EF

    res = _so_tong_hop()
    made = EF.draw_all(res, tmp_path / "lan1")
    assert [p.name for p in made] == [name for name, _ in EF.FIGURES]
    assert not list((tmp_path / "lan1").glob("*.tmp"))
    again = EF.draw_all(res, tmp_path / "lan2")
    assert all(a.read_bytes() == b.read_bytes() for a, b in zip(made, again))
    res["upgrades"] = {}   # phần không có số thì không vẽ, và xóa hình cũ cùng tên
    names = [p.name for p in EF.draw_all(res, tmp_path / "lan1")]
    assert "08_len_doi_theo_hang.png" not in names and not (tmp_path / "lan1" / "08_len_doi_theo_hang.png").exists()
    assert EF._num(12345.6, 1) == "12.345,6" and EF._pct(0.374) == "37%" and EF._signed(-3.0) == "-3"
    assert EF.main(["--input", str(tmp_path / "khong_co.json"), "--output", str(tmp_path / "ra")]) == 2
