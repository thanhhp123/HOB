# Saturn: quy trình edit video với DaVinci Resolve

Người dùng là editor, viết tiếng Việt. Luôn trả lời bằng tiếng Việt.
Lệnh chính là `/edit`. Luồng 8 bước nằm trong `.claude/skills/edit/`. Hết dự án thì editor gõ `/ket-thuc`.

## Môi trường
- Python: `C:\Users\drawt\AppData\Local\davinci-resolve-mcp\venv\Scripts\python.exe` (gọi là PY bên dưới). Có librosa, numpy.
- Công cụ trong `tools/`. Chạy từ thư mục gốc của repo: `PY tools/<tên>.py`.
- Resolve Studio 21.1.1.10. `set_speed`, `set_fades`, `add_transition`, `normalize_audio_level` đã dùng được và đã kiểm chứng trên file render, xem bước 5.
- Token mỗi lượt được hook ghi vào `duAn/<tên>/tokens.json`. Xem bằng `PY tools/tokens.py report`.
- Dữ liệu dự án: `duAn/<tên>/`, bị xóa khi `/ket-thuc`. Video cuối: `xuat/<tên>/`, luôn giữ lại. Thư viện dùng chung: `library/music`, `library/sfx`, `library/looks`, `library/color-styles` (kiểu màu học từ video, tạo bằng `tools/learn_color.py`, `tools/build_look.py` (LUT) và `node tools/build_nodes.mjs` (cây node có tên), chọn ở bước 6). Split Tone và Color Slice chọn theo từng cảnh từ `tools/vectorscope.py`.
- Timeline mọi dự án: 1920x1080, 30 fps.
- Orca 1.4: worker `antigravity`, model `gemini-4-neon-high`. Giao việc, chờ, review, gửi phản biện, gộp bằng `PY tools/orca.py --dir duAn/<tên> [--kind log|brief|frames|titles|qc] <lệnh>`. Máy kiểm: `tools/review_log.py` (log cảnh), `tools/review_orca.py` (các loại còn lại). `start` dừng khi hạn mức từ 80%, chỉ thêm `--force` khi editor đồng ý. Cuối dự án chạy `stats` và `cleanup`. Mẫu spec ở `.claude/skills/edit/orca/`. Orca làm, Claude review, sửa tối đa 2 vòng.

## Nguyên tắc
- Quyết định sáng tạo thuộc về editor. Claude đề xuất, editor chốt.
- Claude không nghe được nhạc và chỉ thấy khung hình rời. Không khẳng định cảm xúc của nhạc, chỉ nêu số đo.
- Không sửa thứ tự và độ dài cảnh của timeline đã chốt. Mỗi lần dựng lại tạo timeline mới hậu tố `_v2`, `_v3`. Màu (bước 6) áp trên timeline đã chốt, chữ (bước 7) đặt trên bản sao `_titled`.
- Làm các bước đúng thứ tự. Từ bước 3, phải có plan được duyệt mới ghi vào Resolve, xong mới đánh dấu success.
- Không đổi project Resolve khi chưa lưu. Không gọi `load`/`close` project nếu người dùng chưa đồng ý. Đưa thư mục video ở bước 1 được tính là đồng ý tạo project mới.
- Ghi quyết định ngay vào `state.json` bằng `tools/state.py`, không giữ trong hội thoại.
- Thử lệnh mới trên project `TestMCP` trước, không thử trên project thật.

