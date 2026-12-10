# Bước 7: Typography

## Plan
Plan nêu: nội dung chữ, vị trí theo thời gian, 2 phong cách về font và màu để editor chọn. Dùng font đã cài trên máy.

## Claude đề xuất
Theo phong cách đã duyệt, ghi `duAn/<tên>/titles.json`: `text`, `timecode`, `font`, `style`, `size`, `color`.

## Chèn title (đã kiểm chứng trên 21.0.0.47 và 21.1.1.10)
Không chèn trực tiếp vào timeline đã dựng. Khóa V1 thì `insert_fusion_title` thất bại. Không khóa thì title rơi vào V1, tách clip tại playhead và đẩy phần sau, mà lệnh vẫn báo thành công. Title được tạo trong một timeline riêng rồi đặt lên V2.

1. `timeline.duplicate` timeline đã chốt, tên `<timeline>_titled`, với `make_current: false`. Timeline đã chốt giữ nguyên.
2. `media_pool.create_timeline` tên `<tên>_title_nest`, `timeline.set_current`, rồi `timeline.insert_fusion_title` với `name: "Text+"`. Mỗi title một nest, hậu tố `_1`, `_2`.
3. Lấy `timeline_item_id` bằng `clip_where` với `name_contains: "Text"`.
4. `timeline.set_title_text`. Trên 21.1.1.10 mọi cách `SetProperty` đều thất bại và lệnh tự chuyển sang `fusion_comp` (`Template.StyledText`), báo thành công. Nếu lệnh báo không ghi được, dùng `fusion_comp.set_text_plus` với `tool_name: "Template"`. Tiếng Việt có dấu hiển thị đúng.
5. `fusion_comp.safe_set_inputs` với `tool_name: "Template"`: `Font`, `Style`, `Size`, `Red1`, `Green1`, `Blue1`.
6. Lấy `clip_id` của nest trong Media Pool. Nest có thể nằm trong thư mục `Archive` vì MCP tự lưu bản archive và đổi thư mục hiện tại của Media Pool sang đó. `timeline.set_current` về `<timeline>_titled`. Thêm V2 bằng `add_track` nếu chưa có.
7. `media_pool.append_to_timeline` với `clip_id` của nest, `start_frame: 0`, `end_frame: <độ dài theo frame>`, `record_frame: <vị trí tương đối>`, `track_index: 2`, `media_type: 1`. Nest dài 150 frame nên `end_frame` tối đa 150.
8. Kiểm tra V1 không đổi (số clip, độ dài timeline, không có khoảng trống). Render một frame giữa mỗi title, lưu thành `duAn/<tên>/titles/frames/title_<i>.png`, với `i` là thứ tự của title trong `titles.json`, đếm từ 1.
9. Soát chữ bằng Orca. Mọi lệnh là `PY tools/orca.py --dir duAn/<tên> --kind titles ...`: `prepare`, `start`, `wait` chạy nền, `review 1`, `accept 1`. Worker đọc lại chữ trên frame, soát chính tả, độ rõ và khung chữ, ghi `orca/titles_check.json`. Máy kiểm so chữ đọc được với `titles.json` và báo chữ ra ngoài vùng an toàn 5%. Claude mở những frame bị báo để xác nhận, rồi báo editor. Orca không chạy được thì `fallback 1` và Claude tự soát.

## Giới hạn
- Title dài tối đa 5 giây vì nest dài 5 giây. Cần dài hơn thì nhờ editor kéo trong timeline nest.
- `Size` 0.13 đã làm chữ tràn khung ở 1920x1080. Bắt đầu từ cỡ nhỏ hơn và kiểm tra trên frame đã render.
- Title vượt quá cuối cảnh cuối sẽ kéo dài timeline. Bước 8 phải đặt Mark In/Out.
- Animation phức tạp nên làm trong Fusion.

## Tôi tự làm
Editor tự làm. Claude ghi `titles.json` theo chữ editor đã đặt, rồi soát như bước 8 và 9 ở trên.

Xong khi: editor duyệt frame có chữ.
