"""检查植被 0.1.0，只读。不用构建脚本里的函数，按成品里实际的实例和网格重新量。

    blender -b models/vegetation/Campus_Vegetation_0_1_0.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_1_0.py -- 报告.txt
"""
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

T0 = time.time()
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[-1]).resolve()
DATA = json.loads((ROOT/'scripts/vegetation_layout_0_1_0.json').read_text(encoding='utf-8'))
INDEX = {r['name'].split('_', 1)[1]: r for r in json.loads((ROOT/'models/vegetation/index.json').read_text(encoding='utf-8'))}
OWN = {'A': 'JX_南院_地面与水池', 'B': 'JX_北院_地面与水池', 'C': '场地_西区_劳劳亭花园'}
YARD = {'南院': 'A', '北院': 'B', '花园': 'C'}
BOX = {'A': (-93, -36, 21, 50), 'B': (-87, -35, 63.5, 87), 'C': (9, 92, 71, 107)}
rep, bad = [], []


def say(*a):
    rep.append(' '.join(map(str, a)))
    print('REP', rep[-1], flush=True)


def fail(*a):
    bad.append(' '.join(map(str, a)))


base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校_0_8_4'))
site = {o.name: o for o in base.all_objects}
M = site[OWN['C']].matrix_world.copy()
INV = M.inverted()
arr = lambda s, a, k: (lambda v: (s.foreach_get(a, v), v.reshape(-1, k))[1])(np.empty(len(s)*k, np.float32))


def local(o, me=None, m=None):
    T = np.array(INV@(m or o.matrix_world))
    return arr((me or o.data).vertices, 'co', 3)@T[:3, :3].T+T[:3, 3]


# 1 文件
libs = {bpy.path.abspath(l.filepath): l for l in bpy.data.libraries}
miss = [p for p in libs if not Path(p).exists()]
absl = [l.filepath for l in libs.values() if not l.filepath.startswith('//')]
if miss or absl:
    fail('链接缺文件或不是相对路径', miss, absl)
veg = [o for o in bpy.context.scene.objects if o.name.startswith('ZB_')]
say('文件', bpy.data.filepath, round(Path(bpy.data.filepath).stat().st_size/1e6, 1), 'MB；链接', len(libs), '个文件，都是相对路径、都找得到' if not (miss or absl) else '有问题')

# 2 土面：三角面、射线、到土边的距离
SOIL = ('种植土', '草坪', '坡地')
yard = {}
for z, n in OWN.items():
    o = site[n]
    v = local(o)
    o.data.calc_loop_triangles()
    ok = [any(k in (m.name if m else '') for k in SOIL) for m in o.data.materials]
    tri = [tuple(t.vertices) for t in o.data.loop_triangles if ok[t.material_index]]
    tri = [t for t in tri if np.cross(v[t[1]]-v[t[0]], v[t[2]]-v[t[0]])[2] > 1e-7]
    b = BVHTree.FromPolygons(v.tolist(), tri)
    x0, x1, y0, y1 = BOX[z]
    s = .05
    nx, ny = round((x1-x0)/s), round((y1-y0)/s)
    g = np.zeros((ny, nx), bool)
    for t in tri:                                              # 栅格化土面
        p = v[list(t)][:, :2]
        a, c = p.min(0), p.max(0)
        i0, i1 = max(int((a[0]-x0)/s-1), 0), min(int((c[0]-x0)/s+2), nx)
        j0, j1 = max(int((a[1]-y0)/s-1), 0), min(int((c[1]-y0)/s+2), ny)
        if i0 >= i1 or j0 >= j1:
            continue
        X, Y = np.meshgrid(x0+(np.arange(i0, i1)+.5)*s, y0+(np.arange(j0, j1)+.5)*s)
        e = [(p[(k+1) % 3]-p[k]) for k in range(3)]
        g[j0:j1, i0:i1] |= np.all([e[k][0]*(Y-p[k][1])-e[k][1]*(X-p[k][0]) >= -1e-6 for k in range(3)], 0)
    dist, cur = np.zeros(g.shape, np.uint8), g.copy()
    for k in range(1, 21):
        q = np.pad(cur, 1)
        big = q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
        if k % 2:                                              # 交替用八邻域，近似圆
            big |= q[:-2, :-2] | q[2:, 2:] | q[:-2, 2:] | q[2:, :-2]
        dist[big & ~cur] = k
        cur = big
    dist[~cur] = 99
    yard[z] = dict(bvh=b, dist=dist, x0=x0, y0=y0, s=s)


