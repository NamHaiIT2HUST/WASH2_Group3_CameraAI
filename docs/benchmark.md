# A5 – Tối ưu edge & benchmark

> SafeSight Edge · WASH 2 · Nhóm 3 – Camera AI. Mọi con số tái lập được bằng các lệnh ở mục 8; mọi run được ghi trong MLflow (experiment `safesight-a5`).

## Tóm tắt

| Câu hỏi | Trả lời |
|---|---|
| Lượng tử hóa INT8 mất bao nhiêu độ chính xác? | **Không mất có ý nghĩa**: mAP50 SH17-test −0,006 [−0,017; +0,004] (v0.2-s), −0,007 [−0,018; +0,001] (v0.2-n), CI ghép cặp |
| Cấu hình cho thiết bị biên (4 nhân) | **OpenVINO INT8 v0.2-n**: p50 30,7 ms · p95 36,7 ms · **32 FPS** · 3,3 MB · mAP50 0,576 |
| Cấu hình cho demo laptop | **OpenVINO INT8 v0.2-s trên CPU**: p50 40,9 ms · 22 FPS · mAP50 0,631. GPU không nhanh hơn đáng kể (31 FPS) |
| Ngưỡng cảnh báo thiếu mũ | Chọn trên val theo tiêu chí định trước → **head-check, ngưỡng 0,30**: test sensitivity 0,979 [0,971; 0,986], specificity 0,925 [0,870; 0,968] |
| Độ tin cậy có đáng tin không? | Head-check: tốt (ECE 0,007). Detector: **thiếu tự tin** (T = 0,40), temperature scaling giảm ECE 0,088 → 0,049; INT8 không làm xấu calibration |
| Nút thắt thật sự | **Khâu vẽ khung hình** (28 ms trên khung 1080p), không phải mô hình → tối ưu còn 8 ms |

## 1. Định nghĩa metric

| Metric | Định nghĩa | Dùng ở |
|---|---|---|
| **AP50 / mAP50** | Diện tích dưới đường precision–recall kiểu COCO 101 điểm, khớp dự đoán với nhãn cùng lớp ở IoU ≥ 0,5 (tham lam theo độ tin cậy). mAP50 = trung bình các lớp có nhãn | Mục 2 |
| **Sensitivity** | Trong các đầu **không đội mũ**, tỷ lệ bị cảnh báo (TP / (TP + FN)). Lớp dương = vi phạm | Mục 4 |
| **Specificity** | Trong các đầu **có đội mũ**, tỷ lệ không bị cảnh báo (TN / (TN + FP)) | Mục 4 |
| **ECE** | Expected Calibration Error, 10 bin đều: Σ (n_bin / N) · \|tỷ lệ đúng − độ tin cậy TB\| | Mục 5 |
| **Độ trễ end-to-end** | Đồng hồ thật từ khi có khung hình trong RAM đến khi khung hình đã vẽ xong: detector (tiền xử lý + mô hình + hậu xử lý) → head-check → luật → làm mờ + vẽ | Mục 3 |
| **p50 / p95 / FPS** | Trung vị / phân vị 95 của độ trễ trên 200 khung đo; FPS = 1000 / độ trễ trung bình | Mục 3 |
| **CI 95%** | Bootstrap 1.000 lần **theo ảnh** (lấy lại ảnh có hoàn lại, giữ nguyên mọi hộp / đầu trong ảnh), khoảng percentile 2,5–97,5 | Mọi bảng |
| **Hiệu ghép cặp** | Hai mô hình được tính trên **cùng** mẫu ảnh lấy lại ở mỗi lần bootstrap → CI của hiệu số, hẹp hơn nhiều so với so hai CI riêng | Mục 2 |

**Tập dữ liệu:** SH17-test = 1.644 ảnh nhà máy của 201 nhiếp ảnh gia chưa thấy khi huấn luyện (chỉ có nhãn Person, helmet, no_helmet, vest, gloves). Construction-PPE val = 200 ảnh công trường, 12 lớp. **Không tham số nào được chọn trên SH17-test.**

