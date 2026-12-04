# MoodLens – Camera AI hỗ trợ sàng lọc trầm cảm qua biểu cảm khuôn mặt

> **WASH 2 · Nhóm 3** · Bài tập A0 – Gói nghiên cứu sản phẩm

MoodLens ghi **60 giây video** trong lúc người dùng trả lời bảng hỏi **PHQ-9**. Ứng dụng trích các chỉ số chuyển động cơ mặt (Action Unit, hướng nhìn, tư thế đầu) **ngay trên thiết bị**, ước lượng mức nguy cơ trầm cảm, rồi chuyển kết quả cho chuyên viên y tế xem xét.

> ⚠️ **Đây là công cụ hỗ trợ sàng lọc, không dùng để chẩn đoán.** Kết quả AI luôn đi kèm PHQ-9 và phải được chuyên viên xác nhận. Video thô không rời khỏi thiết bị của người dùng.

**Demo giao diện:** https://claude.ai/artifact/KaByzS6Nh8DRbWbLjVZ4EL

![Slide tổng quan](docs/slides/A0_Nhom3_TongQuan.png)

---

## Cấu trúc thư mục

```
WASH2_Group3_CameraAI/
├── README.md                     # Giới thiệu dự án & hướng dẫn cài đặt
├── requirements.txt              # Thư viện Python
├── .gitignore
├── docs/                         # Toàn bộ tài liệu Bài A0 (mục lục: docs/README.md)
│   ├── research/
│   │   ├── solution-comparison.md    # So sánh 11 giải pháp / bài báo / công cụ
│   │   └── datasets.md               # Danh mục 9 dataset
│   ├── product/
│   │   └── problem-user-kpi.md       # Problem – User – KPI
│   ├── design/
│   │   ├── data-flow.md              # Sơ đồ Mermaid
│   │   └── screenshots/              # Ảnh chụp demo & sơ đồ
│   ├── prompts/
│   │   └── prompts.md                # Thư viện prompt
│   └── slides/
│       └── A0_Nhom3_TongQuan.png     # Slide tổng quan
├── demo/
│   └── index.html                # Bản demo giao diện (dữ liệu mô phỏng)
├── src/                          # Mã nguồn (các buổi Lab tiếp theo)
├── notebooks/                    # Notebook thử nghiệm
└── data/                         # Dataset đặt cục bộ – KHÔNG commit (đã có trong .gitignore)
```

## Tóm tắt

**Vấn đề:** 42,6% học sinh THPT và 20,2% người cao tuổi ở Việt Nam có triệu chứng trầm cảm. Việc sàng lọc hiện chủ yếu dựa vào bảng hỏi tự khai, nên dễ bị trả lời qua loa hoặc giấu triệu chứng.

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

**Kiến trúc dự kiến:** Camera → MediaPipe Face Landmarker (chạy trên thiết bị) → chuỗi AU/blendshape → mô hình chuỗi thời gian (BiLSTM/Transformer) → điểm nguy cơ, kết hợp PHQ-9 → chuyên viên xác nhận. Xem sơ đồ tại [docs/design/data-flow.md](docs/design/data-flow.md).

**Dataset chính:** DAIC-WOZ / E-DAIC, LMVD, MPDD, CMDC, AVEC 2013/2014, D-Vlog. Chi tiết xem [docs/research/datasets.md](docs/research/datasets.md).

---

## Cài đặt môi trường (VS Code + venv)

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

Mở terminal trong VS Code bằng `` Ctrl + ` ``, đứng ở thư mục gốc của repo.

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

Kích hoạt thành công thì đầu dòng lệnh sẽ có chữ `(.venv)`.

> Cách khác: `Ctrl + Shift + P` → **Python: Create Environment** → **Venv** → chọn Python → tích `requirements.txt`. VS Code sẽ tự tạo `.venv` và cài thư viện, nên bạn bỏ qua được bước 4.

### 4. Cài thư viện

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Chọn interpreter và kiểm tra

`Ctrl + Shift + P` → **Python: Select Interpreter** → chọn `.\.venv\Scripts\python.exe`.

```bash
python -c "import cv2, mediapipe, sklearn, pandas; print('OK')"
```

Lệnh in ra `OK` là môi trường đã sẵn sàng.

### 6. Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| PowerShell báo `running scripts is disabled on this system` | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần, rồi kích hoạt lại |
| `python` không được nhận diện | Cài lại Python và tích "Add to PATH", hoặc dùng `py -m venv .venv` |
| VS Code không thấy `.venv` | `Ctrl + Shift + P` → **Developer: Reload Window**, rồi chọn lại interpreter |
| Notebook không nhận kernel | Góc phải notebook → **Select Kernel** → chọn `.venv` |

Thư mục `.venv/` đã nằm trong `.gitignore`, nên **không commit môi trường ảo**. Khi thêm thư viện mới, cập nhật lại `requirements.txt` để cả nhóm dùng chung.

---

## Xem demo và sơ đồ
- **Demo:** mở link Artifact ở đầu trang, hoặc mở trực tiếp file `demo/index.html` bằng trình duyệt. Mọi dữ liệu trong demo đều là mô phỏng.
- **Sơ đồ Mermaid:** mở `docs/design/data-flow.md` → nhấn `Ctrl + Shift + V` để xem Preview. GitHub cũng tự hiển thị sơ đồ.

## Dữ liệu & đạo đức
- Dataset đặt trong thư mục `data/` (đã có trong `.gitignore`) và **không được đưa lên repo**. Mọi bộ dữ liệu đều có EULA và cấm phân phối lại.
- Dữ liệu khuôn mặt và sức khỏe tâm thần là **dữ liệu cá nhân nhạy cảm** theo Nghị định 13/2023/NĐ-CP và Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. Bắt buộc phải có sự đồng ý rõ ràng của người dùng, đồng thời đảm bảo quyền xóa dữ liệu.
- Nếu câu 9 của PHQ-9 (ý nghĩ tự hại) có điểm > 0, phải chuyển ngay cho người thật; không chờ kết quả AI.

## Nhóm thực hiện
WASH 2 · Nhóm 3 – Camera AI

- Vai trò và trách nhiệm: [docs/TEAM.md](docs/TEAM.md)
- Bảng công việc: [Kanban](https://github.com/users/NamHaiIT2HUST/projects/1)
- Quy trình đóng góp: mọi thay đổi đi qua Pull Request có review, xem quy ước tại [CONTRIBUTING.md](CONTRIBUTING.md)
