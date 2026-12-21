"""Verify the four-storey column grid, corner railing and finish on both saved models."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_5 import STEMS, NEW, OLD, OUT, GRID, SKIN, FLOOR, CURB, X, Y, BASE, TOP, local
from stream_v6_8_4 import SKY, WELL, ROOF
from audit_v6_8_4 import cameras

UP, DOWN = Vector((0,0,1)), Vector((0,0,-1))
RAIL = 'GEO-V5 3F | 分格立柱 · 夹具与圆扶手'
GLASS = 'GEO-V5 3F | 分片玻璃 · 青灰端面'


def tree(o,dep):
    ev = o.evaluated_get(dep)
    return BVHTree.FromPolygons([local(ev.matrix_world@v.co) for v in ev.data.vertices],
                                [list(p.vertices) for p in ev.data.polygons])


def heads(s,dep):
    slabs = {f:tree(s.objects[f'GEO-V4 {f+1}F | 主楼板与留洞'],dep) for f in (1,2,3)}
    podium, = (tree(o,dep) for o in s.objects if '10 架空平台' in o.name)
    roof = [tree(s.objects[name],dep) for name in (ROOF,SKY,WELL)]
    rows = []
    for f in (1,2,3,4):
        o = s.objects[f'GEO-V4 {f}F | 柱网']
        m = o.data
        assert len(m.polygons)%6==0 and len(m.vertices)*6==len(m.polygons)*8
        for start in range(0,len(m.polygons),6):
            ids = {i for face in m.polygons[start:start+6] for i in face.vertices}
            assert len(ids)==8
            bounds = [(min(t),max(t)) for t in zip(*(local(o.matrix_world@m.vertices[v].co) for v in ids))]
            assert all(.529<b-a<.551 for a,b in bounds[:2])
            x,y = [(a+b)*.5 for a,b in bounds[:2]]
            z = bounds[2][1]
            # Podium slab starts 330 mm below the first floor column heads.
            # Roof posts have a separate finish datum. Record overhead cover only.
            if f==4:
                kind, targets, down, reach = 'roof_zone',roof,.03,8
            elif f==1 and y<5:
                kind, targets, down, reach = 'podium',[podium],.4,.405
            else:
                kind, targets, down, reach = 'slab',[slabs[f]],.03,.035
            hits = 0
            for dx in (-.22,0,.22):
                for dy in (-.22,0,.22):
                    p = Vector((x+dx,y+dy,z-down))
                    if any(t.ray_cast(p,UP,reach)[0] is not None for t in targets):
                        hits += 1
            rows.append((f,round(x,4),round(y,4),round(z,4),kind,hits))
    return sorted(rows)


def corner(s,dep,after):
    solid = tree(s.objects[GRID],dep)
    finish = tree(s.objects[SKIN],dep)
    floor = tree(s.objects[FLOOR],dep)
    rail = tree(s.objects[RAIL],dep)
    glass = tree(s.objects[GLASS],dep)
    curb = tree(s.objects[CURB],dep)
    p = Vector((X,Y,TOP+.1))
    hit = solid.ray_cast(p,DOWN,4.22)[0]
    if after:
        assert hit is None
    else:
        assert abs(hit.z-TOP)<.0001
    # Check every finish height independently: a hollow column jacket can otherwise survive.
    clear = 0
    for z in (13.71,13.768,14.3,15.6,17.7):
        for axis in (0,1):
            for i in range(-4,5):
                a = Vector((X,Y,z))
                a[axis] -= .35
                a[1-axis] += .05*i
                d = Vector((1,0,0)) if axis==0 else Vector((0,1,0))
                hits = [obj.ray_cast(a,d,.7)[0] is not None for obj in (solid,finish)]
                assert hits==[not after]*2,(a,hits)
                clear += int(not any(hits))
    covered = 0
    for i in range(23):
        for j in range(21):
            p = Vector((48.33+i*.02,30.195+j*.02,13.8))
            q = floor.ray_cast(p,DOWN,.18)[0]
            if q is not None:
                assert abs(q.z-13.662)<.0001
                covered += 1
    assert (covered==483) == after
    # Both legs run through the precise former footprint. Check handrail, glass and curb.
    checks = 0
    for axis in (0,1):
        for i in range(1,14):
            a = Vector((48.22233,30.08650,15))
            a[axis] += .05+.04*i
            for obj,h in ((rail,14.81),(glass,14.689),(curb,13.815)):
                q = obj.ray_cast(a,DOWN,1.25)[0]
                assert q is not None and abs(q.z-h)<.002,(a,q,h)
                checks += 1
    return dict(clear=clear, floor_hits=covered, rail_hits=checks)


def main():
    ref = None
    report = {}
    target = (3,round(X,4),round(Y,4),TOP,'slab',0)
    for stem in STEMS:
        audit.NEW = OLD
        pre,a,oldpair = audit.snapshot(stem,OLD,ref)
        s = bpy.context.scene
        dep = bpy.context.evaluated_depsgraph_get()
        old = heads(s,dep)
        before = corner(s,dep,False)
        audit.NEW = NEW
        post,b,pair = audit.snapshot(stem,NEW,ref)
        s = bpy.context.scene
        dep = bpy.context.evaluated_depsgraph_get()
        new = heads(s,dep)
        after = corner(s,dep,True)
        cameras(s)
        assert len(old)==210 and len(new)==209 and sorted(new+[target])==old
        assert not [r for r in new if r[-1]==0 and r[4]!='roof_zone']
        assert a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={GRID,SKIN,FLOOR}
        assert oldpair.keys()==pair.keys() and {k for k in pair if pair[k]!=oldpair[k]}=={GRID,SKIN,FLOOR}
        assert all(a[k][2:]==b[k][2:] for k in (GRID,SKIN,FLOOR))
        assert pre['counts']['faces']-post['counts']['faces']==78
        assert pre['images']==post['images'] and pre['materials']==post['materials']
        assert not any(post['scope'][k] for k in ('duplicates','duplicate_placements','non_opposed'))
        if ref is None:
            ref, rows = pair,new
        else:
            assert pair==ref and rows==new
        result = dict(before=before,after=after,remaining=len(new),
                      heads=dict(Counter(f'{kind}_{hits}' for *_,kind,hits in new)),
                      matched_mesh_objects=len(pair),images=len(post['images']),scope=post['scope'])
        report[stem] = result
        print('CORNER',stem,result,flush=True)
    with (OUT/'columns.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer = csv.writer(file,lineterminator='\n')
        writer.writerow(['floor','x_m','y_m','top_m','check','hits_of_9','state'])
        for r in old:
            writer.writerow([*r,'removed' if r==target else 'retained'])
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS 210 column positions, both versions, corner floor, rail, UVs, images and pair')


if __name__=='__main__':
    main()
