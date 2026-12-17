"""City buildings: OSM-driven generic urban fabric, hero commercial buildings, signage, Dehua archway, metro entrances."""
import bpy, math, random, os, json
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import materials as M
from tower import new_mesh, add_box, rect_hip_roof, tube_mesh_data, bezier
from city_ground import load_osm, point_in_poly, PLAZA, ribbon_data, GZ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDINGS = []  # info dicts for props placement

HERO_IDS = {"730973929", "730974026", "730973965", "730916964"}
HEIGHT_OVERRIDE = {
    "731132792": 56.0, "730973876": 56.0, "730973875": 22.0, "730973890": 25.5,
    "730973923": 55.0, "730974031": 58.0, "731132791": 62.0, "730974008": 46.0,
    "730916963": 30.0, "730974005": 38.0, "730974006": 38.0, "730973927": 25.0,
    "730973928": 27.0, "730973925": 24.0, "730973915": 22.0, "730973886": 20.0,
    "730973887": 18.0, "730973888": 22.0, "730973889": 26.0, "731132787": 26.0,
    "730973882": 26.0, "731132786": 18.0, "730974007": 28.0, "730916962": 34.0,
    "730916977": 24.0, "730974056": 30.0, "730974034": 26.0, "730974035": 26.0,
    "730974036": 26.0, "730974041": 24.0, "730974033": 24.0, "730974032": 24.0,
    "730973958": 34.0, "730973957": 24.0, "730973956": 24.0, "730973951": 26.0,
    "730916976": 16.0, "730974027": 24.0, "730974028": 24.0, "730974029": 24.0,
    "730974030": 24.0, "730973926": 22.0, "730973924": 20.0, "730973914": 22.0,
    "730973916": 24.0, "730973881": 18.0, "730973880": 16.0, "730973879": 16.0,
    "730974043": 24.0, "730974030": 24.0, "731132794": 58.0, "731132790": 34.0,
    "730973884": 24.0, "730973885": 22.0, "730973883": 22.0,
}
STYLE_OVERRIDE = {
    "731132792": "glass_dark", "730973876": "stone_beige", "730973875": "dehua_cream", "730973890": "dehua_dark",
    "730973923": "glass_teal", "730974031": "glass_blue", "731132791": "panel_gray", "730974008": "glass_dark",
    "730916963": "stone_warm", "730974005": "panel_white", "730974006": "panel_white", "731132794": "glass_blue",
}

ERQI_LINE = [(36, 52), (40, 200), (42, 400), (40, 620)]
RENMIN_LINE = [(31, 42), (155, 112), (314, 261), (412, 342), (565, 486), (700, 600)]
XIDAJIE_LINE = [(57, 25), (164, -54), (439, -103), (642, -133), (900, -215)]
ZHENGXING_LINE = [(-55, -75), (-190, -80), (-430, -95), (-600, -185)]
DEHUA_LINE = [(24, -95), (24.5, -130), (25.5, -200), (26, -300), (25, -380), (23, -475), (20, -579), (19, -640), (16, -880)]

SHOP_COUNT = 30
VSIGN_COUNT = 14


# ------------------------------------------------------------------ geometry helpers
def signed_area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2.0


def ccw(pts):
    return list(pts) if signed_area(pts) > 0 else list(reversed(pts))


def nearest_on_polyline(px, py, line):
    best = (1e18, 0, 0)
    for i in range(len(line) - 1):
        ax, ay = line[i]; bx, by = line[i + 1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        qx, qy = ax + dx * t, ay + dy * t
        d = math.hypot(px - qx, py - qy)
        if d < best[0]:
            best = (d, qx, qy)
    return best


def street_target(cx, cy):
    """Return (kind, tx, ty, threshold) if the building fronts one of the modelled streets."""
    d, qx, qy = nearest_on_polyline(cx, cy, DEHUA_LINE)
    if d < 21 and -900 < cy < -88:
        return ("dehua", qx, qy, 22)
    d0 = math.hypot(cx, cy)
    if d0 > 470:
        return None
    for kind, line, thr in [("erqi", ERQI_LINE, 27), ("renmin", RENMIN_LINE, 27), ("xidajie", XIDAJIE_LINE, 27), ("zhengxing", ZHENGXING_LINE, 27)]:
        d, qx, qy = nearest_on_polyline(cx, cy, line)
        if d < thr:
            return (kind, qx, qy, thr)
    return None


def add_quad(verts, faces, fuv, corners, uvs=None):
    b = len(verts); verts.extend(corners)
    faces.append((b, b + 1, b + 2, b + 3))
    fuv.append(uvs or [(0, 0), (1, 0), (1, 1), (0, 1)])


# ------------------------------------------------------------------ generic building
def build_building_mesh(coll, name, pts, h, style, seed, d=0.0, detailed=True, parapet=0.65, clutter=True, store=True):
    pts = ccw(pts)
    n = len(pts)
    z0 = 0.10
    zm = 4.6 if (store and h > 7.0) else z0
    zt = h + (parapet if d < 330 else 0.0)
    mats = [M.mat_facade(style, seed), M.mat_storefront(seed), M.mat_roof()]
    verts, faces, fmat, fuv = [], [], [], []
    u = (seed % 11) * 0.83
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 0.05:
            continue
        # bottom ring index 0, mid 1, top 2
        ia = len(verts)
        verts += [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], zm), (a[0], a[1], zm),
                  (b[0], b[1], zt), (a[0], a[1], zt)]
        # storefront quad
        if zm > z0 + 0.1:
            faces.append((ia, ia + 1, ia + 2, ia + 3)); fmat.append(1)
            fuv.append([(u, 0), (u + L, 0), (u + L, zm - z0), (u, zm - z0)])
        # upper quad
        faces.append((ia + 3, ia + 2, ia + 4, ia + 5)); fmat.append(0)
        fuv.append([(u, 0), (u + L, 0), (u + L, zt - zm), (u, zt - zm)])
        u += L
    # roof (triangulated)
    try:
        tris = tessellate_polygon([[Vector((x, y, h)) for x, y in pts]])
        b = len(verts)
        verts += [(x, y, h) for x, y in pts]
        for t in tris:
            faces.append((b + t[0], b + t[1], b + t[2])); fmat.append(2); fuv.append([(0, 0), (1, 0), (1, 1)])
    except Exception as e:
        print("roof tess fail", name, e)
    # rooftop clutter
    if clutter and d < 300:
        rnd = random.Random(seed * 131 + 7)
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        cnt = rnd.randint(1, 4)
        for k in range(cnt):
            for _try in range(8):
                bx = rnd.uniform(x0 + 2, x1 - 2); by = rnd.uniform(y0 + 2, y1 - 2)
                if point_in_poly(bx, by, pts):
                    sx = rnd.uniform(1.8, 4.5); sy = rnd.uniform(1.8, 4.5)
                    hh = rnd.uniform(1.0, 3.2)
                    add_box(verts, faces, bx, by, h, h + hh, sx, sy, 2, fmat, 2)
                    break
    return new_mesh(name, verts, faces, mats, coll, face_mats=fmat, face_uvs=fuv, recalc=False)


