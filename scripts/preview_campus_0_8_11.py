"""全校 0.8.11 的行政楼北面和小路，也能渲染 0.8.10 作对照。输出目录 前缀 [draft] [镜头名...]。模型不保存。

Photo 与北面正面照片同机位，机位见 measure_admin_0_2_2.py。照片不入库。
"""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_admin_0_2_2 as Q
import preview_campus_0_2_0 as P

eye = np.array(Q.CAM[:3])
look = eye+Q.axes(*Q.CAM[3:6])[2]*20
lens = Q.CAM[6]/Q.SIZE[0]*36
P.SHOTS = {'Photo': (tuple(eye), tuple(look), lens), 'Path': ((-47.6, -5.2, 1.65), (-46.6, -17.9, 1.9), 26), 'Door': ((-46.2, -12.6, 1.6), (-46.5, -17.9, 1.9), 26),
           'Air': ((-56.0, 2.0, 15.0), (-47.5, -15.0, 1.5), 28), 'Windows': ((-45.0, -8.5, 11.0), (-42.5, -17.0, 12.0), 28), 'Second': ((-47.0, -9.5, 6.4), (-49.0, -17.9, 6.8), 28)}


def brighter(scene, *_):
    """北面背光，曝光比旧图高 1.5 档。旧脚本会藏起所有空物体，植被文件里的树是空物体实例，要放出来。"""
    scene.view_settings.exposure = 1.4
    scene.cycles.transparent_max_bounces = 24


def sky(s, old=P.sky):
    old(s)
    for o in s.objects:
        if o.type == 'EMPTY' and o.instance_collection and o.name.startswith('ZB_'):
            o.hide_render = False


if __name__ == '__main__':
    P.sky = sky
    bpy.app.handlers.render_pre.append(brighter)
    P.main()
