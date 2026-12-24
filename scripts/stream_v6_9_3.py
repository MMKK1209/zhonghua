"""V6.9.3. South platform at 34.60 as on the drawings, its planters, rails and missing columns, and both stairs up to it.

blender -b ... -P scripts/stream_v6_9_3.py -- [dry]

Incremental: reads STREAM V6.9.2, writes STREAM V6.9.3 only. The campus file has its own number, see campus_0_1_1.py.
Building frame, metres, z = 0 at 25.60 m. Plans are read with x = .46+(px-394.5)*.0733, y = -3.33-(py-1263.5)*.0733.
Agreed with the user on 2026-12-24: the open east end of the platform stays as it is until the footbridge is built.
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_v6_9_2 as base
from stream_v6_8_1 import path, read, unfold
from stream_v6_8_7 import ROOT, reproject
from tidy_v6_9 import empty_slots

OLD, NEW = 'V6_9_2', 'V6_9_3'
OUT = ROOT/'previews'/NEW
TAG = base.TAG = 'V6.9.3 复核'                                  # the helpers below write this tag
Build, Old, cuts = base.Build, base.Old, base.cuts
WHITE, PLASTER, BACK, RED, SEAM = base.WHITE, base.PLASTER, 'ST_涂料_石膏_背衬', base.RED, base.SEAM
STONE, PAVING, FIELD = 'ST_石材_南立面_浅灰花岗岩', base.PAVING, 'ST_水磨石_烟灰水磨石'
STEEL, SLOT, FOOT, CONCRETE = 'ST_金属_南立面_拉丝不锈钢', 'ST_专项_内凹阴缝', base.DARK, 'ST_混凝土_主楼板'
SOIL = 'ST_专项_花槽种植土'
PLAN1, PLAN2 = '一层平面 references/zhzx_yuhua_stream.jpg', '二层平面 references/stream_68.jpg'
ELEV = base.ELEV
P39, P53, P15 = (f'实景 references/{n}.jpg' for n in ('stream_39', 'stream_53', 'ref_15'))
GAP = .010

# ---------------------------------------------------------------- levels
DECK, ROOM, UNDER = 9.00, 9.15, 8.46                          # 34.600, 34.750 inside, soffit as before
HANG, PANEL, CURB, RAIL, EARTH = 8.00, .88, .45, 1.20, .38    # fascia foot 33.60, then heights above the walking line
FOOT_W, LAND_W = 5.45, 7.302                                  # west stair: 31.050 and 32.902
GROUND, LAND_E = 4.00, 6.50                                   # entry stair: 29.600 and half way

# ---------------------------------------------------------------- plan lines
WX0, WX1 = -3.68, 1.45                                        # west stair between its planters
OUT_W, OUT_E, OUT_S, OUT_N = -4.69, 2.44, -5.55, 6.40         # outer faces
WALL, KERB = .22, .12                                         # outer wall and inner upstand of the planters
IN_S, IN_N = -4.55, 5.45                                      # walking side of the planters
TOP_W, TREAD_W = -5.42, .30
RUN_W = (TOP_W-10*TREAD_W, -10.50)                            # landing between these lines
END_W = RUN_W[1]-11*TREAD_W                                   # last riser, on the edge of the 31.05 platform
RISE_W = (DECK-LAND_W)/11, (LAND_W-FOOT_W)/12
START_E, TREAD_E, LAST_E, TOP_E = 28.78, .28, 34.41, 38.61    # entry stair, risers at START+k*TREAD and LAST+k*TREAD
RISE_E = (DECK-GROUND)/32
EY0, EY1 = -5.85, -3.66                                       # outer faces of its side panels
SIDE = .14
NOTCH_X, NOTCH_Y, HEAD_X = 30.14, -3.63, 38.73                # opening in the platform
BX0, BX1, BY = 38.56, 43.05, -6.40                            # red balcony
EAST = 77.83
COLUMNS_LOW = [(-3.52, 4.44), (-3.52, -3.33), (-3.52, -9.62), (.46, -9.62)]
COLUMNS_DECK = [.46, 10.06, 19.66, 29.26, 38.86, 48.46, 58.06]
COLUMN_Y = 4.44


def chain(points):
    """Piecewise linear function through (s, z), constant outside."""
    points = sorted(points)

    def f(s):
        if s <= points[0][0]:
            return points[0][1]
        for (a, u), (b, v) in zip(points, points[1:]):
            if s <= b:
                return u+(v-u)*(s-a)/(b-a)
        return points[-1][1]
    f.marks = [p[0] for p in points]
    return f


def shifted(f, dz, low=None):
    """f + dz, not below low; new corners where the limit starts."""
    marks = set(f.marks)
    if low is not None:
        m = sorted(f.marks)
        for a, b in zip(m, m[1:]):
            u, v = f(a)+dz-low, f(b)+dz-low
            if u*v < 0:
                marks.add(a+(b-a)*u/(u-v))
    g = (lambda s: f(s)+dz) if low is None else (lambda s: max(low, f(s)+dz))
    g.marks = sorted(marks)
    return g


# walking lines through the nosings
_s = RISE_W[0]/TREAD_W, RISE_W[1]/TREAD_W
WEST = chain([(TOP_W, DECK), (TOP_W-(DECK-LAND_W)/_s[0], LAND_W), (RUN_W[1], LAND_W), (RUN_W[1]-(LAND_W-FOOT_W)/_s[1], FOOT_W)])
_e = RISE_E/TREAD_E
ENTRY = chain([(START_E-TREAD_E, GROUND), (START_E+15*TREAD_E, LAND_E), (LAST_E-TREAD_E, LAND_E), (TOP_E, DECK)])


def sweep(P, mat, axis, c0, c1, s0, s1, low, high, step=None, gap=0.):
    """Body along x or y between two heights that may be functions of the way, split at their corners.
    With step the body becomes boards with open joints."""
    f, g = [z if callable(z) else chain([(s0, z)]) for z in (low, high)]
    marks = cuts(s0, s1, step) if step else [s0, s1]
    n = 0
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        a, b = a+(gap/2 if i else 0), b-(gap/2 if i < len(marks)-2 else 0)
        inner = sorted(m for m in {*f.marks, *g.marks} if a+.004 < m < b-.004)
        for u, v in zip([a]+inner, inner+[b]):
            ring = [(u, c0), (v, c0), (v, c1), (u, c1)]
            if axis == 'y':
                ring = [(q, p) for p, q in ring]
            k = 0 if axis == 'x' else 1
            e = (v-u)*1e-7
            safe = lambda h: (lambda x, y: h(min(max((x, y)[k], u+e), v-e)))
            P.slab(mat, ring, safe(f), safe(g))
            n += 1
    return n


def wall(P, axis, outer, inward, s0, s1, line, mat=WHITE, low=None, step=1.22):
    """Planter's outer wall: boards outside, plain inside, flat cap. inward is +1 or -1."""
    a, b, c = outer, outer+.04*inward, outer+WALL*inward
    hang = HANG-DECK
    foot = shifted(line, hang, low)
    sweep(P, mat, axis, *sorted((a, b)), s0, s1, foot, shifted(line, PANEL-.04), step, GAP)
    sweep(P, PLASTER, axis, *sorted((b, c)), s0, s1, shifted(foot, .015), shifted(line, PANEL-.04))
    sweep(P, mat, axis, *sorted((a, c)), s0, s1, shifted(line, PANEL-.04), shifted(line, PANEL), step*2, .004)


