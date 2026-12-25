"""行政楼单体 0.2.0：一层隔墙、门、吊顶、灯和踢脚线，两部楼梯改成平面的方向并补栏杆。从 Admin_0_1_2.blend 增量构建。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_2_0.py [-- 输出.blend]

坐标同 0.1.0：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。
隔墙的坐标由一层平面的墙线逐条量得，换算与 0.1.0 相同；同一张图上柱子的边线与模型相差不超过 0.05 m。
用户 2026-12-25 定：白墙、黑色踢脚线高 10 cm；平面没画的设备、会议室椅子、厕所设施都先不做。
"""
from math import pi, radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
from admin_0_1_0 import AX, AY, CONCRETE, DOOR_E, DOOR_N, DOOR_S, FL1, FL2, FL3, FL4, FLOOR, LIFT, PLAN, PLASTER, RF, SECTION, SOFFIT, STAIR_A, STAIR_B, STEEL, STREAM, VOID, WIN_N, WIN_S, Build, Face, cuts, glass_guard

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'models/blender/Admin_0_1_2.blend'
OUT = ROOT/'models/blender/Admin_0_2_0.blend'
VERSION, TAG, REVIEW = '0.2.0', '行政楼 0.2.0', '行政楼 0.2.0 复核'
COL = 'XZ_一层室内'
SHAFTS, STAIRS = 'XZ_室内_梯井电梯井与通高栏板', 'XZ_室内_楼梯'
REPLACED = [SHAFTS, STAIRS]

# ---------------------------------------------------------------- 材质和依据
SKIRT = 'XZ_涂料_踢脚黑色'
FRAME, LEAF1, LEAF2, SEAL = 'ST_涂料_棕灰门套', 'ST_涂料_灰褐哑光平板', 'ST_涂料_深褐哑光平板', 'ST_专项_密封条'
WHITE_AL, WHITE_FLAT, LED, JOINT = 'ST_涂料_白色喷涂铝', 'ST_涂料_白色平整饰面', 'ST_专项_线灯扩散面', 'ST_专项_灰色填缝'
LIFT_STEEL, LIFT_DARK = 'ST_金属_厅门拉丝板', 'ST_涂料_深灰铝型材'
NEED = [FRAME, LEAF1, LEAF2, SEAL, WHITE_AL, WHITE_FLAT, LED, JOINT, LIFT_STEEL, LIFT_DARK, STEEL]
USER = '用户 2026-12-25 指定'
LIKE = '样式沿用 STREAM 学习中心 V6.9.3'
GUESS = '室内没有照片，按 STREAM 的做法推定，可信度低'

# ---------------------------------------------------------------- 高度
TOP, TOP_E = FL2-.30, SOFFIT                                  # 隔墙顶：二层板底；平台下
SPLIT = -30.35                                                # 以东是平台板底
CEIL = FL1+3.90
SKIRT_H, SKIRT_D, LINE_D = .10, .012, .012
HEAD, HEAD_S = 2.40, 2.10                                     # 门洞高：房间门同 STREAM；管井和储藏小门

# ---------------------------------------------------------------- 外墙内皮
IN = (-74.75, -22.80, -43.68, -18.22)
EXT = [(-76, IN[0], -45, -17), (IN[1], -21, -45, -17), (-76, -21, -45, IN[2]), (-76, -21, IN[3], -17),
       (-76, -73.60, -37.35, -35.35), (-76, -73.60, -26.55, -24.60)]                          # 后两个是西面凹槽
WEST_DOOR = (-34.85, -33.35)

# ---------------------------------------------------------------- 柱（现有的不动，一层补一根）
_x = lambda x, y: (x-.02, x+.30, y-.30, y+.30) if x < -73 and y in (AY[2], AY[4]) else (x-.30, x+.30, y-.30, y+.30)
COLS = [_x(x, y) for x in AX[:-1] for y in (AY[0], AY[2] if x < -39 else AY[3], AY[4] if x < -39 else None, AY[6]) if y is not None]
COLS += [(AX[6]-.30, AX[6]+.23, y-.30, y+.30) for y in (AY[0], AY[1], AY[3], AY[5], AY[6])]
EXTRA = (AX[4]-.30, AX[4]+.30, AY[3]-.30, AY[3]+.30)

# ---------------------------------------------------------------- 隔墙 (x0, x1, y0, y1)
WALLS = [
    # 卫生间
    (-71.11, -70.94, -22.41, -18.22), (-74.75, -70.51, -22.41, -22.31), (-70.64, -70.51, -24.27, -22.41), (-70.64, -69.26, -24.27, -24.15),
    (-70.64, -70.28, -24.57, -24.27), (-69.26, -69.15, -24.57, -23.73), (-69.15, -68.11, -23.84, -23.73), (-69.15, -68.11, -24.57, -24.385),
    (-68.11, -67.90, -24.57, -18.22), (-69.62, -69.50, -18.84, -18.22), (-69.50, -68.11, -18.84, -18.72), (-69.52, -68.11, -22.54, -22.41),
    (-72.91, -71.11, -20.38, -20.26), (-72.91, -72.81, -21.23, -20.38),
    (-72.54, -72.41, -24.57, -22.41), (-73.60, -72.54, -24.57, -24.385), (-74.75, -73.60, -24.60, -24.385),
    # 西北楼梯
    (-65.10, -64.98, -24.57, -18.67), (-67.90, -65.10, -24.57, -24.385),
    # 西侧大房间
    (-73.60, -64.88, -26.60, -26.41), (-65.10, -64.88, -33.37, -26.60), (-65.49, -64.88, -33.37, -33.15), (-65.49, -65.30, -35.38, -33.37), (-65.10, -64.88, -43.68, -34.87),
    # 北侧大房间
    (-62.51, -62.29, -24.66, -18.22), (-62.51, -61.69, -24.66, -24.44), (-61.90, -61.69, -26.41, -24.66), (-62.51, -48.11, -26.60, -26.41),
    (-48.34, -48.12, -24.66, -18.22), (-48.94, -48.12, -24.66, -24.44), (-48.94, -48.72, -26.41, -24.66),
    # 中间房间和核心筒
    (-62.51, -62.29, -35.41, -26.60), (-62.51, -58.785, -35.41, -35.22), (-58.99, -58.785, -35.22, -34.58), (-58.99, -56.93, -34.79, -34.58), (-56.93, -56.716, -35.40, -26.60),
    (-56.716, -48.11, -29.10, -28.91), (-53.94, -53.71, -28.91, -26.60), (-53.34, -53.10, -32.22, -26.60), (-50.91, -50.72, -28.91, -26.60), (-48.33, -48.11, -28.91, -26.60),
    (-56.716, -53.34, -30.755, -30.575), (-56.716, -48.11, -32.40, -32.22), (-49.717, -49.538, -35.23, -32.40), (-49.538, -48.33, -33.32, -33.09), (-48.33, -48.11, -35.40, -32.40),
    (-56.716, -50.72, -35.40, -35.10), (-50.85, -49.717, -35.10, -34.98), (-49.717, -48.11, -35.40, -35.23),
    # 南侧两间
    (-64.88, -48.12, -37.41, -37.22), (-56.73, -56.51, -43.68, -37.41), (-48.34, -48.12, -43.68, -37.22),
    # 东北、东侧
    (-48.12, -43.93, -24.63, -24.44), (-44.12, -43.93, -26.60, -18.22), (-46.13, -43.93, -26.60, -26.39), (-46.13, -45.91, -28.91, -24.63), (-43.93, -39.93, -19.45, -19.20),
    (-39.93, -39.70, -43.68, -18.22), (-46.13, -45.54, -28.91, -28.71), (-45.73, -45.54, -33.07, -28.91), (-46.13, -45.54, -33.07, -32.85), (-45.54, -39.93, -30.99, -30.80),
    (-46.13, -45.91, -37.365, -32.85), (-46.13, -39.93, -37.365, -37.17), (-45.73, -45.54, -38.88, -37.365), (-46.13, -45.54, -38.88, -38.66), (-46.13, -45.91, -43.68, -38.66),
    # 会议室之间
    (-39.70, -22.80, -30.99, -30.80)]

