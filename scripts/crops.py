"""教学农场的农作物资产，一种一个 .blend，放在 models/crops/assets，另有 GLB。用户 2026-12-31 同意清单。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/crops.py [-- 名称 ...]

2026-12-31 按学校官方号“璀璨雨花”的农场视频（references/农场/ nc04 至 nc14）比对改过；青菜、小葱、茄子没有找到清楚的实景，仍是推定。
叶、茎、果、花、支架是分开的对象，藏起果或支架就是另一种样子。茎脚伸到地面以下 2 cm，可以直接插在土里。
"""
import json
import math
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

ONLY = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--' in sys.argv:                                          # 公用模块导入时会读参数
    sys.argv = sys.argv[:sys.argv.index('--')]
sys.argv += ['--', tempfile.gettempdir()]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vegetation_assets as V
from vegetation_assets import TAU, Soup, ball, grid, hexlin, make_image, material, plain, rng, smooth_normals, tube

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT/'models/crops'
UP = np.array([0, 0, 1.])
CAT = '7c1f0e5a-0000-4000-8000-000000000101'
SEEN = '现代快报 2025-03-20 报道的草莓架照片、学校官方号“璀璨雨花”2024-05-23 视频（references/农场/ nc02 至 nc05）'
AIR = '现代快报 2025-03-20 报道的楼顶航拍（references/农场/ nc01）'
GUESS = '本校没有找到近照，株形、大小和颜色按常见样子推定'
FILM = '学校官方号“璀璨雨花”视频截帧（references/农场/ '
SIZE = '品种没有核实；大小按旁边的人和种植槽目测'
ITEMS = {                                                     # 名称: (文件, 依据, 可信度, 未核实)
    '黄瓜架': ('Cucumber', '用户 2026-12-31 点名；'+FILM+'nc13、nc14）：人字竹架、叶和花', '中高', SIZE+'；1 m 一段，两排共四株'),
    '番茄架': ('Tomato', FILM+'nc13）：露天番茄每株一根深色细杆', '中高', SIZE+'；1 m 一段，三株'),
    '棉花': ('Cotton', '用户 2026-12-31 点名；'+FILM+'nc11、nc14）', '中高', SIZE),
    '青菜': ('BokChoy', '用户 2026-12-31 点名', '低', GUESS),
    '甘蓝': ('Cabbage', AIR+'；'+FILM+'nc13）：灰蓝色直立的叶子，看不到叶球', '中高', '是没结球的甘蓝还是西兰花没有核实'),
    '生菜': ('Lettuce', FILM+'nc16）：2026 年 3 月露天成片的绿色皱叶生菜', '高', SIZE),
    '紫叶生菜': ('LettucePurple', FILM+'nc15、nc16）：2026 年 3 月露天的紫叶生菜', '高', SIZE),
    '油菜花_橙': ('RapeseedOrange', FILM+'nc10、nc15）：2026 年 3 月的橙色油菜花', '高', SIZE+'；下部的叶子拍不清'),
    '油菜花_黄': ('RapeseedYellow', FILM+'nc10、nc15）：2026 年 3 月的黄色油菜花', '高', SIZE+'；下部的叶子拍不清'),
    '小葱': ('Scallion', '常见蔬菜', '低', GUESS),
    '辣椒': ('Pepper', FILM+'nc12）：温室里的青椒', '中高', SIZE),
    '茄子': ('Eggplant', '常见蔬菜', '低', GUESS),
    '玉米': ('Corn', FILM+'nc13）：只拍到叶子', '中', '雄穗、果穗和株高为推定'),
    '菜苗': ('Seedling', FILM+'nc14）：成行的小苗', '中', '苗的种类看不清'),
    '草莓架': ('StrawberryRack', SEEN, '高', '两侧对称、架宽和层高按照片目测；2 m 一段'),
    '土垄': ('SoilBed', FILM+'nc10、nc13）：垄很平，铺着黑色滴灌管', '中高', '垄宽 1.1 m、高约 7 cm 为目测'),
}


# ---------- 叶片贴图：叶形写成函数，再按位置盖章 ----------

def lin(h):
    """顶点色是线性的，贴图白底时要先把十六进制颜色转成线性。"""
    c = hexlin(h); return np.where(c < .04045, c/12.92, ((c+.055)/1.055)**2.4)


def noise(name, n=512, power=1.6):
    r = rng(name); f = np.fft.fftfreq(n)*n; z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n)))/(3+np.hypot(f[None], f[:, None]))**power).real
    return z/np.abs(z).max()


def tooth(t, n):
    f = (t*n) % 1; return np.where(f < .7, f/.7, (1-f)/.3)


def feather(width, teeth=0, depth=0., nv=7, slope=.6, stalk=None):
    """羽状脉的叶：width(y) 是半宽，y 从叶柄到叶尖 0..1。stalk = (占长度, 半宽) 时下面一截是叶柄。"""
    def f(x, y):
        w = np.maximum(width(np.clip(y, 0, 1)), 1e-4); k = np.abs(x)/w
        m = (y > 0) & (y < 1) & (k < 1-depth*tooth(y-.25*k, teeth or 1)*(teeth > 0))
        s = ((y-slope*np.abs(x))*nv) % 1; d = np.minimum(s, 1-s)/nv
        v = np.maximum(np.clip(1-np.abs(x)/.016, 0, 1), .75*np.clip(1-d/.007, 0, 1)*(k < .93))
        st = np.zeros_like(x) if stalk is None else np.clip(1-np.abs(x)/(stalk[1]*np.clip(1.6-1.5*y/stalk[0], .12, 1)), 0, 1)**.5*np.clip((stalk[0]*1.9-y)/(stalk[0]*.5), 0, 1)
        return m, v, st, k
    return f


def hand(lobes, base, amp, sharp, teeth=0, depth=0., hub=.26, notch=.6):
    """掌状脉的叶：lobes 是各裂片的角度，叶柄在 (0, hub)。"""
    def f(x, y):
        dx, dy = x, y-hub; a, r = np.arctan2(dx, dy), np.hypot(dx, dy)
        R = base+sum(q*amp*np.exp(-np.abs((a-t)/sharp)**1.35) for t, q in lobes)
        R = R*(1-notch*np.clip((np.abs(a)-2.45)/.69, 0, 1)**1.5)*(1-depth*tooth(a/TAU+.5, teeth or 1)*(teeth > 0))
        v = np.zeros_like(x)
        for t, q in lobes:
            u, w = r*np.cos(a-t), r*np.abs(np.sin(a-t)); v = np.maximum(v, np.clip(1-w/(.011*np.clip(1.25-u/.5, .3, 1)), 0, 1)*(u > 0))
            s = ((u-.75*w)*11) % 1; near = np.abs(np.angle(np.exp(1j*(a-t)))) < .42; v = np.maximum(v, .55*np.clip(1-np.minimum(s, 1-s)/11/.006, 0, 1)*near*(u > .04))
        return r < R, v, np.zeros_like(x), r/np.maximum(R, 1e-4)
    return f


def sheet(name, stamps, low, high, vein='#a9c078', stalk='#e4ead0', n=512, pucker=.35, roughness=.5, ramp=.35):
    """stamps: (叶形, x, y, 角度, 大小, 明暗)，角度 0 朝上。后盖的压在上面。"""
    X, Y = np.meshgrid((np.arange(n)+.5)/n-.5, (np.arange(n)+.5)/n); rgb = np.zeros((n, n, 3)); A = np.zeros((n, n), bool); H = np.zeros((n, n)); z, fine = noise(name, n), noise(name+'细', n, .8)
    for fn, x0, y0, ang, size, shade in stamps:
        c, s = math.cos(ang), math.sin(ang); dx, dy = (X-x0)/size, (Y-y0)/size; x, y = dx*c-dy*s, dx*s+dy*c
        m, v, st, k = fn(x, y); t = np.clip(.45+.8*z+ramp*(y-.5), 0, 1)[..., None]
        col = (hexlin(low)*(1-t)+hexlin(high)*t)*(1+.12*fine[..., None])*shade*(1-.10*np.clip(k, 0, 1)[..., None]**3)
        col = col*(1-.62*v[..., None])+hexlin(vein)*.62*v[..., None]*shade; col = col*(1-st[..., None])+hexlin(stalk)*st[..., None]*(1-.10*np.abs(np.sin(x*150)))[..., None]
        rgb[m] = col[m]; A |= m; h = -.010*v+.012*pucker*fine*(1-v)+.02*st; H[m] = h[m]
    gy, gx = np.gradient(H*n); N = np.dstack([-gx, -gy, np.ones((n, n))*2.2]); N /= np.linalg.norm(N, axis=2)[..., None]; N[~A] = (0, 0, 1)
    rgb[~A] = rgb[A].mean(0)
    return material(name, make_image('ZB_'+name, np.dstack([np.clip(rgb, 0, 1), A])), make_image('ZB_'+name+'_法线', np.dstack([N*.5+.5, np.ones((n, n))]), False), mask=True, roughness=roughness)


