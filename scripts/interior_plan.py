"""Room detection for the STREAM floors.

The V4 walls, columns and the facade are axis-aligned solids in the local frame.
Compress their edges to a grid, label the enclosed rooms, then return wall faces,
floor cells and ceiling cells that still show the white study model.
"""
from collections import namedtuple

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from stream_v6 import TURN, world
from stream_v6_1 import X, Y
from check_v6_3_1 import local

Solid = namedtuple('Solid','name mat lo hi clear')
BASE = (4.15,9.15,13.65,18.15)
SOFFIT = (8.79,13.29,17.79,21.95)
LIFT = .012
STEP = .6
D = .095

# Runs of the V4 trace that disagree with the plates: (object, axis, line, from, to).
WRONG = {
    1:[('北侧','V',844,413,550),('北侧','H',506,844,918),('西侧及西内区','V',694,804,997),('东侧及东内区','V',1235,634,890),('东侧及东内区','H',908,1304,1440)],
    2:[('北侧','V',844,413,550),('北侧','H',506,844,918),('北侧','V',1271,479,516),('东侧及东内区','H',908,1304,1440)],
    3:[('北侧','V',844,413,550),('北侧','H',506,844,918),('北侧','V',1416,414,516),('北侧','V',1271,479,516),
       ('北侧','H',482,1235,1272),('北侧','H',516,1271,1440),('西侧及西内区','H',804,609,730),('东侧及东内区','H',908,1304,1440)],
    4:[('北侧','V',844,413,550),('北侧','H',506,844,918),('西侧及西内区','H',985,390,528),('东侧及东内区','H',908,1304,1440)]}
# Their replacement, and runs the trace left open: axis, line, from, to, doorways.
RUNS = {
    1:[('V',844,413,550,()),('H',506,844,918,((902,916),)),('V',694,922,997,()),
       ('V',1235,634,890,((639,657),(695,709),(788.5,800),(852,870))),
       ('V',787,510,550,()),('V',1177,550,558,()),('V',1307,590,619,((598,614),)),
       ('H',908,1304,1440,((1350,1364),))],
    2:[('V',844,413,550,()),('H',506,844,918,((848,861),)),('V',1307,590,619,((598,614),)),
       ('V',1271,479,516,()),('H',908,1304,1440,((1350,1364),))],
    3:[('V',844,413,550,()),('H',506,844,918,((848,861),)),('H',516,1235,1440,((1239.5,1253),(1413,1433))),
       ('H',804,609,730,((706,720),)),('V',918,550,565,()),('V',1177,550,565,()),
       ('H',908,1304,1440,((1350,1364),))],
    4:[('V',844,413,550,()),('H',506,844,918,((848,861),)),('H',985,390,528,((399.5,414),)),
       ('V',918,550,565,()),('V',1177,550,565,()),('V',527,1037,1065,((1044,1060),)),('H',908,1304,1440,((1350,1364),))]}
# Corridor clerestories: plate symbol, checked against photos 33 to 35.
# axis, wall line, centre, number of three-light units.
WINDOWS = {
    1:[('H',515,458.5,2),('H',515,598.5,2),('H',515,723,2),('H',565,1110,2),('H',634,1109,2),('H',890,1110,2),
       ('H',1044,452,2),('H',1044,591,2),('H',1044,721,2),('H',1044,853,2),('H',1044,1105,2),('H',1044,1243,2),
       ('H',1044,1370,2),('V',548,645,1),('V',548,707,1),('V',1271,647,1),('V',1271,727,2)],
    2:[('V',548,656,1),('V',548,700,1),('V',548,787,1),('V',548,830,1),('H',985,460,2),('H',985,602,2),
       ('H',985,721,2),('H',985,848,2),('H',985,1102,2),('V',1271,647,1),('V',1271,727,2)],
    3:[('H',556,458.5,2),('H',556,600,2),('H',556,717,2),('H',572,979,2),('H',572,1111,2),
       ('V',548,656,1),('V',548,700,1),('V',548,787,1),('V',548,830,1),('V',1271,610,2),
       ('H',1010,848,2),('H',1035,1104,2)],
    4:[('H',556,458.5,2),('H',556,600,2),('H',556,717,2),('H',572,979,2),('H',572,1111,2),
       ('V',1271,610,2),('V',1271,741,2),('H',1001,713.5,2),('H',1001,848,2),('H',1001,1107,2)]}
