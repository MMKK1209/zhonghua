"""中华中学书本资产:8 种单本,6 种书堆。Blender 5.3 后台生成。

先运行 python scripts/books_tex.py 出贴图集,再运行:
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/books.py
参数:-- save 只写模型,沿用已有预览图;-- shots 只出图;-- draft 出低采样草图,不写模型。
再写英文文件名或机位名只处理那几件,如 -- shots StackNeat Desk。
单位米。原点在底面中心,Z 向上,书头朝 +Y,书脊在 -X。竖放一排书脊朝 -Y。
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import books_tex as T
import restroom_set as S

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT/'models/books'
ASSETS, GLB = HOME/'assets', HOME/'glb'
OUT = ROOT/'previews/Books'
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
DRAFT, SAVE, SHOOT = 'draft' in ARGS, 'save' in ARGS, 'shots' in ARGS
S.DRAFT = DRAFT
S.OUT = OUT
PICK = {k for k in ARGS if k[:1].isupper()}
CATALOG = '3b9d1f64-7a25-4c08-9e41-c6d2850fa7b3'
COVER, PAPER, BAG, STEEL = range(4)
MATS = ['封面(可换图)', '纸张', '透明塑料', '银色钢丝']
MM = .001

CLIP = '小红书“璀璨雨花”《高三一模,加油!》2025-03-19 发布(references/书本 {}),本校高三教室'
COMMON = '推定:尺寸按常见大 16 开、A4 估计,没有实测;封面、科目和题目版式是自己设计的,不是真实书籍。'
OPENISSUE = '真实书目、封面、开本和厚度;各年级桌上的书有没有差别。'


# ── 网格 ─────────────────────────────────────────────

def uv_tile(name, u, v):
    """一格里的位置。u 从封底外缘到封面外缘,v 从下到上;四周收 1.5 像素。"""
    x, y = T.TILES[name]
    return (x+1.5+u*(T.TW-3))/T.SIZE, 1-(y+1.5+(1-v)*(T.TH-3))/T.SIZE


def uv_page(name, side):
    return lambda u, v, w: uv_tile(name, (side+u)/2, v)


def uv_edge(kind, length, thick, seed, along):
    """书页边。along 取 'u' 或 'v',是沿边长的方向。"""
    r = random.Random(seed)
    span = min(thick/.052, .96)
    o, p = r.uniform(.01, .99-span), r.uniform(0, max(0, 1-length/.300))
    k = T.EDGES.index(kind)
    def f(u, v, w):
        s = p+(u if along == 'u' else v)*min(length/.300, 1)
        return (k*T.TW+2+s*(T.TW-4))/T.SIZE, 1-(T.EDGE_Y+(1-o-w*span)*T.EDGE_H)/T.SIZE
    return f


def uv_dot(name):
    i = list(T.SWATCHES).index(name)
    p = (i+.5)*T.SWATCH/T.SIZE, 1-(T.SWATCH_Y+T.SWATCH/2)/T.SIZE
    return lambda u, v, w: p


class Build:
    def __init__(self, low=False):
        self.low, self.v, self.f, self.seed = low, [], [], 0

    def n(self, a, b):
        return b if self.low else a

    def next(self):
        self.seed += 1
        return self.seed

    def lattice(self, us, vs, ws, pos, look):
        """参数网格的封闭外壳。pos(i, j, k) 给位置,look 给六个面的(材质, UV)。u×v=w 朝外。"""
        U, V, W = len(us)-1, len(vs)-1, len(ws)-1
        at = {}
        def vert(i, j, k):
            if (i, j, k) not in at:
                at[i, j, k] = len(self.v)
                self.v.append(Vector(pos(i, j, k)))
            return at[i, j, k]
        def quad(side, *q):
            m, uv = look.get(side, look['其余'])
            self.f.append((tuple(vert(*c) for c in q), m, [uv(us[a], vs[b], ws[c]) for a, b, c in q]))
        for i in range(U):
            for j in range(V):
                quad('上', (i, j, W), (i+1, j, W), (i+1, j+1, W), (i, j+1, W))
                quad('下', (i, j, 0), (i, j+1, 0), (i+1, j+1, 0), (i+1, j, 0))
        for i in range(U):
            for k in range(W):
                quad('脚', (i, 0, k), (i+1, 0, k), (i+1, 0, k+1), (i, 0, k+1))
                quad('头', (i, V, k), (i, V, k+1), (i+1, V, k+1), (i+1, V, k))
        for j in range(V):
            for k in range(W):
                quad('左', (0, j, k), (0, j, k+1), (0, j+1, k+1), (0, j+1, k))
                quad('右', (U, j, k), (U, j+1, k), (U, j+1, k+1), (U, j, k+1))

    def tube(self, pts, r, mat, sides=6):
        """封闭端头的细丝。"""
        if self.low:
            return
        pts = [Vector(p) for p in pts]
        rings, up = [], None
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized()
            a = d.orthogonal().normalized() if up is None else (up-d*up.dot(d)).normalized()
            up, b = a, d.cross(a)
            rings.append([len(self.v)+k for k in range(sides)])
            self.v += [p+(a*math.cos(2*math.pi*k/sides)+b*math.sin(2*math.pi*k/sides))*r for k in range(sides)]
        uv = uv_dot('灰')(0, 0, 0)
        for p, q in zip(rings, rings[1:]):
            self.f += [((p[k], p[(k+1) % sides], q[(k+1) % sides], q[k]), mat, [uv]*4) for k in range(sides)]
        self.f += [(tuple(rings[0][::-1]), mat, [uv]*sides), (tuple(rings[-1]), mat, [uv]*sides)]

    def warp(self, n, fn):
        for i in range(n, len(self.v)):
            self.v[i] = Vector(fn(self.v[i]))

    def place(self, n, M):
        self.warp(n, lambda p: M @ p)

    def mesh(self, name, mats):
        me = bpy.data.meshes.new('ME_'+name)
        me.from_pydata(self.v, [], [f[0] for f in self.f])
        used = sorted({f[1] for f in self.f})
        for m in used:
            me.materials.append(mats[m])
        uv = me.uv_layers.new(name='UVMap').data
        for p, (_, m, q) in zip(me.polygons, self.f):
            p.material_index = used.index(m)
            p.use_smooth = True
            for l, c in zip(p.loop_indices, q):
                uv[l].uv = c
        me.set_sharp_from_angle(angle=math.radians(35))
        me.validate()
        return me


def steps(n):
    return [i/n for i in range(n+1)]


def block(b, x0, x1, h, z0, z1, edge, top, bottom, nx, ny, nz=1, slant=0, hollow=0, spine=None):
    """纸块。slant 是书口斜出多少,hollow 是书口内凹多少。"""
    us, vs, ws = steps(nx), steps(ny), steps(nz)
    s, t = b.next(), z1-z0
    def pos(i, j, k):
        right = x1+slant*(ws[k]-.5)-hollow*math.sin(math.pi*ws[k])
        return x0+(right-x0)*us[i], h*(vs[j]-.5), z0+t*ws[k]
    side = PAPER, uv_edge(edge, x1-x0, t, s, 'u')
    long = PAPER, uv_edge(edge, h, t, s+500, 'v')
    b.lattice(us, vs, ws, pos, {'上': top, '下': bottom, '头': side, '脚': side, '右': long, '左': spine or long, '其余': side})


def cover_uv(tile, u):
    """展开长度的分段:u 为 0–1 封底,1–2 书脊,2–3 封面。"""
    w, _, t = T.DIM[T.kind(tile)]
    L = 2*w+t
    return (u*w if u < 1 else w+(u-1)*t if u < 2 else w+t+(u-2)*w)/L


def plain(tile, edge, w, h, t, b, nx, ny, page=False):
    """远景:一个带封面图的方块。"""
    s = b.next()
    if page:
        top, bot, left = uv_page(tile, 1), uv_page(tile, 0), uv_edge(edge, h, t, s, 'v')
        front = PAPER
    else:
        top = lambda u, v, w: uv_tile(tile, cover_uv(tile, 2+u), v)
        bot = lambda u, v, w: uv_tile(tile, cover_uv(tile, 1-u), v)
        left = lambda u, v, w: uv_tile(tile, cover_uv(tile, 1+w), v)
        front = COVER
    side = PAPER, uv_edge(edge, w, t, s, 'u')
    us, vs = nx if isinstance(nx, list) else steps(nx), ny if isinstance(ny, list) else steps(ny)
    b.lattice(us, vs, [0, 1], lambda i, j, k: (w*(us[i]-.5), h*(vs[j]-.5), t*k),
              {'上': (front, top), '下': (front, bot), '左': (front, left), '右': (PAPER, uv_edge(edge, h, t, s+500, 'v')), '其余': side})
    return t


BEND = [0, .55, 1]                         # 远景只在翘角附近多分一段


def soft(b, tile, w, h, t, edge='白', slant=0, stapled=False):
    """软皮书。封面是一整片,包住三面;书芯比封面收 0.4 mm。"""
    if b.low:
        return plain(tile, edge, w, h, t, b, BEND, BEND)
    c, n = .0004, 6
    r = t/2-1e-5 if stapled else min(.0008, t/4)
    x0, x1 = -w/2, w/2
    path = []                              # 外皮点、朝外方向、展开位置
    for i in range(n+1):
        path.append((x1+(x0+r-x1)*i/n, 0, 0, -1, i/n))
    m = 4 if stapled else 2
    for i in range(1, m+1):
        a = math.pi/2*i/m
        path.append((x0+r-r*math.sin(a), r-r*math.cos(a), -math.sin(a), -math.cos(a), 1+.5*i/m*(.98 if stapled else .1)))
    for i in range(0, m+1):
        a = math.pi/2*i/m
        path.append((x0+r-r*math.cos(a), t-r+r*math.sin(a), -math.cos(a), math.sin(a), 2-.5*(1-i/m)*(.98 if stapled else .1)))
    for i in range(1, n+1):
        path.append((x0+r+(x1-x0-r)*i/n, t, 0, 1, 2+i/n))
    q = path[-1]
    us, vs = [p[4] for p in path], steps(n)
    def pos(i, j, k):
        x, z, nx, nz, _ = path[i]
        return x-nx*c*(1-k), h*(vs[j]-.5), z-nz*c*(1-k)
    skin = lambda u, v, w: uv_tile(tile, cover_uv(tile, u), v)
    b.lattice(us, vs, [0, 1], pos, {'其余': (COVER, skin), '下': (PAPER, uv_dot('白卡'))})
    white = PAPER, uv_dot('白卡')
    block(b, x0+(r*.55 if stapled else c*.8), x1-.0004+slant*0, h-.0008, c*.9, t-c*.9, edge, white, white, n, n, 1, -abs(slant))
    return t


def hard(b, tile, w, h, t, edge='旧'):
    """硬壳书。封皮外伸 3 mm,书脊微圆,书口内凹。"""
    if b.low:
        return plain(tile, edge, w, h, t, b, 1, 1)
    c, over = .0024, .003
    x0, x1, n = -w/2, w/2, 8
    path = [(x1, 0, 0, -1, 0), (x0+.010, 0, 0, -1, .94), (x0+.0055, .0006, 0, -1, .965), (x0+.003, 0, 0, -1, .98)]
    for i in range(n+1):                   # 书脊往外鼓 3 mm
        a = i/n
        d = Vector((-1, (a-.5)*.45)).normalized()
        path.append((x0+.003-.003*math.sin(math.pi*a), t*a, d.x, d.y, 1+a))
    path += [(x0+.003, t, 0, 1, 2.02), (x0+.0055, t-.0006, 0, 1, 2.035), (x0+.010, t, 0, 1, 2.06), (x1, t, 0, 1, 3)]
    path[4], path[4+n] = (x0+.0022, c*.5, -.94, -.34, 1.), (x0+.0022, t-c*.5, -.94, .34, 2.)
    us, vs = [p[4] for p in path], [0, 1]
    def pos(i, j, k):
        x, z, nx, nz, _ = path[i]
        return x-nx*c*(1-k), h*(vs[j]-.5), z-nz*c*(1-k)
    skin = lambda u, v, w: uv_tile(tile, cover_uv(tile, min(max(u, 0), 3)), v)
    b.lattice(us, vs, [0, 1], pos, {'其余': (COVER, skin)})
    white = PAPER, uv_dot('白卡')
    block(b, x0+c+.0006, x1-over, h-2*over, c*.96, t-c*.96, edge, white, white, 2, 2, 6, 0, .005)
    return t


def sheaf(b, tile, w, h, t, edge='白', side=1, n=6):
    """一沓平整的纸,最上面印题目。"""
    if b.low:
        return plain(tile, edge, w, h, t, b, BEND, BEND, True)
    block(b, -w/2, w/2, h, 0, t, edge, (PAPER, uv_page(tile, side)), (PAPER, uv_page(tile, 1-side)), n, n)
    return t


def sheet(b, tile, w=.420, h=.297, t=.0010):
    """摊平的 A3 卷子,左右两页。"""
    s, q = b.next(), b.n([0, .06, .13, .2, .35, .5, .65, .8, .87, .94, 1], [0, .16, .5, .84, 1])
    p = lambda u, v, w: uv_tile(tile, u, v)
    b.lattice(q, q, [0, 1], lambda i, j, k: (w*(q[i]-.5), h*(q[j]-.5), t*k), {'上': (PAPER, p), '下': (PAPER, p), '其余': (PAPER, uv_edge('白', h, t, s, 'u'))})
    return t


def papers(b, w, h, t, seed, count=5, spread=.003, turn=1.2, edge='白', clip=False):
    """一叠没有对齐的试卷,由几沓叠成。clip 给最上面一沓夹长尾夹。"""
    r = random.Random(seed)
    face = '试卷乙' if seed % 2 else '试卷甲'
    if b.low:
        return plain(face, edge, w, h, t, b, BEND, BEND, True)
    cut = sorted(r.uniform(.08, .92) for _ in range(count-1))
    cut = [0]+[.5*c+.5*(i+1)/count for i, c in enumerate(cut)]+[1]
    for i, (p, q) in enumerate(zip(cut, cut[1:])):
        n = len(b.v)
        top = i == count-1
        tile = r.choice(('试卷甲', '试卷乙'))
        sheaf(b, face if top else tile, w-r.uniform(0, .002), h-r.uniform(0, .002), t*(q-p), r.choice((edge, edge, '灰')))
        k = .3 if top and clip else 1
        if top and clip:
            binder(b, w/2, h/2-.030, 0, t*(q-p))
        b.place(n, Matrix.Translation((r.uniform(-1, 1)*spread*k, r.uniform(-1, 1)*spread*k, t*p)) @ Matrix.Rotation(math.radians(r.uniform(-1, 1)*turn*k), 4, 'Z'))
    return t


def binder(b, x, y, z0, z1):
    """长尾夹,19 mm,夹在 +X 边。下钳口很薄,贴在这一沓的底面。"""
    if b.low:
        return
    c, W, mid = .0005, .019, (z0+z1)/2
    path = [(x-.009, z1+c, 0, 1), (x-.002, z1+c+.0008, -.2, 1), (x+.0065, mid+.0052, .3, 1), (x+.0072, mid+.0046, 1, .3),
            (x+.0072, mid-.0046, 1, -.3), (x+.0065, mid-.0052, .3, -1), (x-.0005, z0-c*.5, -.2, -1), (x-.009, z0-c*.2, 0, -1)]
    us, vs = steps(len(path)-1), [0, 1]
    def pos(i, j, k):
        px, pz, nx, nz = path[i]
        d = Vector((nx, nz)).normalized()
        return px-d.x*c*(1-k), y+W*(vs[j]-.5), pz-d.y*c*(1-k)
    b.lattice(us, vs, [0, 1], pos, {'其余': (COVER, uv_dot('夹蓝'))})
    loop = [(-.0062, 0), (-.0052, .009), (-.0036, .019), (-.0046, .024), (0, .0275), (.0046, .024), (.0036, .019), (.0052, .009), (.0062, 0)]
    for s in (1, -1):                      # 上面的把手翻开朝外,下面的贴着夹身垂着朝外
        a = math.radians(24 if s > 0 else -7)
        b.tube([(x-.0075+d*math.cos(a)+(.0085 if s < 0 else 0), y+u, (z1+c+.0007 if s > 0 else mid-.0052)+d*math.sin(a)) for u, d in loop], .0005, STEEL)


def opened(b, tile='内页', w=.205, h=.285, left=.011, right=.008, cover='练习册青'):
    """摊开的书。两边书页从中缝拱起,再缓缓落到书口。"""
    c = 0 if b.low else .0005
    n = b.n(12, 4)
    us = [0, .1, .35, 1] if b.low else [(i/n)**1.5 for i in range(n+1)]
    if not b.low:
        W = w+.001
        q = [-1, -.5, 0, .5, 1]
        skin = lambda u, v, k: uv_tile(cover, 1-u, v)
        b.lattice([(x+1)/2 for x in q], [0, 1], [0, 1], lambda i, j, k: (W*q[i], h*(j-.5)*1.003, c*k), {'其余': (COVER, skin), '上': (PAPER, uv_dot('白卡'))})
    vs = steps(b.n(3, 1))
    ws = steps(b.n(2, 1))
    for s, t in ((-1, left), (1, right)):
        def top(u):
            return t*(.30+.70*math.sin(min(u/.24, 1)*math.pi/2))*(1-.22*max(0, u-.24)/.76)
        seq = us if s > 0 else [-u for u in us[::-1]]
        def pos(i, j, k):
            u = abs(seq[i])
            x = u*(w-.004*ws[k]-.0005)     # 越靠上的页越往里
            return s*x+s*.0002*(u == 0), h*(vs[j]-.5), c*.9+(top(u)-c*.9)*ws[k]
        U = [u if s > 0 else 1+u for u in seq]
        sd = b.next()
        long, head = (PAPER, uv_edge('米', h, t, sd, 'v')), (PAPER, uv_edge('米', w, t, sd+500, 'u'))
        b.lattice(U, vs, ws, pos, {'上': (PAPER, uv_page(tile, int(s > 0))), '下': (PAPER, uv_dot('白卡')), '左': long, '右': long, '其余': head})
    return max(left, right)


def bag(b, w=.330, h=.240):
    """透明文件袋:里面两沓卷子和一本薄练习,袋身贴着它们鼓起来。"""
    c = .0004
    inside = [('试卷乙', 1, .0028, -.006, .004, 1.5), ('试卷甲', 1, .0016, .010, -.003, -2.0)]
    z = c
    for tile, side, t, dx, dy, a in inside:
        n = len(b.v)
        (plain(tile, '白', .210, .297, t, b, 1, 1, True) if b.low else sheaf(b, tile, .210, .297, t, '白', side, 1))
        b.place(n, Matrix.Translation((dx, dy, z)) @ Matrix.Rotation(math.radians(90+a), 4, 'Z') @ Matrix.Scale(.985, 4, (1, 0, 0)))
        z += t
    H = z+.0004
    ax, ay = .162, .1175
    def edge(n):
        return [-1, -.955, 0, .955, 1] if n == 1 else [-1, -.985, -.955, -.5, 0, .5, .955, .985, 1]
    us = vs = edge(b.n(2, 1))
    rise = lambda q: 0 if abs(q) >= 1 else 1 if abs(q) <= .955 else .55
    def pos(i, j, k):
        m = min(rise(us[i]), rise(vs[j]))
        return us[i]*w/2, vs[j]*(h+.006)/2, (0 if not k else .0006+(H-.0006)*m)
    film = BAG, uv_dot('白卡')
    b.lattice(us, vs, [0, 1], pos, {'其余': film})
    y = (h+.006)/2
    b.lattice([0, 1], [0, 1], [0, 1], lambda i, j, k: (w*(i-.5), y-.0004+.0035*j, .0018*k), {'其余': (COVER, uv_dot('袋扣'))})
    return H


# ── 书堆 ─────────────────────────────────────────────

def pile(b, items, lift, seed, jitter=(.004, 1.5)):
    """从下往上摞。每件:(构造, 参数…, 选项)。lift(x, y, s) 是整堆的翘曲,s 为 0(底)到 1(顶),
    整堆用同一个连续的场,所以书和书之间既不分开也不互相穿过。"""
    r = random.Random(seed)
    z, start = 0, len(b.v)
    for fn, args, o in items:
        n = len(b.v)
        t = fn(b, *args, **{k: v for k, v in o.items() if k not in ('at', 'turn', 'droop')})
        x, y = o.get('at', (r.uniform(-1, 1)*jitter[0], r.uniform(-1, 1)*jitter[0]))
        a = o.get('turn', 0)+r.uniform(-1, 1)*jitter[1]
        b.place(n, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
        if 'droop' in o:                   # 伸出书堆外面的纸往下垂
            hx, hy = o['droop']
            b.warp(n, lambda p: (p.x, p.y, p.z-4*max(0, abs(p.x)-hx)**2-4*max(0, abs(p.y)-hy)**2))
        z += t
    H = z
    b.warp(start, lambda p: (p.x, p.y, p.z+lift(p.x, p.y, max(0, min(1, p.z/H)))))
    return H


def corner(cx, cy, amount, reach=.55, power=1.6, w=.105, h=.1485):
    """一个角往上翘。amount 是最顶上、角尖处的高度。"""
    def f(x, y, s):
        d = max(0, (cx*x/w+cy*y/h)/2-reach)/(1-reach)
        return amount*min(d, 1.15)**1.8*s**power
    return f


def total(*fs):
    return lambda x, y, s: sum(f(x, y, s) for f in fs)


def neat(b):
    items = [(soft, ('教辅黄', .210, .285, .024, '米'), dict(slant=.0012, turn=180)), (soft, ('数学', .210, .297, .011), dict(turn=180)),
             (soft, ('练习册青', .210, .285, .008), dict()), (papers, (.210, .297, .009, 4), dict(count=3)),
             (soft, ('化学', .210, .297, .010, '米'), dict(turn=180)), (soft, ('教辅红', .210, .285, .026, '米'), dict(slant=.0015, turn=180)),
             (soft, ('练习本蓝', .185, .260, .005), dict(stapled=True)), (soft, ('生物', .210, .297, .011), dict()),
             (soft, ('练习册绿', .210, .285, .007), dict(turn=180)), (papers, (.210, .297, .017, 8), dict(count=4))]
    return pile(b, items, total(corner(1, 1, .007), corner(-1, 1, .005), corner(1, -1, .004)), 11, (.0045, 1.6))


def topped(b):
    items = [(soft, ('教辅紫', .210, .285, .022, '米'), dict(slant=.001)), (soft, ('语文', .210, .297, .012), dict(turn=180)),
             (papers, (.210, .297, .014, 14), dict(count=4, edge='灰')), (soft, ('练习册蓝', .210, .285, .009), dict(turn=180)),
             (soft, ('历史', .210, .297, .009, '米'), dict()), (papers, (.210, .297, .020, 21), dict(count=5, edge='米')),
             (soft, ('物理', .210, .297, .011), dict(turn=180)), (papers, (.210, .297, .022, 27), dict(count=5, clip=True, at=(.002, .001))),
             ]
    return pile(b, items, total(corner(1, 1, .020, .40), corner(-1, 1, .009), corner(1, -1, .010, .5)), 12, (.004, 1.8))


def spread(b):
    """顶上铺着散卷,最大的一张是 A3,伸出去往下垂。"""
    items = [(soft, ('政治', .210, .297, .010), dict(turn=180)), (soft, ('教辅黄', .210, .285, .025, '米'), dict(slant=.0012, turn=180)),
             (papers, (.210, .297, .013, 33), dict(count=4, edge='米')), (soft, ('英语', .210, .297, .012), dict()),
             (soft, ('练习本牛皮', .185, .260, .006, '米'), dict(stapled=True, turn=180)), (papers, (.210, .297, .018, 35), dict(count=5)),
             (soft, ('练习册青', .210, .285, .009), dict(turn=180)), (papers, (.210, .297, .010, 39), dict(count=4, spread=.008, turn=4)),
             (sheet, ('试卷乙',), dict(at=(.010, -.012), turn=95, droop=(.108, .150))),
             (sheaf, ('试卷甲', .210, .297, .0008), dict(at=(-.010, .010), turn=-5, droop=(.108, .150)))]
    return pile(b, items, total(corner(1, -1, .006), corner(-1, 1, .006)), 13, (.005, 2.2))


def messy(b):
    items = [(soft, ('练习本蓝', .185, .260, .006), dict(stapled=True, at=(.004, 0), turn=3)), (soft, ('教辅黄', .210, .285, .023, '米'), dict(at=(.006, -.004), turn=184)),
             (papers, (.210, .297, .010, 41), dict(count=4, spread=.012, turn=6, at=(-.008, .004), turn_=0)),
             (soft, ('练习册绿', .210, .285, .009, '米'), dict(at=(.012, .006), turn=-7)), (soft, ('教辅红', .210, .285, .021), dict(at=(-.004, -.006), turn=174, slant=.0015)),
             (soft, ('化学', .210, .297, .010), dict(at=(-.010, .008), turn=6)), (soft, ('练习册蓝', .210, .285, .008), dict(at=(-.014, 0), turn=-9)),
             (papers, (.210, .297, .014, 47), dict(count=5, spread=.014, turn=8, at=(.004, .004))),
             (soft, ('练习本牛皮', .185, .260, .005), dict(stapled=True, at=(.016, -.008), turn=12)), (papers, (.210, .297, .009, 52), dict(count=4, spread=.012, turn=9, at=(-.004, .002)))]
    items = [(f, a, {k: v for k, v in o.items() if k != 'turn_'} | ({'turn': 0} if f is papers else {})) for f, a, o in items]
    return pile(b, items, total(corner(1, 1, .022, .35, 1.3), corner(-1, -1, .010, .45), corner(1, -1, .013, .45)), 15, (0, 1.))


def drawer(b):
    """桌斗里两摞:左边高,右边是窄一些的本子和卷子。总高不超过 0.11 m。"""
    left = [(soft, ('教辅紫', .210, .285, .024, '米'), dict(turn=180)), (soft, ('语文', .210, .297, .011, '米'), dict()), (papers, (.210, .297, .012, 61), dict(count=4)),
            (soft, ('教辅红', .210, .285, .022, '米'), dict(turn=180)), (soft, ('政治', .210, .297, .009), dict()), (papers, (.210, .297, .010, 64), dict(count=3)),
            (soft, ('历史', .210, .297, .010, '米'), dict(turn=180))]
    right = [(soft, ('练习本牛皮', .185, .260, .006, '米'), dict(stapled=True)), (soft, ('练习本蓝', .185, .260, .006), dict(stapled=True, turn=180)),
             (papers, (.182, .257, .016, 66), dict(count=4, spread=.002)), (soft, ('练习本牛皮', .185, .260, .005), dict(stapled=True, turn=180)),
             (papers, (.182, .257, .009, 68), dict(count=3, spread=.002))]
    hs = []
    for x, items, sd in ((-.097, left, 16), (.110, right, 17)):
        n = len(b.v)
        hs.append(pile(b, items, corner(1, -1, .004), sd, (.0022, .7)))
        b.place(n, Matrix.Translation((x, 0, 0)))
    return max(hs)


def upright(b):
    """竖放一排,书脊朝 -Y。左边七本直立,右边三本斜靠上去。"""
    row = [(hard, ('词典', .150, .210, .050)), (soft, ('教辅红', .210, .285, .025, '米')), (soft, ('数学', .210, .297, .011)), (soft, ('物理', .210, .297, .010)),
           (soft, ('教辅紫', .210, .285, .023, '米')), (soft, ('化学', .210, .297, .010, '米')), (soft, ('练习册蓝', .210, .285, .008)),
           (soft, ('英语', .210, .297, .011)), (soft, ('练习册绿', .210, .285, .008)), (soft, ('练习本牛皮', .185, .260, .006))]
    r = random.Random(18)
    x, start, a = 0, len(b.v), math.radians(7)
    # 书本坐标到竖放:书头 +Y 朝上,书脊 -X 朝 -Y,厚度 +Z 沿 -X 到 +X。封面在右侧。
    up = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for i, (fn, args) in enumerate(row):
        w, h, t = args[1:4]
        n = len(b.v)
        fn(b, *args, **(dict(stapled=True) if '练习本' in args[0] else {}))
        lean = i >= 7
        if i == 7:                         # 左面上部靠住第七本的上棱
            x += .285*math.tan(a)
        M = Matrix.Translation((x, w/2-.105+r.uniform(0, .004), 0)) @ (Matrix.Rotation(-a, 4, 'Y') if lean else Matrix()) @ Matrix.Translation((0, 0, h/2)) @ up
        b.place(n, M)
        x += t/math.cos(a) if lean else t
    b.warp(start, lambda p: (p.x-x/2, p.y, p.z))
    return .297


def loose(b):
    """散卷压着文件袋。"""
    n = len(b.v)
    H = bag(b)
    b.place(n, Matrix.Rotation(math.radians(-6), 4, 'Z'))
    r = random.Random(19)
    z = H
    for i, (tile, x, y, a, t) in enumerate((('试卷乙', -.030, .006, 98, .0012), ('试卷甲', .022, -.004, 74, .0010), ('试卷乙', -.008, .008, 12, .0016), ('试卷甲', .014, -.010, -9, .0008))):
        n = len(b.v)
        sheaf(b, tile, .210, .297, t)
        b.place(n, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
        z += t
    return z


def curled(b, tile):
    """软皮练习册单本,书口一侧连着书页微微卷起。"""
    n = len(b.v)
    t = soft(b, tile, .210, .285, .008, '白', 0, True)
    b.warp(n, lambda p: (p.x, p.y, p.z+corner(1, 1, .016, .25, 1.4, .105, .1425)(p.x, p.y, max(0, min(1, p.z/t)))+corner(1, -1, .008, .3, 1.4, .105, .1425)(p.x, p.y, max(0, min(1, p.z/t)))))


books = ('语文', '数学', '英语', '物理', '化学', '生物', '历史', '政治')
ITEMS = [  # 名称、英文、[(款, 构造)]、照片、直接可见、说明
    ('课本', 'Textbook', [(k, lambda b, k=k, t=.010+.001*(i % 3): soft(b, k, .210, .297, t)) for i, k in enumerate(books)], 'sb06、sb11', '软皮平装,书页边白色或米黄色。', '八科封面。'),
    ('厚教辅', 'StudyGuide', [(k[-1], lambda b, k=k: soft(b, k, .210, .285, .025, '米', .0015)) for k in ('教辅红', '教辅黄', '教辅紫')], 'sb05、sb06', '厚软皮书,彩色封面,书页边米黄色。', '红、黄、紫三款。'),
    ('练习册', 'Workbook', [(k[-1], lambda b, k=k: curled(b, k)) for k in ('练习册蓝', '练习册青', '练习册绿')], 'sb03', '蓝色软皮英语练习册,边角微卷。', '蓝、青、绿三款,青和绿是推定。'),
    ('词典', 'Dictionary', [('', lambda b: hard(b, '词典', .150, .210, .050))], 'sb04', '红色厚工具书,书脊有白色块。', '硬壳。硬壳和书口内凹是推定。'),
    ('练习本', 'Notebook', [(k[3:], lambda b, k=k: soft(b, k, .185, .260, .005, '白', 0, True)) for k in ('练习本蓝', '练习本牛皮')], 'sb08、sb07', '桌斗里有薄本子,看不清封面。', '骑马钉。'),
    ('试卷', 'ExamPapers', [('', lambda b: pile(b, [(papers, (.210, .297, .015, 71), dict(count=5, clip=True, at=(0, 0)))], corner(1, 1, .008, .4), 71, (0, 0)))], 'sb01', '一叠没有对齐的卷子,上面一沓夹蓝色长尾夹。', '厚 15 mm。'),
    ('文件袋', 'FileBag', [('', bag)], 'sb10', '透明袋,里面有卷子,印着黄色。', '拉链做成黄色是推定。'),
    ('摊开的书', 'OpenBook', [('', opened)], 'sb01 同一视频里学生桌上和手里摊开的书', '书页从中缝拱起。', ''),
    ('书堆_整齐', 'StackNeat', [('', neat)], 'sb06、sb11', '桌角平摞,课本、教辅和卷子混放,略有错开。', '放桌角。'),
    ('书堆_长尾夹', 'StackClip', [('', topped)], 'sb01', '顶上是夹着长尾夹的卷子,边角翘起。', '放桌角。'),
    ('书堆_铺卷', 'StackSpread', [('', spread)], 'sb02', '顶上铺散卷子,伸出书堆外面。', '放桌角。'),
    ('书堆_凌乱', 'StackMessy', [('', messy)], 'sb05', '错开、翘角、卷边,夹着彩色封面。', '放桌角。'),
    ('书堆_桌斗', 'StackDrawer', [('', drawer)], 'sb08', '桌斗里平摞两摞,书、本子和卷子混放。', '原点放在书斗底板上。'),
    ('书堆_竖放', 'RowUpright', [('', upright)], 'sb07', '桌侧竖着放一排书,有的斜靠着。', '照片里放在筐里,筐没有做。'),
    ('散卷和文件袋', 'LoosePapers', [('', loose)], 'sb10', '散卷压着透明文件袋。', ''),
]


# ── 资产 ─────────────────────────────────────────────

def materials():
    img = bpy.data.images.load(str(T.OUT))
    img.pack()
    out = []
    for name, rough, metal, alpha in zip(MATS, (.42, .88, .16, .30), (0, 0, 0, 1.), (1, 1, .22, 1)):
        m = bpy.data.materials.new('书本 | '+name)
        m.use_nodes = True
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        if name in MATS[:2]:
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = img
            t.location = -360, 200
            nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        else:
            bs.inputs['Base Color'].default_value = (.92, .94, .95, 1) if alpha < 1 else (.62, .63, .64, 1)
        bs.inputs['Alpha'].default_value = alpha
        if alpha < 1:
            m.surface_render_method = 'BLENDED'
        out.append(m)
    return out


def make(item):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mats, made = materials(), {}
    name, en, kinds, photo, seen, text = item
    for kind, fn in kinds:
        for lod in (0, 1):
            tag = name+('_'+kind if kind else '')
            b = Build(bool(lod))
            fn(b)
            # 原点:底面中心。先按整体外形居中,底落在 0。
            lo = min(p.z for p in b.v)
            o = bpy.data.objects.new(f'SM_{tag}_LOD{lod}', b.mesh(f'{tag}_LOD{lod}', mats))
            o.data.transform(Matrix.Translation((0, 0, -lo)))
            c = S.collection(f'书本_{tag}_LOD{lod}')
            c.objects.link(o)
            o['依据'] = CLIP.format(photo)
            o['可信度'] = f'直接可见:{seen}{COMMON}'
            o['未核实'] = OPENISSUE
            o['说明'] = ('近景版。' if not lod else '远景版。')+text
            made[kind, lod] = c, [o]
    S.purge()
    bpy.context.view_layer.update()
    for (k, lod), (_, parts) in made.items():
        print(f'{en}{"_"+k if k else ""} LOD{lod}: {S.tris(parts)} 三角面,', ' × '.join(f'{v*1000:.1f}' for v in parts[0].dimensions), 'mm')
    return made


def stage(sc, floor=(142, 146, 150), z=0):
    m = bpy.data.materials.new('棚底')
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*S.srgb(*floor), 1)
    bs.inputs['Roughness'].default_value = .7
    me = bpy.data.meshes.new('棚')
    me.from_pydata([(-20, -20, z), (20, -20, z), (20, 20, z), (-20, 20, z)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new('棚', me))


def scene():
    sc = bpy.data.scenes.new('棚')
    S.cycles(sc, 128).inputs[1].default_value = .7
    cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
    cam.data.clip_start = .01
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def clean(sc, keep):
    bpy.data.scenes.remove(sc)
    for o in [o for o in bpy.data.objects if o not in keep]:
        bpy.data.objects.remove(o)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)
    S.purge()


def portrait(item, made, lod=0):
    """一件一张。多款的横排在一起。"""
    name, en, kinds, *_ = item
    sc, cam = scene()
    keep = {o for _, p in made.values() for o in p}
    many = len(kinds)
    cols = min(many, 4)
    P = []
    for i, (k, _) in enumerate(kinds):
        o = made[k, lod][1][0]
        d = bpy.data.objects.new('摆放', o.data)
        d.location = ((i % cols)-(cols-1)/2)*.25, -(i//cols)*.33, 0
        sc.collection.objects.link(d)
        P += [Vector(d.location)+v.co for v in o.data.vertices]
    lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max))
    c, r = (lo+hi)/2, (hi-lo).length/2
    stage(sc)
    S.lamp(sc.collection, c+Vector((-1.4, -.6, 1.8))*r*2, c, 1.3*r*2, 26*(r*2)**2, True)
    S.lamp(sc.collection, c+Vector((1.6, -1.4, .9))*r*2, c, 1.0*r*2, 9*(r*2)**2, True)
    view = Vector((.62, -1, .75 if '堆' in name else 1.15)).normalized() if many == 1 else Vector((.12, -.8, 1.1)).normalized()
    S.shoot(sc, cam, f'items/{en}{"_LOD1" if lod else ""}.jpg', c+view*(r/math.sin(math.atan(18*9/11/60))*(1 if '竖' in name else .88)), c, 60, (1100, 900), .45)
    clean(sc, keep)


def save(item, made):
    en, png = item[1], OUT/f'items/{item[1]}.jpg'
    first = item[2][0][0]
    for (k, lod), (c, parts) in made.items():
        c.asset_mark()
        c.asset_data.description = parts[0]['说明']
        c.asset_data.catalog_id = CATALOG
        for t in ('书本', '教室', '中华中学'):
            c.asset_data.tags.new(t)
        if png.exists():
            with bpy.context.temp_override(id=c):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=str(png))
        hide = lod == 1 or k != first      # 打开文件时只显示一款近景
        S.layer(c.name).hide_viewport = hide
        c.hide_render = hide
    S.purge()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{en}.blend'), compress=True)


def bring(en, only=None):
    """从成品文件里取近景网格。"""
    with bpy.data.libraries.load(str(ASSETS/f'{en}.blend')) as (a, b):
        b.objects = [n for n in a.objects if only is None or n in only]
    return {o.name: o for o in b.objects}


def export():
    """全部成品合成两个 GLB,近景远景各一个,共用一张贴图。"""
    for lod in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = {}
        for it in ITEMS:
            for n, o in bring(it[1]).items():
                if not n.endswith(f'LOD{lod}'):
                    bpy.data.objects.remove(o)
                    continue
                bpy.context.scene.collection.objects.link(o)
                for i, m in enumerate(o.data.materials):
                    base = m.name.split('.')[0]
                    o.data.materials[i] = mats.setdefault(base, m)
        S.purge()
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'Books_LOD{lod}.glb'), use_selection=True, export_extras=True, export_animations=False)


DESK_Z, BIN_Y = .730, -.020
# 桌斗底板从袋口 0.565 m 往里抬到 0.569 m,书堆跟着斜 0.73°。
BIN = Matrix.Translation((0, BIN_Y, .5672)) @ Matrix.Rotation(math.atan(.004/.313), 4, 'X')
# 示范课桌:每桌 [(资产, x, y, 转角)],前三张是前排。最后一项是桌斗里放不放书。
DESKS = [([('书堆_铺卷', .150, .040, 0), ('练习册_青', -.170, -.030, 6)], True), ([('书堆_凌乱', .170, .040, 0), ('试卷', -.140, -.020, -5)], True),
         ([('书堆_竖放', -.190, .085, 0), ('练习册_蓝', .130, -.030, -7)], False),
         ([('书堆_长尾夹', -.180, .040, 0), ('练习本_蓝', .140, -.030, 10)], True), ([('摊开的书', 0, -.020, 3)], False),
         ([('书堆_整齐', .180, .040, 0), ('课本_数学', -.150, -.030, -8)], True)]
# 照着照片的角度拍:资产、相机方向、焦距
MATCH = {'sb01': ('书堆_长尾夹', (.50, -1, .42)), 'sb02': ('书堆_铺卷', (-.55, -1, .42)), 'sb05': ('书堆_凌乱', (.12, -1, .34)), 'sb06': ('书堆_整齐', (.42, -1, .40)),
         'sb07': ('书堆_竖放', (1, -.75, .62)), 'sb08': ('书堆_桌斗', (.45, -1, .20))}


def fetch(lod=0):
    have = {}
    for it in ITEMS:
        have |= bring(it[1], None)
    return {n[3:-5]: o for n, o in have.items() if n.endswith(f'LOD{lod}')}


def desk_scene(name):
    """现有课桌椅上摆书,只出图,不改课桌文件。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam = scene()
    with bpy.data.libraries.load(str(ROOT/'models/blender/Classroom_Set.blend')) as (a, b):
        b.objects = [n for n in a.objects if n in ('SM_中华中学课桌_LOD0', 'SM_中华中学课椅_LOD0')]
    desk, chair = (next(o for o in b.objects if k in o.name) for k in ('课桌', '课椅'))
    have = fetch(int(name == 'DeskLOD1'))
    def put(o, x, y, z=0, a=0, M=None):
        d = bpy.data.objects.new('摆放', o.data)
        d.matrix_world = Matrix.Translation((x, y, z)) @ (M or Matrix.Rotation(math.radians(a), 4, 'Z'))
        sc.collection.objects.link(d)
    stage(sc, (188, 184, 174))
    for i, (things, full) in enumerate(DESKS):
        if name == 'Drawer' and i != 3:
            continue
        x, y = (i % 3-1)*.604, -(i//3)*.95
        put(desk, x, y)
        if name != 'Drawer':
            put(chair, x, y-.42)
        for o, u, v, a in things:
            put(have[o], x+u, y+v, DESK_Z, a)
        if full:
            put(have['书堆_桌斗'], x, y, M=BIN)
    S.lamp(sc.collection, (-2.2, -2.8, 3.2), (0, -.4, .7), 2.2, 95, True)
    S.lamp(sc.collection, (2.6, -2.0, 2.4), (0, -.4, .7), 1.6, 45, True)
    if name == 'Drawer':
        S.shoot(sc, cam, name+'.jpg', (-.35, -2.45, 1.02), (-.604, -.98, .70), 60, (1400, 1000), .3)
    else:
        S.shoot(sc, cam, name+'.jpg', (1.35, -3.05, 1.95), (.03, -.52, .72), 50, (1700, 1100), .3)


def match_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    have = fetch()
    for o in have.values():
        o.use_fake_user = True             # 没放进场景,免得清理时被删
    for k, (n, d) in MATCH.items():
        sc, cam = scene()
        o = bpy.data.objects.new('摆放', have[n].data)
        sc.collection.objects.link(o)
        P = [v.co for v in o.data.vertices]
        lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max))
        c, r = (lo+hi)/2, (hi-lo).length/2
        stage(sc, (196, 193, 186))
        S.lamp(sc.collection, (-.6, -.7, 1.4), c, 1.2, 14, True)
        S.lamp(sc.collection, (.9, -.5, 1.1), c, 1.0, 7, True)
        S.shoot(sc, cam, f'match/{k}.jpg', c+Vector(d).normalized()*r*4.2, c, 70, (900, 700), .3)
        clean(sc, set(have.values()))


def main():
    for p in (ASSETS, GLB, OUT/'items'):
        p.mkdir(parents=True, exist_ok=True)
    for it in ITEMS:
        if PICK and it[1] not in PICK:
            continue
        made = make(it)
        if not SAVE:
            portrait(it, made)
            if it[1].startswith('Stack'):
                portrait(it, made, 1)
        if not (DRAFT or SHOOT):
            save(it, made)
    if not (DRAFT or SHOOT or PICK):
        (HOME/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CATALOG}:书本:书本\n', encoding='utf-8')
        export()
    if not SAVE:
        ready = all((ASSETS/f'{it[1]}.blend').exists() for it in ITEMS)
        for k in ('Desk', 'Drawer', 'DeskLOD1', 'Match'):
            if ready and (not PICK or k in PICK):
                match_scene() if k == 'Match' else desk_scene(k)


if __name__ == '__main__':
    main()
