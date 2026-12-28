"""全校 0.8.5 验收。各任务互不依赖，可两个进程并行。雕塑另用 audit_sculpture_0_1_0.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_5.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_5.py -- 任务 [任务...]
  keep   与 0.8.4 逐个对象比：原有的一个不变，只新增 28 个 DS_ 对象；与单体相同
  其余   沿用 audit_campus_0_8_4.py 的任务名。diff 与 0.8.4 比，只允许雕塑脚下变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]

if job != 'keep':
    f84 = ROOT/'scripts/audit_campus_0_8_4.py'
    t = f84.read_text(encoding='utf-8')
    subs = [("'Campus_0_8_4'", "'Campus_0_8_5'", 2), ("\"Zhonghua_Yuhua_0_8_3.blend\"", "\"Zhonghua_Yuhua_0_8_4.blend\"", 1), ("'CC_道路_', 'CC_食堂北走道_')", "'CC_道路_', 'CC_食堂北走道_', 'DS_')", 1),
            ("lambda x, y: 20.5 < x < 64.1 and -62.25 < y < -53.3", "lambda x, y: abs(x-49.5) < 1.8 and abs(y+31) < 1.8", 1)]
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    if job == 'ground':                                       # 这项只查地面，旧脚本不认得 DS_ 前缀。在内存里拿掉雕塑，不存盘；雕塑和草坪的关系由 audit_sculpture_0_1_0.py 的 site 查
        import bpy
        for o in [o for o in bpy.data.objects if o.name.startswith('DS_')]:
            bpy.data.objects.remove(o)
    exec(compile(t, 'audit_campus_0_8_5:'+job, 'exec'), {**globals(), '__file__': str(f84)})
    raise SystemExit(0)

import bpy, json
import numpy as np
import campus_0_8_5 as C


def snap(want):
    """几何、材质、贴图坐标、位置逐项取指纹。"""
    import hashlib
    out, seen = {}, {}
    for o in bpy.data.objects:
        if not want(o):
            continue
        k = ()
        if o.type == 'MESH':
            me = o.data
            if me.name not in seen:
                h = hashlib.sha1()
                for q, a, n, t in ((me.vertices, 'co', 3, 'f4'), (me.loops, 'vertex_index', 1, 'i4'), (me.polygons, 'loop_start', 1, 'i4'), (me.polygons, 'material_index', 1, 'i4')):
                    v = np.empty(len(q)*n, t)
                    q.foreach_get(a, v)
                    h.update(v.tobytes())
                for u in me.uv_layers:
                    v = np.empty(len(u.data)*2, 'f4')
                    u.data.foreach_get('uv', v)
                    h.update(v.tobytes())
                seen[me.name] = h.hexdigest()
            k = (seen[me.name], tuple(s.material.name if s.material else '' for s in o.material_slots))
        out[o.name] = (o.type, k, tuple(round(c, 5) for r in o.matrix_world for c in r), o.hide_render, tuple(sorted(c.name for c in o.users_collection)))
    return out


fails = []


def need(ok, text):
    print('通过' if ok else '失败', text, flush=True)
    if not ok:
        fails.append(text)


mine = lambda o: o.name.startswith('DS_')
lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:3]} {linked[:3]}')
need(all(all(o.get(k) for k in ('依据', '可信度', '未核实', '位置依据', C.REVIEW)) for o in bpy.data.objects if mine(o)), '新增对象的依据属性齐全')
new, own = snap(lambda o: not mine(o)), {k: v[1] for k, v in snap(mine).items()}
mats = {m.name for m in bpy.data.materials}
bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
old = snap(lambda o: True)
bad = [k for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
need(not bad, f'原有 {len(old)} 个对象全部不变 {bad[:4]}')
need(mats-{m.name for m in bpy.data.materials} == {C.S.MAT}, f'只多一种材质 {C.S.MAT}')
bpy.ops.wm.open_mainfile(filepath=str(C.S.OUT))
need({k: v[1] for k, v in snap(mine).items()} == own and len(own) == 28, f'雕塑 {len(own)} 个对象与单体 0.1.0 相同')
(C.PREV/'audit_keep.json').write_text(json.dumps(dict(fails=fails, 原有=len(old), 新增=len(own)), ensure_ascii=False), encoding='utf-8')
assert not fails, fails
print('OK keep')