def materials(log):
    m = bpy.data.materials.new(SOIL)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (.045, .030, .020, 1)
    b.inputs['Roughness'].default_value = .97
    m.diffuse_color = (.12, .085, .06, 1)
    m['依据'], m['未核实'] = f'{P39} 花槽内有土和绿篱', '颜色为推定；绿篱按用户规则暂不建模'
    log['materials'].append(SOIL)


def rename(o):
    o['旧名'] = o['旧名'].replace('GEO-V6.9.2 ', 'GEO-V6.9.3 ')
    return o


def make(P, *a, **k):
    return rename(base.make(P, *a, **k))


def stretch(name, test, log, note):
    """Carry the foot of wall panels down to the lower platform."""
    o = Old(name)
    k = o.find(test)
    inv = o.o.matrix_world.inverted()
    down = inv.to_3x3()@Vector((0, 0, DECK-ROOM))
    n = 0
    for v in o.m.vertices:
        if int(o.part[v.index]) in k and abs(o.p[v.index][2]-ROOM) < .003:
            v.co += down
            n += 1
    reproject(o.m)
    o.m.calc_loop_triangles()
    unfold(o.m)
    o.m.update()
    o.note(note)
    log['stretched'].append([name, len(k), n])


# ---------------------------------------------------------------- platform
def platform(log):
    name = 'ST_外立面_南立面10_架空平台_压顶与柱脚'
    o = Old(name)
    k = o.find(lambda lo, hi, m: hi[2] > 8.83)
    o.drop(k)
    o.note('平台板、挡板、压顶和栏杆拆出重做，柱、梁、筒灯不变')
    log['platform'].append(['old parts removed', len(k)])

    P = Build()                                               # slab, soffit as before, 0.54 m
    for x0, x1, y0, y1 in ((OUT_W+WALL, -.15, TOP_W, OUT_N-WALL), (-.18, OUT_E-WALL, TOP_W, 6.25), (OUT_E-WALL, NOTCH_X-WALL, OUT_S+WALL, 6.25),
                           (NOTCH_X-WALL, TOP_E, NOTCH_Y+WALL, 6.25), (TOP_E, BX1-.17, BY+.17, 6.25), (BX1-.17, EAST, OUT_S+WALL, 6.25)):
        P.box(WHITE, x0, x1, y0, y1, UNDER, DECK-.045)
        P.box(SEAM, x0, x1, y0, y1, DECK-.045, DECK-.030)
    n = 0
    for x0, x1, y0, y1 in ((WX0, -.02, TOP_W, IN_N), (-.02, WX1, TOP_W, 6.25), (WX1, 29.08, IN_S, 6.25), (29.08, HEAD_X, -2.72, 6.25),
                           (TOP_E, HEAD_X, EY0, NOTCH_Y), (HEAD_X, BX1-.17, BY+.17, OUT_S+WALL), (HEAD_X, BX1, OUT_S+WALL, 6.25), (BX1, EAST, IN_S, 6.25), (58.2, 77.7, 6.25, 10.64)):
        n += P.tiles(PAVING, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0, TOP_W), (1, 0), 1.2, .6, DECK-.030, DECK, .004)
    P.box(PAVING, 61.31, 64.435, 10.64, 10.78, DECK-.030, ROOM)   # step at the east doors
    make(P, 'ST_外立面_南平台_楼板与铺地', 'ST_外立面', (36, 0, 9), '标高 34.600 按二层平面和南立面，轮廓按二层平面',
         '铺地材料与分格沿用三层露台石材，为推定。平面在花槽内侧另有约 0.63 m 宽的带地漏排水带，未建。东侧门口一级 0.15 m 的做法为推定', f'{PLAN2}；{ELEV}')
    log['platform'].append(['tiles', n])

    name = 'ST_2F_主楼板与留洞'                                 # main slab: the open recesses lie at the platform level
    o = Old(name)
    k = o.find(lambda lo, hi, m: abs(lo[1]-6.25) < .002 and 16.4 < hi[1] < 16.7, 3)
    o.drop(k)
    o.note('南端三块板改见「ST_2F_主楼板_南侧分块」，两处室外门前地面降到 34.60')
    P = Build()
    for x0, x1, y0, y1 in ((.1, 39.05, 6.25, 16.614), (39.05, 48.2, 9.38, 16.614), (48.2, 58.1, 6.25, 16.614), (58.1, 70.897, 10.78, 16.614),
                           (70.897, 77.351, 10.78, 16.488), (77.351, 77.7, 10.78, 16.614)):
        P.box(CONCRETE, x0, x1, y0, y1, 8.79, ROOM)
    for x0, x1, y1 in ((39.05, 48.2, 9.38), (58.1, 77.7, 10.78)):
        P.box(CONCRETE, x0, x1, 6.25, y1, 8.79, DECK-.030)
    make(P, 'ST_2F_主楼板_南侧分块', 'ST_2F', (39, 11, 9), '室内标高不变，两处门前按平台 34.60', '门前地面与平台同高为推定，平面在此没有台阶线', PLAN2)
    P = Build()
    P.box(FIELD, 39.05, 48.2, 6.25, 9.35, DECK-.030, DECK)
    P.box(PAVING, 39.05, 48.2, 9.35, 9.38, DECK-.030, ROOM)
    base.refill('ST_2F_南侧外梯平台_地面', P, '随平台降到 34.60，门口做一级 0.15 m 石材踢面')
    o = bpy.data.objects['ST_2F_南侧外梯平台_地面']
    o['依据'], o['可信度'], o['未核实'] = f'{PLAN2}；{ELEV}', '平台标高有图', '门口一级 0.15 m 的做法为推定'

    white = lambda lo, hi, m: m == WHITE and abs(lo[2]-ROOM) < .003 and lo[1] < 10.7
    for n in ('ST_外立面_南立面04_平台内退窗墙', 'ST_外立面_南立面02_门厅固定窗与侧墙', 'ST_外立面_东南退台_门侧固定窗与上亮', 'ST_2F_南立面墙角封口'):
        stretch(n, white, log, '墙脚随平台下延 0.15 m')
    stretch('ST_外立面_南立面_07_斜挑厅_红框圆柱及屋顶栏板', lambda lo, hi, m: abs(lo[2]-ROOM) < .003 and hi[2] > 12.9 and lo[0] > 19, log, '方柱下延 0.15 m 落到平台')

    for side in '西东':                                         # brick band of the gables passes under the platform where no wall stands on it
        name = f'ST_外立面_{side}山墙_深窗洞与灰砖'
        o = Old(name)
        k = o.find(lambda lo, hi, m: m == base.BRICK and lo[1] < 2.1 and abs(hi[2]-ROOM) < .003 and hi[1] > 59, 1)
        lo, hi = o.box[k[0]]
        end = float(min(q[1] for q, r in o.box.values() if abs(q[2]-ROOM) < .003 and r[1]-q[1] > 5))
        o.trim(set(k), [((0, end, 0), (0, -1, 0))])
        o.note('平台下的一段墙顶降低，改见「山墙_平台下端」')
        P = Build()
        P.box(base.BRICK, lo[0], hi[0], lo[1], end, lo[2], DECK-.035)
        make(P, f'ST_外立面_{side}山墙_平台下端', 'ST_外立面', tuple(base.local(o.o.matrix_world.translation)), '沿用原墙', '无', '原山墙，墙顶随平台降到铺地以下')
        log['gables'].append([name, end, [round(float(v), 3) for v in (*lo, *hi)]])

    name = 'ST_外立面_南立面06_转梯_休息台与扶手'
    o = Old(name)
    k = o.find(lambda lo, hi, m: m == STONE and abs(hi[2]-9.311) < .003, 1) + o.find(lambda lo, hi, m: m == STONE and abs(hi[2]-9.471) < .003, 1)
    first, second = (o.p[o.part == i] for i in k)
    step = first.mean(0)-second.mean(0)
    P = Build()
    q = [Vector(v)+Vector(step) for v in first]
    low, high = (sorted((v for v in q if (v.z > sum(p.z for p in q)/8) == up), key=lambda v: (v.x, v.y)) for up in (False, True))
    order = [0, 1, 3, 2]
    low, high = [[r[i] for i in order] for r in (low, high)]
    top = max(v.z for v in high)
    P.hexa(STONE, [(v.x, v.y, DECK-.02) for v in low], [(v.x, v.y, top) for v in high])
    make(P, 'ST_外立面_转梯_底部加级', 'ST_外立面', tuple(sum((v for v in q), Vector())/8), '尺寸和坡度沿用原梯', '平台降低后补的一级，现场级数未核实', f'{PLAN2}；沿用原转梯')
    log['turning stair'].append([round(top, 3), round(top-DECK, 3)])


