---
name: edit
description: Chạy hoặc tiếp tục luồng edit video 8 bước trong DaVinci Resolve (import, proxy, chọn cảnh, nhạc, dựng, màu, chữ, xuất). Dùng khi người dùng muốn bắt đầu dựng video, tiếp tục dự án, hoặc gõ /edit.
---

# Luồng edit video

## Mở đầu
1. Chạy `PY tools/state.py show` (PY được định nghĩa trong CLAUDE.md).
2. Nếu chưa có dự án, sang bước 1. Nếu đã có, báo tiến độ trong 2 đến 3 dòng và tiếp tục bước hiện tại.
3. Chỉ đọc file của bước hiện tại trong `stages/`. Không đọc trước các bước sau.

| Bước | File | Cách chạy |
|---|---|---|
| 1. Import | `stages/1-ingest.md` | Tự động |
| 2. Proxy | `stages/2-proxy.md` | Tự động |
| 3. Chọn cảnh | `stages/3-selects.md` | Plan, duyệt, làm |
| 4. Nhạc và nhịp | `stages/4-music.md` | Plan, duyệt, làm |
| 5. Dựng và âm thanh | `stages/5-assemble.md` | Plan, duyệt, làm |
| 6. Màu | `stages/6-color.md` | Plan, duyệt, làm |
| 7. Chữ | `stages/7-typography.md` | Plan, duyệt, làm |
| 8. Xuất | `stages/8-export.md` | Plan, duyệt, làm |

Các bước chạy đúng thứ tự. `state.py` từ chối thao tác trên bước khác bước hiện tại, và không có lệnh nào để bỏ qua bước.

## Bước 1 và 2: tự động
Editor chỉ cần đưa thư mục video. Claude làm liền hai bước, không hỏi thêm và không dừng giữa chúng, trừ khi có lỗi cần editor quyết định.

## Từ bước 3: plan, duyệt, làm, success
1. **Chọn cách làm** (bước 3 đến 7): hỏi bằng AskUserQuestion, rồi `PY tools/state.py choose <bước> ai|manual`.
   - **Claude đề xuất**: Claude đo đạc và đưa phương án, editor chốt.
   - **Tôi tự làm**: editor làm trong Resolve, Claude đọc kết quả rồi đi tiếp.
2. **Viết plan** vào `duAn/<tên>/plans/<bước>-<tên bước>.md`, theo tên mà `state.py show` in ra. Gồm:
   - Mục tiêu và đầu vào, với số liệu thật của dự án.
   - Từng việc Claude sẽ làm, theo thứ tự, và việc editor phải làm.
   - File và timeline sẽ tạo. Những gì sẽ thay đổi trong Resolve.
   - Rủi ro, giới hạn, và tiêu chí success đo được.

   Mục "Plan" trong file của bước nêu nội dung riêng. Trước khi duyệt chỉ được đọc và đo, không ghi gì vào Resolve.
3. **Xin duyệt**: `PY tools/state.py plan <bước>`, tóm tắt plan và hỏi bằng AskUserQuestion: Duyệt / Sửa plan. Sửa thì viết lại và chạy `state.py plan` lần nữa. Duyệt thì chạy `PY tools/state.py approve <bước>`.
4. **Làm** đúng plan. Nếu phải đổi hướng, dừng lại, sửa plan và xin duyệt lại.
5. **Đánh dấu success**: kiểm tra theo mục "Xong khi", rồi `PY tools/state.py success <bước> "<tóm tắt một dòng>"`. Chưa đạt thì không đánh dấu.
6. Dừng lại, báo kết quả, kèm nhắc nhở ở mục dưới. Không tự chạy sang bước sau.

Ghi quyết định sáng tạo: `PY tools/state.py note "<quyết định>"`.

## Nhắc /compact và /clear
Claude không tự chạy được hai lệnh này, nên phải nhắc editor bằng một dòng cuối tin nhắn:
- **Vừa success một bước từ bước 3 trở đi:** "Gõ `/clear` rồi `/edit` để sang bước sau". Tiến độ đã nằm trong `state.json`, nên không mất gì.
- **Hook báo context nặng khi đang giữa bước:** "Gõ `/compact`".

Hook cũng tự hiện nhắc nhở cho editor ở cuối lượt, và tự nạp lại tiến độ sau `/clear` hoặc `/compact`.

## Đo token
Hook Stop đếm token mỗi lượt vào `duAn/<tên>/tokens.json`, xếp theo bước đang chạy, và hiện một dòng "Token lượt này" cho editor. `state.py show` có tổng token sau mỗi bước. Bảng đầy đủ: `PY tools/tokens.py report`. Phiên bảo trì không thuộc dự án thì loại ra bằng `PY tools/tokens.py ignore <session_id>`.

## Làm cùng Orca
Việc xem nhiều khung hình giao cho worker Orca chạy Antigravity `gemini-4-neon-high`, qua `tools/orca.py --kind <loại>`:

| Loại | Bước | Việc |
|---|---|---|
| `log` (mặc định) | 3 | log cảnh, chấm điểm, chọn đoạn |
| `brief` | 3 | nháp brief khi editor chưa rõ nội dung |
| `frames` | 6 | soát frame xuất ra có đúng clip |
| `titles` | 7 | soát chữ trên frame đã render |
| `qc` | 8 | soát frame QC của video cuối |

Orca làm, Claude review bằng máy kiểm (`tools/review_log.py` cho log, `tools/review_orca.py` cho các loại còn lại) và xem mẫu, phản biện tối đa 2 vòng, sau đó Claude tự sửa. `start` dừng khi hạn mức Antigravity từ 80% trở lên: hỏi editor trước khi thêm `--force`. Quyết định sáng tạo vẫn thuộc editor: kết quả của Orca chỉ là đề xuất như của Claude.

## Giữ context gọn
- Việc đọc nhiều ảnh giao cho Orca. Dự phòng là subagent `footage-scout`.
- Không in lại JSON lớn. Ghi ra file trong `duAn/<tên>/` và chỉ tóm tắt.

## Kết thúc dự án
Khi bước 8 success, báo đường dẫn video cuối và nhắc editor gõ `/ket-thuc` để xóa thư mục dự án và tạo phiên mới. Skill này chỉ editor mới gọi được.
