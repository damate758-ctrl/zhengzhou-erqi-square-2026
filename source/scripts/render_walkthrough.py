"""Render a 10-second three-shot walkthrough (plaza approach -> Dehua walk -> drone pull-up).
Frames are written continuously to renders/walk/frame_####.png and encoded with ffmpeg afterwards.
"""
import bpy, os, math, time
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "walk")
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type == 'OPTIX')
scene.cycles.device = 'GPU'
scene.cycles.samples = 28
scene.cycles.adaptive_threshold = 0.035
scene.cycles.adaptive_min_samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280; scene.render.resolution_y = 720; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.exposure = 0.42

cd = bpy.data.cameras.new("WalkCam"); cd.sensor_width = 36.0
cam = bpy.data.objects.new("WalkCam", cd); scene.collection.objects.link(cam)
scene.camera = cam


def ease(t):
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))


shots = [
    # name, frames, loc0, loc1, tgt0, tgt1, lens, ease?
    ("A_Plaza_Approach", 84, (3.2, -105.0, 1.78), (4.4, -82.5, 1.72), (4.5, 0.0, 29.5), (2.5, 0.0, 28.5), 20.5, True),
    ("B_Dehua_Walk", 96, (24.5, -190.0, 1.65), (24.3, -146.0, 1.65), (21.5, -85.0, 14.5), (20.5, -72.0, 13.5), 20.0, False),
    ("C_Drone_Rise", 60, (28.0, -150.0, 8.0), (34.0, -225.0, 90.0), (6.0, 0.0, 24.0), (8.0, 4.0, 8.0), 24.0, True),
]
idx = 0
t_all = time.time()
for name, n, l0, l1, t0, t1, lens, use_ease in shots:
    cd.lens = lens
    for f in range(n):
        u = f / max(1, n - 1)
        uu = ease(u) if use_ease else u
        loc = lerp(l0, l1, uu); tgt = lerp(t0, t1, uu)
        cam.location = loc
        d = Vector(tgt) - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT, f"frame_{idx:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        idx += 1
        if idx % 12 == 0:
            print(f"WALK {name} frame {f+1}/{n} total {idx} last {time.time()-t:.1f}s elapsed {time.time()-t_all:.0f}s", flush=True)
print("WALK DONE", idx, "frames in", round(time.time() - t_all), "s")
