"""Check STREAM V6.9.4 against V6.9.3. Read-only on the models.

blender -b ... -P scripts/audit_v6_9_4.py -- compare | faces | openings

compare, faces: as in audit_v6_9_2. openings: rays through the five doorways, thresholds, and the brick around them.
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_9_2 as earlier
from stream_v6 import TURN
from stream_v6_8_1 import read
import stream_v6_9_4 as V

earlier.OLD, earlier.NEW, earlier.TAG = V.OLD, V.NEW, V.TAG


def openings(stem):
    s = read(stem, V.NEW)
    dep = bpy.context.evaluated_depsgraph_get()
    M = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
    R = TURN.to_3x3()
    out = {}
    for f, side in V.DOORS:
        z, (y0, y1) = V.FLOORS[f], V.SPAN[side]
        through, stopped, ring, floor = 0, set(), [], []
        for y in np.arange(y0+.09, y1-.08, .05):
            for h in np.arange(.06, 2.06, .10):
                p, n = Vector((-1.2, y, z+h)), 0
                while p.x < 1.4:
                    hit, at, _, _, o, _ = s.ray_cast(dep, M@p, R@Vector((1, 0, 0)), distance=1.4-p.x)
                    if not hit:
                        break
                    if '西桥门' not in o.name:
                        stopped.add(o.name)
                        break
                    p.x += (at-M@p).length+.0005
                else:
                    pass
                through += 1
            hit, at, _, _, o, _ = s.ray_cast(dep, M@Vector((-.02, y, z+1.)), R@Vector((0, 0, -1)), distance=2)
            floor.append(round(1.-(at-M@Vector((-.02, y, z+1.))).length, 4) if hit else None)
        for y, h in [(y0-.05, 1.), (y1+.05, 1.), (y0-.05, 2.3), (y1+.05, 2.3), ((y0+y1)/2, V.HEAD+.05)]:
            hit, at, _, _, o, _ = s.ray_cast(dep, M@Vector((-1.2, y, z+h)), R@Vector((1, 0, 0)), distance=1.4)
            ring.append(o.name if hit else None)
        out[f'{f} {side}'] = dict(rays=through, blocked_by=sorted(stopped), threshold=sorted(set(floor), key=str), around=sorted(set(map(str, ring))))
    out['failed'] = [k for k, v in out.items() if v['blocked_by'] or None in v['threshold'] or 'None' in v['around']]
    return out


if __name__ == '__main__':
    part = sys.argv[sys.argv.index('--')+1]
    r = {'compare': earlier.compare, 'faces': earlier.faces, 'openings': openings}[part]('STREAM')
    (V.OUT/f'audit_{part}_STREAM.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    for k, v in r.items():
        print('AUDIT', k, str(v)[:1500], flush=True)
