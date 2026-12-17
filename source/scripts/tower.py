"""Hero asset: Erqi Memorial Tower (1971 twin pentagonal towers, 63 m).
All dimensions in metres, world origin at tower centre, +Y north.
"""
import bpy, bmesh, math, random
import materials as M

GZ = 0.12
FLOOR_H = 4.55
N_FLOORS = 10
R0 = 5.35
CX = 3.30
PODIUM_Z = 4.32
ROT0 = math.radians(-126.0)  # pentagon vertices: flat face to south


# ------------------------------------------------------------------ generic helpers
def new_mesh(name, verts, faces, mats, coll, face_mats=None, face_uvs=None, smooth=False, recalc=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for m in mats:
        me.materials.append(m)
    if face_mats:
        for p, mi in zip(me.polygons, face_mats):
            p.material_index = mi
    if face_uvs:
        uv = me.uv_layers.new(name="UVMap")
        for p, uvs in zip(me.polygons, face_uvs):
            for k, li in enumerate(p.loop_indices):
                uv.data[li].uv = uvs[k]
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if recalc:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def box_verts_faces(verts, faces, cx, cy, z0, z1, sx, sy, mat=0, face_mats=None, top_mat=None):
    """Append an axis-aligned box. Returns index of first face."""
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    b = len(verts)
    verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    fs = [(b + 0, b + 1, b + 2, b + 3),  # bottom (down)
          (b + 4, b + 7, b + 6, b + 5),  # top
          (b + 0, b + 4, b + 5, b + 1),  # south
          (b + 1, b + 5, b + 6, b + 2),  # east
          (b + 2, b + 6, b + 7, b + 3),  # north
          (b + 3, b + 7, b + 4, b + 0)]  # west
    fi = len(faces)
    faces += fs
    if face_mats is not None:
        face_mats += [mat, top_mat if top_mat is not None else mat, mat, mat, mat, mat]
    return fi


def add_box(verts, faces, cx, cy, z0, z1, sx, sy, mat, face_mats, top_mat=None):
    box_verts_faces(verts, faces, cx, cy, z0, z1, sx, sy, mat, face_mats, top_mat)


def make_box_object(name, cx, cy, z0, z1, sx, sy, mats, coll, mat=0, top_mat=None):
    verts, faces, fm = [], [], []
    add_box(verts, faces, cx, cy, z0, z1, sx, sy, mat, fm, top_mat)
    return new_mesh(name, verts, faces, mats, coll, face_mats=fm, recalc=True)


def pent_pts(cx, cy, R, rot0=ROT0, n=5):
    return [(cx + R * math.cos(rot0 + i * 2 * math.pi / n), cy + R * math.sin(rot0 + i * 2 * math.pi / n)) for i in range(n)]


def tube_mesh_data(verts, faces, path, radii, sides=6):
    """Append a tapered tube along a polyline to verts/faces."""
    base = len(verts)
    rings = []
    for idx, p in enumerate(path):
        if idx == 0:
            d = (path[1][0] - p[0], path[1][1] - p[1], path[1][2] - p[2])
        elif idx == len(path) - 1:
            d = (p[0] - path[idx - 1][0], p[1] - path[idx - 1][1], p[2] - path[idx - 1][2])
        else:
            d = (path[idx + 1][0] - path[idx - 1][0], path[idx + 1][1] - path[idx - 1][1], path[idx + 1][2] - path[idx - 1][2])
        L = math.sqrt(sum(c * c for c in d)) or 1.0
        d = (d[0] / L, d[1] / L, d[2] / L)
        # reference up unless parallel
        ref = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
        u = (d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0])
        ul = math.sqrt(sum(c * c for c in u)) or 1.0
        u = tuple(c / ul for c in u)
        v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        r = radii[min(idx, len(radii) - 1)]
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append((p[0] + r * (math.cos(a) * u[0] + math.sin(a) * v[0]),
                         p[1] + r * (math.cos(a) * u[1] + math.sin(a) * v[1]),
                         p[2] + r * (math.cos(a) * u[2] + math.sin(a) * v[2])))
        rings.append(ring)
    for ring in rings:
        verts.extend(ring)
    for idx in range(len(rings) - 1):
        a0 = base + idx * sides; a1 = base + (idx + 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((a0 + k, a0 + k2, a1 + k2, a1 + k))
    # caps
    faces.append(tuple(base + k for k in reversed(range(sides))))
    last = base + (len(rings) - 1) * sides
    faces.append(tuple(last + k for k in range(sides)))


def bezier(p0, p1, p2, n=8):
    out = []
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 2; b = 2 * (1 - t) * t; c = t ** 2
        out.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1], a * p0[2] + b * p1[2] + c * p2[2]))
    return out


