"""Build models/vegetation/Vegetation_Assets.blend and its GLBs.

    node scripts/vegetation_polyplant.mjs <polyplant checkout> <raw folder>
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/vegetation_assets.py -- <raw folder> [draft]

Trees and ornamental grasses are PolyPlant meshes read from the raw folder.
Hedges, clipped shrubs, the cloud pine and the lawn are made here: a dark shell
with leaf cards over it, using leaf textures painted below.
Metres, Z up, origin on the ground at the centre of each plant.
"""
from pathlib import Path
import json
import math
import sys
import zlib

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT/'models/vegetation'
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
RAW = Path(ARGS[0]).resolve() if ARGS else None
DRAFT = 'draft' in ARGS
RECIPES = json.loads((PACK/'recipes.json').read_text(encoding='utf-8'))
TAU = 2*math.pi

# name: (GLB file, evidence, confidence, what is not confirmed)
OWN = {
    '绿篱_直段1m': ('Hedge_Straight', 'jx02 南院灰绿色绿篱', '外形中，树种低', '树种和高宽没有实测'),
    '绿篱_弧段45度': ('Hedge_Curve45', 'jx02、jx30 南院弧形绿篱', '外形中，半径低', '半径 2 m 为推定，铺放时按现场边线重做'),
    '绿篱_圆头': ('Hedge_End', 'jx02 南院绿篱端头', '外形中', '尺寸没有实测'),
    '地被_绿1m': ('Cover_Green', 'STREAM 南广场夜景、jx14 路边矮绿带', '外形中，树种低', '高度 0.3 m 为推定'),
    '地被_黄绿1m': ('Cover_Yellow', 'jx30、jx32 南院黄绿色地被', '颜色中，树种低', '高度 0.3 m 为推定'),
    '灌木_圆球绿': ('Shrub_Ball_Green', 'jx24 北院圆球灌木', '外形中，树种低', '直径没有实测'),
    '灌木_圆球金边': ('Shrub_Ball_Variegated', 'jx32 南院浅色圆球灌木', '外形中，树种低', '金边叶是按颜色推定'),
    '灌木_圆冠多干': ('Shrub_Round_MultiStem', 'jx02 南院窗前圆冠常绿树', '外形中，树种低', '像桂花，没有核实'),
    '乔木_造型松': ('Tree_CloudPine', 'jx24 北院造型松', '外形中，分层低', '云片数量和位置为推定'),
    '草坪_1m': ('Lawn_1m', 'jx02 南院草坪', '颜色中', '草种没有核实'),
}
EVIDENCE = {
    '乔木_广场树A': ('STREAM 南广场实景里的六棵树、jx14 路边行道树', '外形中，树种低', '按榉树生成，树种和树高没有核实'),
    '乔木_广场树B': ('同广场树A，换一个形状避免重复', '外形中，树种低', '按榉树生成，树种和树高没有核实'),
    '乔木_羽叶树': ('jx02 南院带支撑的羽状叶树', '外形中，树种低', '按黄连木生成，也可能是栾树或无患子'),
    '乔木_粉花树': ('jx04 院子里的粉花树', '花色中，树种低', '按樱花生成，也可能是梅或海棠'),
    '乔木_红枫': ('jx32 南院红叶小树', '外形中，树种中', '树高没有核实'),
    '乔木_低分枝树': ('jx24 北院、jx02 左侧低分枝落叶树', '枝形中，叶低', '照片里都已落叶，叶形为推定；藏起叶子即冬态'),
    '观赏草_芒草': ('jx02 南院高草丛', '外形中，草种低', '也可能是狼尾草类'),
    '观赏草_狼尾草': ('jx30 南院草丛', '外形中，草种低', '草种没有核实'),
    '观赏草_粉黛乱子草': ('jx02 南院紫红色矮草带', '颜色中，草种低', '草种没有核实'),
    '地被_条叶草': ('jx02 南院水边条形叶草丛', '外形中，草种低', '可能是鸢尾或麦冬，没有核实'),
}


def rng(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


# ---------- painted textures: float arrays, row 0 at the bottom ----------

def hexlin(h):
    return np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)])


