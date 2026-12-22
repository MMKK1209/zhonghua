"""V6.8.7. Reorder the dogleg stairs to the plans, close the landings and open the well above them.

Incremental: reads the V6.8.6 pair, writes only STREAM_V6_8_7 and Zhonghua_Yuhua_V6_8_7.
Run from Blender in background. Every edit is on closed axis-aligned boxes in the
building's local frame (the building is turned -15 degrees about Z).
"""
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_6 import ROOT, STEMS, NEW as OLD, read, path, local
from stream_v6_8_1 import UV, unfold
from surfaces_v6_8_1 import PITCH
from stream_v6 import world, TURN
from audit_v6_8_7 import Scene, CORE, UP_HALF, FFL, box, overlaps
from collections import Counter

NEW = 'V6_8_7'
OUT = ROOT/'previews'/NEW
EPS = 1e-4  # float32 vertices 80 m from the origin, turned 15 degrees
STAIR = 'GEO-V4 {}F | 待核 · 双跑梯体量'
SLAB = 'GEO-V4 {}F | 主楼板与留洞'
WALL = 'GEO-V4 1F | 西侧及西内区隔墙'
WALL_SKIN = 'GEO-V6.7 1F 楼梯间 02 | 墙面与踢脚'
NOTE = ('平面 stream_68、69 在四个梯间均把「上」标在另一半梯段，一层平面只画该梯段。'
        '本版按图互换两跑位置，中间平台延至外墙面，平台上方楼板及上下饰面开洞，'
        '使平台净高由上一层平台底面控制。步数、踏步高宽、梯井宽和侧墙留缝沿用白模值，扶手仍未建。')
WALL_NOTE = '一层平面此墙为首跑北侧隔墙。按镜像后的梯段和平台底面收成阶梯形墙顶，不再穿过中间平台。'
SLAB_NOTE = '中间平台上方开洞，与原有梯段洞口连通。墙内楼板边保留。'


