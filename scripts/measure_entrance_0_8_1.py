"""模型里的道闸、铁门与照片逐点比，写 previews/Campus_0_8_1/measure.csv。普通 Python：python scripts/measure_entrance_0_8_1.py

照片点是有方原图（1920 像素宽）上的像素，与 ref_00、ref_17 同两张，机位沿用 photo_cameras_fence_0_8_0.py。
机位在这一带偏 0.5 至 3 m，先用围墙柱顶（位置见 columns.csv）解一个平面相似变换改正，再求每个点的位置。
柱顶参加定位；道闸和铁门的点没有参加。
"""
from pathlib import Path
import csv, sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entrance_plan_0_8_1 as E
import photo_cameras_fence_0_8_0 as P

ROOT = Path(__file__).resolve().parents[1]
K = 1700/1920
# 柱顶中心：机位 -> [(像素, 线, 序号)]
TOPS = {'FEast': [((456.72, 1226.22), '南线', 0), ((560.27, 1264.9), '东线_门南', 8), ((604.21, 1286.29), '东线_门南', 7), ((649.12, 1309.96), '东线_门南', 6)],
        'FNorth': [((630.24, 1235.3), '北线_东', 3), ((658.47, 1227.37), '北线_东', 2), ((685.95, 1216.27), '北线_东', 1), ((643.46, 1270.17), '北线_西', 46), ((702.86, 1249.88), '北线_西', 48), ((730.02, 1237.41), '北线_西', 49)]}
G = (E.GX[0]+E.GX[1])/2
A, B = E.BARRIERS['食堂东'], E.BARRIERS['北门']
mid = lambda b, i: (b['a'][i]+b['b'][i])/2
# 名称、机位、像素、那一点的标高、模型里的位置
POINTS = [('食堂东 南机箱', 'FEast', (456.93, 1266.78), 3.13, A['a'][1:]), ('食堂东 北机箱', 'FEast', (521.47, 1303.89), 3.18, A['b'][1:]), ('食堂东 识别立柱', 'FEast', (529.74, 1300.6), 3.18, E.POST['at']),
          ('食堂东 闸杆接头', 'FEast', (491.69, 1268.18), 4.10, (A['a'][1]-E.SIDE, mid(A, 2))), ('南侧铁门 门缝', 'FEast', (482.75, 1224.16), 2.98, (G, E.GATES['食堂东南侧']['y'])), ('南侧铁门 西边', 'FEast', (505.77, 1217.58), 2.98, (E.GX[0], E.GATES['食堂东南侧']['y'])),
          ('南侧铁门 东边', 'FEast', (455.5, 1202.08), 5.45, (E.GX[1], E.GATES['食堂东南侧']['y'])), ('北侧铁门 门缝', 'FEast', (638.23, 1309.02), 3.37, (G, E.GATES['食堂东北侧']['y'])), ('北侧铁门 西边', 'FEast', (665.28, 1298.69), 3.37, (E.GX[0], E.GATES['食堂东北侧']['y'])),
          ('北门 东机箱', 'FNorth', (638.07, 1256.43), 2.85, B['b'][1:]), ('北门 截水沟东端', 'FNorth', (632.57, 1260.98), 3.05, (E.DRAIN['x'][1], E.DRAIN['y'][0])), ('北门 截水沟西端', 'FNorth', (668.51, 1275.25), 3.05, (E.DRAIN['x'][0], E.DRAIN['y'][0]))]


def main():
    out = ROOT/'previews/Campus_0_8_1/measure.csv'
    with (ROOT/'previews/Campus_0_8_0/columns.csv').open(encoding='utf-8-sig', newline='') as f:
        cols = {(r['线'], int(r['序号'])): (float(r['x']), float(r['y']), float(r['柱脚z'])+2.65) for r in csv.DictReader(f)}
    at = lambda cam, q, z: complex(*P.ray(cam, q[0]*K, q[1]*K, 'z', z)[:2])
    fit, rows = {}, []
    for cam, tops in TOPS.items():
        a = np.array([at(cam, q, cols[(l, i)][2]) for q, l, i in tops])
        b = np.array([complex(*cols[(l, i)][:2]) for _, l, i in tops])
        s = ((b-b.mean())*np.conj(a-a.mean())).sum()/(abs(a-a.mean())**2).sum()
        fit[cam] = s, b.mean()-s*a.mean()
        for (q, l, i), u, v in zip(tops, a, b):
            w = s*u+fit[cam][1]
            rows.append((f'围墙柱 {l} {i}', '是', cam, w, v))
    for name, cam, q, z, m in POINTS:
        rows.append((name, '否', cam, fit[cam][0]*at(cam, q, z)+fit[cam][1], complex(*m)))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(('点', '参加定位', '机位', '照片x', '照片y', '模型x', '模型y', '差m'))
        w.writerows((n, u, c, round(p.real, 2), round(p.imag, 2), round(m.real, 2), round(m.imag, 2), round(abs(p-m), 2)) for n, u, c, p, m in rows)
    for u in '是否':
        d = [abs(p-m) for _, k, _, p, m in rows if k == u]
        print('参加定位' if u == '是' else '没有参加', len(d), '点，差中位', round(float(np.median(d)), 2), '最大', round(max(d), 2))
    for n, u, c, p, m in rows:
        print('  ', n, round(abs(p-m), 2))


if __name__ == '__main__':
    main()
