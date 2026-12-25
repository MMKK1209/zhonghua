"""教学楼单体 0.1.0：三栋楼和东侧长廊的外观、五层外廊、楼梯、屋顶、南院大台阶、三处二层平台、三部加装电梯、五座连桥。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_1_0.py [-- 输出.blend]

坐标与 STREAM 相同：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。平面数据在 teaching_plan.py，照片机位在 photo_cameras_teaching_0_1_0.py。
用户 2026-12-25 定：三层以上层高 3.90 m；连桥桥面水平，高差在靠教学楼的一段用台阶解决；北楼一层做教室；家具、洁具、装修、标牌、植物、温室不做。
"""
from collections import defaultdict
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_v6_9_2 as V
import stream_v6_9_3 as S
from admin_0_1_0 import Face, rects
from stream_v6 import TURN
from stream_v6_9_2 import Build, cuts
import teaching_plan as T
from teaching_plan import BUMP, CX, CXI, EW, F, GROUND, M0, M1, N0, N1, N2, S0, S1, X, Y, ceil, top

ROOT = Path(__file__).resolve().parents[1]
STREAM = ROOT/'models/blender/STREAM_V6_9_3.blend'
ADMIN = ROOT/'models/blender/Admin_0_2_1.blend'
OUT = ROOT/'models/blender/Teaching_0_1_0.blend'
VERSION, TAG = '0.1.0', '教学楼 0.1.0'
FLOORS = ['1F', '2F', '3F', '4F', '5F']

# ---------------------------------------------------------------- 依据
PLAN = '教学楼一层平面 references/ref_bd.jpg'
AIR = '西校区局部半鸟瞰 references/微信图片_20261224174537_90_16.jpg'
AIR2 = '西北鸟瞰 references/ref_17.jpg'
SW, YARD, EAST = ('有方项目页 '+V.SITE+f' references/{n}.jpg' for n in ('20230106205819youfang38', '20230106205821youfang64', '20230106205824youfang51'))
JX = lambda *n: '现场照片 references/教学楼/'+'、'.join(f'jx{i:02d}' for i in n)
BRIDGE = 'STREAM 二至四层平面 references/stream_68、69、70.jpg'
USER = '用户 2026-12-25 指定'
COPY = '二至五层没有平面，照搬一层，用户 2026-12-25 同意'

# ---------------------------------------------------------------- 材质
WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK, MESH = V.WHITE, V.PLASTER, V.RED, V.SEAM, V.DARK, V.GLASS, V.BRICK, V.MESH
STONE, STEEL, CONCRETE, PAVING = S.STONE, S.STEEL, S.CONCRETE, V.PAVING
FLOOR, BORDER, FLAT = 'ST_水磨石_米灰水磨石', 'ST_水磨石_烟灰水磨石', 'ST_涂料_白色平整饰面'
LED, LIFT_STEEL, LIFT_DARK = 'ST_专项_线灯扩散面', 'ST_金属_厅门拉丝板', 'ST_涂料_深灰铝型材'
USED = [WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK, MESH, STONE, STEEL, CONCRETE, PAVING, FLOOR, BORDER, FLAT, LED, LIFT_STEEL, LIFT_DARK]
ROOFTURF = 'XZ_专项_屋顶草皮'
COAT, MAUVE, GREEN, CREAM, GREY, LEAF, TILE, SOFFIT, STRIP, MESHRED, BLUE = ('JX_涂料_外檐浅暖灰', 'JX_涂料_紫灰墙面', 'JX_涂料_墨绿墙面', 'JX_涂料_米白墙面', 'JX_涂料_柱面浅灰',
                                                                       'JX_涂料_米灰门扇', 'JX_瓷砖_灰墙砖', 'JX_金属_穿孔吊顶', 'JX_涂料_西山墙淡紫板', 'JX_金属_藕红穿孔板', 'JX_玻璃_电梯井蓝玻璃')
TILE_H, SKIN, RAIL = 1.20, .015, 1.205
SWING = pi*85/180                                             # 再开大，执手会碰到门洞凹口的侧墙
COLL = {}


def materials():
    for src_file, names in ((STREAM, USED), (ADMIN, [ROOFTURF])):
        with bpy.data.libraries.load(str(src_file), link=False) as (src, dst):
            missing = [m for m in names if m not in src.materials]
            assert not missing, missing
            dst.materials = list(names)
    bsdf = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

    def plain(name, colour, rough, note, unknown='颜色由照片目测，没有引擎贴图', alpha=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = bsdf(m)
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*colour, 1), rough
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = note, unknown
        return m, p
    plain(COAT, (.60, .565, .535), .85, f'{SW}；{YARD}')
    plain(MAUVE, (.265, .225, .225), .88, JX(1, 16, 17))
    plain(GREEN, (.050, .125, .105), .85, f'{JX(15, 23)}；{YARD}')
    plain(CREAM, (.52, .50, .44), .88, YARD)
    plain(GREY, (.47, .46, .45), .85, YARD)
    plain(LEAF, (.50, .46, .39), .5, f'{SW}；{JX(2, 21)}')
    plain(STRIP, (.56, .50, .50), .45, f'{SW}；{JX(5)}')
    m, p = plain(BLUE, (.02, .16, .36), .04, JX(10, 22), '玻璃颜色和透明度目测')
    p.inputs['Transmission Weight'].default_value = .75
    p.inputs['IOR'].default_value = 1.45
    m.diffuse_color = (.05, .25, .5, .6)

    m, p = plain(TILE, (.20, .195, .195), .38, f'{JX(8, 16, 17)}；{SW}', '砖格 0.45 × 0.15 m 按照片估计，颜色目测')
    nt = m.node_tree
    uv, scale, brick, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
    uv.uv_map = V.UV
    scale.inputs['Scale'].default_value = (V.PITCH,)*3
    for k, v in (('Color1', (.205, .20, .20, 1)), ('Color2', (.185, .18, .182, 1)), ('Mortar', (.42, .41, .40, 1)), ('Scale', 1.), ('Mortar Size', .003), ('Mortar Smooth', .1), ('Brick Width', .45), ('Row Height', .15)):
        brick.inputs[k].default_value = v
    brick.offset = 0.
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = .3, .002, True
    link = nt.links.new
    link(uv.outputs[0], scale.inputs[0])
    link(scale.outputs[0], brick.inputs[0])
    link(brick.outputs[0], p.inputs['Base Color'])
    link(brick.outputs[1], bump.inputs['Height'])
    link(bump.outputs[0], p.inputs['Normal'])

    # 吊顶：0.12 m 一格的长圆孔，不透明贴图
    n = 256
    u, v = np.meshgrid((np.arange(n)+.5)/n*.12, (np.arange(n)+.5)/n*.12)
    a = np.zeros((n, n))
    for i in range(6):
        for j in range(3):
            cx, cy = .01+.02*i, .02+.04*j
            dy = np.maximum(np.abs(v-cy)-.009, 0)
            a = np.maximum(a, np.clip((.0055-np.hypot(u-cx, dy))/.0006+.5, 0, 1))
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = (.80*(1-a)+.09*a)[..., None]
    im = bpy.data.images.new('JX_穿孔吊顶', n, n)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    m, p = plain(SOFFIT, (.74, .735, .72), .5, f'{JX(1, 16)}；{SW}', '孔型和孔距按近景照片估计，孔用贴图表示')
    nt = m.node_tree
    uv, scale, tex = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexImage'))
    uv.uv_map, tex.image = V.UV, im
    scale.inputs['Scale'].default_value = (V.PITCH/.12,)*3
    nt.links.new(uv.outputs[0], scale.inputs[0])
    nt.links.new(scale.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs['Color'], p.inputs['Base Color'])

    m = bpy.data.materials[MESH].copy()
    m.name = MESHRED
    for k in list(m.keys()):
        del m[k]
    bsdf(m).inputs['Base Color'].default_value = m.diffuse_color = (*bpy.data.materials[RED].diffuse_color[:3], 1)
    m['依据'], m['未核实'] = EAST, '孔型沿用 STREAM 露台穿孔板'


def make(P, name, col, origin, sure, unknown, source):
    if not P.bm.verts:
        P.bm.free()
        return None
    P.bm.normal_update()
    o = P.make(name, COLL[col], origin, sure, unknown, source)
    assert o.name == name, (o.name, name)
    for k in list(o.keys()):
        if '复核' in k:
            del o[k]
    o['版本'] = TAG
    o.data.name = 'ME_'+name[3:]
    return o


# ---------------------------------------------------------------- 楼层平面格网
def polygons(k, inset):
    """楼面范围的矩形并集。inset：各敞开边向里收多少。"""
    i = inset
    return [(-92.29, EW[0], S0+i, S1-i), (CX+i, EW[0], S1-i-.001, N0+i+.001), (-85.09, CX+i+.001, M0+i, M1-i), (-82.11, EW[0], N0+i, N1-i), (BUMP+i, EW[0], N1-i-.001, N2-i)]


def here(k):
    """本层的门窗洞。"""
    return [o for o in T.OPEN if k == 0 or not o[4].get('first')]


class Grid:
    """own：0 空，1 墙，2 柱，3 山墙和东墙，4 门窗洞。"""

    def __init__(self, k, extra=()):
        self.walls = [r for _, r in T.WALLS]+([r for _, r in T.FIRST] if k == 0 else [o[3] for o in T.OPEN if o[4].get('first') is True])
        self.cols = [(x-u, x+u, y-v, y+v) for c in T.COLS.values() for x, y, u, v in c]
        self.ext = [(*r[:2], r[2], r[3]) for r in T.GAB.values()]+[(EW[0], EW[2], *T.EAST_Y)]
        self.open = [o[3] for o in here(k)]
        self.floor = polygons(k, 0)
        grown = [self.grow(r) for r in self.walls+self.cols+self.ext+self.open]
        rs = [*self.walls, *self.cols, *self.ext, *self.open, *self.floor, *grown, *extra]
        self.xs = np.unique(np.round([v for r in rs for v in r[:2]], 4))
        self.ys = np.unique(np.round([v for r in rs for v in r[2:]], 4))
        self.cx, self.cy = (self.xs[1:]+self.xs[:-1])/2, (self.ys[1:]+self.ys[:-1])/2
        self.own = np.zeros((len(self.cx), len(self.cy)), 'i1')
        for n, rr in ((1, self.walls), (4, self.open), (2, self.cols), (3, self.ext)):
            for r in rr:
                self.own[self.at(r)] = n
        self.on = self.mask(self.floor)
        free = (self.own == 0) & self.on
        m = np.zeros_like(free)
        m[self.cell(-60, 19)] = True
        while True:                                           # 从南楼北外廊漫开，得到外廊、长廊、门厅和梯间
            q = m.copy()
            q[1:] |= m[:-1]
            q[:-1] |= m[1:]
            q[:, 1:] |= m[:, :-1]
            q[:, :-1] |= m[:, 1:]
            q &= free
            if (q == m).all():
                break
            m = q
        self.out, self.room = m, free & ~m

    @staticmethod
    def grow(r, d=SKIN):
        return r[0]-d, r[1]+d, r[2]-d, r[3]+d

    def at(self, r):
        i, j = np.searchsorted(self.xs, np.round(r[:2], 4)-1e-6), np.searchsorted(self.ys, np.round(r[2:], 4)-1e-6)
        return slice(*i), slice(*j)

    def cell(self, x, y):
        return int(np.searchsorted(self.xs, x))-1, int(np.searchsorted(self.ys, y))-1

    def mask(self, rr):
        m = np.zeros((len(self.cx), len(self.cy)), bool)
        for r in rr:
            m[self.at(r)] = True
        return m

    def rects(self, mask):
        out, live = [], {}
        for j in range(mask.shape[1]+1):
            new = {}
            if j < mask.shape[1]:
                c = np.flatnonzero(np.diff(np.concatenate(([0], mask[:, j].astype(int), [0]))))
                for a, b in zip(c[::2], c[1::2]):
                    new[a, b] = live.pop((a, b), j)
            out += [(float(self.xs[a]), float(self.xs[b]), float(self.ys[s]), float(self.ys[j])) for (a, b), s in live.items()]
            live = new
        return out


