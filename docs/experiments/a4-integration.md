# A4 – Tích hợp end-to-end & experiment tracking

> Trạng thái: **xong** – thí nghiệm R1–R5 (mục 1–3), hệ thống end-to-end và video demo webcam (mục 4). Video: https://youtu.be/YD3N3OqHtnY

**Tóm tắt kết luận**
1. Khi detector chỉ học ảnh công trường (v0.1), head-check giảm 81% số người không đội mũ bị bỏ sót trên ảnh nhà máy.
2. Khi detector được học thêm ảnh nhà máy (v0.2), **chính detector đã đạt mức đó**: bỏ sót 22, sensitivity 0,990. Phần lớn cải thiện của R3 vì vậy đến từ **dữ liệu đúng miền**, không phải từ kiến trúc hai tầng.
3. Head-check vẫn có ích như **ý kiến thứ hai**: kết hợp hai bên cho phép chọn điểm vận hành, ưu tiên ít bỏ sót (9) hoặc ít báo nhầm (7). Điểm vận hành sẽ chọn trên val ở A5.
> Mọi run được ghi trong MLflow (`mlflow ui --backend-store-uri sqlite:///mlflow.db`, experiment `safesight-a4`).

## 1. Thí nghiệm head-check (R2 → R3)

### 1.1 Vấn đề

Kiểm tra 60 ca lỗi `helmet` ở A3 (`a3-prototype.md` mục 5.1): **50%** là detector coi mũ lưỡi trai, mũ vải, **khăn hijab** là mũ bảo hộ → người không được bảo vệ mà không bị cảnh báo, và thiên lệch với người đội khăn trùm đầu.

### 1.2 Phương pháp

- **Dữ liệu** (`src/safesight/data/make_head_crops.py`): cắt vùng đầu vuông (nới 30% mỗi phía, 128×128) từ nhãn `helmet` / `no_helmet`.
  - Construction-PPE train/val → train/val; SH17-train (chia theo nhiếp ảnh gia) → train (~10% → val); **SH17-test → test**.
  - Đầu `no_helmet` của SH17 gồm rất nhiều mũ thường, khăn trùm, tóc → **mẫu âm khó** mà dữ liệu công trường thiếu.
  - Giới hạn `no_helmet` ≤ 2 × `helmet` ở train/val; bỏ đầu < 12 px.

  | Split | helmet | no_helmet | Bỏ (quá nhỏ) |
  |---|---|---|---|
  | train | 1.846 | 3.687 | 353 |
  | val | 388 | 745 | 91 |
  | test (SH17) | 107 | 2.239 | 166 |

- **Mô hình:** `yolo26n-cls` (1,5 triệu tham số, 3,2 MB), `imgsz=128`, AdamW, dừng sớm ở epoch 25 (tốt nhất epoch 15), 3 phút trên GPU; **top-1 trên val 0,974**.
- **Khi chạy** (`src/safesight/head_check.py`): mỗi người → hộp đầu (ưu tiên hộp detector trong vùng đầu, nếu không có thì ước lượng) → phân loại → **trung bình xác suất theo `track_id` qua 8 khung** → thay kết quả `helmet` / `no_helmet` của detector trước khi vào luật an toàn.
- **Đánh giá** (`src/safesight/eval_head.py`): mỗi đầu có nhãn trong SH17-test là một mẫu (định vị theo nhãn). Detector: "có mũ" nếu một hộp `helmet` che ≥ 30% đầu và tin cậy hơn hộp `no_helmet` che đầu đó. Head-check: bộ phân loại trên ảnh cắt quanh đầu. **Lớp dương = không đội mũ.** CI 95% bằng bootstrap 1.000 lần theo ảnh.

### 1.3 Kết quả trên SH17-test (2.346 đầu, 1.398 ảnh)

