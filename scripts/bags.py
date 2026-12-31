"""中华中学学生书包资产:10 款、26 个造型。Blender 5.3 后台生成。

先运行 python scripts/bags_tex.py,再运行:
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/bags.py
参数:-- save 只写模型,沿用已有预览图;-- shots 只出图;-- draft 出低采样草图,不写模型。
再写英文文件名或机位名只处理那几件,如 -- shots BagClassic Room。
单位米,Z 向上。包的正面朝 -Y,背带在 +Y。立着和软塌的原点在底面中心;
挂侧钩的原点在挂钩槽底,正面朝外(-Y),放到课桌上要转 90°,见 HOOK;挂椅背的原点就是课椅原点。
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bags_tex as T
import books as K
import classroom_set as C
import restroom_set as S

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT/'models/bags'
ASSETS, GLB = HOME/'assets', HOME/'glb'
OUT = ROOT/'previews/Bags'
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
DRAFT, SAVE, SHOOT = 'draft' in ARGS, 'save' in ARGS, 'shots' in ARGS
PICK = {k for k in ARGS if k[:1].isupper()}
S.DRAFT, S.OUT = DRAFT, OUT
CATALOG = 'a71c5e08-46d2-4f3b-8b7e-0d95c3e1f264'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
MAIN, SECOND, WEB, PLASTIC, ZIP, NET, LABEL = range(7)
MATS = ['主布(可换色)', '拼色布(可换色)', '织带', '黑塑料', '拉链', '网布', '空白布标']
rgb = lambda *c: (*S.srgb(*c), 1)
COLORS = {  # 主布、拼色、织带、拉链
    '深蓝': (rgb(27, 36, 56), rgb(22, 30, 47), rgb(17, 22, 34), rgb(24, 26, 32)), '黑': (rgb(36, 36, 39), rgb(30, 30, 32), rgb(22, 22, 24), rgb(16, 16, 18)),
    '灰': (rgb(118, 122, 126), rgb(98, 102, 107), rgb(70, 73, 78), rgb(48, 50, 54)), '米': (rgb(192, 178, 154), rgb(180, 164, 138), rgb(160, 146, 122), rgb(128, 116, 96)),
    '浅蓝': (rgb(140, 158, 180), rgb(124, 143, 167), rgb(120, 138, 164), rgb(206, 208, 206)), '橙': (rgb(224, 132, 66), rgb(224, 132, 66), rgb(214, 118, 54), rgb(60, 60, 60)),
    '酒红': (rgb(104, 30, 42), rgb(88, 25, 36), rgb(66, 18, 27), rgb(40, 14, 19)), '军绿': (rgb(82, 88, 62), rgb(70, 76, 53), rgb(50, 55, 38), rgb(34, 36, 28)),
    '粉': (rgb(214, 164, 168), rgb(202, 148, 154), rgb(178, 124, 132), rgb(226, 214, 210)), '雾紫': (rgb(142, 132, 166), rgb(126, 116, 151), rgb(100, 91, 124), rgb(74, 68, 92)),
    '薄荷': (rgb(150, 190, 174), rgb(134, 175, 159), rgb(106, 146, 131), rgb(222, 226, 220)), '黄': (rgb(222, 176, 66), rgb(208, 160, 54), rgb(60, 58, 52), rgb(44, 42, 38)),
    '咖': (rgb(112, 84, 62), rgb(97, 71, 52), rgb(64, 45, 32), rgb(48, 38, 30)),
    '蓝黄': (rgb(34, 58, 98), rgb(222, 176, 66), rgb(24, 34, 56), rgb(20, 24, 34)), '黑红': (rgb(36, 36, 39), rgb(150, 34, 40), rgb(22, 22, 24), rgb(16, 16, 18)),
    '粉紫': (rgb(214, 164, 168), rgb(142, 132, 166), rgb(120, 104, 140), rgb(226, 214, 210)), '绿米': (rgb(62, 92, 74), rgb(200, 187, 162), rgb(42, 62, 50), rgb(34, 44, 38)),
    '米白': (rgb(232, 226, 210), rgb(232, 226, 210), rgb(218, 210, 190), rgb(60, 60, 60)),
}
# 课桌右侧挂钩槽底(课桌坐标);包转 90° 后正面朝外。左侧挂钩用镜像的网格,转 -90°,X 取反。
HOOK = Matrix.Translation((.2482, .028, .6051)) @ Matrix.Rotation(math.pi/2, 4, 'Z')
HOOK_L = Matrix.Translation((-.2482, .028, .6051)) @ Matrix.Rotation(-math.pi/2, 4, 'Z')
CHAIR_Y = -.219                            # 挂椅背时包背的位置,椅背支撑管最外到 -0.2125


# ── 网格 ─────────────────────────────────────────────

def spline(pts, n):
    """过所有点的平滑曲线,按弧长均匀取 n+1 个点。"""
    P = [np.array(p, float) for p in pts]
    Q = [2*P[0]-P[1], *P, 2*P[-1]-P[-2]]
    out = []
    for i in range(1, len(Q)-2):
        a, p, q, d = Q[i-1:i+3]
        for t in np.linspace(0, 1, 24, endpoint=False):
            out.append(.5*(2*p+(q-a)*t+(2*a-5*p+4*q-d)*t*t+(3*p-a-3*q+d)*t**3))
    out = np.array(out+[P[-1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n+1), s, out[:, k]) for k in range(out.shape[1])], 1)


class Build:
    def __init__(self, low=False):
        self.low, self.v, self.f = low, [], []

    def n(self, a, b):
        return b if self.low else a

    def quad(self, ids, mat, uv):
        self.f.append((tuple(ids), mat, uv))

    def tree(self, first=0):
        return BVHTree.FromPolygons(self.v, [f[0] for f in self.f[first:]])

    def ribbon(self, pts, normals, width, thick, mat, crown=0):
        """扁带。normals 指向带子外表面;width 可以逐点给。两端封口。"""
        pts, m = [Vector(p) for p in pts], len(pts)
        width = width if hasattr(width, '__len__') else [width]*m
        rings, s = [], 0
        for i, p in enumerate(pts):
            t = (pts[min(i+1, m-1)]-pts[max(i-1, 0)]).normalized()
            q = Vector(normals[i])
            q = (q-t*q.dot(t)).normalized()
            a, w, h = q.cross(t), width[i]/2, thick/2
            c = min(h*.8, w*.4)
            sec = [(-w, -h), (w, -h), (w, h), (-w, h)] if self.low else [(-w+c, -h), (w-c, -h), (w, -h+c), (w, h-c), (w-c, h), (0, h+crown), (-w+c, h), (-w, h-c), (-w, -h+c)]
            s += (p-pts[i-1]).length if i else 0
            rings.append((len(self.v), s, w))
            self.v += [p+a*x+q*z for x, z in sec]
        k = 4 if self.low else 9
        for (a, s0, w), (b, s1, _) in zip(rings, rings[1:]):
            for j in range(k):
                u0, u1 = j/k*w*4/.04, (j+1)/k*w*4/.04
                self.quad((a+j, a+(j+1) % k, b+(j+1) % k, b+j), mat, [(u0, s0/.04), (u1, s0/.04), (u1, s1/.04), (u0, s1/.04)])
        for (a, _, _), rev in ((rings[0], True), (rings[-1], False)):
            ids = list(range(a, a+k))
            self.quad(ids[::-1] if rev else ids, mat, [(0, 0)]*k)

    def cord(self, pts, r, mat, sides=6):
        if self.low:
            return
        pts, up, rings = [Vector(p) for p in pts], None, []
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized()
            a = d.orthogonal().normalized() if up is None else (up-d*up.dot(d)).normalized()
            up, b = a, d.cross(a)
            rings.append(len(self.v))
            self.v += [p+(a*math.cos(math.tau*k/sides)+b*math.sin(math.tau*k/sides))*r for k in range(sides)]
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                self.quad((a+k, a+(k+1) % sides, b+(k+1) % sides, b+k), mat, [(0, 0)]*4)
        self.quad([rings[0]+k for k in range(sides)][::-1], mat, [(0, 0)]*sides)
        self.quad([rings[-1]+k for k in range(sides)], mat, [(0, 0)]*sides)

    def warp(self, fn, n=0):
        for i in range(n, len(self.v)):
            self.v[i] = Vector(fn(self.v[i]))

    def mesh(self, name, mats):
        me = bpy.data.meshes.new('ME_'+name)
        me.from_pydata(self.v, [], [f[0] for f in self.f])
        used = sorted({f[1] for f in self.f})
        for m in used:
            me.materials.append(mats[m])
        uv = me.uv_layers.new(name='UVMap').data
        for p, (_, m, q) in zip(me.polygons, self.f):
            p.material_index, p.use_smooth = used.index(m), True
            for l, c in zip(p.loop_indices, q):
                uv[l].uv = c
        me.set_sharp_from_angle(angle=math.radians(50))
        me.validate()
        return me, used


def outline(w, h, top, bottom, n, z0=0, lean=0):
    """圆角矩形,从底边中点起,正面看逆时针,按弧长均匀取 n 点。lean 让上边收窄。"""
    P = [(0, 0)]
    def arc(cx, cz, r, a0):
        for i in range(13):
            a = math.radians(a0+90*i/12)
            P.append((cx+r*math.cos(a), cz+r*math.sin(a)))
    arc(w/2-bottom, bottom, bottom, -90)
    arc(w/2-top, h-top, top, 0)
    arc(-w/2+top, h-top, top, 90)
    arc(-w/2+bottom, bottom, bottom, 180)
    P.append((0, 0))
    P = np.array(P)
    P[:, 0] *= 1-lean*P[:, 1]/h
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])+z0], 1), s[-1]


def crease(p, amp, seed):
    """布料起伏:缓的鼓包加几道折。"""
    q = Vector((p.x*7+seed*3.1, p.y*7, p.z*9+seed))
    r = Vector((p.x*13+p.z*5, p.y*11+seed*1.7, p.z*17-p.x*4))
    k = Vector((p.x*22+p.z*17+seed, p.z*26-p.x*9, p.y*15))
    return amp*(noise.noise(q)*1.1-max(0, .30-abs(noise.noise(r)))*2.6+.30-max(0, .16-abs(noise.noise(k)))*1.8)


class Panel:
    """一个鼓起来的布包:背面、圆边、侧面、圆边、正面连成一张封闭曲面。
    base(x, z) 给背面所在的 y;depth 是厚度;taper 让上部变薄;M 把它摆到别的朝向。"""
    def __init__(self, b, size, depth, top, bottom, mat, z0=0, n=72, base=None, taper=0, belly=.012, bulge=.008, edge=.022, amp=.004, seed=1, sink=0, lean=0, M=None, side_mat=None, flat=False):
        w, h = size
        self.b, self.n = b, b.n(n, 16 if n > 60 else 10 if n > 40 else 8)
        P, L = outline(w, h, top, bottom, self.n, z0, lean)
        c = np.array([0, z0+h/2])
        e = min(edge, depth*.45)
        R = []                             # (收到中心的比例, 内收, 厚度比例, 起伏比例)
        cap = b.n([.94, .72, .48, .22], [.6])
        front = b.n([.08, .18, .3, .43, .57, .71, .85, .95], [.35, .75])
        R += [(f, e, 0, 0) for f in cap]
        for a in b.n((0, 30, 60, 90), (0, 90)):
            a = math.radians(a)
            R.append((0, e*(1-math.sin(a)), e/depth*(1-math.cos(a)), 0))
        m = b.n(7, 1)
        for i in range(1, m):
            R.append((0, -bulge*math.sin(math.pi*i/m), e/depth+(1-2*e/depth)*i/m, min(1, 2*i/m)))
        for a in b.n((90, 60, 30, 0), (90, 0)):
            a = math.radians(a)
            R.append((0, e*(1-math.sin(a)), 1-e/depth*(1-math.cos(a)), 1))
        self.edge = len(R)-1               # 正面圆边最里一圈
        self.mid = len(cap)+b.n(4, 2)-1
        R += [(f, e, 1+belly/depth*(1-(1-f)**2), 1-.85*max(0, (f-.15)/.85)**.8) for f in front]   # 越近中心起伏越小,免得网格收拢处出现放射褶
        M = M or Matrix()
        self.ring, pos = [], []
        for f, ins, t, k in R:
            row = []
            for x, z in P:
                x, z = x*(1-ins/(w/2))*(1-f), c[1]+(z-c[1])*(1-ins/(h/2))*(1-f)
                q = max(0, min(1, (z-z0)/h))
                y0 = base(x, z) if base else 0
                row.append(Vector((x, y0+sink*(1-min(1, t*1.0))-t*depth*(1-taper*q**1.6), z)))
            pos.append(row)
        J, N = len(pos), self.n
        nor = [[None]*N for _ in range(J)]
        for j in range(J):
            for i in range(N):
                u = pos[j][(i+1) % N]-pos[j][i-1]
                v = pos[min(j+1, J-1)][i]-pos[max(j-1, 0)][i]
                q = u.cross(v)
                nor[j][i] = q.normalized() if q.length > 1e-12 else Vector((0, -1, 0))
        first = len(b.v)
        for j in range(J):
            for i in range(N):
                if amp and R[j][3]:
                    pos[j][i] = pos[j][i]+nor[j][i]*crease(pos[j][i], amp*R[j][3], seed)
        if flat:                           # 立在地上,底面压平
            for row in pos:
                for p in row:
                    p.z = 0 if p.z < .004 else p.z
        self.pos = [[M @ p for p in row] for row in pos]
        self.nor = [[(M.to_3x3() @ q).normalized() for q in row] for row in nor]
        b.v += [p for row in self.pos for p in row]
        at = lambda j, i: first+j*N+i % N
        for j in range(J-1):
            side = R[j][0] == 0 and R[j+1][0] == 0
            for i in range(N):
                ids = at(j, i), at(j, i+1), at(j+1, i+1), at(j+1, i)
                if side:
                    uv = [(q*L/N/.04, R[r][2]*depth/.04) for q, r in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
                else:
                    uv = [(pos[r][q % N].x/.04, pos[r][q % N].z/.04) for q, r in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
                b.quad(ids, (side_mat if side and side_mat is not None else mat), uv)
        flat_uv = lambda j: [(pos[j][i].x/.04, pos[j][i].z/.04) for i in range(N)]
        b.quad([at(0, i) for i in range(N)][::-1], mat, flat_uv(0)[::-1])
        b.quad([at(J-1, i) for i in range(N)], mat, flat_uv(J-1))

    def run(self, j, lo, hi, z_only=True):
        """第 j 圈上从右侧高度 lo 起,过顶,到左侧高度 hi 的一段。"""
        row, N = self.pos[j], self.n
        half = N//2
        a = next(i for i in range(1, half) if row[i].z >= lo)
        b = next(i for i in range(N-1, half, -1) if row[i].z >= hi)
        return [(row[i], self.nor[j][i]) for i in range(a, b+1)]


def zipper(b, line, tape=.013, pulls=(0,), mat=ZIP):
    """拉链:一条布边,中间一道齿,拉头和拉绳。line 是 [(点, 法线)]。"""
    if b.low:
        return
    pts, nor = [p+q*.0012 for p, q in line], [q for _, q in line]
    b.ribbon(pts, nor, tape, .0022, SECOND)
    b.ribbon([p+q*.0014 for p, q in zip(pts, nor)], nor, .0046, .0022, mat, .0006)
    t = b.tree()
    for k in pulls:
        p, q = pts[k], nor[k]
        d = (pts[k+1]-pts[k-1] if 0 < k < len(pts)-1 else pts[1]-pts[0] if k == 0 else pts[-1]-pts[-2]).normalized()
        b.ribbon([p+q*.0035-d*.006, p+q*.0035+d*.006], [q, q], .009, .004, PLASTIC)
        path, at = [p+q*.0035], p
        for i in range(1, 6):              # 拉绳贴着布面垂下
            at = at-Z*.008
            hit = t.find_nearest(at)
            path.append(hit[0]+hit[1]*.0042 if hit[0] else at)
        b.ribbon(path, [q]*6, [.004, .004, .005, .007, .007, .006], .0028, WEB)


def on(tree, x, z, lift=0, d=Y):
    """从正面(-Y)往里照到的布面点和法线;照不到就取最近的。"""
    h = tree.ray_cast(Vector((x, -1, z)), d)
    if h[0] is None:
        h = tree.find_nearest(Vector((x, -.2, z)))
    return h[0]+h[1]*lift, h[1]


def label(b, x, z, w=.046, h=.030):
    t = b.tree()
    k = 6
    line = [on(t, x-w/2+w*i/k, z) for i in range(k+1)]
    p0, q0 = line[k//2]                    # 硬布标:平的一片,垫到最高的布面外
    u = X-q0*q0.x
    v = q0.cross(u).normalized()
    u.normalize()
    lift = max((on(t, *(p0+u*a*w/2+v*c*h/2).xz)[0]-p0).dot(q0) for a in (-1, -.5, 0, .5, 1) for c in (-1, -.5, 0, .5, 1))
    thick = (.0026 if not b.low else .010)+getattr(b, 'loose', 0)*.0022
    c = p0+q0*(max(0, lift)+.0004-thick/2+.0010)
    b.ribbon([c-u*w/2, c+u*w/2], [q0, q0], h, thick, LABEL)


def side_pocket(b, body, w, d, h, y, z0, mat, seed):
    """两侧的敞口袋,贴着包的侧面。"""
    t = b.tree()
    for s in (-1, 1):
        M = Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi/2*s, 4, 'Z')   # 本地 -Y 转到包的外侧
        inv = M.inverted()
        def base(x, z):
            o = M @ Vector((x, -.6, z))
            h_ = t.ray_cast(o, M.to_3x3() @ Y)
            return (inv @ h_[0]).y if h_[0] else -w/2+.03
        p = Panel(b, (d, h), .020, .012, .030, mat, z0, 36, base, .1, .006, .002, .008, .002, seed, .006, 0, M)
        if not b.low:                      # 松紧口
            row = [i for i in range(p.n) if (inv @ p.pos[p.edge][i]).z > z0+h-.020]
            b.ribbon([p.pos[p.edge][i]+p.nor[p.edge][i]*.0005 for i in row], [p.nor[p.edge][i] for i in row], .009, .003, SECOND)


# ── 款式 ─────────────────────────────────────────────
# 每款在自己的坐标里:背面 y=0,底 z=0,高 H。返回尺寸。

def classic(b, soft=1., flat=True):
    W, H, D = .300, .430, .150
    body = Panel(b, (W, H), D, .135, .040, MAIN, taper=.32, belly=.016, amp=.0085*soft, seed=2, flat=flat)
    zipper(b, body.run(body.mid+3 if not b.low else 0, H*.36, H*.36), pulls=(4, -5))
    t = b.tree()
    base = lambda x, z: on(t, x, z)[0].y
    p = Panel(b, (.262, .185), .046, .026, .034, MAIN, .022, 52, base, .12, .012, .003, .016, .0065*soft, 5, .012)
    if not b.low:
        row = p.run(p.edge-2, .150, .150)
        zipper(b, row, .011, (3,))
        cap = [on(b.tree(), -.124+.248*i/14, .190, .001) for i in range(15)]   # 袋口上的一道拼布
        b.ribbon([q for q, _ in cap], [n for _, n in cap], .016, .002, SECOND)
    label(b, .070, .070)
    return W, H, D


def dome(b, soft=1., flat=True):
    W, H, D = .310, .470, .170
    body = Panel(b, (W, H), D, .120, .045, MAIN, taper=.30, belly=.012, amp=.0080*soft, seed=7, flat=flat)
    zipper(b, body.run(body.mid+2 if not b.low else 0, H*.42, H*.42), pulls=(len(body.pos[0])//3-4, -len(body.pos[0])//3+3))
    t = b.tree()
    base = lambda x, z: on(t, x, z)[0].y
    p = Panel(b, (.254, .335), .050, .108, .040, MAIN, .025, 60, base, .30, .014, .003, .018, .0060*soft, 9, .012)
    zipper(b, p.run(p.edge-2 if not b.low else 0, .15, .15), .012, (3, -4))
    if not b.low:                          # 下面一条斜拉链
        t2 = b.tree()
        zipper(b, [on(t2, -.095+.19*i/14, .108-.012*i/14) for i in range(15)], .011, (2,))
    label(b, 0, .235, .034, .034)
    side_pocket(b, body, W, .118, .165, -.078, .020, NET if not b.low else SECOND, 11)
    return W, H, D


def sport(b, soft=1., flat=True):
    W, H, D = .300, .450, .155
    body = Panel(b, (W, H), D, .100, .036, MAIN, taper=.28, belly=.014, amp=.0095*soft, seed=13, flat=flat)
    zipper(b, body.run(body.mid+3 if not b.low else 0, H*.52, H*.52), pulls=(3, -4))
    t = b.tree()
    base = lambda x, z: on(t, x, z)[0].y
    p = Panel(b, (.272, .190), .034, .018, .032, SECOND, .014, 52, base, .05, .012, .004, .014, .0070*soft, 15, .012)
    if not b.low:
        t2 = b.tree()
        zipper(b, [on(t2, .118-.236*i/18, .186) for i in range(19)], .012, (1,))
    side_pocket(b, body, W, .100, .150, -.072, .018, SECOND, 17)
    t3 = b.tree()                          # 两侧收紧带和插扣
    for s in (-1, 1):
        k = b.n(10, 1)
        line = []
        for i in range(k+1):
            y = -.022-.095*i/k
            h = t3.ray_cast(Vector((s*.6, y, .262)), -X*s)
            line.append((h[0]+h[1]*.0016, h[1]))
        b.ribbon([q for q, _ in line], [n for _, n in line], .020, .0024, WEB)
        if not b.low:
            m = line[k*6//10]
            u = (line[k*6//10+1][0]-line[k*6//10-1][0]).normalized()
            for o, w, g in ((-.013, .027, .007), (.010, .024, .0085)):
                b.ribbon([m[0]+m[1]*.0035+u*(o-.011), m[0]+m[1]*.0035+u*(o+.011)], [m[1]]*2, w, g, PLASTIC)
    label(b, 0, .330, .030, .030)
    return W, H, D


def outdoor(b, soft=1., flat=True):
    W, H, D = .305, .475, .170
    body = Panel(b, (W, H), D, .110, .050, MAIN, taper=.30, belly=.010, amp=.0070*soft, seed=21, flat=flat)
    zipper(b, body.run(body.mid+2 if not b.low else 0, H*.38, H*.38), pulls=(len(body.pos[0])//3-3, -len(body.pos[0])//3+2))
    t = b.tree()
    base = lambda x, z: on(t, x, z)[0].y
    p = Panel(b, (.228, .370), .042, .060, .050, SECOND, .028, 60, base, .20, .010, .003, .016, .0045*soft, 23, .012)
    if not b.low:
        t2 = b.tree()
        zipper(b, [on(t2, .086-.172*i/14, .322) for i in range(15)], .012, (2,))
        zs = (.285, .220, .155, .090)      # 弹力绳:两侧各四个织带环,之间交叉
        P = {}
        for s in (-1, 1):
            for z in zs:
                p0, n0 = on(t2, s*.098, z, .0015)
                p1, n1 = on(t2, s*.084, z, .0040)
                b.ribbon([p0, p1], [n0, n1], .012, .0035, WEB)
                P[s, z] = p1+n1*.0005
        def rope(a, c, lift):
            pts = []
            for i in range(13):
                q = a.lerp(c, i/12)
                h, n = on(t2, q.x, q.z)
                pts.append(Vector((q.x, min(q.y, h.y-.0030)-lift*math.sin(math.pi*i/12), q.z)))
            b.cord(pts, .0017, ZIP)
        for z0, z1 in zip(zs, zs[1:]):
            rope(P[-1, z0], P[1, z1], .0010)
            rope(P[1, z0], P[-1, z1], .0050)
        rope(P[-1, zs[0]], P[1, zs[0]], .002)
        a, c = P[-1, zs[-1]], P[1, zs[-1]]
        e = on(t2, 0, .062, .004)[0]
        rope(a, e, .001)
        rope(c, e, .001)
        b.ribbon([e+Vector((0, -.002, .008)), e+Vector((0, -.002, -.010))], [-Y, -Y], .013, .009, PLASTIC)
        for s in (-1, 1):
            pts = [e+Vector((s*.002, -.002, -.008)), e+Vector((s*.007, -.004, -.024)), e+Vector((s*.010, -.001, -.040))]
            b.cord([Vector(q) for q in spline(pts, 6)], .0017, ZIP)
    side_pocket(b, body, W, .112, .160, -.080, .022, SECOND, 25)
    return W, H, D


def band(b, t, pts, w, th, mat, lift=.0014):
    """贴着布面的一条带子。pts 是 (x, z)。"""
    line = [on(t, x, z) for x, z in pts]
    th, lift = (th, lift) if not b.low else (.010, -.001)   # 远景分段少,做厚一点埋进布面
    b.ribbon([p+q*lift for p, q in line], [q for _, q in line], w, th, mat)
    return line


def flap(b, soft=1., flat=True):
    """翻盖款:大翻盖,两条竖皮带加方扣,下面露出一个小口袋。"""
    W, H, D = .300, .420, .150
    Panel(b, (W, H), D, .070, .038, MAIN, taper=.20, belly=.012, amp=.0080*soft, seed=31, flat=flat)
    t = b.tree()
    Panel(b, (.236, .125), .030, .018, .030, MAIN, .022, 52, lambda x, z: on(t, x, z)[0].y, .05, .008, .003, .013, .0055*soft, 33, .012)
    t2 = b.tree()
    Panel(b, (.284, .262), .020, .066, .052, SECOND, .150, 60, lambda x, z: on(t2, x, z)[0].y, .10, .008, .002, .008, .0055*soft, 35, .010)
    t3 = b.tree()
    k = b.n(16, 3)
    for s in (-1, 1):
        line = band(b, t3, [(s*.078, .345-.268*i/k) for i in range(k+1)], .020, .003, WEB, .0030)
        if not b.low:
            p, q = on(b.tree(), s*.078, .190)
            for dz in (-.013, .013):       # 方扣:上下两根横条,两侧两根竖条
                b.ribbon([p+q*.003+Vector((-.016, 0, dz)), p+q*.003+Vector((.016, 0, dz))], [q, q], .005, .004, ZIP)
            for dx in (-.0145, .0145):
                b.ribbon([p+q*.003+Vector((dx, 0, -.014)), p+q*.003+Vector((dx, 0, .014))], [q, q], .005, .0036, ZIP)
    label(b, 0, .290, .044, .026)
    return W, H, D


def boxy(b, soft=1., flat=True):
    """方形款:四角方正,前面上下两个平口袋。"""
    W, H, D = .295, .425, .140
    body = Panel(b, (W, H), D, .046, .030, MAIN, taper=.08, belly=.008, edge=.018, amp=.0055*soft, seed=41, flat=flat)
    zipper(b, body.run(body.mid+3 if not b.low else 0, H*.30, H*.30), pulls=(5, -6))
    t = b.tree()
    base = lambda x, z: on(t, x, z)[0].y
    Panel(b, (.258, .190), .032, .022, .026, MAIN, .020, 52, base, .04, .006, .002, .012, .0045*soft, 43, .010)
    Panel(b, (.258, .150), .020, .034, .020, MAIN, .226, 52, base, .10, .005, .002, .010, .0040*soft, 45, .010)
    if not b.low:
        t2 = b.tree()
        zipper(b, [on(t2, .112-.224*i/18, .184) for i in range(19)], .012, (1,))
        zipper(b, [on(t2, .108-.216*i/18, .346) for i in range(19)], .012, (1,))
    label(b, -.080, .060, .040, .022)
    return W, H, D


def block(b, soft=1., flat=True):
    """撞色款:侧围和下口袋换一种颜色,中间一条织带。"""
    W, H, D = .300, .440, .155
    body = Panel(b, (W, H), D, .118, .040, MAIN, taper=.30, belly=.014, amp=.0075*soft, seed=51, side_mat=SECOND, flat=flat)
    zipper(b, body.run(body.mid+3 if not b.low else 0, H*.38, H*.38), pulls=(4, -5))
    t = b.tree()
    p = Panel(b, (.262, .205), .044, .064, .034, SECOND, .020, 52, lambda x, z: on(t, x, z)[0].y, .16, .012, .003, .016, .0060*soft, 53, .012)
    if not b.low:
        zipper(b, p.run(p.edge-2, .110, .110), .011, (3,))
    k = b.n(8, 1)
    band(b, b.tree(), [(0, .385-.125*i/k) for i in range(k+1)], .026, .003, WEB, .0022)
    label(b, 0, .110, .050, .026)
    return W, H, D


def satchel_body(b, flat=True):
    W, H, D = .350, .265, .092
    Panel(b, (W, H), D, .022, .030, MAIN, taper=.06, belly=.008, edge=.016, amp=.0065, seed=61, flat=flat)
    t = b.tree()
    Panel(b, (.352, .212), .017, .018, .036, SECOND, .048, 64, lambda x, z: on(t, x, z)[0].y, .05, .006, .002, .007, .0060, 63, .008)
    if not b.low:
        zipper(b, [on(b.tree(), .115-.230*i/18, .150) for i in range(19)], .012, (1,))
    label(b, .115, .090, .046, .026)
    return W, H, D


def satchel(b):
    """斜挎包立着,长肩带落在包后面的地上。"""
    W, H, D = satchel_body(b)
    g = .0128
    side = [((.166, -D/2, .205), X), ((.181, -D/2+.004, .245), X*.9+Z*.3), ((.182, -.012, .262), X*.5+Z), ((.180, .022, .215), X*.4+Y+Z*.4), ((.172, .046, .115), Y+Z*.2),
            ((.150, .082, .030), Y*.7+Z*.8), ((.110, .118, g), Z), ((.050, .140, g), Z)]
    pts = [((-p[0], p[1], p[2]), Vector((-q.x, q.y, q.z))) for p, q in side]+side[::-1]
    P = spline([(*p, *q.normalized()) for p, q in pts], b.n(64, 16))
    b.ribbon([p[:3] for p in P], [Vector(p[3:]).normalized() for p in P], .032, .0036, WEB)
    b.warp(lambda p: (p.x, p.y+D/2, max(p.z-.010, 0)))


def desk_data():
    """课桌网格,换到挂钩坐标。"""
    if not hasattr(desk_data, 'data'):
        with bpy.data.libraries.load(str(ROOT/'models/blender/Classroom_Set.blend')) as (a, c):
            c.objects = ['SM_中华中学课桌_LOD0']
        o, inv = c.objects[0], HOOK.inverted()
        desk_data.data = [inv @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
    return desk_data.data


def settle(b, n, yaw):
    """挂着的包怎么落位。重心要往挂钩正下方去,包就朝课桌靠;立柱在一侧(本地 +X)挡住,
    那一侧贴着立柱,另一侧往桌下转进去 yaw 度。推到刚碰上课桌为止。返回同样的变换。"""
    R = Matrix.Rotation(-math.radians(yaw), 4, 'Z')
    V, F = desk_data()
    desk = BVHTree.FromPolygons(V, F)
    P, f0 = [R @ p for p in b.v[n:]], [tuple(i-n for i in f[0]) for f in b.f if min(f[0]) >= n]
    hit = lambda d: bool(BVHTree.FromPolygons([p+Y*d for p in P], f0).overlap(desk))
    d = -.10
    assert not hit(d), '落位的起点就碰到课桌'
    while not hit(d+.004):
        d += .004
    lo, hi = d, d+.004
    for _ in range(5):
        m = (lo+hi)/2
        lo, hi = (lo, m) if hit(m) else (m, hi)
    M = Matrix.Translation((0, lo-.0003, 0)) @ R
    b.warp(lambda p: M @ p, n)
    return M


def left(fn):
    """课桌左侧挂钩用的镜像版:网格左右翻转,面的朝向一起翻回来。"""
    def g(b):
        fn(b)
        b.v = [Vector((-p.x, p.y, p.z)) for p in b.v]
        b.f = [(f[::-1], m, uv[::-1]) for f, m, uv in b.f]
    return g


def taut(b, pts, soft=.004, part=5):
    """受力绷紧的带子:点和点之间是直线,只在折点处有一点圆角。pts 是 [(点, 法线)]。"""
    pts = [(Vector(p), Vector(q).normalized()) for p, q in pts]
    out = [(*pts[0][0], *pts[0][1])]
    part, soft = (1, 0) if b.low else (part, soft)
    for i in range(1, len(pts)):
        (a, na), (c, nc) = pts[i-1], pts[i]
        L = (c-a).length
        e0 = min(soft, L*.4) if i > 1 else 0
        e1 = min(soft, L*.4) if i < len(pts)-1 else 0
        for k in range(1 if i == 1 or b.low else 0, part+1):    # 直线段,法线沿途慢慢转
            t = (e0+(L-e0-e1)*k/part)/L
            out.append((*a.lerp(c, t), *na.lerp(nc, t)))
        if e1 and not b.low:                           # 折点的圆角
            d = pts[i+1][0]-c
            f = c+d.normalized()*min(soft, d.length*.4)
            s0 = c+(a-c).normalized()*e1
            out.append((*(s0*.25+c*.5+f*.25), *nc))
    return out


def hang(b, side, h0, thick, w0, grow=.022, M=None, fixed=0):
    """一条带子,中段搭在挂钩槽里。side 是右半边从包到钩子的 [(点, 法线)],前 fixed 个点跟着包走。"""
    side = side+[((.0315, 0, h0), X*.5+Z), ((.012, 0, h0), Z)]
    L = [(Vector((-p[0], p[1], p[2])), Vector((-q.x, q.y, q.z))) for p, q in side]
    side = [(Vector(p), q) for p, q in side]
    if M:
        N = M.to_3x3()
        side, L = ([(M @ p, N @ q) if i < fixed else (p, q) for i, (p, q) in enumerate(k)] for k in (side, L))
    pts = L+[(Vector((0, 0, h0)), Z)]+side[::-1]
    P = taut(b, pts)
    b.ribbon([p[:3] for p in P], [Vector(p[3:]).normalized() for p in P], [.008+(w0-.008)*min(1, max(0, (abs(p[0])-.032)/grow)) for p in P], thick, WEB)


def satchel_hook(b):
    n = len(b.v)
    W, H, D = satchel_body(b, False)
    top, back = -.265, -.053
    b.warp(lambda p: (p.x, p.y+back, p.z+top-H))
    M = settle(b, n, 5)
    y = back-D/2
    y -= .014                              # 往外一点,让开立柱
    hang(b, [((.172, y, top-.062), X), ((.1805, y, top-.020), X)], .0029, .0036, .024, .06, M, 2)


def pouch(b):
    """束口袋:袋口收拢,两条抽绳挂在钩子上,绳尾沿背面连到底角。"""
    W, H, D, top, back = .330, .390, .090, -.115, -.056
    n = len(b.v)
    Panel(b, (W, H), D, .050, .045, MAIN, taper=.62, belly=.018, bulge=.012, edge=.030, amp=.0125, seed=71, lean=.42)
    Panel(b, (.205, .046), .036, .012, .010, MAIN, H-.018, 52, lambda x, z: 0, .0, .006, .002, .010, .0110, 73)
    k = b.n(28, 5)
    t = b.tree()
    ring = []                              # 收口处绕一圈的绳
    for i in range(k+1):
        a = math.pi*(.02+.96*i/k)
        ring.append(on(t, .096*math.cos(a), H-.014))
    b.ribbon([p+q*.0016 for p, q in ring], [q for _, q in ring], .008, .004, WEB)
    if not b.low:                          # 袋口的竖褶
        def pleat(p):
            u = max(0, 1-abs(p.z-(H-.014))/.075)
            return (p.x, p.y+.0060*math.sin(p.x*150)*u*u*(1 if p.y < -.012 else .15), p.z)
        b.warp(pleat, n)
    label(b, .070, .080, .044, .026)
    b.warp(lambda p: (p.x, p.y+back, p.z+top-H), n)
    for s in (-1, 1):
        k = b.n(12, 3)
        t = b.tree(0)
        line = []
        for i in range(k+1):
            h = t.ray_cast(Vector((s*(.088+.052*i/k), .4, top-.020-(H-.075)*i/k)), -Y)
            if h[0] is None:
                h = t.find_nearest(Vector((s*(.088+.052*i/k), back+.02, top-.020-(H-.075)*i/k)))
            line.append((h[0]+h[1]*.0013, h[1]))
        b.ribbon([p for p, _ in line], [q for _, q in line], .007, .0032, WEB)
    M = settle(b, n, 6)
    for lv, dy in enumerate((-.004, -.020)):
        hang(b, [((.080, back+dy, top-.022), X*.3-Y if lv else X*.3+Y), ((.078, back+dy-.006, top+.006), X)], .0024+lv*.0036, .0032, .008, .022, M, 2)


# ── 提手、背带、姿态 ─────────────────────────────────

def handle(b, H, y=-.018, rise=.040, half=.046):
    pts = [(-half, y, H-.022), (-half*.92, y, H+rise*.55), (-half*.45, y, H+rise), (half*.45, y, H+rise), (half*.92, y, H+rise*.55), (half, y, H-.022)]
    P = spline(pts, b.n(18, 5))
    c = Vector((0, y, H-.03))
    b.ribbon(P, [(Vector(p)-c).normalized() for p in P], .022, .005, WEB, .001)


def strap(b, pts, normals, pad=.62, wide=.062, thin=.024, clear=None):
    """背带:上段是厚垫,下段是窄织带加调节扣。两段首尾相搭。"""
    n = b.n(34, 5)
    P = spline([(*p, *q) for p, q in zip(pts, normals)], n)
    k = round(n*pad)
    p, q = [Vector(r[:3]) for r in P], [Vector(r[3:]).normalized() for r in P]
    if clear:                              # 贴着家具的一段:哪里会压进去就沿法线抬起来
        lift = []
        for i, (a, c) in enumerate(zip(p, q)):
            t = (p[min(i+1, n)]-p[max(i-1, 0)]).normalized()
            c = (c-t*c.dot(t)).normalized()
            u, w, h = c.cross(t), (wide if i <= k else thin+.010)/2+.001, .006 if i <= k else .0043
            up = 0
            for m in range(-6, 7):
                for e in (-.4, 0, .4):
                    o = a+u*w*m/6+t*e*.02
                    hit = clear.ray_cast(o+c*.04, -c, .06)
                    if hit[0] is not None:
                        up = max(up, .04-hit[3]+h+.0010)
            lift.append(up)
        lift = [max(lift[max(0, i-1):i+2]) for i in range(n+1)]
        p = [a+c*g for a, c, g in zip(p, q, lift)]
    taper = lambda i: thin+.006+(wide-thin-.006)*min(1, (k-i)/(n*.16))**.7 if i < k else thin+.006
    b.ribbon(p[:k+1], q[:k+1], [taper(i)*(.80+.20*min(1, i/(n*.12))) for i in range(k+1)], .012, MAIN, .0015)
    b.ribbon(p[k-1:], q[k-1:], thin, .0028, WEB)
    if not b.low:
        d = (p[k+1]-p[k-1]).normalized()
        c = p[k]+d*.010
        b.ribbon([c-d*.013+q[k]*.001, c+d*.013+q[k]*.001], [q[k]]*2, thin+.010, .0085, PLASTIC)


def straps_free(b, W, H, out=.055, flat=False):
    """立着时背带在背后自然垂成弧。"""
    for s in (-1, 1):
        pts = [(s*.052, -.004, H*.90), (s*.058, out*.45, H*.89), (s*.070, out, H*.74), (s*.092, out*1.02, H*.48), (s*.112, out*.62, H*.24), (s*.122, .010, H*.085), (s*.124, -.008, H*.065)]
        nor = [(0, .5, 1), (0, .6, .8), (0, 1, .25), (0, 1, 0), (0, 1, -.35), (0, .9, -.5), (0, .7, -.7)]
        strap(b, pts, nor)


def stand(b, style):
    W, H, D = style(b)
    handle(b, H)
    straps_free(b, W, H)
    b.warp(lambda p: (p.x*(1+.05*max(0, 1-p.z/.06)), p.y+D/2, max(p.z-.010, 0)))   # 装满后底面压平


def slouch(b, style):
    """没装多少东西,坐在地上,上半截往前塌。"""
    n, b.loose = len(b.v), 1
    W, H, D = style(b, 1.7)
    handle(b, H, rise=.030)
    straps_free(b, W, H, .040)
    bend, sq = 1.15, .80
    m = 200                                # 中线:越往上越往前弯
    cy, cz, line = -D/2, 0, []
    for i in range(m+1):
        t = i/m*1.15
        a = bend*max(0, (t-.22)/.78)**1.5
        line.append((cy, cz, a))
        cy -= math.sin(a)*H*sq*1.15/m
        cz += math.cos(a)*H*sq*1.15/m
    def f(p):
        t = max(0, min(1.15, p.z/H))
        y0, z0, a = line[int(round(t/1.15*m))]
        i = t/1.15*m
        lo = min(int(i), m-1)
        y0, z0, a = (line[lo][k]+(line[lo+1][k]-line[lo][k])*(i-lo) for k in range(3))
        fold = .013*math.sin(t*15+p.x*5)*min(1, t*4)*(1 if p.y < -.02 else .35)
        d = (p.y+D/2)*(1-.22*t)-fold*(1 if p.y < -D/2 else -.5)
        return (p.x*(1+.10*math.sin(min(1, t)*math.pi*.9)), y0+math.cos(a)*d+D/2, z0+math.sin(a)*d)
    b.warp(f, n)
    lo = min(p.z for p in b.v)
    b.warp(lambda p: (p.x, p.y, max(0, p.z-max(lo, 0)-.006)))


def lying(b, style):
    """躺在地上,正面朝上,瘪着;背带从身下摊到两边。"""
    b.loose = 1.5
    W, H, D = style(b, 1.8, False)
    def f(p):
        t = max(0, min(1, p.z/H))
        y = -p.y
        edge = min(1, max(0, y)/.03)
        sag = .62-.16*math.sin(t*math.pi*1.4+.3)+.06*math.sin(p.x*21+t*9)
        return (p.x*(1.06+.05*math.sin(t*5)), p.z-H/2+.010*math.sin(p.x*13)*t, max(0, y*sag*edge+y*(1-edge)))
    b.warp(f)
    y1 = H/2
    n = len(b.v)
    handle(b, H, y=-.030, rise=.036)
    b.warp(lambda p: (p.x, p.z-H/2+.004, .020-(p.y+.030)*.8-.010*max(0, (p.z-H)/.036)), n)
    for s in (-1, 1):
        g = .0068
        pts = [(s*.060, y1-.050, g+.004), (s*.130, y1-.030, g), (s*.200, y1-.060, g), (s*.232, y1-.160, g), (s*.215, y1-.270, g), (s*.165, y1-.350, g), (s*.120, y1-.385, g+.003)]
        strap(b, pts, [Z]*7)
    b.warp(lambda p: (p.x, p.y, max(p.z, 0)))


def hooked(b, style):
    """提手挂在课桌侧钩上,包背贴住立柱,另一侧往桌下转进去。背带收在立柱内侧,不夹在中间。"""
    n = len(b.v)
    W, H, D = style(b, 1.15, False)
    top, back = -.052, -.070               # 挂钩坐标里包顶和包背的初始位置
    for s in (-1, 1):
        q = H
        pts = [(s*.044, -.004, q*.90), (s*.045, .009, q*.87), (s*.050, .0125, q*.70), (s*.056, .0135, q*.45), (s*.058, .0120, q*.24), (s*.060, .006, q*.11), (s*.060, -.006, q*.085)]
        strap(b, pts, [(0, .8, .6), (0, 1, .4), Y, Y, Y, (0, 1, -.3), (0, .8, -.6)], wide=.052)
    b.warp(lambda p: (p.x, back+p.y, top+p.z-H), n)
    M = settle(b, n, 9)
    N = M.to_3x3()
    r = .0028                              # 带子半厚,底面正好落在钩槽上
    pts, nor = [], []
    for s in (-1, 1):
        a, c = M @ Vector((s*.050, back-.016, top-.018)), M @ Vector((s*.050, back-.012, top+.004))
        side = [(a, N @ Vector((s, .3, .1))), (c, N @ Vector((s, .3, .3))), (Vector((s*.0315, 0, r+.0006)), Vector((s*.5, 0, 1))), (Vector((s*.012, 0, r+.0006)), Z)]
        side = side if s < 0 else [(Vector((0, 0, r+.0006)), Z)]+side[::-1]
        pts += [p for p, _ in side]
        nor += [q for _, q in side]
    P = taut(b, zip(pts, nor))
    wd = [.008+.013*min(1, max(0, (abs(p[0])-.032)/.014)) for p in P]   # 钩槽是圆的,这一段收窄
    b.ribbon([p[:3] for p in P], [Vector(p[3:]).normalized() for p in P], wd, 2*r, WEB)


def chair_front(x, z):
    """椅背正面在 (x, z) 处的点和法线。"""
    sh = chair_front.shell
    best = min((sh.L*(.45+.55*i/160) for i in range(161)), key=lambda s: abs(sh.frame(x, s)[0].z-z))
    return sh.frame(x, best)


chair_front.shell = C.Shell()


def chair_tree():
    if not hasattr(chair_tree, 'data'):
        with bpy.data.libraries.load(str(ROOT/'models/blender/Classroom_Set.blend')) as (a, b):
            b.objects = ['SM_中华中学课椅_LOD0']
        o = b.objects[0]
        chair_tree.data = [v.co.copy() for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
    return BVHTree.FromPolygons(*chair_tree.data)


def chaired(b, style):
    """两条背带套过椅背上沿,包贴在椅背后面。坐标就是课椅的坐标。"""
    W, H, D = style(b, 1.15, False)
    handle(b, H, y=-.040, rise=.026)
    z0 = .800-H
    b.warp(lambda p: (p.x, p.y+CHAIR_Y, p.z+z0))
    sh = chair_front.shell
    for s in (-1, 1):
        top = sh.frame(s*.085, sh.L)[0]
        pts, nor = [(s*.056, CHAIR_Y-.010, .768), (s*.066, CHAIR_Y+.004, .804), (s*.080, top.y-.009, top.z+.0098)], [(0, -.9, .5), (0, -.7, .7), (s*.137, -.15, 1)]
        pts.append((s*.088, top.y+.0105, top.z+.0045))
        nor.append((s*.1, .75, .7))
        for x, z in ((.096, .770), (.108, .725), (.124, .675), (.146, .630)):
            p, n = chair_front(s*x, z)
            pts.append(p+n*(.0088 if z > .65 else .0075))
            nor.append(n)
        p, n = chair_front(s*.172, .592)
        pts += [p+n*.0085, Vector((s*.2065, -.122, .574)), Vector((s*.2165, -.164, .552)), *(Vector((s*.2165, -.164, .552)).lerp(Vector((s*.146, -.244, .425)), k) for k in (.25, .5, .75, 1)), Vector((s*.134, -.250, .405))]
        nor += [n+X*s*.3, X*s*.8+Y*.7, X*s+Y*.1, *[X*s+Y*.3]*4, X*s+Y*.2]
        strap(b, pts, nor, .52, .056, .022, chair_tree())


def tote(b):
    """布手提袋,两条提带一起挂在侧钩上。"""
    W, H, D, top = .320, .300, .090, -.165
    n, m, th = b.n(64, 14), b.n(16, 3), .0016
    back = -.052                           # 立柱外侧
    def ring(t, inner):
        """t 从 0(底)到 1(口)。"""
        w = (W-.030*(1-t))/2*(1-.02*math.sin(t*3))
        d = (D*(.62+.38*math.sin(min(1, t*1.35+.28)*math.pi*.72))*(1-.35*t**3))/2
        z = top-H+H*t
        out = []
        for i in range(n):
            a = math.tau*i/n
            e = .42                        # 接近方的椭圆
            x = math.copysign(abs(math.cos(a))**e, math.cos(a))*w
            y = math.copysign(abs(math.sin(a))**e, math.sin(a))*d
            k = (.005*math.sin(x*58+t*4)*t*t+.016*noise.noise(Vector((x*9, y*5, z*8)))-.010*max(0, .25-abs(noise.noise(Vector((x*11+z*9, y*4, z*15-x*6)))))*2)*(1 if y < 0 else .15)*math.sin(math.pi*min(1, .12+t))
            r = 1-(th/w if inner else 0), 1-(th/d if inner else 0)
            pull = .006*math.cos(x/W*math.tau*1.55)*t**6   # 提带处把袋口拎高
            out.append(Vector((x*r[0], back-D/2-.004+(y*r[1])+k, z+pull+(.0016 if inner and t == 0 else 0))))
        return out
    rows = [[p.lerp(sum(ring(0, False), Vector())/n, q) for p in ring(0, False)] for q in b.n((.9, .5, .15), (.6,))]
    rows += [ring(i/m, False) for i in range(m+1)]
    rows += [ring(1-i/m, True) for i in range(m+1)]
    rows += [[p.lerp(sum(ring(0, True), Vector())/n, q) for p in ring(0, True)] for q in b.n((.15, .5, .9), (.6,))]
    first = len(b.v)
    b.v += [p for r in rows for p in r]
    for j in range(len(rows)-1):
        for i in range(n):
            ids = [first+j*n+i, first+j*n+(i+1) % n, first+(j+1)*n+(i+1) % n, first+(j+1)*n+i]
            b.quad(ids, MAIN, [((k % n if k-i < 1 or i < n-1 else n)*.82/n/.04, r*.02/.04) for k, r in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))])
    b.quad([first+i for i in range(n)][::-1], MAIN, [(0, 0)]*n)
    b.quad([first+(len(rows)-1)*n+i for i in range(n)], MAIN, [(0, 0)]*n)
    t, r = b.tree(0), .0009
    spots = {(s, q, z): (lambda h: h[0]+h[1]*(r+.0003))(t.ray_cast(Vector((q*.080, back-D/2-.004+.3*s, z)), Vector((0, -s, 0)))) for s in (-1, 1) for q in (-1, 1) for z in (top-.060, top-.012)}
    M = settle(b, first, 5)
    N = M.to_3x3()
    for lv, (s, face) in enumerate(((1, Y), (-1, -Y))):   # 靠桌的一条在下,朝外的一条在上
        spot = lambda q, z: M @ spots[s, q, z]
        h0 = .0011+r+lv*(2*r+.0004)
        pts, nor = [], []
        for q in (-1, 1):
            rim = M @ (M.inverted() @ spot(q, top-.012)+Z*.014)      # 先贴着袋口出来,再直奔钩子
            side = [(spot(q, top-.060), N @ face), (spot(q, top-.012), N @ face), (rim, N @ face), (Vector((q*.0315, 0, h0)), face*.3+X*q*.4+Z), (Vector((q*.012, 0, h0)), Z)]
            pts += [p for p, _ in side] if q < 0 else [Vector((0, 0, h0))]+[p for p, _ in side][::-1]
            nor += [c for _, c in side] if q < 0 else [Z]+[c for _, c in side][::-1]
        P = taut(b, zip(pts, nor))
        wd = [.008+.016*min(1, max(0, (abs(p[0])-.032)/.022)) for p in P]
        b.ribbon([p[:3] for p in P], [Vector(p[3:]).normalized() for p in P], wd, 2*r, WEB)


ITEMS = [  # 名称、英文、颜色、[(姿态, 构造)]、参照、说明
    ('经典款', 'BagClassic', ('深蓝', '黑', '灰', '酒红', '军绿', '粉'), [('立', lambda b: stand(b, classic)), ('塌', lambda b: slouch(b, classic)), ('挂侧钩右', lambda b: hooked(b, classic)), ('挂侧钩左', left(lambda b: hooked(b, classic))), ('挂椅背', lambda b: chaired(b, classic))],
     'wb01,姿态参照 bb01、bb04', '圆顶,前面一个大口袋。'),
    ('圆顶款', 'BagDome', ('黑', '米', '雾紫', '浅蓝'), [('立', lambda b: stand(b, dome)), ('塌', lambda b: lying(b, dome))], 'wb02,姿态参照 bb04 至 bb06', '两层拱形拉链,两侧网袋。'),
    ('运动款', 'BagSport', ('黑', '米', '粉', '薄荷'), [('立', lambda b: stand(b, sport)), ('挂侧钩右', lambda b: hooked(b, sport)), ('挂侧钩左', left(lambda b: hooked(b, sport))), ('挂椅背', lambda b: chaired(b, sport))], 'wb03', '上下两格,两侧收紧带和插扣。'),
    ('户外款', 'BagOutdoor', ('浅蓝', '黑', '军绿', '黄'), [('立', lambda b: stand(b, outdoor))], 'wb04', '前面交叉弹力绳。'),
    ('手提袋', 'ToteBag', ('橙', '米白', '薄荷', '黑'), [('挂侧钩右', tote), ('挂侧钩左', left(tote))], 'bb08', '布袋,两条提带挂在课桌侧钩上。'),
    ('翻盖款', 'BagFlap', ('军绿', '咖', '深蓝', '黑'), [('立', lambda b: stand(b, flap)), ('塌', lambda b: slouch(b, flap))], '没有对应照片,按常见款设计', '大翻盖,两条竖带加方扣。'),
    ('方形款', 'BagBox', ('黑', '灰', '深蓝', '米'), [('立', lambda b: stand(b, boxy)), ('挂侧钩右', lambda b: hooked(b, boxy)), ('挂侧钩左', left(lambda b: hooked(b, boxy)))], 'bb02 的方正外形,其余按常见款设计', '四角方正,前面两个平口袋。'),
    ('撞色款', 'BagTwoTone', ('蓝黄', '黑红', '粉紫', '绿米'), [('立', lambda b: stand(b, block)), ('挂椅背', lambda b: chaired(b, block))], '没有对应照片,按常见款设计', '侧围和下口袋是另一种颜色。'),
    ('斜挎包', 'Satchel', ('黑', '咖', '米白', '酒红'), [('立', satchel), ('挂侧钩右', satchel_hook), ('挂侧钩左', left(satchel_hook))], '没有对应照片,按常见款设计', '横长的翻盖包,一条长肩带。'),
    ('束口袋', 'DrawstringBag', ('深蓝', '黄', '粉', '灰'), [('挂侧钩右', pouch), ('挂侧钩左', left(pouch))], '没有对应照片,按常见款设计', '抽绳收口的轻便袋。'),
]
HOW = {'立': '装满,立在地上,原点在底面中心。', '塌': '没装多少东西,放地上或桌上,原点在底面中心。', '挂侧钩右': '用在课桌右侧挂钩,原点在槽底,放法见说明。', '挂侧钩左': '用在课桌左侧挂钩,是右侧的镜像,原点在槽底,放法见说明。', '挂椅背': '原点就是课椅原点,和课椅用同一个变换。'}


# ── 资产 ─────────────────────────────────────────────

def materials():
    img = {}
    for k, p in (('布', T.FABRIC), ('网', T.NET)):
        img[k] = bpy.data.images.load(str(p))
        img[k].pack()
    img['布'].colorspace_settings.name = 'Non-Color'
    def one(name, color, rough, weave=0, net=False):
        m = bpy.data.materials.new('书包 | '+name)
        m.use_nodes = True
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = color
        bs.inputs['Roughness'].default_value = rough
        m.diffuse_color = color
        if weave:
            t, q = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeNormalMap')
            t.image, t.location, q.location = img['布'], (-620, -200), (-300, -200)
            q.inputs['Strength'].default_value = weave
            nt.links.new(t.outputs['Color'], q.inputs['Color'])
            nt.links.new(q.outputs['Normal'], bs.inputs['Normal'])
        if net:
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image, t.location = img['网'], (-420, 100)
            nt.links.new(t.outputs['Alpha'], bs.inputs['Alpha'])
            m.surface_render_method = 'DITHERED'
        return m
    out = {}
    for c, (a, s, w, z) in COLORS.items():
        out[c] = [one(f'{MATS[0]} {c}', a, .82, .55), one(f'{MATS[1]} {c}', s, .80, .55), one(f'{MATS[2]} {c}', w, .74, .8), one(MATS[3], rgb(28, 28, 30), .42) if c == next(iter(COLORS)) else None,
                  one(f'{MATS[4]} {c}', z, .40), one(f'{MATS[5]} {c}', w, .7, 0, True), one(MATS[6], rgb(226, 224, 216), .7, .3) if c == next(iter(COLORS)) else None]
        out[c][3], out[c][6] = out[next(iter(COLORS))][3], out[next(iter(COLORS))][6]
    return out


def make(item):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mats, made = materials(), {}
    name, en, colors, poses, photo, text = item
    for pose, fn in poses:
        for lod in (0, 1):
            b = Build(bool(lod))
            fn(b)
            me, used = b.mesh(f'书包_{name}_{pose}_LOD{lod}', mats[colors[0]])
            for color in colors:           # 几种颜色共用网格,材质挂在对象上
                tag = f'{name}_{pose}_{color}'
                o = bpy.data.objects.new(f'SM_书包_{tag}_LOD{lod}', me)
                c = S.collection(f'书包_{tag}_LOD{lod}')
                c.objects.link(o)
                for slot, k in zip(o.material_slots, used):
                    slot.link = 'OBJECT'
                    slot.material = mats[color][k]
                o['依据'] = f'references/书包 {photo};用户 2026-12-31 要求多做款式和颜色'
                o['可信度'] = '参照照片外形设计,不照抄品牌标志。推定:全部尺寸、背面、背带和颜色。'
                o['未核实'] = '本校学生实际用什么书包;实物尺寸。'
                o['说明'] = ('近景版。' if not lod else '远景版。')+text+HOW[pose]
                made[pose, color, lod] = c, [o]
    S.purge()
    bpy.context.view_layer.update()
    for (pose, color, lod), (_, parts) in made.items():
        if color == colors[0]:
            print(f'{en} {pose} LOD{lod}: {S.tris(parts)} 三角面,', ' × '.join(f'{v*1000:.0f}' for v in parts[0].dimensions), 'mm')
    return made


def shot(sc, cam, name, objs, view, lens=60, size=(1100, 900), margin=.92):
    P = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max))
    c, r = (lo+hi)/2, (hi-lo).length/2
    S.lamp(sc.collection, c+Vector((-1.5, -1.6, 1.9))*r*2, c, 1.5*r*2, 34*(r*2)**2, True)
    S.lamp(sc.collection, c+Vector((1.8, -1.2, .9))*r*2, c, 1.1*r*2, 13*(r*2)**2, True)
    v = Vector(view).normalized()
    S.shoot(sc, cam, name, c+v*(r/math.sin(math.atan(18*size[1]/size[0]/lens))*margin), c, lens, size, .45)


def furniture():
    with bpy.data.libraries.load(str(ROOT/'models/blender/Classroom_Set.blend')) as (a, b):
        b.objects = ['SM_中华中学课桌_LOD0', 'SM_中华中学课椅_LOD0']
    for o in b.objects:
        o.use_fake_user = True
    return b.objects


def portraits(item, made):
    """每个姿态一张,颜色并排;挂着的连课桌椅一起拍。"""
    name, en, colors, poses, *_ = item
    keep = {o for _, p in made.values() for o in p}
    for pose, _ in poses:
        if pose == '挂侧钩左':               # 右侧的镜像,不另拍
            continue
        for lod in (0, 1) if pose == '立' else (0,):
            sc, cam = K.scene()
            put = lambda o, M: (d := bpy.data.objects.new('摆放', o.data), sc.collection.objects.link(d), setattr(d, 'matrix_world', M))[0]
            def bag(color, M):
                src = made[pose, color, lod][1][0]
                d = put(src, M)
                for a, q in zip(d.material_slots, src.material_slots):
                    a.link, a.material = 'OBJECT', q.material
                return d
            K.stage(sc, (172, 172, 170))
            file = f'items/{en}_{ {"立": "Stand", "塌": "Soft", "挂侧钩右": "Hook", "挂侧钩左": "Hook", "挂椅背": "Chair"}[pose]}{"_LOD1" if lod else ""}.jpg'
            if pose in ('立', '塌'):
                D = [bag(c, Matrix.Translation(((i % 3-(min(len(colors), 3)-1)/2 if len(colors) > 4 else i-(len(colors)-1)/2)*(.42 if pose == '立' else .60), -(i//3)*.55 if len(colors) > 4 else 0, 0))) for i, c in enumerate(colors)]
                bpy.context.view_layer.update()
                shot(sc, cam, file, D, (.35, -1, .38 if pose == '立' else .8))
            else:
                desk, chair = furniture()
                if pose == '挂侧钩右':
                    put(desk, Matrix())
                    d = bag(colors[0], HOOK)
                    view = (1.0, -.95, .42)
                else:
                    put(chair, Matrix())
                    d = bag(colors[0], Matrix())
                    view = (.75, -1, .45)
                bpy.context.view_layer.update()
                shot(sc, cam, file, [d], view, margin=1.15)
            K.clean(sc, keep)
            for o in [o for o in bpy.data.objects if o not in keep]:
                bpy.data.objects.remove(o)


def save(item, made):
    name, en, colors, poses, *_ = item
    for (pose, color, lod), (c, parts) in made.items():
        c.asset_mark()
        c.asset_data.description = parts[0]['说明']
        c.asset_data.catalog_id = CATALOG
        for t in ('书包', '教室', '中华中学'):
            c.asset_data.tags.new(t)
        png = OUT/f'items/{en}_{ {"立": "Stand", "塌": "Soft", "挂侧钩右": "Hook", "挂侧钩左": "Hook", "挂椅背": "Chair"}[pose]}.jpg'
        if png.exists():
            with bpy.context.temp_override(id=c):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=str(png))
        hide = (pose, color, lod) != (poses[0][0], colors[0], 0)
        S.layer(c.name).hide_viewport = hide
        c.hide_render = hide
    S.purge()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{en}.blend'), compress=True)


def fetch(lod=0):
    have = {}
    for it in ITEMS:
        with bpy.data.libraries.load(str(ASSETS/f'{it[1]}.blend')) as (a, b):
            b.objects = [n for n in a.objects if n.endswith(f'LOD{lod}')]
        for o in b.objects:
            o.use_fake_user = True
            have[o.name[len('SM_书包_'):-5]] = o
    return have


def export():
    for lod in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = {}
        for o in fetch(lod).values():
            o.use_fake_user = False
            bpy.context.scene.collection.objects.link(o)
            for slot in o.material_slots:
                slot.material = mats.setdefault(slot.material.name.split('.')[0], slot.material)
        img = {}
        for m in mats.values():            # 贴图也只留一份
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.image = img.setdefault(n.image.name.split('.')[0], n.image)
        S.purge()
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'Bags_LOD{lod}.glb'), use_selection=True, export_extras=True, export_animations=False)


# 示范:(列, 行, 挂右钩, 挂左钩, 椅背, [(地上的包, x, y, 转角)])
# 过道宽 0.82 m,和教学楼的教室相近。
ROOM = [(0, 0, '', '手提袋_挂侧钩左_橙', '撞色款_挂椅背_蓝黄', []), (1, 0, '经典款_挂侧钩右_酒红', '', '', []), (3.35, 0, '', '方形款_挂侧钩左_灰', '', []), (4.35, 0, '束口袋_挂侧钩右_黄', '', '运动款_挂椅背_薄荷', []),
        (0, 1, '', '斜挎包_挂侧钩左_咖', '', [('户外款_立_浅蓝', 1.02, -.86, -15)]), (1, 1, '手提袋_挂侧钩右_米白', '', '经典款_挂椅背_粉', []),
        (3.35, 1, '', '', '经典款_挂椅背_军绿', [('圆顶款_塌_黑', -.72, -.02, 35)]), (4.35, 1, '运动款_挂侧钩右_黑', '', '', [('翻盖款_立_军绿', -.92, -.98, 18), ('斜挎包_立_酒红', .36, -.94, -22)])]


def room(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam = K.scene()
    desk, chair = furniture()
    have = fetch(int(name == 'RoomLOD1'))
    def put(o, M):
        d = bpy.data.objects.new('摆放', o.data)
        d.matrix_world = M
        sc.collection.objects.link(d)
        for a, q in zip(d.material_slots, o.material_slots):
            if q.link == 'OBJECT':
                a.link, a.material = 'OBJECT', q.material
    K.stage(sc, (188, 184, 174))
    for col, row, right, left, back, floor in ROOM:
        M = Matrix.Translation(((col-2.17)*.604, -row*1.10, 0))
        put(desk, M)
        N = M @ Matrix.Translation((0, -.46, 0))
        put(chair, N)
        if right:
            put(have[right], M @ HOOK)
        if left:
            put(have[left], M @ HOOK_L)
        if back:
            put(have[back], N)
        for o, x, y, a in floor:
            put(have[o], M @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
    S.lamp(sc.collection, (-2.4, -3.2, 3.2), (0, -.6, .4), 2.2, 120, True)
    S.lamp(sc.collection, (2.8, -2.4, 2.2), (0, -.6, .4), 1.6, 60, True)
    S.shoot(sc, cam, name+'.jpg', (1.35, -5.6, 2.35), (.05, -.86, .34), 45, (1900, 1100), .35)


def main():
    for p in (ASSETS, GLB, OUT/'items'):
        p.mkdir(parents=True, exist_ok=True)
    for it in ITEMS:
        if PICK and it[1] not in PICK:
            continue
        made = make(it)
        if not SAVE:
            portraits(it, made)
        if not (DRAFT or SHOOT):
            save(it, made)
    if not (DRAFT or SHOOT or PICK):
        (HOME/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CATALOG}:书包:书包\n', encoding='utf-8')
        export()
    if not SAVE:
        ready = all((ASSETS/f'{it[1]}.blend').exists() for it in ITEMS)
        for k in ('Room', 'RoomLOD1'):
            if ready and (not PICK or k in PICK):
                room(k)


if __name__ == '__main__':
    main()
