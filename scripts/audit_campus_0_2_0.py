"""全校 0.2.0 与行政楼 0.1.0 验收。各任务互不依赖，可两个进程并行。

blender -b models/blender/Zhonghua_Yuhua_0_2_0.blend --factory-startup -P scripts/audit_campus_0_2_0.py -- 任务
  ground  标高点、漏洞、台阶、坡度（沿用 audit_campus_0_1_0.py，只看地面网格）
  stream  STREAM 与单体 V6.9.3 逐项相同
  admin   行政楼与单体 0.1.0 逐项相同，网格封闭
  walk    平台、走道标高和空洞，各楼梯逐级走查，临空边栏杆，架空层净高
  faces   新对象之间、与场地和 STREAM 之间朝向相同的重合面
  diff    场地网格与 0.1.1 的差异只限计划内的范围
"""
import hashlib
import json
import sys
from math import radians
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
PREV = ROOT/'previews/Campus_0_2_0'
MODEL = ROOT/'models/blender'
job = sys.argv[-1]
turn = Matrix.Rotation(radians(-15), 4, 'Z')
M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn
I = M.inverted()
PROPS = ('场地_广场小品', '场地_食堂前走道')
bad = []


def need(ok, msg):
    print(('通过 ' if ok else '失败 ')+msg, flush=True)
    if not ok:
        bad.append(msg)


