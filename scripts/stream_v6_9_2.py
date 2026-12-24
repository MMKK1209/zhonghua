"""V6.9.2. Outer walls corrected against the photographs and the south elevation, and the bare ceiling in the south lobby.

blender -b ... -P scripts/stream_v6_9_2.py -- STREAM | Zhonghua_Yuhua [dry]

Incremental: reads the V6.9.1 pair, writes only V6_9_2. Building frame, metres, as in the earlier scripts.
Plans stream_69 and stream_70 are read with x = .48+(px-394.5)*9.6/130.4, y = 20.70+(938.5-py)*9.6/130.4.
Where the photographs and the plans disagree (sun fins), the photographs win: agreed with the user on 2026-12-24.
Parts: terrace_v6_9_2.py holds the third and fourth floor terraces, this file everything else.
"""
from collections import defaultdict
import json
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_v6_3_1 import local
from stream_v6 import TURN
from stream_v6_8_1 import PITCH, UV, path, read, unfold
from stream_v6_8_7 import ROOT, reproject
from stream_v6_8_9 import Parts
from stream_v6_9_1 import pieces, points
from tidy_v6_9 import empty_slots

OLD, NEW = 'V6_9_1', 'V6_9_2'
STEMS = 'STREAM', 'Zhonghua_Yuhua'
OUT = ROOT/'previews'/NEW
TAG = 'V6.9.2 复核'
SITE = 'https://www.archiposition.com/items/20230106084609'
PHOTO = f'侯博文摄外立面实景 {SITE}；references/stream_39、40、53、57.jpg'
ELEV = '南立面图 references/zhzx_yuhua_south.jpg'

WHITE, PLASTER = 'ST_涂料_南立面_暖白氟碳铝板', 'ST_涂料_石膏_暖白'
RED, SEAM = 'ST_涂料_南立面_藕红烤漆铝板', 'ST_金属_南立面_金属暗缝'
DARK, GLASS = 'ST_涂料_学习中心_窗框', 'ST_玻璃_透明玻璃'
BRICK, WOOD = 'ST_石材_学习中心_灰砖', 'ST_涂料_学习中心_檐底'
LOUVRE, PAVING = 'ST_金属_折板', 'ST_石材_铺地'
BEIGE, PALE, MESH = 'ST_涂料_侧墙_米灰板', 'ST_涂料_侧墙_灰白板', 'ST_金属_露台_穿孔铝板'
PAINT = 'ST_涂料_白色平整饰面'
GAP = .010                                                    # open joint between metal panels

# ---------------------------------------------------------------- roof edge
HIGH, LOW = 26.488, 24.388                                    # top of the eave at ridges and valleys, unchanged
WEST, EAST, SOUTH, NORTH = -.55, 78.5, -1.0, 63.0             # old centre line of the eave
FOLD = {'S': [(-.55, HIGH), (10.28, LOW), (20.10, HIGH), (33.16, LOW), (49.55, HIGH), (62.45, LOW), (78.5, HIGH)],
        'N': [(-.55, HIGH), (12.51, LOW), (28.90, HIGH), (41.80, LOW), (57.85, HIGH), (67.85, LOW), (78.5, HIGH)],
        'W': [(-1.0, HIGH), (32.565, LOW), (63.0, HIGH)], 'E': [(-1.0, HIGH), (29.993, LOW), (63.0, HIGH)]}
SLOPE = 1.46/6.97                                             # beyond the last fold the roof falls again
DEPTH, LIP = 1.10, .15                                        # whole eave (elevation 1.1 m) and each projecting edge
REACH = .20                                                   # both edges stand this far outside the old centre line
RECESS = dict(S=.42, N=.42, W=.25, E=.22)                     # white boards between them, back from the centre line
INNER = dict(S=.62, N=.62, W=.60, E=.92)                      # inner end of the two edges
SOFFIT = DEPTH-.03                                            # soffit below the eave top


def level(side, t):
    """Top of the eave at t metres along one side."""
    f = FOLD[side]
    if t < f[0][0]:
        return f[0][1]-(f[0][0]-t)*SLOPE
    if t > f[-1][0]:
        return f[-1][1]-(t-f[-1][0])*SLOPE
    for (a, u), (b, v) in zip(f, f[1:]):
        if t <= b:
            return u+(v-u)*(t-a)/(b-a)


def along(side, x, y):
    """The folds run diagonally over the roof: position on the eave line with the same height."""
    return x+6.97*(y+1)/21.6 if side == 'S' else x-7.36*(63-y)/22.8


def soffit(x, y, side='S'):
    return level(side, along(side, x, y))-SOFFIT


def cuts(a, b, step, extra=()):
    """Panel joints from a to b about step apart, always one at each extra position."""
    marks = [a]+sorted(e for e in extra if a+.05 < e < b-.05)+[b]
    out = [a]
    for u, v in zip(marks, marks[1:]):
        n = max(1, round((v-u)/step))
        out += [u+(v-u)*i/n for i in range(1, n+1)]
    return out


