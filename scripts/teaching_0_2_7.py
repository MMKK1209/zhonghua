"""教学楼单体 0.2.7：从 0.2.6 增量，拆掉 30 道储物间中间的隔墙，打开二至五层 12 处楼梯间通北面走廊的门和门边的墙，储物间照实景做内饰。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_7.py [-- 输出.blend]

用户 2026-12-30 看图 18、19、22 同意的计划。位置在 teaching_open_0_2_7.py。
墙、墙砖、平顶都是一个个长方体，只删掉、裁短或拉长拆除处的几个，其余顶点不动。
内饰是新对象，每间 7 个：墙面、地面、平顶、两盏灯、两台空调，在集合 JX_储物间；二至五层共用网格。储物柜还没有做。
"""
from collections import Counter
import json
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_6 as A
import teaching_open_0_2_7 as L

W, F = A.W, A.F
ROOT = A.ROOT
BASE, OUT = A.OUT, ROOT/'models/blender/Teaching_0_2_7.blend'
PREV = ROOT/'previews/Teaching_0_2_7'
VERSION, REVIEW = '0.2.7', '教学楼 0.2.7 复核'
TAG = '教学楼 '+VERSION
A.N.REVIEW, W.REVIEW, A.Z.REVIEW, A.A.A.REVIEW, A.A.REVIEW, A.REVIEW, A.B.TAG, W.TAG, A.Z.TAG, A.A.A.TAG, A.A.TAG, A.TAG = (REVIEW,)*6+(TAG,)*6
SAID = '用户 2026-12-30 说明后期改造并在平面图上圈出'
PHOTO = '抖音“华雨视界”2024-11-06 储物间实景 references/储物柜 cw01、cw02、cw09；用户 2026-12-30 看图 22 同意'
ONE = '只拍到一间，哪栋哪层不明，其余各间照做'
GROUP = '储物间'
B, T, Build = A.B, A.B.T, A.Build
WHITE, GLOW, DARK, STEEL, CEMENT = 'ST_涂料_白色喷涂铝', 'ST_专项_线灯扩散面', 'ST_涂料_深灰铝型材', 'ST_金属_亚光不锈钢', 'JX_水泥_拆墙补地'
BANDS = 'JX_水磨石_深色边带'
E = 2e-4
near = lambda a, b: abs(a-b) < E


class Boxes:
    """一个由长方体组成的网格，按平面坐标改其中几个。"""

    def __init__(self, name):
        self.o = bpy.data.objects[name]
        self.M = W.WORLD.inverted()@self.o.matrix_world
        assert self.o.data.users == 1 and all(abs(self.M[i][j]-(i == j)) < 1e-5 for i in range(3) for j in range(3)), name
        self.bm = bmesh.new()
        self.bm.from_mesh(self.o.data)
        assert len(self.o.data.uv_layers) == 1
        self.uv = self.bm.loops.layers.uv[0]
        self.all, seen = [], set()
        for v in self.bm.verts:
            if v in seen:
                continue
            seen.add(v)
            part, todo = [], [v]
            while todo:
                q = todo.pop()
                part.append(q)
                for e in q.link_edges:
                    w = e.other_vert(q)
                    if w not in seen:
                        seen.add(w)
                        todo.append(w)
            self.all.append(part)
        self.log = Counter()

    def span(self, part):
        p = np.array([self.M@v.co for v in part])
        return [(float(p[:, i].min()), float(p[:, i].max())) for i in range(3)]

    def pick(self, test):
        return [q for q in self.all if test(*self.span(q))]

    def drop(self, parts):
        for q in parts:
            assert len(q) == 8
            self.all.remove(q)
            for v in q:
                self.bm.verts.remove(v)
        self.log['删'] += len(parts)

    def coords(self, f):
        """贴图坐标，与 stream_v6_4.unwrap 相同。"""
        n = f.normal.normalized()
        u = W.Vector((-n.y, n.x, 0))
        u = u.normalized() if u.length > 1e-5 else W.Vector((1, 0, 0))
        v = n.cross(u).normalized()
        return [(l.vert.co.dot(u)/A.B.V.PITCH, l.vert.co.dot(v)/A.B.V.PITCH) for l in f.loops]

    def move(self, part, axis, old, new):
        """把长方体的一个端面从 old 移到 new。"""
        faces = {f for v in part for f in v.link_faces}
        assert len(part) == 8 and len(faces) == 6
        for f in faces:
            f.normal_update()
            for l, c in zip(f.loops, self.coords(f)):
                assert max(abs(a-b) for a, b in zip(l[self.uv].uv, c)) < 2e-3, (self.o.name, '贴图坐标的算法不同')
        hit = [v for v in part if near((self.M@v.co)[axis], old)]
        assert len(hit) == 4, (self.o.name, len(hit))
        for v in hit:
            v.co[axis] += new-old
        for f in faces:
            f.normal_update()
            for l, c in zip(f.loops, self.coords(f)):
                l[self.uv].uv = c
        self.log['改'] += 1

    def save(self, note, unknown):
        self.bm.to_mesh(self.o.data)
        self.bm.free()
        o = self.o
        o['依据'], o['未核实'] = f'{o["依据"]}；{SAID}', f'{o["未核实"]}；{unknown}'
        o['版本'], o[REVIEW] = TAG, note
        return dict(self.log)


