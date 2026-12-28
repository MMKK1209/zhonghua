"""食堂 0.3.0 · 三层风雨操场。由 canteen_0_3_0.py 调用，数据在 canteen_halls_0_3_0.py。"""
from math import cos, pi, sin

import bpy

import canteen_0_3_0 as N
import canteen_halls_0_3_0 as H
import canteen_plan as C
from admin_0_1_0 import Face
from canteen_0_1_0 import DARK, GLASS, PLASTER, STEEL, WHITE, glaze
from canteen_halls_0_3_0 import BEAM_Z, DOOR_H, F3, F4, FASCIA, HX0, HX1, HYN, HYS, WOOD_TOP
from canteen_0_3_0 import (GREY, HOOP, LAMP, LINEB, LINEW, NET, PADN, PIPE, SCREEN, SEATB, SPRAY, TANB, WHITEP, WOODF, WOODP, disc, exit_sign, hole, line, nozzle, odoor, room, round_, skin, wall)
from stream_v6_9_2 import Build, cuts

Y = H.GRID
BAYS = 'WVUTSR'                                               # 有完整壁柱的六道轴线
RINGS = [(cos(2*pi*i/20), sin(2*pi*i/20)) for i in range(20)]
TOP = 20.03                                                   # 南北墙顶、箱梁盖，屋面板底是 20.05