# 门：编号, 墙走向, 洞口两边, 墙厚两面, 洞高, 扇数, 铰链在哪边（-1 小坐标，1 大坐标）, 开向（±1）
DOORS = [
    ('M01', 'x', (-72.20, -71.245), (-22.41, -22.31), HEAD, 1, 1, 1), ('M02', 'y', (-24.15, -23.19), (-70.64, -70.51), HEAD, 1, -1, 1),
    ('M03', 'x', (-68.945, -68.265), (-24.57, -24.385), HEAD_S, 1, -1, -1), ('M04', 'y', (-24.21, -23.19), (-72.54, -72.41), HEAD, 1, -1, 1),
    ('M05', 'y', (-19.70, -18.67), (-65.10, -64.98), HEAD, 1, -1, -1), ('M06', 'y', (-34.56, -33.60), (-65.49, -65.30), HEAD, 1, -1, 1),
    ('M07', 'y', (-26.18, -24.72), (-61.90, -61.69), HEAD, 2, 0, -1), ('M08', 'x', (-55.10, -54.12), (-26.60, -26.41), HEAD_S, 1, 1, 1),
    ('M09', 'y', (-26.18, -24.72), (-48.94, -48.72), HEAD, 2, 0, 1), ('M10', 'x', (-58.576, -57.10), (-34.79, -34.58), HEAD, 2, 0, -1),
    ('M11', 'y', (-30.22, -29.42), (-53.34, -53.10), HEAD_S, 1, -1, 1), ('M12', 'y', (-31.885, -31.087), (-53.34, -53.10), HEAD_S, 1, -1, 1),
    ('M13', 'x', (-51.41, -49.944), (-32.40, -32.22), HEAD, 2, 0, 1), ('M14', 'x', (-49.347, -48.525), (-32.40, -32.22), HEAD_S, 1, 1, 1),
    ('M15', 'x', (-64.67, -63.585), (-37.41, -37.22), HEAD, 1, -1, -1), ('M16', 'x', (-57.98, -56.91), (-37.41, -37.22), HEAD, 1, 1, -1),
    ('M17', 'x', (-56.31, -55.24), (-37.41, -37.22), HEAD, 1, -1, -1), ('M18', 'x', (-49.61, -48.53), (-37.41, -37.22), HEAD, 1, 1, -1),
    ('M19', 'x', (-48.12, -47.05), (-24.63, -24.44), HEAD, 1, -1, 1), ('M20', 'y', (-25.81, -24.81), (-46.13, -45.91), HEAD_S, 1, 1, -1),
    ('M21', 'y', (-30.59, -29.085), (-45.73, -45.54), HEAD, 2, 0, -1), ('M22', 'y', (-32.675, -31.215), (-45.73, -45.54), HEAD, 2, 0, -1),
    ('M23', 'y', (-38.585, -37.57), (-45.73, -45.54), HEAD, 1, 1, -1)]
LIFTS = [('E01', (-52.66, -51.385)), ('E02', (-50.265, -48.99))]
LIFT_WALL, LIFT_HEAD = (-29.10, -28.91), 2.36

# ---------------------------------------------------------------- 房间：名称（只按位置）, 房内一点, 吊顶
ROOMS = [('男卫', (-74, -21.5), '分格'), ('女卫', (-70, -20.5), '分格'), ('无障碍卫生间', (-73.2, -23.5), '分格'),
         ('西侧房间', (-70, -30), '格栅'), ('北侧房间', (-55, -22), '格栅'), ('中间房间', (-60, -30), '格栅'), ('南侧房间西', (-60, -40), '格栅'), ('南侧房间东', (-52, -40), '格栅'),
         ('东北房间', (-46, -22), '格栅'), ('东侧房间北', (-42, -25), '格栅'), ('东侧房间南', (-42, -34), '格栅'), ('东南房间', (-42, -41), '格栅'),
         ('会议室北', (-32, -22), '格栅'), ('会议室南', (-32, -40), '格栅'),
         ('核心筒小间1', (-55, -28), '平顶'), ('核心筒小间2', (-55, -30), '平顶'), ('核心筒小间3', (-55, -31.5), '平顶'), ('东北小间', (-45, -25.5), '平顶'),
         ('走廊', (-60, -36.3), '走廊'), ('西北楼梯', (-66.5, -18.8), None), ('中部楼梯', (-50.5, -33.5), None)]
