"""教学区道路与照片逐点比，写 previews/Campus_0_8_3/measure.csv。普通 Python：python scripts/measure_road_0_8_3.py

照片坐标是把航拍按路面标高拉正成平面图后读的数（反算脚本在仓库外 references/道路/反算脚本/）。这些照片就是用来量路边线的，
所以只能说明模型照它们做对了，不是独立的核对。南面航拍已减去偏东的 0.22 m；食堂东航拍已用 0.8.1 的围墙柱顶改正；北面航拍 ref_17 没有改正。
"""
from math import hypot
from pathlib import Path
import csv

import road_plan_0_8_3 as R

B = {b[0]: b[1:3] for b in R.BOXES}
mid = lambda a: ((a[0][0]+a[-1][0])/2, (a[0][1]+a[-1][1])/2)
near = lambda c, p: min(((q[0]+(r[0]-q[0])*t/40, q[1]+(r[1]-q[1])*t/40) for q, r in zip(R.CH[c]['pts'], R.CH[c]['pts'][1:]) for t in range(41)), key=lambda q: hypot(q[0]-p[0], q[1]-p[1]))
W, E, N = '南面航拍 …90_16', '食堂东航拍 …92_16', '北面航拍 ref_17'
# 点, 照片, 照片读数, 模型（坐标，或路边线名：取线上最近的点）
POINTS = [('黄框 1路南', W, (-99.78, 1.17), B['1路南']), ('黄框 1路中', W, (-95.87, 31.95), B['1路中']), ('黄框 17路西', W, (-78.30, -2.06), B['17路西']), ('楼西小路中线', W, (-77.30, -16.18), mid(R.CH['19东2']['pts'])),
          ('环岛北端', W, (-90.1, -1.95), '18东'), ('环岛东北', W, (-81.75, -6.6), '18东'), ('19 号路东边', W, (-77.35, -14.0), '17南1'), ('花坛西北角', W, (-75.3, -8.75), '17南1'), ('17 号路北边 1', W, (-85.2, .95), '17北'),
          ('17 号路北边 2', W, (-75.2, -.78), '17北'), ('教学楼西南转角', W, (-95.5, 7.0), '1东南'), ('1 号路西边', W, (-100.7, 10.0), '1西'), ('4 号路东边 1', W, (-4.5, 6.0), '4东'), ('4 号路东边 2', W, (-5.75, -1.0), '4东'),
          ('黄框 7路南', E, (87.87, -101.03), B['7路南']), ('网格线中心', E, (94.25, -89.72), (sum(R.GRID['x'])/2, sum(R.GRID['y'])/2)), ('北花坛南端', E, (84.3, -84.7), '7西1'), ('南花坛东边', E, (86.1, -97.3), '7西2'),
          ('门南花坛北端', E, (89.6, -95.9), '7东1'), ('训练馆前花坛转角', E, (84.4, -131.5), '7西3'), ('黄框 1路转角', N, (-86.4, 106.3), B['1路转角']), ('黄框 1路北', N, (-89.9, 81.7), B['1路北'])]


def main():
    out = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_3/measure.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, c, p, m in POINTS:
        m = near(m, p) if isinstance(m, str) else m
        rows.append((n, '是', c, *p, round(float(m[0]), 2), round(float(m[1]), 2), round(hypot(p[0]-m[0], p[1]-m[1]), 2)))
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(('点', '参加定位', '照片', '照片x', '照片y', '模型x', '模型y', '差m'))
        w.writerows(rows)
    for c in (W, E, N):
        d = sorted(r[-1] for r in rows if r[2] == c)
        print(c, len(d), '点，差中位', d[len(d)//2], '最大', d[-1])


if __name__ == '__main__':
    main()
