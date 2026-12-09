# Phong cách: Editorial Travel Diary (Christine Le — NYC Diaries)

- **Nguồn:** Christine Le, *"NYC DIARIES: the hottest restaurants & the best froyo in the city? 🛍️🍦"*, https://www.youtube.com/watch?v=ORLtpsQ10Do
- **Thông số kỹ thuật:** 33 phút 08 giây (1988s), 1920×1080, 30 fps, Rec.709, AAC stereo 44.1 kHz, dựng trên Final Cut Pro.
- **Tư liệu tham chiếu:** `refs/frames/` (12 cảnh đại diện + `vectorscope.json`), `refs/typo/` (crop 1:1 từng kiểu chữ + endcard), `refs/sheets/` (contact sheet intro & chuyển ngày).

---

## 1. DNA cốt lõi (Tại sao video này "sang" và cuốn dù dài 33 phút?)

Khác hoàn toàn kiểu vlog YouTube ồn ào (nhảy cắt 1 giây, nhạc EDM, SFX whoosh, chữ to có viền), video này đi theo tinh thần **tạp chí thời trang / nhật ký du lịch chậm (Slow-Lux Editorial Diary)**:

1. **Cho hình ảnh thở nhiều hơn lời nói:** Thoại chỉ chiếm **39,1%** thời lượng (776,5s); **60,9%** còn lại là B-roll ẩm thực, đường phố, cửa hàng đi kèm nhạc neo-soul và **tiếng môi trường thật giữ nguyên phía dưới**.
2. **Tĩnh máy — để đời sống chuyển động trong khung hình:** B-roll ưu tiên khung hình cố định (locked-off tableau), không gimbal xoay vòng, không whip-pan, không speed-ramp.
3. **Typography tối giản tuyệt đối:** Duy nhất một họ chữ **Condensed Serif thanh mảnh** (kiểu Apple Garamond Light), cỡ rất nhỏ (3–5% chiều cao khung), không nền, không viền đen, chỉ dùng 2 màu: trắng tinh (`#FFFFFF`) và vàng bơ (`#FFF984`).
4. **Màu ấm — sâu — kiềm chế:** Đen sâu thật (không nâng đen mờ kiểu matte), xanh lá và xanh trời bị hạ bão hòa/ngả olive để nhường sân cho tông vàng ấm, gỗ, ánh đèn nhà hàng và da rám nắng ấm.

---

## 2. Cấu trúc kể chuyện & Nhịp tổng thể

Video gom chuyến đi 2 tuần (14 ngày) theo mạch thời gian tuyến tính, chia nhịp cực kỳ kỷ luật:

### A. Intro 22 giây (Hook thị giác chuẩn sách giáo khoa)
| Mốc thời gian | Phân đoạn | Nhịp cắt & Kỹ thuật |
|---|---|---|
| `00:00 – 00:05.5` | **Main Title Montage** (6 cảnh) | Cắt cực nhanh **0,8 – 1,1 giây/cảnh khớp đúng nhịp bass/snare**. Tiêu đề lớn `New York City` / `travel` `diaries` đứng yên giữa khung; từ cảnh 4–6 dùng **Subject Mask / Rotoscope** cho chủ thể (gương tàu điện, hai người ăn sushi, người đứng trước giá quần áo) **đè lên phía trước chữ** tạo chiều sâu. |
| `00:05.5 – 00:12.0` | **Teaser tuần này** (5 cảnh) | Cắt **1,1 – 1,3 giây/cảnh** (concert, xăm hình, trà sữa, đi dạo đêm, bảng hiệu Radio City). Kèm dòng chữ nhỏ nghiêng dưới đáy: `a preview of this week's video...`. |
| `00:12.0 – 00:13.5` | **Chuyển cảnh chữ ký** | Từ khung đêm Radio City mở **mask tròn mềm (Iris Reveal)** từ tâm khung hình, hé lộ đường chân trời hoàng hôn nhìn qua kính xe kèm chữ `MONDAY` đặt chính giữa khung. |
| `00:13.5 – 00:22.1` | **Ngày 1 siêu gọn** (4 cảnh) | Hoàng hôn xe chạy → đại lộ giờ xanh → phòng khách sạn ăn room service (khung rộng cố định) → góc top-down bàn ăn (nghe rõ tiếng nói cười thật bên dưới nhạc). |
| `00:22.1 – 00:22.7` | **Dip to Black đầu tiên** | Nhạc hạ hết trong 0,6 giây đen → cắt vào âm thanh tàu điện ngầm thật và lời chào đầu tiên (`"Hi guys, we're back in New York..."`) ở `00:22.7`. |

