# 02 · Problem – User – KPI

## 1. Problem (Vấn đề)

**Phát biểu vấn đề:**
Tại Việt Nam, trầm cảm phổ biến nhưng bị phát hiện muộn: 42,6% học sinh THPT và 20,2% người cao tuổi có triệu chứng trầm cảm [1][2], trong khi số chuyên gia tâm thần rất ít. Sàng lọc hiện dựa vào bảng hỏi tự khai (PHQ-9) — nhanh nhưng dễ bị **trả lời cho qua, giấu triệu chứng vì kỳ thị**, và không phản ánh biểu hiện phi ngôn ngữ mà bác sĩ vẫn quan sát được khi khám trực tiếp.

**Câu hỏi thiết kế (How Might We):**
> Làm thế nào để nhân viên y tế tuyến đầu sàng lọc trầm cảm **nhanh hơn và khách quan hơn**, bằng cách bổ sung tín hiệu biểu cảm khuôn mặt vào PHQ-9, **mà không lưu trữ hình ảnh** của người bệnh?

**Giải pháp đề xuất (1 câu):** Ứng dụng web/tablet ghi 60 giây video trong lúc người dùng trả lời PHQ-9; mô hình trên thiết bị trích Action Units / blendshape, ước lượng mức nguy cơ, hiển thị cho chuyên viên kèm giải thích — chuyên viên quyết định bước tiếp theo.

**Ngoài phạm vi (Non-goals):** không chẩn đoán, không theo dõi lén, không dùng cho tuyển dụng/bảo hiểm.

## 2. Users (Persona)

### Persona 1 — BS. Lan, 38 tuổi, bác sĩ phòng khám nội tổng quát quận
- **Bối cảnh:** khám 50–60 bệnh nhân/ngày, mỗi ca ~5 phút; nhiều bệnh nhân than mất ngủ, đau đầu không rõ nguyên nhân.
- **Nỗi đau:** không đủ thời gian hỏi sâu về tâm lý; bệnh nhân thường nói "em bình thường mà".
- **Cần:** một tín hiệu cảnh báo nhanh trong ≤ 3 phút, ngay trong luồng khám, để quyết định có chuyển khoa tâm thần hay không.
- **Thành công khi:** phát hiện thêm ca cần chuyển tuyến mà không kéo dài thời gian khám.

### Persona 2 — Chị Hà, 29 tuổi, chuyên viên tâm lý học đường (trường THPT ~1.500 học sinh)
- **Bối cảnh:** 1 chuyên viên cho cả trường; sàng lọc định kỳ bằng phiếu giấy mỗi học kỳ.
- **Nỗi đau:** học sinh trả lời phiếu qua loa; không biết nên ưu tiên gặp em nào trước.
- **Cần:** danh sách ưu tiên theo mức nguy cơ, có lý do giải thích được cho phụ huynh/nhà trường.
- **Lo ngại:** quyền riêng tư của học sinh vị thành niên, cần đồng ý của phụ huynh.

### Persona 3 — Minh, 21 tuổi, sinh viên năm 3 (người được sàng lọc)
- **Bối cảnh:** áp lực học tập, thức khuya, ngại đi khám tâm lý vì sợ bị đánh giá.
- **Nỗi đau:** không biết tình trạng của mình "có đáng lo không"; sợ ảnh mặt bị lưu lại.
- **Cần:** quy trình riêng tư, ngắn, kết quả dễ hiểu và chỉ dẫn bước tiếp theo (gặp ai, ở đâu).
- **Thành công khi:** dám hoàn thành sàng lọc và đặt lịch tư vấn nếu cần.

## 3. KPI (đo được)

| # | KPI | Định nghĩa & công thức | Mục tiêu | Cách đo | Khi nào |
|---|---|---|---|---|---|
| K1 | **Độ chính xác sàng lọc (AUC-ROC)** | Diện tích dưới đường ROC của điểm nguy cơ AI so với nhãn PHQ-8 ≥ 10 | **≥ 0,75** (ngang MoodCapture) | Tập kiểm tra DAIC-WOZ (tách theo người, không rò rỉ) | Lab B2–B4 |
| K2 | **Độ nhạy tại ngưỡng sàng lọc** | TP / (TP + FN) tại ngưỡng được chọn, ràng buộc độ đặc hiệu ≥ 65% | **≥ 80%** (sàng lọc ưu tiên không bỏ sót) | Cùng tập kiểm tra, báo cáo kèm khoảng tin cậy 95% | Lab B2–B4 |
| K3 | **Chênh lệch công bằng** | \|Độ nhạy nam − Độ nhạy nữ\| (và theo nhóm tuổi nếu có dữ liệu) | **≤ 10 điểm %** | Phân tích theo nhóm trên tập kiểm tra | Mỗi lần huấn luyện lại |
| K4 | **Thời gian một lượt sàng lọc** | Từ lúc bấm "Bắt đầu" đến khi có kết quả | **≤ 3 phút** (trung vị) | Log thời gian trong app, thử với ≥ 10 người dùng | Demo B5+ |
| K5 | **Tỷ lệ hoàn thành & tin tưởng** | Số người hoàn thành / số người bấm đồng ý; điểm SUS | **≥ 85%** hoàn thành, **SUS ≥ 70** | Log app + phiếu SUS 10 câu sau thử nghiệm | Demo B5+ |

**KPI bảo vệ (guardrail, phải luôn đạt):** 0 khung hình video thô được gửi lên server hoặc ghi xuống đĩa — kiểm tra bằng network log của trình duyệt trong mỗi bản demo.

## 4. Giả định rủi ro nhất cần kiểm chứng sớm
1. Mô hình học trên người Mỹ (DAIC-WOZ) có hoạt động với khuôn mặt người Việt? → thu nhỏ một tập kiểm tra nội bộ có đồng ý (≥ 20 người, kèm PHQ-9).
2. Bác sĩ có tin một "điểm số AI"? → phỏng vấn 2–3 nhân viên y tế với bản demo.
3. Người dùng có chịu bật camera? → đo K5.

## Nguồn
[1] Soc Psychiatry Psychiatr Epidemiol (2025) — https://link.springer.com/article/10.1007/s00127-025-03043-7
[2] PLOS ONE (2024), National Aging Survey — https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0299791
[3] Dartmouth MoodCapture (2024) — https://home.dartmouth.edu/news/2024/02/phone-app-uses-ai-detect-depression-facial-cues
[4] DAIC-WOZ — https://dcapswoz.ict.usc.edu/
