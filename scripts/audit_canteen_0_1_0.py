"""食堂体育馆 0.1.0 的检查。各任务互不依赖，可两个进程并行。单体和全校文件都能用，walk 和 rail 要用全校文件。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_canteen_0_1_0.py -- 任务 [输出目录]
  mesh   网格封闭、朝外、无零面积面、属性齐全、贴图内嵌
  faces  朝向相同又看得见的重合面（全校里另查主席台和新接的走道）
  walk   广场、门廊、走道、台阶、坡道、主席台逐点走通，级高不超过 0.18 m，净高不低于 2.05 m
  rail   走道、南侧接口、后勤平台的临空边有连续扶手
"""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from campus_0_3_0 import I
import canteen_plan as C

args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
OUT = Path(args[1]).resolve() if len(args) > 1 else ROOT/'previews/Canteen_0_1_0'
OUT.mkdir(parents=True, exist_ok=True)
campus = any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects)
NEW = ('SG_', 'CC_主席台', '场地_食堂前走道_南侧接', '场地_食堂东侧', '场地_训练馆西南')
FLAT = {'SG_附件_馆名'}                                         # 单面平片
fails = []


def need(ok, text):
    print(('通过 ' if ok else '失败 ')+text, flush=True)
    if not ok:
        fails.append(text)


def save(**k):
    (OUT/f'audit_{job}{"_campus" if campus else ""}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')


def soup(pick=lambda o: True, box=(-16, 84, -194, -42, -2, 25)):
    """局部坐标的面，只取附近的对象和附近的面。"""
    V, P, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.polygons or o.hide_render or not pick(o):
            continue
        A = np.array(I@o.matrix_world)
        n = len(o.data.vertices)
        c = np.empty(n*3)
        o.data.vertices.foreach_get('co', c)
        w = c.reshape(-1, 3)@A[:3, :3].T+A[:3, 3]
        lo, hi = w.min(0), w.max(0)
        if (lo > (box[1], box[3], box[5])).any() or (hi < (box[0], box[2], box[4])).any():
            continue
        k = len(V)
        V += w.tolist()
        big = (hi-lo).max() > 200
        for f in o.data.polygons:
            v = list(f.vertices)
            if big and ((w[v].min(0)[:2] > (box[1], box[3])).any() or (w[v].max(0)[:2] < (box[0], box[2])).any()):
                continue
            P.append([k+i for i in v])
            own.append(o.name)
    return V, P, own


