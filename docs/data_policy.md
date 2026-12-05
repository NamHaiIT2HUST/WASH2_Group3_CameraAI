# Chính sách dữ liệu – EndoLens Edge

> Phiên bản 1.0 · Hiệu lực từ 05/12/2026 · Người chịu trách nhiệm: Nguyễn Đào Nam Hải (@NamHaiIT2HUST)
> Áp dụng cho mọi dữ liệu dùng trong dự án EndoLens Edge (WASH 2 · DA3 Camera AI y tế).

## 1. Phạm vi & mục đích sử dụng

- EndoLens Edge là sản phẩm **chỉ phục vụ nghiên cứu và giáo dục**. Hệ thống **KHÔNG chẩn đoán, KHÔNG ra quyết định lâm sàng**, không phải trang thiết bị y tế theo Nghị định 98/2021/NĐ-CP. Mọi gợi ý phải được bác sĩ xem xét.
- Dữ liệu chỉ được dùng để huấn luyện, đánh giá và trình diễn mô hình phát hiện/phân vùng polyp trong khuôn khổ đồ án.
- Cấm dùng dữ liệu cho mục đích thương mại, quảng cáo, bảo hiểm, tuyển dụng, hoặc bất kỳ mục đích nào ngoài phạm vi trên.

## 2. Phân loại dữ liệu

| Loại | Mô tả | Mức nhạy cảm | Căn cứ |
|---|---|---|---|
| **A – Dataset công khai đã ẩn danh** | Kvasir-SEG, PolypGen, PolypDB, REAL-Colon (xem [dataset_card.md](dataset_card.md)) | Thấp: đã khử nhận dạng bởi tác giả, nhưng vẫn là dữ liệu sức khỏe gốc → xử lý thận trọng | Dữ liệu sau khi khử nhận dạng không còn là dữ liệu cá nhân (Luật 91/2025/QH15, Điều 2) |
| **B – Dữ liệu tự thu thập** (ảnh/video nội soi từ bệnh viện, nếu có trong tương lai) | Hình ảnh nội soi gắn với một người bệnh | **Cao – dữ liệu cá nhân nhạy cảm** | "Tình trạng sức khỏe" là dữ liệu nhạy cảm (NĐ 356/2025, Điều 4 khoản 1 điểm d); "Hình ảnh của cá nhân" là dữ liệu cơ bản (NĐ 356/2025, Điều 3 khoản 6) |
| **C – Dữ liệu dẫn xuất** | Trọng số mô hình, chỉ số đánh giá, log kiểm toán, log sự kiện trên thiết bị (không chứa ảnh) | Thấp | – |

**Hiện tại dự án CHỈ dùng dữ liệu loại A.** Dữ liệu loại B chỉ được thu thập khi đáp ứng đủ mục 7.

## 3. Nguồn & licence

- Chỉ dùng dataset có licence/điều khoản rõ ràng, đã ghi trong [dataset_card.md](dataset_card.md); áp dụng **mức hạn chế chặt nhất** giữa các bộ: chỉ nghiên cứu/giáo dục, không thương mại, không phân phối lại, ghi nguồn đầy đủ.
- Mỗi lần thêm dataset mới phải cập nhật data card qua Pull Request có review.

## 4. Lưu trữ

| Quy định | Chi tiết |
|---|---|
| Nơi lưu | Chỉ trên laptop của người chịu trách nhiệm, trong `data/raw/` (gốc) và `data/anon/` (sau ẩn danh) |
| Mã hóa | Ổ đĩa bật **BitLocker** (Windows); bản sao lưu (nếu có) đặt trên ổ SSD ngoài **có mã hóa** |
| Cấm | Commit dữ liệu lên Git (đã chặn bằng `.gitignore`); tải lên dịch vụ đám mây công khai; gửi qua mạng xã hội, email, chat |
| Huấn luyện trên đám mây (nếu bắt buộc) | Chỉ dùng **dữ liệu loại A đã qua `src/anonymize.py`**, lưu ở thư mục riêng tư, xóa ngay khi phiên huấn luyện kết thúc |
| Salt mã giả | Lưu trong biến môi trường `ANON_SALT` và trình quản lý mật khẩu; **không bao giờ** ghi vào repo, tài liệu hay chat |
| Thiết bị biên (Pi 5) | Xử lý khung hình trong bộ nhớ, **không lưu ảnh/video**; chỉ lưu log sự kiện (thời điểm, độ tin cậy, phản hồi của bác sĩ) |

