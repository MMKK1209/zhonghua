"""全校 0.3.1：从 0.3.0 换上教学楼 0.1.1，并在南院转角平台下为地下楼梯口下沉一块地面。STREAM V6.9.4、行政楼 0.2.1 和其余场地不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_3_1.py [-- 输出.blend]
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
from campus_0_3_0 import EPS, I, LOW, M, MODEL, ROOT, key

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_3_0.blend', MODEL/'Zhonghua_Yuhua_0_3_1.blend'
TEACH = MODEL/'Teaching_0_1_1.blend'
PREV = ROOT/'previews/Campus_0_3_1'
VERSION, REVIEW = '0.3.1', '全校 0.3.1 复核'
YARD, UNDER, NEW = C.YARD, C.NEW, '场地_西区_教学楼地下楼梯口'
# 坑的四边压在楼梯口矮墙的厚度里，东边在长廊楼板下面
PIT, FLOOR = (-32.23, -21.50, 20.20, 28.54), -3.30


def recess(log):
    x0, x1, y0, y1 = PIT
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
    touched = {YARD, UNDER}

    def split(points):
        """别的网格里经过这些点的边在该处断开，不留 T 形接缝。"""
        for n, b in B.items():
            for q in points:
                for e in list(b.edges):
                    a, d = e.verts[0].co, e.verts[1].co-e.verts[0].co
                    L = d.length
                    t = (q-a).dot(d)/L/L if L > 1e-5 else -1
                    if EPS/L < t < 1-EPS/L and (a+d*t-q).length < EPS:
                        bmesh.utils.edge_split(e, e.verts[0], t)[1].co = q
                        touched.add(n)
    hit = lambda f: abs(f.normal.z) > .5 and min(v.co.x for v in f.verts) < x1-EPS and max(v.co.x for v in f.verts) > x0+EPS and min(v.co.y for v in f.verts) < y1-EPS and max(v.co.y for v in f.verts) > y0+EPS
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
        cut = []
        for n in (YARD, UNDER):
            b = B[n]
            fs = [f for f in b.faces if hit(f)]
            old = {key(v.co) for v in b.verts}
            bmesh.ops.bisect_plane(b, geom=list({v for f in fs for v in f.verts})+list({e for f in fs for e in f.edges})+fs, dist=1e-5, plane_co=co, plane_no=no)
            cut += [v.co.copy() for v in b.verts if key(v.co) not in old]
        split(cut)
    inside = lambda c: x0 < c.x < x1 and y0 < c.y < y1
    area = 0
    for n in (YARD, UNDER):
        gone = [f for f in B[n].faces if abs(f.normal.z) > .5 and inside(f.calc_center_median())]
        area += sum(f.calc_area() for f in gone)
        assert all(abs(v.co.z-LOW) < EPS for f in gone for v in f.verts)
        bmesh.ops.delete(B[n], geom=gone, context='FACES')
    assert abs(area-(x1-x0)*(y1-y0)) < .01, area
    # 坑壁：沿坑口现有的边往下接，坑底一块
    new, V, rim = bmesh.new(), {}, []

    def vert(p):
        k = key(p)
        if k not in V:
            V[k] = new.verts.new(p)
        return V[k]
    on = lambda p: x0-EPS < p.x < x1+EPS and y0-EPS < p.y < y1+EPS and (min(abs(p.x-x0), abs(p.x-x1)) < EPS or min(abs(p.y-y0), abs(p.y-y1)) < EPS)
    for n in (YARD, UNDER):
        for e in B[n].edges:
            a, c = (v.co for v in e.verts)
            m = (a+c)/2
            if len(e.link_faces) == 1 and on(a) and on(c) and on(m):
                u, w = (v.co for v in ((e.verts[0], e.verts[1]) if e.link_loops[0].vert == e.verts[0] else (e.verts[1], e.verts[0])))
                rim.append((key(u)[:2], key(w)[:2]))
                f = new.faces.new([vert(q) for q in (w, u, Vector((u.x, u.y, FLOOR)), Vector((w.x, w.y, FLOOR)))])
                f.material_index = 1
    step = dict(rim)
    ring = [rim[0][0]]
    while step[ring[-1]] != ring[0]:
        ring.append(step[ring[-1]])
    assert len(ring) == len(rim), (len(ring), len(rim))
    f = new.faces.new([vert(Vector((*p, FLOOR))) for p in ring])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    bmesh.ops.triangulate(new, faces=[f])
    new.normal_update()
    yard = bpy.data.objects[YARD]
    m = bpy.data.meshes.new('ME_'+NEW)
    new.transform(yard.matrix_world.inverted()@M)
    new.to_mesh(m)
    new.free()
    m.materials.append(next(s.material for s in yard.material_slots if s.material))
    m.materials.append(bpy.data.materials['场地_立面'])
    o = bpy.data.objects.new(NEW, m)
    o.matrix_world = yard.matrix_world
    bpy.data.collections['场地_地面'].objects.link(o)
    o['全校版本'], o['绝对标高'] = VERSION, f'{FLOOR+25.6:.3f}'
    o['依据'] = '教学楼一层平面 references/ref_bd.jpg，楼梯箭头标“下”'
    o['可信度'] = '位置有图'
    o['未核实'] = '深度为推定，只为容下教学楼单体里的地下楼梯；地下室没有做'
    o[REVIEW] = '南院转角平台下的楼梯口，地面下沉'
    for name in sorted(touched):
        q = bpy.data.objects[name]
        b = B[name]
        long = [f for f in b.faces if len(f.verts) > 4]
        bmesh.ops.triangulate(b, faces=long)
        b.normal_update()
        b.transform(q.matrix_world.inverted()@M)
        b.to_mesh(q.data)
        q.data.update()
        q[REVIEW] = '地下楼梯口处修边'
    for b in B.values():
        b.free()
    log['地面修边'] = sorted(touched)


def pending():
    with (ROOT/'previews/Campus_0_3_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    r = next(r for r in rows if r[0] == 'G28')
    r[4] = '南北两个院子各有水池、木平台、坐凳和铺装，照片可见（南院：雪景视频、jx04；北院：jx24）'
    rows.append(['G29', '南院地下楼梯口', '-27', '24.4', '平面标“下”，照片只看得到矮墙和栏杆，深度和通到哪里没有资料', f'地面下沉到 {FLOOR+25.6:.2f}，楼梯做到 22.70 用墙封住', '地下层平面或楼梯口照片'])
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
    log['移除教学楼 0.1.0'] = n
    C.TEACH = TEACH
    C.teaching(log)
    recess(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, '0.1.1'
    s['范围'] = s['范围'].replace('教学楼 0.1.0（含大台阶、电梯和五座连桥）', '教学楼 0.1.1（含转角平台、地下楼梯口、电梯和五座连桥）')
    assert '0.1.1' in s['范围']
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
