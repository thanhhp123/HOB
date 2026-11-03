# Cinematic 4 level

Nguồn: KC ian, "The Highest Level of Color Grading — No LUTs, No Plugins", https://www.youtube.com/watch?v=53gcbJPP5eA. Transcript, chương và khung hình nằm trong `source/`.

Video dựng màu theo bốn tầng, chỉ dùng công cụ có sẵn của Resolve. Mỗi tầng chỉ làm khi tầng trước đã ổn. Video nói rõ: "nếu không theo đuổi look thì Level 1 thường là đủ".

## Bốn tầng và số của video

**Level 1: ánh sáng (0:32).** Chưa đụng tới màu.
- CST đưa footage log vào DaVinci Wide Gamut / Intermediate, cuối cây có CST về Rec.709. Video bật "Apply Forward OOTF".
- Nén tông bằng HDR wheel.
- Cân trắng trên node riêng: gamma của node là Linear, cân bằng Gain.
- Tương phản bằng Custom Curves, pivot ở mid gray: 0.336 trong DI, 0.435 trong Rec.709.
- Rebalance: node trước node HDR, gradient window, hạ phía sáng hơn chỉ bằng luminance của Gamma.
- Light shaping: hai layer node sau Curves. Node dưới nâng chủ thể, node trên tối xung quanh.

**Level 2: thứ bậc màu (6:57).** Không thêm màu, sắp xếp màu: màu nào quan trọng, màu nào lùi lại.
- Hue vs Sat: hạ xanh lá khi xanh lá không phải trọng tâm, cân đỏ và vàng.
- Lum vs Sat: hạ mạnh bão hòa ở bóng tối, hạ nhẹ ở vùng sáng. Video nói cách này giống phim.
- Color Slice: chỉnh hue, sat, density theo từng vector. Ví dụ phố đông: hạ vàng, hạ sat và density của giàn giáo xanh ngọc, tăng nhẹ đỏ của taxi.
- Layer node với qualifier để xóa ám màu một vùng (ví dụ mặt đường ám vàng).

**Level 3: toning (11:00).**
- Gamma wheel, Lum Mix 0: R 0.02, G 0.00, B −0.01.
- Log wheels: Shadow −0.15 / 0.00 / 0.18, Highlight 0.09 / 0.00 / −0.26, Low Range 0.359, High Range 0.362, Pivot 0.435, Midtone 0. Xem trên vectorscope với Low Range 0.30, High Range 0.70.
- Soft Clip: Low 69.0, L.S. 10.0, High 50.0, H.S. 100.0.

**Level 4: nén màu (15:08).** RGB Mixer, bật Auto Normalize và Preserve Luminance:
- Red Output 1 / 0 / 0
- Green Output 0.09 / 0.60 / 0.29 (thêm xanh dương vào xanh lá để gom hai màu, thêm chút đỏ để da tự nhiên lại)
- Blue Output −0.10 / 0.20 / 0.90

**Bonus: texture (18:31, cần Studio).** Noise Reduction ngay sau CST đầu, Bloom/Glow, Halation, làm mềm ánh sáng, Lens Blur ở rìa, Film Grain.

## Cây 17 node
Thứ tự theo video: CST → NR → L1 → L4 → L3 → L2 → texture → CST Out.

| # | Node | Tầng | Ai làm | Ghi chú |
|---|---|---|---|---|
| 1 | CST In DWG | L1 | sẵn | `--input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA` cho S-Log3. Forward OOTF tắt |
| 2 | Noise Reduction | Bonus | editor | trống |
| 3 | Light Balance | L1 | Claude (`--light`) | chỉ HDR wheel, DWG/DI |
| 4 | Exposure | L1 | Claude (`--exposure`) | chỉ HDR wheel Global, DWG/DI |
| 5 | White Balance | L1 | Claude (`safe_set_cdl` slope) | gamma Linear |
| 6 | Contrast | L1 | Claude (`--contrast`) hoặc curve Y pivot 0.336 | editor bật HDR mode của curve |
| 7 | Subject Lift | L1 | editor | rebalance bằng window và light shaping bằng layer/mask |
| 8 | Color Compression | L4 | sẵn | RGB Mixer của video |
| 9 | Warm Midtones | L3 | sẵn | Gamma wheel ×0.65, Lum Mix 0 |
| 10 | Split Tone | L3 | Claude (`--tone`), theo cảnh | Log wheels. Trống nếu không có `--tone` |
| 11 | Highlight Rolloff | L3 | sẵn | Soft Clip L.S. 10, H.S. 100. Low 69 / High 50 editor nhập nếu muốn giống video |
| 12 | Hue Saturation | L2 | editor | Hue vs Sat |
| 13 | Hero Zone | L2 | sẵn | chỉ Lum vs Sat |
| 14 | Color Slice | L2 | Claude đề xuất bảng số, editor nhập | API không ghi được |
| 15 | Glow Halation | Bonus | editor | trống |
| 16 | Film Grain | Bonus | editor | có sẵn, đang tắt |
| 17 | CST Out Rec709 | | sẵn | Forward OOTF tắt |

