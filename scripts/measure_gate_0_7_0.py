"""西大门模型点与照片像素比对，写 previews/Campus_0_7_0/measure.csv。普通 Python：python scripts/measure_gate_0_7_0.py。

横向差 = 像素差 × 距离 ÷ 焦距，只说明垂直视线方向的误差。标“定位”的点参加过机位或尺寸的反算，不能当独立验证。
"""
import csv
from math import hypot
from pathlib import Path

import numpy as np

import gate_plan_0_7_0 as G
import photo_cameras_gate_0_7_0 as P

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_7_0/measure.csv'
S0, S1, S2 = (G.XF, G.YS), (G.XF, G.YS+G.STRIP), (G.XT, G.YS+G.REACH)
N0, N1, N2 = (G.XF, G.YN), (G.XF, G.YN-G.STRIP), (G.XT, G.YN-G.REACH)
A, B = G.GUARD[2], G.GUARD[3]                                  # 门卫斜面
L = hypot(B[0]-A[0], B[1]-A[1])
face = lambda s, z: (A[0]+(B[0]-A[0])*s/L, A[1]+(B[1]-A[1])*s/L, z)
badge = lambda x, y: (S1[0]+(S2[0]-S1[0])*(G.BADGE['s']+x)/G.BEVEL, S1[1]+(S2[1]-S1[1])*(G.BADGE['s']+x)/G.BEVEL, G.BADGE['z']+y)
a1 = lambda x, y: (x/1.9, y/1.9+480)
a2 = lambda x, y: (x/1.9+960, y/1.9+480)
b1 = lambda x, y: (x/1.5, y/1.5+100)
c1 = lambda x, y: (x/2.6, y/2.6+120)
c2 = lambda x, y: (x/2.6+550, y/2.6+300)
d1 = lambda x, y: (x/2.4, y/2.4+200)
R, (w0, w1, w2, w3), W, K = G.BADGE['r'], G.WINDOW, G.WALL, G.BOLLARDS
g = 3.84
POINTS = [('GFront', '南墩外角顶', (*S0, G.ZTOP), (275.3, 753.7), 1), ('GFront', '南墩喉部脚', (*S2, 3.9), (479, 1143), 1), ('GFront', '南端中缝', (*S2, G.ZLOW), (503, 869), 1), ('GFront', '北墩外角顶', (*N0, G.ZTOP), (1720.5, 734), 1), ('GFront', '北端中缝', (*N2, G.ZLOW), (1482.6, 858), 1), ('GFront', '北墩折线脚', (*N1, g), (1716, 1147), 1),
          ('GTop', '南端中缝', (*S2, G.ZLOW), (240, 228), 1), ('GTop', '北端中缝', (*N2, G.ZLOW), (1008, 226.7), 1), ('GTop', '南墩折线脚', (*S1, g), (70, 472), 1), ('GTop', '北墩喉部脚', (*N2, 3.9), (983, 424.7), 1),
          ('GSouth', '南墩外角顶', (*S0, G.ZTOP), (41.5, 157), 1), ('GSouth', '南端中缝', (*S2, G.ZLOW), (283.8, 361.5), 1), ('GSouth', '南墩折线脚', (*S1, g), (52.7, 686), 1), ('GSouth', '北端中缝', (*N2, G.ZLOW), (1015.4, 443), 1),
          ('GNorthEye', '北墩外角顶', (*N0, G.ZTOP), (668, 215.8), 1), ('GNorthEye', '北端中缝', (*N2, G.ZLOW), (511.7, 415.8), 1), ('GNorthEye', '南端中缝', (*S2, G.ZLOW), (133, 488), 1),
          ('GAir', '南端西角顶', (G.XB, G.YS, G.ZTOP), (1001.7, 1169.3), 1), ('GAir', '南端东角顶', (G.XF, G.YS, G.ZTOP), (930.7, 1207.3), 1), ('GAir', '顶面谷底（南端）', (G.XM, G.YS+.05, G.roof(G.XM)), (965, 1193.5), 0), ('GAir', '排水缝南头', (G.XM, G.YS+G.SLOT[0], G.roof(G.XM)), (1020.5, 1221.5), 0),
          ('GFront', '门卫窗左上', face(w0, w3), a2(1470, 1012), 1), ('GFront', '门卫窗右下', face(w1, w2), a2(1798, 1148), 1), ('GFront', '门卫压顶', face(3.4, G.GTOP), a2(1797, 777), 1), ('GNorthEye', '门卫压顶左端', face(0, G.GTOP), d1(1578, 478), 0),
          ('GSouth', '校徽上', badge(0, R), c1(502, 597), 1), ('GSouth', '校徽左', badge(-R, 0), c1(377, 740), 1), ('GFront', '校徽右', badge(R, 0), a1(857, 845), 0), ('GFront', '校徽下', badge(0, -R), a1(762, 940), 0), ('GTop', '校徽左', badge(-R, 0), b1(154, 275), 0), ('GTop', '校徽下', badge(0, -R), b1(221, 336), 0),
          ('GTop', '矮墙南头顶', (W['x'][1], W['top'][0], W['z']), b1(695, 398), 1), ('GTop', '矮墙北头顶', (W['x'][1], W['top'][1], W['z']), b1(1180, 396), 1), ('GSouth', '矮墙南头顶', (W['x'][1], W['top'][0], W['z']), c2(62, 668), 0), ('GNorthEye', '矮墙北头顶', (W['x'][1], W['top'][1], W['z']), d1(812, 888), 0),
          ('GTop', '南机头脚', (G.GATE_X+.28, G.GATES[0][0]+.18, 3.9), b1(383, 505), 1), ('GSouth', '南机头脚', (G.GATE_X+.28, G.GATES[0][0]+.18, 3.9), c1(725, 1415), 0), ('GTop', '北机头脚', (G.GATE_X+.28, G.GATES[1][0]-.18, 3.9), b1(1270, 493), 0),
          ('GFront', '景石顶', (85.4, -31.75, 6.24), a1(1824, 1022), 1), ('GSouth', '景石顶', (85.4, -31.75, 6.24), c2(735, 617), 0), ('GTop', '景石顶', (85.4, -31.75, 6.24), b1(945, 418), 0), ('GTop', '花池前沿南角', (G.PLANTER[1]-.3, G.PLANTER[2]+.3, 3.75), b1(553, 648), 0), ('GSouth', '花池前沿南角', (G.PLANTER[1], G.PLANTER[2], 3.75), c2(335, 1045), 0),
          ('GSouth', '防撞柱 3 脚', (K['x'], K['y0']+K['step']*2, 3.68), c1(355, 1815), 1), ('GSouth', '防撞柱 5 脚', (K['x'], K['y0']+K['step']*4, 3.68), c1(1420, 1695), 1), ('GSouth', '防撞柱 11 脚', (K['x'], K['y0']+K['step']*10, 3.70), c2(1645, 1022), 0),
          ('GTop', '铺地外边', (G.BANDS[0], -23.6, 3.72), b1(1816, 748), 0), ('GSouth', '南监控臂端', (82.0, G.YS+G.REACH+.95, G.ARM_Z+.05), c1(893, 890), 0), ('GFront', '北监控臂端', (82.0, G.YN-G.REACH-.95, G.ARM_Z+.05), a2(915, 890), 0), ('GSouth', '南投光灯', (84.0, G.FLOOD[0][1], 11.88), c1(190, 82), 0)]


