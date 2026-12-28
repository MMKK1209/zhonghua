"""食堂 0.3.0 · 二层羽毛球馆（“综合馆”）和门厅。由 canteen_0_3_0.py 调用，数据在 canteen_halls_0_3_0.py。"""
from math import cos, pi, sin

from mathutils import Vector

import canteen_0_1_0 as K
import canteen_0_3_0 as N
import canteen_halls_0_3_0 as H
import canteen_plan as C
from admin_0_1_0 import Face, rects
from canteen_0_1_0 import CONCRETE, DARK, GLASS, MEMB, PALE, PLASTER, RED, STEEL, STONE, W, WHITE, Slant, cap, clad, glaze
from canteen_halls_0_3_0 import DUCT, FC, GRILLE, HEAD, N_WOOD, REACH, RING, ZT
from canteen_0_3_0 import (DOOR, GREENM, GREY, HOOP, LAMP, LINEK, LINEW, NAVY, NET, ORANGE, PIPE, SCREEN, SEATB, SLAT, TEAL, TERRAZZO, VOID, WHITEP, WOODF, WOODP, YELLOW, disc, exit_sign, hole, make, nozzle, odoor, room, round_,
                           skin, wall)
from stream_v6_9_2 import Build, cuts

XL, XR = 20.80, 74.10
YB, YN = -165.60, -133.20                                     # 凹廊内墙、北墙内皮
SLOPE = (C.HEEL[1]-C.TIP[1])/(C.HEEL[0]-C.TIP[0])
DOORS_N = [hole(a, b, ZT) for a, b in H.N_QUADS+H.N_SINGLES]
W_PIERS = [(-134.28, YN-.002), (-142.32, -141.19), (-150.30, -149.17), (-158.16, -157.14), (-165.45, -164.55), (-174.52, -173.64), (-183.098, -181.66)]
E_PIERS = [(-134.34, YN-.002), (-142.31, -141.18), (-150.30, -149.20), (-158.60, -157.14)]
S_PIERS = [(28.80, 30.03), (36.91, 37.86)]
O_PIERS = [(46.45, 47.75), (54.85, 56.15)]


def inner_x(y):
    """馆内在 y 处的东边。"""
    if y > YB:
        return XR
    return min(64.73, C.TIP[0]+(y-.335-C.TIP[1])/SLOPE)


def inset(pts, d):
    """折线往左（馆内）平移 d，转角处斜接。"""
    v = [Vector(p) for p in pts]
    u = [(b-a).normalized() for a, b in zip(v, v[1:])]
    n = [Vector((-q.y, q.x)) for q in u]
    out = [v[0]+n[0]*d]
    for i in range(1, len(v)-1):
        m = (n[i-1]+n[i]).normalized()
        out.append(v[i]+m*(d/m.dot(n[i])))
    return [tuple(p) for p in out+[v[-1]+n[-1]*d]]


def band(P, mat, d0, d1, z0, z1, cut=0.):
    """沿外墙内皮一圈的带子，北墙处断开。"""
    r = [(RING[0][0], RING[0][1]-cut), *RING[1:-1], (RING[-1][0], RING[-1][1]-cut)]
    P.prism(mat, inset(r, d0)+inset(r, d1)[::-1], z0, z1)


# ---------------------------------------------------------------- 结构上的改动
def shell(log):
    P = Build()                                               # 北墙开门洞
    clad(Face(P, 'x', C.YK, 1), C.XW+W, C.XE-W, C.CB, {}, DOORS_N)
    make(P, 'SG_外立面_训练馆_北墙', 'SG_外立面', (47, C.YK, 9), '位置按平面；两樘四扇门和两间电间的门按二层平面，2026-09 照片看得到', '大部分被门厅挡住，色条未做', f'{N.PLAN}；{N.CLUBS}')

    P = Build()                                               # 屋面：天窗下开洞，井圈由实心改成空心
    x0, x1 = C.XW+W, C.XE-W
    e = lambda x: C.oblique(x)+.34
    z0, z1 = 16.45, 16.65
    wells = [(a+.08, b-.08, y-.57, y+.57) for y, runs in C.SKY for a, b in runs]
    for q in rects([(x0, x1, C.YL+W, C.YK-W)], wells):
        P.box(MEMB, *q, z0, z1)
    P.box(MEMB, x0, C.PIER_O-W, C.YL-4.3, C.YL+W, z0, z1)
    P.prism(MEMB, [(x0, C.YC+W), (37.95, C.YC+W), (C.PIER_O-W, e(C.PIER_O-W)), (C.PIER_O-W, C.YL-4.3), (x0, C.YL-4.3)], z0, z1)
    for a in ((C.XW-.03, C.XW+W+.03, C.YC-.03, C.YK+.03), (C.XE-W-.03, C.XE+.03, C.HEEL[1], C.YK+.03), (C.XW+W+.03, C.XE-W-.03, C.YK-W-.03, C.YK+.03), (C.XW+W+.03, 37.95, C.YC-.03, C.YC+W+.03),
              (C.PIER_O-W-.03, C.XE-W-.03, C.YL-.03, C.YL+W+.03), (C.XW-.03, C.XW+1.03, -189.98, C.YC-.03)):
        cap(P, *a, C.TOP_C)
    F = Slant(P)
    F.box(DARK, 38.4, C.PIER_O, -W-.03, .03, C.TOP_C, C.TOP_C+.05)
    F.box(DARK, 21.62, 38.0, -1.03, .03, C.TOP_C, C.TOP_C+.05)
    F.box(DARK, C.PIER_O+.45, 73.98, -1.03, .03, C.TOP_C, C.TOP_C+.05)
    for y, runs in C.SKY:
        for a, b in runs:
            for q in rects([(a, b, y-.65, y+.65)], [(a+.08, b-.08, y-.57, y+.57)]):
                P.box(DARK, *q, z1, z1+.42)
            P.box(GLASS, a+.08, b-.08, y-.57, y+.57, z1+.42, z1+.44)
            for u in cuts(a, b, 1.55)[1:-1]:
                P.box(DARK, u-.03, u+.03, y-.57, y+.57, z1+.44, z1+.46)
    make(P, 'SG_屋面_训练馆_屋面与天窗', 'SG_屋面', (47, -158, 17), '范围按平面，八条天窗由全景和卫星影像量得，误差约 0.5 m；天窗透到馆内，2022 年和 2026 年照片都有', '屋面标高 42.25 为推定', f'{K.SOUTH}；{K.SAT}；{N.PLAN}；{N.ARCH}')

    P = Build()
    for x, y in C.COL_C+[H.COL3F]:
        P.box(PLASTER, x-.45, x+.45, y-.40, y+.40, FC, 16.45)
    make(P, 'SG_结构_训练馆_柱', 'SG_结构', (47, -155, 9), '柱位按二层平面；3-F 轴一根平面图上没有，2026-05 照片反算在 (37.4, -165)', '断面 0.9 × 0.8 m 按平面估读', f'{N.PLAN}；{N.SUMMER}')


    P = Build()                                               # 0.1.0 的外墙在东凹廊内转角缺了 0.3 m 一段，从馆内看得见天
    P.box(WHITE, 64.732, 65.024, -166.199, -165.602, -.3, C.TOP_C-.001)
    room(P, 'SG_2F_羽毛球馆_凹廊转角补墙', (65, -166, 8), '平面上这里是连续的墙', '无', N.PLAN)