def zone(r):
    y = (r[2]+r[3])/2
    x = (r[0]+r[1])/2
    if x > CX-.02:
        return '长廊'
    return '南楼' if y < S1+.1 else '中楼' if y < M1+.1 else '北楼'


ZONES = {'南楼': (-57, 13), '中楼': (-54, 57), '北楼': (-52, 94), '长廊': (-17, 53)}


def sill(kind, k):
    """洞口相对楼面的上下沿。"""
    if kind in ('door', 'louver'):
        return 0., 2.80 if k == 0 else 2.60
    if kind == 'window':
        return .75, 2.85 if k == 0 else 2.60
    if kind == 'high':
        return 1.75, 2.55
    return 0., 2.20                                           # 电梯厅门


# ---------------------------------------------------------------- 墙
def walls(k, log):
    ceilpoly = polygons(k, .30)
    wells = [T.well(s) for n, s in T.STAIRS.items() if k < 4 or s.get('roof')]
    g = Grid(k, wells+ceilpoly)
    z0, z1 = F[k], top(k)
    core, skin = defaultdict(Build), defaultdict(Build)
    for r in g.rects(g.own == 1):
        core[zone(r)].box(PLASTER, *r, z0, z1)
    outer = g.on | ((g.cx > CX-.05) & (g.cx < CX))[:, None]     # 长廊的柱比边梁凸出 15 mm
    for r in g.rects((g.own == 2) & outer):
        core[zone(r)].box(GREY, *r, z0, z1)
    fronts = []
    for (b, kind, axis, r, p) in here(k):
        lo, hi = sill(kind, k)
        if lo:
            core[zone(r)].box(PLASTER, *r, z0, z0+lo)
        core[zone(r)].box(PLASTER, *r, z0+hi, z1)
        for s in (-1, 1):
            q = list(r)
            if axis == 'x':
                q[2:] = (r[2]-SKIN, r[2]) if s < 0 else (r[3], r[3]+SKIN)
            else:
                q[:2] = (r[0]-SKIN, r[0]) if s < 0 else (r[1], r[1]+SKIN)
            fronts.append((tuple(q), lo, hi, zone(r)))
    inwell = g.mask(wells)
    ringed = g.mask([q for q, *_ in fronts])
    ring = (g.mask([g.grow(r) for r in g.walls+g.cols+g.ext]) | ringed) & (g.own == 0) & g.on
    colring = g.mask([g.grow(r) for r in g.cols]) & ~g.mask([g.grow(r) for r in g.walls]) & (g.cx > CX-.05)[:, None]      # 长廊的柱是浅灰，教室外墙上的柱与墙同色
    gable = g.mask([g.grow(r) for r in T.GAB.values()]) & ~g.mask([g.grow(r) for r in g.walls+g.cols])
    eastw = np.broadcast_to((g.cx > EW[0]-SKIN)[:, None], ring.shape) & ~g.mask([g.grow(r) for r in g.walls+g.cols])
    gr = np.zeros_like(ring)
    for b, x in T.green.items():
        y0, y1 = {'南楼': (0, S1), '中楼': (M0, M1), '北楼': (N0, 200)}[b]
        gr |= ((g.cx > x)[:, None] & ((g.cy > y0) & (g.cy < y1))[None])
    gr |= np.broadcast_to((g.cx > CX)[:, None], ring.shape)
    holes = T.east_holes(k)                                   # 东墙洞口处没有内饰面
    for h in holes:
        eastw &= ~((g.cy > h[0]) & (g.cy < h[1]))[None]
    full = np.zeros_like(ring)
    for h in holes:
        full |= (g.cx > EW[0]-SKIN)[:, None] & ((g.cy > h[0]) & (g.cy < h[1]))[None]
    colour = [(GREY, colring), (CREAM, eastw), (GREEN, gr & ~colring & ~eastw), (MAUVE, ~gr & ~colring & ~eastw)]
    base = ring & g.out & ~gable & ~full
    hidden = []
    for mat, sel in colour:
        for deep in (False, True):
            m = base & sel & (inwell if deep else ~inwell)
            for r in g.rects(m & ~ringed):
                P = skin[zone(r)]
                P.box(TILE, *r, z0, z0+TILE_H)
                P.box(mat, *r, z0+TILE_H, F[k+1]-.032 if deep else z1-.001)
        cell = base & sel & ringed
        for q, lo, hi, b in fronts:                           # 门窗上下的墙面
            m = np.zeros_like(cell)
            at = g.at(q)
            m[at] = cell[at]
            for r in g.rects(m):
                P = skin[b]
                if lo:
                    P.box(TILE, *r, z0, z0+min(lo, TILE_H))
                    if lo > TILE_H:
                        P.box(mat, *r, z0+TILE_H, z0+lo)
                P.box(mat, *r, z0+hi, z1-.001)
    for r in g.rects(ring & g.room & g.mask([g.grow(q) for q in T.GAB.values()]) & ~g.mask([g.grow(q) for q in g.walls+g.cols])):       # 教室靠西山墙的一面抹白
        skin[zone(r)].box(PLASTER, *r, z0, z1-.001)
    where = PLAN if k == 0 else f'{PLAN}；{COPY}'
    for b, P in core.items():
        make(P, f'JX_{FLOORS[k]}_{b}_墙体与柱', '墙体', (*ZONES[b], z0), '位置和厚度按一层平面，柱误差 0.06 m 内' if k == 0 else COPY,
             ('一层平面画成架空，照片是封闭教室，隔墙照搬中楼；厕所隔墙为推定' if b == '北楼' else '墙体材料未知') if k == 0 else '本层没有平面，隔墙和门窗为推定', where+(f'；{JX(19, 20, 21, 23)}' if b == '北楼' else ''))
    for b, P in skin.items():
        make(P, f'JX_{FLOORS[k]}_{b}_外廊墙砖与涂料', '墙体', (*ZONES[b], z0), '墙砖高 1.2 m 由西南角照片量得，颜色按照片', '砖格、颜色分界和上层做法为推定', f'{SW}；{YARD}；{JX(8, 16, 17, 23)}')

    # 吊顶
    m = g.mask(ceilpoly) & g.out & ~ring
    P = defaultdict(Build)
    c0 = z0+ceil(k)
    for r in g.rects(m & ~inwell):
        P[zone(r)].box(SOFFIT, *r, c0, c0+.02)
    for r in g.rects(g.room):
        P[zone(r)].box(FLAT, *r, z1-.02, z1+.002)
    for n, s in T.STAIRS.items():                             # 梯口处吊顶到楼板之间的封板
        if k == 4 and not s.get('roof'):
            continue
        a, b, c, d = T.well(s)
        y, q = s['start'], -s['way']*.06
        P[n[:2]].box(PLASTER, a+.02, b-.02, *sorted((y+s['way']*.004, y+q)), c0-.02, F[k+1]-.032)
    for b, q in P.items():
        make(q, f'JX_{FLOORS[k]}_{b}_平顶', '吊顶', (*ZONES[b], c0), '外廊穿孔吊顶按照片，净高 2.70 m（一层 3.00 m）由边梁位置推得', '吊顶以上的管线未建；教室和厕所只做板底刷白', f'{JX(1, 16)}；{SW}')

    # 筒灯
    L = defaultdict(Build)
    n = 0
    for name, axis, plane, out, a, b in T.EDGES:
        for d in ((1.55,) if axis == 'x' else (2.6, 5.9)):
            for s in cuts(a+1.2, b-1.2, 3.0):
                x, y = (s, plane-out*d) if axis == 'x' else (plane-out*d, s)
                r = (x-.07, x+.07, y-.07, y+.07)               # 四角都落在吊顶上才放
                if name == '北楼东北侧' or not all((m & ~inwell)[g.cell(u, v)] for u in r[:2]+(x,) for v in r[2:]+(y,)):
                    continue
                L[zone(r)].box(WHITE, *r, c0-.012, c0+.001)
                L[zone(r)].box(LED, x-.055, x+.055, y-.055, y+.055, c0-.014, c0-.0121)
                n += 1
    for b, q in L.items():
        make(q, f'JX_{FLOORS[k]}_{b}_外廊筒灯', '吊顶', (*ZONES[b], c0), '照片可见外廊有一排筒灯，长廊有两排', '间距 3 m 和尺寸为推定', f'{YARD}；{JX(23)}')
    log[f'{FLOORS[k]} 筒灯'] = n
    return g


# ---------------------------------------------------------------- 门窗
SHARED = {}


def place(key, build, name, col, origin, turn, sure, unknown, source):
    """同规格的门共用一份网格。turn：绕竖轴转角。"""
    if key not in SHARED:
        P = Build()
        build(P)
        o = make(P, name, col, (0, 0, 0), sure, unknown, source)
        o.data.name = 'ME_门_'+key
        SHARED[key] = o.data
    else:
        o = bpy.data.objects.new(name, SHARED[key])
        assert o.name == name, (o.name, name)
        COLL[col].objects.link(o)
        o['依据'], o['可信度'], o['未核实'], o['版本'] = source, sure, unknown, TAG
    o.matrix_world = TURN.to_4x4() @ Matrix.Translation(Vector((-70, 50, 0))+Vector(origin)) @ Matrix.Rotation(turn, 4, 'Z')
    return o


