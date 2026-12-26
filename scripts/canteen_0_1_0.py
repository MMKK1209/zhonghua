"""食堂体育馆单体 0.1.0：北段食堂、门厅、训练馆的外观和屋面，西侧二层走道和柱廊，南端楼梯。窗后只有楼板、柱子和墙。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/canteen_0_1_0.py [-- 输出.blend]

坐标与 STREAM 相同：局部 x 向东、y 向北（米），z = 0 对应绝对标高 25.60 m。平面数据在 canteen_plan.py，照片机位在 photo_cameras_canteen_0_1_0.py。
用户 2026-12-26 定：整栋外观一次做完，一、二层餐厅室内放到 0.2.0；走道和主席台一起做（主席台在全校文件里）；
训练馆南面两处墙上网找照片，门厅东面先推定；窗后做楼板和柱子；光伏板、空调外机、储物柜、消火栓、馆牌都做，柱上展板只做空白板；植物不建。
"""
from math import cos, hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_v6_9_2 as V
import stream_v6_9_3 as S
from admin_0_1_0 import Face, along, dogleg, flat, guard, rects
from stream_v6_9_2 import Build, cuts
from stream_v6_9_3 import chain, shifted, sweep
import canteen_plan as C
from canteen_plan import DN, DS, F1, F2, F3, F4, FC, TOP_C, X, XE, XM, XU, XW, Y

ROOT = Path(__file__).resolve().parents[1]
STREAM, ADMIN = ROOT/'models/blender/STREAM_V6_9_4.blend', ROOT/'models/blender/Admin_0_2_1.blend'
OUT = ROOT/'models/blender/Canteen_0_1_0.blend'
VERSION, TAG = '0.1.0', '食堂体育馆 0.1.0'

# ---------------------------------------------------------------- 依据
REF = 'references/微信图片_20261224'
G = 'references/食堂体育馆/'
PLAN = f'食堂体育馆二层平面 {REF}174531_85_16.jpg'
AIR = f'东北角航拍 {REF}174539_92_16.jpg（约 2022）'
EXT = f'建筑外观 {REF}174538_91_16.jpg（约 2022）'
SOUTH = f'南面全景 {G}ex07（约 2022）'
NW = f'西北角底层 {G}ex08（约 2022）'
COURT = f'球场侧 {G}ex01、ex02（2026-05）'
NIGHT = 'references/13E0DF68….png、A56A320A….png（2024-12-15）'
DRONE = '抖音“跑操比赛进行中” references/操场/dy06、dy09（2024-12-18）'
BIM = 'B 站 BV1HQ4y1r7A9（2021-09，设计阶段 BIM）'
SAT = 'Esri 卫星影像 2025-06-05'

# ---------------------------------------------------------------- 材质
WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK, BEIGE, PALE = V.WHITE, V.PLASTER, V.RED, V.SEAM, V.DARK, V.GLASS, V.BRICK, V.BEIGE, V.PALE
STONE, STEEL, CONCRETE, SOIL, BACK, PAVING, LOUVRE = S.STONE, S.STEEL, S.CONCRETE, S.SOIL, S.BACK, V.PAVING, V.LOUVRE
UNIT = 'ST_涂料_瓷白粉末涂层'
GRANITE = 'XZ_石材_灰花岗岩铺地'
USED = [WHITE, PLASTER, RED, SEAM, DARK, GLASS, BRICK, BEIGE, PALE, STONE, STEEL, CONCRETE, SOIL, BACK, PAVING, LOUVRE, UNIT]
STRIP, WOOD, PV, MEMB, HYDRANT, SIGN = 'SG_涂料_浅藕条板', 'SG_木饰面_坐凳棕', 'SG_专项_光伏板', 'SG_专项_屋面浅灰卷材', 'SG_涂料_消火栓红', 'SG_涂料_馆牌红'
COLL = {}
W = .30                                                       # 外墙厚


def materials():
    for src_file, names in ((STREAM, USED), (ADMIN, [GRANITE])):
        with bpy.data.libraries.load(str(src_file), link=False) as (src, dst):
            missing = [m for m in names if m not in src.materials]
            assert not missing, missing
            dst.materials = list(names)

    def plain(name, colour, rough, note, metal=0.):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = (*colour, 1), rough, metal
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = note, '颜色由照片目测，没有引擎贴图'
    plain(STRIP, (.62, .49, .43), .5, f'{NW}；{COURT}')
    plain(WOOD, (.235, .095, .045), .6, f'{NW}；{NIGHT}')
    plain(PV, (.018, .032, .075), .18, f'{SOUTH}；{SAT}')
    plain(MEMB, (.56, .575, .59), .85, f'{SOUTH}；{AIR}')
    plain(HYDRANT, (.42, .022, .018), .4, COURT)
    plain(SIGN, (.42, .018, .035), .45, COURT)


def make(P, name, col, origin, sure, unknown, source):
    P.bm.normal_update()
    o = P.make(name, COLL[col], origin, sure, unknown, source)
    assert o.name == name, (o.name, name)
    for k in list(o.keys()):
        if '复核' in k:
            del o[k]
    o['版本'] = TAG
    o.data.name = 'ME_'+name[3:]
    return o


# ---------------------------------------------------------------- 工具
class Slant(Face):
    """斜墙。s 用 x 坐标记，沿墙的长度按斜率换算；d 仍是离外皮的距离。"""

    def __init__(self, P):
        a, b = Vector(C.TIP), Vector(C.HEEL)
        self.P, self.u = P, (b-a).normalized()
        self.n = Vector((self.u.y, -self.u.x))                # 朝外：东南
        self.a = a

    def at(self, s, d):
        return self.a+self.u*((s-self.a.x)/self.u.x)+self.n*d

    def box(self, mat, s0, s1, d0, d1, z0, z1):
        if s1-s0 > 1e-4 and z1-z0 > 1e-4:
            self.P.prism(mat, [self.at(s0, d0), self.at(s1, d0), self.at(s1, d1), self.at(s0, d1)], z0, z1)


def layer(F, mat, s0, s1, z0, z1, holes, d0, d1):
    """留洞的一层，拆成不重叠的矩形。"""
    cut = [h[:4] for h in holes if h[0] < s1 and h[1] > s0 and h[2] < z1 and h[3] > z0]
    for a, b, c, d in (rects([(s0, s1, z0, z1)], cut) if cut else [(s0, s1, z0, z1)]):
        F.box(mat, a, b, d0, d1, c, d)


def clad(F, s0, s1, bands, strips, holes=(), core=PLASTER, step=1.1, t=W):
    """白色铝板幕墙：板厚 30 mm，缝 10 mm，浅藕色条按各带的位置。bands 自上而下。"""
    holes = [h[:4] for h in holes]
    layer(F, core, s0, s1, bands[-1], bands[0], holes, -t, -.04)
    layer(F, SEAM, s0, s1, bands[-1], bands[0], holes, -.04, -.03)
    n = 0
    for k, (z1, z0) in enumerate(zip(bands, bands[1:])):
        mid = [c for c in strips.get(k, []) if s0+.3 < c < s1-.3]
        marks = [s0]
        for c in sorted(mid):
            marks += cuts(marks[-1], c-.275, step)[1:]+[c+.275]
        marks += cuts(marks[-1], s1, step)[1:]
        for a, b in zip(marks, marks[1:]):
            mat = STRIP if any(abs((a+b)/2-c) < .02 for c in mid) else WHITE
            u, v = a+(.005 if a > s0 else 0), b-(.005 if b < s1 else 0)
            p, q = z0+(.005 if k < len(bands)-2 else 0), z1-(.005 if k else 0)
            layer(F, mat, u, v, p, q, holes, -.03, 0)
            n += 1
    return n


def brick(F, s0, s1, z0, z1, holes=(), t=W):
    layer(F, BRICK, s0, s1, z0, z1, holes, -.12, 0)
    layer(F, PLASTER, s0, s1, z0, z1, holes, -t, -.12)


def glaze(F, s0, s1, z0, z1, n=1, hs=(), set_=.14, f=.05, vs=None, doors=(), head=None):
    """一整片窗：外框、竖梃、横梃、一片玻璃。doors：竖分的序号，做成门扇，门上到 head。"""
    a, b = -set_-.08, -set_
    F.box(DARK, s0, s0+f, a, b, z0, z1)
    F.box(DARK, s1-f, s1, a, b, z0, z1)
    F.box(DARK, s0+f, s1-f, a, b, z0, z0+f)
    F.box(DARK, s0+f, s1-f, a, b, z1-f, z1)
    m = vs if vs is not None else [s0+f+(s1-s0-2*f)*i/n for i in range(1, n)]
    for q in m:
        F.box(DARK, q-f/2, q+f/2, a, b, z0+f, z1-f)
    bays = list(zip([s0+f]+[q+f/2 for q in m], [q-f/2 for q in m]+[s1-f]))
    for h in hs:
        for i, (u, v) in enumerate(bays):
            if not (i in doors and h < head-.01):
                F.box(DARK, u, v, a, b, h-f/2, h+f/2)
    F.box(GLASS, s0+f-.006, s1-f+.006, -set_-.046, -set_-.034, z0+f-.006, z1-f+.006)
    for i in doors:
        u, v = bays[i]
        F.box(DARK, u, v, a, b, z0+f, z0+f+.12)
        q = v-.09 if i % 2 == 0 else u+.09
        F.box(STEEL, q-.014, q+.014, b+.03, b+.06, z0+.65, z0+1.55)
        for h in (.75, 1.40):
            F.box(STEEL, q-.010, q+.010, b, b+.031, z0+h, z0+h+.02)


def reveal(F, s0, s1, z0, z1, mat=DARK, depth=.135):
    """洞口四边的收口板，盖住幕墙的层次。"""
    e, d0, d1 = .012, -depth, .006
    F.box(mat, s0, s0+e, d0, d1, z0, z1)
    F.box(mat, s1-e, s1, d0, d1, z0, z1)
    F.box(mat, s0+e, s1-e, d0, d1, z1-e, z1)
    F.box(mat, s0+e, s1-e, d0, d1, z0, z0+e)


