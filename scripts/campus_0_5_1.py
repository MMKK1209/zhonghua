"""全校 0.5.1：从 0.5.0 换入食堂体育馆 0.2.0，加食堂西北角的新电梯，按照片重做红色楼梯脚下的石台、挡墙和花坛。STREAM、行政楼、教学楼、操场构件不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_5_1.py [-- 输出.blend [食堂单体.blend]]

电梯：2022 年照片里没有，2026-11-26 的跑操视频里有。机位由走道西南角、藕红盒、砖盒和藕红窗框反算，残差多在 4 像素内（1280 宽）。
用户 2026-12-26 定：停食堂一层、二层和 34.60 走道，门朝 STREAM 中心。二层小平台照片里被树挡住，为推定。
"""
import csv
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import campus_0_5_0 as C5
import canteen_plan as C
import canteen_rooms_0_2_0 as R
import stream_v6_9_2 as V
from admin_0_1_0 import Face, along, flat, guard
from campus_0_3_0 import I, M, MODEL, ROOT, merge_materials
from stream_v6_9_2 import Build
from stream_v6_9_3 import chain

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_5_0.blend', MODEL/'Zhonghua_Yuhua_0_5_1.blend'
CANTEEN = MODEL/'Canteen_0_2_0.blend'
PREV = ROOT/'previews/Campus_0_5_1'
VERSION, REVIEW = '0.5.1', '全校 0.5.1 复核'
C5.VERSION, C5.REVIEW = VERSION, REVIEW
make, note = C5.make, C5.note
EPS = 1e-3

G = 'references/食堂体育馆/'
RUN = f'跑操视频 {G}el01、el02（2026-11-26）'
FRONT = f'楼梯正面照 {G}hl01、hl02（2026-05-09）'
USER = '用户 2026-12-26'
BLUE, SHAFT, GATE, SLATE = 'JX_玻璃_电梯井蓝玻璃', 'ST_涂料_深灰铝型材', 'ST_金属_厅门拉丝板', 'CC_石材_毛石青灰'

# ---------------------------------------------------------------- 电梯
LIFT = dict(x=(6.24, 9.44), y=(-64.30, -62.24), glass=12.42, cap=13.59, stops=(0., 4.0, 9.0), door=(7.29, 8.39))
FASCIA = -62.20                                               # 走道南侧挡板外皮
GAP = (6.50, 9.20)                                            # 走道南侧花槽断开的范围
LANDING = (6.24, 11.40, -62.20, -59.00)                       # 二层小平台；东边在西北台阶以北接 29.60 平台


def materials():
    m = bpy.data.materials.new(SLATE)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = .85
    m.diffuse_color = (.12, .135, .155, 1)
    uv, s, q, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
    uv.uv_map = V.UV
    s.inputs['Scale'].default_value = (V.PITCH,)*3
    for k, v in (('Color1', (.15, .165, .19, 1)), ('Color2', (.085, .10, .12, 1)), ('Mortar', (.035, .04, .045, 1)), ('Scale', 1.), ('Mortar Size', .002), ('Mortar Smooth', .1), ('Brick Width', .34), ('Row Height', .055)):
        q.inputs[k].default_value = v
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = .6, .008, True
    link = nt.links.new
    link(uv.outputs[0], s.inputs[0])
    link(s.outputs[0], q.inputs[0])
    link(q.outputs[0], p.inputs['Base Color'])
    link(q.outputs[1], bump.inputs['Height'])
    link(bump.outputs[0], p.inputs['Normal'])
    m['依据'], m['未核实'] = FRONT, '石片大小由照片估计，没有引擎贴图'


def canteen(log):
    top = bpy.data.collections['食堂体育馆']
    old = list(top.all_objects)
    me = {o.data for o in old}
    subs = list(top.children_recursive)
    parents = [c for c in bpy.data.collections if '食堂体育馆' in c.children]+[bpy.context.scene.collection]*('食堂体育馆' in bpy.context.scene.collection.children)
    for o in old:
        bpy.data.objects.remove(o)
    for m in me:
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for c in [*subs, top]:
        bpy.data.collections.remove(c)
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(CANTEEN), link=False) as (src, dst):
        dst.collections = ['食堂体育馆']
    top = dst.collections[0]
    assert top.name == '食堂体育馆', top.name
    parents[0].children.link(top)
    log['食堂'] = dict(换掉=len(old), 对象=len(top.all_objects), 并回材质=merge_materials(top.all_objects, have))


