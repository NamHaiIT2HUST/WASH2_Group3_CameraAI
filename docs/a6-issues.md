# Issue cải tiến từ A6

Mỗi mục dưới đây là một issue trên GitHub. Cách tạo:
1. Vào **Issues → New issue**.
2. Dán **tiêu đề** và **nội dung** của mục đó.
3. Gắn **nhãn** (tạo nhãn mới nếu chưa có) và gán cho chính bạn.

**Đã tạo trên GitHub ngày 24/12/2026: #46–#54.**

Nhãn dùng: `robustness` · `bias` · `false-alarm` · `ui` (nhãn sẵn có, dùng cho giao diện) · `stability` · `data`. Ưu tiên được đánh **P1** (làm trước A7) hoặc **P2** (sau A7, ghi vào model card).

| # | Tiêu đề | Nhãn | Ưu tiên |
|---|---|---|---|
| [#46](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/46) | Báo nhầm vượt KPI rất xa (184–571 / giờ so với ≤ 2 / giờ) | `false-alarm` | P1 |
| [#47](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/47) | Mô hình sụp ở ảnh độ phân giải thấp + nén (−26,5% ngay ở 480 px) | `robustness` | P1 |
| [#48](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/48) | Mũ thường bị coi là mũ bảo hộ: bỏ sót 15,6% | `bias` | P1 |
| [#49](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/49) | Người ở xa được bảo vệ kém: sensitivity 0,858 | `bias` | P2 |
| [#50](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/50) | Mũ tối: chưa đủ mẫu để kết luận, xu hướng kém hơn | `bias` `data` | P2 |
| [#51](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/51) | Độ tin cậy hiển thị sai ở vùng thấp sau temperature scaling | `ui` | P2 |
| [#52](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/52) | Nhãn SH17-test nhiễu: ~5% đầu "không mũ" thật ra có mũ | `data` | P2 |
| [#53](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/53) | Chọn tiêu chí ngưỡng cuối (điểm hay cận dưới CI) cùng v0.3 | `false-alarm` `bias` | P1 |
| [#54](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/54) | Kiểm chứng tự kết nối lại và độ trễ giải mã với camera IP thật | `stability` | P2 |

*(Thêm các issue `ui` từ user test sau buổi 03–06/01.)*

---

## 1. [#46](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/46) · Báo nhầm vượt KPI rất xa (184–571 / giờ so với ≤ 2 / giờ)

**Nhãn:** `false-alarm` · **Ưu tiên:** P1

**Phát hiện (docs/robustness.md mục 3):**
- Đo trên 13 clip Pexels mà mọi người đều đội mũ (137 giây).
- Báo nhầm "thiếu mũ": **315 / giờ** [163; 551].
- Báo nhầm "thiếu áo phản quang": **571 / giờ**.
- Sau khi bỏ kiểm tra đồ bảo hộ với người < 80 px: còn 184 / giờ và 381 / giờ.

**Nguyên nhân đã thấy:**
- Người ở rất xa (đã sửa một phần).
- Mũ tối nhìn từ phía sau.
- Áo phản quang bị che khi người cúi, hoặc trong cảnh quay cận / bán thân.

**Việc cần làm:**
- [ ] Thu thập hoặc tìm video **camera cố định nhìn từ trên cao**, dài ≥ 1 giờ, không vi phạm. Cần để đo đúng KPI: với 0 báo nhầm, cận trên CI chỉ dưới 2 / giờ khi có ≥ 1,85 giờ video.
- [ ] Thêm mẫu âm khó vào huấn luyện v0.3: mũ tối nhìn từ sau, áo bị che một phần, người cúi.
- [ ] Thử tăng `debounce` (ví dụ 8 / 12 khung) và đo đánh đổi với độ trễ cảnh báo (KPI ≤ 1 giây).

**Xong khi:** báo nhầm ≤ 2 / giờ trên video camera cố định ≥ 1 giờ, sensitivity trên SH17-test không giảm có ý nghĩa.

## 2. [#47](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/47) · Mô hình sụp ở ảnh độ phân giải thấp + nén (−26,5% ngay ở 480 px)

**Nhãn:** `robustness` · **Ưu tiên:** P1

**Phát hiện (mục 1):**
- Cạnh dài 480 px + JPEG 30: mAP50 giảm 26,5%.
- 320 px + JPEG 15: tỷ lệ tìm thấy người chỉ còn 0,17.
- 240 px + JPEG 8: tìm thấy người 0,003.
- Ở mức 320 px, người nhìn vẫn nhận ra công nhân và mũ.
- Bộ giám sát chất lượng đã cảnh báo được (99–100%), nhưng **mô hình vẫn không dùng được** ở các điều kiện này.

**Việc cần làm:**
- [ ] Huấn luyện v0.3 với tăng cường dữ liệu: thu nhỏ ngẫu nhiên (cạnh dài 240–640 px) rồi phóng lại, JPEG chất lượng 10–60, nhiễu Gauss, mờ chuyển động.
- [ ] Chạy lại `robustness.py` và so ghép cặp v0.3 với v0.2.
- [ ] Ghi khuyến nghị lắp đặt vào README / model card: luồng camera ≥ 720p, bitrate ≥ 2 Mbps.

**Xong khi:** ở mức 480 px + JPEG 30, mAP50 giảm ≤ 15% và tìm thấy người ≥ 0,80; mAP trên ảnh gốc không giảm có ý nghĩa.

## 3. [#48](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/48) · Mũ thường bị coi là mũ bảo hộ: bỏ sót 15,6%

**Nhãn:** `bias` · **Ưu tiên:** P1

**Phát hiện (mục 2):**
- Người đội mũ lưỡi trai, mũ len hoặc mũ vải bị bỏ sót **15,6%** [8,5; 29,6].
- Người đầu trần chỉ bị bỏ sót 0,1%.
- Nếu chỉ dùng detector thì tỷ lệ này là 8,5%. Head-check ở ngưỡng 0,30 dễ coi mũ thường là mũ bảo hộ.

**Việc cần làm:**
- [ ] Thêm ≥ 300 ảnh vùng đầu đội mũ thường vào lớp `no_helmet` của head-check, nguồn SH17-train cùng ảnh công khai có giấy phép.
- [ ] Huấn luyện lại head-check, chạy lại `subgroups.py analyse`.

**Xong khi:** tỷ lệ bỏ sót nhóm mũ thường ≤ 5% (CI), các nhóm khác không xấu đi.

## 4. [#49](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/49) · Người ở xa được bảo vệ kém: sensitivity 0,858

**Nhãn:** `bias` · **Ưu tiên:** P2

**Phát hiện (mục 2):**
- Với đầu < 24 px, sensitivity chỉ đạt 0,858, so với 0,992 ở đầu lớn. Chỉ dùng detector thì đạt 0,972.
- Ngưỡng 80 px đã chặn báo nhầm ở người quá xa, nhưng 4,7% vi phạm ở rất xa không còn được cảnh báo về đồ bảo hộ.
- Kết hợp theo kích thước đầu đã giảm được bỏ sót trên test, nhưng không thắng trên val.

**Việc cần làm:**
- [ ] Mở rộng val có nhiều người ở xa, rồi chọn ngưỡng có **ràng buộc sensitivity cho từng nhóm kích thước**.
- [ ] Ghi vào model card: khoảng cách hoặc kích thước tối thiểu để hệ thống kiểm tra đồ bảo hộ.

## 5. [#50](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/50) · Mũ tối: chưa đủ mẫu để kết luận, xu hướng kém hơn

**Nhãn:** `bias` `data` · **Ưu tiên:** P2

**Phát hiện:**
- Mũ tối được nhận đúng 0,885 [0,739; 1,000], so với mũ sáng 0,974. Chỉ có 26 mẫu.
- Báo nhầm trên video thật có trường hợp mũ tối nhìn từ phía sau.
- Lỗi demo A3 cũng là mũ đen.

**Việc cần làm:**
- [ ] Thu ≥ 100 ảnh vùng đầu đội mũ tối (đen, xanh đậm) để đo có ý nghĩa thống kê.
- [ ] Tăng cường dữ liệu bằng giảm sáng, đổi màu vùng mũ khi huấn luyện head-check.

## 6. [#51](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/51) · Độ tin cậy hiển thị sai ở vùng thấp sau temperature scaling

**Nhãn:** `ui` · **Ưu tiên:** P2

**Phát hiện (mục 5):**
- Temperature scaling (T = 0,40) làm điểm thô 0,35 hiển thị thành 0,18, trong khi tỷ lệ đúng thực tế khoảng 0,45–0,68 (reliability diagram A5).
- Hệ quả: quá nhiều cảnh báo bị gắn nhãn "cần người xem".

**Việc cần làm:**
- [ ] Thử hiệu chỉnh isotonic hoặc histogram binning, fit trên val; so sánh ECE với temperature scaling.
- [ ] Đối chiếu với kết quả user test (nhiệm vụ 5: người dùng hiểu "tin cậy 0,6" thế nào).

## 7. [#52](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/52) · Nhãn SH17-test nhiễu: ~5% đầu "không mũ" thật ra có mũ

**Nhãn:** `data` · **Ưu tiên:** P2

**Phát hiện (mục 2):**
- 12 / 259 đầu "không mũ" đã gán nhãn thật ra đang đội mũ bảo hộ.
- 10 / 47 "ca bỏ sót" của cấu hình A5 là lỗi nhãn.

**Việc cần làm:**
- [ ] Rà lại toàn bộ đầu `no_helmet` mà hệ thống nói "có mũ" trên SH17-test (khoảng 50 ca), sửa nhãn trong bản chuyển đổi.
- [ ] Báo cáo lại sensitivity với nhãn đã sửa, giữ cả số cũ để so sánh.

## 8. [#53](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/53) · Chọn tiêu chí ngưỡng cuối (điểm hay cận dưới CI) cùng v0.3

**Nhãn:** `false-alarm` `bias` · **Ưu tiên:** P1

**Phát hiện (mục 5):** tiêu chí cận dưới CI chọn head-check 0,70. Trên test, bỏ sót giảm từ 47 xuống 25 nhưng báo nhầm tăng từ 8 lên 20. Hiện đang giữ tiêu chí điểm (head-check 0,30), vì báo nhầm là vấn đề lớn nhất.

**Việc cần làm:**
- [ ] Sau khi có v0.3 (issue 1–3), chạy lại `thresholds.py` với cả hai tiêu chí.
- [ ] Chọn theo **ngân sách báo nhầm đo trên video** (issue 1), ghi lý do vào `docs/benchmark.md` và model card.

## 9. [#54](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/54) · Kiểm chứng tự kết nối lại và độ trễ giải mã với camera IP thật

**Nhãn:** `stability` · **Ưu tiên:** P2

**Phát hiện (mục 4):** tự kết nối lại và xử lý khung hỏng mới chỉ được test bằng camera giả lập. Benchmark A5 cũng chưa tính thời gian giải mã video.

**Việc cần làm:**
- [ ] Dùng điện thoại làm camera IP (ứng dụng RTSP / IP Webcam), rút wifi giữa chừng, rồi đo thời gian kết nối lại.
- [ ] Đo thời gian giải mã luồng 720p / 1080p, cộng vào độ trễ end-to-end.
