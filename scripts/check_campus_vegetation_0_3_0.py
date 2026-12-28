"""检查植被 0.3.0 的屋面，只读；并核对前两批的对象和 0.2.0 一致。前两批本身用 0.1.0、0.2.0 的检查脚本查过。

    blender -b models/vegetation/Campus_Vegetation_0_3_0.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_0.py -- 报告.txt [底本.blend]
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
A = sys.argv[sys.argv.index('--')+1:]
OUT, SRC = Path(A[0]).resolve(), Path(A[1]).resolve() if len(A) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_2_0.blend'
rep, bad = [], []
say = lambda *a: (rep.append(' '.join(map(str, a))), print('REP', rep[-1], flush=True))
arr = lambda s, a, k: (lambda v: (s.foreach_get(a, v), v.reshape(-1, k))[1])(np.empty(len(s)*k, np.float32))
sc = bpy.context.scene
base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校_0_8_4'))
site = {o.name: o for o in base.all_objects}
INV = site['场地_西区_劳劳亭花园'].matrix_world.inverted()
libs = list(bpy.data.libraries)
if any(not l.filepath.startswith('//') or not Path(bpy.path.abspath(l.filepath)).exists() for l in libs):
    bad.append('链接有问题')
say('文件', Path(bpy.data.filepath).name, round(Path(bpy.data.filepath).stat().st_size/1e6, 1), 'MB；链接', len(libs), '个')
veg = {o.name: o for o in sc.objects if o.name.startswith('ZB_') and o.library is None}
roof = {n: veg.pop(n) for n in list(veg) if n.startswith('ZB_屋面_')}
with bpy.data.libraries.load(str(SRC), link=True) as (a, b):
    b.objects = [n for n in a.objects if n.startswith('ZB_')]
seen = 0
for o in b.objects:
    p = veg.pop(o.name, None)
    if p is None:
        if o.users_scene or o.type == 'EMPTY':
            bad.append(f'{o.name} 没有了')
        continue
    seen += 1
    if max(abs(x-y) for r, q in zip(o.matrix_basis, p.matrix_basis) for x, y in zip(r, q)) > 1e-5 or (o.type == 'MESH' and (len(o.data.vertices), len(o.data.polygons)) != (len(p.data.vertices), len(p.data.polygons))) or (o.instance_collection.name if o.instance_collection else '') != (p.instance_collection.name if p.instance_collection else ''):
        bad.append(f'{o.name} 变了')
if veg:
    bad.append(f'多出来的对象 {list(veg)[:5]}')
say('前两批', seen, '个对象和', SRC.name, '一致' if not bad else '有不同')

quads, total = [], 0.
for n in ('JX_屋面_草皮与走道', 'XZ_屋面_绿化分区'):
    o = site[n]
    T = INV@o.matrix_world
    for p in o.data.polygons:
        if '草皮' in o.data.materials[p.material_index].name:
            v = np.array([tuple(T@o.data.vertices[i].co) for i in p.vertices])
            if np.cross(v[1]-v[0], v[2]-v[0])[2] > 1e-4:
                quads.append((*v.min(0), *v.max(0)))
                total += p.area
quads = np.array(quads)
gear = []
for n, o in site.items():
    if o.type == 'MESH' and o.data.polygons and not o.hide_render:
        c = np.array([INV@o.matrix_world@Vector(q) for q in o.bound_box])
        if c[:, 2].max() > 17.22 and c[:, 2].min() < 23 and c[:, 0].min() < -13 and c[:, 1].max() > -45 and c[:, 1].min() < 101:
            T = INV@o.matrix_world
            gear.append((c.min(0), c.max(0), BVHTree.FromPolygons([T@v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])))


def wrong(p, half=0.):
    """这一点哪里不对：不在草皮上、离地不对、插在设备里。"""
    q = (quads[:, 0] <= p[0]-half+.02) & (quads[:, 3] >= p[0]+half-.02) & (quads[:, 1] <= p[1]-half+.02) & (quads[:, 4] >= p[1]+half-.02)
    if not q.any():
        return '不在草皮上'
    z = quads[q][0, 2]
    if not 0 <= p[2]-z <= .012:
        return '离地不对'
    for a, b, t in gear:
        if a[0] < p[0] < b[0] and a[1] < p[1] < b[1] and b[2] > z+.02 and t.ray_cast(Vector((p[0], p[1], z+2)), Vector((0, 0, -1)), 1.98)[0]:
            return '插在设备里'


area, tri = 0., 0
for n, o in roof.items():
    v = arr(o.data.vertices, 'co', 3)
    if '推定' in o.get('等级', '') and '教学楼' in n:
        bad.append(n+' 等级不对')
    if o.modifiers:
        kids = sorted(o.modifiers[0].properties.inputs.Socket_1.value.objects, key=lambda q: q.name)
        idx = np.empty(len(v), np.int32)
        o.data.attributes['idx'].data.foreach_get('value', idx)
        tri += int(np.array([sum(len(p.vertices)-2 for p in k.data.polygons) for k in kids])[idx].sum())
        far = max(np.abs(arr(k.data.vertices, 'co', 3)[:, :2]).max() for k in kids)
        say(n, len(v), '块；草叶最多伸出小块中心', round(float(far), 2), 'm')
        if far > .25:
            bad.append(n+' 草叶伸得太远')
        e = [w for w in (wrong(p) for p in v) if w]
    else:
        area += sum(p.area for p in o.data.polygons)
        tri += 2*len(o.data.polygons)
        c = np.array([tuple(p.center) for p in o.data.polygons])
        e = [w for w in (wrong(p, .1) for p in c[np.random.default_rng(1).permutation(len(c))[:6000]]) if w]
    if e:
        bad.append(f'{n} {len(e)} 处：{sorted(set(e))}')
say('铺了', round(area, 1), 'm²，草皮共', round(total, 1), 'm²，差的是设备占位')
if not total*.97 < area <= total+.5:
    bad.append('面积对不上')
z = 21.2
z = float(quads[0, 2])
x, y = quads[0, 0]+3, quads[0, 1]+3
t = {'放在走道上': wrong((-65.1, 12., z+.004)), '悬空 5 cm': wrong((x, y, z+.05)), '陷下去': wrong((x, y, z-.05)), '出了屋面': wrong((-95., 12., z+.004))}
ok = wrong((x, y, z+.004)) is None
say('自检', len(t), '个错误样例，查出', sum(map(bool, t.values())), '；正确样例没有误报' if ok else '；正确样例误报')
if not all(t.values()) or not ok:
    bad.append(f'自检没过 {t}')
say('屋面约', round(tri/1e6, 1), '百万三角面')
say('结果：', '全部通过' if not bad else f'{len(bad)} 处问题')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep+bad)+'\n', encoding='utf-8')
for b in bad[:20]:
    print('BAD', b)
sys.exit(bool(bad))
