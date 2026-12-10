Viết nháp brief cho một video từ contact sheet của footage. Editor sẽ sửa bản nháp này, nên chỉ nêu những gì thấy được trên ảnh.

## Đầu vào
- Số đo và contact sheet: {scan} (chỉ đọc mục có `name` thuộc danh sách dưới)
- Clip được giao ({count} trong {total} clip của dự án, lấy rải đều): {clips}
- Editor đã cho biết: {notes}

## Cách xem
1. Với mỗi clip, mở ảnh `sheet`. Ô thứ i, đọc từ trái sang phải, từ trên xuống dưới, ứng với thời điểm `cell_times[i]` (giây). Mỗi hàng có `sheet_columns` ô.
2. Bạn chỉ thấy khung hình rời. Không kết luận về âm thanh, nhạc, cảm xúc hay chuyển động mượt.
3. Không bịa tên người, tên địa danh hay thương hiệu nếu không đọc được rõ trên ảnh.

## Kết quả
Ghi đúng một file: `{out}`. Không sửa file nào khác. Nội dung là một JSON object:

```json
{{
  "summary": "<2-4 câu tiếng Việt: footage quay gì, ở đâu, lúc nào>",
  "subjects": ["<chủ thể chính, vài từ>"],
  "locations": ["<địa điểm, vài từ>"],
  "time_of_day": ["day|golden|blue|night|indoor"],
  "story_options": [
    {{"title": "<tên hướng kể, vài từ>", "outline": "<2-3 câu: mở, thân, kết>",
      "clips": ["<name của clip tiêu biểu cho hướng này>"]}}
  ],
  "standout_clips": [{{"name": "<name>", "why": "<một câu>"}}],
  "problem_clips": [{{"name": "<name>", "why": "<lỗi thấy được: tối, nhòe, rung, che ống kính...>"}}],
  "questions": ["<câu hỏi cho editor mà ảnh không trả lời được: độ dài, nền tảng, nhân vật chính...>"]
}}
```

Quy tắc:
- `story_options` có 2 đến 3 hướng khác nhau thật sự, mỗi hướng dẫn tên clip có thật trong danh sách.
- `standout_clips` từ 3 đến 8 clip. `problem_clips` có thể rỗng.
- `time_of_day` chỉ nhận đúng các giá trị liệt kê.
- `questions` từ 1 đến 5 câu. Điều editor đã cho biết thì không hỏi lại.

## Xong khi
File `{out}` là JSON hợp lệ, đúng mẫu trên. Tự kiểm bằng lệnh sau, phải in `OK`:
`{check}`
Báo lại trong 5 dòng: số clip đã xem, các hướng kể, và câu hỏi quan trọng nhất cho editor.