# ---------------------------------------------------------------- 墙面、风道、吊顶
def hall(log):
    P = Build()
    band(P, WOODP, .002, REACH, HEAD, DUCT, .036)
    band(P, WHITEP, .003, REACH-.02, HEAD-.012, HEAD-.0005, .037)
    band(P, WHITEP, REACH-.10, REACH-.02, DUCT+.0005, DUCT+.03, .038)
    for a, b in W_PIERS:
        P.box(WOODP, XL+.002, XL+REACH-.07, a, b, ZT+.0005, HEAD-.0125)
    for a, b in E_PIERS:
        P.box(WOODP, XR-REACH+.07, XR-.002, a, b, ZT+.0005, HEAD-.0125)
    for a, b in S_PIERS:
        P.box(WOODP, a, b, -183.098, -183.10+REACH-.07, ZT+.0005, HEAD-.0125)
    F = Slant(P)
    for a, b in O_PIERS:
        F.box(WOODP, a, b, -W-REACH+.07, -W-.012, ZT+.0005, HEAD-.0125)
    P.box(WOODP, 72.70, XR-.002, YB+.002, -164.72, ZT+.0005, HEAD-.0125)          # 东南角柱
    P.box(WOODP, 63.80, 64.728, -170.20, -169.25, ZT+.0005, HEAD-.0125)
    for x, y in H.INNER_COLS:                                 # 独立柱的木包柱
        c = H.clad(y)
        P.box(WOODP, x-c, x+c, y-c, y+c, ZT+.0005, H.CLAD_TOP)
        for d, u, v in ((.003, 2.38, 2.40), (.005, .001, .10)):
            P.box(DARK, x-c-d, x+c+d, y-c-d, y+c+d, ZT+u, ZT+v)
    skin(P, WOODP, 'x', YN, -1, XL+REACH+.002, XR-REACH-.002, ZT+.0005, N_WOOD, DOORS_N, d=.001)
    G = Face(P, 'x', YN, -1)
    G.box(DARK, XL+REACH+.01, XR-REACH-.01, .001, .036, N_WOOD+.0005, N_WOOD+.03)
    G.box(DARK, XL+REACH+.01, XR-REACH-.01, .0315, .034, ZT+2.38, ZT+2.40)
    for x in (29.4, 47.0, 55.5, 64.5):
        P.box(WOODP, x-.55, x+.55, -134.27, YN-.0345, ZT+.0005, N_WOOD-.001)
    ds = sorted(H.N_QUADS+H.N_SINGLES)
    marks = [XL+REACH+.02]+[v for a, b in ds for v in (a-.02, b+.02)]+[XR-REACH-.02]
    for a, b in zip(marks[::2], marks[1::2]):
        G.box(DARK, a, b, .0315, .040, ZT+.001, ZT+.095)
    room(P, 'SG_2F_羽毛球馆_木墙板与风道', (47, -155, 5), '窗间墙和独立柱的木包面、绕馆一圈的喷口风道、北墙木板都按 2025-04 至 2026-09 照片；高度由羽毛球场标准尺寸反算，误差约 0.1 m', '风道伸出 1.42 m 由两面墙的喷口反算取平均', f'{N.SUMMER}；{N.CLUBS}；{G2}')

    P = Build()                                               # 墙腰的梁
    z0, z1 = H.RIB
    for a, b in ((-183.09, -146.0), (-142.0, YN-.26)):
        P.box(PLASTER, XL+.002, XL+.25, a, b, z0, z1)
    P.box(PLASTER, XR-.25, XR-.002, YB+.002, -150.0, z0, z1)
    P.box(PLASTER, XR-.25, XR-.002, -141.4, YN-.26, z0, z1)
    P.box(PLASTER, XL+.002, XR-.002, YN-.25, YN-.002, z0, z1)
    P.box(PLASTER, XL+.252, 37.80, -183.098, -182.85, z0, z1)
    F = Slant(P)
    F.box(PLASTER, 38.3, 64.35, -W-.27, -W-.012, z0, z1)
    P.box(PLASTER, 64.98, XR-.252, YB+.002, YB+.25, z0, z1)
    for x, y in H.INNER_COLS:                                 # 柱边的红色消防立管
        P.tube(PIPE, [(x+.50, y-.30, H.CLAD_TOP+.0005), (x+.50, y-.30, GRILLE+.3)], .045, 8)
    room(P, 'SG_2F_羽毛球馆_墙腰梁与立管', (47, -155, 10), '白墙中间有一圈凸出的梁、柱边有红色立管，照片清楚', '东西两扇高窗处断开；立管每柱一根为推定', f'{N.SUMMER}；{N.ARCH}')

    P, B = Build(), Build()                                   # 格栅吊顶和天窗下的洞
    n = 0
    for j in range(int(-183.0/.24), int(YN/.24)+1):
        y = j*.24
        if y+.04 > YN-.01 or y-.04 < -183.08:
            continue
        xs = [(XL+.01, inner_x(y-.04)-.03)]
        block = [(a-.10, b+.10) for a, b, c, d in H.OPEN if c-.14 < y < d+.14]+[(x-.455, x+.455) for x, v in C.COL_C+[H.COL3F] if abs(y-v) < .46]
        for u, v in block:
            xs = [q for a, b in xs for q in ((a, min(b, u)), (max(a, v), b)) if q[1]-q[0] > .05]
        for a, b in xs:
            P.box(SLAT, a, b, y-.04, y+.04, GRILLE, GRILLE+.12)
            n += 1
    log['羽毛球馆格栅'] = n
    holes = [(a-.10, b+.10, c-.10, d+.10) for a, b, c, d in H.OPEN]
    for q in rects([(XL+.002, XR-.002, YB, YN-.002)], holes+[(x-.46, x+.46, y-.41, y+.41) for x, y in C.COL_C+[H.COL3F] if y > YB-.4]):
        B.box(VOID, *q, GRILLE+.60, GRILLE+.62)
    B.prism(VOID, [(XL+.002, -183.09), (37.85, -183.09), (64.70, inner_y(64.70)+.02), (64.70, YB-.001), (XL+.002, YB-.001)], GRILLE+.60, GRILLE+.62)
    for a, b, c, d in H.OPEN:                                 # 洞口四壁和里面的梁
        for q in ((a-.10, a, c-.10, d+.10), (b, b+.10, c-.10, d+.10), (a, b, c-.10, c), (a, b, d, d+.10)):
            B.box(PLASTER, *q, GRILLE-.03, 16.448)
        sky = [y for y, _ in C.SKY]
        for y in sky:
            for s in (-1, 1):
                p, q = sorted((y+s*.62, y+s*.92))
                B.box(PLASTER, a+.001, b-.001, p, q, GRILLE+.25, 16.447)
        for u, v in zip(sky, sky[1:]):
            for t in (1/3, 2/3):
                y = u+(v-u)*t
                B.box(PLASTER, a+.001, b-.001, y-.14, y+.14, GRILLE+.75, 16.447)
    room(P, 'SG_2F_羽毛球馆_格栅吊顶', (47, -155, GRILLE), '浅灰条形格栅、东西向，照片清楚；高 10.70 m 由照片反算', '条宽 0.08 m、中距 0.24 m 为估计', f'{N.ARCH}；{N.SUMMER}')
    room(B, 'SG_2F_羽毛球馆_天窗洞与梁', (47, -148, 15), '两个大洞对着屋面八条天窗，洞里是东西向的白梁，照片清楚', '梁的断面和条数为估读；格栅上面的黑色空腔为推定', f'{N.ARCH}；{N.SUMMER}')

    P = Build()                                               # 灯
    k = 0
    ring = lambda x, y, r: [(x+r*cos(2*pi*i/16), y+r*sin(2*pi*i/16)) for i in range(16)]
    for y in cuts(-181.0, -134.4, 4.0):
        for x in cuts(23.6, 71.6, 4.36):
            y1 = round((y-.12)/.24)*.24+.12
            if x > inner_x(y1-.3)-1.2 or any(a-.4 < x < b+.4 and c-.4 < y1 < d+.4 for a, b, c, d in H.OPEN) or any(abs(x-u) < .8 and abs(y1-v) < .7 for u, v in C.COL_C+[H.COL3F]):
                continue
            P.prism(WHITEP, ring(x, y1, .20), GRILLE-.05, GRILLE-.0005)
            P.prism(LAMP, ring(x, y1, .17), GRILLE-.062, GRILLE-.0505)
            k += 1
    for a, b, c, d in H.OPEN:                                 # 洞里吊着的深罩灯
        for y in ((u+v)/2 for u, v in zip([y for y, _ in C.SKY], [y for y, _ in C.SKY][1:])):
            for x in cuts(a+1.6, b-1.6, 3.2):
                P.tube(SCREEN, [(x, y, GRILLE+.55), (x, y, 16.446)], .012, 6)
                P.solid(GREY, [(*q, GRILLE+.35) for q in ring(x, y, .21)], [(*q, GRILLE+.5495) for q in ring(x, y, .08)])
                P.prism(LAMP, ring(x, y, .18), GRILLE+.335, GRILLE+.3495)
                k += 1
    log['羽毛球馆灯'] = k
    room(P, 'SG_2F_羽毛球馆_灯', (47, -155, GRILLE), '格栅上是圆形筒灯，天窗洞里是吊灯，照片清楚', '数量和间距为推定', f'{N.ARCH}；{N.SUMMER}')


