"""Compare both saved versions, then trace direct paths through the evaluated roof assembly."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_4 import STEMS, OLD, NEW, OUT, SKY, WELL, RIB, ROOF, NOTES, PREFIX, SHOTS
from preview_v6_8_4 import SUN, TRIAL, GLASS, SILL, HEAD, trial, local


def trees(s):
    # All coordinates are in the building grid. This study isolates the roof,
    # well lining, structural ribs, pendants and the optional temporary window.
    dep = bpy.context.evaluated_depsgraph_get()
    groups = defaultdict(list)
    vertices = []
    for key in [SKY, WELL, RIB, ROOF, 'GEO-V5 4F | 天窗 · 吊线、钟形灯罩和扩散片', TRIAL]:
        if key not in s.objects:
            assert key == TRIAL
            continue
        o = s.objects[key].evaluated_get(dep)
        m = o.data
        offset = len(vertices)
        vertices.extend(local(o.matrix_world@v.co) for v in m.vertices)
        for p in m.polygons:
            group = key
            if m.materials[p.material_index].name == GLASS:
                assert key in (SKY, TRIAL)
                group = 'top' if key == SKY else 'west'
            groups[group].append(tuple(i+offset for i in p.vertices))
    return {key:BVHTree.FromPolygons(vertices,faces) for key,faces in groups.items()}


def trace(trees, p, direction):
    # Only a path with glazing and no intervening opaque surface is transmitted.
    hits = []
    for key, tree in trees.items():
        dist = tree.ray_cast(p, direction, 80)[3]
        if dist is not None:
            hits.append((dist,key))
    opaque = [h for h in hits if h[1] not in ('west','top')]
    return min(opaque or hits or [(0,'gap')])[1]


def measure(s):
    result = {}
    rows = []
    for state in ('closed','trial'):
        if state == 'trial':
            trial(s)
            stats = Counter()
            for name in (SKY,TRIAL):
                audit.metrics(s.objects[name].data,stats,{})
            assert not any(stats[k] for k in ('boundary','winding','multiple','zero','UV_outliers','non_opposed'))
        t = trees(s)
        stations = []
        for j in range(31):
            y = 20.6+(j+.5)*19.6/31
            height = t[ROOF].ray_cast(Vector((29.10,y,30)),Vector((0,0,-1)))[0].z
            stations.append(round(height,4))
            for z in (25.30,25.73,25.85,25.97):
                p = Vector((30,y,z))
                d = Vector((-1,0,0))
                # Nearby obstacles only. A distant ridge can block a horizontal view.
                hits = [(dist,k) for k,b in t.items() if (dist:=b.ray_cast(p,d,1.5)[3]) is not None]
                rows.append((state,j+1,round(y,4),stations[-1],z,min(hits)[1]))
        assert max(stations)<SILL
        sight = Counter(r[-1] for r in rows if r[0]==state and r[4]>SILL)
        if state=='closed':
            assert sight=={SKY:93}
        else:
            assert sight['west']>0
        wall = {}
        for name, sun in SUN.items():
            d = Vector(sun).normalized()
            paths = Counter(trace(t, Vector((29.55+.10*i,40.07,22.05+.10*j)),d)
                            for i in range(190) for j in range(40))
            assert sum(paths.values())==7600
            wall[name] = dict(sorted(paths.items()))
        result[state] = dict(roof_z=[min(stations),max(stations)],sight=dict(sight),wall=wall)
    assert result['closed']['wall']['low'].get('west',0)==0
    assert result['trial']['wall']['low']['west']>0
    assert result['trial']['wall']['high'].get('west',0)==0
    assert result['closed']['wall']['high']['top']>0
    return result,rows


def cameras(s):
    assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1
    for name,note in NOTES.items():
        assert s.objects[name]['V6.8.4 采光复查']==note
    info = {}
    for name,(eye,target,lens) in SHOTS.items():
        cam = s.objects[PREFIX+name]
        pos = local(cam.matrix_world.translation)
        axis = local(cam.matrix_world@Vector((0,0,-1)))-pos
        assert (pos-Vector(eye)).length<.0001 and cam.data.lens==lens
        assert axis.normalized().dot((Vector(target)-pos).normalized())>.99999
        info[name] = [list(eye), list(target),lens]
    return info


def main():
    report = {}
    ref = None
    for stem in STEMS:
        audit.NEW = OLD
        before,a,original = audit.snapshot(stem,OLD,ref)
        audit.NEW = NEW
        after,b,pair = audit.snapshot(stem,NEW,ref)
        assert a==b and original==pair and (ref is None or ref==pair)
        assert before['images']==after['images'] and before['materials']==after['materials']
        assert before['scope']==after['scope']
        assert not any(after['scope'][k] for k in ('duplicates','duplicate_placements','non_opposed'))
        s = bpy.context.scene
        cams = cameras(s)
        result,rows = measure(s)
        print('PATHS',stem,result,flush=True)
        if ref is None:
            ref, baseline, samples = pair, result, rows
        else:
            assert result==baseline and samples==rows
        report[stem] = dict(counts=after['counts'],scope=after['scope'],images=len(after['images']),
                            matched=len(pair),cameras=cams,paths=result)
    with (OUT/'west.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['state','panel','y_m','roof_z_at_x29.10_m','ray_z_m','first_hit'])
        w.writerows(samples)
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS paired geometry, UVs, material assignments, textures, cameras and daylight paths')


if __name__ == '__main__':
    main()
