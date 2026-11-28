# Thư viện prompt – Nhóm 3 Camera AI

> Mẫu mỗi prompt: **Mục đích → Prompt → Kết quả → Bài học**. Thành viên bổ sung prompt thật mình đã dùng (≥1 người/1 prompt).

---

## P1 · Định vị đề tài & giới hạn an toàn
**Mục đích:** Chốt phạm vi trước khi nghiên cứu, tránh đề tài "AI chẩn đoán trầm cảm" thiếu căn cứ.
```
Bạn là cố vấn sản phẩm AI y tế. Nhóm tôi làm đề tài "Camera AI nhận diện khuôn mặt để phát hiện trầm cảm".
1) Viết lại đề tài thành 1 câu định vị sản phẩm an toàn, thực tế về mặt lâm sàng.
2) Liệt kê 5 rủi ro (khoa học, đạo đức, pháp lý Việt Nam, kỹ thuật, người dùng).
3) Đề xuất phạm vi "non-goals".
Trả lời bằng tiếng Việt, dạng gạch đầu dòng ngắn.
```
**Kết quả:** Định vị "hỗ trợ sàng lọc, không chẩn đoán"; rủi ro gồm dữ liệu sinh trắc học nhạy cảm, thiên lệch dữ liệu phương Tây, chỉ ~75% chính xác.
**Bài học:** Hỏi rủi ro *trước* khi hỏi giải pháp giúp cả nhóm tránh hứa quá mức trong KPI.

---

## P2 · Tìm nguồn có thể kiểm chứng
**Mục đích:** Lập danh sách ứng viên cho bảng so sánh, mỗi mục có link gốc.
```
Tìm 10 nguồn về phát hiện trầm cảm từ biểu cảm khuôn mặt, chia 4 nhóm:
(a) sản phẩm/ứng dụng, (b) bài báo khoa học (ưu tiên systematic review, arXiv, PMC),
(c) bộ dữ liệu công khai, (d) thư viện mã nguồn mở.
Mỗi nguồn ghi: tên, năm, link GỐC (không phải bài báo phổ thông), 1 số liệu chính.
Nếu không chắc link tồn tại, ghi rõ "CẦN KIỂM TRA" thay vì đoán.
```
**Kết quả:** 11 nguồn (MoodCapture, DAIC-WOZ, D-Vlog, OpenFace, Py-Feat, MediaPipe, Kintsugi...).
**Bài học:** Câu "ghi CẦN KIỂM TRA thay vì đoán" giảm link bịa. Vẫn phải mở từng link — phát hiện DAIC-WOZ **chỉ cấp cho email học thuật**, điều mà bản tóm tắt ban đầu không nói.

---

## P3 · Dựng bảng so sánh có "bài học cho nhóm"
**Mục đích:** Biến danh sách nguồn thành bảng so sánh dùng được cho thiết kế, không chỉ liệt kê.
```
Từ các nguồn sau [dán danh sách], tạo bảng Markdown với cột:
Tên | Loại | Đầu vào | Số liệu chính | Điểm mạnh | Hạn chế | Bài học cho nhóm | Link | Người kiểm tra.
Cột "Bài học cho nhóm" phải là một quyết định thiết kế cụ thể (VD: "xử lý trên thiết bị"),
không phải nhận xét chung chung. Cuối bảng rút ra 3–4 kết luận cho kiến trúc.
```
**Kết quả:** `docs/research/solution-comparison.md`.
**Bài học:** Yêu cầu cột "bài học" ép Claude nối nghiên cứu → thiết kế; đó là điều mentor chấm ở tiêu chí "có nguồn, đã kiểm chứng".

---

## P4 · Persona dựa trên dữ liệu thật
**Mục đích:** Persona không chung chung, gắn với bối cảnh Việt Nam.
```
Dựa trên số liệu: 42,6% học sinh THPT có triệu chứng trầm cảm, 20,2% người cao tuổi,
bác sĩ phòng khám khám ~50 ca/ngày. Viết 3 persona (2 người dùng hệ thống, 1 người được sàng lọc)
cho ứng dụng hỗ trợ sàng lọc trầm cảm qua camera. Mỗi persona: bối cảnh, nỗi đau, nhu cầu,
lo ngại về quyền riêng tư, "thành công khi". Tối đa 80 chữ/persona.
```
**Kết quả:** BS. Lan (phòng khám), chị Hà (tâm lý học đường), Minh (sinh viên).
**Bài học:** Cho số liệu đầu vào thì persona cụ thể hơn hẳn. Cần phỏng vấn ≥1 người thật để xác nhận — Claude không thay được bước này.

---