def leaf(P, w, h, hand, slit=True):
    """门扇，铰链在原点。hand=1 向 +x 伸，-1 向 -x 伸。关闭时板面在 y = -0.045…0，朝 +y 开。"""
    B = lambda mat, a, b, c, d, z0, z1: P.box(mat, *sorted((hand*a, hand*b)), c, d, z0, z1)
    t = .045
    if slit:
        s0, s1 = w-.24, w-.14
        for a, b, c, d in ((.003, s0, .008, h), (s1, w-.002, .008, h), (s0, s1, .008, 1.05), (s0, s1, 1.75, h)):
            B(LEAF, a, b, -t, 0, c, d)
        B(GLASS, s0, s1, -t+.018, -.018, 1.05, 1.75)
    else:
        B(LEAF, .003, w-.002, -t, 0, .008, h)
    g = w-.07
    for c, d, n in ((0, .008, 1), (-t-.008, -t, -1)):
        B(STEEL, g-.022, g+.022, c, d, .92, 1.10)
        u, v = sorted((d if n > 0 else c, (d if n > 0 else c)+n*.03))
        B(STEEL, g-.010, g+.010, u, v, 1.02, 1.04)
        u, v = sorted(((d if n > 0 else c)+n*.03, (d if n > 0 else c)+n*.045))
        B(STEEL, g-.115, g+.010, u, v, 1.02, 1.04)


def doors(k, log):
    n = defaultdict(int)
    for b, kind, axis, r, p in here(k):
        if kind != 'door':
            continue
        s0, s1 = r[:2] if axis == 'x' else r[2:]
        d0, d1 = r[2:] if axis == 'x' else r[:2]
        w, h = round(s1-s0, 3), sill('door', k)[1]
        n[b] += 1
        no = f'JX_{FLOORS[k]}_{b}_M{n[b]:02d}'
        out = p['swing']                                      # 门扇开向：沿墙法线的正或负
        face = d1 if out > 0 else d0                          # 门扇贴开启一侧
        head, f = 2.05, .05
        deep = d1-d0
        # 局部坐标：x 沿墙，y 指向开启侧。墙沿 x、向 +y 开时不转
        turn = {('x', 1): 0, ('x', -1): pi, ('y', 1): -pi/2, ('y', -1): pi/2}[axis, out]
        mid = (s0+s1)/2
        org = (mid, face) if axis == 'x' else (face, mid)
        leaves = p['leaves']

        def frame(P):
            a = w/2
            for u, v in ((-a+.0012, -a+f), (a-f, a-.0012)):
                P.box(DARK, u, v, -deep-.017, .017, 0, h-f)
            P.box(DARK, -a+.0012, a-.0012, -deep-.017, .017, h-f, h-.0012)
            P.box(DARK, -a+f, a-f, -.075, 0, head+.004, head+f)
            P.box(GLASS, -a+f, a-f, -.045, -.033, head+f, h-f)
        sure = '位置、宽度、扇数和开向按一层平面，高度由西南角照片量得' if k == 0 else COPY
        why = '样式按照片，五金为推定；编号是模型自编，图上没有门号'
        o = place(f'框{w:.3f}_{deep:.3f}_{h:.2f}', frame, no+'_门框', '门', (*org, F[k]), turn, sure, why, f'{PLAN}；{SW}；{JX(2, 21)}')
        o['开度'] = 0.
        o.id_properties_ui('开度').update(min=0., max=1., description='0 关闭，1 开 85 度')
        free = w-2*f
        flip = {0: 1, pi: -1, -pi/2: -1, pi/2: 1}[turn]       # 局部 +x 对应的墙向坐标正负
        if leaves == 2:
            sides = [(-w/2+f, 1, free/2), (w/2-f, -1, free/2)]
        else:
            hg = p['hinge']*flip
            sides = [(hg*(w/2-f), -hg, free)]
        for i, (x, hand, wide) in enumerate(sides):
            q = Matrix.Rotation(turn, 4, 'Z') @ Vector((x, 0, 0))
            wide = round(wide, 3)
            slit = not p.get('small') and wide > .5
            e = place(f'扇{wide:.3f}_{hand}_{slit}', lambda P: leaf(P, wide, head, hand, slit), no+'_门扇'+('' if leaves == 1 else 'LR'[i]), '门', (org[0]+q.x, org[1]+q.y, F[k]), turn, sure, why,
                      f'{PLAN}；{SW}；{JX(2, 21)}')
            base = e.matrix_world.to_euler('XYZ').z
            e.rotation_mode = 'XYZ'
            dr = e.driver_add('rotation_euler', 2).driver
            v = dr.variables.new()
            v.name, v.type = 'a', 'SINGLE_PROP'
            v.targets[0].id, v.targets[0].data_path = o, '["开度"]'
            dr.expression = f'{base:.7f}{"+" if hand > 0 else "-"}{SWING:.7f}*min(1,max(0,a))'
    log[f'{FLOORS[k]} 门'] = dict(n)


def pane(P, s0, s1, y0, y1, z0, z1, n, transom):
    """一樘铝窗，沿 x。y0、y1：框的前后。"""
    f = .05
    P.box(DARK, s0, s0+f, y0, y1, z0, z1)
    P.box(DARK, s1-f, s1, y0, y1, z0, z1)
    P.box(DARK, s0+f, s1-f, y0, y1, z0, z0+f)
    P.box(DARK, s0+f, s1-f, y0, y1, z1-f, z1)
    c = [s0+f+(s1-s0-2*f)*i/n for i in range(1, n)]
    for q in c:
        P.box(DARK, q-f/2, q+f/2, y0, y1, z0+f, z1-f)
    if transom:
        for u, v in zip([s0+f]+[q+f/2 for q in c], [q-f/2 for q in c]+[s1-f]):
            P.box(DARK, u, v, y0, y1, transom-f/2, transom+f/2)
    m = (y0+y1)/2
    P.box(GLASS, s0+f, s1-f, m-.006, m+.006, z0+f, z1-f)


def windows(k):
    W = defaultdict(Build)
    for b, kind, axis, r, p in T.OPEN:
        if kind not in ('window', 'high', 'louver'):
            continue
        P = W[b]
        lo, hi = (F[k]+v for v in sill(kind, k))
        y0, y1 = r[2:]
        if kind == 'louver':
            s0, s1, c = r[0], r[1], (y0+y1)/2
            for a, q in ((s0, s0+.04), (s1-.04, s1)):
                P.box(DARK, a, q, c-.03, c+.03, lo, hi)
            P.box(DARK, s0+.04, s1-.04, c-.03, c+.03, hi-.04, hi)
            for z in np.arange(lo+.05, hi-.10, .075):
                P.solid(DARK, [(s0+.04, c-.025, z), (s1-.04, c-.025, z), (s1-.04, c+.025, z+.045), (s0+.04, c+.025, z+.045)],
                        [(s0+.04, c-.025, z+.008), (s1-.04, c-.025, z+.008), (s1-.04, c+.025, z+.053), (s0+.04, c+.025, z+.053)])
            continue
        outer = y1 if p['side'] > 0 else y0
        a, q = sorted((outer-p['side']*.10, outer-p['side']*.17))
        g = p.get('pier') or 0
        mid = (r[0]+r[1])/2
        parts = [(r[0], mid-g/2), (mid+g/2, r[1])] if g else [(r[0], r[1])]
        if g > .3:
            P.box(PLASTER, mid-g/2, mid+g/2, y0+.001, y1-.001, lo, hi)
            u, v = sorted((outer, outer+p['side']*SKIN))
            P.box(TILE, mid-g/2, mid+g/2, u, v, lo, F[k]+TILE_H)
            P.box(MAUVE, mid-g/2, mid+g/2, u, v, F[k]+TILE_H, hi)
        elif g:
            P.box(DARK, mid-g/2, mid+g/2, y0+.02, y1-.02, lo, hi)
        for u, v in parts:
            pane(P, u, v, a, q, lo, hi, 3 if kind == 'high' else max(1, round((v-u)/1.15)), 0 if kind == 'high' else F[k]+(2.10 if k == 0 else 1.90))
        if kind == 'window' and g <= .3:
            P.box(STONE, r[0]+.001, r[1]-.001, *sorted((outer-p['side']*.0999, outer+p['side']*.03)), lo+.0006, lo+.02)
    for b, P in W.items():
        make(P, f'JX_{FLOORS[k]}_{b}_窗与百叶', '窗', (*ZONES[b], F[k]), '洞口位置按一层平面，窗台 0.75 m、窗顶 2.85 m 由西南角照片量得' if k == 0 else COPY,
             '分格按照片大致比例；厕所高窗的位置和高度为推定'+('' if k == 0 else '；窗顶按吊顶高度降到 2.60 m'), f'{PLAN}；{SW}；{JX(19, 21, 23)}；references/ref_15.jpg')


# ---------------------------------------------------------------- 楼板
def slabs(k):
    wells = [T.well(s) for n, s in T.STAIRS.items() if k and (k < 5 or s.get('roof'))]
    z = F[k]
    P = Build()
    t = .20 if k == 0 else T.SLAB
    if k == 5:
        for r in rects(polygons(k, .25), wells):
            P.box(CONCRETE, *r, z-t, z)
        make(P, 'JX_屋面_楼板', '楼板', (-50, 50, z), '标高 46.65 = 42.75 + 3.90', '找坡和防水层未建', f'{AIR}；{SW}')
        return
    edge = []
    for name, axis, plane, out, a, b in T.EDGES:
        d = sorted((plane, plane-out*(.25+.30)))
        edge.append((a, b, *d) if axis == 'x' else (*d, a, b))
    P0 = polygons(k, 0. if k == 0 else .25)
    for r in rects(P0, wells):
        P.box(CONCRETE, *r, z-t, z-.03)
    for r in rects(P0, wells+edge):
        P.box(FLOOR, *r, z-.03, z)
    clip = lambda r, q: (max(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), min(r[3], q[3]))
    strip = [c for e in edge for q in P0 for c in [clip(e, q)] if c[1]-c[0] > 1e-4 and c[3]-c[2] > 1e-4]
    for r in rects(strip, wells):
        P.box(BORDER, *r, z-.03, z)
    if k == 0:
        for name, axis, plane, out, a, b in T.EDGES:          # 首层台基侧面
            Face(P, axis, plane, out).box(STONE, a+.01, b-.01, 0, .03, GROUND-.10, z-.012)
    make(P, f'JX_{FLOORS[k]}_楼板与地面', '楼板', (-50, 50, z), '轮廓按一层平面；水磨石地面和栏杆边的深色边带按录屏' if k == 0 else '轮廓按一层平面和航拍，标高由层高 3.90 m 推得',
         '板厚、边带宽度为推定'+('。平面上室内外有 15 至 50 mm 的高差，模型按同一标高' if k == 0 else ''), f'{PLAN}；{AIR}；{JX(8, 11, 12, 13)}')