G2 = f'篮球社和社团活动 {K.G}gy02–gy05（2025-04）'
inner_y = lambda x: C.oblique(x)+.335


# ---------------------------------------------------------------- 地面和场地线
def floor(log):
    P = Build()
    P.box(WOODF, XL+.001, XR-.001, YB+.0005, YN-.001, FC+.002, ZT)
    P.prism(WOODF, [(XL+.001, -183.099), (37.87, -183.099), (64.729, inner_y(64.729)+.001), (64.729, YB), (XL+.001, YB)], FC+.002, ZT)
    for a, b in H.N_QUADS+H.N_SINGLES:
        P.box(WOODF, a, b, YN, C.YK-.001, FC+.002, ZT)
    room(P, 'SG_2F_羽毛球馆_木地板', (47, -155, ZT), '木地板，照片清楚', '条宽为估计，铺向东西', f'{N.ARCH}；{G2}')
    P, L = Build(), Build()
    for a, b, c, d in H.MATS:
        P.box(GREENM, a, b, c, d, ZT+.0005, ZT+.006)
    t = ZT+.0065
    w, (cw, cl) = .04, H.COURT
    put = lambda x0, x1, y0, y1: L.box(LINEW, x0, x1, y0, y1, t, t+.002)
    for x in H.COURT_X:
        for y in H.COURT_NET:
            y0, y1, x1 = y-cl/2, y+cl/2, x+cw
            N.frame_lines(L, LINEW, x, x1, y0, y1, t, w)
            for q in (x+.46, x1-.46-w):                       # 单打边线
                put(q, q+w, y0+w, y1-w)
            for s in (-1, 1):
                for h in (y+s*1.98, y+s*(cl/2-.76)):          # 前发球线、双打后发球线
                    for u, v in ((x+w, x+.46), (x+.46+w, x1-.46-w), (x1-.46, x1-w)):
                        put(u, v, h-w/2, h+w/2)
                a, b = sorted((y+s*(1.98+w/2), y+s*(cl/2-.76-w/2)))
                put(x+cw/2-w/2, x+cw/2+w/2, a, b)
                a, b = sorted((y+s*(cl/2-.76+w/2), y+s*(cl/2-w)))
                put(x+cw/2-w/2, x+cw/2+w/2, a, b)
    room(P, 'SG_2F_羽毛球馆_绿色地胶', (43, -149, ZT), '绿色地胶铺在木地板上，中间露出一条木地板，照片清楚；边线由两张照片反算', '误差约 0.4 m；用户 2026-12-28 同意按一直铺着做', f'{N.SUMMER}；{N.SAID}')
    room(L, 'SG_2F_羽毛球馆_羽毛球场线', (43, -149, ZT), '北边一排三片由两张 2026-05 照片反算，球场尺寸为标准尺寸；南边一排看得到网柱和线', '南边一排的准确位置为推定；共六片（2022 年施工方说五片）', N.SUMMER)
    B = Build()
    N.basketball(B, LINEK, *H.BASKET, ZT+.0005, 'y')
    room(B, 'SG_2F_羽毛球馆_篮球场线', (62, -150, ZT), '东边木地板上有黑色篮球线，北端三分线和 2026-05 照片反算的弧线相符', '南北两头夹在柱子之间，长 26.7 m 为推定', f'{N.SUMMER}；{G2}')


