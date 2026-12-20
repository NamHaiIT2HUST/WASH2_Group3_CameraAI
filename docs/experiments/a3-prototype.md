# A3 – Prototype v0.1: SafeSight Edge

> Camera AI phát hiện công nhân thiếu đồ bảo hộ và người vào vùng nguy hiểm khi máy chạy.
> Trạng thái: **hoàn thành** (20/12/2026) · Mã nguồn: thư mục `src/safesight/` · Video demo: `runs/demo/a3-demo.mp4` (link nộp kèm trên LMS).

## Tóm tắt

| Hạng mục | Kết quả |
|---|---|
| Mô hình | YOLO26n và YOLO26s, huấn luyện 100 epoch trên Construction-PPE (GPU Quadro RTX 3000) |
| Độ chính xác cùng nguồn (val công trường, 12 lớp) | mAP50 **0,762** (n) / **0,814** (s) – đạt mục tiêu ≥ 0,60 |
| Độ chính xác khác miền (SH17 nhà máy, 5 lớp, test chia theo nhiếp ảnh gia) | mAP50 **0,445** (n) / **0,462** (s) – **chưa đạt** ≥ 0,60; `person` 0,80, `no_helmet` 0,73 |
| Phát hiện chính | Mô hình coi **mọi vật trên đầu** (mũ lưỡi trai, mũ vải, **khăn hijab**) là mũ bảo hộ: 50% số ca lỗi `helmet` được kiểm tra |
| Hệ thống | Phát hiện → gán PPE theo vùng cơ thể → luật vùng + trạng thái máy → cảnh báo theo đợt vi phạm → làm mờ vùng đầu → video có chú thích tiếng Việt |
| Demo | 3 video Pexels, 43,6 giây; đúng 6/8 cảnh báo, 1 báo nhầm "thiếu mũ" (mũ tối màu nhìn từ sau) |
| Kiểm thử | 50 test tự động, CI trên Python 3.11 – 3.13 |

## 1. Mục tiêu & phạm vi

**Mục tiêu prototype v0.1:** có mô hình phát hiện PPE đầu tiên chạy trên video cùng luật an toàn, kèm số liệu đánh giá trung thực, để kiểm chứng hướng đi trước khi tích hợp hệ thống hoàn chỉnh (A4).

| Trong phạm vi v0.1 | Để sau |
|---|---|
| Phát hiện người, mũ, áo phản quang, găng, kính, xe nâng | Dashboard, nhật ký sự kiện (A4) |
| Luật: PPE đúng vùng cơ thể, vùng cấm khi máy chạy | Ngưỡng theo lớp, INT8, chạy trên thiết bị biên (A5) |
| Cảnh báo theo đợt vi phạm, làm mờ vùng đầu | Thử nghiệm người dùng, video tự quay (A6) |
| Đánh giá cùng nguồn và **khác miền** | |

## 2. Dữ liệu

### 2.1 Construction-PPE (huấn luyện và chọn mô hình)

Nguồn: [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe), licence CC BY 4.0. Thống kê bằng `src/safesight/data/dataset_stats.py`.

| Chỉ số | train | val |
|---|---|---|
| Số ảnh | 800 | 200 |
| Ảnh không có đối tượng | 0 | 0 |
| Thiếu file nhãn / dòng nhãn lỗi | 0 / 0 | 0 / 0 |
| Tổng số đối tượng | 11.902 | 2.961 |

Bản phát hành hiện tại chỉ có **train và val**, không có tập test → val dùng để chọn mô hình, còn số liệu cuối cùng đo trên tập test tự quay (mục 2.2).

| Lớp gốc | Lớp dự án | train: đối tượng / ảnh | val: đối tượng / ảnh |
|---|---|---|---|
| `Person` | `person` | 1.962 / 791 | 481 / 200 |
| `helmet` | `helmet` | 1.282 / 613 | 294 / 146 |
| `no_helmet` | `no_helmet` | 634 / 337 | 179 / 91 |
| `vest` | `vest` | 1.476 / 644 | 340 / 157 |
| `no_vest` | `no_vest` | 437 / 300 | 130 / 84 |
| `gloves` | `gloves` | 1.548 / 546 | 381 / 136 |
| `no_gloves` | `no_gloves` | 839 / 340 | 203 / 94 |
| `goggles` | `goggles` | 612 / 437 | 139 / 102 |
| `no_goggle` | `no_goggles` | 265 / 227 | 82 / 56 |
| `forklift` | `forklift` | 275 / 201 | 73 / 46 |
| `boots` | _(bỏ qua)_ | 2.003 / 576 | 481 / 155 |
| `no_boots` | _(bỏ qua)_ | 569 / 244 | 178 / 71 |