def ground(z, x, y):
    p, *_ = yard[z]['bvh'].ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
    return p and p.z


def out_of(z, p):
    """点到最近土面的水平距离，米，按 5 cm 格。"""
    q = yard[z]
    j, i = ((p[:, 1]-q['y0'])/q['s']).astype(int), ((p[:, 0]-q['x0'])/q['s']).astype(int)
    r = np.full(len(p), 9.)
    k = (j >= 0) & (i >= 0) & (j < q['dist'].shape[0]) & (i < q['dist'].shape[1])
    r[k] = q['dist'][j[k], i[k]]*q['s']
    return r


# 3 单株：逐点核对
solid = {}
for n, o in site.items():
    if o.type == 'MESH' and o.data.polygons and not o.hide_render:
        c = np.array([INV@o.matrix_world@Vector(q) for q in o.bound_box])
        solid[n] = (c.min(0), c.max(0))
LOOSE = lambda n: '石_' in n or '卵石' in n or '景石' in n or '踏步石' in n or n in OWN.values() or n.startswith('场地_西区_坡地') or '水面' in n
_cut = {}


def solid_tree(n):
    if n not in _cut:
        o = site[n]
        v = local(o)
        st = np.array([p.loop_start for p in o.data.polygons])
        lv = np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get('vertex_index', lv)
        a, c = np.minimum.reduceat(v[lv], st), np.maximum.reduceat(v[lv], st)
        k = np.zeros(len(st), bool)
        for x0, x1, y0, y1 in BOX.values():
            k |= (c[:, 0] > x0-5) & (a[:, 0] < x1+5) & (c[:, 1] > y0-5) & (a[:, 1] < y1+5)
        f = [tuple(p.vertices) for p, a in zip(o.data.polygons, k) if a]
        _cut[n] = BVHTree.FromPolygons(v.tolist(), f) if f else None
    return _cut[n]


def body(col, m):
    vs, fs, n = [], [], 0
    for o in col.objects:
        vs.append(local(o, m=m@o.matrix_world))
        fs += [tuple(i+n for i in p.vertices) for p in o.data.polygons]
        n += len(vs[-1])
    return np.vstack(vs), fs


def hits(col, m, low):
    v, f = body(col, m)
    z0 = (INV@m.translation).z
    f = [p for p in f if v[p[0]][2] > z0+low]
    if not f:
        return {}
    a, b = v.min(0), v.max(0)
    t, r = BVHTree.FromPolygons(v.tolist(), f), {}
    for n, (c, d) in solid.items():
        if (a <= d).all() and (b >= c).all() and not LOOSE(n) and solid_tree(n):
            k = len(t.overlap(solid_tree(n)))
            if k:
                r[n] = k
    return r


wet = local(site['CC_劳劳亭_跌水池水面'])[:, 2].max()
root_err, n_hit = [], 0


def one(p, name, m):
    """返回这一株的问题列表。"""
    e, at, z = [], INV@m.translation, p['zone'][0]
    if name != p['plant']:
        e.append(f'种类是 {name}')
    if (at.xy-Vector((p['x'], p['y']))).length > .002:
        e.append('平面位置不对')
    h = wet if p['plant'] == '睡莲' else ground(z, at.x, at.y)
    if h is None:
        e.append('根部不在土面上')
    else:
        if p['plant'] != '睡莲':
            root_err.append(at.z-h)
        if not -.031 <= at.z-h <= .001:
            e.append(f'根部离地面 {at.z-h:.3f} m')
    return e


