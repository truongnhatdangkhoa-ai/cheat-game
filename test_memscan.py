"""Kiểm tra bộ dò với bộ nhớ giả (chạy được trên mọi hệ điều hành)."""
import struct
import time

import numpy as np

import memscan as ms


class Fake:
    def __init__(self, sizes):
        self.r = [(0x10000 * (1 + 0x1000 * i), bytearray(s))
                  for i, s in enumerate(sizes)]
        self.r[-1] = (0x7FF600000000, self.r[-1][1])     # địa chỉ 64-bit

    def all_regions(self):
        return [(b, len(m)) for b, m in self.r]

    def _at(self, a):
        for b, m in self.r:
            if b <= a < b + len(m):
                return m, a - b
        return None, 0

    def read(self, a, n):
        m, o = self._at(a)
        return bytes(m[o:o + n]) if m is not None else None

    def write(self, a, d):
        m, o = self._at(a)
        m[o:o + len(d)] = d
        return True


def main():
    p = Fake([8192, ms.BLOCK + 4096, 65536])
    hi, mid = 0x7FF600000000 + 400, p.r[1][0]
    rng = np.random.default_rng(1)
    p.r[1][1][:] = rng.integers(0, 255, len(p.r[1][1]), "u1").tobytes()
    edge = mid + ms.BLOCK - 4                   # double vắt qua hai khối
    p.write(hi, struct.pack("<i", 54321))
    p.write(edge, struct.pack("<d", 87.5))
    p.write(hi + 40, struct.pack("<f", 99.7))

    e = ms.Engine(p)
    auto = "Tự động (nên dùng)"
    assert e.first(auto, "exact", 54321) >= 1
    assert (hi, "<i4", 54321) in e.state.head(100)
    p.write(hi, struct.pack("<i", 54000))
    e.next("exact", 54000)
    assert e.state.head(9) == [(hi, "<i4", 54000)], e.state.head(9)
    assert e.undo() and e.count >= 1

    e.first(auto, "exact", 87.5)
    assert (edge, "<f8", 87.5) in e.state.head(100)
    for shown in (99, 100):                     # 99,7 hiện thành 99 hoặc 100
        e.first("Số thực (float)", "exact", shown)
        assert hi + 40 in [x[0] for x in e.state.head(9999)], shown

    # chưa biết số, chỉ biết tăng/giảm; ép giữ dạng ảnh chụp
    ms.LIST_MAX, keep = 1000, ms.LIST_MAX
    e.first(auto, "unknown")
    assert e.count > 1_000_000
    e.next("unchanged")
    assert isinstance(e.state, ms.Snapshot)
    p.write(hi + 40, struct.pack("<f", 60.25))
    e.next("decreased")
    assert isinstance(e.state, ms.Results)
    p.write(hi + 40, struct.pack("<f", 70.25))
    e.next("increased_by", 10)
    assert (hi + 40, "<f4", 70.25) in e.state.head(9), e.state.head(9)
    assert e.undo() and e.undo() and isinstance(e.state, ms.Snapshot)
    ms.LIST_MAX = keep

    for s, v in (("500", 500), ("87,5", 87.5), ("1.000.000", 1000000),
                 ("-3", -3), ("abc", None), ("", None)):
        assert ms.parse_number(s) == v, s
    try:
        ms.pack("<i2", 70000)
        raise AssertionError
    except ValueError:
        pass
    assert ms.show("<f4", 60.25) == "60.25" and ms.show("<f4", 100.0) == "100"

    big = Fake([256 * 1024 * 1024, 4096])
    big.r[0][1][:] = rng.integers(0, 1000, 64 * 1024 * 1024, "<i4").tobytes()
    e = ms.Engine(big)
    t = time.time()
    n = e.first(auto, "exact", 7)
    t1 = time.time() - t
    e.next("unchanged")
    print("DAT  256 MB: dò %.1fs (%d kết quả), lọc %.1fs" % (
        t1, n, time.time() - t - t1))


if __name__ == "__main__":
    main()