**Kiểm chứng bộ đo** (`metrics.py`) so với Ultralytics `val` trên v0.2-s: SH17-test 0,637 so với 0,634; Construction-PPE 0,790 so với 0,803. Chênh lệch nhỏ do tiền xử lý (letterbox của predict so với rect batch của val); mọi định dạng đi qua cùng bộ đo nên so sánh công bằng.

## 2. Độ chính xác theo định dạng

mAP50 [CI 95%]:

| Mô hình | Định dạng | Kích thước | SH17-test (nhà máy) | Construction-PPE val |
|---|---|---|---|---|
| v0.2-s | PyTorch FP32 | 20,3 MB | 0,637 [0,569; 0,734] | 0,790 [0,756; 0,828] |
| v0.2-s | ONNX FP32 | 38,2 MB | 0,637 [0,568; 0,734] | 0,792 [0,758; 0,829] |
| v0.2-s | OpenVINO FP32 | 38,4 MB | 0,637 [0,568; 0,734] | 0,792 [0,758; 0,829] |
| v0.2-s | **OpenVINO INT8** | **10,5 MB** | **0,631 [0,561; 0,725]** | **0,794 [0,761; 0,833]** |
| v0.2-n | PyTorch FP32 | 5,5 MB | 0,583 [0,519; 0,678] | 0,742 [0,705; 0,780] |
| v0.2-n | ONNX FP32 | 9,9 MB | 0,585 [0,522; 0,679] | 0,737 [0,701; 0,776] |
| v0.2-n | OpenVINO FP32 | 10,0 MB | 0,585 [0,522; 0,679] | 0,737 [0,701; 0,776] |
| v0.2-n | **OpenVINO INT8** | **3,3 MB** | **0,576 [0,514; 0,667]** | **0,738 [0,703; 0,778]** |

Hiệu ghép cặp trên SH17-test:

| So sánh | Δ mAP50 [CI 95%] | Kết luận |
|---|---|---|
| INT8 − PyTorch (v0.2-s) | −0,006 [−0,017; +0,004] | Không khác biệt có ý nghĩa; mất tối đa ~0,02 |
| INT8 − PyTorch (v0.2-n) | −0,007 [−0,018; +0,001] | Không khác biệt có ý nghĩa |
| ONNX − PyTorch (v0.2-s) | −0,001 [−0,004; +0,003] | Như nhau (khác biệt số học) |
| v0.2-n − v0.2-s | **−0,055 [−0,087; −0,034]** | Bản `n` kém thật sự trên ảnh nhà máy |

- INT8 hiệu chuẩn trên ~300 ảnh **val** (Construction-PPE val + SH17 val theo nhiếp ảnh gia), không dùng test.
- CI trên SH17-test rộng (±0,07) chủ yếu do lớp `vest` chỉ xuất hiện trong 28 ảnh (AP 0,31 [0,14; 0,65]). Lớp quan trọng nhất `no_helmet` hẹp hơn nhiều: 0,903 [0,860; 0,940].
- Mất mát của INT8 tập trung ở `gloves` (0,489 → 0,476) và `helmet` (0,582 → 0,572); `no_helmet` không đổi (0,903 → 0,906).

## 3. Độ trễ theo định dạng × thiết bị

