"""教学楼 0.1.0 的检查。各任务互不依赖，可两个进程并行。单体和全校文件都能用，全校里连同 STREAM、行政楼和地面一起查。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_1_0.py -- 任务 [输出目录]
  mesh   网格封闭、无零面积面、属性齐全、贴图内嵌
  walk   每层外廊、长廊、门厅和房间的地面没有空洞；各楼梯、大台阶、室外斜梯、连桥逐级走通；净高
  rail   临空边栏杆连续，楼梯护栏间距
  doors  每樘门 13 档开合，不碰墙、柱、栏杆
  faces  朝向相同又看得见的重合面
"""
from collections import Counter, defaultdict
import json
import re
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from stream_v6 import TURN
import teaching_0_1_0 as B
import teaching_plan as T
from teaching_plan import CX, EW, F, S0, S1

args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
OUT = Path(args[1]).resolve() if len(args) > 1 else ROOT/'previews/Teaching_0_1_0'
OUT.mkdir(parents=True, exist_ok=True)
M = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
I = M.inverted()
campus = any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects)
fails = []


def need(ok, text):
    print(('通过 ' if ok else '失败 ')+text, flush=True)
    if not ok:
        fails.append(text)


def save(**k):
    (OUT/f'audit_{job}{"_campus" if campus else ""}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')


BOX = (-95, 1.5, 0, 112, -2, 27)


def soup(pick, box=BOX):
    """局部坐标的面，只取附近的对象。"""
    V, P, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.polygons or o.hide_render and not o.name.startswith('JX_') or not pick(o):
            continue
        A = I@o.matrix_world
        b = np.array([A@Vector(c) for c in o.bound_box])
        if (b.min(0) > (box[1], box[3], box[5])).any() or (b.max(0) < (box[0], box[2], box[4])).any():
            continue
        n = len(o.data.vertices)
        c = np.empty(n*3)
        o.data.vertices.foreach_get('co', c)
        a = np.array(A)
        k = len(V)
        V += (c.reshape(-1, 3)@a[:3, :3].T+a[:3, 3]).tolist()
        for f in o.data.polygons:
            P.append([k+i for i in f.vertices])
            own.append(o.name)
    return V, P, own


def tree_of(pick):
    V, P, own = soup(pick)
    return BVHTree.FromPolygons(V, P), own


leafy = lambda n: '门扇' in n
DOWN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))