### B. Thân bài: Vòng lặp 14 ngày & Công thức 3-nhịp cho mỗi địa điểm
- **Chuyển ngày:** Toàn video có đúng **14 lần Dip-to-Black** giữa các ngày (đo `blackdetect` đạt chuẩn đồng nhất **0,767s = 23 frame tối** ở 30fps, tương ứng hiệu ứng Dip to Black ~30 frame / 1 giây). Ngay sau mỗi lần mở đen 1 giây, tên thứ (`TUESDAY`, `WEDNESDAY`, ..., `SUNDAY`) hiện ở dưới đáy giữa khung.
- **Công thức dựng 1 địa điểm (quán ăn / cafe / shop):**
  1. **Establishing mặt tiền / bảng hiệu** (~2,5s) + gắn Location Tag 2 dòng ở dưới đáy.
  2. **Không gian bên trong / menu / quầy pha chế** (1–3 cảnh tĩnh, ~2,5s/cảnh).
  3. **Cận cảnh món ăn / top-down / hành động thử đồ** (1–3 cảnh) + có thể chèn 1 dòng phụ đề cảm xúc nhỏ (`this is bussin`, `10/10`, tên món bên cạnh đĩa).
  4. **Review ngắn khi vừa bước ra ngoài** (hai người cầm máy góc rộng đi bộ nói chuyện tự nhiên, không nhạc nền).

### C. Outro (Không nói câu "nhớ like & subscribe")
- **`32:38 – 32:46`:** Kết bất ngờ bằng một khoảnh khắc đời thường hài hước (nhảy múa trong thang máy lúc 1 giờ sáng cầm hộp đồ ăn → *"Let me out!"*).
- **`32:46 – 32:53` (6,7 giây):** Cắt thẳng sang **nền đen tuyệt đối**, một dòng chữ trắng căn giữa màn hình: `thanks so much for watching! we'll see you in the next one xx` trên nền nhạc chill.
- **`32:53 – 33:08` (15 giây):** **End Card chia đôi tối giản** — bên trái **39,2%** (`752 px`) là ảnh dọc chụp đôi phản chiếu qua kính; bên phải **60,8%** là nền màu be ấm phẳng **`#D1C2B4`** với duy nhất handle `@christineleeee` màu trắng lệch trái sát đường chia, chừa trống toàn bộ bên phải cho thẻ End Screen của YouTube.

---

## 3. Phong cách dựng & Số đo nhịp cắt

Đo trực tiếp trên toàn bộ 59.646 frame (30 fps) bằng `ffmpeg scdet` kết hợp đối chiếu mốc thoại SRT:

