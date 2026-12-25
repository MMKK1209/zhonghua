"""行政楼 0.2.1 与全校 0.2.4 的预览。沿用 preview_campus_0_2_3.py 的光照和参数。模型不保存。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/preview_campus_0_2_4.py -- 输出目录 前缀 [draft] [镜头名...]
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_3 as Q

Q.OUTSIDE.update({
    'AerialNorth': ((-165, 95, 62), (-45, -5, 8), 34),                  # 全校，西北上空
    'NorthFace': ((-52, 30, 8), (-52, -20, 8.5), 28),
    'NorthNear': ((-52.0, -3.8, 1.7), (-60.0, -17.8, 7.6), 22),        # 北墙前，人眼高度
    'NorthEastEnd': ((-14.0, -10.0, 7.1), (-34.0, -18.0, 10.0), 26),    # 平台上看东北角
    'NorthWestEnd': ((-86.0, -6.0, 1.7), (-74.0, -17.5, 9.0), 24),
    'NorthFins': ((-40.0, -8.8, 10.5), (-44.0, -16.4, 12.6), 28)})
Q.INSIDE.update({'NorthRoomWindows': ((-52.5, -25.6, 1.75), (-56.0, -18.2, 1.7), 18)})

if __name__ == '__main__':
    Q.main()
