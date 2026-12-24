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
| 1 · Prototype v0.1 | 19 – 22/12 | **A3** (19/12) | Mô hình PPE đầu tiên chạy trên webcam | mAP@0.5 ≥ 0,60 trên tập test tách theo nguồn; video demo |
| 2 · Tích hợp end-to-end | 22 – 26/12 | **A4** (26/12) | Camera → cảnh báo → dashboard hoàn chỉnh trên laptop | Một kịch bản chạy trọn vẹn, có nhật ký vi phạm |
| 3 · Tối ưu edge | 27/12 – 02/01 | **A5** (02/01) | Chạy thời gian thực trên CPU; Hailo nếu có | ≥ 5 FPS CPU, p95 ≤ 200 ms, INT8 giảm ≤ 3 điểm mAP |
| 4 · Độ bền & người dùng | 03 – 09/01 | **A6** (09/01) | Chịu được điều kiện thật, người dùng tin được | Suy giảm ≤ 15%, ≤ 2 báo động giả/giờ, SUS ≥ 70 |
| 5 · Đóng gói & Demo Day | 10 – 24/01 | **A7** (23/01) | v1.0 người ngoài chạy được, bộ demo sẵn sàng | README ≤ 15 phút, chạy 30 phút không lỗi |

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d/%m
    section Phase
    1 Prototype (A3)            :p1, 2026-12-19, 4d
    2 End-to-end (A4)           :p2, 2026-12-22, 5d
    3 Edge & benchmark (A5)     :p3, 2026-12-27, 7d
    4 Robustness & users (A6)   :p4, 2027-01-03, 7d
    5 Release & Demo Day (A7)   :p5, 2027-01-10, 15d
    section Mốc
    Feature freeze              :milestone, 2027-01-10, 0d
    Dry-run                     :milestone, 2027-01-24, 0d
