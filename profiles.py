"""Profile cho từng game. Thêm game mới = thêm một profile ở đây."""
import os

# ------------------------------------------------------------ GTA Vice City
# Game offline hoàn toàn. Dùng mã cheat có sẵn của game, gõ tự động bằng
# phím (không sửa bộ nhớ nên ổn định hơn và ít phụ thuộc phiên bản exe).
GTA_VC = {
    "name": "GTA Vice City",
    "processes": ["gta-vc.exe", "gta_vc.exe", "testapp.exe", "gta-vc"],
    "titles": ["vice city"],
    # (mã, mô tả, nhóm)
    "cheats": [
        ("ASPIRINE", "Hồi đầy máu (và sửa lốp khi lái xe)", "Nhân vật"),
        ("PRECIOUSPROTECTION", "Giáp đầy", "Nhân vật"),
        ("LEAVEMEALONE", "Xóa mức truy nã về 0", "Nhân vật"),
        ("YOUWONTTAKEMEALIVE", "Tăng truy nã (2 sao)", "Nhân vật"),
        ("ICANTTAKEITANYMORE", "Chết ngay", "Nhân vật"),
        ("FANNYMAGNET", "Phụ nữ bị thu hút và vây quanh Tommy", "Nhân vật"),
        ("CERTAINDEATH", "Hút thuốc", "Nhân vật"),
        ("DEEPFRIEDMARSBARS", "Tay chân Tommy to ra", "Nhân vật"),
        ("PROGRAMMER", "Tay chân Tommy gầy đi", "Nhân vật"),
        ("THUGSTOOLS", "Bộ vũ khí 1 (cơ bản)", "Vũ khí"),
        ("PROFESSIONALTOOLS", "Bộ vũ khí 2 (trung bình)", "Vũ khí"),
        ("NUTTERTOOLS", "Bộ vũ khí 3 (nặng, có Minigun)", "Vũ khí"),
        ("PANZER", "Xe tăng", "Xe"),
        ("AMERICAHELICOPTER", "Trực thăng Hunter", "Xe"),
        ("FLYINGWAYS", "Thủy phi cơ Skimmer", "Xe"),
        ("BETTERTHANWALKING", "Xe Caddy", "Xe"),
        ("GETTHEREFAST", "Sabre Turbo", "Xe"),
        ("GETTHEREAMAZINGLYFAST", "Hotring Racer V2", "Xe"),
        ("GETTHEREVERYFASTINDEED", "Hotring Racer V3", "Xe"),
        ("GETTHEREQUICKLY", "Bloodring Banger (Glendale)", "Xe"),
        ("TRAVELINSTYLE", "Bloodring Banger (Oceanic)", "Xe"),
        ("RUBBISHCAR", "Xe rác Trashmaster", "Xe"),
        ("ROCKANDROLLCAR", "Limo Love Fist", "Xe"),
        ("THELASTRIDE", "Xe tang của Romero", "Xe"),
        ("COMEFLYWITHME", "Xe bay được", "Hiệu ứng xe"),
        ("AIRSHIP", "Trọng lực thấp, thuyền bay được", "Hiệu ứng xe"),
        ("SEAWAYS", "Xe chạy trên mặt nước", "Hiệu ứng xe"),
        ("GRIPISEVERYTHING", "Tăng độ bám và khả năng nhảy của xe", "Hiệu ứng xe"),
        ("GREENLIGHT", "Mọi đèn giao thông chuyển xanh", "Hiệu ứng xe"),
        ("BIGBANG", "Cho nổ mọi xe xung quanh", "Hiệu ứng xe"),
        ("LOADSOFLITTLETHINGS", "Tùy chỉnh tính năng xe", "Hiệu ứng xe"),
        ("AHAIRDRESSERSCAR", "Mọi xe màu hồng", "Hiệu ứng xe"),
        ("IWANTITPAINTEDBLACK", "Xe giao thông màu đen", "Hiệu ứng xe"),
        ("WHEELSAREALLINEED", "Chỉ thấy bánh xe", "Hiệu ứng xe"),
        ("MIAMITRAFFIC", "Giao thông đông và hung hăng", "Hiệu ứng xe"),
        ("ALOVELYDAY", "Trời nắng", "Thời tiết"),
        ("APLEASANTDAY", "Mây nhẹ", "Thời tiết"),
        ("ABITDRIEG", "Trời u ám", "Thời tiết"),
        ("CANTSEEATHING", "Sương mù", "Thời tiết"),
        ("CATSANDDOGS", "Mưa bão", "Thời tiết"),
        ("BOOOOOORING", "Làm chậm tốc độ game", "Tốc độ game"),
        ("ONSPEED", "Tăng tốc độ game", "Tốc độ game"),
        ("LIFEISPASSINGMEBY", "Tăng tốc đồng hồ trong game", "Tốc độ game"),
        ("FIGHTFIGHTFIGHT", "Người đi đường đánh nhau", "NPC"),
        ("NOBODYLIKESME", "Mọi NPC ghét Tommy", "NPC"),
        ("OURGODGIVENRIGHTTOBEARARMS", "Mọi NPC cầm vũ khí", "NPC"),
        ("CHICKSWITHGUNS", "Các cô gái cầm M4", "NPC"),
        ("HOPINGIRL", "NPC xung quanh lên xe Tommy", "NPC"),
        ("CHASESTAT", "Hiển thị mức truyền thông (Media Level)", "NPC"),
        ("IDONTHAVETHEMONEYSONNY", "Đổi nhân vật: Sonny Forelli", "Đổi nhân vật"),
        ("LOOKLIKELANCE", "Đổi nhân vật: Lance Vance", "Đổi nhân vật"),
        ("MYSONISALAWYER", "Đổi nhân vật: Ken Rosenberg", "Đổi nhân vật"),
        ("ONEARMEDBANDIT", "Đổi nhân vật: Phil Cassidy", "Đổi nhân vật"),
        ("CHEATSHAVEBEENCRACKED", "Đổi nhân vật: Ricardo Diaz", "Đổi nhân vật"),
        ("FOXYLITTLETHING", "Đổi nhân vật: Mercedes Cortez", "Đổi nhân vật"),
        ("ILOOKLIKEHILARY", "Đổi nhân vật: Hilary King", "Đổi nhân vật"),
        ("IWANTBIGTITS", "Đổi nhân vật: Candy Suxxx", "Đổi nhân vật"),
        ("ROCKANDROLLMAN", "Đổi nhân vật: Jezz Torrent", "Đổi nhân vật"),
        ("WELOVEOURDICK", "Đổi nhân vật: Dick", "Đổi nhân vật"),
        ("STILLLIKEDRESSINGUP", "Đổi nhân vật: người đi đường", "Đổi nhân vật"),
    ],
    # 8 mã gắn phím nóng Ctrl+Shift+1..8
    "favorites": ["ASPIRINE", "PRECIOUSPROTECTION", "LEAVEMEALONE",
                  "THUGSTOOLS", "PROFESSIONALTOOLS", "NUTTERTOOLS",
                  "PANZER", "ALOVELYDAY"],
}