| Chỉ số | Đo được trong video | Quy tắc áp dụng khi dựng |
|---|---|---|
| **Tốc độ cắt trung bình toàn video** | **12,7 lần cắt/phút** (ngưỡng 16) | Nhịp vừa phải, êm, không gấp gáp |
| **Intro Montage (`0:00–0:12`)** | **0,8 – 1,2 giây/cảnh** | Cắt theo nhịp phách nhạc để tạo hook |
| **B-roll / Montage nhạc** (366 cảnh) | **Trung vị 2,53s** (IQR **2,13 – 3,07s**, TB 3,24s) | **Con số vàng: 2,2 – 3,0 giây/cảnh** (~66–90 frame ở 30fps) |
| **Talking-head / Vlog thoại** (119 cảnh) | **Trung vị 3,73s** (IQR **2,48 – 6,82s**, TB 6,75s) | Không cắt cụt từng câu; để hội thoại 2 người tự nhiên 4–8s mới chuyển góc |
| **Kiểu chuyển cảnh** | ~97% **Hard Cut**, ~3% **Dip to Black** (15 lần), 1 lần Iris Mask (`0:12`) | **Cấm** Cross Dissolve bừa bãi giữa các cảnh B-roll, **không** zoom/whip-pan/glitch |
| **Overlay đặc biệt** | 1 đoạn ngắn quay đêm (`20:24`) dùng khung viewfinder máy quay cũ (`● REC`, 4 góc trắng, pin, `@handle`) | Dùng rất tiết chế (1–2 lần/video) làm điểm nhấn thay đổi chất liệu |

---

## 4. Hệ thống Typography (Chữ)

### A. Font chữ
- **Font gốc trong video:** **Apple Garamond Light** / **ITC Garamond Light Condensed** (Regular + Italic) — đặc trưng bởi dáng chữ cao hẹp (~80% bề ngang), chân serif mảnh sắc, đuôi chữ `y` có giọt tròn, nét nghiêng thanh lịch.
- **Font thay thế hỗ trợ tiếng Việt có dấu cho DaVinci Resolve:**
  - *Đẹp & giống nhất (khuyên cài từ Google Fonts):* **Cormorant Garamond** (kéo Horizontal Scale ~0,82 trong Fusion/Text+), **EB Garamond** (Scale X ~0,82), hoặc **Playfair Display** cho Main Title.
  - *Có sẵn ngay trên máy này (Bước 7 Saturn):* **Times New Roman** (Regular & Italic, ép nhẹ độ ngang / Tracking chặt nhẹ) hoặc **Georgia**.
- **Quy tắc hiển thị:** Tuyệt đối **không khung nền (box)**, **không viền (stroke/outline)**, không hiệu ứng chữ bay nhảy (chỉ cut-in/cut-out sạch hoặc fade rất nhanh 4–6 frame). Khi nền sáng, chỉ dùng Drop Shadow cực mờ (opacity ~35–45%, blur mềm, lệch 1–2 px).

### B. Bảng thông số 7 cấp bậc chữ (đo trực tiếp trên khung 1920×1080)

