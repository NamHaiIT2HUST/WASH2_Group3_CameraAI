# MoodLens: Vai trò & trách nhiệm

> WASH 2 · Camera AI hỗ trợ sàng lọc trầm cảm qua biểu cảm khuôn mặt.
> Dự án đang được thực hiện **cá nhân**: một người đảm nhận tất cả vai trò bên dưới. Khi có thêm thành viên, mỗi vai trò sẽ được giao cho một người.

## Thành viên

| Thành viên | GitHub | Vai trò |
|---|---|---|
| Nguyễn Đào Nam Hải | [@NamHaiIT2HUST](https://github.com/NamHaiIT2HUST) | Tất cả vai trò bên dưới |

## Vai trò

| Vai trò | Trách nhiệm chính | Nhãn issue liên quan |
|---|---|---|
| Product Manager | Quản lý Kanban, chia nhỏ việc, ưu tiên, chốt deadline | `priority: *` |
| Data Engineer | Xin quyền và quản lý dataset, tiền xử lý, quyền riêng tư dữ liệu | `data` |
| ML Engineer | Trích đặc trưng AU/blendshape, huấn luyện, đánh giá mô hình | `model`, `feature` |
| Frontend / QA | Giao diện demo, kiểm thử, CI, chất lượng mã | `ui`, `setup`, `bug` |

## Nguyên tắc làm việc

- **Mọi thay đổi đi qua Pull Request**, không push thẳng lên `main` (nhánh `main` đã bật branch protection, áp dụng cả với admin).
- Mỗi việc đều có **issue** trên Kanban, có người phụ trách và nhãn; PR ghi `Closes #<số>` để tự đóng issue.
- **Self-review trước khi merge:** GitHub không cho tác giả tự approve PR, nên mỗi PR phải có ít nhất 1 review dạng *Comment* do chính tác giả viết, theo checklist trong mẫu PR (đúng phạm vi issue, không lộ dữ liệu cá nhân, commit message đúng quy ước).
- Quy ước branch, commit và PR: xem [CONTRIBUTING.md](../CONTRIBUTING.md).
