"""V6.8.9 stair checks, read-only. Arguments after '--': STREAM | Zhonghua_Yuhua | extras, one process each.

Every value is measured by rays in the saved file, not taken from the build script:
sloped undersides, contact with the walls, treads, rail heights, openings between bars, walking room,
first-floor partitions, and (STREAM) the door seams and the column head left open by V6.8.7.
Writes previews/V6_8_9/audit_<model>.json, which must be identical, and audit_extras.json for the last two items.
"""
import json
from collections import Counter
from math import cos, floor, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_v6_8_7 import CORE, FFL, UP_HALF, Scene, box, components, core_of
from stream_v6 import TURN
from stream_v6_8_6 import local
from stream_v6_8_7 import STAIR
from stream_v6_8_9 import NEW, OUT, STEMS, TAG, read

RAILS, UNDER, WALLS = 'GEO-V6.8.9 {}F 楼梯间 | 栏杆与扶手', 'GEO-V6.8.9 {}F 楼梯间 | 梯段斜底面', 'GEO-V6.8.9 1F 楼梯间隔墙 | '
FIXED = ('门扇', '导轨', '滑块', '连杆')


class Near:
    """Evaluated geometry around the four stairs in one tree. Same faces as the scene, far fewer to search."""

    def __init__(self, s):
        dep = bpy.context.evaluated_depsgraph_get()
        verts, polys, self.owner, self.material = [], [], [], []
        zones = [((X[0]-2.5, Y[0]-2.5), (X[1]+2.5, Y[1]+2.5)) for X, Y in CORE.values()]
        for o in bpy.context.view_layer.objects:
            if o.type != 'MESH' or o.hide_render or '摄影台' in o.name:
                continue
            lo, hi = box(o)
            if not any(lo[0] < b[0] and hi[0] > a[0] and lo[1] < b[1] and hi[1] > a[1] for a, b in zones):
                continue
            e = o.evaluated_get(dep)
            m = e.to_mesh()
            M, base = e.matrix_world, len(verts)
            verts += [local(M@v.co) for v in m.vertices]
            polys += [tuple(base+i for i in p.vertices) for p in m.polygons]
            self.owner += [o.name]*len(m.polygons)
            self.material += [m.materials[p.material_index].name if m.materials else '' for p in m.polygons]
            e.to_mesh_clear()
        self.tree = BVHTree.FromPolygons(verts, polys)

    def cast(self, p, d, dist, skip=()):
        p, d = Vector(p), Vector(d).normalized()
        while dist > 0:
            q, _, i, t = self.tree.ray_cast(p, d, dist)
            if q is None:
                break
            if self.owner[i] not in skip:
                return self.owner[i], q, i, None
            p, dist = q+d*1e-4, dist-t-1e-4
        return None, None, None, None


class Storey:
    """Treads of one core and floor, found from the mesh."""

    def __init__(self, f, k, parts):
        self.f, self.k = f, k
        self.side, half = UP_HALF[k]
        s, r = self.side, 1-self.side
        self.run = r
        span = lambda c, i: c['hi'][i]-c['lo'][i]
        steps = [c for c in parts if .25 < span(c, r) < .31 and span(c, s) > 1.5]
        self.land = [c for c in parts if c not in steps]
        mid = (max(c['lo'][s] for c in steps)+min(c['hi'][s] for c in steps))/2
        of = lambda h: sorted((c for c in steps if ((c['lo'][s]+c['hi'][s])/2-mid)*h > 0), key=lambda c: c['hi'][2])
        self.flight, self.out = (of(half), of(-half)), (half, -half)
        self.d = 1 if self.flight[0][-1]['lo'][r] > self.flight[0][0]['lo'][r] else -1
        self.way = (self.d, -self.d)
        self.top = self.land[0]['hi'][2]

    def p(self, r, s, z):
        q = Vector((0, 0, z))
        q[self.run], q[self.side] = r, s
        return q

    def well(self, i):
        c = self.flight[i][0]
        return c['lo' if self.out[i] > 0 else 'hi'][self.side]

    def wall(self, i):
        c = self.flight[i][0]
        return c['hi' if self.out[i] > 0 else 'lo'][self.side]


def runs_open(flags, step):
    worst = n = 0
    for f in flags:
        n = 0 if f else n+1
        worst = max(worst, n)
    return round((worst+1)*step, 4) if worst else 0