Node 3 và 4 không dùng window theo quy ước của editor, nên rebalance bằng gradient window của video đặt ở node 7 hoặc node editor thêm.

## Biến thể
Mỗi biến thể có `nodes_<tên>.drx` (dạng cây, S-Log3) và `look_<tên>.cube` (dạng LUT). Tầng bị tắt vẫn nằm trong cây, editor bật lại được. Ảnh thử trong `preview/` được tạo từ LUT.

| Biến thể | Tầng | Ảnh thử cho thấy | Hợp với |
|---|---|---|---|
| `look` | L1 + L4 + L3 + L2, toning đúng số video | Tách sáng/tối ngay ở mid gray. Cảnh tối (street_food) đậm chất phim. Cảnh sáng phẳng (seaside) bị ấm toàn bộ, trời và nước ngả màu cát | cảnh tối, tương phản cao, look mạnh |
| `soft` | như `look`, toning nửa cường độ, chỉ tô vùng sáng thật | Seaside trời xám ấm nhẹ, nước còn xanh. Đỏ vẫn ngả cam | phim du lịch ban ngày cần look rõ |
| `neutral` | L1 + L4 + Soft Clip + L2, không toning | Màu thật, bớt bão hòa ở bóng tối, có độ nén màu | giữ màu thật nhưng bớt "digital" |
| `natural` | L1 + L2 (Lum vs Sat) | Gần như ảnh gốc, bóng tối dịu hơn | phóng sự, cần trung thực |
| `level1` | chỉ L1 | LUT gần như không đổi gì, chỉ có nghĩa ở dạng cây | cân bằng và ánh sáng, không thêm look |

Mọi biến thể có L4 (`look`, `soft`, `neutral`) làm đỏ ngả cam, vì Green Output lấy 9% từ đỏ. Xe điện đỏ trong `tram` thành đỏ cam. Đó là chủ ý nén màu của video.

Range của toning:
- Cây: `look` dùng 0.359 / 0.362 của video. `soft` dùng mặc định của Resolve 0.333 / 0.550, để highlight bắt đầu cao hơn.
- LUT: mô hình làm việc trên ảnh đã về Rec.709, mid gray ở u≈0.31, trắng ở 0.51. `look` dùng `low_range` 0.14, `high_range` 0.31, là quy đổi gần đúng của Claude để vùng tách nằm ở mid gray như video. `soft` dùng `high_range` 0.448.

## Áp trong Resolve

**Cây node (đề xuất cho S-Log3).** Một `.drx` cho mỗi clip, vì HDR wheel chỉ ghi được qua drx:
```
node tools/build_nodes.mjs library/color-styles/cinematic-4-level [--variant soft] \
  --input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA [--exposure <stop>] [--light light.json] \
  [--contrast contrast.json] [--tone tone_<cảnh>.json] --out duAn/<tên>/color/drx/<clip>.drx
```
1. `add_version` trước khi áp.
2. `safe_apply_drx` với `track_type`, `track_index`, `item_index`, `require_temp_path: false`, rồi `confirm_token`.
3. Áp drx xóa slope node 5, nên `safe_set_cdl` slope cân trắng lên node 5 sau đó.
4. Đọc lại graph: 17 node, đúng tên, đúng node tắt.

**LUT (dự phòng).** Dùng khi footage đã là Rec.709, hoặc khi không ai chỉnh tiếp trên cây. Footage phải về Rec.709 trước LUT (LUT hãng hoặc CST). CDL cân bằng ở node 1, `look*.cube` sau đó. Kiểm tra bằng `PY tools/build_look.py <style> --check before.tif rendered.tif [--variant v]`, phải ra `OK`.

