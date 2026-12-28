"""检查植被 0.2.0，只读：第一批和 0.1.0 逐个一致；第二批的种类、位置、落地、碰撞、越界重新量一遍。

    blender -b models/vegetation/Campus_Vegetation_0_2_0.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_2_0.py -- 报告.txt
手工改过或用 vegetation_edit.py 改过的文件，位置会和点位表不同，报告里会列出来，属于正常。
"""
import ast
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

T0 = time.time()
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[-1]).resolve()
_s = ast.parse((ROOT/'scripts/check_campus_vegetation_0_1_0.py').read_text(encoding='utf-8'))
_s.body = [n for n in _s.body if isinstance(n, ast.FunctionDef) and n.name in ('local', 'solid_tree', 'body', 'hits') or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'arr']
exec(compile(_s, 'check_campus_vegetation_0_1_0.py', 'exec'))
DATA = json.loads((ROOT/'scripts/vegetation_layout_0_2_0.json').read_text(encoding='utf-8'))
rep, bad = [], []


def say(*a):
    rep.append(' '.join(map(str, a)))
    print('REP', rep[-1], flush=True)


def fail(*a):
    bad.append(' '.join(map(str, a)))


sc = bpy.context.scene
base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校_0_8_4'))
site = {o.name: o for o in base.all_objects}
M = site['场地_西区_劳劳亭花园'].matrix_world.copy()
INV = M.inverted()
libs = [l for l in bpy.data.libraries]
if any(not l.filepath.startswith('//') or not Path(bpy.path.abspath(l.filepath)).exists() for l in libs):
    fail('链接有问题')
say('文件', Path(bpy.data.filepath).name, round(Path(bpy.data.filepath).stat().st_size/1e6, 1), 'MB；链接', len(libs), '个，相对路径，都找得到')

# 1 第一批没动
veg = {o.name: o for o in sc.objects if o.name.startswith('ZB_') and o.library is None}
with bpy.data.libraries.load(str(ROOT/'models/vegetation/Campus_Vegetation_0_1_0.blend'), link=True) as (a, b):
    want = [n for n in a.objects if n.startswith('ZB_')]
    b.objects = want
diff, seen = [], 0
for o in b.objects:
    if '草叶' in o.name and not o.modifiers or '只有落叶' in o.name or '睡莲_LOD0' in o.name:
        continue                                               # 被实例引用的源网格，不在场景里
    p = veg.pop(o.name, None)
    if p is None:
        diff.append((o.name, '没有了'))
        continue
    seen += 1
    same = max(abs(x-y) for r, q in zip(o.matrix_basis, p.matrix_basis) for x, y in zip(r, q)) < 1e-5 and (o.type != 'MESH' or len(o.data.vertices) == len(p.data.vertices) and len(o.data.polygons) == len(p.data.polygons)) and (o.instance_collection.name if o.instance_collection else '') == (p.instance_collection.name if p.instance_collection else '')
    if not same:
        diff.append((o.name, '变了'))
say('第一批', seen, '个对象和 0.1.0 比较，不同', len(diff), diff[:5])
for d in diff:
    fail('第一批', *d)

# 2 土面栅格，5 cm
KEY = ('种植土', '草坪', '坡地')
X0, X1, Y0, Y1, s = -138, 96, -250, 5.6, .05
X1, Y1 = 96, 118
nx, ny = round((X1-X0)/s), round((Y1-Y0)/s)
soil = np.zeros((ny, nx), bool)
vs, fs, n0 = [], [], 0
for n in DATA['sources']:
    o = site.get(n)
    if not o:
        continue
    v = local(o)
    o.data.calc_loop_triangles()
    ok = [any(k in (m.name if m else '') for k in KEY) for m in o.data.materials]
    for t in o.data.loop_triangles:
        q = list(t.vertices)
        if not ok[t.material_index] or np.cross(v[q[1]]-v[q[0]], v[q[2]]-v[q[0]])[2] < 1e-7:
            continue
        fs.append(tuple(n0+i for i in q))
        p = v[q][:, :2]
        a, c = p.min(0), p.max(0)
        i0, i1, j0, j1 = max(int((a[0]-X0)/s)-1, 0), min(int((c[0]-X0)/s)+2, nx), max(int((a[1]-Y0)/s)-1, 0), min(int((c[1]-Y0)/s)+2, ny)
        if i0 >= i1 or j0 >= j1:
            continue
        X, Y = np.meshgrid(X0+(np.arange(i0, i1)+.5)*s, Y0+(np.arange(j0, j1)+.5)*s)
        e = [p[(k+1) % 3]-p[k] for k in range(3)]
        soil[j0:j1, i0:i1] |= np.all([e[k][0]*(Y-p[k][1])-e[k][1]*(X-p[k][0]) >= -1e-6 for k in range(3)], 0)
    vs.append(v)
    n0 += len(v)
