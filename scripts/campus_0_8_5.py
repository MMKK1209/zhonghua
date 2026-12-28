"""全校 0.8.5：从 0.8.4 增量，放入广场雕塑 0.1.0。用户 2026-12-28 批准。原有对象一个不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_5.py [-- 输出.blend]
"""
from pathlib import Path
import csv, json, sys, time

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_8_4 as OLD
import sculpture_0_1_0 as S

M, MODEL, ROOT = OLD.M, OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_4.blend', MODEL/'Zhonghua_Yuhua_0_8_5.blend'
PREV = ROOT/'previews/Campus_0_8_5'
VERSION, REVIEW = '0.8.5', '全校 0.8.5 复核'
AT = (49.5, -31.0, 4.0)                                       # 草坪中轴线上，地面 29.60
WHERE = '位置由 ref_00 和微信图片 90 号两张航拍反算（约 2022），误差约 1 m；y 取草坪中轴'


def sculpture(log):
    with bpy.data.libraries.load(str(S.OUT), link=False) as (src, dst):
        dst.collections = [S.COL]
    col = dst.collections[0]
    next(q for q in bpy.data.collections if OLD.COL in q.children).children.link(col)
    for o in col.objects:
        o.matrix_world = M@Matrix.Translation(AT)@o.matrix_basis
        o['全校版本'], o[REVIEW], o['位置依据'] = VERSION, '新建', WHERE
    log['雕塑'] = len(col.objects)


def pending():
    with (ROOT/'previews/Campus_0_8_4/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    n = max(int(r[0][1:]) for r in rows[1:])
    by['G16'][1:] = ['广场雕塑的位置和高度', '49.5', '-31', '原来记的 (56, -31) 是错的，叠到两张航拍上差 6 至 7 m；现在的位置误差约 1 m，高度由照片反算得 9.5 至 10.7 m，与西大门联合核算为 9.5 m', '放在 (49.5, -31)，总高 10 m；要改只改 sculpture_plan_0_1_0.py 里的 HEIGHT', '量一下总高、离草坪两头的距离']
    add = [['雕塑的条数和顶部内侧', '49.5', '-31', '四面照片都符合“四条相同的缎带旋转对称”，但没有正上方照片；各条之间怎么连接看不到', '四条，互相贴近，没有加连接件', '正上方航拍；站在柱脚旁仰拍'],
           ['雕塑的板厚和板槽', '49.5', '-31', '每条六片有照片；板厚、板距按照片估；雪景照里板槽后面不透光，里面是什么看不清', '板厚 2 cm，中心距约 7.7 cm，槽里做了内缩 0.18 m 的芯', '近照，旁边放尺子'],
           ['雕塑的材质和宽面上的竖线', '49.5', '-31', '分不清是涂装还是耐候钢；2025-05 近照里一条宽面中间有竖线，可能是接缝也可能是反光', '哑光红褐色，没有锈斑；竖线没有做', '宽面近照'],
           ['雕塑的柱脚、射灯和铭牌', '49.5', '-31', '草盖住了根部；约 2022 年水池里柱脚旁有几个深色小件，像射灯，2025 年以后看不到', '板直接入土 0.30 m，没有做底座、射灯和铭牌', '柱脚近照']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    sculpture(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['广场雕塑版本'] = VERSION, S.VERSION
    s['范围'] = s['范围']+f'；广场雕塑 {S.VERSION}'
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
