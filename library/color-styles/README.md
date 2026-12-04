# Kiểu màu

Mỗi thư mục là một kiểu màu học từ một video hướng dẫn, dùng ở bước 6 của `/edit`.

```
<tên>/
  style.md        đọc trước: các tầng của video, cây node, bảng biến thể, phần chưa kiểm chứng
  params.json     số của video và biến thể, nguồn cho cả LUT lẫn cây node
  nodes*.drx      cây node có tên, mỗi biến thể một file (S-Log3)
  look*.cube      LUT, mỗi biến thể một file (đầu vào Rec.709)
  frames/         frame dùng tạo ảnh thử
  preview/        ảnh trước/sau của từng biến thể, tạo từ LUT
  source/         transcript, chương, khung hình của video
```

## Thêm kiểu mới
1. `PY tools/learn_color.py <url|file> <tên>`. Lấy phụ đề, chương và khung hình vào `<tên>/source/`. Video không có phụ đề thì đặt file `.srt` cạnh video rồi chạy với đường dẫn file. Không vượt bot check của YouTube.
2. Claude đọc `transcript.txt` và `sheets/`, ghi số của từng bước vào `params.json`. Các khối:
   - `rgb_mixer`, `toning`, `lum_vs_sat`, `soft_clip`
   - `rgb_mixer.saturation`: mixer "De-Sat" s/s/s có Preserve Luminance. Vào Saturation node 8 (s × 50).
   - `chromatic_adaptation`: `source_k`, `source_tint`, `target_k`, `target_tint`. Cây không có node CA, `build_look.py` in hệ số nhân vào slope node 5.
   - `toning.split_tone: true`: Log wheel là một phần của look (loại phim), node 10 lấy `shadow`/`highlight` khi không có `--tone`.
   - `lum_vs_sat.curve`: điểm `[Input Lum, Saturation]` đọc trên panel (DI, 1 = không đổi). Node 13 dùng đúng các điểm này, LUT vẫn dùng ngưỡng.
   - `variants`: mỗi biến thể chỉ ghi phần khác với bản gốc. Biến thể tắt một tầng bằng `"enabled": false`.
3. `PY tools/build_look.py library/color-styles/<tên> --preview library/color-styles/<tên>/frames/*.png` sinh `look*.cube` và ảnh thử. Xem ảnh thử của từng biến thể trên cảnh sáng, cảnh tối và cảnh nhiều màu.
4. `node tools/build_nodes.mjs library/color-styles/<tên> [--variant v] --input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA` sinh `nodes*.drx`.
5. Viết `style.md` theo mẫu `cinematic-4-level/style.md`. Ghi rõ mục "Chưa kiểm chứng".
6. Thử cây trên project `TestMCP`, render frame, so với ảnh thử. Phần nào đúng thì chuyển sang mục "Đã kiểm chứng".

Ngưỡng trong `params.json` là theo mô hình của `build_look.py`: ảnh đã về Rec.709, mid gray ở u≈0.31, trắng ở 0.51. Đó không phải số scene-referred của video. Số wheel thì giữ nguyên như video.