## Bẫy đã kiểm chứng trên máy này
Kiểm tra lại toàn bộ trên 21.1.1.10, các bẫy dưới vẫn còn.
- `safe_set_project_settings` tự khôi phục giá trị cũ. Luôn truyền `restore: false`, rồi đọc lại. Project mới mặc định 3840x2160, phải đặt về 1920x1080.
- Nhiều lệnh của MCP tự tạo bản `*_archived_vNN` của timeline và chuyển thư mục hiện tại của Media Pool sang `Archive`. Timeline tạo sau đó nằm trong `Archive`.
- Trên 21.1, transition chiếm một `item_index` trên track. Đọc lại `get_items` sau khi thêm transition.
- `render.start` không có `job_ids` render lại mọi job trong hàng và ghi đè file cũ.
- `end_frame` của `append_to_timeline` không tính frame cuối: `end = start + độ dài`. Clip khác fps chiếm `floor(số frame nguồn * fps timeline / fps clip)` frame trên timeline, nên có độ dài không đạt được. Dùng `tools/cutlist.py`, không tính tay.
- `media_type: 1` là chỉ hình, `2` là chỉ tiếng.
- `insert_fusion_title` không dùng trực tiếp trên timeline đã dựng: khóa V1 thì thất bại, không khóa thì title rơi vào V1 và đẩy clip mà vẫn báo thành công. Tạo title trong timeline riêng rồi `append_to_timeline` lên V2, xem bước 7.
- `MarkIn`, `MarkOut` khi render là frame tuyệt đối (timeline bắt đầu ở 108000). Truyền frame tương đối thì job còn 1 frame mà vẫn báo thành công.
- `export_frame_as_still` xuất frame tại playhead, và lấy từ proxy nếu proxy đang bật.
- `edit_engine.plan_beat_cuts` từng treo 30 phút. Không gọi. Dùng `tools/analyze_music.py`.
- API không có lệnh tạo proxy. `tools/ingest.py` tạo bằng ffmpeg rồi link theo từng đợt. Đừng gọi `link_proxy_checked`, vì trả về rất dài.
- `LinkProxyMedia` từ chối proxy khác timecode bắt đầu, kể cả chỉ khác dấu drop-frame `;`. Lấy `Start TC` từ Resolve, không lấy từ ffprobe.
- Proxy 1/8 quá nhỏ (4K còn 480x270). Không dùng để đánh giá cảnh. `scan_footage.py` quét file gốc.
- `safe_project_create` chặn tên thường nếu không có `allow_non_mcp_name: true`.
- Volume và Pan qua API bị Resolve bỏ qua. Bake gain và fade bằng `tools/prep_audio.py`.
- `safe_apply_drx` thay toàn bộ node graph và cần `confirm_token`. Tạo version trước khi áp. Luôn truyền `track_type`, `track_index`, `item_index`.
- `safe_copy_grade` báo thành công nhưng không chép gì, item đích vẫn chỉ có 1 node trống. Thay bằng `safe_apply_drx` cho từng item. Áp drx xóa slope node 5, nên phải đặt lại bằng `safe_set_cdl` sau đó.
- `safe_apply_drx` bỏ qua cờ tắt node trong drx: mọi node đều chạy (đổi cờ, frame vẫn trùng md5). Sau khi áp, tắt từng node mà `build_nodes.mjs` in ở dòng cuối bằng `graph set_node_enabled` với `enabled: false, source: "item"`. Lệnh này có tác dụng nhưng tự archive timeline. API không đọc được trạng thái bật/tắt, nên kiểm tra bằng frame.
- Lệnh báo thành công chưa chứng minh kết quả. Màu, title và render phải kiểm tra bằng khung hình đã render.
- `media_analysis` mặc định ghi marker và metadata vào Resolve. Bước chọn cảnh dùng `tools/scan_footage.py`.
- Worker Orca chạy với thư mục làm việc `C:\Users\drawt`, không phải repo. Spec chỉ dùng đường dẫn tuyệt đối.
- `orca.cmd` từ chối gửi nội dung tin nhắn. `tools/orca.py` gọi thẳng `orca.exe` trong `AppData\Local\Programs\orca\resources\bin`.
- Claude trong VSCode không tự nhận tin của worker. Chạy `orca.py wait` ở chế độ nền, harness báo khi worker gửi `worker_done`. Không chờ bằng vòng lặp.
