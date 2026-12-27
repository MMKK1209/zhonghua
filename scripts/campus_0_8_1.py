"""全校 0.8.1：从 0.8.0 增量，补食堂东车行口和北门的道闸、铁门、截水沟，铺两条地库坡道的标线，把北门坡道所在的矩形地块整个围起来。西门仍只留开口，等用户的照片。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_1.py [-- 输出.blend]

原有对象一个不改。道闸、铁门默认关着，改机箱或门柱上的“开度”（0 关，1 开）就能打开。尺寸和依据在 entrance_plan_0_8_1.py。
"""
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path
import csv, json, sys, time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_8_0 as OLD
import entrance_plan_0_8_1 as E
import fence_plan_0_8_0 as F
import fence_set as K
from laolao_parts_0_6_0 import Shape

I, M, MODEL, ROOT = OLD.I, OLD.M, OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_0.blend', MODEL/'Zhonghua_Yuhua_0_8_1.blend'
PREV = ROOT/'previews/Campus_0_8_1'
VERSION, REVIEW = '0.8.1', '全校 0.8.1 复核'
COL, PRE, RING = '场地_校门入口', 'CC_入口_', 'CC_围墙_北门坡道_'
is_ground, ground_tree = OLD.is_ground, OLD.ground_tree
PHOTO = '有方项目页原图（侯博文摄，约 2022）'
STEEL, BLACK = 'WQ_金属_围墙深灰', 'WQ_金属_柱灯黑'
GREEN, YELLOW, WHITE, RED = 'CC_涂料_坡道绿', 'CC_涂料_坡道线黄', 'CC_涂料_闸杆白', 'CC_涂料_闸杆红'
COLORS = {GREEN: ('74886F', .85), YELLOW: ('CDB256', .8), WHITE: ('E8E8E4', .45), RED: ('A8262A', .45)}


def materials():
    lin = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
    for n, (h, r) in COLORS.items():
        assert n not in bpy.data.materials, n
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        p = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*lin(h), 1), r
        m.diffuse_color, m.roughness = (*lin(h), 1), r
        m['依据'], m['未核实'] = PHOTO+'；抖音雨核南京 2022-04 航拍', '颜色由照片目测，没有引擎贴图'


def block(S, mat, x, y, z):
    S.slab(mat, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], *z)


def put(col, name, me, at, angle, basis, sure, todo):
    o = bpy.data.objects.new(PRE+name, me)
    o.matrix_world = M@Matrix.Translation(at)@Matrix.Rotation(angle, 4, 'Z')
    col.objects.link(o)
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, '新建'
    return o


def opening(o, text):
    o['开度'] = 0.
    o.id_properties_ui('开度').update(min=0., max=1., soft_min=0., soft_max=1., description=text)
    o['操作'] = text


def drive(curve, holder, expr):
    d = curve.driver
    v = d.variables.new()
    v.name, v.type = 'a', 'SINGLE_PROP'
    v.targets[0].id, v.targets[0].data_path = holder, '["开度"]'
    d.expression = expr


