"""花园模型点与照片像素比对，写 previews/Campus_0_6_0/measure.csv。普通 Python：python scripts/measure_garden_0_6_0.py。

横向差 = 像素差 × 距离 ÷ 焦距，只说明垂直视线方向的误差。标“定位”的点参加过机位或平面的反算，不能当独立验证。
"""
import csv
from pathlib import Path

import numpy as np

import laolao_plan_0_6_0 as G
import photo_cameras_garden_0_6_0 as P

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_6_0/measure.csv'
c, D, T = G.COL, G.DECK, G.TERRACE
w = lambda x, y, z: (*G.own(x, y), T+z)


def side(h):
    out = []
    for i, p in enumerate(G.BRIDGE):
        a, b = G.BRIDGE[max(i-1, 0)], G.BRIDGE[min(i+1, 3)]
        n = [np.array([-(q[1]-r[1]), q[0]-r[0]])/np.hypot(q[0]-r[0], q[1]-r[1]) for q, r in ((p, a), (b, p)) if q != r]
        m = sum(n)/np.hypot(*sum(n))
        out.append(tuple(np.array(p)+m*h/m.dot(n[0])))
    return out


L, R = side(G.BRIDGE_W/2), side(-G.BRIDGE_W/2)                 # 左侧朝东北
N, W = G.DECKS['北岸'], G.DECKS['西侧']
POINTS = [('GAir', '桥西折点外角', (*R[1], D), 216, 442, 1), ('GAir', '亭子宝顶', w(0, 0, 5.98), 291.5, 269, 1), ('GAir', '西侧平台东南角', (*W[0], D), 258, 479, 0), ('GAir', '西侧平台东北角', (*W[1], D), 208, 479, 0), ('GAir', '北岸平台西南角', (*N[0], D), 269, 363, 1),
          ('GAir', '石峰脚', (G.PEAK[0], G.PEAK[1], 3.8), 217, 353, 0), ('GAir', '方灯柱脚', (G.LAMPS[1][0], G.LAMPS[1][1], 3.5), 243, 545, 0),
          ('GNorth', '东北柱脚', w(c, c, .15), 362, 1052, 1), ('GNorth', '西北柱脚', w(-c, c, .15), 1028, 1052, 1), ('GNorth', '东南柱', w(c, -c, 1.9), 529, 715, 1), ('GNorth', '西南柱', w(-c, -c, 1.9), 861, 715, 1), ('GNorth', '匾下边', w(0, c+.1, 2.62), 705, 555, 1), ('GNorth', '匾上边', w(0, c+.1, 3.10), 705, 480, 1), ('GNorth', '宝顶', w(0, 0, 5.98), 711, 228, 1),
          ('GNorth', '北面扶手西端', w(-c-.36, c+.43, .95), 1140, 893, 0), ('GNorth', '北面扶手东端', w(c+.36, c+.43, .95), 246, 893, 0), ('GNorth', '北面开口西边', w(-.56, c+.43, .95), 803, 893, 0), ('GNorth', '北面开口东边', w(.56, c+.43, .95), 606, 893, 0),
          ('GFront', '西南柱脚', w(-c, -c, .15), 1135, 665, 1), ('GFront', '东南柱脚', w(c, -c, .15), 1455, 658, 1), ('GFront', '石台西南角', w(-2.7, -2.7, 0), 996, 683, 1), ('GFront', '石台东南角', w(2.7, -2.7, 0), 1575, 670, 1), ('GFront', '宝顶', w(0, 0, 5.98), 1313, 123, 1), ('GFront', '南面扶手', w(0, -c-.43, .95), 1290, 580, 0), ('GFront', '匾下边', w(0, -c-.1, 2.62), 1287, 418, 0), ('GFront', '匾上边', w(0, -c-.1, 3.10), 1287, 362, 0), ('GFront', '檐口中段', w(0, -2.42, 3.37), 1290, 325, 0),
          ('GWest', '西北柱', w(-c, c, 1.55), 158, 520, 1), ('GWest', '北岸平台东南角', (*N[1], D), 1065, 838, 0), ('GWest', '北岸平台西南角', (*N[0], D), 1140, 745, 0), ('GWest', '桥南端', (*L[3], D), 980, 688, 0),
          ('GEast', '东北柱', w(c, c, 1.55), 1259, 500, 1), ('GPond', '桥南端', (*L[3], D), 565, 632, 1), ('GPond', '桥东折点', (*L[2], D), 958, 645, 1), ('GPond', '桥中段中间的主柱', (*(np.array(L[1])+np.array(L[2]))/2, D), 1190, 665, 1)]


def main():
    rows, gap = [], {0: [], 1: []}
    for k, name, p, u, v, used in POINTS:
        q = P.project(k, p)
        d = float(np.linalg.norm(np.array(p)-P.CAMERAS[k]['eye']))
        e = float(np.hypot(q[0]-u, q[1]-v))
        m = e*d/P.CAMERAS[k]['f']
        gap[used].append(m)
        rows.append([k, name, *(f'{a:.2f}' for a in p), u, v, f'{q[0]:.1f}', f'{q[1]:.1f}', f'{e:.1f}', f'{m:.2f}', '定位' if used else ''])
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
