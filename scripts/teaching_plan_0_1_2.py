"""教学楼 0.1.2 的门、长廊厕所高窗、班牌和门禁键盘的位置与尺寸，普通 Python 也能导入。

导入时在 0.1.1 的平面数据上改 T.WALLS 和 T.OPEN，只影响本进程。依据和量法见 references/教学楼/门考证.md。
门按类分：1 教室门，2 两教室之间小房间的门，3 厕所、清洁间、饮水间的门，4 管井门，5 楼梯间北侧双开门，6 通往地下的门。
"""
import teaching_plan_0_1_1 as P1                              # 先换成 0.1.1 的数据
import teaching_plan as T
from teaching_plan import CX, F, X, Y

CLASS, STORE, WC, SHAFT, STAIR, CELLAR = 1, 2, 3, 4, 5, 6
NAMES = {CLASS: '教室门', STORE: '小房间门', WC: '厕所类门', SHAFT: '管井门', STAIR: '楼梯间北侧门', CELLAR: '通往地下的门'}
DOORS = {CLASS: 'door', STORE: 'door', STAIR: 'door', WC: 'wc', SHAFT: 'shaft', CELLAR: 'cellar'}        # 类 → 洞口种类
HEAD = 2.12                                                    # 教室门扇顶，照片量得 2.10 至 2.17
NARROW = {CLASS: .32, STORE: .456}                             # 小扇宽，其余归大扇
STORE_W = 20.5*.0719882                                        # 小房间门洞宽，平面上两侧墙垛之间
VENT_Y = ((57.36, 58.44), (58.98, 60.06))                      # 长廊厕所两扇高窗；第二扇只拍到北边一小段，宽度按第一扇
SIGN = dict(d=.17, z0=1.74, z1=2.24, out=.30)                  # 班牌：离门边，挂条上下端，挑出
TRIM = .12                                                     # 厕所类门的黑框盖出洞口两侧的宽度，三樘照片都量得约 0.15 m
KEY = dict(d=.14, z=1.05, w=.09, h=.17, t=.032)                # 门禁键盘：离门边，中心高，宽、高、厚


def sill(kind, k, old):
    """洞口相对楼面的上下沿。old：0.1.0 的同名函数，管其余种类。"""
    if kind == 'wc':
        return 0., 2.30
    if kind == 'shaft':
        return .22, 2.17
    if kind == 'cellar':
        return 0., 2.20
    if kind == 'vent':
        return 2.10, 2.90 if k == 0 else 2.60
    return old(kind, k)


def which(b, n, p):
    """第 n 樘门（按一层编号）是哪一类。"""
    if b == '长廊':
        return CELLAR if n == 1 else WC if n < 5 else SHAFT
    if p.get('free'):
        return STAIR
    if p.get('first'):
        return CELLAR
    if b == '北楼':
        return CLASS if n < 9 else STORE if n < 13 else WC
    if b == '中楼':
        return CLASS if n < 9 or n == 13 else STORE if n < 13 else WC
    return CLASS if n < 11 else STORE if n < 15 else WC


SPARE = {('南楼', 9), ('南楼', 10), ('中楼', 13)}                # 用途不明的房间，不放班牌和键盘
HINGE = {5: -1, 6: 1, 7: -1, 8: 1, 9: -1}                      # 五处管井门的合页侧，+1 在北，按平面符号；长廊编号
WRONG = {('南楼', 17), ('长廊', 1)}                              # 0.1.1 把这两樘的合页做在东侧，平面上在西侧


def trim(b, r, end, x):
    """小房间门洞加宽后，把相邻墙垛缩短。end：墙垛的哪一端接门洞（0 西端，1 东端）。"""
    hit = [i for i, (c, w) in enumerate(T.WALLS) if c == b and abs(w[2]-r[2]) < 1e-6 and abs(w[3]-r[3]) < 1e-6 and abs(w[end]-r[1-end]) < 1e-6]
    assert len(hit) == 1, (b, r, hit)
    w = list(T.WALLS[hit[0]][1])
    w[end] = x
    assert w[1]-w[0] > .05, w
    T.WALLS[hit[0]] = (b, tuple(w))


