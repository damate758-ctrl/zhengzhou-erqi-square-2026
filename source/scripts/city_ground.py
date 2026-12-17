"""Ground plane, road ribbons, markings, Erqi Square plaza, puddles and sunken plaza."""
import bpy, bmesh, json, math, os, random
import materials as M
from tower import new_mesh, box_verts_faces, add_box, tube_mesh_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GZ = 0.12

# plaza main polygon (covers south plaza, tower island, west auxiliary plaza)
PLAZA = [(16, 46), (44, 26), (50, -34), (47, -95), (24, -95), (24, -90), (-8, -88), (-58, -84),
         (-152, -76), (-154, -8), (-60, 16), (-18, 40)]

SUNKEN = (-36.0, -14.0, -58.0, -34.0)  # x0,x1,y0,y1
SUNKEN_DEPTH = -3.4


def load_osm():
    with open(os.path.join(ROOT, "data", "osm.json"), encoding="utf-8") as f:
        return json.load(f)


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def ribbon_data(verts, faces, uvs, pts, width, z, offset=0.0, dash=None, dash_len=3.0, gap_len=4.0, u_start=0.0):
    """Append a ribbon following polyline pts. Optionally dashed along each segment."""
    if len(pts) < 2:
        return
    # compute miter normals
    norms = []
    for i, p in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - p[0], pts[1][1] - p[1]
        elif i == len(pts) - 1:
            dx, dy = p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]
        else:
            d1 = (p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]); d2 = (pts[i + 1][0] - p[0], pts[i + 1][1] - p[1])
            l1 = math.hypot(*d1) or 1; l2 = math.hypot(*d2) or 1
            dx, dy = d1[0] / l1 + d2[0] / l2, d1[1] / l1 + d2[1] / l2
        L = math.hypot(dx, dy) or 1
        norms.append((-dy / L, dx / L))
    if dash is None:
        base = len(verts)
        u = u_start
        for i, p in enumerate(pts):
            nx, ny = norms[i]
            cx, cy = p[0] + nx * offset, p[1] + ny * offset
            verts.append((cx + nx * width / 2, cy + ny * width / 2, z))
            verts.append((cx - nx * width / 2, cy - ny * width / 2, z))
            if i > 0:
                du = math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1])
                a = base + (i - 1) * 2
                faces.append((a, a + 2, a + 3, a + 1))
                uvs.append([(u - du, 0), (u, 0), (u, width), (u - du, width)])
                u += du
    else:
        period = dash_len + gap_len
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]; x1, y1 = pts[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 1e-4:
                continue
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            nx, ny = -uy, ux
            s = 0.0
            while s < L:
                e = min(L, s + dash_len)
                a = (x0 + ux * s + nx * offset, y0 + uy * s + ny * offset)
                b = (x0 + ux * e + nx * offset, y0 + uy * e + ny * offset)
                base = len(verts)
                verts += [(a[0] + nx * width / 2, a[1] + ny * width / 2, z), (a[0] - nx * width / 2, a[1] - ny * width / 2, z),
                          (b[0] - nx * width / 2, b[1] - ny * width / 2, z), (b[0] + nx * width / 2, b[1] + ny * width / 2, z)]
                faces.append((base, base + 3, base + 2, base + 1))
                uvs.append([(0, 0), (e - s, 0), (e - s, width), (0, width)])
                s += period


def road_width(r):
    name, cls, lanes = r["name"], r["class"], r["lanes"]
    if name == "德化街":
        return 13.0
    if name == "彩虹路":
        return 8.5
    if cls == "pedestrian":
        return 7.0
    if lanes:
        try:
            n = int(lanes.split(";")[0])
            return max(6.5, min(16.0, n * 3.4 + 1.2))
        except Exception:
            pass
    return {"primary": 12.5, "secondary": 11.0, "tertiary": 8.5, "unclassified": 7.0, "service": 5.0, "residential": 5.5}.get(cls, 6.0)


def build_ground(coll):
    # huge base terrain, split into four regions so the sunken court is actually open
    x0, x1, y0, y1 = SUNKEN

    def clip(poly, axis, val, keep_greater):
        out = []
        if not poly:
            return out
        for i in range(len(poly)):
            a = poly[i]; b = poly[(i + 1) % len(poly)]
            va = (a[axis] >= val) if keep_greater else (a[axis] <= val)
            vb = (b[axis] >= val) if keep_greater else (b[axis] <= val)
            if va:
                out.append(a)
            if va != vb:
                t = (val - a[axis]) / (b[axis] - a[axis])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out

    base = [(-1400, -1400), (1400, -1400), (1400, 1400), (-1400, 1400)]
    regs = [clip(base, 0, x0, False), clip(base, 0, x1, True)]
    mid = clip(clip(base, 0, x0, True), 0, x1, False)
    regs += [clip(mid, 1, y0, False), clip(mid, 1, y1, True)]
    for i, reg in enumerate(regs):
        if len(reg) < 3:
            continue
        new_mesh(f"Ground_Base_{i}", [(x, y, 0.0) for x, y in reg], [tuple(range(len(reg)))], [M.mat_asphalt()], coll,
                 face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    return


def build_roads(coll, osm):
    road_v, road_f, road_uv = [], [], []
    ped_v, ped_f, ped_uv = [], [], []
    for i, r in enumerate(osm["roads"]):
        if r["tunnel"]:
            continue
        name, cls = r["name"], r["class"]
        pts = r["pts"]
        if len(pts) < 2:
            continue
        w = road_width(r)
        z = 0.022 + (i % 7) * 0.0012
        if name == "德化街":
            continue  # built separately with richer paving
        if cls == "pedestrian" or name == "彩虹路":
            ribbon_data(ped_v, ped_f, ped_uv, pts, w, 0.085 + (i % 5) * 0.001, u_start=i * 17.0)
        else:
            ribbon_data(road_v, road_f, road_uv, pts, w, z, u_start=i * 23.0)
    new_mesh("Roads_Asphalt", road_v, road_f, [M.mat_asphalt()], coll, face_uvs=road_uv)
    new_mesh("Roads_PedestrianPaving", ped_v, ped_f, [M.mat_granite("M_Granite_Pedestrian", base=(0.145, 0.15, 0.16), dark=(0.085, 0.09, 0.10), brick_w=0.8, row_h=0.4)], coll, face_uvs=ped_uv)

    # ---------------- Dehua pedestrian street paving (from Rainbow Rd south to 620 m)
    dh_pts = [(24, -92), (24.5, -130), (25.5, -200), (26, -300), (25, -380), (23, -475), (20, -579), (19, -640)]
    v, f, uv = [], [], []
    ribbon_data(v, f, uv, dh_pts, 13.2, 0.105, u_start=0.0)
    new_mesh("Dehua_Paving_Main", v, f, [M.mat_granite("M_Granite_Dehua", base=(0.165, 0.168, 0.175), dark=(0.095, 0.10, 0.11), brick_w=0.8, row_h=0.4)], coll, face_uvs=uv)
    # central dark strip + edge bands
    v, f, uv = [], [], []
    ribbon_data(v, f, uv, dh_pts, 2.6, 0.112, u_start=0.0)
    new_mesh("Dehua_Paving_Center", v, f, [M.mat_granite("M_Granite_DehuaDark", base=(0.055, 0.06, 0.07), dark=(0.032, 0.036, 0.042), brick_w=1.2, row_h=0.6)], coll, face_uvs=uv)
    v, f, uv = [], [], []
    for off in (-6.1, 6.1):
        ribbon_data(v, f, uv, dh_pts, 0.55, 0.115, offset=off, u_start=0.0)
    new_mesh("Dehua_Paving_EdgeBands", v, f, [M.mat_granite("M_Granite_DehuaBand", base=(0.38, 0.37, 0.34), dark=(0.30, 0.29, 0.27), brick_w=0.8, row_h=0.4)], coll, face_uvs=uv)

    # ---------------- lane markings on main roads near the square
    main_names = {"二七路", "人民路", "西大街", "正兴街", "正兴街辅路", "福寿街", "解放路", "铭功路", "菜市街", "城南路"}
    wv, wf, wuv = [], [], []
    yv, yf, yuv = [], [], []
    for i, r in enumerate(osm["roads"]):
        if r["tunnel"] or r["name"] not in main_names:
            continue
        pts = r["pts"]
        if len(pts) < 2 or min(math.hypot(p[0], p[1]) for p in pts) > 520:
            continue
        w = road_width(r)
        # keep only segments within ~420 m of tower
        clipped = []
        for p in pts:
            if math.hypot(p[0], p[1]) <= 470:
                clipped.append(p)
        if len(clipped) < 2:
            continue
        # edge lines
        for sgn in (-1, 1):
            ribbon_data(wv, wf, wuv, clipped, 0.12, 0.047, offset=sgn * (w / 2 - 0.55), u_start=0)
        # dashed lane dividers
        nlanes = 3 if w > 9 else 2
        for k in range(1, nlanes):
            off = -w / 2 + 0.55 + (w - 1.1) * k / nlanes
            ribbon_data(wv, wf, wuv, clipped, 0.13, 0.048, offset=off, dash=True, dash_len=2.6, gap_len=4.2)
        # centre double yellow
        for sgn in (-1, 1):
            ribbon_data(yv, yf, yuv, clipped, 0.11, 0.048, offset=sgn * 0.17, dash=False)
    new_mesh("RoadMarkings_White", wv, wf, [M.mat_road_paint("M_Paint_White", (0.74, 0.74, 0.70))], coll, face_uvs=wuv)
    new_mesh("RoadMarkings_Yellow", yv, yf, [M.mat_road_paint("M_Paint_Yellow", (0.72, 0.52, 0.08))], coll, face_uvs=yuv)

    # ---------------- zebra crossings near the plaza
    zv, zf, zuv = [], [], []
    def zebra(cx, cy, ang, length, width, stripes=9):
        ux, uy = math.cos(ang), math.sin(ang)  # direction pedestrians walk (across road)
        vx, vy = -uy, ux  # along road
        for k in range(stripes):
            off = (k - (stripes - 1) / 2) * (width / stripes)
            c0 = (cx + vx * off, cy + vy * off)
            a = (c0[0] - ux * length / 2, c0[1] - uy * length / 2)
            b = (c0[0] + ux * length / 2, c0[1] + uy * length / 2)
            sw = width / stripes * 0.52
            base = len(zv)
            zv.extend([(a[0] - vx * sw / 2, a[1] - vy * sw / 2, 0.05), (a[0] + vx * sw / 2, a[1] + vy * sw / 2, 0.05),
                        (b[0] + vx * sw / 2, b[1] + vy * sw / 2, 0.05), (b[0] - vx * sw / 2, b[1] - vy * sw / 2, 0.05)])
            zf.append((base, base + 3, base + 2, base + 1)); zuv.append([(0, 0), (sw, 0), (sw, length), (0, length)])
    zebra(24, -97.5, math.radians(180), 7.5, 10.5, 11)       # across Rainbow Rd at Dehua entrance
    zebra(39, 53, math.radians(100), 9.0, 16.0, 14)          # across Erqi Rd southern end
    zebra(84, 86, math.radians(120), 10.0, 14.0, 13)         # across Renmin Rd
    zebra(84, -28, math.radians(70), 9.0, 14.0, 13)          # across Xidajie
    zebra(-62, -86, math.radians(85), 8.0, 10.0, 10)         # across Zhengxing aux road
    new_mesh("RoadMarkings_Zebra", zv, zf, [M.mat_road_paint("M_Paint_Zebra", (0.78, 0.78, 0.74))], coll, face_uvs=zuv)


def build_plaza(coll):
    # ---- plaza slab built as four clipped regions around the sunken court (no boolean needed)
    poly = PLAZA
    _area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    if _area < 0:
        poly = list(reversed(poly))
    x0, x1, y0, y1 = SUNKEN

    def clip(poly, axis, val, keep_greater):
        out = []
        if not poly:
            return out
        for i in range(len(poly)):
            a = poly[i]; b = poly[(i + 1) % len(poly)]
            va = (a[axis] >= val) if keep_greater else (a[axis] <= val)
            vb = (b[axis] >= val) if keep_greater else (b[axis] <= val)
            if va:
                out.append(a)
            if va != vb:
                t = (val - a[axis]) / (b[axis] - a[axis])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out

    def slab(name, region):
        if len(region) < 3:
            return
        ar = sum(region[i][0] * region[(i + 1) % len(region)][1] - region[(i + 1) % len(region)][0] * region[i][1] for i in range(len(region)))
        reg = region if ar > 0 else list(reversed(region))
        n = len(reg)
        vs = [(x, y, GZ) for x, y in reg] + [(x, y, GZ - 0.16) for x, y in reg]
        fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        for i in range(n):
            j = (i + 1) % n
            fs.append((i, i + n, j + n, j))
        new_mesh(name, vs, fs, [M.mat_granite()], coll, recalc=True)

    slab("Erqi_Plaza_Slab_A", clip(poly, 0, x0, False))
    slab("Erqi_Plaza_Slab_B", clip(poly, 0, x1, True))
    mid = clip(clip(poly, 0, x0, True), 0, x1, False)
    slab("Erqi_Plaza_Slab_C", clip(mid, 1, y0, False))
    slab("Erqi_Plaza_Slab_D", clip(mid, 1, y1, True))

    # ---- plaza pattern: concentric rings + radial dark bands + perimeter band
    dv, df, duv = [], [], []
    dark_mat = M.mat_granite("M_Granite_DarkBand", base=(0.06, 0.065, 0.075), dark=(0.036, 0.04, 0.048), brick_w=1.0, row_h=0.5)
    # rings (as ribbon along circles)
    def circle_pts(r, seg=96, a0=0, a1=2 * math.pi):
        return [(r * math.cos(a0 + (a1 - a0) * i / seg), r * math.sin(a0 + (a1 - a0) * i / seg)) for i in range(seg + 1)]
    for r, w in [(17.0, 0.55), (23.0, 0.35), (31.0, 0.45), (44.0, 0.5)]:
        cpts = circle_pts(r, seg=144)
        if r < 40:
            ribbon_data(dv, df, duv, cpts, w, GZ + 0.004, u_start=0)
        else:
            seg = []
            for p in cpts:
                if x0 - 0.5 < p[0] < x1 + 0.5 and y0 - 0.5 < p[1] < y1 + 0.5:
                    if len(seg) >= 2:
                        ribbon_data(dv, df, duv, seg, w, GZ + 0.004, u_start=0)
                    seg = []
                else:
                    seg.append(p)
            if len(seg) >= 2:
                ribbon_data(dv, df, duv, seg, w, GZ + 0.004, u_start=0)
    # radial bands from r=17.5 to 62, clipped to plaza
    for k in range(24):
        ang = k * math.pi / 12
        r0, r1 = 17.4, 64.0
        steps = 30
        seg_pts = []
        for i in range(steps + 1):
            rr = r0 + (r1 - r0) * i / steps
            px, py = rr * math.cos(ang), rr * math.sin(ang)
            if point_in_poly(px, py, PLAZA) and not (x0 - 0.3 < px < x1 + 0.3 and y0 - 0.3 < py < y1 + 0.3):
                seg_pts.append((px, py))
            else:
                if len(seg_pts) >= 2:
                    ribbon_data(dv, df, duv, seg_pts, 0.45 if k % 2 else 0.8, GZ + 0.004, u_start=0)
                seg_pts = []
        if len(seg_pts) >= 2:
            ribbon_data(dv, df, duv, seg_pts, 0.45 if k % 2 else 0.8, GZ + 0.004, u_start=0)
    # perimeter band inside polygon
    closed = poly + [poly[0]]
    ribbon_data(dv, df, duv, closed, 1.4, GZ + 0.004, u_start=0)
    new_mesh("Erqi_Plaza_Pattern", dv, df, [dark_mat], coll, face_uvs=duv)

    # brass inlay strips near tower (warm accent)
    bv, bf, buv = [], [], []
    for r in (13.2,):
        ribbon_data(bv, bf, buv, circle_pts(r), 0.10, GZ + 0.008, u_start=0)
    new_mesh("Erqi_Plaza_BrassInlay", bv, bf, [M.mat_simple("M_Brass", (0.55, 0.40, 0.16), rough=0.3, metallic=1.0)], coll, face_uvs=buv)


def make_puddle(name, cx, cy, rx, ry, seed=0, z=0.135, mat=None, coll=None):
    rnd = random.Random(seed)
    n = 28
    ph = [rnd.random() * 6.28 for _ in range(3)]
    amp = [rnd.uniform(0.08, 0.22) for _ in range(3)]
    verts = [(cx, cy, z)]
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + amp[0] * math.sin(2 * a + ph[0]) + amp[1] * math.sin(3 * a + ph[1]) + amp[2] * math.sin(5 * a + ph[2])
        # elongated rotation
        ex, ey = rx * r * math.cos(a), ry * r * math.sin(a)
        rot = rnd.uniform(0, 0)  # keep deterministic
        verts.append((cx + ex, cy + ey, z))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    return new_mesh(name, verts, faces, [mat or M.mat_puddle()], coll)


def build_puddles(coll):
    mat = M.mat_puddle()
    # south plaza hero puddles
    spots = [(7, -36, 3.8, 2.0), (-9, -43, 4.6, 2.2), (11, -50, 5.0, 2.6), (-3, -62, 5.5, 2.8), (16, -70, 4.0, 2.2),
             (-47, -30, 3.2, 1.6), (24, -58, 3.6, 1.9), (-62, -56, 4.4, 2.3), (30, -82, 4.2, 2.1), (-49, -50, 4.2, 2.2),
             (2, -47, 3.0, 1.5), (-13, -76, 3.6, 1.9), (18, -24, 2.8, 1.4), (-32, -72, 3.2, 1.6), (-60, -38, 4.5, 2.3),
             (-80, -45, 5.0, 2.4), (-112, -38, 5.0, 2.2), (-70, -18, 4.0, 2.0)]
    for i, (x, y, rx, ry) in enumerate(spots):
        make_puddle(f"Puddle_Plaza_{i:02d}", x, y, rx, ry, seed=i, z=GZ + 0.012, mat=mat, coll=coll)
    # Dehua street puddles
    for i in range(14):
        y = -112 - i * 34 + (i % 3) * 6
        x = 24 + ((i * 37) % 7 - 3) * 1.2
        make_puddle(f"Puddle_Dehua_{i:02d}", x, y, 3.0 + (i % 3), 1.3 + (i % 2) * 0.4, seed=100 + i, z=0.118, mat=mat, coll=coll)
    # road puddles along Erqi Rd, Renmin Rd, Xidajie, Zhengxing
    roads = [(32, 70, 5, 2.0), (36, 95, 4.5, 1.8), (40, 130, 5, 2.0), (30, 160, 4, 1.7), (35, 200, 5, 2.0),
             (110, 104, 5, 2.0), (150, 135, 5, 2.0), (200, 175, 4.5, 2.0),
             (150, -62, 5, 2.0), (210, -78, 5, 2.2), (280, -95, 5, 2.2),
             (-110, -85, 5, 2.0), (-170, -86, 4.5, 2.0), (-240, -95, 5, 2.0)]
    for i, (x, y, rx, ry) in enumerate(roads):
        make_puddle(f"Puddle_Road_{i:02d}", x, y, rx, ry, seed=200 + i, z=0.055, mat=mat, coll=coll)


def build_sunken_plaza(coll):
    """Sunken garden court cut into the south-west of the main plaza."""
    x0, x1, y0, y1 = SUNKEN
    zf = SUNKEN_DEPTH
    m_stone = M.mat_granite("M_Granite_Sunken", base=(0.25, 0.25, 0.245), dark=(0.16, 0.16, 0.16), brick_w=1.0, row_h=0.5, wet=False)
    m_wall = M.mat_granite("M_Granite_SunkenWall", base=(0.30, 0.29, 0.27), dark=(0.20, 0.195, 0.185), brick_w=1.2, row_h=0.6, wet=False)
    m_metal = M.mat_metal()
    m_glass = M.mat_glass_arch()
    m_water = M.mat_water_feature()
    m_hedge = M.mat_leaf("M_Hedge_Sunken", c1=(0.03, 0.085, 0.03), c2=(0.085, 0.20, 0.06))
    m_warm = M.mat_emit("M_SunkenStrip", (1.0, 0.72, 0.42), 6.0)

    # floor
    new_mesh("Sunken_Floor", [(x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf)], [(0, 1, 2, 3)], [m_stone], coll)
    # walls (inward facing): north, west, east, south
    wv, wf = [], []

    def wall(a, b, zt=GZ + 0.02):
        base = len(wv)
        wv.extend([(a[0], a[1], zf), (b[0], b[1], zf), (b[0], b[1], zt), (a[0], a[1], zt)])
        wf.append((base, base + 1, base + 2, base + 3))
    # inward normals: north wall faces south -> order from west to east? plane y=y1, normal -y: (x0,y1)->(x1,y1) gives edge +x, cross with +z = -y? (1,0,0)x(0,0,1)=(0,-1,0) yes.
    wall((x0, y1), (x1, y1))          # north wall
    wall((x1, y0), (x0, y0))          # south wall
    wall((x0, y0), (x0, y1))          # west wall (normal +x)
    wall((x1, y1), (x1, y0))          # east wall (normal -x)
    new_mesh("Sunken_Walls", wv, wf, [m_wall], coll)

    # reflecting pool (west half)
    px0, px1, py0, py1 = x0 + 1.2, x0 + 11.2, y0 + 2.0, y0 + 13.5
    new_mesh("Sunken_Pool_Water", [(px0, py0, zf + 0.18), (px1, py0, zf + 0.18), (px1, py1, zf + 0.18), (px0, py1, zf + 0.18)],
             [(0, 1, 2, 3)], [m_water], coll)
    # pool coping frame
    fv, ff = [], []
    for (cx, cy, sx, sy) in [((px0 + px1) / 2, py0 - 0.15, px1 - px0 + 0.6, 0.3), ((px0 + px1) / 2, py1 + 0.15, px1 - px0 + 0.6, 0.3),
                             (px0 - 0.15, (py0 + py1) / 2, 0.3, py1 - py0), (px1 + 0.15, (py0 + py1) / 2, 0.3, py1 - py0)]:
        add_box(fv, ff, cx, cy, zf, zf + 0.26, sx, sy, 0, None)
    new_mesh("Sunken_Pool_Coping", fv, ff, [M.mat_granite("M_Granite_Coping", base=(0.30, 0.30, 0.29), dark=(0.20, 0.20, 0.20), brick_w=0.9, row_h=0.45)], coll, recalc=True)

    # stair on east side: descends westward from x1 to x1-4.8, y in [-52,-45]
    sy0, sy1 = y0 + 5.5, y0 + 13.5  # -52.5..-44.5
    steps = 18
    run = 4.9; rise = (GZ - zf) / steps
    sv, sf = [], []
    for i in range(steps):
        top = GZ - (i + 1) * rise
        xa = x1 - (i + 1) * (run / steps); xb = x1
        add_box(sv, sf, (xa + xb) / 2, (sy0 + sy1) / 2, zf, top, xb - xa, sy1 - sy0, 0, None)
    new_mesh("Sunken_Stairs", sv, sf, [M.mat_granite("M_Granite_Steps", base=(0.27, 0.27, 0.27), dark=(0.16, 0.16, 0.165), brick_w=0.6, row_h=0.32)], coll, recalc=True)
    # warm LED strips under each 3rd step nosing
    lv, lf = [], []
    for i in range(2, steps, 3):
        top = GZ - (i + 1) * rise
        xa = x1 - (i + 1) * (run / steps)
        add_box(lv, lf, xa + 0.03, (sy0 + sy1) / 2, top - 0.03, top, 0.05, sy1 - sy0 - 0.5, 0, None)
    new_mesh("Sunken_StepLights", lv, lf, [m_warm], coll)

    # glass balustrade around opening (skip stair opening on east side y sy0..sy1)
    pv, pf, gv, gf = [], [], [], []
    def rail(a, b):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / 1.8)))
        for i in range(n + 1):
            px = a[0] + (b[0] - a[0]) * i / n; py = a[1] + (b[1] - a[1]) * i / n
            add_box(pv, pf, px, py, GZ, GZ + 1.12, 0.06, 0.06, 0, None)
        for i in range(n):
            xa = a[0] + (b[0] - a[0]) * i / n; ya = a[1] + (b[1] - a[1]) * i / n
            xb = a[0] + (b[0] - a[0]) * (i + 1) / n; yb = a[1] + (b[1] - a[1]) * (i + 1) / n
            base = len(gv)
            gv.extend([(xa, ya, GZ + 0.06), (xb, yb, GZ + 0.06), (xb, yb, GZ + 1.04), (xa, ya, GZ + 1.04)])
            gf.append((base, base + 1, base + 2, base + 3))
    rail((x0 + 0.05, y1 - 0.05), (x1 - 0.05, y1 - 0.05))
    rail((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05))
    rail((x0 + 0.05, y0 + 0.05), (x0 + 0.05, y1 - 0.05))
    rail((x1 - 0.05, y1 - 0.05), (x1 - 0.05, sy1 + 0.05))
    rail((x1 - 0.05, sy0 - 0.05), (x1 - 0.05, y0 + 0.05))
    new_mesh("Sunken_Rail_Posts", pv, pf, [m_metal], coll, recalc=True)
    new_mesh("Sunken_Rail_Glass", gv, gf, [m_glass], coll)
    # top handrail tubes
    rv, rf = [], []
    def handrail(a, b):
        path = [(a[0], a[1], GZ + 1.12), (b[0], b[1], GZ + 1.12)]
        from tower import tube_mesh_data
        tube_mesh_data(rv, rf, path, [0.035, 0.035], sides=8)
    handrail((x0 + 0.05, y1 - 0.05), (x1 - 0.05, y1 - 0.05)); handrail((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05))
    handrail((x0 + 0.05, y0 + 0.05), (x0 + 0.05, y1 - 0.05)); handrail((x1 - 0.05, y1 - 0.05), (x1 - 0.05, sy1 + 0.05))
    handrail((x1 - 0.05, sy0 - 0.05), (x1 - 0.05, y0 + 0.05))
    new_mesh("Sunken_Rail_Handrail", rv, rf, [M.mat_simple("M_Handrail_Brass", (0.5, 0.38, 0.18), rough=0.25, metallic=1.0)], coll)

    # vertical green wall on west side, above pool
    hv, hf = [], []
    for k in range(6):
        add_box(hv, hf, x0 + 0.28, y0 + 2.4 + k * 2.35, zf + 0.25, zf + 3.15, 0.45, 2.15, 0, None)
    new_mesh("Sunken_GreenWall", hv, hf, [m_hedge], coll, recalc=True)
    # warm uplight strips at base of green wall
    gwv, gwf = [], []
    for k in range(5):
        add_box(gwv, gwf, x0 + 0.62, y0 + 3.2 + k * 2.6, zf + 0.05, zf + 0.14, 0.08, 1.5, 0, None)
    new_mesh("Sunken_GreenWallLights", gwv, gwf, [M.mat_emit("M_SunkenWallLight", (1.0, 0.72, 0.42), 7.0)], coll)
    # submerged cyan pool lights around the rim
    plv, plf = [], []
    for (cx_, cy_, sx_, sy_) in [((px0 + px1) / 2, py0 + 0.12, px1 - px0 - 0.3, 0.06), ((px0 + px1) / 2, py1 - 0.12, px1 - px0 - 0.3, 0.06),
                                 (px0 + 0.12, (py0 + py1) / 2, 0.06, py1 - py0 - 0.3), (px1 - 0.12, (py0 + py1) / 2, 0.06, py1 - py0 - 0.3)]:
        add_box(plv, plf, cx_, cy_, zf + 0.20, zf + 0.27, sx_, sy_, 0, None)
    new_mesh("Sunken_PoolRimLights", plv, plf, [M.mat_emit("M_PoolCyan", (0.15, 0.70, 0.95), 2.2)], coll)
    # abstract golden ring sculpture standing in the pool
    scx, scy = (px0 + px1) / 2 + 1.0, (py0 + py1) / 2 - 1.0
    sv2, sf2 = [], []
    for (rr, tube_r, rot, zoff) in [(1.55, 0.07, 0.0, 1.45), (1.10, 0.06, 0.6, 1.45), (0.68, 0.055, -0.5, 1.45)]:
        path = []
        for i in range(29):
            a = 2 * math.pi * i / 28
            px_ = rr * math.cos(a); pz_ = rr * math.sin(a)
            # rotate ring around Z by rot
            path.append((scx + px_ * math.cos(rot), scy + px_ * math.sin(rot), zf + zoff + pz_))
        tube_mesh_data(sv2, sf2, path, [tube_r] * 29, sides=6)
    new_mesh("Sunken_Sculpture", sv2, sf2, [M.mat_simple("M_Sculpture_Gold", (0.72, 0.50, 0.16), rough=0.22, metallic=1.0)], coll)
    # low benches on pit floor near north wall
    bv2, bf2 = [], []
    for bx in (-31.0, -27.0, -23.0):
        add_box(bv2, bf2, bx, y1 - 1.1, zf + 0.38, zf + 0.46, 2.2, 0.55, 0, None)
        add_box(bv2, bf2, bx - 0.8, y1 - 1.1, zf, zf + 0.38, 0.14, 0.45, 0, None)
        add_box(bv2, bf2, bx + 0.8, y1 - 1.1, zf, zf + 0.38, 0.14, 0.45, 0, None)
    new_mesh("Sunken_Benches", bv2, bf2, [M.mat_simple("M_SunkenBench", (0.28, 0.19, 0.10), rough=0.5)], coll, recalc=True)
    # planter edge + strip light along pool
    lv2, lf2 = [], []
    add_box(lv2, lf2, (px0 + px1) / 2, py1 + 0.42, zf + 0.1, zf + 0.2, px1 - px0, 0.08, 0, None)
    new_mesh("Sunken_PoolLight", lv2, lf2, [M.mat_emit("M_SunkenPoolLight", (0.4, 0.75, 1.0), 4.0)], coll)

    # small sign totem at NE corner of the opening
    sx, sy = x1 + 0.9, y1 + 0.9
    verts = [(sx - 0.5, sy - 0.08, GZ), (sx + 0.5, sy - 0.08, GZ), (sx + 0.5, sy - 0.08, GZ + 2.6), (sx - 0.5, sy - 0.08, GZ + 2.6)]
    new_mesh("Sunken_SignTotem", verts, [(0, 1, 2, 3)], [M.mat_tex_emit("M_Tex_sunken", "sign_sunken.png", 1.4)], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])


