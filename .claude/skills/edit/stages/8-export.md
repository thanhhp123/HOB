# Bước 8: Export

## Plan
Plan nêu: timeline cuối, nền tảng, tên file, Mark In/Out, kết quả kiểm tra trước khi render ở bước 2 và 3 bên dưới. Không render khi chưa duyệt.

## Các bước
1. Chọn timeline bằng `timeline.set_current`. Đọc `start_frame` và `end_frame` bằng `timeline.get_current`.
2. Chạy `project_manager.lint` và `timeline.detect_gaps_overlaps`.
3. Kiểm tra mọi `path` trong `footage.json` vẫn tồn tại trên ổ đĩa. Chưa kiểm chứng Resolve render ra gì khi file gốc mất, nên thiếu file nào thì dừng và báo editor.
4. Tạo thư mục đích `xuat/<tên>` nếu chưa có. Video cuối nằm ngoài `duAn` để `/ket-thuc` không xóa mất.
5. Đọc `render.list_jobs`. Job cũ không thuộc bản xuất này thì bỏ ra khỏi lần render bằng `job_ids` ở bước 7, không xóa.
6. `render.prepare_delivery_job` với `target: "youtube"`, `target_dir: <đường dẫn tuyệt đối tới xuat/<tên>>`, `custom_name`, `require_temp_target: false`, kèm `settings`:
   `SelectAllFrames: false`, `MarkIn: <khung đầu>`, `MarkOut: <khung cuối>`, `FormatWidth: 1920`, `FormatHeight: 1080`.
   - `MarkIn` và `MarkOut` là frame tuyệt đối, không phải tương đối. Timeline bắt đầu ở 108000 và dài 240 frame thì `MarkIn: 108000`, `MarkOut: 108239`. Truyền `0` và `239` thì job chỉ còn 1 frame mà vẫn báo thành công.
   - `MarkOut` là `start_frame + độ dài - 1`, với độ dài theo hình, không theo title hay nhạc thừa.
   - Video dọc cho TikTok: dùng `target: "tiktok"` và `FormatWidth: 1080`, `FormatHeight: 1920`, sau khi editor chốt cách reframe.
7. `render.start` với `job_ids: [<job vừa tạo>]`, rồi đọc `get_job_status` cách vài chục giây. Giá trị trả về của `start` không đủ tin cậy. Thiếu `job_ids` hoặc truyền danh sách rỗng thì Resolve render lại mọi job trong hàng và ghi đè file cũ.
8. `render.verify_output` với `job_id`, `expected_frames: <độ dài>`. Phải có `verified: true`, nhất là đúng số frame.
9. `PY tools/qc_render.py <file> --width 1920 --height 1080 --fps 30 --seconds <độ dài> --frames-dir duAn/<tên>/qc`. Video cố ý không có tiếng thì thêm `--no-audio`, và nêu rõ trong plan.
10. Soát frame QC bằng Orca. Mọi lệnh là `PY tools/orca.py --dir duAn/<tên> --kind qc ...`: `prepare` (đọc `qc/`, thêm `titles.json` nếu có), `start`, `wait` chạy nền, `review 1`, `accept 1`. Worker ghi `orca/qc_check.json`, mỗi frame một dòng lỗi thấy được (đen, chớp, viền đen, bố cục, mờ, vỡ hình, chữ bị cắt, sai chính tả, lệch màu). Claude mở những frame bị báo và mọi frame có dòng `WARNING black`. Orca không chạy được thì `fallback 1` và Claude xem từng frame. Mục tiêu loudness cho web khoảng -14 LUFS, chênh nhiều thì báo editor.

Xong khi: `verify_output` đạt, `qc_render.py` báo PASS, frame QC đúng, editor duyệt. Báo đường dẫn file cuối và nhắc `/ket-thuc`.
