"""教学楼 0.2.0 的检查，只对单体。前六项沿用 audit_teaching_0_1_2.py，断言不变；另加 room 和 diff。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_0.py -- 任务
  mesh walk rail doors faces spec   walk 查楼板时不算样板间的家具，家具之间的通行由 room 查；faces 对样板间的对象不算共用顶点的邻面
  room   样板间：座位数和分组、过道净宽、从前门走到每条过道和后门、净高、白板合上、构件不悬空、互不穿插、班牌
  diff   与 0.1.2 逐个对象比，只有样板间、它的窗和班牌的字有变化
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
if job not in ('diff', 'room'):
    f = ROOT/'scripts/audit_teaching_0_1_2.py'
    t = f.read_text(encoding='utf-8')
    for a, b in (("ROOT/'previews/Teaching_0_1_2'\\\")", "ROOT/'previews/Teaching_0_2_0'\\\")"),
                 ("import teaching_0_1_2 as Z ", "import teaching_0_1_2 as Z\nZ.PREV = ROOT/'previews/Teaching_0_2_0'\n#"),
                 ("    exec(compile(t, str(f), 'exec'))", "    exec(compile(FIX(t), str(f), 'exec'))")):
        assert t.count(a) == 1, (a, t.count(a))
        t = t.replace(a, b)

    def FIX(u):
        """0.1.1 的脚本再去执行 0.1.0 的，家具名单要改在最里层。"""
        a = "exec(compile(t, str(f), 'exec'))"
        assert u.count(a) == 1
        return u.replace(a, "t = LEVEL(t)\n"+a)

    def LEVEL(u):
        a = "tree, own = tree_of(lambda o: not leafy(o.name) and ('门框' not in o.name or '门槛' in o.name))"
        assert u.count(a) == 1
        u = u.replace(a, "tree, own = tree_of(lambda o: not leafy(o.name) and ('门框' not in o.name or '门槛' in o.name) and ('_高三4班_' not in o.name or '水磨石地面' in o.name))")
        # 重合面：0.6 mm 内找同向的面，班牌的字和 STREAM 陈设里有更小的三角面，会找到自己的邻面。样板间的对象里，共用顶点的面不算
        b = "if j != i and nor[j]@nor[i] > .9995"
        assert u.count(b) == 1
        c = "    t = sum(v[0] for v in out.values())"
        assert u.count(c) == 1
        # STREAM 资产自身的近重合面（孔纹、屏幕、键盘的薄层）原样带入，单独计数，不算本版的问题；跨对象的和新做的仍要为零
        u = u.replace(c, '''    lib = {k for k in out if k[0] == k[1] and '_高三4班_' in k[0] and bpy.data.objects[k[0]].data.name.startswith(('ME_中华中学', 'ME_讲台_', 'ME_白板_', 'ME_教学楼_白板_'))}
    kinds = Counter()
    for k in lib:
        kinds[bpy.data.objects[k[0]].data.name] = max(kinds[bpy.data.objects[k[0]].data.name], out.pop(k)[0])
    print('  沿用资产自身的薄层', dict(kinds), flush=True)
'''+c)
        return u.replace(b, "if j != i and not (('_高三4班_' in own[i] or '班牌文字' in own[i]) and set(P[i]) & set(P[j])) and nor[j]@nor[i] > .9995")
    exec(compile(t, str(f), 'exec'), dict(globals()))
    raise SystemExit(0)

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_0 as W

R, F, PRE = W.R, W.F, W.PRE
Z0 = W.Z0
fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    fails.extend([] if ok else [t])


def done(**k):
    W.PREV.mkdir(parents=True, exist_ok=True)
    (W.PREV/f'audit_{job}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


if job == 'diff':
    def sig(o):                                               # 顺序无关的几何签名，与构建脚本用的比较方法不同
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons)
    prop = lambda o: {k: str(o[k]) for k in ('依据', '可信度', '未核实', '版本', '类别', '开度') if k in o.keys()}
    grab = lambda pick: {o.name: (hash(str((sig(o), [c.name for c in o.users_collection]))), prop(o)) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
    new = grab(lambda n: True)
    marked = {o.name for o in bpy.data.objects if W.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(W.BASE))
    old = grab(lambda n: True)
    ch, add, gone = sorted(k for k in old if k in new and old[k][0] != new[k][0]), sorted(new.keys()-old.keys()), sorted(old.keys()-new.keys())
    need(ch == [W.WINDOWS], f'几何有变化的只有同层的窗对象 {ch}')
    need(all(n.startswith(PRE) or n == W.SIGN+'文字' for n in add), f'新增 {len(add)} 个都属于样板间')
    need(not gone, f'没有移除 {gone[:4]}')
    note = sorted(k for k in old if k in new and k not in ch and old[k][1] != new[k][1])
    need(note == [W.SIGN], f'只改了说明文字的对象 {note}')
    need(marked == set(ch+add), f'变化和新增的对象都写了复核属性 {sorted(marked ^ set(ch+add))[:4]}')
    here = {m.name for m in bpy.data.materials}
    extra = mats-here
    need(set(W.NEWMATS) <= extra and all(m.startswith('ST_') for m in extra-set(W.NEWMATS)), f'新材质 {len(extra)} 种：{len(W.NEWMATS)} 种新做，其余从 STREAM 带入')
    print('未变', len(old)-len(ch), '个对象')
    done(变化=ch, 新增=add, 移除=gone, 只改说明=note, 未变=len(old)-len(ch), 新材质=sorted(extra))

# ---------------------------------------------------------------- room
I = W.WORLD.inverted()
near = lambda o: all(a < b for a, b in ((-82.5, hi(o, 0)), (lo(o, 0), -70.), (7., hi(o, 1)), (lo(o, 1), 19.5), (Z0-.3, hi(o, 2)), (lo(o, 2), Z0+4.)))
BB = {}


def box(o):
    if o.name not in BB:
        c = np.array([I@o.matrix_world@Vector(q) for q in o.bound_box])
        BB[o.name] = c.min(0), c.max(0)
    return BB[o.name]


lo, hi = (lambda o, i: box(o)[0][i]), (lambda o, i: box(o)[1][i])


def world(o):
    A = I@o.matrix_world
    return [A@v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]


obs = [o for o in bpy.data.objects if o.type == 'MESH' and near(o)]
mine = [o for o in obs if o.name.startswith(PRE)]
desks, chairs = ([o for o in mine if f'_{k}_' in o.name] for k in ('课桌', '课椅'))
need(len(desks) == len(chairs) == 48, f'课桌 {len(desks)} 张，课椅 {len(chairs)} 把')

# 从成品的桌面位置重新分组，不读构建数据
at = np.array([[(lo(o, i)+hi(o, i))/2 for i in (0, 1)] for o in desks])
wide = np.array([[lo(o, 1), hi(o, 1)] for o in desks+chairs])


def lines(v):
    """相差 3 cm 以内算同一行（列），返回每行的张数。"""
    v = np.sort(v)
    return [len(q) for q in np.split(v, np.flatnonzero(np.diff(v) > .03)+1)]


need(lines(at[:, 1]) == [6]*8 and lines(at[:, 0]) == [8]*6, f'8 列 6 行，两列并成一组，共 4 组')
edge = sorted(wide.tolist())
merged = [edge[0][:]]
for a, b in edge[1:]:
    if a <= merged[-1][1]+.05:
        merged[-1][1] = max(b, merged[-1][1])
    else:
        merged.append([a, b])
gaps = [round(b[0]-a[1], 3) for a, b in zip(merged, merged[1:])]
need(len(merged) == 4 and len(gaps) == 3 and min(gaps) >= .90, f'四组之间三条过道净宽 {gaps} m，都不小于 0.90 m')

# 全部实物合成一棵树，门扇按关着算；走路时人是 0.5 m 宽、1.8 m 高的方块，门打开
V, P, own = [], [], []
for o in obs:
    v, p = world(o)
    k = len(V)
    V += v
    P += [[k+i for i in f] for f in p]
    own += [o.name]*len(p)
tree = BVHTree.FromPolygons(V, P)


def floor(x, y, z=1.0):
    p = tree.ray_cast(Vector((x, y, Z0+z)), Vector((0, 0, -1)), 2.)
    return (p[0].z-Z0, own[p[2]]) if p[0] else (None, None)


BODY = .25
grid = .05
xs, ys = np.arange(-80.45, -71.95, grid), np.arange(9.0, 17.7, grid)
skip = ('门扇', '水磨石地面', '楼板与地面')


def blocked(x, y):
    """人站在 (x, y) 时，2.0 m 高以下有没有东西。讲台可以踩上去。"""
    base = floor(x, y, 2.0)
    z0 = Z0+(.17 if base[1] == PRE+'讲台' else .02)
    for dx in np.linspace(-BODY, BODY, 6):
        for dy in np.linspace(-BODY, BODY, 6):
            p = tree.ray_cast(Vector((x+dx, y+dy, Z0+1.95)), Vector((0, 0, -1)), Z0+1.95-z0)
            if p[0] and not any(s in own[p[2]] for s in skip) and own[p[2]] != PRE+'讲台' and p[0].z > z0+.01:
                return True
    return False


FREE = np.array([[not blocked(x, y) for y in ys] for x in xs])
seen = np.zeros_like(FREE)
cell = lambda x, y: (int(round((x-xs[0])/grid)), int(round((y-ys[0])/grid)))
start = cell(-73.03, 10.12)
need(FREE[start], '前门里能站人')
stack = [start]
seen[start] = True
while stack:
    i, j = stack.pop()
    for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
        if 0 <= a < len(xs) and 0 <= b < len(ys) and FREE[a, b] and not seen[a, b]:
            seen[a, b] = True
            stack.append((a, b))
mid = [(a[1]+b[0])/2 for a, b in zip(merged, merged[1:])]
for n, y in enumerate(reversed(mid), 1):
    j = cell(0, y)[1]
    line = [seen[i, j] for i, x in enumerate(xs) if at[:, 0].min()-.6 < x < at[:, 0].max()+.2]
    need(all(line), f'从前门能走进第 {n} 条过道，并从第一排一直走到最后一排')
need(seen[cell(-79.70, 16.80)], '能走到后门')
need(seen[cell(-72.45, 12.3)] and seen[cell(-72.45, 15.3)], '讲桌两侧都能走上讲台')

# 净高每 0.1 m 查一点，只查人站得到的地方：离前后墙不到半个身位的点会碰到贴墙的薄构件
low, box_low = [], 9.
for x in xs[(xs > R.XR+BODY) & (xs < R.XF-BODY+.1)][::2]:
    for y in ys[::2]:
        if seen[cell(x, y)]:
            p = tree.ray_cast(Vector((x, y, Z0+.3)), Vector((0, 0, 1)), 4.)
            if p[0] and p[0].z-Z0 < 2.4 and '_门' not in own[p[2]]:
                if '小音箱' in own[p[2]]:
                    box_low = min(box_low, p[0].z-Z0)
                else:
                    low.append((round(float(x), 2), round(float(y), 2), round(p[0].z-Z0, 2), own[p[2]]))
need(not low, f'除门洞和小音箱外，能走到的地方净高都在 2.40 m 以上 {low[:4]}')
need(box_low > 2.10, f'小音箱下面的净高最低 {box_low:.2f} m，不小于 2.10 m')

# 悬空：每个构件要碰到别的东西（0.012 m 内）；穿插：桌椅、讲桌、白板等成品之间不相交
trees = {o.name: BVHTree.FromPolygons(*world(o)) for o in obs}
pts = {o.name: world(o)[0] for o in mine}
loose = []
for o in mine:
    if o.parent or '交互屏' in o.name:
        continue
    q = pts[o.name]
    q = q[::max(1, len(q)//400)]
    others = [t for n, t in trees.items() if n != o.name and not (o.name in n) and all(box(bpy.data.objects[n])[0][i] < box(o)[1][i]+.02 and box(bpy.data.objects[n])[1][i] > box(o)[0][i]-.02 for i in range(3))]
    hit = any(t.find_nearest(p, .012)[0] is not None for t in others for p in q) or any(trees[o.name].overlap(t) for t in others)
    if not hit:
        loose.append(o.name)
need(not loose, f'{len(mine)} 个构件都有依托，没有悬空 {loose[:6]}')

movable = [o for o in mine if not any(k in o.name for k in ('墙裙', '水磨石', '格栅吊顶'))]
hard = [n for n in trees if any(k in n for k in ('墙体与柱', '墙裙与墙面', '推拉窗', '窗与百叶', '门框', '讲台', '门扇'))]
cross = set()
LIMIT = .004                                              # 贴墙的面有接触是正常的，插入超过 4 mm 才算


def islands(n, memo={}):
    """拆成互不相连的闭合小块，每块单独一棵树。墙和格栅是许多相邻的方块，整体数射线会数错。"""
    if n not in memo:
        v, p = world(bpy.data.objects[n])
        up = list(range(len(v)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        for f in p:
            for q in f[1:]:
                up[root(q)] = root(f[0])
        g = defaultdict(list)
        for f in p:
            g[root(f[0])].append(f)
        memo[n] = []
        for fs in g.values():
            ids = sorted({i for f in fs for i in f})
            new = {k: i for i, k in enumerate(ids)}
            c = [v[i] for i in ids]
            a = np.array(c)
            memo[n].append((a.min(0), a.max(0), BVHTree.FromPolygons(c, [[new[i] for i in f] for f in fs])))
    return memo[n]


def depth(a, b):
    """a 的顶点和面中心插进 b 的某一块里最深多少。"""
    v, p = world(bpy.data.objects[a])
    pts = v+[sum((v[i] for i in f), Vector())/len(f) for f in p]
    deep = 0.
    arr = np.array(pts)
    for l, h, t in islands(b):
        for i in np.flatnonzero(((arr > l+LIMIT) & (arr < h-LIMIT)).all(1)):
            q = pts[i]
            d = t.find_nearest(q)[3]
            if d <= max(deep, LIMIT):
                continue
            odd = 0
            for r in (Vector((.0123, .0071, 1)), Vector((1, .0117, .0083)), Vector((.0091, 1, .0129))):
                r.normalize()
                n, s = 0, q.copy()
                while n < 200:
                    hit = t.ray_cast(s, r)
                    if hit[0] is None:
                        break
                    n += 1
                    s = hit[0]+r*1e-5
                odd += n % 2
            if odd == 3:
                deep = d
    return deep


touch = 0
for i, a in enumerate(movable):
    for n in {b.name for b in movable[i+1:]} | set(hard):
        b = bpy.data.objects[n]
        if n == a.name or a.parent == b or b.parent == a or a.parent and a.parent == b.parent:
            continue
        if any(box(a)[0][k] > box(b)[1][k]-.002 or box(a)[1][k] < box(b)[0][k]+.002 for k in range(3)):
            continue
        if trees[a.name].overlap(trees[n]):
            touch += 1
            h = max(depth(a.name, n), depth(n, a.name))
            if h > LIMIT:
                cross.add((a.name[len(PRE):], n.replace(PRE, ''), round(h, 4)))
need(not cross, f'构件之间、构件与墙窗门讲台之间不穿插（{touch} 处接触，插入都不超过 4 mm）{sorted(cross)[:8]}（共 {len(cross)}）')

leaf, screen = bpy.data.objects[PRE+'白板_横移书写板'], bpy.data.objects[PRE+'白板_交互屏']
need(lo(leaf, 1) <= lo(screen, 1)+.03 and hi(leaf, 1) >= hi(screen, 1)-.03 and hi(leaf, 0) <= lo(screen, 0)+.001, '书写板合上，整块屏幕被遮住')
mats = {m.name for o in mine for m in o.data.materials if '白板' in o.name}
need(W.CHAMPAGNE not in mats and W.SILVER in mats, '白板边框是银灰色')
letters, plate = bpy.data.objects[W.SIGN+'文字'], bpy.data.objects[W.SIGN]
need({m.name for m in letters.data.materials} == {W.GOLD, W.SAGE} and (np.array(box(letters)[0])[1:] > np.array(box(plate)[0])[1:]).all() and (np.array(box(letters)[1])[1:] < np.array(box(plate)[1])[1:]).all(), '班牌的字是两种颜色，都在牌面以内')
done(过道=gaps, 对象=len(mine), 穿插=sorted(cross), 悬空=loose, 三角面=sum(len(f.vertices)-2 for o in mine for f in o.data.polygons))
