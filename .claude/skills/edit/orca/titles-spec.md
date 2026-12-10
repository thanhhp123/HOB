Soát chữ trên các frame đã render của video: chính tả, đọc rõ không, và vị trí so với vùng an toàn.

## Đầu vào
- Danh sách chữ: {titles} ({count} mục). Mục thứ i (đếm từ 1) có `text` là chữ mong đợi.
- Thư mục frame: {frames}. Frame `title_<i>.png` là frame đã render có chữ của mục thứ i. Có: {files}

## Cách xem
1. Với mỗi frame `title_<i>`, đọc chữ trên frame, chép lại đúng từng ký tự kể cả dấu tiếng Việt vào `seen`.
2. Soát chính tả của chữ trên frame (dấu, lỗi gõ, viết hoa). `spelling` là `error` nếu có lỗi, `unsure` nếu không chắc.
3. `legible`: chữ có đọc rõ trên nền không (độ tương phản, cỡ chữ).
4. `bbox`: khung chữ nhật bao toàn bộ chữ, tính bằng pixel của frame, gốc ở góc trên bên trái: `[x0, y0, x1, y1]`. Ước lượng sát chữ.

## Kết quả
Ghi đúng một file: `{out}`. Không sửa file nào khác. Nội dung là JSON array, mỗi frame `title_<i>` đúng một phần tử:

```json
{{"title": 1, "frame": "title_1.png", "expected": "<chép đúng text của mục 1 trong titles.json>",
  "seen": "<chữ đọc được trên frame>", "spelling": "ok|error|unsure", "legible": "yes|no|unsure",
  "bbox": [760, 880, 1160, 960], "note": "<bắt buộc khi spelling khác ok hoặc legible khác yes>"}}
```

## Xong khi
File `{out}` là JSON hợp lệ, đủ mọi frame `title_<i>` có trong thư mục. Tự kiểm bằng lệnh sau, phải in `OK`:
`{check}`
Báo lại trong 5 dòng: số chữ đã soát, các lỗi chính tả và chữ khó đọc.