| Cấp bậc | Chức năng | Kiểu chữ | Chiều cao (px / %) | `Size` ước lượng (Text+) | Vị trí `Y` (từ trên xuống) | Màu HEX / RGB (0–1) | Thời lượng |
|---|---|---|---|---|---|---|---|
| **1. Main Title** | Tiêu đề mở đầu (`New York City`) | Regular, Title Case | `177 px` (16,4%) | `~0.165` *(lưu ý vùng an toàn)* | `0.477` (giữa khung) | `#FFFFFF` `(1, 1, 1)` | 5,5s (mask sau chủ thể) |
| **2. Sub-Title Intro** | Chữ phụ nép dưới (`travel` / `diaries`) | Regular, thường | `51 px` (4,7%) | `~0.048` | `0.596` (nép trái & phải) | `#FFFFFF` `(1, 1, 1)` | 5,5s |
| **3. Day Label** | Mở ngày mới (`TUESDAY`...`SUNDAY`) | **Italic, IN HOA** | `39 px` (3,6%) | `~0.036` | `0.877` (đáy giữa) | `#FFFFFF` `(1, 1, 1)` | 3–5s sau Dip to Black |
| **4. Location Tag** | Tên quán + địa chỉ (2 dòng căn giữa) | Dòng 1: Regular (`46 px`)<br>Dòng 2: **Italic** (`33 px`) | `46 px` / `33 px` | `~0.043` / `~0.031` | `0.888` / `0.930` | `#FFFFFF` `(1, 1, 1)` | 2,5–4s trên cảnh mặt tiền |
| **5. Diary Note** | Lời kể thầm / giải thích trên B-roll | Regular, **chữ thường** | `44–50 px` (4,2%) | `~0.042` | `0.882` (đáy giữa) | `#FFFFFF` `(1, 1, 1)` | Theo độ dài câu (2,5–4s) |
| **6. Spoken Banter** | Câu nói nhỏ / đùa hài trong quán ồn | Regular, **chữ thường** | `39 px` (3,6%) | `~0.038` | `0.888` (đáy giữa) | **`#FFF984`** `(1.00, 0.976, 0.518)` | Đúng nhịp câu nói |
| **7. Food Callout** | Tên món đặt trực tiếp cạnh đĩa ăn | Regular, chữ thường | `34 px` (3,1%) | `~0.032` | Tự do cạnh vật thể | `#FFFFFF` `(1, 1, 1)` | Theo độ dài cảnh món |
| **8. Outro Card** | Câu cảm ơn trên nền đen | Regular, chữ thường | `55 px` (5,1%) | `~0.048` | `0.500` (chính giữa) | `#FFFFFF` `(1, 1, 1)` | ~6,7s |

> **Chi tiết đắt giá:** Video phân biệt rõ bằng màu sắc: **Trắng (`#FFFFFF`)** = thông tin biên tập / lời kể của nhật ký; **Vàng bơ (`#FFF984`)** = lời thoại thật / phản ứng cảm xúc bộc phát (`this is bussin`, `It's got some flavor notes in here`, `that's what you want for your birthday huh`).

---

## 5. Màu sắc & Ánh sáng (Đo bằng `tools/vectorscope.py`)

### A. Số đo trên 12 cảnh đại diện (Rec.709, mid gray chuẩn = `0.435`, skin line = `123°`)

