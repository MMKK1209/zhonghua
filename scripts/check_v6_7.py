"""Reload both V6.7 models. Test finishes, furniture, doors and the earlier features.

Options after --: quick (STREAM only, no legacy suite), draft (build/v67/draft.blend).
"""
import math
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import interior_plan as ip
import check_v6_6 as previous
from check_v6_3_1 import local
from check_v6_2 import tree
from stream_v6_6 import MODELS, X, Y
from stream_v6_7 import GROUP, CORNER, SHOTS, CEILING, WORK, TILE, RAW
from classroom_layouts import CLASSROOMS, HALLS

WHITE = RAW+('GEO-V6.5 北廊 686 | 窗下墙','GEO-V6.6 北廊')
JOINERY = ('玻璃','窗框','铝型材','密封条','压线','不锈钢','栏板')
PATHS = {1:[(13.1,46.25),(63.61,46.25),(63.61,19.08),(13.1,19.08),(13.1,46.25)]}
PATHS[3] = PATHS[4] = PATHS[1]
# The first-floor south corridor lies further out, beyond the two service blocks.
PATHS[1] = [(13.1,46.25),(63.61,46.25),(63.61,14.7),(13.1,14.7),(13.1,46.25)]
signatures,failed = [],[]


def digest(objs):
    """Closed meshes with positive volume, hashed once per shared mesh."""
    meshes,out = {},{}
    for o in objs:
        m = o.data
        if m.name not in meshes:
            bm = bmesh.new()
            bm.from_mesh(m)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
            assert bm.calc_volume(signed=True)>0,o.name
            bm.free()
            m.calc_loop_triangles()
            assert all(t.area>1e-12 for t in m.loop_triangles),o.name
            h = sha256()
            for seq,key,n,kind in ((m.vertices,'co',3,np.float32),(m.loops,'vertex_index',1,np.int32),
                                   (m.polygons,'material_index',1,np.int32),(m.uv_layers[0].data,'uv',2,np.float32)):
                a = np.empty(n*len(seq),kind)
                seq.foreach_get(key,a)
                assert np.isfinite(a).all(),o.name
                h.update(a.tobytes())
            h.update(repr([q.name for q in m.materials]).encode())
            meshes[m.name] = h.hexdigest()
        out[o.name] = (meshes[m.name],tuple(tuple(round(v,6) for v in r) for r in o.matrix_world))
    return out


class Field:
    """Single ray tree in the local frame over everything near one floor."""
    def __init__(self,n,skip=lambda o:False):
        z0,z1 = ip.BASE[n-1]-.3,ip.SOFFIT[n-1]+.6
        turn = ip.TURN.transposed()
        verts,faces,self.owner,self.mat = [],[],[],[]
        for o in bpy.context.view_layer.objects:
            if o.type!='MESH' or not o.visible_get() or skip(o):
                continue
            box = [(o.matrix_world@Vector(c)).z for c in o.bound_box]
            if max(box)<z0 or min(box)>z1:
                continue
            k,m = len(verts),o.matrix_world
            verts.extend(turn@(m@v.co)+Vector((70,-50,0)) for v in o.data.vertices)
            for p in o.data.polygons:
                faces.append([k+i for i in p.vertices])
                self.owner.append(o.name)
                self.mat.append(o.data.materials[p.material_index].name if o.data.materials else '')
        self.tree = BVHTree.FromPolygons(verts,faces)

    def rough(self,p,d):
        """Name of the study surface a ray ends on. Glass and window frames are finished items."""
        q,normal,i,_ = self.tree.ray_cast(Vector(p),Vector(d),90.)
        if q is None:
            return 'open',Vector((0,0,0))
        bare = self.owner[i].startswith(WHITE) and not any(k in self.mat[i] for k in JOINERY)
        return (self.owner[i]+' / '+self.mat[i] if bare else ''),q

    def buried(self,p):
        # No room is this narrow. Such a sample lies inside a wall or column.
        reach = []
        for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0)):
            q,*_ = self.tree.ray_cast(Vector(p),Vector(d),90.)
            reach.append(90. if q is None else (q-Vector(p)).length)
        return min(reach[0]+reach[1],reach[2]+reach[3])<.57

    def ray(self,p,d,dist=90.):
        q,_,i,_ = self.tree.ray_cast(Vector(p),Vector(d),dist)
        return ('',None) if q is None else (self.owner[i],q)


