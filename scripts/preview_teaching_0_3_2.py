"""教学楼 0.3.2 样板间的书本和书包，也能渲染 0.3.1 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

Q.P.SHOTS = {
    'RoomAisle': ((-79.9, 13.17, 7.05), (-72.0, 13.45, 6.75), 18),       # 从后墙看中间过道和讲台
    'RoomFront': ((-72.5, 12.3, 7.55), (-78.5, 13.6, 6.2), 18),          # 从讲台看全班
    'AisleBags': ((-80.1, 15.3, 6.75), (-75.5, 15.0, 6.05), 24),         # 过道①里挂的包
    'DeskClose': ((-73.9, 13.1, 7.25), (-75.9, 12.2, 6.15), 28),         # 桌面和桌斗近看
    'BackRow': ((-80.25, 10.0, 7.2), (-78.3, 13.6, 5.95), 20),           # 最后一排的椅背
    'Lectern': ((-74.3, 12.5, 7.2), (-73.2, 13.95, 6.2), 32)}            # 讲桌
Q.LIFTED.update(RoomAisle=1.5, RoomFront=1.5, AisleBags=1.5, DeskClose=1.4, BackRow=1.5, Lectern=1.5)

if __name__ == '__main__':
    Q.P.main()
