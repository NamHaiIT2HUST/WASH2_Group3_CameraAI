# Hướng dẫn gán nhãn polyp – EndoLens Edge

> Phiên bản 1.1 · 05/12/2026 · Áp dụng cho tập nhãn `polypdb-vn-v1` và mọi lần gán nhãn sau.
> Nhãn phục vụ **nghiên cứu/giáo dục**, không phải chẩn đoán. Người gán không cần là bác sĩ nhưng phải đọc hết tài liệu này trước khi bắt đầu.

## 1. Bài toán & lớp nhãn

| Mục | Quy định |
|---|---|
| Bài toán | Phân vùng (segmentation) polyp trên ảnh nội soi đại tràng |
| Số lớp | **1 lớp:** `polyp` (mã lớp YOLO = `0`) |
| Hình dạng nhãn | **Polygon** (đa giác) bao viền polyp. Không dùng hình chữ nhật |
| Công cụ | [labelme](https://github.com/wkentaro/labelme), chạy **cục bộ, offline** (không dùng công cụ đám mây – theo [data_policy.md](data_policy.md)) |
| Định dạng lưu | labelme JSON (1 file/ảnh) → chuyển sang YOLO-seg bằng `python -m src.labels export` |

**Polyp là gì (đủ để gán nhãn):** khối mô nhô lên hoặc vùng mô phẳng có **màu sắc/bề mặt khác niêm mạc xung quanh** (thường hồng/đỏ hơn, bề mặt sần hoặc có mạch máu khác). Có thể có cuống (như cây nấm) hoặc không cuống (bám sát thành ruột).

## 2. Quy tắc vẽ

| # | Quy tắc | Lý do |
|---|---|---|
| R1 | Vẽ viền **sát mép** nơi màu sắc/bề mặt của polyp chuyển sang niêm mạc bình thường | Mask lệch ra ngoài làm mô hình học sai biên |
| R2 | **Không khoét lỗ** ở vùng phản quang (đốm trắng) nằm trong polyp – đó vẫn là polyp | Phản quang là do ánh sáng, không phải mô khác |
| R3 | **Mỗi polyp một polygon riêng**, kể cả khi hai polyp nằm sát nhau | Giữ đúng số lượng polyp để đo độ nhạy theo polyp |
| R4 | Polyp bị mép vùng ống soi cắt: **chỉ vẽ phần nhìn thấy**, cắt theo mép vùng ống soi | Không đoán phần không thấy |
| R5 | **Không gộp** dụng cụ (kìm, thòng lọng), nước, bọt, phân, máu, nếp gấp bình thường | Chỉ gán nhãn mô polyp |
| R6 | Polyp có cuống: vẽ **phần đầu và phần cuống nhìn rõ**; dừng ở chỗ cuống nhập vào niêm mạc | Thống nhất một quy ước cho cả tập |
| R7 | Mật độ điểm: khoảng **1 điểm mỗi 10–15 pixel** viền, tối thiểu 8 điểm; dày hơn ở chỗ cong gấp | Đủ mịn mà không mất thời gian |
| R8 | Chế độ ánh sáng NBI/BLI/FICE/LCI: **áp dụng y hệt** các quy tắc trên | Một bộ quy tắc cho mọi chế độ |
| R9 | Ảnh **không có polyp** (âm tính): vẫn lưu file JSON với danh sách `shapes` rỗng | Phân biệt "không có polyp" với "chưa gán" |

## 3. Ví dụ đúng / sai

Ảnh minh họa tự vẽ (không dùng ảnh dataset vì licence cấm phân phối lại):

![Ví dụ đúng sai](images/labeling_examples.png)

| Ô | Tình huống | Đúng/Sai | Giải thích |
|---|---|---|---|
| 1 | Viền sát mép polyp | ✅ | Đúng R1 |
| 2 | Viền rộng, ăn vào niêm mạc | ❌ | Vi phạm R1 – Dice với chuyên gia sẽ giảm mạnh |
| 3 | Khoét lỗ ở đốm phản quang | ❌ | Vi phạm R2 |
| 4 | Hai polyp, hai polygon | ✅ | Đúng R3 |
| 5 | Polygon gộp cả kìm sinh thiết | ❌ | Vi phạm R5 |
| 6 | Polyp ở mép, cắt theo mép ống soi | ✅ | Đúng R4 |

**Ví dụ trên ảnh thật:** trước khi bắt đầu, mở các ảnh trong `data/anon/polypdb-vn-examples/` (danh sách và tình huống ở [`labels/polypdb-vn-v1/examples.txt`](../labels/polypdb-vn-v1/examples.txt): nhiều polyp, polyp chạm mép, polyp rất nhỏ, polyp lớn, các chế độ BLI/FICE/LCI). Viền xanh trên ảnh là mask của chuyên gia. Các ảnh này **không trùng** với ảnh cần gán, để người gán học quy ước mà không bị ảnh hưởng khi gán.

## 4. Trường hợp khó – gắn cờ (flag)

Trong labelme, mỗi ảnh có thể gắn cờ:

| Cờ | Khi nào dùng | Xử lý sau |
|---|---|---|
| `difficult` | Polyp phẳng, viền mờ, khó xác định ranh giới | Vẫn vẽ theo phán đoán tốt nhất; báo cáo IoU riêng cho nhóm này |
| `unsure` | Không chắc có phải polyp hay không (nếp gấp, phân, bọt) | Vẫn vẽ nếu nghiêng về polyp; thảo luận trong báo cáo đồng thuận |
| `bad_image` | Ảnh quá mờ/tối, không thể gán nhãn | Không vẽ; loại khỏi tập nhãn và ghi lý do |

## 5. Quy trình

1. **Chuẩn bị:** chạy `src/anonymize.py` trên ảnh gốc → dùng ảnh trong `data/anon/` để gán nhãn.
2. **Mở labelme (lần 1):**
   ```bash
   labelme data/anon/polypdb-vn-v1/images --output data/labels/polypdb-vn-v1/pass1 --labels polyp --flags difficult,unsure,bad_image --validate-label exact
   ```
   labelme 7 mặc định tự lưu và **không nhúng ảnh** vào file JSON (chỉ có toạ độ).
3. **Gán nhãn lần 1 – AI gợi ý, người duyệt:**
   - Menu **Edit → Create AI-Polygon** (mô hình SAM2 chạy cục bộ, không gửi ảnh ra ngoài): click vào giữa polyp để AI đề xuất viền, chọn nhãn `polyp`.
   - **Bắt buộc duyệt từng polygon** theo R1–R9: chuyển sang chế độ sửa (`Ctrl + J`), kéo điểm cho sát mép, xóa phần AI vẽ lan sang niêm mạc hoặc dụng cụ, thêm polygon cho polyp AI bỏ sót.
   - AI vẽ sai nhiều thì xóa đi và vẽ tay bằng **Create Polygon** (`Ctrl + N`).
   - Phím `D` sang ảnh tiếp theo.
4. **Gán nhãn lần 2 – vẽ tay hoàn toàn** (30 ảnh, sau ≥ 2 ngày): chỉ dùng **Create Polygon**, không dùng AI-Polygon. Nhờ vậy phép so sánh lần 1 ↔ lần 2 vừa đo độ ổn định của người gán, vừa cho thấy AI gợi ý có làm lệch biên so với phán đoán thuần của người hay không.
5. **Không mở mask chuyên gia** của ảnh đang gán (tránh bị ảnh hưởng).
6. **Tự kiểm tra** sau mỗi 25 ảnh: phóng to kiểm tra viền, đối chiếu quy tắc R1–R9.
7. **Export YOLO:**
   ```bash
   python -m src.labels export data/labels/polypdb-vn-v1/pass1 labels/polypdb-vn-v1
   ```

## 6. Đo đồng thuận giữa người gán

| Phép đo | So sánh | Số ảnh | Mục đích |
|---|---|---|---|
| **Đồng thuận người gán – chuyên gia** | Nhãn lần 1 của người gán ↔ mask do bác sĩ tiêu hóa của PolypDB vẽ | Toàn bộ ≥ 100 ảnh | Đo người gán có hiểu đúng "polyp" và vẽ đúng biên không |
| **Độ ổn định của người gán** | Lần 1 (AI gợi ý + người duyệt) ↔ lần 2 (vẽ tay) của cùng người, cách nhau **≥ 2 ngày**, thứ tự ảnh xáo trộn | 30 ảnh chọn ngẫu nhiên (seed cố định) | Đo quy tắc có đủ rõ để gán lặp lại nhất quán không, và ảnh hưởng của AI gợi ý lên biên polygon |

> **Minh bạch:** nhãn lần 1 được tạo với **AI gợi ý (SAM2) và người duyệt, sửa từng polygon**. Điều này được ghi rõ trong báo cáo đồng thuận; không trình bày nhãn lần 1 là vẽ tay.

**Chỉ số:** IoU = |A ∩ B| / |A ∪ B| và Dice = 2|A ∩ B| / (|A| + |B|) trên mask nhị phân, tính cho từng ảnh rồi lấy trung bình, trung vị, độ lệch chuẩn.

```bash
python -m src.labels agree --a data/labels/polypdb-vn-v1/pass1 --b data/raw/polypdb/Vietnam/masks --out labels/polypdb-vn-v1/agreement_expert.csv
python -m src.labels agree --a data/labels/polypdb-vn-v1/pass1 --b data/labels/polypdb-vn-v1/pass2 --out labels/polypdb-vn-v1/agreement_self.csv
```

**Ngưỡng chấp nhận:**

| IoU trung bình | Đánh giá | Hành động |
|---|---|---|
| ≥ 0,80 | Tốt | Dùng tập nhãn |
| 0,70 – 0,80 | Chấp nhận được | Rà các ảnh IoU < 0,5, bổ sung quy tắc nếu thấy lỗi lặp lại |
| < 0,70 | Chưa đạt | Sửa hướng dẫn, gán lại các ảnh bất đồng |

Mọi ảnh có IoU < 0,5 được xem lại và phân loại nguyên nhân (biên mờ, bỏ sót polyp, nhầm nếp gấp, gộp dụng cụ…). Kết quả và thảo luận ghi trong `labels/polypdb-vn-v1/REPORT.md`.

## 7. Lịch sử phiên bản

| Phiên bản | Ngày | Thay đổi |
|---|---|---|
| 1.0 | 05/12/2026 | Bản đầu tiên |
| 1.1 | 05/12/2026 | Lần 1 dùng AI-Polygon (SAM2 cục bộ) + người duyệt; lần 2 vẽ tay; cập nhật lệnh cho labelme 7 |