# ------------------------------------------------------------------ sign helpers
def make_sign(name, cx, cy, zc, w, h, tex, strength, normal, tangent, coll, out=0.26, back=True):
    nx, ny = normal
    tx, ty = tangent
    px, py = cx + nx * out, cy + ny * out
    lx, ly = px - tx * w / 2, py - ty * w / 2
    rx, ry = px + tx * w / 2, py + ty * w / 2
    verts = [(lx, ly, zc - h / 2), (rx, ry, zc - h / 2), (rx, ry, zc + h / 2), (lx, ly, zc + h / 2)]
    mat = M.mat_tex_emit(f"M_Sign_{tex}_{strength}", tex, strength)
    ob = new_mesh(name, verts, [(0, 1, 2, 3)], [mat], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    if back:
        # dark backing box
        bv, bf = [], []
        add_box(bv, bf, cx + nx * (out - 0.10), cy + ny * (out - 0.10), zc - h / 2 - 0.06, zc + h / 2 + 0.06, w + 0.16, 0.18, 0, None)
        # note: backing is axis aligned; for rotated facades it may poke out slightly, acceptable at 0.18m
    return ob


def make_vsign(name, px, py, zc, w, h, tex, strength, normal, tangent, coll, off=0.55):
    nx, ny = normal; tx, ty = tangent
    cx, cy = px + nx * off, py + ny * off
    mat = M.mat_tex_emit(f"M_VSign_{tex}_{strength}", tex, strength)
    verts, faces, uvs = [], [], []
    # face toward +tangent (viewer on +tangent side: left = +normal, right = -normal)
    lx, ly = cx + nx * w / 2, cy + ny * w / 2
    rx, ry = cx - nx * w / 2, cy - ny * w / 2
    add_quad(verts, faces, uvs, [(lx, ly, zc - h / 2), (rx, ry, zc - h / 2), (rx, ry, zc + h / 2), (lx, ly, zc + h / 2)])
    # face toward -tangent
    l2x, l2y = cx - nx * w / 2, cy - ny * w / 2
    r2x, r2y = cx + nx * w / 2, cy + ny * w / 2
    add_quad(verts, faces, uvs, [(l2x, l2y, zc - h / 2), (r2x, r2y, zc - h / 2), (r2x, r2y, zc + h / 2), (l2x, l2y, zc + h / 2)])
    return new_mesh(name, verts, faces, [mat], coll, face_uvs=uvs)


def decorate_building(coll, name, pts, cx, cy, h, d, rnd, kind, target, seed):
    pts = ccw(pts)
    n = len(pts)
    tx, ty = target
    best = None
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 3.0:
            continue
        nx, ny = dy / L, -dx / L
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if (tx - mx) * nx + (ty - my) * ny < 0.1:
            continue
        score = math.hypot(tx - mx, ty - my) - 0.12 * L
        if best is None or score < best[0]:
            best = (score, i, a, b, L, (nx, ny), (dx / L, dy / L), (mx, my))
    if best is None:
        return
    _, i, a, b, L, nrm, tan, mid = best
    # horizontal shop sign
    sw = min(L * 0.72, 9.6)
    zc = 5.35
    tex = f"shop_{rnd.randrange(SHOP_COUNT):02d}.png"
    make_sign(f"{name}_Sign", mid[0], mid[1], zc, sw, 1.32, tex, 2.4, nrm, tan, coll, out=0.30, back=True)
    # awning below sign
    if L > 4.5:
        av, af, auv = [], [], []
        ax, ay = mid[0] + nrm[0] * 1.15, mid[1] + nrm[1] * 1.15
        aw = min(L * 0.8, 10.5)
        wl = (mid[0] - tan[0] * aw / 2, mid[1] - tan[1] * aw / 2); wr = (mid[0] + tan[0] * aw / 2, mid[1] + tan[1] * aw / 2)
        add_quad(av, af, auv, [(wl[0] + nrm[0] * 0.05, wl[1] + nrm[1] * 0.05, 4.55), (wr[0] + nrm[0] * 0.05, wr[1] + nrm[1] * 0.05, 4.55),
                               (ax + tan[0] * aw / 2, ay + tan[1] * aw / 2, 4.05), (ax - tan[0] * aw / 2, ay - tan[1] * aw / 2, 4.05)])
        new_mesh(f"{name}_Awning", av, af, [M.mat_simple("M_Awning_Dark", (0.06, 0.065, 0.07), rough=0.55)], coll, face_uvs=auv)
    # vertical sign at one end
    if rnd.random() < 0.62 and L > 5.0:
        end = a if rnd.random() < 0.5 else b
        vtex = f"vsign_{rnd.randrange(VSIGN_COUNT):02d}.png"
        zc2 = min(h - 3.2, 9.8 + rnd.uniform(-1.2, 2.2))
        zc2 = max(zc2, 8.4)
        make_vsign(f"{name}_VSign", end[0], end[1], zc2, 1.0, 4.6, vtex, 2.6, nrm, tan, coll, off=0.62)
    # occasional roof LED board facing the street for mid-rise buildings
    if 12 < h < 40 and rnd.random() < 0.20 and L > 8 and d < 260:
        bw = min(L * 0.8, 16.0); bh = bw / 2.2
        tex2 = rnd.choice(["billboard_erqi.png", "led_suning.png", "billboard_shangcheng.png", "led_asia.png"])
        make_sign(f"{name}_RoofBoard", mid[0], mid[1], h + bh / 2 + 1.0, bw, bh, tex2, 3.0, nrm, tan, coll, out=0.6, back=True)
        # support posts
        pv, pf = [], []
        for k in (-0.35, 0.0, 0.35):
            add_box(pv, pf, mid[0] + tan[0] * bw * k + nrm[0] * 0.6, mid[1] + tan[1] * bw * k + nrm[1] * 0.6, h, h + bh + 1.2, 0.18, 0.18, 0, None)
        new_mesh(f"{name}_RoofBoardPosts", pv, pf, [M.mat_metal()], coll)


# ------------------------------------------------------------------ hero buildings
def find_edge(pts, target, prefer_normal=None):
    pts = ccw(pts); n = len(pts)
    best = None
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        if L < 2:
            continue
        nx, ny = dy / L, -dx / L
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        score = math.hypot(target[0] - mx, target[1] - my) - 0.2 * L
        if prefer_normal and (nx * prefer_normal[0] + ny * prefer_normal[1]) < 0.3:
            continue
        if (target[0] - mx) * nx + (target[1] - my) * ny < 0:
            continue
        if best is None or score < best[0]:
            best = (score, i, a, b, L, (nx, ny), (dx / L, dy / L), (mx, my))
    return best


def attach_screen(coll, name, edge, z0, z1, tex, strength, inset=2.0, out=0.32, frame=True):
    _, i, a, b, L, nrm, tan, mid = edge
    w = L - 2 * inset
    cx, cy = mid[0], mid[1]
    # frame
    if frame:
        fv, ff, fuv = [], [], []
        def q(off, ww, zz0, zz1):
            p = (cx + nrm[0] * off, cy + nrm[1] * off)
            add_quad(fv, ff, fuv, [(p[0] - tan[0] * ww / 2, p[1] - tan[1] * ww / 2, zz0), (p[0] + tan[0] * ww / 2, p[1] + tan[1] * ww / 2, zz0),
                                   (p[0] + tan[0] * ww / 2, p[1] + tan[1] * ww / 2, zz1), (p[0] - tan[0] * ww / 2, p[1] - tan[1] * ww / 2, zz1)])
        q(out - 0.16, w + 0.8, z0 - 0.4, z1 + 0.4)
        new_mesh(name + "_Frame", fv, ff, [M.mat_simple("M_ScreenFrame", (0.025, 0.028, 0.032), rough=0.4, metallic=0.6)], coll, face_uvs=fuv)
    make_sign(name, cx, cy, (z0 + z1) / 2, w, z1 - z0, tex, strength, nrm, tan, coll, out=out, back=False)


def build_hero_asia(coll, b):
    pts = ccw(b["pts"]); h = 31.0
    build_building_mesh(coll, "Hero_AsiaJoyCity", pts, h, "panel_white", 3, d=90, detailed=True, parapet=0.9, clutter=True)
    # aluminium horizontal bands on north, chamfer, west edges
    bv, bf, buv = [], [], []
    for i in (4, 5, 6):
        a = pts[i]; bb = pts[(i + 1) % 7]
        dx, dy = bb[0] - a[0], bb[1] - a[1]; L = math.hypot(dx, dy); tx, ty = dx / L, dy / L; nx, ny = ty, -tx
        for z in (6.2, 10.6, 15.0, 19.4, 23.8, 28.2, 31.0):
            p0 = (a[0] + nx * 0.14, a[1] + ny * 0.14); p1 = (bb[0] + nx * 0.14, bb[1] + ny * 0.14)
            add_quad(bv, bf, buv, [(p0[0], p0[1], z), (p1[0], p1[1], z), (p1[0], p1[1], z + 0.36), (p0[0], p0[1], z + 0.36)])
    new_mesh("Hero_Asia_Bands", bv, bf, [M.mat_simple("M_Alu_Band", (0.62, 0.64, 0.66), rough=0.3, metallic=0.8)], coll, face_uvs=buv)
    # screens
    e_north = find_edge(pts, (60, -20), prefer_normal=(0.2, 0.9))
    e_chamfer = find_edge(pts, (40, -30), prefer_normal=(-0.4, 0.8))
    e_west = find_edge(pts, (20, -60), prefer_normal=(-0.9, 0.1))
    if e_north:
        attach_screen(coll, "Hero_Asia_ScreenNorth", e_north, 8.4, 24.9, "led_asia.png", 5.2, inset=3.0, out=0.34)
    if e_chamfer:
        attach_screen(coll, "Hero_Asia_ScreenChamfer", e_chamfer, 11.6, 22.8, "led_asia_side.png", 4.8, inset=1.7, out=0.34)
    if e_west:
        attach_screen(coll, "Hero_Asia_ScreenWest", e_west, 11.0, 22.0, "led_asia_side.png", 4.6, inset=17.0, out=0.34)
    # roof sign on north edge
    if e_north:
        _, i, a, bb, L, nrm, tan, mid = e_north
        make_sign("Hero_Asia_RoofSign", mid[0], mid[1], 33.9, 25.0, 4.4, "sign_asia_roof.png", 2.0, nrm, tan, coll, out=0.8, back=False)
        pv, pf = [], []
        for k in (-0.42, -0.2, 0.0, 0.2, 0.42):
            add_box(pv, pf, mid[0] + tan[0] * 25 * k + nrm[0] * 0.6, mid[1] + tan[1] * 25 * k + nrm[1] * 0.6, 31.0, 36.2, 0.16, 0.16, 0, None)
        new_mesh("Hero_Asia_RoofSignPosts", pv, pf, [M.mat_metal()], coll)
    # ground canopy + warm entrance
    e = e_north
    if e:
        _, i, a, bb, L, nrm, tan, mid = e
        cv, cf, cuv = [], [], []
        p0 = (a[0] + nrm[0] * 0.1, a[1] + nrm[1] * 0.1); p1 = (bb[0] + nrm[0] * 0.1, bb[1] + nrm[1] * 0.1)
        q0 = (p0[0] + nrm[0] * 1.9, p0[1] + nrm[1] * 1.9); q1 = (p1[0] + nrm[0] * 1.9, p1[1] + nrm[1] * 1.9)
        add_quad(cv, cf, cuv, [(p0[0], p0[1], 4.35), (p1[0], p1[1], 4.35), (q1[0], q1[1], 4.18), (q0[0], q0[1], 4.18)])
        new_mesh("Hero_Asia_Canopy", cv, cf, [M.mat_simple("M_Canopy_Dark", (0.04, 0.045, 0.05), rough=0.35, metallic=0.6)], coll, face_uvs=cuv)
        lv, lf = [], []
        add_box(lv, lf, (q0[0] + q1[0]) / 2 - nrm[0] * 0.1, (q0[1] + q1[1]) / 2 - nrm[1] * 0.1, 4.14, 4.19, 0.12, 0.12, 0, None)
        new_mesh("Hero_Asia_CanopyLight", lv, lf, [M.mat_emit("M_CanopyLight", (1.0, 0.78, 0.5), 5.0)], coll)


def build_hero_shangcheng(coll, b):
    pts = ccw(b["pts"]); h = 52.0
    build_building_mesh(coll, "Hero_ShangchengBuilding", pts, h, "glass_blue", 5, d=110, detailed=True, parapet=1.0, clutter=True)
    e_sw = find_edge(pts, (50, 40), prefer_normal=(-0.5, -0.8))
    e_west = find_edge(pts, (60, 60), prefer_normal=(-0.8, 0.4))
    # horizontal white floor bands on visible facades
    bv, bf, buv = [], [], []
    for e in (e_sw, e_west):
        if not e:
            continue
        _, i, a, bb, L, nrm, tan, mid = e
        for z in [7.5 + k * 4.0 for k in range(12)]:
            p0 = (a[0] + nrm[0] * 0.14, a[1] + nrm[1] * 0.14); p1 = (bb[0] + nrm[0] * 0.14, bb[1] + nrm[1] * 0.14)
            add_quad(bv, bf, buv, [(p0[0], p0[1], z), (p1[0], p1[1], z), (p1[0], p1[1], z + 0.34), (p0[0], p0[1], z + 0.34)])
    new_mesh("Hero_Shangcheng_Bands", bv, bf, [M.mat_simple("M_WhiteBand", (0.66, 0.68, 0.70), rough=0.35)], coll, face_uvs=buv)
    if e_sw:
        attach_screen(coll, "Hero_Shangcheng_SuningLED", e_sw, 21.0, 35.6, "led_suning.png", 5.2, inset=10.5, out=0.36)
        make_sign("Hero_Shangcheng_TopSign", e_sw[7][0], e_sw[7][1], 44.0, 30.0, 14.0, "billboard_shangcheng.png", 2.0, e_sw[5], e_sw[6], coll, out=0.30, back=True)
    # red vertical banner on west facade
    if e_west:
        _, i, a, bb, L, nrm, tan, mid = e_west
        make_vsign("Hero_Shangcheng_VSign", a[0], a[1], 26.0, 2.0, 9.0, "led_asia_side.png", 3.5, nrm, tan, coll, off=0.7)


def build_hero_westmall(coll, b):
    pts = ccw(b["pts"]); h = 31.0
    build_building_mesh(coll, "Hero_WestMall", pts, h, "panel_white", 2, d=120, detailed=True, parapet=0.9, clutter=True)
    e_s = find_edge(pts, (-62, 20), prefer_normal=(0.0, -0.9))
    e_e = find_edge(pts, (-10, 100), prefer_normal=(0.7, -0.5))
    if e_s:
        attach_screen(coll, "Hero_WestMall_Billboard", e_s, 11.0, 23.2, "billboard_yinji.png", 2.2, inset=3.2, out=0.38)
        make_vsign("Hero_WestMall_VSign", e_s[2][0], e_s[2][1], 15.5, 1.3, 6.0, "vsign_06.png", 3.2, e_s[5], e_s[6], coll, off=0.7)
    if e_e:
        attach_screen(coll, "Hero_WestMall_SideLED", e_e, 13.0, 24.0, "led_asia_side.png", 6.0, inset=4.0, out=0.34)
    # red vertical accent strip near corner
    cv, cf, cuv = [], [], []
    # simple white curved canopy band at ground floor along south edge
    if e_s:
        _, i, a, bb, L, nrm, tan, mid = e_s
        p0 = (a[0] + nrm[0] * 0.2, a[1] + nrm[1] * 0.2); p1 = (bb[0] + nrm[0] * 0.2, bb[1] + nrm[1] * 0.2)
        add_quad(cv, cf, cuv, [(p0[0], p0[1], 5.0), (p1[0], p1[1], 5.0), (p1[0], p1[1], 6.3), (p0[0], p0[1], 6.3)])
        new_mesh("Hero_WestMall_RedBand", cv, cf, [M.mat_simple("M_RedBand", (0.55, 0.06, 0.05), rough=0.45)], coll, face_uvs=cuv)


def build_hero_hotel(coll, b):
    pts = ccw(b["pts"]); h = 76.0
    build_building_mesh(coll, "Hero_HotelTower", pts, h, "stone_warm", 1, d=170, detailed=True, parapet=1.2, clutter=True)
    e_sw = find_edge(pts, (40, 60), prefer_normal=(-0.3, -0.8))
    if e_sw:
        attach_screen(coll, "Hero_Hotel_RoofBillboard", e_sw, 65.0, 74.0, "billboard_erqi.png", 3.2, inset=2.0, out=0.9)
        make_vsign("Hero_Hotel_VSign", e_sw[2][0], e_sw[2][1], 58.0, 2.2, 12.0, "sign_youyi.png", 2.6, e_sw[5], e_sw[6], coll, off=0.8)


# ------------------------------------------------------------------ Dehua archway
def build_paifang(coll):
    cx, cy = 24.0, -116.5
    m_col = M.mat_simple("M_Paifang_Wood", (0.20, 0.055, 0.04), rough=0.5)
    m_stone = M.mat_simple("M_Paifang_Stone", (0.42, 0.41, 0.39), rough=0.75)
    m_gold = M.mat_simple("M_Gold", (0.72, 0.52, 0.18), rough=0.25, metallic=1.0)
    m_tile = M.mat_roof_tile()
    m_under = M.mat_simple("M_Eave_Soffit", (0.035, 0.055, 0.04), rough=0.65)
    cols_x = [cx - 6.2, cx - 1.85, cx + 1.85, cx + 6.2]
    col_h = [6.1, 7.0, 7.0, 6.1]
    cv, cf, cfm = [], [], []
    for x, hh in zip(cols_x, col_h):
        add_box(cv, cf, x, cy, GZ, GZ + 0.95, 1.05, 1.05, 0, cfm, 0)      # stone base
        add_box(cv, cf, x, cy, GZ + 0.95, GZ + hh, 0.68, 0.68, 1, cfm, 1)  # wooden column
        add_box(cv, cf, x, cy, GZ + hh - 0.25, GZ + hh + 0.1, 0.95, 0.95, 0, cfm, 0)
    # lintels
    for z, w, th in [(5.55, 13.6, 0.45), (6.55, 13.2, 0.55), (6.95, 5.2, 0.4)]:
        add_box(cv, cf, cx, cy, GZ + z, GZ + z + th, w, 0.62, 0, cfm, 0)
    # side bay lower lintels
    for sx in (-4.0, 4.0):
        add_box(cv, cf, cx + sx, cy, GZ + 5.1, GZ + 5.55, 4.5, 0.5, 1, cfm, 1)
    new_mesh("Dehua_Paifang_Structure", cv, cf, [m_stone, m_col], coll, face_mats=cfm, recalc=True)
    # roofs
    rect_hip_roof("Dehua_Paifang_RoofCenter", cx, cy, 5.4, 2.0, GZ + 7.15, 0.85, 0.85, 0.5, [m_tile, m_under], coll)
    for sx in (-4.0, 4.0):
        rect_hip_roof(f"Dehua_Paifang_RoofSide{sx:+.0f}", cx + sx, cy, 4.3, 1.8, GZ + 5.6, 0.7, 0.65, 0.42, [m_tile, m_under], coll)
    # gold finials on ridges
    fv, ff = [], []
    for x, z in [(cx, GZ + 8.0), (cx - 4.0, GZ + 6.3), (cx + 4.0, GZ + 6.3)]:
        tube_mesh_data(fv, ff, [(x, cy, z), (x, cy, z + 0.35), (x, cy, z + 0.55)], [0.18, 0.14, 0.03], sides=8)
    new_mesh("Dehua_Paifang_Finials", fv, ff, [m_gold], coll)
    # plaque both sides
    for yy, flip in [(cy - 0.36, False), (cy + 0.36, True)]:
        if not flip:
            vs = [(cx - 2.2, yy, GZ + 6.0), (cx + 2.2, yy, GZ + 6.0), (cx + 2.2, yy, GZ + 7.35), (cx - 2.2, yy, GZ + 7.35)]
        else:
            vs = [(cx + 2.2, yy, GZ + 6.0), (cx - 2.2, yy, GZ + 6.0), (cx - 2.2, yy, GZ + 7.35), (cx + 2.2, yy, GZ + 7.35)]
        new_mesh(f"Dehua_Paifang_Plaque_{'S' if not flip else 'N'}", vs, [(0, 1, 2, 3)], [M.mat_tex_emit("M_Tex_paifang_plaque", "paifang_plaque.png", 1.4)], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    # couplets on inner columns
    for k, x in enumerate((cx - 1.85, cx + 1.85)):
        tex = f"couplet_{k}.png"
        for yy, flip in [(cy - 0.37, False), (cy + 0.37, True)]:
            w = 0.52; z0, z1 = GZ + 1.9, GZ + 5.4
            if not flip:
                vs = [(x - w / 2, yy, z0), (x + w / 2, yy, z0), (x + w / 2, yy, z1), (x - w / 2, yy, z1)]
            else:
                vs = [(x + w / 2, yy, z0), (x - w / 2, yy, z0), (x - w / 2, yy, z1), (x + w / 2, yy, z1)]
            new_mesh(f"Dehua_Paifang_Couplet_{k}_{'S' if not flip else 'N'}", vs, [(0, 1, 2, 3)], [M.mat_tex_emit(f"M_Tex_{tex}_08", tex, 0.8)], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    # lanterns under side roofs
    lv, lf = [], []
    for sx in (-5.0, -3.0, 3.0, 5.0):
        px = cx + sx
        tube_mesh_data(lv, lf, [(px, cy - 0.9, GZ + 4.75), (px, cy - 0.9, GZ + 4.95)], [0.24, 0.24], sides=10)
        tube_mesh_data(lv, lf, [(px, cy + 0.9, GZ + 4.75), (px, cy + 0.9, GZ + 4.95)], [0.24, 0.24], sides=10)
    new_mesh("Dehua_Paifang_Lanterns", lv, lf, [M.mat_emit("M_Lantern_Red", (1.0, 0.12, 0.04), 3.5)], coll)
    # warm light string under main beam
    sv, sf = [], []
    add_box(sv, sf, cx, cy - 0.36, GZ + 5.48, GZ + 5.55, 12.0, 0.06, 0, None)
    new_mesh("Dehua_Paifang_LightString", sv, sf, [M.mat_emit("M_StringLight", (1.0, 0.72, 0.36), 6.0)], coll)


# ------------------------------------------------------------------ metro entrances
def build_metro(coll, name, x, y, ang_deg, exit_letter, with_light=True):
    """Build a glass metro entrance in local coordinates, then place/rotate."""
    m_metal = M.mat_metal()
    m_glass = M.mat_glass_arch()
    m_dark = M.mat_simple("M_Dark_Interior", (0.012, 0.01, 0.009), rough=0.85)
    m_warm = M.mat_emit("M_MetroWarm", (1.0, 0.78, 0.5), 5.0)
    m_green = M.mat_emit("M_MetroGreen", (0.0, 0.65, 0.35), 2.5)
    m_step = M.mat_granite("M_MetroSteps", base=(0.22, 0.22, 0.225), dark=(0.13, 0.13, 0.14), brick_w=0.6, row_h=0.32)
    objs = []
    W, L = 3.9, 7.4
    # stairs descending toward +Y (visible top steps) inside dark well
    sv, sf = [], []
    for i in range(9):
        z = GZ - i * 0.20
        add_box(sv, sf, 0, -2.9 + i * 0.36, z - 0.2, z, 3.2, 0.36, 0, None)
    objs.append(new_mesh(name + "_Steps", sv, sf, [m_step], coll, recalc=True))
    # dark pit mass below the steps (top slightly below ground so steps stay visible)
    objs.append(new_mesh(name + "_Pit", [(-1.62, -3.3, -2.5), (1.62, -3.3, -2.5), (1.62, 3.3, -2.5), (-1.62, 3.3, -2.5),
                                        (-1.62, -3.3, GZ - 0.02), (1.62, -3.3, GZ - 0.02), (1.62, 3.3, GZ - 0.02), (-1.62, 3.3, GZ - 0.02)],
                       [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [m_dark], coll, recalc=True))
    # frame posts
    fv, ff = [], []
    for px in (-1.9, 1.9):
        for py in (-3.6, -1.2, 1.2, 3.6):
            add_box(fv, ff, px, py, GZ, GZ + 3.05, 0.12, 0.12, 0, None)
    for py in (-3.6, 3.6):
        add_box(fv, ff, 0, py, GZ + 2.95, GZ + 3.1, 3.95, 0.14, 0, None)
    add_box(fv, ff, 0, 0, GZ + 3.42, GZ + 3.54, 0.14, 7.4, 0, None)  # ridge beam
    for py in (-3.6, 3.6):
        add_box(fv, ff, 0, py, GZ + 2.95, GZ + 3.45, 0.12, 0.12, 0, None)
    objs.append(new_mesh(name + "_Frame", fv, ff, [m_metal], coll, recalc=True))
    # glass side walls + roof slopes + back
    gv, gf = [], []
    for sx in (-1.9, 1.9):
        add_quad(gv, gf, [], [(sx, -3.55, GZ + 0.25), (sx, 3.55, GZ + 0.25), (sx, 3.55, GZ + 2.95), (sx, -3.55, GZ + 2.95)])
    # roof slopes
    add_quad(gv, gf, [], [(-1.98, -3.68, GZ + 2.98), (-1.98, 3.68, GZ + 2.98), (0, 3.68, GZ + 3.45), (0, -3.68, GZ + 3.45)])
    add_quad(gv, gf, [], [(1.98, -3.68, GZ + 2.98), (0, -3.68, GZ + 3.45), (0, 3.68, GZ + 3.45), (1.98, 3.68, GZ + 2.98)])
    # back glass
    add_quad(gv, gf, [], [(-1.9, 3.58, GZ + 0.2), (1.9, 3.58, GZ + 0.2), (1.9, 3.58, GZ + 2.95), (-1.9, 3.58, GZ + 2.95)])
    objs.append(new_mesh(name + "_Glass", gv, gf, [m_glass], coll))
    # interior warm ceiling strip
    lv, lf = [], []
    add_box(lv, lf, 0, 0, GZ + 2.72, GZ + 2.78, 0.5, 5.6, 0, None)
    objs.append(new_mesh(name + "_CeilingLight", lv, lf, [m_warm], coll))
    # sign box above front
    sy = -3.72
    sbv, sbf = [], []
    add_box(sbv, sbf, 0, sy + 0.12, GZ + 2.55, GZ + 3.95, 4.5, 0.24, 0, None)
    objs.append(new_mesh(name + "_SignBoxFrame", sbv, sbf, [m_metal], coll, recalc=True))
    # sign faces front and back
    mat_sign = M.mat_tex_emit(f"M_MetroSign_{exit_letter}", f"metro_{exit_letter}.png", 4.5)
    vs = [(-2.25, sy - 0.01, GZ + 2.58), (2.25, sy - 0.01, GZ + 2.58), (2.25, sy - 0.01, GZ + 3.92), (-2.25, sy - 0.01, GZ + 3.92)]
    objs.append(new_mesh(name + "_SignFront", vs, [(0, 1, 2, 3)], [mat_sign], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]]))
    vs2 = [(2.25, sy + 0.25, GZ + 2.58), (-2.25, sy + 0.25, GZ + 2.58), (-2.25, sy + 0.25, GZ + 3.92), (2.25, sy + 0.25, GZ + 3.92)]
    objs.append(new_mesh(name + "_SignBack", vs2, [(0, 1, 2, 3)], [mat_sign], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]]))
    # station strip on west side
    mat_strip = M.mat_tex_emit("M_MetroStationStrip", "metro_station.png", 3.2)
    vs3 = [(-1.97, -3.4, GZ + 2.2), (-1.97, 0.6, GZ + 2.2), (-1.97, 0.6, GZ + 3.12), (-1.97, -3.4, GZ + 3.12)]
    objs.append(new_mesh(name + "_StationStrip", vs3, [(0, 1, 2, 3)], [mat_strip], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]]))
    # green fascia strip
    gv2 = [(-1.96, -3.62, GZ + 2.98), (-1.96, 3.62, GZ + 2.98), (-1.96, 3.62, GZ + 3.06), (-1.96, -3.62, GZ + 3.06)]
    objs.append(new_mesh(name + "_GreenFascia", gv2, [(0, 1, 2, 3)], [m_green], coll))
    # totem sign beside entrance
    tv, tf = [], []
    add_box(tv, tf, 2.9, -3.1, GZ, GZ + 2.5, 0.62, 0.2, 0, None)
    add_box(tv, tf, 2.9, -3.1, GZ, GZ + 0.12, 0.9, 0.5, 0, None)
    objs.append(new_mesh(name + "_Totem", tv, tf, [m_metal], coll, recalc=True))
    mat_strip2 = M.mat_tex_emit("M_MetroStationStrip", "metro_station.png", 3.2)
    vs4 = [(2.58, -3.22, GZ + 0.35), (3.22, -3.22, GZ + 0.35), (3.22, -3.22, GZ + 2.4), (2.58, -3.22, GZ + 2.4)]
    vs5 = [(3.22, -2.98, GZ + 0.35), (2.58, -2.98, GZ + 0.35), (2.58, -2.98, GZ + 2.4), (3.22, -2.98, GZ + 2.4)]
    objs.append(new_mesh(name + "_TotemFront", vs4, [(0, 1, 2, 3)], [mat_strip2], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]]))
    objs.append(new_mesh(name + "_TotemBack", vs5, [(0, 1, 2, 3)], [mat_strip2], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]]))

    ang = math.radians(ang_deg)
    for ob in objs:
        ob.location = (x, y, 0)
        ob.rotation_euler = (0, 0, ang)
    # point light inside
    if with_light:
        ld = bpy.data.lights.new(name + "_Light", "POINT"); ld.energy = 220; ld.color = (1.0, 0.78, 0.5); ld.shadow_soft_size = 0.4
        lo = bpy.data.objects.new(name + "_Light", ld); lo.location = (x, y, 2.6); coll.objects.link(lo)
    return objs