class Boxes:
    """bmesh of one object, with box components measured in the building frame."""

    def __init__(self, o):
        assert o.data.users == 1, o.name
        self.o, self.m = o, o.data
        self.M, self.inv = o.matrix_world.copy(), o.matrix_world.inverted()
        self.bm = bmesh.new()
        self.bm.from_mesh(self.m)
        self.uv = list(self.bm.loops.layers.uv.values())

    def at(self, v):
        return local(self.M@v.co)

    def put(self, v, p):
        v.co = self.inv@world(p)

    def boxes(self):
        bm = self.bm
        bm.faces.ensure_lookup_table()
        out, seen = [], set()
        for f in bm.faces:
            if f in seen:
                continue
            group, stack = {f}, [f]
            while stack:
                for e in stack.pop().edges:
                    for g in e.link_faces:
                        if g not in group:
                            group.add(g)
                            stack.append(g)
            seen |= group
            verts = {v for g in group for v in g.verts}
            pts = [self.at(v) for v in verts]
            lo = Vector([min(c) for c in zip(*pts)])
            hi = Vector([max(c) for c in zip(*pts)])
            box = len(group) == 6 and len(verts) == 8 and all(
                all(min(abs(p[i]-lo[i]), abs(p[i]-hi[i])) < EPS for i in range(3)) for p in pts)
            out.append(dict(faces=group, verts=verts, lo=lo, hi=hi, box=box,
                            first=min(g.index for g in group)))
        return out

    def copy(self, comp):
        geom = list(comp['verts'])+list({e for v in comp['verts'] for e in v.link_edges})+list(comp['faces'])
        new = bmesh.ops.duplicate(self.bm, geom=geom)['geom']
        verts = {v for v in new if isinstance(v, bmesh.types.BMVert)}
        faces = {f for f in new if isinstance(f, bmesh.types.BMFace)}
        return dict(verts=verts, faces=faces, lo=comp['lo'].copy(), hi=comp['hi'].copy(), box=True)

    def move(self, comp, axis, hi_side, value):
        """Move one face of a box along an axis. Extrapolate every UV layer along the edges."""
        verts = comp['verts']
        ref = comp['hi'] if hi_side else comp['lo']
        moving = {v for v in verts if abs(self.at(v)[axis]-ref[axis]) < EPS}
        assert len(moving) == 4
        uvs = {}
        for v in moving:
            p = self.at(v)
            for loop in v.link_loops:
                partner = None
                for other in loop.face.loops:
                    q = self.at(other.vert)
                    if other.vert not in moving and all(abs(q[i]-p[i]) < EPS for i in range(3) if i != axis):
                        partner = other
                if partner is None:
                    continue
                c = self.at(partner.vert)[axis]
                t = (value-c)/(p[axis]-c)
                uvs[loop] = [partner[layer].uv+(loop[layer].uv-partner[layer].uv)*t for layer in self.uv]
        for loop, values in uvs.items():
            for layer, uv in zip(self.uv, values):
                loop[layer].uv = uv
        for v in moving:
            p = self.at(v)
            p[axis] = value
            self.put(v, p)
        (comp['hi'] if hi_side else comp['lo'])[axis] = value

    def shaped(self, comp, lo, hi):
        new = self.copy(comp)
        for axis in range(3):
            # Order the moves so a box never collapses on the way.
            if lo[axis] >= new['hi'][axis]-EPS:
                self.move(new, axis, True, hi[axis])
                self.move(new, axis, False, lo[axis])
            else:
                self.move(new, axis, False, lo[axis])
                self.move(new, axis, True, hi[axis])
        return new

    def kill(self, comp):
        bmesh.ops.delete(self.bm, geom=list(comp['verts']), context='VERTS')

    def cut(self, comp, rect):
        """Remove a plan rectangle from a box. Return the remaining pieces."""
        lo, hi = comp['lo'], comp['hi']
        (x0, y0), (x1, y1) = rect
        if not (x0 < hi.x-EPS and x1 > lo.x+EPS and y0 < hi.y-EPS and y1 > lo.y+EPS):
            return None
        pieces = []
        if x0 > lo.x+EPS:
            pieces.append(((lo.x, lo.y), (x0, hi.y)))
        if x1 < hi.x-EPS:
            pieces.append(((x1, lo.y), (hi.x, hi.y)))
        mx0, mx1 = max(lo.x, x0), min(hi.x, x1)
        if y0 > lo.y+EPS:
            pieces.append(((mx0, lo.y), (mx1, y0)))
        if y1 < hi.y-EPS:
            pieces.append(((mx0, y1), (mx1, hi.y)))
        out = [self.shaped(comp, Vector((a[0], a[1], lo.z)), Vector((b[0], b[1], hi.z))) for a, b in pieces]
        self.kill(comp)
        return out

    def finish(self, note):
        bm = self.bm
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), self.o.name
        for f in bm.faces:
            assert f.calc_area() > 1e-9, self.o.name
        bm.to_mesh(self.m)
        bm.free()
        reproject(self.m)
        unfold(self.m)
        self.m.update()
        self.o['V6.8.7 复核'] = note


def reproject(mesh):
    """Same metric layer as stream_v6_8_1.project, written in place to keep layer order."""
    layer = mesh.uv_layers[UV]
    coords = np.empty((len(mesh.loops), 2), np.float32)
    for face in mesh.polygons:
        n = face.normal.normalized()
        u = Vector((-n.y, n.x, 0))
        if u.length < .00001:
            u = Vector((1, 0, 0))
        u.normalize()
        v = n.cross(u).normalized()
        for i in face.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            coords[i] = p.dot(u)/PITCH, p.dot(v)/PITCH
    layer.data.foreach_set('uv', coords.ravel())
    mesh.update()


def core_of(c):
    x, y = (c['lo'].x+c['hi'].x)/2, (c['lo'].y+c['hi'].y)/2
    for k, (X, Y) in CORE.items():
        if X[0] < x < X[1] and Y[0] < y < Y[1]:
            return k