**Phương pháp** (`benchmark.py`, `configs/benchmark.yaml`):
- 220 khung đầu của video Pexels 1920×1080 (công nhân ở công trường, giống camera thật), nạp sẵn vào RAM; **20 khung warm-up + 200 khung đo**; batch 1; **imgsz 640 cho mọi cấu hình**.
- Đo **end-to-end** từng khung, kèm thời gian từng giai đoạn. Head-check luôn dùng cùng định dạng với detector.
- **Mỗi cấu hình chạy trong một tiến trình Python mới** (không thừa hưởng nhóm luồng / CUDA của cấu hình trước).
- "4 nhân" = giới hạn tiến trình vào 4 nhân vật lý bằng CPU affinity ngay khi khởi động + số luồng PyTorch / ONNX Runtime = 4. Đây là **proxy cho Raspberry Pi 5 (4 nhân Cortex-A76)**, không phải số đo trên Pi.
- Máy: Intel Core thế hệ 10 (6 nhân / 12 luồng), 34 GB RAM, GPU Quadro RTX 3000 6 GB, Windows 11.

| Cấu hình | Thiết bị | mAP50 SH17 | MB | **p50 (ms)** | **p95 (ms)** | **FPS** | Detector p50 | Head-check p50 | Vẽ p50 | CPU % máy |
|---|---|---|---|---|---|---|---|---|---|---|
| v0.2-s PyTorch | GPU | 0,637 | 20,3 | 32,1 | 35,6 | 31,5 | 16,7 | 7,2 | 7,2 | 8 |
| v0.2-n PyTorch | GPU | 0,583 | 5,5 | 31,7 | 35,4 | 31,6 | 17,0 | 7,2 | 7,0 | 8 |
| v0.2-s PyTorch | CPU 12 luồng | 0,637 | 20,3 | 82,4 | 97,7 | 11,9 | 66,1 | 7,3 | 9,0 | 65 |
| v0.2-s ONNX | CPU 12 luồng | 0,637 | 38,2 | 100,7 | 132,5 | 9,6 | 86,0 | 3,2 | 9,2 | 78 |
| v0.2-s OpenVINO FP32 | CPU 12 luồng | 0,637 | 38,4 | 70,2 | 106,4 | 12,8 | 59,9 | 2,9 | 7,2 | 41 |
| **v0.2-s OpenVINO INT8** | CPU 12 luồng | 0,631 | 10,5 | **40,9** | **60,6** | **22,1** | 31,4 | 2,4 | 6,1 | 39 |
| v0.2-n PyTorch | CPU 12 luồng | 0,583 | 5,5 | 47,5 | 57,0 | 20,8 | 32,9 | 6,8 | 7,7 | 65 |
| v0.2-n ONNX | CPU 12 luồng | 0,585 | 9,9 | 46,1 | 70,8 | 20,4 | 32,3 | 3,5 | 9,1 | 91 |
| v0.2-n OpenVINO FP32 | CPU 12 luồng | 0,585 | 10,0 | 33,1 | 44,0 | 29,1 | 23,5 | 2,7 | 7,1 | 34 |
| **v0.2-n OpenVINO INT8** | CPU 12 luồng | 0,576 | 3,3 | **25,1** | **29,7** | **39,4** | 14,3 | 2,4 | 7,1 | 31 |
| v0.2-s OpenVINO FP32 | **CPU 4 nhân** | 0,637 | 38,4 | 106,5 | 138,0 | 9,0 | 94,8 | 3,1 | 7,3 | 31 |
| v0.2-s OpenVINO INT8 | **CPU 4 nhân** | 0,631 | 10,5 | 63,7 | 84,7 | 14,9 | 53,7 | 2,8 | 6,5 | 30 |
| v0.2-n PyTorch | **CPU 4 nhân** | 0,583 | 5,5 | 47,9 | 56,3 | 20,5 | 30,3 | 10,1 | 7,0 | 31 |
| v0.2-n ONNX ⚠ | **CPU 4 nhân** | 0,585 | 9,9 | 98,6 | 131,1 | 10,0 | 86,8 | 3,2 | 7,2 | 33 |
| v0.2-n OpenVINO FP32 | **CPU 4 nhân** | 0,585 | 10,0 | 39,8 | 51,2 | 24,2 | 29,1 | 2,8 | 7,1 | 28 |
| **v0.2-n OpenVINO INT8** | **CPU 4 nhân** | 0,576 | 3,3 | **30,7** | **36,7** | **32,1** | 20,3 | 2,5 | 7,0 | 27 |

