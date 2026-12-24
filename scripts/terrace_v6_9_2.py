"""V6.9.2, second part: the open terraces on the third and fourth floor of the south side. Called by stream_v6_9_2.py.

The turned red box had been closed with glass. Photographs show an open terrace: a red frame, a round dark column standing in
the line of a perforated white railing, a red ceiling, and a window wall behind. The south elevation dimensions the railings
(10.700 and 15.200, each 1.2 m above its floor) and draws window walls with two double doors on both floors.
Rail lines from the plans: stream_69 (518.3, 1202.3)-(686, 1278.3), stream_70 the same line, then back along the east side.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
import stream_v6_9_2 as main

Build, Old, make, refill, cuts = main.Build, main.Old, main.make, main.refill, main.cuts
WHITE, PLASTER, RED, SEAM, DARK, GLASS = main.WHITE, main.PLASTER, main.RED, main.SEAM, main.DARK, main.GLASS
PAVING, PAINT, MESH, GAP, TAG = main.PAVING, main.PAINT, main.MESH, main.GAP, main.TAG
BASE, SLOT, TILE = 'ST_石材_炭灰石材踢脚', 'ST_专项_内凹阴缝', 'ST_石材_灰色横贴墙砖'
FIELD, LAMP, LIGHT = 'ST_水磨石_中庭细粒地坪', 'ST_涂料_深灰铝型材', 'ST_专项_南立面_嵌入筒灯'
SHADE, LOWER = 'ST_专项_南立面_窗后遮光层', 'ST_涂料_石膏_背衬'


class Line:
    """Plan line with a normal that points into the terrace."""

    def __init__(self, a, b, inside):
        self.a, self.b = Vector(a), Vector(b)
        self.d = (self.b-self.a).normalized()
        self.n = Vector((-self.d.y, self.d.x))
        if (Vector(inside)-self.a).dot(self.n) < 0:
            self.n = -self.n

    def meet(self, off, other, off2=0.):
        p, q = self.a+self.n*off, other.a+other.n*off2
        k = self.d.x*other.d.y-self.d.y*other.d.x
        t = ((q-p).x*other.d.y-(q-p).y*other.d.x)/k
        return p+self.d*t


HEART = (17, 0)
FRONT = Line((8.54, -.30), (21.47, -6.37), HEART)
LEFT = Line((8.54, -.30), (11.03, 4.43), HEART)
RIGHT = Line((21.47, -6.37), (26.48, 4.43), HEART)
RAIL = Line((9.59, 1.28), (21.94, -4.32), HEART)              # towards the house
BACK = Line((8, 4.30), (28, 4.30), HEART)
SKIN, INSIDE = -.155, .17                                     # faces of the side walls, off the old outline
COLUMN, RADIUS = Vector((19.66, -3.34)), .47
BOTTOM, LEDGE, FLOOR, CEILING, SOFFIT, ROOF, TOP = 12.93, 13.22, 13.655, 17.15, 17.87, 18.15, 18.17
STEP = Vector((-1.75, 0, 4.5))                                # third floor doors to fourth floor doors
SOURCE = f'{main.ELEV}；三、四层平面 references/stream_69、70.jpg；{main.PHOTO}'
Y0, Y1, G0, G1 = 4.33, 4.45, 4.38, 4.404                      # window frame and pane
JOINTS3 = [[10.97, 12.37, 13.735, 16.593, 17.97, 19.41], [19.84, 21.24, 22.64, 24.04, 25.44, 26.42, 27.28, 28.58]]
JOINTS4 = [[10.66, 11.985, 14.843, 16.35, 17.88, 19.41], [19.84, 21.30, 22.76, 24.22, 25.68, 27.14, 28.59]]


def wall_x(y):
    """West face of the left wall."""
    return LEFT.meet(SKIN, Line((0, y), (30, y), HEART)).x


def ring(left, right, near, far):
    """Four corners between the side walls and two cross lines; each argument is (line, offset)."""
    return [near[0].meet(near[1], LEFT, left), near[0].meet(near[1], RIGHT, right),
            far[0].meet(far[1], RIGHT, right), far[0].meet(far[1], LEFT, left)]


def lerp(a, b, t):
    return a+(b-a)*t


def rows(P, mat, line, off0, off1, ends, z0, z1, step):
    """Upright boards along a line between two offsets. ends: two (line, offset)."""
    a0, b0, a1, b1 = (line.meet(o, *e) for o in (off0, off1) for e in ends)
    n = max(1, round((b0-a0).length/step))
    g = GAP/2/(b0-a0).length
    for i in range(n):
        u, v = i/n+(g if i else 0), (i+1)/n-(g if i < n-1 else 0)
        P.slab(mat, [lerp(a0, b0, u), lerp(a0, b0, v), lerp(a1, b1, v), lerp(a1, b1, u)], z0, z1)


def disc(P, mat, x, y, r, z0, z1, n=24):
    c = [(x+r*cos(2*pi*i/n), y+r*sin(2*pi*i/n)) for i in range(n)]
    P.slab(mat, c, z0, z1)


def lamp(P, x, y, z):
    disc(P, LAMP, x, y, .105, z-.012, z)
    disc(P, LIGHT, x, y, .085, z-.015, z-.012)


def frame(log):
    """Red box, floor, ledge, ceiling, column."""
    old = Old('ST_外立面_南立面_07_斜挑厅_红框圆柱及屋顶栏板')
    lights = [((lo+hi)/2) for k, (lo, hi) in old.box.items() if '筒灯' in old.mat[k] and hi[2] < 13]
    P = Build()
    side = (FRONT, -.02), (BACK, 0)
    for line in (LEFT, RIGHT):                                # side walls, boards on both faces
        P.slab(SEAM, [line.meet(o, *e) for o, e in ((-.13, side[0]), (-.13, side[1]), (.145, side[1]), (.145, side[0]))], BOTTOM+.012, TOP-.012)
        rows(P, RED, line, SKIN, -.13, side, BOTTOM, TOP, .60)
        rows(P, RED, line, .145, INSIDE, side, LEDGE-.06, SOFFIT+.06, .60)
        P.slab(RED, [line.meet(o, FRONT, f) for o, f in ((SKIN, -.14), (INSIDE, -.14), (INSIDE, -.02), (SKIN, -.02))], BOTTOM, TOP)
    between = (LEFT, INSIDE), (RIGHT, INSIDE)
    rows(P, RED, FRONT, -.14, 0, between, BOTTOM, LEDGE, 1.2)
    rows(P, RED, FRONT, -.14, 0, between, SOFFIT, TOP, 1.2)
    grid = FRONT.a, FRONT.d
    # bottom plate and the ledge in front of the railing
    P.slab(SEAM, ring(.145, .145, (FRONT, 0), (BACK, .13)), BOTTOM+.025, LEDGE-.025)
    P.tiles(RED, ring(-.13, -.13, (FRONT, 0), (BACK, .13)), *grid, 1.2, .6, BOTTOM, BOTTOM+.025)
    P.tiles(RED, ring(INSIDE, INSIDE, (FRONT, 0), (RAIL, 0)), *grid, 1.2, 9., LEDGE-.025, LEDGE)
    # floor behind the railing, with its red upstand
    P.slab(SEAM, ring(INSIDE, INSIDE, (RAIL, .025), (BACK, 0)), LEDGE-.025, FLOOR-.03)
    rows(P, RED, RAIL, 0, .025, between, LEDGE, FLOOR, 1.2)
    P.tiles(PAVING, ring(INSIDE, INSIDE, (RAIL, .025), (BACK, 0)), *grid, 1.2, .6, FLOOR-.03, FLOOR, .004)
    # roof: paving above, soffit, header and ceiling below
    P.slab(SEAM, ring(.145, .145, (FRONT, 0), (BACK, 0)), SOFFIT+.03, ROOF-.04)
    P.tiles(PAVING, ring(.145, .145, (FRONT, 0), (BACK, 0)), *grid, 1.2, .6, ROOF-.04, ROOF, .004)
    P.tiles(RED, ring(INSIDE, INSIDE, (FRONT, 0), (RAIL, -.30)), *grid, 1.2, 9., SOFFIT, SOFFIT+.03)
    rows(P, RED, RAIL, -.30, -.275, between, CEILING, SOFFIT, 1.2)
    P.slab(SEAM, ring(INSIDE, INSIDE, (RAIL, -.275), (RAIL, -.22)), CEILING+.03, SOFFIT+.03)
    room = ring(INSIDE, INSIDE, (RAIL, -.275), (BACK, 0))
    P.tiles(RED, room, *grid, 1.2, .6, CEILING, CEILING+.025)
    P.slab(SEAM, room, CEILING+.025, CEILING+.035)
    n = 0
    for off in (1.1, 3.0, 4.9):
        a, b = RAIL.meet(off, LEFT, .9), RAIL.meet(off, RIGHT, .9)
        for i in range(1+int((b-a).length/2.1)):
            p = a+RAIL.d*(i*2.1+.3)
            if p.y < 3.7 and p.x < b.x and (p-COLUMN).length > .8:
                lamp(P, p.x, p.y, CEILING)
                n += 1
    for c in lights:
        lamp(P, c[0], c[1], BOTTOM)
    # column: round and dark on the terrace, square and light below
    disc(P, DARK, *COLUMN, RADIUS, LEDGE-.01, SOFFIT+.02, 48)
    for z in (14.55, 15.90, 17.02):
        disc(P, SLOT, *COLUMN, RADIUS+.002, z, z+.012, 48)
    x, y = COLUMN
    P.box(LOWER, x-.45, x+.45, y-.45, y+.45, 9.15, BOTTOM+.01)
    for z in (10.65, 12.10):
        P.box(SLOT, x-.452, x+.452, y-.452, y+.452, z, z+.010)
    refill(old.o.name, P, '封闭玻璃厅改为开敞露台：红框、下沉前沿、顶板和筒灯按实景与立面图重做，圆柱下部改方柱')
    old.o['依据'], old.o['可信度'] = SOURCE, '轮廓沿用旧模型并与平面相符，栏板退进、前沿和顶板标高按立面图量取'
    old.o['未核实'] = '铝板分缝、筒灯数量与位置、露台铺地材料。照片看不到地面，按二层平台石材推定'
    log['terrace'].append(['frame', 'ceiling lamps', n, 'lamps below', len(lights)])


def railing(P, a, b, z, step=1.12):
    """Perforated sheet between square posts, 1.2 m high."""
    a, b = Vector(a), Vector(b)
    d = (b-a).normalized()
    m = Vector((-d.y, d.x))
    n = max(1, round((b-a).length/step))
    top = z+1.2
    def board(mat, u, v, half, z0, z1):
        p, q = a+d*u, a+d*v
        P.slab(mat, [p+m*half, q+m*half, q-m*half, p-m*half], z0, z1)
    size = (b-a).length
    for i in range(n+1):
        u = size*i/n
        u = min(max(u, .02), size-.02)
        board(WHITE, u-.02, u+.02, .02, z, top-.04)
    board(WHITE, 0, size, .025, top-.04, top)
    board(WHITE, 0, size, .015, z+.05, z+.08)
    for i in range(n):
        board(MESH, size*i/n+.012, size*(i+1)/n-.012, .0015, z+.075, top-.035)
    return n


def rails(log):
    P = Build()
    n = 0
    cut = RADIUS+.03
    foot = RAIL.a+RAIL.n*.05
    s = (COLUMN-foot).dot(RAIL.d)
    n += railing(P, RAIL.meet(.05, LEFT, INSIDE), foot+RAIL.d*(s-cut), FLOOR)
    n += railing(P, foot+RAIL.d*(s+cut), RAIL.meet(.05, RIGHT, INSIDE), FLOOR)
    start = RAIL.meet(.05, Line((10.41, 0), (10.41, 9), HEART))
    corner = RAIL.meet(.05, RIGHT, .41)
    n += railing(P, start, corner, ROOF)
    n += railing(P, corner, RIGHT.meet(.41, BACK, .06), ROOF)
    make(P, 'ST_外立面_南面露台_穿孔铝板栏板', 'ST_外立面', (16, 0, 16), '位置按三、四层平面，高 1.2 m 按南立面图（10.700、15.200），外观按实景',
         '孔径、立柱断面和固定方式未核实', SOURCE)
    log['terrace'].append(['rail panels', n])


def window(P, joints, rows_z, doors, head):
    """Frames and panes between plan joints. doors: index of the module that holds the two double doors."""
    h = .035
    for i, x in enumerate(joints):
        a, b = (x, x+2*h) if i == 0 else (x-2*h, x) if i == len(joints)-1 else (x-h, x+h)
        P.box(DARK, a, b, Y0, Y1, rows_z[0], rows_z[-1])
    for i, (a, b) in enumerate(zip(joints, joints[1:])):
        a, b = a+(2*h if i == 0 else h), b-(2*h if i == len(joints)-2 else h)
        door = i == doors
        for j, z in enumerate(rows_z):
            if door and z < head:
                continue
            lo, hi = (z, z+2*h) if j == 0 else (z-2*h, z) if j == len(rows_z)-1 else (z-h, z+h)
            if door and j == next(k for k, q in enumerate(rows_z) if q > head):
                lo = head                                     # deep head above the doors
            P.box(DARK, a, b, Y0, Y1, lo, hi)
        for j, (u, v) in enumerate(zip(rows_z, rows_z[1:])):
            if door and u < head:
                continue
            u, v = u+(2*h if j == 0 else h)-.01, v-(2*h if j == len(rows_z)-2 else h)+.01
            if j == 1 and b-a > .9 and not door:              # opening casements in the middle row
                m = (a+b)/2
                P.box(DARK, m-.03, m+.03, Y0+.01, Y1-.01, u+.01, v-.01)
                P.box(GLASS, a-.01, m-.02, G0, G1, u, v)
                P.box(GLASS, m+.02, b+.01, G0, G1, u, v)
            elif door:
                m = (a+b)/2
                P.box(DARK, m-.035, m+.035, Y0, Y1, u+.01, v-.01)
                P.box(GLASS, a-.01, m-.025, G0, G1, u, v)
                P.box(GLASS, m+.025, b+.01, G0, G1, u, v)
            else:
                P.box(GLASS, a-.01, b+.01, G0, G1, u, v)


def third(log):
    """Window wall behind the lower terrace."""
    name = 'ST_3F_斜挑厅背墙与门洞'
    gone = []
    for n, test in (('ST_3F_公共走廊_墙面与踢脚', lambda lo, hi, m: lo[1] > 4.484 and hi[1] < 4.52 and 10.3 < lo[0] and hi[0] < 19.45 and lo[2] > 13.6 and hi[2] < 17.8),
                    ('ST_3F_S2_墙面与墙裙', lambda lo, hi, m: lo[1] > 4.484 and hi[1] < 4.52 and hi[0]-lo[0] > 5 and lo[2] > 13.6)):
        o = Old(n)
        k = o.find(test)
        o.drop(k)
        o.note('南端实墙改为窗墙，原饰面移除')
        gone.append([n, len(k)])
    P = Build()
    rows_z = [13.662, 14.86, 16.26, 17.06]
    window(P, JOINTS3[0], rows_z, 2, 16.03)
    window(P, JOINTS3[1], rows_z, None, 0)
    for a, b in ((10.38, 10.97), (28.58, 28.93)):             # solid ends
        P.box(PAINT, a, b, 4.30, 4.49, 13.65, 17.79)
    for a, b in ((10.97, 19.415), (19.61, 28.58)):            # above the windows
        P.box(PAINT, a, b, 4.30, 4.49, 17.06, 17.79)
        P.box(DARK, a, b, 4.285, 4.34, 17.02, 17.16)          # trim between the frame and the red ceiling
    for a, b in ((10.97, 13.77), (16.57, 19.415), (19.61, 28.58)):
        P.box(FIELD, a, b, 4.30, 4.49, 13.63, 13.660)         # floor finish carried on to the glass
    P.box(FIELD, 13.77, 16.57, 4.30, 4.49, 13.63, 13.652)
    refill(name, P, '实墙改为整面窗墙，两樘双开门位置不变')
    o = bpy.data.objects[name]
    o['依据'], o['可信度'], o['未核实'] = SOURCE, '窗格、门位和窗高按南立面图', '型材断面和开启方式'

    P = Build()                                               # finishes of the ends, the head and the partition end
    for a, b, tile in ((10.37, 10.965, False), (28.585, 28.94, True), (19.61, 19.835, True)):
        if tile:
            P.box(TILE, a, b, 4.49, 4.502, 13.662, 14.96)
            P.box(PAINT, a, b, 4.49, 4.499, 14.96, 17.768)
        else:
            P.box(BASE, a, b, 4.49, 4.506, 13.662, 13.764)
            P.box(SLOT, a, b, 4.49, 4.495, 13.764, 13.772)
            P.box(PAINT, a, b, 4.49, 4.493, 13.772, 17.767)
    P.box(PAINT, 10.965, 19.41, 4.49, 4.493, 17.065, 17.767)
    P.box(PAINT, 19.835, 28.585, 4.49, 4.499, 17.065, 17.768)
    make(P, 'ST_3F_南侧窗墙_室内饰面', 'ST_3F_墙面与地面', (19, 4.5, FLOOR), '接两侧原有饰面', '收口做法为推定', '沿用同层走廊和教室做法')

    P = Build()                                               # dark boards between the storeys, seen beside the red box
    for z0, z1 in ((12.96, 13.66), (17.06, 18.16)):
        for a, b in zip(cuts(26.55, 28.59, .7), cuts(26.55, 28.59, .7)[1:]):
            P.box(DARK, a+GAP/2, b-GAP/2, 4.255, 4.30, z0, z1)
        P.box(SEAM, 26.56, 28.58, 4.27, 4.299, z0+.01, z1-.01)
    make(P, 'ST_外立面_南面露台_层间深灰板', 'ST_外立面', (27.5, 4.3, 15), '红框东侧两层窗之间的深灰板按实景', '板缝为推定', main.PHOTO)
    log['terrace'].append(['3F', gone])


def fourth(log):
    """Window wall, dark band and sloping glass behind the upper terrace."""
    name = 'ST_外立面_南面_2_内凹窗墙'
    o = Old(name)
    k = o.find(lambda lo, hi, m: m in (GLASS, DARK) or hi[0]-lo[0] > 15)
    o.drop(k)
    o = Old(name)
    o.paint(o.find(lambda lo, hi, m: 19 < lo[0] < 20, 1), DARK)
    o.note('玻璃、窗框和窗下墙拆除，改见「四层露台_窗墙」；中柱按实景改深灰')
    gone, reveals = [[name, len(k)]], []
    for n in ('ST_4F_公共走廊_墙面与踢脚', 'ST_4F_S2_墙面与墙裙'):
        q = Old(n)
        reveals += [q.box[i] for i in q.find(lambda lo, hi, m: abs(lo[2]-18.61) < .003 and hi[2] > 21 and 4.4 < lo[1] and hi[1] < 4.6 and 10 < lo[0] and hi[0] < 29.1)]
        k = q.find(lambda lo, hi, m: lo[1] > 4.44 and hi[1] < 4.63 and hi[2] < 18.66 and hi[0]-lo[0] > 5)
        q.drop(k)
        q.note('窗下墙取消，原饰面和窗台板移除')
        gone.append([n, len(k)])
    P = Build()
    rows_z = [18.162, 19.32, 20.83, 21.79]
    top = 22.76
    under = lambda h: (lambda x, y: main.soffit(x, y)-h)
    ridge = 20.10-6.97*(4.39+1)/21.6
    for i, joints in enumerate((JOINTS4[0], JOINTS4[1])):
        window(P, joints, rows_z, 1 if i == 0 else None, 20.53)
        a, b = joints[0], joints[-1]
        P.box(SEAM, a, b, 4.345, 4.45, 21.79, top)
        for u, v in zip(cuts(a, b, .74), cuts(a, b, .74)[1:]):
            P.box(DARK, u+(GAP/2 if u > a else 0), v-(GAP/2 if v < b else 0), 4.32, 4.345, 21.79, top)
        P.box(DARK, a, b, Y0, Y1, top, top+.05)
        extra = [ridge] if a < ridge < b else []
        marks = sorted(joints+extra)
        for u, v in zip(marks, marks[1:]):
            P.slab(GLASS, [(u, G0), (v, G0), (v, G1), (u, G1)], top+.04, under(.27))
            P.slab(DARK, [(u, Y0), (v, Y0), (v, Y1), (u, Y1)], under(.30), under(.25))
            P.slab(WHITE, [(u, 4.27), (v, 4.27), (v, Y1), (u, Y1)], under(.25), under(-.02))
            P.slab(SHADE, [(u, 4.462), (v, 4.462), (v, 4.472), (u, 4.472)], 22.0, under(-.02))
        for u in marks:
            w = max(a, u-.03), min(b, u+.03)
            P.slab(DARK, [(w[0], Y0+.01), (w[1], Y0+.01), (w[1], Y1-.01), (w[0], Y1-.01)], top+.04, under(.27))
    P.box(DARK, 13.37, 13.47, 4.30, 4.49, 18.15, 20.53)       # post between the two doors
    P.box(FIELD, 10.33, 28.99, 4.30, 4.58, 18.13, 18.161)
    P.box(PAINT, 10.66, 28.58, 4.45, 4.471, 21.972, 21.985)
    for a, b in ((10.665, 19.41), (19.846, 28.58)):           # head of the windows, seen below the ceiling
        P.box(PAINT, a, b, 4.451, 4.469, 21.79, 21.949)
    for lo, hi in reveals:                                    # wall finish carried down where the sill was
        P.box(PAINT, lo[0], hi[0], lo[1], hi[1], 18.162, 18.61)
    make(P, 'ST_4F_南侧露台_窗墙', 'ST_4F', (19, 4.4, ROOF), '窗格、深灰板带、斜窗和两樘双开门按南立面图，白色收边按实景',
         '型材断面、开启扇和板缝为推定', SOURCE)
    doors(log)
    log['terrace'].append(['4F', gone, 'reveals', len(reveals)])


def doors(log):
    """Two double doors on the fourth floor: the third floor pair moved up, meshes shared."""
    names = []
    for half in 'AB':
        old, key = f'ST_3F_D312{half}', f'ST_4F_D457{half}'
        assert not [o for o in bpy.data.objects if o.name.startswith(key)], key
        parts = [o for o in bpy.data.objects if o.name.startswith(old+'_')]
        above = next(c for c in bpy.data.collections if 'ST_4F_D407' in c.children)
        col = bpy.data.collections.new(key)
        above.children.link(col)
        twin = {}
        for o in parts:
            q = twin[o] = o.copy()
            q.name = o.name.replace(old, key)
            assert q.name == o.name.replace(old, key)
            for k in list(q.keys()):
                if k.startswith('V6.') and k.endswith('复核'):
                    del q[k]
            if '旧名' in q.keys():
                q['旧名'] = q['旧名'].replace('3F', '4F').replace(f'D312{half}', f'D457{half}')
                assert f'D457{half}' in q['旧名'], (q.name, q['旧名'])
            q['依据'], q['可信度'], q['未核实'], q[TAG] = SOURCE, '门位按四层平面和南立面图，做法照三层同位置的门', '五金和门型未核实', '新建'
            col.objects.link(q)
        turn = TURN.to_4x4()
        move = turn@Matrix.Translation(STEP)@turn.inverted()
        for o, q in twin.items():
            if o.parent in twin:
                q.parent = twin[o.parent]
                q.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            else:
                assert o.parent is None, o.name
                q.matrix_world = move@o.matrix_world
            for d in q.animation_data.drivers if q.animation_data else ():
                for v in d.driver.variables:
                    for t in v.targets:
                        if t.id in twin:
                            t.id = twin[t.id]
                d.driver.expression = d.driver.expression
        names += [q.name for q in twin.values()]
    log['doors'] = names


def corner(log):
    """Bay 1 and the classroom behind it end at the red wall on the third floor, as on the plan."""
    o = Old('ST_外立面_南面_1_悬挑教室与遮阳翼')
    o.drop(o.find(lambda lo, hi, m: 10 < lo[0] and hi[0] < 10.3 and hi[2]-lo[2] > 10, 1))
    o = Old(o.o.name)
    k = o.find(lambda lo, hi, m: hi[0] > 8.6 and hi[2] < 18.16)
    plane = lambda off: (tuple(LEFT.a+LEFT.n*off)+(0,), tuple(LEFT.n)+(0,))
    o.trim(set(k), [plane(0.)])
    o.note('三层东南角按平面沿红框斜墙切去')
    done = [[o.o.name, len(k)]]
    for n in ('墙面与墙裙', '地面', '板底饰面', '白色格栅吊顶'):
        q = Old('ST_3F_S1_'+n)
        k = q.find(lambda lo, hi, m: hi[0] > 8.8 and lo[1] < 3.3)
        q.trim(set(k), [plane(SKIN+.03)])
        q.note('伸出斜墙、进入露台的部分切去')
        done.append([q.o.name, len(k)])
    P = Build()
    P.slab(PLASTER, [(10.02, .27), (10.26, .27), (10.26, 4.60), (10.02, 4.60)], 18.10, lambda x, y: main.soffit(x, y)+.02)
    P.box(PLASTER, 10.02, 10.26, 3.05, 4.60, 13.17, 18.10)
    make(P, 'ST_外立面_南面_1_东侧墙', 'ST_外立面', (10.1, 2, 18), '三层墙止于红框斜墙，四层墙不变，按平面', '', SOURCE)
    log['terrace'].append(['corner', done])


def build(log):
    frame(log)
    rails(log)
    third(log)
    fourth(log)
    corner(log)
    gone = [n for n in ('ST_外立面_斜挑厅_01_落地玻璃_十二分格', 'ST_外立面_斜挑厅_02_竖梃与上下收口', 'ST_外立面_斜挑厅_03_上亮横梃',
                        'ST_3F_斜挑厅_地面', 'ST_3F_斜挑厅_背墙踢脚')]
    for n in gone:
        bpy.data.objects.remove(bpy.data.objects[n])
    log['removed'] = gone