# ---------------------------------------------------------------- 设施
def hoop(P):
    """移动篮球架。y = 0 是端线，球场在 +y 一侧。"""
    P.box(HOOP, -.55, .55, -2.25, -.55, .10, .42)
    for x in (-.45, .45):
        for y in (-2.05, -.75):
            round_(P, SCREEN, x, y, .05, .0005, .0995, 10)
    P.box(HOOP, -.11, .11, -1.55, -1.30, .4205, 2.45)
    arm = [(0, -1.42, 2.46), (0, -.75, 2.98), (0, .55, 3.02), (0, 1.02, 3.02)]
    P.tube(HOOP, arm, .085, 10)
    for x in (-.30, .30):
        P.tube(HOOP, [(x, -2.12, .43), (x*.35, -1.30, 2.62)], .028, 8)
        P.tube(HOOP, [(x*.6, -.55, 3.09), (x*2.3, .55, 3.72), (x*2.3, 1.1645, 3.72)], .022, 8)
    P.box(GLASS, -.90, .90, 1.165, 1.180, 2.90, 3.95)
    for q in ((-.93, -.90, 2.87, 3.98), (.90, .93, 2.87, 3.98), (-.8995, .8995, 2.87, 2.8995), (-.8995, .8995, 3.9505, 3.98)):
        P.box(HOOP, q[0], q[1], 1.15, 1.195, q[2], q[3])
    for q in ((-.295, -.245, 3.06, 3.50), (.245, .295, 3.06, 3.50), (-.2445, .2445, 3.06, 3.11), (-.2445, .2445, 3.45, 3.50)):
        P.box(LINEW, q[0], q[1], 1.1805, 1.183, q[2], q[3])
    P.box(HOOP, -.12, .12, 1.03, 1.1645, 2.93, 3.10)
    P.box(PIPE, -.09, .09, 1.1835, 1.345, 2.985, 3.045)
    c, r, k = (0, 1.575), .235, 20
    ring = [(c[0]+r*sin(2*pi*i/k), c[1]+r*cos(2*pi*i/k)) for i in range(k)]
    inner = [(c[0]+(r-.02)*sin(2*pi*i/k), c[1]+(r-.02)*cos(2*pi*i/k)) for i in range(k)]
    for i in range(k):
        j = (i+1) % k
        P.prism(PIPE, [ring[i], ring[j], inner[j], inner[i]], 3.03, 3.05)
        lo = lambda p: (c[0]+(p[0]-c[0])*.62, c[1]+(p[1]-c[1])*.62)
        if i % 2 == 0:                                        # 网：斜着往里收的细条
            a, b = inner[i], lo(inner[(i+1) % k])
            P.tube(LINEW, [(*a, 3.029), (*b, 2.62)], .004, 4)