def skin(name, a, b, dots=None, n=256, roughness=.4, bump=.25, stretch=1.):
    """果皮、土、槽板的平铺贴图。dots = (每边个数, 半径, 颜色, 凹凸)。"""
    z = noise(name, n, 1.2); z = (z-z.min())/np.ptp(z); px = hexlin(a)*(1-z[..., None])+hexlin(b)*z[..., None]; H = bump*z*.02
    if dots:
        k, rad, colour, lift = dots; X, Y = np.meshgrid(np.arange(n)/n, np.arange(n)/n); row = np.floor(Y*k); u = (X*k+.5*(row % 2)) % 1-.5; v = (Y*k) % 1-.5; q = np.hypot(u*1.5, v*stretch)/rad
        m = np.clip(1.3-q, 0, 1)[..., None]; px = px*(1-m)+hexlin(colour)*m; H = H+lift*.02*np.clip(1-q/1.8, 0, 1)
    gy = (np.roll(H, -1, 0)-np.roll(H, 1, 0))*n/2; gx = (np.roll(H, -1, 1)-np.roll(H, 1, 1))*n/2; N = np.dstack([-gx, -gy, np.ones((n, n))]); N /= np.linalg.norm(N, axis=2)[..., None]
    return material(name, make_image('ZB_'+name, np.dstack([px, np.ones((n, n))])), make_image('ZB_'+name+'_法线', np.dstack([N*.5+.5, np.ones((n, n))]), False), roughness=roughness)


def dome(y, at=.72):
    """叶尖收成圆头。"""
    return np.sqrt(np.clip(1-(np.clip(y-at, 0, 1)/(1-at))**2, 0, 1))


def flower(name, petals, colour, eye, wide=.34, size=.47, base=None):
    stamps = [(feather(lambda y: wide*np.sin(np.pi*np.clip(y, 0, 1)**1.1)**.6, nv=3), .0, .5, TAU*i/petals, size, 1.) for i in range(petals)]
    stamps += [(lambda x, y: (np.hypot(x, y) < .5, np.zeros_like(x), np.ones_like(x), np.hypot(x, y)*2), 0, .5, 0, .2, 1.)]
    return sheet(name, stamps, base or colour, colour, vein=colour, ramp=1.4 if base else .35, stalk=eye, n=128, pucker=.1, roughness=.6)


# ---------- 部件 ----------

def leaf(s, p, az, tip, L, W, mat, tint, lod, droop=.8, cup=.18, roll=0., wave=0., fine=(4, 6), foot=0., low=.004, frill=0.):
    """一片叶：从 p 沿 az 方向、仰角 tip 伸出，往外垂 droop 弧度。foot 是叶柄接点在贴图里的 V。"""
    nx, ny = fine if not lod else (3, 3); d = np.array([math.cos(az), math.sin(az), 0]); side = np.array([-d[1], d[0], 0])
    t = np.linspace(0, 1, ny); a = tip-droop*t**1.3; seg = np.stack([np.cos(a), np.sin(a)], 1)*L/(ny-1); q = np.r_[np.zeros((1, 2)), np.cumsum((seg[:-1]+seg[1:])/2, 0)]
    at = np.array([np.interp(foot, t, q[:, 0]), np.interp(foot, t, q[:, 1])]); q = q-at
    path = np.asarray(p, float)+q[:, :1]*d+q[:, 1:]*UP; up = -np.sin(a)[:, None]*d+np.cos(a)[:, None]*UP; u = np.linspace(-1, 1, nx)
    side = side*math.cos(roll)+up*math.sin(roll) if roll else np.tile(side, (ny, 1))
    h = cup*np.abs(u)[None]**1.6+(wave*np.sin(t*TAU*2.2)[:, None]*u[None]*np.abs(u)[None] if wave else 0)
    if frill:                                                 # 皱边：两侧和叶尖上下翻
        h = h+frill*(np.abs(u)[None]**2.2*np.sin(t[:, None]*TAU*2.7+(u[None] > 0)*1.9+az*3)+t[:, None]**3*np.sin(u[None]*6+az*5)*.6)*np.clip(t[:, None]/.35, 0, 1)
    P = path[:, None]+(u[None, :, None]*W/2)*side[:, None]+(np.broadcast_to(h, (ny, nx))[..., None]*W/2)*up[:, None]; P[..., 2] = np.maximum(P[..., 2], low)
    co, tri = grid(P); N = smooth_normals(co, tri); N *= np.where((N*np.repeat(up, nx, 0)).sum(1) < 0, -1, 1)[:, None]; N = N+[0, 0, .35]
    back = (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*N[tri].sum(1)).sum(1) < 0; tri = tri.copy(); tri[back] = tri[back][:, ::-1]
    s.add(co, tri, np.stack([np.tile((u+1)/2, ny), np.repeat(t, nx)], 1), np.full((len(co), 3), tint), N, mat)


def rod(s, pts, r0, r1, mat, lod, sides=6, col=1., bark=.1):
    pts = np.asarray(pts, float)
    if lod and len(pts) > 3:
        pts = pts[np.unique(np.r_[0:len(pts):3, len(pts)-1])]
    tube(s, pts, np.linspace(r0, r1, len(pts)), mat, sides if not lod else 3, bark, col)


def bow(a, b, sag, n=6):
    return V.curve(a, b, (0, 0, sag), n)


def fruit(s, p, axis, L, prof, mat, lod, col, bend=0., sides=10, uv=6., ribs=0):
    """旋成体的果：从 p 沿 axis 长 L，prof 是 (位置, 半径) 列表，bend 是横向弯曲。"""
    axis = np.asarray(axis, float)/np.linalg.norm(axis); ref = UP if abs(axis[2]) < .8 else np.array([1., 0, 0]); A = np.cross(axis, ref); A /= np.linalg.norm(A); B = np.cross(axis, A)
    n = 12 if not lod else 5; t = np.linspace(0, 1, n); pr = np.array(prof, float); R = np.interp(t, pr[:, 0], pr[:, 1]); R[0], R[-1] = min(R[0], .3*R.max()), 1e-4
    k = (sides if not lod else 5); ang = np.linspace(0, TAU, k+1); c = np.asarray(p)+axis*(t*L)[:, None]+A*(bend*np.sin(np.pi*t))[:, None]
    if ribs:
        R = R[None]*(1+.09*np.cos(ang*ribs))[:, None]
    P = c[None]+np.broadcast_to(R, (k+1, n))[:, :, None]*(np.cos(ang)[:, None, None]*A+np.sin(ang)[:, None, None]*B); co, tri = grid(P)
    f = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]); out = co-np.tile(c, (k+1, 1)); 
    if (f*out[tri].sum(1)).sum() < 0:
        tri = tri[:, ::-1]
    s.add(co, tri, np.stack([np.repeat(ang/TAU*round(max(1, TAU*R.max()*uv)), n), np.tile(t*L*uv, k+1)], 1), np.full((len(co), 3), 1.)*col, smooth_normals(co, tri), mat)
    return c


def bloom(s, p, d, size, mat, r):
    d = np.asarray(d, float)/np.linalg.norm(d); k = Soup(); V.cards(k, np.array([p]), d[None], size, r, mat, tilt=.05, lift=.25, soft=.5, tint=(.95, 1.05)); s.parts += k.parts


def bamboo(s, a, b, r, mat, lod, node=.28):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b-a)
    if lod:
        tube(s, [a, b], [r, r*.85], mat, 4, .2); return
    ts, rs = [0.], [r]
    for q in np.arange(node*.6, L-.02, node):
        ts += [(q-.006)/L, q/L, (q+.006)/L]; rs += [r, r*1.28, r]
    ts.append(1.); rs.append(r*.85); ts = np.array(ts)[:, None]; tube(s, a*(1-ts)+b*ts, np.array(rs)*(1-.12*ts[:, 0]), mat, 7, .2)
    for q, n, k in ((a, a-b, 1.), (b, b-a, .75)):              # 两头封口
        n = n/np.linalg.norm(n); u = np.cross(n, [0, 1., .1]); u /= np.linalg.norm(u); w = np.cross(n, u); c = np.linspace(0, TAU, 8)[:-1]; ring = q+(np.cos(c)[:, None]*u+np.sin(c)[:, None]*w)*r*k
        s.add(np.r_[[q], ring], [(0, i+1, (i+1) % 7+1) for i in range(7)], np.full((8, 2), .1), np.full((8, 3), .8), np.tile(n, (8, 1)), mat)


def tie(s, p, r, mat, lod):
    """扎绳：竖面里的小圆环。"""
    if not lod:
        c, q = np.meshgrid(np.linspace(0, TAU, 11), np.linspace(0, TAU, 5), indexing='ij'); o = np.stack([np.cos(c)*np.cos(q), np.sin(q), np.sin(c)*np.cos(q)], 2); co, tri = grid(np.asarray(p)+np.stack([np.cos(c), 0*c, np.sin(c)], 2)*r+o*.0028); N = o.reshape(-1, 3)
        if (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*N[tri].sum(1)).sum() < 0:
            tri = tri[:, ::-1]
        s.add(co, tri, np.stack([c.ravel(), q.ravel()], 1)/TAU, np.ones((len(co), 3)), N, mat)


def pack(name, lod, parts):
    """parts: 后缀 -> (Soup, 材质表)。空的不出对象。"""
    return [s.object(f'ZB_{name}_LOD{lod}_{k}', m) for k, (s, m) in parts.items() if s.parts]


# ---------- 作物 ----------

