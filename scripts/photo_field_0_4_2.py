"""操场航拍视频的量测比对（全校 0.4.2）。截图和影像在 D:/zhzx/references/操场/，不入库。

机位沿用 photo_field_0_4_1.py。只有 dy05 往南移 1.0 m：那一帧当时用跑道弧线定位，跑道南移后重新反算，其余参数不变。
量的是这一版改动的部分：红边外缘、球场角点、篮球架底座、高杆灯柱脚、起跑区。
普通 Python：python scripts/photo_field_0_4_2.py   写 previews/Campus_0_4_2/measure.csv
"""
import csv
from pathlib import Path

import numpy as np

import field_plan_0_4_2 as F
import photo_field_0_4_1 as Q
import photo_field_0_4_0 as R

W, H, axes, project = Q.W, Q.H, Q.axes, Q.project
CAMERAS = Q.CAMERAS
_c = CAMERAS['dy05']
CAMERAS['dy05'] = ((_c[0][0], -188.4085, _c[0][2]), *_c[1:])

xw, xe, hw = F.COURT
Y = F.HOOPS_Y
G = -1.0                                                  # 西侧高杆灯立在斜坡上，柱脚约低 1 m


# 截图, 部位, 模型点, 像素, 模型这一点是不是由这一帧定的
POINTS = [
    *[('dy06', f'{n} {k}', (x, Y[n]+s*hw, 0), p, 1) for n, k, x, s, p in (('南3', '西南角', xw, -1, (420.6, 160)), ('南3', '西北角', xw, 1, (425.6, 243.4)), ('南3', '东南角', xe, -1, (183, 174.4)), ('南3', '东北角', xe, 1, (158, 263)),
                                                                         ('南2', '西南角', xw, -1, (426.4, 251.4)), ('南2', '西北角', xw, 1, (432.4, 358.4)), ('南2', '东南角', xe, -1, (155.6, 271)), ('南2', '东北角', xe, 1, (125, 387)), ('南1', '西南角', xw, -1, (433, 368.4)))],
    *[(c, f'南3 {k}', (x, Y['南3']-hw, 0), p, 1) for c, k, x, p in (('dy07', '西南角', xw, (277, 305)), ('dy07', '东南角', xe, (45, 357)), ('dy08', '西南角', xw, (249.4, 220)), ('dy08', '东南角', xe, (95, 272)))],
    *[('dy06', f'篮球架底座 {n}', (xe+.45, Y[n], 0), p, 0) for n, p in (('南3', (166, 217)), ('南2', (137, 323)))],
    *[('dy09', f'西侧红边 {i+1}', None, p, 0) for i, p in enumerate(((636.7, 95), (678.3, 121.7), (720, 148.3), (586.7, 73.3), (541.7, 61.7)))],
    *[('dy08', f'西侧红边 {i+1}', None, p, 0) for i, p in enumerate(((602.5, 58.8), (652.5, 75), (702.5, 96), (765, 136), (815, 172.5), (865, 208.8)))],
    *[('dy06', f'球场灯 {i+1} 柱脚', (*F.LAMPS[i], 0), p, 1) for i, p in ((4, (347.5, 371.3)), (5, (197, 384.5)), (6, (351.3, 252)), (7, (220.5, 261.3)), (8, (354.5, 160)), (9, (238.3, 168)))],
    ('dy01', '高杆灯_西北 柱脚', (*F.MASTS['西北'], 0), (225, 341.7), 1),
    ('dy09', '高杆灯_西 柱脚', (*F.MASTS['西'], G), (595.4, 38.5), 1), ('dy08', '高杆灯_西 柱脚', (*F.MASTS['西'], G), (671.3, 33.8), 1),
    *[('dy05', k, (x, y, 0), p, 1) for k, x, y, p in (('110 米起跑线 东端', F.STRAIGHT, F.START_LINE, (151, 280)), ('110 米起跑线 西端', F.STRAIGHT-9.76, F.START_LINE, (492.5, 242)), ('端线 西端', F.STRAIGHT-9.76, F.END_LINE, (474, 207.5)),
                                                    ('百米起跑线 西端', F.STRAIGHT-9.76, F.MID_LINE, (607.5, 451)), ('红边 东南角', F.START_E, F.START_S, (57.5, 245)), ('红边 西南角', F.START_W, F.START_S, (495, 201)))],
    ('dy06', '端线 东端', (F.STRAIGHT, F.END_LINE, 0), (433, 87), 0), ('dy06', '端线 西端', (F.STRAIGHT-9.76, F.END_LINE, 0), (507, 82), 0)]


def nearest(cam, px):
    """红边上离这个像素最近的一点。"""
    ring = [(x+(u-x)*t, y+(v-y)*t, 0) for (x, y), (u, v) in zip(F.ring(F.R_RED), F.ring(F.R_RED)[1:]) if x < F.CX and u < F.CX for t in np.arange(0, 1, .02 if abs(v-y) > 10 else .2)]
    return min(ring, key=lambda X: np.hypot(*(np.array(project(cam, X)[:2])-px)))


def rows():
    out = []
    for cam, name, X, px, used in POINTS:
        X = X or nearest(cam, px)
        u, v, d = project(cam, X)
        r = float(np.hypot(u-px[0], v-px[1]))
        out.append((cam, name, *[round(float(c), 2) for c in X], *px, round(float(u), 1), round(float(v), 1), round(r, 1), round(float(d)*r/CAMERAS[cam][2], 2), '是' if used else '否'))
    for cam, px in (('cc03', 843), ('cc04', 488)):          # 2025-11 照片，只比左右
        X = (*F.MASTS['西'], F.MAST_H-4.4)
        u, v, d = R.project(cam, X)
        out.append((cam, '高杆灯_西 灯头（只比左右）', *[round(float(c), 2) for c in X], px, '', round(float(u), 1), '', round(abs(float(u)-px), 1), round(float(d)*abs(float(u)-px)/R.CAMERAS[cam][2], 2), '否'))
    return out


if __name__ == '__main__':
    o = Path(__file__).resolve().parents[1]/'previews/Campus_0_4_2/measure.csv'
    o.parent.mkdir(parents=True, exist_ok=True)
    r = rows()
    with o.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([('截图', '部位', 'x', 'y', 'z', '画面像素u', '画面像素v', '模型像素u', '模型像素v', '差（像素）', '横向差（米）', '由这一帧定的'), *r])
    for k in sorted(r, key=lambda t: -t[10])[:14]:
        print(k)
    a = np.array([k[10] for k in r])
    b = np.array([k[10] for k in r if k[-1] == '否'])
    print(len(r), '处，中位', np.median(a).round(2), '最大', a.max(), '；不是由该帧定的', len(b), '处，中位', np.median(b).round(2), '最大', b.max())
