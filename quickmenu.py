"""Bảng cheat nhanh hiện đè lên game: mũi tên/chuột để chọn, Enter/bấm để chạy."""
import queue
import tkinter as tk

import hooks
import winapi

UP, DOWN, LEFT, RIGHT = 0x26, 0x28, 0x25, 0x27
ENTER, ESC, PGUP, PGDN = 0x0D, 0x1B, 0x21, 0x22
ROWS = 14
BG, ROW, SEL = "#10161d", "#d7dee6", "#1f6fd6"
DIM, HEAD = "#8b98a5", "#ffffff"
# phím gõ số khi bảng hỏi giá trị -> ký tự
NUMBER_KEYS = {0x30 + n: str(n) for n in range(10)}
NUMBER_KEYS.update({0x60 + n: str(n) for n in range(10)})
NUMBER_KEYS.update({0xBD: "-", 0x6D: "-", 0xBE: ".", 0x6E: ".", 0xBC: "."})
BACK = 0x08
OFF = "+-9000+-9000"      # giấu cửa sổ ngoài màn hình, khỏi phải tắt/mở


class Ask:
    """Mục trong bảng cần nhập số trước khi chạy: fn(chữ đã nhập)."""

    def __init__(self, question, fn):
        self.question, self.fn = question, fn