def layout(comps):
    """Landing, flights, run and side axes, well centre."""
    land = [c for c in comps if min(c['hi'][i]-c['lo'][i] for i in (0, 1)) > .5]
    assert len(land) == 1
    land = land[0]
    steps = sorted((c for c in comps if c is not land), key=lambda c: c['hi'].z)
    first = steps[0]
    run = 0 if first['hi'].x-first['lo'].x < first['hi'].y-first['lo'].y else 1
    side = 1-run
    centre = (max(c['hi'][side] for c in steps)+min(c['lo'][side] for c in steps))/2
    up = [c for c in steps if c['hi'].z < land['hi'].z-.01]
    direction = 1 if up[-1]['lo'][run] > up[0]['lo'][run] else -1
    half = 1 if (first['lo'][side]+first['hi'][side])/2 > centre else -1
    return dict(land=land, steps=steps, run=run, side=side, centre=centre, direction=direction, half=half)


def extension(sc, lay):
    """Plan rectangles from the landing's outer edge to the first surface beyond it.
    Rays at three heights every 20 mm, edges refined to 0.5 mm, door parts kept 10 mm clear."""
    land, run, side, d = lay['land'], lay['run'], lay['side'], lay['direction']
    edge = land['hi'][run] if d > 0 else land['lo'][run]
    zs = (land['lo'].z+.01, (land['lo'].z+land['hi'].z)/2, land['hi'].z-.01)

    def reach(t):
        best = None
        for z in zs:
            p = Vector((0, 0, z))
            # Start 1 mm outside the landing's outer face.
            p[run], p[side] = edge+d*.001, t
            dv = Vector((0, 0, 0))
            dv[run] = d
            n, q, _, _ = sc.cast(p, dv, 3)
            assert n, (t, z)
            gap = abs(q[run]-edge)
            if ' D' in n and any(k in n for k in ('门扇', '门套', '过门条', '止口', '导轨', '滑块', '连杆')):
                gap -= .010
            best = gap if best is None else min(best, gap)
        return round(best, 4)

    a, b = land['lo'][side]+.0005, land['hi'][side]-.0005
    n = int((b-a)/.02)
    ts = [a+(b-a)*i/n for i in range(n+1)]
    vals = [reach(t) for t in ts]
    pieces = []
    start = 0
    for i in range(1, len(ts)+1):
        if i == len(ts) or abs(vals[i]-vals[start]) > .003:
            pieces.append([ts[start], ts[i-1], min(vals[start:i])])
            start = i
    # Refine each boundary by bisection. The nearer limit takes the boundary.
    for p, q in zip(pieces, pieces[1:]):
        lo_t, hi_t = p[1], q[0]
        for _ in range(12):
            mid = (lo_t+hi_t)/2
            if abs(reach(mid)-p[2]) <= .003:
                lo_t = mid
            else:
                hi_t = mid
        cut = hi_t+.0005 if p[2] < q[2] else lo_t-.0005
        p[1] = q[0] = cut
    pieces[0][0], pieces[-1][1] = land['lo'][side], land['hi'][side]
    # Window reveals and recesses read deeper than the wall face. Stop at the face that
    # covers most of the edge; nearer limits (columns, door parts) still apply.
    widths = {}
    for t0, t1, gap in pieces:
        widths[round(gap, 2)] = widths.get(round(gap, 2), 0)+t1-t0
    plane = max(widths, key=widths.get)
    plane = max(gap for t0, t1, gap in pieces if round(gap, 2) == plane)
    for p in pieces:
        p[2] = min(p[2], plane)
    merged = []
    for p in pieces:
        if merged and abs(merged[-1][2]-p[2]) < 1e-6:
            merged[-1][1] = p[1]
        else:
            merged.append(p)
    pieces = merged
    rects = []
    for t0, t1, gap in pieces:
        if gap < .003:
            continue
        lo, hi = land['lo'].copy(), land['hi'].copy()
        lo[side], hi[side] = t0, t1
        if d > 0:
            lo[run], hi[run] = edge, edge+gap
        else:
            lo[run], hi[run] = edge-gap, edge
        rects.append((lo, hi))
    return rects


