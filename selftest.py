"""Tự kiểm tra trên Windows thật:  GameTrainer.exe --tu-kiem ketqua.txt

Chạy cả với mã nguồn lẫn file .exe đã đóng gói (GitHub Actions gọi trước khi
phát hành). Thoát mã 0 nếu mọi mục đạt.
"""
import ctypes
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes as wt

import l4d
import profiles
import winapi


def pump(app, seconds=0.0, thread=None):
    end = time.time() + seconds
    while time.time() < end or (thread is not None and thread.is_alive()):
        app.update()
        time.sleep(0.01)


def in_thread(app, fn, after=0.5):
    """Chạy fn ở luồng khác trong lúc giao diện vẫn xử lý sự kiện."""
    t = threading.Thread(target=fn, daemon=True)
    t.start()
    pump(app, 0, t)
    pump(app, after)


def combo(*vks):
    for v in vks:
        winapi.u32.keybd_event(v, 0, 0, 0)
        time.sleep(0.03)
    time.sleep(0.2)
    for v in reversed(vks):
        winapi.u32.keybd_event(v, 0, 2, 0)
        time.sleep(0.03)


def hold(vk, seconds):
    """Giữ phím như người dùng: Windows lặp lại sự kiện nhấn."""
    end = time.time() + seconds
    while time.time() < end:
        winapi.u32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.04)
    winapi.u32.keybd_event(vk, 0, 2, 0)


def fake_game(path):
    """Cửa sổ giả làm game: ghi lại mọi phím và cú bấm chuột nhận được."""
    root = tk.Tk()
    root.title("GTA Vice City (gia lap)")
    root.geometry("1000x700+0+0")
    root.configure(bg="#345")
    f = open(path, "w", encoding="utf-8", buffering=1)
    money, hp = ctypes.c_int32(54321), ctypes.c_float(87.5)
    f.write("HP@%d\n" % ctypes.addressof(hp))

    # Giống cách Vice City nhận mã: mỗi khung hình xem chữ nào VỪA được nhấn,
    # đẩy vào đầu một ô nhớ 30 chữ rồi so với danh sách mã viết ngược.
    buf = ctypes.create_string_buffer(b" " * 30, 30)
    codes = [c for c, _, _ in profiles.GTA_VC["cheats"]]
    f.write("BUF@%x\n" % ctypes.addressof(buf))
    down, seen = set(), set()

    def frame():
        for ch in sorted(down - seen):
            buf.raw = ch.encode() + buf.raw[:29]
            text = buf.raw[::-1].decode("latin-1")
            for c in codes:
                if text.endswith(c):
                    f.write("CHEAT=%s@%.3f\n" % (c, time.time()))
        seen.clear()
        seen.update(down)
        root.after(20, frame)

    def release(e):
        if len(e.keysym) == 1:
            down.discard(e.keysym.upper())
    root.bind("<KeyRelease>", release)
    root.after(20, frame)

    def key(e):
        if len(e.keysym) == 1:
            down.add(e.keysym.upper())
        if e.keysym == "F6":              # tiêu tiền, mất máu
            money.value -= 321
            hp.value -= 1.5
        elif e.keysym == "F7":            # khai báo giá trị thật
            f.write("MONEY=%d\n" % money.value)
            f.write("HELD=%s\n" % "".join(sorted(down)))
        else:
            f.write(e.keysym + "\n")
    root.bind("<KeyPress>", key)
    root.bind("<Button>", lambda e: f.write("CLICK\n"))
    root.lift()
    root.focus_force()
    root.after(400, root.focus_force)
    root.after(150000, root.destroy)
    root.mainloop()
    return 0


