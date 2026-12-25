"""V6.9.4：西山墙开五处连桥门洞。北桥二、三、四层，南桥二、三层。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/stream_v6_9_4.py -- [dry 输出.blend]

从 V6.9.3 增量构建，只动门洞穿过的外墙砖、内墙饰面和踢脚。坐标为局部坐标，z=0 即 25.60 m。
门的位置、宽度和开向按二至四层平面（stream_68、69、70，换算 x = .48+(px-394.5)*.0736，y = 20.70+(938.5-py)*.0736），图上宽 1500。
连桥本身在教学楼单体 Teaching_0_1_0.blend 里。
"""
from collections import defaultdict
import json
from math import pi
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_v6_9_2 as base
from stream_v6 import TURN
from stream_v6_8_1 import path, read, unfold
from stream_v6_8_7 import ROOT, reproject
from tidy_v6_9 import empty_slots

OLD, NEW = 'V6_9_3', 'V6_9_4'
OUT = ROOT/'previews'/NEW
TAG = base.TAG = 'V6.9.4 复核'
Build, Old = base.Build, base.Old
DARK, GLASS = base.DARK, base.GLASS
STONE, STEEL = 'ST_石材_南立面_浅灰花岗岩', 'ST_金属_南立面_拉丝不锈钢'
PLAN = '二至四层平面 references/stream_68、69、70.jpg'
AIR = '西校区局部半鸟瞰 references/微信图片_20261224174537_90_16.jpg'
FLOORS = {'2F': 9.15, '3F': 13.65, '4F': 18.15}
SPAN = {'北': (46.24, 47.72), '南': (18.19, 19.67)}            # 洞口 y
DOORS = [('2F', '北'), ('3F', '北'), ('4F', '北'), ('2F', '南'), ('3F', '南')]
HEAD = 2.45
WALL = (-.50, .60)                                            # 开洞的 x 范围，包住外墙砖和内饰面
FACE, BACK_X = -.21, .225                                     # 墙砖外皮、内饰面


def punch(name, holes, log):
    """把与洞口相交的封闭体沿洞边切开，去掉洞内部分，切口封面。"""
    q = Old(name)
    m, o = q.m, q.o
    inv = o.matrix_world.inverted()
    turn = inv.to_3x3()@TURN
    local = lambda p: inv@(TURN@(Vector(p)+Vector((-70, 50, 0))))
    hit = defaultdict(list)
    for k, (lo, hi) in q.box.items():
        for h in holes:
            if all(lo[i] < h[i][1]-1e-4 and hi[i] > h[i][0]+1e-4 for i in range(3)):
                hit[k].append(h)
    if not hit:
        return False
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    layer = bm.verts.layers.int.new('part')
    for v, k in zip(bm.verts, q.part):
        v[layer] = int(k)
    serial = int(q.part.max())+1
    for k, hs in hit.items():
        todo = [k]
        for h in hs:
            new = []
            for part in todo:
                verts = [v for v in bm.verts if v[layer] == part]
                geom = verts+list({e for v in verts for e in v.link_edges})+list({f for v in verts for f in v.link_faces})
                (x0, x1), (y0, y1), (z0, z1) = h
                # 南、北、下、上四块。每块由若干个半空间裁出：(点, 去掉的一侧方向)
                pieces = [[((0, y0, 0), (0, 1, 0))], [((0, y1, 0), (0, -1, 0))], [((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1))],
                          [((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, z1), (0, 0, -1))]]
                for planes in pieces:
                    r = bmesh.ops.duplicate(bm, geom=geom)
                    vs = [x for x in r['geom'] if isinstance(x, bmesh.types.BMVert)]
                    for v in vs:
                        v[layer] = serial
                    for co, no in planes:
                        vs = [v for v in bm.verts if v[layer] == serial]
                        g = vs+list({e for v in vs for e in v.link_edges})+list({f for v in vs for f in v.link_faces})
                        if not vs:
                            break
                        r = bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=local(co), plane_no=(turn@Vector(no)).normalized(), clear_outer=True)
                        for x in r['geom_cut']:
                            if isinstance(x, bmesh.types.BMVert):
                                x[layer] = serial
                        edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
                        if edges:
                            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
                    if any(v[layer] == serial for v in bm.verts):
                        new.append(serial)
                    serial += 1
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[layer] == part], context='VERTS')
            todo = new
    fresh = [v for v in bm.verts if v[layer] > int(q.part.max())]
    bmesh.ops.dissolve_degenerate(bm, edges=list({e for v in fresh for e in v.link_edges}), dist=1e-5)
    bm.verts.layers.int.remove(layer)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bad = [e for e in bm.edges if not e.is_manifold]
    was = bmesh.new()
    was.from_mesh(m)
    open_before = sum(not e.is_manifold for e in was.edges)
    was.free()
    assert len(bad) <= open_before, (name, len(bad), open_before)
    bm.to_mesh(m)
    bm.free()
    reproject(m)
    m.calc_loop_triangles()
    unfold(m)
    m.update()
    q.note('西山墙连桥门洞处切开')
    log['punched'].append((name, len(hit)))
    return True


def make(P, name, col, origin, sure, unknown, source):
    return base.make(P, name, col, origin, sure, unknown, source, old='GEO-V6.9.4 '+name[3:].replace('_', ' | ', 1))


