# A6 – Độ bền, thiên lệch, ổn định & thử nghiệm người dùng

> SafeSight Edge · WASH 2 · Nhóm 3 – Camera AI.
> - **Cấu hình được đánh giá:** detector YOLO26s v0.2 + head-check (ngưỡng 0,30), là mặc định sau A5 (`docs/benchmark.md`).
> - **Khoảng tin cậy:** mọi CI là 95%, bootstrap 1.000 lần theo ảnh. Với số đếm theo thời gian dùng CI Poisson chính xác.
> - **Lệnh tái lập:** mục 9.

## Tóm tắt

| Câu hỏi | Trả lời |
|---|---|
| Ảnh xấu làm hệ thống kém đi bao nhiêu? | Đạt KPI (mAP giảm ≤ 15%) chỉ ở **thiếu sáng nhẹ / vừa, nhiễu nhẹ, mờ nhẹ**. **Độ phân giải thấp + nén là điểm yếu lớn nhất:** 480 px + JPEG 30 đã giảm 26,5%, 240 px + JPEG 8 giảm 98% |
| Hệ thống hỏng theo cách nào? | **Im lặng thất bại.** Ảnh xấu thì detector không thấy người (tỷ lệ tìm thấy người 0,88 → 0,003), nên không có cảnh báo nào và giao diện cũng không báo gì. Ngược lại, khâu phân loại mũ (khi đã biết vị trí đầu) lệch về phía an toàn: báo nhầm tăng, còn bỏ sót gần như không đổi |
| Đã sửa gì? | **Giám sát chất lượng khung hình:** ảnh tốt chỉ bị cảnh báo nhầm 4%; bắt được 99–100% khung độ phân giải thấp và 100% khung nhiễu vừa / nặng. Khi phát hiện, màn hình hiện "Chất lượng hình ảnh thấp – không đảm bảo phát hiện" |
| Ai được bảo vệ kém hơn? | **Người ở xa** (đầu < 24 px): sensitivity 0,858, so với 0,992 ở đầu lớn. **Người đội mũ thường:** bỏ sót 15,6%, so với 0,1% ở người đầu trần. Khăn trùm đầu: **0 ca bỏ sót** (lỗi A3 đã sửa). Mũ tối: 0,885 so với mũ sáng 0,974, CI chồng lấn |
| Báo động giả mỗi giờ? | **Vượt KPI ≤ 2 / giờ rất xa.** Báo nhầm thiếu mũ 315 / giờ [163; 551] trên 137 giây video người tuân thủ. Sau khi bỏ kiểm tra đồ bảo hộ ở người quá xa còn 184 / giờ [74; 379]. **Đây là việc quan trọng nhất phải làm tiếp** |
| Chạy lâu có ổn không? | 30 phút liên tục không sập, 33 FPS. Bài test **bắt được lỗi RAM tăng 5,2 MB / phút** (cache ảnh chữ); đã sửa còn 0,6 MB / phút |
| Người dùng thấy sao? | *Chờ 3–5 buổi thử nghiệm (03–06/01), xem mục 6* |

## 1. Bộ test biến đổi (5 điều kiện)

**Thiết kế** (`robustness.py`):
- **Dữ liệu:** áp từng điều kiện lên **SH17-test**, gồm 1.644 ảnh nhà máy của các nhiếp ảnh gia chưa xuất hiện khi huấn luyện.
- **Biến đổi:** mỗi điều kiện có 3 mức độ, **seed cố định theo (ảnh, điều kiện, mức)**, biến đổi ngay trong RAM.
- **Đo:** mỗi bộ ảnh chỉ chạy mô hình một lần, đo cùng lúc mAP50 và sensitivity / specificity "thiếu mũ" theo từng đầu.
- **So sánh:** so với ảnh gốc bằng **hiệu ghép cặp**, tức là cùng ảnh, cùng nhãn, cùng mẫu bootstrap.

