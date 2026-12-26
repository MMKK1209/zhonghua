"""全校 0.5.1 的电梯和红色楼梯，也能渲染 0.5.0 作对照。用法同 preview_campus_0_5_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_5_0 as V

P = V.P
_old = P.SHOTS
P.SHOTS = {**{k: _old[k] for k in ('CanteenNW', 'NWStair', 'SouthStair', 'WestWalk', 'Arcade', 'Porch', 'Deck3F', 'CanteenSW')},
           'LiftSW': ((-6, -76, 1.65), (8, -62.5, 6.5), 22), 'LiftGround': ((3.6, -57.2, 1.65), (8.2, -62.2, 1.5), 22), 'LiftSecond': ((17.2, -57.4, 5.7), (7.5, -61.2, 4.9), 22), 'LiftThird': ((2.5, -56.2, 10.7), (8.4, -62.0, 10.0), 22),
           'RedStair': ((2.5, -197.0, 1.65), (17.6, -187.0, 2.0), 28), 'RedFoot': ((11.4, -196.2, 1.65), (17.4, -190.4, .9), 24), 'RedTop': ((17.6, -178.5, 4.8), (17.0, -190.5, 1.6), 22), 'NightHall': ((9.5, -92, 1.65), (24, -92, 1.8), 22)}

if __name__ == '__main__':
    P.main()