def cucumber():
    n = '黄瓜架'; five = [(0, 1.), (1.12, .9), (-1.12, .9), (2.15, .55), (-2.15, .55)]
    M = dict(leaf=sheet('黄瓜_叶', [(hand(five, .355, .115, .46, 30, .07, .30), 0, 0, 0, 1, 1)], '#3f6f2a', '#6f9a3e', pucker=.8, roughness=.65), stem=plain('黄瓜_藤', '#6c8a3e', '#93aa5a', 5), pole=plain('竹竿', '#b59a5c', '#d3bd80', 9), rope=plain('扎绳', '#3d5a48', '#567a62', 0),
             fruit=skin('黄瓜_皮', '#2c5a24', '#4a7d33', (9, .2, '#a9c27c', 1.), roughness=.45), flower=flower('黄瓜_花', 5, '#f2c21c', '#d89a18', .25))
    def make(lod):
        r = rng(n); L, S, F, K, W = Soup(), Soup(), Soup(), Soup(), Soup()
        for x in (-.25, .25):
            for sg in (-1, 1):
                a, b = np.array([x+.014*sg, sg*.36, -.12]), np.array([x+.014*sg, -sg*.110, 2.32]); bamboo(K, a, b, .014, 0, lod)
                at = lambda z: a+(b-a)*(z-a[2])/(b[2]-a[2])
                z = np.linspace(-.02, r.uniform(1.62, 1.78), 26); turn = r.uniform(0, TAU)+z*7.5; core = np.array([at(q) for q in z]); fade = np.clip(z/.12, 0, 1)
                vine = core+np.stack([np.cos(turn), np.sin(turn), 0*z], 1)*(.016*fade)[:, None]; rod(S, vine, .0055, .003, 0, lod, 5)
                m = 34 if not lod else 20
                for i in range(m):
                    q = .1+(z[-1]-.1)*(i+r.uniform(-.2, .2)+.3)/m; p = np.array([np.interp(q, z, vine[:, j]) for j in range(3)])
                    az = sg*math.pi/2+r.normal(0, .95)+(math.pi if r.random() < .2 else 0); el = r.uniform(.25, .7); pl = r.uniform(.07, .17); e = p+pl*np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)])
                    if abs(e[0]) > .47:
                        az = math.pi-az; e[0] = 2*p[0]-e[0]
                    rod(S, bow(p, e, .012, 4), .0026, .002, 0, lod, 4); w = r.uniform(.17, .25)*(1.25 if lod else 1)*np.clip(1.25-.45*q/1.8, .7, 1.1)
                    leaf(L, e, az, r.uniform(-.35, .15), w, w, 0, r.uniform(.78, 1.15), lod, r.uniform(.5, 1.), .16, r.normal(0, .25), .10, (5, 5), .26)
                for i, q in enumerate(r.choice([.42, .58, .76, .93, 1.1, 1.28, 1.44], 4, False)):
                    p = np.array([np.interp(q, z, vine[:, j]) for j in range(3)]); e = p+[r.normal(0, .03), sg*.085, -.02]; rod(S, bow(p, e, .012, 4), .0028, .0024, 0, lod, 4)
                    big = i < 3; ln = r.uniform(.19, .27) if big else r.uniform(.05, .08); k = .0175 if big else .007
                    c = fruit(F, e, (r.normal(0, .06), sg*.05, -1), ln, [(0, .3*k), (.06, .7*k), (.2, .95*k), (.6, k), (.9, .85*k), (.97, .5*k), (1, 0)], 0, lod, r.uniform(.85, 1.12), r.uniform(-.014, .014), 10, 7)
                    if not big:
                        bloom(W, c[-1]-[0, 0, .004], (0, sg*.4, -1), .04, 0, r)
                for q in r.uniform(.5, 1.6, 5):
                    p = np.array([np.interp(q, z, vine[:, j]) for j in range(3)]); e = p+[r.normal(0, .05), sg*.12, .03]; rod(S, bow(p, e, .008, 4), .0018, .0015, 0, lod, 4); bloom(W, e, (0, sg, .5), .045, 0, r)
        bamboo(K, (-.5, .004, 1.748), (.5, .004, 1.748), .011, 0, lod, .33)
        for sg in (-1, 1):
            y = sg*(.36-.470*(.80+.12)/2.44); bamboo(K, (-.5, y+sg*.023, .80), (.5, y+sg*.023, .80), .009, 0, lod, .33)
            for x in (-.25, .25):
                tie(K, (x+.014*sg, y+sg*.012, .80), .024, 1, lod)
        for x in (-.25, .25):
            tie(K, (x, 0, 1.74), .030, 1, lod)
        return pack(n, lod, {'叶': (L, [M['leaf']]), '藤': (S, [M['stem']]), '果': (F, [M['fruit']]), '花': (W, [M['flower']]), '支架': (K, [M['pole'], M['rope']])})
    return make


def tomato():
    n = '番茄架'; one = feather(lambda y: .23*np.sin(np.pi*y**.68)**.9, 4, .36, 6, .7); st = []
    st.append((lambda x, y: ((np.abs(x) < .012) & (y > 0) & (y < .8), np.ones_like(x), np.zeros_like(x), np.zeros_like(x)), 0, 0, 0, 1, .9))
    for i, y in enumerate((.17, .28, .40, .52, .64)):
        for sg in (-1, 1):
            st.append((one, 0, y, sg*(1.15-.12*i), (.42, .22, .43, .2, .36)[i], .92+.03*i))
    st.append((one, 0, .66, 0, .34, 1.05))
    M = dict(leaf=sheet('番茄_叶', st, '#476f3c', '#7f9f5a', vein='#a5bd7c', pucker=.7, roughness=.6), stem=plain('番茄_茎', '#5f7d3a', '#87a055', 5), pole=skin('支杆_深绿包塑', '#1d2a25', '#2c3b34', roughness=.45, bump=.05), rope=plain('番茄夹_红', '#a92a22', '#c4402f', 0),
             fruit=skin('番茄_皮', '#f2f2f2', '#ffffff', roughness=.22, bump=.05), flower=flower('番茄_花', 5, '#f2d02a', '#d8a81c', .2), cap=sheet('番茄_萼', [(feather(lambda y: .1*np.sin(np.pi*y**.7), nv=3), 0, .5, TAU*i/5, .48, 1) for i in range(5)], '#3f6a2c', '#5f8a3e', n=128))
    def make(lod):
        r = rng(n); L, S, F, K, W = Soup(), Soup(), Soup(), Soup(), Soup()
        for x in (-1/3, 0, 1/3):
            y0 = r.normal(0, .006); bamboo(K, (x+.02, y0, -.15), (x+.02, y0, 1.75), .008, 0, lod, 9)
            z = np.linspace(-.02, 1.45, 16); stem = np.stack([x+.012*np.sin(z*5+x*9)-.004, y0+.018*np.cos(z*4+x), z], 1); rod(S, stem, .008, .004, 0, lod, 6)
            for q in (.35, .75, 1.3):
                tie(K, (x+.01, y0, q), .026, 1, lod)
            at = lambda q: np.array([np.interp(q, z, stem[:, j]) for j in range(3)]); m = 21 if not lod else 13; az = r.uniform(0, TAU)
            for i in range(m):
                q = .16+1.27*(i+.4)/m; az += 2.4+r.normal(0, .25); p = at(q); ln = r.uniform(.34, .46)*np.clip(1.25-q*.42, .6, 1.05)*(1.12 if lod else 1); el = r.uniform(.35, .75) if q < 1.3 else 1.; e = p+.035*np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)])
                rod(S, [p, (p+e)/2, e], .0036, .0028, 0, lod, 4); leaf(L, e, az, el, ln, ln*.88, 0, r.uniform(.8, 1.15), lod, r.uniform(1., 1.6), -.12, r.normal(0, .2), .12, (5, 7))
            for i, q in enumerate((.42, .68, .94, 1.18)):
                a = r.uniform(0, TAU); p = at(q); d = np.array([math.cos(a), math.sin(a), 0]); tip = p+d*.15-[0, 0, .08]; arm = bow(p, tip, .035, 7); rod(S, arm, .003, .002, 0, lod, 4)
                ripe = (.55, .2, -.3, .0)[i]
                if i == 3:
                    for j in (3, 5, 6):
                        bloom(W, arm[j]-[0, 0, .004], d-UP*.5, .03, 0, r)
                    continue
                for j in range(5):
                    w = arm[2+j]; sg = 1 if j % 2 else -1; k = r.uniform(.026, .034); c = w+np.array([-d[1], d[0], 0])*sg*k*.8-[0, 0, .012]; rod(S, [w, (w+c)/2+[0, 0, .004], c], .0018, .0018, 0, lod, 4)
                    u = r.random()+.12*(j-2); col = lin('#c8271b') if u < ripe else lin('#d9742a') if u < ripe+.2 else lin('#8fae52')
                    co, tri = ball((k, k, k*.88), c-[0, 0, k*.80], 10 if not lod else 6, 7 if not lod else 4, bump=.025, seed=f'番{x}{i}{j}'); F.add(co, tri, co[:, [0, 2]]*8, np.tile(col*r.uniform(.92, 1.08), (len(co), 1)), smooth_normals(co, tri), 0)
                    if not lod:
                        bloom(F, c-[0, 0, .001], (0, 0, 1), k*1.7, 1, r)
        return pack(n, lod, {'叶': (L, [M['leaf']]), '茎': (S, [M['stem']]), '果': (F, [M['fruit'], M['cap']]), '花': (W, [M['flower']]), '支架': (K, [M['pole'], M['rope']])})
    return make


