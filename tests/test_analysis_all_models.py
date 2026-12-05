"""Mục đích: Kiểm chế độ "chỉ đếm, mọi máy" của bước aggregates (`build_aggregates --all-models`, docs/5-phan-tich/huong-dan.md mục 2) bằng dữ liệu tự soạn: máy ngoài bộ 4 được đếm, máy trong bộ 4 ra số trùng chế độ cũ, giữ đúng luật loại, không sinh Q1–Q5; cập nhật lần cuối: 2026-12-04."""

from copy import deepcopy
from dataclasses import asdict
import json
import shutil

import pytest

from src.analysis import build_aggregates as BA
from src.analysis.validation import (
    ROOT, AllModelsConfig, InputError, ValidationConfig, calculate_days_since_launch, config_from_mapping, load_config,
    model_catalog_from_data,
)

FIXTURE = json.loads((ROOT / "tests/fixtures/validation_cases.json").read_text(encoding="utf-8"))
VERSION = "rule-thu"
# Bộ 4 máy của config/analysis.yaml, thêm x9 (ngoài bộ 4) và nodate (không có ngày ra mắt).
MODELS = [{"model_id": "s23u", "launch_date": "2023-02-02", "title": "Galaxy S23 Ultra"},
          {"model_id": "s22u", "launch_date": "2022-02-25", "title": "Galaxy S22 Ultra"},
          {"model_id": "ip14prm", "launch_date": "2022-09-16", "title": "iPhone 14 Pro Max"},
          {"model_id": "xiaomi13u", "launch_date": "2023-04-18", "title": "Xiaomi 13 Ultra"},
          {"model_id": "x9", "launch_date": "2024-01-10", "title": "May thu X9"},
          {"model_id": "nodate", "title": "May chua co ngay"}]
CATALOG = model_catalog_from_data(MODELS)


def cap(cid, target, aspect, sentiment, published_at, *, spam=False, vietnamese=True, creator=False,
        compare_with=None, winner=None):
    """Một bình luận một mệnh đề và một mention của nó. Câu tự soạn, máy của video là máy được nhắc."""
    video_model = target or "s23u"
    text = f"cau tu soan {cid}"
    comment = deepcopy(FIXTURE["base_comment"])
    comment.update(comment_id=cid, video_id=f"vid_{video_model}", model=video_model, text=text, text_norm=text,
                   published_at=published_at, is_spam=spam, is_vietnamese=vietnamese, author_is_creator=creator,
                   clauses=[{"clause_id": 1, "text": text, "text_norm": text}])
    launch = (CATALOG.get(target) or {}).get("launch_date")
    mention = deepcopy(FIXTURE["base_mention"])
    mention.update(mention_id=f"{cid}#0#{aspect}", comment_id=cid, clause_text=text, video_id=f"vid_{video_model}",
                   video_model=video_model, target_model=target, aspect=aspect, sentiment=sentiment,
                   published_at=published_at, model_version=VERSION, author_is_creator=creator,
                   compare_with=compare_with, compare_winner=winner,
                   days_since_launch=calculate_days_since_launch(published_at, launch) if launch else None)
    return comment, mention


CASES = [
    cap("a1", "s23u", "pin_sac", "tich_cuc", "2023-02-05T03:00:00Z"),
    cap("a2", "s23u", "pin_sac", "tieu_cuc", "2023-02-12T03:00:00Z"),
    cap("a3", "s23u", "camera", "so_sanh", "2023-02-06T03:00:00Z", compare_with="x9", winner="target"),
    cap("a4", "s22u", "camera", "tieu_cuc", "2022-03-01T03:00:00Z"),
    cap("b1", "x9", "pin_sac", "tich_cuc", "2024-01-12T03:00:00Z"),            # ngoài bộ 4: chỉ chế độ mới đếm
    cap("b2", "x9", "man_hinh", "tieu_cuc", "2024-01-30T03:00:00Z"),           # tuần 3
    cap("b3", "x9", "gia", "khong_danh_gia", "2024-01-12T03:00:00Z", spam=True),          # loại: spam
    cap("b4", "x9", "gia", "tieu_cuc", "2024-01-12T03:00:00Z", vietnamese=False),        # loại: không tiếng Việt
    cap("b5", "x9", "gia", "tieu_cuc", "2024-01-12T03:00:00Z", creator=True),            # loại: chủ kênh
    cap("b6", "x9", "gia", "tieu_cuc", "2024-02-20T03:00:00Z"),                          # loại: ngày 41
    cap("c1", "nodate", "gia", "tieu_cuc", "2024-01-12T03:00:00Z"),                      # loại: không ngày ra mắt
    cap("c2", None, "gia", "tieu_cuc", "2024-01-12T03:00:00Z"),                          # loại: không rõ máy
]


def write_inputs(tmp_path, cases=CASES):
    p = {"mentions": tmp_path / "mentions.jsonl", "comments": tmp_path / "comments.jsonl",
         "models": tmp_path / "models.json", "config": tmp_path / "analysis.yaml"}
    p["comments"].write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c, _ in cases), encoding="utf-8")
    p["mentions"].write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for _, m in cases), encoding="utf-8")
    p["models"].write_text(json.dumps(MODELS, ensure_ascii=False), encoding="utf-8")
    shutil.copy(ROOT / "config/analysis.yaml", p["config"])
    return p


def run(p, output, *extra):
    args = ["--mentions", p["mentions"], "--comments", p["comments"], "--models", p["models"], "--config", p["config"],
            "--model-version", VERSION, "--output", output, "--bootstrap-resamples", "1000", *extra]
    return BA.main([str(a) for a in args])


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def khoa(row):
    return tuple(row[k] for k in ("target_model", "aspect", "week_since_launch", "video_id", "source", "model_version"))


