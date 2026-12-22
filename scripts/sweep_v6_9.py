"""Stage 3 junction sweep. Read-only: looks at every storey from standing height and lists what should not be seen.

blender -b ... -P scripts/sweep_v6_9.py -- V6_8_9 2 [out.json]     one version, one storey

From a 1.2 m grid of standing points, 700 directions each:
  escape    the ray leaves the building without passing glass, so there is a gap
  back      the ray meets the inner side of a closed solid, so a face is missing or an end is open
  bare      the ray meets a study-model surface that has no finish
Points inside solids and points people cannot reach through any door are dropped. Open-air points only report 'back'.
Hits are grouped by object, material and half-metre cell. Positions are in the building frame, metres.
"""
from collections import Counter, defaultdict
from math import pi, sqrt
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_8_1 import read

FFL = {1: 4.162, 2: 9.162, 3: 13.662, 4: 18.162}
EYE, GRID, COUNT = 1.6, 1.2, 700
LOOSE = ('课椅', '课桌', '实验台', '联排椅', '抽气罩', '水槽柜', '讲台', '白板', '铭牌', '摄影台', '图示', '键鼠', '水带')
CLEAR = ('玻璃', '栏板', '天窗透光面', '透明罩')
BARE = '白模'


def gather(loose=LOOSE):
    """Every fixed surface of the building as one tree in the building frame. The atrium joins all storeys."""
    back = np.array(TURN.transposed())
    verts, polys, who, base = [], [], [], 0
    layer = bpy.context.view_layer
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or any(k in o.name for k in loose) or not o.visible_get(view_layer=layer):
            continue
        m = o.data
        co = np.empty(len(m.vertices)*3, np.float32)
        m.vertices.foreach_get('co', co)
        mw = np.array(o.matrix_world)
        co = (co.reshape(-1, 3)@mw[:3, :3].T+mw[:3, 3])@back.T+(70, -50, 0)
        m.calc_loop_triangles()
        tri = np.empty(len(m.loop_triangles)*3, np.int32)
        m.loop_triangles.foreach_get('vertices', tri)
        mat = np.empty(len(m.loop_triangles), np.int32)
        m.loop_triangles.foreach_get('material_index', mat)
        verts.append(co)
        polys.append(tri.reshape(-1, 3)+base)
        names = [x.name if x else '' for x in m.materials] or ['']
        who += [(o.name, names[min(i, len(names)-1)]) for i in mat.tolist()]
        base += len(co)
    return BVHTree.FromPolygons(np.concatenate(verts).tolist(), np.concatenate(polys).tolist(), epsilon=0), who


def sphere(n):
    i = np.arange(n)+.5
    z = 1-2*i/n
    a = pi*(1+sqrt(5))*i
    r = np.sqrt(1-z*z)
    return [Vector(v) for v in np.stack([r*np.cos(a), r*np.sin(a), z], 1).tolist()]


def sweep(floor):
    tree, who = gather()
    cast = tree.ray_cast
    dirs = sphere(COUNT)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    z = FFL[floor]+EYE
    eyes = {}
    for i in range(int(78/GRID)):
        for j in range(int(76/GRID)):
            p = Vector((.6+i*GRID, .6+j*GRID, z))
            q, n, _, d = cast(p, down)
            r, m, _, e = cast(p, up)
            # Standing on this floor and below a ceiling.
            if q is None or r is None or n.z < .5 or m.z > -.3 or not EYE-.25 < d < EYE+.25:
                continue
            hits = []
            for v in dirs:
                at, left, glass = p, 120., False
                while True:
                    q, n, k, d = cast(at, v, left)
                    if q is None:
                        kind, key, spot = ('' if glass else 'escape'), ('', ''), p+v*3
                        break
                    name, mat = who[k]
                    if any(c in mat for c in CLEAR):
                        glass = True
                        at, left = q+v*.0005, left-d
                        continue
                    kind = '' if glass else 'back' if n.dot(v) > .02 else 'bare' if BARE in mat else ''
                    key, spot = (name, mat), q
                    break
                if kind:
                    hits.append((kind, *key, spot, v))
            tally = Counter(h[0] for h in hits)
            if tally['back'] < COUNT*.2:                         # otherwise the point is inside a solid
                eyes[i, j] = p, hits, tally

    def walk(a, b):
        """Nothing but door leaves between two standing points, at knee and chest height."""
        for h in (.5, 1.1):
            at = a-Vector((0, 0, EYE-h))
            v = b-a
            left = v.length
            v.normalize()
            while True:
                q, _, k, d = cast(at, v, left)
                if q is None:
                    break
                if '门扇' not in who[k][0] and '闭门器' not in who[k][0] and '连杆' not in who[k][0]:
                    return False
                at, left = q+v*.0005, left-d-.0005
        return True

    # Rooms people can walk between, doors ignored. The largest group is the building, small ones are shafts.
    group, sizes = {}, []
    for start in eyes:
        if start in group:
            continue
        group[start], stack, n = len(sizes), [start], 0
        while stack:
            i, j = stack.pop()
            n += 1
            for a in range(-2, 3):
                for b in range(-2, 3):
                    k = i+a, j+b
                    if k in eyes and k not in group and walk(eyes[i, j][0], eyes[k][0]):
                        group[k] = len(sizes)
                        stack.append(k)
        sizes.append(n)
    main = max(range(len(sizes)), key=sizes.__getitem__)
    cut = [[round(eyes[k][0].x, 1), round(eyes[k][0].y, 1), sizes[g]] for k, g in group.items() if g != main]

    found = {}
    outdoor = 0
    for k, (p, hits, tally) in eyes.items():
        if group[k] != main:
            continue
        open_air = tally['escape'] > COUNT*.03
        outdoor += open_air
        for kind, name, mat, spot, v in hits:
            if open_air and kind != 'back':
                continue
            cell = tuple(round(c*2)/2 for c in (p if kind == 'escape' else spot))
            f = found.setdefault((kind, name, mat, cell), dict(rays=0, eyes=set(), sample=[]))
            f['rays'] += 1
            f['eyes'].add(k)
            if len(f['sample']) < 3:
                f['sample'].append([[round(c, 3) for c in p], [round(c, 4) for c in v], [round(c, 3) for c in spot]])
    rows = [dict(kind=k[0], object=k[1], material=k[2], cell=k[3], rays=v['rays'], eyes=len(v['eyes']), sample=v['sample'])
            for k, v in found.items()]
    rows.sort(key=lambda r: -r['rays'])
    return dict(eyes=sizes[main], outdoor=outdoor, cut_off=cut), rows


if __name__ == '__main__':
    version, floor = sys.argv[sys.argv.index('--')+1:][:2]
    if version != 'V6_8_9':
        from tidy_v6_9 import legacy                          # the finish test looks for earlier material names
        legacy()
    read('STREAM', version)
    eyes, rows = sweep(int(floor))
    out = sys.argv[-1]
    if out.endswith('.json'):
        Path(out).write_text(json.dumps(dict(eyes, rows=rows), ensure_ascii=False), encoding='utf8')
    total = defaultdict(int)
    for r in rows:
        total[r['kind'], r['object'], r['material']] += r['rays']
    print('floor', floor, {k: v if isinstance(v, int) else len(v) for k, v in eyes.items()}, flush=True)
    for k, v in sorted(total.items(), key=lambda t: -t[1])[:45]:
        print(v, *k, sep=' | ')