SILL,HEAD,UNIT = 1.85,2.96,2.18
# Painted door recesses. Fourth floor yellow in photos 34 and 35, one teal recess on the second in 29 and 33.
ACCENT = {1:[],2:[('V',761,548,557)],3:[],
    4:[('H',549,390,419),('H',549,500,554),('H',549,632,686),('H',549,761,787),
       ('V',419,548,557),('V',500,548,557),('V',554,548,557),('V',632,548,557),('V',686,548,557),('V',761,548,557),
       ('H',565,918,941),('H',565,1018,1066),('H',565,1152,1177),
       ('V',941,564,573),('V',1018,564,573),('V',1066,564,573),('V',1152,564,573),
       ('V',1271,545,575),('V',1271,646,708),('V',1271,783,809),
       ('H',1001,653,680),('H',1001,757,808),('H',1001,893,918),('H',1001,1043,1068),('H',1001,1152,1177)]}


def accent(floor,x,y,ax):
    for a,w,u,v in ACCENT[floor]:
        if a=='H' and ax==1 and abs(y-Y(w)+D)<.13 and X(u)-D<=x<=X(v)+D:
            return True
        if a=='V' and ax==0 and abs(abs(x-X(w))-D)<.02 and Y(v)-D<=y<=Y(u)+D:
            return True
        # South classrooms meet the corridor on the other side of the wall.
        if a=='H' and w>900 and ax==1 and abs(y-Y(w)-D)<.02 and X(u)<=x<=X(v):
            return True
    return False


def window_rect(ax,w,c,n):
    h = n*UNIT/2
    return (X(c)-h,Y(w)-D,X(c)+h,Y(w)+D) if ax=='H' else (X(w)-D,Y(c)-h,X(w)+D,Y(c)+h)


def glaze(floor,solids):
    """Open each clerestory. Returns the new solids, the pieces and the removed blocks."""
    z0 = BASE[floor-1]+LIFT
    pieces,gone = [],[]
    for spec in WINDOWS[floor]:
        l,b,r,t = window_rect(*spec)
        ax = 0 if spec[0]=='H' else 1
        a,e = (l,r) if ax==0 else (b,t)
        pool = solids+pieces
        hit = [s for s in pool if not s.clear and s.lo[0]<(l+r)/2<s.hi[0] and s.lo[1]<(b+t)/2<s.hi[1]
               and s.lo[2]<z0+2.4<s.hi[2]]
        assert len(hit)==1 and hit[0].lo[ax]<a-.01 and hit[0].hi[ax]>e+.01,(floor,spec,hit)
        s = hit[0]
        def part(u,v,z,h):
            lo,hi = list(s.lo),list(s.hi)
            lo[ax],hi[ax],lo[2],hi[2] = u,v,z,h
            return Solid('补墙','',tuple(lo),tuple(hi),False)
        new = [part(s.lo[ax],a,s.lo[2],s.hi[2]),part(e,s.hi[ax],s.lo[2],s.hi[2]),
               part(a,e,s.lo[2],z0+SILL),part(a,e,z0+HEAD,s.hi[2])]
        if s in pieces:
            pieces.remove(s)
        else:
            solids = [q for q in solids if q is not s]
            if s.name.startswith('GEO-'):
                gone.append(s)
        pieces += new
        pane = part(a,e,z0+SILL,z0+HEAD)
        pieces.append(pane._replace(name='高窗',mat='玻璃',clear=True))
    return solids,pieces,gone


# Inside face of the facade, as disjoint rectangles in local metres.
INSIDE = {
    1:[(.21,2.13,39.,16.),(48.1,2.13,77.59,16.),(39.,4.22,48.1,16.),(.21,16.,77.59,59.26),(.21,59.26,29.45,62.17)],
    2:[(.21,6.39,39.,16.),(39.,9.55,48.1,16.),(48.1,6.39,58.,16.),(58.,10.91,77.59,16.),(.21,16.,77.59,59.19)],
    3:[(.21,.95,10.02,16.),(10.02,4.45,29.23,16.),(29.23,.95,39.,16.),(39.,Y(1089)-D,48.1,16.),
       (48.1,.95,61.79,16.),(61.79,9.15,77.59,16.),(.21,16.,77.59,59.19)],
    4:[(.21,.95,10.02,16.),(10.02,4.42,29.23,16.),(29.23,.95,39.,16.),(39.,4.42,48.1,16.),
       (48.1,.95,61.79,16.),(61.79,9.15,77.59,16.),(.21,16.,77.59,59.19)]}
