"""教学楼 0.2.5 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_5.py -- 任务
  mesh walk rail doors faces spec board steps sight floor wet room1 room2 copies heads yard props   沿用 audit_teaching_0_2_4.py，断言不变，只改输出目录
         walk、wet 查的是原有楼面，先在内存里拿掉厕所对象，厕所里另由 reach 和 toilet 查；faces、doors 的厕所洁具只带二层，各层相同由 toilet 查
         faces 里同一件洁具内部另用严格判据，见代码
  toilet  每层数量、五层逐件相同、地砖颜色分区、洁具不碰墙柱门窗、洁具之间不穿插、都落地或靠墙、高窗没有被挡
  swing   二层每扇隔间门从关往外开，不碰墙、柱、洁具和关着的门；旁边是墙的至少开到 84°，其余开到 175°
  reach   五层：从走廊走进每间厕所和清洁间，走到每个蹲位、小便器、洗手盆和拖把池前
  diff    与 0.2.4 逐个对象比：只有 20 块灰色地砖换了材质，其余不变
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_2_5'
MINE = lambda n: n.startswith('JX_') and '_厕所_' in n
SHELLS = ('_墙砖', '_吊顶')
if job not in ('toilet', 'swing', 'reach', 'diff'):
    if job in ('walk', 'wet'):
        for o in [o for o in bpy.data.objects if MINE(o.name)]:
            bpy.data.objects.remove(o, do_unlink=True)
        for o in bpy.data.objects:
            if o.name.endswith('_卫生间等_灰色地砖'):
                o.data.materials.pop(index=1)
    if job in ('faces', 'doors'):
        for o in [o for o in bpy.data.objects if MINE(o.name) and o.name[3] != '2' and not o.name.endswith(SHELLS)]:
            bpy.data.objects.remove(o, do_unlink=True)
    f = ROOT/'scripts/audit_teaching_0_2_4.py'
    t = f.read_text(encoding='utf-8')
    for a, b in (("HERE = 'previews/Teaching_0_2_4'", f"HERE = '{HERE}'"), ('import teaching_0_2_4 as A\n', f"import teaching_0_2_4 as A\nA.PREV = ROOT/'{HERE}'\n")):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    if job != 'faces':
        exec(compile(t, str(f), 'exec'))
        raise SystemExit(0)
    try:
        exec(compile(t, str(f), 'exec'), dict(globals()))
    except SystemExit:
        pass
    # 上面的判据是面心 0.6 mm 内有同向的面，洁具的小倒角会找到自己的邻面。同一件洁具内部改用严格判据，其余仍要为零
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    path = next(q for q in (ROOT/HERE/f'audit_faces{c}.json' for c in (('_campus', '') if any(o.name.startswith('ST_') for o in bpy.data.objects) else ('',))) if q.exists())
    d = json.loads(path.read_text(encoding='utf-8'))
    own = [q for q in d['重合'] if q[0] == q[1] and MINE(q[0])]
    rest = [q for q in d['重合'] if q not in own]
    twin, n, seen = [], 0, set()
    for o in bpy.data.objects:
        if o.type != 'MESH' or not MINE(o.name) or o.data in seen:
            continue
        seen.add(o.data)
        V = [v.co.copy() for v in o.data.vertices]
        P = [tuple(f.vertices) for f in o.data.polygons]
        N, C = [f.normal.copy() for f in o.data.polygons], [f.center.copy() for f in o.data.polygons]
        tree = BVHTree.FromPolygons(V, P)
        n += len(P)
        for i, (c, m) in enumerate(zip(C, N)):
            for p, _, j, _ in tree.find_nearest_range(c, .0004):
                e = p-c
                if j != i and N[j].dot(m) > .9995 and (e-m*e.dot(m)).length < 2e-6 and not set(P[i]) & set(P[j]):      # 面心正落在另一个面里
                    q = tree.ray_cast(c+m*.0006, m)
                    if q[0] is None or N[q[2]].dot(m) < 0:      # 前方没有东西，或先碰到的是别的零件的外表面，才看得见
                        twin.append((o.data.name, [round(v, 3) for v in c]))
                        break
    ok = not rest and not twin
    print(f'{"通过" if ok else "失败"} 不同物件之间没有重合面（{len(rest)}）；{len(seen)} 份厕所网格共 {n} 个面，自身没有看得见的叠面 {twin[:5]}（{len(twin)}）；自身相邻小面 {sum(q[2] for q in own)} 处不算')
    d['重合'], d['失败'] = rest, [] if ok else ['重合面']
    d['洁具自身'] = dict(网格=len(seen), 面=n, 叠面=twin, 相邻小面=sum(q[2] for q in own))
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if ok else '有失败')
    raise SystemExit(0 if ok else 1)

import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_5 as A

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
F, L, I = A.F, A.L, A.W.WORLD.inverted()
fails = []
# 数字写在这里，不读布置数据：每层
WANT = {'南女': dict(隔间=10, 洗手台=2), '南男': dict(隔间=5, 小便器=7, 洗手台=2), '中女': dict(隔间=8, 洗手台=2), '中男': dict(隔间=4, 小便器=5, 洗手台=2),
        '北女': dict(隔间=6, 洗手台=2), '北男': dict(隔间=3, 小便器=4, 洗手台=1), '廊女': dict(隔间=1, 洗手台=1), '廊男': dict(隔间=1, 小便器=1, 洗手台=1), '南洁': dict(拖把池=1), '中洁': dict(拖把池=1), '北洁': dict(拖把池=1)}
DOWN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    A.PREV.mkdir(parents=True, exist_ok=True)
    (A.PREV/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def soup(objs, grow=0., turn=None):
    V, P, own = [], [], []
    for o in objs:
        M, k = I@(turn or o.matrix_world), len(V)
        if grow:
            b = bmesh.new()
            b.from_mesh(o.data)
            b.normal_update()
            co = [v.co+v.normal*grow for v in b.verts]
            b.free()
        else:
            co = [v.co for v in o.data.vertices]
        V += [M@v for v in co]
        for f in o.data.polygons:
            P.append([k+i for i in f.vertices])
            own.append(o.name)
    return BVHTree.FromPolygons(V, P), own


def box(o):
    c = [I@o.matrix_world@Vector(q) for q in o.bound_box]
    return [(min(q[i] for q in c), max(q[i] for q in c)) for i in range(3)]


kind = lambda n: n.split('_')[4]
room = lambda n: n.split('_')[3]
ZONE = [(-34.0, -24.8, 8.5, 18.3), (-32.5, -24.8, 52.5, 62.6), (-32.3, -25.0, 89.6, 99.7), (-16.8, -12.2, 55.3, 62.6)]
hit2 = lambda b, z, r=0.: b[0][0] < z[1]+r and b[0][1] > z[0]-r and b[1][0] < z[3]+r and b[1][1] > z[2]-r
mine = [o for o in bpy.data.objects if o.type == 'MESH' and MINE(o.name)]
BOX = {o.name: box(o) for o in mine}


def around(k):
    """本层厕所附近的原有构件。"""
    out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('JX_') and not MINE(o.name) and not A.A.Z.H.PATTERN.match(o.name):
            b = box(o)
            if b[2][0] < F[k]+3.2 and b[2][1] > F[k]-.2 and any(hit2(b, z) for z in ZONE):
                out.append(o)
    return out


if job == 'toilet':
    byfloor = defaultdict(dict)
    for o in mine:
        byfloor[int(o.name[3])-1][o.name[6:]] = o
    for k in range(5):
        c = defaultdict(Counter)
        for n in byfloor[k]:
            c[room('JX_2F_'+n)][kind('JX_2F_'+n)] += 1
        bad = [(r, q, c[r][q], v) for r, w in WANT.items() for q, v in w.items() if c[r][q] != v]
        for r, w in WANT.items():
            s = w.get('隔间', 0)
            bad += [(r, q, c[r][q]) for q in ('隔间门', '蹲便器', '脚踏冲水阀', '纸盒') if c[r][q] != s]
            bad += [(r, '小便器', c[r]['小便器'])] if c[r]['小便器'] != w.get('小便器', 0) else []
            bad += [] if r[1] == '洁' or c[r]['镜子'] == w['洗手台'] and c[r]['标识牌'] == c[r]['垃圾桶'] == c[r]['地漏'] == 1 and c[r]['吊顶'] == 1 else [(r, '配件')]
        need(not bad, f'{k+1} 层数量与计划相同：蹲位 {sum(v["隔间"] for v in c.values())}、小便器 {sum(v["小便器"] for v in c.values())}、洗手台 {sum(v["洗手台"] for v in c.values())} {bad[:4]}')
    diff = []
    for k in range(5):
        for n, o in byfloor[1].items():
            q = byfloor[k].get(n)
            if n.split('_')[2] in ('墙砖', '吊顶', '筒灯'):
                continue
            if q is None or q.data != o.data or (q.matrix_world.translation-o.matrix_world.translation-Vector((0, 0, F[k]-F[1]))).length > 1e-4 \
               or kind(q.name) != '隔间门' and any(abs(a-b) > 1e-5 for r, s in zip(q.matrix_world.to_3x3(), o.matrix_world.to_3x3()) for a, b in zip(r, s)):
                diff.append((k+1, n))
        if set(byfloor[k]) != set(byfloor[1]):
            diff.append((k+1, '名单'))
    need(not diff, f'五层洁具共用网格，平面位置逐件相同（门的开合除外） {diff[:4]}')
    # 门的样子：多数关着，只有少数半开
    turned = [o for o in mine if kind(o.name) == '隔间门' and abs(o.matrix_local.to_euler().z) > .01]
    need(25 < len(turned) < 80, f'190 扇隔间门里 {len(turned)} 扇半开，其余关着')
    # 地砖分区
    odd, n = [], 0
    for k in range(5):
        fl = [o for o in bpy.data.objects if o.name.startswith(f'JX_{k+1}F_') and o.name.endswith('_卫生间等_灰色地砖')]
        t, own = soup(fl)
        slot = [m for o in fl for m in (o.data.materials[f.material_index].name for f in o.data.polygons)]
        spots = [(q, p, A.FLOOR) for q, p in L.ROOMS.items()]+[(q, p, A.FLOOR) for q, p in dict(南女=(-30., 15.5), 南男=(-30., 11.), 中女=(-27.5, 59.7), 中男=(-27.5, 55.), 北女=(-27.5, 96.8), 北男=(-27.5, 92.), 廊女=(-13.8, 59.5), 廊男=(-14., 57.5)).items()] \
            + [(q, p, 'JX_瓷砖_卫生间灰') for q, p in L.CLEAN.items()]+[('饮水机间', (-15.0, 55.1), 'JX_瓷砖_卫生间灰')]
        for q, (x, y), m in spots:
            p = t.ray_cast(Vector((x, y, F[k]+1)), DOWN, 1.2)
            n += 1
            if p[0] is None or slot[p[2]] != m:
                odd.append((k+1, q, p[0] and slot[p[2]]))
    need(not odd, f'{n} 处地砖：厕所深灰，清洁间和饮水机间仍是原来的灰 {odd[:4]}')
    # 穿插
    SKIP = ('墙砖', '吊顶', '筒灯')
    for k in (0, 1, 4):
        here = [o for o in byfloor[k].values() if kind(o.name) not in SKIP]
        old = around(k)
        solid = [o for o in old if '地砖' not in o.name and '楼板' not in o.name]
        was, own = soup(solid)
        lining, lown = soup([o for o in byfloor[k].values() if o.name.endswith('_墙砖')], grow=-.0015)
        slab, sown = soup([o for o in old if '地砖' in o.name or '楼板' in o.name], grow=-.0015)
        a, b, c = set(), set(), set()
        tree = {o.name: soup([o])[0] for o in here}
        for n, t in tree.items():
            a |= {(n, own[j]) for _, j in t.overlap(was)}
            b |= {(n, lown[j]) for _, j in t.overlap(lining)}
            c |= {(n, sown[j]) for _, j in t.overlap(slab)} if kind(n) not in ('地漏',) else set()
        a = {q for q in a if not (kind(q[0]) == '标识牌' and '外廊墙砖' in q[1])}
        need(not a, f'{k+1} 层 {len(here)} 件洁具不碰 {len(solid)} 个原有构件（墙、柱、门、窗） {sorted(a)[:4]}')
        need(not b, f'{k+1} 层洁具没有插进墙砖 {sorted(b)[:4]}')
        need(not c, f'{k+1} 层洁具没有插进楼面 {sorted(c)[:4]}')
        ALLOW = [{'地台', '隔间'}, {'地台', '蹲便器'}, {'地台', '脚踏冲水阀'}, {'地台', '收尾板'}, {'隔间', '隔间'}, {'隔间', '收尾板'}, {'蹲便器', '脚踏冲水阀'}, {'纸盒', '隔间'}, {'洗手台', '镜子'}]
        cross = []
        for i, o in enumerate(here):
            for q in here[i+1:]:
                p, r = BOX[o.name], BOX[q.name]
                if o.parent == q or q.parent == o or {kind(o.name), kind(q.name)} in ALLOW or not all(p[j][0] < r[j][1] and r[j][0] < p[j][1] for j in range(3)):
                    continue
                if tree[o.name].overlap(tree[q.name]):
                    cross.append((o.name, q.name))
        need(not cross, f'{k+1} 层洁具之间不穿插 {cross[:4]}')
        # 每件都有依靠：落地、嵌在地台里、挂在墙砖或隔板上
        hang = []
        wall, _ = soup([o for o in byfloor[k].values() if o.name.endswith('_墙砖')])
        for o in here:
            q, z = kind(o.name), BOX[o.name][2][0]-F[k]
            if q in ('地台', '垃圾桶', '地漏'):
                ok = -.02 < z < .0045
            elif q in ('隔间', '收尾板'):
                ok = abs(z-.134) < .002
            elif q == '隔间门':
                ok = o.parent is not None
            elif q == '蹲便器':
                ok = abs(z-.164) < .003
            else:                                             # 靠墙：背面 2 mm 内有墙砖、走廊墙面或隔板
                M = I@o.matrix_world
                back = M.to_3x3()@Vector((0, 1, 0))
                c = sum((M@v.co for v in o.data.vertices), Vector())/len(o.data.vertices)
                c += back*(M.translation-c).dot(back)          # 移到背面
                t = wall if q != '标识牌' else was
                if q == '纸盒':
                    t = soup([p for p in here if kind(p.name) == '隔间']+[p for p in byfloor[k].values() if p.name.endswith('_墙砖')])[0] if o is here[0] or 'both' not in globals() else both
                    both = t
                ok = any(t.ray_cast(c+Vector((0, 0, h))-back*.0015, back, .004)[0] is not None for h in (0, .05, -.05))
            if not ok:
                hang.append((o.name, round(z, 3)))
        need(not hang, f'{k+1} 层每件都落地、嵌在地台里或贴着墙 {hang[:4]}（{len(hang)}）')
        del both
    # 高窗：从屋里朝窗口看，先碰到的是窗
    n, shut = 0, []
    for k in range(5):
        t, own = soup(around(k)+[o for o in byfloor[k].values() if kind(o.name) in ('墙砖', '吊顶', '隔间', '隔间门')])
        for p, d in (((-30.5, 17.3), (0, 1)), ((-30.5, 9.5), (0, -1)), ((-27.5, 61.5), (0, 1)), ((-27.5, 53.5), (0, -1)), ((-28.6, 98.7), (0, 1)), ((-28.6, 90.8), (0, -1)), ((-15.6, 57.95), (-1, 0))):
            for h in ((2.2, 2.35, 2.5) if d[0] == 0 else (2.2, 2.4)):
                q = t.ray_cast(Vector((*p, F[k]+h)), Vector((*d, 0)), .6)
                n += 1
                if q[0] is None or not ('窗' in own[q[2]]):
                    shut.append((k+1, p, h, q[0] and own[q[2]]))
    need(not shut, f'{n} 处高窗没有被墙砖、吊顶或隔间挡住 {shut[:4]}')
    done(对象=len(mine), 半开=len(turned))

if job == 'swing':
    k = 1
    here = [o for o in mine if o.name[3] == '2' and kind(o.name) not in ('筒灯',)]
    leaves = [o for o in here if kind(o.name) == '隔间门']
    rest = [o for o in here if o not in leaves]
    t, own = soup(rest+[o for o in around(k) if '门扇' not in o.name])
    HINGE = Vector((A.K.HX, A.K.HY, 0))
    pose = lambda o, a: o.parent.matrix_world@Matrix.Translation(HINGE)@Matrix.Rotation(-np.radians(a), 4, 'Z')
    shut = {o.name: soup([o], turn=pose(o, 0))[0] for o in leaves}
    hits, reach = defaultdict(set), {}
    for o in leaves:
        near = [q for q in leaves if q != o and (q.matrix_world.translation-o.matrix_world.translation).length < 1.6]
        for a in range(0, 176, 7):
            s = soup([o], turn=pose(o, a))[0]
            got = {own[j] for _, j in s.overlap(t)} | {q.name for q in near if s.overlap(shut[q.name])}
            if got:
                hits[o.name] = got
                break
            reach[o.name] = a
    WALLED = {n for n, v in hits.items() if all('墙' in q or '洗手台' in q for q in v)}
    bad = {n: (reach.get(n), sorted(v)[:3]) for n, v in hits.items() if n not in WALLED or reach.get(n, -1) < 84}
    need(len(leaves) == 38 and not bad, f'二层 {len(leaves)} 扇隔间门往外开不碰东西：{len(leaves)-len(hits)} 扇到 175°，{len(hits)} 扇旁边是墙，分别到 {sorted(reach.get(n, -1) for n in hits)}° {list(bad.items())[:4]}')
    # 半开的门现在的位置
    now = {o.name: soup([o])[0] for o in mine if kind(o.name) == '隔间门' and abs(o.matrix_local.to_euler().z) > .01}
    cross = [(a, b) for a in now for b in now if a < b and a[3] == b[3] and now[a].overlap(now[b])]
    need(not cross, f'{len(now)} 扇半开的门互不相碰 {cross[:3]}')
    done(门=len(leaves))

if job == 'reach':
    S, R, HEAD = .07, .20, 1.90                               # 隔间横杆离第一级 1.95 m
    out = {}
    START = {'南': [(-24.4, 15.5), (-24.4, 13.1), (-24.4, 10.9)], '中': [(-32.4, 59.7), (-32.4, 57.1), (-32.4, 54.8)], '北': [(-32.1, 96.5), (-32.1, 93.5), (-32.1, 91.8)], '廊': [(-16.9, 60.9), (-16.9, 56.5)]}
    for k in range(5):
        objs = [o for o in mine if int(o.name[3]) == k+1 and kind(o.name) not in ('隔间门', '筒灯', '标识牌')]+[o for o in around(k) if '门扇' not in o.name]
        t, own = soup(objs)
        miss, count = [], 0
        for zone, z in zip('南中北廊', ZONE):
            X, Y = np.arange(z[0]-1., z[1]+1.2, S), np.arange(z[2], z[3], S)
            H = np.full((len(X), len(Y)), np.nan)
            dirs = [Vector((np.cos(a), np.sin(a), 0)) for a in np.arange(0, 2*np.pi, np.pi/4)]
            for i, x in enumerate(X):
                for j, y in enumerate(Y):
                    p = t.ray_cast(Vector((x, y, F[k]+1.2)), DOWN, 1.5)[0]
                    if p is None or p.z > F[k]+.30:
                        continue
                    if t.ray_cast(p+Vector((0, 0, .02)), UP, HEAD-.02)[0] is None and all(t.ray_cast(p+Vector((0, 0, h)), d, R)[0] is None for h in (.35, 1.0, 1.6) for d in dirs):
                        H[i, j] = p.z
            at = lambda x, y: (int(round((x-X[0])/S)), int(round((y-Y[0])/S)))
            for s in START[zone]:
                c = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if not np.isnan(H[at(*s)[0]+i, at(*s)[1]+j])]
                assert c, (k, s)
            seen = set()
            todo = [(at(*START[zone][0])[0]+c[0][0], at(*START[zone][0])[1]+c[0][1])]
            seen |= set(todo)
            while todo:
                i, j = todo.pop()
                for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                    if 0 <= a < len(X) and 0 <= b < len(Y) and (a, b) not in seen and not np.isnan(H[a, b]) and abs(H[a, b]-H[i, j]) < .16:
                        seen.add((a, b))
                        todo.append((a, b))
            spots = np.array([(X[i], Y[j]) for i, j in seen])
            for o in mine:
                q = kind(o.name)
                if int(o.name[3]) != k+1 or room(o.name)[0] != zone or q not in ('蹲便器', '小便器', '洗手台', '拖把池'):
                    continue
                M = I@o.matrix_world
                front = {'蹲便器': [(0, -.85)], '小便器': [(0, -.60)], '拖把池': [(0, -.85)], '洗手台': [(0, -.82)]}[q]
                if q == '洗手台' and '2盆' in o.data.name:
                    front = [(-.45, -.82), (.45, -.82)]
                for u, v in front:
                    p = M@Vector((u, v, 0))
                    count += 1
                    d = np.hypot(*(spots-np.array((p.x, p.y))).T).min()
                    if d > .22:
                        miss.append((o.name, round(float(d), 2)))
        out[f'{k+1}层'] = count
        need(not miss, f'{k+1} 层从走廊走得到 {count} 个使用位置（蹲位、小便器、洗手盆、拖把池） {miss[:5]}（{len(miss)}）')
    done(位置=out)

if job == 'diff':
    def sig(o, soft=False):
        m, w = o.data, o.matrix_world
        a, b, c = np.empty(len(m.vertices)*3, 'f'), np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.vertices.foreach_get('co', a)
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        uv = np.empty(len(m.loops)*2, 'f')
        m.uv_layers[0].data.foreach_get('uv', uv)
        base = (a.tobytes(), b.tobytes(), str([[round(q, 5) for q in r] for r in w]), str([c.name for c in o.users_collection]))
        return hash(base if soft else (*base, c.tobytes(), uv.tobytes(), str([s.name for s in m.materials]), str(sorted((k, str(v)) for k, v in o.items()))))
    grab = lambda s=False: {o.name: sig(o, s) for o in bpy.data.objects if o.type == 'MESH'}
    new, soft = grab(), grab(True)
    WET = {f'JX_{k}F_{b}_卫生间等_灰色地砖' for k in range(1, 6) for b in ('南楼', '中楼', '北楼', '长廊')}
    added = {o.name for o in mine}
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    short = [o.name for o in mine if any(not o.get(k) for k in ('依据', '可信度', '未核实', '版本'))]
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    old, olds = grab(), grab(True)
    had = {m.name for m in bpy.data.materials}
    ch = {k for k in old if new.get(k) != old[k]}
    need(ch == WET, f'原有 {len(old)} 个对象里只有 {len(ch)} 块灰色地砖变了 {sorted(ch ^ WET)[:4]}')
    need(all(soft[k] == olds[k] for k in WET), '地砖的形状和位置没有变，只换了厕所部分的材质和贴图坐标')
    need(new.keys()-old.keys() == added and len(added) == 1625, f'新增 {len(added)} 个，都是厕所的')
    need(marked == added | WET and not short, f'新增和改动的对象都写了复核属性，新增的都有依据、可信度、未核实 {sorted(marked ^ (added | WET))[:4]} {short[:4]}')
    need(all(m.startswith('JX_厕所_') for m in mats-had), f'新材质 {len(mats-had)} 种：{"、".join(sorted(mats-had))}')
    done(未变=len(old)-len(ch), 改动=len(ch), 新增=len(added), 新材质=sorted(mats-had))
raise SystemExit('没有这个任务 '+job)
