# Dry-run trước pre-jury (24/01) – slide 10 phút + 5 phút Q&A

> Cấu trúc theo lộ trình chung: **vấn đề → giải pháp → demo → kết quả → kế hoạch**. Mỗi slide một ý, chữ ≥ 24 pt, số liệu lấy từ [model card](../model_card.md).

## Dàn ý slide (10 phút)

| # | Slide | Thời gian | Nội dung chính |
|---|---|---|---|
| 1 | Tiêu đề | 0:20 | SafeSight Edge · camera AI nhắc nhở đồ bảo hộ, chạy offline · tên, nhóm, WASH 2 |
| 2 | Vấn đề | 1:00 | 8.286 vụ tai nạn lao động, 727 người chết (2024). Giám sát bằng mắt không liên tục. Camera đưa lên cloud thì lộ dữ liệu công nhân |
| 3 | Giải pháp | 1:00 | Sơ đồ: camera → detector → head-check → luật vùng + trạng thái máy → lọc 5 / 8 khung → cảnh báo + ảnh mờ mặt → dashboard. Ba điểm khác biệt: gán đồ bảo hộ theo vùng cơ thể, head-check, offline |
| 4 | **Demo live** | 2:30 | Webcam: thiếu mũ → cảnh báo; bấm `m` bật máy → vào vùng cấm. Sau đó mở dashboard, xác nhận một cảnh báo và bác bỏ một cảnh báo. *Hỏng thì chuyển sang video dự phòng ngay, không sửa lỗi trên sân khấu* |
| 5 | Đánh giá trung thực | 1:00 | Chia lại SH17 theo nhiếp ảnh gia (91,8% rò rỉ ở cách chia gốc). Chọn trên val, báo cáo trên test. CI bootstrap, hiệu ghép cặp |
| 6 | Kết quả | 1:20 | Bảng KPI có ✅ / ❌: mAP công trường 0,789 ✅, nhà máy 0,617 ❌; sensitivity 0,987 ✅; 21,6 FPS ✅; báo nhầm 368 / giờ ❌ |
| 7 | Từ lỗi đến cải tiến | 1:00 | Ba vòng: mũ thường bị bỏ sót 15,6% → 5,0%, mũ tối nhận đúng 0,769 → 0,923; ảnh nén nặng 0,17 → 0,77 tìm thấy người (kèm hình v0.2 / v0.3); các issue đã đóng (#47 #48 #49 #50 #51 #52 #53) |
| 8 | Riêng tư và đạo đức | 0:40 | Offline, mờ mặt, tự xóa sau 30 ngày, người duyệt quyết định, không dùng để xử phạt. Căn cứ Luật 91/2025, NĐ 356/2025, Luật AI 134/2025 |
| 9 | Giới hạn và kế hoạch | 0:50 | Báo nhầm cao; chưa có camera nhà máy thật; mũ tối kém hơn. Ba tháng tới: video xưởng thật, xác minh ca mơ hồ, Pi 5 + Hailo |
| 10 | Kết | 0:10 | Link repo, model card, video · "Cảm ơn, em xin nhận câu hỏi" |

**Slide dự phòng cho Q&A** (để sau slide 10, chỉ mở khi được hỏi): bảng nhóm con, bảng độ trễ theo định dạng, hình reliability, bảng chọn ngưỡng. Câu trả lời mẫu: [qa-bank.md](../qa-bank.md).

## Checklist trước buổi

**Thiết bị**
- [ ] Laptop sạc đầy, mang sạc. Tắt thông báo (Focus assist), tắt cập nhật Windows
- [ ] Webcam rời, cáp, đã thử ở phòng thật
- [ ] Mũ bảo hộ (hoặc vật thay thế) để demo cảnh có mũ / không mũ
- [ ] Bộ chuyển HDMI, thử chiếu màn hình trước 15 phút

**Phần mềm (không cần mạng)**
- [ ] `python -m src.safesight.selfcheck` báo "Sẵn sàng chạy demo" ngay tại phòng
- [ ] Trọng số trong `models/`, khớp SHA-256 (`release verify`)
- [ ] Xóa `runs/events/events.db` cũ, sau đó tạo sẵn 3–5 sự kiện mới để dashboard có dữ liệu
- [ ] Mở sẵn: terminal demo, dashboard (http://127.0.0.1:7860), slide PDF, video dự phòng
- [ ] Ngắt Wi-Fi một lần để chắc demo chạy offline

**Dự phòng**
- [ ] Video dự phòng quay sẵn bằng `--save` (đã mờ mặt), mở được bằng trình phát offline
- [ ] Slide có sẵn ảnh chụp dashboard, phòng khi Gradio lỗi
- [ ] Slide xuất PDF, lưu trong USB và máy

**Kịch bản**
- [ ] Tập nói 2 lần, bấm giờ, mỗi lần ≤ 10:00
- [ ] Học thuộc 5 con số: 0,987 · 15,6% → 5,0% · 0,617 · 21,6 FPS · báo nhầm 368 / giờ
- [ ] Có người quay video buổi dry-run (nộp kèm)

## Sau buổi dry-run

| Góp ý | Ai góp ý | Sửa gì | Xong |
|---|---|---|---|
| | | | |
