"""Blender 5.3 background upgrade of the V6.1 pair. All dimensions in metres."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import ROOT, MODELS, TURN, Z, DRAFT, Parts, material, world
from stream_v6_1 import X, Y

OUT = ROOT/'previews/V6_2'
GROUP = 'V6.2 | 1F 中庭门窗'
DEMO = 'CTRL-V6.2 | 开合演示'
PHOTO = 'https://www.archiposition.com/items/20230106084609'
BASE = Z + .012
HALF = math.pi/2


def schedule():
    # Coordinates are from the V4 drawing. Local +Y = direction of travel.
    for key, row, l, r, angle in [('D01',804,702,718,180),('D02',804,763,779,180),
                                  ('D03',769,662,678,0),('D05',550,803,830,0),
                                  ('E01',679,741,758,180)]:
        yield key, X((l+r)/2), Y(row), angle, X(r)-X(l)
    yield 'D04', X(1043), Y(649), -90, Y(642)-Y(656)
    yield 'D06', X(918), Y(518), 90, Y(511)-Y(525)
    bay = (X(1014)-X(944))/3
    for i in range(3):
        yield 'N0'+str(i+1), X(944)+(i+.5)*bay, 59.34, 0, bay-.084


def palette():
    mats = {}
    def add(key, name, rgb, rough, metal=0):
        m = material(name,rgb,rough,metal)
        m.name = 'V6.2 | '+name
        mats[key] = m
        return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    add('al','深灰铝型材',(.065,.076,.085),.33,.62)
    add('edge','银灰压线',(.31,.34,.35),.31,.78)
    add('rubber','密封条',(.012,.015,.016),.62)
    add('steel','亚光不锈钢',(.64,.67,.68),.24,.87)
    add('lift','厅门拉丝板',(.40,.42,.43),.39,.78)
    add('reveal','棕灰门套',(.085,.057,.042),.38,.21)
    wood = add('panel','深褐门扇',(.18,.107,.071),.44)
    nt = mats['panel'].node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images['V6_Oak']
    tex.location = (-665,160)
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    mix.inputs[2].default_value = (.235,.25,.31,1)
    mix.location = (-347,175)
    nt.links.new(tex.outputs[0],mix.inputs[1])
    nt.links.new(mix.outputs[0],wood.inputs['Base Color'])
    # Thin glazing with reflection and direct transmission through both surfaces.
    glass = add('glass','透明玻璃',(.40,.60,.65),.09,.6)
    nt = mats['glass'].node_tree
    mats['glass'].diffuse_color = (.25,.43,.46,.24)
    out = next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    clear.inputs[0].default_value = (.93,.976,.98,1)
    clear.location = (10,-380)
    fresnel = nt.nodes.new('ShaderNodeFresnel')
    fresnel.location = (0,465)
    blend = nt.nodes.new('ShaderNodeMixShader')
    blend.location = (360,230)
    out.location = (610,230)
    nt.links.new(fresnel.outputs[0],blend.inputs[0])
    nt.links.new(clear.outputs[0],blend.inputs[1])
    nt.links.new(glass.outputs[0],blend.inputs[2])
    nt.links.new(blend.outputs[0],out.inputs['Surface'])
    add('green','疏散标志底板',(.008,.15,.058),.34)
    led = add('led','指示灯',(.63,1,.76),.3)
    led.inputs['Emission Color'].default_value = (.84,.97,1,1)
    led.inputs['Emission Strength'].default_value = 4
    mats['wall'] = bpy.data.materials['V6.1 | 矿物涂料 · 暖白']
    mats['base'] = bpy.data.materials['V6.1 | 炭灰石材踢脚']
    return mats


def sub(parent,name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def place(obj,x,y,angle):
    obj.location = world(Vector((x,y,BASE)))
    obj.rotation_euler.z = math.radians(angle-15)


def control(o):
    o['开度'] = 0.0
    o.id_properties_ui('开度').update(min=0., max=1., precision=2,
        description='0 关闭，1 全开。第 1 帧可独立调整，播放时取演示与手调的较大值')


def demo(scene,col):
    obj = bpy.data.objects.new(DEMO,None)
    col.objects.link(obj)
    obj.empty_display_size = .02
    place(obj,31.55,Y(550),0)
    obj['启用'] = True
    scene.frame_start,scene.frame_end,scene.render.fps = 1,120,30
    for f,t in [(1,0.),(10,0.),(46,1.),(69,1.),(109,0.),(120,0.)]:
        obj['演示'] = t
        obj.keyframe_insert(data_path='["演示"]',frame=f)
    act = obj.animation_data.action
    act.name = 'AN_STREAM_1F_Open_Hold_Close'
    for fc in act.layers[0].strips[0].channelbag(obj.animation_data.action_slot).fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'
            k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
    for f,name in [(1,'关闭 · 手调'),(28,'半开'),(46,'全开'),(69,'回位'),(109,'关闭')]:
        scene.timeline_markers.new(name,frame=f)
    return obj


def drive(obj,path,index,formula,frame,leaf):
    # Simple expressions only: no auto-execution or add-on needed.
    d = obj.driver_add(path,index).driver
    for name,source,prop in [('a',frame,'开度'),('b',leaf,'开度'),
                             ('t',bpy.data.objects[DEMO],'演示'),('e',bpy.data.objects[DEMO],'启用')]:
        v = d.variables.new()
        v.name = name
        v.type = 'SINGLE_PROP'
        v.targets[0].id = source
        v.targets[0].data_path = '["'+prop+'"]'
    d.expression = formula.replace('@','min(1,max(0,a,b,t*e))')


class Kit(Parts):
    """Batch hardware by moving part. Mirror across local X without negative scale."""
    def __init__(self,sign=1):
        super().__init__()
        self.sign = sign
        self.ids = []
        self.smooth = set()
        self.chamfer = []

    def box(self,key,x,x1,y,y1,z,z1):
        x,x1 = sorted((self.sign*x,self.sign*x1))
        assert x<x1 and y<y1 and z<z1,(key,x,x1,y,y1,z,z1)
        ring = [Vector((a,b,z)) for a,b in [(x,y),(x1,y),(x1,y1),(x,y1)]]
        if min(x1-x,y1-y,z1-z)>.003:
            self.chamfer.extend(range(len(self.verts),len(self.verts)+8))
        self.solid(ring,[q+Vector((0,0,z1-z)) for q in ring],Vector((1,0,0)))
        self.ids.extend([key]*6)

    def rod(self,key,a,b,r,n=16):
        def point(x,y,z):
            return Vector((self.sign*x,y,z))
        start = len(self.faces)+2
        self.cylinder(point(*a),point(*b),r,n)
        self.smooth.update(range(start,start+n))
        self.ids.extend([key]*(n+2))

    def make(self,col,label,mats,parent=None,pos=(0,0,0),bevel=.001):
        mesh = bpy.data.meshes.new('GEO-V6.2 '+label)
        mesh.from_pydata(self.verts,[],self.faces)
        mesh.update()
        keys = list(dict.fromkeys(self.ids))
        for key in keys:
            mesh.materials.append(mats[key])
        uv = mesh.uv_layers.new(name='UVMap')
        for face,k in zip(mesh.polygons,self.ids,strict=True):
            face.material_index = keys.index(k)
            face.use_smooth = face.index in self.smooth
            for i in face.loop_indices:
                u,v = self.coords[i]
                uv.data[i].uv = (v,u) if k=='panel' else (u,v)
        o = bpy.data.objects.new(mesh.name,mesh)
        col.objects.link(o)
        o.parent,o.location = parent,pos
        if bevel and self.chamfer:
            # Chamfer structural profiles only. Small cylinders use smooth
            # radial normals, and sub-3 mm details retain their section.
            group = o.vertex_groups.new(name='型材')
            group.add(self.chamfer,1.,'REPLACE')
            mod = o.modifiers.new('型材圆角','BEVEL')
            mod.width,mod.segments,mod.harden_normals = bevel,2,True
            mod.limit_method,mod.vertex_group = 'VGROUP',group.name
        o['依据'] = 'STREAM 一层平面与侯博文中庭实景，见内置说明'
        o['未核实'] = '近景五金、材质、精确尺寸与开度为估算。D04 保留原洞待核。'
        return o


def revise_shell():
    # V2 shell contains *continuous* glass and four full-width horizontal bars.
    # Split only those five solids, leaving both outer wings intact.
    def edit(o,fn):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        todo,remove = set(bm.verts),[]
        while todo:
            stack,vs = [todo.pop()],[]
            while stack:
                v = stack.pop()
                vs.append(v)
                for e in v.link_edges:
                    q = e.other_vert(v)
                    if q in todo:
                        todo.remove(q)
                        stack.append(q)
            p = [TURN.transposed()@(o.matrix_world@v.co)+Vector((70,-50,0)) for v in vs]
            bounds = [(round(min(a),3),round(max(a),3)) for a in zip(*p)]
            if fn(*bounds):
                remove.extend(vs)
        if remove:
            bmesh.ops.delete(bm,geom=remove,context='VERTS')
            bm.to_mesh(o.data)
            o.data.update()
        bm.free()
        return len(remove)//8

    shell = next(o for o in bpy.context.scene.objects if '北面 · 斜向挑窗' in o.name)
    # Recreate clipped bars from the original vertex positions.
    def cut(x,y,z):
        return 59.24<y[0]<59.35 and y[1]<59.44 and Z<=z[0]<9.15 and z[1]<=9.15 and (
            x==(29.6,77.6) or 39<x[0]<48.1)
    # Capture only the five cross-bay boxes, preserving their original materials.
    replacements = []
    for p in shell.data.polygons:
        if len(p.vertices)!=4:
            continue
        vs = [TURN.transposed()@(shell.matrix_world@shell.data.vertices[i].co)+Vector((70,-50,0))
              for i in p.vertices]
        x,y,z = [(round(min(a),4),round(max(a),4)) for a in zip(*vs)]
        if x==(29.6,77.6) and 59.24<y[0]<59.35 and y[1]<59.44 and z[0]==z[1] and p.normal.z>.9 and z[1]<=9.15:
            replacements.append((y,z[0],p.material_index))
    assert len(replacements)==5,replacements
    assert edit(shell,cut)==11
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    inv = shell.matrix_world.inverted()
    for y,top,slot in replacements:
        low = Z if top==9.15 else top-.06
        for l,r in [(29.6,39.12),(48.12,77.6)]:
            verts = bmesh.ops.create_cube(bm,size=1)['verts']
            for v in verts:
                v.co = inv@world(Vector((l if v.co.x<0 else r,y[int(v.co.y>0)],low if v.co.z<0 else top)))
            for f in {f for v in verts for f in v.link_faces}:
                f.material_index = slot
    bm.normal_update()
    bm.to_mesh(shell.data)
    bm.free()
    shell.data.update()
    shell['V6.2'] = '首层中段已断开，换用北入口玻璃门窗'

    # Photograph “多种路径的选择与通高中庭结合” and plan: only one
    # stair door on the south face. The east return carries a separate opening.
    wall = bpy.data.objects['GEO-V4 1F | 北侧隔墙']
    assert edit(wall,lambda x,y,z: x==(38.925,39.115) and y[0]==49.301)==1
    wall['V6.2'] = '北侧东端转角墙已替换，门洞见 D06'
    for o in bpy.data.collections['V6.1 | 1F 中庭饰面'].objects:
        if any(k in o.name for k in ('铺装','填缝','地坪','分带','方柱')):
            continue
        edit(o,lambda x,y,z: x[0]>29.30 and x[1]<39.1 and y[0]>49.14 and y[1]<49.55)


def fixed(col,mats):
    k = Kit()
    b = k.box
    left,right = X(803),X(830)
    # Coordinates relative to drawing origin, heights relative to finished floor.
    for l,r in [(847,861),(899,912)]:
        b('wall',X(l)-.003,X(r)+.003,Y(550)-.094,Y(550)+.094,-.012,2.369)
    f = Y(550)-.095
    for l,r in [(X(787),left),(right,X(918)+.095)]:
        b('wall',l,r,f-.009,f+.004,-.012,4.626)
        b('base',l,r,f-.026,f-.008,0,.099)
    b('wall',left,right,f-.009,f+.004,2.368,4.626)
    b('base',left,right,f-.005,f+.195,-.011,0)
    for l,r,h in [(Y(550),Y(525),-.012),(Y(525),Y(511),2.368),(Y(511),Y(413),-.012)]:
        b('wall',X(918)-.095,X(918)+.095,l,r,h,4.628)
        if h<0:
            b('base',X(918)+.095,X(918)+.112,l,r,0,.099)
    b('base',X(918)-.095,X(918)+.095,Y(525),Y(511),-.012,0)
    # Local recentering keeps bevels stable.
    offset = Vector((34,51,0))
    k.verts = [v-offset for v in k.verts]
    o = k.make(col,'W01 北楼梯间与转角墙',mats)
    place(o,34,51,0)
    s = Kit()
    s.box('al',-.188,.188,-.045,-.008,2.56,2.72)
    s.box('green',-.18,.18,-.048,-.045,2.567,2.713)
    s.box('led',-.049,-.012,-.05,-.048,2.59,2.69)
    s.rod('led',(.019,-.05,2.674),(.019,-.052,2.674),.011)
    for a,c in [((.019,2.66),(.04,2.627)),((.04,2.627),(.075,2.607)),
                ((.04,2.627),(.008,2.602)),((.028,2.653),(-.008,2.644)),
                ((.028,2.653),(.059,2.658)),((-.09,2.64),(-.15,2.64)),
                ((-.15,2.64),(-.127,2.66)),((-.15,2.64),(-.127,2.62))]:
        s.rod('led',(a[0],-.051,a[1]),(c[0],-.051,c[1]),.005,8)
    place(s.make(col,'W01 门顶指示',mats,bevel=0),(left+right)/2,f,0)

def leaf(col,mats,key,frame,width,sign,double,glass):
    label = key+(' L' if sign==1 else ' R')
    pivot = -sign*(width/2-.052)
    length = (width/2-.055) if double else width-.109
    k = Kit(sign)
    b,r = k.box,k.rod
    top = 2.299
    if glass:
        for l,h in [(.004,.067),(length-.064,length)]:
            b('al',l,h,-.056,-.008,.009,top)
        for z,t in [(.009,.124),(top-.075,top)]:
            b('al',.067,length-.064,-.056,-.008,z,t)
        b('glass',.067,length-.064,-.038,-.026,.124,top-.075)
        for y in [-.045,-.026]:
            for x in [.067,length-.073]:
                b('rubber',x,x+.009,y,y+.007,.124,top-.075)
            for z in [.124,top-.084]:
                b('rubber',.076,length-.073,y,y+.007,z,z+.009)
        for side,y in [(-1,-.056),(1,-.008)]:
            x = length-.034
            yy = y+side*.072
            for z in [.81,1.41]:
                r('steel',(x,y,z),(x,yy,z),.012)
                r('edge',(x,y,z),(x,y+side*.009,z),.021)
            r('steel',(x,yy,.712),(x,yy,1.51),.015,24)
            for z in [.712,1.505]:
                r('edge',(x,yy,z),(x,yy,z+.005),.0154)
    else:
        # Flush solid stair leaves as seen from the atrium. Vision lites only
        # on the side rooms, extrapolated from upper gallery photographs.
        if key in ('D05','D06'):
            b('panel',.004,length,-.056,-.008,.009,top)
        else:
            l,h = length-.338,length-.145
            for a,c in [(.004,l),(h,length)]:
                b('panel',a,c,-.056,-.008,.009,top)
            for z,t in [(.009,1.18),(1.971,top)]:
                b('panel',l,h,-.056,-.008,z,t)
            b('glass',l,h,-.037,-.027,1.18,1.971)
            for y in [-.061,-.027]:
                for a,c in [(l-.012,l+.011),(h-.011,h+.012)]:
                    b('reveal',a,c,y,y+.024,1.168,1.983)
                for z in [1.168,1.960]:
                    b('reveal',l+.011,h-.011,y,y+.024,z,z+.023)
            for x in [l+.011,h-.015]:
                b('edge',x,x+.004,-.047,-.037,1.191,1.96)
        # Lever each side, lock cylinder and recessed key slot.
        x = length-.082
        for side,y in [(-1,-.056),(1,-.008)]:
            def pin(mat,x,z,a,c,radius,n=20):
                r(mat,(x,y+side*a,z),(x,y+side*c,z),radius,n)
            for z in [.95,1.04]:
                pin('rubber',x,z,0,.004,.028)
                pin('steel',x,z,.004,.011,.026,28)
            pin('edge',x,.95,.011,.014,.011)
            pin('rubber',x,.952,.014,.015,.003)
            b('rubber',x-.0013,x+.0013,min(y+side*.015,y+side*.014),
              max(y+side*.015,y+side*.014),.943,.952)
            pin('edge',x,1.04,.011,.019,.015)
            pin('steel',x,1.04,.019,.067,.010)
            r('steel',(x+.007,y+side*.061,1.04),(x-.13,y+side*.061,1.04),.011,24)
            pin('steel',x-.12,1.04,.044,.061,.010)
            for z in [1.023,1.057]:
                pin('edge',x,z,.011,.012,.0023,10)
        b('edge',length,length+.001,-.044,-.02,.90,1.095)
        b('rubber',length+.001,length+.002,-.038,-.026,1.012,1.036)
    # Hinge barrel axis coincides with object origin.
    for h in [.235,1.18,2.105]:
        for j in range(5):
            r('edge' if j%2 else 'steel',(0,0,h+j*.021),(0,0,h+j*.021+.0205),.009)
        b('steel',.001,.039,-.009,-.005,h+.021,h+.084)
        for z in [h+.032,h+.073]:
            r('edge',(.026,-.005,z),(.026,-.003,z),.003,12)
    # Surface closer and spindle.
    b('edge',.052,.288,-.008,.042,2.207,2.268)
    b('steel',.06,.28,.042,.045,2.211,2.265)
    r('steel',(.18,.023,2.268),(.18,.023,2.314),.011)
    o = k.make(col,label+' 门扇',mats,frame,(pivot,.09,0),.0011)
    control(o)
    o['转轴'] = '局部 Z，合页中心'
    drive(o,'rotation_euler',2,f'{sign*HALF}*@',frame,o)
    # Rigid arm, length 315 mm. The other endpoint stays inside a fixed track.
    guide = Kit(sign)
    guide.box('al',.185,.546,.102,.139,2.328,2.35)
    guide.box('rubber',.19,.54,.108,.124,2.324,2.328)
    guide.make(col,label+' 闭门器导轨',mats,frame,(pivot,0,0))
    slide = Kit()
    slide.rod('steel',(0,0,-.004),(0,0,.028),.009)
    slide.box('edge',-.019,.019,-.008,.008,.018,.024)
    stop = slide.make(col,label+' 滑块',mats,frame,(0,.116,2.308))
    a = '(pi/2*@)'
    dx = f'.18*cos({a})-.023*sin({a})'
    dy = f'(.026-.18*sin({a})-.023*cos({a}))'
    drive(stop,'location',0,f'{pivot}+{sign}*({dx}+sqrt(.099225-{dy}**2))',frame,o)
    link = Kit()
    link.box('edge',-.009,.009,0,.315,-.005,.005)
    arm = link.make(col,label+' 连杆',mats,o,(sign*.18,.023,2.308))
    con = arm.constraints.new('DAMPED_TRACK')
    con.target,con.track_axis = stop,'TRACK_Y'


def swing(col,mats,key,x,y,angle,w):
    g = key.startswith(('N','S'))  # South glazed pairs are added in V6.2.1.
    double = key=='D05' or g
    h = w/2
    k = Kit()
    b = k.box
    mat = 'al' if g else 'reveal'
    for sign in [-1,1]:
        l,r = sorted((sign*(h-.006),sign*(h-.049)))
        b(mat,l,r,-.099,.087,0,2.316)
        l,r = sorted((sign*(h-.049),sign*(h-.065)))
        b(mat,l,r,-.045,.028,0,2.316)
        b('rubber',l,r,.028,.032,0,2.316)
        if not g:
            l,r = sorted((sign*(h+.044),sign*(h-.048)))
            b(mat,l,r,-.134,-.099,0,2.316)
            b(mat,l,r,.087,.101,0,2.316)
    b(mat,-h+.006,h-.006,-.099,.087,2.316,2.36)
    if not g:
        b(mat,-h-.044,h+.044,-.134,-.099,2.316,2.405)
        b(mat,-h-.044,h+.044,.087,.101,2.316,2.405)
    for sg in ([1,-1] if double else [-1] if key=='D06' else [1]):
        hinge = -sg*(h-.052)
        for z in [.235,1.18,2.105]:
            l,r = sorted((hinge-sg*.04,hinge))
            b('steel',l,r,.089,.093,z,z+.02)
            b('steel',l,r,.089,.093,z+.084,z+.104)
    frame = k.make(col,key+' 门套',mats)
    place(frame,x,y,angle)
    control(frame)
    for sign in ([1,-1] if double else [-1] if key=='D06' else [1]):
        leaf(col,mats,key,frame,w,sign,double,g)


def windows(col,mats):
    # Fixed sidelights, two-tier transom and perimeter seals at the north entrance.
    mid = (X(944)+X(1014))/2
    a,b = 39.12-mid,48.12-mid
    l,r = X(944)-mid,X(1014)-mid
    k = Kit()
    box = k.box
    step = (r-l)/3
    grid = [a+.032,(a+l)/2,l,l+step,l+step*2,r,(b+r)/2,b-.032]
    for j,x in enumerate(grid):
        z = 2.36 if 2<=j<=5 else 0
        box('al',x-.032,x+.032,-.081,.081,z,4.25)
        box('edge',x-.014,x+.014,-.083,-.081,z,4.25)
    for i,(u,v) in enumerate(zip(grid,grid[1:])):
        fixed = i<2 or i>=5
        start,end = u+.032,v-.032
        for z,t in ([(0,.098),(.098,2.36)] if fixed else [])+[(2.36,3.37),(3.37,4.25)]:
            box('al',start,end,-.078,.078,z,z+.065)
            if t-z<.1:
                box('al',start,end,-.065,.065,z+.065,t)
                continue
            box('glass',start,end,-.009,.009,z+.065,t)
            for y in [-.019,.009]:
                for x in [start,end-.011]:
                    box('rubber',x,x+.011,y,y+.01,z+.065,t)
                for h in [z+.065,t-.011]:
                    box('rubber',start+.011,end-.011,y,y+.01,h,h+.011)
    for u,v in [(l-.032,l+.048),(r-.048,r+.032)]+[(l+j*step-.048,l+j*step+.048) for j in (1,2)]:
        box('al',u,v,-.085,.08,0,2.36)
    box('al',a,b,-.083,.074,4.25,4.30)
    box('edge',l,r,-.125,.12,-.012,-.001)
    place(k.make(col,'W02 北入口固定玻璃与上亮',mats),mid,59.34,0)


def elevator(col,mats,key,x,y,angle,w):
    h = w/2
    k = Kit()
    b = k.box
    for l,r in [(-h,-h+.062),(h-.062,h)]:
        b('lift',l,r,-.133,.098,0,2.25)
    b('lift',-h,h,-.133,.098,2.25,2.36)
    b('al',-h,h,-.135,.196,.001,.005)
    for a in [.078,.103,.155]:
        b('edge',-h,h,a,a+.01,.005,.007)
    b('al',-.12,.12,-.139,-.133,2.261,2.349)
    b('led',-.004,.004,-.141,-.139,2.278,2.332)
    b('lift',h+.123,h+.227,-.14,-.102,.921,1.21)
    k.rod('al',(h+.175,-.141,1.02),(h+.175,-.145,1.02),.027,24)
    k.rod('steel',(h+.175,-.145,1.02),(h+.175,-.148,1.02),.021,24)
    # Stationary cab mock-up behind the landing doors, no shaft travel.
    b('base',-.957,.957,.196,1.93,-.012,.001)
    b('lift',-.96,.96,1.93,1.96,0,2.37)
    for sign in [-1,1]:
        l,r = sorted((.96*sign,.99*sign))
        b('lift',l,r,.196,1.93,0,2.37)
        l,r = sorted((.96*sign,(h-.062)*sign))
        b('lift',l,r,.196,.238,0,2.37)
    b('al',-.96,.96,.18,1.93,2.35,2.39)
    b('led',-.88,.88,.27,1.84,2.342,2.35)
    for i in [-.48,0,.48]:
        b('al',i-.003,i+.003,1.927,1.93,0,2.35)
    k.rod('steel',(-.82,1.85,.931),(.82,1.85,.931),.021)
    for j in [-.74,.74]:
        k.rod('steel',(j,1.85,.931),(j,1.93,.931),.014)
    frame = k.make(col,key+' 电梯门套与轿厢示意',mats)
    place(frame,x,y,angle)
    control(frame)
    for side in [-1,1]:
        k = Kit(side)
        k.box('lift',.002,h-.019,.118,.154,.011,2.284)
        k.box('rubber',.001,.004,.122,.152,.011,2.284)
        o = k.make(col,key+(' L' if side<0 else ' R')+' 电梯门扇',mats,frame)
        control(o)
        drive(o,'location',0,f'{side*(h-.061)}*@',frame,o)

def shots(scene):
    studio = bpy.data.collections['V5 | 中庭相机与展示补光']
    cams = {}
    for name,eye,goal,lens in [
        ('Stair',(33.04,44.46,1.56),(31.58,49.32,1.305),37),
        ('Entrance',(41.68,52.34,1.62),(43.52,59.35,1.93),25),
        ('West',(31.35,32.93,1.61),(27.79,30.61,1.37),27),
        ('Handle',(28.29,31.46,1.26),(27.817,30.56,1.09),59),
        ('Lift',(26.13,43.96,1.6),(26.59,39.78,1.28),33),
        ('Closer',(30.975,50.45,2.035),(30.86,49.55,2.255),48)]:
        cam = bpy.data.objects.new('V6.2 | '+name,bpy.data.cameras.new('V62_'+name))
        studio.objects.link(cam)
        cam.location = world(Vector(eye))+Vector((0,0,BASE))
        cam.rotation_euler = (TURN@(Vector(goal)-Vector(eye))).to_track_quat('-Z','Y').to_euler()
        cam.data.lens,cam.data.clip_start = lens,.013
        cams[name] = cam
    for name,x,y,h,size,watts in [('北厅',34,46.4,3.83,5,430),('楼梯间',31.6,51.6,4.1,3,240),
                                  ('西廊',26.3,31.93,3.78,3,215),('西室',28,28.4,3.8,3,145),
                                  ('门厅',43,56,4.16,4,250),('梯厅',26.4,41.9,3.55,3,200)]:
        light = bpy.data.lights.new('V6.2 '+name,'AREA')
        light.shape,light.size,light.energy = 'DISK',size,watts
        o = bpy.data.objects.new('V6.2 展示补光 '+name,light)
        studio.objects.link(o)
        o.location = world(Vector((x,y,BASE+h)))
        o.hide_set(True)
    return cams


def render(scene,cams):
    if 'gpu' in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type=='OPTIX'
        scene.cycles.device = 'GPU'
    scene.render.use_persistent_data = True
    scene.cycles.samples = 4 if DRAFT else 24
    scene.render.resolution_percentage = 48 if DRAFT else 100
    for label,name,f in [('Closed','Stair',1),('Open','Stair',46),('West','West',1),
                         ('Handle','Handle',1),('Entrance','Entrance',29),
                         ('Lift','Lift',24),('Closer','Closer',23)]:
        if 'only' in sys.argv and label not in sys.argv:
            continue
        scene.frame_set(f)
        scene.camera = cams[name]
        scene.render.filepath = str(OUT/(('draft_' if DRAFT else '')+label+'.png'))
        bpy.ops.render.render(write_still=True)


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_1.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    col = sub(bpy.data.collections['V5 | 1F 中庭实景细化'],GROUP)
    mats = palette()
    demo(s,col)
    revise_shell()
    fixed(col,mats)
    windows(col,mats)
    for key,x,y,angle,w in schedule():
        c = sub(col,'V6.2 | '+key)
        fn = elevator if key=='E01' else swing
        fn(c,mats,key,x,y,angle,w)
    cams = shots(s)
    s.name = stem+' V6.2'
    s['版本'] = 'V6.2 | 中庭可开合门窗'
    s.frame_set(1)
    bpy.data.texts.new('关于模型 | V6.2').write(
        '按空格播放 120 帧开合演示。第 1 帧，点选门扇或门套，在物体属性 > 自定义属性调开度 0 至 1。\n'
        '门套带动整组，门扇单独控制，二者和演示取最大值。取消 CTRL-V6.2 的启用可停用演示。\n'
        'D01–03 西廊，D04 东侧待核，D05 北楼梯间，D06 转角，E01 电梯，N01–03 北入口。\n'
        '依据内嵌首层平面、侯博文《多种路径的选择与通高中庭结合》《STREAM学习中心中庭》及大阶梯照片。\n'
        '北侧改为深色双门、白墙和深色墙脚，修正原正面两处多余开口，侧面按平面另开。\n'
        '侧门观察窗参考回廊远景。玻璃分格、五金、材料和电梯内装均未实测。开合不含电梯升降与游戏逻辑。\n'+PHOTO)
    bpy.ops.object.select_all(action='DESELECT')
    active = bpy.data.objects['GEO-V6.2 D05 门套']
    active.select_set(True)
    bpy.context.view_layer.objects.active = active
    if stem=='STREAM':
        s.camera = cams['Stair']
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                sp = a.spaces.active
                sp.camera = s.camera
                sp.region_3d.view_perspective = 'CAMERA'
                sp.overlay.show_overlays = False
                sp.shading.color_type = 'MATERIAL'
            elif a.type=='PROPERTIES':
                a.spaces.active.context = 'OBJECT'
        s.render.resolution_x,s.render.resolution_y = 1600,1000
    s.render.filepath = '//../../previews/V6_2/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_2.blend')),compress=True)
    if stem=='STREAM' and 'saveonly' not in sys.argv:
        render(s,cams)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True,exist_ok=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
