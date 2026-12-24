"""全校模型 0.1.0：从零建地面、台阶、挡墙和各楼预留位置，放入 STREAM V6.9.2。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_1_0.py [-- 输出.blend]

坐标沿用 STREAM 的场地坐标：局部 x 向东、y 向北（米），Z=0 对应绝对标高 25.60 m。
做法：把所有分区的边线放进一张平面三角网，每个三角形归最上层的分区，按分区算标高。
相邻分区标高不同时生成立面（挡墙、踢面），所以整张地面没有缝。
"""
import bpy, sys, json, csv
import numpy as np
from math import radians, cos, sin, pi, hypot
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'models/blender/STREAM_V6_9_2.blend'
OUT = ROOT/'models/blender/Zhonghua_Yuhua_0_1_0.blend'
PREV = ROOT/'previews/Campus_0_1_0'
VERSION = '0.1.0'
DATUM = 25.60
BOTTOM = 20.40            # 外缘裙边底，低于西侧车库坡道

# ---------------------------------------------------------------- 总平面配准
# zhzx_yuhua_site_0d.jpg，1700 px。各楼转角一致为 15.55°；比例由教学楼 80.0 m、足球场 105 m、STREAM 校准。
MPP, TURN = .4525, radians(15.55)
OX, OY = 581-.2/MPP*sin(TURN), 527+.2/MPP*cos(TURN)
def plan(px, py):
    dx, dy = px-OX, py-OY
    return (dx*cos(TURN)+dy*sin(TURN))*MPP, -(-dx*sin(TURN)+dy*cos(TURN))*MPP

# 名称, 绝对标高, 像素 x, y（标高三角的尖）, 备注
MARKS = [
 ('西北角',27.30,472,234.7,''),('教学楼北院',26.60,501.3,342.5,''),('教学楼南院',26.60,484,429,''),
 ('西环路南端',25.60,366.8,475.6,''),('北门内',28.60,625,307.5,''),('教学楼与STREAM间路',28.60,610.6,371,''),
 ('STREAM东北',29.30,796.7,432,''),('STREAM东南',29.30,770.5,560.7,''),
 ('育德路北',29.80,829,477.5,''),('育德路中',29.10,782.3,664.7,''),('育德路南',28.51,727.3,861.6,''),('育德路南端',28.24,703.8,945.8,''),
 ('教学楼南路',25.60,461,502,''),('教学楼出入口',25.60,559.5,523,''),('西门',25.10,360.4,557,''),
 ('行政楼南',25.60,416,597.6,''),('篮球场北',25.60,523.7,655.6,''),('STREAM南广场',29.60,656.5,621.4,''),
 ('食堂东北',29.30,726.3,717.6,''),('田径场',25.60,364.2,788.5,''),('网球场',24.10,203.9,947.8,''),
 ('篮球场南',25.60,437.7,953.8,''),('篮球场',25.60,514.6,767,''),('食堂东车行口',28.60,708.2,782,''),
 ('食堂东下沉院',25.60,680,797.8,''),('后勤口',28.45,683.3,845,''),('训练馆出口',28.30,661.8,930.4,'图上被红线压住，按 28.30 读，与路面 28.24 相符'),
 ('国际部西北角',30.40,872.6,476.4,'图上被红线压住，30.10 或 30.40，待核'),('国际部北路',30.70,931,503,''),
 ('国际部西路',29.30,844,580,''),('国际部东路',29.60,978.4,624,''),('东广场',29.60,881.4,681,''),
 ('礼堂西北',29.30,801,732.6,''),('礼堂东',29.60,926.6,803.2,''),('礼堂南',29.10,906.7,875,''),('礼堂西南',28.60,772.6,896,''),
 ('7号宿舍西',34.10,1016.4,566.5,''),('7号宿舍南',34.10,1050,593.6,''),('宿舍区东北角',34.10,1213.7,581.6,''),
 ('7号宿舍东南',34.10,1144.3,632,''),('7、8号宿舍之间',35.10,1083.6,647.6,''),('8号宿舍南',35.10,1050.5,732,''),
 ('9号宿舍北',34.10,1036,757.3,''),('9号宿舍西北',34.10,966.5,768.8,''),('9号宿舍西南',34.10,963.6,815,''),('宿舍区东南角',34.10,1109,828.8,'')]

# ---------------------------------------------------------------- 分区
ZONES = []
SITE = '总平面 zhzx_yuhua_site_0d.jpg'
def lerp(axis, *pts):
    pts = sorted(pts); a, b = [p[0] for p in pts], [p[1] for p in pts]
    f = lambda x, y: float(np.interp(x if axis == 'x' else y, a, b))
    f.breaks = [(axis, v) for v in a]
    return f
def zone(name, poly, z, kind='铺装', src=True, basis=SITE, sure='标高有图，边线按图描', todo='', group=None, floor=None):
    """z 为绝对标高、函数或 None（None = 顺接四周的坡地）。src=False 时不带动旁边的坡地。"""
    poly = [(round(x, 3), round(y, 3)) for x, y in poly]
    area = sum(a*d-b*c for (a, b), (c, d) in zip(poly, poly[1:]+poly[:1]))
    if area < 0: poly.reverse()
    ZONES.append(dict(name=name, poly=poly, z=z, kind=kind, src=src and z is not None, basis=basis, sure=sure, todo=todo, group=group or name, floor=floor))
def rect(x, y, u, v): return [(x, y), (u, y), (u, v), (x, v)]
def stairs(name, axis, p0, sign, n, tread, z0, z1, lo, hi, **kw):
    """n 级踢面、n-1 个踏面，从 p0 沿 axis 的 sign 方向上行。返回最后一级踢面的位置。"""
    for i in range(1, n):
        a, b = sorted((p0+sign*tread*(i-1), p0+sign*tread*i))
        r = rect(a, lo, b, hi) if axis == 'x' else rect(lo, a, hi, b)
        zone(f'{name}_{i:02d}', r, z0+(z1-z0)*i/n, '台阶', False, group=name, **kw)
    STAIRS.append(dict(name=name, axis=axis, p0=p0, sign=sign, n=n, tread=tread, z0=z0, z1=z1, mid=(lo+hi)/2))
    return p0+sign*tread*(n-1)
STAIRS = []

