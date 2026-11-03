# Bước 1: Import

Editor chỉ cần đưa đường dẫn thư mục video. Tên dự án lấy theo tên thư mục nếu editor không nói khác. Việc đưa đường dẫn được tính là đồng ý tạo project Resolve mới cho dự án. Không hỏi brief ở bước này.

1. `PY tools/state.py init <tên> --title "<tiêu đề>"`. Lệnh này tạo `duAn/<tên>/` cùng các thư mục con.
2. Đọc `project_manager.get_current` và `list`. Nếu đã có project trùng tên, hỏi editor trước. Nếu chưa có, gọi `save` để lưu project đang mở rồi `safe_project_create` với `name: <tên>`, `allow_non_mcp_name: true`. Fps khóa sau khi có media, nên project phải mới và trống.
3. `safe_set_project_settings` với `restore: false`: `timelineResolutionWidth` 1920, `timelineResolutionHeight` 1080, `timelineFrameRate` 30. Đọc lại bằng `project_manager.snapshot` với `include: ["project"]`.
4. Chạy nền: `PY tools/ingest.py <thư mục> --project <tên>`. Mặc định 30 fps, mỗi đợt khoảng 5GB, proxy 1/8. Công cụ tự dừng nếu sai project, sai fps, hoặc ổ đĩa còn dưới 5GB. Đừng đọc log liên tục. Hệ thống báo khi chạy xong.
5. Nếu lần chạy bị ngắt, chạy lại đúng lệnh đó. Công cụ tiếp tục từ chỗ dừng và thử lại clip lỗi.
6. Báo clip có vẻ là log trong `footage.json` (trường `color_transfer` như `arib-std-b67`, hoặc tên có S-Log, V-Log, D-Log) để dùng ở bước 6.

Xong khi: `ingest.py` chạy hết các đợt. Đánh dấu `PY tools/state.py success 1 "<số clip>, <tổng GB>"` rồi sang ngay bước 2.
