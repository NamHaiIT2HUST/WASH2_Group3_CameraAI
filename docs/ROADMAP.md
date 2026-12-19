# Lộ trình phát triển – SafeSight Edge

> Camera AI giám sát đồ bảo hộ (PPE) và vùng nguy hiểm, chạy offline trên Raspberry Pi 5 + Hailo-8L.
> Bám theo lịch các buổi và bài nộp của khóa WASH 2, Demo Day tuần 25 – 31/01/2027.

GitHub hiển thị mục lục tự động ở nút ☰ góc trên bên phải file.

---

## Tổng quan

| Phase | Thời gian | Bài nộp (hạn) | Mục tiêu | Mốc nghiệm thu |
|---|---|---|---|---|
| 0 · Chuyển đề tài | 19/12 | – | Repo sạch, lõi luật an toàn có test | ✅ PR #39 đã merge |
| 1 · Prototype v0.1 | 19 – 21/12 | **A3** (19/12) | Mô hình phát hiện PPE đầu tiên chạy trên webcam | mAP@0.5 ≥ 0,60; video demo |
| 2 · Tích hợp end-to-end | 22 – 26/12 | **A4** (26/12) | Hệ thống hoàn chỉnh trên laptop: camera → cảnh báo → dashboard | Demo 1 kịch bản trọn vẹn, nhật ký vi phạm |
| 3 · Tối ưu edge | 27/12 – 02/01 | **A5** (02/01) | Chạy thời gian thực trên thiết bị edge (CPU laptop; Pi 5 + Hailo-8L nếu có) | CPU: ≥ 5 FPS, p95 ≤ 200 ms; mAP INT8 giảm ≤ 3 điểm |
| 4 · Độ bền & người dùng | 03 – 09/01 | **A6** (09/01) | Chịu được điều kiện thật, người dùng tin được | Suy giảm ≤ 15%, ≤ 2 báo động giả/giờ, SUS ≥ 70 |
| 5 · Đóng gói & Demo Day | 10 – 24/01 | **A7** (23/01) | Bản v1.0 người ngoài chạy được, bộ demo sẵn sàng | README ≤ 15 phút, chạy 30 phút không lỗi |

## Nền tảng phát triển: laptop trước, phần cứng là mở rộng

Mọi chặng đều làm được trên **laptop + webcam**; KPI độ trễ của khóa DA3 chấp nhận "Pi 5 / CPU laptop". Raspberry Pi 5 + Hailo-8L là **phần mở rộng không bắt buộc** (mượn lab HaUI nếu có).

| Thành phần | Phần cứng thật | Thay thế trên laptop |
|---|---|---|
| Camera | Pi Camera / camera công nghiệp | Webcam, file video, điện thoại làm IP camera (DroidCam / IP Webcam) |
| Hiện trường | Xưởng thật | Video tự quay, băng dán vàng đen đánh dấu "vùng nguy hiểm" trên sàn |
| Trạng thái máy | Cảm biến dòng điện | Nút bật/tắt trên giao diện hoặc MQTT chạy trên laptop |
| Còi / đèn cảnh báo | Còi, đèn tháp qua GPIO | Âm thanh loa laptop + viền đỏ trên màn hình |
| Bộ tăng tốc AI | Hailo-8L | OpenVINO INT8 trên CPU (giới hạn 4 nhân để gần với Pi); chế độ giả lập của Hailo SDK chỉ kiểm tra độ chính xác sau INT8 |

Code thiết kế theo `--backend torch|onnx|openvino` (thêm `hailo` khi có phần cứng). Báo cáo ghi rõ **số nào đo thật, số nào là ước tính** từ benchmark công bố.

**Nhịp làm việc:** việc nhỏ (tài liệu, sửa lặt vặt) commit thẳng lên `main`; khi vào task chính của từng phase mới tạo issue trên Kanban → mỗi issue một nhánh (`feat/<số>-<tên>`) → PR có mô tả + CI xanh → merge → cập nhật checklist trong file này.

---

## Kiến trúc mục tiêu

