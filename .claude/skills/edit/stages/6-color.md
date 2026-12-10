# Bước 6: Màu

Làm theo bốn tầng của video KC ian, ghi trong `library/color-styles/cinematic-4-level/style.md`:
1. Ánh sáng
2. Thứ bậc màu
3. Toning
4. Nén màu

Sau đó là texture. Mỗi tầng chỉ làm khi tầng trước đã ổn. Editor dừng ở tầng nào cũng được, vì nhiều cảnh chỉ cần Level 1.

- **Claude:** đo, cân bằng từng clip, khớp các clip trong cùng cảnh với hero, sinh cây node và đề xuất số.
- **Editor:** mask, layer, qualifier, Hue vs Sat, nhập Color Slice, texture, và chốt mọi lựa chọn.

Claude chỉ nêu số đo, không khẳng định cảm giác của màu.

## Nguồn màu
- `library/color-styles/<kiểu>/`: kiểu học từ video hướng dẫn. Đọc `style.md` trước, nhất là bảng biến thể và mục "Chưa kiểm chứng". Thêm kiểu mới: `library/color-styles/README.md`.
- `library/looks/<tên>/`: tài liệu editor đưa, xử lý theo thứ tự:
  1. `.cube` hoặc `.drx`: áp trực tiếp.
  2. Ảnh mẫu: `match_to_reference`.
  3. Tài liệu chữ: Claude chuyển thành CDL khởi đầu và nói rõ đó là diễn giải.

Editor quay S-Log3, nên mặc định áp dạng cây node. LUT chỉ dùng cho footage đã là Rec.709 hoặc khi editor không chỉnh tiếp trên cây. Không đo trên frame log.

## Chọn hướng
Làm trước khi viết plan, chưa ghi gì vào Resolve.
1. Liệt kê `library/color-styles/*/style.md` và `library/looks/*`.
2. Mở ảnh thử có sẵn trong `library/color-styles/<kiểu>/preview/`. Nêu khác biệt bằng số đo của từng biến thể trên cảnh sáng, cảnh tối và cảnh nhiều màu.
3. Hỏi bằng AskUserQuestion, hai câu trong một lần:
   - **Hướng:** "Cinematic 4 level" (đề xuất), "Chỉ Level 1" (cân bằng và khớp clip, không thêm look), "Ảnh mẫu / LUT của tôi".
   - **Biến thể dự kiến:** `soft` (đề xuất cho cảnh ban ngày), `look`, `neutral`, `natural`. Mô tả mỗi biến thể bằng một dòng từ bảng biến thể của `style.md`.
4. Ghi lại: `PY tools/state.py note "màu: <hướng>, biến thể dự kiến <v>"`.

Biến thể chỉ là dự kiến. Editor chốt cho từng cảnh ở mục 2 bên dưới, sau khi xem ảnh thử làm từ frame của dự án.

## Plan
Plan gồm:
- Cách chia cảnh và hero của mỗi cảnh.
- Hướng và biến thể dự kiến. Dạng áp: cây hoặc LUT.
- Số clip sẽ áp drx.
- Mục tiêu đo: trong mỗi cảnh, p50 của từng clip lệch hero không quá 0.02 và độ mạnh cast midtone lệch hero không quá 1 (đơn vị x100 của `vectorscope.py`).
- Phần editor làm.
- Có dùng node 10 Split Tone không. Nếu `style.md` còn ghi node 10 "Chưa kiểm chứng", plan chọn một trong hai:
  - Thử trước trên TestMCP. Đổi project cần editor đồng ý và phải lưu project hiện tại.
  - Để node 10 trống, Claude đưa số Log wheel để editor nhập tay.

## Claude đề xuất

### Xuất frame
1. Tạm đặt `perfProxyMediaMode` về `0`.
2. `timeline_markers.set_current_timecode` vào giữa clip.
3. `project_settings.export_frame_as_still` ra `duAn/<tên>/color/frames/<clip>.png`.
4. Đặt lại `perfProxyMediaMode` về `1`.

