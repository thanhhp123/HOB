# Bước 3: Rough cut và chọn cảnh

Khuyến nghị: Claude lọc và xếp hạng, editor quyết định. Claude loại tốt cảnh lỗi kỹ thuật, nhưng chỉ xem khung hình rời nên không đánh giá chắc chuyển động, nhịp diễn và cảm xúc.

## Plan
Nếu `brief.md` chưa có, hỏi editor trước: loại video, độ dài, nền tảng, nội dung chính. Plan nêu: tiêu chí chọn cảnh, số cảnh mục tiêu, cách chấm điểm, thời gian quét ước tính, timeline sẽ tạo.

## Claude đề xuất
1. Chạy nền: `PY tools/scan_footage.py <thư mục footage> --out duAn/<tên>/scan`. Quét trên file gốc vì proxy 1/8 quá nhỏ để đánh giá bố cục và độ nét, nên bước này chậm hơn với 4K.
2. Chia `scan.json` thành các nhóm tối đa 25 clip. Mỗi nhóm giao một subagent `footage-scout`, chạy lần lượt. Nêu rõ `brief.md`, `scan.json`, danh sách clip và file kết quả `scan/selects_<n>.json`.
3. Gộp thành `duAn/<tên>/selects.json`, xếp theo điểm, lấy `clip_id` từ `footage.json` theo `name`:
   `{clip_id, name, in_seconds, out_seconds, score, tag, reason}`.
4. Tô màu trong Media Pool bằng `media_pool_item.set_clip_color`: `Green` cho điểm 8 trở lên, `Yellow` cho điểm 5 đến 7. Không xóa clip nào.
5. Ghi `duAn/<tên>/selects_shots.json` theo định dạng trong `tools/cutlist.py`, với `source_seconds` và `source_fps` là `duration` và `fps` của clip trong `footage.json`. Chạy `PY tools/cutlist.py duAn/<tên>/selects_shots.json --fps 30 --out duAn/<tên>/selects_infos.json`. Chưa có nhịp nhạc ở bước này nên không truyền `--cuts`. Tạo timeline `<tên>_selects_v1` bằng `media_pool.create_timeline_from_clips` với `clip_infos` trong file.
6. Editor xem timeline, bỏ hoặc thêm cảnh. Đọc lại bằng `timeline.source_range_report` và cập nhật `selects.json`.

## Tôi tự làm
Editor tạo timeline selects trong Resolve. Claude đọc bằng `timeline.probe_timeline_structure` và ghi `selects.json`.

Xong khi: editor chốt `selects.json`.