```mermaid
flowchart LR
    CAM[Camera<br/>USB / Pi Cam / RTSP / file video] --> SRC[sources.py<br/>đọc khung, tự kết nối lại]
    SRC --> DET[detector.py<br/>YOLO26: người + PPE<br/>PyTorch / ONNX / Hailo]
    DET --> TRK[ByteTrack<br/>track_id cho từng người]
    TRK --> RULE[rules.py ✅<br/>gán PPE theo cơ thể<br/>luật vùng + trạng thái máy]
    MACH[Trạng thái máy<br/>nút giả lập / MQTT] --> RULE
    ZCFG[configs/zones.yaml] --> RULE
    RULE --> DEB[AlarmDebouncer ✅<br/>N/M khung + cooldown]
    DEB --> ALERT[alerts.py<br/>còi, viền đỏ, thông báo]
    DEB --> PRIV[privacy.py ✅<br/>làm mờ đầu/mặt]
    PRIV --> STORE[(events.db SQLite<br/>+ ảnh bằng chứng đã làm mờ)]
    STORE --> UI[Gradio dashboard<br/>xem trực tiếp · duyệt cảnh báo · thống kê]
```

| Mô-đun | File | Phase | Trạng thái |
|---|---|---|---|
| Luật an toàn | `src/safesight/rules.py` | 0 | ✅ |
| Quyền riêng tư | `src/safesight/privacy.py` | 0 | ✅ |
| Bộ phát hiện | `src/safesight/detector.py` | 1 | ⬜ |
| Demo webcam | `src/safesight/detect.py` | 1 | ⬜ |
| Nguồn camera | `src/safesight/sources.py` | 2 | ⬜ |
| Cấu hình vùng | `src/safesight/config.py` + `configs/zones.yaml` | 2 | ⬜ |
| Trạng thái máy | `src/safesight/machine.py` | 2 | ⬜ |
| Cảnh báo | `src/safesight/alerts.py` | 2 | ⬜ |
| Lưu sự kiện | `src/safesight/events.py` | 2 | ⬜ |
| Pipeline chính | `src/safesight/app.py` | 2 | ⬜ |
| Dashboard | `src/safesight/ui.py` | 2 | ⬜ |
| Benchmark | `src/safesight/benchmark.py` | 3 | ⬜ |
| Đánh giá độ bền | `src/safesight/robustness.py` | 4 | ⬜ |

---

## Phase 0 · Chuyển đề tài & dọn repo (19/12) ✅

- [x] Lưu trữ EndoLens vào `docs/archive/endolens/`, mã đầy đủ ở tag `archive/endolens`
- [x] README, lộ trình, hướng dẫn tải dữ liệu cho SafeSight Edge
- [x] `rules.py`: gán PPE theo vị trí cơ thể, luật vùng + trạng thái máy, lọc báo động N/M khung
- [x] `privacy.py`: làm mờ vùng đầu/mặt, xóa EXIF; 13 test chạy trên CI
- [ ] Báo mentor việc đổi đề tài, xin xác nhận tiêu chí chấm A3 – A7 (và gia hạn A3 nếu cần)
- [ ] Đóng các issue EndoLens trên Kanban, tạo issue mới theo file này

---

## Phase 1 · Prototype v0.1 (19 – 21/12) → A3

**Mục tiêu:** có mô hình phát hiện PPE đầu tiên, chạy trên webcam, kèm số liệu đánh giá và video demo.