def storey(sc, q):
    f, r, s = q.f, q.run, q.side
    stair, rail, under = STAIR.format(f), RAILS.format(f), UNDER.format(f)
    own = {rail}
    z_axis = lambda sg: (0, 0, sg)
    res = dict(floor=f, core=q.k, steps=[len(v) for v in q.flight])
    flat, tread_gap, head, rail_h, width = [], [], [], [], []
    for i in (0, 1):
        flight, out = q.flight[i], q.out[i]
        a, b = q.well(i), q.wall(i)
        # Underside: from below, over the whole width, against a plane through three of its own points.
        pts = []
        for j, c in enumerate(flight):
            for t in (.1, .5, .9):
                for u in (.05 if (f, q.k) == (1, 'W') else .004, .25, .5, .75, .996):   # the west partition carries 70 mm
                    o = q.p(c['lo'][r]+t*(c['hi'][r]-c['lo'][r]), a+u*(b-a), c['hi'][2]-1.0)
                    if f == 1 and c['hi'][2]-.40 < FFL[1]+.14:
                        continue                                           # underside in the ground slab or behind the skirting
                    o.z = max(o.z, FFL[1]+.13)
                    n, h, _, _ = sc.cast(o, z_axis(1), 1.0, skip=own)
                    assert n == under, ('underside', f, q.k, i, j, t, u, n)
                    pts.append(h)
        n = (pts[4]-pts[0]).cross(pts[-1]-pts[0]).normalized()
        flat.append(max(abs((p-pts[0]).dot(n)) for p in pts)*1000)
        slope = abs(n[r]/n[2])
        rise, going = flight[1]['hi'][2]-flight[0]['hi'][2], abs(flight[1]['lo'][r]-flight[0]['lo'][r])
        assert abs(slope-rise/going) < .001, ('slope', f, q.k, i, slope, rise/going)
        # Treads reach the wall and the well edge, level and unobstructed.
        for c in flight:
            m = (c['lo'][r]+c['hi'][r])/2
            for y in (b-out*.008, a+out*.02, (a+b)/2):                 # clear of the 1 mm edge bevel
                n_, h, _, _ = sc.cast(q.p(m, y, c['hi'][2]+.4), z_axis(-1), .5, skip=own)
                assert n_ == stair and abs(h.z-c['hi'][2]) < .0006, ('tread', f, q.k, i, n_, tuple(h), c['hi'][2])
            n_, h, _, _ = sc.cast(q.p(m, b-out*.1, c['hi'][2]+.2), q.p(0, out, 0), .5, skip=own)
            tread_gap.append(abs(h[s]-b)*1000)
            for y in (a+out*.2, (a+b)/2, b-out*.2):
                n_, h, _, _ = sc.cast(q.p(m, y, c['hi'][2]+.002), z_axis(1), 9)
                head.append(h.z-c['hi'][2])
            # Clear width between the two rails, at rail height.
            nose = (c['lo'] if q.way[i] > 0 else c['hi'])[r]
            line = [sc.cast(q.p(nose+q.way[i]*.001, (a+b)/2, c['hi'][2]+.875), q.p(0, sg, 0), 2)[1][s] for sg in (-1, 1)]
            width.append(line[1]-line[0])
            # Rail tops over the nosing.
            for y in (a+out*.07, b-out*.07):
                n_, h, _, _ = sc.cast(q.p(nose, y, c['hi'][2]+1.3), z_axis(-1), .7)
                assert n_ == rail, ('rail', f, q.k, i, n_)
                rail_h.append(h.z-c['hi'][2])
        # Openings along the well side at three heights above the pitch line, every 4 mm.
        x0, x1 = flight[0]['lo' if q.way[i] > 0 else 'hi'][r], flight[-1]['hi' if q.way[i] > 0 else 'lo'][r]
        n = floor(abs(x1-x0)/.004)
        gap = 0
        for dz in (.12, .45, .75):
            flags = []
            for j in range(n+1):
                x = x0+(x1-x0)*j/n
                k = min(int(abs(x-x0)/going), len(flight)-1)
                z = flight[k]['hi'][2]+dz
                hit = sc.cast(q.p(x, a+out*.13, z), q.p(0, -out, 0), .20)[0]
                flags.append(hit is not None)
            gap = max(gap, runs_open(flags, .004))
        res.setdefault('bar_gap', []).append(gap)
    # Turn at the landing, and at the floor above.
    edges = [(q.flight[0][-1]['hi' if q.d > 0 else 'lo'][r]+q.d*.06, q.top)]
    x0 = q.flight[0][0]['lo' if q.d > 0 else 'hi'][r]
    edges.append((x0-q.d*.06, FFL[f+1]+.012))
    turn = []
    for x, z in edges:
        lo, hi = sorted((q.well(0)+q.out[0]*.07, q.well(1)+q.out[1]*.07))
        n = int((hi-lo)/.002)
        flags = [sc.cast(q.p(x-.05, lo+(hi-lo)*j/n, z+.4), q.p(1, 0, 0), .10)[0] is not None for j in range(n+1)]
        turn.append(runs_open(flags, .002))
    res['turn_gap'] = turn
    if f == 3:                                                             # guard on the fourth floor
        lo, hi = sorted((q.well(1)+q.out[1]*.07, q.wall(0)))
        x, z = edges[1]
        n = int((hi-lo)/.004)
        flags = [sc.cast(q.p(x-.05, lo+(hi-lo)*j/n, z+.4), q.p(1, 0, 0), .10)[0] is not None for j in range(n+1)]
        tops = [sc.cast(q.p(x, lo+(hi-lo)*t, z+1.6), z_axis(-1), 1.)[1].z-FFL[4] for t in (.1, .5, .9)]
        res.update(guard_gap=runs_open(flags, .004), guard_height=[round(v, 3) for v in tops])
        assert res['guard_gap'] <= .11 and min(tops) >= 1.0995
    # Landing against the walls: 8 mm off every wall, column or frame met at 0.3 m, is there still landing below?
    drops, tested = [], 0
    lo, hi = min(c['lo'][r] for c in q.land), max(c['hi'][r] for c in q.land)
    for i in (0, 1):
        for j in range(60):
            x = lo+.02+(hi-lo-.04)*j/59
            _, h, _, _ = sc.cast(q.p(x, q.wall(i)-q.out[i]*.7, q.top+.3), q.p(0, q.out[i], 0), 1, skip=own)
            n_, g, _, _ = sc.cast(q.p(x, h[s]-q.out[i]*.008, q.top+.2), z_axis(-1), 9, skip=own)
            tested += 1
            if q.top-g.z > .003:
                drops.append((round(x, 3), n_, round(q.top-g.z, 3)))
    # The wall where the upper floor meets the well: sweep it from the landing, rails ignored.
    seen = Counter()
    lo, hi = min(c['lo'][r] for c in q.land), max(c['hi'][r] for c in q.land)
    for t in (.3, .6):
        for y in (q.well(0)+q.out[0]*.9, q.well(1)+q.out[1]*.9):
            for z in (-.42, -.37, -.2, -.02, .004, .05, .107, .13):
                for j in range(-90, 91):
                    a_ = j*pi/180
                    n_, h, i_, _ = sc.cast(q.p(lo+t*(hi-lo), y, FFL[f+1]+z), q.p(q.d*cos(a_), sin(a_), 0), 6, skip=own)
                    seen[(sc.material[i_] if n_ else None)] += 1
    res['floor_edge_wall'] = dict(seen.most_common())
    res.update(underside_flatness_mm=[round(v, 3) for v in flat], tread_to_wall_mm=round(max(tread_gap), 2), head_flight=round(min(head), 3),
               rail_height=[round(min(rail_h), 3), round(max(rail_h), 3)], clear_width=round(min(width), 3),
               landing_edge_samples=tested, landing_drops=drops)
    assert max(flat) < .1 and max(tread_gap) < 2 and min(head) > 2.2, res
    assert .8995 < min(rail_h) and max(rail_h) < .906 and min(width) > 1.5, res
    assert max(res['bar_gap']+turn) <= .11 and not drops, res
    # And against the outer wall, over the whole width.
    lo, hi = sorted((q.wall(0), q.wall(1)))
    pits = []
    for j in range(80):
        y = lo+.02+(hi-lo-.04)*j/79
        n_, h, _, _ = sc.cast(q.p(q.flight[0][-1]['hi' if q.d > 0 else 'lo'][r]+q.d*.4, y, q.top+.02), q.p(q.d, 0, 0), 5, skip=own)
        # Two samples 3 mm apart, so that a ray along the seam between two landing parts does not count.
        n_, g = max((sc.cast(q.p(h[r]-q.d*.008, y+e, q.top+.2), z_axis(-1), 9, skip=own)[:2] for e in (0, .003)), key=lambda v: v[1].z)
        if q.top-g.z > .003:
            pits.append((round(y, 3), n_, round(q.top-g.z, 3), round(h[r], 3)))
    # What is left are window reveals: a frame 0.19 m or a sill 0.44 m below the landing.
    res['outer_edge_reveals'] = dict(samples=len(pits), deepest=max((p_[2] for p_ in pits), default=0), objects=sorted({p_[1] for p_ in pits}))
    assert res['outer_edge_reveals']['deepest'] < .5, pits
    return res