def cotton():
    n = '棉花'; lobes = [(0, 1.), (.98, .82), (-.98, .82), (2.0, .22), (-2.0, .22)]
    shape = hand(lobes, .29, .21, .40, hub=.28, notch=.7); M = dict(leaf=sheet('棉花_叶', [(shape, 0, 0, 0, 1, 1)], '#47752f', '#86a552', vein='#bcc587', roughness=.6), old=sheet('棉花_黄叶', [(shape, 0, 0, 0, 1, 1)], '#8f7a24', '#cda63c', vein='#d9c27a', roughness=.7), red=sheet('棉花_红叶', [(shape, 0, 0, 0, 1, 1)], '#7d3420', '#b8642e', vein='#cf9a5c', roughness=.75), stem=plain('棉花_茎', '#6b4a33', '#8f6d4a', 5), lint=skin('棉花_棉絮', '#e9e6dc', '#ffffff', roughness=.95, bump=1.5), boll=skin('棉花_青桃', '#66803a', '#97a35c', (12, .12, '#3a5a28', .2), roughness=.5),
             husk=sheet('棉花_壳', [(feather(lambda y: .22*np.sin(np.pi*y**.7)**.8, nv=5), 0, .5, TAU*i/5, .49, 1) for i in range(5)], '#6e4f33', '#94714a', vein='#5a3f28', n=128, roughness=.85), flower=flower('棉花_花', 5, '#dd8fa8', '#e9d9a8', .44))
    def make(lod):
        r = rng(n); L, S, F, B, W = Soup(), Soup(), Soup(), Soup(), Soup(); z = np.linspace(-.02, 1.16, 13); stem = np.stack([.012*np.sin(z*6), .010*np.cos(z*5)-.01, z], 1); rod(S, stem, .0085, .003, 0, lod, 7)
        at = lambda q: np.array([np.interp(q, z, stem[:, j]) for j in range(3)]); az = r.uniform(0, TAU); order = 0
        def put(p, a, big):
            el = r.uniform(.2, .7); e = p+r.uniform(.05, .09)*np.array([math.cos(a)*math.cos(el), math.sin(a)*math.cos(el), math.sin(el)]); rod(S, bow(p, e, .01, 4), .0022, .0016, 0, lod, 4); w = big*r.uniform(.15, .205)*(1.2 if lod else 1); u = r.random(); leaf(L, e, a, r.uniform(-.2, .2), w, w, 1 if u < .12 else 2 if u < .17 else 0, r.uniform(.8, 1.15), lod, r.uniform(.4, .9), .14, r.normal(0, .25), .06, (5, 5), .28)
        for i in range(13):
            q = .16+.077*i; az += 2.36+r.normal(0, .2); p = at(q); ln = .36*np.clip(1.15-abs(q-.35)*1.1, .25, 1); el = .45; e = p+ln*np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)]); arm = bow(p, e, .025, 6); rod(S, arm, .0042, .002, 0, lod, 5); put(p, az+2.2, 1.05)
            for j in ((1, 2, 3, 4, 5) if not lod else (2, 4)):
                put(arm[j], az+(1.0 if j % 2 else -1.0)+r.normal(0, .3), .85)
                if j % 2 and not lod:
                    put(arm[j], az+r.uniform(1.8, 4.2), .8)
            for w, d in ((arm[5], 0), (arm[3], 1)):
                if d and (i % 2 or i > 10):
                    continue
                side = np.array([math.cos(az+.9*d), math.sin(az+.9*d), .8]); c = w+side*.018; rod(S, [w, (w+c)/2, c], .002, .002, 0, lod, 4); order += 1
                if i < 9 and order % 3:                        # 吐絮：四瓣棉絮托在开裂的壳上
                    bloom(B, c, side, .075, 1, r); k = r.uniform(.017, .021); u = np.cross(side, UP); u /= np.linalg.norm(u); v = np.cross(side/np.linalg.norm(side), u); f = side/np.linalg.norm(side)
                    for h in range(4):
                        o = c+f*k*.95+(u*math.cos(TAU*h/4+.4)+v*math.sin(TAU*h/4+.4))*k*.72; co, tri = ball((k, k, k*1.08), o, 9 if not lod else 5, 7 if not lod else 4, bump=.16, seed=f'絮{i}{d}{h}'); F.add(co, tri, co[:, :2]*14, np.full((len(co), 3), r.uniform(.93, 1.05)), smooth_normals(co, tri), 0)
                elif i < 11:
                    bloom(B, c, side, .055, 2, r); fruit(B, c-side*.002, side, .044, [(0, .009), (.2, .0155), (.5, .0165), (.8, .009), (1, 0)], 0, lod, r.uniform(.9, 1.1), 0, 8, 12)
                else:
                    bloom(W, c, side, .05, 0, r)
        put(at(1.15), az, .7); put(at(1.14), az+2.5, .7)
        green = M.setdefault('bract', sheet('棉花_苞叶', [(feather(lambda y: .3*np.sin(np.pi*y**.7)**.8, 5, .3, 5), 0, .5, TAU*i/3, .49, 1) for i in range(3)], '#55773a', '#7d9a50', n=128))
        return pack(n, lod, {'叶': (L, [M['leaf'], M['old'], M['red']]), '茎': (S, [M['stem']]), '棉絮': (F, [M['lint']]), '桃': (B, [M['boll'], M['husk'], green]), '花': (W, [M['flower']])})
    return make


def bokchoy():
    n = '青菜'; w = lambda y: np.where(y < .46, .105+.07*(1-y/.46)**2+.02*y, 0)+np.where(y >= .46, .114+.32*np.sin(np.pi*np.clip((y-.46)/.54, 0, 1)**.72)**.72, 0)
    M = sheet('青菜_叶', [(feather(lambda y: np.minimum(w(y), .47), nv=6, slope=.75, stalk=(.50, .20)), 0, 0, 0, 1, 1)], '#2f6a26', '#5d9638', vein='#b9d39a', stalk='#cfe0b0', pucker=.55, roughness=.35)
    def make(lod):
        r = rng(n); s = Soup(); m = 15 if not lod else 10
        for i in range(m):
            f = i/(m-1); az = 2.4*i; ln = (.25-.13*f)*r.uniform(.93, 1.07); leaf(s, np.array([math.cos(az), math.sin(az), 0])*(.026-.02*f)-[0, 0, .015], az, 1.12+.38*f+r.normal(0, .05), ln, ln*.60, 0, r.uniform(.86, 1.08)*(1+.14*f), lod, (.85-.55*f)*r.uniform(.8, 1.2), .34, r.normal(0, .08), .08, (6, 9), 0, -.02)
        return pack(n, lod, {'叶': (s, [M])})
    return make


def cabbage():
    """照 nc13：灰蓝色、直立的长柄叶，看不到叶球，像没结球的甘蓝或西兰花。"""
    n = '甘蓝'; w = lambda y: np.where(y < .30, .055+.05*(y > .22)*np.sin((y-.22)*39), 0)+np.where(y >= .30, .055+.40*np.sin(np.pi*np.clip((y-.30)/.70, 0, 1)**.74)**.7*(1+.07*np.sin(y*37)), 0)
    M = [sheet('甘蓝_叶', [(feather(lambda y: np.minimum(w(y), .485), 11, .05, 6, .85, stalk=(.34, .06)), 0, 0, 0, 1, 1)], '#456a58', '#86a590', vein='#c9d6c4', stalk='#c5d3c4', pucker=.55, roughness=.55), plain('甘蓝_茎', '#9fb39a', '#c0cdb4', 5)]
    def make(lod):
        r = rng(n); s = Soup(); top = .15; rod(s, [(0, 0, -.02), (.002, 0, .07), (0, 0, top)], .013, .011, 1, lod, 8); m = 15 if not lod else 11
        for i in range(m):
            t = i/(m-1); az = 2.4*i+.7; ln = (.42-.17*t)*r.uniform(.92, 1.08); leaf(s, np.array([math.cos(az), math.sin(az), 0])*.008+[0, 0, .02+(top-.025)*t], az, .98+.46*t+r.normal(0, .06), ln, ln*.66, 0, r.uniform(.82, 1.12), lod, (.85-.5*t)*r.uniform(.8, 1.2), .26, r.normal(0, .12), .16, (7, 9))
        return pack(n, lod, {'叶': (s, M)})
    return make


