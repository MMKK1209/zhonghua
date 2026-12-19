"""Correct the V6.2 doors in the saved Blender pair. Keep the V4 landing axis."""
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN, MODELS, ROOT, world, DRAFT, material
from stream_v6_1 import X, Y
from stream_v6_2 import GROUP, Kit, sub, swing, schedule, PHOTO

OUT = ROOT/'previews/V6_2_1'
LANDING = (X(1018),X(1039),Y(1089))
SOUTH = [(1,4.15,4.20,40.94,3,'01 首层三组'),(2,9.15,9.53,39.57,2,'02 平台门')]
LIFT = .014  # increase in leaf height, 17 mm gap becomes 3 mm
EXTRA = .245  # south doors meet the existing 2.64 m transom above a 35 mm sill


def south_doors():
    for floor,z,y,x,n,_ in SOUTH:
        for i in range(n):
            yield f'S{floor}{i+1}',x+.9+1.8*i,y,180,1.70,z+.035,EXTRA
    l,r,y = LANDING
    yield 'S31',(l+r)/2,y,180,r-l,13.65,0.


def finishes():
    mats = {key:bpy.data.materials['V6.2 | '+label] for key,label in [
        ('al','深灰铝型材'),('edge','银灰压线'),('rubber','密封条'),
        ('steel','亚光不锈钢'),('glass','透明玻璃'),('reveal','棕灰门套')]}
    def paint(k,name,rgb,rough,metal):
        m = material(name,rgb,rough,metal)
        m.name = 'V6.2.1 | '+name
        mats[k] = m
        return m
    # The photos resolve tone and sheen, not the material underneath the finish.
    paint('solid','深褐哑光平板',(.087,.060,.048),.47,.02)
    paint('side','灰褐哑光平板',(.121,.098,.083),.44,.025)
    paint('lining','浅灰分缝面板',(.59,.60,.62),.36,.09)
    paint('joint','阴缝',(.052,.056,.063),.66,0)
    mats['paving'] = bpy.data.materials['V6.1 | 烟灰水磨石']
    m = mats['glass']
    m.diffuse_color = (.135,.197,.219,.25)
    trans = next(n for n in m.node_tree.nodes if n.type=='BSDF_TRANSPARENT')
    trans.inputs[0].default_value = (.977,.989,.994,1)
    # The transparent shader does not bend the incident ray. Compensate the
    # Fresnel node's backface inversion to avoid a false total-reflection ring.
    nt = m.node_tree
    fr = next(n for n in nt.nodes if n.type=='FRESNEL')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    geo.location = (-550,540)
    ior = nt.nodes.new('ShaderNodeMath')
    ior.location = (-270,540)
    ior.operation = 'MULTIPLY_ADD'
    ior.inputs[1].default_value = 1/1.5-1.5
    ior.inputs[2].default_value = 1.5
    nt.links.new(geo.outputs['Backfacing'],ior.inputs[0])
    nt.links.new(ior.outputs[0],fr.inputs['IOR'])
    bs = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Metallic'].default_value = .92
    bs.inputs['Base Color'].default_value = (.79,.84,.86,1)
    bs.inputs['Roughness'].default_value = .064
    m['依据'] = '入口日景与夜景可透视。淡冷色反射为近似，未认定玻璃构造。'
    return mats


