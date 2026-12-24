"""全校 0.2.1：从 0.2.0 换上行政楼单体 0.1.1，其余对象不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_2_1.py [-- 输出.blend]
"""
from pathlib import Path
import shutil
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_2_0 as N

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Zhonghua_Yuhua_0_2_0.blend', ROOT/'models/blender/Zhonghua_Yuhua_0_2_1.blend'
PREV = ROOT/'previews/Campus_0_2_1'
VERSION, ADMIN = '0.2.1', '0.1.1'


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    top = bpy.data.collections['行政楼']
    old = list(top.all_objects)
    assert old and all(o.name.startswith('XZ_') for o in old)
    for o in old:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    for c in [*top.children, top]:
        bpy.data.collections.remove(c)
    N.ADMIN = ROOT/'models/blender/Admin_0_1_1.blend'
    count, merged = N.bring()
    assert not [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['行政楼版本'] = VERSION, ADMIN
    s['范围'] = s['范围'].replace('行政楼 0.1.0', f'行政楼 {ADMIN}')
    assert ADMIN in s['范围']
    print('LOG', dict(换下=len(old), 放入=count, 并回材质=merged))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    PREV.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT/'previews/Campus_0_2_0/pending.csv', PREV/'pending.csv')      # 全校的待核项没有变化
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
