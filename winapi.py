"""Lớp bọc Windows API: đọc/ghi bộ nhớ tiến trình, gửi phím, tìm cửa sổ.

Chỉ chạy đầy đủ trên Windows. Trên hệ điều hành khác, import vẫn được
(để test logic) nhưng các hàm gọi Windows API sẽ báo lỗi.
"""
import ctypes
import os
import struct
import time
from ctypes import wintypes as wt

IS_WIN = hasattr(ctypes, "windll")

if IS_WIN:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32 = ctypes.WinDLL("user32", use_last_error=True)

    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.CloseHandle.argtypes = [wt.HANDLE]
    k32.ReadProcessMemory.argtypes = [
        wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t)]
    k32.WriteProcessMemory.argtypes = [
        wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t)]
    k32.VirtualQueryEx.argtypes = [
        wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
    k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.c_void_p]
    k32.GetProcessTimes.argtypes = [wt.HANDLE] + [ctypes.c_void_p] * 4
    k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR,
                                               ctypes.c_void_p]
    k32.Module32FirstW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    k32.Module32NextW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    k32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    k32.Process32NextW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    u32.GetForegroundWindow.restype = wt.HWND
    u32.GetParent.restype = wt.HWND
    u32.GetParent.argtypes = [wt.HWND]
    u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    u32.SetForegroundWindow.argtypes = [wt.HWND]
    u32.IsWindowVisible.argtypes = [wt.HWND]
    u32.GetWindowTextLengthW.argtypes = [wt.HWND]
    u32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
    u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.c_void_p]
    u32.GetAncestor.restype = wt.HWND
    u32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
    u32.GetWindowRect.argtypes = [wt.HWND, ctypes.c_void_p]
    u32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
    u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
    u32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, wt.LONG]
    u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND] + [ctypes.c_int] * 4 + [
        wt.UINT]
    u32.SendMessageTimeoutW.argtypes = [
        wt.HWND, wt.UINT, wt.WPARAM, ctypes.c_void_p, wt.UINT, wt.UINT,
        ctypes.c_void_p]
    u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]


def _need_windows():
    if not IS_WIN:
        raise OSError("Tính năng này chỉ chạy trên Windows.")


# ---------------------------------------------------------------- tiến trình
class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD), ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD), ("szExeFile", wt.WCHAR * 260),
    ]


def list_processes():
    """Trả về list[(pid, tên_exe)]."""
    _need_windows()
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    out = []
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    ok = k32.Process32FirstW(snap, ctypes.byref(entry))
    while ok:
        out.append((entry.th32ProcessID, entry.szExeFile))
        ok = k32.Process32NextW(snap, ctypes.byref(entry))
    k32.CloseHandle(snap)
    return out


def find_pid(names):
    """Tìm pid của tiến trình có tên (không phân biệt hoa thường) trong names."""
    wanted = {n.lower() for n in names}
    for pid, exe in list_processes():
        if exe.lower() in wanted:
            return pid
    return None


NON_GAME_EXES = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe",
                 "opera.exe", "python.exe", "pythonw.exe", "explorer.exe",
                 "notepad.exe", "code.exe", "cmd.exe", "powershell.exe"}


def find_pid_by_title(subs, exclude=NON_GAME_EXES):
    """Tìm pid theo tiêu đề cửa sổ (dự phòng khi không biết tên exe)."""
    _need_windows()
    procs = {pid: exe.lower() for pid, exe in list_processes()}
    own = os.getpid()
    subs = [s.lower() for s in subs]
    hits = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value.lower()
        if any(s in title for s in subs):
            p = wt.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value != own and procs.get(p.value, "") not in exclude:
                hits.append(p.value)
        return True

    u32.EnumWindows(EnumProc(cb), 0)
    return hits[0] if hits else None


def list_windows():
    """[(pid, exe, tiêu đề)] của các cửa sổ đang hiện, trừ chính app này."""
    _need_windows()
    procs, own, out, seen = dict(list_processes()), os.getpid(), [], set()
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        n = u32.GetWindowTextLengthW(hwnd)
        if n > 0 and u32.IsWindowVisible(hwnd):
            p = wt.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value != own and p.value not in seen:
                buf = ctypes.create_unicode_buffer(n + 1)
                u32.GetWindowTextW(hwnd, buf, n + 1)
                seen.add(p.value)
                out.append((p.value, procs.get(p.value, "?"), buf.value))
        return True

    u32.EnumWindows(EnumProc(cb), 0)
    return out


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD), ("th32ModuleID", wt.DWORD),
        ("th32ProcessID", wt.DWORD), ("GlblcntUsage", wt.DWORD),
        ("ProccntUsage", wt.DWORD), ("modBaseAddr", ctypes.c_void_p),
        ("modBaseSize", wt.DWORD), ("hModule", wt.HANDLE),
        ("szModule", wt.WCHAR * 256), ("szExePath", wt.WCHAR * 260),
    ]