WEST = [(-136,-255),(-129,-200),(-122.8,-150),(-112.5,-60),(-109.5,-40),(-105.5,-10),(-104,0),(-100.3,30),(-96.5,60),(-92.5,90),(-91.3,100),(-90,110),
        (-86.5,115),(-82,118.2),(-77,119),(-60,117),(-40,114.3),(-20,111.7),(0,109.3),(20,106.6),(40,104),(60,101.3),(80,99),(84,98.5),(88,96.5),(91,93.5),(92.2,90),
        (92.2,-167),(80,-172.8),(60,-182.5),(40,-192),(25,-199.5),(0,-210),(-20,-218),(-50,-229),(-80,-239.5),(-100,-245.5)]
WEST_OUT = [22.92,23.46,24.0,24.95,25.15,25.44,25.55,25.95,26.33,26.75,26.90,27.05,
            27.0,27.2,27.35,27.65,28.0,28.38,28.74,29.04,29.31,29.58,29.84,29.9,29.95,30.0,30.02,
            28.24,28.05,27.6,27.05,26.63,25.95,25.6,25.1,24.7,24.0]
EAST = [(116,61.5),(116,-153.7),(125,-149.5),(140,-142.3),(160,-131.8),(180,-121),(200,-111.3),(220,-100.5),(240,-90.5),(260,-80.5),(277,-72),
        (275.5,-66),(272,-57),(269.5,-44),(268.3,-30),(268.5,-18),(270,-7),(273,5),(277,18),(282,31),(288,45),(292,54),(292,57),(290,60.5),(281,60.5),(149.5,61.3)]
def s_ring(x): return float(np.interp(x, [120,129,184.5,188.4,262], [28.60,28.60,29.10,29.10,34.10]))
def n_ring(x): return float(np.interp(x, [126,149.5,281], [30.40,30.70,34.10]))
EAST_OUT = [30.4]+[s_ring(p[0]) for p in EAST[1:10]]+[34.1]*14+[34.1,30.7]
def offset(p, d):
    out = []; n = len(p)
    s = 1 if sum(a*e-b*c for (a, b), (c, e) in zip(p, p[1:]+p[:1])) > 0 else -1
    for i in range(n):
        a, b, c = Vector(p[i-1]), Vector(p[i]), Vector(p[(i+1) % n])
        u, v = (b-a).normalized(), (c-b).normalized()
        m = Vector((u.y, -u.x))+Vector((v.y, -v.x)); m.normalize()
        out.append(tuple(b+m*s*d/max(.5, m.dot(Vector((u.y, -u.x))))))
    return out
def along(p, h):
    """按离红线最近的点取高，用于红线外的人行道边。"""
    A = np.array(p, float); B = np.roll(A, -1, 0); H = np.array(h, float); K = np.roll(H, -1)
    def f(x, y):
        d = B-A; t = np.clip(((x-A[:, 0])*d[:, 0]+(y-A[:, 1])*d[:, 1])/(d**2).sum(1), 0, 1)
        q = A+d*t[:, None]; i = np.argmin((q[:, 0]-x)**2+(q[:, 1]-y)**2)
        return float(H[i]+(K[i]-H[i])*t[i])
    return f
GUESS = '推定'
SLOPE = '两端标高有图，中间按均匀直坡推定'
BANK = '无标高，按四周地面顺接推定'

# --- 校外
zone('校外_西区红线外人行道边', offset(WEST, 3), along(WEST, WEST_OUT), '道路', sure='经八路、竹苑路中线标高有图，红线边标高推定；南侧顺接校内', todo='红线外人行道实测标高')
zone('校外_东区红线外边带', offset(EAST, 3), along(EAST, EAST_OUT), '坡地', sure=GUESS, todo='东、北、南三面红线外地面标高')
road = lerp('y', (110,30.16), (52,29.80), (-35,29.10), (-128,28.51), (-166,28.24), (-176,28.17))
zone('校外_育德路', rect(92.2,-172,116,100), road, '道路', sure=SLOPE)

# --- 西区
zone('西区_坡地', WEST, None, '坡地', sure=BANK, todo='绿化坡面的实际起伏')
zone('西区_西环路', [(-101.5,0),(-97.5,30),(-93.7,60),(-89.7,90),(-88.3,100),(-87.3,110),(-84.6,114.6),(-80,117),(-80,111),(-83,107),(-84.5,100),(-86.6,85),(-89,60),(-93.2,30),(-95.5,0),(-97,-3),(-102,-3)],
     lerp('y', (108,27.30), (-2.7,25.60)), '道路', sure=SLOPE)
zone('西区_北环路', [(-80,111),(-80,117),(-76,117),(-12.7,107.2),(-12.7,103.3),(-20,105),(-76,111.9)], lerp('x', (-80,27.30), (-12.7,28.60)), '道路', sure=SLOPE)
zone('西区_北门内路口', [(-12.7,72),(-1.5,72),(-1.5,105.8),(-12.7,107.2)], 28.60, '道路')
zone('西区_北门口', [(-1.5,104),(8,104),(8,108.2),(-1.5,109.5)], lerp('y', (104,28.65), (109,28.78)), '道路', sure=SLOPE)
zone('西区_25_60地面', [(-93,-1.6),(-30,-1.6),(-30,-6.5),(-12.7,-6.5),(-12.7,-1.5),(9.34,-1.5),(13,-9),(13,-60),(19.7,-60),(19.7,-186.5),(12,-192),(-10,-205.5),(-20,-205.5),(-20,-60),(-80,-50),(-80,-8),(-93,-8)], 25.60,
     basis=SITE+'；行政楼、教学楼、STREAM 一层平面')
