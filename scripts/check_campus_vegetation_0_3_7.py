"""检查植被 0.3.7，只读：只有两个院子的普通草坪变了，方格缝没了，草叶不伸出草坪。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_7.py -- 报告.txt

同一套量法也量 0.3.6 当反例：它必须被判为有缝。
"""
from pathlib import Path
import math
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_7 as N

REPORT = Path(sys.argv[sys.argv.index('--')+1:][0]).resolve()
F = {v: ROOT/f'models/vegetation/Campus_Vegetation_{v}.blend' for v in ('0_3_6', '0_3_7')}
rep, bad = [], []
say = lambda *a: (rep.append(' '.join(map(str, a))), print('REP', rep[-1], flush=True))


def need(ok, t):
    say('通过' if ok else '失败', t)
    if not ok:
        bad.append(t)


def sig(o):
    d, g = o.data, ()
    if o.type == 'MESH':
        g = [len(d.vertices), len(d.polygons), hash(N.coords(d).tobytes()), tuple(m.name for m in d.materials if m)]
        for a in d.attributes:
            if a.name in ('rot', 'scl', 'idx', 'UVMap', 'Color', 'material_index'):
                k, t = {'FLOAT_VECTOR': ('vector', 3), 'INT': ('value', 1), 'FLOAT2': ('vector', 2), 'FLOAT_COLOR': ('color', 4)}[a.data_type]
                b = np.empty(len(a.data)*t, 'i4' if t == 1 else 'f4')
                a.data.foreach_get(k, b)
                g.append((a.name, hash(b.tobytes())))
    mods = tuple((m.type, m.node_group.name if m.type == 'NODES' and m.node_group else '') for m in o.modifiers)
    return (o.type, tuple(round(x, 5) for r in o.matrix_basis for x in r), o.instance_collection.name if o.instance_collection else '', tuple(g), mods, o.hide_render, tuple(sorted(c.name for c in o.users_collection if c.library is None)))


def roots(y, t):
    """这一片所有草叶面片的脚根两点，整块的按实例展开。"""
    o, e = bpy.data.objects[f'ZB_{y}_草坪_草坪{t}'], bpy.data.objects[f'ZB_{y}_草坪_草坪_边{t}']
    me, p = o.data, N.coords(o.data).astype(float)
    r = np.empty(len(p)*3, 'f4')
    me.attributes['rot'].data.foreach_get('vector', r)
    r = r.reshape(-1, 3)[:, 2]
    idx = np.zeros(len(p), 'i4')
    if 'idx' in me.attributes:
        me.attributes['idx'].data.foreach_get('value', idx)
        src = sorted(bpy.data.collections[N.NEW].objects, key=lambda q: q.name)
    else:
        src = list(bpy.data.collections[N.OLD].objects)
    tile = [N.coords(q.data).reshape(-1, 4, 3)[:, :2].astype(float) for q in src]
    out = []
    for c, a, k in zip(p, r, idx):
        q = tile[k].copy()
        x, w = q[..., 0].copy(), q[..., 1].copy()
        q[..., 0], q[..., 1], q[..., 2] = x*math.cos(a)-w*math.sin(a)+c[0], x*math.sin(a)+w*math.cos(a)+c[1], q[..., 2]+c[2]
        out.append(q)
    return np.concatenate(out), N.coords(e.data).reshape(-1, 4, 3)[:, :2].astype(float), p[0, :2] % 1


def measure():
    seam, over, count = {}, {}, {}
    for y in N.YARDS:
        g = N.ground(y)
        W, E, h = [], [], None
        for t in ('', '_推定'):
            a, b, h = roots(y, t)
            W.append(a)
            E.append(b)
        W, E = np.concatenate(W), np.concatenate(E)
        s = np.linspace(.1, .9, 5)
        for n, q in (('整块', W), ('边上', E)):
            pt = (q[:, None, 0, :2]*(1-s[None, :, None])+q[:, None, 1, :2]*s[None, :, None]).reshape(-1, 2)
            d = np.abs((pt-h) % 1-.5)                          # 离草块边的距离
            k = [np.histogram(d[:, ax], 25, (0, .5))[0] for ax in (0, 1)]
            seam[y, n] = tuple(round(float(v[0]/v[5:].mean()), 2) for v in k)
        near = W[(np.abs((W[..., :2]-h) % 1-.5) < .06).any((1, 2))]
        over[y] = (sum(N.height(g, *q) is None for r in near for q in r), sum(N.height(g, *q) is None for r in E for q in r))
        count[y] = (len(W), len(E))
    return seam, over, count


def shape():
    out = {}
    for n in N.CHANGED:
        if '_边' in n:
            v = N.coords(bpy.data.objects[n].data).reshape(-1, 4, 3).astype(float)
            out[n] = (v-v[:, :1], v[:, 0])
    return out


def load(v):
    bpy.ops.wm.open_mainfile(filepath=str(F[v]))
    return {o.name: sig(o) for o in bpy.data.objects if o.library is None}, measure(), shape()


old, (s0, o0, c0), h0 = load('0_3_6')
new, (s1, o1, c1), h1 = load('0_3_7')
libs = list(bpy.data.libraries)
need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs), f'{len(libs)} 个链接都是相对路径，都找得到')
diff = {k for k in old.keys() & new.keys() if old[k] != new[k]}
need(diff == set(N.CHANGED), f'原有 {len(old)} 个对象里只有计划内的 {len(diff)} 个变了')
add, gone = sorted(new.keys()-old.keys()), sorted(old.keys()-new.keys())
need(len(add) == N.KINDS+1 and all(k.startswith(N.NEW) for k in add) and gone == [N.OLD], f'新增 {len(add)} 个草块源对象，去掉旧草块源对象 {gone}')
need(all(min(v) < .1 for v in s0.values()), f'反例：0.3.6 草块边 2 cm 内的草叶密度只有中间的 {s0}')
need(all(.8 < x < 1.25 for v in s1.values() for x in v), f'0.3.7 草块边 2 cm 内的草叶密度是中间的 {s1}')
need(c0 == c1, f'草叶面片数不变 {c1}')
need(all(b <= a for y in o0 for a, b in zip(o0[y], o1[y])), f'脚根落在草坪地面外的点没有变多：原来 {o0}，现在 {o1}')
rig = max(float(np.abs(h0[k][0]-h1[k][0]).max()) for k in h0)
mv = max(float(np.abs(h0[k][1][:, :2]-h1[k][1][:, :2]).max()) for k in h0)
dz = max(float(np.abs(h0[k][1][:, 2]-h1[k][1][:, 2]).max()) for k in h0)
need(rig < 1e-4 and mv < .045, f'边上的草叶只平移不变形，最多平移 {mv*100:.1f} cm，高度最多差 {dz*1000:.1f} mm')
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