# ------------------------------------------------------------------ roofs
def roof_skirt(name, cx, cy, R, z_top, overhang, drop, lift, mats, coll, rot0=ROT0,
               nu=8, nv=4, thick=0.13, mat_top=0, mat_under=1, tip_ext=0.13, n=5):
    """Pentagonal concave skirt roof with upturned corners. Top material index 0, underside 1."""
    verts, faces, fm, fuv = [], [], [], []
    side_len = 2 * R * math.sin(math.pi / n)
    for j in range(n):
        a0 = rot0 + j * 2 * math.pi / n; a1 = rot0 + (j + 1) * 2 * math.pi / n
        v0 = (cx + R * math.cos(a0), cy + R * math.sin(a0))
        v1 = (cx + R * math.cos(a1), cy + R * math.sin(a1))
        grid = []
        for k in range(nv + 1):
            t = k / nv
            row = []
            for i in range(nu + 1):
                s = i / nu
                c = min(s, 1 - s) * 2.0
                lf = (1 - c) ** 2.4
                ex, ey = v0[0] + (v1[0] - v0[0]) * s, v0[1] + (v1[1] - v0[1]) * s
                scale = 1.0 + (overhang / R) * t * (1.0 + tip_ext * lf)
                x = cx + (ex - cx) * scale; y = cy + (ey - cy) * scale
                z = z_top - drop * (t ** 0.72) + lift * lf * (t ** 2.2)
                row.append((x, y, z, s * side_len + j * side_len, t * math.hypot(overhang, drop)))
            grid.append(row)
        base = len(verts)
        for row in grid:
            for (x, y, z, u, v) in row:
                verts.append((x, y, z))
        # top faces
        for k in range(nv):
            for i in range(nu):
                a = base + k * (nu + 1) + i; b = a + 1; c = a + (nu + 1) + 1; d = a + (nu + 1)
                faces.append((a, d, c, b)); fm.append(mat_top)
                uvs = [(grid[k][i][3], grid[k][i][4]), (grid[k + 1][i][3], grid[k + 1][i][4]),
                       (grid[k + 1][i + 1][3], grid[k + 1][i + 1][4]), (grid[k][i + 1][3], grid[k][i + 1][4])]
                fuv.append([uvs[0], uvs[1], uvs[2], uvs[3]])
        # underside copy
        ub = len(verts)
        for row in grid:
            for (x, y, z, u, v) in row:
                verts.append((x, y, z - thick))
        for k in range(nv):
            for i in range(nu):
                a = ub + k * (nu + 1) + i; b = a + 1; c = a + (nu + 1) + 1; d = a + (nu + 1)
                faces.append((a, b, c, d)); fm.append(mat_under); fuv.append([(0, 0), (1, 0), (1, 1), (0, 1)])
        # outer rim
        for i in range(nu):
            t0 = base + nv * (nu + 1) + i; t1 = t0 + 1
            b0 = ub + nv * (nu + 1) + i; b1 = b0 + 1
            faces.append((t0, b0, b1, t1)); fm.append(mat_under); fuv.append([(0, 0), (0, 1), (1, 1), (1, 0)])
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fm, face_uvs=fuv)
    return ob


def roof_pyramid(name, cx, cy, R_eave, z_base, height, lift, mats, coll, rot0=ROT0,
                 nu=8, nv=6, mat_top=0, n=5, apex_radius=0.04):
    """Pentagonal concave pyramid roof; R_eave = outer eave radius (wall + overhang)."""
    verts, faces, fm, fuv = [], [], [], []
    side_len = 2 * R_eave * math.sin(math.pi / n)
    for j in range(n):
        a0 = rot0 + j * 2 * math.pi / n; a1 = rot0 + (j + 1) * 2 * math.pi / n
        v0 = (cx + R_eave * math.cos(a0), cy + R_eave * math.sin(a0))
        v1 = (cx + R_eave * math.cos(a1), cy + R_eave * math.sin(a1))
        grid = []
        for k in range(nv + 1):
            t = k / nv
            row = []
            for i in range(nu + 1):
                s = i / nu
                c = min(s, 1 - s) * 2.0
                lf = (1 - c) ** 2.2
                ex, ey = v0[0] + (v1[0] - v0[0]) * s, v0[1] + (v1[1] - v0[1]) * s
                scale = (1.0 - t) + apex_radius / R_eave * t
                x = cx + (ex - cx) * scale; y = cy + (ey - cy) * scale
                z = z_base + height * (t ** 1.32) + lift * lf * ((1 - t) ** 2.3)
                row.append((x, y, z, s * side_len + j * side_len, t * math.hypot(R_eave, height)))
            grid.append(row)
        base = len(verts)
        for row in grid:
            for (x, y, z, u, v) in row:
                verts.append((x, y, z))
        for k in range(nv):
            for i in range(nu):
                a = base + k * (nu + 1) + i; b = a + 1; c = a + (nu + 1) + 1; d = a + (nu + 1)
                faces.append((a, b, c, d)); fm.append(mat_top)
                fuv.append([(grid[k][i][3], grid[k][i][4]), (grid[k][i + 1][3], grid[k][i + 1][4]),
                            (grid[k + 1][i + 1][3], grid[k + 1][i + 1][4]), (grid[k + 1][i][3], grid[k + 1][i][4])])
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fm, face_uvs=fuv)
    return ob


def roof_ornaments(prefix, cx, cy, R, z_top, overhang, drop, lift, mats, coll, rot0=ROT0,
                   n=5, tip_ext=0.13, horn_scale=1.0, mat_idx=0, rib=True, horn=True):
    """Corner ridges + upturned horn tips for a skirt roof."""
    verts, faces = [], []
    for j in range(n):
        a = rot0 + j * 2 * math.pi / n
        rad = (math.cos(a), math.sin(a))
        # outer corner position
        scale_out = 1.0 + (overhang / R) * 1.0 * (1.0 + tip_ext)
        ox = cx + R * rad[0] * scale_out; oy = cy + R * rad[1] * scale_out
        oz = z_top - drop + lift
        if rib:
            pts = []
            for t in (0.04, 0.3, 0.6, 0.85, 0.99):
                lf = 1.0
                sc = 1.0 + (overhang / R) * t * (1.0 + tip_ext * lf)
                z = z_top - drop * (t ** 0.72) + lift * lf * (t ** 2.2) + 0.035
                pts.append((cx + R * rad[0] * sc, cy + R * rad[1] * sc, z))
            tube_mesh_data(verts, faces, pts, [0.085, 0.08, 0.075, 0.07, 0.065], sides=5)
        if horn:
            p0 = (ox, oy, oz + 0.02)
            p1 = (ox + rad[0] * 0.30 * horn_scale, oy + rad[1] * 0.30 * horn_scale, oz + 0.20 * horn_scale)
            p2 = (ox + rad[0] * 0.62 * horn_scale, oy + rad[1] * 0.62 * horn_scale, oz + 0.78 * horn_scale)
            pts = bezier(p0, p1, p2, 7)
            radii = [0.115, 0.105, 0.095, 0.083, 0.07, 0.052, 0.035, 0.018]
            tube_mesh_data(verts, faces, pts, radii, sides=6)
    return new_mesh(prefix + "_Ornaments", verts, faces, [mats[mat_idx]], coll)