def rooms(n):
    for group in (CLASSROOMS,HALLS):
        for spec in group[n]:
            yield group is HALLS,spec[0],X(spec[1][0]),Y(spec[1][1]),spec


def surfaces(n,field):
    """Walk a grid in every teaching room. No sample may reach the white study model."""
    ffl = ip.BASE[n-1]+ip.LIFT
    bad,total = Counter(),0
    for hall,name,x0,y0,spec in rooms(n):
        # Room extent from four rays above the furniture.
        ext = [field.ray((x0,y0,ffl+2.62),d)[1] for d in ((-1,0,0),(1,0,0),(0,-1,0),(0,1,0))]
        l,r,b,t = ext[0].x,ext[1].x,ext[2].y,ext[3].y
        assert 5<r-l<13 and 5<t-b<16,(n,name,l,r,b,t)
        def look(p,d,tag):
            nonlocal total
            total += 1
            o,q = field.rough(p,d)
            if o:
                bad[n,name,o,tag,tuple(round(v,1) for v in (q.x,q.y,q.z-ffl))] += 1
        up = .5 if hall else 0
        for i in range(1,14):
            x,y = l+(r-l)*i/14,b+(t-b)*i/14
            for side in (-1,1):
                for z in (.55,1.5,3.1):
                    look((x,(b+t)/2,ffl+z+up),(0,side,0),'wall')
                    look(((l+r)/2,y,ffl+z+up),(side,0,0),'wall')
        for i in range(1,12):
            for j in range(1,12):
                p = (l+(r-l)*i/12,b+(t-b)*j/12,ffl+2.2)
                if field.buried(p):
                    continue
                look(p,(0,0,-1),'floor')
                look(p,(0,0,1),'ceiling')
        # Photographed sequence: grey tile below 1.3 m, paint above, white blades overhead.
        kinds = Counter()
        for i in range(1,160):
            o,q = field.ray((l+(r-l)*i/160,(b+t)/2,ffl+CEILING[n]-.05),(0,0,1),.3)
            kinds['blade' if '格栅吊顶' in o else 'gap'] += 1
            o,q = field.ray(((l+r)/2,b+(t-b)*i/160,ffl+CEILING[n]-.05),(0,0,1),.3)
            kinds['blade' if '格栅吊顶' in o else 'gap'] += 1
        assert kinds['blade']>=20,(n,name,kinds)
    assert not bad,bad.most_common(25)
    return total


def furniture(n,objs):
    """Desks, seats, benches and fittings against walls, columns and facade."""
    shell = [o for o in bpy.context.view_layer.objects if o.type=='MESH' and o.name.startswith(
        (f'GEO-V4 {n}F',f'GEO-V6.7 {n}F')) and not any(k in o.name for k in ('地面','图示','板底','格栅','吊顶','楼板'))]
    verts,faces = [],[]
    for o in shell:
        k = len(verts)
        verts.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend([k+i for i in p.vertices] for p in o.data.polygons)
    walls = BVHTree.FromPolygons(verts,faces)
    hits = set()
    things = [o for o in objs if o.name.startswith(f'SM_V67_{n}F_') and any(
        k in o.name for k in ('课椅','课桌','联排椅','实验台','水槽柜','讲台','抽气罩','横移书写板'))]
    for o in things:
        if tree(o).overlap(walls):
            hits.add(o.name)
    assert not hits,(n,len(hits),sorted(hits)[:20])
    # Everything on the floor stands on it.
    ffl = ip.BASE[n-1]+ip.LIFT
    for o in things:
        if any(k in o.name for k in ('课椅','课桌','联排椅','实验台','水槽柜')):
            low = (o.matrix_world.translation.z-ffl)/.12
            assert abs(low-round(low))<.001 and -.001<low<4.01,(o.name,low)
    return len(things)


