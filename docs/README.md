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

| Yêu cầu | Tài liệu |
|---|---|
| Data card | `dataset_card.md` (đang làm) |
| Data policy | `data_policy.md` (đang làm) |
| Pipeline ẩn danh + test | `../src/anonymize.py`, `../tests/` (đang làm) |

## Kế hoạch

- [ROADMAP.md](ROADMAP.md): lộ trình theo các buổi và KPI nghiệm thu.

## Lưu trữ

- [archive/moodlens-a0/](archive/moodlens-a0/README.md): đề tài cũ **MoodLens** (sàng lọc trầm cảm qua khuôn mặt) đã nộp ở bài A0. Nhóm chuyển sang EndoLens Edge ngày 05/12/2026 để bám sát khung DA3 (phân vùng ảnh y khoa, Dice/mAP, chạy trên thiết bị biên) và có dữ liệu mở với licence rõ ràng.
