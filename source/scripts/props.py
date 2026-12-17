"""Street life & landscape: trees, hedges, lamps, cars, buses, pedestrians, benches, bollards, signage."""
import bpy, math, random
from mathutils import Vector
import materials as M
from tower import new_mesh, add_box, tube_mesh_data
from city_ground import GZ, PLAZA, point_in_poly, SUNKEN
import city_buildings as CB

rnd_global = random.Random(20261217)


# ------------------------------------------------------------------ generic primitives
def add_blob(verts, faces, fmat, cx, cy, cz, rx, ry, rz, seed=0, seg_u=8, seg_v=5, mat=0):
    rnd = random.Random(seed)
    p = [rnd.uniform(0, 6.28) for _ in range(6)]
    base = len(verts)
    # poles
    verts.append((cx, cy, cz + rz * 0.98)); verts.append((cx, cy, cz - rz * 0.98))
    for j in range(1, seg_v):
        lat = -math.pi / 2 + math.pi * j / seg_v
        cl, sl = math.cos(lat), math.sin(lat)
        for i in range(seg_u):
            lon = 2 * math.pi * i / seg_u
            rad = 1.0 + 0.16 * math.sin(3 * lon + p[0]) * math.cos(2 * lat + p[1]) + 0.10 * math.sin(5 * lon + p[2]) * math.sin(3 * lat + p[3]) + 0.06 * math.sin(2 * lon + p[4])
            x = cx + rx * rad * cl * math.cos(lon)
            y = cy + ry * rad * cl * math.sin(lon)
            z = cz + rz * rad * sl
            verts.append((x, y, z))
    top = base; bot = base + 1
    ring0 = base + 2
    for i in range(seg_u):
        i2 = (i + 1) % seg_u
        faces.append((top, ring0 + i, ring0 + i2)); fmat.append(mat)
        faces.append((bot, ring0 + (seg_v - 2) * seg_u + i2, ring0 + (seg_v - 2) * seg_u + i)); fmat.append(mat)
    for j in range(seg_v - 2):
        r0 = ring0 + j * seg_u; r1 = r0 + seg_u
        for i in range(seg_u):
            i2 = (i + 1) % seg_u
            faces.append((r0 + i, r1 + i, r1 + i2, r0 + i2)); fmat.append(mat)


def add_cyl(verts, faces, fmat, cx, cy, cz, r, h, sides=10, mat=0, axis="z", r_top=None, caps=True):
    rt = r if r_top is None else r_top
    base = len(verts)
    for k, (rr, off) in enumerate([(r, -h / 2), (rt, h / 2)]):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            if axis == "z":
                verts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), cz + off))
            elif axis == "x":
                verts.append((cx + off, cy + rr * math.cos(a), cz + rr * math.sin(a)))
            else:
                verts.append((cx + rr * math.cos(a), cy + off, cz + rr * math.sin(a)))
    for i in range(sides):
        i2 = (i + 1) % sides
        faces.append((base + i, base + i2, base + sides + i2, base + sides + i)); fmat.append(mat)
    if caps:
        faces.append(tuple(base + i for i in reversed(range(sides)))); fmat.append(mat)
        faces.append(tuple(base + sides + i for i in range(sides))); fmat.append(mat)


def add_beveled_box(verts, faces, fmat, cx, cy, cz, sx, sy, sz, b, mat=0):
    half = (sx / 2, sy / 2, sz / 2)
    b = min(b, min(half) * 0.48)
    idx = {}
    def vid(a, s, c1, c2):
        key = (a, s, c1, c2)
        if key in idx:
            return idx[key]
        others = [k for k in range(3) if k != a]
        co = [0, 0, 0]
        co[a] = s * half[a]
        co[others[0]] = c1 * (half[others[0]] - b)
        co[others[1]] = c2 * (half[others[1]] - b)
        idx[key] = len(verts)
        verts.append((cx + co[0], cy + co[1], cz + co[2]))
        return idx[key]
    # faces
    for a in range(3):
        for s in (-1, 1):
            faces.append((vid(a, s, -1, -1), vid(a, s, 1, -1), vid(a, s, 1, 1), vid(a, s, -1, 1))); fmat.append(mat)
    # edge bevels
    for a in range(3):
        for bb in range(a + 1, 3):
            c = 3 - a - bb
            for sa in (-1, 1):
                for sb in (-1, 1):
                    v0 = vid(a, sa, sb, -1); v1 = vid(a, sa, sb, 1)
                    v2 = vid(bb, sb, sa, 1); v3 = vid(bb, sb, sa, -1)
                    faces.append((v0, v1, v2, v3)); fmat.append(mat)
    # corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                faces.append((vid(0, sx, sy, sz), vid(1, sy, sx, sz), vid(2, sz, sx, sy))); fmat.append(mat)


def collides_building(x, y, margin=1.5):
    for b in CB.BUILDINGS:
        pts = b["pts"]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if x < min(xs) - margin or x > max(xs) + margin or y < min(ys) - margin or y > max(ys) + margin:
            continue
        if point_in_poly(x, y, pts) or point_in_poly(x + margin, y, pts) or point_in_poly(x - margin, y, pts) or point_in_poly(x, y + margin, pts) or point_in_poly(x, y - margin, pts):
            return True
    return False


def near_plaza(x, y, margin=0):
    return point_in_poly(x, y, PLAZA)


# ------------------------------------------------------------------ trees
def build_pine(name, x, y, scale, coll, z=GZ, seed=1, mat=None, linked_mesh=None):
    rnd = random.Random(seed)
    if linked_mesh is not None:
        ob = bpy.data.objects.new(name, linked_mesh); coll.objects.link(ob)
        ob.location = (x, y, z); ob.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); ob.scale = (scale, scale, scale)
        return ob
    verts, faces, fmat = [], [], []
    # trunk
    add_cyl(verts, faces, fmat, 0, 0, 2.2, 0.24, 4.4, sides=8, mat=1, r_top=0.14)
    # broad, irregular cedar-like canopy with layered horizontal boughs
    tiers = [(3.6, 2.55, 0.72, 5), (4.6, 3.0, 0.80, 6), (5.7, 2.8, 0.78, 6), (6.8, 2.35, 0.74, 5), (7.8, 1.8, 0.70, 5), (8.8, 1.15, 0.64, 4), (9.6, 0.55, 0.58, 3)]
    for ti, (zz, rad, rz, cnt) in enumerate(tiers):
        for k in range(cnt):
            a = 2 * math.pi * k / cnt + ti * 0.83 + rnd.uniform(-0.35, 0.35)
            rr = rad * rnd.uniform(0.42, 0.95)
            bx = rr * math.cos(a); by = rr * math.sin(a); bz = zz + rnd.uniform(-0.35, 0.3) - rr * 0.10
            br = rad * rnd.uniform(0.52, 0.82)
            add_blob(verts, faces, fmat, bx, by, bz, br * 1.05, br * rnd.uniform(0.82, 1.08), rz * rnd.uniform(0.8, 1.15), seed=seed * 100 + ti * 10 + k, seg_u=8, seg_v=5, mat=0)
    add_blob(verts, faces, fmat, 0, 0, 10.2, 0.58, 0.58, 0.68, seed=seed * 7, seg_u=7, seg_v=5, mat=0)
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in [mat or M.mat_leaf(), M.mat_trunk()]:
        me.materials.append(m)
    for p, mi in zip(me.polygons, fmat):
        p.material_index = mi; p.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ob.location = (x, y, z); ob.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); ob.scale = (scale, scale, scale)
    return ob