def shell(log):
    E, W = H.EAST_P, H.WEST_P
    P = Build()                                               # 三面墙
    wall(P, 'y', C.XM, HX0, C.YS+.30, -61.2, F3-.019, 20.1, [(-68.0, -61.2, F3-1, 12.30), (-68.0, -61.2, F4-.02, 17.50), (*H.HALLWAY, F3-1, 12.30)])
    doors_n = [hole(a, b, F3, DOOR_H+.06) for a, b in H.N_DOORS]
    doors_s = [hole(a, b, F3, DOOR_H+.06) for a, b in H.S_DOORS]
    wins = [(a, b, *H.N_WIN_Z) for a, b in H.N_WIN]
    wall(P, 'x', HYN, -68.0, HX0, HX1, F3-.019, TOP, doors_n+wins)
    wall(P, 'x', -118.65, HYS, HX0, HX1, F3-.019, TOP, doors_s)
    P.box(PLASTER, HX0+.001, HX1-.001, HYN+.001, -67.07, TOP+.001, 20.048)       # 北墙顶到天窗下沿
    room(P, 'SG_3F_风雨操场_墙体', (56, -93, 14), '南墙、北墙的位置由 2025-04 和约 2022 年照片反算，两张互相吻合；北墙三扇高窗和两扇门的位置同上；南墙两樘门见 2025-04、2026-09 照片',
         '北墙装修后的样子没有照片（用户同意按“木墙板、保留高窗和门”做）', f'{N.LESSON}；{N.ARCH}；{N.SAID}')

    P = Build()                                               # 天花：箱梁、斜顶、天窗里的钢桁架
    for k in 'WVUTSRQ':
        g = Y[k]
        y0, y1 = max(g+H.BAND[0], HYS+.032), g+H.BAND[1]
        P.box(TANB, HX0+.001, HX1-.001, y0+.004, y1-.004, BEAM_Z, BEAM_Z+.012)
        P.box(PLASTER, HX0+.001, HX1-.001, y0, y1, BEAM_Z+.0125, TOP)
    rows = 'XWVUTSRQ'
    T = Build()
    for a, b in zip(rows, rows[1:]):
        a, b = Y[a], Y[b]
        f = lambda y, a=a, b=b: 20.45+(y-(b+.95))/((a-.58)-(b+.95))*1.40-.18      # 屋面板底，与 0.1.0 相同
        P.box(PLASTER, HX0+.001, HX1-.001, b+2.62, b+2.65, TOP+.001, f(b+2.62)-.022)
        P.slab(PLASTER, [(HX0+.001, b+2.60), (HX1-.001, b+2.60), (HX1-.001, a-.61), (HX0+.001, a-.61)], lambda x, y, f=f: f(y)-.021, lambda x, y, f=f: f(y)-.002)
    for k in 'XWVUTSR':
        g = Y[k]
        P.box(PLASTER, HX0+.001, HX1-.001, g-.625, g+.72, 21.675, 21.698)
        y = g-.33                                             # 桁架
        T.box(DARK, HX0+.002, HX1-.002, y-.05, y+.05, 20.06, 20.16)
        T.box(DARK, HX0+.002, HX1-.002, y-.05, y+.05, 21.56, 21.66)
        xs = cuts(HX0+.06, HX1-.06, 3.0)
        for i, x in enumerate(xs):
            T.box(DARK, x-.04, x+.04, y-.04, y+.04, 20.161, 21.559)
        for i, (u, v) in enumerate(zip(xs, xs[1:])):
            p, q = ((u+.07, 20.18), (v-.07, 21.54)) if i % 2 else ((u+.07, 21.54), (v-.07, 20.18))
            T.tube(DARK, [(p[0], y, p[1]), (q[0], y, q[1])], .035, 6)
    room(P, 'SG_3F_风雨操场_箱梁与斜顶', (56, -93, 19), '箱梁宽 2.8 m、中距 7.2 m、底高 8.92 m，由 2025-04 照片反算，和东侧窗的位置咬合', '箱梁两侧和斜顶刷白、底面浅棕按照片；斜顶坡度随 0.1.0 的屋面', f'{N.LESSON}；{N.ARCH}')
    room(T, 'SG_3F_风雨操场_天窗桁架', (56, -93, 21), '天窗里有深色钢桁架，2022 年照片清楚', '杆件尺寸和分格为推定', N.ARCH)

    P, S = Build(), Build()                                   # 东西墙：壁柱、风道、凹进去的墙面
    for k in BAYS:
        g = Y[k]
        for Q, x0, x1 in ((E, E['front'], HX1-.035), (W, HX0+.035, W['front'])):
            S.box(SPRAY, x0, x1, g+Q['up'][0], g+Q['up'][1], FASCIA[1]+.001, BEAM_Z-.002)
            P.box(WOODP, x0, x1, g+Q['low'][0], g+Q['low'][1], F3+.001, FASCIA[0]-.001)
            u, v = (x0-.003, x0+.05) if Q is E else (x1-.05, x1+.003)
            P.box(DARK, u, v, g+Q['low'][0]+.01, g+Q['low'][1]-.01, H.SEAM_H, H.SEAM_H+.025)
            for y in Q['low']:
                P.box(DARK, u, v, g+y-.012, g+y+.012, F3+.0015, FASCIA[0]-.0015)
    y0, y1 = HYS+.032, HYN-.032
    P.box(WOODP, E['fascia'], HX1-.034, y0, y1, *FASCIA)
    P.box(WOODP, HX0+.034, W['fascia'], y0, y1, *FASCIA)
    P.box(DARK, E['fascia']-.006, E['fascia']+.05, y0+.001, y1-.001, FASCIA[1]+.0002, FASCIA[1]+.03)
    P.box(DARK, W['fascia']-.05, W['fascia']+.006, y0+.001, y1-.001, FASCIA[1]+.0002, FASCIA[1]+.03)
    low = [(Y[k]-1.30, Y[k]-.10, F3+.95, FASCIA[0]-.05) for k in 'XWVUTSR']
    up = [(Y[k]-1.30, Y[k]-.10, FASCIA[1]+.05, 16.75) for k in 'XWVUTSR']
    skin(P, WOODP, 'y', HX1, -1, y0, y1, F3+.001, FASCIA[0]-.001, low, d=.001)
    skin(S, SPRAY, 'y', HX1, -1, y0, y1, FASCIA[1]+.001, BEAM_Z-.002, up, d=.001)
    skin(P, WOODP, 'y', HX0, 1, y0, y1, F3+.001, FASCIA[0]-.001, d=.001)
    skin(S, SPRAY, 'y', HX0, 1, y0, y1, FASCIA[1]+.001, BEAM_Z-.002, d=.001)
    F, B = Face(P, 'y', HX1, -1), Face(P, 'y', HX0, 1)
    for k in 'XWVUTSR':
        g = Y[k]
        a, b = g-4.55, g                                      # 凹处
        a = max(a, y0+.001)
        for D in (F, B):
            D.box(DARK, a+.02, min(b, y1)-.02, .0315, .036, H.SEAM_H, H.SEAM_H+.025)
        for x0, x1 in ((73.42, HX1-.036), (HX0+.036, 38.30)):
            S.box(SPRAY, x0, x1, a+.001, min(b, y1)-.001, 16.75, BEAM_Z-.002)
        for z0, z1, bars in ((*low[0][2:], (F3+2.25,)), (*up[0][2:], cuts(up[0][2], up[0][3], 1.5)[1:-1])):     # 窗框
            s0, s1 = g-1.30, g-.10
            for q in ((s0, s0+.05, z0, z1), (s1-.05, s1, z0, z1), (s0+.05, s1-.05, z0, z0+.05), (s0+.05, s1-.05, z1-.05, z1), *((s0+.05, s1-.05, h-.025, h+.025) for h in bars)):
                F.box(DARK, q[0], q[1], -.03, .034, q[2], q[3])
    room(P, 'SG_3F_风雨操场_东西木墙板', (56, -93, 11), '壁柱、凹处、风道的位置和高度由 2025-04 照片反算，误差约 0.1 m；东侧七个窗与外面的凸窗对齐', '西墙比东墙浅，照片里只看到南半段，北半段照推', f'{N.LESSON}；{N.SUMMER}')
    skin(S, SPRAY, 'x', HYS, 1, HX0+.001, HX1-.001, WOOD_TOP+.031, TOP-.01, d=.001)
    skin(S, SPRAY, 'x', HYN, -1, HX0+.001, HX1-.001, WOOD_TOP+.031, TOP-.01, wins, d=.001)
    G = Face(S, 'x', HYS, 1)
    for x in H.S_COLS:
        G.box(SPRAY, x-.33, x+.33, .0315, .26, WOOD_TOP+.031, BEAM_Z-.002)
    room(S, 'SG_3F_风雨操场_喷涂墙面', (56, -93, 16), '木墙板以上是粗糙的浅灰喷涂面，照片清楚', '北墙为推定；凹处上部的横梁高度为估读', N.LESSON)

    P, D = Build(), Build()                                   # 南北木墙板、门、高窗
    skin(P, WOODP, 'x', HYS, 1, HX0+.001, HX1-.001, F3+.001, WOOD_TOP, doors_s, d=.001)
    skin(P, WOODP, 'x', HYN, -1, HX0+.001, HX1-.001, F3+.001, WOOD_TOP, doors_n, d=.001)
    for plane, out, ds, seams in ((HYS, 1, H.S_DOORS, H.S_SEAMS), (HYN, -1, H.N_DOORS, H.S_SEAMS)):
        F = Face(P, 'x', plane, out)
        F.box(DARK, HX0+.04, HX1-.04, .001, .036, WOOD_TOP+.0005, WOOD_TOP+.03)
        F.box(DARK, 39.12, 72.27, .0315, .034, H.SEAM_H, H.SEAM_H+.025)
        for x in seams:
            if not any(a-.05 < x < b+.05 for a, b in ds):
                F.box(DARK, x-.012, x+.012, .0315, .0345, F3+.10, H.SEAM_H-.001)
            F.box(DARK, x-.012, x+.012, .0315, .0345, H.SEAM_H+.026, WOOD_TOP-.001)
        marks = [HX0+1.3]+[v for a, b in ds for v in (a-.02, b+.02)]+[HX1-1.85]
        for a, b in zip(marks[::2], marks[1::2]):             # 踢脚
            F.box(DARK, a, b, .0315, .040, F3+.001, F3+.095)
    for a, b in H.S_DOORS:
        odoor(D, 'x', -118.65, HYS+.031, a, b, F3, 4, -1, DOOR_H)
        exit_sign(P, 'x', HYS+.031, 1, (a+b)/2-1.0, F3+2.53)
    for a, b in H.N_DOORS:
        odoor(D, 'x', HYN-.031, -68.0, a, b, F3, 2, 1, DOOR_H)
        exit_sign(P, 'x', HYN-.031, -1, (a+b)/2, F3+2.53)
    F = Face(P, 'x', HYN, -1)
    for a, b, c, d in wins:
        glaze(F, a, b, c, d, 2, [c+1.0], set_=.05)
    room(P, 'SG_3F_风雨操场_南北木墙板与高窗', (56, -93, 11), '南墙的木板高 4.36 m、横缝和竖缝由 2025-04 照片反算；北墙高窗由约 2022 年照片反算，窗台离四层地面约 0.95 m', '北墙的木板照南墙推定', f'{N.LESSON}；{N.ARCH}；{N.SAID}')
    room(D, 'SG_3F_风雨操场_门', (56, -93, 10), '南墙两樘四扇门按照片，开着；北墙两樘双扇门的位置由约 2022 年照片反算', '北墙的门扇样式为推定', f'{N.LESSON}；{N.ARCH}')


