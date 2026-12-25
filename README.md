# SafeSight Edge – Camera AI giám sát đồ bảo hộ & vùng nguy hiểm

> **WASH 2 · Nhóm 3 – Camera AI** · Đề tài tham chiếu: MFG-20 *PPE & Zone Safety Agent*

SafeSight Edge là **camera AI chạy offline trên thiết bị** (v1.0: CPU laptop, OpenVINO INT8; mục tiêu tiếp theo: Raspberry Pi 5 + Hailo-8L) lắp tại khu vực nguy hiểm trong xưởng (máy dập, xe nâng, kho hóa chất). Hệ thống **phát hiện công nhân thiếu đồ bảo hộ** (v1.0: mũ bảo hộ và áo phản quang; kính, găng chưa đánh giá đủ) và **người đi vào vùng cấm khi máy đang chạy**, rồi cảnh báo ngay tại chỗ và báo cho cán bộ an toàn. Toàn bộ xử lý diễn ra **trên thiết bị**: video không rời khỏi xưởng, khuôn mặt được làm mờ trước khi lưu bằng chứng.

> **v1.0** · [Model card](docs/model_card.md) (phạm vi, kết quả có CI, giới hạn) · [Changelog](CHANGELOG.md) · [Báo cáo kỹ thuật](docs/writeup/writeup.md) · Cài đặt: `bash scripts/setup.sh`

> ⚠️ **Mục đích sử dụng:** hỗ trợ cán bộ an toàn phát hiện nguy cơ sớm. Hệ thống **không thay thế** quy trình an toàn lao động và **không dùng để chấm công, xếp hạng hay xử phạt cá nhân**. Mọi cảnh báo nghiêm trọng đều được người phụ trách xác nhận (human-in-the-loop).

---

## Vì sao cần SafeSight Edge