| Điều kiện | Mức 1 / 2 / 3 | Mô phỏng tình huống thật |
|---|---|---|
| Thiếu sáng | gamma 1,8 / 2,5 / 3,5; độ sáng × 0,8 / 0,6 / 0,45 | Ca đêm, góc xưởng tối |
| Nhiễu cảm biến | Gauss σ 10 / 20 / 35 (+1% nhiễu muối tiêu ở mức 3) | Camera rẻ, tăng ISO khi tối |
| Mờ chuyển động | Vệt 7 / 15 / 25 px, hướng ngẫu nhiên | Người chạy, camera rung |
| Độ phân giải thấp + nén | Cạnh dài 480 / 320 / 240 px, JPEG 30 / 15 / 8 | Luồng phụ của camera IP, băng thông thấp |
| **Đổi thiết bị / miền camera** | Construction-PPE val (công trường) so với SH17-test (nhà máy) | Lắp ở nơi khác với dữ liệu huấn luyện |

Điều kiện 5 lấy từ `docs/benchmark.md`. Với cùng mô hình v0.2-s, mAP50 trên công trường là 0,790 [0,756; 0,828], còn trên nhà máy là 0,637 [0,569; 0,734]. Chỉ đổi nguồn camera và bối cảnh đã làm giảm khoảng 19%.

![Ví dụ 5 điều kiện (mức vừa), đầu người đã làm mờ](experiments/img/a6-conditions.jpg)

| Điều kiện | Mức | mAP50 [CI] | Δ mAP50 ghép cặp [CI] | Suy giảm | **Tìm thấy người** [CI] | Sensitivity thiếu mũ* [CI] | Δ sens [CI] | Specificity* [CI] | Δ spec [CI] | Bỏ sót* | Báo nhầm* |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ảnh gốc | – | 0.637 [0.569; 0.734] | – | 0.0% | 0.883 [0.823; 0.929] | 0.979 [0.971; 0.986] | – | 0.925 [0.870; 0.968] | – | 47 | 8 |
| Thiếu sáng | 1 | 0.624 [0.558; 0.718] | -0.013 [-0.031; -0.001] | 2.1% | 0.869 [0.812; 0.916] | 0.975 [0.966; 0.983] | -0.004 [-0.009; +0.001] | 0.879 [0.816; 0.929] | -0.047 [-0.088; -0.011] | 55 | 13 |
| Thiếu sáng | 2 | 0.590 [0.533; 0.676] | -0.047 [-0.081; -0.027] | 7.4% | 0.839 [0.783; 0.884] | 0.975 [0.967; 0.982] | -0.004 [-0.011; +0.002] | 0.785 [0.674; 0.877] | -0.140 [-0.253; -0.055] | 56 | 23 |
| Thiếu sáng | 3 | 0.525 [0.477; 0.597] | -0.112 [-0.160; -0.080] | 17.6% | 0.784 [0.727; 0.832] | 0.979 [0.972; 0.986] | +0.000 [-0.007; +0.008] | 0.673 [0.543; 0.786] | -0.252 [-0.380; -0.137] | 46 | 35 |
| Nhiễu cảm biến | 1 | 0.597 [0.525; 0.691] | -0.041 [-0.057; -0.025] | 6.4% | 0.827 [0.769; 0.872] | 0.982 [0.973; 0.989] | +0.003 [-0.001; +0.007] | 0.869 [0.800; 0.936] | -0.056 [-0.117; -0.009] | 41 | 14 |
| Nhiễu cảm biến | 2 | 0.461 [0.412; 0.543] | -0.176 [-0.225; -0.144] | 27.6% | 0.712 [0.660; 0.753] | 0.983 [0.974; 0.990] | +0.004 [-0.002; +0.009] | 0.766 [0.672; 0.863] | -0.159 [-0.250; -0.058] | 39 | 25 |
| Nhiễu cảm biến | 3 | 0.233 [0.215; 0.260] | -0.404 [-0.494; -0.345] | 63.4% | 0.400 [0.363; 0.431] | 0.977 [0.968; 0.986] | -0.002 [-0.009; +0.006] | 0.598 [0.489; 0.719] | -0.327 [-0.442; -0.200] | 51 | 43 |
| Mờ chuyển động | 1 | 0.617 [0.549; 0.710] | -0.020 [-0.043; -0.008] | 3.2% | 0.866 [0.800; 0.920] | 0.978 [0.969; 0.986] | -0.001 [-0.005; +0.004] | 0.869 [0.800; 0.934] | -0.056 [-0.120; +0.000] | 49 | 14 |
| Mờ chuyển động | 2 | 0.515 [0.462; 0.600] | -0.122 [-0.171; -0.090] | 19.1% | 0.811 [0.743; 0.864] | 0.979 [0.970; 0.986] | +0.000 [-0.005; +0.004] | 0.701 [0.583; 0.836] | -0.224 [-0.354; -0.083] | 47 | 32 |
| Mờ chuyển động | 3 | 0.416 [0.372; 0.488] | -0.222 [-0.273; -0.188] | 34.8% | 0.718 [0.656; 0.770] | 0.980 [0.971; 0.987] | +0.001 [-0.006; +0.008] | 0.710 [0.586; 0.813] | -0.215 [-0.345; -0.091] | 45 | 31 |
| Độ phân giải thấp + nén JPEG | 1 | 0.468 [0.415; 0.557] | -0.169 [-0.214; -0.140] | 26.5% | 0.733 [0.673; 0.782] | 0.980 [0.972; 0.987] | +0.001 [-0.004; +0.006] | 0.813 [0.733; 0.892] | -0.112 [-0.187; -0.040] | 44 | 20 |
| Độ phân giải thấp + nén JPEG | 2 | 0.190 [0.172; 0.219] | -0.447 [-0.533; -0.387] | 70.2% | 0.172 [0.151; 0.192] | 0.979 [0.972; 0.986] | +0.000 [-0.006; +0.007] | 0.654 [0.536; 0.765] | -0.271 [-0.390; -0.160] | 46 | 37 |
| Độ phân giải thấp + nén JPEG | 3 | 0.013 [0.009; 0.021] | -0.624 [-0.719; -0.559] | 97.9% | 0.003 [0.001; 0.006] | 0.969 [0.961; 0.976] | -0.010 [-0.018; -0.003] | 0.561 [0.444; 0.670] | -0.364 [-0.488; -0.243] | 70 | 47 |

