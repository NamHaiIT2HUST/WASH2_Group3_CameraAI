# Thử nghiệm người dùng – dashboard SafeSight Edge (A6)

**Mục tiêu:** đo xem một người chưa từng dùng hệ thống, đóng vai **cán bộ an toàn**, có duyệt cảnh báo nhanh và đúng không, thấy hệ thống dễ dùng tới đâu (SUS) và tin hệ thống tới đâu.

**Quy mô:** 3–5 người, mỗi người 15–20 phút, trực tiếp hoặc online (chia sẻ màn hình, người tham gia điều khiển qua Remote Control hoặc nói cho điều phối viên thao tác).

**Quyền riêng tư:** người tham gia **không bị quay, chụp hay ghi âm**. Chỉ ghi: mã ẩn danh (P1, P2…), thao tác trên dashboard, thời gian, câu trả lời phiếu và góp ý (ghi tay, không ghi tên). Ảnh trên dashboard là ảnh **Pexels** (giấy phép miễn phí), đã làm mờ mặt.

## Tài liệu

| File | Dùng khi nào |
|---|---|
| [consent.md](consent.md) | Đọc / gửi cho người tham gia **trước** buổi, xin đồng ý |
| [tasks.md](tasks.md) | Điều phối viên đọc từng nhiệm vụ; **phiếu ghi chép** ở cuối file |
| [sus.md](sus.md) | Người tham gia trả lời sau khi làm xong nhiệm vụ |
| `runs/user-test/answer_key.csv` | Đáp án 10 cảnh báo – **không** cho người tham gia xem |

## Chuẩn bị (một lần)

```bash
python -m src.safesight.user_test seed --device 0
```

Lệnh trên chạy pipeline trên các video Pexels đã kiểm tra bằng mắt (A6 mục 4.3) và dựng nhật ký **10 cảnh báo**: 7 vi phạm thật (thiếu áo phản quang, đầu trần, vào vùng cấm khi máy chạy) và **3 báo nhầm thật** của hệ thống (người ở rất xa, mũ tối nhìn từ phía sau, áo bị che khi cúi người). Thứ tự được trộn ngẫu nhiên, thời gian giả lập một ca làm việc.

## Mỗi buổi

1. **Khôi phục nhật ký** về trạng thái chưa duyệt:

   ```bash
   python -m src.safesight.user_test reset
   ```

2. **Mở dashboard** (terminal riêng), mở http://127.0.0.1:7860 trên trình duyệt:

   ```bash
   python -m src.safesight.dashboard --events runs/user-test/events.db
   ```

3. Đọc [consent.md](consent.md), xin đồng ý bằng lời (ghi "đồng ý" + giờ vào phiếu ghi chép).
4. Đọc lời giới thiệu (dưới đây), rồi lần lượt 5 nhiệm vụ trong [tasks.md](tasks.md). Bấm giờ, ghi vào phiếu. **Không gợi ý** – nếu người tham gia hỏi, trả lời "bạn cứ làm như bạn nghĩ là đúng".
5. Phát phiếu [sus.md](sus.md) + câu hỏi mức tin tưởng; ghi điểm vào `runs/user-test/sus.csv`.
6. Hỏi 3 câu phỏng vấn ngắn cuối [tasks.md](tasks.md), ghi nguyên văn.
7. **Lưu kết quả** (đổi P1 thành mã người tham gia):

   ```bash
   python -m src.safesight.user_test collect --participant P1
   ```

## Lời giới thiệu (đọc nguyên văn)

> "Cảm ơn bạn đã tham gia. Hôm nay bạn đóng vai **cán bộ an toàn** của một công trường. Hệ thống camera AI tự phát hiện người thiếu đồ bảo hộ hoặc vào vùng nguy hiểm khi máy đang chạy, rồi đưa cảnh báo lên trang này. **AI có thể sai** – việc của bạn là xem từng cảnh báo và quyết định **xác nhận** (đúng là vi phạm) hay **bác bỏ** (AI báo nhầm). Chúng tôi đang đánh giá **hệ thống**, không đánh giá bạn; không có câu trả lời sai về phía bạn. Bạn hãy nói to suy nghĩ khi làm. Tên bạn không được ghi lại; bạn dùng mã **P…** khi điền ô 'Người xem xét'."

## Tổng hợp (sau buổi cuối)

`runs/user-test/sus.csv` – mỗi dòng một người, cột `participant,q1,…,q10,trust`:

```
participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10,trust
P1,4,2,5,1,4,2,5,1,4,2,4
```

```bash
python -m src.safesight.user_test report
```

Ra `runs/user-test/report.md`: số quyết định sai (xác nhận nhầm cảnh báo sai / bác bỏ nhầm vi phạm thật), thời gian duyệt trung vị mỗi cảnh báo (từ dấu thời gian duyệt trong nhật ký), điểm SUS (0–100, ≥ 68 là chấp nhận được), mức tin tưởng. Kết quả và góp ý đưa vào `docs/robustness.md`; mỗi vấn đề giao diện quan trọng → 1 issue GitHub nhãn `ux`.
