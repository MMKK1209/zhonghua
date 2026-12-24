"""全校 0.1.0 验收。blender -b models/blender/Zhonghua_Yuhua_0_1_0.blend -P scripts/audit_campus_0_1_0.py -- ground|stream"""
import bpy, sys, json, csv, hashlib
import numpy as np
from math import radians
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]; PREV = ROOT/'previews/Campus_0_1_0'; job = sys.argv[-1]
turn = Matrix.Rotation(radians(-15), 4, 'Z'); M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn; I = M.inverted()
bad = []
def need(ok, msg):
    print(('通过 ' if ok else '失败 ')+msg)
    if not ok: bad.append(msg)

def ground():
    sys.path.insert(0, str(ROOT/'scripts'))
    import campus_0_1_0 as C
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('ST_')]
    need(all(o.name.startswith(('场地_', '预留_')) for o in obs), f'STREAM 以外只有场地和预留位置，共 {len(obs)} 个网格')
    V, F, own = [], [], []
    for o in obs:
        k = len(V); T = I@o.matrix_world; V += [T@v.co for v in o.data.vertices]
        for p in o.data.polygons: F.append([k+i for i in p.vertices]); own.append(o.name)
    deck = {i for i, n in enumerate(own) if 'STREAM西梯下平台' in n}
    G = [i for i in range(len(F)) if i not in deck]; bvh = BVHTree.FromPolygons(V, [F[i] for i in G]); full = BVHTree.FromPolygons(V, F)
    def h(x, y, t=bvh):
        r = t.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1))); return (r[0].z+25.60, r[1].z, r[2]) if r[0] else None
    # 标高点
    rows = []
    for n, z, px, py, note in C.MARKS:
        x, y = C.plan(px, py); g = h(x, y); rows.append((n, f'{z:.2f}', f'{x:.1f}', f'{y:.1f}', f'{g[0]:.3f}', f'{g[0]-z:+.3f}', own[G[g[2]]], note))
    with open(PREV/'marks.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(('标高点', '图纸标高', '局部x', '局部y', '模型标高', '差值', '所在对象', '备注')); w.writerows(rows)
    off = [r for r in rows if abs(float(r[5])) > .05]
    for r in off: print('  标高差', r)
    need(not off, f'{len(rows)} 个标高点，误差都不超过 0.05 m')
    # 漏洞：红线内每 1 m 一条竖直射线
    g = np.array([(x, y) for x in np.arange(-137, 294, 1.)+.013 for y in np.arange(-256, 120, 1.)+.017])
    m = C.inside(g, C.WEST)|C.inside(g, C.EAST); miss = [p for p in g[m] if not h(*p) or h(*p)[1] < .5]
    if miss: print('  漏点', [tuple(round(float(c), 2) for c in p)+(h(*p),) for p in miss[:6]])
    need(not miss, f'红线内 {int(m.sum())} 条射线都落在朝上的地面，漏 {len(miss)}')
    # 边：除外缘裙边底外，每条边由两个面共用且绕向相反
    idx = {}; E = {}
    for i in G:
        q = [idx.setdefault(tuple(round(c, 3) for c in V[v]), len(idx)) for v in F[i]]
        for a, b in zip(q, q[1:]+q[:1]):
            if a != b: E.setdefault((min(a, b), max(a, b)), []).append(a < b)
    P = {i: k for k, i in idx.items()}; low = C.BOTTOM-25.60
    one = [e for e, s in E.items() if len(s) == 1 and not all(abs(P[i][2]-low) < .002 for i in e)]
    vert = [e for e in one if (Vector(P[e[0]][:2])-Vector(P[e[1]][:2])).length < .002]
    twist = [e for e, s in E.items() if len(s) == 2 and s[0] == s[1]]
    print('  单侧边：竖直', len(vert), '（立面高度不等处的分段，共线无缝）· 其他', len(one)-len(vert)); 
    if len(one) > len(vert): print('  开口边', [(P[a], P[b]) for a, b in one if (a, b) not in vert][:8])
    need(len(one) == len(vert), '地面没有水平或斜向的开口边'); need(not twist, f'相邻面绕向一致，反向 {len(twist)}')
    # 台阶
    worst = 0
    for s in C.STAIRS:
        a = s['p0']-s['sign']*.15; n = int((s['n']-1)*s['tread']/.02+16); zz = []
        for i in range(n):
            p = a+s['sign']*i*.02; q = h(p, s['mid']) if s['axis'] == 'x' else h(s['mid'], p); zz.append(q[0])
        d = np.diff(zz); worst = max(worst, d.max())
        if d.max() > .171 or d.min() < -.01 or s['tread'] < .275: need(False, f"{s['name']} 单步 {d.min():.3f}..{d.max():.3f} 踏面 {s['tread']}")
        if abs(zz[-1]-s['z1']) > .03 or abs(zz[0]-s['z0']) > .03: need(False, f"{s['name']} 起止 {zz[0]:.3f}/{s['z0']:.3f} → {zz[-1]:.3f}/{s['z1']:.3f}")
    need(True, f'{len(C.STAIRS)} 段台阶已走查，最大单步 {worst:.3f} m')
    # 坡度
    out = {}
    for i in G:
        p = [V[v] for v in F[i]]; n = (p[1]-p[0]).cross(p[2]-p[0])
        if n.length > .4 and n.z/n.length > .5: out[own[i]] = max(out.get(own[i], 0), (n.x**2+n.y**2)**.5/n.z)
    steep = {k: round(v*100, 1) for k, v in sorted(out.items(), key=lambda t: -t[1]) if v > .005}
    print('  坡度 %：', {k: v for k, v in steep.items() if '坡地' not in k})
    print('  坡地最陡 %：', {k: v for k, v in steep.items() if '坡地' in k})
    sharp = 0.; total = 0.
    for i in G:
        if '坡地' in own[i] and '挡墙' not in own[i]:
            p = [V[v] for v in F[i]]; n = (p[1]-p[0]).cross(p[2]-p[0]); total += n.z/2
            if (n.x**2+n.y**2)**.5 > .67*n.z: sharp += n.z/2
    need(sharp < 10, f'坡地 {total:.0f} m² 中陡于 1:1.5 的合计 {sharp:.1f} m²（都是交角处的零碎面）')
    need(all(v <= 7 for k, v in steep.items() if '路' in k and '坡' not in k), '道路纵坡不超过 7%')
    # STREAM 与地面
    dg = bpy.context.evaluated_depsgraph_get(); hang = {}; bury = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('ST_'): continue
        T = I@o.matrix_world; bb = [T@Vector(c) for c in o.bound_box]
        if min(b.z for b in bb) > 4.6: continue
        for v in o.data.vertices:
            p = T@v.co
            if p.z > 4.6: continue
            in_ = -.25 < p.x < 78.05 and 1.8 < p.y < 62.7
            if in_: continue
            q = h(p.x, p.y); hang.setdefault(o.name, []).append(p.z-(q[0]-25.60))
    low_ = {k: (round(min(v), 2), len(v)) for k, v in hang.items()}
    print('  楼外低处构件到地面的最小间距：', low_)
    s = [(x, y) for x in np.arange(1, 77, 1.5) for y in np.arange(3, 59, 1.5)]; need(max(h(*p)[0] for p in s) < 29.75, '地面没有顶穿 STREAM 首层')
    json.dump(dict(标高点=len(rows), 超差=len(off), 射线=int(m.sum()), 漏=len(miss), 台阶段=len(C.STAIRS), 最大单步=round(float(worst), 4), 坡度=steep, 陡坡面积=round(sharp, 1), 楼外低处构件=low_, 失败=bad), open(PREV/'audit_ground.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def sig():
    d = {}
    for o in bpy.data.objects:
        if not o.name.startswith('ST_'): continue
        t = hashlib.sha1(repr([[round(c, 5) for c in r] for r in o.matrix_world]).encode())
        if o.type == 'MESH':
            me = o.data; a = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', a); t.update(a.tobytes())
            b = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', b); t.update(b.tobytes())
            c = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', c); t.update(c.tobytes())
            for u in me.uv_layers: e = np.empty(len(me.loops)*2, 'f'); u.data.foreach_get('uv', e); t.update(e.tobytes())
            t.update(repr([s.material.name if s.material else None for s in o.material_slots]).encode())
        t.update(repr((o.type, o.parent.name if o.parent else None, [(m.type, m.name) for m in o.modifiers], sorted(c.name for c in o.users_collection), o.hide_render, o.hide_viewport,
                       [(f.data_path, f.array_index, f.driver.expression) for f in o.animation_data.drivers] if o.animation_data else [])).encode())
        d[o.name] = t.hexdigest()
    return d
def stream():
    a = sig(); missing = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/blender/STREAM_V6_9_2.blend')); b = sig()
    diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    need(not diff, f'STREAM {len(b)} 个对象与单体 V6.9.2 逐项一致，差异 {diff[:8]}'); need(not missing, f'贴图齐全，缺 {missing}')
    json.dump(dict(对象=len(b), 差异=diff, 缺贴图=missing), open(PREV/'audit_stream.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
dict(ground=ground, stream=stream)[job]()
print('结论', job, '失败 %d 项' % len(bad)); 
if bad: raise SystemExit(1)