class Build(Parts):
    def solid(self, mat, low, high):
        """Closed body between two rings of any length, each ring in one plane or a quad."""
        if len(low) == 4:
            return self.hexa(mat, low, high)
        if mat not in self.names:
            self.names.append(mat)
        a, b = [[self.bm.verts.new(p) for p in ring] for ring in (low, high)]
        n = len(a)
        faces = [self.bm.faces.new(a), self.bm.faces.new(b)]
        faces += [self.bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])) for i in range(n)]
        for f in faces:
            f.material_index = self.names.index(mat)

    def slab(self, mat, ring, z0, z1):
        """Plan ring with heights given as numbers or as functions of (x, y)."""
        f, g = [z if callable(z) else (lambda x, y, z=z: z) for z in (z0, z1)]
        self.solid(mat, [(x, y, f(x, y)) for x, y in ring], [(x, y, g(x, y)) for x, y in ring])

    def bar(self, mat, a, b, half, z0, z1):
        """Upright board on a plan line."""
        a, b = Vector(a[:2]), Vector(b[:2])
        n = Vector((-(b-a).y, (b-a).x)).normalized()*half
        self.slab(mat, [a+n, b+n, b-n, a-n], z0, z1)

    def tiles(self, mat, ring, origin, u, du, dv, z0, z1, gap=GAP):
        """Plan ring covered with a turned grid of boards, open joints between them."""
        u = Vector(u).normalized()
        v = Vector((-u.y, u.x))
        o = Vector(origin)
        q = [((Vector(p)-o).dot(u), (Vector(p)-o).dot(v)) for p in ring]
        lo, hi = [[f(p[i] for p in q) for i in (0, 1)] for f in (min, max)]
        n = 0
        for i in range(int(np.floor(lo[0]/du)), int(np.ceil(hi[0]/du))):
            for j in range(int(np.floor(lo[1]/dv)), int(np.ceil(hi[1]/dv))):
                r = clip(q, i*du+gap/2, (i+1)*du-gap/2, j*dv+gap/2, (j+1)*dv-gap/2)
                if len(r) > 2 and abs(area(r)) > .004:
                    self.slab(mat, [o+u*a+v*b for a, b in r], z0, z1)
                    n += 1
        return n


def area(r):
    return sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(r, r[1:]+r[:1]))/2


def clip(ring, x0, x1, y0, y1):
    """Convex or simple ring cut by a rectangle."""
    for axis, value, sign in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for p, q in zip(ring, ring[1:]+ring[:1]):
            a, b = (p[axis]-value)*sign, (q[axis]-value)*sign
            if a >= 0:
                out.append(p)
            if a*b < 0:
                t = a/(a-b)
                out.append(tuple(p[i]+(q[i]-p[i])*t for i in (0, 1)))
        ring = [p for i, p in enumerate(out) if (Vector(p)-Vector(out[i-1])).length > 1e-5]
        if len(ring) < 3:
            return []
    return ring


def make(P, name, col, origin, sure, unknown, source, old=None):
    """New object. The earlier style of name lets the inherited checks see it."""
    P.bm.normal_update()
    o = P.make(name, bpy.data.collections[col], origin, sure, unknown, source)
    assert o.name == name, (o.name, name)
    del o['V6.8.9 复核']
    o[TAG] = '新建'
    o.data.name = 'ME_'+name[3:]
    o['旧名'] = old or 'GEO-V6.9.2 '+name[3:].replace('_', ' | ', 1)
    return o


def refill(name, P, note):
    """Keep the object, its place and its earlier name, replace its mesh."""
    o = bpy.data.objects[name]
    keep = o.data
    q = P.make('~', o.users_collection[0], tuple(local(o.matrix_world.translation)), '', '', '')
    m = q.data
    m.transform(o.matrix_world.inverted()@q.matrix_world)
    bpy.data.objects.remove(q)
    o.data = m
    title, old = keep.name, keep.get('旧名')
    bpy.data.meshes.remove(keep)
    m.name = title
    if old:
        m['旧名'] = old
    reproject(m)
    m.calc_loop_triangles()
    unfold(m)
    o[TAG] = note
    return o


