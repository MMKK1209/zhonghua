"""V6.8.6. Preserve the five north grid joints. Terminate the V5 rails at their posts."""
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_8_5 import ROOT, STEMS, NEW as OLD, read, path, local
from stream_v6_8_1 import UV, project, unfold
from stream_v6 import world
from stream_v6_8_2 import solid

NEW = 'V6_8_6'
OUT = ROOT/'previews'/NEW
METAL = '分格立柱 · 夹具与圆扶手'
GLASS = '分片玻璃 · 青灰端面'
Z = {2:9.15,3:13.65,4:18.15}
CY = 20.70+(938.5-677.5)*9.6/130.4
EDGE = 20.70+(938.5-680)*9.6/130.4
POSTS = {2:[38.88],3:[38.88],4:[29.28,38.88,48.48]}
NOTE = '北侧板边按图保留上下同轴柱。主板边只覆盖柱顶一部分，白色封边另计。修整栏板、扶手、五金与二层转角收边。端板尺寸为建模估值。'


def name(f,kind):
    return f'GEO-V5 {f}F | {kind}'


FASCIA = '回廊与桥侧 · 白色封边和栏座'
TRIMS = ['GEO-V6.1 2F | 回廊下缘'+k for k in ('阴缝','压边')]
CHANGED = {name(f,k) for f in Z for k in (METAL,GLASS)} | {name(2,FASCIA),*TRIMS}
# Local abutments: axis, direction away from the column, finish plane,
# centre on the transverse axis at the finish, transverse slope, glass panel start.
D = (918-805)/(934-680)
ENDS = {
    2:[(1,1,CY+.268,.48+(913-394.5)*9.6/130.4,0,264),
       (0,1,39.148,EDGE,0,276)],
    # At the bridge end, the south side is the bare column, without the 3 mm skin.
    3:[(1,-1,CY-.265,.48+(918-394.5)*9.6/130.4+D*(CY-.265-EDGE),D,156),
       (0,-1,38.612,EDGE,0,None)],
    4:[(0,sign,x+sign*.268,EDGE,0,pane) for x,pair in
       zip(POSTS[4],[(564,576),(624,636),(708,720)]) for sign,pane in zip((-1,1),pair)]
}
# Zero-based first faces of isolated old mounting feet, uprights and clamps.
DROP = {
    2:[852,864,870,876,896,908],
    3:[500,512,518,524,2660,2666,2672,2678],
    4:[1804,1816,1822,1828,1834,1846,1986,1998,2004,2010,2016,2028,
       2238,2250,2256,2262,2268,2280]
}


def component(face):
    seen = set(face.verts)
    queue = list(seen)
    while queue:
        v = queue.pop()
        for e in v.link_edges:
            w = e.other_vert(v)
            if w not in seen:
                seen.add(w)
                queue.append(w)
    assert len(seen) in (8,24) and all(e.is_manifold for v in seen for e in v.link_edges)
    return seen