def floor(log):
    z = F3
    P = Build()
    P.box(WOODF, HX0+.001, HX1-.001, HYS+.001, HYN-.001, z-.0195, z)
    for a, b in H.S_DOORS:
        P.box(WOODF, a, b, -118.649, HYS, z-.0195, z)
    for a, b in H.N_DOORS:
        P.box(WOODF, a, b, HYN, -68.001, z-.0195, z)
    room(P, 'SG_3F_风雨操场_木地板', (56, -93, z), '浅色条木地板，东西向铺，照片清楚', '条宽为估计', N.LESSON)
    P = Build()
    t = z+.0005
    y0, ym, y1 = H.TENNIS_Y
    for x0, x1 in H.TENNIS:                                   # 网球：用户 2026-12-28 定只画线，不做网
        w = .05
        P.box(LINEB, x0, x1, y1-.10, y1, t, t+.002)
        P.box(LINEB, x0, x1, y0, y0+.10, t, t+.002)
        for x in (x0, x1-w, x0+1.372, x1-1.372-w):
            P.box(LINEB, x, x+w, y0+.10, y1-.10, t, t+.002)
        c = (x0+x1)/2
        for s in (-1, 1):
            v = ym+s*6.40
            P.box(LINEB, x0+1.372+w, x1-1.372-w, v-w/2, v+w/2, t, t+.002)
        P.box(LINEB, c-w/2, c+w/2, ym-6.40+w/2, ym+6.40-w/2, t, t+.002)
    x0, x1, y0, y1 = H.VOLLEY
    t2 = t+.0015
    N.frame_lines(P, N.LINEB, x0, x1, y0, y1, t2)
    m = (y0+y1)/2
    for y in (m-3, m, m+3):
        P.box(LINEB, x0+.05, x1-.05, y-.025, y+.025, t2, t2+.003)
    B = Build()
    for a in H.BASKET_H:
        N.basketball(B, LINEW, *a, t+.003, 'x')
    room(P, 'SG_3F_风雨操场_网球和排球场线', (56, -93, z), '两片网球场线与标准尺寸相符，位置由 2025-04 照片反算；用户 2026-12-28 定网球网不做、只留标线', '排球场的准确位置为推定，照片只看到网和一个角', f'{N.LESSON}；{N.CLUBS}；{N.SAID}')
    room(B, 'SG_3F_风雨操场_篮球场线', (56, -93, z), '地上另有白色篮球线，照片里看得到几段弧线和直线', '两块横向球场的位置由看得到的一条横线推定', f'{N.LESSON}；{N.ARCH}')