def build_plane_tree_template(seed, leaf_mat):
    rnd = random.Random(seed)
    verts, faces, fmat = [], [], []
    add_cyl(verts, faces, fmat, 0, 0, 2.9, 0.25, 5.8, sides=8, mat=1, r_top=0.15)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3 + rnd.uniform(-0.2, 0.2)
        add_cyl(verts, faces, fmat, 0.6 * math.cos(a), 0.6 * math.sin(a), 6.0, 0.11, 2.1, sides=6, mat=1, r_top=0.055)
    # dense irregular crown built from many small foliage masses (golden-angle distribution)
    blobs = []
    for k in range(34):
        ga = 2.399963 * k
        rr = 2.35 * math.sqrt((k + 0.5) / 34.0) * rnd.uniform(0.78, 1.08)
        bx = rr * math.cos(ga); by = rr * math.sin(ga) * 0.92
        bz = 8.35 + rnd.uniform(-1.25, 1.35) * (1.0 - 0.28 * rr / 2.35)
        br = rnd.uniform(0.78, 1.18)
        blobs.append((bx, by, bz, br * rnd.uniform(0.95, 1.2), br * rnd.uniform(0.9, 1.15), br * rnd.uniform(0.75, 1.05), k))
    blobs += [(0, 0, 9.9, 1.25, 1.25, 0.95, 50), (0, 0, 6.9, 1.35, 1.3, 0.95, 51)]
    for (bx, by, bz, rx, ry, rz, sd) in blobs:
        add_blob(verts, faces, fmat, bx, by, bz, rx, ry, rz, seed=seed * 31 + sd, seg_u=8, seg_v=4, mat=0)
    me = bpy.data.meshes.new(f"TreePlane_{seed}")
    me.from_pydata(verts, [], faces); me.update()
    for m in [leaf_mat, M.mat_trunk()]:
        me.materials.append(m)
    for p, mi in zip(me.polygons, fmat):
        p.material_index = mi; p.use_smooth = True
    return me


def build_hedge_row(name, pts, coll, z=GZ, r=0.72, mat=None, seed=0, step=0.75):
    rnd = random.Random(seed)
    mat = mat or M.mat_leaf("M_Hedge", c1=(0.018, 0.055, 0.022), c2=(0.055, 0.12, 0.04))
    verts, faces, fmat = [], [], []
    idx = 0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / step))
        for k in range(n + 1):
            px = ax + (bx - ax) * k / n; py = ay + (by - ay) * k / n
            rr = r * rnd.uniform(0.85, 1.12)
            add_blob(verts, faces, fmat, px, py, z + rr * 0.78, rr * 1.05, rr * 0.9, rr * 0.85, seed=seed * 13 + idx, seg_u=7, seg_v=4, mat=0)
            idx += 1
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ lamps
def build_lamp(coll, name, x, y, rot_deg=0.0, double=True, h=9.5, real_light=False, energy=600, color=(1.0, 0.76, 0.48)):
    m_metal = M.mat_metal()
    m_emit = M.mat_emit("M_LampLED", (1.0, 0.82, 0.58), 35.0)
    verts, faces, fmat = [], [], []
    add_cyl(verts, faces, fmat, 0, 0, 0.35, 0.24, 0.7, sides=10, mat=0, r_top=0.16)
    add_cyl(verts, faces, fmat, 0, 0, h / 2 + 0.35, 0.11, h - 0.7, sides=10, mat=0, r_top=0.075)
    arms = [0.0] if not double else [0.0, math.pi]
    for a in arms:
        ca, sa = math.cos(a), math.sin(a)
        # arm as 3-segment polyline tube
        path = [(0, 0, h - 0.2), (0.5 * ca, 0.5 * sa, h + 0.35), (1.35 * ca, 1.35 * sa, h + 0.5), (1.9 * ca, 1.9 * sa, h + 0.42)]
        b = len(verts)
        tube_mesh_data(verts, faces, path, [0.07, 0.065, 0.06, 0.055], sides=6)
        fmat.extend([0] * (len(faces) - len(fmat)))
        # LED head
        add_box(verts, faces, 2.05 * ca, 2.05 * sa, h + 0.36, h + 0.46, 0.85 if abs(ca) > 0.5 else 0.34, 0.34 if abs(ca) > 0.5 else 0.85, 1, fmat, 1)
    # pole accent light strip
    add_box(verts, faces, 0, -0.11, 3.2, 7.2, 0.045, 0.04, 1, fmat, 1)
    ob = new_mesh(name, verts, faces, [m_metal, m_emit], coll, face_mats=fmat, recalc=False)
    ob.location = (x, y, GZ); ob.rotation_euler = (0, 0, math.radians(rot_deg))
    if real_light:
        ld = bpy.data.lights.new(name + "_L", "POINT"); ld.energy = energy; ld.color = color; ld.shadow_soft_size = 0.5
        lo = bpy.data.objects.new(name + "_L", ld); lo.location = (x, y, GZ + h - 0.2); coll.objects.link(lo)
    return ob


# ------------------------------------------------------------------ vehicles
CAR_COLORS = [(0.72, 0.72, 0.72), (0.03, 0.035, 0.04), (0.32, 0.34, 0.36), (0.10, 0.13, 0.20), (0.20, 0.035, 0.04),
              (0.80, 0.80, 0.78), (0.12, 0.12, 0.13), (0.20, 0.26, 0.30), (0.50, 0.50, 0.52), (0.06, 0.25, 0.16)]


