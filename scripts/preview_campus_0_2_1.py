"""行政楼 0.1.1 与全校 0.2.1 的预览。沿用 preview_campus_0_2_0.py 的光照和参数，另加几个近景。模型不保存。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/preview_campus_0_2_1.py -- 输出目录 前缀 [draft] [镜头名...]
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

KEYS = ('South', 'West', 'Descent', 'Under', 'Undercroft', 'Aerial')
SHOTS = {k: P.SHOTS[k] for k in KEYS} | {
    'WestNear': ((-88.0, -40.0, 1.7), (-75.05, -30.0, 9.0), 24),     # 西面敞口和镂空砖，人眼高度
    'Screen': ((-80.5, -33.5, 11.0), (-75.05, -30.0, 11.6), 28),     # 镂空砖近看
    'SouthNear': ((-52.0, -58.0, 1.7), (-60.0, -44.0, 7.6), 22),     # 南墙前人眼高度
    'SouthWindows': ((-57.0, -55.0, 11.0), (-60.0, -45.0, 11.6), 26),
    'StairSide': ((-43.0, -64.0, 1.7), (-28.0, -56.0, 3.6), 26)}

if __name__ == '__main__':
    P.SHOTS = SHOTS
    P.main()
