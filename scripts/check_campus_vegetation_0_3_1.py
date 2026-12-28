"""检查植被 0.3.1，只读：链接换成全校 0.8.5，植物和 0.3.0 一致，雕塑没有碰到植物，柱脚底下没有草。

    blender -b models/vegetation/Campus_Vegetation_0_3_1.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_1.py -- 报告.txt [底本.blend]

底图在 0.8.4 与 0.8.5 之间除雕塑外逐项相同（audit_campus_0_8_5.py 的 keep），所以前三批的落地、避让检查仍然有效，不重跑。
"""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_1 as N
import sculpture_plan_0_1_0 as G

A = sys.argv[sys.argv.index('--')+1:]
OUT, SRC = Path(A[0]).resolve(), Path(A[1]).resolve() if len(A) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_0.blend'
LAWN = 'ZB_前广场_01_草坪_草叶'
rep, bad = [], []
say = lambda *a: (rep.append(' '.join(map(str, a))), print('REP', rep[-1], flush=True))


def need(ok, t):
    say('通过' if ok else '失败', t)
    if not ok:
        bad.append(t)


def sig(o):
    d = o.data
    g = ()
    if o.type == 'MESH':
        c = np.empty(len(d.vertices)*3, 'f4')
        d.vertices.foreach_get('co', c)
        g = (len(d.vertices), len(d.polygons), hash(c.tobytes()), tuple(m.name for m in d.materials if m))
    return (o.type, tuple(round(x, 5) for r in o.matrix_basis for x in r), o.instance_collection.name if o.instance_collection else '', g)


sc = bpy.context.scene
libs = list(bpy.data.libraries)
names = [Path(l.filepath.replace('\\', '/')).name for l in libs]
need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs) and N.NEW in names and N.OLD not in names, f'{len(libs)} 个链接都是相对路径，都找得到；底图是 {N.NEW}')
base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_0_8_5'))
ds = [o for o in base.all_objects if o.name.startswith('DS_')]
need(len(ds) == 28 and len(set(o.name for o in ds)) == 28, f'底图里有雕塑 {len(ds)} 个对象')
inv = next(o for o in base.all_objects if o.name == '场地_西区_广场草坪').matrix_world.inverted()
mine = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
new = np.array([inv@bpy.data.objects[LAWN].matrix_world@v.co for v in bpy.data.objects[LAWN].data.vertices])
need(not N.under(new).any(), f'柱脚底下没有草叶，草坪剩 {len(new)} 块')
V, P = [], []
for o in ds:
    k, T = len(V), inv@o.matrix_world
    V += [T@v.co for v in o.data.vertices]
    P += [[k+i for i in p.vertices] for p in o.data.polygons]
tree = BVHTree.FromPolygons(V, P)
lo, hi = np.min(V, 0), np.max(V, 0)
near, touch, tuft, tip = [], [], 0, 0.
for i in bpy.context.evaluated_depsgraph_get().object_instances:
    if not i.is_instance or i.object.type != 'MESH' or not i.parent or not i.parent.original.name.startswith('ZB_'):
        continue
    T = inv@i.matrix_world
    b = np.array([T@Vector(c) for c in i.object.bound_box])
    if (b.min(0) > hi).any() or (b.max(0) < lo).any():
        continue
    who, d = i.parent.original.name, i.object.data
    h = BVHTree.FromPolygons([T@v.co for v in d.vertices], [tuple(p.vertices) for p in d.polygons]).overlap(tree)
    if who == LAWN:
        if h:
            tuft += 1
            tip = max(tip, max((T@d.vertices[j].co).z for a, _ in h for j in d.polygons[a].vertices)-4)
    else:
        near.append(who)
        h and touch.append(who)
need(not touch, f'雕塑没有碰到树和灌木，外框范围内的植物 {sorted(set(near))}')
need(tip < .25, f'贴着柱脚的草 {tuft} 块，碰到板的草尖最高 {tip:.2f} m')
bpy.ops.wm.open_mainfile(filepath=str(SRC))
old = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
diff = sorted(k for k in old.keys() | mine.keys() if old.get(k) != mine.get(k))
need(diff == [LAWN], f'本文件 {len(old)} 个对象里只有 {diff} 变了')
o = bpy.data.objects[LAWN]
b2 = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校'))
inv = next(q for q in b2.all_objects if q.name == '场地_西区_广场草坪').matrix_world.inverted()
was = np.array([inv@o.matrix_world@v.co for v in o.data.vertices])
key = lambda p: {tuple(q) for q in p.round(3).tolist()}
need(key(was[~N.under(was)]) == key(new) and len(was) > len(new), f'去掉的 {len(was)-len(new)} 块都在柱脚底下，其余位置不变')
say('结果：', '全部通过' if not bad else f'{len(bad)} 处问题')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
sys.exit(bool(bad))