if job == 'mesh':
    import bmesh
    bad, seen, tris = [], set(), 0
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(NEW)]
    for o in obs:
        for k in ('依据', '可信度', '未核实'):
            if not o.get(k):
                bad.append(f'{o.name} 缺 {k}')
        if not o.data.uv_layers or any(m is None for m in o.data.materials):
            if o.name not in FLAT:
                bad.append(f'{o.name} 缺 UV 或材质')
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        if o.name in FLAT:
            continue
        b = bmesh.new()
        b.from_mesh(o.data)
        if any(not e.is_manifold for e in b.edges):
            bad.append(f'{o.name} 不封闭')
        small = [f for f in b.faces if f.calc_area() < 1e-8]
        if small:
            bad.append(f'{o.name} 零面积面 {len(small)}')
        left, wrong = set(b.verts), 0
        while left:                                          # 每个封闭体的体积都应为正
            stack, part = [left.pop()], []
            while stack:
                v = stack.pop()
                part.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w in left:
                        left.discard(w)
                        stack.append(w)
            c0 = part[0].co
            vol = sum((p.verts[0].co-c0).dot((p.verts[i].co-c0).cross(p.verts[i+1].co-c0)) for p in {q for v in part for q in v.link_faces} for i in range(1, len(p.verts)-1))
            wrong += vol <= 0
        if wrong:
            bad.append(f'{o.name} 有 {wrong} 个封闭体朝里')
        b.free()
    need(not bad, f'{len(obs)} 个对象、{tris} 个三角面：封闭、朝外、无零面积面、属性齐全 {bad[:8]}')
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for g in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in g if d.library]
    need(not lost and not linked, f'贴图内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    need(not dup, f'没有重复材质 {dup[:4]}')
    save(对象=len(obs), 三角面=tris)

if job == 'faces':
    V, P, own = soup()
    A = np.array(V)
    tree = BVHTree.FromPolygons(V, P)
    nor, cen = np.zeros((len(P), 3)), np.zeros((len(P), 3))
    for i, f in enumerate(P):
        q = A[f]
        m = np.zeros(3)
        for j in range(1, len(f)-1):
            m += np.cross(q[j]-q[0], q[j+1]-q[0])
        nor[i], cen[i] = m/(np.linalg.norm(m) or 1), q.mean(0)
    new = [i for i, n in enumerate(own) if n.startswith(NEW) and n not in FLAT]
    out, hidden = {}, 0
    for i in new:
        c, n = Vector(cen[i]), Vector(nor[i])
        for p, m, j, d in tree.find_nearest_range(c, .0006):
            if j != i and nor[j]@nor[i] > .9995 and abs((p-c).dot(n)) < .0005:
                q = tree.ray_cast(c+n*.004, n)
                if q[0] is not None and any(Vector(nor[k]).dot(n) > .01 for _, _, k, _ in tree.find_nearest_range(q[0], .0004)):
                    hidden += 1
                    break
                e = out.setdefault(tuple(sorted((own[i], own[j]))), [0, tuple(round(v, 2) for v in c), tuple(np.round(nor[i], 1))])
                e[0] += 1
                break
    for k, v in sorted(out.items(), key=lambda t: -t[1][0])[:40]:
        print('  重合', v[0], k, v[1:])
    t = sum(v[0] for v in out.values())
    need(t == 0, f'{len(new)} 个面，朝向相同又看得见的重合面 {t} 处，埋在实体里的 {hidden} 处')
    save(面数=len(new), 埋藏=hidden, 重合=[[*k, *v] for k, v in out.items()])

DOWN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))
ROUTES = {
    '广场到主入口': (4.0, [(58, -54.5), (58, -58.9), (52, -61.5), (50.5, -67.3)]),
    '广场经西侧平台上走道': (4.0, [(18.6, -55), (18.6, -59.0), (18.4, -62), (18.4, -122.5), (18.4, -127.5), (18.4, -182.4)]),
    '走道到门厅': (3.1, [(18.4, -129.3), (28.9, -129.3)]),
    '走道南端楼梯到球场': (3.1, [(17.1, -181.5), (17.1, -183.0), (17.1, -190.3), (15.6, -190.3), (15.6, -186.0), (13.0, -185.0)]),
    '西北台阶': (4.0, [(14.7, -57.5), (14.7, -60.9), (14.7, -74.5), (8, -76)]),
    '柱廊': (0.0, [(14.9, -111.8), (18.2, -111.8), (18.2, -75), (18.2, -125.5), (17.4, -130.9), (14.9, -130.9)]),
    '34.60 走道到三层门口': (9.0, [(8, -57.5), (17.9, -59.0), (40, -57.5), (66, -58), (66, -62.0)]),
    '34.60 走道西南角': (9.0, [(10, -60.5), (18.2, -61.05)]),
    '后勤台阶': (2.95, [(80, -116.4), (75, -116.4), (72, -116.4)]),
    '后勤坡道': (2.9, [(77.0, -131.7), (66.2, -131.7), (65.7, -130.9), (65.7, -129.6), (76, -129.5), (76, -121)]),
    '主席台台阶': (0.0, [(1.2, -131.5), (1.2, -138), (-8, -141)])}