def build_car(coll, name, x, y, heading_deg, color_idx=0, z=0.03, taxi=False, scale=1.0):
    paint_col = CAR_COLORS[color_idx % len(CAR_COLORS)]
    if taxi:
        paint_col = (0.05, 0.34, 0.20)
    m_paint = M.mat_simple(f"M_CarPaint_{color_idx}_{'taxi' if taxi else ''}", paint_col, rough=0.16, metallic=0.55, coat=1.0, coat_rough=0.03)
    m_glass = M.mat_simple("M_CarGlass", (0.012, 0.016, 0.022), rough=0.04, metallic=0.4, coat=1.0, coat_rough=0.02)
    m_tire = M.mat_simple("M_Tire", (0.012, 0.012, 0.013), rough=0.75)
    m_white = M.mat_emit("M_Headlight", (1.0, 0.93, 0.82), 22.0)
    m_red = M.mat_emit("M_Taillight", (1.0, 0.04, 0.02), 14.0)
    m_plate = M.mat_simple("M_PlateBlue", (0.02, 0.10, 0.42), rough=0.4, emission=(0.02, 0.08, 0.3), emission_strength=0.2)
    m_chrome = M.mat_simple("M_Chrome", (0.6, 0.62, 0.64), rough=0.18, metallic=1.0)
    m_taxi = M.mat_emit("M_TaxiSign", (1.0, 0.75, 0.25), 5.0)
    mats = [m_paint, m_glass, m_tire, m_white, m_red, m_plate, m_chrome, m_taxi]
    verts, faces, fmat = [], [], []
    # main body
    add_beveled_box(verts, faces, fmat, 0, 0, 0.62, 1.84, 4.55, 0.60, 0.18, 0)
    # hood & trunk subtle slope blocks
    add_beveled_box(verts, faces, fmat, 0, 1.45, 0.93, 1.62, 1.45, 0.10, 0.05, 0)
    add_beveled_box(verts, faces, fmat, 0, -1.55, 0.94, 1.62, 1.15, 0.10, 0.05, 0)
    # lower skirt
    add_beveled_box(verts, faces, fmat, 0, 0, 0.34, 1.88, 4.50, 0.20, 0.06, 6)
    # cabin glass
    add_beveled_box(verts, faces, fmat, 0, -0.12, 1.18, 1.60, 2.72, 0.66, 0.28, 1)
    # roof
    add_beveled_box(verts, faces, fmat, 0, -0.20, 1.53, 1.36, 1.82, 0.08, 0.03, 0)
    # pillars (paint) at 4 corners of cabin
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_beveled_box(verts, faces, fmat, sx * 0.77, -0.12 + sy * 1.18, 1.20, 0.075, 0.16, 0.64, 0.03, 0)
    # wheels
    for sx in (-0.86, 0.86):
        for sy in (-1.42, 1.42):
            add_cyl(verts, faces, fmat, sx, sy, 0.35, 0.35, 0.26, sides=14, mat=2, axis="x")
            add_cyl(verts, faces, fmat, sx * 1.01, sy, 0.35, 0.20, 0.04, sides=10, mat=6, axis="x")
    # headlights / taillights / plates
    for sx in (-0.58, 0.58):
        add_box(verts, faces, sx, 2.275, 0.66, 0.80, 0.38, 0.05, 3, fmat, 3)
        add_box(verts, faces, sx, -2.275, 0.72, 0.85, 0.42, 0.05, 4, fmat, 4)
    add_box(verts, faces, 0, -2.29, 0.48, 0.62, 0.46, 0.03, 5, fmat, 5)
    add_box(verts, faces, 0, 2.29, 0.48, 0.62, 0.46, 0.03, 5, fmat, 5)
    # mirrors
    for sx in (-0.96, 0.96):
        add_box(verts, faces, sx, 0.72, 1.06, 1.16, 0.16, 0.12, 0, fmat, 0)
    if taxi:
        add_box(verts, faces, 0, -0.2, 1.54, 1.74, 0.62, 0.22, 7, fmat, 7)
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fmat, recalc=True)
    ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(heading_deg)); ob.scale = (scale, scale, scale)
    return ob


def build_bus(coll, name, x, y, heading_deg, route="6路 二七广场", color=(0.05, 0.42, 0.24)):
    m_body = M.mat_simple(f"M_BusPaint_{name}", color, rough=0.25, metallic=0.3, coat=0.8)
    m_white = M.mat_simple("M_BusWhite", (0.75, 0.77, 0.78), rough=0.3)
    m_glass = M.mat_simple("M_CarGlass", (0.012, 0.016, 0.022), rough=0.04, metallic=0.4, coat=1.0, coat_rough=0.02)
    m_lit = M.mat_emit("M_BusInterior", (1.0, 0.78, 0.5), 4.0)
    m_tire = M.mat_simple("M_Tire", (0.012, 0.012, 0.013), rough=0.75)
    m_white_l = M.mat_emit("M_Headlight", (1.0, 0.93, 0.82), 22.0)
    m_red = M.mat_emit("M_Taillight", (1.0, 0.04, 0.02), 14.0)
    m_sign = M.mat_emit("M_BusSign", (1.0, 0.45, 0.08), 6.0)
    mats = [m_body, m_white, m_glass, m_lit, m_tire, m_white_l, m_red, m_sign]
    verts, faces, fmat = [], [], []
    add_beveled_box(verts, faces, fmat, 0, 0, 1.75, 2.5, 11.6, 2.7, 0.18, 0)
    # lower white skirt
    add_beveled_box(verts, faces, fmat, 0, 0, 0.75, 2.52, 11.62, 0.55, 0.08, 1)
    # side window band (lit) slightly proud
    for sx in (-1.262, 1.262):
        add_box(verts, faces, sx, 0.3, 1.72, 2.55, 0.02, 10.2, 3, fmat, 3)
    # windscreen front & back
    add_box(verts, faces, 0, 5.81, 1.55, 2.62, 2.15, 0.03, 2, fmat, 2)
    add_box(verts, faces, 0, -5.81, 1.75, 2.62, 2.1, 0.03, 2, fmat, 2)
    # route display
    add_box(verts, faces, 0, 5.84, 2.66, 2.92, 1.7, 0.04, 7, fmat, 7)
    # roof AC
    add_beveled_box(verts, faces, fmat, 0, -0.6, 3.22, 1.9, 3.2, 0.28, 0.08, 1)
    # wheels
    for sx in (-1.2, 1.2):
        for sy in (-3.6, 3.5):
            add_cyl(verts, faces, fmat, sx, sy, 0.52, 0.52, 0.32, sides=14, mat=4, axis="x")
    # lights
    for sx in (-0.85, 0.85):
        add_box(verts, faces, sx, 5.82, 0.72, 0.9, 0.4, 0.05, 5, fmat, 5)
        add_box(verts, faces, sx, -5.82, 0.9, 1.08, 0.36, 0.05, 6, fmat, 6)
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fmat, recalc=True)
    ob.location = (x, y, 0.03); ob.rotation_euler = (0, 0, math.radians(heading_deg))
    return ob