\* Theo từng đầu, vị trí đầu lấy từ nhãn (giả định đã tìm thấy người) – đo riêng khâu phân loại có / không mũ. Tìm thấy người = hộp Person ≥ 0,25 khớp nhãn (IoU ≥ 0,5) – người không được tìm thấy thì không có cảnh báo nào.

![Suy giảm theo mức độ](experiments/img/a6-degradation.png)

**Diễn giải:**
- **Độ phân giải thấp + nén là lỗi nặng nhất, và không phải lỗi đo.** Ở mức 2 (320 px, JPEG 15), người nhìn vẫn nhận ra rõ công nhân và mũ, nhưng detector không tìm được hộp nào. Camera IP truyền luồng nén mạnh rất dễ rơi vào đúng vùng này.
- **Cách đo theo từng đầu che giấu lỗi.** Sensitivity "thiếu mũ" giữ khoảng 0,98 ở mọi điều kiện, vì vị trí đầu lấy từ nhãn, tức là giả định detector đã tìm thấy người. Cột **tìm thấy người** mới là chỉ số của cả hệ thống: không thấy người thì **không có cảnh báo**, nghĩa là hệ thống im lặng thất bại.
- **Khi đã biết vị trí đầu, bộ phân loại lệch về phía an toàn.** Ảnh càng xấu, nó càng hay nói "không mũ": specificity giảm từ 0,925 xuống 0,56–0,71, nhưng không bỏ sót thêm.
- **Mọi mức suy giảm đều có ý nghĩa thống kê** (CI của hiệu ghép cặp không chứa 0), trừ vài mức nhẹ.

### 1.1 Cách sửa: giám sát chất lượng khung hình (`quality.py`)

**Cách hoạt động:**
- Đo 4 đặc trưng rẻ: độ sáng, độ nét (Laplacian), mức "phóng to từ ảnh nhỏ", và σ nhiễu ở độ phân giải gốc.
- Kiểm tra mỗi 15 khung. Bật cảnh báo khi ít nhất 3 trong 4 lần kiểm tra gần nhất có vấn đề.
- **Ngưỡng chọn trên 779 ảnh val sạch** (mục tiêu khoảng 5% cảnh báo nhầm), rồi kiểm chứng trên 400 ảnh test đã biến đổi.