def lettuce():
    """照 nc16：黄绿色，叶宽而短，边缘大幅度翻皱，松散地抱成一丛。"""
    n = '生菜'; w = lambda y: np.where(y < .16, .15+.5*y, .23+.25*np.sin(np.pi*np.clip((y-.16)/1.3, 0, 1)**.80)**.6)*dome(y, .62)
    M = [sheet('生菜_叶', [(feather(lambda y: np.minimum(w(y), .485), 15, .05, 5, .9, stalk=(.26, .07)), 0, 0, 0, 1, 1)], '#6ba238', '#b4d85c', vein='#d6e9a4', stalk='#dcebbd', pucker=.8, roughness=.4), plain('生菜_茎', '#cfe0ae', '#e4eccb', 4)]
    def make(lod):
        r = rng(n); s = Soup(); rod(s, [(0, 0, -.02), (0, 0, .02), (0, 0, .06)], .014, .010, 1, lod, 7); m = 21 if not lod else 11
        for i in range(m):
            f = i/(m-1); az = 2.4*i; ln = (.225-.075*f)*r.uniform(.92, 1.08); leaf(s, np.array([math.cos(az), math.sin(az), 0])*(.012-.008*f)+[0, 0, -.004+.05*f], az, .68+.76*f+r.normal(0, .08), ln, ln*1.0, 0, r.uniform(.84, 1.08)*(1+.14*f), lod, (.75-.75*f)*r.uniform(.7, 1.2), .30, r.normal(0, .12), 0, (13, 14), 0, -.02, .21)
        return pack(n, lod, {'叶': (s, M)})
    return make


def purple():
    """照 nc15、nc16：长圆形的叶，上半紫褐色，下半发绿，往外翻垂，几片还是绿的。"""
    n = '紫叶生菜'; w = lambda y: np.where(y < .18, .09+.35*y, .153+.23*np.sin(np.pi*np.clip((y-.18)/1.05, 0, 1)**.85)**.8)*dome(y, .66); fn = feather(w, 0, 0, 8, .75, stalk=(.34, .05))
    M = [sheet('紫叶生菜_叶', [(fn, 0, 0, 0, 1, 1)], '#7f8a3c', '#6b4a4c', vein='#a98f86', stalk='#c3cf94', pucker=1.1, roughness=.38, ramp=1.5), sheet('紫叶生菜_绿叶', [(fn, 0, 0, 0, 1, 1)], '#6f8f34', '#8f8a3e', vein='#bccb84', stalk='#cfdca2', pucker=1., roughness=.38), plain('紫叶生菜_茎', '#b9c98c', '#d3deb0', 4)]
    def make(lod):
        r = rng(n); s = Soup(); rod(s, [(0, 0, -.02), (0, 0, .02), (0, 0, .055)], .012, .009, 2, lod, 7); m = 14 if not lod else 9
        for i in range(m):
            f = i/(m-1); az = 2.4*i+.4; ln = (.235-.10*f)*r.uniform(.9, 1.1); leaf(s, np.array([math.cos(az), math.sin(az), 0])*(.010-.006*f)+[0, 0, .045*f], az, .85+.55*f+r.normal(0, .08), ln, ln*.80, 1 if i in (0, 2, 5, 9) else 0, r.uniform(.85, 1.15), lod, (1.35-1.1*f)*r.uniform(.8, 1.2), .28, r.normal(0, .15), .08, (7, 9), 0, -.02, .07)
        return pack(n, lod, {'叶': (s, M)})
    return make


def rapeseed(n, petal, base, eye):
    """照 nc15：主茎分枝，枝顶一串四瓣小花，花下面是往上翘的细长角果，下半截才有叶。"""
    def build():
        lm = sheet('油菜_叶', [(feather(lambda y: .06+.30*np.sin(np.pi*y**.62)**.9, 6, .10, 6, .8, stalk=(.2, .04)), 0, 0, 0, 1, 1)], '#4c7443', '#7d9f62', vein='#b9cba0', pucker=.6, roughness=.55); st = plain('油菜_茎', '#5f8a45', '#8bab64', 6); fl = flower(n.replace('_', '')+'_花', 4, petal, eye, .50, .47, base); bud = skin(n.replace('_', '')+'_花蕾', '#7f9a3c', petal, roughness=.5, bump=.1)
        def make(lod):
            r = rng(n); L, S, W, F = Soup(), Soup(), Soup(), Soup(); z = np.linspace(-.02, 1.02, 10); stem = np.stack([.012*np.sin(z*4), .010*np.cos(z*3)-.01, z], 1); rod(S, stem, .0075, .0035, 0, lod, 7); at = lambda q: np.array([np.interp(q, z, stem[:, j]) for j in range(3)]); heads = [np.stack([np.interp(np.linspace(.62, 1.02, 7), z, stem[:, j]) for j in range(3)], 1)]
            az = r.uniform(0, TAU)
            for i in range(9):                                 # 分枝，下长上短，枝顶差不多齐平
                q = .34+.062*i; az += 2.4+r.normal(0, .2); d = np.array([math.cos(az), math.sin(az), 0]); p = at(q); h = r.uniform(.86, 1.16)-q; arm = np.array([p+d*(.29-.016*i)*(1-(1-t)**1.8)+UP*h*t**1.15 for t in np.linspace(0, 1, 8)]); rod(S, arm, .0042, .0022, 0, lod, 5); heads.append(arm[2:]); w = r.uniform(.08, .12); leaf(L, p, az, .6, w*1.3, w*.6, 0, r.uniform(.85, 1.1), lod, 1.1, .2, 0, .06, (4, 6))
            for q in heads:
                seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; pt = lambda u: np.array([np.interp(seg[-1]-u, seg, q[:, j]) for j in range(3)]); tip = pt(0)
                for j in range(20 if not lod else 9):          # 花串：越往下花梗越长
                    f = (j+.5)/(20 if not lod else 9); u = .012+.115*f; a = 2.4*j+r.normal(0, .3); o = np.array([math.cos(a), math.sin(a), 0]); p = pt(u); k = .010+.018*min(1, f*2); e = p+o*k+UP*k*.75
                    if not lod:
                        rod(S, [p, (p+e)/2+[0, 0, .001], e], .0008, .0007, 0, 0, 3)
                    bloom(W, e, o*.9+UP*.6, r.uniform(.021, .027)*(.75+.35*min(1, f*3))*(1 if not lod else 1.9), 0, r)
                for j in range(9 if not lod else 3):            # 顶上的花蕾
                    a = 2.4*j; o = np.array([math.cos(a), math.sin(a), 0])*.0055*math.sqrt(j/2); c = tip+o+[0, 0, .003+.004*(j < 3)]; co, tri = ball((.0032, .0032, .0048), c, 6 if not lod else 4, 5 if not lod else 3, bump=0, seed='蕾'); F.add(co, tri, co[:, :2]*40, np.full((len(co), 3), r.uniform(.8, 1.1)), smooth_normals(co, tri), 0)
                rod(S, [pt(.006), tip, tip+[0, 0, .006]], .002, .0015, 0, lod, 4)
                for j in range(16 if not lod else 0):           # 角果
                    u = .135+.013*j
                    if u > seg[-1]-.02:
                        break
                    a = 2.4*j+1; o = np.array([math.cos(a), math.sin(a), 0]); p = pt(u); m = p+o*.016+UP*.006; e = m+o*.026+UP*r.uniform(.034, .052); rod(S, [p, m, (m+e)/2, e], .0010, .0016, 0, 0, 3)
            for i in range(9 if not lod else 6):               # 下部的大叶
                a = 2.4*i+1; q = .03+.036*i; w = r.uniform(.17, .25)*(1-.03*i)*(1.15 if lod else 1); leaf(L, at(q)+np.array([math.cos(a), math.sin(a), 0])*.0055, a, r.uniform(.55, .95), w, w*.62, 0, r.uniform(.8, 1.1), lod, r.uniform(1., 1.5), .2, r.normal(0, .2), .12, (5, 7))
            return pack(n, lod, {'叶': (L, [lm]), '茎': (S, [st]), '花': (W, [fl]), '花蕾': (F, [bud])})
        return make
    return build


def scallion():
    n = '小葱'; M = [plain('小葱_葱白', '#dfe6c4', '#f3f3e4', 6), plain('小葱_葱叶', '#3f7a35', '#6ea24d', 9)]
    def make(lod):
        r = rng(n); s = Soup()
        for i in range(13 if not lod else 9):
            a = 2.4*i; b = np.array([math.cos(a), math.sin(a), 0])*.024*math.sqrt(i/13); k = r.uniform(.0035, .005); top = b+[r.normal(0, .004), r.normal(0, .004), r.uniform(.035, .055)]; rod(s, [b-[0, 0, .02], (b+top)/2, top], k*1.15, k, 0, lod, 6)
            for j in range(3):
                az = a+TAU*j/3+r.normal(0, .5); ln = r.uniform(.2, .34)*(1-.12*j); lean = r.uniform(.06, .32); t = np.linspace(0, 1, 9)[:, None]; d = np.array([math.cos(az), math.sin(az), 0])
                q = top-[0, 0, .006]+UP*ln*(t-.18*t**3*lean*4)+d*ln*lean*1.5*t**2; tube(s, q[::1 if not lod else 4], (k*np.interp(t[:, 0], [0, .15, .6, 1], [.75, .95, .85, .06]))[::1 if not lod else 4], 1, 6 if not lod else 3, .1, r.uniform(.85, 1.15))
        return pack(n, lod, {'叶': (s, M)})
    return make


