"""操场平面数据（全校 0.4.0）。局部坐标，米，x 向东、y 向北，z = 0 对应绝对标高 25.60 m。

改布局只改这个文件，再运行 campus_0_4_0.py。资料和量法见 D:/zhzx/references/操场/来源索引.md。
定位：跑道、篮球场按总平面；球门、球网、顶棚、场灯由 photo_field_0_4_0.py 的机位反算；
花园、器械区、步道按 2025-06-05 卫星影像描，影像在西侧偏东约 3 m，这里已经扣掉。
"""
from math import cos, sin, pi, sqrt, hypot

# ---- 挖开的范围。边都落在原来的平地或坡地上，绕开主席台和行政楼平台的南梯
RING = [(-130.5, -247.7), (-100.0, -243.3), (-80.0, -237.5), (-50.0, -227.0), (-22.0, -216.5), (-12.0, -206.0), (13.0, -196.2),
        (13.0, -149.1), (-10.2, -149.1), (-10.2, -131.5), (13.0, -131.5), (13.0, -75.0), (11.0, -75.0), (11.0, -60.5),
        (-22.0, -60.5), (-22.0, -57.9), (-40.6, -57.9), (-40.6, -49.0), (-79.0, -49.0), (-84.0, -43.0), (-108.4, -43.0), (-110.6, -60.0),
        (-113.6, -85.3), (-120.8, -150.0), (-127.0, -200.0), (-130.0, -215.0), (-131.6, -238.0)]

# ---- 跑道：总平面，半径 48、直段 79.4，8 道每道 1.22
CX, CY, HALF, R_OUT, LANE, LANES = -64.2, -140.0, 39.7, 48.0, 1.22, 8
R_IN = R_OUT-LANE*LANES                                   # 最内一条线 38.24
R_SLOT = R_IN-.49                                         # 内侧排水缝
STRAIGHT = CX+R_OUT                                       # 东直道最外线向两头延长，照片可见

# ---- 足球场：草坪和场线
TURF = (-100.9, -189.0, -27.3, -91.8)                     # x0 y0 x1 y1，四角按 R 37.4 收
PITCH = (-98.2, -187.7, -30.2, -93.9)
BANDS = 23                                                # 影像上每条约 4.1 m

# ---- 网球场：标准场地 36.6 x 18.3，顶棚约 37.6 x 18.4
SHED = (-83.0, -211.2, -45.4, -192.8)
EAVE, RIDGE, FRAMES = 6.0, 7.0, 17
FENCE = (-82.5, -210.7, -45.9, -193.3)
FENCE_H = 4.0
TENNIS = (-64.2, -202.0)

# ---- 篮球场：六片对齐，端线 x = -14.0 和 10.7
HOOPS_Y = {'北1': -89.45, '北2': -105.85, '北3': -122.25, '南1': -156.25, '南2': -172.75, '南3': -189.15}
COURT = (-14.0, 10.7, 7.0)                                # 西端线、东端线、半宽
POST = .7                                                 # 立柱在端线外

# ---- 球网：排球网 x、场地中心 y；羽毛球网
VOLLEY = {'东': (-54.8, -71.9), '西': (-74.6, -71.9)}
BADMINTON = {'南': (-65.8, -87.85), '北': (-65.8, -80.4)}
BADMINTON_COURTS = [(-65.8, -87.85), (-65.8, -80.4), (-46.7, -87.85), (-46.7, -80.4)]
SAND = (-98.9, -89.0, -91.0, -85.7)

# ---- 球门：名称 -> 门线中点、朝向（开口方向）、宽、高、深
GOALS = {'南大门': ((CX, -187.75), (0, 1), 7.32, 2.44, 2.0), '东小门_北': ((-30.0, -113.6), (-1, 0), 5.0, 2.15, 1.2), '东小门_南': ((-30.0, -164.6), (-1, 0), 5.0, 2.15, 1.2),
         '西小门_北': ((-98.4, -113.6), (1, 0), 5.0, 2.15, 1.2), '西小门_南': ((-98.4, -160.5), (1, 0), 5.0, 2.15, 1.2)}

# ---- 灯
MASTS = {'东北': (-15.0, -62.6), '东南': (-7.0, -206.2), '西': (-115.0, -190.0)}
MAST_H = 20.0
GARDEN_LAMP = (-95.5, -238.3)
LAMPS = [(x, y) for y in (-97.65, -114.05, -164.5, -180.95, -197.0) for x in (-5.2, 9.7)]
BOXES = {'东': (-44.6, -195.0, -40.2, -192.8), '西': (-87.8, -195.0, -83.4, -192.8)}