# -------------------------------------------------------- Red Alert 2
# RA2 không có mã cheat gõ trong game. Cách phổ biến là trainer sửa bộ nhớ.
# Địa chỉ phụ thuộc phiên bản nên tool tự dò bằng số credits hiển thị.
RA2 = {
    "name": "Red Alert 2 / Yuri's Revenge",
    "processes": ["gamemd.exe", "game.exe", "ra2.exe", "ra2md.exe"],
    "titles": ["red alert", "yuri"],
}

# ------------------------------------------------------------ Cossacks
# Cheat có sẵn của game: bấm Enter, gõ mã, bấm Enter lần nữa.
# Chỉ dùng ở chế độ chơi đơn / skirmish với máy (chơi mạng sẽ lệch trạng thái).
# Mã lấy từ các trang cheat công khai; một số bản có thể phân biệt hoa/thường
# hoặc không có mã nào đó - thử nút khác hoặc dùng ô "Mã tùy ý".
COSSACKS = {
    "name": "Cossacks: Back to War",
    "processes": ["dmcr.exe", "cossacks.exe", "cossacks_btw.exe",
                  "btw.exe", "dmcr-btw.exe"],
    "titles": ["cossacks"],
    "cheats": [
        ("money", "Thêm tài nguyên (50.000 mỗi loại)"),
        ("supervizor", "Bật/tắt sương mù chiến tranh"),
        ("izmena", "Điều khiển quân đối phương (phím số 1-9 đổi phe)"),
        ("multitvar", "Hiện mọi đơn vị (bấm P để mở danh sách)"),
        ("www", "Bật tất cả mã trừ tài nguyên"),
        ("VICTORY", "Thắng màn chơi (phân biệt hoa/thường)"),
    ],
}