# ---------------------------------------------------------------- 切掉一段
def cut_out(name, axis, a, b, test, why):
    """把 name 里 axis 方向 a 至 b 之间的部分切掉，两头封口。只动满足 test(部件包围盒) 的封闭部件。"""
    o = bpy.data.objects[name]
    k = 'xyz'.index(axis)
    src = bmesh.new()
    src.from_mesh(o.data)
    origin = src.verts.layers.int.new('原点')
    keep = [v.co.copy() for v in src.verts]
    for i, v in enumerate(src.verts):
        v[origin] = i+1
    src.transform(I@o.matrix_world)
    same = [v.co.copy() for v in src.verts]
    left, hit = set(src.verts), 0
    parts = []
    while left:
        stack, part = [left.pop()], []
        while stack:
            v = stack.pop()
            part.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    stack.append(w)
        lo, hi = [Vector([f(v.co[i] for v in part) for i in range(3)]) for f in (min, max)]
        if hi[k] > a+1e-4 and lo[k] < b-1e-4 and test(lo, hi):
            parts.append((part, lo, hi))
    new = []
    for part, lo, hi in parts:
        hit += 1
        for plane, sign in ((a, 1), (b, -1)):                 # 留下 a 以下、b 以上的两段
            if not (lo[k] < a-1e-4 if sign > 0 else hi[k] > b+1e-4):
                continue
            c = src.copy()
            c.verts.ensure_lookup_table()
            idx = {v.index for v in part}
            bmesh.ops.delete(c, geom=[v for v in c.verts if v.index not in idx], context='VERTS')
            no = Vector([sign if i == k else 0 for i in range(3)])
            co = Vector([plane if i == k else 0 for i in range(3)])
            bmesh.ops.bisect_plane(c, geom=c.verts[:]+c.edges[:]+c.faces[:], dist=1e-6, plane_co=co, plane_no=no, clear_outer=True)
            edge = [e for e in c.edges if len(e.link_faces) == 1]
            r = bmesh.ops.contextual_create(c, geom=edge)
            for f in r['faces']:
                f.material_index = next(iter(edge[0].link_faces)).material_index
            assert all(len(e.link_faces) == 2 for e in c.edges), (name, plane)
            new.append(c)
    dead = {v for p, *_ in parts for v in p}
    bmesh.ops.delete(src, geom=list(dead), context='VERTS')
    for c in new:
        t = bpy.data.meshes.new('t')
        c.to_mesh(t)
        c.free()
        src.from_mesh(t)
        bpy.data.meshes.remove(t)
    origin = src.verts.layers.int['原点']
    back = {v: keep[v[origin]-1] for v in src.verts if v[origin] and (v.co-same[v[origin]-1]).length < 1e-7}
    src.normal_update()
    src.transform(o.matrix_world.inverted()@M)
    for v, c in back.items():
        v.co = c
    src.verts.layers.int.remove(origin)
    src.to_mesh(o.data)
    src.free()
    o.data.update()
    o['全校版本'], o[REVIEW] = VERSION, why
    return hit