# ---- 小花园（粗略）：低 1.5 m，坡道从跑道边下去
LOW = -1.5
GARDEN = [(-126.2, -205.3), (-119.0, -206.0), (-114.0, -212.6), (-108.7, -219.9), (-107.0, -225.0), (-109.0, -231.0), (-105.0, -235.0), (-101.0, -236.3),
          (-101.0, -238.1), (-104.0, -239.5), (-114.0, -240.5), (-123.0, -239.5), (-129.0, -234.0), (-122.5, -228.5), (-129.0, -226.0), (-129.0, -215.0)]
RAMP = [(-104.6, -205.5), (-114.0, -212.6), (-108.7, -219.9), (-99.2, -212.8)]
PITS = [[(-126.0, -211.0), (-119.0, -213.0), (-116.0, -217.5), (-117.0, -221.0), (-120.0, -217.0), (-125.5, -214.0)],
        [(-128.0, -221.0), (-123.5, -221.0), (-123.5, -225.0), (-128.0, -225.5)], [(-119.5, -233.0), (-112.5, -232.5), (-111.5, -236.0), (-116.0, -238.2), (-119.5, -236.5)]]
SOUTH_PATH = [(-101.0, -237.2), (-91.0, -233.2), (-82.0, -230.0), (-74.0, -227.6), (-70.0, -226.6)]

# ---- 西北器械区和西侧步道
GYM = [(-99.0, -45.5), (-94.0, -46.0), (-91.0, -51.5), (-97.0, -58.0), (-104.5, -65.5), (-109.2, -73.5), (-110.0, -80.5), (-111.6, -80.5), (-111.2, -72.5), (-106.8, -63.5), (-107.0, -55.0)]
GYM_PATH = [(-91.8, -52.4), (-86.5, -51.7), (-79.0, -51.2)]
GYM_BLUE = [(-100.0+4.6*cos(a*pi/8)*cos(.95)-2.6*sin(a*pi/8)*sin(.95), -55.4+4.6*cos(a*pi/8)*sin(.95)+2.6*sin(a*pi/8)*cos(.95)) for a in range(16)]
WEST_PATH = [(-111.2, -137.0), (-114.5, -141.0), (-116.8, -149.0), (-117.9, -160.0), (-117.4, -171.0), (-114.8, -182.0), (-111.0, -191.0)]
TREE_PITS = [(x, y) for y in (-65.6, -75.6) for x in (-12.4, -6.4, -.4, 5.6)]

W = .05


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def bar(a, b, w=W):
    """两点间宽 w 的条，端头各伸出半个线宽。"""
    L = hypot(b[0]-a[0], b[1]-a[1])
    dx, dy = (b[0]-a[0])/L*w/2, (b[1]-a[1])/L*w/2
    return [(a[0]-dx+dy, a[1]-dy-dx), (b[0]+dx+dy, b[1]+dy-dx), (b[0]+dx-dy, b[1]+dy+dx), (a[0]-dx-dy, a[1]-dy+dx)]


def frame(x0, y0, x1, y1, w=W):
    p = rect(x0, y0, x1, y1)
    return [bar(a, b, w) for a, b in zip(p, p[1:]+p[:1])]


