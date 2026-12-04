# Film looks

Nguồn: KC ian, "The Secret Behind Film Looks — And How to Build Them in Color Grading", https://www.youtube.com/watch?v=-cSdyMB0jFM (19:14). Transcript, chương và khung hình nằm trong `source/`.

Video coi "film look" là hành vi của màu chứ không phải một LUT: vùng sáng cuộn mềm, màu gắn kết với nhau, bão hòa đậm nhưng có kiểm soát, cộng halation, glow và grain. Video dựng một base chung rồi đổi vài node để ra từng loại phim: Kodak Gold 200, UltraMax 400, Fuji Provia 100F, Superia X-Tra 400, Monotone (đen trắng, sepia), Vintage và Bleach Bypass. Video nói rõ số chỉ là điểm bắt đầu: "don't get attached to exact numbers".

## Cây của video và số của từng loại phim

**Base (1:40).** CST In (Forward OOTF tắt, White Point Adaptation bật) → HDR → Contrast → RGB Mixer → Chromatic Adaptation → Log → Color Slice → Lum vs Sat → Soft Clip → Glow → Blur → Film Look → CST Out.
- CST Out: Tone Mapping **Simple** (video nói "analog hơn" DaVinci), Gamut Mapping **Saturation Compression** (knee 0.900, max 1.000), Forward OOTF bật.
- Chỉnh base trên một clip ví dụ: HDR Shadow −0.25, Light −0.75, Highlight +0.50; Contrast 1.075, Pivot 0.435. Footage đã cân trắng tại hiện trường. Đây là số của một clip, không phải mặc định.

**Kodak Gold 200 (3:31).**
- RGB Mixer (3:46), Preserve Luminance: Red 0.95 / 0.04 / 0.00, Green 0.04 / 0.85 / 0.09, Blue −0.09 / 0.29 / 0.80.
- Chromatic Adaptation 5600K → 4000K, tint 5 ("a touch of magenta").
- Log (5:12): Shadow 0.02 / −0.03 / 0.14. ↓Rng kéo xuống từ 0.333, số cuối không đọc được (có thể 0.300). ↑Rng 0.550.
- Color Slice: Red Hue 0.50.
- Lum vs Sat (6:25): (0, 0), (0.43, 1), (0.62, 1), (0.78, 0.83), (0.88, 0.53), (1, 0). Trục ngang là Input Lum trong DI, trục dọc là Saturation (1 = không đổi).
- Soft Clip: Low 70, L.S. 12.5, High 50, H.S. 75.

**Kodak UltraMax 400 (8:18).** Như Gold, khác:
- Blue Output −0.25 / 0.29 / 0.95: đẩy vàng, cân gạch đỏ với trời.
- Không Chromatic Adaptation ("preserve daylight neutrality").
- Log Shadow −0.26 / 0.03 / 0.46 (xanh cerulean), ↓Rng 0.300.
- Color Slice: Yellow Density 1.00, Sat 1.40. Các điều khiển chung để nguyên.
- Lum vs Sat: (0, 0), (0.35, 1), (0.615, 1), (0.877, 0.54), (1, 0).

**Fuji Provia 100F (9:59).**
- RGB Mixer: Red 1.20 / −0.19 / 0.00, Green 0.14 / 1.00 / −0.14, Blue 0.19 / −0.09 / 0.90.
- Chromatic Adaptation làm lạnh, không hiện số.
- Không toning.
- Color Slice: Yellow Density 1.00.
- Lum vs Sat và Soft Clip như Gold.

**Fuji Superia X-Tra 400 (11:55).**
- Mixer của Provia.
- Chromatic Adaptation ấm nhẹ, không hiện số.
- Log Shadow 0.05 / −0.03 / 0.11, Range 0.333 / 0.550.
- Color Slice: Skin Density 0.09 (video gọi là "yellow-orange density", cho ngọn lửa).

