"""V6.8.7 floor-by-floor inventory of stairs, doorways and structural junctions.

Read-only. Opens the saved models, never the build scripts. Options after --:
  V6_8_6 / V6_8_7   measure only this version (default: both, then compare)
  quick             STREAM only
Results go to previews/V6_8_7. Distances are metres in the building's local frame
(the building is turned -15 degrees about Z in the file), unless a column says mm.
"""
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_6 import ROOT, STEMS, read, path, local
from stream_v6 import world, TURN

OUT = ROOT/'previews'/'V6_8_7'
OLD, NEW = 'V6_8_6', 'V6_8_7'
FFL = {1: 4.15, 2: 9.15, 3: 13.65, 4: 18.15, 5: 21.95}
SOFFIT = {2: 8.79, 3: 13.29, 4: 17.79}
RISE = 5/30
CORE = {'W': ((0, 12), (20.4, 25.3)), 'N1': ((29.2, 33.8), (49.2, 59.4)),
        'N2': ((57.9, 62.5), (49.2, 59.4)), 'E': ((67.3, 77.7), (16.3, 20.6))}
# Plans stream_68/69 mark 上 on the flight that leaves each floor. The first-floor plan
# shows only that flight. Axis and sign of the half that carries it, against the well centre.
UP_HALF = {'W': (1, -1), 'N1': (0, -1), 'N2': (0, -1), 'E': (1, 1)}
PLAN = {1: 'zhzx_yuhua_stream.jpg', 2: 'stream_68.jpg', 3: 'stream_69.jpg', 4: 'stream_70.jpg'}
HEAD_FLIGHT, HEAD_LANDING = 2.2, 2.0
# Ground outside the building: the photo stage plaza in STREAM, the campus site in Zhonghua_Yuhua.
EXTERIOR = ('摄影台', '场地')


def px(x, y):
    """Model plan position to pixel on the 1700 px floor plans, as used since V4."""
    return round(394.5+(x-.48)*130.4/9.6, 1), round(938.5-(y-20.70)*130.4/9.6, 1)


class Scene:
    def __init__(self, s):
        self.s = s
        self.dep = bpy.context.evaluated_depsgraph_get()

    def cast(self, p, d, dist, skip=()):
        """First hit outside the skipped objects: (name, local point, face, object)."""
        p, d = Vector(p), Vector(d).normalized()
        left = dist
        while left > 0:
            hit, q, _, i, o, _ = self.s.ray_cast(self.dep, world(p), TURN@d, distance=left)
            if not hit:
                return None, None, None, None
            q = local(q)
            if o.name in skip:
                step = (q-p).length+1e-4
                p, left = p+d*step, left-step
                continue
            return o.name, q, i, o
        return None, None, None, None

    def material(self, o, i):
        m = o.evaluated_get(self.dep).data
        return m.materials[m.polygons[i].material_index].name


