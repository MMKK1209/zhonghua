"""行政楼北面东边那条小路的新平面（全校 0.8.11）。在 road_plan_0_8_3 上改这几处，其余不变。只用 numpy。

依据：references/行政楼/xz01（北面正面照片），机位见 measure_admin_0_2_2.py。东边线读到 (-44.52, -14.7)、(-44.65, -12.1)、(-44.80, -10.4)，
西边线 (-49.69, -12.0)、(-49.91, -11.2)、(-50.24, -9.9)、(-50.60, -9.1)；同一机位反算的路边线 y = -9.0，与原来按航拍定的线相符。
y = -14.7 以南被树挡住，西边线照直延长，到楼脚处中线 x = -46.6，对着北面中间的门。
"""
import numpy as np

import road_plan_0_8_3 as R

FOOT = -15.6                                                  # 花坛南边
WEST = R.fillet([(-51.2, -8.9), (-50.51, -8.937, .5), (-49.70, -11.95), (-48.70, FOOT)])      # 路口带圆角，照片右下角看得到
EAST_X = -44.80, -44.50                                       # 东边线在路边、在花坛南边的 x
GROUND = ('场地_西区_花坛土面', '场地_西区_花坛边铺地')
STONES = ('CC_道路_路缘石和平石_行政楼北', 'CC_道路_花坛收边石')


def old_edge():
    """原来路边线在小路口以东的部分，加上新的分界点。"""
    p = [np.array(q, float) for q in OLD['17南5']]
    i = next(i for i in range(len(p)-1) if p[i][0] <= EAST_X[0] < p[i+1][0])
    t = (EAST_X[0]-p[i][0])/(p[i+1][0]-p[i][0])
    m = tuple((p[i]+(p[i+1]-p[i])*t).round(4))
    return [tuple(q) for q in p[:i+1]], m, [tuple(q) for q in p[i+1:]]


OLD = {k: list(R.CH[k]['pts']) for k in ('17南4', '17南5')}
LEFT, GATE, RIGHT = old_edge()
EAST = [(EAST_X[1], FOOT), (EAST_X[0], round(GATE[1]-.15, 4))]


def apply():
    """把新平面写进 road_plan_0_8_3，沿用它的构建和检查代码。可重复调用。"""
    R.CH['17南4']['pts'] = [OLD['17南4'][0], *LEFT, GATE]
    R.CH['17南5']['pts'] = [GATE, *RIGHT]
    R.EDGE['花坛2'] = [*WEST, (-64.4, FOOT), (-64.4, -7.7)]
    R.EDGE['花坛3'] = [(-31.3, -9.3), (-31.3, FOOT), *EAST]
    R.PAVE['北面小路2'] = [*WEST, (EAST_X[1], FOOT), (EAST_X[0], GATE[1]), (EAST_X[0], -7.5), (-51.2, -7.5)]
    R.BED['花坛2'] = [(-64.4, FOOT), *WEST[::-1], (-51.2, -7.2), (-64.4, -6.2)]
    R.BED['花坛3'] = [(EAST_X[1], FOOT), (-31.3, FOOT), (-31.3, -8), (EAST_X[0], -8), (EAST_X[0], GATE[1])]
    R.RINGS.update({n: R.loop(n) for n in R.LOOPS})
    if hasattr(R.touched, 'parts'):
        del R.touched.parts
    return R


def zone(x, y, tol=0.):
    """这一点在不在本版允许改动的范围里：两条旧边线和两条新边线之间，外加收边石的宽。"""
    return -51.36-tol <= x <= -44.33+tol and FOOT-.01-tol <= y <= -8.85+tol