**Monotone (13:04).**
- Đen trắng: RGB Mixer bật Monochrome và Preserve Luminance. Số cuối không chắc: đọc được 0.39 / 0.71 / 0.07, lúc demo kéo qua 1.11 và −0.38. Kiểu này dùng 0.21 / 0.71 / 0.07, số Monochrome của Bleach Bypass, gần trọng số Rec.709.
- Sepia: Primaries Gamma Y/R/G/B 0.00 / 0.01 / −0.00 / −0.01, Lum Mix 100.

**Vintage (14:02).**
- Mixer Kodak với Blue −0.19 / 0.29 / 0.90.
- Thêm mixer "De-Sat" 0.8 / 0.8 / 0.8 có Preserve Luminance, không Auto Normalize. Tương đương Saturation 80%.
- Chromatic Adaptation làm lạnh, không hiện số.
- Log: Shadow 0.27 / −0.13 / 0.45 (magenta), Highlight −0.35 / 0.13 / −0.25 ("green yellow" ở vùng sáng là chủ ý), ↓Rng 0.333, ↑Rng 0.512.
- Lum vs Sat "Keep Slightly Dirty": (0, 0), (0.25, 1), (0.616, 1), (0.827, 0.68), (1, 0).
- Soft Clip: Low 80.1, L.S. 100, High 10.1, H.S. 50. Đen bạc màu, vùng sáng bị nén.

**Bleach Bypass (15:45).** Chỉ có công thức tay, xem mục riêng bên dưới.

**Batch (17:23).** Cách áp cho nhiều clip, xem mục riêng bên dưới.

## Cây 17 node
Cây chung của các kiểu màu (bước 6 dùng số node cố định), nên thứ tự khác video ba chỗ:
- Chromatic Adaptation không có node riêng. Nó vào slope node 5, chạy **trước** mixer. Video đặt nó sau mixer.
- Soft Clip (node 11) đứng trước Lum vs Sat (node 13). Video đặt sau.
- Color Slice (node 14) đứng sau Lum vs Sat. Video đặt trước.

| # | Node | Bước của video | Ai làm | Ghi chú |
|---|---|---|---|---|
| 1 | CST In DWG | CST In | sẵn | `--input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA` cho S-Log3. Forward OOTF tắt. White Point Adaptation chưa ghi được, editor bật nếu muốn giống video |
| 2 | Noise Reduction | (Batch: Pre-Clip) | editor | trống |
| 3 | Light Balance | HDR | Claude (`--light`) theo clip | chỉ HDR wheel, DWG/DI. Số của video (Shadow −0.25, Light −0.75, Highlight +0.50) là ví dụ một clip |
| 4 | Exposure | HDR | Claude (`--exposure`) theo clip | chỉ HDR wheel Global, DWG/DI |
| 5 | White Balance | cân trắng + Chromatic Adaptation | Claude (`safe_set_cdl` slope) | gamma Linear. Slope = cân trắng của clip × hệ số CA của biến thể (bảng dưới) |
| 6 | Contrast | Contrast | sẵn (`--contrast contrast.json`) | 1.075 / pivot 0.435 |
| 7 | Subject Lift | | editor | trống |
| 8 | Color Compression | RGB Mixer | sẵn | mixer của biến thể, đã Auto Normalize. Vintage thêm Saturation 40 (= 80%) |
| 9 | Warm Midtones | (Sepia) | sẵn | chỉ Sepia có số: Gamma wheel ×0.65, Lum Mix 0. Các biến thể khác trống |
| 10 | Split Tone | Log | sẵn | Log wheel và Range của biến thể, Shadow/Highlight nhân `log_wheel_scale` 0.15 (params.json). `--tone-scale 1` lấy đúng số video, `--tone` thay số, `--tone none` để trống |
| 11 | Highlight Rolloff | Soft Clip | sẵn + editor | L.S. / H.S. đã ghi. Low / High API không ghi được, editor nhập (Gold 70 / 50, Vintage 80.1 / 10.1) |
| 12 | Hue Saturation | | editor | trống |
| 13 | Hero Zone | Lum vs Sat | sẵn | đúng điểm của video, chỉ Lum vs Sat |
| 14 | Color Slice | Color Slice | Claude đề xuất, editor nhập | API không ghi được, xem bảng dưới |
| 15 | Glow Halation | Glow | editor | trống |
| 16 | Film Grain | Blur, Film Look | editor | có sẵn, đang tắt. Video dùng Film Look Creator |
| 17 | CST Out Rec709 | CST Out | sẵn | Forward OOTF tắt. Tone Mapping **DaVinci (DRT_V2) + Luminance Mapping** (`output_transform` trong params.json, đổi bằng `--tm`). Saturation Compression của video chưa ghi được |

