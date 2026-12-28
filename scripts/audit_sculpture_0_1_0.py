"""广场雕塑 0.1.0 验收。单体文件和全校文件都能跑。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_sculpture_0_1_0.py -- 任务
  mesh    封闭、朝外、无零面积面、有 UV 和依据属性、共用网格、总高
  touch   四条之间的穿插逐处列出；每片板都接在同一条的芯上，没有悬空的零件
  site    只对全校文件：柱脚都插进草坪，四周不碰别的东西，朝向正确
  photo   同机位投影与照片读数的偏差（读数在 sculpture_points_0_1_0.json）
"""
from pathlib import Path
import json, sys

import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import sculpture_plan_0_1_0 as G

job = sys.argv[-1]
WHOLE = 'Zhonghua' in bpy.data.filepath
OUT = ROOT/('previews/Campus_0_8_5' if WHOLE else 'previews/Sculpture_0_1_0')
OUT.mkdir(parents=True, exist_ok=True)
if WHOLE:
    import campus_0_8_5 as C
    INV = (C.M@Matrix.Translation(C.AT)).inverted()
else:
    INV = Matrix()
obs = sorted((o for o in bpy.data.objects if o.name.startswith('DS_')), key=lambda o: o.name)
fails = []


def need(ok, text):
    print('通过' if ok else '失败', text, flush=True)
    if not ok:
        fails.append(text)


def world(o):
    A = np.array(INV@o.matrix_world)
    c = np.empty(len(o.data.vertices)*3)
    o.data.vertices.foreach_get('co', c)
    return c.reshape(-1, 3)@A[:3, :3].T+A[:3, 3]


data = {}
if job == 'mesh':
    need(len(obs) == 28 and len({o.data.name for o in obs}) == 7, f'{len(obs)} 个对象共用 {len({o.data.name for o in obs})} 份网格')
    for me in {o.data for o in obs}:
        b = bmesh.new()
        b.from_mesh(me)
        ok = all(e.is_manifold for e in b.edges) and min(f.calc_area() for f in b.faces) > 1e-7 and b.calc_volume(signed=True) > 0
        flip = sum(f.normal.dot(e.link_faces[1].normal) < -.9999 for f in b.faces for e in f.edges if e.link_faces[0] == f)
        need(ok and not flip, f'{me.name} 封闭、朝外、无零面积、无折叠，{len(b.faces)} 面')
        b.free()
    need(all(o.data.uv_layers and all(o.get(k) for k in ('依据', '可信度', '未核实', '雕塑版本')) for o in obs), 'UV 和依据、可信度、未核实、版本属性齐全')
    z = np.concatenate([world(o) for o in obs])[:, 2]
    need(abs(z.max()-G.HEIGHT) < .03 and abs(z.min()+G.BURY) < .01, f'最高 {z.max():.3f} m，最低 {z.min():.3f} m')
    data = dict(top=float(z.max()))

if job == 'touch':
    tree = lambda o, s=None: BVHTree.FromPolygons(world(o).tolist(), [tuple(p.vertices) for p in o.data.polygons])
    T = {o.name: tree(o) for o in obs}
    own = lambda n: n.split('_')[1]
    loose = [n for n in T if not n.endswith('芯') and not (T[n].overlap(T[f'DS_{own(n)}_板槽芯']) or 1 < int(n[-1]) < 6 and T[n].overlap(T[f'DS_{own(n)}_板槽芯']))]
    need(not loose, f'每片板都接在本条的芯上 {loose}')
    first = [n for n in T if own(n) == '缎带1']
    hits = []
    for a in first:
        for b in T:
            if own(b) != '缎带1':
                h = T[a].overlap(T[b])
                if h:
                    A = world(bpy.data.objects[a])
                    p = np.array([A[list(bpy.data.objects[a].data.polygons[i].vertices)].mean(0) for i, _ in h])
                    hits.append((a, b, len(h), p.mean(0).round(2).tolist(), float(np.ptp(p, axis=0).max().round(2))))
    for h in hits:
        print('  穿插', *h)
    print(f'缎带1 与别条的穿插 {len(hits)} 对（对称，其余三条相同）')
    data = dict(hits=hits)

