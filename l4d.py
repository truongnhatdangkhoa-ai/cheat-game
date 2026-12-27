"""Left 4 Dead 1 & 2: tạo file cfg gán phím và mở thẳng vào trận offline có cheat."""
import json
import os
import re
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import winapi

DIFFICULTY = [("Dễ", "Easy"), ("Thường", "Normal"), ("Khó", "Hard"),
              ("Cực khó", "Impossible")]

# Lệnh bật/tắt bằng một phím: tên alias -> (biến của game, chữ hiện trong chat)
TOGGLES = {"tr_god": ("god", "Bat tu"),
           "tr_ammo": ("sv_infinite_ammo", "Dan vo han")}

# (phím mặc định, lệnh, mô tả, bật mặc định)
L4D1 = {
    "id": "l4d1", "name": "Left 4 Dead", "appid": "500",
    "folder": "Left 4 Dead", "mod": "left4dead", "exe": "left4dead.exe",
    "cfg": "trainer_l4d",
    "maps": [("No Mercy (bệnh viện)", "l4d_hospital01_apartment"),
             ("Crash Course", "l4d_garage01_alleys"),
             ("Death Toll", "l4d_smalltown01_caves"),
             ("Dead Air (sân bay)", "l4d_airport01_greenhouse"),
             ("Blood Harvest", "l4d_farm01_hilltop"),
             ("The Sacrifice", "l4d_river01_docks")],
    "commands": [
        ("F5", "tr_god", "Bật/tắt bất tử", True),
        ("F6", "give health", "Hồi đầy máu", True),
        ("F7", "give rifle; give first_aid_kit; give pain_pills; "
               "give pipe_bomb", "BỘ ĐỒ NHANH: M16 + sơ cứu + thuốc + bom", True),
        ("F8", "noclip", "Bật/tắt bay xuyên tường", True),
        ("F9", "tr_ammo", "Bật/tắt đạn vô hạn", True),
        ("KP_INS", "give pipe_bomb", "Bom ống", True),
        ("KP_END", "give molotov", "Molotov", True),
        ("KP_DOWNARROW", "give pain_pills", "Thuốc giảm đau", True),
        ("KP_PGDN", "give first_aid_kit", "Bộ sơ cứu", True),
        ("KP_LEFTARROW", "give rifle", "Súng trường M16", True),
        ("KP_5", "give autoshotgun", "Shotgun tự động", True),
        ("KP_RIGHTARROW", "give hunting_rifle", "Súng bắn tỉa", True),
        ("KP_HOME", "give smg", "Tiểu liên SMG", True),
        ("KP_UPARROW", "give ammo", "Nạp đầy đạn", True),
        ("KP_PGUP", "z_spawn mob", "Gọi một đợt zombie", False),
        ("", "z_spawn tank", "Gọi Tank", False),
        ("", "z_spawn witch", "Gọi Witch", False),
        ("", "boom", "Thả bom ống đang cháy dưới chân", False),
        ("", "fire", "Thả Molotov đang cháy dưới chân", False),
    ],
}