class Overlay:
    """Cửa sổ luôn ở trên, không bao giờ nhận focus."""

    def __init__(self, app, alpha):
        self.top = tk.Toplevel(app)
        self.top.overrideredirect(True)
        self.top.geometry("10x10" + OFF)
        self.top.attributes("-topmost", True)
        self.top.attributes("-alpha", alpha)
        self.cv = tk.Canvas(self.top, bg=BG, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.top.update_idletasks()
        self.hwnd = None

    def show(self, x, y, w, h):
        if self.hwnd is None and winapi.IS_WIN:
            self.hwnd = winapi.root_hwnd(self.top.winfo_id())
            winapi.make_passive(self.hwnd)
        self.top.geometry("%dx%d+%d+%d" % (w, h, x, y))
        self.top.update_idletasks()
        if self.hwnd:
            winapi.raise_passive(self.hwnd)

    def hide(self):
        self.top.geometry(OFF)
        self.top.update_idletasks()


class QuickMenu:
    def __init__(self, app):
        self.app = app
        self.panel = Overlay(app, 0.94)
        self.note = Overlay(app, 0.94)
        self.is_open = False
        self.remember = {}        # tên game -> (nhóm, dòng)
        self.grab = None
        self._note_job = None
        self.ask = None           # Ask đang chờ nhập số
        self.text = ""
        self.pos = None

    # ------------------------------------------------------------ mở / đóng
    def open(self, title, groups, pid, rect, hotkey):
        """groups: [(tên nhóm, [(chữ, hàm chạy)])]"""
        if self.is_open or not groups:
            return False
        self.title, self.groups, self.pid = title, groups, pid
        self.hotkey = hotkey
        self.g, self.i = self.remember.get(title, (0, 0))
        self.g = min(self.g, len(groups) - 1)
        self.i = min(self.i, len(self.items) - 1)
        self.first = 0
        left, top, right, bottom = rect
        self.s = s = max(1.0, min(2.0, (bottom - top) / 1080))
        self.rh = int(28 * s)
        self.y0 = int(84 * s)
        self.w = int(480 * s)
        self.h = self.y0 + ROWS * self.rh + int(38 * s)
        self.mx, self.my = self.w * 0.8, self.y0 + self.rh * 0.5
        self.mouse = False
        self.q = queue.Queue()
        self.grab = hooks.InputGrab(
            {UP, DOWN, LEFT, RIGHT, ENTER, ESC, PGUP, PGDN, hotkey}, self.q)
        if not self.grab.start():
            self.grab = None
            return False
        self.is_open = True
        self.ask = None
        self.draw()
        x = left + int(40 * s)
        y = top + max(0, (bottom - top - self.h) // 2)
        self.panel.show(x, y, self.w, self.h)
        self.pos = (x, y)
        self._tick()
        return True

    def close(self):
        if not self.is_open:
            return
        self.is_open = False
        self.remember[self.title] = (self.g, self.i)
        self.panel.hide()
        self.grab.stop()
        self.grab = None

    @property
    def items(self):
        return self.groups[self.g][1]

    # ------------------------------------------------------------ điều khiển
    def _tick(self):
        if not self.is_open:
            return
        if winapi.foreground_pid() != self.pid:      # đã Alt+Tab khỏi game
            self.close()
            return
        changed = False
        while self.is_open:
            try:
                ev = self.q.get_nowait()
            except queue.Empty:
                break
            changed = True
            self._event(ev)
        if self.is_open:
            if changed:
                self.draw()
            self.app.after(15, self._tick)

    def _event(self, ev):
        kind, a = ev[0], ev[1]
        if self.ask:
            self._typing(kind, a)
            return
        if kind == "move":
            self.mouse = True
            self.mx = max(0, min(self.w - 4, self.mx + a))
            self.my = max(0, min(self.h - 4, self.my + ev[2]))
            row = self._row_at()
            if row is not None:
                self.i = row
        elif kind == "wheel":
            self._scroll(a)
        elif kind == "down":
            step = {UP: -1, DOWN: 1, PGUP: -ROWS, PGDN: ROWS}.get(a)
            if step:
                self.mouse = False
                n = len(self.items)
                # đi quá đầu/cuối thì vòng lại (chỉ với từng dòng một)
                self.i = (self.i + step) % n if abs(step) == 1 \
                    else max(0, min(n - 1, self.i + step))
            elif a in (LEFT, RIGHT):
                self._group(1 if a == RIGHT else -1)
        elif kind == "up":       # chạy khi NHẢ phím, để game không nhận phím thừa
            if a == ENTER:
                self._choose()
            elif a == "L":
                if self.my < self.y0:
                    self._group(-1 if self.mx < self.w / 2 else 1)
                elif self._row_at() is not None:
                    self.i = self._row_at()
                    self._choose()
            elif a in (ESC, "R", self.hotkey):
                self.close()

    def _typing(self, kind, a):
        if kind == "down" and a == BACK:
            self.text = self.text[:-1]
        elif kind == "down" and a in NUMBER_KEYS and len(self.text) < 18:
            self.text += NUMBER_KEYS[a]
        elif kind == "up" and a in (ESC, "R"):
            self.ask = None                 # quay lại danh sách
        elif kind == "up" and a in (ENTER, "L") and self.text:
            ask, text = self.ask, self.text
            self.close()
            ask.fn(text)

    def _row_at(self):
        r = int((self.my - self.y0) // self.rh)
        if 0 <= r < ROWS and self.first + r < len(self.items):
            return self.first + r
        return None

    def _scroll(self, step):
        top = max(0, len(self.items) - ROWS)
        self.first = max(0, min(top, self.first + step * 3))
        row = self._row_at() if self.mouse else None
        self.i = row if row is not None else max(
            self.first, min(self.first + ROWS - 1, self.i))

    def _group(self, step):
        self.g = (self.g + step) % len(self.groups)
        self.i = self.first = 0

    def _choose(self):
        label, action = self.items[self.i]
        if isinstance(action, Ask):
            self.ask, self.text = action, ""
            self.grab.keys = self.grab.keys | set(NUMBER_KEYS) | {BACK}
            return
        self.close()
        self.toast("▶ " + label.strip())
        action()

    # ------------------------------------------------------------ vẽ
    def _font(self, size, bold=False):
        return ("Segoe UI", -int(size * self.s), "bold" if bold else "normal")

    def draw(self):
        if self.ask:
            self._draw_ask()
            return
        if self.i < self.first:
            self.first = self.i
        elif self.i >= self.first + ROWS:
            self.first = self.i - ROWS + 1
        c, s, w = self.panel.cv, self.s, self.w
        c.delete("all")
        c.create_text(16 * s, 22 * s, anchor="w", text=self.title, fill=HEAD,
                      font=self._font(18, True))
        c.create_text(w - 16 * s, 22 * s, anchor="e", fill=DIM,
                      text="%d/%d" % (self.i + 1, len(self.items)),
                      font=self._font(13))
        c.create_rectangle(0, 42 * s, w, 76 * s, fill="#1b2530", width=0)
        c.create_text(16 * s, 59 * s, anchor="w", text="◀", fill=ROW,
                      font=self._font(15))
        c.create_text(w - 16 * s, 59 * s, anchor="e", text="▶", fill=ROW,
                      font=self._font(15))
        c.create_text(w / 2, 59 * s, fill=HEAD, font=self._font(15, True),
                      text="%s  (%d/%d)" % (self.groups[self.g][0], self.g + 1,
                                            len(self.groups)))
        for r, (label, _a) in enumerate(
                self.items[self.first:self.first + ROWS]):
            y = self.y0 + r * self.rh
            on = self.first + r == self.i
            if on:
                c.create_rectangle(6 * s, y, w - 6 * s, y + self.rh, fill=SEL,
                                   width=0)
            c.create_text(18 * s, y + self.rh / 2, anchor="w", text=label,
                          fill=HEAD if on else ROW, font=self._font(15, on))
        n = len(self.items)
        if n > ROWS:                                 # thanh cuộn
            full = ROWS * self.rh
            a = self.y0 + full * self.first / n
            c.create_rectangle(w - 4 * s, a, w - 1, a + full * ROWS / n,
                               fill=DIM, width=0)
        c.create_text(w / 2, self.h - 18 * s, fill=DIM, font=self._font(13),
                      text="↑↓ chọn   ◀▶ đổi nhóm   Enter / bấm chuột: chạy   "
                           "Esc: đóng")
        if self.mouse:                               # con trỏ tự vẽ
            x, y, k = self.mx, self.my, s
            c.create_polygon(x, y, x, y + 17 * k, x + 4 * k, y + 13 * k,
                             x + 12 * k, y + 12 * k, fill="#ffffff",
                             outline="#000000")

    def _draw_ask(self):
        c, s, w = self.panel.cv, self.s, self.w
        c.delete("all")
        c.create_text(16 * s, 22 * s, anchor="w", text=self.title, fill=HEAD,
                      font=self._font(18, True))
        c.create_text(w / 2, 150 * s, text=self.ask.question, fill=ROW,
                      font=self._font(16))
        c.create_rectangle(40 * s, 180 * s, w - 40 * s, 236 * s,
                           fill="#1b2530", outline=SEL, width=2)
        c.create_text(w / 2, 208 * s, text=self.text + "|", fill=HEAD,
                      font=self._font(28, True))
        c.create_text(w / 2, 270 * s, fill=DIM, font=self._font(13),
                      text="Gõ số   Enter: xác nhận   Esc: quay lại")

    def toast(self, text):
        """Báo ngắn 2 giây ở góc bảng vừa đóng."""
        if not self.pos:
            return
        c = self.note.cv
        c.delete("all")
        c.create_text(16 * self.s, 20 * self.s, anchor="w", text=text,
                      fill=HEAD, font=self._font(15, True))
        self.note.show(*self.pos, self.w, int(40 * self.s))
        if self._note_job:
            self.app.after_cancel(self._note_job)
        self._note_job = self.app.after(2000, self.note.hide)
