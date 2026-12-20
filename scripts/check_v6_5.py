"""Read back and compare the two V6.5 deliverables. Run in Blender background mode."""
import sys
from pathlib import Path
import math

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v6_4 as previous
from check_v6_3_2 import overhead, probe, tree
from stream_v6_5 import FACADE, OPENINGS, GROUP, DOORS, X, Y, FFL, TURN, world, BAYS, SHOTS, LEFT, RIGHT, FRONT, BACK

signatures = []


def motion(scene,objs,ray):
    leaves = [o for o in objs if o.name.endswith('门扇')]
    fixed = [o for o in objs if o.name.endswith('门套') or '门头止口' in o.name]
    fixed.extend(o for o in scene.objects if 'GEO-V4 2F' in o.name and o.type=='MESH'
                 and '图示' not in o.name)
    fixed.extend(o for o in objs if '北侧教室' in o.name or '窗下墙' in o.name)
    fixed.extend(o for o in scene.objects if 'GEO-V6.3 北廊' in o.name)
    blocks = [(o.name,tree(o)) for o in fixed]
    assert len(leaves)==2
    for key,a,b in DOORS:
        x,y = X((a+b)/2),Y(549)
        normal = TURN@Vector((0,1,0))
        for z in (1.06,2.311,2.316,2.365):
            p = world(Vector((x+.12,y,FFL+z)))
            assert key in ray(p-normal*.26,normal,.52),(key,z)
    errors = set()
    for f in range(10,47,3):
        scene.frame_set(f)
        swept = []
        for o in leaves:
            t = bpy.data.objects['CTRL-V6.2 | 开合演示']['演示']
            sign = -1 if ' R ' in o.name else 1
            assert abs(o.rotation_euler.z-sign*math.pi/2*t)<.00001,(o.name,f)
            arm = next(c for c in o.children if '连杆' in c.name)
            assert ((arm.matrix_world@Vector((0,.315,0)))-arm.constraints[0].target.matrix_world.translation).length<.0001
            solid = tree(o)
            for name,other in blocks+swept:
                if solid.overlap(other):
                    errors.add((o.name,name))
            swept.append((o.name,solid))
    scene.frame_set(1)
    assert not errors,sorted(errors)
    print('PASS: door groups',len(DOORS),'leaves',len(leaves),'13 angles, links and heads')


def inspect(ray):
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    objs = list(bpy.data.collections[GROUP].all_objects)
    assert len([o for o in scene.objects if o.name.startswith('V6.5 | ') and o.type=='CAMERA'])==len(SHOTS)+1
    assert not any(any(k in o.name for k in ('桌','椅','讲台','白板','交互屏')) for o in objs)
    motion(scene,objs,ray)
    sig = {}
    for o in objs:
        assert all(o.get(k) for k in ('依据','可信度','未核实')),o.name
        for layer in scene.view_layers:
            assert (o.name in layer.objects)==(layer.name in ('整楼','2F | 白模')),o.name
        sig[o.name] = overhead.digest(o,deps)
    for a,b,y in BAYS:
        c = X((a+b)/2)
        for i in range(8):
            for z in (1.2,2.37,3.23):
                x = c+(i-3.5)*.5365
                for sg in (-1,1):
                    o,q = probe((x,Y(y)-sg*.35,FFL+z),(0,sg,0),.7)
                    assert ('深框高窗' if z==2.37 else '窗下墙') in o.name,(a,z,o.name)
                    if z==2.37:
                        assert abs(q.y-Y(y)+sg*.007)<.0001
    # The empty room has a clear centre. Check the level and overhead clearance
    # on a grid, including the short return between the two doors.
    for i in range(17):
        for j in range(18):
            x,y = 20.4+i*.5,49.88+j*.51
            o,q = probe((x,y,FFL+2.6),(0,0,-1),2.62)
            assert '地面与灰缝' in o.name and -.0031<q.z-FFL<.0001,(x,y,o.name,q)
            o,q = probe((x,y,FFL+2.6),(0,0,1),1)
            assert any(k in o.name for k in ('吊顶','风口','线灯')) and 3.03<q.z-FFL<3.52,(x,y,o.name,q)
    for x in (22.1,24.32,27.2):
        for y in (49.12,49.38):
            o,q = probe((x,y,FFL+.1),(0,0,-1),.12)
            expected = FFL-.003 if x==27.2 else FFL  # exact grout line at 34 modules
            assert '地面与灰缝' in o.name and abs(q.z-expected)<.0001,(x,y,q)
    for x in (21.48,22.93,24.14,25.65,27.14,28.33):
        for z,part in ((.8,'北窗'),(1.82,'北窗'),(3.46,'北窗')):
            o,q = probe((x,58.77,FFL+z),(0,1,0),.6)
            assert part in o.name,(x,z,o.name)
            if z==1.82:
                assert abs(q.y-59.252)<.0001
    for i in (2,5,8):
        x = LEFT+.012+(RIGHT-LEFT-.024)*i/10
        for j in (1.5,4.15,6.85,9.5):
            y = FRONT+.012+(BACK-FRONT-.012)*j/11
            o,q = probe((x,y,FFL+2.95),(0,0,1),.15)
            assert '悬吊线灯' in o.name and abs(q.z-FFL-3.038)<.0001
    for x,d in [(LEFT+.3,-1),(RIGHT-.3,1)]:
        for z in (.056,.105,1.22,3.31):
            o,q = probe((x,54.5,FFL+z),(d,0,0),.4)
            assert '踢脚' in o.name,(x,z,o.name)
    facade_checks(scene,sig,deps)
    signatures.append(sig)
    print('PASS:',len(sig),'objects, 306 clear points, recess, window, jamb, base and ceiling probes')


