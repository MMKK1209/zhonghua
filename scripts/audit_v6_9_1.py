"""Check V6.9.1 against V6.9. Read-only on the models. One process per model, side by side.

blender -b ... -P scripts/audit_v6_9_1.py -- STREAM | Zhonghua_Yuhua  compare | doors

Only tagged objects may differ. Edited meshes stay closed, with no flipped or empty faces and a true metric UV layer.
Doors: clear width between the casings, wall closed behind the casing, leaves and closers driven correctly, no new collision
over the swing. Rear steps of the two stepped classrooms: no rise above one step.
"""
from collections import Counter
from hashlib import sha256
import json
from math import pi
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_8_1 import PITCH, UV, read, signature
from stream_v6_9_1 import CASING, NEW, OLD, OUT, STEMS, TAG, points
from west_rear_v6_9_1 import KEY


def state(s):
    mesh = {}
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if o.data not in mesh:
            mesh[o.data] = signature(o.data)
        drivers = [(d.data_path, d.driver.expression) for d in o.animation_data.drivers] if o.animation_data else []
        out[o.name] = (mesh[o.data], sha256(np.round(np.array(o.matrix_world), 6).tobytes()).hexdigest(), str(drivers),
                       o.parent.name if o.parent else '', sorted(c.name for c in o.users_collection), o.hide_render)
    return out


