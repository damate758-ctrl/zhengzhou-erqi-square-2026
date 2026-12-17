"""Procedural + texture based materials for the 2026 Erqi Square reconstruction."""
import bpy, os, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "assets", "textures")
_CACHE = {}


# ------------------------------------------------------------------ helpers
def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (560, 0)
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return m, nt, bsdf, out


def _set(nt, sock, val):
    if isinstance(val, bpy.types.NodeSocket):
        nt.links.new(val, sock)
    else:
        try:
            sock.default_value = val
        except Exception:
            if isinstance(val, (int, float)):
                sock.default_value = (val, val, val, 1.0)
            else:
                raise


def _mix(nt, fac, c1, c2, blend="MIX"):
    n = nt.nodes.new("ShaderNodeMixRGB"); n.blend_type = blend
    _set(nt, n.inputs[0], fac); _set(nt, n.inputs[1], c1); _set(nt, n.inputs[2], c2)
    return n.outputs[0]


def _ramp(nt, fac, stops, interp="LINEAR"):
    n = nt.nodes.new("ShaderNodeValToRGB"); n.color_ramp.interpolation = interp
    el = n.color_ramp.elements
    while len(el) > 1:
        el.remove(el[-1])
    el[0].position = stops[0][0]; el[0].color = stops[0][1]
    for pos, col in stops[1:]:
        e = el.new(pos); e.color = col
    _set(nt, n.inputs[0], fac)
    return n.outputs[0]


