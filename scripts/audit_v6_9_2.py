"""Check V6.9.2 against V6.9.1. Read-only on the models. One process per model, side by side.

blender -b ... -P scripts/audit_v6_9_2.py -- STREAM | Zhonghua_Yuhua  compare | faces | terrace

compare: only tagged objects differ. faces: edited and new meshes stay closed, no empty or inside-out parts, true metric UV
layer; no exposed face of a changed object shares plane and place with a face of another material, counted in both versions.
terrace: the four double doors, floors and thresholds of both terraces, railings without a gap, panel sizes and heights.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_v6_9_1 import Near, doors, shape, state
from stream_v6 import TURN
from stream_v6_8_1 import read
from stream_v6_9_1 import points
from stream_v6_9_2 import NEW, OLD, OUT, STEMS, TAG
import terrace_v6_9_2 as T

KEYS = ['ST_3F_D312A', 'ST_3F_D312B', 'ST_4F_D457A', 'ST_4F_D457B']


def world(x, y, z):
    return TURN@Vector((x-70, y+50, z))


def faults(names):
    out, seen = {}, set()
    for n in sorted(names):
        o = bpy.data.objects.get(n)
        if o and o.type == 'MESH' and o.data not in seen:
            seen.add(o.data)
            bad = {k: v for k, v in shape(o).items() if v}
            if bad:
                out[n] = bad
    return out


def overlaps(names):
    """Points on changed faces that share plane, place and direction with another part's face, which would flicker."""
    tri, normal, who, solid, finish = [], [], [], [], []
    slots = {m.name: i for i, m in enumerate(bpy.data.materials)}
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and len(o.data.polygons)
               and '图示' not in o.name and '摄影台' not in o.name]
    from stream_v6_9_1 import pieces
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for n in names:
        if n in bpy.data.objects:
            p = points(bpy.data.objects[n])
            lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
    base = 0
    labels = []
    for i, o in enumerate(objects):
        p = points(o)
        if (p.min(0) > hi+.1).any() or (p.max(0) < lo-.1).any():
            continue
        o.data.calc_loop_triangles()
        t = np.empty(len(o.data.loop_triangles)*3, int)
        o.data.loop_triangles.foreach_get('vertices', t)
        t = t.reshape(-1, 3)
        q = p[t]
        c = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
        a = np.linalg.norm(c, axis=1)
        ok = a > 1e-7
        tri.append(q[ok])
        normal.append(c[ok]/a[ok, None])
        who.append(np.full(ok.sum(), len(labels)))
        solid.append(pieces(o.data)[t[ok, 0]]+base)
        mi = np.empty(len(o.data.loop_triangles), int)
        o.data.loop_triangles.foreach_get('material_index', mi)
        table = np.array([slots[m.name] if m else -1 for m in o.data.materials] or [-1])
        finish.append(table[np.minimum(mi, len(table)-1)][ok])
        base += len(p)
        labels.append(o.name)
    tri, normal, who, solid, finish = (np.concatenate(v) for v in (tri, normal, who, solid, finish))
    tree = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri)*3).reshape(-1, 3).tolist(), epsilon=0)
    want = np.isin(who, [i for i, n in enumerate(labels) if n in names])
    area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)/2
    hits, where = Counter(), {}
    for i in np.flatnonzero(want & (area > .0004)):
        for w in ((1/3, 1/3, 1/3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7))[:4 if area[i] > .05 else 1]:
            p = Vector(w@tri[i])
            close = [j for _, _, j, _ in tree.find_nearest_range(p, .00012)]
            if any(normal[i]@normal[j] < -.9999 for j in close):  # two bodies touch here, the face is hidden
                continue
            for j in close:
                if finish[j] != finish[i] and solid[j] != solid[i] and normal[i]@normal[j] > .9999:
                    # visible only if nothing of a third body covers it within a millimetre
                    n = Vector(normal[i])
                    q = tree.ray_cast(p+n*.0004, n, .02)
                    if q[0] is None:
                        k = tuple(sorted((labels[who[i]], labels[who[j]])))
                        hits[k] += 1
                        where.setdefault(k, [round(float(v), 2) for v in (Vector(TURN.transposed()@p)-Vector((-70, 50, 0)))])
                    break
    return [[*k, n, where[k]] for k, n in hits.most_common()], int(want.sum())


def compare(stem):
    a = state(read(stem, OLD))
    b = state(read(stem, NEW))
    tagged = {o.name for o in bpy.data.objects if o.type == 'MESH' and TAG in o.keys()}
    changed = {k for k in a.keys() & b.keys() if a[k] != b[k]}
    added = b.keys()-a.keys()
    return dict(missing=sorted(a.keys()-b.keys()), added=sorted(added), untagged=sorted(changed-tagged),
                tagged_unchanged=sorted((tagged & a.keys())-changed), changed=sorted(changed), objects=len(b),
                added_without_earlier_name=sorted(n for n in added if '旧名' not in bpy.data.objects[n].keys()))


