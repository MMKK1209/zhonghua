"""全校 0.8.13：从 0.8.12 增量，换入教学楼 0.3.1（屋面改成菜地），南楼屋面西段放上温室 0.1.1。用户 2026-12-31 看图 1、图 2 同意。其余对象不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_13.py [-- 输出.blend]

温室单独一个集合「屋顶农场_温室」。近景草莓架的集合关着（隐藏并不渲染），要走近看再打开。
"""
from pathlib import Path
import csv
import json
import sys
import time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_3_0 as C
import campus_0_8_12 as OLD
import roof_farm_plan as R

MODEL, ROOT = OLD.MODEL, OLD.ROOT
BASE, OUT = OLD.OUT, MODEL/'Zhonghua_Yuhua_0_8_13.blend'
TEACH, TEACH_VERSION = MODEL/'Teaching_0_3_1.blend', '0.3.1'
HOUSE = ROOT/'models/greenhouse/Greenhouse_0_1_1.blend'
PREV = ROOT/'previews/Campus_0_8_13'
VERSION, GROUP = '0.8.13', '屋顶农场_温室'
OLD.TEACH = TEACH                                              # 换楼的步骤和 0.8.12 相同


def pending():
    with (ROOT/'previews/Campus_0_8_12/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def greenhouse(log):
    ref = bpy.data.objects['JX_屋面_菜地土面']                  # 教学楼平面坐标到世界坐标
    world = ref.matrix_world@Matrix.Translation(-Vector((-50, 50, R.Z)))
    M = world@Matrix.Translation(Vector(R.HOUSE))
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(HOUSE), link=False) as (a, b):
        b.collections = ['温室']
    top = b.collections[0]
    top.name = GROUP
    top.asset_clear()
    bpy.context.scene.collection.children.link(top)
    mine = [o for o in top.all_objects]
    for o in mine:
        assert o.parent is None, o.name
        if o.animation_data and o.animation_data.drivers:      # 门扇：门轨是斜的，世界坐标里 X、Y 都要动，改用上级对象带
            continue
        o.matrix_world = M@o.matrix_basis
        o['放置'] = R.NOTE
    root = bpy.data.objects.new('WS_温室_放置', None)
    top.objects.link(root)
    root.matrix_world = M
    root['依据'], root['可信度'], root['未核实'] = f'{R.NOTE}；{R.SAID}', '位置误差约 0.35 m', '地面标高按放在屋面铺装上推定'
    for o in mine:
        if o.animation_data and o.animation_data.drivers:
            o.parent = root
    near = next(c for c in top.children if c.name.startswith('温室_草莓架_近景'))
    near.hide_viewport = near.hide_render = True
    log['温室'] = dict(对象=len(mine), 并回材质=C.merge_materials(top.all_objects, have))


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    assert args or not path.exists(), f'不覆盖已有文件 {path}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    OLD.teaching(log)
    bpy.context.view_layer.update()
    greenhouse(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['教学楼版本'] = VERSION, TEACH_VERSION
    assert s['范围'].count('教学楼 0.3.0') == 1, s['范围']
    s['范围'] = s['范围'].replace('教学楼 0.3.0', '教学楼 0.3.1（屋顶菜地和温室）')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('SAVED', path, round(path.stat().st_size/1e6, 1), 'MB', flush=True)


if __name__ == '__main__':
    main()