| Hệ thống | Sensitivity – phát hiện người không đội mũ [CI 95%] | Specificity – không báo nhầm người đội mũ [CI 95%] | Bỏ sót (FN) | Báo nhầm (FP) |
|---|---|---|---|---|
| R1 · Detector YOLO26n v0.1 | 0,927 [0,914; 0,939] | 0,748 [0,654; 0,845] | 164 | 27 |
| R2 · Detector YOLO26s v0.1 | 0,916 [0,902; 0,929] | 0,850 [0,785; 0,917] | 187 | 16 |
| **R3 · + Head-check (ngưỡng 0,5)** | **0,984 [0,977; 0,990]** | **0,879 [0,820; 0,932]** | **35** | **13** |

Với giao thức định vị theo nhãn, kết quả head-check **không phụ thuộc detector** (chạy với v0.1-n hay v0.1-s đều ra đúng 35 FN / 13 FP) → bảng đo riêng bộ phân loại; ảnh hưởng của việc detector tìm sai đầu sẽ đo end-to-end trên video.

**Số người không đội mũ bị bỏ sót giảm 81% (187 → 35)** so với detector `s`, 79% (164 → 35) so với detector `n`, khoảng tin cậy của sensitivity không chồng lấn → cải thiện có ý nghĩa thống kê. Specificity tăng nhẹ (0,850 → 0,879) nhưng khoảng tin cậy chồng lấn (chỉ 107 đầu đội mũ trong test) → **chưa kết luận được** về báo nhầm.

**Quét ngưỡng head-check**

| Ngưỡng (xác suất có mũ) | Sensitivity | Specificity |
|---|---|---|
| 0,30 | 0,979 | 0,925 |
| 0,40 | 0,981 | 0,897 |
| 0,50 | 0,984 | 0,879 |
| 0,60 | 0,986 | 0,860 |
| 0,70 | 0,989 | 0,813 |

Ngưỡng 0,3 cho specificity cao hơn mà sensitivity vẫn ≥ 0,97. Bảng này đo **trên test** nên chỉ để tham khảo; ngưỡng chính thức sẽ chọn trên val theo ngân sách báo động ở A5.

### 1.4 Kiểm tra lại 60 ca lỗi của A3 theo nhóm

Chạy bộ phân loại trên đúng các ca detector đã sai (định vị bằng hộp của ca lỗi):

| Nhóm (theo kiểm tra tay ở A3) | Head-check đúng |
|---|---|
| **Khăn hijab / khăn quấn đầu** | **8 / 8** |
| Mũ thường (lưỡi trai, vải, len, Noel) | 12 / 17 |
| Tóc / đầu tối màu, chụp tai | 4 / 4 |
| **Mũ bảo hộ thật nhưng nhãn SH17 thiếu** | **7 / 7** (head-check nói "có mũ" – đúng thực tế) |
| Mũ bảo hộ thật bị mờ / che | 3 / 5 |
| Người tí hon (< 12 px) | ngoài phạm vi |
| **Tổng** | **35 / 42 (83%)** |

→ Head-check **xử lý được lỗ hổng an toàn và thiên lệch với khăn hijab** trên các ca đã quan sát; mũ thường vẫn còn 5/17 ca sai → hướng cải thiện: thêm mẫu mũ thường.

### 1.5 Giới hạn của thí nghiệm này

1. **Định vị theo nhãn:** đánh giá dùng hộp đầu của nhãn; khi chạy thật hộp đầu lấy từ detector / ước lượng nên kết quả thực tế có thể thấp hơn. Đo end-to-end trên video ở mục sau.
2. **Không chỉ do kiến trúc:** bộ phân loại học thêm ảnh SH17-train (đúng miền nhà máy), còn detector v0.1 chỉ học ảnh công trường. Run R4 (detector v0.2 cũng học SH17-train) tách bạch hai yếu tố "thêm dữ liệu đúng miền" và "bước kiểm tra vùng đầu".
3. **Nhiễu nhãn SH17:** một phần đầu `no_helmet` thực ra có mũ không được gán nhãn (7/7 ca ở mục 1.4) → một số "bỏ sót" và "báo nhầm" của cả hai hệ thống là do nhãn.
4. **Ít đầu đội mũ trong test** (107) → khoảng tin cậy specificity rộng.

## 2. Các run (ROADMAP mục 2.11)