```

### Bản đồ bài nộp (theo yêu cầu LMS khóa DA3)

ROADMAP là nơi chỉ đạo chính; bảng dưới gắn **đúng tên sản phẩm và tiêu chí chấm** của từng bài vào phase tương ứng để không sót khi nộp. Mỗi bài nộp bằng link (repo / file trong repo / YouTube không công khai).

| Bài (hạn) | Sản phẩm phải có | Tiêu chí chấm (điểm) | Phase / mục |
|---|---|---|---|
| **A4** (26/12) | Link PR đã review + CI xanh · ảnh chụp MLflow ≥ 4 run so sánh · video demo end-to-end 1 phút | Demo từ **camera thật** (30) · UI cảnh báo + hiển thị confidence (15) · tracking đủ params/metrics/artifacts (20) · code review + CI + test (20) · thí nghiệm có kiểm soát, kết luận rõ (15) | Phase 2 · 2.11 |
| **A5** (02/01) | `docs/benchmark.md` · script benchmark tái lập · bảng định dạng × thiết bị × mAP × p50/p95 × FPS · reliability diagram | Metric đúng định nghĩa, **có CI 95%** (25) · sensitivity/specificity với ngưỡng được biện luận (15) · calibration đo và thảo luận (15) · latency đúng phương pháp: warm-up, p50/p95, cùng imgsz (25) · so sánh ≥ 2 định dạng/thiết bị, kết luận chọn cấu hình (20) | Phase 3 · 3.5 |
| **A6** (09/01) | `docs/robustness.md` · bảng suy giảm **5 điều kiện** · tổng hợp user test 3 – 5 người · danh sách **issue cải tiến** đã tạo | Thiết kế bộ test biến đổi (20) · đo và diễn giải suy giảm (25) · **phân tích nhóm con / thiên lệch** (20) · user test có kịch bản, tuân thủ riêng tư (20) · hành động cải tiến cụ thể (15) | Phase 4 · 4.6 |
| **A7** (23/01) | GitHub release v1.0 · `docs/model_card.md` · technical write-up **PDF 4 – 6 trang** (khung TRIPOD+AI rút gọn) · video 2 phút | Người ngoài cài và chạy được theo README (25) · model card trung thực về giới hạn, out-of-scope (20) · write-up đủ phương pháp / kết quả / CI (25) · pháp lý – đạo đức đúng văn bản (15) · video rõ, đúng thời lượng (15) | Phase 5 · 5.5 |
| **Dry-run** (24/01, lộ trình chung) | Slide PDF · video buổi dry-run · checklist dry-run · `docs/qa-bank.md` ≥ 15 câu · **3 issue cải thiện đã đóng** trước Demo Day | Cấu trúc vấn đề → giải pháp → demo → kết quả → kế hoạch, đúng giờ 10 phút (30) · demo live thành công, có dự phòng (30) · trả lời Q&A ngắn, có số liệu (20) · tiếp thu feedback (20) | Phase 5 · 5.6 |

**Hệ quả với cách làm:**
- A6 và dry-run cần **GitHub issue** → dùng lại Issues (tạo trên web), mỗi việc cải tiến một issue, PR ghi `Closes #<số>`.
- A4 chấm "demo từ camera thật" → demo chính dùng **webcam laptop** (người không đội mũ = vi phạm thật, không cần đồ bảo hộ); video Pexels làm cảnh bổ sung.
- A5 / A7 cần **khoảng tin cậy 95%** → mọi chỉ số chính tính bằng bootstrap theo ảnh (1.000 lần lấy mẫu lại).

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
- SafeSight đã hiện thực hai ý này trong `rules.py`: PPE phải nằm đúng vùng cơ thể; cảnh báo theo **đợt vi phạm** (bắt đầu khi vi phạm xuất hiện N/M khung, kết thúc khi vắng mặt liên tục ~2 giây, mỗi đợt báo một lần).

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
    RULE --> DEB[AlarmDebouncer ✅<br/>đợt vi phạm: N/M khung + release]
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
- [x] Đóng 6 issue EndoLens (#25 – #29, #36)
- [x] Cập nhật mục **About** của repo: mô tả + 7 topics
- [x] Đóng Project board cũ "MoodLens - Nhóm 3 Kanban"
- [x] Xóa nhánh local `docs/24-architecture`
- [ ] Gửi mentor thông báo đổi đề tài (kèm link ADR-0001), xác nhận tiêu chí chấm A3 – A7, xin gia hạn A3 nếu cần

**Xong khi:** GitHub không còn issue EndoLens mở; mentor đã phản hồi về đề tài mới.

---

## Phase 1 · Prototype v0.1 (19 – 22/12) → A3 ✅

**Mục tiêu:** mô hình phát hiện PPE đầu tiên chạy trên webcam cùng luật an toàn, có số liệu đánh giá **trung thực** (tập test khác nguồn) và video demo để nộp A3.

**Sản phẩm bàn giao**

| # | Sản phẩm | Vị trí |
|---|---|---|
| 1 | Cấu hình lớp & vùng | `configs/classes.yaml`, `configs/zones.example.yaml` |
| 2 | Công cụ dữ liệu: thống kê dataset, trích khung video, kiểm tra rò rỉ | `src/safesight/data/` |
| 3 | Cấu hình dataset cho huấn luyện trên GPU máy | `configs/data/construction-ppe.yaml` |
| 4 | Đánh giá + thư viện ca sai | `src/safesight/evaluate.py`, `src/safesight/data/error_gallery.py` |
| 5 | Bộ phát hiện + vẽ + demo webcam | `src/safesight/detector.py`, `draw.py`, `detect.py` |
| 6 | Báo cáo A3 + video demo 1 – 2 phút | `docs/experiments/a3-prototype.md` |

**Xong khi (nghiệm thu Phase 1):**
- mAP@0.5 ≥ 0,60 trên **tập test khác nguồn** (SH17 chia theo nhiếp ảnh gia), có bảng AP theo từng lớp
- `python -m src.safesight.detect --source 0 ...` chạy ≥ 10 FPS trên laptop, hiển thị hộp, vùng, cảnh báo
- Video lưu ra đĩa đã làm mờ đầu/mặt
- CI xanh; mã mới có test (dùng mô hình giả, CI không tải trọng số)

### 1.0 Phân công & thứ tự

| Ký hiệu | Ai làm | Loại việc |
|---|---|---|
| 🧑‍💻 | Claude | Thiết kế, viết mã, test, tài liệu, điền số liệu vào báo cáo |
| 🙋 | Bạn | Tải dữ liệu, quay video, gán nhãn, huấn luyện / đánh giá / demo, commit & push, nộp LMS |

```mermaid
flowchart LR
    A[1.1 Cấu hình lớp<br/>& công cụ dữ liệu 🧑‍💻] --> B[1.2 Tải Construction-PPE<br/>+ thống kê 🙋]
    A --> C[1.3 Quay video, trích khung,<br/>gán nhãn tập test 🙋]
    B --> E[1.4 Huấn luyện n / s<br/>trên GPU máy 🙋]
    A --> F[1.6 Detector + demo webcam 🧑‍💻]
    E --> G[1.5 Đánh giá + 20 ca sai 🙋🧑‍💻]
    C --> G
    E --> H[1.6 Chạy demo, quay video 🙋]
    F --> H
    G --> I[1.7 Báo cáo A3 🧑‍💻 → nộp 🙋]
    H --> I
```

| Ngày | 🧑‍💻 Claude | 🙋 Bạn |
|---|---|---|
| **D1 (19/12)** | 1.1 cấu hình + công cụ dữ liệu | 1.2 cài môi trường GPU, tải dữ liệu, chạy thống kê; 1.3 quay video |
| **D2 (20/12)** | 1.6 detector, vẽ, demo webcam | 1.3 trích khung + gán nhãn ~100 ảnh; 1.4 huấn luyện trên GPU máy (n, rồi s) |
| **D3 (21/12)** | 1.5 công cụ đánh giá + thư viện ca sai; điền báo cáo | 1.5 chạy đánh giá; 1.6 chạy demo, quay video |
| **D4 (22/12)** | Hoàn thiện báo cáo theo số liệu | Xem lại, nộp A3 (nếu mentor đồng ý gia hạn) |

**Nhánh & PR (3 PR):** `feat/p1-data-tools` (1.1) → `feat/p1-detector-demo` (1.6) → `docs/p1-a3-report` (1.5 + 1.7).

### 1.1 Cấu hình lớp & công cụ dữ liệu 🧑‍💻 (D1) ✅

**Quyết định:** Phase 1 **huấn luyện trên nguyên 12 lớp gốc** của Construction-PPE (không chuyển đổi nhãn → nhanh, ít lỗi). Việc đổi tên/bỏ lớp làm ở tầng suy luận qua `classes.yaml`.

- [x] `configs/classes.yaml`
  - Bộ lớp dự án: `person, helmet, no_helmet, vest, no_vest, gloves, no_gloves, goggles, no_goggles, forklift`
  - Ánh xạ từ Construction-PPE: `Person → person`, `no_goggle → no_goggles`; **bỏ qua** `boots`, `no_boots` (camera trên cao khó thấy chân)
  - Chừa chỗ cho ánh xạ SH17 (Phase 2)
- [x] `configs/data/construction-ppe.yaml`: dữ liệu cục bộ, giữ nguyên 12 lớp gốc
- [x] `configs/zones.example.yaml`: 1 camera, 1 vùng "khu máy" (nửa dưới khung hình), PPE bắt buộc `helmet, vest`, cấm vào khi máy chạy
- [x] `src/safesight/config.py`: đọc & kiểm tra 2 file YAML (đa giác ≥ 3 điểm, PPE thuộc bộ lớp, không trùng tên vùng) → trả về `Zone` và bảng ánh xạ lớp
- [x] `src/safesight/data/dataset_stats.py`: đọc nhãn YOLO + `data.yaml` → số ảnh, số đối tượng mỗi lớp, phân bố kích thước hộp (nhỏ/vừa/lớn), số ảnh không nhãn; xuất bảng Markdown + ảnh lưới 16 mẫu có vẽ nhãn
- [x] `src/safesight/data/extract_frames.py`: trích khung từ video mỗi `N` giây, tên file `<video_id>_<giây>.jpg`, **xóa EXIF**, ghi `manifest.csv` (video_id, thời điểm, đường dẫn)
- [x] `src/safesight/data/check_split.py`: cảnh báo nếu cùng `video_id` hoặc ảnh trùng (hash) xuất hiện ở hai tập
- [x] Thêm `pyyaml` vào `requirements.txt`
- [x] Test cho `config.py`, `dataset_stats.py`, `extract_frames.py` (video tổng hợp tạo bằng OpenCV), `check_split.py`

**Xong khi:** `pytest` xanh (31 test); 3 công cụ chạy được trên dữ liệu mẫu nhỏ trong test.

### 1.2 Cài môi trường GPU, tải & thống kê Construction-PPE 🙋 (D1) ✅

Máy: **Quadro RTX 3000, 6 GB VRAM** → huấn luyện ngay trên máy, không cần Colab.

```bash
source .venv/Scripts/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements-ml.txt
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
yolo checks
yolo settings datasets_dir="$(pwd)/data/raw"
curl -L -C - -o data/raw/construction-ppe.zip https://github.com/ultralytics/assets/releases/download/v0.0.0/construction-ppe.zip
unzip -q -o data/raw/construction-ppe.zip -d data/raw/ && rm data/raw/construction-ppe.zip
python -m src.safesight.data.dataset_stats data/raw/construction-ppe --out runs/stats/construction-ppe
python -m src.safesight.data.check_split data/raw/construction-ppe/images/train data/raw/construction-ppe/images/val
```

- [x] Lệnh kiểm tra GPU in ra `True Quadro RTX 3000` (torch 2.11 + CUDA 12.8, ultralytics 8.4.249)
- [x] Thống kê và kết quả `check_split` đã ghi vào [experiments/a3-prototype.md](experiments/a3-prototype.md) mục 2.1: 800 train / 200 val, không có tập test, không rò rỉ train ↔ val
- [x] Kiểm tra nhãn bằng mắt (thay bằng thư viện ca sai + kiểm tra 60 ca `helmet`, mục 1.5)

### 1.3 Tập test khác nguồn: SH17 chia theo nhiếp ảnh gia 🧑‍💻 viết · 🙋 chạy (D2 – D3)

**Thay đổi so với kế hoạch ban đầu:** không có đồ bảo hộ để tự quay → dùng **SH17** (8.099 ảnh nhà máy từ Pexels, khác hẳn ảnh công trường của Construction-PPE) làm tập test **khác miền**. Video tự quay chuyển sang Phase 4 (khi có mũ/áo).

- [x] 🙋 Tải SH17 qua Kaggle (13,1 GB) vào `data/raw/sh17`
- [x] 🧑‍💻 Xác minh thứ tự 17 lớp bằng đối chiếu nhãn YOLO ↔ VOC → `configs/data/sh17.yaml`
- [x] 🧑‍💻 Kiểm tra cách chia chính thức: **91,8% ảnh val có nhiếp ảnh gia đã xuất hiện trong train** (rò rỉ, khớp nghiên cứu ở mục 3.4)
- [x] 🧑‍💻 `src/safesight/data/convert_sh17.py`: ánh xạ sang 12 lớp Construction-PPE (`person, helmet, vest, gloves`; **`no_helmet` suy ra từ `head` không có mũ đè lên**), chia **theo nhiếp ảnh gia** (test 1.644 ảnh / 201 nhiếp ảnh gia, không trùng train), thu nhỏ ảnh về cạnh dài 1280 px, bỏ EXIF → `configs/data/sh17-cppe.yaml`
- [x] 🙋 Chạy chuyển đổi (train 6.455 / test 1.644 ảnh):
  ```bash
  python -m src.safesight.data.convert_sh17 data/raw/sh17 --out data/raw/sh17-cppe
  ```

**Giới hạn:** SH17 không gán nhãn ủng, kính bảo hộ, xe nâng, `no_vest`, `no_gloves` → trên SH17 chỉ đánh giá được `person, helmet, no_helmet, vest, gloves`.

### 1.4 Huấn luyện trên GPU máy 🙋 (D2) ✅

```bash
yolo detect train data=configs/data/construction-ppe.yaml model=yolo26n.pt epochs=100 imgsz=640 batch=16 patience=20 seed=0 device=0 workers=4 project="$(pwd)/runs/train" name=v0.1-n
yolo detect train data=configs/data/construction-ppe.yaml model=yolo26s.pt epochs=100 imgsz=640 batch=8 patience=20 seed=0 device=0 workers=4 project="$(pwd)/runs/train" name=v0.1-s
```

> `project` phải là đường dẫn tuyệt đối: Ultralytics 8.4 đặt `project` tương đối vào bên trong `runs_dir/<task>` (lần chạy đầu ra `runs/detect/runs/train/...`).

- [x] Huấn luyện xong cả hai (100 epoch, tốt nhất ở epoch 90): **n** mAP@0.5 = 0,762 trên val (24 phút); **s** mAP@0.5 = 0,815 (37 phút) – chi tiết ở [experiments/a3-prototype.md](experiments/a3-prototype.md) mục 3 – 4
- [x] Chép trọng số vào `models/v0.1-n.pt`, `models/v0.1-s.pt`
- [x] `yolo val` lấy AP theo từng lớp: lớp `no_*` recall thấp (n: 0,26 – 0,66), `no_goggle` yếu nhất; s hơn n rõ nhất ở lớp yếu → demo A3 dùng s (mục 4.2 báo cáo)

### 1.5 Đánh giá & phân tích lỗi 🧑‍💻 viết · 🙋 chạy (D3)

- [x] 🧑‍💻 `src/safesight/evaluate.py`: chạy `model.val` cho nhiều mô hình × nhiều tập (tự chọn split `test` nếu có) → `results.md` (AP theo lớp) + `results.json`
- [x] 🧑‍💻 `src/safesight/data/error_gallery.py`: ghép dự đoán với nhãn (IoU ≥ 0,5) → bỏ sót / báo nhầm / nhầm lớp; lưu ảnh lỗi có chú thích, **đã làm mờ đầu**, kèm `summary.md`
- [x] 🙋 Chạy `evaluate` (kết quả ở báo cáo A3 mục 4.3: SH17 mAP50 0,445 / 0,462; `error_gallery` cần chạy lại sau khi sửa lỗi):
  ```bash
  python -m src.safesight.evaluate --weights models/v0.1-n.pt models/v0.1-s.pt --data configs/data/construction-ppe.yaml configs/data/sh17-cppe.yaml --device 0 --out runs/eval/v0.1
  python -m src.safesight.data.error_gallery --weights models/v0.1-s.pt --data configs/data/sh17-cppe.yaml --device 0 --out runs/errors/v0.1-s-sh17 --top 20
  ```
- [x] 🙋 Chạy `error_gallery` (có `--audit helmet`) trên SH17-test
- [x] 🧑‍💻 Phân tích (báo cáo A3 mục 4.3, 5): mAP50 5 lớp giảm 0,83 → 0,45 khi sang nhà máy; kiểm tra 60 ca `helmet`: **50% là mô hình gọi mũ thường / khăn hijab là mũ bảo hộ**, 33% bỏ sót (chủ yếu người tí hon), 12% nhãn SH17 thiếu → hướng cải thiện: bước kiểm tra vùng đầu (Phase 2, mục 2.10)

### 1.6 Detector & demo webcam 🧑‍💻 viết (D2) ✅ · 🙋 chạy (D3)

- [x] `src/safesight/detector.py`
  - `Detector(weights, conf=0.25, imgsz=640, device="cpu", class_map=...)`: nạp YOLO khi khởi tạo (import trễ để CI không cần `ultralytics`)
  - `predict(frame) -> list[Detection]`: đổi tên lớp theo `classes.yaml`, bỏ lớp bị loại, lọc theo ngưỡng
  - Chừa sẵn tham số `backend` cho Phase 3
- [x] `src/safesight/draw.py`: vẽ hộp (xanh = có PPE, đỏ = thiếu PPE), đa giác vùng (đổi màu khi máy chạy), danh sách cảnh báo, FPS, dòng "Khu vực có camera AI giám sát"
- [x] `src/safesight/detect.py` (CLI):
  - `--source` (0 / đường dẫn video / URL IP camera), `--weights`, `--zones`, `--conf`, `--save <file.mp4>`
  - Phím: `m` bật/tắt trạng thái máy, `q` / Esc thoát; `--machine-on`, `--no-track`, `--no-show`
  - Luồng: khung → `Detector` (ByteTrack) → `check_frame` → `AlarmDebouncer` → `draw` → hiển thị; **mặc định làm mờ vùng đầu trước khi hiển thị và ghi video** (`--no-blur` chỉ để gỡ lỗi)
- [x] Test: `Detector` với mô hình giả (trả kết quả cố định); `draw` không lỗi với khung trống / nhiều hộp; `detect` chạy hết một video tổng hợp 10 khung ở chế độ không hiển thị
- [x] Thêm `--machine-schedule` (máy tự đổi trạng thái theo thời gian video) và luật bỏ qua mũ/kính khi đầu nằm ngoài khung hình
- [x] Chạy trên 3 video Pexels (thay cho webcam vì chưa có đồ bảo hộ), ghép video demo `runs/demo/a3-demo.mp4` (43,6 giây):
  ```bash
  python -m src.safesight.detect --source 0 --weights models/v0.1-n.pt --zones configs/zones.example.yaml --save data/demo/a3-demo.mp4
  ```

### 1.7 Báo cáo & nộp A3 🧑‍💻 viết · 🙋 nộp (D3 – D4)

- [x] 🧑‍💻 `docs/experiments/a3-prototype.md`:
  1. Mục tiêu & phạm vi prototype
  2. Dữ liệu: Construction-PPE (thống kê, mất cân bằng lớp), tập test tự quay (kịch bản, số ảnh, cách tách tránh rò rỉ)
  3. Cấu hình huấn luyện (mô hình, epoch, imgsz, seed, phần cứng)
  4. Kết quả: bảng AP theo lớp trên val và own-test; so sánh n và s (độ chính xác vs tốc độ)
  5. Phân tích lỗi: 20 ca sai theo nhóm nguyên nhân, kèm ảnh đã làm mờ
  6. Demo: luồng xử lý, FPS đo được, link video
  7. Hạn chế & kế hoạch Phase 2
- [x] Video demo (3 cảnh Pexels, máy chạy theo lịch 3 giây): https://www.youtube.com/watch?v=UnRKG-iDPjQ
- [x] 🙋 Tải video demo lên YouTube
- [x] Báo cáo + video đã hoàn thành trong repo (LMS đóng nhận bài A3 do quá hạn 19/12) → gửi link trực tiếp cho mentor

### 1.8 Rủi ro riêng của Phase 1

| Rủi ro | Phương án |
|---|---|
| GPU 6 GB hết bộ nhớ / huấn luyện lâu | Giảm `batch`, `imgsz=512`; nếu cần dùng Colab/Kaggle GPU với cùng lệnh |
| mAP trên own-test < 0,60 | Báo cáo trung thực, phân tích nguyên nhân; Phase 2 bổ sung SH17 + ảnh tự quay vào train |
| Lớp `no_*` ít mẫu, bỏ sót | `rules.py` vẫn báo thiếu khi không thấy PPE ở vùng cơ thể; chọn ngưỡng theo lớp ở Phase 3 |
| Webcam laptop chậm | `imgsz=480`, dùng mô hình `n` |
| Không kịp hạn 19/12 | Xin mentor gia hạn đến 22/12 (đã nêu trong Phase 0) |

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
- [x] SQLite `events.db`: `id, time, camera, zone, track_id, kind, confidence, snapshot_path, status (mới / xác nhận / bác bỏ), reviewer`
- [x] Ảnh bằng chứng: cắt quanh người vi phạm, **làm mờ đầu/mặt trước khi ghi đĩa**
- [x] Tự xóa sự kiện quá 30 ngày; test ghi/đọc/xóa

### 2.7 Pipeline & giao diện (`detect.py`, `dashboard.py`)
- [x] `detect.py` ghép: nguồn → phát hiện + tracking → head-check → luật → debouncer → cảnh báo → lưu sự kiện
- [x] Gradio 2 vai trò (`dashboard.py`, đọc cùng `events.db`, tự làm mới 5 giây, chỉ nghe 127.0.0.1):
  - **Cán bộ an toàn:** danh sách cảnh báo + ảnh bằng chứng + độ tin cậy, xác nhận/bác bỏ (human-in-the-loop). Xem trực tiếp ở cửa sổ `detect.py`
  - **Quản lý:** vi phạm theo vùng/loại/ca/ngày, **tỷ lệ cảnh báo bị bác bỏ**
  - [ ] Tỷ lệ tuân thủ theo vùng/ca cần số người-giờ quan sát (không chỉ số vi phạm) → Phase 4
- [x] Dòng "Khu vực có camera AI giám sát" + "Hỗ trợ an toàn – không thay thế cán bộ an toàn" luôn hiển thị

### 2.8 Cải thiện mô hình (v0.2)
- [ ] Tải SH17; `src/safesight/data/map_classes.py` ánh xạ lớp SH17 → bộ lớp chung (SH17 không có lớp `no_*`: suy ra "thiếu mũ" từ lớp `Head` không có `Helmet` đè lên)
- [ ] Huấn luyện v0.2 trên Construction-PPE + SH17; so sánh với v0.1 trên **cùng tập test**
- [ ] Ghi thí nghiệm bằng MLflow (tham số, mAP theo lớp, đường dẫn trọng số)

### 2.10 Kiểm tra lại vùng đầu (head-check) – tính mới của dự án

**Căn cứ:** kiểm tra 60 ca lỗi `helmet` trên SH17 (báo cáo A3 mục 5.1): một nửa là mô hình coi **mũ lưỡi trai, mũ vải, khăn hijab** là mũ bảo hộ → người không được bảo vệ mà không bị cảnh báo.

- [x] `src/safesight/data/make_head_crops.py`: cắt vùng đầu từ nhãn có sẵn → 2 lớp `helmet` / `no_helmet` (Construction-PPE: `helmet`, `no_helmet`; SH17-train: `helmet`, `head` không mũ – trong đó có rất nhiều mũ thường, khăn, tóc làm **mẫu âm khó**); giữ đúng cách chia train/test theo nguồn
- [x] Huấn luyện `yolo26n-cls` trên ảnh cắt 128×128: 3,2 MB, 3 phút, top-1 val 0,974 → `models/head-check.pt`
- [x] `src/safesight/head_check.py`: với mỗi người trong vùng giám sát, cắt vùng đầu → phân loại → **bỏ phiếu theo `track_id`** qua K khung → kết hợp với kết quả detector trong `rules.py`
- [x] `src/safesight/eval_head.py` (+ `stats.py` bootstrap CI 95%, `tracking.py` ghi MLflow): so detector và head-check trên từng đầu có nhãn; `detect.py --head-check <weights>`
- [x] Đánh giá trên SH17-test (`docs/experiments/a4-integration.md`): sensitivity "không đội mũ" 0,916 → **0,984**, bỏ sót giảm 81%; specificity 0,850 → 0,879 (CI chồng lấn)
- [x] Kiểm tra lại 60 ca của A3: sửa đúng 35/42 ca (khăn hijab 8/8, mũ thường 12/17, mũ thật bị thiếu nhãn 7/7)

### 2.11 Bài nộp A4 (26/12)

**Thí nghiệm có kiểm soát (≥ 4 run trong MLflow)** – cùng tập SH17-test và val Construction-PPE, cùng `imgsz=640`, cùng seed; chỉ đổi một yếu tố mỗi lần:

| Run | Thay đổi | Câu hỏi trả lời |
|---|---|---|
| R1 | YOLO26n v0.1 (baseline) | Mốc so sánh |
| R2 | YOLO26s v0.1 | Mô hình lớn hơn có giúp khác miền không? |
| R3 | R2 + head-check | Head-check giảm báo nhầm `helmet` (mũ thường, khăn) bao nhiêu? |
| R4 | v0.2 (thêm SH17-train; chọn mô hình trên val công trường + val SH17 theo nhiếp ảnh gia) | Dữ liệu đúng miền giúp bao nhiêu? |
| R5 | R4 + head-check | Hai cải tiến có cộng dồn không? |

- [x] R1–R3 đã ghi MLflow (`eval_head --mlflow`, `evaluate --mlflow`)
- [x] Lần thử v0.2 chọn mô hình bằng val công trường → giữ epoch 1; đã tách val SH17 (`split_fit.py`) để chạy lại R4
- [x] R4: v0.2 → SH17-test mAP50 0,462 → 0,634 (đạt mục tiêu ≥ 0,60), Construction-PPE 0,814 → 0,803; bỏ sót người không mũ 187 → 22
- [x] R5: v0.2 + head-check, 2 luật kết hợp: ưu tiên an toàn (bỏ sót 9) / ưu tiên ít báo nhầm (báo nhầm 7)
- [x] `HeadCheck` khi chạy thật: đổi từ "thay thế detector" sang **kết hợp** (`--head-mode and|or|override`, mặc định `and`), mặc định dùng `models/v0.2-s.pt`
- [x] MLflow ghi đủ **params** (mô hình, dữ liệu, imgsz, ngưỡng, seed, commit), **metrics** (mAP50, mAP50-95, AP theo lớp, tỷ lệ báo nhầm `helmet` theo nhóm), **artifacts** (trọng số, bảng kết quả, biểu đồ); `mlflow ui` → chụp màn hình so sánh các run
- [x] UI: dòng **"Hỗ trợ an toàn – không thay thế cán bộ an toàn"** luôn hiển thị; mỗi hộp và mỗi cảnh báo **hiện confidence** (dưới 0,5 → "cần người xem")
- [x] Video demo **từ webcam thật** (41 giây): thiếu mũ/áo → cảnh báo kèm độ tin cậy, mặt đã làm mờ; bấm `m` → cảnh báo vùng cấm. https://youtu.be/YD3N3OqHtnY · ảnh dashboard xác nhận cảnh báo: `docs/experiments/img/a4-dashboard.png`
- [x] PR #44 có self-review + CI xanh, đã merge 20/12
- [x] Kết luận thí nghiệm ghi trong `docs/experiments/a4-integration.md`

### 2.9 Tài liệu nền cho đề tài mới
- [ ] `docs/dataset_card.md`: dataset, licence, phân bố lớp, cách tách tập, giới hạn
- [ ] `docs/data_policy.md`: hình ảnh công nhân là dữ liệu cá nhân → thông báo, làm mờ, chỉ lưu vi phạm, thời hạn xóa (kế thừa bản EndoLens ở tag `archive/endolens`)
- [ ] `docs/architecture.md`: sơ đồ, điểm dữ liệu nhạy cảm, ngân sách độ trễ, BOM có giá + cột "Lab có sẵn?"

**Xong khi:** `python -m src.safesight.app` → bỏ mũ trong vùng → cảnh báo trong ≤ 1 giây → sự kiện có ảnh đã làm mờ trên dashboard → cán bộ bấm xác nhận.

---

## Phase 3 · Tối ưu edge & benchmark (21/12 – 02/01) → A5

**Mục tiêu:** chọn được cấu hình chạy trên thiết bị biên dựa trên số liệu đáng tin: độ chính xác có CI 95%, ngưỡng có biện luận, độ tin cậy đã hiệu chỉnh, độ trễ đo đúng phương pháp.
**Nhánh:** `feat/p3-benchmark` → PR → merge trước 01/01.

**Quyết định trước khi làm:**

| Vấn đề | Chọn | Lý do |
|---|---|---|
| Thiết bị | (1) GPU Quadro RTX 3000 · (2) CPU i7 6 nhân / 12 luồng · (3) **CPU giới hạn 4 luồng** | (3) thay cho Pi 5 (4 nhân). Pi / Hailo là tùy chọn, không nằm trên đường găng |
| Định dạng | PyTorch FP32 (tham chiếu) · ONNX FP32 (ONNX Runtime) · OpenVINO FP16 và **INT8** | Laptop dùng CPU Intel nên OpenVINO là backend tự nhiên. INT8 là cách thực tế để chạy trên CPU |
| Mô hình | v0.2-s (đang dùng) và **v0.2-n** (ứng viên cho thiết bị biên, cần huấn luyện) | Bản `n` nhỏ hơn 4 lần, phù hợp CPU / Pi |
| Tập dữ liệu | **Chọn** ngưỡng / nhiệt độ trên val (Construction-PPE val + SH17 val theo nhiếp ảnh gia). **Báo cáo** trên SH17-test | Không chọn bất cứ thứ gì trên test (bài học từ lần thử v0.2) |
| CI 95% | Bootstrap 1.000 lần **theo ảnh** cho mAP50, sensitivity, specificity, ECE | Đúng yêu cầu chấm A5 |

### 3.0 Chuẩn bị (bạn chạy)
- [x] Cài thư viện xuất mô hình: `onnx onnxslim openvino nncf` (đã thêm vào `requirements-ml.txt`)
- [x] Huấn luyện **v0.2-n**, cùng công thức với v0.2-s (`cppe-sh17.yaml`, 30 epoch, từ `v0.1-n.pt`): mAP50 trên val gộp 0,722 (bản `s` 0,779)

### 3.1 Xuất mô hình (`src/safesight/export.py`)
- [x] Một lệnh xuất ra (`export.py`):
  - detector v0.2-s / v0.2-n sang ONNX, OpenVINO FP16 và OpenVINO INT8. Dữ liệu hiệu chuẩn INT8 lấy từ val, không lấy từ test
  - head-check sang ONNX / OpenVINO
- [ ] `detect.py --weights` nhận được `.onnx` và thư mục `_openvino_model` (Ultralytics tự chọn backend); thêm `--threads` để giới hạn luồng CPU
- [x] Bảng kích thước mô hình (MB) theo định dạng: s 20,3 (pt) → 10,5 (INT8); n 5,5 → 3,3; head-check 3,2 → 1,9

### 3.2 Độ chính xác có CI 95% (`src/safesight/metrics.py`)
- [x] Lưu dự đoán từng ảnh **một lần**, rồi tính lại AP50 theo lớp trên 1.000 mẫu bootstrap theo ảnh. Không chạy lại mô hình 1.000 lần
- [x] Kiểm chứng với Ultralytics `val` (v0.2-s): SH17-test 0,637 so với 0,634; Construction-PPE val 0,790 so với 0,803. Lệch do tiền xử lý; mọi định dạng đi qua cùng bộ đo
- [x] Bảng: định dạng × mô hình × mAP50 [CI] trên SH17-test và Construction-PPE val. Trọng tâm: **INT8 mất bao nhiêu mAP**
  - Hiệu số ghép cặp (`paired_difference`, SH17-test): INT8 − FP32 = s −0,006 [−0,017; +0,004], n −0,007 [−0,018; +0,001] → **không mất có ý nghĩa**; n − s = −0,055 [−0,087; −0,034]

### 3.3 Độ trễ (`src/safesight/benchmark.py`)
- [x] Bộ khung cố định: 220 khung đầu của video Pexels 1080p (`configs/benchmark.yaml`), nạp sẵn vào RAM
- [x] Phương pháp:
  - **20 khung warm-up**, rồi **200 khung đo**, cùng `imgsz` (640, thêm 480), `batch=1`
  - Đo **end-to-end**: đọc ảnh → tiền xử lý → mô hình → hậu xử lý → head-check → luật
  - Ghi thời gian **từng giai đoạn** và **p50 / p95 / FPS**
- [x] Ghi kèm: CPU %, RAM (psutil), kích thước mô hình, cấu hình máy, số luồng. Mỗi cấu hình là một run MLflow (experiment `safesight-a5`)
  - Mỗi cấu hình chạy trong **tiến trình riêng**. Lần đo đầu chạy chung một tiến trình nên bị nhiễu: ONNX / PyTorch 4 nhân thừa hưởng nhóm luồng 12 luồng, RAM bị cộng thư viện CUDA
- [x] Bảng **định dạng × thiết bị × mAP × p50 / p95 × FPS**: 4 định dạng × 3 thiết bị (`docs/benchmark.md` mục 3)

### 3.4 Ngưỡng có biện luận (`src/safesight/thresholds.py`)
- [x] Đơn vị đánh giá là **từng đầu / người** (giao thức của `eval_head.py`), lớp dương = không đội mũ
- [x] Quét trên val (260 ảnh sạch với cả hai mô hình, 100 cấu hình):
  - ngưỡng tin cậy của detector (0,25 – 0,60),
  - ngưỡng head-check (0,3 – 0,8). Head-check chọn trên `head-crops/val`, tập nó chưa học,
  - luật kết hợp (`and` / `or`)
- [x] **Tiêu chí:** tối đa specificity với điều kiện **sensitivity ≥ 0,95**. Lý do: bỏ sót một người không đội mũ nguy hiểm hơn một lần báo nhầm
  - Ngân sách "≤ 2 báo động giả / giờ" chưa đo được vì không có video dài. Phase 4 đo trên video 30 phút
- [x] Báo cáo sensitivity / specificity [CI] trên SH17-test tại ngưỡng đã chọn. Đặt ngưỡng đó làm mặc định trong `detect.py`: head-check override 0,30 → test sens 0,979 [0,971; 0,986], spec 0,925 [0,870; 0,968]

### 3.5 Hiệu chỉnh độ tin cậy (`src/safesight/calibration.py`)
- [x] **Head-check** (quyết định cảnh báo mũ): ECE 0,007, T = 1,21
  - reliability diagram và **ECE 10 bin** trên test,
  - **temperature scaling** fit trên val,
  - so sánh trước / sau hiệu chỉnh, và PyTorch so với INT8
- [x] **Detector** (thiếu tự tin, T = 0,40; ECE 0,088 → 0,049; INT8 không xấu hơn): độ tin cậy của mỗi hộp so với việc hộp đó đúng hay sai (khớp IoU ≥ 0,5) cho `person`, `helmet`, `no_helmet`. Temperature fit trên logit(conf) ở val. Trước / sau INT8
- [x] Hình PNG trong `docs/experiments/img/`, kèm phần thảo luận: hiệu chỉnh xong thì "tin cậy 0,8" có đúng khoảng 80% hay không

### 3.6 Tối ưu pipeline (nếu còn thời gian)
- [x] **Nút thắt là khâu vẽ, không phải mô hình**: vẽ chữ tiếng Việt trên khung 1080p mất ~28 ms (chuyển cả khung sang Pillow + vẽ font mỗi khung). Sửa: chỉ chuyển mảnh quanh chữ + cache ảnh chữ → **~8 ms**; n-INT8 cả pipeline 49 → 30 ms
- [ ] Tách luồng đọc camera và suy luận (hàng đợi 1 phần tử, bỏ khung cũ)
- [ ] Chọn `imgsz` 480 hoặc 640 dựa trên bảng ở mục 3.3 (chưa làm: mô hình xuất cố định 640; n-INT8 ở 640 đã đạt 32 FPS trên 4 nhân)

### 3.7 Bài nộp A5 (02/01)
- [x] `docs/benchmark.md`:
  - định nghĩa metric,
  - bảng độ chính xác có CI (3.2),
  - ngưỡng và lý do chọn (3.4),
  - calibration (3.5),
  - bảng độ trễ (3.3),
  - **kết luận chọn cấu hình** cho demo laptop và cho thiết bị biên,
  - giới hạn
- [x] Tái lập: mục 8 của `docs/benchmark.md` (`benchmark.py --config configs/benchmark.yaml` cho độ trễ)
- [x] PR #45 có self-review + CI xanh, đã merge 21/12. Nộp link `docs/benchmark.md` và link PR (MLflow `safesight-a5` ghi đủ run; run độ trễ lần đo đầu gắn tag `superseded`)

### Lịch

| Ngày | Việc | Ai |
|---|---|---|
| 21/12 | 3.0 cài thư viện, huấn luyện v0.2-n · mình viết `export.py` | Bạn chạy, mình code |
| 22 – 23/12 | 3.1 xuất mô hình · 3.2 `metrics.py` (mAP có CI) | Mình code, bạn chạy export |
| 24 – 25/12 | 3.3 `benchmark.py`, chạy toàn bộ bảng độ trễ (khoảng 30 phút) | Mình code, bạn chạy |
| 26/12 | **Nộp A4** · 3.4 ngưỡng | |
| 27 – 28/12 | 3.5 calibration | |
| 29 – 31/12 | `docs/benchmark.md`, kết luận, PR | |
| 01 – 02/01 | Dự phòng · **nộp A5** | |

**Xong khi:** có bảng định dạng × thiết bị kèm CI, ngưỡng được biện luận, reliability diagram, và một câu kết luận chọn cấu hình dựa trên số liệu. Ví dụ: "OpenVINO INT8 v0.2-n, 4 luồng: p95 … ms, mAP giảm … [CI]".

---

## Phase 4 · Độ bền, thiên lệch, ổn định & thử nghiệm người dùng (22/12 – 08/01) → A6

**Mục tiêu:** biết hệ thống hỏng ở đâu, với ai, và sửa được gì, có số liệu. **Nhánh:** `feat/p4-robustness` → PR → merge trước 08/01.

**Quyết định trước khi làm:**

| Vấn đề | Chọn | Lý do |
|---|---|---|
| Cấu hình đánh giá | Detector v0.2-s + head-check override 0,30 (mặc định sau A5). Thêm v0.2-n INT8 (cấu hình thiết bị biên) | Đánh giá đúng thứ sẽ chạy thật |
| Ảnh biến đổi | Tự viết bằng OpenCV/NumPy, **seed cố định**, 3 mức độ mỗi điều kiện | Không thêm thư viện (Albumentations); tái lập được |
| Đơn vị đo | mAP50 (`metrics.py`) **và** sensitivity / specificity theo đầu (`thresholds.py`), CI 95% + **hiệu ghép cặp so với ảnh gốc** | Cùng ảnh, cùng nhãn → so sánh ghép cặp là phép thử mạnh nhất |
| Nhóm con nhạy cảm (khăn trùm đầu) | Chỉ báo cáo **tổng hợp**; không suy đoán tôn giáo / dân tộc; không lưu ảnh mặt ra ngoài `data/` | Luật 91/2025, NĐ 356/2025: tránh tạo dữ liệu nhạy cảm mới |
| Báo động giả / giờ | Video công nhân **đội đủ mũ** (Pexels, ghép ≥ 30 phút) | Không quay được 30 phút không vi phạm ở nhà |
| Issue cải tiến | Tạo trên web GitHub (chưa cài `gh`); mình soạn sẵn nội dung | |

### 4.1 Bộ test biến đổi (`src/safesight/robustness.py`)
- [x] 5 điều kiện × 3 mức, áp lên SH17-test (seed cố định; `robustness.py`):
  1. **Thiếu sáng**: gamma 1,8 / 2,5 / 3,5 + giảm sáng
  2. **Nhiễu cảm biến**: Gauss σ 10 / 20 / 35 (kèm nhiễu muối tiêu nhẹ ở mức nặng)
  3. **Mờ chuyển động**: kernel 7 / 15 / 25 px, hướng ngẫu nhiên theo seed
  4. **Nén JPEG + độ phân giải thấp**: chất lượng 30 / 15 / 8; thu nhỏ 1/2 / 1/3 / 1/4 rồi phóng lại
  5. **Đổi thiết bị / miền camera**: (a) Construction-PPE val so với SH17-test (hai nguồn camera khác nhau, đã có); (b) bộ nhỏ ảnh webcam vs điện thoại tự chụp (tùy chọn, xem 4.6)
- [x] Bảng: điều kiện × mức → mAP50 [CI], Δ ghép cặp so với gốc [CI], sensitivity / specificity "thiếu mũ" [CI]; **tiêu chí KPI: suy giảm mAP ≤ 15%**
  - Đạt KPI chỉ ở thiếu sáng nhẹ / vừa, nhiễu nhẹ, mờ nhẹ. **Độ phân giải thấp + nén là lỗi lớn nhất** (480 px / JPEG 30 đã −26,5%; 240 px / JPEG 8 −98%)
  - Thêm chỉ số cấp hệ thống **tìm thấy người**: 0,883 → 0,003 (độ phân giải thấp nặng), 0,40 (nhiễu nặng) → **im lặng thất bại**; giao thức theo đầu (vị trí từ nhãn) không thấy lỗi này
- [x] Hình: đường suy giảm theo mức độ cho từng điều kiện; 1 ảnh minh họa mỗi điều kiện (đã làm mờ mặt)

### 4.2 Nhóm con / thiên lệch (`src/safesight/subgroups.py`)
- [x] **Theo kích thước đầu** (nhỏ < 24 px / vừa / lớn ≥ 64 px): sensitivity, specificity, CI
- [x] **Theo màu mũ** (đầu có mũ): sáng / tối theo độ sáng trung bình vùng mũ – kiểm lỗi demo A3 (mũ đen bị bỏ sót)
- [x] **Theo loại che đầu** (đầu không mũ): đầu trần / mũ thường (lưỡi trai, len…) / khăn trùm đầu / khác
  - Nhãn: mình tạo **ảnh lưới** các đầu cắt từ SH17-test (đã làm mờ mặt) và gán nhóm; bạn kiểm tra lại ngẫu nhiên 10%
  - Chỉ số chính: **tỷ lệ báo nhầm "có mũ"** (= bỏ sót vi phạm) trong từng nhóm; so detector một mình với head-check
- [x] Kết luận: cấu hình A5 dồn rủi ro lên **người ở xa** (đầu < 24 px: sensitivity 0,858 so với 0,972 của detector) và **người đội mũ thường** (bỏ sót 15,6% so với 8,5%); khăn trùm đầu 0 ca bỏ sót; mũ tối 0,885 so với sáng 0,974 (CI chồng lấn); 12/259 đầu "không mũ" thật ra đội mũ bảo hộ (lỗi nhãn)
  - [ ] Bạn kiểm tra 26 nhãn trong `runs/eval/a6-subgroups/spotcheck.csv`

### 4.3 Báo động giả & ổn định
- [x] 15 video Pexels (257 MB, tải bằng `curl` từ link tải công khai; trình duyệt tích hợp bị Cloudflare chặn) → 13 clip người đội mũ, **chỉ 137 giây** (clip Pexels dài 6–17 giây, không đủ 30 phút) → `false_alarms.py`, CI Poisson
  - **Báo nhầm thiếu mũ 315 / giờ [163; 551], thiếu áo 571 / giờ – vượt KPI ≤ 2 / giờ rất xa**; nguyên nhân chính: người ở rất xa (đầu ~15 px) và mũ tối nhìn từ sau (khớp 4.2)
  - Sửa: không kiểm tra PPE khi người < 80 px (thang 640, suy từ 4.2, không dò trên bộ video này) → thiếu mũ 184 / giờ [74; 379], thiếu áo 381 / giờ; đổi lại bỏ 4,7% vi phạm SH17 ở rất xa (vùng cấm vẫn áp dụng)
  - [ ] Còn lại: cảnh quay cận / bán thân (áo bị che), mũ tối từ phía sau → issue; cần video camera cố định dài để đo đúng KPI
- [x] Chạy liên tục 30 phút (video lặp), ghi RAM / CPU mỗi 10 giây → `docs/experiments/img/a6-soak.png`: 52.523 khung, 29 FPS TB (thấp nhất 17), không sập, 0 cảnh báo
  - **Phát hiện RAM tăng ~5 MB / phút** (1.270 → 1.415 MB): cache ảnh chữ (A5) lưu float32, tối đa 2.048 mục, nhãn mới liên tục vì số track tăng → hàng trăm MB. Sửa: uint8 + 512 mục (≤ 64 MB, vẽ vẫn ~11 ms)
  - [x] Chạy lại 30 phút sau khi sửa: RAM trôi **+5,2 → +0,6 MB / phút** (phẳng sau ~10 phút), FPS TB 29,3 → 32,9
- [x] `sources.py`: đọc camera có **tự kết nối lại** (giãn cách 1 → 2 → 4 … giây), báo "mất tín hiệu" trên khung hình
- [x] Test tự động cho lỗi: camera mất giữa chừng, khung hỏng (None / sai kích thước), thiếu file mô hình, ổ đĩa đầy khi ghi sự kiện, `events.db` bị khóa → **không sập, báo lỗi rõ**
- [x] **Giám sát chất lượng khung hình** (`quality.py`, sửa lỗi im lặng thất bại ở 4.1): ngưỡng chọn trên 779 ảnh val sạch; cờ nhầm 4% trên test sạch; bắt 99–100% khung độ phân giải thấp, 100% nhiễu vừa / nặng, 90% thiếu sáng / mờ nặng; hiện dải "CHÚ Ý: chất lượng hình ảnh thấp – không đảm bảo phát hiện"

### 4.4 Sửa nhanh từ A5 (nhỏ, làm luôn)
- [x] Hiển thị **độ tin cậy đã hiệu chỉnh** (detector T = 0,40, head-check T = 1,21; `Detection.source` ghi nguồn hộp) trên video, dòng cảnh báo và nhật ký; ngưỡng nội bộ giữ điểm thô. Giới hạn: ở vùng thấp hiển thị thấp hơn thực tế (thô 0,35 → 0,18) → nhiều nhãn "cần người xem" hơn
- [x] `thresholds.py --criterion ci`: cận dưới CI 95% của sensitivity ≥ 0,95 trên val → chọn head-check 0,70 (test: bỏ sót 47 → 25, báo nhầm 8 → 20). **Chưa đổi mặc định**: báo nhầm đang là vấn đề lớn nhất (4.3); quyết định ở A7 cùng v0.3

### 4.5 Thử nghiệm người dùng (3 – 5 người, vai cán bộ an toàn)
- [x] Bộ tài liệu `docs/user-test/`: kịch bản điều phối (README), **phiếu đồng ý** (consent), 5 nhiệm vụ + phiếu ghi chép (tasks), **SUS** 10 câu + mức tin tưởng (sus)
- [x] Dữ liệu demo (`user_test seed`): 10 cảnh báo từ video Pexels đã kiểm tra – 7 vi phạm thật (thiếu áo, đầu trần, vùng cấm) + **3 báo nhầm thật** của hệ thống (người ở xa, mũ tối từ phía sau, áo bị che); đáp án `answer_key.csv`; `reset` trước mỗi buổi
  - **Phát hiện khi chuẩn bị:** làm mờ cả đầu che luôn mũ → cán bộ không xác minh được cảnh báo "thiếu mũ" từ ảnh. Sửa `privacy_boxes`: chỉ che mặt, chừa vỏ mũ (25% trên vùng đầu ước lượng, 40% trên hộp đầu)
- [ ] Nhiệm vụ: duyệt 10 cảnh báo (có 3 cảnh báo sai cài sẵn) · tìm vi phạm nghiêm trọng gần nhất · đọc tỷ lệ bác bỏ · đổi lọc trạng thái · giải thích "tin cậy 0,6" nghĩa là gì
- [ ] Đo: thời gian duyệt / cảnh báo, số quyết định sai (xác nhận cảnh báo sai / bác bỏ cảnh báo đúng), SUS, mức tin tưởng; ghi nguyên văn góp ý
- [x] `src/safesight/user_test.py`: `collect` lưu quyết định + thời điểm duyệt, `report` → quyết định sai, thời gian duyệt trung vị, SUS, tin tưởng (đã chạy thử trọn một buổi)
- [ ] Bạn tổ chức buổi test (15 – 20 phút / người, online qua chia sẻ màn hình hoặc trực tiếp)

### 4.6 (Tùy chọn) Đổi thiết bị thật
- [ ] 20 ảnh webcam + 20 ảnh điện thoại, cùng cảnh, có / không che đầu, chỉ người tự nguyện (bạn); gán nhãn đầu bằng công cụ nhỏ → so sánh sensitivity giữa 2 thiết bị (n nhỏ, chỉ mang tính minh họa)

### 4.7 Bài nộp A6 (09/01)
- [x] `docs/robustness.md`: 5 điều kiện (4.1) · nhóm con / thiên lệch (4.2) · báo động giả & ổn định (4.3) · giới hạn
  - [ ] Bổ sung user test (4.5) và kết quả kiểm tra 10% nhãn loại che đầu
- [ ] **Danh sách issue cải tiến** đã tạo trên GitHub (mỗi phát hiện quan trọng → 1 issue có nhãn `robustness` / `bias` / `ux` / `stability`, gán bạn), liệt kê trong `docs/robustness.md`
  - [x] 9 issue đã tạo trên GitHub: #46–#54 (nhãn mới `robustness`, `bias`, `false-alarm`, `stability`), liệt kê trong `docs/robustness.md` mục 7
- [ ] PR có self-review + CI xanh; nộp link `docs/robustness.md`, link PR, link danh sách issue

### Lịch

| Ngày | Việc | Ai |
|---|---|---|
| 22 – 23/12 | 4.1 `robustness.py` + chạy bảng suy giảm (~30 phút GPU) | Mình code, bạn chạy |
| 24 – 25/12 | 4.2 nhóm con: ảnh lưới, gán nhóm, phân tích | Mình làm, bạn kiểm 10% |
| 26/12 | **Nộp A4** (nếu chưa) · 4.4 sửa nhanh | |
| 27 – 29/12 | 4.3 `sources.py` + test lỗi · tải video Pexels đội mũ · chạy 30 phút | Mình code, bạn tải / chạy |
| 30/12 – 02/01 | **Nộp A5 (02/01)** · 4.5 soạn bộ user test, tạo nhật ký demo | Mình soạn |
| 03 – 06/01 | 4.5 tổ chức 3 – 5 buổi test · tổng hợp | **Bạn** tổ chức, mình tổng hợp |
| 06 – 07/01 | `docs/robustness.md`, tạo issue trên GitHub | Mình viết, bạn tạo issue |
| 08/01 | PR, merge · dự phòng | |
| 09/01 | **Nộp A6** | |

**Xong khi:** biết suy giảm của 5 điều kiện có CI, biết nhóm nào bị bảo vệ kém hơn và vì sao, có số báo động giả / giờ thật, có SUS từ ≥ 3 người, và mỗi phát hiện quan trọng có một issue trên GitHub.

---

## Phase 5 · v0.3, đóng gói v1.0 & Demo Day (24/12 – 24/01) → A7, dry-run

**Mục tiêu:**
- Sửa các lỗi lớn nhất A6 tìm ra (issue P1), có số liệu trước / sau.
- Phát hành **v1.0** mà người ngoài cài được trong ≤ 15 phút.
- Nộp đủ A7 và chuẩn bị dry-run.

**Nhánh:** `feat/p5-v03` (mô hình) → `feat/p5-release` (đóng gói, tài liệu) → mỗi nhánh một PR.

**Chiến lược:** làm v0.3 **trước**, trong lúc chờ user test (03–06/01). A7 chấm "model card trung thực" và "write-up đủ kết quả + CI", nên các số đo của v0.3 phải xong trước khoảng 12/01.

### 5.0 Mô hình v0.3 – đóng các issue P1 (24/12 – 08/01)
- [x] **#47 – độ bền:** `data/make_aug.py` tạo bản sao đã biến đổi của khoảng 50% ảnh train.
  - Mỗi ảnh nhận **một** biến đổi ngẫu nhiên, mức **liên tục** rộng hơn bộ test: độ phân giải thấp + JPEG, nhiễu, mờ, thiếu sáng.
  - Seed khác với bộ test A6.
  - Huấn luyện v0.3-s từ v0.2-s; chọn mô hình trên val **sạch** để không đánh đổi ảnh tốt.
- [x] **#48 – mũ thường:** khai thác **mẫu âm khó**.
  - Lấy các đầu `no_helmet` của SH17-train mà head-check hiện tại cho xác suất có mũ cao.
  - Mình xem ảnh lưới để loại các ca là mũ bảo hộ thật (lỗi nhãn), rồi đưa phần còn lại vào lớp `no_helmet`.
  - Huấn luyện head-check v2.
- [x] **Đo lại bằng đúng công cụ A6:** (`docs/experiments/p5-v03.md`)
  - `robustness.py`, `subgroups.py analyse`, `false_alarms.py`, `metrics.py`;
  - so **ghép cặp** v0.3 với v0.2 trên cùng ảnh.
  - Bộ test biến đổi dùng **cùng họ** biến đổi với dữ liệu huấn luyện, nên thêm 1 điều kiện **chưa thấy khi huấn luyện** (sương mù / giảm tương phản) để kiểm tra tổng quát hóa.
- [x] **#53 – chọn ngưỡng cuối:** 0,70 (duy nhất đạt sensitivity ≥ 0,95 trên val); chạy `thresholds.py` cho v0.3 với cả hai tiêu chí, chọn theo báo nhầm đo trên video, ghi lý do.
- [x] **#52 – sửa nhãn SH17-test** (`docs/experiments/p5-issues.md`; cùng đợt: #51 isotonic, #49, #54 timeout camera IP, #50 dữ liệu head-check v3): sửa các đầu "không mũ" mà thật ra có mũ (đã xem ở A6), báo cáo cả số cũ và số mới.
- [ ] **Đóng ≥ 3 issue** trước Demo Day bằng PR ghi `Closes #…` (yêu cầu dry-run). Dự kiến: #47, #48, #53, có thể thêm #52.
- [x] Quyết định mô hình mặc định của v1.0: **v0.3-s + head-check v2, ngưỡng 0,70** (bỏ sót 47 → 18, mũ thường 15,6% → 2,1%; giá: mAP SH17 −0,02, mũ tối kém hơn, báo nhầm vẫn cao)

### 5.1 Hoàn thiện A6 (song song, hạn 09/01)
- [ ] Kiểm tra 26 nhãn loại che đầu (`spotcheck.csv`) → mức đồng thuận giữa 2 người gán nhãn
- [ ] 3–5 buổi user test (03–06/01) → `docs/robustness.md` mục 6 + issue `ui` → nộp A6

### 5.2 Feature freeze (10/01) & đóng gói
- [ ] Từ 10/01 chỉ sửa lỗi, không thêm tính năng
- [x] `scripts/setup.sh` (Git Bash / Linux): tạo venv, cài `requirements-ml.txt`, tải trọng số từ GitHub Release, chạy kiểm tra nhanh
- [x] Lệnh `python -m src.safesight.selfcheck`:
  - kiểm tra môi trường (Python, OpenCV có GUI, webcam, trọng số, OpenVINO),
  - chạy pipeline trên 1 video mẫu,
  - in "OK / lỗi gì / sửa thế nào"
- [ ] Trọng số v1.0 (OpenVINO INT8 + PyTorch) đính kèm GitHub Release, kèm SHA-256, không commit – công cụ `release.py pack / fetch / verify` xong, mã băm trong `configs/models.lock.json`
- [ ] (Nếu có Pi) systemd service tự chạy khi khởi động, tự khởi động lại khi lỗi

### 5.3 Tài liệu A7
- [x] `docs/model_card.md` (theo Mitchell et al., 2019) + mẫu thông báo cho người lao động `docs/notice-template.md`:
  - mục đích, người dùng,
  - **out-of-scope:** không chấm công, không xử phạt, không nhận diện danh tính,
  - dữ liệu và licence (SH17 NC-SA → chỉ phi thương mại),
  - chỉ số theo lớp, nhóm con và điều kiện, kèm CI,
  - giới hạn đã biết: báo nhầm, ảnh độ phân giải thấp, người ở xa, mũ thường, mũ tối,
  - rủi ro, cách dùng đúng / sai
- [ ] **Technical write-up PDF 4–6 trang** theo TRIPOD+AI rút gọn – bản nháp 4 trang xong (`docs/writeup/writeup.md`, dựng bằng `python docs/writeup/build.py`); còn bổ sung kết quả user test:
  - bối cảnh; dữ liệu và cách tách tập (theo nhiếp ảnh gia, không rò rỉ); mô hình và head-check;
  - phương pháp đánh giá (CI bootstrap, hiệu ghép cặp, chọn trên val); kết quả;
  - độ bền và công bằng; triển khai edge;
  - pháp lý – đạo đức (Luật 84/2015, Thông tư 25/2022, Luật 91/2025, NĐ 356/2025, Luật AI 134/2025); hạn chế
  - Viết trong `docs/writeup/` (Markdown → PDF), hình lấy từ `docs/experiments/img/`
- [x] README cho người ngoài: cài 1 lệnh, chạy demo, đọc kết quả, giới hạn; changelog v0.1 → v1.0 (`CHANGELOG.md`)

### 5.4 Video 2 phút & phát hành (15 – 22/01)
- [x] Kịch bản video 2 phút (`docs/demo/video-script.md`): vấn đề (10 giây) → demo webcam (40 giây) → dashboard và human-in-the-loop (20 giây) → số liệu có CI (30 giây) → quyền riêng tư và giới hạn (20 giây)
- [ ] **Peer review:** 1 người ngoài cài và chạy theo README, bấm giờ (mục tiêu ≤ 15 phút), ghi chỗ vướng → sửa README
- [ ] Tag `v1.0.0`, GitHub Release (changelog, trọng số, SHA-256, link video)

### 5.5 Bài nộp A7 (23/01)
- [ ] Link Release v1.0 · `docs/model_card.md` · write-up PDF · video 2 phút · biên bản peer review (thời gian cài, chỗ vướng)

### 5.6 Dry-run trước pre-jury (24/01)
- [ ] Slide PDF 10 phút (dàn ý + checklist: `docs/demo/dry-run.md`): **vấn đề → giải pháp → demo → kết quả → kế hoạch**, cộng 5 phút Q&A
- [ ] Demo live bằng webcam + **video dự phòng** quay sẵn
- [ ] Checklist dry-run: thiết bị, mạng, trọng số offline, kịch bản, video dự phòng
- [x] `docs/qa-bank.md` ≥ 15 câu hỏi (20 câu), câu trả lời có số liệu (riêng tư, báo nhầm, khăn trùm đầu, khoảng cách miền, chi phí, vì sao không dùng cloud, vì sao head-check…)
- [ ] **≥ 3 issue cải thiện đã đóng** (mục 5.0) · quay video buổi dry-run

### Lịch

| Ngày | Việc | Ai |
|---|---|---|
| 24 – 26/12 | 5.0: `make_aug.py`, khai thác mẫu âm khó, xem ảnh lưới | Mình |
| 27 – 29/12 | Huấn luyện v0.3-s (khoảng 2 giờ) và head-check v2 (khoảng 10 phút) | Bạn chạy |
| 30/12 – 02/01 | Đo lại bằng bộ A6, so ghép cặp, chọn ngưỡng (#53), sửa nhãn (#52) | Mình; bạn chạy các lệnh dài |
| 03 – 06/01 | **User test** · PR v0.3 (`Closes #47 #48 #53`) | **Bạn** tổ chức |
| 07 – 09/01 | Hoàn thiện A6 · **nộp A6** | |
| 10 – 14/01 | Feature freeze · đóng gói, `selfcheck`, model card | Mình |
| 15 – 19/01 | Write-up PDF · kịch bản và quay video 2 phút | Mình viết, **bạn quay** |
| 20 – 22/01 | Peer review cài đặt · Release v1.0 · slide, Q&A bank | Bạn mời người review |
| 23/01 | **Nộp A7** | |
| 24/01 | **Dry-run** | Bạn |

**Xong khi:**
- v1.0 có trên GitHub Release, và người ngoài cài chạy được trong ≤ 15 phút;
- model card và write-up dùng số liệu v1.0 kèm CI, nói thật về giới hạn;
- ≥ 3 issue P1 đã đóng, mỗi issue có số liệu trước / sau.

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
