"""Separate main slab, bridge, fascia and column tests. Audit both saved buildings."""
import csv
import json
from pathlib import Path
from itertools import groupby
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from audit_v6_8_5 import heads, corner, cameras, tree, UP
from stream_v6_8_6 import (STEMS, OLD, NEW, OUT, POSTS, Z, CY, EDGE, ENDS, CHANGED,
                          GLASS, METAL, FASCIA, name, local)


def intersecting(o,dep,x):
    """Clip evaluated surface triangles against the inside of the actual post.
    Exclude the outermost 1 mm and the bevels of fittings abutting the paint."""
    ev = o.evaluated_get(dep)
    m = ev.data
    pts = [local(ev.matrix_world@v.co) for v in m.vertices]
    hits = 0
    for tri in m.loop_triangles:
        poly = [pts[i] for i in tri.vertices]
        for ax,center in ((0,x),(1,CY)):
            for side in (-1,1):
                cut = center+.264*side
                clipped = []
                for p,q in zip(poly,poly[1:]+poly[:1]):
                    a,b = side*(p[ax]-cut),side*(q[ax]-cut)
                    if a<=0:
                        clipped.append(p)
                    if a*b<0:
                        clipped.append(p.lerp(q,a/(a-b)))
                poly = clipped
                if not poly:
                    break
            if not poly:
                break
        if len(poly)>=3:
            hits += 1
    return hits


def mounts(s,dep,f):
    post,skin,hardware,glass = [tree(s.objects[k],dep) for k in (
        f'GEO-V4 {f}F | 柱网',f'GEO-V6.7 {f}F 公共走廊 | 墙面与踢脚',name(f,METAL),name(f,GLASS))]
    checks = []
    for axis,sign,plane,center,slope,pane in ENDS[f]:
        # Three heights per glass edge plus the tube. Check facing surfaces
        # at the finish and at the free end of the metal return.
        tests = [(1.135,.012,hardware)]
        if pane is not None:
            tests += [(h,.018,glass) for h in (.26,.64,.99)]
        for height,depth,member in tests:
            p = Vector((0,0,Z[f]+height))
            d = Vector((0,0,0))
            p[axis],p[1-axis] = plane,center
            d[axis],d[1-axis] = sign,sign*slope
            d.normalize()
            def measure(t,origin,direction):
                hit = t.ray_cast(origin,direction,.10)[0]
                return abs(hit[axis]-plane) if hit is not None else 1
            wall = min(measure(t,p+d*.04,-d) for t in (post,skin))
            back = measure(hardware,p-d*.006,d)
            end = measure(member,p+d*(depth+.006),-d)
            err = max(wall,back,abs(end-depth))
            assert err<.0001,(f,axis,sign,plane,height,wall,back,end)
            checks.append(round(err*1000,4))
    return checks


def diagram(maps):
    """Each square is a plan view with north up. Adjacent samples share a fill."""
    colors = ['#9ed4c9','#90b4eb','#edbe70','#f57762']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1192" height="672" viewBox="0 0 1192 672">',
           '<rect width="1192" height="672" fill="#151a1c"/>',
           '<g font-family="Microsoft YaHei, sans-serif" fill="#f1f1eb" font-size="17">',
           '<text x="34" y="46" font-size="25">北廊 · 柱顶投影覆盖</text>',
           '<text x="1158" y="45" text-anchor="end">北 ↑　每格 10 mm　每处 53 × 53 点</text>']
    for i,label in enumerate(['主楼板','斜桥补充','白色封边补充','未覆盖']):
        svg += [f'<rect x="{36+i*180}" y="73" width="17" height="17" fill="{colors[i]}"/>',
                f'<text x="{64+i*180}" y="88">{label}</text>']
    for j,label in enumerate(['一层柱顶 · 中','二层柱顶 · 中','三层柱顶 · 西','三层柱顶 · 中','三层柱顶 · 东']):
        x = 132+j*209
        svg.append(f'<text x="{x+92}" y="142" text-anchor="middle">{label}</text>')
    for k,version in enumerate(['V6.8.5','V6.8.6']):
        y = 162+220*k
        svg.append(f'<text x="32" y="{y+98}">{version}</text>')
        for j,grid in enumerate(maps[k]):
            svg.append(f'<g transform="translate({132+j*209} {y}) scale(3.5)" shape-rendering="crispEdges">')
            for row,values in enumerate(reversed(grid)):
                col=0
                for value,run in groupby(values):
                    length=len(list(run))
                    svg.append(f'<rect x="{col}" y="{row}" width="{length}" height="1" fill="{colors[value]}"/>')
                    col+=length
            svg.append('</g>')
    svg += ['<text x="34" y="609">左下角红区由二层封边补齐。第二列蓝区为三层斜桥端部。主楼板和柱网均未移动。</text>',
            '<text x="34" y="642" fill="#b9c4c8">颜色按主楼板、斜桥、封边的顺序归类。仅反映几何投影，不能据此判定承载能力。</text></g></svg>']
    (OUT/'coverage.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')