def volleyball(P):
    """球网和两根带护套的柱子。网在 y = 0，两柱在 x = ±5.0。"""
    for s in (-1, 1):
        x = s*5.0
        round_(P, PADN, x, 0, .11, .02, 1.95)
        round_(P, STEEL, x, 0, .045, 1.9505, 2.55)
        P.box(DARK, x-.35, x+.35, -.45, .45, .0005, .0195)
        P.solid(PADN, [(x+s*.12, -.30, .02), (x+s*.12, .30, .02), (x+s*.95, .30, .02), (x+s*.95, -.30, .02)], [(x+s*.12, -.20, 1.55), (x+s*.12, .20, 1.55), (x+s*.30, .20, 1.55), (x+s*.30, -.20, 1.55)])
    P.box(NET, -4.75, 4.75, -.004, .004, 1.50, 2.37)
    P.box(LINEW, -4.75, 4.75, -.012, .012, 2.371, 2.43)
    P.box(LINEW, -4.75, 4.75, -.010, .010, 1.44, 1.499)
    for s in (-1, 1):
        P.tube(STEEL, [(s*4.75, 0, 2.40), (s*4.96, 0, 2.40)], .006, 6)
        P.tube(STEEL, [(s*4.75, 0, 1.47), (s*4.89, 0, 1.47)], .006, 6)
        P.tube(PIPE, [(s*4.5, .02, 1.45), (s*4.5, .02, 3.23)], .006, 6)