def roof_pyramid_ornaments(prefix, cx, cy, R_eave, z_base, height, lift, mats, coll, rot0=ROT0, n=5,
                           horn_scale=1.0, mat_idx=0):
    verts, faces = [], []
    for j in range(n):
        a = rot0 + j * 2 * math.pi / n
        rad = (math.cos(a), math.sin(a))
        ox = cx + R_eave * rad[0]; oy = cy + R_eave * rad[1]; oz = z_base + lift
        pts = []
        for t in (0.03, 0.2, 0.42, 0.65, 0.85, 0.97):
            sc = 1.0 - t + 0.015 * t
            z = z_base + height * (t ** 1.32) + lift * ((1 - t) ** 2.3) + 0.04
            pts.append((cx + R_eave * rad[0] * sc, cy + R_eave * rad[1] * sc, z))
        tube_mesh_data(verts, faces, pts, [0.10, 0.095, 0.088, 0.08, 0.07, 0.06], sides=5)
        p0 = (ox, oy, oz + 0.02)
        p1 = (ox + rad[0] * 0.32 * horn_scale, oy + rad[1] * 0.32 * horn_scale, oz + 0.24 * horn_scale)
        p2 = (ox + rad[0] * 0.68 * horn_scale, oy + rad[1] * 0.68 * horn_scale, oz + 0.88 * horn_scale)
        hp = bezier(p0, p1, p2, 7)
        tube_mesh_data(verts, faces, hp, [0.12, 0.11, 0.098, 0.085, 0.07, 0.05, 0.032, 0.016], sides=6)
    return new_mesh(prefix + "_Ornaments", verts, faces, [mats[mat_idx]], coll)


def rect_hip_roof(name, cx, cy, w, d, z_base, rise, overhang, lift, mats, coll, mat_top=0, mat_under=1):
    """Small rectangular hip roof with upturned corners (entrance pavilion)."""
    W = w / 2 + overhang; D = d / 2 + overhang
    ridge = max(0.15, (w - d) / 2.0)
    nu, nv = 8, 4
    verts, faces, fm, fuv = [], [], [], []

    def corner_lift(sx, sy):
        return lift

    # four trapezoid slopes: south, east, north, west; ridge along x
    slopes = []
    # south: eave from (-W,-D) to (W,-D), top from (-ridge,0) to (ridge,0)
    slopes.append(((-W, -D), (W, -D), (ridge, 0), (-ridge, 0), 2 * W))
    slopes.append(((W, -D), (W, D), (ridge, 0), (ridge, 0), 2 * D))
    slopes.append(((W, D), (-W, D), (-ridge, 0), (ridge, 0), 2 * W))
    slopes.append(((-W, D), (-W, -D), (-ridge, 0), (-ridge, 0), 2 * D))
    for (e0, e1, t1, t0, slen) in slopes:
        grid = []
        for k in range(nv + 1):
            t = k / nv
            row = []
            for i in range(nu + 1):
                s = i / nu
                ex = e0[0] + (e1[0] - e0[0]) * s; ey = e0[1] + (e1[1] - e0[1]) * s
                tx = t0[0] + (t1[0] - t0[0]) * s; ty = t0[1] + (t1[1] - t0[1]) * s
                x = cx + ex + (tx - ex) * t; y = cy + ey + (ty - ey) * t
                c = min(s, 1 - s) * 2.0
                lf = (1 - c) ** 2.2
                z = z_base + rise * (t ** 0.85) + lift * lf * ((1 - t) ** 2.4)
                row.append((x, y, z, s * slen, t * math.hypot(max(W, D), rise)))
            grid.append(row)
        base = len(verts)
        for row in grid:
            for (x, y, z, u, v) in row:
                verts.append((x, y, z))
        for k in range(nv):
            for i in range(nu):
                a = base + k * (nu + 1) + i; b = a + 1; c = a + (nu + 1) + 1; d = a + (nu + 1)
                faces.append((a, b, c, d)); fm.append(mat_top)
                fuv.append([(grid[k][i][3], grid[k][i][4]), (grid[k][i + 1][3], grid[k][i + 1][4]),
                            (grid[k + 1][i + 1][3], grid[k + 1][i + 1][4]), (grid[k + 1][i][3], grid[k + 1][i][4])])
    ob = new_mesh(name, verts, faces, mats, coll, face_mats=fm, face_uvs=fuv)
    # horns at 4 corners
    hv, hf = [], []
    for (sx, sy) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        px, py = cx + sx * W, cy + sy * D
        p0 = (px, py, z_base + lift)
        p1 = (px + sx * 0.22, py + sy * 0.22, z_base + lift + 0.15)
        p2 = (px + sx * 0.48, py + sy * 0.48, z_base + lift + 0.55)
        tube_mesh_data(hv, hf, bezier(p0, p1, p2, 6), [0.09, 0.08, 0.07, 0.06, 0.045, 0.03, 0.015], sides=6)
    new_mesh(name + "_Horns", hv, hf, [mats[mat_top]], coll)
    return ob


# ------------------------------------------------------------------ balustrades
def make_rect_balustrade(name, x0, x1, y0, y1, z, mat, coll, spacing=1.45, height=1.05,
                         gap_south=None, post_w=0.18):
    verts, faces = [], []

    def side(p0, p1, gap=None):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.3:
            return
        ux, uy = dx / L, dy / L
        n = max(1, int(round(L / spacing)))
        seg = L / n
        for i in range(n + 1):
            px, py = p0[0] + ux * seg * i, p0[1] + uy * seg * i
            # post
            add_box(verts, faces, px, py, z, z + height + 0.08, post_w, post_w, 0, None)
            # post cap
            add_box(verts, faces, px, py, z + height + 0.08, z + height + 0.2, post_w * 0.72, post_w * 0.72, 0, None)
            if i == n:
                continue
            mx = px + ux * seg / 2; my = py + uy * seg / 2
            if gap is not None and gap[0] <= mx <= gap[1]:
                continue
            # panel slab (oriented along side)
            cx_, cy_ = px + ux * seg / 2, py + uy * seg / 2
            thick = 0.075; panel_h = 0.56
            # build oriented box: corners via local axes
            def obox(cx_, cy_, zz0, zz1, along, across):
                ax, ay = ux, uy
                bx, by = -uy, ux
                pts = []
                for zz in (zz0, zz1):
                    for (a, b) in [(-along / 2, -across / 2), (along / 2, -across / 2), (along / 2, across / 2), (-along / 2, across / 2)]:
                        pts.append((cx_ + ax * a + bx * b, cy_ + ay * a + by * b, zz))
                b0 = len(verts); verts.extend(pts)
                for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                    faces.append(tuple(b0 + k for k in f))
            # lower rail, panel, balusters, top rail
            obox(cx_, cy_, z + 0.0, z + 0.12, seg - post_w, 0.16)
            obox(cx_, cy_, z + 0.14, z + 0.14 + panel_h, seg - post_w - 0.10, thick)
            # carved relief: two raised small verticals on panel
            for frac in (-0.22, 0.22):
                obox(cx_ + ux * seg * frac, cy_ + uy * seg * frac, z + 0.2, z + 0.62, 0.10, 0.11)
            # small balusters between panel top and top rail
            for frac in (-0.28, 0.0, 0.28):
                obox(cx_ + ux * seg * frac, cy_ + uy * seg * frac, z + 0.14 + panel_h, z + 0.86, 0.07, 0.07)
            obox(cx_, cy_, z + 0.86, z + 0.98, seg - post_w, 0.19)

    side((x0, y0), (x1, y0), gap_south)
    side((x1, y0), (x1, y1))
    side((x1, y1), (x0, y1))
    side((x0, y1), (x0, y0))
    return new_mesh(name, verts, faces, [mat], coll, recalc=True)