| Cảnh | `p1 / p50 / p99` | Clip% / Crush% | Cast Shadow / Mid / Highlight (góc°, độ mạnh ×100) | Skin (góc°, lệch `123°`, chroma) | Ghi chú màu |
|---|---|---|---|---|---|
| `02_day_park_green` (Công viên) | `0.017 / 0.298 / 0.862` | `0.36% / 1.39%` | Sh `156°` 3.1 / Mid `145°` 4.5 / Hi `168°` 2.6 | `125.0°` (`+2.0°` vàng), ch 10.1 | Lá cây ngả olive ấm, Green chroma chỉ **3.9** |
| `04_skin_day_shade` (Phố râm) | `0.021 / 0.372 / 1.000` | `11.6% / 0.98%` | Sh `138°` 2.5 / Mid `177°` 2.5 / Hi `258°` 0.9 | `128.7°` (`+5.7°` vàng), ch 7.5 | Da ấm tự nhiên, bóng hơi ấm, Cyan trời nhẹ (`4.9`) |
| `03_skin_day_sun` (Nắng gắt, vlog cam) | `0.066 / 0.753 / 1.000` | `24.3% / 0.0%` | Sh `139°` 2.0 / Mid `139°` 7.7 / Hi `161°` 3.2 | `132.7°` (`+9.7°` vàng), ch 8.3 | Máy vlog nhỏ auto-exposure để sáng mặt, chấp nhận cháy trời |
| `05_indoor_cafe_warm` (Cafe ấm) | `0.009 / 0.171 / 0.666` | `0.0% / 5.66%` | Sh `128°` 9.1 / Mid `139°` 11.1 / Hi `138°` 15.5 | `132.9°` (`+9.9°`), ch 11.6 | Moody tối, giữ nguyên ánh đèn cam gỗ ấm, không kéo trắng lạnh |
| `06_indoor_candle_food` (Đèn nến) | `0.011 / 0.068 / 0.951` | `1.48% / 5.06%` | Sh `118°` 10.0 / Mid `137°` 22.3 / Hi `158°` 17.0 | `130.0°` (`+7.0°`), ch 17.3 | Tương phản mạnh, giữ nguyên sắc cam/đỏ đèn nến |
| `08_subway_platform` (Tàu điện) | `0.047 / 0.346 / 0.618` | `0.03% / 0.0%` | Sh `137°` 2.2 / Mid `155°` 4.8 / Hi `173°` 1.4 | `140.7°` (`+17.7°`), ch 8.2 | Gạch tàu điện vàng ấm cổ điển, không ép WB về trắng tinh |
| `11_indoor_shop` (Boutique) | `0.012 / 0.229 / 0.814` | `0.02% / 4.58%` | Sh `139°` 1.3 / Mid `151°` 3.2 / Hi `168°` 2.5 | `126.9°` (`+3.9°`), ch 8.9 | Sạch, trung tính ấm, highlight hạ êm ở `0.814` |
| `09_night_neon_pizza` (Đêm Soho) | `0.040 / 0.342 / 0.960` | `1.05% / 0.40%` | Sh `145°` 3.0 / Mid `304°` 1.1 (Cyan) / Hi `161°` 9.8 | — | Tách ấm/lạnh tự nhiên: đèn đường vàng vs bầu trời xanh lam |
| `12_blue_hour_city` (Giờ xanh) | `0.000 / 0.086 / 0.821` | `0.47% / 33.1%` | Sh `308°` 1.2 (Cyan) / Mid `175°` 2.8 / Hi `161°` 13.3 | — | Bóng đêm xanh lạnh nhẹ, đèn taxi/cửa hàng vàng ấm |
| `12_skyline_day` (Trời rộng) | `0.039 / 0.378 / 1.000` | `6.05% / 0.17%` | Sh `252°` 2.1 / Mid `192°` 3.1 / Hi `292°` 0.7 | — | Trời & cây đều dịu (Green ch `4.0`, Cyan `4.8`, Blue `4.4`) |

### B. Công thức tái tạo màu trên cây 17 node của Saturn (Bước 6)
Phong cách màu này tương thích rất tốt với `library/color-styles/cinematic-4-level/`:
- **Biến thể gần nhất:** `soft` cho cảnh ban ngày / quán sáng (giữ da ấm, highlight ấm nhẹ mà không nhuộm vàng cả bầu trời), `look` cho cảnh tối / nhà hàng đèn nến; **tắt node 16 Film Grain**.
- **Tầng 1 (Ánh sáng — Node 3–6):**
  - Đặt `p50` thấp hơn chuẩn trung tính một chút: ban ngày quanh **`0.30 – 0.38`**, nội thất/cafe **`0.17 – 0.25`** (tạo cảm giác dày, sang, không bị "bạc sáng").
  - **Không nâng đáy đen** (`p0.5` giữ ở `0.00 – 0.015`, để bóng tối sâu sạch).
  - Highlight roll-off êm (Node 11 Soft Clip): giữ `p99` khoảng `0.82 – 0.90` trên máy chính.
- **Tầng 2 (Thứ bậc màu — Node 12–14):**
  - **Hue vs Sat & Hue vs Hue (Node 12):** Kéo **Green** ngả nhẹ về phía vàng/olive và hạ saturation của Green & Cyan/Blue xuống (mục tiêu chroma `~4–5`) để cảnh phố/công viên trông "tạp chí" thay vì gắt kiểu video du lịch thông thường.
  - **Lum vs Sat (Node 13):** Hạ mạnh bão hòa ở vùng sáng cực cao (`luma > 0.85` chỉ còn saturation `0.02–0.06` để trắng sạch/kem mịn), giữ độ đậm màu ở vùng lower-midtone (`0.15–0.35`).
  - **Color Slice (Node 14):** Giữ/tăng nhẹ density của nhóm **Skin / Yellow / Red** (taxi, gạch đỏ, đồ ăn, da) để làm điểm nhấn thị giác duy nhất.
