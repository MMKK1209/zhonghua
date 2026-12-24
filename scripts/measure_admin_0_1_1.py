"""行政楼 0.1.1 与照片的比对：由照片像素反算位置，写出 previews/Admin_0_1_1/measure.csv。不开 Blender，不读照片。

blender -b --factory-startup --python-exit-code 1 -P scripts/measure_admin_0_1_1.py
像素是人工从放大的照片上读的，读数误差约 1 像素：白天约 0.12 m，夜景约 0.05 m，航拍约 0.07 m。
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_1 as A
import photo_cameras as C
from admin_0_1_0 import AX, Y0, YS

OUT = Path(__file__).resolve().parents[1]/'previews/Admin_0_1_1/measure.csv'
rows = []


def add(part, item, model, **seen):
    seen = {k: v for k, v in seen.items() if v is not None}
    worst = max(abs(v-model) for v in seen.values())
    rows.append([part, item, f'{model:.2f}']+[f'{seen[k]:.2f}' if k in seen else '' for k in ('白天', '夜景', '航拍')]+[f'{worst:.2f}', '超出 0.3 m' if worst > .305 else ''])


# 竖片前缘西边线的像素 u（白天、翻正的夜景），v 沿白板下沿
DAY = [357, 380, 389.5, 402, 409, 420, 431, 436.5, 450, 458, 478, 488, 494, 505, 514, 533, 542, 547.5, 559, 566.5, 584.5]
NIGHT = [372, 440, 468.5, 509.5, 530.5, 565, 599.5, 620.5, 662.5, 691.5, 759.5, 796, 817, 858, 888, 957, 991, 1012, 1054, 1083, 1152.5, 1223, 1250.5, 1293, 1314.5, 1351]
for i, x in enumerate(A.FIN_W):
    d = C.ray('白天', DAY[i], 467.5+(DAY[i]-357)*.0637, 'y', YS-.02)[0] if i < len(DAY) else None
    n = C.ray('夜景', NIGHT[i], 42+(NIGHT[i]-352)*.01076, 'y', YS-.02)[0]
    add('南面竖片', f'第 {i+1} 根西边线 x', x, 白天=d, 夜景=n)

# 三、四层窗：能直接看到的窗边。数值由校正到后墙平面（y=-44.40）的照片量得
SEEN = [(0, 0, -73.22, None), (0, 1, -69.86, None), (0, 2, -69.28, None), (0, 3, None, -65.80), (1, 0, -64.99, None), (1, 1, None, -61.45), (1, 2, -60.99, None), (1, 3, -57.32, -57.42),
        (2, 0, -56.57, None), (2, 1, -52.95, -53.00), (2, 2, -52.50, None), (2, 3, -48.98, -49.10), (3, 0, -48.19, None), (3, 1, -44.63, None), (3, 3, -40.59, None),
        (4, 0, -39.55, None), (4, 1, -36.13, None), (4, 3, -32.06, None)]
for bay, k, n, d in SEEN:
    w = A.WIDE[k//2][k % 2]
    add('三四层窗', f'第 {bay+1} 跨第 {k//2+1} 扇{"西东"[k % 2]}边 x', AX[bay]+w, 夜景=n, 白天=d)

# 二层窗：各照片校正到南墙平面后量得
S2 = {(0, 0, 1): dict(白天=-71.75), (0, 1, 1): dict(白天=-69.45), (0, 2, 1): dict(白天=-66.80),
      (1, 0, 0): dict(白天=-64.72, 夜景=-65.20), (1, 0, 1): dict(白天=-62.49, 夜景=-62.93), (1, 1, 0): dict(白天=-60.58, 夜景=-60.89), (1, 1, 1): dict(白天=-59.93, 夜景=-60.21),
      (1, 2, 0): dict(白天=-58.32, 夜景=-58.52), (1, 2, 1): dict(白天=-56.99, 航拍=-57.18),
      (2, 0, 0): dict(航拍=-56.40), (2, 0, 1): dict(航拍=-55.00), (2, 1, 0): dict(航拍=-53.40), (2, 1, 1): dict(航拍=-52.70), (2, 2, 0): dict(航拍=-51.00), (2, 2, 1): dict(航拍=-48.65),
      (3, 0, 0): dict(航拍=-47.90), (3, 0, 1): dict(航拍=-46.50, 白天=-46.67), (3, 1, 0): dict(航拍=-44.95), (3, 1, 1): dict(航拍=-44.20), (3, 2, 0): dict(航拍=-42.40), (3, 2, 1): dict(航拍=-40.15, 夜景=-40.39),
      (4, 0, 0): dict(航拍=-39.35, 夜景=-39.61, 白天=-39.65), (4, 0, 1): dict(航拍=-38.05, 夜景=-38.31, 白天=-38.14), (4, 1, 0): dict(航拍=-36.40, 夜景=-36.67), (4, 1, 1): dict(航拍=-35.65, 夜景=-35.77),
      (4, 2, 0): dict(航拍=-33.90, 夜景=-34.03), (4, 2, 1): dict(航拍=-31.65, 夜景=-31.69)}
for (bay, k, e), seen in S2.items():
    add('二层窗', f'第 {bay+1} 跨第 {k+1} 扇{"西东"[e]}边 x', A.SECOND[bay][k][e], **seen)

for part, item, model, seen in (
        ('高度', '白色带下沿 z', A.BAND[0], dict(夜景=C.ray('夜景', 1300, 240.2, 'y', YS)[2])), ('高度', '白色带上沿 z', A.BAND[1], dict(夜景=C.ray('夜景', 1300, 220.2, 'y', YS)[2])),
        ('高度', '四层窗上沿 z', A.F4[1], dict(白天=15.80, 夜景=15.70)), ('高度', '四层窗下沿 z', A.F4[0], dict(白天=13.24, 夜景=13.04)), ('高度', '三层窗上沿 z', A.F3[1], dict(白天=12.24, 夜景=11.95)),
        ('高度', '三层窗下沿 z', A.F3[0], dict(白天=9.43, 夜景=9.29)), ('高度', '二层窗上沿 z', A.S2[1], dict(夜景=8.09)), ('高度', '二层窗下沿 z', A.S2[0], dict(白天=5.60, 夜景=5.35)),
        ('高度', '最西一樘门洞顶 z', A.DOOR_W, dict(白天=2.80)), ('西面', '敞口南边 y', A.RECESS[0], dict(白天=-33.90)), ('西面', '敞口北边 y', A.RECESS[1], dict(白天=-26.70)),
        ('西面', '敞口下沿 z', A.RECESS[2], dict(白天=5.60)), ('西面', '敞口上沿 z', A.RECESS[3], dict(白天=8.30)), ('西面', '镂空砖上沿 z', A.HOLED[3], dict(白天=16.05, 航拍=16.10)),
        ('西面', '镂空砖下沿 z', A.HOLED[2], dict(白天=9.45, 航拍=9.90))):
    add(part, item, model, **seen)

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([['部位', '项目', '模型 (m)', '白天', '夜景', '航拍', '最大差', '备注'], *rows])
over = [r for r in rows if r[-1]]
print(f'共 {len(rows)} 项，{len(rows)-len(over)} 项相差不超过 0.3 m；超出：', [(r[1], r[2], r[3:6], r[6]) for r in over])
