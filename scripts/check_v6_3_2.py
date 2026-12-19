"""Run prior geometry and door checks with the new seating plan and camera path."""
from pathlib import Path
from hashlib import sha256
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v6_3
import check_v6_3_1 as overhead
from check_v6_2 import compare, tree
from stream_v6_2_1 import south_doors
from stream_v6_3_2 import HALL, ROOM, ROWS, BANKS, JAMB, SOFFIT, FFL, X, Y, world
from stream_v6 import TURN
from walk_v6_3_2 import check_path

signatures = []


def probe(p,d,dist):
    s = bpy.context.scene
    hit,q,_,_,o,_ = s.ray_cast(bpy.context.evaluated_depsgraph_get(),world(Vector(p)),
                                TURN@Vector(d),distance=dist)
    assert hit,(p,d)
    return o,overhead.local(q)


def hall_checks(hall):
    lights = [o for o in hall if '筒灯' in o.name]
    vents = [o for o in hall if '条形风口' in o.name]
    assert len(lights)==17 and len(vents)==14 and len(hall)==32
    assert all(o.data==bpy.data.objects['GEO-V6.3.1 顶部 | 筒灯 00'].data for o in lights)
    assert len({o.data for o in vents})==1
    for o in lights+vents:
        p = overhead.local(o.matrix_world.translation)
        assert abs(p.z-SOFFIT)<.0001
        for dx in ((-.49,.49) if o in vents else (0,)):
            for dy in (-.09,.09):
                support,q = probe((p.x+dx,p.y+dy,p.z+.01),(0,0,-1),.02)
                assert '2F | 主楼板' in support.name and abs(q.z-SOFFIT)<.0001,(o.name,q)
        hit,q = probe((p.x,p.y,5.82),(0,0,1),3)
        assert hit==o,(o.name,hit.name)
    box = next(o for o in hall if '箱体' in o.name)
    cabinet = tree(box)
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and '1F' in o.name and any(t in o.name for t in ('大阶梯','木座面','踏面','压边','首级')):
            assert not cabinet.overlap(tree(o)),o.name
    for y in (24.34,24.49,24.74):
        mount,q = probe((47.85,y,4.8),(1,0,0),.3)
        assert mount==box
        grid,q = probe((48.01,y,4.8),(1,0,0),.02)
        assert '木色竖格栅' in grid.name
    for z in (4.6,5.8,6.3):
        o,q = probe((48.5,32.5,z),(-1,0,0),1)
        assert '中庭大阶梯' in o.name and abs(q.x-X(1043))<.0001
    for x in (48.19,48.22,48.225,48.3,48.5,JAMB-.01):
        for z,depth in ((.06,.115),(.115,.117),(1.5,.098),(3.5,.098)):
            o,q = probe((x,47.8,FFL+z),(0,1,0),.4)
            assert '展示橱窗与墙脚' in o.name and abs(q.y-(Y(565)-depth))<.0001,(x,z,q,o.name)
    print('PASS: 31 soffit fixtures, timber bay, stair obstruction and 24 D22 finish probes')


def study_checks(room):
    desks = [o for o in room if '课桌' in o.name]
    chairs = [o for o in room if '课椅' in o.name]
    assert len(desks)==len(chairs)==48
    for objects in (desks,chairs):
        assert len({o.data for o in objects})==1
        for o in objects:
            fwd = o.matrix_world.to_3x3()@Vector((0,1,0))
            assert (fwd-TURN@Vector((1,0,0))).length<1e-5
            assert abs(min((o.matrix_world@Vector(v)).z for v in o.bound_box)-FFL)<.001
    for x in ROWS:
        for center in BANKS:
            for j in (-1.5,-.5,.5,1.5):
                y = center+.61*j
                for dx,h,items in ((0,.73,desks),(-.45,.42,chairs)):
                    o,p = probe((x+dx,y,FFL+h+.05),(0,0,-1),.1)
                    assert o in items and abs(p.z-FFL-h)<.026,(p,o.name)
    # Seat envelopes must be separated, including between banks and adjacent rows.
    boxes = []
    for o in desks+chairs:
        pts = [overhead.local(o.matrix_world@Vector(v)) for v in o.bound_box]
        x0,x1 = min(p.x for p in pts),max(p.x for p in pts)
        y0,y1 = min(p.y for p in pts),max(p.y for p in pts)
        assert x0>40.2 and x1<45 and y0>49 and y1<58.1
        assert all(x1<a or x0>b or y1<c or y0>d for a,b,c,d in boxes),o.name
        boxes.append((x0,x1,y0,y1))
    moving = next(o for o in room if '横移书写板' in o.name)
    others = [(o.name,tree(o)) for o in room if o!=moving and '白板' in o.name]
    assert moving.parent and moving.constraints['白板滑轨'].owner_space=='LOCAL'
    for i in range(13):
        dx = -2.13*i/12
        moving.location.x = dx
        bpy.context.view_layer.update()
        expected = moving.parent.matrix_world @ Vector((dx,0,0))
        assert (moving.matrix_world.translation-expected).length<.00001
        leaf = tree(moving)
        for name,fixed in others:
            assert not leaf.overlap(fixed),name
        if i in (0,12):
            o,_ = probe((47.5,54.7,FFL+1.6),(1,0,0),.65)
            assert ('交互屏' if i==0 else '横移书写板') in o.name,o.name
    moving.location.x = 0
    bpy.context.view_layer.update()
    print('PASS: 48 seats and desks, orientation, spacing, 13 board positions, cover and reveal')


def test(frames,ray):
    overhead.test(frames,ray,grouped=False)
    s = bpy.context.scene
    sig = {}
    dep = bpy.context.evaluated_depsgraph_get()
    hall,room = [list(bpy.data.collections[name].all_objects) for name in (HALL,ROOM)]
    for o in hall+room:
        assert o.get('依据') and o.get('可信度') and o.get('未核实'),o.name
        floor = 1 if o in hall else 2
        for layer in s.view_layers:
            assert (o.name in layer.objects)==(layer.name in ('整楼',f'{floor}F | 白模'))
        assert not o.hide_render
        sig[o.name] = overhead.digest(o,dep)
        for mat in o.data.materials:
            if mat and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type=='TEX_IMAGE':
                        im = node.image
                        assert im and im.packed_file, (mat.name,im)
                        sig['image/'+im.name] = sha256(im.packed_file.data).hexdigest()
    assert sum(k.startswith('image/') for k in sig)>=3
    signatures.append(sig)
    hall_checks(hall)
    study_checks(room)
    check_path(s)


if __name__=='__main__':
    compare(version='V6_3_2',south=list(south_doors()),test_heads=test)
    for pair in (check_v6_3.signatures,overhead.signatures,signatures):
        assert len(pair)==2 and pair[0]==pair[1],[k for k,v in pair[0].items() if pair[1].get(k)!=v]
    print('PASS: V6.3.2 pair, linked furniture, geometry, transforms, UVs, materials and packed images')
