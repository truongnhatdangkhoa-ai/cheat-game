"""Game Trainer - công cụ cheat nhiều game OFFLINE (Windows).

Chạy:  python trainer.py   (nên chạy bằng quyền Administrator)
"""
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import profiles
import winapi
from version import VERSION

HOTKEY_VKS = [0x31 + i for i in range(9)]  # phím 1..9, dùng với Ctrl+Shift

# ---- đổi tên phím của tkinter (keysym) sang tên phím của game Source ----
_KEYSYM_MAP = {
    "KP_0": "KP_INS", "KP_Insert": "KP_INS",
    "KP_1": "KP_END", "KP_End": "KP_END",
    "KP_2": "KP_DOWNARROW", "KP_Down": "KP_DOWNARROW",
    "KP_3": "KP_PGDN", "KP_Next": "KP_PGDN",
    "KP_4": "KP_LEFTARROW", "KP_Left": "KP_LEFTARROW",
    "KP_5": "KP_5", "KP_Begin": "KP_5",
    "KP_6": "KP_RIGHTARROW", "KP_Right": "KP_RIGHTARROW",
    "KP_7": "KP_HOME", "KP_Home": "KP_HOME",
    "KP_8": "KP_UPARROW", "KP_Up": "KP_UPARROW",
    "KP_9": "KP_PGUP", "KP_Prior": "KP_PGUP",
    "KP_Decimal": "KP_DEL", "KP_Delete": "KP_DEL",
    "KP_Add": "KP_PLUS", "KP_Subtract": "KP_MINUS",
    "KP_Multiply": "KP_MULTIPLY", "KP_Divide": "KP_SLASH",
    "KP_Enter": "KP_ENTER",
    "Insert": "INS", "Delete": "DEL", "Home": "HOME", "End": "END",
    "Prior": "PGUP", "Next": "PGDN",
    "Up": "UPARROW", "Down": "DOWNARROW",
    "Left": "LEFTARROW", "Right": "RIGHTARROW",
    "space": "SPACE", "Tab": "TAB", "BackSpace": "BACKSPACE",
    "Return": "ENTER", "Caps_Lock": "CAPSLOCK",
}
_IGNORED = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
            "Meta_L", "Meta_R", "Super_L", "Super_R", "Num_Lock",
            "Scroll_Lock", "Win_L", "Win_R"}


def keysym_to_source(keysym):
    """Trả về tên phím Source, '' nếu phải xóa (Esc), None nếu bỏ qua."""
    if keysym in _IGNORED:
        return None
    if keysym == "Escape":
        return ""
    if keysym in _KEYSYM_MAP:
        return _KEYSYM_MAP[keysym]
    if len(keysym) in (2, 3) and keysym[0] == "F" and keysym[1:].isdigit():
        return keysym                      # F1..F12
    if len(keysym) == 1 and keysym.isalnum():
        return keysym.lower()
    return None


def make_key_entry(parent, var, width=14, on_assign=None):
    """Ô chọn phím: rê chuột vào ô rồi nhấn phím để tự điền (Esc = xóa)."""
    e = ttk.Entry(parent, textvariable=var, width=width, state="readonly")

    def on_enter(_):
        e.focus_set()

    def on_key(ev):
        name = keysym_to_source(ev.keysym)
        if name is not None:
            var.set(name)
            if on_assign and name:
                on_assign(var, name)
        return "break"

    def on_mid(_):
        var.set("MOUSE3")
        if on_assign:
            on_assign(var, "MOUSE3")
        return "break"

    e.bind("<Enter>", on_enter)
    e.bind("<KeyPress>", on_key)
    e.bind("<Button-2>", on_mid)   # chuột giữa -> MOUSE3
    return e


# Bản .exe chạy từ thư mục tạm (_MEI...), nên phải lấy chỗ đặt file .exe
APP_DIR = os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__))
LOG_PATH = os.path.join(APP_DIR, "trainer.log")


def log(msg):
    """Ghi nhật ký ra trainer.log (ghi ngay từng dòng, để còn đọc nếu game thoát)."""
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("%s  %s\n" % (time.strftime("%H:%M:%S"), msg))
    except OSError:
        pass


