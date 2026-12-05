# Kiến trúc hệ thống – EndoLens Edge

> Phiên bản 1.0 · 05/12/2026 · **Chỉ phục vụ nghiên cứu/giáo dục – KHÔNG dùng để chẩn đoán.**
> Sơ đồ Mermaid hiển thị trực tiếp trên GitHub; trong VS Code mở file rồi nhấn `Ctrl + Shift + V`.

## 1. Nguyên tắc thiết kế

| # | Nguyên tắc | Hệ quả trong kiến trúc |
|---|---|---|
| P1 | **An toàn trước hết – AI không được che hay làm chậm hình ảnh bác sĩ đang xem** | Bộ chia HDMI đưa tín hiệu gốc thẳng tới màn hình chính; EndoLens chỉ hiển thị lớp phủ trên **màn hình phụ**. Hộp AI hỏng thì ca nội soi vẫn tiếp tục bình thường |
| P2 | **Riêng tư từ thiết kế** | Xử lý hoàn toàn trên thiết bị, không có kết nối Internet khi vận hành; không lưu ảnh/video; xóa chữ in đè ngay sau khi thu khung hình |
| P3 | **Con người quyết định (HITL)** | Bác sĩ xác nhận/bác bỏ từng cảnh báo; hệ thống không đưa ra kết luận chẩn đoán |
| P4 | **Minh bạch độ tin cậy** | Hiệu chỉnh độ tin cậy + conformal: vùng không chắc chắn được tô vàng thay vì giấu đi |
| P5 | **Chạy được khi chưa có phần cứng** | Cùng một mã nguồn chạy trên Pi 5 + Hailo-8L (cấu hình mục tiêu) hoặc CPU laptop (cấu hình phát triển/demo) |

## 2. Cấu hình triển khai

| | **Cấu hình mục tiêu** | **Cấu hình phát triển / demo** |
|---|---|---|
| Tính toán | Raspberry Pi 5 8 GB + AI HAT+ (Hailo-8L, 13 TOPS) | Laptop (CPU giới hạn 4 luồng; GPU chỉ để huấn luyện) |
| Định dạng mô hình | HEF INT8 (Hailo) | ONNX FP32 và INT8 (ONNX Runtime) |
| Nguồn video | Máy nội soi → bộ chia HDMI → card thu USB | File video REAL-Colon (phát lại) hoặc card thu USB |
| Đo tốc độ | Đo thật trên Pi 5 | Đo thật trên CPU laptop 4 luồng; số Hailo ghi rõ là **ước tính** (Hailo Dataflow Compiler) |

## 3. Sơ đồ phần cứng

```mermaid
flowchart LR
    TOWER["Máy nội soi<br/>(cổng HDMI/SDI)"] --> SPLIT["Bộ chia HDMI 1→2"]
    SPLIT -- "tín hiệu gốc, không qua AI" --> MAIN["Màn hình chính<br/>của bác sĩ"]
    SPLIT --> CAP["Card thu HDMI→USB 3.0<br/>(UVC, 1080p)"]
    subgraph BOX["Hộp EndoLens Edge (offline)"]
        CAP --> PI["Raspberry Pi 5 8 GB"]
        PI <--> HAT["AI HAT+<br/>Hailo-8L (PCIe)"]
        PI --- SD["microSD 64 GB<br/>(mã hóa phân vùng log)"]
        PSU["Nguồn USB-C 27 W"] --> PI
        FAN["Tản nhiệt chủ động"] --- PI
    end
    PI -- "micro-HDMI" --> AUX["Màn hình phụ<br/>lớp phủ AI"]
    PEDAL["Bàn đạp / bàn phím USB<br/>xác nhận – bác bỏ"] --> PI
```

## 4. Luồng dữ liệu thời gian thực & điểm dữ liệu nhạy cảm

Ô màu đỏ là nơi **có dữ liệu cá nhân nhạy cảm** (khung hình còn chữ in đè: tên, mã bệnh nhân, ngày giờ). Ô màu cam là dữ liệu **đã giảm rủi ro nhưng vẫn là dữ liệu sức khỏe**. Mã `S1`–`S8` tham chiếu bảng ở mục 6.

