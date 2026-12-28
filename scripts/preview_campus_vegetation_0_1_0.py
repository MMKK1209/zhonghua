"""植被 0.1.0 的预览：照片同机位和几处走动视角。模型不保存。照片不入库，渲染图可以入库。

    blender -b models/vegetation/Campus_Vegetation_0_1_0.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_1_0.py -- 输出目录 [draft] [镜头名...]
"""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as base
import photo_cameras_teaching_0_2_4 as T
PHOTO = {k: dict(T.CAMERAS[k]) for k in ('YardWest', 'Pond', 'SnowS', 'SnowN', 'YardEast')}
import photo_cameras_garden_0_6_0 as G
PHOTO.update(G.KEYS)
CLIP = {'YardWest': 4., 'SnowS': 6., 'SnowN': 4., 'GAir': 3.}
# 镜头：眼、看向、焦距
SHOTS = {'South1': ((-66, 33.6, 2.6), (-64.5, 42, 1.2), 24), 'South2': ((-46, 33.2, 2.6), (-60, 26, 1.4), 24), 'South3': ((-45, 34, 2.7), (-45, 42, 1.6), 22), 'SouthTop': ((-62, 22, 26), (-62, 38, 0), 24),
         'North1': ((-51, 81.5, 2.6), (-45, 74, 1.4), 24), 'North2': ((-58, 81.3, 2.6), (-72, 74, 1.2), 24), 'NorthTop': ((-61, 65.5, 27), (-61, 76.5, 0), 22),
         'Garden1': ((33.5, 98.6, 5.4), (44, 98.2, 4.4), 24), 'Garden2': ((61.2, 87.5, 5.6), (70, 88, 5.4), 22), 'Garden3': ((66, 77.6, 5.8), (72, 86, 5.2), 22), 'Garden4': ((35.4, 82, 5.4), (52, 80.6, 4.4), 24), 'GardenTop': ((50, 62, 34), (50, 88, 3), 24), 'Garden5': ((79.6, 80, 5.8), (84, 88, 4.6), 22)}


def setup(draft):
    s = bpy.context.scene
    r = s.render
    r.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            break
    for o in s.objects:
        if '背景' in o.name:
            o.hide_render = True
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.transparent_max_bounces = 24 if draft else 64, True, 6, 24
    r.use_persistent_data = True
    s.view_settings.view_transform, s.view_settings.exposure = 'AgX', .55
    r.image_settings.file_format, r.image_settings.quality = 'JPEG', 90
    return s, r


def main():
    a = sys.argv[sys.argv.index('--')+1:]
    out = Path(a[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    draft = 'draft' in a
    s, r = setup(draft)
    M = bpy.data.objects['场地_西区_劳劳亭花园'].matrix_world.copy()
    for k in [k for k in a[1:] if k in PHOTO or k in SHOTS] or [*PHOTO, *SHOTS]:
        d = bpy.data.cameras.new(k)
        d.clip_end = 2000
        o = bpy.data.objects.new(k, d)
        s.collection.objects.link(o)
        r.use_border = r.use_crop_to_border = False
        r.pixel_aspect_y = 1
        if k in SHOTS:
            eye, to, d.lens = SHOTS[k]
            p, q = M@Vector(eye), M@Vector(to)
            o.matrix_world = Matrix.Translation(p)@(q-p).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
            r.resolution_x, r.resolution_y, r.resolution_percentage, d.clip_start = 1600, 1000, 60 if draft else 100, .05
        else:
            c = PHOTO[k]
            w, h = c['size']
            fw, rt, up = base.basis(c)
            d.sensor_width, d.sensor_fit, d.lens, d.clip_start = 36, 'HORIZONTAL', c['f']*36/w, CLIP.get(k, .1)
            d.shift_x, d.shift_y = (w/2-c['centre'][0])/w, (c['centre'][1]-h/2)/w
            o.matrix_world = M@Matrix.Translation(Vector(c['eye']))@Matrix(((rt[0], up[0], -fw[0]), (rt[1], up[1], -fw[1]), (rt[2], up[2], -fw[2]))).to_4x4()
            r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, round(100*(950 if draft else 1500)/max(w, h))
        s.camera, r.filepath = o, str(out/f'{k}.jpg')
        bpy.ops.render.render(write_still=True)
        print('DONE', k, flush=True)


main()
