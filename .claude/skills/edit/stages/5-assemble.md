# Bước 5: Dựng và sound design

## Plan
Plan nêu: thứ tự cảnh và lý do từng đoạn, kế hoạch SFX, transition, tốc độ và fade ở từng vị trí, tên timeline sẽ tạo.

## Claude đề xuất: dựng hình
1. Import `music.wav`. Lấy `clip_id` của nhạc và ghi vào `duAn/<tên>/shots.json` theo định dạng trong `tools/cutlist.py`. Timeline 30 fps nhưng footage có thể khác, nên mỗi cảnh phải có `source_seconds` và `source_fps`, là `duration` và `fps` trong `footage.json`. Dự án không có nhạc thì bỏ khóa `music`.
2. Xếp cảnh từ `selects.json`. Cảnh năng lượng cao đặt vào đoạn nhạc `loud`. Mỗi đoạn trong `selects.json` có `shot_size` và `angle` do Orca log. Xen kẽ cỡ cảnh (wide, medium, close, detail) và tránh hai cảnh liền nhau cùng cỡ, nhất là cùng cả cỡ lẫn góc, vì dễ thành jump cut. Tránh hai cảnh liền nhau cùng nội dung. Ghi lý do cho từng đoạn.
3. `PY tools/cutlist.py duAn/<tên>/shots.json --cuts duAn/<tên>/audio/cuts.json --out duAn/<tên>/clip_infos.json --selects duAn/<tên>/selects.json`. Không có nhạc thì thay `--cuts ...` bằng `--fps 30`. Dòng `cuts moved by a frame` nghĩa là fps của clip không đạt đúng độ dài đó, công cụ đã dời cut 1 frame để không hở. Dòng `WARNING cảnh i và i+1 cùng cỡ` (đánh số từ 1, theo thứ tự trong shots.json) thì đổi thứ tự hoặc nêu lý do giữ trong plan. Đoạn do `footage-scout` chọn không có cỡ cảnh nên không kiểm được.
4. Tạo timeline `<tên>_assemble_v1`, gọi `append_to_timeline` với `clip_infos` trong file.
5. Kiểm tra `timeline.detect_gaps_overlaps` phải không có khoảng trống, và `end_frame - start_frame` của `timeline.get_current` phải bằng `total_frames` trong file. Lệnh gap không báo khi cảnh cuối hụt frame.

## Sound design
1. Dựa trên `library/sfx`, lập `duAn/<tên>/audio/sfx_plan.json`: thời điểm, file, mức gain, lý do.
2. Bake từng âm: `PY tools/prep_audio.py <sfx> duAn/<tên>/audio/sfx_<n>.wav --gain -12 --fade-out 0.1`.
3. Tạo track bằng `add_track` với `audio_type: "stereo"`. Đặt bằng `append_to_timeline`, `media_type: 2`, `track_index` từ 2.
4. Nếu dùng tiếng gốc của clip, nêu rõ với editor vì `clip_infos` mặc định chỉ lấy hình.

## Tốc độ, transition, fade, normalize (đã kiểm chứng trên 21.1.1.10)
Làm sau khi V1 đã đủ cảnh và qua kiểm tra gap. Ghi từng thao tác vào plan.
- Transition: `timeline_item.add_transition` với `track_type: "video"`, `track_index: 1`, `item_index: <cảnh trước điểm cắt>`, `options: {"type": "Cross Dissolve", "category": "simple", "position": "end", "alignment": "center", "duration": <frame>}`. Transition nằm giữa điểm cắt, clip không dời, nhưng cần đủ handle ở cả hai cảnh.
- Sau khi thêm, transition chiếm một `item_index` trên track. Đọc lại `get_items` trước mọi lệnh dùng `item_index` tiếp theo, hoặc thêm transition từ cuối timeline về đầu.
- Tốc độ: `timeline_item.set_speed` với `options: {"Percentage": 50, "RippleTimeline": false}`. Clip giữ nguyên độ dài trên timeline và lấy ít source hơn, nên timeline không đổi. Đọc lại bằng `get_speed`.
- Fade: `timeline_item.set_fades` với `options: {"FadeIn": <frame>, "FadeOut": <frame>}`, đọc lại bằng `get_fades`. Chỉ fade ở đầu cảnh đầu và cuối cảnh cuối. Fade-out trên cảnh có transition ở cùng điểm cắt làm hình tối dần rồi sáng bật lại ở điểm cắt (đo được độ sáng nhảy từ 55 lên 107).
- Normalize tiếng: `timeline.normalize_audio_level` với `item_ids` của item audio, `options: {"normalizationMode": "Sample Peak Program", "targetLevel": <dB>, "setLevelMode": "NORMALIZE_AUDIO_SET_LEVEL_INDEPENDENT"}`. Viết tắt `INDEPENDENT` bị từ chối. `get_normalize_audio_modes` liệt kê các chế độ, có `EBU R128` và `YouTube`. Không đọc lại được mức đã đặt, phải đo trên file render: peak AAC ra cao hơn target khoảng 0,6 dB.
- Volume và Pan qua API vẫn bị bỏ qua. Gain cố định cho SFX vẫn bake bằng `prep_audio.py`.

## Tôi tự làm
Editor dựng xong trong Resolve. Claude đọc timeline và ghi tên timeline vào state.

Xong khi: editor xem hết và chốt timeline. Ghi tên timeline bằng `state.py note`.
