"""Build STREAM V6.7 from the V6.6 pair: interiors on all four floors.

Wall finish, flooring and ceilings are generated from the detected rooms.
Classroom furniture follows the plates. Blender 5.3 background.

Options after --: gpu or cpu, draft (STREAM only, saved under build/v67), saveonly,
renderonly, only <shot> ..., STREAM or Zhonghua_Yuhua to build one file.
"""
import math
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6 import material
from stream_v6_5 import (ROOT, MODELS, DRAFT, X, Y, Kit, sub, tag, swing, trim, palette,
                         camera, world, TURN, render_setup, daylight, unwrap)
from stream_v6_6 import LIFT as LANDING_DOOR
import interior_plan as ip
from classroom_layouts import CLASSROOMS, HALLS, FOUR

OUT = ROOT/'previews/V6_7'
WORK = ROOT.parent/'build/v67'
GROUP = 'V6.7 | {}F 室内装修'
CORNER = 'V6.7 | 南立面墙角封口'
PARTS = ('补墙','墙面与地面','吊顶与灯具','教室陈设','房门')
PLATES = {1:'一层平面 zhzx_yuhua_stream.jpg',2:'二层平面 stream_68.jpg',
          3:'三层平面 stream_69.jpg',4:'四层平面 stream_70.jpg'}
LAB = 'https://www.vkhvacr.com/detail/45305.html'
ROOM = 'http://lzimg.vojs.cn/images/20228301661855601806_160.jpg'
ATRIUM = 'https://s.lingganlb.com/'
PHOTOS = {
    'ceiling':f'三菱重工雨花校区案例实验室顶面照片与文字“格栅吊顶空间如实验室等采用四向嵌顶式” {LAB}。启用报道教室照片 {ROOM}',
    'tile':f'雨花校区教室正面与后墙照片 {ROOM} {LAB}',
    'niche':f'侯博文摄，四层门凹口黄色 {ATRIUM}db/eda15e5776aab0ea502a0d5cc8f524.jpg {ATRIUM}80/3b07f0733566d70946a62d7cf38df7.jpg，二层青蓝色 {ATRIUM}af/6d9fb69e978ba05c1027287c4da432.jpg',
    'window':f'侯博文摄，二三层两组窄宽窄 {ATRIUM}f9/24071acb80e4c776c9c5d7193f9243.jpg，四层五扇 {ATRIUM}db/eda15e5776aab0ea502a0d5cc8f524.jpg',
    'corridor':f'侯博文摄，廊下钟形灯、嵌顶空调与深色风口 {ATRIUM}29/218b03b37d0e25b8d8d6a3989e80e3.jpg {ATRIUM}db/eda15e5776aab0ea502a0d5cc8f524.jpg'}
GUESS = '照片未标注房间号。本室是否采用同一做法、具体尺寸与色值待现场核对'
PLAIN = '该类房间没有实景，做法推定'
CEILING = {1:3.9,2:3.491,3:3.491,4:3.491}
WET = {1:('N1','N2','N3','N4','S1','S2')}      # plate draws a sink between each pair of benches
TILE = 1.3
TILE_IMAGE = 'V67_灰色墙砖'
ANGLE = {'E':-90,'N':0,'W':90,'S':180}
AHEAD = {'E':(1,0),'N':(0,1),'W':(-1,0),'S':(0,-1)}
# Galleries open to the atrium, where the photographs show bell lamps below the deck.
GALLERY = [(694,941,786,769),(1043,941,1145,680),(786,985,1145,938)]
RAW = ('GEO-V4','GEO-STREAM','GEO-南立面','GEO-斜挑厅','GEO-V6.5 西北角','GEO-V6.6 东西翼','GEO-V6.6 东南退台')
# Corridors and lobbies get downlights on a regular lattice inside these pixel strips.
STRIPS = [(391,609,787,556),(787,634,1043,572),(1043,634,1235,572),(548,941,585,609),(391,985,1174,941),
          (1235,941,1271,545),(1235,545,1440,516),(918,1160,1043,1001),(527,1160,653,985),(1177,1090,1440,997),
          (694,941,786,769),(1043,785,1145,680),(585,804,786,769),(391,550,787,515)]


ACCENTS = {2:'teal',4:'yellow'}


def wall_tile():
    """300 x 100 stacked tile. One image repeat covers 1.2 m square."""
    n = 1024
    rng = np.random.default_rng(67)
    y,x = np.mgrid[0:n,0:n]
    u,v = (x+.5)*4/n,(y+.5)*12/n
    tone = rng.normal(0,.010,(12,4))[v.astype(int),u.astype(int)]
    joint = (np.minimum(u%1,1-u%1)*.3<.0016)|(np.minimum(v%1,1-v%1)*.1<.0016)
    rgb = np.array([.505,.495,.500])+tone[...,None]+rng.normal(0,.004,(n,n,1))
    rgb[joint] = [.74,.74,.73]
    im = bpy.data.images.new(TILE_IMAGE,n,n,alpha=False)
    im.pixels.foreach_set(np.dstack([np.clip(rgb,0,1),np.ones((n,n))]).astype(np.float32).ravel())
    im.update()
    im.pack()
    m = material('灰色横贴墙砖',(.22,.21,.215),.34)
    m.name = 'V6.7 | 灰色横贴墙砖'
    nt = m.node_tree
    bsdf = next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = im
    tex.location = (-420,200)
    nt.links.new(tex.outputs[0],bsdf.inputs['Base Color'])
    m['依据'] = PHOTOS['tile']
    m['未核实'] = '砖规格按照片比例估为 300 × 100 毫米，色值未校色'
    return m


def tile_uv(o):
    mesh = o.data
    slot = next(i for i,q in enumerate(mesh.materials) if q.name.startswith('V6.7 | 灰色横贴墙砖'))
    uv = mesh.uv_layers[0].data
    for p in mesh.polygons:
        if p.material_index!=slot:
            continue
        for i in p.loop_indices:
            c = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = ((c.y if abs(p.normal.x)>.5 else c.x)/1.2,(c.y if abs(p.normal.z)>.5 else c.z)/1.2)


def stand(o,x,y,z,angle=0):
    o.location = world(Vector((x,y,z)))
    o.rotation_euler.z = math.radians(angle-15)


