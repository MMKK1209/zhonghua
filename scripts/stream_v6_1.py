"""STREAM V6.1. Build in background from the two checked-in V6 files."""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import MODELS, ROOT, Z, Parts, world, material, DRAFT

K = 9.6/130.4
TOP = 4.64
FLOOR = .012
PITCH = .8
OUT = ROOT/'previews/V6_1'


def X(px):
    return .48 + (px-394.5)*K


def Y(py):
    return 20.70 + (938.5-py)*K


def finish(name, rgb, roughness, metallic=0, image=None):
    m = material(name, rgb, roughness, metallic, image)
    m.name = 'V6.1 | '+name
    return m


def aggregate():
    # Seamless speckle and irregular mineral fragments, at a 1.6 m repeat.
    rng = np.random.default_rng(61)
    n = 1536
    def field(size):
        grid = rng.normal(size=(size,size))
        t = np.arange(n)*size/n
        i = t.astype(int)
        f = t-i
        f = f*f*(3-2*f)
        a = grid[i]*(1-f[:,None])+grid[(i+1)%size]*f[:,None]
        return a[:,i]*(1-f)+a[:,(i+1)%size]*f
    stone = 2.7*field(6)+2*field(27)+3*field(130)+5*field(840)
    for size, threshold, gain in [(153,1.67,42),(310,1.45,50),(730,1.36,45)]:
        flake = field(size)
        stone += np.sign(flake)*np.clip((abs(flake)-threshold)*4,0,1)*gain
    pixels = np.ones((n,n,4),dtype=np.float32)
    pixels[:,:,:3] = np.clip((stone[:,:,None]+[203,198,189])/255,0,1)
    im = bpy.data.images.new('V61_Atrium_Aggregate',width=n,height=n,alpha=False)
    im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.pack()
    return im


def palette():
    tile = aggregate()
    mats = {}
    for key,name,scale,rough in [
        ('field','米灰水磨石',1,.35),('border','烟灰水磨石',.68,.39),
        ('ribbon','深灰石材分带',.36,.37),('dado','浅灰石材墙裙',.82,.49),
        ('base','炭灰石材踢脚',.21,.42)]:
        m = finish(name,tuple(scale*v for v in (.60,.56,.51)),rough,image=tile)
        tree = m.node_tree
        bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        tex = next(n for n in tree.nodes if n.type=='TEX_IMAGE')
        tint = tree.nodes.new('ShaderNodeMixRGB')
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (scale,scale,scale,1)
        tint.location = (-420,270)
        tree.links.new(tex.outputs[0],tint.inputs[1])
        tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
        mats[key] = m
    paint = finish('矿物涂料 · 暖白',(.83,.80,.74),.73)
    nt = paint.node_tree
    bs = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 420
    tex.inputs['Detail'].default_value = 2
    tex.location = (-620,20)
    uv = nt.nodes.new('ShaderNodeTexCoord')
    uv.location = (-850,20)
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0003
    bump.inputs['Strength'].default_value = .19
    bump.location = (-340,10)
    nt.links.new(uv.outputs['UV'],tex.inputs[0])
    nt.links.new(tex.outputs[0],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    mats.update(paint=paint, metal=finish('浅古铜拉丝收边',(.56,.36,.18),.32,.82),
                grout=finish('灰色填缝',(.12,.105,.09),.72),
                seam=finish('内凹阴缝',(.048,.039,.032),.66),
                liner=finish('亚光铝板',(.25,.235,.21),.38,.68))
    return mats


class Assembly:
    def __init__(self, parent):
        self.col = bpy.data.collections.new('V6.1 | 1F 中庭饰面')
        parent.children.link(self.col)
        self.groups = {}
        self.mats = palette()
        self.rng = random.Random(61)

    def solid(self, name, mat, poly, lo, hi, bevel=0, randomize=False):
        if len(poly)<3:
            return
        area = sum(a*d-b*c for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]))/2
        if abs(area)<1e-7:
            return
        if area<0:
            poly = poly[::-1]
        assert hi>lo
        group = self.groups.setdefault((name,mat,bevel), Parts())
        bottom = [Vector((x,y,Z+lo)) for x,y in poly]
        top = [Vector((x,y,Z+hi)) for x,y in poly]
        axis = Vector((1,0,0))
        start = len(group.coords)
        group.solid(bottom,top,axis)
        if randomize:
            du,dv = self.rng.random(),self.rng.random()
            group.coords[start:] = [(u+du,v+dv) for u,v in group.coords[start:]]

    def box(self, name, mat, x, y, x1, y1, lo, hi, bevel=0):
        self.solid(name,mat,[(x,y),(x1,y),(x1,y1),(x,y1)],lo,hi,bevel)

    def emit(self):
        for (label,key,r),parts in self.groups.items():
            o = parts.create(self.col,label,self.mats[key],r)
            o.name = 'GEO-V6.1 1F | '+label
            o.data.name = o.name
            o['依据'] = '既有 V4 柱网和墙线、V5 格栅、V6 阶梯边线'
            o['未核实'] = '铺装模数、材质、墙裙高度和收口节点为设计推测'
            o['楼面 Z'] = Z
            if r == 0:
                o.modifiers.clear()
            else:
                o.modifiers[0].segments = 1
                o.modifiers[0].angle_limit = math.radians(25)