Hệ số CA cho slope node 5 (`build_look.py` in ra, CAT02, bỏ phần ngoài đường chéo, chuẩn hóa để kênh lớn nhất = 1), nhân với slope cân trắng của clip:

| Biến thể | CA | Hệ số R / G / B |
|---|---|---|
| `look` (Gold) | 5600K → 4000K, tint 5 | 1 / 0.831 / 0.670 |
| `ultramax`, `mono`, `sepia` | không | 1 / 1 / 1 |
| `provia`, `vintage` | 5600K → 6200K (Claude đoán) | 0.905 / 0.941 / 1 |
| `superia` | 5600K → 5000K (Claude đoán) | 1 / 0.950 / 0.882 |

Chuẩn hóa làm p50 thấp đi khoảng 0.03–0.04 trên Gold, bù bằng phơi sáng node 4 nếu cần. Bản cũ (1.105 / 0.918 / 0.740) đẩy kênh R chạm trần ở trời sáng.

## Biến thể
Mỗi biến thể có `nodes_<tên>.drx` (dạng cây, S-Log3) và `look_<tên>.cube` (dạng LUT). Ảnh thử trong `preview/` được tạo từ LUT. Node tắt phải tắt bằng API sau khi áp (Resolve 21.1 bỏ qua cờ tắt trong drx).

| Biến thể | Loại phim | Ảnh thử cho thấy | Tắt sau khi áp | Hợp với |
|---|---|---|---|---|
| `look` | Kodak Gold 200 | rất ấm, ngả be. Trời và nước ở seaside thành màu cát | 16 | ký ức, gia đình, nắng chiều |
| `ultramax` | Kodak UltraMax 400 | trung tính hơn Gold. Xe điện đỏ ở tram thành cam rõ, túi đỏ ở street_food dịu xuống | 16 | phố ban ngày, du lịch |
| `provia` | Fuji Provia 100F | gần ảnh gốc, hơi lạnh, màu sạch | 9, 10, 16 | phong cảnh, cần màu trung thực |
| `superia` | Fuji Superia X-Tra 400 | dịu màu, ấm nhẹ. Trời seaside xám ấm | 16 | đời thường, ánh lửa, đèn ấm |
| `mono` | Monotone đen trắng | đen trắng, tông ổn | 9, 10, 13, 16 | phóng sự, chân dung |
| `sepia` | Monotone sepia | đen trắng ngả nâu nhẹ | 13, 16 | hoài niệm |
| `vintage` | Vintage | trời và vùng sáng ngả xanh bạc hà rất rõ (trời seaside và tram, đèn street_food), tường đá seaside cũng xanh. Mạnh hơn video | 16 | cảnh cần cũ hẳn, dùng có chủ ý |

Cột "Ảnh thử cho thấy" lấy từ LUT. Trên Resolve, Gold ấm và cam hơn ảnh thử. Với số Log wheel gốc, UltraMax đẩy vùng tối về cyan/xanh dương. Mặc định ×0.15 bỏ phần lớn cast đó. Xem mục "Đã kiểm chứng".

`vintage` trên LUT xanh hơn và mạnh hơn khung hình của video. Transcript xác nhận "green yellow in the highlights" là chủ ý, nên giữ số của video. Đã nâng `high_range` của LUT từ 0.42 lên 0.48, sắc bạc hà vẫn còn. Với `vintage`, coi cây drx là bản chính và đánh giá bằng frame render, không bằng ảnh thử.