```mermaid
flowchart LR
    IN["S1 · Khung hình HDMI<br/>1080p, có chữ in đè"]:::pii
    CAPT["S2 · Bộ đệm card thu<br/>(RAM)"]:::pii
    FOV["Cắt vùng ống soi<br/>tô đen viền có chữ<br/>src/anonymize.py"]
    CLEAN["S3 · Khung đã xóa chữ<br/>(RAM)"]:::health
    PRE["Tiền xử lý<br/>resize 640, chuẩn hóa"]
    NET["YOLO-seg INT8<br/>Hailo-8L / ONNX"]
    CAL["Hiệu chỉnh nhiệt độ<br/>+ conformal"]
    TRK["Tracking ByteTrack<br/>quy tắc N/M khung"]
    OVL["Lớp phủ: khung xanh = polyp<br/>vùng vàng = không chắc"]
    AUX["S4 · Màn hình phụ"]:::health
    HITL["Bác sĩ xác nhận / bác bỏ"]
    LOG["S5 · Nhật ký sự kiện<br/>thời điểm, độ tin cậy, phản hồi<br/>KHÔNG có ảnh"]
    IN --> CAPT --> FOV --> CLEAN --> PRE --> NET --> CAL --> TRK --> OVL --> AUX --> HITL --> LOG
    TRK --> LOG
    classDef pii fill:#ffd6d6,stroke:#d1242f,color:#000
    classDef health fill:#ffe8cc,stroke:#bc4c00,color:#000
```

**Ngân sách độ trễ (mục tiêu p95 ≤ 200 ms, ≥ 15 FPS):**

| Bước | Mục tiêu (ms) | Ghi chú |
|---|---|---|
| Thu khung (card UVC) | ≤ 20 | 1080p MJPEG → giải mã |
| Cắt vùng ống soi + tiền xử lý | ≤ 15 | OpenCV, tính lại mask FOV mỗi 30 khung |
| Suy luận YOLO-seg | ≤ 60 | Hailo-8L INT8; trên CPU laptop dùng bản nano |
| Hiệu chỉnh + conformal + tracking | ≤ 10 | Numpy, ByteTrack |
| Vẽ lớp phủ + hiển thị | ≤ 15 | |
| **Tổng** | **≤ 120 (p50)** | Dư địa tới 200 ms cho p95 |

## 5. Luồng dữ liệu ngoại tuyến (huấn luyện, gán nhãn, đánh giá)

```mermaid
flowchart TB
    DL["Tải dataset từ trang gốc<br/>Kvasir-SEG · PolypGen · PolypDB · REAL-Colon"]
    RAW["S6 · data/raw/<br/>laptop, BitLocker"]:::health
    ANON["src/anonymize.py<br/>DICOM Annex E · chữ in đè · EXIF<br/>+ anonymize_log.csv"]
    AN["data/anon/"]
    DEDUP["Loại ảnh trùng giữa các bộ (hash)"]
    LBL["Gán nhãn cục bộ (labelme)<br/>theo labeling_guide.md"]
    LJ["S7 · Nhãn polygon JSON<br/>(có đường dẫn ảnh, không có thông tin bệnh nhân)"]
    YOLO["Export YOLO-seg + đo IoU đồng thuận"]
    SPLIT["Chia train/val/test cố định"]
    TRAIN["Huấn luyện YOLO-seg (GPU laptop)"]
    EVAL["Dice · mAP · ECE theo bộ / trung tâm / chế độ ánh sáng"]
    EXP["ONNX → INT8 (ONNX Runtime / Hailo DFC)"]
    W["S8 · Trọng số mô hình<br/>không phân phối (dữ liệu phi thương mại)"]
    DL --> RAW --> ANON --> AN --> DEDUP --> LBL --> LJ --> YOLO --> SPLIT --> TRAIN --> EVAL --> EXP --> W
    classDef health fill:#ffe8cc,stroke:#bc4c00,color:#000
```

## 6. Bảng điểm dữ liệu nhạy cảm & biện pháp kiểm soát