def make_pent_balustrade(name, cx, cy, R, z, mat, coll, rot0=ROT0, n=5, spacing=1.15, height=0.95):
    verts, faces = [], []
    pts = pent_pts(cx, cy, R, rot0, n)
    for j in range(n):
        p0, p1 = pts[j], pts[(j + 1) % n]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        m = max(1, int(round(L / spacing)))
        for i in range(m + 1):
            px, py = p0[0] + ux * L * i / m, p0[1] + uy * L * i / m
            add_box(verts, faces, px, py, z, z + height + 0.06, 0.12, 0.12, 0, None)
        for i in range(m):
            mx = p0[0] + ux * L * (i + 0.5) / m; my = p0[1] + uy * L * (i + 0.5) / m
            # thin panel + rail (axis-aligned approx acceptable at this scale? build oriented)
            bx, by = -uy, ux
            seg = L / m - 0.12
            for (zz0, zz1, hh, across) in [(z + 0.0, z + 0.10, seg, 0.12), (z + 0.14, z + 0.58, seg, 0.06),
                                           (z + 0.58, z + 0.76, seg, 0.10), (z + 0.76, z + 0.86, seg, 0.16)]:
                pl = []
                for zz in (zz0, zz1):
                    for (a, b) in [(-hh / 2, -across / 2), (hh / 2, -across / 2), (hh / 2, across / 2), (-hh / 2, across / 2)]:
                        pl.append((mx + ux * a + bx * b, my + uy * a + by * b, zz))
                b0 = len(verts); verts.extend(pl)
                for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                    faces.append(tuple(b0 + k for k in f))
    return new_mesh(name, verts, faces, [mat], coll, recalc=True)


# ------------------------------------------------------------------ windows
def window_unit(verts, faces, fm, fuv, mid, tvec, nvec, zb, zt, w, lit=False):
    """Append a framed window. Face materials: 0 glass dark, 1 glass lit, 2 frame, 3 sill."""
    def quad(p0, p1, p2, p3, mat):
        b = len(verts); verts.extend([p0, p1, p2, p3]); faces.append((b, b + 1, b + 2, b + 3)); fm.append(mat)

    def pt(u, z, out):
        return (mid[0] + tvec[0] * u + nvec[0] * out, mid[1] + tvec[1] * u + nvec[1] * out, z)

    # glass
    quad(pt(-w / 2, zb, 0.02), pt(w / 2, zb, 0.02), pt(w / 2, zt, 0.02), pt(-w / 2, zt, 0.02), 1 if lit else 0)
    # outer frame
    fw = 0.11; o = 0.07
    quad(pt(-w / 2 - fw, zb - fw, o), pt(w / 2 + fw, zb - fw, o), pt(w / 2 + fw, zb, o), pt(-w / 2 - fw, zb, o), 2)
    quad(pt(-w / 2 - fw, zt, o), pt(w / 2 + fw, zt, o), pt(w / 2 + fw, zt + fw, o), pt(-w / 2 - fw, zt + fw, o), 2)
    quad(pt(-w / 2 - fw, zb, o), pt(-w / 2, zb, o), pt(-w / 2, zt, o), pt(-w / 2 - fw, zt, o), 2)
    quad(pt(w / 2, zb, o), pt(w / 2 + fw, zb, o), pt(w / 2 + fw, zt, o), pt(w / 2, zt, o), 2)
    # mullions: 1 vertical, 2 horizontal
    mw = 0.045
    quad(pt(-mw / 2, zb, 0.055), pt(mw / 2, zb, 0.055), pt(mw / 2, zt, 0.055), pt(-mw / 2, zt, 0.055), 2)
    for zz in (zb + (zt - zb) * 0.34, zb + (zt - zb) * 0.67):
        quad(pt(-w / 2, zz - mw / 2, 0.055), pt(w / 2, zz - mw / 2, 0.055), pt(w / 2, zz + mw / 2, 0.055), pt(-w / 2, zz + mw / 2, 0.055), 2)
    # sill
    quad(pt(-w / 2 - 0.2, zb - fw - 0.09, 0.02), pt(w / 2 + 0.2, zb - fw - 0.09, 0.02),
         pt(w / 2 + 0.2, zb - fw, 0.16), pt(-w / 2 - 0.2, zb - fw, 0.16), 3)


# ------------------------------------------------------------------ clock
def clock_unit(verts, faces, fm, fuv, mid, tvec, nvec, zc, radius, R, mats_clock):
    """Circular clock dial + gold rim (rim added separately as tube)."""
    seg = 36
    cx = mid[0] + nvec[0] * 0.10; cy = mid[1] + nvec[1] * 0.10
    b = len(verts)
    verts.append((cx, cy, zc))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        u = radius * math.cos(a); v = radius * math.sin(a)
        verts.append((mid[0] + tvec[0] * u + nvec[0] * 0.10, mid[1] + tvec[1] * u + nvec[1] * 0.10, zc + v))
    for i in range(seg):
        a0 = b + 1 + i; a1 = b + 1 + (i + 1) % seg
        faces.append((b, a0, a1)); fm.append(0)
        def uv(ang, rr):
            return (0.5 + 0.5 * rr * math.cos(ang), 0.5 + 0.5 * rr * math.sin(ang))
        a_0 = 2 * math.pi * i / seg; a_1 = 2 * math.pi * (i + 1) / seg
        fuv.append([(0.5, 0.5), uv(a_0, 0.98), uv(a_1, 0.98)])