# ------------------------------------------------------------------ people
SKIN = [(0.62, 0.46, 0.36), (0.55, 0.40, 0.31), (0.68, 0.52, 0.42)]
COATS = [(0.03, 0.03, 0.035), (0.08, 0.10, 0.16), (0.14, 0.14, 0.15), (0.32, 0.28, 0.22), (0.45, 0.10, 0.09), (0.75, 0.72, 0.65),
         (0.12, 0.22, 0.20), (0.20, 0.25, 0.38), (0.50, 0.40, 0.12), (0.30, 0.08, 0.18), (0.60, 0.30, 0.12), (0.10, 0.30, 0.42)]
UMB = [(0.02, 0.02, 0.025), (0.03, 0.05, 0.12), (0.55, 0.06, 0.06), (0.70, 0.55, 0.08), (0.75, 0.75, 0.78), (0.06, 0.25, 0.30), (0.5, 0.1, 0.3)]


def build_person(coll, name, x, y, rot_deg=0.0, height=1.68, coat_idx=0, umbrella=None, z=GZ, seed=0, bag=False):
    rnd = random.Random(seed * 7919 + int(x * 13) + int(y * 7))
    coat_col = COATS[coat_idx % len(COATS)]
    if umbrella == "yellow":
        coat_col = (0.80, 0.62, 0.10)
    m_coat = M.mat_simple(f"M_Coat_{coat_idx % len(COATS)}", coat_col, rough=0.8)
    m_pants = M.mat_simple(f"M_Pants_{seed % 4}", [(0.03, 0.03, 0.04), (0.08, 0.10, 0.14), (0.15, 0.14, 0.13), (0.22, 0.22, 0.24)][seed % 4], rough=0.85)
    m_skin = M.mat_simple(f"M_Skin_{seed % 3}", SKIN[seed % 3], rough=0.65)
    m_hair = M.mat_simple("M_Hair", (0.015, 0.012, 0.01), rough=0.7)
    ucol = UMB[(seed + 3) % len(UMB)] if umbrella == "normal" else ((0.85, 0.65, 0.1) if umbrella == "yellow" else (0.02, 0.02, 0.02))
    m_umb = M.mat_simple(f"M_Umbrella_{umbrella}_{(seed + 3) % len(UMB)}", ucol, rough=0.4, coat=0.4)
    mats = [m_coat, m_pants, m_skin, m_hair, m_umb]
    verts, faces, fmat = [], [], []
    s = height / 1.68
    # legs
    for sx in (-0.095, 0.095):
        add_cyl(verts, faces, fmat, sx * s, 0, 0.42 * s, 0.075 * s, 0.84 * s, sides=8, mat=1, r_top=0.085 * s)
    # shoes
    for sx in (-0.095, 0.095):
        add_box(verts, faces, sx * s, 0.04 * s, 0.0, 0.09 * s, 0.11 * s, 0.27 * s, 1, fmat, 1)
    # coat / torso (tapered)
    add_cyl(verts, faces, fmat, 0, 0, 1.08 * s, 0.20 * s, 0.68 * s, sides=10, mat=0, r_top=0.235 * s)
    # shoulders
    add_cyl(verts, faces, fmat, 0, 0, 1.42 * s, 0.245 * s, 0.12 * s, sides=10, mat=0, r_top=0.20 * s)
    # arms
    for sx in (-0.255, 0.255):
        add_cyl(verts, faces, fmat, sx * s, 0.01 * s, 1.14 * s, 0.065 * s, 0.62 * s, sides=7, mat=0, r_top=0.075 * s)
    # neck + head
    add_cyl(verts, faces, fmat, 0, 0, 1.53 * s, 0.055 * s, 0.10 * s, sides=8, mat=2)
    add_blob(verts, faces, fmat, 0, 0.01 * s, 1.63 * s, 0.105 * s, 0.11 * s, 0.13 * s, seed=seed, seg_u=8, seg_v=5, mat=2)
    # hair cap
    add_blob(verts, faces, fmat, 0, -0.015 * s, 1.685 * s, 0.112 * s, 0.115 * s, 0.085 * s, seed=seed + 5, seg_u=8, seg_v=4, mat=3)
    if bag:
        add_box(verts, faces, 0.30 * s, -0.02, 0.82 * s, 1.08 * s, 0.10 * s, 0.30 * s, 1, fmat, 1)
    # umbrella
    if umbrella:
        hz = 2.02 * s
        add_cyl(verts, faces, fmat, 0.22 * s, 0.06 * s, (1.08 * s + hz) / 2, 0.012 * s, hz - 1.08 * s, sides=6, mat=4)
        # canopy: 8-segment shallow cone with downward ribs
        seg = 10; R = 0.56 * s
        top = len(verts); verts.append((0.22 * s, 0.06 * s, hz + 0.22 * s))
        for ring_r, ring_z in [(R * 0.55, hz + 0.13 * s), (R, hz - 0.04 * s)]:
            for i in range(seg):
                a = 2 * math.pi * i / seg
                verts.append((0.22 * s + ring_r * math.cos(a), 0.06 * s + ring_r * math.sin(a), ring_z))
        for i in range(seg):
            i2 = (i + 1) % seg
            faces.append((top, top + 1 + i, top + 1 + i2)); fmat.append(4)
            faces.append((top + 1 + i, top + 1 + seg + i, top + 1 + seg + i2, top + 1 + i2)); fmat.append(4)
        # underside ring (so canopy has thickness)
        bot = len(verts); verts.append((0.22 * s, 0.06 * s, hz + 0.17 * s))
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((0.22 * s + R * math.cos(a), 0.06 * s + R * math.sin(a), hz - 0.06 * s))
        for i in range(seg):
            i2 = (i + 1) % seg
            faces.append((bot, bot + 1 + i2, bot + 1 + i)); fmat.append(4)
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fmat, recalc=True)
    for p in ob.data.polygons:
        if p.material_index == 0:
            p.use_smooth = True
    ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(rot_deg))
    return ob


# ------------------------------------------------------------------ benches, bins, bollards, bikes
def build_bench(coll, name, x, y, rot_deg=0.0):
    m_wood = M.mat_simple("M_BenchWood", (0.16, 0.09, 0.045), rough=0.55)
    m_metal = M.mat_metal()
    verts, faces, fmat = [], [], []
    for k in range(4):
        add_box(verts, faces, 0, -0.18 + k * 0.12, 0.42, 0.47, 1.9, 0.09, 0, fmat, 0)
    for k in range(3):
        add_box(verts, faces, 0, -0.27, 0.55 + k * 0.14, 0.62 + k * 0.14, 1.9, 0.05, 0, fmat, 0)
    for sx in (-0.75, 0.75):
        add_box(verts, faces, sx, 0, 0.0, 0.42, 0.07, 0.50, 1, fmat, 1)
        add_box(verts, faces, sx, -0.27, 0.42, 0.95, 0.07, 0.07, 1, fmat, 1)
    ob = new_mesh(name, verts, faces, [m_wood, m_metal], coll, face_mats=fmat, recalc=True)
    ob.location = (x, y, GZ); ob.rotation_euler = (0, 0, math.radians(rot_deg))
    return ob


