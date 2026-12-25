"""全校 0.3.0：从 0.2.4 换上 STREAM V6.9.4，放入教学楼 0.1.0，去掉教学楼预留位置，地面只在接楼处修边。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_3_0.py [-- 输出.blend]

地面改两处：
1. 预留块（顶 26.75）换成楼下地面 26.60，与院子连成一片，楼板在单体里。
2. 北楼北侧的散水按一层平面推到 y = 103.80（图上 y 像素 404 与 440 两条线），标高 26.60。原来 y = 101.60 以北就是坡地，会埋住一层北廊东端。
"""
import csv
from collections import defaultdict
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT/'models/blender'
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_2_4.blend', MODEL/'Zhonghua_Yuhua_0_3_0.blend'
STREAM, TEACH = MODEL/'STREAM_V6_9_4.blend', MODEL/'Teaching_0_1_0.blend'
PREV = ROOT/'previews/Campus_0_3_0'
VERSION, REVIEW = '0.3.0', '全校 0.3.0 复核'
M = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
I = M.inverted()
LOW = 1.0                                                     # 26.60
PAD, NEW = '预留_教学楼', '场地_西区_教学楼楼下地面'
YARD = '场地_西区_教学楼院子'
STRIPS = [(-83.0, -73.5, 101.6, 103.8), (-35.7, -12.7, 101.6, 103.8)]                       # 散水：x0, x1, y0, y1。中段本来就是院子
EPS = 2e-4


# ---------------------------------------------------------------- 地面
def key(p):
    return round(p[0], 3), round(p[1], 3), round(p[2], 3)


