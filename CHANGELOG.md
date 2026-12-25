# Changelog

Theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Trước v1.0 không có bản phát hành, nên các mốc được ghi theo bài nộp (A3–A6). Số liệu chi tiết nằm trong báo cáo của từng mốc.

## [1.0.0] – dự kiến 22/01/2027

Cấu hình phát hành: **v0.3-s + head-check v3, ngưỡng 0,50** ([p5-v03.md](docs/experiments/p5-v03.md), [p5-issues.md](docs/experiments/p5-issues.md), [model card](docs/model_card.md)).

### Thêm
- Detector **v0.3-s** huấn luyện thêm với 3.275 ảnh tăng cường (độ phân giải thấp + JPEG, nhiễu, mờ, thiếu sáng). Ở ảnh 320 px + JPEG 15, tỷ lệ tìm thấy người tăng từ 0,17 lên 0,77 (#47).
- **Mẫu âm khó cho head-check** (từ bản v2): 68 ca đã duyệt bằng mắt (nón lá, mũ cối…). Tỷ lệ bỏ sót người đội mũ thường giảm từ 15,6% xuống 5,0% với v1.0 (v2: 2,1%) (#48).
- Cài đặt bằng một lệnh: `scripts/setup.sh`.
- Lệnh tự kiểm tra `python -m src.safesight.selfcheck`.
- Trọng số phát hành qua GitHub Release, kiểm tra SHA-256 với `configs/models.lock.json` (`release.py pack | fetch | verify`).
- **Head-check v3**: thêm mũ tối thật và ảnh làm tối cân bằng hai lớp. Mũ tối được nhận đúng 0,769 → 0,923 (#50).
- Sửa 11 nhãn SH17-test, báo cáo cả nhãn gốc và nhãn đã sửa (#52).
- Độ tin cậy hiển thị của detector dùng isotonic: ECE 0,085 → 0,020 (#51).
- Camera IP: timeout mở / đọc 5 giây, hết cảnh đứng hình khi rớt mạng; script `camera_check.py` (#54).
- Bản OpenVINO INT8 của v0.3-s và head-check: 21,6 FPS trên CPU laptop, độ chính xác không giảm có ý nghĩa.
- Tài liệu: [model card](docs/model_card.md), [write-up PDF](docs/writeup/), [mẫu thông báo cho người lao động](docs/notice-template.md), [bộ câu hỏi Q&A](docs/qa-bank.md).

### Thay đổi
- `detect.py` mặc định dùng cấu hình v1.0: v0.3-s, head-check v3, override, ngưỡng 0,50. Ngưỡng được chọn trên val theo tiêu chí đặt trước (#53). Tắt head-check bằng `--head-check none`.

### Đã biết
- Báo động giả vẫn vượt KPI: 368 lần / giờ, so với mục tiêu ≤ 2 (#46).
- Đổi sang head-check v3 thì bỏ sót nhiều hơn v2 (30 so với 18 trên 2.239 đầu không mũ); mũ thường bị bỏ sót 5,0% (v2: 2,1%).
- mAP trên ảnh gốc SH17 giảm 0,02 so với v0.2.

## A6 – độ bền, thiên lệch, ổn định (09/01/2027) · [robustness.md](docs/robustness.md)

### Thêm
- Bộ test 5 điều kiện ảnh × 3 mức, so ghép cặp với ảnh gốc.
- Phân tích nhóm con theo kích thước đầu, màu mũ và loại che đầu (gán tay, trọng số Horvitz–Thompson).
- Đo báo động giả trên video người tuân thủ.
- Chạy liên tục 30 phút.
- **Giám sát chất lượng khung hình**: báo "Chất lượng hình ảnh thấp" thay vì im lặng thất bại.
- Tự kết nối lại khi mất camera, hiện "MẤT TÍN HIỆU" thay vì dừng chương trình.
- Ngưỡng chiều cao người 80 px: người ở quá xa không được kiểm tra đồ bảo hộ.
- Làm mờ chỉ phần mặt, giữ phần vỏ mũ để người duyệt còn nhìn thấy.
- Bộ tài liệu thử nghiệm người dùng (đồng ý tham gia, nhiệm vụ, SUS).
- 9 issue cải tiến (#46–#54).

### Sửa
- Rò RAM 5,2 MB / phút do cache ảnh chữ; còn 0,6 MB / phút.

## A5 – tối ưu edge & benchmark · [benchmark.md](docs/benchmark.md)

### Thêm
- Xuất ONNX, OpenVINO FP32 và INT8, kèm độ chính xác theo định dạng và CI ghép cặp.
- Benchmark độ trễ end-to-end, mỗi cấu hình chạy trong một tiến trình riêng, có proxy 4 nhân.
- Chọn ngưỡng trên val theo tiêu chí đặt trước.
- Temperature scaling cho độ tin cậy hiển thị.

### Thay đổi
- Tối ưu khâu vẽ khung hình: từ 28 ms xuống 8 ms trên ảnh 1080p.

## A4 – tích hợp hệ thống · [a4-integration.md](docs/experiments/a4-integration.md)

### Thêm
- Detector **v0.2** học thêm ảnh nhà máy SH17: mAP50 trên SH17-test tăng từ 0,46 lên 0,63.
- **Head-check** (YOLO26n-cls) kiểm tra lại vùng đầu.
- Nhật ký vi phạm SQLite kèm ảnh bằng chứng đã làm mờ.
- **Dashboard** để xác nhận hoặc bác bỏ cảnh báo.
- Theo dõi thí nghiệm bằng MLflow.

## A3 – prototype v0.1 · [a3-prototype.md](docs/experiments/a3-prototype.md)

### Thêm
- Prototype đầu tiên: YOLO26n/s trên Construction-PPE, theo dõi từng người bằng ByteTrack.
- Gán đồ bảo hộ theo vùng cơ thể.
- Luật vùng cấm theo trạng thái máy.
- Cảnh báo theo đợt (5 / 8 khung).
- Làm mờ vùng đầu.
- Tập test SH17 chia lại theo nhiếp ảnh gia, chống rò rỉ 91,8% trong cách chia chính thức.