def window(F, s0, s1, z0, z1, n=1, hs=(), **k):
    reveal(F, s0, s1, z0, z1)
    glaze(F, s0+.012, s1-.012, z0+.012, z1-.012, n, hs, **k)


def portal(F, s0, s1, z0, z1, out, th=.30, foot=True, back=0.):
    """藕红色铝板框，四边或三边，伸出 out。"""
    F.box(RED, s0, s0+th, back, out, z0, z1)
    F.box(RED, s1-th, s1, back, out, z0, z1)
    F.box(RED, s0+th, s1-th, back, out, z1-th, z1)
    if foot:
        F.box(RED, s0+th, s1-th, back, out, z0, z0+th)


def cap(P, x0, x1, y0, y1, z):
    P.box(DARK, x0, x1, y0, y1, z, z+.05)


# ---------------------------------------------------------------- 北面
def north(log):
    # 三、四层的白框
    P = Build()
    a, b, z0, z1, y0, y1 = XU, XE, C.FRAME, C.HALL, C.YF, -60.45
    L, R = C.LIP
    F = Face(P, 'x', y0, 1)
    joints = cuts(a, b, 1.55)
    for u, v in zip(joints, joints[1:]):                      # 上下两条板带
        g = .005
        F.box(WHITE, u+g, v-g, -.03, 0, z0, z0+.35)
        F.box(WHITE, u+g, v-g, -.03, 0, z0+.36, z0+.75)
        F.box(WHITE, u+g, v-g, -.03, 0, z1-.65, z1-.25)
        F.box(WHITE, u+g, v-g, -.03, .03, z1-.24, z1)
    for u, v in ((a, L), (R, b)):
        for c, d in zip(cuts(z0+.76, z1-.66, 2.1), cuts(z0+.76, z1-.66, 2.1)[1:]):
            F.box(WHITE, u, v, -.03, 0, c+.005, d-.005)
    F.box(SEAM, a, b, -.05, -.03, z0+.02, z0+.74)
    F.box(SEAM, a, b, -.05, -.03, z1-.64, z1-.02)
    F.box(SEAM, a+.02, L-.02, -.05, -.03, z0+.74, z1-.64)
    F.box(SEAM, R+.02, b-.02, -.05, -.03, z0+.74, z1-.64)
    P.box(WHITE, a+W, b-W, -61.25, y0-.05, z0+.002, z0+.13)     # 底板、窗台；底板盖过三层内退的墙
    P.box(WHITE, a+W, b-W, y1, y0-.05, z0+.60, z0+.75)
    P.box(WHITE, a+W, L, y1, y0-.05, z0+.76, z1-.65)           # 两侧
    P.box(WHITE, R, b-W, y1, y0-.05, z0+.76, z1-.65)
    slope = lambda x, y: 22.40-(y0-.05-y)*.93
    P.slab(BEIGE, [(L, y1), (R, y1), (R, y0-.05), (L, y0-.05)], slope, lambda x, y: slope(x, y)+.06)       # 斜顶
    for u in cuts(L, R, 1.55)[1:-1]:
        P.slab(SEAM, [(u-.006, y1), (u+.006, y1), (u+.006, y0-.05), (u-.006, y0-.05)], lambda x, y: slope(x, y)-.004, slope)
    make(P, 'SG_外立面_北面_三四层白框', 'SG_外立面', (46, y0, 18), '框的外轮廓和高度由四张照片平差，误差约 0.2 m；北边线 y = -58.7', '板缝按外观照片的节奏', f'{EXT}；{AIR}；{BIM}')

    # 框内：白板、玻璃、红框、竖片
    P = Build()
    F = Face(P, 'x', C.YN, 1)
    zf, ze = z0+.75, 19.42
    for u, v in zip(cuts(L, R, 1.55), cuts(L, R, 1.55)[1:]):
        F.box(WHITE, u+.005, v-.005, -.03, 0, ze+.10, 20.93)
    F.box(SEAM, L, R, -.05, -.03, ze+.10, 20.93)
    F.box(PLASTER, a+W, b-W, -.30, -.05, 19.95, 21.2)
    F.box(WHITE, L, C.RED_N, 0, .42, ze, ze+.10)
    vs = [C.RED_N-1.43*i for i in range(1, 11)]
    glaze(F, L, C.RED_N, zf, ze, hs=C.ROWS_N, vs=sorted(vs), set_=.02, f=.07)
    x0 = C.RED_N
    portal(F, x0, R, zf, 19.95, 1.28, .42, foot=False)
    glaze(F, x0+.42, R-.42, zf, 19.53, n=round((R-x0-.84)/1.8), hs=[15.6, 17.6], set_=.10, f=.06)
    make(P, 'SG_外立面_北面_框内窗墙与藕红框', 'SG_外立面', (46, C.YN, 17), '玻璃分格、红框位置和伸出由照片量得', '竖片后面的窗分格看不清，为推定', f'{EXT}；{AIR}')
    P = Build()
    n = 0
    for q in C.FINS_N:
        F = Face(P, 'x', C.YN, 1)
        F.box(WHITE, q-.02, q+.02, .55, 1.00, zf+.10, 19.50)
        F.box(DARK, q-.035, q+.035, .55, .75, zf, zf+.10)
        n += 1
    make(P, 'SG_外立面_北面_遮阳竖片', 'SG_外立面', (55, C.YN, 16), '间距 0.60 m 由航拍量得', '片深 0.45 m、厚 40 mm 和底座为推定；实物略有扭转，做成直片', f'{AIR}；{EXT}')
    log['北面竖片'] = n

    # 三层：走道 34.60 上的门窗
    P = Build()
    F = Face(P, 'x', C.Y3, 1)
    lo, hi, head = C.DECK, C.FRAME, 11.90
    F.box(DARK, 19.0, 73.2, -.12, 0, lo-.02, lo+.15)          # 门槛
    brick(F, 19.0, 20.9, lo+.15, hi)
    F.box(DARK, 20.9, 63.6, -.20, 0, head, hi)                # 窗上封板
    piers = [(35.0, 36.6), (45.6, 47.1), (53.6, 55.4)]
    for u, v in piers:
        F.box(DARK, u, v, -.20, 0, lo+.15, head)
    glaze(F, 20.9, 35.0, lo+.15, head, 10, [11.10], set_=.04)
    glaze(F, 36.6, 45.6, lo+.15, head, 6, [11.10], set_=.04)
    glaze(F, 47.1, 53.6, lo+.15, head, 8, [11.55], set_=.04, doors=range(8), head=11.55)
    glaze(F, 55.4, 63.6, lo+.15, head, 6, [11.10], set_=.04)
    F.box(RED, 63.6, 64.1, -1.6, 0, lo, hi)
    F.box(RED, 68.05, 73.2, -.30, 0, lo, hi)
    for u in (69.8, 71.5):
        F.box(SEAM, u-.005, u+.005, 0, .002, lo, hi)
    Q = Face(P, 'x', C.Y3-1.6, 1)                             # 楼梯间门口退进
    glaze(Q, 64.1, 68.05, lo+.15, hi, 4, [11.55], set_=.04, doors=(1, 2), head=11.55)
    P.box(GRANITE, 64.1, 68.05, C.Y3-1.6, C.Y3, lo-.15, lo+.005)
    make(P, 'SG_外立面_北面_三层门窗', 'SG_外立面', (46, C.Y3, 11), '开间、柱、藕红墙和门口的位置由航拍和外观照片量得', '门的样式、楼梯间门口的退进深度为推定', f'{AIR}；{EXT}')

    # 二层北墙和主入口门廊
    P = Build()
    F = Face(P, 'x', C.YN, 1)
    up = [(*v, 5.25, 7.60) for v in C.VOIDS_N]
    down = [(*v, .90, 3.50) for v in C.VOIDS_N]
    brick(F, XW, 23.1, -.3, 7.90)
    layer(F, PLASTER, 23.1, 47.0-W, -.3, 7.90, up+down, -W, 0)
    for u, v, c, d in up+down:
        glaze(F, u, v, c, d, round((v-u)/1.4), [d-.75], set_=.12)
    E = Face(P, 'y', 47.0, 1)
    E.box(PLASTER, C.YN-W, C.YN, -W, 0, -.3, 7.90)
    glaze(E, -67.5, C.YN-W, F2, 7.90, 5, [7.15], set_=.05)
    E.box(DARK, -67.8, -67.5, -.20, 0, F2, 7.90)
    D = Face(P, 'x', -67.8, 1)
    d0, d1 = C.DOORS_N
    glaze(D, 47.0, d0, F2, 7.90, 1, [7.15], set_=.05)
    glaze(D, d0, d1, F2, 7.90, 8, [7.15], set_=.05, doors=range(8), head=7.15)
    glaze(D, d1, 64.02, F2, 7.90, 7, [7.15], set_=.05)
    B = Face(P, 'y', 64.02, -1)
    B.box(PALE, -68.1, -64.0, -W, 0, F2-.02, 7.92)
    B = Face(P, 'x', -64.0, 1)
    B.box(PALE, 64.02+W, XE-W, -W, 0, -.3, 7.92)
    P.box(PLASTER, 46.7, 64.3, -61.22, -60.92, -.3, 4.08)     # 门廊下挡土
    P.box(PLASTER, 64.0, 64.3, -64.0, -61.22, -.3, 4.08)
    make(P, 'SG_外立面_北面_二层墙与主入口', 'SG_外立面', (46, -62, 5), '门廊、四樘门和侧墙按二层平面；三段大窗由外观照片量得', '一层窗照二层推定；门窗分格为推定', f'{PLAN}；{EXT}')
    P = Build()
    P.box(CONCRETE, 47.0, 74.1, -67.6, -60.92, 4.08, F2-.045)
    P.tiles(GRANITE, [(47.0, -67.6), (64.0, -67.6), (64.0, -60.95), (47.0, -60.95)], (47.0, -60.95), (1, 0), 1.2, .6, F2-.045, F2-.015, .004)
    for i in range(4):                                        # 四级，0.1625
        P.box(STONE, 47.05, 63.95, -60.95, -59.47-.33*i, 3.98 if i == 0 else 4.0+.1625*i, 4.0+.1625*(i+1)-(.015 if i == 3 else 0))
    dogleg(P, (65.6, 73.9, -63.8, -61.3), 'x', F1, F2, 2)
    dogleg(P, (65.6, 73.9, -63.8, -61.3), 'x', F2, F3, 2)
    make(P, 'SG_外立面_北面_门廊地面与外楼梯', 'SG_外立面', (58, -63, 4), '门廊 4.485、台阶位置和东北角外楼梯按二层平面', '楼梯踏步细部和栏杆未做，等室内一起做', PLAN)