L4D2 = {
    "id": "l4d2", "name": "Left 4 Dead 2", "appid": "550",
    "folder": "Left 4 Dead 2", "mod": "left4dead2", "exe": "left4dead2.exe",
    "cfg": "trainer_l4d2",
    "maps": [("Dead Center (khách sạn)", "c1m1_hotel"),
             ("Dark Carnival (hội chợ)", "c2m1_highway"),
             ("Swamp Fever (đầm lầy)", "c3m1_plankcountry"),
             ("Hard Rain (mưa bão)", "c4m1_milltown_a"),
             ("The Parish", "c5m1_waterfront"),
             ("The Passing", "c6m1_riverbank"),
             ("The Sacrifice", "c7m1_docks"),
             ("No Mercy (bệnh viện)", "c8m1_apartment"),
             ("Crash Course", "c9m1_alleys"),
             ("Death Toll", "c10m1_caves"),
             ("Dead Air (sân bay)", "c11m1_greenhouse"),
             ("Blood Harvest", "c12m1_hilltop"),
             ("Cold Stream", "c13m1_alpinecreek"),
             ("The Last Stand", "c14m1_junkyard")],
    "commands": [
        ("F5", "tr_god", "Bật/tắt bất tử", True),
        ("F6", "give health", "Hồi đầy máu", True),
        ("F7", "give rifle_ak47; give first_aid_kit; give adrenaline; "
               "give pipe_bomb; upgrade_add laser_sight",
         "BỘ ĐỒ NHANH: AK47 + laser + sơ cứu + adrenaline + bom", True),
        ("F8", "noclip", "Bật/tắt bay xuyên tường", True),
        ("F9", "tr_ammo", "Bật/tắt đạn vô hạn", True),
        ("KP_INS", "give pipe_bomb", "Bom ống", True),
        ("KP_END", "give molotov", "Molotov", True),
        ("KP_DOWNARROW", "give vomitjar", "Lọ mật Boomer", True),
        ("KP_PGDN", "give first_aid_kit", "Bộ sơ cứu", True),
        ("KP_LEFTARROW", "give rifle_ak47", "AK47", True),
        ("KP_5", "give rifle_m60", "Súng máy M60", True),
        ("KP_RIGHTARROW", "give autoshotgun", "Shotgun tự động", True),
        ("KP_HOME", "give weapon_grenade_launcher", "Súng phóng lựu", True),
        ("KP_UPARROW", "give sniper_military", "Súng bắn tỉa quân đội", True),
        ("KP_PGUP", "give chainsaw", "Cưa máy", True),
        ("KP_PLUS", "upgrade_add explosive_ammo", "Đạn nổ", True),
        ("KP_MINUS", "upgrade_add incendiary_ammo", "Đạn cháy", True),
        ("KP_MULTIPLY", "give adrenaline", "Ống adrenaline", True),
        ("KP_SLASH", "give defibrillator", "Máy sốc tim (cứu bạn đã chết)", True),
        ("KP_DEL", "warp_all_survivors_here", "Kéo cả đội về chỗ mình", True),
        ("", "give ammo", "Nạp đầy đạn", False),
        ("", "upgrade_add laser_sight", "Gắn laser", False),
        ("", "give pistol_magnum", "Súng lục Magnum", False),
        ("", "give shotgun_spas", "Shotgun SPAS", False),
        ("", "give rifle_desert", "Súng trường SCAR", False),
        ("", "give pain_pills", "Thuốc giảm đau", False),
        ("", "z_spawn mob", "Gọi một đợt zombie", False),
        ("", "z_spawn tank", "Gọi Tank", False),
        ("", "z_spawn witch", "Gọi Witch", False),
        ("", "z_spawn charger", "Gọi Charger", False),
        ("", "director_force_panic_event", "Gây hoảng loạn (zombie ùa tới)", False),
        ("", "director_stop", "Ngừng sinh zombie", False),
        ("", "director_start", "Sinh zombie trở lại", False),
    ],
}

# (lệnh, giá trị mặc định, mô tả, bật mặc định)
VARS = [
    ("god", "1", "Bất tử ngay khi vào trận", False),
    ("sv_infinite_ammo", "1", "Đạn vô hạn ngay khi vào trận", True),
    ("z_common_limit", "60", "Số zombie tối đa cùng lúc (mặc định game khoảng 30)", False),
    ("z_mega_mob_size", "60", "Cỡ đợt zombie tràn", False),
]


# ------------------------------------------------------------ tìm thư mục
def steam_path():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Valve\Steam") as k:
            return os.path.normpath(winreg.QueryValueEx(k, "SteamPath")[0])
    except (ImportError, OSError):
        return None


def steam_libraries(steam):
    """Mọi thư viện Steam (kể cả ổ khác), đọc từ libraryfolders.vdf."""
    libs = [steam]
    try:
        with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"),
                  encoding="utf-8", errors="replace") as f:
            for p in re.findall(r'"path"\s+"([^"]+)"', f.read()):
                libs.append(os.path.normpath(p.replace("\\\\", "\\")))
    except OSError:
        pass
    return libs


def find_cfg_dir(prof, steam=None):
    libs = []
    steam = steam or steam_path()
    if steam:
        libs += steam_libraries(steam)
    for d in "CDEFGH":
        libs += [d + r":\Program Files (x86)\Steam", d + r":\Steam",
                 d + r":\SteamLibrary"]
    for lib in libs:
        p = os.path.join(lib, "steamapps", "common", prof["folder"],
                         prof["mod"], "cfg")
        if os.path.isdir(p):
            return p
    return None