## Color Slice (node 14)
API không ghi được. Claude đề xuất, editor nhập. Mỗi vector có hai thanh trượt dưới cùng: trái là Density (mặc định 0.00), phải là Sat (mặc định 1.00).

| Biến thể | Số của video |
|---|---|
| `look` (Gold) | Red Hue 0.50 |
| `ultramax` | Yellow Density 1.00, Sat 1.40 |
| `provia` | Yellow Density 1.00 |
| `superia` | Skin Density 0.09 |
| Bleach Bypass | Sat: Red 0.70, Skin 0.79, Yellow 0.70 |

Số này của cảnh trong video. Với cảnh khác, Claude chọn vector từ `tools/vectorscope.py` như trong `cinematic-4-level/style.md`.

## Bleach Bypass (công thức tay)
Cây 17 node không có Layer Mixer, nên không có drx. Editor dựng tay nếu cần:
1. Mixer Kodak, CA làm lạnh, Log Shadow −0.06 / 0.01 / 0.10 (indigo), Range 0.333 / 0.550.
2. Layer Mixer chế độ **Overlay**.
   - Node dưới: RGB Mixer Monochrome 0.21 / 0.71 / 0.07 + Preserve Luminance, rồi Custom Curves bật Editable Splines, kéo thành chữ S ngược qua khoảng (0.4, 0.35), hạ pivot.
   - Node trên: Color Slice Sat Red 0.70, Skin 0.79, Yellow 0.70.
3. Sau đó Soft Clip, Glow, Blur, Film Look.

## Batch (nhiều clip)
Video gom clip vào một group:
- Group Pre-Clip: CST In, De-noise.
- Clip: HDR đến Soft Clip.
- Group Post-Clip: Glow, Blur, Film Look, CST Out, cuối cùng là False Color để kiểm tra phơi sáng.
- Chromatic Adaptation đưa các clip quay ở 6500 / 5600 / 4800 / 5000K về cùng 5300K. Bản free dùng parade và vectorscope thay thế.

Bước 6 của `/edit` áp một drx cho mỗi clip, nên không dùng group. Tương đương: Claude tính slope node 5 cho từng clip với cùng nhiệt độ đích.

## Áp trong Resolve

**Cây node (đề xuất cho S-Log3).** Một `.drx` cho mỗi clip:
```
node tools/build_nodes.mjs library/color-styles/film-looks [--variant ultramax] \
  --input SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA [--exposure <stop>] [--light light.json] \
  --contrast library/color-styles/film-looks/contrast.json [--tone tone_<cảnh>.json | --tone none] \
  --out duAn/<tên>/color/drx/<clip>.drx
```
1. `add_version` trước khi áp.
2. `safe_apply_drx` với `track_type`, `track_index`, `item_index`, `require_temp_path: false`, rồi `confirm_token`.
3. Áp drx xóa slope node 5, nên `safe_set_cdl` slope lên node 5 sau đó: cân trắng của clip × hệ số CA của biến thể.
4. `graph set_node_enabled` với `enabled: false, source: "item"` cho từng node ở dòng cuối của `build_nodes.mjs` (bảng biến thể). Gói trong `begin_run`/`end_run` để chỉ tạo một archive.
5. Đọc lại graph: 17 node, đúng tên. Trạng thái bật/tắt không đọc được qua API, nên kiểm tra bằng frame render. Mỗi lần áp lại drx, mọi node bật lại và phải tắt lại.
6. Editor nhập Soft Clip Low / High (node 11) và Color Slice (node 14). CST Out đã có DRT_V2 + Luminance Mapping. Muốn giống video hơn thì `--tm TM_SIMPLE`, nhưng Simple gần như không giảm cháy sáng (đo ở dưới).

**LUT (dự phòng).** Dùng khi footage đã là Rec.709. Footage phải về Rec.709 trước LUT. CDL cân bằng ở node 1, `look*.cube` sau đó. LUT đã có CA, Color Slice thì không. Kiểm tra bằng `PY tools/build_look.py library/color-styles/film-looks --check before.tif rendered.tif [--variant v]`, phải ra `OK`.

