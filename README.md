# MoodLens – Camera AI hỗ trợ sàng lọc trầm cảm qua biểu cảm khuôn mặt

> **WASH 2 · Nhóm 3** · Bài tập A0 – Gói nghiên cứu sản phẩm

MoodLens ghi **60 giây video** trong lúc người dùng trả lời bảng hỏi **PHQ-9**. Ứng dụng trích các chỉ số chuyển động cơ mặt (Action Unit, hướng nhìn, tư thế đầu) **ngay trên thiết bị**, ước lượng mức nguy cơ trầm cảm, rồi chuyển kết quả cho chuyên viên y tế xem xét.

> ⚠️ **Đây là công cụ hỗ trợ sàng lọc, không dùng để chẩn đoán.** Kết quả AI luôn đi kèm PHQ-9 và phải được chuyên viên xác nhận. Video thô không rời khỏi thiết bị của người dùng.

**Demo giao diện:** https://claude.ai/artifact/KaByzS6Nh8DRbWbLjVZ4EL

![Slide tổng quan](A0_Nhom3_TongQuan.png)

---

## Nội dung repo

| Đường dẫn | Nội dung |
|---|---|
| [`01_bang_so_sanh.md`](01_bang_so_sanh.md) | So sánh 11 giải pháp, bài báo, sản phẩm và công cụ mã nguồn mở, có link nguồn |
| [`02_problem_user_kpi.md`](02_problem_user_kpi.md) | Phát biểu vấn đề, 3 persona, 5 KPI đo được |
| [`03_demo/index.html`](03_demo/index.html) | Bản demo giao diện (dữ liệu mô phỏng) |
| [`03_demo/so_do_luong_du_lieu.md`](03_demo/so_do_luong_du_lieu.md) | Sơ đồ luồng dữ liệu, pipeline huấn luyện, hành trình người dùng (Mermaid) |
| [`03_demo/screenshots/`](03_demo/screenshots) | Ảnh chụp demo và sơ đồ |
| [`04_datasets.md`](04_datasets.md) | Danh mục 9 dataset: cách truy cập, nhãn, mức ưu tiên |
| [`prompts.md`](prompts.md) | Thư viện prompt kèm mục đích và bài học |
| `A0_Nhom3_TongQuan.pdf` / `.png` | Slide tổng quan bài A0 |
| `requirements.txt` | Thư viện Python cho các buổi Lab tiếp theo |

## Tóm tắt

**Vấn đề:** 42,6% học sinh THPT và 20,2% người cao tuổi ở Việt Nam có triệu chứng trầm cảm. Hiện nay việc sàng lọc chủ yếu dựa vào bảng hỏi tự khai, nên dễ bị trả lời qua loa hoặc giấu triệu chứng.

**Người dùng:**
- Bác sĩ phòng khám tuyến quận
- Chuyên viên tâm lý học đường
- Sinh viên, học sinh: người được sàng lọc

**KPI:**

| KPI | Mục tiêu |
|---|---|
| AUC-ROC so với PHQ ≥ 10 | ≥ 0,75 |
| Độ nhạy (khi độ đặc hiệu ≥ 65%) | ≥ 80% |
| Chênh lệch độ nhạy giữa nam và nữ | ≤ 10 điểm % |
| Thời gian một lượt sàng lọc | ≤ 3 phút |
| Tỷ lệ hoàn thành / điểm SUS | ≥ 85% / ≥ 70 |

**Kiến trúc dự kiến:** Camera → MediaPipe Face Landmarker (chạy trên thiết bị) → chuỗi AU/blendshape → mô hình chuỗi thời gian (BiLSTM/Transformer) → điểm nguy cơ, kết hợp PHQ-9 → chuyên viên xác nhận.

**Dataset chính:** DAIC-WOZ / E-DAIC, LMVD, MPDD, CMDC, AVEC 2013/2014, D-Vlog. Chi tiết xem [`04_datasets.md`](04_datasets.md).

---

## Cài đặt môi trường trên VS Code