root = {o.name: o for o in veg if o.type == 'EMPTY'}
for p in DATA['points']:
    o = root.get(f"ZB_{p['id']}_{p['plant']}")
    if not o:
        fail(p['id'], p['plant'], '没有摆')
        continue
    src = o.instance_collection
    name = src.name.removesuffix('_深秋').removesuffix('_LOD0').split('_', 2)[2]
    for e in one(p, name, o.matrix_world):
        fail(p['id'], p['plant'], e)
    if src.library is None and not all(q.data.library or '说明' in q for q in src.objects):
        fail(p['id'], '资产不是链接的')
    if not all(k in o for k in ('依据', '等级', '可信度', '未核实', '编号')):
        fail(p['id'], '缺属性')
    if ('推定' in o.users_collection[0].name) != (p['grade'] == '推'):
        fail(p['id'], '推定没有分到推定集合')
    if p['plant'] != '睡莲':
        tree = INDEX[p['plant']]['name'].startswith('乔木')
        for n, k in hits(src, o.matrix_world, .25 if tree else .12).items():
            n_hit += 1
            fail(p['id'], p['plant'], '碰到', n, k, '处')
say('单株', len(DATA['points']), '个点；根部比土面低', round(-max(root_err)*100, 1), '至', round(-min(root_err)*100, 1), 'cm；和建筑、围墙、灯柱、栏杆、平台相碰', n_hit, '株（叠石和卵石不算）')

# 4 地被、观赏草、绿篱、草叶：按实例量到土边的距离和离地高度
over, count, tris = {}, 0, 0
dg = bpy.context.evaluated_depsgraph_get()
foot, tri_n = {}, {}
for o in veg:
    if o.type != 'MESH' or not o.modifiers:
        continue
    z = YARD[o.name.split('_')[1]]
    md = o.modifiers[0]
    src = next(getattr(md.properties.inputs, k).value for k in ('Socket_1',))
    q, = src.objects
    if q.name not in foot:
        v = arr(q.data.vertices, 'co', 3)
        foot[q.name] = v[v[:, 2] < (.02 if '草叶' in q.name or '落叶' in q.name else .05 if '草' in q.name else .1)]      # 观赏草只看贴地的叶子
        tri_n[q.name] = sum(len(p.vertices)-2 for p in q.data.polygons)
    P, R, S = arr(o.data.vertices, 'co', 3), arr(o.data.attributes['rot'].data, 'vector', 3), arr(o.data.attributes['scl'].data, 'vector', 3)
    if (INV@o.matrix_world).to_translation().length > 1e-4:
        fail(o.name, '没有对齐')
    from mathutils import Euler
    count += len(P)
    tris += len(P)*tri_n[q.name]
    w = 0.
    lawn = '草叶' in q.name
    for a, r, s in zip(P, R, S):
        h = ground(z, float(a[0]), float(a[1]))
        lim = (-.012, .002) if lawn else (-.03, .045) if '落叶' in q.name else (-.031, .001)
        if h is None or not lim[0] <= a[2]-h <= lim[1]:
            if not (lawn and h is not None and abs(a[2]-h) < .03):      # 整块草叶按平面拟合，中心允许差 2 cm
                fail(o.name, '有一处离地面不对', None if h is None else round(float(a[2]-h), 3), [round(float(t), 2) for t in a])
        v = (foot[q.name][::3]*s)@np.array(Euler(r).to_matrix()).T+a
        w = max(w, float(out_of(z, v).max()))
    k = '落叶' if '只有落叶' in q.name else next((k for k in ('草坪', '绿篱', '芒草', '狼尾草', '粉黛', '条叶草') if k in o.name), '地被')
    over[k] = max(over.get(k, 0), w)
LIMIT = {'草坪': .10, '落叶': .35, '地被': .25, '绿篱': .25, '条叶草': .2, '芒草': .25, '狼尾草': .25, '粉黛': .2}      # 叶子可以搭到路缘上一点；落叶飘到路边不算错
for k, w in over.items():
    if w > LIMIT[k]:
        fail(k, '伸出土面', round(w, 2), 'm，超过', LIMIT[k])