# ---------------------------------------------------------------- planters and rails
def tube(P, pts, r=.025, sides=10):
    P.tube(STEEL, pts, r, sides)


def balusters(P, route, z0, z1, step=.12):
    """Square bars and stouter posts along a plan route. z0, z1: functions of (x, y)."""
    n = 0
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        a, b = Vector((ax, ay)), Vector((bx, by))
        size = (b-a).length
        d = (b-a)/size
        k = max(1, round(size/step))
        for i in range(k+1):
            p = a+d*(size*i/k)
            h = .019 if i % 10 == 0 or i == k else .008
            if i == 0 and n:
                continue
            P.box(STEEL, p.x-h, p.x+h, p.y-h, p.y+h, z0(p.x, p.y)-.02, z1(p.x, p.y)-.012)
            n += 1
    return n


def guard(P, route, line):
    """Handrail, lower rail and bars on the planter's inner upstand. line: walking height as a function of (x, y)."""
    pts = [route[0]]
    for a, b in zip(route, route[1:]):
        if abs(a[0]-b[0]) < 1e-6:                             # corners of the stair line
            lo, hi = sorted((a[1], b[1]))
            pts += [(a[0], m) for m in sorted(WEST.marks, reverse=b[1] < a[1]) if lo+.05 < m < hi-.05]
        pts.append(b)
    for h, r in ((RAIL-.025, .025), (CURB+.09, .012)):
        tube(P, [(x, y, line(x, y)+h) for x, y in pts], r)
    return balusters(P, route, lambda x, y: line(x, y)+CURB, lambda x, y: line(x, y)+RAIL-.025)


