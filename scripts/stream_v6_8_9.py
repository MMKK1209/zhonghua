"""V6.8.9. Dogleg stairs: sloped undersides, flights and landings closed to the walls, rails, first-floor partitions.

Incremental: reads the V6.8.8 pair, writes only STREAM_V6_8_9 and Zhonghua_Yuhua_V6_8_9.
Run from Blender in background. Positions are in the building frame, metres.

Each step stays its own closed solid, so the survey scripts still find every tread. Only its underside
changes: from a level face 220 mm under the tread to one plane shared by the whole flight, WAIST below
the inner corners, faced by a single board. With WAIST equal to the landing thickness the plane meets the landing's underside
at both landing edges.
"""
from math import ceil, cos, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_v6_8_7 import CORE, FFL, Scene, UP_HALF
from stream_v6 import TURN
from stream_v6_8_1 import project, unfold
from stream_v6_8_7 import EPS, SLAB, STAIR, WALL, WALL_SKIN, core_of
from stream_v6_8_8 import NEW as OLD, ROOT, STEMS, Edit, Shell, path, read, reproject

NEW = 'V6_8_9'
OUT = ROOT/'previews'/NEW
TAG = 'V6.8.9 复核'
WAIST = .20                      # vertical, equals the landing thickness
BOARD = .012                     # one continuous face under each flight, included in WAIST
MODEL = 'V4 | 桥梯 · 白模'
HEIGHT, LEVEL = .901, 1.101        # rail axis plus radius above the nosings (twelve sides cut 0.9 mm), and along the open edge on 4F
RADIUS, OFF, BAR, POST = .025, .07, .014, .030
TURNING = .06                    # rail's turn beyond the landing or floor edge
WOOD, STEEL, FIX = 'MAT_V64_扶手暖木色', 'V6.2 | 深灰铝型材', 'V6.2 | 亚光不锈钢'
PAINT, BASE, GAP = 'MAT_V64_白色平整饰面', 'V6.1 | 炭灰石材踢脚', 'V6.1 | 内凹阴缝'
FACES = set()                    # every object a stair was widened to, printed for review
CEILING = 8.768                  # underside of the first-floor ceiling finish

SOURCE = ('一至四层平面 zhzx_yuhua_stream.jpg、stream_68–70.jpg：梯井两侧各画一道栏杆线，梯段靠墙侧画扶手线，'
          '四层在下行梯段旁的洞口边画一道横线；一层首跑梯井侧为实墙。')
UNKNOWN = ('没有疏散楼梯间的室内照片。扶手断面、立杆样式、颜色、墙托和实际高度均为推定：木扶手沿用中庭大阶梯实景的暖木色，'
           '高度与杆件净距按《中小学校设计规范》GB 50099 对室内楼梯的要求取值（梯段 0.90 m，水平段 1.10 m，净距不大于 0.11 m）。')
STAIR_NOTE = ('梯段底面由逐级锯齿改为一个斜面，竖向厚 200 mm，与平台底面在平台边相接。梯段和平台加宽到墙面，'
              '踏步数、踏步高宽和梯井宽不变。梯段厚度为推定。')
OPENING_NOTE = '梯段和平台加宽到墙面后，洞口边同步收至墙面饰面，加宽的踏步不插入楼板。'
WALL_NOTE = '首跑旁隔墙的墙顶由阶梯形改为斜线，贴合二跑斜底面。'
PARTITION = ('一层平面在首跑梯井侧画实墙，墙端略超过第一级。墙内侧由室外门进入，平面注「下」，应为通往地下层的梯段；'
             '地下层没有图纸，梯段和室外门均未建。')


class Stair(Edit):
    def finish(self, note):
        bm = self.bm
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), self.o.name
        assert all(f.calc_area() > 1e-9 for f in bm.faces), self.o.name
        bm.to_mesh(self.m)
        bm.free()
        reproject(self.m)
        self.m.calc_loop_triangles()
        unfold(self.m)
        self.m.update()
        self.o[TAG] = note

    def level(self, comp, height):
        """Move the comp's upper four vertices to height(point)."""
        verts = [v for v in comp['verts'] if abs(self.at(v).z-comp['hi'].z) < EPS]
        assert len(verts) == 4
        for v in verts:
            p = self.at(v)
            p.z = height(p)
            self.put(v, p)

    def step(self, comp, core, i, j):
        """Rewrite step j of flight i. Neighbours get identical corners, so the underside has no seams."""
        r, s = core.run, core.side
        ends = [core.r0+core.d*core.g*q if i == 0 else core.rl-core.d*core.g*q for q in (j, j+1)]
        sides = core.well[i], core.wall[i]
        base = (core.base, core.mid)[i]
        buried = FFL[1]-.053 if core.f == 1 else 0                         # the first step stands in the ground slab
        for v in comp['verts']:
            p = self.at(v)
            up = abs(p.z-comp['hi'].z) < EPS
            q = min((0, 1), key=lambda q: abs(ends[q]-p[r]))
            p[s] = min(sides, key=lambda y: abs(y-p[s]))
            p[r] = ends[q]
            p.z = base+(j+1)*core.h if up else max(base+(j+q)*core.h-WAIST+BOARD, buried)
            self.put(v, p)