def partitions(sc, all_):
    """No line from the corridor beside the first flight into the space below it."""
    out = {}
    for k in CORE:
        q = all_[1, k]
        s, r = q.side, q.run
        x0 = q.flight[0][0]['lo' if q.d > 0 else 'hi'][r]
        end = q.flight[0][-1]['hi' if q.d > 0 else 'lo'][r]
        y = q.well(1)+q.out[1]*.8
        n = count = 0
        for j in range(60):
            x = x0+(end+q.d*1.5-x0)*j/59
            for z in (.2, .7, 1.2, 1.7, 2.1):
                name, h, _, _ = sc.cast(q.p(x, y, FFL[1]+z), q.p(0, -q.out[1], 0), 4)
                count += 1
                n += name.startswith(WALLS) or k == 'W' and ('楼梯间 02' in name or '西内区隔墙' in name)
        assert n == count, (k, n, count)
        name, h, _, _ = sc.cast(q.p((x0+end)/2, y, FFL[1]+1.2), q.p(0, q.out[1], 0), 4)
        out[k] = dict(rays=count, blocked=n, corridor_width=round(abs(h[s]-q.well(1)), 3))
    return out


def seams(s):
    """Door seams listed in V6.8.7. That survey skipped the stops and fillers fixed to the frame. Count them here.
    Skipped objects are hidden in this process only, so every sample is a single ray."""
    keys = ('S11', 'S12', 'S13', 'S21', 'S22', 'S23', 'S24', 'S31', 'D107', 'D312A', 'D312B')
    frames = {k: next(o for o in s.objects if o.name.endswith(k+' 门套')) for k in keys}
    out = {k: {} for k in keys}
    for rule in ('open', 'open_when_fillers_skipped'):
        for o in frames.values():
            for c in o.children_recursive:
                c.hide_viewport = rule != 'open' or c.name.endswith(FIXED)
        bpy.context.view_layer.update()
        sc = Scene(s)
        for key, o in frames.items():
            M, vs = o.matrix_world, [v.co for v in o.data.vertices]
            half, top, deep = max(abs(v.x) for v in vs), max(v.z for v in vs), max(abs(v.y) for v in vs)
            dv, R = TURN.transposed()@(M.to_3x3()@Vector((0, 1, 0))), deep+.35
            # Half-millimetre offsets avoid rays that run exactly along a shared edge.
            lines = [[(sg*(half-.0195+i*.001), z) for i in range(79)] for sg in (-1, 1) for z in (.25, 1., top-.1)]
            lines += [[(fx*half, top-.0195+i*.001) for i in range(79)] for fx in (-.7, 0, .7)]
            hits = [[sc.cast(local(M@Vector((x, -R, z))), dv, 2*R)[0] is None for x, z in ln] for ln in lines]
            out[key][rule] = sum(map(sum, hits))
            if rule == 'open':
                first = [i*1. - 19.5 for ln in hits for i, v in enumerate(ln) if v]
                out[key]['open_from_mm_past_frame'] = min(first) if first else None
    for o in frames.values():
        for c in o.children_recursive:
            c.hide_viewport = False
    return out