# ---------------------------------------------------------------- 电梯
def lift(log):
    c = bpy.data.collections.new('场地_食堂电梯')
    parent = next(q for q in bpy.data.collections if '场地_食堂周边' in q.children) if any('场地_食堂周边' in q.children for q in bpy.data.collections) else bpy.context.scene.collection
    parent.children.link(c)
    a, b = GAP
    n = {}
    south = lambda lo, hi: lo.y < -61.08 and hi.z > 7.5       # 绕到西边、连到下面楼梯的整根扶手也算
    for name in ('场地_食堂前走道_白色挡板', '场地_食堂前走道_花槽内沿与土面', '场地_食堂前走道_不锈钢栏杆'):
        n[name] = cut_out(name, 'x', a, b, south, '南侧在电梯三层门口断开')
    y0, y1 = -60.78, -59.06
    n['场地_食堂前_西侧平台栏杆'] = cut_out('场地_食堂前_西侧平台栏杆', 'y', y0, y1, lambda lo, hi: True, '接电梯小平台处断开')
    log['断开的部件'] = n

    x0, x1 = LIFT['x']
    y0, y1 = LIFT['y']
    zt, zc = LIFT['glass'], LIFT['cap']
    u, v = LIFT['door']
    P, B = Build(), Build()
    h, d = .035, .08
    zs = [.12, 1.80, 3.55, 5.30, 7.06, 8.73, 10.55, zt]           # 横分由照片量得，下面被树挡住的照推
    my = (y0+y1)/2
    posts = [(x0+d, y) for y in (y0+d, my, y1-d)]+[(x1-d, y) for y in (y0+d, my, y1-d)]+[((x0+x1)/2, y0+d), (u-.10, y1-d), (v+.10, y1-d)]
    for x, y in posts:
        P.box(SHAFT, x-h, x+h, y-h, y+h, .0, zt)
    for z in zs[1:-1]:
        for x in (x0+d, x1-d):
            P.box(SHAFT, x-.02, x+.02, y0+d+h+.001, y1-d-h-.001, z-.025, z+.025)
        P.box(SHAFT, x0+d+h+.001, x1-d-h-.001, y0+d-.02, y0+d+.02, z-.025, z+.025)
    for x in (x0, x1):
        B.box(BLUE, x-.006, x+.006, y0+.012, y1-.012, .121, zt-.001)
    B.box(BLUE, x0+.012, x1-.012, y0-.006, y0+.006, .121, zt-.001)
    g = .010                                                  # 玻璃缝
    for x, s in ((x0, -1), (x1, 1)):
        lo, hi = sorted((x+s*.0065, x+s*.010))
        P.box(K.SEAM, lo, hi, my-g, my+g, .13, zt-.005)
        for z in zs[1:-1]:
            P.box(K.SEAM, *sorted((x+s*.0065, x+s*.0095)), y0+.02, y1-.02, z-g, z+g)
    P.box(K.SEAM, (x0+x1)/2-g, (x0+x1)/2+g, y0-.010, y0-.0065, .13, zt-.005)
    for z in zs[1:-1]:
        P.box(K.SEAM, x0+.02, x1-.02, y0-.0095, y0-.0065, z-g, z+g)
    for q in ((x0-.05, x0+.02, y0-.05, y1-.012), (x1-.02, x1+.05, y0-.05, y1-.012), (x0+.0201, x1-.0201, y0-.05, y0+.02)):      # 勒脚
        P.box(K.STONE, *q, -.05, .12)
    P.box(SHAFT, x0+.021, x1-.021, y0+.021, y1-.013, -.05, -.005)
    # 朝北的一面：灰色板，三层各一樘厅门
    F = Face(P, 'x', y1, 1)
    holes = [(u, v, z, z+2.15) for z in LIFT['stops']]
    K.layer(F, K.PALE, x0+.013, x1-.013, .0, zt, holes, -.05, 0)
    for z in LIFT['stops']:
        F.box(GATE, u-.09, u, .0005, .03, z+.004, z+2.24)
        F.box(GATE, v, v+.09, .0005, .03, z+.004, z+2.24)
        F.box(GATE, u, v, .0005, .03, z+2.15, z+2.24)
        m = (u+v)/2
        F.box(GATE, u-.03, m-.002, -.085, -.055, z+.006, z+2.17)
        F.box(GATE, m+.002, v+.03, -.085, -.055, z+.006, z+2.17)
        F.box(K.STEEL, u, v, -.046, .038, z-.03, z+.004)
        F.box(GATE, v+.22, v+.32, .0005, .02, z+1.05, z+1.28)      # 呼梯盒
        F.box(SHAFT, v+.245, v+.295, .0201, .023, z+1.10, z+1.23)
        F.box(SHAFT, m-.16, m+.16, .0301, .034, z+2.165, z+2.225)      # 楼层显示
    P.box(GATE, u-.30, v+.30, y0+.35, y1-.14, .02, 2.45)           # 停在一层的轿厢
    # 顶帽：灰白色板，下沿出挑
    P.box(K.BEIGE, x0-.10, x1+.10, y0-.10, y1+.06, zt, zt+.06)
    P.box(K.PALE, x0-.04, x1+.04, y0-.04, y1+.02, zt+.0601, zc-.06)
    P.box(K.BEIGE, x0-.08, x1+.08, y0-.08, y1+.05, zc-.0599, zc)
    make(P, 'CC_电梯_食堂西北_井架与顶帽', '场地_食堂电梯', ((x0+x1)/2, my, 6), '西面位置、宽 2.06 m、玻璃顶 38.02 和顶帽 39.19 由视频反算，误差约 0.3 m；停三层、门朝北是用户说明',
         '东西向在照片里看到 3.2 m，再往东被灯杆挡住，按 3.2 m 做；2 m 以下被树挡住；厅门、轿厢和井架为推定', f'{RUN}；{USER}', '新建')
    make(B, 'CC_电梯_食堂西北_蓝玻璃', '场地_食堂电梯', ((x0+x1)/2, my, 6), '西面和南面是蓝色玻璃，竖分两格', '东面看不到，照西面做；横分最下面三格为推定', RUN, '新建')

    # 二层小平台
    P = Build()
    p0, p1, q0, q1 = LANDING
    z = 4.0
    P.box(K.PLASTER, p0+.02, p1-.002, q0+.02, q1-.02, z-.34, z-.031)
    P.tiles(K.GRANITE, [(p0+.05, q0+.02), (p1-.002, q0+.02), (p1-.002, q1-.05), (p0+.05, q1-.05)], (p0, q1), (1, 0), 1.2, .6, z-.03, z, .004)
    P.box(K.WHITE, p0, p0+.018, q0+.02, q1, z-.45, z+.10)
    P.box(K.WHITE, p0+.0181, p1-.002, q1-.018, q1, z-.45, z+.10)
    P.box(K.WHITE, x1+.02, p1-.002, q0, q0+.018, z-.45, z+.10)
    for x in (p0+.35, 10.95):
        P.box(K.STONE, x-.15, x+.15, q1-.50, q1-.20, 0, z-.3405)
    k = guard(P, [(p0+.07, q0+.08), (p0+.07, q1-.07), (p1-.06, q1-.07)], along(flat(z), 0), dz=0, top=1.10)
    k += guard(P, [(x1+.10, q0+.07), (p1-.05, q0+.07), (p1-.05, -60.84)], along(flat(z), 0), dz=0, top=1.10)
    make(P, 'CC_电梯_食堂西北_二层小平台', '场地_食堂电梯', (8.8, -60.6, 3.8), '停二层是用户说明；东边在西北台阶以北接 29.60 平台', '照片里被树挡住，大小、柱子和栏杆都是推定', USER, '新建')
    log['小平台立杆'] = k

    # 三层：花槽断开处的走道板、两头封板、栏杆和雨棚
    P = Build()
    z = 9.0
    P.box(K.PLASTER, a, b, FASCIA+.02, -61.202, z-.535, z-.031)
    P.tiles(K.GRANITE, [(a, FASCIA), (b, FASCIA), (b, -61.202), (a, -61.202)], (0, -53.35), (1, 0), 1.2, .6, z-.03, z, .004)
    P.box(K.WHITE, a+.001, b-.001, FASCIA, FASCIA+.018, z-1.0, z-.031)
    for s, e in ((a+.002, a+.05), (b-.05, b-.002)):          # 在断口一侧，盖住花槽的剖面
        P.box(K.WHITE, s, e, FASCIA+.002, -61.19, z-.53, z+.88)
    k = guard(P, [(a+.026, FASCIA+.08), (a+.026, -61.26)], along(flat(z), 1), dz=.90, top=1.20)
    k += guard(P, [(b-.026, FASCIA+.08), (b-.026, -61.26)], along(flat(z), 1), dz=.90, top=1.20)
    x0, x1 = x0+.02, x1-.02
    for x in (x0+.03, x1-.03):
        P.box(SHAFT, x-.03, x+.03, -60.86, -60.80, z, 11.40)
        P.box(SHAFT, x-.03, x+.03, FASCIA+.03, -60.861, 11.32, 11.40)
        for i in range(4):
            P.box(K.PALE, x-.012, x+.012, FASCIA+.03, -60.865, 10.72+.15*i, 10.81+.15*i)
    P.box(K.PALE, x0-.06, x1+.06, FASCIA+.03, -60.70, 11.4005, 11.46)
    make(P, 'CC_电梯_食堂西北_三层门口与雨棚', '场地_食堂电梯', (7.85, -61.6, 9.8), '玻璃左边 36.3 至 37.0 的一片横条由视频看到；停 34.60 走道是用户说明', '雨棚伸出多少、立柱和花槽断开的宽度为推定', f'{RUN}；{USER}', '新建')
    log['三层立杆'] = k


