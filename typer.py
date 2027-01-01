"""Nạp mã cheat vào GTA Vice City thật nhanh, không bị phím di chuyển chen vào.

Game giữ các chữ vừa gõ trong một ô nhớ (chữ mới nhất đứng đầu) và so với danh
sách mã mỗi khi có chữ mới. Lần đầu app gõ cả mã, đồng thời tìm ra ô nhớ đó.
Các lần sau app ghi sẵn cả mã vào ô nhớ rồi chỉ bấm đúng chữ cuối.
"""
import ctypes
import threading
import time
from ctypes import wintypes as wt

import hooks
import l4d
import winapi

MARK = 0x47545231                 # dấu riêng trên các phím do app gõ
# Phím Windows và Alt: nhả ra một mình là mở Start / menu, giữ thì Win+E, Win+R...
SYSTEM = {0x5B, 0x5C, 0xA4, 0xA5}
MODS = {0xA0, 0xA1, 0xA2, 0xA3} | SYSTEM
NOTHING = 0xE8                    # mã phím không dùng, để Windows bỏ qua Win/Alt
HOLD = 0.045                      # mỗi chữ phải tồn tại ít nhất một khung hình
SLOW = 0.065                      # gõ cả mã: chừa chỗ cho game bị khựng hình
MAX_LOCK = 8.0                    # không bao giờ chặn bàn phím lâu hơn


class LostFocus(Exception):
    """Game không còn ở phía trước: phải ngừng gõ ngay."""


class KeyGate:
    """Tạm chặn bàn phím thật trong lúc gõ, xong thì trả lại đúng trạng thái.

    Người chơi đang giữ W thì sau khi gõ W vẫn đang giữ; đã nhả trong lúc đó thì
    game cũng được báo là đã nhả.
    """

    def __init__(self, pid):
        self.pid = pid

    def check(self):
        if winapi.foreground_pid() != self.pid:
            raise LostFocus()

    def __enter__(self):
        self.check()
        self.real, self.game = set(), set()
        self.until = time.time() + MAX_LOCK
        self.tid, self.ok = None, False
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._ready.wait(1)
        return self

    def __exit__(self, *_):
        if not self.ok:                   # không chặn được thì khỏi trả lại
            self.game &= self.real
            self.real = set(self.game)
        self._sync()
        if self.tid:
            winapi.u32.PostThreadMessageW(self.tid, 0x12, 0, 0)
        self._thread.join(1)
        self._sync()
        return False

    def _sync(self):
        for vk in list(self.game - self.real):
            self.send(vk, False)
        if winapi.foreground_pid() == self.pid:
            for vk in list(self.real - self.game - SYSTEM):
                self.send(vk, True)

    def send(self, vk, down):
        scan = winapi.u32.MapVirtualKeyW(vk, 4)
        flags = (0x8 if scan else 0) | (0x1 if scan >> 8 else 0) \
            | (0 if down else 0x2)
        inp = winapi.INPUT(type=1, ki=winapi.KEYBDINPUT(
            0 if scan else vk, scan & 0xFF, flags, 0, MARK))
        winapi.u32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))
        (self.game.add if down else self.game.discard)(vk)

    def release(self, vks):
        """Nhả các phím game đang thấy là giữ, chờ game nhận ra."""
        held = self.game & set(vks)
        if held & SYSTEM:
            self.send(NOTHING, True)
            self.send(NOTHING, False)
        for vk in held:
            self.send(vk, False)
        if held:
            time.sleep(HOLD)

    def _run(self):
        self.tid = winapi.k32.GetCurrentThreadId()

        def kb(n, w, l):
            if n == 0:
                k = ctypes.cast(l, ctypes.POINTER(hooks.KBD)).contents
                if k.extra == MARK:
                    # Cho thẳng vào game, không qua Unikey và các app bắt phím khác
                    return 0
                down = w in (0x100, 0x104)
                late = time.time() > self.until
                for keys in ((self.real, self.game) if late else (self.real,)):
                    (keys.add if down else keys.discard)(k.vk)
                if not late:
                    return 1
            return winapi.u32.CallNextHookEx(None, n, w, l)

        proc = hooks.HOOKPROC(kb)
        h = winapi.u32.SetWindowsHookExW(
            13, proc, winapi.k32.GetModuleHandleW(None), 0)
        # Chụp trạng thái SAU khi đã chặn: không sót phím nhấn đúng lúc chuyển giao
        self.real |= {vk for vk in range(8, 255) if vk not in (16, 17, 18)
                      and winapi.is_key_down(vk)}
        self.game |= self.real
        self.ok = bool(h)
        self._ready.set()
        if h:
            msg = wt.MSG()
            while winapi.u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
            winapi.u32.UnhookWindowsHookEx(h)


