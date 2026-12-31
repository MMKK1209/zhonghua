"""回读 models/bags 的成品和 GLB,检查外部依赖、说明、网格、尺寸、悬空,以及挂在课桌椅上有没有挂住、有没有穿进去。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_bags.py
末尾加 -- log 把结果写进 previews/Bags/check.txt。
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bags as G

bad, lines, saved = [], [], {}
mm = lambda v: round(v*1000, 1)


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


def volume(fs):
    return sum(v[0].dot(v[i].cross(v[i+1])) for f in fs for v in [[q.co for q in f.verts]] for i in range(1, len(v)-1))/6


def loose(parts):
    """没有连到最大一块的零件数。沿法线外扩 0.6 mm 后相交才算相连。"""
    trees = []
    for fs in parts:
        at, V, F = {}, [], []
        for f in fs:
            r = []
            for v in f.verts:
                if v not in at:
                    at[v] = len(V)
                    V.append(v.co+v.normal*.0006)
                r.append(at[v])
            F.append(r)
        trees.append(BVHTree.FromPolygons(V, F))
    fixed = {max(range(len(parts)), key=lambda i: len(parts[i]))}
    new = set(fixed)
    while new:
        new = {j for j in range(len(parts)) if j not in fixed and any(trees[i].overlap(trees[j]) for i in new)}
        fixed |= new
    return len(parts)-len(fixed)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def tree(o, M=Matrix()):
    V = [M @ v.co for v in o.data.vertices]
    return BVHTree.FromPolygons(V, [tuple(p.vertices) for p in o.data.polygons]), V


def straight(o):
    """搭在挂钩上的带子,从钩子到包之间直段的长度和最大偏差。带子每圈 9 个点,逐圈取中心。"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    out = []
    for fs in islands(bm):
        ids = sorted({v.index for f in fs for v in f.verts})
        P = [sum((o.data.vertices[i].co for i in ids[k:k+9]), Vector())/9 for k in range(0, len(ids), 9)]
        if len(ids) % 9 or not any(abs(p.x) < .02 and abs(p.y) < .004 and abs(p.z) < .012 for p in P):
            continue
        for s in (-1, 1):
            Q = sorted((p for p in P if p.x*s > .034), key=lambda p: -p.z)
            m = 2
            while m < len(Q) and (Q[m]-Q[m-1]).angle(Q[1]-Q[0]) < math.radians(8):
                m += 1
            a, d = Q[0], (Q[m-1]-Q[0]).normalized()
            out.append(((Q[m-1]-a).length, max((p-a-d*(p-a).dot(d)).length for p in Q[:m])))
    bm.free()
    return out


for name, en, colors, poses, *_ in G.ITEMS:
    bpy.ops.wm.open_mainfile(filepath=str(G.ASSETS/f'{en}.blend'))
    for c in bpy.data.collections:
        G.S.layer(c.name).hide_viewport = False
    bpy.context.view_layer.update()
    check(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.users and i.source == 'FILE') and len(bpy.data.scenes) == 1
          and not bpy.data.lights and not bpy.data.cameras and len(bpy.data.objects) == 2*len(colors)*len(poses), f'{name}:自包含,贴图内嵌,没有出图用的场景、灯、相机')
    for pose, _ in poses:
        face, size = {}, {}
        for lod in (0, 1):
            err, group = [], [bpy.data.collections[f'书包_{name}_{pose}_{c}_LOD{lod}'].objects[0] for c in colors]
            o = group[0]
            if len({q.data.name for q in group}) != 1 or len({q.material_slots[0].material.name for q in group}) != len(colors):
                err.append('颜色款没有共用网格或材质没分开')
            for q in group:
                c = q.users_collection[0]
                if c.asset_data is None or c.preview is None or not c.preview.image_size[0] or not all(k in q for k in ('依据', '可信度', '未核实', '说明')):
                    err.append(q.name+' 缺资产标记、预览图或说明')
                if q.matrix_world != Matrix() or not all(s.material for s in q.material_slots) or q.data.uv_layers.active is None:
                    err.append(q.name+' 变换不是单位值,或缺材质、UV')
                saved[q.name] = tuple(q.dimensions), tris(q)
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.normal_update()
            parts = islands(bm)
            n = loose(parts)
            zero = sum(f.calc_area() < 1e-10 for f in bm.faces)
            for ok, t in ((all(e.is_manifold for e in bm.edges), '有不封闭的边'), (zero == 0, f'{zero} 个零面积面'), (all(volume(p) > 0 for p in parts), '有零件朝向反了'), (n == 0, f'{n} 个零件悬空')):
                if not ok:
                    err.append(t)
            bm.free()
            face[lod], size[lod] = tris(o), bounds(v.co for v in o.data.vertices)
            b = size[lod]
            if pose in ('立', '塌'):
                area = sum(p.area for p in o.data.polygons if p.center.z < .0005)
                if abs(b[2][0]) > 1e-6 or (lod == 0 and area < .004):
                    err.append(f'底面没有贴地,接触 {area*1e4:.0f} cm²')
            check(not err, f'{name}_{pose}_LOD{lod}:{" × ".join(str(mm(q[1]-q[0])) for q in b)} mm,{face[lod]} 面,{len(parts)} 个零件'+(':'+';'.join(err) if err else ''))
        if pose.startswith('挂侧钩'):
            q = straight(bpy.data.collections[f'书包_{name}_{pose}_{colors[0]}_LOD0'].objects[0])
            check(len(q) in (2, 4) and min(a for a, _ in q) > .025 and max(c for _, c in q) < .001, f'{name}_{pose} 的带子绷直:{len(q)} 段,最短 {mm(min(a for a, _ in q))} mm,最大偏差 {mm(max(c for _, c in q))} mm')
        gap = max(abs(x-y) for p, q in zip(size[0], size[1]) for x, y in zip(p, q))
        check(face[1] <= 800 and 3000 < face[0] < 20000 and gap < .035, f'{name}_{pose} 远景 {face[1]} 面,近景 {face[0]} 面,外形差 {mm(gap)} mm')

