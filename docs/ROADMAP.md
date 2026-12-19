# Lộ trình phát triển – SafeSight Edge

> Camera AI giám sát đồ bảo hộ (PPE) và vùng nguy hiểm, chạy offline trên thiết bị biên.
> Bám theo lịch các buổi và bài nộp của khóa WASH 2, Demo Day tuần 25 – 31/01/2027.
> Cập nhật: 19/12/2026. Mỗi khi hoàn thành một mục, đánh dấu `[x]` và ghi link PR.

---

## 1. Mục tiêu & phạm vi

**Sản phẩm v1.0:** một camera đặt trước khu vực nguy hiểm, phát hiện **công nhân thiếu PPE** (mũ, áo phản quang, kính, găng) và **người đi vào vùng cấm khi máy đang chạy**. Hệ thống cảnh báo trong ≤ 1 giây, lưu bằng chứng đã làm mờ mặt, cho cán bộ an toàn xác nhận/bác bỏ trên dashboard. Toàn bộ chạy trên thiết bị, không cần Internet.

| Trong phạm vi v1.0 | Ngoài phạm vi (không làm) |
|---|---|
| 1 – 2 camera, vùng nguy hiểm vẽ thủ công | Hệ thống nhiều nhà máy, quản lý tập trung trên cloud |
| PPE: mũ, áo phản quang, kính, găng (theo nhóm PPE của Thông tư 25/2022/TT-BLĐTBXH) | Mặt nạ phòng độc, dây đai chống ngã, bảo vệ thính giác |
| Trạng thái máy giả lập (nút bấm / MQTT) | Kết nối PLC/SCADA thật |
| Cảnh báo tại chỗ + dashboard trong mạng nội bộ | Nhận diện danh tính công nhân, chấm công, xử phạt cá nhân |

### KPI nghiệm thu v1.0

| Chỉ số | Mục tiêu | Đo ở phase | Cách đo |
|---|---|---|---|
| mAP@0.5 người & PPE | ≥ 0,70 | 1, 3 | `yolo val` trên tập test **tách theo nguồn** (mục 3.4) |
| Độ nhạy phát hiện vi phạm | ≥ 0,90 | 2, 4 | Video kịch bản có nhãn vi phạm theo thời gian |
| Precision cảnh báo | ≥ 0,85 | 2, 4 | Như trên |
| Báo động giả | ≤ 2 lần / giờ / camera | 4 | Video ≥ 30 phút không có vi phạm |
| Độ trễ vi phạm → cảnh báo | ≤ 1 giây | 2, 4 | Mốc thời gian sự kiện trong log |
| Tốc độ end-to-end | ≥ 5 FPS trên CPU (bắt buộc); ≥ 15 FPS trên Pi 5 + Hailo (nếu có) | 3 | `benchmark.py`: 20 khung khởi động + 200 khung đo |
| Độ bền | Suy giảm mAP ≤ 15% khi thiếu sáng/nhiễu/mờ | 4 | Tập test biến đổi bằng Albumentations |
| Ổn định | Chạy 30 phút không sập; tự phục hồi khi mất camera | 4 | Log 30 phút + test tự động |
| Riêng tư | 100% ảnh bằng chứng đã làm mờ mặt; 0 video thô rời thiết bị | 2 | Test tự động + kiểm tra thủ công 20 ảnh |
| Tái lập | Người ngoài chạy demo từ README trong ≤ 15 phút | 5 | Bấm giờ khi peer review |

---

## 2. Tổng quan các phase

| Phase | Thời gian | Bài nộp (hạn) | Mục tiêu | Mốc nghiệm thu |
|---|---|---|---|---|
| 0 · Chuyển đề tài | 19/12 | – | Repo và tài liệu cho đề tài mới | Không còn issue EndoLens mở; mentor xác nhận |
| 1 · Prototype v0.1 | 19 – 21/12 | **A3** (19/12) | Mô hình PPE đầu tiên chạy trên webcam | mAP@0.5 ≥ 0,60 trên tập test tách theo nguồn; video demo |
| 2 · Tích hợp end-to-end | 22 – 26/12 | **A4** (26/12) | Camera → cảnh báo → dashboard hoàn chỉnh trên laptop | Một kịch bản chạy trọn vẹn, có nhật ký vi phạm |
| 3 · Tối ưu edge | 27/12 – 02/01 | **A5** (02/01) | Chạy thời gian thực trên CPU; Hailo nếu có | ≥ 5 FPS CPU, p95 ≤ 200 ms, INT8 giảm ≤ 3 điểm mAP |
| 4 · Độ bền & người dùng | 03 – 09/01 | **A6** (09/01) | Chịu được điều kiện thật, người dùng tin được | Suy giảm ≤ 15%, ≤ 2 báo động giả/giờ, SUS ≥ 70 |
| 5 · Đóng gói & Demo Day | 10 – 24/01 | **A7** (23/01) | v1.0 người ngoài chạy được, bộ demo sẵn sàng | README ≤ 15 phút, chạy 30 phút không lỗi |

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d/%m
    section Phase
    1 Prototype (A3)            :p1, 2026-12-19, 3d
    2 End-to-end (A4)           :p2, 2026-12-22, 5d
    3 Edge & benchmark (A5)     :p3, 2026-12-27, 7d
    4 Robustness & users (A6)   :p4, 2027-01-03, 7d
    5 Release & Demo Day (A7)   :p5, 2027-01-10, 15d
    section Mốc
    Feature freeze              :milestone, 2027-01-10, 0d
    Dry-run                     :milestone, 2027-01-24, 0d