# Facade ends stop short of the gables. Material follows the adjoining pier.
CORNERS = {
    1:[(.21,1.85,.5,2.15),(48.33,1.85,48.5,2.15),(77.3,1.85,77.59,2.15)],
    2:[(.21,6.11,.5,6.41),(48.33,6.11,48.5,6.41)],3:[],4:[]}
def tiers(floor):
    # Stepped halls: pixel rectangle and level above the finished floor.
    out = []
    if floor<3:
        cuts = (629,667.5,705.7,743.2)
        edge = (591,)+cuts
        for i in range(4):
            out.append((1271,edge[i],1441,edge[i+1],.48-.12*i))
        for i in range(4):
            out.append((1274+4*i,590,1278+4*i if i<3 else 1307,619,.12*(i+1)))
    if floor==1:
        edge = (611,650,687,725,765)
        for i in range(4):
            out.append((390,edge[i],548,edge[i+1],.12*(i+1)))
    return [(X(a),Y(d),X(c),Y(b),h) for a,b,c,d,h in out]


FINISHED = {1:([X(786)+D,20.48,X(730)+D,X(772)+D,X(1043)-D,X(787),X(918)],[16.7,46.3,46.34,Y(804)+D,Y(769)-D,Y(719)-D,Y(679)+D]),
            2:([],[]),3:([],[]),4:([],[])}


def northwest():
    # V6.5 joins the north-west piers and sill into one shell. Same profile here.
    from stream_v6_5 import OPENINGS
    edge = [.10]+[x for p in OPENINGS for x in p]+[29.45]
    out = [Solid('西北角',' 灰砖',(-.21,59.5,4.15),(.21,62.41,9.15),False),
           Solid('西北角','灰砖',(.10,62.17,4.15),(29.45,62.41,5.02),False),
           Solid('西北角','灰砖',(.10,62.17,8.42),(29.45,62.41,9.15),False)]
    for i in range(0,len(edge),2):
        out.append(Solid('西北角','灰砖',(edge[i],62.17,5.02),(edge[i+1],62.41,8.42),False))
    for a,b in OPENINGS:
        out.append(Solid('西北角','玻璃',(a,62.313,5.02),(b,62.463,8.42),True))
    return out


def wrong(floor,name,lo,hi):
    for part,ax,w,a,b in WRONG[floor]:
        if name!=f'GEO-V4 {floor}F | {part}隔墙':
            continue
        i = 1 if ax=='H' else 0
        c = Y(w) if ax=='H' else X(w)
        l,r = (X(a),X(b)) if ax=='H' else (Y(b),Y(a))
        if abs(lo[i]-c+D)<.0005 and abs(hi[i]-c-D)<.0005 and lo[1-i]>l-.001 and hi[1-i]<r+.001:
            return True
    return False


