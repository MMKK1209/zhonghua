"""Read back both pairs. Trace exact face contacts to connected closed shells."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_2 import OLD, NEW, OUT, STEMS, TARGETS, GABLE, NOTES, HEAD, D22
from stream_v6_8_1 import signature
from stream_v6_3_2 import FFL, X, Y, JAMB
from stream_v6 import TURN, world
from check_v6_3_1 import local


def retained(o, original):
    """Polygon order, winding, material assignment and all UVs on every surviving face."""
    m = o.data
    omit = {i for _,start in TARGETS[o.name] for i in range(start,start+6)} if original else set()
    return [(p.material_index, tuple((tuple(m.vertices[m.loops[i].vertex_index].co),
                tuple(tuple(layer.data[i].uv) for layer in m.uv_layers)) for i in p.loop_indices))
            for p in m.polygons if p.index not in omit]


def shell(face, cache):
    if face in cache:
        return cache[face]
    stack, group = [face], {face}
    while stack:
        current = stack.pop()
        for e in current.edges:
            assert e.is_manifold and e.is_contiguous
            for f in e.link_faces:
                if f not in group:
                    stack.append(f)
                    group.add(f)
    # Evaluate signed volume relative to a nearby point to reduce cancellation.
    p = face.verts[0].co
    volume = 0.
    for f in group:
        a, b, *rest = [v.co-p for v in f.verts]
        for c in rest:
            volume += a.dot(b.cross(c))/6
            b = c
    assert volume > 0, (face.index, volume)
    result = min(f.index for f in group)
    cache.update(dict.fromkeys(group, result))
    return result


def contacts(findings):
    """One row per exact coordinate match, in V6.8.2 source polygon order."""
    rows = []
    for name, note in sorted(findings.items()):
        if not note.get('coincident'):
            continue
        bm = bmesh.new()
        m = bpy.data.meshes[name]
        bm.from_mesh(m)
        cache, seen = {}, {}
        for f in bm.faces:
            key = tuple(sorted(tuple(v.co) for v in f.verts))
            if key in seen:
                other = seen[key]
                a, b = shell(other, cache), shell(f, cache)
                assert a != b and other.normal.dot(f.normal) <= -.9999
                # Opposite cycles with the same edges, not just the same point set.
                seq = [tuple(v.co) for v in reversed(list(other.verts))]
                cur = [tuple(v.co) for v in f.verts]
                start = seq.index(cur[0])
                assert seq[start:]+seq[:start] == cur
                rows.append([name,other.index,f.index,a,b,other.material_index,f.material_index])
            seen[key] = f
        bm.free()
    assert len(rows) == 3595, len(rows)
    return rows


def overlap():
    """Width of the shared strip at the head in the building's local coordinates."""
    s = bpy.context.scene
    old, new = s.objects[D22], s.objects[HEAD]
    assert (old.matrix_world.translation-new.matrix_world.translation).xy.length < .00002
    assert old.matrix_world.to_3x3() == new.matrix_world.to_3x3()
    end = max(old.data.vertices[i].co.x for i in range(32,40))
    start = min(new.data.vertices[i].co.x for i in range(4704,4712))
    assert abs(end-JAMB)<.00001
    return round((end-start)*1000,3)


