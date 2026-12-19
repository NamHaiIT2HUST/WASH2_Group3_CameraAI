# SafeSight Edge: Vai trò & trách nhiệm

> WASH 2 · Nhóm 3 – Camera AI giám sát đồ bảo hộ và vùng nguy hiểm.
> Dự án đang được thực hiện **cá nhân**: một người đảm nhận tất cả vai trò bên dưới. Khi có thêm thành viên, mỗi vai trò được giao cho một người.

## Thành viên

| Thành viên | GitHub | Vai trò |
|---|---|---|
| Nguyễn Đào Nam Hải | [@NamHaiIT2HUST](https://github.com/NamHaiIT2HUST) | Tất cả vai trò bên dưới |

## Vai trò

| Vai trò | Trách nhiệm chính | Nhãn issue liên quan |
|---|---|---|
| Product Manager | Kanban, chia nhỏ việc, ưu tiên, theo dõi ROADMAP và hạn nộp, làm việc với mentor | `priority: *`, `docs` |
| Data Engineer | Tải và quản lý dataset, ánh xạ lớp, tách tập theo nguồn, gán nhãn video tự quay, quyền riêng tư dữ liệu | `data` |
| ML / Edge Engineer | Huấn luyện, đánh giá, chọn ngưỡng, xuất INT8, benchmark trên CPU / Pi 5 / Hailo | `model`, `setup` |
| Application Engineer | Pipeline camera → luật → cảnh báo, lưu sự kiện, dashboard | `feature`, `ui` |
| QA & Safety | Test tự động, CI, kịch bản độ bền, báo động giả, thử nghiệm người dùng, kiểm tra làm mờ mặt | `bug`, `setup` |

## Nguyên tắc làm việc

- **Hai luồng thay đổi:**
  - Việc nhỏ (tài liệu, sửa lặt vặt): commit thẳng lên `main`.
  - Task chính của mỗi phase: có issue trên Kanban → nhánh riêng → Pull Request, CI xanh, self-review → merge (`Closes #<số>` để tự đóng issue).
- **Self-review trước khi merge:** GitHub không cho tác giả tự approve, nên mỗi PR có ít nhất 1 review dạng *Comment* theo checklist trong mẫu PR.
- **Không commit** dataset, video, trọng số mô hình, `kaggle.json`, `.env`.
- **Chia việc với trợ lý AI:** Claude thiết kế và viết mã/tài liệu, chạy test nhanh; người thực hiện chạy các tác vụ tốn thời gian (tải dữ liệu, huấn luyện, benchmark dài) và commit/push.
- Quy ước nhánh, commit, PR: xem [CONTRIBUTING.md](../CONTRIBUTING.md). Lộ trình: [ROADMAP.md](ROADMAP.md).
