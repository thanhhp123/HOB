# Bước 2: Proxy

Proxy đã được `tools/ingest.py` tạo và link cùng lúc với import, theo từng đợt khoảng 5GB. Bước này chỉ kiểm tra kết quả. API của Resolve không có lệnh tạo proxy, nên ffmpeg tạo file bằng 1/8 độ phân giải gốc (1920x1080 thành 240x134, 4K thành 480x270) rồi link vào Resolve.

1. Đọc `duAn/<tên>/footage.json`. Đếm clip `status: ok` và `bad`.
2. Với clip `bad`:
   - Định dạng ffmpeg không đọc được (BRAW, R3D): nhờ editor chọn clip trong Resolve, chuột phải, Generate Proxy Media, với Proxy media resolution là 1/8. Proxy này Resolve tự link.
   - Lỗi khác: báo lỗi trong trường `error`. Sau khi editor xử lý, chạy lại `ingest.py`. Clip đã xong được giữ nguyên.
3. Đọc lại `perfProxyMediaMode` phải là `1`. Đã kiểm chứng: khi proxy đang bật, render vẫn lấy từ file gốc nếu file gốc online.

Xong khi: mọi clip có proxy, hoặc editor đồng ý bỏ qua những clip còn lại. Sau đó báo tổng kết và chuyển sang lập plan bước 3.
