"""食堂体育馆 0.3.0 的检查。各任务互不依赖，可两个进程并行。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_canteen_0_3_0.py -- 任务 [输出目录]
  mesh faces walk rail indoor room entry   沿用 0.2.1 的检查；路线加上场馆、跑道、四层。walk 和 rail 要用全校文件
  float    新做的零件都碰得到别的零件，没有悬空的
  halls    球场、球台、看台、球架互不相碰，也不碰柱子和墙；四层洞口有栏杆
  leak     从各房间往四面八方看，没有墙缝；玻璃算挡住
  photo    照片里读出的点和模型的点比，机位用反算结果
  diff     与 0.2.1 比，只有计划内的对象变化。只对单体跑
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
import canteen_0_3_0 as N
import canteen_halls_0_3_0 as H
import canteen_plan as C
import canteen_rooms_0_2_0 as R

for q in (R.H1, R.H2):
    q['tops'] = (C.F1, C.F2, C.F3, C.F4)
F3, F4, ZT = C.F3, C.F4, H.ZT
ROUTES = {
    '三层西北楼梯到健身房': (F3, [(28.3, -63.1), (31.2, -63.1), (33.3, -64.6), (33.3, -80.0), (27.0, -80.0)]),
    '跑道到南走道和西南楼梯': (F3, [(33.3, -70), (33.3, -119.9), (30.9, -119.9), (30.9, -123.7), (28.2, -123.7)]),
    '跑道到两间办公室': (F3, [(33.3, -99.1), (27.0, -99.1)]),
    '跑道到南边办公室': (F3, [(33.3, -112.0), (27.0, -112.0)]),
    '三层过厅到风雨操场到南走道': (F3, [(33.3, -64.6), (60.6, -64.6), (60.6, -72), (63.0, -78), (63.0, -112), (61.85, -114), (61.85, -119.9), (70, -119.9)]),
    '过厅西边的门进风雨操场': (F3, [(40.7, -64.6), (40.7, -72)]),
    '南走道到更衣室': (F3, [(44, -119.9), (38.95, -119.9), (38.95, -124)]),
    '四层西北楼梯到乒乓球室到西南楼梯': (F4, [(28.3, -63.1), (31.5, -63.1), (32.6, -66), (30.2, -69.5), (30.2, -117), (32.05, -119.5), (32.05, -123.7), (28.2, -123.7)]),
    '四层过厅': (F4, [(33.3, -64.8), (72, -64.8)]),
    '门厅到羽毛球馆西边': (ZT, [(31.5, -129.5), (32.85, -129.5), (32.85, -134.0), (30.4, -136), (30.4, -162)]),
    '门厅到羽毛球馆东边': (ZT, [(46, -129.5), (48.65, -129.5), (48.65, -134.0), (55.1, -134.6), (55.1, -150)]),
    '门厅上女更衣室': (ZT, [(49.5, -126.9), (52.0, -126.9), (52.0, -131.4), (53.6, -131.4), (53.6, -126.9), (54.8, -126.9)])}
f21 = ROOT/'scripts/audit_canteen_0_2_1.py'
if job in ('mesh', 'faces', 'walk', 'rail', 'indoor', 'room', 'entry'):
    t = f21.read_text(encoding='utf-8')
    subs = [("'previews/Canteen_0_2_1'", "'previews/Canteen_0_3_0'", 2),
            ("INDOOR = {\\n    '一层北入口到窗口'", "INDOOR = {\\n    **HALLS, '一层北入口到窗口'", 1),
            ("(\"'CC_红色楼梯', \", \"'CC_红色楼梯', 'CC_食堂北走道_', \", 1),", "(\"'CC_红色楼梯', \", \"'CC_红色楼梯', 'CC_食堂北走道_', \", 1), (\"'_桌椅_' not in o.name or o.name.endswith(('_001', '_060', '_120'))\", \"not ('_桌椅_' in o.name or '_球台_' in o.name or '_挡板_' in o.name) or o.name.endswith(('_001', '_060', '_120', '_01', '_12'))\", 1),", 1)]
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    HALLS = ROUTES
    exec(compile(t, 'audit_canteen_0_2_1.py', 'exec'), {**globals(), '__file__': str(f21)})
    raise SystemExit(0)

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = Path(args[1]).resolve() if len(args) > 1 else ROOT/'previews/Canteen_0_3_0'
OUT.mkdir(parents=True, exist_ok=True)
fails, info = [], {}


def need(ok, text):
    print(('通过 ' if ok else '失败 ')+text, flush=True)
    if not ok:
        fails.append(text)


def inverse():
    from campus_0_3_0 import I
    return I


def world(o, I):
    v = np.empty(len(o.data.vertices)*3)
    o.data.vertices.foreach_get('co', v)
    A = np.array(I@o.matrix_world)
    return v.reshape(-1, 3)@A[:3, :3].T+A[:3, 3]


if job == 'diff':
    def sig():
        out = {}
        for o in bpy.data.objects:
            if o.type == 'MESH':
                v = np.empty(len(o.data.vertices)*3)
                o.data.vertices.foreach_get('co', v)
                out[o.name] = (len(o.data.polygons), [round(c, 4) for r in o.matrix_world for c in r], hash(np.round(v, 4).tobytes()), tuple(m.name for m in o.data.materials))
        return out
    new, marked = sig(), {o.name for o in bpy.data.objects if N.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(N.BASE))
    old = sig()
    ch = {k for k in old if k in new and new[k] != old[k]}
    gone, added = sorted(old.keys()-new.keys()), new.keys()-old.keys()
    need(not gone, f'0.2.1 的 {len(old)} 个对象一个不少 {gone[:4]}')
    odd = [k for k in added if not k.startswith(('SG_2F_羽毛球馆_', 'SG_2F_门厅_', 'SG_3F_', 'SG_4F_'))]
    need(not odd, f'新增 {len(added)} 个，都是场馆和三、四层的 {odd[:4]}')
    need(ch == set(N.WANT), f'只改了计划内的 {len(ch)} 个，其余 {len(old)-len(ch)} 个逐项相同 {sorted(ch ^ set(N.WANT))}')
    need(marked == ch | added, f'复核属性与实际改动一致 {sorted(marked ^ (ch | added))[:4]}')
elif job == 'float':
    I = inverse()
    V, F, comp, name = [], [], [], []
    base = 0
    seen = set()
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('SG_') or '_桌椅_' in o.name:
            continue
        if o.data.users > 1 and ('_挡板_' in o.name or '_球台_' in o.name):
            if o.data.name in seen:
                continue
            seen.add(o.data.name)
        w = world(o, I)
        m = o.data
        idx = np.empty(len(m.edges)*2, int)
        m.edges.foreach_get('vertices', idx)
        lab = np.arange(len(w))                               # 连通块：反复取最小标号
        a, b = idx.reshape(-1, 2).T
        while True:
            lo = np.minimum(lab[a], lab[b])
            n = lab.copy()
            np.minimum.at(n, a, lo)
            np.minimum.at(n, b, lo)
            n = n[n]
            if (n == lab).all():
                break
            lab = n
        _, lab = np.unique(lab, return_inverse=True)
        k = len(name)
        name += [o.name]*(lab.max()+1)
        V.append(w)
        for p in m.polygons:
            F.append([base+i for i in p.vertices])
            comp.append(k+lab[p.vertices[0]])
        info.setdefault('v', []).append(k+lab)
        base += len(w)
    V, vc = np.vstack(V), np.concatenate(info.pop('v'))
    tree = BVHTree.FromPolygons(V.tolist(), F)
    root = list(range(len(name)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    new = {i for i, n in enumerate(name) if n.startswith(('SG_2F_羽毛球馆_', 'SG_2F_门厅_', 'SG_3F_', 'SG_4F_'))}
    order = np.argsort(vc, kind='stable')
    cut = np.searchsorted(vc[order], np.arange(len(name)+1))
    for i in sorted(new):
        vs = order[cut[i]:cut[i+1]]
        lo, hi = V[vs].min(0), V[vs].max(0)
        for j in vs[:: max(1, len(vs)//40)]:
            for _, _, f, _ in tree.find_nearest_range(Vector(V[j]), .02):
                p, q = find(i), find(comp[f])
                if p != q:
                    root[p] = q
    from collections import Counter
    size = Counter(find(i) for i in range(len(name)))
    walls = find(next(i for i, n in enumerate(name) if n == 'SG_3F_风雨操场_墙体'))
    lost = [i for i in new if find(i) != find(walls) and size[find(i)] < 400]
    where = sorted({(name[i], tuple(V[order[cut[i]:cut[i+1]]].mean(0).round(2).tolist())) for i in lost})
    need(not lost, f'{len(new)} 个新零件都碰得到别的零件，悬空 {len(lost)} 个 {where[:12]}')
    info['悬空'] = [str(q) for q in where]
elif job == 'halls':
    I = inverse()
    objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('SG_')}

    def tree_of(pick, box):
        x0, x1, y0, y1, z0, z1 = box
        V, P, own = [], [], []
        for n, o in objs.items():
            if not pick(n):
                continue
            w = world(o, I)
            if (w.max(0) < (x0, y0, z0)).any() or (w.min(0) > (x1, y1, z1)).any():
                continue
            k = len(V)
            V += w.tolist()
            for p in o.data.polygons:
                P.append([k+i for i in p.vertices])
                own.append(n)
        return BVHTree.FromPolygons(V, P), own
    move = ('_球台_', '_挡板_', '_羽毛球网_', '_篮球架_', '_看台_', '_小看台_', '_排球网')
    things = [n for n in objs if any(k in n for k in move) and n.startswith(('SG_2F_羽毛球馆', 'SG_3F_', 'SG_4F_'))]
    boxes = {}
    for n in things:
        w = world(objs[n], I)
        boxes[n] = (w.min(0), w.max(0))
    hit = [(a, b) for i, a in enumerate(things) for b in things[:i] if (boxes[a][0] < boxes[b][1]-.01).all() and (boxes[b][0] < boxes[a][1]-.01).all()]
    need(not hit, f'{len(things)} 件球台、球网、球架、看台互不相碰 {hit[:4]}')
    still, own = tree_of(lambda n: not any(k in n for k in move) and not n.endswith(('地板', '地胶', '场线', '地面', '跑道', '楼板')), (19, 75, -184, -60, 3, 18))
    bad = []
    for n in things:
        w = world(objs[n], I)
        for p in w[:: max(1, len(w)//300)]:
            q = still.find_nearest(Vector(p), .012)
            if q[0] is not None and '_小看台_' not in n and '_看台_' not in n:
                bad.append((n, own[q[2]], [round(float(c), 2) for c in p]))
                break
    need(not bad, f'它们都不碰墙、柱子和门 {bad[:4]}')
    free = []
    for x in H.COURT_X:
        for y in H.COURT_NET:
            for u, v in H.INNER_COLS:
                c = H.clad(v)
                if x-.05 < u+c and u-c < x+H.COURT[0]+.05 and y-6.75 < v+c and v-c < y+6.75:
                    free.append((x, y, u, v))
    need(not free, f'{len(H.COURT_X)*len(H.COURT_NET)} 片羽毛球场的线都不压柱子 {free}')
    n = sum('_球台_' in k for k in objs)
    need(n == 22, f'乒乓球台 {n} 张')
    need(not [k for k in objs if '网球网' in k], '风雨操场没有网球网，只有线')
    need('SG_3F_风雨操场_排球网' in objs, '排球网有')
    allt, own = tree_of(lambda n: True, (19, 38, -128, -60, 13, 16))
    miss = []
    for q, (x0, x1, y0, y1) in ((R.H1, H.WELL1), (R.H2, H.WELL2)):          # 四层楼梯洞东边、朝下的一跑上方
        a, b = q['first']
        for y in np.arange(a+.1, b-.05, .06):
            if allt.ray_cast(Vector((x1+.6, y, F4+1.07)), Vector((-1, 0, 0)), .75)[0] is None and allt.ray_cast(Vector((x1+.6, y, F4+1.09)), Vector((-1, 0, 0)), .75)[0] is None:
                miss.append((round(x1, 1), round(float(y), 2)))
    need(not miss, f'四层两个楼梯洞的临空边有栏杆 {miss[:3]}')
elif job == 'leak':
    I = inverse()
    V, P, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('SG_') or '_桌椅_' in o.name:
            continue
        k = len(V)
        V += world(o, I).tolist()
        P += [[k+i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, P)
    n = 12000                                                 # 球面上均匀的方向
    i = np.arange(n)+.5
    t, h = np.pi*(1+5**.5)*i, 1-2*i/n
    D = np.stack([np.cos(t)*np.sqrt(1-h*h), np.sin(t)*np.sqrt(1-h*h), h], 1)
    SPOT = {'羽毛球馆': [(30, -140, 5), (52, -150, 6), (30, -175, 5), (55, -169, 5), (68, -160, 9), (40, -160, 12)], '门厅': [(33, -129.5, 5), (45, -130.5, 6), (53, -127, 4.8), (52, -131.5, 6.5)],
            '风雨操场': [(42, -73, 11), (70, -73, 12), (56, -93, 16), (42, -113, 11), (70, -110, 17)], '三层': [(33.6, -75, 10.8), (33.6, -112, 10.8), (24, -75, 10.8), (24, -99, 10.8), (24, -112, 10.8), (45, -64.6, 10.8), (31, -64.6, 10.8), (60, -119.9, 10.8), (24, -119.9, 10.8), (35, -125, 10.8), (31, -124, 10.8), (42, -125, 10.8), (51, -125, 10.8), (59, -125, 10.8), (68, -66, 10.8)],
            '四层': [(24, -80, 15), (34, -110, 15), (34, -120, 15), (33, -64.6, 15), (60, -64.6, 15), (72.5, -63, 15), (28.3, -63, 15), (28.3, -123.8, 15), (33, -125, 15)]}
    for k, L in SPOT.items():
        out = []
        for p in L:
            q = Vector(p)
            out += [(p, tuple((np.array(p)+d*10).round(1).tolist())) for d in D if tree.ray_cast(q, Vector(d))[0] is None]
        need(not out, f'{k} {len(L)} 处各 {n} 个方向，没有从墙缝漏出去的（玻璃算挡住） {len(out)} {out[:: max(1, len(out)//8)][:9]}')
elif job == 'photo':
    from math import cos, sin
    from preview_canteen_0_3_0 import POSE
    E, Wp, g = H.EAST_P, H.WEST_P, H.GRID
    cx = H.COURT_X
    cy = H.COURT_NET[0]
    PTS = {'PhotoArena': [('大屏左上', (59.6, H.HYS+.37, H.SCREEN[3]), (537.5, 246.7)), ('大屏右下', (51.6, H.HYS+.37, H.SCREEN[2]), (678.4, 328.6)), ('东门左上', (63.95, H.HYS, F3+2.08), (461.1, 362)), ('东门右', (61.1, H.HYS, F3+.1), (511.1, 396.5)),
                          ('西门左上', (41.2, H.HYS, F3+2.08), (862.1, 362)), ('西门右', (38.4, H.HYS, F3+.1), (912.9, 396.5)), ('西片边线端线角', (52.95, -75.13, F3), (960, 613)), ('东片边线端线角', (58.17, -75.13, F3), (135, 613.5)), ('木板顶', (55.3, H.HYS, H.WOOD_TOP), (613, 321.5)),
                          *[(f'东壁柱 {k}', (E['front'], g[k]+a, H.BEAM_Z), uv) for k, a, uv in (('T', 2.6, (18.6, 118.6)), ('T', 0, (78.6, 142)), ('S', 2.6, (151.4, 174.9)), ('S', 0, (190, 189.4)), ('R', 2.6, (236.6, 211.4)), ('R', 0, (261.4, 220.6)))],
                          *[(f'西壁柱 {k}', (Wp['front'], g[k]+a, H.BEAM_Z), uv) for k, a, uv in (('T', 2.6, (1186, 118)), ('T', 0, (1127, 142.4)), ('S', 2.6, (1057, 175.6)), ('S', 0, (1021, 190)), ('R', 2.6, (977, 212)), ('R', 0, (951, 221)))]],
           'PhotoGymW': [('球场西北角', (cx[1], cy+6.7, ZT), (1038, 522)), ('后发球线', (cx[1], cy+5.94, ZT), (950, 510)), ('短线东端', (cx[1]+6.1, cy+1.98, ZT), (187, 587)), ('中线起点', (cx[1]+3.05, cy+1.98, ZT), (510, 505)), ('网柱西', (cx[1], cy, ZT), (580, 447)), ('第二片西北角', (cx[0], cy+6.7, ZT), (1053, 443)),
                         ('F2 柱', (29.4, C.Y['F']+.4, ZT+7), (402, 252)), ('F3 柱', (37.4, C.Y['F']+.4, ZT+7), (250, 240)), ('高窗右下', (20.8, -142.55, 10.25), (843, 263)), ('高窗左下', (20.8, -145.4, 10.25), (788, 266))],
           'PhotoGymE': [('短线西端', (cx[2], cy+1.98, ZT), (952.5, 649)), ('中线', (cx[2]+3.05, cy+1.98, ZT), (507.5, 560.5)), ('短线东端', (cx[2]+5.64, cy+1.98, ZT), (262.5, 513.5)), ('南短线中', (cx[2]+3.05, cy-1.98, ZT), (792.5, 498.5)), ('网柱东', (cx[2]+6.1, cy, ZT), (424, 481.5)),
                         ('篮板', (H.HOOP_S[0], H.HOOP_S[1]+1.18, ZT+3.45), (811, 285)), ('看台缺口', (71.4, -150.45, ZT), (212.5, 385)), ('东风道南端', (74.1-H.REACH, -164.18, H.DUCT), (532.5, 258.5))]}
    allr = []
    for k, L in PTS.items():
        x, y, z, a, b, c, f = POSE[k]
        fw = np.array([cos(b)*cos(a), cos(b)*sin(a), sin(b)])
        rt = np.cross(fw, [0, 0, 1])
        rt /= np.linalg.norm(rt)
        up = np.cross(rt, fw)
        rt, up = rt*cos(c)+up*sin(c), up*cos(c)-rt*sin(c)
        rows = []
        for n, p, uv in L:
            d = np.array(p)-(x, y, z)
            w = d@fw
            q = (605.5+f*(d@rt)/w, 340.5-f*(d@up)/w)
            e = float(np.hypot(q[0]-uv[0], q[1]-uv[1]))
            rows.append((n, round(e, 1), round(e*w/f, 2)))
        allr += [r[2] for r in rows]
        info[k] = rows
        print(k, rows, flush=True)
    need(np.median(allr) < .35 and max(allr) < 1.3, f'{len(allr)} 个点折合到实物，偏差中位 {np.median(allr):.2f} m，最大 {max(allr):.2f} m')
else:
    raise SystemExit('没有这个任务 '+job)
(OUT/f'audit_{job}.json').write_text(json.dumps(dict(失败=fails, **info), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
if fails:
    raise SystemExit(1)
