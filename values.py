"""Tab "Dò giá trị": tìm và sửa số trong game offline, dùng được cả trong bảng nhanh."""
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import l4d
import memscan as ms
import winapi
from quickmenu import Ask

FIRST = [("Bằng số", "exact"), ("Chưa biết số", "unknown"),
         ("Lớn hơn", "greater"), ("Nhỏ hơn", "less"),
         ("Trong khoảng", "between")]
NEXT = [("Bằng số", "exact"), ("Đã tăng", "increased"),
        ("Đã giảm", "decreased"), ("Đã đổi", "changed"),
        ("Không đổi", "unchanged"), ("Tăng đúng", "increased_by"),
        ("Giảm đúng", "decreased_by"), ("Lớn hơn", "greater"),
        ("Nhỏ hơn", "less"), ("Trong khoảng", "between")]
NEEDS_NUMBER = {"exact", "greater", "less", "between", "increased_by",
                "decreased_by"}
FEW = 50            # chỉ cho sửa hàng loạt khi còn ít, tránh làm hỏng game


class Entry:
    """Một dòng đã lưu: có thể gồm vài địa chỉ cùng giữ một giá trị."""

    def __init__(self, name, at, value=None, frozen=False):
        self.name, self.value, self.frozen = name, value, frozen
        self.at = at            # [{"dt", "addr", "module", "offset"}]

    @property
    def alive(self):
        return any(x["addr"] for x in self.at)


