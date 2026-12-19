"""Check V6.2.1 in Blender, including oblique rays across all door heads."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_v6_2 import compare
from stream_v6_2 import schedule, TURN, world
from stream_v6_2_1 import south_doors, LANDING


def heads(frames,ray):
    widths = {key:w for key,_,_,_,w,*_ in [*schedule(),*south_doors()]}
    offsets = {key:dz for key,*_,dz in south_doors()}
    count = 0
    for key,frame in frames.items():
        dz = offsets.get(key,0.)
        leaves = [o for o in frame.children if o.name.endswith('门扇')]
        if key!='E01':
            for o in leaves:
                top = max(v.co.z for v in o.data.vertices if v.co.y<-.007)
                assert abs((2.316+dz)-top-.003)<.00001,(key,top)
                if key.startswith('D'):
                    assert not any('深褐门扇' in m.name for m in o.data.materials)
                else:
                    assert any('透明玻璃' in m.name for m in o.data.materials)
        # Project through the old slot, working clearance and head/wall joint.
        for i in range(-7,8):
            x = i*(widths[key]/2-.078)/7
            for h in [2.300,2.307,2.3135,2.3145,2.3155,2.319,2.359,2.361,2.373]:
                for slope in [-.42,0,.42]:
                    z = h+dz
                    org = frame.matrix_world@Vector((x,-.26,z-.294*slope))
                    vec = frame.matrix_world.to_3x3()@Vector((0,1,slope)).normalized()
                    hit = ray(org,vec,.64)
                    assert hit,(key,x,z,slope)
                    count += 1
    l,r,y = LANDING
    o = frames['S31']
    assert (o.location-world(Vector(((l+r)/2,y,13.65)))).length<.00002
    assert ((o.matrix_world.to_3x3()@Vector((0,1,0)))-TURN@Vector((0,-1,0))).length<.00002
    for x in [46.5,47.15,47.8]:
        for p in [8.16,8.61,9.27]:
            assert '三层外梯平台' in ray(world(Vector((x,p,13.9))),Vector((0,0,-1)),.3)
    assert bpy.data.objects['GEO-V6.2 S31 门套'].name in bpy.context.scene.view_layers['3F | 白模'].objects
    print('PASS:',count,'door head rays, landing floor and south-facing hinge direction')


if __name__=='__main__':
    compare(version='V6_2_1',south=list(south_doors()),test_heads=heads)
