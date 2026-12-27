"""西校区围墙的柱位和顺序，由 campus_0_8_0.py 调用。纯 Python，坐标是全校局部坐标（米）。

柱位从照片反算：dy01、dy04、dy05、dy07、dy09（2024-12 航拍）、jx05（2024-10）、ref_17 和 ref_00（约 2022）。
量到的宽柱都是每 5 跨一根：南侧 dy07，西侧 dy04 和 dy09，西北角 jx05，东侧 ref_00。柱中距 5.0，挨着宽柱的 5.25。
每条线先定住量到的宽柱，再往两边排；到转角、开口不够一跨时，最后两跨平分。
圆徽拍到的照照片，其余放在宽柱后（顺时针方向）第 1 个整跨，用户 2026-12-27 同意。
所有线都按顺时针排（南面往西、西面往北、北面往东、东面往南），校内在右手边。
"""
from math import atan2, cos, hypot, pi, sin

STD, WIDE, THICK, BAY, EVERY = .5, 1., .6, 4.5, 5
RED = [(92.2, -167), (80, -172.8), (60, -182.5), (40, -192), (25, -199.5), (0, -210), (-20, -218), (-50, -229), (-80, -239.5), (-100, -245.5), (-136, -255),
       (-129, -200), (-122.8, -150), (-112.5, -60), (-109.5, -40), (-105.5, -10), (-104, 0), (-100.3, 30), (-96.5, 60), (-92.5, 90), (-91.3, 100), (-90, 110)]      # 总平面红线，同 campus_0_1_0.WEST
WIDTH = {'标准柱': STD, '宽柱': WIDE}
S, W = '标准柱', '宽柱'


def unit(a, b):
    d = hypot(b[0]-a[0], b[1]-a[1])
    return (b[0]-a[0])/d, (b[1]-a[1])/d


