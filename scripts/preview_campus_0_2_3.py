"""行政楼 0.2.0 与全校 0.2.3 的预览。沿用 preview_campus_0_2_0.py 的光照和参数。模型不保存。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/preview_campus_0_2_3.py -- 输出目录 前缀 [draft] [open] [镜头名...]
室内镜头在每盏灯下放一个临时面光源，只为看清，亮度不代表实际照明。open：门开到 80 度。
楼梯间没有灯，另放几个临时灯。一层俯视剖切图由 measure_admin_0_2_0.py 画。
"""
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

INSIDE = {
    'Lobby': ((-63.7, -18.9, 1.75), (-63.7, -30.0, 1.7), 18),               # 北门进来
    'NorthWest': ((-63.9, -25.5, 1.75), (-73.6, -25.6, 1.6), 20),           # 卫生间前走廊
    'SouthHall': ((-48.8, -36.35, 1.75), (-62.0, -36.3, 1.7), 18),
    'EastHall': ((-47.1, -42.8, 1.75), (-47.1, -28.0, 1.7), 18),
    'LiftHall': ((-46.7, -31.8, 1.75), (-52.5, -29.6, 1.7), 17),
    'StairB': ((-49.95, -33.0, 1.75), (-55.0, -33.9, 2.4), 16),
    'StairADoor': ((-65.5, -19.1, 1.75), (-67.0, -24.0, 2.0), 16),
    'StairAUp': ((-66.5, -23.9, 3.15), (-66.5, -18.6, 3.9), 16),
    'WestRoom': ((-65.7, -27.3, 1.75), (-73.0, -38.0, 1.6), 18),
    'NorthRoom': ((-49.5, -25.9, 1.75), (-60.0, -20.0, 1.7), 18),
    'Meeting': ((-38.9, -30.0, 1.75), (-25.0, -21.5, 1.4), 18),
    'MeetingBack': ((-23.6, -43.0, 1.75), (-38.0, -34.0, 1.6), 18),
    'WomenWC': ((-70.4, -19.6, 1.75), (-68.7, -24.0, 1.5), 16),
    'MenWC': ((-73.2, -21.9, 1.75), (-72.4, -18.4, 1.5), 15),
    'EastRoom': ((-45.2, -34.0, 1.75), (-40.2, -31.5, 1.6), 18),
    'Skirt': ((-63.3, -36.0, .85), (-62.0, -35.43, .22), 35),
    'Floor2A': ((-64.0, -20.4, 7.1), (-66.6, -19.2, 6.4), 16),
    'RoofExit': ((-52.0, -30.6, 18.6), (-54.2, -33.6, 16.6), 16)}
STAIR_LAMPS = [(-66.5, -19.0, 2.5), (-66.5, -19.0, 4.9), (-66.5, -23.2, 3.8), (-66.5, -19.0, 8.8), (-50.5, -33.7, 4.9), (-52.0, -33.7, 2.4), (-56.0, -33.7, 3.8), (-52.0, -33.7, 8.9), (-52.0, -33.7, 16.4),
               (-50.0, -30.0, 19.8), (-64.0, -20.4, 8.7)]
OUTSIDE = {k: P.SHOTS[k] for k in ('North', 'South', 'West', 'East', 'Aerial')}


def lamps(s):
    n = 0
    for o in list(bpy.data.objects):
        kind = o.name.rsplit('_', 1)[-1]
        if not o.name.startswith('XZ_一层_') or kind not in ('长条灯', '平板灯', '筒灯'):
            continue
        led = {i for i, m in enumerate(o.data.materials) if m.name.startswith('ST_专项_线灯扩散面')}
        seen = {}
        for f in o.data.polygons:
            if f.material_index in led and f.normal.z < -.9:
                c = o.matrix_world@f.center
                for k in seen:
                    if (Vector(k)-c).length < .7:
                        break
                else:
                    seen[tuple(c)] = c
        for c in seen.values():
            d = bpy.data.lights.new('临时灯', 'AREA')
            d.shape, d.size = 'DISK', .3 if kind != '筒灯' else .12
            d.energy = {'长条灯': 28, '平板灯': 30, '筒灯': 40}[kind]
            d.color = (1, .96, .90)
            q = bpy.data.objects.new('临时灯', d)
            q.location = c-Vector((0, 0, .03))
            q.visible_camera = False
            s.collection.objects.link(q)
            n += 1
    if not n:                                                 # 0.1.2 没有灯，按新房间每 2.7 m 放一盏，便于对照
        import admin_0_2_0 as A
        for name, _, kind in A.ROOMS:
            x0, x1, y0, y1 = A.bounds(A.MASK[name])
            for x in (A.cuts(x0+1.2, x1-1.2, 2.7) if x1-x0 > 3 else [(x0+x1)/2]) if kind else ():
                for y in A.cuts(y0+1.2, y1-1.2, 2.7) if y1-y0 > 3 else [(y0+y1)/2]:
                    if A.inside(A.MASK[name], x-.2, x+.2, y-.2, y+.2):
                        d = bpy.data.lights.new('临时灯', 'AREA')
                        d.shape, d.size, d.energy, d.color = 'DISK', .3, 28, (1, .96, .90)
                        q = bpy.data.objects.new('临时灯', d)
                        q.location = P.M@Vector((x, y, 3.9))
                        q.visible_camera = False
                        s.collection.objects.link(q)
                        n += 1
    for x, y, z in STAIR_LAMPS:
        d = bpy.data.lights.new('临时灯', 'POINT')
        d.energy, d.shadow_soft_size = 90, .2
        q = bpy.data.objects.new('临时灯', d)
        q.location = P.M@Vector((x, y, z))
        q.visible_camera = False
        s.collection.objects.link(q)
        n += 1
    return n


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    out, tag = Path(args[0]).resolve(), args[1]
    s = bpy.context.scene
    names = [a for a in args[2:] if a in INSIDE or a in OUTSIDE]
    if 'open' in args:
        for o in bpy.data.objects:
            if '开度' in o.keys() and o.name.startswith('XZ_一层_'):
                o['开度'] = .89
                o.update_tag()
        bpy.context.view_layer.update()
    P.SHOTS = {**OUTSIDE, **INSIDE}
    inside = [n for n in names if n in INSIDE]
    if inside:
        print('临时灯', lamps(s))
    old = P.sky

    def sky(q):
        old(q)
        if inside:
            q.view_settings.exposure = .3
            for o in q.objects:
                if o.type == 'LIGHT' and o.name.startswith('临时灯'):
                    o.hide_render = False
    P.sky = sky
    sys.argv = sys.argv[:sys.argv.index('--')+1]+[args[0], tag]+(['draft'] if 'draft' in args else [])+names
    P.main()


if __name__ == '__main__':
    main()
