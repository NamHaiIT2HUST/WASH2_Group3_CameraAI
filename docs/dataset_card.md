# Data card – EndoLens Edge

> Phiên bản 1.0 · 05/12/2026 · Người lập: Nguyễn Đào Nam Hải (@NamHaiIT2HUST)
> Licence được đọc trực tiếp từ trang gốc của tác giả vào ngày lập; cột **Kiểm chứng** ghi nguồn đã mở.

## 1. Mục đích sử dụng (Intended Use)

| | |
|---|---|
| **Được phép** | Huấn luyện và đánh giá mô hình phát hiện/phân vùng polyp **cho mục đích nghiên cứu và giáo dục** trong đồ án WASH 2 · DA3 |
| **Không được phép** | Chẩn đoán, ra quyết định lâm sàng, dùng như trang thiết bị y tế; mọi mục đích thương mại; phân phối lại dữ liệu; mọi cố gắng tái nhận dạng người bệnh |
| **Người dùng dữ liệu** | Chỉ thành viên dự án (xem [TEAM.md](TEAM.md)) |
| **Chính sách đi kèm** | [data_policy.md](data_policy.md) |

## 2. Tổng quan 4 dataset

| Dataset | Vai trò | Số ảnh / video | Nhãn | Licence | Thương mại | Phân phối lại |
|---|---|---|---|---|---|---|
| **Kvasir-SEG** | Huấn luyện + kiểm tra nội bộ | 1.000 ảnh | Mask + bbox | Điều khoản riêng: chỉ nghiên cứu/giáo dục | ❌ | ❌ (không có quyền) |
| **PolypGen** | Kiểm tra ngoài (6 trung tâm) | 3.762 khung có polyp + 4.275 khung âm tính | Mask + bbox | CC BY 4.0 | ✅ (dự án vẫn không dùng) | ✅ kèm ghi nguồn (dự án không làm) |
| **PolypDB** | Kiểm tra ngoài: Việt Nam, 5 chế độ ánh sáng | 3.934 ảnh | Mask + bbox | Điều khoản README: nghiên cứu/giáo dục | ❌ | ❌ (không có quyền) |
| **REAL-Colon** | Video: báo động giả/phút, demo | 60 ca, 2,76 triệu khung | Bbox, mô bệnh học, kích thước | CC BY 4.0 | ✅ (dự án vẫn không dùng) | ✅ kèm ghi nguồn (dự án không làm) |

**Mức hạn chế chung của dự án = mức chặt nhất:** chỉ nghiên cứu/giáo dục, không thương mại, không phân phối lại, ghi nguồn đầy đủ.

## 3. Chi tiết từng dataset

### 3.1 Kvasir-SEG

| Mục | Nội dung |
|---|---|
| Nguồn | Simula Research Laboratory, Bệnh viện Bærum (Na Uy) · https://datasets.simula.no/kvasir-seg/ |
| Licence (trích nguyên văn) | *"The use of the Kvasir-SEG dataset is restricted for research and educational purposes. The use of the Kvasir-SEG dataset for commercial purposes is forbidden without prior written permission."* Mọi tài liệu dùng dataset phải trích dẫn bài báo gốc |
| Kiểm chứng | Trang gốc, mục *Terms of use*, 05/12/2026 |
| Quy mô & định dạng | 1.000 ảnh JPEG, độ phân giải 332×487 đến 1920×1072; mask nhị phân 1-bit; bbox trong file JSON; 46,2 MB |
| Cách lấy | Tải trực tiếp `https://datasets.simula.no/downloads/kvasir-seg.zip` |
| Rủi ro định danh | Ảnh gốc có ô định vị ScopeGuide màu xanh ở góc dưới (tác giả đã che đen trong Kvasir-SEG); có viền đen ngoài vùng ống soi. Không có metadata bệnh nhân |
| Trích dẫn | Jha D, Smedsrud PH, Riegler MA, Halvorsen P, de Lange T, Johansen D, Johansen HD. **Kvasir-SEG: A Segmented Polyp Dataset.** In: MultiMedia Modeling (MMM 2020), LNCS 11962, pp. 451–462. Springer, 2020. https://doi.org/10.1007/978-3-030-37734-2_37 |

### 3.2 PolypGen

| Mục | Nội dung |
|---|---|
| Nguồn | 6 trung tâm: Na Uy, Pháp, Anh, Ai Cập, Ý · Synapse `syn26376615` · https://github.com/DebeshJha/PolypGen |
| Licence | **CC BY 4.0** – bài báo ghi dataset được công bố theo Creative Commons CC-BY, dùng được cho giáo dục, nghiên cứu và thương mại; đã qua quy trình ẩn danh đầy đủ |
| Kiểm chứng | Bài báo Sci Data 2023 và bản arXiv 2106.04463 (trang Synapse cần đăng nhập) |
| Quy mô & định dạng | 1.537 ảnh đơn + 2.225 khung trong chuỗi video có polyp; 4.275 khung âm tính; độ phân giải 384×288 đến 1920×1080; mask + bbox |
| Cách lấy | Tạo tài khoản Synapse miễn phí → tải `syn26376615` |
| Rủi ro định danh | Thấp (tác giả đã ẩn danh); vẫn chạy pipeline ẩn danh để xóa viền/chữ còn sót |
| Trích dẫn | Ali S, Jha D, Ghatwary N, et al. **A multi-centre polyp detection and segmentation dataset for generalisability assessment.** *Scientific Data* 10, 75 (2023). https://doi.org/10.1038/s41597-023-01981-y |

