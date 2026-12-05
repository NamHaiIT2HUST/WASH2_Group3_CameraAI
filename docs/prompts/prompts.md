# Thư viện prompt – EndoLens Edge

Các prompt nhóm đã dùng với trợ lý AI (Claude) trong quá trình nghiên cứu và xây dựng dự án. Mỗi prompt ghi **mục đích**, **nội dung rút gọn** và **bài học**. Mọi kết quả AI trả về đều được đối chiếu lại với nguồn gốc trước khi đưa vào tài liệu.

## 1. Chọn đề tài

### P1 · So sánh đề tài theo tiêu chí khóa học
- **Mục đích:** chấm điểm nhiều ứng viên đề tài theo cùng một bộ tiêu chí.
- **Prompt:** "Đánh giá các đề tài [nội soi polyp, soi đàm AFB, loét bàn chân tiểu đường, thiếu máu qua mi mắt…] cho đồ án 1 người, 7 tuần, khóa Camera AI y tế (YOLO/MONAI, Dice/mAP/ECE, độ trễ p95 trên Pi 5 + Hailo). Với mỗi đề tài: gánh nặng bệnh tại Việt Nam có số liệu và nguồn, bằng chứng lâm sàng, dataset mở (licence chính xác + URL), baseline, khả năng chạy edge, mức hợp với bài ẩn danh. Chấm 1–5 từng tiêu chí, đánh dấu thông tin chưa kiểm chứng."
- **Bài học:** bắt AI **đánh dấu chỗ chưa kiểm chứng** giúp lọc được nhiều số liệu sai (ví dụ con số "200 trung tâm" không đúng với Việt Nam).

### P2 · Tìm tính mới
- **Mục đích:** tránh làm lại bài "train YOLO trên Kvasir" mà nhiều người đã làm.
- **Prompt:** "Khảo sát 2024–2026 (ESGE, AGA, sản phẩm GI Genius, CAD EYE…). Với các tính năng [tracking giảm báo động giả, conformal, CADx, ước lượng kích thước, chấm độ sạch ruột…]: đã có ai làm, giá trị lâm sàng, dataset, công sức 2 tuần, ánh xạ vào chỉ số của khóa. Đề xuất tổ hợp 2–3 tính năng ít gặp ở đồ án sinh viên/edge."
- **Bài học:** đọc **khuyến cáo chuyên môn** (ESGE 2025) cho thấy khoảng trống thật (báo động giả, độ tin cậy) – đây mới là tính mới có ý nghĩa, không phải thêm mô hình to hơn.

## 2. Dữ liệu & licence

### P3 · Kiểm chứng licence dataset
- **Mục đích:** tiêu chí "licence đúng và trích dẫn đầy đủ".
- **Prompt:** "Với mỗi dataset [Kvasir-SEG, PolypGen, PolypDB, BKAI-IGH, REAL-Colon…]: trích nguyên văn câu điều khoản quan trọng + URL trang gốc, cách truy cập, trích dẫn đầy đủ, có chữ in đè trên ảnh không. Chỉ dùng trang gốc của tác giả."
- **Bài học:** licence trên trang mirror (Kaggle, HuggingFace) thường **khác** trang gốc. Phát hiện BKAI-IGH có điều khoản xóa sau cuộc thi nên loại khỏi dự án.

### P4 · Pháp lý Việt Nam
- **Mục đích:** viết data policy có căn cứ.
- **Prompt:** "Tóm tắt Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP: định nghĩa dữ liệu nhạy cảm, dữ liệu sau khử nhận dạng, sự đồng ý, quyền xóa, thời hạn, thông báo vi phạm. Ghi số điều/khoản và URL; đánh dấu chỗ chưa đối chiếu được văn bản gốc."
- **Bài học:** AI dễ nhầm số điều giữa Luật và Nghị định → **luôn đối chiếu văn bản gốc**, điều nào chưa chắc thì ghi theo nội dung.

## 3. Kỹ thuật

### P5 · Thiết kế pipeline ẩn danh
- **Mục đích:** `src/anonymize.py` đúng chuẩn và kiểm chứng được.
- **Prompt:** "Liệt kê tag DICOM PS3.15 Annex E quan trọng kèm mã hành động (X/Z/D/U), cách đánh dấu PatientIdentityRemoved, cách test chứng minh ẩn danh bằng pytest (quét toàn bộ chuỗi gốc, pixel không đổi, mã giả tất định), chạy được trên GitHub Actions."
- **Bài học:** phát hiện OpenCV 5.x đã bỏ Haar cascade; tự viết bảng tag gọn trên pydicom dễ giải thích hơn dùng thư viện nặng.

## 4. Quy tắc dùng AI của nhóm

1. Mọi số liệu đưa vào tài liệu phải có **nguồn gốc mở được**.
2. Thông tin AI đánh dấu "chưa kiểm chứng" thì **không trích như sự thật**.
3. Code do AI gợi ý phải có **test** và được self-review trong PR.
4. Không đưa dữ liệu bệnh nhân thật vào prompt.