class Parts(Shell):
    def hexa(self, mat, low, high):
        """Closed solid between two rings of four points."""
        if mat not in self.names:
            self.names.append(mat)
        a, b = [[self.bm.verts.new(p) for p in ring] for ring in (low, high)]
        faces = [self.bm.faces.new(a), self.bm.faces.new(b)]
        faces += [self.bm.faces.new((a[i], a[(i+1) % 4], b[(i+1) % 4], b[i])) for i in range(4)]
        for f in faces:
            f.material_index = self.names.index(mat)

    def tube(self, mat, pts, radius=RADIUS, sides=12):
        """Round rail with mitred corners. Each ring is slid along the rail onto the next mitre plane."""
        if mat not in self.names:
            self.names.append(mat)
        slot = self.names.index(mat)
        pts = [Vector(p) for p in pts]
        dirs = [(b-a).normalized() for a, b in zip(pts, pts[1:])]
        u = dirs[0].cross(Vector((0, 0, 1)))
        u = u.normalized() if u.length > .1 else Vector((1, 0, 0))
        v = dirs[0].cross(u)
        ring = [pts[0]+radius*(cos(2*pi*(i+.5)/sides)*u+sin(2*pi*(i+.5)/sides)*v) for i in range(sides)]
        rings = [ring]
        for i, d in enumerate(dirs):
            n = d if i == len(dirs)-1 else (d+dirs[i+1]).normalized()
            step = [(pts[i+1]-q).dot(n)/d.dot(n) for q in ring]
            assert min(step) > 0, ('rail bend tighter than its section', tuple(pts[i]), tuple(pts[i+1]))
            ring = [q+d*t for q, t in zip(ring, step)]
            rings.append(ring)
        vs = [[self.bm.verts.new(q) for q in r] for r in rings]
        for a, b in zip(vs, vs[1:]):
            for i in range(sides):
                f = self.bm.faces.new((a[i], a[(i+1) % sides], b[(i+1) % sides], b[i]))
                f.material_index, f.smooth = slot, True
        for r in (vs[0], vs[-1]):
            self.bm.faces.new(r).material_index = slot
        for r in vs:
            for i in range(sides):
                self.bm.edges.get((r[i], r[(i+1) % sides])).smooth = False

    def make(self, name, col, origin, confidence, unknown, source=SOURCE):
        bm = self.bm
        origin = Vector(origin)
        for v in bm.verts:
            v.co -= origin
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
        assert bm.calc_volume(signed=True) > 0, name
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        for q in self.names:
            m.materials.append(bpy.data.materials[q])
        project(m)
        m.calc_loop_triangles()
        unfold(m)
        o = bpy.data.objects.new(name, m)
        o.matrix_world = TURN.to_4x4() @ Matrix.Translation(Vector((-70, 50, 0))+origin)
        col.objects.link(o)
        o['依据'], o['可信度'], o['未核实'], o[TAG] = source, confidence, unknown, '新建'
        return o


class Core:
    """One storey of one stair. r runs along the flights, s across them."""

    def __init__(self, f, k, comps):
        steps = [c for c in comps if .25 < min((c['hi']-c['lo']).xy) < .31 and max((c['hi']-c['lo']).xy) > 1.5]
        self.land = [c for c in comps if c not in steps]
        self.f, self.k, self.base, self.up = f, k, FFL[f], FFL[f+1]
        self.side, self.half = UP_HALF[k]
        self.run = r = 1-self.side
        s = self.side
        mid = (max(c['hi'][s] for c in steps)+min(c['lo'][s] for c in steps))/2
        of = lambda h: sorted((c for c in steps if ((c['lo'][s]+c['hi'][s])/2-mid)*h > 0), key=lambda c: c['hi'].z)
        self.flight = of(self.half), of(-self.half)
        self.n = len(self.flight[0])
        assert self.n == len(self.flight[1]) and len(steps) == 2*self.n
        self.mid = self.land[0]['hi'].z
        assert all(abs(c['hi'].z-self.mid) < EPS and c['hi'].z-c['lo'].z < WAIST+EPS for c in self.land)
        a, b = self.flight[0][0], self.flight[0][-1]
        self.d = 1 if b['lo'][r] > a['lo'][r] else -1
        self.r0, self.rl = (a['lo'][r], b['hi'][r]) if self.d > 0 else (a['hi'][r], b['lo'][r])
        self.g = abs(self.rl-self.r0)/self.n
        self.h = (self.up-self.base)/(2*self.n)
        assert abs(self.base+self.n*self.h-self.mid) < EPS, (f, k)
        for flight, z in zip(self.flight, (self.base, self.mid)):
            assert all(abs(c['hi'].z-(z+(i+1)*self.h)) < EPS for i, c in enumerate(flight)), (f, k)
        self.well = [(c['lo'] if h > 0 else c['hi'])[s] for c, h in zip((a, self.flight[1][0]), (self.half, -self.half))]
        self.edge = [(c['hi'] if h > 0 else c['lo'])[s] for c, h in zip((a, self.flight[1][0]), (self.half, -self.half))]
        self.wall = [None, None]
        self.fill = []

    def p(self, r, s, z):
        q = Vector((0, 0, z))
        q[self.run], q[self.side] = r, s
        return q

    def inner(self, i, r):
        """Height of flight i's line through the inner corners of its steps."""
        t = (r-self.r0)*self.d if i == 0 else (self.rl-r)*self.d
        return (self.base, self.mid)[i]+t*self.h/self.g

    def out(self, i):
        """Direction from the well to flight i's wall."""
        return self.half if i == 0 else -self.half


