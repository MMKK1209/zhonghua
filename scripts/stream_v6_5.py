"""Build the empty 2F classroom and repair the 1F northwest facade from V6.4."""
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_3 import LEVEL, FFL, Kit, sub, swing, trim, X, Y, TURN, world
from stream_v6_3_2 import ROOT, MODELS, DRAFT, tag, place, camera, render_setup
from stream_v6_4 import daylight, unwrap

OUT = ROOT/'previews/V6_5'
GROUP = 'V6.5 | 2F 北侧教室内装'
PLAN = '二层平面 stream_68.jpg，按 V4 轴网与现有洞口复核'
PHOTO = '灵感LAB 29、33，侯博文摄。楼梯上方及北廊西侧可见深框高窗'
STUDY = '二层平面 658–787 像素开间，沿用相邻教室内装做法'
BAYS = [(686,761,556)]
SILL, HEAD = 1.85, 2.96
TOP = 13.29-FFL


def palette():
    mats = {k:bpy.data.materials[n] for k,n in {
        'al':'V6.2 | 深灰铝型材','edge':'V6.2 | 银灰压线','rubber':'V6.2 | 密封条',
        'steel':'V6.2 | 亚光不锈钢','glass':'V6.2 | 透明玻璃','reveal':'V6.2 | 棕灰门套',
        'side':'V6.2.1 | 灰褐哑光平板','solid':'V6.2.1 | 深褐哑光平板',
        'paint':'MAT_V64_白色平整饰面','field':'MAT_V64_中庭细粒地坪',
        'base':'V6.1 | 炭灰石材踢脚','joint':'V6.1 | 灰色填缝','led':'V6.3 | 线灯扩散面',
        'tile':'V6.1 | 米灰水磨石','gap':'V6.1 | 内凹阴缝',
        'white':'V6.3.1 | 白色喷涂铝'}.items()}
    mats['panel'] = bpy.data.materials.get('V6.2 | 深褐门扇') or bpy.data.materials.new('V6.2 | 深褐门扇')
    return mats


def emit(k,col,label,m,source,confidence,unknown,bevel=.001):
    o = k.make(col,label,m,bevel=bevel)
    o.name = o.data.name = 'GEO-V6.5 '+label
    place(o,0,0,FFL)
    tag(o,source,confidence,unknown)
    return o


LEFT, RIGHT = X(658)+.095, X(787)-.095
FRONT, BACK = Y(549)+.095, 59.15
PANEL = 3.491
DOORS = [('D27',667,682),('D28',766,780)]


def doors(col,m):
    for key,a,b in DOORS:
        group = sub(col,'V6.5 | '+key)
        x,y,w = X((a+b)/2),Y(549),X(b)-X(a)
        swing(group,m,key,x,y,180,w)
        frame = next(o for o in group.objects if '门套' in o.name)
        frame.location.z = FFL
        trim(group,key,frame,w,0,m)
        pivot = -w/2+.052
        for v in frame.data.vertices:
            if v.co.y>.086 and v.co.z<2.317 and pivot-.009<v.co.x<pivot+.0001:
                v.co.x = pivot-.0095
        frame.data.update()
        frame['读图'] = f'H549 [{a}, {b}]'
        k = Kit()
        k.box('rubber',-w/2,w/2,-.091,.08,2.36,2.368)
        for side in (-1,1):
            l,r = sorted([side*w/2,side*(w/2-.006)])
            k.box('rubber',l,r,-.09,.08,0,2.36)
        k.box('edge',-w/2,w/2,-.14,.14,0,.002)
        k.box('base',-w/2,w/2,-.14,.14,-.012,0)
        k.make(group,key+' 缝隙填充与过门条',m,frame,bevel=.0004)
        for o in group.objects:
            o.name = o.data.name = o.name.replace('V6.2 ','V6.5 ')
            tag(o,PLAN+'。灵感LAB 29、33 供门型对照','位置按图，门型类推','开启方向、观察窗、五金、洞高与色值')
    bpy.context.view_layer.update()