def type_all(gate, code):
    """Gõ liền các chữ: nhả chữ trước và nhấn chữ sau trong cùng một nhịp."""
    gate.release(MODS | {ord(c) for c in code})
    time.sleep(SLOW)             # game xử lý xong các phím nhấn trước khi chặn
    last = None
    for c in code:
        vk = ord(c)
        if last is not None:
            gate.send(last, False)
            gate.check()
            if last == vk:                # hai chữ giống nhau: phải nhả hẳn
                time.sleep(SLOW)
        gate.send(vk, True)
        time.sleep(SLOW)
        last = vk
    gate.send(last, False)
    gate.check()


def module_span(pid):
    """(địa chỉ, kích thước) của file .exe game trong bộ nhớ."""
    mods = winapi.list_modules(pid)
    return mods[0][1:] if mods else (0, 0)


class CheatTyper:
    KEY = "vc_buffer"

    def __init__(self, log):
        self.log = log
        self.span = module_span           # đổi được khi tự kiểm tra
        self.lock = threading.Lock()

    def send(self, pid, code):
        """Nạp một mã. Trả về "nhanh" hoặc "gõ"."""
        code = code.upper()
        with self.lock:
            t = time.time()
            proc = None
            try:
                proc = winapi.Process(pid)
                base, size = self.span(pid)
            except OSError as e:
                self.log("không mở được bộ nhớ game: %s" % e)
                base = size = 0
            try:
                exe = winapi.process_name(pid).lower()
                how = "nhanh" if size and self._instant(
                    pid, proc, exe, base, size, code) else "gõ"
                if how == "gõ":
                    self._typed(pid, proc, exe, base, size, code)
            finally:
                if proc:
                    proc.close()
            self.log("nạp mã %s: %s, %.2f giây" % (code, how, time.time() - t))
            return how

    def forget(self):
        l4d.save_settings(self.KEY, {})

    def _instant(self, pid, proc, exe, base, size, code):
        known = l4d.load_settings().get(self.KEY, {}).get(exe)
        if not known or known[1] != size:
            return False
        addr = base + known[0]
        now = proc.read(addr, 30)
        if not now or any(b and not 32 <= b < 127 for b in now):
            return False                  # không còn giống ô chứa chữ
        rest = code[-2::-1].encode()
        full = code[::-1].encode()
        last = ord(code[-1])
        ok = False
        with KeyGate(pid) as gate:
            gate.release(MODS | {last})
            # phím vừa nhấn trước khi chặn: chờ game xử lý xong đã
            time.sleep(HOLD)
            gate.check()
            if not proc.write(addr, rest):
                return False
            gate.send(last, True)
            end = time.time() + 0.3
            while not ok and time.time() < end:
                time.sleep(0.004)
                # game nhận chữ cuối thì ô nhớ thành đúng mã viết ngược
                ok = proc.read(addr, len(full)) == full
            gate.send(last, False)
        if not ok:
            self.log("ô nhớ %s không đúng nữa (%r), tìm lại" % (
                hex(known[0]), proc.read(addr, 30)))
            self.forget()
        return ok

    def _typed(self, pid, proc, exe, base, size, code):
        full = code[::-1].encode()
        before = self._find(proc, base, size, full)
        with KeyGate(pid) as gate:
            type_all(gate, code)
            # tìm khi bàn phím còn bị chặn, kẻo chữ mới đẩy mã lệch chỗ
            time.sleep(0.05)
            new = self._find(proc, base, size, full) - before
        if not size:
            return
        self.log("tìm ô nhớ mã cheat: %s (trước đó %d)" % (
            [hex(a - base) for a in sorted(new)[:5]], len(before)))
        if len(new) == 1:
            d = l4d.load_settings().get(self.KEY, {})
            d[exe] = [new.pop() - base, size]
            l4d.save_settings(self.KEY, d)

    @staticmethod
    def _find(proc, base, size, text):
        found = set()
        if not size:
            return found
        for start, length in proc.all_regions():
            lo, hi = max(start, base), min(start + length, base + size)
            for a in range(lo, hi, winapi.CHUNK):
                data = proc.read(a, min(winapi.CHUNK + 32, hi - a)) or b""
                i = data.find(text)
                while i != -1:
                    found.add(a + i)
                    i = data.find(text, i + 1)
        return found