def reach(sc, core, comp, i, zs):
    """Runs [r0, r1, wall] along a comp's wall edge. wall is None where a door frame stands in front."""
    r, s, h = core.run, core.side, core.out(i)
    edge = (comp['hi'] if h > 0 else comp['lo'])[s]
    a, b = comp['lo'][r]+.004, comp['hi'][r]-.004
    d = core.p(0, h, 0)

    def wall(x):
        hits = [sc.cast(core.p(x, edge+h*.001, z), d, 1.)[:2] for z in zs]
        assert all(name for name, _ in hits), (core.f, core.k, i, x)
        if any(' D' in name for name, _ in hits):
            return None
        FACES.update(name for name, _ in hits)
        return edge+h*min(abs(q[s]-edge) for _, q in hits)

    same = lambda p, q: p is q is None or None not in (p, q) and abs(p-q) < .004
    depth = lambda w: 0 if w is None else abs(w-edge)
    n = max(2, ceil((b-a)/.01))
    runs = []
    for j in range(n+1):
        x = a+(b-a)*j/n
        w = wall(x)
        if runs and same(runs[-1][2], w):
            runs[-1][1] = x
        else:
            runs.append([x, x, w])
    for p, q in zip(runs, runs[1:]):                                       # the nearer face takes the boundary
        lo, hi = p[1], q[0]
        while hi-lo > .0005:
            m = (lo+hi)/2
            lo, hi = (m, hi) if same(wall(m), p[2]) else (lo, m)
        clear = .010 if None in (p[2], q[2]) else 0
        p[1] = q[0] = hi+clear if depth(p[2]) < depth(q[2]) else lo-clear
    runs[0][0], runs[-1][1] = comp['lo'][r], comp['hi'][r]
    return runs


def corner(sc, core, comp, i, to):
    """New corner beside a landing's outer edge, where the outer wall may stand further out. Bounds or None."""
    r, s, d = core.run, core.side, core.d
    outer = (comp['hi'] if d > 0 else comp['lo'])[r]
    if abs(outer-core.outer) > .12:
        return None
    a, b = sorted((core.edge[i], to))
    gap = min(abs(sc.cast(core.p(outer+d*.001, a+(b-a)*t, z), core.p(d, 0, 0), 3)[1][r]-outer)
              for t in (.03, .25, .5, .75, .97) for z in (comp['lo'].z+.01, comp['hi'].z-.01))
    if gap < .005:
        return None
    lo, hi = comp['lo'].copy(), comp['hi'].copy()
    lo[s], hi[s] = a, b
    lo[r], hi[r] = sorted((outer, outer+d*gap))
    return lo, hi


def pockets(sc, core):
    """Recesses beside the gable windows that fall more than a metre from the landing's outer edge.
    Shallow ones, over a sill or a frame, are window reveals and stay."""
    r, d = core.run, core.d

    def look(y):
        name, q, _, _ = sc.cast(core.p(core.outer-d*.3, y, core.mid+.02), core.p(d, 0, 0), 2)
        if name is None or (q[r]-core.outer)*d < .02:
            return None
        _, g, _, _ = sc.cast(core.p(q[r]-d*.008, y, core.mid+.2), Vector((0, 0, -1)), 9)
        return q[r] if g is None or core.mid-g.z > 1 else None

    lo, hi = sorted(core.wall)
    n = ceil((hi-lo)/.02)
    ys = [lo+.005+(hi-lo-.01)*j/n for j in range(n+1)]
    vals = [look(y) for y in ys]
    out = []
    j = 0
    while j <= n:
        if vals[j] is None:
            j += 1
            continue
        i = j
        while j < n and vals[j+1] is not None:
            j += 1
        ends = []
        for inside, outside in ((i, i-1), (j, j+1)):
            a, b = ys[inside], ys[min(max(outside, 0), n)]
            while abs(a-b) > .0005:
                m = (a+b)/2
                a, b = (m, b) if look(m) is not None else (a, m)
            ends.append(a)
        wall = min((look(ends[0]+(ends[1]-ends[0])*q/8) for q in range(9)), key=lambda v: 9e9 if v is None else v*d)
        x0, x1 = sorted((core.outer, wall))
        p, q = core.p(x0, ends[0], core.mid-WAIST), core.p(x1, ends[1], core.mid)
        out.append((p, q))
        j += 1
    return out


