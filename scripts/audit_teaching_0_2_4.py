"""教学楼 0.2.4 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_4.py -- 任务
  mesh walk rail doors faces spec board steps sight floor wet room1 room2 copies heads   沿用 audit_teaching_0_2_3.py，断言不变，只改输出目录
  yard   院子：水面各自连成一片，平台、小路、池底的标高，水渠各处宽度，石板与水面的间隙，人能不能从外廊走到各处
  props  院子：小品落地、不悬空、不掉进水里，互相不穿插，不碰斜柱、电梯、楼梯口矮墙等原有构件；院子对象之间没有同向重合面
  diff   与 0.2.3 逐个对象比：原有对象一个不变，只新增院子的 18 个对象
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_2_4'
if job not in ('yard', 'props', 'diff'):
    f = ROOT/'scripts/audit_teaching_0_2_3.py'
    t = f.read_text(encoding='utf-8')
    for a, b in (("HERE = 'previews/Teaching_0_2_3'", f"HERE = '{HERE}'"), ('import teaching_0_2_3 as A\n', f"import teaching_0_2_3 as A\nA.PREV = ROOT/'{HERE}'\n")):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

from collections import defaultdict

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_4 as A
import teaching_yard_0_2_4 as G

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
I = A.W.WORLD.inverted()
fails = []
# 数字写在这里，不读构建数据
NEW = {f'JX_{n}_{t}' for n in ('南院', '北院') for t in ('地面与水池', '水面', '跨水石板', '平台栏杆', '石面坐凳', '灯柱与草坪灯', '长椅', '景石')} | {'JX_南院_踏步石', 'JX_北院_指示牌'}
PAVE, SOIL, RIM, WATER, BED, DECK = 1.00, .95, .88, .73, .33, 1.15
CHANNEL = {'南院': [(-78.6, 44.3), (-76.5, 44.6), (-73.6, 41.3), (-72.4, 39.7), (-70.8, 39.2), (-69.3, 39.6), (-68.4, 40.8), (-67.7, 42.3), (-66.9, 44.0), (-65.6, 45.1)],
           '北院': [(-76.2, 73.2), (-73.4, 72.1), (-70.0, 71.4), (-67.0, 71.5), (-65.0, 72.0)]}
BOX = {'南院': (-93.0, -21.8, 19.7, 49.5), '北院': (-86.0, -21.8, 63.6, 86.6)}


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    A.PREV.mkdir(parents=True, exist_ok=True)
    (A.PREV/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def parts(o):
    """按连通块拆开，返回每块的点（楼的坐标）和面。"""
    b = bmesh.new()
    b.from_mesh(o.data)
    b.transform(I@o.matrix_world)
    left, out = set(b.verts), []
    while left:
        todo, got = [left.pop()], []
        while todo:
            v = todo.pop()
            got.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    todo.append(w)
        k = {v: i for i, v in enumerate(got)}
        out.append(([v.co.copy() for v in got], [[k[v] for v in f.verts] for f in {f for v in got for f in v.link_faces}]))
    b.free()
    return out


def tree_of(objs):
    V, F, own = [], [], []
    for o in objs:
        k, T = len(V), I@o.matrix_world
        V += [T@v.co for v in o.data.vertices]
        for p in o.data.polygons:
            F.append([k+i for i in p.vertices])
            own.append(o.name)
    return BVHTree.FromPolygons(V, F), own, V, F


def around(o, r=1.):
    c = [I@o.matrix_world@Vector(q) for q in o.bound_box]
    lo, hi = [[f(q[i] for q in c) for i in range(3)] for f in (min, max)]
    return any(lo[0] < b[1]+r and hi[0] > b[0]-r and lo[1] < b[3]+r and hi[1] > b[2]-r for b in BOX.values()) and lo[2] < 5.2


DOWN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))
if job == 'yard':
    names = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    need(NEW <= names, f'院子 {len(NEW)} 个对象都在 {sorted(NEW-names)}')
    for n in BOX:
        w = parts(bpy.data.objects[f'JX_{n}_水面'])
        z = [q.z for v, _ in w for q in v]
        need(len(w) == 1 and abs(max(z)-WATER) < 1e-4, f'{n}水面连成一片，标高 {max(z)+25.6:.2f}（{len(w)} 片）')
        ring = G.smooth(G.POOL[n])
        g, own, V, F = tree_of([bpy.data.objects[f'JX_{n}_地面与水池']])
        # 宽度直接从模型量：在水面高度往两侧打到池壁，再加两侧池边
        wide = []
        for x, y in CHANNEL[n]:
            best = 9.
            for k in range(90):
                u = Vector((np.cos(np.pi*k/90), np.sin(np.pi*k/90), 0))
                h = [g.ray_cast(Vector((x, y, WATER-.05)), s*u, 6.) for s in (1, -1)]
                if all(q[0] is not None for q in h):
                    best = min(best, h[0][3]+h[1][3])
            wide.append(round(best+.24, 2))
        need(min(wide) > 1.05 and max(wide) < 1.60, f'{n}水渠 {len(wide)} 处池边外沿到外沿 {min(wide)} 至 {max(wide)} m（照片量得 1.2 至 1.5 m）')
        kinds = defaultdict(int)
        x0, x1, y0, y1 = BOX[n]
        odd = []
        for x in np.arange(x0+.07, x1, .25):
            for y in np.arange(y0+.07, y1, .25):
                if not G.inside((x, y), G.SITE[n]):
                    continue
                q = g.ray_cast(Vector((x, y, 3)), DOWN)[0]
                k = next((k for k, v in dict(铺装=PAVE, 土面=SOIL, 池边=RIM, 池底=BED, 平台=DECK).items() if q is not None and abs(q.z-v) < 1e-4), None)
                kinds[k] += 1
                if k is None:
                    odd.append((round(x, 2), round(y, 2), q and round(q.z, 3)))
        need(not odd, f'{n}没有漏洞，标高只有五种 {dict(kinds)} {odd[:4]}')
        s = parts(bpy.data.objects[f'JX_{n}_跨水石板'])
        lo, hi = min(q.z for v, _ in s for q in v), max(q.z for v, _ in s for q in v)
        need(abs(hi-PAVE) < 1e-4 and lo-WATER > .15 and len(s) == {'南院': 1, '北院': 2}[n], f'{n}跨水石板 {len(s)} 块，面与小路平，底面高出水面 {lo-WATER:.2f} m')
        kinds.clear()
    # 走得通：单步不超过 0.20 m（平台比土面高 0.20，比铺装高 0.15），头顶 2.0 m，水面不算能站的地方
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('JX_') or o.name.startswith('场地_')) and not A.Z.H.PATTERN.match(o.name) and around(o)]
    t, own, V, F = tree_of(objs)
    reach = {}
    for n, (x0, x1, y0, y1) in BOX.items():
        S = .25
        X, Y = np.arange(x0+.1, x1+1.5, S), np.arange(y0-1.2, y1+1.3, S)
        H = np.full((len(X), len(Y)), np.nan)
        for i, x in enumerate(X):
            for j, y in enumerate(Y):
                p, _, k, _ = t.ray_cast(Vector((x, y, 2.6)), DOWN)
                if p is None or own[k].endswith('水面') or p.z < .60:
                    continue
                q = t.ray_cast(p+Vector((0, 0, .25)), UP, 1.75)[0]
                if q is None and all(t.ray_cast(p+Vector((0, 0, z)), d, .22)[0] is None for z in (.35, 1.2) for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)))):
                    H[i, j] = p.z
        at = lambda x, y: (int(round((x-X[0])/S)), int(round((y-Y[0])/S)))
        start = {'南院': (-50.0, 33.0), '北院': (-55.0, 81.5)}[n]
        seen, todo = {at(*start)}, [at(*start)]
        assert not np.isnan(H[at(*start)])
        while todo:
            i, j = todo.pop()
            for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if 0 <= a < len(X) and 0 <= b < len(Y) and (a, b) not in seen and not np.isnan(H[a, b]) and abs(H[a, b]-H[i, j]) < .21:
                    seen.add((a, b))
                    todo.append((a, b))
        goal = {'南院': dict(中楼外廊=(-60.0, 50.2), 南楼外廊=(-60.0, 19.2), 小路石板=(-75.7, 44.6), 小路北端=(-75.7, 48.7), 平台=(-50.5, 42.5), 西口=(-88.0, 33.0), 长廊边=(-23.0, 45.0), 小岛=(-70.5, 42.5)),
                '北院': dict(中楼外廊=(-60.0, 63.0), 北楼外廊=(-60.0, 87.3), 环形小路=(-80.0, 68.8), 环形小路跨水=(-76.5, 73.1), 小路跨水=(-68.65, 71.3), 远处平台=(-60.0, 77.6), 近处平台=(-44.3, 71.5), 长廊边=(-23.5, 82.0))}[n]
        near = lambda p: any((at(*p)[0]+a, at(*p)[1]+b) in seen for a in (-1, 0, 1) for b in (-1, 0, 1))
        miss = [k for k, p in goal.items() if not near(p)]
        reach[n] = round(len(seen)*S*S, 1)
        need(not miss, f'{n}从主铺装走得到 {len(goal)} 处：{"、".join(goal)}；能走到的范围 {reach[n]} m² {miss}')
    done(可达面积=reach)

if job == 'props':
    objs = [bpy.data.objects[n] for n in sorted(NEW)]
    ground, gown, _, _ = tree_of([o for o in objs if o.name.endswith(('地面与水池', '跨水石板'))])
    wet = {n: tree_of([bpy.data.objects[f'JX_{n}_水面']])[0] for n in BOX}
    blocks = []
    for o in objs:
        if not o.name.endswith(('地面与水池', '水面', '跨水石板')):
            blocks += [(o.name, v, f) for v, f in parts(o)]
    trees = [BVHTree.FromPolygons(v, f, epsilon=1e-4) for _, v, f in blocks]
    hang, dip = [], []
    link = defaultdict(set)
    box = [([min(q[i] for q in v)-.002 for i in range(3)], [max(q[i] for q in v)+.002 for i in range(3)]) for _, v, _ in blocks]
    meet = lambda a, b: all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))
    for a in range(len(blocks)):
        for b in range(a+1, len(blocks)):
            if blocks[a][0] == blocks[b][0] and meet(box[a], box[b]):
                link[a].add(b)
                link[b].add(a)
    feet = set()
    for i, (n, v, _) in enumerate(blocks):
        low = min(q.z for q in v)
        foot = [q for q in v if q.z < low+.02]
        c = sum(foot, Vector())/len(foot)
        p = ground.ray_cast(c+Vector((0, 0, .3)), DOWN)[0]
        if p is not None and -.12 < low-p.z < .004:
            feet.add(i)
        if n[3:5] in wet and any(wet[n[3:5]].ray_cast(Vector((q.x, q.y, 3)), DOWN)[0] is not None for q in foot) and low < WATER+.1:
            dip.append((n, tuple(round(e, 2) for e in c)))
    got, todo = set(feet), list(feet)
    while todo:
        for b in link[todo.pop()]:
            if b not in got:
                got.add(b)
                todo.append(b)
    hang = [(blocks[i][0], [round(e, 2) for e in box[i][0]]) for i in range(len(blocks)) if i not in got]
    need(not hang, f'{len(blocks)} 个构件都落地或连在落地的构件上 {hang[:4]}')
    need(not dip, f'没有小品掉进水里 {dip[:4]}')
    cross = []
    for a in range(len(blocks)):
        for b in range(a+1, len(blocks)):
            if blocks[a][0] != blocks[b][0] and meet(box[a], box[b]) and trees[a].overlap(trees[b]):
                cross.append((blocks[a][0], blocks[b][0], [round(e, 2) for e in box[a][0]]))
    need(not cross, f'不同小品互不穿插 {cross[:4]}')
    old = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('JX_') and o.name not in NEW and not A.Z.H.PATTERN.match(o.name) and around(o, .2)]
    was, own, _, _ = tree_of(old)
    hit = []
    for (n, v, f), t in zip(blocks, trees):
        hit += [(n, own[j]) for _, j in t.overlap(was)]
    need(not hit, f'小品不碰附近 {len(old)} 个原有构件 {sorted(set(hit))[:4]}')
    # 斜柱、立柱脚不能落在水里
    foot = []
    for n in BOX:
        g = tree_of([bpy.data.objects[f'JX_{n}_水面']])[0]
        foot += [own[j] for _, j in g.overlap(was)]
    need(not foot, f'水面不碰原有构件 {sorted(set(foot))[:4]}')
    # 同向重合面
    t, own, V, F = tree_of(objs)
    nor = [(V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).normalized() for f in F]
    twin = []
    for i, f in enumerate(F):
        c = sum((V[k] for k in f), Vector())/len(f)
        for p, m, j, d in t.find_nearest_range(c, .0006):
            if j != i and nor[j].dot(nor[i]) > .9995 and abs((p-c).dot(nor[i])) < .0005 and not set(f) & set(F[j]):
                twin.append((own[i], own[j], [round(e, 2) for e in c]))
    need(not twin, f'院子 {len(F)} 个面没有同向重合 {twin[:4]}（{len(twin)}）')
    done(构件=len(blocks), 面=len(F))

if job == 'diff':
    def sig(o):
        m, w = o.data, o.matrix_world
        a, b, c = np.empty(len(m.vertices)*3, 'f'), np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.vertices.foreach_get('co', a)
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        uv = np.empty(len(m.loops)*2, 'f')
        m.uv_layers[0].data.foreach_get('uv', uv)
        return hash((a.tobytes(), b.tobytes(), c.tobytes(), uv.tobytes(), str([[round(q, 5) for q in r] for r in w]), str([s.name for s in m.materials]), str(sorted((k, str(v)) for k, v in o.items())), str([c.name for c in o.users_collection])))
    grab = lambda: {o.name: sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    new = grab()
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    short = [o.name for o in bpy.data.objects if o.name in NEW and any(not o.get(k) for k in ('依据', '可信度', '未核实', '版本'))]
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    old = grab()
    had = {m.name for m in bpy.data.materials}
    ch = sorted(k for k in old if new.get(k) != old[k])
    need(not ch, f'原有 {len(old)} 个对象的网格、位置、材质和属性都没有变 {ch[:4]}')
    need(new.keys()-old.keys() == NEW, f'新增 {len(new.keys()-old.keys())} 个，都是院子的 {sorted((new.keys()-old.keys()) ^ NEW)[:4]}')
    need(marked == NEW and not short, f'新增对象都写了复核属性和依据、可信度、未核实 {sorted(marked ^ NEW)[:4]} {short[:4]}')
    need(len(mats-had) == 16 and all(m.startswith('JX_') for m in mats-had), f'新材质 {len(mats-had)} 种：{"、".join(sorted(mats-had))}')
    done(未变=len(old)-len(ch), 新增=len(new)-len(old), 新材质=sorted(mats-had))
raise SystemExit('没有这个任务 '+job)