def planters(log):
    deck = chain([(0, DECK)])
    P = Build()
    # upstands on the walking side
    k0, k1 = DECK-.06, DECK+CURB
    P.box(STONE, WX0-KERB, WX0, TOP_W, IN_N+KERB, k0, k1)
    P.box(STONE, WX0, -.02, IN_N, IN_N+KERB, k0, k1)
    P.box(STONE, -.02-KERB, -.02, IN_N+KERB, 6.13, k0, k1)
    P.box(STONE, WX1, WX1+KERB, TOP_W, IN_S, k0, k1)
    P.box(STONE, WX1+KERB, 29.08, IN_S-KERB, IN_S, k0, k1)
    P.box(STONE, 29.08, 29.08+KERB, IN_S-KERB, -2.72, k0, k1)
    P.box(STONE, 29.08+KERB, HEAD_X, -2.72-KERB, -2.72, k0, k1)
    P.box(STONE, HEAD_X-KERB, HEAD_X, NOTCH_Y+WALL, -2.72-KERB, k0, k1)
    P.box(STONE, BX1, BX1+KERB, OUT_S+WALL, IN_S, k0, k1)
    P.box(STONE, BX1+KERB, EAST, IN_S-KERB, IN_S, k0, k1)
    # soil
    s0, s1 = DECK-.05, DECK+EARTH
    P.box(SOIL, OUT_W+WALL, WX0-KERB, TOP_W, OUT_N-WALL, s0, s1)
    P.box(SOIL, WX0-KERB, -.02-KERB, IN_N+KERB, OUT_N-WALL, s0, s1)
    P.box(SOIL, WX1+KERB, OUT_E-WALL, TOP_W, IN_S-KERB, s0, s1)
    P.box(SOIL, OUT_E-WALL, 29.08+KERB, OUT_S+WALL, IN_S-KERB, s0, s1)
    P.box(SOIL, 29.08+KERB, NOTCH_X-WALL, OUT_S+WALL, -2.72-KERB, s0, s1)
    P.box(SOIL, NOTCH_X-WALL, HEAD_X-KERB, NOTCH_Y+WALL, -2.72-KERB, s0, s1)
    P.box(SOIL, BX1+KERB, EAST-.10, OUT_S+WALL, IN_S-KERB, s0, s1)
    P.box(PLASTER, EAST-.10, EAST, OUT_S+WALL, IN_S-KERB, s0, k1)
    # outer walls
    wall(P, 'y', OUT_W, 1, TOP_W, OUT_N, deck)
    wall(P, 'x', OUT_N, -1, OUT_W+WALL, -.21, deck)
    wall(P, 'x', OUT_S, 1, OUT_E, NOTCH_X, deck)
    wall(P, 'y', NOTCH_X, -1, OUT_S+WALL, NOTCH_Y+WALL, deck)
    wall(P, 'x', NOTCH_Y, 1, NOTCH_X, HEAD_X, deck)
    wall(P, 'x', OUT_S, 1, BX1, EAST, deck)
    make(P, 'ST_外立面_南平台_挡板与花槽', 'ST_外立面', (36, -5, 9), '位置和 1.0 m 总宽按二层平面，挡板 33.60 至 35.48 按南立面量取，外观按实景',
         '花槽深度、内沿高度 0.45 m、板缝和压顶为推定。绿篱暂不建模，只留土面', f'{PLAN2}；{ELEV}；{P39}')
    # stair planters go down with the stair, see west()
    P = Build()
    line = lambda x, y: WEST(y) if y < TOP_W and x < 3 else DECK
    c = KERB/2
    n = guard(P, [(WX0-c, END_W+c), (WX0-c, IN_N+c), (-.27, IN_N+c)], line)
    n += guard(P, [(WX1+c, END_W+c), (WX1+c, IN_S-c), (29.08+c, IN_S-c), (29.08+c, -2.72-c), (HEAD_X-c, -2.72-c), (HEAD_X-c, NOTCH_Y+.03)], line)
    n += guard(P, [(BX1+c, OUT_S+WALL+.02), (BX1+c, IN_S-c), (EAST-.03, IN_S-c)], line)
    make(P, 'ST_外立面_南平台_不锈钢栏杆', 'ST_外立面', (36, -5, 9), '栏杆立在花槽内沿，外观按实景；平台处顶标高 35.800 按南立面',
         '立杆间距、断面和内沿固定为推定。东端接天桥处按用户 2026-12-24 决定不加护栏', f'{ELEV}；{P39}；{P15}')
    log['planters'].append(['bars', n])