if job == 'walk':
    assert campus, '要用全校文件'
    V, P, own = soup()
    tree = BVHTree.FromPolygons(V, P)
    out, pts = {}, 0
    for name, (z, line) in ROUTES.items():
        bad, rise, head = [], 0, 99
        for a, b in zip(line, line[1:]):
            a, b = Vector(a), Vector(b)
            n = max(1, int((b-a).length/.05))
            for i in range(n+1):
                p = a+(b-a)*i/n
                q = max((tree.ray_cast(Vector((p.x+u, p.y+v, z+.40)), DOWN, 1.2) for u, v in ((.003, .003), (-.003, -.003))), key=lambda r: r[0].z if r[0] else -99)      # 避开 1 至 4 mm 的板缝
                pts += 1
                if q[0] is None:
                    bad.append((round(p.x, 2), round(p.y, 2), '没有地面'))
                    continue
                d = q[0].z-z
                if abs(d) > .185:
                    bad.append((round(p.x, 2), round(p.y, 2), f'高差 {d:.2f}', own[q[2]]))
                rise = max(rise, abs(d))
                z = q[0].z
                u = tree.ray_cast(Vector((*p, z+.15)), UP, 30)
                if u[0] is not None:
                    h = u[0].z-z
                    head = min(head, h)
                    if h < 2.05:
                        bad.append((round(p.x, 2), round(p.y, 2), f'净高 {h:.2f}', own[u[2]]))
        out[name] = dict(最大级高=round(rise, 3), 最小净高=None if head > 90 else round(head, 2), 问题=bad[:12], 问题数=len(bad))
        need(not bad, f'{name}：最大级高 {rise:.3f}，最小净高 {"不限" if head > 90 else round(head, 2)} {bad[:3]}')
    save(测点=pts, 路线=out)

if job == 'rail':
    assert campus, '要用全校文件'
    V, P, own = soup()
    tree = BVHTree.FromPolygons(V, P)
    y0, y1, k = C.D_STEP
    y2 = y1-(y0-y1)/(k-1)                                     # 踏步边线到最后一级再往前一个踏面
    deck = lambda y: C.DN if y > y0 else C.DS if y < y2 else C.DN+(C.DS-C.DN)*(y-y0)/(y2-y0)
    foot = lambda x, y: tree.ray_cast(Vector((x, y, 4)), DOWN)[0].z
    lines = {'走道西边': [((17.4, y), (-1, 0), deck(y)+1.175, 1.6) for y in np.arange(-182.9, -60.9, .1)],
             '走道南端': [((x, -182.6), (0, -1), C.DS+1.175, 1.) for x in np.arange(18.15, 20.35, .1)],
             '南端楼梯两侧': [((17.1, y), (s, 0), foot(17.1, y)+.6, 1.2) for y in np.arange(-189.8, -183.6, .1) for s in (-1, 1)],
             '34.60 走道接食堂': [((x, -60.7), (0, -1), 9+1.175, 1.) for x in np.arange(12, 18.5, .1)],
             '34.60 走道东段': [((x, -60.5), (0, -1), 9+.6, 1.) for x in np.arange(74.6, 77.7, .1)],
             '后勤平台东边': [((76.6, y), (1, 0), 4.65+.55, 1.2) for y in np.arange(-123.5, -118.4, .1)],
             '西北台阶外侧': [((13, y), (-1, 0), 4.0+1.175, 1.2) for y in np.arange(-61.1, -60.95, .05)]}
    for name, L in lines.items():
        miss = [tuple(round(float(c), 2) for c in p) for p, d, z, reach in L if all(tree.ray_cast(Vector((*p, z+e)), Vector((*d, 0)), reach)[0] is None for e in (0, .02, -.02, .05, -.05, .08, -.08))]
        if name == '后勤平台东边':                             # 立杆之间会漏过去，改看扶手高度
            miss = [p for p in miss if tree.ray_cast(Vector((*p, 4.65+1.075)), Vector((1, 0, 0)), 1.2)[0] is None]
        need(not miss, f'{name} {len(L)} 处都有扶手或挡板 {miss[:4]}')
    save(处数={k: len(v) for k, v in lines.items()})

print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
if fails and 'soft' not in args:
    raise SystemExit(1)