| Mã | Vị trí | Dữ liệu | Rủi ro | Biện pháp | Kiểm chứng |
|---|---|---|---|---|---|
| **S1** | Cáp HDMI từ máy nội soi | Khung hình gốc có tên, mã bệnh nhân, ngày giờ in đè | Lộ danh tính nếu bị ghi lại | Không ghi; chỉ đi qua bộ chia và card thu trong phòng | Kiểm tra mã nguồn: không có lệnh ghi video |
| **S2** | Bộ đệm card thu (RAM Pi) | Như S1 | Bị trích xuất nếu thiết bị bị xâm nhập | Không có mạng khi vận hành; bộ đệm ghi đè liên tục; tắt máy là mất | Cấu hình hệ điều hành: tắt Wi-Fi/Bluetooth/SSH khi vận hành |
| **S3** | Khung sau khi xóa chữ (RAM) | Hình ảnh nội tạng – dữ liệu sức khỏe, không còn chữ định danh | Thấp | Chỉ tồn tại trong RAM, không lưu | `tests/test_anonymize.py`: chữ ngoài vùng ống soi bị xóa 100% |
| **S4** | Màn hình phụ | Khung + lớp phủ AI | Người không phận sự nhìn thấy | Đặt trong phòng nội soi như màn hình chính | – |
| **S5** | Nhật ký sự kiện (microSD) | Thời điểm, độ tin cậy, phản hồi của bác sĩ; **không ảnh, không ID bệnh nhân** | Thấp | Phân vùng mã hóa; xuất log qua USB khi cần, không qua mạng | Test: log không chứa trường ảnh/ID |
| **S6** | `data/raw/` trên laptop | Dataset công khai (đã ẩn danh bởi tác giả) | Vi phạm licence nếu phân phối lại | BitLocker, `.gitignore`, không lên đám mây công khai; xóa trước 02/03/2027 | `git status` sạch trước mỗi commit; [data_policy.md](data_policy.md) |
| **S7** | Nhãn polygon/YOLO | Toạ độ polygon + tên file ảnh | Rất thấp (không chứa ảnh) | Chỉ commit file nhãn, **không commit ảnh** | Kiểm tra PR |
| **S8** | Trọng số mô hình | Mô hình học từ dữ liệu phi thương mại | Vi phạm licence nếu phát hành | Không đưa lên repo/công khai; xóa sau 30/06/2027 | [data_policy.md](data_policy.md) |

## 7. Thành phần phần mềm

| Module | File (dự kiến) | Vào → Ra | Trạng thái |
|---|---|---|---|
| Ẩn danh | `src/anonymize.py` | DICOM/JPG/PNG/khung → đã ẩn danh | ✅ Có test + CI |
| Chuyển nhãn & đồng thuận | `src/labels.py` | labelme JSON → YOLO-seg; IoU giữa người gán | A2 |
| Huấn luyện | `src/train.py` | Ảnh + nhãn YOLO → trọng số | A3 |
| Đánh giá | `src/evaluate.py` | Trọng số + tập test → Dice, mAP, ECE | A3, A5 |
| Suy luận thời gian thực | `src/stream.py` | Video/card thu → khung + kết quả | A4 |
| Tracking & cảnh báo | `src/alarm.py` | Kết quả từng khung → cảnh báo ổn định | A4 |
| Hiệu chỉnh & conformal | `src/calibration.py` | Logit → xác suất đã hiệu chỉnh, vùng không chắc | A5 |
| Benchmark | `src/benchmark.py` | Mô hình → p50/p95, FPS | A5 |

## 8. Xử lý lỗi (fail-safe)

| Tình huống | Hành vi |
|---|---|
| Mất tín hiệu HDMI / card thu | Màn hình chính **không bị ảnh hưởng** (bộ chia); màn hình phụ hiện "Mất tín hiệu", tự kết nối lại |
| Khung hỏng / quá tối / mờ | Bỏ qua khung, không cảnh báo; quá 2 giây liên tục thì hiện "Chất lượng hình ảnh thấp" |
| Mô hình lỗi hoặc quá chậm (> 200 ms) | Hiện "AI tạm dừng"; ghi log; không bao giờ chặn hình gốc |
| Quá nhiệt (> 80 °C) | Giảm tốc độ khung xử lý, cảnh báo trên màn hình phụ |

## 9. BOM (danh sách linh kiện)

Giá tra cứu ngày **05/12/2026** tại cửa hàng Việt Nam, đã gồm VAT trừ khi ghi chú. Giá Raspberry Pi 5 đã tăng mạnh trong 2025–2026 do thiếu RAM. Cột **Lab** do nhóm điền sau khi hỏi phòng lab: **ưu tiên mượn thiết bị lab trước, chỉ mua phần lab không có.**

