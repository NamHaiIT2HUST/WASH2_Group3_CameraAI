# Lộ trình phát triển – SafeSight Edge

> Camera AI giám sát đồ bảo hộ (PPE) và vùng nguy hiểm, chạy offline trên Raspberry Pi 5 + Hailo-8L.
> Bám theo lịch các buổi và bài nộp của khóa WASH 2, Demo Day tuần 25 – 31/01/2027.

## Tổng quan các phase

| Phase | Thời gian | Bài nộp (hạn) | Kết quả chính |
|---|---|---|---|
| 0 · Chuyển đề tài & dọn repo | 19/12 | – | Repo chuyển sang SafeSight; lưu trữ EndoLens; lõi luật an toàn + test |
| 1 · Prototype v0.1 | 19 – 21/12 | **A3** (19/12) | YOLO26 phát hiện PPE trên Construction-PPE, mAP theo lớp, video demo webcam |
| 2 · Tích hợp end-to-end | 20 – 26/12 | **A4** (26/12) | Camera → YOLO + tracking → luật vùng → cảnh báo → giao diện + nhật ký; tài liệu nền cho đề tài mới |
| 3 · Tối ưu edge & benchmark | 27/12 – 02/01 | **A5** (02/01) | ONNX/OpenVINO/Hailo INT8; độ trễ p95, FPS; ngưỡng theo lớp; calibration |
| 4 · Độ bền & thử nghiệm người dùng | 03 – 09/01 | **A6** (09/01) | Thiếu sáng, xa/gần, che khuất; báo động giả/giờ; 3–5 người dùng thử |
| 5 · Đóng gói & Demo Day | 10 – 24/01 | **A7** (23/01) | Feature freeze, model card, write-up, video 2 phút, dry-run |

