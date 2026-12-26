"""全校 0.4.2 的操场，也能渲染 0.4.1 作对照。用法同 preview_campus_0_4_1.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_field_0_4_2                                    # noqa: F401  先换掉 dy05 的机位
import preview_campus_0_4_1 as V

P = V.P
_old = P.SHOTS
P.SHOTS = {**{k: _old[k] for k in ('DyCourts', 'DyAll', 'DyGarden', 'DyStart', 'DyGym', 'DyPath', 'Courts', 'HoopEastSide', 'Stairs', 'Aerial')},
           'CourtsTop': ((0, -172, 52), (0, -172.01, 0), 28), 'CourtsNorth': ((-17.5, -78.5, 9), (3, -108, 0), 24), 'CourtSE': ((4.5, -189.5, 1.65), (15.5, -197.5, .2), 24), 'CourtEnd': ((9.0, -168.5, 1.65), (14.5, -190, 1.2), 24),
           'EdgeWest': ((-108.5, -130, 1.65), (-113.6, -146, 0), 24), 'EdgeNorth': ((-78, -60, 1.65), (-88, -62.5, .2), 24), 'EdgeSouth': ((-72, -226, 1.65), (-52, -229.5, -.2), 24),
           'MastNW': ((-101, -80, 1.65), (-107, -67, 8.5), 18), 'MastW': ((-112, -193, 1.65), (-127, -209, 8), 18), 'TrackN': ((-64.2, -84, 46), (-64.2, -84.01, 0), 24)}

if __name__ == '__main__':
    P.main()