Ngưỡng (chọn trên 779 ảnh val sạch, mục tiêu cờ nhầm ≈ 5%): brightness_min = 32.9, sharpness_min = 73.1, upscale_max = 3.3, noise_max = 9.2

| Điều kiện | Mức | Khung bị cờ | Tìm thấy người – khung bị cờ | Tìm thấy người – khung không cờ |
|---|---|---|---|---|
| Ảnh gốc | – | 4% | 0.769 | 0.755 |
| Thiếu sáng | 1 | 21% | 0.606 | 0.771 |
| Thiếu sáng | 2 | 54% | 0.662 | 0.702 |
| Thiếu sáng | 3 | 90% | 0.554 | 0.838 |
| Nhiễu cảm biến | 1 | 3% | 0.844 | 0.700 |
| Nhiễu cảm biến | 2 | 100% | 0.578 | – |
| Nhiễu cảm biến | 3 | 100% | 0.347 | – |
| Mờ chuyển động | 1 | 80% | 0.888 | 0.449 |
| Mờ chuyển động | 2 | 84% | 0.760 | 0.299 |
| Mờ chuyển động | 3 | 90% | 0.565 | 0.124 |
| Độ phân giải thấp + nén JPEG | 1 | 99% | 0.524 | 0.444 |
| Độ phân giải thấp + nén JPEG | 2 | 100% | 0.090 | – |
| Độ phân giải thấp + nén JPEG | 3 | 100% | 0.004 | – |

**Nhận xét:**
- Bắt được mọi điều kiện làm mất người ở mức nặng, trong khi ảnh tốt chỉ bị cảnh báo 4%.
- **Hơi nhạy với mờ:** mờ nhẹ (mAP chỉ giảm 3%) đã bị cảnh báo 80%. Chấp nhận được, vì báo sớm còn hơn im lặng.
- **Lần đo đầu bị sai:** tính nhiễu trên ảnh thu nhỏ nên chỉ bắt được 2% khung nhiễu σ 20, vì thu nhỏ làm mịn nhiễu. Chuyển sang đo ở độ phân giải gốc thì bắt được 100%.
- **Chỉ dùng cột "khung bị cờ".** Hai cột "tìm thấy người" không so sánh được giữa khung bị cờ và không bị cờ, vì độ khó của ảnh gây nhiễu (ảnh nhiều chi tiết vừa khó hơn vừa ít bị cờ hơn).

## 2. Nhóm con / thiên lệch

**Thiết kế** (`subgroups.py`): đơn vị là từng đầu có nhãn trên SH17-test (giao thức A5). Dùng lại dự đoán trên ảnh gốc, không chạy lại mô hình.
- **Kích thước đầu:** nhỏ (< 24 px), vừa, lớn (≥ 64 px).
- **Màu mũ:** chỉ xét đầu có mũ, gộp val và test vì test chỉ có 107 đầu có mũ. Chia sáng / tối theo độ sáng trung vị ở nửa trên vùng đầu.
- **Loại che đầu:** chỉ xét đầu không mũ.
  - **Gán nhãn tay** trên ảnh lưới. Ảnh có mặt người nên chỉ lưu nội bộ, không công bố.
  - Gán **mù với kết quả:** ca bỏ sót được trộn lẫn với ca đúng.
  - Gán toàn bộ 59 ca bỏ sót của cả hai cấu hình, cộng 200 ca được cảnh báo đúng chọn ngẫu nhiên. Tỷ lệ bỏ sót được ước lượng có trọng số (1 / tỷ lệ lấy mẫu), kèm CI bootstrap.
  - Một người thứ hai kiểm tra lại 26 nhãn (10%): *đang chờ kết quả*.
- **Chỉ báo cáo số liệu tổng hợp.** "Khăn trùm đầu" là một loại vật đội đầu; báo cáo không suy đoán tôn giáo hay dân tộc.

