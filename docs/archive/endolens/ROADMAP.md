# Lộ trình phát triển – EndoLens Edge

> Hộp AI phát hiện/phân vùng polyp trên video nội soi đại tràng, chạy offline trên Raspberry Pi 5 + Hailo-8L.
> **Chỉ phục vụ nghiên cứu / giáo dục – KHÔNG dùng để chẩn đoán.**
> Bám theo lộ trình khóa **WASH 2 · DA3 Camera AI (y tế)**, Demo Day tuần 25–31/01/2027.

## Tổng quan các phase

| Phase | Thời gian | Bài nộp (hạn) | Kết quả chính |
|---|---|---|---|
| 0 · Chuyển đề tài & nền móng | 05/12 | – | Repo chuyển sang EndoLens; gói nghiên cứu A0 làm lại cho đề tài mới |
| 1 · Dữ liệu an toàn & kiến trúc | 06 – 12/12 | **A1**, **A2** (12/12) | Data card, data policy, `anonymize.py` + test + CI; kiến trúc, BOM |
| 2 · Prototype v0.1 | 13 – 19/12 | **A3** (19/12) | YOLO-seg baseline trên Kvasir-SEG, Dice/mAP trên 3 bộ kiểm tra |
| 3 · Tích hợp end-to-end | 20 – 26/12 | **A4** (26/12) | Video → mô hình → tracking → giao diện; MONAI baseline; MLflow |
| 4 · Tối ưu edge & độ tin cậy | 27/12 – 02/01 | **A5** (02/01) | ONNX/Hailo INT8; độ trễ p95; ECE trước/sau INT8; conformal |
| 5 · Độ bền & công bằng | 03 – 09/01 | **A6** (09/01) | Dữ liệu Việt Nam, 5 chế độ ánh sáng, nhiễu/mờ; báo động giả/phút |
| 6 · Đóng gói & Demo Day | 10 – 24/01 | **A7** (23/01) | Feature freeze, model card, video demo, dry-run |

## KPI nghiệm thu

| Chỉ số | Mục tiêu | Đo ở phase |
|---|---|---|
| Dice (phân vùng) – Kvasir-SEG test | ≥ 0,85, kèm khoảng tin cậy 95% (bootstrap) | 2, 4 |
| Dice – kiểm tra ngoài (PolypGen, PolypDB) | ≥ 0,70; báo cáo mức suy giảm so với nội bộ | 2, 5 |
| mAP@0.5 (phát hiện) | ≥ 0,80 | 2, 4 |
| Độ nhạy mức polyp trên video | ≥ 0,90 | 3, 5 |
| Báo động giả | ≤ 1 lần/phút video (sau tracking) | 3, 5 |
| Calibration (ECE) | ≤ 0,10, cả trước và sau INT8 | 4 |
| Độ trễ p95 / tốc độ | ≤ 200 ms/khung; ≥ 15 FPS trên Pi 5 + Hailo-8L | 4 |
| Tuân thủ dữ liệu | 100% dữ liệu mở/ẩn danh; 0 tag DICOM định danh; 0 chữ định danh trên khung hình | 1 |
| Tái lập | Người ngoài chạy demo từ README trong ≤ 15 phút | 6 |

## Phase 1 · Dữ liệu an toàn & kiến trúc (06 – 12/12)

**A1 – Data card, data policy & pipeline ẩn danh**
- [ ] `docs/dataset_card.md`: 4 dataset, licence (trích nguyên văn), trích dẫn, phân bố, rủi ro định danh, intended use
- [ ] `docs/data_policy.md`: lưu trữ, quyền truy cập, thời hạn xóa; căn cứ Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP
- [ ] `src/anonymize.py`: ẩn danh header DICOM theo PS3.15 Annex E; xóa chữ in đè trên khung hình nội soi; xóa EXIF
- [ ] `tests/test_anonymize.py` + GitHub Actions, đặt CI làm điều kiện bắt buộc để merge

**A2 – Kiến trúc & BOM**
- [ ] `docs/architecture.md`: sơ đồ Mermaid, đánh dấu chỗ có dữ liệu nhạy cảm
- [ ] BOM: Pi 5 8 GB, AI HAT+ (Hailo-8L), card thu HDMI, nguồn, màn hình

## Phase 2 · Prototype v0.1 (13 – 19/12)

- [ ] Chuyển mask sang định dạng YOLO-seg; chia train/val/test cố định, **loại ảnh trùng giữa các bộ** (PolypDB chứa một phần ảnh Kvasir)
- [ ] Huấn luyện YOLO-seg bản nano và small trên GPU cục bộ
- [ ] Bảng kết quả trên 3 bộ kiểm tra: Kvasir-SEG, PolypGen, PolypDB

## Phase 3 · Tích hợp end-to-end (20 – 26/12)

- [ ] Luồng video → mô hình → tracking (ByteTrack) → quy tắc "N/M khung" → cảnh báo
- [ ] Giao diện bác sĩ: xác nhận/bác bỏ từng cảnh báo (HITL), dòng "Chỉ nghiên cứu" luôn hiển thị
- [ ] Đo báo động giả/phút và thời gian đến lần phát hiện đầu tiên trên video REAL-Colon
- [ ] MONAI U-Net baseline để so sánh; theo dõi thí nghiệm bằng MLflow

## Phase 4 · Tối ưu edge & độ tin cậy (27/12 – 02/01)

- [ ] PyTorch → ONNX → Hailo HEF (INT8); đo độ trễ p50/p95, FPS
- [ ] Temperature scaling, biểu đồ reliability, ECE trước/sau INT8
- [ ] Conformal prediction: vùng "không chắc chắn" tô vàng, kiểm tra độ phủ 90%

## Phase 5 · Độ bền & công bằng (03 – 09/01)

- [ ] Dice theo trung tâm (PolypGen) và theo chế độ ánh sáng WLI/NBI/BLI/FICE/LCI (PolypDB)
- [ ] Riêng tập Việt Nam: đo suy giảm, thử fine-tune nhẹ
- [ ] Nhiễu, mờ chuyển động, thiếu sáng: suy giảm Dice ≤ 15%

## Phase 6 · Đóng gói & Demo Day (10 – 24/01)

- [ ] 10/01 feature freeze; người ngoài chạy demo từ README
- [ ] Model card (WHO 2021, TRIPOD+AI): mục đích, dữ liệu, chỉ số theo nhóm, giới hạn
- [ ] Video demo 2 phút; chạy liên tục 30 phút, lưu log; dry-run 24/01

## Pháp lý & đạo đức (áp dụng mọi phase)

- Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; Nghị định 356/2025/NĐ-CP (thay Nghị định 13/2023/NĐ-CP).
- Nghị định 98/2021/NĐ-CP về trang thiết bị y tế: không quảng bá sản phẩm như công cụ chẩn đoán.
- Tuân thủ licence từng dataset: không thương mại, không phân phối lại, trích dẫn đầy đủ.