- **Tầng 3 (Toning — Node 9–10):**
  - **Cân bằng trắng ấm có chủ đích:** Không khử hết màu vàng của ánh đèn nhà hàng hay tàu điện — giữ nhiệt độ màu ấm nhẹ để da nằm ở **`+2° đến +8°` lệch vàng so với trục 123°**.
  - **Không ép Teal & Orange giả tạo vào ban ngày:** Chỉ tách Shadow Cyan (`~305°`) vs Highlight Amber (`~160°`) cho các cảnh giờ xanh/đêm.
- **Texture (Node 15–16):** Tắt grain (hoặc cực nhỏ không thấy rõ); nếu muốn ánh đèn đêm nở nhẹ như lens trong video, chỉ dùng một chút Glow/Bloom rất nhẹ ở highlight cực cao.

---

## 6. Âm thanh, Nhạc nền & Sound Design

Đo bằng `ffmpeg ebur128` toàn video + đối chiếu các đoạn thoại/B-roll:

| Thông số | Số đo | Ý nghĩa & Cách áp dụng |
|---|---|---|
| **Integrated Loudness** | **`-19.1 LUFS`** | Mềm mại, dễ nghe (nhẹ hơn mức YouTube -14 LUFS, tránh cảm giác gào/nén gắt) |
| **Loudness Range (LRA)** | **`8.5 LU`** | Độ động rộng tự nhiên giữa lúc nói chuyện và lúc trầm lắng |
| **Thoại (Speech median)** | **`-18.0 LUFS`** (p90 `-14.2`) | Rõ, ấm, gần mic (cầm mic cài áo không dây nhỏ khi quay ngoài phố/tàu điện) |
| **B-roll / Nhạc (Non-speech median)** | **`-21.6 LUFS`** (p90 `-19.2`) | Nhạc nền **thấp hơn thoại ~3,6 dB**, dịu tai |

### 4 quy tắc âm thanh bắt buộc để ra đúng "chất"
1. **Giữ sống tiếng môi trường (Nat Sound) dưới lớp nhạc B-roll:** Không tắt tiếng gốc của clip B-roll! Giữ tiếng còi xe, tiếng ly tách quán cafe, tiếng chim/người ở công viên, tiếng nói cười nhỏ ở mức **`-12 đến -18 dB`** bên dưới nhạc nền — đây là bí quyết số 1 tạo cảm giác chân thực, điện ảnh.
2. **Thể loại nhạc:** **Chill Neo-Soul / Lo-Fi Jazz-Funk / Instrumental Rhodes & Warm Bass (~90–100 BPM)**, có tiết tấu groove nhẹ nhàng, sang, không EDM, không nhạc ukulele vlog vui nhộn kiểu cũ.
3. **Không nhạc nền khi đang Talking-head:** Khi chuyển sang cảnh 2 người nói chuyện (đặc biệt sau Dip to Black), nhạc fade sạch để lại giọng nói + âm thanh đường phố mộc.
4. **Zero SFX thừa:** Không tiếng *whoosh* chuyển cảnh, không tiếng *pop* hiện chữ, không tiếng *click* máy ảnh.

---

## 7. Ngôn ngữ hình ảnh & Đạo diễn cảnh quay

- **2 hệ máy bổ trợ nhau:**
  - *Máy chính (Full-frame + lens 24–35mm/50mm):* Quay toàn bộ B-roll thẩm mỹ, đồ ăn, kiến trúc, khung tĩnh rộng — độ sâu trường ảnh mịn, dynamic range tốt, gần như không cháy sáng.
  - *Máy vlog gọn góc rộng:* Quay 2 người vừa đi vừa nói chuyện (two-shot sát mặt, năng lượng gần gũi như bạn bè đi cùng).
