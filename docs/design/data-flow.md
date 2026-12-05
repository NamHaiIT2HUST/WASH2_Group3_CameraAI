# Sơ đồ hệ thống EndoLens Edge

GitHub tự hiển thị sơ đồ Mermaid. Trong VS Code: mở file → `Ctrl + Shift + V`.

## 1. Luồng dữ liệu trong phòng nội soi (thời gian thực)

Vùng màu đỏ là nơi có **dữ liệu cá nhân nhạy cảm** (video có thể in tên, mã bệnh nhân). Toàn bộ nằm **trong thiết bị**, không có kết nối ra Internet.

```mermaid
flowchart LR
    subgraph ROOM["Phòng nội soi"]
        SCOPE["Máy nội soi<br/>(cổng HDMI/SDI)"]
        subgraph BOX["Hộp EndoLens Edge – Pi 5 + Hailo-8L (offline)"]
            CAP["Card thu HDMI<br/>khung 1080p"]:::pii
            FOV["Cắt vùng ống soi<br/>bỏ chữ in đè"]:::pii
            PRE["Tiền xử lý<br/>resize 640, chuẩn hóa"]
            NET["YOLO-seg INT8<br/>trên Hailo-8L"]
            CAL["Hiệu chỉnh độ tin cậy<br/>+ conformal"]
            TRK["Tracking ByteTrack<br/>quy tắc N/M khung"]
            UI["Lớp phủ: khung polyp<br/>vùng vàng = không chắc"]
            LOG["Nhật ký sự kiện<br/>(không lưu ảnh)"]
        end
        MON["Màn hình bác sĩ"]
        DOC(("Bác sĩ<br/>xác nhận / bác bỏ"))
    end
    SCOPE --> CAP --> FOV --> PRE --> NET --> CAL --> TRK --> UI --> MON --> DOC
    DOC -- "phản hồi HITL" --> LOG
    TRK --> LOG
    classDef pii fill:#ffd6d6,stroke:#d1242f,color:#000
```

## 2. Pipeline dữ liệu & huấn luyện (ngoài phòng nội soi)

```mermaid
flowchart TB
    subgraph RAW["data/raw – chỉ trên máy cá nhân, ổ mã hóa"]
        K["Kvasir-SEG"]
        G["PolypGen"]
        D["PolypDB<br/>(có dữ liệu Việt Nam)"]
        R["REAL-Colon video"]
    end
    ANON["src/anonymize.py<br/>DICOM Annex E · chữ in đè · EXIF"]
    DEDUP["Loại ảnh trùng giữa các bộ<br/>(so hash)"]
    SPLIT["Chia train/val/test cố định"]
    TRAIN["Huấn luyện YOLO-seg<br/>GPU cục bộ"]
    EVAL["Đánh giá: Dice, mAP, ECE<br/>theo bộ / trung tâm / ánh sáng"]
    EXP["Xuất ONNX → HEF INT8"]
    BENCH["Benchmark trên Pi 5:<br/>p95, FPS, ECE sau INT8"]
    K & G & D & R --> ANON --> DEDUP --> SPLIT --> TRAIN --> EVAL --> EXP --> BENCH
    EVAL -. "kết quả kém trên tập VN" .-> TRAIN
```

## 3. Hành trình người dùng trong một ca nội soi

```mermaid
sequenceDiagram
    actor BS as Bác sĩ nội soi
    participant H as Hộp EndoLens
    participant M as Màn hình
    BS->>H: Bật thiết bị (cắm nguồn + HDMI)
    H->>M: "Sẵn sàng – Chỉ hỗ trợ, không chẩn đoán"
    loop Mỗi khung hình (~66 ms)
        H->>H: Cắt vùng ống soi, suy luận, tracking
        alt Polyp ổn định ≥ N/M khung
            H->>M: Khung xanh quanh polyp + tiếng bíp nhẹ
        else Mô hình không chắc
            H->>M: Vùng tô vàng "Soi kỹ vùng này"
        end
    end
    BS->>H: Xác nhận / bác bỏ cảnh báo (bàn đạp hoặc phím)
    H->>H: Ghi nhật ký sự kiện (không lưu ảnh)
    BS->>H: Kết thúc ca → xuất tóm tắt (số cảnh báo, số xác nhận)
```