# ---------------------------------------------------------------- 西面
def west(log):
    # 白框西端
    P = Build()
    F = Face(P, 'y', XU, -1)
    n = clad(F, C.YB, C.YF-.05, [C.HALL, 21.0, 16.9, C.FRAME], C.SIDE)
    n += clad(F, C.YB, -60.2, [C.FRAME, 9.0, 8.1], {0: C.SIDE[3], 1: C.SIDE[4]})
    P.box(WHITE, XU+W, 19.0+W, -60.2-.25, -60.2, 8.1, C.FRAME)      # 端头
    P.box(DARK, XU+.02, XW-.02, C.YB, -61.25, 8.0, 8.1)        # 底
    K = Face(P, 'x', C.YB, -1)                                # 框的南侧，露在屋面以上和缩口里
    K.box(WHITE, XU+W, 19.6, -.25, 0, 8.1, 20.1)
    doors = [(21.5, 23.3, 20.35, 22.3), (26.7, 35.9, 20.35, 22.3)]
    layer(K, WHITE, XU+W, XM, 20.1, C.HALL, doors, -.25, 0)
    for u, v, c, d in doors:
        K.box(DARK, u, v, -.20, -.10, c, d)
        for i in range(int((d-c)/.12)):
            K.box(SEAM, u+.04, v-.04, -.10, -.07, c+.05+.12*i, c+.11+.12*i)
    make(P, 'SG_外立面_西面_白框端墙', 'SG_外立面', (XU, -62, 15), '轮廓、横缝和色条由西北角照片量得', '朝南一面屋面以上的百叶按全景照片，分格为推定', f'{NW}；{SOUTH}；{PLAN}（虚线 x = 18.7）')

    # 缩口和藕红盒
    P = Build()
    F = Face(P, 'y', 19.6, -1)
    F.box(BEIGE, C.YR, C.YB, -W, 0, 18.76, 20.55)
    F.box(DARK, C.YR, C.YB, -W, .06, 20.55, 20.75)
    F.box(PLASTER, C.YR, C.YB, -W, -.12, 8.1, 18.76)
    F.box(DARK, C.YR, C.YB, -.12, -.08, 8.1, 18.76)
    m = (C.YR+C.YB)/2
    for u, v in ((C.YR+.04, m-.04), (m+.04, C.YB-.04)):
        for i in range(24):
            z = 15.95+.115*i
            P.slab(LOUVRE, [(19.61, u), (19.67, u), (19.67, v), (19.61, v)], lambda x, y, z=z: z+(x-19.61)*.9, lambda x, y, z=z: z+.012+(x-19.61)*.9)
    F.box(DARK, m-.04, m+.04, -.08, 0, 15.9, 18.76)
    x0, x1, y0, y1, z0, z1 = 16.25, 18.66, -68.05, -64.40, 7.92, 15.31
    P.box(BACK, x0+.03, x1, y0+.03, y1-.03, z0+.03, z1-.03)
    zz = [z0, 9.16, 10.20, 11.41, 12.63, 14.36, z1]          # 盒子离镜头近，按 x = 16.25 折算
    for c, d in zip(zz, zz[1:]):
        for u, v in ((y0, -66.30), (-66.30, -65.02), (-65.02, y1)):
            P.box(RED, x0, x0+.028, u+.005, v-.005, c+.005, d-.005)
        for q in (y0, y1-.028):
            for u, v in zip(cuts(x0+.03, x1, 1.6), cuts(x0+.03, x1, 1.6)[1:]):
                P.box(RED, u+.005, v-.005, q, q+.028, c+.005, d-.005)
    P.box(RED, x0+.002, x1, y0+.002, y1-.002, z1-.028, z1+.002)
    P.box(RED, x0+.002, x1, y0+.002, y1-.002, z0-.002, z0+.028)
    P.box(RED, 17.0, 18.65, y1+.002, -64.25, 12.27, 14.00)
    P.box(RED, 18.66, 19.55, y0, C.YB-.02, z0, z1)
    make(P, 'SG_外立面_西面_缩口与藕红盒', 'SG_外立面', (18, -66.5, 14), '高度、宽度和板缝由西北角照片量得；藕红盒西沿按平面虚线', '盒子里面是什么不清楚，做成实体', f'{NW}；{EXT}；{PLAN}')

    # 砖盒
    P = Build()
    F = Face(P, 'y', XU, -1)
    n0, s0 = C.YR, C.YS
    holes = [(r[0][0]+.30, r[0][1]-.30, r[1][0]+.30, r[1][1]-.30) for r in C.RED_W]
    brick(F, s0+W, n0-W, C.UP, C.BOX-.05, holes)
    K = Face(P, 'x', s0, -1)
    sw = [(21.3, 22.1, 12.3, 14.2), (21.3, 22.1, 8.9, 10.6)]
    brick(K, XU, XM-.02, C.UP, C.BOX-.05, sw)
    for u, v, c, d in sw:
        window(K, u, v, c, d)
    N = Face(P, 'x', n0, 1)
    N.box(DARK, XU, XU+.35, -W, 0, C.UP, C.BOX-.05)
    N.box(BRICK, XU+.35, 19.9, -W, 0, C.UP, C.BOX-.05)
    P.box(DARK, XU+.02, XW-.02, s0+W, n0-W, C.UP-.10, C.UP)      # 挑檐底
    P.box(DARK, XW-.02, 29.55, s0+W, C.YS2, C.UP-.10, C.UP)
    cap(P, XU-.03, XU+W+.03, s0-.03, n0+.03, C.BOX-.05)
    cap(P, XU+W+.03, XM-.02, s0-.03, s0+W+.03, C.BOX-.05)
    make(P, 'SG_外立面_西面_灰砖盒', 'SG_外立面', (XU, -98, 14), '上下沿、北端由西北角照片量得，西沿按平面虚线并由照片拟合证实', '南面两扇小窗按球场侧照片，尺寸为推定；屋面落水管未做', f'{NW}；{COURT}；{SOUTH}')

    # 两个藕红窗框
    P = Build()
    F = Face(P, 'y', XU, -1)
    n = 0
    for k, ((a, b), (z0, z1)) in enumerate(C.RED_W):
        portal(F, a, b, z0, z1, .77, .30)
        for q in cuts(a, b, 3.0)[1:-1]:
            F.box(SEAM, q-.005, q+.005, .77, .772, z0, z0+.30)
            F.box(SEAM, q-.005, q+.005, .77, .772, z1-.30, z1)
        u, v, lo, hi = a+.30, b-.30, z0+.30, z1-.30
        if k == 0:                                            # 上下两排窗，中间是楼板
            F.box(PALE, u, v, -W, -.10, 12.68, 13.65)
            glaze(F, u, v, lo, 12.68, round((v-u)/1.2), [11.33], set_=.14)
            glaze(F, u, v, 13.65, 14.55, round((v-u)/1.2), set_=.14)
            F.box(DARK, u, v, -W, -.10, 14.55, hi)
        else:
            glaze(F, u, v, lo, hi, round((v-u)/1.2), [11.33], set_=.14)
        q = b-1.32
        while q > a+.35:
            F.box(WHITE, q-.02, q+.02, .20, .65, lo+.09, hi-.10)
            F.box(DARK, q-.03, q+.03, .25, .40, lo, lo+.09)
            q -= C.FIN
            n += 1
    make(P, 'SG_外立面_西面_藕红窗框与竖片', 'SG_外立面', (XU, -96, 12), '北边一个的边框、窗和竖片间距 0.60 m 由西北角照片量得；两框的范围按平面虚线', '南边一个的高度由 2024-12 照片估读，误差约 0.3 m', f'{NW}；{NIGHT}；{PLAN}')
    log['西面竖片'] = n

    # 二层：退在走道后面
    P = Build()
    F = Face(P, 'y', XW, -1)
    y0, y1 = C.YS2, C.YN
    win = [(a, b, F2-.05, 7.92) for a, b in C.WEST2]
    gate = (*C.DOOR2, F2-.05, 7.92)
    brick(F, y0+W, y1-W, 3.9, 7.92, win+[gate])
    for a, b, c, d in win:
        F.box(DARK, a, b, -.22, -.14, 7.27, d)
        glaze(F, a, b, c, 7.27, round((b-a)/1.4), [6.55], set_=.14)
    a, b, c, d = gate
    for u, v in ((a, a+.30), (b-.30, b)):
        F.box(PLASTER, u, v, -1.55, -W, c, d)
    Q = Face(P, 'y', XW+1.30, -1)
    glaze(Q, a+.30, b-.30, c, d, 6, [7.05], set_=.04, doors=(1, 2, 3, 4), head=7.05)
    P.box(GRANITE, XW-.02, XW+1.30, a+.30, b-.30, 4.4, F2-.03)
    K = Face(P, 'x', y0, -1)
    brick(K, XW, 29.55, DS-.6, 7.90)
    make(P, 'SG_外立面_西面_二层窗墙', 'SG_外立面', (XW, -94, 6), '窗段、退进的门和墙按二层平面，高度由西北角照片量得', '竖分 1.4 m 左右，北段照片看得到，其余照推', f'{PLAN}；{NW}；{COURT}')

    # 一层
    P = Build()
    F = Face(P, 'y', XW, -1)
    win = [(a, b, .45, 3.45) for a, b in C.WEST1]
    gate = (*C.DOOR1, -.02, 3.45)
    brick(F, y0+W, y1-W, -.3, 3.9, win+[gate])
    for a, b, c, d in win:
        glaze(F, a, b, c, d, 4, [2.62], set_=.14)
    a, b, c, d = gate
    glaze(F, a, b, .165, d, 2, [2.62], set_=.14, doors=(0, 1), head=2.62)
    F.box(STONE, a, b, -W, 0, -.05, .165)
    make(P, 'SG_外立面_西面_一层窗墙', 'SG_外立面', (XW, -94, 2), '南段的门、窗和砖墙由 2026-05 照片量得，北段砖墙由西北角照片量得', '一层没有平面，窗按柱距排，误差约 0.5 m', f'{COURT}；{NIGHT}；{NW}')


