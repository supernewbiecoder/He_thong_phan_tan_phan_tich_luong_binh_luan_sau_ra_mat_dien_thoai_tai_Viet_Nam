"""Mục đích: Kiểm phần nạp kết quả khai thác thêm vào MongoDB (collection explore_results kèm giờ tính đọc ở manifest, docs/6-luu-tru/dac-ta.md mục 4.9), API /api/explore và cách explore.js vẽ tab "Khai thác thêm" khi dữ liệu ít (docs/7-hien-thi/huong-dan.md mục 3); cập nhật lần cuối: 2026-12-06.

Chạy từ thư mục gốc repo:  python -m pytest tests/test_serving_explore.py -q
Dữ liệu là một kham_pha.json tự soạn, không dùng dữ liệu thật. Dùng mongomock nên không cần MongoDB; đặt
TEST_MONGO_URI để chạy lại trên MongoDB thật. Các test vẽ tab chạy app.js và explore.js bằng Node.js; máy không có
Node.js thì các test đó được bỏ qua.
"""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.labeling.final_labels import ASPECTS, DIM2_LABELS, PURPOSES
from src.serving.api.app import create_app
from src.serving.api.settings import LABEL_NAMES, PURPOSE_NAMES, Settings
from src.storage import init_db, load_db
from src.storage.verify_db import DBVerifier

SETTINGS = Settings(cache_seconds=0)


def fake_result(model_version="model-test", **changes):
    """Một kham_pha.json nhỏ, đủ hình dạng của các phần mà dashboard đọc."""
    result = {
        "explore_version": "explore-test",
        "model_version": model_version,
        "pipeline_version": "2.9",
        "number_kinds": {"direct": ["authors", "rhythm"], "illustrative": ["net_variants", "emoji"]},
        "data": {"comments": 10, "valid_comments": 8, "mentions": 9, "opinion_units": 7, "videos": 2},
        "authors": {"units": 4, "comments": 8, "share_single": 0.5, "top1pct_share": 0.25, "top10pct_share": 0.25,
                    "median": 1, "max": 3},
        "rhythm": {"hour_share": [1 / 24] * 24, "peak_hours": [20, 21, 22], "comments_with_launch": 6,
                   "weekday_share": {"thu_2": 0.5, "chu_nhat": 0.5}, "week_share": {"1": 0.75, "2": 0.25}, "median_day": 3.0},
        "net_variants": {"min_units": 2, "gap": 5.0, "summary": {},
                         "rows": [{"model": "x1", "title": "Máy X", "units": 5, "net": 20.0, "net_one_vote": 25.0,
                                   "net_like": -10.0, "net_without_new_accounts": 20.0}]},
        "emoji": {"comments_with_emoji": 2, "share_of_valid": 0.25, "top": [{"emoji": "👍", "count": 2}],
                  "top_positive_only": [], "top_negative_only": []},
        # Có trong file nhưng không khai trong number_kinds: API không trả, vì mọi số hiện ra phải có loại số.
        "chua_khai_loai": {"units": 99},
    }
    result.update(changes)
    return result


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return path


def write_manifest(path, *, sha=None, run_at="2026-01-02T03:04:05Z", limit=None):
    """kham_pha.manifest.json như src/analysis/explore_run.py ghi, cạnh `path`. `sha` mặc định là SHA-256 của chính
    file đó; có thêm vài trường lạ để kiểm bộ nạp chỉ chép trường biết trước."""
    manifest = {
        "explore_version": "explore-test", "run_at": run_at, "seconds": 1.0, "limit": limit,
        "inputs": {"comments": {"file": "data/processed/comments.jsonl", "lines_read": 10, "sha256": "c" * 64},
                   "mentions": {"file": "data/aspect_mentions.jsonl", "lines_read": 9, "sha256": "d" * 64, "la": 1},
                   "catalog": {"file": "config/pipeline.yaml", "sha256": "e" * 64},
                   "file_la": {"file": "khong_doc.jsonl"}},
        "outputs": {"kham_pha.json": {"file": "data/kham_pha/kham_pha.json",
                                      "sha256": sha or hashlib.sha256(path.read_bytes()).hexdigest()}},
    }
    return write_json(path.with_suffix(".manifest.json"), manifest)


