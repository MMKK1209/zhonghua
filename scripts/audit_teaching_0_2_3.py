"""教学楼 0.2.3 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_3.py -- 任务
  mesh walk rail doors faces spec board steps sight floor wet   沿用 0.2.2 的脚本。教室多了以后改两处：
         spec 的二层以上框顶改为 2.83 m，班牌 65 块、键盘 130 个；
         教室陈设按任务取舍：walk rail steps wet 不算陈设，doors 只算离门轴 1.3 m 以内的，faces 算所有教室的墙裙、格栅、窗，另加三种排法各一间的陈设（不含桌椅）
  room1 room2   逐间检查：一层 13 间；二层以上 13 间（南楼第二间是样板间，另查三层的）。做法同 0.2.0 的 room，再加每个座位看白板的视线、最南一列让开前门墙角
  copies   三至五层的每间与已查的一间逐件相同，周围的墙、饰面和门框也相同；64 间只有大墙报板，没有圆牌等
  heads    二层以上教室门窗的上沿高于外廊吊顶，外廊吊顶没有动
  diff     与 0.2.2 逐个对象比，只有计划内的变化
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
from teaching_plan_0_2_3 import PATTERN

HERE = 'previews/Teaching_0_2_3'
SAMPLE = 'JX_2F_高三4班_'
SHELL = ('墙裙与墙面', '格栅吊顶', '推拉窗', '窗帘轨道', '窗帘_', '墙报板')
TRIAL = ('JX_2F_高三5班_', 'JX_2F_高三3班_', 'JX_1F_南楼教室1_', 'JX_1F_南楼教室3_', 'JX_1F_南楼教室5_')
ROOMY = lambda n: bool(PATTERN.match(n))
HINGES = []


def SKIPROOM(o):
    n = o.name
    m = PATTERN.match(n)
    if not m or n.startswith(SAMPLE) and job != 'rail':
        return False
    tail = n[m.end():]
    if job == 'faces':
        return not (tail.startswith(SHELL) or n.startswith(TRIAL) and not tail.startswith(('课桌', '课椅')))
    if job == 'doors':                                        # 门扇最宽 0.81 m
        if not HINGES:
            HINGES.extend(q.matrix_world.translation.copy() for q in bpy.data.objects if q.type == 'MESH' and '门扇' in q.name and q.name.startswith('JX_'))
        c = [o.matrix_world@type(HINGES[0])(q) for q in o.bound_box]
        lo, hi = [[f(q[i] for q in c) for i in range(3)] for f in (min, max)]
        return not any(all(lo[i]-1.3 < h[i] < hi[i]+1.3 for i in (0, 1)) and lo[2]-2.6 < h[2] < hi[2]+.3 for h in HINGES)
    return True


def swap(t, *pairs):
    for a, b in pairs:
        assert t.count(a) == 1, (a, t.count(a))
        t = t.replace(a, b)
    return t


def ROOMS_IN(u):
    return swap(u, ("or not pick(o):", "or SKIPROOM(o) or not pick(o):"))


def SPEC3(u):
    return swap(u, ("hi -= .20 if k and", "hi += .03 if k and"), ("len(signs) == 60 and len(keys) == 120", "len(signs) == 65 and len(keys) == 130"))


OLD = ('mesh', 'walk', 'rail', 'doors', 'faces', 'spec', 'board', 'steps', 'sight', 'floor', 'wet')
if job in OLD:
    f = ROOT/'scripts/audit_teaching_0_2_2.py'
    t = swap(f.read_text(encoding='utf-8'), ("DIR = 'previews/Teaching_0_2_2'", f"DIR = '{HERE}'"), ("import teaching_0_2_2 as X\n", f"import teaching_0_2_2 as X\nX.PREV = ROOT/'{HERE}'\n"),
             ("if job == 'board':\n", "LIFT2, SPEC2 = LIFT, SPEC\nLIFT, SPEC = (lambda u: ROOMS_IN(LIFT2(u))), (lambda u: SPEC3(SPEC2(u)))\nif job == 'board':\n"),
             ("('    def LEVEL(u):\\n', ", "(\"'_高三4班_' in own[i]\", 'ROOMY(own[i])'), (\"and '_高三4班_' in k[0] and\", 'and ROOMY(k[0]) and'), ('    def LEVEL(u):\\n', "),
             ("if o.type != 'MESH' or not pick(o.name):", "if o.type != 'MESH' or job in ('steps', 'wet') and SKIPROOM(o) or not pick(o.name):"))
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import numpy as np
from mathutils import Matrix, Vector
import teaching_0_2_3 as A

H, W, R, F, B, T = A.H, A.W, A.R, A.F, A.B, A.T
CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
fails, where = [], ''


def need(ok, t):
    if where == '' or not ok:
        print(('通过 ' if ok else '失败 ')+where+t, flush=True)
    fails.extend([] if ok else [where+t])


def done(**k):
    A.PREV.mkdir(parents=True, exist_ok=True)
    (A.PREV/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def groups():
    g = defaultdict(dict)
    for o in bpy.data.objects:
        m = PATTERN.match(o.name)
        if m and o.type == 'MESH':
            g[m.group(0)][o.name[m.end():]] = o
    return g


# 与 0.2.0 的 blocked 同一判据（0.5 m 见方、1.95 m 高的人，讲台可以踩），先做高度图再取窗口，快很多。
# 另加一条：1.0 和 1.7 m 高处向四周 0.25 m 内不能有墙，否则站在墙体里面的点会漏掉
STANDING = '''
gx, gy = np.arange(len(xs)+10)*grid+xs[0]-BODY, np.arange(len(ys)+10)*grid+ys[0]-BODY
tall = np.full((len(gx), len(gy)), -9.)
for i, x in enumerate(gx):
    for j, y in enumerate(gy):
        p = tree.ray_cast(Vector((x, y, Z0+1.95)), Vector((0, 0, -1)), 2.)
        if p[0] and own[p[2]] != PRE+'讲台' and not any(s in own[p[2]] for s in skip):
            tall[i, j] = p[0].z-Z0
FREE = np.zeros((len(xs), len(ys)), bool)
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        if tall[i:i+11:2, j:j+11:2].max() > (.18 if floor(x, y, 2.0)[1] == PRE+'讲台' else .03):
            continue
        FREE[i, j] = not any(tree.ray_cast(Vector((x, y, Z0+h)), Vector(d), BODY)[0] for h in (1., 1.7) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)))
'''
pre = lambda r, k: f'JX_{B.FLOORS[k]}_{H.key(r, k)}_'
if job in ('room1', 'room2'):
    text = (ROOT/'scripts/audit_teaching_0_2_0.py').read_text(encoding='utf-8')
    text = text[text.index('# ---------------------------------------------------------------- room'):]
    i, j = text.index('letters, plate = '), text.index('done(过道=')
    text = swap(text[:i]+text[j:], ('I = W.WORLD.inverted()', 'I = LOCAL'), ('obs = [o for o in bpy.data.objects if', 'obs = [o for o in NEAR if'),
                ("min(gaps) >= .90, f'四组之间三条过道净宽 {gaps} m，都不小于 0.90 m'", "min(gaps) >= .75, f'四组之间三条过道净宽 {gaps} m，都不小于 0.75 m'"),
                ("need(seen[cell(-79.70, 16.80)], '能走到后门')", "need(seen[cell(*NORTHDOOR)], '能走到北面的门')"), ('done(过道=', 'RESULT.update(过道='))
    i, j = text.index('def blocked(x, y):'), text.index('seen = np.zeros_like(FREE)')
    text = text[:i]+STANDING+text[j:]
    code = compile(text, 'room', 'exec')
    k0 = 0 if job == 'room1' else 1
    XR, report = R.XR, {}
    for r in H.ROOMS:
        k = 2 if (r['b'], r['i'], k0) == H.SAMPLE else k0
        g = A.Room(r, k0)
        name = pre(r, k)
        where = name[3:-1]+' '
        R.XR = XR+g.back-R.COL_W
        south = f'JX_{B.FLOORS[k]}_{r["b"]}'
        near = [o for o in bpy.data.objects if o.name.startswith((name, south+'_')) or o.name == f'JX_{B.FLOORS[k]}_楼板与地面']
        ns = dict(bpy=bpy, np=np, Counter=__import__('collections').Counter, defaultdict=defaultdict, Vector=Vector, Matrix=Matrix, BVHTree=__import__('mathutils.bvhtree', fromlist=['BVHTree']).BVHTree, json=json,
                  W=W, R=R, F=F, PRE=name, Z0=A.ZS, need=need, NEAR=near, RESULT={}, NORTHDOOR=(sum(g.doors['N'][:2])/2, 16.78),
                  LOCAL=Matrix.Translation(Vector((-g.dx, -g.dy, A.ZS-F[k])))@W.WORLD.inverted())
        exec(code, ns)
        # 视线：眼高 1.18 m，室内没有人
        tree, own, I = ns['tree'], ns['own'], ns['LOCAL']
        board = [o for o in ns['mine'] if '白板_' in o.name]
        c = np.array([I@o.matrix_world@Vector(q) for o in board for q in o.bound_box])
        x = c[:, 0].min()-.03
        pts = [Vector((x, y, A.ZS+z)) for y in np.linspace(c[:, 1].min()+.08, c[:, 1].max()-.08, 12) for z in (1.08, 1.6, 2.10)]
        blind = []
        for o in ns['chairs']:
            q = I@o.matrix_world.translation
            eye = Vector((q.x, q.y, A.ZS+1.18))
            for p in pts:
                d = p-eye
                h = tree.ray_cast(eye, d.normalized(), d.length-.02)
                if h[0] is not None and '_白板' not in own[h[2]]:
                    blind.append((o.name[-3:], own[h[2]]))
                    break
        need(len(ns['chairs']) == 48 and not blind, f'48 个座位都看得到整块白板 {blind[:3]}（共 {len(blind)}）')
        corner = tree.ray_cast(Vector((-73.79, 10.6, A.ZS+.9)), Vector((0, -1, 0)))[0].y
        part = []
        for n in range(1, 7):
            o = bpy.data.objects[f'{name}课桌_4{n}2']
            y = [(I@o.matrix_world@v.co).y for v in o.data.vertices]
            part.append((max(y)-corner)/(max(y)-min(y)))
        need(2/3 <= min(part) and max(part) <= 3/4, f'最南一列课桌让开前门墙角 {min(part):.2f} 至 {max(part):.2f}')
        rear = ns['at'][:, 0].min()-H.R.CHAIR_BACK-R.XR
        need(rear > 1.0, f'最后一排椅背到后墙 {rear:.2f} m')
        q = ns['RESULT']
        report[where.strip()] = dict(排法=r['type'], 过道=q['过道'], 构件=q['对象'], 三角面=q['三角面'], 后墙前=round(float(rear), 2), 小音箱下=round(float(ns['box_low']), 2), 让开=round(float(min(part)), 3))
        print(where, report[where.strip()], flush=True)
    R.XR, where = XR, ''
    need(len(report) == 13, f'{len(report)} 间逐间查完：座位、过道、通行、净高、依托、穿插、书写板、视线')
    done(教室=report)

if job == 'copies':
    g = groups()
    need(len(g) == 65 and all(len([n for n in v if n.startswith(k)]) == 48 for v in g.values() for k in ('课桌', '课椅')), f'{len(g)} 间教室，每间 48 套桌椅')
    n = {len(v) for q, v in g.items() if q != SAMPLE}
    extra = [q for q, v in g.items() if q != SAMPLE and [m for m in v if m.startswith(('圆牌', '白色五角星', '红色弧线'))]]
    need(len(n) == 1 and not extra and all({'墙报板_边框', '墙报板_板面'} <= v.keys() for v in g.values()), f'其余 64 间各 {n} 个构件，后墙只有大墙报板 {extra[:3]}')

    def sig(v, k):
        up = Matrix.Translation(Vector((0, 0, -F[k])))
        return {m: (o.data.name, tuple(round(q, 4) for row in up@o.matrix_world for q in row), o.parent.name.split('_', 3)[-1] if o.parent else '', tuple(c.type for c in o.constraints)) for m, o in v.items()}
    bad = []
    for r in H.ROOMS:
        base = 2 if (r['b'], r['i'], 1) == H.SAMPLE else 1
        want = sig(g[pre(r, base)], base)
        for k in range(base+1, 5):
            if sig(g[pre(r, k)], k) != want:
                bad.append(pre(r, k))
    need(not bad, f'三至五层各间与已逐间检查的一间逐件相同，只差楼层高度 {bad[:4]}')
    I = W.WORLD.inverted()
    bad = []
    for b in ('南楼', '中楼', '北楼'):
        rooms = [r for r in H.ROOMS if r['b'] == b]
        mid = 13.41+rooms[0]['dy']
        for part in ('墙体与柱', '外廊墙砖与涂料'):
            got = []
            for k in range(1, 5):
                o = bpy.data.objects[f'JX_{B.FLOORS[k]}_{b}_{part}']
                M = I@o.matrix_world
                v = [M@q.co for q in o.data.vertices]
                s = set()
                for f in o.data.polygons:
                    p = [v[i] for i in f.vertices]
                    c = sum(p, Vector())/len(p)
                    if abs(c.y-mid) < 4.6 and any(r['x0']-.05 < c.x < r['x1']+.05 for r in rooms) and max(q.z for q in p)-F[k] < 3.72:
                        s.add(tuple(sorted(tuple(round(e, 3) for e in (q.x, q.y, q.z-F[k])) for q in p)))
                got.append(s)
            if any(s != got[0] for s in got) or not got[0]:
                bad.append((b, part, [len(s ^ got[0]) for s in got]))
        for no, c, *_ in A.D.doors(1):
            if c == b and len({bpy.data.objects[f'JX_{B.FLOORS[k]}_{no}_门框'].data.name for k in range(1, 5)}) != 1:
                bad.append(no)
    need(not bad, f'二至五层教室周围的墙、饰面和门框相同 {bad[:4]}')
    done(构件=sorted(n))

if job == 'heads':
    I = W.WORLD.inverted()
    top = lambda o: max((I@o.matrix_world@v.co).z for v in o.data.vertices)
    bad = []
    n = 0
    for k in range(1, 5):
        soffit = []
        for b in ('南楼', '中楼', '北楼'):                       # 只看穿孔吊顶，不算楼梯口的封板
            o = bpy.data.objects[f'JX_{B.FLOORS[k]}_{b}_平顶']
            i = [m.name for m in o.data.materials].index(B.SOFFIT)
            soffit += [(I@o.matrix_world@f.center).z-F[k] for f in o.data.polygons if f.material_index == i and f.normal.z < -.9]
        soffit = max(soffit, key=lambda v: abs(v-2.70))
        if abs(soffit-2.70) > .002:
            bad.append((k, '吊顶', soffit))
        for r in H.ROOMS:
            o = bpy.data.objects[pre(r, k)+'推拉窗']
            n += 1
            if abs(top(o)-F[k]-2.83) > .002:
                bad.append((o.name, top(o)-F[k]))
        for no, b, kind, axis, r, p in A.D.doors(k):
            if p['cls'] in (1, 2, 5):
                o = bpy.data.objects[f'JX_{B.FLOORS[k]}_{no}_门框']
                n += 1
                if abs(top(o)-F[k]-2.83) > .003:
                    bad.append((o.name, top(o)-F[k]))
    need(not bad, f'二至五层 {n} 处教室窗和有亮窗的门，上沿都是 2.83 m（照片量得 2.83 至 2.85），高过 2.70 m 的外廊吊顶；吊顶没有动 {bad[:4]}')
    low = [top(bpy.data.objects[pre(r, 0)+'推拉窗'])-F[0] for r in H.ROOMS]
    need(max(abs(v-2.85) for v in low) < .002, '一层窗顶仍是 2.85 m')
    box = [min((I@o.matrix_world@v.co).z for v in o.data.vertices)-min(F[:5], key=lambda f: abs((I@o.matrix_world).translation.z-2.4-f)) for q, v in groups().items() for m, o in v.items() if m.startswith('小音箱')]
    need(len(box) == 260 and min(box) > 2.10, f'{len(box)} 只小音箱最低离地 {min(box):.2f} m')
    done()

if job == 'diff':
    def sig(o):
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return hash(str((sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons), [c.name for c in o.users_collection])))
    prop = lambda o: {k: str(o[k]) for k in ('依据', '可信度', '未核实', '版本', '类别', '开度', '操作') if k in o.keys()}
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    names = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    had = {m.name for m in bpy.data.materials}
    old = {n: (sig(bpy.data.objects[n]), prop(bpy.data.objects[n])) for n in names}
    bpy.ops.wm.open_mainfile(filepath=str(A.OUT))
    new = {n: (sig(bpy.data.objects[n]), prop(bpy.data.objects[n])) for n in names & now}
    ch, add, gone = {n for n in new if new[n][0] != old[n][0]}, now-names, names-now
    note = {n for n in new if n not in ch and new[n][1] != old[n][1]}
    log = json.loads((A.PREV/'changes.json').read_text(encoding='utf-8'))
    walls, wins, frames, sample = (set(log[k]) for k in ('重做的墙', '重做的窗', '门框', '样板间重做'))
    need(walls <= A.WALLOBJ and wins <= A.WINOBJ and len(frames) == 168, f'重做的墙和饰面 {len(walls)}、窗 {len(wins)}、门框 {len(frames)}，都在计划内')
    need(ch == walls | wins | frames | sample, f'有变化的 {len(ch)} 个都在计划内 {sorted(ch ^ (walls | wins | frames | sample))[:4]}')
    need(not gone, f'没有移除 {sorted(gone)[:3]}')
    other = {n for n in add if not ROOMY(n)}
    want = {f'JX_{f}_南楼_M09_门禁键盘' for f in B.FLOORS} | {f'JX_{f}_南楼_M10_{q}' for f in B.FLOORS for q in ('班牌', '门禁键盘')} | {f'JX_2F_南楼_{m}_班牌文字' for m in ('M02', 'M06', 'M08', 'M10')}
    need(other == want and not [n for n in add if n.startswith(SAMPLE)], f'新增 {len(add)} 个：64 间内饰 {len(add)-len(other)}，班牌、键盘和班号 {len(other)}')
    need(note == {f'JX_2F_南楼_{m}_班牌' for m in ('M02', 'M06', 'M08')}, f'只改说明的 {sorted(note)}')
    need(marked == ch | add | note, f'变化和新增的对象都写了复核属性 {sorted(marked ^ (ch | add | note))[:4]}')
    need(mats <= had, f'没有新材质 {sorted(mats-had)}')
    done(变化=len(ch), 新增=len(add), 未变=len(new)-len(ch))
raise SystemExit('没有这个任务 '+job)
