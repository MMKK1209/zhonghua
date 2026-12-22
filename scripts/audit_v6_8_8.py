"""Reopen the V6.8.8 pair and measure the library as a space.

Floor cover, clear height, enclosure and finish are sampled with rays from a 250 mm grid.
Walking is a flood fill for a 0.5 m wide, 1.8 m tall body with the doors swung out of the way.
"""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_line

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_8 import NEW, OUT, STEMS, ROOM, INNER, FREE, C, CEIL, FFL, TAG, read
from check_v6_3_1 import local

G = .25


def area(poly):
    return abs(sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(poly, poly[1:]+poly[:1])))/2


def within(poly, x, y, margin):
    odd = False
    for p, q in zip(poly, poly[1:]+poly[:1]):
        if (p[1] > y) != (q[1] > y) and x < p[0]+(y-p[1])*(q[0]-p[0])/(q[1]-p[1]):
            odd = not odd
        c, t = intersect_point_line(Vector((x, y)), Vector(p[:2]), Vector(q[:2]))
        c = Vector(p[:2]) if t < 0 else Vector(q[:2]) if t > 1 else c
        if (Vector((x, y))-c).length < margin:
            return False
    return odd


def grid(poly, margin):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for i in range(int((max(xs)-min(xs))/G)+1):
        for j in range(int((max(ys)-min(ys))/G)+1):
            x, y = min(xs)+(i+.5)*G, min(ys)+(j+.5)*G
            if within(poly, x, y, margin) and not (poly is LIBRARY and any(
                    max(abs(x-c.x), abs(y-c.y)) < C+margin for c in FREE)):
                yield x, y


LIBRARY = [tuple(p) for p, _ in ROOM]
OFFICE = [tuple(p) for p, _ in INNER]


class Region:
    """One BVH in the building frame for everything near the library, modifiers applied."""

    def __init__(self, s, skip=()):
        dep = bpy.context.evaluated_depsgraph_get()
        co, tris, self.owner = [], [], []
        for o in s.objects:
            if o.type != 'MESH' or not o.visible_get() or o in skip:
                continue
            box = [local(o.matrix_world @ Vector(c)) for c in o.bound_box]
            if any(max(p[i] for p in box) < lo or min(p[i] for p in box) > hi
                   for i, (lo, hi) in enumerate(((44, 82), (43, 82), (8, 15)))):
                continue
            e = o.evaluated_get(dep)
            m = e.to_mesh()
            m.calc_loop_triangles()
            base = len(co)
            co += [local(o.matrix_world @ v.co) for v in m.vertices]
            names = [q.name if q else '' for q in m.materials] or ['']
            for t in m.loop_triangles:
                tris.append([base+i for i in t.vertices])
                self.owner.append((o.name, names[t.material_index]))
            e.to_mesh_clear()
        self.tree = BVHTree.FromPolygons(co, tris, all_triangles=True)

    def cast(self, p, d, reach=80):
        q, _, i, _ = self.tree.ray_cast(Vector(p), Vector(d), reach)
        return (None, None, None) if q is None else (self.owner[i][0], q, self.owner[i][1])


def main(stem):
    s = read(stem, NEW)
    cast = Region(s).cast
    # Corridor side: skirting, shadow gap and paint must show, not the bare wall behind them.
    hall = 0
    for z, face in ((9.2, 47.571), (9.268, 47.582), (10.5, 47.584), (13.0, 47.584)):
        for i in range(98):
            x = 48.2+i*.1
            if not 52.55 < x < 53.95:
                n, q, _ = cast((x, 46.6, z), (0, 1, 0), 3)
                assert n and '走廊侧墙面' in n and abs(q.y-face) < .002, ('corridor finish', round(x, 2), z, n, q)
                hall += 1
    print('PASS corridor finish', hall, flush=True)
    out = {}
    for name, poly in (('图书馆', LIBRARY), ('内室', OFFICE)):
        pts = list(grid(poly, .06))
        floor, height, leaks, raw = [], [], [], {}
        for x, y in pts:
            n, q, _ = cast((x, y, FFL+1.2), (0, 0, -1))
            if n is None or abs(q.z-FFL) > .001:
                floor.append((x, y, n))
            n, up, _ = cast((x, y, FFL+1.2), (0, 0, 1))
            height.append(round(up.z-FFL, 3) if n else None)
        for x, y in pts[::7]:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.707, .707), (-.707, .707), (.707, -.707), (-.707, -.707)):
                for z in (FFL+.05, FFL+1.6, CEIL-.05):
                    if z > 12.2 and y > 74.39:
                        continue  # inside the lining over the north window
                    n, q, m = cast((x, y, z), (dx, dy, 0))
                    if n is None:
                        leaks.append((round(x, 2), round(y, 2), round(z, 2), dx, dy))
                    elif not n.startswith(('GEO-V6.8.8', 'GEO-V6.6 D', 'GEO-V6.2 D')):
                        raw.setdefault(n+' / '+m, []).append([round(v, 2) for v in q])
        out[name] = dict(net_area_m2=round(area(poly)-(len(FREE)*(2*C)**2 if poly is LIBRARY else 0), 1), samples=len(pts),
                         floor_misses=len(floor), clear_height=sorted(set(height)), rays_to_nothing=len(leaks),
                         other_surfaces={k: (len(v), v[:3]) for k, v in raw.items()})
    # Walk from the corridor with the three interior doors out of the way.
    skip = {o for o in s.objects for key in ('D35', 'D36', 'D59')
            if f' {key} ' in o.name and o.name.endswith(('门扇', '连杆', '滑块'))}
    assert skip
    cast = Region(s, skip).cast
    step = .1
    def free(i, j):
        x, y = 47+i*step, 46.6+j*step
        for z in (.15, .9, 1.75):
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                if cast((x, y, FFL+z), d, .25)[0]:
                    return False
        n, q, _ = cast((x, y, FFL+1), (0, 0, -1), 1.3)
        return n is not None and abs(q.z-FFL) < .004
    seen, stack = {(60, 4)}, [(60, 4)]
    assert free(60, 4), 'corridor start is blocked'
    while stack:
        i, j = stack.pop()
        for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if 0 <= a <= 310 and 0 <= b <= 285 and (a, b) not in seen and free(a, b):
                seen.add((a, b))
                stack.append((a, b))
    reach = lambda x, y: (round((x-47)/step), round((y-46.6)/step)) in seen
    out['walk'] = {k: reach(*p) for k, p in dict(南侧一跨=(53, 52), 梯形翼西=(56, 66), 梯形翼东北=(75, 72), 颈部入口=(63.9, 57),
                                                 值班凹口=(66, 56), 内室=(70, 55), 关闭的楼梯间_对照=(60.2, 50.6)).items()}
    out['walk']['图书馆可站面积_m2'] = round(sum(within(LIBRARY, 47+i*step, 46.6+j*step, 0) for i, j in seen)*step**2, 1)
    out['frames'] = sum(o.name.endswith('门套') for o in s.objects)
    out['tagged'] = sorted(o.name for o in s.objects if TAG in o.keys())
    return out


if __name__ == '__main__':
    stem = next((k for k in STEMS if k in sys.argv), 'STREAM')
    result = main(stem)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'audit_{stem}.json').write_text(json.dumps(result, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k != 'tagged'}, ensure_ascii=False, indent=1), len(result['tagged']))