def save(name, **k):
    PREV.mkdir(parents=True, exist_ok=True)
    (PREV/f'audit_{name}.json').write_text(json.dumps(dict(**k, 失败=bad), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print(f'结论 {name} 失败 {len(bad)} 项')
    if bad:
        raise SystemExit(1)


def prop(o):
    return any(c.name in PROPS for c in o.users_collection)


def soup(keep):
    V, F, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not keep(o):
            continue
        k, T = len(V), I@o.matrix_world
        V += [T@v.co for v in o.data.vertices]
        for p in o.data.polygons:
            F.append([k+i for i in p.vertices])
            own.append(o.name)
    return V, F, own


def mesh_sig(o):
    m = o.data
    a = np.empty(len(m.vertices)*3, 'f')
    m.vertices.foreach_get('co', a)
    b = np.empty(len(m.loops), 'i')
    m.loops.foreach_get('vertex_index', b)
    c = np.empty(len(m.polygons), 'i')
    m.polygons.foreach_get('material_index', c)
    h = hashlib.sha1(a.tobytes()+b.tobytes()+c.tobytes())
    for u in m.uv_layers:
        e = np.empty(len(m.loops)*2, 'f')
        u.data.foreach_get('uv', e)
        h.update(e.tobytes())
    h.update(repr(([[round(q, 5) for q in r] for r in o.matrix_world], [s.material.name for s in o.material_slots if s.material], sorted((k, str(v)) for k, v in o.items()))).encode())
    return h.hexdigest()


if job in ('ground', 'stream'):
    import campus_0_2_0 as N
    f = ROOT/'scripts/audit_campus_0_1_0.py'
    t = f.read_text(encoding='utf-8')
    subs = [("ROOT/'previews/Campus_0_1_0'", "ROOT/'previews/Campus_0_2_0'"), ('STREAM_V6_9_2.blend', 'STREAM_V6_9_3.blend'), ('单体 V6.9.2', '单体 V6.9.3'),
            ("obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('ST_')]",
             "obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(('ST_', 'XZ_')) and not any(c.name in ('场地_广场小品', '场地_食堂前走道') for c in o.users_collection)]"),
            ('f\'STREAM 以外只有场地和预留位置，共 {len(obs)} 个网格\'', "f'地面网格 {len(obs)} 个，其余为 STREAM、行政楼和小品'")]
    for a, b in subs:
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    if job == 'ground':
        sys.modules['campus_0_1_0'] = SimpleNamespace(**N.ground())
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

if job == 'admin':
    here = {o.name: mesh_sig(o) for o in bpy.data.objects if o.name.startswith('XZ_')}
    loose = []
    import bmesh
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.startswith('XZ_') or prop(o)):
            b = bmesh.new()
            b.from_mesh(o.data)
            if any(not e.is_manifold for e in b.edges) or any(q.calc_area() < 1e-9 for q in b.faces):
                loose.append(o.name)
            b.free()
            for k in ('依据', '可信度', '未核实'):
                if not o.get(k):
                    loose.append(f'{o.name} 缺 {k}')
    need(not loose, f'行政楼和小品网格封闭、无零面积面、属性齐全 {loose[:4]}')
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    need(not dup, f'没有重复材质 {dup[:4]}')
    bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Admin_0_1_0.blend'))
    there = {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
    need(not d, f'行政楼 {len(there)} 个对象与单体逐项相同 {d[:4]}')
    save('admin', 对象=len(there), 差异=d)

if job == 'walk':
    import admin_0_1_0 as A
    import campus_0_2_0 as N
    import stream_v6_9_3 as S
    V, F, own = soup(lambda o: not o.name.startswith('ST_') or '南平台' in o.name or '西侧大阶梯' in o.name)
    tree = BVHTree.FromPolygons(V, F)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))

    def h(x, y, z):
        r = tree.ray_cast(Vector((x, y, z)), down)
        return r[0].z if r[0] else None

    def level(name, regions, cut, z, skip=()):
        miss, n = [], 0
        for x0, x1, y0, y1 in A.rects(regions, cut):
            for x in np.arange(x0+.13, x1-.1, .31):
                for y in np.arange(y0+.13, y1-.1, .31):
                    if any(a < x < b and c < y < d for a, b, c, d in skip):
                        continue
                    n += 1
                    q = h(x, y, z+.6)
                    if q is None or not -.035 < q-z < .013:
                        miss.append((round(float(x), 2), round(float(y), 2), None if q is None else round(q, 3)))
        need(not miss, f'{name} {n} 个测点都在 {z+25.6:.2f}（缝内低 0.03 m）{miss[:5]}')
        return n
    wells = [(a-.17, b+.17, c-.17, d+.17) for a, b, c, d in A.WELLS]
    edge = [(-29.7, A.EDGE_E, -18.4, -17.9), (-29.7, A.EDGE_E, -44.1, -43.6)]             # 栏杆脚
    n1 = level('31.05 平台', A.WALK, A.NO_WALK+wells, A.DK, edge)
    n2 = level('食堂前走道', [(S.WX0, S.WX1, N.CN-1, N.CTOP), (S.WX0, N.MEET, N.CS+1, N.CN-1), (N.MEET, N.CE, N.BACK_Y+.02, N.CN-1)], [], N.TOP)
    n3 = level('食堂前西侧平台', [(N.DECK_X[0]+.25, N.DECK_X[1]-.15, N.BACK_Y+.25, N.FRONT)], [(11.4, 12.3, -54.9, -53.9)], N.PZ)

    def stair(name, axis, c, a, b, steps, z0, z1, over=1.4):
        out = []
        for q in c:
            s = np.arange(a, b, .02 if b > a else -.02)
            z, zz = z0, []
            for v in s:
                p = h(*((v, q) if axis == 'x' else (q, v)), z+over)
                if p is None:
                    need(False, f'{name} 在 {v:.2f} 处踏空')
                    return
                zz.append(p)
                z = p
            d = np.diff(zz)
            k = int((np.abs(d) > .06).sum())
            ok = k == steps and np.abs(d).max() < .171 and abs(zz[0]-z0) < .04 and abs(zz[-1]-z1) < .04
            out.append((ok, k, round(float(np.abs(d).max()), 3), round(zz[0], 2), round(zz[-1], 2)))
        need(all(o[0] for o in out), f'{name} {len(out)} 条线走查，{out[0][1]} 级，单步最大 {max(o[2] for o in out)} m，{out[0][3]+25.6:.2f} → {out[0][4]+25.6:.2f} {[] if all(o[0] for o in out) else out}')
    stair('南端下行楼梯', 'x', (-56.1, -52.2, -50.7), -39.6, -22.3, 36, 0, A.DK)
    stair('食堂前上行楼梯', 'y', (-3.4, -1.9, 1.2), -44.5, -53.8, 23, A.DK, N.TOP)
    stair('STREAM 西侧大楼梯', 'y', (-3.4, -1.6, 1.1), -15.507, -5.0, 23, A.DK, 9.0)
    stair('食堂西北台阶上段', 'y', (12.6, 13.4, 14.3), -63.9, -60.3, 9, 2.667, 4.0)
    stair('大台阶', 'x', (-19.1, -31.0, -43.2), 12.8, 9.2, 10, 4.0, A.DK)
    stair('西北侧台阶', 'x', (-10.5, -14.0, -16.6), .1, 12.9, 27, 0, 4.0)
    stair('西南侧台阶', 'x', (-45.6, -47.0, -52.6), .1, 12.9, 27, 0, 4.0)
    stair('报告厅下沉门北踏步', 'y', (-11.8, -10.2), -32.2, -34.2, 5, 0, -.59)
    stair('报告厅下沉门南踏步', 'y', (-11.8, -10.2), -39.6, -37.6, 5, 0, -.59)

    # 临空边：沿走道边界每 0.25 m 查一次，外侧 1.2 m 处低 0.6 m 以上就必须有扶手
    def border(regions, cut):
        R = A.rects(regions, cut)
        hit = lambda x, y: any(a < x < b and c < y < d for a, b, c, d in R)
        for x0, x1, y0, y1 in R:
            for x in np.arange(x0+.05, x1, .25):
                for y, s in ((y0, -1), (y1, 1)):
                    if not hit(x, y+s*.02):
                        yield x, y, 0, s
            for y in np.arange(y0+.05, y1, .25):
                for x, s in ((x0, -1), (x1, 1)):
                    if not hit(x+s*.02, y):
                        yield x, y, s, 0
    allow = {
        '平台北端接教学楼': lambda x, y: y > 5.0 and x < -13,
        '大台阶': lambda x, y: x > 9.3 and -44.2 < y < -17.8 and True,
        '楼梯口': lambda x, y: abs(x-A.HEAD_X) < .1 and -56.6 < y < -50.2 or S.WX0-.1 < x < S.WX1+.1 and (abs(y+13.8) < .1 or abs(y+44.97) < .1 or abs(y-N.CTOP) < .1),
        '走道接食堂': lambda x, y: x > N.MEET-.15 and y < -60.5,
        '走道东端接天桥': lambda x, y: x > N.CE-.1}
    seen, gaps, total = {}, [], 0
    for z, regions, cut in ((A.DK, A.WALK, A.NO_WALK+wells), (N.TOP, [(S.WX0, S.WX1, N.CN-1, N.CTOP), (S.WX0, N.MEET, N.CS+1, N.CN-1), (N.MEET, N.CE, N.BACK_Y, N.CN-1)], [])):
        for x, y, dx, dy in border(regions, cut):
            total += 1
            q = min((h(x+dx*d, y+dy*d, z+.35) if h(x+dx*d, y+dy*d, z+.35) is not None else -9) for d in (.35, 1.3))
            if q > z-.6:
                q2 = h(x+dx*1.6, y+dy*1.6, z+.35)
                if q2 is not None and q2 > z-.6:
                    continue
            o = Vector((x-dx*.45, y-dy*.45, 0))
            found = False
            for e in (1.175, 1.155, 1.18, .60, 1.0):
                r = tree.ray_cast(o+Vector((0, 0, z+e)), Vector((dx, dy, 0)), 1.9)
                found = found or r[0] is not None
            if not found:
                k = next((k for k, f in allow.items() if f(x, y)), None)
                if k:
                    seen[k] = seen.get(k, 0)+1
                else:
                    gaps.append((round(float(x), 2), round(float(y), 2), z))
    print('  允许敞开的边', {k: f'{v*.25:.1f} m' for k, v in seen.items()})
    need(not gaps, f'平台和走道边界 {total} 个测点，临空处除约定敞开的边外都有栏杆或墙 {gaps[:8]}（共 {len(gaps)}）')

    # 架空层净高
    low = []
    for x in np.arange(-29, 9, .53):
        for y in np.arange(-57, 5, .53):
            g = h(x, y, 1.9)
            if g is None or g > .9:
                continue
            r = tree.ray_cast(Vector((x, y, g+.05)), up)
            if r[0] is not None and r[0].z-g < 2.2 and not (x < -29.6 or y < -49.2 and x < -30):
                low.append((round(float(x), 1), round(float(y), 1), round(r[0].z-g, 2)))
    low = [p for p in low if not (abs(p[0]+9.4) < .15 and -37 < p[1] < -34.9)]           # 报告厅下沉门洞自身
    low = [p for p in low if not (-21 < p[1] < -7 and p[0] > .3) and not (-55 < p[1] < -43.9 and p[0] > .3)]
    need(not low, f'平台下净高都在 2.2 m 以上 {low[:6]}（共 {len(low)}）')
    save('walk', 平台测点=n1, 走道测点=n2, 西侧平台测点=n3, 边界测点=total, 敞开={k: v*.25 for k, v in seen.items()}, 缺口=gaps)