def bush(n, height, forks, leafmat, size, stem, thick, hang):
    """辣椒、茄子共用的株形：主茎分叉两次，叶互生，果从叉口往下挂。hang(r, 位置, 序号, 方向, 对象表, lod)。"""
    def make(lod):
        r = rng(n); L, S, F, W = Soup(), Soup(), Soup(), Soup(); knee = height*.38; trunk = np.array([(0, 0, -.02), (.004, .002, knee*.5), (0, 0, knee)]); rod(S, trunk, thick, thick*.8, 0, lod, 7); twigs, joints = [], []
        for i in range(forks):
            a = TAU*i/forks+r.normal(0, .2); d = np.array([math.cos(a), math.sin(a), 0]); m = d*height*.17+UP*(knee+height*.27)+r.normal(0, .008, 3); q = bow(trunk[-1], m, -.01, 6); rod(S, q, thick*.62, thick*.45, 0, lod, 5); twigs.append(q); joints.append(m)
            for k in (-1, 1):
                b = a+k*r.uniform(.45, .8); e = m+np.array([math.cos(b), math.sin(b), 0])*height*.17+UP*height*r.uniform(.24, .34); q = bow(m, e, -.008, 6); rod(S, q, thick*.42, thick*.2, 0, lod, 5); twigs.append(q); joints.append(e)
        for q in [np.linspace(trunk[1], trunk[2], 4)]+twigs:
            for j in range(1, len(q), 1 if not lod else 2):
                for k in range(2 if not lod else 1):
                    az = r.uniform(0, TAU) if len(q) == 4 else math.atan2(q[j][1], q[j][0])+(1.25 if (j+k) % 2 else -1.25)+r.normal(0, .6); el = r.uniform(-.1, .75); w = size*r.uniform(.75, 1.15)*(1.2 if lod else 1); e = q[j]+w*.3*np.array([math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)])
                    rod(S, [q[j], (q[j]+e)/2+[0, 0, .003], e], thick*.24, thick*.18, 0, lod, 4); leaf(L, e, az, el*.6, w, w*leafmat[1], 0, r.uniform(.8, 1.15), lod, r.uniform(.6, 1.2), .16, r.normal(0, .2), leafmat[2], (5, 6))
        for i, p in enumerate(joints):
            a = math.atan2(p[1], p[0])+r.normal(0, .5); hang(r, p, i, np.array([math.cos(a), math.sin(a), 0]), S, F, W, lod)
        return L, S, F, W
    return make


def pepper():
    n = '辣椒'; lm = sheet('辣椒_叶', [(feather(lambda y: .44*np.sin(np.pi*y**.70)**.95, nv=7, slope=.8), 0, 0, 0, 1, 1)], '#2a6a2a', '#4d9238', pucker=.3, roughness=.32); st = plain('辣椒_茎', '#4f7a34', '#7a9a4e', 5); sk = skin('辣椒_皮', '#f4f4f4', '#ffffff', roughness=.18, bump=.03); fl = flower('辣椒_花', 6, '#f4f4ea', '#b9b46a', .3)
    def hang(r, p, i, d, S, F, W, lod):
        e = p+d*.05-[0, 0, .022]; rod(S, bow(p, e, .014, 4), .0036, .0036, 0, lod, 5)
        if i % 3 == 1:
            bloom(W, e, d-UP, .028, 0, r); return
        w = r.uniform(.031, .038); ln = r.uniform(.078, .100); ax = d*.10-UP; fruit(F, e+[0, 0, .004], ax, .014, [(0, .004), (.5, .012), (.95, .016), (1, 0)], 0, lod, lin('#5a8a34'), 0, 8, 8)      # 方形青椒，四棱
        fruit(F, e-[0, 0, .004], ax, ln, [(0, .42*w), (.05, .80*w), (.22, w), (.70, .93*w), (.92, .66*w), (.98, .3*w), (1, 0)], 0, lod, lin('#2f7d22')*r.uniform(.85, 1.15), 0, 16, 6, 4)
    build = bush(n, .68, 3, (None, .58, .06), .155, st, .0085, hang)
    return lambda lod: pack(n, lod, {k: (s, m) for (k, m), s in zip((('叶', [lm]), ('茎', [st]), ('果', [sk]), ('花', [fl])), build(lod))})


def eggplant():
    n = '茄子'; lm = sheet('茄子_叶', [(feather(lambda y: .43*np.sin(np.pi*y**.7)**.9*(1+.045*np.sin(y*19)), nv=6, slope=.8), 0, 0, 0, 1, 1)], '#456a3c', '#6f9152', vein='#8a6f96', pucker=.7, roughness=.65); st = plain('茄子_茎', '#4a3a4e', '#6f6a55', 5); sk = skin('茄子_皮', '#f2f2f2', '#ffffff', roughness=.14, bump=.02); fl = flower('茄子_花', 5, '#9a7cc0', '#e8c83a', .4)
    def hang(r, p, i, d, S, F, W, lod):
        e = p+d*.03-[0, 0, .03]; rod(S, bow(p, e, .02, 5), .0036, .0036, 0, lod, 5)
        if i in (2, 5, 8):
            bloom(W, e, d-UP*.6, .045, 0, r); return
        ln = r.uniform(.17, .24) if i % 3 == 0 else r.uniform(.09, .14); ln = min(ln, max(.06, e[2]-.05)); w = .021 if ln > .15 else .014; ax = d*.10-UP
        fruit(F, e-[0, 0, .004], ax, ln, [(0, .5*w), (.1, .82*w), (.5, .95*w), (.8, 1.05*w), (.95, .7*w), (1, 0)], 0, lod, lin('#4a2358')*r.uniform(.85, 1.25), r.uniform(-.018, .018), 12, 6)
        fruit(F, e+[0, 0, .006], ax, .036, [(0, .005), (.35, .75*w), (.95, .90*w), (1, 0)], 0, lod, lin('#5a6a42'), 0, 8, 6)
    build = bush(n, .78, 3, (None, .74, .12), .175, st, .0105, hang)
    return lambda lod: pack(n, lod, {k: (s, m) for (k, m), s in zip((('叶', [lm]), ('茎', [st]), ('果', [sk]), ('花', [fl])), build(lod))})


def corn():
    n = '玉米'; w = lambda y: .47*np.clip(y/.05, .55, 1)*np.clip((1-y)/.62, 0, 1)**.72
    def strip(x, y):
        m, v, st, k = feather(w, nv=1, slope=0)(x, y); return m, np.maximum(np.clip(1-np.abs(x)/.035, 0, 1), .28*np.clip(np.cos(x*170), 0, 1)), st, k
    M = [sheet('玉米_叶', [(strip, 0, 0, 0, 1, 1)], '#2f6228', '#5d9040', vein='#bccf92', pucker=.15, roughness=.5), plain('玉米_秆', '#6f9046', '#9ab268', 6), sheet('玉米_雄穗', [(lambda x, y: ((np.abs(x) < .10+.05*np.sin(y*95)) & (y > 0) & (y < .99), np.zeros_like(x), np.zeros_like(x), np.abs(x)), 0, 0, 0, 1, 1)], '#b89a58', '#d9c284', n=128, roughness=.8), plain('玉米_苞叶', '#7da052', '#b3c680', 8), plain('玉米_须', '#7a3f24', '#b77a48', 9)]
    def make(lod):
        r = rng(n); L, S, F, W = Soup(), Soup(), Soup(), Soup(); z = np.linspace(-.02, 1.95, 13); stem = np.stack([.015*np.sin(z*1.6), .01*np.sin(z*2.3), z], 1); radius = .0135*(1-.6*np.linspace(0, 1, 13)); tube(S, stem[::1 if not lod else 3], radius[::1 if not lod else 3], 0, 9 if not lod else 5, .1); base = r.uniform(0, TAU)
        at = lambda q: np.array([np.interp(q, z, stem[:, j]) for j in range(3)])
        for i in range(12):
            q = .14+.145*i; az = base+math.pi*(i % 2)+r.normal(0, .22); ln = (.45, .6, .72, .8, .86, .88, .86, .8, .72, .62, .5, .4)[i]*r.uniform(.94, 1.06); p = at(q); k = np.interp(q, z, radius)
            tube(S, [at(q-.11), at(q-.05), p], np.array([k*1.10, k*1.16, k*1.3]), 0, 8 if not lod else 4, .1, .93); leaf(L, p+np.array([math.cos(az), math.sin(az), 0])*k*.7, az, 1.12-.01*i, ln, .122*min(1, ln/.7), 0, r.uniform(.84, 1.1), lod, r.uniform(1.25, 2.0)*(1 if i < 9 else .55), .30, r.normal(0, .1), .32, (5, 14))
        for i in (5, 6):
            q = .14+.145*i; az = base+math.pi*(i % 2)+.75; d = np.array([math.cos(az), math.sin(az), 0]); p = at(q)+d*.012; ax = d*.5+UP; c = fruit(F, p, ax, .27, [(0, .012), (.12, .025), (.45, .031), (.8, .021), (1, 0)], 0, lod, r.uniform(.92, 1.06), 0, 12, 5)
            for j in range(16 if not lod else 5):
                a = r.uniform(0, TAU); t = np.linspace(0, 1, 5)[:, None]; tip = c[-2]; e = np.array([math.cos(a), math.sin(a), 0]); tube(W, tip+ax*.05*t*(1-.8*t)+e*.035*t-UP*.045*t**2, np.full(5, .0009 if not lod else .003), 1, 3, .1, r.uniform(.8, 1.2))
        top = at(1.95); rod(S, [top-[0, 0, .02], top+[0, 0, .15], top+[.01, 0, .30]], .0045, .002, 0, lod, 5)
        for i in range(11 if not lod else 7):
            a = 2.4*i; el = 1.35 if i == 0 else r.uniform(.7, 1.1); leaf(W, top+[0, 0, .05+.018*i if i else .28], a, el, r.uniform(.17, .25), .035, 0, r.uniform(.88, 1.1), lod, .55, .0, r.uniform(-1, 1), 0, (3, 6))
        return pack(n, lod, {'叶': (L, [M[0]]), '秆': (S, [M[1]]), '果穗': (F, [M[3]]), '雄穗和须': (W, [M[2], M[4]])})
    return make


