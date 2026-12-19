# Khảo sát dataset polyp nội soi

> Đối chiếu ngày 05/12/2026. **Đã kiểm chứng** = đọc trực tiếp trang gốc của tác giả. ⚠ = nguồn thứ cấp hoặc trang gốc không truy cập được.
> Dataset được chọn cho dự án và thông tin licence đầy đủ: xem `../dataset_card.md`.

## A. Bảng tổng hợp

| # | Dataset | Quy mô & nhãn | Licence / điều khoản | Truy cập | Licence rõ? | Chọn? |
|---|---|---|---|---|---|---|
| D1 | **Kvasir-SEG** (Simula, Na Uy) | 1.000 ảnh, mask + bbox (JSON) | Chỉ nghiên cứu/giáo dục; cấm thương mại khi chưa có văn bản cho phép (**đã kiểm chứng**) | Tải trực tiếp 46 MB | Cao | ✅ Huấn luyện |
| D2 | **PolypGen** (6 trung tâm: Na Uy, Pháp, Anh, Ai Cập, Ý) | 3.762 khung có polyp (1.537 ảnh đơn + 2.225 khung chuỗi) + 4.275 khung âm tính; mask + bbox | CC BY, dùng được cho giáo dục, nghiên cứu và thương mại (theo bài báo) | Tài khoản Synapse miễn phí | Cao | ✅ Kiểm tra ngoài |
| D3 | **PolypDB** (Na Uy, Thụy Điển, **Việt Nam – BV ĐH Y Hà Nội & Viện Tiêu hóa Gan mật**) | 3.934 ảnh; 5 chế độ ánh sáng: WLI 3.558, NBI 146, LCI 60, BLI 70, FICE 70; mask + bbox | README: "open for research and educational purposes"; trang OSF không ghi licence ⚠ | Tải trực tiếp 1,39 GB | Trung bình | ✅ Kiểm tra ngoài (Việt Nam, đa ánh sáng) |
| D4 | **REAL-Colon** (6 trung tâm, 4 nghiên cứu) | 60 ca nội soi đầy đủ, 2,76 triệu khung, 351 nghìn bbox; có mô bệnh học và kích thước polyp | CC BY 4.0 | Figshare, tải từng video (6–11 GB/video) | Cao | ✅ Video: báo động giả, demo |
| D5 | CVC-ClinicDB (Barcelona) | 612 khung, mask | Chỉ nghiên cứu/giáo dục; link tải chính thức hiện trống ⚠ | Qua bản sao của PraNet | Trung bình | So sánh với SOTA (tùy chọn) |
| D6 | CVC-ColonDB | 380 ảnh, mask | Không tìm thấy điều khoản; trang gốc không phản hồi ⚠ | Chỉ qua bản sao | Thấp | So sánh với SOTA (tùy chọn) |
| D7 | ETIS-LaribPolypDB | 196 ảnh, mask | Trang gốc 404 ⚠ | Chỉ qua bản sao | Thấp | So sánh với SOTA (tùy chọn) |
| D8 | BKAI-IGH NeoPolyp (ĐH Bách khoa HN + Viện Tiêu hóa Gan mật) | 1.000 ảnh WLI + 200 ảnh FICE; mask tân sinh/không tân sinh | Luật cuộc thi Kaggle: được báo là chỉ dùng cho cuộc thi và học thuật, **có điều khoản xóa dữ liệu sau cuộc thi** ⚠ | Tài khoản Kaggle | Thấp (rủi ro) | ❌ Không dùng |
| D9 | HyperKvasir (Na Uy) | 10.662 ảnh 23 lớp (có độ sạch ruột BBPS, manh tràng); 373 video | GitHub ghi CC BY 4.0 nhưng README yêu cầu xin phép khi dùng thương mại – mâu thuẫn ⚠ | OSF | Trung bình | Dự phòng (chấm độ sạch ruột) |
| D10 | SUN / SUN-SEG (Nhật) | 49.136 khung polyp + 109.554 khung âm tính | Phi thương mại; cấm phân phối lại; phải gửi email xin | Vài ngày – vài tuần | Cao | ❌ Chậm |
| D11 | LDPolypVideo (Trung Quốc) | 160 video, 40.266 khung có bbox | **Không ghi licence** | Google/Baidu Drive | Thấp | ❌ Không dùng |

## B. Vì sao chọn 4 bộ D1–D4

1. **Licence đủ rõ cho đồ án học tập** và **tải được trong 1–2 ngày**.
2. **Bao phủ 3 tình huống đánh giá:** nội bộ (Kvasir-SEG), khác trung tâm (PolypGen), khác quốc gia + khác chế độ ánh sáng (PolypDB, có dữ liệu Việt Nam).
3. **Có video thật** (REAL-Colon) để đo báo động giả/phút – chỉ số mà ảnh tĩnh không đo được.
4. Loại BKAI-IGH dù là dữ liệu Việt Nam, vì điều khoản xóa sau cuộc thi; phần ảnh Việt Nam trong PolypDB thay thế (⚠ có thể trùng nguồn với BKAI-IGH – không dùng đồng thời).

## C. Lưu ý kỹ thuật

- **Chồng lấn dữ liệu:** phần Na Uy của PolypDB (2.724 ảnh) có thể chứa ảnh Kvasir. Trước khi đánh giá phải **so hash để loại ảnh trùng**, tránh rò rỉ giữa tập huấn luyện và kiểm tra.
- **Chữ/khung in đè:** ảnh Kvasir có thể có ô ScopeGuide màu xanh ở góc dưới trái (tác giả đã che đen trong Kvasir-SEG) và viền đen. Pipeline ẩn danh xử lý vùng ngoài ống soi.
- **Mốc tham chiếu (Dice, giao thức PraNet):** Polyp-PVT đạt 0,917 trên Kvasir, 0,808 trên ColonDB, 0,787 trên ETIS. Chưa có kết quả YOLO-seg theo giao thức này – kết quả của dự án sẽ ghi rõ cách đánh giá.