DOWNLIGHTS = [(x, -25.45) for x in (-72.4, -70.0, -67.6)]+[(-63.7, y) for y in (-19.6, -22.0, -24.4, -26.8, -29.2, -31.6, -34.0)]+[(x, -36.3) for x in (-63.7, -61.3, -58.9, -56.5, -54.1, -51.7, -49.3)]
DOWNLIGHTS += [(-47.1, y) for y in (-25.4, -27.8, -30.2, -32.6, -35.0, -37.4, -39.8, -42.2)]+[(x, y) for x in (-52.0, -49.6) for y in (-30.1, -31.3)]
TABLES = [(-25.20, -24.63, -26.87, -22.88), (-25.20, -24.63, -39.42, -35.44)]                  # 会议室长桌


# ---------------------------------------------------------------- 平面格网
class Grid:
    """压缩坐标格网。own：0 空，1 隔墙，2 柱，3 外墙，4 门洞。"""

    def __init__(self, extra=()):
        self.holes = [(*s, *d) if ax == 'x' else (*d, *s) for _, ax, s, d, *_ in DOORS]+[(*s, *LIFT_WALL) for _, s in LIFTS]
        rs = [*WALLS, *COLS, EXTRA, *EXT, *self.holes, *extra]
        self.xs = np.unique(np.round([v for r in rs for v in r[:2]], 5))
        self.ys = np.unique(np.round([v for r in rs for v in r[2:]], 5))
        self.own = np.zeros((len(self.xs)-1, len(self.ys)-1), 'i1')
        for k, rr in ((1, WALLS), (4, self.holes), (2, [*COLS, EXTRA]), (3, EXT)):
            for r in rr:
                self.own[self.at(r)] = k

    def at(self, r):
        i, j = np.searchsorted(self.xs, np.round(r[:2], 5)-1e-7), np.searchsorted(self.ys, np.round(r[2:], 5)-1e-7)
        return slice(*i), slice(*j)

    def room(self, p):
        """从一点漫填出的空格，门洞算隔断。"""
        i, j = int(np.searchsorted(self.xs, p[0]))-1, int(np.searchsorted(self.ys, p[1]))-1
        free = self.own == 0
        assert free[i, j], p
        m = np.zeros_like(free)
        m[i, j] = True
        while True:
            n = m.copy()
            n[1:] |= m[:-1]
            n[:-1] |= m[1:]
            n[:, 1:] |= m[:, :-1]
            n[:, :-1] |= m[:, 1:]
            n &= free
            if (n == m).all():
                return m
            m = n

    def rects(self, mask):
        """掩码拆成不重叠的矩形。"""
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

    def area(self, mask):
        return float((np.diff(self.xs)[:, None]*np.diff(self.ys)[None]*mask).sum())

    def edges(self, mask, kind):
        """掩码与某类实体相邻的边：(axis, plane, out, s0, s1)。out 指向空的一侧。"""
        E = []
        for axis in 'xy':
            own, m = (self.own.T, mask.T) if axis == 'x' else (self.own, mask)
            ps, ss = (self.ys, self.xs) if axis == 'x' else (self.xs, self.ys)
            for k in range(1, len(ps)-1):
                for out, solid, free in ((1, own[k-1], m[k]), (-1, own[k], m[k-1])):
                    hit = (solid == kind) & free
                    c = np.flatnonzero(np.diff(np.concatenate(([0], hit.astype(int), [0]))))
                    E += [(axis, float(ps[k]), out, float(ss[a]), float(ss[b])) for a, b in zip(c[::2], c[1::2])]
        return E


G = Grid()
MASK = {n: G.room(p) for n, p, _ in ROOMS}


def openings():
    """外墙上的门窗洞 (轴, 平面, s0, s1, z0, z1)。"""
    H = [('x', IN[3], a, b, .75, 3.90) for a, b in WIN_N]+[('x', IN[3], a, b, FL1-.1, 3.95) for a, b in DOOR_N]
    H += [('x', IN[2], a, b, .20, 3.90) for a, b in WIN_S]+[('x', IN[2], a, b, FL1-.1, 2.85 if i == 0 else 3.95) for i, (a, b) in enumerate(DOOR_S)]
    H += [('y', IN[1], a, b, FL1-.1, 2.90) for a, b in DOOR_E]+[('y', IN[0], *WEST_DOOR, FL1-.1, 2.85)]
    H += [('y', -73.60, a, b, .75, 3.90) for a, b in ((-36.98, -35.72), (-26.18, -24.97))]
    return H


HOLES = openings()


def make(P, name, origin, sure, unknown, source, col=COL):
    o = A.make(P, name, col, origin, sure, unknown, source)
    o[REVIEW] = '新建' if name not in REPLACED else '按平面改方向'
    return o


# ---------------------------------------------------------------- 墙、抹灰、踢脚
def walls():
    P = Build()
    g = Grid([(SPLIT, SPLIT+1, -30, -29)])
    west = (g.xs[:-1] < SPLIT-1e-6)[:, None]
    for part, top in ((west, TOP), (~west, TOP_E)):
        for r in g.rects((g.own == 1) & part):
            P.box(PLASTER, *r, FL1-.02, top)
    for (_, ax, s, d, head, *_), r in zip(DOORS, G.holes):
        P.box(PLASTER, *r, FL1+head, TOP)
    for r in G.holes[len(DOORS):]:
        P.box(PLASTER, *r, FL1+LIFT_HEAD, TOP)
    make(P, 'XZ_一层_隔墙', (-52, -31, 2.7), '位置和厚度由一层平面的墙线量得，误差约 0.06 m。白墙为'+USER,
         '墙体材料未知；一层楼梯间内皮与二层以上的井壁对齐，与平面相差不超过 0.12 m', f'{PLAN}；{USER}')
    P = Build()
    P.box(PLASTER, *EXTRA, FL1-.02, TOP)
    make(P, 'XZ_一层_补柱', (AX[4], AY[3], 2.7), '平面上 2-5 轴有这根柱，0.1.0 漏建，断面 0.60 m', '二层以上没有平面，只补一层', PLAN)