def seedling():
    n = '菜苗'; M = [sheet('菜苗_叶', [(feather(lambda y: np.where(y < .3, .06, .06+.36*np.sin(np.pi*np.clip((y-.3)/.7, 0, 1)**.8)**.7), nv=5, stalk=(.3, .07)), 0, 0, 0, 1, 1)], '#4c8a32', '#7db04a', n=256, stalk='#c3d8a0'), plain('菜苗_茎', '#a9bf7c', '#c8d6a0', 4)]
    def make(lod):
        r = rng(n); s = Soup(); rod(s, [(0, 0, -.02), (.001, 0, .01), (0, .001, .024)], .0018, .0016, 1, lod, 5)
        for i, (ln, el) in enumerate(((.045, .35), (.045, .35), (.065, .8), (.06, .85), (.045, 1.15))):
            leaf(s, (0, 0, .020+.001*i), (0, math.pi, 1.6, 4.6, .8)[i]+r.normal(0, .15), el, ln, ln*.62, 0, r.uniform(.9, 1.1), lod, .7, .2, 0, .05, (4, 5))
        return pack(n, lod, {'叶': (s, M)})
    return make


TIERS = [(0., 1.46), (.21, 1.08), (.42, .70), (.63, .32)]        # 槽口中心离架子中线、槽口高度；第一层在中间，其余左右各一
TROUGH = (.115, .078, .205)                                      # 槽口半宽、槽底半宽、深