def stairs(s, sc, log):
    """Widen to the wall finishes and slope the undersides. Return the cores and the new plan strips."""
    cores, strips = {}, {}
    for f in (1, 2, 3):
        B = Stair(s.objects[STAIR.format(f)])
        groups = {}
        for c in B.boxes():
            assert c['box'], (f, c['first'])
            groups.setdefault(core_of(c), []).append(c)
        assert sorted(groups) == sorted(CORE)
        for k, comps in groups.items():
            c = Core(f, k, comps)
            cores[f, k], strips[f, k] = c, []
            todo, extra = [], []
            c.outer = max(((q['hi'] if c.d > 0 else q['lo'])[c.run] for q in c.land), key=lambda v: v*c.d)
            for i in (0, 1):
                # Mid-height of the storey's wall finish: clear of skirtings and floor edges.
                z = (c.base+1.5, c.base+2.9)
                runs = [run for st in c.flight[i] for run in reach(sc, c, st, i, z)]
                assert all(run[2] is not None for run in runs), (f, k, i, runs)
                walls = {round(run[2], 3) for run in runs}
                assert max(walls)-min(walls) < .002, (f, k, i, walls)
                c.wall[i] = sum(walls)/len(walls)
                for st in c.flight[i]:
                    todo.append((st, i, c.wall[i]))
                for part in c.land:
                    if abs((part['hi'] if c.out(i) > 0 else part['lo'])[c.side]-c.edge[i]) < EPS:
                        zs = (part['lo'].z+.01, part['hi'].z-.01)
                        runs = reach(sc, c, part, i, zs)
                        far = runs[-1 if c.d > 0 else 0][2]
                        more = far is not None and corner(sc, c, part, i, far)
                        if more:
                            extra.append(more)
                        if len(runs) == 1:
                            todo.append((part, i, runs[0][2]))
                            continue
                        for a, b, to in runs:
                            lo, hi = part['lo'].copy(), part['hi'].copy()
                            lo[c.run], hi[c.run] = a, b
                            lo[c.side], hi[c.side] = sorted((c.edge[i], to if to is not None else c.wall[i]))
                            strips[f, k].append(((lo.x, lo.y), (hi.x, hi.y)))
                            if to is not None:
                                B.shaped(part, lo, hi)
                            else:                                          # over a door frame: only the part above it
                                m = c.p((a+b)/2, c.edge[i]+c.out(i)*.001, lo.z+.01)
                                door = sc.cast(m, c.p(0, c.out(i), 0), 1)[0].split(' D')[1].split(' ')[0]
                                frame = next(o for o in s.objects if o.name.endswith(f' D{door} 门套'))
                                lo.z = max((frame.matrix_world@v.co).z for v in frame.data.vertices)+.01
                                assert hi.z-lo.z > .05
                                c.fill.append((lo, hi))
                        log.append(('landing in parts', f, k, [[v and round(v, 3) for v in q] for q in runs]))
            c.fill += pockets(sc, c)                                       # the wall above stays whole
            for part in c.land:                                            # V6.8.7 stopped short of the closer rails over D167
                edge = (part['hi'] if c.d > 0 else part['lo'])[c.run]
                if not (.02 < abs(c.outer-edge) < .12 and part['lo'].z > c.mid-WAIST+.01):
                    continue
                frame = s.objects['GEO-V6.7 D167 门套']
                lo, hi = part['lo'].copy(), part['hi'].copy()
                lo[c.run], hi[c.run] = sorted((edge, c.outer))
                lo.z = max((frame.matrix_world@v.co).z for v in frame.data.vertices)+.01
                assert (f, k) == (1, 'E') and hi.z-lo.z > .05
                c.fill.append((lo, hi))
                strips[f, k].append(((lo.x, lo.y), (hi.x, hi.y)))
                log.append(('over D167', [round(v, 3) for v in lo], [round(v, 3) for v in hi]))
            for lo, hi in extra:
                c.fill.append((lo, hi))                                    # built with the undersides, see below
                strips[f, k].append(((lo.x, lo.y), (hi.x, hi.y)))
                log.append(('landing corner', f, k, [round(v, 3) for v in lo], [round(v, 3) for v in hi]))
            for part, i, to in todo:
                h, edge = c.out(i), c.edge[i]
                lo, hi = part['lo'].copy(), part['hi'].copy()
                lo[c.side], hi[c.side] = min(edge, to), max(edge, to)
                strips[f, k].append(((lo.x, lo.y), (hi.x, hi.y)))
                B.move(part, c.side, h > 0, to)
            for i in (0, 1):
                for j, st in enumerate(c.flight[i]):
                    B.step(st, c, i, j)
            for lo, hi in c.fill:
                log.append(('fill', f, k, [round(v, 3) for v in lo], [round(v, 3) for v in hi]))
            log.append(('stair', f, k, [round(abs(w-e)*1000) for w, e in zip(c.wall, c.edge)], round(c.g, 4), round(c.h, 4)))
        B.finish(STAIR_NOTE)
        B.o['未核实'] = '梯段先后已按平面核对。踏步尺寸、梯井宽、梯段厚度沿用白模或为推定，待剖面或现场尺寸。'
    return cores, strips


