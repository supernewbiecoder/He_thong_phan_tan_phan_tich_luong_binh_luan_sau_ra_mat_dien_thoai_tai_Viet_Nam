"""Mục đích: Mô tả cố định của Q1–Q6 cho tab "Trả lời câu hỏi": câu hỏi, đo bằng gì, lấy từ collection nào, tab nào vẽ, và đánh giá khả thi với đầu ra hiện có (docs/0-chung/muc-tieu.md mục 5; bảng khả thi ở docs/7-hien-thi/bao-cao.md mục 7); cập nhật lần cuối: 2026-12-06.

Đánh giá khả thi do Công việc 13 cùng Việt đề xuất ngày 02/12. Ngày 06/12 trưởng nhóm chốt phạm vi máy và cắt Q3b, Q6
khỏi bản nộp (quyết định 5, 9, 13 trong kế hoạch); phần "condition" dưới đây ghi theo các quyết định đó, còn bảng
02/12 trong bao-cao.md giữ nguyên làm bản ghi lịch sử. Số đo sống (bao nhiêu dữ liệu, bao nhiêu kiểm định làm được)
không ghi ở đây: store.questions() đếm trong DB.
"""

KHA_THI = "kha_thi"
CO_DIEU_KIEN = "co_dieu_kien"
CHUA_KHA_THI = "chua_kha_thi"

FEASIBILITY_TEXT = {KHA_THI: "Khả thi", CO_DIEU_KIEN: "Khả thi có điều kiện", CHUA_KHA_THI: "Chưa khả thi"}

QUESTIONS = [
    {"id": "Q1", "question": "X được đón nhận tốt hay dở?",
     "measure": "Net = % khen − % chê theo tuần 1–4 kể từ ngày ra mắt; so X với 50% khen, với đời trước và đối thủ",
     "source": "aggregates (số đếm), analysis_results (khoảng tin cậy, kiểm định)", "tab": "launch",
     "analysis_key": "Q1", "feasibility": KHA_THI,
     "condition": "Nhãn PhoBERT đã chấm trên tập test người gán (quyết định 13), nhưng chưa kiểm sai số mô hình "
                  "theo máy × khía cạnh, nên kiểm định chỉ là kết quả sơ bộ. Hơn ba phần tư nhận xét chỉ biết máy "
                  "nhờ máy của video (quyết định 2)."},
    {"id": "Q2", "question": "X có ưu, nhược điểm gì?",
     "measure": "% chê từng khía cạnh so với mức chê chung của X; kèm bình luận thật",
     "source": "aggregates, aspect_mentions (bình luận mẫu), analysis_results", "tab": "launch",
     "analysis_key": "Q2", "feasibility": KHA_THI,
     "condition": "Như Q1. Khía cạnh hiếm (bảo hành, độ bền, phần cứng khác) thường dưới 30 lượt khen + chê "
                  "nên chỉ mô tả, không kết luận."},
    {"id": "Q3a", "question": "So với đối thủ, X mạnh, yếu ở đâu?",
     "measure": "Ma trận khía cạnh × máy (% khen, % chê), kiểm định khác biệt giữa các máy",
     "source": "aggregates, analysis_results", "tab": "compare",
     "analysis_key": "Q3", "feasibility": CO_DIEU_KIEN,
     "condition": "Đối thủ lấy theo danh mục máy; bộ trình bày sâu là Galaxy S23 Ultra (quyết định 5). Nhiều ô "
                  "thiếu dữ liệu, đối thủ khác hãng thường dưới ngưỡng, nên phần lớn phép kiểm định không làm được."},
    {"id": "Q3b", "question": "Trong câu so sánh trực tiếp, X thắng hay thua?",
     "measure": "Tỷ lệ X thắng trong các nhận xét có máy so sánh (compare_with), hòa không vào mẫu số",
     "source": "aspect_mentions (compare_with, compare_winner)", "tab": "compare",
     "analysis_key": "Q3", "shared_with": "Q3a", "feasibility": CHUA_KHA_THI,
     "condition": "Cắt khỏi bản nộp (quyết định 9). Mô hình ra được thái độ so_sanh, nhưng bước suy luận chưa ghi "
                  "máy được so sánh (compare_with), nên chưa có nhận xét nào dùng được (Công việc 10). Người gán chỉ "
                  "thấy khoảng 2,5% bình luận có so sánh rõ hai máy."},
    {"id": "Q4", "question": "Đời trước bị chê gì, đời này đã sửa chưa?",
     "measure": "% chê từng khía cạnh của đời trước và của X, cùng giai đoạn sau ra mắt",
     "source": "aggregates, analysis_results", "tab": "compare",
     "analysis_key": "Q4", "feasibility": CO_DIEU_KIEN,
     "condition": "Cần biết đời trước (predecessor_id trong danh mục máy) và đời trước phải đủ dữ liệu trong 4 "
                  "tuần đầu."},
    {"id": "Q5", "question": "Lỗi gì cần sửa, sửa cái nào trước?",
     "measure": "Số lời chê do người đã dùng máy viết, theo khía cạnh; so nửa đầu với nửa sau cửa sổ",
     "source": "aspect_mentions (is_owner, sentiment), analysis_results", "tab": "launch",
     "analysis_key": "Q5", "feasibility": CO_DIEU_KIEN,
     "condition": "Lời chê của người đã dùng máy rất ít (người gán: khoảng 2,65% bình luận), nên chủ yếu chỉ mô tả. "
                  "Bộ loại lỗi chưa chốt (bước 4.4): hiện chia theo khía cạnh."},
    {"id": "Q6", "question": "Có tài khoản ảo seeding không, và làm lệch kết quả bao nhiêu?",
     "measure": "Tỷ lệ bình luận có dấu hiệu phối hợp (trùng câu nhiều tác giả, một tác giả rải nhiều video, dồn "
                "trong 5 phút); Net khi giữ và khi bỏ chúng",
     "source": "comments (author_hash, published_at, text_hash), aspect_mentions", "tab": "compare",
     "analysis_key": None, "feasibility": CO_DIEU_KIEN,
     "condition": "Cắt khỏi bản nộp (quyết định 9). Cần cờ minigame riêng (câu dự thi bị đếm nhầm thành trùng câu, "
                  "quyết định 15) và duyệt tay độ chính xác của các tín hiệu. Endpoint ở PR #2 (Việt), chưa gộp."},
]

# Lý do Công việc 12 không làm được một phép kiểm định (business_questions.json, answers.*.unavailable_test_reasons)
UNAVAILABLE_REASON_TEXT = {
    "concentrated_video_counts": "dữ liệu dồn vào ít video",
    "insufficient_videos": "quá ít video",
    "insufficient_count": "dưới ngưỡng số lượt khen + chê",
    "zero_denominator": "không có lượt khen chê nào",
    "insufficient_defect_mentions": "quá ít lời chê của người đã dùng",
}
# Trạng thái từng câu của Công việc 12 (answers.*.status)
ANSWER_STATUS_TEXT = {
    "ok": "Đã trả lời",
    "label_evaluation_required": "Có số, chờ nhãn đã kiểm chứng",
    "insufficient_data": "Thiếu dữ liệu",
}