def ground(log):
    """在局部坐标里改地面。所有地面网格的顶点保持对齐，不留 T 形接缝。"""
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('场地_') and any(c.name in ('场地_地面', '场地_挡墙', '场地_台阶') for c in o.users_collection)]
    B = {}
    x0, x1, y0, y1 = -96, -9, 0, 113
    for o in obs:
        b = bmesh.new()
        b.from_mesh(o.data)
        b.transform(I@o.matrix_world)
        if any(x0 < v.co.x < x1 and y0 < v.co.y < y1 for v in b.verts):
            B[o.name] = b
        else:
            b.free()
    pad = bmesh.new()
    p = bpy.data.objects[PAD]
    pad.from_mesh(p.data)
    pad.transform(I@p.matrix_world)
    tops = [[v.co.xy.copy() for v in f.verts] for f in pad.faces if f.normal.z > .5]
    old = p.data
    bpy.data.objects.remove(p, do_unlink=True)
    bpy.data.meshes.remove(old)
    pad.free()
    touched = set()

    def split(points):
        """在所有网格里，把经过这些点的边在该处断开。"""
        for n, b in B.items():
            for q in points:
                for e in list(b.edges):
                    a, c = e.verts[0].co, e.verts[1].co
                    d = c-a
                    L = d.length
                    if L < 1e-5:
                        continue
                    t = (q-a).dot(d)/L/L
                    if EPS/L < t < 1-EPS/L and (a+d*t-q).length < EPS:
                        _, v = bmesh.utils.edge_split(e, e.verts[0], t)
                        v.co = q
                        touched.add(n)

    # 1. 切散水的边线
    def hits(f, r):
        xs, ys = [v.co.x for v in f.verts], [v.co.y for v in f.verts]
        return min(xs) < r[1]-EPS and max(xs) > r[0]+EPS and min(ys) < r[3]-EPS and max(ys) > r[2]+EPS or (
            abs(max(ys)-min(ys)) < EPS and r[2]-EPS < ys[0] < r[3]-EPS and min(xs) < r[1]-EPS and max(xs) > r[0]+EPS) or (
            abs(max(xs)-min(xs)) < EPS and r[0]-EPS < xs[0] < r[1]+EPS and min(ys) < r[3]-EPS and max(ys) > r[2]+EPS)
    for r in STRIPS:
        for co, no in (((0, r[3], 0), (0, 1, 0)), ((r[0], 0, 0), (1, 0, 0)), ((r[1], 0, 0), (1, 0, 0))):
            cut = []
            for n, b in B.items():
                fs = [f for f in b.faces if hits(f, r)]
                if not fs:
                    continue
                before = {key(v.co) for v in b.verts}
                g = list({v for f in fs for v in f.verts})+list({e for f in fs for e in f.edges})+fs
                bmesh.ops.bisect_plane(b, geom=g, dist=1e-5, plane_co=co, plane_no=no)
                cut += [v.co.copy() for v in b.verts if key(v.co) not in before]
            split(cut)
    # 2. 去掉散水范围内的地面和立面
    for r in STRIPS:
        for n, b in B.items():
            if n == YARD:
                continue
            gone = []
            for f in b.faces:
                c = f.calc_center_median()
                if r[0]-EPS < c.x < r[1]+EPS and r[2]-EPS < c.y < r[3]-EPS:
                    vertical = abs(f.normal.z) < .5
                    edge = vertical and (abs(c.x-r[0]) < EPS and r[0] < -80 or abs(c.x-r[1]) < EPS and r[1] > -20)
                    if not edge:
                        gone.append(f)
            if gone:
                bmesh.ops.delete(b, geom=gone, context='FACES')
                touched.add(n)
    # 3. 预留块东缘与路面之间的立面重做
    for n, b in B.items():
        gone = [f for f in b.faces if abs(f.normal.z) < .5 and all(abs(v.co.x+12.7) < EPS for v in f.verts) and 5.4 < f.calc_center_median().y < 103.8-EPS and not 101.0 < f.calc_center_median().y < 101.6]      # 中间 0.6 m 是院子自己的边
        if gone:
            bmesh.ops.delete(b, geom=gone, context='FACES')
            touched.add(n)
    # 路面穿过 26.60 的点
    cross = []
    for n, b in B.items():
        for e in b.edges:
            a, c = e.verts[0].co, e.verts[1].co
            if abs(a.x+12.7) < EPS and abs(c.x+12.7) < EPS and (a.z-LOW)*(c.z-LOW) < 0 and abs(a.z-LOW) > EPS and abs(c.z-LOW) > EPS and abs(a.y-c.y) > EPS and 5.4 < (a.y+c.y)/2 < 104:
                t = (LOW-a.z)/(c.z-a.z)
                cross.append(a+(c-a)*t)
    split(cross)

    # 4. 新地面：先放 26.60 的面，再把边界与四周接上
    new = bmesh.new()
    G = defaultdict(list)                                     # 开口边的端点
    for b in B.values():
        for e in b.edges:
            if len(e.link_faces) == 1:
                G['e'].append((e.verts[0].co.copy(), e.verts[1].co.copy()))
    # 各面的边界点要包含四周已有的点
    pts = {key(q)[:2]: q for a, c in G['e'] for q in (a, c)}
    polys = [list(t) for t in tops]+[[Vector((r[0], r[2])), Vector((r[1], r[2])), Vector((r[1], r[3])), Vector((r[0], r[3]))] for r in STRIPS]
    allp = [Vector(k) for k in pts]+[Vector(q) for t in tops for q in t]+[Vector((-83.0, 101.6)), Vector((-73.5, 101.6))]
    V = {}

    def vert(x, y, z):
        k = key((x, y, z))
        if k not in V:
            V[k] = new.verts.new((x, y, z))
        return V[k]
    for ring in polys:
        full = []
        for a, c in zip(ring, ring[1:]+ring[:1]):
            d = c-a
            L = d.length
            on = []
            for q in allp:
                t = (q-a).dot(d)/L/L
                if EPS/L < t < 1-EPS/L and (a+d*t-q).length < EPS:
                    on.append((t, q))
            full.append(a)
            for t, q in sorted(on, key=lambda s: s[0]):
                if (full[-1]-q).length > 2*EPS:
                    full.append(q)
        area = sum(a.x*c.y-c.x*a.y for a, c in zip(full, full[1:]+full[:1]))
        if area < 0:
            full.reverse()
        vs = [vert(q.x, q.y, LOW) for q in full]
        f = new.faces.new(vs)
        f.material_index = 0
    new.normal_update()
    # 边界边：对面若有同一平面位置、不同标高的开口边，补立面
    near = defaultdict(list)
    for a, c in G['e']:
        near[tuple(sorted((key(a)[:2], key(c)[:2])))].append((a, c))
    walls = 0
    for e in [e for e in new.edges if len(e.link_faces) == 1]:
        a, c = e.verts
        for p, q in near.get(tuple(sorted((key(a.co)[:2], key(c.co)[:2]))), []):
            if key(p)[:2] != key(a.co)[:2]:
                p, q = q, p
            if abs(p.z-LOW) < EPS and abs(q.z-LOW) < EPS:
                break
            loop = e.link_loops[0]
            u, w = (a, c) if loop.vert == a else (c, a)       # 地面绕向 u→w，立面反向
            zu, zw = (p.z, q.z) if u is a else (q.z, p.z)
            ring = [w, u]
            if abs(zu-LOW) > EPS:
                ring.append(vert(u.co.x, u.co.y, zu))
            if abs(zw-LOW) > EPS:
                ring.append(vert(w.co.x, w.co.y, zw))
            if len(ring) > 2:
                new.faces.new(ring).material_index = 1
                walls += 1
            break
    bmesh.ops.triangulate(new, faces=[f for f in new.faces if len(f.verts) > 4])
    new.normal_update()
    yard = bpy.data.objects[YARD]
    m = bpy.data.meshes.new('ME_'+NEW)
    new.transform(I.inverted())
    # 与其他地面一样，对象自身不带变换
    inv = yard.matrix_world.inverted()
    new.transform(inv)
    new.to_mesh(m)
    new.free()
    m.materials.append(next(s.material for s in yard.material_slots if s.material))
    m.materials.append(bpy.data.materials['场地_立面'])
    o = bpy.data.objects.new(NEW, m)
    o.matrix_world = yard.matrix_world
    bpy.data.collections['场地_地面'].objects.link(o)
    o['全校版本'], o['绝对标高'] = VERSION, '26.600'
    o['依据'] = '教学楼一层平面 -0.150 = 26.600；总平面 zhzx_yuhua_site_0d.jpg'
    o['可信度'] = '标高有图；北侧散水外缘按平面上的边线，y = 103.80'
    o['未核实'] = '散水外缘与北环路之间高差约 1.8 m，做成直立挡墙，没有护栏；照片只看到一小段'
    o[REVIEW] = '教学楼预留位置换成楼下地面'
    n = 0
    for name in sorted(touched):
        q = bpy.data.objects[name]
        b = B[name]
        b.normal_update()
        b.transform(q.matrix_world.inverted()@M)
        if not b.faces:
            me = q.data
            bpy.data.objects.remove(q, do_unlink=True)
            bpy.data.meshes.remove(me)
            log.setdefault('地面移除', []).append(name)
            continue
        b.to_mesh(q.data)
        q.data.update()
        q[REVIEW] = '接教学楼处修边'
        n += 1
    log['地面修边'] = sorted(k for k in touched if k in bpy.data.objects)
    log['新立面'] = walls
    for b in B.values():
        b.free()