def list_modules(pid):
    """[(tên, địa chỉ gốc, kích thước)] của file .exe/.dll trong tiến trình."""
    _need_windows()
    snap = k32.CreateToolhelp32Snapshot(0x8 | 0x10, pid)
    out = []
    e = MODULEENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ok = k32.Module32FirstW(snap, ctypes.byref(e))
    while ok:
        out.append((e.szModule.lower(), e.modBaseAddr, e.modBaseSize))
        ok = k32.Module32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return out


_ANTICHEAT = ("easyanticheat", "battleye", "start_protected_game",
              "xigncode", "gameguard", "vanguard")


def has_anticheat(pid):
    """Thư mục game có phần mềm chống gian lận: đó là game online, không đụng vào."""
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    buf = ctypes.create_unicode_buffer(1024)
    n = wt.DWORD(1024)
    ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    k32.CloseHandle(h)
    if not ok:
        return False
    try:
        names = os.listdir(os.path.dirname(buf.value))
    except OSError:
        return False
    return any(a in x.lower() for x in names for a in _ANTICHEAT)


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
        ("Protect", wt.DWORD), ("Type", wt.DWORD),
    ]


_WRITABLE = (0x04, 0x08, 0x40, 0x80)  # RW, WRITECOPY, EXEC_RW, EXEC_WRITECOPY
CHUNK = 16 * 1024 * 1024


class Process:
    def __init__(self, pid):
        _need_windows()
        # VM_READ | VM_WRITE | VM_OPERATION | QUERY_INFORMATION
        self.pid = pid
        self.h = k32.OpenProcess(0x438, False, pid)
        if not self.h:
            raise OSError(
                "Không mở được tiến trình. Hãy chạy trainer bằng "
                "'Run as administrator'.")

    def close(self):
        if self.h:
            k32.CloseHandle(self.h)
            self.h = None

    def read(self, addr, size):
        buf = ctypes.create_string_buffer(size)
        n = ctypes.c_size_t(0)
        ok = k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, size,
                                   ctypes.byref(n))
        if not ok and n.value == 0:
            return None
        return buf.raw[:n.value]

    def write(self, addr, data):
        n = ctypes.c_size_t(0)
        ok = k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data,
                                    len(data), ctypes.byref(n))
        return bool(ok) and n.value == len(data)

    def alive(self):
        code = wt.DWORD()
        return bool(self.h and k32.GetExitCodeProcess(
            self.h, ctypes.byref(code)) and code.value == 259)

    def created(self):
        """Thời điểm tiến trình bắt đầu, để biết game đã mở lại hay chưa."""
        t = [ctypes.c_ulonglong() for _ in range(4)]
        k32.GetProcessTimes(self.h, *[ctypes.byref(x) for x in t])
        return t[0].value

    def all_regions(self):
        """Vùng nhớ ghi được của cả game 32-bit lẫn 64-bit."""
        return self.regions(0x7FFFFFFFFFFF, skip_mapped=True)

    def read_i32(self, addr):
        d = self.read(addr, 4)
        return struct.unpack("<i", d)[0] if d and len(d) == 4 else None

    def write_i32(self, addr, value):
        return self.write(addr, struct.pack("<i", value))

    def regions(self, max_addr=0x7FFFFFFF, skip_mapped=False):
        """Sinh (địa_chỉ, kích_thước) các vùng nhớ ghi được, đã cấp phát."""
        addr = 0
        mbi = MBI()
        while addr < max_addr:
            got = k32.VirtualQueryEx(self.h, ctypes.c_void_p(addr),
                                     ctypes.byref(mbi), ctypes.sizeof(mbi))
            if not got:
                break
            base = mbi.BaseAddress or 0
            size = mbi.RegionSize
            if (mbi.State == 0x1000 and mbi.Protect in _WRITABLE
                    and not (skip_mapped and mbi.Type == 0x40000)):
                yield base, size
            addr = base + size


