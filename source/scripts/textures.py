"""Generate all sign / LED / clock / flag textures with Pillow.
Everything is original procedural artwork, no copyrighted photos used.
"""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "textures")
os.makedirs(OUT, exist_ok=True)
random.seed(20261217)

F_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
F_REG = "C:/Windows/Fonts/msyh.ttc"
F_HEI = "C:/Windows/Fonts/simhei.ttf"
F_KAI = "C:/Windows/Fonts/simkai.ttf"
F_IMPACT = "C:/Windows/Fonts/impact.ttf"
F_ARIALBD = "C:/Windows/Fonts/arialbd.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(d, cx, cy, txt, fnt, fill, stroke=0, stroke_fill=None, spacing=0):
    if spacing:
        # manual letter spacing
        widths = [d.textlength(ch, font=fnt) for ch in txt]
        total = sum(widths) + spacing * (len(txt) - 1)
        x = cx - total / 2
        for ch, w in zip(txt, widths):
            d.text((x, cy), ch, font=fnt, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=stroke_fill)
            x += w + spacing
    else:
        d.text((cx, cy), txt, font=fnt, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=stroke_fill)


def fit_font(d, txt, path, max_w, max_h, start=200, spacing=0):
    size = start
    while size > 10:
        f = font(path, size)
        if spacing:
            w = sum(d.textlength(c, font=f) for c in txt) + spacing * (len(txt) - 1)
        else:
            w = d.textlength(txt, font=f)
        if w <= max_w and size <= max_h:
            return f
        size -= 2
    return font(path, 12)


def vgrad(w, h, c1, c2):
    img = Image.new("RGB", (w, h), c1)
    top = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        top.putpixel((0, y), tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    return top.resize((w, h))


def hgrad(w, h, c1, c2):
    img = Image.new("RGB", (w, h), c1)
    top = Image.new("RGB", (w, 1))
    for x in range(w):
        t = x / max(1, w - 1)
        top.putpixel((x, 0), tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    return top.resize((w, h))


def glow_layer(size, draw_fn, blur=18):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_fn(d)
    return layer.filter(ImageFilter.GaussianBlur(blur))


def add_glow(img, draw_fn, blur=20, passes=2):
    base = img.convert("RGBA")
    for _ in range(passes):
        base = Image.alpha_composite(base, glow_layer(img.size, draw_fn, blur))
    return base.convert("RGB")


# ---------------------------------------------------------------- clock face
def make_clock():
    S = 1024
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S // 2
    R = 470
    d.ellipse((cx - R - 22, cy - R - 22, cx + R + 22, cy + R + 22), fill=(92, 72, 48, 255))
    d.ellipse((cx - R - 8, cy - R - 8, cx + R + 8, cy + R + 8), fill=(176, 142, 86, 255))
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(216, 203, 176, 255))
    d.ellipse((cx - R + 26, cy - R + 26, cx + R - 26, cy + R - 26), outline=(60, 52, 44, 255), width=8)
    # minute ticks
    for i in range(60):
        a = math.radians(i * 6 - 90)
        r1 = R - 34
        r2 = R - (86 if i % 5 == 0 else 58)
        w = 12 if i % 5 == 0 else 4
        d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
               fill=(34, 30, 26, 255), width=w)
    # numerals
    for i in range(1, 13):
        a = math.radians(i * 30 - 90)
        r = R - 150
        f = font(F_ARIALBD, 92)
        d.text((cx + r * math.cos(a), cy + r * math.sin(a)), str(i), font=f, fill=(28, 24, 20, 255), anchor="mm")
    f = font(F_BOLD, 40)
    d.text((cx, cy - 96), "二七纪念塔", font=f, fill=(90, 62, 38, 255), anchor="mm")
    f2 = font(F_ARIALBD, 30)
    d.text((cx, cy + 112), "ZHENGZHOU · 1971", font=f2, fill=(90, 62, 38, 255), anchor="mm")
    # hands at 17:42 (dusk)
    hour_ang = math.radians((5 + 42 / 60) * 30 - 90)
    min_ang = math.radians(42 * 6 - 90)

    def hand(ang, length, width, tail=40, col=(24, 22, 20, 255)):
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy, dx
        pts = [(cx + dx * length, cy + dy * length),
               (cx + px * width, cy + py * width - dy * 0),
               (cx - dx * tail, cy - dy * tail),
               (cx - px * width, cy - py * width)]
        d.polygon(pts, fill=col)

    hand(hour_ang, 210, 18, 46)
    hand(min_ang, 320, 12, 56)
    d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=(176, 142, 86, 255))
    d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(40, 32, 24, 255))
    img.save(os.path.join(OUT, "clock_face.png"))


