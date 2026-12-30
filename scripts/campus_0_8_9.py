"""全校 0.8.9：从 0.8.8 增量，换入教学楼 0.2.6（长廊饮水机间和南楼一层饮水间的饮水机和装修）。用户 2026-12-30 批准。其余对象一个不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_9.py [-- 输出.blend]
"""
from pathlib import Path
import csv
import json
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_3_0 as C
import campus_0_8_8 as OLD

MODEL, ROOT = OLD.MODEL, OLD.ROOT
BASE, OUT = OLD.OUT, MODEL/'Zhonghua_Yuhua_0_8_9.blend'
TEACH, TEACH_VERSION = MODEL/'Teaching_0_2_6.blend', '0.2.6'
PREV = ROOT/'previews/Campus_0_8_9'
VERSION = '0.8.9'


def pending():
    """全校清单没有新增：饮水机的待核都在教学楼 0.2.6 的清单里。"""
    with (ROOT/'previews/Campus_0_8_8/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def teaching(log):
    """换掉整个“教学楼”集合，挂回原来的上级。"""
    top = bpy.data.collections['教学楼']
    old = list(top.all_objects)
    me, subs = {o.data for o in old}, list(top.children_recursive)
    parents = [c for c in [bpy.context.scene.collection, *bpy.data.collections] if '教学楼' in c.children]
    assert len(parents) == 1, parents
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    for m in me:
        if m and m.users == 0:
            bpy.data.meshes.remove(m)
    for c in [*subs, top]:
        bpy.data.collections.remove(c)
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(TEACH), link=False) as (src, dst):
        dst.collections = ['教学楼']
    top = dst.collections[0]
    assert top.name == '教学楼', top.name
    parents[0].children.link(top)
    log['教学楼'] = dict(换掉=len(old), 对象=len(top.all_objects), 并回材质=C.merge_materials(top.all_objects, have))


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    teaching(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, TEACH_VERSION
    assert s['范围'].count('教学楼 0.2.5') == 1, s['范围']
    s['范围'] = s['范围'].replace('教学楼 0.2.5', '教学楼 0.2.6')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