## Quy ước của editor
Giữ như `cinematic-4-level/style.md`:
- Node 3 và 4: chỉ HDR wheel, DaVinci Wide Gamut / Intermediate.
- Node 5: gamma Linear, chỉ slope CDL, offset 0.
- Node 9: Lum Mix 0, Gamma wheel ×0.65. Video đặt sepia với Lum Mix 100. Kiểu này giữ Lum Mix 0 theo quy ước.
- Node 13: chỉ Lum vs Sat.

Đo Level 1 và chọn Split Tone theo cảnh: xem `cinematic-4-level/style.md`. Với các biến thể phim, Log wheel là một phần của look (`toning.split_tone: true`), nên node 10 có số sẵn. `--tone` chỉ dùng khi editor muốn thay.

## Phân việc
- **Claude:** đo từng clip, đề xuất phơi sáng, light, slope node 5 (cân trắng × CA), chọn biến thể, sinh cây, đề xuất bảng Color Slice, render và đo lại.
- **Editor:** chốt biến thể và mọi số. Nhập Soft Clip Low / High và Color Slice, CST Out nếu muốn, NR, glow, halation, grain, Bleach Bypass dựng tay.

## Đã kiểm chứng
### Trong Resolve 21.1.1.10 (dự án `test_film_looks`, 2026-11-04)
Footage Sony S-Log3 / S-Gamut3.Cine. Cảnh biển dùng `ultramax`, chân dung dùng `look` (Gold). Đo bằng `vectorscope.py` trên frame render ProRes 422 HQ. Cast ghi theo dạng góc/độ mạnh (x100).
- **Cây áp được.** `safe_apply_drx` cho ra đủ 17 node đúng tên. Tắt node 16 bằng `set_node_enabled`. Áp lại drx cùng cấu trúc thì mọi node bật lại, phải tắt lại sau mỗi lần áp.
- **Chọn biến thể theo ảnh thử dự án.** Trên cảnh biển, Gold đẩy cast vùng sáng lên 8.5–9.0, nên trời và nước ra màu cát như ảnh thử seaside. UltraMax giữ ở 0.6–1.0, nên cảnh biển dùng UltraMax.
- **Log wheel node 10 mạnh hơn ảnh thử nhiều.**
  - UltraMax (Shadow −0.26 / 0.03 / 0.46): vùng tối bị đẩy về cyan/xanh dương, độ mạnh khoảng 17, p1 tụt xuống.
    - C0203: tắt node 10 thì shadow 303/2.0 và p1 0.209. Bật node 10 thì shadow 315/17.4 và p1 0.157.
    - Render C0333 (bờ đá tối): shadow 322/16.6, trong khi ảnh thử là 121/0.37. Đá ra xanh navy, ảnh thử là nâu.
  - Gold: trên C6472, node 10 đẩy về magenta.
- **CA qua slope node 5 nhạy hơn mô hình.**
  - Một thay đổi slope (Linear) làm cast midtone trên màn hình dịch 3.7–7.6 lần so với mô hình γ2.4 + mixer. Hướng lệch không quá khoảng 11°. Muốn khớp clip trong cảnh thì chỉnh 2 vòng, mỗi vòng dùng hệ số đo được từ vòng trước.
  - Slope R 1.105 của Gold CA đẩy kênh R chạm trần ở trời sáng, vì CST Out không có tone mapping.
    - Trên render, R ≥ 250/255 chiếm 20–44% khung (C6472, C6473). Ngưỡng 0.99 chỉ đếm được 2.9–3.9%, vì render thấp hơn khoảng 1% và nén làm giá trị rời khỏi trần.
    - Ảnh thử chỉ có 0.03% điểm chạm trần.
    - Đã xử lý ở mặc định v2 (mục dưới): CA chuẩn hóa và DRT_V2 ở CST Out.