```

**Nhịp làm việc:** việc nhỏ (tài liệu, sửa lặt vặt) commit thẳng lên `main`; task chính của phase → nhánh `feat/<tên>` → PR có mô tả + CI xanh → merge → đánh dấu checklist ở file này (quy ước chi tiết: README mục *Quy ước làm việc*).

**Definition of Done cho mọi task code:** có test (hoặc lý do không test được), CI xanh, có hướng dẫn chạy trong README/docstring, không commit dữ liệu/trọng số/bí mật.

---

## 3. Quyết định kỹ thuật & căn cứ

### 3.1 Mô hình: Ultralytics YOLO26n (dự phòng YOLO26s)
- YOLO26 bỏ được bước NMS (end-to-end), thiết kế cho edge; hỗ trợ xuất ONNX, OpenVINO, NCNN, ExecuTorch, LiteRT và **Hailo** ([Docs YOLO26](https://docs.ultralytics.com/models/yolo26), [Export](https://docs.ultralytics.com/modes/export/)).
- Trên Raspberry Pi 5 **chỉ dùng CPU**, YOLO26n mất khoảng 55 – 93 ms/ảnh tùy định dạng (LiteRT INT8 ~56 ms, ExecuTorch FP16 ~65 ms, OpenVINO ~93 ms, chưa tính tiền/hậu xử lý) ([Ultralytics – Raspberry Pi](https://docs.ultralytics.com/guides/raspberry-pi)). YOLO26s chậm hơn khoảng 2,5 lần → **n là lựa chọn mặc định**.
- Trên Pi 5 + AI HAT+ (Hailo-8L), YOLO26n ~21,7 ms/ảnh ([Ultralytics – Hailo](https://docs.ultralytics.com/integrations/hailo)).

### 3.2 Runtime theo từng nền tảng

| Nền tảng | Định dạng | Lệnh xuất | Ghi chú |
|---|---|---|---|
| Laptop (phát triển, demo chính) | OpenVINO INT8 | `yolo export model=best.pt format=openvino quantize=8 data=<data.yaml>` | INT8 dùng NNCF; tham số mới là `quantize=8` (`int8=True` đã lỗi thời) |
| Raspberry Pi 5 – CPU | NCNN / ExecuTorch FP16 / LiteRT INT8 | `yolo export model=best.pt format=ncnn` · `format=executorch quantize=16` | Pi OS Bookworm 64-bit, tản nhiệt chủ động, nên dùng SSD |
| Raspberry Pi 5 + Hailo-8L | HEF (INT8 bắt buộc) | `yolo export model=best.pt format=hailo name=hailo8l data=<data.yaml>` | **Chỉ xuất được trên Linux x86-64**, Python 3.10–3.12, Hailo DFC 3.x → dùng WSL2 Ubuntu 22.04; Pi cần HailoRT + `hailo_platform` |
| Mọi nơi (tham chiếu) | ONNX | `yolo export model=best.pt format=onnx` | Dùng cho test và so sánh |

### 3.3 Gán PPE cho từng người & lọc theo thời gian
- Phát hiện từng khung dễ báo nhầm khi bị che khuất tạm thời. Các nghiên cứu gần đây chuyển sang **quyết định theo từng công nhân** (gán PPE cho người) và **tích lũy bằng chứng theo thời gian** trước khi phát cảnh báo ([MDPI Buildings – Critical Review of PPE Detection](https://www.mdpi.com/2075-5309/16/23/4729)).
- SafeSight đã hiện thực hai ý này trong `rules.py`: PPE phải nằm đúng vùng cơ thể; cảnh báo chỉ phát khi vi phạm xuất hiện N/M khung, kèm thời gian im lặng.

### 3.4 Đánh giá không "ảo": tách tập test theo nguồn
- Nghiên cứu khả thi trên SH17 cho thấy chia ngẫu nhiên làm **mAP bị thổi phồng 14,5 điểm** (0,635 so với 0,490) vì ảnh cùng nhiếp ảnh gia/cùng hiện trường lọt vào cả train và test ([ppe-detection-feasibility](https://github.com/Jinwooseol/ppe-detection-feasibility)).
- SafeSight: tách test theo **nguồn** (nhiếp ảnh gia, công trường, video); khung trích từ cùng một video không được nằm ở hai tập; video tự quay chỉ dùng để test.

### 3.5 Ngưỡng tin cậy theo "ngân sách báo động"
- Một ngưỡng chung cho mọi lớp là sai: ngưỡng tối ưu từng lớp dao động từ 0,01 đến 0,89 ([ppe-detection-feasibility](https://github.com/Jinwooseol/ppe-detection-feasibility)).
- SafeSight: chọn ngưỡng riêng từng lớp sao cho số báo động giả ≤ ngân sách (2 lần/giờ/camera), rồi báo cáo độ nhạy đạt được.

### 3.6 Thư viện tái sử dụng

| Thư viện | Dùng cho | Licence |
|---|---|---|
| [Ultralytics](https://github.com/ultralytics/ultralytics) | Huấn luyện, suy luận, xuất mô hình, ByteTrack tích hợp (`model.track`) | AGPL-3.0 |
| [Supervision](https://github.com/roboflow/supervision) | Vẽ hộp/vùng/heatmap, `PolygonZone`, xử lý video, đánh giá | MIT |
| [PolygonZone (web)](https://github.com/roboflow/polygonzone) | Vẽ đa giác vùng nguy hiểm trên ảnh, lấy tọa độ | MIT |
| [Albumentations](https://github.com/albumentations-team/albumentations) | Tạo tập test thiếu sáng, nhiễu, mờ | MIT |
| [Gradio](https://github.com/gradio-app/gradio) | Dashboard 2 vai trò | Apache-2.0 |
| [MLflow](https://github.com/mlflow/mlflow) | Theo dõi thí nghiệm | Apache-2.0 |

### 3.7 ⚠️ Licence của repo
Ultralytics dùng **AGPL-3.0**: dự án dùng Ultralytics và phát hành mã nguồn phải phát hành toàn bộ mã theo AGPL-3.0 ([Ultralytics License](https://www.ultralytics.com/license)). Repo đã chuyển sang **AGPL-3.0** ở Phase 0 (mục 0.2). Trọng số huấn luyện trên SH17 thừa hưởng điều kiện **phi thương mại** của CC BY-NC-SA 4.0.

---

## 4. Nền tảng phát triển: laptop trước, phần cứng là mở rộng

Mọi phase đều làm được trên **laptop + webcam**; KPI độ trễ của khóa DA3 chấp nhận "Pi 5 / CPU laptop". Pi 5 (có/không Hailo) là **mở rộng không bắt buộc**: mượn lab HaUI nếu có.

| Thành phần | Phần cứng thật | Thay thế trên laptop |
|---|---|---|
| Camera | Pi Camera / camera công nghiệp | Webcam, file video, điện thoại làm IP camera (DroidCam / IP Webcam) |
| Hiện trường | Xưởng thật | Video tự quay; băng dán vàng đen đánh dấu "vùng nguy hiểm" trên sàn |
| Trạng thái máy | Cảm biến dòng điện / PLC | Nút bật/tắt trên giao diện hoặc MQTT chạy trên laptop |
| Còi / đèn cảnh báo | Còi, đèn tháp qua GPIO | Âm thanh loa laptop + viền đỏ trên màn hình |
| Bộ tăng tốc AI | Hailo-8L (13 TOPS) | OpenVINO INT8 trên CPU; có thể giới hạn 4 nhân để gần với Pi 5 |

Code thiết kế theo `--backend torch|onnx|openvino|ncnn|hailo`. Báo cáo ghi rõ **số nào đo thật, số nào trích từ benchmark công bố**.

**Nếu mua phần cứng:** chọn **AI HAT+ 13 TOPS (Hailo-8L)** cho thị giác máy tính. AI HAT+ 2 (Hailo-10H, 40 TOPS INT4, 8 GB RAM riêng) hướng tới LLM/VLM; với YOLO26n, Hailo-8L thậm chí nhanh hơn ([Raspberry Pi – AI HATs](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html), [Tom's Hardware review](https://www.tomshardware.com/raspberry-pi/raspberry-pi-ai-hat-plus-2-review)).

---

## 5. Kiến trúc mục tiêu

```mermaid
flowchart LR
    CAM[Camera<br/>webcam / IP cam / file video] --> SRC[sources.py<br/>đọc khung, tự kết nối lại]
    SRC --> DET[detector.py<br/>YOLO26n: người + PPE<br/>torch / openvino / ncnn / hailo]
    DET --> TRK[ByteTrack<br/>track_id từng người]
    TRK --> RULE[rules.py ✅<br/>gán PPE theo cơ thể<br/>luật vùng + trạng thái máy]
    MACH[machine.py<br/>nút bấm / MQTT] --> RULE
    ZCFG[configs/zones.yaml] --> RULE
    RULE --> DEB[AlarmDebouncer ✅<br/>N/M khung + cooldown]
    DEB --> ALERT[alerts.py<br/>còi, viền đỏ, mức độ]
    DEB --> PRIV[privacy.py ✅<br/>làm mờ đầu/mặt]
    PRIV --> STORE[(events.py<br/>SQLite + ảnh đã làm mờ)]
    STORE --> UI[ui.py · Gradio<br/>trực tiếp · duyệt cảnh báo · thống kê]