def lining():
    """外墙内侧原来露着灰砖，抹白。"""
    P = Build()
    region = np.any([MASK[n] for n in MASK], 0)
    solid = lambda x, y: any(a < x < b and c < y < d for a, b, c, d in EXT)
    n = 0
    for axis, plane, out, s0, s1 in G.edges(region, 3):
        lo, hi = s0, s1
        if axis == 'y':                                       # 转角由南北墙的一片负责
            for end, sg in ((s0, -1), (s1, 1)):
                near, back = solid(plane+out*.02, end+sg*.02), solid(plane-out*.02, end+sg*.02)
                q = -LINE_D if near else (LINE_D if not back else 0)
                if sg < 0:
                    lo -= q
                else:
                    hi += q
        F = Face(P, axis, plane+out*LINE_D, out)
        holes = [(a, b, c, d) for ax, p, a, b, c, d in HOLES if ax == axis and abs(p-plane) < .01 and a < hi and b > lo]
        cut = [lo]+[SPLIT]*(axis == 'x' and lo < SPLIT < hi)+[hi]
        for a, b in zip(cut, cut[1:]):
            F.wall(PLASTER, a, b, FL1-.01, TOP-.002 if axis == 'x' and b <= SPLIT or axis == 'y' and plane < SPLIT else TOP_E-.002, holes, LINE_D)
        n += 1
    make(P, 'XZ_一层_外墙内侧白墙面', (-52, -31, 2.7), f'白墙为{USER}', '抹灰厚 12 mm 为推定', USER)
    return n


def skirting():
    region = np.any([MASK[n] for n in MASK], 0)
    grow = lambda r, d: (r[0]-d, r[1]+d, r[2]-d, r[3]+d)
    front = []                                                # 落地门窗和门洞前不做
    for axis, plane, a, b, c, d in HOLES:
        if c < FL1+SKIRT_H:
            front.append((a, b, plane-.05, plane+.05) if axis == 'x' else (plane-.05, plane+.05, a, b))
    for ax, r in zip([d[1] for d in DOORS]+['x']*len(LIFTS), G.holes):                        # 门洞前断开
        front.append((r[0], r[1], r[2]-.03, r[3]+.03) if ax == 'x' else (r[0]-.03, r[1]+.03, r[2], r[3]))
    inner, outer = [grow(r, SKIRT_D) for r in [*WALLS, *COLS, EXTRA]], [grow(r, LINE_D+SKIRT_D) for r in EXT]
    lined = [grow(r, LINE_D) for r in EXT]
    g = Grid([*inner, *outer, *front, *lined])
    m = np.zeros(g.own.shape, bool)
    for r in inner+outer:
        m[g.at(r)] = True
    line = np.zeros_like(m)                                   # 抹灰占去的一层
    for r in lined:
        line[g.at(r)] = True
    for r in front:
        m[g.at(r)] = False
    ok = np.zeros_like(m)
    cx, cy = (g.xs[1:]+g.xs[:-1])/2, (g.ys[1:]+g.ys[:-1])/2
    i, j = np.searchsorted(G.xs, cx)-1, np.searchsorted(G.ys, cy)-1
    ok = region[np.clip(i, 0, region.shape[0]-1)][:, np.clip(j, 0, region.shape[1]-1)]
    m &= (g.own == 0) & ok & ~line
    P = Build()
    R = g.rects(m)
    for r in R:
        P.box(SKIRT, *r, FL1-.01, FL1+SKIRT_H)
    make(P, 'XZ_一层_踢脚线', (-52, -31, .2), f'黑色、高 10 cm 为{USER}', '厚 12 mm、材质为推定；楼梯踏步旁没有做斜踢脚', USER)
    return len(R)


# ---------------------------------------------------------------- 门
def door(no, axis, span, wall, head, leaves, hinge, swing):
    s0, s1 = span
    near, far = (wall[1], wall[0]) if swing > 0 else (wall[0], wall[1])                        # 开启侧墙面、另一侧墙面
    q = lambda s, d: (s, near+swing*d) if axis == 'x' else (near+swing*d, s)
    deep = abs(near-far)
    f, e, z0, z1 = .05, .015, FL1, FL1+head

    def box(P, mat, a, b, c, d, lo, hi):
        (x0, y0), (x1, y1) = q(a, c), q(b, d)
        P.box(mat, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), lo, hi)
    P = Build()
    for a, b in ((s0+.0005, s0+f), (s1-f, s1-.0005)):
        box(P, FRAME, a, b, -deep-e, e, z0, z1-f)
    box(P, FRAME, s0+.0005, s1-.0005, -deep-e, e, z1-f, z1-.0005)
    a, b = s0+f, s1-f
    for u, v in ((a, a+.012), (b-.012, b)):                   # 止口
        box(P, SEAL, u, v, -.075, -.052, z0, z1-f)
    box(P, SEAL, a+.012, b-.012, -.075, -.052, z1-f-.012, z1-f)
    where = f'{PLAN}；{LIKE}'
    cx, cy = q((s0+s1)/2, -deep/2)
    frame = make(P, f'XZ_一层_{no}_门套', (cx, cy, FL1), '位置、宽度、扇数和开向按一层平面', '门的样式、洞高和材质为推定；平面没有门号，编号是模型自编', where)
    frame['开度'] = 0.
    frame.id_properties_ui('开度').update(min=0., max=1., description='0 关闭，1 开 90 度')
    sides = [(a, 1, b-a)] if hinge < 0 else [(b, -1, b-a)] if hinge > 0 else [(a, 1, (b-a)/2), (b, -1, (b-a)/2)]
    for k, (s, way, w) in enumerate(sides):
        P = Build()
        at = lambda t: s+way*t
        put = lambda mat, t0, t1, c, d, lo, hi: box(P, mat, *sorted((at(t0), at(t1))), c, d, lo, hi)
        t = .045
        put(LEAF1 if leaves == 1 else LEAF2, .003, w-(.003 if leaves == 1 else .002), -t-.005, -.005, z0+.008, z1-f-.003)
        g = w-.075
        for c, d, n in ((-.005, .003, 1), (-t-.013, -t-.005, -1)):                              # 执手
            put(STEEL, g-.022, g+.022, c, d, z0+.92, z0+1.10)
            u, v = sorted(((d if n > 0 else c), (d if n > 0 else c)+n*.030))
            put(STEEL, g-.010, g+.010, u, v, z0+1.02, z0+1.04)
            u, v = sorted(((d if n > 0 else c)+n*.030, (d if n > 0 else c)+n*.045))
            put(STEEL, g-.115, g+.010, u, v, z0+1.02, z0+1.04)
        for h in (.25, head/2, head-.35):                     # 合页
            put(STEEL, 0.0005, .0025, -.040, .002, z0+h, z0+h+.10)
        px, py = q(s, 0)
        name = f'XZ_一层_{no}_门扇'+('' if len(sides) == 1 else 'LR'[k])
        o = make(P, name, (px, py, FL1), '位置、宽度和开向按一层平面', '样式和五金为推定。用门套的“开度”属性开合', where)
        d0, d1 = Vector(q(s+way, 0))-Vector(q(s, 0)), Vector(q(s, 1))-Vector(q(s, 0))
        sign = 1 if d0.x*d1.y-d0.y*d1.x > 0 else -1
        base = o.matrix_world.to_euler('XYZ').z
        o.rotation_mode = 'XYZ'
        dr = o.driver_add('rotation_euler', 2).driver
        v = dr.variables.new()
        v.name, v.type = 'a', 'SINGLE_PROP'
        v.targets[0].id, v.targets[0].data_path = frame, '["开度"]'
        dr.expression = f'{base:.7f}{"+" if sign > 0 else "-"}{pi/2:.7f}*min(1,max(0,a))'
    return len(sides)