# ------------------------------------------------------------- Left 4 Dead
# Chỉ dùng cho campaign offline với bot (bạn là host). Không dùng khi chơi
# cùng người khác. Tool ghi một file cfg, trong game gõ: exec trainer_l4d
L4D_COMMANDS = [
    # (phím mặc định, lệnh, mô tả, bật mặc định)
    ("F5", "god", "Bật/tắt bất tử", True),
    ("F6", "give health", "Hồi đầy máu", True),
    ("F7", "give rifle", "Nhận súng trường", True),
    ("F8", "noclip", "Bật/tắt xuyên tường", False),
    ("F9", "give autoshotgun", "Nhận shotgun tự động", True),
    ("F10", "give ammo", "Nạp đầy đạn", True),
    ("KP_INS", "give pipe_bomb", "Nhận bom ống (pipe bomb)", True),
    ("KP_END", "give molotov", "Nhận Molotov", True),
    ("KP_DOWNARROW", "give pain_pills", "Nhận thuốc giảm đau", True),
    ("KP_PGDN", "give first_aid_kit", "Nhận bộ sơ cứu", True),
    ("KP_LEFTARROW", "give hunting_rifle", "Nhận súng bắn tỉa", False),
    ("KP_5", "give smg", "Nhận SMG", False),
    ("KP_RIGHTARROW", "boom", "Thả bom ống đang cháy dưới chân", False),
    ("KP_HOME", "fire", "Thả Molotov đang cháy dưới chân", False),
    ("KP_UPARROW", "z_spawn mob", "Gọi một đợt zombie tràn", False),
    ("KP_PGUP", "z_spawn tank", "Gọi Tank", False),
]
# (lệnh, giá trị mặc định, mô tả, bật mặc định) - giá trị sửa được trong giao diện
L4D_VARS = [
    ("sv_infinite_ammo", "1", "Đạn vô hạn (0 = tắt)", True),
    ("z_common_limit", "60", "Số zombie thường tối đa cùng lúc (càng cao càng đông)", False),
    ("z_mega_mob_size", "60", "Cỡ đợt zombie tràn (panic event)", False),
]

L4D_CFG_NAME = "trainer_l4d.cfg"


def l4d_default_dirs():
    roots = []
    for drive in "CDEFG":
        roots.append(drive + r":\Program Files (x86)\Steam")
        roots.append(drive + r":\Steam")
        roots.append(drive + r":\SteamLibrary")
    return [os.path.join(r, "steamapps", "common", "Left 4 Dead",
                         "left4dead", "cfg") for r in roots]


def find_l4d_cfg_dir():
    for d in l4d_default_dirs():
        if os.path.isdir(d):
            return d
    return None


def build_l4d_cfg(binds, extras):
    """binds: list[(key, lệnh)] ; extras: list[lệnh]. Trả về nội dung cfg."""
    lines = ["// Tạo bởi Game Trainer - chỉ dùng cho campaign offline với bot",
             "sv_cheats 1"]
    for key, cmd in binds:
        lines.append('bind "%s" "%s"' % (key, cmd))
    lines.extend(extras)
    lines.append('echo "Trainer da nap. Phim F5-F10 da duoc gan."')
    return "\n".join(lines) + "\n"


def write_l4d_cfg(cfg_dir, binds, extras):
    path = os.path.join(cfg_dir, L4D_CFG_NAME)
    with open(path, "w", encoding="utf-8") as f:
        f.write(build_l4d_cfg(binds, extras))
    return path