def columns(log):
    P = Build()
    for x, y in COLUMNS_LOW:
        top = 6.86 if y < TOP_W else UNDER+.01
        h = .285
        P.box(BACK, x-h, x+h, y-h, y+h, -.02, top)
        P.box(FOOT, x-.30, x+.30, y-.30, y+.30, 0, .17)
        for z in (1.18, 2.42, 3.66, 4.90, 6.14, 7.38):
            if z < top-.3:
                P.box(FOOT, x-.29, x+.29, y-.29, y+.29, z, z+.02)
    make(P, 'ST_外立面_南平台_西侧补建柱', 'ST_外立面', (-2, -3, 4), '四根柱位按一层平面，断面沿用平台下原有柱', '饰面分缝沿用原有柱。柱脚落在 25.60，实际地面以全校模型为准', f'{PLAN1}；{P39}；{P15}')
    P = Build()
    for x in COLUMNS_DECK:
        h = .45
        P.box(BACK, x-h, x+h, COLUMN_Y-h, COLUMN_Y+h, DECK-.02, 13.30)
        for z in (10.50, 11.95):
            P.box(SLOT, x-h-.002, x+h+.002, COLUMN_Y-h-.002, COLUMN_Y+h+.002, z, z+.010)
    make(P, 'ST_外立面_南平台_台上柱', 'ST_外立面', (30, COLUMN_Y, 11), '七根柱位按二层平面，外观按实景，断面沿用红框下方柱 0.90 m', '断面和分缝为推定', f'{PLAN2}；{P39}')
    log['columns'].append([len(COLUMNS_LOW), len(COLUMNS_DECK)])