KPI nghiệm thu: xem [README](../README.md#kpi-nghiệm-thu).

---

## Phase 0 · Chuyển đề tài & dọn repo (19/12) ✅

- [x] Lưu trữ EndoLens vào `docs/archive/endolens/`, giữ toàn bộ mã ở tag `archive/endolens`
- [x] README, lộ trình, dữ liệu cho SafeSight Edge
- [x] `src/safesight/rules.py`: gán PPE theo vị trí cơ thể, luật vùng + trạng thái máy, lọc báo động N/M khung
- [x] `src/safesight/privacy.py`: làm mờ vùng đầu/mặt, xóa EXIF; 13 test chạy trên CI
- [ ] Báo mentor việc đổi đề tài và xin xác nhận tiêu chí chấm A3–A7 cho đề tài mới

## Phase 1 · Prototype v0.1 (19 – 21/12) → A3

- [ ] Tải Construction-PPE (xem [lệnh tải](#dữ-liệu--lệnh-tải)), chạy thử `yolo predict` để kiểm tra môi trường
- [ ] Huấn luyện `yolo26n` (Colab/Kaggle GPU, 50–100 epoch, `imgsz=640`); so sánh với `yolo26s`
- [ ] Đánh giá trên tập val/test: mAP@0.5, mAP@0.5:0.95, precision/recall **theo từng lớp** (chú ý `no_helmet`, `no_vest`)
- [ ] `src/safesight/detect.py`: chạy mô hình trên webcam, vẽ hộp + kết quả `check_frame`
- [ ] Video demo 1–2 phút: đội/bỏ mũ, mặc/cởi áo phản quang trước webcam

## Phase 2 · Tích hợp end-to-end (20 – 26/12) → A4

- [ ] Theo dõi từng người bằng ByteTrack (`model.track`) để gắn `track_id`
- [ ] `configs/zones.yaml`: vẽ vùng nguy hiểm theo từng camera, PPE bắt buộc theo vùng
- [ ] Trạng thái máy giả lập (nút bật/tắt hoặc MQTT) → chỉ báo xâm nhập khi máy chạy
- [ ] Cảnh báo: âm thanh + viền đỏ trên màn hình; nhật ký vi phạm SQLite; ảnh bằng chứng đã làm mờ mặt
- [ ] Giao diện Gradio 2 vai trò: cán bộ an toàn (xem trực tiếp, xác nhận/bác bỏ cảnh báo), quản lý (thống kê theo khu vực/ca)
- [ ] Theo dõi thí nghiệm bằng MLflow
- [ ] Tài liệu nền cho đề tài mới: `docs/dataset_card.md`, `docs/data_policy.md`, `docs/architecture.md` (sơ đồ + BOM)

## Phase 3 · Tối ưu edge & benchmark (27/12 – 02/01) → A5

- [ ] Xuất mô hình: PyTorch → ONNX → OpenVINO (CPU) → Hailo HEF (INT8, tập hiệu chỉnh từ Construction-PPE)
- [ ] `src/safesight/benchmark.py`: 20 khung khởi động + 200 khung đo; độ trễ end-to-end p50/p95, FPS, kích thước mô hình
- [ ] So sánh mAP trước/sau INT8 cho từng lớp
- [ ] Chọn ngưỡng tin cậy riêng cho từng lớp theo "ngân sách báo động" (số báo động giả/giờ chấp nhận được)
- [ ] Calibration (temperature scaling), ECE trước/sau INT8; ca độ tin cậy thấp → "cần người xem"

## Phase 4 · Độ bền & thử nghiệm người dùng (03 – 09/01) → A6

- [ ] Tập kiểm tra biến đổi (Albumentations): thiếu sáng, nhiễu, mờ chuyển động → suy giảm mAP ≤ 15%
- [ ] Kịch bản khó: người ở xa, quay lưng, bị che khuất một phần, mũ cầm tay, nhiều người chồng lấn
- [ ] Đo báo động giả/giờ trên video tự quay ≥ 30 phút
- [ ] Xử lý lỗi: mất camera, khung hình hỏng, mô hình không tải được → tự phục hồi, ghi log
- [ ] 3–5 người dùng thử: thời gian thao tác, mức tin tưởng cảnh báo, điểm SUS

## Phase 5 · Đóng gói & Demo Day (10 – 24/01) → A7

- [ ] 10/01 feature freeze; người ngoài chạy demo từ README trong ≤ 15 phút
- [ ] Model card: dữ liệu, chỉ số theo lớp và theo điều kiện ánh sáng, giới hạn, rủi ro, cách dùng đúng
- [ ] Technical write-up, phát hành v1.0 (trọng số mô hình để ở GitHub Release, không commit)
- [ ] Video 2 phút; chạy liên tục 30 phút, lưu log; dry-run 24/01
- [ ] Bộ demo tại Demo Day: Pi 5 + camera + mũ bảo hộ + áo phản quang + băng dán đánh dấu "vùng nguy hiểm" trên sàn

---

## Dữ liệu & lệnh tải

> Chạy trong **Git Bash** tại thư mục gốc repo. Dữ liệu nằm trong `data/` (đã chặn trong `.gitignore`), **không commit, không phân phối lại**.

| # | Dataset | Vai trò | Dung lượng | Licence |
|---|---|---|---|---|
| 1 | **Ultralytics Construction-PPE** | Huấn luyện chính, có sẵn lớp thiếu PPE | ~650 MB | CC BY 4.0 |
| 2 | **SH17** | Bổ sung ảnh nhà máy, 17 lớp | ~10 GB | CC BY-NC-SA 4.0 |
| 3 | Video tự quay | Kiểm thử thực tế, đo báo động giả, demo | – | Nội bộ, có phiếu đồng ý |

```bash
mkdir -p data/raw/{construction-ppe,sh17,own-videos}
```

### 1. Construction-PPE

```bash
curl -L -C - -o data/raw/construction-ppe.zip https://github.com/ultralytics/assets/releases/download/v0.0.0/construction-ppe.zip
unzip -q -o data/raw/construction-ppe.zip -d data/raw/ && rm data/raw/construction-ppe.zip
```

> Cách nhanh hơn: Ultralytics tự tải khi huấn luyện `yolo detect train data=construction-ppe.yaml model=yolo26n.pt epochs=50 imgsz=640` (lưu vào thư mục `datasets/` theo cấu hình Ultralytics).

### 2. SH17 (qua Kaggle)

Cần tài khoản Kaggle: vào **Kaggle → Settings → API → Create New Token**, đặt file `kaggle.json` vào `~/.kaggle/` (không commit file này).

```bash
pip install kaggle
kaggle datasets download -d mugheesahmad/sh17-dataset-for-ppe-detection -p data/raw/sh17 --unzip
```

> SH17 có 17 lớp khác tên với Construction-PPE (`Helmet`, `Safety-vest`, `Head`, `Face`…). Trước khi gộp, viết script ánh xạ lớp sang bộ lớp chung của dự án.

### 3. Video tự quay

- Chỉ quay thành viên nhóm, có phiếu đồng ý; không quay người ngoài.
- Kịch bản: đội/không đội mũ, mặc/không mặc áo, đi vào/ra vùng đánh dấu, thiếu sáng, đứng xa.
- Lưu vào `data/raw/own-videos/`; đuôi video đã bị chặn trong `.gitignore`.

### Kiểm tra sau khi tải

```bash
du -sh data/raw/*
git status   # không được xuất hiện file nào trong data/
```