# ---------------------------------------------------------------- 道闸
def case():
    """机箱：x 顺着闸杆，y 往校内。原点在机箱中心的地面。"""
    S = Shape()
    a, b, h = E.CASE[0]/2, E.CASE[1]/2, E.CASE[2]
    block(S, STEEL, (-a-.03, a+.03), (-b-.03, b+.03), (-.18, .02))
    r = lambda k, z: [(x*k*a, y*k*b, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    S.rings(BLACK, [r(1, .015), r(1, h)])
    S.rings(BLACK, [r(1.05, h-.005), r(1.05, h+.02), r(.86, h+.05)])                       # 顶盖
    block(S, STEEL, (-a*.72, a*.72), (-b-.006, -b+.01), (.16, h-.14))                       # 检修门，朝街
    for z in (E.AXIS, E.AXIS-E.DROP):                         # 两根转轴，伸到闸杆面
        S.tube(STEEL, [(0, b-.02, z), (0, E.SIDE+E.RAIL[0]/2+.012, z)], .034, 12)
    return S


def arm(length):
    """闸杆。x 顺着杆，原点在上杆轴心；返回（网格，每个顶点随哪根轴转：上杆、下杆、竖杆的 x）。"""
    S, tag = Shape(), []

    def add(kind, f):
        n = len(S.v)
        f()
        tag.extend([kind]*(len(S.v)-n))
    t, h = E.RAIL[0]/2, E.RAIL[1]/2
    end = length
    for k, z in (('上', 0.), ('下', -E.DROP)):
        add((k, 0.), lambda: block(S, WHITE, (-.07, end), (-t, t), (z-h, z+h)))
    x = .30
    while x+E.STRIPE[0] < end-.05:                            # 下杆两侧的红色反光条
        for s in (-1, 1):
            y = sorted((s*(t-.001), s*(t+.002)))
            add(('下', 0.), lambda: block(S, RED, (x, x+E.STRIPE[0]), y, (-E.DROP-h+.004, -E.DROP+h-.004)))
        x += sum(E.STRIPE)
    w, d = E.PICKET[0]/2, E.PICKET[1]/2
    n = int((end-.30-.18)/E.PITCH)
    xs = [end-.30-E.PITCH*i for i in range(n+1)]
    for x in xs:
        add(('竖', x), lambda: block(S, WHITE, (x-w, x+w), (-d, d), (-E.DROP, 0)))
    add(('竖', end-.03), lambda: block(S, WHITE, (end-.045, end-.015), (-.018, .018), (-E.DROP, 0)))
    return S, tag


def barrier(col, z, name, b, log):
    A, B = b['a'], b['b']
    span = hypot(B[1]-A[1], B[2]-A[2])
    length = (span-E.JOINT)/2
    S = case()
    box = S.mesh('ME_入口_闸机_机箱')
    mirror = Shape()
    mirror.merge(S, Matrix.Scale(-1, 4, (0, 1, 0)))
    mirror.f = [f[::-1] for f in mirror.f]
    box = {1: box, -1: mirror.mesh('ME_入口_闸机_机箱_反')}
    sure = '位置和高度由照片反算，误差约 0.5 m'
    for (tag, x, y), (_, u, v) in ((A, B), (B, A)):
        t = atan2(v-y, u-x)
        left = (-sin(t), cos(t))
        s = 1 if left[0]*b['inward'][0]+left[1]*b['inward'][1] > 0 else -1      # 校内在杆的左手边还是右手边
        zz = z(x, y)
        west = name == '北门' and tag == '西'
        todo = '机箱细部、杆件粗细、红白条为推定；没有近年照片'
        basis = f'{PHOTO}，references/校门入口/rk'+('11：西边这副抬着，露出竖起的闸杆，机箱被树挡住' if west else '11' if name == '北门' else '07')
        c = put(col, f'{name}_闸机_{tag}', box[s], (x, y, zz), t, basis, sure if not west else '闸杆照片看得到，机箱位置按东边对称推定（用户 2026-12-27 同意）', todo)
        opening(c, '0 关闭（落下），1 抬起 85 度；上下杆合拢，竖杆保持竖直')
        key = f'ME_入口_{name}_闸杆_{tag}'
        G, who = arm(length)
        me = G.mesh(key)
        o = put(col, f'{name}_闸杆_{tag}', me, (x+left[0]*s*E.SIDE, y+left[1]*s*E.SIDE, zz+E.AXIS), t, basis, sure, '杆件粗细和红白条宽度为推定；用同名闸机的“开度”抬起')
        o.shape_key_add(name='落下', from_mix=False)
        k1, k2 = o.shape_key_add(name='抬起_余弦', from_mix=False), o.shape_key_add(name='抬起_正弦', from_mix=False)
        for i, (kind, sx) in enumerate(who):                  # 绕各自的轴转：p = 轴 + (s cos - h sin, s sin + h cos)，对 cos、sin 是线性的
            p = me.vertices[i].co
            if kind == '竖':
                d1, d2 = (-sx, 0.), (0., sx)
            else:
                h = p.z+(E.DROP if kind == '下' else 0.)
                d1, d2 = (-p.x, -h), (-h, p.x)
            k1.data[i].co = p+Vector((d1[0], 0, d1[1]))
            k2.data[i].co = p+Vector((d2[0], 0, d2[1]))
        a = f'{radians(E.OPEN):.7f}*min(1,max(0,a))'
        for k, e in ((k1, f'1-cos({a})'), (k2, f'sin({a})')):
            k.slider_min, k.slider_max = 0., 1.
            drive(k.driver_add('value'), c, e)
        log[f'{name}_{tag}'] = dict(杆长=round(length, 2), 地面z=round(zz, 3))


def handrail(col, z):
    """食堂东北端：识别立柱和一小段矮栏杆，一个对象。"""
    S, p, r = Shape(), E.POST, E.HANDRAIL
    (x0, y0), (x1, y1) = r['a'], r['b']
    z0, z1 = z(x0, y0), z(x1, y1)
    u = E.UNIT(r['a'], r['b'])
    L = hypot(x1-x0, y1-y0)
    S.lathe(STEEL, (x0, y0, z0), [(.10, -.15), (.10, .015), (p['r'], .02), (p['r'], p['h'])], 16)
    S.lathe(BLACK, (x0, y0, z0), [(p['r']+.03, p['h']-.005), (p['r']+.035, p['h']+.02), (p['r']+.035, p['h']+.10), (p['r'], p['h']+.13)], 16)
    at = lambda s, h: (x0+u[0]*s, y0+u[1]*s, z0+(z1-z0)*s/L+h)
    for h in (r['h'], .16):
        S.beam(STEEL, at(p['r']-.01, h), at(L+.02, h), .04, .04)
    n = round((L-.2)/r['pitch'])
    for i in range(n+1):
        s = .12+(L-.2)*i/n
        S.beam(STEEL, at(s, .16), at(s, r['h']), .016, .016, up=(u[0], u[1], 0))
    for s in (L*.5,):                                         # 中间一根落地立杆
        S.beam(STEEL, at(s, -.12), at(s, r['h']), .04, .04, up=(u[0], u[1], 0))
    put(col, '食堂东_识别立柱和矮栏杆', S.mesh('ME_入口_食堂东_矮栏杆', (x0, y0, z0)), (x0, y0, z0), 0., f'{PHOTO}，references/校门入口/rk07', '位置由照片反算，误差约 0.5 m',
        '立柱的用途没有核实，像车牌识别或补光；栏杆下半被草挡住，杆件粗细为推定')


# ---------------------------------------------------------------- 铁门
def pillars():
    """两个门柱，一个网格。x 沿门，原点在门洞正中的地面。"""
    S, q = Shape(), E.PILLAR
    w, t, h = (E.GX[1]-E.GX[0])/2, q['tube'], q['h']
    for s in (-1, 1):
        X = lambda a, b: tuple(sorted((s*(w+a), s*(w+b))))
        for a in (0., q['width']-t):
            block(S, STEEL, X(a, a+t), (-t/2, t/2), (-.20, h))
        block(S, STEEL, X(-.01, q['width']+.01), (-t/2-.01, t/2+.01), (h-.005, h+.03))
        for a, b in ((.10, .14), (LEAF_MID, LEAF_MID+.04), (h-.22, h-.18)):
            block(S, STEEL, X(t-.005, q['width']-t+.005), (-.02, .02), (a, b))
        for k in (1, 2):
            c = t+(q['width']-2*t)*k/3
            block(S, STEEL, X(c-.008, c+.008), (-.008, .008), (.12, h-.20))
    return S


LEAF_MID = 1.05


def leaf(width, latch):
    """门扇。x 从合页往门缝，原点在合页的地面。latch 只装一扇。"""
    S, g, t = Shape(), .012, E.LEAF_T/2
    a, b, lo, hi = g, width-g/2, E.LEAF_LOW, E.LEAF_H
    for x in ((a, a+.05), (b-.05, b)):
        block(S, STEEL, x, (-t, t), (lo, hi))
    for z in ((lo, lo+.05), (hi-.05, hi)):
        block(S, STEEL, (a+.045, b-.045), (-t+.003, t-.003), z)
    n = round((b-a-.10)/E.LEAF_PITCH)
    for i in range(1, n):
        c = a+.05+(b-a-.10)*i/n
        block(S, STEEL, (c-.009, c+.009), (-.009, .009), (lo+.045, hi-.045))
    for z in (.35, hi-.35):                                   # 合页，搭到门柱
        block(S, BLACK, (-.004, a+.006), (-.018, .018), (z-.06, z+.06))
    if latch:                                                 # 门缝中间的锁盒，照片 rk09
        block(S, BLACK, (b-.15, b-.004), (-t-.02, t+.02), (LEAF_MID-.07, LEAF_MID+.07))
    return S


def gates(col, z, log):
    xm, w = (E.GX[0]+E.GX[1])/2, (E.GX[1]-E.GX[0])/2
    P, L0, L1 = pillars().mesh('ME_入口_铁门_门柱'), leaf(w, True).mesh('ME_入口_铁门_门扇_带锁'), leaf(w, False).mesh('ME_入口_铁门_门扇')
    for name, g in E.GATES.items():
        zz = max(z(x, g['y']+d) for x in (E.GX[0], xm, E.GX[1]) for d in (0, .05))
        basis = f'{PHOTO}，references/校门入口/rk'+('08' if '南' in name else '09')
        hid = '东头被树和围墙柱挡住一部分，按北侧铁门推定；' if '南' in name else ''
        post = put(col, f'{name}_铁门_门柱', P, (xm, g['y'], zz), 0., basis, '位置和高度由照片反算，误差约 0.5 m', hid+'杆件粗细、合页和锁为推定')
        opening(post, '0 关闭，1 两扇各开 90 度；开向为推定')
        for tag, x, base, me in (('西', E.GX[0], 0., L0), ('东', E.GX[1], pi, L1)):
            o = put(col, f'{name}_铁门_门扇_{tag}', me, (x, g['y'], zz), base, basis, '宽高由照片反算，误差约 0.2 m', hid+'竖杆根数照照片约 12 根；往哪边开没有拍到')
            turn = g['swing']*(1 if tag == '西' else -1)
            o.rotation_mode = 'XYZ'
            r = o.matrix_world.to_euler('XYZ').z
            drive(o.driver_add('rotation_euler', 2), post, f'{r:.7f}{"+" if turn > 0 else "-"}{radians(E.LEAF_OPEN):.7f}*min(1,max(0,a))')
        log[name] = dict(地面z=round(zz, 3))


# ---------------------------------------------------------------- 坡道
def ramps(col, log):
    for which, name, ring, src, todo in (
            ('N', '北门地库坡道', E.RAMP_N, 'rk11、rk12（抖音雨核南京 2022-04）', '斜纹宽度和折角位置误差约 0.4 m；坡底进楼的一段没有拍到'),
            ('W', '西地库坡道', E.RAMP_W, 'rk10、rk04', '照片里坡道净宽约 5 m，模型按总平面是 6.9 m，标线按比例放；北头被挡住，按规律排')):
        S = Shape()
        f = lambda d: (lambda x, y: E.ramp_z(which, y)+d)
        base = E.inside([(-200, -200), (200, -200), (200, 200), (-200, 200)], ring, E.EDGE)
        S.slab(GREEN, base, f(.001), f(E.PAINT))
        kinds = {'黄': YELLOW, '白': WHITE}
        todo_ = E.marks(which)
        for i, (m, p) in enumerate(todo_):                    # 白线比黄线高 1 mm，免得相交处闪
            S.slab(kinds[m], p, f(E.PAINT-.001), f(E.PAINT+E.LINE+(.001 if m == '白' else 0)+.0004*(len(p) == 4 and abs(p[0][1]-p[1][1]) < 1e-6)))
        o = tuple(base[0])+(E.ramp_z(which, base[0][1]),)
        put(col, f'{name}_涂装', S.mesh(f'ME_入口_{name}_涂装', o), o, 0., f'{PHOTO}，references/校门入口/{src}；用户 2026-12-27 说明是地面标线', '纹距、线位由拉正的照片量，误差约 0.3 m', todo+'；颜色按 2022 年照片，现在可能已经磨淡')
        log[name] = dict(线条=len(todo_))
    S, d = Shape(), E.DRAIN
    (x0, x1), (y0, y1) = d['x'], d['y']
    return S, x0, x1, y0, y1


def drain(col, z, args):
    S, x0, x1, y0, y1 = args
    g = lambda dz: (lambda x, y: z(min(max(x, .05), 7.95), y)+dz)
    h = E.DRAIN['h']
    rect = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    S.slab('CC_排水缝', rect(x0, x1, y0, y1), g(.001), g(.004))
    for a, b in ((y0, y0+.03), (y1-.03, y1)):
        S.slab(STEEL, rect(x0, x1, a, b), g(.002), g(h))
    n = round((x1-x0)/.06)
    for i in range(1, n):
        c = x0+(x1-x0)*i/n
        S.slab(STEEL, rect(c-.012, c+.012, y0+.028, y1-.028), g(.002), g(h-.001))
    o = (x0, y0, z(.5, y0))
    put(col, '北门_截水沟', S.mesh('ME_入口_北门_截水沟', o), o, 0., f'{PHOTO}，references/校门入口/rk11；2025-06 卫星影像', '位置由照片反算，误差约 0.5 m', '照片里只是一道贴地的深色横条，按截水沟做，盖板样式为推定；没有挖沟槽，盖板高出路面 1.4 cm')


# ---------------------------------------------------------------- 坡道四周的围墙
def ring(z, log):
    """接着 0.8.0 坡道两侧的围墙往南，把整块矩形地围起来。零件共用 0.8.0 的网格，非标准跨另做；墙底按坡道外侧的地面。"""
    col = bpy.data.collections.new(OLD.COL+'_北门坡道')
    bpy.data.collections[OLD.COL].children.link(col)
    kit = {k: next(o.data for o in bpy.data.objects if o.name.startswith(OLD.PRE) and o.name.endswith('_'+k) and not o.data.name[-1].isdigit()) for k in ('标准柱', '普通跨')}
    cols = [(*p, F.S) for p in E.RING]
    bays, ang = F.bays(cols)
    lev = [round(sum(z(m[0]+cos(a)*t+sin(a)*.16, m[1]+sin(a)*t-cos(a)*.16) for t in (-n/2, -n/4, 0, n/4, n/2))/5/OLD.STEP)*OLD.STEP for m, a, n, _ in bays]
    posts = []

    def add(kind, me, x, y, zz, a, i, basis, sure, todo):
        o = bpy.data.objects.new(f'{RING}{i:03d}_{kind}', me)
        o.matrix_world = M@Matrix.Translation((x, y, zz))@Matrix.Rotation(a, 4, 'Z')
        col.objects.link(o)
        o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, '新建'
        o['段'], o['墙底绝对标高'] = '北门坡道四周', round(zz+25.6, 3)
    said = '用户 2026-12-27：把坡道所在的矩形地块整个围起来，走向见 references/校门入口/标注_校门入口_图4.jpg'
    seen = said+'；抖音雨核南京 2022-04 航拍 78.3 秒，花园俯拍帧里的柱灯'
    for i, (m, a, net, over) in enumerate(bays):
        me = kit['普通跨'] if net == F.BAY and not over else K.bay(False, net, over).mesh(f'ME_围墙_普通跨_坡道_{i}_{round(net*100)}')
        photo = i == len(bays)-1
        add('普通跨', me, *m, lev[i], a, i, seen if photo else said, '东侧照片看得到，误差约 1 m' if photo else '走向由用户确定，没有照片', '错台还是斜着走没有拍清，做成逐跨水平')
    for i, c in enumerate(cols[1:-1], 1):
        zz = max(lev[i-1], lev[i])
        add('标准柱', kit['标准柱'], c[0], c[1], zz, ang[i], i, seen if i == len(cols)-2 else said, '照片反算，误差约 1 m' if i == len(cols)-2 else '走向由用户确定，柱位为推定', '南头没有照片')
        posts.append((i, round(c[0], 2), round(c[1], 2), round(zz, 3)))
    log['坡道围墙'] = dict(柱=len(posts), 跨=len(bays), 跨长=[b[2] for b in bays], 墙底=lev)


def pending():
    with (ROOT/'previews/Campus_0_8_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    n = max(int(r[0][1:]) for r in rows[1:])
    assert '地库坡道顶棚、' in by['G61'][4]
    by['G61'][4] = by['G61'][4].replace('地库坡道顶棚、', '')
    by['G61'][5] += '；原来写的“地库坡道顶棚”是看错，坡道上是地面标线（用户 2026-12-27），已在 0.8.1 铺好'
    by['G79'][1:] = ['西门的门', '-108', '-36', '只有 2022 年一间像临时用的岗亭，现状没有照片', '仍只留开口；北门和食堂东已在 0.8.1 做好', '用户提供照片：马路对面正面一张，闸机近照一张']
    add = [['道闸和铁门的现状', '92', '-89', '照片约 2022 年，后来有没有换没有核实', '按 2022 年做；机箱、杆件粗细、红白条为推定', '食堂东、北门各一张近照'],
           ['铁门往哪边开', '88', '-79', '照片里都关着', '推定往外背着车行口开', '门开着时的照片'],
           ['食堂东院内的花坛', '84', '-89', '照片里铁门西头接花坛和路缘石，模型里还没有', '铁门两头留空，人能绕过去', '院内近照，或以后和绿化一起做'],
           ['北门西边的机箱', '.4', '102.7', '被树挡住，只看到抬起的闸杆', '按东边对称（用户同意）', '北门正面照片'],
           ['北门坡道的标线', '4', '95', '2022-04 航拍里斜纹横贯全宽，约 2022 年夏的照片只看清东半幅', '按航拍做；现在有没有重画过没有核实', '站在坡口往下拍一张'],
           ['北门坡道南头的围墙', '4', '75.1', '用户说把整块矩形地都围起来，2022-04 时南头还没装栏杆', '沿 STREAM 北面车道北边直着围，柱位推定', '从 STREAM 北面车道拍坡道南头'],
           ['西地库坡道的宽度', '-89', '-20', '照片量得净宽约 5 m，总平面 6.9 m', '坡道没有改，标线按比例放', '量一下坡道净宽'],
           ['食堂东车行口的高杆', '90.3', '-95.7', '照片里南侧铁门前有一根约 4.6 m 的杆，顶上一块平板', '没有做', '近照，看是路灯还是摄像头']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    z = ground_tree()
    materials()
    parent = next(q for q in bpy.data.collections if OLD.COL in q.children)
    col = bpy.data.collections.new(COL)
    parent.children.link(col)
    for name, b in E.BARRIERS.items():
        barrier(col, z, name, b, log)
    handrail(col, z)
    gates(col, z, log)
    drain(col, z, ramps(col, log))
    ring(z, log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    assert '（开口处没有门）' in s['范围']
    s['范围'] = s['范围'].replace('（开口处没有门）', '、北门和食堂东车行口的道闸铁门（西门只留开口）')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