# ---------------------------------------------------------------- 边梁、栏板、白框
def rail(P, axis, c, a, b, z, mat=MESH, metal=WHITE, h=RAIL, inner=1, step=1.5, grip=True):
    """穿孔板栏板：立柱、上下横杆、整片穿孔板、内侧扶手。inner：扶手在哪一侧。"""
    if b-a < .12:
        return
    B = lambda m, s0, s1, d0, d1, z0, z1: P.box(m, s0, s1, c+d0, c+d1, z0, z1) if axis == 'x' else P.box(m, c+d0, c+d1, s0, s1, z0, z1)
    e = cuts(a, b, step)
    for i, s in enumerate(e):
        u = min(max(s, a+.02), b-.02)
        B(metal, u-.02, u+.02, -.02, .02, z-.01, z+h-.03)
        if grip:
            q = sorted((inner*.02, inner*.115))
            B(metal, u-.008, u+.008, *q, z+1.02, z+1.036)
    B(metal, a, b, -.022, .022, z+h-.03, z+h)
    B(mat, a, b, -.0242, -.0222, z+.03, z+h-.031)
    B(metal, a, b, -.0221, -.0201, z+.03, z+.07)
    if grip:
        q = (lambda s: (s, c+inner*.12, z+1.05)) if axis == 'x' else (lambda s: (c+inner*.12, s, z+1.05))
        P.tube(metal, [q(a), q(b)], .022, 8)


def minus(a, b, gaps):
    out, s = [], a
    for g in sorted(gaps):
        if g[0] > s+1e-6:
            out.append((s, min(g[0], b)))
        s = max(s, g[1])
    if s < b-1e-6:
        out.append((s, b))
    return [(u, v) for u, v in out if v-u > 1e-4]


def edges(k, log):
    """第 k 层楼面处的边梁；二层以上带栏板，屋面带女儿墙。"""
    z = F[k]
    P, R, Q = Build(), Build(), Build()
    joints = {'南楼北': (0, .249), '中楼南': (0, .249), '中楼北': (0, .249), '北楼南': (0, .249), '北楼东北': (0, 0)}
    for name, axis, plane, out, a, b in T.EDGES:
        E = Face(P, axis, plane, out)
        x = joints.get(name, (0, 0))
        a1, b1 = a-x[0], b+x[1]
        if name == '北楼北':
            b1 = b+.2485
        if name == '北楼东北侧':                                # 转角由北面一段负责
            b1 = b-.2502
        if axis == 'y' and name != '北楼东北侧':
            a2, b2 = a-.18, b+.18
        else:
            a2, b2 = a, b+(.45 if x[1] or name == '北楼北' else 0)
        tz = z if k < 5 else z+.72
        E.box(COAT, a1, b1, -.25, 0, z-.66, tz)
        E.box(COAT, a1, b1, -.25, .05, z-.70, z-.6601)
        E.box(COAT, a1, b1, -.24, -.02, z-.76, z-.7001)
        E.box(COAT, a1, b1, -.24, .02, z-.80, z-.7601)
        E.box(WHITE, a2, b2, -.45, -.18, z-1.25, z-.8001)
        if k == 5:
            E.box(COAT, a1, b1, 0, .05, z-.04, z)
            E.box(DARK, a1, b1, -.30, .07, z+.72, z+.84)
            E.box(DARK, a1, b1, -.22, .03, z+.84, z+.94)
            continue
        fr = T.frames(name, k)
        gaps = T.GAPS.get((name, k), [])+fr
        if axis == 'y':
            gaps = gaps+[(y-v-.001, y+v+.001) for xx, y, u, v in T.COLS['长廊'] if abs(xx-CX) < .5]
        inside = -out
        red = name in ('北楼东北', '北楼东北侧')
        for u, v in minus(a, b, gaps):
            rail(R if not red else Q, axis, plane-out*.06, u+.0005, v-.0005, z, *((MESHRED, RED) if red else (MESH, WHITE)), inner=inside)
        for u, v in fr:
            frame(E, R, axis, plane, out, u, v, z)
            log['白框'] = log.get('白框', 0)+1
    where = '屋面' if k == 5 else FLOORS[k]
    make(P, f'JX_{where}_边梁'+('与女儿墙' if k == 5 else '与白框'), '外檐', (-50, 50, z), '边梁分层高度由西南角照片按层高 3.90 m 换算；白框位置由航拍反算，三栋楼一致，误差约 0.1 m',
         '断面深度、板缝为推定；北楼二层东侧和看不到的白框按同一规律', f'{SW}；{AIR}；{AIR2}；{YARD}')
    make(R, f'JX_{where}_穿孔栏板', '外檐', (-50, 50, z+.6), '栏板高 1.2 m 由西南角照片量得', '立柱间距约 1.5 m；白框内的栏板按 2026 年照片，2022 年照片里是横杆', f'{SW}；{YARD}；{JX(16, 23, 24)}')
    make(Q, f'JX_{where}_北楼东北角藕红栏板', '外檐', (-17, 102, z+.6), '位置和颜色按西北鸟瞰', '挑出宽度由反算得到，误差约 0.3 m', AIR2)


def frame(E, R, axis, plane, out, a, b, z):
    """挑出 0.85 m 的白框，板缝 1.5 m 左右。"""
    lo, hi, d, t, g = z-.15, z+2.85, .85, .12, .004
    n = cuts(a, b, 1.5)
    for zz, th in ((lo, t), (hi-t, t)):
        for i, (u, v) in enumerate(zip(n, n[1:])):
            E.box(WHITE, u+(g if i else 0), v-(g if i < len(n)-2 else 0), .001, d, zz, zz+th)
        E.box(SEAM, a+.02, b-.02, .02, d-.02, zz+.015, zz+th-.015)
    m = cuts(lo+t, hi-t, 1.0)
    for u, v in ((a, a+t), (b-t, b)):
        for i, (p, q) in enumerate(zip(m, m[1:])):
            E.box(WHITE, u, v, -.44, d, p+(g if i else 0), q-(g if i < len(m)-2 else 0))
        E.box(SEAM, u+.015, v-.015, -.42, d-.02, lo+t+.02, hi-t-.02)
    E.box(WHITE, a+t-.01, b-t+.01, -.01, d-.10, lo+t-.01, z+.04)            # 框内地面
    E.box(WHITE, a+t-.01, b-t+.01, d-.40, d-.0998, z+.03, z+.35)
    E.box(WHITE, a+t-.01, b-t+.01, -.43, d-.10, hi-t-.10, hi-t+.01)
    rail(R, axis, plane+out*(d-.25), a+t+.005, b-t-.005, z+.35, h=1.0, inner=-out, grip=False)


# ---------------------------------------------------------------- 西山墙
def gables():
    rows = [((9.94, 10.45), (13.13, 13.65)), ((8.34, 8.85), (13.13, 13.65), (17.95, 18.45)), ((7.02, 7.53), (11.58, 12.12), (15.31, 15.79)),
            ((7.00, 7.53), (11.51, 12.07), (15.25, 15.79)), ((8.28, 8.81), (13.65, 14.12), (18.16, 18.74))]
    grid = [7.0, 8.81, 10.43, 12.09, 13.65, 15.26, 16.93, 18.50]
    zs = [1.22, *F[1:5], F[5]+.04]
    for b, (x0, x1, y0, y1) in T.GAB.items():
        P = Build()
        sh = y0-5.48
        P.box(SEAM, x0+.02, x1-.02, y0+.02, y1-.02, GROUND-.1, F[5]+.70)
        g = .004
        levels = [GROUND-.1]+zs+[F[5]+.72]
        for i, (lo, hi) in enumerate(zip(levels, levels[1:])):
            r = rows[min(max(i-1, 0), 4)]
            ends = [y0+.0201]+[q+sh for q in grid]+[y1-.0201]
            marks = sorted({*ends, *(v+sh for s in r for v in s)})
            marks = [m for j, m in enumerate(marks) if j == 0 or m-marks[j-1] > .30 or j == len(marks)-1 or any(abs(m-v-sh) < 1e-6 for s in r for v in s)]
            marks = [m for m in marks if m in (ends[0], ends[-1]) or any(abs(m-v-sh) < 1e-6 for s in r for v in s) or all(abs(m-v-sh) > .30 for s in r for v in s)]
            for u, v in zip(marks, marks[1:]):
                c = (u+v)/2-sh
                mat = STRIP if any(s[0] < c < s[1] for s in r) else WHITE
                for xa, xb in ((x0, x0+.02), (x1-.02, x1)):
                    P.box(mat if xa == x0 else WHITE, xa, xb, u+(g if u > ends[0] else 0), v-(g if v < ends[-1] else 0), lo+(g if i else 0), hi-g)
            for ya, yb in ((y0, y0+.02), (y1-.02, y1)):
                P.box(WHITE, x0, x1, ya, yb, lo+(g if i else 0), hi-g)
        P.box(DARK, x0-.05, x1+.03, y0-.05, y1+.05, F[5]+.72, F[5]+.85)
        P.box(DARK, x0-.02, x1, y0-.02, y1+.02, F[5]+.85, F[5]+1.0)
        make(P, f'JX_{b}_西山墙白板', '外檐', (x0, (y0+y1)/2, 10), '竖缝、淡紫板和水平缝由西南角照片反算' if b == '南楼' else '按南楼西山墙的排法', '树挡住的部分和板厚为推定'+('' if b == '南楼' else '；本楼的板缝没有逐条量'),
             f'{SW}；{AIR2}；{JX(5)}')


# ---------------------------------------------------------------- 东墙
def east(log):
    P = Build()
    y0, y1 = T.EAST_Y
    holes, frames_ = [], []
    for k in range(5):
        for a, b, c, d in T.east_holes(k):
            holes.append((a, b, F[k]+c-(.0 if k else .02), F[k]+d))
            frames_.append((a, b, F[k], F[k]+d))
    lat = [(a, b, F[k]+c, F[k]+d) for k, a, b, c, d in T.LATTICE]
    G = Face(P, 'y', EW[2], 1)
    G.wall(BRICK, y0, y1, GROUND-1.0, F[5]+.72, holes+lat, EW[2]-EW[1])
    # 内层墙：镂空砖后面敞开
    C = Face(P, 'y', EW[1], 1)
    C.wall(PLASTER, y0+.02, y1-.02, GROUND-1.0, F[5]+.02, holes+[(a, b, max(c, F[k]), d) for (k, *_), (a, b, c, d) in zip(T.LATTICE, lat)], EW[1]-EW[0])
    # 镂空砖：每皮 67 mm，砖长 240 mm，孔 120 mm，隔皮错半
    n, row, pitch = 0, .067, .36
    for a, b, c, d in lat:
        m = round((d-c)/row)
        h = (d-c)/m
        for i in range(m):
            s = a-(0 if i % 2 else pitch/2)
            while s < b:
                u, v = max(s, a), min(s+.24, b)
                if v-u > .03:
                    G.box(BRICK, u, v, -(EW[2]-EW[1]), -.0005, c+i*h+(.0004 if i else 0), c+(i+1)*h-.0004)
                    n += 1
                s += pitch
    log['镂空砖'] = n
    for a, b, c, d in frames_:                                # 洞口金属套
        for u, v in ((a, a+.03), (b-.03, b)):
            G.box(STEEL, u, v, -.45, .03, c, d)
        G.box(STEEL, a+.03, b-.03, -.45, .03, d-.03, d)
        G.box(FLOOR, a+.0301, b-.0301, -.4501, -.0, c-.0305, c-.0001)
    for y in T.JOINTS:
        G.box(STEEL, y-.08, y+.08, 0, .015, GROUND-1.0, F[5]+.72)
    G.box(DARK, y0-.05, y1+.05, -.50, .06, F[5]+.72, F[5]+.85)
    G.box(DARK, y0-.02, y1+.02, -.46, .02, F[5]+.85, F[5]+1.0)
    make(P, 'JX_东墙_灰砖与镂空砖', '外檐', (EW[2], 54, 10), '北段的镂空砖、洞口和金属缝由东侧照片反算，误差约 0.3 m',
         '照片只拍到北段；南段看不清处按实墙。五层北端镂空砖在画面外，按同一规律补。单砖尺寸为推定', f'{EAST}；{PLAN}；references/ref_15.jpg')