def components(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    out, seen = [], set()
    for f in bm.faces:
        if f.index in seen:
            continue
        group, stack = {f}, [f]
        while stack:
            for e in stack.pop().edges:
                for g in e.link_faces:
                    if g not in group:
                        group.add(g)
                        stack.append(g)
        seen |= {g.index for g in group}
        pts = [local(o.matrix_world@v.co) for g in group for v in g.verts]
        slots = {g.material_index for g in group}
        out.append(dict(first=min(g.index for g in group), faces=len(group),
                        lo=[min(c) for c in zip(*pts)], hi=[max(c) for c in zip(*pts)], slots=sorted(slots)))
    bm.free()
    return out


def box(o):
    pts = [local(o.matrix_world@Vector(p)) for p in o.bound_box]
    return [min(c) for c in zip(*pts)], [max(c) for c in zip(*pts)]


def overlaps(a, b):
    return all(a[0][i] < b[1][i] and a[1][i] > b[0][i] for i in range(3))


def r(v, n=3):
    return None if v is None else round(v, n)


# ---------------------------------------------------------------- stairs
def core_of(c):
    x, y = [(a+b)/2 for a, b in zip(c['lo'][:2], c['hi'][:2])]
    for k, (X, Y) in CORE.items():
        if X[0] < x < X[1] and Y[0] < y < Y[1]:
            return k
    raise AssertionError(c)


def stairs(sc):
    s = sc.s
    rows, cores = [], []
    rails = [o for o in s.objects if o.type == 'MESH' and any(k in o.name for k in ('扶手', '栏杆', '栏板'))]
    for f in (1, 2, 3):
        o = s.objects[f'GEO-V4 {f}F | 待核 · 双跑梯体量']
        groups = defaultdict(list)
        for c in components(o):
            groups[core_of(c)].append(c)
        for k, parts in sorted(groups.items()):
            def dims(c):
                return sorted(h-l for l, h in zip(c['lo'][:2], c['hi'][:2]))
            steps = sorted((c for c in parts if .25 < dims(c)[0] < .30 and dims(c)[1] > 1.5), key=lambda c: c['hi'][2])
            land = [c for c in parts if c not in steps]
            ztop = max(c['hi'][2] for c in land)
            assert all(abs(c['hi'][2]-ztop) < .001 for c in land), (f, k)
            llo = [min(c['lo'][i] for c in land) for i in range(3)]
            lhi = [max(c['hi'][i] for c in land) for i in range(3)]
            f1 = [c for c in steps if c['hi'][2] < ztop-.01]
            f2 = [c for c in steps if c['hi'][2] > ztop+.01]
            # Steps run along the short axis of each box.
            run = 0 if (f1[0]['hi'][0]-f1[0]['lo'][0]) < (f1[0]['hi'][1]-f1[0]['lo'][1]) else 1
            side = 1-run
            mid = lambda c, a: (c['lo'][a]+c['hi'][a])/2
            centre = (max(c['hi'][side] for c in f1+f2)+min(c['lo'][side] for c in f1+f2))/2
            half = 1 if mid(f1[0], side) > centre else -1
            axis, want = UP_HALF[k]
            assert axis == side
            direction = 1 if mid(f1[-1], run) > mid(f1[0], run) else -1
            tops = sorted({round(c['hi'][2], 4) for c in steps} | {round(ztop, 4)})
            rises_all = [b-a for a, b in zip([FFL[f]]+tops, tops)]
            gaps = []
            for flight in (f1, f2):
                d = 1 if mid(flight[-1], run) > mid(flight[0], run) else -1
                for a, b in zip(flight, flight[1:]):
                    gaps.append((b['lo'][run]-a['hi'][run]) if d > 0 else (a['lo'][run]-b['hi'][run]))
            # Headroom: three points on each nosing, a grid on the landing.
            heads = []
            for flight in (f1, f2):
                d = 1 if mid(flight[-1], run) > mid(flight[0], run) else -1
                for c in flight:
                    for t in (.2, .5, .8):
                        p = [0, 0, c['hi'][2]+.002]
                        p[run] = (c['lo'][run]+.03) if d > 0 else (c['hi'][run]-.03)
                        p[side] = c['lo'][side]+t*(c['hi'][side]-c['lo'][side])
                        n, q, _, _ = sc.cast(p, (0, 0, 1), 8)
                        heads.append(('flight', None if q is None else q.z-p[2], n))
            on = 0
            for tx in (.05, .25, .5, .75, .95):
                for ty in (.05, .25, .5, .75, .95):
                    p = [llo[0]+tx*(lhi[0]-llo[0]), llo[1]+ty*(lhi[1]-llo[1]), ztop+.3]
                    n, q, _, _ = sc.cast(p, (0, 0, -1), .35)
                    if n != o.name or abs(q.z-ztop) > .002:
                        continue
                    on += 1
                    p[2] = ztop+.002
                    n, q, _, _ = sc.cast(p, (0, 0, 1), 8)
                    heads.append(('landing', None if q is None else q.z-p[2], n))
            # Voids between the landing and the walls: from the landing's middle, to the first
            # surface, then back in small steps until the landing is under the point again.
            def void(t, a, sg):
                inner = [0, 0, ztop+.05]
                o2 = 1-a
                inner[o2] = t
                inner[a] = (llo[a]+lhi[a])/2
                d = [0, 0, 0]
                d[a] = sg
                n, q, _, _ = sc.cast(inner, d, 4)
                if q is None:
                    return dict(wall=None, gap=None, drop=None)
                def landed(delta):
                    p = list(q)
                    p[a] -= sg*delta
                    p[2] = ztop+.3
                    n2, q2, _, _ = sc.cast(p, (0, 0, -1), 20)
                    return n2 == o.name and abs(q2.z-ztop) < .002
                prev = 0
                for delta in (.004, .01, .02, .05, .1, .2, .4, .8, 1.2, 1.6):
                    if landed(delta):
                        break
                    prev = delta
                # Refine the void width to 2 mm.
                while delta-prev > .002:
                    mid = (delta+prev)/2
                    if landed(mid):
                        delta = mid
                    else:
                        prev = mid
                p = list(q)
                p[a] -= sg*.003
                n3, q3, _, _ = sc.cast((p[0], p[1], ztop+.3), (0, 0, -1), 20)
                drop = None if q3 is None else ztop-q3.z
                return dict(wall=n, gap=delta, drop=drop, below=n3)
            edges = {}
            for name, a, sg in (('outer', run, direction), ('side_lo', side, -1), ('side_hi', side, 1)):
                o2 = 1-a
                span = (llo[o2], lhi[o2])
                edges[name] = [void(span[0]+(span[1]-span[0])*t, a, sg) for t in (.03, .15, .3, .5, .7, .85, .97)]
            # Anything standing on the landing across the walking line.
            block = []
            for tr in (.25, .5, .75):
                for z in (.3, 1.2, 1.9):
                    p = [0, 0, ztop+z]
                    p[run] = llo[run]+tr*(lhi[run]-llo[run])
                    p[side] = llo[side]+.02
                    d = [0, 0, 0]
                    d[side] = 1
                    n, q, _, _ = sc.cast(p, d, lhi[side]-llo[side]-.04)
                    if n:
                        block.append((r(p[run]), z, n))
            # Floor in front of the first step and beyond the last, at both floors.
            def floor_at(c, d, beyond, level):
                p = [0, 0, level+.3]
                if beyond:
                    p[run] = (c['hi'][run]+.3) if d > 0 else (c['lo'][run]-.3)
                else:
                    p[run] = (c['lo'][run]-.3) if d > 0 else (c['hi'][run]+.3)
                p[side] = mid(c, side)
                n, q, _, _ = sc.cast(p, (0, 0, -1), .8)
                return n, None if q is None else q.z-level
            dep_n, dep_z = floor_at(f1[0], direction, False, FFL[f])
            arr_n, arr_z = floor_at(f2[-1], -direction, True, FFL[f+1])
            lo = [min(c['lo'][i] for c in parts) for i in range(3)]
            hi = [max(c['hi'][i] for c in parts) for i in range(3)]
            rail = [x.name for x in rails if overlaps(box(x), (lo, hi))]
            fl = [h for kind, h, _ in heads if kind == 'flight' and h is not None]
            ll = [h for kind, h, _ in heads if kind == 'landing' and h is not None]
            def worst(e, fall=.3):
                vals = [v for v in edges[e] if v['gap'] is not None and (v['drop'] or 0) > fall]
                return max(vals, key=lambda v: v['gap']) if vals else dict(gap=0, drop=0, wall=None)
            outer = worst('outer', 1.)
            reveal = worst('outer')
            row = dict(
                floor=f, core=k, mesh=o.name, first_faces=[f1[0]['first'], f2[-1]['first']],
                plan=f'{PLAN[f]} / {PLAN[f+1]}', centre=r(centre), run_axis='xy'[run], direction=direction,
                up_half=half, plan_up_half=want, orientation='plan' if half == want else 'mirrored',
                steps=len(steps), flights=[len(f1), len(f2)], landing_parts=len(land),
                rise_mm=[r(min(rises_all)*1000, 1), r(max(rises_all)*1000, 1)], risers=len(rises_all),
                run_gap_mm=[r(min(gaps)*1000, 2), r(max(gaps)*1000, 2)],
                landing_lo=[r(v) for v in llo], landing_hi=[r(v) for v in lhi], landing_samples=on,
                head_flight_min=r(min(fl)) if fl else None, head_landing_min=r(min(ll)) if ll else None,
                head_landing_obj=Counter(n for kind, _, n in heads if kind == 'landing').most_common(1)[0][0],
                outer_gap=r(outer['gap']), outer_wall=outer['wall'], outer_drop=r(outer['drop']),
                outer_reveal=[r(reveal['gap']), r(reveal['drop']), reveal['wall']],
                side_gap=[r(worst(e)['gap']) for e in ('side_lo', 'side_hi')],
                landing_block=block,
                depart=[dep_n, r(dep_z)], arrive=[arr_n, r(arr_z)], rails=rail)
            problems = []
            if row['orientation'] != 'plan':
                problems.append('梯段先后与平面相反')
            if row['outer_gap'] > .03:
                problems.append(f"平台外缘离墙约 {row['outer_gap']} m，下落 {row['outer_drop']} m")
            if block:
                problems.append(f'平台上有 {len(block)} 条横穿射线被挡')
            if row['head_landing_min'] is not None and row['head_landing_min'] < HEAD_LANDING:
                problems.append(f"平台净高 {row['head_landing_min']} m")
            if row['head_flight_min'] is not None and row['head_flight_min'] < HEAD_FLIGHT:
                problems.append(f"梯段净高 {row['head_flight_min']} m")
            rise = (FFL[f+1]-FFL[f])/len(rises_all)
            if max(abs(x-rise) for x in rises_all) > .001:
                problems.append('踏步高不一致')
            if max(abs(g) for g in gaps) > .001:
                problems.append('踏步前后有缝')
            if arr_z is None or abs(arr_z-.012) > .013 or dep_z is None or abs(dep_z-.012) > .013:
                problems.append('上下楼面衔接')
            pending = []
            if reveal['gap'] > .03 and not outer['gap'] > .03:
                pending.append(f"平台外侧窗洞凹口深约 {reveal['gap']} m，窗台低于平台 {r(reveal['drop'])} m")
            if max(row['side_gap']) > .03:
                pending.append(f"梯段或平台侧边离墙 {max(row['side_gap'])} m")
            pending.append('扶手未建模')
            row['problems'] = problems
            row['pending'] = pending
            row['state'] = '已确认错误' if problems else '待核' if len(pending) > 1 else '已核正常'
            row['rails_state'] = '未建模' if not rail else '有'
            cores.append(row)
    # Top floor: the arriving flight and its hole. Record guards at the 4F well edge.
    top = []
    for k, (X, Y) in CORE.items():
        miss = 0
        n_pts = 0
        for i in range(31):
            x = X[0]+(X[1]-X[0])*i/30
            for j in range(31):
                y = Y[0]+(Y[1]-Y[0])*j/30
                n, q, _, _ = sc.cast((x, y, FFL[4]+.3), (0, 0, -1), .45)
                n_pts += 1
                miss += n is None or q.z < FFL[4]-.05
        top.append(dict(core=k, open_samples=miss, samples=n_pts))
    return cores, top


# ---------------------------------------------------------------- atrium stair and under-stair
def atrium(sc):
    s = sc.s
    tread = s.objects['GEO-V6 1F | 石材踏面和平台']
    core = s.objects['GEO-V4 1F | 待核 · 中庭大阶梯']
    parts = components(core)
    flat = sorted({round(c['hi'][2], 3) for c in parts})
    rises = [b-a for a, b in zip([FFL[1]]+flat, flat)]
    walk = [c for c in parts if c['hi'][2]-c['lo'][2] < 6 and (c['hi'][0]-c['lo'][0]) < 3.2]
    heads = []
    for c in components(tread):
        if c['hi'][2]-c['lo'][2] > .2:
            continue
        p = [(a+b)/2 for a, b in zip(c['lo'], c['hi'])]
        p[2] = c['hi'][2]+.002
        n, q, _, _ = sc.cast(p, (0, 0, 1), 12, skip={tread.name, 'GEO-V6 1F | 双道防滑条'})
        heads.append((r(c['hi'][2]), None if q is None else r(q.z-p[2]), n))
    low = min((h for _, h, _ in heads if h is not None), default=None)
    # Under the stair: the old hole in the straight C2 wall and the door the plan draws in the oblique wall.
    probes = []
    for y in (32.4, 32.5, 32.6):
        for z in (4.6, 5.2, 5.8, 6.3):
            n, q, _, _ = sc.cast((48.5, y, z), (-1, 0, 0), 1.)
            n2, q2, _, _ = sc.cast((48.5, y, z), (-1, 0, 0), 2., skip={x.name for x in s.objects if '1F C2' in x.name or '东侧及东内区隔墙' in x.name})
            probes.append(dict(y=y, z=z, first=n, first_x=r(q.x if q else None), behind=n2, behind_x=r(q2.x if q2 else None)))
    # Plan door on the oblique wall, read on zhzx_yuhua_stream.jpg at about (1016, 772) px.
    door = (round(.48+(1016-394.5)*9.6/130.4, 2), round(20.70+(938.5-772)*9.6/130.4, 2))
    solid = []
    for z in (4.6, 5.5, 6.3):
        n, q, _, _ = sc.cast((door[0], door[1], 9.6), (0, 0, -1), 9.6-z)
        solid.append(dict(z=z, hit=n, top=r(q.z if q else None)))
    clear = None
    for z in (4.3, 5.2, 6.0):
        n, q, _, _ = sc.cast((door[0]+.5, door[1], z), (-1, 0, 0), 4)
        clear = clear if clear is not None else (n, r(q.x if q else None))
    return dict(levels=flat, rises_mm=[r(x*1000, 1) for x in rises], walk_blocks=len(walk),
                treads_tested=len(heads), head_min=low,
                head_low=[h for h in heads if h[1] is not None and h[1] < HEAD_FLIGHT][:20],
                under=probes, plan_door_xy=door, plan_door_px=(1016, 772), at_plan_door=solid)


# ---------------------------------------------------------------- outdoor stairs
OUTDOOR = ('GEO-南立面 V3 | 06 转梯 · 休息台与扶手', 'GEO-南立面 V3 | 11 西侧大阶梯 · 石材踏步')


def outdoor(sc):
    """Tread levels from a 100 mm grid of downward rays on each object, then risers and headroom."""
    out = []
    for name in OUTDOOR:
        o = sc.s.objects[name]
        lo, hi = box(o)
        levels, heads = Counter(), []
        nx, ny = int((hi[0]-lo[0])/.1), int((hi[1]-lo[1])/.1)
        for i in range(nx+1):
            for j in range(ny+1):
                p = (lo[0]+.05+i*.1, lo[1]+.05+j*.1, hi[2]+.5)
                n, q, _, _ = sc.cast(p, (0, 0, -1), hi[2]-lo[2]+.6)
                if n != name:
                    continue
                levels[round(q.z, 2)] += 1
                n2, q2, _, _ = sc.cast((q.x, q.y, q.z+.002), (0, 0, 1), 6)
                heads.append(None if q2 is None else q2.z-q.z)
        # Treads: levels with at least 10 samples (a 0.1 m^2 surface).
        treads = sorted(z for z, c in levels.items() if c >= 10)
        rises = [b-a for a, b in zip(treads, treads[1:])]
        risers = [x for x in rises if x < .3]
        low = min((h for h in heads if h is not None), default=None)
        state = '已核正常' if risers and max(risers) <= .2 and (low is None or low >= HEAD_FLIGHT) else '待核'
        out.append(dict(item=name, treads=len(treads), lowest=r(treads[0] if treads else None), highest=r(treads[-1] if treads else None),
                        rise_mm=[r(min(risers)*1000, 0), r(max(risers)*1000, 0)] if risers else None,
                        larger_steps=[r(x, 3) for x in rises if x >= .3], head_min=r(low), samples=sum(levels.values()),
                        state=state))
    return out


# ---------------------------------------------------------------- D167
def d167(sc):
    s = sc.s
    frame = s.objects['GEO-V6.7 D167 门套']
    gable = s.objects['GEO-STREAM · 东山墙 · 深窗洞与灰砖']
    c = local(frame.matrix_world.translation)
    rows = []
    for dy in (-.68, -.59, -.45, 0, .45, .68):
        for h in (.32, .96, 1.55, 2.1):
            n, q, i, o = sc.cast((78.35, c.y+dy, c.z+h), (-1, 0, 0), .82)
            rows.append(dict(dy=dy, h=h, hit=n, x=r(q.x if q else None, 4),
                             material=sc.material(o, i) if o else None))
    # Gable parts inside the door's opening prism, by material.
    half = max(abs(v.co.x) for v in frame.data.vertices)
    top = max(v.co.z for v in frame.data.vertices)
    inside = []
    for comp in components(gable):
        lo, hi = comp['lo'], comp['hi']
        if hi[1] > c.y-half and lo[1] < c.y+half and lo[2] < c.z+top and hi[2] > c.z and lo[0] < 78.2:
            ylo, yhi = max(lo[1], c.y-half), min(hi[1], c.y+half)
            zlo, zhi = max(lo[2], c.z), min(hi[2], c.z+top)
            inside.append(dict(first=comp['first'], faces=comp['faces'],
                               materials=[gable.data.materials[k].name for k in comp['slots']],
                               x=[r(lo[0]), r(hi[0])], y=[r(lo[1]), r(hi[1])], z=[r(lo[2]), r(hi[2])],
                               overlap_w_mm=r((yhi-ylo)*1000, 0), overlap_h_mm=r((zhi-zlo)*1000, 0)))
    by = Counter(x['material'] for x in rows)
    return dict(frame_y=[r(c.y-half), r(c.y+half)], frame_z=[r(c.z), r(c.z+top)], probes=rows,
                hits=dict(by), gable_parts=inside)


# ---------------------------------------------------------------- doorways
def door_floor(z):
    return min(FFL, key=lambda f: abs(FFL[f]-z) if f < 5 else 9)


def doors(sc):
    s = sc.s
    out = []
    frames = sorted((o for o in s.objects if o.name.endswith(' 门套')), key=lambda o: o.name)
    for o in frames:
        M = o.matrix_world
        vs = [v.co for v in o.data.vertices]
        half = max(abs(v.x) for v in vs)
        top = max(v.z for v in vs)
        depth = max(abs(v.y) for v in vs)
        skip = {c.name for c in o.children_recursive}
        # Clear opening from the frame alone, at 1 m.
        inner = []
        for sg in (-1, 1):
            hit, q, _, _ = o.ray_cast(Vector((0, 0, 1.)), Vector((sg, 0, 0)), distance=half+.01)
            inner.append(abs(q.x) if hit else None)
        hit, q, _, _ = o.ray_cast(Vector((0, 0, 1.)), Vector((0, 0, 1)), distance=top+.01)
        clear_h = q.z if hit else None
        w = min(x for x in inner if x is not None) if any(inner) else half
        hh = clear_h or top
        reach = depth+.35
        def L(p):
            return local(M@Vector(p))
        dvec = TURN.transposed()@(M.to_3x3()@Vector((0, 1, 0)))
        through = []
        for fx in (-.8, -.4, 0, .4, .8):
            for z in (.25, 1.05, 1.7, hh-.12):
                n, q, _, _ = sc.cast(L((fx*w, -reach, z)), dvec, 2*reach, skip=skip)
                if n:
                    through.append((fx, round(z, 2), n))
        # Light gaps: rays straight through the wall, 5 mm apart, from inside the frame to 100 mm past
        # it, at three heights, and above the head. Leaves and hardware ignored, the frame counts.
        hw = skip
        beside, above = [], []
        # The seam band: from 20 mm inside the frame's outer edge to 60 mm past it.
        for sg in (-1, 1):
            for z in (.5, 1.5, 2.0):
                for i in range(17):
                    x = sg*(half-.02+i*.005)
                    n, q, _, _ = sc.cast(L((x, -reach, z)), dvec, 2*reach, skip=hw)
                    if n is None:
                        beside.append((round(x, 3), z))
        for fx in (-.8, -.4, 0, .4, .8):
            for i in range(17):
                z = top-.02+i*.005
                n, q, _, _ = sc.cast(L((fx*w, -reach, z)), dvec, 2*reach, skip=hw)
                if n is None:
                    above.append((fx, round(z, 3)))
        floors = []
        for sg in (-1, 1):
            n, q, _, _ = sc.cast(L((0, sg*(depth+.25), .4)), (0, 0, -1), 1.2, skip=skip)
            floors.append((n, None if q is None else r((q.z-L((0, 0, 0)).z)*1000, 1)))
        c = L((0, 0, 0))
        fl = door_floor(c.z)
        row = dict(door=o.name.split()[1], object=o.name, floor=fl, x=r(c.x), y=r(c.y), z=r(c.z),
                   px=px(c.x, c.y), width_out=r(2*half), clear_w=r(2*w), clear_h=r(hh), depth=r(2*depth),
                   leaves=sum(1 for x in o.children_recursive if x.name.endswith('门扇')),
                   through=len(through), through_hits=sorted({n for *_, n in through}),
                   beside_miss=len(beside), above_miss=len(above), beside_open=beside[:6], above_open=above[:6],
                   floor_mm=[f[1] for f in floors], floor_objs=[f[0] for f in floors])
        state = '已核正常'
        note = []
        if through:
            if all('东山墙' in n for *_, n in through):
                state, note = '待核', ['既有东山墙外壳占门洞，缺东侧近照或门窗详图']
            else:
                state = '已确认错误'
                note.append('门洞内有固定构件')
        if row['beside_miss'] or row['above_miss']:
            note.append('门套与墙之间有透光缝')
            if state == '已核正常':
                state = '待核'
        outside = [(v, n) for v, n in zip(row['floor_mm'], row['floor_objs']) if v is not None and abs(v) > 40]
        if any(v is None for v in row['floor_mm']):
            note.append('门一侧无地面')
            state = '已确认错误' if state == '已核正常' else state
        elif outside and all(any(k in n for k in EXTERIOR) and -175 < v < -140 for v, n in outside):
            note.append('室外地坪低 150 mm，与一层平面标注 -0.150 一致')
        elif outside:
            note.append('门两侧地面高差大于 40 mm')
            if state == '已核正常':
                state = '待核'
        row['state'], row['note'] = state, '；'.join(note)
        out.append(row)
    return out


# ---------------------------------------------------------------- columns
def columns(sc):
    s = sc.s
    out = []
    grids = [s.objects[f'GEO-V4 {f}F | 柱网'] for f in (1, 2, 3, 4)]
    # Hide the grid so a ray from inside a post meets a coplanar slab face, not the post's own end.
    for g in grids:
        g.hide_viewport = True
    bpy.context.view_layer.update()
    sc = Scene(s)
    try:
        return posts(sc, grids)
    finally:
        for g in grids:
            g.hide_viewport = False
        bpy.context.view_layer.update()


def probe(sc, p, d, dist):
    """Ray with the face orientation: a back face first means the start lies inside a solid."""
    hit, q, normal, _, o, _ = sc.s.ray_cast(sc.dep, world(Vector(p)), TURN@Vector(d), distance=dist)
    if not hit:
        return None, None, False
    inside = (TURN.transposed()@normal).dot(Vector(d)) > 0
    return o.name, local(q), inside


# North gallery posts kept in V6.8.6 with the slab edge over 6 of 9 samples.
EDGE_POSTS = {(1, 38.88), (2, 38.88), (3, 29.28), (3, 38.88), (3, 48.48)}
SHELL = (.21, 77.59, 4.2, 59.26)


def posts(sc, grids):
    out = []
    for f in (1, 2, 3, 4):
        o = grids[f-1]
        m = o.data
        for start in range(0, len(m.polygons), 6):
            ids = {i for face in m.polygons[start:start+6] for i in face.vertices}
            pts = [local(o.matrix_world@m.vertices[v].co) for v in ids]
            lo = [min(c) for c in zip(*pts)]
            hi = [max(c) for c in zip(*pts)]
            x, y = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2
            ends = {}
            for key, z, d in (('base', lo[2]+.05, -1), ('top', hi[2]-.05, 1)):
                vals, names = [], Counter()
                for dx in (-.2, 0, .2):
                    for dy in (-.2, 0, .2):
                        n, q, inside = probe(sc, (x+dx, y+dy, z), (0, 0, d), 8)
                        # Inside another solid at the post's end: the post runs into it.
                        gap = 0. if inside else None if q is None else d*(q.z-(hi[2] if d > 0 else lo[2]))
                        vals.append(gap)
                        names[(n, 'embedded' if inside else 'face')] += 1
                ends[key] = (vals, names)
            bv, uv = ends['base'][0], ends['top'][0]
            row = dict(floor=f, face=start, x=r(x, 4), y=r(y, 4), base=r(lo[2]), top=r(hi[2]),
                       base_gap_mm=r(max(v for v in bv if v is not None)*1000, 1) if any(v is not None for v in bv) else None,
                       base_miss=sum(v is None for v in bv),
                       top_gap_min=r(min((v for v in uv if v is not None), default=None)),
                       top_gap_max=r(max((v for v in uv if v is not None), default=None)),
                       top_hits={f'{n}/{k}': c for (n, k), c in ends['top'][1].most_common(3)})
            if f == 4:
                # What surrounds the head: rays up just outside each face, from 4F head height.
                # Sides outside the envelope or under the skylight well are not interior views.
                cover, open_ = [], []
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    p = (x+d[0]*(.265+.12), y+d[1]*(.265+.12), hi[2]-.9)
                    n, q, inside = probe(sc, p, (0, 0, 1), 6)
                    gap = None if q is None else r(q.z-hi[2])
                    cover.append((n, gap))
                    if gap is not None and gap > .03 and not inside:
                        outside = not (SHELL[0] < p[0] < SHELL[1] and SHELL[2] < p[1] < SHELL[3])
                        open_.append('外墙夹层' if outside else '天窗采光井' if '天窗' in (n or '') else '室内')
                row['ceiling_sides'] = cover
                row['open_sides'] = open_
                row['kind'] = 'roof_zone'
                row['top_contact'] = '接触' if (row['top_gap_min'] or 9) <= .03 else '上方空腔'
                if '室内' in open_:
                    row['state'] = '可见断口'
                elif '天窗采光井' in open_:
                    row['state'] = '待核'
                    row['note'] = '柱顶部分伸出采光井下口，仅从上方可见；梁柱构造待剖面'
                else:
                    row['state'] = '吊顶或墙内隐蔽'
                    row['note'] = '柱顶与吊顶面平齐，上方为屋面下空腔；实际支承待屋面构造详图'
            else:
                row['kind'] = 'slab'
                ok = row['top_gap_max'] is not None and row['top_gap_max'] <= .003 and not row['base_miss'] and (row['base_gap_mm'] or 0) <= 3
                if ok:
                    row['state'] = '已核正常'
                elif (f, round(x, 2)) in EDGE_POSTS and abs(y-39.91) < .01:
                    row['state'] = '已核正常'
                    row['note'] = 'V6.8.6 北廊板边柱，主楼板覆盖 6/9，其余由封边和斜桥覆盖'
                else:
                    row['state'] = '待核'
            out.append(row)
    return out


# ---------------------------------------------------------------- bridges, walls
def junctions(sc):
    s = sc.s
    out = []
    for f in (3, 4):
        o = s.objects[f'GEO-V5 {f}F | 斜桥 · 箱梁与面层']
        ev = o.evaluated_get(sc.dep).data
        topf = max((p for p in ev.polygons if p.normal.z > .9), key=lambda p: p.area)
        pts = [local(o.matrix_world@ev.vertices[i].co) for i in topf.vertices]
        edges = sorted(((pts[i]-pts[(i+1) % len(pts)]).length, i) for i in range(len(pts)))
        ends = [(pts[i]+pts[(i+1) % len(pts)])/2 for _, i in edges[:2]]
        a_, b_ = ends
        axis = (b_-a_).normalized()
        across = Vector((-axis.y, axis.x, 0))
        width = edges[0][0]
        jumps, samples = [], 0
        n_s = int(((b_-a_).length+1.2)/.05)
        for off in (-.3, 0, .3):
            prev = None
            for i in range(n_s+1):
                p = a_-axis*.6+axis*(i*.05)+across*off*width
                n, q, _, _ = sc.cast((p.x, p.y, FFL[f]+.6), (0, 0, -1), 1.2)
                samples += 1
                z = None if q is None else q.z
                if prev is not None and (z is None or abs(z-prev) > .02):
                    jumps.append((r(p.x), r(p.y), r(prev), r(z), n))
                prev = z
        out.append(dict(item=o.name, floor=f, length=r((b_-a_).length), width=r(width), samples=samples, jumps=jumps,
                        state='已核正常' if not jumps else '待核'))
    # Wall pieces whose top stops short of the slab soffit and is not a recognised lintel.
    walls = []
    for o in s.objects:
        if o.type != 'MESH' or not o.name.startswith('GEO-V4 ') or not o.name.endswith(('隔墙', '墙')):
            continue
        f = int(o.name[7])
        for c in components(o):
            if c['hi'][2]-c['lo'][2] < .3:
                continue
            want = SOFFIT.get(f+1, FFL[5])
            if abs(c['hi'][2]-want) > .005 and c['lo'][2] <= FFL[f]+.01 and c['hi'][2]-c['lo'][2] < want-FFL[f]-.5:
                walls.append(dict(object=o.name, first=c['first'], lo=[r(v) for v in c['lo']], hi=[r(v) for v in c['hi']]))
    return out, walls


def measure(stem, version):
    s = read(stem, version)
    sc = Scene(s)
    cores, top = stairs(sc)
    print(stem, version, 'stairs', Counter(c['orientation'] for c in cores), flush=True)
    result = dict(stairs=cores, top=top, atrium=atrium(sc), d167=d167(sc), outdoor=outdoor(sc))
    print(stem, version, 'atrium/D167 done', flush=True)
    result['doors'] = doors(sc)
    print(stem, version, 'doors', Counter(d['state'] for d in result['doors']), flush=True)
    result['columns'] = columns(sc)
    result['bridges'], result['short_walls'] = junctions(sc)
    print(stem, version, 'columns', Counter((c['kind'], c['state']) for c in result['columns']), flush=True)
    return result


def write(version, res):
    OUT.mkdir(parents=True, exist_ok=True)
    tag = version.removeprefix('V')
    def table(name, rows, keys):
        with (OUT/name).open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(keys)
            for row in rows:
                w.writerow([json.dumps(row.get(k), ensure_ascii=False) if isinstance(row.get(k), (list, dict, tuple)) else row.get(k) for k in keys])
    table(f'stairs_{tag}.csv', res['stairs'], ['floor', 'core', 'plan', 'orientation', 'up_half', 'plan_up_half', 'flights', 'rise_mm',
          'run_gap_mm', 'landing_lo', 'landing_hi', 'outer_gap', 'outer_wall', 'outer_drop', 'side_gap', 'head_flight_min',
          'head_landing_min', 'head_landing_obj', 'depart', 'arrive', 'rails_state', 'state', 'problems', 'first_faces', 'mesh'])
    table(f'doors_{tag}.csv', res['doors'], ['floor', 'door', 'x', 'y', 'z', 'px', 'width_out', 'clear_w', 'clear_h', 'depth', 'leaves',
          'through', 'through_hits', 'beside_miss', 'beside_open', 'above_miss', 'above_open', 'floor_mm', 'floor_objs', 'state', 'note', 'object'])
    table(f'columns_{tag}.csv', res['columns'], ['floor', 'face', 'x', 'y', 'base', 'top', 'kind', 'base_gap_mm', 'base_miss',
          'top_gap_min', 'top_gap_max', 'top_hits', 'top_contact', 'ceiling_sides', 'open_sides', 'state', 'note'])


def inventory(res):
    """Totals per floor: listed, checked, normal, confirmed errors, pending, unchecked."""
    rows = []
    def add(floor, kind, items, state=lambda x: x['state']):
        c = Counter(state(x) for x in items)
        rows.append(dict(floor=floor, kind=kind, total=len(items), checked=len(items)-c.get('未查', 0),
                         normal=c.get('已核正常', 0)+c.get('吊顶或墙内隐蔽', 0), error=c.get('已确认错误', 0)+c.get('可见断口', 0),
                         pending=c.get('待核', 0), unchecked=c.get('未查', 0)))
    for f in (1, 2, 3, 4):
        st = [x for x in res['stairs'] if x['floor'] == f]
        if st:
            add(f, '双跑梯（梯段与平台）', st)
        add(f, '门洞', [x for x in res['doors'] if x['floor'] == f])
        add(f, '柱段', [x for x in res['columns'] if x['floor'] == f])
    add(1, '中庭大阶梯与梯下', [dict(state='待核')])
    for item in res['outdoor']:
        add(1 if '西侧' in item['item'] else 2, '室外梯：'+item['item'].split('| ')[-1], [item])
    rows.append(dict(floor='1–4', kind='电梯厅门（继承回归覆盖）', total=4, checked=4, normal=4, error=0, pending=0, unchecked=0))
    add(1, '东山墙 D167 外壳', [dict(state='待核')])
    for b in res['bridges']:
        add(b['floor'], '斜桥面层衔接', [b])
    return rows


def differences(a, b, path_=''):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += differences(a.get(k), b.get(k), f'{path_}/{k}')
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += differences(x, y, f'{path_}[{i}]')
        return out
    return [] if a == b else [(path_, json.dumps(a, ensure_ascii=False)[:160], json.dumps(b, ensure_ascii=False)[:160])]


def comparable(res):
    """The two files share the building but not the ground outside it. Compare outside floors
    as 'exterior' at 10 mm resolution, everything else exactly."""
    out = json.loads(json.dumps(res, default=str))
    for d in out['doors']:
        for i, n in enumerate(d['floor_objs']):
            if n and any(k in n for k in EXTERIOR):
                d['floor_objs'][i] = 'exterior'
                d['floor_mm'][i] = round(d['floor_mm'][i], -1)
    return out


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    versions = [v for v in args if v.startswith('V6')] or [OLD, NEW]
    stems = ['STREAM'] if 'quick' in args else list(STEMS)
    report = {}
    for version in versions:
        if not path('STREAM', version).exists():
            print('skip', version, flush=True)
            continue
        ref = None
        for stem in stems:
            res = measure(stem, version)
            text = json.dumps(comparable(res), ensure_ascii=False, sort_keys=True, default=str)
            if ref is None:
                ref = text
                write(version, res)
                report[version] = dict(result=res, inventory=inventory(res))
            else:
                if text != ref:
                    for path_, a, b in differences(json.loads(ref), json.loads(text))[:20]:
                        print('DIFF', path_, a, '|', b, flush=True)
                assert text == ref, f'{stem} {version} differs from STREAM'
                report[version]['pair'] = 'Zhonghua_Yuhua 与 STREAM 的全部测量结果一致'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'audit.json').write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf8')
    for version, rep in report.items():
        for row in rep['inventory']:
            print(version, row, flush=True)
    print('DONE', list(report), flush=True)


if __name__ == '__main__':
    main()