def oval(x, y, r, h, n=32): return [(x+r*cos(pi*i/n), y+q+r*sin(pi*i/n)) for j, q in [(0, h), (n, -h)] for i in range(j, j+n+1)]
zone('西区_田径场', oval(-64.2,-140,48,39.7), 25.60, '运动场')
zone('西区_器械活动区', rect(-127.5,-216.8,-109.8,-205), 25.60, '运动场', False, sure='无标高，按田径场推定', todo='器械区标高')
zone('西区_网球场坡道', rect(-109.8,-216.8,-99.5,-205), lerp('y', (-216.8,24.10), (-205,25.60)), '铺装', sure='两端标高有图，图上无坡道标注，位置推定', todo='网球场与田径场之间怎么连')
zone('西区_网球场', rect(-129.5,-241,-99.5,-216.8), 24.10, '运动场')
zone('西区_西门', [(-108,-40.8),(-85.8,-40.8),(-85.8,-28),(-106.5,-28)], 25.10, '道路')
zone('西区_西地库坡道', rect(-92.7,-28,-85.8,-12), lerp('y', (-28,25.10), (-12,22.70)), '坡道', False, sure='位置有图，坡度按 15% 推定', todo='地库坡度和洞口尺寸')
zone('西区_教学楼院子', [(-93,3.5),(-12.7,3.5),(-12.7,101.6),(-35.7,101.6),(-35.7,103.8),(-73.5,108.6),(-73.5,101.6),(-83,101.6),(-83,86.6),(-86,86.6),(-86,26.3),(-93,26.3)], 26.60, '铺装', False, basis=SITE+'；教学楼一层平面')
zone('西区_教学楼南坡', rect(-93,-1.6,-30,3.5), lerp('y', (-1.6,25.60), (3.5,26.60)), '坡地', basis='教学楼一层平面 26.600、25.600', sure=SLOPE)
zone('西区_教学楼东南入口坡', rect(-30,-6.5,-12.7,3.2), lerp('y', (2,26.30), (-6.5,25.60)), '铺装', basis='教学楼一层平面 26.300、25.600', sure=SLOPE, todo='坡道起止位置')
zone('西区_教学楼东南入口踏步', rect(-30,3.2,-12.7,3.5), 26.45, '台阶', False, basis='教学楼一层平面')
lane = lerp('y', (72,28.60), (-1.5,25.60))
zone('西区_教学楼与STREAM间路', [(-12.7,-1.5),(-.64,-1.5),(-.64,2.83),(-3,2.83),(-3,72),(-12.7,72)], lane, '道路', basis=SITE+'；教学楼一层平面 26.300（y=16 处直线插值为 26.31）', sure='三个标高点共线，坡度可信')
zone('西区_STREAM北路', rect(-1.5,70,38,75), lerp('x', (-1.5,28.60), (38,29.60)), '道路', sure=SLOPE)
PLAZA = [(-3,2.83),(-.64,2.83),(-.64,-5.59),(9.34,-5.59),(9.34,-8.11),(12.4,-8.11),(12.4,-17.9),(12.2,-17.9),(12.2,-44.2),(12.4,-44.2),(12.4,-53.35),(11.3,-53.35),(11.3,-60.9),(17.2,-60.9),(17.2,-57.8),
         (78,-57.8),(78,76.5),(50,76.5),(38,75),(38,63.5),(-3,63.5)]
zone('西区_STREAM台地与南广场', PLAZA, 29.60, basis=SITE+'；STREAM 一层平面多处 29.600')
def enter(x0, x1, inner):
    f = lambda x, y: inner+(road(x, y)-inner)*(x-x0)/(x1-x0)
    f.breaks = road.breaks; return f
zone('西区_育德路人行入口', rect(78,-52.5,92.2,-5), enter(78,92.2,29.60), '铺装', sure=SLOPE)
zone('西区_STREAM东路', rect(78,4.5,90.5,68), 29.30, '道路', basis=SITE+'；STREAM 一层平面 29.300')
south_e = lerp('y', (-66,29.30), (-94,28.60), (-125,28.45), (-166,28.30))
zone('西区_食堂东路', [(78.8,-62),(90.5,-62),(90.5,-166),(84,-169),(73.3,-166.5),(73.3,-113),(78.8,-113)], south_e, '道路', sure=SLOPE)
zone('西区_食堂与训练馆间西口', rect(19.7,-132.2,28,-124.7), 25.60, basis=SITE, sure='无标高，按西侧 25.60 推定', todo='连接体西口标高')
zone('西区_南环路', [(-12,-211.5),(25,-196.8),(60,-180.3),(84,-169),(81,-164.5),(60,-175.3),(25,-191.8),(-12,-206.3)], lerp('x', (-12,25.60), (73,28.30)), '道路', sure=SLOPE)
CANTEEN = '食堂体育馆二层平面；'+SITE
zone('西区_食堂东坡道', rect(73.3,-96,78.8,-66.2), lerp('y', (-66.2,29.20), (-96,25.60)), '坡道', False, basis=CANTEEN, sure='起点和下沉院标高有图，坡长推定（约 12%）', todo='坡道终点位置')
zone('西区_食堂东下沉院', rect(73.3,-113,78.8,-96), 25.60, '铺装', False, basis=CANTEEN)
zone('西区_北地库坡道', [(0,104),(0,81),(5.5,75.5),(8,81),(8,104)], lerp('y', (104,28.65), (75.5,24.20)), '坡道', False, sure='位置有图，坡底按地库地面 24.20 推定（约 15.6%）', todo='地库坡度和洞口尺寸')

# --- 西区台阶（级数由相邻标高和踏步线核对）
S1 = 'STREAM 一层平面 26.933 / 28.414 / 29.600；行政楼一层平面'
for tag, lo, hi in (('西北大台阶', -17.9, -8.11), ('西南大台阶', -53.35, -45.0)):
    kw = dict(basis=S1, sure='标高、级数和踏步位置都与图相符' if tag == '西北大台阶' else '下段有图，上两跑按北侧对称')
    n = '西区_'+tag
    a = stairs(n+'_1跑','x',.5,1,9,.3,25.60,26.933,lo,hi,**kw); zone(n+'_1平台', rect(a,lo,5.5,hi), 26.933, '台阶', False, group=n+'_平台', **kw)
    a = stairs(n+'_2跑','x',5.5,1,10,.3,26.933,28.414,lo,hi,**kw); zone(n+'_2平台', rect(a,lo,10.3,hi), 28.414, '台阶', False, group=n+'_平台', **kw)
    stairs(n+'_3跑','x',10.3,1,8,.3,28.414,29.60,lo,hi,**kw)