def doors(scene,objs):
    leaves = [o for o in objs if o.name.endswith('门扇')]
    frames = [o for o in objs if o.name.endswith('门套')]
    ceilings = ('吊顶','格栅','板底','长条灯','小筒灯','空调','风口','黑板灯','钟形灯','平板灯')
    near = {}
    solid = [o for o in scene.objects if o.type=='MESH' and o.visible_get() and not o.name.endswith(('门扇','连杆','滑块'))
             and not any(k in o.name for k in ceilings) and o.name.startswith(('GEO-','SM_'))]
    centre = {}
    for o in solid:
        c = [o.matrix_world@Vector(v) for v in o.bound_box]
        centre[o] = ([min(p[i] for p in c) for i in range(3)],[max(p[i] for p in c) for i in range(3)])
    cache = {}
    def mesh(o):
        if o not in cache:
            cache[o] = tree(o)
        return cache[o]
    for leaf in leaves:
        p = leaf.matrix_world.translation
        r = max(v.co.xy.length for v in leaf.data.vertices)+.1
        near[leaf] = [o for o,(a,b) in centre.items() if a[0]<p.x+r and b[0]>p.x-r and a[1]<p.y+r and b[1]>p.y-r
                      and a[2]<p.z+2.4 and b[2]>p.z+.02]
    errors = set()
    for f in range(10,47,3):
        scene.frame_set(f)
        t = bpy.data.objects['CTRL-V6.2 | 开合演示']['演示']
        swept = {}
        for o in leaves:
            sign = -1 if ' R ' in o.name else 1
            assert abs(o.rotation_euler.z-sign*math.pi/2*t)<.00001,(o.name,f)
            s = tree(o)
            for other in near[o]:
                if '地面' in other.name or '过门条' in other.name:
                    continue
                if s.overlap(mesh(other)):
                    errors.add((o.name,other.name))
            for k,other in swept.items():
                if k.parent==o.parent and s.overlap(other):
                    errors.add((o.name,k.name))
            swept[o] = s
    scene.frame_set(1)
    assert not errors,(len(errors),sorted(errors)[:30])
    return len(frames),len(leaves)


def passages(n,objs):
    """Walk through every new doorway and round each corridor with the leaves hidden."""
    field = Field(n,lambda o:o.name.endswith(('门扇','连杆','滑块')) or '闭门器' in o.name)
    count = 0
    for o in objs:
        if not (o.name.endswith('门套') and o.name.startswith(f'GEO-V6.7 D{n}')):
            continue
        d = ip.TURN.transposed()@(o.matrix_world.to_3x3()@Vector((0,1,0)))
        for x in (-.22,0,.22):
            for z in (.25,1.05,1.7,2.1):
                p = local(o.matrix_world@Vector((x,-.42,z)))
                name,_ = field.ray(p,d,.84)
                # D1xx on the east gable is the outside door of the stair. Its brick opening is not cut.
                assert not name or '东山墙' in name,(o.name,x,z,name)
                count += 1
    ffl = ip.BASE[n-1]+ip.LIFT
    for a,b in zip(PATHS.get(n,[]),PATHS.get(n,[])[1:]):
        a,b = Vector((*a,0)),Vector((*b,0))
        d = (b-a).normalized()
        side = Vector((-d.y,d.x,0))
        for dx in (-.28,0,.28):
            for z in (.12,1.04,1.7,2.12):
                name,q = field.ray(a+side*dx+Vector((0,0,ffl+z)),d,(b-a).length)
                assert not name,(n,tuple(a),tuple(b),z,name,q)
                count += 1
    return count