- **Render so với ảnh thử (hero, cùng biến thể).**

  | Hero | p50 render / ảnh thử | Cast midtone render / ảnh thử | Tỉ lệ điểm có màu |
  |---|---|---|---|
  | C0203 UltraMax | 0.614 / 0.791 | 305/5.1 / 310/1.5 | 40% / 6% |
  | C0333 UltraMax | 0.339 / 0.390 | 296/3.5 / 151/0.5 | 60% / 2% |
  | C6472 Gold | 0.858 / 0.840 | 117/12.6 / 133/5.2 | 100% / 86% |

  Trên Resolve, Gold ấm và cam hơn ảnh thử rõ rệt. UltraMax lạnh hơn và màu hơn ảnh thử. Ảnh thử (LUT) chỉ dùng để chọn biến thể, không dùng để đoán màu render.
- **Render khớp still trên timeline.** Luma của render thấp hơn khoảng ×0.99 (giải mã ProRes tv-range), cast lệch không quá khoảng 0.5. Dùng still của timeline để chỉnh được, còn duyệt cuối thì làm trên render.
- `export_frame_as_still` có thể trả về frame của clip trước. Xuất hai lần, giữ ảnh thứ hai, rồi kiểm tra md5 và contact sheet.

### Mặc định v2: chịu được nhiều loại cảnh (cùng dự án, 2026-11-04)
Mục tiêu: một bộ số dùng được cho cảnh tối, cảnh ngược sáng, trời cháy và chân dung mà không phải sửa tay. Ba thay đổi, đều nằm trong `params.json` nên mọi biến thể kế thừa:
1. Log wheel node 10 nhân 0.15 (`toning.log_wheel_scale`). Đo trên still: cast vùng tối gần như bão hòa theo độ mạnh wheel, ×0.15 vẫn giữ hướng màu của phim ở vùng sáng.
2. CST Out Tone Mapping DRT_V2 + Luminance Mapping (`output_transform`). TM_SIMPLE gần như không đổi gì trên frame (clip% giữ nguyên). Tên trong drx: `tmType`, `isLumMappingEnabled`. Enum: TM_NONE / TM_CLIP / TM_SIMPLE / TM_DRT_V1 / TM_DRT_V2.
3. CA chuẩn hóa, kênh lớn nhất = 1 (bảng trên).

Render ProRes 422 HQ, frame giữa của mỗi đoạn, v1 (version `AI`) → v2 (version `AI_v2`). clip% là tỉ lệ điểm có kênh ≥ 0.98, c_sh là cast vùng tối (x100), sat99 là độ bão hòa ở phân vị 99:

| Cảnh | p1 | p50 | clip% | c_sh | sat99 |
|---|---|---|---|---|---|
| C0219 biển âm u, UltraMax | .237 → .288 | .614 → .619 | 0 → 0 | 13.3 → 8.5 | .40 → .20 |
| C0203 phố biển, UltraMax | .149 → .183 | .615 → .619 | 0 → 0 | 25.2 → 7.4 | .46 → .30 |
| C0333 bờ đá ngược sáng, UltraMax | .030 → .130 | .342 → .367 | 0.3 → 0.1 | 32.4 → 7.7 | .43 → .18 |
| C6301 mặt nước tối, UltraMax | .136 → .191 | .342 → .365 | 0 → 0 | 28.5 → 1.0 | .41 → .27 |
| C6472 chân dung trời sáng, Gold | .197 → .221 | .872 → .841 | 24.9 → 10.3 | 14.9 → 12.1 | .42 → .42 |
| C6473 chân dung trời sáng, Gold | .192 → .215 | .865 → .832 | 43.8 → 34.2 | 14.4 → 11.7 | .43 → .43 |
| C6472 đoạn 2, Gold | .179 → .207 | .858 → .823 | 20.5 → 8.6 | 14.9 → 11.5 | .43 → .43 |

