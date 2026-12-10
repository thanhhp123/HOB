Soát frame xuất từ DaVinci Resolve trước khi đo màu: mỗi frame phải là đúng clip mà tên file nói.

## Đầu vào
- Thư mục frame: {frames} ({count} file): {files}
- Số đo và contact sheet: {scan}
- Log cảnh (mô tả từng clip, có thể không có): {log}

## Cách xem
1. Tên frame là tên clip, ví dụ `DJI_0014.png` hoặc `DJI_0014.MP4.png` ứng với clip `DJI_0014`. Tìm mục có `name` đó trong scan.json và mở ảnh `sheet` của nó.
2. Mở frame. So chủ thể, địa điểm, bố cục, ánh sáng với các ô trên contact sheet và với `description` trong log nếu có.
3. Frame có thể lấy từ proxy nên kém nét hơn contact sheet. Kém nét không phải lý do để nói sai clip.
4. Màu khác contact sheet là bình thường, vì frame có thể đã qua grade hoặc là footage log. Chỉ xét nội dung.

## Kết quả
Ghi đúng một file: `{out}`. Không sửa file nào khác. Nội dung là JSON array, mỗi frame đúng một phần tử:

```json
{{"frame": "<tên file frame>", "clip": "<tên clip suy từ tên file>", "match": "yes|no|unsure",
  "seen": "<một câu tiếng Việt: frame cho thấy gì>", "note": "<bắt buộc khi match là no hoặc unsure: vì sao>"}}
```

## Xong khi
File `{out}` là JSON hợp lệ, đủ {count} frame. Tự kiểm bằng lệnh sau, phải in `OK`:
`{check}`
Báo lại trong 5 dòng: số frame đã xem, các frame sai clip hoặc chưa chắc.
