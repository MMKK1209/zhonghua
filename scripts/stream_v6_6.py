"""Build STREAM V6.6 from the V6.5 model pair. Blender 5.3 background."""
import math
import re
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_5 import (ROOT, MODELS, DRAFT, X, Y, FFL, TOP, Kit, sub, place, tag,
                        swing, trim, palette, camera, world, TURN, render_setup, daylight, unwrap)
from check_v6_3_1 import local

OUT = ROOT/'previews/V6_6'
GROUP = 'V6.6 | 二层回廊与门窗'
FACADE = 'V6.6 | 二层东南窗墙'
PLAN = '二层平面 stream_68.jpg，按 9.6 米柱网与 V4 墙线校准'
PHOTO = '灵感LAB 29、33，侯博文摄。北廊窗、楼梯间门及回廊表面'
NOTE = '洞高、门型、窗台高度、分格、五金和颜色均未实测'
LIFT = 'GEO-V6.6 E02 电梯门套与厅外面板'
CAB = 'GEO-V6.6 E01–02 共用轿厢'
TRAVEL = '二层位置'
WIDTH = .095
BAYS = [(419,500,556),(554,632,556),(941,1018,572)]
FIXED = 'V6.6 | 图纸校正'
SOUTH = [(390,526),(526,653),(653,782),(782,917),(1043,1177)]


def emit(k,col,label,m,src=PLAN,confidence='按图定位，做法推定',unknown=NOTE,bevel=.001):
    o = k.make(col,label,m,bevel=bevel)
    o.name = o.data.name = 'GEO-V6.6 '+label
    place(o,0,0,FFL)
    tag(o,src,confidence,unknown)
    return o


def schedule():
    # Wall, clear opening in drawing pixels, outward normal, paired leaves.
    # The existing D21/22 and D27/28 are retained.
    rows = []
    def add(w,a,b,angle,pair=False):
        rows.append((w,a,b,angle,pair))
    for a,b in [(391,526),(526,658)]:
        add(549,a+9,a+24,180,True)
        add(549,b-21,b-7,180,True)
    add(565,1049,1064,180,True)
    add(565,1155,1169,180,True)
    for a,b in SOUTH:
        add(985,a+10,a+25,0,True)
        add(985,b-21,b-6,0,True)
    add(550,803,830,0,True)
    add(548,894,920,90,True)
    add(1304,955,981,-90,True)
    add(609,525,541,0,True)
    for a,b in [(724,737),(750,765),(856,871)]:
        add(548,a,b,-90,True)
    add(634,1090,1104,180)
    add(634,1156,1171,180)
    add(634,1179,1196,180,True)
    add(1174,902,923,-90,True)
    add(1271,783,799,-90,True)
    add(482,1242,1264,180,True)
    add(516,1405,1425,0,True)
    add(1235,520,540,90)
    add(1271,571,586,-90)
    add(1235,766,782,90)
    add(1235,850,871,90,True)
    add(610,590,610,180,True)
    add(610,662,677,180)
    add(769,589,604,0)
    add(769,662,678,0)
    add(609,807,822,-90)
    add(609,851,867,-90)
    add(609,887,907,-90,True)
    add(550,847,861,0)
    add(1304,864,883,-90)
    add(1304,912,929,-90)
    for i,row in enumerate(rows,31):
        yield (f'D{i}',*row)


    for i in range(2):
        yield (f'S2{i+3}',None,1222+20*i,1242+20*i,180,True)


def location(w,a,b,angle):
    if w is None:
        a,b = X(a)+(.055 if a==1242 else 0),X(b)-(.055 if b==1242 else 0)
        return (a+b)/2,10.78,b-a
    c = (a+b)/2
    x,y = (X(c),Y(w)) if angle%180==0 else (X(w),Y(c))
    return x,y,X(b)-X(a)


def discard(o,select):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    pending = set(bm.verts)
    remove = []
    while pending:
        stack,vs = [pending.pop()],[]
        while stack:
            v = stack.pop()
            vs.append(v)
            for e in v.link_edges:
                q = e.other_vert(v)
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
        pts = [local(o.matrix_world@v.co) for v in vs]
        if select(*[(min(axis),max(axis)) for axis in zip(*pts)]):
            remove.extend(vs)
    if remove:
        bmesh.ops.delete(bm,geom=remove,context='VERTS')
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()
    return len(remove)


