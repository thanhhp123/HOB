# Bước 4: Nhạc và nhịp

Claude không nghe được nhạc. Claude đo tempo, năng lượng theo thời gian, độ tin cậy của beat rồi so với brief và độ dài selects. Editor phải tự nghe và chốt. Chỉ dùng nhạc editor có quyền sử dụng.

## Plan
Đo nhạc chỉ đọc file nên chạy trước khi viết plan. Plan chính là đề xuất ở mục dưới: 3 bài, các kiểu nhịp, đoạn nhạc sẽ dùng, số cut dự kiến. Editor nghe rồi duyệt.

## Claude đề xuất
1. Editor đặt nhạc vào `library/music`. Nếu thư mục trống, hỏi nguồn nhạc.
2. Nếu `library/music/_index.json` chưa có hoặc thiếu bài, chạy nền với timeout: `PY tools/analyze_music.py library/music --out library/music/_index.json`. Khoảng 10 đến 30 giây mỗi bài.
3. Đề xuất 3 bài, mỗi bài nêu: BPM, độ dài, đoạn năng lượng cao, đoạn nào hợp với selects, và lý do dựa trên số đo. Tên bài chỉ là gợi ý, không phải bằng chứng về mood.
4. Đề xuất 2 hoặc 3 kiểu nhịp, ví dụ:
   - `phrase`: cắt mỗi câu nhạc, chậm, hợp cinematic.
   - `bar`: cắt mỗi ô nhịp, vừa, hợp travel và lifestyle.
   - `beat`: cắt từng phách, nhanh, chỉ dùng cho đoạn cao trào ngắn.

## Tôi tự làm
Editor chỉ định bài và nhịp. Claude chỉ đo.

## Không dùng nhạc
Nếu editor nói chưa cần nhạc, plan chỉ ghi quyết định đó, độ dài từng cảnh sẽ theo `in_seconds` và `out_seconds`, và việc bước 8 sẽ dùng `--no-audio`. Sau khi duyệt, ghi `state.py note` rồi `state.py success 4`. Không tạo `music.wav` hay `cuts.json`.

## Sau khi chốt
1. Dùng đoạn nhạc đã chọn: `PY tools/prep_audio.py <bài> duAn/<tên>/audio/music.wav --start S --length L --fade-out 2`.
2. Tính điểm cắt: `PY tools/analyze_music.py duAn/<tên>/audio/music.wav --cuts --fps 30 --mode bar --min-shot 1.0 --out duAn/<tên>/audio/cuts.json`.
3. Nếu độ tin cậy không phải `high`, báo editor. Downbeat là suy luận: nếu cắt nghe sớm một phách, chạy lại với `--beat-offset 1`.

Xong khi: có `music.wav` và `cuts.json`, số cut đủ cho số cảnh dự định.
