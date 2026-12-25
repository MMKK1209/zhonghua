"""全校 0.2.4 与行政楼 0.2.1 验收。各任务互不依赖，可两个进程并行。

blender -b models/blender/Zhonghua_Yuhua_0_2_4.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_2_4.py -- 任务
  ground stream admin walk faces diff indoor   沿用 audit_campus_0_2_3.py，断言不变；diff 与 0.2.3 比较
  keep    行政楼只有计划内的对象变化；场地对象与 0.2.3 逐项相同；成品贴图齐全
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
g = ROOT/'scripts/audit_campus_0_2_3.py'
s = g.read_text(encoding='utf-8')
for a, b, n in (("('Campus_0_2_0', 'Campus_0_2_3', 2)", "('Campus_0_2_0', 'Campus_0_2_4', 2)", 1), ("'Admin_0_2_0.blend'", "'Admin_0_2_1.blend'", 1), ("\"'Zhonghua_Yuhua_0_2_2.blend'\"", "\"'Zhonghua_Yuhua_0_2_3.blend'\"", 1)):
    assert s.count(a) == n, (a, s.count(a))
    s = s.replace(a, b)
if job != 'keep':
    exec(compile(s, str(g), 'exec'))
    raise SystemExit(0)

exec(compile(s.split("if job == 'keep':")[0], str(g), 'exec'))
import admin_0_2_1 as A

lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
need(not lost and not bpy.data.libraries, f'贴图都已内嵌，没有外部链接 {lost[:4]}')
sig = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
admin, site = (lambda n: n.startswith('XZ_')), (lambda n: not n.startswith(('XZ_', 'ST_')))
new, here = sig(admin), sig(site)
review = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Zhonghua_Yuhua_0_2_3.blend'))
old, there = sig(admin), sig(site)
changed = sorted(k for k in old if k in new and old[k] != new[k])
need(changed == sorted(A.REPLACED), f'行政楼变化的 {len(changed)} 个对象都在计划内 {changed}')
need(sorted(new.keys()-old.keys()) == sorted(A.ADDED) and sorted(old.keys()-new.keys()) == sorted(A.REMOVED), f'新增 {sorted(new.keys()-old.keys())}，移除 {sorted(old.keys()-new.keys())}')
need(review == set(A.REPLACED+A.ADDED), '变化的对象都写了复核属性')
d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
need(not d, f'STREAM 和行政楼以外的 {len(there)} 个对象与 0.2.3 逐项相同 {d[:4]}')
save('keep', 变化=changed, 新增=A.ADDED, 移除=A.REMOVED, 未变=len(old)-len(changed)-len(A.REMOVED), 场地对象=len(there))
