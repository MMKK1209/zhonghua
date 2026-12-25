"""教学楼 0.1.0 的预览。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

P.SHOTS = {
    'Corridor2F': ((-88.5, 18.7, 7.05), (-60, 18.4, 6.7), 20),       # 南楼二层北外廊，向东
    'Facade3F': ((-70.5, 6.3, 10.95), (-56, 8.6, 10.5), 20),          # 南楼三层南外廊，看教室门窗
    'Lobby3F': ((-19.0, 39.0, 10.95), (-16.5, 62, 10.5), 20),          # 长廊三层，看饮水机间和厕所
    'LiftHall': ((-14.2, 76.4, 14.85), (-21.6, 74.2, 14.4), 20),       # 长廊四层，北院电梯厅门
    'Stair1F': ((-60.2, 51.0, 2.75), (-60.6, 60, 3.4), 20),           # 中楼楼梯一
    'Stair3F': ((-61.0, 53.2, 10.95), (-60.9, 60, 9.9), 18),
    'GrandFoot': ((-17.8, 24.4, 2.75), (-32, 24.4, 4.4), 22),         # 大台阶脚下，从长廊向西
    'GrandTop': ((-34.5, 32.5, 8.2), (-26, 22, 4.0), 22),
    'NorthYard': ((-44, 66.5, 7.0), (-62, 90, 5.0), 24),              # 北院，实景 jx24 的方向
    'NorthLift': ((-37.5, 66.5, 2.6), (-22, 76, 7.0), 24),            # 实景 jx22 的方向
    'BridgeStep': ((-4.5, 46.6, 19.8), (-13, 46.6, 17.6), 22),        # 四层北桥，看靠教学楼的台阶
    'BridgeSouth': ((-1.5, 18.9, 15.3), (-13, 23, 13.2), 22),
    'RoofStair': ((-50, 47.5, 26), (-62, 57, 21.8), 26),
    'NorthDeck': ((-36.5, 103.0, 7.1), (-66, 104.5, 6.2), 22),
    'EastWall': ((-2, 104, 7), (-12.4, 78, 9), 24),
    'Balcony': ((-12.0, 86.0, 10.8), (-11.8, 74, 11.2), 20)}

LIFTED = dict(Corridor2F=1.3, Facade3F=.5, Lobby3F=2.4, LiftHall=2.2, Stair1F=2.2, Stair3F=3.4, GrandFoot=1.0, GrandTop=.6, NorthLift=.5, Balcony=1.0)
_camera = P.camera


def camera(key):
    """室内和背光的镜头提高曝光，只影响预览。"""
    P.bpy.context.scene.view_settings.exposure = LIFTED.get(key, .1)
    return _camera(key)


P.camera = camera

if __name__ == '__main__':
    P.main()