def align_partitions(col,m):
    # Replace complete V4 wall runs at misread openings, leaving columns intact.
    k = Kit()
    def change(label,runs):
        o = bpy.data.objects['GEO-V4 2F | '+label+'隔墙']
        for axis,w,a,b,old,end,holes in runs:
            def match(xs,ys,zs):
                side,along = (ys,xs) if axis=='H' else (xs,ys)
                p = Y(w) if axis=='H' else X(w)
                lo,hi = (X(a),X(b)) if axis=='H' else (Y(b),Y(a))
                return abs(side[0]-p+.095)<.0001 and abs(side[1]-p-.095)<.0001 and along[0]>lo-.001 and along[1]<hi+.001
            n = discard(o,match)
            assert n==8*old,(axis,w,n)
            if not end:
                continue
            def segment(i,j,z):
                if i>=j:
                    return
                if axis=='H':
                    k.box('wall',X(i),X(j),Y(w)-.095,Y(w)+.095,z,TOP)
                else:
                    k.box('wall',X(w)-.095,X(w)+.095,Y(j),Y(i),z,TOP)
            start = a
            for i,j in holes:
                segment(start,i,-.012)
                segment(i,j,2.368)
                start = j
            segment(start,end,-.012)
        o['V6.6'] = '门位与二层平面重新配准，替换墙段见 '+FIXED
    change('北侧',[('H',y,l,r,1,0,[]) for l,r,y in BAYS]+[
        ('H',549,1177,1235,3,1235,[]),('V',1235,414,550,1,550,[(520,540)])])
    change('东侧及东内区',[
        ('H',940,1174,1235,3,0,[]),('V',1174,634,939,1,939,[(902,923)]),
        ('V',1235,634,941,5,876,[(766,782),(850,871)]),
        ('H',545,1271,1440,3,1440,[])])
    change('西侧及西内区',[
        ('V',585,609,769,3,769,[]),('H',769,585,730,5,730,[(589,604),(662,678)]),
        ('H',804,609,695,3,695,[])])
    # Complete short V4 returns. Existing model already closes the 1043 return.
    k.box('wall',X(1177)-.095,X(1177)+.095,Y(565),Y(550),-.012,TOP)
    emit(k,col,'东西翼 | 转角与移位门洞',m,confidence='按平面门弧和柱位校正')
    # Clear the old speculative showcase in front of the stair-facing window.
    skin = bpy.data.objects['GEO-V6.3 北廊 | 展示橱窗与墙脚']
    n = discard(skin,lambda x,y,z:x[0]>X(941)-.001 and x[1]<X(1018)+.001 and y[1]<Y(572)+.13)
    assert n==7880-32*8,n
    skin['V6.6'] = '保留门旁墙脚，原展示橱窗按北廊实景调整为高窗。旧名用于复核门旁饰面。'
    for obj in list(bpy.context.scene.objects):
        if obj.name.startswith(('GEO-V6.3 分组教室标识','GEO-V6.3 展页')):
            bpy.data.objects.remove(obj,do_unlink=True)


def windows(col,m):
    # Use the V6.5 high-window profile, leaving full-height masonry either side.
    proto = bpy.data.objects['GEO-V6.5 北廊 686 | 深框高窗']
    for a,b,f in BAYS:
        c = X((a+b)/2)
        y = Y(f)
        o = proto.copy()
        col.objects.link(o)
        o.name = f'GEO-V6.6 北廊 {a} | 深框高窗'
        place(o,c-X(723.5),y-Y(556),FFL)
        tag(o,PHOTO,'梯顶对景可见，西段分格按相邻开间推定',NOTE)
        k = Kit()
        l,r = X(a),X(b)
        for x0,x1,z,h in [(l,r,-.012,1.85),(l,r,2.96,TOP),(l,c-2.18,1.85,2.96),(c+2.18,r,1.85,2.96)]:
            k.box('paint',x0,x1,y-.095,y+.095,z,h)
        for sg in (-1,1):
            j,q = sorted([y+sg*.095,y+sg*.115])
            k.box('base',l+.095,r-.095,j,q,0,.105)
        emit(k,col,f'北廊 {a} | 窗下墙与过梁',m,PHOTO)
    # South end of the east gable terminates at the recessed platform, not the slab edge.
    k = Kit()
    k.box('shell',77.30,77.59,10.635,10.93,-.012,TOP)
    emit(k,sub(bpy.data.collections['05.0 | 既有外观 · 局部估算'],FACADE),
         '东南退台 | 窗墙封边',m,PLAN,'沿用原窗墙厚度接至东山墙','收边构造和外墙材质')