# ---------------------------------------------------------------- 东面
def east(log):
    P = Build()
    F = Face(P, 'y', XE, 1)
    bay = [(q-C.BAY['w']+.08, q-.10, 9.30, 22.75) for q in C.BAYS]
    big = [C.E_STAIR, C.E_STAIR2, *C.E_SERVICE]
    small = [(-109.9, -106.7, .6, 1.95, 2), (-106.05, -105.1, .03, 2.1, 1), (-113.5, -112.4, .6, 1.95, 1)]
    holes = [w[:4] for w in C.E_WIN]+[w[:4] for w in small]+bay+big
    n = clad(F, C.YS, C.YF-.05, [C.HALL, 21.0, 16.9, C.FRAME], C.EAST, holes)
    n += clad(F, C.YS, -60.2, C.BANDS[3:], {k-3: v for k, v in C.EAST.items() if k > 2}, holes)
    for a, b, c, d, k in C.E_WIN+small:
        window(F, a, b, c, d, k)
    for a, b, c, d in big[:2]:
        for u, v in ((a, a+.02), (b-.02, b)):
            F.box(RED, u, v, -W-.02, .008, c, d)
        F.box(RED, a+.02, b-.02, -W-.02, .008, d-.02, d)
        F.box(RED, a+.02, b-.02, -W-.02, .008, c, c+.02)
    N = Face(P, 'x', -60.2, 1)                                # 东北角柱
    N.box(WHITE, 73.2, XE-W, -1.3, 0, -.3, 12.64)
    make(P, 'SG_外立面_东面_白墙与窗', 'SG_外立面', (XE, -94, 12), '二层窗的位置按平面尺寸，与航拍量得的相差不到 0.2 m；横缝和色条由航拍量得', '一层窗和门被树挡住大半，为估读', f'{AIR}；{PLAN}')
    log['东面板'] = n

    P = Build()                                               # 凸窗
    o, w, (z0, z1) = C.BAY['out'], C.BAY['w'], C.BAY['z']
    x0, x1 = XE+.002, XE+o
    for a in C.BAYS:
        b = a-w
        zs = cuts(z0, z1, 1.40)
        for c, d in zip(zs, zs[1:]):
            c, d = c+(.005 if c > z0 else 0), d-(.005 if d < z1 else 0)
            P.box(WHITE, x0, x1, a-.10, a, c, d)              # 北侧板
            P.box(WHITE, x1-.09, x1, b, b+.07, c, d)          # 南侧前沿
            P.prism(WHITE, [(x0, b), (x1-.09, b), (x1-.09, b+.07), (x0, a-1.30)], c, d)       # 斜的反光板
        P.box(SEAM, x0+.01, x1-.01, a-.09, a-.01, z0+.01, z1-.01)
        P.prism(SEAM, [(x0+.01, b+.01), (x1-.11, b+.01), (x1-.11, b+.05), (x0+.01, a-1.40)], z0+.01, z1-.01)
        P.box(WHITE, x0, x1, b+.07, a-.10, z1-.09, z1-.001)
        P.box(WHITE, x0, x1, b+.07, a-.10, z0+.001, z0+.10)
        wedge = lambda x, y, a=a, b=b: z1-.10-max(0., (y-b-.07))/(w-.17)*3.9      # 顶部的斜板
        P.slab(WHITE, [(x0+.02, b+.40), (x1-.12, b+.40), (x1-.12, a-.10), (x0+.02, a-.10)], wedge, z1-.09)
        F = Face(P, 'y', XE-.05, 1)
        glaze(F, a-1.28, a-.11, 9.31, 22.74, 1, cuts(9.31, 22.74, 2.2)[1:-1], set_=.02, f=.04)
    make(P, 'SG_外立面_东面_七个凸窗', 'SG_外立面', (XE+.6, -91, 16), '位置和伸出按平面虚线，宽 2.08 m、上下沿由航拍量得', '里面的斜板和窄窗按航拍的明暗判断，内部构造为推定', f'{AIR}；{PLAN}')


# ---------------------------------------------------------------- 南面和门厅
def south(log):
    P = Build()
    F = Face(P, 'x', C.YS, -1)
    clad(F, XM, XE-W, [C.HALL, 21.0, 16.9, C.FRAME, 9.0], C.SOUTH)
    clad(F, X['7'], XE-W, [9.0, 5.1, -.3], {0: [70.2]})
    F.box(DARK, 38.6, 39.0, .001, .02, 17.2, 17.6)
    make(P, 'SG_外立面_南面_大厅白墙', 'SG_外立面', (56, C.YS, 14), '边线、横缝和色条由南面全景量得', '下半截被训练馆挡住，为推定', SOUTH)

    P = Build()                                               # 门厅
    F = Face(P, 'y', 29.55, -1)
    a, b = C.YK, C.YS2
    door = (-131.45, -127.15, DS, 6.10)
    layer(F, PALE, a+.01, C.YS, 6.10, C.LOBBY, [], -W, 0)
    layer(F, PALE, C.YS, b, 6.10, 7.90, [], -W, 0)
    layer(F, PALE, a+.01, b, DS-.3, 6.10, [door], -W, 0)
    glaze(F, *door, 6, [5.45], set_=.10, doors=(1, 2, 3, 4), head=5.45)
    F.box(RED, door[0]-.2, door[1]+.2, 0, 1.0, 6.10, 6.24)
    K = Face(P, 'x', C.YS2, -1)
    K.box(PLASTER, 29.55, X['7'], -W, 0, -.3, 7.90)
    E = Face(P, 'y', X['7'], 1)
    clad(E, a+.01, C.YS, [17.0, 12.70, 9.0, 5.1, -.3], {})
    P.box(MEMB, 29.86, 55.19, a+.012, C.YS-.002, C.LOBBY-.25, C.LOBBY)
    P.box(DARK, 33.0, 48.8, -131.6, -129.2, C.LOBBY, C.LOBBY+.35)
    P.box(GLASS, 33.1, 48.7, -131.5, -129.3, C.LOBBY+.35, C.LOBBY+.37)
    for u in cuts(33.0, 48.8, 1.6)[1:-1]:
        P.box(DARK, u-.03, u+.03, -131.5, -129.3, C.LOBBY+.37, C.LOBBY+.40)
    P.box(WHITE, 55.2, X['7']-W, a+.01, C.YS-.01, C.LOBBY-.25, 17.0)
    make(P, 'SG_外立面_门厅连接体', 'SG_外立面', (47, -130.5, 8), '平面位置和西门按二层平面；东端高起的一块和天窗的范围由全景和卫星影像估读', '屋顶标高、东面墙和天窗的做法为推定（用户 2026-12-26 同意）', f'{PLAN}；{SOUTH}；{SAT}')

    P = Build()                                               # 后勤平台和坡道
    P.box(PALE, 74.45, 77.40, -124.0, -118.15, 1.8, 4.60)
    P.tiles(PAVING, [(74.45, -124.0), (77.40, -124.0), (77.40, -118.15), (74.45, -118.15)], (74.45, -118.15), (1, 0), .6, .6, 4.60, F2, .004)
    r1, r2 = chain([(-128.4, 4.28), (-124.0, 4.65)]), chain([(66.0, 3.70), (75.0, 4.28)])
    r3 = chain([(66.0, 3.70), (77.4, 2.90)])
    P.slab(PALE, [(74.45, -130.5), (77.40, -130.5), (77.40, -128.4), (74.45, -128.4)], 1.8, 4.28)
    sweep(P, PALE, 'y', 74.45, 77.40, -128.4, -124.0, 1.8, r1)
    P.box(PALE, X['7']+.02, 66.0, C.YK+.02, C.YS-.02, 1.8, 3.70)
    sweep(P, PALE, 'x', -130.45, C.YS-.02, 66.0, 74.45, 1.8, r2)
    sweep(P, PALE, 'x', C.YK+.02, -130.55, 66.0, 77.40, 1.8, r3)
    n = 12                                                    # 后勤入口台阶，28.47 上到 30.25
    for i in range(n):
        P.box(STONE, 77.40-.27*(i+1)+.0005 if i < n-1 else 74.02, 77.40-.27*i-.0005, -118.10, -114.70, 1.8, 2.87+(F2-2.87)*(i+1)/n)
    make(P, 'SG_外立面_东面_后勤平台与坡道', 'SG_外立面', (71, -127, 3), '走向和标高 4.500、4.132、3.558、2.700 按二层平面；后勤入口台阶的位置按平面，级高 0.148 m', '面层为推定', f'{PLAN}；{AIR}')
    P = Build()
    n = guard(P, [(77.35, -118.2), (77.35, -130.45)], along(r1, 1), dz=0, top=1.10)
    n += guard(P, [(74.45, -130.50), (66.15, -130.50)], along(r2, 0), dz=0, top=1.10)
    make(P, 'SG_外立面_东面_后勤栏杆', 'SG_外立面', (76, -124, 5), '位置按航拍', '立杆间距为推定', AIR)