# ---------------------------------------------------------------- 楼梯
WAIST, TREAD = .16, .30


def slope(P, mat, axis, c0, c1, s0, s1, lo, hi):
    """沿 s 倾斜的板。lo、hi：(s0 处, s1 处)。"""
    pt = (lambda s, c, z: (s, c, z)) if axis == 'x' else (lambda s, c, z: (c, s, z))
    P.solid(mat, [pt(s0, c0, lo[0]), pt(s1, c0, lo[1]), pt(s1, c1, lo[1]), pt(s0, c1, lo[0])], [pt(s0, c0, hi[0]), pt(s1, c0, hi[1]), pt(s1, c1, hi[1]), pt(s0, c1, hi[0])])


def steps(P, axis, c0, c1, s, way, n, tread, z0, h, floor=None, mat=FLOOR):
    """n 级踢面，前 n-1 级带踏面。返回末级踢面位置。"""
    for i in range(n-1):
        a, b = s+way*i*tread, s+way*(i+1)*tread
        t = z0+(i+1)*h
        e = [z0+j*h-WAIST for j in (i, i+1)]
        if floor is not None:
            e = [floor, floor]
        if a > b:
            a, b, e = b, a, e[::-1]
        slope(P, CONCRETE, axis, c0, c1, a, b, e, (t-.03, t-.03))
        slope(P, mat, axis, c0, c1, a, b, (t-.03, t-.03), (t, t))
    return s+way*(n-1)*tread


def bars(R, axis, c, s, way, n, tread, z0, h, top_=1.0):
    """梯段栏杆：每级两根竖杆和一道扶手。"""
    pt = (lambda s, z: (s, c, z)) if axis == 'x' else (lambda s, z: (c, s, z))
    line = lambda t: z0+h+t/tread*h
    for i in range(n-1):
        for q in (.17, .50, .83):
            t = (i+q)*tread
            x, y, _ = pt(s+way*t, 0)
            R.box(DARK, x-.008, x+.008, y-.008, y+.008, z0+(i+1)*h-.004, line(t)+top_-.004)
    e = (n-1)*tread
    R.tube(STEEL, [pt(s, line(0)+top_), pt(s+way*e, line(e)+top_)], .022, 8)


def guard(R, axis, c, a, b, z, h=1.10):
    pt = (lambda s: (s, c, z+h)) if axis == 'x' else (lambda s: (c, s, z+h))
    R.tube(STEEL, [pt(a), pt(b)], .022, 8)
    R.tube(STEEL, [tuple(np.array(pt(a))-(0, 0, h-.10)), tuple(np.array(pt(b))-(0, 0, h-.10))], .010, 6)
    for s in cuts(a+.02, b-.02, .11):
        x, y, _ = pt(s)
        R.box(DARK, x-.008, x+.008, y-.008, y+.008, z-.004, z+h-.004)


def stairs(log):
    for name, s in T.STAIRS.items():
        P, R = Build(), Build()
        up, back, way, ys, ye = s['up'], s['back'], s['way'], s['start'], s['end']
        last = 5 if s.get('roof') else 4
        for k in range(last):
            z0, z1 = F[k], F[k+1]
            n = 14 if k == 0 else 13
            h = (z1-z0)/(2*n)
            e = steps(P, 'y', *up, ys, way, n, TREAD, z0, h, floor=None)
            mid = z0+n*h
            a, b = min(up[0], back[0]), max(up[1], back[1])
            P.box(CONCRETE, a, b, *sorted((e, ye)), mid-WAIST, mid-.03)
            P.box(FLOOR, a, b, *sorted((e, ye)), mid-.03, mid)
            f = steps(P, 'y', *back, e, -way, n, TREAD, mid, h)
            assert abs(f-ys) < 1e-6
            lo, hi = (up, back) if up[0] < back[0] else (back, up)
            cu, cb = (up[1]-.04, back[0]+.04) if up[0] < back[0] else (up[0]+.04, back[1]-.04)
            bars(R, 'y', cu, ys, way, n, TREAD, z0, h)
            bars(R, 'y', cb, e, -way, n, TREAD, mid, h)
            c = e+way*.04
            R.tube(STEEL, [(cu, c, mid+1.0), (cb, c, mid+1.0)], .022, 8)
            if hi[0]-lo[1] > .16:
                for q in cuts(min(cu, cb), max(cu, cb), .11):
                    R.box(DARK, q-.008, q+.008, c-.008, c+.008, mid-.004, mid+.996)
            if k and 'open_to' in s:                          # 梯井侧面没有墙的一段
                guard(R, 'y', back[0]-.05, ys-.04, s['open_to']+.02, z0)
            log.setdefault('楼梯级高', {}).setdefault(name, []).append(round(h, 4))
        z = F[last]                                           # 顶层：上行跑的位置没有楼梯，封栏杆
        if 'open_to' in s and last == 4:
            guard(R, 'y', back[0]-.05, ys-.04, s['open_to']+.02, z)
        y = ys-way*.05
        guard(R, 'x', y, up[0]+.02, up[1]-.02, z)
        gapx = sorted((up[1], back[0]) if up[0] < back[0] else (back[1], up[0]))
        if gapx[1]-gapx[0] > .08:
            guard(R, 'x', y, gapx[0]-.03, gapx[1]+.03, z)
        n1, n2 = name.split('_')
        sure = '平面上的梯段位置、宽度和踏步线，一层 28 级、以上每层 26 级'
        make(P, f'JX_{name}_梯段', '楼梯', ((up[0]+back[1])/2, ys, 5), sure, '平台板厚、上层级数为推定；通往地下的梯段未建，一层对应位置用墙和关闭的门隔开'+('；北楼平面在一层画了封闭墙，照片是敞开的' if n1 == '北楼' else ''),
             f'{PLAN}；{JX(8, 9, 20)}')
        make(R, f'JX_{name}_栏杆', '楼梯', ((up[0]+back[1])/2, ys, 5), '竖杆栏杆和扶手按录屏', '高度、间距和起止为推定', JX(8))


# ---------------------------------------------------------------- 南院大台阶
def grand(log):
    P, R = Build(), Build()
    z0, z1 = F[0], F[1]
    y0, y1 = T.STAIR_Y
    n, t = 28, .30
    h = (z1-z0)/n
    e = steps(P, 'x', y0, y1, T.STAIR_X, -1, 12, t, z0, h, floor=GROUND-.05, mat=STONE)
    mid = z0+12*h
    l = e-1.46
    P.box(CONCRETE, l, e, y0, y1, GROUND-.05, mid-.03)
    P.box(STONE, l, e, y0, y1, mid-.03, mid)
    f = steps(P, 'x', y0, y1, l, -1, 16, t, mid, h, mat=STONE)
    a, b = T.LAND_W, f
    assert b-a > 1.2, (a, b)
    P.box(CONCRETE, a+.25, b, y0, y1, z1-.20, z1-.03)
    P.box(STONE, a+.25, b, y0, y1, z1-.03, z1)
    P.box(CONCRETE, a, b, S1+.0005, y0, z1-.20, z1-.03)
    P.box(STONE, a, b, S1+.0005, y0, z1-.03, z1)
    P.box(COAT, a, a+.25, y0, y1+.20, z1-.85, z1)
    P.box(COAT, X(1172), X(1227), S1+.02, y0-.002, GROUND-.05, z0+12*h-.05+.8)                  # 图上的一段支承墙
    # 西端斜板柱：头在平台边，脚向西
    hx, fx, hz = a+.0, -36.45, z1-.85
    head, foot = (23.95, y1+.20), (24.75, 27.50)
    leg(P, 'x', hx, fx, hz, GROUND-.06, head, foot, 1)
    for c in (y0+.05, y1+.09):                                # 两侧栏板
        q = c
        line = lambda x: z0+h+(T.STAIR_X-x)/t*h if x > e else mid if x > l else min(mid+h+(l-x)/t*h, z1)
        pts = [(T.STAIR_X, e), (e, l), (l, f)]
        for u, v in pts:
            zu, zv = (line(u-1e-6), line(v+1e-6)) if u-v > 1.5 else (mid, mid)
            sloped_rail(R, 'x', q, u, v, zu, zv)
        if c > y0+1:
            rail(R, 'x', q, a+.03, f, z1, inner=-1)
    rail(R, 'y', a+.06, S1+.02, y1+.13, z1, inner=1)
    P.box(COAT, e-1.46, T.STAIR_X, y1, y1+.20, GROUND-.05, z0+.05)                          # 北侧挡板随梯段
    slope(P, COAT, 'x', y1, y1+.20, e, T.STAIR_X, (z0+.05, z0+.05), (mid+.12, z0+.12))
    P.box(COAT, l, e, y1, y1+.20, z0+.05, mid+.12)
    slope(P, COAT, 'x', y1, y1+.20, f, l, (z1-.60, mid-.55), (z1+.02, mid+.12))
    P.box(COAT, a+.25, f, y1, y1+.20, z1-.85, z1)
    make(P, 'JX_南院大台阶', '平台', (-27, 24.4, 3), '起步线、宽度 8.1 m 和第一跑 12 级按一层平面；顶平台西缘和斜柱由庭院照片反算',
         '平面把末 4 级画到平台西缘，没有留休息平台。照片显示西缘有平台和栏板，因此第二跑连续做 16 级，顶上留 1.4 m 平台', f'{PLAN}；{YARD}')
    make(R, 'JX_南院大台阶_栏板', '平台', (-27, 24.4, 4), '平台边的穿孔栏板按庭院照片', '梯段两侧的栏板样式为推定', YARD)
    log['大台阶'] = dict(级数=n, 级高=round(h, 4), 顶平台深=round(b-a, 2))
    P = Build()                                               # 台阶北侧的风井小屋
    x0, x1, q0, q1 = X(1253), X(1277.5)-.02, Y(1448.5), Y(1432.5)
    q0 += .22
    P.box(COAT, x0, x1, q0, q1, GROUND-.05, GROUND+1.75)
    P.box(COAT, x0-.10, x1, q0, q1+.10, GROUND+1.75, GROUND+1.95)
    for z in np.arange(GROUND+.45, GROUND+1.55, .09):
        P.box(DARK, x0+.25, x1-.25, q1, q1+.02, z, z+.06)
        P.box(DARK, x0-.02, x0, q0+.2, q1-.2, z, z+.06)
    make(P, 'JX_南院_风井小屋', '平台', (x0, q0, 1.8), '位置按一层平面，外形按庭院照片', '高度约 1.95 m 和百叶为推定', f'{PLAN}；{YARD}')


