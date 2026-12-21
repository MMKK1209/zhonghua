"""Read back V6.8.2 and V6.8.3. Check source skins, projected coverage and D03."""
import bisect
import collections
import csv
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6 import TURN, world
from check_v6_3_1 import local
from stream_v6_8_3 import CHANGED, OLD, NEW, STEMS, OUT, ARTICLE
import audit_v6_8_1 as audit
from audit_v6_8_2 import probes


def rectangles():
    """Vertical, rectangular source quads in building axes, before micro-bevels."""
    rows=[]
    doors=[]
    for o in bpy.context.view_layer.objects:
        if o.type!='MESH' or not o.visible_get() or o.name.startswith(('SM_', 'GEO-摄影台')): continue
        m=o.data
        t=local(o.matrix_world.translation)
        R=TURN.transposed()@o.matrix_world.to_3x3()
        if o.name.endswith('门套'):
            doors.append((o.name,list(t),list(R@Vector((0,1,0))),list(o.dimensions)))

        if not o.name.startswith('GEO-'):continue
        pts=[R@v.co+t for v in m.vertices]
        for p in m.polygons:
            if len(p.vertices)!=4:continue
            n=R@p.normal
            ax=0 if abs(n.x)>.99999 else 1 if abs(n.y)>.99999 else None
            if ax==None:continue
            b=[(min(a),max(a)) for a in zip(*(pts[i] for i in p.vertices))]
            l,r=b[1-ax];z,h=b[2]
            if h-z<.005 or r-l<.005:continue
            if not any(z<Z+4.45 and h>Z+2.35 for Z in [4.162,9.162,13.662,18.162]):continue
            if abs(p.area-(h-z)*(r-l))>max(.00005,p.area*.0001):continue
            rows.append([ax,1 if n[ax]>0 else -1,round(sum(b[ax])/2,5),*[round(v,5) for v in [l,r,z,h]],o.name,p.index,m.materials[p.material_index].name])

    assert len(doors)==241 and all(max(map(abs,n))>.9999 for _,p,n,dim in doors)
    return sorted(doors),index(rows)


def index(rows):
    d=collections.defaultdict(list)
    for ax,side,w,l,r,z,h,o,i,m in rows:d[ax,side].append((w,l,r,z,h,o,i,m))
    for a in d.values():a.sort()
    return d


def region(d,ax,side,center,a,start,end,bottom,top):
    group=d[ax,side]
    return [t for t in group[bisect.bisect_left(group,(center-a,)):bisect.bisect_left(group,(center+a,))] if t[2]>start and t[1]<end and t[4]>bottom and t[3]<top]


def window(door):
    k,p,n,dim=door
    ax=int(abs(n[1])>.5)
    x=p[1-ax]; half=dim[0]/2
    return ax,p[ax],x-half-.20,x+half+.20,p[2]+dim[2]+.02,p[2]+dim[2]+1.


def collisions(d,door):
    ax,w,l,r,z,h=window(door)
    for side in (-1,1):
        group=[b for b in region(d,ax,side,w,.14,l,r,z,h) if .096<(b[0]-w)*side<.14]
        for j,b in enumerate(group):
            for c in group[j+1:]:
                if c[0]-b[0]>.0001:break
                a=max(l,b[1],c[1]);end=min(r,b[2],c[2]);top=min(h,b[4],c[4]);bot=max(z,b[3],c[3])
                if end-a>.0001 and top-bot>.0001:
                    yield side,b,c


def gaps(d,door):
    ax,w,l,r,z,h=window(door)
    for side in (-1,1):
        for level in [z+.04,z+.45,h-.04]:
            left=l+.14;right=r-.14
            faces=region(d,ax,side,w,.165,left,right,level,level)
            a=left
            for b in sorted(faces,key=lambda t:t[1]):
                if (b[0]-w)*side<.09: continue
                if b[1]-a>.001: yield side,level,a,b[1]
                a=max(a,b[2])
            if right-a>.001:yield side,level,a,right


def scan():
    doors,field = rectangles()
    report = {}
    for door in doors:
        key = door[0].split()[1]
        assert key not in report
        pairs = []
        for side,b,c in collisions(field,door):
            pairs.append([side,b[5],b[6],c[5],c[6],round((min(b[2],c[2])-max(b[1],c[1]))*1000,2)])
        report[key] = dict(pairs=pairs, coverage_flags=list(gaps(field,door)))
    return report


def doorway():
    """Probe the old intruding strip at full opening, including the hinge side."""
    s = bpy.context.scene
    s.frame_set(46)
    dep = bpy.context.evaluated_depsgraph_get()
    rows = collections.Counter()
    for i in range(19):
        x = 20.30+i*.05
        for z in (.08,.4,.82,1.1,1.6,2.15):
            hit,q,_,_,o,_ = s.ray_cast(dep,world(Vector((x,32.93,4.162+z))),
                                        TURN@Vector((0,1,0)),distance=.5)
            rows[o.name if hit else 'clear'] += 1
    s.frame_set(1)
    return dict(rows)


def summary(snapshot):
    return {k:snapshot[k] for k in ('counts','scope')}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ref = None
    report = {}
    for stem in STEMS:
        audit.NEW = OLD
        pre,a,_ = audit.snapshot(stem,OLD,ref)
        if ref is None:
            old = scan()
        obstruction = doorway()
        audit.NEW = NEW
        post,b,pair = audit.snapshot(stem,NEW,ref)
        assert a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}==CHANGED
        assert all(a[k][2:]==b[k][2:] for k in CHANGED)
        assert pre['images']==post['images'] and pre['materials']==post['materials']
        assert not any(post['scope'][k] for k in ('duplicates','duplicate_placements','non_opposed'))
        assert pre['counts']['faces']-post['counts']['faces']==120
        assert sum(ARTICLE in o.get('V6.8.3 楼层用途','') for o in bpy.context.scene.objects)==53
        if ref is None:
            new = scan()
            assert old.keys()==new.keys()
            with (OUT/'heads.csv').open('w',encoding='utf-8-sig',newline='') as f:
                w = csv.writer(f,lineterminator='\n')
                w.writerow(['door','before_pairs','after_pairs','before_flags','after_flags'])
                for k in old:
                    w.writerow([k,len(old[k]['pairs']),len(new[k]['pairs']),
                                len(old[k]['coverage_flags']),len(new[k]['coverage_flags'])])
            report['before'] = {k:v for k,v in old.items() if v['pairs'] or v['coverage_flags']}
            report['after'] = {k:v for k,v in new.items() if v['pairs'] or v['coverage_flags']}
            print('REVIEW',[(k,v['pairs']) for k,v in new.items() if v['pairs']],flush=True)
            assert not any(v['pairs'] for v in new.values())
            for k in old:
                assert len(new[k]['coverage_flags'])<=len(old[k]['coverage_flags']),k
            ref = pair
        else:
            assert pair==ref
        clear = doorway()
        print('D03',obstruction,clear,flush=True)
        assert clear=={'clear':114}
        report[stem] = {OLD:summary(pre), NEW:summary(post), 'D03_before':obstruction,
                        'D03_after':clear,'prior_probes':probes()}
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS 241 frames, both sides, D03, D22, D167, stair, pair, UVs and textures')


if __name__=='__main__':
    main()