⚠ ONNX Runtime ở chế độ 4 nhân chậm bất thường trên Windows (ONNX Runtime tự gắn luồng vào các nhân cố định, xung đột với affinity) – không dùng để kết luận.

**Đọc bảng:**
- **INT8 nhanh gấp ~1,6–1,9 lần FP32** trên cùng CPU (detector s: 59,9 → 31,4 ms; n: 23,5 → 14,3 ms) và nhỏ đi 3–3,7 lần (OpenVINO FP32 → INT8), với mất mát độ chính xác không có ý nghĩa (mục 2).
- **OpenVINO nhanh hơn PyTorch / ONNX Runtime trên CPU Intel** ở cùng độ chính xác (s FP32: 59,9 so với 66,1 / 86,0 ms) và dùng ít CPU hơn (41% so với 65–78% máy).
- **GPU laptop không đáng kể hơn CPU INT8**: suy luận GPU ~13 ms cho cả `s` lẫn `n` (batch 1 bị giới hạn bởi chi phí khởi chạy kernel, không phải tính toán), trong khi n-INT8 CPU suy luận 10 ms. Thiết bị biên không cần GPU rời.
- **Từ 12 luồng xuống 4 nhân**, n-INT8 chỉ chậm 22% (25,1 → 30,7 ms) còn s-INT8 chậm 56% (40,9 → 63,7 ms): mô hình lớn nhạy với số nhân hơn.
- p95 của cấu hình 12 luồng giãn hơn (s-INT8: p95 / p50 = 1,48) so với 4 nhân (1,33) – nhiễu lập lịch khi dùng chung CPU với hệ điều hành.

### 3.1 Tối ưu pipeline: nút thắt là khâu vẽ

Lần đo đầu cho thấy khâu **vẽ khung hình** mất 26–30 ms ở mọi cấu hình – lớn hơn cả mô hình n-INT8 (18 ms). Phân tích (cProfile): vẽ chữ tiếng Việt bằng Pillow phải chuyển **cả khung 1080p** sang Pillow và vẽ lại font ở mọi khung.

| | Trước | Sau | Cách làm |
|---|---|---|---|
| Vẽ khung hình (1080p) | 28,7 ms | **8,2 ms** | Chỉ chuyển mảnh ảnh quanh từng dòng chữ; cache ảnh chữ (nhãn lặp lại giữa các khung); tô vùng chỉ trong hình chữ nhật bao quanh |
| n-INT8, cả pipeline, 12 luồng | 49,3 ms (20 FPS) | **25,1 ms (39 FPS)** | |

Lần đo đầu cũng chạy mọi cấu hình trong **một tiến trình**, làm ONNX / PyTorch 4 nhân thừa hưởng nhóm luồng 12 luồng (head-check PyTorch 40 ms thay vì ~10 ms) và RAM bị cộng thư viện CUDA → đã chuyển sang mỗi cấu hình một tiến trình (bảng trên là lần đo sau khi sửa).

## 4. Ngưỡng cảnh báo thiếu mũ có biện luận

**Đơn vị:** từng đầu có nhãn; lớp dương = không đội mũ. **Ba tham số chọn cùng lúc** (`thresholds.py`): ngưỡng detector `t_det` (0,25–0,60), ngưỡng head-check `t_head` (0,30–0,80), luật kết hợp (`detector` / `override` = chỉ head-check / `and` / `or`) – 100 cấu hình.

**Tập val sạch với cả hai mô hình:** Construction-PPE val (detector không học, chỉ dùng chọn epoch; head-check không học) + 60 ảnh SH17 vừa thuộc val theo nhiếp ảnh gia của detector vừa thuộc val của head-check → **260 ảnh, 546 đầu (241 không mũ, 305 có mũ)**.

