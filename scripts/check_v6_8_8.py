"""Run all inherited regressions on V6.8.8 and the unchanged V6.8.1 library.

Same checks as check_v6_8_7, split so they can run side by side. Arguments after '--':
STREAM | Zhonghua_Yuhua | kit, each its own process, then 'pair' to compare the two models.
'shell' runs only the outer shell probes on STREAM.

One inherited expectation changes. V6.6 looked south from y = 60.10 m for a continuous north facade on 2F.
That line now runs through the library, whose south bay and neck are open there. Those two stretches are
replaced by probes of the wing's real envelope: slanted wall, north window and east wall.
"""
from pathlib import Path
import pickle
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8_1 as previous
from check_v6_3_1 import local
import check_v6_6
from stream_v6_8_8 import A, B, N, NEW, PANE, STEMS, TURN, U, read, slant_x

STORE = Path(tempfile.gettempdir())/'stream_v6_8_8_check'


OPEN = ((48.80, 57.815), (62.452, 65.43))  # x ranges on y = 60.10 that face the south bay and the neck
inherited_shell = check_v6_6.outer_shell


def world(x, y, z):
    return TURN @ Vector((x-70, y+50, z))


def outer_shell(ray):
    """The V6.6 probes, with the two open stretches moved to the wing's envelope."""
    moved = []
    south = TURN @ Vector((0, -1, 0))

    def look(p, d, dist):
        q = local(p)
        if abs(q.y-60.1) < .001 and (d-south).length < 1e-5 and any(a < q.x < b for a, b in OPEN):
            moved.append(q)
            return True
        return ray(p, d, dist)
    inherited_shell(look)
    count = 0
    length = (B-A).length
    lines = [
        ([A+U*(.6+i*.05)+N*.8 for i in range(int((length-3.4)/.05))], -N, 1.2),          # slanted wall
        ([Vector((slant_x(74.0)+1+i*.05, 74.1)) for i in range(int((76.9-slant_x(74.0)-1)/.05))], Vector((0, 1)), 1.0),
        ([Vector((76.7, 59.6+i*.05)) for i in range(int((PANE-59.7)/.05))], Vector((1, 0)), 1.2)]
    for points, d, limit in lines:
        for z in (9.18, 9.93, 10.72, 12.6, 12.9):                                       # 12.9 is above the ceiling
            for p in points:
                assert ray(world(p.x, p.y, z), TURN @ Vector((d.x, d.y, 0)), limit), ('library envelope', tuple(p), z)
                count += 1
    assert 0 < len(moved) < count, (len(moved), count)
    print('PASS: library envelope probes', count, 'in place of', len(moved), 'on the former facade line', flush=True)


check_v6_6.outer_shell = outer_shell


def shell():
    s = read('STREAM', NEW)
    dep = bpy.context.evaluated_depsgraph_get()

    def ray(p, d, dist):
        hit, _, _, _, o, _ = s.ray_cast(dep, p, d, distance=dist)
        return o.name if hit else ''
    outer_shell(ray)


def records():
    """Every per-model signature list the inherited checks filled, by module."""
    return {(n, k): getattr(m, k) for n, m in sorted(sys.modules.items()) if n.startswith('check_v6')
            for k in ('signatures', 'pairs', 'new') if isinstance(getattr(m, k, None), list)}


def one(stem):
    base = previous.old.prev.previous.previous.previous.baseline
    result, uvs = base.compare.__globals__['check'](stem, version=NEW, south=list(base.south_doors()), test_heads=previous.full)
    found = records()
    assert len(previous.old.pairs) == 1 and len(previous.old.prev.signatures) == 1
    assert all(len(v) <= 1 for v in found.values())
    STORE.mkdir(exist_ok=True)
    (STORE/(stem+'.pkl')).write_bytes(pickle.dumps((result, uvs, found)))
    print('PASS', stem, NEW, 'inherited checks;', sum(map(len, found.values())), 'signature sets', flush=True)


def pair():
    (a, uv_a, sig_a), (b, uv_b, sig_b) = (pickle.loads((STORE/(k+'.pkl')).read_bytes()) for k in STEMS)
    assert a == b and sig_a.keys() == sig_b.keys()
    for k in sig_a:
        assert sig_a[k] == sig_b[k], k
    assert uv_a.keys() == uv_b.keys()
    for name in uv_a:
        np.testing.assert_allclose(uv_a[name], uv_b[name], rtol=0, atol=5e-7, err_msg=name)
    print('PASS V6.8.8 pair: geometry, materials, UVs, packed data and', len(sig_a), 'signature lists', flush=True)


if __name__ == '__main__':
    what = sys.argv[-1]
    {'pair': pair, 'kit': previous.kit, 'shell': shell}.get(what, lambda: one(what))()
