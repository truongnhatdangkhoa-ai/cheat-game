"""Dò giá trị trong bộ nhớ game (kiểu Cheat Engine): nhiều kiểu số, dò khi
chưa biết số, lọc dần, hoàn tác. Dùng numpy nên quét được hàng trăm MB nhanh.
"""
import re
import tempfile

import numpy as np

# tên hiển thị -> các kiểu numpy sẽ dò
KINDS = {
    "Tự động (nên dùng)": ("<i4", "<f4", "<f8"),
    "Số nguyên 4 byte": ("<i4",),
    "Số thực (float)": ("<f4",),
    "Số thực kép (double)": ("<f8",),
    "Số nguyên 2 byte": ("<i2",),
    "Số nguyên 1 byte": ("|u1",),
    "Số nguyên 8 byte": ("<i8",),
}
TYPE_NAMES = {"<i4": "4 byte", "<f4": "Float", "<f8": "Double",
              "<i2": "2 byte", "|u1": "1 byte", "<i8": "8 byte"}
STEP = {"|u1": 1, "<i2": 2}               # còn lại căn 4 byte

BLOCK = 4 * 1024 * 1024
LIST_MAX = 3_000_000                      # quá số này thì giữ dạng ảnh chụp
SNAP_MAX = 6 * 1024 ** 3


class Cancelled(Exception):
    pass


def parse_number(text):
    """'500' -> 500 ; '87,5' -> 87.5 ; '1.000.000' -> 1000000. Sai thì None."""
    s = text.strip().replace(" ", "").replace("_", "")
    for sep in ".,":
        if re.fullmatch(r"-?\d{1,3}(\%s\d{3}){2,}" % sep, s):
            return int(s.replace(sep, ""))
    s = s.replace(",", ".")
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d*\.\d+", s):
        return float(s)
    return None


def _decimals(v):
    if isinstance(v, int):
        return 0
    s = repr(v)
    return len(s.split(".")[1]) if "." in s and "e" not in s else 6


def is_float(dt):
    return dt[1] == "f"


def pack(dt, value):
    """Số -> bytes để ghi. Báo ValueError nếu vượt giới hạn của kiểu."""
    if is_float(dt):
        return np.array(value, dtype=dt).tobytes()
    v = int(value)
    info = np.iinfo(dt)
    if not info.min <= v <= info.max:
        raise ValueError("Số %d quá lớn cho kiểu %s" % (v, TYPE_NAMES[dt]))
    return np.array(v, dtype=dt).tobytes()


