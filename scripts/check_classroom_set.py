"""回读 Classroom_Set.blend 与 GLB,检查尺寸、网格、穿插和导出。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_classroom_set.py
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_set as S

bpy.ops.wm.open_mainfile(filepath=str(S.BLEND))
bad = []


def check(ok, text):
    print(('通过  ' if ok else '失败  ')+text)
    if not ok:
        bad.append(text)


def bounds(points):
    P = list(points)
    return [(min(p[i] for p in P), max(p[i] for p in P)) for i in range(3)]


def islands(bm):
    bm.faces.ensure_lookup_table()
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


def tree(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_basis)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


box = {}
for name in ('课桌', '课椅'):
    for lod in (0, 1):
        o = bpy.data.objects[f'SM_中华中学{name}_LOD{lod}']
        tag = f'{name} LOD{lod}'
        me = o.data
        box[name, lod] = B = bounds(v.co for v in me.vertices)
        check(tuple(o.scale) == (1, 1, 1) and tuple(o.rotation_euler) == (0, 0, 0), tag+' 变换为单位值')
        check(abs(B[2][0]) < .0005, f'{tag} 落地 z={B[2][0]*1000:.2f} mm')
        check(abs(B[0][0]+B[0][1]) < .0005, tag+' 左右对称于原点')
        bm = bmesh.new()
        bm.from_mesh(me)
        check(all(e.is_manifold for e in bm.edges), tag+' 全部构件封闭')
        check(min(f.calc_area() for f in bm.faces) > 1e-10, tag+' 无零面积面')
        flipped = 0
        for part in islands(bm):
            vol = 0
            for f in part:
                v = [q.co for q in f.verts]
                vol += sum(v[0].dot(v[i].cross(v[i+1])) for i in range(1, len(v)-1))/6
            flipped += vol <= 0
        check(not flipped, tag+' 法线朝外')
        uv = me.uv_layers.active
        check(uv is not None and all(abs(a) < 50 for d in uv.data for a in d.uv), tag+' 有 UV')
        check(not me.validate(), tag+' 网格数据有效')
        check('依据' in o and '可信度' in o, tag+' 带依据说明')
        bm.free()
    d = max(abs(a-b) for p, q in zip(box[name, 0], box[name, 1]) for a, b in zip(p, q))
    check(d < .003, f'{name} 两级外形差 {d*1000:.1f} mm')

B = box['课桌', 0]
check(abs(B[2][1]-S.TOP_H) < .0005, f'桌面高 {B[2][1]*1000:.0f} mm')
check(abs(B[0][1]-S.TOP_W/2) < .0005 and abs(B[1][1]-S.TOP_D/2) < .0005, '挂钩、立柱和脚套都没有超出桌面边线')
B = box['课椅', 0]
check(abs(B[2][1]-S.BACK_H) < .003, f'靠背上缘高 {B[2][1]*1000:.0f} mm')
chair = bpy.data.objects['SM_中华中学课椅_LOD0']


def seat(x, y):
    hit, p, _, _ = chair.ray_cast(Vector((x, y, S.SEAT_H+.06)), Vector((0, 0, -1)))
    return p.z if hit else None


def back(x, z):
    hit, p, _, _ = chair.ray_cast(Vector((x, .05, S.SEAT_H+z)), Vector((0, -1, 0)))
    return p.y if hit else None


def radius(half, sag):
    return (half*half+sag*sag)/(2*sag)


# 人机尺寸,从网格上量,不读脚本里的参数。避开孔洞取 x=±0.1 以外或孔区以外的点。
sh = S.Shell()
Y = [.21-.002*i for i in range(140)]
Z = [(y, seat(.003, y)) for y in Y]
top = max(z for y, z in Z if z and y > .05)
check(abs(top-S.SEAT_H) < .002, f'座面高 {top*1000:.0f} mm')
tilt = math.degrees(math.atan2(seat(0, .145)-seat(0, -.092), .237))
check(0 < tilt <= 2.5, f'座面后倾 {tilt:.1f}°')
front = max(v.co.y for v in chair.data.vertices if abs(v.co.x) < .05 and S.SEAT_H-.05 < v.co.z < S.SEAT_H+.01)
H = [.14+.002*i for i in range(60)]
lumbar = max(H, key=lambda h: back(.003, h) or -1)
check(.20 <= lumbar <= .235, f'腰部支撑点在座面上方 {lumbar*1000:.0f} mm(国标 2 号 220)')
depth = front-back(.003, lumbar)
check(.36 <= depth <= .39, f'座面有效深 {depth*1000:.0f} mm(国标 2 号 380)')
lean = math.degrees(math.atan2(back(0, lumbar)-back(0, .392), .392-lumbar))
check(6 <= lean <= 12, f'支撑点以上后倾 {lean:.1f}°(国标 6–12)')
space = back(0, lumbar)-min(back(0, .07+.005*i) for i in range(15))
check(space > .010, f'骶骨处让空 {space*1000:.0f} mm')
rs = radius(.15, (seat(.15, -.092)+seat(-.15, -.092))/2-seat(0, -.092))
check(rs > .5, f'座面左右凹面半径 {rs*1000:.0f} mm(国标要求大于 500)')
rb = radius(.15, (back(.15, .21)+back(-.15, .21))/2-back(0, .21))
check(.4 < rb < .8, f'腰部左右包裹半径 {rb*1000:.0f} mm')
drop = seat(0, .145)-seat(0, front-.004)
check(drop > .012, f'座面前缘下垂,距前端 4 mm 处已低 {drop*1000:.0f} mm')
wide = 2*max(v.co.x for v in chair.data.vertices if abs(v.co.z-S.SEAT_H) < .02 and abs(v.co.y) < .05)
check(wide >= .36, f'座面宽 {wide*1000:.0f} mm(国标 2 号不少于 360)')

# 从每个圆孔中心沿法线穿过去。座面下的连接件不在孔区正下方,所以全程都不应碰到东西。
hx = S.HOLE_PX*S.HOLE_NX/2
for label, (s0, ns) in zip(('座面', '靠背'), sh.fields()):
    holes = through = 0
    for h in range(ns):
        for j in range(S.HOLE_NX):
            if (j+h) % 2 == 0:
                holes += 1
                q, n = sh.frame(-hx+(j+.5)*S.HOLE_PX, s0+(h+.5)*S.HOLE_PS)
                through += not chair.ray_cast(q+n*.01, -n, distance=.025)[0]
    check(through == holes, f'{label}圆孔 {through}/{holes} 贯通')

pair = list(bpy.data.collections['课桌椅 | 双人组'].objects)
check(len(pair) == 4 and len({o.data.name for o in pair}) == 2, '双人组共 4 件,共用 2 份网格')
T = [tree(o) for o in pair]
for i in range(4):
    for j in range(i):
        n = len(T[i].overlap(T[j]))
        check(n == 0, f'{pair[j].name} 与 {pair[i].name} 不穿插')
check(all(im.packed_file for im in bpy.data.images if im.users and im.source == 'FILE' or im.name == '课桌椅_孔纹'),
      '贴图已打包')

for key, en in (('课桌', 'Desk'), ('课椅', 'Chair')):
    for lod in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(S.GLB/f'Classroom_{en}_LOD{lod}.glb'))
        obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        bpy.context.view_layer.update()
        B = bounds(o.matrix_world@v.co for o in obs for v in o.data.vertices)
        d = max(abs(a-b) for p, q in zip(box[key, lod], B) for a, b in zip(p, q))
        check(len(obs) == 1 and d < .0005, f'Classroom_{en}_LOD{lod}.glb 回读尺寸一致')

print(f'共 {len(bad)} 项失败')
assert not bad, bad