# 通往地下层门的下行踏步：从 25.60 下到 24.18
for i in range(1, 9): zone(f'西区_地下层踏步_{i:02d}', rect(3.2+.33*(i-1),-8.11,3.2+.33*i,-5.59), 25.60-1.42*i/9, '台阶', False, group='西区_地下层踏步', basis='行政楼一层平面 24.180')
zone('西区_地下层门前', rect(3.2+.33*8,-8.11,9.34,-5.59), 24.18, '台阶', False, basis='行政楼一层平面 24.180')
# 报告厅屋面平台的东缘和通往广场的整排台阶
zone('西区_报告厅东缘平台', rect(7.9,-44.2,9.5,-17.9), 31.05, '台阶', False, basis='STREAM 一层平面 31.050、南立面 31.050')
stairs('西区_报告厅东台阶','x',12.2,-1,10,.3,29.60,31.05,-44.2,-17.9, basis='STREAM 南立面、'+SITE, sure='标高有图，级数按 0.145 m 推算')
# 食堂西北台阶：25.60 -> 29.60
kw = dict(basis=CANTEEN, sure='位置和三跑有图，级数按 0.148 m 推算')
h = 4/27
a = stairs('西区_食堂西北台阶_1跑','y',-73.0,1,9,.3,25.60,25.60+9*h,11.3,14.6,**kw); zone('西区_食堂西北台阶_1平台', rect(11.3,a,14.6,-68.2), 25.60+9*h, '台阶', False, group='西区_食堂西北台阶_平台', **kw)
a = stairs('西区_食堂西北台阶_2跑','y',-68.2,1,9,.3,25.60+9*h,25.60+18*h,11.3,14.6,**kw); zone('西区_食堂西北台阶_2平台', rect(11.3,a,14.6,-63.3), 25.60+18*h, '台阶', False, group='西区_食堂西北台阶_平台', **kw)
stairs('西区_食堂西北台阶_3跑','y',-63.3,1,9,.3,25.60+18*h,29.60,11.3,14.6,**kw)
# 主席台看台：25.60 -> 28.70
kw = dict(basis='食堂体育馆二层平面 2.950（28.700）', sure='标高、三跑各 6 踏面有图')
h = 3.1/21; lo, hi = -148.9, -133.0
a = stairs('西区_主席台_1跑','x',-8.95,1,7,.3,25.60,25.60+7*h,lo,hi,**kw); zone('西区_主席台_1平台', rect(a,lo,-4.65,hi), 25.60+7*h, '台阶', False, group='西区_主席台_平台', **kw)
a = stairs('西区_主席台_2跑','x',-4.65,1,7,.3,25.60+7*h,25.60+14*h,lo,hi,**kw); zone('西区_主席台_2平台', rect(a,lo,-.3,hi), 25.60+14*h, '台阶', False, group='西区_主席台_平台', **kw)
stairs('西区_主席台_3跑','x',-.3,1,7,.3,25.60+14*h,28.70,lo,hi,**kw)
zone('西区_主席台_台面', rect(1.5,lo,7.85,hi), 28.70, '台阶', False, group='西区_主席台_平台', **kw)
zone('西区_主席台_东侧平台', rect(7.85,-139.78,9.75,hi), 28.70, '台阶', False, group='西区_主席台_平台', **kw)
a = stairs('西区_主席台南梯_1跑','y',-147.3,1,11,.28,25.60,25.60+11*h,7.85,9.75,**kw); zone('西区_主席台南梯_平台', rect(7.85,a,9.75,-142.3), 25.60+11*h, '台阶', False, **kw)
stairs('西区_主席台南梯_2跑','y',-142.3,1,10,.28,25.60+11*h,28.70,7.85,9.75,**kw)
# 食堂东侧
kw = dict(basis=CANTEEN, sure='位置有图，级数按 0.146 m 推算')
t = south_e(0,-112.5); m = (25.60+t)/2
a = stairs('西区_下沉院台阶_1跑','y',-106.0,-1,10,.28,25.60,m,77.5,78.8,**kw); zone('西区_下沉院台阶_平台', rect(77.5,-109.52,78.8,a), m, '台阶', False, **kw)
a = stairs('西区_下沉院台阶_2跑','y',-109.52,-1,10,.28,m,t,77.5,78.8,**kw); zone('西区_下沉院台阶_顶', rect(77.5,-113,78.8,a), t, '台阶', False, **kw)

# --- 东区
zone('东区_坡地', EAST, None, '坡地', sure=BANK, todo='绿化坡面的实际起伏')
zone('东区_东广场', [(130,-3.8),(178,-3.8),(178,4.5),(181,5.5),(193.2,5.5),(193.2,-61),(190.5,-61),(190.5,-75),(188.4,-75),(188.4,-80),(179.2,-80),(179.2,-66.2),(174.4,-66.2),(174.4,-57.4),(130,-57.4)], 29.60)
zone('东区_育德路人行入口', rect(116,-52.5,130,-5), enter(130,116,29.60), '铺装', sure=SLOPE)
zone('东区_国际部西路', [(117.5,5),(126,5),(126,53),(117.5,59.8)], lerp('y', (10,29.30), (53,30.40)), '道路', sure=SLOPE, todo='西北角标高 30.10 或 30.40')
zone('东区_北环路', [(117.5,59.8),(126,53),(180,53),(188.3,56),(195.5,55.5),(277,55.5),(283,50),(288,55),(288,59.5)], lerp('x', (126,30.40), (149.5,30.70), (281,34.10)), '道路', sure=SLOPE, todo='国际部东北至宿舍东北角之间没有标高点')
zone('东区_宿舍西北角坡地', [(188.3,48),(190.5,48),(196.5,55),(196.5,56),(188.3,56)], lerp('x', (126,30.40), (149.5,30.70), (281,34.10)), '坡地', sure=GUESS)
e_road = lerp('y', (7,29.60), (54,n_ring(184)))
zone('东区_国际部东路', [(181,5.5),(188.3,5.5),(188.3,56),(180,53)], e_road, '道路', sure=SLOPE)
zone('东区_礼堂西路', [(117.5,-62),(127.1,-62),(127.1,-136),(120,-141),(117.5,-141)], lerp('y', (-62,29.30), (-135,28.60)), '道路', sure=SLOPE)
zone('东区_礼堂东路', [(179.2,-80),(188.4,-80),(188.4,-106.4),(179.2,-110.6)], lerp('y', (-80,29.60), (-106.4,29.10)), '道路', sure=SLOPE)
sr = lerp('x', (120,28.60), (129,28.60), (184.5,29.10), (188.4,29.10), (262,34.10))
zone('东区_南环路', [(120,-149.3),(140,-140),(160,-129.6),(184,-116.9),(200,-109.3),(220,-98.4),(240,-88.4),(262,-77.5),(262,-69.5),(248,-78),(197.7,-103.5),(188.4,-106.4),(179.2,-110.6),(175,-112.5),(139,-130.5),(127.1,-136),(120,-141)], sr, '道路', sure=SLOPE+'；礼堂东南到宿舍东南角约 6.8%')
zone('东区_宿舍东环路', [(288,55),(283,38),(278,25),(273,11),(269,-1),(266.8,-12),(266.4,-25),(267,-40),(268.5,-55),(272,-66),(272,-71),(262,-77.5),(262,-69.5),(265.5,-62),(263.5,-48),(262.6,-36),(262.6,-22),(263.6,-10),(266.5,4),(270.5,18),(275,33),(279,47),(277,56),(283,50)], 34.10, '道路')
def bench(low, f, brk):
    g = lambda x, y: low(x, y)+f*(34.10-low(x, y)); g.breaks = brk; return g