def bench(P, w=2.6):
    """凹处里的蓝色三级小看台，靠墙一边是 y = 0。"""
    for i in range(3):
        d = .30*(i+1)
        P.box(SEATB, -w/2, w/2, .905-d, .905-d+.299, .001, .23*(i+1))
        P.box(GREY, -w/2+.02, w/2-.02, .915-d, .905-d+.28, .23*(i+1)+.0005, .23*(i+1)+.012)


def fittings(log):
    P = Build()                                               # 大屏、音箱、喷口、回风口
    F = Face(P, 'x', HYS, 1)
    a, b, c, d = H.SCREEN
    F.box(DARK, a-.06, b+.06, .27, .36, c-.06, d+.06)
    F.box(SCREEN, a, b, .3605, .37, c, d)
    for x in (a+1.0, (a+b)/2, b-1.0):
        F.box(DARK, x-.05, x+.05, .0365, .2695, c+.4, d-.3)
    for x in H.S_SPEAKERS:                                    # 线阵音箱，挂在支架上
        for i in range(5):
            z = F3+4.45+.36*i
            F.box(SCREEN, x-.40, x+.40, .42, .88, z, z+.345)
        for q in (x-.36, x+.32):
            F.box(DARK, q, q+.04, .264, .86, F3+6.50, F3+6.54)
            F.box(DARK, q, q+.04, .60, .64, F3+6.23, F3+6.4995)
    for x in H.S_TRIO:
        nozzle(P, (x, HYS+.031, F3+1.95), (0, 1), .34)
        F.box(WHITEP, x-.38, x+.38, .0315, .05, F3+1.12, F3+1.30)
        F.box(GREY, x-.35, x+.35, .0505, .053, F3+1.14, F3+1.28)
        F.box(WHITEP, x-.75, x+.75, .0315, .055, F3+.16, F3+.48)
        F.box(GREY, x-.70, x+.70, .0555, .058, F3+.20, F3+.44)
    n = 0
    for k in 'XWVUTSR':
        for off in H.NOZZLE+((-5.96,) if k == 'R' else ()):
            y = Y[k]+off
            nozzle(P, (H.EAST_P['fascia'], y, H.NOZZLE_Z), (-1, 0))
            nozzle(P, (H.WEST_P['fascia'], y, H.NOZZLE_Z), (1, 0))
            n += 2
    log['风雨操场喷口组'] = n
    for k in 'VTR':                                           # 凹处的壁挂音箱
        y = Y[k]-2.4
        P.box(SCREEN, 73.70, 74.02, y-.19, y+.19, F3+2.62, F3+3.22)
        P.box(DARK, 74.0205, HX1-.032, y-.04, y+.04, F3+2.85, F3+2.98)
    for x, y, out in ((H.EAST_P['front'], Y['T']+.35, -1), (H.WEST_P['front'], Y['T']+.35, 1), (H.EAST_P['front'], Y['V']+.35, -1), (H.WEST_P['front'], Y['V']+.35, 1)):
        E = Face(P, 'y', x, out)                              # 消火栓箱
        E.box(PIPE, y-.35, y+.35, .004, .20, F3+.12, F3+1.92)
        E.box(WHITEP, y-.31, y+.31, .2005, .208, F3+1.05, F3+1.86)
        E.box(SCREEN, y-.31, y+.31, .2005, .206, F3+.18, F3+.98)
    room(P, 'SG_3F_风雨操场_大屏音箱与风口', (56, -93, 13), '大屏 8.0 × 4.7 m、两组线阵音箱、喷口的位置由 2025-04 照片反算', '消火栓和壁挂音箱的数量、回风口尺寸为估读；屏幕画面不做', f'{N.LESSON}；{N.SUMMER}')

    P = Build()                                               # 灯和天花风口
    k = 0
    for q in 'WVUTSR':
        y = Y[q]+1.25
        for x in H.LAMP_X:
            round_(P, SCREEN, x, y, .07, BEAM_Z-.16, BEAM_Z-.0005, 12)
            P.solid(GREY, [(x+.20*c, y+.20*s, BEAM_Z-.30) for c, s in RINGS], [(x+.09*c, y+.09*s, BEAM_Z-.1605) for c, s in RINGS])
            round_(P, LAMP, x, y, .17, BEAM_Z-.315, BEAM_Z-.3005, len(RINGS))
            k += 1
        for x in ((45.2, 58.9) if q in 'WUS' else (52.0, 65.7)):
            P.box(SCREEN, x-.35, x+.35, y-.22, y+.22, BEAM_Z-.006, BEAM_Z-.0005)
    room(P, 'SG_3F_风雨操场_灯', (56, -93, BEAM_Z), '每道箱梁一排深罩灯，灯距 6.8 m 由两张照片反算', '灯具样式按轮廓', f'{N.LESSON}；{N.ARCH}')
    log['风雨操场灯'] = k

    P = Build()                                               # 东南角玻璃间
    x0, x1, y0, y1 = H.BOOTH
    zt = F3+2.55
    post = .05
    ys = cuts(y0, y1, 1.0)
    for y in ys:
        u, v = (y, y+post) if y == y0 else (y-post, y) if y == y1 else (y-post/2, y+post/2)
        P.box(WHITE, x0, x0+post, u, v, F3+.001, zt)
    xs = cuts(x0, x1, 1.05)
    for y, s in ((y0, 1), (y1, -1)):
        for x in xs[1:]:
            u, v = sorted((y, y+s*post))
            P.box(WHITE, x-post-.03, x-.03, u, v, F3+.001, zt)
    for z in (F3+.001, F3+1.05, F3+2.05, zt-.05):
        for u, v in zip(ys, ys[1:]):
            if z < F3+2 and u == ys[1]:                       # 门的一格
                continue
            P.box(WHITE, x0+.002, x0+post-.002, u+(post if u == y0 else post/2), v-(post if v == y1 else post/2), z, z+.05)
        for y, s in ((y0, 1), (y1, -1)):
            for i, (u, v) in enumerate(zip(xs, xs[1:])):
                p, q = sorted((y+s*.002, y+s*(post-.002)))
                P.box(WHITE, u+(post if i == 0 else -.03), v-post-.03, p, q, z, z+.05)
    for z0, z1 in ((F3+.0515, F3+1.0495), (F3+1.1005, F3+2.0495), (F3+2.1005, zt-.0505)):
        for u, v in zip(ys, ys[1:]):
            P.box(GLASS, x0+.02, x0+.03, u+(post if u == y0 else post/2), v-(post if v == y1 else post/2), z0 if not (u == ys[1] and z0 < F3+1) else z0+.0, z1)
        for y, s in ((y0, 1), (y1, -1)):
            for i, (u, v) in enumerate(zip(xs, xs[1:])):
                p, q = sorted((y+s*.02, y+s*.03))
                P.box(GLASS, u+(post if i == 0 else -.03), v-post-.03, p, q, z0, z1)
    roof = lambda x, y: zt+.01+(x-x0)*.38
    P.slab(NET, [(x0-.05, y0-.03), (x1-.03, y0-.03), (x1-.03, y1+.03), (x0-.05, y1+.03)], roof, lambda x, y: roof(x, y)+.012)
    P.box(STEEL, x0-.04, x0-.0005, ys[1]-.015, ys[1]+.015, F3+.95, F3+1.15)
    room(P, 'SG_3F_风雨操场_玻璃间', (73, -113, 10.5), '东南角凹处有一间白框玻璃小间，顶上是斜的透明板，2025-04 和 2026-05 照片都有', '用途不清楚，分格为估读；门关着', f'{N.LESSON}；{N.SUMMER}')

    B = Build()
    bench(B)
    m = N.asset('场馆_蓝色小看台', B)
    col = N.group('SG_3F_风雨操场_小看台')
    note = dict(sure='东西两侧凹处里都有蓝色三级小看台，照片清楚', unknown='每个凹处一座为推定', source=f'{N.LESSON}；{N.SUMMER}', col=col)
    i = 0
    for k in 'WVUTS':
        y = Y[k]-2.70
        for x, a in ((HX1-.04, pi/2), (HX0+.04, -pi/2)):
            i += 1
            N.place(m, f'SG_3F_风雨操场_小看台_{i:02}', x, y, F3, a, **note)
    B = Build()
    volleyball(B)
    m = N.asset('场馆_排球网', B)
    x0, x1, y0, y1 = H.VOLLEY
    N.place(m, 'SG_3F_风雨操场_排球网', (x0+x1)/2, (y0+y1)/2, F3+.007, 0., '靠大屏一侧有一副排球网，柱子带深蓝护套，照片清楚（用户 2026-12-28 定要做）', '网高按男子 2.43 m；位置为推定', f'{N.LESSON}；{N.CLUBS}')

