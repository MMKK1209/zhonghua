"""Inspect modeled room fixtures and follow up projected coverage flags in 3D."""
from pathlib import Path
from collections import Counter
import csv
import json
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_8_3 import CLASSROOMS, HALLS, USES, STEMS, read, NEW, OUT
from stream_v6 import TURN,world
from check_v6_3_1 import local


def fixtures(s):
    keys = [o.name for o in s.objects if o.name.startswith('SM_V67_')]
    for floor in USES:
        for name,*spec in CLASSROOMS[floor]+HALLS[floor]:
            stem = f'GEO-V6.7 {floor}F {name} | '
            wall = s.objects[stem+'墙面与墙裙']
            ceiling = s.objects[stem+'白色格栅吊顶']
            assert ceiling.visible_get() and wall.visible_get()
            assert USES[floor] in wall['V6.8.3 楼层用途']
            m = wall.data
            tile = m.materials.find('V6.7 | 灰色横贴墙砖')
            assert tile>=0
            heights = [m.vertices[i].co.z for p in m.polygons if p.material_index==tile for i in p.vertices]
            prefix = f'SM_V67_{floor}F_{name}_'
            lamps,ac = [sum(key.startswith(prefix+label) for key in keys)
                        for label in ('长条灯_', '嵌顶空调_')]
            yield [floor,name,USES[floor],round(max(heights)-min(heights),3),
                   len(ceiling.data.polygons),lamps,ac]


def coverage(s,flags):
    """Probe each suspect span from both sides of the wall in the evaluated scene."""
    dep = bpy.context.evaluated_depsgraph_get()
    frames = {o.name.split()[1]:o for o in s.objects if o.name.endswith('门套')}
    for key,values in flags.items():
        o = frames[key]
        n = TURN.transposed() @ (o.matrix_world.to_3x3()@Vector((0,1,0)))
        axis = int(abs(n[1])>.5)
        for side,h,a,b in values['coverage_flags']:
            for f in (.1,.5,.9):
                p = local(o.matrix_world.translation)
                p[1-axis],p.z = a+f*(b-a),h
                p[axis] += side*.31
                direction = Vector()
                direction[axis] = -side
                hit,point,_,i,obj,_ = s.ray_cast(dep,world(p),TURN@direction,distance=.62)
                if not hit:
                    # D107's test band continues around a perpendicular return. The
                    # original ray starts and ends inside its solid wall. Locate both
                    # skin faces of that same wall, without the applied finishes.
                    assert key=='D107' and axis==1
                    wall = s.objects['GEO-V4 1F | 西侧及西内区隔墙'].evaluated_get(dep)
                    inv = wall.matrix_world.inverted()
                    ends = []
                    for sign in (-1,1):
                        offset = Vector((sign*.25,0,0))
                        found,q,normal,_ = wall.ray_cast(inv@world(p+offset),
                            inv.to_3x3()@TURN@(-offset),distance=.5)
                        assert found and normal.dot(inv.to_3x3()@TURN@offset)>0
                        ends.append(local(wall.matrix_world@q).x)
                    assert ends[0]<a<b<ends[1] and abs(ends[1]-ends[0]-.19)<.0001
                    yield [key,side,round(h,3),f,wall.name,'墙内，横向厚度 190 mm']
                    continue
                mesh = obj.evaluated_get(dep).data
                mat = mesh.materials[mesh.polygons[i].material_index].name
                yield [key,side,round(h,3),f,obj.name,mat]


def save(name,header,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


if __name__=='__main__':
    flags = json.loads((OUT/'audit.json').read_text(encoding='utf8'))['after']
    results = []
    for stem in STEMS:
        scene = read(stem,NEW)
        rooms = list(fixtures(scene))
        checks = list(coverage(scene,flags))
        assert len(rooms)==53 and len(checks)==213
        assert all(row[4] and row[5] and row[6] for row in rooms)
        assert Counter(row[3] for row in rooms)=={1.3:50,1.78:3}
        print(stem,Counter(x[3] for x in rooms),sum(x[-2] for x in rooms),sum(x[-1] for x in rooms),
              Counter(x[4] for x in checks),flush=True)
        results.append((rooms,checks))
    assert results[0]==results[1]
    save('rooms.csv',['floor','room','floor_use','tile_z_span_m','baffle_mesh_faces','linear_lights','cassettes'],rooms)
    save('coverage.csv',['frame','side','height_m','fraction','hit','material'],checks)