kw = dict(kind='挡墙平台', src=False, sure='挡墙线有图，中间平台标高按等分推定', todo='宿舍区分级挡墙各级标高')
zone('东区_宿舍南挡墙_1级', [(190.5,-61),(193.2,-61),(193.2,-70),(248.5,-74.7),(197.7,-101),(188.4,-95),(188.4,-75),(190.5,-75)], bench(sr,1/3,sr.breaks), **kw)
zone('东区_宿舍南挡墙_2级', [(192.3,-61),(193.2,-61),(193.2,-70),(248,-74.7),(229,-82.5),(228,-81),(215.5,-87.2),(216.3,-89.5),(201,-97),(190.4,-90.5),(190.4,-79.3),(192.3,-79.3)], bench(sr,2/3,sr.breaks), **kw)
zone('东区_宿舍西挡墙_1级', [(188.3,5.5),(190.4,5.5),(190.4,12.5),(192.4,12.5),(192.4,27.5),(190.5,27.5),(190.5,50.5),(188.4,48.5),(188.4,26),(190.4,26),(190.4,15.5),(188.3,15.5)], bench(e_road,1/2,e_road.breaks), **kw)
zone('东区_宿舍北台地', [(190.4,5.5),(197,5.5),(197,26),(225.5,26),(225.5,19.7),(239.5,19.7),(239.5,15.5),(262.5,15.5),(262.5,27.5),(271,27.5),(275,33),(279,47),(277,55.5),(195.5,55.5),(190.5,50.5),(190.5,27.5),(192.4,27.5),(192.4,12.5),(190.4,12.5)], 34.10)
zone('东区_宿舍南台地', [(193.2,-42.3),(206.8,-42.3),(206.8,-41),(216.5,-41),(216.5,-40.1),(229.5,-40.1),(229.5,-45.4),(261,-45.4),(263,-48),(265.5,-62),(262,-69.5),(248.5,-74.7),(241.5,-74.8),(233,-79),(231.5,-77.5),(214.5,-86.5),(215.5,-88.5),(204,-94),(191.5,-86.5),(191.5,-80.3),(193.2,-80.3)], 34.10)
zone('东区_宿舍中台地', [(193.2,5.5),(197,5.5),(197,26),(222.4,26),(222.4,14),(225.5,14),(225.5,17.9),(239.5,17.9),(239.5,15.5),(262.5,15.5),(261,-5),(259.8,-20),(259,-33),(254.5,-33),(254.5,-45.4),(229.5,-45.4),(229.5,-38.3),(216.5,-38.3),(216.5,-41),(206.8,-41),(206.8,-40.5),(193.2,-40.5)], 35.10)
kw = dict(basis=SITE, sure='两端标高有图，坡道长 12 m 与 1:12 相符')
zone('东区_宿舍北坡道', rect(222.4,14,225.5,26), lerp('y', (14,35.10), (26,34.10)), '坡道', False, **kw)
zone('东区_宿舍东北坡道', rect(262.5,15.5,270,27.5), lerp('y', (15.5,35.10), (27.5,34.10)), '坡道', False, **kw)
zone('东区_宿舍东南坡道', rect(254.5,-45.4,261,-33), lerp('y', (-33,35.10), (-45.4,34.10)), '坡道', False, **kw)
kw = dict(sure='位置和两端标高有图，级数按 0.143 m 推算')
stairs('东区_宿舍北台阶','y',19.7,-1,7,.3,34.10,35.10,225.5,239.5,**kw)
stairs('东区_宿舍西南台阶','y',-42.3,1,7,.3,34.10,35.10,193.2,206.8,**kw)
stairs('东区_宿舍东南台阶','y',-40.1,1,7,.3,34.10,35.10,216.5,229.5,**kw)
kw = dict(basis=SITE+'；全校剖面 29.6 → 35.1', sure='三跑位置和两端标高有图，共 37 级按 0.149 m 推算')
h = 5.5/37; lo, hi = -41, -20
a = stairs('东区_钟塔大台阶_1跑','x',172,1,12,.3,29.60,29.60+12*h,lo,hi,**kw); zone('东区_钟塔大台阶_1平台', rect(a,lo,177,hi), 29.60+12*h, '台阶', False, group='东区_钟塔大台阶_平台', **kw)
a = stairs('东区_钟塔大台阶_2跑','x',177,1,12,.3,29.60+12*h,29.60+24*h,lo,hi,**kw); zone('东区_钟塔大台阶_2平台', rect(a,lo,182.3,hi), 29.60+24*h, '台阶', False, group='东区_钟塔大台阶_平台', **kw)
a = stairs('东区_钟塔大台阶_3跑','x',182.3,1,13,.3,29.60+24*h,35.10,lo,hi,**kw); zone('东区_钟塔大台阶_顶平台', rect(a,lo,193.2,hi), 35.10, '台阶', False, group='东区_钟塔大台阶_平台', **kw)
# 国际部内院
kw = dict(basis='国际部教学楼一层平面 +0.950 / -0.150；'+SITE)
zone('东区_国际部内院北', rect(137.3,31.6,177.2,37.1), 30.70, **kw)
zone('东区_国际部内院南', rect(137.3,14.6,177.2,19.7), 29.60, **kw)
zone('东区_国际部内院西', rect(137.3,19.7,141.8,29.8), 29.60, **kw)
stairs('东区_国际部内院西台阶','y',29.8,1,7,.3,29.60,30.70,137.3,141.8, sure='六个踏面有图', basis=kw['basis'])
zone('东区_国际部内院绿坡', [(141.8,19.7),(162,19.7),(153,31.6),(141.8,31.6)], lerp('y', (19.7,29.60), (31.6,30.70)), '坡地', False, sure=SLOPE, **kw)
stairs('东区_国际部内院看台','y',20.6,1,7,1.83,29.60,30.70,153,169.9, sure='退台位置有图，级数推定', todo='看台级数和每级高度', basis=kw['basis'])
zone('东区_国际部内院绿坡边', [(153,19.7),(162,19.7),(153,31.6)], lerp('y', (19.7,29.60), (31.6,30.70)), '坡地', False, group='东区_国际部内院绿坡', sure=SLOPE, **kw)
zone('东区_国际部内院东坡', rect(169.9,19.7,177.2,31.6), lerp('y', (19.7,29.60), (31.6,30.70)), '铺装', sure='无标高，按两端顺接推定', todo='内院东侧怎么走', **kw)

