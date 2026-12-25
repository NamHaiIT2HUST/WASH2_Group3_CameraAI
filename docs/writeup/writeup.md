# SafeSight Edge: camera AI nhắc nhở đồ bảo hộ và vùng nguy hiểm, chạy offline trên thiết bị biên

**Nguyễn Đào Nam Hải** · WASH 2 · Nhóm 3 – Camera AI · Báo cáo kỹ thuật v1.0, 01/2027
Mã nguồn: github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI (AGPL-3.0) · Trình bày theo TRIPOD+AI, rút gọn

## Tóm tắt

**Bối cảnh.** Năm 2024, Việt Nam có 8.286 vụ tai nạn lao động và 727 người chết. Thiếu đồ bảo hộ và đi vào vùng máy đang chạy là hai nguyên nhân có thể phòng được.

**Mục tiêu.** Xây dựng một camera AI chạy offline, nhắc nhở người thiếu mũ bảo hộ hoặc áo phản quang và người vào vùng cấm khi máy chạy. Hệ thống phải tôn trọng quyền riêng tư và luôn có người xác nhận cảnh báo.

**Phương pháp.**
- Mô hình hai tầng: detector YOLO26s, sau đó một bộ phân loại vùng đầu (head-check) kiểm tra lại.
- Dữ liệu: Construction-PPE (công trường) và SH17 (nhà máy). SH17 được **chia lại theo nhiếp ảnh gia** để chống rò rỉ.
- Mọi lựa chọn được thực hiện trên val. Kết quả báo cáo trên test, với CI 95% bootstrap theo ảnh và hiệu ghép cặp.

**Kết quả.**
- mAP50 trên công trường: 0,789 [0,756; 0,825]. Trên nhà máy: 0,617 [0,550; 0,712].
- Phát hiện đầu thiếu mũ: sensitivity 0,987 [0,980; 0,992], specificity 0,897 [0,849; 0,943].
- Người đội mũ thường bị bỏ sót giảm từ 15,6% xuống 5,0%; mũ tối được nhận đúng tăng từ 0,769 lên 0,923.
- Bản OpenVINO INT8 không giảm độ chính xác có ý nghĩa và chạy 21,6 FPS trên CPU laptop.
- **Báo động giả vẫn rất cao:** 368 lần / giờ [201; 617] trên video người tuân thủ, so với mục tiêu ≤ 2.

**Kết luận.** v1.0 phù hợp làm công cụ thử nghiệm có người theo dõi, chưa thể chạy tự động.

## 1. Bối cảnh và mục tiêu

Giám sát đồ bảo hộ bằng mắt người tốn công và không liên tục. Các giải pháp camera thương mại thường gửi video lên cloud, gây rủi ro về dữ liệu cá nhân theo Luật 91/2025/QH15. SafeSight Edge đặt một camera trước một khu vực nguy hiểm và xử lý hoàn toàn trên thiết bị:

1. Phát hiện người cùng đồ bảo hộ của họ.
2. Áp luật theo vùng: trong vùng yêu cầu mũ và áo, cấm vào khi máy chạy.
3. Lọc nhiễu theo đợt: một vi phạm phải xuất hiện ở 5 trong 8 khung liên tiếp.
4. Hiện cảnh báo tại chỗ và lưu ảnh bằng chứng **đã làm mờ mặt** vào nhật ký.
5. Cán bộ an toàn xác nhận hoặc bác bỏ cảnh báo trên dashboard.

**Ngoài phạm vi:** nhận diện danh tính, chấm công, xử phạt cá nhân.

**KPI đặt trước (ROADMAP):**
- mAP50 ≥ 0,70
- Độ nhạy phát hiện vi phạm ≥ 0,90
- Báo động giả ≤ 2 lần / giờ
- ≥ 5 FPS trên CPU
- Suy giảm do ảnh xấu ≤ 15%
- Chạy 30 phút không sập

## 2. Dữ liệu

| Nguồn | Nội dung | Dùng cho | Licence |
|---|---|---|---|
| Construction-PPE | 1.000 ảnh công trường, 12 lớp (gồm `no_helmet`, `no_vest`…) | train 800 / val 200 | CC BY 4.0 |
| SH17 | 8.099 ảnh nhà máy từ Pexels, 17 lớp → ánh xạ về 5 lớp | fit 5.676 / val 779 / **test 1.644** | CC BY-NC-SA 4.0 |
| Video Pexels | 13 clip người tuân thủ (137 giây) | đo báo động giả | Pexels |

