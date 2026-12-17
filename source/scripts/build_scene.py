"""Assemble the full 2026 Zhengzhou Erqi Square district scene, lights, cameras, save .blend."""
import bpy, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import materials as M
import tower, city_ground, city_buildings, props

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND = os.path.join(ROOT, "blend", "Zhengzhou_Erqi_Square_2026.blend")


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def add_area_light(coll, name, loc, target, size, energy, color, size_y=None, spread=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = color
    if size_y is not None:
        ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size_y
    else:
        ld.size = size
    if spread is not None:
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld); ob.location = loc; coll.objects.link(ob)
    look_at(ob, target)
    return ob


def add_spot(coll, name, loc, target, energy, color, angle=50, blend=0.6, radius=0.4):
    ld = bpy.data.lights.new(name, 'SPOT'); ld.energy = energy; ld.color = color
    ld.spot_size = math.radians(angle); ld.spot_blend = blend; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); ob.location = loc; coll.objects.link(ob)
    look_at(ob, target)
    return ob


def add_point(coll, name, loc, energy, color, radius=0.4):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); ob.location = loc; coll.objects.link(ob)
    return ob


def build_world(scene):
    w = bpy.data.worlds.new("World_RainyDusk"); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (1000, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (760, 60)
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    # direction
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-700, 120)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    # vertical sky gradient
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-420, 180)
    el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.24, 0.26, 0.30, 1)
    el[1].position = 1.0; el[1].color = (0.045, 0.065, 0.12, 1)
    for pos, col in [(0.03, (0.46, 0.46, 0.45, 1)), (0.10, (0.34, 0.38, 0.45, 1)), (0.24, (0.22, 0.27, 0.37, 1)), (0.55, (0.11, 0.15, 0.25, 1))]:
        e = el.new(pos); e.color = col
    # remap z (-1..1) to 0..1
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-560, 160)
    mr.inputs["From Min"].default_value = -0.15; mr.inputs["From Max"].default_value = 0.85
    nt.links.new(sep.outputs[2], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], ramp.inputs[0])
    # clouds from noise on direction
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-700, -180)
    mp.inputs["Scale"].default_value = (2.4, 2.4, 5.5)
    mp.inputs["Location"].default_value = (3.1, 1.7, 0.3)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-480, -180)
    n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 7.0; n.inputs["Roughness"].default_value = 0.62
    n.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    cramp = nt.nodes.new("ShaderNodeValToRGB"); cramp.location = (-260, -180)
    ce = cramp.color_ramp.elements
    ce[0].position = 0.36; ce[0].color = (0, 0, 0, 1)
    ce[1].position = 0.72; ce[1].color = (1, 1, 1, 1)
    nt.links.new(n.outputs["Factor"], cramp.inputs[0])
    # cloud color mix: dark blue-gray vs lighter break
    cloudmix = nt.nodes.new("ShaderNodeMixRGB"); cloudmix.location = (20, 0)
    cloudmix.inputs[1].default_value = (0.30, 0.34, 0.42, 1)
    cloudmix.inputs[2].default_value = (0.085, 0.11, 0.175, 1)
    nt.links.new(cramp.outputs[0], cloudmix.inputs[0])
    # combine gradient & clouds, weighted by elevation (more cloud high up)
    mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.location = (300, 60)
    nt.links.new(ramp.outputs[0], mix2.inputs[1])
    nt.links.new(cloudmix.outputs[0], mix2.inputs[2])
    # cloud factor stronger at higher z
    cr2 = nt.nodes.new("ShaderNodeMapRange"); cr2.location = (60, -300)
    cr2.inputs["From Min"].default_value = 0.05; cr2.inputs["From Max"].default_value = 0.45
    cr2.inputs["To Min"].default_value = 0.15; cr2.inputs["To Max"].default_value = 0.58
    nt.links.new(sep.outputs[2], cr2.inputs["Value"])
    nt.links.new(cr2.outputs[0], mix2.inputs[0])
    # warm west horizon glow
    # factor: smoothstep of (-x) * low elevation
    wx = nt.nodes.new("ShaderNodeMapRange"); wx.location = (-260, 420)
    wx.inputs["From Min"].default_value = 0.1; wx.inputs["From Max"].default_value = 0.9
    nt.links.new(sep.outputs[0], wx.inputs["Value"])  # x=-1 west -> 0; x=1 east ->1
    # invert: westness = 1 - wx
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(wx.outputs[0], inv.inputs[1]); inv.location = (-60, 420)
    wz = nt.nodes.new("ShaderNodeMapRange"); wz.location = (-60, 300)
    wz.inputs["From Min"].default_value = 0.0; wz.inputs["From Max"].default_value = 0.16
    wz.inputs["To Min"].default_value = 1.0; wz.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs[2], wz.inputs["Value"])
    wfac = nt.nodes.new("ShaderNodeMath"); wfac.operation = "MULTIPLY"; wfac.location = (120, 380)
    nt.links.new(inv.outputs[0], wfac.inputs[0]); nt.links.new(wz.outputs[0], wfac.inputs[1])
    mix3 = nt.nodes.new("ShaderNodeMixRGB"); mix3.location = (520, 80)
    nt.links.new(mix2.outputs[0], mix3.inputs[1])
    mix3.inputs[2].default_value = (0.78, 0.48, 0.32, 1)
    wfac2 = nt.nodes.new("ShaderNodeMath"); wfac2.operation = "MULTIPLY"; wfac2.location = (360, 360)
    wfac2.inputs[1].default_value = 0.42
    nt.links.new(wfac.outputs[0], wfac2.inputs[0])
    nt.links.new(wfac2.outputs[0], mix3.inputs[0])
    nt.links.new(mix3.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.92

    return w


def build_haze(scene):
    """Height-graded atmospheric haze volume (density decays exponentially with height, no visible box top)."""
    import bmesh
    R, ZT = 3200.0, 1600.0
    me = bpy.data.meshes.new("HazeVolume")
    verts = [(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0), (-R, -R, ZT), (R, -R, ZT), (R, R, ZT), (-R, R, ZT)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Atmosphere_Haze", me); scene.collection.objects.link(ob)
    m = bpy.data.materials.new("M_HazeVolume"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.72, 0.79, 0.90, 1)
    vol.inputs["Anisotropy"].default_value = 0.55
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sep.inputs[0])
    # density = BASE * exp(-z / H) = BASE * pow(e, -z/H)
    d1 = nt.nodes.new("ShaderNodeMath"); d1.operation = "DIVIDE"; nt.links.new(sep.outputs[2], d1.inputs[0]); d1.inputs[1].default_value = 250.0
    d2 = nt.nodes.new("ShaderNodeMath"); d2.operation = "MULTIPLY"; nt.links.new(d1.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = -1.0
    d3 = nt.nodes.new("ShaderNodeMath"); d3.operation = "POWER"; d3.inputs[0].default_value = 2.718281828; nt.links.new(d2.outputs[0], d3.inputs[1])
    d4 = nt.nodes.new("ShaderNodeMath"); d4.operation = "MULTIPLY"; nt.links.new(d3.outputs[0], d4.inputs[0]); d4.inputs[1].default_value = 0.0026
    nt.links.new(d4.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    me.materials.append(m)
    return ob


def build_lights():
    coll = bpy.data.collections.new("Lighting"); bpy.context.scene.collection.children.link(coll)
    # --- sky key & warm horizon rim
    add_area_light(coll, "SkyKey_Cool", (-90, -150, 150), (0, 0, 20), 130, 230000, (0.72, 0.80, 1.0))
    add_area_light(coll, "HorizonRim_Warm", (-190, -30, 26), (0, 0, 22), 80, 60000, (1.0, 0.55, 0.34))
    # --- tower floodlights
    spots = [(-8.5, -8.0, 0.7, -2, -2, 24), (8.5, -8.0, 0.7, 2, -2, 24), (-10.5, 0.5, 0.7, -4, 0, 26), (10.5, 0.5, 0.7, 4, 0, 26),
             (-7.5, 8.5, 0.7, -2, 3, 26), (7.5, 8.5, 0.7, 2, 3, 26), (0, -10.5, 0.6, 0, -4, 16), (-12.0, -5.0, 0.7, -4, -2, 18), (12.0, -5.0, 0.7, 4, -2, 18)]
    for i, (x, y, z, tx, ty, tz) in enumerate(spots):
        add_spot(coll, f"TowerFlood_{i}", (x, y, z), (tx, ty, tz), 23000, (1.0, 0.77, 0.53), angle=52, blend=0.65, radius=0.5)
    # narrow-beam floodlights aimed at clock pavilion / upper roofs
    add_spot(coll, "TowerTopFlood_W", (-9.0, -19.0, 0.7), (-1.5, 0.0, 52.5), 26000, (1.0, 0.78, 0.56), angle=15, blend=0.7, radius=0.4)
    add_spot(coll, "TowerTopFlood_E", (9.0, -19.0, 0.7), (1.5, 0.0, 52.5), 26000, (1.0, 0.78, 0.56), angle=15, blend=0.7, radius=0.4)
    add_spot(coll, "TowerTopFlood_N", (0.0, 14.0, 0.7), (0.0, 0.0, 52.5), 22000, (1.0, 0.80, 0.60), angle=15, blend=0.7, radius=0.4)
    # red star glow
    add_point(coll, "StarGlow", (0, 0.3, 62.3), 1800, (1.0, 0.10, 0.05), radius=0.8)
    # gate warm glow
    add_point(coll, "GateGlow", (0, -19.5, 2.6), 320, (1.0, 0.60, 0.32), radius=0.5)
    # --- screen spill lights
    add_area_light(coll, "Spill_AsiaNorth", (91, -45, 16.5), (91, -42, 16.5), 18, 9000, (0.88, 0.35, 0.80), size_y=9)
    add_area_light(coll, "Spill_AsiaChamfer", (62, -43, 17.0), (65, -40, 17.0), 9, 4500, (1.0, 0.42, 0.25), size_y=9)
    add_area_light(coll, "Spill_Suning", (112, 2, 28), (116, 6, 28), 13, 6500, (1.0, 0.28, 0.14), size_y=8)
    add_area_light(coll, "Spill_WestMall", (-62, 74, 17), (-62, 78, 17), 16, 5000, (0.72, 0.82, 1.0), size_y=8)
    add_area_light(coll, "Spill_HotelBoard", (55, 108, 69), (58, 111, 69), 12, 3000, (1.0, 0.3, 0.2), size_y=5)
    # --- Dehua street warm pools
    for i, y in enumerate([-118, -155, -195, -245, -300, -365, -435, -510]):
        add_point(coll, f"DehuaGlow_{i}", (24 + (i % 2) * 1.2, y, 5.2), 320, (1.0, 0.64, 0.36), radius=0.8)
    add_point(coll, "ArchGlow", (24.0, -110.0, 4.6), 260, (1.0, 0.66, 0.38), radius=0.6)
    # --- plaza warm pools near flag / sunken court
    add_point(coll, "PlazaWarm_1", (-25, -46, 1.2), 180, (1.0, 0.72, 0.45), radius=0.6)
    add_point(coll, "PlazaWarm_2", (-26, -42, -0.9), 520, (1.0, 0.74, 0.48), radius=0.6)
    add_point(coll, "SunkenCyan", (-29.8, -50.0, -2.2), 110, (0.18, 0.72, 1.0), radius=0.6)
    add_point(coll, "SunkenWarm", (-20, -50, -1.4), 300, (1.0, 0.74, 0.48), radius=0.5)
    add_point(coll, "PlazaWarm_3", (28, -40, 4.5), 160, (1.0, 0.75, 0.5), radius=0.6)
    return coll


def make_camera(coll, name, loc, target, lens=24.0, dof=None, fstop=5.6, shift_y=0.0, sensor_fit="HORIZONTAL"):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36.0
    cd.sensor_fit = sensor_fit
    cd.shift_y = shift_y
    if dof is not None:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    ob = bpy.data.objects.new(name, cd); ob.location = loc; coll.objects.link(ob)
    look_at(ob, target)
    return ob


def build_cameras():
    coll = bpy.data.collections.new("Cameras"); bpy.context.scene.collection.children.link(coll)
    cams = {}
    # 1. Reference view: south plaza looking north at twin towers
    cams["CAM_01_South_Front"] = make_camera(coll, "CAM_01_South_Front", (4.2, -96.2, 1.72), (4.8, 0.0, 29.4), lens=20.5, dof=92.0, fstop=5.6)
    # 2. Dehua pedestrian street looking north through the paifang toward the tower
    cams["CAM_02_Dehua_Street"] = make_camera(coll, "CAM_02_Dehua_Street", (24.4, -171.0, 1.65), (21.0, -80.0, 14.5), lens=20.0, dof=55.0, fstop=4.0)
    # 3. Erqi Road from north looking south
    cams["CAM_03_Erqi_Road_North"] = make_camera(coll, "CAM_03_Erqi_Road_North", (40.8, 162.0, 1.78), (2.0, 0.0, 25.0), lens=31.0, dof=140.0, fstop=5.6)
    # 4. Renmin Road from north-east looking south-west
    cams["CAM_04_Renmin_Road"] = make_camera(coll, "CAM_04_Renmin_Road", (162.0, 119.0, 1.80), (0.0, 0.0, 24.5), lens=26.0, dof=170.0, fstop=5.6)
    # 5. Xidajie from east looking west
    cams["CAM_05_Xidajie_East"] = make_camera(coll, "CAM_05_Xidajie_East", (238.0, -66.8, 1.80), (0.0, 0.0, 24.5), lens=26.0, dof=210.0, fstop=5.6)
    # 6. Zhengxing Street from west looking east
    cams["CAM_06_Zhengxing_West"] = make_camera(coll, "CAM_06_Zhengxing_West", (-228.0, -88.3, 1.80), (0.0, 0.0, 24.5), lens=28.0, dof=200.0, fstop=5.6)
    # 7. Aerial oblique showing radial structure
    cams["CAM_07_Aerial"] = make_camera(coll, "CAM_07_Aerial", (30.0, -242.0, 258.0), (8.0, 4.0, 2.0), lens=29.0, dof=None)
    # 8. Sunken garden court
    cams["CAM_08_Sunken_Garden"] = make_camera(coll, "CAM_08_Sunken_Garden", (-2.0, -66.0, 9.0), (-25.5, -46.0, -2.4), lens=23.0, dof=None)
    # 9. Close low angle of tower base and gate from plaza
    cams["CAM_09_Tower_Base"] = make_camera(coll, "CAM_09_Tower_Base", (-11.5, -39.0, 1.58), (0.0, -8.0, 19.5), lens=20.0, dof=28.0, fstop=4.0)
    # 10. Dehua entrance paifang from south plaza looking south (shows 2026 open street)
    cams["CAM_10_Dehua_Entrance"] = make_camera(coll, "CAM_10_Dehua_Entrance", (12.0, -72.0, 1.7), (24.0, -116.0, 4.2), lens=26.0, dof=40.0, fstop=4.5)
    # 11. Asia Joy City LED screens seen from the west plaza
    cams["CAM_11_Asia_LED"] = make_camera(coll, "CAM_11_Asia_LED", (-40.0, -58.5, 2.0), (62.0, -45.0, 16.5), lens=21.0, dof=70.0, fstop=5.6)
    # 12. North-west corner of the square: tower, Asia, Shangcheng and LED screens layered
    cams["CAM_12_Northwest_Corner"] = make_camera(coll, "CAM_12_Northwest_Corner", (-82.0, 30.0, 2.2), (25.0, -14.0, 23.5), lens=19.0, dof=88.0, fstop=5.6)
    return cams


def setup_render(scene):
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'OPTIX')
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.resolution_x = 1920; scene.render.resolution_y = 1080; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e:
        print("look err", e)
    scene.view_settings.exposure = 0.38
    scene.view_settings.gamma = 1.0
    scene.unit_settings.system = 'METRIC'


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Zhengzhou_Erqi_Square_2026"
    print("== building tower ==")
    tower.build_tower()
    print("== building ground system ==")
    city_ground.build_ground_system()
    print("== building city ==")
    city_buildings.build_city()
    print("== building props ==")
    props.build_props()
    print("== world & lights ==")
    build_world(scene)
    build_haze(scene)
    build_lights()
    cams = build_cameras()
    setup_render(scene)
    scene.camera = cams["CAM_01_South_Front"]
    # make texture paths relative & pack
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("pack err", e)
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("saved", BLEND, "objects:", len(bpy.data.objects))


if __name__ == "__main__":
    main()