def store(wall, lid, r, z0):
    xa, xb, y0, y1 = r
    here = lambda x, y, z: near(y[0], y0) and near(y[1], y1) and x[0] < xa-.1 and x[1] > xb+.1
    part = wall.pick(here)
    assert len(part) == 1, (wall.o.name, r, len(part))
    span = wall.span(part[0])
    for edge, i in ((xa, 1), (xb, 0)):                        # 两侧的墙从南边接过来，补上隔墙原来占的一段
        q = wall.pick(lambda x, y, z: near(y[1], y0) and near(x[i], edge) and near(x[1-i], span[0][1-i]) and near(z[0], span[2][0]) and near(z[1], span[2][1]))
        assert len(q) == 1, (wall.o.name, r, edge, len(q))
        wall.move(q[0], 1, y0, y1)
    wall.drop(part)
    q = lid.pick(lambda x, y, z: near(y[1], y0) and near(x[0], xa) and near(x[1], xb))
    n = lid.pick(lambda x, y, z: near(y[0], y1) and near(x[0], xa) and near(x[1], xb))
    assert len(q) == len(n) == 1 and lid.span(q[0])[2] == lid.span(n[0])[2], (lid.o.name, r)
    lid.move(q[0], 1, y0, y1)


def passage(wall, skin, lid, r):
    xa, xb, y0, y1 = r
    a, b = y0-L.SKIN, y1+L.SKIN
    over = lambda x, y, lo, hi: x[0] < xb-E and x[1] > xa+E and y[0] < hi-E and y[1] > lo+E
    for q in wall.pick(lambda x, y, z: over(x, y, y0, y1)):
        x = wall.span(q)[0]
        assert x[0] > xa-E or x[1] < xb-E, (wall.o.name, x)
        if x[0] < xa-E:
            wall.move(q, 0, x[1], xa)                         # 墙垛与侧墙连成一块的，裁到侧墙面
        elif x[1] > xb+E:
            wall.move(q, 0, x[0], xb)
        else:
            wall.drop([q])
    q = skin.pick(lambda x, y, z: over(x, y, a, b))
    assert len(q) == 10 and all(xa-E < x[0] and x[1] < xb+E for x in (skin.span(p)[0] for p in q)), (skin.o.name, len(q))
    skin.drop(q)
    for edge, i in ((xa, 0), (xb, 1)):
        q = skin.pick(lambda x, y, z: near(y[1], a) and near(x[i], edge) and x[1]-x[0] < .02)
        n = skin.pick(lambda x, y, z: near(y[0], b) and near(x[i], edge) and x[1]-x[0] < .02)
        assert len(q) == len(n) == 2, (skin.o.name, len(q), len(n))
        for p in q:
            skin.move(p, 1, a, b)
    q = lid.pick(lambda x, y, z: near(y[1], a) and x[0] < xb and x[1] > xa and z[1]-z[0] < .03)
    assert len(q) == 1, (lid.o.name, len(q))
    lid.move(q[0], 1, a, b)