### 3.3 PolypDB

| Mục | Nội dung |
|---|---|
| Nguồn | Na Uy (Simula/Bærum), Thụy Điển (Karolinska), **Việt Nam (Bệnh viện ĐH Y Hà Nội, Viện Tiêu hóa Gan mật)** · https://github.com/DebeshJha/PolypDB · OSF https://osf.io/pr7ms/ |
| Licence (trích nguyên văn) | README: *"The dataset is open for research and educational purposes."* Licence MIT trong repo **chỉ áp dụng cho mã nguồn**; trang OSF không gắn licence → dự án áp dụng mức chặt: chỉ nghiên cứu/giáo dục, không phân phối lại |
| Kiểm chứng | README trên GitHub, 05/12/2026 |
| Quy mô & định dạng | 3.934 ảnh: WLI 3.558, NBI 146, LCI 60, BLI 70, FICE 70; theo trung tâm: Na Uy 2.724, Thụy Điển 40, Việt Nam 1.200; mask + bbox; 1,39 GB |
| Cách lấy | Tải trực tiếp từ OSF |
| Rủi ro định danh | Thấp; ảnh từ nhiều hãng máy → có thể còn viền/chữ, chạy pipeline ẩn danh |
| ⚠ Chồng lấn | Phần Na Uy có thể trùng ảnh Kvasir-SEG → **loại ảnh trùng bằng hash** trước khi đánh giá. Phần Việt Nam có thể cùng nguồn với BKAI-IGH NeoPolyp → không dùng hai bộ cùng lúc |
| Trích dẫn | Jha D, Tomar NK, Sharma V, Trinh Q-H, Biswas K, et al. **PolypDB: A Curated Multi-Center Dataset for Development of AI Algorithms in Colonoscopy.** arXiv:2409.00045 (2024). https://arxiv.org/abs/2409.00045 |

### 3.4 REAL-Colon

| Mục | Nội dung |
|---|---|
| Nguồn | 6 trung tâm, 4 nghiên cứu lâm sàng · Figshare+ https://doi.org/10.25452/figshare.plus.22202866 |
| Licence | **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/) |
| Kiểm chứng | Figshare API, bản v2, 05/12/2026 |
| Quy mô & định dạng | 60 ca nội soi đầy đủ, 2,76 triệu khung, 351 nghìn bbox (VOC XML); kèm mô bệnh học, kích thước polyp, vị trí giải phẫu; 123 file, mỗi video 6–11 GB |
| Cách lấy | Tải **từng video riêng** (ví dụ `001-001_frames.tar.gz` 9,5 GB + file annotation), không cần tải cả bộ ~1 TB |
| Rủi ro định danh | Video gốc có thể chứa chữ in đè → chạy pipeline ẩn danh trên khung hình |
| Trích dẫn | Biffi C, et al. **REAL-Colon: A dataset for developing real-world AI applications in colonoscopy.** *Scientific Data* 11, 539 (2024). https://doi.org/10.1038/s41597-024-03359-0 |

## 4. Dataset đã cân nhắc nhưng không dùng

| Dataset | Lý do loại |
|---|---|
| BKAI-IGH NeoPolyp (Việt Nam, Kaggle) | Luật cuộc thi được báo là yêu cầu xóa dữ liệu sau cuộc thi ⚠ – không đủ chắc để dùng lâu dài |
| CVC-ColonDB, ETIS-LaribPolypDB | Trang gốc không còn hoạt động, không tìm thấy điều khoản sử dụng; chỉ có bản sao không chính thức |
| SUN / SUN-SEG | Phải gửi email xin, thời gian chờ có thể vượt hạn đồ án |
| LDPolypVideo | Không ghi licence |

Chi tiết khảo sát 11 dataset: [research/datasets.md](research/datasets.md).

## 5. Phân bố & thiên lệch đã biết

- **Địa lý:** đa số ảnh từ châu Âu; dữ liệu Việt Nam chỉ có 1.200 ảnh (PolypDB) → hiệu năng trên người Việt phải báo cáo riêng.
- **Chế độ ánh sáng:** 90% là WLI; NBI/BLI/FICE/LCI chỉ 60–146 ảnh mỗi loại → khoảng tin cậy rộng.
- **Kích thước polyp:** Kvasir-SEG thiên về polyp lớn, dễ thấy; polyp nhỏ/phẳng (loại hay bị bỏ sót) ít hơn → REAL-Colon dùng để kiểm tra trên ca thật.
- **Không có** thông tin tuổi, giới tính, dân tộc của người bệnh → không đánh giá được công bằng theo nhân khẩu học, chỉ theo trung tâm và chế độ ánh sáng.

## 6. Lưu trữ & xử lý

- Dữ liệu gốc: `data/raw/<dataset>/` · dữ liệu sau ẩn danh: `data/anon/<dataset>/` (đã chặn trong `.gitignore`).
- Mọi dữ liệu chạy qua `src/anonymize.py` trước khi dùng; log kiểm toán `anonymize_log.csv` lưu cùng thư mục đầu ra.
- Thời hạn lưu, quyền truy cập, quy trình xóa: xem [data_policy.md](data_policy.md).