def cross(p, u, q, v):
    k = ((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/(u[0]*v[1]-u[1]*v[0])
    return p[0]+u[0]*k, p[1]+u[1]*k


def inset(line, d):
    """折线往右手边（校内）平移 d。"""
    seg = []
    for a, b in zip(line, line[1:]):
        u = unit(a, b)
        n = (u[1]*d, -u[0]*d)
        seg.append(((a[0]+n[0], a[1]+n[1]), (b[0]+n[0], b[1]+n[1]), u))
    out = [seg[0][0]]
    for (a, b, u), (c, e, v) in zip(seg, seg[1:]):
        out.append(b if abs(u[0]*v[1]-u[1]*v[0]) < 1e-6 else cross(a, u, c, v))
    return out+[seg[-1][1]]


def nearest(line, p):
    best = None
    for i, (a, b) in enumerate(zip(line, line[1:])):
        u = unit(a, b)
        t = max(0, min(hypot(b[0]-a[0], b[1]-a[1]), (p[0]-a[0])*u[0]+(p[1]-a[1])*u[1]))
        q = (a[0]+u[0]*t, a[1]+u[1]*t)
        d = hypot(q[0]-p[0], q[1]-p[1])
        if best is None or d < best[0]:
            best = d, i, q
    return best[1], best[2]


def walk(line, at, kind, since=0, stop=None):
    """从 at 起沿折线往终点排柱，返回 [(x, y, 种类)]，不含起点。since 是起点往回数到宽柱隔几跨，stop 是终点柱的种类。"""
    i, p = nearest(line, at)
    rest = [p]+list(line[i+1:])
    end, out = rest[-1], []
    while True:
        since += 1
        k = W if since % EVERY == 0 else S
        d = WIDTH[kind]/2+BAY+WIDTH[k]/2
        if hypot(end[0]-p[0], end[1]-p[1]) <= d+1e-6 and len(rest) <= 3:
            break
        for j, (a, b) in enumerate(zip(rest, rest[1:])):      # 折线上离 p 正好 d 的点
            if hypot(b[0]-p[0], b[1]-p[1]) >= d:
                lo, hi = 0., 1.
                for _ in range(50):
                    m = (lo+hi)/2
                    q = (a[0]+(b[0]-a[0])*m, a[1]+(b[1]-a[1])*m)
                    lo, hi = (m, hi) if hypot(q[0]-p[0], q[1]-p[1]) < d else (lo, m)
                break
        else:
            break
        p, kind, rest = q, k, [q]+rest[j+1:]
        out.append((*p, k))
    if stop:
        full = [(*nearest(line, at)[1], 0)]+out                # 段尾不够一跨：往回退最少的几根，让剩下几跨一样长，柱距在 3.3 至 5.6 之间
        for m in range(len(full)):
            q = full[-1-m]
            d = hypot(end[0]-q[0], end[1]-q[1])
            n = min((k for k in range(1, 5) if 3.3 <= d/k <= 5.6), key=lambda k: abs(d/k-5), default=0)
            if n:
                out = out[:len(out)-m]+[(q[0]+(end[0]-q[0])*k/n, q[1]+(end[1]-q[1])*k/n, S) for k in range(1, n)]
                break
        out.append((*end, stop))
    return out


def both(line, at, first, last, back=0, ahead=0, kind=W):
    """以 at 处的柱为准往两边排。"""
    _, p = nearest(line, at)
    a = walk(line[::-1], at, kind, back, first)
    return a[::-1]+[(*p, kind)]+walk(line, at, kind, ahead, last)


# ---------------------------------------------------------------- 各段的线
SOUTH = inset(RED[:11], .4)
WEST = inset(RED[10:], 1.3)
EAST_N, EAST_M, EAST_S = 91.0, 90.4, 91.8                    # 经九路：北段推定；中段（天桥到车行口）和南段由 ref_00 量，拿路边白线作基准消掉机位误差，南段比中段靠马路约 1.6 m
_u, _v = unit(RED[0], RED[1]), unit(RED[10], RED[11])
SE = (EAST_S, SOUTH[0][1]+(EAST_S-SOUTH[0][0])*_u[1]/_u[0])
SW = cross(SOUTH[-1], unit(SOUTH[-2], SOUTH[-1]), WEST[0], _v)
SOUTH = [SE]+SOUTH[1:-1]+[SW]
at_y = lambda line, y: next(((a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])), y) for a, b in zip(line, line[1:]) if a[1] <= y <= b[1])
GATE_S, GATE_N = (-109.05, -45.6), at_y(WEST, -27.4)            # 开口甲（西门）两边
_i = next(i for i, p in enumerate(WEST) if p[1] > -45.6)
WEST_S = [SW]+WEST[1:_i]+[GATE_S]
WEST_N = [GATE_N]+[p for p in WEST if -27.4 < p[1] < 93.9]+[at_y(WEST, 93.9)]
# 西北角到北门：ref_17 量到的柱
CORNER = [(-90.35, 98.9, S), (-89.95, 102.3, S), (-89.45, 104.9, S), (-86.9, 111.5, S), (-83.2, 114.1, S), (-78.6, 116.0, S)]
NORTH_W = [(-73.9, 116.2), (-68.5, 115.85), (-47.5, 113.4), (-16.8, 110.1), (-.75, 108.4)]
# 花园外：东北边的叠石伸到红线外，围墙从外侧绕过去。ref_17 在这里量到一根柱 (77.5, 99.6)，也在红线上
NORTH_E = [(10.9, 106.7), (45., 102.3), (64., 101.55), (70.2, 101.3), (77.5, 99.35), (84., 97.35), (88.2, 94.8), (90.6, 91.4), (EAST_N, 88.), (EAST_N, 2.8)]
CUT = (EAST_M, -83.9), (EAST_S, -93.9)                           # 开口丙（食堂东车行口）两边

"""每条线：名称、依据、可信度、柱列表、照片定的圆徽（第几跨，从 0 数；None 表示按规则）。"""


