# Kịch bản video 2 phút – A7

> **Định dạng:** 1080p, 120 giây (±5), lời thoại tiếng Việt và phụ đề.
> **Quyền riêng tư:**
> - Mọi đoạn quay người đều dùng **video đầu ra của SafeSight**, tức là đã làm mờ mặt.
> - Không quay màn hình có thông tin cá nhân (taskbar, avatar, tab trình duyệt khác), nên dùng chế độ toàn màn hình (F11).
>
> **Số liệu:** lấy đúng từ [model card](../model_card.md).

## Bảng phân cảnh

| # | Thời gian | Hình ảnh | Lời thoại (đọc khoảng 2,5 từ / giây) |
|---|---|---|---|
| 1 | 0:00–0:10 | Chữ lớn trên nền tối: "2024 · 8.286 vụ tai nạn lao động · 727 người chết". Sau đó hiện logo / tên SafeSight Edge | "Năm 2024, Việt Nam có hơn tám nghìn vụ tai nạn lao động. Thiếu đồ bảo hộ và vào vùng máy đang chạy là hai nguyên nhân phòng được." |
| 2 | 0:10–0:30 | **Clip A**: video xưởng có người thiếu mũ, khung đỏ "THIẾU MŨ BẢO HỘ", mặt đã mờ | "SafeSight Edge là camera AI chạy ngay trên thiết bị, không cần Internet. Nó phát hiện người thiếu mũ hoặc áo phản quang và cảnh báo trong chưa đầy một giây." |
| 3 | 0:30–0:50 | **Clip B**: vùng cấm, máy chuyển "ĐANG CHẠY", người bước vào và khung chuyển đỏ "VÀO VÙNG CẤM" | "Vùng nguy hiểm được vẽ sẵn. Khi máy chạy, ai bước vào là có cảnh báo; khi máy dừng để bảo trì, hệ thống không báo." |
| 4 | 0:50–1:10 | **Clip C**: dashboard toàn màn hình. Chọn một cảnh báo, ảnh bằng chứng đã mờ mặt, bấm "Bác bỏ (báo nhầm)" | "Mọi cảnh báo đều được cán bộ an toàn xem lại. Ảnh lưu đã làm mờ mặt, và người duyệt có thể xác nhận hoặc bác bỏ. AI chỉ gợi ý, con người quyết định." |
| 5 | 1:10–1:40 | Ba thẻ số, mỗi thẻ khoảng 8 giây: **"Nhận ra người thiếu mũ: 98,7%"**, **"Mũ thường bị nhận nhầm: 15,6% → 5,0%"**, **"22 FPS trên CPU, không cần GPU"** | "Trên ảnh nhà máy chưa từng thấy khi huấn luyện, hệ thống nhận ra gần 99 phần trăm người thiếu mũ. Mũ lưỡi trai, nón lá không còn bị tính là mũ bảo hộ. Và nó chạy hai mươi hai khung hình mỗi giây trên CPU laptop thường." |
| 6 | 1:40–2:00 | Thẻ đỏ **"Giới hạn: báo nhầm còn ~370 lần/giờ"**, sau đó là các biểu tượng: khóa (offline), mặt mờ, "30 ngày", "không dùng để xử phạt". Kết bằng link repo | "Em nói thẳng giới hạn: báo nhầm còn cao, nên hiện chỉ dùng khi có người theo dõi. Video không rời xưởng, mặt luôn được làm mờ, dữ liệu tự xóa sau ba mươi ngày, và hệ thống không dùng để xử phạt. Mã nguồn và model card ở link bên dưới." |

## Chuẩn bị các clip

**Clip A, B** là video đầu ra đã làm mờ. Dùng video Pexels có sẵn; máy tự đổi trạng thái mỗi 4 giây để quay được cảnh vào vùng cấm:

```bash
python -m src.safesight.detect --source data/raw/demo-videos/pexels-5434219.mp4 --no-show --no-events --save runs/demo/a7-clipA.mp4
python -m src.safesight.detect --source data/raw/demo-videos/pexels-8964929.mp4 --no-show --no-events --machine-schedule 4 --save runs/demo/a7-clipB.mp4
```

Chọn đoạn có cảnh báo rõ nhất (5–20 giây) rồi cắt trong trình dựng video.

**Clip C** là dashboard. Cần có sự kiện trong nhật ký:
1. Chạy demo một lần, không có `--no-events`.
2. Mở `python -m src.safesight.dashboard`.
3. Bật F11 rồi quay màn hình. Win + G (Xbox Game Bar) quay được cửa sổ trình duyệt.

**Thẻ số:** làm bằng slide, mỗi thẻ một trang chữ to, rồi xuất ảnh.

## Kiểm tra trước khi nộp

- [ ] Tổng thời lượng 1:55–2:05
- [ ] Không khung hình nào lộ mặt chưa làm mờ, taskbar, avatar hay tab khác
- [ ] Số liệu khớp model card: 0,987; 15,6% → 5,0%; 21,6 FPS; 368 / giờ
- [ ] Có câu nói về giới hạn và câu "không dùng để xử phạt"
- [ ] Ghi nguồn video Pexels ở cuối (giấy phép Pexels)
- [ ] Upload YouTube ở chế độ *Không công khai*, dán link vào Release và bài nộp A7
