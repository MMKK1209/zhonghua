"""教学楼单体 0.2.9：从 0.2.8 增量，教室交互屏和讲桌内嵌屏改成熄屏。只换两个共用网格上的一个材质，对象一个不增不减。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_9.py [-- 输出.blend]

用户 2026-12-30 决定。同目录的差异记录写到 previews/Teaching_0_2_9/changes.json。
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent.parent
BASE, OUT = ROOT/'models/blender/Teaching_0_2_8.blend', ROOT/'models/blender/Teaching_0_2_9.blend'
PREV = ROOT/'previews/Teaching_0_2_9'
ON, OFF = 'ST_专项_教室_屏显_可换图', 'JX_玻璃_熄屏黑'
MESHES = ('ME_白板_希沃交互屏_LOD0', 'ME_讲台_斜玻璃与内嵌屏_LOD0')


def state():
    return {o.name: (o.data.name if o.data else None, [round(v, 6) for r in o.matrix_world for v in r],
                     [s.material.name for s in o.material_slots if s.material]) for o in bpy.data.objects}


if __name__ == '__main__':
    out = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else OUT
    assert not out.exists(), f'不覆盖已有文件 {out}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = state()
    off = bpy.data.materials[OFF]
    for name in MESHES:
        mats = bpy.data.meshes[name].materials
        at = [i for i, m in enumerate(mats) if m.name == ON]
        assert len(at) == 1, (name, [m.name for m in mats])
        mats[at[0]] = off
    after = state()
    assert before.keys() == after.keys() and all(before[k][:2] == after[k][:2] for k in before)
    changed = sorted(k for k in before if before[k] != after[k])
    assert all(after[k][0] in MESHES for k in changed)
    by = {n: sum(after[k][0] == n for k in changed) for n in MESHES}
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    PREV.mkdir(parents=True, exist_ok=True)
    (PREV/'changes.json').write_text(json.dumps(dict(base=BASE.name, added=0, removed=0, moved=0, material_changed=by), ensure_ascii=False, indent=1), encoding='utf-8')
    print('DONE', len(before), len(changed), by)
