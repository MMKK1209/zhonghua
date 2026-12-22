"""V6.9, geometry part. Closes stage 3 (finishes the sweep found missing) and starts stage 4 (signs and daily fittings).

Incremental: reads the V6.8.9 pair. tidy_v6_9.py takes the result further (names, materials, LOD) and saves the files.
Positions are in the building frame, metres. Every fitting is placed by ray casts against the saved building:
its back must lie on one flat wall and the space in front must be free, otherwise it is left out and logged.
"""
from collections import Counter, defaultdict
import json
from math import cos, pi, sin
from pathlib import Path
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from interior_plan import WINDOWS, X, Y
from stream_v6 import TURN
from stream_v6_8_1 import project, unfold
from stream_v6_8_8 import ROOT, STEMS, Shell, read
from stream_v6_8_9 import Parts
from audit_v6_8_7 import components
from check_v6_3_1 import local
from sweep_v6_9 import gather

OLD, NEW = 'V6_8_9', 'V6_9'
OUT = ROOT/'previews'/NEW
TAG = 'V6.9 复核'
FFL = {1: 4.162, 2: 9.162, 3: 13.662, 4: 18.162}
WHITE, FIELD, SMOKE = 'MAT_V64_白色平整饰面', 'MAT_V64_中庭细粒地坪', 'V6.1 | 烟灰水磨石'
BASE, GAP = 'V6.1 | 炭灰石材踢脚', 'V6.1 | 内凹阴缝'
BLACK, SHELL, SCREEN, GREY = '课桌椅 | 脚垫 · 黑塑料', 'V6.3.1 | 白色阻燃塑料', '教室 | 屏显 · 可换图', '教室 | 屏框深灰'
STEEL, RED = 'V6.2 | 亚光不锈钢', 'MAT_V68_消防红烤漆'
ROOM = 'http://lzimg.vojs.cn/images/20228301661855601806_160.jpg'
ATRIUM = 'https://s.lingganlb.com/db/eda15e5776aab0ea502a0d5cc8f524.jpg'
STAIRS = 'https://s.lingganlb.com/f9/24071acb80e4c776c9c5d7193f9243.jpg'
TURNED = TURN.to_4x4()


# ---------------------------------------------------------------- rays
class Rays:
    def __init__(self):
        self.tree, self.who = gather(('课椅', '课桌', '联排椅', '摄影台', '图示'))

    def cast(self, p, d, dist=60., skip=()):
        """First hit: object name, material, point, distance. skip lists name fragments to look through."""
        p, d = Vector(p), Vector(d).normalized()
        gone = 0
        while gone < dist:
            q, n, i, t = self.tree.ray_cast(p, d, dist-gone)
            if q is None:
                break
            name, mat = self.who[i]
            if not any(k in name for k in skip):
                return name, mat, q, gone+t
            p, gone = q+d*1e-4, gone+t+1e-4
        return '', '', None, dist


def finish(o, source, sure, open_points):
    o['依据'], o['可信度'], o['未核实'], o[TAG] = source, sure, open_points, '新建'
    return o


def slabs_xy(P, mat, cells, z0, z1):
    """Merge equal neighbouring cells into long strips, then into rectangles, and extrude them."""
    rows = defaultdict(list)
    for (x0, x1, y0, y1) in sorted(cells, key=lambda c: (c[2], c[0])):
        r = rows[y0, y1]
        if r and abs(r[-1][1]-x0) < 1e-6:
            r[-1][1] = x1
        else:
            r.append([x0, x1])
    live, done = {}, []
    for (y0, y1), runs in sorted(rows.items()):
        fresh = {}
        for a, b in runs:
            k = round(a, 5), round(b, 5)
            old = live.pop(k, None)
            fresh[k] = [a, b, old[2], y1] if old and abs(old[3]-y0) < 1e-6 else [a, b, y0, y1]
            if old and fresh[k][2] == y0:
                done.append(old)
        done += live.values()
        live = fresh
    for a, b, c, d in done+list(live.values()):
        P.box(mat, a, b, c, d, z0, z1)
    return len(done)+len(live)


# ---------------------------------------------------------------- stage 3
def bare_cells(rays, s, zone, z, up, target, skip):
    """Cells of a zone where the surface at height z is still the bare target object, seen from the open side."""
    x0, x1, y0, y1 = zone
    xs, ys = {x0, x1, *SLANT[:2]}, {y0, y1, *SLANT[2:]}
    xs, ys = {v for v in xs if x0 <= v <= x1}, {v for v in ys if y0 <= v <= y1}
    for o in bpy.data.collections['05 | STREAM · 学习中心'].all_objects:  # every plan edge that can bound the visible part
        if o.type != 'MESH' or not re.search('V4 |走廊|回廊|补墙|格栅|收口|饰面|井道|窗墙|墙体|东西翼|北廊', o.name) or '图示' in o.name:
            continue
        zs = [(o.matrix_world@Vector(p)).z for p in o.bound_box]
        if min(zs) > z+.4 or max(zs) < z-.4:
            continue
        for v in o.data.vertices:
            p = local(o.matrix_world@v.co)
            if abs(p.z-z) < .4:
                xs.add(round(p.x, 4))
                ys.add(round(p.y, 4))
    def cuts(vals, a, b):
        out = [a]
        for v in sorted(v for v in vals if a < v <= b):
            if v-out[-1] > .004:
                out.append(v)
        out[-1] = b
        return out
    xs, ys = cuts(xs, x0, x1), cuts(ys, y0, y1)
    d = Vector((0, 0, 1 if up else -1))
    cells = []
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(ys, ys[1:]):
            name, _, q, _ = rays.cast(((a+b)/2, (c+e)/2, z-d.z*.35), d, .5, skip)
            if name == target and abs(q.z-z) < .003:
                cells.append((a, b, c, e))
    return cells