def facade_checks(scene,sig,deps):
    meshes = list(bpy.data.collections[FACADE].objects)
    assert len(meshes)==4
    wall = next(o for o in meshes if '窗下墙' in o.name)
    for o in meshes:
        assert o.get('依据') and o.get('可信度') and o.get('未核实')
        assert {l.name for l in scene.view_layers if o.name in l.objects}=={'整楼'}
        sig[o.name] = overhead.digest(o,deps)
    # The return and piers form one closed comb. The existing continuous
    # fascia supplies the lintel, so the isolated wall has no through-holes.
    mesh = wall.data
    assert len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons)==2
    for i in range(296):
        x = -.15+i*.1
        if x>.02:
            fascia,q = probe((x,62.9,8.45),(0,-1,0),.64)
            assert '北面 · 斜向挑窗' in fascia.name and abs(q.y-62.53)<.0001
        for z in (4.16,4.59,5.006,5.051,5.077,6.1,7.31,8.33,8.411):
            o,q = probe((x,62.9,z),(0,-1,0),.64)
            assert o in meshes and 62.31<q.y<62.57,(x,z,o.name,q)
            opening = any(a<x<b for a,b in OPENINGS)
            assert (o==wall)==(z<4.989 or not opening),(x,z,o.name)
    for i in range(31):
        y = 59.54+.098*i
        for z in (4.18,5.02,6.3,8.38,8.85):
            o,q = probe((-.51,y,z),(1,0,0),.55)
            assert o==wall and abs(q.x+.21)<.0001,(y,z,q)
    # Shoot out from each classroom too. A single backing slab would fail this.
    for a,b in OPENINGS:
        for i in range(6):
            x = a+(b-a)*(i+.5)/6
            for z in (6.2,7.85):
                for y,d,face in ((61.8,1,62.375),(62.9,-1,62.401)):
                    o,q = probe((x,y,z),(0,d,0),.9)
                    assert '教室窗' in o.name and abs(q.y-face)<.0001,(x,z,q,o.name)
    print('PASS: 2664 north and 155 west probes, all 36 panes clear on both sides')


def test(frames,ray):
    previous.test(frames,ray)
    inspect(ray)


if __name__=='__main__':
    base = previous.baseline
    base.compare(version='V6_5',south=list(base.south_doors()),test_heads=test)
    for pair in (base.check_v6_3.signatures,overhead.signatures,base.signatures,previous.new,signatures):
        assert len(pair)==2 and pair[0]==pair[1],[k for k,v in pair[0].items() if pair[1].get(k)!=v]
    print('PASS: V6.5 both models and previous regressions')