# ---------------------------------------------------------------- 食堂楼体里的场地
INNER = (64.66, 74.25, -128.05, -60.93)                       # 外墙厚度中间的线


def grab(names):
    B, W0, L0 = {}, {}, {}
    for n in names:
        o = bpy.data.objects[n]
        b = bmesh.new()
        b.from_mesh(o.data)
        k = b.verts.layers.int.new('原点')
        for i, v in enumerate(b.verts):
            v[k] = i+1
        W0[n] = [v.co.copy() for v in b.verts]
        b.transform(I@o.matrix_world)
        L0[n] = [v.co.copy() for v in b.verts]
        B[n] = b
    return B, W0, L0


def put(n, b, W0, L0, why):
    """写回网格；没动过的点换回原坐标，免得来回换算的舍入让接缝错开。"""
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    o = bpy.data.objects[n]
    k = b.verts.layers.int['原点']
    back = {v: W0[n][v[k]-1] for v in b.verts if v[k] and (v.co-L0[n][v[k]-1]).length < 1e-7}
    b.transform(o.matrix_world.inverted()@M)
    for v, c in back.items():
        v.co = c
    b.verts.layers.int.remove(k)
    b.to_mesh(o.data)
    b.free()
    o.data.update()
    o['全校版本'], o[REVIEW] = VERSION, why