# ---------------------------------------------------------------- bộ quét
class Scanner:
    """Quét giá trị int32 (kiểu Cheat Engine: First scan / Next scan).

    proc cần có: regions(), read(addr, size), read_i32(addr).
    """
    MAX_RESULTS = 1_000_000

    def __init__(self, proc):
        self.proc = proc
        self.results = {}  # địa chỉ -> giá trị lần quét trước
        self.truncated = False

    def first_scan(self, value):
        packed = struct.pack("<i", value)
        found = {}
        self.truncated = False
        for base, size in self.proc.regions():
            for off in range(0, size, CHUNK):
                data = self.proc.read(base + off, min(CHUNK, size - off))
                if not data:
                    continue
                i = data.find(packed)
                while i != -1:
                    if i % 4 == 0:
                        found[base + off + i] = value
                    i = data.find(packed, i + 1)
                if len(found) > self.MAX_RESULTS:
                    self.truncated = True
                    self.results = found
                    return len(found)
        self.results = found
        return len(found)

    def next_scan(self, mode, value=None):
        """mode: exact | changed | unchanged | increased | decreased"""
        keep = {}
        for addr, old in self.results.items():
            cur = self.proc.read_i32(addr)
            if cur is None:
                continue
            if mode == "exact":
                ok = cur == value
            elif mode == "changed":
                ok = cur != old
            elif mode == "unchanged":
                ok = cur == old
            elif mode == "increased":
                ok = cur > old
            elif mode == "decreased":
                ok = cur < old
            else:
                raise ValueError(mode)
            if ok:
                keep[addr] = cur
        self.results = keep
        return len(keep)


# ------------------------------------------- tìm khối nhiều số liền kề
def _block_matches(proc, addr, target_sorted):
    n = len(target_sorted)
    data = proc.read(addr, 4 * n)
    if not data or len(data) < 4 * n:
        return False
    return sorted(struct.unpack("<%di" % n, data)) == target_sorted


def find_int_block(proc, values):
    """Tìm các địa chỉ có len(values) số int32 liền kề là hoán vị của values.

    Dùng cho dạng dữ liệu như bảng tài nguyên (gỗ, lương thực, đá, vàng...)
    nằm liền nhau trong bộ nhớ, bất kể thứ tự lưu. Trả về list địa chỉ đầu khối.
    """
    n = len(values)
    target = sorted(values)
    packed = struct.pack("<i", values[0])
    found = set()
    for base, size in proc.regions():
        for off in range(0, size, CHUNK):
            data = proc.read(base + off, min(CHUNK, size - off))
            if not data:
                continue
            i = data.find(packed)
            while i != -1:
                if i % 4 == 0:
                    a = base + off + i
                    for k in range(n):
                        start = a - 4 * k
                        if start >= 0 and start not in found \
                                and _block_matches(proc, start, target):
                            found.add(start)
                i = data.find(packed, i + 1)
    return sorted(found)


def filter_int_blocks(proc, blocks, values):
    target = sorted(values)
    return [a for a in blocks if _block_matches(proc, a, target)]


def write_int_block(proc, addr, count, value):
    """Ghi cùng một giá trị vào count số int32 liền kề."""
    return proc.write(addr, struct.pack("<%di" % count, *([value] * count)))


# ------------------------------------------------------------- phím / cửa sổ
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _INPUT_UNION)]


def _send_scan(scan, up):
    flags = 0x8 | (0x2 if up else 0)  # SCANCODE | KEYUP
    inp = INPUT(type=1, ki=KEYBDINPUT(0, scan, flags, 0, 0x47545231))
    u32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def _tap_vk(vk, delay, shift=False):
    scan = u32.MapVirtualKeyW(vk, 0)
    if shift:
        _send_scan(u32.MapVirtualKeyW(0x10, 0), False)
    _send_scan(scan, False)
    time.sleep(delay)
    _send_scan(scan, True)
    if shift:
        _send_scan(u32.MapVirtualKeyW(0x10, 0), True)
    time.sleep(delay)


def press_enter(delay=0.08):
    _need_windows()
    _tap_vk(0x0D, delay)


def type_text(text, delay=0.05, case_sensitive=False, check=None):
    """Gõ chuỗi chữ/số vào cửa sổ đang ở foreground (dùng scancode).

    case_sensitive=True: chữ hoa được gõ kèm Shift (cho cheat phân biệt hoa/thường).
    """
    _need_windows()
    for ch in text:
        if not ch.isalnum():
            continue
        if check:
            check()            # báo lỗi để ngừng nếu game không còn ở trước
        _tap_vk(ord(ch.upper()), delay,
                shift=case_sensitive and ch.isupper())


def is_key_down(vk):
    return bool(IS_WIN and (u32.GetAsyncKeyState(vk) & 0x8000))


def process_name(pid):
    for p, exe in list_processes():
        if p == pid:
            return exe
    return "?"


def foreground_pid():
    hwnd = u32.GetForegroundWindow()
    p = wt.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
    return p.value


def wait_keys_released(vks, timeout=3.0):
    """Chờ người dùng nhả các phím (Ctrl/Shift/Alt) trước khi gõ mã vào game."""
    end = time.time() + timeout
    while time.time() < end and any(is_key_down(v) for v in vks):
        time.sleep(0.02)
    time.sleep(0.08)