```

| Mô-đun | File | Phase | Trạng thái |
|---|---|---|---|
| Luật an toàn | `src/safesight/rules.py` | 0 | ✅ |
| Quyền riêng tư | `src/safesight/privacy.py` | 0 | ✅ |
| Bộ lớp & ánh xạ dataset | `configs/classes.yaml`, `src/safesight/data/` | 1 | ⬜ |
| Bộ phát hiện | `src/safesight/detector.py` | 1 | ⬜ |
| Demo webcam | `src/safesight/detect.py` | 1 | ⬜ |
| Nguồn camera | `src/safesight/sources.py` | 2 | ⬜ |
| Cấu hình vùng | `src/safesight/config.py`, `configs/zones.yaml` | 2 | ⬜ |
| Trạng thái máy | `src/safesight/machine.py` | 2 | ⬜ |
| Cảnh báo | `src/safesight/alerts.py` | 2 | ⬜ |
| Lưu sự kiện | `src/safesight/events.py` | 2 | ⬜ |
| Pipeline chính | `src/safesight/app.py` | 2 | ⬜ |
| Dashboard | `src/safesight/ui.py` | 2 | ⬜ |
| Benchmark | `src/safesight/benchmark.py` | 3 | ⬜ |
| Chọn ngưỡng theo ngân sách | `src/safesight/thresholds.py` | 3 | ⬜ |
| Đánh giá độ bền | `src/safesight/robustness.py` | 4 | ⬜ |

---

## Phase 0 · Chuyển đề tài & dọn repo (19/12)

**Mục tiêu:** repo và tài liệu phản ánh đúng đề tài mới trước khi viết mã Phase 1. Dự án làm một mình nên **file này là nơi theo dõi tiến độ duy nhất** (không dùng Kanban).

### 0.1 Repo & mã nền ✅
- [x] Chuyển đề tài, lõi luật an toàn và quyền riêng tư (PR #39)
- [x] `rules.py`: gán PPE theo vị trí cơ thể, luật vùng + trạng thái máy, lọc báo động N/M khung
- [x] `privacy.py`: làm mờ vùng đầu/mặt, xóa EXIF; 13 test chạy trên CI
- [x] Xóa nhánh cũ; xóa tài liệu làm nhóm (TEAM, CONTRIBUTING, mẫu issue) và thư mục lưu trữ đề tài cũ – lịch sử giữ ở tag `archive/endolens`, `archive/moodlens`

### 0.2 Tài liệu & pháp lý repo ✅
- [x] Đổi `LICENSE` sang AGPL-3.0 (bắt buộc khi dùng Ultralytics, mục 3.7); README có mục Giấy phép; `pyproject.toml` khai báo tên, phiên bản, licence
- [x] README (có mục quy ước làm việc), ROADMAP có căn cứ kỹ thuật
- [x] Ghi lại quyết định đổi đề tài: [decisions/0001-pivot-to-safesight-edge.md](decisions/0001-pivot-to-safesight-edge.md)
- [x] Mẫu PR có mục "Cách kiểm tra" và kiểm tra làm mờ mặt

### 0.3 GitHub & mentor (làm trên web)
- [ ] Đóng 6 issue EndoLens còn mở (#25 – #29, #36), lý do *Not planned*
- [ ] Cập nhật mục **About** của repo: mô tả + topics
- [ ] Đóng / xóa Project board cũ "MoodLens - Nhóm 3 Kanban" (không dùng Kanban nữa)
- [ ] Xóa nhánh local `docs/24-architecture` (commit chỉnh hướng dẫn gán nhãn EndoLens, không còn dùng)
- [ ] Gửi mentor thông báo đổi đề tài (kèm link ADR-0001), xác nhận tiêu chí chấm A3 – A7, xin gia hạn A3 nếu cần

**Xong khi:** GitHub không còn issue EndoLens mở; mentor đã phản hồi về đề tài mới.

---

## Phase 1 · Prototype v0.1 (19 – 21/12) → A3

**Mục tiêu:** mô hình phát hiện PPE đầu tiên, chạy trên webcam, có số liệu đánh giá trung thực và video demo.

### 1.1 Môi trường & dữ liệu (½ ngày)
- [ ] `pip install -r requirements-ml.txt`; `yolo checks` không lỗi
- [ ] Tải Construction-PPE ([lệnh tải](#91-construction-ppe))
- [ ] `notebooks/01_eda.ipynb`: số ảnh, số đối tượng mỗi lớp, phân bố kích thước hộp, 20 ảnh ngẫu nhiên kèm nhãn
- [ ] Ghi nhận mất cân bằng lớp (lớp `no_*`, `goggles` thường ít) và lỗi nhãn quan sát được

### 1.2 Bộ lớp & tách dữ liệu (2 giờ)
- [ ] `configs/classes.yaml`: bộ lớp chung `person, helmet, no_helmet, vest, no_vest, gloves, goggles, forklift`
  - Giữ `forklift` cho luật "người đứng gần xe nâng" (Phase 4)
  - Bỏ `boots`, `no_boots` ở v0.1 (camera trên cao khó thấy chân)
- [ ] Tập test riêng: Construction-PPE chỉ có train/val → giữ val để chọn mô hình; tạo **test** từ nguồn khác (khung trích từ video tự quay, gán nhãn ~100 ảnh), không trộn khung cùng video vào train
- [ ] Ghi lý do vào `docs/experiments/a3-prototype.md`

### 1.3 Huấn luyện baseline (½ ngày, chủ yếu chờ GPU)
- [ ] `notebooks/02_train_colab.ipynb` (Colab/Kaggle GPU T4):
  ```bash
  yolo detect train data=construction-ppe.yaml model=yolo26n.pt epochs=100 imgsz=640 batch=16 patience=20 seed=0 project=runs name=v0.1-n
  ```
- [ ] Huấn luyện `yolo26s.pt` cùng cấu hình để so sánh
- [ ] Lưu `best.pt` ngoài repo (Google Drive / GitHub Release), ghi link + cấu hình + commit hash

### 1.4 Đánh giá & phân tích lỗi (½ ngày)
- [ ] `yolo detect val model=runs/v0.1-n/weights/best.pt data=construction-ppe.yaml split=val`
- [ ] Bảng **AP theo từng lớp**, precision/recall, ma trận nhầm lẫn; so sánh n vs s (mAP, ms/ảnh)
- [ ] Xem 20 ca sai, phân nhóm: nhỏ/xa, che khuất, mũ cầm tay, nhầm màu áo, **lỗi nhãn của dataset**
- [ ] Kết quả vào `docs/experiments/a3-prototype.md`

### 1.5 Demo webcam (½ ngày)
- [ ] `src/safesight/detector.py`: lớp `Detector` bọc YOLO, trả về `list[Detection]` (cùng kiểu với `rules.py`), ánh xạ tên lớp theo `classes.yaml`
- [ ] `src/safesight/detect.py`: webcam → `Detector` → `check_frame` → `AlarmDebouncer` → vẽ hộp, vùng, cảnh báo, FPS
  ```bash
  python -m src.safesight.detect --source 0 --weights models/v0.1-n.pt
  ```
- [ ] Test `detector.py` bằng mô hình giả (CI không tải trọng số)

### 1.6 Bài nộp A3
- [ ] Video demo 1 – 2 phút: đội/bỏ mũ, mặc/cởi áo phản quang, bước vào vùng đánh dấu
- [ ] `docs/experiments/a3-prototype.md`: dữ liệu, cách tách tập, cấu hình, bảng mAP theo lớp, phân tích lỗi, hướng cải thiện
- [ ] Nộp link repo + video + báo cáo lên LMS

**Xong khi:** mAP@0.5 ≥ 0,60 trên tập test tách theo nguồn; webcam ≥ 10 FPS trên laptop; có video.

---

## Phase 2 · Tích hợp end-to-end (22 – 26/12) → A4

**Mục tiêu:** hệ thống chạy trọn vẹn trên laptop, từ camera đến cảnh báo và dashboard, có nhật ký vi phạm.

### 2.1 Nguồn camera (`sources.py`)
- [ ] Đọc thống nhất webcam, file video, RTSP/IP camera
- [ ] Tự kết nối lại khi mất camera (thử lại có giãn cách), báo "mất tín hiệu" lên giao diện
- [ ] Test bằng file video ngắn

### 2.2 Theo dõi từng người
- [ ] `model.track(..., tracker="bytetrack.yaml", persist=True)` để có `track_id`
- [ ] Đếm số lần đổi ID trên 1 video mẫu khi người đi qua nhau; thử `botsort.yaml` nếu đổi ID nhiều

### 2.3 Cấu hình vùng (`config.py`, `configs/zones.yaml`)
- [ ] Định dạng: mỗi camera gồm các vùng (tên, đa giác, PPE bắt buộc, cấm vào khi máy chạy)
- [ ] Vẽ vùng: chụp 1 khung → vẽ bằng PolygonZone web hoặc click chuột OpenCV → lưu YAML
- [ ] Kiểm tra hợp lệ (đa giác ≥ 3 điểm, PPE thuộc bộ lớp); test

### 2.4 Trạng thái máy (`machine.py`)
- [ ] Nút bật/tắt trên giao diện cho từng máy
- [ ] (Mở rộng) Nhận trạng thái qua MQTT (`paho-mqtt` + Mosquitto chạy trên laptop)

### 2.5 Cảnh báo (`alerts.py`)
- [ ] **Nghiêm trọng** (người trong vùng cấm khi máy chạy): còi + viền đỏ ngay
- [ ] **Thông thường** (thiếu PPE): thông báo trên dashboard
- [ ] Độ tin cậy thấp: nhãn "cần người xem", không bật còi

### 2.6 Lưu sự kiện (`events.py`)
- [ ] SQLite `events.db`: `id, time, camera, zone, track_id, kind, confidence, snapshot_path, status (mới / xác nhận / bác bỏ), reviewer`
- [ ] Ảnh bằng chứng: cắt quanh người vi phạm, **làm mờ đầu/mặt trước khi ghi đĩa**
- [ ] Tự xóa sự kiện quá 30 ngày; test ghi/đọc/xóa

### 2.7 Pipeline & giao diện (`app.py`, `ui.py`)
- [ ] `app.py` ghép: nguồn → phát hiện + tracking → luật → debouncer → cảnh báo → lưu
- [ ] Gradio 2 vai trò:
  - **Cán bộ an toàn:** xem trực tiếp, danh sách cảnh báo, xác nhận/bác bỏ (human-in-the-loop)
  - **Quản lý:** tỷ lệ tuân thủ theo vùng/ca, vi phạm theo loại, tỷ lệ cảnh báo bị bác bỏ
- [ ] Dòng "Khu vực có camera AI giám sát an toàn" luôn hiển thị

### 2.8 Cải thiện mô hình (v0.2)
- [ ] Tải SH17; `src/safesight/data/map_classes.py` ánh xạ lớp SH17 → bộ lớp chung (SH17 không có lớp `no_*`: suy ra "thiếu mũ" từ lớp `Head` không có `Helmet` đè lên)
- [ ] Huấn luyện v0.2 trên Construction-PPE + SH17; so sánh với v0.1 trên **cùng tập test**
- [ ] Ghi thí nghiệm bằng MLflow (tham số, mAP theo lớp, đường dẫn trọng số)

### 2.9 Tài liệu nền cho đề tài mới
- [ ] `docs/dataset_card.md`: dataset, licence, phân bố lớp, cách tách tập, giới hạn
- [ ] `docs/data_policy.md`: hình ảnh công nhân là dữ liệu cá nhân → thông báo, làm mờ, chỉ lưu vi phạm, thời hạn xóa (kế thừa bản EndoLens ở tag `archive/endolens`)
- [ ] `docs/architecture.md`: sơ đồ, điểm dữ liệu nhạy cảm, ngân sách độ trễ, BOM có giá + cột "Lab có sẵn?"

**Xong khi:** `python -m src.safesight.app` → bỏ mũ trong vùng → cảnh báo trong ≤ 1 giây → sự kiện có ảnh đã làm mờ trên dashboard → cán bộ bấm xác nhận.

---

## Phase 3 · Tối ưu edge & benchmark (27/12 – 02/01) → A5

**Mục tiêu:** chạy thời gian thực trên thiết bị edge với số liệu đo đáng tin. Nền tảng chính: CPU laptop; Pi 5 / Hailo nếu mượn được.

### 3.1 Xuất mô hình (lệnh ở mục 3.2)
- [ ] ONNX (tham chiếu), OpenVINO INT8 (laptop), NCNN / ExecuTorch (Pi 5 CPU)
- [ ] (Nếu có Hailo) cài Hailo DFC trong WSL2 Ubuntu 22.04, xuất `format=hailo`, chép thư mục mô hình sang Pi
- [ ] `detector.py` chọn backend qua `--backend`

### 3.2 Benchmark (`benchmark.py`)
- [ ] 20 khung khởi động + 200 khung đo, cùng `imgsz`; đo **end-to-end** (tiền xử lý + mô hình + hậu xử lý + luật), không chỉ thời gian mô hình
- [ ] Báo cáo p50/p95, FPS, CPU %, RAM, nhiệt độ (Pi), kích thước mô hình
- [ ] Bảng: laptop CPU · laptop giới hạn 4 nhân · Pi 5 CPU · Pi 5 + Hailo; FP32 vs INT8

### 3.3 Tối ưu pipeline
- [ ] Tách luồng đọc camera / suy luận / giao diện (hàng đợi 1 phần tử, bỏ khung cũ)
- [ ] Thử `imgsz` 480 và 640; chọn điểm cân bằng

### 3.4 Ngưỡng & độ tin cậy (`thresholds.py`)
- [ ] mAP theo lớp trước/sau INT8
- [ ] Ngưỡng riêng từng lớp theo ngân sách báo động (mục 3.5), chọn trên val, báo cáo trên test
- [ ] Calibration (temperature scaling), biểu đồ reliability, ECE trước/sau INT8

### 3.5 Bài nộp A5
- [ ] `docs/experiments/a5-benchmark.md`: bảng số liệu, biểu đồ, cấu hình phần cứng, lệnh tái lập; ghi rõ số đo thật / số trích dẫn

**Xong khi:** CPU ≥ 5 FPS và p95 ≤ 200 ms end-to-end; mAP@0.5 INT8 giảm ≤ 3 điểm so với FP32.

---

## Phase 4 · Độ bền, ổn định & thử nghiệm người dùng (03 – 09/01) → A6

### 4.1 Độ bền (`robustness.py`)
- [ ] Tập test biến đổi bằng Albumentations: thiếu sáng, ngược sáng, nhiễu, mờ chuyển động, nén JPEG
- [ ] Suy giảm mAP so với tập gốc ≤ 15%, báo cáo theo từng loại biến đổi

### 4.2 Ma trận kịch bản khó (video tự quay)

| Nhóm | Biến thể |
|---|---|
| Khoảng cách | 2 m · 5 m · 8 m |
| Góc nhìn | chính diện · nghiêng · từ trên cao |
| Che khuất | một phần cơ thể bị che · nhiều người chồng nhau |
| Đánh lừa | mũ cầm tay · mũ treo trên máy · áo phản quang vắt vai · mũ lưỡi trai |
| Ánh sáng | ban ngày · đèn huỳnh quang · thiếu sáng |
| Ngoại hình | mũ nhiều màu · áo cam/vàng · tóc dài |

- [ ] Đo độ nhạy/precision từng ô; ô yếu → bổ sung dữ liệu, huấn luyện v0.3

### 4.3 Báo động giả & ổn định
- [ ] Video ≥ 30 phút không vi phạm → báo động giả/giờ
- [ ] Chạy liên tục 30 phút, ghi log RAM/CPU
- [ ] Xử lý lỗi: rút camera, khung hỏng, mất file mô hình, đầy ổ đĩa → không sập, báo lỗi rõ; test tự động

### 4.4 Luật mở rộng (nếu còn thời gian)
- [ ] Người đứng quá gần xe nâng (khoảng cách hộp người – `forklift`)
- [ ] Người nằm/ngã trong xưởng (tỷ lệ khung hình hộp người) → cảnh báo nghiêm trọng

### 4.5 Thử nghiệm người dùng
- [ ] 3 – 5 người vai cán bộ an toàn: theo dõi, duyệt 10 cảnh báo, xem thống kê
- [ ] Đo: thời gian duyệt 1 cảnh báo, số thao tác sai, mức tin tưởng (1 – 5), điểm SUS; sửa giao diện theo góp ý

### 4.6 Bài nộp A6
- [ ] `docs/experiments/a6-robustness-user-test.md`

**Xong khi:** suy giảm ≤ 15%; ≤ 2 báo động giả/giờ; 30 phút không lỗi; SUS ≥ 70.

---

## Phase 5 · Đóng gói & Demo Day (10 – 24/01) → A7

### 5.1 Feature freeze (10/01)
- [ ] Chỉ sửa lỗi, không thêm tính năng
- [ ] Peer review: người ngoài cài và chạy demo theo README, bấm giờ (≤ 15 phút)

### 5.2 Đóng gói
- [ ] Script cài đặt một lệnh (laptop; Pi nếu có)
- [ ] (Pi) systemd service tự chạy khi khởi động, tự khởi động lại khi lỗi
- [ ] Trọng số tải từ GitHub Release, không commit

### 5.3 Tài liệu
- [ ] **Model card:** mục đích, dữ liệu, chỉ số theo lớp và theo điều kiện, giới hạn đã biết, rủi ro, cách dùng đúng/sai
- [ ] **Technical write-up:** vấn đề, kiến trúc, thí nghiệm, kết quả, bài học
- [ ] README + phát hành **v1.0** (GitHub Release + changelog)

### 5.4 Video & Demo Day
- [ ] Video 2 phút: vấn đề → demo trực tiếp → số liệu → quyền riêng tư
- [ ] Bộ demo: laptop (hoặc Pi 5) + webcam trên giá đỡ, 2 mũ bảo hộ, 2 áo phản quang, băng dán vàng đen, loa
- [ ] Kịch bản demo 3 phút + video quay sẵn dự phòng
- [ ] Q&A: quyền riêng tư công nhân, báo động giả, vì sao không dùng cloud, chi phí triển khai
- [ ] 24/01 dry-run

---

## 6. Hướng mở rộng sau v1.0 (không thuộc phạm vi chấm)
- **Xác minh ca mơ hồ bằng VLM nhỏ chạy trên thiết bị:** chỉ gửi ca "không chắc" cho mô hình thị giác–ngôn ngữ kiểm tra lại để giảm báo động giả. Hướng này đang được nghiên cứu ([arXiv 2605.19869](https://arxiv.org/html/2605.19869v1)); AI HAT+ 2 (8 GB RAM riêng) chạy được VLM nhỏ.
- Báo cáo an toàn định kỳ bằng tiếng Việt sinh tự động từ nhật ký vi phạm.
- Nhiều camera, đồng bộ thống kê trong mạng nội bộ.

---

## 7. Rủi ro & phương án dự phòng

| Rủi ro | Khả năng | Ảnh hưởng | Phương án |
|---|---|---|---|
| Không mượn được Pi 5 / Hailo | Trung bình | Thiếu số đo trên edge thật | CPU laptop là nền tảng chính (KPI khóa chấp nhận); trích benchmark công bố, ghi rõ nguồn |
| Lớp `no_*` ít mẫu | Cao | Bỏ sót vi phạm | Kết hợp lớp `no_*` với luật "không thấy PPE ở vùng cơ thể"; bổ sung SH17 + ảnh tự quay |
| mAP ảo do rò rỉ dữ liệu | Cao | Demo thật kém hơn báo cáo | Tách test theo nguồn (mục 3.4); test cuối trên video tự quay |
| Báo động giả nhiều | Trung bình | Người dùng mất tin tưởng | Debouncer N/M, ngưỡng theo ngân sách, luật trạng thái máy, nút bác bỏ để thống kê |
| Hailo DFC khó cài trên Windows | Cao | Trễ Phase 3 | WSL2/Docker Ubuntu 22.04; nếu vẫn lỗi, dùng NCNN trên CPU Pi |
| Xung đột licence (AGPL / NC-SA) | Thấp | Rủi ro pháp lý khi công bố | Repo đã là AGPL-3.0; ghi rõ trọng số huấn luyện có SH17 chỉ dùng phi thương mại |
| Mentor không chấp nhận đề tài ngoài y tế | Thấp – TB | Phải đổi hướng | Xác nhận sớm; nhấn mạnh góc an toàn & sức khỏe lao động |
| Làm một mình, thiếu thời gian | Cao | Trễ hạn | Ưu tiên tiêu chí chấm; mục "mở rộng" làm sau cùng |

---

## 8. Căn cứ pháp lý & đạo đức
- **Luật An toàn, vệ sinh lao động 84/2015/QH13** và **Thông tư 25/2022/TT-BLĐTBXH** về trang cấp phương tiện bảo vệ cá nhân (nhóm: đầu, thính giác, mắt-mặt, hô hấp, thân thể, tay, chân, chống ngã) ([Thông tư 25/2022](https://thuvienphapluat.vn/cong-dong-dan-luat/thong-tu-252022ttbldtbxh-dieu-kien-duoc-trang-cap-phuong-tien-bao-ve-ca-nhan-202775.html)).
- **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** và **Nghị định 356/2025/NĐ-CP**: hình ảnh nhận diện được người là dữ liệu cá nhân → thông báo cho công nhân, làm mờ, chỉ lưu vi phạm, có thời hạn xóa.
- **Luật Trí tuệ nhân tạo 134/2025/QH15**: minh bạch việc dùng AI, có người giám sát quyết định.
- Số liệu bối cảnh: năm 2024 có 8.286 vụ tai nạn lao động, 727 người chết ([Thông báo 630/TB-BLĐTBXH](https://thuvienphapluat.vn/van-ban/Lao-dong-Tien-luong/Thong-bao-630-TB-BLDTBXH-2025-tinh-hinh-tai-nan-lao-dong-2024-644581.aspx)).

---

## 9. Dữ liệu & lệnh tải

> Chạy trong **Git Bash** tại thư mục gốc repo. Dữ liệu nằm trong `data/` (đã chặn trong `.gitignore`), **không commit, không phân phối lại**.

| # | Dataset | Vai trò | Dung lượng | Licence |
|---|---|---|---|---|
| 1 | [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) | Huấn luyện chính (Phase 1); có lớp thiếu PPE | ~650 MB | CC BY 4.0 |
| 2 | [SH17](https://github.com/ahmadmughees/SH17dataset) | Bổ sung ảnh nhà máy, 8.099 ảnh, 17 lớp (Phase 2) | ~10 GB | CC BY-NC-SA 4.0 |
| 3 | [CHV – Color Helmet and Vest](https://github.com/ZijianWang-ZW/PPE_detection) | Tùy chọn: 1.330 ảnh công trường, mũ 4 màu + áo | nhỏ | Kiểm tra licence trong repo trước khi dùng |
| 4 | Video tự quay | Tập test cuối, báo động giả, demo (Phase 1, 4) | – | Nội bộ, có phiếu đồng ý |

```bash
mkdir -p data/raw/{construction-ppe,sh17,own-videos}
```

### 9.1 Construction-PPE

```bash
curl -L -C - -o data/raw/construction-ppe.zip https://github.com/ultralytics/assets/releases/download/v0.0.0/construction-ppe.zip
unzip -q -o data/raw/construction-ppe.zip -d data/raw/ && rm data/raw/construction-ppe.zip
```

> Cách nhanh hơn: Ultralytics tự tải khi huấn luyện với `data=construction-ppe.yaml` (vào thư mục `datasets/` theo cấu hình Ultralytics). Bộ này có 12 lớp: `helmet, gloves, vest, boots, goggles, Person, no_helmet, no_goggle, no_gloves, no_boots, forklift, no_vest`.

### 9.2 SH17 (qua Kaggle)

Cần tài khoản Kaggle: **Settings → API → Create New Token**, đặt `kaggle.json` vào `~/.kaggle/` (không commit).

```bash
pip install kaggle
kaggle datasets download -d mugheesahmad/sh17-dataset-for-ppe-detection -p data/raw/sh17 --unzip
```

### 9.3 Video tự quay
- Chỉ quay thành viên nhóm, có phiếu đồng ý; không quay người ngoài.
- Quay theo ma trận kịch bản (mục 4.2); lưu vào `data/raw/own-videos/` (đuôi video đã bị chặn trong `.gitignore`).

### 9.4 Kiểm tra sau khi tải

```bash
du -sh data/raw/*
git status   # không được xuất hiện file nào trong data/
```

---

## 10. Tài liệu tham khảo
- Ultralytics – [YOLO26](https://docs.ultralytics.com/models/yolo26) · [Export](https://docs.ultralytics.com/modes/export/) · [Raspberry Pi](https://docs.ultralytics.com/guides/raspberry-pi) · [Hailo](https://docs.ultralytics.com/integrations/hailo) · [Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) · [Licence](https://www.ultralytics.com/license)
- Raspberry Pi – [AI HATs documentation](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html)
- Roboflow – [Supervision](https://github.com/roboflow/supervision) · [PolygonZone](https://github.com/roboflow/polygonzone)
- Dữ liệu – [SH17 (arXiv 2407.04590)](https://arxiv.org/abs/2407.04590) · [CHV (Sensors 2021)](https://doi.org/10.3390/s21103478)
- Phương pháp – [PPE detection feasibility on SH17](https://github.com/Jinwooseol/ppe-detection-feasibility) · [Critical Review of PPE Detection (MDPI Buildings)](https://www.mdpi.com/2075-5309/16/23/4729)
