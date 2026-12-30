"""植被 0.3.6：底图从全校 0.8.9 换成 0.8.10（教学楼 0.2.8，储物间和储物柜）。植物一棵不动，手工改过的也保留。用户 2026-12-30 批准。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_6.py [-- 底本.blend 输出.blend]

只改链接的文件名，不重新链接对象。教学楼的新对象都在“教学楼”集合里，跟着集合一起链进来。
"""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_5.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_6.blend'
OLD, NEW = 'Zhonghua_Yuhua_0_8_9.blend', 'Zhonghua_Yuhua_0_8_10.blend'
VERSION, CAMPUS = '0.3.6', '0.8.10'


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
    got = [o for o in base.all_objects if o.name.startswith('JX_') and '_储物柜_' in o.name]
    assert len(got) == 720, len(got)
    s.name, s['版本'], s['底本'], s['底图'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name, f'全校 {CAMPUS}'
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    assert local == {o.name for o in bpy.data.objects if o.library is None}, '本文件的对象有增减'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('储物柜对象', len(got), 'SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
