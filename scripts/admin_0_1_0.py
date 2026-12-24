"""行政楼单体 0.1.0：行政楼外观和屋顶、31.05 平台、报告厅外壳、南端下行楼梯。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_1_0.py [-- 输出.blend]

坐标与 STREAM 相同：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。
行政楼一层平面（references/微信图片_…86_16.jpg，2360 px）换算：x = .46+(px-1650.5)*.05962，y = 4.44-(py-155)*.05956，
由图上与 STREAM 共有的柱子 (-3.52,4.44)…(.46,-17.12) 配准，柱网残差不超过 0.1 m。
只有航拍可依的位置由「西校区局部半鸟瞰」（…90_16.jpg）反算相机求得，均方误差 4.4 px，约 0.5 m。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_v6_9_2 as V
import stream_v6_9_3 as S
from stream_v6_9_2 import Build, cuts
from stream_v6_9_3 import chain, shifted, sweep

ROOT = Path(__file__).resolve().parents[1]
STREAM = ROOT/'models/blender/STREAM_V6_9_3.blend'
OUT = ROOT/'models/blender/Admin_0_1_0.blend'
VERSION, TAG = '0.1.0', '行政楼 0.1.0'

# ---------------------------------------------------------------- 依据
REF = 'references/微信图片_20261224'
PLAN = f'行政楼一层平面 {REF}174532_86_16.jpg'
AIR = f'西校区局部半鸟瞰 {REF}174537_90_16.jpg'
UNDER = f'场地的高差 {REF}174535_89_16.jpg'
EAST_P = f'“知识之环”围合的中央公园 {REF}174528_83_16.jpg'
CANTEEN_P = f'食堂体育馆建筑外观 {REF}174538_91_16.jpg'
SECTION = '全校剖面 references/zhzx_yuhua_sec_b0.jpg'
SCREEN_P = '航拍视频 https://www.xiaohongshu.com/explore/6541f913000000001e02b863（2023-11）；现代快报 https://m.163.com/dy/article/K3VICC6A053469KC.html'
P39, P15, P2C = 'references/stream_39.jpg', 'references/ref_15.jpg', 'references/ref_2c.jpg'

# ---------------------------------------------------------------- 材质
WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK = V.WHITE, V.PLASTER, V.RED, V.SEAM, V.DARK, V.GLASS, V.BRICK
BEIGE, MESH, PAVING, STONE, STEEL, SLOT, SOIL = V.BEIGE, V.MESH, V.PAVING, S.STONE, S.STEEL, S.SLOT, S.SOIL
BACK, CONCRETE, SHADE, CLEAR, BLACK = S.BACK, S.CONCRETE, 'ST_专项_南立面_窗后遮光层', 'ST_玻璃_通透栏板', 'ST_涂料_教室_屏框深灰'
FLOOR, UNIT = 'ST_水磨石_米灰水磨石', 'ST_涂料_瓷白粉末涂层'
TURF, ROOFTURF, SCREEN, GRANITE = 'XZ_专项_草坪', 'XZ_专项_屋顶草皮', 'XZ_专项_大屏黑屏', 'XZ_石材_灰花岗岩铺地'
USED = [WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK, BEIGE, MESH, PAVING, STONE, STEEL, SLOT, SOIL, BACK, CONCRETE, SHADE, CLEAR, BLACK, FLOOR, UNIT]

# ---------------------------------------------------------------- 标高（相对 25.60）
FL1, DK, FL2, FL3, FL4, RF, PAR, RAIL = .15, 5.45, 5.50, 9.25, 13.00, 16.95, 17.35, 18.45
SOFFIT = DK-.54
KERB, WALL, CURB = S.KERB, S.WALL, S.CURB

# ---------------------------------------------------------------- 轴网和外墙
AX = [-73.44+8.4*i for i in range(7)]                         # 2-1 至 2-7
AY = [-43.57, -37.27, -35.17, -30.97, -26.77, -24.67, -18.37]
X0, X1, XE = -75.05, -29.60, -22.50                           # 西墙、二层以上东墙、一层东墙
Y0, Y1, YS, YN = -43.98, -17.92, -45.40, -16.40               # 一二层南北墙、三四层南北墙
NOTCH = ((-37.10, -35.60), (-26.30, -24.85))                  # 东西两面的竖向凹槽，深 1.2 m
DEEP = 1.20
HX0, HX1 = -9.50, 8.00                                        # 报告厅东西外墙
WELLS = ((-19.10, -12.27, -28.00, -24.80), (-19.10, -12.27, -37.07, -33.80))
VOID = (-62.40, -57.20, -31.70, -26.80)                       # 天窗和下面的通高
STAIR_A, STAIR_B, LIFT = (-67.90, -65.10, -23.90, -18.30), (-57.00, -51.30, -35.10, -32.40), (-53.10, -48.20, -29.00, -26.60)
WIN_N = [(-74.55, -73.75), (-70.45, -69.70), (-62.30, -60.80), (-59.85, -58.50), (-54.80, -53.45), (-50.90, -49.55), (-46.40, -45.05), (-42.45, -41.15),
         (-38.00, -36.65), (-34.10, -31.75), (-30.50, -28.15), (-26.30, -24.95)]
DOOR_N = [(-67.85, -66.40), (-64.35, -62.95)]
WIN_S = [(-62.30, -60.80), (-59.85, -58.50), (-54.80, -53.45), (-50.90, -49.55), (-44.20, -42.65), (-38.00, -36.65), (-34.10, -31.75), (-30.50, -28.15), (-26.30, -24.95)]
DOOR_S = [(-66.85, -65.40), (-48.00, -46.50), (-41.40, -40.35)]
DOOR_E = [(-43.00, -41.50), (-32.95, -31.45), (-30.45, -29.00), (-20.35, -18.90)]
FINS = [-31.21, -32.50, -33.61, -35.34, -36.75, -39.68, -42.61, -43.89, -45.52, -46.69, -48.05, -51.14, -52.32, -54.00, -55.05, -56.56, -59.39, -60.72]
FINS += [-62.40, -63.50, -65.00, -67.90, -69.20, -70.80, -71.90, -73.40]          # 航拍画面外，按同一重复单元续排

# ---------------------------------------------------------------- 平台边线（外缘、走道侧）
NW_O, NE_O, N_END, N_O = -30.50, -12.55, 5.25, -14.60          # 北段西缘、东缘、北端；中段北缘
SW_O, S_O, S_END, W3_O = -23.65, -48.20, -57.40, -44.20        # 南段西缘；中段南缘；南段南缘；一层南墙上花槽
SN_O = -49.40                                                  # 下行楼梯北花槽外缘
FOOT_X, HEAD_X = -39.20, -22.65                                # 下行楼梯首末级踢面
FLIGHTS = (8, 10, 10, 8)                                       # 平面底跑 8 级，上部三跑由航拍；共 36 级
RISE = DK/sum(FLIGHTS)
LAND = (2.10, 2.425, 2.425)
EDGE_E = 9.50                                                  # 大台阶末级踢面


def descent():
    """下行楼梯：各级（踢面 x，级顶 z）自下而上，以及踏步边线的折线。"""
    x, z, treads, marks = FOOT_X, 0., [], [(FOOT_X-.30, 0.)]
    for k, n in enumerate(FLIGHTS):
        for i in range(n):
            z += RISE
            last = i == n-1
            run = .30 if not last else (LAND[k] if k < 3 else 0)
            if run:
                treads.append((x, x+run, z))
            if i < n-1:
                x += .30
        marks.append((x, z))
        if k < 3:
            x += LAND[k]
            marks.append((x-.30, z))
    assert abs(x-HEAD_X) < .001 and abs(z-DK) < 1e-6, (x, z)
    return treads, marks


TREADS, _marks = descent()
DOWN = chain(_marks)


# ---------------------------------------------------------------- 工具
def rects(add, cut=()):
    """若干矩形的并集减去 cut，拆成不重叠的矩形。矩形写作 (x0, x1, y0, y1)。"""
    xs = sorted({v for r in [*add, *cut] for v in r[:2]})
    ys = sorted({v for r in [*add, *cut] for v in r[2:]})
    hit = lambda x, y, L: any(a < x < b and c < y < d for a, b, c, d in L)
    rows = []
    for c, d in zip(ys, ys[1:]):
        row = []
        for a, b in zip(xs, xs[1:]):
            m = (a+b)/2, (c+d)/2
            if hit(*m, add) and not hit(*m, cut):
                if row and abs(row[-1][1]-a) < 1e-9:
                    row[-1][1] = b
                else:
                    row.append([a, b])
        rows.append((c, d, [tuple(r) for r in row]))
    out, live = [], {}
    for c, d, row in rows:
        new = {}
        for r in row:
            new[r] = live.pop(r, c)
        out += [(a, b, s, c) for (a, b), s in live.items()]
        live = new
    out += [(a, b, s, ys[-1]) for (a, b), s in live.items()]
    return out


class Face:
    """一面直墙。axis：墙走向；plane：外皮位置；out：朝外方向 ±1。d 从外皮向外为正。"""

    def __init__(self, P, axis, plane, out):
        self.P, self.axis, self.plane, self.out = P, axis, plane, out

    def box(self, mat, s0, s1, d0, d1, z0, z1):
        if s1-s0 < 1e-4 or z1-z0 < 1e-4:
            return
        a, b = sorted((self.plane+self.out*d0, self.plane+self.out*d1))
        if self.axis == 'x':
            self.P.box(mat, s0, s1, a, b, z0, z1)
        else:
            self.P.box(mat, a, b, s0, s1, z0, z1)

    def wall(self, mat, s0, s1, z0, z1, holes=(), t=.30):
        """留洞的墙，按竖向条带拆分。holes：(s0, s1, z0, z1)。"""
        marks = sorted({s0, s1, *(v for h in holes for v in h[:2] if s0 < v < s1)})
        merged = []
        for a, b in zip(marks, marks[1:]):
            m = (a+b)/2
            gaps = sorted((h[2], h[3]) for h in holes if h[0] < m < h[1])
            solid, z = [], z0
            for lo, hi in gaps:
                if lo > z+1e-6:
                    solid.append((z, min(lo, z1)))
                z = max(z, hi)
            if z < z1-1e-6:
                solid.append((z, z1))
            if merged and merged[-1][2] == solid:
                merged[-1][1] = b
            else:
                merged.append([a, b, solid])
        for a, b, solid in merged:
            for lo, hi in solid:
                self.box(mat, a, b, -t, 0, lo, hi)

    def window(self, s0, s1, z0, z1, n=2, transom=None, trim=.10, set_=.12, bottom=True):
        """深色外框、竖梃、横梃和一片封闭的玻璃。"""
        f = .05
        if trim:                                              # 出挑的窗套，平面上突出墙面
            self.box(DARK, s0, s0+f, -.30, trim, z0, z1)
            self.box(DARK, s1-f, s1, -.30, trim, z0, z1)
            self.box(DARK, s0+f, s1-f, -.30, trim, z1-f, z1)
            if bottom:
                self.box(DARK, s0+f, s1-f, -.30, trim, z0, z0+f)
            s0, s1, z1, z0 = s0+f, s1-f, z1-f, z0+(f if bottom else 0)
        a, b = -set_-.07, -set_
        self.box(DARK, s0, s0+f, a, b, z0, z1)
        self.box(DARK, s1-f, s1, a, b, z0, z1)
        self.box(DARK, s0+f, s1-f, a, b, z0, z0+f)
        self.box(DARK, s0+f, s1-f, a, b, z1-f, z1)
        m = [s0+f+(s1-s0-2*f)*i/n for i in range(1, n)]
        for q in m:
            self.box(DARK, q-f/2, q+f/2, a, b, z0+f, z1-f)
        if transom and z0+.4 < transom < z1-.3:
            for u, v in zip([s0+f]+[q+f/2 for q in m], [q-f/2 for q in m]+[s1-f]):
                self.box(DARK, u, v, a, b, transom-f/2, transom+f/2)
        self.box(GLASS, s0+f, s1-f, -set_-.041, -set_-.029, z0+f, z1-f)

    def door(self, s0, s1, z0, z1, head=2.55, leaves=2, solid=False):
        """平开门，上带亮窗。solid：不透明门扇。"""
        f, a, b = .06, -.22, -.14
        top = min(z0+head, z1)
        self.box(DARK, s0, s0+f, a, b, z0, z1)
        self.box(DARK, s1-f, s1, a, b, z0, z1)
        self.box(DARK, s0+f, s1-f, a, b, top-f, top)
        if z1-top > .15:
            self.box(DARK, s0+f, s1-f, a, b, z1-f, z1)
            self.box(GLASS, s0+f, s1-f, -.186, -.174, top, z1-f)
        w = (s1-s0-2*f)/leaves
        for i in range(leaves):
            u, v = s0+f+w*i+.004, s0+f+w*(i+1)-.004
            if solid:
                self.box(DARK, u, v, -.205, -.155, z0+.008, top-f-.004)
            else:
                g = .055
                for q in ((u, u+g, z0+.008, top-f-.004), (v-g, v, z0+.008, top-f-.004), (u+g, v-g, z0+.008, z0+.12), (u+g, v-g, top-f-g, top-f-.004)):
                    self.box(DARK, q[0], q[1], -.205, -.155, q[2], q[3])
                self.box(GLASS, u+g, v-g, -.186, -.174, z0+.12, top-f-g)
            q = v-.10 if i == 0 and leaves == 2 else u+.10
            self.box(STEEL, q-.012, q+.012, -.155, -.105, z0+.80, z0+1.25)


def make(P, name, col, origin, sure, unknown, source):
    """新对象。沿用 STREAM 的米制 UV 和属性写法。"""
    P.bm.normal_update()
    c = bpy.data.collections[col]
    o = P.make(name, c, origin, sure, unknown, source)
    assert o.name == name, (o.name, name)
    for k in list(o.keys()):
        if '复核' in k:
            del o[k]
    o['版本'] = TAG
    o.data.name = 'ME_'+name[3:]
    return o


def guard(P, route, line, dz=CURB, top=S.RAIL, step=.12):
    """花槽内沿上的不锈钢栏杆。line(x, y)：走道高度；在折点处断开扶手。"""
    pts = [route[0]]
    for a, b in zip(route, route[1:]):
        k = 0 if abs(a[1]-b[1]) < 1e-6 else 1
        for m in sorted(getattr(line, 'marks', []), reverse=b[k] < a[k]):
            if min(a[k], b[k])+.05 < m < max(a[k], b[k])-.05 and getattr(line, 'axis', 0) == k:
                pts.append((m, a[1]) if k == 0 else (a[0], m))
        pts.append(b)
    for h, r in ((top-.025, .025), (dz+.09, .012)):
        P.tube(STEEL, [(x, y, line(x, y)+h) for x, y in pts], r, 10)
    return S.balusters(P, route, lambda x, y: line(x, y)+dz, lambda x, y: line(x, y)+top-.025, step)


def along(f, axis):
    """把一维折线变成 (x, y) 的函数，并带上折点。"""
    g = lambda x, y: f((x, y)[axis])
    g.marks, g.axis = f.marks, axis
    return g


def flat(z):
    return chain([(0, z)])


def handrail(P, axis, c, a, b, f, tops, step=1.1, h=.95):
    """梯段中间的单道扶手。tops(s)：该处踏面高。"""
    q = (lambda s, z: (s, c, z)) if axis == 'x' else (lambda s, z: (c, s, z))
    marks = [m for m in sorted(f.marks, reverse=b < a) if min(a, b)+.08 < m < max(a, b)-.08]
    P.tube(STEEL, [q(s, f(s)+h) for s in [a]+marks+[b]], .025, 10)
    n = max(1, round(abs(b-a)/step))
    for i in range(n+1):
        s = a+(b-a)*(.02+.96*i/n)
        x, y, _ = q(s, 0)
        z = tops(s)
        P.box(STEEL, x-.02, x+.02, y-.02, y+.02, z-.005, f(s)+h-.012)
        P.box(STEEL, x-.06, x+.06, y-.06, y+.06, z, z+.012)


def column(P, x, y, z0, z1, h=.30, face=STONE):
    """外包石材方柱：深色柱脚、1.24 m 一道分缝，沿用 STREAM 平台下的柱。"""
    P.box(face, x-h+.015, x+h-.015, y-h+.015, y+h-.015, z0-.02, z1)
    P.box(DARK, x-h, x+h, y-h, y+h, z0, z0+.17)
    z = z0+1.18
    while z < z1-.3:
        P.box(DARK, x-h+.010, x+h-.010, y-h+.010, y+h-.010, z, z+.02)
        z += 1.24


def glass_guard(P, a, b, z, h=1.10, panel=1.5, ends=True):
    """不锈钢立杆、扶手和玻璃栏板，沿直线 a→b。ends=False：端头立杆由相接的一段负责。"""
    k = 0 if abs(a[1]-b[1]) < 1e-6 else 1
    s0, s1 = sorted((a[k], b[k]))
    c = a[1-k]
    m = cuts(s0, s1, panel)
    box = lambda mat, u, v, w, p, q: P.box(mat, u, v, c-w, c+w, p, q) if k == 0 else P.box(mat, c-w, c+w, u, v, p, q)
    for s in m if ends else m[1:-1]:
        box(STEEL, s-.02, s+.02, .02, z-.01, z+h-.03)
    for u, v in zip(m, m[1:]):
        box(CLEAR, u+.04, v-.04, .006, z+.06, z+h-.08)
    q = (lambda s: (s, c, z+h-.02)) if k == 0 else (lambda s: (c, s, z+h-.02))
    P.tube(STEEL, [q(s0), q(s1)], .025, 10)


def dogleg(P, r, axis, z0, z1, flights, up=1):
    """双折楼梯，只作透过玻璃可见的体量。r：梯井矩形。flights 为偶数。"""
    x0, x1, y0, y1 = r
    a0, a1, b0, b1 = (x0, x1, y0, y1) if axis == 'x' else (y0, y1, x0, x1)
    mid, w = (b0+b1)/2, .06
    n = round((z1-z0)/flights/.155)
    rise, tread = (z1-z0)/flights/n, .28
    run = tread*(n-1)
    s0, s1 = (a0+a1-run)/2, (a0+a1+run)/2
    put = lambda mat, u, v, p, q, lo, hi: P.box(mat, u, v, p, q, lo, hi) if axis == 'x' else P.box(mat, p, q, u, v, lo, hi)
    z = z0
    for k in range(flights):
        lo, hi = (b0, mid-w) if (k % 2 == 0) == (up > 0) else (mid+w, b1)
        for i in range(n-1):
            u = s0+i*tread if k % 2 == 0 else s1-(i+1)*tread
            top = z+(i+1)*rise
            put(CONCRETE, u, u+tread, lo, hi, top-.24 if i else top-.17, top)
        z += rise*n
        if k < flights-1:
            u, v = (s1, a1) if k % 2 == 0 else (a0, s0)
            put(CONCRETE, u, v, b0, b1, z-.16, z)


# ---------------------------------------------------------------- 行政楼外墙
def lower(log):
    """一、二层：灰砖外墙，窗位按一层平面。"""
    note = '一层门窗位置按平面。窗台、窗顶高度按航拍和 ref_2c 估读'
    centres = [-32.9-8.4*k for k in range(5)]
    second_s = [(c-1.18, c+1.18, 6.45, 8.55) for c in centres]
    mids = [(a+b)/2 for a, b in zip(AX, AX[1:])]
    second_n = [(m+q-.9, m+q+.9, 6.45, 8.55) for m in mids for q in (-2.1, 2.1) if m+q+.9 < X1-.3]
    for side, y, out, wins, doors, second in (('南', Y0, -1, WIN_S, DOOR_S, second_s), ('北', Y1, 1, WIN_N, DOOR_N, second_n)):
        P = Build()
        F = Face(P, 'x', y, out)
        first = [(a, b, .75, 3.90) for a, b in wins]
        gate = [(a, b, FL1, 3.90) for a, b in doors]
        F.wall(BRICK, X0, XE, -.05, SOFFIT, first+[(a, b, c, d+.05) for a, b, c, d in gate])     # 门头板占洞顶 5 cm
        F.wall(BRICK, X0, X1, SOFFIT, FL3-.30, second)
        for a, b, c, d in first:
            F.window(a, b, c, d, 2 if b-a < 2 else 3, 2.95)
        for a, b, c, d in second:
            F.window(a, b, c, d, 3, 7.95)
        for a, b, c, d in gate:
            F.door(a, b, c, d, leaves=2 if b-a > 1.2 else 1)
            F.box(DARK, a-.05, b+.05, -.30, .10, 3.90, 3.95)
            F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)
        where = '二层窗位按 ref_2c 夜景中亮灯的窗推算' if side == '南' else '二层没有照片，用户 2026-12-24 同意按柱距每跨两扇普通窗'
        make(P, f'XZ_外立面_{side}面_一二层灰砖墙与门窗', 'XZ_外立面', ((X0+XE)/2, y, 3), f'{note}；{where}',
             '门窗分格、窗套尺寸、门的材质为推定'+('。二层窗为推定，可信度低' if side == '北' else ''), f'{PLAN}；{AIR}；{P2C}')

    # 西面：四层通高灰砖，两道凹槽
    P = Build()
    F = Face(P, 'y', X0, -1)
    door = (-34.85, -33.35, FL1, 3.90)
    for a, b in ((Y0+.30, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], Y1-.30)):
        F.wall(BRICK, a, b, -.05, FL3-.30, [(*door[:3], door[3]+.05)])
    F.door(*door)
    F.box(DARK, door[0]-.05, door[1]+.05, -.30, .10, 3.90, 3.95)
    F.box(STONE, door[0]-.25, door[1]+.25, 0, .90, -.05, FL1-.015)
    notches(P, 'W', -.05, FL3-.30, [(.75, 3.90), (6.10, 8.60)])
    make(P, 'XZ_外立面_西面_一二层灰砖墙与凹槽', 'XZ_外立面', (X0, -31, 3), '门、凹槽和凹槽内的窗按一层平面，凹槽通高按航拍', '两道凹槽之间航拍可见细密横纹，可能为镂空砌法，未建', f'{PLAN}；{AIR}')

    # 一层东面：平台下，柱和四樘门
    P = Build()
    F = Face(P, 'y', XE, 1)
    gates = [(a, b, FL1, 2.85) for a, b in DOOR_E]
    F.wall(BRICK, Y0+.30, Y1-.30, -.05, SOFFIT, [(*g[:3], g[3]+.05) for g in gates])
    for g in gates:
        F.door(*g, head=2.45)
        F.box(DARK, g[0]-.05, g[1]+.05, -.30, .06, 2.85, 2.90)
        F.box(STONE, g[0]-.2, g[1]+.2, 0, .55, -.05, FL1-.015)
    for y in (AY[0]+.02, AY[1], AY[3], AY[5], AY[6]-.02):
        F.box(BRICK, y-.47, y+.47, 0, .65, -.05, SOFFIT)
    make(P, 'XZ_外立面_东面一层_平台下灰砖墙与门', 'XZ_外立面', (XE, -31, 2.5), '柱、门位置按一层平面', '材质按平台下实景远处的灰砖推定，门高和分格为推定', f'{PLAN}；{UNDER}')

    # 二层东面：平台入口
    P = Build()
    F = Face(P, 'y', X1, 1)
    glaze = [(-36.70, -31.20, DK, 8.55), (-30.30, -24.75, DK, 8.55)]
    F.wall(BRICK, Y0+.30, Y1-.30, SOFFIT, FL3-.30, [(a, b, c-.03, d+.03) for a, b, c, d in glaze])
    for a, b, c, d in glaze:
        for u, v in ((a, a+.03), (b-.03, b)):                 # 退进的侧壁
            F.box(DARK, u, v, -.75, -.30, c, d)
        G = Face(P, 'y', X1-.45, 1)
        w = 1.80
        e = (a+b)/2
        G.door(e-w, e, c, d, head=2.55)
        G.door(e, e+w, c, d, head=2.55)
        G.window(a+.03, e-w, c, d, 2, c+2.55, trim=0, set_=.14)
        G.window(e+w, b-.03, c, d, 2, c+2.55, trim=0, set_=.14)
        F.box(DARK, a, b, -.75, 0, d, d+.03)
        F.box(GRANITE, a, b, -.75, 0, DK-.03, DK)
    make(P, 'XZ_外立面_东面二层_平台入口', 'XZ_外立面', (X1, -31, 7), '两段玻璃门窗的位置和宽度按中央公园航拍的比例量取', '门的樘数、分格和退进深度为推定', f'{EAST_P}；references/ref_00.jpg')
    log['外墙'] = '一二层'


def notches(P, side, z0, z1, wins):
    """东西面的竖向凹槽：两侧砖壁，底部竖窗。"""
    x, out = (X0, -1) if side == 'W' else (X1, 1)
    for a, b in NOTCH:
        for y, o in ((a, 1), (b, -1)):
            G = Face(P, 'x', y, o)
            u, v = sorted((x-out*.30, x-out*(DEEP+.25)))
            G.box(BRICK, u, v, -.25, 0, z0, z1)
        G = Face(P, 'y', x-out*DEEP, out)
        G.wall(BRICK, a, b, z0, z1, [(a+.12, b-.12, c, d) for c, d in wins], .25)
        for c, d in wins:
            G.window(a+.12, b-.12, c, d, 1, c+(d-c)*.72, trim=0)


def upper(log):
    """三、四层：比下面两层南北各挑出约 1.5 m。"""
    top = 16.0
    # 南面白色竖片
    P = Build()
    F = Face(P, 'x', YS, -1)
    a, b = X0+.42, X1-.42
    for x0, x1 in zip(cuts(a, b, 1.2), cuts(a, b, 1.2)[1:]):  # 上下两条白板带
        g = .004
        F.box(WHITE, x0+g, x1-g, -.04, 0, FL3-.10, 9.95)
        F.box(WHITE, x0+g, x1-g, -.04, .10, top, 16.42)
        F.box(WHITE, x0+g, x1-g, -.04, 0, 16.42, 16.80)
        F.box(WHITE, x0+g, x1-g, -.04, .10, 16.80, PAR)
    F.box(SEAM, a, b, -.06, -.04, FL3-.08, 9.93)
    F.box(SEAM, a, b, -.06, -.04, top+.02, PAR-.02)
    F.box(WHITE, a, b, -1.0, -.06, 9.88, 9.95)
    F.box(WHITE, a, b, -1.0, -.06, top, top+.06)
    F.box(WHITE, a, b, -1.42, -.06, FL3-.10, FL3-.06)
    for x in FINS:
        F.box(WHITE, x-.075, x+.075, -.92, .02, 9.95, top)
    B = Face(P, 'x', YS+1.0, -1)
    edge = [b]+FINS+[a]
    holes = []
    for u, v in zip(edge, edge[1:]):
        w = min(2.0, u-v-.42)
        if w > .55:
            m = (u+v)/2
            holes += [(m-w/2, m+w/2, c, d) for c, d in ((10.25, 12.50), (13.60, 15.75))]
    B.wall(BEIGE, a, b, 9.95, top, holes, .25)
    B.box(WHITE, a, b, 0, .03, 12.72, 13.12)
    for h in holes:
        B.window(*h, 2 if h[1]-h[0] > 1.3 else 1, h[2]+1.55, trim=0, set_=.10)
    make(P, 'XZ_外立面_南面三四层_白色竖片与窗', 'XZ_外立面', ((X0+X1)/2, YS, 13), '竖片位置由航拍反算，误差约 0.3 m；上下白板带高度按航拍',
         '最西 8 片在画面外，按同一重复单元续排。窗的分格、后墙颜色和竖片厚度为推定', f'{AIR}；{P2C}')

    # 北面，按用户同意的推定
    P = Build()
    F = Face(P, 'x', YN, 1)
    mids = [(p+q)/2 for p, q in zip(AX, AX[1:])]
    wins = [(m+q-.9, m+q+.9, c, d) for m in mids for q in (-2.1, 2.1) if m+q+.9 < X1-.4 for c, d in ((10.20, 12.30), (13.95, 16.05))]
    F.wall(BRICK, X0, X1, FL3-.30, PAR-.10, wins)
    for h in wins:
        F.window(*h, 3, h[2]+1.5)
    F.box(DARK, X0-.03, X1+.03, -.33, .03, PAR-.10, PAR)
    F.box(DARK, X0+.30, X1-.30, -1.52, -.30, FL3-.33, FL3-.301)
    make(P, 'XZ_外立面_北面三四层_灰砖墙与窗', 'XZ_外立面', ((X0+X1)/2, YN, 13), '低。墙面位置和挑出按平面虚线、航拍；窗按柱距每跨两扇，用户 2026-12-24 同意推定',
         '北立面没有照片，窗的数量、大小和做法都没有依据，取得照片后重做', f'{PLAN}（上层轮廓虚线）；{AIR}（屋顶边缘）；ref_15（东北角挑出）')

    # 东西面
    for side, x, out in (('东', X1, 1), ('西', X0, -1)):
        P = Build()
        F = Face(P, 'y', x, out)
        for a, b in ((YS, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], YN-.30)):
            F.wall(BRICK, a, b, FL3-.30, PAR-.10)
            F.box(DARK, a-(.03 if a > YS else 0), b+(.03 if b < YN-.3 else -.03), -.33, .03, PAR-.10, PAR)
        notches(P, side.replace('东', 'E').replace('西', 'W'), FL3-.30, PAR-.10, [(9.80, 12.55), (13.45, 16.10)])
        for a, b in NOTCH:
            u, v = sorted((x-out*(DEEP-.03), x-out*(DEEP+.28)))
            P.box(DARK, u, v, a-.27, b+.27, PAR-.10, PAR)
            for y in (a, b):
                u, v = sorted((x-out*.33, x-out*(DEEP-.03)))
                P.box(DARK, u, v, *( (y-.27, y+.03) if y == a else (y-.03, y+.27)), PAR-.10, PAR)
        for y0, y1 in ((YS, YS+.42),):                        # 南面白框两端的砖壁厚度
            u, v = sorted((x-out*.30, x-out*.42))
            P.box(BRICK, u, v, y0, YS+1.25, FL3-.30, PAR-.10)
        note = '大屏后面 2022 年照片中有窗和镂空砖，现已挡住，未建' if side == '东' else '两道凹槽之间航拍可见细密横纹，可能为镂空砌法，未建'
        make(P, f'XZ_外立面_{side}面三四层_灰砖墙与凹槽', 'XZ_外立面', (x, -31, 13), '轮廓和凹槽按平面与航拍', note+'。凹槽内窗的高度按夜景估读', f'{PLAN}；{AIR}；{EAST_P}')

    # 挑出部分底板
    P = Build()
    P.box(DARK, X0+.30, X1-.30, YS+1.42-.02, Y0-.001, FL3-.33, FL3-.301)
    P.box(BRICK, X0+.001, X1-.001, YN-.30, YN-.001, FL3-.34, FL3-.301)
    make(P, 'XZ_外立面_北面挑出底边', 'XZ_外立面', ((X0+X1)/2, YN, FL3), '挑出约 1.5 m，按平面虚线', '底边收口为推定', f'{PLAN}；{P15}')

    # 雨篷和大屏
    P = Build()
    y0, y1, z0, z1 = -37.75, -23.80, 8.55, 9.20
    xs = X1+.001, X1+2.40
    for u, v in zip(cuts(y0, y1, 1.4), cuts(y0, y1, 1.4)[1:]):
        P.box(RED, xs[1]-.03, xs[1], u+.004, v-.004, z0, z1)
        P.box(RED, xs[0], xs[1]-.03, u+.004, v-.004, z0, z0+.03)
        P.box(RED, xs[0], xs[1]-.03, u+.004, v-.004, z1-.03, z1)
    for y in (y0, y1-.03):
        P.box(RED, xs[0], xs[1]-.03, y, y+.03, z0+.03, z1-.03)
    P.box(SEAM, xs[0], xs[1]-.04, y0+.04, y1-.04, z0+.04, z1-.04)
    make(P, 'XZ_外立面_东面_藕红雨篷', 'XZ_外立面', (X1+1.2, -31, 8.9), '宽度按 2023 年航拍视频的比例，挑出按全校剖面', '板缝和厚度为推定', f'{SCREEN_P}；{SECTION}')
    P = Build()
    y0, y1, z0, z1 = -37.00, -24.50, 9.32, 17.12
    P.box(BLACK, X1+.10, X1+.42, y0, y1, z0, z1)
    P.box(SCREEN, X1+.42, X1+.435, y0+.06, y1-.06, z0+.06, z1-.06)
    for y in cuts(y0+.6, y1-.6, 2.2):
        for z in (z0+.8, (z0+z1)/2, z1-.8):
            P.box(BLACK, X1+.001, X1+.10, y-.05, y+.05, z-.05, z+.05)
    make(P, 'XZ_外立面_东面_大屏幕', 'XZ_外立面', (X1+.3, -31, 13.2), '约 12.5 × 7.8 m，按 2023 年航拍视频中屏幕与立面的比例量取，误差约 0.3 m',
         '厚度、支架和离墙距离为推定；按用户要求画面为黑屏', SCREEN_P)
    log['外墙'] += '、三四层'


# ---------------------------------------------------------------- 楼板、柱、楼梯、屋面
def inside(log):
    P = Build()
    full = (X0+.30, X1-.30, Y0+.30, Y1-.30)
    over = (X0+.30, X1-.30, YS+1.25, YN-.30)
    grooves = [(x0, x1, a-.25, b+.25) for a, b in NOTCH for x0, x1 in ((X0, X0+DEEP+.25), (X1-DEEP-.25, X1))]
    west = grooves[::2]
    gap = lambda r: (r[0]-.004, r[1]+.004, r[2]-.004, r[3]+.004)               # 楼板边不与井壁同面
    A_, B_, L_ = gap(STAIR_A), gap(STAIR_B), gap(LIFT)
    wells = [A_, B_, L_]
    n = 0
    ground = [(X0+.30, XE-.30, Y0+.30, Y1-.30)]
    recess = [(X1-.75, X1, -36.70, -31.20), (X1-.75, X1, -30.30, -24.75)]
    plates = [(ground, west, FL1, .20), ([full], west+wells+recess, FL2, .30), ([over], grooves+wells+[VOID], FL3, .30), ([over], grooves+wells+[VOID], FL4, .30),
              ([over], grooves+[B_, L_, VOID], RF, .35)]
    for add, cut, z, t in plates:
        for x0, x1, y0, y1 in rects(add, cut):
            if z < RF:
                P.box(FLOOR, x0, x1, y0, y1, z-.03, z)
                P.box(CONCRETE, x0, x1, y0, y1, z-t, z-.03)
            else:
                P.box(CONCRETE, x0, x1, y0, y1, z-t, z)
            n += 1
    make(P, 'XZ_室内_楼板', 'XZ_结构与楼板', (-52, -31, 9), '一层标高 25.75 有图。通高位置按剖面和天窗', '二至四层标高按全校剖面比例量取，误差约 0.2 m；没有二至四层平面', f'{PLAN}；{SECTION}')

    P = Build()
    in_groove = lambda x, y: any(a-.55 < x < b+.55 and c-.3 < y < d+.3 for a, b, c, d in grooves)
    for x in AX[:-1]:
        for y in (AY[0], AY[2] if x < -39 else AY[3], AY[4] if x < -39 else None, AY[6]):
            if y is None:
                continue
            z1 = RF-.35 if x < X1 else SOFFIT
            P.box(PLASTER, x-.30, x+.30, y-.30, y+.30, FL1-.02, z1) if not in_groove(x, y) else P.box(PLASTER, x-.02, x+.30, y-.30, y+.30, FL1-.02, z1)
    for y in (AY[0], AY[1], AY[3], AY[5], AY[6]):
        P.box(PLASTER, AX[6]-.30, AX[6]+.23, y-.30, y+.30, FL1-.02, SOFFIT)
    make(P, 'XZ_室内_柱', 'XZ_结构与楼板', (-52, -31, 8), '柱位按一层平面', '上层柱断面沿用一层 0.60 m', PLAN)

    P = Build()                                               # 梯井、电梯井和通高四周
    for r, z0, z1, gap in ((STAIR_A, FL1, RF-.35, 'S'), (STAIR_B, FL1, RF-.35, 'E'), (LIFT, FL1, RF-.35, None)):
        x0, x1, y0, y1 = r
        t = .10
        open_ = []
        for z in (FL1, FL2, FL3, FL4):
            open_.append((z-.02, z+2.2))                      # 洞口下沿埋进楼面
        F = Face(P, 'x', y0, 1)
        F.wall(PLASTER, x0-t, x1+t, z0, z1, [((x0+x1)/2-.75, (x0+x1)/2+.75, a, b) for a, b in open_] if gap == 'S' else (), t)
        F = Face(P, 'x', y1, -1)
        F.wall(PLASTER, x0-t, x1+t, z0, z1, (), t)
        F = Face(P, 'y', x0, 1)
        F.wall(PLASTER, y0, y1, z0, z1, (), t)
        F = Face(P, 'y', x1, -1)
        F.wall(PLASTER, y0, y1, z0, z1, [((y0+y1)/2-.75, (y0+y1)/2+.75, a, b) for a, b in open_] if gap == 'E' else (), t)
    F = Face(P, 'y', LIFT[1], 1)
    x0, x1, y0, y1 = VOID
    for z in (FL3, FL4):                                      # 通高边的栏板
        for a, b in (((x0-.06, y0-.06), (x1+.06, y0-.06)), ((x0-.06, y1+.06), (x1+.06, y1+.06)), ((x0-.06, y0-.06), (x0-.06, y1+.06)), ((x1+.06, y0-.06), (x1+.06, y1+.06))):
            glass_guard(P, a, b, z, ends=a[0] != b[0])
    make(P, 'XZ_室内_梯井电梯井与通高栏板', 'XZ_结构与楼板', (-58, -29, 8), '梯井和电梯井位置按一层平面，通高按剖面', '房间隔墙和装修未建，留到 0.2.0；门洞和栏板为推定', f'{PLAN}；{SECTION}')

    P = Build()
    for r, axis in ((STAIR_A, 'y'), (STAIR_B, 'x')):
        for z0, z1, k in ((FL1, FL2, 4), (FL2, FL3, 2), (FL3, FL4, 2)):
            dogleg(P, r, axis, z0, z1, k)
    dogleg(P, STAIR_B, 'x', FL4, RF, 2)
    make(P, 'XZ_室内_楼梯', 'XZ_结构与楼板', (-59, -28, 8), '位置按一层平面，出屋面按剖面和航拍', '梯段划分、踏步尺寸为推定，栏杆未建', f'{PLAN}；{SECTION}')
    log['楼板块'] = n


def roof(log):
    ring = [(X0, YS), (X0, NOTCH[0][0]), (X0+DEEP, NOTCH[0][0]), (X0+DEEP, NOTCH[0][1]), (X0, NOTCH[0][1]), (X0, NOTCH[1][0]), (X0+DEEP, NOTCH[1][0]), (X0+DEEP, NOTCH[1][1]), (X0, NOTCH[1][1]),
            (X0, YN), (X1, YN), (X1, NOTCH[1][1]), (X1-DEEP, NOTCH[1][1]), (X1-DEEP, NOTCH[1][0]), (X1, NOTCH[1][0]), (X1, NOTCH[0][1]), (X1-DEEP, NOTCH[0][1]), (X1-DEEP, NOTCH[0][0]), (X1, NOTCH[0][0]), (X1, YS)]
    P = Build()                                               # 南面女儿墙内侧和白色栏板
    P.box(PLASTER, X0+.42, X1-.42, YS+.06, YS+.30, RF-.40, PAR-.004)
    off = .16
    n = len(ring)
    pts = []
    for i, (x, y) in enumerate(ring):                         # 向内偏移
        (ax, ay), (bx, by) = ring[i-1], ring[(i+1) % n]
        dx, dy = 0, 0
        for (px, py), (qx, qy) in (((ax, ay), (x, y)), ((x, y), (bx, by))):
            if abs(px-qx) < 1e-6:
                dx = off if qy > py else -off
            else:
                dy = -off if qx > px else off
        pts.append((x+dx, y+dy))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]+pts[:1]):
        k = 0 if abs(ay-by) < 1e-6 else 1
        a, b = sorted(((ax, ay)[k], (bx, by)[k]))
        c = (ay, ax)[k]
        m = cuts(a, b, 1.2)
        put = lambda mat, u, v, w, lo, hi: P.box(mat, u, v, c-w, c+w, lo, hi) if k == 0 else P.box(mat, c-w, c+w, u, v, lo, hi)
        for s in m if k == 0 else m[1:-1]:                    # 转角立杆由东西向的一段负责
            put(WHITE, s-.025, s+.025, .025, PAR-.02, RAIL-.03)
        for u, v in zip(m, m[1:]):
            put(MESH, u+.03, v-.03, .006, PAR+.08, RAIL-.05)
        put(WHITE, a-.026, b+.026, .03 if k == 0 else .0295, RAIL-.03, RAIL if k == 0 else RAIL-.001)
    make(P, 'XZ_屋面_白色栏板', 'XZ_屋面', (-52, -31, 18), '位置和高度按航拍，沿外墙凹槽转折', '栏板为穿孔铝板系按教学楼同款推定', AIR)

    P = Build()                                               # 绿化分区，深色收边
    soil, top = RF+.02, RF+.24
    beds = [(-72.2, -52.0, -28.2, -17.95), (-50.6, -31.0, -24.2, -17.95), (-72.2, -52.0, -43.6, -33.2), (-50.4, -31.0, -43.6, -36.8), (-32.1, -31.0, -36.8, -24.2)]
    cut = [(X0, X0+DEEP+1.4, a-.9, b+.9) for a, b in NOTCH]+[(X1-DEEP-1.4, X1, a-.9, b+.9) for a, b in NOTCH]
    cut += [(VOID[0]-1.0, VOID[1]+1.0, VOID[2]-1.0, VOID[3]+1.0), (-57.4, -45.8, -35.8, -24.4)]
    for x0, x1, y0, y1 in rects(beds, cut):
        P.box(ROOFTURF, x0+.001, x1-.001, y0+.001, y1-.001, soil, top)
    area = rects(beds, cut)
    hit = lambda x, y: any(a < x < b and c < y < d for a, b, c, d in area)
    e = .02
    for x0, x1, y0, y1 in area:                               # 只在分区外缘收边
        for axis, c, sign, s0, s1 in (('x', y0, -1, x0, x1), ('x', y1, 1, x0, x1), ('y', x0, -1, y0, y1), ('y', x1, 1, y0, y1)):
            marks = sorted({s0, s1, *(v for r in area for v in (r[:2] if axis == 'x' else r[2:]) if s0 < v < s1)})
            for u, v in zip(marks, marks[1:]):
                m = (u+v)/2
                p = (m, c+sign*e) if axis == 'x' else (c+sign*e, m)
                if hit(*p):
                    continue
                lo, hi = sorted((c, c+sign*.12))
                P.box(DARK, u, v, lo, hi, RF, top+.05) if axis == 'x' else P.box(DARK, lo, hi, u, v, RF, top+.049)
    make(P, 'XZ_屋面_绿化分区', 'XZ_屋面', (-52, -31, 17), '分区和走道按航拍，误差约 0.5 m', '草皮只做平面，收边高度为推定', AIR)

    P = Build()                                               # 机房
    x0, x1, y0, y1, z1 = -56.0, -46.9, -34.65, -25.2, 20.60
    door, win = (-31.2, -30.1, RF+.15, RF+2.35), (-49.6, -47.6, RF+1.15, RF+2.35)
    for F, a, b, h in ((Face(P, 'x', y0, -1), x0, x1, [win]), (Face(P, 'x', y1, 1), x0, x1, []), (Face(P, 'y', x0, -1), y0+.25, y1-.25, [door]), (Face(P, 'y', x1, 1), y0+.25, y1-.25, [])):
        F.wall(BRICK, a, b, RF, z1-.25, h, .25)
        for q in h:
            (F.window(*q, 2, trim=0) if q is win else F.door(*q, head=2.2, leaves=1, solid=True))
    P.box(CONCRETE, x0+.12, x1-.12, y0+.12, y1-.12, z1-.25, z1-.10)
    for a, b, c, d in ((x0-.05, x1+.05, y0-.05, y0+.12), (x0-.05, x1+.05, y1-.12, y1+.05), (x0-.05, x0+.12, y0+.12, y1-.12), (x1-.12, x1+.05, y0+.12, y1-.12)):
        P.box(DARK, a, b, c, d, z1-.25, z1)
    make(P, 'XZ_屋面_机房', 'XZ_屋面', (-51, -30, 18), '位置和尺寸由航拍反算，误差约 0.5 m', '高度按航拍与剖面估读', f'{AIR}；{SECTION}')

    P = Build()                                               # 天窗
    x0, x1, y0, y1 = VOID
    for a, b, c, d in ((x0-.20, x1+.20, y0-.20, y0), (x0-.20, x1+.20, y1, y1+.20), (x0-.20, x0, y0, y1), (x1, x1+.20, y0, y1)):
        P.box(DARK, a, b, c, d, RF, RF+.55)
    P.box(GLASS, x0-.10, x1+.10, y0-.10, y1+.10, RF+.58, RF+.592)
    for x in cuts(x0-.05, x1+.05, 1.3):
        P.box(DARK, x-.03, x+.03, y0-.12, y1+.12, RF+.50, RF+.578)
    for y in cuts(y0-.05, y1+.05, 1.25):
        P.box(DARK, x0-.12, x1+.12, y-.025, y+.025, RF+.594, RF+.634)
    make(P, 'XZ_屋面_天窗', 'XZ_屋面', (-59.8, -29.3, 17.4), '位置和分格由航拍反算', '剖面上有竖向百叶状构件，做法不明，未建', f'{AIR}；{SECTION}')

    P = Build()                                               # 设备区
    x0, x1, y0, y1, h = -46.6, -33.1, -35.8, -25.0, RF+1.30
    for a, b, c, d in ((x0, x1, y0, y0+.2), (x1-.2, x1, y0+.2, y1-.2), (x0+6, x1, y1-.2, y1)):
        P.box(DARK, a, b, c, d, RF, h)
    single = [(-44.5+1.21*i, -34.4) for i in range(8)]+[(-44.2+1.08*i, -31.1) for i in range(6)]
    double = [(-44.0, -25.9), (-41.4, -25.9), (-43.4, -28.0), (-40.4, -28.0)]
    for (cx, cy), w in [(p, .92) for p in single]+[(p, 1.75) for p in double]:
        P.box(CONCRETE, cx-w/2-.05, cx+w/2+.05, cy-.45, cy+.45, RF, RF+.15)
        P.box(UNIT, cx-w/2, cx+w/2, cy-.38, cy+.38, RF+.15, RF+1.75)
        for s in (-1, 1):
            u, v = sorted((cy+s*.38, cy+s*.388))
            P.box(BLACK, cx-w/2+.06, cx+w/2-.06, u, v, RF+.35, RF+1.45)
        fans = [cx] if w < 1 else [cx-.42, cx+.42]
        for f in fans:
            P.box(BLACK, f-.30, f+.30, -.30+cy, .30+cy, RF+1.75, RF+1.80)
    for cx, cy, w in ((-68.3, -17.45, 1.6), (-64.2, -18.6, 1.5), (-37.6, -26.0, 2.4)):
        P.box(DARK, cx-w/2, cx+w/2, cy-.5, cy+.5, RF, RF+.95)
        P.box(DARK, cx-w/2-.2, cx+w/2+.2, cy-.7, cy+.7, RF+.95, RF+1.05)
    make(P, 'XZ_屋面_空调外机与风口', 'XZ_屋面', (-40, -30, 17.8), '数量和位置按航拍', '机组尺寸和细部为推定，管线未建', AIR)


# ---------------------------------------------------------------- 平台
def planter(P, Q, axis, outer, inward, s, line, low=None, ends=(False, False), kerb=None, soil=None):
    """一段花槽：外侧挡板写入 P，内沿和种植土写入 Q。s：外挡板范围。"""
    inner = outer+inward*1.0
    S.wall(P, axis, outer, inward, *s, line, low=low)
    a, b = kerb or s
    c, d = soil or (a, b)
    k = sorted((inner-inward*KERB, inner))
    m = sorted((outer+inward*WALL, inner-inward*KERB))
    sweep(Q, STONE, axis, *k, a, b, shifted(line, -.06), shifted(line, CURB))
    lo, hi = c+(KERB if ends[0] else 0), d-(KERB if ends[1] else 0)
    sweep(Q, SOIL, axis, *m, lo, hi, shifted(line, -.05), shifted(line, S.EARTH))
    for on, u, v in ((ends[0], c, c+KERB), (ends[1], d-KERB, d)):
        if on:
            sweep(Q, STONE, axis, *m, u, v, shifted(line, -.05), shifted(line, CURB))


SLABS = [(NW_O+WALL, NE_O-WALL, Y1, N_END), (X1+.001, HX1+.05, Y0-.001, Y1), (NE_O-WALL, S.OUT_W+WALL-.002, Y1, N_O-WALL), (NE_O-WALL, S.OUT_W+WALL-.002, S_O+WALL, Y0-.001),
         (HEAD_X, NE_O-WALL, S_END+WALL, Y0-.001), (SW_O+WALL, HEAD_X, SN_O-WALL, Y0-.001)]      # 楼梯顶级以西没有楼板
WALK = [(NW_O+1, NE_O-1, Y1, N_END), (X1+.001, EDGE_E, -44.0, -17.96), (NE_O-1, S.WX0, -17.96, N_O-1), (NE_O-1, S.WX0, S_O+1, -44.0), (S.WX0, S.WX1, -17.96, S.END_W),
        (S.WX0, S.WX1, -44.97, -44.0), (HEAD_X, NE_O-1, S_END+1, -44.0)]
NO_WALK = [(NE_O-1, NE_O, -17.96, N_END), (S.OUT_W, S.WX0, -17.96, S.END_W), (S.OUT_W, S.WX0, -47.2, -44.0), (NE_O-1, NE_O, S_END, -47.0), (X1, HEAD_X, W3_O, W3_O+1.0)]


def platform(log):
    walls = rects(WALK, NO_WALK+[(a-.16, b+.16, c-.16, d+.16) for a, b, c, d in WELLS])
    P = Build()
    recess = [(X1-.75, X1, -36.70, -31.20)]
    for x0, x1, y0, y1 in rects(SLABS, WELLS):
        P.box(WHITE, x0, x1, y0, y1, SOFFIT, DK-.045)
        P.box(SEAM, x0, x1, y0, y1, DK-.045, DK-.030)
    for y0, y1 in ((-17.96, S.END_W), (-44.97, -44.0)):       # 两座楼梯脚下的薄板，南立面标板底 30.850
        P.box(WHITE, S.OUT_W+WALL, S.OUT_E-WALL, y0, y1, DK-.20, DK-.045)
        P.box(SEAM, S.OUT_W+WALL, S.OUT_E-WALL, y0, y1, DK-.045, DK-.030)
    P.box(SEAM, HX1+.05, EDGE_E-.004, -44.0, -17.96, DK-.05, DK-.030)
    n = 0
    for x0, x1, y0, y1 in walls:
        e = min(x1, EDGE_E-.32)
        if e-x0 > .02:
            n += P.tiles(GRANITE, [(x0, y0), (e, y0), (e, y1), (x0, y1)], (EDGE_E-.32, -31.0), (1, 0), 1.2, .6, DK-.030, DK, .004)
    for y0, y1 in zip(cuts(-44.0, -17.96, 1.2), cuts(-44.0, -17.96, 1.2)[1:]):       # 大台阶顶边石
        P.box(STONE, EDGE_E-.316, EDGE_E, y0+.002, y1-.002, DK-.030, DK)
    P.box(STONE, EDGE_E-.004, EDGE_E, -44.0, -17.96, DK-.05, DK-.030)
    make(P, 'XZ_平台_楼板与铺地', 'XZ_平台', (-12, -31, DK), '轮廓按一层平面虚线，标高 31.050 按 STREAM 平面和南立面', '总平面写 31.10，未采用。板厚、铺地尺寸 1.2 × 0.6 m 为推定。北端接教学楼处敞开', f'{PLAN}；STREAM 一、二层平面 31.050；{AIR}')
    log['平台铺地'] = n

    P, Q = Build(), Build()
    f = flat(DK)
    foot = DK-.20
    planter(P, Q, 'y', NW_O, 1, (Y1+.02, N_END), f)
    planter(P, Q, 'y', NE_O, -1, (N_O, N_END), f, kerb=(-17.96, N_END), soil=(-17.96, N_END), ends=(True, False))
    Q.box(STONE, NE_O-WALL, NE_O, -17.96, N_O-1.0, DK-.06, DK+CURB)                  # 南端伸进平台的一段，两侧都是矮墙
    Q.box(STONE, NE_O-WALL, NE_O, N_O-1.0, N_O-.001, DK-.06, DK+S.EARTH-.02)
    planter(P, Q, 'x', N_O, -1, (NE_O, S.OUT_W), f)
    planter(P, Q, 'x', S_O, 1, (NE_O, S.OUT_W), f)
    planter(P, Q, 'y', NE_O, -1, (S_END, S_O), f, kerb=(S_END+1.0-KERB, -47.0), soil=(S_END+WALL, -47.0), ends=(False, True))
    Q.box(STONE, NE_O-WALL, NE_O, S_O+1.0, -47.0, DK-.06, DK+CURB)
    Q.box(STONE, NE_O-WALL, NE_O, S_O+.001, S_O+1.0, DK-.06, DK+S.EARTH-.02)
    planter(P, Q, 'x', W3_O, 1, (X1+.02, SW_O), f, kerb=(X1+.02, HEAD_X), soil=(X1+.02, HEAD_X-KERB))
    planter(P, Q, 'y', SW_O, 1, (SN_O, W3_O), f, kerb=(SN_O-1.0, W3_O+1.0-KERB), soil=(SN_O-.78, W3_O+WALL))
    line = chain([(m, z) for m, z in DOWN_POINTS])
    box = FOOT_X-.60
    planter(P, Q, 'x', SN_O, -1, (box, SW_O), line, low=0, kerb=(box, HEAD_X-KERB), soil=(box, SW_O), ends=(True, False))
    planter(P, Q, 'x', S_END, 1, (box, NE_O-WALL), line, low=0, kerb=(box, NE_O-1.0), soil=(box, NE_O-1.0+KERB), ends=(True, False))
    for y0, y1, o, i in ((-17.96, S.END_W, S.OUT_W, 1), (-17.96, S.END_W, S.OUT_E, -1)):          # 西侧大楼梯花槽的水平延伸
        inner = S.WX0 if i > 0 else S.WX1
        S.wall(P, 'y', o, i, y0, y1, f, low=foot)
        k = sorted((inner, inner-i*KERB))
        m = sorted((o+i*WALL, inner-i*KERB))
        Q.box(STONE, *k, y0, y1, DK-.06, DK+CURB)
        Q.box(SOIL, *m, y0+KERB, y1, DK-.05, DK+S.EARTH)
        Q.box(STONE, *m, y0, y0+KERB, DK-.05, DK+CURB)
    make(P, 'XZ_平台_白色挡板', 'XZ_平台', (-12, -31, DK), '位置和 1.0 m 总宽按平面虚线，外观按实景', '挡板高度沿用 STREAM 南平台，板缝为推定', f'{PLAN}；{AIR}；{UNDER}；{P39}')
    make(Q, 'XZ_平台_花槽内沿与土面', 'XZ_平台', (-12, -31, DK), '位置按平面和航拍', '内沿高 0.45 m 沿用 STREAM 南平台；绿篱按用户规则未建', f'{PLAN}；{AIR}；{P39}')

    P = Build()
    k, c = 0, KERB/2
    deck = along(f, 0)
    up = along(line, 0)
    k += guard(P, [(NW_O+1-c, Y1+.04), (NW_O+1-c, N_END-.03)], deck)
    k += guard(P, [(NE_O-1+c, N_END-.03), (NE_O-1+c, -17.96+c), (NE_O-c, -17.96+c), (NE_O-c, N_O-1+c), (S.OUT_W-.03, N_O-1+c)], deck)
    k += guard(P, [(S.OUT_W-.03, S_O+1-c), (NE_O-c, S_O+1-c), (NE_O-c, -47.0-c), (NE_O-1+c, -47.0-c), (NE_O-1+c, S_END+1-c), (box+.03, S_END+1-c)], up)
    k += guard(P, [(X1+.04, W3_O+1-c), (HEAD_X-c, W3_O+1-c), (HEAD_X-c, SN_O-1+c), (box+.03, SN_O-1+c)], up)
    for x, end in ((S.WX0-c, S.END_W), (S.WX1+c, S.END_W)):
        k += guard(P, [(x, end+c-.04), (x, -17.96+c)], deck)
    for y in (-17.96, -44.0):                                 # 平台与侧台阶之间，直接立在地面上
        inset = -.08 if y > -30 else .08
        k += guard(P, [(S.OUT_E+.02, y+inset), (EDGE_E-.05, y+inset)], deck, dz=.0, top=1.20)
    make(P, 'XZ_平台_不锈钢栏杆', 'XZ_平台', (-12, -31, DK+1), '走向按航拍和实景，外观按实景',
         '立杆间距和固定为推定。照片中平台南北两侧的几扇活动栏杆后面是约 4 m 落差，按关闭的固定栏杆做', f'{AIR}；{P39}；{CANTEEN_P}；{P15}')
    log['栏杆立杆'] = k

    P = Build()                                               # 采光井
    for x0, x1, y0, y1 in WELLS:
        e = .15
        for a, b, c, d in ((x0-e, x1+e, y0-e, y0), (x0-e, x1+e, y1, y1+e), (x0-e, x0, y0, y1), (x1, x1+e, y0, y1)):
            P.box(STONE, a, b, c, d, DK-.03, DK+.15)
        for a, b, c, d in ((x0, x1, y0, y0+.03), (x0, x1, y1-.03, y1), (x0, x0+.03, y0+.03, y1-.03), (x1-.03, x1, y0+.03, y1-.03)):
            P.box(WHITE, a, b, c, d, SOFFIT-.02, DK+.13)
        h = e/2
        for a, b in (((x0-h, y0-h), (x1+h, y0-h)), ((x0-h, y1+h), (x1+h, y1+h)), ((x0-h, y0-h), (x0-h, y1+h)), ((x1+h, y0-h), (x1+h, y1+h))):
            glass_guard(P, a, b, DK+.15, 1.05, ends=a[0] != b[0])
    make(P, 'XZ_平台_采光井与玻璃栏板', 'XZ_平台', (-15.7, -31, DK), '两个洞口按平面虚线，玻璃栏板按实景', '栏板高度 1.2 m 和分格为推定', f'{PLAN}；{AIR}；references/ref_00.jpg')

    P = Build()                                               # 盖缝和排水沟
    for a, b, c, d in ((HX1-.70, HX1-.50, -43.7, -18.26), (X1+.05, NE_O-1.03, -18.06, -17.90), (NE_O+.03, S.OUT_W-.03, -18.06, -17.90), (HEAD_X+.03, S.OUT_W-.03, -44.06, -43.90)):
        P.box(SLOT, a, b, c, d, DK-.02, DK+.002)
    make(P, 'XZ_平台_变形缝与排水沟盖', 'XZ_平台', (-10, -31, DK), '走向按航拍中的深色直线', '宽度和盖板做法为推定', AIR)


def under(log):
    """平台下面：柱、梁。"""
    P = Build()
    cols = [(x, y) for x in (-29.35, -22.35, -13.85) for y in (4.44, -3.36, -9.65, -15.96)]
    cols += [(x, y) for x in (-31.44, -22.35, -13.85) for y in (-50.74, -56.17)]
    thin = [(-3.52, -17.12), (.46, -17.12), (-3.54, -44.75), (.55, -44.75)]
    for x, y in cols:
        head = SOFFIT-.55
        if x < HEAD_X-1:                                      # 下行楼梯下的两根，顶到梯板
            head = DOWN(x)-.75 if y < -49 else head
        column(P, x, y, 0, head+.02 if y > -49 or x > HEAD_X-1 else head)
    for x, y in thin:
        column(P, x, y, 0, DK-.20+.01)
    make(P, 'XZ_平台_架空层柱', 'XZ_平台', (-15, -25, 2.5), '柱位按一层平面，外观按实景', '断面 0.60 m 按平面；分缝沿用 STREAM 南平台', f'{PLAN}；{UNDER}')
    P = Build()
    z0, z1, w = SOFFIT-.55, SOFFIT+.01, .15
    X = lambda y, a, b: P.box(PLASTER, a, b, y-w, y+w, z0, z1)
    Y = lambda x, a, b: P.box(PLASTER, x-w, x+w, a, b, z0+.001, z1)
    for y in (4.44, -3.36, -9.65, -15.96):
        X(y, NW_O+WALL+.02, NE_O-WALL-.02)
    for x in (-29.35, -22.35, -13.85):
        marks = [Y1+.02]+[v for y in (-15.96, -9.65, -3.36, 4.44) for v in (y-w, y+w)]+[N_END-.02]
        for a, b in zip(marks[::2], marks[1::2]):
            Y(x, a, b)
    for y in (AY[6], AY[5]+.25, AY[3], AY[1]-.20, AY[0]):
        X(y, XE+.02+(.65 if abs(y-AY[3]) < .5 else .65), HX0-.02)
    for y in (-50.74, -56.17):
        X(y, SW_O+WALL+.02 if y > -51 else HEAD_X-.4, NE_O-WALL-.02)
    for x in (-22.35, -13.85):
        Y(x, -56.17+w, -50.74-w)
        Y(x, -50.74+w, S_O+WALL+.02 if x > -20 else -44.3)
    make(P, 'XZ_平台_架空层梁', 'XZ_平台', (-15, -25, 4.6), '主梁沿柱网', '梁高 0.55 m、宽 0.30 m 为推定，照片只看得清食堂走道下的梁格；次梁、灯具和管线未建', f'{UNDER}；{PLAN}')


def descend(log):
    """南端下行楼梯，36 级。"""
    P = Build()
    y0, y1 = S_END+WALL, SN_O-WALL
    line = chain([(m, z) for m, z in DOWN_POINTS])
    under_ = shifted(line, -.45, 0.)
    sweep(P, BACK, 'x', y0, y1, FOOT_X+.02, HEAD_X, under_, shifted(line, -.17, .004))
    walk = S_END+1.0, SN_O-1.0
    marks = cuts(*walk, 1.2)
    n = 0
    for x0, x1, z in TREADS:
        for u, v in zip(cuts(x0, x1, 1.0), cuts(x0, x1, 1.0)[1:]):
            for i, (a, b) in enumerate(zip(marks, marks[1:])):
                P.box(STONE, u+.0005, v-.0005, a+(.0015 if i else 0), b-(.0015 if i < len(marks)-2 else 0), max(z-.20, -.05), z)
        n += 1
    P.box(STONE, HEAD_X-.012, HEAD_X, *walk, DK-.20, DK)
    make(P, 'XZ_平台_南端下行楼梯', 'XZ_平台', (-31, -53.4, 2.7), '底跑 8 级和平台按一层平面，上部三跑和两个平台由航拍反算，合计 36 级，每级 0.151 m',
         '第二、三跑各 10 级为推算，照片数不清。石材分块为推定', f'{PLAN}；{AIR}；{UNDER}')
    P = Build()
    tops = lambda s: next((z for a, b, z in TREADS if a <= s < b), 0. if s < FOOT_X else DK)
    x = FOOT_X
    for k, m in enumerate(FLIGHTS):
        a, b = x-.12, x+.30*(m-1)+.22
        handrail(P, 'x', (walk[0]+walk[1])/2, a, b, line, tops)
        x += .30*(m-1)+(LAND[k] if k < 3 else 0)
    make(P, 'XZ_平台_南端下行楼梯_中间扶手', 'XZ_平台', (-31, -53.4, 3.6), '每跑中间一道，按航拍', '样式沿用 STREAM 西侧大楼梯', AIR)
    log['下行楼梯'] = dict(级数=sum(FLIGHTS), 级高=round(RISE, 4), 净宽=round(walk[1]-walk[0], 2))


DOWN_POINTS = [(FOOT_X-.30, 0.)]+_marks[1:]


def hall(log):
    """报告厅外壳。"""
    P = Build()
    z1 = SOFFIT
    W = Face(P, 'y', HX0, -1)
    d1, d2 = (-21.20, -19.25, FL1, 2.85), (-36.90, -34.95, -.59, 2.10)
    W.wall(BRICK, Y0+.30, Y1-.30, -.70, z1, [(*d[:3], d[3]+.05) for d in (d1, d2)])
    for d in (d1, d2):
        W.door(*d, head=2.5, solid=True)
        W.box(DARK, d[0]-.05, d[1]+.05, -.30, .06, d[3], d[3]+.05)
    W.box(STONE, d1[0]-.2, d1[1]+.2, 0, .55, -.05, FL1-.015)
    Face(P, 'x', Y1, 1).wall(BRICK, HX0, HX1, -.05, z1)
    Face(P, 'x', Y0, -1).wall(BRICK, HX0, HX1, -.05, z1)
    Face(P, 'y', HX1, 1).wall(CONCRETE, Y0+.30, Y1-.30, -.05, z1)
    make(P, 'XZ_报告厅_外墙与门', 'XZ_报告厅', ((HX0+HX1)/2, -31, 2.5), '外墙和两樘西门按一层平面，下沉门口标高 -0.740', '灰砖按平台下实景推定，没有近照；照片中局部镂空砖未建。室内未建，门为不透明', f'{PLAN}；{UNDER}')


# ---------------------------------------------------------------- 文件
def materials():
    with bpy.data.libraries.load(str(STREAM), link=False) as (src, dst):
        missing = [m for m in USED if m not in src.materials]
        assert not missing, missing
        dst.materials = list(USED)
    def turf(name, a, b, rough, note, scale):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Roughness'].default_value = rough
        uv, noise, ramp = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeValToRGB')
        uv.uv_map = V.UV
        noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = scale, 8
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .68
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*a, 1), (*b, 1)
        nt.links.new(uv.outputs[0], noise.inputs['Vector'])
        nt.links.new(next(o for o in noise.outputs if o.type == 'VALUE'), ramp.inputs[0])
        nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
        m.diffuse_color = (*[(u+v)/2 for u, v in zip(a, b)], 1)
        m['依据'], m['未核实'] = note, '颜色目测；程序纹理，没有引擎贴图'
    turf(ROOFTURF, (.10, .085, .04), (.20, .17, .09), .97, AIR, 30)
    m = bpy.data.materials.new(SCREEN)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.006, .007, .009, 1), .28
    m.diffuse_color = (.02, .022, .03, 1)
    m['依据'], m['未核实'] = SCREEN_P, '画面不建，按用户要求为黑屏'
    m = bpy.data.materials[STONE].copy()                      # 照片中铺地比踏步石材深一档
    m.name = GRANITE
    for k in list(m.keys()):
        del m[k]
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(p.inputs['Base Color'].links):
        m.node_tree.links.remove(l)
    p.inputs['Base Color'].default_value = (.30, .31, .32, 1)
    p.inputs['Roughness'].default_value = .82
    m.diffuse_color = (.40, .41, .42, 1)
    m['依据'], m['未核实'] = f'{P39}、{CANTEEN_P} 目测', '石材品种未知'
    return turf


def build():
    log = {}
    materials()
    top = bpy.data.collections.new('行政楼')
    bpy.context.scene.collection.children.link(top)
    for n in ('XZ_外立面', 'XZ_屋面', 'XZ_结构与楼板', 'XZ_平台', 'XZ_报告厅'):
        c = bpy.data.collections.new(n)
        top.children.link(c)
    lower(log)
    upper(log)
    inside(log)
    roof(log)
    platform(log)
    under(log)
    descend(log)
    hall(log)
    return log


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]) if args else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    log = build()
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    s.unit_settings.system = 'METRIC'
    s['版本'], s['标高'] = f'{VERSION} | 行政楼、31.05 平台、报告厅外壳、南端下行楼梯', 'Z=0 对应绝对标高 25.60 m'
    s['未建'] = '房间隔墙和装修、报告厅室内、管线灯具、绿篱、镂空砖'
    for o in bpy.data.objects:
        print('OBJ', o.name, len(o.data.polygons), flush=True)
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