class ValueTool:
    def __init__(self, app, nb):
        self.app = app
        self.proc = self.engine = None
        self.pid, self.exe, self.session = None, "", ""
        self.modules = []
        self.entries = []
        self.busy = None        # chữ mô tả việc đang chạy
        self.done = queue.Queue()
        self.kind = tk.StringVar(value=next(iter(ms.KINDS)))
        self._build(nb)
        self.refresh_games()
        app.after(60, self._tick)
        app.after(500, self._live)

    # ============================================================ phần lõi
    def attach(self, pid):
        """Gắn vào game. Trả về None nếu được, hoặc câu báo lỗi."""
        if pid == self.pid and self.proc and self.proc.alive():
            return None
        exe = winapi.process_name(pid)
        if exe.lower() in (l4d.L4D1["exe"], l4d.L4D2["exe"]):
            return ("Left 4 Dead có VAC nên không sửa bộ nhớ. Dùng các lệnh "
                    "có sẵn trong bảng cheat.")
        if winapi.has_anticheat(pid):
            return "Game này có phần mềm chống gian lận (game online), không hỗ trợ."
        self.detach()
        try:
            self.proc = winapi.Process(pid)
        except OSError as e:
            return str(e)
        self.pid, self.exe = pid, exe
        self.session = "%d-%d" % (pid, self.proc.created())
        self.modules = winapi.list_modules(pid)
        self.engine = ms.Engine(self.proc)
        self._load()
        self.app.status.set("Đã gắn vào %s." % exe)
        self._show_all()
        return None

    def detach(self):
        if self.engine:
            self.engine.cancel = True
        # không đóng handle khi luồng dò còn đang đọc
        if self.proc and not self.busy:
            self.proc.close()
        self.proc = self.engine = self.pid = None
        self.entries = []

    def run(self, label, fn):
        """Chạy việc dò ở luồng riêng, một việc một lúc."""
        if self.busy:
            self.app.notify("Đang bận: " + self.busy)
            return
        self.busy, engine = label, self.engine
        self.app.status.set(label + "...")

        def work():
            try:
                fn(engine)
                text = None
            except ms.Cancelled:
                text = "Đã dừng."
            except Exception as e:
                text = "Lỗi: %s" % e
            self.done.put(text)
        threading.Thread(target=work, daemon=True).start()

    def scan_first(self, op, a=None, b=None):
        kind = self.kind.get()
        self.run("Đang dò", lambda e: e.first(kind, op, a, b))

    def scan_next(self, op, a=None, b=None):
        if not self.engine or self.engine.state is None:
            self.app.notify("Chưa dò lần đầu.")
            return
        self.run("Đang lọc", lambda e: e.next(op, a, b))

    def undo(self):
        if self.busy or not self.engine or not self.engine.undo():
            self.app.notify("Không có bước nào để hoàn tác.")
            return
        self._finished(None)

    def summary(self):
        e = self.engine
        if not e or e.state is None:
            return "Chưa dò."
        text = "Còn {:,} kết quả.".format(e.count).replace(",", ".")
        if e.truncated:
            text += " (quá nhiều, đã cắt bớt)"
        if e.count == 0:
            text += " Hoàn tác hoặc dò lại, thử kiểu số khác."
        elif e.count <= FEW:
            text += " Đủ ít để sửa."
        return text

    def _finished(self, text):
        self.busy = None
        self.app.notify(text or self.summary())
        self._show_results()

    def few_results(self):
        """Kết quả hiện có nếu đủ ít để sửa hàng loạt, không thì báo."""
        e = self.engine
        if self.busy or not e or not e.count:
            self.app.notify("Chưa có kết quả nào.")
        elif e.count > FEW:
            self.app.notify("Còn quá nhiều kết quả, lọc tiếp tới %d trở "
                            "xuống." % FEW)
        else:
            return e.state.head(FEW)
        return []

    def locate(self, dt, addr):
        """Nhớ địa chỉ theo 'file game + khoảng cách' nếu nằm trong đó."""
        for name, base, size in self.modules:
            if base <= addr < base + size:
                return {"dt": dt, "addr": addr, "module": name,
                        "offset": addr - base}
        return {"dt": dt, "addr": addr, "module": None, "offset": None}

    def write(self, entry_or_list, value):
        """Ghi giá trị; trả về số chỗ ghi được."""
        at = entry_or_list.at if isinstance(entry_or_list, Entry) \
            else entry_or_list
        n = 0
        for x in at:
            if x["addr"] and self.proc:
                try:
                    n += self.proc.write(x["addr"], ms.pack(x["dt"], value))
                except ValueError:
                    pass
        return n

    def add(self, results, name=None, value=None, frozen=False):
        at = [self.locate(dt, addr) for addr, dt, _ in results]
        e = Entry(name or "Giá trị %d" % (len(self.entries) + 1), at,
                  results[0][2] if value is None else value, frozen)
        self.entries.append(e)
        self._save()
        self._show_table()
        return e

    def set_results(self, value):
        found = self.few_results()
        if found:
            n = self.write([self.locate(dt, a) for a, dt, _ in found], value)
            self.app.notify("Đã đổi %d chỗ thành %s." % (n, value))

    def freeze_results(self, value):
        found = self.few_results()
        if found:
            e = self.add(found, value=value, frozen=True)
            self.write(e, value)
            self.app.notify("Đang giữ %s = %s." % (e.name, value))

    def set_entry(self, e, value):
        e.value = value
        n = self.write(e, value)
        self._save()
        self._show_table()
        self.app.notify("%s = %s" % (e.name, value) if n else
                        "%s: không ghi được, cần dò lại." % e.name)

    def toggle(self, e):
        if not e.alive:
            self.app.notify("%s: cần dò lại sau khi mở lại game." % e.name)
            return
        if not e.frozen:
            cur = self.read(e)
            e.value = cur if cur is not None else e.value
        e.frozen = not e.frozen
        self._show_table()
        self.app.notify("%s: %s" % (e.name, "GIỮ CỐ ĐỊNH ở %s" % ms.show(
            e.at[0]["dt"], e.value) if e.frozen else "đã thả"))

    def read(self, e):
        x = next((x for x in e.at if x["addr"]), None)
        return ms.read_value(self.proc, x["addr"], x["dt"]) \
            if x and self.proc else None

    # ------------------------------------------------------------ lưu theo game
    def _path(self):
        return os.path.join(os.path.dirname(l4d.settings_path()), "gia-tri",
                            self.exe.lower() + ".json")

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self._path()), exist_ok=True)
            with open(self._path(), "w", encoding="utf-8") as f:
                json.dump({"session": self.session, "entries": [
                    {"name": e.name, "value": e.value, "at": e.at}
                    for e in self.entries]}, f, ensure_ascii=False, indent=1)
        except OSError as e:
            self.app.status.set("Không lưu được danh sách: %s" % e)

    def _load(self):
        self.entries = []
        try:
            with open(self._path(), encoding="utf-8") as f:
                d = json.load(f)
            bases = {n: b for n, b, _ in self.modules}
            for e in d["entries"]:
                for x in e["at"]:
                    if x["module"]:
                        b = bases.get(x["module"])
                        x["addr"] = b + x["offset"] if b else None
                    elif d["session"] != self.session:
                        x["addr"] = None     # địa chỉ tạm, đổi mỗi lần mở game
                self.entries.append(Entry(e["name"], e["at"], e["value"]))
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # ------------------------------------------------------------ vòng lặp
    def _tick(self):
        while not self.done.empty():
            self._finished(self.done.get())
        if self.busy and self.engine:
            self.bar["value"] = self.engine.progress * 100
        else:
            self.bar["value"] = 0
        for e in self.entries:
            if e.frozen:
                self.write(e, e.value)
        self.app.after(60, self._tick)

    def _live(self):
        """Cập nhật giá trị đang hiện, chỉ khi tab này đang mở."""
        try:
            if self.proc and not self.proc.alive():
                self.app.status.set("%s đã tắt." % self.exe)
                self.detach()
                self._show_all()
            elif self.proc and self.frame.winfo_viewable():
                for iid in self.results.get_children():
                    addr, dt = self.rows[iid]
                    self.results.set(iid, "now", ms.show(
                        dt, ms.read_value(self.proc, addr, dt)))
                for iid, e in zip(self.table.get_children(), self.entries):
                    self.table.set(iid, "value", self._text(e))
        finally:
            self.app.after(500, self._live)

    # ============================================================ bảng nhanh
    def menu_groups(self, pid):
        err = self.attach(pid)
        if err:
            return [("Dò giá trị", [(err[:58], lambda: self.app.notify(err))])]
        if self.busy:
            return [("Dò giá trị", [
                ("%s... %d%% (chọn để dừng)" % (
                    self.busy, self.engine.progress * 100), self.stop)])]
        e = self.engine

        def num(fn):
            def done(text):
                v = ms.parse_number(text)
                if v is None:
                    self.app.notify("Số không hợp lệ: " + (text or "(trống)"))
                else:
                    fn(v)
            return done
        new = [("Dò số mới: nhập số đang hiện", Ask(
                   "Số đang hiện trong game", num(
                       lambda v: self.scan_first("exact", v)))),
               ("Dò khi chưa biết số (thanh máu, năng lượng)",
                lambda: self.scan_first("unknown"))]
        title = "Dò giá trị"
        if e.state is not None:
            title += " · còn " + "{:,}".format(e.count).replace(",", ".")
            step = [("Lọc: nhập số bây giờ", Ask("Số bây giờ trong game", num(
                        lambda v: self.scan_next("exact", v))))]
            step += [("Lọc: " + t.lower(), lambda o=o: self.scan_next(o))
                     for t, o in NEXT if o in ("increased", "decreased",
                                               "changed", "unchanged")]
            if 0 < e.count <= FEW:
                step = [("ĐỔI kết quả thành...", Ask("Đổi thành", num(
                            self.set_results))),
                        ("GIỮ CỐ ĐỊNH ở số...", Ask("Giữ cố định ở", num(
                            self.freeze_results)))] + step
            new = step + [("Hoàn tác lần lọc vừa rồi", self.undo)] + new
        groups = [(title, new)]
        if self.entries:
            rows = []
            for x in self.entries:
                rows.append(("[%s] %s = %s" % (
                    "GIỮ" if x.frozen else "  ", x.name, self._text(x)),
                    lambda x=x: self.toggle(x)))
                if x.alive:
                    rows.append(("      đổi %s thành..." % x.name, Ask(
                        x.name, num(lambda v, x=x: self.set_entry(x, v)))))
            groups.append(("Giá trị đã lưu", rows))
        return groups

    def stop(self):
        if self.engine:
            self.engine.cancel = True

    def _text(self, e):
        if not e.alive:
            return "cần dò lại"
        return ms.show(e.at[0]["dt"], self.read(e))

    # ============================================================ giao diện
    def _build(self, nb):
        f = self.frame = ttk.Frame(nb, padding=8)
        nb.add(f, text="Dò giá trị")
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Game:").pack(side="left")
        self.game = ttk.Combobox(row, state="readonly", width=52)
        self.game.pack(side="left", padx=4)
        self.game.bind("<<ComboboxSelected>>", lambda e: self._pick())
        ttk.Button(row, text="Làm mới", command=self.refresh_games).pack(
            side="left")
        ttk.Label(f, foreground="#555", justify="left", text=(
            "1) Dò số đang hiện   2) Làm số đó đổi trong game   3) Lọc bằng số "
            "mới, lặp tới khi còn vài kết quả   4) Đổi hoặc giữ cố định.\n"
            "Trong game: nhấn phím mở bảng, chọn nhóm \"Dò giá trị\", khỏi "
            "phải ra ngoài. Chỉ dùng cho game offline.")).pack(
            anchor="w", pady=4)

        row = ttk.Frame(f)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Kiểu số:").pack(side="left")
        ttk.Combobox(row, textvariable=self.kind, state="readonly", width=21,
                     values=list(ms.KINDS)).pack(side="left", padx=4)
        ttk.Label(row, text="Số:").pack(side="left")
        self.a, self.b = tk.StringVar(), tk.StringVar()
        box = ttk.Entry(row, textvariable=self.a, width=13)
        box.pack(side="left", padx=4)
        box.bind("<Return>", lambda e: self._ui_scan(
            self.engine is None or self.engine.state is None))
        ttk.Label(row, text="đến").pack(side="left")
        ttk.Entry(row, textvariable=self.b, width=9).pack(side="left", padx=4)
        self.bar = ttk.Progressbar(row, length=90)
        self.bar.pack(side="left", padx=4)
        ttk.Button(row, text="Dừng", width=6, command=self.stop).pack(
            side="left")

        row = ttk.Frame(f)
        row.pack(fill="x", pady=2)
        self.op1 = ttk.Combobox(row, state="readonly", width=13,
                                values=[t for t, _ in FIRST])
        self.op1.current(0)
        self.op1.pack(side="left")
        ttk.Button(row, text="Dò lần đầu",
                   command=lambda: self._ui_scan(True)).pack(
            side="left", padx=(4, 14))
        self.op2 = ttk.Combobox(row, state="readonly", width=13,
                                values=[t for t, _ in NEXT])
        self.op2.current(0)
        self.op2.pack(side="left")
        ttk.Button(row, text="Lọc tiếp",
                   command=lambda: self._ui_scan(False)).pack(
            side="left", padx=4)
        ttk.Button(row, text="Hoàn tác", command=self.undo).pack(side="left")

        self.info = ttk.Label(f, text="Chưa dò.", font=("", 9, "bold"))
        self.info.pack(anchor="w", pady=(4, 0))
        self.rows = {}
        self.results = self._tree(f, 8, (
            ("addr", "Địa chỉ", 190), ("type", "Kiểu", 70),
            ("old", "Lúc dò", 120), ("now", "Bây giờ", 120)))
        self.results.bind("<Double-Button-1>", lambda e: self._ui_add())
        row = ttk.Frame(f)
        row.pack(fill="x", pady=3)
        ttk.Button(row, text="▼ Lưu dòng đã chọn vào danh sách",
                   command=self._ui_add).pack(side="left")
        ttk.Label(row, foreground="#555",
                  text="không chọn dòng nào = lưu cả nhóm").pack(
            side="left", padx=6)

        self.table = self._tree(f, 6, (
            ("frozen", "Giữ", 45), ("name", "Tên", 170),
            ("addr", "Địa chỉ", 190), ("value", "Giá trị", 110)))
        self.table.bind("<Double-Button-1>", lambda e: self._ui_set())
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(3, 0))
        for text, fn in (("Đổi giá trị...", self._ui_set),
                         ("Giữ / thả", self._ui_toggle),
                         ("Đổi tên...", self._ui_rename),
                         ("Xóa", self._ui_delete)):
            ttk.Button(row, text=text, command=fn).pack(side="left", padx=2)

    def _tree(self, parent, height, cols):
        box = ttk.Frame(parent)
        box.pack(fill="both", expand=True)
        t = ttk.Treeview(box, columns=[c for c, _, _ in cols],
                         show="headings", height=height)
        for c, text, w in cols:
            t.heading(c, text=text, anchor="w")
            t.column(c, width=w, anchor="w")
        sb = ttk.Scrollbar(box, command=t.yview)
        t.config(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return t

    def refresh_games(self):
        if not winapi.IS_WIN:
            return
        self.pids = []
        names = []
        for pid, exe, title in winapi.list_windows():
            if exe.lower() not in winapi.NON_GAME_EXES:
                self.pids.append(pid)
                names.append("%s  (%s)" % (title[:45], exe))
        self.game["values"] = names

    def _pick(self):
        err = self.attach(self.pids[self.game.current()])
        if err:
            messagebox.showerror("Không gắn được", err)

    def _ui_scan(self, first):
        if not self.proc:
            messagebox.showinfo("Chưa chọn game", "Chọn game ở ô trên cùng.")
            return
        op = (FIRST[self.op1.current()] if first
              else NEXT[self.op2.current()])[1]
        a, b = ms.parse_number(self.a.get()), ms.parse_number(self.b.get())
        if op in NEEDS_NUMBER and a is None or op == "between" and b is None:
            messagebox.showerror("Thiếu số", "Nhập số hợp lệ, ví dụ 500 hoặc "
                                 "87,5.")
            return
        (self.scan_first if first else self.scan_next)(op, a, b)

    def _ui_add(self):
        if not self.engine or not self.engine.state:
            return
        found = {(a, d): v for a, d, v in self.engine.state.head(200)}
        sel = [self.rows[i] for i in self.results.selection()]
        rows = [(a, d, found.get((a, d), 0)) for a, d in sel] \
            or self.few_results()
        if rows:
            name = simpledialog.askstring("Đặt tên", "Tên (ví dụ: Tiền):",
                                          parent=self.app)
            if name is not None:
                self.add(rows, name.strip() or None)

    def _entry(self):
        sel = self.table.selection()
        return self.entries[self.table.index(sel[0])] if sel else None

    def _ui_set(self):
        e = self._entry()
        if e:
            text = simpledialog.askstring(e.name, "Giá trị mới:",
                                          parent=self.app)
            v = ms.parse_number(text or "")
            if v is not None:
                self.set_entry(e, v)

    def _ui_toggle(self):
        e = self._entry()
        if e:
            self.toggle(e)

    def _ui_rename(self):
        e = self._entry()
        if e:
            name = simpledialog.askstring("Đổi tên", "Tên mới:",
                                          initialvalue=e.name, parent=self.app)
            if name and name.strip():
                e.name = name.strip()
                self._save()
                self._show_table()

    def _ui_delete(self):
        e = self._entry()
        if e:
            self.entries.remove(e)
            self._save()
            self._show_table()

    def _show_all(self):
        self._show_results()
        self._show_table()

    def _show_results(self):
        self.info.config(text=self.summary())
        self.results.delete(*self.results.get_children())
        self.rows = {}
        if self.engine and self.engine.state:
            for addr, dt, v in self.engine.state.head(200):
                x = self.locate(dt, addr)
                iid = self.results.insert("", "end", values=(
                    self._where(x), ms.TYPE_NAMES[dt], ms.show(dt, v), ""))
                self.rows[iid] = (addr, dt)

    @staticmethod
    def _where(x):
        if x["module"]:
            return "%s+%X" % (x["module"], x["offset"])
        return "%X" % x["addr"] if x["addr"] else "cần dò lại"

    def _show_table(self):
        i = self.table.index(self.table.selection()[0]) \
            if self.table.selection() else None
        self.table.delete(*self.table.get_children())
        for e in self.entries:
            more = " (+%d)" % (len(e.at) - 1) if len(e.at) > 1 else ""
            self.table.insert("", "end", values=(
                "✔" if e.frozen else "", e.name, self._where(e.at[0]) + more,
                self._text(e)))
        kids = self.table.get_children()
        if i is not None and i < len(kids):
            self.table.selection_set(kids[i])