**Chống rò rỉ.**
- Đối chiếu mã nhiếp ảnh gia cho thấy **91,8% ảnh val trong cách chia chính thức của SH17 có nhiếp ảnh gia đã xuất hiện trong train**.
- Vì vậy dự án chia lại sao cho mọi ảnh của một nhiếp ảnh gia nằm trọn trong một tập. Tập test có 201 nhiếp ảnh gia, không ai xuất hiện ở tập khác.
- Val được tách theo nhiếp ảnh gia từ phần train.
- **SH17-test không được dùng để chọn bất cứ thứ gì**, kể cả ngưỡng và cấu hình.

**Chất lượng nhãn.** Mình xem toàn bộ 69 đầu "không mũ" mà ít nhất một cấu hình nói "có mũ", và sửa 11 ca nhìn rõ vỏ mũ bảo hộ (ca không chắc giữ nguyên). Kết quả được báo cáo với cả nhãn gốc lẫn nhãn đã sửa. Với nhãn đã sửa, specificity của v1.0 giảm từ 0,888 xuống 0,856: nhãn nhiễu đã che bớt báo nhầm.

## 3. Mô hình

**Detector.**
- YOLO26s (Ultralytics), đầu vào 640 px. Khởi tạo từ COCO, huấn luyện trên Construction-PPE + SH17-fit (v0.2).
- **v0.3** được tinh chỉnh thêm với 3.275 ảnh tăng cường biến đổi. Bốn họ biến đổi là độ phân giải thấp + JPEG, nhiễu, mờ chuyển động và thiếu sáng, với mức độ liên tục. Mục đích là sửa lỗi "im lặng thất bại" tìm thấy ở A6 (mục 5.2).

**Head-check.**
- Phân tích lỗi ở A3 cho thấy 50% số ca lỗi lớp `helmet` là do detector coi mũ lưỡi trai, mũ vải hoặc khăn hijab là mũ bảo hộ.
- Head-check giải quyết việc này bằng một bộ phân loại YOLO26n-cls, nhận vùng đầu vuông 128 px nới rộng 30%.
- Bản v2 thêm **68 mẫu âm khó**. Đó là các đầu `no_helmet` mà bản v1 cho xác suất có mũ ≥ 0,30, sau khi duyệt bằng mắt. Phần lớn là nón lá và mũ cối. Trong quá trình duyệt, 12 ca bị loại vì thật ra là lỗi nhãn.
- Bản v3 (dùng cho v1.0) thêm mũ tối: 219 mũ tối thật được nhân bản, và 300 + 300 ảnh làm tối toàn ảnh, cân bằng hai lớp, để mô hình không học kiểu "ảnh tối = có mũ".
- Xác suất được bỏ phiếu theo track qua 8 khung. Ở chế độ `override`, head-check là bên quyết định "có mũ".

**Ngưỡng.**
- Tiêu chí đặt trước ở A5: chọn cấu hình có specificity lớn nhất trong các cấu hình đạt sensitivity ≥ 0,95 trên val.
- Với v0.3 + head-check v3, ngưỡng được chọn là **0,50** (val sensitivity 0,954).
- Người cao dưới 80 px (thang 640) không được kiểm tra đồ bảo hộ, vì head-check không tin cậy ở kích thước này. Luật vùng cấm vẫn áp dụng với họ.

**Độ tin cậy hiển thị.** Fit trên val. Detector thiếu tự tin ở vùng cao nhưng gần đúng ở vùng thấp, nên temperature scaling một tham số kéo vùng thấp xuống quá mức (0,35 → 0,18). v1.0 dùng **isotonic**: ECE trên test 0,085 → 0,020, so với temperature 0,031. Head-check dùng temperature, T = 1,35.

## 4. Phương pháp đánh giá