def slice_(b, faces, co, no):
    fs = faces()
    bmesh.ops.bisect_plane(b, geom=fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts}), dist=1e-6, plane_co=co, plane_no=no)


def hollow(log):
    """0.5.0 里东墙以内约 0.8 m 和后勤楼梯间还留着外面的坡地，一层做了室内以后会露出来。沿墙厚切开，墙内降到 25.60。"""
    x0, x1, y0, y1 = INNER
    touch = lambda f: (lambda X, Y: min(X) < x1-EPS and max(X) > x0+EPS and min(Y) < y1-EPS and max(Y) > y0+EPS)([v.co.x for v in f.verts], [v.co.y for v in f.verts])
    inside = lambda f: (lambda m: x0+EPS < m.x < x1-EPS and y0+EPS < m.y < y1-EPS)(f.calc_center_median())
    names = [o.name for g in C5.GROUNDS for o in bpy.data.collections[g].objects if o.type == 'MESH']
    B, W0, L0 = grab(names)
    done = []
    for n, b in B.items():
        if '楼下地面' in n or not any(touch(f) and max(v.co.z for v in f.verts) > .02 for f in b.faces):
            continue
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
            slice_(b, lambda: [f for f in b.faces if touch(f)], co, no)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3 and touch(f)])
        core = [f for f in b.faces if inside(f) and max(v.co.z for v in f.verts) > .02]
        if not core:
            continue
        done.append(n)
        bmesh.ops.delete(b, geom=[f for f in core if abs(f.normal.z) < .05], context='FACES')
        core = [f for f in b.faces if inside(f)]
        if not core:
            continue
        rim = [e for e in {e for f in core for e in f.edges} if len(e.link_faces) == 2 and sum(inside(f) for f in e.link_faces) == 1]
        ends = [tuple(v.co.copy() for v in e.verts) for e in rim]
        bmesh.ops.split_edges(b, edges=rim)
        core = [f for f in b.faces if inside(f)]
        mat = core[0].material_index
        for v in {v for f in core for v in f.verts}:
            v.co.z = 0.
        for p, q in ends:
            ring = [Vector((p.x, p.y, 0)), Vector((q.x, q.y, 0)), q, p]
            ring = [r for i, r in enumerate(ring) if all((r-s).length > 1e-4 for s in ring[:i])]
            if len(ring) < 3:
                continue
            f = b.faces.new([b.verts.new(r) for r in ring])
            f.material_index = mat
            f.normal_update()
            if (Vector(((x0+x1)/2, (y0+y1)/2, 0))-f.calc_center_median()).dot(f.normal) < 0:
                f.normal_flip()
        C5.clean(b, [v for v in b.verts if x0-.01 < v.co.x < x1+.01 and y0-.01 < v.co.y < y1+.01])
    log['食堂楼体里压平'] = done
    dots = C5.weld(B, done)
    log['楼体边补点'] = dots
    for n, b in B.items():
        if n in done or n in dots:
            put(n, b, W0, L0, '食堂东墙以内的部分降到 25.60' if n in done else '只在边上加点')
        else:
            b.free()
    for c in bpy.data.collections:                            # STREAM 的核图线不带场地的平移和转角，正好落在食堂一层。只隐藏集合，对象不动
        if c.name.startswith('ST_') and c.name.endswith('_核图_外缘'):
            assert all('图示_外缘剖切线' in o.name for o in c.all_objects), c.name
            c.hide_render = c.hide_viewport = True
            log.setdefault('隐藏的核图线', []).append(c.name)


