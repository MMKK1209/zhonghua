"""教学楼 0.1.1 平台和南院电梯与照片的量测比对。普通 Python（要 numpy）。

python scripts/measure_teaching_0_1_1.py        写 previews/Teaching_0_1_1/measure.csv

把模型的点投到照片上，与人工读的像素比。米数 = 像素差 × 距离 / 焦距，是垂直于视线方向的差，沿视线方向的误差看不出来。
「定尺寸用过」的点参与过定模型尺寸，只说明自洽。机位本身没有用到这里的任何一点，只用了长廊和楼的外廊。0.1.0 一列是旧模型同一部位的差，没有对应部位的留空。
"""
import csv
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_teaching_0_1_1 as P
from teaching_plan_0_1_1 import *

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_1_1'
Z2, R = F[1], F[1]+1.205
rows = []


def add(what, key, uv, new, old=None, used=False):
    c = P.CAMERAS[key]
    d = np.linalg.norm(np.array(new)-c['eye'])
    e = [None if p is None else float(np.hypot(*(np.array(P.project(key, p))-uv))) for p in (new, old)]
    rows.append((what, c['name'], *(round(v) for v in uv), round(e[0], 1), round(e[0]*d/c['f'], 2), '' if old is None else round(e[1]*d/c['f'], 2), '是' if used else '否'))


a, b, c = A, Bd, C
skew = lambda s, out, k, kn, z: s+out*k*max(kn-z, 0)
ax = lambda z: skew(a['x0'], -1, a['k'], a['knee'], z)
S, N, G, Y0 = 'SnowS', 'SnowN', 'Group', 'TYard'
z1 = lambda x, y: (x/4, y/4)                                   # 放大图上的读数换回视频像素
y1 = lambda x, y: (1050+x/2, 1150+y/2)
q3 = lambda x, y: (380+x/3, 270+y/3)
# A。旧模型从 x = -30.95 往东是往下的台阶，栏板在长廊边高出楼面不到 1.4 m
add('转角平台 栏板顶接长廊', S, (153, 267), (CX, a['y1'], R), (-21.6, 28.56, 2.5))
add('转角平台 栏板底接长廊', S, (154, 291.5), (CX, a['y1'], Z2), (-21.6, 28.56, 1.3))
add('转角平台 西北角 栏板顶', S, z1(1160, 1072), (a['x0'], a['y1'], R), (a['x0'], 28.67, R))
add('转角平台 西北角 栏板底', S, z1(1160, 1180), (a['x0'], a['y1'], Z2), (a['x0'], 28.67, Z2))
add('转角平台 西北角 栏板底', Y0, y1(650, 443), (a['x0'], a['y1'], Z2), (a['x0'], 28.67, Z2))
add('转角平台 西缘接南楼', S, (437, 268.5), (a['x0'], S1, R), (a['x0'], S1, R))
add('转角平台 边梁底 西北角', S, (288, 319.5), (ax(a['low']), a['y1'], a['low']), (a['x0'], 28.67, 4.60), True)
for n, i, h, f_, g in (('南', 0, (y1(1230, 517), y1(1425, 492)), (y1(690, 1208), y1(850, 1224)), (z1(1475, 1600), z1(1525, 1600))), ('北', 1, (None, y1(690, 583)), (y1(392, 1168), y1(470, 1178)), None)):
    r = A_LEGS[i]
    o = ((23.95, 24.90), (24.75, 25.51)) if n == '南' else ((27.72, 28.67), (26.74, 27.50))
    for side, k, uv in (('北边', 1, h[0]), ('南边', 0, h[1])):
        if uv:
            add(f'转角平台 {n}柱 头 {side}', Y0, uv, (ax(a['low']), r[k], a['low']), (a['x0'], o[0][k], 4.60), True)
    for side, k, uv in (('北边', 3, f_[0]), ('南边', 2, f_[1])):
        add(f'转角平台 {n}柱 脚 {side}', Y0, uv, (ax(GROUND), r[k], GROUND), (-36.45, o[1][k-2], GROUND), True)
    if g:
        for side, k, uv in (('北边', 3, g[0]), ('南边', 2, g[1])):
            add(f'转角平台 {n}柱 脚 {side}', S, uv, (ax(GROUND), r[k], GROUND), (-36.45, o[1][k-2], GROUND), True)