def build_west_lawn(coll):
    """Landscaped auxiliary plaza (former Erqi Hotel site) on the west side."""
    cx, cy = -104.0, -40.0
    hw, hh = 33.0, 24.0
    r = 9.0
    pts = []
    for (sx, sy, a0) in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)]:
        ccx, ccy = cx + sx * (hw - r), cy + sy * (hh - r)
        for k in range(7):
            a = math.radians(a0 + k * 15)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0:
        pts = list(reversed(pts))
    z = GZ + 0.006
    new_mesh("WestPlaza_Lawn", [(x, y, z) for x, y in pts], [tuple(range(len(pts)))], [M.mat_grass()], coll)
    # stone edging ribbon around lawn
    ev, ef, euv = [], [], []
    ribbon_data(ev, ef, euv, pts + [pts[0]], 0.55, z + 0.004, u_start=0)
    new_mesh("WestPlaza_LawnEdge", ev, ef, [M.mat_granite("M_Granite_Curb", base=(0.26, 0.26, 0.25), dark=(0.17, 0.17, 0.17), brick_w=0.9, row_h=0.45, wet=False)], coll, face_uvs=euv)
    # crossing paths
    pv, pf, puv = [], [], []
    ribbon_data(pv, pf, puv, [(cx, cy - hh - 3), (cx, cy + hh + 3)], 3.2, z + 0.01, u_start=0)
    ribbon_data(pv, pf, puv, [(cx - hw - 3, cy), (cx + hw + 3, cy)], 3.2, z + 0.011, u_start=20)
    ribbon_data(pv, pf, puv, [(cx - hw * 0.8, cy - hh * 0.8), (cx + hw * 0.8, cy + hh * 0.8)], 2.4, z + 0.012, u_start=40)
    new_mesh("WestPlaza_Paths", pv, pf, [M.mat_granite("M_Granite_Path", base=(0.20, 0.205, 0.21), dark=(0.13, 0.135, 0.14), brick_w=0.8, row_h=0.4)], coll, face_uvs=puv)
    # circular central node
    cv = [(cx, cy, z + 0.016)] + [(cx + 5.2 * math.cos(2 * math.pi * i / 32), cy + 5.2 * math.sin(2 * math.pi * i / 32), z + 0.016) for i in range(32)]
    new_mesh("WestPlaza_Node", cv, [(0, 1 + i, 1 + (i + 1) % 32) for i in range(32)], [M.mat_granite("M_Granite_Node", base=(0.30, 0.29, 0.27), dark=(0.20, 0.195, 0.185), brick_w=0.6, row_h=0.6)], coll)


def build_ground_system():
    coll = bpy.data.collections.new("Ground_Roads_Plaza")
    bpy.context.scene.collection.children.link(coll)
    osm = load_osm()
    build_ground(coll)
    build_roads(coll, osm)
    build_plaza(coll)
    build_puddles(coll)
    build_sunken_plaza(coll)
    build_west_lawn(coll)
    print("ground system built, objects:", len(coll.objects))
    return coll, osm