# ---------------------------------------------------------------- 红色楼梯脚下
PIT = (14.90, 18.15, -193.40)                                 # 坡地里挖平到球场标高：x0, x1, 南边 y


def pit(log):
    """坡地在楼梯脚下切开压平；球场边的矮挡墙去掉这一段。"""
    names = '场地_西区_坡地', '场地_操场_挡墙', '场地_操场_跑道与红色塑胶', '场地_西区_25_60地面'
    B, W0, L0 = grab(names)
    x0, x1, ys = PIT
    b = B[names[0]]
    near = lambda: [f for f in b.faces if min(v.co.x for v in f.verts) < x1+EPS and max(v.co.x for v in f.verts) > x0-EPS and max(v.co.y for v in f.verts) > ys-EPS and min(v.co.y for v in f.verts) < -186 and max(v.co.y for v in f.verts) < -180]
    for co, no in (((x1, 0, 0), (1, 0, 0)), ((0, ys, 0), (0, 1, 0))):
        fs = near()
        geom = fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(b, geom=geom, dist=1e-6, plane_co=co, plane_no=no)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3 and f.calc_center_median().y < -186 and 14 < f.calc_center_median().x < 26])
    inside = lambda f: (lambda m: x0-EPS < m.x < x1 and ys < m.y < -187)(f.calc_center_median())
    core = [f for f in b.faces if inside(f)]
    assert core
    rim = [e for e in {e for f in core for e in f.edges} if len(e.link_faces) == 2 and sum(inside(f) for f in e.link_faces) == 1]
    ends = [tuple(v.co.copy() for v in e.verts) for e in rim]
    bmesh.ops.split_edges(b, edges=rim)
    core = [f for f in b.faces if f.is_valid and inside(f) and f.normal.z > .1]
    mat = core[0].material_index
    for v in {v for f in core for v in f.verts}:
        v.co.z = 0.
    for p, q in ends:                                         # 四周的立面，朝坑里
        ring = [Vector((p.x, p.y, 0)), Vector((q.x, q.y, 0)), q, p]
        ring = [r for i, r in enumerate(ring) if all((r-s).length > 1e-5 for s in ring[:i])]
        if len(ring) < 3:
            continue
        f = b.faces.new([b.verts.new(r) for r in ring])
        f.material_index = mat
        f.normal_update()
        c = Vector(((x0+x1)/2, (ys-189)/2, 0))
        if (c-f.calc_center_median()).dot(f.normal) < 0:
            f.normal_flip()
    C5.clean(b, [v for v in b.verts if x0-.01 < v.co.x < x1+.01 and ys-.01 < v.co.y < -187])
    log['挖平的面'] = len(core)
    w = B[names[1]]
    fs = [f for f in w.faces if all(abs(v.co.x-x0) < EPS for v in f.verts) and max(v.co.y for v in f.verts) > ys and min(v.co.y for v in f.verts) > -194]
    bmesh.ops.bisect_plane(w, geom=fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts}), dist=1e-6, plane_co=(0, ys, 0), plane_no=(0, 1, 0))
    dead = [f for f in w.faces if all(abs(v.co.x-x0) < EPS for v in f.verts) and ys < f.calc_center_median().y < -189]
    log['去掉的矮挡墙'] = len(dead)
    bmesh.ops.delete(w, geom=dead, context='FACES')
    log['补的接点'] = C5.weld(B, list(names[:2]))
    e = next(e for e in B[names[2]].edges if len(e.link_faces) == 1 and all(abs(v.co.x-x0) < EPS and abs(v.co.z) < EPS for v in e.verts) and min(v.co.y for v in e.verts) < ys-EPS and max(v.co.y for v in e.verts) > ys+EPS)
    p, q = e.verts[0].co.y, e.verts[1].co.y                   # weld 只管 y > -193，这一点单独补
    bmesh.utils.edge_split(e, e.verts[0], (ys-p)/(q-p))[1].co = (x0, ys, 0)
    log['补的接点'][names[2]] = 1
    for n, b in B.items():
        if n in names[2:] and n not in log['补的接点']:
            b.free()
            continue
        put(n, b, W0, L0, '红色楼梯脚下挖平到 25.60；食堂东墙以内的部分降到 25.60' if n == names[0] else '红色楼梯脚下的一段去掉' if n == names[1] else '只在边上加点')