def lift(no, span):
    s0, s1 = span
    y0, y1 = LIFT_WALL
    z0, z1, f = FL1, FL1+LIFT_HEAD, .06
    P = Build()
    P.box(LIFT_DARK, s0+.0005, s1-.0005, y1-.012, y1-.002, z0, z1-.0005)
    for a, b in ((s0+.0005, s0+f), (s1-f, s1-.0005)):
        P.box(LIFT_STEEL, a, b, y0-.015, y1-.012, z0, z1-f)
    P.box(LIFT_STEEL, s0+.0005, s1-.0005, y0-.015, y1-.012, z1-f, z1-.0005)
    m = (s0+s1)/2
    for a, b in ((s0+f, m-.002), (m+.002, s1-f)):
        P.box(LIFT_STEEL, a, b, y0+.07, y0+.11, z0+.006, z1-f-.004)
    P.box(STEEL, s0+f, s1-f, y0+.02, y1-.012, z0-.004, z0+.004)
    make(P, f'XZ_一层_{no}_电梯厅门', (m, (y0+y1)/2, FL1), '位置和宽度按一层平面', '只做厅门外观，不演示运行；样式为推定，没有做呼梯按钮和层显', f'{PLAN}；{LIKE}')


# ---------------------------------------------------------------- 吊顶和灯
def bounds(m):
    i, j = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return float(G.xs[i[0]]), float(G.xs[i[-1]+1]), float(G.ys[j[0]]), float(G.ys[j[-1]+1])


def inside(m, x0, x1, y0, y1):
    a, b = np.searchsorted(G.xs, (x0, x1)), np.searchsorted(G.ys, (y0, y1))
    a, b = (a[0]-1, a[1]), (b[0]-1, b[1])
    return a[0] >= 0 and b[0] >= 0 and bool(m[a[0]:a[1], b[0]:b[1]].all())


def clear(m, along, c, h, s0, s1):
    """宽 2h 的条带在房间内的连续段，两端各留出墙面抹灰。"""
    ss, ps = (G.xs, G.ys) if along == 'x' else (G.ys, G.xs)
    mm = m if along == 'x' else m.T
    a, b = np.searchsorted(ps, c-h)-1, np.searchsorted(ps, c+h)
    ok = mm[:, max(a, 0):b].all(1) if a >= 0 else np.zeros(mm.shape[0], bool)
    e = np.flatnonzero(np.diff(np.concatenate(([0], ok.astype(int), [0]))))
    return [(float(ss[u])+.014, float(ss[v])-.014) for u, v in zip(e[::2], e[1::2]) if ss[v]-ss[u] > .1]


class Lamps:
    """直接取 STREAM 灯具的网格，按位置复制。"""

    def __init__(self):
        names = {'长条灯': 'ST_1F_C1_长条灯_01', '平板灯': 'ST_1F_卫生间13_平板灯_01', '筒灯': 'ST_1F_走廊_小筒灯_001'}
        with bpy.data.libraries.load(str(STREAM), link=False) as (src, dst):
            dst.objects = list(names.values())
        self.data = {}
        for k, o in zip(names, dst.objects):
            me = o.data
            v = [q.co.copy() for q in me.vertices]
            self.data[k] = v, [(list(p.vertices), me.materials[p.material_index].name.split('.0')[0]) for p in me.polygons]
            bpy.data.objects.remove(o)

    def put(self, P, kind, x, y, z, turned=False):
        v, F = self.data[kind]
        vs = [P.bm.verts.new((x+(q.y if turned else q.x), y+(-q.x if turned else q.y), z+q.z)) for q in v]
        for ids, mat in F:
            if mat not in P.names:
                P.names.append(mat)
            f = P.bm.faces.new([vs[i] for i in ids])
            f.material_index = P.names.index(mat)


def unlined(m):
    """房间范围去掉外墙抹灰，拆成矩形。"""
    lined = [(r[0]-LINE_D, r[1]+LINE_D, r[2]-LINE_D, r[3]+LINE_D) for r in EXT]
    g = Grid(lined)
    i, j = np.searchsorted(G.xs, (g.xs[1:]+g.xs[:-1])/2)-1, np.searchsorted(G.ys, (g.ys[1:]+g.ys[:-1])/2)-1
    k = m[np.clip(i, 0, m.shape[0]-1)][:, np.clip(j, 0, m.shape[1]-1)]
    for r in lined:
        k[g.at(r)] = False
    return g.rects(k)


