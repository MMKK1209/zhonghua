"""全校 0.3.3：从 0.3.2 换上教学楼 0.2.2（含高三(4)班样板间）。STREAM V6.9.4、行政楼 0.2.1 和场地都不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_3_3.py [-- 输出.blend]
"""
import csv
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_3_0 as C
from campus_0_3_0 import MODEL, ROOT

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_3_2.blend', MODEL/'Zhonghua_Yuhua_0_3_3.blend'
TEACH = MODEL/'Teaching_0_2_2.blend'
PREV = ROOT/'previews/Campus_0_3_3'
VERSION, REVIEW = '0.3.3', '全校 0.3.3 复核'


def pending():
    """场地没有改，待核项与 0.3.2 相同。"""
    with (ROOT/'previews/Campus_0_3_2/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    top = bpy.data.collections['教学楼']
    n = 0
    for o in list(top.all_objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and not me.users:
            bpy.data.meshes.remove(me)
        n += 1
    for c in [*top.children_recursive, top]:
        bpy.data.collections.remove(c)
    log['移除教学楼 0.1.2'] = n
    C.TEACH = TEACH
    C.teaching(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, '0.2.2'
    s['范围'] = s['范围'].replace('教学楼 0.1.2', '教学楼 0.2.2')
    assert '教学楼 0.2.2' in s['范围']
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