def probes():
    scene = bpy.context.scene
    dep = bpy.context.evaluated_depsgraph_get()

    def cast(p, d, limit):
        hit,q,_,idx,o,_ = scene.ray_cast(dep,world(Vector(p)),TURN@Vector(d),distance=limit)
        assert hit, p
        return o, local(q), idx

    # Continuous strip including both sides of the old junction. Heights avoid bevels.
    worst = 0.
    for i in range(121):
        x = 48.16+(JAMB-.01-48.16)*i/120
        for h,depth in ((.06,.115),(.115,.117),(.22,.098),(1.5,.098),(2.5,.098),(3.5,.098)):
            o,q,_ = cast((x,47.8,FFL+h),(0,1,0),.4)
            worst = max(worst,abs(q.y-(Y(565)-depth)))
            assert '展示橱窗与墙脚' in o.name and worst < .0001,(x,h,q,o.name,worst)
    # Test the two finishes on either side of the corrected butt joint.
    for delta, owner in ((-.005,D22),(.005,HEAD)):
        for h in (2.5,3.5,4.0):
            o,q,_ = cast((JAMB+delta,47.8,FFL+h),(0,1,0),.4)
            assert o.name == owner and abs(q.y-(Y(565)-.098))<.0001, (h,o.name,q)
    stair = []
    core = scene.objects['GEO-V4 1F | 待核 · 中庭大阶梯'].evaluated_get(dep)
    inv = core.matrix_world.inverted()
    for y in (32.4,32.5,32.6):
        for z in (4.6,5.2,5.8,6.3):
            # C2 finishes and infill hide the old solid in the whole-scene view.
            o,_,_ = cast((48.5,y,z),(-1,0,0),1.)
            assert '1F C2' in o.name, (y,z,o.name)
            hit,p,_,_ = core.ray_cast(inv@world(Vector((48.5,y,z))),
                                      inv.to_3x3()@TURN@Vector((-1,0,0)),distance=1.)
            q = local(core.matrix_world@p)
            assert hit and abs(q.x-X(1043)) < .0001, (y,z,q)
            stair.append([y,z,round(q.x,4)])
    # Exterior towards the door, including the overlap at the edge of the old window.
    frame = scene.objects['GEO-V6.7 D167 门套']
    center = local(frame.matrix_world.translation)
    gable = []
    for dy in (-.68,-.59,-.45,0,.45,.68):
        for h in (.32,.96,1.55,2.1):
            o,q,idx = cast((78.35,center.y+dy,center.z+h),(-1,0,0),.82)
            assert o.name == GABLE,(dy,h,o.name)
            mesh = o.evaluated_get(dep).data
            mat = mesh.materials[mesh.polygons[idx].material_index].name
            gable.append([dy,h,round(q.x,4),mat])
    return dict(D22=dict(strip_rays=726, joint_rays=6, max_strip_error_mm=round(worst*1000,5)),
                stair_y_z_hit_x=stair, D167_dy_height_hit_x_material=gable)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    report, ref = {}, None
    for stem in STEMS:
        # Both versions already use V6.8.1's split material slots and metric UVs.
        audit.NEW = OLD
        before,a,old_pair = audit.snapshot(stem, OLD, ref)
        width = overlap()
        assert abs(width-45)<.01, width
        head = bpy.data.objects[HEAD].data
        original = signature(head)
        x = min(head.vertices[i].co.x for i in range(4704,4712))
        corners = {i:tuple(layer.data[i].uv.x for layer in head.uv_layers)
                   for p in head.polygons[3528:3534] for i in p.loop_indices
                   if head.vertices[head.loops[i].vertex_index].co.x == x and abs(p.normal.x)<.9}
        expected = {k:retained(bpy.data.objects[k],True) for k in TARGETS}
        audit.NEW = NEW
        after,b,pair = audit.snapshot(stem, NEW, ref)
        changed = set(TARGETS) | {HEAD}
        assert a.keys() == b.keys() and {k for k in a if a[k]!=b[k]} == changed
        assert {k for k in pair if pair[k]!=old_pair[k]} == changed
        assert not overlap() and a[HEAD][1:]==b[HEAD][1:]
        # Undo just the expected corner deltas on a temporary copy and hash all channels.
        tmp = bpy.data.objects[HEAD].data.copy()
        ids = {tmp.loops[i].vertex_index for i in corners}
        assert len(ids)==4 and len(corners)==8
        for i in ids:
            assert abs(tmp.vertices[i].co.x-JAMB)<.00001
            tmp.vertices[i].co.x = x
        for i,values in corners.items():
            for layer,u in zip(tmp.uv_layers,values):
                assert abs(abs(layer.data[i].uv.x)*1.6-JAMB)<.00001
                assert u*layer.data[i].uv.x>0
                layer.data[i].uv.x = u
        assert signature(tmp)==original
        bpy.data.meshes.remove(tmp)
        for k in TARGETS:
            assert a[k][2:] == b[k][2:] and expected[k] == retained(bpy.data.objects[k],False),k
        assert all(bpy.data.objects[k]['V6.8.2 复核']==note for k,note in NOTES.items())
        assert before['images'] == after['images'] and before['materials'] == after['materials']
        assert before['counts']['faces']-after['counts']['faces'] == 36
        assert before['scope']['non_opposed']==11 and not after['scope']['non_opposed']
        assert not after['scope']['duplicates'] and not after['scope']['duplicate_placements']
        if ref is None:
            ref = pair
            rows = contacts(after['findings'])
            with (OUT/'contacts.csv').open('w',encoding='utf-8-sig',newline='') as f:
                writer = csv.writer(f,lineterminator='\n')
                writer.writerow(['mesh','face_a','face_b','shell_first_a','shell_first_b','slot_a','slot_b'])
                writer.writerows(rows)
        else:
            assert ref == pair
        result = probes()
        result['D22'].update(before_overlap_mm=width, after_overlap_mm=overlap())
        report[stem] = {version:{k:snap[k] for k in ('counts','scope')} for version,snap in
                        [(OLD,before),(NEW,after)]}
        report[stem]['probes'] = result
        print('PASS',stem,result['D22'],Counter(r[-1] for r in result['D167_dy_height_hit_x_material']),flush=True)
    report['removed'] = TARGETS
    report['closed_shell_contacts'] = len(rows)
    report['different_material_slots'] = sum(r[-1]!=r[-2] for r in rows)
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS both pairs, retained corners, UVs, closed contacts, packed images and probes')


if __name__ == '__main__':
    main()