- Vùng tối không còn bị nhuộm xanh: c_sh của UltraMax từ 13–32 xuống 1–8.5. Đá C0333 về lại nâu xám, p1 không còn sập (0.030 → 0.130).
- Cháy sáng của Gold giảm 2–2.4 lần ở C6472. C6473 vẫn 34%, vì trời trong file gốc đã rất sáng. Muốn giảm thêm thì hạ phơi sáng node 4 của clip đó.
- Cast midtone của Gold giữ nguyên (khoảng 25.5), nên màu ấm của phim còn.
- Đánh đổi: UltraMax nhạt đi rõ (sat99 giảm 35–58%), vì phần lớn "màu" của v1 là cast xanh của Log wheel. Nếu editor thấy nhạt, tăng `log_wheel_scale` (0.3–0.5) hoặc Saturation ở node 12, đừng quay lại 1.0.
- Khớp cảnh trên render v2: A p50 .619 / .619, B .367 / .365, C .841 / .832 / .823 (hero item 6, item 4 lệch 0.018, vượt ngưỡng 0.014 cũ một chút; cùng clip C6472, khác đoạn).
- Ngưỡng an toàn đề xuất cho các lần áp sau: look thêm không quá khoảng 1% clip% so với frame chưa grade, c_sh không quá 6–8 với biến thể trung tính, p1 không thấp hơn frame chưa grade quá 0.02.

### Giải mã offline
Đọc lại 7 file drx bằng parser của codec (2026-11-04):
- Mixer đã Auto Normalize đúng số video (Vintage Blue −0.19 / 0.29 / 0.90).
- Log wheel đúng số video. High Range lưu đảo (0.550 → 0.450, 0.512 → 0.488). ↓Rng 0.333 là mặc định nên không ghi.
- Saturation 80% của Vintage lưu 0.8 (UI / 50).
- Soft Clip L.S. / H.S. lưu UI / 50 (Gold 12.5 / 75, Vintage 100 / 50).
- Điểm Lum vs Sat khớp điểm trong params.
- Contrast 1.075, pivot 0.435.
- Danh sách node tắt: base, ultramax, superia, vintage là 16; provia là 9, 10, 16; mono là 9, 10, 13, 16; sepia là 13, 16.

## Chưa kiểm chứng
Thử trên TestMCP trước khi dùng cho dự án thật:
- CA dưới dạng slope node 5 vẫn là xấp xỉ: bỏ phần ngoài đường chéo của CAT02, và chạy trước mixer thay vì sau. Độ nhạy và chuyện kênh R chạm trần đã đo ở trên. Chưa so được với CA thật của video.
- Log wheel node 10 của Provia, Superia, Vintage, Sepia chưa thử trong Resolve. UltraMax và Gold đã thử (ở trên).
- Quy đổi tint → Duv (−tint / 3000) là Claude đoán, chưa đọc từ Resolve.
- Nhiệt độ CA của Provia, Vintage (6200K) và Superia (5000K) là Claude đoán. Video không hiện số.
- ↓Rng cuối của Gold. Cây dùng 0.333, video có thể là 0.300.
- Vintage: ảnh thử đã quá xanh, chưa render trong Resolve.
- Cách LUT mô phỏng Lum vs Sat và Soft Clip (ngưỡng `shadow_end`, `highlight_floor`, `highlight_knee`) là quy đổi của Claude, chưa so với cây trên cùng frame.
- LUT không có Color Slice, tone mapping của CST Out và Saturation Compression. LUT cũng chưa nhân `log_wheel_scale` và vẫn dùng CA chưa chuẩn hóa. Ảnh thử không phản ánh các phần đó.
- Mặc định v2 mới đo trên 6 clip S-Log3 ban ngày (biển, chân dung). Chưa thử cảnh đêm, đèn ấm trong nhà, footage Rec.709.
- Số mixer của Monotone không chắc (xem trên).
- Sepia dùng Lum Mix 0 và ×0.65 thay cho Lum Mix 100 của video. Có thể nhạt hơn video.
- Điểm Lum vs Sat đọc từ khung hình, sai số khoảng 0.01.
- Saturation Compression, OOTF bật và White Point Adaptation của CST In theo video. Cây để tắt.
- Chromatic Adaptation (OFX) chưa ghi được vào drx, nên vẫn dùng slope node 5. Tone mapping của CST đã ghi được (mục "Mặc định v2").
