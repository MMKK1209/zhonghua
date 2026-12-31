"""农作物的预览：单件图（近景、远景）、一览和菜垄示意。模型不保存。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/preview_crops.py -- 输出目录 [items|far|field] [名称 ...]
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT/'models/crops'
ARGS = sys.argv[sys.argv.index('--')+1:]
OUT = Path(ARGS[0]).resolve()
ROWS = json.loads((PACK/'index.json').read_text(encoding='utf-8'))


def stage(ground=(.30, .30, .29), samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = kind; p.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'; break
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = samples, True, 6, 24
    s.view_settings.view_transform, s.view_settings.exposure = 'AgX', .35; r.image_settings.file_format, r.image_settings.quality = 'JPEG', 90; r.use_persistent_data = True
    w = bpy.data.worlds.new('天空'); s.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value, bg.inputs[1].default_value = (.62, .76, 1, 1), .75
    d = bpy.data.lights.new('太阳', 'SUN'); d.energy, d.angle = 3.6, .02; o = bpy.data.objects.new('太阳', d); o.rotation_euler = (math.radians(42), 0, math.radians(35)); s.collection.objects.link(o)
    if ground:
        me = bpy.data.meshes.new('地'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('地'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (*ground, 1), .9; me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('地', me))
    return s


def bring(file, name, lod):
    with bpy.data.libraries.load(str(PACK/f'assets/{file}.blend'), link=True) as (a, b):
        b.collections = [f'NZ_{name}_LOD{lod}']
    return b.collections[0]


def put(s, col, at=(0, 0, 0), turn=0., k=1.):
    e = bpy.data.objects.new('摆', None); e.instance_type, e.instance_collection = 'COLLECTION', col; e.location, e.rotation_euler, e.scale = at, (0, 0, turn), (k,)*3; s.collection.objects.link(e); return e


def shoot(s, eye, to, lens, path, size):
    d = bpy.data.cameras.new('机'); d.lens, d.clip_start = lens, .02; o = bpy.data.objects.new('机', d); o.location = eye; o.rotation_euler = (Vector(to)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); s.camera = o
    s.render.resolution_x, s.render.resolution_y = size; path.parent.mkdir(parents=True, exist_ok=True); s.render.filepath = str(path); bpy.ops.render.render(write_still=True); print('DONE', path.name, flush=True)


def items(names, lod=0):
    for r in ROWS:
        if names and r['name'] not in names:
            continue
        s = stage(samples=48); put(s, bring(r['file'], r['name'], lod)); w, d, h = r['lods'][0]['size']; h += min(0, r['lods'][0]['low']); R = max(w*.62, h*.62, d*.5, .05); c = Vector((.15 if r['name'] == '土垄' else 0, 0, h*.5)); v = Vector((.55, -1, .52)).normalized()
        shoot(s, c+v*R*3.9, c, 70, OUT/('items' if not lod else 'items_far')/f"{r['file']}.jpg", (800, 800))


def field():
    """两排菜垄，走道 0.4 m。草莓架单独在旁边。"""
    s = stage((.33, .27, .20), 96); rnd = np.random.default_rng(4); C = {r['name']: bring(r['file'], r['name'], 0) for r in ROWS}; top = .065
    def bed(y, n, plant, step, rows, k=(.92, 1.08)):
        for i in range(n):
            put(s, C['土垄'], (i, y, 0)) if i == n-1 else [put(s, C_BED, (i, y, 0))]
        for x in np.arange(-.5+step/2, n-.5, step):
            for q in rows:
                put(s, C[plant], (x+rnd.uniform(-.02, .02), y+q+rnd.uniform(-.02, .02), top), rnd.uniform(0, 6.28) if plant not in ('黄瓜架', '番茄架') else math.pi*rnd.integers(0, 2), rnd.uniform(*k) if plant not in ('黄瓜架', '番茄架') else 1)
    C_BED = bpy.data.collections.new('直段'); [C_BED.objects.link(o) for o in C['土垄'].all_objects if not o.name.endswith('端头')]
    for y, (plant, step, rows) in zip(np.arange(0, 30, 1.35), (('生菜', .32, (-.3, 0, .3)), ('紫叶生菜', .34, (-.3, 0, .3)), ('小葱', .16, (-.28, -.09, .1, .28)), ('青菜', .25, (-.27, 0, .27)), ('甘蓝', .5, (-.24, .24)), ('辣椒', .5, (-.22, .22)), ('茄子', .7, (0,)), ('棉花', .55, (-.24, .24)), ('番茄架', 1., (0,)), ('黄瓜架', 1., (0,)), ('油菜花_橙', .22, (-.3, 0, .3)), ('油菜花_黄', .22, (-.3, 0, .3)), ('玉米', .4, (-.22, .22)))):
        bed(y, 6, plant, step, rows)
    bed(-1.35, 6, '菜苗', .12, (-.32, -.16, 0, .16, .32))
    shoot(s, (9.6, -4.4, 4.0), (2.8, 4.6, .4), 28, OUT/'Field.jpg', (1800, 1100))
    shoot(s, (1.2, 10.05, 1.55), (3.6, 12.3, .85), 26, OUT/'Field_Walk.jpg', (1600, 1000))


mode = ARGS[1] if len(ARGS) > 1 else 'items'
if mode in ('items', 'far'):
    items(ARGS[2:], int(mode == 'far'))
else:
    field()
