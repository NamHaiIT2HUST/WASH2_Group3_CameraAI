# Problem – User – KPI

## 1. Problem (Vấn đề)

**Phát biểu vấn đề:**
Ung thư đại trực tràng là ung thư phổ biến thứ 3 tại Việt Nam với 22.584 ca mới mỗi năm; ung thư dạ dày đứng thứ 5 với 12.373 ca [1]. Phần lớn ung thư đại trực tràng phát triển từ **polyp u tuyến**, và cắt polyp qua nội soi giúp phòng ung thư. Nhưng polyp nhỏ, phẳng hoặc nằm sau nếp gấp **dễ bị bỏ sót**, nhất là khi bác sĩ soi nhiều ca liên tục. Việt Nam chỉ có khoảng hơn 2.000 bác sĩ nội soi, phân bố không đều giữa các tuyến [2].

AI hỗ trợ phát hiện (CADe) đã được chứng minh tăng tỷ lệ phát hiện u tuyến khoảng 20% và giảm tỷ lệ bỏ sót 55% (tổng hợp 28 thử nghiệm ngẫu nhiên có đối chứng) [3]. Tuy vậy các hệ thống thương mại **đắt, gắn với hãng máy nội soi**, và khuyến cáo ESGE 2025 chỉ ra hai điểm yếu: **báo động giả nhiều** và **độ tin cậy chưa rõ** [4].

**Câu hỏi thiết kế (How Might We):**
> Làm thế nào để bác sĩ nội soi ở bệnh viện tuyến tỉnh có một "người đọc thứ hai" **rẻ, chạy tại chỗ, ít báo động giả và biết nói "không chắc chắn"**, mà **không đưa video bệnh nhân ra khỏi phòng nội soi**?

**Giải pháp đề xuất (1 câu):** Hộp AI (Raspberry Pi 5 + Hailo-8L, khoảng 150 USD) cắm vào cổng xuất video của máy nội soi bất kỳ, khoanh vùng polyp theo thời gian thực, chỉ báo động khi polyp xuất hiện ổn định, tô vàng vùng mô hình không chắc chắn; bác sĩ xác nhận hoặc bác bỏ từng cảnh báo.

**Ngoài phạm vi (Non-goals):** không chẩn đoán, không quyết định cắt hay không cắt polyp, không thay bác sĩ đọc kết quả, không lưu hoặc gửi video ra ngoài thiết bị.

## 2. Users (Persona)

### Persona 1 — BS. Tuấn, 41 tuổi, bác sĩ nội soi bệnh viện đa khoa tỉnh
- **Bối cảnh:** 15–25 ca nội soi/ngày; khoa có 1 dàn máy nội soi đời cũ, không có module AI của hãng.
- **Nỗi đau:** cuối ngày mệt, dễ rút ống nhanh và bỏ sót polyp nhỏ; hệ thống AI thương mại quá đắt.
- **Cần:** cảnh báo trực tiếp trên màn hình, **không gây phiền** (ít báo động giả), không làm chậm ca soi.
- **Thành công khi:** phát hiện thêm polyp nhỏ mà thời gian rút ống không tăng.

### Persona 2 — CN. Hoa, 33 tuổi, điều dưỡng/kỹ thuật viên nội soi
- **Bối cảnh:** chuẩn bị máy, ghi nhận kết quả, lưu ảnh vào hồ sơ.
- **Nỗi đau:** ảnh chụp màn hình có in tên, mã bệnh nhân; lo lộ thông tin khi gửi ảnh hội chẩn hoặc làm báo cáo.
- **Cần:** thiết bị cắm vào là chạy, tự xóa thông tin bệnh nhân trên ảnh xuất ra.
- **Thành công khi:** thao tác bật thiết bị ≤ 1 phút, không cần IT hỗ trợ.

### Persona 3 — TS.BS. Minh, 50 tuổi, trưởng khoa Tiêu hóa (người quyết định mua)
- **Bối cảnh:** chịu trách nhiệm chỉ số chất lượng nội soi của khoa và an toàn dữ liệu người bệnh.
- **Nỗi đau:** không biết AI "nước ngoài" có hoạt động đúng trên người Việt và máy nội soi của khoa không.
- **Cần:** số liệu kiểm chứng trên **dữ liệu Việt Nam**, giải thích được khi nào AI không chắc chắn, tuân thủ Luật 91/2025/QH15.
- **Thành công khi:** có báo cáo hiệu năng theo từng loại ánh sáng (WLI/NBI) và tập Việt Nam trước khi cho dùng thử.

## 3. KPI (đo được)

| # | KPI | Định nghĩa & công thức | Mục tiêu | Cách đo | Khi nào |
|---|---|---|---|---|---|
| K1 | **Độ chính xác phân vùng (Dice)** | 2·|A∩B| / (|A|+|B|), trung bình trên ảnh | **≥ 0,85** nội bộ; **≥ 0,70** kiểm tra ngoài | Kvasir-SEG test; PolypGen; PolypDB, kèm KTC 95% bootstrap | A3, A5 |
| K2 | **Độ nhạy mức polyp trên video** | Số polyp được phát hiện ≥ 1 lần / tổng số polyp | **≥ 0,90** | Video REAL-Colon có nhãn bbox | A4, A6 |
| K3 | **Báo động giả** | Số cảnh báo không trùng polyp thật / phút video | **≤ 1/phút** sau tracking | REAL-Colon, so sánh trước/sau tracking | A4, A6 |
| K4 | **Độ tin cậy (ECE)** | Sai số hiệu chỉnh kỳ vọng, 10 bin | **≤ 0,10**, cả trước và sau INT8 | Tập kiểm tra, biểu đồ reliability | A5 |
| K5 | **Độ trễ trên thiết bị** | p95 thời gian từ khung vào đến khung có kết quả | **≤ 200 ms**, **≥ 15 FPS** | Pi 5 + Hailo-8L, 20 khung khởi động + 200 khung đo | A5 |
| K6 | **Công bằng giữa nguồn dữ liệu** | Chênh lệch Dice giữa tập Việt Nam và tập châu Âu; giữa WLI và NBI | **≤ 0,10** | PolypDB theo trung tâm / chế độ ánh sáng | A6 |
| K7 | **Riêng tư** | Số tag DICOM định danh và số ký tự định danh còn lại sau ẩn danh | **= 0** | Test tự động trong CI | A1 |

## Nguồn

1. GLOBOCAN 2024 – Viet Nam fact sheet (IARC, 09/2026). https://gco.iarc.who.int/media/globocan/factsheets/populations/704-viet-nam-fact-sheet.pdf
2. JDDW 2022 abstract – tình hình nội soi tiêu hóa tại Việt Nam. https://www.jddw.jp/jddw2022/abstracts-eng/abst/79001.html *(con số "hơn 2.000 bác sĩ nội soi" từ tóm tắt hội nghị, cần đối chiếu thêm)*
3. Meta-analysis 28 RCT về CADe, Gastrointestinal Endoscopy 2024. https://www.giejournal.org/article/S0016-5107(24)03471-0/fulltext
4. ESGE Position Statement on CADe, Endoscopy 2025. https://www.esge.com/assets/downloads/pdfs/guidelines/2025_a-2543-0370.pdf
5. Ứng dụng CADe thời gian thực tại Bệnh viện Đại học Y Dược TP.HCM (2.329 bệnh nhân), Clinical Endoscopy 2025. https://www.e-ce.org/journal/view.php?doi=10.5946%2Fce.2025.272
