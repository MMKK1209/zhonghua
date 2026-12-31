"""植被 0.3.9 的预览：行政楼北面。给 0.3.8 和 0.3.9 各跑一次就是前后对照。用法同 preview_campus_0_8_11.py：输出目录 前缀 [draft] [镜头名...]。"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_8_11 as Q

P = Q.P
P.SHOTS = {'Photo': P.SHOTS['Photo'], 'Road': ((-49.0, -6.2, 1.65), (-55.5, -13.5, 1.6), 22), 'RoadEast': ((-46.5, -6.4, 1.65), (-40.0, -13.5, 1.5), 22),
           'Beds': ((-49.0, -7.0, 8.0), (-55.0, -12.5, .2), 26), 'BedsEast': ((-46.0, -7.0, 8.0), (-40.0, -12.8, .2), 26)}
if __name__ == '__main__':
    P.sky = Q.sky
    bpy.app.handlers.render_pre.append(Q.brighter)
    P.main()
