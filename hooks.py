"""Bắt phím/chuột trong lúc bảng cheat mở, để game không nhận và không mất focus."""
import ctypes
import threading
from ctypes import wintypes as wt

import winapi

LRESULT = ctypes.c_ssize_t


class KBD(ctypes.Structure):
    _fields_ = [("vk", wt.DWORD), ("scan", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("extra", ctypes.c_size_t)]


class MSL(ctypes.Structure):
    _fields_ = [("pt", wt.POINT), ("data", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("extra", ctypes.c_size_t)]


if winapi.IS_WIN:
    u32, k32 = winapi.u32, winapi.k32
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)
    u32.SetWindowsHookExW.restype = wt.HANDLE
    u32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HANDLE,
                                      wt.DWORD]
    u32.CallNextHookEx.restype = LRESULT
    u32.CallNextHookEx.argtypes = [wt.HANDLE, ctypes.c_int, wt.WPARAM,
                                   wt.LPARAM]
    u32.UnhookWindowsHookEx.argtypes = [wt.HANDLE]
    u32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
    k32.GetModuleHandleW.restype = wt.HANDLE
    k32.GetModuleHandleW.argtypes = [wt.LPCWSTR]

_BUTTONS = {0x201: ("L", True), 0x202: ("L", False),
            0x204: ("R", True), 0x205: ("R", False)}


class InputGrab:
    """Chặn các phím trong `keys` và chuột, đưa vào hàng đợi `q`:
    ("down", vk) ("up", vk) ("move", dx, dy) ("wheel", bước) ("down"/"up", "L"/"R")
    """

    def __init__(self, keys, q):
        self.keys, self.q = set(keys), q
        self.tid = None
        self.ok = False
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()
        self._ready.wait(2)
        return self.ok

    def stop(self):
        if self.tid:
            u32.PostThreadMessageW(self.tid, 0x12, 0, 0)   # WM_QUIT
        self._thread.join(1)

    def _run(self):
        self.tid = k32.GetCurrentThreadId()
        # Phím đang giữ từ trước: game đã thấy nhấn xuống nên phải thấy cả nhả ra
        before = {vk for vk in self.keys if winapi.is_key_down(vk)}
        held = set()

        def press(name, down):
            """True nếu chặn, không cho tới game."""
            if name in before:
                if not down:
                    before.discard(name)
                return False
            if down:
                held.add(name)
                self.q.put(("down", name))
                return True
            if name in held:
                held.discard(name)
                self.q.put(("up", name))
                return True
            return False

        def kb(n, w, l):
            if n == 0:
                vk = ctypes.cast(l, ctypes.POINTER(KBD)).contents.vk
                if vk in self.keys and press(vk, w in (0x100, 0x104)):
                    return 1
            return u32.CallNextHookEx(None, n, w, l)

        def ms(n, w, l):
            if n == 0:
                m = ctypes.cast(l, ctypes.POINTER(MSL)).contents
                if w == 0x200:
                    p = wt.POINT()
                    u32.GetCursorPos(ctypes.byref(p))
                    self.q.put(("move", m.pt.x - p.x, m.pt.y - p.y))
                    return 1
                if w == 0x20A:
                    d = ctypes.c_short(m.data >> 16).value
                    self.q.put(("wheel", 1 if d < 0 else -1))
                    return 1
                if w in _BUTTONS and press(*_BUTTONS[w]):
                    return 1
            return u32.CallNextHookEx(None, n, w, l)

        kb_proc, ms_proc = HOOKPROC(kb), HOOKPROC(ms)
        mod = k32.GetModuleHandleW(None)
        hk = u32.SetWindowsHookExW(13, kb_proc, mod, 0)
        hm = u32.SetWindowsHookExW(14, ms_proc, mod, 0)
        self.ok = bool(hk)
        self._ready.set()
        if hk:
            msg = wt.MSG()
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
        for h in (hk, hm):
            if h:
                u32.UnhookWindowsHookEx(h)
