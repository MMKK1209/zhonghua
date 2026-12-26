"""全校 0.5.0：从 0.4.2 放入食堂体育馆 0.1.0，按现状重做主席台，接上食堂前走道。STREAM V6.9.4、行政楼 0.2.1、教学楼 0.2.4 不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_5_0.py [-- 输出.blend]

地面：食堂和训练馆的预留块（顶 25.75）压平到 25.60，训练馆南端凹廊下面做成接南环路的土坡；
西北台阶、主席台大台阶也压平到 25.60，台阶改由食堂单体按平面做，主席台改成 2024-12 以后的矮台。
主席台的平面由航拍 dy09、dy03 反算（机位见 photo_field_0_4_1.py），样式按 2024-12-15 的照片。用户 2026-12-26 同意。
"""
import csv
import json
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import stream_v6_9_3 as S
from admin_0_1_0 import along, flat, guard
from campus_0_3_0 import I, M, MODEL, ROOT, merge_materials
from stream_v6_9_2 import Build, cuts
from stream_v6_9_3 import chain

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_4_2.blend', MODEL/'Zhonghua_Yuhua_0_5_0.blend'
CANTEEN = MODEL/'Canteen_0_1_0.blend'
PREV = ROOT/'previews/Campus_0_5_0'
VERSION, REVIEW = '0.5.0', '全校 0.5.0 复核'
SITE = '总平面 zhzx_yuhua_site_0d.jpg'
DRONE = '抖音“跑操比赛进行中” references/操场/dy03、dy09（2024-12-18）'
PHOTO = 'references/A56A320A….png（2024-12-15）；操场/cc05（2025-11）'
STEPS = {'场地_西区_食堂西北台阶下地面': '场地_西区_食堂西北台阶_', '场地_西区_主席台下地面': '场地_西区_主席台'}
PADS = {'预留_食堂体育馆': '场地_西区_食堂楼下地面', '预留_训练馆': '场地_西区_训练馆楼下地面'}
GROUNDS = ('场地_地面', '场地_挡墙', '场地_台阶', '场地_各楼预留位置')
EDGE = (19.7, -191.0), (73.3, -165.0)                          # 训练馆预留块的南边
EPS = 1e-3


def note(o, basis, sure, todo, what):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


# ---------------------------------------------------------------- 地面
def clean(b, verts=None):
    """压平以后去掉零面积的面和重点。只处理给定的点和它们所在的面，不碰别处的零碎面。"""
    vs = set(verts if verts is not None else b.verts)
    keys = {(round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)) for v in vs}
    vs |= {v for v in b.verts if (round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)) in keys}
    fs = {f for v in vs for f in v.link_faces}
    bmesh.ops.remove_doubles(b, verts=list(vs), dist=2e-4)
    bmesh.ops.delete(b, geom=[f for f in fs if f.is_valid and f.calc_area() < 1e-6], context='FACES')
    bmesh.ops.delete(b, geom=[e for e in b.edges if not e.link_faces], context='EDGES')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    b.normal_update()


def weld(B, core):
    """core 是压平过的对象。它们的开口边上若有别的网格的点，在该处断开；别的网格只在碰到 core 的点时断开。"""
    box = lambda c: -16 < c.x < 80 and -193 < c.y < -52
    grab = lambda names: list({(round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)): v.co.copy() for k in names for v in B[k].verts if box(v.co) and any(len(e.link_faces) == 1 for e in v.link_edges)}.values())
    import numpy as np
    n = {}
    for name in [*core, *sorted(set(B)-set(core))]:
        b = B[name]
        P = grab(B if name in core else core)
        A = np.array([p[:] for p in P])
        todo = [e for e in b.edges if len(e.link_faces) == 1 and (box(e.verts[0].co) or box(e.verts[1].co))]
        while todo:
            e = todo.pop()
            a, d = e.verts[0].co.copy(), e.verts[1].co-e.verts[0].co
            L = d.length
            if L < 1e-3:
                continue
            t = (A-np.array(a))@np.array(d)/L/L
            off = np.linalg.norm(A-np.array(a)-t[:, None]*np.array(d), axis=1)
            hit = np.nonzero((off < 3e-4) & (t*L > 5e-4) & ((1-t)*L > 5e-4))[0]
            if len(hit):
                k = hit[np.argmin(abs(t[hit]-.5))]
                e2, v = bmesh.utils.edge_split(e, e.verts[0], float(t[k]))
                v.co = P[k]
                todo += [e, e2]
                n[name] = n.get(name, 0)+1
    return n


