"""全校 0.3.5：从 0.3.4 换上教学楼 0.2.4（南北两个院子）。STREAM V6.9.4、行政楼 0.2.1 不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_3_5.py [-- 输出.blend]

院子的地面、水池在教学楼单体里，这里只把场地原来那块平地挖开。挖开的边界取自 teaching_yard_0_2_4.py 的 SITE，与单体逐点相同。
南院西侧到西环路之间原来是坡地，卫星影像里铺装一直铺到路边，这一条也挖开，由单体的铺装接上；坡地贴着路边留 0.2 m。
北院西侧的坡地比院子高 0.03 至 0.41 m，没有动，院子西缘仍在 x = -86。
"""
import csv
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_3_0 as C
import teaching_yard_0_2_4 as G
from campus_0_3_0 import EPS, I, LOW, M, MODEL, ROOT, key

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_3_4.blend', MODEL/'Zhonghua_Yuhua_0_3_5.blend'
TEACH = MODEL/'Teaching_0_2_4.blend'
PREV = ROOT/'previews/Campus_0_3_5'
VERSION, REVIEW = '0.3.5', '全校 0.3.5 复核'
YARD, BANK, WALL = C.YARD, '场地_西区_坡地', '场地_挡墙_西区_教学楼院子'
STRIP = [(-86.0, 49.5), *G.WEST, (-86.0, 26.3)]                # 南院西侧，原来是坡地


def cut(b, a, c, near):
    """把 near 内的面沿直线 a-c 切开。"""
    a, c = Vector(a), Vector(c)
    d = (c-a).normalized()
    n = Vector((-d.y, d.x))
    fs = []
    for f in b.faces:
        s = [(v.co.xy-a).dot(n) for v in f.verts]
        t = [(v.co.xy-a).dot(d) for v in f.verts]
        if min(s) < -EPS and max(s) > EPS and min(t) < (c-a).length+EPS and max(t) > -EPS and near(f):
            fs.append(f)
    bmesh.ops.bisect_plane(b, geom=list({v for f in fs for v in f.verts})+list({e for f in fs for e in f.edges})+fs, dist=1e-5, plane_co=(*a, 0), plane_no=(*n, 0))


def dig(log):
    B = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('场地_') and any(c.name in ('场地_地面', '场地_挡墙', '场地_台阶') for c in o.users_collection):
            b = bmesh.new()
            b.from_mesh(o.data)
            b.transform(I@o.matrix_world)
            if any(-96 < v.co.x < -9 and 0 < v.co.y < 113 for v in b.verts):
                B[o.name] = b
            else:
                b.free()
    touched = {YARD, BANK, WALL}
    had = {n: {key(v.co) for v in B[n].verts} for n in touched}
    flat = lambda f: abs(f.normal.z) > .5
    # 院子：两块范围与旁边窄条相接的四处
    for a, c in (((-93.0, 19.7), (-92.9, 19.7)), ((-86.0, 49.5), (-85.8, 49.5)), ((-86.0, 63.6), (-85.8, 63.6)), ((-83.0, 86.6), (-82.7, 86.6))):
        cut(B[YARD], a, c, flat)
    for a, c in zip(STRIP, STRIP[1:]):
        cut(B[BANK], a, c, flat)
    cut(B[WALL], (-86.5, 49.5), (-85.9, 49.5), lambda f: True)
    cut(B[WALL], (-93.5, 19.7), (-92.95, 19.7), lambda f: True)
    # 切出来的点落在别的网格边上时，把那条边也断开，不留 T 形接缝
    for q in [v.co.copy() for n in had for v in B[n].verts if key(v.co) not in had[n]]:
        for n, b in B.items():
            for e in list(b.edges):
                a, d = e.verts[0].co, e.verts[1].co-e.verts[0].co
                L = d.length
                t = (q-a).dot(d)/L/L if L > 1e-5 else -1
                if EPS/L < t < 1-EPS/L and (a+d*t-q).length < EPS:
                    bmesh.utils.edge_split(e, e.verts[0], t)[1].co = q
                    touched.add(n)
    gone = {}
    for name, rings in ((YARD, list(G.SITE.values())), (BANK, [STRIP])):
        fs = [f for f in B[name].faces if flat(f) and any(G.inside(f.calc_center_median().xy, r) for r in rings)]
        gone[name] = sum(f.calc_area() for f in fs)
        bmesh.ops.delete(B[name], geom=fs, context='FACES')
    want = sum(abs(G.area(r)) for r in G.SITE.values())-abs(G.area(STRIP))
    assert abs(gone[YARD]-want) < .05, (gone[YARD], want)
    assert 0 <= gone[BANK]-abs(G.area(STRIP)) < 1.5, (gone[BANK], G.area(STRIP))        # 坡面比投影大一点
    fs = [f for f in B[WALL].faces if all(abs(v.co.x+86) < EPS and 26.3-EPS < v.co.y < 49.5+EPS or abs(v.co.y-26.3) < EPS and -93-EPS < v.co.x < -86+EPS for v in f.verts)
          or all(abs(v.co.x+93) < EPS and 19.7-EPS < v.co.y < 26.3+EPS for v in f.verts)]           # 南院西缘原来就有的一段，由单体的边墙接替
    assert fs
    log['去掉的矮挡墙'] = len(fs)
    bmesh.ops.delete(B[WALL], geom=fs, context='FACES')
    for name, b in B.items():
        if name not in touched:
            b.free()
            continue
        o = bpy.data.objects[name]
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        b.normal_update()
        b.transform(o.matrix_world.inverted()@M)
        b.to_mesh(o.data)
        b.free()
        o.data.update()
        o[REVIEW] = {YARD: '两个院子的平地挖开，改由教学楼单体的院子接上', BANK: '南院西侧一条挖开，铺装接到西环路边', WALL: '南院西缘的矮挡墙随之去掉'}.get(name, '接坡地切口处的边上加点，形状不变')
    log['只加点'] = sorted(touched-{YARD, BANK, WALL})
    log['挖开面积'] = {k: round(v, 1) for k, v in gone.items()}


def pending():
    with (ROOT/'previews/Campus_0_3_4/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    r = next(r for r in rows if r[0] == 'G28')
    r[4:] = ['南院西缘接西环路、北院西缘接坡地的地方没有照片；卫星影像里北院铺装还要往西约 3 m，那里现在是坡地，比院子高 0.03 至 0.41 m', '两个院子按卫星影像和照片做在教学楼 0.2.4 里；南院铺装接到路边，边缘比外侧高 0.2 至 0.55 m；北院西缘没有动', '院子西口的照片']
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    top = bpy.data.collections['教学楼']
    n = 0
    for o in list(top.all_objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and not me.users:
            bpy.data.meshes.remove(me)
        n += 1
    for c in [*top.children_recursive, top]:
        bpy.data.collections.remove(c)
    log['移除教学楼 0.2.3'] = n
    C.TEACH = TEACH
    C.teaching(log)
    dig(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, '0.2.4'
    s['范围'] = s['范围'].replace('教学楼 0.2.3', '教学楼 0.2.4')
    assert '教学楼 0.2.4' in s['范围']
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
