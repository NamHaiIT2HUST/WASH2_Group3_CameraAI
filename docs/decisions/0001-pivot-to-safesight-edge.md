# ADR-0001: Chuyển đề tài sang SafeSight Edge (giám sát PPE bằng camera AI)

| | |
|---|---|
| **Trạng thái** | Đã chấp nhận – chờ mentor xác nhận tiêu chí chấm |
| **Ngày** | 19/12/2026 |
| **Người quyết định** | Nguyễn Đào Nam Hải (@NamHaiIT2HUST) |
| **Thay thế** | EndoLens Edge (05/12 – 18/12/2026), MoodLens (22/11 – 04/12/2026) |

## Bối cảnh

Nhóm cần một đề tài camera AI để phát triển từ A3 (19/12) đến Demo Day (25 – 31/01/2027), đúng định hướng **EdgeAI + Computer Vision**. Đề tài đang làm là EndoLens Edge (phân vùng polyp nội soi), đã nộp A1 và A2 buổi 3. Khi chuẩn bị A3, nhóm nhận ra bốn vấn đề của EndoLens:

1. **Không demo được bằng camera thật.** Không có ống nội soi, nên demo chỉ là phát lại video; phần "camera AI" mờ nhạt trước ban giám khảo.
2. **Không kiểm thử được với người dùng thật.** Bài A6 yêu cầu thử nghiệm người dùng, nhưng nhóm không tiếp cận được bác sĩ nội soi.
3. **Khó hiểu với người ngoài ngành.** Phải giải thích polyp, nội soi, chế độ ánh sáng trước khi nói tới AI.
4. **Lĩnh vực đã bão hòa.** Dice trên Kvasir-SEG của các nghiên cứu đã vượt 0,9; đã có sản phẩm thương mại; điểm mới của sinh viên khó nổi bật.

## Các phương án đã cân nhắc

Lấy từ danh sách đề tài tham chiếu của chương trình (377 đề, lọc ra các đề dùng camera AI):

| Tiêu chí | Giữ EndoLens | DEV-12 GuardianCam (té ngã) | DEV-02 DriverGuard | **MFG-20 PPE & Zone Safety** |
|---|---|---|---|---|
| Demo bằng camera thật | ❌ | ✅ | ✅ | ✅ |
| Người xem hiểu ngay | ❌ | ✅ | ✅ | ✅ |
| Kiểm thử với người dùng thật | ❌ | ⚠️ khó tìm người già | ✅ | ✅ (vai cán bộ an toàn) |
| Dataset mở, licence rõ | ✅ | ⚠️ ít, phần lớn quay trong lab | ⚠️ | ✅ Construction-PPE (CC BY 4.0), SH17 |
| Đúng hướng EdgeAI + CV (YOLO, INT8, edge) | ✅ | ✅ | ✅ | ✅ |
| Đo được bằng KPI kiểu DA3 (mAP, độ trễ, độ bền) | ✅ | ⚠️ thiên về pose/chuỗi thời gian | ⚠️ thiên về landmark mắt | ✅ phát hiện vật thể, mAP |
| Có vấn đề thực tế, số liệu Việt Nam | ✅ | ✅ | ✅ | ✅ 8.286 vụ TNLĐ, 727 người chết năm 2024 |
| Tận dụng được việc đã làm | – | Một phần | Một phần | ✅ quyền riêng tư, data policy, CI, lọc báo động theo thời gian |

## Quyết định

Chọn **MFG-20 – SafeSight Edge**: camera AI phát hiện công nhân thiếu đồ bảo hộ và người đi vào vùng nguy hiểm khi máy đang chạy, chạy offline trên thiết bị biên, làm mờ mặt trước khi lưu bằng chứng.

## Hệ quả

**Tích cực**
- Demo trực tiếp bằng webcam, mũ bảo hộ và áo phản quang; không phụ thuộc thiết bị chuyên dụng.
- KPI của khóa (mAP, độ trễ p95, FPS, độ bền, ổn định, tái lập) áp dụng được gần như nguyên vẹn.
- Giữ lại được: pipeline quyền riêng tư (làm mờ, xóa EXIF), cách viết data policy theo Luật 91/2025/QH15, CI, kỹ thuật lọc báo động giả theo thời gian và hiệu chỉnh độ tin cậy.

**Tiêu cực / việc phải làm thêm**
- Tài liệu A1, A2 buổi 3 viết cho EndoLens → làm lại `dataset_card.md`, `data_policy.md`, `architecture.md` cho SafeSight ở Phase 2 (ROADMAP mục 2.9).
- A3 hạn 19/12 trùng ngày đổi đề tài → có thể phải xin gia hạn vài ngày.
- Khóa là "DA3 Camera AI (y tế)" → cần mentor xác nhận đề tài an toàn lao động được chấp nhận và tiêu chí chấm A3 – A7.
- Ultralytics dùng AGPL-3.0 → repo đổi licence sang AGPL-3.0 (đã làm, ROADMAP mục 0.2).

**Lưu trữ**
- EndoLens: tag Git `archive/endolens` (`git checkout archive/endolens`).
- MoodLens (bài A0): tag Git `archive/moodlens`.

## Tham khảo
- [README – SafeSight Edge](../../README.md) · [ROADMAP](../ROADMAP.md)
- [Thông báo 630/TB-BLĐTBXH về tình hình tai nạn lao động năm 2024](https://thuvienphapluat.vn/van-ban/Lao-dong-Tien-luong/Thong-bao-630-TB-BLDTBXH-2025-tinh-hinh-tai-nan-lao-dong-2024-644581.aspx)
