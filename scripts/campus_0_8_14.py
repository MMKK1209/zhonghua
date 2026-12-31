"""全校 0.8.14：从 0.8.13 增量，换入教学楼 0.3.2（高三(4)班样板间摆书本和书包）。其余对象不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_14.py [-- 输出.blend]
"""
from pathlib import Path
import csv
import json
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_8_12 as OLD

MODEL, ROOT = OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_13.blend', MODEL/'Zhonghua_Yuhua_0_8_14.blend'
TEACH, TEACH_VERSION = MODEL/'Teaching_0_3_2.blend', '0.3.2'
PREV = ROOT/'previews/Campus_0_8_14'
VERSION = '0.8.14'
OLD.TEACH = TEACH                                              # 换楼的步骤和 0.8.12 相同


def pending():
    with (ROOT/'previews/Campus_0_8_13/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    assert args or not path.exists(), f'不覆盖已有文件 {path}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    OLD.teaching(log)
    bpy.context.view_layer.update()
    dup = [m.name for m in bpy.data.materials if m.users and m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, TEACH_VERSION
    assert s['范围'].count('教学楼 0.3.1') == 1, s['范围']
    s['范围'] = s['范围'].replace('教学楼 0.3.1', '教学楼 0.3.2')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('SAVED', path, round(path.stat().st_size/1e6, 1), 'MB', flush=True)


if __name__ == '__main__':
    main()
