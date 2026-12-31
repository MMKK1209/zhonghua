"""行政楼 0.2.2 北面与照片比对，写出 previews/Admin_0_2_2/measure.csv。不读照片，像素写在下面。

blender -b --factory-startup --python-exit-code 1 -P scripts/measure_admin_0_2_2.py
照片：references/行政楼/xz01，2000 × 1125。机位由 24 根竖片前缘、6 处一层门窗中线（平面）反算，墙面位置一并求解，均方残差 3.2 像素，中部 1 像素约 0.017 m。
独立校核：门前道路南侧路缘石反算在 y = -9.0，模型（按航拍）是 -8.9 至 -9.05。
下层墙面反算在 y = -17.07，模型按平面在 -17.92，相差 0.85 m，见待核 A38。比对下层时用反算的墙面，只比左右位置。
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_2_2 as A

ROOT = Path(__file__).resolve().parents[1]
CAM = (-44.07201, 2.44701, 7.16041, -0.15379, -0.012, 0.00619, 996.47736)      # 位置、朝向、焦距（像素）
SIZE, WALL, FRONT, REAR = (2000, 1125), -17.07, A.YN+.02, A.YN-1.0


def axes(a, b, c):
    f = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r*np.cos(c)+u*np.sin(c), -r*np.sin(c)+u*np.cos(c), f


def ray(u, v, k, value):
    """像素射线与平面 坐标[k] = value 的交点。"""
    p = np.array(CAM[:3])
    r, w, f = axes(*CAM[3:6])
    d = f*CAM[6]+r*(u-SIZE[0]/2)+w*(SIZE[1]/2-v)
    return p+d*((value-p[k])/d[k])


# 竖片前缘的东、西边线（像素，v = 440 处），由东往西
EAST = [70, 175, 236, 354.5, 431, 617, 789.6, 856, 951, 998, 1075, 1222, 1279.6, 1364, 1406, 1475, 1605, 1655, 1728, 1764, 1824, 1882, 1916, 1983]
WEST = [89, 190, 250, 369, 444, 629, 801, 867, 963, 1010, 1086, 1232, 1290, 1375, 1416, 1483, 1614, 1664, 1738, 1773, 1832, 1890, 1925, 1992]
SECOND = [(125, 285), (381, 441), (523, 612), (640, 777), (856, 908), (972, 1050), (1075, 1192), (1259, 1306)]      # 二层窗套外沿
UPPER = [((148, None), 0), ((None, 605), 1), ((648, 843), 2), ((867, 1040), 3), ((1087, 1244), 4)]                    # 四层窗洞，空的一边被竖片挡住


def table():
    rows = []

    def add(item, model, seen, note=''):
        rows.append([item, f'{model:.2f}', f'{seen:.2f}', f'{abs(seen-model):.2f}', note or ('' if abs(seen-model) <= .305 else '超出 0.3 m')])
    fins = sorted(A.FIN_W, reverse=True)
    for i, (x, e, w) in enumerate(zip(fins, EAST, WEST)):
        add(f'竖片{i+1} 中线 x', x+A.FIN/2, (ray(e, 440, 1, FRONT)[0]+ray(w, 440, 1, FRONT)[0])/2)
    add('竖片正面宽，24 根平均', A.FIN, float(np.mean([ray(e, 440, 1, FRONT)[0]-ray(w, 440, 1, FRONT)[0] for e, w in zip(EAST, WEST)])))
    for i, ((e, w), h) in enumerate(zip(SECOND, sorted(A.UPPER, reverse=True))):
        add(f'二层窗{i+1} 东边 x', h[1], ray(e, 600, 1, WALL)[0])
        add(f'二层窗{i+1} 西边 x', h[0], ray(w, 600, 1, WALL)[0])
    holes = sorted(((x+u, x+v) for x in A.AX[:5] for u, v in A.BAYS), reverse=True)
    for (e, w), k in UPPER:
        for s, u, m in (('东', e, holes[k][1]), ('西', w, holes[k][0])):
            if u:
                add(f'四层窗{k+1} {s}边 x', m, ray(u, 170, 1, REAR)[0])
    u, v = holes[2]
    for name, a, m in (('东', 706, v-(v-u)*A.SPLIT[0]), ('西', 786, v-(v-u)*A.SPLIT[1])):
        add(f'四层窗3 {name}竖梃 x', m, ray(a, 170, 1, REAR)[0])
    add('北面中间的门 东边 x', A.ENTRY[1], ray(903, 690, 1, WALL)[0])
    add('北面中间的门 西边 x', A.ENTRY[0], ray(1036, 690, 1, WALL)[0])
    add('门上两块平板的缝 x', sum(A.ENTRY)/2, ray(973, 690, 1, WALL)[0])
    return rows


if __name__ == '__main__':
    rows = table()
    OUT = ROOT/'previews/Admin_0_2_2/measure.csv'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([['项目', '模型 (m)', '照片 (m)', '相差', '备注'], *rows])
    for r in rows:
        print('  ', *r)
    print(f'共 {len(rows)} 项，{sum(float(r[3]) <= .305 for r in rows)} 项不超过 0.3 m')