def arc(c, r, a0, a1, w=W, n=24):
    o = [(c[0]+(r+w/2)*cos(a0+(a1-a0)*i/n), c[1]+(r+w/2)*sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
    return o+[(c[0]+(r-w/2)*cos(a0+(a1-a0)*i/n), c[1]+(r-w/2)*sin(a0+(a1-a0)*i/n)) for i in range(n, -1, -1)]


def disc(c, r, n=24):
    return [(c[0]+r*cos(2*pi*i/n), c[1]+r*sin(2*pi*i/n)) for i in range(n)]


def ribbon(p, w):
    """折线加宽成多边形，转角按角平分线。"""
    L, R = [], []
    for i, q in enumerate(p):
        a, b = p[max(i-1, 0)], p[min(i+1, len(p)-1)]
        d = hypot(b[0]-a[0], b[1]-a[1])
        nx, ny = -(b[1]-a[1])/d*w/2, (b[0]-a[0])/d*w/2
        L.append((q[0]+nx, q[1]+ny))
        R.append((q[0]-nx, q[1]-ny))
    return L+R[::-1]


def oval(r, n=48):
    return [(CX+r*cos(pi*i/n), CY+s*HALF+s*r*sin(pi*i/n)) if s > 0 else (CX-r*cos(pi*i/n), CY-HALF-r*sin(pi*i/n)) for s in (1, -1) for i in range(n+1)]


def lane(r, w=W):
    """一圈跑道线：两段直线、两段半圆。"""
    return [rect(CX+s*r-w/2, CY-HALF, CX+s*r+w/2, CY+HALF) for s in (-1, 1)]+[arc((CX, CY+HALF), r, 0, pi, w, 48), arc((CX, CY-HALF), r, pi, 2*pi, w, 48)]


def slots(step=1.0, L=.35, w=.05):
    out, per = [], 4*HALF+2*pi*R_SLOT
    for i in range(int(per/step)):
        s = i*step
        for part, ln in enumerate((2*HALF, pi*R_SLOT, 2*HALF, pi*R_SLOT)):
            if s < ln:
                break
            s -= ln
        if part % 2 == 0:
            k = 1 if part == 0 else -1
            c, t = (CX+k*R_SLOT, CY+k*(s-HALF)), (0, k)
        else:
            k = 1 if part == 1 else -1
            a = s/R_SLOT+(0 if k > 0 else pi)
            c, t = (CX+R_SLOT*cos(a), CY+k*HALF+R_SLOT*sin(a)), (-sin(a), cos(a))
        out.append(bar((c[0]-t[0]*(L-w)/2, c[1]-t[1]*(L-w)/2), (c[0]+t[0]*(L-w)/2, c[1]+t[1]*(L-w)/2), w))
    return out


def turf():
    x0, y0, x1, y1 = TURF
    out = []
    for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):          # 东南起逆时针；四角在半圆段上，按 R 37.4 收
        x, y, c, r = (x1 if sx > 0 else x0), (y1 if sy > 0 else y0), CY+sy*HALF, 37.4
        if hypot(x-CX, y-c) <= r:
            out.append((x, y))
            continue
        a, b = (x, c+sy*sqrt(r*r-(x-CX)**2)), (CX+sx*sqrt(r*r-(y-c)**2), y)
        m = ((a[0]+b[0])/2-CX, (a[1]+b[1])/2-c)
        k = r/hypot(*m)
        m = (CX+m[0]*k, c+m[1]*k)
        out += [a, m, b] if sx*sy > 0 else [b, m, a]
    return out


def ramp_z(x, y):
    (ax, ay), (bx, by) = RAMP[0], RAMP[1]
    L = hypot(bx-ax, by-ay)
    t = ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/L
    return LOW*min(max((t-.25)/(L-.25), 0), 1)                # 坡道口是直线、跑道边是弧线，差 0.21 m，这一段留平


def path_z(x, y):
    return LOW*min(max((-76-x)/25, 0), 1)


def zones():
    """(对象, 材质, 多边形, 标高)，后面的盖住前面的。标高 None 表示顺接四周的坡地。"""
    Z = []

    def add(o, m, p, z=0.0):
        Z.append((o, m, p, z))
    T, F, B, K, S = '跑道与红色塑胶', '足球场', '篮球场', '网球场', '小花园'
    add('坡地', '场地_坡地', RING, None)
    add('铺装', '场地_铺装', [(-79, -49), (-79, -75), (-15.6, -75), (-15.6, -49)])
    add('铺装', '场地_铺装', rect(-15.6, -63.0, 13, -60.5))
    add('铺装', '场地_铺装', rect(-14.4, -81.6, 13, -63.0))
    for x, y in TREE_PITS:
        add('铺装', 'CC_池边石', rect(x-.95, y-.95, x+.95, y+.95))
        add('铺装', '场地_种植土', rect(x-.8, y-.8, x+.8, y+.8))
    add(T, 'CC_塑胶_红', [(-79, -49), (-79, -70), (-75.6, -70), (-75.6, -49)])
    add(T, 'CC_塑胶_红', [(-40, -100), (-40, -222.0), (-21.6, -215.4), (-12, -206), (13, -196.2), (13, -81.6), (-14.4, -81.6), (-14.4, -63.0), (-30, -63.0)])
    add('铺装', '场地_铺装', rect(-10.2, -131.5, 13, -130.4))
    # 器械区、步道
    add('器械区', 'CC_器械区_浅灰', ribbon(GYM_PATH, 1.6))
    add('器械区', 'CC_器械区_米黄', GYM)
    add('器械区', 'CC_器械区_蓝', GYM_BLUE)
    add('西侧步道', 'CC_步道_灰紫', ribbon(WEST_PATH, 1.8))
    add(S, 'CC_步道_灰紫', ribbon(SOUTH_PATH, 1.6), path_z)
    add(S, 'CC_花园_紫', GARDEN, LOW)
    for p in PITS:
        add(S, '场地_种植土', p, LOW)
    add(S, 'CC_花园_浅紫', RAMP, ramp_z)
    # 跑道
    add(T, 'CC_塑胶_红', oval(R_OUT+W/2))
    for i in range(LANES+1):
        for p in lane(R_OUT-LANE*i):
            add(T, 'CC_场线_白', p)
    for a, b in ((CY+HALF, -64.0), (CY-HALF, -206.0)):
        add(T, 'CC_场线_白', bar((STRAIGHT, a), (STRAIGHT, b)))
    for p in slots():
        add(T, 'CC_排水缝', p)
    add(T, 'CC_沙坑', rect(*SAND))
    # 北半圆的排球、羽毛球场线
    for x, y in VOLLEY.values():
        for p in frame(x-9, y-4.5, x+9, y+4.5)+[bar((x+d, y-4.5), (x+d, y+4.5)) for d in (-3, 0, 3)]:
            add(T, 'CC_场线_白', p)
    for x, y in BADMINTON_COURTS:
        for p in frame(x-6.7, y-3.05, x+6.7, y+3.05, .04)+[bar((x-6.7, y+s*2.59), (x+6.7, y+s*2.59), .04) for s in (-1, 1)] + \
                [bar((x+s*d, y-3.05), (x+s*d, y+3.05), .04) for s in (-1, 1) for d in (1.98, 5.94)]+[bar((x+s*1.98, y), (x+s*6.7, y), .04) for s in (-1, 1)]:
            add(T, 'CC_场线_黄', p)
    # 足球场
    x0, y0, x1, y1 = PITCH
    add(F, 'CC_人造草_边', turf())
    h = (y1-y0)/BANDS
    for i in range(BANDS):
        add(F, 'CC_人造草_浅' if i % 2 == 0 else 'CC_人造草_深', rect(TURF[0]+.02, y1-h*(i+1), TURF[2]-.02, y1-h*i))
    mid, w = (y0+y1)/2, .12
    L = frame(x0, y0, x1, y1, w)+[bar((x0, mid), (x1, mid), w), arc((CX, mid), 9.15, 0, 2*pi, w, 64)]
    for g, s in ((y0, 1), (y1, -1)):
        for a, d in ((20.16, 16.5), (9.16, 5.5)):
            L += [bar((CX-a, g), (CX-a, g+s*d), w), bar((CX+a, g), (CX+a, g+s*d), w), bar((CX-a, g+s*d), (CX+a, g+s*d), w)]
        t = .9273                                             # 罚球弧露在禁区外的半角
        L += [arc((CX, g+s*11), 9.15, s*pi/2-t, s*pi/2+t, w, 16), disc((CX, g+s*11), .12, 10)]
        for x, k in ((x0, 0), (x1, 1)):
            a = {(0, 1): 0, (1, 1): pi/2, (1, -1): pi, (0, -1): 1.5*pi}[(k, s)]
            L.append(arc((x, g), 1.0, a, a+pi/2, w, 8))
    for p in L:
        add(F, 'CC_场线_白', p)
    # 篮球场
    xw, xe, hw = COURT
    xm = (xw+xe)/2
    for y in HOOPS_Y.values():
        lo = max(y-7.75, -149.1) if y > -150 else y-7.75
        hi = min(y+7.75, -149.1) if y < -150 else y+7.75
        add(B, 'CC_塑胶_绿', rect(xw, lo, 13, hi))
        L = frame(xw, y-hw, xe, y+hw)+[bar((xm, y-hw), (xm, y+hw)), arc((xm, y), 1.8, 0, 2*pi, W, 32)]
        add(B, 'CC_塑胶_红', disc((xm, y), 1.8, 32))
        for x, s in ((xw, 1), (xe, -1)):
            add(B, 'CC_塑胶_红', rect(min(x, x+s*5.8), y-2.45, max(x, x+s*5.8), y+2.45))
            L += [bar((x, y-2.45), (x+s*5.8, y-2.45)), bar((x, y+2.45), (x+s*5.8, y+2.45)), bar((x+s*5.8, y-2.45), (x+s*5.8, y+2.45))]
            a = 0 if s > 0 else pi
            L.append(arc((x+s*5.8, y), 1.8, a-pi/2, a+pi/2, W, 16))
            c, r3, e = x+s*1.575, 6.75, 6.1                    # 三分线：距边线 0.9 的直段加圆弧
            t = sqrt(r3*r3-e*e)
            L += [bar((x, y+k*e), (c+s*t, y+k*e)) for k in (-1, 1)]
            from math import atan2
            q = atan2(e, t)
            L.append(arc((c, y), r3, a-q, a+q, W, 32))
        for p in L:
            add(B, 'CC_场线_白', p)
    # 网球场
    add(K, 'CC_网球_外', rect(*SHED))
    x, y = TENNIS
    add(K, 'CC_网球_内', rect(x-11.885, y-5.485, x+11.885, y+5.485))
    for p in frame(x-11.885, y-5.485, x+11.885, y+5.485)+[bar((x-11.885, y+s*4.115), (x+11.885, y+s*4.115)) for s in (-1, 1)] + \
            [bar((x+s*6.4, y-4.115), (x+s*6.4, y+4.115)) for s in (-1, 1)]+[bar((x-6.4, y), (x+6.4, y))]+[bar((x+s*11.885, y), (x+s*11.785, y)) for s in (-1, 1)]:
        add(K, 'CC_场线_白', p)
    return Z