| Run | Hệ thống | Trạng thái |
|---|---|---|
| R1 | Detector YOLO26n v0.1 | ✅ |
| R2 | Detector YOLO26s v0.1 | ✅ |
| R3 | R2 + head-check | ✅ |
| R4 | Detector v0.2 (Construction-PPE + SH17-train) | ✅ (mục 3) |
| R5 | R4 + head-check (2 luật kết hợp) | ✅ (mục 3) |

### 2.1 Lần chạy thử v0.2 – chọn mô hình sai miền

Lần đầu tinh chỉnh `v0.1-s` trên Construction-PPE + toàn bộ SH17-train, **chọn mô hình bằng val Construction-PPE**, `patience=10`:

| Epoch | 1 | 2 | 5 | 10 | 11 |
|---|---|---|---|---|---|
| mAP50 val Construction-PPE | **0,777** | 0,752 | 0,757 | 0,773 | 0,773 |

- Early stopping dừng ở epoch 11 và **giữ epoch 1**, mô hình mới học SH17 được một epoch. Từ epoch 2, mAP vẫn đang tăng lại.
- Mọi epoch đều thấp hơn v0.1-s (0,814) trên val công trường. Nguyên nhân dự kiến: ảnh SH17 chiếm 89% dữ liệu và **không có nhãn** ủng, kính, xe nâng, `no_*`, nên các vật đó bị học thành nền. Ví dụ: `no_goggle` giảm 0,567 → 0,398, `no_vest` giảm 0,719 → 0,642.
- **Lỗi thiết kế:** val chỉ có ảnh công trường nên đo sai mục tiêu (thích nghi với nhà máy). Dùng SH17-test để chọn thì lại rò rỉ tập kiểm tra.
- **Sửa:** `src/safesight/data/split_fit.py` tách ~12% nhiếp ảnh gia của SH17-train làm val (779 ảnh, 195 nhiếp ảnh gia; fit còn 5.676 ảnh). Val mới = val Construction-PPE + val SH17 (979 ảnh). SH17-test vẫn chưa được dùng để chọn bất cứ thứ gì.
- Lần chạy thử này **không được đánh giá trên SH17-test**, để kết quả R4 không bị chọn theo tập kiểm tra.
- 4 ảnh SH17 lỗi định dạng (`pexels-photo-43481**`) bị Ultralytics bỏ qua, ảnh hưởng không đáng kể.

## 3. R4 – v0.2 học thêm ảnh nhà máy, R5 – kết hợp với head-check

**Huấn luyện:**
- Tinh chỉnh từ `v0.1-s` trên Construction-PPE train cộng SH17 fit (6.476 ảnh), 30 epoch, ~75 phút.
- Chọn mô hình trên val gộp (Construction-PPE val cộng SH17 val, 979 ảnh). mAP50 trên val gộp tăng đều từ 0,720 lên **0,779**, tốt nhất ở epoch 29–30, nên có thể chưa bão hòa.

### 3.1 mAP (Ultralytics val)

| Tập | v0.1-s mAP50 | v0.2-s mAP50 | v0.1-s mAP50-95 | v0.2-s mAP50-95 |
|---|---|---|---|---|
| **SH17-test** (nhà máy, nhiếp ảnh gia chưa thấy) | 0,462 | **0,634** | 0,291 | **0,463** |
| Construction-PPE val (công trường) | **0,814** | 0,803 | **0,601** | 0,589 |

- **SH17-test, theo lớp:** `no_helmet` 0,726 → **0,910**; `helmet` 0,322 → 0,585; `gloves` 0,303 → 0,495; `Person` 0,802 → 0,898.
  - **Đạt mục tiêu khác miền ≥ 0,60** đặt ở Phase 1 (0,634).
- **Construction-PPE:** gần như giữ nguyên (−0,011). Riêng **`no_goggle` giảm 0,567 → 0,446** và `forklift` giảm 0,851 → 0,816.
  - Đây là cái giá của việc ảnh SH17 không có nhãn kính và xe nâng, nên các vật đó bị học thành nền.
  - Với 82 đối tượng `no_goggle`, mức giảm này cần kiểm chứng thêm.