p = PIT
for n, uv, z in (('矮墙顶', (1300, 1012), p['top']), ('矮墙脚', (1300, 1160), GROUND), ('栏杆顶', (1300, 952), p['rail']), ('矮墙顶（南段）', (1560, 1022), p['top']), ('栏杆顶（南段）', (1560, 957), p['rail'])):
    y = P.ray(Y0, *y1(*uv), 'x', p['x0'])[1]
    add('楼梯口 '+n, Y0, y1(*uv), (p['x0'], y, z), None, '脚' not in n)
# B
add('南楼北侧平台 东北角 栏板顶', S, (880, 270), (b['x1'], b['y1'], R), (b['x1'], b['y1'], R))
add('南楼北侧平台 东北角 栏板底', S, (880, 307), (b['x1'], b['y1'], Z2), (b['x1'], b['y1'], Z2))
add('南楼北侧平台 边梁底', S, (878.5, 335), (b['x1'], b['y1'], b['low']), (b['x1'], b['y1'], 4.65), True)
add('南楼北侧平台 白边底', S, (877.5, 350), (b['x1'], b['y1'], b['board']), (b['x1'], b['y1'], 4.65), True)
# C。旧模型的南缘在 x = -52.34 折向东北
ex = lambda z: skew(c['x1'], 1, c['ke'], c['knee'], z)
add('北楼南侧平台 西南角 栏板底', N, (414, 326), (c['x0'], c['y0'], Z2), (-61.19, 82.66, Z2), True)
add('北楼南侧平台 东南角 栏板底', N, (667, 343), (c['x1'], c['y0'], Z2), (-52.34, 82.66, Z2), True)
add('北楼南侧平台 东缘接楼 栏板底', N, (797.5, 343), (c['x1'], N0, Z2), (-47.88, N0, Z2))
add('北楼南侧平台 东南角 边梁底', N, q3(905, 372), (ex(c['low']), c['y0'], c['low']), (-52.34, 82.66, 4.65), True)
for n, r, h, o in (('南', C_EAST[0], (q3(1072, 376), q3(1135, 374)), (85.26, 85.88)), ('北', C_EAST[1], (q3(1262, 350), q3(1308, 345)), (86.15, 86.77))):
    for side, k in (('南边', 0), ('北边', 1)):
        add(f'北楼南侧平台 东侧{n}柱 头 {side}', N, h[k], (ex(c['low']), r[k], c['low']), (-47.88, o[k], 4.65), True)
# D
l0, l1 = LIFT[:2]
for n, uv, y, z, x, o in (('西南竖边', (2392, 880), l0, None, SHAFT_X, (CX-2.70, 36.40)), ('西北竖边', (2028, 880), l1, None, SHAFT_X, (CX-2.70, 39.40)), ('南面靠长廊', (2487, 880), l0, None, CX, (CX, 36.40))):
    z = P.ray(G, *uv, 'x', x)[2]
    add(f'南院电梯 {n}', G, uv, (x, y, z), (*o, z), True)
# 合影机位量到的女儿墙顶是 21.52，模型 21.77；电梯顶先加 0.25 m 再比
for n, uv, z in (('玻璃顶', (2392, 598), GLASS_TOP), ('机房盖顶', (2418, 418), CAP_TOP)):
    y = l0 if n == '玻璃顶' else l0-.20
    add(f'南院电梯 {n}（相对女儿墙）', G, uv, (SHAFT_X-(0 if n == '玻璃顶' else .20), y, z-.25), None, True)

OUT.mkdir(parents=True, exist_ok=True)
with (OUT/'measure.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(('部位', '照片', 'u', 'v', '像素差', '0.1.1 差（米）', '0.1.0 差（米）', '定尺寸用过'))
    w.writerows(rows)
d = np.array([r[5] for r in rows])
free = np.array([r[7] == '否' for r in rows])
o = np.array([r[6] for r in rows if r[6] != ''])
print(f'{len(rows)} 项，{(d <= .30).sum()} 项在 0.30 m 内，中位 {np.median(d):.2f} m；没用来定尺寸的 {free.sum()} 项，{(d[free] <= .30).sum()} 项在 0.30 m 内。旧模型可比的 {len(o)} 项，{(o <= .30).sum()} 项在 0.30 m 内')
for r in rows:
    print('  超出' if r[5] > .30 else '      ', *r)
