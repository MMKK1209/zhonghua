"""教学楼 0.1.1 平台和南院电梯的近景，单体和全校都能用（对照图用全校，带地面）。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

Q.P.SHOTS = {
    'CornerDeck': ((-41.5, 36.5, 9.6), (-27, 23.5, 3.4), 22),          # 南院转角平台
    'CornerTop': ((-19.2, 31.5, 7.05), (-31, 22, 5.6), 20),            # 站在长廊二层看平台
    'PitStair': ((-19.0, 24.4, 2.75), (-31, 24.4, .2), 20),            # 站在长廊一层看楼梯口
    'SouthDeck': ((-52, 33.5, 2.6), (-65, 21, 4.6), 22),               # 南楼北侧平台
    'NorthYard': ((-40, 68, 4.2), (-56, 86, 4.0), 22),                 # 北楼南侧平台
    'SouthLift': ((-41, 31.5, 2.6), (-22.5, 39.5, 12.5), 20)}           # 南院电梯
Q.LIFTED.update(PitStair=1.2, CornerTop=.5, SouthDeck=.4, NorthYard=.2, SouthLift=.2)

if __name__ == '__main__':
    Q.P.main()