def foot(log):
    pit(log)
    q = R.PLATFORM
    (x0, x1), (y0, y1) = q['x'], q['y']
    zt, k, t = q['top'], q['steps'], q['tread']
    P = Build()
    P.box(K.STONE, x0+t*(k-1), x1, y0, y1, -.05, zt)
    for i in range(k-1):
        P.box(K.STONE, x0+t*i, x0+t*(i+1)-.0005, y0, y1-.45, -.05, zt/k*(i+1))
    P.prism(K.STONE, [(14.92, y1-.0005), (16.245, y1-.0005), (16.245, -189.2), (15.06, -189.2), (15.06, -189.70), (14.92, -189.70)], -.03, .015)      # 楼梯边的浅色收边
    line = chain([(14.90, .56), (18.03, .84)])                # 南边的石材收边，挡住坡地
    P.slab(K.STONE, [(14.93, y0-.11), (18.03, y0-.11), (18.03, y0-.002), (14.93, y0-.002)], -.05, lambda x, y: line(x)+.05)
    make(P, 'CC_红色楼梯_石台', '场地_食堂周边', (16.5, -192, .2), '楼梯落在一块浅色石台上，西边三小级下到球场，照片清楚', '石台大小由正面照反算，误差约 0.4 m', FRONT, '新建')
    bed = chain([(-193.00, 1.74), (-183.33, 1.891)])
    P = Build()                                               # 毛石挡墙
    yb = -191.00
    P.box(SLATE, 18.03, 18.28, -193.25, yb, -.05, 1.78)
    P.box(K.STONE, 18.00, 18.31, -193.28, yb, 1.7801, 1.84)
    P.box(SLATE, 18.2801, 20.48, -193.25, -193.00, .30, 1.78)
    P.box(K.STONE, 18.3101, 20.51, -193.28, -192.97, 1.7801, 1.84)
    P.box(SLATE, 20.23, 20.48, -192.9999, -191.95, .30, 1.78)
    P.box(K.STONE, 20.20, 20.51, -192.9699, -191.95, 1.7801, 1.84)
    P.slab(SLATE, [(18.012, yb+.0005), (18.058, yb+.0005), (18.058, -183.36), (18.012, -183.36)], -.05, lambda x, y: bed(y)+.03)
    make(P, 'CC_红色楼梯_毛石挡墙', '场地_食堂周边', (19, -191, 1), '楼梯南边一道深灰毛石挡墙，浅色压顶，照片清楚；高 1.8 m 由正面照反算', '往东的转折和长度看不全，为推定；再往南的一段矮墙没有做', FRONT, '新建')
    o = bpy.data.objects['场地_训练馆西南_土坡补块']
    grass = o.data.materials[0].name
    me = o.data
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    P = Build()
    P.slab(grass, [(18.06, -190.9995), (19.70, -190.9995), (19.70, -183.33), (18.06, -183.33)], -.05, lambda x, y: bed(y))
    P.slab(grass, [(18.2805, -192.9995), (20.2295, -192.9995), (20.2295, -191.00), (18.2805, -191.00)], .30, lambda x, y: bed(y))
    low = chain([(-190.86, .80), (-190., .86), (-184., 1.74), (-183.42, 1.82)])
    m = [-190.9995, -189.0, -187.0, -185.0, -183.42]
    for a, b in zip(m, m[1:]):                                # 往东放坡，接训练馆南端的草坡
        for tri in (((19.7005, a), (22.4, a), (22.4, b)), ((19.7005, a), (22.4, b), (19.7005, b))):
            f = lambda x, y: bed(y)+(low(y)-.02-bed(y))*(x-19.7)/2.7
            P.slab(grass, tri, .30, f)
    make(P, '场地_训练馆西南_土坡补块', '场地_食堂周边', (18.9, -187, .7), '照片里楼梯东边是一片花坛，与训练馆窗下齐平', '土面标高由挡墙高度推得，黄花和灌木按规则没有建', FRONT, '斜坡改成花坛，南端加一段')


