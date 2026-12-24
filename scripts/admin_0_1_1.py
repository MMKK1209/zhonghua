"""行政楼单体 0.1.1：按实拍修正外观。从 Admin_0_1_0.blend 增量构建，只换下 REPLACED 里的对象。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_1_1.py [-- 输出.blend]

坐标同 0.1.0：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。未改的做法直接调用 admin_0_1_0.py 的函数，不改那个文件。
尺寸的量法、各照片的相机见 photo_cameras.py。夜景照片是左右镜像的自拍，量之前要先翻正。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
import stream_v6_9_3 as S
from admin_0_1_0 import (AX, BEIGE, BRICK, DARK, DEEP, DK, DOOR_S, FL1, FL2, FL3, FL4, GLASS, KERB, NOTCH, PAR, PLASTER, RF, SEAM, SOFFIT, SOIL, STEEL, STONE, WALL, WHITE,
                         WIN_S, X0, X1, XE, Y0, Y1, YN, YS, Build, Face, chain, cuts, sweep)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'models/blender/Admin_0_1_0.blend'
OUT = ROOT/'models/blender/Admin_0_1_1.blend'
VERSION, TAG, REVIEW = '0.1.1', '行政楼 0.1.1', '行政楼 0.1.1 复核'

# ---------------------------------------------------------------- 依据
DAY = '白天实拍 references/xhs_回忆录2_07.jpg（https://www.xiaohongshu.com/explore/6816ce87000000000900d786 第 7 张）'
NIGHT = '夜景 references/xhs_雨花奇妙夜_05.jpg（https://www.xiaohongshu.com/explore/69ecd36b00000000350315ff 第 5 张，左右镜像，已翻正）'
AIR, UNDER, PLAN = A.AIR, A.UNDER, A.PLAN

SOUTH_LOW, SOUTH_UP = 'XZ_外立面_南面_一二层灰砖墙与门窗', 'XZ_外立面_南面三四层_白色竖片与窗'
WEST_LOW, WEST_UP, EAST_UP = 'XZ_外立面_西面_一二层灰砖墙与凹槽', 'XZ_外立面_西面三四层_灰砖墙与凹槽', 'XZ_外立面_东面三四层_灰砖墙与凹槽'
SCREEN_WALL = 'XZ_外立面_西面三四层_镂空砖与砖后窗'
COLUMNS, STEPS, MIDRAIL = 'XZ_平台_架空层柱', 'XZ_平台_南端下行楼梯', 'XZ_平台_南端下行楼梯_中间扶手'
PANELS, KERBS, RAILS = 'XZ_平台_白色挡板', 'XZ_平台_花槽内沿与土面', 'XZ_平台_不锈钢栏杆'
REPLACED = [SOUTH_LOW, SOUTH_UP, WEST_LOW, WEST_UP, EAST_UP, COLUMNS, STEPS, MIDRAIL, PANELS, KERBS, RAILS]
ADDED = [SCREEN_WALL]

# ---------------------------------------------------------------- 南面
BAND = 8.20, 9.20                                             # 挑出处白色带
TOP = 15.90                                                   # 竖片上沿
F3, F4 = (9.30, 12.20), (13.20, 15.80)                        # 三、四层窗
# 竖片前缘西边线。前 21 根取白天和夜景的平均，两张各自量出的差值不超过 0.21 m；东端 5 根白天被树挡住，只有夜景
FIN_W = [-73.78, -70.80, -69.56, -67.83, -66.90, -65.40, -63.89, -63.05, -61.19, -59.98, -57.06, -55.53, -54.63, -52.91, -51.57, -48.60, -47.16, -46.26, -44.44, -43.20, -40.20,
         -37.03, -35.83, -33.98, -33.04, -31.44]
FIN = .15
# 三、四层每个柱跨两扇约 3.5 m 宽的三联窗，穿过竖片背后。五跨量到的边线与这组值差不超过 0.25 m
WIDE = (.12, 3.62), (4.10, 7.66)
# 二层：中 1.4 m、窄 0.75 m、宽 2.3 m。第 2 至 5 跨按航拍、白天和夜景逐扇取平均
SECOND = [((-73.15, -71.75), (-70.20, -69.45), (-69.10, -66.80)),                # 最西一跨被树遮挡，只看到前两扇的东侧窗边和第三扇的下沿
          ((-64.90, -62.60), (-60.70, -60.05), (-58.45, -57.08)),
          ((-56.40, -55.00), (-53.40, -52.70), (-51.00, -48.65)),
          ((-47.90, -46.55), (-44.95, -44.20), (-42.50, -40.25)),
          ((-39.55, -38.15), (-36.50, -35.70), (-33.97, -31.67))]
S2 = 5.60, 8.18
SILL1, DOOR_W = .20, 2.80                                     # 一层窗下沿；最西一樘门的门洞顶

# ---------------------------------------------------------------- 西面两道凹槽之间
RECESS = (-33.80, -26.70, 5.60, 8.30)                         # 二层敞口，深同凹槽 1.2 m
PITCH, LONG, COURSE, THICK = .36, .24, .067, .12              # 镂空砖：每皮隔 0.12 m 留孔，上下皮错半个间距
HOLED = (-33.80, -26.72, 9.42, 9.42+100*COURSE)
BEHIND = [(-33.70, -30.30), (-29.90, -26.75)]                 # 砖后每层两扇窗
PIERCED, PILLAR = 'XZ_石材_镂空砖灰砖', 'XZ_石材_架空层柱中深灰石材'

# ---------------------------------------------------------------- 下行楼梯
FLIGHTS, LAND = (8, 10, 9, 9), (2.10, 2.45, 2.40)
A.FLIGHTS, A.LAND = FLIGHTS, LAND
A.TREADS, _marks = A.descent()
A.DOWN = chain(_marks)
A.DOWN_POINTS = [(A.FOOT_X-.30, 0.)]+_marks[1:]


def profile(foot, rise, cap, east=0.):
    """沿踏步边线抬高 rise，折点东移 east；最下面一跑由 foot 渐变；到平台处不高过 DK+cap，与原有挡板接平。"""
    pts = [(x+east, z+(foot if i == 0 else rise)) for i, (x, z) in enumerate(A.DOWN_POINTS)]
    top, out = DK+cap, []
    for (a, u), (b, v) in zip(pts, pts[1:]):
        out.append((a, min(u, top)))
        if (u-top)*(v-top) < 0:
            out.append((a+(b-a)*(top-u)/(v-u), top))
    return chain(out+[(pts[-1][0], min(pts[-1][1], top))])


PANEL_TOP = profile(.90, 1.12, S.PANEL)                       # 89 号图重新拟合；底端 0.90 按白天和夜景
PANEL_FOOT = S.shifted(profile(-.85, -.85, S.HANG-S.DECK, .35), 0., 0.)
KERB_TOP, EARTH_TOP, RAIL_TOP = profile(.80, 1.04, S.CURB), profile(.72, .96, S.EARTH), profile(1.20, 1.42, S.RAIL)
stair_line = lambda line: len(line.marks) > 3


# ---------------------------------------------------------------- 工具
def glazing(F, s0, s1, z0, z1, mullions=(), rails=(.30, .76), sash=None, set_=.10, trim=0.):
    """外框、竖梃和两道通长横梃。mullions：竖梃位置；rails：横梃占窗高的比例；sash：中段开启扇是第几格。"""
    f = .05
    if trim:
        F.box(DARK, s0, s0+f, -.30, trim, z0, z1)
        F.box(DARK, s1-f, s1, -.30, trim, z0, z1)
        F.box(DARK, s0+f, s1-f, -.30, trim, z1-f, z1)
        F.box(DARK, s0+f, s1-f, -.30, trim, z0, z0+f)
        s0, s1, z0, z1 = s0+f, s1-f, z0+f, z1-f
    a, b = -set_-.07, -set_
    F.box(DARK, s0, s0+f, a, b, z0, z1)
    F.box(DARK, s1-f, s1, a, b, z0, z1)
    F.box(DARK, s0+f, s1-f, a, b, z0, z0+f)
    F.box(DARK, s0+f, s1-f, a, b, z1-f, z1)
    for m in mullions:
        F.box(DARK, m-f/2, m+f/2, a, b, z0+f, z1-f)
    cells = list(zip([s0+f]+[m+f/2 for m in mullions], [m-f/2 for m in mullions]+[s1-f]))
    levels = [z0+(z1-z0)*r for r in rails]
    for u, v in cells:
        for z in levels:
            F.box(DARK, u, v, a, b, z-f/2, z+f/2)
    if sash is not None:
        (u, v), lo, hi, g = cells[sash], levels[0]+f/2, levels[1]-f/2, .045
        c, d = a+.01, b+.012
        F.box(DARK, u, u+g, c, d, lo, hi)
        F.box(DARK, v-g, v, c, d, lo, hi)
        F.box(DARK, u+g, v-g, c, d, lo, lo+g)
        F.box(DARK, u+g, v-g, c, d, hi-g, hi)
    F.box(GLASS, s0+f/2, s1-f/2, -set_-.041, -set_-.029, z0+f/2, z1-f/2)                 # 玻璃四边嵌进外框


def material(name, source, colour, rough, note):
    m = bpy.data.materials[source].copy()
    m.name = name
    for k in list(m.keys()):
        del m[k]
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for s in ('Base Color', 'Normal'):
        for l in list(p.inputs[s].links):
            m.node_tree.links.remove(l)
    p.inputs['Base Color'].default_value = m.diffuse_color = (*colour, 1)
    p.inputs['Roughness'].default_value = rough
    m['依据'], m['未核实'] = note


# ---------------------------------------------------------------- 南面
def south_low():
    P = Build()
    F = Face(P, 'x', Y0, -1)
    first = [(a, b, SILL1, 3.90) for a, b in WIN_S]
    gate = [(a, b, FL1, DOOR_W if i == 0 else 3.90) for i, (a, b) in enumerate(DOOR_S)]
    second = [(a, b, *S2) for bay in SECOND for a, b in bay]
    F.wall(BRICK, X0, XE, -.05, SOFFIT, first+[(a, b, c, d+.05) for a, b, c, d in gate])
    F.wall(BRICK, X0, X1, SOFFIT, FL3-.30, second)
    for a, b, c, d in first:
        F.window(a, b, c, d, 2 if b-a < 2 else 3, 2.95)
    for a, b, c, d in second:
        w = b-a
        if w > 2:                                             # 宽窗竖梃偏西约三分之一，中窗偏东，窄窗不分
            glazing(F, a, b, c, d, (a+w*.34,), sash=1, set_=.20, trim=.10)
        elif w > 1:
            glazing(F, a, b, c, d, (a+w*.60,), sash=1, set_=.20, trim=.10)
        else:
            glazing(F, a, b, c, d, set_=.20, trim=.10)
    for a, b, c, d in gate:
        F.door(a, b, c, d, head=2.55 if d > 3 else d-c, leaves=2 if b-a > 1.2 else 1)
        F.box(DARK, a-.05, b+.05, -.30, .10, d, d+.05)
        F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)
    A.make(P, SOUTH_LOW, 'XZ_外立面', ((X0+XE)/2, Y0, 3), '一层门窗左右位置按平面，窗下沿 0.20 m 和最西门洞顶 2.80 m 按白天实拍。二层窗第 2 至 5 跨按航拍、白天和夜景，误差约 0.3 m',
           '二层最西一跨被树遮挡，宽窗位置可信度低。窗的分格按夜景中亮灯的几扇类推；窗套尺寸、门的材质为推定。南墙白色标识、砖墙竖向分块和横缝未建', f'{PLAN}；{DAY}；{NIGHT}；{AIR}')


def south_up():
    P = Build()
    F = Face(P, 'x', YS, -1)
    a, b, g = X0+.42, X1-.42, .004
    for x0, x1 in zip(cuts(a, b, 1.2), cuts(a, b, 1.2)[1:]):
        F.box(WHITE, x0+g, x1-g, -.04, 0, *BAND)
        F.box(WHITE, x0+g, x1-g, -.04, .10, TOP, 16.42)
        F.box(WHITE, x0+g, x1-g, -.04, 0, 16.42, 16.80)
        F.box(WHITE, x0+g, x1-g, -.04, .10, 16.80, PAR)
    F.box(SEAM, a, b, -.06, -.04, BAND[0]+.02, BAND[1]-.02)
    F.box(SEAM, a, b, -.06, -.04, TOP+.02, PAR-.02)
    F.box(WHITE, a, b, -1.0, -.06, BAND[1]-.07, BAND[1])
    F.box(WHITE, a, b, -1.0, -.06, TOP, TOP+.06)
    F.box(WHITE, a, b, -1.419, -.06, BAND[0]+.02, BAND[0]+.06)                    # 挑出部分的底板
    for x in FIN_W:
        F.box(WHITE, x, x+FIN, -.92, .02, BAND[1], TOP)
    B = Face(P, 'x', YS+1.0, -1)
    holes = [(x+u, x+v, *z) for x in AX[:5] for u, v in WIDE for z in (F3, F4)]
    B.wall(BEIGE, a, b, BAND[1], RF-.35, holes, .25)
    for u, v, c, d in holes:
        w = (v-u)/3
        glazing(B, u, v, c, d, (u+w, u+2*w), sash=1 if (u-AX[0]) % 8.4 > 2 else 0)
    A.make(P, SOUTH_UP, 'XZ_外立面', ((X0+X1)/2, YS, 13), '白色带、竖片和窗的高度按白天与夜景，误差约 0.3 m。竖片西侧 21 根两张照片互相核对，差值不超过 0.21 m；东端 5 根只有夜景',
           '竖片背后的窗边看不到，按每跨两扇三联窗连通。窗的分格由亮灯的几扇类推；后墙颜色和竖片厚度为推定', f'{NIGHT}；{DAY}；{AIR}')


# ---------------------------------------------------------------- 东西面
def sides():
    P = Build()                                               # 西面一、二层
    F = Face(P, 'y', X0, -1)
    door = (-34.85, -33.35, FL1, 3.90)
    y0, y1, z0, z1 = RECESS
    for a, b in ((Y0+.30, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], Y1-.30)):
        F.wall(BRICK, a, b, -.05, FL3-.30, [(*door[:3], door[3]+.05), RECESS])
    F.door(*door)
    F.box(DARK, door[0]-.05, door[1]+.05, -.30, .10, 3.90, 3.95)
    F.box(STONE, door[0]-.25, door[1]+.25, 0, .90, -.05, FL1-.015)
    A.notches(P, 'W', -.05, FL3-.30, [(.75, 3.90), (6.10, 8.60)])
    F.box(DARK, y0, y1, -DEEP, .03, FL2, z0+.012)             # 敞口底面的金属板，外沿出挑滴水
    F.box(PLASTER, y0, y1, -DEEP, -.30, z1, z1+.04)
    F.box(BRICK, y0-.15, y0, -DEEP-.12, -.30, FL2, z1+.04)
    F.box(BRICK, y1, y1+.149, -DEEP-.12, -.30, FL2, z1+.04)
    F.box(BRICK, y0, y1, -DEEP-.12, -DEEP, FL2, z1+.04)
    A.make(P, WEST_LOW, 'XZ_外立面', (X0, -31, 3), '门、凹槽和凹槽内的窗按一层平面。两道凹槽之间二层的敞口按航拍和白天实拍，边线误差约 0.3 m',
           '敞口深度照片只能证明不少于约 0.65 m，按凹槽的 1.2 m 做；后墙做法看不清，做成实墙；底面金属板的材质为目测', f'{PLAN}；{AIR}；{DAY}')

    for name, side, x, out in ((EAST_UP, 'E', X1, 1), (WEST_UP, 'W', X0, -1)):    # 三、四层
        P = Build()
        F = Face(P, 'y', x, out)
        for a, b in ((YS, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], YN-.30)):
            F.wall(BRICK, a, b, FL3-.30, PAR-.10, [HOLED] if side == 'W' else ())
            F.box(DARK, a-(.03 if a > YS else 0), b+(.03 if b < YN-.3 else -.03), -.33, .03, PAR-.10, PAR)
        F.box(BRICK, YS, Y0, -.30, 0, BAND[0], FL3-.30)       # 挑出部分随白色带降低
        A.notches(P, side, FL3-.30, PAR-.10, [(9.80, 12.55), (13.45, 16.10)])
        for a, b in NOTCH:
            u, v = sorted((x-out*(DEEP-.03), x-out*(DEEP+.28)))
            P.box(DARK, u, v, a-.27, b+.27, PAR-.10, PAR)
            for y in (a, b):
                u, v = sorted((x-out*.33, x-out*(DEEP-.03)))
                P.box(DARK, u, v, *((y-.27, y+.03) if y == a else (y-.03, y+.27)), PAR-.10, PAR)
        u, v = sorted((x-out*.30, x-out*.42))
        P.box(BRICK, u, v, YS, YS+1.25, BAND[0], PAR-.10)
        note = '大屏后面 2022 年照片中有窗和镂空砖，现已挡住，未建' if side == 'E' else '两道凹槽之间留洞，镂空砖另为一个对象'
        A.make(P, name, 'XZ_外立面', (x, -31, 13), '轮廓和凹槽按平面与航拍，南端挑出部分的下沿 8.20 m 按白天和夜景', note+'。凹槽内窗的高度按夜景估读',
               f'{PLAN}；{AIR}；{A.EAST_P if side == "E" else DAY}')

    P = Build()
    F = Face(P, 'y', X0, -1)
    a, b, z0, z1 = HOLED
    n = round((z1-z0)/COURSE)
    for k in range(n):
        s = a if k % 2 == 0 else a-PITCH/2
        while s < b-1e-6:
            u, v = max(s, a), min(s+LONG, b)
            if v-u > .02:
                F.box(PIERCED, u, v, -THICK, 0, z0+k*COURSE, z0+(k+1)*COURSE)
            s += PITCH
    B = Face(P, 'y', X0+.60, -1)
    for lo, hi, w in ((FL3, FL4-.30, (9.45, 12.30)), (FL4, RF-.35, (13.30, 16.05))):
        holes = [(p, q, *w) for p, q in BEHIND]
        B.wall(BRICK, NOTCH[0][1]+.25, NOTCH[1][0]-.25, lo, hi, holes, .20)
        for h in holes:
            glazing(B, *h, (h[0]+(h[1]-h[0])/2,), sash=0, set_=.08)
    A.make(P, SCREEN_WALL, 'XZ_外立面', (X0, -30.3, 12.8), '镂空砖的范围按航拍，砖后每层两扇窗按白天实拍，边线误差约 0.3 m',
           '孔型参照架空层实景左侧砖墙的镂空做法；砖长 0.24 m、孔宽 0.12 m、皮高 67 mm、砖厚 0.12 m 和砖与窗相距 0.48 m 为推定。砖后窗的分格为推定', f'{AIR}；{DAY}；{UNDER}')


# ---------------------------------------------------------------- 平台
def planter(P, Q, axis, outer, inward, s, line, low=None, ends=(False, False), kerb=None, soil=None):
    if not stair_line(line):
        return planter.old(P, Q, axis, outer, inward, s, line, low, ends, kerb, soil)
    a, b, c, inner = outer, outer+.04*inward, outer+WALL*inward, outer+inward
    lid = S.shifted(PANEL_TOP, -.04)
    sweep(P, WHITE, axis, *sorted((a, b)), *s, PANEL_FOOT, lid, 1.22, S.GAP)
    sweep(P, PLASTER, axis, *sorted((b, c)), *s, S.shifted(PANEL_FOOT, .015), lid)
    sweep(P, WHITE, axis, *sorted((a, c)), *s, lid, PANEL_TOP, 2.44, .004)
    k = sorted((inner-inward*KERB, inner))
    m = sorted((outer+inward*WALL, inner-inward*KERB))
    sweep(Q, STONE, axis, *k, *kerb, S.shifted(line, -.06), KERB_TOP)
    lo, hi = soil[0]+(KERB if ends[0] else 0), soil[1]-(KERB if ends[1] else 0)
    sweep(Q, SOIL, axis, *m, lo, hi, S.shifted(line, -.05), EARTH_TOP)
    for on, u, v in ((ends[0], soil[0], soil[0]+KERB), (ends[1], soil[1]-KERB, soil[1])):
        if on:
            sweep(Q, STONE, axis, *m, u, v, S.shifted(line, -.05), KERB_TOP)


def guard(P, route, line, dz=S.CURB, top=S.RAIL, step=.12):
    if not stair_line(line):
        return guard.old(P, route, line, dz, top, step)
    for f, r, h in ((RAIL_TOP, .025, -.025), (KERB_TOP, .012, .09)):
        pts = [route[0]]
        for a, b in zip(route, route[1:]):
            if abs(a[1]-b[1]) < 1e-6:
                pts += [(m, a[1]) for m in sorted(f.marks, reverse=b[0] < a[0]) if min(a[0], b[0])+.05 < m < max(a[0], b[0])-.05]
            pts.append(b)
        P.tube(STEEL, [(x, y, f(x)+h) for x, y in pts], r, 10)
    return S.balusters(P, route, lambda x, y: KERB_TOP(x), lambda x, y: RAIL_TOP(x)-.025, step)


def column(P, x, y, z0, z1, h=.30, face=PILLAR):
    """方柱，没有深色柱脚，约 1.22 m 一道细缝。斜板下的两根顶到梯板底。"""
    if x < A.HEAD_X-1 and y < -49:
        z1 = A.DOWN(x)-.45+.01
    P.box(face, x-h, x+h, y-h, y+h, z0-.02, z1)
    z = z0+1.19
    while z < z1-.3:
        P.box(DARK, x-h-.002, x+h+.002, y-h-.002, y+h+.002, z, z+.012)
        z += 1.22


def only(names, build, log):
    """运行 0.1.0 的构建函数，只留下指定的对象。"""
    real, done = A.make, []

    def make(P, name, *a, **k):
        if name in names:
            done.append(name)
            return real(P, name, *a, **k)
        P.bm.free()
    A.make = make
    try:
        build(log)
    finally:
        A.make = real
    assert sorted(done) == sorted(names), (done, names)


def platform(log):
    planter.old, guard.old, keep = A.planter, A.guard, A.column
    A.planter, A.guard, A.column = planter, guard, column
    try:
        only([PANELS, KERBS, RAILS], A.platform, log)
        only([COLUMNS], A.under, log)
        only([STEPS, MIDRAIL], A.descend, log)
    finally:
        A.planter, A.guard, A.column = planter.old, guard.old, keep
    for n, sure, unknown, extra in (
            (PANELS, '位置和 1.0 m 总宽按平面虚线。下行楼梯两侧的上沿高出踏步边线 1.12 m、下沿低 0.85 m，由架空层实景重新拟合相机后量出，误差约 0.1 m；底端 0.90 m 按白天和夜景',
             '平台部分的挡板高度沿用 STREAM 南平台；楼梯挡板接近平台时按平台高度截平；板缝为推定', f'；{DAY}；{NIGHT}'),
            (KERBS, '位置按平面和航拍，下行楼梯处内沿高 1.04 m 按架空层实景', '平台部分内沿高 0.45 m 沿用 STREAM 南平台；种植土面高度为推定；绿篱按用户规则未建', f'；{UNDER}'),
            (RAILS, '走向按航拍和实景，下行楼梯处扶手高出踏步边线 1.42 m 按架空层实景', None, f'；{UNDER}'),
            (COLUMNS, '柱位按一层平面。石材比食堂走道的柱深，没有深色柱脚，按架空层实景', '石材颜色由同一光照下与白板的亮度比估算（约 0.28）；分缝间距约 1.22 m 为估读', ''),
            (STEPS, '底跑 8 级按一层平面，第三、四跑各 9 级在航拍中逐级数出，合计 36 级，每级 0.151 m', '第二跑 10 级由总高和踏步高推算，航拍只拍到它的上端。石材分块为推定', ''),
            (MIDRAIL, None, None, '')):
        o = bpy.data.objects[n]
        if sure:
            o['可信度'] = sure
        if unknown:
            o['未核实'] = unknown
        if extra and extra[1:] not in o['依据']:
            o['依据'] = o['依据']+extra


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
    material(PIERCED, BRICK, (.117, .142, .18), .85, (f'{AIR}；{UNDER}', '颜色沿用学习中心灰砖，去掉砖缝纹理；单色，没有引擎贴图'))
    material(PILLAR, STONE, (.28, .28, .285), .70, (UNDER, '颜色由同一光照下与白板的亮度比估算；石材品种未知；单色，没有引擎贴图'))
    log = {}
    south_low()
    south_up()
    sides()
    platform(log)
    for n in REPLACED+ADDED:
        bpy.data.objects[n][REVIEW] = '新建' if n in ADDED else '按实拍重做'
    assert {o.name for o in bpy.data.objects} == before | set(ADDED)
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    s['版本'] = f'{VERSION} | 行政楼、31.05 平台、报告厅外壳、南端下行楼梯'
    s['未建'] = '房间隔墙和装修、报告厅室内、管线灯具、绿篱、东面大屏后和架空层的镂空砖、南墙白色标识'
    for n in REPLACED+ADDED:
        print('OBJ', n, len(bpy.data.objects[n].data.polygons))
    print('LOG', log)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
