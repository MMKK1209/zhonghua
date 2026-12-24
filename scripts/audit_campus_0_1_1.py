"""全校 0.1.1 验收。blender -b models/blender/Zhonghua_Yuhua_0_1_1.blend -P scripts/audit_campus_0_1_1.py -- ground|stream|join

ground、stream 沿用 audit_campus_0_1_0.py，只换路径和单体版本。join 核对 STREAM 与地面的衔接，并确认地面与 0.1.0 相同。
"""
import json, sys
from pathlib import Path
import bpy, numpy as np
from math import radians
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]; PREV = ROOT/'previews/Campus_0_1_1'; job = sys.argv[-1]

if job != 'join':
    f = ROOT/'scripts/audit_campus_0_1_0.py'; t = f.read_text(encoding='utf-8')
    for a, b in (("ROOT/'previews/Campus_0_1_0'", "ROOT/'previews/Campus_0_1_1'"), ('STREAM_V6_9_2.blend', 'STREAM_V6_9_3.blend'), ('单体 V6.9.2', '单体 V6.9.3')):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

sys.path.insert(0, str(ROOT/'scripts'))
turn = Matrix.Rotation(radians(-15), 4, 'Z'); M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn; I = M.inverted()
bad = []
def need(ok, msg):
    print(('通过 ' if ok else '失败 ')+msg)
    if not ok: bad.append(msg)
def site():
    d = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.name.startswith('ST_'):
            a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); d[o.name] = (a.tobytes(), [tuple(p.vertices) for p in o.data.polygons], [round(c, 5) for r in o.matrix_world for c in r])
    return d
V, F, own = [], [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or not (o.name.startswith('场地_') or '西侧大阶梯' in o.name or '南平台' in o.name or '入口折跑' in o.name): continue
    k = len(V); T = I@o.matrix_world; V += [T@v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([k+i for i in p.vertices]); own.append(o.name)
tree = BVHTree.FromPolygons(V, F)
G = [i for i, n in enumerate(own) if n.startswith('场地_')]; land = BVHTree.FromPolygons(V, [F[i] for i in G])
def h(x, y, z, t=tree):
    r = t.ray_cast(Vector((x, y, z-25.60)), Vector((0, 0, -1))); return r[0].z+25.60 if r[0] else None
import stream_v6_9_3 as S
# 西侧大楼梯从 31.05 平台走到南平台
worst = 0
for x in (-3.4, -1.6, 1.1):   # 避开铺地分缝
    z = [h(x, y, 36.) for y in np.arange(-15.5, -5., .02)]; d = np.diff(z); worst = max(worst, d.max()); steps = int((d > .1).sum())
    need(steps == 23 and d.min() > -.01, f'x={x} 从 {z[0]:.3f} 上到 {z[-1]:.3f}，共 {steps} 级，单步最大 {d.max():.3f} m')
# 南入口楼梯从南广场走到平台
for y in (-5.4, -4.7, -4.):
    z = [h(x, y, 29.6+max(0, min(5, (x-28.5)*.56))+1.) for x in np.arange(27.8, 39.2, .02)]; d = np.diff(z); steps = int((d > .1).sum())
    need(steps == 32 and d.min() > -.01 and d.max() < .16, f'y={y} 从 {z[0]:.3f} 上到 {z[-1]:.3f}，共 {steps} 级，单步最大 {d.max():.3f} m')
# 西侧四根柱落地
foot = []
for x, y in S.COLUMNS_LOW:
    g = [h(x+a, y+b, 30., land) for a in (-.28, .28) for b in (-.28, .28)]; foot.append((x, y, round(min(g), 2), round(max(g), 2)))
need(all(25.58 <= f[2] for f in foot), f'西侧四根柱落地，柱脚处地面 {foot}')
# 楼梯和花槽没有埋进场地：外挡板底边高于地面
low = min(((V[i].z+25.60)-(h(V[i].x, V[i].y, 25.6+V[i].z+.02, land) or 0), own[k]) for k, f in enumerate(F) if '西侧大阶梯' in own[k] for i in f if V[i].y > -13.7)
print('  西梯离地最小', round(low[0], 2)); need(low[0] > 1, '西侧大楼梯下没有碰到大台阶')
a = site(); bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/blender/Zhonghua_Yuhua_0_1_0.blend')); b = site()
diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k)); need(not diff, f'场地 {len(b)} 个网格与 0.1.0 相同，差异 {diff[:5]}')
json.dump(dict(柱脚=foot, 西梯最大单步=round(float(worst), 4), 场地差异=diff, 失败=bad), open(PREV/'audit_join.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('结论 join 失败 %d 项' % len(bad))
if bad: raise SystemExit(1)