def _view(data, dt, limit=None):
    """Mọi số kiểu dt trong data, cách nhau STEP byte."""
    step = STEP.get(dt, 4)
    size = np.dtype(dt).itemsize
    n = (len(data) - size) // step + 1
    if limit is not None:
        n = min(n, limit // step)
    if n <= 0:
        return np.empty(0, dt)
    return np.ndarray((n,), dt, data, strides=(step,))


def match(dt, cur, old, op, a=None, b=None):
    """Mặt nạ True/False: giá trị nào thỏa điều kiện."""
    f = is_float(dt)
    with np.errstate(all="ignore"):
        if f:       # bỏ NaN, vô cực và số rác cực lớn/cực nhỏ
            m = np.abs(cur)
            sane = (m < 1e15) & ((m > 1e-9) | (cur == 0))
        if op == "exact":
            if f:
                if a == 0:
                    return cur == 0
                u = 10.0 ** -_decimals(a)
                # game có thể hiện 99,7 thành 99 hoặc 100
                return ((cur >= a - u / 2) & (cur < a + u)) if a > 0 else \
                    ((cur <= a + u / 2) & (cur > a - u))
            info = np.iinfo(dt)
            if a != int(a) or not info.min <= a <= info.max:
                return np.zeros(cur.shape, bool)
            return cur == np.array(int(a), dt)
        if op == "greater":
            r = cur > a
        elif op == "less":
            r = cur < a
        elif op == "between":
            r = (cur >= min(a, b)) & (cur <= max(a, b))
        elif op == "changed":
            r = cur != old
        elif op == "unchanged":
            r = cur == old
        elif op == "increased":
            r = cur > old
        elif op == "decreased":
            r = cur < old
        elif op in ("increased_by", "decreased_by"):
            k = a if op == "increased_by" else -a
            if f:
                diff = cur.astype("f8") - old.astype("f8")
                r = np.abs(diff - k) <= 10.0 ** -_decimals(a) / 2
            elif k != int(k):
                r = np.zeros(cur.shape, bool)
            else:
                r = cur.astype("i8") - old.astype("i8") == int(k)
        else:
            raise ValueError(op)
        return r & sane if f else r


class Results:
    """Danh sách địa chỉ: {kiểu: (địa chỉ, giá trị)}."""

    def __init__(self, data):
        self.data = data
        self.count = sum(len(a) for a, _ in data.values())

    def head(self, n):
        out = []
        for dt, (addrs, vals) in self.data.items():
            for a, v in zip(addrs[:n - len(out)], vals[:n - len(out)]):
                out.append((int(a), dt, v.item()))
            if len(out) >= n:
                break
        return out


class Snapshot:
    """Ảnh chụp bộ nhớ (trên đĩa) khi còn quá nhiều kết quả."""

    def __init__(self):
        self.file = tempfile.TemporaryFile()
        self.blocks = []        # (địa chỉ, độ dài, vị trí trong file, mặt nạ)
        self.size = 0
        self.count = 0

    def add(self, base, data, masks):
        self.file.seek(self.size)
        self.file.write(data)
        self.blocks.append((base, len(data), self.size, masks))
        self.size += len(data)

    def head(self, n):
        return []


class Engine:
    """proc cần có all_regions(), read(addr, size), write(addr, bytes)."""

    def __init__(self, proc):
        self.proc = proc
        self.state = None
        self.history = []
        self.dtypes = ()
        self.progress = 0.0
        self.cancel = False
        self.truncated = False

    @property
    def count(self):
        return self.state.count if self.state else 0

    def reset(self):
        self.state, self.history, self.truncated = None, [], False

    def undo(self):
        if not self.history:
            return False
        self.state = self.history.pop()
        return True

    def _check(self, done, total):
        self.progress = done / total if total else 1.0
        if self.cancel:
            self.cancel = False
            raise Cancelled()

    # ------------------------------------------------------------ dò lần đầu
    def first(self, kind, op, a=None, b=None):
        """op: exact / greater / less / between / unknown"""
        self.cancel, self.truncated = False, False
        dtypes = KINDS[kind]
        regions = list(self.proc.all_regions())
        total = sum(s for _, s in regions)
        snap = Snapshot() if op == "unknown" else None
        found = {dt: ([], []) for dt in dtypes}
        n = done = 0
        for base, size in regions:
            for off in range(0, size, BLOCK):
                self._check(done, total)
                part = min(BLOCK, size - off)
                # đọc lố vài byte để không sót số nằm vắt qua hai khối
                data = self.proc.read(base + off, min(BLOCK + 4, size - off))
                done += part
                if not data:
                    continue
                if snap:
                    if snap.size + len(data) > SNAP_MAX:
                        self.truncated = True
                        break
                    snap.add(base + off, data, None)
                    snap.count += sum(part // STEP.get(d, 4) for d in dtypes)
                    continue
                for dt in dtypes:
                    cur = _view(data, dt, part)
                    idx = np.flatnonzero(match(dt, cur, None, op, a, b))
                    if len(idx):
                        found[dt][0].append(
                            idx.astype("u8") * STEP.get(dt, 4) + base + off)
                        found[dt][1].append(cur[idx])
                        n += len(idx)
                if n > LIST_MAX * 5:
                    self.truncated = True
                    break
            if self.truncated:
                break
        self.dtypes = dtypes
        self.history = []
        self.state = snap or self._results(found)
        self.progress = 1.0
        return self.count

    @staticmethod
    def _results(found):
        return Results({dt: (np.concatenate(p[0]), np.concatenate(p[1]))
                        for dt, p in found.items() if p[0]})

    # ------------------------------------------------------------ lọc tiếp
    def next(self, op, a=None, b=None):
        if self.state is None:
            raise ValueError("Chưa dò lần đầu")
        self.cancel = False
        old = self.state
        new = self._next_snap(op, a, b) if isinstance(old, Snapshot) \
            else self._next_list(op, a, b)
        self.history.append(old)
        # ảnh chụp tốn đĩa nên chỉ giữ một bản để hoàn tác
        keep = 1 if isinstance(old, Snapshot) else 8
        self.history = self.history[-keep:]
        self.state = new
        self.progress = 1.0
        return self.count

    def _next_snap(self, op, a, b):
        old, new = self.state, Snapshot()
        found = {dt: ([], []) for dt in self.dtypes}
        n = 0
        for i, (base, length, pos, masks) in enumerate(old.blocks):
            self._check(i, len(old.blocks))
            data = self.proc.read(base, length)
            if not data or len(data) != length:
                continue
            old.file.seek(pos)
            before = old.file.read(length)
            out = {}
            for dt in self.dtypes:
                if masks is not None and dt not in masks:
                    continue
                cur = _view(data, dt, BLOCK)
                m = match(dt, cur, _view(before, dt, BLOCK), op, a, b)
                if masks is not None:
                    m &= np.unpackbits(masks[dt], count=len(m)).astype(bool)
                k = int(np.count_nonzero(m))
                if not k:
                    continue
                out[dt] = np.packbits(m)
                n += k
                if n <= LIST_MAX:
                    idx = np.flatnonzero(m)
                    found[dt][0].append(
                        idx.astype("u8") * STEP.get(dt, 4) + base)
                    found[dt][1].append(cur[idx])
            if out:
                new.add(base, data, out)
        if n <= LIST_MAX:
            return self._results(found)
        new.count = n
        return new

    def _next_list(self, op, a, b):
        out = {}
        for i, (dt, (addrs, vals)) in enumerate(self.state.data.items()):
            cur, ok = self._read_at(dt, addrs, i, len(self.state.data))
            m = ok & match(dt, cur, vals, op, a, b)
            if m.any():
                out[dt] = (addrs[m], cur[m])
        return Results(out)

    def _read_at(self, dt, addrs, part=0, parts=1):
        """Đọc giá trị hiện tại ở nhiều địa chỉ (đã xếp tăng dần)."""
        size = np.dtype(dt).itemsize
        vals = np.zeros(len(addrs), dt)
        ok = np.zeros(len(addrs), bool)
        if not len(addrs):
            return vals, ok
        page = addrs >> np.uint64(16)
        cuts = np.flatnonzero(np.diff(page)) + 1
        starts = [0] + cuts.tolist()
        ends = cuts.tolist() + [len(addrs)]
        for i, (s, e) in enumerate(zip(starts, ends)):
            if i % 256 == 0:
                self._check(part + i / len(starts), parts)
            lo = int(addrs[s])
            data = self.proc.read(lo, int(addrs[e - 1]) - lo + size)
            if data and len(data) == int(addrs[e - 1]) - lo + size:
                raw = np.frombuffer(data, "u1")
                off = (addrs[s:e] - np.uint64(lo)).astype("i8")
                vals[s:e] = raw[off[:, None] + np.arange(size)].reshape(
                    -1).view(dt)
                ok[s:e] = True
            else:                            # một phần đã bị giải phóng
                for j in range(s, e):
                    d = self.proc.read(int(addrs[j]), size)
                    if d and len(d) == size:
                        vals[j] = np.frombuffer(d, dt)[0]
                        ok[j] = True
        return vals, ok


def read_value(proc, addr, dt):
    size = np.dtype(dt).itemsize
    d = proc.read(addr, size)
    return np.frombuffer(d, dt)[0].item() if d and len(d) == size else None


def show(dt, v):
    if v is None:
        return "?"
    return ("%.4f" % v).rstrip("0").rstrip(".") if is_float(dt) else str(v)
