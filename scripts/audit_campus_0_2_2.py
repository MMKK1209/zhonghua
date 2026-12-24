"""全校 0.2.2 与行政楼 0.1.2 验收。各任务互不依赖，可两个进程并行。

blender -b models/blender/Zhonghua_Yuhua_0_2_2.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_2_2.py -- 任务
  ground stream admin walk faces diff   沿用 audit_campus_0_2_0.py，断言不变；diff 改为与 0.2.1 比较，地面不允许有任何变化
  keep    行政楼只有计划内的对象变化；STREAM 以外的场地对象与 0.2.1 逐项相同；成品贴图齐全
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f = ROOT/'scripts/audit_campus_0_2_0.py'
t = f.read_text(encoding='utf-8')
subs = [('Campus_0_2_0', 'Campus_0_2_2', 2), ('Admin_0_1_0.blend', 'Admin_0_1_2.blend', 1), ("'Zhonghua_Yuhua_0_1_1.blend'", "'Zhonghua_Yuhua_0_2_1.blend'", 1),
        ('zone = lambda x, y: -42 <= x', 'zone = lambda x, y: False and -42 <= x', 1), ('or -75.2 <= x <= -29.5 and', 'or False and -75.2 <= x <= -29.5 and', 1), ('and worst < .05', 'and not out', 1),
        ('（坡地重新剖分，允许 0.05 m）', '（应为 0）', 1)]
for a, b, n in subs:
    assert t.count(a) == n, (a, t.count(a))
    t = t.replace(a, b)
if job != 'keep':
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

exec(compile(t.split("if job in ('ground', 'stream'):")[0], str(f), 'exec'))
import admin_0_1_2 as A

lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
need(not lost and not bpy.data.libraries, f'贴图都已内嵌，没有外部链接 {lost[:4]}')
sig = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
admin, site = (lambda n: n.startswith('XZ_')), (lambda n: not n.startswith(('XZ_', 'ST_')))
new, here = sig(admin), sig(site)
review = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Zhonghua_Yuhua_0_2_1.blend'))
old, there = sig(admin), sig(site)
changed = sorted(k for k in old if k in new and old[k] != new[k])
need(changed == sorted(A.REPLACED), f'行政楼变化的 {len(changed)} 个对象都在计划内')
need(sorted(new.keys()-old.keys()) == sorted(A.ADDED) and sorted(old.keys()-new.keys()) == sorted(A.REMOVED), f'新增 {sorted(new.keys()-old.keys())}，移除 {sorted(old.keys()-new.keys())}')
need(review == set(A.REPLACED+A.ADDED), '变化的对象都写了复核属性')
d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
need(not d, f'STREAM 和行政楼以外的 {len(there)} 个对象与 0.2.1 逐项相同 {d[:4]}')
save('keep', 变化=changed, 新增=A.ADDED, 移除=A.REMOVED, 未变=len(old)-len(changed)-len(A.REMOVED), 场地对象=len(there))
