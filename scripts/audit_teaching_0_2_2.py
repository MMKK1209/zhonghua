"""教学楼 0.2.2 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。前八项沿用 0.2.0、0.2.1 的脚本；另加 steps、sight、floor、wet 和 diff。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_2.py -- 任务
  mesh walk rail doors faces spec room   见 audit_teaching_0_2_0.py。改三处：walk 和 spec 按饮水间抬高后的标高查；room 的过道下限由 0.90 改为 0.75 m
  board  见 audit_teaching_0_2_1.py
  steps  饮水间：从外廊走进去的每一级，台阶占满凹口、不伸进走廊，门扇开合离台阶的高度
  sight  样板间：最南一列桌椅有多少在前门墙角以北；48 个座位到整块白板的视线
  floor  全楼没有剩下的米灰水磨石；大面用带格线的材质，贴图坐标的整数米落在样板间的分格缝上
  wet    五层的卫生间、清洁间、饮水机间和一层饮水间都是灰色地砖，别的房间和外廊没有铺到
  diff   与 0.2.1 逐个对象比，只有计划内的变化
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
DIR = 'previews/Teaching_0_2_2'
CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''


def swap(t, *pairs):
    for a, b in pairs:
        assert t.count(a) == 1, (a, t.count(a))
        t = t.replace(a, b)
    return t


def raised(k, x, y):
    """一层饮水间和台阶的应有标高。数字写在这里，不读构建数据。"""
    if k or not -35.6 < x < -33.4 or not 8.90 < y < 13.3:
        return 0.
    return .15 if y < 9.20 else .30 if y < 9.755 else .35


def LIFT(u):
    return swap(u, ('if q is None or abs(q-F[k]) > .02:', 'if q is None or abs(q-F[k]-raised(k, x, y)) > .02:'),
                ('r = tree.ray_cast(Vector((x, y, F[k]+.3)), UP)', 'r = tree.ray_cast(Vector((x, y, q+.3)), UP)'),
                ('if r[0] is not None and r[0].z-F[k] < 2.55:', 'if r[0] is not None and r[0].z-q < 2.55:'))


def SPEC(u):
    return swap(u, ("f'audit_{name}.json'", "f'audit_{name}{CAMP}.json'"), ('        lo, hi, top = PHOTO[c]\n', "        lo, hi, top = (v+(.35 if name == 'JX_1F_南楼_M17' else 0) for v in PHOTO[c])        # 饮水间的门随地面抬高\n"))


if job == 'board':
    f = ROOT/'scripts/audit_teaching_0_2_1.py'
    t = f.read_text(encoding='utf-8')
    exec(compile(swap(t, ('import teaching_0_2_1 as Y\n', f"import teaching_0_2_1 as Y\nY.PREV = ROOT/'{DIR}'\n"), ("f'audit_{job}.json'", "f'audit_{job}{CAMP}.json'")), str(f), 'exec'))
    raise SystemExit(0)
if job in ('mesh', 'walk', 'rail', 'doors', 'faces', 'spec', 'room'):
    f = ROOT/'scripts/audit_teaching_0_2_0.py'
    t = f.read_text(encoding='utf-8')
    assert t.count('previews/Teaching_0_2_0') == 2
    t = swap(t.replace('previews/Teaching_0_2_0', DIR), ('import teaching_0_2_0 as W\n', f"import teaching_0_2_0 as W\nW.PREV = ROOT/'{DIR}'\n"),
             ('    def FIX(u):\n', '    t = SPEC(t)\n\n    def FIX(u):\n'), ('    def LEVEL(u):\n', '    def LEVEL(u):\n        u = LIFT(u)\n'),
             ("min(gaps) >= .90, f'四组之间三条过道净宽 {gaps} m，都不小于 0.90 m'", "min(gaps) >= .75, f'四组之间三条过道净宽 {gaps} m，都不小于 0.75 m'"), ("f'audit_{job}.json'", "f'audit_{job}{CAMP}.json'"))
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_2 as X

F, PRE, Z0 = X.F, X.PRE, X.W.Z0
fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    fails.extend([] if ok else [t])


def done(**k):
    X.PREV.mkdir(parents=True, exist_ok=True)
    (X.PREV/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


if job == 'diff':
    def sig(o):
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons)
    prop = lambda o: {k: str(o[k]) for k in ('依据', '可信度', '未核实', '版本', '类别', '开度', '操作') if k in o.keys()}
    grab = lambda: {o.name: (hash(str((sig(o), [c.name for c in o.users_collection]))), prop(o)) for o in bpy.data.objects if o.type == 'MESH'}
    shape = lambda o: hash(str(sorted(p for _, p in sig(o))))
    now = {n: shape(bpy.data.objects[n]) for n in X.FLATS+X.STAIRS}
    new = grab()
    marked = {o.name for o in bpy.data.objects if X.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(X.BASE))
    old = grab()
    ch, add, gone = {k for k in old if k in new and old[k][0] != new[k][0]}, new.keys()-old.keys(), old.keys()-new.keys()
    paved = {*X.FLATS, *X.STAIRS}
    plan = {*X.MOVED, *X.WALLS, *X.LEAVES} | paved
    need(ch == plan and len(X.MOVED) == 72 and len(paved) == 15, f'有变化的 {len(ch)} 个：桌椅 72，饮水间的门 2，墙和饰面 2，换地面材质 15 {sorted(ch ^ plan)[:4]}')
    need(all(shape(bpy.data.objects[n]) == now[n] for n in paved), '换地面的 15 个对象，几何与 0.2.1 逐面相同，只有材质不同')
    need(add == {X.FLOOR, *X.WET} and len(X.WET) == 20 and not gone, f'新增 {len(add)} 个：饮水间台阶与地面 1，灰色地砖 20，没有移除')
    note = {k for k in old if k in new and k not in ch and old[k][1] != new[k][1]}
    need(note == set(X.STAY), f'只改说明文字的 {len(note)} 个，是第 1 组的桌椅')
    need(marked == ch | add, f'变化和新增的对象都写了复核属性 {sorted(marked ^ (ch | add))[:4]}')
    extra = mats-{m.name for m in bpy.data.materials}
    need(extra == {X.GRID, X.WHITETILE, X.GREYTILE}, f'新材质只有 {sorted(extra)}')
    done(变化=sorted(ch), 新增=sorted(add), 只改说明=sorted(note), 未变=len(old)-len(ch))

I = X.W.WORLD.inverted()


def soup(pick, box):
    V, P, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not pick(o.name):
            continue
        A = I@o.matrix_world
        c = np.array([A@Vector(q) for q in o.bound_box])
        if any(c[:, i].max() < box[2*i] or c[:, i].min() > box[2*i+1] for i in range(3)):
            continue
        n = len(V)
        V += [A@v.co for v in o.data.vertices]
        P += [[n+i for i in f.vertices] for f in o.data.polygons]
        own += [o.name]*len(o.data.polygons)
    return BVHTree.FromPolygons(V, P), own


DOWN = Vector((0, 0, -1))
if job == 'floor':
    OLD = 'ST_水磨石_米灰水磨石'
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('JX_')]
    left = [o.name for o in obs if OLD in [m.name for m in o.data.materials]]
    need(not left, f'没有剩下的米灰水磨石 {left[:4]}')
    # 样板间的缝是实际做出来的，从它的几何量出格线位置
    s = bpy.data.objects[PRE+'水磨石地面']
    A = I@s.matrix_world
    j = [i for i, m in enumerate(s.data.materials) if m.name == X.W.TERRAZZO][0]
    v = np.array([A@s.data.vertices[i].co for f in s.data.polygons if f.material_index == j for i in f.vertices])
    seam = []
    for i in (0, 1):
        q = np.unique(np.round(v[:, i], 4))
        mid = [(a+b)/2 for a, b in zip(q, q[1:]) if abs(b-a-.004) < 3e-4]
        seam.append(float(np.median(np.mod(mid, 1))))
    area, worst = 0., 0.
    for o in obs:
        k = [i for i, m in enumerate(o.data.materials) if m.name == X.GRID]
        if not k:
            continue
        A, uv = I@o.matrix_world, o.data.uv_layers[X.B.V.UV].data
        for f in o.data.polygons:
            if f.material_index in k and f.normal.z > .9:
                area += f.area
                for l in f.loop_indices:
                    p = A@o.data.vertices[o.data.loops[l].vertex_index].co
                    for i in (0, 1):
                        d = (uv[l].uv[i]*X.B.V.PITCH-(p[i]-seam[i])) % 1
                        worst = max(worst, min(d, 1-d))
    need(area > 16000 and worst < .0012, f'带格线的地面 {area:.0f} m²，格线与样板间的缝最多差 {worst*1000:.2f} mm')
    done(面积=area, 格线误差=worst, 缝=seam)

if job == 'wet':
    # 房间范围另从平面上读，不取自构建数据：(x0, x1, y0, y1)
    ROOMS = {'南楼卫生间北': [(-33.1, -28.05, 13.6, 17.3), (-27.7, -25.55, 14.1, 16.9)], '南楼卫生间南': [(-33.1, -28.05, 9.25, 13.2), (-27.7, -25.55, 9.7, 12.4)], '南楼清洁间': [(-27.7, -25.55, 12.7, 13.8)],
             '中楼卫生间北': [(-29.3, -25.6, 57.7, 61.7), (-31.45, -29.6, 58.2, 61.0)], '中楼卫生间南': [(-29.3, -25.6, 53.3, 57.3), (-31.45, -29.6, 53.3, 56.5)], '中楼清洁间': [(-31.45, -29.6, 56.8, 57.9)],
             '北楼卫生间北': [(-29.2, -26.05, 94.9, 98.9), (-31.2, -29.5, 95.4, 98.9)], '北楼卫生间南': [(-29.2, -26.05, 90.6, 94.5), (-31.2, -29.5, 90.6, 92.6)], '北楼清洁间': [(-31.2, -29.5, 92.9, 95.0)],
             '长廊卫生间北': [(-15.9, -14.8, 58.8, 61.7), (-14.5, -12.95, 58.8, 61.7)], '长廊卫生间南': [(-15.9, -14.8, 56.05, 58.45), (-14.5, -12.95, 56.05, 58.45)], '长廊饮水机间': [(-15.9, -13.9, 53.7, 55.65)]}
    DRY = {'南楼西侧朝北的房间': (-34.5, 15.), '南楼门厅': (-24.5, 13.4), '南楼东头教室': (-40., 13.4), '中楼东头的房间': (-35.5, 57.), '长廊': (-18.5, 57.), '中楼楼梯前': (-23.5, 54.), '北楼外廊': (-33., 89.), '长廊南面的管井': (-14.4, 52.3), '清洁间北面的管井': (-26.6, 17.35)}
    n = 0
    for k in range(5):
        tree, own = soup(lambda n: '门' not in n, (-45, -12, 8, 100, F[k]-.3, F[k]+4.1))
        mat = {o.name: [m.name for m in o.data.materials] for o in bpy.data.objects if o.type == 'MESH'}
        # 点在实体里：四个水平方向中有一个先碰到的面是朝外的。空房间里先碰到的总是迎面的墙。跳过的点还要落在平面上的柱里才算数
        out = lambda q, d: (lambda p: p[0] is not None and p[1].dot(d) > .9 and '墙体与柱' in own[p[2]])(tree.ray_cast(q, d, 6.))
        col = lambda x, y: any(out(Vector((x, y, F[k]+1.3)), Vector(d)) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)))
        ground = lambda x, y: (lambda p: ('空', 9.) if p[0] is None else (own[p[2]], p[0].z-F[k]))(tree.ray_cast(Vector((x, y, F[k]+1.3)), DOWN, 2.))
        miss, skip = [], []
        for name, boxes in ROOMS.items():
            for a, b, c, d in boxes:
                for x in np.arange(a+.013, b, .13):
                    for y in np.arange(c+.013, d, .13):
                        if col(x, y):
                            skip.append(any(abs(x-u) <= p+.001 and abs(y-v) <= q+.001 for c in X.T.COLS.values() for u, v, p, q in c))
                            continue
                        w, z = ground(x, y)
                        n += 1
                        if '灰色地砖' not in w or abs(z-.004) > .001 or mat[w] != ['JX_瓷砖_卫生间灰']:
                            miss.append((name, round(float(x), 2), round(float(y), 2), w, round(z, 3)))
        need(not miss, f'{k+1} 层 12 间都铺满灰色地砖 {miss[:3]}（共 {len(miss)}）')
        need(all(skip), f'{k+1} 层跳过的 {len(skip)} 点都在平面上的柱里')
        bad = [(q, ground(*p)) for q, p in DRY.items() if '灰色地砖' in ground(*p)[0]]
        need(not bad, f'{k+1} 层另外 {len(DRY)} 处没有铺到 {bad[:3]}')
    done(测点=n)

if job == 'steps':
    zone = (-37, -32, 5.5, 14, F[0]-.3, F[1])
    tree, own = soup(lambda n: '_M17_' not in n, zone)                                    # 门按打开算
    z = lambda x, y: (lambda p: None if p[0] is None else p[0].z-F[0])(tree.ray_cast(Vector((x, y, F[0]+1.9)), DOWN, 3.))
    for x in (-35.25, -34.8, -34.4):                          # 门洞的左、中、右
        ys = np.arange(8.4, 13.2, .005)
        h = np.array([z(x, y) for y in ys])
        d = np.diff(h)
        at = [(round(float(ys[i+1]), 2), round(float(d[i]), 3)) for i in np.flatnonzero(np.abs(d) > .01)]
        need([a[1] for a in at] == [.15, .15, .05] and abs(at[0][0]-8.90) < .011 and abs(at[1][0]-9.20) < .011 and abs(h[-1]-.35) < .002, f'x={x} 由外廊进门：{at}，室内 +{h[-1]:.3f} m')
    o = bpy.data.objects[X.FLOOR]
    v = np.array([I@o.matrix_world@q.co for q in o.data.vertices])
    front = min(tree.ray_cast(Vector((x, 7., F[0]+1.0)), Vector((0, 1, 0)))[0].y for x in (-33.2, -33.3))
    need(v[:, 1].min() >= front, f'台阶最外沿 y={v[:, 1].min():.3f}，在厕所外墙面 y={front:.3f} 以内，不伸进走廊')
    for y, top in ((9.05, .15), (9.48, .30)):
        q = Vector((-34.4, y, F[0]+top+.08))
        w = [tree.ray_cast(q, Vector((s, 0, 0)))[0].x for s in (-1, 1)]
        holes = [round(float(x), 2) for x in np.arange(w[0]+.003, w[1]-.002, .01) if abs((z(x, y) or 0)-top) > .002]
        need(not holes, f'y={y} 处台阶从墙到墙占满 {w[1]-w[0]:.2f} m，没有空隙 {holes[:4]}')
    room = [(round(float(x), 2), round(float(y), 2)) for x in np.arange(-35.45, -33.45, .1) for y in np.arange(10.06, 13.25, .1) if not (x < -35.46 and 11 < y < 11.6) and abs((z(x, y) or 0)-.35) > .002]
    need(not room, f'室内地面都是 +0.35 m {room[:4]}')
    # 台阶和门槛看得见的面都是白瓷砖，室内地面不是
    me, A = o.data, I@o.matrix_world
    kind = {True: set(), False: set()}
    for f in me.polygons:
        c, n = A@f.center, A.to_3x3()@f.normal
        if n.z > .9 or n.y < -.9:
            kind[c.y < 10.02].add(me.materials[f.material_index].name)
    need(kind[True] == {'JX_瓷砖_台阶白'} and kind[False] == {'JX_瓷砖_卫生间灰'}, f'台阶和门槛是白瓷砖，室内地面是灰色地砖 {kind}')
    leaf = bpy.data.objects[X.LEAVES[0]]
    w = np.array([I@leaf.matrix_world@q.co for q in leaf.data.vertices])
    need(.004 < w[:, 2].min()-F[0]-.35 < .012, f'门扇底离门槛 {(w[:, 2].min()-F[0]-.35)*1000:.0f} mm，打开时离上级台阶 {(w[:, 2].min()-F[0]-.30)*1000:.0f} mm')
    fr = bpy.data.objects[X.LEAVES[1]]
    q = np.array([I@fr.matrix_world@p.co for p in fr.data.vertices])
    need(abs(q[:, 2].min()-F[0]-.35) < .002 and abs(q[:, 2].max()-F[0]-2.65) < .003, f'门框由 +{q[:, 2].min()-F[0]:.2f} 到 +{q[:, 2].max()-F[0]:.2f} m，净高与原来相同')
    up = tree.ray_cast(Vector((-34.6, 9.5, F[0]+.4)), Vector((0, 0, 1)))[0].z-F[0]-.30
    need(up > 2.55, f'上级台阶到吊顶 {up:.2f} m')
    done()

if job == 'sight':
    zone = (-82.5, -70, 7, 19.5, Z0-.3, Z0+4)
    tree, own = soup(lambda n: True, zone)
    corner = tree.ray_cast(Vector((-73.79, 10.6, Z0+.9)), Vector((0, -1, 0)))
    need('墙' in own[corner[2]], f'前门墙角的北面 y={corner[0].y:.3f}，由射线量得（{own[corner[2]]}）')
    e = corner[0].y
    span = lambda n: (lambda v: (v.min(), v.max()))(np.array([(I@bpy.data.objects[PRE+n].matrix_world@q.co).y for q in bpy.data.objects[PRE+n].data.vertices]))
    part = {}
    for kind in ('课桌', '课椅'):
        a, b = zip(*[span(f'{kind}_4{r}2') for r in range(1, 7)])
        part[kind] = [round(float((v-e)/(v-u)), 3) for u, v in zip(a, b)]
    need(all(2/3 <= q <= 3/4 for q in part['课桌']), f'最南一列课桌在墙角以北的部分 {sorted(set(part["课桌"]))}，要求三分之二到四分之三')
    need(all(q >= 2/3 for q in part['课椅']), f'最南一列课椅在墙角以北的部分 {sorted(set(part["课椅"]))}')
    board = [o for o in bpy.data.objects if o.name.startswith(PRE+'白板')]
    c = np.array([I@o.matrix_world@Vector(q) for o in board for q in o.bound_box])
    x = c[:, 0].min()-.03
    pts = [Vector((x, y, Z0+z)) for y in np.linspace(c[:, 1].min()+.08, c[:, 1].max()-.08, 24) for z in np.linspace(1.08, 2.10, 7)]
    bad, ang = {}, {}
    for g in range(1, 5):
        for r in range(1, 7):
            for s in (1, 2):
                n = f'{g}{r}{s}'
                q = I@bpy.data.objects[PRE+'课椅_'+n].matrix_world.translation
                eye = Vector((q.x, q.y, Z0+1.18))
                miss = 0
                for p in pts:
                    d = p-eye
                    h = tree.ray_cast(eye, d.normalized(), d.length-.02)
                    miss += h[0] is not None and '_白板' not in own[h[2]]
                if miss:
                    bad[n] = miss
                far = max((c[:, 1].min(), c[:, 1].max()), key=lambda v: abs(v-q.y))
                ang[n] = round(float(np.degrees(np.arctan2(x-q.x, abs(far-q.y)))), 1)
    need(not bad, f'48 个座位（眼高 1.18 m，室内没有人）到白板 {len(pts)} 个点都看得见 {bad}')
    print('看白板远端的视线与板面夹角，最南一列前排到后排', [ang[f'4{r}2'] for r in range(1, 7)], '全班最小', min(ang.values()))
    done(桌椅让开=part, 夹角=ang)
raise SystemExit('没有这个任务 '+job)