class Old:
    """One existing object, its closed parts measured in the building frame."""

    def __init__(self, name):
        self.o = bpy.data.objects[name]
        m = self.m = self.o.data
        assert m.users == 1, name
        self.p = (points(self.o)@np.array(TURN)[:3, :3])-[-70, 50, 0]
        self.part = pieces(m)
        self.mat = {}
        for f in m.polygons:
            self.mat.setdefault(int(self.part[f.vertices[0]]), m.materials[f.material_index].name)
        self.box = {int(k): (self.p[self.part == k].min(0), self.p[self.part == k].max(0)) for k in np.unique(self.part)}

    def find(self, test, count=None):
        out = [k for k, (lo, hi) in self.box.items() if test(lo, hi, self.mat.get(k, ''))]
        assert out and (count is None or len(out) == count), (self.o.name, len(out), count)
        return out

    def note(self, text):
        self.o[TAG] = '；'.join(filter(None, (self.o.get(TAG), text)))

    def paint(self, keys, name):
        m = self.m
        if name not in m.materials:
            m.materials.append(bpy.data.materials[name])
        slot = m.materials.find(name)
        for f in m.polygons:
            if int(self.part[f.vertices[0]]) in keys:
                f.material_index = slot

    def drop(self, keys):
        """Delete parts. All other faces keep their data."""
        bm = bmesh.new()
        bm.from_mesh(self.m)
        bm.verts.ensure_lookup_table()
        gone = np.flatnonzero(np.isin(self.part, list(keys)))
        bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in gone], context='VERTS')
        bm.to_mesh(self.m)
        bm.free()
        self.m.update()

    def trim(self, keys, planes):
        """Cut parts by planes (point, normal), remove the side the normal points to and close the cut."""
        bm = bmesh.new()
        bm.from_mesh(self.m)
        bm.verts.ensure_lookup_table()
        mark = bm.verts.layers.int.new('part')
        for v, k in zip(bm.verts, self.part):
            v[mark] = 1 if int(k) in keys else 0
        inv = self.o.matrix_world.inverted()
        turn = inv.to_3x3()@TURN
        for co, no in planes:
            q = inv@(TURN@(Vector(co)+Vector((-70, 50, 0))))
            verts = [v for v in bm.verts if v[mark]]
            geom = verts+list({e for v in verts for e in v.link_edges})+list({f for v in verts for f in v.link_faces})
            r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=q, plane_no=(turn@Vector(no)).normalized(), clear_outer=True)
            for x in r['geom_cut']:
                if isinstance(x, bmesh.types.BMVert):
                    x[mark] = 1
            edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
            if edges:
                bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        bmesh.ops.dissolve_degenerate(bm, edges=list({e for v in bm.verts if v[mark] for e in v.link_edges}), dist=1e-5)
        bm.verts.layers.int.remove(mark)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        bad = [e for e in bm.edges if not e.is_manifold]
        assert not bad, (self.o.name, len(bad))
        bm.to_mesh(self.m)
        bm.free()
        reproject(self.m)
        self.m.calc_loop_triangles()
        unfold(self.m)
        self.m.update()