# --- 各楼预留位置（顶面为首层 ±0.00）
def reserve(b, polys, z, h, floors, basis=SITE, todo='', sure='轮廓和 ±0.00 按图'):
    for i, p in enumerate(polys): zone(f'预留_{b}_{i+1}', p, z, '预留', False, group='预留_'+b, basis=basis, todo=todo, sure=sure, floor=dict(H=h, floors=floors))
reserve('教学楼', [rect(-82.7,86.6,-12.7,101), rect(-85.8,49.5,-12.7,63.6), rect(-92.9,5.5,-12.7,19.7), rect(-21.8,19.7,-12.7,49.5), rect(-21.8,63.6,-12.7,86.6)], 26.75, 20.25, 5, SITE+'；教学楼一层平面', '北楼一层为架空车库；南院东侧通往二层的大台阶随楼做')
reserve('行政楼', [rect(-74.9,-44.8,-29.7,-16.2)], 25.75, 17.35, 4, SITE+'；行政楼一层平面', '东南角通往二层平台的室外梯随楼做')
reserve('报告厅', [rect(-10,-44.2,7.9,-18.3)], 25.75, 5.30, 1, '行政楼一层平面；STREAM 南立面', '屋面是 31.05 的公共平台，厅内地面逐级下降')
reserve('食堂体育馆', [[(17.2,-57.8),(73.3,-57.8),(73.3,-126.8),(36,-126.8),(36,-124.7),(17.2,-124.7)], rect(28,-132.2,63.5,-124.7)], 25.75, 22.9, 4, CANTEEN, '北面一层埋在 29.60 广场以下，北入口在二层；与训练馆之间为室内连接体')
reserve('训练馆', [[(19.7,-132.2),(73.3,-132.2),(73.3,-165),(19.7,-191)]], 25.75, None, 1, CANTEEN, '主层 28.75，西侧看台连桥随楼做')
reserve('国际部', [rect(127.9,-3.8,177.2,14.6), rect(127.9,14.6,137.3,29.8)], 29.75, 16.85, 4, SITE+'；国际部一层平面')
reserve('国际部_北楼', [rect(127.9,37.1,177.2,51.2), rect(127.9,29.8,137.3,37.1)], 30.85, 16.85, 4, SITE+'；国际部一层平面 +1.100')
reserve('礼堂', [[(127.1,-57.4),(174.4,-57.4),(174.4,-66.2),(179.2,-66.2),(179.2,-99.6),(174.6,-99.6),(174.6,-109.9),(127.1,-132.3)]], 29.75, 15.65, 2, SITE+'；报告厅一层平面（即千人礼堂）', '观众厅和舞台低于 ±0.00，下挖随楼做')
reserve('7号宿舍', [rect(200.5,31.6,230,50.2), rect(222.3,27.2,244.2,47.3), rect(236.7,31.6,273,50.2)], 34.25, 23.55, 6)
reserve('8号宿舍', [rect(208.3,-20.5,230.5,-2.1), rect(222.7,-19.5,237.5,-5), rect(230.5,-15.6,259.5,2.7), rect(227.5,-2.1,230.5,5)], 35.25, 23.55, 6)
reserve('9号宿舍', [rect(200.5,-70.6,230,-52.1), rect(229.5,-65.8,258.9,-47.4), [(207.7,-70.6),(232.3,-65.8),(232.3,-72.6),(207.7,-84.6)]], 34.25, 23.55, 6, SITE+'；9# 宿舍楼一层平面')
reserve('钟塔', [rect(192,-33,197,-28)], 35.25, 21.25, None, SITE, '图上只有文字没有清楚的轮廓，沿用旧模型位置', '±0.00 按图，位置和尺寸推定')
for side, r in (('西大门', rect(78.6,-45.6,84.4,-11.2)), ('东大门', rect(123.5,-45.2,129.8,-11))):
    f = enter(78,92.2,29.60) if side == '西大门' else enter(130,116,29.60)
    reserve(side, [r], f, 7.80, None, SITE, '门卫 ±0.00 为 29.45，地面随入口坡道')
# STREAM 自带楼板（顶 29.75，底 29.57），下面只留基座；东西两侧补到墙根
zone('STREAM_基座', [(.1,2),(77.7,2),(77.7,59.4),(29.5,59.4),(29.5,62.4),(.1,62.4)], 29.60, '基座', False, basis='STREAM 一层平面 ±0.000 = 29.750')
for n, a, b in (('西',-.2,.1), ('东',77.7,78.0)): zone(f'STREAM_{n}墙基座', rect(a,2,b,59.4), 29.74, '基座', False, group='STREAM_基座', basis='STREAM 一层平面 ±0.000 = 29.750')
for i, z in enumerate((29.45, 29.60, 29.75)): zone(f'西区_STREAM东门踏步_{i+1}', rect(78,15.7+.3*i,80.3-.3*i,20.7-.3*i), z, '台阶', False, group='西区_STREAM东门踏步', basis='STREAM 一层平面 -0.450 = 29.300')
kw = dict(basis='食堂体育馆二层平面 2.700、4.500', sure='标高和位置有图')
a = stairs('西区_食堂后勤台阶','x',76.0,-1,12,.28,28.47,30.25,-118.1,-114.6,**kw); zone('西区_食堂后勤台阶_顶', rect(71.5,-118.1,a,-114.6), 30.25, '台阶', False, **kw)
kw = dict(basis=SITE+' 28.75（3.00）', sure='标高有图，级数推定')
a = stairs('西区_训练馆东台阶','x',77.0,-1,3,.3,28.32,28.75,-165,-156.5,**kw); zone('西区_训练馆东台阶_顶', rect(73.3,-165,a,-156.5), 28.75, '台阶', False, **kw)