def openings(s, cores, strips, log):
    """Take the slab, floor finish, skirting and ceiling finish back to the wall over the new strips."""
    for f in (1, 2, 3):
        names = [SLAB.format(f+1)]+[o.name for o in s.objects if o.type == 'MESH' and (
            o.name.startswith(f'GEO-V6.7 {f+1}F 楼梯间') and o.name.endswith(('| 地面', '| 墙面与踢脚')) or
            o.name.startswith(f'GEO-V6.7 {f}F 楼梯间') and o.name.endswith('| 板底饰面'))]
        top = cores[f, 'W'].mid
        for name in names:
            B = Stair(s.objects[name])
            changed = 0
            for k in CORE:
                # One rectangle per straight run of strips keeps the cuts long.
                rects = []
                for (a, b), (c, d) in sorted(strips[f, k]):
                    r = cores[f, k].run
                    lo, hi = [a, b], [c, d]
                    for q in rects:
                        if abs(q[0][1-r]-lo[1-r]) < .002 and abs(q[1][1-r]-hi[1-r]) < .002 and \
                                q[0][r] < hi[r]+.002 and q[1][r] > lo[r]-.002:
                            q[0][r], q[1][r] = min(q[0][r], lo[r]), max(q[1][r], hi[r])
                            break
                    else:
                        rects.append([lo, hi])
                for rect in rects:
                    for c in B.boxes():
                        if not (c['lo'].z > top+.01 and c['hi'].z < FFL[f+1]+.15):
                            continue
                        (x0, y0), (x1, y1) = rect
                        # Edges within half a millimetre are the same line.
                        if min(x1, c['hi'].x)-max(x0, c['lo'].x) < .0005 or min(y1, c['hi'].y)-max(y0, c['lo'].y) < .0005:
                            continue
                        assert c['box'], (name, c['first'])
                        if B.cut(c, rect) is not None:
                            changed += 1
            if changed:
                B.finish(OPENING_NOTE)
                log.append(('opening', name, changed))
            else:
                B.bm.free()


def bands(s, sc, log):
    """Skirting over the open well. The cuts leave it 3 mm thick, flush with the paint, and the slab edge bare.
    Turn it into paint from the ceiling below to the paint above, and set the slab and finishes back behind it."""
    for f in (2, 3, 4):
        z0 = FFL[f]-.382                                                   # underside of the ceiling finish below
        rects = []
        for o in [o for o in s.objects if o.type == 'MESH' and o.name.startswith(f'GEO-V6.7 {f}F 楼梯间') and o.name.endswith('| 墙面与踢脚')]:
            B = Stair(o)
            slots = [m.name for m in B.m.materials]
            count = 0
            for c in B.boxes():
                size = c['hi']-c['lo']
                kind = slots[next(iter(c['faces'])).material_index]
                if kind in (BASE, GAP) and c['box'] and .0042 < min(size.xy) < .02:
                    # A full-depth piece left beside a column. If the well is below all of it, thin it to the paint.
                    a_ = 0 if size.x < size.y else 1
                    for sg in (-1, 1):
                        face = (c['hi'] if sg > 0 else c['lo'])[a_]
                        drops = 0
                        for t in (.1, .3, .5, .7, .9):
                            p = Vector((0, 0, FFL[f]+.2))
                            p[a_], p[1-a_] = face+sg*.012, c['lo'][1-a_]+t*size[1-a_]
                            n, q, _, _ = sc.cast(p, (0, 0, -1), 4)
                            drops += n is not None and q.z < FFL[f]-.05
                        if drops == 5:
                            B.move(c, a_, sg > 0, face-sg*(size[a_]-.003))
                            size = c['hi']-c['lo']
                            break
                if kind not in (BASE, GAP) or not c['box'] or not .0002 < min(size.xy) < .0042:
                    continue
                for face in c['faces']:
                    face.material_index = slots.index(PAINT)
                if kind == BASE:
                    rects.append(((c['lo'].x, c['lo'].y), (c['hi'].x, c['hi'].y)))
                    B.move(c, 2, False, z0)
                count += 1
            if count:
                B.finish(OPENING_NOTE+'洞口上空的踢脚改为连续墙面。')
                log.append(('band', o.name, count))
            else:
                B.bm.free()
        for name in [SLAB.format(f)]+[o.name for o in s.objects if o.type == 'MESH' and (
                o.name.startswith(f'GEO-V6.7 {f}F 楼梯间') and o.name.endswith('| 地面') or
                o.name.startswith(f'GEO-V6.7 {f-1}F 楼梯间') and o.name.endswith('| 板底饰面'))]:
            B = Stair(s.objects[name])
            count = 0
            for rect in rects:
                for c in B.boxes():
                    if c['lo'].z > z0-.01 and c['hi'].z < FFL[f]+.02 and c['box'] and B.cut(c, rect) is not None:
                        count += 1
            if count:
                B.finish(OPENING_NOTE)
                log.append(('band', name, count))
            else:
                B.bm.free()