### 1.1 Môi trường & dữ liệu (½ ngày)
- [ ] `pip install -r requirements-ml.txt`; chạy `yolo checks` không lỗi
- [ ] Tải Construction-PPE (xem [lệnh tải](#1-construction-ppe))
- [ ] `notebooks/01_eda.ipynb`: đếm số ảnh, số đối tượng mỗi lớp, kích thước hộp; xem 20 ảnh ngẫu nhiên
- [ ] Ghi nhận mất cân bằng lớp (các lớp `no_*`, `goggles` thường ít) → quyết định trọng số / tăng cường dữ liệu

### 1.2 Thiết kế bộ lớp của dự án (1 giờ)
- [ ] `configs/classes.yaml`: bộ lớp chung `person, helmet, no_helmet, vest, no_vest, gloves, goggles, forklift`
  - Giữ `forklift`: xe nâng là nguồn nguy hiểm, dùng cho luật "người đứng gần xe nâng" ở Phase 4
  - Bỏ `boots`, `no_boots` ở v0.1 (camera trên cao khó thấy chân)
- [ ] Ghi lý do chọn lớp vào `docs/experiments/a3-prototype.md`

### 1.3 Huấn luyện baseline (½ ngày, chủ yếu chờ GPU)
- [ ] Huấn luyện trên Colab/Kaggle (GPU T4):
  ```bash
  yolo detect train data=construction-ppe.yaml model=yolo26n.pt epochs=100 imgsz=640 batch=16 patience=20 project=runs name=v0.1-n
  ```
- [ ] Huấn luyện thêm `yolo26s.pt` cùng cấu hình để so sánh tốc độ/độ chính xác
- [ ] Tải `best.pt` về máy, lưu ngoài repo (Google Drive / GitHub Release); ghi lại link + cấu hình

### 1.4 Đánh giá & phân tích lỗi (½ ngày)
- [ ] `yolo detect val model=runs/v0.1-n/weights/best.pt data=construction-ppe.yaml split=val`
- [ ] Bảng **AP theo từng lớp**, precision/recall, ma trận nhầm lẫn
- [ ] Xem 20 ca sai (bỏ sót, báo nhầm), phân nhóm nguyên nhân: nhỏ/xa, che khuất, mũ cầm tay, nhầm màu áo
- [ ] Viết kết quả vào `docs/experiments/a3-prototype.md`

### 1.5 Demo webcam (½ ngày)
- [ ] `src/safesight/detector.py`: lớp `Detector` bọc mô hình YOLO, trả về `list[Detection]` (thống nhất với `rules.py`)
- [ ] `src/safesight/detect.py`: đọc webcam → `Detector` → `check_frame` → `AlarmDebouncer` → vẽ hộp, vùng, cảnh báo; hiển thị FPS
  ```bash
  python -m src.safesight.detect --source 0 --weights models/v0.1-n.pt
  ```
- [ ] Test cho `detector.py` bằng mô hình giả (không cần tải trọng số trên CI)

### 1.6 Bài nộp A3
- [ ] Video demo 1 – 2 phút: đội/bỏ mũ, mặc/cởi áo phản quang, bước vào vùng đánh dấu
- [ ] `docs/experiments/a3-prototype.md`: dữ liệu, cấu hình, bảng mAP theo lớp, phân tích lỗi, hướng cải thiện
- [ ] Link repo + video + báo cáo lên LMS

**Xong khi:** mAP@0.5 ≥ 0,60 trên tập val; webcam chạy ≥ 10 FPS trên laptop; có video.

---

## Phase 2 · Tích hợp end-to-end (22 – 26/12) → A4

**Mục tiêu:** hệ thống chạy trọn vẹn trên laptop, từ camera đến cảnh báo và dashboard, có nhật ký vi phạm.

### 2.1 Nguồn camera (`sources.py`)
- [ ] Đọc thống nhất webcam, file video, RTSP, Pi Camera
- [ ] Tự kết nối lại khi mất camera (thử lại có giãn cách), báo trạng thái "mất tín hiệu" lên giao diện
- [ ] Test với file video ngắn

### 2.2 Theo dõi từng người
- [ ] Dùng `model.track(..., tracker="bytetrack.yaml", persist=True)` để có `track_id`
- [ ] Kiểm tra `track_id` ổn định khi người đi qua nhau; ghi lại số lần đổi ID trên 1 video mẫu

### 2.3 Cấu hình vùng (`config.py`, `configs/zones.yaml`)
- [ ] Định dạng: mỗi camera gồm danh sách vùng (tên, đa giác, PPE bắt buộc, cấm vào khi máy chạy)
- [ ] Công cụ vẽ vùng: click chuột trên khung hình → lưu đa giác vào YAML
- [ ] Kiểm tra hợp lệ (đa giác ≥ 3 điểm, PPE thuộc bộ lớp); test

### 2.4 Trạng thái máy (`machine.py`)
- [ ] Bản đơn giản: nút bật/tắt trên giao diện cho từng máy
- [ ] Bản mở rộng: nhận trạng thái qua MQTT (`paho-mqtt`, broker Mosquitto) – mô phỏng cảm biến dòng điện của máy

### 2.5 Cảnh báo (`alerts.py`)
- [ ] Phân cấp: **nghiêm trọng** (người trong vùng cấm khi máy chạy) → còi + viền đỏ ngay; **thông thường** (thiếu PPE) → thông báo
- [ ] Ca độ tin cậy thấp → nhãn "cần người xem", không bật còi

### 2.6 Lưu sự kiện (`events.py`)
- [ ] SQLite `events.db`: `id, time, camera, zone, track_id, kind, confidence, snapshot_path, status (mới / xác nhận / bác bỏ), reviewer`
- [ ] Ảnh bằng chứng: cắt quanh người vi phạm, **làm mờ đầu/mặt bằng `privacy.py` trước khi ghi đĩa**
- [ ] Tự xóa sự kiện cũ hơn 30 ngày (theo data policy)
- [ ] Test ghi/đọc/xóa

### 2.7 Pipeline & giao diện (`app.py`, `ui.py`)
- [ ] `app.py` ghép toàn bộ: nguồn → phát hiện + tracking → luật → debouncer → cảnh báo → lưu
- [ ] Gradio 2 vai trò:
  - **Cán bộ an toàn:** xem trực tiếp, danh sách cảnh báo, nút xác nhận/bác bỏ (human-in-the-loop)
  - **Quản lý:** tỷ lệ tuân thủ theo vùng/ca, số vi phạm theo loại, tỷ lệ cảnh báo bị bác bỏ
- [ ] Dòng thông báo "Khu vực có camera AI giám sát an toàn" hiển thị cố định

### 2.8 Cải thiện mô hình
- [ ] Tải SH17, viết `src/safesight/data/map_classes.py` ánh xạ lớp SH17 → bộ lớp chung
- [ ] Huấn luyện v0.2 trên Construction-PPE + SH17; so sánh với v0.1 trên cùng tập val
- [ ] Theo dõi thí nghiệm bằng MLflow (tham số, mAP theo lớp, trọng số)

### 2.9 Tài liệu nền cho đề tài mới
- [ ] `docs/dataset_card.md`: 2 dataset + video tự quay, licence, phân bố lớp, giới hạn
- [ ] `docs/data_policy.md`: hình ảnh công nhân là dữ liệu cá nhân → thông báo, làm mờ, chỉ lưu vi phạm, thời hạn xóa (dựa trên bản EndoLens đã lưu trữ)
- [ ] `docs/architecture.md`: sơ đồ, luồng dữ liệu nhạy cảm, BOM có giá và cột "Lab có sẵn?"

**Xong khi:** chạy `python -m src.safesight.app` → bỏ mũ trong vùng → còi kêu trong ≤ 1 giây → sự kiện có ảnh đã làm mờ xuất hiện trên dashboard → cán bộ bấm xác nhận.

---

## Phase 3 · Tối ưu edge & benchmark (27/12 – 02/01) → A5

**Mục tiêu:** chạy thời gian thực trên thiết bị edge, có số liệu đo đáng tin. Nền tảng chính: CPU laptop (OpenVINO INT8); Pi 5 + Hailo-8L nếu mượn được.

### 3.1 Xuất mô hình
- [ ] PyTorch → ONNX: `yolo export model=best.pt format=onnx imgsz=640`
- [ ] ONNX → OpenVINO INT8 cho CPU: `yolo export model=best.pt format=openvino int8=True data=construction-ppe.yaml`
- [ ] ONNX → Hailo HEF (INT8) bằng Hailo Dataflow Compiler (chạy trên Linux x86 / WSL2), tập hiệu chỉnh ~500 ảnh từ tập train
- [ ] `detector.py` hỗ trợ cả 3 backend qua tham số `--backend torch|onnx|hailo`

### 3.2 Benchmark (`benchmark.py`)
- [ ] Quy trình: 20 khung khởi động + 200 khung đo, cùng `imgsz`, đo end-to-end (tiền xử lý + mô hình + hậu xử lý + luật)
- [ ] Báo cáo: p50/p95 độ trễ, FPS, CPU %, RAM, nhiệt độ, kích thước mô hình
- [ ] Bảng so sánh: laptop CPU · Pi 5 CPU (ONNX/OpenVINO) · Pi 5 + Hailo-8L; FP32 vs INT8

### 3.3 Tối ưu pipeline
- [ ] Tách luồng: đọc camera / suy luận / vẽ giao diện chạy song song (hàng đợi giới hạn, bỏ khung cũ)
- [ ] Thử `imgsz` 480 và 640, chọn điểm cân bằng tốc độ – độ chính xác

### 3.4 Ngưỡng & độ tin cậy
- [ ] mAP theo lớp trước/sau INT8
- [ ] Chọn ngưỡng tin cậy riêng cho từng lớp theo "ngân sách báo động" (≤ 2 báo động giả/giờ) trên tập val
- [ ] Calibration (temperature scaling), biểu đồ reliability, ECE trước/sau INT8

### 3.5 Bài nộp A5
- [ ] `docs/experiments/a5-benchmark.md`: bảng số liệu, biểu đồ, cấu hình phần cứng, cách tái lập

**Xong khi:** CPU laptop ≥ 5 FPS và p95 ≤ 200 ms (bắt buộc); Pi 5 + Hailo-8L ≥ 15 FPS (nếu có phần cứng); mAP@0.5 INT8 giảm ≤ 3 điểm so với FP32.

---

## Phase 4 · Độ bền, ổn định & thử nghiệm người dùng (03 – 09/01) → A6

**Mục tiêu:** chứng minh hệ thống chịu được điều kiện thật và người dùng tin được cảnh báo.

### 4.1 Độ bền (`robustness.py`)
- [ ] Tập kiểm tra biến đổi bằng Albumentations: thiếu sáng, ngược sáng, nhiễu, mờ chuyển động, nén JPEG
- [ ] Suy giảm mAP so với tập gốc ≤ 15%; báo cáo theo từng loại biến đổi

### 4.2 Ma trận kịch bản khó (video tự quay)
| Kịch bản | Biến thể |
|---|---|
| Khoảng cách | 2 m, 5 m, 8 m |
| Góc nhìn | chính diện, nghiêng, từ trên cao |
| Che khuất | một phần cơ thể bị máy che, nhiều người chồng nhau |
| Đánh lừa | mũ cầm tay, mũ treo trên máy, áo phản quang vắt vai |
| Ánh sáng | ban ngày, đèn huỳnh quang, thiếu sáng |
| Ngoại hình | mũ nhiều màu, áo phản quang cam/vàng, tóc dài, đội mũ lưỡi trai |
- [ ] Đo độ nhạy/precision từng ô; ghi các ô yếu → bổ sung dữ liệu và huấn luyện v0.3

### 4.3 Báo động giả & ổn định
- [ ] Video ≥ 30 phút không có vi phạm → đếm báo động giả/giờ
- [ ] Chạy liên tục 30 phút, ghi log RAM/CPU/nhiệt độ
- [ ] Xử lý lỗi: rút camera, khung hình hỏng, mất file mô hình, đầy ổ đĩa → hệ thống không sập, báo lỗi rõ ràng; test tự động

### 4.4 Luật mở rộng
- [ ] Người đứng quá gần xe nâng (khoảng cách hộp người – hộp `forklift` dưới ngưỡng)
- [ ] Người nằm/ngã trong xưởng (tỷ lệ khung hình hộp người) → cảnh báo nghiêm trọng

### 4.5 Thử nghiệm người dùng
- [ ] Kịch bản thử cho 3 – 5 người (vai cán bộ an toàn): theo dõi, duyệt 10 cảnh báo, xem thống kê
- [ ] Đo: thời gian duyệt một cảnh báo, số thao tác sai, mức tin tưởng (thang 1 – 5), điểm SUS
- [ ] Ghi góp ý → sửa giao diện

### 4.6 Bài nộp A6
- [ ] `docs/experiments/a6-robustness-user-test.md`

**Xong khi:** suy giảm ≤ 15%; ≤ 2 báo động giả/giờ; chạy 30 phút không lỗi; SUS ≥ 70.

---

## Phase 5 · Đóng gói & Demo Day (10 – 24/01) → A7

### 5.1 Feature freeze (10/01)
- [ ] Không thêm tính năng mới; chỉ sửa lỗi
- [ ] Peer review: một người ngoài nhóm cài và chạy demo theo README, bấm giờ (mục tiêu ≤ 15 phút)

### 5.2 Đóng gói trên Pi
- [ ] Script cài đặt một lệnh trên Raspberry Pi OS
- [ ] Chạy tự động khi khởi động (systemd service), tự khởi động lại khi lỗi
- [ ] Trọng số mô hình tải từ GitHub Release (không commit)

### 5.3 Tài liệu
- [ ] **Model card:** mục đích sử dụng, dữ liệu, chỉ số theo lớp và theo điều kiện, giới hạn đã biết, rủi ro, cách dùng đúng/sai
- [ ] **Technical write-up:** vấn đề, kiến trúc, thí nghiệm, kết quả, bài học
- [ ] Cập nhật README, phát hành **v1.0** (GitHub Release + changelog)

### 5.4 Video & Demo Day
- [ ] Video 2 phút: vấn đề → demo trực tiếp → số liệu → quyền riêng tư
- [ ] Bộ demo: Pi 5 + AI HAT+ + camera + giá đỡ + màn hình, 2 mũ bảo hộ, 2 áo phản quang, băng dán vàng đen đánh dấu vùng nguy hiểm, đèn/còi cảnh báo
- [ ] Kịch bản demo 3 phút + phương án dự phòng (video quay sẵn nếu phần cứng lỗi)
- [ ] Chuẩn bị Q&A: quyền riêng tư công nhân, báo động giả, vì sao không dùng cloud, chi phí triển khai
- [ ] 24/01 dry-run trước ban giám khảo sơ bộ

---

## Rủi ro & phương án dự phòng

| Rủi ro | Khả năng | Ảnh hưởng | Phương án |
|---|---|---|---|
| Không mượn được Pi 5 / Hailo-8L | Trung bình | Thiếu số đo trên phần cứng edge thật | Đã lấy CPU laptop làm nền tảng chính (KPI khóa chấp nhận); OpenVINO INT8, `imgsz` 480; số Hailo ghi là ước tính |
| Dataset ít ảnh lớp `no_*` | Cao | Bỏ sót vi phạm | Kết hợp `explicit_missing` với "không thấy PPE ở vùng cơ thể"; bổ sung SH17 + ảnh tự quay |
| Báo động giả nhiều | Trung bình | Người dùng mất tin tưởng | Debouncer N/M, ngưỡng theo lớp, luật trạng thái máy, nút bác bỏ để thống kê |
| Hailo Dataflow Compiler khó cài | Trung bình | Trễ Phase 3 | Dùng WSL2/Ubuntu; dự phòng mô hình đã biên dịch sẵn trong Hailo Model Zoo (YOLOv8) rồi fine-tune |
| Mentor không chấp nhận đề tài ngoài y tế | Thấp – trung bình | Phải đổi hướng | Xác nhận sớm; nếu cần nhấn mạnh góc "sức khỏe & an toàn lao động" |
| Thiếu thời gian (làm một mình) | Cao | Trễ hạn | Ưu tiên tiêu chí chấm; tính năng mở rộng (MQTT, xe nâng, ngã) để cuối |

---

## Dữ liệu & lệnh tải

> Chạy trong **Git Bash** tại thư mục gốc repo. Dữ liệu nằm trong `data/` (đã chặn trong `.gitignore`), **không commit, không phân phối lại**.

| # | Dataset | Vai trò | Dung lượng | Licence |
|---|---|---|---|---|
| 1 | **Ultralytics Construction-PPE** | Huấn luyện chính, có sẵn lớp thiếu PPE | ~650 MB | CC BY 4.0 |
| 2 | **SH17** | Bổ sung ảnh nhà máy, 17 lớp (Phase 2) | ~10 GB | CC BY-NC-SA 4.0 |
| 3 | Video tự quay | Kiểm thử thực tế, báo động giả, demo (Phase 4) | – | Nội bộ, có phiếu đồng ý |

```bash
mkdir -p data/raw/{construction-ppe,sh17,own-videos}
```

### 1. Construction-PPE

```bash
curl -L -C - -o data/raw/construction-ppe.zip https://github.com/ultralytics/assets/releases/download/v0.0.0/construction-ppe.zip
unzip -q -o data/raw/construction-ppe.zip -d data/raw/ && rm data/raw/construction-ppe.zip
```

> Cách nhanh hơn: Ultralytics tự tải khi huấn luyện với `data=construction-ppe.yaml` (lưu vào thư mục `datasets/` theo cấu hình Ultralytics).

### 2. SH17 (qua Kaggle)

Cần tài khoản Kaggle: **Kaggle → Settings → API → Create New Token**, đặt `kaggle.json` vào `~/.kaggle/` (không commit file này).

```bash
pip install kaggle
kaggle datasets download -d mugheesahmad/sh17-dataset-for-ppe-detection -p data/raw/sh17 --unzip
```

> SH17 có 17 lớp khác tên với Construction-PPE (`Helmet`, `Safety-vest`, `Head`, `Face`…). Cần ánh xạ sang bộ lớp chung trước khi gộp (mục 2.8).

### 3. Video tự quay

- Chỉ quay thành viên nhóm, có phiếu đồng ý; không quay người ngoài.
- Theo ma trận kịch bản ở mục 4.2; lưu vào `data/raw/own-videos/` (đuôi video đã bị chặn trong `.gitignore`).

### Kiểm tra sau khi tải

```bash
du -sh data/raw/*
git status   # không được xuất hiện file nào trong data/
```
