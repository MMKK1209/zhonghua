"""回读 models/drinking_water 的成品和 GLB,检查尺寸、网格、悬空、贴图和穿插。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_drinking_water.py
末尾加 -- log 把结果写进 previews/Drinking_Water/check.txt。
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drinking_water as S

bad, lines = [], []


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
    t = 0
    for f in fs:
        v = [q.co for q in f.verts]
        t += sum(v[0].dot(v[i].cross(v[i+1])) for i in range(1, len(v)-1))/6
    return t


def loose(bm, grounded):
    """没有连到墙、地的零件数。零件沿法线外扩 0.9 mm 后相交才算相连。"""
    parts, boxes = [], []
    for fs in islands(bm):
        at, V, F = {}, [], []
        for f in fs:
            r = []
            for v in f.verts:
                if v not in at:
                    at[v] = len(V)
                    V.append(v.co+v.normal*.0009)
                r.append(at[v])
            F.append(r)
        parts.append(BVHTree.FromPolygons(V, F))
        boxes.append(bounds(V))
    fixed = {i for i, b in enumerate(boxes) if b[2][0] < .0015 or (not grounded and b[1][1] > -.0015)}
    near = lambda a, b: all(p[0] <= q[1] and q[0] <= p[1] for p, q in zip(boxes[a], boxes[b]))
    new = set(fixed)
    while new:
        new = {j for j in range(len(parts)) if j not in fixed and any(near(i, j) and (parts[i].overlap(parts[j]) or all(
            p[0] <= q[0] and q[1] <= p[1] for p, q in zip(boxes[i], boxes[j]))) for i in new)}
        fixed |= new
    return len(parts)-len(fixed), len(parts)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def verts(o, key=None):
    """某种材质用到的顶点;不给材质就是全部。"""
    if key is None:
        return [v.co for v in o.data.vertices]
    i = next(k for k, m in enumerate(o.data.materials) if key in m.name)
    return [o.data.vertices[v].co for f in o.data.polygons if f.material_index == i for v in f.vertices]


mm = lambda v: round(v*1000, 1)
bpy.ops.wm.open_mainfile(filepath=str(S.ASSETS/f'{S.EN}.blend'))
check(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.users) and sum(i.users > 0 for i in bpy.data.images) >= 3, '自包含:三张贴图都内嵌,没有外部依赖')
check(len(bpy.data.scenes) == 1 and not bpy.data.lights and not bpy.data.cameras, '没有留下出图用的场景、灯和相机')
names = [n for n, *_ in S.PARTS]
size, face = {}, {}
for lod in (0, 1):
    c = bpy.data.collections[f'饮水机_LOD{lod}']
    check(c.asset_data is not None and c.preview is not None and c.preview.image_size[0] > 0, f'LOD{lod} 有资产标记和预览图')
    check({o.name for o in c.objects} == {f'SM_{n}_LOD{lod}' for n in names}, f'LOD{lod} 有主机、滤芯、进水软管、排水管四个对象')
    trees = {}
    for n in names:
        o = bpy.data.objects[f'SM_{n}_LOD{lod}']
        err = []
        if tuple(o.scale) != (1, 1, 1) or o.matrix_world.translation.length > 1e-6 or tuple(o.rotation_euler) != (0, 0, 0):
            err.append('变换不是单位值')
        if not all(k in o for k in ('依据', '可信度', '未核实', '说明')):
            err.append('缺说明')
        if not all(o.data.materials) or o.data.uv_layers.active is None:
            err.append('缺材质或 UV')
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.normal_update()
        for ok, t in ((all(e.is_manifold for e in bm.edges), '有不封闭的边'), (all(f.calc_area() > 1e-10 for f in bm.faces), '有零面积面'),
                      (all(volume(p) > 0 for p in islands(bm)), '有零件朝向反了')):
            if not ok:
                err.append(t)
        # 软管一头在墙上、一头在机背,主机只能靠地面。
        k, total = loose(bm, n == '饮水机')
        if k and n != '饮水机_进水软管':
            err.append(f'{k}/{total} 个零件悬空')
        trees[n] = BVHTree.FromBMesh(bm)
        bm.free()
        b = size[n, lod] = bounds(verts(o))
        face[n, lod] = tris(o)
        if b[1][1] > 1e-6 or b[2][0] < -1e-6:
            err.append('伸进墙或地面')
        check(not err, f'{o.name}:{face[n, lod]} 面,{total} 个零件'+(','+';'.join(err) if err else ''))
    # 配件之间、配件和主机:只允许在接口处相接。
    for a, b in ((0, 2), (1, 2), (0, 3)):
        check(bool(trees[names[a]].overlap(trees[names[b]])), f'LOD{lod}:{names[b]} 接到 {names[a]}')
    check(not trees[names[0]].overlap(trees[names[1]]) and not trees[names[2]].overlap(trees[names[3]]) and not trees[names[1]].overlap(trees[names[3]]), f'LOD{lod}:其余部件互不穿插')
    o = bpy.data.objects[f'SM_饮水机_LOD{lod}']
    b = size['饮水机', lod]
    shell = bounds(verts(o, '黑色喷涂'))
    tray = bounds(p for p in verts(o, '拉丝不锈钢') if p.z > .8 and p.z < .9)
    deep = shell[1][1]-min(tray[1][0], shell[1][0])
    got = b[0][1]-b[0][0], deep, b[2][1]-b[2][0]
    check(all(abs(x-y) < .001 for x, y in zip(got, (S.W, S.D, S.H))), f'LOD{lod} 宽深高 {" × ".join(str(mm(v)) for v in got)} mm,参数页 503 × 495 × 1660(深不含机背接口)')
    tip = min(p.z for p in verts(o, '镀铬'))
    top = max(p.z for p in verts(o, '拉丝不锈钢') if .87 < p.z < .8765)
    check(abs(tip-top-S.REACH) < .001, f'LOD{lod} 取水高 {mm(tip-top)} mm,参数页 397')
    wall = S.yy(S.D_WALL)-tray[1][0]
    check(abs(wall-.183) < .015, f'LOD{lod} 背板到盘前沿 {mm(wall)} mm,参数页开档 183(量法不明,容差 15)')
    for key, box in (('触摸屏', S.SCREEN), ('防烫标识', S.LABEL)):
        i = next(k for k, m in enumerate(o.data.materials) if key in m.name)
        uv = o.data.uv_layers.active.data
        P = [uv[l].uv for f in o.data.polygons if f.material_index == i for l in f.loop_indices]
        w = [min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)]
        im = next(q.image for q in o.data.materials[i].node_tree.nodes if q.type == 'TEX_IMAGE')
        ratio = im.size[0]/im.size[1]/(2*box[0]/(box[2]-box[1]))
        check(max(abs(a-c) for a, c in zip(w, (0, 1, 0, 1))) < .01 and abs(ratio-1) < .02, f'LOD{lod} {key}铺满贴图,长宽比误差 {abs(ratio-1)*100:.1f}%')
for n in names:
    d = max(abs(x-y) for p, q in zip(size[n, 0], size[n, 1]) for x, y in zip(p, q))
    check(d < .003 and face[n, 1] < face[n, 0], f'{n} 两级外形差 {mm(d)} mm,{face[n, 0]} / {face[n, 1]} 面')
for lod in (0, 1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(S.GLB/f'{S.EN}_LOD{lod}.glb'))
    bpy.context.view_layer.update()
    me = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    err = []
    for n in names:
        o = me.get(f'SM_{n}_LOD{lod}')
        if o is None:
            err.append('缺 '+n)
            continue
        b = bounds(o.matrix_world @ v.co for v in o.data.vertices)
        if max(abs(x-y) for p, q in zip(b, size[n, lod]) for x, y in zip(p, q)) > .0005 or tris(o) != face[n, lod]:
            err.append(n+' 尺寸或面数不符')
    check(not err and len(me) == 4 and len([i for i in bpy.data.images if i.size[0]]) >= 3, f'GLB LOD{lod} 回读:四个对象,尺寸、面数一致,贴图在内'+(':'+';'.join(err) if err else ''))
lines.append(f'共 {len(lines)} 项,失败 {len(bad)} 项')
print('\n'.join(lines))
if 'log' in sys.argv:
    (S.OUT/'check.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
if bad:
    raise SystemExit(1)