# ------------------------------------------------------------ file cfg
def build_cfg(binds, extras):
    """binds: [(phím, lệnh)], extras: ["lệnh giá_trị"]. Chỉ dùng ký tự ASCII."""
    start = dict(x.split(None, 1) for x in extras if " " in x)
    out = ["// Game Trainer - chi dung khi choi offline voi bot",
           "sv_cheats 1", "con_enable 1"]
    for name, (var, label) in TOGGLES.items():
        on = start.get(var, "0") != "0"
        out += ['alias %s_on "%s 1; alias %s %s_off; say [Trainer] %s BAT"'
                % (name, var, name, name, label),
                'alias %s_off "%s 0; alias %s %s_on; say [Trainer] %s TAT"'
                % (name, var, name, name, label),
                'alias %s "%s_%s"' % (name, name, "off" if on else "on")]
        if var not in start:
            out.append("%s 0" % var)
    out += extras
    out += ['bind "%s" "%s"' % b for b in binds]
    out.append('echo "[Trainer] Da nap %d phim."' % len(binds))
    return "\n".join(out) + "\n"


def write_cfg(cfg_dir, prof, binds, extras):
    path = os.path.join(cfg_dir, prof["cfg"] + ".cfg")
    with open(path, "w", encoding="ascii", errors="replace") as f:
        f.write(build_cfg(binds, extras))
    with open(os.path.join(cfg_dir, prof["cfg"] + "_off.cfg"), "w",
              encoding="ascii") as f:
        f.write("\n".join(['unbind "%s"' % k for k, _ in binds]
                          + ["god 0", "sv_infinite_ammo 0", "sv_cheats 0"])
                + "\n")
    return path


def console_line(prof, game_map, diff):
    return "sv_cheats 1; sv_lan 1; z_difficulty %s; exec %s; map %s" % (
        diff, prof["cfg"], game_map)


def launch_command(prof, cfg_dir, game_map, diff, steam=None):
    """Lệnh mở game: -insecure chặn vào server có VAC, sv_lan 1 giữ trận offline."""
    args = ["-insecure", "-console", "+sv_lan", "1", "+sv_cheats", "1",
            "+z_difficulty", diff, "+exec", prof["cfg"], "+map", game_map]
    steam = steam or steam_path()
    if "steamapps" in cfg_dir.lower() and steam:
        return [os.path.join(steam, "steam.exe"), "-applaunch",
                prof["appid"]] + args
    root = os.path.dirname(os.path.dirname(os.path.normpath(cfg_dir)))
    return [os.path.join(root, prof["exe"]), "-game", prof["mod"]] + args


_HEALTH = ("health", "first_aid_kit", "pain_pills", "adrenaline",
           "defibrillator", "ammo")
_BOMBS = ("pipe_bomb", "molotov", "vomitjar")


def menu_groups(prof, diff="Normal"):
    """Nội dung bảng nhanh: [(nhóm, [(chữ, lệnh console)])]."""
    g = {k: [] for k in ("Hay dùng", "Vũ khí", "Bom", "Máu và đạn",
                         "Zombie", "Vào màn")}
    g["Hay dùng"] = [("Bất tử: BẬT", "god 1"), ("Bất tử: TẮT", "god 0"),
                     ("Đạn vô hạn: BẬT", "sv_infinite_ammo 1"),
                     ("Đạn vô hạn: TẮT", "sv_infinite_ammo 0")]
    for _key, cmd, desc, _on in prof["commands"]:
        if cmd in TOGGLES:
            continue
        first = cmd.split(";")[0].split()
        if ";" in cmd or first[0] in ("noclip", "warp_all_survivors_here"):
            name = "Hay dùng"
        elif first[0] in ("z_spawn", "boom", "fire") \
                or first[0].startswith("director"):
            name = "Zombie"
        elif first[-1] in _HEALTH or first[-1].endswith("_ammo"):
            name = "Máu và đạn"
        elif first[-1] in _BOMBS:
            name = "Bom"
        else:
            name = "Vũ khí"
        g[name].append((desc, cmd))
    g["Zombie"] += [("Số zombie cùng lúc: %d" % n, "z_common_limit %d" % n)
                    for n in (0, 30, 60, 100)]
    g["Vào màn"] = [(n, "sv_lan 1; z_difficulty %s; map %s" % (diff, m))
                    for n, m in prof["maps"]]
    return [(k, [(d, "sv_cheats 1; " + c) for d, c in v])
            for k, v in g.items()]


