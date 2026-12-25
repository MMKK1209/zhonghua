"""教学楼 0.2.1 后墙墙报的近景，也能渲染 0.2.0 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q

bpy = Q.P.bpy
Q.P.SHOTS = {
    'BoardFront': ((-73.6, 13.3, 7.10), (-80.47, 13.3, 7.10), 27),       # 正对后墙
    'BoardPhoto': ((-76.6, 11.2, 7.05), (-80.4, 16.2, 7.35), 27),        # jx06 的方向
    'BoardDiscs': ((-78.3, 15.0, 7.35), (-80.47, 15.55, 7.33), 30)}      # 圆牌和斜线近景
Q.LIFTED.update(BoardFront=1.5, BoardPhoto=1.5, BoardDiscs=1.4)
_camera = Q.P.camera


def camera(key):
    o = bpy.data.objects.get('JX_2F_南楼_M03_门框')            # jx06 里后门开着
    if o:
        o['开度'] = .97 if key == 'BoardPhoto' else 0.
        o.update_tag()
        bpy.context.view_layer.update()
    return _camera(key)


Q.P.camera = camera

if __name__ == '__main__':
    Q.P.main()