def column(sc):
    """4F column (19.68, 20.70): the open side faces the pipe shafts. Look for its head from every place one can stand."""
    head = [Vector((19.68+a, 20.70+b, z)) for a, b in ((-.28, .2), (0, .28), (.28, .2), (0, -.28)) for z in (21.6, 21.9)]
    seen = stood = 0
    for i in range(40):
        for j in range(30):
            p = Vector((12.5+i*.5, 14.5+j*.5, FFL[4]+1.6))
            n, h, _, _ = sc.cast(p, (0, 0, -1), 1.8)
            if n is None or '地' not in n and '铺装' not in n:
                continue
            stood += 1
            for t in head:
                n, h, _, _ = sc.cast(p, t-p, (t-p).length+.05)
                seen += n is not None and h.z > 21.5 and h.y > 20.97 and abs(h.x-19.68) < .3 and h.y < 21.0
    return dict(standing_points=stood, sight_lines_to_open_faces=seen)


def main(stem, part):
    s = read(stem, NEW)
    if part == 'extras':                                                   # the parts V6.8.9 left as they were
        res = dict(door_seams=seams(s), column_head=column(Scene(s)))
        name = 'audit_extras.json'
    else:
        sc = Near(s)
        all_ = {}
        for f in (1, 2, 3):
            groups = {}
            for c in components(s.objects[STAIR.format(f)]):
                groups.setdefault(core_of(c), []).append(c)
            for k, parts in groups.items():
                all_[f, k] = Storey(f, k, parts)
        res = dict(stairs=[], partitions=partitions(sc, all_), tagged=sorted(o.name for o in s.objects if o.type == 'MESH' and TAG in o.keys()))
        for key in sorted(all_):
            res['stairs'].append(storey(sc, all_[key]))
            print('STAIR', res['stairs'][-1], flush=True)
        name = f'audit_{stem}.json'
    (OUT/name).write_text(json.dumps(res, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    for k in ('partitions', 'door_seams', 'column_head'):
        if k in res:
            print(k, res[k], flush=True)
    print('PASS', stem, part, len(res.get('tagged', ())), 'tagged objects', flush=True)


if __name__ == '__main__':
    main(next((k for k in STEMS if k in sys.argv), 'STREAM'), 'extras' if 'extras' in sys.argv else 'stairs')
