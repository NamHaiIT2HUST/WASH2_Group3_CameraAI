# A3 – Prototype v0.1: phát hiện PPE trên webcam

> Trạng thái: **đang thực hiện** – mục 2 đã có số liệu; các mục còn lại điền khi có kết quả huấn luyện, đánh giá và demo.

## 1. Mục tiêu & phạm vi
_(điền ở mục 1.7 ROADMAP)_

## 2. Dữ liệu

### 2.1 Construction-PPE (huấn luyện và chọn mô hình)

Nguồn: [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe), licence CC BY 4.0. Thống kê bằng `src/safesight/data/dataset_stats.py`.

| Chỉ số | train | val |
|---|---|---|
| Số ảnh | 800 | 200 |
| Ảnh không có đối tượng | 0 | 0 |
| Thiếu file nhãn / dòng nhãn lỗi | 0 / 0 | 0 / 0 |
| Tổng số đối tượng | 11.902 | 2.961 |

Bản phát hành hiện tại chỉ có **train và val**, không có tập test → val dùng để chọn mô hình, còn số liệu cuối cùng đo trên tập test tự quay (mục 2.2).

| Lớp gốc | Lớp dự án | train: đối tượng / ảnh | val: đối tượng / ảnh |
|---|---|---|---|
| `Person` | `person` | 1.962 / 791 | 481 / 200 |
| `helmet` | `helmet` | 1.282 / 613 | 294 / 146 |
| `no_helmet` | `no_helmet` | 634 / 337 | 179 / 91 |
| `vest` | `vest` | 1.476 / 644 | 340 / 157 |
| `no_vest` | `no_vest` | 437 / 300 | 130 / 84 |
| `gloves` | `gloves` | 1.548 / 546 | 381 / 136 |
| `no_gloves` | `no_gloves` | 839 / 340 | 203 / 94 |
| `goggles` | `goggles` | 612 / 437 | 139 / 102 |
| `no_goggle` | `no_goggles` | 265 / 227 | 82 / 56 |
| `forklift` | `forklift` | 275 / 201 | 73 / 46 |
| `boots` | _(bỏ qua)_ | 2.003 / 576 | 481 / 155 |
| `no_boots` | _(bỏ qua)_ | 569 / 244 | 178 / 71 |

| Kích thước hộp (pixel ảnh gốc) | train | val |
|---|---|---|
| Nhỏ (< 32×32) | 2.053 (17%) | 511 (17%) |
| Vừa | 3.213 (27%) | 804 (27%) |
| Lớn (≥ 96×96) | 6.636 (56%) | 1.646 (56%) |

**Nhận xét**
- **Mất cân bằng lớp:** các lớp "thiếu PPE" ít hơn hẳn lớp "có PPE" (ví dụ `no_vest` 437 so với `vest` 1.476; `no_goggle` chỉ 265 – ít nhất). Đây đúng là các lớp quan trọng nhất cho cảnh báo → cần xem AP riêng từng lớp, không chỉ mAP chung; luật trong `rules.py` vẫn báo thiếu khi không thấy PPE ở đúng vùng cơ thể, giảm phụ thuộc vào lớp `no_*`.
- **Đối tượng nhỏ chiếm 17%** (chủ yếu kính, găng, mũ ở xa) → kỳ vọng `goggles`/`gloves` có AP thấp hơn `person`/`vest`.
- **Phân bố train và val rất giống nhau** (tỷ lệ kích thước hộp trùng khớp), nên val phản ánh tốt dữ liệu cùng nguồn nhưng **không** đại diện cho camera thật → cần tập test tự quay.
- **Rò rỉ train ↔ val:** `check_split.py` không phát hiện ảnh trùng hay gần trùng giữa hai tập.
  - Lần chạy đầu dùng average hash 8×8 báo 9 cặp "gần trùng"; kiểm tra bằng mắt cho thấy đều là **báo nhầm** (các công trường khác nhau, cùng bố cục trời xám phía trên – đất phía dưới). Công cụ đã đổi sang difference hash 16×16 (256 bit), sau đó không còn cặp nào.

### 2.2 Tập test tự quay
_(điền sau mục 1.3 ROADMAP: kịch bản, số video, số ảnh, cách gán nhãn, kết quả `check_split`)_

## 3. Cấu hình huấn luyện

| | YOLO26n | YOLO26s |
|---|---|---|
| Khởi tạo | `yolo26n.pt` (COCO) | `yolo26s.pt` (COCO) |
| Dữ liệu | Construction-PPE, 12 lớp gốc, train 800 / val 200 | như bên trái |
| Epoch / dừng sớm | 100 / `patience=20` (chạy đủ 100) | 100 / `patience=20` (chạy đủ 100) |
| `imgsz` / `batch` | 640 / 16 | 640 / 8 |
| Seed | 0 | 0 |
| Phần cứng | Quadro RTX 3000 6 GB, PyTorch 2.11 + CUDA 12.8, Ultralytics 8.4.249 | như bên trái |
| Thời gian huấn luyện | 24 phút | 37 phút |
| Kích thước trọng số | 5,5 MB | 20,4 MB |

## 4. Kết quả

### 4.1 Trên tập val Construction-PPE (cùng nguồn với train – dùng để chọn mô hình)

Epoch tốt nhất (theo mAP@0.5:0.95) của cả hai mô hình là epoch 90.

| Mô hình | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|
| YOLO26n | 0,855 | 0,710 | **0,762** | 0,543 |
| YOLO26s | 0,912 | 0,759 | **0,815** | 0,600 |

- YOLO26s hơn n khoảng 5 điểm mAP@0.5, đổi lại trọng số lớn gấp ~3,7 lần và huấn luyện lâu hơn 1,5 lần.
- Recall (0,71 – 0,76) thấp hơn precision rõ rệt → mô hình bỏ sót nhiều hơn báo nhầm; với bài toán an toàn, bỏ sót là lỗi nghiêm trọng hơn → cần xem recall của từng lớp `no_*` (mục 4.2) và chọn ngưỡng theo lớp ở Phase 3.

### 4.2 AP theo từng lớp
_(điền sau khi chạy `yolo val`, mục 1.5 ROADMAP)_

### 4.3 Trên tập test tự quay (khác nguồn)
_(điền sau mục 1.3 và 1.5 ROADMAP)_

## 5. Phân tích lỗi
_(điền sau mục 1.5)_

## 6. Demo
_(điền sau mục 1.6)_

## 7. Hạn chế & kế hoạch Phase 2
_(điền ở mục 1.7)_