def ground(log):
    obs = {o.name: o for g in GROUNDS for o in bpy.data.collections[g].objects if o.type == 'MESH'}
    B, L0, W0 = {}, {}, {}                                    # 没动过的点最后换回原坐标，来回换算的舍入会让接缝对不齐
    for n, o in obs.items():
        b = bmesh.new()
        b.from_mesh(o.data)
        k = b.verts.layers.int.new('原点')
        for i, v in enumerate(b.verts):
            v[k] = i+1
        W0[n] = [v.co.copy() for v in b.verts]
        b.transform(I@o.matrix_world)
        L0[n] = [v.co.copy() for v in b.verts]
        if any(-15 < v.co.x < 85 and -195 < v.co.y < -52 for v in b.verts):
            B[n] = b
        else:
            b.free()
    touched = set()
    # 1. 台阶压平，按处合并
    for new, prefix in STEPS.items():
        parts = sorted(n for n in B if n.startswith(prefix))
        assert parts, prefix
        base = parts[0]
        for n in parts[1:]:
            tmp = bpy.data.meshes.new('tmp')
            B[n].to_mesh(tmp)
            B[base].from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
        for v in B[base].verts:
            v.co.z = 0.
        clean(B[base])
        for f in B[base].faces:
            if f.normal.z < 0:
                f.normal_flip()
            f.material_index = 0
        o = obs[base]
        like = obs['场地_操场_铺装' if '主席台' in new else '场地_西区_食堂前底层']
        mat = like.data.materials[like.data.polygons[0].material_index]
        for n in parts[1:]:
            B.pop(n).free()
            me = obs[n].data
            bpy.data.objects.remove(obs[n])
            bpy.data.meshes.remove(me)
        o.name, o.data.name = new, 'ME_'+new
        o.data.materials.clear()
        o.data.materials.append(mat)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        bpy.data.collections['场地_地面'].objects.link(o)
        B[new], obs[new] = B.pop(base), o
        note(o, SITE, '25.60 有图', '无', f'原来 {len(parts)} 段台阶压平，台阶改由构件做')
        touched.add(new)
        log.setdefault('压平的台阶', {})[new] = parts
    # 旧的后勤台阶比平面偏西 1.1 m，会伸进东墙，压平到路面，改由食堂单体做
    road = chain([(-125.0, 2.85), (-94.0, 3.0)])
    for n in ('场地_西区_食堂后勤台阶', '场地_西区_食堂后勤台阶_顶'):
        b = B[n]
        for v in b.verts:
            v.co.z = 0.
        clean(b)
        if any(v.co.x < 73.3-EPS for v in b.verts) and any(v.co.x > 73.3+EPS for v in b.verts):      # 在预留块东边 x = 73.3 分成高低两块，中间补立面
            bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], dist=1e-5, plane_co=(73.3, 0, 0), plane_no=(1, 0, 0))
            line = [e for e in b.edges if all(abs(v.co.x-73.3) < EPS for v in e.verts) and len(e.link_faces) == 2]
            ends = [tuple(sorted((v.co.y for v in e.verts))) for e in line]
            bmesh.ops.split_edges(b, edges=line)
        else:
            ends = []
        for v in b.verts:
            if v.link_faces and v.link_faces[0].calc_center_median().x > 73.3:
                v.co.z = road(v.co.y)
        for y0, y1 in ends:
            at = lambda y, up: next(v for v in b.verts if abs(v.co.x-73.3) < EPS and abs(v.co.y-y) < EPS and (v.co.z > 1) == up)
            b.faces.new([at(y1, False), at(y0, False), at(y0, True), at(y1, True)])
        b.normal_update()
        for f in b.faces:
            if f.normal.z < -.1 or abs(f.normal.z) < .1 and f.normal.x > 0:
                f.normal_flip()
        touched.add(n)
        obs[n][REVIEW], obs[n]['全校版本'] = '台阶压平到路面，改由食堂单体按平面做在东墙外', VERSION
    # 2. 预留块降到 25.60，四周立面的脚跟着降
    n = 0
    for name, b in B.items():
        hit = [v for v in b.verts if abs(v.co.z-.15) < .0008 and 17 < v.co.x < 77.5 and -191.5 < v.co.y < -60.5]
        for v in hit:
            v.co.z = 0.
        if hit:
            clean(b, hit)
            touched.add(name)
            n += len(hit)
    log['降到 25.60 的点'] = n
    # 3. 训练馆南端：凹廊下的土坡
    (ax, ay), (bx, by) = EDGE
    on = lambda p: abs((p.x-ax)*(by-ay)-(p.y-ay)*(bx-ax))/hypot(bx-ax, by-ay) < 3e-3 and ax-EPS < p.x < bx+EPS
    pad = B['预留_训练馆']
    loop, e0 = [], next(e for e in pad.edges if len(e.link_faces) == 1)
    v = e0.verts[0]
    prev = None
    while True:                                               # 边界走一圈
        loop.append(v.co.copy())
        nxt = next(e for e in v.link_edges if len(e.link_faces) == 1 and e is not prev)
        prev, v = nxt, nxt.other_vert(v)
        if (v.co-loop[0]).length < 1e-6:
            break
    z_road = {}
    for name, b in B.items():
        if name == '预留_训练馆' or '训练馆东台阶' in name:
            continue
        for q in b.verts:
            if on(q.co):
                k = round(q.co.x, 3)
                z_road[k] = max(z_road.get(k, -9), q.co.z)
    south = sorted((p for p in loop if on(p)), key=lambda p: p.x)
    zs = {round(p.x, 3): z_road.get(round(p.x, 3), 2.70) for p in south}
    k1 = next(p for p in south if p.x > 37)                   # 斜墙后面，看不见
    k2 = [p for p in south if p.x < 64.4][-1]
    west = Vector((ax, -183.25, 0))
    log['土坡'] = dict(西段到=round(k1.x, 2), 东段从=round(k2.x, 2), 南边标高=[round(zs[round(p.x, 3)], 2) for p in (south[0], k1, k2, south[-1])])
    pts, seg, zone_w, zone_e = [], [], [], []

    def vid(x, y):
        for i, q in enumerate(pts):
            if abs(q[0]-x) < 1e-3 and abs(q[1]-y) < 1e-3:
                return i
        pts.append((x, y))
        return len(pts)-1
    ring = []
    for p, q in zip(loop, loop[1:]+loop[:1]):
        ring.append((p.x, p.y))
        if abs(p.x-ax) < EPS and abs(q.x-ax) < EPS and min(p.y, q.y) < west.y < max(p.y, q.y):
            ring.append((west.x, west.y))
    seg = [(vid(*p), vid(*q)) for p, q in zip(ring, ring[1:]+ring[:1])]
    la = [(west.x, west.y), (35.0, -183.25), (k1.x, k1.y)]
    lb = [(k2.x, k2.y), (65.2, -166.05), (south[-1].x, south[-1].y)]
    for L in (la, lb):
        seg += [(vid(*p), vid(*q)) for p, q in zip(L, L[1:])]
    v2, _, tri, src, *_ = delaunay_2d_cdt([Vector(p) for p in pts], seg, [], 1, 1e-5)
    from campus_0_4_0 import inside
    import numpy as np
    pw = la+[(p.x, p.y) for p in reversed(south) if p.x < k1.x-EPS]+[(ax, p.y) for p in sorted((q for q in loop if abs(q.x-ax) < EPS and ay+EPS < q.y < west.y-EPS), key=lambda q: q.y)]
    pe = lb[:2]+[(p.x, p.y) for p in reversed(south) if p.x > k2.x+EPS]
    out = bmesh.new()
    cache = {}

    def vert(x, y, z):
        k = round(x, 4), round(y, 4), round(z, 4)
        if k not in cache:
            cache[k] = out.verts.new((x, y, z))
        return cache[k]

    def height(x, y):
        k = next((z for q, z in zs.items() if abs(q-x) < 2e-3 and on(Vector((x, y, 0)))), None)
        if k is not None:
            return k
        if abs(x-ax) < EPS:
            return zs[round(south[0].x, 3)]+(1.90-zs[round(south[0].x, 3)])*(y-ay)/(west.y-ay)
        return 1.90 if x < 50 else 2.55
    z_out = {round(q.co.y, 3): q.co.z for name in ('场地_西区_25_60地面', '场地_西区_坡地') for q in B[name].verts if abs(q.co.x-ax) < EPS and ay-EPS < q.co.y < west.y}
    walls = {}
    exact = {i: pts[s[0]] for i, s in enumerate(src) if s}
    P2 = [exact.get(i, tuple(p)) for i, p in enumerate(v2)]
    for t in tri:
        a, b, c = [P2[i] for i in t]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) < 0:
            t = t[::-1]
        g = np.mean([P2[i] for i in t], axis=0)[None]
        slope = bool(inside(g, pw)[0] or inside(g, pe)[0])
        zz = [height(*P2[i]) if slope else 0. for i in t]
        f = out.faces.new([vert(*P2[i], z) for i, z in zip(t, zz)])
        f.material_index = 2 if slope else 0
        for i in range(3):
            p, q = t[i], t[(i+1) % 3]
            walls.setdefault((min(p, q), max(p, q)), []).append((p, q, zz[i], zz[(i+1) % 3]))
    for w in walls.values():                                  # 高低两侧之间、西边与球场地面之间的立面
        p, q, zp, zq = max(w, key=lambda s: s[2]+s[3])
        lo = [min(s[2] if s[0] == p else s[3] for s in w), min(s[3] if s[1] == q else s[2] for s in w)]
        if len(w) == 1:
            if not (abs(P2[p][0]-ax) < EPS and abs(P2[q][0]-ax) < EPS):
                continue
            lo = [z_out.get(round(P2[i][1], 3), 0.) for i in (p, q)]
        r = [vert(*P2[q], zq), vert(*P2[p], zp)]
        if abs(zp-lo[0]) > EPS:
            r.append(vert(*P2[p], lo[0]))
        if abs(zq-lo[1]) > EPS:
            r.append(vert(*P2[q], lo[1]))
        if len(r) > 2:
            out.faces.new(r).material_index = 1
    bmesh.ops.triangulate(out, faces=[f for f in out.faces if len(f.verts) > 4])
    out.normal_update()
    pad.free()
    B['预留_训练馆'] = out
    touched.add('预留_训练馆')
    gone = 0
    for name, b in B.items():                                 # 接上以后，南边原来的挡土立面去掉
        if name == '预留_训练馆':
            continue
        fs = [f for f in b.faces if abs(f.normal.z) < .1 and all(on(q.co) for q in f.verts) and (f.calc_center_median().x < k1.x or f.calc_center_median().x > k2.x)]
        fs += [f for f in b.faces if abs(f.normal.z) < .1 and all(abs(q.co.x-ax) < EPS and ay-EPS < q.co.y < west.y for q in f.verts)]
        if fs:
            bmesh.ops.delete(b, geom=fs, context='FACES')
            touched.add(name)
            gone += len(fs)
        for e in list(b.edges):                               # 西边新加的点
            p, q = e.verts[0].co, e.verts[1].co
            if abs(p.x-ax) < EPS and abs(q.x-ax) < EPS and abs(p.z) < EPS and abs(q.z) < EPS and min(p.y, q.y)+EPS < west.y < max(p.y, q.y)-EPS:
                t = (west.y-p.y)/(q.y-p.y)
                bmesh.utils.edge_split(e, e.verts[0], t)[1].co = west
                touched.add(name)
    log['去掉的立面'] = gone
    slab = obs['场地_西区_食堂前底层'].data
    slab = slab.materials[slab.polygons[0].material_index]
    grass = obs['场地_西区_坡地'].data
    grass = grass.materials[grass.polygons[0].material_index]
    wall = bpy.data.materials['场地_立面']
    for old, new in PADS.items():
        o = obs[old]
        if old == '预留_食堂体育馆':
            for f in B[old].faces:
                f.material_index = 0
        o.data.materials.clear()
        for m in (slab, wall, grass):
            o.data.materials.append(m)
        o.name, o.data.name = new, 'ME_'+new
        for c in list(o.users_collection):
            c.objects.unlink(o)
        bpy.data.collections['场地_地面'].objects.link(o)
        for k in ('首层±0.00', '总高H', '层数'):
            if k in o.keys():
                del o[k]
        o['绝对标高'] = '25.600'
        note(o, SITE+'；食堂体育馆二层平面', '25.60 按西侧地面' if '食堂' in new else '南边接南环路，标高有图；凹廊下的坡由南面全景估读', '无' if '食堂' in new else '坡顶 27.50 为推定，边上的矮墙和绿化未建', '预留位置换成楼下地面')
    log['补的接点'] = weld(B, [*STEPS, *PADS, '场地_西区_食堂后勤台阶', '场地_西区_食堂后勤台阶_顶'])
    touched |= set(log['补的接点'])
    for n in sorted(touched):
        o = obs[n]
        b = B[n]
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        k = b.verts.layers.int.get('原点')
        back = {}
        if k is not None and n in L0 and n not in STEPS:
            back = {v: W0[n][v[k]-1] for v in b.verts if v[k] and (v.co-L0[n][v[k]-1]).length < 1e-7}
        b.transform(o.matrix_world.inverted()@M)
        for v, c in back.items():
            v.co = c
        if k is not None:
            b.verts.layers.int.remove(k)
        if not b.faces:
            me = o.data
            log.setdefault('地面移除', []).append(o.name)
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
            continue
        uv = bool(o.data.uv_layers)
        b.to_mesh(o.data)
        o.data.update()
        if REVIEW not in o.keys():
            o[REVIEW] = '接食堂处修边'
            o['全校版本'] = VERSION
        if uv or o.name in (*STEPS, *PADS.values()):
            u = o.data.uv_layers.get('UVMap') or o.data.uv_layers.new(name='UVMap')
            if o.name in (*STEPS, *PADS.values()):
                for p in o.data.polygons:
                    k = max(range(3), key=lambda i: abs(p.normal[i]))
                    a, c = ((1, 2), (0, 2), (0, 1))[k]
                    for i in p.loop_indices:
                        w = o.data.vertices[o.data.loops[i].vertex_index].co
                        u.data[i].uv = w[a], w[c]
    log['改动的地面'] = sorted(obs[n].name for n in touched if n in obs and n not in log.get('地面移除', []))
    for b in B.values():
        b.free()