def clipped(poly, distance):
    out = []
    for p,q in zip(poly,poly[1:]+poly[:1]):
        a,b = distance(*p),distance(*q)
        if a>=0:
            out.append(p)
        if a*b<0:
            t = a/(a-b)
            out.append(tuple(u+(v-u)*t for u,v in zip(p,q)))
    return out


# Plan bands at the west classrooms, passage, lift and north-facing wall.
# The first riser and the stair flank meet at (897,819) in the original plan.
def pieces(x0,y0,x1,y1):
    if y1>46.3:
        a,b = max(X(787),x0),max(46.3,y0)
        c,d = min(X(918),x1),min(Y(550)-.095,y1)
        if c>a+.0001 and d>b+.0001:
            yield [(a,b),(c,b),(c,d),(a,d)]
    for left,bottom,top in [
            (X(786)+.095,16.7,Y(804)+.095),
            (20.48,Y(804)+.095,Y(769)-.095),
            (X(730)+.095,Y(769)-.095,Y(719)-.095),
            (X(772)+.095,Y(719)-.095,Y(679)+.095),
            (X(730)+.095,Y(679)+.095,46.3)]:
        a,b = max(left,x0),max(bottom,y0)
        c,d = min(X(1043)-.095,x1),min(top,y1)
        if a>=c-.0001 or b>=d-.0001:
            continue
        poly = [(a,b),(c,b),(c,d),(a,d)]
        if c<X(897)-.15 or d<Y(882) or b>Y(680):
            yield poly
            continue
        # Keep the side below the first riser, then the area west of the sidewall.
        front = lambda x,y: Y(819)-y-(x-X(897))*63/146
        side = lambda x,y: X(897)+(y-Y(819))*60/139-x-.045
        if d<=Y(819):
            yield clipped(poly,front)
        elif b>=Y(819) and d<=Y(680):
            yield clipped(poly,side)
        else:
            if b<Y(819):
                yield clipped(clipped(poly,lambda x,y:Y(819)-y),front)
            middle = clipped(clipped(poly,lambda x,y:y-Y(819)),lambda x,y:Y(680)-y)
            yield clipped(middle,side)
            if d>Y(680):
                yield clipped(poly,lambda x,y:y-Y(680))


def paving(s):
    # Joint backing is independent of the V4 structural floor.
    for p in pieces(20.48,16.7,48.2,49.3):
        s.solid('填缝层','grout',p,.0004,.0104)
    # Cast-in metal and basalt strips form a closed rectangular border.
    def grid(start,n,lo,hi):
        for i in range(n):
            a,b = start+i*PITCH,start+(i+1)*PITCH
            yield a+(.05 if i in (lo,hi) else .00175),b-(.05 if i+1 in (lo,hi) else .00175),lo<=i<hi
    for a,c,inside_x in grid(20.48,35,13,33):
        for b,d,inside_y in grid(16.7,41,7,31):
            inside = inside_x and inside_y
            for p in pieces(a,b,c,d):
                s.solid('中庭主铺装' if inside else '回廊铺装','field' if inside else 'border',
                        p,.0099,FLOOR,0,True)
    for axis,coords,start,end in [('x',[30.88,46.88],16.7,49.3),('y',[22.3,41.5],20.48,48.2)]:
        spans = [(start,end)] if axis=='x' else [(start,30.83),(30.93,46.83),(46.93,end)]
        for v in coords:
            for a,b,mat in [(-.05,-.041,'metal'),(-.041,.041,'ribbon'),(.041,.05,'metal')]:
                for l,r in spans:
                    rect = (v+a,l,v+b,r) if axis=='x' else (l,v+a,r,v+b)
                    for p in pieces(*rect):
                        s.solid('地坪金属嵌条' if mat=='metal' else '深色地坪分带',mat,p,.0101,FLOOR)

