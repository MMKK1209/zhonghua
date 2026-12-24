"""行政楼 0.1.0 和全校 0.2.0 的预览。模型不保存。

blender -b 模型.blend --factory-startup -P scripts/preview_campus_0_2_0.py -- 输出目录 前缀 [draft] [镜头名...]

镜头为局部坐标（米，z=0 即 25.60）：机位、目标、焦距 mm。带「实景」的几个按照片机位估读，用来并排对照。
"""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

turn = Matrix.Rotation(radians(-15), 4, 'Z')
M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn
SHOTS = {
    'Aerial': ((-94.0, -120.1, 113.7), (-1.0, 54.9, 5), 28.2),        # 实景 …90_16.jpg，反算机位
    'South': ((-52, -92, 6), (-52, -40, 8.5), 28),
    'East': ((14, -31, 9.5), (-30, -31, 10), 26),             # 平台上看行政楼入口
    'North': ((-86, 9, 9), (-52, -20, 9), 24),
    'West': ((-104, -52, 7), (-72, -30, 8), 28),
    'Roof': ((-20, -62, 36), (-52, -31, 16), 30),
    'Deck': ((-12.5, -31, 7.0), (6, -3, 9.0), 26),             # 实景 stream_39
    'DeckNorth': ((-3.5, -34.5, 7.0), (-19.5, 4, 9.6), 21),          # 实景 ref_15
    'Canteen': ((-6.5, -21.5, 7.1), (3.5, -60, 9.6), 21),           # 实景 …91_16.jpg
    'Under': ((-37.5, -62.5, 1.6), (0, -54.5, 4.2), 24),            # 实景 …89_16.jpg
    'Undercroft': ((-26, 2, 1.6), (-14, -30, 2.4), 20),
    'Descent': ((-46, -58, 3.2), (-22, -52, 4.2), 24),
    'Steps': ((17.5, -31, 5.6), (13.5, 2, 10.6), 24),             # 实景 …87_16.jpg
    'Plaza': ((23.5, -47.5, 5.6), (29, 0, 9.0), 22),               # 实景 …88_16.jpg
    'PlazaEast': ((74, -42, 7.0), (10, -28, 6.5), 26),
    'Lawn': ((24.5, -31, 6.4), (60, -31, 4.4), 24),           # 小红书草坪全景的方向
    'PlazaTop': ((108, 6, 46), (34, -36, 4), 32),             # 实景 …92_16.jpg 的方向
    'Voids': ((30, -47, 5.7), (56, -58, 4.6), 22),
    'Walk': ((14, -57.5, 10.6), (74, -57.5, 9.8), 22)}


def camera(key):
    eye, target, lens = SHOTS[key]
    d = bpy.data.cameras.new('预览_'+key)
    d.lens, d.clip_end, d.clip_start = lens, 1500, .05
    o = bpy.data.objects.new(d.name, d)
    bpy.context.scene.collection.objects.link(o)
    a, b = M@Vector(eye), M@Vector(target)
    o.location = a
    o.rotation_euler = (b-a).to_track_quat('-Z', 'Y').to_euler()
    return o


def sky(s):
    for o in s.objects:
        if o.type == 'LIGHT':
            o.hide_render = True
        if o.type == 'EMPTY' or '背景' in o.name:
            o.hide_render = True
    w = s.world or bpy.data.worlds.new('天空')
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg, out = nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeOutputWorld')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.42, .62, 1, 1), .62
    nt.links.new(bg.outputs[0], out.inputs[0])
    d = bpy.data.lights.new('太阳', 'SUN')
    d.energy, d.angle = 3.2, radians(.6)
    o = bpy.data.objects.new('太阳', d)
    o.rotation_euler = (radians(48), 0, radians(-28))
    s.collection.objects.link(o)


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    out, tag = Path(args[0]).resolve(), args[1]                # Blender 会把相对路径解释到盘符根目录
    draft = 'draft' in args
    keys = [a for a in args[2:] if a in SHOTS] or list(SHOTS)
    out.mkdir(parents=True, exist_ok=True)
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
    print('设备', s.cycles.device, p.compute_device_type)
    sky(s)
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = (20 if draft else 96), True, 6
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 900, 60 if draft else 100
    r.use_persistent_data = True
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = -.1
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 88
    for k in keys:
        s.camera = camera(k)
        r.filepath = str(out/f'{tag}_{k}.jpg')
        bpy.ops.render.render(write_still=True)
        print('DONE', k, flush=True)


if __name__ == '__main__':
    main()