#### Theo kích thước đầu (SH17-test)

| Nhóm | Đầu không mũ / có mũ | Sensitivity – cấu hình A5 [CI] | Specificity – cấu hình A5 [CI] | Sensitivity – chỉ detector [CI] |
|---|---|---|---|---|
| nhỏ (< 24 px) | 106 / 20 | 0.858 [0.768; 0.927] | 0.950 [0.812; 1.000] | 0.972 [0.936; 1.000] |
| vừa (24–63 px) | 240 / 37 | 0.929 [0.889; 0.965] | 0.919 [0.805; 1.000] | 0.954 [0.919; 0.983] |
| lớn (≥ 64 px) | 1893 / 50 | 0.992 [0.988; 0.996] | 0.920 [0.838; 0.982] | 0.995 [0.992; 0.998] |

#### Theo màu mũ (đầu có mũ, val + test, 412 đầu; tối = độ sáng V < 110)

| Nhóm | Số đầu | Nhận đúng "có mũ" – cấu hình A5 [CI] |
|---|---|---|
| sáng | 386 | 0.974 [0.959; 0.987] |
| tối | 26 | 0.885 [0.739; 1.000] |

#### Theo loại che đầu (đầu không mũ, SH17-test; 259 đầu gán nhãn tay)

| Loại | Đã gán | Ước lượng số đầu | **Tỷ lệ bỏ sót – cấu hình A5** [CI] | Tỷ lệ bỏ sót – chỉ detector [CI] |
|---|---|---|---|---|
| đầu trần | 160 | 1724 | 0.001 [0.000; 0.003] | 0.000 [0.000; 0.000] |
| mũ thường (lưỡi trai, len, vải…) | 42 | 141 | 0.156 [0.085; 0.296] | 0.085 [0.041; 0.176] |
| khăn trùm đầu | 5 | 54 | 0.000 [0.000; 0.000] | 0.000 [0.000; 0.000] |
| khác (mũ trùm áo, mặt nạ hàn, tai nghe…) | 13 | 92 | 0.054 [0.015; 0.155] | 0.022 [0.000; 0.082] |
| không rõ (mờ, quá nhỏ, bị che) | 27 | 215 | 0.037 [0.015; 0.076] | 0.005 [0.000; 0.018] |
| thật ra ĐANG đội mũ bảo hộ (lỗi nhãn SH17) | 12 | 12 | 0.833 [0.583; 1.000] | 0.667 [0.385; 0.917] |

**Kết luận:**
- **Người ở xa được bảo vệ kém nhất:** sensitivity 0,858 [0,768; 0,927] ở đầu < 24 px, so với 0,992 ở đầu lớn. Ở nhóm này cấu hình A5 (chỉ dùng head-check) kém hơn chỉ dùng detector (0,858 so với 0,972), vì bộ phân loại 128 px không đọc được đầu quá nhỏ.
- **Người đội mũ thường** (lưỡi trai, len, vải) bị bỏ sót 15,6% [8,5; 29,6], cao gấp khoảng 150 lần người đầu trần. Ở ngưỡng 0,30, head-check dễ coi mũ thường là mũ bảo hộ.
- **Khăn trùm đầu: 0 / 59 ca bỏ sót.** Lỗi thiên lệch chính ở A3 (hijab bị coi là mũ bảo hộ) đã được head-check sửa.
- **Mũ tối:** 0,885 [0,739; 1,000], so với mũ sáng 0,974. Cùng xu hướng với lỗi demo A3, nhưng chỉ có 26 mũ tối nên chưa kết luận được.
- **Nhãn SH17 có nhiễu:** 12 / 259 đầu "không mũ" thật ra đang đội mũ bảo hộ, và 10 / 47 "ca bỏ sót" của cấu hình A5 là lỗi nhãn. Vì vậy sensitivity thật cao hơn số báo cáo.
- **Kết hợp theo kích thước đầu** (detector cho đầu nhỏ, head-check cho đầu lớn) giảm được bỏ sót trên test nhưng **không thắng trên val**, nên không đổi cấu hình mặc định (không chọn theo test). Việc này được đưa thành issue.