def evidence(objs):
    for o in objs:
        assert all(o.get(k) for k in ('依据','可信度','未核实')),o.name
    ceil = [o for o in objs if '格栅吊顶' in o.name]
    assert len(ceil)==sum(len(CLASSROOMS[n])+len(HALLS[n]) for n in ip.BASE and (1,2,3,4))
    assert all('格栅吊顶空间如实验室' in o['依据'] for o in ceil)
    tiles = [o for o in objs if o.name.endswith('墙面与墙裙')]
    assert tiles and all(any(m.name=='V6.7 | 灰色横贴墙砖' for m in o.data.materials) for o in tiles)
    for mat,floor in (('V6.7 | 门凹口黄色涂料','4F'),('V6.7 | 门凹口青蓝涂料','2F')):
        users = [o.name for o in objs if any(m.name==mat for m in o.data.materials)]
        assert users and all(floor in u for u in users),(mat,users)
    assert bpy.data.images['V67_灰色墙砖'].packed_file
    for old in ('GEO-V6.5 北侧教室 | 分格吊顶和边角线','GEO-V6.3.1 教室 | 吊顶、边角线与窗头封板','GEO-V6.3.2 教学墙 | 木饰面与窗下柜'):
        assert old not in bpy.data.objects


def run(label,test):
    # The draft pass lists every failure. The release pass stops at the first.
    try:
        print('PASS',label,test(),flush=True)
    except AssertionError as e:
        if 'draft' not in sys.argv:
            raise
        failed.append(label)
        print('FAIL',label,str(e)[:2600],flush=True)


def inspect():
    s = bpy.context.scene
    s.frame_set(1)
    bpy.context.view_layer.update()
    objs = [o for n in (1,2,3,4) for o in bpy.data.collections[GROUP.format(n)].all_objects if o.type=='MESH']
    corner = [o for o in bpy.data.collections[CORNER].objects]
    assert len({o.name for o in s.objects if o.type=='CAMERA' and o.name.startswith('V6.7 | ')})==len(SHOTS)
    for n in (1,2,3,4):
        for part in bpy.data.collections[GROUP.format(n)].children:
            expect = {'整楼'} if part.name.endswith('吊顶与灯具') else {'整楼',f'{n}F | 白模'}
            for o in list(part.all_objects)[:40]:
                assert {l.name for l in s.view_layers if o.name in l.objects}==expect,o.name
    evidence(objs+corner)
    sig = digest(objs+corner)
    print('PASS',len(sig),'objects,',len({o.data.name for o in objs}),'shared meshes closed, tagged and sourced',flush=True)
    for n in (1,2,3,4):
        field = Field(n)
        for label,test in (('finish probes',lambda:surfaces(n,field)),('furniture',lambda:furniture(n,objs)),
                           ('passage rays',lambda:passages(n,objs))):
            run(f'floor {n} {label}',test)
    run('doors, leaves at 13 angles against walls, furniture and frames',lambda:doors(s,objs))
    signatures.append(sig)


def legacy(frames,ray):
    """Earlier features, without the sample-room ceilings that the photographs replaced."""
    s = bpy.context.scene
    inspect()
    # The old probes cast one ray at a time through the whole scene. Loose fittings are
    # covered above, so leave them out of this pass.
    for o in [o for o in s.objects if o.name.startswith('SM_V67_')]:
        bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    def fresh(p,d,length):
        hit,_,_,_,o,_ = s.ray_cast(dep,p,d,distance=length)
        return o.name if hit else ''
    v65 = previous.previous
    v65.motion(s,list(bpy.data.collections[v65.GROUP].all_objects),fresh)
    v65.facade_checks(s,{},dep)
    old = list(bpy.data.collections[previous.GROUP].all_objects)
    previous.circuit(s,fresh)
    previous.motion(s,old)
    previous.elevator(s,fresh)
    previous.check_path(s)
    previous.outer_shell(fresh)


if __name__=='__main__':
    if 'quick' in sys.argv or 'draft' in sys.argv:
        path = WORK/'draft.blend' if 'draft' in sys.argv else MODELS/'STREAM_V6_7.blend'
        bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
        bpy.context.window.view_layer = bpy.context.scene.view_layers['整楼']
        inspect()
        assert not failed,failed
    else:
        base = previous.previous.previous.baseline
        base.compare(version='V6_7',south=list(base.south_doors()),test_heads=legacy)
        a,b = signatures
        assert a==b,[k for k in a if a[k]!=b.get(k)][:10]
        print('PASS: V6.7 both files match, earlier doors, lift, routes and facade intact')