if job == 'faces':
    near = ('南平台', '西侧大阶梯', '架空平台')                # STREAM 只取与新对象相邻的构件
    V, F, own = soup(lambda o: not o.name.startswith('ST_') or any(k in o.name for k in near))
    A3 = np.array([v[:] for v in V])
    new = [i for i, n in enumerate(own) if n.startswith('XZ_') or bpy.data.objects[n].users_collection[0].name in PROPS]
    tree = BVHTree.FromPolygons(V, F)
    nor = {}

    def normal(i):
        if i not in nor:
            f = F[i]
            nor[i] = (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).normalized()
        return nor[i]
    out, hidden = {}, 0
    for i in new:
        c = Vector(A3[F[i]].mean(0))
        n = normal(i)

        def covered():
            '面心外 4 mm 处若在某个封闭体内部，这个面看不见'
            q = tree.ray_cast(c+n*.004, n)
            return q[0] is not None and any(normal(k).dot(n) > .01 for _, _, k, _ in tree.find_nearest_range(q[0], .0004))      # 贴合处两个面同距，任一个朝外即在体内
        for p, m, j, d in tree.find_nearest_range(c, .0007):
            if j != i and normal(j).dot(n) > .9995 and abs((p-c).dot(n)) < .0006:
                if covered():
                    hidden += 1
                    break
                k = tuple(sorted((own[i], own[j])))
                e = out.setdefault(k, [0, tuple(round(v, 2) for v in c)])
                e[0] += 1
                break
    for k, v in sorted(out.items(), key=lambda t: -t[1][0])[:40]:
        print('  重合', v[0], k, v[1])
    need(sum(v[0] for v in out.values()) == 0, f'新对象 {len(new)} 个面，朝向相同且看得见的重合面 {sum(v[0] for v in out.values())} 处，埋在实体里的 {hidden} 处')
    save('faces', 面数=len(new), 埋藏=hidden, 重合=[[*k, *v] for k, v in out.items()])

