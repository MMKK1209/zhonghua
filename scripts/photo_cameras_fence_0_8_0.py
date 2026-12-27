"""围墙的照片机位。用法同 photo_cameras_gate_0_7_0.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_fence_0_8_0.py -- 输出目录 前缀 [镜头名...]

FDy01 至 FDy09 沿用操场航拍的机位（photo_field_0_4_2.py），照片有镜头畸变，渲染图没有，对照前要先把照片拉正。
FNorth 是 ref_17，用教学楼和北门一带反算；FEast 是 ref_00，沿用西大门 GAir；FCorner 是 jx05，用教学楼三面山墙的檐口角点反算，
眼高按人的高度约束，残差在 3 像素内。FEast 往南越远偏得越多，y = -120 处约偏 5 m，只用来看近处。
"""
from math import asin, atan2
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import photo_cameras as old
import photo_field_0_4_2 as D

CAMERAS = old.CAMERAS


def dy(key, name, file, crop):
    c, a, f = D.CAMERAS[key]
    rt, dn, fw = D.axes(a)
    y, p = atan2(fw[1], fw[0]), asin(fw[2])
    r0 = np.cross(fw, [0, 0, 1])
    r0 /= np.linalg.norm(r0)
    return dict(name=name, file='操场/'+file, size=(D.W, D.H), eye=tuple(float(v) for v in c), angle=(y, p, atan2(float(rt@np.cross(r0, fw)), float(rt@r0))), f=f, centre=(516.5, 290.5), crop=crop, distorted=True)


KEYS = {
    'FDy01': dy('dy01', '停车场旁', 'dy01_器械区_2024-12.jpg', (200, 0, 800, 330)),
    'FDy04': dy('dy04', '西侧步道旁', 'dy04_西侧步道与坐凳墙_2024-12.jpg', (0, 0, 620, 349)),
    'FDy05': dy('dy05', '东南角起跑区旁', 'dy05_东南角起跑区_2024-12.jpg', (0, 0, 780, 330)),
    'FDy07': dy('dy07', '龙翔路', 'dy07_小花园与南半场_2024-12.jpg', (180, 0, 780, 330)),
    'FDy09': dy('dy09', '育群路南段', 'dy09_全场俯拍_2024-12.jpg', (560, 30, 1033, 330)),
    'FNorth': dict(name='西北角和北门', file='ref_17.jpg', size=(1700, 1484), eye=(-150.5694, 224.6898, 96.8175), angle=(-.8852, -.1729, .0048), f=1307.3667, centre=(850, 742), crop=(340, 960, 1240, 1484)),
    'FWestGate': dict(name='西门停车场', file='ref_17.jpg', size=(1700, 1484), eye=(-150.5694, 224.6898, 96.8175), angle=(-.8852, -.1729, .0048), f=1307.3667, centre=(850, 742), crop=(1300, 940, 1700, 1170)),
    'FEast': dict(name='经九路食堂东车行口', file='ref_00.jpg', size=(1700, 1323), eye=(130.250, -3.764, 45.779), angle=(-2.3186, -.0657, -.0029), f=1160.4, centre=(850, 661.5), crop=(200, 980, 1010, 1323)),
    'FCorner': dict(name='西北角路口', file='教学楼/jx05_西北侧路口看三栋山墙_2024-10.jpg', size=(872, 1059), eye=(-115.532, 112.032, 3.644), angle=(-.960, .405, -.036), f=961.772, centre=(436, 529.5), crop=(0, 560, 872, 1059)),
}
CAMERAS.clear()
CAMERAS.update(KEYS)
project, ray, render = old.project, old.ray, old.render

if __name__ == '__main__':
    render()