def door(floor, side, log):
    """铝框玻璃双开门，向桥面一侧（西）开。"""
    z, (y0, y1) = FLOORS[floor], SPAN[side]
    no = f'ST_{floor}_西桥门{side}'
    col = f'ST_{floor}'
    where = f'{PLAN}；{AIR}'
    f, x0, x1, top = .06, -.20, -.10, z+HEAD
    P = Build()
    for a, b in ((y0, y0+f), (y1-f, y1)):
        P.box(DARK, x0, x1, a+.0005*(a == y0), b-.0005*(b == y1), z, top-.0005)
    P.box(DARK, x0, x1, y0+f, y1-f, top-f, top-.0005)
    P.box(DARK, x0, x1, y0+f, y1-f, z+2.10, z+2.15)
    P.box(GLASS, -.156, -.144, y0+f, y1-f, z+2.15, top-f)
    for a, b in ((y0+f-.002, y0+f+.022), (y1-f-.022, y1-f+.002)):                         # 门扇背后的止口，挡住门缝
        P.box(DARK, -.1385, x1+.0005, a, b, z+.0195, z+2.1005)
    P.box(DARK, -.1385, x1+.0005, y0+f+.022, y1-f-.022, z+2.075, z+2.1005)
    for a, b in ((y0, y0+.012), (y1-.012, y1)):               # 洞口侧壁和顶的金属板
        P.box(DARK, x1, BACK_X+.012, a+.0005*(a == y0), b-.0005*(b == y1), z, top-.0005)
    P.box(DARK, x1, BACK_X+.012, y0+.012, y1-.012, top-.0125, top-.0005)
    P.box(STONE, FACE-.075, BACK_X+.035, y0+.0005, y1-.0005, z-.02, z+.0195)
    o = make(P, no+'_门框与门槛', col, (-.05, (y0+y1)/2, z), '位置、宽 1.48 m、双扇和向外开按平面', '门高 2.10 m 加亮窗、铝框玻璃的样式为推定，航拍只看得到深色门框', where)
    o['开度'] = 0.
    o.id_properties_ui('开度').update(min=0., max=1., description='0 关闭，1 开 90 度')
    w = (y1-y0-2*f)/2
    for tag, y, s in (('L', y0+f, 1), ('R', y1-f, -1)):
        P = Build()
        B = lambda mat, u, v, a, b, lo, hi: P.box(mat, a, b, *sorted((y+s*u, y+s*v)), lo, hi)
        t, lo, hi, g = (-.185, -.140), z+.0215, z+2.095, .07
        for u, v, c, d in ((.004, g, lo, hi), (w-g, w-.003, lo, hi), (g, w-g, lo, lo+.12), (g, w-g, hi-g, hi)):
            B(DARK, u, v, *t, c, d)
        B(GLASS, g, w-g, -.168, -.157, lo+.12, hi-g)
        if s > 0:                                             # 对缝压条，装在左扇外侧
            B(DARK, w-.02, w+.02, -.192, -.1855, lo, hi)
        for a, b in ((-.215, -.195), (-.130, -.110)):
            B(STEEL, w-.052, w-.028, a, b, z+.75, z+1.35)
            for c in (.80, 1.28):
                B(STEEL, w-.046, w-.034, *((b, t[0]) if a < -.2 else (t[1], a)), z+c, z+c+.02)
        e = make(P, f'{no}_{tag}门扇', col, (-.185, y, z), '位置和开向按平面', '样式和五金为推定。用门框的“开度”属性开合', where)
        angle = e.matrix_world.to_euler('XYZ').z
        e.rotation_mode = 'XYZ'
        dr = e.driver_add('rotation_euler', 2).driver
        v = dr.variables.new()
        v.name, v.type = 'a', 'SINGLE_PROP'
        v.targets[0].id, v.targets[0].data_path = o, '["开度"]'
        dr.expression = f'{angle:.7f}{"+" if s > 0 else "-"}{pi/2:.7f}*min(1,max(0,a))'
    log['doors'].append((no, round(y0, 2), round(y1, 2), round(z+25.6, 2)))


def build(dry=False):
    s = read('STREAM', OLD)
    old = {o.name for o in bpy.data.objects}
    for o in bpy.data.objects:
        assert TAG not in o.keys(), o.name
    log = defaultdict(list)
    holes = [(WALL, SPAN[side], (FLOORS[f]+.0185, FLOORS[f]+HEAD)) for f, side in DOORS]        # 从地坪面层以上开始切，面层不动
    grid = (TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))).inverted()
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or not o.name.startswith('ST_') or not o.data.vertices:
            continue
        T = grid@o.matrix_world
        b = [T@Vector(c) for c in o.bound_box]
        lo, hi = [[f(p[i] for p in b) for i in range(3)] for f in (min, max)]
        if any(all(lo[i] < h[i][1] and hi[i] > h[i][0] for i in range(3)) for h in holes):
            punch(o.name, holes, log)
    for f, side in DOORS:
        door(f, side, log)
    bpy.context.view_layer.update()
    touched = [o for o in s.objects if o.type == 'MESH' and TAG in o.keys()]
    log['slots'] = empty_slots(touched)
    log['touched'] = sorted(o.name for o in touched)
    log['added'] = sorted({o.name for o in bpy.data.objects}-old)
    for k, v in log.items():
        print('LOG', k, v, flush=True)
    s.name = 'STREAM V6.9.4'
    s['版本'] = 'V6.9.4 | 西山墙五处连桥门洞'
    t = bpy.data.texts.new('关于模型 | V6.9.4')
    t.write('命名沿用 V6.9。改动对象带「V6.9.4 复核」属性，清单见 previews/V6_9_4。\n连桥在教学楼单体里，单独打开本文件时门外没有桥面。\n')
    s.render.filepath = '//../../previews/V6_9_4/STREAM_custom.png'
    if dry:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=False, copy=True)
        return s, log
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'changes_STREAM.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path('STREAM', NEW)), compress=True)
    print('SAVED STREAM', flush=True)
    return s, log


if __name__ == '__main__':
    assert bpy.app.background
    build('dry' in sys.argv)