def main():
    rows, gap = [], {0: [], 1: []}
    for k, name, p, (u, v), used in POINTS:
        q = P.project(k, p)
        d = float(np.linalg.norm(np.array(p)-P.CAMERAS[k]['eye']))
        e = float(np.hypot(q[0]-u, q[1]-v))
        m = e*d/P.CAMERAS[k]['f']
        gap[used].append(m)
        rows.append([k, name, *(f'{a:.2f}' for a in p), f'{u:.1f}', f'{v:.1f}', f'{q[0]:.1f}', f'{q[1]:.1f}', f'{e:.1f}', f'{m:.2f}', '定位' if used else ''])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        t = csv.writer(f)
        t.writerow(['照片', '点', 'x', 'y', 'z', '照片u', '照片v', '模型u', '模型v', '像素差', '横向差（米）', '参加定位'])
        t.writerows(rows)
    for u, n in ((1, '参加定位'), (0, '没有参加')):
        a = np.array(gap[u])
        print(n, len(a), '点，横向差中位', round(float(np.median(a)), 2), '最大', round(float(a.max()), 2), 'm')
    for r in sorted(rows, key=lambda r: -float(r[10]))[:9]:
        print(r[0], r[1], r[9], '像素', r[10], 'm', r[11])


if __name__ == '__main__':
    main()