def remove_old():
    # Remove only the traced solid matching this classroom bay.
    o = bpy.data.objects['GEO-V4 2F | 北侧隔墙']
    bm = bmesh.new()
    bm.from_mesh(o.data)
    def local(v):
        return TURN.transposed()@(o.matrix_world@v.co)+Vector((70,-50,0))
    for a,b,y in BAYS:
        corners = [v for v in bm.verts if min(abs(local(v).x-X(t)) for t in (a,b))<.0001
                   and abs(abs(local(v).y-Y(y))-.095)<.0001]
        assert len(corners)==8,(a,len(corners))
        bmesh.ops.delete(bm,geom=corners,context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o['V6.5'] = '西段教室南墙改为带高窗实墙，见 V6.5 集合'


def clerestories(col,m):
    remove_old()
    for a,b,fixed in BAYS:
        l,r,y = X(a),X(b),Y(fixed)
        c = (l+r)/2
        u,v = c-2.18,c+2.18
        k = Kit()
        for x0,x1,z0,z1 in [(l,r,-.012,SILL),(l,r,HEAD,TOP),(l,u,SILL,HEAD),(v,r,SILL,HEAD)]:
            k.box('paint',x0,x1,y-.095,y+.095,z0,z1)
        for sg in (-1,1):
            j,h = sorted([y+sg*.095,y+sg*.115])
            k.box('base',l+.095,r-.095,j,h,0,.105)
        emit(k,col,f'北廊 {a} | 窗下墙与过梁',m,PLAN, '墙线按图，窗洞按远景推定','洞宽、标高与墙厚')
        k = Kit()
        k.box('edge',u-.012,v+.012,y-.119,y+.119,SILL,SILL+.018)
        for z in [SILL+.018,HEAD-.062]:
            k.box('al',u,v,y-.065,y+.065,z,z+.062)
        # Two groups of four lights. A heavier central joint separates the groups.
        ticks = [u+.034+i*(v-u-.068)/8 for i in range(9)]
        last = None
        for i,x in enumerate(ticks):
            half = .058 if i==4 else .034
            k.box('al',x-half,x+half,y-.061,y+.061,SILL+.08,HEAD-.062)
            if last is not None:
                end = x-half
                k.box('glass',last,end,y-.007,y+.007,SILL+.08,HEAD-.062)
                for side in (-1,1):
                    d,h = sorted([y+side*.007,y+side*.032])
                    for t in [last,end-.014]:
                        k.box('rubber',t,t+.014,d,h,SILL+.08,HEAD-.062)
                    for z in [SILL+.08,HEAD-.076]:
                        k.box('rubber',last+.014,end-.014,d,h,z,z+.014)
            last = x+half
        emit(k,col,f'北廊 {a} | 深框高窗',m,PHOTO,'样式可辨，本开间位置推定','分格、开启方式、窗台高与玻璃规格')


def study(col,m):
    # Empty classroom. Retain the original building envelope
    # except for the one glass panel spanning this room.
    shell = next(o for o in bpy.context.scene.objects if '北面 · 斜向挑窗' in o.name)
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    def coord(v):
        return TURN.transposed()@(shell.matrix_world@v.co)+Vector((70,-50,0))
    corners = [v for v in bm.verts if min(abs(coord(v).x-x) for x in (.1,X(918)))<.0001
               and abs(abs(coord(v).y-59.26)-.065)<.0001 and min(abs(coord(v).z-z) for z in (LEVEL,13.65))<.0001]
    corners = [v for v in corners if any(abs(abs(coord(e.other_vert(v)).x-coord(v).x)-(X(918)-.1))<.001 for e in v.link_edges)]
    assert len(corners)==8,len(corners)
    slot = corners[0].link_faces[0].material_index
    bmesh.ops.delete(bm,geom=corners,context='VERTS')
    inv = shell.matrix_world.inverted()
    for l,r in [(.1,X(658)),(X(787),X(918))]:
        vs = bmesh.ops.create_cube(bm,size=1)['verts']
        for v in vs:
            v.co = inv@world(Vector((l if v.co.x<0 else r,59.26+.13*v.co.y,11.4+4.5*v.co.z)))
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = slot
    bm.normal_update()
    bm.to_mesh(shell.data)
    bm.free()
    shell.data.update()
    shell['V6.5'] = '保留北立面原分格，西段教室玻璃单独建模'
    l,r = LEFT,RIGHT
    b,t = FRONT,BACK
    def finish(k,name,bevel=.001):
        return emit(k,col,'北侧教室 | '+name,m,STUDY,'布局按图，室内样式推定','现状用途、材质、设备、灯位及尺寸',bevel)
    u,v = X(686)+.095,X(761)-.095
    recess = Y(556)+.095
    # One continuous floor datum, including the recess and door reveals.
    k = Kit()
    for left,right,bottom,top in [(l,r,b,t),(u,v,recess,b)]:
        k.box('joint',left,right,bottom,top,-.012,-.003)
        for i in range(24,37):
            for j in range(61,74):
                x0,x1 = max(left,i*.8),min(right,(i+1)*.8)
                y0,y1 = max(bottom,j*.8),min(top,(j+1)*.8)
                if x1-x0>.005 and y1-y0>.005:
                    k.box('tile',x0+.001,x1-.001,y0+.001,y1-.001,-.003,0)
    finish(k,'地面与灰缝',0)
    k = Kit()
    # Paint, recessed line and skirting. Stop at the casings and wrap the exposed column.
    def run(a,c,f,sign,vertical=False,height=PANEL):
        for mat,depth,z,h in [('base',.018,0,.101),('gap',.006,.101,.108),('paint',.009,.108,height)]:
            j,q = sorted((f,f+depth*sign))
            if vertical:
                k.box(mat,j,q,a,c,z,h)
            else:
                k.box(mat,a,c,j,q,z,h)
    run(b,t,l,1,True)
    run(49.78,58.85,r,-1,True)
    for a,c in [(b,49.78),(58.85,t)]:
        run(a,c,29.015,-1,True)
    run(29.015,r,49.78,1)
    run(29.015,r,58.85,-1)
    for a,c in [(l,X(667)-.045),(X(682)+.045,u),(v,X(766)-.045),(X(780)+.045,29.015)]:
        run(a,c,b,1)
    for _,a,c in DOORS:
        k.box('paint',X(a)-.045,X(c)+.045,b,b+.009,2.405,PANEL)
    for x,sg in [(u,1),(v,-1)]:
        run(recess,b,x,sg,True)
        # V4 wall endpoints terminate at centrelines.
        k.box('paint',x-.095 if sg>0 else x,x if sg>0 else x+.095,b-.095,b,0,PANEL)
    finish(k,'墙面、柱角与踢脚')
    k = Kit()
    # Existing V3 framing is retained. The new sill ends against the corner column.
    k.box('glass',X(658),X(787),59.252,59.268,.738,TOP)
    k.box('paint',l,29.015,59.078,59.16,0,.781)
    k.box('base',l,29.015,59.059,59.078,0,.101)
    k.box('gap',l,29.015,59.071,59.078,.101,.108)
    k.box('tile',l+.009,29.006,59.027,59.17,.781,.818)
    k.box('edge',l+.009,29.006,59.054,59.079,.772,.781)
    k.box('paint',l,29.015,t,59.17,PANEL-.065,TOP)
    k.box('al',l,29.015,59.167,59.25,.799,.842)
    for z in (.846,1.046,3.406):
        k.box('rubber',l,29.015,59.165,59.19,z,z+.012)
    finish(k,'北窗、窗台与窗头')
    k = Kit()
    # Perimeter angle, infill and matching short pieces at the window recess.
    left,right = l+.012,r-.012
    bottom = b+.012
    px,py = (right-left)/10,(t-bottom)/11
    k.box('joint',left,right,bottom,t,PANEL+.018,PANEL+.052)
    for i in range(10):
        for j in range(11):
            x,y = left+i*px,bottom+j*py
            k.box('paint',x+.003,x+px-.003,y+.003,y+py-.003,PANEL,PANEL+.018)
    k.box('paint',u,v,recess,bottom,PANEL,PANEL+.05)
    for x in [l+.009,r-.032]:
        k.box('white',x,x+.023,b+.009,t,PANEL-.006,PANEL)
    for y in [b+.009,t-.023]:
        k.box('white',l+.032,r-.032,y,y+.023,PANEL-.006,PANEL)
    for y in (49.78,58.827):
        k.box('white',28.989,r-.032,y,y+.023,PANEL-.006,PANEL)
    for y,q in [(b+.032,49.78),(58.85,t-.023)]:
        k.box('white',28.983,29.006,y,q,PANEL-.006,PANEL)
    finish(k,'分格吊顶和边角线')
    k = Kit()
    for i in (2,5,8):
        x = left+px*i
        for j in (1.5,4.15,6.85,9.5):
            y = bottom+py*j
            for sg in (-1,1):
                a = y+sg*.74
                k.rod('al',(x,a,3.115),(x,a,PANEL+.005),.005,12)
                k.rod('white',(x,a,PANEL-.026),(x,a,PANEL),.036,20)
                k.rod('edge',(x,a,3.103),(x,a,3.122),.012,12)
            k.box('white',x-.089,x+.089,y-.99,y+.99,3.044,3.108)
            k.box('led',x-.077,x+.077,y-.973,y+.973,3.038,3.044)
            for d in (-.088,.081):
                k.box('edge',x+d,x+d+.007,y-.99,y+.99,3.04,3.044)
    finish(k,'悬吊线灯')
    k = Kit()
    for i in (3,6):
        for j in (2,8):
            x,y = left+px*(i+.5),bottom+py*(j+.5)
            k.box('al',x-.249,x+.249,y-.305,y+.305,PANEL-.012,PANEL)
            for dx in (-.257,.241):
                k.box('white',x+dx,x+dx+.016,y-.314,y+.314,PANEL-.025,PANEL)
            for dy in (-.314,.298):
                k.box('white',x-.241,x+.241,y+dy,y+dy+.016,PANEL-.025,PANEL)
            for n in range(18):
                a = y-.289+.033*n
                k.box('white',x-.241,x+.241,a,a+.019,PANEL-.027,PANEL-.012)
    finish(k,'顶面风口')


SHOTS = [
    ('Classroom',(20.64,50.18,10.76),(26.7,55.12,10.68),19),
    ('Doors',(24.57,57.62,10.77),(24.63,49.27,10.77),22),
    ('Windows',(28.34,51.64,10.68),(23.81,58.67,10.69),21),
    ('Ceiling',(21.05,50.47,10.62),(25.42,55.85,12.39),18),
    ('Sill',(26.24,58.15,10.61),(23.67,59.03,9.95),29),
    ('Entry',(22.91,51.56,10.73),(21.16,49.44,10.41),24)]


def lighting(s):
    render_setup(s)
    daylight(s,True)
    s.view_settings.exposure = .05
    for x in (22.21,26.94):
        for y in (51.98,56.41):
            data = bpy.data.lights.new('V65 预览补光','AREA')
            data.energy,data.size = 90,3.85
            o = bpy.data.objects.new('V65 预览补光',data)
            s.collection.objects.link(o)
            o.location = world(Vector((x,y,12.12)))


# The first-floor slab extends past the west gable. The old envelope had
# a floating ribbon window here after the solid V2 placeholder was removed.
FACADE = 'V6.5 | 1F 西北转角'
OPENINGS = [(X(a),X(b)) for a,b in [(399,508),(531,640),(662,771)]]
EVIDENCE = '一层平面 zhzx_yuhua_stream.jpg，灵感LAB 北侧实景 40，西山墙、首层板边及原檐口'
LIMITS = '窗台高沿用旧模型，墙厚、退距、窗格与型材尺寸按图估算。现场下沿被遮挡。'


def remove_ribbon(shell):
    # Remove the original pane, four rails and 23 uprights, nothing upstairs.
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    pending = set(bm.verts)
    discard = []
    while pending:
        stack,vs = [pending.pop()],[]
        while stack:
            v = stack.pop()
            vs.append(v)
            for edge in v.link_edges:
                other = edge.other_vert(v)
                if other in pending:
                    pending.remove(other)
                    stack.append(other)
        pts = [TURN.transposed()@(shell.matrix_world@v.co)+Vector((70,-50,0)) for v in vs]
        (l,r),(b,t),(z,h) = [(min(axis),max(axis)) for axis in zip(*pts)]
        if l>.10 and r<29.4 and b>62.42 and t<62.62 and z>5.01 and h<8.61:
            assert len(vs)==8
            discard.extend(vs)
    assert len(discard)==28*8,len(discard)
    bmesh.ops.delete(bm,geom=discard,context='VERTS')
    bm.to_mesh(shell.data)
    bm.free()
    shell.data.update()
    shell['V6.5'] = '首层西端原通长玻璃改为三组教室窗，见 1F 西北转角。'


def return_wall(col):
    # Subdivide only at changes in the outline. Emit exterior faces once
    # with shared vertices so the sill, piers and gable return form one shell.
    xs = [-.21,0,.10,.21]+[x for pair in OPENINGS for x in pair]+[29.45]
    ys = [59.50,62.17,62.41,62.53]
    zs = [3.97,4.15,5.02,8.42,9.15]
    cells = set()
    for i,x in enumerate(xs[:-1]):
        for j,y in enumerate(ys[:-1]):
            for k,z in enumerate(zs[:-1]):
                if z==3.97:
                    filled = x<.10 or y>=62.41
                elif z==8.42:
                    filled = x<0
                else:
                    filled = x<.21 or (y>=62.17 and (z<5.02 or not any(a<=x<b for a,b in OPENINGS)))
                if filled:
                    cells.add((i,j,k))
    ids,faces = {},[]
    for cell in sorted(cells):
        for axis in range(3):
            for side in (-1,1):
                neighbor = list(cell)
                neighbor[axis] += side
                if tuple(neighbor) in cells:
                    continue
                ring = []
                for a,b in [(0,0),(1,0),(1,1),(0,1)]:
                    p = list(cell)
                    p[axis] += int(side>0)
                    p[(axis+1)%3] += a
                    p[(axis+2)%3] += b
                    point = (xs[p[0]],ys[p[1]],zs[p[2]])
                    ring.append(ids.setdefault(point,len(ids)))
                faces.append(ring if side>0 else ring[::-1])
    mesh = bpy.data.meshes.new('GEO-V6.5 西北角 | 灰砖转角与窗下墙')
    mesh.from_pydata(list(ids),[],faces)
    mesh.update()
    mesh.materials.append(bpy.data.materials['学习中心 | 灰砖'])
    uv = mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        for i in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv = (x,y) if abs(face.normal.z)>.5 else (y if abs(face.normal.x)>.5 else x,z)
    o = bpy.data.objects.new(mesh.name,mesh)
    col.objects.link(o)
    place(o,0,0,0)
    tag(o,EVIDENCE,'窗间墙按一层平面，转角与西山墙齐平',LIMITS)


def repair_facade():
    shell = next(o for o in bpy.context.scene.objects if '北面 · 斜向挑窗' in o.name)
    col = sub(bpy.data.collections['05.0 | 既有外观 · 局部估算'],FACADE)
    remove_ribbon(shell)
    return_wall(col)
    mats = {'frame':bpy.data.materials['学习中心 | 窗框'],'glass':bpy.data.materials['学习中心 | 玻璃'],
            'seal':bpy.data.materials['V6.2 | 密封条']}
    for n,(l,r) in enumerate(OPENINGS,1):
        k = Kit()
        # Recess the windows behind the brick face and close the head under the existing fascia.
        k.box('frame',l,r,62.205,62.566,5.02,5.068)
        k.box('frame',l,r,62.535,62.566,4.989,5.02)
        k.box('frame',l,r,62.313,62.463,8.342,8.42)
        bars = [(l,l+.077)]
        for i in range(1,6):
            x = l+(r-l)*i/6
            bars.append((x-.037,x+.037))
        bars.append((r-.077,r))
        for a,b in bars:
            k.box('frame',a,b,62.313,62.463,5.068,8.342)
        for (_,a),(b,_) in zip(bars,bars[1:]):
            k.box('frame',a,b,62.322,62.454,7.27,7.34)
            for low,high in [(5.068,7.27),(7.34,8.342)]:
                k.box('glass',a,b,62.375,62.401,low,high)
                for y in (62.362,62.401):
                    for x in (a,b-.013):
                        k.box('seal',x,x+.013,y,y+.013,low,high)
                    for z in (low,high-.013):
                        k.box('seal',a+.013,b-.013,y,y+.013,z,z+.013)
        o = k.make(col,f'西北角 | 教室窗 {n}',mats,bevel=.001)
        o.name = o.data.name = o.name.replace('V6.2','V6.5')
        place(o,0,0,0)
        tag(o,EVIDENCE,'按三间教室分窗，深色窗框和上亮参考实景',LIMITS)
    bpy.data.texts['关于模型 | V6.5'].write('\n首层西北角修补。'+EVIDENCE+'。'+LIMITS)
    bpy.context.scene['版本'] = 'V6.5 | 二层空教室内装与首层西北转角修补'
    cam = camera('NW65',(-25,98,13.6),(13.6,62.25,7.63),54)
    cam.name = cam.data.name = 'V6.5 | Northwest'
    return cam


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_4.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    col = sub(bpy.data.collections['V5 | 2F 中庭实景细化'],GROUP)
    m = palette()
    clerestories(col,m)
    doors(sub(col,'V6.5 | 二层门组'),m)
    study(sub(col,'V6.5 | 空教室内装 · 推定'),m)
    cams = {}
    for key,eye,target,lens in SHOTS:
        cam = camera(key+'65',eye,target,lens)
        cam.name = cam.data.name = 'V6.5 | '+key
        cams[key] = cam
    s.name = stem+' V6.5'
    s['版本'] = 'V6.5 | 二层北侧空教室内装'
    bpy.data.texts.new('关于模型 | V6.5').write(
        '平面依据为内嵌 stream_68.jpg。实景依据为灵感LAB 29、33。\n'
        '范围限二层北侧楼梯间西邻教室。地坪、踢脚、墙顶、两扇门及内外窗收口。保留空室。\n'
        '高窗样式参考北廊远景，具体开间、分格及标高未实测。门位按图，第 1 帧可调开度。\n'
        '无室内近照，地面与墙顶材质、灯具和风口沿用相邻样板做法，均为推定。')
    cams['Northwest'] = repair_facade()
    if stem=='STREAM':
        s.camera = cams['Classroom']
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_5/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_5.blend')),compress=True)
    if stem!='STREAM' or 'saveonly' in sys.argv:
        return
    lighting(s)
    s.cycles.samples = 6 if DRAFT else 48
    s.render.resolution_x,s.render.resolution_y = 1600,1000
    s.render.resolution_percentage = 45 if DRAFT else 100
    for name,cam in cams.items():
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cam
        s.render.filepath = str((ROOT.parent/'build/v65' if DRAFT else OUT)/(name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
