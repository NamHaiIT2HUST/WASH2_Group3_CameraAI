# [Lưu trữ] EndoLens Edge – Bài A1, A2 (05/12 – 18/12/2026)

Đề tài thứ hai của nhóm: hộp AI phát hiện/phân vùng polyp trên video nội soi đại tràng. Nhóm dừng đề tài này ngày 19/12/2026 và chuyển sang **SafeSight Edge** (giám sát đồ bảo hộ bằng camera AI) vì EndoLens không demo được bằng camera thật, khó kiểm thử với người dùng thật và khó giải thích với người ngoài ngành.

## Tài liệu đã nộp

| Bài | Tài liệu |
|---|---|
| A0 (làm lại cho EndoLens) | [research/solution-comparison.md](research/solution-comparison.md) · [research/datasets.md](research/datasets.md) · [product/problem-user-kpi.md](product/problem-user-kpi.md) · [design/data-flow.md](design/data-flow.md) · [prompts/prompts.md](prompts/prompts.md) |
| Buổi 3 · A1 – Data card, data policy, ẩn danh | [dataset_card.md](dataset_card.md) · [data_policy.md](data_policy.md) · [code/src/anonymize.py](code/src/anonymize.py) · [code/tests/test_anonymize.py](code/tests/test_anonymize.py) |
| Buổi 3 · A2 – Kiến trúc, BOM, nhãn | [architecture.md](architecture.md) · [labeling_guide.md](labeling_guide.md) · [code/src/labels.py](code/src/labels.py) |
| Lộ trình | [ROADMAP.md](ROADMAP.md) |

## Mã nguồn đầy đủ

Mã trong `code/` chỉ để tham khảo, không còn chạy trong CI. Trạng thái đầy đủ của EndoLens (gồm bộ nhãn `polypdb-vn-v1` và script chuẩn bị nhãn) được giữ nguyên ở tag Git:

```bash
git checkout archive/endolens
```

Kiến thức tái sử dụng cho SafeSight Edge: xóa EXIF/GPS, quy trình data policy theo Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, CI kiểm thử tự động, cách chọn ngưỡng và lọc báo động giả theo thời gian.