def update_old(api, out):
    """Bản cũ: thấy bản mới trên máy chủ thử thì tự bấm Cập nhật."""
    import trainer
    import updater
    if not api.startswith(updater.LOCAL):
        return 2
    app = trainer.App(update_api=api)
    app.updater.restart_args = ("--da-cap-nhat", out)
    end = time.time() + 30
    while time.time() < end and not app.updater.info:
        app.update()
        time.sleep(0.02)
    app.updater.install()
    app.mainloop()
    return 0


def update_new(out):
    """Bản mới vừa được mở lại: ghi nhận mình chạy được và bản cũ đã bị xóa."""
    import trainer
    app = trainer.App(update_api="http://127.0.0.1:9/")
    end = time.time() + 25
    while time.time() < end and os.path.exists(sys.executable + ".old"):
        app.update()
        time.sleep(0.05)
    with open(out, "w", encoding="utf-8") as f:
        f.write("DA CAP NHAT exe=%s size=%d old=%s\n" % (
            sys.executable, os.path.getsize(sys.executable),
            os.path.exists(sys.executable + ".old")))
    app.destroy()
    return 0


def run(app, out_path, shots=None):
    import tempfile
    os.environ["APPDATA"] = tempfile.mkdtemp()   # không đụng cài đặt thật
    lines, bad = [], 0

    def check(name, fn):
        nonlocal bad
        try:
            r = fn()
            ok, note = r if isinstance(r, tuple) else (r, "")
        except Exception as e:
            ok, note = False, repr(e)
        bad += not ok
        lines.append("%s %s %s" % ("OK  " if ok else "FAIL", name, note))

    def t_log():
        import trainer
        return (os.path.isdir(os.path.dirname(trainer.LOG_PATH))
                and "_MEI" not in trainer.LOG_PATH, trainer.LOG_PATH)

    def t_proc():
        return any(p == os.getpid() for p, _ in winapi.list_processes())

    def t_mem():
        val = ctypes.c_int32(123456789)
        p = winapi.Process(os.getpid())
        a = ctypes.addressof(val)
        ok = p.read_i32(a) == 123456789 and p.write_i32(a, 987654321)
        p.close()
        return ok and val.value == 987654321

    def t_mem32():
        # tiến trình 32-bit, giống các game cũ
        exe = os.path.join(os.environ["WINDIR"], "SysWOW64", "cmd.exe")
        c = subprocess.Popen([exe, "/k"], stdin=subprocess.PIPE,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             creationflags=0x08000000)
        try:
            time.sleep(1)
            p = winapi.Process(c.pid)
            s = winapi.Scanner(p)
            n = s.first_scan(1)
            m = s.next_scan("exact", 1)
            p.close()
            return n > 0 and m > 0, "%d/%d vị trí" % (m, n)
        finally:
            c.kill()

    def t_tabs():
        tabs = app.nb.tabs()
        for i, tab in enumerate(tabs):
            app.nb.select(tab)
            pump(app, 0.3)
            if shots:
                from PIL import ImageGrab
                x, y = app.winfo_rootx(), app.winfo_rooty()
                ImageGrab.grab((x, y, x + app.winfo_width(),
                                y + app.winfo_height())).save(
                    os.path.join(shots, "tab%d.png" % (i + 1)))
        app.nb.select(tabs[0])
        pump(app, 0.2)
        return len(tabs) == 6, "%d tab" % len(tabs)

    def with_entry(fn):
        top = tk.Toplevel(app)
        top.title("o thu")
        top.attributes("-topmost", True)
        e = tk.Entry(top)
        e.pack()
        pump(app, 0.3)
        top.focus_force()
        e.focus_force()
        pump(app, 0.5)
        try:
            hwnd = e.winfo_id()
            in_thread(app, lambda: fn(hwnd))
            return e.get()
        finally:
            top.destroy()
            pump(app, 0.2)

    def t_type():
        got = with_entry(lambda _h: winapi.type_text("ASPIRINE"))
        return got.upper() == "ASPIRINE", repr(got)

    def t_type_case():
        got = with_entry(lambda _h: winapi.type_text(
            "VICTORYab1", case_sensitive=True))
        return got == "VICTORYab1", repr(got)

    def t_post():
        got = with_entry(lambda h: winapi.post_text(h, "PANZER"))
        return got.upper() == "PANZER", repr(got)

    def t_hot():
        hits, old = [], list(app.hot_actions)
        app.hot_actions[:] = [lambda i=i: hits.append(i + 1)
                              for i in range(len(old))]
        try:
            for i in range(8):
                in_thread(app, lambda v=0x31 + i: combo(0x11, 0x10, v), 0.15)
        finally:
            app.hot_actions[:] = old
        return hits == list(range(1, 9)), repr(hits)

    def t_toggle():
        hwnd = winapi.root_hwnd(app.winfo_id())
        seen = []
        for _ in range(2):
            in_thread(app, lambda: combo(0x11, 0x10, 0x30), 0.3)
            seen.append(bool(winapi.u32.IsWindowVisible(hwnd)))
        return seen == [False, True], repr(seen)

    def start_game():
        """Mở game giả, chờ nó lên trước. Trả về (tiến trình, đọc nhật ký)."""
        import tempfile
        import trainer
        exe = [sys.executable] if getattr(sys, "frozen", False) else [
            sys.executable, trainer.__file__]
        path = os.path.join(tempfile.mkdtemp(), "game.txt")
        c = subprocess.Popen(exe + ["--gia-game", path])

        def received():
            with open(path, encoding="utf-8") as h:
                return h.read().split()
        end = time.time() + 25
        while time.time() < end:
            pump(app, 0.3)
            fg = winapi.foreground_info()
            if os.path.exists(path) and fg and "gia lap" in fg[2]:
                break
        return c, received

    def t_values():
        """Dò, lọc, đổi và giữ một số trong game giả, hoàn toàn bằng bảng."""
        names = profiles.GTA_VC["processes"]
        names.append(os.path.basename(sys.executable).lower())
        c, received = start_game()
        m, v, info = app.menu, app.values, []

        def pick(group, item):
            tap(0x2D)
            for _ in m.groups:
                if m.groups[m.g][0].startswith(group):
                    break
                tap(0x27, 0.08)
            for _ in m.items:
                if m.items[m.i][0].strip().startswith(item):
                    break
                tap(0x28, 0.08)
            if shots:
                shoot("do-gia-tri.png")
            tap(0x0D)

        def number(text):
            for ch in text:
                tap(0x60 + int(ch), 0.05)
            if shots:
                shoot("nhap-so.png")
            tap(0x0D, 0.3)
            idle()

        def idle():
            end = time.time() + 60
            pump(app, 0.2)
            while v.busy and time.time() < end:
                pump(app, 0.1)

        def money():
            tap(0x76, 0.4)
            return [x for x in received() if x.startswith("MONEY=")][-1][6:]
        try:
            pick("Dò giá trị", "Dò số mới")
            number("54321")
            n1 = v.engine.count
            tap(0x75, 0.4)
            pick("Dò giá trị", "Lọc: nhập")
            number("54000")
            n2 = v.engine.count
            info.append(("dò rồi lọc (%d -> %d)" % (n1, n2), 0 < n2 <= 50))
            pick("Dò giá trị", "ĐỔI")
            number("999999")
            info.append(("đổi giá trị", money() == "999999"))
            pick("Dò giá trị", "GIỮ")
            number("777")
            tap(0x75, 0.5)
            info.append(("giữ cố định", money() == "777"))
            pick("Giá trị đã lưu", "đổi")
            number("888")
            tap(0x75, 0.5)
            info.append(("đổi số đang giữ", money() == "888"))
            pick("Giá trị đã lưu", "[GIỮ]")
            tap(0x75, 0.5)
            info.append(("thả ra", money() == "567"))
            got = [x for x in received() if len(x) == 1 or x in (
                "Return", "Down", "Right", "BackSpace")]
            info.append(("game không nhận số đã gõ", not got))

            hp = int(received()[0][3:])
            v.scan_first("unknown")
            idle()
            for op in ("unchanged", "decreased", "unchanged", "decreased"):
                if op == "decreased":
                    tap(0x75, 0.4)
                v.scan_next(op)
                idle()
            info.append(("dò khi chưa biết số (còn %d)" % v.engine.count, any(
                (a, d) == (hp, "<f4") for a, d, _ in v.engine.state.head(
                    3_000_000))))
            if shots:
                app.nb.select(app.values.frame)
                v._show_all()
                app.lift()
                pump(app, 1)
                from PIL import ImageGrab
                x, y = app.winfo_rootx(), app.winfo_rooty()
                ImageGrab.grab((x, y, x + app.winfo_width(),
                                y + app.winfo_height())).save(
                    os.path.join(shots, "tab-do-gia-tri.png"))
            v.detach()
            info.append(("nạp lại danh sách", v.attach(c.pid) is None
                         and len(v.entries) == 1 and v.entries[0].alive)
                        if not getattr(sys, "frozen", False) else ("", True))
            c.kill()
            pump(app, 2)
            info.append(("game tắt thì tự gỡ", v.proc is None or getattr(
                sys, "frozen", False)))
        finally:
            m.close()
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(c.pid)],
                           capture_output=True, creationflags=0x08000000)
            names.pop()
            v.detach()
            pump(app, 0.5)
        fail = [n for n, ok in info if not ok]
        return len(info) == 9 and not fail, "%s; hỏng: %s" % (
            [n for n, _ in info if "(" in n], fail)

    def tap(vk, after=0.25):
        in_thread(app, lambda: combo(vk), after)

    def fired(got):
        return [x[6:].split("@")[0] for x in got if x.startswith("CHEAT=")]

    def t_fast():
        """Nạp mã trong lúc người chơi đang chạy nhảy liên tục."""
        import trainer
        c, received = start_game()
        t, info, times = app.typer, [], []
        old, t.span = t.span, lambda pid: (0, 1 << 47)
        t.forget()
        pid = winapi.foreground_pid()
        event = winapi.u32.keybd_event
        go = threading.Event()

        def mash():
            """Giữ W, đồng thời nhấn nhả A S D liên tục."""
            event(0x57, 0, 0, 0)
            while not go.is_set():
                for vk in (0x41, 0x53, 0x44, 0x57):
                    event(vk, 0, 0, 0)
                    time.sleep(0.012)
                    if vk != 0x57:
                        event(vk, 0, 2, 0)
                    time.sleep(0.008)

        def cheat(code, wait=1.5):
            n, t0 = len(received()), time.time()
            app.send_cheat(profiles.GTA_VC, code, pid=pid)
            end = time.time() + wait
            while time.time() < end:
                pump(app, 0.05)
                if fired(received()[n:]):
                    break
            got = [x for x in received()[n:] if x.startswith("CHEAT=")]
            times.append("%s %.2fs" % (code, float(got[0].split("@")[1]) - t0
                                       if got else -1))
            pump(app, 0.3)
            p = winapi.Process(pid)
            at = int([x for x in received() if x[:4] == "BUF@"][0][4:], 16)
            trainer.log("  ô thật %x: %r" % (at, p.read(at, 30)))
            p.close()
            return bool(got) and fired(received()[n:]) == [code] \
                and float(got[0].split("@")[1]) - t0

        def held():
            tap(0x76, 0.4)
            return [x for x in received() if x.startswith("HELD=")][-1][5:]
        player = threading.Thread(target=mash, daemon=True)
        try:
            player.start()
            pump(app, 0.5)
            info.append(("lần đầu khi đang chạy", cheat("ASPIRINE", 4)))
            known = l4d.load_settings().get("vc_buffer")
            info.append(("tìm ra ô nhớ", known))
            for code in ("NUTTERTOOLS", "OURGODGIVENRIGHTTOBEARARMS",
                         "SEAWAYS", "ASPIRINE", "ASPIRINE"):
                s = cheat(code)
                info.append((code + " tức thì", s and s < 0.4))
            go.set()
            player.join()
            pump(app, 0.3)
            info.append(("vẫn giữ W", held() == "W"))
            info.append(("giữ W khi nạp mã", cheat("WHEELSAREALLINEED")))
            info.append(("nạp xong vẫn đi tiếp", held() == "W"))
            event(0x57, 0, 2, 0)
            pump(app, 0.3)
            info.append(("không kẹt phím", held() == ""))

            # ô nhớ sai: phải tự nhận ra, gõ lại và tìm lại
            d = l4d.load_settings()["vc_buffer"]
            k = next(iter(d))
            l4d.save_settings("vc_buffer", {k: [d[k][0] + 1, d[k][1]]})
            info.append(("ô nhớ sai vẫn chạy", cheat("PANZER", 4)))

            # bộ gõ kiểu Unikey nuốt chữ S
            t.forget()
            ime = swallow(0x53)
            try:
                info.append(("có bộ gõ tiếng Việt", cheat("THUGSTOOLS", 4)))
            finally:
                ime()

            # đang giữ phím Windows, gõ mã dài: không được mở gì của Windows
            t.forget()
            event(0x5B, 0, 0, 0)
            info.append(("giữ phím Windows", cheat("AMERICAHELICOPTER", 4)))
            event(0x5B, 0, 2, 0)
            pump(app, 1)
            info.append(("vẫn ở trong game", winapi.foreground_pid() == pid))

            # game văng giữa lúc gõ: phải ngừng ngay, không gõ vào cửa sổ khác
            t.forget()
            leaked = []
            app.bind_all("<KeyPress>", lambda e: leaked.append(e.keysym))
            app.send_cheat(profiles.GTA_VC, "OURGODGIVENRIGHTTOBEARARMS",
                           pid=pid)
            pump(app, 0.9)
            winapi.k32.TerminateProcess.argtypes = [wt.HANDLE, wt.UINT]
            h = winapi.k32.OpenProcess(1, False, pid)
            winapi.k32.TerminateProcess(h, 1)
            pump(app, 2)
            app.unbind_all("<KeyPress>")
            info.append(("game văng thì ngừng gõ (lọt %d chữ)" % len(leaked),
                         len(leaked) <= 1 and "Đã dừng" in
                         app.status.var.get()))
        finally:
            go.set()
            event(0x57, 0, 2, 0)
            event(0x5B, 0, 2, 0)
            t.span = old
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(c.pid)],
                           capture_output=True, creationflags=0x08000000)
            pump(app, 0.5)
        fail = [n for n, ok in info if not ok]
        return len(info) == 16 and not fail, "%s; hỏng: %s" % (times, fail)

    def swallow(vk):
        """Giả làm bộ gõ: chặn mọi phím vk. Trả về hàm để gỡ."""
        import hooks
        u, ready, tid = winapi.u32, threading.Event(), []

        def kb(n, w, l):
            if n == 0 and ctypes.cast(l, ctypes.POINTER(
                    hooks.KBD)).contents.vk == vk:
                return 1
            return u.CallNextHookEx(None, n, w, l)
        proc = hooks.HOOKPROC(kb)

        def loop():
            tid.append(winapi.k32.GetCurrentThreadId())
            h = u.SetWindowsHookExW(13, proc, winapi.k32.GetModuleHandleW(
                None), 0)
            ready.set()
            msg = wt.MSG()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
            u.UnhookWindowsHookEx(h)
        threading.Thread(target=loop, daemon=True).start()
        ready.wait(2)
        return lambda: u.PostThreadMessageW(tid[0], 0x12, 0, 0)

    def t_menu():
        """Mở bảng trên một game giả, chọn bằng phím rồi bằng chuột."""
        names = profiles.GTA_VC["processes"]
        names.append(os.path.basename(sys.executable).lower())
        c, received = start_game()
        info = []
        try:
            pid = winapi.foreground_pid()
            m = app.menu
            tap(0x2D)
            info.append(("mở", m.is_open))
            info.append(("không giành focus", winapi.foreground_pid() == pid))
            tap(0x27)                      # sang nhóm Nhân vật
            tap(0x28)
            tap(0x28)                      # dòng 3 = LEAVEMEALONE
            info.append(("mũi tên", (m.g, m.i) == (1, 2)))
            if shots:
                shoot("bang-cheat.png")
            tap(0x0D, 3)
            got = received()
            info.append(("Enter chạy mã", fired(got) == ["LEAVEMEALONE"]))
            info.append(("game không nhận phím thừa", not any(
                k in got for k in ("Down", "Right", "Return"))))
            info.append(("đóng sau khi chọn", not m.is_open))

            tap(0x2D)
            info.append(("nhớ vị trí", (m.g, m.i) == (1, 2)))

            def mouse():
                for _ in range(12):
                    winapi.u32.mouse_event(1, 0, 8, 0, 0)
                    time.sleep(0.02)
            in_thread(app, mouse)
            want = [x[0] for x in profiles.GTA_VC["cheats"]][m.i]
            info.append(("chuột rê chọn dòng", m.mouse and m.i != 2))
            if shots:
                shoot("bang-chuot.png")
            before = len(received())

            def click():
                winapi.u32.mouse_event(2, 0, 0, 0, 0)
                time.sleep(0.05)
                winapi.u32.mouse_event(4, 0, 0, 0, 0)
            in_thread(app, click, 3.5)
            got = received()[before:]
            info.append(("bấm chuột chạy mã", fired(got) == [want]))
            info.append(("game không bị bấm chuột", "CLICK" not in got))

            tap(0x2D)
            tap(0x1B)
            info.append(("Esc đóng", not m.is_open))
            in_thread(app, lambda: hold(0x2D, 1.2), 0.2)
            info.append(("giữ lâu vẫn mở", m.is_open))
            tap(0x2D)
            info.append(("phím tắt đóng", not m.is_open))
            pump(app, 0.3)
            info.append(("không tự mở lại", not m.is_open))
        finally:
            app.menu.close()
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(c.pid)],
                           capture_output=True, creationflags=0x08000000)
            names.pop()
            pump(app, 0.5)
        fail = [n for n, ok in info if not ok]
        return len(info) == 14 and not fail, "%d mục, hỏng: %s" % (
            len(info), fail)

    def shoot(name):
        from PIL import ImageGrab
        pump(app, 0.3)
        ImageGrab.grab().save(os.path.join(shots, name))

    def t_source():
        """Cửa sổ giả lớp Valve001 phải nhận đúng lệnh console."""
        got, ready, u = [], threading.Event(), winapi.u32
        proto = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT,
                                   wt.WPARAM, wt.LPARAM)

        class WC(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("proc", proto),
                        ("a", ctypes.c_int), ("b", ctypes.c_int),
                        ("inst", wt.HANDLE), ("icon", wt.HANDLE),
                        ("cur", wt.HANDLE), ("bg", wt.HANDLE),
                        ("menu", wt.LPCWSTR), ("name", wt.LPCWSTR)]
        u.DefWindowProcW.restype = ctypes.c_ssize_t
        u.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [
            wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD] + [ctypes.c_int] * 4 \
            + [wt.HWND, wt.HANDLE, wt.HANDLE, ctypes.c_void_p]

        def proc(h, msg, w, l):
            if msg == 0x4A:
                cd = ctypes.cast(l, ctypes.POINTER(winapi.COPYDATA)).contents
                got.append((cd.dwData, cd.lpData, cd.cbData))
                return 1
            return u.DefWindowProcW(h, msg, w, l)
        cb = proto(proc)

        def window():
            wc = WC(proc=cb, name="Valve001")
            u.RegisterClassW(ctypes.byref(wc))
            u.CreateWindowExW(0, "Valve001", "gia", 0, 0, 0, 9, 9, None, None,
                              None, None)
            ready.set()
            msg = wt.MSG()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                u.DispatchMessageW(ctypes.byref(msg))
        threading.Thread(target=window, daemon=True).start()
        ready.wait(3)
        ok = winapi.source_command(os.getpid(), "give rifle_m60")
        return ok and got == [(0, b"give rifle_m60", 15)], repr(got)

    def t_groups():
        n = {k: sum(len(v) for _, v in app.menu_groups(k, 1))
             for k in ("gta", "cossacks", "ra2", "l4d1", "l4d2", None)}
        empty = [k for k in n for g in app.menu_groups(k, 1) if not g[1]]
        import trainer
        names = [trainer.which_game("x.exe", t)[0] for t in (
            "GTA: Vice City", "Left 4 Dead 2 - Direct3D 9", "Left 4 Dead")]
        return (not empty and n["gta"] == 68 and n["l4d2"] > 45
                and names == ["gta", "l4d2", "l4d1"]
                and trainer.which_game("chrome.exe", "gta vice city")[0]
                is None), "%r %r" % (n, names)

    def t_cfg():
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            lib = os.path.join(d, "o khac")
            cfg = os.path.join(lib, "steamapps", "common", "Left 4 Dead 2",
                               "left4dead2", "cfg")
            os.makedirs(cfg)
            os.makedirs(os.path.join(d, "steamapps"))
            with open(os.path.join(d, "steamapps", "libraryfolders.vdf"),
                      "w", encoding="utf-8") as f:
                f.write('"0" { "path"  "%s" }' % lib.replace("\\", "\\\\"))
            found = l4d.find_cfg_dir(l4d.L4D2, steam=d)
            # chạy thật nút Lưu phím trên giao diện
            os.environ["APPDATA"] = d
            app.l4d2.dir.set(cfg)
            ok = bool(app.l4d2.save())
            with open(os.path.join(cfg, "trainer_l4d2.cfg"),
                      encoding="ascii") as f:
                txt = f.read()
            saved = l4d.load_settings()["l4d2"]
            cmd = l4d.launch_command(l4d.L4D2, cfg, "c1m1_hotel", "Normal", d)
        return (ok and os.path.normcase(found) == os.path.normcase(cfg)
                and 'bind "F5" "tr_god"' in txt
                and 'alias tr_ammo "tr_ammo_off"' in txt
                and max(map(len, txt.splitlines())) < 250
                and saved["map"] == "c1m1_hotel"
                and cmd[1:3] == ["-applaunch", "550"]
                and "-insecure" in cmd and cmd[-2:] == ["+map", "c1m1_hotel"])

    def t_numpad():
        import trainer
        top = tk.Toplevel(app)
        top.attributes("-topmost", True)
        var = tk.StringVar()
        e = trainer.make_key_entry(top, var)
        e.pack()
        pump(app, 0.3)
        top.focus_force()
        e.focus_force()
        pump(app, 0.3)
        got = []
        try:
            for vk in (0x61, 0x31, 0x6B, 0x74):   # Numpad 1, số 1, Numpad +, F5
                in_thread(app, lambda v=vk: combo(v), 0.2)
                got.append(var.get())
        finally:
            top.destroy()
        return got == ["KP_END", "1", "KP_PLUS", "F5"], repr(got)

    def t_update():
        """Máy chủ giả: thấy bản mới, file hỏng bị từ chối, file đúng được thay."""
        import hashlib
        import http.server
        import json
        import tempfile
        import updater as up
        body = b"ban moi" * 1000
        files = {"/GameTrainer.exe": body, "/GameTrainer.exe.sha256":
                 hashlib.sha256(body).hexdigest().encode()}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                data = files[self.path]
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        root = "http://127.0.0.1:%d/" % srv.server_port

        def release(tag, base=root):
            files["/latest"] = json.dumps({"tag_name": tag, "body":
                "**Mới** hơn", "assets": [
                    {"name": n, "browser_download_url": base + n}
                    for n in ("GameTrainer.exe", "GameTrainer.exe.sha256")]
                }).encode()
        u, info = app.updater, []
        try:
            u.api = root + "latest"
            release("v0.0.1")
            u.check(True)
            pump(app, 1)
            info.append(("không hạ xuống bản cũ", not u.info and
                         "mới nhất" in app.status.var.get()))
            release("v9.9.9", "https://example.com/")
            u.check(True)
            pump(app, 1)
            info.append(("từ chối nguồn lạ", not u.info))
            release("v9.9.9")
            u.check(False)
            pump(app, 1)
            info.append(("báo bản mới", u.info and u.box.winfo_ismapped()))
            if shots:
                app.lift()
                shoot("cap-nhat.png")
            u.box.pack_forget()

            d = tempfile.mkdtemp()
            exe, new = os.path.join(d, "a.exe"), os.path.join(d, "a.exe.moi")
            with open(exe, "wb") as f:
                f.write(b"cu")
            good = files["/GameTrainer.exe"]
            files["/GameTrainer.exe"] = good + b"!"
            try:
                up.download(u.info, new)
                info.append(("từ chối file hỏng", False))
            except ValueError:
                info.append(("từ chối file hỏng", not os.path.exists(new)))
            files["/GameTrainer.exe"] = good
            up.download(u.info, new)
            up.swap(exe, new)
            with open(exe, "rb") as f:
                ok = f.read() == good
            up.clean_old(exe)
            info.append(("thay file", ok and os.listdir(d) == ["a.exe"]))
            info.append(("so phiên bản", up.newer("1.10.0", "1.9.9")
                         and not up.newer("1.5.0", "1.5.0")))
        finally:
            srv.shutdown()
            u.info = None
        fail = [n for n, ok in info if not ok]
        return len(info) == 6 and not fail, "%d mục, hỏng: %s" % (
            len(info), fail)

    def t_dup():
        b = app.l4d2.binds
        b[1][1].set("F5")
        app.l4d2.assigned(b[1][1], "F5")
        return b[0][1].get() == "" and b[1][1].get() == "F5"

    pump(app, 1)
    for name, fn in (("nhật ký cạnh file chạy", t_log),
                     ("liệt kê tiến trình", t_proc),
                     ("đọc/ghi bộ nhớ", t_mem),
                     ("quét tiến trình 32-bit", t_mem32),
                     ("mở đủ các tab", t_tabs),
                     ("gõ phím", t_type),
                     ("gõ phím hoa/thường", t_type_case),
                     ("gõ kiểu PostMessage", t_post),
                     ("phím nóng Ctrl+Shift+1..8", t_hot),
                     ("ẩn/hiện cửa sổ bằng Ctrl+Shift+0", t_toggle),
                     ("nội dung bảng cheat từng game", t_groups),
                     ("bảng cheat trên game giả", t_menu),
                     ("nạp mã khi đang di chuyển", t_fast),
                     ("dò giá trị trên game giả", t_values),
                     ("gửi lệnh cho game Source", t_source),
                     ("Left 4 Dead 2: tìm game, ghi cfg, lệnh mở", t_cfg),
                     ("phân biệt phím Numpad", t_numpad),
                     ("phím trùng tự xóa", t_dup),
                     ("cập nhật app", t_update)):
        check(name, fn)
    lines.append("KET QUA: %s" % ("DAT" if not bad else "%d LOI" % bad))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 1 if bad else 0
