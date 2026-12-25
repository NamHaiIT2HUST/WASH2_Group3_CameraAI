# Model card – SafeSight Edge v1.0

> Theo khung *Model Cards for Model Reporting* (Mitchell et al., 2019).
> **Cách báo cáo:** mọi con số kèm CI 95% (bootstrap 1.000 lần theo ảnh, riêng số đếm theo thời gian dùng CI Poisson chính xác). Ngưỡng và cấu hình được **chọn trên val** và **báo cáo trên test**; SH17-test không được dùng để chọn bất cứ thứ gì.
> **Nguồn số liệu:**
> - A3: [a3-prototype.md](experiments/a3-prototype.md)
> - A4: [a4-integration.md](experiments/a4-integration.md)
> - A5: [benchmark.md](benchmark.md)
> - A6: [robustness.md](robustness.md)
> - Phase 5: [p5-v03.md](experiments/p5-v03.md)

## Tóm tắt

| | |
|---|---|
| **Hệ thống làm gì** | Camera trước khu vực nguy hiểm. Cảnh báo **người thiếu mũ bảo hộ / áo phản quang** và **người vào vùng cấm khi máy đang chạy**. Chạy offline trên thiết bị, mặt người được làm mờ |
| **Người dùng** | Cán bộ an toàn lao động; người có thẩm quyền xác nhận hoặc bác bỏ mọi cảnh báo trên dashboard |
| **Không được dùng để** | Chấm công, xử phạt / kỷ luật cá nhân, nhận diện danh tính, giám sát năng suất, hay thay thế người giám sát an toàn |
| **Điểm mạnh** | Ít bỏ sót người thiếu mũ trên ảnh nhà máy: sensitivity **0,987** [0,980; 0,992]. Người đội khăn trùm đầu: 0 ca bỏ sót. Mũ tối được nhận đúng 0,923. Chạy **22 FPS trên CPU** (INT8), khoảng 16 FPS khi giới hạn 4 nhân |
| **Điểm yếu chính** | **Báo động giả rất cao:** thiếu mũ khoảng 368 lần / giờ [201; 617] trên video người tuân thủ (mục tiêu ≤ 2). Head-check v3 nhận đúng mũ tối tốt hơn trên ảnh, nhưng bỏ sót nhiều hơn v2 (30 so với 18 ca) và trên video không giảm được báo nhầm. Người ở rất xa không được kiểm tra đồ bảo hộ |
| **Giấy phép** | Mã nguồn AGPL-3.0. **Trọng số chỉ dùng phi thương mại**, vì huấn luyện trên SH17 (CC BY-NC-SA 4.0) |

## 1. Chi tiết mô hình