# ---------------------------------------------------------------- 三角网
def inside(P, poly):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool)
    for (a, b), (c, d) in zip(poly, poly[1:]+poly[:1]):
        if b == d: continue
        m = (b > y) != (d > y); r ^= m & (x < (c-a)*(y-b)/(d-b)+a)
    return r
def solve(extra=()):
    V, E, idx = [], [], {}
    def vid(p):
        k = (round(p[0], 3), round(p[1], 3))
        if k not in idx: idx[k] = len(V); V.append(Vector(k))
        return idx[k]
    def seg(a, b, step=6.):
        n = max(1, int(hypot(a[0]-b[0], a[1]-b[1])/step+.999)); q = [vid((a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n)) for i in range(n+1)]
        E.extend((i, j) for i, j in zip(q, q[1:]) if i != j)
    for z in ZONES:
        for a, b in zip(z['poly'], z['poly'][1:]+z['poly'][:1]): seg(a, b)
        xs, ys = zip(*z['poly'])
        for ax, v in getattr(z['z'], 'breaks', []):
            if ax == 'x' and min(xs) < v < max(xs): seg((v, min(ys)), (v, max(ys)), 1e9)
            if ax == 'y' and min(ys) < v < max(ys): seg((min(xs), v), (max(xs), v), 1e9)
    for p in extra: vid(p)
    g = np.array([(x, y) for x in np.arange(-135.3, 292, 5) for y in np.arange(-253.7, 120, 5)])
    top = np.full(len(g), -1)
    for i, z in enumerate(ZONES): top[inside(g, z['poly'])] = i
    for p, i in zip(g, top):
        if i >= 0 and ZONES[i]['z'] is None: vid(p)
    v, _, f, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-4)
    P = np.array(v); F = np.array([t for t in f])
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])
    F[ar < 0] = F[ar < 0][:, ::-1]
    F = F[np.abs(ar) > 1e-7]
    C = P[F].mean(1); T = np.full(len(F), -1)
    for i, z in enumerate(ZONES): T[inside(C, z['poly'])] = i
    keep = T >= 0
    return P, F[keep], T[keep]
def height(i, x, y):
    z = ZONES[i]['z']; return z(x, y) if callable(z) else z
FILL = {i for i, z in enumerate(ZONES) if z['z'] is None}
def fill():
    """坡地：接到四周地面的点取其标高，其余点解拉普拉斯方程，得到平顺的过渡。"""
    tri = [f for t, f in zip(T, F) if t in FILL]
    vs = sorted({int(v) for f in tri for v in f}); k = {v: i for i, v in enumerate(vs)}; n = len(vs)
    A = np.zeros((n, n)); b = np.zeros(n)
    for e in {tuple(sorted((int(f[i]), int(f[i-1])))) for f in tri for i in range(3)}:
        i, j = k[e[0]], k[e[1]]; w = 1/max(.05, np.linalg.norm(P[e[0]]-P[e[1]]))
        A[i, i] += w; A[j, j] += w; A[i, j] -= w; A[j, i] -= w
    for v in vs:
        if v in srcs: i = k[v]; A[i] = 0; A[i, i] = 1; b[i] = max(srcs[v])
    s = np.linalg.solve(A, b)
    for t, f in zip(T, F):
        if t in FILL:
            for v in f: Z[t, v] = s[k[int(v)]]
def edge_map():
    e = {}
    for t, f in zip(T, F):
        for a, b in zip(f, np.roll(f, -1)): e.setdefault((min(a, b), max(a, b)), []).append((t, a, b))
    return e
extra = []
for turn_ in range(8):       # 相邻分区一端高一端低时，在等高点加顶点重剖，直到没有交叉
    P, F, T = solve(extra)
    Z, srcs = {}, {}         # Z: (分区, 顶点) -> 绝对标高
    for t, f in zip(T, F):
        if t in FILL: continue
        for v in f:
            if (t, v) not in Z: Z[t, v] = height(t, *P[v])
            if ZONES[t]['src']: srcs.setdefault(int(v), []).append(Z[t, v])
    fill(); edges = edge_map(); more = []
    for s_ in edges.values():
        if len(s_) == 2 and s_[0][0] != s_[1][0]:
            (t, a, b), (r_, _, _) = s_; d0, d1 = Z[t, a]-Z[r_, a], Z[t, b]-Z[r_, b]
            if d0*d1 < 0 and min(abs(d0), abs(d1)) > 2e-3: more.append(tuple(P[a]+(P[b]-P[a])*d0/(d0-d1)))
    print('等高点', turn_, len(more))
    if not more: break
    extra += more

# ---------------------------------------------------------------- 网格数据：顶面按分区组，立面归高的一侧
mesh = {}
def part(name): return mesh.setdefault(name, dict(v=[], k={}, f=[], m=[]))
def face(o, pts, m):
    ids = []
    for p in pts:
        k = tuple(round(float(c), 4) for c in p)
        if k not in o['k']: o['k'][k] = len(o['v']); o['v'].append(k)
        if not ids or o['k'][k] != ids[-1]: ids.append(o['k'][k])
    if len(ids) > 1 and ids[0] == ids[-1]: ids.pop()
    if len(set(ids)) >= 3: o['f'].append(ids); o['m'].append(m)
