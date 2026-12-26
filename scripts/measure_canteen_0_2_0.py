"""电梯和红色楼梯与照片的比对。普通 Python：python scripts/measure_canteen_0_2_0.py。像素是 1280 × 720 的画面。写 previews/Canteen_0_2_0/measure.csv。"""
import csv
from pathlib import Path
from statistics import median

import numpy as np

import canteen_plan as C
import canteen_rooms_0_2_0 as R
import photo_cameras as base
import photo_cameras_canteen_0_2_0 as K

OUT = Path(__file__).resolve().parents[1]/'previews/Canteen_0_2_0/measure.csv'
f = lambda x, y: (128+x/2.934 if x is not None else None, y/2.934 if y is not None else None)
k = 1.892
L = lambda x, y: (x/k if x is not None else None, y/k if y is not None else None)
M = lambda x, y: (320+x/k if x is not None else None, 244.8+y/k if y is not None else None)
B = lambda x, y: (640+x/k if x is not None else None, 244.8+y/k if y is not None else None)
q = R.RED
y0, t = q['y0'], q['tread']
rail = C.DS+1.24
zl = C.DS-q['rise']*q['upper']
W = C.RAMP[0]-.055
# 镜头, 名称, 坐标, 像素, 是否参加反算
P = [('CRun', '走道西南角 上', (-4.69, -62.2, 9.88), f(752, 165), 1), ('CRun', '走道西南角 下', (-4.69, -62.2, 8.0), f(752, 378), 1), ('CRun', '藕红盒 左上', (16.25, -64.4, 15.31), f(1250, 130), 1), ('CRun', '藕红盒 右上', (16.25, -68.05, 15.31), f(1478, 122), 1),
     ('CRun', '藕红盒 左下', (16.25, -64.4, 7.92), f(1254, 570), 1), ('CRun', '藕红盒 右下', (16.25, -68.05, 7.92), f(1478, 574), 1), ('CRun', '砖盒北边', (18.7, -67.9, 18), f(1475, None), 1), ('CRun', '白框南边', (18.7, -65.0, 18), f(1293, None), 1),
     ('CRun', '藕红窗框 左上', (17.93, -74.8, 15.10), f(1877, 147), 1), ('CRun', '藕红窗框 左下', (17.93, -74.8, 9.80), f(1880, 455), 1),
     ('CRun', '电梯玻璃 北上角', (6.24, -62.24, 12.42), f(988, 165), 0), ('CRun', '电梯玻璃 南上角', (6.24, -64.30, 12.42), f(1140, 165), 0), ('CRun', '电梯顶帽 上沿', (6.20, -64.34, 13.59), f(None, 78), 0), ('CRun', '电梯竖缝', (6.24, -63.27, 11), f(1065, None), 0),
     *[('CRun', f'电梯横缝 {z}', (6.24, -64.30, z), f(None, v), 0) for z, v in ((10.55, 303), (8.73, 437), (7.06, 560))],
     ('CFront', '走道挡板 南上角', (15.43, -183.3, 3.98), L(828, 425), 1), ('CFront', '走道挡板 南下角', (15.43, -183.3, 2.10), L(828, 612), 1), ('CFront', '训练馆西南角横缝', (20.5, -183.4, 6.35), L(1138, 237), 1), ('CFront', '窗 南上角', (20.5, -181.66, 6.35), L(988, 252), 1), ('CFront', '窗 北上角', (20.5, -174.78, 6.35), L(557, 293), 1),
     ('CFront', '门套 南上角', (19.33, -173.9, 6.85), L(440, 260), 1), ('CFront', '门套 北上角', (19.33, -165.45, 6.85), L(37, 305), 1),
     ('CFront', '红楼梯 顶上平段折点', (W, y0, rail), L(918, 394), 0), ('CFront', '红楼梯 竖缝1 顶', (W, y0-1.25, rail-1.25*q['rise']/t), L(1040, 455), 0), ('CFront', '红楼梯 平台栏板顶', (W, q['land'], zl+1.24), M(1013, 182), 0), ('CFront', '红楼梯 末端栏板顶', (W, R.RED_END-.12, zl-q['rise']*(3+.12/t)+1.24), B(560, 257), 0)]


def main():
    rows = []
    for cam, name, X, px, used in P:
        c = K.old.CAMERAS[cam]
        m = K.project(cam, X)
        fw, _, _ = base.basis(c)
        d = [a-b for a, b in zip(m, px) if b is not None]
        r = float(np.hypot(*d) if len(d) == 2 else abs(d[0]))
        rows.append((c['name'], name, *[round(float(v), 2) for v in X], *['' if v is None else round(v, 1) for v in px], round(float(m[0]), 1), round(float(m[1]), 1), round(r, 1), round(r*float((np.array(X)-c['eye'])@fw)/c['f'], 2), '是' if used else '否'))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', encoding='utf-8-sig', newline='') as h:
        csv.writer(h).writerows([('照片', '位置', 'x', 'y', 'z', '照片u', '照片v', '模型u', '模型v', '差（像素）', '横向差（米）', '参加反算'), *rows])
    for cam in ('跑操视频', '红色楼梯正面'):
        for used in ('是', '否'):
            v = [r[-2] for r in rows if r[0] == cam and r[-1] == used]
            print(cam, '参加反算' if used == '是' else '没参加', len(v), '处，横向差中位', round(median(v), 2), '最大', max(v))


if __name__ == '__main__':
    main()