Lệnh xuất frame tại playhead, và lấy từ proxy nếu proxy đang bật, dù PNG vẫn ra 1920x1080. Kiểm frame đúng clip trước khi đo:
- Ít clip: Claude mở từng ảnh.
- Nhiều clip: giao Orca. Mọi lệnh là `PY tools/orca.py --dir duAn/<tên> --kind frames ...`: `prepare` (mặc định đọc `color/frames`), `start`, `wait` chạy nền, `review 1`, `accept 1`. Worker so từng frame với mô tả trong `log.json` và ghi `orca/frames_check.json`. Claude chỉ mở những frame bị báo `no` hoặc `unsure`, xuất lại frame sai rồi mới đo. Orca không chạy được thì `fallback 1` và Claude mở từng ảnh.

### 1. Level 1: ánh sáng, cân bằng, khớp clip
1. `add_version` tên `truoc_AI` trên mọi clip sẽ chỉnh.
2. Áp `library/color-styles/<kiểu>/nodes_level1.drx` cho từng clip bằng `safe_apply_drx`:
   - Luôn truyền `track_type`, `track_index`, `item_index`.
   - Thêm `require_temp_path: false`, rồi xác nhận bằng `confirm_token`.
   - Cây này đủ 17 node, cờ trong drx tắt tầng 2 đến 4. Resolve bỏ qua cờ đó, nên sau khi áp phải tắt node 8, 9, 10, 11, 13, 16 bằng `graph set_node_enabled` (`enabled: false`, `source: "item"`, kèm track và item). Chưa tắt thì frame đo còn mixer và Warm Midtones.
   - Cây trong thư viện dùng `--input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA` (S-Log3). Footage khác thì sinh lại `level1` với `--input` đúng camera. Footage Rec.709 thì bỏ `--input`.
3. Xuất frame mọi clip, rồi chạy `PY tools/vectorscope.py duAn/<tên>/color/frames/*.png --brief --out duAn/<tên>/color/scope --json duAn/<tên>/color/scope/level1.json`.
4. Lập bảng đề xuất, mỗi clip một dòng: cảnh, p50, clipped/crushed, cast midtone, `--exposure`, `--light`, slope node 5, và lý do bằng số.
   - **Hero:** so p50 với 0.435. Cảnh chủ ý tối hoặc sáng thì giữ.
   - **Cast:** gồm cả màu của cảnh (nước, lá), nên không ép về 0. Hỏi editor vật nào phải trung tính.
   - **Clip khác cùng cảnh:** khớp p50 và cast với hero.
   - **Contrast:** đề xuất `--contrast` theo cảnh, pivot 0.336.
5. Editor chốt bảng. Ghi số vào `duAn/<tên>/color/clips.json` và quyết định vào `state.py note`.
6. Sinh drx cho từng clip:
   ```
   node tools/build_nodes.mjs library/color-styles/<kiểu> --variant level1 --input <cs,gamma> \
     --exposure <stop> [--light duAn/<tên>/color/light_<clip>.json] \
     [--contrast duAn/<tên>/color/contrast_<cảnh>.json] --out duAn/<tên>/color/drx/<clip>.drx
   ```
   Áp drx đó, rồi `safe_set_cdl` slope lên node 5. Áp drx xóa slope của node 5, nên luôn đặt lại slope sau khi áp. Sau đó tắt các node mà dòng cuối của `build_nodes.mjs` in ra.
7. Xuất lại frame, chạy lại `vectorscope.py --brief`. Nếu chưa đạt mục tiêu của plan, chỉnh thêm tối đa 2 vòng. Sau đó vẫn lệch thì báo editor.

Hướng "Chỉ Level 1" dừng ở đây và sang mục 4.

### 2. Ảnh thử theo dự án, chốt biến thể
1. Chạy `PY tools/build_look.py library/color-styles/<kiểu> --preview duAn/<tên>/color/frames/<hero>.png ... --preview-dir duAn/<tên>/color/preview`. Không để ảnh của dự án vào thư viện.
2. Nêu bằng số đo vì sao biến thể nào hợp cảnh nào. Ví dụ: cảnh có p50 trên 0.5, trời và nước rộng, thì `look` ấm toàn khung, `soft` chỉ ấm vùng sáng thật.
3. Đưa đường dẫn ảnh thử cho editor xem. Editor chốt biến thể cho từng cảnh, ghi bằng `state.py note`.