def west_wall(s, core, log):
    """The existing west partition and its skins: stepped top to one slope."""
    lo, hi = core.r0, core.rl
    assert core.d < 0                                                      # the flight climbs west
    for name in (WALL, WALL_SKIN):
        B = Stair(s.objects[name])
        done = 0
        for c in list(B.boxes()):
            a, b = c['lo'], c['hi']
            if not (a.y > 22.83 and b.y < 23.06 and b.z > 6.55 and a.x > hi-EPS and a.x < lo-EPS):
                continue
            assert c['box'], (name, c['first'])
            if b.x > lo+EPS:                                               # runs on under the slab: split at the opening
                B.shaped(c, Vector((lo, a.y, a.z)), b.copy())
                B.move(c, 0, True, lo)
            B.level(c, lambda p: core.inner(1, p.x)-WAIST)
            done += 1
        assert done == {WALL: 15, WALL_SKIN: 30}[name], (name, done)
        B.finish(WALL_NOTE)
        log.append(('wall', name, done))


def partition(sc, core):
    """Boxes of a first-floor partition as (r0, r1, s0, s1, top at r0, top at r1), first step to outer wall."""
    d, top = core.d, core.mid-WAIST
    s0, s1 = sorted(core.well)
    start = core.r0-d*.30
    beam = lambda r: core.inner(1, r)-WAIST+.10                            # 100 mm up the side of the upper flight
    name, q, _, _ = sc.cast(core.p(core.rl+d*.3, (s0+s1)/2 if core.k != 'E' else s0-.09, core.base+1.2), core.p(d, 0, 0), 5)
    assert name, core.k
    end = q[core.run]
    out = [(start, core.r0, s0, s1, CEILING, CEILING), (core.r0, core.rl, s0, s1, beam(core.r0), beam(core.rl))]
    if core.k == 'E':
        # D167 stands about 0.15 m further south here than on the plan. Step the wall clear of its frame and leaf.
        out += [(core.rl, core.rl+d*.15, s0-.166, s1, top, top), (core.rl+d*.15, end, s0-.166, s0-.016, top, top)]
    else:
        out.append((core.rl, end, s0, s1, top, top))
    return out


def partitions(s, sc, cores, col, log):
    made = {}
    for k in ('N1', 'N2', 'E'):
        c = cores[1, k]
        P = Parts()
        parts = partition(sc, c)
        made[k] = parts
        z0 = FFL[1]+.012
        for a, b, s0, s1, za, zb in parts:
            ring = lambda z: [c.p(a, s0, z(a)), c.p(b, s0, z(b)), c.p(b, s1, z(b)), c.p(a, s1, z(a))]
            P.hexa(PAINT, ring(lambda r: z0), ring(lambda r, a=a, za=za, zb=zb: za if r == a else zb))
        # Skirting on the corridor side and round the free end.
        h = c.out(1)
        flat = lambda mat, ra, rb, sa, sb, z, y: P.hexa(mat, [c.p(ra, sa, z), c.p(rb, sa, z), c.p(rb, sb, z), c.p(ra, sb, z)],
                                                        [c.p(ra, sa, y), c.p(rb, sa, y), c.p(rb, sb, y), c.p(ra, sb, y)])
        start = parts[0][0]
        for mat, t, za, zb in ((BASE, .016, z0, z0+.102), (GAP, .005, z0+.102, z0+.11)):
            line = None
            for a, b, s0, s1, _, _ in parts:
                face = s1 if h > 0 else s0
                if line is not None and abs(face-line) > EPS:              # return where the wall steps
                    a -= c.d*t
                line = face
                flat(mat, a, b, face, face+h*t, za, zb)
            s0, s1 = parts[0][2:4]
            flat(mat, start-c.d*t, start, s0, s1, za, zb)
        x, y = c.p(start, sum(c.well)/2, 0).xy
        P.make(f'GEO-V6.8.9 1F 楼梯间隔墙 | {k}', col, (x, y, FFL[1]), '位置按一层平面，墙厚按梯井宽，墙顶与面层推定',
               '墙厚、墙顶收口、饰面和高度没有详图。平面在平台下另有双开门，隔墙内侧为下行梯段和室外门，均未建', PARTITION)
        log.append(('partition', k, [[round(v, 3) for v in q] for q in parts]))
    # The west wall was modelled earlier. Same record, so that rails know where it covers the well.
    c = cores[1, 'W']
    made['W'] = [(c.r0+.736, c.r0, 22.847, 23.043, CEILING, CEILING),
                 (c.r0, c.rl, 22.847, 23.043, c.inner(1, c.r0)-WAIST, c.inner(1, c.rl)-WAIST)]
    return made