def review(s,after):
    dep = bpy.context.evaluated_depsgraph_get()
    grid = heads(s,dep)
    assert len(grid)==209 and all(row[-1] for row in grid)
    assert [(r[0],r[1]) for r in grid if r[-1]<9]==[(f-1,x) for f in Z for x in POSTS[f]]
    assert corner(s,dep,True)==dict(clear=90,floor_hits=483,rail_hits=78)
    cameras(s)
    rows = []
    maps = []
    errors = []
    for f,z in Z.items():
        if after:
            errors.extend(mounts(s,dep,f))
        lower,upper,slab,fascia = [tree(s.objects[key],dep) for key in (
            f'GEO-V4 {f-1}F | 柱网', f'GEO-V4 {f}F | 柱网',
            f'GEO-V4 {f}F | 主楼板与留洞',name(f,FASCIA))]
        bridge = tree(s.objects[name(f,'斜桥 · 箱梁与面层')],dep) if f>2 else None
        for x in POSTS[f]:
            counts = dict(slab=0,bridge_extra=0,fascia_extra=0,uncovered=0)
            gridmap = [[0]*53 for _ in range(53)]
            for i in range(53):
                for j in range(53):
                    p = Vector((x+(i-26)*.01,CY+(j-26)*.01,z-1.10))
                    def hit(t):
                        return t.ray_cast(p,UP,.775)[0] is not None
                    index = 0 if hit(slab) else 1 if bridge and hit(bridge) else 2 if hit(fascia) else 3
                    counts[tuple(counts)[index]] += 1
                    gridmap[j][i] = index
            maps.append(gridmap)
            assert sum(counts.values())==2809
            # Use inset points away from the 9 mm column bevel.
            for a in (-.245,0,.245):
                for b in (-.245,0,.245):
                    p=Vector((x+a,CY+b,z-.18))
                    assert abs(lower.ray_cast(p,-UP,.19)[0].z-(z-.36))<.0001
                    assert abs(upper.ray_cast(p,UP,.19)[0].z-z)<.0001
            collisions = [intersecting(s.objects[name(f,k)],dep,x) for k in (METAL,GLASS)]
            print('EDGE',after,f,x,counts,collisions,flush=True)
            assert all(n>0 for n in collisions) if not after else collisions==[0,0]
            if after:
                assert counts['uncovered']==0
            rows.append(dict(level=f-1,x=x,y=round(CY,5),top=round(z-.36,3),**counts,
                             metal_triangles=collisions[0],glass_triangles=collisions[1]))
    if after:
        assert len(errors)==37
    return rows,errors,maps


def main():
    ref = None
    result = {}
    for stem in STEMS:
        audit.NEW = OLD
        pre,a,p = audit.snapshot(stem,OLD,ref)
        before,_,first = review(bpy.context.scene,False)
        audit.NEW = NEW
        post,b,q = audit.snapshot(stem,NEW,ref)
        after,errs,last = review(bpy.context.scene,True)
        assert a.keys()==b.keys() and p.keys()==q.keys()
        assert {k for k in p if p[k]!=q[k]}==CHANGED
        assert all(a[k]==b[k] for k in a.keys()-CHANGED)
        assert all(a[k][2:]==b[k][2:] for k in CHANGED)
        assert pre['images']==post['images'] and pre['materials']==post['materials']
        assert not any(post['scope'][k] for k in ('duplicates','duplicate_placements','non_opposed'))
        assert all((u['slab'],u['bridge_extra'])==(v['slab'],v['bridge_extra']) for u,v in zip(before,after))
        record = dict(before=before,after=after,contact_checks=len(errs),worst_error_mm=max(errs),
                      objects_compared=len(q),images=len(post['images']),scope=post['scope'])
        if ref is None:
            ref = q
            maps = (first,last)
        else:
            assert ref==q and record==result['STREAM'] and maps==(first,last)
        result[stem] = record
    diagram(maps)
    with (OUT/'edges.csv').open('w',encoding='utf-8-sig',newline='') as file:
        w = csv.DictWriter(file,fieldnames=['version',*before[0]],lineterminator='\n')
        w.writeheader()
        for version,rows in ((OLD,before),(NEW,after)):
            for row in rows:
                w.writerow(dict(version=version,**row))
    (OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS five edges, contact checks, grid, east corner, geometry, materials, UVs, images and pair')


if __name__=='__main__':
    main()
