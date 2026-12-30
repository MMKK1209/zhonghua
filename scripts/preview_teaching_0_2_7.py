"""教学楼 0.2.7 的储物间和楼梯通道，也能渲染 0.2.6 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

预览在灯的位置加了面光源，只影响预览。Photo 与实景 references/储物柜 cw01 的机位相近。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q
from mathutils import Matrix, Vector
import teaching_0_2_0 as W

bpy = Q.P.bpy
Z = 5.45                                                      # 二层楼面
SHOTS = {'Photo': ((-81.66, 9.96, Z+1.36), (-83.74, 13.36, Z+.92), 22), 'Store': ((-82.0, 9.55, Z+1.6), (-82.0, 17.0, Z+1.35), 16), 'StoreBack': ((-54.9, 17.3, Z+1.6), (-55.1, 9.5, Z+1.35), 16),
         'PassSouth': ((-71.0, 8.3, Z+1.6), (-70.6, 18.0, Z+1.35), 20), 'PassNorth': ((-70.2, 19.6, Z+1.6), (-70.7, 9.0, Z+1.35), 20), 'PassMiddle': ((-63.1, 63.7, Z+1.6), (-63.5, 53.0, Z+1.35), 20)}


def lamps():
    for x, y, e in ((-82.0, 11.2, 32), (-82.0, 15.6, 32), (-55.1, 11.2, 32), (-55.1, 15.6, 32), (-70.6, 14.5, 14), (-63.4, 58.5, 14)):
        l = bpy.data.lights.new('预览灯', 'AREA')
        l.size, l.energy = .5, e
        o = bpy.data.objects.new('预览灯', l)
        o.matrix_world = W.WORLD@Matrix.Translation(Vector((x, y, Z+(2.72 if e > 20 else 2.65))))
        o.visible_camera = o.visible_glossy = False
        bpy.context.scene.collection.objects.link(o)


if __name__ == '__main__':
    Q.P.SHOTS = SHOTS
    Q.LIFTED.update({k: .6 if k in ('Photo', 'Store', 'StoreBack') else 1.4 for k in SHOTS})
    old = Q.P.sky
    Q.P.sky = lambda s: (old(s), lamps())
    Q.P.main()