# ------------------------------------------------------------ lưu cài đặt
def settings_path():
    return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                        "GameTrainer", "settings.json")


def load_settings():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(section, value):
    d = load_settings()
    d[section] = value
    os.makedirs(os.path.dirname(settings_path()), exist_ok=True)
    with open(settings_path(), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------ giao diện
class L4dTab:
    def __init__(self, app, nb, prof, make_key_entry):
        self.app, self.prof = app, prof
        saved = load_settings().get(prof["id"], {})
        outer = ttk.Frame(nb, padding=6)
        nb.add(outer, text=prof["name"])

        box = ttk.LabelFrame(outer, text="Chơi nhanh (offline với bot)",
                             padding=6)
        box.pack(fill="x")
        row = ttk.Frame(box)
        row.pack(fill="x")
        ttk.Label(row, text="Màn:").pack(side="left")
        self.map = ttk.Combobox(row, state="readonly", width=27,
                                values=[n for n, _ in prof["maps"]])
        self.map.current(self._index(saved.get("map"), prof["maps"], 0))
        self.map.pack(side="left", padx=4)
        ttk.Label(row, text="Độ khó:").pack(side="left")
        self.diff = ttk.Combobox(row, state="readonly", width=9,
                                 values=[n for n, _ in DIFFICULTY])
        self.diff.current(self._index(saved.get("diff"), DIFFICULTY, 1))
        self.diff.pack(side="left", padx=4)
        ttk.Button(row, text="▶ CHƠI NGAY CÓ CHEAT",
                   command=self.play).pack(side="left", padx=6)
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        ttk.Label(row, text="Thư mục cfg:").pack(side="left")
        d = saved.get("dir")
        self.dir = tk.StringVar(value=d if d and os.path.isdir(d)
                                else find_cfg_dir(prof) or "")
        ttk.Entry(row, textvariable=self.dir, width=42).pack(
            side="left", padx=4)
        ttk.Button(row, text="Chọn...", command=self.browse).pack(side="left")
        ttk.Button(row, text="Lưu phím", command=self.save).pack(
            side="left", padx=4)
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(6, 0))
        ttk.Label(row, text="Game đang mở sẵn? Dán lệnh này vào console (~):"
                  ).pack(side="left")
        ttk.Button(row, text="Chép lệnh", command=self.copy).pack(
            side="left", padx=4)

        ttk.Label(outer, justify="left", text=(
            "Trong game: phím mở bảng cheat dùng được mọi lệnh. Phím riêng bên "
            "dưới là để bấm cho nhanh.\nĐổi phím: rê chuột vào ô rồi nhấn phím (Esc = xóa, chuột giữa = "
            "MOUSE3). Numpad: bật NumLock.\nTên phím Numpad: KP_INS=0, "
            "KP_END=1, KP_DOWNARROW=2, KP_PGDN=3, KP_LEFTARROW=4, KP_5=5,\n"
            "KP_RIGHTARROW=6, KP_HOME=7, KP_UPARROW=8, KP_PGUP=9, KP_DEL=dấu "
            "chấm.")).pack(anchor="w", pady=4)

        canvas = tk.Canvas(outer, highlightthickness=0, height=260)
        sb = ttk.Scrollbar(outer, command=canvas.yview)
        canvas.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        f = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=f, anchor="nw")
        f.bind("<Configure>", lambda e: canvas.config(
            scrollregion=canvas.bbox("all")))

        def wheel(e):
            canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")

        self.vars, r = [], 0
        for cmd, val, desc, on in VARS:
            on, val = saved.get("vars", {}).get(cmd, [on, val])
            v, k = tk.BooleanVar(value=on), tk.StringVar(value=val)
            ttk.Checkbutton(f, variable=v).grid(row=r, column=0)
            ttk.Entry(f, textvariable=k, width=16).grid(row=r, column=1)
            ttk.Label(f, text=desc).grid(row=r, column=2, sticky="w", padx=6)
            self.vars.append((v, k, cmd))
            r += 1
        ttk.Separator(f).grid(row=r, column=0, columnspan=3, sticky="ew",
                              pady=6)
        r += 1
        self.binds = []
        for key, cmd, desc, on in prof["commands"]:
            on, key = saved.get("binds", {}).get(cmd, [on, key])
            v, k = tk.BooleanVar(value=on), tk.StringVar(value=key)
            ttk.Checkbutton(f, variable=v).grid(row=r, column=0)
            make_key_entry(f, k, width=16, on_assign=self.assigned).grid(
                row=r, column=1)
            ttk.Label(f, text=desc).grid(row=r, column=2, sticky="w", padx=6)
            self.binds.append((v, k, cmd))
            r += 1
        for w in [canvas, f] + f.winfo_children():
            w.bind("<MouseWheel>", wheel)

    @staticmethod
    def _index(value, pairs, default):
        return next((i for i, (_, v) in enumerate(pairs) if v == value),
                    default)

    def assigned(self, var, name):
        """Phím vừa gán: tự tick lệnh đó, và xóa phím này ở lệnh khác."""
        cleared = []
        for v, k, _cmd in self.binds:
            if k is var:
                v.set(True)
            elif k.get().lower() == name.lower():
                k.set("")
                cleared.append(_cmd)
        if cleared:
            self.app.status.set("Phím %s trùng, đã bỏ gán ở: %s" % (
                name, ", ".join(cleared)))

    def browse(self):
        d = filedialog.askdirectory(
            title="Chọn thư mục %s\\cfg" % self.prof["mod"])
        if d:
            self.dir.set(d)

    def choice(self):
        return (self.prof["maps"][self.map.current()][1],
                DIFFICULTY[self.diff.current()][1])

    def save(self):
        """Ghi cfg + nhớ cài đặt. Trả về đường dẫn, None nếu lỗi."""
        d = self.dir.get().strip()
        if not os.path.isdir(d):
            messagebox.showerror("Lỗi", "Chưa có thư mục cfg. Bấm Chọn... rồi "
                                 "tìm tới thư mục %s\\cfg của game."
                                 % self.prof["mod"])
            return None
        binds = [(k.get(), c) for v, k, c in self.binds if v.get() and k.get()]
        extras = ["%s %s" % (c, k.get().strip()) for v, k, c in self.vars
                  if v.get() and re.fullmatch(r"\d+", k.get().strip())]
        try:
            path = write_cfg(d, self.prof, binds, extras)
            game_map, diff = self.choice()
            save_settings(self.prof["id"], {
                "dir": d, "map": game_map, "diff": diff,
                "binds": {c: [v.get(), k.get()] for v, k, c in self.binds},
                "vars": {c: [v.get(), k.get()] for v, k, c in self.vars}})
        except OSError as e:
            messagebox.showerror("Lỗi", str(e))
            return None
        self.app.status.set("Đã lưu %d phím. Đang ở trong trận thì gõ console: "
                            "exec %s" % (len(binds), self.prof["cfg"]))
        return path

    def copy(self):
        if self.save():
            self.app.clipboard_clear()
            self.app.clipboard_append(console_line(self.prof, *self.choice()))
            self.app.status.set("Đã chép. Vào game mở console (~), Ctrl+V, "
                                "Enter.")

    def play(self):
        if not self.save():
            return
        if winapi.IS_WIN and winapi.find_pid([self.prof["exe"]]):
            self.copy()
            messagebox.showinfo("Game đang mở", "Game đang chạy sẵn nên đã "
                                "chép lệnh. Vào game mở console (~), Ctrl+V, "
                                "Enter.")
            return
        cmd = launch_command(self.prof, self.dir.get().strip(),
                             *self.choice())
        try:
            subprocess.Popen(cmd, cwd=os.path.dirname(cmd[0]))
        except OSError as e:
            messagebox.showerror("Không mở được game", "%s\n%s" % (cmd[0], e))
            return
        self.app.status.set("Đang mở %s..." % self.prof["name"])