def wall(s, a, b, normal, mode='wall'):
    # All distances are measured outwards from the finished V4 wall face.
    length = math.dist(a,b)
    u,v = ((r-l)/length for l,r in zip(a,b))
    def run(label,mat,near,far,low,high,bevel=.001,left=0,right=length):
        def point(t,d):
            return a[0]+u*t+normal[0]*d,a[1]+v*t+normal[1]*d
        s.solid(label,mat,[point(left,near),point(right,near),point(right,far),point(left,far)],
                low,high,bevel)
    if mode=='wood':
        run('格栅底部压脚','base',.007,.112,.005,.105,.0015)
        run('格栅底部金属线','metal',.018,.114,.105,.114)
        run('格栅顶部收边','liner',.003,.112,TOP-.048,TOP-.004)
        for l,r in [(0,.016),(length-.016,length)]:
            run('格栅端板','liner',.001,.110,.114,TOP-.048,.001,l,r)
        return
    run('矿物涂料墙面','paint',-.003,.009,1.055,TOP-.021,.001)
    run('墙顶暗缝','seam',-.001,.005,TOP-.021,TOP-.001,0)
    run('顶面压条','liner',.002,.013,TOP-.032,TOP-.021)
    run('墙脚阴缝','seam',-.001,.011,.005,1.055,0)
    run('炭灰踢脚线','base',.010,.028,.013,.123,.0016)
    run('踢脚压条','metal',.011,.029,.123,.130)
    count = max(1,round(length/1.15))
    for j in range(count):
        run('石材墙裙','dado',.010,.023,.141,1.032,.001,
            j*length/count+.0018,(j+1)*length/count-.0018)
    run('墙裙压顶','metal',.009,.027,1.032,1.042)
    for l,r in [(0,.009),(length-.009,length)]:
        run('墙裙护角','metal',.013,.025,.132,1.032,.0007,l,r)


def perimeter(s):
    west = X(786)+.095
    east = X(1043)-.095
    for x,a,b,d in [(west,804,934,1),(X(730)+.095,719,769,1),
                    (X(772)+.095,679,719,1),(east,662,770,-1),(east,785,890,-1)]:
        wall(s,(x,Y(b)),(x,Y(a)),(d,0),'wood')
    wall(s,(X(730),Y(719)-.095),(X(772)+.095,Y(719)-.095),(0,-1),'wood')
    # Folded channels close the exposed ends of the two timber screens.
    for x,y in [(west,Y(804)),(X(772)+.095,Y(679))]:
        for label,mat,depth,z,t in [('转角踢脚','base',.114,.006,.105),
                                     ('转角压条','metal',.115,.105,.114),
                                     ('格栅转角包板','liner',.110,.114,TOP-.004)]:
            s.box(label,mat,x-.003,y,x+depth,y+.095,z,t,.001)
            s.box(label,mat,x-.008,y+.095,x+depth,y+.126,z,t,.001)
            s.box(label,mat,x-.10,y,x-.003,y+.095,z,t,.001)
    wall(s,(west,16.7),(west,Y(934)),(1,0))
    wall(s,(X(730)+.095,Y(679)+.095),(X(730)+.095,44.88),(1,0))
    wall(s,(X(730),Y(679)+.095),(X(741),Y(679)+.095),(0,1))
    wall(s,(X(758),Y(679)+.095),(X(772)+.095,Y(679)+.095),(0,1))
    wall(s,(east,Y(642)),(east,Y(634)),(-1,0))
    wall(s,(east,Y(662)),(east,Y(656)),(-1,0))
    wall(s,(east,16.7),(east,Y(935)),(-1,0))
    # Only line open jambs. The east stair-side opening is behind the existing
    # stepped mass, so it is left untouched for a later survey.
    def portal(axis,face,left,right,sign):
        def part(name,mat,l,r,start,end,z,t,bev=.001):
            bounds = (l,face+sign*start,r,face+sign*end)
            if axis=='V':
                bounds = (bounds[1],l,bounds[3],r)
            s.box(name,mat,*bounds,z,t,bev)
        part('门洞上墙','paint',left,right,-.003,.009,2.38,TOP-.021)
        part('门头顶缝','seam',left,right,-.003,.005,TOP-.021,TOP-.001,0)
        part('门头压条','liner',left,right,.002,.013,TOP-.032,TOP-.021)
        for l,r in [(left-.038,left+.005),(right-.005,right+.038)]:
            part('洞口竖向护边','liner',l,r,-.002,.034,.011,2.38,.002)
            part('洞口亮边','metal',l+.014,r-.014,.033,.036,.012,2.38,.0006)
        for l,r in [(left-.004,left+.005),(right-.005,right+.004)]:
            part('门洞内侧收口','liner',l,r,-.19,.001,.004,2.38)
        part('过梁包边','liner',left-.038,right+.038,-.19,.034,2.372,2.413)
        part('过门石','ribbon',left+.005,right-.005,-.19,0,.001,.012)
        part('门槛压条','metal',left+.005,right-.005,-.208,-.19,.001,.011)
    for py,runs,sign in [(804,[(702,718),(763,779)],1),(769,[(662,678)],-1)]:
        face = Y(py)+sign*.095
        start = 20.48
        for l,r in runs:
            wall(s,(start,face),(X(l),face),(0,sign))
            portal('H',face,X(l),X(r),sign)
            start = X(r)
        wall(s,(start,face),(X(786 if py==804 else 730)+.095,face),(0,sign))
    portal('H',Y(679)+.095,X(741),X(758),1)
    portal('V',east,Y(656),Y(642),-1)
    start = X(787)
    face = Y(550)-.095
    for l,r in [(803,830),(847,861),(899,912)]:
        wall(s,(start,face),(X(l),face),(0,-1))
        portal('H',face,X(l),X(r),-1)
        start = X(r)
    wall(s,(start,face),(X(918),face),(0,-1))

    # Short flush transition strips at the open edges of this study area.
    for x,y,x1,y1 in [(west,16.66,east,16.7),(X(730)+.095,46.3,X(787),46.34),
                      (X(918),46.3,east,46.34),
                      (X(787)-.04,46.34,X(787),face),(X(918),46.34,X(918)+.04,face),
                      (20.44,Y(804)+.095,20.48,Y(769)-.095),
                      (east,Y(935),east+.04,Y(890)),(east,Y(634),east+.04,46.3),
                      (X(730)+.055,44.98,X(730)+.095,46.3)]:
        s.box('铺装边界压条','liner',x,y,x1,y1,.0004,FLOOR,.002)