def faces(stem):
    read(stem, NEW)
    tagged = {o.name for o in bpy.data.objects if o.type == 'MESH' and TAG in o.keys()}
    bad = faults(tagged)
    new, n = overlaps(tagged)
    read(stem, OLD)
    before = {(a, b): k for a, b, k, _ in overlaps(tagged)[0]}
    return dict(mesh_faults=bad, triangles_tested=n, overlaps_now=sum(r[2] for r in new), overlaps_before=sum(before.values()),
                more_than_before=[r+[before.get((r[0], r[1]), 0)] for r in new if r[2] > before.get((r[0], r[1]), 0)])


def terrace(stem):
    s = read(stem, OLD)                                       # the third floor pair as it was, for comparison
    centres = [tuple(bpy.data.objects[k+'_门套'].matrix_world.translation) for k in KEYS[:2]]
    report = dict(doors_before=doors(s, Near(s, centres), KEYS[:2]))
    s = read(stem, NEW)
    centres = [tuple(bpy.data.objects[k+'_门套'].matrix_world.translation) for k in KEYS]
    near = Near(s, centres)
    report['doors'] = doors(s, near, KEYS)
    dep = bpy.context.evaluated_depsgraph_get()

    def ray(p, d, dist):
        hit, at, _, _, o, _ = s.ray_cast(dep, world(*p), TURN@Vector(d), distance=dist)
        return (o.name, (at-world(*p)).length) if hit else (None, dist)
    # floors: a grid of plumb lines over both terraces and through the doorways
    for name, z, x0 in (('3F', T.FLOOR, T.INSIDE), ('4F', T.ROOF, .4)):
        heights, holes = Counter(), 0
        for i in range(60):
            for j in range(40):
                u, v = (i+.5)/60, (j+.5)/40
                a, b, c, d = T.ring(x0+.05, T.INSIDE+.05, (T.RAIL, .2), (T.BACK, .05))
                p = a.lerp(b, u).lerp(d.lerp(c, u), v)
                if name == '4F' and p.x < 10.6:
                    continue
                if (p-T.COLUMN).length < T.RADIUS+.01:
                    continue
                n, t = ray((p.x, p.y, z+1.), (0, 0, -1), 3)
                holes += n is None
                heights[round(z+1.-t, 3)] += 1
        report[name+' floor'] = dict(heights={str(k): v for k, v in heights.most_common(6)}, holes=holes)
    for name, z, xs in (('3F', T.FLOOR, (14.44, 15.89)), ('4F', T.ROOF, (12.69, 14.14))):
        for x in xs:                                          # along the way through each door, leaves ignored
            path = []
            for i in range(80):
                y = 3.4+i*.03
                n, t = ray((x, y, z+.25), (0, 0, -1), 1)
                h = z+.25-t
                if n and '门扇' not in n:
                    path.append(h)
            flat = [sorted(path[i-1:i+2])[1] for i in range(1, len(path)-1)]      # a single dip is an open joint in the paving
            report[f'{name} threshold x={x}'] = round(max(abs(q-p) for p, q in zip(flat, flat[1:])), 4)
    # railings: from inside straight out every 40 mm, at five heights
    for name, z, line, ends in (('3F', T.FLOOR, T.RAIL, ((T.LEFT, T.INSIDE), (T.RIGHT, T.INSIDE))),
                                ('4F front', T.ROOF, T.RAIL, (None, (T.RIGHT, .41))), ('4F side', T.ROOF, T.RIGHT, (None, None))):
        if name == '4F side':
            a, b = T.RAIL.meet(.05, T.RIGHT, .41), T.RIGHT.meet(.41, T.BACK, .06)
        else:
            a = T.RAIL.meet(.05, *ends[0]) if ends[0] else T.RAIL.meet(.05, T.Line((10.41, 0), (10.41, 9), T.HEART))
            b = T.RAIL.meet(.05, *ends[1])
        d = (b-a).normalized()
        m = Vector((-d.y, d.x))
        if m.dot(Vector(T.HEART)+Vector((0, 2))-a) < 0:
            m = -m
        gaps, total, tops = [], 0, set()
        for i in range(int((b-a).length/.04)+1):
            p = a+d*min(i*.04+.002, (b-a).length-.002)+m*.3
            if (p-m*.3-T.COLUMN).length < T.RADIUS+.035:      # the column closes this stretch, 30 mm clear beside it
                continue
            for h in (.10, .35, .60, .90, 1.17):
                n, t = ray((p.x, p.y, z+h), (-m.x, -m.y, 0), .5)
                if n is None:
                    gaps.append([round(i*.04, 2), h])
                total += 1
            q = p-m*.3
            n, t = ray((q.x, q.y, z+1.6), (0, 0, -1), 1)
            tops.add(round(1.6-t, 3) if n and '栏板' in n else None)
        report[name+' railing'] = dict(length=round((b-a).length, 2), rays=total, gaps=gaps, top=[t for t in tops if t])
    return report


if __name__ == '__main__':
    stem = next(k for k in STEMS if k in sys.argv)
    part = sys.argv[-1]
    r = {'compare': compare, 'faces': faces, 'terrace': terrace}[part](stem)
    (OUT/f'audit_{part}_{stem}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    for k, v in r.items():
        print('AUDIT', stem, k, len(v) if k in ('changed',) else v, flush=True)