def ceilings(log):
    L = Lamps()
    for k, (v, _) in L.data.items():
        log['灯具 '+k] = [tuple(round(f(q[i] for q in v), 3) for f in (min, max)) for i in range(3)]
    lights = {}
    flat, tiles, lattice = Build(), Build(), {}
    for name, _, kind in ROOMS:
        m = MASK[name]
        x0, x1, y0, y1 = bounds(m)
        if kind is None:
            continue
        if kind in ('平顶', '走廊'):
            for r in unlined(m):
                flat.box(WHITE_FLAT, *r, CEIL, CEIL+.02)
        elif kind == '分格':
            for a, b, c, d in unlined(m):
                tiles.box(JOINT, a, b, c, d, CEIL+.012, CEIL+.02)
                gx = [a]+[x0+.6*i for i in range(1, 40) if a+.01 < x0+.6*i < b-.01]+[b]
                gy = [c]+[y0+.6*i for i in range(1, 40) if c+.01 < y0+.6*i < d-.01]+[d]
                for i, (u, v) in enumerate(zip(gx, gx[1:])):
                    for j, (s, t) in enumerate(zip(gy, gy[1:])):
                        tiles.box(WHITE_FLAT, u+(.002 if i else 0), v-(.002 if i < len(gx)-2 else 0), s+(.002 if j else 0), t-(.002 if j < len(gy)-2 else 0), CEIL, CEIL+.0118)
        else:                                                 # 0.05 × 0.12 的条，中距 0.25，同 STREAM 教室
            P = lattice[name] = Build()
            along = 'x' if x1-x0 > y1-y0 else 'y'
            lo, hi = (y0, y1) if along == 'x' else (x0, x1)
            n = int((hi-lo-.1)/.25)
            for i in range(n+1):
                c = (lo+hi)/2+(i-n/2)*.25
                for s, t in clear(m, along, c, .025, lo, hi):
                    P.box(WHITE_AL, *((s, t, c-.025, c+.025) if along == 'x' else (c-.025, c+.025, s, t)), CEIL, CEIL+.12)
            lo, hi = (x0, x1) if along == 'x' else (y0, y1)
            n = max(1, round((hi-lo)/1.6))
            for i in range(n):
                c = lo+(hi-lo)*(i+.5)/n
                for s, t in clear(m, 'y' if along == 'x' else 'x', c, .015, lo, hi):
                    P.box(LIFT_DARK, *((c-.015, c+.015, s, t) if along == 'x' else (s, t, c-.015, c+.015)), CEIL+.1201, CEIL+.145)
        if kind == '走廊':
            pts, lamp, turned = DOWNLIGHTS, '筒灯', False
        elif kind == '格栅':
            w, h = x1-x0, y1-y0
            nx, ny = max(1, round(w/2.7)), max(1, round(h/2.9))
            pts, lamp, turned = [(x0+w*(i+.5)/nx, y0+h*(j+.5)/ny) for i in range(nx) for j in range(ny)], '长条灯', False
            pts = [p for p in pts if inside(m, p[0]-.3, p[0]+.3, p[1]-.75, p[1]+.75)]
        else:
            w, h = x1-x0, y1-y0
            nx, ny = max(1, round(w/2.4)), max(1, round(h/2.4))
            pts, lamp, turned = [(x0+w*(i+.5)/nx, y0+h*(j+.5)/ny) for i in range(nx) for j in range(ny)], '平板灯', False
            pts = [p for p in pts if inside(m, p[0]-.34, p[0]+.34, p[1]-.34, p[1]+.34)]
        if kind == '走廊':
            assert all(inside(m, x-.1, x+.1, y-.1, y+.1) for x, y in pts), [p for p in pts if not inside(m, p[0]-.1, p[0]+.1, p[1]-.1, p[1]+.1)]
        assert pts, name
        P = Build()
        for x, y in pts:
            L.put(P, lamp, x, y, CEIL, turned)
        make(P, f'XZ_一层_{name}_{lamp}', ((x0+x1)/2, (y0+y1)/2, CEIL), LIKE+'，网格取自该模型', '灯的数量和位置为推定', LIKE)
        lights[name] = len(pts)
    make(flat, 'XZ_一层_走廊和小间平顶', (-52, -31, CEIL), GUESS, '材料、分缝和检修口未知；吊顶以上的管线未建', LIKE)
    make(tiles, 'XZ_一层_卫生间分格吊顶', (-71, -21, CEIL), GUESS, '材料和分格未知；吊顶以上的管线未建', LIKE)
    for name, P in lattice.items():
        x0, x1, y0, y1 = bounds(MASK[name])
        make(P, f'XZ_一层_{name}_白色格栅吊顶', ((x0+x1)/2, (y0+y1)/2, CEIL), GUESS, '材料和走向未知；吊顶以上的管线未建', LIKE)
    log['灯数'] = lights


def tables():
    P = Build()
    for x0, x1, y0, y1 in TABLES:
        P.box(LEAF2, x0, x1, y0, y1, FL1+.72, FL1+.75)
        P.box(LEAF2, x0+.04, x0+.06, y0+.05, y1-.05, FL1+.10, FL1+.7199)                      # 朝会场一侧的挡板
        for y in cuts(y0+.05, y1-.05, 1.4):
            u = min(max(y, y0+.07), y1-.07)
            P.box(LEAF2, x0+.0601, x1-.05, u-.02, u+.02, FL1-.002, FL1+.7199)
    make(P, 'XZ_一层_会议室长桌', (-24.9, -31, FL1+.4), '两张桌的位置和平面尺寸 4.0 × 0.57 m 按一层平面', '桌子样式和高 0.75 m 为推定；平面上的椅子按用户要求不做', PLAN)


# ---------------------------------------------------------------- 楼梯
WAIST, LAND, GAP = .17, .18, .06