def drop(o,test):
    """Delete whole islands of a saved mesh. test(lo,hi) gets local bounds."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    todo,gone,found = set(bm.verts),[],[]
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
        pts = [local(o.matrix_world@v.co) for v in vs]
        lo,hi = ([f(p[i] for p in pts) for i in range(3)] for f in (min,max))
        if test(lo,hi):
            gone += vs
            found.append((lo,hi))
    if gone:
        bmesh.ops.delete(bm,geom=gone,context='VERTS')
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()
    return found


def redraw(floor):
    """Drop the misread runs from the saved V4 meshes."""
    count = 0
    for part in sorted({r[0] for r in WRONG[floor]}):
        o = bpy.data.objects[f'GEO-V4 {floor}F | {part}隔墙']
        count += len(drop(o,lambda lo,hi:wrong(floor,o.name,lo,hi)))
        o['V6.7'] = '与平面图不符的墙段已移除，替换墙段见 V6.7 补墙'
    return count


def missing(floor):
    z0,z1 = BASE[floor-1],SOFFIT[floor-1]
    out = []
    for ax,w,a,b,doors in RUNS[floor]:
        def add(i,j,z):
            if ax=='V':
                lo,hi = (X(w)-D,Y(j)),(X(w)+D,Y(i))
            else:
                lo,hi = (X(i),Y(w)-D),(X(j),Y(w)+D)
            if min(hi[0]-lo[0],hi[1]-lo[1])>.004:
                out.append(Solid('补墙','',(*lo,z),(*hi,z1),False))
        for i,j in doors:
            add(a,i,z0)
            add(i,j,z0+2.38+(.48 if w==1307 else 0))
            a = j
        add(a,b,z0)
    if floor==1:
        # The plate draws a door into the space below the big stair, but the stair is solid there.
        # Close the classroom half of the opening and keep the stair side as found.
        out.append(Solid('补墙','',(X(1043),Y(785),z0),(X(1043)+D,Y(770),z0+2.38),False))
    if floor==2:
        # Built in V6.3 as part of one larger mesh.
        out.append(Solid('现有','',(X(918)-D,Y(566),z0),(X(918)+D,Y(550),z1),False))
    out += [Solid('封角','',(a,b,z0),(c,d,z1),False) for a,b,c,d in CORNERS[floor]]
    return out


def islands(o):
    mesh = o.data
    pts = [local(o.matrix_world@v.co) for v in mesh.vertices]
    root = list(range(len(pts)))
    def find(i):
        while root[i]!=i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for e in mesh.edges:
        a,b = map(find,e.vertices)
        root[a] = b
    groups,mats = {},{}
    for i in range(len(pts)):
        groups.setdefault(find(i),[]).append(pts[i])
    for p in mesh.polygons:
        mats.setdefault(find(p.vertices[0]),p.material_index)
    for k,vs in groups.items():
        name = mesh.materials[mats[k]].name if k in mats and mesh.materials else ''
        yield vs,name


def boxes(o):
    """Upright rectangular prisms. A sloping head is cut at its low point."""
    for vs,mat in islands(o):
        if len(vs)!=8:
            continue
        lo = [min(v[i] for v in vs) for i in range(3)]
        hi = [max(v[i] for v in vs) for i in range(3)]
        if any(min(abs(v[i]-lo[i]),abs(v[i]-hi[i]))>.004 for v in vs for i in (0,1)):
            continue
        mid = (lo[2]+hi[2])/2
        top = min((v[2] for v in vs if v[2]>mid),default=hi[2])
        yield Solid(o.name,mat,tuple(lo),(hi[0],hi[1],top),any(k in mat for k in ('玻璃','栏板','窗框','铝型材','不锈钢','遮光')))


def gather(floor):
    tag = f'GEO-V4 {floor}F | '
    out = []
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or '图示' in o.name:
            continue
        n = o.name
        wall = n.startswith(tag) and ('墙' in n or '柱网' in n)
        wall |= floor==2 and n.startswith(('GEO-V6.5 北廊','GEO-V6.6 北廊','GEO-V6.6 东西翼'))
        wall |= floor==1 and n.startswith('GEO-V6.2 W01 北楼梯间')
        shell = any(c.name.startswith(('05.0','V6.5 | 1F','V6.6 | 二层东南')) for c in o.users_collection) and '轿厢' not in n
        if not (wall or shell):
            continue
        z0,z1 = BASE[floor-1],SOFFIT[floor-1]
        for b in boxes(o):
            if b.hi[2]<z0+.03 or b.lo[2]>z1-.03:
                continue
            size = [b.hi[i]-b.lo[i] for i in range(3)]
            if shell and (min(size[:2])<.02 or size[2]<.3 or max(size[:2])<.11):
                continue
            if b.hi[1]<-.2 or b.lo[1]>62.7:
                continue
            out.append(b)
    return out


def fillers(floor,solids):
    """Close the square notch where two wall axes end on one corner, and the
    slot left between a wall end and the facade."""
    z0,z1 = BASE[floor-1],SOFFIT[floor-1]
    z = z0+3.2
    live = [s for s in solids if s.lo[2]<z<s.hi[2] and s.name!='高窗']
    def inside(x,y):
        return any(s.lo[0]-.0005<x<s.hi[0]+.0005 and s.lo[1]-.0005<y<s.hi[1]+.0005 for s in live)
    out = []
    for s in live:
        # Edge columns stand 5 to 45 mm clear of the gable plane.
        if '柱网' in s.name:
            for a,b in ((.21,s.lo[0]),(s.hi[0],77.59)):
                if .001<b-a<.06:
                    out.append(Solid('filler','',(a,s.lo[1],z0),(b,s.hi[1],z1),False))
    for s in live:
        if not any(k in s.name for k in ('GEO-V4','补墙','东西翼')) or '柱网' in s.name:
            continue
        w,d = s.hi[0]-s.lo[0],s.hi[1]-s.lo[1]
        if abs(min(w,d)-.19)>.002:
            continue
        ax = 0 if w>d else 1
        for sg in (-1,1):
            end = s.hi[ax] if sg>0 else s.lo[ax]
            c = (s.lo[1-ax]+s.hi[1-ax])/2
            def at(t,off):
                p = [0,0]
                p[ax],p[1-ax] = end+sg*t,c+off
                return inside(*p)
            if at(.004,-.05) and at(.004,.05):
                continue
            reach = None
            for i in range(1,51):
                t = i*.01
                if at(t,-.05) and at(t,.05) :
                    reach = t
                    break
            # A perpendicular wall ending on the same axis fills half the notch.
            if reach is None and (at(.05,-.094) or at(.05,.094) or at(-.05,-.11) or at(-.05,.11)):
                reach = .095
            if not reach:
                continue
            lo,hi = list(s.lo),list(s.hi)
            lo[ax],hi[ax] = (end,end+reach) if sg>0 else (end-reach,end)
            lo[2],hi[2] = z0,z1
            out.append(Solid('filler',s.mat,tuple(lo),tuple(hi),False))
    return out


def snap(solids):
    """Facade blocks step by a few millimetres. Bring each step to its innermost face."""
    shell = [s for s in solids if s.name.startswith(('GEO-STREAM','GEO-南立面'))]
    table = []
    for ax in (0,1):
        values = sorted({v for s in shell for v in (s.lo[ax],s.hi[ax])})
        group,out = [],{}
        for v in values+[1e9]:
            if group and v-group[-1]>.008:
                mid = 39. if ax==0 else 30.
                out.update(dict.fromkeys(group,group[-1] if group[0]<mid else group[0]))
                group = []
            group.append(v)
        table.append(out)
    def fix(s):
        lo,hi = ((table[0][p[0]],table[1][p[1]],p[2]) for p in (s.lo,s.hi))
        return s._replace(lo=lo,hi=hi) if hi[0]-lo[0]>.001 and hi[1]-lo[1]>.001 else s
    keep = {id(s) for s in shell}
    return [fix(s) if id(s) in keep else s for s in solids]


def slabs(floor):
    names = [f'GEO-V4 {f}F | 主楼板与留洞' for f in (floor,floor+1)]
    return [b for o in bpy.context.scene.objects if o.name in names for b in boxes(o)]


def axis(values,lo,hi,step):
    vs = sorted(v for v in values if lo<v<hi)
    out = [lo]
    for v in vs+[hi]:
        if v-out[-1]<.0015:
            continue
        n = int(np.ceil((v-out[-1])/step-1e-9))
        a = out[-1]
        out.extend(a+(v-a)*(i+1)/n for i in range(n))
    return np.array(out)


class Plan:
    def __init__(self,floor,base,slabs):
        self.floor = floor
        self.z0,self.z1 = BASE[floor-1],SOFFIT[floor-1]
        self.ffl = self.z0+LIFT
        fresh = missing(floor)
        base = [s for s in snap(base) if not wrong(floor,s.name,s.lo,s.hi)]+(northwest() if floor==1 else [])
        both,pieces,self.gone = glaze(floor,base+fresh)
        keep = {id(s) for s in both}
        fresh = [s for s in fresh if id(s) in keep]+pieces
        self.solids = [s for s in base if id(s) in keep]+fresh
        extra = fillers(floor,self.solids)
        self.added,self.solids = fresh+extra,self.solids+extra
        ex,ey = (list(v) for v in FINISHED[floor])
        for a,w,u,v in ACCENT[floor]:
            if a=='H':
                ex += [X(u),X(v)]
        b = [(*s.lo[:2],*s.hi[:2]) for s in self.solids+slabs]+INSIDE[floor]+[t[:4] for t in tiers(floor)]
        self.xs = axis([v for r in b for v in (r[0],r[2])]+ex,-.6,78.4,STEP)
        self.ys = axis([v for r in b for v in (r[1],r[3])]+ey,-.6,63.,STEP)
        self.cx,self.cy = (self.xs[1:]+self.xs[:-1])/2,(self.ys[1:]+self.ys[:-1])/2
        z = self.z0+3.2
        self.wall = np.zeros((len(self.cx),len(self.cy)),bool)
        for s in self.solids:
            if s.lo[2]<z<s.hi[2]:
                self.wall[self.span(s.lo[0],s.hi[0],0),self.span(s.lo[1],s.hi[1],1)] = True
        self.inside = np.zeros_like(self.wall)
        for r in INSIDE[floor]:
            self.inside[self.span(r[0],r[2],0),self.span(r[1],r[3],1)] = True
        self.label()
        self.volume()

    def volume(self):
        zs = [self.z0,self.z0+LIFT,self.z1]+[v for s in self.solids for v in (s.lo[2],s.hi[2]) if self.z0+.02<v<self.z1-.02]+[self.ffl+v for v in (2.4,3.0)]
        self.zs = axis(zs,self.z0,self.z1,9)
        self.cz = (self.zs[1:]+self.zs[:-1])/2
        shape = (*self.wall.shape,len(self.cz))
        self.solid,self.clear = np.zeros(shape,bool),np.zeros(shape,bool)
        for s in self.solids:
            k = slice(int(np.searchsorted(self.cz,s.lo[2])),int(np.searchsorted(self.cz,s.hi[2])))
            (self.clear if s.clear else self.solid)[self.span(s.lo[0],s.hi[0],0),self.span(s.lo[1],s.hi[1],1),k] = True
        self.level = np.zeros(self.wall.shape)
        for a,b,c,d,h in tiers(self.floor):
            self.level[self.span(a,c,0),self.span(b,d,1)] = h
        self.level[self.lab<1] = 0

    def layer(self,h):
        return int(np.searchsorted(self.zs,self.ffl+h)-1)

    def doorways(self):
        # Wall cells carried by a header, open at handle height on both sides.
        k = self.layer(1.1)
        gap = self.wall & ~self.solid[:,:,k] & ~self.clear[:,:,k]
        seen = np.zeros_like(gap)
        for i,j in zip(*np.nonzero(gap)):
            if seen[i,j]:
                continue
            stack,cells = [(i,j)],[]
            seen[i,j] = True
            while stack:
                a,b = stack.pop()
                cells.append((a,b))
                for c,d in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if 0<=c<gap.shape[0] and 0<=d<gap.shape[1] and gap[c,d] and not seen[c,d]:
                        seen[c,d] = True
                        stack.append((c,d))
            ii,jj = zip(*cells)
            l,r,b,t = self.xs[min(ii)],self.xs[max(ii)+1],self.ys[min(jj)],self.ys[max(jj)+1]
            ax = 'H' if r-l>t-b else 'V'
            if abs(min(r-l,t-b)-.19)>.004 or max(r-l,t-b)<.6:
                continue
            x,y = (l+r)/2,(b+t)/2
            lo,hi = (self.at(x,b-.02),self.at(x,t+.02)) if ax=='H' else (self.at(l-.02,y),self.at(r+.02,y))
            yield ax,(l,b,r,t),lo,hi

    def rects(self,mask):
        # Disjoint rectangles covering a cell mask. Grow the long way first.
        left = mask.copy()
        for i,j in zip(*np.nonzero(mask)):
            if not left[i,j]:
                continue
            a = i
            while a+1<mask.shape[0] and left[a+1,j]:
                a += 1
            b = j
            while b+1<mask.shape[1] and left[i:a+1,b+1].all():
                b += 1
            left[i:a+1,j:b+1] = False
            yield self.xs[i],self.ys[j],self.xs[a+1],self.ys[b+1]

    def span(self,a,b,ax):
        c = (self.cx,self.cy)[ax]
        return slice(int(np.searchsorted(c,a)),int(np.searchsorted(c,b)))

    def label(self):
        lab = np.where(self.wall,-1,np.where(self.inside,0,-2))
        n = 0
        for i,j in zip(*np.nonzero(lab==0)):
            if lab[i,j]:
                continue
            n += 1
            stack = [(i,j)]
            lab[i,j] = n
            while stack:
                a,b = stack.pop()
                for c,d in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if 0<=c<lab.shape[0] and 0<=d<lab.shape[1] and lab[c,d]==0:
                        lab[c,d] = n
                        stack.append((c,d))
        self.lab = lab
        area = np.outer(np.diff(self.xs),np.diff(self.ys))
        self.rooms = {}
        for k in np.unique(lab):
            if k>0:
                i,j = np.nonzero(lab==k)
                self.rooms[int(k)] = (float(area[lab==k].sum()),(self.xs[i.min()],self.ys[j.min()],self.xs[i.max()+1],self.ys[j.max()+1]))

    def at(self,x,y):
        i,j = np.searchsorted(self.xs,x)-1,np.searchsorted(self.ys,y)-1
        return int(self.lab[i,j])


class Scan:
    """One tree over every visible mesh near a floor. scene.ray_cast walks all
    objects for each ray, which is far too slow for a cell-by-cell survey."""
    def __init__(self,floor):
        z0,z1 = BASE[floor-1]-1.2,SOFFIT[floor-1]+9
        verts,faces,self.owner = [],[],[]
        turn = TURN.transposed()
        # The campus file also holds footbridges whose ends reach into the west gable.
        # Only the building's own parts decide, so both files get the same finishes.
        own = next(c for c in bpy.data.collections if c.name.startswith('05 | STREAM'))
        for o in own.all_objects:
            if o.type!='MESH' or o.name.startswith(('GEO-V6.7','SM_V67')) or not o.visible_get():
                continue
            corner = [o.matrix_world@Vector(c) for c in o.bound_box]
            if max(c.z for c in corner)<z0 or min(c.z for c in corner)>z1:
                continue
            n = len(verts)
            m = o.matrix_world
            verts.extend(turn@(m@v.co)+Vector((70,-50,0)) for v in o.data.vertices)
            for p in o.data.polygons:
                faces.append([n+i for i in p.vertices])
                self.owner.append(o.name)
        self.tree = BVHTree.FromPolygons(verts,faces)


def cast(scan,p,d,dist):
    q,_,i,_ = scan.tree.ray_cast(Vector(p),Vector(d),dist)
    return ('',None) if q is None else (scan.owner[i],q)


def faces(plan,room,bare,head,tone=lambda *a:False):
    """Vertical runs bounding one room. Each row is (axis, side, plane, a, b,
    layers, level, start, stop). start/stop tell how the run meets its neighbour:
    'in' corner, 'out' corner, 'door' jamb or ''. side points into the room.
    The last item is the accent flag."""
    here = plan.lab==room
    top = plan.layer(head-.01)+1
    for ax in (0,1):
        for side in (1,-1):
            lab = here if ax==1 else here.T
            solid = plan.solid[:,:,:top] if ax==1 else plan.solid[:,:,:top].transpose(1,0,2)
            level = plan.level if ax==1 else plan.level.T
            along,cross = (plan.xs,plan.ys) if ax==1 else (plan.ys,plan.xs)
            n,m = lab.shape
            for j in range(m):
                q = j-side
                if not 0<=q<m or not lab[:,j].any():
                    continue
                keys = []
                for i in range(n):
                    hit = solid[i,q]&~solid[i,j] if lab[i,j] else None
                    ok = hit is not None and hit.any()
                    mark = False
                    if ok:
                        k = int(np.argmax(hit*np.diff(plan.zs[:top+1])))
                        z = plan.cz[k]
                        c = (along[i]+along[i+1])/2
                        w = cross[j] if side>0 else cross[j+1]
                        at = (float(c),float(w)) if ax==1 else (float(w),float(c))
                        ok = bare(at,ax,side,z)
                        mark = tone(*at,ax)
                    keys.append((tuple(int(v) for v in np.nonzero(hit)[0]),round(float(level[i,j]),3),mark) if ok else None)
                i = 0
                while i<n:
                    if keys[i] is None:
                        i += 1
                        continue
                    e = i
                    while e+1<n and keys[e+1]==keys[i]:
                        e += 1
                    def meet(t,inner):
                        if not 0<=t<n:
                            return 'in'
                        if not lab[t,j]:
                            return 'in'
                        low = plan.layer(1.1)
                        wall = solid[t,q]
                        beam = wall[min(plan.layer(2.9),top-1)]
                        if solid[inner,q,low] and not wall[low] and beam:
                            return 'door'
                        if not solid[inner,q,low] and wall[low] and solid[inner,q,min(plan.layer(2.9),top-1)]:
                            return 'jamb'
                        return 'out' if not wall.any() else ''
                    yield (ax,side,float(cross[j] if side>0 else cross[j+1]),float(along[i]),float(along[e+1]),
                           keys[i][0],keys[i][1],meet(i-1,i),meet(e+1,e),keys[i][2])
                    i = e+1