# ---------------------------------------------------------------- stairs
def west(log):
    P = Build()
    x0, x1 = OUT_W+WALL, OUT_E-WALL
    low, foot = shifted(WEST, -.45, FOOT_W-.20), FOOT_W-.20
    sweep(P, BACK, 'y', x0, x1, END_W, TOP_W, low, shifted(WEST, -.17))
    marks = cuts(WX0, WX1, 1.03)

    def tread(y0, y1, z):
        for i, (a, b) in enumerate(zip(marks, marks[1:])):
            P.box(STONE, a+(.0015 if i else 0), b-(.0015 if i < len(marks)-2 else 0), y0, y1, z-.20, z)
    tops = []
    for j in range(10):
        tread(TOP_W-(j+1)*TREAD_W, TOP_W-j*TREAD_W, DECK-(j+1)*RISE_W[0])
        tops.append(DECK-(j+1)*RISE_W[0])
    n = 2                                                     # landing in two rows
    for i in range(n):
        d = (RUN_W[0]-RUN_W[1])/n
        tread(RUN_W[1]+i*d+(.0015 if i else 0), RUN_W[1]+(i+1)*d, LAND_W)
    tops.append(LAND_W)
    for j in range(11):
        tread(RUN_W[1]-(j+1)*TREAD_W, RUN_W[1]-j*TREAD_W, LAND_W-(j+1)*RISE_W[1])
        tops.append(LAND_W-(j+1)*RISE_W[1])
    P.box(STONE, WX0, WX1, TOP_W-.012, TOP_W, DECK-.20, DECK)   # riser on the platform's edge
    # planters beside the stair
    for a, b, c, d, outer, inward in ((WX0-KERB, WX0, OUT_W+WALL, WX0-KERB, OUT_W, 1), (WX1, WX1+KERB, WX1+KERB, OUT_E-WALL, OUT_E, -1)):
        sweep(P, STONE, 'y', a, b, END_W, TOP_W, shifted(WEST, -.18), shifted(WEST, CURB))
        sweep(P, SOIL, 'y', c, d, END_W+KERB, TOP_W, shifted(WEST, -.18), shifted(WEST, EARTH))
        sweep(P, STONE, 'y', c, d, END_W, END_W+KERB, shifted(WEST, -.18), shifted(WEST, CURB))
        wall(P, 'y', outer, inward, END_W, TOP_W if outer < 0 else OUT_S+WALL, WEST, low=foot)
    wall(P, 'y', OUT_E, -1, OUT_S, OUT_S+WALL, chain([(0, DECK)]))
    # one handrail in the middle of each flight
    x = (WX0+WX1)/2
    for a, b in ((TOP_W+.10, RUN_W[0]-TREAD_W-.05), (RUN_W[1]+.10, END_W-.02)):
        pts = [y for y in [a]+[m for m in reversed(WEST.marks) if b+.08 < m < a-.08]+[b]]
        tube(P, [(x, y, WEST(y)+.95) for y in pts])
        k = max(2, round((a-b)/1.1))
        for i in range(k+1):
            y = a-.03+(b-a+.06)*i/k
            floor = next((t for y0, t in walk() if y >= y0), FOOT_W)
            P.box(STEEL, x-.02, x+.02, y-.02, y+.02, floor-.01, WEST(y)+.94)
            P.box(STEEL, x-.06, x+.06, y-.06, y+.06, floor, floor+.012)
    base.refill('ST_外立面_南立面11_西侧大阶梯_石材踏步', P, '按二层平面整座重做：31.050 起步，12+11 级，中间平台 32.902，两侧花槽')
    o = bpy.data.objects['ST_外立面_南立面11_西侧大阶梯_石材踏步']
    o['依据'] = f'{PLAN2}（31.050、32.902、34.600，踏步线 12+11）；{ELEV}；{P39}'
    o['可信度'] = '标高、级数、宽度和花槽位置有图，外观按实景'
    o['未核实'] = '花槽深度、挡板下沿折线、石材分块和扶手高度为推定。花槽在 31.05 平台上继续向南的水平段未建'
    log['west'].append(dict(treads=len(tops)+1, rise=[round(r, 4) for r in RISE_W], end=round(END_W, 3), width=WX1-WX0))