## Quy ước của editor
- Node 3 và 4: chỉ HDR wheel, color space DaVinci Wide Gamut, gamma DaVinci Intermediate. Không CDL, window hay wheel khác.
- Node 5: gamma Linear, cân trắng bằng slope CDL, offset 0.
- Node 6: Custom Curves ở chế độ HDR. Chế độ này chưa ghi được qua drx, editor tự bật.
- Node 9: Lum Mix 0. Gamma wheel nhân 0.65 (`GAMMA_RESOLVE`), vì trên render nó ấm gấp 1.5 lần mô hình.
- Node 13: chỉ curve Lum vs Sat.

## Đo Level 1
`PY tools/vectorscope.py <frame>` in dòng `luma p1 / p50 / p99`, phần trăm pixel cháy (`clipped`, kênh ≥ 0.99) và bết đen (`crushed`, luma ≤ 0.02). So p50 với 0.435, mid gray Rec.709 của video. Cảnh chủ ý tối hoặc sáng thì không ép về 0.435. Claude đề xuất `--exposure` và `--light` từ các số này, kèm số làm lý do.

## Vectorscope theo cảnh (Split Tone, Color Slice)
Teal/orange của video chỉ là một ví dụ, không phải mặc định. Mỗi cảnh chọn riêng từ `tools/vectorscope.py`.

`tone_<cảnh>.json`, số của Log wheel:
```json
{"shadow": [-0.15, 0.0, 0.18], "highlight": [0.09, 0.0, -0.26], "low_range": 0.359, "high_range": 0.362}
```
Bỏ `low_range` / `high_range` thì cây lấy Range của biến thể.

Color Slice: một dòng cho mỗi vector có trong cảnh, gồm Hue, Sat, Density và lý do bằng số đo (`share`, `chroma`, `luma`). Ví dụ của video: vàng không quan trọng thì hạ, màu gây rối thì hạ cả sat và density, chủ thể đỏ thì tăng nhẹ.

## Phân việc
- **Claude:** đo Level 1, đề xuất phơi sáng, light, cân trắng, contrast cho từng clip, sinh cây, đề xuất Split Tone và bảng Color Slice, render và đo lại.
- **Editor:** chốt mọi lựa chọn. Window rebalance và light shaping (node 7), qualifier, Hue vs Sat (node 12), nhập Color Slice (node 14), HDR mode của curve node 6, NR, glow, halation, grain.

## Đã kiểm chứng
Ngày 2026-11-03, trên TestMCP, với footage S-Log3 thật:
- CST In/Out khớp colour-science trong 0.002 ở p50.
- HDR wheel DWG/DI ở node 3/4 và gamma Linear ở node 5 khớp bản đặt tay.
- Mixer đi đúng hướng.
- Gamma wheel ấm hơn mô hình 1.5 lần và lan xuống bóng tối, đã nhân 0.65.
- Soft Clip với H.S. 50 hầu như không hạ p99.

Ngày 2026-11-04, trên project Test COLOR: Resolve 21.1 bỏ qua cờ tắt node trong drx, mọi node đều chạy sau `safe_apply_drx`. Phải tắt bằng `graph set_node_enabled(false)` sau khi áp (`build_nodes.mjs` in danh sách). Các kết quả ngày 03 về mixer, Gamma wheel và Soft Clip nếu đo bằng cách đổi cờ trong drx thì chưa đáng tin, cần đo lại.

## Chưa kiểm chứng
Thử trên TestMCP trước khi dùng cho dự án thật:
- Node 10 Split Tone khi có `--tone`. Gồm Log wheel và Range ghi qua `contrastLowRange` / `contrastHighRange`. Giải mã drx đã đúng: lưu 0.359 và 0.638 (= 1 − 0.362). Thử lần đầu 2026-11-04 (Test COLOR, `soft`, shadow [-0.15,0,0.18], highlight [0.09,0,-0.26], Range 0.333/0.55, so frame không và có `--tone`): cast shadow 313°/0.88 → 299°/14.12, dịch đúng hướng nhưng mạnh hơn mô phỏng nhiều; cast midtone 0.63 → 3.81 về phía cyan, không đạt "midtone gần như không đổi"; highlight không ấm lên. Chưa dùng cho dự án thật trước khi chỉnh lại thang Log wheel.
- Soft Clip với H.S. 100. Mới thử với 50.
- Forward OOTF ở CST. Video bật, cây để tắt (trạng thái đã kiểm chứng).
- Range của LUT (0.14 / 0.31, `soft` 0.448) là quy đổi của Claude, chưa so với cây trên cùng frame.