def lines():
    south = both(SOUTH, (-26.74, -220.0), W, W)
    west = both(WEST_S, at_y(WEST_S, -152.4), W, S)
    inner = [(-105., -42.9, S), (-100.2, -41.4, S), (-95.2, -41.4, S), (-90.2, -41.4, S), (-85.1, -41.4, S), (-85.1, -36.4, S), (-85.1, -31.4, S)]
    nw = walk(WEST_N[::-1], WEST_N[-1], W, 0, W)[::-1]+[(*WEST_N[-1], W)]
    street = [(*NORTH_W[0], W)]+walk(NORTH_W, NORTH_W[0], W, 0, S)
    east = [(EAST_S, CUT[1][1], W)]+walk([CUT[1], SE], CUT[1], W, 0, W)
    garden = [(*NORTH_E[0], W)]+walk(NORTH_E, NORTH_E[0], W, 0, W)
    n = lambda c: len(c)-1
    # 第一条：食堂东车行口往南，绕过南面、西面，到西门内停车场
    a = east+south[1:]+west[1:]+inner
    b = nw+CORNER+street+[(-.75, 103.8, S), (-.75, 98.9, S), (-.75, 94., S)]
    c = [(8.5, 88.5, S), (8.5, 93.5, S), (8.5, 98.5, S), (8.9, 102.8, S)]+garden+[(88.45, -1.7, S), (85.9, -6.35, S), (85.9, -11.15, S)]
    d = [(84.6, -46.3, S), (85.55, -50.7, S), (85.8, -55., S), (88.1, -59.45, S), (EAST_M, -63.9, S), (EAST_M, -68.9, S), (EAST_M, -73.9, S), (EAST_M, -78.9, S), (*CUT[0], S)]
    near = lambda q, p: min(range(len(q)), key=lambda i: hypot(q[i][0]-p[0], q[i][1]-p[1]))
    seen = lambda q, w: near(q, w)                            # 这根柱后面那一跨
    return [('南线', a, {seen(a, (-12., -214.7)): 1, seen(a, (-26.74, -220)): 1, seen(a, (-51., -229)): 1, seen(a, (-105., -42.9)): 1, seen(a, (-95.2, -41.4)): 1},
             {seen(a, (-2.9, -211.)), seen(a, (-110., -51.1))}, n(east), n(east)+n(south), n(east)+n(south)+n(west)),
            ('北线_西', b, {seen(b, (-93.4, 84.2)): 1}, {near(b, (-95.3, 68.5))}, n(nw), n(nw)+len(CORNER)+1),
            ('北线_东', c, {}, set(), 4, 4+n(garden)),
            ('东线_门南', d, {}, set())]


def bays(cols):
    """每跨的 (中点, 角度, 净长, 两端多插的长度) 和每根柱的角度。"""
    n = len(cols)
    dirs = [atan2(b[1]-a[1], b[0]-a[0]) for a, b in zip(cols, cols[1:])]
    wrap = lambda t: (t+pi) % (2*pi)-pi
    ang = []
    for i in range(n):
        if i == 0 or i == n-1:
            ang.append(dirs[0] if i == 0 else dirs[-1])
        else:
            t = wrap(dirs[i]-dirs[i-1])
            ang.append(dirs[i-1]+(t/2 if abs(t) < .7 else 0))
    def reach(i, a):                                          # 柱中心沿 a 到柱面的距离
        t = abs(wrap(a-ang[i]))
        c, s = abs(cos(t)), abs(sin(t))
        return min(WIDTH[cols[i][2]]/2/max(c, 1e-9), THICK/2/max(s, 1e-9)), min(c, s)/max(c, s)
    out = []
    for i, a in enumerate(dirs):
        p, q = cols[i], cols[i+1]
        (r0, t0), (r1, t1) = reach(i, a), reach(i+1, a)
        d = hypot(q[0]-p[0], q[1]-p[1])
        net = d-r0-r1
        m = r0+net/2
        over = .13*max(t0, t1)
        if abs(net-BAY) < .012 and over < .012:
            net, over = BAY, 0.
        out.append(((p[0]+cos(a)*m, p[1]+sin(a)*m), a, round(net, 2) if net != BAY else BAY, round(over+.004, 3) if net != BAY or over else 0.))
    return out, ang


def emblems(cols, shown, plain):
    """哪些跨挂圆徽。照片里看到的照照片，其余每根宽柱后第 1 个整跨；plain 里的宽柱后面不挂（那一组照片另有位置）。"""
    b, _ = bays(cols)
    out = set(shown)
    for i, c in enumerate(cols[:-1]):
        if c[2] == W and i not in plain:
            for j in range(i, min(i+EVERY, len(b))):
                if b[j][2] == BAY:
                    out.add(j)
                    break
                if cols[j+1][2] == W:
                    break
    return out


if __name__ == '__main__':
    for name, cols, shown, plain, *cut in lines():
        b, ang = bays(cols)
        e = emblems(cols, shown, plain)
        print(name, len(cols), '柱', len(b), '跨，长', round(sum(hypot(q[0]-p[0], q[1]-p[1]) for p, q in zip(cols, cols[1:])), 1), '宽柱', sum(c[2] == W for c in cols), '圆徽', len(e), '分段', cut)
        print('  非标准跨', [(i, x[2], x[3], tuple(round(v, 1) for v in x[0])) for i, x in enumerate(b) if x[2] != BAY or x[3]])
        print('  宽柱', [(round(c[0], 1), round(c[1], 1)) for c in cols if c[2] == W])
        print('  圆徽', [tuple(round(v, 1) for v in b[i][0]) for i in sorted(e)])