def net(post):
    def f(P):
        """羽毛球网，网在 y = 0，两柱在边线上。"""
        for s in (-1, 1):
            x = s*3.05
            round_(P, post, x, 0, .022, .1205, 1.55, 12)
            P.solid(post, [(x-.10, -.28, .0005), (x+.22 if s > 0 else x+.10, -.28, .0005), (x+.22 if s > 0 else x+.10, .28, .0005), (x-.10 if s > 0 else x-.22, .28, .0005)] if s > 0 else
                    [(x-.22, -.28, .0005), (x+.10, -.28, .0005), (x+.10, .28, .0005), (x-.22, .28, .0005)],
                    [(x-.07, -.16, .12), (x+.18, -.16, .12), (x+.18, .16, .12), (x-.07, .16, .12)] if s > 0 else [(x-.18, -.16, .12), (x+.07, -.16, .12), (x+.07, .16, .12), (x-.18, .16, .12)])
        P.box(NET, -3.02, 3.02, -.003, .003, .77, 1.485)
        P.box(LINEW, -3.02, 3.02, -.006, .006, 1.4855, 1.524)
    return f


def stand(length):
    def f(P):
        """伸缩看台，靠墙一边 y = 0，朝 +y 坐。五排。"""
        n, d, h = 5, .37, .30
        for i in range(n):
            top, y1 = h*(n-i), d*(i+1)
            P.box(WHITEP, -length/2, length/2, d*i+.001, y1+.05, top-.045, top)
            P.box(SCREEN, -length/2+.02, length/2-.02, d*i+.02, y1-.0005 if i < n-1 else y1, .001 if i == n-1 else top-h+.002, top-.0455)
            m = int(length/.50)
            for k in range(m):
                x = (k-(m-1)/2)*.50
                P.box(SEATB, x-.21, x+.21, d*i+.06, d*i+.36, top+.0005, top+.05)
                P.box(SEATB, x-.21, x+.21, d*i+.03, d*i+.0595, top+.0005, top+.20)
        xs = cuts(-length/2+.05, length/2-.05, 1.9)
        for x in xs:                                          # 后面的栏杆
            P.box(SCREEN, x-.015, x+.015, .003, .028, h*n+.0005, h*n+1.10)
        for u, v in zip(xs, xs[1:]):
            for z in (h*n+.12, h*n+1.07):
                P.box(SCREEN, u+.0155, v-.0155, .004, .027, z, z+.03)
            for x in cuts(u, v, .14)[1:-1]:
                P.box(SCREEN, x-.006, x+.006, .009, .021, h*n+.1505, h*n+1.0695)
    return f