if job == 'mesh':
    import bmesh
    bad, seen = [], set()
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('JX_')]
    for o in obs:
        for k in ('依据', '可信度', '未核实', '版本'):
            if not o.get(k):
                bad.append(f'{o.name} 缺 {k}')
        if o.data.name in seen:
            continue
        seen.add(o.data.name)
        b = bmesh.new()
        b.from_mesh(o.data)
        if any(not e.is_manifold for e in b.edges):
            bad.append(f'{o.name} 不封闭')
        if any(f.calc_area() < 1e-8 for f in b.faces):
            bad.append(f'{o.name} 零面积面')
        b.free()
        if not o.data.uv_layers or any(m is None for m in o.data.materials):
            bad.append(f'{o.name} 缺 UV 或材质')
    need(not bad, f'{len(obs)} 个对象、{len(seen)} 份网格封闭、无零面积面、属性齐全 {bad[:6]}')
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for g in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in g if d.library]
    need(not lost and not linked, f'贴图内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    need(not dup, f'没有重复材质 {dup[:4]}')
    save(对象=len(obs), 面=sum(len(o.data.polygons) for o in obs))

if job == 'walk':
    tree, own = tree_of(lambda o: not leafy(o.name) and ('门框' not in o.name or '门槛' in o.name))      # 门按打开算，门槛要留下

    def h(x, y, z, reach=99.):
        p, n, i, d = tree.ray_cast(Vector((x, y, z)), DOWN, reach)
        return p.z if p else None
    totals, low = {}, []
    for k in range(5):
        wells = [T.well(s) for n, s in T.STAIRS.items()]      # 梯段另外逐级走查
        rim = B.polygons(k, .30 if k else 0.)                  # 栏板和白框占去边上一条，由 rail 检查
        g = B.Grid(k, wells+rim)
        inwell = g.mask(wells) | ~g.mask(rim)
        miss, n = [], 0
        for name, m in (('外廊', g.out & ~inwell), ('房间', g.room)):
            for a, b, c, d in g.rects(m):
                for x in np.arange(a+.04, b-.03, .31) if b-a > .12 else ():
                    for y in np.arange(c+.04, d-.03, .31) if d-c > .12 else ():
                        p = tree.ray_cast(Vector((x, y, F[k]+1.5)), DOWN)
                        q = p[0].z if p[0] else None
                        n += 1
                        if q is not None and ('栏杆' in own[p[2]] or '北楼南侧平台' in own[p[2]] or q-F[k] > .5 and any(v in own[p[2]] for v in ('边梁与白框', '井架'))):      # 落在栏杆、白框侧板、斜柱或呼梯盒上
                            continue
                        if q is None or abs(q-F[k]) > .02:
                            miss.append((name, round(float(x), 2), round(float(y), 2), None if q is None else round(q-F[k], 3)))
                        elif name == '外廊' and n % 3 == 0:
                            r = tree.ray_cast(Vector((x, y, F[k]+.3)), UP)
                            if r[0] is not None and r[0].z-F[k] < 2.55:
                                low.append((k+1, round(float(x), 2), round(float(y), 2), round(r[0].z-F[k], 2), own[r[2]]))
        totals[f'{k+1}层'] = n
        odd = Counter((q[0], q[3]) for q in miss)
        need(not miss, f'{k+1} 层 {n} 个测点标高都是 {F[k]+25.6:.2f}，没有空洞 {miss[:6]}（共 {len(miss)}，{odd.most_common(4)}）')
    # 楼梯间里起步跑下方允许净高变小
    real = [q for q in low if not any(T.well(s)[0]-.3 < q[1] < T.well(s)[1]+.3 and T.well(s)[2]-.3 < q[2] < T.well(s)[3]+1.6 for s in T.STAIRS.values())]
    need(not real, f'外廊和长廊净高都在 2.55 m 以上 {real[:5]}（共 {len(real)}；楼梯下方另有 {len(low)-len(real)} 点较低）')

    def path(name, pts, steps_, zs, over=1.7, limit=.171, head=2.0):
        """沿平面折线走，记录每一级。zs：首尾标高。"""
        z, rec, tight = zs[0], [], 9.
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = np.hypot(x1-x0, y1-y0)
            for t in np.arange(.0037, L, .02)/L:                     # 错开，避免正好落在踢面上
                x, y = x0+(x1-x0)*t, y0+(y1-y0)*t
                q = h(x, y, z+over, over+1.)
                if q is None:
                    need(False, f'{name} 在 ({x:.2f}, {y:.2f}) 踏空')
                    return
                u = tree.ray_cast(Vector((x, y, q+.05)), UP, 4.)
                if u[0] is not None:
                    tight = min(tight, u[0].z-q)
                rec.append(q)
                z = q
        d = np.diff(rec)
        n = int((np.abs(d) > .03).sum())
        ok = n == steps_ and np.abs(d).max() < limit and abs(rec[0]-zs[0]) < .03 and abs(rec[-1]-zs[1]) < .03 and tight >= head
        need(ok, f'{name} {n} 级（应 {steps_}），单步最大 {np.abs(d).max():.3f} m，{rec[0]+25.6:.2f} → {rec[-1]+25.6:.2f}，最小净高 {"开敞" if tight > 8 else round(tight, 2)}')
        report.append((name, n, round(float(np.abs(d).max()), 3), round(float(tight), 2)))
    report = []
    for name, s in T.STAIRS.items():
        for k in range(5 if s.get('roof') else 4):
            n = 14 if k == 0 else 13
            w = s['way']
            e = s['start']+w*(n-1)*B.TREAD
            m = (e+s['end'])/2
            for f in (.3, .7):
                a, b = (q[0]+(q[1]-q[0])*f for q in (s['up'], s['back']))
                path(f'{name} {k+1}→{k+2}层', [(a, s['start']-w*.35), (a, m), (b, m), (b, s['start']-w*.35)], 2*n, (F[k], F[k+1]))
    for y in (21.2, 24.4, 27.6):
        path(f'南院大台阶 y={y}', [(-20.6, y), (-32.05, y)], 28, (F[0], F[1]))
    path('大台阶顶 → 南楼二层北外廊', [(-31.6, 24.), (-31.6, 18.8)], 0, (F[1], F[1]))
    path('南楼二层南外廊 → 31.05 平台', [(-21, 7.5), (-21, 5.3 if not campus else 1.)], 0, (F[1], F[1]))
    path('南楼北侧平台', [(-64, 18.8), (-64, 22.5)], 0, (F[1], F[1]))
    path('北楼南侧平台', [(-55, 88.5), (-55, 83.2)], 0, (F[1], F[1]))
    path('北楼北侧平台', [(-60, 100.), (-60, 106.)], 0, (F[1], F[1]))
    for x in (-11.4, -11.9):
        path(f'室外斜梯 四层 → 三层 x={x}', [(x, 69.), (x, 80.)], 26, (F[3], F[2]))
    path('长廊四层 → 南组阳台', [(-14., 67.5), (-11.7, 67.5)], 0, (F[3], F[3]))
    path('长廊三层 → 北组阳台', [(-14., 82.5), (-11.7, 82.5)], 0, (F[2], F[2]))
    for k in (2, 3, 4):
        n = B.RISERS[k][0]
        x1 = .6 if campus else -.35
        zt = T.DECKS[k]
        path(f'北桥 教学楼{k+1}层 → STREAM {k}层', [(-14.2, 46.98), (x1, 46.98)], n, (F[k], zt))
        if k < 4:
            path(f'南桥 教学楼{k+1}层 → STREAM {k}层', [(-14.2, 23.6), (-10.95, 23.6), (-.9, 18.93), (x1, 18.93)], n, (F[k], zt))
    save(测点=totals, 路线=report, 楼梯下低净高=len(low))

if job == 'rail':
    tree, own = tree_of(lambda o: True)
    HS = (.16, .35, .60, .85, 1.05)
    out = {}

    def drop(x, y, z):
        p = tree.ray_cast(Vector((x, y, z+.4)), DOWN)
        return p[0] is None or p[0].z < z-.6

    def line(name, pts, z0, inward, back=.75, reach=1.25, step=.05, z1=None, always=False):
        """沿边线每 5 cm 查一次：外侧落差大于 0.6 m 时，从里向外的水平射线要在五个高度都被挡住。"""
        gaps, n = [], 0
        if not campus and name == '2层 南楼南':                  # 31.05 平台在行政楼单体里，单独打开时不算
            for a, b in ((-92.29, -29.56), (-13.49, EW[0])):
                line('2层 南楼南 ', [(a, S0), (b, S0)], z0, inward)
            return
        (xa, ya), (xb, yb) = pts
        L = float(np.hypot(xb-xa, yb-ya))
        nx, ny = inward
        for t in np.arange(.0937, L-.08, step)/L:                  # 端头 9 cm 由相邻一边负责
            x, y = xa+(xb-xa)*t, ya+(yb-ya)*t
            z = z0+((z1 if z1 is not None else z0)-z0)*t
            if not always and not drop(x-nx*.45, y-ny*.45, z):
                continue
            n += 1
            for q in HS:
                if tree.ray_cast(Vector((x+nx*back, y+ny*back, z+q)), Vector((-nx, -ny, 0)), reach)[0] is None:
                    gaps.append((round(float(x), 2), round(float(y), 2), q))
                    break
        out[name] = n
        need(not gaps, f'{name} 临空 {n*step:.1f} m，栏杆连续 {gaps[:5]}（共 {len(gaps)}）')
    for k in range(1, 5):
        for name, axis, plane, o, a, b in T.EDGES:
            p = [(a, plane), (b, plane)] if axis == 'x' else [(plane, a), (plane, b)]
            line(f'{k+1}层 {name}', p, F[k], (0, -o) if axis == 'x' else (-o, 0))
    for n, r in (('南楼北侧平台', T.DECK_S), ('北楼南侧平台', T.DECK_N), ('北楼北侧平台', T.DECK_NN)):
        c = np.mean(r, 0)
        for a, b in zip(r, r[1:]+r[:1]):
            d = np.array(b)-a
            m = np.array((-d[1], d[0]))/np.hypot(*d)
            if m@(c-a) < 0:
                m = -m
            if abs(a[1]-b[1]) < 1e-6 and a[1] in (T.S1, T.N0, T.N1):
                continue                                      # 与楼相接的一边
            line(f'{n} {np.round(a, 1).tolist()}', [tuple(a), tuple(b)], F[1], tuple(m))
    y0, y1 = T.STAIR_Y
    line('大台阶顶平台西缘', [(T.LAND_W, S1), (T.LAND_W, y1)], F[1], (1, 0))
    line('大台阶顶平台北缘', [(T.LAND_W, y1+.1), (-30.95, y1+.1)], F[1], (0, -1))
    r = (F[1]-F[0])/28
    for nm, y, s in (('北', y1, -1), ('南', y0, 1)):
        line(f'大台阶第二跑{nm}侧', [(-26.45, y), (-30.92, y)], F[0]+13*r, (0, s), z1=F[1])
        line(f'大台阶第一跑{nm}侧', [(-22.6, y), (-24.97, y)], F[0]+4*r, (0, s), z1=F[0]+12*r)
    for (a, b, ks), g in ((T.BALCONY['北组'], 'N'), (T.BALCONY['南组'], 'S')):
        for k in ks:
            line(f'阳台{g} {k+1}层 东缘', [(T.BALCONY_X, a+.05), (T.BALCONY_X, b-.05)], F[k], (-1, 0))
            if not (g == 'N' and k == 2):
                line(f'阳台{g} {k+1}层 南缘', [(-12.38, a), (T.BALCONY_X-.05, a)], F[k], (0, 1))
            if not (g == 'S' and k == 3):
                line(f'阳台{g} {k+1}层 北缘', [(-12.38, b), (T.BALCONY_X-.05, b)], F[k], (0, -1))
    line('室外斜梯外侧下跑', [(T.BALCONY_X, 78.40), (T.BALCONY_X, 75.15)], F[2]+.15, (-1, 0), z1=F[2]+13*.15)
    line('室外斜梯外侧上跑', [(T.BALCONY_X, 74.3), (T.BALCONY_X, 71.05)], F[2]+14*.15, (-1, 0), z1=F[3])
    N, Q = T.BRIDGE_N, T.BRIDGE_S
    for k in (2, 3, 4):
        z = T.DECKS[k]
        sides = [('北桥北', (T.BX0, N[1]), (T.BX1, N[1]), -1), ('北桥南', (T.BX0, N[0]), (T.BX1, N[0]), 1)]
        if k < 4:
            sides += [('南桥北', (T.BX0, Q[0][0]), (T.BX1, Q[1][0]), -1), ('南桥南', (T.BX0, Q[0][1]), (T.BX1, Q[1][1]), 1)]
        for nm, a, b, s in sides:
            line(f'{nm} {k}层', [a, b], z, (0, s))
            n, tr = B.RISERS[k]
            e = T.BX0-.02-(n-1)*tr
            line(f'{nm} {k}层 台阶段', [(e, a[1]), (T.BX0, a[1])], F[k], (0, s), z1=z)
            line(f'{nm} {k}层 门前段', [(EW[2]+.02, a[1]), (e, a[1])], F[k], (0, s))
    # 楼梯竖杆净空和上层护栏
    for name, s in T.STAIRS.items():
        c = (s['up'][1]-.04) if s['up'][0] < s['back'][0] else (s['up'][0]+.04)
        w = 0.
        for k in range(1, 4):
            hit = []
            for y in np.arange(s['start']+s['way']*.12, s['start']+s['way']*3.4, s['way']*.005):
                t = (y-s['start'])*s['way']
                z = F[k]+.15+t/.30*.15+.62
                p = tree.ray_cast(Vector((c-.03, y, z)), Vector((1, 0, 0)), .06)
                hit.append(p[0] is not None)
            run = best = 0
            for v in hit:
                run = 0 if v else run+1
                best = max(best, run)
            w = max(w, best*.005)
        need(w <= .111, f'{name} 竖杆净空最大 {w:.3f} m')
    save(测点=out)

if job == 'doors':
    near = lambda o: not (o.type == 'MESH' and ('门扇' in o.name and o.name.startswith('JX_')))
    V, P, own = soup(near)
    tree = BVHTree.FromPolygons(V, P)
    hits, n, leaves = defaultdict(set), 0, 0
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('JX_', 'ST_2F_西桥门', 'ST_3F_西桥门', 'ST_4F_西桥门')) and '门扇' in o.name]
    others = defaultdict(list)
    for o in obs:
        others[o.name.rsplit('_', 1)[0]].append(o)
    for o in obs:
        base = I@o.matrix_world
        frame = o.animation_data.drivers[0].driver.variables[0].targets[0].id
        expr = o.animation_data.drivers[0].driver.expression
        angle = float(re.search(r'([+-]\d+\.\d+)\*min', expr).group(1))
        co = [v.co.copy() for v in o.data.vertices]
        faces = [list(f.vertices) for f in o.data.polygons]
        leaves += 1
        for i in range(13):
            A = base@Matrix.Rotation(angle*i/12, 4, 'Z')
            t = BVHTree.FromPolygons([A@c for c in co], faces)
            n += 1
            for a, b in t.overlap(tree):
                if own[b] not in (frame.name, o.name) and not own[b].startswith(o.name):
                    hits[o.name].add((i, own[b]))
    show = [(k, sorted(v)[:3]) for k, v in list(hits.items())[:8]]
    need(leaves and not hits, f'{leaves} 扇门 13 档共 {n} 个位置不碰墙、柱、栏杆 {show}（共 {len(hits)}）')
    save(门扇=leaves, 位置=n, 碰撞={k: sorted(v) for k, v in hits.items()})

