"""Draw an annotated site plan of the reconstructed district with cameras and walk routes."""
import json, os, math
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "final", "site_plan.png")
F_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
F_REG = "C:/Windows/Fonts/msyh.ttc"

W, H = 1600, 1400
XMIN, XMAX = -360.0, 360.0
YMIN, YMAX = -350.0, 330.0
S = min((W - 60) / (XMAX - XMIN), (H - 150) / (YMAX - YMIN))
OX = (W - (XMAX - XMIN) * S) / 2
OY = 110


def px(x, y):
    return (OX + (x - XMIN) * S, OY + (YMAX - y) * S)


def draw_poly(d, pts, fill=None, outline=None, width=1):
    d.polygon([px(*p) for p in pts], fill=fill, outline=outline, width=width)


def draw_line(d, pts, fill, width=1):
    d.line([px(*p) for p in pts], fill=fill, width=width, joint="curve")


osm = json.load(open(os.path.join(ROOT, "data", "osm.json"), encoding="utf-8"))
img = Image.new("RGB", (W, H), (10, 14, 22))
d = ImageDraw.Draw(img, "RGBA")

# subtle grid
for gx in range(-400, 401, 100):
    draw_line(d, [(gx, YMIN), (gx, YMAX)], (255, 255, 255, 12), 1)
for gy in range(-400, 401, 100):
    draw_line(d, [(XMIN, gy), (XMAX, gy)], (255, 255, 255, 12), 1)

# buildings
for b in osm["buildings"]:
    pts = b["pts"]
    cx, cy = b["cx"], b["cy"]
    if abs(cx) > 380 or abs(cy) > 360:
        continue
    dist = math.hypot(cx, cy)
    if dist < 230:
        col = (36, 52, 78, 235)
    else:
        col = (24, 34, 52, 220)
    draw_poly(d, pts, fill=col, outline=(90, 120, 160, 110), width=1)

# roads
for r in osm["roads"]:
    if r["tunnel"]:
        continue
    cls = r["class"]
    w = {"primary": 7, "secondary": 6, "tertiary": 4, "unclassified": 3, "service": 2, "pedestrian": 4}.get(cls, 3)
    name = r["name"]
    if name == "德化街":
        continue
    col = (120, 132, 150, 210) if cls != "pedestrian" else (140, 150, 165, 170)
    draw_line(d, r["pts"], col, w)

# plaza polygon
PLAZA = [(16, 46), (44, 26), (50, -34), (47, -95), (24, -95), (24, -90), (-8, -88), (-58, -84), (-152, -76), (-154, -8), (-60, 16), (-18, 40)]
draw_poly(d, PLAZA, fill=(70, 110, 150, 95), outline=(130, 190, 240, 220), width=3)

# west lawn
lawn = [(-137, -16), (-71, -16), (-71, -64), (-137, -64)]
draw_poly(d, lawn, fill=(40, 110, 70, 130), outline=(90, 190, 120, 200), width=2)

# sunken court
draw_poly(d, [(-36, -34), (-14, -34), (-14, -58), (-36, -58)], fill=(40, 170, 210, 120), outline=(120, 230, 255, 230), width=3)