def fittings(log):
    P = Build()                                               # 喷口、大屏、音箱、消火栓
    n = 0
    for a, b in [(-141.19, -134.28), (-149.17, -142.32), (-157.14, -150.30), (-164.55, -158.16), (-173.64, -165.45), (-181.66, -174.52)]:
        for t in (.22, .5, .78):
            nozzle(P, (XL+REACH, a+(b-a)*t, ZT+4.0), (1, 0))
            n += 1
    for a, b in [(-141.18, -134.34), (-149.20, -142.31), (-157.14, -150.30), (-163.9, -158.60)]:
        for t in ((.22, .5, .78) if b-a > 6 else (.35, .75)):
            nozzle(P, (XR-REACH, a+(b-a)*t, ZT+4.0), (-1, 0))
            n += 1
    for a, b in [(22.4, 28.80), (30.03, 36.91)]:
        for t in (.22, .5, .78):
            nozzle(P, (a+(b-a)*t, -183.10+REACH, ZT+4.0), (0, 1))
            n += 1
    for a, b in [(66.1, 72.3)]:
        for t in (.2, .5, .8):
            nozzle(P, (a+(b-a)*t, YB+REACH, ZT+4.0), (0, 1))
            n += 1
    p, q = (Vector(v) for v in inset(RING, REACH)[2:4])       # 斜墙一段的前沿
    u = (q-p).normalized()
    for a, b in [(39.0, 46.45), (47.75, 54.85), (56.15, 62.6)]:
        for t in (.18, .4, .62, .84):
            c = p+u*((a+(b-a)*t-p.x)/u.x)
            nozzle(P, (c.x, c.y, ZT+4.0), (-u.y, u.x))
            n += 1
    log['羽毛球馆喷口组'] = n
    F = Face(P, 'x', YN, -1)
    a, b, c, d = H.SCREEN2
    F.box(DARK, a-.06, b+.06, .27, .36, c-.06, d+.06)
    F.box(SCREEN, a, b, .3605, .37, c, d)
    for x in (a+1.0, (a+b)/2, b-1.0):
        F.box(DARK, x-.05, x+.05, .001, .2695, c+.3, d-.3)
    for x in (27.4, 46.6):                                    # 吊着的线阵音箱
        for i in range(6):
            z, y = GRILLE-1.2-.33*i, -135.84-.02*i*i
            P.box(SCREEN, x-.36, x+.36, y-.24, y+.24, z-.325, z-.0005)
        for s in (-.25, .25):
            P.tube(SCREEN, [(x+s, -135.84, GRILLE-1.20), (x+s, -135.84, GRILLE-.0005)], .008, 6)
    for x, y in H.INNER_COLS:                                 # 包柱上的小音箱
        c = H.clad(y)
        P.box(SCREEN, x-.16, x+.16, y+c+.04, y+c+.29, ZT+2.75, ZT+3.30)
        P.box(DARK, x-.04, x+.04, y+c+.0035, y+c+.0395, ZT+2.95, ZT+3.08)
    for x, y in ((47.0, C.Y['G']), (29.4, C.Y['F'])):         # 消火栓
        c = y+H.clad(y)
        P.box(PIPE, x-.35, x+.35, c+.0055, c+.15, ZT+.12, ZT+1.92)
        P.box(WHITEP, x-.31, x+.31, c+.1505, c+.156, ZT+1.05, ZT+1.86)
        P.box(SCREEN, x-.31, x+.31, c+.1505, c+.155, ZT+.18, ZT+.98)
    P.box(SCREEN, XL+REACH+.001, XL+REACH+.09, -150.35, -149.15, HEAD+.10, HEAD+.50)       # 计时牌
    P.box(PIPE, XL+REACH+.0905, XL+REACH+.093, -150.15, -149.35, HEAD+.18, HEAD+.42)
    for a, b in H.N_QUADS:
        exit_sign(P, 'x', YN-.031, -1, (a+b)/2, ZT+2.55)
    room(P, 'SG_2F_羽毛球馆_喷口大屏与音箱', (47, -150, 7), '一圈三个一组的喷口、北墙大屏、线阵音箱、包柱上的小音箱、西边风道上的计时牌都按照片', '大屏 8.9 × 5.0 m、位置误差约 1 m；喷口组数、音箱数量为估读；画面不做', f'{N.SUMMER}；{G2}；{N.ARCH}')

    D = Build()
    for a, b in H.N_QUADS:
        odoor(D, 'x', YN-.031, C.YK+.061, a, b, ZT, 4, -1)
    from canteen_0_2_0 import door
    for a, b in H.N_SINGLES:
        door(D, 'x', YN-.031, C.YK+.061, a, b, ZT, 1)
    room(D, 'SG_2F_羽毛球馆_门', (47, -133, 4), '两樘四扇门和两间电间的门按二层平面，四扇门往馆内开见 2026-09 照片', '电间的门关着，里面没有做', f'{N.PLAN}；{N.CLUBS}')

    B = Build()
    hoop(B)
    m = N.asset('场馆_篮球架', B)
    cx = (H.BASKET[0]+H.BASKET[1])/2
    note = dict(sure='绿色移动篮球架，照片清楚；南边一副的位置由 2026-05 照片反算', unknown='尺寸按标准篮球架', source=f'{N.SUMMER}；{G2}')
    N.place(m, 'SG_2F_羽毛球馆_篮球架_南', *H.HOOP_S, ZT, 0., **note)
    N.place(m, 'SG_2F_羽毛球馆_篮球架_北', cx, H.BASKET[3], ZT, pi, **note)
    ms = {}
    for key, mat in (('橙', ORANGE), ('蓝', SEATB)):
        B = Build()
        net(mat)(B)
        ms[key] = N.asset(f'场馆_羽毛球网_{key}', B)
    i = 0
    col = N.group('SG_2F_羽毛球馆_球网')
    for x in H.COURT_X:
        for y in H.COURT_NET:
            i += 1
            N.place(ms['橙' if x > 47 else '蓝'], f'SG_2F_羽毛球馆_羽毛球网_{i}', x+H.COURT[0]/2, y, ZT+.006, 0., '东边一片橙色网柱、西边两片蓝色网柱，见 2026-05 照片', '南边一排的颜色和位置为推定', N.SUMMER, col)
    col = N.group('SG_2F_羽毛球馆_看台')
    for i, (side, a, b) in enumerate(H.STANDS, 1):
        B = Build()
        stand(b-a)(B)
        m = N.asset(f'场馆_伸缩看台_{i}', B)
        x, t = (XL+REACH+.08, -pi/2) if side == 'W' else (XR-REACH-.08, pi/2)
        N.place(m, f'SG_2F_羽毛球馆_看台_{i}', x, (a+b)/2, ZT, t, '东西两面窗前各两段蓝色伸缩看台，中间有缺口，范围由 2026-05 照片反算', '五排、座椅间距 0.5 m 为估读；做成拉开一半的样子', N.SUMMER, col)
    log['羽毛球场'] = len(H.COURT_X)*len(H.COURT_NET)


