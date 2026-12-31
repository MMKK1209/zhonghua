"""楼顶农场的渲染图，模型不保存。镜头用教学楼平面坐标。

    blender -b 植被文件.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_roof_farm.py -- 输出目录 [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_1_0.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]
exec(compile(_t, 'preview_campus_vegetation_0_1_0.py', 'exec'))
# Air：和航拍 nc01 同一机位，南楼西段在左上，图上右边是北
SHOTS.clear()
SHOTS.update({'Air': ((-52.0, 58.1, 107), (-52.0, 58.12, 21), 17), 'NorthRoof': ((-86, 80, 33), (-52, 97, 21), 24), 'MidRoof': ((-34, 44, 31), (-46, 58, 21), 24), 'House': ((-28, 3, 30), (-58, 14, 22), 26), 'WalkN': ((-47.2, 89.1, 22.85), (-62, 95.5, 21.3), 22), 'WalkG': ((-59.5, 51.6, 22.85), (-47, 57.5, 21.4), 22), 'HouseDoor': ((-37.5, 10.2, 22.9), (-43.5, 14.2, 22.4), 24), 'Corridor': ((-19.6, 20.6, 23.1), (-17, 40, 21.2), 24)})
CLOSE = ('WalkN', 'WalkG', 'HouseDoor', 'Corridor')
if __name__ == '__main__':
    a = [k for k in sys.argv[sys.argv.index('--')+2:] if k in SHOTS]
    i = sys.argv.index('--')+2
    want = a or list(SHOTS)
    f = bpy.data.collections['植被_屋顶农场']
    near = bpy.data.collections['植被_屋顶农场_近景']
    for group, on in ((sorted(set(want)-set(CLOSE)), False), ([k for k in want if k in CLOSE], True)):
        if group:
            near.hide_render = near.hide_viewport = not on
            for c in f.children:
                if c != near:
                    c.hide_render = c.hide_viewport = on
            sys.argv[i:] = group
            main()
