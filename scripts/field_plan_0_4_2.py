"""操场平面数据（全校 0.4.2）。没有改的内容沿用 field_plan_0_4_1.py 和 field_plan_0_4_0.py，这里只写变化的部分。

改动：整条跑道往南 1.0 m，外缘补一圈红边和路缘；六片篮球场改成 27.4 x 15.1 m；西侧高杆灯改位置、西北角补一座。
量法（局部坐标，米）：
- 跑道：2025-06-05 的 Esri 影像上红色塑胶南北全长 177.6，正好是直段 79.4 加两个半径 48 再加两边红边 1.1，所以形状不改；
  中心比足球场中心靠南约 0.1，四帧航拍平差同样偏南。0.4.0 按总平面放在 y = -140，现改为 -141，误差约 0.4。
- 篮球场：抖音航拍 dy06 至 dy09 联合平差，场地长 27.4、宽 15.08、间隔 1.2，东端线 x = 13.4，场边矮墙 x = 14.9。北三片只拍到一部分，照南三片。
- 球场灯：东西两列都往西约 1 m 和 2.5 m，立在两片球场的间隔里。
- 高杆灯：西北角由 dy01 单帧反算；西侧由 dy08、dy09 两帧和 cc03、cc04 的方位交会。
"""
from math import atan2, hypot, pi, sqrt                  # noqa: F401

from field_plan_0_4_1 import *          # noqa: F401,F403
import field_plan_0_4_0 as A
import field_plan_0_4_1 as B                              # 放在后面：0.4.1 里的 B 指 0.4.0

CY = -141.0                                               # 0.4.0 是 -140
EDGE, KERB = 1.1, .15                                     # 最外道线以外的红边宽、路缘宽
R_RED = R_OUT+EDGE

# ---- 范围：南边给红边让出，东边到场边矮墙，东南角让出球场一角
_new = {(-50.0, -227.0): [(-57.3, -231.1), (-50.4, -228.8), (-43.2, -226.1)], (-13.0, -213.6): [(-12.8, -214.6)], (13.0, -196.2): [(8.0, -198.16), (13.7, -197.05), (14.9, -195.6)],
        (13.0, -149.1): [(14.9, -149.1)], (13.0, -131.5): [(14.9, -131.5), (14.9, -81.6), (13.0, -81.6)]}
RING = [q for p in B.RING for q in _new.get(p, [p])]
WALL_X = 14.9

# ---- 篮球场
COURT = (-14.0, 13.4, 7.55)
HOOPS_Y = {**A.HOOPS_Y, '南1': -156.75, '南2': -173.0, '南3': -189.25}
LAMPS = [(x, y) for y in (-97.65, -114.05, -164.9, -181.1, -197.7) for x in (-6.05, 7.25)]      # 南边六座的柱脚由 dy06 反算，北边四座照同样的 x

# ---- 跟着跑道走的：起跑区由 dy05 反算，那一帧用跑道弧线定机位；北半圆的场地画在内圈里
START_S, END_LINE, START_LINE, MID_LINE, DIGIT_Y = -213.9, -213.6, -210.9, -200.8, -212.87      # 都比 0.4.1 往南 1.0
VOLLEY = {'东': (-54.8, -72.9), '西': (-74.6, -72.9)}
BADMINTON = {'南': (-65.8, -88.55), '北': (-65.8, -81.1)}
BADMINTON_COURTS = [(-65.8, -88.55), (-65.8, -81.1), (-46.7, -88.55), (-46.7, -81.1)]
SAND = (-98.9, -90.6, -91.0, -87.3)

# ---- 高杆灯
MASTS = {**A.MASTS, '西': (-128.0, -209.3), '西北': (-107.1, -67.7)}

# (-12, -206) 到 (8, -198.16) 是旧边，中间三个是 0.4.1 的分点，照用才不会留 T 形接缝
RED_SE = [(-40.0, -100.0), (-40.0, -205.0), (START_W, -212.0), (START_W, START_S), (START_E, START_S), (START_E, -207.3), (-12.0, -206.0),
          (-5.75, -203.55), (.5, -201.1), (6.75, -198.65), (8.0, -198.16), (13.7, -197.05), (14.9, -195.6),
          (14.9, -81.6), (-14.4, -81.6), (-14.4, -63.0), (-30.0, -63.0)]
START_EDGE = [(START_W, -212.6), (START_W, START_S), (START_E, START_S), (START_E, -207.3)]

# 沿用的函数各读各自模块里的数，这里一并换掉。0.4.0、0.4.1 的脚本不会引用本文件，不受影响
for _m in (A, B):
    for _k in ('CY', 'VOLLEY', 'BADMINTON', 'BADMINTON_COURTS', 'SAND', 'COURT', 'HOOPS_Y', 'LAMPS', 'MASTS', 'RED_SE', 'START_EDGE', 'START_S', 'END_LINE', 'START_LINE', 'MID_LINE', 'DIGIT_Y'):
        if hasattr(_m, _k):
            setattr(_m, _k, globals()[_k])


def ring(r, n=96):
    return A.oval(r, n)


def courts():
    """六片球场：绿色只铺到边线，四周和间隔是红色。"""
    Z = []
    add = lambda m, p: Z.append(('篮球场', m, p, 0.0))
    xw, xe, hw = COURT
    xm = (xw+xe)/2
    c1, r3, e = 1.575, 6.75, hw-.9                            # 三分线：距边线 0.9 的直段加圆弧
    t = sqrt(r3*r3-e*e)
    q = atan2(e, t)
    for y in HOOPS_Y.values():
        add('CC_塑胶_绿', rect(xw, y-hw, xe, y+hw))
        L = frame(xw, y-hw, xe, y+hw)+[bar((xm, y-hw), (xm, y+hw)), arc((xm, y), 1.8, 0, 2*pi, W, 32)]
        add('CC_塑胶_红', disc((xm, y), 1.8, 32))
        for x, s in ((xw, 1), (xe, -1)):
            add('CC_塑胶_红', rect(min(x, x+s*5.8), y-2.45, max(x, x+s*5.8), y+2.45))
            L += [bar((x, y-2.45), (x+s*5.8, y-2.45)), bar((x, y+2.45), (x+s*5.8, y+2.45)), bar((x+s*5.8, y-2.45), (x+s*5.8, y+2.45))]
            a = 0 if s > 0 else pi
            L.append(arc((x+s*5.8, y), 1.8, a-pi/2, a+pi/2, W, 16))
            c = x+s*c1
            L += [bar((x, y+k*e), (c+s*t, y+k*e)) for k in (-1, 1)]
            L.append(arc((c, y), r3, a-q, a+q, W, 32))
        for p in L:
            add('CC_场线_白', p)
    return Z


def zones():
    T, Z = '跑道与红色塑胶', []
    old = A.oval(R_OUT+W/2)
    done = False
    for o, m, p, z in B.zones():
        if o == '坡地':
            Z += [(o, m, RING, None), (T, 'CC_路缘_浅灰', ring(R_RED+KERB), 0.0)]      # 路缘先铺，铺装、步道和台阶盖住它
        elif o == '篮球场':
            if not done:
                done = True
                Z += courts()
        elif m == 'CC_塑胶_红' and p == old:
            Z.append((o, m, ring(R_RED), z))
        elif o == '铺装' and p == rect(-10.2, -131.5, 13, -130.4):
            Z.append((o, m, rect(-10.2, -131.5, WALL_X, -130.4), z))
        else:
            Z.append((o, m, p, z))
    assert done and sum(q[2] == ring(R_RED) for q in Z) == 1
    return Z
