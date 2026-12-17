"""Render selected cameras from the saved .blend.
Usage: blender -b blend.blend --python render_views.py -- CAM_01_South_Front,CAM_07_Aerial 960 540 48 preview
"""
import bpy, sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
cams = argv[0].split(",") if len(argv) > 0 else ["CAM_01_South_Front"]
resx = int(argv[1]) if len(argv) > 1 else 960
resy = int(argv[2]) if len(argv) > 2 else 540
samples = int(argv[3]) if len(argv) > 3 else 48
suffix = argv[4] if len(argv) > 4 else "preview"
scene = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type == 'OPTIX')
scene.cycles.device = 'GPU'
scene.cycles.samples = samples
scene.cycles.adaptive_threshold = 0.012 if samples >= 128 else 0.02
scene.cycles.adaptive_min_samples = 16
scene.render.resolution_x = resx; scene.render.resolution_y = resy; scene.render.resolution_percentage = 100
os.makedirs(os.path.join(ROOT, "renders"), exist_ok=True)
for c in cams:
    cam = bpy.data.objects.get(c)
    if cam is None:
        print("MISSING CAM", c); continue
    scene.camera = cam
    out = os.path.join(ROOT, "renders", f"{suffix}_{c}.png")
    scene.render.filepath = out
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {c} -> {out} in {time.time()-t:.1f}s")