def find_game_pid(profile):
    """Tìm game theo tên exe, nếu không thấy thì theo tiêu đề cửa sổ."""
    if not winapi.IS_WIN:
        return None
    return (winapi.find_pid(profile["processes"])
            or winapi.find_pid_by_title(profile.get("titles", [])))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Game Trainer %s (chỉ cho game offline)" % VERSION)
        self.geometry("680x700")
        self.status = tk.StringVar(value="Sẵn sàng.")
        self.hot_actions = []      # danh sách hàm gắn Ctrl+Shift+1..9
        self.hot_prev = [False] * 9
        self.scanner = None
        self.scan_proc = None
        self.frozen = {}           # địa chỉ -> giá trị
        self.last_pid = None       # game gần nhất đã gửi cheat
        self.use_post = tk.BooleanVar(value=False)
        self.stop_repeat = False
        self.cos_proc = None
        self.ra2_proc = None
        self.ra2_scanner = None
        self.ra2_frozen = {}
        self.cos_blocks = []
        self.visible = True
        self.toggle_prev = False
        self.attributes("-topmost", True)   # luôn nằm trên game
        self.attributes("-alpha", 0.92)

        self.nav_prev = [False] * 3
        nb = self.nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self._build_gta(nb)
        self._build_cossacks(nb)
        self._build_ra2(nb)
        self._build_l4d(nb)
        self._build_scanner(nb)
        bar = ttk.Frame(self)
        bar.pack(fill="x", side="bottom")
        ttk.Label(bar, text="Ẩn/hiện: Insert hoặc Ctrl+Shift+0   |   Độ mờ:").pack(
            side="left", padx=4)
        ttk.Scale(bar, from_=0.4, to=1.0, value=0.92, length=110,
                  command=lambda v: self.attributes("-alpha", float(v))
                  ).pack(side="left")
        ttk.Label(self, textvariable=self.status, relief="sunken",
                  anchor="w").pack(fill="x", side="bottom")

        if not winapi.IS_WIN:
            self.status.set("Cảnh báo: không phải Windows, các tính năng "
                            "game sẽ không hoạt động.")
        self.after(50, self._poll_hotkeys)
        self.after(100, self._freeze_tick)

    # ------------------------------------------------------------ GTA VC
    def _build_gta(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="GTA Vice City")
        ttk.Label(f, justify="left",
                  text="Mở game, vào trong màn chơi. Chọn mã rồi bấm \"Gõ mã\" "
                       "(hoặc bấm đúp).\nKHÔNG CÓ CHUỘT trong game: giữ Ctrl+Shift rồi nhấn Lên/Xuống "
                       "để chọn mã, End để gõ.\nPhím nóng nhanh: Ctrl+Shift+1..8 "
                       "(xem bên dưới). GTA VC không có mã tiền,\n"
                       "muốn sửa tiền hãy dùng tab Quét bộ nhớ.\n"
                       "QUAN TRỌNG: tắt Unikey / bộ gõ tiếng Việt (chuyển sang E), "
                       "nếu không mã dễ bị đổi chữ."
                  ).pack(anchor="w", pady=(0, 6))
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Tìm:").pack(side="left")
        self.gta_filter = tk.StringVar()
        self.gta_filter.trace_add("write", lambda *_: self._gta_fill())
        ttk.Entry(row, textvariable=self.gta_filter, width=28).pack(
            side="left", padx=6)
        ttk.Button(row, text="Gõ mã", command=self.gta_send_selected).pack(
            side="left")

        box = ttk.Frame(f)
        box.pack(fill="both", expand=True, pady=6)
        self.gta_list = tk.Listbox(box, height=14, activestyle="dotbox",
                                 exportselection=False)
        sb = ttk.Scrollbar(box, command=self.gta_list.yview)
        self.gta_list.config(yscrollcommand=sb.set)
        self.gta_list.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.gta_list.bind("<Double-Button-1>",
                           lambda e: self.gta_send_selected())
        self._gta_fill()

        favs = profiles.GTA_VC["favorites"]
        descs = {c: d for c, d, _ in profiles.GTA_VC["cheats"]}
        for i, code in enumerate(favs):
            self.hot_actions.append(lambda c=code: self.gta_cheat(c))
        ttk.Label(f, justify="left", wraplength=620,
                  text="Giữ Ctrl+Shift rồi nhấn số:  " + "   ".join(
            "%d = %s" % (i + 1, descs[c].split(" (")[0])
            for i, c in enumerate(favs))).pack(anchor="w")

        row = ttk.Frame(f)
        row.pack(fill="x", pady=(6, 0))
        ttk.Checkbutton(row, variable=self.use_post,
                        text="Gõ kiểu khác (PostMessage) - thử nếu mã không "
                             "ăn").pack(side="left")
        ttk.Button(row, text="Thử gõ vào Notepad",
                   command=self.test_notepad).pack(side="left", padx=8)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(8, 2))
        ttk.Label(row, text="Mã tùy ý:").pack(side="left")
        self.gta_custom = tk.StringVar()
        ttk.Entry(row, textvariable=self.gta_custom, width=24).pack(
            side="left", padx=6)
        ttk.Button(row, text="Gõ",
                   command=lambda: self.gta_cheat(self.gta_custom.get())
                   ).pack(side="left")

    def _gta_fill(self):
        q = self.gta_filter.get().strip().lower()
        self.gta_visible = []
        self.gta_list.delete(0, "end")
        for code, desc, cat in profiles.GTA_VC["cheats"]:
            if q and q not in (code + desc + cat).lower():
                continue
            self.gta_visible.append(code)
            self.gta_list.insert("end", "[%s] %s  -  %s" % (cat, desc, code))

    def test_notepad(self):
        """Mở Notepad rồi gõ thử để kiểm tra việc gửi phím có hoạt động."""
        import subprocess

        def work():
            subprocess.Popen(["notepad.exe"])
            time.sleep(1.5)
            winapi.wait_keys_released((0x10, 0x11, 0x12))
            winapi.type_text("ASPIRINE")
            self.status.set("Nếu Notepad hiện chữ ASPIRINE: gửi phím hoạt động.")
        threading.Thread(target=work, daemon=True).start()

    def gta_move(self, delta):
        """Di chuyển vùng chọn trong danh sách bằng phím (khi không có chuột)."""
        n = self.gta_list.size()
        if not n:
            return
        sel = self.gta_list.curselection()
        idx = (sel[0] if sel else -1) + delta
        idx = max(0, min(n - 1, idx))
        self.gta_list.selection_clear(0, "end")
        self.gta_list.selection_set(idx)
        self.gta_list.activate(idx)
        self.gta_list.see(idx)

    def gta_send_selected(self):
        sel = self.gta_list.curselection()
        if sel:
            self.gta_cheat(self.gta_visible[sel[0]])

    def gta_cheat(self, code):
        self.send_cheat(profiles.GTA_VC, code)

    def send_cheat(self, profile, code, enter=False, case_sensitive=False):
        """Focus game, (Enter) + gõ mã + (Enter). Chạy ở luồng riêng."""
        code = "".join(ch for ch in code if ch.isalnum())
        if not code:
            return
        pid = find_game_pid(profile)
        if not pid:
            self.status.set("Không thấy %s đang chạy (tên exe có thể "
                            "khác, xem tab Quét bộ nhớ)." % profile["name"])
            return

        self.last_pid = pid
        self.status.set("Đang gõ mã: " + code)
        log("send_cheat code=%s game_pid=%s (%s) foreground=%s (%s)" % (
            code, pid, winapi.process_name(pid), winapi.foreground_pid(),
            winapi.process_name(winapi.foreground_pid())))

        def work():
            try:
                # Chỉ chuyển focus khi trainer đang là cửa sổ trước (người dùng
                # vừa bấm chuột vào nó). Nếu đang ở trong game thì KHÔNG đụng
                # tới focus, tránh game bị đẩy ra desktop.
                if winapi.foreground_pid() == os.getpid():
                    log("trainer đang giữ focus -> chuyển về game")
                    if not winapi.focus_pid(pid):
                        self.status.set("Không tìm thấy cửa sổ game.")
                        log("focus_pid thất bại")
                        return
                log("chờ nhả Ctrl/Shift/Alt")
                winapi.wait_keys_released((0x10, 0x11, 0x12))
                log("bắt đầu gõ")
                if enter:
                    winapi.press_enter()
                if self.use_post.get():
                    hwnd = winapi.main_hwnd(pid)
                    log("gõ bằng PostMessage, hwnd=%s" % hwnd)
                    if hwnd:
                        winapi.post_text(hwnd, code,
                                         case_sensitive=case_sensitive)
                else:
                    winapi.type_text(code, case_sensitive=case_sensitive)
                if enter:
                    winapi.press_enter()
                log("gõ xong")
                self.status.set("Đã gõ mã: " + code)
            except Exception as e:      # ghi lại mọi lỗi
                log("LỖI: %r" % (e,))
                self.status.set("Lỗi: %s" % e)
        threading.Thread(target=work, daemon=True).start()

    def send_cheat_repeat(self, profile, code, times, delay=0.03):
        """Gõ cùng một mã nhiều lần (mỗi lần: Enter, mã, Enter)."""
        pid = find_game_pid(profile)
        if not pid:
            self.status.set("Không thấy %s đang chạy." % profile["name"])
            return
        self.last_pid = pid
        self.stop_repeat = False

        def work():
            if not winapi.focus_pid(pid):
                self.status.set("Không tìm thấy cửa sổ game.")
                return
            for i in range(times):
                if self.stop_repeat:
                    self.status.set("Đã dừng sau %d lần." % i)
                    return
                winapi.press_enter(delay)
                winapi.type_text(code, delay=delay, case_sensitive=True)
                winapi.press_enter(delay)
                self.status.set("Đang nạp tài nguyên: %d/%d" % (i + 1, times))
            self.status.set("Xong: đã gõ '%s' %d lần." % (code, times))
        threading.Thread(target=work, daemon=True).start()

    def cossacks_bulk(self):
        try:
            n = max(1, min(int(self.cos_times.get()), 2000))
        except ValueError:
            messagebox.showerror("Lỗi", "Nhập số lần là một số nguyên.")
            return
        self.send_cheat_repeat(profiles.COSSACKS, "money", n)

    # --- Cossacks: tìm bảng tài nguyên trong bộ nhớ rồi ghi một lần ---
    def _cos_values(self):
        try:
            vals = [int(v.get().strip()) for v in self.cos_res]
        except ValueError:
            messagebox.showerror("Lỗi", "Nhập đủ 6 số nguyên (số tài nguyên "
                                 "đang hiển thị trong game).")
            return None
        return vals

    def _cos_attach(self):
        pid = find_game_pid(profiles.COSSACKS)
        if not pid:
            self.status.set("Không thấy Cossacks đang chạy (xem tên exe ở "
                            "tab Quét bộ nhớ).")
            return False
        if not self.cos_proc or self.cos_proc.pid != pid:
            try:
                self.cos_proc = winapi.Process(pid)
            except OSError as e:
                messagebox.showerror("Lỗi", str(e))
                return False
        return True

    def cos_find(self):
        vals = self._cos_values()
        if vals is None or not self._cos_attach():
            return
        self.status.set("Đang tìm...")
        self.update_idletasks()
        self.cos_blocks = winapi.find_int_block(self.cos_proc, vals)
        self.status.set("Tìm thấy %d vị trí. %s" % (
            len(self.cos_blocks),
            "Hãy đổi tài nguyên trong game rồi Lọc lại." if
            len(self.cos_blocks) > 1 else
            ("Sẵn sàng Ghi." if self.cos_blocks else
             "Không thấy, kiểm tra lại số đã nhập.")))

    def cos_refine(self):
        vals = self._cos_values()
        if vals is None or not self.cos_blocks or not self._cos_attach():
            return
        self.cos_blocks = winapi.filter_int_blocks(
            self.cos_proc, self.cos_blocks, vals)
        self.status.set("Còn %d vị trí." % len(self.cos_blocks))

    def cos_write(self):
        if len(self.cos_blocks) != 1:
            messagebox.showinfo(
                "Chưa sẵn sàng", "Cần đúng 1 vị trí (hiện có %d). Hãy Tìm/Lọc "
                "lại cho tới khi còn 1." % len(self.cos_blocks))
            return
        try:
            target = int(self.cos_target.get().strip())
        except ValueError:
            messagebox.showerror("Lỗi", "Số muốn đặt phải là số nguyên.")
            return
        if not self._cos_attach():
            return
        ok = winapi.write_int_block(self.cos_proc, self.cos_blocks[0], 6,
                                    target)
        self.status.set("Đã ghi %d cho 6 tài nguyên." % target if ok
                        else "Ghi thất bại (thử chạy bằng Administrator).")

    # ------------------------------------------------------- Red Alert 2
    def _build_ra2(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="Red Alert 2")
        ttk.Label(f, justify="left", text=(
            "Chỉ dùng khi chơi đơn / skirmish với máy. Game không có mã cheat "
            "gõ trong game,\nnên tool dò số credits (tiền) trong bộ nhớ rồi "
            "sửa hoặc giữ cố định.")).pack(anchor="w", pady=(0, 6))
        ttk.Button(f, text="Gắn vào game RA2 đang chạy",
                   command=self.ra2_attach).pack(anchor="w")
        ttk.Label(f, justify="left", text=(
            "1) Nhập số tiền đang hiện trên thanh credits, bấm Tìm.\n"
            "2) Làm tiền đổi (xây/bán thứ gì đó), nhập số mới, bấm Lọc. "
            "Lặp lại tới khi còn 1-3 kết quả.\n"
            "3) Nhập số muốn đặt rồi bấm Ghi, hoặc Giữ cố định để tiền "
            "luôn ở mức đó.")).pack(anchor="w", pady=6)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=2)
        ttk.Label(row, text="Tiền hiện tại:").pack(side="left")
        self.ra2_cur = tk.StringVar()
        ttk.Entry(row, textvariable=self.ra2_cur, width=10).pack(
            side="left", padx=4)
        ttk.Button(row, text="Tìm", command=self.ra2_first).pack(
            side="left")
        ttk.Button(row, text="Lọc (số mới)", command=self.ra2_next).pack(
            side="left", padx=4)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=6)
        ttk.Label(row, text="Đặt thành:").pack(side="left")
        self.ra2_target = tk.StringVar(value="1000000")
        ttk.Entry(row, textvariable=self.ra2_target, width=10).pack(
            side="left", padx=4)
        ttk.Button(row, text="Ghi", command=self.ra2_write).pack(
            side="left")
        ttk.Button(row, text="Giữ cố định", command=self.ra2_freeze).pack(
            side="left", padx=4)
        ttk.Button(row, text="Bỏ giữ", command=self.ra2_frozen.clear).pack(
            side="left")
        ttk.Label(f, justify="left", text=(
            "Chưa có: xây tức thì, hiện bản đồ, điện vô hạn. Các tính năng "
            "đó cần địa chỉ/mã riêng theo từng phiên bản game,\ntôi chưa có "
            "nguồn xác nhận cho bản bạn đang chơi.")).pack(
            anchor="w", pady=(10, 0))

    def ra2_attach(self):
        pid = find_game_pid(profiles.RA2)
        if not pid:
            self.status.set("Không thấy Red Alert 2 đang chạy (xem tên exe "
                            "ở tab Quét bộ nhớ, thêm vào profiles.RA2).")
            return False
        if not self.ra2_proc or self.ra2_proc.pid != pid:
            try:
                self.ra2_proc = winapi.Process(pid)
            except OSError as e:
                messagebox.showerror("Lỗi", str(e))
                return False
            self.ra2_scanner = winapi.Scanner(self.ra2_proc)
            self.ra2_frozen.clear()
        self.status.set("Đã gắn vào Red Alert 2 (pid %d)." % pid)
        return True

    def _ra2_int(self, var):
        try:
            return int(var.get().strip())
        except ValueError:
            messagebox.showerror("Lỗi", "Nhập một số nguyên.")
            return None

    def ra2_first(self):
        v = self._ra2_int(self.ra2_cur)
        if v is None or not self.ra2_attach():
            return
        self.status.set("Đang quét...")
        self.update_idletasks()
        n = self.ra2_scanner.first_scan(v)
        self.status.set("Còn %d vị trí. Hãy đổi tiền trong game rồi nhập "
                        "số mới và bấm Lọc." % n)

    def ra2_next(self):
        v = self._ra2_int(self.ra2_cur)
        if v is None or not self.ra2_scanner:
            self.status.set("Hãy bấm Tìm trước.")
            return
        n = self.ra2_scanner.next_scan("exact", v)
        self.status.set("Còn %d vị trí%s." % (
            n, " - sẵn sàng Ghi" if 0 < n <= 3 else ""))

    def _ra2_targets(self):
        if not self.ra2_scanner or not self.ra2_scanner.results:
            self.status.set("Chưa có vị trí nào. Hãy Tìm/Lọc trước.")
            return None
        if len(self.ra2_scanner.results) > 3:
            self.status.set("Còn %d vị trí, hãy Lọc thêm cho tới khi còn "
                            "tối đa 3." % len(self.ra2_scanner.results))
            return None
        return list(self.ra2_scanner.results)

    def ra2_write(self):
        v = self._ra2_int(self.ra2_target)
        addrs = self._ra2_targets()
        if v is None or addrs is None:
            return
        ok = sum(self.ra2_proc.write_i32(a, v) for a in addrs)
        self.status.set("Đã ghi %d vào %d vị trí." % (v, ok))

    def ra2_freeze(self):
        v = self._ra2_int(self.ra2_target)
        addrs = self._ra2_targets()
        if v is None or addrs is None:
            return
        for a in addrs:
            self.ra2_frozen[a] = v
        self.status.set("Đang giữ tiền ở mức %d." % v)

    # ---------------------------------------------------------- Cossacks
    def _build_cossacks(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="Cossacks")
        ttk.Label(f, justify="left",
                  text="Chỉ dùng ở chế độ chơi đơn / skirmish với máy, KHÔNG "
                       "dùng khi chơi mạng.\nVào trận rồi bấm nút: tool tự "
                       "bấm Enter, gõ mã, bấm Enter.").pack(anchor="w",
                                                           pady=(0, 8))
        for code, desc in profiles.COSSACKS["cheats"]:
            ttk.Button(
                f, text=desc, width=52,
                command=lambda c=code: self.send_cheat(
                    profiles.COSSACKS, c, enter=True, case_sensitive=True)
            ).pack(anchor="w", pady=2)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(10, 2))
        ttk.Label(row, text="Nạp tài nguyên lớn - số lần gõ 'money':").pack(
            side="left")
        self.cos_times = tk.StringVar(value="100")
        ttk.Entry(row, textvariable=self.cos_times, width=7).pack(
            side="left", padx=6)
        ttk.Button(row, text="Nạp", command=self.cossacks_bulk).pack(
            side="left")
        ttk.Button(row, text="Dừng",
                   command=lambda: setattr(self, "stop_repeat", True)
                   ).pack(side="left", padx=4)
        ttk.Label(f, justify="left",
                  text="Mỗi lần 'money' thường cộng 50.000 mỗi loại, nên "
                       "100 lần ≈ 5.000.000. Đừng chạm chuột/phím khi đang "
                       "nạp.").pack(anchor="w")
        ttk.Separator(f).pack(fill="x", pady=8)
        ttk.Label(f, text="Đặt tài nguyên về số lớn trong 1 lần bấm (sửa bộ nhớ)",
                  font=("", 9, "bold")).pack(anchor="w")
        ttk.Label(f, justify="left",
                  text="1) Nhập 6 số tài nguyên đang hiển thị trong game của BẠN, "
                       "bấm Tìm.\n2) Nếu còn nhiều kết quả, hãy làm cho tài "
                       "nguyên đổi (xây/thu hoạch), nhập số mới, bấm Lọc lại.\n"
                       "3) Khi còn 1 kết quả, nhập số muốn đặt rồi bấm Ghi."
                  ).pack(anchor="w")
        grid = ttk.Frame(f)
        grid.pack(anchor="w", pady=4)
        self.cos_res = []
        for i, name in enumerate(("Gỗ", "Lương thực", "Đá", "Vàng", "Sắt",
                                  "Than")):
            ttk.Label(grid, text=name).grid(row=0, column=i)
            v = tk.StringVar()
            ttk.Entry(grid, textvariable=v, width=10).grid(row=1, column=i,
                                                           padx=2)
            self.cos_res.append(v)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=2)
        ttk.Button(row, text="Tìm", command=self.cos_find).pack(side="left")
        ttk.Button(row, text="Lọc lại", command=self.cos_refine).pack(
            side="left", padx=4)
        ttk.Label(row, text="  Đặt thành:").pack(side="left")
        self.cos_target = tk.StringVar(value="1000000")
        ttk.Entry(row, textvariable=self.cos_target, width=10).pack(
            side="left", padx=4)
        ttk.Button(row, text="Ghi", command=self.cos_write).pack(side="left")
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(12, 2))
        ttk.Label(row, text="Mã tùy ý:").pack(side="left")
        self.cos_custom = tk.StringVar()
        ttk.Entry(row, textvariable=self.cos_custom, width=24).pack(
            side="left", padx=6)
        ttk.Button(row, text="Gõ", command=lambda: self.send_cheat(
            profiles.COSSACKS, self.cos_custom.get(), enter=True,
            case_sensitive=True)).pack(side="left")

    # --------------------------------------------------------------- L4D
    def _build_l4d(self, nb):
        outer = ttk.Frame(nb, padding=6)
        nb.add(outer, text="Left 4 Dead")
        ttk.Label(
            outer, justify="left",
            text="CHỈ dùng cho campaign offline với bot, bạn là người tạo "
                 "game. Không dùng khi chơi cùng người khác.\nNên mở game "
                 "với tùy chọn khởi chạy Steam:  -insecure").pack(
            anchor="w", pady=(0, 4))
        canvas = tk.Canvas(outer, highlightthickness=0, height=300)
        sb = ttk.Scrollbar(outer, command=canvas.yview)
        canvas.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        f = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=f, anchor="nw")
        f.bind("<Configure>", lambda e: canvas.config(
            scrollregion=canvas.bbox("all")))

        ttk.Label(f, text="Gán phím: rê chuột vào ô phím rồi nhấn phím muốn dùng (Esc = xóa, chuột giữa = MOUSE3)",
                  font=("", 9, "bold")).grid(row=0, column=0, columnspan=3,
                                              sticky="w")
        self.l4d_binds = []
        r = 1
        for key, cmd, desc, on in profiles.L4D_COMMANDS:
            v = tk.BooleanVar(value=on)
            k = tk.StringVar(value=key)
            ttk.Checkbutton(f, variable=v).grid(row=r, column=0)
            make_key_entry(f, k, on_assign=self._l4d_key_assigned).grid(
                row=r, column=1)
            ttk.Label(f, text="%s  (%s)" % (desc, cmd)).grid(
                row=r, column=2, sticky="w", padx=6)
            self.l4d_binds.append((v, k, cmd))
            r += 1
        ttk.Label(f, text="Thiết lập chung (áp dụng khi nạp cfg):",
                  font=("", 9, "bold")).grid(row=r, column=0, columnspan=3,
                                              sticky="w", pady=(10, 0))
        r += 1
        self.l4d_vars = []
        for cmd, val, desc, on in profiles.L4D_VARS:
            v = tk.BooleanVar(value=on)
            k = tk.StringVar(value=val)
            ttk.Checkbutton(f, variable=v).grid(row=r, column=0)
            ttk.Entry(f, textvariable=k, width=14).grid(row=r, column=1)
            ttk.Label(f, text="%s  (%s)" % (desc, cmd)).grid(
                row=r, column=2, sticky="w", padx=6)
            self.l4d_vars.append((v, k, cmd))
            r += 1

        self.l4d_dir = tk.StringVar(
            value=profiles.find_l4d_cfg_dir() or "")
        row = ttk.Frame(f)
        row.grid(row=r, column=0, columnspan=3, sticky="w", pady=(12, 4))
        ttk.Label(row, text="Thư mục cfg:").pack(side="left")
        ttk.Entry(row, textvariable=self.l4d_dir, width=40).pack(
            side="left", padx=6)
        ttk.Button(row, text="Chọn...", command=self.l4d_browse).pack(
            side="left")
        r += 1
        ttk.Button(f, text="Ghi file cfg", command=self.l4d_write).grid(
            row=r, column=0, columnspan=3, sticky="w", pady=4)
        r += 1
        ttk.Label(f, justify="left",
                  text="Sau khi ghi: vào game, mở console (phím ~) và gõ:\n"
                       "    exec trainer_l4d\n"
                       "Ghi chú: pipe bomb/Molotov chưa có lệnh vô hạn, dùng "
                       "phím 'give' để nhận thêm khi hết.").grid(
            row=r, column=0, columnspan=3, sticky="w")

    def _l4d_key_assigned(self, var, name):
        """Nếu phím vừa gán đã dùng ở lệnh khác thì xóa (null) ô cũ."""
        cleared = []
        for _v, k, cmd in self.l4d_binds:
            if k is not var and k.get().strip().lower() == name.lower():
                k.set("")
                cleared.append(cmd)
        if cleared:
            self.status.set("Phím %s trùng, đã bỏ gán ở: %s" % (
                name, ", ".join(cleared)))

    def l4d_browse(self):
        d = filedialog.askdirectory(title="Chọn thư mục left4dead\\cfg")
        if d:
            self.l4d_dir.set(d)

    def l4d_write(self):
        d = self.l4d_dir.get().strip()
        if not d:
            messagebox.showerror("Lỗi", "Chưa chọn thư mục cfg.")
            return
        binds = [(k.get().strip(), c) for v, k, c in self.l4d_binds
                 if v.get() and k.get().strip()]
        extras = ["%s %s" % (c, k.get().strip()) for v, k, c in self.l4d_vars
                  if v.get() and k.get().strip()]
        try:
            path = profiles.write_l4d_cfg(d, binds, extras)
        except OSError as e:
            messagebox.showerror("Lỗi", str(e))
            return
        self.status.set("Đã ghi: " + path)

    # ----------------------------------------------------------- Scanner
    def _build_scanner(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="Quét bộ nhớ (game khác)")
        ttk.Label(f, justify="left",
                  text="Dùng cho bất kỳ game OFFLINE nào. Quét số (vd tiền "
                       "đang là 500), đổi giá trị trong game,\nrồi lọc lại "
                       "cho đến khi còn ít địa chỉ, sau đó ghi hoặc đóng "
                       "băng.").pack(anchor="w", pady=(0, 6))
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Tiến trình:").pack(side="left")
        self.proc_var = tk.StringVar()
        self.proc_box = ttk.Combobox(row, textvariable=self.proc_var,
                                     width=34, state="readonly")
        self.proc_box.pack(side="left", padx=6)
        ttk.Button(row, text="Làm mới", command=self.refresh_procs).pack(
            side="left")
        ttk.Button(row, text="Gắn vào", command=self.attach).pack(
            side="left", padx=4)

        row = ttk.Frame(f)
        row.pack(fill="x", pady=6)
        ttk.Label(row, text="Giá trị:").pack(side="left")
        self.scan_val = tk.StringVar()
        ttk.Entry(row, textvariable=self.scan_val, width=12).pack(
            side="left", padx=6)
        ttk.Button(row, text="Quét lần đầu",
                   command=self.first_scan).pack(side="left")
        ttk.Button(row, text="Lọc: bằng giá trị",
                   command=lambda: self.next_scan("exact")).pack(
            side="left", padx=2)

        row = ttk.Frame(f)
        row.pack(fill="x")
        for label, mode in (("Đã đổi", "changed"), ("Không đổi", "unchanged"),
                            ("Tăng", "increased"), ("Giảm", "decreased")):
            ttk.Button(row, text="Lọc: " + label,
                       command=lambda m=mode: self.next_scan(m)).pack(
                side="left", padx=2)

        self.result_list = tk.Listbox(f, height=12, selectmode="extended")
        self.result_list.pack(fill="both", expand=True, pady=8)

        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Giá trị mới:").pack(side="left")
        self.write_val = tk.StringVar()
        ttk.Entry(row, textvariable=self.write_val, width=12).pack(
            side="left", padx=6)
        ttk.Button(row, text="Ghi", command=self.write_selected).pack(
            side="left")
        ttk.Button(row, text="Đóng băng",
                   command=self.freeze_selected).pack(side="left", padx=4)
        ttk.Button(row, text="Bỏ đóng băng",
                   command=lambda: self.frozen.clear()).pack(side="left")
        self.refresh_procs()

    def refresh_procs(self):
        if not winapi.IS_WIN:
            return
        names = sorted({"%s (%d)" % (exe, pid)
                        for pid, exe in winapi.list_processes()},
                       key=str.lower)
        self.proc_box["values"] = names

    def attach(self):
        sel = self.proc_var.get()
        if not sel:
            return
        pid = int(sel.rsplit("(", 1)[1].rstrip(")"))
        try:
            self.scan_proc = winapi.Process(pid)
        except OSError as e:
            messagebox.showerror("Lỗi", str(e))
            return
        self.scanner = winapi.Scanner(self.scan_proc)
        self.status.set("Đã gắn vào " + sel)

    def _need_scanner(self):
        if not self.scanner:
            messagebox.showinfo("Chưa gắn", "Hãy chọn tiến trình và Gắn vào.")
            return False
        return True

    def _int_or_none(self, s):
        try:
            return int(s.strip())
        except ValueError:
            return None

    def first_scan(self):
        if not self._need_scanner():
            return
        v = self._int_or_none(self.scan_val.get())
        if v is None:
            messagebox.showerror("Lỗi", "Nhập một số nguyên.")
            return
        self.status.set("Đang quét...")
        self.update_idletasks()
        n = self.scanner.first_scan(v)
        self._show_results(n)

    def next_scan(self, mode):
        if not self._need_scanner():
            return
        v = None
        if mode == "exact":
            v = self._int_or_none(self.scan_val.get())
            if v is None:
                messagebox.showerror("Lỗi", "Nhập một số nguyên.")
                return
        n = self.scanner.next_scan(mode, v)
        self._show_results(n)

    def _show_results(self, n):
        self.result_list.delete(0, "end")
        for addr, val in list(self.scanner.results.items())[:200]:
            self.result_list.insert("end", "0x%08X = %d" % (addr, val))
        note = " (bị cắt bớt, hãy quét lại với số cụ thể hơn)" \
            if self.scanner.truncated else ""
        self.status.set("Còn %d địa chỉ%s." % (n, note))

    def _selected_addrs(self):
        return [int(self.result_list.get(i).split(" ")[0], 16)
                for i in self.result_list.curselection()]

    def write_selected(self):
        v = self._int_or_none(self.write_val.get())
        if v is None or not self._need_scanner():
            return
        ok = sum(self.scan_proc.write_i32(a, v)
                 for a in self._selected_addrs())
        self.status.set("Đã ghi %d địa chỉ." % ok)

    def freeze_selected(self):
        v = self._int_or_none(self.write_val.get())
        if v is None or not self._need_scanner():
            return
        for a in self._selected_addrs():
            self.frozen[a] = v
        self.status.set("Đang đóng băng %d địa chỉ." % len(self.frozen))

    def _freeze_tick(self):
        if self.ra2_proc and self.ra2_frozen:
            for a, v in self.ra2_frozen.items():
                self.ra2_proc.write_i32(a, v)
        if self.scan_proc and self.frozen:
            for a, v in self.frozen.items():
                self.scan_proc.write_i32(a, v)
        self.after(100, self._freeze_tick)

    # ---------------------------------------------------------- hotkeys
    def toggle_visible(self):
        """Ẩn/hiện mà KHÔNG giành focus của game (tránh game bị out/minimize)."""
        if winapi.IS_WIN:
            hwnd = winapi.toplevel_hwnd(self.winfo_id())
            self.visible = not self.visible
            winapi.show_window(hwnd, self.visible)
            if self.visible:
                self.attributes("-topmost", True)
            return
        if self.visible:
            self.withdraw()
        else:
            self.deiconify()
        self.visible = not self.visible

    def _poll_hotkeys(self):
        if winapi.IS_WIN:
            down = winapi.is_key_down(0x2D) or (   # Insert hoặc Ctrl+Shift+0
                winapi.is_key_down(0x11) and winapi.is_key_down(0x10)
                and winapi.is_key_down(0x30))
            if down and not self.toggle_prev:
                self.toggle_visible()
            self.toggle_prev = down
        if winapi.IS_WIN and winapi.is_key_down(0x11) \
                and winapi.is_key_down(0x10):
            for i, vk in enumerate(HOTKEY_VKS):
                down = winapi.is_key_down(vk)
                if down and not self.hot_prev[i] and i < len(self.hot_actions):
                    log("phím nóng Ctrl+Shift+%d" % (i + 1))
                    self.status.set("Phím nóng %d được nhận" % (i + 1))
                    self.hot_actions[i]()
                self.hot_prev[i] = down
        else:
            self.hot_prev = [False] * 9
        self._poll_nav()
        self.after(50, self._poll_hotkeys)

    def _poll_nav(self):
        """Điều khiển danh sách GTA bằng bàn phím: Ctrl+Shift + Lên/Xuống/End."""
        if not (winapi.IS_WIN and self.visible):
            return
        try:
            on_gta = self.nb.tab(self.nb.select(), "text") == "GTA Vice City"
        except tk.TclError:
            return
        held = winapi.is_key_down(0x11) and winapi.is_key_down(0x10)
        keys = (0x26, 0x28, 0x23)           # Lên, Xuống, End (tránh Enter: ENB dùng Shift+Enter)
        for i, vk in enumerate(keys):
            down = held and winapi.is_key_down(vk)
            if down and not self.nav_prev[i] and on_gta:
                if i == 0:
                    self.gta_move(-1)
                elif i == 1:
                    self.gta_move(1)
                else:
                    self.gta_send_selected()
            self.nav_prev[i] = down


if __name__ == "__main__":
    if "--tu-kiem" in sys.argv:
        import selftest
        args = sys.argv[sys.argv.index("--tu-kiem") + 1:]
        app = App()
        sys.exit(selftest.run(app, *args[:2]))
    App().mainloop()
