"""全校 0.3.0 与 STREAM V6.9.4 的预览。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

P.SHOTS = {
    'Aerial': ((-96.9, -118.5, 114.1), (-24.0, 12.5, 5), 28.2),              # 实景 …90_16.jpg
    'AerialNorth': ((-150, 215, 82), (-45, 45, 8), 30),                      # 实景 ref_17.jpg
    'Platform': ((-8.4, -22.9, 7.2), (-30, 10, 10.5), 19),                  # 实景 ref_15.jpg
    'Lane': ((-4.2, 97.6, 4.65), (-12.4, 66, 9.5), 20),                      # 实景 youfang51
    'WestDoors': ((-14, 60, 13), (-.2, 34, 13), 24),                          # STREAM 西山墙
    'Corridor2F': ((9.5, 47.0, 10.75), (-.2, 47.0, 10.5), 22),                # STREAM 二层走廊看北桥门
    'YardSouth': ((-70, 30, 7.05), (-22, 32, 8), 22)}
_camera = P.camera


def camera(key):
    P.bpy.context.scene.view_settings.exposure = {'Corridor2F': 1.6, 'Lane': .6}.get(key, .1)
    return _camera(key)


P.camera = camera

if __name__ == '__main__':
    P.main()
