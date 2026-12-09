# Phong cách video (`video-styles`)

Mỗi thư mục lưu toàn bộ DNA của một video tham chiếu (cấu trúc dựng, nhịp cắt, typography, màu sắc, âm thanh, góc quay) để áp dụng xuyên suốt các bước 3–8 của quy trình `/edit` trong Saturn.

```
<tên>/
  style.md     tài liệu phong cách chi tiết + hướng dẫn áp dụng vào DaVinci Resolve
  style.json   thông số máy đọc được (nhịp cắt, token chữ, màu, âm lượng)
  refs/
    frames/    khung hình màu đại diện + số đo vectorscope.json
    typo/      crop 1:1 từng cấp bậc chữ + endcard
    sheets/    contact sheet cấu trúc intro và chuyển ngày
```
