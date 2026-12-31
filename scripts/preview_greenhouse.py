"""温室预览，模型不保存。

    blender -b models/greenhouse/Greenhouse_0_1_1.blend --python-exit-code 1 -P scripts/preview_greenhouse.py -- 输出目录 [镜头名...]
"""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

A = sys.argv[sys.argv.index('--')+1:]; OUT = Path(A[0]).resolve(); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA'):
    try:
        p.compute_device_type = kind; p.get_devices()
    except TypeError:
        continue
    if any(d.type == kind for d in p.devices):
        for d in p.devices:
            d.use = d.type == kind
        s.cycles.device = 'GPU'; break
s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = 64, True, 8, 32; r.use_persistent_data = True; r.image_settings.file_format, r.image_settings.quality = 'JPEG', 90; s.view_settings.view_transform, s.view_settings.exposure = 'AgX', .4
w = bpy.data.worlds.new('天空'); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value, b.inputs[1].default_value = (.50, .68, 1, 1), .9
d = bpy.data.lights.new('太阳', 'SUN'); d.energy, d.angle = 4, .01; o = bpy.data.objects.new('太阳', d); o.rotation_euler = (math.radians(45), 0, math.radians(35)); s.collection.objects.link(o)
m = bpy.data.materials.new('屋面'); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.42, .38, .30, 1); me = bpy.data.meshes.new('屋面'); me.from_pydata([(-90, -90, -.1), (90, -90, -.1), (90, 90, -.1), (-90, 90, -.1)], [], [(0, 1, 2, 3)]); me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('屋面', me))
near = bpy.context.view_layer.layer_collection.children['温室'].children
SHOTS = {'East': ((35, -13, 7), (15, 0, 1.6), 30, 0, 0), 'Top': ((0, -.1, 62), (0, 0, 0), 38, 0, 0), 'North': ((14, 14, 4.2), (7, 4, 1.5), 28, 0, 0), 'Door': ((29.5, -2.6, 1.7), (24, .5, 1.45), 30, 1, 1), 'Inside': ((2.75, -3.7, 1.6), (2.62, 3, 1.5), 20, 1, 0), 'Wall': ((3.2, .3, 1.55), (2.2, 4.3, 1.95), 22, 1, 0), 'RackEnd': ((5.3, -3.95, 1.55), (4.2, -1.2, .95), 24, 1, 0)}
for k in A[1:] or SHOTS:
    e, t, lens, close, door = SHOTS[k]; near['温室_草莓架_近景'].exclude, near['温室_草莓架_远景'].exclude = not close, bool(close); bpy.data.objects['WS_门_控制']['开度'] = float(door); bpy.data.objects['WS_门_控制'].update_tag(); bpy.context.view_layer.update()
    c = bpy.data.cameras.new(k); c.lens, c.clip_start, c.clip_end = lens, .02, 500; o = bpy.data.objects.new(k, c); o.location = e; o.rotation_euler = (Vector(t)-Vector(e)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); s.camera = o; r.resolution_x, r.resolution_y = 1600, 1000; OUT.mkdir(parents=True, exist_ok=True); r.filepath = str(OUT/f'{k}.jpg'); bpy.ops.render.render(write_still=True); print('DONE', k, flush=True)
