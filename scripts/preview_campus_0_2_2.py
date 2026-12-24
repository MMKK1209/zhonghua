"""行政楼 0.1.2 与全校 0.2.2 的预览。沿用 preview_campus_0_2_0.py 的光照和参数。模型不保存。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/preview_campus_0_2_2.py -- 输出目录 前缀 [draft] [noscreen] [镜头名...]
noscreen：渲染时隐藏东面大屏，只为看清屏后的凹槽。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P
import preview_campus_0_2_1 as Q

SHOTS = {k: v for k, v in Q.SHOTS.items() if k != 'Screen'} | {
    'WestDoor': ((-83.0, -38.5, 1.7), (-75.05, -32.8, 4.4), 24),     # 雨篷、门和二层敞口
    'WestNotch': ((-81.0, -41.0, 11.0), (-74.2, -36.3, 12.4), 32),   # 西面凹槽和窗
    'EastNotch': ((-19.5, -34.8, 12.0), (-30.6, -36.35, 13.2), 40),
    'SouthPlates': ((-46.0, -52.0, 1.7), (-52.0, -43.98, 4.6), 24),  # 深灰平板和横缝
    'Fins': ((-40.0, -53.0, 10.5), (-44.0, -45.4, 12.6), 28),
    'RoofPatch': ((-62.5, -38.5, 21.5), (-56.6, -33.8, 17.0), 28)}

if __name__ == '__main__':
    P.SHOTS = SHOTS
    if 'noscreen' in sys.argv:
        import bpy
        bpy.data.objects['XZ_外立面_东面_大屏幕'].hide_render = True
    P.main()