def pending():
    with (ROOT/'previews/Campus_0_5_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    by['G44'][1:] = ['训练馆南端的土坡和矮墙', '28', '-187', '2026-05 正面照看清了楼梯旁的毛石挡墙和花坛；挡墙往东的转折、再往南的矮墙看不全', '挡墙高 1.8 m，花坛土面 27.3 至 27.5，往东放坡；南边矮墙没有做', '从南环路往北拍的近照']
    by['G46'][1:] = ['走道南端的红色楼梯', '17', '-189', '样式和分格由 2026-05 正面照定；反算尺寸比图上标高大约 9%，已收回', '上段 14 级、下段 4 级，水平误差约 0.4 m；冲孔网孔型沿用 STREAM', '楼梯侧面照片，或量一下平台长度']
    n = len(rows)
    rows += [[f'G{47+i}', *r] for i, r in enumerate([
        ['食堂西北角电梯的进深', '7.8', '-63.3', '只有一条视频拍到，东西向再往东被灯杆挡住；2 m 以下被树挡住', '3.2 × 2.06 m；东面、北面和底部为推定', '从 STREAM 或食堂西门拍的电梯照片'],
        ['电梯二层怎么接平台', '8.8', '-60.6', '用户说停二层，照片里被树挡住', '做了 5.2 × 3.2 m 的小平台，接 29.60 平台', '二层门口照片'],
        ['电梯三层门口', '7.8', '-61.6', '看得到一片横条雨棚', '花槽断开 2.7 m，雨棚伸出约 1.5 m，为推定', '34.60 走道上的照片'],
        ['楼梯南边的矮墙和石板路', '17', '-195', '正面照里挡墙南边还有一段矮墙，路边有灌木', '没有做，仍是接南环路的坡地', '从球场东南角往东拍的照片']])]
    assert '47' not in {r[0][1:] for r in rows[:n]}
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    global CANTEEN
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    if len(args) > 1:
        CANTEEN = Path(args[1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    canteen(log)
    materials()
    lift(log)
    hollow(log)
    foot(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['食堂体育馆版本'] = VERSION, '0.2.0'
    s['范围'] = s['范围'].replace('食堂体育馆 0.1.0（外观、屋面、西侧走道，室内未做）', '食堂体育馆 0.2.0（外观、屋面、西侧走道、一二层餐厅室内和楼梯）、食堂西北角电梯')
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