@pytest.fixture
def all_models(tmp_path):
    p = write_inputs(tmp_path)
    assert run(p, tmp_path / "all", "--all-models") == 0
    return p, tmp_path / "all"


def test_all_models_counts_models_outside_the_four(all_models):
    _, out = all_models
    assert sorted(x.name for x in out.iterdir()) == ["aggregates.jsonl", "aggregation_manifest.json"]
    agg = rows(out / "aggregates.jsonl")
    assert {r["target_model"] for r in agg} == {"s23u", "s22u", "x9"}
    x9 = {(r["aspect"], r["week_since_launch"]): (r["n_pos"], r["n_neg"], r["n_neu"], r["n_cmp"])
          for r in agg if r["target_model"] == "x9"}
    assert x9 == {("pin_sac", 1): (1, 0, 0, 0), ("man_hinh", 3): (0, 1, 0, 0)}
    s23u = {r["aspect"]: (r["n_pos"], r["n_neg"], r["n_cmp"]) for r in agg if r["target_model"] == "s23u"
            and r["week_since_launch"] == 1}
    assert s23u == {"pin_sac": (1, 0, 0), "camera": (0, 0, 1)}
    assert sum(r["n_total"] for r in agg) == 6                      # a1–a4, b1, b2


def test_all_models_keeps_every_exclusion_rule_and_records_it(all_models):
    _, out = all_models
    man = json.loads((out / "aggregation_manifest.json").read_text(encoding="utf-8"))
    rep = man["aggregation_report"]
    assert man["scope"] == "all_models" and man["analysis_version"] is None
    assert rep["validation_counts"]["accepted"] == 6 and rep["validation_counts"]["excluded"] == 6
    assert rep["validation_counts"]["rejected"] == 0
    assert rep["excluded_by_reason"] == {"UNKNOWN_TARGET": 1, "NO_LAUNCH_DATE": 1, "COMMENT_SPAM": 1,
                                         "NON_VIETNAMESE": 1, "AUTHOR_IS_CREATOR": 1, "OUTSIDE_WINDOW": 1}
    assert rep["models_in_scope"] == 5 and rep["models_counted"] == 3
    # Không có máy X nên mọi cờ Q2–Q5 bằng 0.
    assert rep["eligibility_counts"]["eligible_q1"] == 6
    assert all(rep["eligibility_counts"][k] == 0 for k in ("eligible_q2", "eligible_q3b", "eligible_q4",
                                                            "eligible_q5_denominator", "eligible_q5_numerator"))
    assert rep["usage"] == "exploratory_only"                       # nhãn luật: số liệu minh họa
    assert man["output_sha256"]["aggregates.jsonl"] == BA.file_hash(out / "aggregates.jsonl")


def test_models_of_the_four_get_the_same_rows_as_the_four_model_mode(all_models, tmp_path):
    p, out = all_models
    assert run(p, tmp_path / "four") == 0
    cu = {khoa(r): r for r in rows(tmp_path / "four" / "aggregates.jsonl")}
    moi = {khoa(r): r for r in rows(out / "aggregates.jsonl") if r["target_model"] in {"s23u", "s22u", "ip14prm",
                                                                                      "xiaomi13u"}}
    assert cu.keys() == moi.keys() and cu
    bo = ("updated_at",)
    assert all({k: v for k, v in cu[x].items() if k not in bo} == {k: v for k, v in moi[x].items() if k not in bo}
               for x in cu)
    assert (tmp_path / "four" / "business_questions.json").exists()


def test_rerun_gives_the_same_aggregates(all_models, tmp_path):
    p, out = all_models
    assert run(p, tmp_path / "lai", "--all-models") == 0
    bo = lambda rs: [{k: v for k, v in r.items() if k != "updated_at"} for r in rs]
    assert bo(rows(out / "aggregates.jsonl")) == bo(rows(tmp_path / "lai" / "aggregates.jsonl"))


def test_refuses_to_write_next_to_four_model_answers(tmp_path, capsys):
    p = write_inputs(tmp_path)
    assert run(p, tmp_path / "out") == 0                           # chế độ 4 máy ghi business_questions.json
    assert run(p, tmp_path / "out", "--all-models") == 2
    assert "business_questions.json" in capsys.readouterr().err


def test_all_models_needs_a_model_version_and_no_demo(tmp_path, capsys):
    p = write_inputs(tmp_path)
    args = ["--mentions", p["mentions"], "--comments", p["comments"], "--models", p["models"], "--config",
            p["config"], "--output", tmp_path / "x", "--all-models"]
    assert BA.main([str(a) for a in args]) == 2
    assert "--model-version" in capsys.readouterr().err
    assert BA.main(["--demo", "--all-models", "--output", str(tmp_path / "d")]) == 2
    assert "--demo" in capsys.readouterr().err


def test_all_models_config_round_trip_and_scope():
    base = load_config(ROOT / "config/analysis.yaml")
    cfg = AllModelsConfig.for_catalog(base, CATALOG)
    assert cfg.scope == {"s23u", "s22u", "ip14prm", "xiaomi13u", "x9"}            # nodate không có ngày ra mắt
    assert (cfg.target_model, cfg.predecessor_model, cfg.rival_models) == ("", "", ())
    assert cfg.timezone == base.timezone and cfg.window_days == base.window_days
    data = json.loads(json.dumps(asdict(cfg)))
    assert config_from_mapping(data) == cfg
    assert type(config_from_mapping(json.loads(json.dumps(asdict(base))))) is ValidationConfig
    with pytest.raises(InputError):
        AllModelsConfig.from_mapping({**data, "target_model": "s23u"})
    with pytest.raises(InputError):
        AllModelsConfig.for_catalog(base, model_catalog_from_data([{"model_id": "nodate"}]))