def leg(P, axis, hs, fs, hz, fz, head, foot, sign, w=.95, t=.38):
    """两条斜腿。hs、fs：头和脚沿倾斜方向的位置；head、foot：另一方向的范围。"""
    pt = (lambda s, c, z: (s, c, z)) if axis == 'x' else (lambda s, c, z: (c, s, z))
    d = t*(1 if fs < hs else -1)
    for h0, h1, f0, f1 in ((head[0], head[0]+w, foot[0], foot[0]+w*.8), (head[1]-w, head[1], foot[1]-w*.8, foot[1])):
        P.solid(COAT, [pt(fs, f0, fz), pt(fs, f1, fz), pt(fs+d, f1, fz), pt(fs+d, f0, fz)], [pt(hs, h0, hz), pt(hs, h1, hz), pt(hs+d, h1, hz), pt(hs+d, h0, hz)])


def sloped_rail(R, axis, c, s0, s1, z0, z1, mat=MESH, metal=WHITE, h=RAIL, step=1.4):
    """随梯段倾斜的栏板。"""
    if s0 > s1:
        s0, s1, z0, z1 = s1, s0, z1, z0
    f = lambda s: z0+(z1-z0)*(s-s0)/(s1-s0)
    a, b = s0+.005, s1-.005
    for s in cuts(a+.02, b-.02, step):
        lo = f(s)
        slope(R, metal, axis, c-.02, c+.02, s-.02, s+.02, (lo-.05-abs(z1-z0)/(s1-s0)*.04-.25*(z0 != z1), )*2, (f(s-.02)+h-.03, f(s+.02)+h-.03))
    slope(R, metal, axis, c-.022, c+.022, a, b, (f(a)+h-.03, f(b)+h-.03), (f(a)+h, f(b)+h))
    slope(R, mat, axis, c-.0242, c-.0222, a, b, (f(a)+.02, f(b)+.02), (f(a)+h-.031, f(b)+h-.031))


# ---------------------------------------------------------------- 二层平台
def poly_deck(P, ring, z, t=.30):
    P.slab(CONCRETE, ring, z-t, z-.03)
    P.slab(PAVING, ring, z-.03, z)


def inset(ring, d):
    """简单多边形向内收 d。"""
    r = [Vector(p) for p in ring]
    s = 1 if V.area(ring) > 0 else -1
    n = len(r)
    out = []
    for i in range(n):
        a, b, c = r[i-1], r[i], r[(i+1) % n]
        u, v = (b-a).normalized(), (c-b).normalized()
        p, q = Vector((-u.y, u.x))*s, Vector((-v.y, v.x))*s
        m = (p+q)
        out.append(tuple(b+m*(d/(m.dot(p)))))
    return out


def seg_wall(P, mat, a, b, t, z0, z1):
    """沿 a→b 左侧厚 t 的竖板。"""
    a, b = Vector(a), Vector(b)
    u = (b-a).normalized()
    v = Vector((-u.y, u.x))*t
    P.slab(mat, [a, b, b+v, a+v], z0, z1)


def seg_rail(R, a, b, z, mat=MESH, metal=WHITE, h=RAIL, step=1.5):
    a, b = Vector(a), Vector(b)
    L = (b-a).length
    u = (b-a)/L
    v = Vector((-u.y, u.x))
    q = lambda s, d: a+u*s+v*d
    box = lambda m, s0, s1, d0, d1, z0, z1: R.slab(m, [q(s0, d0), q(s1, d0), q(s1, d1), q(s0, d1)], z0, z1)
    for s in cuts(.02, L-.02, step):
        box(metal, s-.02, s+.02, -.02, .02, z-.01, z+h-.03)
    box(metal, 0, L, -.022, .022, z+h-.03, z+h)
    box(mat, 0, L, -.0242, -.0222, z+.03, z+h-.031)


def decks(log):
    z = F[1]
    # 南楼北侧平台
    P, R = Build(), Build()
    ring = T.DECK_S
    x0, x1, y1 = ring[0][0], ring[1][0], ring[2][1]
    P.box(CONCRETE, x0+.25, x1-.25, S1+.0005, y1-.25, z-.30, z-.03)
    P.box(PAVING, x0+.25, x1-.25, S1+.0005, y1-.25, z-.03, z)
    P.box(SOFFIT, x0+.25, x1-.25, S1+.0005, y1-.25, z-.72, z-.70)
    P.box(COAT, x0, x1, y1-.25, y1, z-.80, z)
    P.box(COAT, x0, x0+.25, S1+.0005, y1-.25, z-.80, z)
    P.box(COAT, x1-.25, x1, S1+.0005, y1-.25, z-.80, z)
    leg(P, 'y', y1, Y(1481), z-.80, GROUND-.06, (x0, X(675)), (x0, X(617)), 1)
    P.box(COAT, X(791), X(795.5), Y(1572), Y(1547), GROUND-.05, z-.7999)
    rail(R, 'x', y1-.06, x0+.04, x1-.04, z, inner=-1)
    rail(R, 'y', x0+.06, S1+.02, y1-.09, z, inner=1)
    rail(R, 'y', x1-.06, S1+.02, y1-.09, z, inner=-1)
    make(P, 'JX_南楼北侧平台', '平台', (-64, 21.5, z), '轮廓和斜柱按一层平面的虚线和实线', '梁高、斜柱断面和铺地为推定；底面穿孔吊顶见庭院照片右上角', f'{PLAN}；{YARD}')
    make(R, 'JX_南楼北侧平台_栏板', '平台', (-64, 21.5, z+.6), '样式按庭院照片中的大台阶平台', '分格为推定', YARD)
    # 北楼南侧平台
    P, R = Build(), Build()
    ring = [(x, y-(0 if i in (1, 2, 3) else .0005)) for i, (x, y) in enumerate(T.DECK_N)]
    r = [ring[0], ring[1], ring[2], ring[3], ring[4]]         # 逆时针：西北、西南、东南、东、东北
    inn = [(r[0][0]+.25, r[0][1]), *inset(r, .25)[1:4], (r[4][0]-.25, r[4][1])]
    poly_deck(P, inn, z)
    P.slab(SOFFIT, inn, z-.72, z-.70)
    for i in range(4):
        P.slab(COAT, [r[i], r[i+1], inn[i+1], inn[i]], z-.80, z)
    for i in range(4):
        a, b = Vector(r[i]), Vector(r[i+1])
        u = (b-a).normalized()
        v = Vector((-u.y, u.x))*.06
        k0, k1 = (.03 if i == 0 else .06), (.03 if i == 3 else .06)
        seg_rail(R, a+v+u*k0, b+v-u*k1, z)
    leg(P, 'x', X(727), X(671), z-.80, GROUND-.06, (Y(698), Y(648)), (Y(698), Y(683)), 1, w=.9)
    leg(P, 'x', X(912), X(966), z-.80, GROUND-.06, (Y(662), Y(641)), (Y(651), Y(634)), 1, w=.62)
    make(P, 'JX_北楼南侧平台', '平台', (-54, 85, z), '斜柱位置按一层平面，平台大致外形按 2026 年照片', '平面没有画平台轮廓，外缘位置和东南斜角为推定，误差可能到 1 m', f'{PLAN}；{JX(24)}')
    make(R, 'JX_北楼南侧平台_栏板', '平台', (-54, 85, z+.6), '样式按 2026 年照片', '分格为推定', JX(24))
    # 北楼北侧平台
    P, R = Build(), Build()
    (xa, _), (xb, _), (_, yb), (_, ya) = T.DECK_NN
    r = [(xa, N1+.0005), (xa, ya), (xb, yb), (xb, N1+.0005)]  # 顺时针，里侧在右
    a, b = Vector(r[1]), Vector(r[2])
    u = (b-a).normalized()
    v = Vector((u.y, -u.x))
    c, d = a+v*.25, b+v*.25
    cut = lambda p, x: p+u*((x-p.x)/u.x)
    i1, i2 = cut(c, xa+.25), cut(c, xb-.25)
    inn = [(xa+.25, N1+.0005), (xb-.25, N1+.0005), tuple(i2), tuple(i1)]
    poly_deck(P, inn, z)
    P.slab(COAT, [r[1], tuple(i1), tuple(i2), r[2]], z-.80, z)
    P.slab(COAT, [r[0], (xa+.25, N1+.0005), tuple(i1), r[1]], z-.80, z)
    P.slab(COAT, [(xb-.25, N1+.0005), r[3], r[2], tuple(i2)], z-.80, z)
    seg_rail(R, a+v*.06+u*.07, b+v*.06-u*.07, z)
    rail(R, 'y', xa+.06, N1+.02, ya-.09, z, inner=1)
    rail(R, 'y', xb-.06, N1+.02, yb-.09, z, inner=-1)
    e = cut(a, X(869))
    P.slab(COAT, [tuple(a), tuple(a+v*.24), tuple(cut(a+v*.24, X(869))), tuple(e)], GROUND-.6, z-.8001)                       # 斜墙
    P.box(COAT, xa, xa+.24, Y(371), ya-.30, GROUND-.6, z-.8001)
    for x in (-73.18, -70.45, -61.6, -56.41, -47.41, -44.67, -35.67):
        p = cut(a+v*.36, x)
        w = .32
        P.slab(COAT, [tuple(p+u*s+v*t) for s, t in ((-w, -w+.02), (w, -w+.02), (w, w), (-w, w))], GROUND-.6, z-.29)
    make(P, 'JX_北楼北侧平台', '平台', (-54, 104, z), '外缘、斜墙和柱位按一层平面，外观按西北鸟瞰', '梁高、板厚和铺地为推定。接力提示词写西端有楼梯，平面和鸟瞰上都没有找到，没有做', f'{PLAN}；{AIR2}')
    make(R, 'JX_北楼北侧平台_栏板', '平台', (-54, 104, z+.6), '四周栏板按西北鸟瞰', '分格为推定', AIR2)
    # 南楼东端门洞外的踏步
    P = Build()
    g, n = .71, 3                                             # 路面 26.31，平面标 26.300
    y0, y1 = T.Y(1636), T.Y(1605)
    for i in range(n-1):
        P.box(STONE, EW[2]+.001+(.30*i), EW[2]+.001+.30*(i+1), y0, y1, g-.35, F[0]-(i+1)*(F[0]-g)/n)
    make(P, 'JX_南楼东门踏步', '平台', (-12, 16, 1), '位置和宽度按一层平面', '级数按路面 26.31 到室内 26.75 推算，三级', PLAN)
    # 接 31.05 平台
    P = Build()
    P.box(CONCRETE, -30.28, -12.88, 5.2505, S0-.0005, z-.40, z-.03)
    P.box(PAVING, -30.28, -12.88, 5.2505, S0-.0005, z-.03, z)
    make(P, 'JX_31.05平台接缝', '平台', (-21, 5.4, z), '行政楼单体的平台北端 y=5.25 与南楼二层边梁之间补齐', '实际为变形缝，做法未知', f'{PLAN}；{AIR}')


