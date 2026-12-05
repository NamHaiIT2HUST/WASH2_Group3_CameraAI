# Tài liệu dự án EndoLens Edge

Mục lục tài liệu, sắp theo từng bài tập của khóa.

## A0 – Gói nghiên cứu sản phẩm

| Tiêu chí | Tài liệu | Nội dung |
|---|---|---|
| Nghiên cứu có nguồn, đã kiểm chứng | [research/solution-comparison.md](research/solution-comparison.md) | 5 sản phẩm thương mại, 6 mô hình/mã nguồn mở, khoảng trống và vị trí của EndoLens |
| | [research/datasets.md](research/datasets.md) | Khảo sát 11 dataset: quy mô, licence, cách truy cập, lý do chọn 4 bộ |
| Problem – User – KPI | [product/problem-user-kpi.md](product/problem-user-kpi.md) | Phát biểu vấn đề, 3 persona, 7 KPI đo được |
| Sơ đồ | [design/data-flow.md](design/data-flow.md) | 3 sơ đồ Mermaid: luồng dữ liệu trên thiết bị, pipeline huấn luyện, hành trình người dùng |
| Thư viện prompt | [prompts/prompts.md](prompts/prompts.md) | 5 prompt kèm mục đích và bài học, quy tắc dùng AI |

## Buổi 2 · A1 – Repo, quy trình Git & Kanban

| Yêu cầu | Tài liệu |
|---|---|
| README, LICENSE, .gitignore | [../README.md](../README.md) · [../LICENSE](../LICENSE) · [../.gitignore](../.gitignore) |
| Vai trò | [TEAM.md](TEAM.md) |
| Quy trình Git | [../CONTRIBUTING.md](../CONTRIBUTING.md) · [mẫu PR](../.github/pull_request_template.md) |
| Kanban | [GitHub Project](https://github.com/users/NamHaiIT2HUST/projects/1) |

## Buổi 3 · A1 – Data card, data policy & pipeline ẩn danh

| Tiêu chí | Tài liệu | Nội dung |
|---|---|---|
| Licence dataset đúng, trích dẫn đầy đủ | [dataset_card.md](dataset_card.md) | 4 dataset: licence trích nguyên văn + nguồn kiểm chứng, trích dẫn có DOI, rủi ro định danh, chồng lấn |
| Ẩn danh bao phủ tag định danh chính | [../src/anonymize.py](../src/anonymize.py) | 58 tag DICOM theo PS3.15 Annex E (cả trong sequence), private tag, chữ in đè trên khung hình, EXIF/GPS |
| Test tự động chứng minh ẩn danh | [../tests/test_anonymize.py](../tests/test_anonymize.py) · [CI](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/actions/workflows/tests.yml) | 63 test, chạy trên Python 3.11–3.13; CI là điều kiện bắt buộc để merge vào `main` |
| Data policy theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP | [data_policy.md](data_policy.md) | Phân loại dữ liệu, lưu trữ, quyền truy cập, thời hạn xóa, đồng ý, sự cố 72 giờ, bảng căn cứ pháp lý |
| Intended use "không chẩn đoán" | [../README.md](../README.md) · [dataset_card.md](dataset_card.md) · [data_policy.md](data_policy.md) | Ghi ở đầu cả ba tài liệu |

## Buổi 3 · A2 – Kiến trúc, BOM & bộ nhãn chất lượng

| Tiêu chí | Tài liệu | Nội dung |
|---|---|---|
| Kiến trúc đủ luồng dữ liệu, chỉ ra điểm nhạy cảm | [architecture.md](architecture.md) | 4 sơ đồ (phần cứng, thời gian thực, ngoại tuyến); bảng 8 điểm dữ liệu nhạy cảm S1–S8 kèm biện pháp; ngân sách độ trễ; xử lý lỗi |
| BOM khả thi, có chi phí và nguồn | [architecture.md#9-bom-danh-sách-linh-kiện](architecture.md#9-bom-danh-sách-linh-kiện) | 10 linh kiện, giá và link cửa hàng Việt Nam, cột "Lab có sẵn?", 3 phương án chi phí (0 đ / 1,44 tr / 11,19 tr) |
| Labeling guide rõ ràng có ví dụ | [labeling_guide.md](labeling_guide.md) | 9 quy tắc, 6 ví dụ đúng/sai minh họa, cờ trường hợp khó, quy trình |
| Nhãn đúng định dạng, ≥ 100 ảnh | `../labels/polypdb-vn-v1/` · [../src/labels.py](../src/labels.py) | Export YOLO-seg + manifest (đang gán nhãn) |
| Đo và thảo luận đồng thuận | `../labels/polypdb-vn-v1/REPORT.md` | IoU/Dice người gán ↔ chuyên gia và giữa 2 lần gán (đang làm) |

## Kế hoạch

- [ROADMAP.md](ROADMAP.md): lộ trình theo các buổi và KPI nghiệm thu.

## Lưu trữ

- [archive/moodlens-a0/](archive/moodlens-a0/README.md): đề tài cũ **MoodLens** (sàng lọc trầm cảm qua khuôn mặt) đã nộp ở bài A0. Nhóm chuyển sang EndoLens Edge ngày 05/12/2026 để bám sát khung DA3 (phân vùng ảnh y khoa, Dice/mAP, chạy trên thiết bị biên) và có dữ liệu mở với licence rõ ràng.
