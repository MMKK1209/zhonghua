"""Build the first 57 plants: one .blend per plant in models/vegetation/plants, plus GLBs. The other 15 are in vegetation_extra.py.

    node scripts/vegetation_polyplant.mjs <polyplant checkout> <raw folder>
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/vegetation_assets.py -- <raw folder> [draft] [name ...]

Everything is rebuilt in memory; with names given only those plants are written.

Trees and ornamental grasses are PolyPlant meshes read from the raw folder.
Hedges, clipped shrubs, ground covers, the cloud pine and the lawn are made here: a dark shell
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
    '地被_红叶1m': ('Cover_Red', '560B 连桥下道路左侧紫红色矮灌木、dy01 器械区', '颜色中，树种低', '像红花檵木，没有核实；高度 0.4 m 为推定'),
    '地被_黄花1m': ('Cover_YellowFlower', '原按 jx34、cc12、xhs_07 做；放大后 jx34 改用大吴风草，后两处更像金黄色叶子', '低', '现在没有照片能对上这一项，摆放前要先核实'),
    '灌木_红叶丛': ('Shrub_Red', 'dy01、dy04、dy10 器械区和步道边红褐色灌木', '颜色中，外形低', '只有航拍，叶形看不清'),
    '绿篱_高篱1m': ('Hedge_Tall', 'cc06 器械区后面、dy04 围栏边的高绿篱', '外形中，树种低', '高 1.4 m 按照片里的人目测'),
    '灌木_月季红花': ('Shrub_RedRose', 'cc04 31.05 平台边（2025-11）、xhs_07 步道边', '花色高，品种中', '像月季，没有核实'),
    '灌木_芭蕉': ('Shrub_Banana', 'stream_40 STREAM 北花园草地', '外形高，品种中', '2022 年照片，现在还在不在没有核实'),
    '爬藤_墙面': ('Climber_Wall', 'dy02 行政楼墙角藤蔓', '外形低，品种低', '像爬山虎或凌霄，只有航拍'),
    '垂枝_花槽1m': ('Trailing_Planter', 'ex01、ex02 食堂外墙花槽', '外形中，品种低', '像云南黄馨，没有核实'),
    '盆栽_圆盆': ('Potted_Round', 'dy02 行政楼南墙根一排盆栽', '外形低', '只有航拍，盆的样式和植物看不清'),
    '屋顶_佛甲草1m': ('Roof_Sedum', '2022 年航拍（微信图片 90）教学楼、行政楼屋面', '颜色中', '像佛甲草，没有核实'),
    '配件_树撑四脚': ('Stake_Four', '560B 连桥下道路、ex08 食堂西北角', '外形高', '高度和杆径为目测'),
    '配件_树撑三脚': ('Stake_Three', 'jx02 南院', '外形中', '高度和杆径为目测'),
    '地被_大吴风草1m': ('Cover_Farfugium', 'jx34、jx20 南院水池边圆叶高花茎的黄花（2024-12）', '外形中，花种中', '像大吴风草，没有近照确认'),
    '地被_金叶1m': ('Cover_GoldLeaf', 'cc12 训练馆西侧台阶旁矮墙上（2026-05）、xhs_07 步道边（2025-05）', '外形中，树种低', '像金森女贞一类的金叶灌木，没有核实；高度 0.45 m 为推定'),
    '地被_窄叶常绿1m': ('Cover_NarrowLeaf', 'stream_40 STREAM 北花园石板路边（2022）', '外形中，树种低', '2022 年照片，现在还在不在没有核实；高度约 0.6 m 为推定'),
    '地被_草花1m': ('Cover_Bedding', 'IMG_7453 校门景石前紫、粉色花坛（日期未查）', '颜色中，花种低', '时令草花，可能已经换过；花种和高度没有核实'),
    '草坪_长草1m': ('Lawn_Long_1m', 'jx34 南院水池边（2024-12）、xhs_07 步道左侧（2025-05）没修剪的草', '外形中', '草种没有核实；草高 7–13 cm 为目测'),
    '草坪_半黄1m': ('Lawn_Yellowing_1m', 'dy01、dy02、dy04 器械区和跑道西侧草地（2024-12）', '颜色中', '只有航拍，黄绿比例为目测'),
    '草坪_稀疏1m': ('Lawn_Worn_1m', 'xhs_07 操场西南树下（2025-05）、stream_40 北花园（2022）露土的草地', '外形中', '露土的位置和大小为推定；和普通草坪混铺'),
    '草坪_落叶1m': ('Lawn_Leaves_1m', 'jx34、jx20 南院草坪上的零星落叶（2024-12）', '外形中', '落叶数量为目测；和普通草坪混铺'),
    '草坪_厚落叶1m': ('Lawn_Litter_1m', 'dy02、dy04 器械区和步道边树下的落叶层（2024-12）', '颜色中，外形低', '只有航拍，叶形和厚度为推定'),
    '草坪_圆叶1m': ('Lawn_Broadleaf_1m', 'jx03 国际部院子汀步两侧的矮草皮（2026-11）', '颜色中，草种低', '像马蹄金或白三叶，没有近照确认'),
    '配件_树干绑带': ('Trunk_Wrap', '560B、ex08、stream_40 树干上的蓝绿色绑带', '外形高', '上下半径 0.118 和 0.145 m，按香樟做，套别的树要缩放'),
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
    '乔木_银杏': ('ex08 食堂西北角、xhs_07 步道左上角：叶子成簇、主干笔直', '外形高，树种中', '叶形像银杏，没有近照确认'),
    '乔木_香樟': ('560B 连桥下道路两侧常绿树', '外形中，树种中', '像香樟，没有近照确认'),
    '乔木_操场绿荫树': ('xhs_07 操场西南步道（2025-05）', '外形中，树种低', '按榉树生成，树种没有核实'),
    '乔木_操场绿荫树秋色': ('dy01、dy04（2024-12）、cc08、cc09（2026-11）操场西侧', '颜色中，树种低', '和操场绿荫树是否同一种没有核实'),
    '灌木_大叶丛': ('xhs_07 步道左下角大叶灌木', '外形中，树种低', '树种没有核实'),
    '乔木_银杏秋色': ('食堂西北角（2026-11-26 学校视频，标注_食堂_图8）', '外形高，树种高', '和绿叶版同一棵树的形状，照片里树顶叶子更少'),
    '乔木_乌桕红叶': ('jx03 国际部院子（2026-11）', '外形中，树种中', '按乌桕生成，没有近照确认；树高按楼层目测'),
    '乔木_枇杷': ('jx03 国际部院子左侧（2026-11）', '外形中，树种中', '按枇杷生成，没有近照确认；树高目测'),
    '乔木_黄果树': ('jx03 国际部院子右侧结黄果的小树（2026-11）', '果色高，树种低', '按木瓜海棠生成，也可能是柑橘或其他果树'),
    '乔木_垂柳': ('stream_40 STREAM 北花园（2022）', '外形中，树种中', '2022 年照片，现在还在不在没有核实；照片里刚种下，枝叶更少'),
    '乔木_紫薇': ('youfang64 教学楼南院、youfang38 教学楼西侧路边（2022）', '枝形中，树种低', '2022 年照片，现在还在不在没有核实；没有拍到花，所以不带花'),
    '灌木_杜鹃': ('560B 连桥下道路左侧粉红花矮灌木（胶片，2025-05 扫描）', '花色高，花种中', '像杜鹃，没有近照确认；花比照片多，不开花时换绿色地被'),
    '灌木_苏铁': ('560B 连桥后面平台上（胶片，2025-05 扫描）', '外形高，树种中', '只在远处看到一棵，高度按栏杆目测'),
    '灌木_散枝丛': ('ex08 食堂西北角银杏下面（2022）', '枝形中，树种低', '2022 年照片，现在还在不在没有核实；像刚种下的丛生灌木'),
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


def rose_texture():
    r = rng('月季'); cv = Canvas(256 if DRAFT else 512)
    for i in (1, 2, 3, 4, 5, 0):
        a, d = 1.257*i+.3, .28*(i > 0); cx, cy, R = .5+d*math.cos(a), .5+d*math.sin(a), r.uniform(.17, .21)
        for ring, (count, size) in enumerate(((6, 1.), (6, .74), (5, .5), (4, .3))):
            turn = r.uniform(0, TAU); c = hexlin('#a3121f')*(1-ring/3)+hexlin('#dc2a34')*(ring/3) if ring < 3 else hexlin('#8a0f1a')
            for k in range(count):
                cv.leaf(cx, cy, turn+TAU*k/count, R*size, R*size*1.05, c*r.uniform(.9, 1.1), power=.45, shade=1.05)
    return cv.image('ZB_月季_花簇')


def ivy_texture():
    """Overlapping three-lobed leaves hanging down, some turned orange."""
    r = rng('藤叶'); cv = Canvas(256 if DRAFT else 512)
    for i in range(11):
        a = 2.4*i; x, y = .5+.3*math.sqrt(i/11)*math.cos(a), .62+.3*math.sqrt(i/11)*math.sin(a); size = r.uniform(.24, .32); down = -math.pi/2+r.uniform(-.35, .35)
        c = hexlin(['#4f6f2c', '#6b8436', '#8a8a34', '#c98a2e', '#c4682a'][r.integers(5)])
        for da, k in ((-.85, .72), (.85, .72), (0, 1)):
            cv.leaf(x, y, down+da, size*k, size*.62*k, c*r.uniform(.92, 1.08), power=.6, shade=.95+.012*i)
    return cv.image('ZB_藤叶_叶簇')


def banana_texture():
    """A blade along V, stalk end at V = 0, midrib at U = 0.5, with fine side veins and a few tears."""
    r = rng('芭蕉'); n = 256 if DRAFT else 512; cv = Canvas(n)
    X, Y = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); k = np.abs(X-.5)*2
    edge = np.clip(np.minimum((Y/.07)**.5, ((1-Y)/.16)**.5), 0, 1)*.97; vein = Y-.12*k
    col = hexlin('#4f8a34')*(1-Y[..., None]*.35)+hexlin('#8fb84a')*Y[..., None]*.35
    col = col*(1+.09*np.sin(vein*TAU*46))[..., None]*np.where(k < .035, 1.45, 1)[..., None]
    cv.a[:] = k < edge
    for y in r.uniform(.2, .92, 9):
        side = r.choice([-1, 1]); cv.a[(np.sign(X-.5) == side) & (np.abs(vein-y) < .006*(k-.35)/.65) & (k > .35)] = 0
    cv.rgb[:] = np.clip(col, 0, 1); cv.nrm[..., 1] = .22*np.cos(vein*TAU*46); cv.nrm /= np.linalg.norm(cv.nrm, axis=2)[..., None]
    return cv.image('ZB_芭蕉_叶')


def flower_texture():
    r = rng('黄花'); cv = Canvas(256 if DRAFT else 512)
    for i in range(9):
        a, d = 2.4*i, .34*math.sqrt((i+.3)/9); cx, cy, R = .5+d*math.cos(a), .5+d*math.sin(a), r.uniform(.1, .13); turn = r.uniform(0, TAU)
        c = hexlin(['#f2c318', '#e8b010', '#f7d640'][r.integers(3)])
        for k in range(8):
            cv.leaf(cx, cy, turn+TAU*k/8, R, R*.6, c*r.uniform(.92, 1.05), power=.6, shade=1.05)
        for k in range(8):
            cv.leaf(cx, cy, turn+TAU*k/8+.4, R*.3, R*.2, hexlin('#a86a10'), power=.6)
    return cv.image('ZB_黄花_花簇')


def bedding_texture():
    r = rng('草花'); cv = Canvas(256 if DRAFT else 512)
    for i in range(12):
        a, d = 2.4*i, .37*math.sqrt((i+.3)/12); cx, cy, R = .5+d*math.cos(a), .5+d*math.sin(a), r.uniform(.1, .125); turn = r.uniform(0, TAU)
        c = hexlin(['#5a3aa8', '#6b46bd', '#4a3596', '#7a52c4', '#c43a92'][r.integers(5)])
        for k in range(5):
            cv.leaf(cx, cy, turn+TAU*k/5, R, R*1.05, c*r.uniform(.92, 1.08), power=.5, shade=1.05)
        for k in range(5):
            cv.leaf(cx, cy, turn+TAU*k/5+.5, R*.26, R*.2, hexlin('#e8d27a'), power=.6)
    return cv.image('ZB_草花_花簇')


def round_leaf_texture():
    """One glossy kidney leaf, the stalk notch at the bottom, with veins fanning from it."""
    n = 256; cv = Canvas(n); X, Y = np.meshgrid((np.arange(n)+.5)/n-.5, (np.arange(n)+.5)/n-.42)
    a, d = np.arctan2(X, Y), np.hypot(X, Y); vein = np.cos(a*7); notch = np.clip((np.abs(a)-2.35)/.79, 0, 1)
    cv.a[:] = d < (.43+.012*np.cos(a*18))*(1-.72*notch**1.5)
    col = hexlin('#2f5a2a')*(1-d[..., None])+hexlin('#5f8f45')*d[..., None]*1.3
    cv.rgb[:] = np.clip(np.where((vein > .985)[..., None], col*1.35, col), 0, 1)
    cv.nrm[..., 0], cv.nrm[..., 1] = .5*X-.12*np.sin(a*7)*np.cos(a), .5*Y; cv.nrm /= np.linalg.norm(cv.nrm, axis=2)[..., None]
    return cv.image('ZB_大吴风草_叶')


def shoot_texture():
    """An upright twig from the bottom edge with pairs of golden leaves."""
    r = rng('金叶枝'); cv = Canvas(256)
    for x, top in ((.5, .97), (.24, .74), (.77, .82)):
        cv.leaf(x, 0, math.pi/2, top*.95, .02, hexlin('#8a7a2a'), power=.2)
        for y in np.arange(.06, top-.12, .085):
            for side in (-1, 1):
                c = hexlin('#8f8a1c')*(1-y)+hexlin('#e6c21c')*y
                cv.leaf(x, y, math.pi/2-side*r.uniform(.5, .85), r.uniform(.15, .2)*(1.1-.35*y), .065, c*r.uniform(.9, 1.08), power=.7)
        cv.leaf(x, top-.16, math.pi/2, .16, .06, hexlin('#ecca2a'), power=.7)
    return cv.image('ZB_金叶_枝')


def spray_texture():
    """One hanging twig, root at V = 0, with pairs of small three-part leaves; it repeats along V."""
    r = rng('垂枝'); n = 256 if DRAFT else 512; cv = Canvas(n, True)
    for i in range(6):
        y = (i+.5)/6
        for s in (-1, 1):
            for da, L in ((-.55, .2), (.55, .2), (0, .34)):
                c = hexlin(['#4f7a2c', '#5f8c36', '#77a044'][r.integers(3)])
                cv.leaf(.5+s*.012, y+.03, math.pi/2-s*(.95+da+r.uniform(-.12, .12)), L*1.2*r.uniform(.85, 1.1), .062, c*r.uniform(.85, 1.1), power=.6)
        cv.leaf(.5, y-.12, math.pi/2, .3, .035, hexlin('#5d7a34'), power=.15)
    return cv.image('ZB_垂枝_枝叶')


def lawn_textures(key='草坪', base='#3f4d22', greens=('#5f7a30', '#6f8a3a', '#7d9444', '#8f9350', '#56702c'), blades=('#5f7a30', '#7d9444', '#8f9a50')):
    r = rng(key); n = 512 if DRAFT else 1024
    cv = Canvas(n, True); cv.rgb[:] = hexlin(base); cv.a[:] = 1
    for i in range(9000 if DRAFT else 20000):
        c = hexlin(greens[r.integers(5)])
        cv.leaf(r.random(), r.random(), r.uniform(0, TAU), r.uniform(.02, .045), .004, c*r.uniform(.8, 1.1), power=.4)
    tuft = Canvas(256)
    for i in range(34):
        c = hexlin(blades[r.integers(3)])
        tuft.leaf(.5+r.uniform(-.38, .38), 0, math.pi/2+r.uniform(-.35, .35), r.uniform(.5, .97), .045, c, power=.45)
    return cv.image(f'ZB_{key}_地面', False), tuft.image(f'ZB_{key}_草叶')


LITTER = ('#c98a2a', '#d9a83a', '#a8652c', '#8a5a34', '#b5742e')
BARE = ((-.14, .12, .25, .17), (.2, -.17, .17, .12), (-.2, -.27, .1, .08))      # x, y and half sizes of worn spots, clear of the tile edge


def worn(x, y):
    """Above 0 inside a bare spot, with a ragged outline."""
    return np.max([1-np.hypot((x-a)/w, (y-b)/h)+.16*np.sin(23*x+7*b)*np.sin(19*y+5*a)+.1*np.sin(61*x)*np.sin(53*y) for a, b, w, h in BARE], 0)


def turf_ground(key, base, greens, yellow=None, bare=False, litter=0, clover=0):
    """A tiling square metre at 512 px. Edges stay plain grass, so tiles can be turned and mixed."""
    r = rng(key); n = 512; cv = Canvas(n, True); cv.rgb[:] = hexlin(base); cv.a[:] = 1; k = .5 if DRAFT else 1
    for i in range(int(15000*k) if not clover else 0):
        x, y = r.random(2); pal = greens
        if yellow and .5+.3*math.sin(TAU*(x+.6*math.sin(TAU*y)/TAU))*math.cos(TAU*(2*y+.1))+.2*math.sin(TAU*(3*x+y)) > r.random()*1.15:
            pal = yellow
        cv.leaf(x, y, r.uniform(0, TAU), r.uniform(.02, .045), .005, hexlin(pal[r.integers(len(pal))])*r.uniform(.8, 1.1), power=.4)
    if bare:
        X, Y = np.meshgrid((np.arange(n)+.5)/n-.5, (np.arange(n)+.5)/n-.5); f = np.fft.fftfreq(n)*n; z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n)))/(8+np.hypot(f[None], f[:, None]))).real; z = z/np.abs(z).max()
        fine = r.normal(size=(n, n)); fine = (fine+np.roll(fine, 1, 0)+np.roll(fine, 1, 1)+np.roll(fine, 2, 0))/2
        m = np.clip(worn(X, Y)*2.2+1.5*z*(worn(X, Y) > -.7)+.28*fine-.1, 0, 1)[..., None]*.9; cv.rgb = cv.rgb*(1-m)+m*np.clip(hexlin('#7f6a44')*(1+.5*z[..., None]+.12*fine[..., None]), 0, 1)
        for i in range(int(2600*k)):
            x, y = r.random(2); cv.leaf(x, y, r.uniform(0, TAU), r.uniform(.02, .05), .005, hexlin(('#8f8350', '#a39460', '#6f7a3a')[r.integers(3)])*r.uniform(.8, 1.1), power=.4)
    for i in range(int(clover*k)):
        x, y = r.random(2); a = r.uniform(0, TAU); c = hexlin(greens[r.integers(len(greens))])*r.uniform(.8, 1.12)*(.55+.45*i/(clover*k)); L = r.uniform(.013, .02)
        for j in range(3):
            cv.leaf(x, y, a+TAU*j/3, L, L*1.05, c, power=.5)
    for i in range(litter):
        x, y = r.random(2); a = r.uniform(0, TAU); L = r.uniform(.035, .062); c = hexlin(LITTER[r.integers(5)])*r.uniform(.75, 1.08)
        cv.leaf(x+.006, y-.006, a, L*1.05, L*.6, hexlin(base)*.5, power=.7); cv.leaf(x, y, a, L, L*.55, c, power=.7)
    return cv.image(f'ZB_{key}_地面', False)[0]


def tuft_texture(key, blades, count=34, wide=.045):
    r = rng(key+'叶'); cv = Canvas(256)
    for i in range(count):
        cv.leaf(.5+r.uniform(-.4, .4), 0, math.pi/2+r.uniform(-.4, .4), r.uniform(.5, .97), wide, hexlin(blades[r.integers(len(blades))])*r.uniform(.88, 1.1), power=.45)
    return cv.image(f'ZB_{key}_草叶')


def single_leaf_texture():
    """One dry leaf in pale tan; the mesh colours make it yellow, orange or brown."""
    cv = Canvas(128); cv.leaf(.5, .02, math.pi/2, .96, .56, hexlin('#efe6d2'), power=.7); return cv.image('ZB_落叶_叶')


def clover_texture():
    r = rng('圆叶'); cv = Canvas(256)
    for i in range(9):
        a, d = 2.4*i, .33*math.sqrt((i+.4)/9); x, y, t = .5+d*math.cos(a), .5+d*math.sin(a), r.uniform(0, TAU); c = hexlin(('#4f8a2e', '#64a038', '#78b444')[r.integers(3)])*r.uniform(.8, 1.08)
        for j in range(3):
            cv.leaf(x, y, t+TAU*j/3, .145, .15, c, power=.5)
    return cv.image('ZB_圆叶_叶簇')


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


def plain(key, a, b, along):
    """A 128 px tile between two colours: streaks along V for wood, bands across it for the trunk wrap."""
    r = rng(key); n = 128; f = np.fft.fftfreq(n)
    k = np.hypot(f[None]*(1 if along else .2), f[:, None]*max(along, 1)); k[0, 0] = 1
    z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n)))/(k+.02)).real; z = (z-z.min())/np.ptp(z)
    if key == '绑带':
        z = .5*z+.5*(.5+.5*np.sin(TAU*8*np.arange(n)/n))[:, None]
    px = hexlin(a)*(1-z[..., None])+hexlin(b)*z[..., None]
    return material(key, make_image(f'ZB_{key}', np.dstack([px, np.ones((n, n))])), roughness=.85)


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


def cards(soup, P, N, size, r, mat, tilt=.5, lift=.12, soft=.75, tint=(.72, 1.18), hang=False):
    """Cupped four-triangle rosettes lying over the surface."""
    n = len(P); A = N+r.normal(0, tilt, (n, 3)); A /= np.linalg.norm(A, axis=1)[:, None]
    A += N*np.maximum(.45-(A*N).sum(1), 0)[:, None]; A /= np.linalg.norm(A, axis=1)[:, None]      # no leaf faces inwards
    T = np.cross(np.array([0, 0, 1.])+r.normal(0, .15, (n, 3)), A) if hang else np.cross(A, r.normal(size=(n, 3))); T /= np.linalg.norm(T, axis=1)[:, None]; B = np.cross(A, T)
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
        if m['kind'] == 'wood' and 'woodFrom' in RECIPES['plants'][name]:
            out['wood'] = bpy.data.materials[f"ZB_{RECIPES['plants'][name]['woodFrom']}_枝干"]; continue
        maps = {k: read_image(RAW/f"{name}_{m['kind']}_{k}.png", k == 'albedo') for k in m['maps'] if k != 'orm' or not RECIPES['plants'][name].get('smallMaps')}
        if name == '乔木_粉花树' and m['kind'] == 'foliage':      # jx04: flowers on bare twigs
            maps = dict(zip(('albedo', 'normal'), blossom_texture()))
        out[m['kind']] = material(f"{name}_{'枝干' if m['kind'] == 'wood' else '叶'}", maps['albedo'], maps.get('normal'), maps.get('orm'), m['kind'] == 'foliage', .7 if not RECIPES['plants'][name].get('smallMaps') else .85 if m['kind'] == 'wood' else .55)
    return meta, out


def polyplant(name, meta, mats, lod):
    info = meta['lods'][lod]; data = np.fromfile(RAW/info['file'], np.uint8); objs = []
    for g in info['groups']:
        get = lambda k, w, t=np.float32: np.frombuffer(data, t, g[k][1], g[k][0]).reshape(-1, w)
        turn = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
        uv = get('uvs', 2).astype(float); uv[:, 1] = 1-uv[:, 1]
        co, nr, tri = turn(get('positions', 3)), turn(get('normals', 3)), get('indices', 3, np.uint32).astype(int)
        if g['kind'] == 'foliage' or RECIPES['plants'][name].keys() & {'woodFrom', 'extra'}:          # a leaf or thin far twig wound against its normal would render black
            back = (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*nr[tri].sum(1)).sum(1) < 0
            tri[back] = tri[back][:, ::-1]
        if g['kind'] == 'foliage' and 'flowers' in RECIPES['plants'][name]:      # flowers use the lower half of the atlas: turn most back into leaves
            leaf = np.arange(len(co))
            while True:
                low = leaf.copy(); np.minimum.at(low, tri.ravel(), np.repeat(leaf[tri].min(1), 3)); low = low[low]
                if (low == leaf).all():
                    break
                leaf = low
            green = rng(name).random(len(co))[leaf] > RECIPES['plants'][name]['flowers']; uv = uv.copy(); uv[(uv[:, 1] < .5) & green, 1] += .5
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
    out['地被_红叶1m'] = [leafy('地被_红叶1m', *block(1, 1, .4), M['红叶'], k, .1, 2.6, tilt=.6) for k in (0, 1)]
    out['地被_黄花1m'] = [leafy('地被_黄花1m', *block(1, 1, .32), M['黄绿'], k, .12, 2.2, tilt=.6, extra=flowers(M, '黄花位置', (95, 45)[k], .33, .5)) for k in (0, 1)]
    out['灌木_红叶丛'] = [leafy('灌木_红叶丛', *ball((.55, .5, .5), (0, 0, .42), low=-.8, bump=.14, seed='红叶丛'), M['红叶'], k, .12, 2.6, .1, tilt=.8) for k in (0, 1)]
    out['绿篱_高篱1m'] = [leafy('绿篱_高篱1m', *hedge('straight', .9, 1.4), M['深绿'], k, .16, 2.6, .09, tilt=.75) for k in (0, 1)]
    out['灌木_芭蕉'] = [banana(M, k) for k in (0, 1)]
    out['灌木_月季红花'] = [rose(M, k) for k in (0, 1)]
    out['爬藤_墙面'] = [climber(M, k) for k in (0, 1)]
    out['垂枝_花槽1m'] = [trailing(M, k) for k in (0, 1)]
    out['盆栽_圆盆'] = [potted(M, k) for k in (0, 1)]
    out['屋顶_佛甲草1m'] = [lawn(M, k, '屋顶_佛甲草1m', ('佛甲草叶', '佛甲草地')) for k in (0, 1)]
    out['地被_大吴风草1m'] = [leopard_plant(M, k) for k in (0, 1)]
    out['地被_金叶1m'] = [leafy('地被_金叶1m', *block(1, 1, .3), M['金叶'], k, .11, 2.2, tilt=.7, extra=tips_over(M, '金叶枝', '金叶枝位', (210, 90)[k], .28, .2, (.17, .24)[k])) for k in (0, 1)]
    out['地被_窄叶常绿1m'] = [leafy('地被_窄叶常绿1m', *block(1, 1, .46, .12), M['窄叶'], k, .2, 3.4, .1, tilt=.9, extra=whorls(M, k)) for k in (0, 1)]
    out['地被_草花1m'] = [leafy('地被_草花1m', *block(1, 1, .14, .05), M['绿篱'], k, .1, 1.8, .03, .02, tilt=.6, extra=flowers(M, '草花位置', (210, 100)[k], .17, .53, '草花', (.15, .2)[k])) for k in (0, 1)]
    for name, key, more in (('草坪_长草1m', '长草', dict(n=480, wide=(.08, .13), high=(.07, .13), sway=.02)), ('草坪_半黄1m', '半黄', {}),
                            ('草坪_稀疏1m', '稀疏', dict(bare=True)), ('草坪_落叶1m', '零星落叶', dict(extra=litter(M, 26, .045))),
                            ('草坪_厚落叶1m', '厚落叶', dict(n=60, extra=litter(M, 230, .035))), ('草坪_圆叶1m', '圆叶皮', dict(n=20, high=(.02, .035), extra=clover(M)))):
        out[name] = [lawn(M, k, name, (key+'叶', key+'地'), reach=.5, **more) for k in (0, 1)]
    for name in ('配件_树撑四脚', '配件_树撑三脚', '配件_树干绑带'):
        out[name] = [stake(M, name, k) for k in (0, 1)]
    return out


def whorls(M, lod):
    """Narrow-leaved shoot tips standing a little above the mass, so its outline is broken."""
    def put(s):
        r = rng('窄叶枝梢'); n = 60 if not lod else 26; P = np.c_[r.uniform(-.46, .46, (n, 2)), r.uniform(.44, .58, n)]
        N = np.c_[r.normal(0, .45, (n, 2)), np.ones(n)]; N /= np.linalg.norm(N, axis=1)[:, None]
        for lift in (.45, -.1):
            cards(s, P, N, .2 if not lod else .28, r, 0, .15, lift, .5)
    put.mat = M['枝干']
    return put


def flowers(M, seed, n, top, half, key='黄花', size=.13):
    """Flower clusters laid over the top of a 1 m tile."""
    def put(s):
        r = rng(seed); P = np.c_[r.uniform(-half, half, (n, 2)), top+r.uniform(-.02, .05, n)]
        cards(s, P, np.tile([0, 0, 1.], (n, 1)), size, r, 2, .35, .1, .8, (.9, 1.08))
    put.mat = M[key]
    return put


def uprights(s, P, h, w, r, mat):
    """Standing twig cards rooted at P, two skins each like the grass."""
    n = len(P); a = r.uniform(0, math.pi, n); d = np.stack([np.cos(a), np.sin(a), 0*a], 1); f = np.stack([d[:, 1], -d[:, 0], 0*a], 1)
    size = r.uniform(.75, 1.15, n)[:, None]; lean = np.c_[r.normal(0, .12, (n, 2))*h, np.full(n, h)]*size
    co = np.stack([P-d*w*size/2, P+d*w*size/2, P+d*w*size/2+lean, P-d*w*size/2+lean], 1); tint = np.repeat(r.uniform(.85, 1.12, n), 4)[:, None]*np.ones((1, 3))
    for side, face in ((1, [(0, 1, 2), (0, 2, 3)]), (-1, [(0, 2, 1), (0, 3, 2)])):
        tri = (np.array(face)[None]+4*np.arange(n)[:, None, None]).reshape(-1, 3)
        s.add((co+side*.001*f[:, None]).reshape(-1, 3), tri, np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (n, 1)), tint, np.repeat(side*f*.6+[0, 0, .8], 4, 0), mat)


def leopard_plant(M, lod):
    """Round leaves in a low mass, daisies on bare stalks above them."""
    name = '地被_大吴风草1m'

    def extra(s):
        r = rng('大吴风草花茎'); n = 26 if not lod else 13; tips = np.c_[r.uniform(-.46, .46, (n, 2)), r.uniform(.42, .62, n)]
        for x, y, z in tips:
            tube(s, [(x*.92, y*.92, .1), (x*.97, y*.97, z*.6), (x, y, z)], [.005, .004, .003], 2, 3)
        for k in range(3 if not lod else 2):
            N = np.c_[r.normal(0, .5, (n, 2)), np.full(n, .8)]; N /= np.linalg.norm(N, axis=1)[:, None]
            cards(s, tips+r.normal(0, .028, (n, 3)), N, .13 if not lod else .17, r, 3, .2, .15, .7, (.94, 1.08))
    extra.mat = M['芭蕉秆']
    out = leafy(name, *block(1, 1, .24), (M['圆叶'], M['深绿'][1]), lod, .15, 2.4, .06, tilt=.4, extra=extra)
    out[0].data.materials.append(M['黄花']); return out


def tips_over(M, key, seed, n, z, h, w):
    """Standing shoots over the top of a 1 m tile."""
    def put(s):
        r = rng(seed); uprights(s, np.c_[r.uniform(-.47, .47, (n, 2)), z+r.uniform(-.05, .02, n)], h, w, r, 2)
    put.mat = M[key]
    return put


def fruits(name, leaves, n, mat, lod):
    """Small fruit just under outer leaves, at the same places in both levels."""
    r = rng(name+'果'); co = np.array([v.co for v in leaves.data.vertices]); mid = co.mean(0); d = np.linalg.norm((co-mid)/np.ptp(co, axis=0), axis=1)
    P = co[(d > np.quantile(d, .5)) & (co[:, 2] < np.quantile(co[:, 2], .85))]; s = Soup(); done = []
    while len(done) < n:
        p = P[r.integers(len(P))]
        if all(np.linalg.norm(p-q) > .3 for q in done):
            done.append(p); k = r.uniform(.036, .048); t, m = ball((k, k, k*1.15), p-[0, 0, .06], 8 if not lod else 5, 6 if not lod else 4, bump=.03, seed=f'果{len(done)}')
            s.add(t, m, np.c_[t[:, 0]*6, t[:, 2]*6], np.full((len(t), 3), r.uniform(.85, 1.1)), smooth_normals(t, m), 0)
    return s.object(f'ZB_{name}_LOD{lod}_果', [mat])


def trailing(M, lod):
    """Twigs that rise from a planter lip and hang over it. X runs along the wall, the wall face is Y = 0, -Y is outside."""
    name = '垂枝_花槽1m'; r = rng(name); s = Soup()
    for i in range(76 if not lod else 24):
        x = r.uniform(-.5, .5); hang = r.uniform(.12, 1.)**1.5 if i % 3 else r.uniform(-.1, .1); out = r.uniform(.06, .42); rise = r.uniform(.06, .36)
        t = np.linspace(0, 1, 9 if not lod else 5); drift = r.normal(0, .16)
        y = .16-(out+.16)*np.sin(np.minimum(t*1.5, 1)*math.pi/2); z = rise*np.sin(np.minimum(t*2.2, 1)*math.pi)*1.1-hang*np.maximum(t-.3, 0)**1.35/.7**1.35
        P = np.c_[x+drift*t, y+r.normal(0, .01, len(t)), z]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; w = .06*(1.7 if lod else 1)
        for turn in ((0, 1.57) if not lod else (.4,)):
            A = np.cross(T, [math.sin(turn), .2, math.cos(turn)]); A /= np.maximum(np.linalg.norm(A, axis=1), 1e-6)[:, None]
            co, tri = grid(np.stack([P-A*w, P+A*w], 1)); N = np.cross(A, T); N = N*np.where((N@[0, -.5, .7])[:, None] < 0, -1, 1); up = np.repeat(1.6*N+[0, -.5, .7], 2, 0)
            face = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]); back = (face*up[tri].sum(1)).sum(1) < 0
            tri = tri.copy(); tri[back] = tri[back][:, ::-1]
            s.add(co, tri, np.stack([np.tile([0, 1.], len(P)), np.repeat(L/.21+r.random(), 2)], 1), np.full((len(co), 3), r.uniform(.75, 1.15)), up, 0)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['垂枝']])]


def rose(M, lod):
    """A loose bush with long canes that end in flower clusters."""
    name = '灌木_月季红花'; r = rng(name); tips = []

    def extra(s):
        for i in range(11 if not lod else 7):
            a = 2.4*i; d = np.array([math.cos(a), math.sin(a)]); reach = r.uniform(.12, .5); top = r.uniform(.8, 1.15)
            tube(s, curve((*d*.08, .1), (*d*reach, top), (*d*.05, .05), 5), np.linspace(.008, .004, 5), 2, 4 if not lod else 3)
            tips.append((*d*reach, top))
        P = np.array(tips); n = len(P)
        for k in range(3 if not lod else 2):
            Q = P+r.normal(0, .05, (n, 3)); N = np.c_[P[:, :2]*1.2, np.full(n, .7)]+r.normal(0, .25, (n, 3)); N /= np.linalg.norm(N, axis=1)[:, None]
            cards(s, Q, N, .16, r, 3, .2, .18, .6, (.92, 1.08))
        leaves = np.concatenate([P*f+r.normal(0, .035, (n, 3)) for f in ((.72, .82, .9) if not lod else (.82,))])
        cards(s, leaves, np.tile([0, 0, 1.], (len(leaves), 1)), .15, r, 0, .5)
    extra.mat = M['枝干']
    out = leafy(name, *ball((.42, .42, .4), (0, 0, .34), low=-.85, bump=.14, seed=name), M['绿篱'], lod, .12, 2., .1, tilt=.8, extra=extra)
    out[0].data.materials.append(M['月季']); return out


def banana(M, lod):
    """A young plant: slim stem, one rolled leaf, a few arching blades."""
    name = '灌木_芭蕉'; r = rng(name); s = Soup(); top = 1.35
    z = np.linspace(0, top, 6); tube(s, np.c_[.03*np.sin(z*2), 0*z, z], np.linspace(.06, .032, 6), 1, 10 if not lod else 5, .4)
    a, b = (11, 5) if not lod else (6, 3)
    for i in range(7):
        rolled = i == 6; turn = 2.4*i; d = np.array([math.cos(turn), math.sin(turn), 0]); L = r.uniform(.95, 1.25)*(.8 if rolled else 1); w = (.05 if rolled else r.uniform(.13, .17))
        rise = 1.5 if rolled else r.uniform(1.0, 1.35); fall = .15 if rolled else r.uniform(1.2, 1.9)
        t = np.linspace(0, 1, a); ang = rise-fall*t**1.4; step = L/(a-1); base = np.array([0, 0, top-.12*(i % 3)*(not rolled)])
        path = base+np.r_[np.zeros((1, 3)), np.cumsum((np.cos(ang)[:-1, None]*d+np.sin(ang)[:-1, None]*[0, 0, 1])*step, 0)]
        tube(s, path[:3], [.018, .013, .01], 1, 5 if not lod else 3, .4)
        side = np.array([-d[1], d[0], 0]); up = -np.sin(ang)[:, None]*d+np.cos(ang)[:, None]*[0, 0, 1]; u = np.linspace(-1, 1, b)
        P = path[:, None]+u[None, :, None]*w*side+np.abs(u)[None, :, None]*w*(.9 if rolled else .3)*up[:, None]
        co, tri = grid(P); N = np.repeat(up, b, 0)+[0, 0, .3]; face = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])
        back = (face*N[tri].sum(1)).sum(1) < 0; tri = tri.copy(); tri[back] = tri[back][:, ::-1]
        s.add(co, tri, np.stack([np.tile((u+1)/2, a), np.repeat(t, b)], 1), np.full((len(co), 3), r.uniform(.88, 1.1)), N, 0)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['芭蕉叶'], M['芭蕉秆']])]


def climber(M, lod):
    """Leaves flat on a wall. The wall face is Y = 0 and -Y is outside; origin at the foot of the stem."""
    name = '爬藤_墙面'; r = rng(name); s = Soup(); n = 620 if not lod else 200
    stems = [curve((.05*i, -.015, 0), (.17*i+r.uniform(-.08, .08), -.015, 2.45-abs(i)*.4), (.05*i, 0, 0), 9) for i in (-2, -1, 0, 1, 2)]
    for q in stems:
        q[1:-1, 0] += r.normal(0, .04, 7); tube(s, q, np.linspace(.012, .004, 9), 1, 4 if not lod else 3)
    at = np.array([q[k]+(q[k+1]-q[k])*f for q, k, f in ((stems[r.integers(5)], r.integers(8), r.random()) for _ in range(n))])
    spread = np.interp(at[:, 2], [0, .5, 1.6, 2.6], [.03, .08, .15, .08])
    P = np.c_[at[:, 0]+r.normal(0, 1, n)*spread, -r.uniform(.02, .09, n), np.maximum(at[:, 2]+r.normal(0, .08, n), .05)]
    cards(s, P, np.tile([0, -1., 0], (n, 1)), .2*(1 if not lod else 1.6), r, 0, .25, .1, hang=True)
    part = s.parts[-1]; part[0][:, 1] = np.minimum(part[0][:, 1], -.004); part[0][:, 2] = np.maximum(part[0][:, 2], .005)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['藤叶'], M['枝干']])]


def lathe(soup, prof, mat, sides, flat=False):
    t = np.linspace(0, TAU, sides+1); prof = np.asarray(prof, float)
    co, tri = grid(np.stack([np.stack([prof[:, 0]*math.cos(a), prof[:, 0]*math.sin(a), prof[:, 1]], 1) for a in t]))
    uv = np.stack(np.meshgrid(np.linspace(0, 3, len(prof)), t/TAU*4), -1)[..., ::-1].reshape(-1, 2)
    n = smooth_normals(co, tri); soup.add(co, tri, uv, np.ones((len(co), 3)), n, mat)


def potted(M, lod):
    name = '盆栽_圆盆'; s = Soup(); r = rng(name)
    lathe(s, [(.0, .02), (.15, .02), (.16, 0), (.19, .02), (.25, .36), (.28, .37), (.28, .42), (.245, .42), (.235, .36)], 2, 20 if not lod else 10)
    lathe(s, [(.24, .36), (.12, .38), (0, .385)], 3, 20 if not lod else 10)
    co, tri = ball((.34, .34, .3), (0, 0, .66), 14, 8, bump=.12, seed=name); shell(s, co, tri, 1, .06 if not lod else .02, .4 if not lod else .9)
    size = .11*(1 if not lod else 1.5); P, N, area = sample(co, tri, int((3. if not lod else 1.7)*1.2/size**2), r)
    cards(s, P-N*r.uniform(0, .06, len(P))[:, None], N, size, r, 0, .7)
    return [s.object(f'ZB_{name}_LOD{lod}', [*M['绿篱'], M['陶盆'], M['盆土']])]


def stake(M, name, lod):
    s = Soup(); k = 8 if not lod else 4
    if name == '配件_树干绑带':
        z = np.linspace(0, 1.5, 7); tube(s, np.c_[0*z, 0*z, z], np.linspace(.145, .118, 7), 0, 14 if not lod else 7, .19)
        return [s.object(f'ZB_{name}_LOD{lod}', [M['绑带']])]
    legs = 4 if '四脚' in name else 3; top = 1.55 if legs == 4 else 1.45; rad = .035 if legs == 4 else .025; near = .16
    for i in range(legs):
        a = TAU*(i+.5)/legs; d = np.array([math.cos(a), math.sin(a)])
        tube(s, [(*d*.85, 0), (*d*(near+.345), top/2), (*d*near, top)], [rad]*3, 0, k, .25)
        b = TAU*(i+1.5)/legs; e = np.array([math.cos(b), math.sin(b)]); over = (e-d)*.12       # tie bars cross just below the top
        tube(s, [(*(d-over)*near, top-.09), (*(d+e)/2*near, top-.09), (*(e+over)*near, top-.09)], [rad*.85]*3, 0, k, .25)
    return [s.object(f'ZB_{name}_LOD{lod}', [M['杉木杆']])]


def whitewash(name, wood, top, mat, lod):
    """Lime paint as its own object over the lower trunk; hide it for an unpainted tree."""
    me = wood.data; co = np.array([v.co for v in me.vertices]); nr = np.array([v.normal for v in me.vertices])
    tri = np.array([p.vertices[:] for p in me.polygons]); low = (co[tri][..., 2].min(1) < top) & (np.hypot(co[tri][..., 0], co[tri][..., 1]).max(1) < .6)
    tri = tri[low]; co = co+nr*.004
    # Slide vertices above the line down their own edge, so the paint ends level.
    for t in tri:
        lo = t[np.argmin(co[t, 2])]
        for v in t:
            if co[v, 2] > top and co[lo, 2] < top:
                co[v] = co[lo]+(co[v]-co[lo])*(top-co[lo, 2])/(co[v, 2]-co[lo, 2])
    back = (np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]])*nr[tri].sum(1)).sum(1) < 0; tri[back] = tri[back][:, ::-1]
    s = Soup(); a = np.arctan2(co[:, 1], co[:, 0]); s.add(co, tri, np.c_[a/TAU*2, co[:, 2]/.5], np.ones_like(co), nr, 0)
    return s.object(f'ZB_{name}_LOD{lod}_刷白', [mat])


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


def litter(M, n, high):
    """Loose dry leaves lying on the grass."""
    def put(s):
        r = rng(f'落叶{n}'); P = np.c_[r.uniform(-.5, .5, (n, 2)), r.uniform(.012, high, n)]
        cards(s, P, np.tile([0, 0, 1.], (n, 1)), .062, r, 2, .4, .16, .6, (.8, 1.1)); part = s.parts[-1]
        part[3] = part[3]*np.repeat(np.array([hexlin(c) for c in LITTER])[r.integers(5, size=n)]**2.2*1.35, 5, 0)      # vertex colours are linear
        part[0][:, 2] = np.maximum(part[0][:, 2], .004)
    put.mat = M['落叶']
    return put


def clover(M):
    def put(s):
        r = rng('圆叶位'); n = 330; P = np.c_[r.uniform(-.5, .5, (n, 2)), r.uniform(.012, .045, n)]
        cards(s, P, np.tile([0, 0, 1.], (n, 1)), .085, r, 2, .3, .1, .8, (.8, 1.15)); s.parts[-1][0][:, 2] = np.maximum(s.parts[-1][0][:, 2], .003)
    put.mat = M['圆叶丛']
    return put


def lawn(M, lod, name='草坪_1m', mats=('草叶', '草地'), n=300, wide=(.05, .08), high=(.02, .042), sway=.005, bare=False, extra=None, reach=.46):
    s = Soup(); r = rng(name)
    P = [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)]
    s.add(P, [(0, 1, 2), (0, 2, 3)], [(x+.5, y+.5) for x, y, _ in P], np.ones((4, 3)), np.tile([0, 0, 1.], (4, 1)), 1)
    if not lod:
        c = r.uniform(-reach, reach, (n, 2)); a = r.uniform(0, math.pi, n); w = r.uniform(*wide, n); h = r.uniform(*high, n)
        co = np.zeros((n, 4, 3)); d = np.stack([np.cos(a), np.sin(a)], 1)*w[:, None]; lean = r.normal(0, sway, (n, 2))
        co[:, 0, :2], co[:, 1, :2] = c-d/2, c+d/2; co[:, 2, :2], co[:, 3, :2] = c+d/2+lean, c-d/2+lean; co[:, 2:, 2] = h[:, None]
        tint = np.repeat(r.uniform(.8, 1.15, n), 4)[:, None]*np.ones((1, 3)); off = np.stack([d[:, 1], -d[:, 0], 0*a], 1)
        off *= .001/np.linalg.norm(off, axis=1)[:, None]
        for side, face in ((1, [(0, 1, 2), (0, 2, 3)]), (-1, [(0, 2, 1), (0, 3, 2)])):      # two skins, as in billboard()
            tri = (np.array(face)[None]+4*(np.flatnonzero(worn(*c.T) < 0) if bare else np.arange(n))[:, None, None]).reshape(-1, 3)
            s.add((co+side*off[:, None]).reshape(-1, 3), tri, np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (n, 1)), tint, np.repeat(side*off*600+[0, 0, 1.], 4, 0), 0)
        if extra:
            extra(s)
    return [s.object(f'ZB_{name}_LOD{lod}', [M[k] for k in mats]+([extra.mat] if extra and not lod else []))]


def own_materials():
    M = {}
    for key, leaf, tip, edge, wide in (('绿篱', '#587548', '#9db476', None, .62), ('黄绿', '#8c9836', '#d2cd62', None, .62),
                                       ('金边', '#6b8748', '#b1c472', '#e2dca4', .6), ('深绿', '#46653b', '#86a35d', None, .44)):
        c, d = leaf_textures(key, leaf, tip, edge, wide)
        M[key] = (material(key+'_叶簇', *c, mask=True, roughness=.55), material(key+'_密叶', d[0], roughness=.7))
    M['松针'] = material('松针_针簇', *needle_texture(), mask=True, roughness=.65)
    g, t = lawn_textures()
    M['草地'], M['草叶'] = material('草坪_地面', g[0], roughness=.9), material('草坪_草叶', *t, mask=True, roughness=.8)
    for key, leaf, tip in (('红叶', '#6a3434', '#b8644c'),):
        c, d = leaf_textures(key, leaf, tip, None, .5)
        M[key] = (material(key+'_叶簇', *c, mask=True, roughness=.55), material(key+'_密叶', d[0], roughness=.7))
    for key, leaf, tip, wide in (('金叶', '#7d8424', '#dcc02a', .42), ('窄叶', '#2c4a2a', '#6f9050', .15)):
        c, d = leaf_textures(key, leaf, tip, None, wide)
        M[key] = (material(key+'_叶簇', *c, mask=True, roughness=.5), material(key+'_密叶', d[0], roughness=.7))
    M['金叶枝'] = material('金叶_枝', *shoot_texture(), mask=True, roughness=.55); M['圆叶'] = material('大吴风草_叶', *round_leaf_texture(), mask=True, roughness=.35)
    M['草花'] = material('草花_花簇', *bedding_texture(), mask=True, roughness=.6)
    M['月季'] = material('月季_花簇', *rose_texture(), mask=True, roughness=.5)
    M['芭蕉叶'] = material('芭蕉_叶', *banana_texture(), mask=True, roughness=.45); M['芭蕉秆'] = plain('芭蕉秆', '#7d8a4a', '#a9a062', 5)
    M['藤叶'] = material('藤叶_叶簇', *ivy_texture(), mask=True, roughness=.6)
    M['黄花'] = material('黄花_花簇', *flower_texture(), mask=True, roughness=.6)
    M['垂枝'] = material('垂枝_枝叶', *spray_texture(), mask=True, roughness=.6)
    g, t = lawn_textures('佛甲草', '#5e5230', ('#93834a', '#a3925a', '#84803f', '#ab9462', '#7a6e3c'), ('#93834a', '#a89a5e', '#84803f'))
    M['佛甲草地'], M['佛甲草叶'] = material('佛甲草_地面', g[0], roughness=.95), material('佛甲草_草叶', *t, mask=True, roughness=.85)
    for key, a, b, along in (('杉木杆', '#7a4c2e', '#a87850', 9), ('绑带', '#1f4a4a', '#356866', 0), ('陶盆', '#5a3226', '#7a4634', 0), ('盆土', '#2e2419', '#463828', 3), ('刷白', '#d9d6cc', '#f0eee6', 3), ('果皮', '#a39a12', '#cfae14', 0)):
        M[key] = plain(key, a, b, along)
    dark = Canvas(64, True); dark.rgb[:] = hexlin('#2c4028'); dark.a[:] = 1
    plain_green = ('#5f7a30', '#6f8a3a', '#7d9444', '#8f9350', '#56702c'); M['零星落叶叶'] = M['稀疏叶'] = M['草叶']      # same colours as the plain lawn, to mix with it
    fresh = ('#3f6a26', '#4f7a2a', '#5f8f30', '#6c9636', '#7aa63c'); dry = ('#a39a48', '#b0a055', '#8f8f3c', '#b8a45c')
    for key, base, greens, more in (('长草', '#3d5c22', ('#4c7a2a', '#5c8a32', '#6a9638', '#78a544', '#437026'), {}), ('半黄', '#54521f', plain_green, dict(yellow=dry)), ('稀疏', '#3f4d22', plain_green, dict(bare=True)), ('零星落叶', '#3f4d22', plain_green, dict(litter=26)),
                                    ('厚落叶', '#4a3a22', ('#6f6a34', '#7a6a3a', '#8a7440'), dict(litter=420)), ('圆叶皮', '#24401a', ('#4f8a2e', '#64a038', '#78b444', '#8abf4a'), dict(clover=5200))):
        M[key+'地'] = material(f'草坪_{key}_地面', turf_ground('草坪_'+key, base, greens, **more), roughness=.92)
    for key, blades, count, wide in (('长草', fresh, 26, .035), ('半黄', dry+plain_green[:3], 34, .045), ('厚落叶', ('#7a7a3a', '#94864a'), 20, .04), ('圆叶皮', ('#64a038', '#78b444'), 16, .05)):
        M[key+'叶'] = material(f'草坪_{key}_草叶', *tuft_texture('草坪_'+key, blades, count, wide), mask=True, roughness=.75)
    M['落叶'] = material('落叶_叶', *single_leaf_texture(), mask=True, roughness=.7); M['圆叶丛'] = material('圆叶_叶簇', *clover_texture(), mask=True, roughness=.5)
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
        if r.get('mapsOnly') or r.get('extra'):
            continue
        meta, mats = polyplant_materials(name)
        lods = [polyplant(name, meta, mats, i) for i in range(len(meta['lods']))]
        if len(lods) == 1:
            lods.append(billboard(name, lods[0]))
        origin = f"PolyPlant {RECIPES['commit'][:7]}，{meta['latin']}，MIT"
        made[name] = (r['file'], lods, *EVIDENCE[name], origin)
    M = own_materials()
    for name, r in RECIPES['plants'].items():
        if 'white' in r:
            for i, objs in enumerate(made[name][1]):
                objs.append(whitewash(name, objs[0], r['white'], M['刷白'], i))
        if 'fruit' in r:
            leaves = made[name][1][0][1]
            for i, objs in enumerate(made[name][1]):
                objs.append(fruits(name, leaves, r['fruit'], M['果皮'], i))
    M['枝干'] = bpy.data.materials['ZB_乔木_羽叶树_枝干']
    for name, lods in build_own(M).items():
        file, *ev = OWN[name]; made[name] = (file, lods, *ev, '自建，scripts/vegetation_assets.py')
    return register(made, assets)


def register(made, assets):
    """Put finished objects into marked asset collections and describe them for index.json."""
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


CATALOG = {k: f'7c1f0e5a-0000-4000-8000-{i:012d}' for i, k in enumerate(('乔木', '灌木', '绿篱', '地被', '观赏草', '草坪', '垂枝', '爬藤', '盆栽', '屋顶', '配件', '水生'), 1)}


def layout():
    """Show every LOD0 in rows; the asset collections themselves stay at the origin."""
    sc = bpy.context.scene; show = bpy.data.collections.new('陈列'); sc.collection.children.link(show)
    names = [n for n in (*RECIPES['plants'], *OWN) if f'ZB_{n}_LOD0' in bpy.data.collections]; small = ('垂枝', '爬藤', '盆栽', '屋顶', '配件')
    rows = [[n for n in names if n.startswith('乔木')], [n for n in names if n[:2] in ('灌木', '绿篱')], [n for n in names if n.split('_')[0] in ('地被', '观赏草', '草坪')], [n for n in names if n[:2] in small]]
    for y, (row, step) in enumerate(zip(rows, (7.5, 3.6, 2.4, 3.))):
        for x, n in enumerate(row):
            e = bpy.data.objects.new('陈列_'+n, None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections[f'ZB_{n}_LOD0']
            e.location = ((x-(len(row)-1)/2)*step, -7*y, 1.2 if n.startswith('垂枝') else 0); show.objects.link(e)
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


def publish(index, only=()):
    """Write the GLBs, one .blend per plant and the matching rows of index.json."""
    import vegetation_files as F
    index = [r for r in index if not only or r['name'] in only]; export(index)
    whole = RAW/'whole.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(whole))
    path = PACK/'index.json'; rows = {r['name']: r for r in json.loads(path.read_text(encoding='utf-8'))}; rows.update({r['name']: r for r in index})
    for r in index:
        F.save(r['name'], whole, F.PLANTS/f"{r['file']}.blend")
    path.write_text(json.dumps(list(rows.values()), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (PACK/'blender_assets.cats.txt').write_text('VERSION 1\n\n'+''.join(f'{i}:植被/{n}:植被-{n}\n' for n, i in CATALOG.items()), encoding='utf-8')


if __name__ == '__main__':
    index = build(); layout()
    if DRAFT:
        bpy.ops.wm.save_as_mainfile(filepath=str(RAW/'draft.blend'))
    else:
        publish(index, [a for a in ARGS[1:] if a != 'draft'])