class Floor:
    def __init__(self,number,mats,protos,corner):
        self.n,self.m,self.p,self.corner = number,mats,protos,corner
        self.src = PLATES[number]
        if number==2:
            self.reopen()
        ip.redraw(number)
        self.plan = ip.Plan(number,ip.gather(number),ip.slabs(number))
        self.carve()
        bpy.context.view_layer.update()
        self.dep = ip.Scan(number)
        self.ffl = self.plan.ffl
        parent = bpy.data.collections[f'V5 | {number}F 中庭实景细化']
        self.root = sub(parent,GROUP.format(number))
        self.col = {k:sub(self.root,f'V6.7 | {number}F {k}') for k in PARTS}
        self.gaps = list(self.plan.doorways())
        self.classify()
        self.scan()

    def reopen(self):
        """Strip the two earlier sample rooms back to the shell. Their flat tiled
        ceiling and oak wall contradict the campus photographs."""
        for o in list(bpy.context.scene.objects):
            n = o.name
            if n.startswith(('GEO-V6.5 北侧教室 | 分格吊顶','GEO-V6.5 北侧教室 | 悬吊线灯','GEO-V6.5 北侧教室 | 顶面风口',
                             'GEO-V6.5 北侧教室 | 墙面','GEO-V6.3.2 教学墙','GEO-V6.3.1 教室 | 吊顶')):
                bpy.data.objects.remove(o,do_unlink=True)
            elif n.startswith(('GEO-V6.3.1 顶部 | 喷淋头','GEO-V6.3.1 顶部 | 感烟探测器')):
                p = ip.local(o.matrix_world.translation)
                if p.y>48.3 and p.x>39.2:
                    bpy.data.objects.remove(o,do_unlink=True)
        skin = bpy.data.objects['GEO-V6.3 北廊 | 展示橱窗与墙脚']
        ip.drop(skin,lambda lo,hi:lo[0]>X(918)+.09 and hi[0]<X(1043)-.09 and lo[1]>Y(572)+.09 and hi[0]-lo[0]<.2 and hi[1]-lo[1]>5)
        ip.drop(skin,lambda lo,hi:lo[0]>X(918) and hi[0]<X(1043) and lo[1]>Y(572)+.09 and hi[1]-lo[1]<.03)
        skin['V6.7'] = '室内一侧的墙面与踢脚已拆，改按校区教室照片铺灰砖墙裙'
        o = bpy.data.objects['GEO-V6.5 北侧教室 | 北窗、窗台与窗头']
        z = ip.BASE[1]
        assert len(ip.drop(o,lambda lo,hi:hi[2]<z+.13 and hi[1]<59.1))==2
        # Skirting on the room side would stand proud of the new tile.
        for o in bpy.context.scene.objects:
            if o.name.startswith(('GEO-V6.5 北廊','GEO-V6.6 北廊')) and o.name.endswith('窗下墙与过梁'):
                y = max(ip.local(o.matrix_world@v.co).y for v in o.data.vertices)
                assert len(ip.drop(o,lambda lo,hi:hi[2]-lo[2]<.12 and hi[1]>y-.001))==1,o.name
        # Existing board was packed out over the oak panels.
        for o in bpy.data.collections['组合白板 | LOD0'].objects:
            if not o.parent:
                o.location += TURN@Vector((.144-.1075,0,0))

    def carve(self):
        """Cut the clerestory openings out of the saved walls and their V6.6 finish."""
        for s in self.plan.gone:
            o = bpy.data.objects[s.name]
            n = len(ip.drop(o,lambda lo,hi:all(abs(lo[i]-s.lo[i])<.002 and abs(hi[i]-s.hi[i])<.002 for i in range(3))))
            assert n==1,(self.n,s,n)
        self.patch = []
        if self.n!=2:
            return
        o = bpy.data.objects['GEO-V6.6 各翼 | 墙面、深色踢脚与顶缝']
        z = self.plan.ffl
        for spec in ip.WINDOWS[2]:
            l,b,r,t = ip.window_rect(*spec)
            ax = 0 if spec[0]=='H' else 1
            a,e = (l,r) if ax==0 else (b,t)
            def over(lo,hi):
                mid = ((lo[1-ax]+hi[1-ax])/2-((b+t)/2 if ax==0 else (l+r)/2))
                return abs(mid)<.11 and lo[ax]<a+.01 and hi[ax]>e-.01 and lo[2]<z+2 and hi[2]>z+2.9
            for lo,hi in ip.drop(o,over):
                for u,v,p,q in ((lo[ax],a,lo[2],hi[2]),(e,hi[ax],lo[2],hi[2]),(a,e,lo[2],z+ip.SILL),(a,e,z+ip.HEAD,hi[2])):
                    if v-u>.002:
                        n,m = list(lo),list(hi)
                        n[ax],m[ax],n[2],m[2] = u,v,p,q
                        self.patch.append((n,m))
        o['V6.7'] = '按平面符号与实景开走廊高窗，窗洞处饰面重排'

    def scan(self):
        """Every query of the saved scene, before any object is added."""
        plan = self.plan
        self.floor_bare,self.soffit_bare = self.slab_mask(False),self.slab_mask(True)
        self.runs,self.hits = {},[]
        def tone(x,y,ax):
            return ip.accent(self.n,x,y,ax)
        for room,(kind,*_) in self.kind.items():
            self.runs[room] = list(ip.faces(plan,room,self.bare_wall(room),self.head(room),
                                            tone if room==self.hall else (lambda *a:False)))
        for ax,(l,b,r,t),lo,hi in self.gaps:
            x,y = (l+r)/2,(b+t)/2
            lift = .48 if abs(x-X(1307))<.02 and Y(619)<y<Y(590) else 0.
            d = (0,1,0) if ax=='H' else (1,0,0)
            name,_ = ip.cast(self.dep,(x-d[0]*.4+d[1]*.15,y-d[1]*.4+d[0]*.15,self.ffl+1.07+lift),d,.8)
            self.hits.append((name,lift))

    def head(self,room):
        # Baffles leave the void visible, so classroom paint continues up to the slab.
        kind = self.kind[room][0]
        top = self.plan.z1-self.ffl
        return CEILING[self.n] if kind=='room' else top-(.022 if self.n<4 else 0)

    def classify(self):
        plan = self.plan
        has = {k for _,_,a,b in self.gaps for k in (a,b)}
        self.hall = max(plan.rooms,key=lambda k:plan.rooms[k][0])
        self.kind = {}
        cores = [(X((a+c)/2),Y((b+d)/2)) for a,b,c,d in
                 ((423,880,479,937),(1351,943,1408,994),(790,445,842,501),(1180,445,1233,501))]
        for k,(area,box) in plan.rooms.items():
            if k==self.hall:
                self.kind[k] = ('corridor','公共走廊',None)
            elif any(box[0]<x<box[2] and box[1]<y<box[3] for x,y in cores):
                self.kind[k] = ('stair','楼梯间',None)
            elif k in has and area>9 and not (X(728)<box[0] and box[2]<X(775) and box[1]>Y(722)):
                self.kind[k] = ('room','',None)
        for group,kind in ((CLASSROOMS,'class'),(HALLS,'tier')):
            for spec in group[self.n]:
                k = plan.at(X(spec[1][0]),Y(spec[1][1]))
                assert self.kind.get(k,('',))[0]=='room',(self.n,spec[0],self.kind.get(k))
                self.kind[k] = (kind,spec[0],spec)
        wet = [plan.at(X(x),Y(y)) for x,y in ((860,460),(880,530),(1325,860),(1390,860),(1370,925))]
        i = 0
        for k,v in self.kind.items():
            if v[0] in ('room','stair'):
                i += 1
                name = '楼梯间' if v[0]=='stair' else '卫生间' if k in wet else '辅助房间'
                self.kind[k] = (v[0],f'{name} {i:02}',None)

    def emit(self,k,part,label,confidence='按平面定位，做法推定',unknown=GUESS,bevel=0,mats=None,photo=None):
        if not k.verts:
            return None
        o = k.make(self.col[part],label,mats or self.m,bevel=bevel)
        o.name = o.data.name = f'GEO-V6.7 {self.n}F {label}'
        stand(o,0,0,self.ffl)
        tag(o,self.src+('。'+PHOTOS[photo] if photo else ''),confidence,unknown)
        return o

    # -- existing state --------------------------------------------------
    def bare_wall(self,room):
        raw = RAW+(() if room==self.hall else ('GEO-V6.2 W01','GEO-V6.5 北廊 686 | 窗下墙','GEO-V6.6 北廊','GEO-V6.3 北廊 | 展示橱窗','GEO-白板'))
        def test(p,ax,side,z):
            d = [0,0,0]
            d[ax] = -side
            start = [p[0],p[1],z]
            start[ax] += side*.12
            name,q = ip.cast(self.dep,start,d,.16)
            # A finish always stands at least 3 mm proud. Anything flush is still the rough wall.
            flush = room!=self.hall and q is not None and abs(q[ax]-p[ax])<.0015
            return not name or name.startswith(raw) or flush
        return test

    def slab_mask(self,up):
        """Cells whose floor or soffit is still the white slab."""
        plan = self.plan
        out = plan.lab>0
        if up:
            self.under = np.full(out.shape,plan.z1-self.ffl)
        for i,j in zip(*out.nonzero()):
            k = plan.lab[i,j]
            if k not in self.kind:
                out[i,j] = False
                continue
            x,y = plan.cx[i],plan.cy[j]
            if up:
                if self.kind[k][0]=='room':
                    continue
                name,q = ip.cast(self.dep,(x,y,plan.z1-.5),(0,0,1),8)
                if self.n<4 and self.kind[k][0] in ('class','tier'):
                    # South and north-west rooms pass below a lower terrace slab.
                    out[i,j] = name.startswith(RAW) and q.z<plan.z1+.02
                    if out[i,j]:
                        self.under[i,j] = round(q.z-self.ffl,3)
                elif self.n==4:
                    out[i,j] = '天窗' not in name and '回廊顶面' not in name
                else:
                    out[i,j] = name.startswith(f'GEO-V4 {self.n+1}F | 主楼板') and abs(q.z-plan.z1)<.02
                    if self.n==1 and X(786)<x<X(1043) and 16.7<y<46.34:
                        out[i,j] = False   # V6.3.2 lamps and grilles sit on this soffit
            else:
                name,q = ip.cast(self.dep,(x,y,plan.z0+.25),(0,0,-1),.3)
                out[i,j] = (name.startswith(('GEO-V4','GEO-STREAM','GEO-南立面')) and '梯体量' not in name
                            and abs(q.z-plan.z0)<.012)
        return out

    # -- surfaces --------------------------------------------------------
    def walls(self,room):
        kind,label,_ = self.kind[room]
        plan,k = self.plan,Kit()
        public = kind in ('corridor','stair')
        head = self.head(room)
        if public:
            layers = [('base',.016,0,.102),('gap',.005,.102,.11),('paint',.003,.11,None)]
        elif kind in ('class','tier') or '卫生间' in label:
            layers = [('tiles',.012,0,TILE),('paint',.009,TILE,None)]
        else:
            layers = [('base',.018,0,.101),('gap',.006,.101,.108),('paint',.009,.108,None)]
        full = []
        for ax,side,w,a,b,ids,level,start,stop,mark in self.runs[room]:
            tint = ACCENTS.get(self.n,'paint') if mark else 'paint'
            spans,first = [],ids[0]
            for u,v in zip(ids,ids[1:]+(None,)):
                if v!=u+1:
                    spans.append((float(plan.zs[first])-self.ffl,min(head,float(plan.zs[u+1])-self.ffl)))
                    first = v
            def strip(mat,t,l,r,z,h):
                # Outside corners: the runs along X carry the corner post.
                if ax==1:
                    l -= t if start=='out' else 0
                    r += t if stop=='out' else 0
                if r-l<.0015 or h-z<.0015:
                    return
                p,q = sorted((w,w+side*t))
                k.box(mat,*((l,r,p,q) if ax==1 else (p,q,l,r)),z,h)
            for z,h in spans:
                if h<=level+.002:
                    continue
                if z<=level+.03:
                    l = a+(.045 if start=='door' else 0)
                    r = b-(.045 if stop=='door' else 0)
                    for mat,t,u,v in layers:
                        strip(tint if mat=='paint' else mat,t,l,r,u+level,min(h,v+level) if v else h)
                    full.append((ax,side,w,a,b,h))
                else:
                    l,r = a,b
                    if 'jamb' in (start,stop):
                        z += .037
                        l -= .045 if start=='jamb' else 0
                        r += .045 if stop=='jamb' else 0
                    strip(tint,layers[-1][1],l,r,z,h)
                if h>head-.01 and kind=='room':
                    strip('white',.030,a,b,head-.006,head)
        self.sills(k,full)
        if self.n==2 and label=='N3':
            k.box('tiles',X(658)+ip.D,29.015,59.066,59.078,0,.772)
        if room==self.hall and self.n==2:
            self.teal(k)
        if self.n==3 and label=='S1':
            self.slant(k,head)
        photo = 'tile' if layers[0][0]=='tiles' else 'niche' if room==self.hall and ip.ACCENT[self.n] else None
        o = self.emit(k,'墙面与地面',f'{label} | 墙面与墙裙' if photo=='tile' else f'{label} | 墙面与踢脚',photo=photo,
                      confidence='做法按同校实景，本室未直接拍到' if photo else '按平面定位，做法推定')
        if o and photo=='tile':
            tile_uv(o)

    def slant(self,k,head):
        # The folded red hall cuts the south-east corner, as drawn. Line its rough back.
        a,b = Vector((8.86,.96,0)),Vector((10.01,3.06,0))
        d = (b-a).normalized()
        n = Vector((d.y,-d.x,0))*.012
        for mat,z,h,t in (('tiles',0,TILE,1.),('paint',TILE,head,.75)):
            ring = [a,a+n,b+n,b] if t==1. else [a+n*.25,a+n,b+n,b+n*.25]
            ring = [Vector((p.x,p.y,z)) for p in ring]
            k.solid(ring,[p+Vector((0,0,h-z)) for p in ring],d)
            k.ids.extend([mat]*6)

    def teal(self,k):
        # Photo 29: the recess west of the north stair. V6.6 already painted the wall behind.
        y = Y(549)-ip.D
        for l,r,z in ((X(761)+ip.D,X(766)-.045,.11),(X(780)+.045,X(787),.11),(X(766)-.045,X(780)+.045,2.405)):
            k.box('teal',l,r,y-.0045,y-.003,z,4.105)

    def sills(self,k,full):
        # Stone board from the glass to 30 mm past the plaster. Gable frames already project.
        plan = self.plan
        for ax,side,w,a,b,h in full:
            if ax==0 or not .4<h<1.35:
                continue
            z = plan.layer(h+.25)
            i = int(plan.xs.searchsorted((a+b)/2)-1)
            for n in range(1,40):
                j = int(plan.ys.searchsorted(w-side*n*.01)-1)
                if plan.clear[i,j,z]:
                    p,q = sorted((w-side*(n*.01-.005),w+side*.039))
                    k.box('tile',a,b,p,q,h,h+.03)
                    break

    def floors(self,room,bare):
        kind,label,_ = self.kind[room]
        plan = self.plan
        mask = bare&(plan.lab==room)
        k,mat = Kit(),'field' if kind in ('corridor','stair') else 'tile'
        for h in sorted({float(v) for v in plan.level[mask].round(3)}):
            part = mask&(abs(plan.level-h)<.001)
            for l,b,r,t in plan.rects(part):
                if min(r-l,t-b)<.002:
                    continue
                if mat=='field':
                    k.box('field',l,r,b,t,-.012,h)
                    continue
                k.box('tile',l,r,b,t,-.012,h)
                if h>.01 and kind=='tier':
                    for c,d,e,g,v in ip.tiers(self.n):
                        if abs(v-h)>.001 or l<c-.01 or r>e+.01:
                            continue
                        if label[0]=='E' and abs(b-d)<.002:
                            k.box('edge',l,r,b-.002,b+.035,h-.02,h+.002)
                        if label[0]=='W' and abs(t-g)<.002:
                            k.box('edge',l,r,t-.035,t+.002,h-.02,h+.002)
        o = self.emit(k,'墙面与地面',f'{label} | 地面')
        if o and mat=='field':
            unwrap(o,'field')

    def ceiling(self,room,bare):
        kind,label,_ = self.kind[room]
        plan,k = self.plan,Kit()
        here = plan.lab==room
        top = plan.z1-self.ffl
        z = (top,top+.022) if self.n==4 else (top-.022,top)
        if kind!='room':
            # Corridor soffits show broad white panels with hairline joints. Classrooms keep the slab painted.
            step = (2.4,1.2) if kind=='corridor' else (99,99)
            levels = {float(v) for v in self.under[here&bare]} if kind in ('class','tier') and self.n<4 else {top}
            for u in levels:
                if u==top and len(levels)==1:
                    break
                for l,b,r,t in plan.rects(here&bare&(abs(self.under-u)<.0006)):
                    if min(r-l,t-b)>.002:
                        k.box('paint',l,r,b,t,u-.022,u)
            for l,b,r,t in plan.rects(here&bare) if levels=={top} else ():
                if min(r-l,t-b)<.002:
                    continue
                k.box('paint',l,r,b,t,*((z[0]+.004,z[1]) if kind=='corridor' else z))
                if kind!='corridor':
                    continue
                for i in range(math.floor(l/step[0]+1e-6),math.ceil(r/step[0]-1e-6)):
                    for j in range(math.floor(b/step[1]+1e-6),math.ceil(t/step[1]-1e-6)):
                        x0,x1 = max(l,i*step[0]+.002),min(r,(i+1)*step[0]-.002)
                        y0,y1 = max(b,j*step[1]+.002),min(t,(j+1)*step[1]-.002)
                        if x1-x0>.004 and y1-y0>.004:
                            k.box('white',x0,x1,y0,y1,z[0],z[0]+.004)
            self.emit(k,'吊顶与灯具',f'{label} | 板底饰面',photo='corridor' if kind=='corridor' else None)
            if kind in ('class','tier'):
                self.baffles(room)
            return
        head = CEILING[self.n]
        z = plan.layer(head+.03)
        mask = here&~plan.solid[:,:,z]&~plan.clear[:,:,z]
        box = plan.rooms[room][1]
        nx,ny = (max(1,round((box[i+2]-box[i])/.96)) for i in (0,1))
        px,py = (box[2]-box[0])/nx,(box[3]-box[1])/ny
        for l,b,r,t in plan.rects(mask):
            if min(r-l,t-b)<.002:
                continue
            k.box('joint',l,r,b,t,head+.018,head+.05)
            for i in range(nx):
                for j in range(ny):
                    x0,x1 = max(l,box[0]+i*px+(.003 if i else 0)),min(r,box[0]+(i+1)*px-(.003 if i+1<nx else 0))
                    y0,y1 = max(b,box[1]+j*py+(.003 if j else 0)),min(t,box[1]+(j+1)*py-(.003 if j+1<ny else 0))
                    if x1-x0>.002 and y1-y0>.002:
                        k.box('paint',x0,x1,y0,y1,head,head+.018)
        self.window_heads(k,room,head)
        self.emit(k,'吊顶与灯具',f'{label} | 分格吊顶')

    def baffles(self,room):
        """White blade ceiling running towards the board, on black carriers."""
        kind,label,spec = self.kind[room]
        plan,k = self.plan,Kit()
        head = CEILING[self.n]
        z = plan.layer(head+.06)
        mask = (plan.lab==room)&~plan.solid[:,:,z]&~plan.clear[:,:,z]
        box = plan.rooms[room][1]
        along = 0 if spec[2] in 'EW' else 1
        axes = (plan.cx,plan.cy),(plan.xs,plan.ys)
        def lines(ax,pitch,half,mat,z0,z1,edge):
            lo,hi = box[1-ax],box[3-ax]
            n = max(1,round((hi-lo)/pitch))
            for i in range(n):
                c = lo+(hi-lo)*(i+.5)/n
                j = int(axes[1][1-ax].searchsorted(c)-1)
                row = mask[:,j] if ax==0 else mask[j,:]
                e = axes[1][ax]
                i0 = 0
                while i0<len(row):
                    if not row[i0]:
                        i0 += 1
                        continue
                    i1 = i0
                    while i1+1<len(row) and row[i1+1]:
                        i1 += 1
                    a,b = float(e[i0])+edge,float(e[i1+1])-edge
                    if b-a>.15:
                        k.box(mat,*((a,b,c-half,c+half) if ax==0 else (c-half,c+half,a,b)),z0,z1)
                    i0 = i1+1
        lines(along,.25,.025,'white',head,head+.12,.012)
        lines(1-along,1.2,.019,'dark',head+.12,head+.145,.03)
        self.emit(k,'吊顶与灯具',f'{label} | 白色格栅吊顶',photo='ceiling',confidence='形式按同校实景，间距按墙砖比例估算',
                  unknown='照片未标注房间号。片高、片距与标高未实测')

    def window_heads(self,k,room,head):
        # Close the void between the suspended ceiling and any taller glazing.
        plan = self.plan
        z,top = plan.layer(head+.1),plan.z1-self.ffl
        solid,clear = plan.solid[:,:,z],plan.clear[:,:,z]
        here = (plan.lab==room)&~solid&~clear
        glazed = ~solid&(clear|(plan.lab==-2))
        for ax in (0,1):
            A,B = (here.T,glazed.T) if ax==0 else (here,glazed)
            along,cross = (plan.ys,plan.xs) if ax==0 else (plan.xs,plan.ys)
            for side in (1,-1):
                for j in range(1,A.shape[1]-1):
                    i = 0
                    while i<A.shape[0]:
                        if not (A[i,j] and B[i,j-side]):
                            i += 1
                            continue
                        e = i
                        while e+1<A.shape[0] and A[e+1,j] and B[e+1,j-side]:
                            e += 1
                        w = float(cross[j] if side>0 else cross[j+1])
                        p,r = sorted((w,w+side*.06))
                        if along[e+1]-along[i]>.003:
                            k.box('paint',*((along[i],along[e+1],p,r) if ax==1 else (p,r,along[i],along[e+1])),head-.03,top)
                        i = e+1

    # -- fixtures --------------------------------------------------------
    def inside(self,room,x,y,dx,dy):
        return all(self.plan.at(x+i*dx,y+j*dy)==room for i in (-1,0,1) for j in (-1,0,1))

    def fixture(self,key,label,x,y,z,angle,photo=None):
        o = self.p[key].copy()
        self.col['吊顶与灯具'].objects.link(o)
        o.name = f'SM_V67_{self.n}F_{label}'
        stand(o,x,y,z,angle)
        tag(o,self.src+('。'+PHOTOS[photo] if photo else ''),'器具形式按实景，排布推定' if photo else '排布推定','灯位、型号、照度与风口数量')

    def lights(self,room):
        kind,label,spec = self.kind[room]
        if kind in ('corridor','stair'):
            return
        area,(l,b,r,t) = self.plan.rooms[room]
        z,i = self.ffl+CEILING[self.n],0
        if kind=='room':
            n,m = max(1,round((r-l)/2.6)),max(1,round((t-b)/2.6))
            for a in range(n):
                for c in range(m):
                    x,y = l+(r-l)*(a+.5)/n,b+(t-b)*(c+.5)/m
                    if self.inside(room,x,y,.33,.33):
                        i += 1
                        self.fixture('panel',f'{label}_平板灯_{i:02}',x,y,z,0)
            return
        # Long panels point at the board, three lines across, as photographed.
        turn = spec[2] in 'NS'
        u,v = (t-b,r-l) if turn else (r-l,t-b)
        n,m = max(2,round(u/2.6)),max(3,round(v/2.9))
        def place(p,q):
            return (l+q,b+p) if turn else (l+p,b+q)
        for a in range(n):
            for c in range(m):
                x,y = place(u*(a+.5)/n,v*(c+.5)/m)
                if self.inside(room,x,y,*((.17,.63) if turn else (.63,.17))):
                    i += 1
                    self.fixture('lamp',f'{label}_长条灯_{i:02}',x,y,z,0 if turn else 90,'ceiling')
        for a in ((1,n-1) if n>2 else (1,)):
            x,y = place(u*a/n,v*(1/m if a==1 else 1-1/m))
            if self.inside(room,x,y,.5,.5):
                i += 1
                self.fixture('cassette',f'{label}_嵌顶空调_{i:02}',x,y,z,0,'ceiling')

    def corridor_fittings(self):
        plan = self.plan
        z = plan.z1-(.022 if self.n<4 else 0)
        pts,units = [],[]
        def free(x,y,r):
            p,q = int(plan.xs.searchsorted(x)-1),int(plan.ys.searchsorted(y)-1)
            return self.inside(self.hall,x,y,r,r) and (self.soffit_bare[p,q] or self.n in (2,4) and self.over(x,y))
        def lattice(strips,px,py):
            for a,b,c,d in strips:
                l,r,f,t = X(a),X(c),Y(b),Y(d)
                n,m = max(1,round((r-l)/px)),max(1,round((t-f)/py))
                for u in range(n):
                    for v in range(m):
                        yield l+(r-l)*(u+.5)/n,f+(t-f)*(v+.5)/m
        if self.n>2:
            for x,y in lattice(GALLERY,4.2,3.4):
                if free(x,y,.3):
                    if all((x-p)**2+(y-q)**2>6 for p,q in pts):
                        pts.append((x,y))
            for i,(x,y) in enumerate(pts,1):
                self.fixture('bell',f'回廊_钟形灯_{i:02}',x,y,z,0,'corridor')
        for x,y in lattice(STRIPS,8.4,6.):
            if free(x,y,.95) and all((x-p)**2+(y-q)**2>30 for p,q in units):
                if all(abs(x-p)>.8 or abs(y-q)>.8 for p,q in pts):
                    units.append((x,y))
        for i,(x,y) in enumerate(units,1):
            self.fixture('cassette' if i%2 else 'grille',f'走廊_{"嵌顶空调" if i%2 else "深色风口"}_{i:02}',x,y,z,0,'corridor')
        if self.n==2:
            return
        spots = []
        for x,y in lattice(STRIPS,3.2,3.2):
            if free(x,y,.3) and all((x-p)**2+(y-q)**2>1. for p,q in pts+units) and all((x-p)**2+(y-q)**2>4 for p,q in spots):
                spots.append((x,y))
        for i,(x,y) in enumerate(spots,1):
            self.fixture('down',f'走廊_小筒灯_{i:03}',x,y,z,0,'corridor')

    def over(self,x,y):
        # Second-floor plates and the fourth-floor lid already finish these soffits.
        return any(l<x<r and b<y<t for l,b,r,t in self.lids)

    # -- furniture -------------------------------------------------------
    def board_wall(self,room,facing,centre,need=5.5):
        fx,fy = AHEAD[facing]
        ax,side = (1,-fy) if fy else (0,-fx)
        plan = self.plan
        need_ids = set(range(plan.layer(.3),plan.layer(2.3)+1))
        runs = []
        for a,s,w,u,v,ids,*_ in ip.faces(plan,room,lambda *q:True,2.6):
            if a!=ax or s!=side or not need_ids<=set(ids):
                continue
            if runs and abs(runs[-1][0]-w)<1e-6 and abs(runs[-1][2]-u)<1e-6:
                runs[-1][2] = v
            else:
                runs.append([w,u,v])
        runs = [r for r in runs if r[2]-r[1]>need]
        if not runs:
            # A column or gable window interrupts the wall: stand clear of the column face.
            l,b,r,t = self.plan.rooms[room][1]
            return {'E':r,'W':l,'N':t,'S':b}[facing]-(fx+fy)*.56,centre
        def fit(r):
            return min(max(centre,r[1]+need/2),r[2]-need/2)
        best = min(runs,key=lambda r:round(abs(fit(r)-centre),2))
        return best[0],fit(best)

    def teaching(self,room,label,facing,centre):
        fx,fy = AHEAD[facing]
        found = self.board_wall(room,facing,centre)
        if not found:
            print('NO BOARD WALL',self.n,label,flush=True)
            return
        w,c = found
        col = sub(self.col['教室陈设'],f'V6.7 | {self.n}F {label} 教学设备')
        for key,off,z in (('board',.0125,1.),('desk',1.46,0.)):
            x,y = (w-fx*off,c) if fx else (c,w-fy*off)
            root,new = self.p[key],{}
            for old in [root]+list(root.children_recursive):
                o = old.copy()
                col.objects.link(o)
                o.name = f'SM_V67_{self.n}F_{label}_'+re.sub(r'^GEO-|\.\d{3}$','',old.name)
                new[old] = o
                if old is not root:
                    o.parent = new[old.parent]
                    o.matrix_parent_inverse = old.matrix_parent_inverse.copy()
                tag(o,self.src+'。教室资产 Classroom_Assets.blend','教学方向按图，设备沿用校区样式',
                    '安装高度、型号与具体房间用途')
            stand(new[root],x,y,self.ffl+z,ANGLE[facing])
        for i in (-1,0,1):
            x,y = (w-fx*.85,c+i*1.62) if fx else (c+i*1.62,w-fy*.85)
            if self.inside(room,x,y,.05,.05):
                self.fixture('reflector',f'{label}_黑板灯_{i+2}',x,y,self.ffl+CEILING[self.n],ANGLE[facing],'tile')

    def level(self,x,y):
        plan = self.plan
        return round(float(plan.level[plan.xs.searchsorted(x)-1,plan.ys.searchsorted(y)-1]),3)

    def seating(self,room):
        kind,label,(_,_,facing,rows,banks,pitch,centre) = self.kind[room]
        if self.n==2 and label=='N4':
            return 48          # furnished in V6.3.2, desks and board kept
        fx,fy = AHEAD[facing]
        self.teaching(room,label,facing,Y(centre) if fx else X(centre))
        if not rows:
            return 0
        plan,count,keep = self.plan,0,[]
        for ax,(l,b,r,t),lo,hi in self.gaps:
            if room in (lo,hi):
                keep.append((l-.05,b-1.,r+.05,t+1.) if ax=='H' else (l-1.,b-.05,r+1.,t+.05))
        if not any(plan.at(X(r),Y(m)) ==room if fx else plan.at(X(m),Y(r))==room for r in rows for m,_ in banks):
            return 0
        col = sub(self.col['教室陈设'],f'V6.7 | {self.n}F {label} 座席')
        lab = label in WET.get(self.n,())
        bench = kind=='class' and pitch==FOUR and banks[0][1]==4
        # Benches seat two. A sink separates the pair where the plate draws one.
        if bench:
            depth,half = (.3,0,-.3,-.55,-.72),.58
            units = [(o,'bench','实验台') for o in ((-.78,.78) if lab else (-.605,.605))]
        elif kind=='class':
            depth,half = (.2,0,-.2,-.45,-.68),.27
        else:
            depth,half = (.25,0,-.3),.27
        def put(key,name,x,y,z,n,photo=None):
            o = self.p[key].copy()
            col.objects.link(o)
            o.name = f'SM_V67_{self.n}F_{label}_{name}_{n:03}'
            stand(o,x,y,z,ANGLE[facing])
            tag(o,self.src+('。'+PHOTOS[photo] if photo else ''),'位置按图。课椅为校区实物款' if key=='chair' else '位置按图，样式推定',
                '照片未标注房间号' if photo else '现状用途、款式与尺寸')
        for row in rows:
            for mid,n in banks:
                spots = units if bench else [((i-(n-1)/2)*pitch,'table' if kind=='class' else 'seat','课桌' if kind=='class' else '联排椅') for i in range(n)]
                placed = 0
                for off,key,name in spots:
                    x,y = (X(row),Y(mid)+off) if fx else (X(mid)+off,Y(row))
                    foot = [(x+fx*f+fy*s,y+fy*f+fx*s) for f in depth for s in (-half,0,half)]
                    if any(plan.at(*p)!=room for p in foot):
                        continue
                    if any(l<p<r and b<q<t for p,q in foot for l,b,r,t in keep):
                        continue
                    heights = {self.level(*p) for p in foot}
                    if len(heights)>1:
                        # Slide a seat until it stands wholly on its own step.
                        own,moved = self.level(x,y),None
                        for d in sorted((sg*k*.02 for k in range(1,30) for sg in (-1,1)),key=abs):
                            if {self.level(u+fx*d,v+fy*d) for u,v in foot}=={own}:
                                moved = d
                                break
                        if moved is None:
                            continue
                        x,y,heights = x+fx*moved,y+fy*moved,{own}
                    z = self.ffl+max(heights)
                    placed += 1
                    if bench:
                        put('bench',name,x,y,z,count//2+1)
                        for sg in (-1,1):
                            count += 1
                            put('chair','课椅',x-fx*.52+fy*sg*.3,y-fy*.52+fx*sg*.3,z,count,'tile')
                    else:
                        count += 1
                        put(key,name,x,y,z,count)
                        if kind=='class':
                            put('chair','课椅',x-fx*.45,y-fy*.45,z,count,'tile')
                if lab and placed==2:
                    x,y = (X(row),Y(mid)) if fx else (X(mid),Y(row))
                    put('sink','水槽柜',x,y,self.ffl,count)
                    self.fixture('arm',f'{label}_万向抽气罩_{count:03}',x,y,self.ffl+CEILING[self.n],ANGLE[facing],'ceiling')
        return count

    # -- doors -----------------------------------------------------------
    def doors(self):
        plan,out = self.plan,[]
        def kind(k):
            return self.kind.get(k,('',))[0]
        teach = ('class','tier')
        for i,(ax,(l,b,r,t),lo,hi) in enumerate(self.gaps,1):
            c = Vector(((l+r)/2,(b+t)/2,0))
            width = r-l if ax=='H' else t-b
            name,lift = self.hits[i-1]
            if re.search(r'[DSE]\d\d|门扇|门套',name):
                continue
            if abs(c.x-X(749.5))<.05 and abs(c.y-Y(679))<.05:
                self.landing()
                continue
            # Local +Y is the way the leaves swing: classrooms open to the corridor,
            # stairs and service rooms open inwards.
            if '大阶梯' in name or kind(lo) in teach or kind(hi)=='stair':
                side = 1
            elif kind(hi) in teach or kind(lo)=='stair':
                side = -1
            elif lo==self.hall or hi==self.hall:
                side = 1 if lo==self.hall else -1
            else:
                side = -1 if plan.rooms.get(lo,(0,))[0]>plan.rooms.get(hi,(0,))[0] else 1
            paired = kind(lo) in teach or kind(hi) in teach or width>1.2
            turn = {('H',1):0,('H',-1):180,('V',1):-90,('V',-1):90}
            angle = turn[ax,side]
            mirror = False
            if not self.swings(c,angle,width,paired,lift):
                # Try the other side, then hinges on the other jamb.
                for other,flip in ((-side,False),(side,True),(-side,True)):
                    if not (paired and flip) and self.swings(c,turn[ax,other],width,paired,lift,flip):
                        angle,mirror = turn[ax,other],flip
                        break
                else:
                    print('TIGHT DOOR',self.n,i,ax,round(c.x,2),round(c.y,2),round(width,2),flush=True)
            leaves = [(c,width,'D05' if paired else 'D06' if mirror else 'D77')]
            if width>2:
                # Opening to the glazed south-west hall on the third floor.
                w = (width-.1)/2
                leaves = [(c+Vector((s*(w+.1)/2,0,0)),w,'S31') for s in (-1,1)]
                angle,lift = 0,.019      # swing clear of the red frame, level with the hall floor
                k = Kit()
                k.box('al',c.x-.05,c.x+.05,c.y-.095,c.y+.095,-.012,2.367)
                self.emit(k,'房门','斜挑厅门 | 中柱',bevel=.001)
                # The hall floor was left as the bare red soffit panel, 13 mm above this level.
                k = Kit()
                ring = [Vector((x,y,.013)) for x,y in ((8.95,-.15),(21.2,-5.85),(25.85,4.42),(11.2,4.42))]
                k.solid(ring,[p+Vector((0,0,.003)) for p in ring],Vector((1,0,0)))
                k.ids.extend(['field']*6)
                unwrap(self.emit(k,'墙面与地面','斜挑厅 | 地面'),'field')
            for j,(p,w,preset) in enumerate(leaves):
                key = f'D{self.n}{i:02}'+('AB'[j] if len(leaves)>1 else '')
                self.door(sub(self.col['房门'],'V6.7 | '+key),key,p,w,preset,angle,lift)
                out.append(key)
        return out

    def swings(self,c,angle,w,pair,lift,flip=False):
        """Sample the sector each leaf sweeps against walls, stairs and neighbouring casings."""
        plan,a = self.plan,math.radians(angle)
        ux,uy = Vector((math.cos(a),math.sin(a),0)),Vector((-math.sin(a),math.cos(a),0))
        reach = (w/2-.055) if pair else w-.109
        z = plan.layer(1.1)
        for sign in ((1,-1) if pair else (-1,) if flip else (1,)):
            hinge = c-ux*sign*(w/2-.052)+uy*.09
            for step in range(1,10):
                t = math.radians(step*10)
                along = ux*sign*math.cos(t)+uy*math.sin(t)
                across = Vector((-along.y,along.x,0))
                for r in (.35*reach,.6*reach,.8*reach,reach+.02):
                    for off in (-.07,.0,.07):
                        p = hinge+along*r+across*off
                        if (p-c).dot(uy)<.11:
                            continue
                        i,j = int(plan.xs.searchsorted(p.x)-1),int(plan.ys.searchsorted(p.y)-1)
                        if plan.solid[i,j,z] or plan.clear[i,j,z]:
                            return False
                        name,_ = ip.cast(self.dep,(p.x,p.y,self.ffl+lift+.03),(0,0,1),2.28)
                        if name and not name.startswith('SM_'):
                            return False
                        for ax,(l,b,r1,t1),*_ in self.gaps:
                            if abs((l+r1)/2-c.x)+abs((b+t1)/2-c.y)<.01:
                                continue
                            if l-.15<p.x<r1+.15 and b-.15<p.y<t1+.15:
                                return False
        return True

    def door(self,col,key,p,w,preset,angle,lift):
        m,glass,pair,cache = self.m,preset[0]=='S',preset=='D05',self.p['cache']
        swing(col,m,preset,p.x,p.y,angle,w)
        frame = next(o for o in col.objects if '门套' in o.name)
        frame.location.z = self.ffl+lift
        def rename(o):
            o.name = re.sub(r'\.\d{3}$','',o.name).replace('V6.2 '+preset,'V6.7 '+key)
        for o in col.objects:
            rename(o)
        trim(col,preset,frame,w,0,m)
        pivot = -w/2+.052
        for v in frame.data.vertices:
            if v.co.y>.086 and v.co.z<2.317:
                for s in ((1,-1) if pair or glass else (-1,) if preset=='D06' else (1,)):
                    if pivot-.009<s*v.co.x<pivot+.0001:
                        v.co.x = s*(pivot-.0095)
        frame.data.update()
        if not glass:
            k = Kit()
            k.box('rubber',-w/2,w/2,-.091,.08,2.36,2.368)
            for s in (-1,1):
                a,b = sorted((s*w/2,s*(w/2-.006)))
                k.box('rubber',a,b,-.09,.08,0,2.36)
            k.box('edge',-w/2,w/2,-.14,.14,0,.002)
            k.box('base',-w/2,w/2,-.14,.14,-.012-lift,0)
            k.make(col,key+' 缝隙填充与过门条',m,frame,bevel=.0004)
        for o in col.objects:
            if not o.name.startswith('GEO-V6.7 '+key):
                rename(o)
                o.name = o.name.replace('V6.2 '+key,'V6.7 '+key)
            if pair and (w<1.22 or o.name.endswith('门扇')):
                self.narrow(o,w)
            tag(o,self.src,'门位按平面，门型类推二层','开启方向、观察窗、五金、洞高与色值')
            part = o.name.split(key)[1]
            ident = (preset,round(w,3),lift,part)
            if ident in cache:
                old,o.data = o.data,cache[ident]
                bpy.data.meshes.remove(old)
            else:
                cache[ident] = o.data
                o.data.name = f'ME_V67_{preset}_{w:.3f}{part}'

    def narrow(self,o,w):
        # Same linkage correction as V6.6 for paired leaves below 1.22 m.
        vs = o.data.vertices
        if o.name.endswith('门扇'):
            for v in vs:
                if abs(v.co.x)>w/2-.056:
                    v.co.x -= math.copysign(.0013,v.co.x)
        if '连杆' in o.name:
            for v in vs:
                if v.co.y>.3:
                    v.co.y = .213
        if '滑块' in o.name:
            d = o.animation_data.drivers[0].driver
            assert '.099225' in d.expression
            d.expression = d.expression.replace('.099225','.045369')
        if '导轨' in o.name:
            for v in vs:
                v.co.x -= math.copysign(.133 if abs(v.co.x)>.53 else .09,v.co.x)
        if '门头止口' in o.name:
            hinge = w/2-.052
            for v in vs:
                if v.co.y>.085:
                    end = abs(abs(v.co.x)-abs(hinge-.54))<.00001
                    v.co.x *= (hinge-(.407 if end else .10))/(hinge-(.54 if end else .19))
        o.data.update()

    def landing(self):
        # Closed landing doors only. The car still serves levels one and two.
        src,col = bpy.data.objects[LANDING_DOOR],self.col['房门']
        frame = src.copy()
        frame.animation_data_clear()
        col.objects.link(frame)
        frame.location.z = self.ffl
        frame.name = f'GEO-V6.7 {self.n}F 电梯厅外面板'
        for old in src.children:
            o = old.copy()
            o.animation_data_clear()
            col.objects.link(o)
            o.parent = frame
            o.location = (0,0,0)
            o.name = f'GEO-V6.7 {self.n}F 电梯厅门 '+('L' if ' L ' in old.name else 'R')
        for o in [frame,*frame.children]:
            for key in ('二层位置','开度','V6.6'):
                if key in o:
                    del o[key]
            tag(o,self.src,'井道按图，厅门沿用二层','本层为固定外观，不参与轿厢联动')

    # -- fabric ----------------------------------------------------------
    def masonry(self):
        k,e = Kit(),Kit()
        for lo,hi in self.patch:
            k.box('paint',lo[0],hi[0],lo[1],hi[1],lo[2]-self.ffl,hi[2]-self.ffl)
        for s in self.plan.added:
            if s.name in ('现有','高窗') or min(s.hi[i]-s.lo[i] for i in range(3))<.0015:
                continue
            (e if s.name=='封角' else k).box('shell' if s.name=='封角' else 'paint',s.lo[0],s.hi[0],s.lo[1],s.hi[1],
                                             s.lo[2]-self.ffl,s.hi[2]-self.ffl)
        self.emit(k,'补墙','补墙与墙端封口',confidence='按平面补齐旧白模缺口',unknown='墙厚、墙端与外墙收口构造')
        for i,(ax,w,c,n) in enumerate(ip.WINDOWS[self.n],1):
            q = clerestory(n,self.n==4)
            o = q.make(self.col['补墙'],f'高窗 {i:02}',self.m,bevel=.001)
            ident = ('window',n,self.n==4)
            o.name = f'GEO-V6.7 {self.n}F 走廊高窗 {i:02}'
            if ident in self.p['cache']:
                old,o.data = o.data,self.p['cache'][ident]
                bpy.data.meshes.remove(old)
            else:
                self.p['cache'][ident] = o.data
                o.data.name = f'ME_V67_高窗_{n}组'+('_四层' if self.n==4 else '')
            stand(o,*((X(c),Y(w)) if ax=='H' else (X(w),Y(c))),self.ffl,0 if ax=='H' else 90)
            tag(o,self.src+'。'+PHOTOS['window'],'位置按平面高窗符号，分格按照片','窗台标高、开启方式与本开间实际窗型')
        if e.verts:
            skin = '南立面 | 青灰面砖' if self.n==1 else '南立面 | 暖白氟碳铝板'
            o = self.emit(e,'补墙','南立面墙角封口',confidence='沿用相邻窗墙厚度接至山墙',unknown='外墙转角构造与材质',
                          mats=dict(self.m,shell=bpy.data.materials[skin]))
            self.col['补墙'].objects.unlink(o)
            self.corner.objects.link(o)

    def build(self):
        t = time.time()
        floor,soffit = self.floor_bare,self.soffit_bare
        if self.n==2:
            self.lids = [(X(a),Y(b),X(c),Y(d)) for a,b,c,d in ((391,609,730,556),(391,985,1174,941),(548,941,585,609),(1235,941,1271,545))]
        else:
            self.lids = [(21.2,16.2,60.8,44.8)] if self.n==4 else []
        seats = {}
        for room,(kind,label,_) in self.kind.items():
            self.walls(room)
            self.floors(room,floor)
            self.ceiling(room,soffit)
            self.lights(room)
            if kind in ('class','tier'):
                seats[label] = self.seating(room)
        self.corridor_fittings()
        doors = self.doors()
        self.masonry()
        print('V6.7',self.n,'F rooms',len(self.kind),'doors',len(doors),'seats',seats,'time',round(time.time()-t,1),flush=True)
        return seats,doors


def bell():
    """Spun white shade on a black driver, after photo 34. Closed double-walled shell."""
    k = Kit()
    k.rod('steel',(0,0,-.16),(0,0,0),.008,12)
    k.rod('dark',(0,0,-.012),(0,0,0),.05,20)
    k.rod('dark',(0,0,-.27),(0,0,-.16),.082,24)
    profile = [(.085,-.262),(.12,-.275),(.17,-.315),(.205,-.375),(.212,-.392)]
    ring = profile+[(r-.004,z+(-.004 if i<4 else 0)) for i,(r,z) in reversed(list(enumerate(profile)))]
    n,start = 36,len(k.verts)
    for i in range(n):
        a = math.tau*i/n
        k.verts.extend(Vector((r*math.cos(a),r*math.sin(a),z)) for r,z in ring)
    m = len(ring)
    for i in range(n):
        for j in range(m):
            f = [start+i*m+j,start+i*m+(j+1)%m,start+((i+1)%n)*m+(j+1)%m,start+((i+1)%n)*m+j]
            k.smooth.add(len(k.faces))
            k.faces.append(f)
            k.coords.extend([(i/n,j/m),(i/n,(j+1)/m),((i+1)/n,(j+1)/m),((i+1)/n,j/m)])
            k.ids.append('white')
    k.rod('led',(0,0,-.30),(0,0,-.27),.075,24)
    return k


def clerestory(n,five):
    """Black high window. Two units of narrow-wide-narrow, or the five lights seen on level four."""
    k = Kit()
    z0,z1 = ip.SILL,ip.HEAD
    half = n*ip.UNIT/2
    k.box('edge',-half-.012,half+.012,-.119,.119,z0,z0+.018)
    for z in (z0+.018,z1-.062):
        k.box('al',-half,half,-.065,.065,z,z+.062)
    if n==1:
        bars = [(-1.09,-1.022),(-.522,-.454),(.454,.522),(1.022,1.09)]
    elif five:
        bars = [(-2.18,-2.112),(-1.582,-1.514),(-.984,-.916),(.916,.984),(1.514,1.582),(2.112,2.18)]
    else:
        right = [(.558,.626),(1.526,1.594),(2.112,2.18)]
        bars = [(-b,-a) for a,b in reversed(right)]+[(-.058,.058)]+right
    for a,b in bars:
        k.box('al',a,b,-.061,.061,z0+.08,z1-.062)
    for (_,a),(b,_) in zip(bars,bars[1:]):
        k.box('glass',a,b,-.007,.007,z0+.08,z1-.062)
        for side in (-1,1):
            d,h = sorted((side*.007,side*.032))
            for t in (a,b-.014):
                k.box('rubber',t,t+.014,d,h,z0+.08,z1-.062)
            for z in (z0+.08,z1-.076):
                k.box('rubber',a+.014,b-.014,d,h,z,z+.014)
    return k


def clear_glazing(m):
    """The study shell used opaque blue panes. Photos 34, 40 and 53 show rooms through clear glass.
    Only STREAM objects change, the campus shares the old material elsewhere."""
    count = 0
    for c in bpy.data.collections:
        if not c.name.startswith(('05.0','V6.5 | 1F 西北','V6.6 | 二层东南')):
            continue
        for o in c.objects:
            if o.type!='MESH' or '架空梯形翼' in o.name:
                continue
            for i,q in enumerate(o.data.materials):
                if q and q.name in ('学习中心 | 玻璃','南立面 | 中空玻璃'):
                    o.data.materials[i] = m['glass']
                    o['V6.7'] = '室内完成后改用透明玻璃，原为外观占位的深蓝色块'
                    count += 1
    assert count>=6,count


def second_floor_windows(m):
    # The four V6.5/V6.6 windows share one mesh with eight equal lights. Photo 33 shows two groups of three.
    src = bpy.data.objects['GEO-V6.5 北廊 686 | 深框高窗']
    k = clerestory(2,False)
    shift = Vector((X(723.5),Y(556),0))
    k.verts = [v+shift for v in k.verts]
    o = k.make(bpy.context.scene.collection,'高窗',m,bevel=.001)
    old,new = src.data,o.data
    for q in bpy.data.objects:
        if q.data==old:
            q.vertex_groups.clear()
            g = q.vertex_groups.new(name='型材')
            q.data = new
            for mod in q.modifiers:
                mod.vertex_group = g.name
            q['V6.7'] = '按照片 33 改为两组窄宽窄，共六扇'
    new.name = old.name
    bpy.data.objects.remove(o,do_unlink=True)


def prototypes(m):
    """Meshes shared by every room. The hosts are removed after the build."""
    p = {'table':bpy.data.objects['SM_V632_课桌_01'],'chair':bpy.data.objects['SM_V632_课椅_01'],
         'cache':{}}
    p['board'] = next(o for o in bpy.data.collections['组合白板 | LOD0'].objects if not o.parent)
    p['desk'] = next(o for o in bpy.data.collections['多媒体讲台 | LOD0'].objects if not o.parent)
    host = sub(bpy.context.scene.collection,'V6.7 | 原型')
    def keep(key,k,bevel=.001):
        o = k.make(host,key,m,bevel=bevel)
        o.name = o.data.name = 'SM_V67_'+key
        return o
    k = Kit()        # thin 1.2 m panel hung below the blades, origin at the blade soffit
    for q in (-.42,.42):
        k.rod('steel',(0,q,-.085),(0,q,.13),.0035,8)
    k.box('white',-.15,.15,-.6,.6,-.105,-.085)
    k.box('led',-.142,.142,-.592,.592,-.109,-.105)
    p['lamp'] = keep('长条平板吊灯',k)
    k = Kit()        # grey asymmetric board reflector
    for q in (-.42,.42):
        k.rod('steel',(q,0,-.40),(q,0,.13),.0045,8)
    k.box('edge',-.6,.6,-.05,.05,-.47,-.44)
    k.box('edge',-.6,.6,-.05,-.035,-.56,-.47)
    k.box('edge',-.11,.11,-.03,.03,-.44,-.40)
    k.box('led',-.58,.58,-.02,.03,-.476,-.47)
    p['reflector'] = keep('黑板灯',k)
    k = Kit()        # four-way cassette, lower face 35 mm below its ceiling datum
    k.box('white',-.42,.42,-.42,.42,-.01,.18)
    for a,b,c,d in ((-.475,.475,-.475,-.30),(-.475,.475,.30,.475),(-.475,-.30,-.30,.30),(.30,.475,-.30,.30)):
        k.box('white',a,b,c,d,-.035,-.01)
    k.box('dark',-.30,.30,-.30,.30,-.016,-.010)
    for q in range(20):
        a = -.291+.0298*q
        k.box('white',-.30,.30,a,a+.016,-.030,-.016)
    for q in (-.1,.1):
        k.box('white',q-.006,q+.006,-.30,.30,-.032,-.030)
    for a,b,c,d in ((-.28,.28,-.40,-.365),(-.28,.28,.365,.40),(-.40,-.365,-.28,.28),(.365,.40,-.28,.28)):
        k.box('edge',a,b,c,d,-.037,-.035)
    p['cassette'] = keep('四向嵌顶空调面板',k,0)
    k = Kit()        # dark square return grille
    for a,b,c,d in ((-.3,.3,-.3,-.28),(-.3,.3,.28,.3),(-.3,-.28,-.28,.28),(.28,.3,-.28,.28)):
        k.box('al',a,b,c,d,-.012,0)
    k.box('dark',-.28,.28,-.28,.28,-.004,0)
    for q in range(14):
        a = -.27+.04*q
        k.box('al',-.28,.28,a,a+.006,-.011,-.004)
    p['grille'] = keep('深色方形风口',k,0)
    k = Kit()        # recessed spot
    k.rod('white',(0,0,-.006),(0,0,0),.062,24)
    k.rod('led',(0,0,-.008),(0,0,-.006),.047,24)
    p['down'] = keep('嵌装小筒灯',k,0)
    p['bell'] = keep('钟形灯',bell(),0)
    k = Kit()        # square drop, tube, two joints and a clear hood
    k.box('white',-.06,.06,-.06,.06,-.62,.0)
    k.rod('edge',(0,0,-.86),(0,0,-.62),.0375,18)
    k.rod('joint_w',(-.06,0,-.89),(.06,0,-.89),.055,18)
    k.rod('edge',(0,0,-.89),(0,-.36,-1.10),.0325,18)
    k.rod('joint_w',(-.06,-.38,-1.11),(.06,-.38,-1.11),.052,18)
    k.rod('edge',(0,-.38,-1.11),(0,-.12,-1.40),.0325,18)
    k.rod('joint_w',(-.05,-.11,-1.41),(.05,-.11,-1.41),.048,18)
    k.rod('joint_w',(0,-.11,-1.50),(0,-.11,-1.41),.045,18)
    for q,(r,h) in enumerate(((.075,.02),(.115,.03),(.15,.035),(.175,.03))):
        z = -1.50-(0,.02,.05,.085)[q]
        k.rod('hood',(0,-.11,z-h),(0,-.11,z),r,28)
    p['arm'] = keep('万向抽气罩',k,0)
    k = Kit()        # two-person bench, occupant faces +Y
    k.box('white',-.6,.6,-.3,.3,.745,.775)
    for q in (-1,1):
        a,b = sorted((q*.575,q*.535))
        k.box('edge',a,b,-.26,.26,.03,.745)
        k.box('dark',a,b,-.27,.27,0,.03)
    k.box('white',-.535,.535,.18,.20,.28,.745)
    k.box('edge',-.535,.535,-.24,-.21,.69,.745)
    p['bench'] = keep('双人实验台',k,.002)
    k = Kit()
    k.box('white',-.175,.175,-.3,.3,.06,.745)
    k.box('dark',-.165,.165,-.28,.28,0,.06)
    for a,b,c,d in ((-.178,.178,-.3,-.19),(-.178,.178,.14,.3),(-.178,-.145,-.19,.14),(.145,.178,-.19,.14)):
        k.box('white',a,b,c,d,.745,.775)
    k.box('steel',-.145,.145,-.19,.14,.745,.750)
    k.rod('steel',(0,.21,.775),(0,.21,1.03),.011,14)
    k.rod('steel',(0,.21,1.03),(0,.02,1.03),.009,14)
    k.rod('steel',(0,.02,.97),(0,.02,1.03),.009,14)
    p['sink'] = keep('水槽柜',k,.001)
    k = Kit()
    for a,b,c,d in ((-.3,.3,-.3,-.282),(-.3,.3,.282,.3),(-.3,-.282,-.282,.282),(.282,.3,-.282,.282)):
        k.box('white',a,b,c,d,-.012,0)
    k.box('led',-.282,.282,-.282,.282,-.008,0)
    p['panel'] = keep('平板灯',k,0)
    k = Kit()        # linked lecture seat, occupant faces +Y
    k.box('blue',-.22,.22,-.19,.23,.405,.455)
    k.box('blue',-.22,.22,-.245,-.20,.49,.86)
    for q in (-1,1):
        a,b = sorted((q*.262,q*.240))
        k.box('steel',a,b,-.06,-.02,.02,.60)
        k.box('steel',a,b,-.17,.12,0,.02)
        k.box('side',a-.010,b+.010,-.19,.16,.60,.622)
        a,b = sorted((q*.240,q*.17))
        k.box('steel',a,b,-.21,-.19,.43,.60)
    k.box('steel',-.24,.24,-.06,-.02,.36,.40)
    p['seat'] = keep('阶梯教室联排椅',k,.004)
    return p,host


SHOTS = [
    ('2F_N3',2,(672,540),(775,440),1.62,1.3,18),
    ('1F_N2',1,(540,497),(640,400),1.62,1.25,18),
    ('1F_S3',1,(770,1060),(665,1150),1.62,1.2,18),
    ('1F_Hall_E',1,(1425,615),(1330,790),2.15,1.0,17),
    ('1F_Hall_W',1,(535,755),(430,590),2.1,1.1,17),
    ('1F_Corridor',1,(566,955),(566,600),1.62,1.5,20),
    ('2F_S2',2,(640,1000),(545,1105),1.62,1.2,18),
    ('2F_W1',2,(535,735),(420,620),1.62,1.2,18),
    ('3F_W2',3,(400,870),(520,760),1.62,1.2,18),
    ('3F_S3',3,(905,1030),(800,1170),1.62,1.2,18),
    ('3F_N2',3,(540,540),(640,430),1.62,1.5,18),
    ('3F_Corridor',3,(410,583),(900,590),1.62,1.6,20),
    ('3F_South',3,(1120,965),(420,960),1.62,1.6,20),
    ('4F_E1',4,(1425,556),(1300,670),1.62,1.2,18),
    ('4F_Corridor',4,(1252,930),(1252,560),1.62,1.6,20),
    ('4F_Atrium',4,(1200,600),(760,650),1.62,1.4,19)]


def cameras():
    cams = {}
    for key,n,a,b,z,h,lens in SHOTS:
        f = ip.BASE[n-1]+ip.LIFT
        c = camera(key+'67',(X(a[0]),Y(a[1]),f+z),(X(b[0]),Y(b[1]),f+h),lens)
        c.name = c.data.name = 'V6.7 | '+key
        cams[key] = c
    return cams


def lighting(s):
    """Preview only: give the modelled luminaires a soft source. Never saved."""
    render_setup(s)
    daylight(s,True)
    s.view_settings.exposure = .1
    for o in list(s.objects):
        if not o.name.startswith('SM_V67_') or not any(k in o.name for k in ('长条灯','平板灯','筒灯','钟形灯')):
            continue
        down = '筒灯' in o.name or '钟形灯' in o.name
        key = 'V67 预览补光 '+('D' if down else 'L')+o.name[7]
        data = bpy.data.lights.get(key)
        if not data:
            data = bpy.data.lights.new(key,'AREA')
            data.shape = 'RECTANGLE'
            data.size,data.size_y = (.4,.4) if down else (.3,1.2)
            data.energy = (60 if o.name[7]=='1' else 34) if down else 24
        q = bpy.data.objects.new('V67 预览补光',data)
        s.collection.objects.link(q)
        q.location = o.matrix_world.translation-Vector((0,0,.42 if '钟形灯' in o.name else .05 if down else .13))
        q.rotation_euler.z = o.rotation_euler.z


def hide_ceilings(scene):
    """Ceilings would cover the per-floor study views."""
    def walk(lc):
        for c in lc.children:
            if c.name.startswith('V6.7 | ') and c.name.endswith('吊顶与灯具'):
                c.exclude = True
            else:
                walk(c)
    for layer in scene.view_layers:
        if layer.name!='整楼':
            walk(layer.layer_collection)


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_6.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    m = palette()
    m.update(wall=m['paint'],blue=bpy.data.materials['V6.3 | 藏蓝'],shell=bpy.data.materials['南立面 | 暖白氟碳铝板'],
             dark=bpy.data.materials['V6.2 | 密封条'],tiles=wall_tile())
    for key,name,color,rough in (('yellow','门凹口黄色涂料',(.72,.44,.075),.62),('teal','门凹口青蓝涂料',(.010,.112,.175),.62),
                                 ('joint_w','抽气罩象牙白关节',(.80,.78,.70),.42),('hood','抽气罩透明罩',(.72,.76,.78),.16)):
        m[key] = material(name,color,rough)
        m[key].name = 'V6.7 | '+name
        m[key]['依据'] = PHOTOS['niche' if key in ('yellow','teal') else 'ceiling']
        m[key]['未核实'] = '色值由照片估读，未校色'
    second_floor_windows(m)
    clear_glazing(m)
    protos,host = prototypes(m)
    corner = sub(bpy.data.collections['05.0 | 既有外观 · 局部估算'],CORNER)
    note = []
    for n in (1,2,3,4):
        seats,doors = Floor(n,m,protos,corner).build()
        note.append(f'{n}F 座席 '+'，'.join(f'{k} {v}' if v else f'{k} 空室' for k,v in seats.items())+f'。新增门 {len(doors)} 组。')
    for o in list(host.objects):
        bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(host)
    hide_ceilings(s)
    cams = cameras()
    s.name = stem+' V6.7'
    s['版本'] = 'V6.7 | 全楼教室内景、墙面与吊顶'
    bpy.data.texts.new('关于模型 | V6.7').write(
        '四层平面逐间生成墙面、地面与吊顶，做法以同校实景为准。\n'+'\n'.join(PHOTOS.values())+'\n'
        +'\n'.join(note)+'\n'+GUESS+'。图上未画家具的教室只装修并配讲台和白板，不放桌椅。\n'
        '各层吊顶与灯具位于独立集合，在分层视图中排除，便于俯视室内。房门第 1 帧可逐扇调开度。')
    if stem=='STREAM':
        s.camera = cams['1F_N2']
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_7/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    target = WORK/'draft.blend' if DRAFT else MODELS/(stem+'_V6_7.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    print('SAVED',target,len(s.objects),'objects',flush=True)


def render():
    path = WORK/'draft.blend' if DRAFT else MODELS/'STREAM_V6_7.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    lighting(s)
    quick = 'cpu' in sys.argv          # denoised stills when the graphics card is busy
    s.cycles.samples = 12 if DRAFT else 16 if quick else 64
    s.render.resolution_x,s.render.resolution_y = 1600,1000
    s.render.resolution_percentage = 45 if DRAFT else 80 if quick else 100
    for key,*_ in SHOTS:
        if 'only' in sys.argv and key not in sys.argv:
            continue
        s.camera = bpy.data.objects['V6.7 | '+key]
        s.render.filepath = str((WORK if DRAFT else OUT)/(key+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    WORK.mkdir(exist_ok=True,parents=True)
    if 'renderonly' not in sys.argv:
        # The two files are independent. Name one after -- to build it alone.
        stems = ['Zhonghua_Yuhua','STREAM'] if not DRAFT else ['STREAM']
        for stem in [k for k in stems if k in sys.argv] or stems:
            build(stem)
    if 'saveonly' not in sys.argv:
        render()
