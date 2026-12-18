"""Blender background checks for the V6.1 pair, including V6 stair regression."""
import hashlib
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_v6 import verify
from stream_v6 import Z, TURN, world
from stream_v6_1 import X, Y


def check(stem):
    result = verify(stem,'V6_1')
    scene = bpy.context.scene
    dep = bpy.context.evaluated_depsgraph_get()
    assert not bpy.data.libraries
    im = bpy.data.images['V61_Atrium_Aggregate']
    assert tuple(im.size)==(1536,1536) and im.packed_file
    result[im.name] = hashlib.sha256(im.packed_file.data).hexdigest()
    new = [o for o in scene.objects if o.name.startswith('GEO-V6.1 ')]
    screen = next(o for o in scene.objects if 'V5 1F' in o.name and '格栅' in o.name)
    assert len(new)>30
    assert len([o for o in scene.objects if o.type=='CAMERA' and o.name.startswith('V6.1')])==5
    count = 0
    for ob in new+[screen]:
        assert ob.name in scene.view_layers['整楼'].objects
        for floor in range(1,5):
            active = ob.name in scene.view_layers[str(floor)+'F | 白模'].objects
            assert active==(str(floor)+'F' in ob.name),ob.name
        digest = hashlib.sha256()
        for m in (ob.data,ob.evaluated_get(dep).data):
            bm = bmesh.new()
            bm.from_mesh(m)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),ob.name
            assert bm.calc_volume(signed=True)>0,ob.name
            bm.free()
            m.calc_loop_triangles()
            assert all(t.area>1e-12 for t in m.loop_triangles),ob.name
            for v in m.vertices:
                digest.update(repr(tuple(ob.matrix_world @ v.co)).encode())
            for p in m.polygons:
                digest.update(repr((tuple(p.vertices),m.materials[p.material_index].name)).encode())
            for uv in m.uv_layers.active.data:
                assert all(math.isfinite(n) for n in uv.uv)
                digest.update(repr(tuple(uv.uv)).encode())
        result[ob.name] = digest.hexdigest()
        if ob!=screen:
            count += len(m.loop_triangles)

    def ray(x,y,h,direction,dist):
        hit,p,_,_,obj,_ = scene.ray_cast(dep,world(Vector((x,y,Z+h))),
                                         TURN@Vector(direction),distance=dist)
        return (obj.name,p.z-Z) if hit else ('',None)

    def floor_at(x,y,kind):
        name,h = ray(x,y,.05,(0,0,-1),.10)
        assert kind in name and abs(h-.012)<.0001,(x,y,name,h)

    for x,y,kind in [(35.1,26.1,'主铺装'),(30.88,24.5,'分带'),(30.926,24.5,'嵌条'),
                     (35,22.3,'分带'),(35,22.346,'嵌条'),(30,23,'回廊铺装'),
                     (33.15,47.3,'回廊铺装'),(27.6,32,'回廊铺装')]:
        floor_at(x,y,kind)
    name,h = ray(33.15,47.1,.05,(0,0,-1),.1)
    assert '填缝层' in name and abs(h-.0104)<.0001
    for i in range(1,20):
        w = i/20
        floor_at(X(897+146*w),Y(819+63*w)-.04,'主铺装' if i<17 else '铺装')
    # Test 8 lined apertures from both ankle and eye height through the wall.
    for axis,fixed,holes in [('H',804,[(702,718),(763,779)]),('H',769,[(662,678)]),
                             ('H',679,[(741,758)]),('V',1043,[(642,656)]),
                             ('H',550,[(803,830),(847,861),(899,912)])]:
        for a,b in holes:
            c = (a+b)/2
            x,y = (X(c),Y(fixed)) if axis=='H' else (X(fixed),Y(c))
            floor_at(x,y,'过门石')
            for height in [.08,1.62,2.32]:
                dx,dy = (0,1) if axis=='H' else (1,0)
                name,_ = ray(x-dx*.22,y-dy*.22,height,(dx,dy,0),.44)
                assert not name,(x,y,height,name)
    for h,expected in [(.065,'踢脚'),(.126,'踢脚压条'),(.54,'墙裙'),(1.55,'涂料')]:
        name,_ = ray(26.89,Y(804)+.34,h,(0,-1,0),.4)
        assert expected in name,(h,name)
    print(stem,len(new),'new meshes,',count,'evaluated triangles. PASS: paving, plinth, 8 apertures.')
    return result


assert check('STREAM')==check('Zhonghua_Yuhua')
print('PASS: matching world geometry, UVs, material assignments and packed textures')
