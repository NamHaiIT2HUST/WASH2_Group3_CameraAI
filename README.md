# EndoLens Edge – Người đọc thứ hai đáng tin cậy cho nội soi đại tràng

> **WASH 2 · DA3 Camera AI (y tế)** · Nhóm 3

EndoLens Edge là một **hộp AI nhỏ (Raspberry Pi 5 + Hailo-8L)** cắm vào cổng xuất video của máy nội soi. Trong lúc bác sĩ nội soi, hệ thống **khoanh vùng polyp theo thời gian thực** trên màn hình, đóng vai trò "người đọc thứ hai". Toàn bộ xử lý diễn ra **trên thiết bị**, video không rời khỏi phòng nội soi.

> ⚠️ **Mục đích sử dụng (Intended Use): chỉ phục vụ nghiên cứu và giáo dục. KHÔNG dùng để chẩn đoán hay ra quyết định lâm sàng.** Mọi gợi ý của hệ thống phải được bác sĩ nội soi xem xét và xác nhận. Sản phẩm không phải trang thiết bị y tế theo Nghị định 98/2021/NĐ-CP.

---

## Vì sao cần EndoLens Edge

- **Ung thư đại trực tràng đứng thứ 3 tại Việt Nam** với 22.584 ca mới mỗi năm; ung thư dạ dày đứng thứ 5 với 12.373 ca ([GLOBOCAN 2024 – Viet Nam](https://gco.iarc.who.int/media/globocan/factsheets/populations/704-viet-nam-fact-sheet.pdf)). Cả hai đều được phát hiện sớm nhờ nội soi.
- Polyp là tổn thương tiền ung thư. Polyp nhỏ **dễ bị bỏ sót**, nhất là khi bác sĩ soi nhiều ca liên tục.
- Tổng hợp 28 thử nghiệm ngẫu nhiên có đối chứng: AI hỗ trợ phát hiện giúp **tăng tỷ lệ phát hiện u tuyến khoảng 20%** và **giảm tỷ lệ bỏ sót 55%** ([GIE 2024](https://www.giejournal.org/article/S0016-5107(24)03471-0/fulltext)).
- Hệ thống thương mại (GI Genius, CAD EYE, ENDO-AID) đắt và phụ thuộc hãng máy. Khuyến cáo ESGE 2025 nhấn mạnh hai điểm yếu còn lại của AI nội soi: **báo động giả** và **độ tin cậy** ([ESGE 2025](https://www.esge.com/assets/downloads/pdfs/guidelines/2025_a-2543-0370.pdf)).

## Điểm mới của EndoLens Edge

| # | Tính năng | Giải quyết vấn đề gì | Đo bằng |
|---|---|---|---|
| 1 | **Báo động có theo dõi (tracking)**: chỉ cảnh báo khi polyp xuất hiện ổn định qua nhiều khung hình | Giảm báo động giả gây mệt mỏi cho bác sĩ | Báo động giả/phút, thời gian đến lần phát hiện đầu tiên |
| 2 | **Biết nói "không chắc chắn"**: hiệu chỉnh độ tin cậy + conformal prediction, vùng phân vân được tô vàng | Bác sĩ biết khi nào nên soi kỹ thay vì tin mù quáng | ECE, độ phủ (coverage) ở mức 90% |
| 3 | **Kiểm tra độ tin cậy sau khi nén INT8** để chạy trên Hailo-8L | Mô hình nhỏ chạy nhanh nhưng có còn "trung thực" về độ tin cậy? | ECE trước/sau lượng tử hóa, độ trễ p95 |
| 4 | **Đánh giá trên dữ liệu Việt Nam và nhiều chế độ ánh sáng** (WLI, NBI, BLI, FICE, LCI) | Mô hình học từ dữ liệu châu Âu có dùng được ở Việt Nam? | Dice theo từng trung tâm/chế độ ánh sáng |
| 5 | **Riêng tư từ thiết kế**: xử lý trên thiết bị, tự xóa thông tin bệnh nhân in trên khung hình, ẩn danh DICOM | Tuân thủ Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP | Test tự động |

## Dữ liệu

| Dataset | Vai trò | Licence |
|---|---|---|
| [Kvasir-SEG](https://datasets.simula.no/kvasir-seg/) | Huấn luyện, kiểm tra nội bộ | Chỉ nghiên cứu/giáo dục |
| [PolypGen](https://doi.org/10.1038/s41597-023-01981-y) | Kiểm tra ngoài, 6 trung tâm | CC BY 4.0 |
| [PolypDB](https://github.com/DebeshJha/PolypDB) | Kiểm tra ngoài: dữ liệu Việt Nam, 5 chế độ ánh sáng | Nghiên cứu/giáo dục |
| [REAL-Colon](https://doi.org/10.1038/s41597-024-03359-0) | Video ca nội soi thật: đo báo động giả, demo | CC BY 4.0 |

Dữ liệu đặt trong thư mục `data/` (đã chặn trong `.gitignore`), **không commit, không phân phối lại**. Chi tiết licence và trích dẫn: `docs/dataset_card.md`.

## Cấu trúc thư mục

```
├── README.md
├── LICENSE                     # MIT (cho mã nguồn; dữ liệu theo licence riêng của từng bộ)
├── CONTRIBUTING.md             # Quy trình branch, commit, PR
├── requirements.txt
├── docs/
│   ├── README.md               # Mục lục tài liệu, ánh xạ theo từng bài tập
│   ├── ROADMAP.md              # Lộ trình theo các buổi của khóa
│   ├── TEAM.md                 # Vai trò & trách nhiệm
│   └── archive/moodlens-a0/    # Đề tài cũ (MoodLens, bài A0) – lưu để tham khảo
├── src/                        # Mã nguồn
├── tests/                      # Test tự động (pytest)
├── notebooks/                  # Notebook thử nghiệm
└── data/                       # Dữ liệu cục bộ – KHÔNG commit
```

## Cài đặt môi trường

Yêu cầu: Python 3.11–3.13, Git, VS Code (khuyên dùng).

```bash
git clone https://github.com/NamHaiIT2HUST/WASH2_Group3_CameraAI.git
cd WASH2_Group3_CameraAI
python -m venv .venv
```

Kích hoạt môi trường:

| Terminal | Lệnh |
|---|---|
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Git Bash | `source .venv/Scripts/activate` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
pip install -r requirements.txt
```

> PowerShell báo `running scripts is disabled`: chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần rồi kích hoạt lại.

## Ẩn danh dữ liệu

`src/anonymize.py` xử lý ba nguồn định danh: header DICOM (theo DICOM PS3.15 Annex E), chữ in đè ngoài vùng ống soi, và metadata EXIF/PNG. Mã giả được sinh bằng HMAC-SHA256 với salt bí mật trong biến môi trường `ANON_SALT` (không bao giờ commit salt).

```bash
export ANON_SALT="<chuỗi bí mật của bạn>"     # PowerShell: $env:ANON_SALT="<chuỗi bí mật>"
python -m src.anonymize data/raw/kvasir-seg data/anon/kvasir-seg
```

Kết quả nằm trong thư mục đầu ra, kèm file log kiểm toán `anonymize_log.csv`. File DICOM khai báo `BurnedInAnnotation=YES` bị từ chối để người kiểm tra thủ công.

Chạy test:

```bash
pytest -v
```

Test cũng tự chạy trên GitHub Actions ở mỗi Pull Request.

## Dữ liệu & đạo đức

- Mọi dataset đều là dữ liệu **đã ẩn danh** do tác giả công bố; dự án **cấm mọi hành vi tái nhận dạng** người bệnh.
- Dữ liệu sức khỏe là **dữ liệu cá nhân nhạy cảm** theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Nếu sau này thu thập dữ liệu mới, bắt buộc có sự đồng ý rõ ràng và quy trình xóa dữ liệu.
- Ghi nguồn và licence của từng dataset trong mọi báo cáo.

## Nhóm thực hiện

WASH 2 · Nhóm 3 – Camera AI

- Vai trò và trách nhiệm: [docs/TEAM.md](docs/TEAM.md)
- Bảng công việc: [Kanban](https://github.com/users/NamHaiIT2HUST/projects/1)
- Quy trình đóng góp: mọi thay đổi đi qua Pull Request có review, xem quy ước tại [CONTRIBUTING.md](CONTRIBUTING.md)