### 1. Chuẩn bị
- [Python 3.10 – 3.13](https://www.python.org/downloads/). Khi cài trên Windows, nhớ tích ô **"Add python.exe to PATH"**.
- [Visual Studio Code](https://code.visualstudio.com/) cùng các extension:
  - **Python** và **Pylance** (Microsoft)
  - **Jupyter** (Microsoft)
  - **Markdown Preview Mermaid Support**: để xem sơ đồ Mermaid trong phần Preview
- [Git](https://git-scm.com/downloads)

### 2. Clone repo và mở bằng VS Code

```bash
git clone https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI.git
cd WASH2_Group3_CameraAI
code .
```

### 3. Tạo môi trường ảo `.venv`

**Cách A – Dùng giao diện VS Code (khuyên dùng)**
1. Nhấn `Ctrl + Shift + P` → chọn **Python: Create Environment**.
2. Chọn **Venv**, rồi chọn phiên bản Python đã cài.
3. Khi được hỏi, tích **`requirements.txt`** để VS Code tự cài thư viện.
4. VS Code tạo thư mục `.venv/` và tự chọn nó làm interpreter.

**Cách B – Dùng Terminal** (`` Ctrl + ` `` để mở terminal trong VS Code)

```bash
python -m venv .venv
```

Kích hoạt môi trường. Chọn lệnh theo loại terminal bạn đang dùng:

| Terminal | Lệnh kích hoạt |
|---|---|
| PowerShell (mặc định trên Windows) | `.\.venv\Scripts\Activate.ps1` |
| Command Prompt (cmd) | `.venv\Scripts\activate.bat` |
| Git Bash | `source .venv/Scripts/activate` |
| macOS / Linux | `source .venv/bin/activate` |

Kích hoạt thành công thì đầu dòng lệnh sẽ có chữ `(.venv)`. Sau đó cài thư viện:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Cuối cùng chọn interpreter: `Ctrl + Shift + P` → **Python: Select Interpreter** → chọn `.\.venv\Scripts\python.exe`.

### 4. Kiểm tra cài đặt

```bash
python -c "import cv2, mediapipe, sklearn; print('OK', cv2.__version__, mediapipe.__version__, sklearn.__version__)"
```

### 5. Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| PowerShell báo `running scripts is disabled on this system` | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần rồi kích hoạt lại |
| `python` không được nhận diện | Cài lại Python và tích "Add to PATH", hoặc dùng lệnh `py -m venv .venv` |
| VS Code không thấy `.venv` | `Ctrl + Shift + P` → **Developer: Reload Window**, rồi chọn lại interpreter |
| Notebook không nhận kernel | Góc phải notebook → **Select Kernel** → chọn `.venv` |

Thư mục `.venv/` đã nằm trong `.gitignore`, nên **không commit môi trường ảo** lên GitHub. Khi thêm thư viện mới, cập nhật lại `requirements.txt` để cả nhóm dùng chung.

---

## Xem demo và sơ đồ
- **Demo:** mở link Artifact ở đầu trang, hoặc mở trực tiếp file `03_demo/index.html` bằng trình duyệt. Mọi dữ liệu trong demo đều là mô phỏng.
- **Sơ đồ Mermaid:** mở `03_demo/so_do_luong_du_lieu.md` → nhấn `Ctrl + Shift + V` để xem Preview. GitHub cũng tự hiển thị sơ đồ.

## Dữ liệu & đạo đức
- Dataset **không được đưa lên repo**: hãy đặt vào thư mục `data/` (đã có trong `.gitignore`). Mọi bộ dữ liệu đều có EULA và cấm phân phối lại.
- Dữ liệu khuôn mặt và sức khỏe tâm thần là **dữ liệu cá nhân nhạy cảm** theo Nghị định 13/2023/NĐ-CP và Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. Bắt buộc phải có sự đồng ý rõ ràng của người dùng, đồng thời đảm bảo quyền xóa dữ liệu.
- Nếu câu 9 của PHQ-9 (ý nghĩ tự hại) có điểm > 0, phải chuyển ngay cho người thật; không chờ kết quả AI.

## Nhóm thực hiện
WASH 2 · Nhóm 3 – Camera AI