# ---------------------------------------------------------------- 训练馆
def gym(log):
    lo, hi = C.WIN_C
    P = Build()                                               # 西面
    F = Face(P, 'y', XW, -1)
    y0, y1, reach, head = C.GATE_W
    win = [(a, b, lo, hi) for a, b in C.C_W]
    a5, b5 = C.C_W5
    holes = win+[(a5, y1-.12, lo, hi)]
    ua, ub, uc, ud, uo = C.UPPER_W
    holes.append((ua+.35, ub-.35, uc+.35, ud-.35))
    n = clad(F, C.YC, C.YK, C.CB, C.C_WEST, holes)
    for a, b, c, d in win:
        window(F, a, b, c, d, 6, [5.25])
    reveal(F, a5, y1-.12, lo, hi)
    glaze(F, a5+.012, y0, lo+.012, hi-.012, 5, [5.25])
    glaze(F, y0, y1-.132, lo+.012, hi-.012, 8, [5.45], doors=(2, 3, 4, 5), head=5.45)
    make(P, 'SG_外立面_训练馆_西墙与窗', 'SG_外立面', (XW, -158, 9), '窗段按平面，窗顶、横缝和南半段色条由 2026-05 照片量得；西南一段平面是实墙，照片上是窗，按照片', '北半段色条为推定', f'{COURT}；{PLAN}；{NIGHT}')
    P = Build()
    out = XW-reach
    portal(F := Face(P, 'y', XW, -1), y0, y1, DS, head, out, .40, foot=False, back=.008)
    portal(F, ua, ub, uc, ud, uo, .35, back=.008)
    glaze(F, ua+.35, ub-.35, uc+.35, ud-.35, 2, set_=.14)
    E = Face(P, 'y', XE, 1)
    g0, g1, gx, gh = C.GATE_E
    portal(E, g0, g1, 3.0, gh, gx-XE, .40, foot=False, back=.008)
    va, vb, vc, vd, vo = C.UPPER_E
    portal(E, va, vb, vc, vd, vo, .35, back=.008)
    glaze(E, va+.35, vb-.35, vc+.35, vd-.35, 2, set_=.14)
    make(P, 'SG_外立面_训练馆_藕红门套与窗框', 'SG_外立面', (47, -158, 8), '位置和伸出按平面虚线，高度由照片量得', '板缝未做', f'{COURT}；{AIR}；{PLAN}')

    P = Build()                                               # 东面
    F = Face(P, 'y', XE, 1)
    win = [(a, b, lo, hi) for a, b in C.C_E]
    gate = (g0+.41, g1-.41, lo, hi)
    s_end = C.HEEL[1]+.02
    clad(F, s_end, C.YK, C.CB, C.C_EAST, win+[(va+.35, vb-.35, vc+.35, vd-.35), gate])
    for a, b, c, d in win:
        window(F, a, b, c, d, 6, [5.25])
    glaze(F, *gate, 8, [5.45], doors=(4, 5, 6, 7), head=5.45)
    make(P, 'SG_外立面_训练馆_东墙与窗', 'SG_外立面', (XE, -149, 9), '窗、门按平面，高度、横缝和色条由航拍量得', '无', f'{AIR}；{PLAN}')

    P = Build()                                               # 北面
    F = Face(P, 'x', C.YK, 1)
    clad(F, XW+W, XE-W, C.CB, {})
    make(P, 'SG_外立面_训练馆_北墙', 'SG_外立面', (47, C.YK, 9), '位置按平面', '大部分被门厅挡住，色条未做；进场馆的门等室内一起开', f'{PLAN}；{SOUTH}')

    P = Build()                                               # 南端直墙
    F = Face(P, 'x', C.YC, -1)
    win = [(a, b, lo, hi) for a, b in C.C_S]
    clad(F, XW+W, 37.95, C.CB, C.C_SOUTH, win)
    for a, b, c, d in win:
        window(F, a, b, c, d, 6, [5.25])
    make(P, 'SG_外立面_训练馆_南端直墙', 'SG_外立面', (29, C.YC, 9), '窗和墙按平面，色条由南面全景量得', '窗的分格照西面', f'{SOUTH}；{PLAN}')
    P = Build()                                               # 斜墙
    F = Slant(P)
    win = [(a, b, lo, hi) for a, b in C.C_O]
    clad(F, 38.10, C.PIER_O, C.CB, C.C_SLANT, win)
    for a, b, c, d in win:
        window(F, a, b, c, d, 7, [5.25])
    make(P, 'SG_外立面_训练馆_南面斜墙', 'SG_外立面', (52, -177, 9), '三扇窗的边与平面相差不到 0.1 m，色条由南面全景量得', '窗的分格照西面', f'{SOUTH}；{PLAN}')

    P = Build()                                               # 东凹廊
    F = Face(P, 'x', C.YL, -1)
    clad(F, C.PIER_O, XE-W, C.CB, C.C_LOGGIA, [(65.45, 73.35, lo, hi)])
    window(F, 65.45, 73.35, lo, hi, 6, [5.25])
    E = Face(P, 'y', C.PIER_O, 1)
    end = C.oblique(C.PIER_O)+.02
    clad(E, end, C.YL-W, C.CB, {}, [(-169.55, -166.55, lo, hi)])
    window(E, -169.55, -166.55, lo, hi, 2, [5.25])
    make(P, 'SG_外立面_训练馆_东南凹廊', 'SG_外立面', (69, -167, 9), '凹廊的墙和窗按平面，色条由南面全景量得', '无', f'{SOUTH}；{PLAN}')

    P = Build()                                               # 斜梁、西梁和独立柱
    F = Slant(P)
    z0, z1 = C.BEAM_Z, TOP_C
    for a, b in ((21.62, 38.08), (C.PIER_O+.02, 73.98)):
        F.box(BACK, a, b, -.96, -.03, z0+.03, z1-.003)
        F.box(WHITE, a, b, -1.0, -.96, z0, z1)
        F.box(WHITE, a, b, -.96, 0, z0, z0+.03)
        m = cuts(a, b, 1.25)
        for u, v in zip(m, m[1:]):
            F.box(WHITE, u+(.004 if u > a else 0), v-(.004 if v < b else 0), -.03, 0, z0+.03, z1)
    P.box(WHITE, XW, XW+1.0, -189.98, C.YC-.002, z0, z1)
    ring = [C.TIP, (21.56, C.oblique(21.56)), (21.56, -190.0), (XW, -190.0)]
    inner = [(XW+.02, -191.86), (21.54, C.oblique(21.54)+.03), (21.54, -190.02), (XW+.02, -190.02)]
    P.prism(SEAM, inner, -.28, z1-.01)
    zs = [-.3, 2.9, 6.35, 10.15, 14.3, z1]
    for c, d in zip(zs, zs[1:]):
        P.prism(WHITE, ring, c+(.005 if c > 0 else 0), d-(.005 if d < z1 else 0))
    P.box(WHITE, 73.40, XE-W-.01, -166.0, -165.95, lo, hi)
    make(P, 'SG_外立面_训练馆_南端斜梁与独立柱', 'SG_外立面', (47, -180, 12), '斜梁宽约 1 m、独立柱按平面，梁底 14.55 由两张照片量得', '梁背面和顶面的做法为推定', f'{SOUTH}；{COURT}；{PLAN}')