# Around the slanted stair opening on 3F the floor patch follows the slab edges instead of the grid.
SLANT = (42.4, 47.4, 4.49, 8.1)
SLANTED = [[(42.4, 4.49), (42.532, 4.49), (43.83, 8.1), (42.4, 8.1)], [(43.83, 8.1), (47.2, 6.72), (47.27, 8.1)],
           [(46.324, 4.49), (47.4, 4.49), (47.4, 8.1), (47.27, 8.1)]]


def surfaces(s, rays, log):
    """STREAM decides the outline and stores it. The campus file reuses it, after testing every cell again: rays that graze
    an edge round differently in the two files, so a second decision would cut the same area into other pieces."""
    store = OUT/'patches.json'
    first = s.name.startswith('STREAM')
    kept = {} if first else json.loads(store.read_text(encoding='utf8'))
    lamps = ('筒灯', '风口', '嵌顶', '压边', '阴缝')
    jobs = [  # floor, zone, height, looking up, bare object, material, from, to, name
        (1, (29.4, 48.35, 16.5, 49.3), 8.79, True, 'GEO-V4 2F | 主楼板与留洞', WHITE, 8.787, 8.79, 'ST_1F_中庭回廊_底面饰面',
         f'中庭实景：首层回廊底为白色平整面，与相邻走廊一致。{STAIRS}'),
        (2, (39.05, 48.13, 4.4, 9.6), 9.15, False, 'GEO-V4 2F | 主楼板与留洞', SMOKE, 9.15, 9.152, 'ST_2F_南侧外梯平台_地面', '沿用三层同一平台的水磨石'),
        (2, (39.05, 48.13, 4.4, 9.6), 13.29, True, 'GEO-V4 3F | 主楼板与留洞', WHITE, 13.287, 13.29, 'ST_2F_南侧外梯平台_顶面', '南立面实景：挑檐和平台底面为白色'),
        (3, (39.05, 48.13, 4.4, 9.6), 13.65, False, 'GEO-V4 3F | 主楼板与留洞', SMOKE, 13.65, 13.652, 'ST_3F_南侧外梯平台_地面', '补齐同一平台已有的水磨石'),
        (3, (39.05, 48.13, 4.4, 9.6), 17.79, True, 'GEO-V4 4F | 主楼板与留洞', WHITE, 17.787, 17.79, 'ST_3F_南侧外梯平台_顶面', '南立面实景：挑檐和平台底面为白色')]
    for f, zone, z, up, target, mat, z0, z1, name, why in jobs:
        if first:
            cells = kept[name] = [tuple(round(v, 4) for v in c) for c in bare_cells(rays, s, zone, z, up, target, lamps)]
        else:
            cells = [tuple(c) for c in kept[name]]
            d = 1 if up else -1
            same = sum(rays.cast(((a+b)/2, (c+e)/2, z-d*.35), (0, 0, d), .5, lamps)[0] == target for a, b, c, e in cells)
            assert same > .96*len(cells), (name, same, len(cells))
        slanted = name == 'ST_3F_南侧外梯平台_地面'
        if slanted:
            cells = [c for c in cells if not (SLANT[0] < (c[0]+c[1])/2 < SLANT[1] and SLANT[2] < (c[2]+c[3])/2 < SLANT[3])]
        area = sum((b-a)*(d-c) for a, b, c, d in cells)
        assert area > 1, (name, area)
        P = Shell()
        n = slabs_xy(P, mat, cells, z0, z1)
        for ring in SLANTED if slanted else ():
            P.prism(mat, ring, z0, z1)
            n += 1
            area += abs(sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(ring, ring[1:]+ring[:1])))/2
        o = P.make(name, bpy.data.collections[f'V6.7 | {f}F '+('吊顶与灯具' if up else '墙面与地面')], '范围由射线测得，饰面做法推定', '板缝和收边未核实')
        finish(o, why, '范围由射线测得，饰面做法推定', '板缝和收边未核实')
        log.append((name, n, 'pieces', round(area, 1), 'm2'))
    if first:
        store.write_text(json.dumps(kept)+'\n', encoding='utf8')


