Xem các frame QC của bản render cuối và báo lỗi hình thấy được.

## Đầu vào
- Thư mục frame QC: {frames} ({count} file): {files}. Tên file có thời điểm trong video, ví dụ `qc_02_12.50s.jpg`.
- Brief của dự án: {brief}
- Danh sách chữ (có thể không có): {titles}

## Cách xem
Với mỗi frame, tìm các lỗi sau, mỗi lỗi một mã trong `issues`:
- `black`: frame đen hoặc gần đen ngoài chủ ý. `flash`: frame trắng hoặc lóa bất thường.
- `letterbox`: viền đen hoặc khoảng trống ở cạnh khung. `framing`: chủ thể bị cắt mất, khung lệch.
- `soft`: nhòe, mất nét rõ rệt. `artifact`: vỡ hình, nhiễu khối, sọc.
- `text_cut`: chữ bị cắt ở mép khung. `text_spelling`: chữ sai chính tả so với danh sách chữ.
- `color_shift`: màu lệch hẳn (ám xanh, ám hồng, bệt) so với các frame khác. `other`: lỗi khác, nói rõ trong `note`.
Bạn chỉ thấy khung hình rời: không kết luận về chuyển động, âm thanh hay nhịp dựng.

## Kết quả
Ghi đúng một file: `{out}`. Không sửa file nào khác. Nội dung là JSON array, mỗi frame đúng một phần tử:

```json
{{"frame": "<tên file>", "ok": true, "issues": [], "note": "<bắt buộc khi có issues: thấy gì, ở đâu trên frame>"}}
```
`ok` là `true` khi `issues` rỗng, `false` khi có ít nhất một lỗi.

## Xong khi
File `{out}` là JSON hợp lệ, đủ {count} frame. Tự kiểm bằng lệnh sau, phải in `OK`:
`{check}`
Báo lại trong 5 dòng: số frame đã xem, các frame có lỗi.