| # | Linh kiện | Thông số | SL | Đơn giá (VND) | Nguồn | Lab có sẵn? | Bắt buộc? |
|---|---|---|---|---|---|---|---|
| 1 | Raspberry Pi 5 8 GB | Cortex-A76 4 nhân 2,4 GHz, PCIe 2.0 | 1 | 5.508.000 | [hshop.vn](https://hshop.vn/may-tinh-raspberry-pi-5-made-in-uk) | ☐ | Có (bản 4 GB: 3.780.000) |
| 2 | Raspberry Pi AI HAT+ 13 TOPS | Hailo-8L, PCIe Gen3 | 1 | 2.592.000 | [hshop.vn](https://hshop.vn/raspberry-pi-ai-kit-m-2-hat-with-13-tops-hailo-8l-ai-acceleration-module) · [Cytron VN](https://www.cytrontech.vn/p-raspberry-pi-ai-hat-plus) | ☐ | Có |
| 3 | Nguồn chính hãng Raspberry Pi 27 W | USB-C 5,1 V 5 A | 1 | 405.000 ⚠ | [hshop.vn](https://hshop.vn/nguon-chinh-hang-official-raspberry-pi-5-power-supply-5vdc-5a-27w-usb-c) | ☐ | Có (nguồn yếu làm Pi giảm xung) |
| 4 | Tản nhiệt chủ động chính hãng | Active Cooler | 1 | 230.000 | [raspberrypi.vn](https://raspberrypi.vn/san-pham/quat-va-tan-nhiet-active-cooler-raspberry-pi-5) | ☐ | Có (chạy AI liên tục rất nóng) |
| 5 | Thẻ nhớ SanDisk Extreme 64 GB | microSDXC A2/U3/V30 | 1 | 719.000 | [Phong Vũ](https://phongvu.vn/the-nho-microsdxc-sandisk-64g-extreme-170-80mb-s-v30-u3-c10-a2-uhs-i-sdsqxah-064g-gn6mn--s251208406) | ☐ | Có |
| 6 | Vỏ kim loại Waveshare (D) cho Pi 5 | Có chỗ cho HAT | 1 | 216.000 | [hshop.vn](https://hshop.vn/vo-bao-ve-kim-loai-waveshare-industrial-grade-metal-case-d-for-raspberry-pi-5) | ☐ | Nên có |
| 7 | Card thu HDMI → USB 3.0 | UVC, 1080p | 1 | 850.000 | [Vi tính Tấn Hưng](https://vitinhtanhung.com/san-pham/video-capture-card-hdmi-to-usb-a-3-0-veggieg-v-hz20-thiet-bi-livestream-ghi-hinh-full-hd-1080p/) | ☐ | Có |
| 8 | Bộ chia HDMI 1 ra 2 Ugreen 40201 | Full HD | 1 | 590.000 | [Phong Vũ](https://phongvu.vn/bo-chia-hub-multi-hdmi-1-ra-2-ugreen-ug-40201--s210402203) | ☐ | **Có** – điều kiện an toàn P1 |
| 9 | Cáp micro-HDMI → HDMI 1,5 m | 1080p | 1 | 81.000 | [hshop.vn](https://hshop.vn/cap-chuyen-micro-hdmi-to-hdmi-cable-1-5m) | ☐ | Có |
| 10 | Màn hình phụ 7" HDMI Waveshare (H) | 1024×600, cảm ứng | 1 | 1.620.000 | [hshop.vn](https://hshop.vn/products/man-hinh-7-inch-hdmi-lcd-h-cam-ung-dien-dung-waveshare-co-vo-bao-ve) | ☐ | Không – dùng màn hình HDMI bất kỳ của lab |

⚠ Giá lấy từ kết quả tìm kiếm, chưa mở được trang sản phẩm để xác nhận.

**Tổng chi phí theo phương án:**

| Phương án | Gồm | Tổng (VND) | Dùng cho |
|---|---|---|---|
| **0 – Laptop** | Laptop có sẵn, phát lại video REAL-Colon | **0** | Phát triển, đo tốc độ trên CPU 4 luồng, ước tính Hailo bằng trình giả lập |
| **1 – Thử thu HDMI** | #7 + #8 + laptop | **1.440.000** | Thử luồng thu HDMI thật từ một nguồn video bất kỳ |
| **2 – Bộ đầy đủ (Pi 5 8 GB)** | #1–#9 | **11.191.000** | Cấu hình mục tiêu, đo độ trễ thật trên Pi 5 + Hailo-8L |
| 2b – Bộ đầy đủ (Pi 5 4 GB) | #1 bản 4 GB + #2–#9 | 9.463.000 | Như trên, đủ RAM cho mô hình nano |

**Lưu ý khi mua:**
- Kiểm tra card thu có đúng USB 3.0 và 1080p60 bằng `v4l2-ctl --list-formats-ext` trên Pi. Tránh card chỉ có USB 2.0 dù quảng cáo 1080p60.
- Vỏ phải đủ cao cho tản nhiệt chủ động + AI HAT+ (chân cắm 16 mm).
- Giá tham khảo chính thức (raspberrypi.com): AI HAT+ 13 TOPS từ 70 USD.
