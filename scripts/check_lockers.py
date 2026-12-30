"""回读 models/lockers 的成品和 GLB,检查尺寸、颜色、网格、悬空、叠放、并排和开门。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_lockers.py
末尾加 -- log 把结果写进 previews/Lockers/check.txt。
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lockers as S

bad, lines = [], []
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
    t = 0
    for f in fs:
        v = [q.co for q in f.verts]
        t += sum(v[0].dot(v[i].cross(v[i+1])) for i in range(1, len(v)-1))/6
    return t


def loose(bm):
    """没有连到最大一块的零件数。零件沿法线外扩 0.6 mm 后相交才算相连。"""
    parts, boxes = [], []
    for fs in islands(bm):
        at, V, F = {}, [], []
        for f in fs:
            r = []
            for v in f.verts:
                if v not in at:
                    at[v] = len(V)
                    V.append(v.co+v.normal*.0006)
                r.append(at[v])
            F.append(r)
        parts.append(BVHTree.FromPolygons(V, F))
        boxes.append(bounds(V))
    fixed = {max(range(len(boxes)), key=lambda i: math.prod(b-a for a, b in boxes[i]))}
    near = lambda a, b: all(p[0] <= q[1] and q[0] <= p[1] for p, q in zip(boxes[a], boxes[b]))
    new = set(fixed)
    while new:
        new = {j for j in range(len(parts)) if j not in fixed and any(near(i, j) and parts[i].overlap(parts[j]) for i in new)}
        fixed |= new
    return len(parts)-len(fixed), len(parts)


def clash(bm):
    """同一网格的不同零件之间,朝向相同、贴在一起又有重叠的平面(会闪烁)。"""
    F = [(f.normal.copy(), f.calc_center_median(), bounds(v.co for v in f.verts), i) for i, fs in enumerate(islands(bm)) for f in fs if f.calc_area() > 2e-5]
    F = [f for f in F if max(abs(c) for c in f[0]) > .9999]
    n = 0
    for i, (a, p, b, g) in enumerate(F):
        k = max(range(3), key=lambda t: abs(a[t]))
        for c, q, d, h in F[i+1:]:
            if g != h and a.dot(c) > .9999 and abs(p[k]-q[k]) < .00015 and all(min(b[t][1], d[t][1])-max(b[t][0], d[t][0]) > .0008 for t in range(3) if t != k):
                n += 1
    return n


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def tree(o, M):
    return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def bvh(o, M=Matrix()):
    return tree(o, M @ o.matrix_world)


for style, s in S.SPEC.items():
    bpy.ops.wm.open_mainfile(filepath=str(S.ASSETS/f'{s["en"]}.blend'))
    for c in bpy.data.collections:
        S.S.layer(c.name).hide_viewport = False
    bpy.context.view_layer.update()
    check(not bpy.data.libraries and not [i for i in bpy.data.images if i.users and not i.packed_file] and len(bpy.data.scenes) == 1 and not bpy.data.lights and not bpy.data.cameras,
          f'{style}:自包含,没有外部依赖和出图用的场景、灯、相机')
    W = s['n']*s['pitch']
    size, face = {}, {}
    for kind in s['kinds']:
        for lod in (0, 1):
            tag = f'{style}{kind}_LOD{lod}'
            c = bpy.data.collections['储物柜_'+tag]
            parts = sorted(c.objects, key=lambda o: o.name)
            check(c.asset_data is not None and c.preview is not None and c.preview.image_size[0] > 0, f'{tag} 有资产标记和预览图')
            err, total = [], 0
            for o in parts:
                if tuple(o.scale) != (1, 1, 1) or max(map(abs, o.rotation_euler)) > 0:
                    err.append(o.name+' 变换不是单位值')
                if not all(k in o for k in ('依据', '可信度', '未核实', '说明')):
                    err.append(o.name+' 缺说明')
                if not all(o.data.materials) or o.data.uv_layers.active is None:
                    err.append(o.name+' 缺材质或 UV')
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.normal_update()
                k, n = loose(bm)
                total += n
                for ok, t in ((all(e.is_manifold for e in bm.edges), '有不封闭的边'), (all(f.calc_area() > 1e-10 for f in bm.faces), '有零面积面'),
                              (all(volume(p) > 0 for p in islands(bm)), '有零件朝向反了'), (k == 0 or lod == 1, f'{k} 个零件悬空'), (clash(bm) == 0, f'{clash(bm)} 处同向重合面')):
                    if not ok:
                        err.append(o.name+' '+t)
                bm.free()
            face[kind, lod] = sum(map(tris, parts))
            check(not err, f'{tag}:{len(parts)} 个对象,{face[kind, lod]} 面,{total} 个零件'+(','+';'.join(err) if err else ',封闭、朝向正确、不悬空、无重合面'))
            b = size[kind, lod] = bounds(o.matrix_world @ v.co for o in parts for v in o.data.vertices)
            shell = bounds(o.matrix_world @ o.data.vertices[v].co for o in parts for f in o.data.polygons
                           if any(w in o.data.materials[f.material_index].name for w in ('柜体', '白喷塑')) for v in f.vertices)
            got = [q[1]-q[0] for q in shell[:1]]+[-shell[1][0], shell[2][1]]
            want = W-.001, s['d'], s['h']-.001
            check(all(abs(x-y) < .0006 for x, y in zip(got, want)) and abs(b[2][0]) < 1e-5 and -.001 < b[1][1] <= 1e-6, f'{tag} 柜体 {" × ".join(str(mm(v)) for v in got)} mm,落地、不进墙')
            if style == '蓝白':
                col = {}
                for o in parts:
                    for f in o.data.polygons:
                        nm = o.data.materials[f.material_index].name
                        if '柜门' in nm and f.area > .05:
                            p = o.matrix_world @ f.center
                            if (o.matrix_world.to_3x3() @ f.normal).y < -.9:
                                col[int(p.z > s['h']/2), int((p.x+W/2)//s['pitch'])] = '蓝' if '蓝' in nm else '白'
                top, low = (''.join(col.get((r, i), '?') for i in range(3)) for r in (1, 0))
                want = ('蓝白蓝', '白蓝白')[::1 if kind == 'A' else -1]
                check((top, low) == want, f'{tag} 上排 {top},下排 {low}')
        a, b = size[kind, 0], size[kind, 1]
        d = max(abs(x-y) for p, q in zip(a, b) for x, y in zip(p, q))
        check(d < .003 and face[kind, 1] < face[kind, 0]/4, f'{style}{kind} 两级外形差 {mm(d)} mm,{face[kind, 0]} / {face[kind, 1]} 面')
    # 并排、叠放:相邻两组不相碰,缝不超过 1.5 mm。
    kind = s['kinds'][0]
    parts = list(bpy.data.collections[f'储物柜_{style}{kind}_LOD0'].objects)
    other = list(bpy.data.collections[f'储物柜_{style}{s["kinds"][-1]}_LOD0'].objects)
    base = [bvh(o) for o in parts]
    near = lambda M: any(p.overlap(q) for p in base for q in (bvh(o, M) for o in other))
    b, e = size[kind, 0], size[s['kinds'][-1], 0]
    gap = W+e[0][0]-b[0][1]
    check(not near(Matrix.Translation((W, 0, 0))) and 0 < gap < .0015, f'{style}:并排间距 {W:.2f} m,缝 {mm(gap)} mm,不相碰')
    if style == '蓝白':
        gap = s['h']-b[2][1]
        check(not near(Matrix.Translation((0, 0, s['h']))) and 0 < gap < .0015, f'{style}:叠放抬高 {s["h"]:.2f} m,缝 {mm(gap)} mm,总高 {s["h"]+b[2][1]:.3f} m')
    # 开门:每扇门每 5° 一步,不碰柜体、别的关着的门,也不碰右边相邻一组。
    left, right = parts[0:0], [bvh(o, Matrix.Translation((W, 0, 0))) for o in other]
    hit = []
    doors = [o for o in parts if '柜门' in o.name]
    for d in doors:
        still = [t for t, o in zip(base, parts) if o is not d]+right
        for a in range(0, S.OPEN+1, 5):
            t = tree(d, d.matrix_world @ Matrix.Rotation(math.radians(a), 4, 'Z'))
            if any(t.overlap(q) for q in still):
                hit.append(f'{d.name} {a}°')
                break
    check(len(doors) == 2*s['n'] and not hit, f'{style}:{len(doors)} 扇门从 0 到 {S.OPEN}° 都不碰柜体、邻门和右边一组'+(':'+';'.join(hit) if hit else ''))
    # 打开后看得到空格子:从门洞正中往里 10 cm 以内没有面。
    inner = [bvh(o) for o in parts if '柜体' in o.name][0]
    free = [inner.ray_cast(d.matrix_world.translation+Vector((-s['pitch']/2, .05, (d.dimensions.z)/2)), Vector((0, 1, 0)))[3] for d in doors]
    check(all(f and f > s['d']*.75 for f in free), f'{style}:格子净深约 {mm(min(free)+.05-S.T)} mm,里面没有遮挡')
    for kind in s['kinds']:
        for lod in (0, 1):
            f = S.GLB/f'{s["en"]}{"_"+kind if kind else ""}_LOD{lod}.glb'
            old = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(f))
            bpy.context.view_layer.update()
            me = [o for o in set(bpy.data.objects)-old if o.type == 'MESH']
            b = bounds(o.matrix_world @ v.co for o in me for v in o.data.vertices)
            d = max(abs(x-y) for p, q in zip(b, size[kind, lod]) for x, y in zip(p, q))
            check(len(me) == (1 if lod else 2*s['n']+1) and d < .0005 and sum(map(tris, me)) == face[kind, lod], f'GLB {f.name} 回读:{len(me)} 个对象,尺寸、面数一致')
lines.append(f'共 {len(lines)} 项,失败 {len(bad)} 项')
print('\n'.join(lines))
if 'log' in sys.argv:
    (S.OUT/'check.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
if bad:
    raise SystemExit(1)