- Năm 2024, Việt Nam xảy ra **8.286 vụ tai nạn lao động, 727 người chết**, thiệt hại khoảng **42.565 tỷ đồng**; các ngành rủi ro cao gồm xây dựng, cơ khí, luyện kim, sản xuất vật liệu ([Thông báo 630/TB-BLĐTBXH](https://thuvienphapluat.vn/van-ban/Lao-dong-Tien-luong/Thong-bao-630-TB-BLDTBXH-2025-tinh-hinh-tai-nan-lao-dong-2024-644581.aspx)).
- Giám sát bằng mắt người không xuể: một cán bộ an toàn không thể nhìn mọi máy, mọi ca.
- Camera AI trên cloud tốn băng thông, chậm và gửi hình ảnh công nhân ra ngoài nhà máy.

## Cách hoạt động

```
Camera → YOLO26s phát hiện người + đồ bảo hộ (OpenVINO INT8 trên CPU)
       → Head-check: bộ phân loại vùng đầu kiểm tra lại "có mũ bảo hộ"
       → Theo dõi từng người (tracking) → Gán đồ bảo hộ đúng vị trí cơ thể
       → Đối chiếu luật vùng: vùng nào bắt buộc PPE gì, máy có đang chạy không
       → Lọc báo động giả (N/M khung) → Cảnh báo đèn/còi + thông báo cán bộ an toàn
       → Lưu ảnh bằng chứng ĐÃ LÀM MỜ mặt + nhật ký vi phạm → Dashboard tuân thủ theo khu vực/ca
```

## Điểm mới so với các hệ thống phát hiện PPE thông thường

| # | Tính năng | Giải quyết vấn đề gì |
|---|---|---|
| 1 | **Gán PPE theo vị trí cơ thể**: mũ phải ở vùng đầu, áo ở vùng thân | Tránh tính "đúng" khi công nhân cầm mũ trên tay hoặc mũ treo cạnh máy |
| 2 | **Luật theo vùng & trạng thái máy**: chỉ báo xâm nhập khi máy đang chạy | Giảm báo động giả khi máy dừng để bảo trì |
| 3 | **Cảnh báo theo đợt vi phạm**: bắt đầu khi vi phạm lặp lại N trong M khung, kết thúc khi vắng mặt liên tục ~2 giây | Một khung hình nhiễu không gây còi giả; mỗi đợt chỉ báo một lần, không báo lặp |
| 4 | **Riêng tư từ thiết kế**: xử lý trên thiết bị, làm mờ mặt, chỉ lưu sự kiện vi phạm | Tuân thủ Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP |
| 5 | **Tối ưu edge**: OpenVINO INT8 (10,5 MB), đo FPS/độ trễ/kích thước mô hình | 21,6 FPS trên CPU laptop, không cần GPU hay Internet |
| 6 | **Biết nói "không chắc chắn"**: ca mơ hồ chuyển người xem thay vì tự quyết | Không bỏ sót nguy hiểm, không báo bừa |

## KPI nghiệm thu và kết quả v1.0

Số liệu trên tập test (CI 95%), chi tiết trong [model card](docs/model_card.md).

| Chỉ số | Mục tiêu | v1.0 | |
|---|---|---|---|
| mAP@0.5 người & PPE | ≥ 0,70 | Công trường 0,789 [0,756; 0,825] · nhà máy 0,617 [0,550; 0,712] | ✅ / ❌ |
| Độ nhạy phát hiện thiếu mũ | ≥ 0,90 | 0,987 [0,980; 0,992] (specificity 0,897) | ✅ |
| Báo động giả | ≤ 2 lần / giờ / camera | 368 / giờ [201; 617] (video ngắn) | ❌ (#46) |
| Tốc độ | ≥ 5 FPS trên CPU; ≥ 15 FPS trên Pi 5 | 21,6 FPS CPU · 16,3 FPS khi giới hạn 4 nhân (proxy, chưa đo trên Pi) | ✅ |
| Độ bền khi thiếu sáng / nhiễu / mờ | Suy giảm mAP ≤ 15% | Đạt ở mức nhẹ – vừa; ảnh nén nặng vẫn kém; có cảnh báo chất lượng ảnh | ⚠️ |
| Ổn định | Chạy 30 phút; tự phục hồi khi mất camera | 30 phút không sập; tự kết nối lại | ✅ |
| Riêng tư | 100% ảnh bằng chứng đã làm mờ mặt; 0 video thô rời thiết bị | Test tự động; không lưu video; tự xóa sau 30 ngày | ✅ |
| Tái lập | Người ngoài chạy demo trong ≤ 15 phút | Chờ peer review | ⏳ |

## Dữ liệu

| Dataset | Vai trò | Licence |
|---|---|---|
| [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe) | Huấn luyện chính: mũ, áo, găng, ủng, kính + các lớp **thiếu PPE** (`no_helmet`, `no_vest`…) | CC BY 4.0 |
| [SH17](https://github.com/ahmadmughees/SH17dataset) | **Tập test khác miền** (ảnh nhà máy, chia theo nhiếp ảnh gia) và dữ liệu bổ sung | CC BY-NC-SA 4.0 (chỉ phi thương mại) |
| [Video Pexels](https://www.pexels.com/license/) | Video demo | Giấy phép Pexels (miễn phí) |
| Video tự quay | Kiểm thử thực tế (Phase 4); chỉ quay người có đồng ý | Nội bộ, không công bố |

Lệnh tải dữ liệu: xem [docs/ROADMAP.md](docs/ROADMAP.md#9-dữ-liệu--lệnh-tải). Dữ liệu đặt trong `data/` (đã chặn trong `.gitignore`), **không commit**.

## Cấu trúc thư mục

```
├── README.md
├── LICENSE                     # AGPL-3.0 (theo Ultralytics); dữ liệu theo licence riêng
├── requirements.txt            # Lõi + test (dùng cho CI)
├── requirements-ml.txt         # Huấn luyện, suy luận, demo
├── src/safesight/
│   ├── detect.py               # Demo thời gian thực: camera → phát hiện → luật → cảnh báo → nhật ký
│   ├── detector.py             # Bọc YOLO26 + ByteTrack, ánh xạ lớp
│   ├── head_check.py           # Kiểm tra lại vùng đầu (mũ thường, khăn ≠ mũ bảo hộ), kết hợp với detector
│   ├── rules.py                # Gán PPE theo cơ thể, luật vùng, lọc báo động theo đợt
│   ├── events.py               # Nhật ký vi phạm SQLite + ảnh bằng chứng đã làm mờ, tự xóa sau 30 ngày
│   ├── dashboard.py            # Gradio: cán bộ an toàn (xác nhận/bác bỏ) + quản lý (thống kê)
│   ├── privacy.py              # Làm mờ mặt, xóa EXIF
│   ├── evaluate.py, eval_head.py, stats.py, tracking.py   # Đánh giá, CI bootstrap, MLflow
│   └── data/                   # Công cụ dữ liệu: thống kê, chuyển SH17, tách tập, cắt vùng đầu
├── tests/                      # pytest, chạy tự động trên GitHub Actions
├── notebooks/
├── docs/
│   ├── README.md               # Mục lục tài liệu theo từng bài tập
│   ├── ROADMAP.md              # Lộ trình, KPI, lệnh tải dữ liệu
│   └── decisions/              # Ghi lại các quyết định quan trọng (ADR)
└── data/                       # Cục bộ – KHÔNG commit
```

## Cài đặt môi trường

Yêu cầu: Python 3.11–3.13, Git, VS Code (khuyên dùng).

**Cài nhanh (1 lệnh, Git Bash / Linux):** tạo `.venv`, cài thư viện, tải trọng số v1.0 từ GitHub Release (kiểm tra SHA-256 với `configs/models.lock.json`), rồi tự kiểm tra.

```bash
git clone https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI.git
cd WASH2_Group3_CameraAI
bash scripts/setup.sh
```

Kiểm tra lại bất cứ lúc nào (in OK / lỗi / cách sửa): `python -m src.safesight.selfcheck` (thêm `--no-camera` nếu máy không có webcam).

**Cài thủ công:**

```bash
python -m venv .venv
```

| Terminal | Lệnh kích hoạt |
|---|---|
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Git Bash | `source .venv/Scripts/activate` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
pip install -r requirements.txt        # đủ để chạy test
pip install -r requirements-ml.txt     # thêm YOLO, ONNX Runtime, Gradio, MLflow
```

> PowerShell báo `running scripts is disabled`: chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần rồi kích hoạt lại.

Chạy test:

```bash
pytest -v
```

## Chạy demo & đánh giá

Cần `pip install -r requirements-ml.txt` và trọng số mô hình trong `models/` (không có trong repo; tải bằng `python -m src.safesight.release fetch`).

```bash
# Demo trên webcam, cấu hình v1.0 (v0.3-s + head-check v3, ngưỡng 0,50): [m] bật/tắt máy, [q] thoát.
# Mỗi đợt vi phạm được ghi vào runs/events/events.db kèm ảnh đã làm mờ đầu.
python -m src.safesight.detect --source 0

# Máy chỉ có CPU / thiết bị biên: dùng bản OpenVINO INT8
python -m src.safesight.detect --source 0 --weights models/v0.3-s_int8_openvino_model --head-check models/head-check-v3_int8_openvino_model

# Dashboard (terminal thứ hai): http://127.0.0.1:7860 – cán bộ an toàn xác nhận/bác bỏ, quản lý xem thống kê
python -m src.safesight.dashboard

# Demo trên video, máy tự đổi trạng thái mỗi 3 giây, ghi video đã làm mờ vùng đầu
python -m src.safesight.detect --source video.mp4 --no-show --machine-schedule 3 --save runs/demo/out.mp4

# AP theo lớp trên tập cùng nguồn và tập khác miền
python -m src.safesight.evaluate --weights models/v0.1-n.pt models/v0.1-s.pt --data configs/data/construction-ppe.yaml configs/data/sh17-cppe.yaml --out runs/eval/v0.1
```

Kết quả prototype v0.1 và phân tích lỗi: [docs/experiments/a3-prototype.md](docs/experiments/a3-prototype.md).
Thí nghiệm A4 (v0.2, head-check, MLflow): [docs/experiments/a4-integration.md](docs/experiments/a4-integration.md).
Benchmark A5 (INT8, độ trễ, ngưỡng, calibration): [docs/benchmark.md](docs/benchmark.md).
Độ bền, thiên lệch, ổn định A6: [docs/robustness.md](docs/robustness.md) · issue cải tiến: [docs/a6-issues.md](docs/a6-issues.md).
Mô hình v1.0 (v0.3 + head-check v3): [docs/experiments/p5-v03.md](docs/experiments/p5-v03.md) · [p5-issues.md](docs/experiments/p5-issues.md) · [model card](docs/model_card.md) · [Q&A](docs/qa-bank.md).

## Ví dụ dùng luật an toàn

```python
from src.safesight.rules import AlarmDebouncer, Detection, Zone, check_frame

press = Zone("may-dap-01", polygon=((0, 0), (640, 0), (640, 480), (0, 480)),
             required_ppe=frozenset({"helmet", "vest"}), no_entry_when_running=True)
debouncer = AlarmDebouncer(n=5, m=8)

detections = [Detection("person", 0.91, (300, 80, 380, 400), track_id=7),
              Detection("vest", 0.84, (305, 170, 375, 300))]
alarms = debouncer.update(check_frame(detections, [press], {"may-dap-01": True}))
# Sau 5/8 khung liên tiếp: [Violation(7, 'intrusion', ...), Violation(7, 'missing:helmet', ...)]
```

## Pháp lý & đạo đức

- **Luật An toàn, vệ sinh lao động 84/2015/QH13**: người sử dụng lao động phải trang bị và giám sát việc dùng phương tiện bảo vệ cá nhân. SafeSight hỗ trợ giám sát, không chuyển trách nhiệm sang công nhân.
- **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** và **Nghị định 356/2025/NĐ-CP**: hình ảnh nhận diện được người là dữ liệu cá nhân → thông báo rõ cho công nhân về camera và mục đích, làm mờ mặt, chỉ lưu sự kiện vi phạm, có thời hạn xóa.
- **Luật Trí tuệ nhân tạo 134/2025/QH15**: minh bạch về việc dùng AI, có người giám sát quyết định.
- Ghi nguồn và licence của từng dataset trong mọi báo cáo.

## Quy ước làm việc

- **Việc nhỏ** (tài liệu, sửa lặt vặt): commit thẳng lên `main`, chạy `pytest` trước khi push.
- **Task chính** của mỗi phase: nhánh `<loại>/<mô-tả-ngắn>` (ví dụ `feat/webcam-demo`, `data/classes-yaml`) → Pull Request → CI xanh → merge.
- **Commit** theo [Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <mô tả>`, ví dụ `feat(detector): wrap YOLO26 and map classes`. Type: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`.
- Trong Git Bash, message có dấu `!` thì dùng **ngoặc đơn** `'...'`.
- Không commit dataset, video, trọng số mô hình, `kaggle.json`, `.env`.
- Tiến độ theo dõi bằng checklist trong [docs/ROADMAP.md](docs/ROADMAP.md). Đề tài cũ (MoodLens, EndoLens) lưu ở tag `archive/moodlens`, `archive/endolens`.

## Giấy phép

- Mã nguồn: **AGPL-3.0** (xem [LICENSE](LICENSE)), vì dự án dùng thư viện Ultralytics phát hành theo AGPL-3.0.
- Dữ liệu: theo licence của từng bộ (Construction-PPE: CC BY 4.0; SH17: CC BY-NC-SA 4.0). Trọng số mô hình huấn luyện có SH17 **chỉ dùng cho mục đích phi thương mại**.

## Tác giả

Nguyễn Đào Nam Hải ([@NamHaiIT2HUST](https://github.com/NamHaiIT2HUST)) · WASH 2 · Nhóm 3 – Camera AI