- **Tốc độ không đổi:** cùng kiến trúc, 6,1 ms mỗi ảnh trên GPU.

### 3.2 Theo từng đầu (cùng giao thức mục 1.2)

| Hệ thống | Sensitivity [CI 95%] | Specificity [CI 95%] | Bỏ sót (FN) | Báo nhầm (FP) |
|---|---|---|---|---|
| R2 · Detector v0.1-s | 0,916 [0,902; 0,929] | 0,850 [0,785; 0,917] | 187 | 16 |
| R3 · Head-check | 0,984 [0,977; 0,990] | 0,879 [0,820; 0,932] | 35 | 13 |
| **R4 · Detector v0.2-s** | **0,990 [0,986; 0,994]** | 0,832 [0,752; 0,916] | 22 | 18 |
| R5a · v0.2 + head-check – *cả hai đồng ý mới coi là có mũ* | **0,996 [0,993; 0,998]** | 0,776 [0,687; 0,860] | **9** | 24 |
| R5b · v0.2 + head-check – *một bên nói có mũ là đủ* | 0,979 [0,970; 0,986] | **0,935 [0,890; 0,976]** | 48 | **7** |

Hai luật kết hợp được định trước, không chọn theo kết quả test.

**Đọc kết quả:**
- **R2 → R4: dữ liệu đúng miền là yếu tố chính.** Bỏ sót giảm 187 → 22 (−88%) mà không cần bước thêm. Đây là câu trả lời cho giới hạn 2 ở mục 1.5.
- **R4 so với R3:** detector v0.2 có sensitivity cao hơn head-check đứng riêng (0,990 so với 0,984, CI chạm nhau). Vì vậy **head-check không còn nên thay thế detector** như cách `HeadCheck` đang làm khi chạy thật.
- **R5: hai mô hình sai ở những chỗ khác nhau**, nên kết hợp tạo ra hai điểm vận hành rõ ràng:
  - *R5a – ưu tiên an toàn:* bỏ sót giảm thêm 22 → 9 (−59%), đổi lại báo nhầm tăng 18 → 24.
  - *R5b – ưu tiên ít làm phiền:* báo nhầm giảm 18 → 7 (−61%), đổi lại bỏ sót tăng 22 → 48.
  - CI specificity rất rộng vì chỉ có 107 đầu đội mũ, nên chưa kết luận chắc chắn về báo nhầm.
- **Hệ quả cho sản phẩm:**
  - Dùng **v0.2** làm detector mặc định.
  - Đổi head-check từ "thay thế" sang "**kết hợp**", luật chọn được theo từng camera.
  - Ngưỡng và luật chọn trên val theo ngân sách báo động ở A5.

### 3.3 Giới hạn bổ sung

1. **SH17-test không còn thật sự "khác miền"** với v0.2. Cùng nguồn Pexels, chỉ khác nhiếp ảnh gia, nên đây là tổng quát hóa sang người chụp mới, chưa phải sang camera nhà máy thật. Video camera thật (A6) là phép thử còn thiếu.
2. **Trọng số v0.2 dùng dữ liệu SH17 (CC BY-NC-SA 4.0)**, nên chỉ dùng phi thương mại. v0.1 (CC BY 4.0) vẫn là phương án nếu cần dùng thương mại.
3. Mỗi cấu hình chỉ huấn luyện **một seed**, chưa đo độ dao động giữa các lần huấn luyện.

### 3.4 MLflow

Experiment `safesight-a4`:
- **Run mAP:** `eval-<mô hình>-<tập>`, gồm mAP tổng, mAP50 và recall từng lớp, thời gian suy luận.
- **Run theo đầu:** `detector-*`, `detector+head-check-*`, `fusion-and-*`, gồm sensitivity và specificity kèm CI.
- **Run huấn luyện:** Ultralytics ghi tự động vào experiment `runs/train`.
- Mọi run có tag `git_commit`.

![MLflow so sánh R1–R5: tham số khác nhau (detector, head_weights, system, threshold) và sensitivity / specificity kèm CI 95%](img/a4-mlflow-compare.png)

