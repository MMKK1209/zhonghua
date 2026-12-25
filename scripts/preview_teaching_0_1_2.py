"""教学楼 0.1.2 门的近景，单体和全校都能用，也能渲染 0.1.1 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

bpy = Q.P.bpy
Q.P.SHOTS = {
    'ClassDoor': ((-83.35, 5.75, 2.75), (-83.35, 9.5, 2.45), 20),        # 南楼一层南面：教室门和小房间门
    'ClassOpen': ((-83.35, 5.75, 2.75), (-83.35, 9.5, 2.45), 20),        # 同一位置，门打开
    'ClassInside': ((-86.6, 12.6, 2.75), (-84.3, 9.6, 2.45), 20),        # 教室里看前门，门打开
    'SignRow': ((-88.6, 7.95, 7.05), (-60, 8.35, 6.95), 30),             # 南楼二层南外廊向东，实景 jx01 的方向
    'SignNear': ((-87.2, 7.2, 2.95), (-85.35, 8.75, 2.75), 32),
    'WashDoors': ((-20.9, 56.0, 2.75), (-16.1, 56.4, 2.55), 18),         # 长廊厕所、饮水间和高窗
    'ShaftDoors': ((-19.6, 51.7, 2.75), (-16.1, 51.6, 2.25), 20),
    'MidWash': ((-33.0, 52.6, 2.75), (-31.9, 56.6, 2.45), 20),
    'StairDoor': ((-70.6, 19.6, 2.75), (-70.6, 16.9, 2.45), 20),
    'CellarDoor': ((-18.0, 56.3, 2.75), (-21.3, 56.3, 2.3), 20)}
Q.LIFTED.update(ClassDoor=1.0, ClassOpen=1.0, ClassInside=2.4, SignRow=.9, SignNear=.8, WashDoors=3.4, ShaftDoors=3.0, MidWash=2.2, StairDoor=1.4, CellarDoor=4.4)
_camera = Q.P.camera


def camera(key):
    for o in bpy.data.objects:                                # 只有两个镜头把附近的门打开
        if '开度' in o.keys():
            v = .95 if key in ('ClassOpen', 'ClassInside') and o.name in ('JX_1F_南楼_M02_门框', 'JX_1F_南楼_M12_门框') else 0.
            if o['开度'] != v:
                o['开度'] = v
                o.update_tag()
    bpy.context.view_layer.update()
    return _camera(key)


Q.P.camera = camera

if __name__ == '__main__':
    Q.P.main()