def edit(o,f,metal):
    m = o.data
    assert m.users==1 and list(m.uv_layers.keys())==[UV]
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.faces.ensure_lookup_table()
    source = list(bm.faces)
    inv = o.matrix_world.inverted()
    def at(v):
        return local(o.matrix_world@v.co)
    def get(i):
        return component(source[i])
    def trim(vs,axis,side,value,slope=0):
        # Move an entire end ring parallel to the run. Cut the diagonal bridge
        # against the column plane, not perpendicular to the sloping handrail.
        extreme = min(at(v)[axis]*side for v in vs)
        ring = [v for v in vs if at(v)[axis]*side-extreme<.028]
        assert len(ring)*2==len(vs)
        for v in ring:
            p = at(v)
            p[1-axis] += slope*(value-p[axis])
            p[axis] = value
            v.co = inv@world(p)
        assert max((at(v)[axis]-value)*side for v in vs)>.015
    def plate(axis,sign,plane,center,slope,z,h,w,depth):
        # Back plate against the finish, with an oblique return on the bridge.
        vs=[]
        for level in (z-h/2,z+h/2):
            for u,v in [(0,-w/2),(depth,-w/2),(depth,w/2),(0,w/2)]:
                p = Vector((0,0,level))
                p[axis] = plane+sign*u
                p[1-axis] = center+v+sign*u*slope
                vs.append(bm.verts.new(inv@world(p)))
        for ids in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            if (axis==1) != (sign<0):
                ids = ids[::-1]
            bm.faces.new([vs[i] for i in ids]).material_index=0

    removed = set()
    for i in (DROP[f] if metal else ([828,834] if f==3 else [])):
        vs = get(i)
        assert len(vs)==8 and not removed.intersection(vs)
        assert all(min(abs(at(v).x-x) for x in POSTS[f])<.89 and abs(at(v).y-CY)<.32 for v in vs)
        removed.update(vs)
    if metal:
        if f==4:
            # Split the two continuous tubes into five independent capped runs.
            for i,stops in [(1772,[29.28]),(1894,[38.88,48.48])]:
                vs = get(i)
                assert len(vs)==24
                for x in stops:
                    geom = list(vs)+list({e for v in vs for e in v.link_edges})+list({p for v in vs for p in v.link_faces})
                    rest = {v for v in bmesh.ops.duplicate(bm,geom=geom)['geom'] if isinstance(v,bmesh.types.BMVert)}
                    trim(vs,0,-1,x-.280)
                    trim(rest,0,1,x+.280)
                    vs = rest
        else:
            for i,(axis,side,plane,_,slope,_) in zip({2:[796,882],3:[0,2646]}[f],ENDS[f]):
                trim(get(i),axis,side,plane+side*.012,slope)
            if f==3:
                # Keep the short corner post. Cut only the projecting base flange.
                trim(get(2634),0,-1,38.598)
        for axis,sign,plane,center,slope,pane in ENDS[f]:
            plate(axis,sign,plane,center,slope,Z[f]+1.135,.084,.068 if f==2 and axis==1 else .084,.012)
            if pane is not None:
                plate(axis,sign,plane,center,slope,Z[f]+.636,.816,.043,.018)
        o['立柱数'] -= {2:1,3:1,4:3}[f]
    else:
        for axis,side,plane,_,slope,pane in ENDS[f]:
            if pane is None:
                o['玻璃片数'] -= 1
                continue
            for i in (pane,pane+6):
                trim(get(i),axis,side,plane+side*.018,slope)
    bmesh.ops.delete(bm,geom=list(removed),context='VERTS')
    bm.normal_update()
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.to_mesh(m)
    bm.free()
    m.update()
    m.uv_layers.remove(m.uv_layers[UV])
    project(m)
    unfold(m)
    o['V6.8.6 复核'] = NOTE


def close_corner(o):
    """Butt the two returns at the outside corner instead of stopping on axes."""
    m = o.data
    assert m.users==1
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.faces.ensure_lookup_table()
    def stretch(vs,axis,bounds,value):
        lo,hi=bounds[axis]
        assert abs(lo-value)<.103
        end = [v for v in vs if v.co[axis]==lo]
        assert len(end)==4
        for v in end:
            for loop in v.link_loops:
                for adj in (loop.link_loop_next,loop.link_loop_prev):
                    if adj.vert.co[axis]==hi:
                        for layer in bm.loops.layers.uv.values():
                            a = loop[layer].uv.copy()
                            loop[layer].uv = a+(a-adj[layer].uv)*((lo-value)/(hi-lo))
        for v in end:
            v.co[axis]=value
    for i in ([12,72] if o.name==name(2,FASCIA) else [12]):
        vertical,a,_ = solid(bm,i)
        horizontal,b,_ = solid(bm,i+6)
        assert abs(a[0][0]-b[0][0])>.075
        stretch(horizontal,0,b,a[0][0])
        stretch(vertical,1,a,b[1][1])
    bm.normal_update()
    bm.to_mesh(m)
    bm.free()
    m.update()
    o['V6.8.6 复核'] = '北侧二层内转角封边延至相邻条外沿，端面相接。'


def build(stem):
    s = read(stem, OLD)
    for f in Z:
        for kind in (METAL,GLASS):
            edit(s.objects[name(f,kind)],f,kind==METAL)
        s.objects[f'GEO-V4 {f-1}F | 柱网']['V6.8.6 北侧柱顶'] = NOTE+' 复核 X (m) '+str(POSTS[f])
    for key in [name(2,FASCIA),*TRIMS]:
        close_corner(s.objects[key])
    s.name = stem+' V6.8.6'
    s['版本'] = 'V6.8.6 | 北侧五处板边柱与栏杆交接'
    bpy.data.texts.new('关于模型 | V6.8.6').write(NOTE+'\n平面 stream_68、69、70。主楼板、柱、桥体沿用原位置。检查范围见 previews/V6_8_6。')
    s.render.filepath = '//../../previews/V6_8_6/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem,NEW)),compress=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True,exist_ok=True)
    for stem in STEMS:
        build(stem)