*Từ trái sang: R5 fusion-and (v0.2 + head-check), R4 detector v0.2-s, R1 detector v0.1-n, R3 v0.1-s + head-check, R2 detector v0.1-s.*

- Ghi chú: Có 2 run trùng tên `*-v0.2-s` do chạy lại lúc thêm luật kết hợp; lấy run mới nhất.

## 4. Hệ thống end-to-end

### 4.1 Luồng xử lý

```
camera / video ─► YOLO26s v0.2 + ByteTrack ─► head-check (kết hợp "and") ─► luật vùng + trạng thái máy
   ─► lọc báo động theo đợt (5/8 khung, kết thúc sau ~2 s vắng) ─► cảnh báo trên màn hình (kèm độ tin cậy)
   ─► nhật ký SQLite + ảnh bằng chứng đã làm mờ đầu ─► dashboard Gradio (cán bộ an toàn / quản lý)
```

| Thành phần | File | Ghi chú |
|---|---|---|
| Kết hợp head-check | `head_check.py` (`fuse`, `detector_verdict`) | `--head-mode and` (mặc định, ưu tiên an toàn) / `or` / `override`, theo mục 3.2 |
| Độ tin cậy cảnh báo | `events.violation_confidence` | Hộp `no_<PPE>` trên người nếu có, ngược lại theo hộp người. Dưới 0,5 → "cần người xem" |
| Nhật ký | `events.py` | SQLite `runs/events/events.db`. Ảnh: vùng quanh người, **đầu mọi người bị pixelate trước khi ghi**, không EXIF. Tự xóa sau 30 ngày |
| Dashboard | `dashboard.py` | Chỉ nghe `127.0.0.1`. Tab **Cán bộ an toàn**: bảng cảnh báo, ảnh, xác nhận/bác bỏ có tên người xem và ghi chú. Tab **Quản lý**: theo vùng/loại/ca/ngày, **tỷ lệ bị bác bỏ** (ước lượng tỷ lệ báo nhầm) |
| Thông báo | `draw.py`, `dashboard.py` | "Hỗ trợ an toàn – không thay thế cán bộ an toàn" luôn hiển thị trên video và dashboard |

### 4.2 Chạy thử trên video Pexels (GPU Quadro RTX 3000)

- **Tốc độ:** 300 khung, **18 FPS** cả pipeline: detector v0.2-s, ByteTrack, head-check, luật, vẽ và ghi sự kiện.
- **Sự kiện:** ghi được 4, đủ ảnh bằng chứng đã làm mờ đầu.
  - "Thiếu mũ bảo hộ", độ tin cậy 0,55.
  - "Thiếu áo phản quang", độ tin cậy 0,95.
  - 2 lần "vào vùng cấm khi máy chạy", độ tin cậy 0,95.
- **Dashboard:** đã kiểm tra trên trình duyệt. Chọn cảnh báo thì ảnh hiện ra; bác bỏ thì trạng thái và tỷ lệ bị bác bỏ cập nhật đúng.
- **Test tự động:** 71 test, gồm ghi và đọc nhật ký, làm mờ ảnh bằng chứng, xóa sau 30 ngày, các chế độ kết hợp, và cả pipeline có ghi sự kiện.

### 4.3 Lỗi quyền riêng tư phát hiện khi thử webcam (đã sửa)

**Lỗi:** ngồi sát webcam thì ảnh bằng chứng **vẫn thấy rõ mặt**.
- Vùng làm mờ là 30% phía trên hộp người.
- Người ngồi gần chỉ lộ nửa trên, hộp người kéo xuống tới mép dưới khung hình, nên 30% đó chỉ trùm lên tóc và tường.
- Các ảnh Pexels chụp người đứng xa nên test cũ không bắt được lỗi này.

**Sửa:** `privacy.privacy_boxes`, dùng chung cho video hiển thị và ảnh bằng chứng.
1. Người bị cắt ở mép dưới khung hình: vùng đầu cao bằng 0,6 lần bề rộng hộp người.
2. Luôn làm mờ thêm các hộp `helmet` / `no_helmet` / kính của detector, nới rộng 30%, vì đó chính là vị trí đầu.