def darker(src, name, value):
    """照现有材质的纹理压暗。照片里边带、水泥、水磨石的灰度约为 127、145、190。"""
    m = bpy.data.materials[src].copy()
    m.name = name
    assert m.name == name
    for k in list(m.keys()):
        del m[k]
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    h = nt.nodes.new('ShaderNodeHueSaturation')
    h.inputs['Value'].default_value = value
    nt.links.new(p.links[0].from_socket, h.inputs['Color'])
    nt.links.new(h.outputs['Color'], p)
    m.diffuse_color = (*(c*value for c in m.diffuse_color[:3]), 1)
    m['依据'], m['未核实'] = PHOTO, '颜色由照片目测；没有引擎贴图'


def lamp(P):
    """长条灯，原点在平顶上，长边沿 x。"""
    d = L.LAMP_DROP
    P.box(WHITE, -.60, .60, -.070, .070, -d+.012, -d+.052)
    P.hexa(GLOW, [(-.585, -.055, -d), (.585, -.055, -d), (.585, .055, -d), (-.585, .055, -d)], [(-.595, -.065, -d+.012), (.595, -.065, -d+.012), (.595, .065, -d+.012), (-.595, .065, -d+.012)])
    for x in (-.35, .35):
        P.tube(STEEL, [(x, 0, -d+.045), (x, 0, -.010)], .006, 10)
        P.tube(WHITE, [(x, 0, -.022), (x, 0, 0)], .040, 20)


def cooler(s):
    """壁挂空调，背靠 x=0 的墙，朝 +x，原点在底边中点。s：靠原隔墙的一端，+1 在 y 正向。"""
    def build(P):
        h, e, up = L.AC_L/2, .0015, L.CEIL-L.AC_Z
        shape = [(0, 0), (.125, 0), (.195, .035), (.215, .085), (.215, .245), (.200, .285), (.165, .300), (0, .300)]
        P.solid(WHITE, [(x, -h, z) for x, z in shape], [(x, h, z) for x, z in shape])
        a, b = W.Vector((.125, 0)), W.Vector((.195, .035))    # 斜底面上的出风口和导风板
        n, u = W.Vector((.035, -.070)).normalized(), (b-a).normalized()
        for mat, y, p, q, t in ((DARK, h-.07, a+u*.006, b-u*.004, .002), (WHITE, h-.08, a+u*.016, b-u*.016, .008)):
            ring = [p-n*e, q-n*e, q+n*t, p+n*t]
            P.hexa(mat, [(c.x, -y, c.y) for c in ring], [(c.x, y, c.y) for c in ring])
        y = lambda v0, v1: sorted((s*v0, s*v1))
        P.box(WHITE, 0, .055, *y(h+.030, h+.095), .160, up)   # 线槽到平顶
        P.box(WHITE, 0, .045, *y(h-.010, h+.032), .170, .225)
        P.box(WHITE, 0, .055, *y(h-.075, h+.035), -.215, -.105)               # 插座盒和电线
        P.box(WHITE, .010, .022, *y(h-.026, h-.014), -.110, .010)
    return build