bpy.ops.wm.read_factory_settings(use_empty=True)
desk, chair = G.furniture()
for lod in (0, 1):
    for k, o in G.fetch(lod).items():
        name, pose, color = k.split('_')
        if color != next(i[2][0] for i in G.ITEMS if i[0] == name) or not pose.startswith('挂'):
            continue
        side = pose[3:] if pose.startswith('挂侧钩') else ''
        for F, M in ((desk, G.HOOK if side == '右' else G.HOOK_L) if side else (chair, Matrix()),):
            T, V = tree(o, M)
            D, W = tree(F)
            hit = len(T.overlap(D))
            near = min(T.find_nearest(p)[3] for p in W if p.z > (.60 if side else .78))
            low, out = min(p.z for p in V), max(abs(p.x) for p in V)-.300
            post = 0                       # 再往课桌推 1 mm,应当碰到立柱(钩子以下)
            if side:
                Q, U = tree(o, Matrix.Translation((-.001 if side == '右' else .001, 0, 0)) @ M)
                f = o.data.polygons
                post = sum(U[f[i].vertices[0]].z < .56 for i, _ in Q.overlap(D))
            text = f'{name}_{pose}_LOD{lod}:相交 {hit} 处,离{"钩子" if side else "椅背上沿"}最近 {mm(near)} mm,包底离地 {mm(low)} mm'+(f',{"贴住" if post else "没贴住"}立柱,伸出桌面外 {mm(out)} mm' if side else f',伸到椅背后 {mm(-.2125-min(p.y for p in V))} mm')
            check(low > .03 and ((hit == 0 and near < .0015 and (post or not side)) if lod == 0 else near < .012), text)

for lod in (0, 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(G.GLB/f'Bags_LOD{lod}.glb'))
    bpy.context.view_layer.update()
    me = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    want = {k: v for k, v in saved.items() if k.endswith(f'LOD{lod}')}
    err = [k for k, (d, n) in want.items() if k not in me or tris(me[k]) != n or max(abs(x-y) for x, y in zip(me[k].dimensions, d)) > .0005]
    color = {o.material_slots[0].material.name.split('.')[0] for o in me.values()}
    check(len(me) == len(want) and not err and len(color) == len({c for i in G.ITEMS for c in i[2]}), f'GLB Bags_LOD{lod} 回读:{len(me)} 个对象,{len(color)} 种主布颜色,{len(bpy.data.images)} 张贴图,尺寸、面数一致'+(':'+'、'.join(err) if err else ''))
lines.append(f'共 {len(lines)} 项,失败 {len(bad)} 项')
print('\n'.join(lines))
if 'log' in sys.argv:
    (G.OUT/'check.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
if bad:
    raise SystemExit(1)
