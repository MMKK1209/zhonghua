"""The 15 plants circled in references/植被 图9 to 图18, one .blend each in models/vegetation/plants.

    node scripts/vegetation_polyplant.mjs <polyplant checkout> <raw folder> 乔木_紫荆 乔木_桃 乔木_水杉 水生_睡莲
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/vegetation_extra.py -- <raw folder> [name ...]

Flowers, leaves and twigs are separate objects. Redbud and peach flower on bare twigs, so their leaves are saved hidden.
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vegetation_assets as V
from vegetation_assets import TAU, Canvas, Soup, cards, curve, grid, hexlin, material, rng, tube

G = '劳劳亭花园/照片 '
V.EVIDENCE.update({
    '乔木_紫荆': (G+'A05 花园北侧小路（图10 的 2 号）', '花色高，花种中', '像紫荆，没有近照确认；树高按照片目测；叶子没有拍到，按紫荆属生成'),
    '乔木_桃': (G+'A01、A05、A06 花园池边（图10、图11 的 3 号）', '花色高，花种中', '像桃，没有核实；高度按照片目测；叶子没有拍全'),
    '乔木_水杉': (G+'C02 亭子后面（图16 的 11 号）', '外形中，树种低', '像水杉或落羽杉一类，只看到树的上半截；树高为推定'),
    '水生_睡莲': (G+'B03 跌水池（图13 的 8 号）', '外形高，花种中', '像睡莲，没有核实；照片里种在水面下的方盆里，盆没有做'),
})
V.OWN.update({
    '观赏草_蒲苇': ('Grass_Pampas', G+'B03、C02、C04 亭子跌水旁（图13、图16、图17 的 5 号）', '外形高，草种中', '像蒲苇，没有核实；高度按旁边的石头目测'),
    '水生_风车草': ('Aquatic_UmbrellaSedge', G+'B06 花园水边（图14 的 6 号）', '外形高，草种中', '像风车草，没有核实；高度目测'),
    '灌木_白花拱枝': ('Shrub_WhiteArching', G+'A03、A05、A06、A08 花园小路边和池边（图9 至 图11 的 1 号）', '外形高，花种中', '像喷雪花或雪柳，没有核实；高度目测'),
    '灌木_连翘': ('Shrub_Forsythia', G+'A04、A15 花园池边（图12 的 4 号）', '花色高，花种中', '像连翘或金钟花，没有核实；高度目测'),
    '观赏草_芦竹': ('Grass_GiantReed', G+'B06 花园水边（图14 的 7 号）', '外形高，草种中', '像芦竹，没有核实；高度目测'),
    '灌木_八角金盘': ('Shrub_Fatsia', G+'B01、B18 亭子下面石头旁（图15 的 9 号）', '外形高，树种中', '像八角金盘，没有核实；高度目测'),
    '灌木_棕榈丛': ('Shrub_FanPalm', G+'C04 露台东侧（图17 的 10 号）', '外形中，树种低', '像棕竹或棕榈的幼株，没有核实；照片只拍到半丛'),
    '地被_宽叶1m': ('Cover_BroadLeaf', '操场 dy01 器械区步道和跑道之间（图18 的 12 号）', '颜色中，外形低', '只有模糊航拍，叶形、高度和植物种类都是推定'),
    '灌木_丝兰': ('Shrub_Yucca', '操场 dy01 跑道边（图18 的 12b 号）', '外形低，树种低', '只有模糊航拍，看得到一丛放射的尖叶；大小和种类都是推定'),
    '灌木_紫花丛': ('Shrub_PurpleFlower', G+'C04 露台东侧石头上（图17 的 13 号）', '花色高，花种低', '看不清花形和叶形，像翠芦莉一类；叶形为推定'),
    '地被_一叶兰': ('Cover_Aspidistra', G+'A06、B06 花园池边（图11、图14 的 14 号）', '外形中，花种低', '像一叶兰，没有核实；高度目测'),
})
OWN = ('灌木_白花拱枝', '灌木_连翘', '观赏草_蒲苇', '观赏草_芦竹', '水生_风车草', '灌木_八角金盘', '灌木_棕榈丛', '地被_宽叶1m', '灌木_丝兰', '灌木_紫花丛', '地被_一叶兰')
GROWN = ('乔木_紫荆', '乔木_桃', '乔木_水杉', '水生_睡莲')
UP = np.array([0, 0, 1.])


# ---------- textures ----------

def florets(name, colours, petals, count, radius, eye, wide=.95, power=.5, spread=.4, n=512, leaves=0):
    """A loose cluster of small open flowers, optionally over a few leaves."""
    r = rng(name); cv = Canvas(n)
    for i in range(leaves):
        cv.leaf(.5, .5, r.uniform(0, TAU), r.uniform(.3, .47), .13, hexlin('#7fa33f')*r.uniform(.8, 1.1), power=.7)
    for i in range(count):
        a, d = 2.4*i+r.uniform(-.3, .3), spread*math.sqrt((i+.3)/count); x, y = .5+d*math.cos(a), .5+d*math.sin(a); R = radius*r.uniform(.85, 1.12); turn = r.uniform(0, TAU)
        c = hexlin(colours[r.integers(len(colours))])
        for k in range(petals):
            cv.leaf(x, y, turn+TAU*k/petals, R, R*wide, c*r.uniform(.93, 1.06), power=power, shade=1.08)
        for k in range(5):
            cv.leaf(x, y, turn+TAU*k/5+.5, R*.3, R*.16, hexlin(eye), power=.6)
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.6)


def sprig(name, low, high, wide, pairs=4):
    """A short shoot with paired leaves, standing on the bottom edge."""
    r = rng(name); cv = Canvas(256); cv.leaf(.5, 0, math.pi/2, .8, .022, hexlin('#7a6a3c'), power=.2)
    for i in range(pairs):
        y = .06+.62*i/pairs
        for side in (-1, 1):
            f = (i+.5)/pairs; cv.leaf(.5, y, math.pi/2-side*r.uniform(.55, .95), .46*(1-.35*f), wide, (hexlin(low)*(1-f)+hexlin(high)*f)*r.uniform(.88, 1.1), power=.7)
    cv.leaf(.5, .62, math.pi/2, .36, wide, hexlin(high), power=.7)
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.55)


def umbrella(name, rays, low, high, wide):
    """Long narrow rays all round one point, seen from above."""
    r = rng(name); cv = Canvas(512)
    for i in range(rays):
        f = r.random(); cv.leaf(.5, .5, TAU*i/rays+r.uniform(-.09, .09), .49*r.uniform(.8, 1), wide*r.uniform(.85, 1.1), (hexlin(low)*(1-f)+hexlin(high)*f)*r.uniform(.9, 1.1), power=.55)
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.45)


def plume(name, colours):
    """A feathery flower head: fine hairs sweeping up and out from the stalk along V."""
    r = rng(name); cv = Canvas(512)
    for tuft in range(64):      # side sprays, longest a third of the way up, each a bundle of hairs
        y = .8*tuft/64+r.uniform(-.01, .01); side = 1 if tuft % 2 else -1; reach = (.2+.24*math.sin(math.pi*min(1, .2+y)))*r.uniform(.7, 1.1); lean = r.uniform(.45, .95)*(1-.55*y)
        for _ in range(26):
            cv.leaf(.5, y+r.uniform(0, .03), math.pi/2-side*(lean+r.normal(0, .13)), min(reach*r.uniform(.5, 1.1), (.99-y)), .007, hexlin(colours[r.integers(len(colours))])*r.uniform(.88, 1.06), power=.35, shade=1.1)
    cv.leaf(.5, 0, math.pi/2, .9, .012, hexlin('#b9a878'), power=.2)
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.8)


def blade(name, low, high, veins=22, foot=.0, tip=.35, pale=.0):
    """A strap leaf along V, midrib at U = .5. foot is the share of the length that is only a stalk."""
    n = 512; cv = Canvas(n); X, Y = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); k = np.abs(X-.5)*2
    t = np.clip((Y-foot)/(1-foot), 0, 1); w = np.clip(t/.22, 0, 1)**.6*np.clip((1-t)/tip, 0, 1)**.65; w = np.maximum(w*.97, np.where(Y < foot+.1, .11, 0))
    col = hexlin(low)*(1-Y[..., None])+hexlin(high)*Y[..., None]
    col = col*(1+.08*np.sin(k*TAU*veins/2))[..., None]*np.where(k < .05, 1.3, 1)[..., None]
    if pale:
        col = np.where(((k > .3) & (k < .3+pale))[..., None], col*1.3+[.06, .06, 0], col)
    cv.rgb[:] = np.clip(col, 0, 1); cv.a[:] = k < w; cv.nrm[..., 0] = .18*np.cos(k*TAU*veins/2)*np.sign(X-.5); cv.nrm /= np.linalg.norm(cv.nrm, axis=2)[..., None]
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.42)


def palm(name, lobes, sweep, low, high, wide, start=.0, web=0., power=.75):
    """A palmate leaf seen from above: hub at (.5, .3), lobes fanned over sweep radians. web joins the lobes near the hub."""
    cv = Canvas(512); hub = (.5, .34); r = rng(name)
    if web:
        X, Y = np.meshgrid((np.arange(512)+.5)/512-hub[0], (np.arange(512)+.5)/512-hub[1]); a = np.abs(np.arctan2(X, Y)); m = (np.hypot(X, Y) < web*(1-.25*a/math.pi)) & (a < sweep/2)
        cv.rgb[m] = hexlin(low)*.95; cv.a[m] = 1
    order = sorted(range(lobes), key=lambda i: -abs(i-(lobes-1)/2))
    for i in order:
        f = i/(lobes-1)*2-1; a = math.pi/2-f*sweep/2; L = .62*(1-.32*abs(f)**1.5)
        L = min(L, *(d for d in ((.5-.01)/max(abs(math.cos(a)), 1e-6), (.985-hub[1] if math.sin(a) > 0 else hub[1]-.01)/max(abs(math.sin(a)), 1e-6))))
        c = hexlin(low)*(1-start-.3)+hexlin(high)*(start+.3); cv.leaf(*hub, a, L, wide, c*r.uniform(.9, 1.1), power=power)
    return material(name, *cv.image('ZB_'+name), mask=True, roughness=.38)


# ---------- pieces ----------

def face_up(co, tri, N):
    back = (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*N[tri].sum(1)).sum(1) < 0
    tri = tri.copy(); tri[back] = tri[back][:, ::-1]; return tri


def strap(s, base, turn, length, width, rise, fall, mat, tint, steps=6, fold=.35, power=1.5):
    """One arching blade: rise and fall are angles in radians, fold lifts the edges into a V."""
    d = np.array([math.cos(turn), math.sin(turn), 0]); t = np.linspace(0, 1, steps); ang = rise-fall*t**power
    path = np.asarray(base)+np.r_[np.zeros((1, 3)), np.cumsum((np.cos(ang)[:-1, None]*d+np.sin(ang)[:-1, None]*UP)*length/(steps-1), 0)]
    side = np.array([-d[1], d[0], 0]); up = -np.sin(ang)[:, None]*d+np.cos(ang)[:, None]*UP; u = np.array([-1., 0, 1])
    P = path[:, None]+u[None, :, None]*width/2*side+np.abs(u)[None, :, None]*width/2*fold*up[:, None]
    P[..., 2] = np.maximum(P[..., 2], .004); co, tri = grid(P); N = np.repeat(up, 3, 0)+np.tile(u, steps)[:, None]*-.35*side+[0, 0, .35]
    s.add(co, face_up(co, tri, N), np.stack([np.tile((u+1)/2, steps), np.repeat(t, 3)], 1), np.full((len(co), 3), tint), N, mat)


def fan(s, stalk, turn, size, tip, mat, wood, r, lod, droop=.25, cup=.12):
    """A palmate leaf on its stalk. tip is how far the blade leans outwards from level, in radians."""
    stalk = np.asarray(stalk); tube(s, stalk[::1 if not lod else 2], np.linspace(.011, .006, len(stalk))[::1 if not lod else 2], wood, 4 if not lod else 3, .4)
    d = np.array([math.cos(turn), math.sin(turn), 0]); side = np.array([-d[1], d[0], 0]); out = math.cos(tip)*d-math.sin(tip)*UP; up = math.sin(tip)*d+math.cos(tip)*UP
    k = 4 if not lod else 3; a = np.linspace(-.5, .5, k); b = np.linspace(-.34, .66, k); A, B = np.meshgrid(a, b, indexing='ij'); q = np.hypot(A, B)
    P = stalk[-1]+size*(A[..., None]*side+B[..., None]*out+(cup*q-droop*q**2*1.6)[..., None]*up); P[..., 2] = np.maximum(P[..., 2], .006)
    co, tri = grid(P); N = np.tile(up, (k*k, 1))+size*.6*(A.reshape(-1, 1)*side+B.reshape(-1, 1)*out)+[0, 0, .3]
    s.add(co, face_up(co, tri, N), np.stack([A.ravel()+.5, B.ravel()+.34], 1), np.full((k*k, 3), r.uniform(.78, 1.14)), N, mat)


def shoots(s, P, T, size, r):
    """Leafy shoots standing on the twig at P, leaning out from its direction T; two skins each."""
    n = len(P); up = T+.9*outward(P, r, .5, .5); up /= np.linalg.norm(up, axis=1)[:, None]; side = np.cross(up, r.normal(size=(n, 3))); side /= np.linalg.norm(side, axis=1)[:, None]; face = np.cross(side, up); h = (size*r.uniform(.75, 1.2, n))[:, None]
    co = np.stack([P-side*h/2, P+side*h/2, P+side*h/2+up*h, P-side*h/2+up*h], 1); tint = np.repeat(r.uniform(.8, 1.15, n), 4)[:, None]*np.ones((1, 3))
    for k, f in ((1, [(0, 1, 2), (0, 2, 3)]), (-1, [(0, 2, 1), (0, 3, 2)])):
        tri = (np.array(f)[None]+4*np.arange(n)[:, None, None]).reshape(-1, 3); q = (co+k*.0008*face[:, None]).reshape(-1, 3)
        s.add(np.c_[q[:, :2], np.maximum(q[:, 2], .004)], tri, np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (n, 1)), tint, np.repeat(k*face+[0, 0, .25], 4, 0), 0)


def cane(r, height, reach, peak, foot=.12):
    """An arching twig from the ground: peak is where along it the top sits (1 = still rising at the tip)."""
    a = r.uniform(0, TAU); d = np.array([math.cos(a), math.sin(a), 0]); t = np.linspace(0, 1, 9)[:, None]; b = r.uniform(0, foot)*d
    bend = np.array([-d[1], d[0], 0])*r.normal(0, .08)
    return b+d*reach*t**1.25+bend*np.sin(math.pi*t)+UP*height*(1-((t-peak)/peak)**2)


def along(paths, r, low, step, jitter):
    """Points spaced along the twigs from share low to the tip, with the twig direction."""
    P, T = [], []
    for q in paths:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(2, int(L[-1]*(1-low)/step)); at = L[-1]*(low+(1-low)*(np.arange(n)+r.random(n))/n)
        P.append(np.stack([np.interp(at, L, q[:, i]) for i in range(3)], 1)); g = np.gradient(q, axis=0); T.append(np.stack([np.interp(at, L, g[:, i]) for i in range(3)], 1))
    P, T = np.concatenate(P), np.concatenate(T); T /= np.linalg.norm(T, axis=1)[:, None]
    P = P+r.normal(0, jitter, P.shape); P[:, 2] = np.maximum(P[:, 2], .03); return P, T


def outward(P, r, up=.6, noise=.45):
    N = np.c_[P[:, :2]*.8, np.full(len(P), up)]+r.normal(0, noise, (len(P), 3)); return N/np.linalg.norm(N, axis=1)[:, None]


def twiggy(name, lod, mats, canes, thick, flower, leaf):
    """Twigs, leaves and flowers as three objects. flower: (lowest share, step, size, jitter), leaf: (lowest share, step, size)."""
    out = []; r = rng(name); w = Soup(); k = np.linspace(0, 1, 9 if not lod else 5)
    canes = [np.stack([np.interp(k, np.linspace(0, 1, len(q)), q[:, i]) for i in range(3)], 1) for q in canes[::1 if not lod else 2]]      # far leaves sit on the far twigs
    for q in canes:
        tube(w, q, np.linspace(thick, thick*.3, len(q)), 0, 4 if not lod else 3, .3)
    out.append(w.object(f'ZB_{name}_LOD{lod}_枝', [mats[0]]))
    s = Soup(); P, T = along(canes, r, leaf[0], leaf[1]*(1 if not lod else 2), 0); shoots(s, P, T, leaf[2]*(1 if not lod else 1.5), r); out.append(s.object(f'ZB_{name}_LOD{lod}_叶', [mats[1]]))
    s = Soup(); low, step, size, jitter = flower; P, _ = along(canes, r, low, step*(1 if not lod else 1.9), jitter)
    cards(s, P, outward(P, r), size*(1 if not lod else 1.7), r, 0, .45, .16, .7, (.93, 1.08)); s.parts[-1][0][:, 2] = np.maximum(s.parts[-1][0][:, 2], .005)
    out.append(s.object(f'ZB_{name}_LOD{lod}_花', [mats[2]])); return out


# ---------- plants ----------

def own(name):
    bark = lambda: V.plain('细枝', '#5b4634', '#8a6f52', 7)
    r = rng(name+'形')
    if name == '灌木_白花拱枝':
        q = [cane(r, r.uniform(.75, 1.55), r.uniform(.45, 1.35), r.uniform(.5, .68)) for _ in range(58)]
        m = (bark(), sprig('白花枝_叶', '#6f9a34', '#b5cc5a', .12), florets('白花_花簇', ('#f4f5ee', '#ffffff', '#e9eddc'), 5, 26, .072, '#b9c46a', spread=.43))
        return [twiggy(name, k, m, q, .007, (.26, .048, .12, .016), (.12, .12, .13)) for k in (0, 1)]
    if name == '灌木_连翘':
        q = [cane(r, r.uniform(.9, 2.05), r.uniform(.15, .75), r.uniform(.9, 1.25), .2) for _ in range(34)]
        m = (bark(), sprig('连翘_叶', '#5f8a30', '#a9c650', .17, 3), florets('连翘_花簇', ('#f2c414', '#f8d42a', '#e8b40c'), 4, 7, .19, '#c98a10', wide=.42, power=.7, spread=.3))
        return [twiggy(name, k, m, q, .009, (.22, .05, .13, .012), (.04, .17, .13)) for k in (0, 1)]
    if name == '灌木_紫花丛':
        q = [cane(r, r.uniform(.5, 1.), r.uniform(.1, .5), r.uniform(.95, 1.3), .28) for _ in range(46)]
        m = (bark(), sprig('紫花丛_叶', '#3f6a30', '#86a850', .075, 5), florets('紫花_花簇', ('#9a86d4', '#ab98e2', '#8a74cc'), 5, 3, .17, '#5b4a9a', wide=.9, spread=.29))
        out = [twiggy(name, k, m, q, .006, (.42, .05, .1, .02), (.06, .062, .17)) for k in (0, 1)]; return out
    if name == '地被_宽叶1m':
        c, d = V.leaf_textures('宽叶', '#4d7a2c', '#9fbd4c', None, .4); m = (material('宽叶_叶簇', *c, mask=True, roughness=.5), material('宽叶_密叶', d[0], roughness=.7))
        return [V.leafy(name, *V.block(1, 1, .28, .09), m, k, .15, 3.1, .07, tilt=.95) for k in (0, 1)]
    if name == '观赏草_芦竹':
        m = [blade('芦竹_叶', '#54802f', '#8fb04a', 26, tip=.75, pale=.12), V.plain('芦竹秆', '#6f8a3c', '#a9b465', 5)]; out = []
        stems = [(cane(r, r.uniform(2.1, 3.5), r.uniform(.1, .75), r.uniform(1.1, 1.5), .32), r.uniform(0, TAU)) for _ in range(20)]
        for lod in (0, 1):
            s = Soup()
            for q, face in stems[::1 if not lod else 2]:
                q = q if not lod else q[::4]; tube(s, q, np.linspace(.013, .005, len(q)), 1, 5 if not lod else 3, .4); n = 17 if not lod else 9
                for i in range(n):
                    t = .1+.9*i/(n-1); p = np.array([np.interp(t, np.linspace(0, 1, len(q)), q[:, j]) for j in range(3)]); g = rng(f'{name}{face:.4f}{i*(1+lod)}'); size = math.sin(math.pi*min(1, .25+.75*t)*.86)+.18
                    strap(s, p, face+math.pi*(i % 2)+g.uniform(-.55, .55), .74*size*g.uniform(.85, 1.1), .068*(1 if not lod else 1.35), g.uniform(.95, 1.25), g.uniform(1.3, 2.3), 0, g.uniform(.82, 1.12), 6 if not lod else 4, .4, 1.6)
            out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
        return out
    if name == '水生_风车草':
        m = [umbrella('风车草_叶', 19, '#3f6f2c', '#7da848', .052), V.plain('风车草秆', '#4f7a34', '#7f9f4c', 5)]; out = []
        stems = [(cane(r, r.uniform(.75, 1.6), r.uniform(.05, .6), r.uniform(1.2, 1.7), .22), r.uniform(.46, .66), r.uniform(0, TAU), r.uniform(.1, .24)) for _ in range(34)]
        for lod in (0, 1):
            s = Soup(); k = 7 if not lod else 5
            for q, size, turn, droop in stems[::1 if not lod else 2]:
                q = q if not lod else q[::4]; tube(s, q, np.linspace(.0065, .004, len(q)), 1, 5 if not lod else 3, .4); size *= 1 if not lod else 1.15
                up = q[-1]-q[-2]; up = up/np.linalg.norm(up)*.6+[0, 0, .6]; up /= np.linalg.norm(up); x = np.cross(up, [math.cos(turn), math.sin(turn), 0]); x /= np.linalg.norm(x); y = np.cross(up, x)
                a = np.linspace(-.5, .5, k); A, B = np.meshgrid(a, a, indexing='ij'); d = np.hypot(A, B); P = q[-1]+size*(A[..., None]*x+B[..., None]*y+(.35*d-droop*6*d**2.4)[..., None]*up); P[..., 2] = np.maximum(P[..., 2], .006)
                co, tri = grid(P); N = np.tile(up, (k*k, 1))+.9*(A.reshape(-1, 1)*x+B.reshape(-1, 1)*y)+[0, 0, .2]; s.add(co, face_up(co, tri, N), np.stack([A.ravel()+.5, B.ravel()+.5], 1), np.full((k*k, 3), r.uniform(.8, 1.15)), N, 0)
            out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
        return out
    if name == '观赏草_蒲苇':
        m = [blade('蒲苇_叶', '#55753c', '#94ab62', 16, tip=.9), plume('蒲苇_穗', ('#f3ead0', '#e9dcb8', '#fbf5e4', '#ddcfa6')), V.plain('蒲苇秆', '#a99f62', '#cdc48c', 5)]; out = []
        blades = [(r.uniform(0, TAU), .2*math.sqrt(r.random()), r.uniform(.9, 1.55), r.uniform(1.05, 1.5), r.uniform(1.2, 2.5), r.uniform(.8, 1.15)) for _ in range(230)]
        heads = [(cane(r, r.uniform(1.15, 1.75), r.uniform(.12, .55), r.uniform(1.2, 1.6), .14), r.uniform(.62, .85), r.uniform(0, 3), r.uniform(.92, 1.08)) for _ in range(11)]
        for lod in (0, 1):
            s = Soup()
            for a, d, L, rise, fall, c in blades[::1 if not lod else 3]:
                strap(s, (d*math.cos(a), d*math.sin(a), 0), a+.4*math.sin(9*a), L, .02*(1 if not lod else 2.1), rise, fall, 0, c, 7 if not lod else 4, .4, 1.7)
            for q, L, spin, c in heads:
                q = q if not lod else q[::4]; tube(s, q, np.linspace(.007, .004, len(q)), 2, 4 if not lod else 3, .4); T = q[-1]-q[-2]; T /= np.linalg.norm(T); x = np.cross(T, [math.cos(spin), math.sin(spin), .1]); x /= np.linalg.norm(x); y = np.cross(T, x); lean = q[-1]*[1, 1, 0]; lean = lean/np.linalg.norm(lean)
                for i in range(4 if not lod else 2):
                    b = math.pi*i/(4 if not lod else 2); u = math.cos(b)*x+math.sin(b)*y; f = np.cross(u, T); v = np.linspace(0, 1, 5 if not lod else 3)[:, None]; mid = q[-1]-T*.06+T*L*v+lean*.16*v**2; w = .27*L/.75
                    for k in (1, -1):      # two skins, as on the far grasses
                        P = np.stack([mid-u*w, mid+u*w], 1)+k*.001*f; co, tri = grid(P); N = np.repeat(k*f[None]*.9+[0, 0, .5]+0*mid, 2, 0)+np.tile([-1., 1], len(v))[:, None]*.5*u; face = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]); tri = tri.copy(); back = face@(k*f) < 0; tri[back] = tri[back][:, ::-1]
                        s.add(co, tri, np.stack([np.tile([0, 1.], len(v)), np.repeat(v[:, 0], 2)], 1), np.full((len(co), 3), c), N, 1)
            out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
        return out
    if name == '灌木_丝兰':
        m = [blade('丝兰_叶', '#55713f', '#8ea368', 14, tip=.55)]; out = []
        for lod in (0, 1):
            s = Soup(); n = 74 if not lod else 40
            for i in range(n):
                f = i/n; strap(s, (0, 0, .03+.12*f), 2.4*i, r.uniform(.46, .6), .042*(1 if not lod else 1.3), .22+1.2*f+r.uniform(-.08, .08), r.uniform(.05, .3), 0, r.uniform(.8, 1.15), 4 if not lod else 3, .45)
            out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
        return out
    if name == '地被_一叶兰':
        m = [blade('一叶兰_叶', '#24481f', '#4f7f34', 18, foot=.16, tip=.45)]; out = []; at = [(r.uniform(0, TAU), r.uniform(.01, .24), r.uniform(.46, .72)) for _ in range(52)]
        for lod in (0, 1):
            s = Soup()
            for a, d, L in at[::1 if not lod else 2]:
                strap(s, (d*math.cos(a), d*math.sin(a), 0), a+r.uniform(-1.2, 1.2), L, .12*(1 if not lod else 1.3), r.uniform(1.1, 1.52), r.uniform(.2, 1.2), 0, r.uniform(.78, 1.18), 7 if not lod else 4, .3, 2.)
            out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
        return out
    # Two dome-shaped clumps of palmate leaves.
    fatsia = name == '灌木_八角金盘'; out = []
    m = [palm('八角金盘_叶', 8, 4.5, '#2c5530', '#6d9a58', .16, web=.2), V.plain('叶柄', '#5f7a3c', '#8d9f58', 5)] if fatsia else [palm('棕榈丛_叶', 19, 4.3, '#2f5a30', '#7fa25a', .052, web=.13, power=.45), V.plain('叶柄', '#5f7a3c', '#8d9f58', 5)]
    n, wide, high = (78, .62, .95) if fatsia else (40, .55, 1.15); leaves = []
    for i in range(n):
        f = (i+.5)/n; a = 2.4*i; d = wide*math.sqrt(f)*r.uniform(.8, 1.08); z = high*(1-.62*f**1.6)*r.uniform(.82, 1.05); leaves.append((a, d, z, f, r.uniform(.85, 1.12), r.uniform(-.2, .2)))
    for lod in (0, 1):
        s = Soup()
        for a, d, z, f, k, e in leaves[::1 if not lod else 2]:
            p = curve((.12*d*math.cos(a), .12*d*math.sin(a), .02), (d*math.cos(a), d*math.sin(a), z), (0, 0, .1), 5)
            fan(s, p, a+e, (.36 if fatsia else .56)*k*(1 if not lod else 1.2), .1+.75*f+e if fatsia else -.95+1.75*f+e, 0, 1, r, lod, .3 if fatsia else .2, .1 if fatsia else .22)
        out.append([s.object(f'ZB_{name}_LOD{lod}', m)])
    return out


def grown(name):
    meta, mats = V.polyplant_materials(name); lods = [V.polyplant(name, meta, mats, i) for i in range(len(meta['lods']))]
    if name in ('乔木_紫荆', '乔木_桃'):
        red = name == '乔木_紫荆'
        m = florets('紫荆_花簇', ('#c22a8c', '#d6409e', '#a81f78', '#e05cb0'), 5, 44, .085, '#8c1a64', wide=.8, power=.55, spread=.42) if red else florets('桃_花簇', ('#e8749c', '#f093b4', '#db5c88'), 5, 6, .17, '#a81f4e', spread=.31, leaves=3)
        for lod, objs in enumerate(lods):
            r = rng(name+'花'); wood = objs[0].data; co = np.array([v.co for v in wood.vertices]); tri = np.array([p.vertices[:] for p in wood.polygons]); edge = np.sort(np.linalg.norm(co[tri]-co[tri[:, [1, 2, 0]]], axis=2), axis=1)
            # Short edge = thin twig. Redbud also flowers on its limbs, peach only on the twigs. Each level samples its own twigs, so nothing floats.
            ok = np.flatnonzero((co[tri].mean(1)[:, 2] > (.7 if red else .4)) & (edge[:, 0] < np.quantile(edge[:, 0], .92 if red else .75))); n = (3300, 800)[lod] if red else (1250, 330)[lod]
            pick = r.choice(ok, n, p=edge[ok, 2]/edge[ok, 2].sum()); u, v = r.random(n), r.random(n); k = u+v > 1; u[k], v[k] = 1-u[k], 1-v[k]; a, b, c = (co[tri[pick, i]] for i in range(3)); P = a+(b-a)*u[:, None]+(c-a)*v[:, None]
            N = r.normal(0, 1, (n, 3))+[0, 0, .35]; N /= np.linalg.norm(N, axis=1)[:, None]; size = (.115 if red else .11)*(1 if not lod else 1.75); s = Soup()
            cards(s, P+N*size*.1, N, size, r, 0, .3, .2, .5, (.88, 1.1)); objs.append(s.object(f'ZB_{name}_LOD{lod}_花', [m]))
            objs[1].hide_viewport = objs[1].hide_render = True
    if name == '水生_睡莲':      # three plants side by side make one patch; origin on the water
        for lod, (o,) in enumerate(lods):
            me = o.data; co = np.array([v.co for v in me.vertices]); tri = np.array([p.vertices[:] for p in me.polygons]); uv = np.zeros((len(co), 2)); uv[tri.ravel()] = np.array([q.uv for q in me.uv_layers.active.data]); nr = np.zeros((len(co), 3)); nr[tri.ravel()] = np.array([q.vector for q in me.corner_normals]); col = np.array([c.color[:3] for c in me.color_attributes['Color'].data]); s = Soup()
            for x, y, turn, k, up in ((-.3, -.12, 0., 1.5, 0), (.34, -.2, 2.2, 1.3, .006), (.06, .36, 4.1, 1.42, .012)):
                R = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1.]]); s.add(co@R.T*[k, k, k*.85]+[x, y, up], tri, uv, col*(.92+.08*k), nr@R.T, 0)
            key = o.name; bpy.data.objects.remove(o); lods[lod] = [s.object(key, [mats['foliage']])]
    if len(lods) == 1:
        lods.append(V.billboard(name, lods[0]))
    return lods, f"PolyPlant {V.RECIPES['commit'][:7]}，{meta['latin']}，MIT"+('；花自建' if name in ('乔木_紫荆', '乔木_桃') else '')


if __name__ == '__main__':
    only = V.ARGS[1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene; sc.name = '植被资产'; V.gpu(sc); assets = bpy.data.collections.new('资产'); sc.collection.children.link(assets); made = {}
    for name in only or (*GROWN, *OWN):
        if name in GROWN:
            lods, origin = grown(name); made[name] = (V.RECIPES['plants'][name]['file'], lods, *V.EVIDENCE[name], origin)
        else:
            file, *ev = V.OWN[name]; made[name] = (file, own(name), *ev, '自建，scripts/vegetation_extra.py')
    V.publish(V.register(made, assets))