| Kích thước hộp (pixel ảnh gốc) | train | val |
|---|---|---|
| Nhỏ (< 32×32) | 2.053 (17%) | 511 (17%) |
| Vừa | 3.213 (27%) | 804 (27%) |
| Lớn (≥ 96×96) | 6.636 (56%) | 1.646 (56%) |

**Nhận xét**
- **Mất cân bằng lớp:** các lớp "thiếu PPE" ít hơn hẳn lớp "có PPE" (ví dụ `no_vest` 437 so với `vest` 1.476; `no_goggle` chỉ 265 – ít nhất). Đây đúng là các lớp quan trọng nhất cho cảnh báo → cần xem AP riêng từng lớp, không chỉ mAP chung; luật trong `rules.py` vẫn báo thiếu khi không thấy PPE ở đúng vùng cơ thể, giảm phụ thuộc vào lớp `no_*`.
- **Đối tượng nhỏ chiếm 17%** (chủ yếu kính, găng, mũ ở xa) → kỳ vọng `goggles`/`gloves` có AP thấp hơn `person`/`vest`.
- **Phân bố train và val rất giống nhau** (tỷ lệ kích thước hộp trùng khớp), nên val phản ánh tốt dữ liệu cùng nguồn nhưng **không** đại diện cho môi trường khác → cần tập test khác nguồn (mục 2.2).
- **Rò rỉ train ↔ val:** `check_split.py` không phát hiện ảnh trùng hay gần trùng giữa hai tập.
  - Lần chạy đầu dùng average hash 8×8 báo 9 cặp "gần trùng"; kiểm tra bằng mắt cho thấy đều là **báo nhầm** (các công trường khác nhau, cùng bố cục trời xám phía trên – đất phía dưới). Công cụ đã đổi sang difference hash 16×16 (256 bit), sau đó không còn cặp nào.

### 2.2 Tập test khác miền: SH17 chia theo nhiếp ảnh gia