## P5 · KPI SMART đo được
**Mục đích:** Chuyển mục tiêu mơ hồ ("chính xác cao") thành KPI có công thức.
```
Đề xuất 5 KPI cho sản phẩm trên, gồm cả KPI mô hình và KPI người dùng.
Mỗi KPI: định nghĩa, công thức, ngưỡng mục tiêu có căn cứ (trích nghiên cứu nào),
cách đo, thời điểm đo. Thêm 1 KPI "guardrail" về quyền riêng tư.
Phản biện: KPI nào dễ bị "đẹp số" mà không có ý nghĩa lâm sàng?
```
**Kết quả:** AUC ≥ 0,75; độ nhạy ≥ 80%; chênh lệch công bằng ≤ 10 điểm %; ≤ 3 phút; hoàn thành ≥ 85% & SUS ≥ 70.
**Bài học:** Câu "phản biện" khiến Claude chỉ ra *accuracy* dễ đẹp số do dữ liệu mất cân bằng → đổi sang AUC + độ nhạy.

---

## P6 · Sơ đồ luồng dữ liệu Mermaid
**Mục đích:** Vẽ sơ đồ thể hiện rõ dữ liệu nhạy cảm đi đâu.
```
Vẽ Mermaid flowchart LR cho luồng: đồng ý → camera → MediaPipe trích blendshape trên thiết bị
→ gửi chuỗi số (không ảnh) lên server → mô hình → kết hợp PHQ-9 → phân luồng thấp/trung bình/cao/khẩn.
Dùng subgraph tách "Thiết bị" và "Máy chủ". Thể hiện khung hình thô bị hủy.
Kiểm tra cú pháp chạy được trên mermaid.live.
```
**Kết quả:** `docs/design/data-flow.md` (3 sơ đồ).
**Bài học:** Phải dán thử vào mermaid.live; ký tự đặc biệt (`"`, `()` trong nhãn) hay làm lỗi → bọc nhãn trong `[...]`.

---

## P7 · Demo giao diện (Artifact)
**Mục đích:** Có bản demo bấm được để chụp ảnh nộp bài.
```
Tạo một trang HTML một file, giao diện tiếng Việt, mô phỏng 3 màn hình:
(1) Đồng ý dữ liệu, (2) Ghi hình 60s + PHQ-9, (3) Bảng điều khiển chuyên viên với danh sách ca
theo mức nguy cơ và giải thích AU đóng góp. Dùng dữ liệu giả, ghi rõ "DỮ LIỆU MÔ PHỎNG".
Có nút chuyển giữa các màn hình. Không gửi dữ liệu ra ngoài.
```
**Kết quả:** `demo/index.html`.
**Bài học:** Yêu cầu nhãn "DỮ LIỆU MÔ PHỎNG" để không ai nhầm demo là kết quả thật.

---

## P8 · Tự chấm theo rubric
**Mục đích:** Rà soát trước khi nộp.
```
Đây là rubric: [dán tiêu chí chấm]. Đây là bài của nhóm: [dán/đính kèm 4 file].
Chấm từng tiêu chí trên thang điểm, chỉ ra 3 điểm yếu nhất và cách sửa trong 30 phút.
Hãy khắt khe như mentor.
```
**Kết quả:** (điền sau khi chạy)
**Bài học:** (điền sau khi chạy)

---

## P9 · Mở rộng danh mục dataset
**Mục đích:** Tìm thêm ≥ 3 bộ dữ liệu phù hợp với người châu Á và với pipeline dựa trên AU.
```
Tìm các bộ dữ liệu phát hiện trầm cảm có đặc trưng khuôn mặt (video, AU, landmark), ưu tiên
người châu Á và công bố từ 2022 trở đi. Với mỗi bộ, ghi: số người, số mẫu, đặc trưng cung cấp
(video thô hay chỉ đặc trưng), nhãn (PHQ/BDI/thủ công), CÁCH TRUY CẬP CỤ THỂ (EULA, email trường,
tải trực tiếp), link gốc. Đánh dấu bộ nào tải được ngay hôm nay để chạy Lab B1.
```
**Kết quả:** Thêm LMVD (1.823 mẫu, tải trực tiếp), MPDD Elderly/Young (ACM MM 2025), CMDC, AVEC 2013/14; bổ trợ FER-2013, DISFA, bộ biểu cảm người Việt → `docs/research/datasets.md`.
**Bài học:** Hỏi riêng về "cách truy cập" giúp lên kế hoạch thực tế: DAIC-WOZ phải chờ duyệt, còn LMVD có thể dùng ngay. Nhãn vlog không phải chẩn đoán lâm sàng nên phải báo cáo kết quả tách riêng.

---

## Mẹo chung rút ra
1. Luôn cho Claude **vai trò + bối cảnh + định dạng đầu ra**.
2. Yêu cầu **nguồn gốc + "nếu không chắc thì nói không chắc"** để giảm bịa.
3. Thêm bước **phản biện** vào cuối prompt.
4. Claude tăng tốc tìm & viết, nhưng **kiểm chứng link và phỏng vấn người thật** là việc của nhóm.
