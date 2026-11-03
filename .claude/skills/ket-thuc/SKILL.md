---
name: ket-thuc
description: Dọn dự án đã hoàn tất, xóa thư mục trong duAn cùng các plan, rồi mở phiên mới.
disable-model-invocation: true
---

# Kết thúc dự án

PY được định nghĩa trong CLAUDE.md.

1. Chạy `PY tools/cleanup_project.py` để xem những gì sẽ xóa và giữ lại. Công cụ từ chối nếu chưa xong cả 8 bước hoặc chưa có video trong `xuat/<tên>`. Khi đó báo editor và dừng. Chỉ thêm `--unfinished` khi editor nói rõ muốn bỏ dự án dở.
2. Hỏi bằng AskUserQuestion, nêu đúng đường dẫn và dung lượng vừa in: Xóa / Giữ lại. Việc xóa không hoàn tác được.
3. Khi editor chọn Xóa, chạy `PY tools/cleanup_project.py --yes`. Nếu project của dự án đang mở, công cụ gỡ link proxy trong Resolve trước khi xóa. Nếu không, công cụ vẫn xóa, và proxy trong project đó hiện Offline, không ảnh hưởng file gốc. Không tự đổi project để gỡ link.
4. Báo kết quả và những gì còn lại: video trong `xuat/<tên>`, footage gốc, project Resolve.
5. Claude không tự mở phiên mới được. Kết thúc bằng dòng: "Gõ `/clear` để mở phiên mới, rồi `/edit` khi có dự án tiếp theo."
