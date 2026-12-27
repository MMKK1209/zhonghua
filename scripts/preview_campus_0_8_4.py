"""全校 0.8.4 的食堂北走道和一层北入口，也能渲染 0.8.3 作对照。用法同 preview_campus_0_6_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

走道在平台下面，光线暗，这几个镜头把曝光调亮，只影响渲染。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

P.SHOTS = {'Passage': ((24.5, -57.0, 1.6), (56, -57.6, 1.3), 24), 'Corner': ((44.5, -55.4, 1.4), (54.5, -64.5, 1.2), 20), 'Entry1': ((56.8, -55.0, 1.4), (50.6, -67.8, 1.5), 20), 'Platform': ((48.0, -62.9, 1.75), (66, -64.2, 1.4), 20),
           'EastVoid': ((71.5, -54.6, 1.6), (62, -63.6, 1.5), 20), 'Inside': ((44.6, -78.5, 1.75), (52.5, -67.0, 1.5), 22), 'North1': ((33.5, -75.0, 1.75), (43.0, -60.6, 1.7), 22), 'North2': ((30.5, -50.5, 5.65), (37.5, -60.5, 6.2), 20), 'Hall2North': ((36.5, -73.5, 6.2), (35.2, -60.8, 5.75), 24)}
UNDER = {'Passage': 1.2, 'Corner': 1.4, 'Entry1': 1.4, 'Platform': 1.4, 'EastVoid': 1.4, 'North2': .8, 'Inside': 1., 'North1': 1., 'Hall2North': .75}
_camera = P.camera


def camera(k):
    P.bpy.context.scene.view_settings.exposure = UNDER.get(k, -.1)
    for m in P.bpy.data.materials:
        if m.name == 'ST_专项_线灯扩散面':
            p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .97, .92, 1), 14. if k in ('Inside', 'North1', 'Hall2North') else 12.
    return _camera(k)


P.camera = camera

if __name__ == '__main__':
    P.main()