def build_bin(coll, name, x, y):
    m_body = M.mat_simple("M_BinBody", (0.06, 0.10, 0.08), rough=0.5, metallic=0.4)
    verts, faces, fmat = [], [], []
    add_cyl(verts, faces, fmat, 0, 0, 0.45, 0.28, 0.9, sides=10, mat=0, r_top=0.32)
    add_cyl(verts, faces, fmat, 0, 0, 0.93, 0.34, 0.08, sides=10, mat=0)
    ob = new_mesh(name, verts, faces, [m_body], coll, face_mats=fmat, recalc=True)
    ob.location = (x, y, GZ)
    return ob


def build_bollards(coll, name, pts, mat=None, r=0.16, h=0.85):
    mat = mat or M.mat_simple("M_Bollard_Stone", (0.36, 0.36, 0.35), rough=0.6)
    verts, faces, fmat = [], [], []
    for (x, y) in pts:
        add_cyl(verts, faces, fmat, x, y, GZ + h / 2, r, h, sides=10, mat=0, r_top=r * 0.82)
        add_blob(verts, faces, fmat, x, y, GZ + h + 0.04, r * 0.9, r * 0.9, r * 0.55, seed=int(x * 7 + y * 3), seg_u=8, seg_v=4, mat=0)
    return new_mesh(name, verts, faces, [mat], coll, face_mats=fmat)


def build_scooter(coll, name, x, y, rot_deg, color_idx=0):
    cols = [(0.7, 0.1, 0.1), (0.1, 0.3, 0.65), (0.75, 0.75, 0.75), (0.1, 0.1, 0.1), (0.2, 0.55, 0.3), (0.8, 0.6, 0.1)]
    m_body = M.mat_simple(f"M_Scooter_{color_idx}", cols[color_idx % len(cols)], rough=0.3, coat=0.8)
    m_dark = M.mat_simple("M_Tire", (0.012, 0.012, 0.013), rough=0.75)
    verts, faces, fmat = [], [], []
    add_cyl(verts, faces, fmat, 0, -0.55, 0.26, 0.26, 0.10, sides=12, mat=1, axis="x")
    add_cyl(verts, faces, fmat, 0, 0.55, 0.26, 0.26, 0.10, sides=12, mat=1, axis="x")
    add_beveled_box(verts, faces, fmat, 0, -0.1, 0.52, 0.30, 0.95, 0.22, 0.06, 0)
    add_box(verts, faces, 0, -0.3, 0.63, 0.74, 0.28, 0.55, 1, fmat, 1)  # seat
    add_box(verts, faces, 0, 0.48, 0.45, 1.08, 0.08, 0.08, 0, fmat, 0)  # stem (thin box)
    add_box(verts, faces, 0, 0.48, 1.05, 1.11, 0.62, 0.06, 1, fmat, 1)  # handlebar
    add_box(verts, faces, 0, 0.55, 0.62, 0.92, 0.34, 0.12, 0, fmat, 0)  # front shield
    ob = new_mesh(name, verts, faces, [m_body, m_dark], coll, face_mats=fmat, recalc=True)
    ob.location = (x, y, GZ); ob.rotation_euler = (0, 0, math.radians(rot_deg))
    return ob


def build_guardrail(coll, name, p0, p1, segments=None, mat=None):
    mat = mat or M.mat_metal()
    x0, y0 = p0; x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    n = segments or max(1, int(L / 2.2))
    verts, faces, fmat = [], [], []
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    for i in range(n + 1):
        px, py = x0 + ux * L * i / n, y0 + uy * L * i / n
        add_cyl(verts, faces, fmat, px, py, GZ + 0.55, 0.035, 1.1, sides=6, mat=0)
    for zz in (0.45, 0.85):
        b = len(verts)
        nx, ny = -uy, ux
        w = 0.03
        verts += [(x0 - nx * w, y0 - ny * w, GZ + zz), (x1 - nx * w, y1 - ny * w, GZ + zz), (x1 - nx * w, y1 - ny * w, GZ + zz + 0.05), (x0 - nx * w, y0 - ny * w, GZ + zz + 0.05)]
        faces.append((b, b + 1, b + 2, b + 3)); fmat.append(0)
    return new_mesh(name, verts, faces, [mat], coll, face_mats=fmat)