# ---------------------------------------------------------------- LED hero screens
def make_led_asia():
    W, H = 2048, 1024
    img = vgrad(W, H, (10, 12, 48), (60, 12, 86))
    d = ImageDraw.Draw(img)
    # sweeping aurora ribbons
    for k in range(7):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        pts = []
        for x in range(0, W + 40, 40):
            y = H * 0.55 + math.sin(x / 230.0 + k * 0.7) * (150 + 30 * k) + (k - 3) * 34
            pts.append((x, y))
        dl.line(pts, fill=[(255, 40, 140, 160), (0, 220, 255, 150), (255, 170, 40, 130), (140, 80, 255, 160)][k % 4],
                width=26 + 8 * k, joint="curve")
        layer = layer.filter(ImageFilter.GaussianBlur(22))
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    d = ImageDraw.Draw(img)
    # giant glowing planet / orb (naked-eye 3D style)
    orb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    do = ImageDraw.Draw(orb)
    ox, oy, R = 1560, 500, 300
    for r, c in [(R + 70, (255, 80, 180, 45)), (R + 30, (255, 120, 60, 80)), (R, (255, 150, 60, 255)),
                 (R - 30, (255, 90, 110, 255)), (R - 90, (180, 60, 220, 255)), (R - 160, (80, 80, 255, 255))]:
        do.ellipse((ox - r, oy - r, ox + r, oy + r), fill=c)
    # ring around orb
    for w, col in [(34, (120, 240, 255, 220)), (12, (255, 255, 255, 240))]:
        do.ellipse((ox - 420, oy - 110, ox + 420, oy + 110), outline=col, width=w)
    orb = orb.filter(ImageFilter.GaussianBlur(2))
    img = Image.alpha_composite(img.convert("RGBA"), orb).convert("RGB")
    d = ImageDraw.Draw(img)
    # text block
    f_big = font(F_BOLD, 168)
    d.text((120, 210), "亚细亚", font=f_big, fill=(255, 255, 255), stroke_width=4, stroke_fill=(255, 60, 140))
    d.text((120, 400), "卓悦城", font=f_big, fill=(255, 224, 120), stroke_width=4, stroke_fill=(255, 90, 40))
    f_sub = font(F_BOLD, 64)
    d.text((132, 612), "潮玩食趣新领地", font=f_sub, fill=(140, 240, 255))
    f_en = font(F_ARIALBD, 42)
    d.text((136, 704), "SINCE 1989 · ERQI SQUARE · ZHENGZHOU", font=f_en, fill=(230, 230, 255))
    # corner badge
    d.rounded_rectangle((132, 780, 700, 880), radius=50, fill=(255, 60, 120))
    text_center(d, 416, 830, "二七商圈 · 越夜越精彩", font(F_BOLD, 46), (255, 255, 255))
    img.save(os.path.join(OUT, "led_asia.png"))

    # side vertical-ish screen
    W, H = 1024, 1024
    img = vgrad(W, H, (150, 10, 30), (255, 90, 30))
    d = ImageDraw.Draw(img)
    for i in range(14):
        x = random.randint(0, W); y = random.randint(0, H); r = random.randint(40, 160)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 210, 80, 40))
    img = img.filter(ImageFilter.GaussianBlur(30)); d = ImageDraw.Draw(img)
    text_center(d, W // 2, 250, "亚细亚", font(F_BOLD, 230), (255, 255, 255), 6, (120, 10, 20))
    text_center(d, W // 2, 500, "卓悦城", font(F_BOLD, 210), (255, 235, 150), 6, (120, 10, 20))
    text_center(d, W // 2, 720, "6F 美食 · 潮玩 · 影院", font(F_BOLD, 62), (255, 255, 255))
    d.rounded_rectangle((200, 810, 824, 930), radius=60, fill=(255, 255, 255))
    text_center(d, W // 2, 870, "德化街北口 东侧", font(F_BOLD, 58), (180, 20, 30))
    img.save(os.path.join(OUT, "led_asia_side.png"))


def make_led_suning():
    W, H = 1280, 720
    img = hgrad(W, H, (200, 16, 20), (255, 70, 30))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 250, H), fill=(20, 70, 200))
    text_center(d, 125, 250, "Suning", font(F_ARIALBD, 62), (255, 220, 40))
    text_center(d, 125, 350, "苏宁易购", font(F_BOLD, 72), (255, 255, 255))
    text_center(d, 125, 470, "30周年", font(F_BOLD, 50), (255, 220, 40))
    text_center(d, 760, 220, "换新就现在", font(F_BOLD, 150), (255, 255, 255), 5, (150, 10, 10))
    text_center(d, 760, 430, "家电 · 3C · 数码 5折起", font(F_BOLD, 82), (255, 236, 120))
    d.rounded_rectangle((380, 540, 1140, 650), radius=55, fill=(255, 230, 60))
    text_center(d, 760, 595, "二七广场 商城大厦 1-4F", font(F_BOLD, 58), (190, 20, 20))
    img.save(os.path.join(OUT, "led_suning.png"))


def make_billboards():
    # West mall giant fashion billboard (inspired by 2024 photo "ONLY" white/blue ad)
    W, H = 1920, 720
    img = hgrad(W, H, (238, 240, 245), (190, 205, 225))
    d = ImageDraw.Draw(img)
    # abstract model silhouette blocks
    d.ellipse((1250, 120, 1470, 340), fill=(236, 196, 170))
    d.polygon([(1180, 720), (1260, 330), (1460, 330), (1580, 720)], fill=(30, 40, 80))
    d.ellipse((1180, 90, 1500, 380), fill=(24, 30, 58))
    d.ellipse((1260, 130, 1440, 330), fill=(236, 196, 170))
    d.polygon([(1220, 720), (1270, 360), (1450, 360), (1540, 720)], fill=(210, 60, 70))
    d.rectangle((60, 0, 640, H), fill=(22, 54, 132))
    d.text((100, 90), "ONLY", font=font(F_ARIALBD, 190), fill=(255, 255, 255))
    text_center(d, 350, 360, "郑州 · 二七广场", font(F_BOLD, 74), (255, 255, 255))
    text_center(d, 350, 480, "银基影城 国际影城", font(F_BOLD, 58), (255, 226, 90))
    text_center(d, 350, 590, "6F 巨幕厅 正在热映", font(F_REG, 44), (210, 225, 255))
    f = font(F_BOLD, 120)
    d.text((700, 110), "夏日新风尚", font=f, fill=(26, 44, 96))
    d.text((700, 260), "城市灵感 · 自在生长", font=font(F_BOLD, 70), fill=(70, 96, 150))
    d.rounded_rectangle((700, 400, 1160, 520), radius=12, fill=(210, 40, 60))
    text_center(d, 930, 460, "二七商圈 焕新季", font(F_BOLD, 58), (255, 255, 255))
    d.text((700, 580), "ZHENGZHOU ERQI · 2026", font=font(F_ARIALBD, 44), fill=(60, 80, 120))
    img.save(os.path.join(OUT, "billboard_yinji.png"))

    # red/white promo for east facade
    W, H = 1600, 600
    img = hgrad(W, H, (215, 25, 35), (120, 10, 20))
    d = ImageDraw.Draw(img)
    text_center(d, 430, 200, "二七广场", font(F_BOLD, 150), (255, 255, 255), 5, (90, 0, 10))
    text_center(d, 430, 380, "城市会客厅", font(F_BOLD, 86), (255, 225, 120))
    d.ellipse((980, 90, 1420, 530), fill=(255, 210, 70))
    text_center(d, 1200, 250, "2026", font(F_ARIALBD, 150), (180, 20, 30))
    text_center(d, 1200, 410, "郑州 · 二七", font(F_BOLD, 64), (120, 10, 20))
    img.save(os.path.join(OUT, "billboard_erqi.png"))

    # blue tech screen for 商城大厦 side
    W, H = 1280, 640
    img = vgrad(W, H, (4, 24, 82), (10, 90, 180))
    d = ImageDraw.Draw(img)
    for i in range(40):
        x = random.randint(0, W); y = random.randint(0, H)
        d.line((x, y, x + random.randint(-80, 80), y + random.randint(-40, 40)), fill=(80, 200, 255), width=2)
    text_center(d, W // 2, 190, "商城大厦", font(F_BOLD, 170), (255, 255, 255), 4, (0, 40, 120))
    text_center(d, W // 2, 380, "CITY MALL · 品质生活", font(F_BOLD, 68), (150, 230, 255))
    text_center(d, W // 2, 500, "1F 黄金珠宝  2F 女装  3F 男装  4F 苏宁易购", font(F_REG, 46), (235, 245, 255))
    img.save(os.path.join(OUT, "billboard_shangcheng.png"))


# ---------------------------------------------------------------- shop signs
SHOP_SIGNS = [
    ("老蔡记", "蒸饺 · 馄饨", (150, 20, 20), (255, 230, 140)),
    ("合记烩面", "中华老字号", (30, 80, 50), (255, 245, 220)),
    ("蜜雪冰城", "冰淇淋与茶", (210, 20, 30), (255, 255, 255)),
    ("瑞幸咖啡", "luckin coffee", (20, 30, 80), (255, 255, 255)),
    ("周大生", "珠宝首饰", (120, 10, 20), (255, 225, 150)),
    ("老凤祥", "黄金珠宝", (170, 20, 20), (255, 235, 170)),
    ("以纯", "YISHION", (15, 25, 35), (255, 255, 255)),
    ("森马", "SEMIR", (20, 90, 60), (255, 255, 255)),
    ("回力", "经典国潮", (200, 30, 30), (255, 255, 255)),
    ("德化文创", "郑州礼物", (40, 45, 70), (255, 215, 130)),
    ("河南特产", "胡辣汤 · 烩面", (170, 40, 20), (255, 240, 200)),
    ("方中山", "胡辣汤", (30, 30, 30), (255, 215, 60)),
    ("名创优品", "MINISO", (220, 30, 40), (255, 255, 255)),
    ("华为", "HUAWEI", (15, 25, 35), (255, 255, 255)),
    ("小米之家", "Xiaomi", (255, 100, 20), (255, 255, 255)),
    ("肯德基", "KFC", (160, 20, 20), (255, 255, 255)),
    ("星巴克", "STARBUCKS", (10, 70, 45), (255, 255, 255)),
    ("李宁", "中国李宁", (180, 20, 20), (255, 230, 120)),
    ("安踏", "ANTA", (20, 30, 40), (255, 255, 255)),
    ("海澜之家", "HLA", (20, 60, 130), (255, 255, 255)),
    ("中国黄金", "CHINA GOLD", (190, 20, 25), (255, 225, 120)),
    ("德克士", "DICOS", (200, 30, 30), (255, 255, 255)),
    ("茶百道", "鲜果·中国茶", (30, 50, 90), (255, 255, 255)),
    ("良品铺子", "高端零食", (180, 30, 30), (255, 240, 200)),
    ("好想你", "红枣健康食品", (150, 20, 20), (255, 230, 150)),
    ("百年德化", "1905", (60, 40, 25), (255, 215, 120)),
    ("二七礼物", "城市文创", (40, 60, 100), (255, 230, 160)),
    ("郑州烩面", "老字号", (30, 85, 55), (255, 240, 210)),
    ("阿五黄河大鲤鱼", "豫菜", (120, 20, 20), (255, 225, 140)),
    ("巴奴毛肚火锅", "BANU", (25, 25, 25), (255, 200, 80)),
]


def make_shop_signs():
    for i, (name, sub, bg, fg) in enumerate(SHOP_SIGNS):
        W, H = 768, 160
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        # subtle panel gradient / border
        d.rectangle((0, 0, W - 1, H - 1), outline=tuple(min(255, c + 40) for c in bg), width=6)
        if i % 3 == 0:
            d.rectangle((0, 0, 12, H), fill=fg)
        fsize = 104 if len(name) <= 4 else 82
        f = font(F_BOLD, fsize)
        tw = d.textlength(name, font=f)
        sx = 34
        d.text((sx, H // 2 - 8), name, font=f, fill=fg, anchor="lm")
        if sub:
            fs = font(F_ARIALBD if sub.isascii() else F_BOLD, 34)
            d.text((sx + tw + 26, H // 2 + 10), sub, font=fs, fill=fg, anchor="lm")
        img.save(os.path.join(OUT, f"shop_{i:02d}.png"))


VSIGNS = [
    ("金", "楼", "黄金珠宝", (150, 15, 20), (255, 225, 140)),
    ("德", "化", "步行街", (50, 35, 20), (255, 215, 120)),
    ("美", "食", "城", (170, 30, 20), (255, 240, 200)),
    ("手", "机", "数码", (20, 50, 130), (255, 255, 255)),
    ("眼", "镜", "城", (15, 90, 80), (255, 255, 255)),
    ("宾", "馆", "住宿", (110, 20, 80), (255, 230, 160)),
    ("影", "城", "6F", (25, 25, 35), (255, 200, 60)),
    ("电", "玩", "城", (80, 20, 140), (120, 240, 255)),
    ("奶", "茶", "饮品", (220, 50, 90), (255, 255, 255)),
    ("火", "锅", "烤肉", (160, 20, 15), (255, 225, 90)),
    ("潮", "牌", "服饰", (25, 25, 25), (255, 255, 255)),
    ("珠", "宝", "钟表", (170, 120, 30), (255, 250, 230)),
    ("网", "咖", "电竞", (10, 40, 100), (90, 220, 255)),
    ("超", "市", "便利", (20, 120, 70), (255, 255, 255)),
]


def make_vsigns():
    for i, (c1, c2, sub, bg, fg) in enumerate(VSIGNS):
        W, H = 192, 768
        img = vgrad(W, H, tuple(max(0, c - 20) for c in bg), bg)
        d = ImageDraw.Draw(img)
        d.rectangle((4, 4, W - 5, H - 5), outline=fg, width=5)
        d.text((W // 2, 170), c1, font=font(F_BOLD, 140), fill=fg, anchor="mm")
        d.text((W // 2, 350), c2, font=font(F_BOLD, 140), fill=fg, anchor="mm")
        d.line((40, 460, W - 40, 460), fill=fg, width=4)
        f = font(F_BOLD, 54)
        for k, ch in enumerate(sub):
            d.text((W // 2, 525 + k * 62), ch, font=f, fill=fg, anchor="mm")
        img.save(os.path.join(OUT, f"vsign_{i:02d}.png"))


# ---------------------------------------------------------------- metro signs
def make_metro():
    for ex in ["A", "B", "D", "H", "K", "L"]:
        W, H = 1024, 320
        img = Image.new("RGB", (W, H), (14, 18, 24))
        d = ImageDraw.Draw(img)
        # metro roundel
        d.ellipse((28, 70, 208, 250), fill=(0, 170, 90))
        d.arc((52, 94, 184, 226), 200, 340, fill=(255, 255, 255), width=20)
        d.arc((52, 94, 184, 226), 20, 160, fill=(255, 255, 255), width=20)
        d.line((118, 108, 118, 214), fill=(255, 255, 255), width=16)
        text_center(d, 380, 108, "郑州地铁", font(F_BOLD, 96), (255, 255, 255))
        text_center(d, 380, 210, "ZHENGZHOU METRO", font(F_ARIALBD, 46), (200, 210, 220))
        # exit badge
        d.rounded_rectangle((720, 56, 984, 264), radius=26, fill=(240, 190, 30))
        text_center(d, 852, 160, ex, font(F_ARIALBD, 150), (20, 20, 20))
        d.rectangle((0, 0, W - 1, 8), fill=(0, 170, 90))
        img.save(os.path.join(OUT, f"metro_{ex}.png"))
    # station name strip
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (12, 16, 22))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 16, H), fill=(0, 170, 90))
    d.text((60, 72), "二七广场站", font=font(F_BOLD, 118), fill=(255, 255, 255), anchor="lm")
    d.text((64, 188), "ERQI GUANGCHANG", font=font(F_ARIALBD, 56), fill=(160, 210, 190), anchor="lm")
    d.text((720, 72), "1号线", font=font(F_BOLD, 56), fill=(220, 60, 60), anchor="lm")
    d.text((720, 150), "3号线", font=font(F_BOLD, 56), fill=(240, 170, 40), anchor="lm")
    img.save(os.path.join(OUT, "metro_station.png"))


def make_paifang():
    # plaque
    W, H = 1024, 384
    img = vgrad(W, H, (12, 30, 70), (20, 50, 110))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, W - 15, H - 15), outline=(210, 170, 70), width=12)
    d.rectangle((40, 40, W - 41, H - 41), outline=(210, 170, 70), width=4)
    text_center(d, W // 2, 190, "德 化 街", font(F_KAI, 220), (245, 205, 90), 6, (60, 30, 5))
    img.save(os.path.join(OUT, "paifang_plaque.png"))
    # vertical couplets
    for idx, txt in enumerate(["百 年 德 化 风 华 正 茂", "千 载 商 都 气 象 日 新"]):
        W, H = 192, 1024
        img = Image.new("RGB", (W, H), (60, 16, 18))
        d = ImageDraw.Draw(img)
        d.rectangle((8, 8, W - 9, H - 9), outline=(210, 170, 70), width=6)
        f = font(F_KAI, 92)
        chars = txt.split(" ")
        for k, ch in enumerate(chars):
            d.text((W // 2, 80 + k * 110), ch, font=f, fill=(245, 205, 100), anchor="mm")
        img.save(os.path.join(OUT, f"couplet_{idx}.png"))
    # entrance poster
    W, H = 1024, 512
    img = vgrad(W, H, (40, 14, 20), (90, 30, 30))
    d = ImageDraw.Draw(img)
    text_center(d, W // 2, 160, "德化步行街", font(F_BOLD, 170), (255, 220, 140), 5, (40, 10, 10))
    text_center(d, W // 2, 330, "百年德化 · 1905", font(F_BOLD, 82), (255, 255, 255))
    text_center(d, W // 2, 440, "国家级旅游休闲街区 · 郑州", font(F_REG, 50), (255, 210, 190))
    img.save(os.path.join(OUT, "poster_dehua.png"))


def make_road_signs():
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (16, 72, 160))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, W - 11, H - 11), radius=24, outline=(255, 255, 255), width=10)
    d.line((512, 40, 512, 470), fill=(255, 255, 255), width=6)
    items = [("↑", "二七路", "Erqi Rd"), ("↗", "人民路", "Renmin Rd"), ("←", "正兴街", "Zhengxing St"),
             ("→", "西大街", "Xidajie"), ("↓", "德化街", "Dehua St")]
    pos = [(150, 140), (150, 360), (770, 140), (770, 360)]
    for (arrow, cn, en), (x, y) in zip(items[:4], pos):
        d.text((x - 100, y - 46), arrow, font=font(F_BOLD, 110), fill=(255, 255, 255), anchor="mm")
        d.text((x + 20, y - 42), cn, font=font(F_BOLD, 84), fill=(255, 255, 255), anchor="mm")
        d.text((x + 20, y + 42), en, font=font(F_ARIALBD, 40), fill=(220, 235, 255), anchor="mm")
    img.save(os.path.join(OUT, "road_sign_blue.png"))


def make_flag():
    W, H = 1200, 800
    img = Image.new("RGB", (W, H), (222, 28, 34))
    d = ImageDraw.Draw(img)
    # big star at (150,150), size 120; 4 small stars oriented to big star
    def star(cx, cy, R, ang=0, col=(255, 222, 0)):
        pts = []
        for k in range(10):
            r = R if k % 2 == 0 else R * 0.382
            a = math.radians(ang + k * 36 - 90)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=col)
    star(160, 160, 120, 0)
    for (cx, cy, ang) in [(320, 60, 23), (380, 140, 46), (380, 250, 0), (320, 330, -23)]:
        star(cx, cy, 40, ang)
    img.save(os.path.join(OUT, "flag_china.png"))

    # banner
    W, H = 1400, 220
    img = Image.new("RGB", (W, H), (190, 18, 22))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, W - 9, H - 9), outline=(255, 210, 90), width=6)
    text_center(d, W // 2, H // 2, "我和国旗合个影 · 二七纪念馆欢迎您", font(F_BOLD, 92), (255, 236, 170))
    img.save(os.path.join(OUT, "banner_red.png"))


def make_shop_window():
    # warm glowing shop interior, muted colours, abstract shelves and products
    W, H = 768, 512
    img = vgrad(W, H, (214, 178, 132), (150, 108, 72))
    d = ImageDraw.Draw(img)
    for row in range(3):
        y = 70 + row * 135
        d.rectangle((0, y + 92, W, y + 106), fill=(72, 50, 34))
        x = 18
        while x < W - 30:
            w = random.randint(26, 58); h = random.randint(34, 74)
            col = random.choice([(120, 52, 42), (52, 66, 86), (196, 180, 152), (64, 88, 66), (160, 126, 70), (92, 72, 96), (170, 140, 110), (40, 40, 46)])
            d.rectangle((x, y + 92 - h, x + w, y + 92), fill=col)
            # highlight
            d.rectangle((x + 3, y + 92 - h + 3, x + 9, y + 92 - h + h // 2), fill=tuple(min(255, c + 35) for c in col))
            x += w + random.randint(10, 26)
    # mullions
    for x in range(0, W, 128):
        d.rectangle((x, 0, x + 9, H), fill=(24, 22, 20))
    d.rectangle((0, 0, W, 10), fill=(24, 22, 20)); d.rectangle((0, H - 12, W, H), fill=(24, 22, 20))
    # darken top & bottom for depth
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    img.save(os.path.join(OUT, "shop_window.png"))


def make_poster_extra():
    # construction hoarding texture
    W, H = 1024, 512
    img = vgrad(W, H, (20, 90, 150), (10, 50, 100))
    d = ImageDraw.Draw(img)
    text_center(d, W // 2, 150, "二七广场站 I 出入口", font(F_BOLD, 92), (255, 255, 255))
    text_center(d, W // 2, 280, "施工改造中 · 请由邻近出入口通行", font(F_BOLD, 58), (255, 220, 100))
    text_center(d, W // 2, 400, "郑州地铁 · 温馨提示", font(F_REG, 48), (210, 230, 255))
    img.save(os.path.join(OUT, "hoarding_metro.png"))


def make_extra_signs():
    # rooftop sign for Asia Joy City
    W, H = 2048, 384
    img = vgrad(W, H, (8, 14, 36), (18, 28, 66))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, W - 9, H - 9), outline=(255, 90, 130), width=6)
    text_center(d, W // 2, H // 2 - 6, "亚细亚 · 卓悦城", font(F_BOLD, 220), (255, 255, 255), 4, (200, 30, 80))
    d.ellipse((80, 110, 250, 280), fill=(255, 70, 120))
    d.ellipse((W - 250, 110, W - 80, 280), fill=(255, 200, 70))
    img.save(os.path.join(OUT, "sign_asia_roof.png"))

    # hotel rooftop sign
    W, H = 1536, 384
    img = Image.new("RGB", (W, H), (78, 14, 14))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, W - 9, H - 9), outline=(230, 190, 90), width=6)
    text_center(d, W // 2, 160, "郑州大酒店", font(F_BOLD, 200), (255, 220, 130), 5, (40, 5, 5))
    text_center(d, W // 2, 318, "ZHENGZHOU HOTEL · 二七广场", font(F_BOLD, 48), (255, 235, 200))
    img.save(os.path.join(OUT, "sign_hotel.png"))

    # vertical sign for Friendship Building
    W, H = 256, 1024
    img = vgrad(W, H, (10, 40, 100), (20, 70, 150))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, W - 9, H - 9), outline=(255, 255, 255), width=6)
    for k, ch in enumerate("友谊大厦"):
        d.text((W // 2, 160 + k * 210), ch, font=font(F_BOLD, 170), fill=(255, 255, 255), anchor="mm")
    img.save(os.path.join(OUT, "sign_youyi.png"))

    # sunken garden totem
    W, H = 768, 384
    img = vgrad(W, H, (22, 26, 32), (40, 46, 56))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, W - 11, H - 11), outline=(220, 180, 90), width=5)
    text_center(d, W // 2, 120, "二七广场", font(F_BOLD, 120), (255, 225, 150))
    text_center(d, W // 2, 240, "下沉花园 · 城市客厅", font(F_BOLD, 58), (255, 255, 255))
    text_center(d, W // 2, 320, "SUNKEN GARDEN", font(F_ARIALBD, 38), (170, 190, 210))
    img.save(os.path.join(OUT, "sign_sunken.png"))

    # Erqi Square name stone
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (70, 68, 64))
    d = ImageDraw.Draw(img)
    for i in range(30):
        x = random.randint(0, W); y = random.randint(0, H)
        d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=(random.randint(80, 120), random.randint(80, 115), random.randint(75, 105)))
    img = img.filter(ImageFilter.GaussianBlur(8)); d = ImageDraw.Draw(img)
    text_center(d, W // 2, 180, "二七广场", font(F_BOLD, 190), (240, 215, 150), 4, (50, 40, 25))
    text_center(d, W // 2, 320, "ERQI SQUARE · ZHENGZHOU", font(F_ARIALBD, 44), (230, 220, 200))
    img.save(os.path.join(OUT, "sign_erqi_plaza.png"))

    # museum gate plaque
    W, H = 1024, 320
    img = vgrad(W, H, (50, 12, 12), (84, 20, 16))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, W - 9, H - 9), outline=(214, 172, 82), width=8)
    text_center(d, W // 2, H // 2, "二七纪念馆", font(F_KAI, 190), (248, 212, 118), 5, (30, 8, 4))
    img.save(os.path.join(OUT, "plaque_museum.png"))


if __name__ == "__main__":
    make_clock(); make_led_asia(); make_led_suning(); make_billboards()
    make_shop_signs(); make_vsigns(); make_metro(); make_paifang()
    make_road_signs(); make_flag(); make_shop_window(); make_poster_extra(); make_extra_signs()
    print("textures written:", len(os.listdir(OUT)))