- **Độ chính xác phát hiện:** mAP50 theo lớp, CI 95% bootstrap 1.000 lần theo ảnh. Hai mô hình hoặc định dạng được so bằng **hiệu ghép cặp**: cùng ảnh, cùng mẫu bootstrap.
- **Phát hiện thiếu mũ theo đầu:** vị trí đầu lấy từ nhãn (oracle); lớp dương là "không mũ". Phép đo này tách riêng khâu phân loại mũ. Khâu tìm người được đo bằng tỷ lệ tìm thấy người.
- **Độ bền:** 5 điều kiện × 3 mức áp lên SH17-test, seed cố định theo (ảnh, điều kiện, mức). Sương mù **không có** trong dữ liệu tăng cường, nên đóng vai trò phép thử tổng quát hóa.
- **Nhóm con:** theo kích thước đầu, màu mũ, và loại che đầu (gán tay 259 đầu, lấy mẫu phân tầng). Ước lượng tỷ lệ bỏ sót dùng trọng số Horvitz–Thompson.
- **Vận hành:** báo động giả / giờ với CI Poisson chính xác; độ trễ end-to-end (20 khung warm-up + 200 khung đo, mỗi cấu hình chạy trong một tiến trình riêng); chạy liên tục 30 phút.

## 5. Kết quả

### 5.1 Độ chính xác

| Chỉ số (cấu hình v1.0) | Kết quả [CI 95%] | KPI |
|---|---|---|
| mAP50 Construction-PPE val | 0,789 [0,756; 0,825] | ≥ 0,70 ✅ |
| mAP50 SH17-test | 0,617 [0,550; 0,712] | ≥ 0,70 ❌ |
| Thiếu mũ: sensitivity / specificity | 0,987 [0,980; 0,992] / 0,897 [0,849; 0,943] | ≥ 0,90 ✅ |
| Bỏ sót / báo nhầm trên 2.346 đầu | 30 / 11 (cấu hình A5 cũ: 47 / 8) | |
| INT8 − PyTorch, Δ mAP50 trên SH17 | −0,004 [−0,013; +0,008] | không khác biệt |

Khoảng cách miền là phát hiện lớn nhất của A3. Mô hình chỉ học ảnh công trường (v0.1) đạt mAP50 0,46 trên nhà máy. Thêm dữ liệu nhà máy (v0.2) đưa con số lên 0,63. Như vậy phần lớn cải thiện đến từ **dữ liệu đúng miền**, không phải từ kiến trúc.

### 5.2 Độ bền

![Tỷ lệ tìm thấy người theo điều kiện ảnh, v0.2 so với v0.3](../experiments/img/p5-robustness-v02-v03.png)

**Lỗi của v0.2 (A6).** Ở ảnh 320 px + JPEG 15, tỷ lệ tìm thấy người rơi từ 0,88 xuống 0,17. Không thấy người thì không có cảnh báo nào: hệ thống **im lặng thất bại**.

**Hai biện pháp:**
1. **Giám sát chất lượng khung hình.** Màn hình hiện "Chất lượng hình ảnh thấp – không đảm bảo phát hiện" khi khung quá tối, nhiễu hoặc mờ. Biện pháp này bắt được 99–100% khung độ phân giải thấp, và chỉ báo nhầm 4% trên ảnh tốt.
2. **Tăng cường dữ liệu (v0.3).** Tỷ lệ tìm thấy người ở cùng mức 320 px + JPEG 15 tăng lên 0,77, Δ mAP50 +0,273. Ở nhiễu nặng, tỷ lệ này tăng từ 0,40 lên 0,80.

**Cái giá.**
- mAP trên ảnh gốc SH17 giảm −0,020 [−0,042; −0,002].
- Trên sương mù (chưa học) giảm khoảng −0,03.

Như vậy tăng cường chỉ giúp với **đúng kiểu biến đổi đã học**, chưa làm mô hình bền hơn một cách tổng quát.

### 5.3 Công bằng giữa các nhóm

| Nhóm | v0.2 + head-check v1 (A6) | v0.3 + head-check v2, 0,70 | **v1.0: v0.3 + v3, 0,50** |
|---|---|---|---|
| Đội mũ thường, tỷ lệ bỏ sót | 15,6% | 2,1% [0,0; 5,6] | **5,0%** [1,6; 11,6] |
| Khăn trùm đầu, tỷ lệ bỏ sót | 0% | 0% | 0% (mẫu nhỏ) |
| Đầu < 24 px, sensitivity | 0,858 | 0,953 [0,899; 0,991] | **0,925** [0,850; 0,977] |
| Mũ tối màu, nhận đúng "có mũ" | 0,885 | 0,769 [0,593; 0,926] | **0,923** [0,815; 1,000] |
| Tổng số bỏ sót / 2.239 đầu không mũ | 47 | 18 | **30** |

