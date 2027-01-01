"""Game Trainer - công cụ cheat nhiều game OFFLINE (Windows).

Chạy:  python trainer.py   (nên chạy bằng quyền Administrator)
"""
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import l4d
import profiles
import quickmenu
import typer
import updater
import values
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


# Trên Windows, Tk báo phím số Numpad là "1", "2"... y như hàng số phía trên,
# nên phải phân biệt bằng mã phím (VK_NUMPAD0 = 96 ...).
_NUMPAD_VK = dict(zip(range(96, 112), (
    "KP_INS", "KP_END", "KP_DOWNARROW", "KP_PGDN", "KP_LEFTARROW", "KP_5",
    "KP_RIGHTARROW", "KP_HOME", "KP_UPARROW", "KP_PGUP", "KP_MULTIPLY",
    "KP_PLUS", "KP_ENTER", "KP_MINUS", "KP_DEL", "KP_SLASH")))


def keysym_to_source(keysym, vk=None):
    """Trả về tên phím Source, '' nếu phải xóa (Esc), None nếu bỏ qua."""
    if winapi.IS_WIN and vk in _NUMPAD_VK:
        return _NUMPAD_VK[vk]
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
        name = keysym_to_source(ev.keysym, ev.keycode)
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


# Phím mở bảng cheat: tên hiển thị -> mã phím Windows
MENU_KEYS = {"Insert": 0x2D, "Home": 0x24, "End": 0x23, "Delete": 0x2E,
             "Pause": 0x13, "Scroll Lock": 0x91}
MENU_KEYS.update({"F%d" % n: 0x6F + n for n in range(1, 13)})

GAMES = [("gta", profiles.GTA_VC), ("cossacks", profiles.COSSACKS),
         ("ra2", profiles.RA2),
         ("l4d2", {"name": "Left 4 Dead 2", "processes": [l4d.L4D2["exe"]],
                   "titles": ["left 4 dead 2"]}),
         ("l4d1", {"name": "Left 4 Dead", "processes": [l4d.L4D1["exe"]],
                   "titles": ["left 4 dead"]})]


def which_game(exe, title):
    exe, title = exe.lower(), title.lower()
    for key, p in GAMES:
        if exe in p["processes"]:
            return key, p
    if exe not in winapi.NON_GAME_EXES:
        for key, p in GAMES:
            if any(s in title for s in p.get("titles", [])):
                return key, p
    return None, None


class Status:
    """Dòng trạng thái ghi được từ mọi luồng (Tk chỉ cho luồng chính đụng vào)."""

    def __init__(self, text):
        self.var = tk.StringVar(value=text)
        self.pending = queue.Queue()

    def set(self, text):
        if threading.current_thread() is threading.main_thread():
            self.var.set(text)
        else:
            self.pending.put(text)

    def flush(self):
        while not self.pending.empty():
            self.var.set(self.pending.get())


