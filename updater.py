"""Tự cập nhật: xem bản mới trên GitHub, tải về, kiểm tra mã SHA-256, thay file
.exe đang chạy rồi mở lại. Cài đặt nằm ở %APPDATA% nên không mất."""
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import messagebox, ttk

from version import VERSION

REPO = "truongnhatdangkhoa-ai/cheat-game"
API = "https://api.github.com/repos/%s/releases/latest" % REPO
FILES = "https://github.com/%s/releases/download/" % REPO
LOCAL = "http://127.0.0.1:"              # chỉ dùng khi tự kiểm tra
ASSET = "GameTrainer.exe"
EVERY = 6 * 3600 * 1000                  # app chạy nền lâu thì 6 giờ xem lại


def parts(version):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version.strip())
    return tuple(map(int, m.groups())) if m else None


def newer(version, than=VERSION):
    a, b = parts(version), parts(than)
    return bool(a and b and a > b)


def _open(url, timeout=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers={
        "User-Agent": "GameTrainer/" + VERSION,
        "Accept": "application/octet-stream, application/json"}),
        timeout=timeout)


def latest(api=API):
    """{"version", "notes", "exe", "sha"} của bản mới nhất, None nếu thiếu file."""
    with _open(api) as r:
        d = json.load(r)
    urls = {a["name"]: a["browser_download_url"] for a in d["assets"]}
    exe, sha = urls.get(ASSET), urls.get(ASSET + ".sha256")
    good = LOCAL if api.startswith(LOCAL) else FILES
    if not exe or not sha or not exe.startswith(good) \
            or not sha.startswith(good) or not parts(d["tag_name"]):
        return None
    return {"version": d["tag_name"].lstrip("v"), "notes": d.get("body") or "",
            "exe": exe, "sha": sha}


def download(info, path, progress=lambda part: None):
    """Tải về path; sai mã SHA-256 thì xóa và báo lỗi."""
    with _open(info["sha"]) as r:
        want = r.read(200).decode("ascii", "replace").split()[0].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", want):
        raise ValueError("Mã kiểm tra của bản mới không hợp lệ.")
    h = hashlib.sha256()
    try:
        with _open(info["exe"], 60) as r, open(path, "wb") as f:
            total, done = int(r.headers.get("Content-Length") or 0), 0
            while True:
                data = r.read(256 * 1024)
                if not data:
                    break
                f.write(data)
                h.update(data)
                done += len(data)
                progress(done / total if total else 0)
        if h.hexdigest() != want:
            raise ValueError("File tải về bị hỏng, chưa cập nhật gì. Thử lại sau.")
    except BaseException:
        if os.path.exists(path):
            os.remove(path)
        raise


def swap(exe, new):
    """Đổi tên file đang chạy thành .old rồi đặt file mới vào chỗ cũ."""
    old = exe + ".old"
    if os.path.exists(old):
        os.remove(old)
    os.rename(exe, old)
    try:
        os.rename(new, exe)
    except OSError:
        os.rename(old, exe)               # không được thì trả lại như cũ
        raise


def restart(exe, args=()):
    env = dict(os.environ)
    # không có dòng này, bản mới sẽ dùng nhầm thư mục tạm của bản cũ
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen([exe, *args], cwd=os.path.dirname(exe), env=env,
                     close_fds=True)


def clean_old(exe):
    """Xóa bản cũ sau khi bản mới đã chạy được (bản cũ có thể chưa tắt hẳn)."""
    for name in (exe + ".old", exe + ".moi"):
        for _ in range(40):
            try:
                os.remove(name)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.5)


