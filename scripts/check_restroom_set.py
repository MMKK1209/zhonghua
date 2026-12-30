"""回读 models/restroom 的单件、示范间和 GLB,检查网格、悬空、开门、形态键和摆放。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_restroom_set.py
末尾加 -- log 把结果写进 previews/Restroom_Set/check.txt。
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import restroom_set as S

bad, lines = [], []


def check(ok, text):
    lines.append(('通过  ' if ok else '失败  ')+text)
    print(lines[-1])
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


def tree(o, m=None, grow=0):
    """grow 沿法线外扩,用来判断零件是否贴在一起。"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    if grow:
        bm.normal_update()
        for v, n in [(v, v.normal.copy()) for v in bm.verts]:
            v.co += n*grow
    bm.transform(m if m is not None else o.matrix_world)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def loose(o, wall=True):
    """返回没有连到墙、地或主体的零件数。门单独算,以最大的零件为主体。"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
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
    bm.free()
    fixed = {i for i, b in enumerate(boxes) if wall and (b[1][1] > -.0015 or b[2][0] < .0015)}
    if not fixed:
        fixed = {max(range(len(boxes)), key=lambda i: math.prod(b-a for a, b in boxes[i]))}
    new = set(fixed)
    near = lambda a, b: all(p[0] <= q[1] and q[0] <= p[1] for p, q in zip(boxes[a], boxes[b]))
    def inside(a, b):
        """完全埋在另一个零件里也算连着。"""
        return all(p[0] <= q[0] and q[1] <= p[1] for p, q in zip(boxes[a], boxes[b]))
    while new:
        new = {j for j in range(len(parts)) if j not in fixed and any(near(i, j) and (parts[i].overlap(parts[j]) or inside(i, j)) for i in new)}
        fixed |= new
    return len(parts)-len(fixed), len(parts)


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


size, faces = {}, {}
for name, en, *_ in S.ITEMS:
    bpy.ops.wm.open_mainfile(filepath=str(S.ASSETS/f'{en}.blend'))
    err = []
    def want(ok, text):
        if not ok:
            err.append(text)
    want({c.name for c in bpy.data.collections} == {f'厕所_{name}_LOD{k}' for k in (0, 1)}, '集合不对')
    want(len(bpy.data.scenes) == 1 and not bpy.data.lights and not bpy.data.cameras, '留有出图用的场景或灯')
    want(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.source != 'VIEWER' and i.users), '有外部依赖')
    box = {}
    for lod in (0, 1):
        c = bpy.data.collections[f'厕所_{name}_LOD{lod}']
        want(c.asset_data is not None and c.preview is not None and c.preview.image_size[0] > 0, f'LOD{lod} 没有资产标记或预览')
        objs = list(c.objects)
        size[en, lod] = bounds(o.matrix_world @ v.co for o in objs for v in o.data.vertices)
        faces[en, lod] = sum(tris(o) for o in objs)
        for o in objs:
            want(tuple(o.scale) == (1, 1, 1) and tuple(o.rotation_euler) == (0, 0, 0), o.name+' 变换不是单位值')
            want(o.parent or tuple(o.location) == (0, 0, 0), o.name+' 不在原点')
            want(all(k in o for k in ('依据', '可信度', '未核实')), o.name+' 缺说明')
            want(all(o.data.materials), o.name+' 缺材质')
            bm = bmesh.new()
            bm.from_mesh(o.data)
            open_ = sum(not e.is_manifold for e in bm.edges)
            want(not open_, f'{o.name} 有 {open_} 条不封闭的边')
            zero = sum(f.calc_area() < 1e-10 for f in bm.faces)
            want(not zero, f'{o.name} 有 {zero} 个零面积面')
            wrong = sum(volume(p) <= 0 for p in islands(bm))
            want(not wrong, f'{o.name} 有 {wrong} 个零件朝向反了')
            bm.free()
            want(o.data.uv_layers.active is not None, o.name+' 没有 UV')
            n, total = loose(o, '隔间门' not in o.name)
            want(not n, f'{o.name} 有 {n}/{total} 个零件悬空')
    gap = max(abs(a-b) for p, q in zip(size[en, 0], size[en, 1]) for a, b in zip(p, q))
    want(gap < .006, f'两级外形差 {gap*1000:.1f} mm')
    want(faces[en, 1] <= faces[en, 0], '远景面数更多')
    check(not err, f'{en} {name}:{faces[en, 0]} / {faces[en, 1]} 面'+(',' + ';'.join(err) if err else ''))

    if name == '隔间单元':
        for lod in (0, 1):
            body, leaf = bpy.data.objects[f'SM_厕所_隔间单元_LOD{lod}'], bpy.data.objects[f'SM_厕所_隔间门_LOD{lod}']
            T = [tree(body, Matrix.Translation((i*S.W, 0, 0))) for i in (-1, 0, 1)]
            hinge = Matrix.Translation((S.HX, S.HY, 0))
            shut = [tree(leaf, Matrix.Translation((i*S.W, 0, 0)) @ hinge) for i in (-1, 1)]
            hit = []
            for a in range(0, 176, 5):
                t = tree(leaf, hinge @ Matrix.Rotation(-math.radians(a), 4, 'Z'))
                if any(t.overlap(q) for q in T+shut):
                    hit.append(a)
            check(not hit, f'隔间 LOD{lod}:三间连排,门从 0° 开到 175° 不碰立柱、隔板和邻门'+(f',碰撞角度 {hit}' if hit else ''))
            t = tree(leaf, hinge @ Matrix.Rotation(math.radians(1), 4, 'Z'))
            check(bool(t.overlap(T[1])), f'隔间 LOD{lod}:门往里推会被门碰挡住')
            K = body.data.shape_keys.key_blocks
            K['宽 +0.10 m'].value, K['深 +0.10 m'].value = 1, 1.5
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
            e = body.evaluated_get(dg)
            b = bounds(v.co for v in e.data.vertices)
            check(abs(b[0][1]-size['Stall', lod][0][1]-.1) < .001 and abs(size['Stall', lod][1][0]-b[1][0]-.15) < .02
                  and abs(leaf.evaluated_get(dg).matrix_world.translation.y-S.HY+.15) < 1e-4, f'隔间 LOD{lod}:加宽 0.10、加深 0.15,门跟着前移')
    if name == '小便器挡板':
        o = bpy.data.objects['SM_厕所_小便器挡板_LOD0']
        i = next(k for k, m in enumerate(o.data.materials) if '小便器隔板' in m.name)
        P = [o.data.vertices[v].co for f in o.data.polygons if f.material_index == i for v in f.vertices]
        a, c = Vector((-S.SCREEN_CUT[0], 1.25)), Vector((-S.SCREEN_D, S.SCREEN_CUT[1]))
        t = (c-a).normalized()
        n = Vector((t.y, -t.x))
        off = max((Vector((p.y, p.z))-a).dot(n) for p in P)
        check(abs(off) < .002, f'隔板梯形:斜边与红线反算的直线相差 {abs(off)*1000:.1f} mm')
        # 外轮廓逐段看转角,靠墙两个角除外。
        mid = sorted({(round(p.y, 5), round(p.z, 5)) for p in P if abs(abs(p.x)-(S.PT/2-.003)) < 1e-4},
                     key=lambda q: math.atan2(q[1]-.85, q[0]+.2))
        Q = [Vector(q) for q in mid]
        turn = max(math.degrees((Q[k]-Q[k-1]).angle(Q[(k+1) % len(Q)]-Q[k])) for k in range(len(Q)) if Q[k].x < -.02)
        check(turn < 15, f'隔板三个外角都是圆角,相邻两段最大转折 {turn:.0f}°')
    if name == '地台':
        z = [o.data for o in bpy.data.collections['厕所_地台_LOD0'].objects][0].vertices
        mid = min(v.co.y for v in z if abs(v.co.z-S.STEP[1]) < 1e-5)
        check(.03 < mid+S.D-S.PT/2 < .08, f'第二级前沿离门板内面 {(mid+S.D-S.PT/2)*1000:.0f} mm')
        check(S.STEP[1] < S.STEP[0]+S.Z0, f'隔板和门底比第二级高 {(S.STEP[0]+S.Z0-S.STEP[1])*1000:.0f} mm')
    if name in ('镜子', '洗手台_圆盆2'):
        o = bpy.data.objects[f'SM_厕所_{name}_LOD0']
        o.data.shape_keys.key_blocks['每侧加宽 +0.10 m'].value = 2
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        b = bounds(v.co for v in o.evaluated_get(dg).data.vertices)
        check(abs(b[0][1]-size[en, 0][0][1]-.2) < .001, f'{name}:每侧加宽 0.20')

for en, axis, lo, hi in (('Urinal', 0, .32, .34), ('SquatPan', 1, .67, .69), ('Stall', 2, 1.9, 2.1), ('Platform', 2, .23, .25)):
    d = size[en, 0][axis][1]-size[en, 0][axis][0]
    check(lo < d < hi, f'{en} 尺寸 {d*1000:.0f} mm')

# GLB 回读。glTF 的 Y 轴向上由导入器换回。
wrong = []
for _, en, *_ in S.ITEMS:
    for lod in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(S.GLB/f'{en}_LOD{lod}.glb'))
        bpy.context.view_layer.update()
        me = [o for o in bpy.data.objects if o.type == 'MESH']
        b = bounds(o.matrix_world @ v.co for o in me for v in o.data.vertices)
        d = max(abs(x-y) for p, q in zip(b, size[en, lod]) for x, y in zip(p, q))
        if d > .0005 or sum(tris(o) for o in me) != faces[en, lod] or (en == 'Stall') != (len(me) == 2):
            wrong.append(f'{en}_LOD{lod} 差 {d*1000:.1f} mm,{sum(tris(o) for o in me)} 面')
check(not wrong, f'{2*len(S.ITEMS)} 个 GLB 的尺寸、面数和部件与源文件一致'+(':'+';'.join(wrong) if wrong else ''))

bpy.ops.wm.open_mainfile(filepath=str(S.DEMO))
check(not bpy.data.libraries and all(i.packed_file for i in bpy.data.images if i.users), '示范间自包含,没有外部依赖')
fit = list(bpy.data.collections['示范间_洁具'].objects)
room = {o.name: o for o in bpy.data.collections['示范间_房间'].objects}
kind = lambda o: o.name.split('_')[1]
num = lambda k, L: sum(kind(o) == k for o in L)
check((num('隔间单元', fit), num('小便器', fit), num('地台', fit), num('蹲便器', fit)) == (5, 7, 5, 5), '示范间 5 个隔间、5 个两级地台、5 个蹲便器、7 个小便器')
zs = lambda k: {round(o.matrix_world.translation.z, 4) for o in fit if kind(o) == k}
check(zs('隔间单元') == {S.STEP[0]} and zs('蹲便器') == zs('脚踏冲水阀') == {S.STEP[1]}, '隔间立在第一级,蹲便器和冲水阀在第二级')
T = {o: tree(o) for o in fit}
def near(a, b):
    p, q = (bounds(o.matrix_world @ Vector(c) for c in o.bound_box) for o in (a, b))
    return all(x[0] < y[1] and y[0] < x[1] for x, y in zip(p, q))
allow = [{'大卷纸盒', '隔间单元'}, {'隔间单元', '隔间收尾板'}, {'蹲便器', '脚踏冲水阀'}, {'地台', '隔间单元'}, {'地台', '地台'}, {'地台', '脚踏冲水阀'},
         {'地台', '蹲便器'}, {'地台', '隔间收尾板'}, {'隔间单元', '隔间单元'}]
hit = [f'{a.name}×{b.name}' for L in (fit,) for i, a in enumerate(L) for b in L[i+1:]
       if a.parent != b and b.parent != a and {kind(a), kind(b)} not in allow and near(a, b) and T[a].overlap(T[b])]
check(not hit, '示范间里洁具互不穿插'+(':'+';'.join(hit) if hit else ''))
# 贴墙、贴地是正常接触,墙地内缩 1.5 mm 再判断。
walls, floor = tree(room['示范间_墙面'], grow=-.0015), tree(room['示范间_地面'], grow=-.0015)
hit = [o.name for o in fit if kind(o) not in ('大卷纸盒',) and T[o].overlap(walls)]
check(not hit, '洁具没有插进墙里'+(':'+';'.join(hit) if hit else ''))
hit = [o.name for o in fit if kind(o) not in ('垃圾桶', '地漏', '地台') and T[o].overlap(floor)]
check(not hit, '洁具没有插进地砖'+(':'+';'.join(hit) if hit else ''))
hit = []
for L in (fit,):
    for o in L:
        if kind(o) == '隔间门':
            for a in range(0, 176, 5):
                t = tree(o, o.parent.matrix_world @ Matrix.Translation(o.location) @ Matrix.Rotation(-math.radians(a), 4, 'Z'))
                other = [q for q in L if kind(q) != '隔间门']
                if any(t.overlap(T[q]) for q in other) or t.overlap(walls):
                    hit.append((o.name, a))
check(not hit, '示范间每扇门从 0° 开到 175° 不碰洁具和墙'+(f':{hit[:6]}' if hit else ''))
wash = [o for o in fit if kind(o) == '小便器']
check(all(min(abs(v) for v in (o.matrix_world.translation.x, o.matrix_world.translation.y)) < 1e-4 for o in wash), '小便器都贴墙')
gap = []
for o in (q for q in fit if kind(q) == '小便器挡板'):
    p = o.matrix_world.translation
    side = sorted((u.matrix_world.translation-p).length for u in wash)[:2]
    gap.append(abs(side[0]-side[1]) < .001 and .38 < side[0] < .41)
check(len(gap) == 5 and all(gap), '5 块小便器隔板都在相邻两个小便器正中')
print(f'共 {len(lines)} 项,失败 {len(bad)} 项')
if 'log' in sys.argv:
    (S.OUT/'check.txt').write_text('\n'.join(lines+[f'共 {len(lines)} 项,失败 {len(bad)} 项'])+'\n', encoding='utf-8')
if bad:
    raise SystemExit(1)
