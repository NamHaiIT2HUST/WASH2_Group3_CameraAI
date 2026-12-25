# Bộ câu hỏi Q&A – SafeSight Edge v1.0

> **Cách dùng:**
> - Mỗi câu trả lời gói trong **≤ 30 giây**: một câu kết luận, rồi số liệu, rồi giới hạn.
> - Số liệu lấy từ [model card](model_card.md). Nguồn chi tiết ghi ở cuối mỗi câu.
> - Nếu không biết thì nói "chưa đo"; không đoán.

## A. Bài toán và giá trị

**1. Vì sao cần hệ thống này? Đã có camera và cán bộ an toàn rồi mà.**
Một cán bộ không thể nhìn mọi máy, mọi ca. Năm 2024 Việt Nam có 8.286 vụ tai nạn lao động, 727 người chết. SafeSight là **lớp nhắc nhở bổ sung**: báo ngay tại chỗ, còn cán bộ chỉ cần xem lại các ca được đánh dấu. Nó không thay rào chắn hay con người. *(README)*

**2. Khác gì các sản phẩm phát hiện PPE thương mại?**
- (1) Chạy **offline trên thiết bị**, video không rời xưởng.
- (2) **Gán đồ bảo hộ theo vùng cơ thể**, nên cầm mũ trên tay vẫn bị tính là thiếu mũ.
- (3) **Head-check** kiểm tra lại vùng đầu, giúp mũ lưỡi trai hay nón lá không bị coi là mũ bảo hộ.
- (4) Luật vùng cấm theo trạng thái máy.
- (5) Báo cáo trung thực, có CI và có giới hạn.

**3. Ai là người dùng, và họ làm gì với cảnh báo?**
Cán bộ an toàn lao động. Mọi cảnh báo ở trạng thái "mới"; người duyệt bấm **xác nhận** hoặc **bác bỏ** trên dashboard, kèm tên và ghi chú. Các ca bị bác bỏ được dùng để đo báo nhầm và cải tiến mô hình.

## B. Độ chính xác và đánh giá

**4. Mô hình chính xác đến đâu?**
- Trên ảnh công trường: mAP50 **0,789** [0,756; 0,825].
- Trên ảnh nhà máy, với nhiếp ảnh gia chưa thấy khi huấn luyện: **0,617** [0,550; 0,712], chưa đạt KPI 0,70.
- Riêng việc nhận ra người thiếu mũ: sensitivity **0,987** [0,980; 0,992], specificity **0,897**.

*(model card 5.1)*

**5. Làm sao biết kết quả không bị "ảo" do rò rỉ dữ liệu?**
- Cách chia chính thức của SH17 có **91,8% ảnh val trùng nhiếp ảnh gia** với train.
- Em chia lại **theo nhiếp ảnh gia**: tập test có 201 người chụp không xuất hiện ở train.
- Mọi ngưỡng được chọn trên val, tập test chỉ dùng để báo cáo.
- Mọi so sánh dùng **CI bootstrap theo ảnh** và **hiệu ghép cặp**.

*(a3-prototype 2.2)*

**6. Ngưỡng 0,50 được chọn thế nào?**
Tiêu chí được **đặt trước** từ A5: lấy specificity cao nhất trong các cấu hình đạt sensitivity ≥ 0,95 trên val. Với head-check v3, tiêu chí này chọn ra ngưỡng 0,50 (val sensitivity 0,954). Trên test, số ca bỏ sót giảm **47 → 30** so với cấu hình A5, số ca báo nhầm 8 → 11. Ngưỡng không được chỉnh theo kết quả test. *(p5-issues mục 5)*

**7. Vì sao cần head-check? Detector không đủ sao?**
- Ở A3, 50% số lỗi lớp `helmet` là do detector coi mũ thường và khăn trùm là mũ bảo hộ.
- Head-check hạ tỷ lệ bỏ sót người đội mũ thường từ **15,6% xuống 5,0%** (bản v2 đạt 2,1%). Nếu chỉ dùng detector v0.3 thì vẫn để sót 15,5%.
- Em cũng thừa nhận: ở A4, phần lớn cải thiện ban đầu đến từ **dữ liệu đúng miền**, không phải từ kiến trúc hai tầng.

