"""教学楼 0.2.3 的教室和走廊，也能渲染 0.2.2 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

bpy = Q.P.bpy
Q.P.SHOTS = {
    'CorridorSign': ((-68.3, 7.75, 6.87), (-58.3, 8.35, 7.35), 45),      # jx01 的方向，南楼二层南外廊
    'CorridorNear': ((-79.5, 6.35, 7.0), (-73.5, 9.2, 7.15), 20),        # 样板间门窗
    'WestRear': ((-91.6, 10.1, 7.05), (-84.5, 14.2, 6.6), 18),          # 西端教室（C，二层高三5班），从后往前
    'WestFront': ((-84.3, 11.0, 7.10), (-92.0, 15.6, 6.4), 18),         # 同一间，从讲台看后墙和空调小间
    'East1F': ((-44.0, 10.1, 2.75), (-36.2, 14.0, 2.75), 18),           # 南楼东头一层（A），格栅高 3.35
    'North4F': ((-56.0+3.0, 91.4, 14.85), (-49.0+3.0, 95.6, 14.4), 18),  # 北楼四层第三间（B）
    'Sample': ((-78.6, 15.2, 6.95), (-73.6, 9.6, 7.35), 22)}            # 样板间，窗上沿改后
Q.LIFTED.update(CorridorSign=1.3, CorridorNear=1.3, WestRear=1.4, WestFront=1.4, East1F=1.4, North4F=1.4, Sample=1.5)
_camera = Q.P.camera


def camera(key):
    r = _camera(key)
    dark = key in ('WestRear', 'WestFront', 'East1F', 'North4F') and not any(o.name.startswith('JX_4F_北楼教室') for o in bpy.data.objects)
    bpy.context.scene.view_settings.exposure += 1.6 if dark else 0.        # 0.2.2 的空教室没有灯
    return r


Q.P.camera = camera

if __name__ == '__main__':
    Q.P.main()