class Canvas:
    def __init__(self, n, tile=False):
        self.n, self.tile = n, tile
        self.rgb = np.zeros((n, n, 3)); self.a = np.zeros((n, n)); self.nrm = np.zeros((n, n, 3)); self.nrm[..., 2] = 1

    def leaf(self, x, y, angle, length, width, colour, edge=None, power=.75, shade=1.):
        """One leaf from (x, y) towards angle, all in 0..1 units."""
        n = self.n; r = length+width
        x0, x1 = int(math.floor((x-r)*n)), int(math.ceil((x+r)*n)); y0, y1 = int(math.floor((y-r)*n)), int(math.ceil((y+r)*n))
        if not self.tile:
            x0, x1, y0, y1 = max(x0, 0), min(x1, n), max(y0, 0), min(y1, n)
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        dx, dy = (X+.5)/n-x, (Y+.5)/n-y
        c, s = math.cos(angle), math.sin(angle)
        u, v = (dx*c+dy*s)/length, (-dx*s+dy*c)
        w = width/2*np.sin(np.pi*np.clip(u, 0, 1)**1.25)**power
        m = (u > 0) & (u < 1) & (np.abs(v) < w)
        if not m.any():
            return
        u, v, w = u[m], v[m], w[m]; k = v/np.maximum(w, 1e-6)
        col = np.array(colour)[None]*(shade*(.72+.36*u))[:, None]
        if edge is not None:
            t = np.clip((np.abs(k)-.45+.12*np.sin(17*u))/.15, 0, 1)[:, None]
            col = col*(1-t)+np.array(edge)[None]*shade*t
        col *= (1+.10*np.cos((u*9-np.abs(k)*1.5)*TAU))[:, None]
        col = np.where((np.abs(v) < .045*width)[:, None], col*1.35, col)
        ii, jj = Y[m] % n, X[m] % n
        self.rgb[ii, jj] = np.clip(col, 0, 1); self.a[ii, jj] = 1
        side = -.55*k+.25*np.sign(k)
        N = np.stack([-s*side+.15*c, c*side+.15*s, np.ones_like(side)], 1)
        self.nrm[ii, jj] = N/np.linalg.norm(N, axis=1)[:, None]

    def image(self, name, bleed=True):
        rgb = self.rgb.copy()
        if bleed and (self.a > 0).any():
            rgb[self.a == 0] = self.rgb[self.a > 0].mean(0)
        return (make_image(name, np.dstack([rgb, self.a])), make_image(name+'_法线', np.dstack([self.nrm*.5+.5, np.ones_like(self.a)]), False))


def make_image(name, px, colour=True):
    im = bpy.data.images.new(name, px.shape[1], px.shape[0], alpha=True)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(px.astype(np.float32).ravel())
    im.pack()
    return im


def rosette(cv, r, cx, cy, size, leaf, tip, edge=None, wide=.42):
    """Whorls of leaves seen from above, the youngest on top."""
    for ring, (count, length) in enumerate(((8, 1.), (7, .78), (5, .55), (3, .34))):
        base = r.uniform(0, TAU)
        for i in range(count):
            t = ring/3
            col = hexlin(leaf)*(1-t)+hexlin(tip)*t
            L = size*length*r.uniform(.85, 1)
            cv.leaf(cx, cy, base+TAU*i/count+r.uniform(-.2, .2), L, L*wide*r.uniform(.9, 1.1), col*r.uniform(.85, 1.12), None if edge is None else hexlin(edge), shade=.72+.1*ring)


def leaf_textures(name, leaf, tip, edge=None, wide=.42):
    r = rng(name); n = 256 if DRAFT else 512
    card = Canvas(n)
    rosette(card, r, .5, .5, .49, leaf, tip, edge, wide)
    dense = Canvas(n, True); dense.rgb[:] = hexlin(leaf)*.22; dense.a[:] = 1
    for i in range(130):
        rosette(dense, r, r.random(), r.random(), .13*(.8+.3*i/130), leaf, tip, edge, wide)
    return card.image(f'ZB_{name}_叶簇'), dense.image(f'ZB_{name}_密叶', False)


def needle_texture():
    r = rng('松针'); cv = Canvas(256 if DRAFT else 512)
    for i in range(230):
        t = i/230
        cv.leaf(.5+r.normal(0, .02), .5+r.normal(0, .02), r.uniform(0, TAU), .47*r.uniform(.6, 1)*(1-.35*t), .012, hexlin('#2f4a2c')*(1-t)+hexlin('#6f8f4e')*t, power=.4)
    return cv.image('ZB_松针_针簇')