*(a4 tóm tắt; p5-v03 mục 3)*

## C. Báo động giả và độ bền

**8. Báo động giả bao nhiêu? Có dùng được thật không?**
**Đây là điểm yếu lớn nhất.** Thiếu mũ khoảng **368 lần / giờ** [201; 617] trên 137 giây video người tuân thủ, trong khi KPI là ≤ 2. Vì vậy v1.0 chỉ phù hợp để **thử nghiệm có người theo dõi**. Việc cần làm tiếp:
- Đo trên video camera cố định dài.
- Thêm bước xác minh các ca mơ hồ (issue #46).

*(model card 5.3)*

**9. Camera mờ, tối hoặc nén mạnh thì sao?**
- Ở A6, hệ thống **im lặng thất bại**: với ảnh 320 px + JPEG nén mạnh, tỷ lệ tìm thấy người chỉ còn 0,17.
- Biện pháp 1: giám sát chất lượng khung hình, hiện "Chất lượng hình ảnh thấp". Nó bắt được 99–100% khung độ phân giải thấp.
- Biện pháp 2: mô hình v0.3 huấn luyện tăng cường, đưa tỷ lệ tìm thấy người lên **0,77**.
- Giới hạn: tăng cường chỉ giúp với kiểu biến đổi đã học; với sương mù (chưa học), mô hình kém hơn một chút.

*(p5-v03 mục 2)*

**10. Chạy lâu có bị treo không? Mất camera thì sao?**
Hệ thống đã chạy liên tục 30 phút không sập, ở 33 FPS. Bài test này phát hiện một lỗi rò RAM 5,2 MB / phút; sau khi sửa còn 0,6 MB / phút. Khi mất camera, màn hình hiện "MẤT TÍN HIỆU" và hệ thống tự kết nối lại, không dừng chương trình. *(robustness.md)*

## D. Công bằng và quyền riêng tư

**11. Người đội khăn trùm đầu có bị đối xử khác không?**
- Ở A3 có, vì khăn bị coi là mũ bảo hộ.
- Hiện tại tỷ lệ bỏ sót ở nhóm này là **0%**. Mẫu nhỏ (5 đầu đã gán, ước lượng khoảng 54), nên em không khẳng định mạnh hơn.
- Nhóm này chỉ được báo cáo tổng hợp. Em không suy đoán tôn giáo hay dân tộc.

*(model card 5.2)*

**12. Có nhóm nào bị bảo vệ kém hơn không?**
Có:
- **Mũ tối màu**: với head-check v2, tỷ lệ nhận đúng chỉ 0,769. Head-check v3 nâng lên **0,923** (mũ sáng 0,953), nhưng đổi lại bỏ sót tổng nhiều hơn (18 → 30) và mũ thường bị bỏ sót 5,0% (v2: 2,1%). Em chọn v3 theo tiêu chí đặt trước.
- **Người ở rất xa** (cao < 80 px): không được kiểm tra đồ bảo hộ. Đầu < 24 px: sensitivity 0,925.

Cả hai được ghi trong model card (#50, #49).

**13. Quyền riêng tư của công nhân được bảo vệ thế nào?**
- Xử lý ngay trên thiết bị, **không gửi lên cloud**, không lưu video.
- Chỉ lưu ảnh khi có vi phạm, và **mặt đã được làm mờ** (vẫn giữ phần vỏ mũ để người duyệt kiểm tra).
- Tự xóa sau 30 ngày. Có mẫu thông báo cho người lao động.

Căn cứ: Luật BVDLCN 91/2025/QH15, NĐ 356/2025/NĐ-CP. *(model card 6)*

**14. Có thể dùng để phạt công nhân không?**
**Không, và model card ghi rõ đó là cách dùng bị cấm.** Lý do:
- Báo nhầm còn cao.
- Hệ thống không nhận diện danh tính; ID theo dõi chỉ tồn tại trong vài giây.
- Luật AI 134/2025 yêu cầu có người giám sát quyết định.

Trách nhiệm trang cấp và giám sát đồ bảo hộ vẫn thuộc về doanh nghiệp (Luật 84/2015).

## E. Triển khai và kỹ thuật

**15. Vì sao không dùng cloud cho mạnh hơn?**
- (1) Riêng tư: video công nhân không rời xưởng.
- (2) Độ trễ và mạng: xưởng thường mạng yếu, còn cảnh báo cần đến trong vòng 1 giây.
- (3) Chi phí băng thông khi truyền video liên tục.

Bản INT8 đã đủ nhanh trên CPU: **21,6 FPS**.

**16. Chạy trên phần cứng gì? Chi phí bao nhiêu?**
- v1.0 chạy trên **CPU laptop thường**, không cần GPU: OpenVINO INT8, 21,6 FPS, mô hình 10,5 MB.
- Khi giới hạn còn 4 nhân để mô phỏng Raspberry Pi 5: 16,3 FPS. Đây là **proxy, chưa đo trên Pi thật**.
- **Không cần mua thêm gì** để chạy v1.0 nếu xưởng đã có một máy tính và webcam / camera IP.
- Bộ thiết bị biên dự kiến, theo giá bán lẻ có VAT tại HShop ngày 24/12/2026:

| Thiết bị | Giá |
|---|---|
| Raspberry Pi 5, 4 GB (đủ dùng: mô hình chiếm khoảng 330 MB RAM) | 3.780.000 ₫ |
| AI HAT+ 13 TOPS (Hailo-8L) | 2.592.000 ₫ |
| Camera Module 3 (12 MP, 75°) | 864.000 ₫ |
| **Tổng** | **khoảng 7,2 triệu ₫ / camera** |

- Tổng trên chưa gồm nguồn 27 W, thẻ nhớ và vỏ. Bản Pi 5 8 GB có giá 5.508.000 ₫.
- Hailo-8L **chưa được thử**: mô hình chưa được chuyển sang định dạng HEF của Hailo.

*(benchmark.md mục 9; giá: [Pi 5](https://hshop.vn/may-tinh-raspberry-pi-5-made-in-uk), [AI HAT+](https://hshop.vn/raspberry-pi-ai-kit-m-2-hat-with-13-tops-hailo-8l-ai-acceleration-module), [Camera Module 3](https://hshop.vn/raspberry-pi-camera-module-3-imx708-12mp-sensor-and-autofocus) – camera đang hết hàng lúc tra)*

**17. INT8 có làm giảm độ chính xác không?**
Không có ý nghĩa thống kê. Hiệu ghép cặp INT8 − PyTorch là −0,004 [−0,013; +0,008] trên SH17. Head-check INT8 giữ sensitivity 0,993. *(benchmark.md mục 9)*

**18. Khoảng cách miền (domain gap) lớn đến đâu?**
- Cùng mô hình, mAP từ 0,789 (công trường) giảm còn 0,617 (nhà máy).
- Mô hình chỉ học ảnh công trường đạt 0,46 trên nhà máy; thêm dữ liệu nhà máy đưa lên 0,63.
- Dù vậy, **chưa có ảnh từ camera nhà máy thật**. Đó là bước kế tiếp trước khi triển khai.

**19. Người khác có tái lập được không?**
- `bash scripts/setup.sh` cài môi trường, tải trọng số (kiểm tra SHA-256) và chạy tự kiểm tra.
- Mọi số liệu có lệnh tái lập trong báo cáo; mọi lần chạy được ghi trong MLflow.
- Peer review cài đặt có người ngoài bấm giờ dự kiến làm ngày 15–20/01, với mục tiêu ≤ 15 phút. **Trước buổi đó, trả lời là "chưa đo"**. Trên máy phát triển, bước tự kiểm tra chạy hết khoảng 1 phút.

**20. Nếu có thêm 3 tháng, em làm gì?**
1. Thu video camera cố định ở một xưởng thật, có xin đồng ý, rồi đo lại báo động giả.
2. Xác minh các ca mơ hồ bằng một mô hình thứ ba để giảm báo nhầm.
3. Chạy trên Pi 5 + Hailo thật.
4. Sửa nhãn SH17 (#52) và cải thiện nhóm mũ tối (#50).