# ------------------------------------------------------------------ master build
def build_props():
    coll = bpy.data.collections.new("Street_Props")
    bpy.context.scene.collection.children.link(coll)
    rnd = random.Random(2026)

    # ---------------- hero pines around the tower
    pine_pos = [(-11.5, -16.5, 1.18), (11.8, -16.2, 1.12), (-16.8, -6.5, 1.0), (17.2, -4.0, 0.95), (-13.5, 9.0, 0.92),
                (13.8, 9.5, 0.95), (-23.0, -22.5, 0.9), (23.5, -21.0, 0.86), (-28.5, -9.0, 0.8), (29.0, -10.0, 0.8)]
    for i, (x, y, s) in enumerate(pine_pos):
        build_pine(f"Pine_Hero_{i:02d}", x, y, s, coll, seed=10 + i, mat=M.mat_leaf("M_Pine", c1=(0.010, 0.030, 0.016), c2=(0.035, 0.075, 0.035)))

    # ---------------- street tree templates (instanced)
    leaf_green = M.mat_leaf("M_Tree_Green", c1=(0.018, 0.052, 0.026), c2=(0.062, 0.115, 0.045))
    leaf_autumn = M.mat_leaf("M_Tree_Autumn", c1=(0.036, 0.05, 0.02), c2=(0.105, 0.11, 0.038))
    tpl = [build_plane_tree_template(1, leaf_green), build_plane_tree_template(2, leaf_green), build_plane_tree_template(3, leaf_autumn), build_plane_tree_template(4, leaf_autumn)]

    def place_tree(x, y, scale=1.0, variant=None, z=GZ, force=False):
        if not force and (collides_building(x, y, 2.2) or point_in_poly(x, y, PLAZA)):
            return None
        # keep clear of tower core
        if math.hypot(x, y) < 26:
            return None
        v = variant if variant is not None else rnd.randrange(4)
        ob = bpy.data.objects.new(f"Tree_{len(coll.objects):04d}", tpl[v]); coll.objects.link(ob)
        ob.location = (x, y, z); ob.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); ob.scale = (scale, scale, scale)
        return ob

    # plaza edge & west auxiliary plaza trees
    for (x, y, s) in [(-44, -34, 1.0), (-44, -52, 0.95), (-44, -72, 1.0), (44.5, -40, 0.95), (44.5, -58, 1.0), (44.5, -78, 0.95),
                      (-62, -62, 1.05), (-78, -40, 1.0), (-96, -60, 1.05), (-114, -40, 1.0), (-132, -58, 0.95), (-144, -28, 0.95),
                      (-84, -20, 0.95), (-112, -20, 0.9), (-66, -28, 0.9), (-34, -78, 0.95), (-43, -86, 0.85), (41, -88, 0.82)]:
        place_tree(x, y, s * 0.9, variant=(0 if y < -75 else None), force=True)
    # west auxiliary plaza lawn trees & ornamental plantings
    for (x, y, s) in [(-86, -52, 0.85), (-102, -56, 0.8), (-121, -52, 0.85), (-128, -30, 0.8), (-112, -24, 0.82), (-92, -26, 0.8),
                      (-77, -36, 0.78), (-101, -39.5, 0.72), (-119, -39, 0.75)]:
        place_tree(x, y, s, variant=0, force=True)
    # trees in the sunken garden (north strip)
    for (x, y) in [(-32, -37.6), (-24.5, -37.4)]:
        place_tree(x, y, 0.62, variant=0, z=-3.3, force=True)

    # Dehua street ornamental trees in planters (single alternating row, inside 13.6 m street)
    for k, y in enumerate([-136, -188, -216, -246, -280, -316, -358, -402, -448, -496, -546, -598, -652, -708, -766, -824, -880]):
        x = 18.9 if k % 2 == 0 else 29.1
        place_tree(x, y, 0.62, variant=0, force=True)

    # street trees along main roads (sampled with offsets)
    def road_trees(line, step=15.0, offset=8.2, start=0.0, end=9999.0, scale=0.9, skip_first=0):
        acc = start; idx = 0
        for i in range(len(line) - 1):
            ax, ay = line[i]; bx, by = line[i + 1]
            dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
            if L < 1e-3:
                continue
            ux, uy = dx / L, dy / L; nx, ny = -uy, ux
            s = 0.0
            while s < L:
                px, py = ax + ux * s, ay + uy * s
                if start <= acc + s <= end and idx >= skip_first:
                    for sgn in (-1, 1):
                        tx, ty = px + nx * offset * sgn, py + ny * offset * sgn
                        place_tree(tx, ty, scale * rnd.uniform(0.88, 1.08))
                s += step; idx += 1
            acc += L
    road_trees(CB.ERQI_LINE, step=17.0, offset=9.6, start=14, end=360, scale=0.82)
    road_trees(CB.RENMIN_LINE, step=17.0, offset=9.8, start=22, end=330, scale=0.82)
    road_trees(CB.XIDAJIE_LINE, step=17.0, offset=9.8, start=26, end=360, scale=0.82)
    road_trees(CB.ZHENGXING_LINE, step=17.0, offset=9.2, start=22, end=330, scale=0.82)

    # ---------------- hedges / planters around tower and plaza
    hedge = M.mat_leaf("M_Hedge", c1=(0.018, 0.055, 0.022), c2=(0.055, 0.12, 0.04))
    build_hedge_row("Hedge_Tower_SW", [(-25, -20.5), (-17.5, -21.5), (-12.5, -22.5)], coll, r=0.8, mat=hedge, seed=1)
    build_hedge_row("Hedge_Tower_SE", [(12.5, -22.5), (18.0, -21.5), (25, -20.5)], coll, r=0.8, mat=hedge, seed=2)
    build_hedge_row("Hedge_Tower_E", [(18.5, -16), (19.2, -8), (18.8, 2), (17.2, 9)], coll, r=0.75, mat=hedge, seed=3)
    build_hedge_row("Hedge_Tower_W", [(-18.5, -16), (-19.2, -8), (-18.8, 2), (-17.2, 9)], coll, r=0.75, mat=hedge, seed=4)
    build_hedge_row("Hedge_Plaza_SW", [(-46, -30), (-46, -48), (-46, -66)], coll, r=0.75, mat=hedge, seed=5)
    build_hedge_row("Hedge_Plaza_SE", [(46.5, -36), (46.5, -52), (46.5, -68), (45.5, -84)], coll, r=0.7, mat=hedge, seed=6)
    build_hedge_row("Hedge_WestA", [(-70, -78), (-95, -80), (-120, -79), (-145, -77)], coll, r=0.7, mat=hedge, seed=7)
    # planter boxes + flowers near gate
    fl_cols = [(0.6, 0.05, 0.05), (0.75, 0.55, 0.08), (0.65, 0.25, 0.4)]
    for sx in (-1, 1):
        fx, fy = sx * 6.8, -20.2
        m_box = M.mat_simple("M_PlanterStone", (0.34, 0.34, 0.33), rough=0.7)
        pv, pf = [], []
        add_box(pv, pf, fx, fy, GZ, GZ + 0.55, 3.0, 1.1, 0, None)
        new_mesh(f"Planter_{'W' if sx < 0 else 'E'}", pv, pf, [m_box], coll, recalc=True)
        fv, ff, ffm = [], [], []
        for k in range(9):
            add_blob(fv, ff, ffm, fx - 1.25 + k * 0.31, fy + (k % 2 - 0.5) * 0.25, GZ + 0.68, 0.24, 0.24, 0.2, seed=k + sx * 9, seg_u=6, seg_v=4, mat=k % 3)
        new_mesh(f"PlanterFlowers_{'W' if sx < 0 else 'E'}", fv, ff, [M.mat_leaf("M_Flower_R", c1=(0.45, 0.04, 0.05), c2=(0.75, 0.12, 0.10)),
                                                                      M.mat_leaf("M_Flower_Y", c1=(0.6, 0.4, 0.04), c2=(0.85, 0.68, 0.12)),
                                                                      M.mat_leaf("M_Flower_P", c1=(0.45, 0.15, 0.3), c2=(0.75, 0.35, 0.5))], coll, face_mats=ffm)

    # ---------------- plaza name stone near Dehua entrance
    sx0, sy0 = 33.0, -92.5
    m_stone = M.mat_simple("M_NameStone", (0.25, 0.25, 0.245), rough=0.55)
    nv, nf = [], []
    add_beveled_box(nv, nf, [], 0, 0, 0, 0, 0, 0, 0, 0) if False else None
    add_box(nv, nf, sx0, sy0, GZ, GZ + 1.25, 3.4, 0.55, 0, None)
    new_mesh("Plaza_NameStone", nv, nf, [m_stone], coll, recalc=True)
    vs = [(sx0 - 1.62, sy0 + 0.29, GZ + 0.08), (sx0 + 1.62, sy0 + 0.29, GZ + 0.08), (sx0 + 1.62, sy0 + 0.29, GZ + 1.18), (sx0 - 1.62, sy0 + 0.29, GZ + 1.18)]
    new_mesh("Plaza_NameStoneText", vs, [(0, 1, 2, 3)], [M.mat_tex_emit("M_Tex_erqi_plaza", "sign_erqi_plaza.png", 0.8)], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    # ---------------- bollards
    bl = []
    for x in range(17, 33, 2):
        bl.append((x, -94.6))
    for y in range(-82, -28, 3):
        bl.append((47.5, y))
    for x in range(-42, -2, 3):
        bl.append((x, -88.5))
    for x in range(26, 48, 2):
        bl.append((x, 30.5))
    build_bollards(coll, "Bollards_Plaza", bl)

    # ---------------- lamps
    lamps_real = [(-20, -32), (20, -32), (-38, -64), (38, -64), (-6, -84), (16, -84), (24, -114), (0, -18)]
    lamp_pos = [(-20, -32, 0, True), (20, -32, 180, True), (-38, -64, 90, True), (38, -64, 90, True), (-6, -84, 0, True),
                (31.5, -84, 180, True), (-24, -8, 0, True), (24, -8, 180, True), (-62, -42, 90, False), (-100, -52, 90, False),
                (-136, -40, 90, False), (-72, -20, 90, False), (-10, 36, 0, False), (10, 34, 0, False),
                (34.0, -104.5, 90, True), (8.5, -100.5, 90, False)]
    for k, y in enumerate([-150, -195, -245, -300, -360, -425, -495, -570]):
        lamp_pos.append((18.7 if k % 2 == 0 else 29.3, y, 90, k < 2))
    for k, y in enumerate([70, 105, 145, 190, 240, 300]):
        lamp_pos.append((30.0, y, 0, False))
    for k, x in enumerate([80, 130, 190, 250, 320]):
        lamp_pos.append((x, -52 - (x - 80) * 0.18 + 9.5, 90, False))
    for k, x in enumerate([-80, -130, -190, -250, -320]):
        lamp_pos.append((x, -82 - (x + 80) * 0.06 + 8.5, 90, False))
    for k, t in enumerate([0.2, 0.38, 0.56, 0.74]):
        ax, ay = CB.RENMIN_LINE[0]; bx, by = CB.RENMIN_LINE[1]
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        lamp_pos.append((px + 9.5, py + 6, 135, False))
    for i, (x, y, rot, rl) in enumerate(lamp_pos):
        build_lamp(coll, f"Lamp_{i:02d}", x, y, rot_deg=rot, double=(i % 3 != 2), h=9.2, real_light=rl, energy=1100)

    # ---------------- traffic lights & road signs
    def traffic_light(name, x, y, rot, state=0):
        m_metal = M.mat_metal()
        m_r = M.mat_emit("M_TL_Red", (1.0, 0.05, 0.02), 12.0) if state == 0 else M.mat_simple("M_TL_RedOff", (0.08, 0.01, 0.01), rough=0.4)
        m_g = M.mat_emit("M_TL_Green", (0.05, 1.0, 0.35), 10.0) if state == 1 else M.mat_simple("M_TL_GreenOff", (0.01, 0.08, 0.03), rough=0.4)
        m_y = M.mat_simple("M_TL_YellowOff", (0.08, 0.06, 0.01), rough=0.4)
        verts, faces, fmat = [], [], []
        add_cyl(verts, faces, fmat, 0, 0, 3.0, 0.11, 6.0, sides=8, mat=0)
        add_cyl(verts, faces, fmat, 2.6, 0, 5.8, 0.075, 5.2, sides=6, mat=0, axis="x")
        # lamp housing
        add_box(verts, faces, 4.6, -0.16, 4.95, 5.95, 0.34, 0.26, 1, fmat, 1)
        add_cyl(verts, faces, fmat, 4.6, -0.31, 5.75, 0.11, 0.05, sides=10, mat=2, axis="y")
        add_cyl(verts, faces, fmat, 4.6, -0.31, 5.45, 0.11, 0.05, sides=10, mat=3, axis="y")
        add_cyl(verts, faces, fmat, 4.6, -0.31, 5.15, 0.11, 0.05, sides=10, mat=4, axis="y")
        ob = new_mesh(name, verts, faces, [m_metal, m_metal, m_r, m_y, m_g], coll, face_mats=fmat, recalc=False)
        ob.location = (x, y, GZ); ob.rotation_euler = (0, 0, math.radians(rot))
    traffic_light("TrafficLight_Erqi", 47, 58, 0, state=0)
    traffic_light("TrafficLight_Xidajie", 88, -26, 110, state=1)
    traffic_light("TrafficLight_Renmin", 102, 68, -35, state=0)
    traffic_light("TrafficLight_Zhengxing", -62, -72, 180, state=1)

    def road_sign(name, x, y, rot, w=3.8, h=1.9):
        m_metal = M.mat_metal()
        verts, faces, fmat = [], [], []
        for sx in (-w * 0.35, w * 0.35):
            add_cyl(verts, faces, fmat, sx, 0, 2.0, 0.07, 4.0, sides=8, mat=0)
        new_mesh(name + "_Posts", verts, faces, [m_metal], coll, face_mats=fmat, recalc=True).location = (x, y, GZ)
        vs = [(-w / 2, -0.1, 2.7), (w / 2, -0.1, 2.7), (w / 2, -0.1, 2.7 + h), (-w / 2, -0.1, 2.7 + h)]
        ob = new_mesh(name, vs, [(0, 1, 2, 3)], [M.mat_tex_emit("M_Tex_road_sign", "road_sign_blue.png", 0.8)], coll, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
        ob.location = (x, y, GZ); ob.rotation_euler = (0, 0, math.radians(rot))
    road_sign("RoadSign_Erqi", 52.5, 46.0, 0)
    road_sign("RoadSign_Xidajie", 76.0, -40.0, 70, w=3.4, h=1.7)

    # ---------------- guardrails along road edges
    build_guardrail(coll, "Guardrail_Erqi_W", (26.0, 62.0), (26.0, 150.0))
    build_guardrail(coll, "Guardrail_Erqi_E", (50.5, 64.0), (50.5, 150.0))
    build_guardrail(coll, "Guardrail_Xidajie", (96.0, -34.0), (180.0, -54.0))
    build_guardrail(coll, "Guardrail_Renmin", (78.0, 80.0), (140.0, 122.0))

    # ---------------- cars & buses
    def place_car(i, x, y, heading, color_idx, taxi=False):
        build_car(coll, f"Car_{i:02d}", x, y, heading, color_idx=color_idx, taxi=taxi)

    # Erqi Rd: southbound carriageway (west, x~31) and northbound (east, x~43)
    for i, (y, lane) in enumerate([(72, -1.6), (96, 1.6), (122, -1.6), (150, 1.6), (182, -1.6), (215, 1.6), (255, -1.6)]):
        place_car(i, 32.0 + lane, y, 180 if True else 0, color_idx=i)
    for i, (y, lane) in enumerate([(68, 1.6), (88, -1.6), (112, 1.6), (140, -1.6), (172, 1.6), (205, -1.6), (248, 1.6)]):
        place_car(10 + i, 44.0 + lane, y, 0, color_idx=i + 3, taxi=(i == 2))
    # bus northbound on Erqi Rd
    build_bus(coll, "Bus_Erqi", 45.2, 125.0, 0)
    # Renmin Rd
    for i, (t, off, hd) in enumerate([(0.16, -4.2, 43), (0.24, 4.2, -137), (0.36, -4.2, 43), (0.5, 4.2, -137), (0.64, -4.2, 43), (0.78, 4.2, -137)]):
        ax, ay = 31, 42; bx, by = 314, 261
        dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        px = ax + dx * t - uy * off; py = ay + dy * t + ux * off
        place_car(20 + i, px, py, hd, color_idx=i + 1, taxi=(i == 1))
    build_bus(coll, "Bus_Renmin", 31 + (314 - 31) * 0.42 - 4.2 * 0.72, 42 + (261 - 42) * 0.42 + 4.2 * 0.69, 43)
    # Xidajie
    for i, (x, y, hd) in enumerate([(130, -58, 9), (175, -67, 189), (220, -76, 9), (270, -87, 189), (330, -99, 9), (390, -110, 189)]):
        off = 2.0 if hd < 90 else -2.0
        place_car(30 + i, x, y + off, hd, color_idx=i + 5)
    # Zhengxing
    for i, (x, y, hd) in enumerate([(-120, -80, 183), (-165, -85, 3), (-215, -86, 183), (-270, -90, 3), (-330, -98, 183)]):
        place_car(40 + i, x, y + (1.8 if hd > 90 else -1.8), hd, color_idx=i + 2)
    # Yanling St & side streets
    for i, (x, y, hd) in enumerate([(150, -150, 90), (150, -205, -90), (148, -245, 90)]):
        place_car(50 + i, x + (2.0 if hd < 180 else -2.0), y, hd, color_idx=i + 4)

    # ---------------- scooters near Dehua entrance / Erqi Rd
    for i, (x, y, rot) in enumerate([(48.5, 45.0, 10), (50.0, 46.0, 15), (51.5, 47.0, 5), (18.9, -126.5, 80), (29.1, -140.0, -95),
                                     (18.9, -232.0, 85), (29.1, -330.0, -90), (55.0, 43.5, 20), (56.5, 44.5, 25), (18.9, -470.0, 88)]):
        build_scooter(coll, f"Scooter_{i:02d}", x, y, rot, color_idx=i)

    # ---------------- benches, bins along plaza & Dehua
    bench_pos = [(-30, -38, 90), (28, -44, 90), (-12, -80, 0), (22, -80, 180), (-56, -36, 90), (-90, -40, 90), (-126, -42, 90),
                 (-70, -70, 0), (18.7, -146, 90), (29.3, -176, 90), (18.7, -214, 90), (29.3, -266, 90), (18.7, -350, 90), (29.3, -410, 90)]
    for i, (x, y, r) in enumerate(bench_pos):
        build_bench(coll, f"Bench_{i:02d}", x, y, r)
    for i, (x, y) in enumerate([(-24, -34), (24, -34), (-8, -82), (28, -62), (-58, -40), (-96, -44), (18.8, -130), (29.2, -190), (18.8, -300), (29.2, -372)]):
        build_bin(coll, f"Bin_{i:02d}", x, y)

    # ---------------- pedestrians
    pcount = 0
    def person(x, y, rot, h=1.68, coat=None, umb=None, z=GZ, bag=False, force=False):
        nonlocal pcount
        if not force and collides_building(x, y, 0.5):
            return
        pcount += 1
        build_person(coll, f"Person_{pcount:03d}", x, y, rot, height=h, coat_idx=(pcount * 3 + 1) if coat is None else coat,
                     umbrella=umb, z=z, seed=pcount, bag=bag)

    # foreground figures (backs to camera, framing the tower)
    person(-5.2, -88.2, 12, 1.74, coat=1, umb="normal", force=True)
    person(9.0, -89.0, -18, 1.66, coat=5, umb="normal", bag=True, force=True)
    person(-0.6, -84.5, 4, 1.70, coat=0, umb="normal", force=True)
    person(12.5, -93.0, -30, 1.62, coat=8, umb=None, bag=True, force=True)
    person(-11.0, -93.5, 25, 1.72, coat=3, umb="normal", force=True)
    # around flagpole & gate
    for (x, y, r, h, u) in [(-2.8, -23.5, 160, 1.72, None), (3.4, -24.5, 200, 1.64, "normal"), (-5.5, -31.0, 30, 1.70, None),
                            (6.2, -32.0, -40, 1.66, "normal"), (-9.0, -27.0, 80, 1.76, None), (9.5, -26.0, -100, 1.62, "yellow"),
                            (1.5, -19.5, 180, 1.68, None), (-14.0, -33.0, 60, 1.65, "normal"), (14.5, -36.0, -70, 1.72, None)]:
        person(x, y, r, h, umb=u, force=True)
    # scattered on south plaza
    for i in range(30):
        x = rnd.uniform(-44, 45); y = rnd.uniform(-86, -28)
        if abs(x) < 6 and y > -36:
            continue
        if -36 < x < -14 and -58 < y < -34:
            continue
        person(x, y, rnd.uniform(0, 360), rnd.uniform(1.56, 1.82), umb=("normal" if rnd.random() < 0.55 else None), bag=(rnd.random() < 0.3))
    # west auxiliary plaza
    for i in range(12):
        x = rnd.uniform(-145, -48); y = rnd.uniform(-76, 10)
        if not point_in_poly(x, y, PLAZA) or (abs(x - 24) < 8):
            continue
        person(x, y, rnd.uniform(0, 360), rnd.uniform(1.58, 1.8), umb=("normal" if rnd.random() < 0.5 else None))
    # Dehua street crowd
    for i in range(46):
        y = rnd.uniform(-450, -104)
        x = 24 + rnd.uniform(-5.2, 5.2) + (y + 100) * 0.005
        if collides_building(x, y, 0.4):
            continue
        person(x, y, rnd.uniform(0, 360), rnd.uniform(1.55, 1.82), umb=("normal" if rnd.random() < 0.5 else None), bag=(rnd.random() < 0.35))
    # crossing / roadside
    for (x, y, r) in [(22, -97, 0), (25, -98, 180), (28, -96.5, 10), (42, 50, 0), (38, 52, 180), (86, 84, 90), (88, 80, -90), (-62, -84, 90)]:
        person(x, y, r, rnd.uniform(1.6, 1.78), umb=("normal" if rnd.random() < 0.5 else None), force=True)

    print("props built: objects", len(coll.objects), "people", pcount)
    return coll