| Thành phần | Mô tả |
|---|---|
| Detector | **YOLO26s v0.3** (Ultralytics 8.4). Tinh chỉnh từ v0.2-s (train từ YOLO26s COCO, 12 lớp) bằng dữ liệu Construction-PPE + SH17, cộng 3.275 ảnh tăng cường biến đổi (độ phân giải thấp + JPEG, nhiễu, mờ, thiếu sáng). Đầu vào 640 px |
| Head-check | **YOLO26n-cls v3**, 2 lớp `helmet` / `no_helmet`, đầu vào là vùng đầu 128×128. Huấn luyện trên vùng đầu cắt từ cùng dữ liệu, cộng **68 mẫu âm khó đã duyệt bằng mắt** (nón lá, mũ cối, mũ lưỡi trai…) × 3, cộng 219 mũ tối thật × 2 và 300 + 300 ảnh làm tối toàn ảnh, cân bằng hai lớp (#50) |
| Kết hợp | Chế độ `override`: kết luận "có mũ" do head-check quyết định, với **ngưỡng 0,50** trên xác suất có mũ (đã bỏ phiếu theo track qua 8 khung). Người cao < 80 px (thang 640) không được kiểm tra đồ bảo hộ, nhưng luật vùng cấm vẫn áp dụng |
| Theo dõi và luật | ByteTrack gán ID theo khung hình; đồ bảo hộ được gán theo vùng cơ thể. Một đợt vi phạm chỉ báo khi xuất hiện ở 5 / 8 khung liên tiếp và kết thúc sau 2 giây không còn vi phạm |
| Định dạng phát hành | PyTorch (`v0.3-s.pt` 20,3 MB, `head-check-v3.pt` 3,2 MB) và OpenVINO INT8 (10,5 MB + head-check), SHA-256 trong `configs/models.lock.json` |
| Độ tin cậy hiển thị | Detector: hiệu chỉnh **isotonic** fit trên val (ECE 0,085 → 0,020). Head-check v3: temperature T = 1,35 fit trên val. Bảng trong `configs/calibration.json`; chỉ ảnh hưởng con số hiển thị, không đổi quyết định ([p5-issues.md](experiments/p5-issues.md) mục 2) |
| Phiên bản | v1.0.0 (01/2027). Lịch sử: v0.1 (A3, chỉ công trường) → v0.2 (A4, thêm nhà máy) → v0.3 (Phase 5, tăng cường biến đổi). Head-check v1 → v2 (mẫu âm khó) → v3 (mũ tối) |
| Người phát triển | Nguyễn Đào Nam Hải – WASH 2 · Nhóm 3 – Camera AI (dự án học tập) |

## 2. Mục đích sử dụng

**Dùng đúng:**
- **Nhắc nhở an toàn tại chỗ** ở một hoặc hai khu vực nguy hiểm cố định, như máy dập hoặc khu xe nâng, có cán bộ an toàn theo dõi.
- **Thống kê tổng hợp** theo khu vực và ca để cải thiện quy trình, ví dụ thêm biển báo hoặc giá để mũ.
- Mọi cảnh báo đều là **gợi ý cần người xác nhận**. Ảnh bằng chứng đã làm mờ mặt; trạng thái "mới" được chuyển thành "xác nhận" hoặc "bác bỏ" kèm tên người duyệt.

**Ngoài phạm vi (không được dùng):**

| Không dùng để | Vì sao |
|---|---|
| Chấm công, xử phạt, đánh giá cá nhân | Báo nhầm cao. Hệ thống không nhận diện danh tính và không được thiết kế để quy trách nhiệm cho cá nhân. Luật AI 134/2025 yêu cầu có người giám sát quyết định |
| Nhận diện / theo dõi danh tính công nhân | Mặt bị làm mờ. ID theo dõi chỉ tồn tại trong vài giây, không gắn với người |
| Thay thế rào chắn, khóa liên động, người giám sát | Có ca bỏ sót, nhất là khi ảnh xấu (mục 5.2). Hệ thống chỉ là lớp nhắc nhở bổ sung |
| Đồ bảo hộ khác: kính, găng, ủng, mặt nạ, dây đai | Detector có các lớp này nhưng **chưa đánh giá đủ trên dữ liệu nhà máy**, nên v1.0 chỉ dùng mũ và áo |
| Camera di động, camera gắn người, ảnh từ trên cao | Chưa đánh giá. Dữ liệu chủ yếu là góc chụp ngang tầm người |
| Dùng thương mại | Licence CC BY-NC-SA 4.0 của SH17 |

## 3. Các yếu tố được đánh giá

Các yếu tố được chọn từ phân tích lỗi (A3, A6):
- **Khoảng cách**, đo bằng kích thước đầu: < 24, 24–63, ≥ 64 px.
- **Loại che đầu:** đầu trần, mũ thường, khăn trùm đầu, khác.
- **Màu mũ:** sáng / tối.
- **Chất lượng ảnh:** 5 điều kiện × 3 mức.
- **Miền camera:** công trường so với nhà máy.

Nhóm che đầu nhạy cảm (khăn trùm đầu) chỉ được báo cáo **tổng hợp**. Không suy đoán tôn giáo hay dân tộc, và không tạo dữ liệu nhạy cảm mới (Luật 91/2025, NĐ 356/2025).

**Chưa đánh giá được:** màu da, giới tính, tuổi, vì không có nhãn và không gán thêm để tránh tạo dữ liệu nhạy cảm. Camera nhà máy thật cũng chưa được đánh giá, vì mọi ảnh đều từ Pexels (mục 7).

## 4. Dữ liệu

| Dataset | Vai trò | Kích thước | Licence |
|---|---|---|---|
| [Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) | Train / val (công trường, 12 lớp gồm các lớp *thiếu* PPE) | 800 / 200 ảnh | CC BY 4.0 |
| [SH17](https://github.com/ahmadmughees/SH17dataset) | Train / val / **test** (nhà máy, Pexels) | 8.099 ảnh, 17 lớp → ánh xạ 5 lớp | CC BY-NC-SA 4.0 |
| Ảnh tăng cường v0.3 | Chỉ dùng cho train | 3.275 ảnh (biến đổi từ khoảng 50% ảnh train) | Như nguồn |
| 13 video Pexels người tuân thủ (137 giây) | Đo báo động giả | – | Giấy phép Pexels |

**Cách tách tập chống rò rỉ:**
- Cách chia chính thức của SH17 có **91,8% ảnh val trùng nhiếp ảnh gia với train**.
- Dự án chia lại **theo nhiếp ảnh gia**: test có 1.644 ảnh của 201 nhiếp ảnh gia, không ai xuất hiện ở train.
- Val SH17 (779 ảnh) cũng được tách theo nhiếp ảnh gia khỏi phần fit.
- Ảnh tăng cường không bao giờ lấy từ val hoặc test.

**Đã biết về nhãn:**
- Khoảng 5% đầu "không mũ" trong SH17-test thật ra đang đội mũ bảo hộ. Kiểm tra tay ở A6 tìm được 12 ca; khai thác mẫu âm khó ở Phase 5 tìm thêm 12 ca trong train (issue #52).
- Các ca này được giữ nguyên trong test để không chỉnh tập test theo ý mình, và được báo cáo riêng.

## 5. Kết quả

### 5.1 Độ chính xác (ảnh gốc)

| Chỉ số | Kết quả | KPI |
|---|---|---|
| mAP50 Construction-PPE val (12 lớp) | **0,789** [0,756; 0,825] | ≥ 0,70 ✅ |
| mAP50 SH17-test (5 lớp, nhà máy) | **0,617** [0,550; 0,712] | ≥ 0,70 ❌ |
| AP50 theo lớp, SH17-test (INT8) | người 0,887 · không mũ 0,901 · mũ 0,552 · găng 0,436 · áo 0,293 (rất ít mẫu) | |
| **Thiếu mũ** theo đầu, SH17-test (2.346 đầu) | sensitivity **0,987** [0,980; 0,992] · specificity **0,897** [0,849; 0,943] · bỏ sót 30 · báo nhầm 11 | Độ nhạy ≥ 0,90 ✅ |
| INT8 so với PyTorch | Δ mAP50 −0,004 [−0,013; +0,008] (SH17), −0,005 [−0,011; +0,002] (Construction-PPE) | Không khác biệt có ý nghĩa |

**Nhãn đã sửa (#52):** 11 đầu "không mũ" thật ra đang đội mũ bảo hộ đã được sửa ([danh sách](../configs/data/sh17-test-label-fixes.csv)). Với nhãn đã sửa, sensitivity là 0,989 [0,982; 0,994] và specificity **0,856** [0,800; 0,908] (bỏ sót 25, báo nhầm 17). Nhãn nhiễu đã làm số báo nhầm trông thấp hơn thực tế.

Chỉ số thiếu mũ được đo với vị trí đầu lấy từ nhãn (oracle). Nó đo khả năng phân loại mũ, **không** gồm việc phát hiện người: tỷ lệ tìm thấy người trên ảnh gốc là 0,869.

### 5.2 Theo nhóm con và điều kiện

| Nhóm | Kết quả [CI] | Ghi chú |
|---|---|---|
| Đầu nhỏ (< 24 px, người ở xa) | sensitivity 0,925 [0,850; 0,977] | v0.2: 0,858; head-check v2: 0,953 |
| Đầu vừa / lớn | 0,954 / 0,994 | |
| Đội mũ thường (lưỡi trai, len, nón lá…), tỷ lệ bỏ sót | **5,0%** [1,6; 11,6] | v0.2: 15,6%; head-check v2: 2,1% |
| Khăn trùm đầu, tỷ lệ bỏ sót | 0% (n = 5 đã gán, ước lượng khoảng 54 đầu) | Lỗi A3 đã sửa; mẫu nhỏ |
| Mũ **tối màu**, nhận đúng "có mũ" | **0,923** [0,815; 1,000] (n = 26) | Head-check v2: 0,769; mũ sáng 0,953 |
| Đổi miền: công trường → nhà máy | mAP50 0,789 → 0,617 | Khoảng cách miền lớn |

**Ảnh xấu** (SH17-test, so ghép cặp với ảnh gốc). v0.3 được huấn luyện tăng cường đúng 4 họ biến đổi đầu tiên:

| Điều kiện (mức nặng nhất) | Tìm thấy người | mAP50 |
|---|---|---|
| Ảnh gốc | 0,869 | 0,617 |
| Độ phân giải thấp + nén (240 px, JPEG 8) | 0,643 | 0,345 |
| Nhiễu (σ 35) | 0,803 | 0,521 |
| Mờ chuyển động (25 px) | 0,785 | 0,496 |
| Thiếu sáng (gamma 3,5) | 0,809 | 0,531 |
| Sương mù (*chưa thấy khi huấn luyện*) | 0,840 | 0,581 |

- KPI suy giảm ≤ 15% chỉ đạt ở mức nhẹ và vừa.
- Khi ảnh xấu, hệ thống thường **im lặng thất bại**: không thấy người thì không cảnh báo.
- Vì vậy có **giám sát chất lượng khung hình**: hiện cảnh báo "Chất lượng hình ảnh thấp" khi khung quá tối, nhiễu hoặc mờ. Nó bắt được 99–100% khung độ phân giải thấp, và báo nhầm 4% trên ảnh tốt.

### 5.3 Vận hành

| Chỉ số | Kết quả | KPI |
|---|---|---|
| Báo động giả "thiếu mũ" (137 giây video người tuân thủ) | **368 / giờ** [201; 617] | ≤ 2 / giờ ❌ |
| Báo động giả "thiếu áo" | 190 / giờ [62; 444] | ≤ 2 / giờ ❌ |
| Tốc độ, CPU laptop 12 luồng, INT8 | p50 40,2 ms · **21,6 FPS** | ≥ 5 FPS ✅ |
| Tốc độ, CPU giới hạn 4 nhân (proxy Pi 5, **không phải số đo trên Pi**) | p50 60,3 ms · 16,3 FPS | ≥ 15 FPS ✅ (proxy) |
| GPU (Quadro RTX 3000) | 32,5 FPS | |
| Chạy liên tục | 30 phút không sập. RAM tăng 0,6 MB / phút sau khi sửa lỗi cache. Tự kết nối lại khi mất camera | ✅ |
| Riêng tư | Ảnh bằng chứng làm mờ mặt (vẫn giữ phần vỏ mũ); không có video thô rời thiết bị; nhật ký tự xóa sau 30 ngày | ✅ (test tự động) |

Báo động giả được đo trên video ngắn, cầm tay, chất lượng thay đổi, nên chưa đại diện cho camera cố định. Tuy vậy, mức này **cho thấy hệ thống chưa sẵn sàng chạy không có người giám sát** (issue #46).

## 6. Đạo đức, pháp lý, rủi ro

| Rủi ro | Biện pháp trong v1.0 | Căn cứ |
|---|---|---|
| Hình ảnh nhận diện được người là dữ liệu cá nhân | Làm mờ mặt trước khi hiển thị, ghi hình và lưu. Chỉ lưu ảnh khi có vi phạm. Tự xóa sau 30 ngày. Không gửi lên cloud | Luật BVDLCN 91/2025/QH15, NĐ 356/2025/NĐ-CP |
| Công nhân không biết bị giám sát bởi AI | Bắt buộc thông báo, đặt biển báo tại khu vực camera ([mẫu](notice-template.md)) | Luật AI 134/2025/QH15 (minh bạch) |
| Dùng để kỷ luật dựa trên cảnh báo sai | Mọi cảnh báo cần người xác nhận. Model card và README ghi rõ phạm vi ngoài sử dụng. Không lưu danh tính | Luật AI 134/2025 (người giám sát quyết định) |
| Bị bảo vệ không đều giữa các nhóm | Báo cáo nhóm con công khai (mục 5.2). Mũ thường, khăn trùm đầu và mũ tối đã được cải thiện; mẫu mũ tối còn ít (26) | |
| Tin quá mức vào hệ thống, bỏ biện pháp vật lý | Ghi rõ "lớp nhắc nhở bổ sung". Có cảnh báo chất lượng ảnh thay vì im lặng | Luật ATVSLĐ 84/2015/QH13; Thông tư 25/2022/TT-BLĐTBXH (trang cấp PPE vẫn là trách nhiệm của doanh nghiệp) |
| "Mệt mỏi vì báo động" do báo nhầm cao | Lọc theo đợt (5 / 8 khung). Ngưỡng chiều cao người 80 px. Dashboard có nút bác bỏ để thống kê báo nhầm | Issue #46 còn mở |

## 7. Giới hạn đã biết và khuyến nghị

**Giới hạn:**
1. **Báo động giả vượt KPI khoảng 100 lần.** Đây là lý do chính khiến v1.0 chỉ phù hợp cho thử nghiệm có người theo dõi.
2. **Chưa có dữ liệu camera nhà máy thật.** Mọi ảnh test là ảnh Pexels; SH17-test chỉ khác nhiếp ảnh gia, không khác thiết bị.
3. **Đánh đổi khi chọn head-check v3:** mũ tối được nhận đúng hơn (0,769 → 0,923, chỉ 26 mẫu), nhưng bỏ sót tổng nhiều hơn (18 → 30 trên 2.239 đầu không mũ) và mũ thường bị bỏ sót 5,0% (v2: 2,1%). Trên video, báo nhầm "thiếu mũ" của v3 là 368 / giờ, so với v2 là 289 / giờ (khác biệt không có ý nghĩa thống kê). v3 được chọn vì đạt đủ tiêu chí đặt trước ([p5-issues.md](experiments/p5-issues.md) mục 5).
4. **Người cao < 80 px không được kiểm tra đồ bảo hộ** (khoảng 4,7% vi phạm trong SH17-test ở rất xa). Với đầu < 24 px, sensitivity trên val chỉ là 0,891 (46 mẫu).
5. **Độ phân giải thấp + nén nặng** (240 px, JPEG 8) vẫn làm mất 26% số người phát hiện được. Tăng cường chỉ giúp với kiểu biến đổi đã học; ở sương mù, mô hình kém hơn v0.2 một chút (−0,03 mAP).
6. **Áo phản quang trên ảnh nhà máy** gần như chưa được đánh giá: AP 0,29 với rất ít mẫu.
7. Mỗi cấu hình chỉ huấn luyện một lần, chưa đo dao động giữa các lần huấn luyện. Độ trễ "Pi 5" là proxy trên laptop.
8. Độ tin cậy hiển thị đã được hiệu chỉnh trên val, nhưng chỉ bằng ảnh Pexels; với camera thật cần fit lại.
9. Thử nghiệm người dùng: *đang chờ (03–06/01), xem robustness.md mục 6*.

**Khuyến nghị khi triển khai thử:**
- Camera cố định ngang tầm người, độ phân giải ≥ 720p, đủ sáng.
- Bật giám sát chất lượng ảnh.
- Chạy song song với giám sát hiện có ít nhất 2 tuần, đo báo động giả thực tế trước khi dùng cảnh báo âm thanh.
- Định kỳ xem các ca bị bác bỏ để báo lỗi (issue `false-alarm`).
- Không dùng dữ liệu hệ thống cho mục đích nhân sự.