**Tiêu chí (định trước khi nhìn test): tối đa specificity với điều kiện sensitivity ≥ 0,95.** Lý do: bỏ sót một người không đội mũ có thể dẫn tới chấn thương đầu; một lần báo nhầm chỉ tốn vài giây của cán bộ an toàn và còn bị lọc bởi bộ lọc theo đợt (5/8 khung) cùng nút bác bỏ trên dashboard.

| Cấu hình | Val sensitivity | Val specificity | **Test sensitivity [CI 95%]** | **Test specificity [CI 95%]** | Bỏ sót | Báo nhầm |
|---|---|---|---|---|---|---|
| **Đã chọn: head-check, t_head 0,30** | 0,950 [0,918; 0,980] | 0,984 | **0,979 [0,971; 0,986]** | **0,925 [0,870; 0,968]** | 47 | 8 |
| Head-check INT8, cùng ngưỡng | – | – | 0,981 [0,973; 0,988] | 0,907 [0,848; 0,952] | 43 | 10 |
| Ưu tiên an toàn: and · t_det 0,30 · t_head 0,35 | 0,992 [0,979; 1,000] | 0,895 | 0,995 [0,992; 0,998] | 0,794 [0,709; 0,878] | 11 | 22 |
| Mặc định A4: and · t_det 0,35 · t_head 0,50 | 0,992 | 0,889 | 0,996 [0,993; 0,998] | 0,776 [0,687; 0,860] | 9 | 24 |
| Chỉ detector, t_det 0,25 (tốt nhất trên val) | 0,950 | 0,902 | 0,990 [0,985; 0,994] | 0,841 [0,760; 0,919] | 23 | 17 |

**Thảo luận:**
- Cấu hình được chọn giảm báo nhầm 3 lần so với mặc định A4 (24 → 8) và vẫn đạt sensitivity ≥ 0,95 trên test.
- **Điểm yếu:** sensitivity trên val vừa đúng 0,950, cận dưới CI 0,918 < 0,95 – điều kiện được thỏa không có biên an toàn. Trên test cấu hình này bỏ sót nhiều hơn "chỉ detector" (47 so với 22). Không đổi tiêu chí sau khi xem test (sẽ là chọn trên test); **bài học thiết kế**: lần sau dùng điều kiện "cận dưới CI 95% của sensitivity ≥ 0,95".
- Ngưỡng là **lựa chọn vận hành**: `detect.py` mặc định dùng cấu hình đã chọn; khu vực nguy hiểm cao có thể chuyển sang cấu hình ưu tiên an toàn (`--head-mode and --head-threshold 0.35 --conf 0.30`). Mặt Pareto đầy đủ: `runs/eval/a5-thresholds/thresholds.md`.
- Ngân sách "≤ 2 báo động giả / giờ / camera" **chưa đo được** vì chưa có video dài có nhãn; specificity theo đầu là proxy. Đo trên video 30 phút ở Phase 4 (A6).
- Test có 2.239 đầu không mũ nhưng chỉ 107 đầu có mũ → CI specificity rộng (±0,05); val cân bằng hơn (305 đầu có mũ) nên phù hợp để chọn ngưỡng.

## 5. Hiệu chỉnh độ tin cậy

`calibration.py`: ECE 10 bin, CI 95% bootstrap theo ảnh; temperature scaling p' = sigmoid(logit(p) / T), **T chọn trên val** (tối thiểu NLL), đánh giá trên SH17-test.

| Mô hình | T | ECE test – gốc [CI 95%] | ECE test – sau temperature [CI 95%] | Mẫu |
|---|---|---|---|---|
| Head-check PyTorch | 1,21 | 0,007 [0,004; 0,014] | 0,004 [0,002; 0,011] | 2.346 đầu |
| Head-check INT8 | 1,21 | 0,008 [0,004; 0,014] | 0,006 [0,003; 0,012] | 2.346 đầu |
| Detector v0.2-s PyTorch | 0,40 | 0,088 [0,080; 0,097] | **0,049 [0,042; 0,058]** | 5.167 hộp |
| Detector v0.2-s INT8 | 0,41 | 0,081 [0,072; 0,089] | **0,045 [0,038; 0,055]** | 5.147 hộp |