# ------------------------------------------------------------------ main tower builder
def build_tower(coll=None):
    if coll is None:
        coll = bpy.data.collections.new("Erqi_Tower")
        bpy.context.scene.collection.children.link(coll)

    m_pebble = M.mat_pebble()
    m_rose = M.mat_pebble_rose()
    m_tile = M.mat_roof_tile()
    m_tile_under = M.mat_simple("M_Eave_Soffit", (0.035, 0.055, 0.04), rough=0.65)
    m_marble = M.mat_marble()
    m_frame = M.mat_simple("M_WindowFrame_Red", (0.33, 0.075, 0.045), rough=0.45)
    m_sill = M.mat_simple("M_WindowSill", (0.58, 0.56, 0.50), rough=0.7)
    m_glass_d = M.mat_simple("M_TowerGlass_Dark", (0.015, 0.02, 0.022), rough=0.08, metallic=0.3, coat=1.0, coat_rough=0.03)
    m_glass_l = M.mat_emit("M_TowerGlass_Lit", (1.0, 0.58, 0.26), 3.2)
    m_gold = M.mat_simple("M_Gold", (0.72, 0.52, 0.18), rough=0.25, metallic=1.0)
    m_red_col = M.mat_simple("M_Column_Red", (0.34, 0.035, 0.03), rough=0.4, coat=0.3)
    m_dark = M.mat_simple("M_Dark_Interior", (0.012, 0.01, 0.009), rough=0.85)
    m_star = M.mat_emit("M_Star_Red", (1.0, 0.06, 0.03), 8.0)
    m_clock = M.mat_clock_face()
    m_band = m_tile

    # ---------------- podium terraces
    tiers = [(14.2, 9.4, 0.12, 1.52), (12.7, 8.2, 1.52, 2.92), (11.4, 7.1, 2.92, 4.32)]
    pcy = 0.3
    for ti, (w, d, z0, z1) in enumerate(tiers):
        # stone body
        make_box_object(f"Tower_Podium_T{ti+1}", 0, pcy, z0, z1, w, d, [m_pebble, m_marble], coll, 0, 1)
        # green tile band just under coping
        bz0, bz1 = z1 - 0.42, z1 - 0.12
        verts, faces, fm, fuv = [], [], [], []
        hw, hd = w / 2 + 0.03, d / 2 + 0.03
        sides = [((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))]
        for (a, b) in sides:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            bb = len(verts)
            verts += [(a[0], a[1], bz0), (b[0], b[1], bz0), (b[0], b[1], bz1), (a[0], a[1], bz1)]
            faces.append((bb, bb + 1, bb + 2, bb + 3)); fm.append(0)
            fuv.append([(0, 0), (L, 0), (L, 0.35), (0, 0.35)])
        new_mesh(f"Tower_Podium_Band{ti+1}", verts, faces, [m_band], coll, face_mats=fm, face_uvs=fuv)
        # projecting marble coping
        make_box_object(f"Tower_Podium_Coping{ti+1}", 0, pcy, z1 - 0.10, z1 + 0.04, w + 0.5, d + 0.5, [m_marble], coll)
        # balustrade on top (skip stairs gap on south side of lower tiers)
        gap = (-4.9, 4.9) if ti < 2 else (-4.9, 4.9)
        make_rect_balustrade(f"Tower_Balustrade_T{ti+1}", -w / 2 + 0.15, w / 2 - 0.15, pcy - d / 2 + 0.15, pcy + d / 2 - 0.15,
                             z1 + 0.04, m_marble, coll, spacing=1.5, gap_south=gap)

    # ---------------- grand stairs + cheek walls
    step_n = 18
    rise = (PODIUM_Z - GZ) / step_n
    y_start = -15.9; y_end = pcy - 9.4 + 0.05
    tread = (y_end - y_start) / step_n
    sv, sf, sfm = [], [], []
    for i in range(step_n):
        top = GZ + (i + 1) * rise
        yf = y_start + i * tread
        yc = (yf + y_end) / 2; sy = y_end - yf
        add_box(sv, sf, 0, yc, GZ, top, 9.2, sy, 0, sfm, 0)
    new_mesh("Tower_GrandStairs", sv, sf, [m_marble], coll, face_mats=sfm, recalc=True)
    for sx in (-1, 1):
        # stepped cheek walls
        cv, cf, cfm = [], [], []
        for i in range(step_n):
            top = GZ + (i + 1) * rise + 0.55
            yf = y_start + i * tread
            add_box(cv, cf, sx * 4.85, (yf + y_end) / 2, GZ, top, 0.5, y_end - yf, 0, cfm, 0)
        new_mesh(f"Tower_StairCheek_{'W' if sx < 0 else 'E'}", cv, cf, [m_marble], coll, face_mats=cfm, recalc=True)

    # ---------------- twin tower bodies
    for ti, cx in enumerate((-CX, CX)):
        side_name = "W" if ti == 0 else "E"
        rnd = random.Random(1971 + ti * 17)
        wv, wf, wfm, wfuv = [], [], [], []  # windows
        for k in range(N_FLOORS):
            z0 = PODIUM_Z + k * FLOOR_H
            z1 = z0 + FLOOR_H
            Rk = R0 * (1.0 - 0.0075 * k)
            pts = pent_pts(cx, 0.0, Rk)
            # wall prism
            verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
            faces = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
            faces.append((4, 3, 2, 1, 0))
            new_mesh(f"Tower_{side_name}_Wall_{k+1:02d}", verts, faces, [m_pebble], coll)
            # corner pilasters
            pv, pf = [], []
            for (x, y) in pts:
                # thin vertical cylinder-ish octagon prism
                b = len(pv)
                for zz in (z0, z1):
                    for a in range(8):
                        ang = 2 * math.pi * a / 8
                        pv.append((x + 0.20 * math.cos(ang), y + 0.20 * math.sin(ang), zz))
                for a in range(8):
                    pf.append((b + a, b + (a + 1) % 8, b + 8 + (a + 1) % 8, b + 8 + a))
            new_mesh(f"Tower_{side_name}_Corners_{k+1:02d}", pv, pf, [m_pebble], coll)
            # cornice ring under roof
            Rc = Rk + 0.16
            pc = pent_pts(cx, 0.0, Rc)
            cv = [(x, y, z1 - 0.28) for x, y in pc] + [(x, y, z1 + 0.08) for x, y in pc]
            cf = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(9, 8, 7, 6, 5), (0, 1, 2, 3, 4)]
            new_mesh(f"Tower_{side_name}_Cornice_{k+1:02d}", cv, cf, [m_pebble], coll)
            # windows on 5 faces
            for fi in range(5):
                a, b = pts[fi], pts[(fi + 1) % 5]
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                dx, dy = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dy)
                tvec = (dx / L, dy / L)
                nvec = (dy / L, -dx / L)  # outward for CCW polygon
                lit = (rnd.random() < (0.16 if fi in (0, 1, 4) else 0.08))
                window_unit(wv, wf, wfm, wfuv, mid, tvec, nvec, z0 + 2.15, z0 + 3.85, 1.50, lit)
            # eave roof
            roof = roof_skirt(f"Tower_{side_name}_Eave_{k+1:02d}", cx, 0.0, Rk, z1 + 0.62, 1.42, 1.05, 0.66,
                              [m_tile, m_tile_under], coll, nu=8, nv=4, mat_top=0, mat_under=1, tip_ext=0.08)
            roof_ornaments(f"Tower_{side_name}_Eave_{k+1:02d}", cx, 0.0, Rk, z1 + 0.62, 1.42, 1.05, 0.66,
                           [m_tile], coll, horn_scale=1.0, mat_idx=0)
        # merge windows
        new_mesh(f"Tower_{side_name}_Windows", wv, wf, [m_glass_d, m_glass_l, m_frame, m_sill], coll, face_mats=wfm, face_uvs=wfuv)

        # ---------------- clock pavilion
        ztop = PODIUM_Z + N_FLOORS * FLOOR_H  # 48.80
        Rtop = R0 * (1.0 - 0.0075 * (N_FLOORS - 1))
        # balcony slab + balustrade
        pcb = pent_pts(cx, 0.0, Rtop + 0.55)
        bv = [(x, y, ztop - 0.05) for x, y in pcb] + [(x, y, ztop + 0.16) for x, y in pcb]
        bf = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(9, 8, 7, 6, 5), (0, 1, 2, 3, 4)]
        new_mesh(f"Tower_{side_name}_BalconySlab", bv, bf, [m_marble], coll)
        make_pent_balustrade(f"Tower_{side_name}_BalconyRail", cx, 0.0, Rtop + 0.38, ztop + 0.16, m_marble, coll, spacing=1.1)

        # clock stage body
        Rc = 4.25; zc0 = ztop + 0.16; zc1 = zc0 + 4.90
        pc = pent_pts(cx, 0.0, Rc)
        cv = [(x, y, zc0) for x, y in pc] + [(x, y, zc1) for x, y in pc]
        cf = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
        cf.append((4, 3, 2, 1, 0))
        new_mesh(f"Tower_{side_name}_ClockStage", cv, cf, [m_rose], coll)
        # corner pilasters + top band
        pv, pf = [], []
        for (x, y) in pc:
            b = len(pv)
            for zz in (zc0, zc1):
                for a in range(8):
                    ang = 2 * math.pi * a / 8
                    pv.append((x + 0.24 * math.cos(ang), y + 0.24 * math.sin(ang), zz))
            for a in range(8):
                pf.append((b + a, b + (a + 1) % 8, b + 8 + (a + 1) % 8, b + 8 + a))
        new_mesh(f"Tower_{side_name}_ClockCorners", pv, pf, [m_rose], coll)
        # frieze band
        pcb2 = pent_pts(cx, 0.0, Rc + 0.18)
        fv = [(x, y, zc1 - 0.42) for x, y in pcb2] + [(x, y, zc1 + 0.05) for x, y in pcb2]
        ff = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(9, 8, 7, 6, 5), (0, 1, 2, 3, 4)]
        new_mesh(f"Tower_{side_name}_ClockFrieze", fv, ff, [m_gold], coll)

        # clocks on faces 0, 1, 4
        clv, clf, clfm, cluv = [], [], [], []
        for fi in (0, 1, 4):
            a, b = pc[fi], pc[(fi + 1) % 5]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
            tvec = (dx / L, dy / L); nvec = (dy / L, -dx / L)
            zclock = zc0 + 2.45
            clock_unit(clv, clf, clfm, cluv, mid, tvec, nvec, zclock, 1.38, Rc, m_clock)
            # gold rim torus
            rv, rf = [], []
            ctr = (mid[0] + nvec[0] * 0.14, mid[1] + nvec[1] * 0.14, zclock)
            path = [(ctr[0] + tvec[0] * 1.41 * math.cos(2 * math.pi * i / 28), ctr[1] + tvec[1] * 1.41 * math.cos(2 * math.pi * i / 28),
                     ctr[2] + 1.41 * math.sin(2 * math.pi * i / 28)) for i in range(29)]
            tube_mesh_data(rv, rf, path, [0.085] * 29, sides=6)
            # decorative rosettes either side of clock
            for sgn in (-1, 1):
                rc = (ctr[0] + tvec[0] * sgn * 2.02, ctr[1] + tvec[1] * sgn * 2.02, ctr[2])
                rpath = [(rc[0] + tvec[0] * 0.23 * math.cos(2 * math.pi * i / 14), rc[1] + tvec[1] * 0.23 * math.cos(2 * math.pi * i / 14),
                          rc[2] + 0.23 * math.sin(2 * math.pi * i / 14)) for i in range(15)]
                tube_mesh_data(rv, rf, rpath, [0.055] * 15, sides=5)
                # centre boss
                tube_mesh_data(rv, rf, [(rc[0], rc[1], rc[2] - 0.01), (rc[0] + nvec[0] * 0.12, rc[1] + nvec[1] * 0.12, rc[2])],
                               [0.13, 0.05], sides=8)
            new_mesh(f"Tower_{side_name}_ClockTrim_{fi}", rv, rf, [m_gold], coll)
        new_mesh(f"Tower_{side_name}_ClockFaces", clv, clf, [m_clock], coll, face_mats=clfm, face_uvs=cluv)

        # lower roof of clock pavilion
        zr = zc1 + 0.02
        roof_skirt(f"Tower_{side_name}_ClockRoofLower", cx, 0.0, Rc + 0.08, zr + 0.68, 1.78, 1.05, 0.86,
                   [m_tile, m_tile_under], coll, nu=8, nv=4, mat_top=0, mat_under=1, tip_ext=0.15)
        roof_ornaments(f"Tower_{side_name}_ClockRoofLower", cx, 0.0, Rc + 0.08, zr + 0.68, 1.78, 1.05, 0.86,
                       [m_tile], coll, tip_ext=0.15, horn_scale=1.1, mat_idx=0)
        # upper drum
        zdr0 = zr + 0.12; zdr1 = zr + 1.32; Rdr = 2.62
        pd = pent_pts(cx, 0.0, Rdr)
        dv = [(x, y, zdr0) for x, y in pd] + [(x, y, zdr1) for x, y in pd]
        df = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(4, 3, 2, 1, 0)]
        new_mesh(f"Tower_{side_name}_UpperDrum", dv, df, [m_rose], coll)
        # small green band on drum
        pbd = pent_pts(cx, 0.0, Rdr + 0.05)
        bdv = [(x, y, zdr0 + 0.2) for x, y in pbd] + [(x, y, zdr0 + 0.62) for x, y in pbd]
        bdf = [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
        new_mesh(f"Tower_{side_name}_DrumBand", bdv, bdf, [m_tile], coll)
        # upper pyramid roof
        zub = zdr1 - 0.12; Hup = 3.0; Reave = Rdr + 1.85
        roof_pyramid(f"Tower_{side_name}_ClockRoofUpper", cx, 0.0, Reave, zub, Hup, 1.0,
                     [m_tile], coll, nu=8, nv=6, mat_top=0)
        roof_pyramid_ornaments(f"Tower_{side_name}_ClockRoofUpper", cx, 0.0, Reave, zub, Hup, 1.0,
                               [m_tile], coll, horn_scale=0.95, mat_idx=0)
        # finial
        apex_z = zub + Hup
        fv2, ff2 = [], []
        tube_mesh_data(fv2, ff2, [(cx, 0, apex_z - 0.05), (cx, 0, apex_z + 0.35), (cx, 0, apex_z + 0.62),
                                  (cx, 0, apex_z + 0.95)], [0.24, 0.17, 0.13, 0.035], sides=8)
        new_mesh(f"Tower_{side_name}_Finial", fv2, ff2, [m_gold], coll)

    # ---------------- central mast, star, flag
    apex_z = PODIUM_Z + N_FLOORS * FLOOR_H + 0.16 + 4.90 + 0.12 + 1.32 - 0.12 + 3.0
    star_z = apex_z + 3.22
    mast_top = star_z - 0.78
    mv, mf = [], []
    tube_mesh_data(mv, mf, [(0, 0.3, PODIUM_Z + 44.0), (0, 0.3, 54.8), (0, 0.3, mast_top - 2.0), (0, 0.3, mast_top)],
                   [0.34, 0.26, 0.16, 0.085], sides=10)
    for zz in (54.2, 56.0, mast_top - 3.2):
        tube_mesh_data(mv, mf, [(0, 0.3, zz - 0.12), (0, 0.3, zz + 0.12)], [0.33, 0.33], sides=10)
    new_mesh("Tower_Mast", mv, mf, [m_red_col], coll)

    # 3D red star at top
    sv, sf = [], []
    R_out = 1.02; R_in = 0.42; thick = 0.22
    ctr = (0, 0.3, star_z)
    # star lies in XZ plane, facing south (extruded along Y)
    front = len(sv)
    for i in range(10):
        ang = math.radians(90 + i * 36)  # start top point
        r = R_out if i % 2 == 0 else R_in
        sv.append((ctr[0] + r * math.cos(ang), ctr[1] - thick / 2, ctr[2] + r * math.sin(ang)))
    back = len(sv)
    for i in range(10):
        ang = math.radians(90 + i * 36)
        r = R_out if i % 2 == 0 else R_in
        sv.append((ctr[0] + r * math.cos(ang), ctr[1] + thick / 2, ctr[2] + r * math.sin(ang)))
    # front face fan (triangles to center point)
    fc = len(sv); sv.append((ctr[0], ctr[1] - thick / 2, ctr[2]))
    bc = len(sv); sv.append((ctr[0], ctr[1] + thick / 2, ctr[2]))
    for i in range(10):
        j = (i + 1) % 10
        sf.append((fc, front + j, front + i))
        sf.append((bc, back + i, back + j))
        sf.append((front + i, front + j, back + j, back + i))
    new_mesh("Tower_RedStar", sv, sf, [m_star], coll, recalc=True)

    # small flag under star on mast
    def make_flag(name, x0, y0, z0, w, h, waves=1.0, phase=0.0, nu=16, nv=10, mast_x=0.0):
        fv, ff, fuv = [], [], []
        for j in range(nv + 1):
            v = j / nv
            for i in range(nu + 1):
                u = i / nu
                xx = mast_x + 0.12 + u * w
                yy = y0 + 0.30 * math.sin(u * 5.0 * waves + phase + v * 0.8) * (u ** 0.8) * waves
                zz = z0 - v * h + 0.10 * math.sin(u * 4.2 * waves + phase) * u
                fv.append((xx, yy, zz))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; b = a + 1; c = a + nu + 2; d = a + nu + 1
                ff.append((a, b, c, d))
                fuv.append([(i / nu, 1 - j / nv), ((i + 1) / nu, 1 - j / nv), ((i + 1) / nu, 1 - (j + 1) / nv), (i / nu, 1 - (j + 1) / nv)])
        return new_mesh(name, fv, ff, [M.mat_cloth_flag()], coll, face_uvs=fuv, smooth=True)

    make_flag("Tower_MastFlag", 0, 0.3, mast_top - 1.65, 2.4, 1.6, waves=0.75, phase=0.4, nu=14, nv=8, mast_x=0.0)

    # ---------------- entrance pavilion at the foot of the stairs
    py = -17.5  # center y
    pw, pd = 8.8, 3.8
    z_floor = GZ
    # platform
    make_box_object("Tower_Gate_Platform", 0, py, z_floor, z_floor + 0.22, pw + 1.4, pd + 1.6, [m_marble], coll)
    # back wall + side walls + columns
    gv, gf, gfm = [], [], []
    add_box(gv, gf, 0, py + pd / 2 - 0.18, z_floor + 0.22, z_floor + 3.75, pw, 0.36, 0, gfm, 0)  # back
    add_box(gv, gf, -pw / 2 + 0.25, py, z_floor + 0.22, z_floor + 3.75, 0.5, pd, 0, gfm, 0)
    add_box(gv, gf, pw / 2 - 0.25, py, z_floor + 0.22, z_floor + 3.75, 0.5, pd, 0, gfm, 0)
    # lintel / beam
    add_box(gv, gf, 0, py - pd / 2 + 0.28, z_floor + 3.35, z_floor + 3.95, pw + 0.4, 0.5, 0, gfm, 0)
    new_mesh("Tower_Gate_Walls", gv, gf, [m_dark], coll, face_mats=gfm, recalc=True)
    # red columns
    cv2, cf2 = [], []
    for cxx in (-3.9, -1.45, 1.45, 3.9):
        tube_mesh_data(cv2, cf2, [(cxx, py - pd / 2 + 0.3, z_floor + 0.22), (cxx, py - pd / 2 + 0.3, z_floor + 3.55)], [0.21, 0.19], sides=10)
        # column base
        add_box(cv2, cf2, cxx, py - pd / 2 + 0.3, z_floor + 0.22, z_floor + 0.5, 0.55, 0.55, 0, None)
    new_mesh("Tower_Gate_Columns", cv2, cf2, [m_red_col], coll)
    # warm interior glow plane
    gv2 = [(-1.2, py + pd / 2 - 0.4, z_floor + 0.25), (1.2, py + pd / 2 - 0.4, z_floor + 0.25),
           (1.2, py + pd / 2 - 0.4, z_floor + 3.2), (-1.2, py + pd / 2 - 0.4, z_floor + 3.2)]
    new_mesh("Tower_Gate_Interior", gv2, [(0, 1, 2, 3)], [M.mat_emit("M_Gate_Warm", (1.0, 0.55, 0.25), 2.2)], coll)
    # gate roofs: double eave
    rect_hip_roof("Tower_Gate_RoofLower", 0, py, pw + 0.8, pd + 1.0, z_floor + 3.9, 0.72, 1.25, 0.52,
                  [m_tile, m_tile_under], coll, mat_top=0, mat_under=1)
    make_box_object("Tower_Gate_UpperDrum", 0, py, z_floor + 4.35, z_floor + 4.95, 5.2, 2.2, [m_red_col], coll)
    rect_hip_roof("Tower_Gate_RoofUpper", 0, py, 5.2, 2.2, z_floor + 4.9, 1.05, 1.05, 0.55,
                  [m_tile, m_tile_under], coll, mat_top=0, mat_under=1)
    # plaque + banner
    def sign_plane(name, cx_, cy_, zc, w, h, tex_file, strength=2.0, face_south=True, coll_=coll):
        if face_south:
            vs = [(cx_ - w / 2, cy_, zc - h / 2), (cx_ + w / 2, cy_, zc - h / 2), (cx_ + w / 2, cy_, zc + h / 2), (cx_ - w / 2, cy_, zc + h / 2)]
        else:
            vs = [(cx_ + w / 2, cy_, zc - h / 2), (cx_ - w / 2, cy_, zc - h / 2), (cx_ - w / 2, cy_, zc + h / 2), (cx_ + w / 2, cy_, zc + h / 2)]
        return new_mesh(name, vs, [(0, 1, 2, 3)], [M.mat_tex_emit(f"M_Tex_{tex_file}_{strength}", tex_file, strength)], coll_, face_uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    sign_plane("Tower_Gate_Plaque", 0, py - pd / 2 - 0.02, z_floor + 3.42, 3.3, 0.78, "plaque_museum.png", 1.2)
    sign_plane("Tower_Gate_Banner", 0, py - pd / 2 - 0.08, z_floor + 2.95, 7.4, 0.86, "banner_red.png", 1.0)
    # red lanterns hanging under eave
    lv, lf = [], []
    for lx in (-3.3, -2.2, 2.2, 3.3):
        tube_mesh_data(lv, lf, [(lx, py - pd / 2 - 0.1, z_floor + 2.85), (lx, py - pd / 2 - 0.1, z_floor + 2.92)], [0.25, 0.25], sides=10)
    new_mesh("Tower_Gate_Lanterns", lv, lf, [M.mat_emit("M_Lantern_Red", (1.0, 0.12, 0.04), 3.0)], coll)

    # ---------------- front plaza flagpole (at y=-25.5)
    fx, fy = 0.0, -29.0
    fv, ff = [], []
    tube_mesh_data(fv, ff, [(fx, fy, GZ), (fx, fy, 8.0), (fx, fy, 19.2)], [0.13, 0.105, 0.07], sides=12)
    # base plinth
    add_box(fv, ff, fx, fy, GZ, GZ + 0.65, 1.6, 1.6, 0, None)
    add_box(fv, ff, fx, fy, GZ + 0.65, GZ + 0.95, 1.15, 1.15, 0, None)
    tube_mesh_data(fv, ff, [(fx, fy, 19.2), (fx, fy, 19.55)], [0.14, 0.02], sides=10)
    new_mesh("Plaza_Flagpole", fv, ff, [M.mat_simple("M_Flagpole_Steel", (0.55, 0.57, 0.58), rough=0.25, metallic=1.0)], coll)
    make_flag("Plaza_Flag", fx, fy, 19.0, 4.7, 3.13, waves=1.0, phase=0.8, nu=22, nv=12, mast_x=fx)

    print("Tower built. objects in collection:", len(coll.objects))
    return coll
