# Phase 5 – Xử lý các issue còn mở (#46, #49, #50, #51, #52, #54)

> Cấu hình v1.0: v0.3-s + head-check v2, ngưỡng 0,70 ([p5-v03.md](p5-v03.md)).
> **Quy ước:**
> - Mọi CI là 95%, bootstrap theo ảnh.
> - Không chọn hay chỉnh gì dựa trên SH17-test; tập này chỉ dùng để báo cáo.

## Tóm tắt

| Issue | Kết quả | Trạng thái |
|---|---|---|
| **#52** Nhãn SH17-test nhiễu | Đã xem toàn bộ 69 đầu "không mũ" mà ít nhất một cấu hình nói "có mũ". Sửa **11** nhãn; báo cáo cả số cũ lẫn số mới | **Đóng** |
| **#51** Độ tin cậy hiển thị sai ở vùng thấp | Detector chuyển sang **isotonic** fit trên val: ECE **0,085 → 0,020**, so với temperature 0,031. Điểm thô 0,35 hiển thị 0,42 thay vì 0,18. Head-check: fit lại T cho v2 | **Đóng** |
| **#49** Người ở xa | Đầu < 24 px: sensitivity test 0,858 → 0,953, val 0,891. Kích thước tối thiểu đã ghi trong model card. Chưa đủ mẫu val để chọn ngưỡng theo nhóm | **Đóng**, phần còn lại chuyển vào hướng phát triển |
| **#54** Camera IP thật | Thêm timeout mở / đọc 5 giây cho luồng mạng: giả lập rớt mạng thì phát hiện sau 5 giây thay vì đứng hình. Script `camera_check.py` sẵn sàng | Chờ đo bằng điện thoại |
| **#50** Mũ tối | Dữ liệu head-check v3: 219 mũ tối thật × 2, cộng làm tối toàn ảnh cân bằng hai lớp | Chờ huấn luyện v3 |
| **#46** Báo nhầm | Thêm `--debounce` để đo đánh đổi. Điều kiện đóng cần video camera cố định ≥ 1 giờ, hiện chưa có | **Mở** (ghi trong model card) |

## 1. #52 – Sửa nhãn SH17-test

**Cách làm:**
- Lấy hợp của các đầu "không mũ" bị hệ thống coi là "có mũ" theo 4 cấu hình: v0.2 + v1 ở 0,30; v0.3 + v2 ở 0,70; và chỉ detector, cả v0.2 lẫn v0.3. Tổng **69 đầu**.
- 61 đầu đã gán nhãn ở A6. 8 đầu mới được xem bằng mắt: cả 8 đúng là không đội mũ bảo hộ (5 mũ lưỡi trai / len, 1 đầu trần, 2 không rõ).
- Trong 12 ca "thật ra đang đội mũ bảo hộ" tìm được ở A6, có **11 ca nhìn rõ vỏ mũ** nên được sửa. Ca còn lại nhìn từ phía sau giống mũ lưỡi trai, nên giữ nhãn cũ.

**Cách lưu:**
- Không sửa file dữ liệu gốc. Danh sách nằm ở [`configs/data/sh17-test-label-fixes.csv`](../../configs/data/sh17-test-label-fixes.csv), gồm tên ảnh, hộp đầu và ghi chú; không có ảnh.
- Khi đánh giá, `data/label_fixes.py` đổi nhãn trong bộ nhớ.

| Cấu hình | Nhãn | Đầu không mũ / có mũ | Sensitivity [CI] | Specificity [CI] | Bỏ sót | Báo nhầm |
|---|---|---|---|---|---|---|
| v0.2 + head-check v1, 0,30 (A5) | gốc | 2239 / 107 | 0,979 [0,971; 0,986] | 0,925 [0,870; 0,968] | 47 | 8 |
| | **đã sửa** | 2228 / 118 | 0,983 [0,975; 0,989] | 0,915 [0,863; 0,957] | 38 | 10 |
| **v0.3 + head-check v2, 0,70 (v1.0)** | gốc | 2239 / 107 | 0,992 [0,988; 0,996] | 0,888 [0,832; 0,941] | 18 | 12 |
| | **đã sửa** | 2228 / 118 | **0,995** [0,991; 0,997] | **0,856** [0,796; 0,914] | 12 | 17 |

