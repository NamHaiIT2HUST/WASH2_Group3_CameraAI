# 01 · Bảng so sánh giải pháp / bài báo / sản phẩm / dữ liệu

> Quy ước: cột **Kiểm tra** do thành viên tự điền sau khi *đã mở link và đọc* (tên + ngày). Claude đã truy cập và đối chiếu các link dưới đây ngày 28/11/2026, nhưng tiêu chí chấm yêu cầu **nhóm** tự mở kiểm tra.

## A. Sản phẩm & nghiên cứu ứng dụng

| # | Tên | Loại | Tín hiệu đầu vào | Kết quả / số liệu chính | Điểm mạnh | Hạn chế | Bài học cho nhóm | Nguồn gốc | Kiểm tra |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **MoodCapture** (Dartmouth, ACM CHI 2024) | Nghiên cứu + app di động | Ảnh camera trước chụp tự động khi mở khóa điện thoại | 177 người mắc trầm cảm nặng, 125.000 ảnh / 90 ngày; **75%** chính xác phát hiện dấu hiệu sớm, cá nhân hóa lên tới ~80% | Gần nhất với ý tưởng của nhóm; dùng camera thường, thu thụ động | Mẫu nhỏ, chỉ người đã chẩn đoán; chụp ảnh không báo trước gây lo ngại quyền riêng tư | Mục tiêu KPI hợp lý là ~75% AUC, không hứa >90%; nên xử lý trên thiết bị | [Dartmouth News](https://home.dartmouth.edu/news/2024/02/phone-app-uses-ai-detect-depression-facial-cues) | ☐ ___ |
| 2 | **Kintsugi Voice** | Sản phẩm thương mại (đã đóng cửa 02/2026) | 20–30 giây giọng nói tự do | Đã xin FDA De Novo nhưng **không được cấp kịp**, công ty đóng cửa và mở mã nguồn mô hình | Cho thấy biomarker đa phương thức là hướng thật, có thị trường | Rào cản pháp lý thiết bị y tế rất lớn | Định vị "hỗ trợ sàng lọc", không "chẩn đoán"; cân nhắc thêm giọng nói ở giai đoạn sau | [Techmeme/The Verge](https://www.techmeme.com/260402/p24) · [Startup Fortune](https://startupfortune.com/depression-detecting-ai-startup-kintsugi-shuts-down-after-fda-rejection/) | ☐ ___ |
| 3 | **depression-analysis** (GitHub, vanditagoyal1997) | Mã nguồn mở end-to-end | Video + âm thanh (DAIC) → OpenFace AU, gaze + spectrogram | Ứng dụng Flask + chatbot "DINA" thu video/âm thanh; README không công bố số liệu | Kiến trúc tham khảo sẵn: chatbot phỏng vấn → trích đặc trưng → mô hình | Không có license, không có kết quả định lượng | Có thể học luồng UI phỏng vấn; không copy code khi chưa rõ license | [GitHub](https://github.com/vanditagoyal1997/depression-analysis) | ☐ ___ |

## B. Bài báo khoa học

| # | Tên | Loại | Phương pháp | Kết quả / số liệu chính | Điểm mạnh | Hạn chế | Bài học cho nhóm | Nguồn gốc | Kiểm tra |
|---|---|---|---|---|---|---|---|---|---|
| 4 | **Deep learning-based depression recognition through facial expression: A systematic review** (Neurocomputing, 2025) | Tổng quan hệ thống | Tổng hợp 2D-CNN, 3D-CNN, attention trên AVEC 2013/2014, DAIC-WOZ | Đặc trưng không gian–thời gian đa tỉ lệ cải thiện rõ; AU4 (cau mày), ít cười là chỉ dấu | Bản đồ toàn cảnh lĩnh vực, chọn baseline nhanh | Hầu hết dữ liệu phương Tây, phòng lab | Dùng đặc trưng **theo thời gian** (video 30–60s), không dùng 1 ảnh tĩnh | [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0925231225002772) | ☐ ___ |
| 5 | **Deep Learning for Depression Recognition with Audiovisual Cues: A Review** | Tổng quan (arXiv 2106.00610) | So sánh mô hình hình ảnh + âm thanh | Kết quả SOTA trên AVEC: RMSE ~7.4, MAE ~5.9 (thang BDI-II 0–63) | Truy cập mở, có bảng so sánh baseline | Đã cũ (2021) | Lấy RMSE/MAE trên AVEC làm thước đo tham chiếu | [arXiv](https://arxiv.org/abs/2106.00610) | ☐ ___ |
| 6 | **Non-verbal Facial Action Units-based Automatic Depression Classification** | Bài báo (arXiv 2211.10911) | Phân loại trầm cảm chỉ từ chuỗi AU | Cho thấy AU đủ mạnh để phân loại mà không cần ảnh thô | Phù hợp hướng bảo vệ quyền riêng tư: chỉ lưu AU | — (nhóm đọc và bổ sung số liệu) | Pipeline đề xuất: video → AU trên thiết bị → mô hình thời gian | [arXiv](https://arxiv.org/abs/2211.10911) | ☐ ___ |

## C. Bộ dữ liệu (data có sẵn)

| # | Tên | Quy mô | Nhãn | Truy cập | Điểm mạnh | Hạn chế | Bài học cho nhóm | Nguồn gốc | Kiểm tra |
|---|---|---|---|---|---|---|---|---|---|
| 7 | **DAIC-WOZ / E-DAIC** (USC ICT; dùng ở AVEC 2016/2019) | 189 buổi phỏng vấn 7–33 phút với người phỏng vấn ảo "Ellie" | PHQ-8 (ngưỡng ≥10 = trầm cảm) | Ký EULA, **chỉ cấp cho học thuật/phi lợi nhuận, phải dùng email trường** | Chuẩn benchmark phổ biến nhất; đã có sẵn đặc trưng OpenFace (landmark, AU, gaze, head pose) | Không có video thô; người Mỹ; xin quyền mất vài ngày | Gửi đơn **ngay hôm nay** bằng email trường; thiết kế pipeline dùng AU để tương thích | [dcapswoz.ict.usc.edu](https://dcapswoz.ict.usc.edu/) | ☐ ___ |
| 8 | **D-Vlog** (AAAI 2022) | 961 vlog YouTube, ~160 giờ, 816 người | Trầm cảm / bình thường (gán nhãn thủ công) | Xin qua trang tác giả | Dữ liệu "ngoài đời", không kịch bản | Nhãn không lâm sàng; chỉ có landmark Dlib + âm thanh eGeMAPS | Dùng để kiểm tra độ bền (generalization) của mô hình | [Paper AAAI](https://cdn.aaai.org/ojs/21483/21483-13-25496-1-2-20220628.pdf) · [Trang tác giả](https://sites.google.com/view/jeewoo-yoon/dataset) | ☐ ___ |

## D. Công cụ mã nguồn mở

| # | Tên | Chức năng | Chạy ở đâu | Điểm mạnh | Hạn chế | Bài học cho nhóm | Nguồn gốc | Kiểm tra |
|---|---|---|---|---|---|---|---|---|
| 9 | **OpenFace 2.0 / 3.0** (CMU) | Landmark, Action Units, gaze, head pose, cảm xúc (8 lớp) | Python (3.0: `pip install openface-test`) / C++ (2.0) | Chuẩn của DAIC-WOZ → đặc trưng khớp dữ liệu huấn luyện | Nặng, cần GPU để realtime | Dùng ở **backend huấn luyện** | [OpenFace 3.0](https://github.com/CMU-MultiComp-Lab/OpenFace-3.0) · [OpenFace 2.0](https://github.com/TadasBaltrusaitis/OpenFace) | ☐ ___ |
| 10 | **Py-Feat** | AU, cảm xúc, valence/arousal, gaze, 52 blendshape | Python | API đơn giản, tài liệu tốt, có trực quan hóa | Không chạy trên trình duyệt | Prototype nhanh trong notebook | [py-feat.org](https://py-feat.org/) · [Paper PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10751270/) | ☐ ___ |
| 11 | **MediaPipe Face Landmarker** (Google) | 478 điểm 3D + 52 blendshape + head pose | **Trình duyệt (WebAssembly)**, Android, iOS | Chạy trên thiết bị, không cần server → video thô không rời máy | Blendshape ≠ AU chuẩn FACS, cần ánh xạ | Dùng cho **demo web / app** ở client | [Google AI Edge](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker) | ☐ ___ |

## E. Bối cảnh Việt Nam & pháp lý (nguồn cho trang Problem)

| Chủ đề | Thông tin | Nguồn |
|---|---|---|
| Gánh nặng bệnh | ~15% dân số có rối loạn tâm thần; trầm cảm & lo âu 5–6% | [EUAA MedCOI Vietnam Psychiatry 2024](https://www.euaa.europa.eu/sites/default/files/publications/2024-09/2024_09_MedCOI_Report_Vietnam_Psychiatry.pdf) |
| Học sinh THPT | 42,6% có triệu chứng trầm cảm (n = 2.631) | [Soc Psychiatry Psychiatr Epidemiol 2025](https://link.springer.com/article/10.1007/s00127-025-03043-7) |
| Người cao tuổi | 20,2% có triệu chứng trầm cảm (Khảo sát Già hóa Quốc gia) | [PLOS ONE 2024](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0299791) |
| Thang đo nhãn | PHQ-9 tiếng Việt: α = 0,81; ngưỡng 7 → độ nhạy 82%, độ đặc hiệu 71% (sàng lọc) | [Springer – UMP freshmen](https://link.springer.com/chapter/10.1007/978-3-030-75506-5_72) · [PubMed – epilepsy](https://pubmed.ncbi.nlm.nih.gov/34839244/) |
| Pháp lý | Dữ liệu sức khỏe, sinh trắc học = dữ liệu cá nhân nhạy cảm | [Nghị định 13/2023/NĐ-CP](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Nghi-dinh-13-2023-ND-CP-bao-ve-du-lieu-ca-nhan-465185.aspx) · [Luật 91/2025/QH15 (hiệu lực 01/01/2026)](https://congbao.chinhphu.vn/van-ban/luat-so-91-2025-qh15-45578.htm) |

## Kết luận rút ra cho thiết kế
1. **Khoảng trống:** chưa có giải pháp nào được kiểm chứng trên người Việt; dữ liệu công khai đều phương Tây → cơ hội nhưng cũng là rủi ro thiên lệch.
2. **Kiến trúc:** trích đặc trưng (AU/blendshape) **trên thiết bị** bằng MediaPipe → chỉ gửi chuỗi số, không gửi video (học từ #1, #6, #11).
3. **Kỳ vọng thực tế:** AUC ~0,75 là mức của nghiên cứu tốt nhất hiện tại (#1, #5) → AI chỉ là một tín hiệu cộng thêm vào PHQ-9, không thay thế.
4. **Pháp lý:** định vị hỗ trợ sàng lọc, có đồng ý rõ ràng, quyền xóa dữ liệu (#2, mục E).