class Stair:
    """平行双跑楼梯。axis：梯段走向；从大坐标一端起步，先走 first 一侧。t 由起步端向远端为正。"""

    def __init__(self, axis, lo, hi, first):
        self.axis, self.first = axis, first
        self.half = lambda k, a, b, m: ((m+GAP, b) if first > 0 else (a, m-GAP)) if k % 2 == 0 else ((a, m-GAP) if first > 0 else (m+GAP, b))
        self.lo, self.hi = lo, hi
        self.P, self.R = Build(), Build()
        self.steps, self.path = [], []

    def ring(self, P, mat, u, v, p, q, lo, hi):
        """lo、hi 可以是 (u 处高, v 处高)。"""
        a, b = (lo, lo) if not isinstance(lo, tuple) else lo
        c, d = (hi, hi) if not isinstance(hi, tuple) else hi
        pt = (lambda s, r, z: (s, r, z)) if self.axis == 'x' else (lambda s, r, z: (r, s, z))
        P.solid(mat, [pt(u, p, a), pt(v, p, b), pt(v, q, b), pt(u, q, a)], [pt(u, p, c), pt(v, p, d), pt(v, q, d), pt(u, q, c)])

    def flight(self, k, z, s, n, rise, tread, a, b, floor=None):
        """第 k 跑，从 s 处起步，向 way 方向。返回末级踢面位置。"""
        way = -1 if k % 2 == 0 else 1
        m = (a+b)/2
        p, q = self.half(k, a, b, m)
        soffit = lambda t: max(z+t/tread*rise-WAIST, floor if floor is not None else -9)
        for i in range(n-1):
            t0, t1, top = i*tread, (i+1)*tread, z+(i+1)*rise
            u, v = s+way*t0, s+way*t1
            e0, e1 = soffit(t0), soffit(t1)
            if u > v:
                u, v, e0, e1 = v, u, e1, e0
            self.ring(self.P, CONCRETE, u, v, p, q, (e0, e1), top-.03)
            self.ring(self.P, FLOOR, u, v, p, q, top-.03, top)
        e = s+way*(n-1)*tread
        self.path.append((k, s, e, (p+q)/2, z, z+n*rise, n, (p, q)))
        c = p+.05 if p > m else q-.05                         # 扶手在靠梯井一侧
        for i in range(n-1):
            for h in (.25, .75):
                t = (i+h)*tread
                x = s+way*t
                self.ring(self.R, STEEL, x-.008, x+.008, c-.008, c+.008, z+(i+1)*rise-.004, z+t/tread*rise+.95-.005)
        return e, c

    def slab(self, u, v, p, q, z, t=LAND):
        self.ring(self.P, CONCRETE, u, v, p, q, z-t, z-.03)
        self.ring(self.P, FLOOR, u, v, p, q, z-.03, z)

    def rail(self, pts):
        q = (lambda s, c, z: (s, c, z)) if self.axis == 'x' else (lambda s, c, z: (c, s, z))
        self.R.tube(STEEL, [q(*p) for p in pts], .022, 10)

    def post(self, s, c, z, h):
        self.ring(self.R, STEEL, s-.016, s+.016, c-.016, c+.016, z-.004, z+h-.01)

    def guard(self, along, c, a, b, z, h=1.05):
        """平台边的栏杆。along 's' 沿梯段方向，'c' 垂直梯段。"""
        pt = (lambda s: (s, c, z+h)) if along == 's' else (lambda s: (c, s, z+h))
        self.rail([pt(a), pt(b)])
        for s in cuts(a+.02, b-.02, .11):
            x, y = (s, c) if along == 's' else (c, s)
            self.ring(self.R, STEEL, x-.008, x+.008, y-.008, y+.008, z-.004, z+h-.005)

    def storey(self, z0, z1, flights, n, tread, start, a, b, ends, floor=None):
        """一层楼的梯段、扶手。ends：(远端平台边, 近端平台边)，按平台标高给。"""
        rise = (z1-z0)/flights/n
        z, s, line = z0, start, []
        for k in range(flights):
            way = -1 if k % 2 == 0 else 1
            e, c = self.flight(k, z, s, n, rise, tread, a, b, floor if k == 0 else None)
            if k == 0:
                line.append((s+.02, c, z+.95+0.0001))
                self.post(s+.02, c, z, .95)
            line += [(s, c, z+.95), (e, c, z+(n-1)*rise+.95)]
            z += n*rise
            line.append((e+way*.13, c, z+.95))
            if k < flights-1:
                m = (a+b)/2
                line.append((e+way*.13, 2*m-c, z+.95))
                for r in (c, 2*m-c):
                    self.post(e+way*.13, r, z, .95)
                far = ends(k, z)
                self.slab(*sorted((e, far)), a, b, z)
            else:
                self.post(e+way*.13, c, z, .95)
            s = e
        self.rail([p for i, p in enumerate(line) if i == 0 or (Vector(p)-Vector(line[i-1])).length > .001])
        self.steps.append((z0, z1, flights, n, rise, tread, start, e))
        return e, c


# 起步线
A1, A2, B1, B2, B3 = -19.73, -19.70, -52.84, -52.62, -52.35
TREAD, TREAD_UP, TREAD_ROOF = .28, .27, .25
ROOF = (-55.80, -51.30, -34.50, -32.40)                       # 出屋面一段缩在机房以内


def stairs(log):
    ax0, ax1, ay0, ay1 = STAIR_A
    bx0, bx1, by0, by1 = STAIR_B
    S = Stair('y', ay0, ay1, -1)                              # 西北：先走西侧，向南
    south, north = -24.385, IN[3]-LINE_D-.003
    e, c = S.storey(FL1, FL2, 4, 9, TREAD, A1, ax0, ax1, lambda k, z: south if k % 2 == 0 else north, FL1-.01)
    mid = (ax0+ax1)/2
    S.guard('c', north-.05, ax0+.03, -66.35, FL1+(FL2-FL1)/2)                                  # 平台正对北面外门的亮窗
    for z in (FL2, FL3, FL4):                                 # 楼层平台
        low = A1 if z == FL2 else A2
        S.slab(A2, ay1, ax0, mid, z, .30)
        S.slab(low, ay1, mid, ax1, z, .30)
    for z0, z1 in ((FL2, FL3), (FL3, FL4)):
        S.storey(z0, z1, 2, 12, TREAD_UP, A2, ax0, ax1, lambda k, z: ay0)
    S.guard('c', A2+.05, ax0+.03, mid-GAP-.05, FL4)
    T = Stair('x', bx0, bx1, 1)                               # 中部：先走北侧，向西
    west = -56.716
    T.storey(FL1, FL2, 4, 9, TREAD, B1, by0, by1, lambda k, z: west if k % 2 == 0 else bx1, FL1-.01)
    T.guard('c', bx1-.05, by0+.03, by1-.03, FL1+(FL2-FL1)/2)                                   # 平台东边下面是楼梯间门口
    m = (by0+by1)/2
    for z in (FL2, FL3, FL4):
        T.slab(B1 if z == FL2 else B2, bx1, by0, m, z, .30)
        T.slab(B2 if z < FL4 else B3, bx1, m, by1, z, .30)
    for z0, z1 in ((FL2, FL3), (FL3, FL4)):
        T.storey(z0, z1, 2, 12, TREAD_UP, B2, by0, by1, lambda k, z: bx0)
    rx0, rx1, ry0, ry1 = ROOF
    T.storey(FL4, RF, 2, 11, TREAD_ROOF, B3, ry0, ry1, lambda k, z: rx0)
    T.slab(B3, rx1, ry0, ry1+.003, RF, .30)                     # 与机房楼面接上
    rm, half = (ry0+ry1)/2, FL4+(RF-FL4)/2
    T.guard('c', rx0+.04, ry0+.03, ry1-.03, half)
    T.guard('s', ry0+.04, rx0+.08, B3-10*TREAD_ROOF, half)
    T.guard('s', ry1+.06, -55.70, B3-.02, RF)                                                  # 机房里梯口北边
    T.guard('c', B3+.05, rm+GAP+.05, ry1+.02, RF)
    # 出屋面的第二跑南边临空：随梯段的斜扶手
    k, s, e, cc, z, zz, n, (p, q) = T.path[-1]
    rise = (zz-z)/n
    T.rail([(s, p+.05, z+.95), (e, p+.05, z+(n-1)*rise+.95), (e+.13, p+.05, zz+.95)])
    for i in range(n-1):
        for h in (.25, .75):
            t = (i+h)*TREAD_ROOF
            T.ring(T.R, STEEL, s+t-.008, s+t+.008, p+.042, p+.058, z+(i+1)*rise-.004, z+t/TREAD_ROOF*rise+.945)
    T.post(e+.13, p+.05, zz, .95)
    P, R = Build(), Build()
    for q in (S, T):
        for src, dst in ((q.P, P), (q.R, R)):
            merge(src, dst)
    where = f'{PLAN}；{SECTION}'
    make(P, STAIRS, (-59, -28, 8), '梯井位置、一层起步线和起步方向按一层平面',
         '一层到二层做四跑、每跑 9 级，平面上西北楼梯每跑约 11 级、中部 9 级，图上只画了下面两跑；二层以上没有平面，级数、踏步宽和平台深为推定；'
         '出屋面一段为了从机房内出来缩成 0.98 m 宽、每级高 0.18 m，为推定', where, 'XZ_结构与楼板')
    make(R, 'XZ_室内_楼梯栏杆扶手', (-59, -28, 8), '一层平面上梯井处画有栏杆线', '样式、高度 0.95 和 1.05 m 为推定；没有做靠墙扶手', f'{PLAN}；{LIKE}', 'XZ_结构与楼板')
    log['楼梯'] = {n: [tuple(round(v, 3) for v in t) for t in q.steps] for n, q in (('西北', S), ('中部', T))}
    return S, T