## 5. Quyền truy cập

| Vai trò | Dữ liệu gốc (`raw`) | Dữ liệu ẩn danh (`anon`) | Kết quả, mô hình | Salt |
|---|---|---|---|---|
| Người chịu trách nhiệm dự án | ✅ | ✅ | ✅ | ✅ |
| Mentor / giảng viên chấm | ❌ | ❌ (chỉ xem ảnh minh họa đã ẩn danh trong báo cáo) | ✅ | ❌ |
| Thành viên mới (nếu có) | ❌ | ✅ sau khi đọc và đồng ý chính sách này | ✅ | ❌ |
| Bất kỳ ai khác | ❌ | ❌ | Chỉ chỉ số tổng hợp công khai | ❌ |

- Mọi lần chạy pipeline ẩn danh sinh log `anonymize_log.csv` (file nào, kết quả, hash đầu ra) để truy vết.
- Cấp hoặc thu hồi quyền phải ghi lại trong lịch sử issue trên Kanban.

## 6. Thời hạn lưu trữ & xóa

| Dữ liệu | Thời hạn | Cách xóa |
|---|---|---|
| Dataset loại A (`raw` + `anon`) | Xóa **trong 30 ngày sau Demo Day**, chậm nhất **02/03/2027**; xóa sớm hơn nếu tác giả dataset thu hồi quyền hoặc yêu cầu | Xóa an toàn (`cipher /w` hoặc SDelete trên Windows), kể cả bản sao lưu |
| Bản sao trên đám mây (nếu có) | Xóa ngay sau mỗi phiên huấn luyện | Xóa file + dọn thùng rác của dịch vụ |
| Dữ liệu loại B (nếu có) | Chỉ giữ đến khi đạt mục đích thu thập, tối đa đến hết đồ án; xóa ngay khi người bệnh yêu cầu | Như trên |
| Trọng số mô hình, chỉ số (loại C) | Giữ đến **30/06/2027** để phục vụ đánh giá khóa học, không phân phối trọng số huấn luyện trên dữ liệu phi thương mại | Xóa file |
| Log kiểm toán | Giữ cùng thời hạn với dữ liệu tương ứng | Xóa cùng dữ liệu |

**Nhật ký xóa:** mỗi lần xóa ghi một dòng (ngày, dữ liệu, cách xóa, người thực hiện) vào issue "Xóa dữ liệu sau Demo Day" trên Kanban.

**Yêu cầu của chủ thể dữ liệu:** với dữ liệu loại A, chuyển yêu cầu tới tác giả dataset và ngừng dùng dữ liệu liên quan. Với dữ liệu loại B: phản hồi trong **02 ngày làm việc**, thực hiện xóa trong **20 ngày** (30 ngày nếu cần bên thứ ba thực hiện) theo NĐ 356/2025, Điều 5.

## 7. Thu thập dữ liệu mới (loại B) – điều kiện bắt buộc

Dự án **không thu thập** dữ liệu người bệnh ở giai đoạn hiện tại. Nếu sau này hợp tác với bệnh viện, phải có đủ:

1. **Sự đồng ý rõ ràng, tự nguyện, bằng văn bản** của người bệnh, nêu loại dữ liệu, mục đích, thời hạn, quyền rút lại (Luật 91/2025, Điều 9 và Điều 10); dữ liệu sức khỏe phải có đồng ý (Luật 91/2025, Điều 26).
2. Chấp thuận của **hội đồng đạo đức** và lãnh đạo bệnh viện; tuân thủ nghĩa vụ giữ bí mật hồ sơ bệnh án (Luật Khám bệnh, chữa bệnh 15/2023/QH15).
3. **Ẩn danh ngay tại nguồn** bằng `src/anonymize.py` trước khi dữ liệu rời bệnh viện; file có `BurnedInAnnotation=YES` phải được người kiểm tra thủ công.
4. Lập **hồ sơ đánh giá tác động xử lý dữ liệu cá nhân** trước khi xử lý (Luật 91/2025, Điều 21).
5. Cập nhật chính sách này và data card qua Pull Request.

## 8. Cấm tái nhận dạng