# ---------------------------------------------------------------- 屋面
def roofs(log):
    P = Build()                                               # 大厅
    x0, x1 = XM+W, XE-W
    top, low = 22.70, 21.70
    P.box(PLASTER, XM, XM+W, C.YS+W, -61.2, F3-.6, 20.1)       # 大厅西墙
    P.box(WHITE, XM, XM+W, C.YS+W, C.YB, 20.1, C.HALL-.05)
    P.box(WHITE, XU+W, XE-W, -61.99, C.YF-.05, C.HALL-.15, C.HALL)     # 白框的顶板
    P.box(WHITE, XU+W, XM, C.YB+.252, -61.99, C.HALL-.15, C.HALL)
    P.box(WHITE, XM+W, x1, -61.99, -61.74, 20.1, C.HALL-.15)
    B = C.BEAMS
    for q in B:
        P.box(CONCRETE, x0, x1, q-.60, q+.80, low, top)
    for a, b in zip(B, B[1:]):                                # 锯齿：北侧竖窗，南低北高的屋面板
        f = lambda y, a=a, b=b: 20.45+(y-(b+.95))/((a-.58)-(b+.95))*1.40
        P.slab(MEMB, [(x0, b+.95), (x1, b+.95), (x1, a-.58), (x0, a-.58)], lambda x, y, f=f: f(y)-.18, lambda x, y, f=f: f(y))
        P.box(CONCRETE, x0, x1, b+.52, b+.95, 20.05, 20.46)
    flats = [(-67.05, -61.99), (C.YS+W, B[-1]-.60)]
    for a, b in flats:
        P.box(MEMB, x0, x1, a, b, 20.05, 20.30)
    P.box(CONCRETE, x0, x1, B[0]+.52, -67.05, 20.05, 20.46)
    P.box(CONCRETE, x0, x1, B[-1]-.60, B[-1]-.35, 20.05, low)
    for x in (47.0, 56.0, 65.0):
        P.box(CONCRETE, x-.15, x+.15, B[0]+.80, -61.99, 21.90, 22.65)
        P.box(CONCRETE, x-.15, x+.15, C.YS+W, B[-1]-.60, 21.90, 22.65)
    make(P, 'SG_屋面_大厅_锯齿屋面与梁', 'SG_屋面', (56, -95, 21.5), '八道梁对齐 X 至 Q 轴，梁距 7.2 m 由南面全景量得；北侧竖窗、南坡屋面按航拍、全景和室内照片', '梁高、屋面坡度和竖窗高度为推定', f'{AIR}；{SOUTH}；{BIM}；{G}st01')
    P = Build()
    for q in B:
        F = Face(P, 'x', q+.78, 1)
        glaze(F, x0, x1, 20.46, low, 30, set_=.04, f=.06)
    make(P, 'SG_屋面_大厅_竖向天窗', 'SG_屋面', (56, -95, 21), '朝北，每道梁下一排，按航拍', '分格约 1.2 m 按航拍估读', AIR)

    P = Build()                                               # 西条平屋面、女儿墙压顶
    P.box(MEMB, XU+W, XM, C.YS+W, C.YB-.0, 19.95, 20.15)
    P.box(PLASTER, XU+W, XM, C.YB+.0, C.YN-.31, 19.95, 20.15)
    P.box(WHITE, 19.9, XM, -98.9, -98.5, 20.15, 20.45)        # 分格缝
    for u in (19.4, 21.2):
        P.box(DARK, u, u+.12, -120.8, -68.4, 20.15, 20.62)
    P.box(DARK, 19.52, 21.2, -120.8, -68.4, 20.15, 20.22)
    P.box(LOUVRE, 20.20, 20.40, -120.8, -68.4, 20.22, 20.50)
    cap(P, XE-W-.02, XE+.03, C.YS-.03, C.YF, C.HALL)
    cap(P, XM-.02, XE-W-.02, C.YS-.03, C.YS+W+.03, C.HALL)
    cap(P, XM-.02, XM+W+.02, C.YS+W+.03, C.YB, C.HALL-.05)
    make(P, 'SG_屋面_西条平屋面与压顶', 'SG_屋面', (28, -96, 20.3), '范围、分格缝和沿西边的长槽由南面全景量得', '长槽是天沟还是天窗看不清，做成带边框的浅槽', f'{SOUTH}；{AIR}')

    P = Build()                                               # 训练馆
    x0, x1 = XW+W, XE-W
    e = lambda x: C.oblique(x)+.34
    z0, z1 = 16.45, 16.65
    P.box(MEMB, x0, x1, C.YL+W, C.YK-W, z0, z1)
    P.box(MEMB, x0, C.PIER_O-W, C.YL-4.3, C.YL+W, z0, z1)
    P.prism(MEMB, [(x0, C.YC+W), (37.95, C.YC+W), (C.PIER_O-W, e(C.PIER_O-W)), (C.PIER_O-W, C.YL-4.3), (x0, C.YL-4.3)], z0, z1)
    for a in ((XW-.03, XW+W+.03, C.YC-.03, C.YK+.03), (XE-W-.03, XE+.03, C.HEEL[1], C.YK+.03), (XW+W+.03, XE-W-.03, C.YK-W-.03, C.YK+.03), (XW+W+.03, 37.95, C.YC-.03, C.YC+W+.03),
              (C.PIER_O-W-.03, XE-W-.03, C.YL-.03, C.YL+W+.03), (XW-.03, XW+1.03, -189.98, C.YC-.03)):
        cap(P, *a, TOP_C)
    F = Slant(P)
    F.box(DARK, 38.4, C.PIER_O, -W-.03, .03, TOP_C, TOP_C+.05)
    F.box(DARK, 21.62, 38.0, -1.03, .03, TOP_C, TOP_C+.05)
    F.box(DARK, C.PIER_O+.45, 73.98, -1.03, .03, TOP_C, TOP_C+.05)
    for y, runs in C.SKY:
        for a, b in runs:
            P.box(DARK, a, b, y-.65, y+.65, z1, z1+.42)
            P.box(GLASS, a+.08, b-.08, y-.57, y+.57, z1+.42, z1+.44)
            for u in cuts(a, b, 1.55)[1:-1]:
                P.box(DARK, u-.03, u+.03, y-.57, y+.57, z1+.44, z1+.46)
    make(P, 'SG_屋面_训练馆_屋面与天窗', 'SG_屋面', (47, -158, 17), '范围按平面，八条天窗由全景和卫星影像量得，误差约 0.5 m', '屋面标高 42.25 为推定', f'{SOUTH}；{SAT}；{PLAN}')
    P = Build()                                               # 光伏板
    n = 0
    for y, runs in C.PV:
        for a, b in runs:
            m = cuts(a, b, 1.05)
            f = lambda yy, y=y: z1+.45+(yy-(y-1.75))*.13
            for u, v in zip(m, m[1:]):
                for c, d in ((y-1.75, y-.02), (y+.02, y+1.75)):
                    P.slab(PV, [(u+.012, c), (v-.012, c), (v-.012, d), (u+.012, d)], lambda x, yy, f=f: f(yy), lambda x, yy, f=f: f(yy)+.035)
                    n += 1
            for u in cuts(a+.3, b-.3, 3.0):
                for c in (y-1.4, y+1.4):
                    P.box(STEEL, u-.025, u+.025, c-.025, c+.025, z1, f(c)+.004)
            for c in (y-1.4, y+1.4):
                P.box(STEEL, a+.05, b-.05, c-.03, c+.03, f(c)-.07, f(c)-.006)
    make(P, 'SG_屋面_训练馆_光伏板', 'SG_屋面', (47, -153, 17.3), '十组的位置和长度由全景和卫星影像量得，误差约 0.5 m', '板的块数、倾角约 7.4° 和支架为推定', f'{SOUTH}；{SAT}；{DRONE}')
    log['光伏板'] = n
    P = Build()                                               # 空调外机
    for x, y, z, along_y in [(*q, 20.15, True) for q in C.UNITS]+[(*q, 20.30, False) for q in C.UNITS_N]:
        a, b = (.40, .62) if along_y else (.62, .40)
        P.box(CONCRETE, x-a, x+a, y-b, y+b, z, z+.12)
        P.box(UNIT, x-a, x+a, y-b+.004, y+b-.004, z+.12, z+1.70)
        P.box(DARK, x-a-.006, x+a+.006, y-b+.10, y+b-.10, z+.30, z+1.30)
        P.prism(DARK, [(x+.33*cos(.5236*i), y+.33*cos(.5236*(i-3))) for i in range(12)], z+1.70, z+1.78)
    make(P, 'SG_屋面_空调外机', 'SG_屋面', (34, -96, 21), '两排的位置由南面全景量得，北侧几台由航拍估读', '台数、尺寸为推定，管线未做', f'{SOUTH}；{AIR}')
    log['外机'] = len(C.UNITS)+len(C.UNITS_N)


# ---------------------------------------------------------------- 楼板和柱
def frame(log):
    P = Build()
    a, b, n, s = XW+W, XE-W, C.YN-W, C.YS2+W
    P.box(CONCRETE, a, b, s, n, -.15, F1+.015)
    P.box(CONCRETE, X['7']+W, b, C.YS+W, s, -.15, F1+.015)
    for q in rects([(a, b, s, -67.62), (a, 46.7, -67.62, n), (X['7']+W, b, C.YS+W, s)], [(64.02, b, -67.62, -60)]):
        P.box(CONCRETE, *q, F2-.55, F2-.02)
    P.box(CONCRETE, 64.32, b, -67.62, -64.3, F2-.55, F2-.02)
    up = rects([(XU+W, b, C.YS+W, C.YB-.05), (19.9, b, C.YB-.05, C.Y3-.21)], [(64.1, b, -64.0, -60), (19.0, 19.9, C.YR, C.YB)])
    for q in up:
        P.box(CONCRETE, *q, F3-.55, F3-.02)
    P.box(CONCRETE, XU+W, XM, C.YS+W, C.YR-W, F4-.60, F4-.02)
    P.box(CONCRETE, 19.9, XM, C.YR-W, C.YN-.31, F4-.60, F4-.02)
    make(P, 'SG_结构_食堂_楼板', 'SG_结构', (47, -94, 6), '二层 4.500 有图；一层 ±0.000 = 25.75', '三层 9.00、四层 13.20（相对 ±0.000）由外窗高度推定；洞口、楼梯未做，等室内', PLAN)
    P = Build()
    n = 0

    def col(x, y, u, v, z0, z1):
        nonlocal n
        P.box(PLASTER, x-u, x+u, y-v, y+v, z0, z1)
        n += 1
    big = {'1', '3', '8'}
    for i in '123467':
        for j in 'XWVUTSRQP':
            if j == 'P' and i in '4':
                continue
            u, v = (.50, .42) if i in big and j not in 'XP' else (.30, .30)
            x = X[i]+(.22 if i == '1' else 0)
            y = Y[j] if j != 'P' else Y['N']
            for z0, z1 in ((F1, F2-.55), (F2-.02, F3-.55)):
                if not (j == 'X' and i == '7' and z0 > 1):
                    col(x, y, u, v, z0, z1)
    for j in 'WVUTSR':
        for z0, z1 in ((F1, F2-.55), (F2-.02, F3-.55), (F3-.02, 21.72)):
            col(73.55, Y[j], .50, .42, z0, z1)
    for i in '12':                                            # 西条的三、四层
        for j in 'WVUTSRQ':
            for z0, z1 in ((F3-.02, F4-.60), (F4-.02, 19.95)):
                col(X[i]-(1.3 if i == '1' else 0), Y[j], .30, .30, z0, z1)
    for x in (X['6'], X['7']):                                # 门廊前的两根
        P.box(PALE, x-.45, x+.45, -61.4, -60.5, 3.97, 7.90)
        n += 1
    make(P, 'SG_结构_食堂_柱', 'SG_结构', (47, -94, 6), '一、二层柱位按二层平面', '三、四层只留西条和东边一排，为推定；一层照二层', PLAN)
    log['食堂柱'] = n
    P = Build()
    P.box(CONCRETE, XW+W, XE-W, C.YL+W+.01, C.YK-W, FC-.5, FC)
    P.prism(CONCRETE, [(XW+W, C.YC+W), (37.95, C.YC+W), (C.PIER_O-W, C.oblique(C.PIER_O-W)+.36), (C.PIER_O-W, C.YL+W+.01), (XW+W, C.YL+W+.01)], FC-.5, FC)
    P.box(CONCRETE, 29.55+W, X['7']-W, C.YK+.01, C.YS2-.01, FC-.5, FC-.02)
    make(P, 'SG_结构_训练馆_楼板', 'SG_结构', (47, -155, 3), '3.000 = 28.75 有图，高 15 mm 以免与场地重面', '木地板和场地线等室内一起做', PLAN)
    P = Build()
    for x, y in C.COL_C:
        P.box(PLASTER, x-.45, x+.45, y-.40, y+.40, FC, 16.45)
    make(P, 'SG_结构_训练馆_柱', 'SG_结构', (47, -155, 9), '柱位按二层平面', '断面 0.9 × 0.8 m 按平面估读', PLAN)


