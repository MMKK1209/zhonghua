"""全校 0.8.7：从 0.8.6 增量，换入食堂体育馆 0.4.0（羽毛球馆改布置，补完厨卫、教师餐厅、机房和馆下房间）。用户 2026-12-28 批准。其余对象一个不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_7.py [-- 输出.blend]
"""
from pathlib import Path
import csv, json, sys, time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_5_1 as C5
import campus_0_8_6 as OLD

MODEL, ROOT = OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_6.blend', MODEL/'Zhonghua_Yuhua_0_8_7.blend'
CANTEEN, CANTEEN_VERSION = MODEL/'Canteen_0_4_0.blend', '0.4.0'
PREV = ROOT/'previews/Campus_0_8_7'
VERSION = '0.8.7'


def pending():
    """全校清单没有新增：食堂室内的待核都在食堂 0.4.0 的清单里。"""
    with (ROOT/'previews/Campus_0_8_6/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    C5.CANTEEN = CANTEEN
    C5.canteen(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['食堂体育馆版本'] = VERSION, CANTEEN_VERSION
    assert '食堂体育馆 0.3.0（含羽毛球馆、风雨操场、三四层室内；' in s['范围'], s['范围']
    s['范围'] = s['范围'].replace('食堂体育馆 0.3.0（含羽毛球馆、风雨操场、三四层室内；', '食堂体育馆 0.4.0（含整栋室内；')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