def strawberry():
    n = '草莓架'; let = feather(lambda y: .42*np.sin(np.pi*y**.74)**.62, 9, .13, 7, .75)
    M = dict(leaf=sheet('草莓_叶', [(let, 0, .40, 1.95, .50, .94), (let, 0, .40, -1.95, .50, .97), (let, 0, .40, 0, .58, 1.03)], '#4a862a', '#a3c04a', vein='#bccf7c', pucker=.75, roughness=.45), stem=plain('草莓_柄', '#8fae52', '#b7c97c', 5), fruit=skin('草莓_果皮', '#f0f0f0', '#ffffff', (6, .13, '#e8cf6a', -1.2), roughness=.25, stretch=1.0), cap=sheet('草莓_萼', [(feather(lambda y: .16*np.sin(np.pi*y**.7), nv=3), 0, .5, TAU*i/8, .48, 1) for i in range(8)], '#6a9a34', '#93b850', n=128), flower=flower('草莓_花', 5, '#fbfbf4', '#e6c22e', .52, .45),
             trough=skin('种植槽_米白塑料', '#dedbcf', '#e9e7dd', roughness=.35, bump=.03), soil=skin('基质', '#3a2a1e', '#6a4e38', roughness=.95, bump=3.), steel=skin('镀锌钢', '#a9adb0', '#c3c7c9', roughness=.38, bump=.05), pipe=skin('滴灌管_黑', '#16181a', '#26282a', roughness=.5, bump=.05))
    next(x for x in M['steel'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .85
    def beam(s, a, b, w, mat):
        a, b = np.asarray(a, float), np.asarray(b, float); d = (b-a)/np.linalg.norm(b-a); u = np.cross(d, UP if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q = np.array([p+(x*u+y*v)*w/2 for p in (a, b) for x, y in c])
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)):
            p = q[list(f)]; nn = np.cross(p[1]-p[0], p[2]-p[0]); nn /= np.linalg.norm(nn); tri = [(0, 1, 2), (0, 2, 3)]; mid = p.mean(0)-(a+b)/2
            if nn@mid < 0:
                nn, tri = -nn, [(0, 2, 1), (0, 3, 2)]
            s.add(p, tri, np.c_[p@d, p@u+p@v]*2, np.ones((4, 3)), np.tile(nn, (4, 1)), mat)
    def make(lod):
        r = rng(n); L, S, F, K, W, G, E = Soup(), Soup(), Soup(), Soup(), Soup(), Soup(), Soup(); a, b, h = TROUGH; e = .004
        rows = [(sg*y, z, sg) for y, z in TIERS for sg in ((1, -1) if y else (1,))]
        for y, z, sg in rows:
            prof = [(-a-.012, z-.010), (-a-.012, z), (-a, z), (-b, z-h), (b, z-h), (a, z), (a+.012, z), (a+.012, z-.010)]; inner = [(-a+e, z-e), (-b+e, z-h+e), (b-e, z-h+e), (a-e, z-e)]
            for x0, x1 in (((-1, -.001), (.001, 1)) if not lod else ((-1, 1),)):      # 两节槽，中间一道接缝
                for q, flip in ((prof, 1), (inner, -1)) if not lod else ((prof[1:-1], 1),):
                    for (y0, z0), (y1, z1) in zip(q, q[1:]):
                        p = np.array([(x0, y+y0, z0), (x1, y+y0, z0), (x1, y+y1, z1), (x0, y+y1, z1)]); nn = np.cross(p[1]-p[0], p[2]-p[0])*-1.; nn = nn/np.linalg.norm(nn)*flip; g = np.cross(p[1]-p[0], p[2]-p[0]); K.add(p, [(0, 1, 2), (0, 2, 3)] if g@nn > 0 else [(0, 2, 1), (0, 3, 2)], p[:, [0, 2]]*2, np.ones((4, 3)), np.tile(nn, (4, 1)), 0)
            k = 21 if not lod else 3; X, Y = np.meshgrid(np.linspace(-1, 1, k), np.linspace(-1, 1, 5 if not lod else 2)*(a-.006)); Z = z-.022+(.007*np.sin(X*17+y*9)*np.cos(Y*60+X*9) if not lod else 0*X); co, tri = grid(np.dstack([X, Y+y, Z]).transpose(1, 0, 2)); N = smooth_normals(co, tri)
            if N[:, 2].mean() < 0:
                tri, N = tri[:, ::-1], -N
            G.add(co, tri, co[:, :2]*4, np.ones((len(co), 3)), N, 0)
            for w in (-.035, .035) if not lod else ():           # 两根滴灌管搁在基质上，nc05 看得到
                x = np.linspace(-1, 1, 9); tube(G, np.stack([x, y+w+.006*np.sin(x*math.pi*2+y*9), np.full(9, z-.010)], 1), np.full(9, .008), 1, 6, .1)
            for sd in (-1, 1):                                   # 白色端盖和排水嘴
                x0 = sd*1.0; x1 = sd*1.014; q = [(-a-.012, z), (-b-.006, z-h-.006), (b+.006, z-h-.006), (a+.012, z)]
                for x, nn in ((x1, sd), (x0, -sd)):
                    p = np.array([(x, y+u, v) for u, v in q]); g = np.cross(p[1]-p[0], p[2]-p[0])[0]*nn; E.add(p, [(0, 1, 2), (0, 2, 3)] if g > 0 else [(0, 2, 1), (0, 3, 2)], p[:, 1:]*2, np.ones((4, 3)), np.tile([nn, 0, 0.], (4, 1)), 0)
                for (u0, v0), (u1, v1) in zip(q, q[1:]+q[:1]):
                    p = np.array([(x0, y+u0, v0), (x1, y+u0, v0), (x1, y+u1, v1), (x0, y+u1, v1)]); g = np.cross(p[1]-p[0], p[2]-p[0]); o = p.mean(0)-[0, y, z-h/2]; o[0] = 0; ok = g@o > 0; g = g/np.linalg.norm(g)*(1 if ok else -1); E.add(p, [(0, 1, 2), (0, 2, 3)] if ok else [(0, 2, 1), (0, 3, 2)], p[:, :2]*2, np.ones((4, 3)), np.tile(g, (4, 1)), 0)
                if not lod:
                    fruit(E, (x1-sd*.004, y, z-h+.035), (sd, 0, 0), .045, [(0, .013), (.05, .013), (.95, .013), (1, 0)], 0, 0, 1., 0, 9)
            for w in (-b*.8, b*.8) if not lod else ():           # 槽底两根通长方管
                beam(K, (-1, y+w, z-h-.013), (1, y+w, z-h-.013), .024, 1)
            m = 13 if not lod else 9
            for i in range(m):
                x = -1+2*(i+.5)/m+r.uniform(-.02, .02); c = np.array([x, y+r.uniform(-.02, .02), z-.024]); face = r.uniform(0, TAU)
                for j in range(11 if not lod else 6):
                    az = face+2.4*j; out = np.array([math.cos(az), math.sin(az), 0]); hi = r.uniform(.07, .17); o = c+out*[.11, .105, 0]*r.uniform(.6, 1.15)+UP*hi; o[0] = np.clip(o[0], -.985, .985); rod(S, bow(c+out*.008, o, .02, 5), .0018, .0014, 0, lod, 4); w = r.uniform(.135, .20)*(1.3 if lod else 1); leaf(L, o, az, r.uniform(-.15, .35), w, w, 0, r.uniform(.78, 1.18), lod, r.uniform(.4, 1.), .18, r.normal(0, .2), .08, (5, 5), .40)
                sides = (sg, sg) if y else (1, -1)
                for sd in sides:
                    if r.random() < (.12 if y else .3):
                        continue
                    lip = np.array([x+r.uniform(-.05, .05), y+sd*(a+.018), z+.012]); drop = r.uniform(.05, .17); end = lip+[r.uniform(-.03, .03), sd*r.uniform(.012, .035), -drop]; q = np.r_[bow(c, lip, .035, 5), bow(lip, end, .0, 4)[1:]+np.array([0, sd*.012, 0])*np.array([[.7], [.9], [1.]])]; rod(S, q, .0016, .0013, 0, lod, 4)
                    for j in range(r.integers(2, 5) if not lod else 2):
                        t = q[-1-min(j, 2)]; g = t+np.array([r.uniform(-.03, .03), sd*r.uniform(.004, .018), -r.uniform(.012, .035)]); rod(S, [t, (t+g)/2+[0, 0, .002], g], .0011, .0011, 0, lod, 3); u = r.random()
                        ln = r.uniform(.034, .050) if u < .62 else r.uniform(.020, .030); col = lin('#c81e16') if u < .45 else lin('#d9705a') if u < .62 else lin('#c9d08a'); fruit(F, g, (r.normal(0, .1), sd*.08, -1), ln, [(0, .25*ln), (.15, .39*ln), (.35, .42*ln), (.7, .27*ln), (.93, .11*ln), (1, 0)], 0, lod, col*r.uniform(.9, 1.08), 0, 10, 24)
                        if not lod:
                            bloom(F, g+[0, 0, .0005], (0, 0, 1), ln*1.15, 1, r)
                    if r.random() < .55:
                        p = c+np.array([r.uniform(-.06, .06), sd*r.uniform(.06, .12), r.uniform(.14, .19)]); p[0] = np.clip(p[0], -.98, .98); rod(S, bow(c, p, .015, 5), .0013, .0011, 0, lod, 3); bloom(W, p, (0, sd*.6, .8), .034, 0, r)
        for x in (-.75, .75) if not lod else (0,):               # 人字腿和各层托架
            t = .035
            for sg in (1, -1):
                beam(K, (x, sg*.05, 1.255), (x, sg*.60, .0), t, 1)
                for y, z in TIERS[1:]:
                    low = z-h-.0255-t/2; at = .05+.55*(1.255-low)/1.255; beam(K, (x, sg*(at-.03), low), (x, sg*(y+b+.01), low), t, 1)
            beam(K, (x, -b-.03, 1.46-h-.0255-t/2), (x, b+.03, 1.46-h-.0255-t/2), t, 1); beam(K, (x+t, -.47, .30), (x+t, .47, .30), .025, 1)
        return pack(n, lod, {'叶': (L, [M['leaf']]), '柄': (S, [M['stem']]), '果': (F, [M['fruit'], M['cap']]), '花': (W, [M['flower']]), '基质': (G, [M['soil'], M['pipe']]), '端盖': (E, [M['trough']]), '架子': (K, [M['trough'], M['steel']])})
    return make


def soilbed():
    n = '土垄'; M = [skin('菜土', '#73523d', '#a88467', roughness=.97, bump=3., n=512)]; hose = skin('滴灌管_黑', '#16181a', '#26282a', roughness=.5, bump=.05)
    def make(lod):
        z = noise('垄', 256, 1.1); fine = noise('垄细', 256, .5); k = 41 if not lod else 5; m = 45 if not lod else 9; H0 = Soup()
        def surf(end):
            s = Soup(); v = np.linspace(-.6, .6, m); x = np.linspace(-.5, .5, k) if not end else np.linspace(0, .30, k//2+1)
            X, Y = np.meshgrid(x, v, indexing='ij'); t = np.clip((.55-np.abs(Y))/.17, 0, 1); H = .07*t*t*(3-2*t)
            if end:
                u = np.clip((.26-X)/.2, 0, 1); H = H*u*u*(3-2*u)
            ii, jj = np.floor((X+(0 if end else .5))*256).astype(int) % 256, np.floor((Y+.6)/1.2*200).astype(int) % 256; rough = (.045*z[ii, jj]+.012*fine[ii, jj])*np.clip(H/.02, .25, 1)*(1 if not lod else .4)
            if end:
                rough = rough*np.clip((.30-X)/.05, 0, 1)
            P = np.dstack([X, Y, np.maximum(H+rough, .0)+.002]); P[:, [0, -1], 2] = 0; co, tri = grid(P); N = smooth_normals(co, tri)
            if N[:, 2].mean() < 0:
                tri, N = tri[:, ::-1], -N
            s.add(co, tri, co[:, :2], np.repeat(np.clip(.86+2.2*(P[..., 2]), .8, 1.1).reshape(-1, 1), 3, 1), N, 0)
            if not end:                                          # 两根滴灌管搁在垄面上
                for q in (-.29, .29):
                    j = np.abs(v-q).argmin(); y = np.full(k, v[j]); u = P[:-1, j-1:j+2, 2].max(1); w = 4 if not lod else 1; u = np.max([np.roll(u, i) for i in range(-w, w+1)], 0); u = np.mean([np.roll(u, i) for i in range(-w, w+1)], 0); tube(H0, np.stack([x, y, np.r_[u, u[0]]+.003], 1), np.full(k, .008), 0, 6 if not lod else 3, .1)
            return s
        return [surf(False).object(f'ZB_{n}_LOD{lod}_直段', M), surf(True).object(f'ZB_{n}_LOD{lod}_端头', M), H0.object(f'ZB_{n}_LOD{lod}_滴灌管', [hose])]
    return make


MAKE = {'黄瓜架': cucumber, '番茄架': tomato, '棉花': cotton, '青菜': bokchoy, '甘蓝': cabbage, '生菜': lettuce, '紫叶生菜': purple, '油菜花_橙': rapeseed('油菜花_橙', '#f2ac42', '#e07a30', '#b9b03a'), '油菜花_黄': rapeseed('油菜花_黄', '#f5d63a', '#eab81c', '#a8b83a'), '小葱': scallion, '辣椒': pepper, '茄子': eggplant, '玉米': corn, '菜苗': seedling, '草莓架': strawberry, '土垄': soilbed}


# ---------- 存盘 ----------

def save(name):
    file, basis, trust, open_ = ITEMS[name]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; V.DRAFT = False
    sc = bpy.context.scene; sc.name = name; sc.unit_settings.system = 'METRIC'; make = MAKE[name](); row = dict(name=name, file=file, basis=basis, confidence=trust, unverified=open_, lods=[]); cols = []
    for lod in (0, 1):
        objs = make(lod); col = bpy.data.collections.new(f'NZ_{name}_LOD{lod}'); sc.collection.children.link(col); cols.append(col)
        for o in objs:
            col.objects.link(o); o['依据'], o['可信度'], o['未核实'], o['来源'] = basis, trust, open_, '自建，scripts/crops.py'
        if name == '土垄':
            objs[1].location.x = .5                            # 端头接在直段的 +X 一头
        col.asset_mark(); d = col.asset_data; d.description, d.author, d.catalog_id = f'{basis}。未核实：{open_}', '自建，scripts/crops.py', CAT
        for t in ('农作物', '农场', f'LOD{lod}'):
            d.tags.new(t)
        P = np.concatenate([np.array([v.co for v in o.data.vertices])+np.array(o.location) for o in objs]); row['lods'].append(dict(triangles=sum(len(o.data.polygons) for o in objs), size=[round(float(q), 3) for q in np.ptp(P, axis=0)], low=round(float(P[:, 2].min()), 3), objects=[o.name.replace('ZB_', 'NZ_') for o in objs]))
    bpy.data.orphans_purge(do_recursive=True)
    for group in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for q in group:
            q.name = q.name.replace('ZB_', 'NZ_')
    for sub in ('assets', 'glb'):
        (PACK/sub).mkdir(parents=True, exist_ok=True)
    for lod, col in enumerate(cols):
        bpy.ops.object.select_all(action='DESELECT')
        for o in col.objects:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(PACK/f'glb/{file}_LOD{lod}.glb'), use_selection=True, export_extras=True, export_yup=True, export_animations=False)
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.layer_collection.children[cols[1].name].exclude = True
    bpy.ops.wm.save_as_mainfile(filepath=str(PACK/f'assets/{file}.blend'), compress=True)
    print('ITEM', name, [(l['triangles'], l['size'], l['low']) for l in row['lods']], round((PACK/f'assets/{file}.blend').stat().st_size/1e6, 2), 'MB', flush=True); return row


if __name__ == '__main__':
    np.seterr(invalid='raise', divide='raise')
    path = PACK/'index.json'; rows = {r['name']: r for r in json.loads(path.read_text(encoding='utf-8'))} if path.exists() else {}
    for name in ONLY or ITEMS:
        rows[name] = save(name); path.write_text(json.dumps([rows[k] for k in ITEMS if k in rows], ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (PACK/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CAT}:农作物:农作物\n', encoding='utf-8')