def blossom_texture():
    """Four sprays of small five-petalled flowers, laid out like PolyPlant's 2 x 2 leaf atlas (stem at the top of a cell)."""
    r = rng('粉花'); cv = Canvas(256 if DRAFT else 1024)
    for cell in range(4):
        x0, y0 = .5*(cell % 2), .5*(cell//2)
        cv.leaf(x0+.25, y0+.499, -math.pi/2, .44, .012, hexlin('#5a4038'), power=.2)
        for i in range(13):
            a, d = 2.4*i+cell, .155*math.sqrt((i+.5)/13)
            cx, cy = x0+.25+d*math.cos(a), y0+.24+d*1.15*math.sin(a); R = r.uniform(.048, .062); turn = r.uniform(0, TAU)
            col = hexlin(['#f7cdd8', '#f3b6c8', '#fbe3e8'][r.integers(3)])
            for k in range(5):
                cv.leaf(cx, cy, turn+TAU*k/5, R, R*.95, col*r.uniform(.94, 1.04), power=.55, shade=1.05)
            for k in range(5):
                cv.leaf(cx, cy, turn+TAU*k/5+.6, R*.3, .003, hexlin('#d8859a'), power=.3)
    return cv.image('ZB_乔木_粉花树_花簇')


def lawn_textures():
    r = rng('草坪'); n = 512 if DRAFT else 1024
    cv = Canvas(n, True); cv.rgb[:] = hexlin('#3f4d22'); cv.a[:] = 1
    for i in range(9000 if DRAFT else 20000):
        c = hexlin(['#5f7a30', '#6f8a3a', '#7d9444', '#8f9350', '#56702c'][r.integers(5)])
        cv.leaf(r.random(), r.random(), r.uniform(0, TAU), r.uniform(.02, .045), .004, c*r.uniform(.8, 1.1), power=.4)
    tuft = Canvas(256)
    for i in range(34):
        c = hexlin(['#5f7a30', '#7d9444', '#8f9a50'][r.integers(3)])
        tuft.leaf(.5+r.uniform(-.38, .38), 0, math.pi/2+r.uniform(-.35, .35), r.uniform(.5, .97), .045, c, power=.45)
    return cv.image('ZB_草坪_地面', False), tuft.image('ZB_草坪_草叶')


# ---------- materials ----------

def material(name, colour, normal=None, rough=None, mask=False, roughness=.7):
    m = bpy.data.materials.new('ZB_'+name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = roughness; p.inputs['Metallic'].default_value = 0
    p.inputs['Specular IOR Level'].default_value = .3

    def tex(im):
        t = N.new('ShaderNodeTexImage'); t.image = im; return t
    t = tex(colour); vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1
    ab = [s for s in mix.inputs if s.type == 'RGBA']
    L.new(t.outputs['Color'], ab[0]); L.new(vc.outputs['Color'], ab[1])
    L.new(next(s for s in mix.outputs if s.type == 'RGBA'), p.inputs['Base Color'])
    if normal:
        nm = N.new('ShaderNodeNormalMap'); L.new(tex(normal).outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], p.inputs['Normal'])
    if rough:
        sep = N.new('ShaderNodeSeparateColor'); L.new(tex(rough).outputs['Color'], sep.inputs['Color']); L.new(sep.outputs['Green'], p.inputs['Roughness'])
    if mask:
        g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .5
        L.new(t.outputs['Alpha'], g.inputs[0]); L.new(g.outputs[0], p.inputs['Alpha'])
        p.inputs['Thin Wall'].default_value = True; p.inputs['Subsurface Weight'].default_value = .45    # light through the leaves
    m.use_backface_culling = not mask
    return m


# ---------- meshes ----------

class Soup:
    """Triangles with uvs, colours, shading normals and a material index."""
    def __init__(self):
        self.parts = []

    def add(self, co, tri, uv, col, nrm, mat=0):
        self.parts.append([np.asarray(a, d) for a, d in ((co, float), (tri, int), (uv, float), (col, float), (nrm, float))]+[mat])

    def object(self, name, mats):
        base = 0; tris = []; mi = []
        for co, tri, *_, mat in self.parts:
            tris.append(tri+base); mi.append(np.full(len(tri), mat)); base += len(co)
        co, uv, col, nrm = (np.concatenate([p[i] for p in self.parts]) for i in (0, 2, 3, 4))
        tri = np.concatenate(tris); mi = np.concatenate(mi)
        area = np.linalg.norm(np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]), axis=1)
        tri, mi = tri[area > 1e-10], mi[area > 1e-10]
        used, tri = np.unique(tri, return_inverse=True); tri = tri.reshape(-1, 3)
        co, uv, col, nrm = co[used], uv[used], col[used], nrm[used]
        me = bpy.data.meshes.new('ME_'+name)
        me.vertices.add(len(co)); me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.loops.add(tri.size); me.loops.foreach_set('vertex_index', tri.astype(np.int32).ravel())
        me.polygons.add(len(tri)); me.polygons.foreach_set('loop_start', np.arange(0, tri.size, 3, dtype=np.int32))
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', mi.astype(np.int32))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[tri.ravel()].astype(np.float32).ravel())
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
        me.update()
        nrm = nrm/np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        me.polygons.foreach_set('use_smooth', np.ones(len(tri), bool))
        me.normals_split_custom_set_from_vertices(nrm.tolist())
        return bpy.data.objects.new(name, me)


def smooth_normals(co, tri):
    f = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]); f = f/np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]
    key = np.unique(np.round(co, 4), axis=0, return_inverse=True)[1].ravel()
    acc = np.zeros((key.max()+1, 3))
    for i in range(3):
        a, b = (co[tri[:, (i+k) % 3]]-co[tri[:, i]] for k in (1, 2))      # by corner angle, so quad diagonals do not matter
        w = np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), (a*b).sum(1))
        np.add.at(acc, key[tri[:, i]], f*w[:, None])
    n = acc[key]
    return n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def grid(P, flip=False):
    """Triangles for an (a, b, 3) array of points."""
    a, b = P.shape[:2]; i = np.arange(a*b).reshape(a, b)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    return P.reshape(-1, 3), t[:, ::-1] if flip else t