class App(tk.Tk):
    def __init__(self, update_api=updater.API):
        super().__init__()
        self.title("Game Trainer %s (chỉ cho game offline)" % VERSION)
        # màn hình thấp (768) thì thu lại, kẻo dòng dưới cùng bị che
        self.geometry("700x%d" % min(740, self.winfo_screenheight() - 90))
        self.status = Status("Sẵn sàng.")
        self.hot_actions = []      # danh sách hàm gắn Ctrl+Shift+1..9
        self.hot_prev = [False] * 9
        self.last_pid = None       # game gần nhất đã gửi cheat
        self.use_post = tk.BooleanVar(value=False)
        self.typer = typer.CheatTyper(log)
        self.stop_repeat = False
        self.cos_proc = None
        self.ra2_proc = None
        self.ra2_scanner = None
        self.ra2_frozen = {}
        self.cos_blocks = []
        self.visible = True
        self.toggle_prev = False
        nb = self.nb = ttk.Notebook(self)
        self._build_gta(nb)
        self._build_cossacks(nb)
        self._build_ra2(nb)
        self.l4d2 = l4d.L4dTab(self, nb, l4d.L4D2, make_key_entry)
        self.l4d1 = l4d.L4dTab(self, nb, l4d.L4D1, make_key_entry)
        self.values = values.ValueTool(self, nb)
        bar = ttk.Frame(self)
        bar.pack(fill="x", side="bottom")
        ttk.Label(bar, text="Phím mở bảng cheat trong game:").pack(
            side="left", padx=4)
        key = l4d.load_settings().get("menu_key")
        self.menu_key = tk.StringVar(
            value=key if key in MENU_KEYS else "Insert")
        box = ttk.Combobox(bar, textvariable=self.menu_key, width=11,
                           state="readonly", values=list(MENU_KEYS))
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: l4d.save_settings(
            "menu_key", self.menu_key.get()))
        ttk.Label(bar, text="Ẩn/hiện app: Ctrl+Shift+0").pack(
            side="left", padx=12)
        ttk.Label(self, textvariable=self.status.var, relief="sunken",
                  anchor="w").pack(fill="x", side="bottom")
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        if not winapi.IS_WIN:
            self.status.set("Cảnh báo: không phải Windows, các tính năng "
                            "game sẽ không hoạt động.")
        self.menu = quickmenu.QuickMenu(self)
        self.menu_prev = False
        self.updater = updater.Updater(self, bar, nb, log,
                                       update_api or updater.API)
        if update_api:
            self.updater.start()
        self.after(50, self._poll_hotkeys)
        self.after(100, self._freeze_tick)

    # ------------------------------------------------------------ GTA VC
    def _build_gta(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="GTA Vice City")
        ttk.Label(f, justify="left",
                  text="TRONG GAME: nhấn phím mở bảng (mặc định Insert) để hiện "
                       "bảng cheat.\nDùng mũi tên hoặc chuột để chọn, Enter "
                       "hoặc bấm chuột để chạy, Esc để đóng.\n"
                       "Game phải để Windowed hoặc Borderless. GTA VC không có "
                       "mã tiền, muốn sửa tiền dùng tab Dò giá trị.\n"
                       "Mã đầu tiên mất khoảng một giây để app làm quen với "
                       "game, các mã sau chạy gần như tức thì."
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

    def gta_send_selected(self):
        sel = self.gta_list.curselection()
        if sel:
            self.gta_cheat(self.gta_visible[sel[0]])

    def gta_cheat(self, code):
        self.send_cheat(profiles.GTA_VC, code)

    def send_cheat(self, profile, code, enter=False, case_sensitive=False,
                   pid=None):
        """Focus game, (Enter) + gõ mã + (Enter). Chạy ở luồng riêng."""
        code = "".join(ch for ch in code if ch.isalnum())
        if not code:
            return
        pid = pid or find_game_pid(profile)
        if not pid:
            self.status.set("Không thấy %s đang chạy (tên exe có thể "
                            "khác, xem tab Dò giá trị)." % profile["name"])
            return

        self.last_pid = pid
        self.status.set("Đang gõ mã: " + code)
        use_post = self.use_post.get() and profile is profiles.GTA_VC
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
                if profile is profiles.GTA_VC and not use_post:
                    how = self.typer.send(pid, code)
                    self.status.set("Đã nạp mã: %s (%s)" % (code, how))
                    return
                with typer.KeyGate(pid) as gate:
                    gate.release(set(gate.game))
                    if enter:
                        winapi.press_enter()
                    if not use_post:
                        winapi.type_text(code, case_sensitive=case_sensitive,
                                         check=gate.check)
                    gate.check()
                    if enter:
                        winapi.press_enter()
                if use_post:
                    hwnd = winapi.main_hwnd(pid)
                    log("gõ bằng PostMessage, hwnd=%s" % hwnd)
                    if hwnd:
                        winapi.post_text(hwnd, code,
                                         case_sensitive=case_sensitive)
                log("gõ xong")
                self.status.set("Đã gõ mã: " + code)
            except typer.LostFocus:
                fg = winapi.foreground_info() or (0, "?", "?", None)
                log("game mất cửa sổ khi đang nạp mã, phía trước là %s %r; "
                    "game còn chạy: %s" % (fg[1], fg[2], pid in dict(
                        winapi.list_processes())))
                self.status.set("Đã dừng: game không còn ở phía trước nên "
                                "không gõ tiếp.")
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
                if self.stop_repeat or winapi.foreground_pid() != pid:
                    self.status.set("Đã dừng sau %d lần." % i)
                    return
                # chặn từng lượt một, giữa các lượt vẫn điều khiển được game
                with typer.KeyGate(pid) as gate:
                    gate.release(set(gate.game))
                    winapi.press_enter(delay)
                    winapi.type_text(code, delay=delay, case_sensitive=True,
                                     check=gate.check)
                    gate.check()
                    winapi.press_enter(delay)
                time.sleep(delay)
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
                            "tab Dò giá trị).")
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
                            "ở tab Dò giá trị, thêm vào profiles.RA2).")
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

    def _freeze_tick(self):
        if self.ra2_proc and self.ra2_frozen:
            for a, v in self.ra2_frozen.items():
                self.ra2_proc.write_i32(a, v)
        self.after(100, self._freeze_tick)

    # ---------------------------------------------------------- hotkeys
    def toggle_visible(self):
        """Ẩn/hiện cửa sổ chính mà không giành focus của game."""
        self.visible = not self.visible
        winapi.show_window(winapi.root_hwnd(self.winfo_id()), self.visible)

    # ------------------------------------------------- bảng cheat nhanh
    def menu_groups(self, key, pid):
        """Nội dung bảng cho từng game: [(nhóm, [(chữ, hàm chạy)])]."""
        if key == "gta":
            cheats = profiles.GTA_VC["cheats"]
            rows = [("Hay dùng", d, c) for f in profiles.GTA_VC["favorites"]
                    for c, d, _ in cheats if c == f]
            rows += [(g, d, c) for c, d, g in cheats]
            out = {}
            for g, d, c in rows:
                out.setdefault(g, []).append((d, lambda c=c: self.send_cheat(
                    profiles.GTA_VC, c, pid=pid)))
            return list(out.items())
        if key == "cossacks":
            return [("Mã cheat", [(d, lambda c=c: self.send_cheat(
                profiles.COSSACKS, c, enter=True, case_sensitive=True,
                pid=pid)) for c, d in profiles.COSSACKS["cheats"]]),
                    ("Nạp nhiều tài nguyên", [
                        ("Gõ 'money' %d lần" % n,
                         lambda n=n: self.send_cheat_repeat(
                             profiles.COSSACKS, "money", n))
                        for n in (5, 20, 100)])]
        if key == "ra2":
            return [("Tiền đã dò ở tab Red Alert 2", [
                ("Đặt tiền theo số đã nhập", self.ra2_write),
                ("Giữ cố định tiền", self.ra2_freeze),
                ("Bỏ giữ tiền", self.ra2_frozen.clear)])]
        if key in ("l4d1", "l4d2"):
            tab = self.l4d1 if key == "l4d1" else self.l4d2
            return [(g, [(d, lambda c=c: self.send_source(pid, c))
                         for d, c in items])
                    for g, items in l4d.menu_groups(tab.prof,
                                                    tab.choice()[1])]
        # game chạy toàn màn hình nhưng không nhận ra tên: cho chọn cả hai loại mã
        return [(name + ": " + g, items) for k, name in (
            ("gta", "Vice City"), ("cossacks", "Cossacks"))
            for g, items in self.menu_groups(k, pid)]

    def notify(self, text):
        """Báo ở dòng trạng thái và hiện nhanh trên game."""
        self.status.set(text)
        if winapi.IS_WIN and winapi.foreground_pid() != os.getpid() \
                and not self.menu.is_open:
            self.menu.toast(text)

    def send_source(self, pid, cmd):
        def work():
            ok = winapi.source_command(pid, cmd)
            log("source_command %r -> %s" % (cmd, ok))
            self.status.set(("Đã gửi: " if ok else "Game không nhận lệnh: ")
                            + cmd)
        threading.Thread(target=work, daemon=True).start()

    def open_menu(self):
        info = winapi.foreground_info()
        if not info or info[0] == os.getpid():
            return False
        pid, exe, title, rect = info
        key, p = which_game(exe, title)
        if key is None and pid != self.values.pid and (
                exe.lower() in winapi.NON_GAME_EXES
                or not winapi.is_fullscreen(rect)):
            return False           # đang ở app khác, không phải game
        if key in ("l4d1", "l4d2"):          # có VAC: chỉ dùng lệnh của game
            groups = self.menu_groups(key, pid)
        elif key in ("gta", "cossacks"):
            groups = self.menu_groups(key, pid) + self.values.menu_groups(pid)
        else:
            groups = self.values.menu_groups(pid) + self.menu_groups(key, pid)
        ok = self.menu.open(p["name"] if p else title[:40] or exe, groups,
                            pid, rect,
                            MENU_KEYS[self.menu_key.get()])
        log("mở bảng cheat: %s (%s) %r -> %s" % (key, exe, title, ok))
        return ok

    def _poll_hotkeys(self):
        self.status.flush()
        if winapi.IS_WIN and not self.menu.is_open:
            down = winapi.is_key_down(MENU_KEYS[self.menu_key.get()])
            if down and not self.menu_prev:
                self.open_menu()
            self.menu_prev = down
            combo = winapi.is_key_down(0x11) and winapi.is_key_down(0x10)
            down = combo and winapi.is_key_down(0x30)
            if down and not self.toggle_prev:
                self.toggle_visible()
            self.toggle_prev = down
            for i, vk in enumerate(HOTKEY_VKS):
                down = combo and winapi.is_key_down(vk)
                if down and not self.hot_prev[i] and i < len(self.hot_actions):
                    log("phím nóng Ctrl+Shift+%d" % (i + 1))
                    self.status.set("Phím nóng %d được nhận" % (i + 1))
                    self.hot_actions[i]()
                self.hot_prev[i] = down
        self.after(20, self._poll_hotkeys)


if __name__ == "__main__":
    if "--gia-game" in sys.argv:          # game giả cho tự kiểm tra
        import selftest
        sys.exit(selftest.fake_game(sys.argv[-1]))
    if "--tu-kiem" in sys.argv:
        import selftest
        args = sys.argv[sys.argv.index("--tu-kiem") + 1:]
        app = App(update_api=None)
        sys.exit(selftest.run(app, *args[:2]))
    if "--thu-cap-nhat" in sys.argv:      # <địa chỉ máy này> <file kết quả>
        import selftest
        sys.exit(selftest.update_old(*sys.argv[-2:]))
    if "--da-cap-nhat" in sys.argv:
        import selftest
        sys.exit(selftest.update_new(sys.argv[-1]))
    App().mainloop()