# ---------------------------------------------------------------- 单体
def merge_materials(objects, have):
    n = 0
    for o in objects:
        for s in o.material_slots:
            b = s.material.name.rsplit('.', 1)
            if len(b) == 2 and b[1].isdigit() and b[0] in have:
                s.material = bpy.data.materials[b[0]]
                n += 1
    used = {s.material for o in bpy.data.objects for s in o.material_slots}
    for q in list(bpy.data.materials):
        b = q.name.rsplit('.', 1)
        if len(b) == 2 and b[1].isdigit() and b[0] in have and q not in used:
            bpy.data.materials.remove(q)
    return n


def stream(log):
    """只换 V6.9.4 改过和新增的对象，其余与 V6.9.3 相同。"""
    note = json.loads((ROOT/'previews/V6_9_4/changes_STREAM.json').read_text(encoding='utf8'))
    changed, added = [n for n, _ in note['punched']], note['added']
    where = {}
    for n in changed:
        o = bpy.data.objects[n]
        me = o.data
        assert me.users == 1, n
        where[n] = [c.name for c in o.users_collection]
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(STREAM), link=False) as (src, dst):
        dst.objects = changed+added
    for n, o in zip(changed+added, dst.objects):
        assert o.name == n, (o.name, n)
        for c in where.get(n) or [f'ST_{n[3:5]}']:
            bpy.data.collections[c].objects.link(o)
    log['STREAM'] = dict(换=len(changed), 加=len(added), 并回材质=merge_materials(dst.objects, have))


def teaching(log):
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(TEACH), link=False) as (src, dst):
        dst.collections = ['教学楼']
    top = dst.collections[0]
    assert top.name == '教学楼'
    bpy.context.scene.collection.children.link(top)
    log['教学楼'] = dict(对象=len(top.all_objects), 并回材质=merge_materials(top.all_objects, have))


def pending():
    with (ROOT/'previews/Campus_0_2_4/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    rows = [r for r in rows if r[0] != 'G22']                  # 平台北端已接教学楼
    rows += [['G25', '北楼北侧散水与北环路之间的挡墙', '-25', '103.8', '平面画出散水外缘，外侧道路比散水高约 1.8 m，没有剖面', '直立挡墙，墙顶没有护栏', '北侧现场照片或场地剖面'],
             ['G26', '教学楼东侧路与连桥', '-6', '46', '路面 27.5 左右，北桥二层桥底净高约 6 m；东侧两处花池和栏杆照片可见', '只做桥柱，花池、栏杆、标识牌未建', '东侧路照片'],
             ['G27', '教学楼南面西端台阶', '-90', '4', '西南角照片里有四级台阶从路边上到南廊，模型里南坡直接接到 26.60', '未做', '台阶位置和标高'],
             ['G28', '教学楼院子', '-50', '35', '铺装、水池、水渠、木平台和木坐凳照片可见', '用户 2026-12-25 定这版不做，地面仍是平铺装', '院子平面或俯拍']]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    ground(log)
    stream(log)
    teaching(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['STREAM版本'], s['教学楼版本'] = VERSION, 'V6.9.4', '0.1.0'
    s['范围'] = '地面、各楼预留位置、STREAM V6.9.4、教学楼 0.1.0（含大台阶、电梯和五座连桥）、行政楼 0.2.1（含 31.05 平台和报告厅外壳）、STREAM 前广场、食堂前楼梯和走道。其他楼、西大门、天桥、院子铺装和水池、树未建。'
    log['待核'] = pending()
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
