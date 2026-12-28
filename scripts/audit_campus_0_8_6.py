"""全校 0.8.6 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_3_0.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_6.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_6.py -- 任务
  keep   与 0.8.5 逐个对象比：食堂以外一个不变；食堂与单体 0.3.0 相同
  其余   沿用 audit_campus_0_8_5.py 的任务名。diff 与 0.8.5 比，不允许地面有任何变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f85 = ROOT/'scripts/audit_campus_0_8_5.py'
t = f85.read_text(encoding='utf-8')
if job != 'keep':
    subs = [("'Campus_0_8_5'", "'Campus_0_8_6'", 1), ("Zhonghua_Yuhua_0_8_4.blend", "Zhonghua_Yuhua_0_8_5.blend", 1), ('"lambda x, y: abs(x-49.5) < 1.8 and abs(y+31) < 1.8"', '"lambda x, y: False"', 1)]
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    exec(compile(t, 'audit_campus_0_8_6:'+job, 'exec'), {**globals(), '__file__': str(f85)})
    raise SystemExit(0)

import bpy
import json
import campus_0_8_6 as C
a, b = t.index('def snap('), t.index("mine = lambda")
import numpy as np
exec(t[a:b])                                                  # snap 和 need
mine = lambda o: o.name.startswith('SG_')
house = lambda: {o.name: (len(o.data.polygons), len(o.data.vertices), [round(c, 3) for r in o.matrix_world for c in r], tuple(m.name for m in o.data.materials)) for o in bpy.data.objects if o.type == 'MESH' and mine(o)}
lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:3]} {linked[:3]}')
new, sg = snap(lambda o: not mine(o)), house()
bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
old = snap(lambda o: not mine(o))
bad = [k for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
need(not bad, f'食堂以外 {len(old)} 个对象全部不变 {bad[:4]}')
bpy.ops.wm.open_mainfile(filepath=str(C.CANTEEN))
one = house()
odd = sorted(k for k in one.keys() | sg.keys() if one.get(k, ())[:2] != sg.get(k, ())[:2] or one[k][3] != sg[k][3])
need(not odd, f'食堂 {len(sg)} 个对象与单体 {C.CANTEEN_VERSION} 相同 {odd[:4]}')
C.PREV.mkdir(parents=True, exist_ok=True)
(C.PREV/'audit_keep.json').write_text(json.dumps(dict(fails=fails, 其他=len(old), 食堂=len(sg)), ensure_ascii=False), encoding='utf-8')
assert not fails, fails
print('OK keep')