- Nghiêm cấm mọi hành vi tìm cách xác định người bệnh từ dữ liệu đã ẩn danh: đối chiếu với nguồn khác, khôi phục chữ đã che, suy luận từ metadata.
- Quá trình khử nhận dạng phải được kiểm soát chặt, không tái nhận dạng (Luật 91/2025, Điều 14). Điều khoản tương tự có trong licence của các dataset (ví dụ SCIN Data Use License).
- Kiểm soát kỹ thuật: bộ test tự động (`tests/test_anonymize.py`) chạy trên CI ở mỗi PR, chứng minh không còn tag DICOM định danh, chuỗi định danh gốc, chữ in đè ngoài vùng ống soi, hay metadata EXIF/GPS.

## 9. Xử lý sự cố lộ dữ liệu

1. **Phát hiện:** ví dụ lỡ commit dữ liệu, mất laptop, lộ salt.
2. **Khoanh vùng ngay:** thu hồi quyền, đổi salt, xóa commit khỏi lịch sử Git và báo GitHub xóa cache nếu cần, khóa thiết bị từ xa.
3. **Thông báo:** báo mentor ngay; với dữ liệu loại B, thông báo cơ quan chuyên trách bảo vệ dữ liệu cá nhân **chậm nhất 72 giờ** kể từ khi phát hiện (Luật 91/2025, Điều 23), nội dung thông báo theo NĐ 356/2025, Điều 28.
4. **Khắc phục & rút kinh nghiệm:** ghi lại nguyên nhân, bổ sung test hoặc quy tắc để không lặp lại.

## 10. Kiểm tra tuân thủ

| Kiểm tra | Tần suất |
|---|---|
| `git status` không có file trong `data/` trước mỗi commit | Mỗi commit |
| CI chạy `pytest` (test ẩn danh) – bắt buộc pass mới được merge | Mỗi Pull Request |
| Rà soát data card khi thêm/bớt dataset | Mỗi lần thay đổi |
| Rà soát toàn bộ chính sách | Mỗi phase của ROADMAP |

## 11. Căn cứ pháp lý

| Văn bản | Nội dung áp dụng | Mức kiểm chứng |
|---|---|---|
| **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (thông qua 26/06/2025, hiệu lực 01/01/2026 – Điều 38) | Điều 2: định nghĩa dữ liệu cá nhân, khử nhận dạng; dữ liệu sau khử nhận dạng không còn là dữ liệu cá nhân · Điều 4: quyền chủ thể · Điều 9, 10: đồng ý, rút lại đồng ý · Điều 14: xóa dữ liệu; kiểm soát khử nhận dạng, không tái nhận dạng · Điều 21: đánh giá tác động · Điều 23: thông báo vi phạm 72 giờ · Điều 26: dữ liệu sức khỏe | Đối chiếu qua bản toàn văn thứ cấp (congluatviet.vn); cổng vbpl.vn không truy cập tự động được |
| **Nghị định 356/2025/NĐ-CP** (ban hành 31/12/2025, hiệu lực 01/01/2026) | Điều 3 khoản 6: hình ảnh cá nhân là dữ liệu cơ bản · Điều 4 khoản 1 điểm d, đ: sức khỏe, sinh trắc học là dữ liệu nhạy cảm · Điều 5: phản hồi 02 ngày làm việc, thực hiện 20 ngày (30 ngày nếu có bên thứ ba) · Điều 9: mã hóa, ẩn danh khi xử lý dữ liệu lớn · Điều 28: nội dung thông báo vi phạm · Điều 42: thay thế Nghị định 13/2023/NĐ-CP | **Đã đối chiếu toàn văn** (luatnguyen.vn), 05/12/2026 |
| **Luật Khám bệnh, chữa bệnh số 15/2023/QH15** | Giữ bí mật thông tin trong hồ sơ bệnh án | Theo chinhphu.vn |
| **Nghị định 98/2021/NĐ-CP** | Quản lý trang thiết bị y tế → sản phẩm không quảng bá như công cụ chẩn đoán | – |
| **DICOM PS3.15 Annex E** | Chuẩn kỹ thuật ẩn danh header DICOM, áp dụng trong `src/anonymize.py` | Bảng E.1-1, dicom.nema.org |

## 12. Lịch sử phiên bản

| Phiên bản | Ngày | Thay đổi |
|---|---|---|
| 1.0 | 05/12/2026 | Bản đầu tiên cho đề tài EndoLens Edge |
