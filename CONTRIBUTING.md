# Quy trình đóng góp – MoodLens

Nhóm làm việc theo **GitHub flow**: `main` luôn ở trạng thái ổn định, mọi thay đổi đi qua nhánh riêng và Pull Request có review.

## 1. Quy trình một đầu việc

1. Nhận một **issue** trên Kanban, tự gán mình là assignee, kéo thẻ sang **In Progress**.
2. Cập nhật `main` và tạo nhánh mới:
   ```bash
   git switch main
   git pull
   git switch -c <loại>/<số-issue>-<mô-tả-ngắn>
   ```
3. Làm việc, commit theo quy ước ở mục 3.
4. Đẩy nhánh lên và mở Pull Request vào `main`:
   ```bash
   git push -u origin <tên-nhánh>
   ```
5. Điền mẫu PR, ghi `Closes #<số-issue>`.
6. Review theo mục 4; sửa nếu cần, rồi merge và xóa nhánh. Issue tự đóng, thẻ tự sang **Done**.

## 2. Đặt tên nhánh

`<loại>/<số-issue>-<mô-tả-ngắn>`, chữ thường, không dấu, nối bằng dấu gạch ngang.

| Ví dụ | Dùng khi |
|---|---|
| `feat/7-au-extraction` | Thêm tính năng |
| `fix/15-camera-permission` | Sửa lỗi |
| `docs/2-team-roles` | Tài liệu |
| `chore/1-license-gitignore` | Cấu hình, việc lặt vặt |

## 3. Commit message

Theo chuẩn [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <mô tả ngắn ở thì hiện tại, không quá 72 ký tự>
```

| type | Ý nghĩa |
|---|---|
| `feat` | Tính năng mới |
| `fix` | Sửa lỗi |
| `docs` | Tài liệu |
| `refactor` | Sửa cấu trúc mã, không đổi hành vi |
| `test` | Thêm / sửa kiểm thử |
| `chore` | Cấu hình, phụ thuộc, việc lặt vặt |
| `ci` | GitHub Actions, pipeline |

Ví dụ tốt: `feat(extract): add MediaPipe blendshape extraction for 60s video`
Ví dụ xấu: `update`, `fix bug`, `aaa`

Mỗi commit chỉ làm **một việc**. Không commit dataset, video, trọng số mô hình hay file `.env`.

## 4. Review

- `main` bắt buộc đi qua PR và mọi comment phải được resolve trước khi merge.
- Dự án hiện làm cá nhân, GitHub không cho tác giả tự approve, nên mỗi PR cần **1 self-review**: tab *Files changed* → *Review changes* → *Comment*, ghi kết quả kiểm tra theo checklist.
- Nội dung kiểm tra: đúng phạm vi issue, không lộ dữ liệu cá nhân, commit message đúng quy ước, tài liệu được cập nhật.
- Khi có thêm thành viên: nâng yêu cầu lên **1 approve** từ người khác tác giả.

## 5. Xử lý conflict

Khi PR báo *"This branch has conflicts"*:

```bash
git switch <nhánh-của-bạn>
git fetch origin
git merge origin/main
# mở file bị conflict, giữ phần đúng của cả hai bên, xóa các dấu <<<<<<< ======= >>>>>>>
git add <file>
git commit          # giữ message merge mặc định hoặc ghi rõ đã giữ phần nào
git push
```

Ghi lại trong mô tả PR: conflict ở file nào, vì sao, đã giữ nội dung nào.
