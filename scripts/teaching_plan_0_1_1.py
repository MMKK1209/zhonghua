"""教学楼 0.1.1 改动部分的尺寸，普通 Python 也能导入。导入时把 teaching_plan 里南院电梯和平台的数据换掉，只影响本进程。来源见 teaching_0_1_1.py。"""
import teaching_plan as T
from teaching_plan import CX, F, GROUND, N0, S1, X, Y

# ---------------------------------------------------------------- 尺寸（局部坐标，米）
Z2 = F[1]
# A：平面虚线与两张照片一致
A = dict(x0=X(1128), x1=CX, y0=S1, y1=Y(1448.2), low=4.45, knee=5.10, k=.65)
A_LEGS = ((23.74, 24.62, 25.65, 26.40), (27.98, A['y1'], 27.93, A['y1']-.05))             # 每根：梁底处 y0 y1，柱脚处 y0 y1
# B：轮廓不变
Bd = dict(x0=X(577), x1=X(793), y0=S1, y1=Y(1528), low=4.50, board=4.00, knee=5.10, k=.65)
B_LEGS = ((X(577)+.01, X(577)+.75, X(577)+.01, X(577)+.62), (X(675)-.80, X(675), X(617)-.65, X(617)))
# C
C = dict(x0=-62.30, x1=-47.70, y0=82.66, y1=N0, low=4.25, knee=5.25, kw=.70, ke=.80)
C_WEST = ((82.66, 83.40, 82.70, 83.25), (84.95, 85.60, 84.10, 84.65))
C_EAST = ((84.30, 84.98, 85.10, 85.65), (86.25, 86.90, 86.20, 86.80))
LEG = .36                                                      # 斜柱沿水平方向的厚度
# 地下楼梯口：平面 12 级、平台、12 级、平台、再 3 级后被西墙截断
PIT = dict(x0=X(1128), x1=-21.64, y0=20.0705, y1=A['y1'], ix=-32.12, iy0=20.33, iy1=28.47, top=1.83, rail=2.15, floor=-3.20)
FLIGHTS, TREAD, RISE = (12, 12, 3), .30, .15
PIT_LOW = F[0]-RISE*sum(FLIGHTS)
# D
LIFT = (37.40, 40.40, (38.40,), .90)
SHAFT_X, GLASS_TOP, CAP_TOP = CX-2.40, 21.02, 22.27


def patch():
    """把平面数据里南院电梯和平台的部分换掉，只影响本进程。"""
    y0, y1, *_ = T.LIFTS['南院']
    old = lambda b, r: b == '长廊' and abs(r[0]-(CX+.02)) < 1e-6 and abs(r[1]-(CX+.18)) < 1e-6 and y0-1e-6 <= r[2] and r[3] <= y1+1e-6
    T.WALLS[:] = [w for w in T.WALLS if not old(*w)]
    T.OPEN[:] = [o for o in T.OPEN if not (o[1] == 'lift' and old(o[0], o[3]))]
    T.LIFTS['南院'] = LIFT
    a, b, cs, dw = LIFT
    for r in ((a, cs[0]-dw/2), (cs[0]+dw/2, b)):
        T.WALLS.append(('长廊', (CX+.02, CX+.18, *r)))
    T.OPEN.append(('长廊', 'lift', 'y', (CX+.02, CX+.18, cs[0]-dw/2, cs[0]+dw/2), {}))
    for k in range(1, 5):
        g = T.GAPS[('长廊南', k)]
        g[:] = [q for q in g if q != (y0, y1)]+[(a, b)]
    T.GAPS[('长廊南', 1)].append((S1, A['y1']))
    g = T.GAPS[('南楼北', 1)]
    g[:] = [q for q in g if q[0] < -40]+[(A['x0']+.02, CX)]
    T.GAPS[('北楼南', 1)][:] = [(C['x0']+.02, C['x1']-.02)]
    T.DECK_N = [(C['x0'], N0), (C['x0'], C['y0']), (C['x1'], C['y0']), (C['x1'], N0)]
    T.DECK_A = [(A['x0'], S1), (A['x0'], A['y1']), (CX, A['y1']), (CX, S1)]
    T.LAND_W = A['x0']


patch()
