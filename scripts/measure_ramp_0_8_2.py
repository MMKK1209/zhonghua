"""西地库坡道的墙角、柱顶、小屋与照片逐点比，写 previews/Campus_0_8_2/measure.csv。普通 Python：python scripts/measure_ramp_0_8_2.py

南面航拍（TAir）是量尺寸用的照片，只说明模型照它做对了；北面航拍 ref_17 没有用来定位置，先用停车场原有的六根柱顶改正机位。
"""
from math import hypot
from pathlib import Path
import csv, sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_fence_0_8_0 as F
import photo_cameras_teaching_0_1_0 as T
import ramp_plan_0_8_2 as R

SHIFT, CAP = .22, 2.65                                        # 南面航拍在这一带偏东；柱顶离柱脚
px = lambda x, y: (420+x/6, 1330+y/6)                         # 像素读自裁切放大 6 倍的图
nx = lambda x, y: (1390+x/10, 1000+y/10)
(rx0, rx1), (ry0, ry1), rz = R.HOUSE['roof']
AIR = [('矮墙西北角', (568, 683), R.TOP, (R.X[0]-R.THICK+R.PROUD, R.END-R.PROUD+R.THICK)), ('东侧围墙柱 4', (1255, 570), CAP-.02, R.EAST[4]), ('东侧围墙柱 3', (1363, 850), CAP-.02, R.EAST[3]), ('东侧围墙柱 2', (1467, 1140), CAP-.06, R.EAST[2]),
       ('西侧围墙柱', (572, 803), CAP-.1, R.WEST[1]), ('小屋顶西北角', (1070, 250), rz[1], (rx0, ry1)), ('小屋顶东南角', (1252, 352), rz[1], (rx1, ry0)), ('小屋顶西南角', (1128, 392), rz[1], (rx0, ry0))]
NORTH = [('矮墙西北角', (482, 705), R.TOP, AIR[0][3]), ('西侧围墙柱', (565, 640), CAP-.1, R.WEST[1]), ('环路边的柱', (868, 705), CAP-.1, R.WEST[0])]
KNOWN = {(800, 95): (-90.2, -41.4), (1082, 160): (-95.2, -41.4), (1370, 215): (-100.2, -41.4), (530, 35): (-85.1, -41.4), (455, 110): (-85.1, -36.4), (380, 185): (-85.1, -31.4)}


def main():
    rows = []
    for n, p, z, m in AIR:
        q = T.ray('TAir', *px(*p), 'z', z)
        rows.append((n, '是', '南面航拍', q[0]-SHIFT, q[1], *m))
    a = np.array([complex(*F.ray('FNorth', *nx(*p), 'z', 2.2)[:2]) for p in KNOWN])
    b = np.array([complex(*q) for q in KNOWN.values()])
    s = ((b-b.mean())*np.conj(a-a.mean())).sum()/(abs(a-a.mean())**2).sum()
    for n, p, z, m in NORTH:
        q = s*(complex(*F.ray('FNorth', *nx(*p), 'z', z)[:2])-a.mean())+b.mean()
        rows.append((n, '否', '北面航拍 ref_17', q.real, q.imag, *m))
    out = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_2/measure.csv'
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(('点', '参加定位', '照片', '照片x', '照片y', '模型x', '模型y', '差m'))
        for n, u, c, x, y, mx, my in rows:
            d = hypot(x-mx, y-my)
            w.writerow((n, u, c, round(x, 2), round(y, 2), round(mx, 2), round(my, 2), round(d, 2)))
            print(c, n, round(d, 2), (round(x-mx, 2), round(y-my, 2)))


if __name__ == '__main__':
    main()