def sample(co, tri, n, r):
    a, b, c = (co[tri[:, i]] for i in range(3))
    f = np.cross(b-a, c-a); area = np.linalg.norm(f, axis=1)
    k = r.choice(len(tri), n, p=area/area.sum()); u, v = r.random(n), r.random(n); s = u+v > 1; u[s], v[s] = 1-u[s], 1-v[s]
    nrm = smooth_normals(co, tri); w = np.c_[1-u-v, u, v]
    N = (nrm[tri[k]]*w[..., None]).sum(1)
    return a[k]+(b-a)[k]*u[:, None]+(c-a)[k]*v[:, None], N/np.linalg.norm(N, axis=1)[:, None], area.sum()


def cards(soup, P, N, size, r, mat, tilt=.5, lift=.12, soft=.75, tint=(.72, 1.18)):
    """Cupped four-triangle rosettes lying over the surface."""
    n = len(P); A = N+r.normal(0, tilt, (n, 3)); A /= np.linalg.norm(A, axis=1)[:, None]
    A += N*np.maximum(.45-(A*N).sum(1), 0)[:, None]; A /= np.linalg.norm(A, axis=1)[:, None]      # no leaf faces inwards
    T = np.cross(A, r.normal(size=(n, 3))); T /= np.linalg.norm(T, axis=1)[:, None]; B = np.cross(A, T)
    s = size*r.uniform(.75, 1.2, n)[:, None]
    quad = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    co = np.stack([P]+[P+s*(x*T+y*B+lift*A) for x, y in quad], 1).reshape(-1, 3)
    uv = np.tile([(.5, .5), (0, 0), (1, 0), (1, 1), (0, 1)], (n, 1))
    tri = (np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)])[None]+5*np.arange(n)[:, None, None]).reshape(-1, 3)
    c = np.repeat(r.uniform(*tint, n)[:, None]*np.array([[1, 1, 1]])+r.normal(0, .035, (n, 3)), 5, 0)
    nr = np.repeat(soft*N+(1-soft)*A, 5, 0)
    soup.add(co, tri, uv, np.clip(c, .3, 1.3), nr, mat)


def boxuv(co, nrm, scale):
    ax = np.abs(nrm).argmax(1); uv = np.where((ax == 0)[:, None], co[:, [1, 2]], np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]]))
    return uv/scale


def shell(soup, co, tri, mat, inset, bright, scale=.55):
    n = smooth_normals(co, tri); f = tri.ravel(); a, b, c = (co[tri[:, i]] for i in range(3))
    face = np.repeat(np.cross(b-a, c-a), 3, 0)          # one projection per triangle, or the texture smears
    soup.add((co-n*inset)[f], np.arange(len(f)).reshape(-1, 3), boxuv(co[f], face, scale), np.full((len(f), 3), bright), n[f], mat)


# ---------- shapes: closed at the sides that show, open where pieces join ----------

def profile(w, h, r=.14, k=4):
    """Hedge cross section from one foot over the top to the other."""
    pts = [(-w/2, 0), (-w/2, (h-r)/2)]
    pts += [(-w/2+r-r*math.cos(t), h-r+r*math.sin(t)) for t in np.linspace(0, math.pi/2, k)]
    pts += [(0, h)]
    pts += [(w/2-r+r*math.sin(t), h-r+r*math.cos(t)) for t in np.linspace(0, math.pi/2, k)]
    return np.array(pts+[(w/2, (h-r)/2), (w/2, 0)])


def sweep(prof, path, tang):
    side = np.c_[tang[:, 1], -tang[:, 0]]
    P = np.zeros((len(path), len(prof), 3))
    P[..., :2] = path[:, None]+prof[None, :, :1]*side[:, None]; P[..., 2] = prof[None, :, 1]
    return grid(P, True)


def hedge(kind, w=.8, h=.75):
    pr = profile(w, h)
    if kind == 'straight':
        x = np.linspace(-.5, .5, 6); return sweep(pr, np.c_[x, 0*x], np.tile([1., 0], (6, 1)))
    if kind == 'curve':
        t = np.linspace(-math.pi/8, math.pi/8, 9); R = 2.
        return sweep(pr, np.c_[R*np.sin(t), R*np.cos(t)-R], np.c_[np.cos(t), -np.sin(t)])
    half = pr[len(pr)//2:]; t = np.linspace(-math.pi/2, math.pi/2, 13)      # round end, joins at x = 0
    P = np.stack([np.stack([half[:, 0]*math.cos(a), half[:, 0]*math.sin(a), half[:, 1]], 1) for a in t])
    return grid(P, True)


def block(w, d, h, r=.06):
    pr = profile(d, h, r, 3); x = np.linspace(-w/2, w/2, 5)
    co, tri = sweep(pr, np.c_[x, 0*x], np.tile([1., 0], (5, 1)))
    for s, i in ((-1, 0), (1, len(x)-1)):          # flat ends
        ring = np.c_[np.full(len(pr), x[i]), -pr[:, 0], pr[:, 1]]; c = np.array([[x[i], 0, h/2]])
        k = len(ring); f = np.array([(k, j, j+1) if s < 0 else (k, j+1, j) for j in range(k-1)]+[(k, k-1, 0) if s < 0 else (k, 0, k-1)])
        co, tri = np.r_[co, ring, c], np.r_[tri, f+len(co)]
    v = np.einsum('ij,ij->i', co[tri[:, 0]]-[0, 0, h/2], np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]))
    tri[v < 0] = tri[v < 0][:, ::-1]
    return co, tri