Nhóm không có đồ bảo hộ để tự quay video, nên dùng [SH17](https://github.com/ahmadmughees/SH17dataset) (CC BY-NC-SA 4.0): 8.099 ảnh **nhà máy / xưởng** từ Pexels – khác hẳn ảnh **công trường** của Construction-PPE.

- **Ánh xạ lớp** (`src/safesight/data/convert_sh17.py`): `person → Person`, `helmet → helmet`, `safety-vest → vest`, `gloves → gloves`; **`no_helmet` suy ra** từ hộp `head` không có hộp `helmet` nào che ≥ 30% diện tích. Các lớp khác của SH17 (kính thường, tay, giày, bộ đồ bảo hộ…) không tương đương lớp dự án nên bỏ.
- **Rò rỉ trong cách chia chính thức:** đối chiếu mã nhiếp ảnh gia trong `meta-data/`, **91,8% ảnh val có nhiếp ảnh gia đã xuất hiện trong train** (khớp con số 91,9% của nghiên cứu khả thi trên SH17).
- **Cách chia của dự án:** mọi ảnh của một nhiếp ảnh gia nằm trọn trong một tập; nhóm > 3% tổng ảnh luôn ở train để test đa dạng → **test 1.644 ảnh / 201 nhiếp ảnh gia**, train 6.455 ảnh; không nhiếp ảnh gia nào có mặt ở cả hai. Ảnh thu về cạnh dài 1280 px, bỏ EXIF.

| Lớp | train: đối tượng | test: đối tượng |
|---|---|---|
| `Person` | 11.014 | 2.788 |
| `no_helmet` (suy ra) | 8.855 | 2.379 |
| `gloves` | 2.044 | 746 |
| `helmet` | 794 | 133 |
| `vest` | 409 | 121 |

**Giới hạn:** SH17 không gán nhãn ủng, kính bảo hộ, xe nâng, `no_vest`, `no_gloves`, `no_goggle` → trên tập này chỉ đánh giá 5 lớp trên. Mũ và áo phản quang hiếm trong ảnh nhà máy (133 và 121 đối tượng test).

## 3. Cấu hình huấn luyện

| | YOLO26n | YOLO26s |
|---|---|---|
| Khởi tạo | `yolo26n.pt` (COCO) | `yolo26s.pt` (COCO) |
| Dữ liệu | Construction-PPE, 12 lớp gốc, train 800 / val 200 | như bên trái |
| Epoch / dừng sớm | 100 / `patience=20` (chạy đủ 100) | 100 / `patience=20` (chạy đủ 100) |
| `imgsz` / `batch` | 640 / 16 | 640 / 8 |
| Seed | 0 | 0 |
| Phần cứng | Quadro RTX 3000 6 GB, PyTorch 2.11 + CUDA 12.8, Ultralytics 8.4.249 | như bên trái |
| Thời gian huấn luyện | 24 phút | 37 phút |
| Kích thước trọng số | 5,5 MB | 20,4 MB |

## 4. Kết quả

### 4.1 Trên tập val Construction-PPE (cùng nguồn với train – dùng để chọn mô hình)

Epoch tốt nhất (theo mAP@0.5:0.95) của cả hai mô hình là epoch 90.

| Mô hình | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|
| YOLO26n | 0,855 | 0,710 | **0,762** | 0,543 |
| YOLO26s | 0,912 | 0,759 | **0,815** | 0,600 |

- YOLO26s hơn n khoảng 5 điểm mAP@0.5, đổi lại trọng số lớn gấp ~3,7 lần và huấn luyện lâu hơn 1,5 lần.
- Recall (0,71 – 0,76) thấp hơn precision rõ rệt → mô hình bỏ sót nhiều hơn báo nhầm; với bài toán an toàn, bỏ sót là lỗi nghiêm trọng hơn → cần xem recall của từng lớp `no_*` (mục 4.2) và chọn ngưỡng theo lớp ở Phase 3.

### 4.2 AP theo từng lớp (val, `yolo detect val`)

| Lớp gốc | Lớp dự án | Ảnh / đối tượng | n: P | n: R | n: mAP50 | s: P | s: R | s: mAP50 | Δ mAP50 (s − n) |
|---|---|---|---|---|---|---|---|---|---|
| `Person` | `person` | 200 / 481 | 0,927 | 0,900 | 0,939 | 0,961 | 0,928 | 0,962 | +0,023 |
| `helmet` | `helmet` | 146 / 294 | 0,920 | 0,820 | 0,852 | 0,937 | 0,857 | 0,893 | +0,041 |
| `vest` | `vest` | 157 / 340 | 0,963 | 0,853 | 0,894 | 0,969 | 0,894 | 0,916 | +0,022 |
| `gloves` | `gloves` | 136 / 381 | 0,864 | 0,749 | 0,812 | 0,922 | 0,790 | 0,854 | +0,042 |
| `goggles` | `goggles` | 102 / 139 | 0,887 | 0,928 | 0,940 | 0,950 | 0,950 | 0,958 | +0,018 |
| `forklift` | `forklift` | 46 / 73 | 0,874 | 0,808 | 0,815 | 0,873 | 0,836 | 0,851 | +0,036 |
| `no_helmet` | `no_helmet` | 91 / 179 | 0,872 | **0,569** | 0,656 | 0,919 | 0,636 | 0,729 | +0,073 |
| `no_vest` | `no_vest` | 84 / 130 | 0,904 | **0,655** | 0,714 | 0,955 | 0,655 | 0,719 | +0,005 |
| `no_gloves` | `no_gloves` | 94 / 203 | 0,840 | **0,596** | 0,638 | 0,911 | 0,611 | 0,704 | +0,066 |
| `no_goggle` | `no_goggles` | 56 / 82 | 0,586 | **0,256** | **0,376** | 0,761 | 0,463 | 0,567 | +0,191 |
| `boots` | _(bỏ qua)_ | 155 / 481 | 0,786 | 0,715 | 0,771 | 0,857 | 0,765 | 0,831 | +0,060 |
| `no_boots` | _(bỏ qua)_ | 71 / 178 | 0,860 | 0,635 | 0,739 | 0,890 | 0,708 | 0,788 | +0,049 |
| **Tất cả** | | 200 / 2.961 | 0,857 | 0,707 | **0,762** | 0,909 | 0,758 | **0,814** | +0,052 |

Tốc độ trên GPU Quadro RTX 3000 (mỗi ảnh, `imgsz=640`): n 5,6 ms suy luận + 2,0 ms tiền/hậu xử lý; s 8,6 ms + 1,9 ms.

**Nhận xét**
1. **Lớp "có PPE" và `person` tốt** (mAP50 0,81 – 0,96 với n). Đây là các lớp mà luật trong `rules.py` dựa vào trước tiên: thiếu mũ được suy ra khi **không thấy `helmet` ở vùng đầu** của một `person` → hệ thống không phụ thuộc hoàn toàn vào lớp `no_*`.
2. **Lớp "thiếu PPE" yếu, chủ yếu do recall thấp** (n: 0,26 – 0,66), trong khi precision vẫn cao (0,59 – 0,90): mô hình ít báo nhầm nhưng **bỏ sót** nhiều. Khớp với thống kê dữ liệu: các lớp `no_*` có ít mẫu nhất (mục 2.1).
3. **`no_goggle` yếu nhất** (n: mAP50 0,376, recall 0,256): ít mẫu nhất (265 đối tượng train) và là vật nhỏ (vùng mắt). Phạm vi demo A3 ưu tiên **mũ + áo phản quang**; kính và găng giữ ở mức "ghi nhận", chưa dùng làm luật bắt buộc.
4. **YOLO26s hơn n rõ nhất ở chính các lớp yếu**: `no_goggle` +0,19, `no_helmet` +0,07, `no_gloves` +0,07; ở lớp mạnh chỉ hơn 0,02 – 0,04.
5. **Chọn mô hình:** demo A3 trên laptop có GPU dùng **YOLO26s** (10,5 ms/ảnh vẫn dư thời gian thực). Lựa chọn cho thiết bị edge (CPU, Pi 5) để Phase 3 quyết định dựa trên benchmark CPU, vì s chậm hơn n khoảng 2,5 lần trên CPU.
6. **Hướng cải thiện (Phase 2 – 3):** thêm dữ liệu cho lớp `no_*` (SH17, ảnh tự quay), ngưỡng tin cậy riêng cho từng lớp theo ngân sách báo động (ROADMAP mục 3.5).

### 4.3 Trên tập test khác miền SH17 (`src/safesight/evaluate.py`, split `test`)

| Lớp | Ảnh / đối tượng | n: P | n: R | n: mAP50 | s: P | s: R | s: mAP50 | n: mAP50 trên val công trường | Suy giảm (n) |
|---|---|---|---|---|---|---|---|---|---|
| `Person` | 1.570 / 2.788 | 0,896 | 0,733 | **0,792** | 0,926 | 0,722 | **0,802** | 0,939 | −0,147 |
| `no_helmet` | 1.358 / 2.379 | 0,815 | 0,587 | **0,697** | 0,899 | 0,583 | **0,726** | 0,656 | +0,041 |
| `helmet` | 63 / 133 | 0,260 | 0,617 | 0,329 | 0,303 | 0,639 | 0,322 | 0,852 | −0,523 |
| `gloves` | 372 / 746 | 0,542 | 0,181 | 0,223 | 0,584 | 0,275 | 0,303 | 0,812 | −0,589 |
| `vest` | 28 / 121 | 0,140 | 0,380 | 0,184 | 0,126 | 0,364 | 0,159 | 0,894 | −0,710 |
| **5 lớp** | 1.644 / 6.167 | 0,531 | 0,500 | **0,445** | 0,568 | 0,516 | **0,462** | 0,831 | −0,386 |

Tốc độ suy luận trên GPU (ảnh 1280 px thu về 640): n 2,3 ms, s 6,1 ms.

**Nhận xét**
1. **Khoảng cách miền rất lớn:** trên cùng 5 lớp, mAP50 giảm từ 0,831 (val công trường) xuống **0,445** (nhà máy) với n; 0,871 → 0,462 với s. Đây là con số thực tế khi đặt camera ở môi trường khác nơi lấy dữ liệu huấn luyện – điều mà tập val cùng nguồn không cho thấy.
2. **Mô hình lớn hơn không giải quyết được:** YOLO26s chỉ hơn n **+0,017** mAP50 trên SH17 (so với +0,05 trên val cùng nguồn) → cần **dữ liệu đúng miền**, không phải mô hình lớn hơn.
3. **Hai lớp quan trọng nhất cho luật "thiếu mũ" vẫn ổn:** `person` 0,79 – 0,80 và `no_helmet` 0,70 – 0,73 (thậm chí cao hơn trên val vì đầu trần trong SH17 thường lớn, rõ).
4. **`helmet`, `vest` có precision rất thấp (0,13 – 0,30):** mô hình báo nhiều mũ/áo mà nhãn không có. Giả thuyết cần kiểm chứng bằng thư viện ca sai (mục 5): (a) khác định nghĩa nhãn – SH17 tách `safety-suit` (bộ đồ bảo hộ, đã bỏ) mà mô hình dễ coi là áo phản quang, và có nhiều loại mũ khác mũ bảo hộ; (b) **mũ không được gán nhãn** – nghiên cứu khả thi trên SH17 ghi nhận 12/19 lỗi "mũ trên đầu trần" thực ra là mũ bảo hộ thật bị bỏ sót nhãn.
5. **Hệ quả cho an toàn:** dự đoán `helmet` sai sẽ khiến luật coi người là "đã đội mũ" → **bỏ sót vi phạm**. Đây là lý do đề xuất bước **kiểm tra lại vùng đầu** (head-check) ở Phase 2.
6. **Nghiệm thu Phase 1:** mục tiêu mAP50 ≥ 0,60 trên tập khác miền **chưa đạt** (0,445 / 0,462); đạt trên val cùng nguồn (0,762 / 0,814). Báo cáo trung thực cả hai.

## 5. Phân tích lỗi (YOLO26s trên SH17-test, `src/safesight/data/error_gallery.py`)

Ghép dự đoán (ngưỡng 0,35) với nhãn theo IoU ≥ 0,5; xem trực tiếp 20 ảnh nhiều lỗi nhất và đối chiếu ảnh gốc khi cần.

**Lỗi trên các lớp có nhãn**

| Loại | Lớp | Số ca |
|---|---|---|
| Bỏ sót | `no_helmet` | 753 |
| Bỏ sót | `Person` | 668 |
| Bỏ sót | `gloves` | 469 |
| Báo nhầm | `vest` | 403 |
| Báo nhầm | `Person` | 220 |
| Báo nhầm | `gloves` | 219 |
| Báo nhầm | `no_helmet` | 156 |
| Nhầm lớp | `no_helmet` → `helmet` | 134 |
| Báo nhầm | `helmet` | 128 |
| Bỏ sót | `vest` / `helmet` | 69 / 40 |

Lần chạy đầu còn đếm cả dự đoán của các lớp SH17 **không gán nhãn** (`no_gloves` 2.129, `no_vest` 1.250, `goggles` 541, `boots` 180…) – đó **không phải lỗi** vì không có nhãn để so; công cụ đã được sửa để chỉ chấm các lớp có nhãn trong tập.

**Bốn nhóm nguyên nhân quan sát được**

1. **Người tí hon trong ảnh toàn cảnh** (sân ga, mỏ lộ thiên chụp từ xa): phần lớn ca bỏ sót `Person`. Người chỉ cao vài chục pixel sau khi thu về 640 px – ngoài phạm vi sử dụng của SafeSight (camera đặt gần khu máy, người cao ≥ 100 px). Công cụ xếp hạng nay bỏ qua lỗi trên vật có cạnh < 24 px.
2. **Nhãn SH17 bị thiếu (label noise):** ở ảnh công nhân đào hố trên đường (`pexels-photo-13937297`), đối chiếu ảnh gốc cho thấy **cả 4 công nhân đều đội mũ bảo hộ, 1 người mặc áo phản quang**, nhưng nhãn chỉ có `Person` và `gloves`. Các dự đoán `helmet` 0,75 – 0,85 và `vest` 0,89 bị tính là "báo nhầm" thực ra **đúng**. → precision `helmet`/`vest` trên SH17 bị đánh giá **thấp hơn thực tế**, và nhãn `no_helmet` suy ra từ `head` có thể sai ở nơi mũ không được gán nhãn. Khớp với nghiên cứu khả thi trên SH17 (12/19 lỗi "mũ trên đầu trần" là mũ thật bị bỏ sót nhãn).
3. **Cảnh đông người trong nhà, che khuất lẫn nhau** (`pexels-photo-10871621`, hành lang tủ điện): bỏ sót `vest` và `Person` thật – lỗi thật của mô hình, do dữ liệu huấn luyện công trường ít cảnh trong nhà chật hẹp.
4. **Trang phục lao động khác công trường** (ngư dân với quần yếm chống nước, `pexels-photo-3942369`): mô hình đoán `vest`/`helmet` trên quai đeo và mũ thường, và nhầm đầu trần thành `helmet` – lỗi khác miền thật.

### 5.1 Kiểm tra nhãn có hệ thống: 60 ca lỗi liên quan `helmet`

Cắt riêng 60 ca lỗi đầu tiên có dính `helmet` (`error_gallery --audit helmet`: 25 nhầm lớp `no_helmet → helmet`, 21 bỏ sót `helmet`, 14 báo nhầm `helmet`), xem từng ca và phân loại:

| Nhóm | Số ca | Tỷ lệ | Ví dụ |
|---|---|---|---|
| **Mô hình gọi mũ/khăn thường là `helmet`** | **30** | **50%** | mũ lưỡi trai, mũ vải, mũ len, mũ thủy thủ, mũ Noel (17); **khăn trùm đầu hijab / khăn quấn (8)**; chụp tai chống ồn (1); đầu tóc tối màu / nhìn từ sau (4) |
| Mô hình bỏ sót mũ bảo hộ thật | 20 | 33% | người tí hon < 20 px (15); mờ, bị che, chỉ thấy một phần (5) |
| **Nhãn SH17 sai** (mũ bảo hộ thật nhưng không gán nhãn, nên `no_helmet` suy ra bị sai) | 7 | 12% | công nhân đội mũ bảo hộ trong ảnh đen trắng, công nhân đội mũ trắng cúi đầu |
| Không xác định được | 3 | 5% | vật thể mờ, không rõ là gì |

**Kết luận**
1. **Nhãn thiếu có thật nhưng không phải nguyên nhân chính** (12%). Precision `helmet` trên SH17 bị đánh giá thấp một phần, nhưng phần lớn lỗi là của mô hình.
2. **Điểm yếu thật: mô hình chưa phân biệt "mũ bảo hộ" với "thứ gì đó trên đầu".** Dữ liệu công trường hầu như chỉ có hai trường hợp – mũ bảo hộ hoặc đầu trần – nên mô hình học được quy tắc sai "có vật trên đầu = mũ bảo hộ".
3. **Rủi ro an toàn và công bằng:** người đội mũ lưỡi trai hoặc **phụ nữ đội khăn hijab** bị coi là "đã đội mũ bảo hộ" → **không bị cảnh báo dù không được bảo vệ**. Với người đội hijab, đây vừa là lỗ hổng an toàn vừa là thiên lệch theo nhóm người dùng – cần báo cáo và kiểm tra riêng.
4. **Bỏ sót chủ yếu ở người tí hon** (15/20), ngoài phạm vi sử dụng (camera đặt gần khu máy).

**Hướng xử lý (Phase 2):** bước **kiểm tra lại vùng đầu** – bộ phân loại nhỏ chạy trên ảnh cắt vùng đầu của từng người, được huấn luyện với **mẫu âm khó** (mũ lưỡi trai, mũ vải, mũ len, khăn trùm đầu, chụp tai, tóc) lấy từ chính các ca `no_helmet` của SH17 và Construction-PPE; đo cải thiện bằng tỷ lệ báo nhầm `helmet` trên nhóm "mũ thường" và nhóm "khăn trùm đầu" riêng biệt.

## 6. Demo

**Luồng xử lý** (`python -m src.safesight.detect`): khung hình → YOLO26s + ByteTrack (gắn ID từng người) → gán PPE theo vùng cơ thể (`rules.py`) → luật vùng + trạng thái máy → **cảnh báo theo đợt vi phạm** (bắt đầu khi vi phạm có ở 5/8 khung, kết thúc khi vắng ~2 giây, mỗi đợt báo một lần, gộp theo người) → **làm mờ vùng đầu** → vẽ vùng, hộp, bảng cảnh báo tiếng Việt → ghi video.

Không có đồ bảo hộ để tự quay nên dùng 3 video miễn phí trên Pexels; trạng thái máy tự đổi mỗi 3 giây (`--machine-schedule 3`) để mô phỏng chu kỳ máy dập.

```bash
python -m src.safesight.detect --source data/raw/demo-videos/pexels-8964929.mp4 --weights models/v0.1-s.pt --device 0 --no-show --machine-schedule 3 --save runs/demo/pexels-8964929.mp4
```

| Cảnh | Nội dung video | Cảnh báo của hệ thống | Đánh giá |
|---|---|---|---|
| 1 | Thợ xây cận cảnh, đủ mũ (có người quấn khăn dưới mũ), áo, găng | 2 × "vào vùng cấm khi máy chạy" khi máy chạy | ✅ Đúng. Bản đầu báo nhầm "thiếu mũ" cho người bị khung hình cắt mất đầu → **đã sửa luật**: người có hộp chạm mép trên không bị kết luận về mũ/kính |
| 2 | Công nhân đội mũ tối màu, mặc áo phản quang, đi quay lưng | 4 × "vào vùng cấm" theo các chu kỳ máy chạy; 1 × "thiếu mũ bảo hộ" | ⚠️ Cảnh báo vùng cấm đúng; **"thiếu mũ" là báo nhầm** – mũ tối màu nhìn từ phía sau không được nhận ra. Một lần cảnh báo vùng cấm bị lặp trong cùng chu kỳ do người không được phát hiện liên tục > 2 giây |
| 3 | Công nhân đội mũ vàng, **không mặc áo phản quang** | "thiếu áo phản quang"; "vào vùng cấm" khi máy chạy | ✅ Đúng |

**Tốc độ end-to-end** (gồm giải mã video, suy luận, luật, vẽ chữ tiếng Việt, ghi video; GPU Quadro RTX 3000): 12,8 FPS (video 1080p), 14,9 FPS (1080p), 5,5 FPS (4K – giải mã và thu nhỏ ảnh 4K chiếm phần lớn thời gian). Suy luận YOLO26s chỉ ~8 ms/ảnh → phần còn lại (vẽ, ghi video, khung hình lớn) là việc tối ưu ở Phase 3.

## 7. Hạn chế & kế hoạch Phase 2

**Hạn chế**
1. **Khoảng cách miền lớn:** mAP50 5 lớp giảm 0,83 → 0,45 khi chuyển từ ảnh công trường sang ảnh nhà máy; mô hình lớn hơn (s) gần như không giúp (+0,017).
2. **Nhầm vật trên đầu thành mũ bảo hộ** (mũ thường, khăn hijab) → người không được bảo vệ mà không bị cảnh báo; đồng thời là **thiên lệch** với người đội khăn trùm đầu.
3. **Mũ tối màu nhìn từ phía sau** bị bỏ sót (demo cảnh 2).
4. **Lớp `no_*` có recall thấp** (0,26 – 0,66 trên val), ít mẫu huấn luyện.
5. **Chưa có video thật tại hiện trường**: demo dùng video Pexels; tập test khác miền dùng SH17 (nhãn mũ thiếu ~12% theo kiểm tra 60 ca).
6. FPS end-to-end mới đo trên GPU laptop; chưa tối ưu và chưa đo trên CPU / thiết bị biên.

**Kế hoạch Phase 2 (A4, 22 – 26/12)**
- **Head-check (tính mới):** bộ phân loại nhỏ trên ảnh cắt vùng đầu, học với **mẫu âm khó** (mũ thường, khăn, tóc – lấy từ các đầu `no_helmet` của SH17 và Construction-PPE), bỏ phiếu theo `track_id`; đo tỷ lệ báo nhầm `helmet` riêng nhóm mũ thường và nhóm khăn trùm đầu trước / sau.
- **Mô hình v0.2:** thêm dữ liệu đúng miền (SH17-train) cho các lớp có nhãn đầy đủ (`person`, `no_helmet`); lưu ý SH17 không có nhãn ủng, kính, `no_vest`… nên không đưa thẳng vào huấn luyện 12 lớp.
- **Hệ thống end-to-end:** nhật ký vi phạm (SQLite) + ảnh bằng chứng đã làm mờ, dashboard Gradio 2 vai trò, cấu hình vùng theo camera.
- Ghi lại số đo trước / sau cho từng thay đổi trên cùng tập SH17-test.