for t, f in zip(T, F): face(part(ZONES[t]['group']), [(*P[v], Z[t, v]-DATUM) for v in f], ZONES[t]['kind'])
def wall(t, a, b, hi, lo):
    """hi、lo 为 a、b 两端的上下标高。面朝低的一侧（顶面逆时针时即外侧）。"""
    q = ZONES[t]; o = part(q['group'] if q['kind'] in ('台阶', '预留', '基座') else '挡墙_'+q['name'])
    pa, pb = P[a], P[b]
    face(o, [(*pa, lo[0]-DATUM), (*pb, lo[1]-DATUM), (*pb, hi[1]-DATUM), (*pa, hi[0]-DATUM)], '踢面' if q['kind'] == '台阶' else '立面')
for (u, w), s in edges.items():
    if len(s) == 1:
        t, a, b = s[0]; wall(t, a, b, (Z[t, a], Z[t, b]), (BOTTOM, BOTTOM)); continue
    (t, a, b), (r, _, _) = s
    if t == r: continue
    d0, d1 = Z[t, a]-Z[r, a], Z[t, b]-Z[r, b]
    if max(abs(d0), abs(d1)) < 1e-4: continue
    if d0+d1 > 0: wall(t, a, b, (Z[t, a], Z[t, b]), (Z[r, a], Z[r, b]))
    else: wall(r, b, a, (Z[r, b], Z[r, a]), (Z[t, b], Z[t, a]))

# ---------------------------------------------------------------- 写入 Blender
def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]) if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    sc = bpy.context.scene
    old = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('ST_')]
    print('单体中非 STREAM 的网格，移除：', [o.name for o in old])
    for o in old: bpy.data.objects.remove(o, do_unlink=True)
    colors = {'道路': ('8E9296', .9), '铺装': ('CFCBC0', .8), '运动场': ('B98A78', .85), '坡地': ('A9A58C', .95), '坡道': ('77797C', .9), '台阶': ('E0DCD1', .75),
              '踢面': ('B9B4A7', .8), '立面': ('B4B1A9', .85), '挡墙平台': ('B8B49F', .9), '预留': ('D9A15B', .8), '基座': ('AAA79F', .85)}
    mats = {}
    for k, (c, r) in colors.items():
        m = bpy.data.materials.new('场地_'+k); m.use_nodes = True
        rgb = [(int(c[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)]; m.diffuse_color = (*rgb, 1)
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = r
        mats[k] = m
    turn = Matrix.Rotation(radians(-15), 4, 'Z'); M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn
    top = bpy.data.collections.new('场地'); sc.collection.children.link(top); cols = {}
    def col(n):
        if n not in cols: cols[n] = bpy.data.collections.new(n); top.children.link(cols[n])
        return cols[n]
    info = {}
    for q in ZONES: info.setdefault(q['group'], q); info.setdefault('挡墙_'+q['name'], q)
    def add(name, v, f, km, q):
        me = bpy.data.meshes.new('ME_'+name); me.from_pydata(v, [], f)
        ks = sorted(set(km))
        for k in ks: me.materials.append(mats[k])
        me.polygons.foreach_set('material_index', [ks.index(k) for k in km]); me.update()
        o = bpy.data.objects.new(name, me); o.matrix_world = M
        kind = q['kind']
        where = '场地_挡墙' if '挡墙' in name else {'台阶': '场地_台阶', '预留': '场地_各楼预留位置', '基座': '场地_STREAM基座'}.get(kind, '场地_地面')
        col(where).objects.link(o)
        o['全校版本'] = VERSION; o['依据'] = q['basis']; o['可信度'] = q['sure']; o['未核实'] = q['todo'] or '无'
        z = q['z']
        if '挡墙' not in name or kind == '挡墙平台':
            zz = [c[2] for c, in zip(v)]; o['绝对标高'] = f"{min(zz)+DATUM:.3f}" if max(zz)-min(zz) < 1e-3 else f"{min(zz)+DATUM:.3f} 至 {max(zz)+DATUM:.3f}"
        if q['floor']:
            o['首层±0.00'] = '随入口坡道' if callable(z) else f'{z:.2f}'
            o['总高H'] = q['floor']['H'] or '图上未标'; o['层数'] = q['floor']['floors'] or '—'
        return o
    for n, d in mesh.items(): add(('' if n.startswith('预留') else '场地_')+n, d['v'], d['f'], d['m'], info[n])
    # STREAM 西侧大楼梯下端的 31.05 平台：架空，单独建板和两根柱
    q = dict(kind='台阶', basis='STREAM 一层平面 31.050、南立面板底 30.850', sure='标高和柱位有图，板厚 0.20 m', todo='报告厅建成后与其屋面相接', z=31.05, floor=None)
    v, f = [], []
    def box(x, y, u, w, a, b):
        i = len(v); v.extend((p, r, h-DATUM) for h in (a, b) for p, r in rect(x, y, u, w))
        f.extend([(i+3, i+2, i+1, i), (i+4, i+5, i+6, i+7)]+[(i+j, i+(j+1) % 4, i+(j+1) % 4+4, i+j+4) for j in range(4)])
    box(-4.6, -17.9, 1.9, -13.8, 30.85, 31.05)
    for x in (-4.0, 0): box(x-.3, -17.5, x+.3, -16.9, 25.60, 30.85)
    add('场地_西区_STREAM西梯下平台', v, f, ['台阶']*len(f), q)
    # 标高点
    PREV.mkdir(parents=True, exist_ok=True)
    for n, z, px, py, note in MARKS:
        x, y = plan(px, py); e = bpy.data.objects.new('标高_'+n, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = 1.5
        e.location = M@Vector((x, y, z-DATUM)); e['绝对标高'] = z; e['依据'] = SITE; e['备注'] = note or '无'; col('场地_标高点').objects.link(e)
    sc.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    for k in list(sc.keys()):
        if k in ('版本', '标高', '建模范围'): del sc[k]
    sc['全校版本'] = VERSION; sc['STREAM版本'] = 'V6.9.2'; sc['标高'] = 'Z=0 对应绝对标高 25.60 m'
    sc['范围'] = '地面、地面上的台阶、挡墙、各楼预留位置和 STREAM V6.9.2。其他楼、天桥、树和场地小品未建。'
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    (PREV/'stairs.json').write_text(json.dumps(STAIRS, ensure_ascii=False, indent=1), encoding='utf-8')
    print('SAVED', out, '分区', len(ZONES), '三角形', len(F), '对象', len(mesh)+1)
if __name__ == '__main__': main()
