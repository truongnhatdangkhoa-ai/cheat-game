"""Profile cho từng game. Thêm game mới = thêm một profile ở đây."""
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
