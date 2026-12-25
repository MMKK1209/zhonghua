"""教学楼 0.2.2 的桌椅和饮水间台阶，也能渲染 0.2.1 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q
from mathutils import Matrix, Vector
from stream_v6 import TURN

bpy = Q.P.bpy
Q.P.SHOTS = {
    'WaterDoor': ((-34.55, 6.3, 2.75), (-34.55, 9.8, 2.45), 22),        # 从南外廊正对饮水间门
    'WaterSteps': ((-32.9, 7.0, 2.65), (-34.7, 9.6, 1.65), 26),         # 斜看台阶
    'WaterOpen': ((-34.2, 6.9, 2.85), (-34.75, 10.4, 1.9), 24),         # 门打开，看室内地面
    'Corridor2F': ((-88.5, 18.7, 7.05), (-60, 18.4, 6.2), 20),          # 南楼二层北外廊
    'Lobby3F': ((-19.0, 39.0, 10.95), (-16.5, 62, 9.9), 20),            # 长廊三层
    'Stair3F': ((-61.0, 53.2, 10.95), (-60.9, 60, 9.9), 18),
    'RoomDoor': ((-72.6, 6.6, 7.0), (-73.6, 11.5, 5.6), 20),            # 从南外廊看样板间前门，两边地面相接
    'Toilet2F': ((-28.4, 12.9, 7.05), (-32.3, 9.9, 5.6), 18),           # 南楼二层卫生间，还没有洁具
    'ToiletDoor': ((-17.7, 60.3, 2.85), (-15.0, 60.95, 1.35), 22),        # 长廊一层卫生间，门打开
    'SeatsAisle': ((-80.0, 10.95, 7.05), (-73.0, 10.6, 6.3), 22),       # 后墙前看第 3、4 组和前门墙角
    'SeatSouth': ((-75.2, None, 6.63), (-71.93, 12.2, 6.95), 20)}       # 最南一列第一排学生的视线
Q.LIFTED.update(Toilet2F=5.2, ToiletDoor=4.6, Corridor2F=1.3, Lobby3F=2.4, Stair3F=3.4, RoomDoor=1.4, WaterDoor=1.3, WaterSteps=1.3, WaterOpen=1.6, SeatsAisle=1.4, SeatSouth=1.4)
_camera = Q.P.camera


def camera(key):
    if key == 'SeatSouth':                                    # 跟着座位走
        A = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
        at, to, lens = Q.P.SHOTS[key]
        Q.P.SHOTS[key] = ((at[0], (A.inverted()@bpy.data.objects['JX_2F_高三4班_课椅_412'].matrix_world.translation).y, at[2]), to, lens)
    for name, shot in (('JX_1F_南楼_M17_门框', 'WaterOpen'), ('JX_2F_南楼_M04_门框', 'RoomDoor'), ('JX_1F_长廊_M02_门框', 'ToiletDoor')):
        o = bpy.data.objects[name]
        o['开度'] = 1. if key == shot else 0.
        o.update_tag()
    bpy.context.view_layer.update()
    return _camera(key)


Q.P.camera = camera

if __name__ == '__main__':
    Q.P.main()