def patch():
    n = {}
    wins = [(b, r, p) for b, kind, axis, r, p in T.OPEN if kind == 'window']
    for i, (b, kind, axis, r, p) in enumerate(T.OPEN):
        if kind != 'door':
            continue
        n[b] = n.get(b, 0)+1
        c, p = which(b, n[b], p), dict(p)
        p['cls'] = c
        south = p['swing'] == -1                              # 0.1.1 里教室门都朝走廊开
        if c == CLASS:
            side = [(q, w) for d, q, w in wins if d == b and (w['side'] < 0) == south and abs((q[2]+q[3]-r[2]-r[3])/2) < 3]
            q, w = min(side, key=lambda s: min(abs(s[0][0]-r[1]), abs(s[0][1]-r[0])))
            to = 1 if q[0] > r[1] else -1                     # 窗在门的哪一侧
            p['swing'] = -p['swing']                          # 2024、2025 年照片往教室里开
            p['main'] = -to                                   # 大扇的合页在靠横墙一侧
            if (b, n[b]) not in SPARE:
                p['fit'] = dict(x=r[1] if to > 0 else r[0], to=to, y=q[2] if south else q[3], out=-1 if south else 1, sign=south)
        elif c == STORE:
            if p['hinge'] > 0:                                # 北面：1.0 m 的门扇合页在东，小扇在西
                x = r[1]-STORE_W
                trim(b, r, 1, x)
                r = (x, *r[1:])
            else:
                x = r[0]+STORE_W
                trim(b, r, 0, x)
                r = (r[0], x, *r[2:])
            p['main'], p['leaves'] = p['hinge'], 2
        elif c == SHAFT:
            p['hinge'], p['leaves'] = HINGE[n[b]], 1
        elif (b, n[b]) in WRONG:
            assert p['hinge'] == 1
            p['hinge'] = -1
        T.OPEN[i] = (b, DOORS[c], axis, r, p)
    # 长廊厕所外墙上的高窗：把这段墙断开
    w = (X(1352.7), X(1355.7), Y(1054.3), Y(1006.7))
    hit = [i for i, (c, q) in enumerate(T.WALLS) if c == '长廊' and max(abs(a-d) for a, d in zip(q, w)) < 1e-6]
    assert len(hit) == 1
    del T.WALLS[hit[0]]
    y = w[2]
    for a, d in VENT_Y:
        T.WALLS.append(('长廊', (w[0], w[1], y, a)))
        T.OPEN.append(('长廊', 'vent', 'y', (w[0], w[1], a, d), {}))
        y = d
    T.WALLS.append(('长廊', (w[0], w[1], y, w[3])))


patch()


def trims(r, axis, side):
    """厕所类门的黑框在走廊一面能盖出洞口多宽，(小坐标一侧, 大坐标一侧)。side：走廊在墙的哪一面，±1。贴着柱子的一侧收短或不做。"""
    i, j = (0, 2) if axis == 'x' else (2, 0)                   # 沿墙、垂直于墙
    y = r[j+1] if side > 0 else r[j]
    got = []
    for s, e in ((-1, r[i]), (1, r[i+1])):
        g = TRIM
        for u, v, a, b in (q for c in T.COLS.values() for q in c):
            box = (u-a, u+a, v-b, v+b)
            if box[j]-.06 < y < box[j+1]+.06:
                d = (e-box[i+1] if s < 0 else box[i]-e)-.02
                if d > -.3:
                    g = min(g, max(d, 0))
        got.append(round(g, 3) if g > .02 else 0.)
    return tuple(got)


def doors(k):
    """第 k 层的门：(编号, 楼, 洞口种类, 走向, 矩形, 参数)。编号与 0.1.1 相同，按层、按楼从 1 起。"""
    n = {}
    for b, kind, axis, r, p in T.OPEN:
        if 'cls' not in p or k and p.get('first'):
            continue
        n[b] = n.get(b, 0)+1
        yield f'{b}_M{n[b]:02d}', b, kind, axis, r, p