def ball(rad, centre, seg=16, rings=10, low=-1., bump=.04, seed='球'):
    r = rng(seed); ph = r.uniform(0, TAU, 6)
    lat = np.linspace(math.asin(low), math.pi/2, rings); lon = np.linspace(0, TAU, seg+1)
    U, V = np.meshgrid(lon, lat)
    k = 1+bump*(np.sin(3*U+ph[0])*np.cos(2*V+ph[1])+.6*np.sin(5*U+ph[2])*np.sin(3*V+ph[3]))*np.cos(V)
    P = np.stack([np.cos(V)*np.cos(U)*k*rad[0], np.cos(V)*np.sin(U)*k*rad[1], np.sin(V)*k*rad[2]], -1)+np.array(centre)
    return grid(P.transpose(1, 0, 2))


def tube(soup, pts, radii, mat, sides=8, bark=.35, col=1.):
    pts = np.asarray(pts, float); radii = np.asarray(radii, float)
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
    ref = np.array([1., 0, 0]) if abs(tan[:, 2]).mean() > .5 else np.array([0, 0, 1.])
    A = ref-tan*(tan@ref)[:, None]; A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(tan, A)
    t = np.linspace(0, TAU, sides+1); O = np.cos(t)[None, :, None]*A[:, None]+np.sin(t)[None, :, None]*B[:, None]
    co, tri = grid(pts[:, None]+O*radii[:, None, None], True)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    around = max(1, round(TAU*radii.max()/bark))
    uv = np.stack(np.broadcast_arrays((t/TAU*around)[None], (run/bark)[:, None]), -1).reshape(-1, 2)
    soup.add(co, tri, uv, np.full((len(co), 3), col), O.reshape(-1, 3), mat)


def curve(a, b, bow, n=7):
    t = np.linspace(0, 1, n)[:, None]
    return np.asarray(a)*(1-t)+np.asarray(b)*t+np.asarray(bow)*np.sin(np.pi*t)


# ---------- PolyPlant ----------

def read_image(path, colour):
    im = bpy.data.images.load(str(path)); im.name = 'ZB_'+path.stem
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pack(); im.filepath = ''
    return im


def polyplant_materials(name):
    meta = json.loads((RAW/f'{name}.json').read_text(encoding='utf-8')); out = {}
    for m in meta['materials']:
        maps = {k: read_image(RAW/f"{name}_{m['kind']}_{k}.png", k == 'albedo') for k in m['maps']}
        if name == '乔木_粉花树' and m['kind'] == 'foliage':      # jx04: flowers on bare twigs
            maps = dict(zip(('albedo', 'normal'), blossom_texture()))
        out[m['kind']] = material(f"{name}_{'枝干' if m['kind'] == 'wood' else '叶'}", maps['albedo'], maps.get('normal'), maps.get('orm'), m['kind'] == 'foliage')
    return meta, out


def polyplant(name, meta, mats, lod):
    info = meta['lods'][lod]; data = np.fromfile(RAW/info['file'], np.uint8); objs = []
    for g in info['groups']:
        get = lambda k, w, t=np.float32: np.frombuffer(data, t, g[k][1], g[k][0]).reshape(-1, w)
        turn = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
        uv = get('uvs', 2).astype(float); uv[:, 1] = 1-uv[:, 1]
        co, nr, tri = turn(get('positions', 3)), turn(get('normals', 3)), get('indices', 3, np.uint32).astype(int)
        if g['kind'] == 'foliage':          # a leaf wound against its normal would render black
            back = (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*nr[tri].sum(1)).sum(1) < 0
            tri[back] = tri[back][:, ::-1]
        col = np.ones_like(co) if name == '乔木_粉花树' and g['kind'] == 'foliage' else get('colors', 3)
        s = Soup(); s.add(co, tri, uv, col, nr)
        objs.append(s.object(f"ZB_{name}_LOD{lod}_{'枝干' if g['kind'] == 'wood' else '叶'}", [mats[g['kind']]]))
    return objs