def columns(s):
    for x,y in [(29.28,20.7),(38.88,20.7),(29.28,Y(677.5)),(38.88,Y(677.5))]:
        for i in range(4):
            a,b = [(1,0),(0,1),(-1,0),(0,-1)][i]
            for name,mat,r,lo,hi in [
                  ('方柱石材护脚','base',.289,.009,.124),
                  ('方柱金属收边','metal',.290,.124,.132),
                  ('柱脚阴缝','seam',.270,.132,.145),
                  ('方柱涂层','paint',.274,.145,TOP-.02),
                  ('柱顶阴缝','liner',.271,TOP-.02,TOP-.001)]:
                # Mitred ends avoid coplanar faces at column corners.
                poly = [(x+a*d-b*t,y+b*d+a*t) for d,t in
                        [(.264,-.264),(r,-r),(r,r),(.264,.264)]]
                s.solid(name,mat,poly,lo,hi,.001)


def gallery(s):
    # Underside of the 2F fascia, visible from 1F. Stop at both landings.
    for path in [[(789,934),(789,631),(913,631),(913,680),(956,680)],
                 [(789,934),(910,934),(910,923),(1025,923),(1025,934),(1043,934),(1043,890)]]:
        for (x,y),(u,v) in zip(path,path[1:]):
            a,b = X(x),Y(y)
            c,d = X(u),Y(v)
            w,h = (.093,0) if x==u else (0,.093)
            # End caps meet the original fascia rather than crossing adjacent strips.
            l,r = sorted((a,c))
            p,q = sorted((b,d))
            if w:
                p+=.096
                q-=.096
            s.box('回廊下缘阴缝','seam',l-w,p-h,r+w,q+h,4.016,4.032,.001)
            s.box('回廊下缘压边','liner',l-w*.85,p-h*.85,r+w*.85,q+h*.85,4.009,4.016,.001)


def stair_foot(s):
    # Interpolate the outside face of the V5 sidewall, whose width tapers.
    def flank(x,y,u,v):
        return Vector((X(x-.009*(u-x)),Y(y-.009*(v-y))))
    a = flank(897,819,1043,882)
    b = flank(957,680,1043,721)
    direction = (b-a).normalized()
    outward = Vector((-direction.y,direction.x))
    end = Vector((X(1043)-.22,Y(882)+.22*63/146))
    tangent = (end-a).normalized()
    normal = Vector((tangent.y,-tangent.x))
    for label,mat,depth,lo,hi in [('梯侧踢脚','base',.023,.009,.121),
                                  ('梯侧压边','metal',.024,.121,.129)]:
        s.solid(label,mat,[a-outward*.004,b-outward*.004,b+outward*depth,a+outward*depth],lo,hi,.001)
    s.solid('首级踏步压脚','liner',[a+outward*.022,end,end+normal*.022,
            a+outward*.022+normal*.022],.009,.029,.001)


