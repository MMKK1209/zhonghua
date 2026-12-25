"""教学楼 0.2.0 样板间的近景，也能渲染 0.1.2 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

bpy = Q.P.bpy
Q.P.SHOTS = {
    'RoomAisle': ((-79.9, 13.17, 7.05), (-72.0, 13.45, 6.75), 18),       # 从后墙看中间过道和讲台
    'RoomNorth': ((-73.3, 10.4, 7.15), (-78.0, 17.4, 6.75), 18),         # 从前门看北窗和后门
    'RoomSouth': ((-79.7, 16.0, 7.15), (-74.6, 9.4, 6.75), 18),          # 从后门看南窗和前门
    'RoomStage': ((-74.9, 11.2, 7.0), (-71.95, 14.3, 6.55), 20),         # 讲台、讲桌和白板
    'RoomSign': ((-74.55, 7.55, 7.35), (-73.82, 8.78, 7.44), 45),        # 班牌
    'RoomFacade': ((-76.8, 1.0, 6.9), (-76.8, 8.9, 7.1), 24)}            # 南外廊外看这间的窗
Q.LIFTED.update(RoomAisle=1.5, RoomNorth=1.4, RoomSouth=1.4, RoomStage=1.5, RoomSign=.9, RoomFacade=.3)

if __name__ == '__main__':
    Q.P.main()
