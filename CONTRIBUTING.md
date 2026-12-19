# Quy trình đóng góp – SafeSight Edge

Nhóm làm việc theo **GitHub flow** với hai luồng:

| Loại thay đổi | Cách làm |
|---|---|
| **Việc nhỏ**: sửa tài liệu, lỗi chính tả, cập nhật checklist ROADMAP | Commit thẳng lên `main` (chủ repo được phép bypass branch protection) |
| **Task chính** của một phase: tính năng, mô hình, dữ liệu, thay đổi CI | Issue → nhánh riêng → Pull Request có CI xanh và self-review (mục 1) |

`main` luôn phải chạy được: trước khi commit thẳng lên `main`, chạy `pytest` trên máy.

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
| `feat/45-webcam-demo` | Thêm tính năng |
| `fix/52-camera-reconnect` | Sửa lỗi |
| `docs/58-dataset-card` | Tài liệu |
| `data/41-classes-yaml` | Dữ liệu, ánh xạ lớp, tách tập |
| `chore/40-agpl-licence` | Cấu hình, việc lặt vặt |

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

Scope gợi ý: `rules`, `privacy`, `detector`, `data`, `train`, `edge`, `ui`, `events`, `ci`, `roadmap`.

Ví dụ tốt: `feat(detector): wrap YOLO26 and map classes to project schema`
Ví dụ xấu: `update`, `fix bug`, `aaa`

Mỗi commit chỉ làm **một việc**. Không commit dataset, video, trọng số mô hình, `kaggle.json` hay file `.env`.

> Trong Git Bash, nếu message có dấu `!` (ví dụ `refactor!:`), dùng **ngoặc đơn** `'...'` thay vì ngoặc kép để tránh lỗi `event not found`.

## 4. Review

- PR vào `main` cần CI (pytest trên Python 3.11 – 3.13) xanh và mọi comment đã được resolve.
- Dự án hiện làm cá nhân, GitHub không cho tác giả tự approve, nên mỗi PR cần **1 self-review**: tab *Files changed* → *Review changes* → *Comment*, ghi kết quả kiểm tra theo checklist.
- Nội dung kiểm tra: đúng phạm vi issue, có test cho mã mới, không lộ dữ liệu cá nhân (ảnh bằng chứng đã làm mờ mặt), commit message đúng quy ước, tài liệu và checklist ROADMAP được cập nhật.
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
