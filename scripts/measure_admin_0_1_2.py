"""行政楼 0.1.2 与照片、录屏的比对，写出 previews/Admin_0_1_2/measure.csv。不开 Blender，不读照片和录屏。

blender -b --factory-startup --python-exit-code 1 -P scripts/measure_admin_0_1_2.py
南面的竖片和窗没有移动，沿用 0.1.1 的量测行，并核对模型值没有变。西面全部重量：
  录屏  第一段 9 至 10.2 秒 36 帧对齐后平均，墙面正投影后取明暗变化最陡处；像素约 0.18 m
  白天  按两道凹槽的中线改正左右位置后量得；像素约 0.45 m（左右）和 0.12 m（上下）
0.1.1 的西面 y 值偏北约 0.7 m，那版 measure.csv 里敞口的比对用的是同一组偏了的数，所以显示相符，作废。
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_2 as A
import photo_cameras_0_1_2 as V

ROOT = Path(__file__).resolve().parents[1]
C = V.C
LIMIT = .305
rows = []


def add(part, item, model, **seen):
    worst = max(abs(v-model) for v in seen.values())
    rows.append([part, item, f'{model:.2f}']+[f'{seen[k]:.2f}' if k in seen else '' for k in ('白天', '夜景', '航拍', '录屏')]+[f'{worst:.2f}', '超出 0.3 m' if worst > LIMIT else ''])


with open(ROOT/'previews/Admin_0_1_1/measure.csv', encoding='utf-8-sig', newline='') as f:
    old = [r for r in list(csv.reader(f))[1:] if r[0] != '西面']
now = [f'{x:.2f}' for x in A.FIN_W]
assert [r[2] for r in old if r[0] == '南面竖片'] == now
rows += [r[:6]+['']+r[6:] for r in old]
kept = len(rows)

y0, y1, z0, z1 = A.RECESS
add('西面', '二层敞口南边 y', y0, 录屏=-34.77)
add('西面', '二层敞口北边 y', y1, 录屏=-26.95)
add('西面', '二层敞口下沿 z', z0, 录屏=5.28)
add('西面', '二层敞口上沿 z', z1, 录屏=8.63, 白天=8.30)
(s0, s1), (n0, n1) = A.NOTCH
SEEN = {'南凹槽南边': (s0, (-36.75, -36.75, -36.78, -36.77, -36.80, -36.80, -36.87, -36.86)), '南凹槽北边': (s1, (-35.71, -35.74, -35.78, -35.85, -35.93, -35.84, -35.83, -35.91)),
        '北凹槽南边': (n0, (-25.95, -26.00, -25.88, -26.01, -26.05, -26.02, -26.02, -26.03)), '北凹槽北边': (n1, (-24.81, -24.82, -24.87, -24.87, -24.88, -24.89, -24.89, -25.02))}
for k, (m, v) in SEEN.items():                                # z = 16、14…2 八处
    for name, w in (('上段 z 10 至 16', v[:4]), ('下段 z 2 至 8', v[4:])):
        add('西面', f'{k} y，{name}', m, 录屏=sum(w)/4)

# 雨篷：四个可见角的像素反算到各自所在的平面
a, b, lo, hi, deep = A.ROOFLET
wall, edge = A.X0, A.X0-deep
R = lambda u, v, axis, value: C.ray('VideoWest', u, v, axis, value)
add('西面', '雨篷顶面与墙相交处 z', hi, 录屏=(R(376.9, 529, 'x', wall)[2]+R(389.4, 528.75, 'x', wall)[2])/2)
add('西面', '雨篷外沿顶 z', hi, 录屏=(R(374.4, 532.75, 'x', edge)[2]+R(388.1, 533.1, 'x', edge)[2])/2)
add('西面', '雨篷南边 y', a, 录屏=R(388.1, 533.1, 'x', edge)[1])
add('西面', '雨篷北边 y', b, 录屏=R(374.4, 532.75, 'x', edge)[1])

(p0, p1), (q0, q1) = A.WEST_WIN
for item, model, four, three in (('南扇南边', p0, -34.31, -34.46), ('南扇北边', p1, -31.06, -30.72), ('北扇南边', q0, None, -29.88), ('北扇北边', q1, -27.18, -26.92)):
    for fl, v in (('四层', four), ('三层', three)):
        if v is not None:
            add('西面', f'{fl}窗{item} y', model, 白天=v)
for item, model, v in (('四层窗上沿 z', A.W4[1], 16.07), ('四层窗下沿 z', A.W4[0], 13.26), ('三层窗上沿 z', A.W3[1], 12.33), ('三层窗下沿 z', A.W3[0], 9.34)):
    add('西面', item, model, 白天=v)

# 东面凹槽里的窗：背面平面 x = X1-1.2 上读
E = lambda v: C.ray('VideoEast', 560+330/2.5, v/2.5, 'x', A.X1-A.DEEP)[2]
(c3, d3), (c4, d4) = A.N34
for item, model, v in (('四层窗上沿 z', d4, 177), ('四层窗下沿 z', c4, 352), ('三层窗上沿 z', d3, 430), ('四层窗栏杆顶 z', c4+A.GUARD, 305)):
    add('东面凹槽', item, model, 录屏=E(v))

OUT = ROOT/'previews/Admin_0_1_2/measure.csv'
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([['部位', '项目', '模型 (m)', '白天', '夜景', '航拍', '录屏', '最大差', '备注'], *rows])
over = [r for r in rows if r[-1]]
print(f'共 {len(rows)} 项（沿用 {kept}，重量 {len(rows)-kept}），{len(rows)-len(over)} 项相差不超过 0.3 m')
for r in rows[kept:]:
    print('  ', r)
print('超出：', *over, sep='\n  ')
