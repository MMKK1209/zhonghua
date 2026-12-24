"""Check STREAM V6.9.3 against V6.9.2 and the drawings. Read-only on the models. Run the parts side by side.

blender -b ... -P scripts/audit_v6_9_3.py -- compare | faces | platform [other.blend]

compare, faces: as in audit_v6_9_2. platform: floor and soffit of the south platform without holes or steps, railings,
every riser of the three stairs, headroom, the four double doors, columns, and levels against the drawings.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_9_2 as earlier
from audit_v6_9_1 import Near, doors
from stream_v6 import TURN
from stream_v6_8_1 import read
import stream_v6_9_3 as V

earlier.OLD, earlier.NEW, earlier.TAG = V.OLD, V.NEW, V.TAG
DATUM = 25.60
KEYS = ['ST_2F_S21', 'ST_2F_S22', 'ST_2F_S23', 'ST_2F_S24']
HEIGHTS = (.10, .30, .60, .90, 1.10)


def south(s):
    """One tree of everything around the platform, bevels applied, in the building frame. Far faster than casting in the scene."""
    dep = bpy.context.evaluated_depsgraph_get()
    lo, hi = np.array([-7, -19, -1]), np.array([80, 13, 16])
    turn = np.array(TURN.to_3x3())
    tri, who, names = [], [], []
    for o in s.objects:
        if o.type != 'MESH' or o.hide_render or '图示' in o.name or not o.name.startswith('ST_') or not len(o.data.polygons):
            continue
        m = np.array(o.matrix_world)
        box = (np.array([list(b) for b in o.bound_box])@m[:3, :3].T+m[:3, 3])@turn-[-70, 50, 0]
        if (box.min(0) > hi).any() or (box.max(0) < lo).any():
            continue
        e = o.evaluated_get(dep)
        d = e.to_mesh()
        d.calc_loop_triangles()
        v = np.empty(len(d.vertices)*3)
        d.vertices.foreach_get('co', v)
        v = (v.reshape(-1, 3)@m[:3, :3].T+m[:3, 3])@turn-[-70, 50, 0]
        t = np.empty(len(d.loop_triangles)*3, int)
        d.loop_triangles.foreach_get('vertices', t)
        q = v[t].reshape(-1, 3, 3)
        q = q[((q.min(1) < hi) & (q.max(1) > lo)).all(1)]
        e.to_mesh_clear()
        tri.append(q)
        who.append(np.full(len(q), len(names)))
        names.append(o.name)
    tri, who = np.concatenate(tri), np.concatenate(who)
    print('TREE', len(names), len(tri), flush=True)
    return BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri)*3).reshape(-1, 3).tolist(), epsilon=0), who, names


def platform(stem):
    s = bpy.context.scene
    r, bad = {}, []
    tree, who, names = south(s)

    def ray(p, d, dist):
        at, _, i, t = tree.ray_cast(Vector(p), Vector(d), dist)
        return (names[who[i]], t) if at is not None else (None, dist)

    def need(ok, what):
        if not ok:
            bad.append(what)

    def spans(a, b, step):
        n = max(1, round((b-a)/step))
        return [a+(b-a)*(i+.5)/n for i in range(n)]

    # floor: plumb lines every 0.15 m
    walk = [(V.WX0, -.02, V.TOP_W, V.IN_N), (-.02, V.WX1, V.TOP_W, 6.02), (V.WX1, 29.08, V.IN_S, 6.02), (29.08, V.HEAD_X, -2.72, 6.02),
            (V.HEAD_X, V.BX1, V.BY+.17, 6.02), (V.BX1, V.EAST, V.IN_S, 6.02), (39.09, 48.16, 6.02, 9.35), (58.21, 77.6, 6.02, 10.60)]
    level, odd, holes, joints = Counter(), defaultdict(list), [], 0
    for x0, x1, y0, y1 in walk:
        for x in spans(x0+.01, x1-.01, .15):
            for y in spans(y0+.01, y1-.01, .15):
                n, t = ray((x, y, 10.9), (0, 0, -1), 4)
                z = round(10.9-t, 3)
                if n is None:
                    holes.append([round(x, 2), round(y, 2)])
                elif abs(z-V.DECK) < .003:
                    level[z] += 1
                elif abs(z-V.DECK+.030) < .002:
                    joints += 1
                else:
                    odd[n].append((z, round(x, 2), round(y, 2)))
    allowed = {'ST_外立面_南平台_台上柱', 'ST_外立面_南立面_07_斜挑厅_红框圆柱及屋顶栏板', 'ST_外立面_南立面06_转梯_休息台与扶手', 'ST_外立面_转梯_底部加级',
               'ST_外立面_南立面11_西侧大阶梯_石材踏步', 'ST_外立面_南立面12_入口折跑_金属扶手与挂板'}   # posts of the middle rail, balcony panels
    r['floor'] = dict(points=sum(level.values()), levels={str(k): v for k, v in level.items()}, in_joints=joints, holes=holes,
                      above_or_below={k: [len(v), min(v), max(v)] for k, v in odd.items()})
    need(not holes, 'platform floor has holes')
    need(not set(odd)-allowed-{n for n in odd if '门扇' in n}, 'something stands in the platform floor')

    tops = [round(10.9-ray((x, y, 10.9), (0, 0, -1), 4)[1], 3) for x in (77.70, 77.86, 77.95) for y in spans(2.1, 8.5, .2)]   # the upper wall starts at 8.53
    r['east gable beside the platform'] = [min(tops), max(tops)]
    need(max(tops) <= V.DECK+.003, 'brick stands above the platform at the east end')

    # soffit: nothing open between the outer walls
    seen = []
    for x0, x1, y0, y1 in ((V.OUT_W, -.25, V.TOP_W, V.OUT_N), (-.25, V.OUT_E, V.TOP_W, 1.7), (V.OUT_E, V.NOTCH_X, V.OUT_S, 1.7), (V.NOTCH_X, V.BX0, V.NOTCH_Y, 1.7),
                           (V.TOP_E, V.BX1, V.BY, 1.7), (V.BX1, V.EAST, V.OUT_S, 1.7)):
        for x in spans(x0+.02, x1-.02, .15):
            for y in spans(y0+.02, y1-.02, .15):
                n, t = ray((x, y, 7.75), (0, 0, 1), 3)
                if n is None or 7.75+t > 8.50:
                    seen.append([round(x, 2), round(y, 2), n, round(7.75+t, 2)])
    r['soffit open'] = seen[:20]
    need(not seen, 'soffit open')

    # railings: horizontal rays every 10 mm, widest opening at each height
    c = V.KERB/2
    line = lambda y: V.WEST(y)
    edges = {'west': ((V.WX0-c, V.TOP_W), (V.WX0-c, V.IN_N+c), (-1, 0)), 'north': ((V.WX0-c, V.IN_N+c), (-.23, V.IN_N+c), (0, 1)),
             'south 1': ((V.WX1+c, V.IN_S-c), (29.08+c, V.IN_S-c), (0, -1)), 'east of stair head': ((V.WX1+c, V.TOP_W), (V.WX1+c, V.IN_S), (1, 0)),
             'opening west': ((29.08+c, V.IN_S-c), (29.08+c, -2.72-c), (1, 0)), 'opening north': ((29.08+c, -2.72-c), (V.HEAD_X-c, -2.72-c), (0, -1)),
             'opening east': ((V.HEAD_X-c, V.NOTCH_Y), (V.HEAD_X-c, -2.72-c), (-1, 0)), 'balcony south': ((V.BX0, V.BY), (V.BX1, V.BY), (0, -1)),
             'balcony east': ((V.BX1, V.BY), (V.BX1, V.OUT_S+.2), (1, 0)), 'balcony north-east': ((V.BX1+c, V.OUT_S+.2), (V.BX1+c, V.IN_S), (1, 0)), 'balcony west': ((V.BX0+.05, V.BY), (V.BX0+.05, V.EY0+V.SIDE), (-1, 0)),
             'south 2': ((V.BX1+c, V.IN_S-c), (V.EAST, V.IN_S-c), (0, -1)),
             'west stair, west': ((V.WX0-c, V.END_W), (V.WX0-c, V.TOP_W), (-1, 0)), 'west stair, east': ((V.WX1+c, V.END_W), (V.WX1+c, V.TOP_W), (1, 0))}
    r['railings'] = {}
    for name, (a, b, d) in edges.items():
        a, b, d = Vector(a), Vector(b), Vector(d)
        u = (b-a).normalized()
        widest, tops = 0, set()
        for h in HEIGHTS:
            run = 0
            for i in range(int((b-a).length/.01)):
                p = a+u*(i*.01+.005)-d*.35
                z = line(p.y) if 'stair,' in name else V.DECK
                n, _ = ray((p.x, p.y, z+h), (d.x, d.y, 0), .75)
                run = run+1 if n is None else 0
                widest = max(widest, run*.01)
        for i in range(1, int((b-a).length/.5)):
            p = a+u*i*.5
            z = line(p.y) if 'stair,' in name else V.DECK
            if name in ('balcony south', 'balcony east', 'balcony west'):
                p = p-d*.085
            n, t = ray((p.x, p.y, z+1.8), (0, 0, -1), 1.75)
            tops.add(round(1.8-t, 2))
        r['railings'][name] = dict(length=round((b-a).length, 2), widest_opening=round(widest, 3), top=sorted(tops))
        need(widest <= .12, f'railing {name} open {widest:.2f}')
        need(all(1.15 <= t <= 1.25 for t in tops), f'railing {name} height {sorted(tops)}')
    n = sum(ray((V.EAST-.3, y, V.DECK+.6), (1, 0, 0), 1)[0] is None for y in spans(V.IN_S, 6, .1))
    r['east end left open, rays through'] = n
    need(n > 90, 'east end should stay open')

    # stairs: along each walking line, height every 10 mm
    turning = bpy.data.objects['ST_外立面_南立面06_转梯_休息台与扶手']
    r['stairs'] = {}
    for name, points, risers, rise, width in (
            ('west', [((x, V.TOP_W+.4), (x, V.END_W+.005)) for x in (V.WX0+.15, -.5, V.WX1-.15)], 22, max(V.RISE_W), V.WX1-V.WX0),
            ('entry', [((V.TOP_E+.4, y), (V.START_E-.4, y)) for y in (V.EY0+.25, (V.EY0+V.EY1)/2, V.EY1-.25)], 32, V.RISE_E, V.EY1-V.EY0-2*V.SIDE)):
        out = []
        for a, b in points:
            a, b = Vector(a), Vector(b)
            m = int((b-a).length/.01)
            hs, head = [], 99
            for i in range(m+1):
                p = a+(b-a)*i/m
                z = V.WEST(p.y) if name == 'west' else V.ENTRY(p.x)
                n, t = ray((p.x, p.y, z+.6), (0, 0, -1), 1.2)
                hs.append(max(z+.6-t, V.GROUND if name == 'entry' else 0))   # the ground is not in the tree
                n, t = ray((p.x, p.y, hs[-1]+.05), (0, 0, 1), 6)
                head = min(head, t+.05)
            hs = [sorted(hs[max(0, i-1):i+2])[1] if 0 < i < len(hs)-1 else h for i, h in enumerate(hs)]
            steps = [round(p-q, 3) for p, q in zip(hs, hs[1:]) if abs(p-q) > .02]
            out.append(dict(risers=len(steps), low=min(steps), high=max(steps), headroom=round(head, 2), from_to=[round(hs[0]+DATUM, 3), round(hs[-1]+DATUM, 3)]))
            need(len(steps) == risers and abs(max(steps)-rise) < .004 and abs(min(steps)-rise) < .004, f'stair {name} {out[-1]}')
            need(head > 2.2, f'stair {name} headroom {head:.2f}')
        r['stairs'][name] = dict(width=round(width, 2), lines=out)
    levels = sorted({round(t, 3) for t in turning_levels(turning)}, )[:3]
    extra = bpy.data.objects['ST_外立面_转梯_底部加级']
    first = max(turning_levels(extra))
    r['stairs']['turning'] = [round(q-p, 3) for p, q in zip([V.DECK, first]+levels, [first]+levels)]
    need(all(.14 < h < .17 for h in r['stairs']['turning']), 'turning stair steps')

    # doors to the platform
    centres = [tuple(bpy.data.objects[q+'_门套'].matrix_world.translation) for q in KEYS]
    r['doors'] = doors(s, Near(s, centres), KEYS)
    for x, y in ((40.47, 9.35), (42.27, 9.35), (62.11, 10.64), (63.63, 10.64)):
        z = [round(V.ROOM+.3-ray((x+.25, y+d, V.ROOM+.3), (0, 0, -1), 1)[1], 3) for d in (-.35, .012)]
        r.setdefault('door step', []).append([x, *z])
        need(abs(z[0]-V.DECK) < .032 and z[1]-z[0] < .20, f'door step at {x}')

    # columns stand under or on something
    r['columns'] = []
    for x, y in V.COLUMNS_LOW:
        n, t = ray((x, y+.35, 5), (0, 0, 1), 6)
        r['columns'].append(['low', x, y, n, round(5+t+DATUM, 2)])
        need(n is not None, f'column {x} {y} carries nothing')
    for x in V.COLUMNS_DECK:
        n, t = ray((x, V.COLUMN_Y-.60, 11), (0, 0, 1), 4)
        r['columns'].append(['deck', x, V.COLUMN_Y, n, round(11+t+DATUM, 2)])

    # levels on the drawings, measured on the model
    r['levels'] = []
    for what, want, x, y in (('平台', 34.600, 12, 0), ('平台 梯口', 34.600, 40.5, -5), ('西梯顶', 34.600, -1.4, -5.2), ('西梯中间平台', 32.902, -1.4, -9.5), ('东段平台', 34.600, 70, 3)):
        n, t = ray((x+.07, y+.07, 11), (0, 0, -1), 6)
        r['levels'].append([what, want, round(11-t+DATUM, 3)])
        need(abs(11-t+DATUM-want) < .005, f'level {what}')
    n, t = ray((12, V.OUT_S+.02, 11), (0, 0, -1), 4)
    m, u = ray((12.3, V.OUT_S+.02, 7), (0, 0, 1), 4)
    r['levels'] += [['挡板顶（量取）', 35.48, round(11-t+DATUM, 3)], ['挡板底（量取）', 33.60, round(7+u+DATUM, 3)]]
    r['failed'] = bad
    return r


def turning_levels(o):
    m = o.matrix_world
    for f in o.data.polygons:
        if f.area > .3 and (m.to_3x3()@f.normal).normalized().z > .99:
            yield (m@f.center).z


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    part = args[0]
    if part == 'platform':
        if len(args) > 1:
            bpy.ops.wm.open_mainfile(filepath=args[1])
        else:
            read('STREAM', V.NEW)
        r = platform('STREAM')
    else:
        r = {'compare': earlier.compare, 'faces': earlier.faces}[part]('STREAM')
    if len(args) < 2:
        (V.OUT/f'audit_{part}_STREAM.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    for k, v in r.items():
        print('AUDIT', k, v, flush=True)