def build_hoarding(coll, x, y, ang_deg, w=7.0, h=2.6):
    mat = M.mat_tex_emit("M_Hoarding", "hoarding_metro.png", 0.9)
    objs = []
    for k in range(2):
        vs = [(-w / 2, 0, GZ), (w / 2, 0, GZ), (w / 2, 0, GZ + h), (-w / 2, 0, GZ + h)]
        ob = new_mesh(f"Hoarding_{k}", vs, [(0, 1, 2, 3)], [mat], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
        ob.location = (x, y + (k - 0.5) * 0.12, 0); ob.rotation_euler = (0, 0, math.radians(ang_deg)); objs.append(ob)
    # support feet + orange lights
    fv, ff = [], []
    for k in range(5):
        add_box(fv, ff, x - w / 2 + k * w / 4, y, GZ, GZ + 0.3, 0.2, 0.7, 0, None)
    new_mesh("Hoarding_Feet", fv, ff, [M.mat_metal()], coll, recalc=True)


# ------------------------------------------------------------------ Dehua street shopfronts
def build_dehua_streetfronts(coll):
    """Continuous 3-6 storey shopfront canyon lining both sides of Dehua pedestrian street (2026)."""
    rnd = random.Random(1905)
    idx = 0
    m_ac = M.mat_simple("M_AC_Unit", (0.42, 0.43, 0.44), rough=0.55)
    m_awning_cols = [(0.30, 0.05, 0.05), (0.05, 0.16, 0.10), (0.06, 0.09, 0.16), (0.22, 0.16, 0.07), (0.10, 0.10, 0.11)]
    for side in ("W", "E"):
        y = -121.5
        while y > -900:
            w = rnd.uniform(8.5, 15.5)
            depth = rnd.uniform(11.0, 15.0)
            h = rnd.choice([12.8, 14.6, 16.2, 17.8, 19.4, 21.0, 23.0]) + rnd.uniform(-0.4, 0.8)
            if rnd.random() < 0.13:
                h += rnd.uniform(4.0, 8.0)
            if side == "W":
                xf = 17.4; xb = xf - depth
                pts = [(xb, y - w), (xf, y - w), (xf, y), (xb, y)]
                nrm = (1.0, 0.0); tan = (0.0, 1.0)
            else:
                xf = 30.6; xb = xf + depth
                pts = [(xf, y - w), (xb, y - w), (xb, y), (xf, y)]
                nrm = (-1.0, 0.0); tan = (0.0, -1.0)
            style = rnd.choice(["dehua_dark", "dehua_cream", "stone_warm", "brick_red", "panel_gray", "dehua_cream", "dehua_dark", "concrete"])
            seed = 8000 + idx * 13 + (0 if side == "W" else 5)
            name = f"Shopfront_{side}_{idx:02d}"
            try:
                build_building_mesh(coll, name, pts, h, style, seed, d=abs(y), detailed=True, parapet=0.5, clutter=False, store=True)
            except Exception as e:
                print("shopfront fail", name, e)
                y -= w + 0.3; idx += 1; continue
            yc = y - w / 2
            # ---- projecting floor cornice above ground floor
            cv, cf, cuv = [], [], []
            p = (xf + nrm[0] * 0.22, yc + nrm[1] * 0.22)
            half_t = (tan[0] * (w / 2 - 0.05), tan[1] * (w / 2 - 0.05))
            add_quad(cv, cf, cuv, [(p[0] - half_t[0], p[1] - half_t[1], 6.45), (p[0] + half_t[0], p[1] + half_t[1], 6.45),
                                   (p[0] + half_t[0], p[1] + half_t[1], 6.85), (p[0] - half_t[0], p[1] - half_t[1], 6.85)])
            new_mesh(name + "_Cornice", cv, cf, [M.mat_simple("M_ShopCornice", (0.20, 0.19, 0.17), rough=0.6)], coll, face_uvs=cuv)
            # ---- main horizontal sign
            tex = f"shop_{rnd.randrange(SHOP_COUNT):02d}.png"
            sw = min(w * 0.84, 11.0)
            make_sign(name + "_SignA", xf, yc, 5.55, sw, 1.42, tex, 2.8, nrm, tan, coll, out=0.30, back=True)
            # ---- awning
            av, af, auv = [], [], []
            aw = min(w * 0.86, 12.0)
            ax, ay = xf + nrm[0] * 1.05, yc
            add_quad(av, af, auv, [(xf + nrm[0] * 0.05, yc + 0.5 * aw, 4.62), (xf + nrm[0] * 0.05, yc - 0.5 * aw, 4.62),
                                   (ax, ay - 0.5 * aw, 4.10), (ax, ay + 0.5 * aw, 4.10)])
            new_mesh(name + "_Awning", av, af, [M.mat_simple(f"M_Awning_{idx % 5}", m_awning_cols[idx % 5], rough=0.6)], coll, face_uvs=auv)
            # ---- second floor sign (restaurants / karaoke / education)
            if rnd.random() < 0.72:
                tex2 = f"shop_{rnd.randrange(SHOP_COUNT):02d}.png"
                make_sign(name + "_SignB", xf, yc + rnd.uniform(-0.5, 0.5), 8.45, min(w * 0.62, 8.0), 1.15, tex2, 2.3, nrm, tan, coll, out=0.28, back=True)
            # ---- vertical blade signs
            nvs = 1 if rnd.random() < 0.55 else 2
            ends = [y - 0.7, y - w + 0.7]
            for k in range(nvs):
                ey = ends[k % 2]
                vtex = f"vsign_{rnd.randrange(VSIGN_COUNT):02d}.png"
                zc2 = 10.2 + rnd.uniform(-1.0, 2.4)
                make_vsign(f"{name}_VSign{k}", xf, ey, zc2, 1.0, 4.7, vtex, 3.0, nrm, tan, coll, off=0.58)
            # ---- AC units on upper facade
            av2, af2 = [], []
            n_ac = rnd.randint(1, 3)
            for k in range(n_ac):
                zz = rnd.choice([7.4, 10.8, 14.2, 17.6])
                if zz + 0.7 > h - 1.5:
                    continue
                yy = yc + rnd.uniform(-w * 0.32, w * 0.32)
                add_box(av2, af2, xf + nrm[0] * 0.28, yy, zz, zz + 0.62, 0.5, 0.82, 0, None)
            if av2:
                new_mesh(name + "_AC", av2, af2, [m_ac], coll, recalc=True)
            # ---- occasional roof LED board
            if h < 26 and rnd.random() < 0.28:
                bw = min(w * 0.8, 13.0); bh = bw / 2.2
                t2 = rnd.choice(["billboard_erqi.png", "led_suning.png", "led_asia.png", "billboard_shangcheng.png"])
                make_sign(name + "_RoofBoard", xf - nrm[0] * 1.2, yc, h + bh / 2 + 0.9, bw, bh, t2, 3.0, nrm, tan, coll, out=0.4, back=True)
            BUILDINGS.append({"id": f"sf_{side}_{idx}", "cx": xf + nrm[0] * depth / 2, "cy": yc, "pts": pts, "h": h, "hero": False, "style": style})
            y -= w + rnd.uniform(0.12, 0.45)
            idx += 1
    print("Dehua shopfronts:", idx)


# ------------------------------------------------------------------ generic city
def choose_height(b, d):
    if b["id"] in HEIGHT_OVERRIDE:
        return HEIGHT_OVERRIDE[b["id"]]
    if b["levels"]:
        try:
            lv = float(str(b["levels"]).split(";")[0])
            return max(7.0, min(115.0, lv * 3.55 + 1.2))
        except Exception:
            pass
    rnd = random.Random(int(b["id"]) % 999983 + 11)
    area = b["area"]
    if area > 1800:
        base = rnd.uniform(19, 32)
    elif d < 110:
        base = rnd.uniform(14, 25)
    elif d < 200:
        base = rnd.uniform(17, 33)
    elif d < 320:
        base = rnd.uniform(20, 46)
    elif d < 450:
        base = rnd.uniform(22, 58)
    else:
        base = rnd.uniform(20, 52)
    if d > 170 and rnd.random() < 0.07:
        base = rnd.uniform(64, 96)
    if d < 125:
        base = min(base, 31)
    return round(base * 2) / 2.0


def choose_style(b, d, h, cx, cy):
    if b["id"] in STYLE_OVERRIDE:
        return STYLE_OVERRIDE[b["id"]]
    rnd = random.Random(int(b["id"]) % 7919 + 3)
    if -900 < cy < -88 and abs(cx - 24) < 27:
        pool = ["dehua_dark", "dehua_cream", "brick_red", "stone_warm", "panel_gray", "dehua_dark", "dehua_cream"]
    elif h > 55:
        pool = ["glass_blue", "glass_dark", "glass_teal", "stone_warm", "panel_gray", "glass_blue"]
    elif h > 36:
        pool = ["glass_blue", "panel_gray", "stone_beige", "glass_dark", "panel_white", "glass_teal", "concrete"]
    else:
        pool = ["panel_white", "panel_gray", "stone_beige", "stone_warm", "concrete", "brick_red", "glass_dark", "panel_white", "dehua_cream"]
    return rnd.choice(pool)


def build_city():
    coll = bpy.data.collections.new("City_Buildings")
    bpy.context.scene.collection.children.link(coll)
    osm = load_osm()
    by_id = {b["id"]: b for b in osm["buildings"]}

    # ---- hero buildings
    for bid, fn in [("730973929", build_hero_asia), ("730974026", build_hero_shangcheng),
                    ("730973965", build_hero_westmall), ("730916964", build_hero_hotel)]:
        if bid in by_id:
            fn(coll, by_id[bid])
            BUILDINGS.append({"id": bid, "cx": by_id[bid]["cx"], "cy": by_id[bid]["cy"], "pts": by_id[bid]["pts"], "h": 40, "hero": True})

    # ---- Friendship building (custom height + vertical sign, otherwise generic)
    # ---- generic buildings
    for b in osm["buildings"]:
        bid = b["id"]
        if bid in HERO_IDS:
            continue
        cx, cy = b["cx"], b["cy"]
        d = math.hypot(cx, cy)
        if point_in_poly(cx, cy, PLAZA):
            continue
        if b["area"] < 16:
            continue
        h = choose_height(b, d)
        style = choose_style(b, d, h, cx, cy)
        seed = int(bid) % 100003
        name = f"Bldg_{bid}"
        detailed = d < 430
        try:
            build_building_mesh(coll, name, b["pts"], h, style, seed, d=d, detailed=detailed, parapet=0.6 if d < 330 else 0.0,
                                clutter=d < 300, store=d < 430 and h > 7.5)
        except Exception as e:
            print("building fail", bid, e)
            continue
        rnd = random.Random(int(bid) + 5)
        st = street_target(cx, cy)
        if st and d < 560:
            decorate_building(coll, name, b["pts"], cx, cy, h, d, rnd, st[0], (st[1], st[2]), seed)
        elif d < 160:
            # face the square
            decorate_building(coll, name, b["pts"], cx, cy, h, d, rnd, "plaza", (0, 0), seed)
        if bid == "730973876":
            # Friendship building vertical sign facing north/plaza
            e = find_edge(b["pts"], (0, -30), prefer_normal=(0, 1))
            if e:
                make_vsign("Friendship_VSign", e[2][0], e[2][1], 46.0, 2.4, 13.0, "sign_youyi.png", 2.8, e[5], e[6], coll, off=0.9)
        if bid == "730973875":
            # rooftop billboard facing north toward the square
            e = find_edge(b["pts"], (-25, 20), prefer_normal=(0.1, 1.0))
            if e:
                make_sign("DehuaWest_RoofBoard", e[7][0], e[7][1], h + 3.8, 20.0, 8.0, "billboard_erqi.png", 3.2, e[5], e[6], coll, out=0.8, back=True)
        if bid == "730973890":
            e = find_edge(b["pts"], (40, 20), prefer_normal=(-0.2, 1.0))
            if e:
                make_sign("DehuaEast_RoofBoard", e[7][0], e[7][1], h + 3.2, 18.0, 7.2, "led_asia.png", 3.4, e[5], e[6], coll, out=0.8, back=True)
        BUILDINGS.append({"id": bid, "cx": cx, "cy": cy, "pts": b["pts"], "h": h, "hero": False, "style": style})

    # ---- continuous Dehua pedestrian street shopfronts (2026 renewal: open street, dense signage)
    build_dehua_streetfronts(coll)

    # ---- distant skyline ring (beyond OSM coverage)
    rnd = random.Random(77)
    for k in range(56):
        ang = 2 * math.pi * k / 56 + rnd.uniform(-0.04, 0.04)
        r = rnd.uniform(780, 1080)
        cx, cy = r * math.cos(ang), r * math.sin(ang)
        w = rnd.uniform(28, 52); dp = rnd.uniform(26, 46); h = rnd.uniform(48, 128)
        style = rnd.choice(["glass_dark", "glass_blue", "panel_gray", "concrete", "glass_teal"])
        pts = [(cx - w / 2, cy - dp / 2), (cx + w / 2, cy - dp / 2), (cx + w / 2, cy + dp / 2), (cx - w / 2, cy + dp / 2)]
        build_building_mesh(coll, f"Skyline_{k:02d}", pts, h, style, 900 + k, d=900, detailed=False, parapet=0.0, clutter=False, store=False)

    # ---- paifang, metro entrances, hoarding
    build_paifang(coll)
    build_metro(coll, "Metro_D", 58.5, -88.2, 216.9, "D")
    build_metro(coll, "Metro_A", 38.0, 80.0, -45.0, "A")
    build_metro(coll, "Metro_B", 122.0, 74.0, -45.0, "B")
    build_metro(coll, "Metro_H", -54.0, 4.0, 90.0, "H")
    build_metro(coll, "Metro_K", -104.0, 106.0, 45.0, "K")
    build_hoarding(coll, -150.0, -58.0, 35.0)

    print("city buildings built, objects:", len(coll.objects), "info:", len(BUILDINGS))
    return coll, osm