## 3. Báo động giả trên video người tuân thủ

**Thiết kế** (`false_alarms.py`):
- **Video:** 15 clip Pexels, tải bằng link tải công khai (trình duyệt tự động bị Cloudflare chặn). Mỗi clip được kiểm tra bằng mắt.
  - **13 clip mọi người đều đội mũ bảo hộ.**
  - 2 clip có người đầu trần lúc đầu bị loại, dùng để kiểm tra theo chiều ngược.
- **Cách đo:** chạy đúng pipeline demo với máy ở trạng thái dừng, đếm số **đợt** cảnh báo.
- **Vùng mẫu bắt buộc cả mũ và áo phản quang.** Clip có người không mặc áo phản quang chỉ dùng để đếm báo nhầm "thiếu mũ".

| | Báo nhầm "thiếu mũ" | Báo nhầm "thiếu áo phản quang" |
|---|---|---|
| Cấu hình A5 | 12 đợt / 137 giây ≈ **315 / giờ** [163; 551] | 15 đợt / 95 giây ≈ **571 / giờ** [320; 942] |
| + bỏ kiểm tra đồ bảo hộ khi người < 80 px (thang 640) | 7 đợt ≈ **184 / giờ** [74; 379] | 10 đợt ≈ **381 / giờ** [183; 701] |
| KPI | ≤ 2 / giờ / camera | ≤ 2 / giờ / camera |

Chi tiết từng clip (ngưỡng 80 px):

| Video | Vai trò | Giây | Mọi người mặc áo PQ | Báo thiếu mũ | Báo thiếu áo | Số track bị báo | Cảnh báo chất lượng |
|---|---|---|---|---|---|---|---|
| pexels-13569683 | compliant | 15.5 | có | 1 | 2 | 2 | 0 |
| pexels-32244797 | compliant | 8.8 | có | 2 | 1 | 1 | 0 |
| pexels-5100046 | check | 11.7 | không | 1 | 2 | 1 | 0 |
| pexels-5434217 | compliant | 16.2 | có | 2 | 0 | 1 | 0 |
| pexels-5434220 | compliant | 17.5 | có | 1 | 2 | 2 | 1 |
| pexels-8486681 | compliant | 9.6 | có | 0 | 0 | 0 | 0 |
| pexels-8487073 | compliant | 11.8 | có | 1 | 4 | 3 | 1 |
| pexels-8487520 | compliant | 7.4 | có | 0 | 1 | 1 | 0 |
| pexels-8488305 | compliant | 7.7 | có | 0 | 0 | 0 | 1 |
| pexels-8964293 | compliant | 7.1 | không | 0 | 1 | 1 | 1 |
| pexels-8964294 | check | 5.8 | không | 1 | 1 | 1 | 1 |
| pexels-8964296 | compliant | 6.7 | không | 0 | 1 | 1 | 0 |
| pexels-8964792 | compliant | 7.8 | không | 0 | 1 | 1 | 0 |
| pexels-8964793 | compliant | 13.5 | không | 0 | 1 | 1 | 1 |
| pexels-8965561 | compliant | 7.4 | không | 0 | 1 | 1 | 0 |

**Nguyên nhân** (xem khung hình tại thời điểm có cảnh báo):
1. **Người ở rất xa** (đầu khoảng 15 px): mô hình không nhìn rõ mũ hay áo nên báo "thiếu". Riêng clip `13569683` đã có 13 đợt trên 7 track.
   - **Cách sửa:** không kết luận về đồ bảo hộ khi người thấp hơn 80 px. Ngưỡng này **suy ra từ mục 2**, không dò trên bộ video này. Luật vùng cấm vẫn áp dụng ở mọi khoảng cách. Đã đặt làm mặc định trong `detect.py`.
   - **Cái giá:** 4,7% vi phạm trên SH17 là người ở rất xa sẽ không còn được cảnh báo về đồ bảo hộ. Đây cũng là nhóm hệ thống vốn đánh giá kém tin cậy.
2. **Mũ tối nhìn từ phía sau** bị nhận thành "không mũ", khớp với mục 2.
3. **Cảnh quay cận / bán thân, hoặc người đang cúi:** áo phản quang bị che một phần nên bị báo "thiếu áo".