def walk():
    """(near edge y, level) of the west stair's treads from the top."""
    out = [(TOP_W, DECK)]
    out += [(TOP_W-(j+1)*TREAD_W, DECK-(j+1)*RISE_W[0]) for j in range(10)]
    out += [(RUN_W[1], LAND_W)]
    out += [(RUN_W[1]-(j+1)*TREAD_W, LAND_W-(j+1)*RISE_W[1]) for j in range(11)]
    return out


def entry(log):
    P = Build()
    y0, y1 = EY0+SIDE, EY1-SIDE
    sweep(P, BACK, 'x', y0, y1, START_E+.02, TOP_E, shifted(ENTRY, -.45, GROUND), shifted(ENTRY, -.17, GROUND+.004))
    for k in range(15):
        z = GROUND+(k+1)*RISE_E
        P.box(STONE, START_E+k*TREAD_E, START_E+(k+1)*TREAD_E, y0, y1, max(GROUND, z-.20), z)
    P.box(STONE, START_E+15*TREAD_E, LAST_E, y0, y1, LAND_E-.20, LAND_E)
    for k in range(15):
        z = LAND_E+(k+1)*RISE_E
        P.box(STONE, LAST_E+k*TREAD_E, LAST_E+(k+1)*TREAD_E, y0, y1, z-.20, z)
    P.box(STONE, TOP_E-.012, TOP_E, y0, y1, DECK-.20, DECK)
    foot, head = shifted(ENTRY, -.75, GROUND), shifted(ENTRY, 1.12)
    for a, b in ((EY0, EY0+SIDE), (EY1-SIDE, EY1)):
        for u, v in ((a, a+.03), (b-.03, b)):
            sweep(P, RED, 'x', u, v, START_E-.13, TOP_E, foot, head, 1.3, .006)
        sweep(P, SEAM, 'x', a+.03, b-.03, START_E-.13, TOP_E, shifted(foot, .02), shifted(head, -.02))
        for lo, hi in ((foot, shifted(foot, .02)), (shifted(head, -.02), head)):          # edges closed in red
            sweep(P, RED, 'x', a+.03, b-.03, START_E-.13, TOP_E, lo, hi)
        sweep(P, RED, 'x', a, b, START_E-.15, START_E-.13, foot, head)
        m = (a+b)/2
        pts = [START_E-.10]+[q for q in ENTRY.marks if START_E < q < TOP_E-.1]+[TOP_E]
        tube(P, [(x, m, ENTRY(x)+1.12+.058) for x in pts], .022)
        for i in range(10):
            x = START_E+.1+(TOP_E-START_E-.2)*i/9
            P.box(STEEL, x-.012, x+.012, m-.012, m+.012, ENTRY(x)+1.10, ENTRY(x)+1.165)
    # red balcony in front of the stair head
    top = DECK+1.12
    for axis, outer, inward, s0, s1 in (('x', BY, 1, BX0+.03, BX1-.03), ('y', BX0, 1, BY, EY0+SIDE-.004), ('y', BX1, -1, BY, OUT_S+WALL)):
        a, b = outer, outer+.03*inward                        # outer boards run to the corners, the rest stops behind them
        c, d = outer+.14*inward, outer+.17*inward
        first = s0 if axis == 'x' else BY+.17
        sweep(P, RED, axis, *sorted((a, b)), s0, s1, HANG, top, 1.5, .006)
        sweep(P, RED, axis, *sorted((c, d)), first, s1, HANG, top, 1.5, .006)
        sweep(P, SEAM, axis, *sorted((b, c)), first, s1-(.02 if axis == 'y' else 0), HANG+.02, top-.02)
        for z0, z1 in ((HANG, HANG+.02), (top-.02, top)):
            sweep(P, RED, axis, *sorted((b, c)), first, s1, z0, z1)
        if axis == 'y':
            sweep(P, RED, axis, *sorted((b, c)), s1-.02, s1, HANG+.02, top-.02)
    c = .085
    tube(P, [(BX0+c, EY0+SIDE, DECK+1.178), (BX0+c, BY+c, DECK+1.178), (BX1-c, BY+c, DECK+1.178), (BX1-c, OUT_S-.02, DECK+1.178)], .022)
    for x in cuts(BX0+.2, BX1-.2, 1.1):
        P.box(STEEL, x-.012, x+.012, BY+c-.012, BY+c+.012, top-.02, top+.045)
    base.refill('ST_外立面_南立面12_入口折跑_金属扶手与挂板', P, '仍为 32 级，每级 0.156 m，顶到 34.60，按平面收窄；并入梯口前的红色挡板')
    o = bpy.data.objects['ST_外立面_南立面12_入口折跑_金属扶手与挂板']
    o['依据'] = f'{PLAN1}、{PLAN2}（踏步线 16+16）；{ELEV}；{P53}'
    o['可信度'], o['未核实'] = '级数、位置和宽度有图，外观按实景', '挡板厚度、板缝和扶手支座为推定'
    log['entry'].append(dict(risers=32, rise=RISE_E, clear=round(y1-y0, 3)))