if job == 'site':
    assert WHOLE
    box = np.concatenate([world(o) for o in obs])
    lo, hi = box.min(0)-.05, box.max(0)+.05
    near = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o in obs or not o.data.vertices:
            continue
        w = world(o)
        if (w.min(0) > hi).any() or (w.max(0) < lo).any():
            continue
        t = BVHTree.FromPolygons(w.tolist(), [tuple(p.vertices) for p in o.data.polygons])
        near.append((o.name, sum(len(t.overlap(BVHTree.FromPolygons(world(q).tolist(), [tuple(p.vertices) for p in q.data.polygons]))) for q in obs)))
    hit = [n for n, k in near if k]
    print('  范围内的对象', near)
    need(hit == ['场地_西区_广场草坪'], f'只与草坪相交 {hit}')
    dep = bpy.context.evaluated_depsgraph_get()
    bad = []
    for x in np.arange(-1.5, 1.6, .5):
        for y in np.arange(-1.5, 1.6, .5):
            p = INV.inverted()@Vector((x, y, .5))
            r = bpy.context.scene.ray_cast(dep, p, Vector((0, 0, -1)), distance=2.)
            if r[0] and not r[4].name.startswith('DS_') and abs((INV@r[1]).z) > .02:
                bad.append((x, y, round((INV@r[1]).z, 3)))
    need(not bad, f'柱脚四周的草坪与雕塑零点同高 {bad[:3]}')
    a = world(bpy.data.objects['DS_缎带1_板1'])
    foot = a[a[:, 2] < .01].mean(0)
    need(foot[0] < -.4 and foot[1] < 0, f'第一条的宽面朝西，柱脚中心在西南 {foot.round(2).tolist()}')
    data = dict(near=near)

if job == 'photo':
    pts = json.loads((ROOT/'scripts/sculpture_points_0_1_0.json').read_text(encoding='utf-8'))
    import photo_cameras_sculpture_0_1_0 as P
    from math import cos, pi, sin
    S0, S1 = G.surface(0), G.surface(G.THICK)
    E = {'Po': S0[:, 0], 'Pi': S0[:, -1], 'Qo': S1[:, 0], 'Qi': S1[:, -1], 'Cp': S0[-1], 'Cq': S1[-1]}
    NUM = {'F': 0, 'R': 1, 'B': 2, 'L': 3}
    for cam, rows in pts['边'].items():
        c, d = P.KEYS[cam], []
        k0 = pts['转向'][cam]
        s = 1000*np.linalg.norm(np.array(c['eye'])-np.array(P.AT)-(0, 0, 6))/c['f']/10     # 像素折成厘米
        for rb, ed, uv in rows:
            t = (NUM[rb]+k0)*pi/2
            q = E[ed]@np.array([[cos(t), sin(t), 0], [-sin(t), cos(t), 0], [0, 0, 1]])+P.AT
            w = np.array([P.project(cam, p) for p in q])
            a, b = w[:-1], w[1:]-w[:-1]
            for u in np.array(uv):
                f = np.clip(((u-a)*b).sum(1)/np.maximum((b*b).sum(1), 1e-9), 0, 1)
                d.append(np.linalg.norm(a+f[:, None]*b-u, axis=1).min()*s)
        d = np.array(d)
        print(f'  {c["name"]} {len(d)} 点，均方根 {np.sqrt((d**2).mean()):.1f} cm，中位 {np.median(d):.1f}，九成以内 {np.percentile(d, 90):.1f}，最大 {d.max():.1f}，超过 14 cm 的 {int((d > 14).sum())} 点')
        need(np.percentile(d, 90) < 14, f'{c["name"]} 九成的点在 14 cm（总宽 5%）以内')
        data[cam] = dict(rms=float(np.sqrt((d**2).mean())), p90=float(np.percentile(d, 90)), max=float(d.max()), over=int((d > 14).sum()), n=len(d))

(OUT/f'audit_sculpture_{job}.json').write_text(json.dumps(dict(fails=fails, **data), ensure_ascii=False, indent=1, default=str), encoding='utf-8')
assert not fails, fails
print('OK', job)