def rails(s, cores, made, log):
    Hc = HEIGHT-RADIUS
    for f in (1, 2, 3):
        col = s.objects[STAIR.format(f)].users_collection[0]
        P = Parts()
        for k in CORE:
            c = cores[f, k]
            d, g, h, r0, rl = c.d, c.g, c.h, c.r0, c.rl
            line = [c.well[i]+c.out(i)*OFF for i in (0, 1)]
            z = lambda i, r: c.inner(i, r)+h+Hc                             # rail centre over the nosings
            rt, rb = rl+d*TURNING, r0-d*TURNING

            def bar(r, q, foot, head, size=BAR, plate=False):
                e = size/2
                ring = lambda y, e=e: [c.p(r-e, q-e, y), c.p(r+e, q-e, y), c.p(r+e, q+e, y), c.p(r-e, q+e, y)]
                P.hexa(STEEL, ring(foot), ring(head))
                if plate:
                    P.hexa(FIX, ring(foot, .034), ring(foot+.006, .034))

            # Well rail: one line from the floor through the landing to the next floor.
            first = c.p(r0-d*.30, line[0], c.base+h+Hc)
            if f > 1:
                first = c.p(rb, sum(line)/2, c.base+Hc)
            pts = [first]
            pts += [c.p(rb, line[0], c.base+Hc), c.p(rb, line[0], z(0, rb))] if f > 1 else [c.p(r0, line[0], z(0, r0))]
            pts += [c.p(rl-d*g, line[0], c.mid+Hc), c.p(rt, line[0], c.mid+Hc), c.p(rt, line[1], c.mid+Hc),
                    c.p(rt, line[1], z(1, rt)), c.p(r0+d*g, line[1], c.up+Hc), c.p(rb, line[1], c.up+Hc)]
            if f < 3:
                pts.append(c.p(rb, sum(line)/2, c.up+Hc))
                P.tube(WOOD, pts)
            else:
                pts += [c.p(rb, line[1], c.up+LEVEL-RADIUS), c.p(rb, c.wall[0]-c.out(0)*.012, c.up+LEVEL-RADIUS)]
                P.tube(WOOD, pts)
            covered = lambda r: 0
            if f == 1:
                def covered(r):
                    for a, b, s0, s1, za, zb in made[k]:
                        if min(a, b)-EPS <= r <= max(a, b)+EPS:
                            return za+(zb-za)*(r-a)/(b-a)
                    return 0
            brackets = []
            for i in (0, 1):
                for j in range(c.n):
                    start = r0+d*j*g if i == 0 else rl-d*j*g
                    way = d if i == 0 else -d
                    tread = (c.base, c.mid)[i]+(j+1)*h
                    for m in range(3):
                        r = start+way*g*(m+.5)/3
                        head = min(z(i, r), (c.mid, c.up)[i]+Hc)
                        if i == 0 and covered(r) > head+.05:
                            if m == 1 and j % 4 == 0:
                                brackets.append((r, head))
                            continue
                        post = m == 1 and j % 4 == 0
                        bar(r, line[i], tread, head, POST if post else BAR, post)
            for r, head in brackets:                                       # first flight beside the partition
                wall = made[k][1][2 if c.out(1) > 0 else 3]
                bracket(P, c, r, line[0], wall, head)
            # Turns: a post at each corner, bars between them.
            ends = [(rt, c.mid, c.mid+Hc)]
            if f < 3:
                ends.append((rb, c.up+.012, c.up+Hc))
            for r, foot, head in ends:
                for q in line:
                    bar(r, q, foot, head, POST, True)
                n = ceil(abs(line[1]-line[0])/.11)
                for j in range(1, n):
                    bar(r, line[0]+(line[1]-line[0])*j/n, foot, head)
            if f == 3:                                                     # open edge on the fourth floor
                a, b = line[1], c.wall[0]
                bar(rb, a, c.up+.012, c.up+Hc, POST, True)
                n = ceil(abs(b-a)/.105)
                for j in range(1, n):
                    post = j % 8 == 0
                    bar(rb, a+(b-a)*j/n, c.up+.012, c.up+LEVEL-RADIUS, POST if post else BAR, post)
                e = c.out(0)
                P.hexa(FIX, *[[c.p(rb+x, b-e*t, c.up+LEVEL-RADIUS+y) for x, y in ((-.045, -.045), (.045, -.045), (.045, .045), (-.045, .045))]
                              for t in (0, .012)])
            # Wall rails, each with a level end.
            for i in (0, 1):
                q = c.wall[i]-c.out(i)*OFF
                way, a, b = (d, r0, rl) if i == 0 else (-d, rl, r0)
                low, high = (c.base, c.mid)[i]+h+Hc, (c.mid, c.up)[i]+Hc
                P.tube(WOOD, [c.p(a-way*.25, q, low), c.p(a, q, low), c.p(b-way*g, q, high), c.p(b+way*.05, q, high)])
                spots = [a-way*.18]+[a+way*(b-a)*way*t for t in (.16, .39, .62, .85)]+[b-way*.02]
                for r in spots:
                    bracket(P, c, r, q, c.wall[i], min(max(z(i, r), low), high))
        o = P.make(f'GEO-V6.8.9 {f}F 楼梯间 | 栏杆与扶手', col, (40, 40, FFL[f]), '平面位置按图，样式与高度推定', UNKNOWN)
        log.append(('rails', f, len(o.data.polygons)))