# ---------------------------------------------------------------- 西侧走道
def walkway(log):
    D = C.DX
    y0, y1, k = C.D_STEP
    tread = (y0-y1)/(k-1)
    line = chain([(y1-tread, DS), (y0, DN)])
    P, Q = Build(), Build()
    S.wall(P, 'y', D['out'], 1, C.D_S, C.D_N, line)
    S.wall(P, 'x', C.D_S, 1, D['out']+S.WALL, D['inn'], flat(DS))
    P.box(WHITE, D['out']+S.WALL, D['inn'], C.D_N-.22, C.D_N, DN-.62, DN+S.PANEL)
    K = S.KERB
    sweep(Q, STONE, 'y', D['inn']-K, D['inn'], C.D_S+S.WALL, C.D_N-.22, shifted(line, -.18), shifted(line, S.CURB))
    sweep(Q, SOIL, 'y', D['out']+S.WALL, D['inn']-K, C.D_S+S.WALL, C.D_N-.22, shifted(line, -.18), shifted(line, S.EARTH))
    make(P, 'SG_走道_白色挡板', 'SG_走道', (D['out'], -121, 4), '轮廓和标高 4.450、2.950 按二层平面；挡板高出走道约 0.85 m、下垂 1.0 m 由照片量得，与 STREAM 平台一致', '板缝约 1.2 m，按照片', f'{PLAN}；{NW}；{COURT}')
    make(Q, 'SG_走道_花槽内沿与土面', 'SG_走道', (D['inn'], -121, 4), '位置按二层平面', '垂挂植物按用户规则未建；平面在花槽内侧另有带地漏的排水带，未做', f'{PLAN}；{COURT}')

    P = Build()                                               # 楼板、铺地、台阶
    a, b = D['out']+S.WALL, D['wall']
    ye = y0-tread*(k-1)
    P.box(PLASTER, a, b, y0, -60.645, DN-.54, DN-.03)
    P.box(PLASTER, a, b, C.D_S+S.WALL, ye, DS-.54, DS-.03)
    P.box(PLASTER, b, 29.55, C.YK+.01, C.YS2-.01, DS-.54, DS-.03)
    sweep(P, PLASTER, 'y', a, b, ye, y0, shifted(line, -.72), shifted(line, -.17))
    n = P.tiles(GRANITE, [(D['inn'], y0), (b, y0), (b, -60.65), (D['inn'], -60.65)], (b, -60.65), (0, 1), 1.2, .6, DN-.03, DN, .004)
    n += P.tiles(GRANITE, [(D['inn'], C.D_S), (b, C.D_S), (b, ye), (D['inn'], ye)], (b, ye), (0, 1), 1.2, .6, DS-.03, DS, .004)
    n += P.tiles(GRANITE, [(b, C.YK+.02), (29.54, C.YK+.02), (29.54, C.YS2-.02), (b, C.YS2-.02)], (b, C.YS2-.02), (0, 1), 1.2, .6, DS-.03, DS, .004)
    m = cuts(D['inn'], b, 1.05)
    for i in range(k-1):
        z = DN-.15*(i+1)
        for u, v in zip(m, m[1:]):
            P.box(STONE, u+(.0015 if u > D['inn'] else 0), v-(.0015 if v < b else 0), y0-tread*(i+1)+.0005, y0-tread*i-.0005, z-.17, z)
    for i in range(4):                                        # 广场 29.60 上到走道
        top = 4.0+.15*(i+1)
        P.box(STONE, D['inn'], b, -60.64, C.D_N-.27*i, 3.98 if i == 0 else top-.15, top)
    make(P, 'SG_走道_楼板铺地与台阶', 'SG_走道', (18, -121, 4), '标高、十级台阶和北端四级按二层平面；门厅前的平台 2.950 有图', '铺地尺寸沿用全校食堂前走道', f'{PLAN}；{COURT}')
    log['走道铺地'] = n

    P = Build()
    c = D['inn']-K/2
    g = along(line, 1)
    n = guard(P, [(c, C.D_N-.10), (c, C.D_S+.10)], g)
    n += guard(P, [(C.RAMP[1]+.06, C.D_S+.08), (b-.06, C.D_S+.08)], along(flat(DS), 0), dz=0, top=1.20)
    make(P, 'SG_走道_不锈钢栏杆', 'SG_走道', (c, -121, 5), '走向按照片', '立杆间距沿用 STREAM 平台', f'{NW}；{COURT}；{DRONE}')
    log['走道立杆'] = n

    # 柱廊、坐凳、一层面层
    P = Build()
    x0, x1, h = C.PIER
    rows = [(q, DN-1.0) for q in C.PIERS[:-1]]+[(C.PIERS[-1], 2.34)]+[(q, DS-1.0) for q in C.PIERS_S]
    for q, top in rows:
        P.box(SEAM, x0+.012, x1-.012, q-h+.012, q+h-.012, -.19, top-.012)
        zs = [-.2, 1.02, top] if top < 2.5 else [-.2, .62, 1.85, top]
        for u, v in zip(zs, zs[1:]):
            P.box(WHITE, x0, x1, q-h, q+h, u+(.004 if u > 0 else 0), v-(.004 if v < top else 0))
    P.box(PLASTER, x0+.21, x1-.1, y0, -73.6, DN-1.0, DN-.53)       # 柱上的梁
    P.box(PLASTER, x0+.21, x1-.1, C.D_S+.3, ye-.1, DS-1.0, DS-.53)
    make(P, 'SG_走道_柱廊', 'SG_走道', (15.9, -125, 1.6), '北端两根由西北角照片、南段四根由 2026-05 照片量得，其余按 7.2 m 和 8 m 柱距推算', '中段柱位误差约 0.4 m', f'{NW}；{COURT}')
    log['柱廊'] = len(rows)
    P = Build()
    runs = C.BENCH+[(-140.9, -134.3), (-148.9, -142.6), (-156.7, -150.6), (-164.5, -161.5), (-172.3, -166.2), (-180.6, -174.0)]
    for u, v in runs:
        P.box(PLASTER, x0+.05, x1-.08, u+.24, v-.24, -.04, .36)
        P.box(WOOD, x0+.02, x1-.05, u+.24, v-.24, .36, .43)
    P.box(STONE, x0+.03, XW+.02, C.YS2-.1, -73.2, -.05, .025)
    P.box(STONE, x0+.03, 18.95, -141.1, C.YS2-.1, -.05, .025)
    make(P, 'SG_走道_坐凳与柱廊地面', 'SG_走道', (16, -110, .2), '柱间的石座木面坐凳按照片，进门的一跨断开', '北段坐凳的长度按柱距推定', f'{COURT}；{NIGHT}；{NW}')

    # 训练馆下面的深红百叶、卷帘和门
    P = Build()
    F = Face(P, 'y', 16.60, -1)
    lo, hi = .40, DS-1.0
    F.box(PLASTER, C.D_S+.25, -142.30, -.22, -.06, -.1, hi+.45)
    F.box(DARK, C.D_S+.25, -142.30, -.06, -.04, .03, hi)
    for a, b_ in C.RED_S:
        for u, v in zip(cuts(a, b_, 1.6), cuts(a, b_, 1.6)[1:]):
            F.box(RED, u+.01, u+.06, -.04, .02, lo, hi)
            F.box(RED, v-.06, v-.01, -.04, .02, lo, hi)
            for i in range(17):
                F.box(RED, u+.06, v-.06, -.04, 0, lo+.01+.10*i, lo+.085+.10*i)
    a, b_ = C.SHUTTER
    for i in range(20):
        F.box(PALE, a, b_, -.04, -.02, .03+.1025*i, .125+.1025*i)
    F.box(PALE, *C.WHITE_DOOR, -.04, -.01, .03, 2.05)
    glaze(F, *C.GLASS_DOOR, .03, hi, 1, set_=-.02, f=.05)
    P.box(PLASTER, 16.66, 19.08, -142.52, -142.302, -.1, hi+.45)
    P.box(PALE, 18.90, 19.08, -142.30, C.YS2-.12, -.1, hi+.45)     # 门厅下敞开处的后墙，进深由储物柜在照片里的大小估出
    P.box(PALE, C.RAMP[1]+.10, XW-.02, C.D_S+.005, C.D_S+.20, -.1, hi+.45)     # 走道南端封口
    P.box(BRICK, 16.40, 19.08, C.YS2-.12, C.YS2-.002, -.1, hi+.45)
    B = Face(P, 'y', 18.90, -1)
    B.box(DARK, -128.10, -127.05, 0, .03, .03, 2.08)
    B.box(BEIGE, -128.04, -127.11, .03, .05, .03, 2.02)
    P.box(RED, 15.95, 16.0, C.D_S+.23, C.PIERS_S[-1]-.56, .03, DS-1.0)       # 南端的深红门
    make(P, 'SG_走道_训练馆下深红百叶与门', 'SG_走道', (16.6, -160, 1.2), '百叶、白色卷帘、白门和玻璃门的位置由 2026-05 照片量得', '后面的房间不清楚；敞开处的进深由储物柜位置估读', f'{COURT}；{NIGHT}')

    # 南端楼梯
    P = Build()
    x0, x1, s, n, t = C.RAMP
    rise = DS/n
    half = 16                                                 # 休息平台靠下，按 2026-05 照片
    steps, y = [], s
    for i in range(1, n):
        run = t if i != half else 1.2
        steps.append((y-run, y, DS-rise*i))
        y -= run
    marks = [(s, DS), (s-t*(half-1), DS-rise*(half-1)-rise*0), (s-t*(half-1)-1.2, DS-rise*half), (y, rise*.5)]
    nose = chain(marks)
    for a, b_, z in steps:
        P.box(STONE, x0, x1, a+.0005, b_-.0005, z-.22, z)
    sweep(P, BACK, 'y', x0, x1, y, s-.01, -.3, shifted(nose, -.42, -.29))
    for u, v in ((x0-.08, x0-.002), (x1+.002, x1+.08)):
        sweep(P, RED, 'y', u, v, y-.05, s-.01, -.3, shifted(nose, 1.05), 1.5, .008)
    make(P, 'SG_走道_南端楼梯', 'SG_走道', (17.1, -187, 1.6), '2022 年照片里没有，2024-12 航拍和 2026-05 照片有；位置由航拍反算，误差约 0.5 m', '实物略向西弯，做成直的；级数按 0.148 m 推算', f'{DRONE}；{COURT}')
    log['南端楼梯'] = dict(级数=n, 末端y=round(y, 2))

    # 西北台阶：25.60 上到 29.60，三跑 10、9、8 级，平面标高 3.850、2.369、1.035、-0.150
    P, Q = Build(), Build()
    a, b_ = C.STAIR_NW['x']
    u0, u1 = C.STAIR_NW['inner']
    y0, y1 = C.STAIR_NW['y']
    r, t = 4/27, .296
    y, z = -61.17, 4.0
    marks = [(y, z)]
    P.box(STONE, u0, u1, y, y1, 3.6, z)
    m = cuts(u0, u1, .98)
    for k, (n, land) in enumerate(((10, 2.40), (9, 2.40), (8, 0))):
        for i in range(n):
            z -= r
            last = i == n-1
            run = t if not last else land
            if run:
                for u, v in zip(m, m[1:]):
                    P.box(STONE, u+(.0015 if u > u0 else 0), v-(.0015 if v < u1 else 0), y-run+.0005, y-.0005, max(z-.20, -.035), z)
            if last and run:
                marks += [(y-t, z), (y-run, z)]
            y -= run
        if k == 2:
            marks.append((y-t, 0.))
    assert abs(z) < 1e-6 and abs(y+t*0-C.STAIR_NW['y'][0]) < .35, (y, z)
    log['西北台阶'] = dict(级数=27, 末端y=round(y, 2))
    st = chain(marks)
    sweep(P, BACK, 'y', u0, u1, y+.02, -61.17, shifted(st, -.62, -.05), shifted(st, -.30, -.04))
    from admin_0_1_0 import handrail
    tops = lambda q: st(q)-.07
    for q0, q1 in ((-61.25, -63.75), (-66.30, -68.50), (-71.12, -72.95)):
        handrail(P, 'y', 13.92, q0, q1, st, tops)
    make(P, 'SG_走道_西北台阶', 'SG_走道', (13.9, -67, 2), '宽度、三跑级数和各平台标高按二层平面，照片里的折点相差不到 0.2 m', '中间扶手按平面上的双线，样式沿用 STREAM', f'{PLAN}；{NW}')
    P = Build()
    S.wall(P, 'y', a, 1, y0, y1, st, low=-.05)
    P.box(WHITE, a+S.WALL, b_, y0, y0+.12, -.05, st(y0)+S.PANEL)
    sweep(Q, STONE, 'y', b_-K, b_, y0+.12, y1, shifted(st, -.30, -.05), shifted(st, S.CURB))
    sweep(Q, SOIL, 'y', a+S.WALL, b_-K, y0+.12, y1, shifted(st, -.30, -.05), shifted(st, S.EARTH))
    make(P, 'SG_走道_西北台阶_白色挡板', 'SG_走道', (a, -67, 2), '位置按二层平面', '板缝按照片的节奏', f'{PLAN}；{NW}')
    make(Q, 'SG_走道_西北台阶_花槽', 'SG_走道', (b_, -67, 2), '位置按二层平面', '植物未建', f'{PLAN}；{NW}')
    P = Build()
    guard(P, [(b_-K/2, y1-.05), (b_-K/2, y0+.2)], along(st, 1))
    make(P, 'SG_走道_西北台阶_栏杆', 'SG_走道', (b_, -67, 3), '位置按照片', '立杆间距沿用 STREAM 平台', NW)