Detector: hộp `Person` / `helmet` / `no_helmet` có conf ≥ 0,25; "đúng" = khớp nhãn IoU ≥ 0,5; T fit trên Construction-PPE val.

![Reliability diagram detector](experiments/img/a5-reliability-detector.png)

![Reliability diagram head-check](experiments/img/a5-reliability-head.png)

**Thảo luận:**
- **Detector thiếu tự tin** (đường cong nằm trên đường chéo, T = 0,40 < 1): một hộp hiển thị "0,6" thực tế đúng ~72%. Temperature scaling giảm ECE gần một nửa. Đường sau hiệu chỉnh dao động ở bin giữa vì các bin đó còn ít mẫu (47–103 hộp).
- **Head-check gần như hiệu chỉnh tốt sẵn** (T = 1,21, hơi quá tự tin). ECE thấp một phần vì ~90% đầu test là ca dễ với độ tin cậy ~1,0 (95% đầu test là không đội mũ); các bin 0,5–0,8 chỉ có 5–30 mẫu nên phần đó của đường cong nhiễu – không kết luận được về vùng không chắc chắn.
- **INT8 không làm calibration xấu đi** (ECE detector 0,081 so với 0,088; head-check 0,008 so với 0,007) và cần cùng T.
- **Hệ quả cho sản phẩm:** độ tin cậy hiển thị trên giao diện là điểm số thô của detector, đang **thấp hơn** xác suất đúng thực tế. Bước tiếp theo: hiển thị độ tin cậy đã hiệu chỉnh (T = 0,40) cho cán bộ an toàn, giữ ngưỡng nội bộ theo điểm thô để không làm đổi mục 4. Nhãn "cần người xem" (< 0,5) hiện đang thận trọng hơn cần thiết.

## 6. Kết luận chọn cấu hình

| Mục đích | Cấu hình | Lý do (số liệu) |
|---|---|---|
| **Thiết bị biên** (Pi 5 / mini PC 4 nhân, không GPU) | **OpenVINO INT8 v0.2-n** + head-check INT8 (override, 0,30) | 32 FPS, p95 36,7 ms trên proxy 4 nhân – cấu hình duy nhất có dư địa cho CPU yếu hơn ~2–3 lần (Pi 5, ước lượng chưa kiểm chứng); 3,3 MB; mAP50 nhà máy 0,576 (kém `s` 0,055) |
| **Demo laptop / mini PC mạnh** | **OpenVINO INT8 v0.2-s** trên CPU | 22 FPS (p95 61 ms) với mAP50 cao nhất (0,631); không cần GPU |
| Có GPU sẵn | PyTorch v0.2-s trên GPU | 31 FPS, nhưng GPU chỉ nhanh hơn CPU INT8 ~1,4 lần – không đáng mua thêm GPU |
| Nếu có Hailo-8L | v0.2-s trên NPU | Mục tiêu tiếp theo khi mượn được phần cứng |

Cả ba đều thỏa KPI **≥ 15 FPS** và **độ trễ cảnh báo ≤ 1 giây** (bộ lọc 5/8 khung ở 22 FPS ≈ 0,23 giây + p95 khung 61 ms).

## 7. Giới hạn