**Diễn giải:**
- Với nhãn đã sửa, v1.0 bỏ sót ít hơn nữa (12 ca), nhưng **specificity giảm** từ 0,888 xuống 0,856.
- Lý do: trong 11 người thật ra đang đội mũ, v1.0 gọi 5 người là "không mũ". Với nhãn gốc, 5 ca này bị tính là "phát hiện đúng"; với nhãn đã sửa, chúng là báo nhầm.
- Kết luận: nhãn nhiễu đã làm **số báo nhầm thật của v1.0 trông thấp hơn thực tế**. Model card dùng cả hai bộ số.

## 2. #51 – Hiệu chỉnh độ tin cậy hiển thị

**Vấn đề (A5):**
- Temperature scaling chỉ có một tham số. Detector thiếu tự tin ở vùng cao, nhưng ở vùng thấp lại gần đúng, nên T = 0,40 kéo vùng thấp xuống quá mức: điểm thô 0,35 hiển thị 0,18, trong khi thực tế khoảng 50% số hộp ở mức này là đúng.
- Bản cũ còn fit trên val công trường, khác miền với test nhà máy.

**Cách làm:**
- Fit trên **val chính thức** (Construction-PPE val + SH17 val, 3.396 hộp có conf ≥ 0,25). Để có dữ liệu này, mình đã thu dự đoán của v0.3 trên val SH17 bằng `configs/data/sh17-val.yaml`.
- So sánh temperature với isotonic (PAV, mỗi khối ≥ 50 mẫu để không học thuộc nhiễu ở hai đầu). Đánh giá trên SH17-test.

| Mô hình | ECE gốc | Temperature (T fit trên val) | **Isotonic** |
|---|---|---|---|
| Detector v0.3-s PyTorch | 0,085 [0,076; 0,093] | 0,031 [0,023; 0,040] (T = 0,67) | **0,020** [0,015; 0,028] |
| Detector v0.3-s INT8 | 0,077 [0,068; 0,085] | 0,032 [0,023; 0,040] (T = 0,71) | **0,020** [0,014; 0,029] |
| Head-check v2 PyTorch | 0,008 [0,005; 0,013] | 0,008 [0,005; 0,013] (T = 2,03) | – |

**Ở vùng thấp** (conf < 0,6), độ lệch giữa tỷ lệ đúng và độ tin cậy hiển thị:

| Cách hiển thị | Độ lệch |
|---|---|
| Điểm thô | 0,16 |
| Temperature | 0,19 (tệ hơn cả điểm thô) |
| **Isotonic** | **0,08** |

**Áp dụng:**
- Bảng hiển thị nằm trong [`configs/calibration.json`](../../configs/calibration.json): detector dùng isotonic, head-check dùng T = 2,03 fit lại trên val v2.
- Chỉ việc **hiển thị** thay đổi. Mọi ngưỡng quyết định vẫn dùng điểm thô, nên độ chính xác không đổi.

**Một chỗ issue #51 mô tả chưa đúng:**
- Temperature scaling **không** làm thay đổi số hộp bị gắn "cần người xem", vì ngưỡng 0,5 luôn ứng với điểm thô 0,5, dù T bằng bao nhiêu.
- Isotonic thì có: tỷ lệ hộp bị gắn cờ giảm từ 6,7% xuống 5,0%.

Head-check vốn đã hiệu chỉnh tốt: ECE 0,008, giống hệt sau khi áp T. T = 2,03 fit trên val được giữ theo đúng quy trình; trên test nó không tốt hơn mà cũng không tệ hơn điểm thô.

## 3. #49 – Người ở xa

Sensitivity theo kích thước đầu ở ngưỡng 0,70:

| Kích thước đầu | Val (số đầu không mũ) | Test |
|---|---|---|
| < 24 px | 0,891 [0,775; 0,974] (46) | **0,953** [0,899; 0,991] |
| 24–63 px | 0,914 [0,826; 0,981] (58) | 0,979 [0,960; 0,995] |
| ≥ 64 px | 0,993 [0,976; 1,000] (137) | 0,996 [0,993; 0,998] |