tree = BVHTree.FromPolygons(np.vstack(vs).tolist(), fs)
dist, cur = np.full(soil.shape, 99, np.uint8), soil.copy()
dist[cur] = 0
for k in range(1, 13):
    big = cur.copy()
    big[1:] |= cur[:-1]
    big[:-1] |= cur[1:]
    big[:, 1:] |= cur[:, :-1]
    big[:, :-1] |= cur[:, 1:]
    if k % 2:
        big[1:, 1:] |= cur[:-1, :-1]
        big[:-1, :-1] |= cur[1:, 1:]
        big[1:, :-1] |= cur[:-1, 1:]
        big[:-1, 1:] |= cur[1:, :-1]
    dist[big & ~cur] = k
    cur = big


def out_of(p):
    j, i = ((p[:, 1]-Y0)/s).astype(int), ((p[:, 0]-X0)/s).astype(int)
    r = np.full(len(p), 9.)
    k = (j >= 0) & (i >= 0) & (j < ny) & (i < nx)
    r[k] = np.where(dist[j[k], i[k]] == 99, 9., dist[j[k], i[k]]*s)
    return r


def gap(p):
    """点离它附近那层土面的竖向距离。"""
    q, *_ = tree.ray_cast(Vector((p[0], p[1], p[2]+.35)), Vector((0, 0, -1)), 1.)
    return None if q is None else p[2]-q.z


# 3 单株
for c in sc.collection.children:
    if c.name.startswith('植被_'):
        c.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get()


def under(x, y, z):
    ok, p, _, _, o, _ = sc.ray_cast(dg, M@Vector((x, y, z+.5)), M.to_3x3()@Vector((0, 0, -1)))
    return ((INV@p).z, o.name) if ok else (None, '')


BOX = {'全部': (-138, 96, -250, 118)}
solid = {}
for n, o in site.items():
    if o.type == 'MESH' and o.data.polygons and not o.hide_render:
        c = np.array([INV@o.matrix_world@Vector(q) for q in o.bound_box])
        solid[n] = (c.min(0), c.max(0))
LOOSE = lambda n: n in DATA['sources'] or n.startswith('场地_') and '花槽' not in n or '路缘' in n or '收边' in n
_cut = {}


def root(p, m):
    e, at = [], INV@m.translation
    if (at.xy-Vector((p['x'], p['y']))).length > .002:
        e.append('平面位置和点位表不同')
    h, on = under(at.x, at.y, at.z)
    lim = (-.002, .004) if p['plant'] == '圆盆盆栽' else (-.03, .001)
    if h is None or not lim[0] <= at.z-h <= lim[1]:
        e.append(f'根部离地面 {None if h is None else round(at.z-h, 3)}（{on}）')
    return e


n_hit = 0
by = {}
for o in veg.values():
    if o.type == 'EMPTY':
        by.setdefault(o.get('编号'), []).append(o)
moved = [l for l in sc.get('修改记录', '').splitlines()]
for p in DATA['points']:
    q = [o for o in by.get(p['id'], []) if not o['资产'].startswith('配件')]
    if len(q) != 1:
        fail(p['id'], p['plant'], '没有摆' if not q else '摆了两个')
        continue
    o = q[0]
    col = o.instance_collection
    key = {'广场树 A/B': '广场树', '月季': '月季红花', '大叶灌木': '大叶丛', '爬藤': '墙面', '圆盆盆栽': '圆盆'}.get(p['plant'], p['plant'])
    if not col.name.split('_', 2)[2].startswith(key):
        fail(p['id'], p['plant'], '种类是', col.name)
    if ('推定' in o.users_collection[0].name) != (p['grade'] == '推'):
        fail(p['id'], '推定没有分到推定集合')
    if not all(k in o for k in ('依据', '等级', '可信度', '未核实', '编号')):
        fail(p['id'], '缺属性')
    if p['plant'] == '爬藤':
        continue
    for e in root(p, o.matrix_world):
        fail(p['id'], p['plant'], e)
    if p['plant'] != '圆盆盆栽':
        big, z = '乔木' in col.name, p['zone'][0]
        for n, k in hits(col, o.matrix_world, 1.0 if z in 'DF' and big else .25 if big else .45 if z in 'DEF' else .12).items():
            n_hit += 1
            fail(p['id'], p['plant'], '碰到', n, k, '处')
say('第二批单株', len(DATA['points']), '个点；和建筑、围墙、灯、栏杆相碰', n_hit, '处')