1. **"4 nhân" là proxy**, không phải Raspberry Pi 5: kiến trúc ARM, xung nhịp và băng thông bộ nhớ khác. Cần đo trên thiết bị thật trước khi khẳng định KPI ≥ 15 FPS trên Pi.
2. Độ trễ đo trên **một video 1080p** với 1–3 người mỗi khung; head-check chạy một lần cho mỗi người nên cảnh đông người sẽ chậm hơn (chưa đo).
3. Khung hình nạp sẵn trong RAM → không gồm thời gian giải mã video / đọc camera (5–10 ms cho 1080p, phụ thuộc camera).
4. Một máy, một lần đo cho mỗi cấu hình; không đo nhiệt độ và tiêu thụ điện.
5. Ngưỡng (mục 4) chọn với biên an toàn bằng 0 trên val; báo động giả / giờ chưa đo.
6. SH17-test chỉ khác nhiếp ảnh gia, cùng nguồn Pexels với dữ liệu huấn luyện; độ bền với camera nhà máy thật đánh giá ở A6.

## 8. Tái lập

```bash
# Xuất mô hình (INT8 hiệu chuẩn trên val)
python -m src.safesight.export --weights models/v0.2-s.pt models/v0.2-n.pt
python -m src.safesight.export --weights models/head-check.pt --data data/raw/head-crops --imgsz 128

# Độ chính xác theo định dạng, CI 95% bootstrap theo ảnh (PyTorch trên GPU, bản xuất trên CPU; gộp một bảng)
python -m src.safesight.metrics --weights models/v0.2-s.pt models/v0.2-n.pt --data configs/data/sh17-cppe.yaml configs/data/construction-ppe.yaml --device 0 --out runs/eval/a5-accuracy --mlflow
python -m src.safesight.metrics --weights models/v0.2-s.onnx models/v0.2-s_openvino_model models/v0.2-s_int8_openvino_model models/v0.2-n.onnx models/v0.2-n_openvino_model models/v0.2-n_int8_openvino_model --data configs/data/sh17-cppe.yaml configs/data/construction-ppe.yaml --device cpu --out runs/eval/a5-accuracy --mlflow

# Độ trễ end-to-end (16 cấu hình, mỗi cấu hình một tiến trình)
python -m src.safesight.benchmark --config configs/benchmark.yaml --out runs/benchmark-v2 --mlflow

# Ngưỡng (chọn trên val, báo cáo trên test) và calibration
python -m src.safesight.thresholds --detector models/v0.2-s.pt --head models/head-check.pt --head-int8 models/head-check_int8_openvino_model --device 0 --out runs/eval/a5-thresholds --mlflow
python -m src.safesight.calibration
```

Hiệu ghép cặp ở mục 2: `src.safesight.metrics.paired_difference` trên các file `runs/eval/a5-accuracy/*.npz`.

## 9. Cập nhật v1.0 (Phase 5): v0.3-s + head-check v3

Cấu hình v1.0: **v0.3-s + head-check v3, override, ngưỡng 0,50** (detector chọn ở [p5-v03.md](experiments/p5-v03.md), head-check v3 ở [p5-issues.md](experiments/p5-issues.md) mục 5). Đo lại bằng đúng phương pháp mục 2–4. INT8 được hiệu chuẩn trên val: detector dùng `cppe-sh17.yaml`, head-check dùng `head-crops-v3`.

**Độ chính xác INT8 so với PyTorch** (hiệu ghép cặp, CI 95% bootstrap theo ảnh):

| Tập | mAP50 PyTorch | mAP50 INT8 | **Δ INT8 − PyTorch** [CI] |
|---|---|---|---|
| SH17 (1.644 ảnh) | 0,617 [0,550; 0,712] | 0,614 [0,548; 0,709] | −0,004 [−0,013; +0,008] |
| Construction-PPE val (200 ảnh) | 0,789 [0,756; 0,825] | 0,784 [0,751; 0,821] | −0,005 [−0,011; +0,002] |

Head-check INT8, cùng cấu hình đã chọn trên SH17-test (2.346 đầu):