def platform(col,m):
    # The two paired doors on the drawing interrupt the first east window bay.
    # Keep the surrounding piers, upper rail, jambs and the adjacent window.
    shell = bpy.data.objects['GEO-南立面 V3 | 04 平台内退窗墙']
    def cut(x,y,z):
        if not (x[0]>58 and x[1]<67.71 and y[0]>10.4):
            return False
        return (x[1]-x[0]>7 and z[0]<12.7) or (61.7<x[0]<64.1)
    assert discard(shell,cut)==9*8
    shell['V6.6'] = '按二层平面断开东南退台窗墙，补 S23、S24。'
    k = Kit()
    left,mid,right = X(1222),X(1242),X(1262)
    # Opaque spandrels end at the two new jambs. The original horizontal
    # transom remains above the opening.
    for a,b,u,v in [(58.1,left-.09,58.91,left-.09),(right+.09,67.7,right+.09,66.89)]:
        k.box('shell',a,b,10.635,10.925,-.012,10.06-FFL)
        k.box('pane',u,v,10.826,10.862,10.06-FFL,11.572-FFL)
        for z in (10.06,10.99):
            k.box('frame',u,v,10.712,10.838,z-FFL,z+.076-FFL)
        k.box('frame',max(58.83,a),min(66.97,b),10.54,10.89,10.-FFL,10.085-FFL)
    for u,v in [(left-.09,left),(mid-.055,mid+.055),(right,right+.09)]:
        k.box('frame',u,v,10.684,10.876,-.012,12.8-FFL)
    k.box('frame',left,right,10.684,10.876,2.368,2.41)
    k.box('pane',58.91,66.89,10.826,10.862,2.41,12.8-FFL)
    for x in (61.9025,63.8975):
        k.box('frame',x-.0445,x+.0445,10.7355,10.8245,2.41,12.8-FFL)
    k.box('edge',left,right,10.92,10.95,-.012,0)
    emit(k,col,'东南退台 | 门侧固定窗与上亮',m,PLAN,'图示门位，沿用原窗分格','照片 53 遮挡处，型材与窗高推定')