# ---------------------------------------------------------------- materials
def materials(log):
    """Brick joints on the metric UV layer, the two side panel colours and the perforated sheet."""
    m = bpy.data.materials[BRICK]
    like = next(n for n in bpy.data.materials['ST_石材_南立面_青灰面砖'].node_tree.nodes if n.type == 'TEX_BRICK')
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in list(nt.nodes):
        if n not in (b, out):
            nt.nodes.remove(n)
    uv, scale, brick, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
    uv.uv_map = UV
    scale.inputs['Scale'].default_value = (PITCH,)*3            # UV units to metres
    for k in ('Color1', 'Color2', 'Mortar', 'Scale', 'Mortar Size', 'Mortar Smooth', 'Bias', 'Brick Width', 'Row Height'):
        brick.inputs[k].default_value = like.inputs[k].default_value
    for k in ('Color1', 'Color2', 'Mortar'):                  # a little lighter, matched to the white boards in photograph 32
        brick.inputs[k].default_value = [v*1.25 for v in like.inputs[k].default_value[:3]]+[1]
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .36, .008
    b.inputs['Roughness'].default_value = m.roughness = .76
    for i, n in enumerate((uv, scale, brick, bump)):
        n.location = (-900+220*i, -100)
    link = nt.links.new
    link(uv.outputs[0], scale.inputs[0])
    link(scale.outputs[0], brick.inputs[0])
    link(brick.outputs['Color'], b.inputs['Base Color'])
    link(brick.outputs['Fac'] if 'Fac' in brick.outputs else brick.outputs[1], bump.inputs['Height'])
    link(bump.outputs[0], b.inputs['Normal'])
    m[TAG] = '补砖缝，砖格与南面底层相同（245 × 67 mm，推定），按米制 UV 生成'
    m['映射说明'] = f'{UV} · 程序砖缝'
    log['materials'].append(BRICK)

    for name, colour in ((BEIGE, (.50, .43, .39)), (PALE, (.74, .77, .80))):
        q = bpy.data.materials[WHITE].copy()
        q.name = name
        q['旧名'] = 'V6.9.2 | '+name.split('_')[-1]
        next(n for n in q.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*colour, 1)
        q.diffuse_color = (*colour, 1)
        q[TAG] = f'照片目测取色 {SITE}'
        log['materials'].append(name)

    q = bpy.data.materials.new(MESH)
    q['旧名'], q['V681 类别'], q['映射说明'] = 'V6.9.2 | 穿孔铝板', '金属', f'{UV} · 0.16 m，孔为透明贴图'
    q[TAG] = '孔径 12 mm、孔距 20 mm 错排为推定，照片和立面图看不清孔径'
    q.use_nodes = True
    nt = q.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value = q.diffuse_color = (.86, .87, .87, 1)
    b.inputs['Roughness'].default_value = q.roughness = .42
    im = holes()
    uv, scale, tex = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexImage'))
    clear, mix = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader')
    uv.uv_map, tex.image = UV, im
    scale.inputs['Scale'].default_value = (PITCH/.16,)*3
    for n, x, y in ((uv, -900, 250), (scale, -700, 250), (tex, -450, 250), (clear, 50, 250), (mix, 380, 130), (out, 620, 130)):
        n.location = (x, y)
    link = nt.links.new
    link(uv.outputs[0], scale.inputs[0])
    link(scale.outputs[0], tex.inputs[0])
    link(tex.outputs['Color'], mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(b.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    log['materials'].append(MESH)


def holes(size=512, metres=.16, pitch=.02, radius=.006):
    """White metal, black holes, staggered rows. One tile repeats without a seam."""
    y, x = (np.mgrid[0:size, 0:size]+.5)*metres/size
    a = np.ones((size, size))
    for dx, dy in ((0, 0), (pitch/2, pitch)):                # two interleaved square lattices, 45 degree stagger
        u = (x-dx+pitch/2) % pitch-pitch/2
        v = (y-dy+pitch) % (2*pitch)-pitch
        a = np.minimum(a, np.clip((np.hypot(u, v)-radius)/(metres/size)+.5, 0, 1))
    im = bpy.data.images.new('穿孔铝板_孔', size, size, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = a[..., None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


# ---------------------------------------------------------------- eave
def edge_point(side, t, off, corner=None):
    """Plan point t along a side, off metres outside the old centre line. corner: the other side's offset at a building corner."""
    if side in 'SN':
        y = SOUTH-off if side == 'S' else NORTH+off
        return Vector((t if corner is None else corner, y))
    x = WEST-off if side == 'W' else EAST+off
    return Vector((x, t if corner is None else corner))


def eave(log):
    """Two projecting edges with white boards between them, joints 1.2 m apart (photographs), 1.1 m high (elevation)."""
    r = Old('ST_外立面_折板屋面_斜脊与双层檐口')
    size = lambda lo, hi: sorted((hi-lo)[:2])
    strips = r.find(lambda lo, hi, m: .15 < size(lo, hi)[0] < .41 and size(lo, hi)[1] > 9 and
                    (min(abs(lo[0]+hi[0]-2*WEST), abs(lo[0]+hi[0]-2*EAST)) < .01 or
                     min(abs(lo[1]+hi[1]-2*SOUTH), abs(lo[1]+hi[1]-2*NORTH)) < .01), 48)
    r.drop(strips)
    r = Old(r.o.name)
    r.trim(set(r.box), [((WEST+RECESS['W']+.06, 0, 0), (-1, 0, 0)), ((EAST-RECESS['E']-.06, 0, 0), (1, 0, 0)),
                        ((0, SOUTH+RECESS['S']+.06, 0), (0, -1, 0)), ((0, NORTH-RECESS['N']-.06, 0), (0, 1, 0))])
    r.note('檐口原两道细边和中间的金属板移除，屋面边缘后退到新檐口白板之后')
    log['eave'].append([r.o.name, len(strips), '檐口旧件移除'])

    P = Build()
    limit = dict(S=(WEST, EAST), N=(WEST, EAST), W=(SOUTH, NORTH), E=(SOUTH, NORTH))
    before = dict(S='W', N='W', W='S', E='S')
    after = dict(S='E', N='E', W='N', E='N')
    roles = dict(out=lambda s: REACH, inn=lambda s: -INNER[s], face=lambda s: -RECESS[s], back=lambda s: -RECESS[s]-.03,
                 core=lambda s: -RECESS[s]-.05, out2=lambda s: REACH-.012, inn2=lambda s: -INNER[s]+.012)

    def spot(side, t, role):
        off = roles[role](side)
        for end, other in ((limit[side][0], before[side]), (limit[side][1], after[side])):
            if abs(t-end) < 1e-6:                             # mitre with the neighbouring side
                n = roles[role](other)
                c = {'S': SOUTH-n, 'N': NORTH+n, 'W': WEST-n, 'E': EAST+n}[other]
                return edge_point(side, t, off, c)
        return edge_point(side, t, off)

    def run(side, a, b, first, second, top, bottom, mat):
        za, zb = level(side, a), level(side, b)
        ring = [(spot(side, a, first), za), (spot(side, b, first), zb), (spot(side, b, second), zb), (spot(side, a, second), za)]
        P.solid(mat, [(p.x, p.y, z-bottom) for p, z in ring], [(p.x, p.y, z-top) for p, z in ring])

    for side, folds in FOLD.items():
        marks = [t for t, _ in folds]
        joints = cuts(marks[0], marks[-1], 1.2, marks[1:-1])
        for i, (a, b) in enumerate(zip(joints, joints[1:])):  # dark bodies behind the joints
            if i == 0:                                        # the boards at a mitre are slightly warped: back the joint only
                a = b-.10
            elif i == len(joints)-2:
                b = a+.10
            run(side, a, b, 'out2', 'inn2', .012, LIP-.012, SEAM)
            run(side, a, b, 'out2', 'inn2', DEPTH-LIP+.012, DEPTH-.012, SEAM)
            run(side, a, b, 'back', 'core', LIP-.02, DEPTH-LIP+.02, SEAM)
        for a, b in zip(joints, joints[1:]):
            u = a if a == marks[0] else a+GAP/2
            v = b if b == marks[-1] else b-GAP/2
            run(side, u, v, 'out', 'inn', 0, LIP, WHITE)
            run(side, u, v, 'out', 'inn', DEPTH-LIP, DEPTH, WHITE)
            run(side, u, v, 'face', 'back', LIP, DEPTH-LIP, WHITE)
        log['eave'].append([side, len(joints)-1, 'panels'])
    make(P, 'ST_外立面_檐口_双层挑边与白板', 'ST_外立面', (39, 31, 24), '断面按南立面图总高约 1.1 m 和实景，分缝约 1.2 m',
         '尺寸从图上量取，误差约 5 cm。东、北两面没有立面图，沿用同一断面', f'{ELEV}；{PHOTO}')

    P = Build()
    n = 0
    top = lambda s: (lambda x, y: soffit(x, y, s)+.03)
    low = lambda s: (lambda x, y: soffit(x, y, s))
    for side, mat, x0, x1, y0, y1 in SOFFITS:
        folds = [t for t, _ in FOLD[side]]
        shift = (lambda t, y: t-6.97*(y+1)/21.6) if side == 'S' else (lambda t, y: t+7.36*(63-y)/22.8)
        lines = [-99.]+folds+[199.]
        for a, b in zip(lines, lines[1:]):                    # one plane of the roof at a time
            ring = clip([(shift(a, y0), y0), (shift(b, y0), y0), (shift(b, y1), y1), (shift(a, y1), y1)], x0, x1, y0, y1)
            if len(ring) > 2 and abs(area(ring)) > .01:
                n += P.tiles(mat, ring, (x0, y0), (1, 0), 2.4, 1.2, low(side), top(side), .006)
    make(P, 'ST_外立面_檐底_木色与白色吊板', 'ST_外立面', (39, 31, 24), '木色和白色的分区按实景，标高随新檐口下边',
         '板块分格为推定。原木色檐底留在上方', PHOTO)
    log['eave'].append(['soffit', n, 'boards'])


# side, finish, x0, x1, y0, y1. White above the projecting bays, timber colour over the recesses and along the north side.
SOFFITS = [('S', WHITE, -.20, 10.40, -.42, .90), ('S', WOOD, 10.40, 28.83, -.42, 4.32), ('S', WHITE, 28.83, 39.23, -.42, .90),
           ('S', WOOD, 39.23, 48.04, -.42, 4.30), ('S', WHITE, 48.04, 62.18, -.42, .90), ('S', WOOD, 62.18, 77.60, -.42, 9.08),
           ('N', WOOD, -.20, 77.70, 59.62, 62.42)]


# ---------------------------------------------------------------- projecting bays: ledges, fins, coloured flanks
# number: inner faces, first fin and spacing, count, positions of the box fins, glass plane y, upper tier only beyond x
BAYS = {1: dict(x=(.23, 10.02), first=.42, step=.705, n=13, box=(2, 6, 11), y=0., stop=8.45),
        3: dict(x=(29.23, 38.89), first=.64, step=.673, n=13, box=(3, 7, 11), y=0.),
        5: dict(x=(48.43, 61.79), first=.45, step=.72, n=18, box=(3, 7, 11, 15), y=0.),
        6: dict(x=(62.18, 77.60), first=.50, step=.70, n=21, box=(3, 7, 11, 15, 19), y=8.20)}
BASE, MIDDLE = 13.69, 18.26                                   # top of the lower and middle ledge


def side_lines():
    """Outer faces of the red frame's left wall, for the parts of bay 1 that end against it."""
    from terrace_v6_9_2 import wall_x
    return wall_x


def bays(log):
    wall_x = side_lines()
    fittings = Old('ST_外立面_南立面08_遮阳翼连接件与檐口分缝')
    gone = fittings.find(lambda lo, hi, m: not ('筒灯' in m or hi[2] < 13.2))
    fittings.drop(gone)
    fittings.note('旧竖片的夹件、檐口假缝和侧墙假缝移除，只留挑出体块底面的筒灯与分缝')
    log['bays'].append([fittings.o.name, len(gone), 'fittings removed'])
    for k, b in BAYS.items():
        name = next(o.name for o in bpy.data.objects if o.name.startswith(f'ST_外立面_南面_{k}_'))
        o = Old(name)
        d = lambda lo, hi: hi-lo
        fin = o.find(lambda lo, hi, m: m == PLASTER and d(lo, hi)[0] < .13 and d(lo, hi)[2] < 8 and d(lo, hi)[1] < .95)
        ledge = o.find(lambda lo, hi, m: m == PLASTER and d(lo, hi)[0] > 5 and (abs(d(lo, hi)[1]-1.03) < .02 or abs(d(lo, hi)[1]-.52) < .02), 3)
        o.drop(fin+ledge)
        o.note('竖片、挑板和层间窗间板按实景重做，见「遮阳竖片与挑板」')
        P, y = Build(), b['y']
        x0, x1 = b['x']
        stop = b.get('stop', x1)
        slant = 'stop' in b                                   # lower tier of bay 1 ends inside the red wall
        folds = [t-6.97*(y+1.5)/21.6 for t, _ in FOLD['S']]

        def strip(mat, a, c, y0, y1, z0, z1, gap=GAP, extra=(), step=1.2, wall=False):
            """Boards in a row; the last one may end on the slanting red wall."""
            j = cuts(a, c, step, extra)
            for u, v in zip(j, j[1:]):
                u, v = u+(gap/2 if u > a else 0), v-(gap/2 if v < c else 0)
                ring = [(u, y0), (v, y0), (v, y1), (u, y1)]
                if wall and v == c:
                    ring[1:3] = [(wall_x(y0)+.08, y0), (wall_x(y1)+.08, y1)]
                P.slab(mat, ring, z0, z1)
        end = 8.0 if slant else x1
        # lower ledge, middle ledge and the boards behind them
        strip(WHITE, x0, end, y+.25, y+.82, 13.54, BASE, wall=slant)
        for z0, z1, y0, y1 in ((18.08, MIDDLE, .25, .82), (17.44, 18.08, .76, .94)):
            if slant and z0 > 18:
                strip(WHITE, x0, x1, y+y0, y+y1, z0, z1)
            else:
                strip(WHITE, x0, end, y+y0, y+y1, z0, z1, wall=slant)
        strip(WHITE, x0, x1, y+.76, y+.94, MIDDLE, 18.44)
        # upper ledge under the soffit, following the roof
        under = lambda h: (lambda x, q: soffit(x, q)-h)
        strip(WHITE, x0, x1, y+.27, y+.82, under(.17), under(-.01), extra=folds)
        strip(WHITE, x0, x1, y+.76, y+.82, under(.56), under(.17), extra=folds)
        count = [0, 0]
        for i in range(b['n']):
            x = x0+b['first']+i*b['step']
            box = i in b['box']
            w = .08 if box else .03
            for tier, (z0, z1) in enumerate(((BASE, 18.08), (MIDDLE, None))):
                if tier == 0 and x+w > stop-.05:
                    continue
                f = z1 if z1 else (lambda u, q: soffit(u, q)-.17)
                g = (lambda u, q, f=f: f-.035) if z1 else (lambda u, q: soffit(u, q)-.205)
                ring = [(x-w, y+.30), (x+w, y+.30), (x+w, y+.73), (x-w, y+.73)]
                P.slab(WHITE, ring, z0+.03, f if box else g)
                count[box] += 1
                if not box:                                   # dark bracket at the head, visible in the photographs
                    head = [(x-.022, y+.42), (x+.022, y+.42), (x+.022, y+.70), (x-.022, y+.70)]
                    P.slab(DARK, head, g, f)
                    side = [(x+w, y+.52), (x+w+.05, y+.52), (x+w+.05, y+.70), (x+w, y+.70)]
                    P.slab(DARK, side, (lambda u, q, f=f: (f if not callable(f) else f(u, q))-.16), f)
        make(P, f'ST_外立面_南面_{k}_遮阳竖片与挑板', 'ST_外立面', (x0, y, 18), NOTE_FIN[k][0], NOTE_FIN[k][1],
             f'{PHOTO}；对照 references/stream_69.jpg')
        log['bays'].append([name, len(fin), 'old fins', count[0], 'fins', count[1], 'box fins'])


NOTE_FIN = {1: ('片数和粗细排列按实景正面照片：2、粗、3、粗、4、粗、1', '间距由照片比例推算。三层平面画的是另一种排法，按用户决定以照片为准'),
            3: ('片数和粗细排列按实景正面照片：3、粗、3、粗、3、粗、1', '间距由照片比例推算。三层平面画的是另一种排法，按用户决定以照片为准'),
            5: ('粗细排列按实景：每三片细片一根粗方柱', '照片有树遮挡，共 18 片为推定'),
            6: ('每三片细片一根粗方柱', '照片几乎全被树遮挡，片数和间距按相邻一跨推定')}


def flanks(log):
    """Side walls of the bays: 0.4 m wide fronts (plans) and upright boards in two colours (photographs)."""
    P = Build()
    # old outer face, way out, new outer face, inner face, y range, lowest z, order of the first board
    walls = [(10.26, 1, 10.40, 10.02, (.27, 4.30), 18.17, 0), (28.99, -1, 28.83, 29.23, (.27, 4.28), 13.12, 0),
             (39.13, 1, 39.23, 38.89, (.27, 4.24), 13.12, 0), (48.19, -1, 48.04, 48.43, (.27, 4.24), 13.12, 0),
             (62.03, 1, 62.18, 61.79, (.27, 8.44), 13.12, 0)]
    wide = (.42, .92, .46, .92, .46, .92)
    n = 0
    for face, way, outer, inner, (y0, y1), base, first in walls:
        z = [h for h in (base, 15.90, 18.20, 20.50) if h >= base-.01]
        z = [base]+[h for h in z if h > base+.5]
        t = [y0]
        while t[-1] < y1-.01:
            t.append(min(y1, t[-1]+wide[(len(t)-1) % 2]))
        if t[-1]-t[-2] < .15:
            t.pop(-2)
        skin = outer-way*.025
        a, b = sorted((face, skin))
        top = lambda x, y: soffit(x, y)+.02
        P.slab(SEAM, [(a, y0+.01), (b, y0+.01), (b, y1), (a, y1)], base+.01, top)
        a, b = sorted((skin, outer))
        for i, (u, v) in enumerate(zip(t, t[1:])):
            u, v = u+(GAP/2 if i else 0), v-(GAP/2 if i < len(t)-2 else 0)
            for j, h in enumerate(z):
                last = j == len(z)-1
                colour = (BEIGE, PALE)[(i+last) % 2]          # the top row is staggered, as photographed from the stair landing
                P.slab(colour, [(a, u), (b, u), (b, v), (a, v)], h+(GAP/2 if j else 0), top if last else z[j+1]-GAP/2)
                n += 1
        a, b = sorted((inner, outer))                         # front of the wall
        for j, h in enumerate(z):
            last = j == len(z)-1
            P.slab(WHITE, [(a, y0-.05), (b, y0-.05), (b, y0), (a, y0)], h+(GAP/2 if j else 0), top if last else z[j+1]-GAP/2)
    make(P, 'ST_外立面_挑出体块_侧墙拼色板', 'ST_外立面', (39, 2, 18), '灰白、米灰竖板和错缝按红色楼梯休息台上拍的实景，墙端宽 0.4 m 按平面',
         '板宽由照片比例推算，色值为目测。最西和最东两面侧墙照片没拍全，按同样排法推定', f'{PHOTO}；references/stream_69、70.jpg')
    log['flanks'].append(n)

    # The west end wall of bay 1 is brick in the photographs and hatched as brick on the elevation.
    o = Old('ST_外立面_南面_1_悬挑教室与遮阳翼')
    o.paint(o.find(lambda lo, hi, m: hi[0] < .3 and hi[2]-lo[2] > 10, 1), BRICK)
    o.note('西端墙由白色改为灰砖')
    P = Build()
    P.slab(BRICK, [(-.21, .27), (-.012, .27), (-.012, .338), (-.21, .338)], 13.17, lambda x, y: soffit(x, y)+.02)
    make(P, 'ST_外立面_西山墙_砖墙端补齐', 'ST_外立面', (0, .3, 18), '南立面图西端画砖墙，实景可见', '', f'{ELEV}；{PHOTO}')


# ---------------------------------------------------------------- west gable
def gable(log):
    """White band under the eave and the louvre strip in its white frame, both following the roof."""
    o = Old('ST_外立面_西山墙_深窗洞与灰砖')
    old = o.find(lambda lo, hi, m: hi[1]-lo[1] > 30.9 and hi[1]-lo[1] < 31.1 and lo[2] > 21.7)
    o.drop(old)
    o.note('屋檐下的百叶带移到「西山墙_檐下白板与百叶带」')
    P = Build()
    foot = lambda x, y: level('W', y)-DEPTH                   # underside of the eave
    y0, y1, sill = 18.0, 49.0, 21.74
    w, wide = -.205, .14
    for a, b in ((.27, y0-wide), (y1+wide, 59.55)):           # band, 0.95 m deep with a projecting lower edge
        for u, v in zip(cuts(a, b, 1.2, (32.565,)), cuts(a, b, 1.2, (32.565,))[1:]):
            u, v = u+(GAP/2 if u > a else 0), v-(GAP/2 if v < b else 0)
            P.slab(WHITE, [(w-.07, u), (w, u), (w, v), (w-.07, v)], lambda x, y: foot(x, y)-.85, foot)
            P.slab(WHITE, [(w-.15, u), (w, u), (w, v), (w-.15, v)], lambda x, y: foot(x, y)-.95, lambda x, y: foot(x, y)-.85)
        P.slab(SEAM, [(w-.05, a+.01), (w-.001, a+.01), (w-.001, b-.01), (w-.05, b-.01)],
               lambda x, y: foot(x, y)-.84, lambda x, y: foot(x, y)-.01)
    for a, b in ((y0-wide, y0), (y1, y1+wide)):
        P.slab(WHITE, [(w-.15, a), (w, a), (w, b), (w-.15, b)], sill-wide, foot)
    for u, v in zip(cuts(y0, y1, 2.4), cuts(y0, y1, 2.4)[1:]):
        P.slab(WHITE, [(w-.15, u+GAP/2), (w, u+GAP/2), (w, v-GAP/2), (w-.15, v-GAP/2)], sill-wide, sill)
    for u, v in ((y0, 32.565), (32.565, y1)):                 # dark back
        P.slab(DARK, [(w-.02, u), (w-.001, u), (w-.001, v), (w-.02, v)], sill, foot)
    z, n = sill+.06, 0
    while z < foot(0, y0):
        for lo, hi, side in ((y0, 32.565, -1), (32.565, y1, 1)):
            f = FOLD['W']                                     # where this blade meets the sloping eave
            (a, za), (b, zb) = f[:2] if side < 0 else f[1:]
            t = a+(z+.05+DEPTH-za)/(zb-za)*(b-a)
            u, v = (lo, min(hi, t)) if side < 0 else (max(lo, t), hi)
            if z+.05 < foot(0, 32.565):
                u, v = lo, hi
            if v-u > .1:
                P.hexa(LOUVRE, [(w-.12, u, z-.05), (w-.02, u, z), (w-.02, v, z), (w-.12, v, z-.05)],
                       [(w-.12, u, z-.03), (w-.02, u, z+.02), (w-.02, v, z+.02), (w-.12, v, z-.03)])
                n += 1
        z += .15
    make(P, 'ST_外立面_西山墙_檐下白板与百叶带', 'ST_外立面', (0, 32, 23), '白板、白框和随屋面起伏的百叶带按实景，范围沿用旧模型',
         '白板深度、框宽和百叶间距由照片目测', PHOTO)
    log['gable'] += [len(old), n]


# ---------------------------------------------------------------- south lobby
def lobby(log):
    P = Build()
    P.box(PAINT, 39.10, 48.12, 4.30, 9.62, 8.425, 8.445)
    n = P.tiles('ST_涂料_白色喷涂铝', [(39.10, 4.30), (48.12, 4.30), (48.12, 9.62), (39.10, 9.62)], (38.4, 3.6), (1, 0), 2.4, 1.2, 8.42, 8.425, .004)
    make(P, 'ST_1F_南门厅_前段平顶', 'ST_1F_吊顶与灯具', (43.6, 7, 8.4), '走廊同款白色平顶，补住露出的上层铺地底面',
         '没有南门厅顶棚照片，做法、标高和分格全部为推定，未加灯具', '沿用一层公共走廊做法')
    log['lobby'].append(n)


def build(stem, dry=False):
    import terrace_v6_9_2 as terrace
    s = read(stem, OLD)
    log = defaultdict(list)
    materials(log)
    eave(log)
    bays(log)
    terrace.build(log)
    flanks(log)
    gable(log)
    lobby(log)
    bpy.context.view_layer.update()
    touched = [o for o in s.objects if o.type == 'MESH' and TAG in o.keys()]
    log['slots'] = empty_slots(touched)
    for k, v in log.items():
        print('LOG', k, v, flush=True)
    if dry:
        return s, log
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'changes_{stem}.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    s.name = stem+' V6.9.2'
    s['版本'] = 'V6.9.2 | 南面露台、屋檐、灰砖、侧墙拼色、遮阳竖片与南门厅平顶'
    t = bpy.data.texts.new('关于模型 | V6.9.2')
    t.write('命名沿用 V6.9。改动对象带「V6.9.2 复核」属性，清单见 previews/V6_9_2。\n外立面按实景照片和南立面图修正，推定项写在各对象的「未核实」。\n')
    s.render.filepath = '//../../previews/V6_9_2/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    print('SAVED', stem, flush=True)
    return s, log


if __name__ == '__main__':
    assert bpy.app.background
    build(next(k for k in STEMS if k in sys.argv), 'dry' in sys.argv)