| Head-check | Sensitivity [CI] | Specificity [CI] | Bỏ sót | Báo nhầm |
|---|---|---|---|---|
| **v3 PyTorch, 0,50 (v1.0)** | 0,987 [0,980; 0,992] | 0,897 [0,849; 0,943] | 30 | 11 |
| **v3 OpenVINO INT8, 0,50 (v1.0)** | 0,989 [0,983; 0,994] | 0,907 [0,860; 0,952] | 25 | 10 |
| v2 PyTorch, 0,70 | 0,992 [0,988; 0,996] | 0,888 [0,832; 0,941] | 18 | 12 |
| v2 OpenVINO INT8, 0,70 | 0,993 [0,990; 0,996] | 0,888 [0,831; 0,946] | 15 | 12 |

→ Lượng tử hóa INT8 **không làm giảm độ chính xác có ý nghĩa**, giống kết luận ở A5.

**Độ trễ end-to-end** (`configs/benchmark-v1.yaml`, cùng video và cùng máy như mục 3, gồm cả head-check):

| Cấu hình v1.0 | Thiết bị | MB | **p50 (ms)** | **p95 (ms)** | **FPS** | Detector p50 | Head-check p50 | Vẽ p50 | v0.2-s cùng cấu hình (A5), FPS |
|---|---|---|---|---|---|---|---|---|---|
| PyTorch | GPU | 20,3 | 31,0 | 34,6 | 32,5 | 16,1 | 6,9 | 7,1 | 31,5 |
| PyTorch | CPU 12 luồng | 20,3 | 78,0 | 85,1 | 12,8 | 62,3 | 7,0 | 8,6 | 11,9 |
| **OpenVINO INT8** | CPU 12 luồng | 10,5 | **40,2** | 66,3 | **21,6** | 30,4 | 2,5 | 6,0 | 22,1 |
| **OpenVINO INT8** | **CPU 4 nhân** (proxy Pi 5) | 10,5 | **60,3** | 69,8 | **16,3** | 50,8 | 2,6 | 5,7 | 14,9 |

→ v0.3-s có cùng kiến trúc với v0.2-s nên độ trễ không đổi (chênh lệch nằm trong dao động giữa các lần đo). Bảng này đo với head-check v2; v3 cùng kiến trúc YOLO26n-cls và cùng kích thước nên độ trễ như nhau (head-check chỉ chiếm 2,5–7 ms).

**Cấu hình phát hành v1.0:**
- **PyTorch** (`v0.3-s.pt`, `head-check-v3.pt`): dùng cho laptop có GPU.
- **OpenVINO INT8** (`*_int8_openvino_model`): dùng cho CPU và thiết bị biên, khoảng 16 FPS trên proxy 4 nhân.
- Cả hai được đóng trong `safesight-models-v1.0.0.zip`. SHA-256 nằm trong `configs/models.lock.json`; người dùng tải và kiểm tra bằng `python -m src.safesight.release fetch`.

**Ghi chú:**
- Muốn đạt ≥ 25 FPS trên 4 nhân thì phải dùng v0.2-n (32 FPS, mục 3). Đổi lại là mAP thấp hơn và không có cải thiện độ bền của v0.3. Bản v0.3-n chưa được huấn luyện; đây là hướng sau v1.0.
- Tái lập:

```bash
python -m src.safesight.export --weights models/v0.3-s.pt --formats openvino-int8
python -m src.safesight.export --weights models/head-check-v3.pt --formats openvino-int8 --data data/raw/head-crops-v3 --imgsz 128
python -m src.safesight.metrics --weights models/v0.3-s_int8_openvino_model --data configs/data/sh17-cppe.yaml configs/data/construction-ppe.yaml --device cpu --out runs/eval/a5-accuracy --mlflow
python -m src.safesight.thresholds --detector models/v0.3-s.pt --head models/head-check-v3.pt --head-int8 models/head-check-v3_int8_openvino_model --device 0 --out runs/eval/p5-thresholds-v3-int8
python -m src.safesight.benchmark --config configs/benchmark-v1.yaml --mlflow
python -m src.safesight.release pack
```