def edges(s, log):
    """Slab edges that show as raw concrete below the timber screens, and the two bridge decks."""
    planes = {2: [(0, 48.222)], 3: [(0, 55.73), (1, 36.79), (0, 29.602)], 4: [(0, 55.73)]}
    for f, todo in planes.items():
        o = s.objects[f'GEO-V4 {f}F | 主楼板与留洞']
        m = o.data
        slot = m.materials.find(WHITE)
        if slot < 0:
            m.materials.append(bpy.data.materials[WHITE])
            slot = len(m.materials)-1
        n = 0
        for p in m.polygons:
            c = local(o.matrix_world@p.center)
            d = TURN.transposed()@(o.matrix_world.to_3x3()@p.normal)
            if any(abs(c[a]-v) < .012 and abs(d[a]) > .99 for a, v in todo):
                p.material_index = slot
                n += 1
        assert n, (f, 'no slab edges found')
        o[TAG] = '朝中庭的板边由混凝土改为白色饰面，与中庭实景的白色楼板边一致'
        log.append((o.name, 'white slab edges', n))
    for f in (3, 4):
        o = s.objects[f'GEO-V5 {f}F | 斜桥 · 箱梁与面层']
        m = o.data
        old = m.materials.find('V4 | 主楼板 · 白模')
        n = sum(p.material_index == old for p in m.polygons)
        assert old >= 0 and n == 6
        m.materials[old] = bpy.data.materials[FIELD]
        o[TAG] = '桥面层改用回廊同款细粒地坪。实景中桥面与回廊地面颜色一致 '+ATRIUM
        log.append((o.name, 'deck finish', n))


def skirting(rays, s, log):
    """Skirting for the two painted walls that had none. Follows the wall depth found by rays, stops at doors."""
    def runs(at, along, d, a, b, z):
        out, n = [], round((b-a)/.01)
        for i in range(n+1):
            t = a+(b-a)*i/n
            p = Vector((0, 0, z))
            p[along], p[1-along] = t, at
            name, mat, q, dist = rays.cast(p, d, 3)
            key = None if q is None or any(k in name for k in ('门扇', '门套', '中柱', '止口', '缝隙', '窗', '踢脚')) else round(q[1-along], 3)
            if out and (out[-1][2] == key or None not in (out[-1][2], key) and abs(out[-1][2]-key) < .003):
                out[-1][1] = t
            else:
                out.append([t, t, key])
        return [r for r in out if r[2] is not None and r[1]-r[0] > .03]
    for f, name, at, along, sign, a, b, z in (
            (3, 'ST_3F_斜挑厅_背墙踢脚', 3.0, 0, 1, 8.98, 25.83, 13.68), (3, 'ST_3F_西内墙_踢脚', 26.2, 1, -1, 24.6, 33.165, 13.662)):
        d = Vector((0, 0, 0))
        d[1-along] = sign
        pieces = runs(at, along, d, a, b, z+.05)
        assert pieces, name
        P = Shell()
        def put(mat, t0, t1, w0, w1, z0, z1):
            r = [(t0, w0), (t1, w0), (t1, w1), (t0, w1)]
            P.prism(mat, r if along == 0 else [(y, x) for x, y in r], z0, z1)
        for i, (t0, t1, w) in enumerate(pieces):
            t0, t1 = t0-.004, t1+.004
            for j, end in ((i-1, 0), (i+1, 1)):               # a deeper neighbour gets a return on this one's side
                if 0 <= j < len(pieces) and abs(pieces[j][1-end]-(t1 if end else t0)) < .03 and (pieces[j][2]-w)*sign > .01:
                    e = t1 if end else t0
                    lo, hi = (e, e+.016) if end else (e-.016, e)
                    put(BASE, lo, hi, w-sign*.016, pieces[j][2]-sign*.0161, z, z+.1)
            put(BASE, t0, t1, w-sign*.016, w, z, z+.1)
            put(GAP, t0, t1, w-sign*.005, w, z+.1, z+.108)
        o = P.make(name, bpy.data.collections[f'V6.7 | {f}F 墙面与地面'], '按同层走廊踢脚补齐', '踢脚高度和材质沿用同层，未核实')
        finish(o, '同层走廊墙脚做法', '按同层走廊踢脚补齐', '踢脚高度和材质沿用同层，未核实')
        log.append((name, len(pieces), 'runs', [[round(v, 3) for v in q] for q in pieces]))


RAIL = '南立面 | 拉丝不锈钢'
# Edges of the third-floor opening above the south stair: (start, end), slab on the left. The gap between is the stair head.
WELL = [[(42.50, 4.40), (43.83, 8.10), (45.36, 7.474)], [(47.12, 6.98), (46.32, 4.48)]]