def strip_old(stem,x,y,z,n,mats):
    # V3 baked the leaves, lights, side panels and transom into one mesh.
    # Retain the curb, fixed lights, mullions, wall returns and ceiling fixtures.
    ob = next(o for o in bpy.context.scene.objects if stem in o.name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    remain = set(bm.verts)
    kill = []
    while remain:
        stack,part = [remain.pop()],[]
        while stack:
            v = stack.pop()
            part.append(v)
            for edge in v.link_edges:
                q = edge.other_vert(v)
                if q in remain:
                    stack.append(q)
                    remain.remove(q)
        pts = [TURN.transposed()@(ob.matrix_world@v.co)+Vector((70,-50,0)) for v in part]
        if (min(p.x for p in pts)>x+.002 and max(p.x for p in pts)<x+n*1.8-.002
            and max(p.z for p in pts)<z+2.65 and min(p.y for p in pts)>y-.2):
            kill.append(part)
    assert len(kill)==n*18,(stem,len(kill))
    bmesh.ops.delete(bm,geom=[v for part in kill for v in part],context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    for i,m in enumerate(ob.data.materials):
        if m.name in ('南立面 | 中空玻璃','学习中心 | 玻璃'):
            ob.data.materials[i] = mats['glass']
        elif m.name=='学习中心 | 窗框':
            ob.data.materials[i] = mats['al']
    ob.name = 'GEO-南立面 V6.2.1 | '+stem[:2]+' 门厅固定窗与侧墙'
    ob.data.name = ob.name
    ob['依据'] = '保留 V3 侧窗与上亮，原门扇换为独立开合构件'


def trim(col,key,frame,w,dz,mats):
    # Only move the upper rail and its mechanism. Keep hinge axes, handles,
    # bottom rails, leaf thickness and the length of the slide link invariant.
    h = w/2
    glass = key[0] in 'NS'
    if key=='E01':
        # Cab doors already overlap the landing header by 34 mm.
        frame['门顶'] = '厅门背搭 34 mm'
        return
    for o in list(col.objects):
        if o==frame:
            if dz:
                for v in o.data.vertices:
                    if v.co.z>2.30:
                        v.co.z += dz
        elif o.name.endswith('门扇'):
            for v in o.data.vertices:
                z = v.co.z
                if abs(z-2.299)<1e-5 or abs(z-2.314)<1e-5:
                    v.co.z += LIFT+dz
                elif dz and z>2.199:
                    v.co.z += dz
            if not glass:
                slot = o.data.materials.find('V6.2 | 深褐门扇')
                assert slot>=0
                o.data.materials[slot] = mats['solid' if key in ('D05','D06') else 'side']
                o['材质说明'] = '按中庭远景取灰褐色平整饰面，未认定木材、钢材或门芯'
            o['顶缝 mm'] = 3.
        elif '闭门器导轨' in o.name or '滑块' in o.name or '连杆' in o.name:
            o.location.z += LIFT+dz
        o.data.update()
    # A continuous stop on the non-swing side covers the working clearance.
    # Sweep side is clear for the arm, which now runs above the raised leaf.
    k = Kit()
    b = k.box
    mat = 'al' if glass else 'reveal'
    b(mat,-h+.065,h-.065,-.045,.028,2.297+dz,2.316+dz)
    b('rubber',-h+.065,h-.065,.028,.0335,2.297+dz,2.316+dz)
    for sign in [-1,1]:
        l,r = sorted((sign*(h-.065),sign*(h-.049)))
        b('rubber',l,r,.032,.0335,0,2.316+dz)
    if key=='S31':
        # Glazed jamb section abuts a 190 mm wall, not a curtain wall post.
        for sign in [-1,1]:
            l,r = sorted((sign*(h-.006),sign*h))
            b('rubber',l,r,-.089,.087,0,2.36)
            l,r = sorted((sign*(h-.036),sign*(h+.034)))
            b(mat,l,r,-.11,-.099,0,2.316)
            b(mat,l,r,.087,.115,0,2.316)
        b(mat,-h-.034,h+.034,.087,.099,2.316,2.403)
        b(mat,-h-.034,h+.034,.099,.115,2.37,2.403)
        b(mat,-h-.034,h+.034,-.11,-.099,2.316,2.403)
        b('rubber',-h,h,-.094,.087,2.36,2.38)
        b('edge',-h,h,-.113,.126,0,.004)
    if key.startswith('S') and dz:
        # Fill the narrow vertical joints out to the V3 mullion centrelines.
        for sign in [-1,1]:
            l,r = sorted((sign*(h-.006),sign*(h+.05)))
            b(mat,l,r,-.092,.08,0,2.36+dz)
    # Seat the rail against the back of the head. It is offset on glass doors.
    for leaf in [o for o in col.objects if o.name.endswith('门扇')]:
        sign = 1 if leaf.location.x<0 else -1
        l,r = sorted(leaf.location.x+sign*t for t in (.19,.54))
        b('edge',l,r,.087 if glass else .101,.102,2.343+dz,2.36+dz)
    stop = k.make(col,key+' 门头止口与密封条',mats,frame,bevel=.00045)
    stop['依据'] = '按关门后不透空及连杆扫掠空间设计，止口搭接 16 mm'
    frame['门顶'] = '活动余量 3 mm，止口搭接 16 mm'
    if key.startswith('S'):
        for o in col.objects:
            o['依据'] = f'STREAM {key[1]} 层平面与南立面。'+('三层外梯右侧原洞' if key=='S31' else '沿用南立面 V3 门位')
            o['未核实'] = '深色细框与玻璃参考同楼入口。具体材质、五金、分格与顶缝为估算。'
            o['楼面 Z'] = (4.15,9.15,13.65)[int(key[1])-1]


def landing(parent,mats):
    # Reference: photograph from the stair looking back across the plaza.
    # Clip the finish to the north side of the diagonal stair opening.
    k = Kit()
    b = k.box
    l,r,y = LANDING
    f = y-.095
    left,right = 39.116,48.126
    b('joint',left,l,f-.007,f,0,4.14)
    b('joint',r,right,f-.007,f,0,4.14)
    b('joint',l,r,f-.007,f,2.38,4.14)
    edges = [left+(l-left)*i/6 for i in range(7)]+[r,right]
    heights = [0,1.2,2.38,3.27,4.14]
    for a,c in zip(edges,edges[1:]):
        for z,t in zip(heights,heights[1:]):
            if a==l and z<2.38:
                continue
            b('lining',a+.003,c-.003,f-.017,f-.007,z+.003,t-.003)
        if a!=l:
            b('al',a,c,f-.023,f-.017,0,.072)
    for xx in [left,right]:
        start,end = sorted([xx,xx+(.016 if xx==left else -.016)])
        for i in range(4):
            for z,t in zip(heights,heights[1:]):
                a,c = 4.49+(f-4.49)*i/4,4.49+(f-4.49)*(i+1)/4
                b('lining',start,end,a+.003,c-.003,z+.003,t-.003)
    b('joint',left,right,8.10,f,0,.002)
    for j in range(3):
        for i in range(15):
            a,c = left+(right-left)*i/15,left+(right-left)*(i+1)/15
            p,q = 8.10+(f-8.10)*j/3,8.10+(f-8.10)*(j+1)/3
            b('paving',a+.0018,c-.0018,p+.0018,q-.0018,.002,.005)
    org = Vector((44,8,0))
    k.verts = [v-org for v in k.verts]
    o = k.make(parent,'S30 三层外梯平台收口',mats,bevel=.0006)
    o.location = world(Vector((44,8,13.65)))
    o.rotation_euler.z = TURN.to_euler().z
    o['依据'] = '侯博文《STREAM中心楼梯处望向体育馆》可见浅色分缝墙面。延伸至门侧为推测。'
    o['未核实'] = '墙板、铺装材质及分格尺寸未实测，地面仅处理门前'
    o['楼面 Z'] = 13.65


def shots(scene):
    studio = bpy.data.collections['V5 | 中庭相机与展示补光']
    cams = {}
    for name,eye,target,lens in [
        ('Landing',(46.53,5.95,15.28),(46.68,9.58,14.94),25),
        ('Ascent',(44.27,3.11,13.61),(46.8,9.41,14.69),28),
        ('Header',(31.14,48.40,6.29),(31.54,49.27,6.447),51),
        ('South',(42.78,.94,5.59),(43.56,4.20,5.59),17),
        ('Platform',(42.6,5.8,10.68),(41.58,9.55,10.52),21)]:
        cam = bpy.data.objects.new('V6.2.1 | '+name,bpy.data.cameras.new('V621_'+name))
        studio.objects.link(cam)
        cam.location = world(Vector(eye))
        cam.rotation_euler = (world(Vector(target))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens,cam.data.clip_start = lens,.015
        cams[name] = cam
    for name in ['Stair','West']:
        cams[name] = bpy.data.objects['V6.2 | '+name]
    for i,(x,y,z,energy) in enumerate([(46,7.9,16.98,225),(46,12.7,17.4,340),
                                       (42,12,12.8,310),(43,7.6,8,270)]):
        data = bpy.data.lights.new('V621 反射','AREA')
        data.size,data.energy = 3.6,energy
        ob = bpy.data.objects.new(f'V6.2.1 展示补光 {i}',data)
        studio.objects.link(ob)
        ob.location = world(Vector((x,y,z)))
        ob.hide_set(True)
    return cams


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_2.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    mats = finishes()
    for key,x,y,angle,w in schedule():
        col = bpy.data.collections['V6.2 | '+key]
        frame = next(o for o in col.objects if '门套' in o.name)
        trim(col,key,frame,w,0,mats)
    for floor,z,y,x,n,stem_part in SOUTH:
        strip_old(stem_part,x,y,z,n,mats)
    groups = {i:sub(bpy.data.collections[f'V5 | {i}F 中庭实景细化'],
                    f'V6.2.1 | {i}F 南入口') for i in (1,2,3)}
    for key,x,y,angle,w,z,dz in south_doors():
        col = sub(groups[int(key[1])],'V6.2.1 | '+key)
        swing(col,mats,key,x,y,angle,w)
        frame = next(o for o in col.objects if '门套' in o.name)
        frame.location.z = z
        trim(col,key,frame,w,dz,mats)
    landing(groups[3],mats)
    cams = shots(s)
    s.name = stem+' V6.2.1'
    s['版本'] = 'V6.2.1 | 南侧外梯平台门、门头与饰面复核'
    bpy.data.texts.new('关于模型 | V6.2.1').write(
        '三层外梯平台 S31 在原开口内，按三层平面向南外开。楼层标高 13.65 米，洞宽约 1.546 米。\n'
        '一层 S11–13、二层 S21–22 沿用南入口位置，替换原静态扇。全部沿用 V6.2 开度和时间线。\n'
        '平开门上缝调整为 3 mm，止口搭接 16 mm。电梯门原有 34 mm 搭接。以上均为模型尺寸。\n'
        '三层门扇没有正面近景，参照一、二层深框玻璃门。中庭深褐门材质无法确定，取消明显木纹。\n'
        '依据内嵌二三层平面、南立面和侯博文的楼梯回望、夜景、中庭实景。\n'+PHOTO)
    if stem=='STREAM':
        s.camera = cams['Landing']
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.camera = s.camera
        bpy.ops.object.select_all(action='DESELECT')
        target = bpy.data.objects['GEO-V6.2 S31 门套']
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
    s.render.filepath = '//../../previews/V6_2_1/'+stem+'_custom.png'
    s.frame_set(1)
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_2_1.blend')),compress=True)
    if stem!='STREAM' or 'saveonly' in sys.argv:
        return
    if 'gpu' in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type=='OPTIX'
        s.cycles.device = 'GPU'
    s.render.use_persistent_data = True
    s.cycles.samples = 4 if DRAFT else 24
    s.render.resolution_percentage = 46 if DRAFT else 100
    for name,f in [('Landing',1),('Landing',36),('Ascent',1),('Header',1),('Stair',1),
                   ('West',1),('South',1),('Platform',26)]:
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cams[name]
        s.frame_set(f)
        s.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+str(f)+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