def merge(src, dst):
    for n in src.names:
        if n not in dst.names:
            dst.names.append(n)
    vs = {v: dst.bm.verts.new(v.co) for v in src.bm.verts}
    for f in src.bm.faces:
        g = dst.bm.faces.new([vs[v] for v in f.verts])
        g.material_index, g.smooth = dst.names.index(src.names[f.material_index]), f.smooth
    for e in src.bm.edges:
        if not e.smooth:
            dst.bm.edges.get([vs[v] for v in e.verts]).smooth = False
    src.bm.free()


def shafts():
    """二层以上的井壁和通高栏板与 0.1.0 相同，只把西北楼梯的门移到东墙北端；一层的井壁并入隔墙。"""
    P = Build()
    t, low = .10, FL2-.25                                     # 下端埋在二层楼板内
    gate_a, gate_b = (-19.65, -18.68), ((STAIR_B[2]+STAIR_B[3])/2-.75, (STAIR_B[2]+STAIR_B[3])/2+.75)
    for r, gate in ((STAIR_A, gate_a), (STAIR_B, gate_b), (LIFT, None)):
        x0, x1, y0, y1 = r
        z1 = RF-.35
        Face(P, 'x', y0, 1).wall(PLASTER, x0-t, x1+t, low, z1, (), t)
        Face(P, 'x', y1, -1).wall(PLASTER, x0-t, x1+t, low, z1, (), t)
        Face(P, 'y', x0, 1).wall(PLASTER, y0, y1, low, z1, (), t)
        Face(P, 'y', x1, -1).wall(PLASTER, y0, y1, low, z1, [(*gate, z-.02, z+2.2) for z in (FL2, FL3, FL4)] if gate else (), t)
    z = FL1+(FL2-FL1)*3/4                                     # 一层西北楼梯间比上面的井往南多 0.48 m，上层休息平台处用墙封住
    P.box(PLASTER, STAIR_A[0]+.001, STAIR_A[1]-.001, STAIR_A[2]-t, STAIR_A[2], z-.002, low-.0005)
    x0, x1, y0, y1 = VOID
    for z in (FL3, FL4):
        for a, b in (((x0-.06, y0-.06), (x1+.06, y0-.06)), ((x0-.06, y1+.06), (x1+.06, y1+.06)), ((x0-.06, y0-.06), (x0-.06, y1+.06)), ((x1+.06, y0-.06), (x1+.06, y1+.06))):
            glass_guard(P, a, b, z, ends=a[0] != b[0])
    make(P, SHAFTS, (-58, -29, 8), '二层以上的梯井、电梯井沿用一层平面的位置，通高按剖面',
         '二层以上没有平面，门洞、井壁和栏板为推定；一层按平面的墙比上面的井壁略大，最多错开 0.5 m', f'{PLAN}；{SECTION}', 'XZ_结构与楼板')


# ---------------------------------------------------------------- 文件
def materials():
    want = [m for m in NEED if m not in bpy.data.materials]
    with bpy.data.libraries.load(str(STREAM), link=False) as (src, dst):
        assert not [m for m in want if m not in src.materials]
        dst.materials = want
    m = bpy.data.materials.new(SKIRT)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.012, .012, .013, 1), .45
    m.diffuse_color = (.03, .03, .03, 1)
    m['依据'], m['未核实'] = USER, '品种未知；单色，没有引擎贴图'


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    for n in REPLACED:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    A.TAG = TAG
    c = bpy.data.collections.new(COL)
    bpy.data.collections['行政楼'].children.link(c)
    materials()
    log = {}
    walls()
    log['抹灰段'], log['踢脚段'] = lining(), skirting()
    log['门扇'] = sum(door(*d) for d in DOORS)
    for q in LIFTS:
        lift(*q)
    ceilings(log)
    tables()
    shafts()
    stairs(log)
    log['房间面积'] = {n: round(G.area(m), 1) for n, m in MASK.items()}
    now = {o.name for o in bpy.data.objects}
    assert before <= now, before-now
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                                # 同名材质并回一份
        for s in o.material_slots:
            b = s.material.name.rsplit('.', 1)
            if len(b) == 2 and b[1].isdigit() and b[0] in bpy.data.materials:
                s.material = bpy.data.materials[b[0]]
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    s['版本'] = f'{VERSION} | 行政楼（一层隔墙和装修）、31.05 平台、报告厅外壳、南端下行楼梯'
    s['未建'] = '一层的厕所设施、会议室椅子、消火栓和疏散标志等设备、二层以上隔墙和装修、报告厅室内、管线、绿篱、东面大屏后和架空层的镂空砖、南墙白色标识、西墙空调外机'
    print('新增', len(now-before), '个对象，面', sum(len(bpy.data.objects[n].data.polygons) for n in now-before))
    for k, v in log.items():
        print('LOG', k, v)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