Bản v2 bảo vệ người đội mũ thường tốt nhất, nhưng hay báo nhầm người đội mũ tối. Head-check v3 được chọn vì đạt đủ ba tiêu chí đặt trước khi xem kết quả: val sensitivity ≥ 0,95, mũ tối tốt hơn v2, mũ thường bị bỏ sót ≤ 5%. Đổi lại, v3 bỏ sót thêm 12 trên 2.239 người không đội mũ. Đây là đánh đổi giữa hai nhóm và được ghi rõ trong model card.

### 5.4 Triển khai trên thiết bị biên

| Cấu hình | p50 (ms) | FPS |
|---|---|---|
| PyTorch, GPU Quadro RTX 3000 | 31,0 | 32,5 |
| PyTorch, CPU 12 luồng | 78,0 | 12,8 |
| **OpenVINO INT8, CPU 12 luồng** | **40,2** | **21,6** |
| OpenVINO INT8, giới hạn 4 nhân (proxy Raspberry Pi 5) | 60,3 | 16,3 |

**Tối ưu pipeline.** Ở A5, nút thắt thật sự là khâu vẽ khung hình (28 ms trên ảnh 1080p), không phải mô hình. Sau khi tối ưu, khâu này còn khoảng 6 ms.

**Chạy liên tục 30 phút.** Không sập. Bài test này đã bắt được một lỗi rò RAM 5,2 MB / phút; sau khi sửa còn 0,6 MB / phút.

**Báo động giả.** Thiếu mũ 368 lần / giờ [201; 617], thiếu áo 190 lần / giờ [62; 444], **vượt KPI rất xa**. Dữ liệu chỉ có 137 giây video cầm tay nên CI rộng.

## 6. Pháp lý, đạo đức và quyền riêng tư

- **Dữ liệu cá nhân** (Luật 91/2025/QH15, NĐ 356/2025/NĐ-CP):
  - Mặt được làm mờ trước khi hiển thị, ghi hình và lưu; vỏ mũ vẫn để thấy được để người duyệt kiểm tra.
  - Không lưu video, chỉ lưu ảnh khi có vi phạm.
  - Tự xóa sau 30 ngày; không gửi dữ liệu ra ngoài thiết bị.
  - Có mẫu thông báo cho người lao động.
- **AI có người giám sát** (Luật AI 134/2025/QH15):
  - Mọi cảnh báo ở trạng thái "mới" cho tới khi được người xác nhận hoặc bác bỏ, có ghi tên người duyệt.
  - Model card ghi rõ các cách dùng bị cấm.
- **An toàn lao động** (Luật 84/2015/QH13, Thông tư 25/2022/TT-BLĐTBXH): hệ thống chỉ là lớp nhắc nhở. Trách nhiệm trang cấp đồ bảo hộ và rào chắn vật lý không đổi.
- **Nhóm nhạy cảm:** khăn trùm đầu chỉ được báo cáo tổng hợp. Không suy đoán tôn giáo hay dân tộc, không gán nhãn màu da hay giới tính.
- **Licence:** trọng số chỉ dùng phi thương mại, do dữ liệu SH17 có điều kiện CC BY-NC-SA.

## 7. Hạn chế và hướng tiếp theo

1. **Báo động giả vượt KPI khoảng 100 lần.** Đây là ưu tiên số một: cần video camera cố định dài để đo lại, và cân nhắc xác minh ca mơ hồ bằng một mô hình thứ ba.
2. **Chưa có dữ liệu camera nhà máy thật.** Mọi ảnh test đều từ Pexels.
3. Mũ tối màu kém hơn sau khi đổi ngưỡng; người ở rất xa không được kiểm tra đồ bảo hộ.
4. Tăng cường chỉ giúp với các kiểu biến đổi đã học.
5. Mỗi cấu hình chỉ huấn luyện một lần. Độ trễ "Pi 5" là số đo proxy trên laptop.
6. Thử nghiệm người dùng với 3–5 người: *kết quả bổ sung sau buổi 03–06/01*.

**Tái lập.** `bash scripts/setup.sh` cài môi trường, tải trọng số (kiểm tra SHA-256) và chạy tự kiểm tra. Mọi lệnh đánh giá có trong `docs/benchmark.md`, `docs/robustness.md` và `docs/experiments/p5-v03.md`.