# ---------------------------------------------------------------- 门厅
def lobby(log):
    P = Build()                                               # 连接体：与 0.1.0 相同，只在天窗下开洞
    F = Face(P, 'y', 29.55, -1)
    a, b = C.YK, C.YS2
    gate = (-131.45, -127.15, C.DS, 6.10)
    K.layer(F, PALE, a+.01, C.YS, 6.10, C.LOBBY, [], -W, 0)
    K.layer(F, PALE, C.YS, b, 6.10, 7.90, [], -W, 0)
    K.layer(F, PALE, a+.01, b, C.DS-.3, 6.10, [gate], -W, 0)
    glaze(F, *gate, 6, [5.45], set_=.10, doors=(1, 2, 3, 4), head=5.45)
    F.box(RED, gate[0]-.2, gate[1]+.2, 0, 1.0, 6.10, 6.24)
    Face(P, 'x', C.YS2, -1).box(PLASTER, 29.55, C.X['7'], -W, 0, -.3, 7.90)
    clad(Face(P, 'y', C.X['7'], 1), a+.01, C.YS, [17.0, 12.70, 9.0, 5.1, -.3], {})
    x0, x1, y0, y1 = H.SKYL
    well = (x0+.1, x1-.1, y0+.1, y1-.1)
    for q in rects([(29.86, 55.19, a+.012, C.YS-.002)], [well]):
        P.box(MEMB, *q, C.LOBBY-.25, C.LOBBY)
    for q in rects([(x0, x1, y0, y1)], [well]):
        P.box(DARK, *q, C.LOBBY, C.LOBBY+.35)
    P.box(GLASS, *well, C.LOBBY+.35, C.LOBBY+.37)
    for u in cuts(x0, x1, 1.6)[1:-1]:
        P.box(DARK, u-.03, u+.03, y0+.1, y1-.1, C.LOBBY+.37, C.LOBBY+.40)
    P.box(WHITE, 55.2, C.X['7']-W, a+.01, C.YS-.01, C.LOBBY-.25, 17.0)
    make(P, 'SG_外立面_门厅连接体', 'SG_外立面', (47, -130.5, 8), '平面位置和西门按二层平面；东端高起的一块和天窗的范围由全景和卫星影像估读；天窗透到门厅里，约 2022 年照片清楚', '屋顶标高、东面墙和天窗的做法为推定（用户 2026-12-26 同意）', f'{N.PLAN}；{K.SOUTH}；{K.SAT}；{N.ARCH}')

    X0, X1, YA, YC = H.LX0, H.LX1, H.LYN, H.LYS
    P = Build()                                               # 深蓝和黄色墙板
    quads = [hole(a, b, ZT) for a, b in H.N_QUADS+H.N_SINGLES]
    skin(P, NAVY, 'x', YA, -1, X0+.001, X1, ZT+.0005, H.HIGH+.05, t=.04, d=.001)
    skin(P, NAVY, 'x', YC, 1, X0+.001, X1, ZT+.0005, H.HIGH+.05, quads, t=.04, d=.001)
    lift = lambda pts: [(x, ZT+.10+z*(H.HIGH-ZT-.10)/5.30) for x, z in pts]
    for pts, y, s in ((H.YELLOW_N, YA-.0415, -1), *((q, YC+.0415, 1) for q in H.YELLOW_S)):
        r = lift(pts)
        P.solid(YELLOW, [(x, y, z) for x, z in r], [(x, y+s*.004, z) for x, z in r])
    for y, s in ((YA, -1), (YC, 1)):                          # 板缝
        F = Face(P, 'x', y, s)
        for x in cuts(X0, X1, 2.35)[1:-1]:
            if s < 0 or not any(p-.03 < x < q+.03 for p, q in H.N_QUADS+H.N_SINGLES):
                F.box(DARK, x-.004, x+.004, .0415, .047, ZT+.104, H.HIGH+.04)
    marks = [X0+.01]+[v for a, b in sorted(H.N_QUADS+H.N_SINGLES) for v in (a-.02, b+.02)]+[X1-.01]
    for p, q in zip(marks[::2], marks[1::2]):
        Face(P, 'x', YC, 1).box(DARK, p, q, .0475, .055, ZT+.001, ZT+.099)
    Face(P, 'x', YA, -1).box(DARK, X0+.01, X1-.01, .0475, .055, ZT+.001, ZT+.099)
    for x in (31.2, 45.0):
        exit_sign(P, 'x', YA-.047, -1, x, ZT+.45)
    room(P, 'SG_2F_门厅_墙板', (40, -129.5, 6), '深蓝墙板上斜着穿过黄色折带，约 2022 年照片清楚，折带的转折点由照片估读', '没有更新的照片，现在是否还是这样不确定', N.ARCH)

    P = Build()                                               # 黄色的端墙：门洞、横缝窗、斜的楼梯口
    zf = ZT
    top = H.HIGH+.05
    yn, ys = YA-.002, YC+.002
    y1, y2, y3 = -127.55, -129.95, -131.45                    # 门洞南边、斜口的两个折点
    bar = lambda a, b, lo, hi: P.box(YELLOW, X1, X1+.20, min(a, b), max(a, b), lo, hi)
    bar(yn-.02, y1, zf+4.05, top)                             # 门上：横缝窗上下
    bar(yn-.02, y1, zf+2.10, zf+3.25)
    P.box(YELLOW, X1, X1+.20, yn-.02, yn, zf+.0005, top)
    bar(ys, y1-.0005, zf+3.20, top)
    bar(ys, y3-.0005, zf+.0005, zf+3.1995)
    quad = lambda ya, yb, a0, b0, a1, b1: P.solid(YELLOW, [(X1, ya, a0), (X1, yb, b0), (X1, yb, b1), (X1, ya, a1)], [(X1+.20, ya, a0), (X1+.20, yb, b0), (X1+.20, yb, b1), (X1+.20, ya, a1)])
    quad(y1-.0005, y2, zf+.0005, zf+.0005, zf+.95, zf+2.05)   # 斜口下面
    quad(y1-.0005, y2, zf+2.05, zf+3.10, zf+3.1995, zf+3.1995)
    bar(y2-.0005, y3, zf+.0005, zf+2.05)
    bar(y2-.0005, y3, zf+3.10, zf+3.1995)
    room(P, 'SG_2F_门厅_黄色端墙', (51, -129.5, 5), '东端黄色墙上有门洞、横缝窗和斜的楼梯口，约 2022 年照片清楚', '尺寸由照片估读', N.ARCH)

    P = Build()                                               # 端墙后面的楼梯，绿色墙面
    q = H.STAIR_L
    xa, xb = q['x']
    xc, xd = q['x2']
    n, r, t, y0 = q['n'], q['rise'], q['tread'], q['y0']
    ye = y0-t*(n-1)
    mid, up = zf+r*n, zf+2*r*n
    for i in range(n-1):
        P.box(STONE, xa, xb, y0-t*(i+1)+.0005, y0-t*i-.0005, zf+.0005 if i == 0 else zf+r*(i+1)-.20, zf+r*(i+1))
        P.box(STONE, xc, xd, ye+t*i+.0005, ye+t*(i+1)-.0005, mid+r*(i+1)-.20, mid+r*(i+1))
    P.box(STONE, xa, xd, ys+.045, ye-.0005, mid-.20, mid)
    P.box(CONCRETE, xa, 55.18, y0+.0005, yn-.045, up-.22, up-.021)
    P.box(N.TILE, xa, 55.18, y0+.0005, yn-.045, up-.0205, up)
    P.box(PLASTER, xb+.0005, xc-.0005, ye, y0, zf+.0005, mid+.95)           # 两跑之间的矮墙
    from admin_0_1_0 import along, flat, guard
    from stream_v6_9_3 import chain
    g1, g2 = chain(sorted([(y0, zf+r), (ye, mid)])), chain(sorted([(ye, mid+r), (y0, up)]))
    guard(P, [(xa+.06, y0-.10), (xa+.06, ye+.06)], along(g1, 1), dz=-.06, top=1.0)
    guard(P, [(xd-.06, ye+.06), (xd-.06, y0-.10)], along(g2, 1), dz=-.06, top=1.0)
    guard(P, [(xa+.05, y0+.05), (xc-.05, y0+.05)], along(flat(up), 0), dz=0, top=1.10)
    guard(P, [(xd+.05, y0+.05), (55.10, y0+.05)], along(flat(up), 0), dz=0, top=1.10)
    low, high = (-127.35, -126.40, zf-.05, zf+2.16), (-127.35, -126.40, up-.05, up+2.16)
    wall(P, 'y', 55.20, 55.40, ys+.001, yn-.001, zf-.03, top, [low, high])
    skin(P, TEAL, 'x', YA, -1, X1+.202, 55.198, zf+.0005, top, t=.04, d=.001)
    skin(P, TEAL, 'x', YC, 1, X1+.202, 55.198, zf+.0005, top, t=.04, d=.001)
    skin(P, TEAL, 'y', 55.20, -1, ys+.042, yn-.042, zf+.0005, top, [low, high], t=.012, d=.001)
    from canteen_0_2_0 import door
    for z in (zf, up):
        door(P, 'y', 55.187, 55.40, -127.35, -126.40, z, 1)
    room(P, 'SG_2F_门厅_端墙后楼梯', (53, -129.5, 5), '黄墙后面是上女更衣室（6.000）的楼梯，位置按二层平面，绿色墙面见约 2022 年照片', '踏步和栏杆样式为推定；更衣室的门关着，里面留到下一版', f'{N.PLAN}；{N.ARCH}')

    P = Build()                                               # 地面、吊顶、灯
    P.box(TERRAZZO, X0+.001, 55.198, YC+.0005, YA-.001, FC-.0195, ZT)
    P.box(WHITEP, X0+.001, H.LOW_X, YC+.0415, YA-.0415, H.LOW, H.LOW+.02)
    P.box(PLASTER, H.LOW_X-.10, H.LOW_X, YC+.0415, YA-.0415, H.LOW+.0205, C.LOBBY-.26)
    P.box(WHITEP, H.LOW_X+.0005, 55.198, H.SLOT_Y, YA-.0415, H.HIGH, H.HIGH+.02)
    P.box(PLASTER, H.LOW_X+.0005, X1+.20, H.SLOT_Y+.0005, H.SLOT_Y+.10, H.HIGH+.0205, C.LOBBY-.26)
    P.box(PLASTER, X1, X1+.20, YC+.002, H.SLOT_Y, top+.0005, C.LOBBY-.26)
    P.box(WHITEP, X1+.2005, 55.198, YC+.0415, H.SLOT_Y-.0005, H.HIGH, H.HIGH+.02)
    skin(P, NAVY, 'x', YC, 1, H.LOW_X+.001, X1-.001, top+.0005, C.LOBBY-.27, t=.04, d=.001)
    for x in cuts(X0, H.LOW_X, 1.0)[1:-1]:                    # 低吊顶的板缝
        P.box(DARK, x-.003, x+.003, YC+.05, YA-.05, H.LOW-.001, H.LOW-.0002)
    for x in (31.6, 34.6):
        for y in (-127.8, -129.5, -131.2):
            P.box(LAMP, x-.29, x+.29, y-.29, y+.29, H.LOW-.010, H.LOW-.0015)
    for x in (39.0, 41.6, 44.2, 46.8, 49.4, 53.6):
        for y in (-127.0, -128.5):
            round_(P, LAMP, x, y, .11, H.HIGH-.010, H.HIGH-.0005, 16)
    for y in (-128.8, -131.6):                                # 端墙后楼梯的灯
        round_(P, LAMP, 53.6, y, .17, H.HIGH-.012, H.HIGH-.0005, 20)
    for x in (46.2, 47.2, 48.2):
        P.box(SCREEN, x-.35, x+.35, -127.95, -127.55, H.HIGH-.008, H.HIGH-.0005)
    room(P, 'SG_2F_门厅_地面吊顶与灯', (42, -129.5, 5), '灰白水磨石地面，西边低吊顶、里面高吊顶，沿南墙一条天窗槽，约 2022 年照片清楚', '吊顶高 4.1 m 和 5.3 m、灯位由照片估读', N.ARCH)