# ---------------------------------------------------------------- 东侧藕红阳台和室外斜梯
def red_box(P, axis, c, inward, a, b, z0, z1):
    q = sorted((c, c+inward*.05))
    m = cuts(a, b, 1.2)
    for i, (u, v) in enumerate(zip(m, m[1:])):
        g0, g1 = (.002 if i else 0), (.002 if i < len(m)-2 else 0)
        P.box(RED, u+g0, v-g1, *q, z0, z1) if axis == 'x' else P.box(RED, *q, u+g0, v-g1, z0, z1)


def balconies(log):
    xo = T.BALCONY_X
    P, R = Build(), Build()
    w0 = EW[2]+.001
    (n0, n1, nk), (s0, s1, sk) = T.BALCONY['北组'], T.BALCONY['南组']
    for (a, b, ks) in ((n0, n1, nk), (s0, s1, sk)):
        for k in ks:
            z = F[k]
            P.box(CONCRETE, w0, xo-.05, a+.05, b-.05, z-.20, z-.03)
            P.box(FLOOR, w0, xo-.05, a+.05, b-.05, z-.03, z)
            P.box(SOFFIT, w0, xo-.05, a+.05, b-.05, z-1.20, z-1.18)
            red_box(P, 'y', xo, -1, a, b, z-1.22, z)
            for y, i in ((a, 1), (b, -1)):
                red_box(P, 'x', y, i, w0, xo-.0501, z-1.22, z)
            stair_top, stair_foot = (k == 3 and a == s0), (k == 2 and a == n0)
            rail(R, 'y', xo-.03, a+.01, b-.01, z, MESHRED, RED, inner=-1)
            for y, i, skip in ((a+.03, 1, stair_foot), (b-.03, -1, stair_top)):
                if not skip:
                    rail(R, 'x', y, w0+.01, xo-.06, z, MESHRED, RED, inner=i, grip=False)
    # 南组四层 → 北组三层，26 级，中间平台
    z1, z0 = F[3], F[2]
    n, t, h = 13, .28, (z1-z0)/26
    c0, c1 = w0+.02, xo-.05
    e = steps(P, 'y', c0, c1, n0, -1, n, t, z0, h)
    mid = z0+n*h
    l = s1+(n-1)*t
    P.box(CONCRETE, c0, c1, l, e, mid-WAIST, mid-.03)
    P.box(FLOOR, c0, c1, l, e, mid-.03, mid)
    f = steps(P, 'y', c0, c1, l, -1, n, t, mid, h)
    assert abs(f-s1) < 1e-6 and .7 < e-l < 1.4, (f, s1, e-l)
    pts = [(n0-.0001, z0+.02), (e, mid+.02), (l, mid+.02), (s1+.0001, z1+.02)]
    for (u, a), (v, b) in zip(pts, pts[1:]):                  # 外侧藕红挂板随梯段
        slope(P, RED, 'y', xo-.0499, xo, v, u, (b-.95, a-.95), (b+.12, a+.12))
        sloped_rail(R, 'y', xo-.03, v, u, b+.10, a+.10, MESHRED, RED, h=1.15)
    R.tube(STEEL, [(w0+.07, n0, z0+h+.90), (w0+.07, e, mid+.90), (w0+.07, l, mid+.90), (w0+.07, s1, z1+.90)], .02, 8)
    for y, z in ((n0-.3, z0+h+.90+.3/t*h), (e-.05, mid+.90), (l+.05, mid+.90), (s1+.3, z1+.90-.3/t*h)):
        P.box(STEEL, w0, w0+.07, y-.01, y+.01, z-.03, z-.015)
    make(P, 'JX_东墙_藕红阳台与室外斜梯', '东侧', (xo, 75, 10), '阳台的位置、宽 6.2 与 6.8 m、挑出 1.57 m 和斜梯起止由东侧照片反算；26 级加 0.73 m 平台与照片总长约 7.5 m 相符',
         '误差约 0.3 m；板缝、板厚为推定', EAST)
    make(R, 'JX_东墙_藕红阳台栏板', '东侧', (xo, 75, 11), '穿孔栏板和扶手按东侧照片', '分格为推定', EAST)
    log['室外斜梯'] = dict(级高=round(h, 4), 平台=round(e-l, 2))


# ---------------------------------------------------------------- 连桥
RISERS = {2: (2, .30), 3: (3, .30), 4: (6, .28)}


def bridge(name, k, north, south, log):
    """k：教学楼楼层序号。north、south：北缘和南缘的 (西端 y, 东端 y)。"""
    P, R = Build(), Build()
    z, zt = T.DECKS[k], F[k]
    xw, xe = T.BX0, T.BX1
    w0 = EW[2]+.001
    fn = lambda e, x: e[0]+(e[1]-e[0])*(x-xw)/(xe-xw)
    t = .05
    ring = [(xw, south[0]+t), (xe, south[1]+t), (xe, north[1]-t), (xw, north[0]-t)]
    P.slab(CONCRETE, ring, z-.30, z-.03)
    P.slab(PAVING, ring, z-.03, z)
    lo = z-.85
    for e, s in ((north, -1), (south, 1)):                    # 两侧挂板
        m = cuts(xw, xe, 1.5)
        for i, (u, v) in enumerate(zip(m, m[1:])):
            g0, g1 = (.002 if i else 0), (.002 if i < len(m)-2 else 0)
            a, b = u+g0, v-g1
            P.slab(RED, [(a, fn(e, a)), (b, fn(e, b)), (b, fn(e, b)+s*t), (a, fn(e, a)+s*t)][::s], lo, z+.10)
        q = [(xe-.02, fn(e, xe-.02)+s*.025), (xw, fn(e, xw)+s*.025)]
        seg_rail(R, *(q if s < 0 else q[::-1]), z+.10, MESHRED, RED, h=1.10)
    c0, c1 = sorted((north[0], south[0]))
    P.slab(CONCRETE, [(xw+.32, c0+.45), (xw+.88, c0+.45), (xw+.88, c1-.45), (xw+.32, c1-.45)], z-.85, z-.3001)                      # 柱上横梁
    P.slab(SOFFIT, [(xw+.9001, fn(south, xw+.9)+.06), (xe, south[1]+.06), (xe, north[1]-.06), (xw+.9001, fn(north, xw+.9)-.06)], z-.62, z-.60)
    # 靠教学楼的一段：从桥面走台阶到楼面
    n, tr = RISERS[k]
    h = (zt-z)/n
    run = tr*(n-1)
    s = xw-.02                                                # 第一级踢面
    end = s-run
    assert end > w0+.001, (name, k, end, w0)
    y0, y1 = c0+t, c1-t
    P.box(CONCRETE, s, xw, y0, y1, z-.30, z-.03)
    P.box(PAVING, s, xw, y0, y1, z-.03, z)
    for i in range(n):
        a = s-i*tr
        b = s-(i+1)*tr if i < n-1 else w0
        v = z+(i+1)*h
        P.box(CONCRETE, b, a, y0, y1, min(v, zt)-.32, v-.03)
        P.box(PAVING, b, a, y0, y1, v-.03, v)
    for y, i in ((c0, 1), (c1, -1)):
        q = sorted((y, y+i*t))
        top0, top1 = z+.10, zt+.10
        slope(P, RED, 'x', *q, end-.001, xw, (zt-.85, z-.85), (top1, top0))
        if end-.001 > w0+.02:
            P.box(RED, w0, end-.0011, *q, zt-.85, top1)
            rail(R, 'x', y+i*.025, w0+.005, end, top1, MESHRED, RED, h=1.10, grip=False)
        sloped_rail(R, 'x', y+i*.025, end, xw, top1, top0, MESHRED, RED, h=1.10)
        if n > 2:                                             # 台阶段扶手
            yy = y+i*.12
            R.tube(STEEL, [(xw, yy, z+.90), (end, yy, zt+.90)], .02, 8)
            for x, zz in ((xw-.02, z), (end+.02, zt)):
                R.box(STEEL, x-.012, x+.012, yy-.012, yy+.012, zz-.02, zz+.89)
    make(P, f'JX_连桥_{name}_{FLOORS[k]}', '东侧', (-6, (c0+c1)/2, z), '平面位置和宽度按 STREAM 平面，桥面与 STREAM 楼面同高；桥面水平、高差在西端用台阶解决见东侧照片，用户 2026-12-25 同意',
         f'台阶 {n} 级、板厚、挂板高度和铺地为推定'+('；南桥照片被遮挡，做法按北桥' if name == '南桥' else ''), f'{BRIDGE}；{EAST}')
    make(R, f'JX_连桥_{name}_{FLOORS[k]}_栏板', '东侧', (-6, (c0+c1)/2, z+.6), '藕红穿孔栏板按东侧照片', '分格和扶手为推定', EAST)
    log.setdefault('连桥', {})[f'{name}{FLOORS[k]}'] = dict(桥面=round(z+25.6, 2), 楼面=round(zt+25.6, 2), 级数=n, 级高=round(abs(h), 3))


def bridges(log):
    N, Q = T.BRIDGE_N, T.BRIDGE_S
    for k in (2, 3, 4):
        bridge('北桥', k, (N[1], N[1]), (N[0], N[0]), log)
    for k in (2, 3):
        bridge('南桥', k, (Q[0][0], Q[1][0]), (Q[0][1], Q[1][1]), log)
    P = Build()                                               # 桥柱
    for x, y, hi in ((-10.30, 48.40, T.DECKS[4]), (-10.30, 44.74, T.DECKS[4]), (-10.30, 24.55, T.DECKS[3]), (-10.30, 21.15, T.DECKS[3])):
        P.box(COAT, x-.30, x+.30, y-.30, y+.30, .30, hi-.8501)
    make(P, 'JX_连桥_柱', '东侧', (-10.3, 35, 8), '柱位按 STREAM 二、三层平面', '断面 0.60 m；南桥的柱在平面上是斜放的，模型按正放；柱脚伸入地面', f'{BRIDGE}；{EAST}')