def billboard(name, src):
    """Three crossed planes with the near model rendered from the front."""
    pts = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in src])
    h = pts[:, 2].max(); w = 2*np.abs(pts[:, :2]).max(); size = max(h, w); n = 256 if DRAFT else 512
    sc = bpy.data.scenes.new('卡片'); sc.render.engine = 'CYCLES'; sc.cycles.samples = 16 if DRAFT else 48
    sc.cycles.use_denoising = False
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = n; sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('卡片'); sc.world.use_nodes = True
    next(x for x in sc.world.node_tree.nodes if x.type == 'BACKGROUND').inputs['Color'].default_value = (1, 1, 1, 1)
    next(x for x in sc.world.node_tree.nodes if x.type == 'BACKGROUND').inputs['Strength'].default_value = 1.15
    cam = bpy.data.objects.new('卡片', bpy.data.cameras.new('卡片')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = size
    cam.location = (0, -20, size/2); cam.rotation_euler = (math.pi/2, 0, 0); sc.camera = cam
    for o in [cam, *src]:
        sc.collection.objects.link(o)
    tmp = RAW/'card.png'; sc.render.filepath = str(tmp); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(str(tmp)); px = np.empty(4*n*n, np.float32); im.pixels.foreach_get(px); px = px.reshape(n, n, 4).astype(float)
    bpy.data.images.remove(im)
    solid = px[..., 3] > .3
    px[~solid, :3] = px[solid][:, :3].mean(0); px[..., 3] = np.clip(px[..., 3]*1.6, 0, 1)
    for o in src:
        sc.collection.objects.unlink(o)
    bpy.data.scenes.remove(sc); bpy.data.objects.remove(cam)
    mat = material(f'{name}_卡片', make_image(f'ZB_{name}_卡片', px), mask=True, roughness=.8); s = Soup()
    for i in range(3):
        c, d = math.cos(math.pi*i/3), math.sin(math.pi*i/3)
        co = [(x*c*size, x*d*size, z*size) for x, z in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1))]
        for side, tri in ((1, [(0, 1, 2), (0, 2, 3)]), (-1, [(0, 2, 1), (0, 3, 2)])):      # two skins, so no face shows a flipped normal
            s.add(np.array(co)+[side*d*.001, -side*c*.001, 0], tri, [(0, 0), (1, 0), (1, 1), (0, 1)], np.ones((4, 3)), np.tile([side*d*.3, -side*c*.3, 1.], (4, 1)))
    return [s.object(f'ZB_{name}_LOD1_卡片', [mat])]


# ---------- own plants ----------

def leafy(name, co, tri, mats, lod, size, cover, inset=.05, floor=.05, extra=None, tilt=.5):
    """Shell plus rosettes. cover is card area over surface area."""
    card, dense = mats; s = Soup(); r = rng(name)
    if lod:
        shell(s, co, tri, 1, inset*.3, .95); size *= 1.5; cover *= .6
    else:
        shell(s, co, tri, 1, inset, .42)
    P, N, area = sample(co, tri, max(8, int(cover*sample(co, tri, 1, r)[2]/size**2)), r)
    P = P-N*r.uniform(0, inset, len(P))[:, None]; ok = P[:, 2] > floor
    P, N = P[ok], N[ok]
    cards(s, P, N, size, r, 0, tilt)
    # Leaves near the ground sit in shade.
    part = s.parts[-1]; part[3] = part[3]*np.clip(.6+part[0][:, 2:3]/.5, .6, 1)
    part[0][:, 2] = np.maximum(part[0][:, 2], .005)
    if extra:
        extra(s)
    return [s.object(f'ZB_{name}_LOD{lod}', [card, dense]+([extra.mat] if extra else []))]


def build_own(M):
    out = {}
    H = {'绿篱_直段1m': 'straight', '绿篱_弧段45度': 'curve', '绿篱_圆头': 'end'}
    for name, kind in H.items():
        out[name] = [leafy(name, *hedge(kind), M['绿篱'], k, .12, 2.6) for k in (0, 1)]
    for name, key in (('地被_绿1m', '绿篱'), ('地被_黄绿1m', '黄绿')):
        out[name] = [leafy(name, *block(1, 1, .3), M[key], k, .12, 2.2, tilt=.6) for k in (0, 1)]
    for name, key, rad in (('灌木_圆球绿', '绿篱', .6), ('灌木_圆球金边', '金边', .5)):
        out[name] = [leafy(name, *ball((rad, rad, rad*.92), (0, 0, rad*.86), low=-.9, seed=name), M[key], k, .11, 2.8) for k in (0, 1)]

    def stems(s):
        r = rng('多干')
        for i in range(5):
            a = TAU*i/5+r.uniform(-.3, .3); d = np.array([math.cos(a), math.sin(a)])
            tube(s, curve((*d*.1, 0), (*d*r.uniform(.5, .75), 1.5), (*d*-.06, 0), 6), np.linspace(.05, .028, 6), 2)
    stems.mat = M['枝干']
    name = '灌木_圆冠多干'
    out[name] = [leafy(name, *ball((1.3, 1.3, 1.1), (0, 0, 1.95), 20, 12, bump=.07, seed=name), M['深绿'], k, .17, 2.6, .12, .3, stems) for k in (0, 1)]
    out['乔木_造型松'] = [cloud_pine(M, k) for k in (0, 1)]
    out['草坪_1m'] = [lawn(M, k) for k in (0, 1)]
    return out


