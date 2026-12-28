"""植被 0.3.2：底图从全校 0.8.5 换成 0.8.6（食堂体育馆 0.3.0，场馆室内）。植物一棵不动，手工改过的也保留。用户 2026-12-28 要求。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_2.py [-- 底本.blend 输出.blend]

只改链接的文件名，不重新链接对象。食堂的新对象都在“食堂体育馆”集合里，跟着集合一起链进来。
"""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_1.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_2.blend'
OLD, NEW = 'Zhonghua_Yuhua_0_8_5.blend', 'Zhonghua_Yuhua_0_8_6.blend'
VERSION, CAMPUS = '0.3.2', '0.8.6'


def main():
    assert SRC != OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    local = {o.name for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    libs = [l for l in bpy.data.libraries if Path(l.filepath).name == OLD]
    assert len(libs) == 1, [l.filepath for l in bpy.data.libraries][:3]
    lib = libs[0]
    lib.filepath = lib.filepath.replace(OLD, NEW)
    lib.name = NEW
    lib.reload()
    base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_'))
    base.name = f'底图_全校_{CAMPUS.replace(".", "_")}（链接）'
    bpy.context.view_layer.update()                           # 重新载入后坐标要刷新，不然底图都在原点
    got = [o for o in base.all_objects if o.name.startswith(('SG_2F_羽毛球馆_', 'SG_3F_风雨操场_', 'SG_4F_乒乓球室_'))]
    assert len(got) > 60, len(got)
    s.name, s['版本'], s['底本'], s['底图'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name, f'全校 {CAMPUS}'
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    assert local == {o.name for o in bpy.data.objects if o.library is None}, '本文件的对象有增减'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('场馆对象', len(got), 'SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