def _noise(nt, vec, scale=1.0, detail=4.0, rough=0.55, distortion=0.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = distortion
    return n


def _mapping(nt, vec, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
    n = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Location"].default_value = loc
    n.inputs["Rotation"].default_value = rot
    return n


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    _set(nt, n.inputs[0], a)
    if b is not None:
        _set(nt, n.inputs[1], b)
    return n.outputs[0]


def _bump(nt, height, strength=0.3, distance=0.02, normal=None):
    n = nt.nodes.new("ShaderNodeBump")
    n.inputs["Strength"].default_value = strength
    n.inputs["Distance"].default_value = distance
    _set(nt, n.inputs["Height"], height)
    if normal is not None:
        nt.links.new(normal, n.inputs["Normal"])
    return n.outputs[0]


def _uv(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return tc


def _obj(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return tc.outputs["Object"]


def _sep(nt, vec):
    n = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, n.inputs[0])
    return n.outputs


def _combine(nt, x, y, z):
    n = nt.nodes.new("ShaderNodeCombineXYZ")
    _set(nt, n.inputs[0], x); _set(nt, n.inputs[1], y); _set(nt, n.inputs[2], z)
    return n.outputs[0]


def _image(nt, filename, colorspace="sRGB", vec=None, extension="REPEAT"):
    img = bpy.data.images.load(os.path.join(TEX, filename), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = img
    n.extension = extension
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    return n


def _cached(name, builder):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    return builder()


# ------------------------------------------------------------------ stone / tower materials
def mat_pebble():
    def build():
        m, nt, bsdf, _ = _mat("M_Pebble_White")
        obj = _obj(nt)
        sep = _sep(nt, obj)
        z = sep[2]
        # vertical rain streaks: stretched noise along Z
        streak_vec = _mapping(nt, obj, scale=(3.2, 3.2, 0.28)).outputs[0]
        n_streak = _noise(nt, streak_vec, scale=1.0, detail=6.0, rough=0.62, distortion=0.3)
        streak_mask = _ramp(nt, n_streak.outputs["Factor"], [(0.47, (0, 0, 0, 1)), (0.70, (1, 1, 1, 1))])
        # broad blotchy aging
        n_broad = _noise(nt, obj, scale=0.55, detail=5.0, rough=0.6)
        broad = _ramp(nt, n_broad.outputs["Factor"], [(0.35, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        # base cream / off-white dry-pebble
        cream = (0.77, 0.705, 0.585, 1)
        grime = (0.33, 0.30, 0.255, 1)
        c = _mix(nt, _math(nt, "MULTIPLY", streak_mask, 0.72), cream, grime)
        c = _mix(nt, _math(nt, "MULTIPLY", broad, 0.46), c, (0.52, 0.48, 0.41, 1))
        # horizontal grime bands (weathering under cornices)
        n_hor = _noise(nt, _mapping(nt, obj, scale=(0.28, 0.28, 5.5)).outputs[0], scale=1.0, detail=5.0, rough=0.62)
        hor_mask = _ramp(nt, n_hor.outputs["Factor"], [(0.50, (0, 0, 0, 1)), (0.74, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", hor_mask, 0.30), c, (0.36, 0.33, 0.28, 1))
        # algae / damp at base (z 0..2.2m)
        low = _ramp(nt, z, [(0.2, (1, 1, 1, 1)), (2.4, (0, 0, 0, 1))])
        n_moss = _noise(nt, obj, scale=2.6, detail=5.0, rough=0.7)
        moss_mask = _math(nt, "MULTIPLY", low, _ramp(nt, n_moss.outputs["Factor"], [(0.45, (0, 0, 0, 1)), (0.7, (1, 1, 1, 1))]))
        c = _mix(nt, _math(nt, "MULTIPLY", moss_mask, 0.55), c, (0.20, 0.25, 0.13, 1))
        # faint warm rust/ochre drips
        n_rust = _noise(nt, _mapping(nt, obj, scale=(6.0, 6.0, 0.45)).outputs[0], scale=1.4, detail=4.0, rough=0.6)
        rust_mask = _ramp(nt, n_rust.outputs["Factor"], [(0.62, (0, 0, 0, 1)), (0.78, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", rust_mask, 0.25), c, (0.50, 0.36, 0.20, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.86
        # pebble grain bump
        n_grain = _noise(nt, obj, scale=42.0, detail=3.0, rough=0.7)
        n_coarse = _noise(nt, obj, scale=5.5, detail=3.0, rough=0.6)
        h = _math(nt, "ADD", _math(nt, "MULTIPLY", n_grain.outputs["Factor"], 0.65),
                  _math(nt, "MULTIPLY", n_coarse.outputs["Factor"], 0.35))
        bmp = _bump(nt, h, strength=0.85, distance=0.028)
        nt.links.new(bmp, bsdf.inputs["Normal"])
        return m
    return _cached("M_Pebble_White", build)


def mat_roof_tile():
    def build():
        m, nt, bsdf, _ = _mat("M_RoofTile_Green")
        uv = _uv(nt).outputs["UV"]
        sep = _sep(nt, uv)
        u, v = sep[0], sep[1]
        # tile ribs along U
        rib = _math(nt, "SINE", _math(nt, "MULTIPLY", u, 2 * math.pi / 0.34))
        rib01 = _math(nt, "MULTIPLY", _math(nt, "ADD", rib, 1.0), 0.5)
        rib_sharp = _math(nt, "POWER", rib01, 0.6)
        deep = (0.016, 0.095, 0.052, 1)
        jade = (0.095, 0.39, 0.205, 1)
        c = _mix(nt, _math(nt, "MULTIPLY", rib_sharp, 0.85), deep, jade)
        # glaze variation & weathering
        n_w = _noise(nt, _mapping(nt, uv, scale=(0.55, 0.8, 1)).outputs[0], scale=1.0, detail=5.0, rough=0.6)
        weather = _ramp(nt, n_w.outputs["Factor"], [(0.48, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", weather, 0.34), c, (0.11, 0.16, 0.09, 1))
        # pale lichen / efflorescence spots
        n_l = _noise(nt, uv, scale=3.2, detail=4.0, rough=0.65)
        lich = _ramp(nt, n_l.outputs["Factor"], [(0.70, (0, 0, 0, 1)), (0.80, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", lich, 0.22), c, (0.36, 0.42, 0.31, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        rough = _math(nt, "ADD", 0.13, _math(nt, "ADD", _math(nt, "MULTIPLY", weather, 0.30), _math(nt, "MULTIPLY", rib01, 0.12)))
        nt.links.new(rough, bsdf.inputs["Roughness"])
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.08
        n_fine = _noise(nt, uv, scale=16.0, detail=2.0, rough=0.5)
        h = _math(nt, "ADD", _math(nt, "MULTIPLY", rib_sharp, 0.8), _math(nt, "MULTIPLY", n_fine.outputs["Factor"], 0.2))
        nt.links.new(_bump(nt, h, strength=0.7, distance=0.045), bsdf.inputs["Normal"])
        return m
    return _cached("M_RoofTile_Green", build)


def mat_marble():
    def build():
        m, nt, bsdf, _ = _mat("M_Marble_White")
        obj = _obj(nt)
        n1 = _noise(nt, obj, scale=1.4, detail=6.0, rough=0.6, distortion=1.2)
        vein = _ramp(nt, n1.outputs["Factor"], [(0.30, (0.80, 0.81, 0.79, 1)), (0.55, (0.62, 0.63, 0.62, 1)), (0.75, (0.78, 0.78, 0.76, 1))])
        streak = _noise(nt, _mapping(nt, obj, scale=(4.5, 4.5, 0.3)).outputs[0], scale=1.0, detail=5.0, rough=0.6)
        dirt = _ramp(nt, streak.outputs["Factor"], [(0.50, (0, 0, 0, 1)), (0.74, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", dirt, 0.5), vein, (0.34, 0.34, 0.31, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.36
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.15
        nt.links.new(_bump(nt, n1.outputs["Factor"], strength=0.08, distance=0.01), bsdf.inputs["Normal"])
        return m
    return _cached("M_Marble_White", build)


def mat_granite(name="M_Granite_Plaza", base=(0.155, 0.162, 0.172), dark=(0.085, 0.09, 0.10), brick_w=1.2, row_h=0.6, wet=True):
    def build():
        m, nt, bsdf, _ = _mat(name)
        obj = _obj(nt)
        sep = _sep(nt, obj)
        vec = _combine(nt, sep[0], sep[1], 0.0)
        brick = nt.nodes.new("ShaderNodeTexBrick")
        nt.links.new(vec, brick.inputs["Vector"])
        brick.offset = 0.5; brick.squash = 1.0
        brick.inputs["Color1"].default_value = (*base, 1)
        brick.inputs["Color2"].default_value = (*dark, 1)
        brick.inputs["Mortar"].default_value = (0.032, 0.033, 0.038, 1)
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Mortar Size"].default_value = 0.016
        brick.inputs["Mortar Smooth"].default_value = 0.1
        brick.inputs["Bias"].default_value = 0.0
        brick.inputs["Brick Width"].default_value = brick_w
        brick.inputs["Row Height"].default_value = row_h
        c = brick.outputs["Color"]
        # large scale tonal variation
        n_var = _noise(nt, vec, scale=0.12, detail=5.0, rough=0.6)
        c = _mix(nt, _math(nt, "MULTIPLY", n_var.outputs["Factor"], 0.35), c, (0.10, 0.11, 0.12, 1))
        n_warm = _noise(nt, vec, scale=0.045, detail=3.0, rough=0.5)
        c = _mix(nt, _math(nt, "MULTIPLY", n_warm.outputs["Factor"], 0.20), c, (0.20, 0.185, 0.165, 1))
        if wet:
            # puddle mask from two noises
            pn = _noise(nt, _mapping(nt, vec, scale=(1.0, 0.8, 1)).outputs[0], scale=0.075, detail=5.0, rough=0.62, distortion=0.35)
            pn2 = _noise(nt, vec, scale=0.55, detail=4.0, rough=0.6)
            pmask = _ramp(nt, pn.outputs["Factor"], [(0.44, (0, 0, 0, 1)), (0.56, (1, 1, 1, 1))])
            pmask = _math(nt, "MULTIPLY", pmask, _ramp(nt, pn2.outputs["Factor"], [(0.30, (0, 0, 0, 1)), (0.62, (1, 1, 1, 1))]))
            c = _mix(nt, _math(nt, "MULTIPLY", pmask, 0.55), c, (0.06, 0.07, 0.08, 1))
            rough = _mix(nt, pmask, (0.28, 0.28, 0.28, 1), (0.018, 0.018, 0.018, 1))
            nt.links.new(rough, bsdf.inputs["Roughness"])
            bsdf.inputs["Coat Weight"].default_value = 0.35
            bsdf.inputs["Coat Roughness"].default_value = 0.06
        else:
            bsdf.inputs["Roughness"].default_value = 0.36
        nt.links.new(c, bsdf.inputs["Base Color"])
        # subtle paver relief, damped in puddles
        n_fine = _noise(nt, vec, scale=7.0, detail=3.0, rough=0.55)
        h = _math(nt, "ADD", _math(nt, "MULTIPLY", brick.outputs["Factor"], -0.8), _math(nt, "MULTIPLY", n_fine.outputs["Factor"], 0.12))
        nt.links.new(_bump(nt, h, strength=0.35, distance=0.012), bsdf.inputs["Normal"])
        return m
    return _cached(name, build)


def mat_puddle():
    def build():
        m, nt, bsdf, _ = _mat("M_Puddle_Water")
        bsdf.inputs["Base Color"].default_value = (0.012, 0.015, 0.02, 1)
        bsdf.inputs["Roughness"].default_value = 0.015
        bsdf.inputs["IOR"].default_value = 1.333
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.01
        obj = _obj(nt)
        n = _noise(nt, obj, scale=7.0, detail=2.0, rough=0.5)
        nt.links.new(_bump(nt, n.outputs["Factor"], strength=0.025, distance=0.01), bsdf.inputs["Normal"])
        return m
    return _cached("M_Puddle_Water", build)


def mat_asphalt():
    def build():
        m, nt, bsdf, _ = _mat("M_Asphalt_Wet")
        obj = _obj(nt)
        n1 = _noise(nt, obj, scale=0.07, detail=5.0, rough=0.62, distortion=0.3)
        pmask = _ramp(nt, n1.outputs["Factor"], [(0.50, (0, 0, 0, 1)), (0.60, (1, 1, 1, 1))])
        n2 = _noise(nt, obj, scale=18.0, detail=3.0, rough=0.7)
        base = _mix(nt, _math(nt, "MULTIPLY", n2.outputs["Factor"], 0.35), (0.032, 0.035, 0.04, 1), (0.07, 0.072, 0.075, 1))
        base = _mix(nt, _math(nt, "MULTIPLY", pmask, 0.6), base, (0.018, 0.02, 0.024, 1))
        nt.links.new(base, bsdf.inputs["Base Color"])
        rough = _mix(nt, pmask, (0.32, 0.32, 0.32, 1), (0.035, 0.035, 0.035, 1))
        nt.links.new(rough, bsdf.inputs["Roughness"])
        bsdf.inputs["Coat Weight"].default_value = 0.3
        bsdf.inputs["Coat Roughness"].default_value = 0.08
        h = _math(nt, "ADD", _math(nt, "MULTIPLY", n2.outputs["Factor"], 0.6), _math(nt, "MULTIPLY", n1.outputs["Factor"], 0.4))
        nt.links.new(_bump(nt, h, strength=0.3, distance=0.015), bsdf.inputs["Normal"])
        return m
    return _cached("M_Asphalt_Wet", build)


def mat_simple(name, color, rough=0.6, metallic=0.0, coat=0.0, coat_rough=0.05, emission=None, emission_strength=0.0,
               transmission=0.0, alpha=1.0, ior=1.45):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
        bsdf.inputs["IOR"].default_value = ior
        if transmission > 0:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        if alpha < 1.0:
            bsdf.inputs["Alpha"].default_value = alpha
        if emission is not None:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        return m
    return _cached(name, build)


def mat_emit(name, color, strength=5.0):
    return mat_simple(name, (0.02, 0.02, 0.02), rough=0.4, emission=color, emission_strength=strength)


def mat_metal():
    def build():
        m, nt, bsdf, _ = _mat("M_Metal_Dark")
        bsdf.inputs["Base Color"].default_value = (0.035, 0.04, 0.045, 1)
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.32
        obj = _obj(nt)
        n = _noise(nt, obj, scale=3.0, detail=4.0, rough=0.6)
        nt.links.new(_bump(nt, n.outputs["Factor"], strength=0.12, distance=0.005), bsdf.inputs["Normal"])
        return m
    return _cached("M_Metal_Dark", build)


def mat_glass_arch():
    def build():
        m, nt, bsdf, _ = _mat("M_Glass_Arch")
        bsdf.inputs["Base Color"].default_value = (0.62, 0.74, 0.80, 1)
        bsdf.inputs["Roughness"].default_value = 0.04
        bsdf.inputs["Transmission Weight"].default_value = 0.88
        bsdf.inputs["IOR"].default_value = 1.45
        return m
    return _cached("M_Glass_Arch", build)


def mat_glass_dark():
    return mat_simple("M_Glass_Dark", (0.015, 0.022, 0.03), rough=0.05, metallic=0.55, coat=1.0, coat_rough=0.02)


# ------------------------------------------------------------------ vegetation / props
def mat_leaf(name="M_Tree_Leaf", c1=(0.025, 0.075, 0.03), c2=(0.09, 0.17, 0.055)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        obj = _obj(nt)
        n = _noise(nt, obj, scale=2.2, detail=5.0, rough=0.65)
        c = _ramp(nt, n.outputs["Factor"], [(0.30, (*c1, 1)), (0.72, (*c2, 1))])
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.38
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.15
        n2 = _noise(nt, obj, scale=14.0, detail=3.0, rough=0.6)
        nt.links.new(_bump(nt, n2.outputs["Factor"], strength=0.5, distance=0.06), bsdf.inputs["Normal"])
        return m
    return _cached(name, build)


def mat_trunk():
    def build():
        m, nt, bsdf, _ = _mat("M_Trunk")
        obj = _obj(nt)
        n = _noise(nt, _mapping(nt, obj, scale=(5, 5, 0.8)).outputs[0], scale=3.0, detail=5.0, rough=0.65)
        c = _ramp(nt, n.outputs["Factor"], [(0.3, (0.035, 0.028, 0.022, 1)), (0.72, (0.12, 0.10, 0.085, 1))])
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        nt.links.new(_bump(nt, n.outputs["Factor"], strength=0.5, distance=0.03), bsdf.inputs["Normal"])
        return m
    return _cached("M_Trunk", build)


# ------------------------------------------------------------------ emissive image materials
def mat_tex_emit(name, filename, strength=6.0, base_mix=0.05, tint=(1, 1, 1)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        tex = _image(nt, filename)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Coat Weight"].default_value = 0.4
        return m
    return _cached(name, build)


def mat_tex_lit(name, filename, rough=0.55, strength=0.0):
    """Non-emissive or softly emissive textured sign board."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        tex = _image(nt, filename)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if strength > 0:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Roughness"].default_value = rough
        return m
    return _cached(name, build)


def mat_cloth_flag():
    if "M_Flag_China" in bpy.data.materials:
        return bpy.data.materials["M_Flag_China"]

    def build():
        m, nt, bsdf, _ = _mat("M_Flag_China")
        tex = _image(nt, "flag_china.png")
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.25
        bsdf.inputs["Roughness"].default_value = 0.65
        return m
    return _cached("M_Flag_China", build)


# ------------------------------------------------------------------ building facades
FACADE_STYLES = {
    # name: wall_rgb, glass1, glass2, brick_w, row_h, mortar, metallic, rough_glass, lit_strength
    "glass_blue": ((0.055, 0.075, 0.105), (0.035, 0.10, 0.20), (0.07, 0.19, 0.34), 1.7, 3.9, 0.07, 0.88, 0.055, 2.6),
    "glass_teal": ((0.06, 0.09, 0.10), (0.03, 0.11, 0.14), (0.06, 0.19, 0.22), 1.7, 3.9, 0.07, 0.88, 0.055, 2.5),
    "glass_dark": ((0.035, 0.04, 0.05), (0.02, 0.03, 0.045), (0.045, 0.065, 0.09), 1.8, 4.0, 0.07, 0.88, 0.05, 2.8),
    "stone_beige": ((0.52, 0.44, 0.33), (0.045, 0.055, 0.07), (0.075, 0.085, 0.10), 3.1, 3.7, 0.62, 0.55, 0.12, 2.8),
    "stone_warm": ((0.58, 0.47, 0.36), (0.05, 0.06, 0.075), (0.08, 0.09, 0.105), 2.9, 3.6, 0.58, 0.55, 0.12, 2.6),
    "panel_white": ((0.62, 0.63, 0.63), (0.04, 0.055, 0.075), (0.07, 0.085, 0.105), 3.0, 3.8, 0.55, 0.60, 0.10, 2.8),
    "panel_gray": ((0.38, 0.40, 0.41), (0.04, 0.05, 0.065), (0.065, 0.08, 0.095), 3.0, 3.7, 0.58, 0.60, 0.10, 3.0),
    "concrete": ((0.33, 0.34, 0.34), (0.04, 0.05, 0.06), (0.065, 0.075, 0.09), 3.3, 3.5, 0.70, 0.50, 0.14, 2.6),
    "brick_red": ((0.30, 0.155, 0.11), (0.045, 0.055, 0.065), (0.07, 0.08, 0.09), 2.7, 3.4, 0.55, 0.50, 0.13, 2.4),
    "dehua_dark": ((0.10, 0.095, 0.09), (0.05, 0.055, 0.07), (0.08, 0.085, 0.10), 2.6, 3.5, 0.48, 0.62, 0.10, 3.4),
    "dehua_cream": ((0.50, 0.44, 0.36), (0.045, 0.05, 0.065), (0.07, 0.08, 0.095), 2.6, 3.4, 0.50, 0.55, 0.12, 3.0),
}


def mat_facade(style, seed=0):
    name = f"M_Facade_{style}_{seed % 6}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    wall, g1, g2, bw, rh, mortar, metal, rglass, lit_s = FACADE_STYLES[style]

    def build():
        m, nt, bsdf, _ = _mat(name)
        uv = _uv(nt).outputs["UV"]
        vec = _mapping(nt, uv, loc=((seed % 7) * 0.37, (seed % 5) * 0.53, 0)).outputs[0]
        # glass / window bricks
        brick = nt.nodes.new("ShaderNodeTexBrick")
        nt.links.new(vec, brick.inputs["Vector"])
        brick.offset = 0.5; brick.squash = 1.0
        brick.inputs["Color1"].default_value = (*g1, 1)
        brick.inputs["Color2"].default_value = (*g2, 1)
        brick.inputs["Mortar"].default_value = (*wall, 1)
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Mortar Size"].default_value = mortar
        brick.inputs["Mortar Smooth"].default_value = 0.15
        brick.inputs["Brick Width"].default_value = bw
        brick.inputs["Row Height"].default_value = rh
        # lit windows mask: deterministic per-window white noise
        sep_uv = _sep(nt, uv)
        cu = _math(nt, "FLOOR", _math(nt, "DIVIDE", _math(nt, "ADD", sep_uv[0], (seed % 7) * 0.37), bw))
        cv = _math(nt, "FLOOR", _math(nt, "DIVIDE", _math(nt, "ADD", sep_uv[1], (seed % 5) * 0.53), rh))
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
        nt.links.new(_combine(nt, cu, cv, float(seed % 97) * 0.137), wn.inputs["Vector"])
        lit = _ramp(nt, wn.outputs["Value"], [(0.915, (0, 0, 0, 1)), (0.945, (1, 1, 1, 1))])
        # wall / glass color
        c = brick.outputs["Color"]
        # grime & weathering streaks
        obj = _obj(nt)
        n_grime = _noise(nt, _mapping(nt, uv, scale=(0.6, 0.16, 1)).outputs[0], scale=1.0, detail=5.0, rough=0.62)
        grime = _ramp(nt, n_grime.outputs["Factor"], [(0.45, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", grime, 0.30), c, (0.10, 0.10, 0.095, 1))
        n_broad = _noise(nt, obj, scale=0.035, detail=4.0, rough=0.55)
        c = _mix(nt, _math(nt, "MULTIPLY", n_broad.outputs["Factor"], 0.22), c, (0.20, 0.20, 0.19, 1))
        # lit windows warm tint
        c = _mix(nt, _math(nt, "MULTIPLY", lit, 0.45), c, (1.0, 0.72, 0.42, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        # emission only on glass bricks that are lit
        inv = _math(nt, "SUBTRACT", 1.0, brick.outputs["Factor"], clamp=True)
        estr = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", lit, inv), _math(nt, "MULTIPLY", lit_s, 0.62))
        nt.links.new(_combine(nt, 1.0, 0.68, 0.36), bsdf.inputs["Emission Color"])
        nt.links.new(estr, bsdf.inputs["Emission Strength"])
        # roughness / metallic
        rough = _mix(nt, brick.outputs["Factor"], (rglass, rglass, rglass, 1), (0.78, 0.78, 0.78, 1))
        nt.links.new(rough, bsdf.inputs["Roughness"])
        met = _math(nt, "MULTIPLY", inv, metal)
        nt.links.new(met, bsdf.inputs["Metallic"])
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.12
        # mortar recess bump
        h = _math(nt, "MULTIPLY", brick.outputs["Factor"], -0.8)
        nt.links.new(_bump(nt, h, strength=0.35, distance=0.06), bsdf.inputs["Normal"])
        return m
    return _cached(name, build)


def mat_storefront(seed=0):
    name = f"M_Storefront_{seed % 5}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        uv = _uv(nt).outputs["UV"]
        vec = _mapping(nt, uv, loc=((seed % 5) * 0.27, 0, 0), scale=(0.145, 0.235, 1)).outputs[0]
        tex = _image(nt, "shop_window.png", vec=vec)
        brick = nt.nodes.new("ShaderNodeTexBrick")
        nt.links.new(_mapping(nt, uv, loc=((seed % 5) * 0.27, 0, 0)).outputs[0], brick.inputs["Vector"])
        brick.offset = 0.0
        brick.inputs["Color1"].default_value = (0.03, 0.03, 0.035, 1)
        brick.inputs["Color2"].default_value = (0.03, 0.03, 0.035, 1)
        brick.inputs["Mortar"].default_value = (0.9, 0.9, 0.9, 1)
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Mortar Size"].default_value = 0.55
        brick.inputs["Mortar Smooth"].default_value = 0.1
        brick.inputs["Brick Width"].default_value = 3.4
        brick.inputs["Row Height"].default_value = 4.6
        glass = _math(nt, "SUBTRACT", 1.0, brick.outputs["Factor"], clamp=True)
        # emission
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        estr = _math(nt, "MULTIPLY", glass, 0.72)
        nt.links.new(estr, bsdf.inputs["Emission Strength"])
        c = _mix(nt, glass, (0.025, 0.025, 0.03, 1), tex.outputs["Color"])
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.18
        bsdf.inputs["Coat Weight"].default_value = 0.4
        return m
    return _cached(name, build)


def mat_roof():
    def build():
        m, nt, bsdf, _ = _mat("M_Roof_Concrete")
        obj = _obj(nt)
        n = _noise(nt, obj, scale=0.35, detail=5.0, rough=0.62)
        c = _ramp(nt, n.outputs["Factor"], [(0.3, (0.028, 0.031, 0.036, 1)), (0.72, (0.072, 0.078, 0.088, 1))])
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.45
        bsdf.inputs["Coat Weight"].default_value = 0.2
        nt.links.new(_bump(nt, n.outputs["Factor"], strength=0.3, distance=0.04), bsdf.inputs["Normal"])
        return m
    return _cached("M_Roof_Concrete", build)


def mat_road_paint(name="M_RoadPaint_White", color=(0.72, 0.72, 0.68)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    def build():
        m, nt, bsdf, _ = _mat(name)
        obj = _obj(nt)
        n = _noise(nt, obj, scale=0.9, detail=5.0, rough=0.65)
        c = _ramp(nt, n.outputs["Factor"], [(0.35, (*color, 1)), (0.68, (0.28, 0.28, 0.27, 1))])
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.38
        bsdf.inputs["Coat Weight"].default_value = 0.3
        return m
    return _cached(name, build)


def mat_water_feature():
    def build():
        m, nt, bsdf, _ = _mat("M_Water_Feature")
        bsdf.inputs["Base Color"].default_value = (0.010, 0.040, 0.055, 1)
        bsdf.inputs["Roughness"].default_value = 0.025
        bsdf.inputs["IOR"].default_value = 1.333
        bsdf.inputs["Coat Weight"].default_value = 0.8
        obj = _obj(nt)
        n = _noise(nt, obj, scale=3.5, detail=2.0, rough=0.5)
        nt.links.new(_bump(nt, n.outputs["Factor"], strength=0.06, distance=0.02), bsdf.inputs["Normal"])
        return m
    return _cached("M_Water_Feature", build)


def mat_pebble_rose():
    """Rose/pink dry-pebble relief stone used on the clock pavilion stages."""
    def build():
        m, nt, bsdf, _ = _mat("M_Pebble_Rose")
        obj = _obj(nt)
        streak_vec = _mapping(nt, obj, scale=(3.5, 3.5, 0.3)).outputs[0]
        n_streak = _noise(nt, streak_vec, scale=1.0, detail=6.0, rough=0.62, distortion=0.3)
        streak_mask = _ramp(nt, n_streak.outputs["Factor"], [(0.48, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        c = _mix(nt, _math(nt, "MULTIPLY", streak_mask, 0.5), (0.58, 0.35, 0.28, 1), (0.26, 0.17, 0.14, 1))
        n = _noise(nt, obj, scale=0.9, detail=5.0, rough=0.6)
        c = _mix(nt, _math(nt, "MULTIPLY", n.outputs["Factor"], 0.35), c, (0.70, 0.46, 0.36, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.82
        n_grain = _noise(nt, obj, scale=40.0, detail=3.0, rough=0.7)
        nt.links.new(_bump(nt, n_grain.outputs["Factor"], strength=0.5, distance=0.02), bsdf.inputs["Normal"])
        return m
    return _cached("M_Pebble_Rose", build)


def mat_clock_face():
    if "M_Clock_Face" in bpy.data.materials:
        return bpy.data.materials["M_Clock_Face"]

    def build():
        m, nt, bsdf, _ = _mat("M_Clock_Face")
        tex = _image(nt, "clock_face.png")
        c = _mix(nt, 0.46, tex.outputs["Color"], (0.12, 0.10, 0.08, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        nt.links.new(c, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.25
        bsdf.inputs["Roughness"].default_value = 0.35
        return m
    return _cached("M_Clock_Face", build)


def mat_grass():
    if "M_Grass_Wet" in bpy.data.materials:
        return bpy.data.materials["M_Grass_Wet"]

    def build():
        m, nt, bsdf, _ = _mat("M_Grass_Wet")
        obj = _obj(nt)
        n1 = _noise(nt, obj, scale=0.35, detail=5.0, rough=0.65)
        c = _ramp(nt, n1.outputs["Factor"], [(0.32, (0.022, 0.055, 0.024, 1)), (0.68, (0.075, 0.125, 0.05, 1))])
        n2 = _noise(nt, obj, scale=7.0, detail=4.0, rough=0.6)
        c = _mix(nt, _math(nt, "MULTIPLY", n2.outputs["Factor"], 0.35), c, (0.12, 0.12, 0.055, 1))
        nt.links.new(c, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.5
        bsdf.inputs["Coat Weight"].default_value = 0.25
        nt.links.new(_bump(nt, n2.outputs["Factor"], strength=0.6, distance=0.04), bsdf.inputs["Normal"])
        return m
    return _cached("M_Grass_Wet", build)