# Dehua street highlighted
dehua = [(24, -95), (24.5, -130), (25.5, -200), (26, -300), (25, -380), (23, -475), (20, -579), (19, -640), (16, -880)]
draw_line(d, dehua, (255, 190, 80, 235), 9)
draw_line(d, dehua, (255, 235, 180, 255), 3)
# main road names / arrows
def label(x, y, txt, size=22, color=(235, 240, 248), anchor="mm", font=F_BOLD):
    f = ImageFont.truetype(font, size)
    p = px(x, y)
    d.text((p[0] + 1, p[1] + 1), txt, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    d.text(p, txt, font=f, fill=color, anchor=anchor)

label(30, 250, "二七路", 24, (245, 220, 170))
label(280, 250, "人民路", 24, (245, 220, 170))
label(330, -82, "西大街", 24, (245, 220, 170))
label(-255, -104, "正兴街", 24, (245, 220, 170))
label(58, -300, "德化街", 26, (255, 205, 110))
label(175, -170, "延陵街", 20, (190, 200, 215), font=F_REG)
label(-110, -40, "西辅广场 / 草坪", 20, (170, 235, 190), font=F_REG)
label(-23, -64.0, "下沉花园", 18, (170, 235, 255), font=F_REG)
label(98, -88, "亚细亚·卓悦城", 22, (255, 180, 200))
label(128, 34, "商城大厦", 22, (170, 220, 255))
label(-72, 128, "西侧商业体", 22, (200, 210, 230), font=F_REG)
label(100, 150, "酒店塔楼", 21, (230, 215, 190), font=F_REG)

# tower marker
tx, ty = px(0, 0)
d.ellipse((tx - 22, ty - 22, tx + 22, ty + 22), fill=(200, 30, 40, 255), outline=(255, 230, 180, 255), width=4)
d.polygon([(tx, ty - 13), (tx + 4, ty - 4), (tx + 13, ty - 4), (tx + 6, ty + 2), (tx + 9, ty + 12), (tx, ty + 6), (tx - 9, ty + 12), (tx - 6, ty + 2), (tx - 13, ty - 4), (tx - 4, ty - 4)], fill=(255, 225, 120, 255))
label(0, 26, "二七纪念塔 63m", 23, (255, 235, 170))

# camera markers
cams = [
    ("1", (4.2, -96.2), (70, -140)), ("2", (24.4, -171), (-100, -190)), ("3", (40.8, 162), (95, 190)),
    ("4", (162, 119), (95, 60)), ("5", (238, -66.8), (10, 35)), ("6", (-228, -88.3), (5, 45)),
    ("7", (30, -242), (80, 45)), ("8", (-2, -66), (-95, -10)), ("9", (-11.5, -39), (-100, 35)),
    ("10", (12, -72), (-50, 45)), ("11", (-40, -58.5), (-95, 40)), ("12", (-82, 30), (-60, 55)),
]
for num, (x, y), (dx, dy) in cams:
    p = px(x, y)
    q = (p[0] + dx, p[1] + dy)
    d.line((p[0], p[1], q[0], q[1]), fill=(255, 215, 80, 200), width=2)
    d.ellipse((p[0] - 12, p[1] - 12, p[0] + 12, p[1] + 12), fill=(255, 205, 60, 255), outline=(30, 20, 0, 255), width=2)
    f = ImageFont.truetype(F_BOLD, 17)
    d.text((p[0], p[1] + 1), num, font=f, fill=(20, 15, 0, 255), anchor="mm")

# walkthrough routes
def route(points, col=(255, 120, 180, 235)):
    for i in range(len(points) - 1):
        a = px(*points[i]); b = px(*points[i + 1])
        # dashed
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 12))
        for k in range(n):
            if k % 2 == 0:
                t0 = k / n; t1 = (k + 1) / n
                d.line((a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1), fill=col, width=5)

route([(3.2, -105), (4.4, -82.5)])
route([(24.5, -190), (24.3, -146)])
route([(28, -150), (31, -185), (34, -225)])
label(12, -112, "镜头A", 18, (255, 160, 200))
label(12, -168, "镜头B", 18, (255, 160, 200))
label(46, -195, "镜头C", 18, (255, 160, 200))

# north arrow & scale bar
nx, ny = W - 70, 55
d.polygon([(nx, ny - 28), (nx - 12, ny + 10), (nx, ny + 2), (nx + 12, ny + 10)], fill=(235, 240, 250, 255))
label(0, 0, "", 10)
f = ImageFont.truetype(F_BOLD, 20); d.text((nx - 7, ny + 18), "N", font=f, fill=(235, 240, 250, 255))
sbx, sby = 40, H - 32
d.line((sbx, sby, sbx + 100 * S, sby), fill=(235, 240, 250, 255), width=4)
d.line((sbx, sby - 7, sbx, sby + 7), fill=(235, 240, 250, 255), width=3)
d.line((sbx + 100 * S, sby - 7, sbx + 100 * S, sby + 7), fill=(235, 240, 250, 255), width=3)
d.text((sbx + 100 * S + 12, sby - 12), "100 m", font=ImageFont.truetype(F_REG, 20), fill=(235, 240, 250, 255))

# titles
ft = ImageFont.truetype(F_BOLD, 36)
d.text((40, 26), "郑州二七广场 2026 街区重建 · 机位与空间结构图", font=ft, fill=(245, 248, 255, 255))
fs = ImageFont.truetype(F_REG, 20)
d.text((42, 74), "底图数据 © OpenStreetMap contributors  ·  黄色圆点为 12 个渲染机位  ·  粉色虚线为 10 秒漫游镜头路径", font=fs, fill=(170, 185, 205, 255))

# legend
lx, ly = 40, H - 110
for i, (txt, col) in enumerate([("二七塔", (200, 30, 40)), ("广场/铺装", (70, 110, 150)), ("德化步行街", (255, 190, 80)), ("下沉花园", (40, 170, 210)), ("草坪", (40, 110, 70))]):
    d.rectangle((lx + i * 190, ly, lx + i * 190 + 22, ly + 22), fill=(*col, 255), outline=(255, 255, 255, 120))
    d.text((lx + i * 190 + 30, ly), txt, font=ImageFont.truetype(F_REG, 20), fill=(225, 232, 242, 255))

img.save(OUT)
print("saved", OUT)