def doors(parent,m):
    cache = {}
    for key,wline,a,b,angle,pair in schedule():
        col = sub(parent,'V6.6 | '+key)
        x,y,w = location(wline,a,b,angle)
        preset = 'D05' if pair and wline is not None else key
        swing(col,m,preset,x,y,angle,w)
        frame = next(o for o in col.objects if '门套' in o.name)
        frame.location.z = FFL
        def rename(o):
            o.name = o.data.name = re.sub(r'\.\d{3}$','',o.name).replace('V6.2 '+preset,'V6.6 '+key)
        for o in col.objects:
            rename(o)
        trim(col,preset,frame,w,0,m)
        for vtx in frame.data.vertices:
            p = vtx.co
            if p.y>.086 and p.z<2.317:
                for sign in ([1,-1] if pair else [1]):
                    pivot = -w/2+.052
                    if pivot-.009<sign*p.x<pivot+.0001:
                        p.x = sign*(pivot-.0095)
            if a==1049 and p.y>.086 and p.x>w/2:
                p.x = w/2
        frame.data.update()
        frame['读图'] = f'{wline if wline is not None else 1072} [{a}, {b}]'
        k = Kit()
        k.box('rubber',-w/2,w/2,-.091,.08,2.36,2.368)
        for side in (-1,1):
            l,r = sorted([side*w/2,side*(w/2-.006)])
            k.box('rubber',l,r,-.09,.08,0,2.36)
        k.box('edge',-w/2,w/2,-.14,.14,0,.002)
        k.box('base',-w/2,w/2,-.14,.14,-.012,0)
        k.make(col,key+' 缝隙填充与过门条',m,frame,bevel=.0004)
        for o in col.objects:
            if not o.name.startswith('GEO-V6.6 '):
                rename(o)
            if pair and w<1.22:
                # Keep the closer linkage within each half of a narrow paired door.
                if o.name.endswith('门扇'):
                    # Leave clearance at the meeting stiles throughout the arc.
                    for vtx in o.data.vertices:
                        if abs(vtx.co.x)>w/2-.056:
                            vtx.co.x -= math.copysign(.0013,vtx.co.x)
                if '连杆' in o.name:
                    for vtx in o.data.vertices:
                        if vtx.co.y>.3:
                            vtx.co.y=.213
                if '滑块' in o.name:
                    d = o.animation_data.drivers[0].driver
                    assert '.099225' in d.expression
                    d.expression = d.expression.replace('.099225','.045369')
                if '导轨' in o.name:
                    for vtx in o.data.vertices:
                        if abs(vtx.co.x)>.53:
                            vtx.co.x -= math.copysign(.133,vtx.co.x)
                        else:
                            vtx.co.x -= math.copysign(.09,vtx.co.x)
                if '门头止口' in o.name:
                    for vtx in o.data.vertices:
                        if vtx.co.y>.085:
                            hinge = w/2-.052
                            at_end = abs(abs(vtx.co.x)-abs(hinge-.54))<.00001
                            original = hinge-(.54 if at_end else .19)
                            vtx.co.x *= (hinge-(.407 if at_end else .10))/original
                o.data.update()
            tag(o,PLAN+'。'+PHOTO,'门位按平面，开向、五金及型材类推',NOTE)
            if wline is None:
                tag(o,PLAN,'东南退台图示双门，沿用既有平台玻璃门构造',NOTE)
            ident = (pair,b-a,a==1049,wline is None,o.name.split(key)[1])
            if ident in cache:
                tmp = o.data
                o.data = cache[ident]
                bpy.data.meshes.remove(tmp)
            else:
                cache[ident] = o.data
    bpy.context.view_layer.update()


def lift(col,m):
    # Split the existing car out of E01. Both landing doors serve this single car.
    lower = bpy.data.objects['GEO-V6.2 E01 电梯门套与轿厢示意']
    car = bpy.data.objects.new(CAB,lower.data.copy())
    bpy.data.collections['05.0 | 既有外观 · 局部估算'].objects.link(car)
    car.matrix_world = lower.matrix_world.copy()
    car.data.name = CAB
    bpy.context.view_layer.update()
    y = Y(679)
    n = discard(car,lambda xx,yy,zz:yy[1]>y-.17)
    p = discard(lower,lambda xx,yy,zz:yy[1]<y-.17)
    assert n==len(lower.data.vertices) and p==len(car.data.vertices) and min(n,p)>0
    # Keep the car fully inside the V4 opening during travel, clear of the slab nose.
    for v in car.data.vertices:
        v.co.y += .055
    # Extend both landing sills and the moving floor lip. Keep half a
    # millimetre between the fixed sill and the moving edge inside the shaft.
    for v in lower.data.vertices:
        if abs(v.co.y-.196)<.00001:
            v.co.y=.234
    lower.data.update()
    for v in car.data.vertices:
        if v.co.z<.002 and abs(v.co.y-.251)<.00001:
            v.co.y=.2345
    car.data.update()
    lower['V6.6'] = '保留一层厅门。轿厢独立，位置由 E02 控制。'
    upper = lower.copy()
    col.objects.link(upper)
    upper.name = LIFT
    upper.location.z = FFL
    upper[TRAVEL] = 0.
    upper.id_properties_ui(TRAVEL).update(min=0.,max=1.,description='0 一层，1 二层。途中两层门均关闭。')
    def var(d):
        v = d.variables.new()
        v.name = 'u'
        v.type = 'SINGLE_PROP'
        v.targets[0].id = upper
        v.targets[0].data_path = '["'+TRAVEL+'"]'
    d = car.driver_add('location',2).driver
    var(d)
    d.expression = '4.162+5*min(1,max(0,u))'
    for old in list(lower.children):
        assert '电梯门扇' in old.name
        o = old.copy()
        col.objects.link(o)
        o.name = old.name.replace('V6.2 E01','V6.6 E02')
        o.parent = upper
        for leaf,stop,cond in [(old,lower,'u<=0'),(o,upper,'u>=1')]:
            d = leaf.animation_data.drivers[0].driver
            for v in d.variables:
                if v.name=='a':
                    v.targets[0].id = stop
                if v.name=='b':
                    v.targets[0].id = leaf
            var(d)
            d.expression = '('+d.expression+') if '+cond+' else 0'
    k = Kit()
    x = X(749.5)
    h = (X(758)-X(741))/2
    k.box('al',x-h,x+h,y-.095,y+.095,2.36,2.368)
    for i in (-1,1):
        a,b = sorted((x+i*h,x+i*(h+.035)))
        k.box('lift',a,b,y+.095,y+.112,0,2.36)
    # One call button and a down arrow on the upper landing.
    for a in (-1,1):
        k.rod('led',(x+a*.024,y+.144,2.30),(x,y+.144,2.278),.0035,10)
    emit(k,col,'E02 层门收边与下行箭头',m)
    for o in [car,*col.objects]:
        tag(o,PLAN+'，两层井道同轴，复用 E01 构件','位置按图，单轿厢联动示意',
            '轿厢、厅门、按钮和运行方式无近景。仅演示一、二层，不含实际控制系统。')
    bpy.context.view_layer.update()