def rooms(log):
    """30 间储物间的内饰。二层建一遍，三至五层共用网格。"""
    T.WALLS[:] = [w for w in T.WALLS if not L.is_part(w[1])]
    for q in bpy.data.collections['教学楼'].children:
        B.COLL[q.name[3:]] = q
    c = bpy.data.collections.new('JX_'+GROUP)
    bpy.data.collections['教学楼'].children.link(c)
    B.COLL[GROUP] = c
    A.N.WHY['now'] = '新增，储物间内饰'
    darker('ST_混凝土_主楼板', CEMENT, .50)
    darker('ST_水磨石_烟灰水磨石', BANDS, .48)
    parts = {n: W.mesh_of(n, f) for n, f in (('长条灯', lamp), ('空调南', cooler(1)), ('空调北', cooler(-1)))}
    for n, m in parts.items():
        m.name = 'ME_储物间_'+n
    made = []

    def put(name, me, at, sure, unknown):
        o = bpy.data.objects.new(name, me)
        c.objects.link(o)
        o.matrix_world = W.WORLD@W.Matrix.Translation(W.Vector(at))
        o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = PHOTO, sure, unknown, TAG, '新增，储物间内饰'
        made.append(o.name)
    for (b, i), (xa, xb, p0, p1) in L.STORES.items():
        xc, ym = (xa+xb)/2, (p0+p1)/2
        for k in (0, 1):
            z = F[k]
            g = B.Grid(k)
            m = A.A.flood(g, (xc, ym))
            ys = [v for j, v in enumerate(g.ys[:-1]) if m[:, j].any()]+[g.ys[j+1] for j in range(len(g.cy)) if m[:, j].any()]
            y0, y1 = min(ys), max(ys)
            e, h = L.BORDER, L.JOINT/2
            field = [(xa+e, xb-e, y0+e, ym-L.CEMENT/2-e), (xa+e, xb-e, ym+L.CEMENT/2+e, y1-e)]
            patch, seam = (xa, xb, ym-L.CEMENT/2, ym+L.CEMENT/2), [(xc-h, xc+h, *r[2:]) for r in field]
            g = B.Grid(k, [*field, patch, *seam])
            m = A.A.flood(g, (xc, ym))
            body = g.walls+g.cols+g.ext
            ring = m & g.mask([g.grow(r) for r in body])
            title, at = f'JX_{k+1}F_{GROUP}_{b[0]}{i}_', (xc, ym, z)
            # 墙面
            P, doors = Build(), []
            for r in g.rects(ring):
                P.box(W.WALLTILE, *r, z, z+L.DADO)
                P.box(W.PLASTER, *r, z+L.DADO, z+L.CEIL)
            for o in B.here(k):
                q = np.zeros_like(m)
                a = g.at(g.grow(o[3]))
                q[a] = m[a]
                q &= ~ring
                if q.any():
                    assert o[4].get('cls') == L.D.STORE, (title, o)
                    doors.append(o[3])
                    hi = B.sill('door', k)[1]
                    frame = [f for f in bpy.data.objects if f.name.startswith(f'JX_{k+1}F_{b}_') and f.name.endswith('_门框') and np.hypot(*((W.WORLD.inverted()@f.matrix_world.translation).xy-W.Vector(((o[3][0]+o[3][1])/2, (o[3][2]+o[3][3])/2)))) < .3]
                    assert len(frame) == 1 and abs(frame[0].dimensions.z-hi) < .03, (title, hi, [f.dimensions.z for f in frame])
                    for r in g.rects(q):
                        P.box(W.PLASTER, *r, z+hi, z+L.CEIL)
            assert len(doors) == 2, (title, doors)
            n = 0
            free = m & ~ring
            for u in range(1, len(g.cx)):                     # 凸角：四格里只有一格是墙面
                for v in range(1, len(g.cy)):
                    q = [(s, t) for s in (u-1, u) for t in (v-1, v) if ring[s, t]]
                    if len(q) != 1 or free[u-1:u+1, v-1:v+1].sum() != 3:
                        continue
                    x, y = g.xs[u], g.ys[v]
                    if any(r[0]-.05 < x < r[1]+.05 and r[2]-.05 < y < r[3]+.05 for r in doors):
                        continue
                    s, t = (1 if q[0][0] == u else -1), (1 if q[0][1] == v else -1)
                    P.tube(W.PLASTER, [(x+s*L.BEAD_IN, y+t*L.BEAD_IN, z+L.FLOOR_T-.001), (x+s*L.BEAD_IN, y+t*L.BEAD_IN, z+L.DADO+.002)], L.BEAD, 16)
                    n += 1
            log.setdefault('凸角圆条', {})[title[3:-1]] = n
            wall = B.make(P, title+'墙面', GROUP, at, '墙砖高 1.30 m，砖格 0.30 × 0.10 m，凸角白色圆条，以上刷白，按实景', ONE+'；柜子后面有没有贴砖看不到', PHOTO)
            # 地面
            P = Build()
            inside = lambda r, q: q[0]-1e-6 < (r[0]+r[1])/2 < q[1]+1e-6 and q[2]-1e-6 < (r[2]+r[3])/2 < q[3]+1e-6
            done = np.zeros_like(m)
            for mat, top, rr in ((W.JOINT, L.JOINT_T, seam), (W.TERRAZZO, L.FLOOR_T, field), (CEMENT, L.FLOOR_T, [patch]), (BANDS, L.FLOOR_T, None)):
                q = free & ~done & (g.mask(rr) if rr else True)
                for r in g.rects(q):
                    P.box(mat, *r, z, z+top)
                done |= q
            floor = B.make(P, title+'地面', GROUP, at, '拆墙处一条水泥 0.34 m、两侧深色边带各 0.20 m、门口边带和正中纵缝，按实景量得', ONE+'；沿两侧墙的边带被柜子挡住，为推定；水泥和边带的颜色目测', PHOTO)
            P = Build()
            for r in g.rects(m):
                P.box(W.PLASTER, *r, z+L.CEIL, z+L.CEIL+.02)
            lid = B.make(P, title+'平顶', GROUP, at, '白色平顶，离地 3.03 m 由门框顶到顶面的距离量得，误差约 0.05 m', ONE+'；照片里有一处检修口，尺寸看不清，没有做', PHOTO)
            assert wall and floor and lid
            for o in (wall, floor, lid):
                o.data.name = f'ME_{GROUP}_{b[0]}{i}_{"一层" if k == 0 else "二至五层"}_{o.name.split("_")[-1]}'
                made.append(o.name)
            for f in ([0] if k == 0 else [1, 2, 3, 4]):
                t, dz = f'JX_{f+1}F_{GROUP}_{b[0]}{i}_', F[f]-F[k]
                if f > 1:
                    for o in (wall, floor, lid):
                        q = o.copy()
                        q.name = o.name.replace('_2F_', f'_{f+1}F_')
                        q.matrix_world = W.Matrix.Translation(W.Vector((0, 0, dz)))@o.matrix_world
                        c.objects.link(q)
                        made.append(q.name)
                s = L.SKIN
                for n, y in enumerate((y0+s+L.LAMP_OFF, y1-s-L.LAMP_OFF), 1):
                    put(f'{t}长条灯_{n}', parts['长条灯'], (xc, y, F[f]+L.CEIL), '长 1.2 m、横放、灯底约 2.75 m 按实景', ONE+('；照片只拍到一头的一盏，这一盏按对称推定' if n == 1 else '')+'；厂家和型号')
                assert L.AC_SIDE == '西'
                for n, w in (('南', -1), ('北', 1)):
                    put(f'{t}空调_{n}', parts['空调'+n], (xa+s, ym+w*L.AC_OFF, F[f]+L.AC_Z), '两台壁挂机分在原隔墙两侧、底边约 2.3 m，按实景', ONE+'；在西墙还是东墙照片认不准，用户选定西墙；机型、外机和管线走向')
    assert len(made) == len(set(made)) == 210, len(made)
    return made


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    log, gone = {}, []
    seen = '储物间隔墙整道拆除有 2024-11 实景（references/储物柜 cw01、cw02），只拍到一间'
    same = '楼梯间北侧没有照片，拆除处的墙砖、涂料和吊顶照旁边原有的做法接上'
    for k in L.STORE_FLOORS:
        for b in ('南楼', '中楼', '北楼'):
            t = f'JX_{k+1}F_{b}_'
            wall, lid = Boxes(t+'墙体与柱'), Boxes(t+'平顶')
            for (c, i), r in L.STORES.items():
                if c == b:
                    store(wall, lid, r, F[k])
            note = '拆掉两间储物间中间的隔墙'
            if k in L.PASS_FLOORS:
                skin = Boxes(t+'外廊墙砖与涂料')
                passage(wall, skin, lid, L.PASSES[b])
                note += '，打开楼梯间通北面走廊的通道'
                log[skin.o.name] = skin.save('打开楼梯间通北面走廊的通道', same)
                names = [f'{t}{L.DOOR[b]}_{q}' for q in ('门框', '门扇L', '门扇R')]
                for n in names:
                    bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
                gone += names
            why = seen+('；'+same if k in L.PASS_FLOORS else '')
            log[wall.o.name] = wall.save(note, why)
            log[lid.o.name] = lid.save(note.replace('拆掉', '接平').replace('的隔墙', '隔墙处的板底'), why)
    extra = {}
    new = rooms(extra)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects}
    assert before-now == set(gone) and now-before == set(new) and len(gone) == 36 and len(log) == 42, (len(gone), len(log))
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.6 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.6 |', VERSION+' |')+'；储物间中间隔墙拆除，二至五层楼梯间北侧打开，储物间内饰'
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(dict(改动=log, 删除=gone, 新增=len(new), **extra), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, out.stat().st_size, json.dumps(Counter(str(v) for v in log.values()), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