- So với khi mở issue, nhóm đầu nhỏ trên test tăng từ 0,858 lên 0,953.
- **Chọn ngưỡng có ràng buộc riêng cho từng nhóm** sẽ cần tăng ngưỡng lên 0,80. Nhưng val chỉ có 46 đầu nhỏ (CI rộng 0,78–0,97) và issue không đặt trước mức sensitivity cho từng nhóm, nên mình không đổi ngưỡng.
- Kích thước tối thiểu để kiểm tra đồ bảo hộ (người cao ≥ 80 px ở thang 640, tức đầu khoảng 12 px) đã ghi trong model card.
- Việc mở rộng val có nhiều người ở xa được chuyển vào hướng phát triển.

## 4. #54 – Camera IP: timeout và đo thật

**Thay đổi:** `FrameSource` mở luồng mạng với `CAP_PROP_OPEN_TIMEOUT_MSEC` và `CAP_PROP_READ_TIMEOUT_MSEC` bằng 5 giây (tham số `timeout_ms`).

**Giả lập trên máy:** luồng MJPEG 1280×720, 25 FPS (`camera_check.py`).

| Tình huống | Không có timeout | **Timeout 5 giây** |
|---|---|---|
| Luồng **ngừng gửi** 15 giây, kết nối vẫn mở (giống rớt wifi) | Lệnh đọc treo 15 giây: màn hình **đứng hình, không báo gì** | Báo **mất tín hiệu sau 5,0 giây**; có lại khung sau 6,1 giây |
| Server tắt hẳn 8 giây | – | Phát hiện ngay; mỗi lần thử mở lại treo tối đa 5 giây; có lại khung sau 8,6 giây |

- Giải mã khung 720p MJPEG mất p50 1,8 ms, p95 3,5 ms.
- Thời gian `grab` khoảng 42 ms chủ yếu là chờ khung tiếp theo (25 FPS ≈ 40 ms), không phải chi phí xử lý.

**Còn lại:** đo bằng điện thoại thật qua wifi:
```bash
python -m src.safesight.camera_check --source http://<ip-điện-thoại>:8080/video --seconds 120
```
Kết quả sẽ được thêm vào đây.

## 5. #50 – Mũ tối: head-check v3

**Dữ liệu (`data/make_dark_helmets.py`), chỉ ở split train:**
- 219 mũ tối thật (độ sáng nửa trên vùng đầu < 110) được nhân thêm 2 bản.
- 300 ảnh có mũ và 300 ảnh không mũ được **làm tối toàn ảnh**. Số lượng bằng nhau ở hai lớp để mô hình không học được kiểu "ảnh tối = có mũ".

**Đã thử và bỏ:** làm tối riêng vùng vỏ mũ, lần lượt bằng elip cố định và bằng mặt nạ theo màu. Không có phân vùng mũ thật, nên ảnh giả có quầng tối quanh đầu hoặc vỏ mũ bị loang lổ từng mảng; mô hình có thể học thuộc các dấu vết này.

**Tiêu chí đặt trước khi xem kết quả.** Head-check v3 chỉ thay v2 nếu đạt **cả ba** điều kiện:
1. Theo cùng tiêu chí ngưỡng trên val, có ngưỡng đạt sensitivity ≥ 0,95.
2. Nhóm mũ tối (val + test, 26 đầu) nhận đúng cao hơn v2 (0,769).
3. Tỷ lệ bỏ sót nhóm mũ thường ≤ 5% (giữ được kết quả #48).

Nếu không đạt, giữ v2 và ghi kết quả vào model card.

## 6. #46 – Báo nhầm

- Đã thêm `false_alarms.py --debounce N M` để đo đánh đổi. Bộ lọc 8/12 khung làm cảnh báo bật sau khoảng 0,32 giây ở 25 FPS (5/8 là 0,20 giây), vẫn trong KPI ≤ 1 giây.
- 13 clip (137 giây) là chính bộ dữ liệu đang dùng để báo cáo báo nhầm. Vì vậy kết quả debounce **chỉ để tham khảo, không dùng để chọn cấu hình**; nếu không sẽ là chọn trên test.
- **Điều kiện đóng issue** là video camera cố định ≥ 1 giờ. Đến Demo Day nhóm không có video loại này, nên #46 vẫn **mở** và là giới hạn số 1 trong model card.
