# So sánh giải pháp: AI hỗ trợ phát hiện polyp trong nội soi

> Đối chiếu ngày 05/12/2026. Mục nào đánh dấu ⚠ là thông tin từ nguồn thứ cấp, cần kiểm chứng thêm trước khi trích dẫn trong báo cáo chính thức.

## A. Sản phẩm thương mại

| # | Sản phẩm | Hãng | Chức năng | Hạn chế đối với bệnh viện tuyến tỉnh ở Việt Nam | Nguồn |
|---|---|---|---|---|---|
| P1 | **GI Genius** | Medtronic / Cosmo | CADe thời gian thực, cắm vào nhiều dòng máy; có module CADx | Giá cao, mô hình đóng, không công bố hiệu năng trên người Việt | [ESGE 2025](https://www.esge.com/assets/downloads/pdfs/guidelines/2025_a-2543-0370.pdf) |
| P2 | **CAD EYE** | Fujifilm | CADe + CADx (trên BLI/LCI) | Chỉ chạy với máy Fujifilm | [Review 2024](https://tgh.amegroups.org/article/view/10797/html) |
| P3 | **ENDO-AID** | Olympus | CADe | Chỉ chạy với máy Olympus đời mới | [Review 2024](https://tgh.amegroups.org/article/view/10797/html) |
| P4 | **EndoBRAIN** | Cybernet / Olympus | CADx trên ảnh phóng đại | Cần ống soi phóng đại chuyên dụng | ⚠ nguồn thứ cấp |
| P5 | **MD-GA-300** (hệ thống được Bệnh viện ĐH Y Dược TP.HCM dùng thử trên 2.329 bệnh nhân) | ⚠ | CADe thời gian thực | Số polyp phát hiện/người tăng 1,15 → 1,20; tỷ lệ sinh thiết giảm 13,8% → 8,5% | [Clin Endosc 2025](https://www.e-ce.org/journal/view.php?doi=10.5946%2Fce.2025.272) |

**Bằng chứng lâm sàng:** tổng hợp 28 RCT (n = 23.861): tỷ lệ phát hiện u tuyến tăng khoảng 20% (RR 1,20; KTC 95% 1,14–1,27), tỷ lệ bỏ sót giảm 55% ([GIE 2024](https://www.giejournal.org/article/S0016-5107(24)03471-0/fulltext)). Lợi ích chủ yếu ở polyp nhỏ; AGA 2025 chưa đưa khuyến cáo vì độ chắc chắn của bằng chứng còn thấp và lo ngại tăng chi phí theo dõi ([AGA 2025](https://www.gastrojournal.org/article/S0016-5085(25)00035-6/fulltext)).

## B. Nghiên cứu & mô hình mã nguồn mở

| # | Mô hình | Loại | Dice (Kvasir / ColonDB / ETIS) | Tốc độ | Mã nguồn |
|---|---|---|---|---|---|
| M1 | **PraNet** (MICCAI 2020) | Phân vùng, reverse attention | 0,898 / 0,712 / 0,628 | Nhanh trên GPU | [GitHub](https://github.com/DengPingFan/PraNet) |
| M2 | **HarDNet-MSEG** | Phân vùng, nhẹ | 0,897 / 0,735 / 0,700 | ~86 FPS GPU ([arXiv 2101.07172](https://arxiv.org/abs/2101.07172)) | [GitHub](https://github.com/james128333/HarDNet-MSEG) |
| M3 | **Polyp-PVT** (2023) | Phân vùng, Transformer | 0,917 / 0,808 / 0,787 | Nặng hơn | [GitHub](https://github.com/DengPingFan/Polyp-PVT) |
| M4 | **Ultralytics YOLO-seg** | Phát hiện + phân vùng | Chưa có kết quả chuẩn theo giao thức PraNet | Chạy được trên Hailo-8L | [Docs](https://docs.ultralytics.com) |
| M5 | **MONAI U-Net** | Phân vùng y khoa chuẩn | Baseline để so sánh | Trung bình | [monai.io](https://monai.io) |
| M6 | **Polyp-SAM2 / YOLO+SAM2** | Mô hình nền, hỗ trợ gán nhãn | – | Nặng, không hợp edge | [arXiv 2408.05892](https://arxiv.org/abs/2408.05892) |

Số Dice M1–M3 lấy từ bảng so sánh trong bài Polyp-PVT (giao thức PraNet: huấn luyện trên Kvasir + ClinicDB, kiểm tra trên 5 bộ). **Nhận xét:** Dice giảm 0,1–0,25 khi sang bộ dữ liệu khác trung tâm – đây là lý do EndoLens bắt buộc đánh giá trên dữ liệu ngoài và dữ liệu Việt Nam.

## C. Khoảng trống và vị trí của EndoLens Edge

| Khoảng trống | Ai đang làm | EndoLens Edge làm gì |
|---|---|---|
| Báo động giả gây mệt mỏi (ESGE 2025 nhấn mạnh) | Sản phẩm thương mại không công bố số báo động giả/phút | Tracking + quy tắc "N/M khung"; báo cáo báo động giả/phút và thời gian phát hiện |
| AI không nói khi nào nó không chắc | Nghiên cứu conformal có ở MICCAI 2025 nhưng gần như chưa chạy thời gian thực trên edge | Conformal prediction, tô vàng vùng không chắc chắn |
| Độ tin cậy sau khi nén mô hình | Chưa tìm thấy nghiên cứu đo ECE trước/sau INT8 trên Hailo ⚠ | So sánh ECE trước/sau lượng tử hóa |
| Hiệu năng trên người Việt và máy nội soi tại Việt Nam | Có dữ liệu Việt Nam (PolypDB, BKAI-IGH) nhưng ít đánh giá chéo | Báo cáo Dice theo trung tâm và chế độ ánh sáng |
| Giá và phụ thuộc hãng | Thương mại: gắn với hãng | Hộp khoảng 150 USD, cắm vào cổng video của máy bất kỳ |

## D. Kết luận

EndoLens Edge **không cạnh tranh về độ chính xác thuần** với sản phẩm thương mại. Giá trị nằm ở: (1) **chi phí thấp, không phụ thuộc hãng**; (2) **đo và giảm báo động giả**; (3) **minh bạch độ tin cậy**; (4) **có số liệu trên dữ liệu Việt Nam**; (5) **riêng tư từ thiết kế**.