def toplevel_hwnd(widget_id):
    """HWND thật của cửa sổ Tk (winfo_id trả về HWND của khung con)."""
    return u32.GetParent(widget_id) or widget_id


def show_window(hwnd, show):
    """Hiện (không giành focus của game) hoặc ẩn cửa sổ."""
    u32.ShowWindow(hwnd, 4 if show else 0)  # SW_SHOWNOACTIVATE / SW_HIDE


def main_hwnd(pid):
    """HWND cửa sổ chính (hiện, có tiêu đề) của tiến trình, hoặc None."""
    _need_windows()
    found = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        p = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd) \
                and u32.GetWindowTextLengthW(hwnd) > 0:
            found.append(hwnd)
            return False
        return True

    u32.EnumWindows(EnumProc(cb), 0)
    return found[0] if found else None


def post_text(hwnd, text, delay=0.05, case_sensitive=False):
    """Gửi phím thẳng vào cửa sổ bằng PostMessage (không cần focus)."""
    _need_windows()
    for ch in text:
        if not ch.isalnum():
            continue
        vk = ord(ch.upper())
        scan = u32.MapVirtualKeyW(vk, 0)
        down = 1 | (scan << 16)
        up = 1 | (scan << 16) | (1 << 30) | (1 << 31)
        u32.PostMessageW(hwnd, 0x100, vk, down)          # WM_KEYDOWN
        if case_sensitive:   # còn lại cửa sổ tự sinh WM_CHAR, gửi thêm là lặp chữ
            u32.PostMessageW(hwnd, 0x102, ord(ch), down)  # WM_CHAR
        time.sleep(delay)
        u32.PostMessageW(hwnd, 0x101, vk, up)            # WM_KEYUP
        time.sleep(delay)


def focus_pid(pid):
    """Đưa cửa sổ chính của tiến trình lên foreground. True nếu thấy cửa sổ."""
    _need_windows()
    if foreground_pid() == pid:   # game đang ở trước rồi: không đụng gì thêm
        return True
    hwnd = main_hwnd(pid)
    if not hwnd:
        return False
    u32.ShowWindow(hwnd, 9)  # SW_RESTORE
    u32.keybd_event(0x12, 0, 0, 0)  # nhấn Alt để được phép đổi foreground
    u32.SetForegroundWindow(hwnd)
    u32.keybd_event(0x12, 0, 2, 0)
    time.sleep(0.3)
    return True


# ------------------------------------------------------------ bảng cheat nhanh
def root_hwnd(widget_id):
    return u32.GetAncestor(widget_id, 2) or widget_id     # GA_ROOT


def make_passive(hwnd):
    """Cửa sổ không nhận focus, không chặn chuột, không hiện ở taskbar."""
    style = u32.GetWindowLongW(hwnd, -20)
    u32.SetWindowLongW(hwnd, -20, ctypes.c_long(
        style | 0x08000000 | 0x80 | 0x20).value)


def raise_passive(hwnd):
    # HWND_TOPMOST, giữ vị trí + kích thước, không kích hoạt
    u32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40)


def foreground_info():
    """(pid, tên exe, tiêu đề, khung (trái, trên, phải, dưới)) của cửa sổ trước."""
    hwnd = u32.GetForegroundWindow()
    if not hwnd:
        return None
    buf = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(hwnd, buf, 512)
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    pid = foreground_pid()
    return pid, process_name(pid), buf.value, (r.left, r.top, r.right,
                                               r.bottom)


def is_fullscreen(rect):
    return (rect[2] - rect[0] >= u32.GetSystemMetrics(0)
            and rect[3] - rect[1] >= u32.GetSystemMetrics(1))


class COPYDATA(ctypes.Structure):
    _fields_ = [("dwData", ctypes.c_size_t), ("cbData", wt.DWORD),
                ("lpData", ctypes.c_char_p)]


def source_command(pid, text):
    """Gửi lệnh console cho game Source (Left 4 Dead) đang chạy trên máy này.

    Engine Source nhận lệnh qua WM_COPYDATA ở cửa sổ lớp "Valve001".
    """
    _need_windows()
    found = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        p = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        name = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(hwnd, name, 64)
        if p.value == pid and name.value == "Valve001":
            found.append(hwnd)
        return True

    u32.EnumWindows(EnumProc(cb), 0)
    if not found:
        return False
    data = text.encode("ascii", "replace") + b"\0"
    cd = COPYDATA(0, len(data), data)
    res = ctypes.c_size_t(0)
    return bool(u32.SendMessageTimeoutW(found[0], 0x4A, 0, ctypes.byref(cd),
                                        0x2, 3000, ctypes.byref(res)))
