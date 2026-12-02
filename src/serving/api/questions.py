"""Mục đích: Mô tả cố định của Q1–Q6 cho tab "Trả lời câu hỏi": câu hỏi, đo bằng gì, lấy từ collection nào, tab nào vẽ, và đánh giá khả thi với đầu ra hiện có (docs/0-chung/muc-tieu.md mục 5; bảng khả thi ở docs/7-hien-thi/bao-cao.md mục 7); cập nhật lần cuối: 2026-12-02.

Đánh giá khả thi là ĐỀ XUẤT của Công việc 13 cùng Việt, chờ trưởng nhóm duyệt (quyết định 5 trong kế hoạch).
Sửa ở đây thì sửa cùng bảng trong bao-cao.md. Số đo sống (bao nhiêu dữ liệu, bao nhiêu kiểm định làm được) không
ghi ở đây: store.questions() đếm trong DB.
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
     "condition": "Cần nhãn của mô hình đã chấm trên tập test (bước 3.5) thay luật rule-v1.1. Hơn ba phần tư "
                  "nhận xét chỉ biết máy nhờ đoán theo video (quyết định 2)."},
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
     "condition": "Phải chốt đối thủ cùng thời điểm cho từng máy (quyết định 5, Công việc 2). Nhiều ô thiếu dữ "
                  "liệu: phần lớn phép kiểm định dự kiến không làm được."},
    {"id": "Q3b", "question": "Trong câu so sánh trực tiếp, X thắng hay thua?",
     "measure": "Tỷ lệ X thắng trong các nhận xét có máy so sánh (compare_with), hòa không vào mẫu số",
     "source": "aspect_mentions (compare_with, compare_winner)", "tab": "compare",
     "analysis_key": "Q3", "shared_with": "Q3a", "feasibility": CHUA_KHA_THI,
     "condition": "Luật rule-v1.1 không nhận câu so sánh nên không có nhận xét nào có máy so sánh. Chỉ làm được "
                  "khi mô hình ra được thái độ so_sanh và máy so sánh (Công việc 10). Người gán chỉ thấy khoảng "
                  "2,5% bình luận có so sánh rõ hai máy."},
    {"id": "Q4", "question": "Đời trước bị chê gì, đời này đã sửa chưa?",
     "measure": "% chê từng khía cạnh của đời trước và của X, cùng giai đoạn sau ra mắt",
     "source": "aggregates, analysis_results", "tab": "compare",
     "analysis_key": "Q4", "feasibility": CO_DIEU_KIEN,
     "condition": "Cần biết đời trước (predecessor_id trong danh mục máy) và đời trước phải đủ dữ liệu trong 4 "
                  "tuần đầu. Với bộ s23u/s22u hiện tại chưa phép kiểm định nào làm được."},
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
     "condition": "Q6 chưa được nhóm chốt. Cần cờ minigame riêng (câu dự thi bị đếm nhầm thành trùng câu) và "
                  "duyệt tay độ chính xác của các tín hiệu. Endpoint ở PR #2 (Việt)."},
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
