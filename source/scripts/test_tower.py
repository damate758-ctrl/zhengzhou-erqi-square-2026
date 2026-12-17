import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import materials as M
import tower

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# tower
tower.build_tower()

# ground
import bmesh
me = bpy.data.meshes.new("Ground"); me.from_pydata([(-200,-200,0.12),(200,-200,0.12),(200,200,0.12),(-200,200,0.12)],[],[(0,1,2,3)]); me.update()
ob = bpy.data.objects.new("Ground", me); scene.collection.objects.link(ob)
ob.data.materials.append(M.mat_granite())

# world
w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.45, 0.52, 0.62, 1); bg.inputs[1].default_value = 0.8

def add_area(name, loc, rot, size, energy, color=(1,1,1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot; scene.collection.objects.link(o); return o
add_area("Key", (-40,-80,70), (math.radians(55),0,math.radians(-25)), 60, 80000, (0.85,0.9,1.0))
add_area("Fill", (60,-30,40), (math.radians(60),0,math.radians(55)), 50, 30000, (0.9,0.95,1.0))
# uplights
for x in (-6, 6):
    for y in (-8, 6):
        ld = bpy.data.lights.new("Up", 'SPOT'); ld.energy = 8000; ld.color = (1.0,0.82,0.62); ld.spot_size = math.radians(55); ld.spot_blend = 0.6
        o = bpy.data.objects.new("Up", ld); o.location = (x, y, 0.8); o.rotation_euler = (math.radians(180),0,0); scene.collection.objects.link(o)

# camera
cd = bpy.data.cameras.new("Cam"); cd.lens = 24
cam = bpy.data.objects.new("Cam", cd); cam.location = (2.0, -68.0, 1.7); scene.collection.objects.link(cam)
# look at (0,0,26)
import mathutils
direction = mathutils.Vector((0, 0, 27)) - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

# render
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use = (d.type == 'OPTIX')
scene.cycles.device = 'GPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 960; scene.render.resolution_y = 540
scene.render.filepath = os.path.join(ROOT, "renders", "test_tower.png")
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
bpy.ops.render.render(write_still=True)
print("rendered")