**Giới hạn:**
- Clip Pexels chỉ dài 6–17 giây, tổng cộng 137 giây, nên CI rất rộng.
- Đây là cảnh quay điện ảnh cận cảnh, khác với camera cố định gắn trên cao.
- Dù vậy chiều hướng đã rõ: **tỷ lệ báo nhầm hiện tại không dùng được trong thực tế.** Cần dữ liệu huấn luyện từ camera cố định, và video dài để đo đúng KPI.

## 4. Ổn định và xử lý lỗi

**Chạy liên tục 30 phút** (video lặp, `--loop --minutes 30 --resource-log`):

| | Trước khi sửa | Sau khi sửa |
|---|---|---|
| Số khung xử lý | 52.523 | 58.887 |
| FPS trung bình | 29,3 (thấp nhất 17) | **32,9** |
| RAM trôi (phút 1 → 29) | **+5,2 MB / phút** (1.273 → 1.414 MB) | **+0,6 MB / phút** (1.253 → 1.277 MB), phẳng sau khoảng 10 phút |
| Sập / báo nhầm | 0 / 0 | 0 / 0 |

![RAM và FPS khi chạy 30 phút, trước / sau khi sửa](experiments/img/a6-soak.png)

**Nguyên nhân RAM tăng:**
- Cache ảnh chữ (tối ưu vẽ ở A5) lưu ở dạng float32, tối đa 2.048 mục.
- Nhãn đổi liên tục (số track tăng mãi, độ tin cậy đổi theo từng khung), nên cache phình tới hàng trăm MB.
- **Cách sửa:** lưu dạng uint8 và giới hạn 512 mục, tối đa khoảng 64 MB.
- **Chỉ test chạy dài mới bắt được lỗi này.**

**Xử lý lỗi** (có test tự động trong `tests/test_detector_demo.py` và `tests/test_sources_quality.py`):

| Tình huống | Hành vi |
|---|---|
| Rút camera / mất luồng RTSP | Hiện "MẤT TÍN HIỆU CAMERA – cán bộ an toàn kiểm tra trực tiếp", thử kết nối lại sau 1 → 2 → 4 … 30 giây, không dừng chương trình |
| Khung hỏng (None, sai kích thước) | Bỏ qua và đếm; quá 30 khung hỏng liên tiếp thì coi như mất tín hiệu |
| Không ghi được sự kiện (ổ đầy, CSDL bị khóa) | Ghi log lỗi; cảnh báo trên màn hình vẫn hiện; giám sát tiếp tục |
| Thiếu / sai file mô hình | Báo lỗi rõ ràng, thoát với mã 2, không in traceback |
| Ảnh xấu | Hiện dải "CHÚ Ý: Chất lượng hình ảnh thấp (…) – không đảm bảo phát hiện" (mục 1.1) |

## 5. Sửa nhanh từ A5

- **Hiển thị độ tin cậy đã hiệu chỉnh** (detector T = 0,40, head-check T = 1,21).
  - Điểm thô 0,6 giờ hiển thị 0,73, gần đúng với tỷ lệ đúng thực tế. Ngưỡng nội bộ vẫn dùng điểm thô.
  - Giới hạn: ở vùng thấp, con số hiển thị thấp hơn thực tế (thô 0,35 → 0,18), nên nhãn "cần người xem" xuất hiện nhiều hơn.
- **Tiêu chí chọn ngưỡng theo cận dưới CI** (`thresholds.py --criterion ci`).
  - Tiêu chí này chọn head-check 0,70. Trên test, bỏ sót giảm từ 47 xuống 25 nhưng báo nhầm tăng từ 8 lên 20.
  - **Chưa đổi mặc định**, vì báo nhầm đang là vấn đề lớn nhất (mục 3).
- **Chỉ làm mờ khuôn mặt, chừa lại vỏ mũ.**
  - Khi chuẩn bị user test, mình phát hiện ảnh bằng chứng che cả đầu, nên cán bộ an toàn **không xác minh được** cảnh báo "thiếu mũ".
  - Đã sửa `privacy_boxes`, hàm dùng chung cho màn hình và ảnh bằng chứng.

