"""全校 0.8.13 验收。各任务互不依赖，可两个进程并行。温室和屋面另用 check_roof_farm.py。

blender -b models/blender/Zhonghua_Yuhua_0_8_13.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_13.py -- 任务
  keep   与 0.8.12 逐个对象比：教学楼和温室以外一个不变；教学楼与单体 0.3.1 相同
  其余   沿用 audit_campus_0_8_5.py 的任务名。diff 与 0.8.12 比，不允许地面有任何变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
import road_plan_0_8_11 as W
W.apply()                                                     # 道路的旧检查按 0.8.11 的平面查
f85 = ROOT/'scripts/audit_campus_0_8_5.py'
t = f85.read_text(encoding='utf-8')
if job != 'keep':
    import campus_0_3_5
    campus_0_3_5.TEACH = ROOT/'models/blender/Teaching_0_3_1.blend'                # teaching 任务与新单体比
    read = Path.read_text

    def patched(self, *a, **k):                               # 行政楼从 0.8.11 起是 0.2.2
        s = read(self, *a, **k)
        if self.name == 'audit_campus_0_3_0.py':
            assert s.count("'Admin_0_2_1.blend'") == 1
            s = s.replace("'Admin_0_2_1.blend'", "'Admin_0_2_2.blend'")
        return s
    Path.read_text = patched
    subs = [("'Campus_0_8_5'", "'Campus_0_8_13'", 1), ("Zhonghua_Yuhua_0_8_4.blend", "Zhonghua_Yuhua_0_8_12.blend", 1), ('"lambda x, y: abs(x-49.5) < 1.8 and abs(y+31) < 1.8"', '"lambda x, y: False"', 1)]
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    if job == 'diff':                                         # 只比地面，屋顶上的温室另由 check_roof_farm.py 检查
        import bpy
        bpy.data.batch_remove([o for o in bpy.data.objects if o.name.startswith('WS_')])
    exec(compile(t, 'audit_campus_0_8_13:'+job, 'exec'), {**globals(), '__file__': str(f85)})
    raise SystemExit(0)

import bpy
import json
import campus_0_8_13 as C
a, b = t.index('def snap('), t.index("mine = lambda")
import numpy as np
exec(t[a:b])                                                  # snap 和 need
mine = lambda o: o.name.startswith('JX_')
house = lambda: {o.name: (len(o.data.polygons), len(o.data.vertices), [round(c, 3) for r in o.matrix_world for c in r], tuple(m.name for m in o.data.materials)) for o in bpy.data.objects if o.type == 'MESH' and mine(o)}
lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:3]} {linked[:3]}')
new, sg = snap(lambda o: not mine(o) and not o.name.startswith(('WS_', 'NZ_'))), house()
bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
old = snap(lambda o: not mine(o))
bad = [k for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
need(not bad, f'教学楼和温室以外 {len(old)} 个对象全部不变 {bad[:4]}')
bpy.ops.wm.open_mainfile(filepath=str(C.TEACH))
one = house()
odd = sorted(k for k in one.keys() | sg.keys() if one.get(k, ())[:2] != sg.get(k, ())[:2] or one[k][3] != sg[k][3])
need(not odd, f'教学楼 {len(sg)} 个对象与单体 {C.TEACH_VERSION} 相同 {odd[:4]}')
C.PREV.mkdir(parents=True, exist_ok=True)
(C.PREV/'audit_keep.json').write_text(json.dumps(dict(fails=fails, 其他=len(old), 教学楼=len(sg)), ensure_ascii=False), encoding='utf-8')
assert not fails, fails
print('OK keep')