def shape(o):
    """Faults of one mesh: open edges, zero faces, inside-out parts, wrong texture scale."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bad = Counter(open=sum(not e.is_manifold for e in bm.edges), zero=sum(f.calc_area() < 1e-9 for f in bm.faces))
    uv = bm.loops.layers.uv[UV]
    for f in bm.faces:
        for l in f.loops:
            a = (l.vert.co-l.link_loop_next.vert.co).length
            b = (l[uv].uv-l.link_loop_next[uv].uv).length*PITCH
            bad['uv'] += abs(a-b) > max(2e-4, a*.01)
    seen = set()
    for f in bm.faces:
        if f in seen:
            continue
        part, stack = {f}, [f]
        while stack:
            for e in stack.pop().edges:
                for g in e.link_faces:
                    if g not in part:
                        part.add(g)
                        stack.append(g)
        seen |= part
        c = f.verts[0].co
        vol = sum((v[0].co-c).dot((v[i].co-c).cross(v[i+1].co-c)) for g in part for v in [g.verts] for i in range(1, len(v)-1))
        bad['flipped'] += vol < -1e-9
    bm.free()
    return bad


class Near:
    """Triangles of everything fixed, cut out around one place at a time."""

    def __init__(self, s, centres):
        self.names, tri, who = [], [], []
        c = np.array(centres)
        for o in s.objects:
            if o.type != 'MESH' or '图示' in o.name or '摄影台' in o.name or not len(o.data.polygons) or o.hide_render:
                continue
            m = np.array(o.matrix_world)
            box = np.array([list(b) for b in o.bound_box])@m[:3, :3].T+m[:3, 3]
            close = c[((c > box.min(0)-[2, 2, 3.2]) & (c < box.max(0)+[2, 2, 3.2])).all(1)]
            if not len(close):
                continue
            o.data.calc_loop_triangles()
            t = np.empty(len(o.data.loop_triangles)*3, int)
            o.data.loop_triangles.foreach_get('vertices', t)
            t = points(o)[t].reshape(-1, 3, 3)
            lo, hi = t.min(1), t.max(1)
            keep = np.zeros(len(t), bool)
            for q in close:
                keep |= ((lo < q+[2, 2, 3.2]) & (hi > q-[2, 2, 3.2])).all(1)
            tri.append(t[keep])
            who.append(np.full(keep.sum(), len(self.names)))
            self.names.append(o.name)
        self.tri, self.who = np.concatenate(tri), np.concatenate(who)
        self.lo, self.hi = self.tri.min(1), self.tri.max(1)

    def at(self, q):
        keep = ((self.lo < q+np.array([2, 2, 3.2])) & (self.hi > q-np.array([2, 2, 3.2]))).all(1)
        t = self.tri[keep]
        world.names = self.names
        return BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t)*3).reshape(-1, 3).tolist(), epsilon=0), self.who[keep]


class world:
    names = []


def cast(tree, who, p, d, dist, skip):
    """First hit whose owner does not start with skip."""
    p, left = p.copy(), dist
    while left > 0:
        q, _, i, t = tree.ray_cast(p, d, left)
        if q is None:
            return None
        n = world.names[who[i]]
        if not n.startswith(skip):
            return n, dist-left+t
        p, left = q+d*1e-4, left-t-1e-4
    return None


def doors(s, near, keys):
    out = {}
    for key in keys:
        o = bpy.data.objects[key+'_门套']
        M = o.matrix_world
        tree, who = near.at(np.array(M.translation))
        x, y, z = (M.to_3x3()@Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
        at = lambda a, b, c: M.translation+x*a+y*b+z*c
        w = 2*(max(v.co.x for v in o.data.vertices)-CASING)
        parts = tuple(f'{key}_{k}' for k in ('L', 'R', '缝隙', '门头'))
        clear = 9.
        for h in (.3, 1.0, 1.7):                              # between the casings, right through the wall thickness
            for b in (-.12, -.06, 0, .05, .09):
                a = [cast(tree, who, at(0, b, h), x*k, 3, parts) for k in (-1, 1)]
                clear = min(clear, sum(3 if q is None else q[1] for q in a))
        leak = 0
        for k in (-1, 1):
            for e in (-.004, .01, .03, .05, .09):             # through the wall from corridor to room beside the opening
                for h in (.05, .6, 1.29, 1.31, 2.0, 2.35):
                    leak += cast(tree, who, at(k*(w/2+e), -.3, h), y, .6, parts) is None
        hits = set()
        for k, sign in (('L', 1), ('R', -1)):
            leaf = bpy.data.objects[f'{key}_{k}门扇']
            xs = [v.co.x*sign for v in leaf.data.vertices]
            length = max(xs)
            for step in range(1, 10):
                turn = Matrix.Rotation(sign*step*pi/18, 4, 'Z')
                R = M@Matrix.Translation(leaf.location)@turn
                for h in (.1, 1.05, 2.2):
                    for b in (-.045, 0):
                        p, q = R@Vector((sign*.1, b, h)), R@Vector((sign*(length+.005), b, h))
                        r = cast(tree, who, p, (q-p).normalized(), (q-p).length, key)
                        if r:
                            hits.add(r[0])
            d = bpy.data.objects[f'{key}_{k}滑块'].animation_data.drivers[0].driver.expression
            first = float(d.split('+')[0]) if d[0] != '-' else -float(d[1:].split('+')[0])
            assert abs(first-leaf.location.x) < 2e-5, (key, first, leaf.location.x)
        out[key] = dict(opening=round(w, 4), clear=round(clear, 4), leak=leak, swing_hits=sorted(hits))
    return out


REAR = [(66.2, 45.25, 4.162), (66.2, 45.25, 9.162)]
WEST = (10.4, 34.585, 4.162)


def rises(near):
    """Highest single rise on the way through the rear door, and in reverse."""
    out = {}
    for f, (rx, ry, z) in enumerate(REAR, 1):
        tree, who = near.at(np.array(TURN@Vector((rx-70, ry+50, z))))
        for y in (44.9, 45.25, 45.6):
            prev, up = None, 0.
            for i in range(88):
                p = TURN@Vector((64.4+i*.04-70, y+50, z+1.2))
                r = tree.ray_cast(p, Vector((0, 0, -1)), 1.5)
                h = r[0].z
                up = max(up, abs(h-prev)) if prev is not None else 0
                prev = h
            out[f'{f}F y={y}'] = round(up, 4)
        for k in (-1, 1):                                     # both cheeks: skirting stands 16 mm proud right down to the floor
            d = TURN@Vector((0, k, 0))
            q = [tree.ray_cast(TURN@Vector((65.12-70, 45.29+50, z+h)), d, 2)[3] for h in (.03, .07, .3)]
            out[f'{f}F skirting {k:+}'] = [round(q[2]-v, 3) for v in q[:2]]
    return out


def west(near):
    """The new rear door: every rise on three lines through it, and free height above the steps."""
    tree, who = near.at(np.array(TURN@Vector((WEST[0]-70, WEST[1]+50, WEST[2]))))
    out = {}
    for y in (34.2, 34.585, 34.95):
        prev, up, low = None, 0., 9.
        for i in range(98):
            p = TURN@Vector((12.3-i*.04-70, y+50, WEST[2]+1.2))
            h = tree.ray_cast(p, Vector((0, 0, -1)), 1.5)[0].z
            q = cast(tree, who, p, Vector((0, 0, 1)), 6, tuple(f'{KEY}_{k}' for k in 'LR'))   # leaves are shut here
            low = min(low, 9 if q is None else p.z+q[1]-h)
            up = max(up, abs(h-prev)) if prev is not None else 0
            prev = h
        out[f'y={y}'] = dict(highest_rise=round(up, 4), lowest_head=round(low, 3), end=round(prev-WEST[2], 3))
    return out


def compare(stem, keys):
    a = state(read(stem, OLD))
    b = state(read(stem, NEW))
    tagged = {o.name for o in bpy.data.objects if o.type == 'MESH' and TAG in o.keys()}
    changed = {k for k in a.keys() & b.keys() if a[k] != b[k]}
    follow = {k for k in changed-tagged if any(k.startswith(q+'_') for q in keys) and k.endswith(('连杆', '门牌', '标志'))}
    faults, done = {}, set()
    for n in sorted(tagged):
        o = bpy.data.objects[n]
        if o.data not in done:
            done.add(o.data)
            bad = {k: v for k, v in shape(o).items() if v}
            if bad:
                faults[n] = bad
    return dict(missing=sorted(a.keys()-b.keys()), added=sorted(b.keys()-a.keys()), untagged=sorted(changed-tagged-follow),
                tagged_unchanged=sorted((tagged & a.keys())-changed), changed=len(changed), objects=len(b), mesh_faults=faults)


def passage(stem, keys):
    result = []
    for version in (OLD, NEW):
        s = read(stem, version)
        centres = [tuple(bpy.data.objects[k+'_门套'].matrix_world.translation) for k in keys]
        near = Near(s, centres+[tuple(TURN@Vector((x-70, y+50, z))) for x, y, z in [*REAR, WEST]])
        result.append((doors(s, near, keys), rises(near)))
    new = dict(door=doors(s, near, [KEY])[KEY], **west(near))
    (da, ra), (db, rb) = result
    hits = {k: sorted(set(db[k]['swing_hits'])-set(da[k]['swing_hits'])) for k in keys}
    return dict(west_rear_door=new, rises_before=ra, rises_after=rb, new_swing_hits={k: v for k, v in hits.items() if v},
                new_leaks={k: (da[k]['leak'], db[k]['leak']) for k in keys if db[k]['leak'] > da[k]['leak']},
                clear_before=Counter(round(v['clear'], 2) for v in da.values()), clear_after=Counter(round(v['clear'], 2) for v in db.values()),
                tightest_after=sorted((v['clear'], k) for k, v in db.items())[:6], doors={k: [da[k], db[k]] for k in keys})


def main(stem, part):
    log = json.loads((OUT/f'changes_{stem}.json').read_text(encoding='utf8'))
    keys = [r[0] for r in log['doors']+log['kept']]
    report = {'compare': compare, 'doors': passage}[part](stem, keys)
    (OUT/f'audit_{part}_{stem}.json').write_text(json.dumps(report, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    for k, v in report.items():
        if k != 'doors':
            print('AUDIT', stem, k, v, flush=True)


if __name__ == '__main__':
    main(next(k for k in STEMS if k in sys.argv), sys.argv[-1])
