"""行政楼 0.2.1 北端与照片的比对，写出 previews/Admin_0_2_1/measure.csv。不开 Blender，不读照片，像素值写在下面。

blender -b --factory-startup --python-exit-code 1 -P scripts/measure_admin_0_2_1.py
  西北角鸟瞰 ref_17：1 像素在北面檐口处上下约合 0.20 m、左右约 0.19 m。板带取 x -72 至 -62、-60 至 -50、-48 至 -36 三段的平均亮度，读明暗分界的 z
  东北角 ref_15：1 像素约合 0.02 m，相机均方残差 8 像素，约 0.15 m
被教学楼挡住的竖片、窗和下面的白色带没有可量的东西。
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_2_1 as A
import photo_cameras_0_2_1 as V

ROOT = Path(__file__).resolve().parents[1]
rows = []


def add(item, model, seen, photo, note=''):
    rows.append([item, f'{model:.2f}', f'{seen:.2f}', photo, f'{abs(seen-model):.2f}', note or ('' if abs(seen-model) <= .305 else '超出 0.3 m')])


air, corner = 'ref_17', 'ref_15'
for (a, b, c), item, model in (((17.40, 17.40, 17.40), '女儿墙顶 z（板带最亮处的上沿）', A.PAR), ((16.45, 16.42, 16.38), '最上两道板之间的凹带 z', 16.42)):
    add(item, model, (a+b+c)/3, air)
add('板带下沿 z', A.TOP, (15.67+15.68+15.66)/3, air, '下面紧接教学楼的栏杆，可能被挡掉一点，只能说明不高于这里')
R = lambda key, u, v, axis, value: V.C.ray(key, u, v, axis, value)
add('西北角砖壁外角 x', A.X0, R('NorthAir', 1351.5, 949, 'y', A.YN)[0], air)
add('西北角砖壁与白板的分界 x', A.X0+.42, R('NorthAir', 1347.9, 949, 'y', A.YN)[0], air)
add('东北角檐口顶 z', A.PAR, R('NorthEast', 127.6, 191, 'x', A.X1)[2], corner, '拟合相机时用过')
add('东北角挑出部分下沿 z，北端', A.BAND[0], R('NorthEast', 124.3, 677.8, 'x', A.X1)[2], corner)
add('东北角挑出部分下沿 z，靠下层墙处', A.BAND[0], R('NorthEast', 17.3, 673.5, 'x', A.X1)[2], corner)
add('挑出部分的北端 y', A.YN, R('NorthEast', 124.3, 677.8, 'x', A.X1)[1], corner)
OUT = ROOT/'previews/Admin_0_2_1/measure.csv'
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([['项目', '模型 (m)', '照片 (m)', '照片', '相差', '备注'], *rows])
for r in rows:
    print('  ', r)
print(f'共 {len(rows)} 项，{sum(float(r[4]) <= .305 for r in rows)} 项不超过 0.3 m')