def circulation(col,m):
    # Break at every change of corridor width. V6.3 already covers the inner ring.
    d = WIDTH
    west,end = X(730)+d,X(1043)-d
    left,right = X(695)+d,X(1174)-d
    areas = [
        (X(391)+d,west,Y(609)+d,Y(556)-d),
        (X(548)+d,X(585)-d,Y(769),Y(609)+d),
        (X(548)+d,left,Y(804)+d,Y(769)),
        (X(548)+d,X(609)-d,Y(941)-d,Y(804)+d),
        (X(391)+d,left,Y(985)+d,Y(941)-d),
        (end,X(1235)+d,Y(634)+d,Y(572)-d),
        (X(1235)+d,X(1271)-d,Y(809),Y(516)-d),
        (X(1235)+d,X(1304)-d,Y(876)-d,Y(809)),
        (right,X(1304)-d,Y(985)+d,Y(876)-d),
        (X(1271)-d,X(1440)-d,Y(545)+d,Y(516)-d),
        (X(1177)+d,X(1235)+d,Y(572)-d,Y(549)-d),
        (X(917)+d,X(1043)-d,9.63,Y(985)+d),
        (X(1177)+d,X(1304)-d,10.95,Y(985)+d),
        (X(1304)-d,X(1440)-d,10.95,Y(997)-d)]
    for a,b in [(391,526),(526,658),(658,787),(1043,1177)]:
        f = 565 if a==1043 else 549
        u,v = (23,25) if f==565 else (28,26)
        for l,r in [(X(a)-d,X(a+u)-d),(X(b-v)+d,X(b)+d)]:
            if a==658:
                r = min(r,west)
            if a!=1043:
                l = max(l,X(a)+d)
            if r>l:
                areas.append((l,r,Y(f+7)-d,Y(f)-d))
    floor = Kit()
    for a,b,c,e in areas:
        floor.box('field',a,b,c,e,-.012,0)
    o = emit(floor,col,'各翼 | 回廊地坪',m,PHOTO,'按平面连通，灰色延续中央段','材料与分缝',0)
    unwrap(o,'field')
    ring = bpy.data.objects['GEO-V6.3 回廊 | 水磨石与嵌条']
    for i in range(len(ring.data.materials)):
        ring.data.materials[i] = m['field']
    unwrap(ring,'field')
    ring['V6.6'] = '北廊照片可见连续灰色地面。保留原几何缝线，取消异色带。'

    # Plaster returns and skirting terminate at the outside of each casing.
    k = Kit()
    def finish(w,a,b,angle,holes=()):
        vertical = angle%180!=0
        side = {0:1,180:-1,90:-1,-90:1}[angle]
        face = (X(w) if vertical else Y(w))+side*d
        def strip(l,r,z=0):
            if r-l<.002:
                return
            for mat,t,low,high in [('base',.016,0,.102),('gap',.005,.102,.11),('paint',.003,.11,4.105),('gap',.005,4.105,4.126)]:
                if z>=high:
                    continue
                u,v = sorted((face,face+side*t))
                if vertical:
                    k.box(mat,u,v,l,r,max(low,z),high)
                else:
                    k.box(mat,l,r,u,v,max(low,z),high)
        left,right = (Y(b),Y(a)) if vertical else (X(a),X(b))
        for l,r in sorted((Y(j),Y(i)) if vertical else (X(i),X(j)) for i,j in holes):
            strip(left,l-.045)
            strip(l-.045,r+.045,2.405)
            left = r+.045
        strip(left,right)
    for a,b in SOUTH:
        finish(985,a,b,0,[(a+10,a+25),(b-21,b-6)])
    for a,b in [(391,526),(526,658),(658,787)]:
        finish(549,a,a+28,180,[(a+9,a+24)])
        finish(549,b-26,b,180,[(b-21,b-7)])
    finish(565,1064.7,1066,180)
    finish(565,1152,1177,180,[(1155,1169)])
    finish(549,1177,1235,180)
    finish(572,1066,1152,180)
    finish(609,390,548,0,[(525,541)])
    finish(610,585,730,0,[(590,610),(662,677)])
    finish(634,1043,1235,0,[(1090,1104),(1156,1171),(1179,1196)])
    finish(679,730,772,0,[(741,758)])
    finish(548,609,941,-90,[(724,737),(750,765),(856,871),(894,920)])
    finish(585,609,769,90)
    finish(609,804,941,90,[(807,822),(851,867),(887,907)])
    finish(1235,634,876,-90,[(766,782),(850,871)])
    finish(1271,619,809,90,[(783,799)])
    finish(1271,545,590,90,[(571,586)])
    finish(1304,809,997,90,[(864,883),(912,929),(955,981)])
    finish(941,390,548,180)
    finish(941,609,694,180)
    finish(769,585,730,180,[(589,604),(662,678)])
    finish(804,609,695,0)
    emit(k,col,'各翼 | 墙面、深色踢脚与顶缝',m,PHOTO,'按图定位，饰面沿用北廊','墙脚高度、颜色及顶缝',0)

    # Keep the north landing's fixture layout. Work around the shaft and the atrium.
    strips = [
        (X(391)+d,west,Y(609)+d,Y(556)-d,False),
        (54.45,62.24,Y(634)+d,Y(572)-d,False),
        (X(391)+d,X(1174)-d,Y(985)+d,Y(941)-d,False),
        (X(548)+d,X(585)-d,Y(941)-d,Y(609)+d,True),
        (X(1235)+d,X(1271)-d,Y(941)-d,Y(545)+d,True)]
    k = Kit()
    pts = []
    for i,(x,u,y,v,vertical) in enumerate(strips):
        if vertical:
            y = Y(941)-d+.025
        k.box('paint',x,u,y,v,TOP-.022,TOP)
        n = round(((v-y) if vertical else (u-x))/3.2)
        for j in range(n):
            t = (j+.5)/n
            if vertical:
                pts.append(((x+u)/2,y+(v-y)*t))
            else:
                px = x+(u-x)*t
                if i==1 and px<54.3:
                    continue
                for p in ([.29,.71] if i<2 else [.5]):
                    pts.append((px,y+(v-y)*p))
    emit(k,col,'各翼 | 平顶饰面',m,PHOTO,'沿既有板底延伸','安装方式、分缝及吊顶高度',0)
    proto = bpy.data.objects['GEO-V6.3.1 顶部 | 筒灯 00']
    for i,(x,y) in enumerate(pts):
        o = proto.copy()
        col.objects.link(o)
        o.name = f'GEO-V6.6 回廊 | 筒灯 {i:02}'
        place(o,x,y,13.268)
        tag(o,PHOTO,'沿用中央回廊筒灯，排布推定','各翼灯位、型号和照度')
    obj = bpy.data.objects['GEO-V6.2 W01 门顶指示'].copy()
    col.objects.link(obj)
    obj.name = 'GEO-V6.6 北梯 | 门顶指示'
    place(obj,X(816.5),Y(550)-.095,FFL)
    tag(obj,PHOTO,'北梯双门上方可见绿光，沿用首层标志','图形及尺寸')