## 6. Thử nghiệm người dùng

*Đang chờ 3–5 buổi thử nghiệm (03–06/01).* Tài liệu và công cụ đã sẵn sàng:
- `docs/user-test/`: kịch bản điều phối, phiếu đồng ý, 5 nhiệm vụ, phiếu SUS.
- `user_test.py`: nhật ký 10 cảnh báo (7 vi phạm thật và 3 báo nhầm thật của hệ thống); tự chấm quyết định sai, thời gian duyệt và điểm SUS.
- Không quay, chụp hay ghi âm người tham gia; chỉ dùng mã ẩn danh.

## 7. Hành động cải tiến (issue GitHub)

9 issue đã tạo trên GitHub, nội dung đầy đủ ở [`docs/a6-issues.md`](a6-issues.md):

| Issue | Phát hiện | Nhãn | Ưu tiên |
|---|---|---|---|
| [#46](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/46) | Báo nhầm 184–571 / giờ, KPI ≤ 2 / giờ (mục 3) | `false-alarm` | P1 |
| [#47](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/47) | Mô hình sụp ở ảnh độ phân giải thấp + nén (mục 1) | `robustness` | P1 |
| [#48](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/48) | Mũ thường bị coi là mũ bảo hộ, bỏ sót 15,6% (mục 2) | `bias` | P1 |
| [#49](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/49) | Người ở xa: sensitivity 0,858 (mục 2) | `bias` | P2 |
| [#50](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/50) | Mũ tối: chưa đủ mẫu, xu hướng kém hơn (mục 2) | `bias` `data` | P2 |
| [#51](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/51) | Độ tin cậy hiển thị sai ở vùng thấp (mục 5) | `ui` | P2 |
| [#52](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/52) | Nhãn SH17-test nhiễu khoảng 5% (mục 2) | `data` | P2 |
| [#53](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/53) | Chọn tiêu chí ngưỡng cuối cùng v0.3 (mục 5) | `false-alarm` `bias` | P1 |
| [#54](https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI/issues/54) | Kiểm chứng tự kết nối lại với camera IP thật (mục 4) | `stability` | P2 |

*Các issue `ui` từ user test sẽ được bổ sung sau các buổi 03–06/01.*

## 8. Giới hạn

1. Các biến đổi ảnh là **mô phỏng**; chưa có video camera nhà máy thật trong các điều kiện đó.
2. Báo động giả được đo trên **137 giây** clip điện ảnh: đủ để thấy vấn đề, nhưng không đủ để đo KPI.
3. Nhãn loại che đầu do một người gán (đang chờ người thứ hai kiểm tra 10%). Nhãn SH17 có nhiễu: khoảng 5% đầu "không mũ" thật ra đang đội mũ.
4. Nhóm "khăn trùm đầu" chỉ ước lượng khoảng 54 đầu trong test. Kết luận "0 ca bỏ sót" là chắc chắn, vì toàn bộ ca bỏ sót đã được gán nhãn; nhưng tỷ lệ cảnh báo đúng của nhóm này chỉ dựa trên 5 mẫu.
5. Mỗi phép đo chỉ chạy một lần, trên một máy.

## 9. Tái lập

```bash
python -m src.safesight.robustness --device 0 --out runs/eval/a6-robustness --figures docs/experiments/img --mlflow
python -m src.safesight.quality calibrate --limit 400
python -m src.safesight.subgroups sheets      # ảnh lưới để gán nhãn (chỉ dùng nội bộ)
python -m src.safesight.subgroups analyse
python -m src.safesight.false_alarms --exclude pexels-5100046 pexels-8964294 --check pexels-5100046 pexels-8964294 --no-vest pexels-8964293 pexels-8964294 pexels-8964296 pexels-8964792 pexels-8964793 pexels-8965561 pexels-5100046 --min-person 80 --device 0
python -m src.safesight.detect --source data/raw/demo-videos/pexels-5434219.mp4 --no-show --no-events --loop --minutes 30 --resource-log runs/eval/a6-soak/resources-after-fix.csv --device 0
```
