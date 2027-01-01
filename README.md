# Game Trainer (game offline, Windows)

## Tải và chạy
Vào mục **[Releases](https://github.com/truongnhatdangkhoa-ai/cheat-game/releases/latest)**, tải `GameTrainer.exe`, bấm đúp là chạy (không cần Python).
Nếu mã cheat không ăn, thử tắt Unikey hoặc chuyển sang E.

App tự báo khi có bản mới, bấm **Cập nhật ngay** là tự tải, kiểm tra SHA-256, thay file và mở lại. Cần để repo công khai thì app mới xem được bản mới.

## Chạy từ mã nguồn
Cài Python 3.9+ (tick "Add Python to PATH") rồi bấm đúp `Chay_Trainer.bat`.
Tự tạo file exe: bấm đúp `build_exe.bat`, kết quả ở `dist\GameTrainer.exe`.

## Phát hành bản mới
Tăng `VERSION` trong `version.py`, sửa `docs/RELEASE_NOTES.md`, đẩy lên nhánh `kho-anan`. GitHub Actions tự build,
chạy thử file `.exe` trên Windows (`selftest.py`), đạt thì tạo Release `vX.Y.Z`.

## Cách dùng trong game
1. Mở app một lần rồi vào game. Nhấn **Insert** để mở bảng cheat (đổi được phím ở cuối cửa sổ app).
2. Chọn bằng **mũi tên** (trái/phải để đổi nhóm) hoặc **chuột**, rồi **Enter** hoặc **bấm chuột** để chạy. **Esc** để đóng.

App tự nhận ra game đang chơi để hiện đúng danh sách. Bảng không giành cửa sổ của game.
Game phải ở chế độ **Windowed hoặc Borderless**; Fullscreen độc quyền sẽ che mất bảng.

## Các tab
- **GTA Vice City**: mở game, vào màn chơi, chọn mã trong danh sách (có ô tìm kiếm, ~60 mã) rồi bấm Gõ mã, hoặc `Ctrl+Shift+1..8` cho 8 mã hay dùng.
  Tool tự focus cửa sổ game và gõ mã cheat có sẵn của game.
- **Cossacks**: chỉ cho chơi đơn/skirmish. Bấm nút, tool tự bấm Enter, gõ mã, bấm Enter.
  Mã: `money`, `supervizor`, `izmena`, `multitvar`, `www`, `VICTORY` (nguồn: các trang cheat công khai,
  một số bản có thể khác). Nếu tool báo không thấy game, xem tên exe ở tab Dò giá trị
  rồi thêm vào `profiles.COSSACKS["processes"]`.
- **Red Alert 2**: dò số credits hiển thị trong bộ nhớ rồi Ghi hoặc Giữ cố định (tiền vô hạn). Chỉ cho chơi đơn.
  Chưa có xây tức thì / hiện bản đồ (cần địa chỉ riêng theo phiên bản).
- **Left 4 Dead 2 / Left 4 Dead**: chọn màn, độ khó, bấm **CHƠI NGAY CÓ CHEAT**. App ghi phím vào cfg rồi mở game thẳng vào trận
  offline với bot. Game đang mở sẵn thì bấm **Chép lệnh** và dán vào console (`~`).
  App luôn mở game với `-insecure` và `sv_lan 1` để không dính server có VAC.
  Muốn gỡ phím: gõ console `exec trainer_l4d2_off` (hoặc `exec trainer_l4d_off`). Danh sách lệnh nằm trong `l4d.py`.
- **Dò giá trị** (kiểu Cheat Engine): tìm và sửa tiền, máu, đạn, điểm... trong game offline 32-bit và 64-bit.
  1. Trong game nhấn phím mở bảng, chọn nhóm "Dò giá trị" -> "Dò số mới", gõ số đang hiện.
  2. Làm số đó đổi, rồi "Lọc: nhập số bây giờ". Lặp lại tới khi còn vài kết quả.
  3. Chọn "ĐỔI kết quả thành..." hoặc "GIỮ CỐ ĐỊNH ở số...".
  Thanh máu không có số: dùng "Dò khi chưa biết số" rồi lọc đã tăng / đã giảm / không đổi.
  Giá trị đã lưu được nhớ theo từng game; dòng nào ghi "cần dò lại" là địa chỉ tạm, đổi mỗi lần mở game.
  Không hỗ trợ game có chống gian lận và Left 4 Dead (có VAC, dùng lệnh có sẵn).

## Thêm game mới
Thêm một profile vào `profiles.py` (tên tiến trình + cheat code hoặc lệnh).

## Lưu ý
- Không dùng khi chơi online / có người khác. Game dùng anti-cheat (VAC...)
  sẽ ban tài khoản.
- Một số bản crack/patch của GTA VC đổi tên exe: thêm tên đó vào
  `profiles.GTA_VC["processes"]`.

## Nhật ký
Tool ghi `trainer.log` cạnh `trainer.py` mỗi lần gõ cheat (cho biết game/focus lúc đó). Gửi file này khi gặp lỗi.
