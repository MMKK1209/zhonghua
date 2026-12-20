"""Reload V6.6, test the lift, door sweeps, openings, route, and the full V6.5 suite."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v6_5 as previous
from check_v6_3_2 import overhead, probe, tree
from stream_v6_6 import (GROUP, FACADE, CAB, LIFT, BAYS, SHOTS, FFL, X, Y, TURN, world,
                         schedule, set_lift, location, MODELS)
from walk_v6_6 import check_path

signatures = []


def motion(scene,objs):
    leaves = [o for o in objs if o.name.endswith('门扇') and '电梯' not in o.name]
    assert len(leaves)==sum(1+row[-1] for row in schedule())
    blocks = [(o.name,tree(o)) for o in scene.objects if o.type=='MESH' and
              (('GEO-V4 2F' in o.name and '图示' not in o.name) or 'GEO-V6.3 北廊' in o.name or 'GEO-V5 2F' in o.name or
               '04 平台内退' in o.name or '东南退台' in o.name or
               (o in objs and (not o.parent or '止口' in o.name)))]
    errors = set()
    for f in range(10,47,3):
        scene.frame_set(f)
        t = bpy.data.objects['CTRL-V6.2 | 开合演示']['演示']
        swept = []
        for o in leaves:
            sign = -1 if ' R ' in o.name else 1
            assert abs(o.rotation_euler.z-sign*math.pi/2*t)<.00001,(o.name,f)
            arm = next(c for c in o.children if '连杆' in c.name)
            length = max(v.co.y for v in arm.data.vertices)
            assert ((arm.matrix_world@Vector((0,length,0)))-arm.constraints[0].target.matrix_world.translation).length<.0001,(o.name,f)
            solid = tree(o)
            for name,other in blocks+swept:
                if solid.overlap(other):
                    errors.add((o.name,name))
            swept.append((o.name,solid))
    scene.frame_set(1)
    assert not errors,sorted(errors)
    print('PASS',len(leaves),'leaves, 13 angles and links')


def elevator(s,ray):
    upper,car = bpy.data.objects[LIFT],bpy.data.objects[CAB]
    lower = bpy.data.objects['GEO-V6.2 E01 电梯门套与轿厢示意']
    assert (lower.matrix_world.translation-upper.matrix_world.translation-Vector((0,0,-5))).length<.0001
    both = [lower,upper]
    assert all(len(o.children)==2 for o in both)
    walls = [tree(o) for o in s.objects if 'GEO-V4 2F |' in o.name and
             any(k in o.name for k in ('主楼板','西侧及西内区隔墙','柱网'))]+[tree(o) for o in both]
    x,y = X(749.5),Y(679)
    # Fully command each landing. In transit neither pair may slide.
    for j in range(41):
        u = j/40
        set_lift(s,u)
        s.frame_set(46)
        assert abs(car.matrix_world.translation.z-4.162-u*5)<.0001
        moving = tree(car)
        for w in walls:
            assert not moving.overlap(w),j
        for floor,o in enumerate(both):
            for leaf in o.children:
                assert all(fc.driver.is_valid and fc.driver.is_simple_expression for fc in leaf.animation_data.drivers)
                assert abs(abs(leaf.location.x)-(((X(758)-X(741))*.5-.061) if u==floor else 0))<.0001
            p = world(Vector((x+.10,y+.42,4.162+5*floor+1.15)))
            name = ray(p,TURN@Vector((0,-1,0)),.83)
            assert (not name if u==floor else '电梯门扇' in name),(u,name)
    for floor in (0,1):
        z = 4.162+5*floor
        for f in (0.,.5,1.):
            both[floor]['开度'] = f
            both[floor].update_tag()
            set_lift(s,floor,f if floor==1 else 0.)
            for leaf in both[floor].children:
                assert abs(abs(leaf.location.x)-f*((X(758)-X(741))*.5-.061))<.0001
        for dx in (-.38,0,.38):
            for d in (.09,.19,.218,.233,.236,.25,.52,1.33):
                o,q = probe((x+dx,y-d,z+.05),(0,0,-1),.07)
                assert abs(q.z-z)<.009,(floor,d,o.name,q)
                if d>.235:
                    assert o==car
        both[floor]['开度'] = 0.
        both[floor].update_tag()
    set_lift(s,0.)
    print('PASS: one car, 41 shaft positions, door interlocks, 48 threshold probes')


def circuit(scene,ray):
    corners = [(13.1,46.25),(63.61,46.25),(63.61,19.08),(13.1,19.08),(13.1,46.25)]
    for f in (1,46):
        scene.frame_set(f)
        for a,b in zip(corners,corners[1:]):
            p = world(Vector((*a,FFL)))
            delta = world(Vector((*b,FFL)))-p
            direction = delta.normalized()
            side = Vector((-direction.y,direction.x,0))
            for dx in (-.28,0,.28):
                for z in (.07,1.04,1.7,2.12):
                    name = ray(p+side*dx+Vector((0,0,z)),direction,delta.length)
                    assert not name,(a,b,dx,z,f,name)
            for i in range(101):
                x,y = [a[k]+(b[k]-a[k])*i/100 for k in (0,1)]
                o,q = probe((x,y,FFL+.09),(0,0,-1),.11)
                assert abs(q.z-FFL)<.004,(x,y,q,o.name)
    for key,w,a,b,angle,pair in schedule():
        frame = bpy.data.objects['GEO-V6.6 '+key+' 门套']
        direction = frame.matrix_world.to_3x3()@Vector((0,1,0))
        for x in (-.24,0,.24):
            for z in (.08,1.04,1.6,2.12):
                name = ray(frame.matrix_world@Vector((x,-.3,z)),direction,.63)
                assert not name,(key,x,z,name)
    scene.frame_set(1)
    print('PASS: outer circuit with doors closed/open and clear passages through 46 doorways')


def outer_shell(ray):
    count = 0
    # Sample the recessed south glazing from the terrace. The slab strip
    # south of the east gable (y < 8.53) belongs outside the building.
    for (x,y),(dx,dy),vec,n,limit in [
        ((0,5),(.05,0),(0,1,0),1556,6.1),((0,60.1),(.05,0),(0,-1,0),1556,1.5),
        ((-.7,6.25),(0,.05),(1,0,0),1063,1.5),((78.6,8.55),(0,.05),(-1,0,0),1017,1.5)]:
        for z in (9.18,9.93,10.72,12.75,13.25):
            for i in range(n):
                p = Vector((x+i*dx,y+i*dy,z))
                assert ray(world(p),TURN@Vector(vec),limit),tuple(p)
                count += 1
    for x in (77.32,77.45,77.56):
        for z in (9.18,10.84,13.22):
            o,q = probe((x,10.3,z),(0,1,0),.5)
            assert '东南退台' in o.name
    print('PASS: exterior section probes',count)


def inspect(ray):
    s = bpy.context.scene
    objs = list(bpy.data.collections[GROUP].all_objects)
    dep = bpy.context.evaluated_depsgraph_get()
    assert len([o for o in s.objects if o.type=='CAMERA' and o.name.startswith('V6.6 | ')])==len(SHOTS)
    assert not any(any(k in o.name for k in ('课桌','课椅','讲台','白板')) for o in objs)
    assert not any(o.name.startswith(('GEO-V6.3 展页','GEO-V6.3 分组教室标识')) for o in s.objects)
    sig = {}
    extra = list(bpy.data.collections[FACADE].objects)+[bpy.data.objects[CAB]]
    for o in objs+extra:
        assert all(o.get(k) for k in ('依据','可信度','未核实')),o.name
        assert {l.name for l in s.view_layers if o.name in l.objects}==({'整楼'} if o in extra else {'整楼','2F | 白模'}),o.name
        sig[o.name] = overhead.digest(o,dep)
    lights = [o for o in objs if '筒灯' in o.name]
    for light in lights:
        p = overhead.local(light.matrix_world.translation)
        o,q = probe((p.x+.08,p.y,p.z-.03),(0,0,1),.05)
        assert '平顶饰面' in o.name and abs(q.z-13.268)<.0001,(p,o.name)
        o,q = probe((p.x,p.y,p.z-.6),(0,0,1),.68)
        assert o==light,(p,o.name)
    for key,w,a,b,angle,pair in schedule():
        x,y,width = location(w,a,b,angle)
        normal = TURN@Vector((0,1,0) if angle%180==0 else (1,0,0))
        for z in (1.07,2.311,2.316,2.365):
            p = world(Vector((x+.12,y,FFL+z) if angle%180==0 else (x,y+.12,FFL+z)))
            assert key in ray(p-normal*.27,normal,.54),(key,z)
    for l,r,f in BAYS:
        for i in range(8):
            x = X((l+r)/2)+(i-3.5)*.5365
            for sg in (-1,1):
                for z in (1.03,2.41,3.32):
                    o,q = probe((x,Y(f)-sg*.32,FFL+z),(0,sg,0),.66)
                    assert ('深框高窗' if z==2.41 else '窗下墙') in o.name,(o.name,l,z)
    for x,y in [(5,46),(16,47),(12.9,34),(18,31.7),(6,19),(54,46),(64,34),(63,19),(70,50.6)]:
        o,q = probe((x,y,FFL+.05),(0,0,-1),.07)
        assert '回廊地坪' in o.name and abs(q.z-FFL)<.0001,(x,y,o.name)
    print('PASS',len(sig),'objects, lights',len(lights),'doors',len(list(schedule())))
    circuit(s,ray)
    motion(s,objs)
    elevator(s,ray)
    check_path(s)
    outer_shell(ray)
    signatures.append(sig)


def test(frames,ray):
    previous.test(frames,ray)
    inspect(ray)


if __name__=='__main__':
    base = previous.previous.baseline
    if 'quick' in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(MODELS/'STREAM_V6_6.blend'),use_scripts=False)
        s = bpy.context.scene
        bpy.context.window.view_layer = s.view_layers['整楼']
        s.frame_set(1)
        dep = bpy.context.evaluated_depsgraph_get()
        def ray(p,d,length):
            hit,_,_,_,o,_ = s.ray_cast(dep,p,d,distance=length)
            return o.name if hit else ''
        inspect(ray)
    else:
        base.compare(version='V6_6',south=list(base.south_doors()),test_heads=test)
        for pair in (base.check_v6_3.signatures,overhead.signatures,base.signatures,
                     previous.previous.new,previous.signatures,signatures):
            assert len(pair)==2 and pair[0]==pair[1],[k for k,v in pair[0].items() if pair[1].get(k)!=v]
        print('PASS: V6.6 both files and all previous regressions')
