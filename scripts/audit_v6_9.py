"""Check the V6.9 fittings on the saved model. Read-only. One process per model.

Every fitting: back against its wall or leaf (gap), nothing inside its volume, evidence written, plate moves with its door.
Naming: scheme, uniqueness, earlier names complete.
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_v6_3_1 import local
from stream_v6 import TURN
from stream_v6_8_1 import read
from stream_v6_9 import NEW, OUT, STEMS, TAG, WELL
from sweep_v6_9 import gather
from tidy_v6_9 import KINDS

WALL = ('标语', '国旗', '音箱左', '音箱右', '副屏', '插座', '配电箱', '标语牌', '门牌', '门顶疏散标志')


def main(stem):
    s = read(stem, NEW)
    back = TURN.transposed()
    new = [o for o in s.objects if o.type == 'MESH' and TAG in o.keys() and o.get(TAG) == '新建']
    tree, who = gather(('课椅', '课桌', '联排椅', '摄影台', '图示', '场地', *(k for k in WALL), '低位疏散标志', '消防水炮'))
    res, bad = Counter(), []
    worst = Counter()
    for o in new:
        for k in ('依据', '可信度', '未核实'):
            assert o.get(k), (o.name, k)
        kind = next((k for k in WALL if o.name.endswith(k)), '低位疏散标志' if '低位疏散标志' in o.name else '')
        if not kind:
            continue
        n = (back@(o.matrix_world.to_3x3()@Vector((0, -1, 0)))).normalized()
        r = Vector((-n.y, n.x, 0))
        pts = [local(o.matrix_world@v.co) for v in o.data.vertices]
        near = min(p.dot(n) for p in pts)
        lo, hi = [Vector((f(p.dot(r) for p in pts), f(p.z for p in pts))) for f in (min, max)]
        depth = max(p.dot(n) for p in pts)-near
        gap, hits = 1., 0
        for u in (.08, .3, .5, .7, .92):
            for v in (.08, .5, .92):
                foot = r*(lo.x+(hi.x-lo.x)*u)+n*near+Vector((0, 0, lo.y+(hi.y-lo.y)*v))
                p, left = foot+n*(depth+.05), depth+.09       # straight back towards the wall, past the fitting itself
                q, _, i, t = tree.ray_cast(p, -n, left)
                if q is not None:
                    d = (q-foot).dot(n)
                    gap = min(gap, abs(d))
                    hits += d > .013                          # something stands between the fitting's back and its front
        worst[kind] = max(worst[kind], round(gap*1000, 2))
        res[kind] += 1
        if gap > .001 or hits:
            bad.append((o.name, round(gap, 4), hits))
    # The 3F opening: walk along its edges and look across at four heights. The widest free stretch is the bar gap.
    free, low = 0., 9.
    for line in WELL:
        for a, b in zip(line, line[1:]):
            a, b = Vector((*a, 0)), Vector((*b, 0))
            u = (b-a).normalized()
            w = Vector((-u.y, u.x, 0))
            for h in (.3, .6, .95):
                run = 0.
                for i in range(int((b-a).length/.002)):
                    q = tree.ray_cast(a+u*.002*i+w*.35+Vector((0, 0, 13.652+h)), -w, .5)[0]
                    run = run+.002 if q is None else 0.
                    free = max(free, run)
            for i in range(1, 12):
                p = a+u*(b-a).length*i/12+w*.06
                q = tree.ray_cast(p+Vector((0, 0, 15.5)), Vector((0, 0, -1)), 3)[0]
                low = min(low, q.z-13.652)
    # Plates travel with their leaf.
    plates = [o for o in new if o.name.endswith('门牌')]
    assert all(o.parent and o.parent.name.endswith('门扇') for o in plates)
    before = {o: o.parent.matrix_world.inverted()@o.matrix_world for o in plates}
    where = {o: o.matrix_world.translation.copy() for o in plates}
    for f in {o.parent.parent for o in plates}:
        f['开度'] = 1.
        f.update_tag()
    bpy.context.view_layer.update()
    moved = 0
    for o in plates:
        assert max(abs(a-b) for x, y in zip(before[o], o.parent.matrix_world.inverted()@o.matrix_world) for a, b in zip(x, y)) < 1e-4, o.name
        moved += (o.matrix_world.translation-where[o]).length > .15
    # Names.
    names = {k: [x.name for x in getattr(bpy.data, k)] for k in KINDS}
    root = bpy.data.collections['ST_学习中心']
    inside = set(root.all_objects)
    odd = [o.name for o in inside if not re.match(r'ST_([1-4]F|外立面|镜头|灯光|底图|控制)_', o.name) or re.search(r'V\d|白模|\||\.\d{3}$', o.name)]
    mats = {m for o in inside if o.type == 'MESH' for m in o.data.materials}
    odd += [m.name for m in mats if not m.name.startswith('ST_')]
    empty = sum(len(o.data.materials) > len({p.material_index for p in o.data.polygons}) for o in {o.data: o for o in inside if o.type == 'MESH'}.values())
    report = dict(fittings=dict(sorted(res.items())), worst_gap_mm=dict(worst), problems=bad, opening_guard=dict(widest_gap_m=round(free, 3), lowest_top_m=round(low, 3)), plates=len(plates), plates_moving=moved,
                  objects=len(inside), names_off_scheme=odd[:20], meshes_with_empty_slots=empty)
    (OUT/f'audit_{stem}.json').write_text(json.dumps(report, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('AUDIT', stem, json.dumps(report, ensure_ascii=False), flush=True)
    assert free <= .11 and low >= 1.095
    assert not bad and moved == len(plates) and not odd and not empty
    print('PASS', stem, flush=True)


if __name__ == '__main__':
    main(next((k for k in STEMS if k in sys.argv), 'STREAM'))