say('撒点实例', count, '个；贴地部分最多伸出土面（米）', {k: round(v, 2) for k, v in over.items()}, '；限值', LIMIT)

# 5 草坪地面和边上的草叶
area = 0.
for o in veg:
    if o.type == 'MESH' and not o.modifiers:
        z = YARD[o.name.split('_')[1]]
        v = local(o)
        low = v[np.random.default_rng(1).permutation(len(v))[:4000]]
        if '_地面' in o.name:
            area += sum(p.area for p in o.data.polygons)
            d = np.array([p[2]-h for p in low if (h := ground(z, float(p[0]), float(p[1]))) is not None])
            if len(d) and (d.min() < .001 or d.max() > .02):
                fail(o.name, '地面没有贴住土面', round(float(d.min()), 3), round(float(d.max()), 3))
            w = out_of(z, v).max()
            if w > .101:                                       # 量的格子是 5 cm，边上会差一两格
                fail(o.name, '伸出土面', round(float(w), 2))
        else:
            f = v[[p.vertices[0] for p in o.data.polygons]]
            w = out_of(z, f).max()
            if w > .16:
                fail(o.name, '草叶伸出土面', round(float(w), 2))
        tris += sum(len(p.vertices)-2 for p in o.data.polygons)
want = sum(r['area'] for r in DATA['regions'] if '草' in r['kind'] and ('坪' in r['kind'] or '长草' in r['kind']) or r['kind'] == '稀疏')
say('草坪地面', round(area), 'm²（分区图', round(want), 'm²，另有树下厚落叶）')
if not want*.97 < area < want*1.35:
    fail('草坪面积和分区图对不上')
for r in DATA['regions']:
    if r['kind'] not in ('草坪', '落叶草坪', '长草', '长草落叶', '稀疏'):
        n = f"ZB_{next(k for k, v in YARD.items() if v == r['zone'])}_{r['no']:02d}_{r['kind']}"
        q = [o for o in veg if o.name.startswith(n)]
        if not q:
            fail(n, '没有铺')
        elif any(('推定' in o.users_collection[0].name) != (r['grade'] == '推') for o in q):
            fail(n, '推定集合分错')

# 6 自检：已知的错误必须查得出来
p = next(p for p in DATA['points'] if p['id'] == 'V005')
o = root['ZB_V005_红枫']
up = lambda x, y, z: M@Matrix.Translation((x, y, z))
at = INV@o.matrix_world.translation
tests = {'悬空 10 cm': bool(one(p, '红枫', up(at.x, at.y, at.z+.12))), '埋深 10 cm': bool(one(p, '红枫', up(at.x, at.y, at.z-.10))), '挪了 0.5 m': bool(one(p, '红枫', up(at.x+.5, at.y, at.z))), '种错': bool(one(p, '紫薇', o.matrix_world)),
         '摆到水里': bool(one(dict(p, x=-58., y=42.), '红枫', up(-58., 42., .9))), '树插进教学楼': bool(hits(o.instance_collection, up(-60, 52.5, .95), .25)), '地被伸到路上 0.5 m': out_of('A', np.array([(-60., 34.)]))[0] > .25, '草叶在池水里': out_of('A', np.array([(-58., 42.)]))[0] > .16}
root_err.clear()
for k, v in tests.items():
    if not v:
        fail('自检没查出：', k)
say('自检', len(tests), '个错误样例，查出', sum(map(bool, tests.values())))
for o in root.values():
    tris += sum(sum(len(p.vertices)-2 for p in q.data.polygons) for q in o.instance_collection.objects)
say('植被对象', len(veg), '；展开后约', round(tris/1e6, 1), '百万三角面；推定集合里', sum('推定' in o.users_collection[0].name for o in veg), '个对象')
say('结果：', '全部通过' if not bad else f'{len(bad)} 处问题', f'（{time.time()-T0:.0f} 秒）')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep+bad)+'\n', encoding='utf-8')
for b in bad[:40]:
    print('BAD', b)
sys.exit(bool(bad))