def guard(log):
    """Guard rail around the open sides of the stair opening on 3F, 1.10 m high, bars not more than 0.11 m apart."""
    P = Parts()
    z, inset = 13.652, .06
    bars = 0
    for line in WELL:
        q = [Vector(p) for p in line]
        n = [Vector((-(b-a).y, (b-a).x)).normalized() for a, b in zip(q, q[1:])]
        path = [q[0]+n[0]*inset]+[q[i]+(n[i-1]+n[i])*inset/(1+n[i-1].dot(n[i])) for i in range(1, len(q)-1)]+[q[-1]+n[-1]*inset]
        path[0] += (path[1]-path[0]).normalized()*.11
        for h, r in ((1.075, .025), (.10, .012)):
            P.tube(RAIL, [(p.x, p.y, z+h) for p in path], r)
        for i, (a, b) in enumerate(zip(path, path[1:])):
            d = b-a
            u, w = d.normalized(), Vector((-d.y, d.x)).normalized()
            m = max(1, round(d.length/1.2))
            k = int(d.length/m/.115)+1                        # bars between two posts
            for j in range(m*k+1):
                if i and j == 0:
                    continue                                  # corner post stands already
                post = j % k == 0
                t, half, top = d.length*j/(m*k), .019 if post else .007, 1.058 if post else 1.056
                c = a+u*t
                ring = [c+u*x*half+w*y*half for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                P.prism(RAIL, ring, z if post else z+.09, z+top)
                if post:
                    P.prism(RAIL, [c+u*x*.04+w*y*.04 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z, z+.006)
                bars += 1
    name = 'ST_3F_南侧外梯平台_洞口护栏'
    o = P.make(name, bpy.data.collections['V6.2.1 | 3F 南入口'], (44.8, 6.4, z), '有护栏的依据为平面，样式推定', '护栏样式和材料未核实；洞口范围沿用 V3，与平面斜线不完全一致')
    finish(o, '三层平面 stream_69.jpg：平台南缘画斜向双线，只在梯口断开。样式沿用同一座梯的不锈钢扶手', '有护栏的依据为平面，样式推定',
           '护栏样式和材料未核实；洞口范围沿用 V3，与平面斜线不完全一致')
    log.append((name, bars, 'uprights'))


# ---------------------------------------------------------------- stage 4: source meshes
def material(name, colour, rough=.5, metal=0., source=ROOM):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value = m.roughness = rough
    b.inputs['Metallic'].default_value = m.metallic = metal
    m.diffuse_color = (*colour, 1)
    m['V681 类别'], m['映射说明'], m['V681 依据'] = '专项', '常量', f'照片目测取色 {source}'
    return m


def picture(name, file, glow=0.):
    """Label material. The picture sits on its own UV layer so that V64_Surface stays metric."""
    m = material(name, (.8, .8, .8), .38)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    im = bpy.data.images.load(str(file))
    im.name = Path(file).stem
    im.pack()
    im.filepath = im.filepath_raw = ''
    tex, uv = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeUVMap')
    tex.image, uv.uv_map = im, 'Label'
    tex.location, uv.location = (-350, 200), (-600, 200)
    nt.links.new(uv.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs[0], b.inputs['Base Color'])
    if glow:
        nt.links.new(tex.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = glow
    m['映射说明'] = '图案专用 UV：Label'
    return m


class Flat(Shell):
    """Parts drawn on a wall: x to the right, y up, z out of the wall. solid() returns a mesh facing local -Y."""

    def solid(self, name, label=None):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        assert all(e.is_manifold for e in bm.edges), name
        return self.store(name, bm, label)

    def store(self, name, bm, label=None):
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        for q in self.names:
            m.materials.append(bpy.data.materials[q])
        rects = []
        if label:                                             # picture faces: material name -> plan and texture rectangles
            rects = [(p.index, r) for p in m.polygons if p.normal.z > .99 for q, r in label.items() if self.names[p.material_index] == q]
        uv = [((v.co.x, v.co.y)) for v in m.vertices]
        m.transform(Matrix.Rotation(pi/2, 4, 'X'))            # y up -> z up, z out -> -y
        if rects:
            layer = m.uv_layers.new(name='UVMap' if SCREEN in self.names else 'Label')
            for i, ((x0, x1, y0, y1), (u0, u1, v0, v1)) in rects:
                for l in m.polygons[i].loop_indices:
                    x, y = uv[m.loops[l].vertex_index]
                    layer.data[l].uv = u0+(x-x0)/(x1-x0)*(u1-u0), v0+(y-y0)/(y1-y0)*(v1-v0)
        project(m)
        m.calc_loop_triangles()
        unfold(m)
        m.update()
        return m


def lettering(P, mat, text, x, y, size, depth, z=0., pitch=None):
    """Solid characters, one by one, from the bold gothic face used in the photo. Blender fills the outlines."""
    font = bpy.data.fonts.load('C:/Windows/Fonts/simhei.ttf', check_existing=True)
    if mat not in P.names:
        P.names.append(mat)
    slot = P.names.index(mat)
    for i, ch in enumerate(text):
        c = bpy.data.curves.new('t', 'FONT')
        c.font, c.body, c.size, c.resolution_u = font, ch, size*1.12, 2
        c.fill_mode, c.extrude = 'BOTH', depth/2
        o = bpy.data.objects.new('t', c)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        raw = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        bm = bmesh.new()
        bm.from_mesh(raw)
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(c)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        # Slivers along straight strokes: drop the middle point, both caps share it.
        bmesh.ops.dissolve_limit(bm, angle_limit=.002, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bad = [e for e in bm.edges if not e.is_manifold]
        assert not bad and all(f.calc_area() > 1e-10 for f in bm.faces), (ch, len(bad), min(f.calc_area() for f in bm.faces))
        lo, hi = [Vector([fn(v.co[k] for v in bm.verts) for k in range(3)]) for fn in (min, max)]
        px, py = (x, y+pitch*i) if pitch is not None and pitch < 0 else (x+(pitch or size)*i, y)
        shift = Vector((px, py, z+depth/2))-Vector(((lo.x+hi.x)/2, (lo.y+hi.y)/2, 0))
        new = {v: P.bm.verts.new(v.co+shift) for v in bm.verts}
        for f in bm.faces:
            P.bm.faces.new([new[v] for v in f.verts]).material_index = slot
        bm.free()


def star(P, mat, cx, cy, r, turn, z0, z1):
    ring = [(cx+q*cos(turn+pi*i/5), cy+q*sin(turn+pi*i/5)) for i in range(10) for q in [r if i % 2 == 0 else r*.381966]]
    P.prism(mat, ring, z0, z1)


def sources():
    """Shared meshes. Sizes read off the classroom photo against the 5.4 m board, rounded to 10 mm."""
    from math import atan2
    letter = material('ST_专项_标语橙红', (.52, .085, .028), .45)
    deep = material('ST_专项_标语深红', (.21, .012, .02), .45)
    flag, gold = material('ST_专项_国旗红', (.72, .012, .008), .55), material('ST_专项_国旗黄', (.95, .69, .01), .55)
    sign = picture('ST_专项_房间标识', OUT/'ST_房间标识.png')
    exit_ = picture('ST_专项_低位疏散标志', OUT/'ST_低位疏散标志.png', 1.6)
    out = {}

    P = Flat()                                                # board frame: origin bottom centre of the board
    lettering(P, letter.name, '读书明理', -1.83, 1.53, .21, .012, pitch=.31)
    lettering(P, letter.name, '做人成才', .90, 1.53, .21, .012, pitch=.31)
    out['标语'] = P.solid('ME_教室_读书明理做人成才')

    P = Flat()                                                # 0.48 x 0.32 m, stars on the 30 x 20 grid of the flag law
    P.box(flag.name, -.24, .24, 1.37, 1.69, 0, .004)
    k = .016
    big = (-.24+5*k, 1.69-5*k)
    star(P, gold.name, *big, 3*k, pi/2, .004, .0052)
    for i, j in ((10, 2), (12, 4), (12, 7), (10, 9)):
        c = (-.24+i*k, 1.69-j*k)
        star(P, gold.name, *c, k, atan2(big[1]-c[1], big[0]-c[0]), .004, .0052)
    out['国旗'] = P.solid('ME_教室_国旗')

    P = Flat()                                                # wall speaker, origin at its centre
    P.box(GREY, -.03, .03, -.05, .05, 0, .06)
    P.box(BLACK, -.12, .12, -.145, .145, .06, .25)
    P.box(GREY, -.108, .108, -.133, .133, .25, .256)
    out['音箱'] = P.solid('ME_教室_壁挂音箱')

    P = Flat()                                                # 55 inch side display
    P.box(GREY, -.2, .2, -.15, .15, -.003, .045)            # the screen edge clears the tile dado, the bracket sits on the paint
    P.box(BLACK, -.62, .62, -.355, .355, .045, .085)
    P.box(SCREEN, -.605, .605, -.34, .34, .085, .086)
    out['副屏'] = P.solid('ME_教室_副屏', {SCREEN: ((-.605, .605, -.34, .34), (0, 1, 0, 1))})

    P = Flat()                                                # three 86 mm boxes under the side display
    for x in (-.42, -.2, .3):
        P.box(SHELL, x-.043, x+.043, -.043, .043, 0, .009)
        P.box(SHELL, x-.036, x+.036, -.036, .036, .009, .0105)
    out['插座'] = P.solid('ME_教室_插座面板')

    P = Flat()                                                # white electrical box left of the board
    P.box(SHELL, -.16, .16, -.11, .11, 0, .012)
    P.box(SHELL, -.15, .15, -.1, .06, .012, .016)
    P.box(GREY, -.02, .02, .075, .09, .012, .015)
    out['配电箱'] = P.solid('ME_教室_墙面配电箱')

    P = Flat()                                                # slogan board on the side wall
    P.box(SHELL, -.24, .27, -.52, .52, .012, .03)
    P.box(deep.name, -.31, -.25, -.42, .36, .004, .024)
    for y0, y1, x0, x1 in ((.555, .575, -.29, .20), (-.575, -.555, -.29, .20)):
        P.box(letter.name, x0, x1, y0, y1, 0, .014)
    for x0, x1, y0, y1 in ((-.29, -.27, .362, .555), (.18, .20, .521, .555), (-.29, -.27, -.555, -.422), (.18, .20, -.555, -.521)):
        P.box(letter.name, x0, x1, y0, y1, 0, .014)
    lettering(P, letter.name, '入室即', .13, .34, .125, .008, .03, pitch=-.155)
    lettering(P, letter.name, '入座即', -.06, .20, .125, .008, .03, pitch=-.155)
    lettering(P, deep.name, '静', .13, -.145, .15, .008, .03)
    lettering(P, deep.name, '学', -.06, -.285, .15, .008, .03)
    out['标语牌'] = P.solid('ME_教室_入室即静入座即学')

    for i, text in enumerate(LABELS):                         # 190 x 110 mm door plates, one mesh per wording
        P = Flat()
        P.box(sign.name, -.095, .095, -.055, .055, 0, .004)
        v = 1-(i+1)/8, 1-i/8
        out[text] = P.solid('ME_门牌_'+text, {sign.name: ((-.095, .095, -.055, .055), (0, 1, *v))})

    P = Flat()
    P.box(STEEL, -.175, .175, -.075, .075, 0, .006)
    P.box(exit_.name, -.165, .165, -.065, .065, .006, .009)
    out['低位疏散'] = P.solid('ME_低位疏散标志', {exit_.name: ((-.165, .165, -.065, .065), (0, 1, 0, 1))})
    return out


LABELS = ('专业教室', '实验室', '阶梯教室', '图书馆', '辅助用房', '卫生间', '楼梯间')


# ---------------------------------------------------------------- stage 4: placing
class Place:
    def __init__(self, s, rays, log):
        self.s, self.rays, self.log = s, rays, log
        self.mesh = sources()
        self.count = Counter()
        self.missed = []

    def flat(self, p, right, out, half, clear=.12, skip=(), step=.012):
        """Back rectangle on one flat wall? Rays run from `clear` in front. The tile dado stands a few millimetres proud
        of the paint, so `step` is allowed and the nearest face carries the fitting. Returns the wall depth offset."""
        depth = []
        names = set()
        for u in (-1, -.5, 0, .5, 1):
            for v in (-1, 0, 1):
                q = p+right*(half[0]*u)+Vector((0, 0, half[1]*v))+out*clear
                name, mat, hit, t = self.rays.cast(q, -out, clear+.06, skip)
                if hit is None or any(k in mat for k in ('玻璃', '窗框', '型材', '门套', '平板')):
                    return None
                depth.append(t-clear)
                names.add(name)
        return (min(depth), names) if max(depth)-min(depth) < step else None

    def put(self, key, name, p, out, col, source, sure, unknown, parent=None):
        o = bpy.data.objects.new(name, self.mesh[key])
        col.objects.link(o)
        right = Vector((-out.y, out.x, 0))                    # local -Y faces the room
        m = TURNED @ Matrix.Translation(p+Vector((-70, 50, 0))) @ Matrix((right, -out, (0, 0, 1))).transposed().to_4x4()
        if parent:
            o.parent = parent
            o.matrix_parent_inverse = Matrix()
            o.matrix_basis = parent.matrix_world.inverted() @ m
        else:
            o.matrix_world = m
        finish(o, source, sure, unknown)
        self.count[key] += 1
        return o

    def fronts(self):
        photo = f'雨花校区教室正面照片 {ROOM}'
        sure = '照片可见，尺寸按 5.4 m 白板估读'
        unknown = '照片未标注楼栋和房间号，STREAM 各室是否相同未核实'
        for b in sorted((o for o in self.s.objects if '固定板与轨道' in o.name), key=lambda o: o.name):
            room = re.match(r'(?:SM_V\d+_)?(\dF)_(.+?)_白板', b.name)
            f, room = (room[1], room[2].replace(' ', '')) if room else ('2F', 'N4')
            origin = local(b.matrix_world.translation)
            out = (TURN.transposed()@(b.matrix_world.to_3x3()@Vector((0, -1, 0)))).normalized()
            right = Vector((-out.y, out.x, 0))
            col = b.users_collection[0]
            def fit(key, spots, half, clear, step=.012):
                """First spot whose back is flat. Spots are (right, up) in the board frame."""
                for x, z in spots:
                    q = self.flat(origin+right*x+Vector((0, 0, z)), right, out, half, clear, step=step)
                    if q:
                        return self.put(key, f'ST_{f}_{room}_{key}', origin+right*x+Vector((0, 0, z))-out*q[0], out, col, photo, sure, unknown)
                self.missed.append((f, room, key))
            # Lettering and flag keep the board frame as origin, so test their real extent.
            wide = self.flat(origin+Vector((0, 0, 1.53)), right, out, (1.95, .17), .10)
            for key in ('标语', '国旗'):
                if wide:
                    self.put(key, f'ST_{f}_{room}_{key}', origin-out*wide[0], out, col, photo, sure, unknown)
                else:
                    self.missed.append((f, room, key))
            for sg, name in ((-1, '左'), (1, '右')):
                near = [2.86+.05*i for i in range(9)] if sg < 0 else [3.4, 3.2, 3.0, 2.86]
                o = fit('音箱', [(sg*x, z) for z in (1.5, 1.42) for x in near], (.125, .15), .3, .003)
                if o:
                    o.name = f'ST_{f}_{room}_音箱{name}'
            tv = fit('副屏', [(x, .62) for x in (3.42, 3.36, 3.5)], (.63, .36), .14)
            if tv:
                x = (local(tv.matrix_world.translation)-origin).dot(right)
                fit('插座', [(x, .19)], (.47, .05), .1)
            fit('配电箱', [(-x, .36) for x in (2.95, 3.05, 3.2)], (.165, .115), .1)
            # Side wall on the pupils' left, then right, from the front corner backwards.
            done = False
            for sg in (-1, 1):
                side = right*sg
                start = origin+out*1.2+Vector((0, 0, 1.3))
                name, mat, hit, t = self.rays.cast(start, side, 12)
                if hit is None or done:
                    continue
                for i in range(60):
                    p = origin+out*(.5+.12*i)+side*t+Vector((0, 0, 1.03))
                    r = Vector((side.y, -side.x, 0))
                    q = self.flat(p, r, -side, (.33, .59), .35)
                    if q and abs(q[0]) < .05:
                        self.put('标语牌', f'ST_{f}_{room}_标语牌', p+side*q[0], -side, col, photo, sure, unknown)
                        done = True
                        break
            if not done:
                self.missed.append((f, room, '标语牌'))

    def rooms(self, frame):
        """Floor names on the two sides of a door."""
        c = local(frame.matrix_world.translation)
        n = (TURN.transposed()@(frame.matrix_world.to_3x3()@Vector((0, 1, 0)))).normalized()
        found = []
        for sg in (1, -1):
            hit = ''
            for d in (.45, .7, 1.):
                name, _, q, _ = self.rays.cast(c+n*sg*d+Vector((0, 0, 1.)), (0, 0, -1), 1.4)
                if q is not None and abs(q.z-c.z) < .7:
                    hit = name
                    break
            found.append((n*sg, hit))
        return c, found

    def plates(self):
        wet = {re.match(r'SM_V67_(\dF_.+?)_水槽柜', o.name)[1] for o in self.s.objects if '_水槽柜_' in o.name}
        def label(floor):
            r = re.match(r'GEO-V6\.\S+ (\dF) (.+?)(内室)? \| ', floor)
            if '教室 | 水磨石' in floor or '北侧教室' in floor:
                return '专业教室'
            if not r or '走廊' in r[2]:
                return ''
            for k, v in (('阶梯教室', '阶梯教室'), ('图书馆', '图书馆'), ('卫生间', '卫生间'), ('楼梯间', '楼梯间'), ('辅助', '辅助用房')):
                if k in r[2]:
                    return v
            if re.fullmatch(r'[NSWEC]\d', r[2]):
                return '实验室' if f'{r[1]}_{r[2]}' in wet else '专业教室'
            return ''
        public = lambda n: any(k in n for k in ('走廊', '回廊', '铺装', '地坪')) and '教室' not in n
        self.stairs = []
        for frame in sorted((o for o in self.s.objects if o.type == 'MESH' and o.name.endswith('门套') and '电梯' not in o.name), key=lambda o: o.name):
            c, sides = self.rooms(frame)
            outer = [d for d, n in sides if public(n)]
            inner = [label(n) for d, n in sides if not public(n)]
            tag = frame.name.split(' ')[1]
            if len(outer) != 1 or not inner or not inner[0]:
                self.log.append(('door without plate', tag, [n for _, n in sides]))
                continue
            out, text = outer[0], inner[0]
            floor = max(f for f, z in FFL.items() if z < c.z+.6)
            if text == '楼梯间':
                self.stairs.append((floor, tag, c, out, frame))
            right = Vector((-out.y, out.x, 0))
            leaves = sorted((o for o in frame.children if o.name.endswith('门扇')), key=lambda o: local(o.matrix_world@Vector([sum(v[i] for v in o.bound_box)/8 for i in range(3)])).dot(right))
            leaf = leaves[-1]                                 # right-hand leaf as seen from the corridor
            xs = [local(leaf.matrix_world@Vector(v)).dot(right) for v in leaf.bound_box]
            a, b = min(xs), max(xs)
            ok = False
            for z in (1.6, 1.68, 1.5, 1.76):
                for t in (.74, .8, .68, .24, .3, .5):         # photo: upper part of the leaf near the latch
                    p = right*(a+(b-a)*t)+out*c.dot(out)+Vector((0, 0, c.z+z))
                    q = self.leaf_flat(p, right, out, leaf.name)
                    if q is not None:
                        self.put(text, f'ST_{floor}F_{tag}_{leaf.name.split()[-2]}门扇_门牌', p+out*(.3-q), out, leaf.users_collection[0],
                                 f'四层北侧门扇上的浅色小牌 {ATRIUM}', '位置和大小按照片估读，文字按平面用途填写',
                                 '照片看不清牌面文字，房间编号未知', leaf)
                        ok = True
                        break
                if ok:
                    break
            if not ok:
                self.missed.append((f'{floor}F', tag, '门牌'))

    def leaf_flat(self, p, right, out, leaf):
        depth = []
        for u in (-1, -.5, 0, .5, 1):
            for v in (-1, 0, 1):
                name, mat, q, t = self.rays.cast(p+right*u*.1+Vector((0, 0, v*.06))+out*.3, -out, .5)
                if name != leaf or '平板' not in mat:
                    return None
                depth.append(t)
        return min(depth) if max(depth)-min(depth) < .002 else None

    def exits(self):
        old = [o for o in self.s.objects if o.type == 'MESH' and ('门顶指示' in o.name or '疏散指示' in o.name)]
        spots = [local(o.matrix_world@Vector([sum(v[i] for v in o.bound_box)/8 for i in range(3)])) for o in old]
        src = self.s.objects['GEO-V6.2 W01 门顶指示']
        self.mesh['门顶疏散'] = m = src.data.copy()
        m.name = 'ME_门顶疏散标志'
        m.transform(Matrix.Translation((0, .008, -2.64)))     # origin at the back centre
        m.update()
        for floor, tag, c, out, frame in self.stairs:
            right = Vector((-out.y, out.x, 0))
            if any((q-c).to_2d().length < 1. and 0 < q.z-c.z < 3.5 for q in spots):
                continue
            for z in (2.56, 2.62, 2.7):
                p = c+out*.1+Vector((0, 0, z))
                q = self.flat(p, right, out, (.19, .082), .3)
                if q:
                    self.put('门顶疏散', f'ST_{floor}F_{tag}_门顶疏散标志', p-out*q[0], out, self.col(floor),
                             f'四层楼梯间门上方的绿色标志 {ATRIUM}', '照片可见一处，其余梯门类推', '灯具型号和安装高度未核实')
                    break
            else:
                self.missed.append((f'{floor}F', tag, '门顶疏散'))
        for floor, rows in WINDOWS.items():                   # low signs below the corridor windows, as on 4F north
            for i, (ax, w, at, n) in enumerate(rows, 1):
                base = Vector((X(at), Y(w), FFL[floor]+.42)) if ax == 'H' else Vector((X(w), Y(at), FFL[floor]+.42))
                nrm = Vector((0, 1, 0)) if ax == 'H' else Vector((1, 0, 0))
                for sg in (1, -1):
                    out = nrm*sg
                    name, _, q, _ = self.rays.cast(base+out*.7+Vector((0, 0, .6)), (0, 0, -1), 1.6)
                    if q is None or not any(k in name for k in ('走廊', '回廊', '铺装', '地坪')) or '教室' in name:
                        continue
                    right = Vector((-out.y, out.x, 0))
                    for d in (0, .3, -.3, .6, -.6):
                        p = base+right*d+out*.12
                        q = self.flat(p, right, out, (.18, .08), .25)
                        if q:
                            self.put('低位疏散', f'ST_{floor}F_走廊_低位疏散标志{i:02}', p-out*q[0], out, self.col(floor),
                                     f'四层北廊高窗下方的低位绿色标志 {ATRIUM}', '照片可见两处，其余高窗下类推', '指示方向和型号未核实')
                            break
                    else:
                        self.missed.append((f'{floor}F', f'高窗{i}', '低位疏散'))
                    break

    def ceiling_guns(self):
        """Two automatic water cannons on red pipes under the north wall of the atrium, as in the fourth-floor photo."""
        P = Parts()
        n = 0
        for x in (39.55, 47.7):
            z = 22.12                                     # the wall ends at 21.95 m, the opening is below
            name, mat, q, t = self.rays.cast((x, 37.2, z), (0, 1, 0), 6)
            if q is None or not all(abs(self.rays.cast((x+dx, 37.2, z+dz), (0, 1, 0), 6)[3]-t) < .01 for dx in (-.12, .12) for dz in (-.02, .2, .52)):
                self.missed.append(('4F', f'x={x}', '消防水炮'))
                continue
            y = q.y
            P.tube(RED, [(x, y-.07, z+.52), (x, y-.07, z+.08)], .024)
            for dz in (.16, .42):
                P.box(RED, x-.03, x+.03, y-.05, y, z+dz-.012, z+dz+.012)
            P.box(SHELL, x-.075, x+.075, y-.145, y-.005, z-.02, z+.08)
            P.tube(SHELL, [(x, y-.075, z-.02), (x, y-.075, z-.15)], .055)
            P.tube(STEEL, [(x, y-.075, z-.12), (x, y-.30, z-.21)], .022)
            n += 1
        if n:
            o = P.make('ST_4F_中庭_自动消防水炮', self.col(4), (43.6, 40, 22.1), '照片可见两处，外形简化', '型号、管径和安装高度未核实', source=ATRIUM)
            finish(o, f'四层实景：中庭北墙下方的红色立管和白色炮体 {ATRIUM}', '照片可见两处，外形简化', '型号、管径和安装高度未核实')
            self.count['消防水炮'] += n

    def col(self, floor):
        name = f'ST_{floor}F_标识'
        c = bpy.data.collections.get(name)
        if not c:
            c = bpy.data.collections.new(name)
            bpy.data.collections[f'V6.7 | {floor}F 室内装修'].children.link(c)
        return c


def dress(s):
    """All V6.9 geometry on an opened V6.8.9 model. Returns the log."""
    log = []
    rays = Rays()
    surfaces(s, rays, log)
    skirting(rays, s, log)
    edges(s, log)
    guard(log)
    P = Place(s, rays, log)
    P.fronts()
    P.plates()
    P.exits()
    P.ceiling_guns()
    for m in [m for m in P.mesh.values() if not m.users]:
        bpy.data.meshes.remove(m)
    for f in [f for f in bpy.data.fonts if not f.users]:
        bpy.data.fonts.remove(f)
    log.append(('placed', dict(P.count)))
    log.append(('left out', P.missed))
    bpy.context.view_layer.update()
    return log


if __name__ == '__main__':                                    # trial: build in memory, save a scratch copy
    s = read('STREAM', OLD)
    for row in dress(s):
        print('EDIT', row, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=True)
