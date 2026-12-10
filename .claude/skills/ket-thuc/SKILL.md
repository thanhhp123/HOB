---
name: ket-thuc
description: Dọn dự án đã hoàn tất, xóa thư mục trong duAn cùng các plan, rồi mở phiên mới.
disable-model-invocation: true
---

# Kết thúc dự án

PY được định nghĩa trong CLAUDE.md.

1. Chạy `PY tools/cleanup_project.py` để xem những gì sẽ xóa và giữ lại. Công cụ từ chối nếu chưa xong cả 8 bước hoặc chưa có video trong `xuat/<tên>`. Khi đó báo editor và dừng. Chỉ thêm `--unfinished` khi editor nói rõ muốn bỏ dự án dở.
2. Nếu dự án có dùng Orca (có `duAn/<tên>/orca_stats.json`), chạy `PY tools/orca.py --dir duAn/<tên> stats` và `PY tools/orca.py --dir duAn/<tên> cleanup`. `cleanup` dừng và thả mọi worker còn giữ. Ghi bản tóm tắt `stats` ra file ngoài `duAn`, vì file thống kê sẽ bị xóa cùng dự án.
3. Hỏi bằng AskUserQuestion, nêu đúng đường dẫn và dung lượng vừa in: Xóa / Giữ lại. Việc xóa không hoàn tác được. Nếu có `stats`, hỏi thêm có đăng bản tóm tắt vào issue #3 trên GitHub không. Bản tóm tắt chỉ có số đếm, không có tên clip. Đồng ý thì `gh issue comment 3 --body-file <file>`.
4. Khi editor chọn Xóa, chạy `PY tools/cleanup_project.py --yes`. Nếu project của dự án đang mở, công cụ gỡ link proxy trong Resolve trước khi xóa. Nếu không, công cụ vẫn xóa, và proxy trong project đó hiện Offline, không ảnh hưởng file gốc. Không tự đổi project để gỡ link.
5. Báo kết quả và những gì còn lại: video trong `xuat/<tên>`, footage gốc, project Resolve.
6. Claude không tự mở phiên mới được. Kết thúc bằng dòng: "Gõ `/clear` để mở phiên mới, rồi `/edit` khi có dự án tiếp theo."
