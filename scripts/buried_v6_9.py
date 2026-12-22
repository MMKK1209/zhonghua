"""Stage 4 clean-up survey. Read-only: finds closed parts nobody can see because they sit inside other solids.

blender -b ... -P scripts/buried_v6_9.py -- V6_8_9 [part/of] out.json

Each connected part is sampled on its faces. A ray leaves every sample along the face normal and four slanted ways.
A part counts as buried when every ray meets the inner side of another solid within 0.6 m (that is, it starts inside one).
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_8_1 import read
from sweep_v6_9 import gather


def parts(m):
    """Connected parts of a mesh as arrays of face indices."""
    n = len(m.vertices)
    e = np.empty(len(m.edges)*2, np.int32)
    m.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    root = np.arange(n)
    while True:                                               # min-label propagation with pointer jumping
        low = np.minimum(root[e[:, 0]], root[e[:, 1]])
        new = root.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if (new == root).all():
            break
        root = new
    first = np.empty(len(m.loops), np.int32)
    m.loops.foreach_get('vertex_index', first)
    start = np.empty(len(m.polygons), np.int32)
    m.polygons.foreach_get('loop_start', start)
    groups = defaultdict(list)
    for i, r in enumerate(root[first[start]].tolist()):
        groups[r].append(i)
    return list(groups.values())


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    read('STREAM', args[0])
    k, n = (int(v) for v in args[1].split('/'))
    tree, who = gather(('课椅', '课桌', '联排椅', '摄影台', '图示'))
    back = TURN.transposed()
    out, total = [], 0
    objects = sorted((o for o in bpy.context.scene.objects if o.type == 'MESH' and o.visible_get()
                      and not any(q in o.name for q in ('课椅', '课桌', '联排椅', '摄影台', '图示', '水带'))), key=lambda o: o.name)
    cache = {}
    for o in objects[k::n]:
        m = o.data
        if m.name not in cache:
            cache[m.name] = [(f, [f[int(i)] for i in np.linspace(0, len(f)-1, min(len(f), 8))]) for f in parts(m)]
        M, R = o.matrix_world, back@o.matrix_world.to_3x3()
        for faces, probe in cache[m.name]:
            total += 1
            hidden = True
            for i in probe:
                p = m.polygons[i]
                c = back@(M@p.center)+Vector((70, -50, 0))
                d = (R@p.normal).normalized()
                u = d.orthogonal().normalized()
                w = d.cross(u)
                for v in (d, d+u*.8, d-u*.8, d+w*.8, d-w*.8):
                    v = v.normalized()
                    q, nn, j, t = tree.ray_cast(c+d*2e-4, v, .6)
                    if q is None or nn.dot(v) < .02:          # open space or the outside of something
                        hidden = False
                        break
                if not hidden:
                    break
            if hidden:
                out.append([o.name, len(faces), len(cache[m.name]), [round(x, 2) for x in c], min(faces)])
    Path(args[2]).write_text(json.dumps(dict(total=total, buried=out), ensure_ascii=False), encoding='utf8')
    print('parts', total, 'buried', len(out), 'faces', sum(r[1] for r in out), flush=True)