def undersides(s, cores, log):
    """One flat face per flight. The step solids carry an edge bevel, which would show as a line at every step."""
    for f in (1, 2, 3):
        P = Parts()
        for k in CORE:
            c = cores[f, k]
            for i in (0, 1):
                a, b = (c.r0, c.rl) if i == 0 else (c.rl, c.r0)
                if f == 1 and i == 0:                                      # starts where the slope leaves the ground slab
                    a += c.d*(WAIST-.02)*c.g/c.h
                ring = lambda up: [c.p(r, q, c.inner(i, r)-WAIST+up) for r, q in (
                    (a, c.well[i]), (b, c.well[i]), (b, c.wall[i]), (a, c.wall[i]))]
                P.hexa(MODEL, ring(0), ring(BOARD))
            for lo, hi in c.fill:
                P.box(MODEL, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z)
        P.make(f'GEO-V6.8.9 {f}F 楼梯间 | 梯段斜底面', s.objects[STAIR.format(f)].users_collection[0], (40, 40, FFL[f]),
               '斜面按用户要求，坡度随踏步', '梯段厚度和底面做法推定，待剖面')
        log.append(('undersides', f, 8))


def bracket(P, c, r, q, wall, z):
    """Wall plate, arm and stem under a rail whose centre is at (r, q, z)."""
    e = 1 if wall > q else -1
    block = lambda r0, r1, s0, s1, z0, z1: P.hexa(FIX, *[[c.p(x, y, zz) for x, y in ((r0, s0), (r1, s0), (r1, s1), (r0, s1))] for zz in (z0, z1)])
    block(r-.025, r+.025, wall-e*.005, wall, z-.095, z-.045)
    block(r-.006, r+.006, q-e*.006, wall-e*.005, z-.076, z-.064)
    block(r-.006, r+.006, q-.006, q+.006, z-.064, z-RADIUS*.9)


def build(stem):
    s = read(stem, OLD)
    sc = Scene(s)
    log = []
    cores, strips = stairs(s, sc, log)
    openings(s, cores, strips, log)
    bpy.context.view_layer.update()
    bands(s, Scene(s), log)
    west_wall(s, cores[1, 'W'], log)
    bpy.context.view_layer.update()
    sc = Scene(s)
    made = partitions(s, sc, cores, s.objects[STAIR.format(1)].users_collection[0], log)
    undersides(s, cores, log)
    rails(s, cores, made, log)
    s.name = stem+' V6.8.9'
    s['版本'] = 'V6.8.9 | 双跑梯斜底面、栏杆扶手与首层隔墙'
    bpy.data.texts.new('关于模型 | V6.8.9').write('\n'.join((STAIR_NOTE, SOURCE, UNKNOWN, PARTITION, '检查范围见 previews/V6_8_9。')))
    s.render.filepath = '//../../previews/V6_8_9/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    for row in log+[('faces', *sorted(FACES))]:
        print('EDIT', stem, row, flush=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in [k for k in STEMS if k in sys.argv] or STEMS:
        build(stem)
