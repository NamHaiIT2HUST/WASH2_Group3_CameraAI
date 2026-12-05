# 04 · Danh mục dataset cho dự án

> Claude đã mở và đối chiếu từng link ngày 28/11/2026. Nhóm vẫn cần tự mở lại và điền cột **Kiểm tra** (tên + ngày).
> **Ưu tiên:** P0 = xin quyền truy cập ngay hôm nay · P1 = dùng ở Lab B2–B3 · P2 = bổ trợ / tiền huấn luyện.

## A. Dataset trầm cảm (có nhãn lâm sàng hoặc bán lâm sàng)

| # | Dataset | Quy mô | Người tham gia | Dữ liệu hình ảnh cung cấp | Nhãn | Truy cập | Ưu tiên | Nguồn | Kiểm tra |
|---|---|---|---|---|---|---|---|---|---|
| D1 | **DAIC-WOZ / E-DAIC** (USC ICT; AVEC 2016, 2019) | 189 buổi phỏng vấn, 7–33 phút | Người Mỹ, phỏng vấn với nhân vật ảo "Ellie" | Đặc trưng OpenFace: 68 landmark 2D/3D, HOG, **AU**, gaze, head pose (không có video thô) | PHQ-8 (≥ 10 = trầm cảm) | Ký EULA; **chỉ cấp cho người làm học thuật, dùng email trường** | **P0** | [dcapswoz.ict.usc.edu](https://dcapswoz.ict.usc.edu/) | ☐ ___ |
| D2 | **AVEC 2013 / 2014** (AViD-Corpus) | 150 video (2013); 150 *Northwind* + 150 *Freeform* (2014) | Người Đức, đọc đoạn văn và nói tự do | **Video khuôn mặt** | BDI-II 0–63 (0–13 tối thiểu · 14–19 nhẹ · 20–28 vừa · 29–63 nặng) | Đăng ký tài khoản tại cổng AVEC (avec2013-db.sspnet.eu); tập test không có nhãn | P1 | [Paper AVEC 2014](https://www.researchgate.net/publication/287702683_AVEC_2014_-_3D_dimensional_affect_and_depression_recognition_challenge) · [Survey arXiv 2506.18915](https://arxiv.org/pdf/2506.18915) | ☐ ___ |
| D3 | **LMVD** (Information Fusion, 2025) | **1.823 mẫu, 214 giờ** | 1.475 người, vlog từ Weibo, Bilibili, TikTok, YouTube (**phần lớn châu Á**) | Đặc trưng đã trích: **FAU, landmark, gaze, head pose** + âm thanh VGGish | Trầm cảm / bình thường | **Tải trực tiếp** qua figshare / Baidu (không cần EULA); README không ghi license | **P0** | [GitHub](https://github.com/helang818/LMVD) · [arXiv 2407.00024](https://arxiv.org/abs/2407.00024) | ☐ ___ |
| D4 | **MPDD-Elderly & MPDD-Young** (ACM MM 2025 Grand Challenge) | Elderly: 564 mẫu · Young: 528 mẫu | Người Trung Quốc: **người cao tuổi và người trẻ** (khớp persona THPT và người cao tuổi của nhóm) | Đặc trưng **OpenFace**, DenseNet, ResNet (cửa sổ 1s/5s) + âm thanh | PHQ-9 → 2/3/5 lớp; có thêm tính cách Big Five và nhân khẩu học | Qua website challenge | **P0** | [Website](https://hacilab.github.io/MPDDChallenge.github.io) · [arXiv 2505.10034](https://arxiv.org/abs/2505.10034) | ☐ ___ |
| D5 | **CMDC** (Chinese Multimodal Depression Corpus) | 78 người; **45 có video** (19 trầm cảm nặng, 26 khỏe mạnh) | Người Trung Quốc, phỏng vấn bán cấu trúc 12 câu bám theo PHQ-9 | Video/âm thanh/văn bản, chú thích đặc trưng | Chẩn đoán MDD + PHQ-9 | IEEE DataPort (CC BY); ký EULA rồi gửi email cho tác giả để lấy mật khẩu giải nén; 6,5 GB | P1 | [IEEE DataPort](https://ieee-dataport.org/open-access/chinese-multimodal-depression-corpus) | ☐ ___ |
| D6 | **D-Vlog** (AAAI 2022) | 961 vlog, ~160 giờ | 816 người, YouTube | 68 landmark (Dlib) + âm thanh eGeMAPS | Trầm cảm / bình thường (gán nhãn thủ công) | Xin qua trang tác giả | P1 | [Paper](https://cdn.aaai.org/ojs/21483/21483-13-25496-1-2-20220628.pdf) · [Trang tác giả](https://sites.google.com/view/jeewoo-yoon/dataset) | ☐ ___ |

## B. Dataset bổ trợ (tiền huấn luyện biểu cảm / AU, thích nghi khuôn mặt người Việt)

| # | Dataset | Nội dung | Dùng để | Truy cập | Ưu tiên | Nguồn | Kiểm tra |
|---|---|---|---|---|---|---|---|
| X1 | **FER-2013** | ~35.900 ảnh xám 48×48, 7 cảm xúc | Tiền huấn luyện bộ mã hóa cảm xúc; demo nhanh ở Lab B1 | Kaggle, tải ngay | P2 | [Kaggle](https://www.kaggle.com/datasets/msambare/fer2013) | ☐ ___ |
| X2 | **DISFA** | 130.815 khung hình, 27 người, cường độ AU 0–5 | Kiểm tra độ chính xác của AU lấy từ MediaPipe so với nhãn FACS | Xin quyền từ ĐH Denver | P2 | [Semantic Scholar](https://www.semanticscholar.org/paper/DISFA:-A-Spontaneous-Facial-Action-Intensity-Mavadati-Mahoor/e0867d523f610b32267fa7ec35a510936b8b595f) | ☐ ___ |
| X3 | **Vietnamese Facial Expression Dataset** (ACM 2024) | 3.087 ảnh, 441 **người Việt**, 7 cảm xúc cơ bản | Kiểm tra sai lệch khi áp dụng lên khuôn mặt người Việt (KPI K3) | Liên hệ tác giả qua bài báo | P2 | [DOI 10.1145/3654522.3654523](https://doi.org/10.1145/3654522.3654523) | ☐ ___ |

## C. Cách dùng

- Ưu tiên dữ liệu **châu Á** (LMVD, MPDD, CMDC) vì gần người Việt hơn DAIC-WOZ (Mỹ) và AVEC (Đức).
- Dùng đặc trưng AU/landmark có sẵn, không cần video thô → khớp pipeline MediaPipe → AU của nhóm.
- Huấn luyện trên bộ này, kiểm tra trên bộ khác; chia dữ liệu theo người.
- Nhãn vlog (LMVD, D-Vlog) không phải chẩn đoán lâm sàng → báo cáo tách riêng. Không phân phối lại dữ liệu.