@pytest.fixture()
def db():
    """mongomock mặc định; MongoDB thật (database tạm, xóa sau test) khi có TEST_MONGO_URI."""
    uri = os.getenv("TEST_MONGO_URI")
    if uri:
        from pymongo import MongoClient
        client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        name = f"test_explore_{uuid.uuid4().hex[:10]}"
        yield client[name]
        client.drop_database(name)
        client.close()
    else:
        import mongomock
        yield mongomock.MongoClient()["test_explore"]


def get_explore(db):
    response = TestClient(create_app(db=db, settings=SETTINGS)).get("/api/explore")
    assert response.status_code == 200
    return response.json()


# ---------------------------------------------------------------- nạp vào explore_results

def test_load_explore_keeps_one_document_per_version_pair(db, tmp_path):
    path = write_json(tmp_path / "kham_pha.json", fake_result())
    load_db.load_explore(db, path)
    message = load_db.load_explore(db, path)   # chạy lại: ghi đè, không cộng dồn
    assert db.explore_results.count_documents({}) == 1
    document = db.explore_results.find_one({}, {"_id": 0})
    assert document["explore_id"] == "explore-test|model-test" and "explore-test|model-test" in message
    assert document["explore_version"] == "explore-test" and document["model_version"] == "model-test"
    assert document["pipeline_version"] == "2.9"
    assert document["source_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert datetime.fromisoformat(document["loaded_at"]).tzinfo is not None
    assert document["result"] == fake_result()


def test_new_label_version_adds_a_document_and_api_serves_the_latest(db, tmp_path):
    load_db.load_explore(db, write_json(tmp_path / "a.json", fake_result("model-a")))
    # Đẩy lần nạp đầu về quá khứ để thứ tự không phụ thuộc độ phân giải đồng hồ của máy chạy test
    db.explore_results.update_one({"model_version": "model-a"}, {"$set": {"loaded_at": "2026-01-01T00:00:00+00:00"}})
    load_db.load_explore(db, write_json(tmp_path / "b.json", fake_result("model-b")))
    assert db.explore_results.count_documents({}) == 2
    body = get_explore(db)
    assert body["model_version"] == "model-b" and body["explore_id"] == "explore-test|model-b"
    assert body["n_documents"] == 2


@pytest.mark.parametrize("key", load_db.EXPLORE_REQUIRED)
def test_loader_refuses_file_without_required_field(db, tmp_path, key):
    result = fake_result()
    del result[key]
    with pytest.raises(ValueError, match=key):
        load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", result))
    assert db.explore_results.count_documents({}) == 0


@pytest.mark.parametrize("change, where", [
    ({"emoji": {"top": [{"emoji": "👍", "count": 2, "comment_id": "c1"}]}}, "emoji.top[0].comment_id"),
    ({"authors": {"units": 4, "author_hash": "a" * 64}}, "authors.author_hash"),
    ({"text": "một câu bình luận tự soạn"}, "text"),
])
def test_loader_refuses_comment_text_and_ids_at_any_depth(db, tmp_path, change, where):
    with pytest.raises(ValueError, match=r"định danh") as error:
        load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", fake_result(**change)))
    assert where in str(error.value)
    assert db.explore_results.count_documents({}) == 0


def test_loader_refuses_json_that_is_not_an_object(db, tmp_path):
    with pytest.raises(ValueError, match="object"):
        load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", [fake_result()]))
    assert db.explore_results.count_documents({}) == 0


def test_loader_takes_run_time_from_the_manifest_that_matches_the_file(db, tmp_path):
    path = write_json(tmp_path / "kham_pha.json", fake_result())
    write_manifest(path)
    message = load_db.load_explore(db, path)
    document = db.explore_results.find_one({}, {"_id": 0})
    assert document["computed_at"] == "2026-01-02T03:04:05Z" and document["limit"] is None
    # Chỉ chép số dòng và SHA-256 của ba file vào: không chép đường dẫn hay trường lạ
    assert document["inputs"] == {"comments": {"lines_read": 10, "sha256": "c" * 64},
                                  "mentions": {"lines_read": 9, "sha256": "d" * 64},
                                  "catalog": {"sha256": "e" * 64}}
    assert "tính lúc 2026-01-02T03:04:05Z" in message


@pytest.mark.parametrize("manifest", ["cua_lan_chay_khac", "khong_co", "hong", "khong_phai_object"])
def test_loader_leaves_run_time_empty_without_a_matching_manifest(db, tmp_path, manifest):
    path = write_json(tmp_path / "kham_pha.json", fake_result())
    if manifest == "cua_lan_chay_khac":
        write_manifest(path, sha="0" * 64)
    elif manifest == "hong":
        path.with_suffix(".manifest.json").write_text("{không phải JSON", encoding="utf-8")
    elif manifest == "khong_phai_object":
        write_json(path.with_suffix(".manifest.json"), ["kham_pha.json"])
    message = load_db.load_explore(db, path)
    document = db.explore_results.find_one({}, {"_id": 0})
    assert (document["computed_at"], document["limit"], document["inputs"]) == (None, None, None)
    assert "chưa rõ giờ tính" in message
    assert document["result"] == fake_result()   # số vẫn được nạp, chỉ giờ tính để trống


def test_reloading_an_old_file_keeps_its_run_time(db, tmp_path):
    """Nạp lại file cũ (vd --tu nap_db mà chưa tính lại): giờ nạp mới, giờ tính giữ nguyên, nhìn là biết số cũ."""
    path = write_json(tmp_path / "kham_pha.json", fake_result())
    write_manifest(path)
    load_db.load_explore(db, path)
    db.explore_results.update_one({}, {"$set": {"loaded_at": "2000-01-01T00:00:00+00:00"}})
    load_db.load_explore(db, path)
    document = db.explore_results.find_one({}, {"_id": 0})
    assert document["loaded_at"] > "2000-01-01T00:00:00+00:00"
    assert document["computed_at"] == "2026-01-02T03:04:05Z"


def test_load_all_loads_explore_and_makes_its_unique_index(db, tmp_path):
    messages = load_db.load_all(db, explore=write_json(tmp_path / "kham_pha.json", fake_result()))
    assert len(messages) == 1 and messages[0].startswith("explore_results:")
    assert any(info.get("unique") and [k for k, _ in info["key"]] == ["explore_id"]
               for info in db.explore_results.index_information().values())


def test_init_db_creates_explore_results_and_verify_db_accepts_it_empty(db):
    database = init_db.init_database(db.client, db.name)
    assert "explore_results" in init_db.COLLECTIONS and "explore_results" in database.list_collection_names()
    index = database.explore_results.index_information()["idx_explore_results_pk"]
    assert index.get("unique") and [k for k, _ in index["key"]] == ["explore_id"]
    verifier = DBVerifier(database)
    verifier.verify_unique_keys()
    assert verifier.results[-1][1], verifier.results[-1]
    verifier.verify_collections()
    # Database mới tạo thì các collection khác trống và bị báo; explore_results được phép trống nên không có trong danh sách
    assert "explore_results" not in verifier.results[-1][2].split("Chạy")[0]


# ---------------------------------------------------------------- API /api/explore

def test_explore_without_data_returns_how_to_load(db):
    body = get_explore(db)
    assert body["available"] is False
    assert "explore_run" in body["note"] and "--explore" in body["note"]
    assert body["scope_line"]


def test_explore_returns_numbers_unchanged_with_kinds_names_and_versions(db, tmp_path):
    result = fake_result()
    path = write_json(tmp_path / "kham_pha.json", result)
    load_db.load_explore(db, path)
    body = get_explore(db)
    assert body["available"] is True
    assert body["kinds"] == {"authors": "direct", "rhythm": "direct", "net_variants": "illustrative", "emoji": "illustrative"}
    # Số trả nguyên văn, không làm tròn, không tính lại
    assert body["sections"] == {name: result[name] for name in ("authors", "rhythm", "net_variants", "emoji")}
    assert body["data"] == result["data"]
    assert "chua_khai_loai" not in body["sections"]
    assert body["data_status"]["illustrative"] is True and len(body["data_status"]["reasons"]) == 2
    assert "model-test" in body["data_status"]["reasons"][0]
    assert body["explore_version"] == "explore-test" and body["pipeline_version"] == "2.9"
    assert body["source_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest() and body["n_documents"] == 1
    assert "explore-test" in body["scope_line"] and "model-test" in body["scope_line"]
    assert body["aspects"] == list(ASPECTS)
    assert set(body["label_names"]) == set(DIM2_LABELS) and all(body["label_names"].values())
    assert set(body["purpose_names"]) == set(PURPOSES) and all(body["purpose_names"].values())


def test_explore_without_illustrative_parts_shows_no_banner(db, tmp_path):
    result = fake_result(number_kinds={"direct": ["authors", "rhythm"]})
    load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", result))
    body = get_explore(db)
    assert body["data_status"] == {"illustrative": False, "reasons": []}
    assert set(body["sections"]) == {"authors", "rhythm"}


def test_explore_returns_run_time_inputs_and_low_data_threshold(db, tmp_path):
    path = write_json(tmp_path / "kham_pha.json", fake_result())
    write_manifest(path)
    load_db.load_explore(db, path)
    body = get_explore(db)
    assert body["computed_at"] == "2026-01-02T03:04:05Z" and body["limit"] is None
    assert body["inputs"]["comments"]["lines_read"] == 10 and body["inputs"]["mentions"]["lines_read"] == 9
    assert body["min_n"] == SETTINGS.min_opinionated
    line = body["scope_line"]
    assert "tính lúc 2026-01-02 03:04 UTC" in line and line.index("tính lúc") < line.index("nạp vào DB")


def test_explore_marks_a_trial_run_in_the_banner(db, tmp_path):
    path = write_json(tmp_path / "kham_pha.json", fake_result(number_kinds={"direct": ["authors", "rhythm"]}))
    write_manifest(path, limit=2000)
    load_db.load_explore(db, path)
    body = get_explore(db)
    assert body["limit"] == 2000
    # Không có phần minh họa nào, nhưng chạy thử thì vẫn hiện băng, với đúng một lý do
    assert body["data_status"]["illustrative"] is True and len(body["data_status"]["reasons"]) == 1
    assert "2.000 dòng đầu" in body["data_status"]["reasons"][0]


def test_explore_without_manifest_says_run_time_is_unknown(db, tmp_path):
    load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", fake_result()))
    body = get_explore(db)
    assert body["computed_at"] is None and "chưa rõ giờ tính" in body["scope_line"]


def test_explore_does_not_mutate_stored_document(db, tmp_path):
    result = fake_result()
    load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", result))
    before = copy.deepcopy(db.explore_results.find_one({}, {"_id": 0}))
    get_explore(db)
    assert db.explore_results.find_one({}, {"_id": 0}) == before


def test_display_names_cover_every_label_and_purpose_code():
    assert set(LABEL_NAMES) == set(DIM2_LABELS)
    assert set(PURPOSE_NAMES) == set(PURPOSES)


def test_system_tab_counts_explore_results(db, tmp_path):
    load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", fake_result()))
    system = TestClient(create_app(db=db, settings=SETTINGS)).get("/api/system").json()
    assert system["collections"]["explore_results"] == 1


def test_dashboard_has_explore_tab_and_script(db):
    client = TestClient(create_app(db=db, settings=SETTINGS))
    page = client.get("/").text
    assert 'data-tab="explore"' in page and 'id="tab-explore"' in page
    assert page.index('src="app.js"') < page.index('src="explore.js"')
    script = client.get("/explore.js")
    assert script.status_code == 200
    assert "RENDER.explore = renderExplore" in script.text
    assert "mau_duyet" not in script.text


# ---------------------------------------------------------------- explore.js vẽ gì khi dữ liệu ít (cần Node.js)

DASHBOARD = Path(__file__).resolve().parents[1] / "src" / "serving" / "dashboard"
NODE = shutil.which("node")
LOW_CHIP = '<span class="chip">ít dữ liệu</span>'
# Nạp app.js (bỏ lời gọi init() ở cuối, vốn cần trình duyệt) rồi explore.js vào một ngữ cảnh vm của Node, vẽ tab bằng
# dữ liệu của API và in ra HTML của khung tab.
RENDER_SCRIPT = r"""
const fs = require("fs"), vm = require("vm");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const panel = { innerHTML: "" };
const context = vm.createContext({ DATA: input.data, document: { querySelector: (s) => (s === "#tab-explore" ? panel : null) } });
const app = fs.readFileSync(input.app, "utf8").replace(/^init\(\);\s*$/m, "");
vm.runInContext(app + "\n" + fs.readFileSync(input.explore, "utf8") + "\nRENDER.explore(DATA);", context);
process.stdout.write(panel.innerHTML);
"""


def render_tab(body):
    payload = json.dumps({"app": str(DASHBOARD / "app.js"), "explore": str(DASHBOARD / "explore.js"), "data": body})
    done = subprocess.run([NODE, "-e", RENDER_SCRIPT], input=payload, capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout


def sparse_result():
    """Kho mới cào được vài ngày: các phần đủ hình dạng nhưng ít hàng, hay không hàng nào vượt ngưỡng."""
    return fake_result(
        number_kinds={"direct": ["authors", "shared_audience", "brand_overlap", "rhythm", "account_age"],
                      "illustrative": ["net_variants", "rebuttal", "prices", "defect_clusters", "emoji"]},
        shared_audience={"min_authors": 1000, "models_considered": 0, "authors_by_model": {}, "top_pairs": [],
                         "neighbors": {}, "same_brand_neighbor_share": None,
                         "declared_rivals": {"models_with_rivals": 0, "declared": 0, "in_top_neighbors": 0, "rows": []},
                         "jaccard_median_rival_pairs": None, "jaccard_median_other_pairs": None,
                         "rival_pairs_considered": 0, "matrix": {"models": [], "titles": [], "values": []}},
        brand_overlap={"authors": 4, "authors_multi_brand": 1, "multi_brand_share": 0.25, "authors_by_brand": {},
                       "also_wrote_under": {}},
        account_age={"known": 8, "unknown": 0, "negative": 0, "bucket_share": {"duoi_7_ngay": 0.25, "tren_3_nam": 0.75},
                     "median_days": 400.0, "new_account_days": 30, "new_account_share": 0.25, "models_considered": 0,
                     "median_model_new_share": None, "top_models": []},
        net_variants={"min_units": 300, "gap": 5.0, "rows": [], "summary": {}},
        rebuttal={"replies_compared": 1, "overall": {"opposite": 1, "same": 0, "mixed": 0, "rebuttal_share": 1.0},
                  "by_aspect": {}, "by_brand": {}, "min_pairs": 100},
        prices={"comments_with_price": 1, "share_of_valid": 0.125, "comments_assigned": 1, "min_comments": 30,
                "rows": []},
        defect_clusters={},
        emoji={"comments_with_emoji": 0, "share_of_valid": 0.0, "top": [], "top_positive_only": [],
               "top_negative_only": []},
    )


def big_result():
    """Như fake_result, nhưng số đếm nền của mọi tỷ lệ từ vài trăm trở lên."""
    return fake_result(
        data={"comments": 20000, "valid_comments": 18000, "mentions": 15000, "opinion_units": 12000, "videos": 400},
        authors={"units": 5000, "comments": 18000, "share_single": 0.6, "top1pct_share": 0.1, "top10pct_share": 0.4,
                 "median": 1, "max": 90},
        rhythm={"hour_share": [1 / 24] * 24, "peak_hours": [20, 21, 22], "comments_with_launch": 15000,
                "weekday_share": {"thu_2": 0.5, "chu_nhat": 0.5}, "week_share": {"1": 0.75, "2": 0.25},
                "median_day": 3.0},
        net_variants={"min_units": 300, "gap": 5.0,
                      "summary": {"net_like": {"models": 40, "median_abs_diff": 2.0, "max_abs_diff": 9.0,
                                               "max_model": "x1", "models_diff_ge_gap": 3, "sign_flips": []}},
                      "rows": [{"model": "x1", "title": "Máy X", "units": 500, "net": 20.0, "net_one_vote": 25.0,
                                "net_like": -10.0, "net_without_new_accounts": 20.0}]},
        emoji={"comments_with_emoji": 2000, "share_of_valid": 0.11, "top": [{"emoji": "👍", "count": 900}],
               "top_positive_only": [], "top_negative_only": []},
    )


@pytest.mark.skipif(NODE is None, reason="cần Node.js để chạy explore.js")
def test_tab_says_not_enough_data_with_the_threshold_and_marks_small_counts(db, tmp_path):
    path = write_json(tmp_path / "kham_pha.json", sparse_result())
    write_manifest(path, limit=2000)
    load_db.load_explore(db, path)
    html = render_tab(get_explore(db))
    # Phần không có hàng nào vượt ngưỡng ghi rõ ngưỡng, thay cho bảng chỉ có tiêu đề
    for text in ("hai máy có từ 1.000 người viết", "hai hãng có từ 1.000 người viết",
                 "Chưa có máy nào có từ 300 lượt khen chê", "Chưa có nhãn nào có từ 100 lượt phản bác hay đồng tình",
                 "Chưa có hãng nào có từ 100 lượt phản bác hay đồng tình", "Chưa có máy nào có từ 30 bình luận nhắc giá",
                 "Chưa có nhãn nào có từ 100 tài liệu", "Chưa có bình luận hợp lệ nào có emoji",
                 "Chưa có máy nào có từ 1.000 bình luận biết tuổi tài khoản"):
        assert text in html, text
    assert html.count("Chưa đủ dữ liệu.") == 9
    assert not re.search(r"(?<![\d.])0 máy", html)   # không viết "gồm 0 máy", "Với 0 máy"
    # Tỷ lệ tính trên dưới 30 đơn vị mang chip: 4 người viết, 1 lượt phản bác hay đồng tình
    assert f"50,0%{' ' + LOW_CHIP}" in html and f"100,0%{' ' + LOW_CHIP}" in html
    # Ô trống (chưa máy nào đủ bình luận) không mang chip: không có số nào để cảnh báo
    assert '<div class="value">–</div><div class="label">Trung vị theo máy</div>' in html
    assert "Tính lúc 2026-01-02 03:04 UTC trên 10 dòng tầng 2 và 9 dòng nhận xét (chạy thử: chỉ đọc 2.000 dòng đầu mỗi file)." in html


@pytest.mark.skipif(NODE is None, reason="cần Node.js để chạy explore.js")
def test_tab_with_enough_data_has_no_low_data_marks(db, tmp_path):
    load_db.load_explore(db, write_json(tmp_path / "kham_pha.json", big_result()))
    html = render_tab(get_explore(db))
    assert "Người viết chỉ viết một lần" in html and "Net bình thường và Net theo like" in html
    assert LOW_CHIP not in html and "Chưa đủ dữ liệu" not in html
    assert "Chưa rõ giờ tính" in html   # nạp không kèm manifest
