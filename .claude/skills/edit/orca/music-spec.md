Tìm nhạc nền có giấy phép rõ ràng cho một video ngắn. Editor sẽ tự nghe và chốt, nên chỉ ghi những gì trang nguồn cho biết, không đoán cảm xúc của bài.

## Đầu vào
- Brief của video: {brief} (đọc trước, nhất là nội dung, nhịp kể và độ dài)
- Độ dài video: {length} giây. Bài có thể dài hơn, editor sẽ cắt một đoạn.
- Editor đã cho biết: {notes}
- Thư mục tải nhạc về: {files}

## Cách tìm
1. Chỉ lấy nhạc từ nguồn có giấy phép cho phép dùng trong video: Pixabay Music, YouTube Audio Library, Free Music Archive (chỉ bài CC0 hoặc CC-BY), Incompetech, hoặc nguồn khác ghi rõ giấy phép trên trang của bài. Không lấy bài thương mại, không tải từ trang rip nhạc hay chuyển YouTube sang mp3.
2. Tìm theo mô tả, thể loại, nhạc cụ và tag mà trang nguồn ghi, khớp với brief. Ưu tiên bài có đoạn hay nằm trong 60 giây đầu hoặc có bản ngắn.
3. Chọn 4 đến 6 bài khác nhau thật sự (khác thể loại, nhạc cụ hoặc tempo), không lấy nhiều bài của cùng một nghệ sĩ.
4. Tải bằng nút tải chính thức của trang, lưu thẳng vào `{files}`, tên file ngắn không dấu, ví dụ `pixabay_golden_hour.mp3`. Bài cần đăng nhập mới tải được thì để `file` là null.
5. Nếu không truy cập được web, dừng lại và báo ngay, không bịa bài.

## Kết quả
Ghi đúng một file: `{out}`. Không sửa file nào khác ngoài file đó và các file nhạc tải về. Nội dung là một JSON object:

```json
{{
  "candidates": [
    {{
      "title": "<tên bài trên trang nguồn>",
      "artist": "<nghệ sĩ>",
      "url": "<link trang của bài>",
      "license": "pixabay|cc0|cc-by|youtube-audio-library|other",
      "attribution": "<dòng ghi công bắt buộc, hoặc điều kiện giấy phép; null nếu không cần>",
      "duration_s": 0,
      "bpm": null,
      "file": "<đường dẫn tuyệt đối trong {files}, hoặc null>",
      "section_hint": "<đoạn nào trang nguồn hoặc waveform gợi ý là hợp, ví dụ 0:30-0:50; ghi 'không rõ' nếu không có>",
      "why": "<1-2 câu: vì sao hợp brief, dựa trên mô tả/tag/thể loại của trang nguồn>"
    }}
  ],
  "search_notes": "<1-3 câu: đã tìm ở đâu, bằng từ khóa gì>"
}}
```

Quy tắc:
- `license` chỉ nhận đúng các giá trị liệt kê. `cc-by` và `other` phải có `attribution`.
- `bpm` chỉ ghi khi trang nguồn ghi, nếu không thì null. `duration_s` là số giây.
- Ít nhất 3 bài phải có `file` tải về được.

## Xong khi
File `{out}` là JSON hợp lệ, đúng mẫu trên. Tự kiểm bằng lệnh sau, phải in `OK`:
`{check}`
Báo lại trong 5 dòng: số bài, số bài đã tải, nguồn đã dùng, và bài nào cần editor tự đọc giấy phép.
