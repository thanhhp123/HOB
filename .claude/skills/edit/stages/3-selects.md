# Bước 3: Rough cut và chọn cảnh

Khuyến nghị: Claude lọc và xếp hạng, editor quyết định. Claude loại tốt cảnh lỗi kỹ thuật, nhưng chỉ xem khung hình rời nên không đánh giá chắc chuyển động, nhịp diễn và cảm xúc.

## Plan
Nếu `brief.md` chưa có, hỏi editor trước: loại video, độ dài, nền tảng, nội dung chính. Editor chưa rõ nội dung thì làm mục "Nháp brief bằng Orca" bên dưới trước, để hỏi bằng câu cụ thể. Plan nêu: tiêu chí chọn cảnh, số cảnh mục tiêu, cách chấm điểm, thời gian quét ước tính, số nhóm giao Orca, timeline sẽ tạo.

## Nháp brief bằng Orca (khi editor chưa rõ nội dung)
Cần `scan.json` trước, nên chạy bước 1 dưới đây trước. Mọi lệnh là `PY tools/orca.py --dir duAn/<tên> --kind brief ...`:
1. Ghi những gì editor đã nói vào một file, rồi `prepare --notes <file>`. Lệnh lấy rải đều tối đa 40 clip (`--sample`), viết spec từ `.claude/skills/edit/orca/brief-spec.md`.
2. `start`, `wait` chạy nền, `review 1`, phản biện như log cảnh, rồi `accept 1`. Kết quả ở `orca/brief_draft.json`: tóm tắt, chủ thể, địa điểm, 2 đến 3 hướng kể, clip nổi bật, clip lỗi, câu hỏi cho editor.
3. Claude hỏi editor bằng các câu hỏi và hướng kể trong bản nháp, rồi viết `brief.md` theo câu trả lời. Bản nháp chỉ là gợi ý, không thay câu trả lời của editor.

## Claude đề xuất
1. Chạy nền: `PY tools/scan_footage.py <thư mục footage> --out duAn/<tên>/scan`. Quét trên file gốc vì proxy 1/8 quá nhỏ để đánh giá bố cục và độ nét, nên bước này chậm hơn với 4K.
2. **Log cảnh bằng Orca** (Antigravity, `gemini-4-neon-high`). Orca làm, Claude review và phản biện, tối đa 2 vòng sửa. Mọi lệnh dưới là `PY tools/orca.py ...`:
   1. `prepare`: chia clip thành nhóm tối đa 25, viết spec `scan/orca/spec_<n>.md` từ `.claude/skills/edit/orca/log-spec.md`.
   2. `start`: khởi động tối đa 3 worker song song. Còn nhóm chờ thì `start` lại khi có nhóm xong. Lệnh đọc hạn mức Antigravity trước (xem bằng `quota`). Từ 80% trở lên thì nó dừng: hỏi editor chạy tiếp bằng `start --force` hay dùng dự phòng. Không tự thêm `--force`.
   3. `wait` chạy nền (`run_in_background`), mỗi lần chờ một báo cáo. Không gọi `wait` lặp để dò.
   4. Nhóm báo xong thì `review <n>`. Lệnh in lỗi máy kiểm và tối đa 5 clip nên xem. Claude mở contact sheet của các clip đó (đọc ảnh nhỏ, không đọc cả nhóm), so với `description`, `shot_size`, điểm và `reason`.
   5. Có lỗi thì Claude viết phản biện cụ thể (clip, đoạn, sai gì, sửa thành gì) vào một file, rồi `send <n> <file> --tags <nhãn>` và quay lại `wait`. `--tags` là vài nhãn ngắn cho loại lỗi Claude bắt được mà máy kiểm không bắt, ví dụ `mo-ta,diem,co-canh,doan`, để `stats` cuối dự án đếm. Không có lỗi thì `accept <n>` (lệnh chạy lại máy kiểm, từ chối nếu chưa `OK`).
      Worker hỏi (`question`) hoặc báo vướng (`escalation`): viết câu trả lời vào file, `reply <n> <file>`, rồi `wait` tiếp.
   6. Sau vòng 2 mà vẫn sai, `send` từ chối. Claude tự sửa `scan/log_<n>.json`, chạy lại `review <n>` đến khi in `OK`, rồi `accept <n> --by claude` và báo editor những clip đã sửa.
   7. Hết nhóm thì `merge`: ghi `log.json` (log đầy đủ mọi clip, kể cả clip bị loại) và `selects.json` xếp theo điểm, `clip_id` lấy từ `footage.json`:
      `{clip_id, name, in_seconds, out_seconds, score, tag, reason, shot_size, angle}`.

   Khởi động lỗi: xem `orca orchestration worker-list`, rồi `retry <n>` và `start`.
   Dự phòng: Orca không chạy, hết hạn mức Antigravity, hoặc một nhóm khởi động lỗi 2 lần (`retry` từ chối) thì `fallback <n>` và giao nhóm đó cho subagent `footage-scout` theo dòng lệnh in ra, chạy lần lượt, kết quả `scan/selects_<n>.json`. Xong thì `accept <n> --by footage-scout`; `merge` gộp được cả nhóm này nhưng đoạn của nó không có `shot_size`, `angle`. Báo editor khi phải dùng dự phòng. Bẫy của Orca xem mục Orca trong CLAUDE.md.
3. Báo editor: số clip, số đoạn chọn, số vòng phản biện mỗi nhóm, nhóm nào Claude phải tự sửa.
4. Tô màu trong Media Pool bằng `media_pool_item.set_clip_color`: `Green` cho điểm 8 trở lên, `Yellow` cho điểm 5 đến 7. Không xóa clip nào.
5. Ghi `duAn/<tên>/selects_shots.json` theo định dạng trong `tools/cutlist.py`, với `source_seconds` và `source_fps` là `duration` và `fps` của clip trong `footage.json`. Chạy `PY tools/cutlist.py duAn/<tên>/selects_shots.json --fps 30 --out duAn/<tên>/selects_infos.json`. Chưa có nhịp nhạc ở bước này nên không truyền `--cuts`. Tạo timeline `<tên>_selects_v1` bằng `media_pool.create_timeline_from_clips` với `clip_infos` trong file.
6. Editor xem timeline, bỏ hoặc thêm cảnh. Đọc lại bằng `timeline.source_range_report` và cập nhật `selects.json`.

## Tôi tự làm
Editor tạo timeline selects trong Resolve. Claude đọc bằng `timeline.probe_timeline_structure` và ghi `selects.json`.

Xong khi: editor chốt `selects.json`.