SHOTS = [
    ('Landing',(42.56,40.53,10.77),(43.48,47.64,10.95),23),
    ('Arcade',(45.52,45.13,10.78),(30.32,46.75,10.63),22),
    ('Stairs',(29.08,44.31,10.78),(32.01,49.25,10.74),23),
    ('Lift',(28.24,43.17,10.74),(26.47,39.65,10.53),25),
    ('Cab',(26.62,42.66,10.69),(26.62,39.26,10.39),25),
    ('West',(23.76,46.45,10.78),(14.38,47.26,10.52),21),
    ('South',(36.16,19.76,10.78),(22.78,18.24,10.47),20),
    ('East',(63.68,39.28,10.78),(62.87,27.42,10.52),20),
    ('Platform',(62.94,6.68,10.79),(62.78,10.77,10.74),19),
    ('Corner',(84,1.53,11.13),(75,10.79,11.17),29)]


def set_lift(scene,u,opening=0.):
    o = bpy.data.objects[LIFT]
    o[TRAVEL],o['开度'] = float(u),float(opening)
    o.update_tag()
    scene.frame_set(1)


def lighting(s):
    render_setup(s)
    daylight(s,False)
    s.view_settings.exposure = .32
    for o in s.objects:
        if o.type=='LIGHT' and o.data.type!='SUN':
            o.data.energy *= .28
    pts = [(26.61,41.67),(31.97,46.82),(20,46.8),(8,46.8),(59.4,45.46)]
    pts += [(x,19.08) for x in range(4,62,6)]
    pts += [(x,y) for x in (13.12,63.62) for y in range(23,44,6)]
    for x,y in pts:
        data = bpy.data.lights.new('V66 预览补光','AREA')
        data.energy,data.size = 110,3.45
        o = bpy.data.objects.new('V66 预览补光',data)
        s.collection.objects.link(o)
        o.location = world(Vector((x,y,12.96)))


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_5.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    col = sub(bpy.data.collections['V5 | 2F 中庭实景细化'],GROUP)
    m = palette()
    m.update(lift=bpy.data.materials['V6.2 | 厅门拉丝板'],wall=m['paint'],
             shell=bpy.data.materials['南立面 | 暖白氟碳铝板'])
    m.update(pane=bpy.data.materials['南立面 | 中空玻璃'],frame=bpy.data.materials['学习中心 | 窗框'])
    align_partitions(sub(col,FIXED),m)
    windows(sub(col,'V6.6 | 北廊高窗'),m)
    platform(bpy.data.collections[FACADE],m)
    lift(sub(col,'V6.6 | 二层电梯厅'),m)
    doors(sub(col,'V6.6 | 各翼门组'),m)
    circulation(sub(col,'V6.6 | 各翼饰面和灯具'),m)
    cams = {}
    for k,eye,target,lens in SHOTS:
        cam = camera(k+'66',eye,target,lens)
        cam.name = cam.data.name = 'V6.6 | '+k
        cams[k] = cam
    s.name = stem+' V6.6'
    s['版本'] = 'V6.6 | 二层回廊、门窗与内梯'
    bpy.data.texts.new('关于模型 | V6.6').write(
        '二层按 stream_68.jpg 校正东西翼门洞，补齐东南退台窗墙及两组平台门。北廊参考灵感LAB 29、33。\n'
        '梯顶正对面展示橱窗改高窗。西段分格、照明、饰面与门型按相邻开间推定。保留既有教室，无新增家具。\n'
        '整楼视图选 E02 电梯门套与厅外面板。第 1 帧调二层位置，0 为首层，1 为二层。\n'
        '两层共用一个轿厢。到层后调该层开度或播放开门演示。途中两层门均关闭。轿厢和厅门仅为视觉示意。')
    if stem=='STREAM':
        s.camera = cams['Arcade']
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_6/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_6.blend')),compress=True)
    if stem!='STREAM' or 'saveonly' in sys.argv:
        return
    lighting(s)
    s.cycles.samples = 6 if DRAFT else 40
    s.render.resolution_x,s.render.resolution_y = 1600,1000
    s.render.resolution_percentage = 45 if DRAFT else 100
    for name,cam in cams.items():
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cam
        set_lift(s,1,1 if name=='Cab' else 0)
        s.render.filepath = str((ROOT.parent/'build/v66' if DRAFT else OUT)/(name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
