"""回读 models/books 的成品和 GLB,检查外部依赖、说明、网格、尺寸、悬空、穿插,以及能不能放进课桌。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_books.py
末尾加 -- log 把结果写进 previews/Books/check.txt。
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import books as K

bad, lines, saved = [], [], {}
mm = lambda v: round(v*1000, 1)
WANT = {'课本': (.210, .297), '厚教辅': (.210, .285), '练习册': (.210, .285), '词典': (.150, .210), '练习本': (.185, .260)}
DEEP = .0012                               # 允许的穿插深度


def check(ok, text):
    lines.append(('通过  ' if ok else '失败  ')+text)
    if not ok:
        bad.append(text)


def bounds(P):
    P = list(P)
    return [(min(p[i] for p in P), max(p[i] for p in P)) for i in range(3)]


def islands(bm):
    left, out = set(bm.faces), []
    while left:
        stack, hit = [left.pop()], []
        while stack:
            f = stack.pop()
            hit.append(f)
            for e in f.edges:
                for q in e.link_faces:
                    if q in left:
                        left.remove(q)
                        stack.append(q)
        out.append(hit)
    return out


def tree(fs, grow=0):
    at, V, F = {}, [], []
    for f in fs:
        r = []
        for v in f.verts:
            if v not in at:
                at[v] = len(V)
                V.append(v.co+v.normal*grow)
            r.append(at[v])
        F.append(r)
    return BVHTree.FromPolygons(V, F), V


def volume(fs):
    return sum(v[0].dot(v[i].cross(v[i+1])) for f in fs for v in [[q.co for q in f.verts]] for i in range(1, len(v)-1))/6


def inside(t, p):
    """射线奇偶判断,取两个方向都认为在里面才算。"""
    for d in (Vector((.137, .291, .947)), Vector((-.612, .377, -.695))):
        d.normalize()
        n, q = 0, p.copy()
        while (h := t.ray_cast(q, d))[0] is not None and n < 60:
            n, q = n+1, h[0]+d*1e-6
        if n % 2 == 0:
            return False
    return True


def solid(bm, film):
    """悬空零件数、最大穿插深度。透明袋本来就包着卷子,不算穿插。"""
    parts = islands(bm)
    fat, boxes = [], []
    for fs in parts:
        t, V = tree(fs, .0006)
        fat.append(t)
        boxes.append(bounds(V))
    near = lambda a, b: all(p[0] <= q[1] and q[0] <= p[1] for p, q in zip(boxes[a], boxes[b]))
    base = min(range(len(parts)), key=lambda i: boxes[i][2][0])
    fixed = {base} | {i for i in range(len(parts)) if boxes[i][2][0] < boxes[base][2][0]+.0002}
    new = set(fixed)
    while new:
        new = {j for j in range(len(parts)) if j not in fixed and any(near(i, j) and fat[i].overlap(fat[j]) for i in new)}
        fixed |= new
    deep, thin = 0, [tree(fs) for fs in parts]
    skip = {i for i, fs in enumerate(parts) if fs[0].material_index == film}
    for i, (t, _) in enumerate(thin):
        for j, (_, V) in enumerate(thin):
            if i == j or i in skip or not near(i, j):
                continue
            b = boxes[i]
            for p in V:
                if all(b[k][0] < p[k] < b[k][1] for k in range(3)):
                    d = t.find_nearest(p)[3]
                    if d > max(deep, .0003) and inside(t, p):
                        deep = d
    return len(parts)-len(fixed), deep, len(parts)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


for name, en, kinds, *_ in K.ITEMS:
    bpy.ops.wm.open_mainfile(filepath=str(K.ASSETS/f'{en}.blend'))
    for c in bpy.data.collections:
        K.S.layer(c.name).hide_viewport = False
    bpy.context.view_layer.update()
    check(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.users and i.source == 'FILE') and len(bpy.data.scenes) == 1
          and not bpy.data.lights and not bpy.data.cameras and len(bpy.data.objects) == 2*len(kinds), f'{name}:自包含,贴图内嵌,没有出图用的场景、灯、相机')
    for kind, _ in kinds:
        tag, face, size = name+('_'+kind if kind else ''), {}, {}
        for lod in (0, 1):
            c = bpy.data.collections[f'书本_{tag}_LOD{lod}']
            o, err = c.objects[0], []
            if c.asset_data is None or c.preview is None or not c.preview.image_size[0]:
                err.append('缺资产标记或预览图')
            if tuple(o.scale) != (1, 1, 1) or max(map(abs, o.rotation_euler)) or o.location.length or not all(k in o for k in ('依据', '可信度', '未核实', '说明')):
                err.append('变换不是单位值或缺说明')
            uv = o.data.uv_layers.active
            if uv is None or not all(0 <= x <= 1 for q in uv.data for x in q.uv) or not all(o.data.materials):
                err.append('UV 超界或缺材质')
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.normal_update()
            film = next((i for i, m in enumerate(o.data.materials) if '透明' in m.name), -1)
            n, deep, count = solid(bm, film)
            for ok, t in ((all(e.is_manifold for e in bm.edges), '有不封闭的边'), (all(f.calc_area() > 1e-10 for f in bm.faces), '有零面积面'),
                          (all(volume(p) > 0 for p in islands(bm)), '有零件朝向反了'), (n == 0, f'{n} 个零件悬空'), (deep < (DEEP if not lod else .004), f'穿插 {mm(deep)} mm')):
                if not ok:
                    err.append(t)
            bm.free()
            face[lod], b = tris(o), bounds(v.co for v in o.data.vertices)
            size[lod] = b
            saved[o.name] = [q[1]-q[0] for q in b], face[lod]
            if abs(b[2][0]) > 1e-6:
                err.append('底面不在 0')
            check(not err, f'{tag}_LOD{lod}:{" × ".join(str(mm(q[1]-q[0])) for q in b)} mm,{face[lod]} 面,{count} 个零件,最大穿插 {mm(deep)} mm'+(':'+';'.join(err) if err else ''))
        if name in WANT:
            got = [q[1]-q[0] for q in size[0][:2]]
            check(all(abs(x-y) < .001 for x, y in zip(got, WANT[name])), f'{tag} 开本 {mm(got[0])} × {mm(got[1])} mm')
        check(face[1] <= 400 and face[1] < face[0]/2, f'{tag} 远景 {face[1]} 面,近景 {face[0]} 面')

# 放进现有课桌:桌角的书堆落在桌面范围里,桌斗的一堆不碰桌斗。
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(K.ROOT/'models/blender/Classroom_Set.blend')) as (a, b):
    b.objects = ['SM_中华中学课桌_LOD0']
desk = b.objects[0]
V, F = [v.co.copy() for v in desk.data.vertices], [tuple(p.vertices) for p in desk.data.polygons]
D = BVHTree.FromPolygons(V, F)
have = K.fetch()
for i, (things, full) in enumerate(K.DESKS):
    trees = []
    for n, x, y, a in things:
        M = Matrix.Translation((x, y, K.DESK_Z)) @ Matrix.Rotation(math.radians(a), 4, 'Z')
        P = [M @ v.co for v in have[n].data.vertices]
        foot = bounds(p for p in P if p.z < K.DESK_Z+.003)
        ok = foot[0][0] > -.300 and foot[0][1] < .300 and foot[1][0] > -.200 and foot[1][1] < .200
        check(ok, f'示范桌 {i+1}:{n} 的底面在桌面范围里')
        trees.append((n, BVHTree.FromPolygons([p+Vector((0, 0, .0003)) for p in P], [tuple(f.vertices) for f in have[n].data.polygons])))
    if len(trees) > 1:
        check(not trees[0][1].overlap(trees[1][1]), f'示范桌 {i+1}:{trees[0][0]}和{trees[1][0]}不相碰')
o = have['书堆_桌斗']
P = [K.BIN @ v.co for v in o.data.vertices]
hit = BVHTree.FromPolygons(P, [tuple(f.vertices) for f in o.data.polygons]).overlap(D)
top = max(p.z for p in P)
drop = min(D.ray_cast(p+Vector((0, 0, .0001)), Vector((0, 0, -1)))[3] or 9 for p, v in zip(P, o.data.vertices) if v.co.z < .0005)
check(not hit and drop < .0012, f'桌斗一堆不碰桌斗,离斗底 {mm(drop)} mm,离桌板底 {mm(.705-top)} mm')

for lod in (0, 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(K.GLB/f'Books_LOD{lod}.glb'))
    bpy.context.view_layer.update()
    me = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    want = {k: v for k, v in saved.items() if k.endswith(f'LOD{lod}')}
    err = [k for k, (d, n) in want.items() if k not in me or tris(me[k]) != n or max(abs(x-y) for x, y in zip(me[k].dimensions, d)) > .0005]
    check(len(me) == len(want) and not err and len(bpy.data.images) == 1, f'GLB Books_LOD{lod} 回读:{len(me)} 个对象,{len(bpy.data.images)} 张贴图,尺寸、面数一致'+(':'+'、'.join(err) if err else ''))
lines.append(f'共 {len(lines)} 项,失败 {len(bad)} 项')
print('\n'.join(lines))
if 'log' in sys.argv:
    (K.OUT/'check.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
if bad:
    raise SystemExit(1)