if job == 'diff':
    def site():
        d = {}
        for o in bpy.data.objects:
            if o.type == 'MESH' and not o.name.startswith(('ST_', 'XZ_')) and not prop(o):
                T = I@o.matrix_world
                tri = []
                for p in o.data.polygons:
                    q = [T@o.data.vertices[i].co for i in p.vertices]
                    tri.append(q)
                d[o.name] = tri
        return d
    a = site()
    bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Zhonghua_Yuhua_0_1_1.blend'))
    b = site()

    def tops(d):
        V, F, own = [], [], []
        for n, t in d.items():
            for q in t:
                k = len(V)
                V += q
                F.append(list(range(k, k+len(q))))
                own.append(n)
        return BVHTree.FromPolygons(V, F), own
    (ta, oa), (tb, ob) = tops(a), tops(b)
    zone = lambda x, y: -42 <= x <= 78.1 and -61.1 <= y <= 5.4 or -75.2 <= x <= -29.5 and -45 <= y <= -16   # 后者为原行政楼预留位置
    out, n, inside_ = [], 0, 0
    for x in np.arange(-136, 291, 1.5)+.017:
        for y in np.arange(-254, 119, 1.5)+.013:
            p, q = [t.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0] for t in (ta, tb)]
            if p is None and q is None:
                continue
            n += 1
            if p is None or q is None or abs(p.z-q.z) > .004:
                if zone(x, y):
                    inside_ += 1
                else:
                    out.append((round(float(x), 1), round(float(y), 1), None if p is None else round(p.z, 3), None if q is None else round(q.z, 3)))
    worst = max((abs(o[2]-o[3]) for o in out if o[2] is not None and o[3] is not None), default=0)
    print('  计划范围外的变化', out[:8])
    need(all(o[2] is not None and o[3] is not None for o in out) and worst < .05, f'{n} 个地面测点，计划范围内变 {inside_} 个，范围外 {len(out)} 个、最大 {worst:.3f} m（坡地重新剖分，允许 0.05 m）')
    save('diff', 测点=n, 范围内变化=inside_, 范围外=out, 新增网格=sorted(a.keys()-b.keys()), 移除网格=sorted(b.keys()-a.keys()))