Ảnh thử dùng LUT. Trên cây thật, Gamma wheel lan xuống bóng tối nhiều hơn ảnh thử một chút (xem `style.md`).

### 3. Level 2 đến 4: look theo cảnh
1. Từ frame hero sau Level 1, chạy `vectorscope.py` bản đầy đủ, không `--brief`. Làm theo mục "Vectorscope theo cảnh" của `style.md`.
2. Đề xuất cho editor, kèm số đo làm lý do:
   - hướng Split Tone, thành `tone_<cảnh>.json`;
   - bảng Color Slice theo từng vector;
   - Hue vs Sat nếu có màu lấn chủ thể.
3. Editor chốt. Ghi `duAn/<tên>/color/tone_<cảnh>.json` và `state.py note`.
4. Sinh lại drx cho từng clip với biến thể đã chốt. Giữ nguyên số Level 1 trong `clips.json`:
   ```
   node tools/build_nodes.mjs library/color-styles/<kiểu> --variant <v> --input <cs,gamma> --exposure <stop> \
     [--light ...] [--contrast ...] [--tone duAn/<tên>/color/tone_<cảnh>.json] --out duAn/<tên>/color/drx/<clip>.drx
   ```
5. Áp từng clip bằng `safe_apply_drx`, rồi `safe_set_cdl` slope lên node 5, rồi tắt bằng `graph set_node_enabled` các node mà dòng cuối của `build_nodes.mjs` in ra (`soft`, `look`: node 16; `neutral`: 9, 10, 16; `natural`: 8, 9, 10, 11, 16).
6. Không dùng `safe_copy_grade`: lệnh này báo thành công nhưng không chép gì.
7. Đọc lại graph mỗi clip: đủ 17 node, đúng tên. API không đọc được node nào đang tắt, nên editor xem trong Resolve hoặc so frame với ảnh thử.
8. Đưa editor danh sách việc tay:
   - node 7: window rebalance, light shaping;
   - node 12: Hue vs Sat;
   - node 14: nhập bảng Color Slice;
   - node 6: bật HDR mode của curve;
   - node 2, 15, 16: NR, glow, grain nếu muốn.

### Dạng LUT (dự phòng)
1. Đưa footage về Rec.709 trước (LUT hãng hoặc CST). CDL cân bằng ở node 1.
2. `lut install` → `project_settings refresh_luts` → `graph set_lut` lên node 1 của từng clip.
3. Render một frame TIFF 16-bit trước khi gán LUT và một frame sau khi gán. Chạy `PY tools/build_look.py <kiểu> --check before.tif after.tif --variant <v>`.
4. Phải ra `OK` trước khi áp cho cả timeline.

Lần render đầu với LUT mới có thể đứng ở 0% khoảng 15 giây.

### Ảnh mẫu
1. Gọi `drx` action `match_to_reference` của server `davinci-resolve-advanced` với `clips`, `reference`, `outDir: duAn/<tên>/color/drx`. Giữ `lumaPreserve` mặc định.
2. Báo mọi cảnh báo. Nếu thấy `large correction`, cảnh đó khác ảnh mẫu quá nhiều: dừng và hỏi editor.
3. Áp từng clip bằng `safe_apply_drx` như trên.

### 4. Kiểm tra trên render
1. Render một đoạn ngắn quanh mỗi hero và một clip khác của cùng cảnh.
   - `MarkIn` và `MarkOut` là frame tuyệt đối, timeline bắt đầu ở 108000.
   - `render.start` luôn có `job_ids`.
2. Lấy frame bằng `PY tools/qc_render.py <file> --frames-dir duAn/<tên>/color/render`.
3. Chạy `vectorscope.py --brief` trên frame render, so với frame đã duyệt và mục tiêu của plan.
4. Đặt cạnh ảnh thử hoặc ảnh mẫu, cho editor xem.

## Tôi tự làm
Editor tự grade. Claude có thể áp `nodes_<biến thể>.drx` làm khung sẵn, đo bằng `vectorscope.py`, và so các clip với hero nếu được yêu cầu.

Xong khi:
- editor duyệt màu trên frame đã render;
- mọi clip đã chỉnh có version `truoc_AI`;
- các clip trong mỗi cảnh đạt mục tiêu đo của plan, hoặc editor chấp nhận phần lệch.