def cloud_pine(M, lod):
    name = '乔木_造型松'; s = Soup(); r = rng(name)
    z = np.linspace(0, 2.75, 12); trunk = np.c_[.22*np.sin(z*2.1), .12*np.sin(z*1.7+1)-.1, z]
    tube(s, trunk, np.linspace(.12, .04, 12), 1, 8 if not lod else 5)
    pads = [(.95, 0.4, .62), (1.05, 2.6, .66), (1.4, 4.5, .58), (1.62, 1.3, .55), (1.95, 3.4, .5), (2.15, 5.6, .46), (2.42, 1.9, .38), (2.85, 0, .42)]
    for i, (h, a, rad) in enumerate(pads):
        base = np.array([np.interp(h-.18, z, trunk[:, k]) for k in range(3)])
        reach = 0 if i == len(pads)-1 else .28+rad*.75
        c = base+np.array([math.cos(a)*reach, math.sin(a)*reach, .16])
        if reach:
            tube(s, curve(base, c-(0, 0, .05), (0, 0, -.05), 5), np.linspace(.045, .02, 5), 1, 6 if not lod else 4)
        co, tri = ball((rad, rad*.88, rad*.44), c, 14, 7, seed=f'松{i}', bump=.09)
        shell(s, co, tri, 2, .03 if not lod else .0, .4 if not lod else .8)
        size = .15 if not lod else .3
        P, N, area = sample(co, tri, int((3.2 if not lod else 1.4)*sample(co, tri, 1, r)[2]/size**2), r)
        N = N+(0, 0, .5); N /= np.linalg.norm(N, axis=1)[:, None]
        cards(s, P, N, size, r, 0, .45, .28)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['松针'], M['松皮'], M['松底']])]


def lawn(M, lod):
    name = '草坪_1m'; s = Soup(); r = rng(name)
    P = [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)]
    s.add(P, [(0, 1, 2), (0, 2, 3)], [(x+.5, y+.5) for x, y, _ in P], np.ones((4, 3)), np.tile([0, 0, 1.], (4, 1)), 1)
    if not lod:
        n = 300; c = r.uniform(-.46, .46, (n, 2)); a = r.uniform(0, math.pi, n); w = r.uniform(.05, .08, n); h = r.uniform(.02, .042, n)
        co = np.zeros((n, 4, 3)); d = np.stack([np.cos(a), np.sin(a)], 1)*w[:, None]; lean = r.normal(0, .005, (n, 2))
        co[:, 0, :2], co[:, 1, :2] = c-d/2, c+d/2; co[:, 2, :2], co[:, 3, :2] = c+d/2+lean, c-d/2+lean; co[:, 2:, 2] = h[:, None]
        tint = np.repeat(r.uniform(.8, 1.15, n), 4)[:, None]*np.ones((1, 3)); off = np.stack([d[:, 1], -d[:, 0], 0*a], 1)
        off *= .001/np.linalg.norm(off, axis=1)[:, None]
        for side, face in ((1, [(0, 1, 2), (0, 2, 3)]), (-1, [(0, 2, 1), (0, 3, 2)])):      # two skins, as in billboard()
            tri = (np.array(face)[None]+4*np.arange(n)[:, None, None]).reshape(-1, 3)
            s.add((co+side*off[:, None]).reshape(-1, 3), tri, np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (n, 1)), tint, np.repeat(side*off*600+[0, 0, 1.], 4, 0), 0)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['草叶'], M['草地']])]


def own_materials():
    M = {}
    for key, leaf, tip, edge, wide in (('绿篱', '#587548', '#9db476', None, .62), ('黄绿', '#8c9836', '#d2cd62', None, .62),
                                       ('金边', '#6b8748', '#b1c472', '#e2dca4', .6), ('深绿', '#46653b', '#86a35d', None, .44)):
        c, d = leaf_textures(key, leaf, tip, edge, wide)
        M[key] = (material(key+'_叶簇', *c, mask=True, roughness=.55), material(key+'_密叶', d[0], roughness=.7))
    M['松针'] = material('松针_针簇', *needle_texture(), mask=True, roughness=.65)
    g, t = lawn_textures()
    M['草地'], M['草叶'] = material('草坪_地面', g[0], roughness=.9), material('草坪_草叶', *t, mask=True, roughness=.8)
    dark = Canvas(64, True); dark.rgb[:] = hexlin('#2c4028'); dark.a[:] = 1
    M['松底'] = material('松针_底色', dark.image('ZB_松针_底色', False)[0], roughness=.9)
    M['松皮'] = polyplant_materials('材质_松树皮')[1]['wood']
    return M