# ---------------------------------------------------------------- 附件
def extras(log):
    P = Build()                                               # 储物柜
    x = 18.42
    n = 0
    a, b = -133.10, -128.30
    P.box(PALE, x+.02, 18.895, a, b, .026, 1.95)
    m = cuts(a, b, .62)
    for u, v in zip(m, m[1:]):
        for z in (.10, 1.03):
            P.box(UNIT, x, x+.02, u+.006, v-.006, z, z+.90)
            P.box(DARK, x-.004, x, v-.09, v-.06, z+.42, z+.54)
            n += 1
    make(P, 'SG_附件_储物柜', 'SG_附件', (x, -129.5, 1), '两层柜门、靠后墙，按 2026-05 照片', '柜宽 0.62 m、列数为推定', COURT)
    log['柜门'] = n
    P = Build()                                               # 室外消火栓和护栏
    for y in (-128.2, -129.6):
        x = 15.2
        ring = lambda r, k=12: [(x+r*cos(6.2832*i/k), y+r*cos(6.2832*i/k-1.5708)) for i in range(k)]
        for r, z0, z1 in ((.16, 0, .05), (.105, .05, .62), (.145, .52, .57), (.12, .62, .70), (.05, .70, .77)):
            P.prism(HYDRANT, ring(r), z0+.0007*r, z1)
        P.box(HYDRANT, x-.19, x+.19, y-.05, y+.05, .38, .48)
        for u, v in ((-.36, -.36), (.36, -.36), (.36, .36), (-.36, .36)):
            P.tube(STEEL, [(x+u, y+v, 0), (x+u, y+v, .98)], .019, 8)
        for z in (.55, .98):
            for (u, v), (p, q) in (((-.36, -.36), (.36, -.36)), ((.36, -.36), (.36, .36)), ((.36, .36), (-.36, .36))):
                P.tube(STEEL, [(x+u, y+v, z), (x+p, y+q, z)], .016, 8)
    make(P, 'SG_附件_消火栓与护栏', 'SG_附件', (15.2, -129.6, .5), '样式按 2026-05 照片，照片里数得出两个', '位置误差约 0.5 m', f'{COURT}；{NIGHT}')
    P = Build()                                               # 柱上的空白展板
    for q in (C.PIERS[4], C.PIERS[5]):
        for u in (-.24, .24):
            for z in (1.35, 1.78):
                P.box(BEIGE, C.PIER[0]-.02, C.PIER[0]-.002, q+u-.21, q+u+.21, z, z+.38)
    make(P, 'SG_附件_柱上展板', 'SG_附件', (15.4, C.PIERS[4], 1.7), '位置按照片', '内容不做，只有空白板', NIGHT)
    P = Build()                                               # 馆牌
    F = Face(P, 'y', XW, -1)
    y = -165.0
    F.box(SIGN, y-.38, y+.38, .012, .05, 5.45, 6.10)
    F.box(UNIT, y-.38, y+.38, .012, .05, 6.105, 6.33)
    o = make(P, 'SG_附件_馆牌', 'SG_附件', (XW, y, 5.9), '位置、颜色按 2026-05 照片', '上面一行小字看不清，未做', COURT)
    font = next((f for f in ('C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/simhei.ttf') if Path(f).exists()), None)
    assert font, '缺中文字体'
    t = bpy.data.curves.new('馆名', 'FONT')
    t.body, t.font, t.size, t.align_x, t.align_y, t.resolution_u = '综合馆', bpy.data.fonts.load(font), .25, 'CENTER', 'CENTER', 3
    q = bpy.data.objects.new('馆名', t)
    COLL['SG_附件'].objects.link(q)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(q)
    B = Build()                                               # 平面的字转成米制网格，贴在牌面前 1 mm
    B.names.append(UNIT)
    vs = [B.bm.verts.new((XW-.051, y-v.co.x, 5.77+v.co.y)) for v in me.vertices]
    for f in me.polygons:
        try:
            B.bm.faces.new([vs[i] for i in f.vertices])
        except ValueError:
            pass
    m = bpy.data.meshes.new('ME_附件_馆名')
    B.bm.normal_update()
    if sum(f.normal.x for f in B.bm.faces) > 0:
        for f in B.bm.faces:
            f.normal_flip()
    B.bm.to_mesh(m)
    B.bm.free()
    m.materials.append(bpy.data.materials[UNIT])
    s = bpy.data.objects.new('SG_附件_馆名', m)
    from stream_v6 import TURN
    from mathutils import Matrix
    s.matrix_world = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
    COLL['SG_附件'].objects.link(s)
    s['依据'], s['可信度'], s['未核实'], s['版本'] = COURT, '文字按照片', '字体为推定；单面平片', TAG
    bpy.data.meshes.remove(me)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials()
    root = bpy.data.collections.new('食堂体育馆')
    bpy.context.scene.collection.children.link(root)
    for n in ('SG_外立面', 'SG_屋面', 'SG_结构', 'SG_走道', 'SG_附件'):
        c = COLL[n] = bpy.data.collections.new(n)
        root.children.link(c)
    log = {}
    for f in (north, west, east, south, gym, roofs, frame, walkway, extras):
        f(log)
        print('…', f.__name__, flush=True)
    s = bpy.context.scene
    s.name = f'食堂体育馆 {VERSION}'
    s.unit_settings.system = 'METRIC'
    s['版本'], s['标高'] = f'{VERSION} | 外观、屋面、西侧走道', 'Z=0 对应绝对标高 25.60 m；一层 25.75，二层 30.25，训练馆 28.75，三层 34.75 和四层 38.95 为推定'
    s['未建'] = '餐厅、厨房和场馆室内，内楼梯，植物，管线'
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    print('LOG', log, flush=True)
    print('COUNT', len(obs), '对象', sum(len(m.polygons) for m in bpy.data.meshes), '面', flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
