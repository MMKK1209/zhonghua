"""食堂 0.4.0 的预览。用法同 preview_canteen_0_3_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。PhotoGymS 是 cg10（2026-09）反算的机位。"""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_canteen_0_3_0 as Q

P = Q.P
Q.POSE['PhotoGymS'] = tuple(json.loads((Path(__file__).resolve().parent/'photo_canteen_0_4_0.json').read_text(encoding='utf-8'))['机位'])
SHOTS = {'GymWest': ((22.6, -137, 6.4), (45, -152, 3.6), 20), 'GymBasket': ((56.5, -135.4, 5.6), (65, -155, 3.8), 20), 'GymStandIn': ((29, -139, 4.8), (22.4, -147, 4.2), 26), 'GymTop': ((38.5, -134.8, 12.6), (40, -168, 3.2), 18),
         'Kitchen2': ((52.2, -103.4, 6.3), (63, -98, 5.7), 18), 'BackHall': ((65.8, -117.6, 6.3), (65.8, -90, 5.8), 20), 'Toilet2': ((32.9, -118.9, 6.2), (36, -125, 5.6), 16), 'Teacher2': ((38.2, -118.9, 6.3), (45, -125, 5.1), 18),
         'Plant2': ((67.6, -82.9, 6.2), (73, -85, 5.3), 18), 'Fan2': ((67.6, -86.7, 6.2), (73, -89, 5.3), 18), 'Plant4': ((28.6, -66.2, 15.0), (21, -67.2, 14.2), 18), 'Changing': ((55.9, -126.8, 4.8), (63, -131.5, 4.2), 18),
         'Under1': ((28.4, -143.4, 1.7), (18, -154, 1.1), 18), 'Under3': ((28.4, -166.4, 1.7), (17.5, -175, 1.1), 18), 'Facade': ((8, -163, 1.7), (17, -168, 1.6), 24)}
P.SHOTS.update(SHOTS)
P.SHOTS['PhotoGymS'] = None
if __name__ == '__main__':
    P.main()