# ---------- file ----------

def gpu(scene):
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = kind; p.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'; return kind
    return 'CPU'


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene; sc.name = '植被资产'; gpu(sc); sc.unit_settings.system = 'METRIC'
    assets = bpy.data.collections.new('资产'); sc.collection.children.link(assets)
    made = {}
    for name, r in RECIPES['plants'].items():
        if r.get('mapsOnly'):
            continue
        meta, mats = polyplant_materials(name)
        lods = [polyplant(name, meta, mats, i) for i in range(len(meta['lods']))]
        if len(lods) == 1:
            lods.append(billboard(name, lods[0]))
        origin = f"PolyPlant {RECIPES['commit'][:7]}，{meta['latin']}，MIT"
        made[name] = (r['file'], lods, *EVIDENCE[name], origin)
    M = own_materials(); M['枝干'] = bpy.data.materials['ZB_乔木_羽叶树_枝干']
    for name, lods in build_own(M).items():
        file, *ev = OWN[name]; made[name] = (file, lods, *ev, '自建，scripts/vegetation_assets.py')
    index = []
    for name, (file, lods, basis, trust, open_, origin) in made.items():
        row = {'name': name, 'file': file, 'origin': origin, 'basis': basis, 'confidence': trust, 'unverified': open_, 'lods': []}
        for i, objs in enumerate(lods):
            col = bpy.data.collections.new(f'ZB_{name}_LOD{i}'); assets.children.link(col)
            for o in objs:
                col.objects.link(o)
                o['依据'], o['可信度'], o['未核实'], o['来源'] = basis, trust, open_, origin
            pts = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in objs])
            col.asset_mark(); d = col.asset_data
            d.description = f'{basis}。未核实：{open_}'; d.author = origin; d.catalog_id = CATALOG[name.split('_')[0]]
            for t in ('植被', name.split('_')[0], f'LOD{i}'):
                d.tags.new(t)
            row['lods'].append({'triangles': sum(len(o.data.polygons) for o in objs), 'size': [round(float(x), 3) for x in np.ptp(pts, axis=0)], 'glb': f'glb/{file}_LOD{i}.glb'})
        index.append(row); print(name, [(l['triangles'], l['size']) for l in row['lods']], flush=True)
    return index


CATALOG = {k: f'7c1f0e5a-0000-4000-8000-00000000000{i}' for i, k in enumerate(('乔木', '灌木', '绿篱', '地被', '观赏草', '草坪'), 1)}


def layout():
    """Show every LOD0 in rows; the asset collections themselves stay at the origin."""
    sc = bpy.context.scene; show = bpy.data.collections.new('陈列'); sc.collection.children.link(show)
    rows = [[n for n in RECIPES['plants'] if n.startswith('乔木')]+['乔木_造型松', '灌木_圆冠多干'],
            [n for n in RECIPES['plants'] if n[:3] in ('观赏草', '地被_')]+[n for n in OWN if n not in ('乔木_造型松', '灌木_圆冠多干')]]
    for y, (row, step) in enumerate(zip(rows, (6.5, 3.2))):
        for x, n in enumerate(row):
            e = bpy.data.objects.new('陈列_'+n, None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections[f'ZB_{n}_LOD0']
            e.location = ((x-(len(row)-1)/2)*step, -9*y, 0); show.objects.link(e)
    bpy.context.view_layer.layer_collection.children['资产'].exclude = True


def export(index):
    out = PACK/'glb'; out.mkdir(exist_ok=True); sc = bpy.context.scene
    tmp = bpy.data.scenes.new('导出')
    for row in index:
        for i, l in enumerate(row['lods']):
            for c in list(tmp.collection.children):
                tmp.collection.children.unlink(c)
            tmp.collection.children.link(bpy.data.collections[f"ZB_{row['name']}_LOD{i}"])
            with bpy.context.temp_override(scene=tmp, view_layer=tmp.view_layers[0]):
                bpy.ops.export_scene.gltf(filepath=str(PACK/l['glb']), use_active_scene=True, export_extras=True, export_yup=True, export_animations=False)
    bpy.data.scenes.remove(tmp)


if __name__ == '__main__':
    index = build(); layout()
    if DRAFT:
        bpy.ops.wm.save_as_mainfile(filepath=str(RAW/'draft.blend'))
    else:
        export(index)
        (PACK/'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        names = {v: k for k, v in CATALOG.items()}
        (PACK/'blender_assets.cats.txt').write_text('VERSION 1\n\n'+''.join(f'{i}:植被/{n}:植被-{n}\n' for i, n in names.items()), encoding='utf-8')
        bpy.ops.wm.save_as_mainfile(filepath=str(PACK/'Vegetation_Assets.blend'), compress=True)