class Updater:
    def __init__(self, app, bar, before, log, api=API):
        self.app, self.log, self.api = app, log, api
        self.frozen = getattr(sys, "frozen", False)
        self.exe = sys.executable
        self.info = None
        self.busy = False
        self.restart_args = ()
        self.q = queue.Queue()
        self.button = ttk.Button(bar, text="Kiểm tra cập nhật",
                                 command=lambda: self.check(True))
        self.button.pack(side="right", padx=4)
        self.before = before
        self.box = tk.Frame(app, bg="#1f6fd6")
        self.text = tk.Label(self.box, bg="#1f6fd6", fg="white",
                             font=("", 10, "bold"))
        self.text.pack(side="left", padx=10, pady=6)
        self.buttons = [
            ttk.Button(self.box, text="Để sau", command=self.box.pack_forget),
            ttk.Button(self.box, text="Có gì mới", command=self.show_notes),
            ttk.Button(self.box, text="Cập nhật ngay", command=self.install)]
        for b in self.buttons:
            b.pack(side="right", padx=4, pady=6)
        app.after(100, self._poll)

    def start(self):
        if self.frozen:
            threading.Thread(target=clean_old, args=(self.exe,),
                             daemon=True).start()
        self._again()

    def _again(self):
        self.check(False)
        self.app.after(EVERY, self._again)

    def _run(self, fn):
        def work():
            try:
                fn()
            except Exception as e:
                self.log("cập nhật: %r" % (e,))
                self.q.put(("error", e))
        threading.Thread(target=work, daemon=True).start()

    def check(self, asked):
        """asked: người dùng tự bấm, nên báo cả khi không có gì mới hoặc lỗi mạng."""
        if self.busy:
            return
        self.asked = asked
        self._run(lambda: self.q.put(("latest", latest(self.api))))

    def install(self):
        if self.busy or not self.info:
            return
        if not self.frozen:
            messagebox.showinfo("Cập nhật", "Bạn đang chạy từ mã nguồn. Chỉ "
                                "bản GameTrainer.exe mới tự cập nhật được.")
            return
        self.busy = True
        for b in self.buttons:
            b.state(["disabled"])
        new = self.exe + ".moi"

        def work():
            download(self.info, new, lambda p: self.q.put(("progress", p)))
            swap(self.exe, new)
            self.q.put(("ready", None))
        self._run(work)

    def _poll(self):
        while not self.q.empty():
            kind, v = self.q.get()
            if kind == "latest":
                self._found(v)
            elif kind == "progress":
                self.text.config(text="Đang tải bản %s... %d%%" % (
                    self.info["version"], v * 100))
            elif kind == "ready":
                self.log("đã cập nhật lên %s, mở lại" % self.info["version"])
                try:
                    restart(self.exe, self.restart_args)
                except OSError as e:
                    messagebox.showinfo("Đã cập nhật", "Đã có bản mới. Hãy tự "
                                        "mở lại GameTrainer.\n%s" % e)
                self.app.destroy()
                return
            elif kind == "error":
                self._failed(v)
        self.app.after(100, self._poll)

    def _found(self, info):
        if info and newer(info["version"]):
            self.info = info
            self.text.config(text="Có bản mới %s (đang dùng %s)" % (
                info["version"], VERSION))
            self.box.pack(fill="x", side="top", before=self.before)
            self.app.status.set("Có bản mới %s, bấm Cập nhật ngay."
                                % info["version"])
        elif self.asked:
            self.app.status.set("Bạn đang dùng bản mới nhất (%s)." % VERSION)

    def _failed(self, e):
        text = "%s" % (e if isinstance(e, ValueError) else
                       "Không kết nối được tới GitHub." if not self.busy else
                       "Không cập nhật được: %s" % e)
        if self.busy:
            self.busy = False
            for b in self.buttons:
                b.state(["!disabled"])
            self.text.config(text="Có bản mới %s, cập nhật chưa được"
                             % self.info["version"])
            messagebox.showerror("Chưa cập nhật được", text)
        elif self.asked:
            self.app.status.set(text)

    def show_notes(self):
        top = tk.Toplevel(self.app)
        top.title("Có gì mới ở %s" % self.info["version"])
        top.geometry("560x420")
        t = tk.Text(top, wrap="word", padx=12, pady=10, font=("Segoe UI", 10))
        t.insert("1.0", self.info["notes"].replace("**", "").replace("`", ""))
        t.config(state="disabled")
        t.pack(fill="both", expand=True)
