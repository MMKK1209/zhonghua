"""STREAM 6.3. Rebuild the second-floor study from the checked-in 6.2.1 pair."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import DRAFT, ROOT, MODELS, TURN, world, material
from stream_v6_1 import X, Y, grain
from stream_v6_2 import Kit, sub, swing
from stream_v6_2_1 import trim

OUT = ROOT/'previews/V6_3'
LEVEL = 9.15
FFL = LEVEL+.012
GROUP = 'V6.3 | 2F 回廊与研讨教室'
DOORS = [('D21',924,939),('D22',1021,1035)]
TABLES = [(x,y) for y in (49.98,53.03,56.08) for x in (41.01,43.99)]
SOURCE = '内嵌二层平面 stream_68.jpg，V4 墙线与 V5 中庭边界'
NOTE = '研讨教室为样板。用途、编号、座位数、家具与照明、门向和饰面均为推定。'


def tag(o):
    o['依据'],o['未核实'],o['楼面 Z'] = SOURCE,NOTE,LEVEL


def finishes():
    mats = {}
    for v,pairs in [
        ('6',dict(wood='橡木座面',stone='细粒石材')),
        ('6.1',dict(tile='米灰水磨石',grey='烟灰水磨石',brass='浅古铜拉丝收边',
                    border='深灰石材分带',paint='矿物涂料 · 暖白',base='炭灰石材踢脚',joint='灰色填缝')),
        ('6.2',dict(al='深灰铝型材',edge='银灰压线',rubber='密封条',steel='亚光不锈钢',
                    glass='透明玻璃',reveal='棕灰门套')),
        ('6.2.1',dict(side='灰褐哑光平板',solid='深褐哑光平板'))]:
        for k,n in pairs.items():
            mats[k] = bpy.data.materials['V'+v+' | '+n]
    # Temporary slot consumed by the existing 6.2.1 door finish pass.
    mats['panel'] = bpy.data.materials.get('V6.2 | 深褐门扇') or bpy.data.materials.new('V6.2 | 深褐门扇')
    for key,name,color,rough in [
        ('board','墨绿搪瓷板',(.026,.073,.061),.6),
        ('sea','青瓷椅壳',(.092,.257,.263),.42),
        ('sage','鼠尾草椅壳',(.257,.391,.33),.46),
        ('cream','象牙白层压板',(.775,.739,.645),.4),
        ('gold','赭黄',(.81,.342,.062),.53),
        ('paper','纸面',(.86,.86,.81),.73),
        ('blue','藏蓝',(.04,.102,.18),.44),
        ('light','线灯扩散面',(.94,.94,.89),.37)]:
        m = material(name,color,rough)
        m.name = 'V6.3 | '+name
        mats[key] = m
    light = next(n for n in mats['light'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    light.inputs['Emission Color'].default_value = (1.,.95,.86,1.)
    light.inputs['Emission Strength'].default_value = 5.
    return mats


class Detail(Kit):
    def emit(self,col,label,mats,x=0,y=0,z=FFL,angle=0,bevel=.001):
        o = self.make(col,label,mats,bevel=bevel)
        o.name = o.data.name = 'GEO-V6.3 '+label
        o.location = world(Vector((x,y,z)))
        o.rotation_euler.z = math.radians(angle-15)
        tag(o)
        return o

    def rounded(self,key,x,y,w,d,z,h,r):
        points = []
        for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(5):
                t = (i+j/4)*math.pi/2
                points.append(Vector((x+sx*(w/2-r)+r*math.cos(t),
                                      y+sy*(d/2-r)+r*math.sin(t),z)))
        self.solid(points,[p+Vector((0,0,h)) for p in points],Vector((1,0,0)))
        self.ids.extend([key]*(len(points)+2))


def doors(parent,mats):
    for key,a_px,b_px in DOORS:
        a,b = a_px,b_px
        group = sub(parent,'V6.3 | '+key)
        w = X(b)-X(a)
        swing(group,mats,key,X((a+b)/2),Y(565),180,w)
        frame = next(o for o in group.objects if '门套' in o.name)
        frame.location.z = FFL
        trim(group,key,frame,w,0,mats)
        # Leave 0.5 mm around the 9 mm hinge barrel. Only relieve the
        # swing-side edge, retaining the full width of the door stop.
        pivot = -w/2+.052
        for v in frame.data.vertices:
            if v.co.y>.086 and v.co.z<2.317 and pivot-.009<v.co.x<pivot+.0001:
                v.co.x = pivot-.0095
        frame.data.update()
        for o in group.objects:
            tag(o)
            o.name = o.data.name = o.name.replace('V6.2 ','V6.3 ')
        seal = Detail()
        seal.box('rubber',-w/2,w/2,-.091,.08,2.36,2.368)
        for side in (-1,1):
            a,b = sorted([side*w/2,side*(w/2-.006)])
            seal.box('rubber',a,b,-.09,.08,0,2.36)
        seal.box('edge',-w/2,w/2,-.14,.14,0,.002)
        seal.emit(group,key+' 缝隙填充与过门条',mats,X((a_px+b_px)/2),Y(565),angle=180)


def floors(col,mats):
    # Disjoint strips stop at each change of slab/shaft outline. No floor over the void.
    k = Detail()
    def zone(l,r,b,t,finish):
        assert l<r and b<t
        k.box('joint',l,r,b,t,-.012,-.003)
        for i in range(math.floor(l/.8),math.ceil(r/.8)):
            for j in range(math.floor(b/.8),math.ceil(t/.8)):
                x,u = max(l,.8*i),min(r,.8*(i+1))
                y,v = max(b,.8*j),min(t,.8*(j+1))
                if u-x>.006 and v-y>.006:
                    k.box(finish,x+.0016,u-.0016,y+.0016,v-.0016,-.003,0)
    # From the last stair to the north classroom and around the three returns.
    left,right = X(730)+.095,X(1043)-.095
    north = Y(550)-.095
    for l,r,b,t in [
        (left,X(789)-.102,Y(679)+.095,Y(631)+.102),
        (X(913)+.102,right,Y(680)+.102,Y(631)+.102),
        (left,right,Y(631)+.102,45.57),
        (left,X(918),45.73,north),
        (X(918),right,45.73,Y(565)),
        (X(772)+.095,X(789)-.102,Y(719)-.095,Y(679)+.095),
        (left,X(789)-.102,Y(769),Y(719)-.095),
        (X(695)+.095,X(789)-.102,Y(934)-.102,Y(769)),
        (X(695)+.095,X(1174)-.095,Y(985)+.095,Y(934)-.102),
        (X(910)+.102,X(1025)-.102,Y(934)-.102,Y(923)-.102),
        (X(1043)+.102,X(1174)-.095,Y(934)-.102,Y(785)-.095)]:
        zone(l,r,b,t,'grey')
    for y,v,mat in [(45.57,45.58,'brass'),(45.58,45.72,'border'),(45.72,45.73,'brass')]:
        k.box(mat,left,right,y,v,-.012,0)
    # Short strip at the stair head (between glass rail and the east wall).
    zone(X(956)+.008,right,Y(680),Y(680)+.102,'border')
    k.emit(col,'回廊 | 水磨石与嵌条',mats,bevel=0)
    k = Detail()
    zone(X(918)+.095,right,Y(565),59.18,'tile')
    k.emit(col,'教室 | 水磨石',mats,bevel=0)


def lining(col,mats):
    k = Detail()
    b = k.box
    west,east = X(918)+.095,X(1043)-.095
    # Bring the wall returns up to the two jambs where the traces ended early.
    for px,start in [(918,550),(1043,562)]:
        b('paint',X(px)-.095,X(px)+.095,Y(565),Y(start),0,4.126)
    for x,sg in [(west,1),(east,-1)]:
        for m,d,z,t in [('base',.022,0,.112),('brass',.024,.112,.119),('paint',.009,.119,4.115)]:
            a,c = sorted([x,x+sg*d])
            b(m,a,c,Y(565)+.095,59.18,z,t)
    for l,r,y in [(918,924,565),(939,941,565),(941,1018,572),(1018,1021,565),(1035,1043,565)]:
        for sg in (-1,1):
            face = Y(y)+sg*.095
            for m,d,z,t in [('base',.02,0,.112),('brass',.022,.112,.119),('paint',.003,.119,4.12)]:
                a,c = sorted([face,face+sg*d])
                b(m,X(l)+(.045 if l in (939,1035) else 0),X(r)-(.045 if r in (924,1021) else 0),a,c,z,t)
    # Recessed display case on the corridor face, framed in oak and anodised metal.
    c = (X(941)+X(1018))/2
    y = Y(572)-.10
    b('wood',c-2.45,c+2.45,y-.075,y,.61,2.41)
    b('board',c-2.405,c+2.405,y-.083,y-.075,.657,2.36)
    for z in (.61,2.36):
        b('al',c-2.45,c+2.45,y-.146,y-.075,z,z+.05)
    for i in range(4):
        x = c-2.43+i*1.62
        b('al',x-.02,x+.02,y-.146,y-.075,.66,2.36)
        if i<3:
            b('glass',x+.02,x+1.60,y-.137,y-.13,.66,2.36)
    # Six pinned studies of periodic motion.
    for j in range(6):
        x = c+(j-2.5)*.81
        b('paper',x-.313,x+.313,y-.09,y-.084,1.05,1.94)
        ink = ['sea','blue','gold'][j%3]
        b(ink,x-.26,x+.074,y-.093,y-.09,1.831,1.88)
        def line(a,b,m=ink,r=.003):
            k.rod(m,(x+a[0],y-.095,1.549+a[1]),(x+b[0],y-.095,1.549+b[1]),r,8)
        for i in range(-2,3):
            line((-.247,i*.085),(.247,i*.085),'joint',.0009)
            line((i*.085,-.202),(i*.085,.202),'joint',.0009)
        def plot(t):
            if j%2:
                return (.224*math.cos(t),.183*math.sin(t*(j//2+1)+.55))
            return (.468*(t/math.tau-.5),.162*math.sin((j//2+1)*t))
        for i in range(64):
            line(plot(i*math.tau/64),plot((i+1)*math.tau/64))
        line((-.246,-.255),(.246,-.255),'al',.0015)
        k.rod('gold',(x,y-.09,1.916),(x,y-.10,1.916),.014)
    k.emit(col,'北廊 | 展示橱窗与墙脚',mats)


def chair(style):
    k = Detail()
    k.rounded(style,0,0,.437,.418,.434,.031,.077)
    # Laminated, slightly raked back with a curved horizontal section.
    ring = []
    for i in range(13):
        x = .209-i*.418/12
        ring.append(Vector((x,.202-.039*(x/.209)**2,.595)))
    ring = [v+Vector((0,.01,0)) for v in ring]+[v-Vector((0,.01,0)) for v in ring[::-1]]
    k.solid(ring,[v+Vector((0,.037,.222)) for v in ring],Vector((1,0,0)))
    k.ids.extend([style]*(len(ring)+2))
    for s in (-1,1):
        x = s*.164
        k.rod('al',(x,-.169,.424),(x,.17,.424),.014,12)
        for p in (-1,1):
            a,b = (s*.196,p*.188,.017),(x,p*.146,.428)
            k.rod('al',a,b,.013,12)
            k.rod('rubber',(a[0],a[1],0),(a[0],a[1],.032),.015,12)
        k.rod('al',(x,.146,.425),(x,.182,.599),.012,12)
        k.rod('al',(x,.182,.599),(x,.209,.761),.012,12)
        for z in (.633,.735):
            y = .178+.167*(z-.595)
            k.rod('steel',(x,y-.014,z),(x,y+.017,z),.006,10)
    k.rod('al',(-.164,.125,.423),(.164,.125,.423),.011,12)
    return k


def bench():
    k = Detail()
    b = k.box
    k.rounded('wood',0,0,2.16,1.03,.72,.032,.052)
    k.rounded('cream',0,0,2.155,1.025,.752,.005,.05)
    for s in (-1,1):
        y = s*.412
        b('al',-1,1,y-.019,y+.019,.658,.72)
        x = s*.99
        b('al',x-.029,x+.029,-.44,.44,.661,.72)
        for p in (-1,1):
            v = .413*p
            b('al',x-.024,x+.024,v-.024,v+.024,.027,.677)
            k.rod('rubber',(x,v,0),(x,v,.038),.024)
            k.rod('edge',(x,v,.036),(x,v,.045),.026)
    b('al',-.67,.67,-.049,.049,.757,.763)
    for s in (-1,1):
        x = s*.471
        b('edge',x-.161,x+.161,-.041,.041,.763,.767)
        for side in (-1,1):
            u = x+side*.077
            k.rod('rubber',(u,0,.767),(u,0,.769),.027,20)
            for f in (-1,1):
                b('steel',u+f*.01-.002,u+f*.01+.002,-.006,.006,.769,.770)
    return k


def furniture(col,mats):
    prototypes = {}
    def instance(key,label,x,y,a):
        if key not in prototypes:
            k = bench() if key=='desk' else chair(key)
            o = k.emit(col,label,mats,x,y,angle=a,bevel=.002)
            prototypes[key] = o
        else:
            o = prototypes[key].copy()
            col.objects.link(o)
            o.name = 'GEO-V6.3 '+label
            o.location = world(Vector((x,y,FFL)))
            o.rotation_euler.z = math.radians(a-15)
    for j,(x,y) in enumerate(TABLES):
        instance('desk',f'共用实验桌 {j+1:02}',x,y,0)
        for s in (-1,1):
            for i in range(3):
                index = j*6+(3 if s>0 else 0)+i+1
                instance('sage' if (index+j)%4==0 else 'sea',f'座椅 {index:02}',
                         x+(i-1)*.692,y+s*(.697+.026*math.sin(index)),(0 if s>0 else 180)+4*math.cos(index))
        k = Detail()
        for u,sg in [(-.68,1),(.12,-1)]:
            k.box('blue' if j%2 else 'gold',u-.139,u+.139,-.39,-.173,.757,.761)
            k.box('paper',u-.137,u+.137,-.387,-.177,.761,.773)
            k.box('sea' if sg==1 else 'blue',u-.139,u+.139,-.39,-.173,.773,.775)
            k.box('paper',u-.09,u+.09,-.282,-.234,.775,.776)
            k.rod('gold',(u+.176,-.357,.762),(u+.199,-.197,.762),.005,10)
        k.emit(col,f'实验记录本 {j+1:02}',mats,x,y,angle=180 if j%2 else 0,bevel=.0005)


def teaching(col,mats):
    k = Detail()
    b = k.box
    # East teaching wall, centred on the axis of the middle work group.
    front = X(1043)-.105
    y0 = 53.47
    for i in range(22):
        y = y0-3.85+i*.35
        b('wood',front-.039,front,y+.002,y+.348,.12,3.46)
    x = front-.039
    b('al',x-.071,x,y0-3.13,y0+3.13,.809,2.487)
    for i in range(3):
        y = y0-3.09+i*2.06
        b('board',x-.086,x-.071,y+.014,y+2.046,.848,2.45)
        b('edge',x-.089,x-.071,y-.01,y+.01,.839,2.46)
    b('edge',x-.173,x-.071,y0-3.13,y0+3.13,.795,.815)
    b('edge',x-.173,x-.166,y0-3.13,y0+3.13,.815,.831)
    for i in range(3):
        y = y0+.41+i*.12
        k.rod('paper',(x-.13,y,.823),(x-.13,y+.084,.823),.008)
    b('wood',x-.149,x-.091,y0-.37,y0-.199,.815,.837)
    b('rubber',x-.149,x-.091,y0-.37,y0-.199,.837,.851)
    # Chalk construction: circular motion projected onto a sinusoid.
    def stroke(a,b,m='paper',r=.004):
        k.rod(m,(x-.091,y0-a[0],1.65+a[1]),(x-.091,y0-b[0],1.65+b[1]),r,8)
    stroke((-2.65,0),(2.73,0))
    stroke((-1.87,-.63),(-1.87,.63))
    stroke((-.89,-.63),(-.89,.63))
    def circle(t):
        return (-1.87+.51*math.cos(t),.51*math.sin(t))
    def wave(t):
        return (-.89+3.5*t/math.tau,.51*math.sin(t))
    for i in range(96):
        t,u = math.tau*i/96,math.tau*(i+1)/96
        stroke(circle(t),circle(u),'paper',.005)
        stroke(wave(t),wave(u),'gold',.006)
    t = math.pi/3
    stroke((-1.87,0),circle(t),'gold',.007)
    stroke(wave(t),(wave(t)[0],0),'paper',.005)
    for i in range(13):
        a = circle(t)
        d = (wave(t)[0]-a[0])/13
        stroke((a[0]+i*d,a[1]),(a[0]+(i+.55)*d,a[1]))
    # Instructor console.
    b('al',46.24,46.91,52.64,54.27,.012,.113)
    b('wood',46.27,46.89,52.67,54.24,.113,.943)
    for i in range(32):
        y = 52.68+i*.049
        b('wood',46.248,46.27,y,y+.034,.122,.921)
    k.rounded('cream',46.58,53.46,.783,1.71,.943,.042,.049)
    b('al',46.48,46.73,53.62,53.94,.985,.998)
    b('al',46.56,46.60,53.756,53.804,.998,1.247)
    b('al',46.531,46.571,53.517,54.043,1.099,1.412)
    b('blue',46.57,46.574,53.53,54.03,1.112,1.398)
    # North storage and sill.
    b('base',39.73,47.51,58.644,59.16,0,.094)
    b('cream',39.69,47.55,58.621,59.16,.094,.858)
    for i in range(16):
        a = 39.702+.49*i
        b('wood' if i//4%2 else 'cream',a,a+.486,58.596,58.621,.101,.851)
        h = a+(.429 if i%2==0 else .057)
        k.rod('al',(h,58.596,.73),(h,58.565,.73),.016)
    b('wood',39.664,47.576,58.561,59.18,.858,.899)
    k.emit(col,'教学墙 | 三联板与讲台、窗下柜',mats,bevel=.0015)


def ceiling(col,mats):
    k = Detail()
    b = k.box
    l,r = X(918)+.109,X(1043)-.109
    b('joint',l,r,48.32,59.18,3.509,3.55)
    for i in range(10):
        for j in range(12):
            x = l+(r-l)*i/10
            y = 48.32+10.86*j/12
            b('paint',x+.004,x+(r-l)/10-.004,y+.004,y+.901,3.491,3.509)
    for x in [40.91,43.61,46.31]:
        for y in [49.69,52.405,55.12,57.835]:
            for s in (-1,1):
                k.rod('al',(x,y+s*.747,3.105),(x,y+s*.747,3.496),.005,8)
                k.rod('cream',(x,y+s*.747,3.462),(x,y+s*.747,3.491),.036)
            b('cream',x-.092,x+.092,y-1.01,y+1.01,3.043,3.109)
            b('light',x-.081,x+.081,y-.99,y+.99,3.036,3.043)
    for x in [42.25,44.97]:
        for y in (51.035,56.465):
            b('al',x-.24,x+.24,y-.31,y+.31,3.472,3.491)
            for i in range(19):
                t = y-.301+i*.032
                b('cream',x-.245,x+.245,t,t+.02,3.461,3.477)
    k.emit(col,'教室 | 吊顶、风口与线灯',mats)


def glazing(col,mats):
    # Split just the full-width second-floor glass solid. Keep all old mullions,
    # facade fins, spandrels and the two other stories in their original mesh.
    shell = next(o for o in bpy.context.scene.objects if '北面 · 斜向挑窗' in o.name)
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    def coord(v):
        return TURN.transposed()@(shell.matrix_world@v.co)+Vector((70,-50,0))
    def corner(v):
        x,y,z = coord(v)
        return (min(abs(x-.1),abs(x-77.5))<.0001 and abs(abs(y-59.26)-.065)<.0001
                and min(abs(z-LEVEL),abs(z-13.65))<.0001)
    low = [v for v in bm.verts if corner(v) and coord(v).z<10]
    old = low+[e.other_vert(v) for v in low for e in v.link_edges if coord(e.other_vert(v)).z>13]
    assert all(corner(v) for v in old)
    assert len(old)==8,len(old)
    slot = old[0].link_faces[0].material_index
    bmesh.ops.delete(bm,geom=old,context='VERTS')
    inv = shell.matrix_world.inverted()
    for l,r in [(.1,X(918)),(X(1043),77.5)]:
        vs = bmesh.ops.create_cube(bm,size=1)['verts']
        for v in vs:
            v.co = inv@world(Vector((l if v.co.x<0 else r,59.26+.13*v.co.y,11.4+4.5*v.co.z)))
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = slot
    bm.normal_update()
    bm.to_mesh(shell.data)
    bm.free()
    shell.data.update()
    shell['V6.3'] = '二层北侧教室区玻璃单独建模，保留外侧百叶与窗框'
    k = Detail()
    k.box('glass',X(918),X(1043),59.252,59.268,9.9,13.3)
    for z in (9.91,10.115,10.19,12.825,12.912,13.278):
        k.box('al',X(918),X(1043),59.212,59.252,z,z+.017)
    k.emit(col,'北窗 | 采光玻璃与压线',mats,z=0)


def landing(col,mats):
    # Match the triangular filler between the uppermost tread and slab.
    k = Detail()
    x = X(957)
    end = X(1043)-.105
    y = Y(680)
    bottom = lambda u:y-(u-x)*41/86
    base = [Vector((x,y,-.012)),Vector((end,bottom(end),-.012)),Vector((end,y,-.012))]
    k.solid(base,[v+Vector((0,0,.009)) for v in base],Vector((1,0,0)))
    k.ids.extend(['joint']*5)
    for i in range(8):
        a = x+(end-x)*i/8+.002
        b = x+(end-x)*(i+1)/8-.002
        p = [Vector((a,bottom(a),-.003)),Vector((b,bottom(b),-.003)),
             Vector((b,y,-.003)),Vector((a,y,-.003))]
        k.solid(p,[v+Vector((0,0,.003)) for v in p],Vector((1,0,0)))
        k.ids.extend(['grey']*6)
    k.emit(col,'梯顶 | 斜切铺板',mats,bevel=0)
    k = Detail()
    b = k.box
    for x in [27.5,30.7,33.9,37.1,40.3,43.5,46.7,49.9,53.1]:
        for y in [44.95,47.02]:
            b('al',x-.85,x+.85,y-.065,y+.065,4.056,4.128)
            b('light',x-.833,x+.833,y-.046,y+.046,4.051,4.056)
    # Trim only the solid sections of the wall facing the upper landing.
    for a,d in [(787,803),(830,847),(861,899),(912,918)]:
        l,r = X(a),X(d)
        f = Y(550)-.095
        b('base',l,r,f-.021,f,0,.114)
        b('brass',l,r,f-.024,f,.114,.123)
        b('stone',l,r,f-.014,f,.123,.913)
        b('al',l,r,f-.015,f,.913,.928)
    k.emit(col,'北廊 | 线灯与墙裙',mats)


def lettering(col,mats):
    # Bake Blender's built-in typeface into static geometry for portability.
    def sign(name,body,x,y,z,size,mat,angle=0):
        curve = bpy.data.curves.new(name,'FONT')
        curve.body,curve.size,curve.align_x = body,size,'CENTER'
        curve.extrude,curve.resolution_u = .0012,5
        obj = bpy.data.objects.new('GEO-V6.3 '+name,curve)
        col.objects.link(obj)
        obj.location = world(Vector((x,y,FFL+z)))
        obj.rotation_euler = (math.pi/2,0,math.radians(angle-15))
        curve.materials.append(mats[mat])
        bpy.context.view_layer.update()
        data = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh = bpy.data.objects.new(obj.name+' 字面',data)
        col.objects.link(mesh)
        mesh.matrix_world = obj.matrix_world
        tag(mesh)
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(curve)
        data.name = mesh.name
        if not data.uv_layers.active:
            uv = data.uv_layers.new(name='UVMap')
            for i,loop in enumerate(data.loops):
                uv.data[i].uv = data.vertices[loop.vertex_index].co.xy
    c = (X(941)+X(1018))/2
    y = Y(572)-.10
    sign('分组教室标识','02    /    S T R E A M      L A B',c,y-.009,2.697,.244,'al')
    for j,title in enumerate(['PERIOD','ELLIPSE','FREQUENCY','PHASE','HARMONICS','RESONANCE']):
        sign('展页 '+title,title,c+(j-2.5)*.81,y-.097,1.844,.038,'paper')
        sign('展页编号 '+title,'0'+str(j+1)+'   /   W A V E   S T U D Y',c+(j-2.5)*.81,y-.096,1.174,.037,'al')
    sign('波形','y = sin t',X(1043)-.243,53.86,2.235,.115,'paper',-90)


def studio():
    col = bpy.data.collections['V5 | 中庭相机与展示补光']
    cams = {}
    for label,eye,target,lens in [
        ('Studio',(39.79,48.94,10.79),(45.69,54.76,10.79),21),
        ('Desk',(42.35,51.18,10.46),(44.1,53.05,9.98),34),
        ('Gallery',(47.78,41.16,10.79),(40.57,45.82,10.79),22),
        ('Landing',(42.77,42.08,10.79),(35.7,34.8,9.34),22),
        ('Arrival',(42.68,40.75,10.79),(43.59,47.57,10.79),25),
        ('Entry',(47.39,46.18,10.78),(47.0,48.81,10.78),24),
        ('Board',(43.23,57.74,10.82),(47.61,53.22,10.82),25)]:
        o = bpy.data.objects.new('V6.3 | '+label,bpy.data.cameras.new('V63_'+label))
        col.objects.link(o)
        o.location = world(Vector(eye))
        o.rotation_euler = (world(Vector(target))-o.location).to_track_quat('-Z','Y').to_euler()
        o.data.lens,o.data.clip_start = lens,.015
        cams[label] = o
    for i,(x,y,z,w,power) in enumerate([
            (41.2,50.63,12.14,3.8,245),(45.65,50.63,12.14,3.8,235),
            (41.2,55.96,12.14,3.8,270),(45.65,55.96,12.14,3.8,300),
            (43.61,58.73,12.34,2.3,270),(44.2,45.36,13.04,4.2,345),
            (38.1,46.61,13.02,3.4,240),(28.03,42.42,12.99,3.3,210),(24.3,46.57,12.89,4.5,350),(50.68,45.86,12.91,4.5,360),(15.1,46.7,12.94,4.2,300),(34.6,51.7,12.9,3.,125)]):
        data = bpy.data.lights.new('V63 展示光','AREA')
        data.energy,data.size = power,w
        data.color = (.72,.87,1.) if i==4 else (1.,.947,.866)
        o = bpy.data.objects.new(f'V6.3 展示补光 {i}',data)
        col.objects.link(o)
        o.location = world(Vector((x,y,z)))
        o.hide_set(True)
    return cams


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_2_1.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    parent = bpy.data.collections['V5 | 2F 中庭实景细化']
    group = sub(parent,GROUP)
    mats = finishes()
    grain(parent)
    floors(group,mats)
    doors(group,mats)
    lining(group,mats)
    room = sub(group,'V6.3 | 北侧教室样板')
    furniture(sub(room,'V6.3 | 六组桌椅'),mats)
    teaching(room,mats)
    ceiling(room,mats)
    glazing(group,mats)
    landing(group,mats)
    lettering(group,mats)
    cams = studio()
    s.name = stem+' V6.3'
    s['版本'] = 'V6.3 | 二层回廊与分组教室样板'
    review = '一层图中东侧梯下双扇门位于斜墙，旧开口在直墙且与实体阶梯重叠。保留旧几何，未作入口。'
    bpy.data.objects['GEO-V4 1F | 东侧及东内区隔墙']['V6.3 复核'] = review
    bpy.data.texts.new('关于模型 | V6.3').write(
        SOURCE+'。'+NOTE+'\n二层结构面 Z=9.150，铺装面 Z=9.162 米。新门 D21、D22 沿用开度与演示。\n'
        '选择 V6.3 | Arrival、Entry、Studio、Desk、Board 检查。第 1 帧关闭，第 46 帧全开。\n'+review)
    if stem=='STREAM':
        s.camera = cams['Studio']
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.camera = s.camera
        bpy.ops.object.select_all(action='DESELECT')
        target = bpy.data.objects['GEO-V6.3 D22 门套']
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
    s.render.filepath = '//../../previews/V6_3/'+stem+'_custom.png'
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_3.blend')),compress=True)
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
    s.cycles.samples = 5 if DRAFT else 32
    s.render.resolution_percentage = 48 if DRAFT else 100
    for name,cam in cams.items():
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cam
        s.frame_set(46 if name in ('Entry','Gallery') else 1)
        s.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