if job == 'faces':
    V, P, own = soup(lambda o: True)
    A = np.array(V)
    tree = BVHTree.FromPolygons(V, P)
    nor = np.zeros((len(P), 3))
    cen = np.zeros((len(P), 3))
    for i, f in enumerate(P):
        q = A[f]
        m = np.zeros(3)
        for j in range(1, len(f)-1):
            m += np.cross(q[j]-q[0], q[j+1]-q[0])
        nor[i], cen[i] = m/(np.linalg.norm(m) or 1), q.mean(0)
    new = [i for i, n in enumerate(own) if n.startswith('JX_') and '镂空砖' not in n]
    out, hidden = {}, 0
    for i in new:
        c, n = Vector(cen[i]), Vector(nor[i])
        for p, m, j, d in tree.find_nearest_range(c, .0006):
            if j != i and nor[j]@nor[i] > .9995 and abs((p-c).dot(n)) < .0005:
                q = tree.ray_cast(c+n*.004, n)
                if q[0] is not None and any(Vector(nor[k]).dot(n) > .01 for _, _, k, _ in tree.find_nearest_range(q[0], .0004)):
                    hidden += 1
                    break
                k = tuple(sorted((own[i], own[j])))
                e = out.setdefault(k, [0, tuple(round(v, 2) for v in c), tuple(np.round(nor[i], 1))])
                e[0] += 1
                break
    for k, v in sorted(out.items(), key=lambda t: -t[1][0])[:30]:
        print('  重合', v[0], k, v[1:])
    t = sum(v[0] for v in out.values())
    need(t == 0, f'{len(new)} 个面，朝向相同又看得见的重合面 {t} 处，埋在实体里的 {hidden} 处')
    save(面数=len(new), 埋藏=hidden, 重合=[[*k, *v] for k, v in out.items()])

print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
if fails and 'soft' not in args:
    raise SystemExit(1)