def build(dry=False):
    s = read('STREAM', OLD)
    old = {o.name for o in bpy.data.objects}
    for o in bpy.data.objects:                                # tags of this version only
        assert TAG not in o.keys(), o.name
    log = defaultdict(list)
    materials(log)
    platform(log)
    planters(log)
    columns(log)
    west(log)
    entry(log)
    bpy.context.view_layer.update()
    touched = [o for o in s.objects if o.type == 'MESH' and TAG in o.keys()]
    log['slots'] = empty_slots(touched)
    log['touched'] = sorted(o.name for o in touched)
    log['added'] = sorted({o.name for o in bpy.data.objects}-old)
    for k, v in log.items():
        print('LOG', k, v, flush=True)
    s.name = 'STREAM V6.9.3'
    s['版本'] = 'V6.9.3 | 南平台 34.60、花槽栏杆、补柱、西侧大楼梯和南入口楼梯'
    t = bpy.data.texts.new('关于模型 | V6.9.3')
    t.write('命名沿用 V6.9。改动对象带「V6.9.3 复核」属性，清单见 previews/V6_9_3。\n南平台和两座梯按一、二层平面与南立面改正，推定项写在各对象的「未核实」。\n')
    s.render.filepath = '//../../previews/V6_9_3/STREAM_custom.png'
    if dry:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=False, copy=True)
        return s, log
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'changes_STREAM.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    bpy.context.view_layer.update()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path('STREAM', NEW)), compress=True)
    print('SAVED STREAM', flush=True)
    return s, log


if __name__ == '__main__':
    assert bpy.app.background
    build('dry' in sys.argv)