- **5 kiểu khung hình lặp lại xuyên suốt (Signature Shots):**
  1. **Locked-off Wide Tableau:** Đặt máy cố định trên bàn/ghế/tripod rồi 2 người bước vào ngồi ăn hoặc trò chuyện (bàn room service `00:16`, ghế tàu điện `FIFTH AVE.` `00:24`, bậc thềm ăn kem `01:58`, bàn ăn sáng ngược sáng trước cửa sổ `04:58`).
  2. **Overhead Flatlay (90° top-down):** Quay thẳng từ trên xuống mâm đồ ăn có bàn tay gắp/cắt thức ăn (`00:20`, `02:12`, `03:24`).
  3. **Storefront Establishing:** Đứng đối diện thẳng mặt tiền/biển hiệu quán, giữ tĩnh ~2,5s, chờ người đi bộ lướt qua.
  4. **Mirror / Reflection / Fitting Room:** Quay qua gương thử đồ, gương lồi tàu điện ngầm, kính cửa hàng tạo chiều sâu và góc nhìn kín đáo.
  5. **Detail Micro-moments:** Bóng đổ hai người trên vỉa hè (`10:00`), đồng hồ treo tường (`15:00`), chú chó ngồi trên ghế đá (`01:44`), người cho bồ câu ăn (`01:52`) — xen kẽ giữa các quán ăn để video có "hơi thở thành phố" chứ không thành danh sách review đồ ăn khô khan.

---

## 8. Áp dụng nhanh vào quy trình `/edit` của Saturn

| Bước Saturn | Áp dụng phong cách NYC Diaries |
|---|---|
| **Bước 3 (Chọn cảnh)** | Ưu tiên clip tĩnh/ít rung, cảnh mặt tiền quán, cận món ăn có chuyển động tay, khoảnh khắc đời thường thành phố; chọn đủ 6 cảnh đẹp nhất (có chủ thể rõ để mask) cho 5,5s Intro. |
| **Bước 4 (Nhạc)** | Chọn nhạc Neo-Soul / Lo-Fi Jazz / R&B instrumental ~90–100 BPM; tránh nhạc beat dồn dập hoặc drop mạnh. |
| **Bước 5 (Dựng & Sound)** | B-roll cắt **2,2–3,0s/cảnh** (hard cut), thoại để thở **4–8s**. Phân tách ngày/chương bằng **Dip to Black 30 frame**. **Giữ tiếng gốc (nat sound)** của clip B-roll trộn nhỏ dưới nhạc (`prep_audio.py` hạ gain `-14` đến `-18 dB`), không thêm SFX whoosh. |
| **Bước 6 (Màu)** | Áp `cinematic-4-level` biến thể `soft` (ngày) / `look` (tối), tắt Film Grain. Kéo `p50` xuống `0.30–0.38` (ngày) / `0.18–0.25` (nội thất), hạ bão hòa Green & Blue ở Node 12/14, giữ da `+2° đến +8°` ấm vàng. |
| **Bước 7 (Typography)** | Dùng `Cormorant Garamond` / `Times New Roman` ép ngang nhẹ (`~0.82x`). Size rất nhỏ (`0.031–0.048`), đặt đáy khung (`Y ≈ 0.88–0.93`), không box/stroke. Trắng `#FFFFFF` cho ngày/địa chỉ/ghi chú; vàng `#FFF984` cho lời thoại hài. Làm riêng Intro Title có rotoscope/Magic Mask trong Fusion nếu cần. |
| **Bước 8 (Xuất)** | Đặt Mark In/Out kèm đoạn Black Card cảm ơn (~6s) + Split End Card màu `#D1C2B4` (~15s). Normalize audio tổng quanh `-18` đến `-16 LUFS` (giữ chênh lệch thoại lớn hơn nhạc ~3,5–4 dB). |