def grain(parent):
    # Use the previous version's packed oak. Local Z follows the vertical fins.
    screen = next(o for o in parent.objects if '格栅' in o.name)
    mesh = screen.data
    uv = mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        shift = ((face.index//6)*.618034)%1
        for loop in face.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            if abs(face.normal.z)>.9:
                u,v = p.x,p.y
            else:
                u,v = p.z,p.y if abs(face.normal.x)>.9 else p.x
            uv.data[loop].uv = (u/1.85+shift,v/1.4+shift)
    for i in range(1,len(mesh.materials)):
        m = mesh.materials[i].copy()
        m.name = 'V6.1 | 格栅木纹 '+str(i)
        mesh.materials[i] = m
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images['V6_Oak']
        tex.location = (-680,150)
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.location = (-390,140)
        mix.inputs[0].default_value = .66
        mix.inputs[1].default_value = m.diffuse_color
        nt.links.new(tex.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    mesh.update()


def cameras(scene):
    result = {}
    for name,eye,target,lens in [
        ('Forum',(33.5,19.9,1.632),(40,30.6,1.88),22),
        ('West',(33.8,34.6,1.632),(27.55,29.4,1.32),24),
        ('Plinth',(30.37,31.91,.97),(29.03,30.72,.60),30),
        ('Joint',(31.64,24.7,1.28),(30.68,22.4,.06),34),
        ('Paving',(35.6,27.8,1.632),(38.8,29.0,.2),30)]:
        cam = bpy.data.objects.new('V6.1 | '+name,bpy.data.cameras.new('V61_'+name))
        bpy.data.collections['V5 | 中庭相机与展示补光'].objects.link(cam)
        cam.location = world(Vector((eye[0],eye[1],eye[2]+Z)))
        goal = world(Vector((target[0],target[1],target[2]+Z)))
        cam.rotation_euler = (goal-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens,cam.data.clip_start = lens,.02
        result[name] = cam
    return result


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6.blend')),use_scripts=False)
    scene = bpy.context.scene
    bpy.context.window.view_layer = scene.view_layers['整楼']
    parent = bpy.data.collections['V5 | 1F 中庭实景细化']
    assembly = Assembly(parent)
    paving(assembly)
    perimeter(assembly)
    columns(assembly)
    stair_foot(assembly)
    grain(parent)
    gallery(assembly)
    assembly.emit()
    edge_col = bpy.data.collections.new('V6.1 | 2F 回廊下缘')
    bpy.data.collections['V5 | 2F 中庭实景细化'].children.link(edge_col)
    for obj in list(assembly.col.objects):
        if '回廊下缘' in obj.name:
            edge_col.objects.link(obj)
            assembly.col.objects.unlink(obj)
            obj.name = obj.name.replace('1F','2F')
            obj.data.name = obj.name
            obj['楼面 Z'] = 9.15
    cams = cameras(scene)
    scene.name = stem+' V6.1'
    scene['版本'] = 'V6.1 | 首层中庭铺装与墙脚节点'
    bpy.data.texts.new('关于模型 | V6.1').write(
        '饰面和回廊收边分别在一层及二层 V6.1 集合。首层格栅沿用原几何并新增木纹 UV。\n'
        '首层结构面 Z=4.15 m，完成面 Z=4.162 m。800 mm 为设计铺装模数。\n'
        '原墙线、门洞、木格栅和大阶梯保留。墙裙、踢脚、石材、包边均为设计推测。\n'
        '尚未核实东侧梯后原开口。未改动楼梯、补光或碰撞。')
    if stem=='STREAM':
        scene.camera = cams['Forum']
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.camera = scene.camera
        scene.render.resolution_x,scene.render.resolution_y = 1680,1050
    scene.render.filepath = '//../../previews/V6_1/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_1.blend')),compress=True)
    if stem=='STREAM' and 'saveonly' not in sys.argv:
        scene.cycles.samples = 4 if DRAFT else 18
        scene.render.resolution_percentage = 48 if DRAFT else 100
        for name,cam in cams.items():
            if 'only' in sys.argv and name not in sys.argv:
                continue
            scene.camera = cam
            scene.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
