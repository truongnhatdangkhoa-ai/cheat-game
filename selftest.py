"""Tự kiểm tra trên Windows thật:  GameTrainer.exe --tu-kiem ketqua.txt

Chạy cả với mã nguồn lẫn file .exe đã đóng gói (GitHub Actions gọi trước khi
phát hành). Thoát mã 0 nếu mọi mục đạt.
"""
import ctypes
import os
import subprocess
import threading
import time
import tkinter as tk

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


def run(app, out_path, shots=None):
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
        return len(tabs) == 5, "%d tab" % len(tabs)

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

    def t_nav():
        app.gta_list.selection_clear(0, "end")
        for _ in range(2):
            in_thread(app, lambda: combo(0x11, 0x10, 0x28), 0.15)
        return app.gta_list.curselection() == (1,), \
            repr(app.gta_list.curselection())

    def t_toggle():
        hwnd = winapi.toplevel_hwnd(app.winfo_id())
        seen = []
        for _ in range(4):
            in_thread(app, lambda: combo(0x2D), 0.2)
            seen.append(bool(winapi.u32.IsWindowVisible(hwnd)))
        return seen == [False, True, False, True], repr(seen)

    def t_cfg():
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = profiles.write_l4d_cfg(d, [("F5", "god")],
                                       ["sv_infinite_ammo 1"])
            with open(p, encoding="utf-8") as f:
                txt = f.read()
        return 'bind "F5" "god"' in txt and "sv_infinite_ammo 1" in txt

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
                     ("chọn mã bằng Ctrl+Shift+Xuống", t_nav),
                     ("ẩn/hiện bằng Insert", t_toggle),
                     ("file cfg Left 4 Dead", t_cfg)):
        check(name, fn)
    lines.append("KET QUA: %s" % ("DAT" if not bad else "%d LOI" % bad))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 1 if bad else 0
