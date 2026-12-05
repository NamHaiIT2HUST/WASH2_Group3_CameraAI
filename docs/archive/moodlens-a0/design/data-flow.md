# 03 · Sơ đồ luồng dữ liệu (Mermaid)

> Render: dán từng khối vào https://mermaid.live → Actions → PNG, lưu vào `docs/design/screenshots/`. GitHub cũng tự render khối `mermaid`.

## 1. Luồng dữ liệu khi sàng lọc (runtime)

```mermaid
flowchart LR
    subgraph DEVICE["📱 Thiết bị người dùng (trình duyệt / tablet)"]
        A[Màn hình đồng ý<br/>NĐ13 & Luật 91/2025] -->|Đồng ý| B[Camera<br/>video 60s, 30fps]
        B --> C[MediaPipe Face Landmarker<br/>478 điểm + 52 blendshape]
        C --> D[Chuỗi đặc trưng theo thời gian<br/>AU/blendshape, gaze, head pose]
        B -. khung hình thô bị hủy ngay .-> X((🗑️))
        Q[Bảng hỏi PHQ-9<br/>tiếng Việt] --> E
        D --> E[Gói dữ liệu ẩn danh<br/>chỉ số, không có ảnh]
    end

    subgraph SERVER["☁️ Máy chủ phòng khám (mã hóa TLS)"]
        E -->|HTTPS| F[Mô hình thời gian<br/>BiLSTM / Transformer]
        F --> G[Điểm nguy cơ 0–100<br/>+ AU đóng góp nhiều nhất]
        Q2[Điểm PHQ-9] --> H
        G --> H{Kết hợp<br/>AI + PHQ-9}
        E -.-> Q2
    end

    H -->|Nguy cơ thấp| I[Gợi ý tự chăm sóc<br/>+ hẹn sàng lọc lại]
    H -->|Trung bình / cao| J[👩‍⚕️ Chuyên viên xem xét<br/>& xác nhận]
    H -->|PHQ-9 câu 9 > 0| K[🚨 Cảnh báo khẩn<br/>chuyển người thật ngay]
    J --> L[(Hồ sơ: chỉ điểm số,<br/>quyết định, thời gian)]
```

## 2. Pipeline huấn luyện mô hình (offline)

```mermaid
flowchart TD
    D1[(DAIC-WOZ / E-DAIC<br/>đặc trưng OpenFace + PHQ-8)] --> P[Tiền xử lý<br/>chuẩn hóa AU, cắt cửa sổ 60s]
    D2[(D-Vlog<br/>landmark + nhãn)] --> P
    D3[(Tập nội bộ người Việt<br/>có đồng ý, ≥20 người)] --> V
    P --> S[Chia train / val / test<br/>THEO NGƯỜI, tránh rò rỉ]
    S --> M[Huấn luyện<br/>baseline SVM → BiLSTM]
    M --> V[Đánh giá<br/>K1 AUC, K2 độ nhạy, K3 công bằng]
    V -->|Đạt| X[Xuất mô hình ONNX<br/>triển khai server]
    V -->|Chưa đạt| M
```

## 3. Hành trình người dùng (sequence)

```mermaid
sequenceDiagram
    actor U as Minh (người được sàng lọc)
    participant App as Ứng dụng
    participant AI as Mô hình AI
    actor CV as Chuyên viên
    U->>App: Mở link sàng lọc
    App->>U: Giải thích mục đích, dữ liệu, quyền xóa
    U->>App: Đồng ý
    loop 60 giây
        App->>App: Trích blendshape trên máy (không lưu ảnh)
        U->>App: Trả lời PHQ-9
    end
    App->>AI: Gửi chuỗi đặc trưng + điểm PHQ-9
    AI-->>App: Điểm nguy cơ + giải thích
    App->>CV: Hiển thị ca theo mức ưu tiên
    CV->>U: Liên hệ / hẹn tư vấn (nếu cần)
```