# 4 撒点：越界和离地
foot, count, tri, over = {}, 0, 0, {}
for o in veg.values():
    if o.type != 'MESH' or not o.modifiers:
        continue
    md = o.modifiers[0]
    src = md.properties.inputs.Socket_1.value
    P, R = arr(o.data.vertices, 'co', 3), arr(o.data.attributes['rot'].data, 'vector', 3)
    count += len(P)
    lawn, hang = '草叶小块' in src.name, '垂枝' in o.name
    if lawn:
        kids = sorted(src.objects, key=lambda q: q.name)
        idx = np.empty(len(P), np.int32)
        o.data.attributes['idx'].data.foreach_get('value', idx)
        t = np.array([len(q.data.polygons) for q in kids])
        tri += int(t[idx].sum())*2
        w = np.where(idx < 16, .125, .0625)
        k = max(out_of(np.column_stack((P[:, 0]+a*w, P[:, 1]+b*w))).max() for a in (-1, 1) for b in (-1, 1))
        pick = np.random.default_rng(2).permutation(len(P))[:1500]
        g = [gap(P[i]) for i in pick]
        if any(v is None or not -.05 <= v <= .05 for v in g):
            v = [v for v in g if v is None or not -.05 <= v <= .05]
            fail(o.name, '草叶离地面不对', len(v), '处，如', v[0])
        kind = '草叶'
    else:
        q, = src.objects
        if q.name not in foot:
            v = arr(q.data.vertices, 'co', 3)
            foot[q.name] = v[v[:, 2] < .1][::3], sum(len(p.vertices)-2 for p in q.data.polygons)
        tri += len(P)*foot[q.name][1]
        S_ = arr(o.data.attributes['scl'].data, 'vector', 3)
        if hang:
            k = out_of(P).max()                                # 压顶外沿离槽里的土约 0.2 m
        else:
            k = 0.
            for a, r, c in zip(P, R, S_):
                k = max(k, float(out_of((foot[q.name][0]*c)@np.array(Euler(r).to_matrix()).T+a).max()))
                g = gap(a)
                if g is None or not -.07 <= g <= .02:
                    fail(o.name, '离地面', g, [round(float(t), 2) for t in a])
        kind = '垂枝' if hang else '花槽矮灌木' if '花槽' in o.name else '绿篱' if '绿篱' in o.name else '地被'
    over[kind] = max(over.get(kind, 0), float(k))
LIMIT = {'草叶': .15, '地被': .25, '花槽矮灌木': .25, '绿篱': .25, '垂枝': .30}
for k, v in over.items():
    if v > LIMIT[k]+1e-6:
        fail(k, '伸出土面', round(v, 2), '超过', LIMIT[k])
say('撒点', count, '个；最多伸出土面（米）', {k: round(v, 2) for k, v in over.items()}, '限值', LIMIT)

# 5 草坪地面
area = 0.
for o in veg.values():
    if o.type == 'MESH' and not o.modifiers:
        v = local(o)
        area += sum(p.area for p in o.data.polygons)
        tri += sum(len(p.vertices)-2 for p in o.data.polygons)
        g = [gap(v[i]) for i in np.random.default_rng(1).permutation(len(v))[:1500]]
        g = np.array([a for a in g if a is not None])
        if (np.abs(g-.006) > .012).mean() > .01 or out_of(v).max() > .101:
            fail(o.name, '地面没有贴住土面', round(float((np.abs(g-.006) > .012).mean()), 3), round(float(out_of(v).max()), 2))
want = sum(r['area'] for r in DATA['regions'] if r['kind'] in ('草坪', '半黄', '厚落叶'))
say('草坪地面', round(area), 'm²，分区图', round(want), 'm²')
if not want*.98 < area < want*1.2:
    fail('草坪面积对不上')
have = {o.name for o in veg.values()}
for r in DATA['regions']:
    if not any(f"_{r['no']:02d}_{r['kind']}" in n and n.split('_')[1] in r['zone'] for n in have):
        fail(r['zone'], r['no'], r['kind'], '没有铺')

# 6 自检
p = next(q for q in DATA['points'] if q['id'] == 'V130')
o = by['V130'][0]
at = INV@o.matrix_world.translation
up = lambda x, y, z: M@Matrix.Translation((x, y, z))
tests = {'悬空 10 cm': bool(root(p, up(at.x, at.y, at.z+.1))), '埋深 10 cm': bool(root(p, up(at.x, at.y, at.z-.1))), '挪了 0.5 m': bool(root(p, up(at.x+.5, at.y, at.z))), '树插进行政楼': bool(hits(o.instance_collection, up(-60, -43.5, 0), .25)),
         '草伸到跑道上': out_of(np.array([(-108., -100., 0.)]))[0] > .15, '灌木摆在路上': out_of(np.array([(-75., -7.5, 0.)]))[0] > .25, '草叶悬空': not -.05 <= (gap((at.x, at.y, at.z+.2)) or 9) <= .05}
for k, v in tests.items():
    if not v:
        fail('自检没查出：', k)
say('自检', len(tests), '个错误样例，查出', sum(map(bool, tests.values())))
for o in veg.values():
    if o.type == 'EMPTY':
        tri += sum(sum(len(p.vertices)-2 for p in q.data.polygons) for q in o.instance_collection.objects)
say('第二批对象', len(veg), '；展开后约', round(tri/1e6, 1), '百万三角面')
if moved:
    say('修改记录', len(moved), '条：', '；'.join(moved[:20]))
say('结果：', '全部通过' if not bad else f'{len(bad)} 处问题', f'（{time.time()-T0:.0f} 秒）')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep+bad)+'\n', encoding='utf-8')
for b in bad[:40]:
    print('BAD', b)
sys.exit(bool(bad))
