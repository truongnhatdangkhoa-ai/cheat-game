**Tải `GameTrainer.exe` ở mục Assets bên dưới, bấm đúp là chạy.** Không cần cài Python. Windows sẽ hỏi quyền Administrator, chọn Yes.

**Có gì mới ở 1.5.0: tự cập nhật**
- Mở app là tự xem có bản mới hay không. Có thì hiện thanh xanh ở trên cùng, bấm **Cập nhật ngay** là xong, app tự mở lại.
- Cài đặt, phím và giá trị đã lưu vẫn giữ nguyên.
- File tải về được kiểm tra mã SHA-256, sai là không thay.
- Từ bản này trở đi không cần vào GitHub tải nữa.

**Từ 1.4.0: nạp mã Vice City nhanh, đang chạy vẫn cheat được**
- Mã đầu tiên mất khoảng một giây để app làm quen với game, các mã sau chạy gần như tức thì.
- Đang giữ hoặc nhấn phím di chuyển vẫn kích hoạt được mã. Nạp xong nhân vật đi tiếp bình thường.
- Sửa lỗi mã dài như trực thăng có thể gõ nhầm sang Windows và mở chương trình khác: game không ở phía trước thì app ngừng ngay, phím Windows/Alt được vô hiệu trong lúc nạp.
- Cossacks cũng không còn bị phím khác chen vào lúc gõ mã.
- Sửa cửa sổ app cao quá màn hình, che mất dòng chọn phím mở bảng.

**Từ 1.3.0: Dò giá trị (kiểu Cheat Engine)**
- Tìm và sửa tiền, máu, đạn, điểm... trong game offline, cả 32-bit lẫn 64-bit.
- Làm hết trong bảng Insert, gõ số ngay trên game: dò số, lọc, đổi giá trị, giữ cố định.
- Dò được cả khi chưa biết số (thanh máu), lọc theo đã tăng / đã giảm / không đổi, có hoàn tác.
- Hỗ trợ số nguyên 1/2/4/8 byte, số thực và số thực kép. Chế độ Tự động dò các kiểu hay gặp cùng lúc.
- Lưu danh sách giá trị theo từng game.
- Không hỗ trợ game có phần mềm chống gian lận.

**Cách dùng (từ 1.2.0)**
1. Mở app một lần, vào game rồi nhấn **Insert** để hiện bảng cheat.
2. Chọn bằng **mũi tên** hoặc **chuột**, nhấn **Enter** hoặc **bấm chuột** để chạy. Trái/phải để đổi nhóm, Esc để đóng.

App tự nhận ra game đang chơi (GTA Vice City, Left 4 Dead 2, Left 4 Dead, Cossacks, Red Alert 2). Đổi phím mở bảng ở cuối cửa sổ app. Bảng không giành cửa sổ của game nên tránh được lỗi bị đẩy ra desktop.

**Từ 1.1.0: Left 4 Dead 2**
- Nút **CHƠI NGAY CÓ CHEAT**: chọn màn và độ khó, app tự mở game thẳng vào trận offline với bot, cheat và phím đã sẵn sàng.
- Hơn 30 lệnh cho L4D2: bộ đồ nhanh (F7), M60, súng phóng lựu, đạn nổ, đạn cháy, lọ mật Boomer, máy sốc tim, kéo cả đội về chỗ mình...
- Một phím bật/tắt bất tử (F5) và đạn vô hạn (F9), có báo trong khung chat.
- App nhớ phím và màn đã chọn, tự tìm game ở mọi ổ đĩa có thư viện Steam.
- Sửa lỗi gán phím Numpad bị nhận nhầm thành hàng số 1 đến 9.
- Left 4 Dead 1 cũng có nút chơi nhanh.

Để game ở chế độ Windowed hoặc Borderless. Nếu mã không ăn, thử tắt Unikey hoặc chuyển sang E.

Chỉ dùng cho game offline / chơi đơn. App mở game với `-insecure` để không vào được server có VAC. Muốn chơi online bình thường thì tắt game rồi mở lại từ Steam.

File chưa có chữ ký số nên SmartScreen có thể cảnh báo. Có thể đối chiếu file tải về với mã SHA-256 trong `GameTrainer.exe.sha256`.