# ---------------------------------------------------------------- 电梯
def lifts(log):
    for name, (y0, y1, cs, dw) in T.LIFTS.items():
        x0, x1 = T.SHAFT_X, CX-.02
        P, G = Build(), Build()
        zt, zb = F[5]+.72, GROUND+.35
        P.box(STONE, x0-.05, x1, y0-.05, y1+.05, GROUND-.05, zb)
        P.box(DARK, x0-.05, x1, y0-.05, y1+.05, zt, zt+.12)
        lv = [zb]+[F[k]-.05 for k in range(1, 6)]+[zt]
        mid = [(a+b)/2 for a, b in zip(lv, lv[1:]) if b-a > 2]
        zs = sorted(lv+mid)
        b_ = .03
        cols = [(x0, y) for y in cuts(y0, y1, 1.55)]+[(x, y) for x in cuts(x0, x1, 1.4)[1:-1] for y in (y0, y1)]
        for x, y in cols:
            P.box(LIFT_DARK, x-b_, x+b_, y-b_, y+b_, zb, zt)
        for z in zs[1:-1]:
            P.box(LIFT_DARK, x0-.02, x0+.02, y0+.01, y1-.01, z-.025, z+.025)
            for y in (y0, y1):
                P.box(LIFT_DARK, x0+.01, x1-.001, y-.02, y+.02, z-.025, z+.025)
        G.box(BLUE, x0-.006, x0+.006, y0+.02, y1-.02, zb-.010, zt+.010)
        for y in (y0, y1):
            G.box(BLUE, x0+.02, x1, y-.006, y+.006, zb-.010, zt+.010)
        for i, c in enumerate(cs):                            # 厅门和轿厢
            for k in range(5):
                a, b, z = c-dw/2, c+dw/2, F[k]
                for u, v in ((a+.0005, a+.05), (b-.05, b-.0005)):
                    P.box(LIFT_STEEL, CX+.03, CX+.20, u, v, z, z+2.15)
                P.box(LIFT_STEEL, CX+.03, CX+.20, a+.0005, b-.0005, z+2.15, z+2.1995)
                for u, v in ((a+.05, c-.002), (c+.002, b-.05)):
                    P.box(LIFT_STEEL, CX+.07, CX+.11, u, v, z+.006, z+2.146)
                P.box(STEEL, CX+.006, CX+.20, a+.05, b-.05, z-.01, z+.003)
                q = b+.18
                P.box(LIFT_STEEL, CX+.1805+SKIN, CX+.205+SKIN, q, q+.09, z+1.05, z+1.27)
            w = (y1-y0)/len(cs)
            u, v = y0+w*i+.22, y0+w*(i+1)-.22
            z = F[0]
            P.box(LIFT_STEEL, x0+.35, x1-.12, u, v, z-.02, z+2.45)
        make(P, f'JX_{name}电梯_井架与轿厢', '电梯', ((x0+x1)/2, (y0+y1)/2, 10),
             f'{len(cs)} 部，一到五层都停，{USER}；'+('井宽 6.1 m、外凸 2.7 m 由照片反算，误差约 0.3 m' if name == '北院' else '二层门洞位置由录屏推得，误差约 0.5 m'),
             '井顶暂与屋面栏板底齐平；厅门、轿厢和井内分隔为推定，轿厢静止在一层'+('' if name == '北院' else '；井宽 3.0 m 和外凸 2.7 m 按北院推定'), f'{JX(10, 22)}' if name == '北院' else JX(12, 25))
        make(G, f'JX_{name}电梯_蓝玻璃', '电梯', ((x0+x1)/2, (y0+y1)/2, 10), '蓝玻璃按照片', '分格和颜色目测', JX(10, 22))


# ---------------------------------------------------------------- 屋顶
def roof(log):
    z = F[5]
    P, R = Build(), Build()
    heads = [(a-.35, b+.35, c-.35, d+.35) for a, b, c, d in T.STAIRHEAD.values()]
    field = polygons(5, .30)
    turf = [r for v in T.TURF.values() for r in v]
    kerb = [(a-.15, b+.15, c-.15, d+.15) for a, b, c, d in turf]
    for r in rects(field, kerb+heads):
        P.box(PAVING, *r, z-.010, z+.04)
    for r in rects(kerb, turf+heads):
        P.box(STONE, *r, z-.010, z+.18)
    for r in rects(turf, heads):
        P.box(ROOFTURF, *r, z-.010, z+.12)
    for x, y, w in T.VENTS:
        P.box(DARK, x-w/2, x+w/2, y-.45, y+.45, z-.020, z+.95)
        P.box(DARK, x-w/2-.12, x+w/2+.12, y-.57, y+.57, z+.95, z+1.05)
    make(P, 'JX_屋面_草皮与走道', '屋面', (-50, 50, z), '草皮范围、白色横带和风口位置由航拍反算', '草皮做成平面；南楼屋顶 2024 年照片里有两跨玻璃温室，按用户要求没有做，见待核清单', f'{AIR}；{AIR2}；{JX(5)}')
    # 栏板：立在女儿墙内侧
    c = .42
    P = Build()
    lines = [('x', S0+c, -92.29, EW[0]-.02), ('x', S1-c, -92.29, CX+c), ('x', M0+c, -85.09, CX+c), ('x', M1-c, -85.09, CX+c), ('x', N0+c, -82.11, CX+c), ('x', N1-c, -82.11, BUMP+c), ('x', N2-c, BUMP+c, EW[0]-.02),
             ('y', CX+c, S1-c, M0+c), ('y', CX+c, M1-c, N0+c), ('y', BUMP+c, N1-c, N2-c), ('y', EW[0]-.12, S0+c, N2-c), ('y', -92.29+.12, S0+c, S1-c), ('y', -85.09+.12, M0+c, M1-c), ('y', -82.11+.12, N0+c, N1-c)]
    for axis, q, a, b in lines:
        rail(R, axis, q, a+.03, b-.03, z+.72, h=1.0, grip=False)
        P.box(COAT, a, b, q-.10, q+.10, z-.030, z+.71) if axis == 'x' else P.box(COAT, q-.10, q+.10, a+.1001, b-.1001, z-.030, z+.7099)
    make(R, 'JX_屋面_栏板', '屋面', (-50, 50, z+1), '屋顶四周的穿孔栏板按照片', '高度按照片约高出压顶 0.8 m，立柱间距为推定', f'{SW}；{AIR}')
    make(P, 'JX_屋面_栏板基座', '屋面', (-50, 50, z), '栏板退在女儿墙内侧', '基座做法为推定', SW)
    # 中楼两个出屋面楼梯间
    for name, (x0, x1, y0, y1) in T.STAIRHEAD.items():
        P = Build()
        h, t = 3.55, .24
        s = T.STAIRS[name]
        if name.endswith('1'):
            west = [(y0+.5, y0+2.0, z+.02, z+2.6), (y0+2.6, y0+4.4, z+.02, z+2.6)]
            south = [(x0+.7, x0+2.5, z+.02, z+2.6), (x0+3.1, x1-.55, z+.02, z+2.6)]
        else:
            west, south = [(y0+1.0, y0+2.0, z+.02, z+2.3)], []
        W, E, So, No = Face(P, 'y', x0, -1), Face(P, 'y', x1, 1), Face(P, 'x', y0, -1), Face(P, 'x', y1, 1)
        W.wall(BRICK, y0+t, y1-t, z, z+h, west, t)
        E.wall(BRICK, y0+t, y1-t, z, z+h, (), t)
        So.wall(BRICK, x0, x1, z, z+h, south, t)
        No.wall(BRICK, x0, x1, z, z+h, (), t)
        P.box(CONCRETE, x0+t, x1-t, y0+t, y1-t, z+h-.20, z+h-.02)
        P.box(DARK, x0-.12, x1+.12, y0-.12, y1+.12, z+h, z+h+.14)
        P.box(FLAT, x0+.1, x1-.1, y0+.1, y1-.1, z+h+.14, z+h+.16)
        w = T.well(s)
        for r in rects([(x0+t, x1-t, y0+t, y1-t)], [w]):
            P.box(FLOOR, *r, z-.001, z+.003)
        if name.endswith('2'):
            a, b, c0, c1 = west[0]
            W.box(DARK, a, a+.05, -.17, -.08, c0, c1)
            W.box(DARK, b-.05, b, -.17, -.08, c0, c1)
            W.box(DARK, a+.05, b-.05, -.17, -.08, c1-.05, c1)
        for x in (x1-1.6, x1-1.25):                           # 南面爬梯
            P.box(DARK, x-.02, x+.02, y0-.20, y0-.16, z+.3, z+h+.9)
            P.box(DARK, x-.018, x+.018, y0-.19, y0-.0, z+h-.3, z+h-.26)
        for q in np.arange(z+.5, z+h+.6, .30):
            P.box(DARK, x1-1.58, x1-1.27, y0-.19, y0-.17, q, q+.02)
        make(P, f'JX_屋面_{name}出屋面', '屋面', ((x0+x1)/2, (y0+y1)/2, z), '位置和大小由航拍反算，与下面的梯间对齐', '高 3.55 m、洞口和爬梯按航拍大致比例，北面和东面看不清', AIR)


# ---------------------------------------------------------------- 文件
def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials()
    root = bpy.data.collections.new('教学楼')
    bpy.context.scene.collection.children.link(root)
    for n in ('墙体', '楼板', '吊顶', '窗', '门', '外檐', '楼梯', '平台', '东侧', '电梯', '屋面'):
        c = COLL[n] = bpy.data.collections.new('JX_'+n)
        root.children.link(c)
    log = {}
    for k in range(5):
        walls(k, log)
        doors(k, log)
        windows(k)
    for k in range(6):
        slabs(k)
        if k:
            edges(k, log)
    gables()
    east(log)
    stairs(log)
    grand(log)
    decks(log)
    balconies(log)
    bridges(log)
    lifts(log)
    roof(log)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    s.unit_settings.system = 'METRIC'
    s['版本'], s['标高'] = f'{VERSION} | 三栋楼、东侧长廊、大台阶、二层平台、电梯、五座连桥', 'Z=0 对应绝对标高 25.60 m；一层 26.75，二层 31.05，三至五层 34.95、38.85、42.75，屋面 46.65'
    s['未建'] = '家具、洁具、装修、标牌、管线、地下层、院子铺装和水池、植物、屋顶温室'
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    print('LOG', log, flush=True)
    print('COUNT', len(obs), '对象', sum(len(m.polygons) for m in bpy.data.meshes), '面', flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