DOOR = 'GEO-V6.7 D167 '
BRIDGE = 'GEO-教学区 | 办公长廊及短桥'
FACE = .21  # inner face of the west gable finish
BRIDGE_NOTE = ('全校版西区办公长廊两层桥面板原伸过 STREAM 西山墙内饰面约 0.49 m，与 STREAM 楼板重叠。'
               'V6.8.7 西梯平台上方开洞后露出，截至山墙内饰面。')


def trim_bridge(s, log):
    """Whole-campus file only: the west office link's two deck slabs ran 0.49 m into STREAM.
    The campus is not square to STREAM, so cut each slab on the gable's inner plane and cap it."""
    if BRIDGE not in s.objects:
        return
    o = s.objects[BRIDGE]
    B = Boxes(o)
    hit = [c for c in B.boxes() if c['hi'].x > FACE+EPS]
    assert len(hit) == 2 and all(len(c['faces']) == 6 and c['lo'].x < FACE and c['hi'].z-c['lo'].z < .5 for c in hit), \
        [(c['first'], tuple(c['lo']), tuple(c['hi'])) for c in hit]
    inv = o.matrix_world.inverted()
    co = inv@world(Vector((FACE, 0, 0)))
    no = (o.matrix_world.to_3x3().transposed()@(world(Vector((1, 0, 0)))-world(Vector((0, 0, 0))))).normalized()
    bm = B.bm
    for c in hit:
        slot = next(iter(c['faces'])).material_index
        assert all(f.material_index == slot for f in c['faces'])
        geom = list(c['verts'])+list({e for v in c['verts'] for e in v.link_edges})+list(c['faces'])
        cut = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no, clear_outer=True)
        edges = [e for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        cap = bmesh.ops.edgeloop_fill(bm, edges=edges)['faces']
        assert len(cap) == 1
        cap[0].material_index = slot
        log.append(('bridge', BRIDGE, c['first'], round(c['hi'].x, 3), round(c['lo'].z, 3), round(c['hi'].z, 3)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.to_mesh(B.m)
    bm.free()
    if UV in B.m.uv_layers:
        reproject(B.m)
        unfold(B.m)
    B.m.update()
    check = Boxes(o)
    worst = max(c['hi'].x for c in check.boxes())
    check.bm.free()
    assert worst <= FACE+.001, worst
    o['V6.8.7 复核'] = BRIDGE_NOTE


def door_clear(s, rects, lay):
    """First-floor east landing over D167. The leaves open inwards in this model (the plan draws
    them outwards, see the D167 note). Over the leaf width the extension keeps 10 mm above the
    leaves and closer arms at every opening and stops 5 mm short of the fixed closer rails."""
    parts = [o for o in s.objects if o.name.startswith(DOOR) and o.type == 'MESH']
    if not parts or not rects:
        return rects
    run, side = lay['run'], lay['side']
    def bounds(o):
        pts = [local(o.matrix_world@Vector(c)) for c in o.bound_box]
        return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
    span = [bounds(o) for o in parts]
    y0 = min(b[0][side] for b in span)
    y1 = max(b[1][side] for b in span)
    if min(lo.z for lo, _ in rects) > max(b[1].z for b in span)+.05:
        return rects
    if not any(lo[side] < y1 and hi[side] > y0 and lo[run] < max(b[1][run] for b in span) and hi[run] > min(b[0][run] for b in span)
               for lo, hi in rects):
        return rects
    moving = [bounds(o) for o in parts if o.name.endswith(('门扇', '连杆', '滑块'))]
    fixed = [bounds(o) for o in parts if not o.name.endswith(('门扇', '连杆', '滑块'))]
    floor = max(b[1].z for b in moving)+.01
    stop = min(b[0][run] for b in fixed)-.005
    out = []
    for lo, hi in rects:
        if lo[side] >= y1 or hi[side] <= y0:
            out.append((lo, hi))
            continue
        for a, b in ((lo[side], y0), (y1, hi[side])):
            if b-a > 1e-4:
                l, h = lo.copy(), hi.copy()
                l[side], h[side] = a, b
                out.append((l, h))
        l, h = lo.copy(), hi.copy()
        l[side], h[side] = max(lo[side], y0), min(hi[side], y1)
        h[run] = min(h[run], stop)
        l.z = max(l.z, floor)
        assert h.z-l.z > .1
        out.append((l, h))
    # Merge neighbours with the same section and drop slivers under 5 mm left by the ray pieces.
    out.sort(key=lambda r: r[0][side])
    merged = []
    for l, h in out:
        if merged and abs(merged[-1][1][run]-h[run]) < 1e-6 and abs(merged[-1][0].z-l.z) < 1e-6 \
                and abs(merged[-1][1][side]-l[side]) < 1e-4:
            merged[-1][1][side] = h[side]
        else:
            merged.append((l.copy(), h.copy()))
    return [(l, h) for l, h in merged if h[side]-l[side] >= .005]


def build(stem):
    s = read(stem, OLD)
    sc = Scene(s)
    log = []
    # 1. Measure from the unchanged file.
    plan = {}
    for f in (1, 2, 3):
        B = Boxes(s.objects[STAIR.format(f)])
        groups = {}
        for c in B.boxes():
            assert c['box'], (f, c['first'])
            groups.setdefault(core_of(c), []).append(c)
        assert sorted(groups) == sorted(CORE)
        for k, comps in groups.items():
            lay = layout(comps)
            axis, want = UP_HALF[k]
            assert lay['side'] == axis and lay['half'] == -want, (f, k)
            plan[f, k] = dict(lay=lay, ext=extension(sc, lay))
        B.bm.free()
    # 2. Stairs: mirror each core about its well centre and add the landing extensions.
    zones = {}
    for f in (1, 2, 3):
        B = Boxes(s.objects[STAIR.format(f)])
        groups = {}
        for c in B.boxes():
            groups.setdefault(core_of(c), []).append(c)
        for k, comps in groups.items():
            ref = plan[f, k]['lay']
            side, centre = ref['side'], ref['centre']
            for c in comps:
                for v in c['verts']:
                    p = B.at(v)
                    p[side] = 2*centre-p[side]
                    B.put(v, p)
                bmesh.ops.reverse_faces(B.bm, faces=list(c['faces']))
                lo, hi = c['lo'].copy(), c['hi'].copy()
                c['lo'][side], c['hi'][side] = 2*centre-hi[side], 2*centre-lo[side]
            land = layout(comps)['land']
            assert all(abs(land['lo'][i]-ref['land']['lo'][i]) < EPS for i in range(3))
            for lo, hi in door_clear(s, plan[f, k]['ext'], ref):
                B.shaped(land, lo, hi)
            zones[f, k] = [((ref['land']['lo'].x, ref['land']['lo'].y), (ref['land']['hi'].x, ref['land']['hi'].y))] + \
                [((lo.x, lo.y), (hi.x, hi.y)) for lo, hi in door_clear(s, plan[f, k]['ext'], ref)]
            log.append((f, k, [(round(lo[ref['run']], 3), round(hi[ref['run']], 3), round(lo[side], 3), round(hi[side], 3), round(lo.z, 3))
                               for lo, hi in door_clear(s, plan[f, k]['ext'], ref)]))
        B.finish(NOTE)
    trim_bridge(s, log)
    bpy.context.view_layer.update()
    # 3. Open the floor above each landing: slab, floor finish and skirting above, ceiling finish below.
    for f in (1, 2, 3):
        top = plan[f, 'W']['lay']['land']['hi'].z
        upper = FFL[f+1]
        names = [SLAB.format(f+1)]+[o.name for o in s.objects if o.type == 'MESH' and (
            o.name.startswith(f'GEO-V6.7 {f+1}F 楼梯间') and o.name.endswith(('| 地面', '| 墙面与踢脚')) or
            o.name.startswith(f'GEO-V6.7 {f}F 楼梯间') and o.name.endswith('| 板底饰面'))]
        for name in names:
            B = Boxes(s.objects[name])
            changed = 0
            for k in CORE:
                for rect in zones[f, k]:
                    for c in B.boxes():
                        if not (c['lo'].z > top+.01 and c['hi'].z < upper+.15):
                            continue
                        (x0, y0), (x1, y1) = rect
                        if not (x0 < c['hi'].x-EPS and x1 > c['lo'].x+EPS and y0 < c['hi'].y-EPS and y1 > c['lo'].y+EPS):
                            continue
                        assert c['box'], (name, c['first'], tuple(c['lo']), tuple(c['hi']))
                        if B.cut(c, rect) is not None:
                            changed += 1
            if changed:
                B.finish(SLAB_NOTE)
                log.append(('cut', name, changed))
            else:
                B.bm.free()
    bpy.context.view_layer.update()
    # 4. First floor: the west partition and its two skins step down under the landing and the upper flight.
    stair = Boxes(s.objects[STAIR.format(1)])
    above = [c for c in stair.boxes() if core_of(c) == 'W']
    stair.bm.free()
    band = (22.83, 23.06)
    over = [c for c in above if c['lo'].y < band[1] and c['hi'].y > band[0]]
    for name, firsts in ((WALL, (96,)), (WALL_SKIN, (258, 276))):
        B = Boxes(s.objects[name])
        targets = [c for c in B.boxes() if c['first'] in firsts]
        assert len(targets) == len(firsts)
        for comp in targets:
            assert comp['box'] and comp['lo'].y > band[0] and comp['hi'].y < band[1]
            xs = sorted({comp['lo'].x, comp['hi'].x} | {v for c in over for v in (c['lo'].x, c['hi'].x)
                                                        if comp['lo'].x < v < comp['hi'].x})
            steps = []
            for a, b in zip(xs, xs[1:]):
                mid = (a+b)/2
                ceil = min([c['lo'].z for c in over if c['lo'].x < mid < c['hi'].x], default=comp['hi'].z)
                z = min(ceil, comp['hi'].z)
                if steps and abs(steps[-1][2]-z) < EPS:
                    steps[-1][1] = b
                else:
                    steps.append([a, b, z])
            for a, b, z in steps:
                B.shaped(comp, Vector((a, comp['lo'].y, comp['lo'].z)), Vector((b, comp['hi'].y, z)))
            B.kill(comp)
            log.append(('wall', name, [(round(a, 3), round(b, 3), round(z, 3)) for a, b, z in steps]))
        B.finish(WALL_NOTE)
    bpy.context.view_layer.update()
    # 5. Floor finish where the old first steps stood. Scan, then fill with finish boxes.
    sc = Scene(s)
    # Upper floors: the old first step stood inside the slab opening, so only the first floor has a gap.
    for f in (1,):
        for k in CORE:
            lay = plan[f, k]['lay']
            room = [o for o in s.objects if o.type == 'MESH' and o.name.startswith(f'GEO-V6.7 {f}F 楼梯间')
                    and o.name.endswith('| 地面')]
            # Only the half that carried the old first flight, clear of the well and its wall.
            side, h = lay['side'], lay['half']
            old = [c for c in lay['steps'] if ((c['lo'][side]+c['hi'][side])/2-lay['centre'])*h > 0]
            lo = Vector([min(c['lo'][i] for c in old)-.3 for i in range(3)])
            hi = Vector([max(c['hi'][i] for c in old)+.3 for i in range(3)])
            # Stop at the wall finish beside the flight. A wall's base is flush with the slab top.
            if h > 0:
                lo[side] = min(c['lo'][side] for c in old)+.06
                hi[side] = max(c['hi'][side] for c in old)+.045
            else:
                hi[side] = max(c['hi'][side] for c in old)-.06
                lo[side] = min(c['lo'][side] for c in old)-.045
            holes = []
            G = .03
            for i in range(int((hi.x-lo.x)/G)+1):
                for j in range(int((hi.y-lo.y)/G)+1):
                    p = Vector((lo.x+G/2+i*G, lo.y+G/2+j*G, FFL[f]+.5))
                    hit, q, normal, _, o, _ = s.ray_cast(sc.dep, world(p), TURN@Vector((0, 0, -1)), distance=.6)
                    # A back face first means the sample starts inside a wall or column.
                    if hit and normal.z < 0:
                        continue
                    n, q = (o.name, local(q)) if hit else (None, None)
                    if n and '主楼板' in n and q.z < FFL[f]+.011:
                        holes.append((p.x, p.y, n))
            if not holes:
                continue
            rows = {}
            for hx, hy, hn in holes:
                rows.setdefault(round(hy, 2), []).append((round(hx, 3), hn))
            for yy in sorted(rows):
                print('HOLE', f, k, yy, min(rows[yy])[0], max(rows[yy])[0], len(rows[yy]), rows[yy][0][1], flush=True)
            owner = [o for o in room if overlaps(box(o), ((min(h[0] for h in holes), min(h[1] for h in holes), FFL[f]),
                                                          (max(h[0] for h in holes), max(h[1] for h in holes), FFL[f]+.012)))]
            assert len(owner) == 1, (f, k, [o.name for o in owner])
            B = Boxes(owner[0])
            comps = [c for c in B.boxes() if c['box'] and abs(c['lo'].z-FFL[f]) < EPS]
            xs = sorted({v for c in comps for v in (c['lo'].x, c['hi'].x)})
            ys = sorted({v for c in comps for v in (c['lo'].y, c['hi'].y)})
            x0 = max(v for v in xs if v <= min(h[0] for h in holes))
            x1 = min(v for v in xs if v >= max(h[0] for h in holes))
            y0 = max(v for v in ys if v <= min(h[1] for h in holes))
            y1 = min(v for v in ys if v >= max(h[1] for h in holes))
            cells = len(holes)*G**2
            tol = .01+G*(x1-x0+y1-y0)
            if abs(cells-(x1-x0)*(y1-y0)) >= tol:
                grid = {}
                for hx, hy, _ in holes:
                    grid.setdefault(round(hy, 2), []).append(round(hx, 3))
                for yy in sorted(grid):
                    print('HOLE', f, k, yy, min(grid[yy]), max(grid[yy]), len(grid[yy]), flush=True)
            assert abs(cells-(x1-x0)*(y1-y0)) < tol, (f, k, cells, x0, x1, y0, y1)
            src = comps[0]
            B.shaped(src, Vector((x0, y0, src['lo'].z)), Vector((x1, y1, src['hi'].z)))
            B.finish('原首跑底部踏步处的地面饰面缺口，梯段互换后补齐。')
            log.append(('fill', B.o.name, f, k, round(x0, 3), round(x1, 3), round(y0, 3), round(y1, 3), Counter(h[2] for h in holes)))
            sc = Scene(s)
    for f in (1, 2, 3):
        s.objects[STAIR.format(f)]['未核实'] = '梯段先后已按平面「上」「下」标注互换。步数、踏步尺寸、梯井、侧墙留缝和扶手尚未核实，整组仍为可关闭的占位。'
    s.name = stem+' V6.8.7'
    s['版本'] = 'V6.8.7 | 双跑梯按图互换梯段、平台接墙与平台上方开洞'
    bpy.data.texts.new('关于模型 | V6.8.7').write(NOTE+'\n'+WALL_NOTE+'\n'+SLAB_NOTE+'\n检查范围见 previews/V6_8_7。')
    s.render.filepath = '//../../previews/V6_8_7/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    for row in log:
        print('EDIT', stem, row, flush=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in STEMS:
        build(stem)