Đã thêm test cho trường hợp ngồi sát camera.

**Kiểm tra lại trên webcam:** quay lại sau khi sửa, ghi được 10 sự kiện.
- Gồm thiếu mũ (tin cậy 0,85–1,00), thiếu áo (0,68–0,83), vào vùng cấm (0,76–0,92), có cả cảnh trùm khăn lên đầu.
- **Cả 10 ảnh bằng chứng đều đã làm mờ mặt.**
- Kiểm tra KPI riêng tư trên nhiều người và nhiều góc camera hơn để ở A6.

**Video demo webcam:** `runs/demo/a4-webcam-realtime.mp4`, 41 giây, ghi bằng `--save` nên mặt đã làm mờ ngay trong file. **Link YouTube: https://youtu.be/YD3N3OqHtnY**
- Bản ghi đầu bị tua nhanh 3×: webcam báo 30 FPS, nhưng pipeline chỉ xử lý được khoảng 9 FPS.
- Đã sửa trong `detect.py`: với camera trực tiếp, khung được ghi theo đồng hồ thật.

**Dashboard (vai trò cán bộ an toàn)** sau buổi quay webcam:
- Bảng có 11 cảnh báo.
- Cảnh báo #4 "thiếu mũ bảo hộ" có độ tin cậy 1,00 và ảnh bằng chứng đã làm mờ mặt.
- Đã được **xác nhận** bởi người xem, kèm ghi chú.

![Dashboard SafeSight: cán bộ an toàn xác nhận cảnh báo #4, ảnh bằng chứng đã làm mờ mặt](img/a4-dashboard.png)

### 4.4 Kịch bản video demo 1 phút (webcam)

Hai terminal: `python -m src.safesight.dashboard` và `python -m src.safesight.detect --source 0 --head-check models/head-check.pt`.

| Giây | Cảnh | Kỳ vọng |
|---|---|---|
| 0–8 | Giới thiệu: cửa sổ demo + dòng "Hỗ trợ an toàn – không thay thế cán bộ an toàn" | Vùng `khu-may-dap` màu vàng (máy dừng) |
| 8–20 | Bước vào nửa dưới khung hình, **không đội mũ** | Sau ~0,5 s: "Người #n · thiếu mũ bảo hộ · tin cậy …" |
| 20–30 | Đội **mũ lưỡi trai** / quấn khăn | Vẫn cảnh báo thiếu mũ bảo hộ (head-check không coi mũ thường là mũ bảo hộ) |
| 30–40 | Bấm `m` (máy chạy) | Vùng chuyển đỏ, thêm "vào vùng cấm khi máy chạy" |
| 40–55 | Chuyển sang dashboard: cảnh báo mới nhất, ảnh đã làm mờ đầu, bấm **Xác nhận** / **Bác bỏ**; tab Quản lý | Trạng thái và tỷ lệ bị bác bỏ cập nhật |
| 55–60 | (Tùy chọn) video Pexels có mũ + áo | Không cảnh báo |

Nếu không có mũ bảo hộ thật, cảnh "đội đúng mũ thì hết cảnh báo" được thay bằng video Pexels ở giây 55–60.

### 4.5 Tự review PR (checklist)

- [x] Không commit dữ liệu, video, trọng số, `mlflow.db`, `runs/` (`.gitignore`)
- [x] Ảnh bằng chứng luôn qua `evidence_crop`, nên đầu đã bị làm mờ trước khi ghi đĩa. Có test kiểm tra
- [x] Dashboard chỉ nghe `127.0.0.1`. Chỉ phục vụ thư mục ảnh bằng chứng (`allowed_paths`)
- [x] Thí nghiệm có kiểm soát: cùng tập test, đổi một yếu tố mỗi run. Luật kết hợp định trước. Không chọn mô hình theo test
- [x] Kết quả âm được ghi rõ: lần thử v0.2 sai thiết kế; head-check không còn hơn detector khi có dữ liệu đúng miền
- [ ] CI xanh trên PR