# ---------------------------------------------------------------- 食堂单体
def canteen(log):
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(CANTEEN), link=False) as (src, dst):
        dst.collections = ['食堂体育馆']
    top = dst.collections[0]
    assert top.name == '食堂体育馆'
    bpy.context.scene.collection.children.link(top)
    log['食堂'] = dict(对象=len(top.all_objects), 并回材质=merge_materials(top.all_objects, have))


def make(P, name, col, origin, sure, todo, basis, what):
    K.COLL[col] = bpy.data.collections[col]
    n = name[3:] if name.startswith(('CC_', 'SG_')) else name[3:]
    o = K.make(P, name, col, origin, sure, todo, basis)
    del o['版本']
    o.data.name = 'ME_'+n
    note(o, basis, sure, todo, what)
    return o


# ---------------------------------------------------------------- 食堂前走道
def deck(log):
    WHITE, STONE, SOIL, GRANITE = K.WHITE, K.STONE, K.SOIL, K.GRANITE
    col = '场地_食堂前走道'
    o = bpy.data.objects['场地_食堂前走道_柱']                    # 南排柱从 x = 20.9 起由食堂的外墙和柱代替
    b = bmesh.new()
    b.from_mesh(o.data)
    b.transform(I@o.matrix_world)
    left, n = set(b.verts), 0
    while left:
        stack, part = [left.pop()], set()
        while stack:
            v = stack.pop()
            part.add(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    stack.append(w)
        x, y = [sum(v.co[i] for v in part)/len(part) for i in (0, 1)]
        if x > 20.5 and y < -60:
            bmesh.ops.delete(b, geom=list(part), context='VERTS')
            n += 1
    b.transform(o.matrix_world.inverted()@M)
    b.to_mesh(o.data)
    b.free()
    o.data.update()
    o['全校版本'], o[REVIEW], o['未核实'] = VERSION, '南排 x = 20.98 以东的七根柱由食堂的外墙和门廊柱代替', '断面 0.60 m 按平面'
    log['去掉的柱'] = n
    name = '场地_食堂前_西侧平台栏杆'
    old = bpy.data.objects[name]
    me = old.data
    bpy.data.objects.remove(old)
    bpy.data.meshes.remove(me)
    P = Build()
    f = along(flat(4.0), 0)
    k = guard(P, [(11.42, -53.37), (11.42, -60.84)], f, dz=0, top=1.20)
    make(P, name, col, (11.4, -57, 4.6), '位置按实景', '立杆间距为推定', '场地的高差 references/微信图片_20261224174535_89_16.jpg', '南面改接台阶和走道，只留西边一段')
    log['平台栏杆'] = k
    # 走道南侧接到食堂外墙，东端到天桥
    P = Build()
    TOP, CS = 9.0, -62.20
    x0, x1 = 17.20, K.C.XU-.012
    S.wall(P, 'x', CS, 1, x0, x1, flat(TOP))
    P.box(STONE, x0, x1, CS+1-S.KERB, CS+1, TOP-.06, TOP+S.CURB)
    P.box(SOIL, x0, x1, CS+S.WALL, CS+1-S.KERB, TOP-.30, TOP+S.EARTH)
    P.box(WHITE, x0+.001, x1, CS+S.WALL, -60.902, TOP-.54, TOP-.31)
    P.box(K.SEAM, x0+.001, x1, CS+1.001, -60.902, TOP-.30, TOP-.031)
    P.tiles(GRANITE, [(x0+.002, CS+1.002), (x1, CS+1.002), (x1, -60.902), (x0+.002, -60.902)], (0, -53.35), (1, 0), 1.2, .6, TOP-.03, TOP, .004)
    a, c = K.XE+.032, 77.82
    S.wall(P, 'x', -61.122, 1, a, c, flat(TOP))
    make(P, '场地_食堂前走道_南侧接食堂', col, (30, -61.5, 9), '走道标高 34.60；食堂外墙线按平面', '东端一段的挡板按航拍里天桥的样子，尺寸沿用走道', '食堂体育馆二层平面；东北角航拍 references/微信图片_20261224174539_92_16.jpg', '补上走道南侧两处缺口')
    P = Build()
    k = guard(P, [(17.165, CS+1-S.KERB/2), (x1-.03, CS+1-S.KERB/2)], along(flat(TOP), 0))
    make(P, '场地_食堂前走道_南侧接食堂栏杆', col, (18, -61.2, 10), '接现有栏杆', '立杆间距为推定', '食堂体育馆二层平面', '补上走道南侧的缺口')
    log['补的立杆'] = k


def side(log):
    """食堂东侧坡道、下沉院临空边的栏杆；训练馆西南角的土坡补块。"""
    c = bpy.data.collections.new('场地_食堂周边')
    bpy.data.collections['场地_食堂前走道'].name                  # 与走道同级
    parent = next(q for q in bpy.data.collections if '场地_食堂前走道' in q.children) if any('场地_食堂前走道' in q.children for q in bpy.data.collections) else bpy.context.scene.collection
    parent.children.link(c)
    road = chain([(-125.0, 2.85), (-94.0, 3.0), (-66.0, 3.7)])
    P = Build()
    x = 78.92
    n = guard(P, [(x, -66.3), (x, -105.9)], along(road, 1), dz=0, top=1.10)
    n += guard(P, [(x, -106.0), (x, -112.9)], along(road, 1), dz=0, top=1.10)
    n += guard(P, [(75.2, -113.12), (77.3, -113.12)], along(flat(road(-113.1)), 0), dz=0, top=1.10)
    make(P, '场地_食堂东侧_下沉院栏杆', '场地_食堂周边', (78.9, -90, 3.5), '坡道和下沉院的范围有图；平面注有 H = 1200 的矮墙', '做成栏杆，样式为推定', '食堂体育馆二层平面；总平面', '新建')
    log['东侧立杆'] = n
    o = bpy.data.objects['场地_西区_坡地'].data
    grass = o.materials[o.polygons[0].material_index].name
    P = Build()
    f = lambda px, y: 1.0+(1.90-1.0)*(y+191.0)/7.75
    P.slab(grass, [(18.06, -190.9), (19.70, -190.9), (19.70, -183.33), (18.06, -183.33)], -.05, f)
    make(P, '场地_训练馆西南_土坡补块', '场地_食堂周边', (18.9, -187, .7), '航拍里楼梯东边是高出球场的草地，边上有浅色矮墙', '标高和边线为推定，绿化未建', '抖音“跑操比赛进行中” references/操场/dy06（2024-12-18）', '新建')


# ---------------------------------------------------------------- 主席台
H = 1.05
STEP = (-.60, 3.80, -133.40, 7, .35)                           # x0, x1, 前沿 y, 级数, 踏面
EAST, SOUTH = 6.40, -147.80
ARC = ((-9.50, -133.40), (-11.75, -139.80), (-10.40, -147.00))
COLS = (-136.6, -140.9, -145.2)


def circle(a, b, c):
    ax, ay, bx, by, cx, cy = *a, *b, *c
    d = 2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    u = ((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    v = ((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    return u, v, hypot(ax-u, ay-v)


def stage(log):
    c = bpy.data.collections.new('操场_主席台')
    top = next(q for q in bpy.data.collections if '操场_灯' in q.children)
    top.children.link(c)
    m = bpy.data.materials.new('CC_膜材_白')
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.78, .79, .80, 1), .55
    m.diffuse_color = (.8, .8, .82, 1)
    m['依据'], m['未核实'] = PHOTO, '透光没有做，颜色目测'
    WHITE, STONE, SOIL, GRANITE, STEEL = K.WHITE, K.STONE, K.SOIL, K.GRANITE, K.UNIT
    u, v, r = circle(*ARC)
    a0, a1 = atan2(ARC[0][1]-v, ARC[0][0]-u) % (2*pi), atan2(SOUTH-v, -(r*r-(SOUTH-v)**2)**.5) % (2*pi)
    arc = lambda rr, n=20: [(u+rr*cos(a0+(a1-a0)*i/n), v+rr*sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
    x0, x1, yn, n, t = STEP
    ys = yn-t*(n-1)
    outer = arc(r)
    P = Build()
    lo = -.01
    body = [(x0, yn), *outer, (x0, SOUTH)]
    in_ = arc(r-.03)
    P.prism(STONE, [(x0-.0, yn-.0), *outer, (x0, SOUTH)], lo, H-.035)
    P.box(STONE, x0+.001, x1-.001, SOUTH, ys, lo, H-.035)
    P.box(STONE, x1, EAST, SOUTH, yn, lo, H-.035)
    k = P.tiles(GRANITE, body, (x0, yn), (1, 0), .9, .6, H-.035, H, .004)
    k += P.tiles(GRANITE, [(x0, SOUTH), (x1, SOUTH), (x1, ys), (x0, ys)], (x0, yn), (1, 0), .9, .6, H-.035, H, .004)
    k += P.tiles(GRANITE, [(x1, SOUTH), (EAST, SOUTH), (EAST, yn), (x1, yn)], (x0, yn), (1, 0), .9, .6, H-.035, H, .004)
    for i in range(n-1):
        for q, w in zip(cuts(x0, x1, 1.1), cuts(x0, x1, 1.1)[1:]):
            P.box(STONE, q+.002, w-.002, yn-t*(i+1)+.0005, yn-t*i-.0005, lo, H/n*(i+1))
    for q in cuts(x1, EAST, .87)[1:-1]:                       # 石材墙面的竖缝和横缝
        P.box(K.SEAM, q-.004, q+.004, yn, yn+.002, 0, H-.035)
    P.box(K.SEAM, x1, EAST, yn, yn+.0015, .50, .508)
    make(P, 'CC_主席台_台体与台阶', '操场_主席台', (-2, -140.6, .5), '外形由两帧航拍反算，误差约 0.3 m；七级台阶和石材墙面按 2024-12-15 照片', '高 1.05 m 按级数推算；南面没有照片，按没有台阶做', f'{DRONE}；{PHOTO}', '新建')
    log['主席台石板'] = k

    P = Build()                                               # 西侧铺地和弧形花带、东侧花池
    a, b = arc(r+.012), arc(r+.95)
    ring = [*a, *reversed(b)]
    for i in range(len(a)-1):
        P.prism(SOIL, [a[i], a[i+1], b[i+1], b[i]], .021, .24)
    c0, c1 = arc(r+.952), arc(r+1.07)
    for i in range(len(a)-1):
        P.prism(STONE, [c0[i], c0[i+1], c1[i+1], c1[i]], .021, .30)
    make(P, 'CC_主席台_弧形花带', '操场_主席台', (-12, -140, .2), '位置由航拍反算', '宽度和收边为推定，绿篱未建', DRONE, '新建')
    P = Build()
    e0, e1 = EAST+.012, 9.20
    y0, y1 = -148.60, yn
    for q in ((e0, e1, y0, y0+.18), (e0, e1, y1-.18, y1), (e1-.18, e1, y0+.18, y1-.18), (e0, e0+.10, y0+.18, y1-.18)):
        P.box(STONE, *q, 0, .62)
    P.box(SOIL, e0+.10, e1-.18, y0+.18, y1-.18, 0, .52)
    make(P, 'CC_主席台_东侧花池', '操场_主席台', (7.8, -141, .3), '北面和东面按 2024-12-15 照片，范围由航拍反算', '灌木和一棵树未建', f'{PHOTO}；{DRONE}', '新建')
    P = Build()
    a = arc(r+.005)
    for p, q in zip(a, a[1:]):
        P.prism(GRANITE, [(-14.45, p[1]), (-14.45, q[1]), q, p], -.01, .020)
    P.box(GRANITE, -14.45, a[0][0], a[0][1]+.001, -132.05, -.01, .020)
    P.box(GRANITE, -14.45, a[-1][0], -148.70, a[-1][1]-.001, -.01, .020)
    make(P, 'CC_主席台_西侧铺地', '操场_主席台', (-12, -140, 0), '范围由航拍反算，误差约 0.4 m', '铺装样式看不清', DRONE, '新建')
    P = Build()
    for q in ((-14.57, -14.46, -148.82, -131.93), (-14.45, 13.72, -148.82, -148.71), (-14.45, 13.72, -132.04, -131.93)):
        P.box(WHITE, *q, -.01, .024)
    make(P, 'CC_主席台_铺地白边', '操场_主席台', (0, -140, 0), '航拍里很清楚，位置误差约 0.4 m', '材质为推定', DRONE, '新建')

    # 膜顶：东边低、往西抬起后悬挑，五个拱
    xe, xw, y0, y1, w = 6.30, -2.80, -148.40, -135.10, 5
    arch = lambda s: 4.45+1.65*sin(1.95*s)
    U, N = 14, 6
    V = [[], []]
    P = Build()
    P.names.append('CC_膜材_白')
    for k in (0, 1):
        for j in range(w*N+1):
            f = j/N % 1
            row = []
            for i in range(U+1):
                s = i/U
                bump = sin(pi*f)
                row.append(P.bm.verts.new((xe+(xw-xe)*s-.55*bump*s**6, y0+(y1-y0)*j/(w*N), arch(s)+.10+.34*bump*(.35+.65*s)+(.012 if k else 0))))
            V[k].append(row)
    A, Bt = V[1], V[0]
    J = w*N
    q = lambda *vs: P.bm.faces.new(vs)
    for j in range(J):
        for i in range(U):
            q(A[j][i], A[j][i+1], A[j+1][i+1], A[j+1][i]).smooth = True
            q(Bt[j][i], Bt[j+1][i], Bt[j+1][i+1], Bt[j][i+1]).smooth = True
        q(A[j][0], A[j+1][0], Bt[j+1][0], Bt[j][0])
        q(A[j][U], Bt[j][U], Bt[j+1][U], A[j+1][U])
    for i in range(U):
        q(A[0][i], Bt[0][i], Bt[0][i+1], A[0][i+1])
        q(A[J][i], A[J][i+1], Bt[J][i+1], Bt[J][i])
    make(P, 'CC_主席台_膜与檩条_膜面', '操场_主席台', (1.8, -141.7, 5.5), '平面范围和五个拱由航拍 dy09 反算；东低西高、向西悬挑按 2024-12-15 和 2025-11 照片', '高度由照片比例估读，误差约 0.4 m', f'{DRONE}；{PHOTO}', '新建')
    P = Build()
    pt = lambda s, y, d=0.: (xe+(xw-xe)*s, y, arch(s)+d)
    for j in range(w+1):
        y = y0+(y1-y0)*j/w
        P.tube(STEEL, [pt(i/12, y) for i in range(13)], .065, 10)
    for s in (.30, .62, .96):
        for j in range(w):
            ya, yb = y0+(y1-y0)*j/w+.07, y0+(y1-y0)*(j+1)/w-.07
            P.tube(STEEL, [pt(s, ya, -.01), pt(s, yb, -.01)], .035, 8)
    zt, zb = arch(0)-.16, 3.75                                # 东边的桁架
    for z, rr in ((zt, .06), (zb, .06)):
        P.tube(STEEL, [(xe, y0+.02, z), (xe, y1-.02, z)], rr, 10)
    for j in range(15):
        ya, yb = [y0+.25+(y1-y0-.5)*q/15 for q in (j, j+1)]
        P.tube(STEEL, [(xe, ya, zb if j % 2 else zt), (xe, yb, zt if j % 2 else zb)], .028, 8)
    for y in COLS:                                            # 三根斜柱和撑杆
        P.tube(STEEL, [(4.735, y, H+.075), (6.10, y, 4.30)], .16, 14)
        P.box(STEEL, 4.45, 5.02, y-.25, y+.25, H+.0015, H+.14)
        P.tube(STEEL, [(4.95, y, 1.60), (7.35, y, 4.55)], .045, 10)
        P.tube(STEEL, [(6.10, y, 4.20), (7.38, y, 4.55)], .045, 10)
    make(P, 'CC_主席台_膜与檩条_钢架', '操场_主席台', (3, -141.7, 4), '三根向东斜的柱、东边的桁架和撑杆按 2024-12-15 照片', '杆件直径、节点和撑杆根数为推定', PHOTO, '新建')

    P = Build()                                               # 旗杆
    x, y = -14.02, -137.50
    P.box(STONE, x-.35, x+.35, y-.35, y+.35, .021, .22)
    P.tube(K.STEEL, [(x, y, .221), (x, y, 7.0)], .055, 14)
    P.tube(K.STEEL, [(x, y, 7.001), (x, y, 12.5)], .038, 14)
    P.tube(K.STEEL, [(x, y, 12.501), (x, y, 12.62)], .07, 14)
    make(P, 'CC_主席台_旗杆', '操场_主席台', (x, y, 6), '位置由航拍反算，误差约 0.3 m', '高 12.6 m 由 2025-11 照片估读；旗子不做', f'{DRONE}；{PHOTO}', '新建')


def pending():
    with (ROOT/'previews/Campus_0_4_2/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    rows = [r for r in rows if r[0] != 'G21']                   # 西北台阶已按平面重做
    by['G19'][1:] = ['食堂前走道东端', '78', '-57', '南侧已接上食堂外墙，过街天桥未建，东端敞开', '不加临时护栏', '建天桥时接上']
    by['G20'][1:] = ['食堂前底层', '20 至 74', '-57', '挑空下面的地面没有近照；一层北墙的窗照二层推定', '地面 25.60，主入口前做成实体', '底层照片']
    by['G30'][1:] = ['操场主席台', '-2', '-141', '已按 2024-12 以后的样子重做；南面、膜顶的高度和杆件没有近照', '高 1.05 m，七级台阶；南面不做台阶', '南面照片，膜顶侧面照片']
    by['G41'][1:] = ['篮球场', '0', '-140', '六片已改成 27.4 × 15.1 m；北三片航拍只拍到一部分；场边的石座木凳已随食堂做', '北三片照南三片；东端线外留 1.5 m 红色塑胶', '北三片俯拍']
    rows += [['G44', '训练馆南端的土坡和矮墙', '28', '-187', '全景和航拍里能看到草地、两道浅色矮墙，看不清标高', '坡从南环路接到 27.50，矮墙未做', '南端近照'],
             ['G45', '食堂东侧坡道和下沉院', '76', '-95', '平面注 H = 1200 的矮墙，航拍里被树挡住', '做成 1.10 m 栏杆；场地里的坡道比平面窄约 1.2 m，没有改', '东侧地面照片'],
             ['G46', '走道南端楼梯', '17', '-187', '2022 年照片里没有，2024-12 航拍有', '直跑两段共 21 级，位置误差约 0.5 m', '楼梯正面照片']]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    global CANTEEN
    if len(args) > 1:
        CANTEEN = Path(args[1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    ground(log)
    canteen(log)
    deck(log)
    side(log)
    stage(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['食堂体育馆版本'], s['操场版本'] = VERSION, '0.1.0', VERSION
    s['范围'] = s['范围'].replace('主席台未做', '主席台按 2024-12 以后的样子').replace('其他楼', '食堂体育馆 0.1.0（外观、屋面、西侧走道，室内未做）。其他楼')
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
