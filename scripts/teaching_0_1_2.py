"""教学楼单体 0.1.2：从 0.1.1 增量，按实景和图纸重做所有的门，补长廊厕所高窗、教室班牌和门禁键盘。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_1_2.py [-- 输出.blend]

用户 2026-12-25 同意的计划：
1 教室门：一大一小两扇，往教室里开，框和门扇同色。  2 小房间门：洞宽 1.48 m，两扇。
3 厕所类门：黑框、浅灰门扇，没有亮窗。            4 管井门：单扇，离地 0.22 m，没有亮窗。
5 楼梯间北侧门：位置不变，只改颜色。              6 通往地下的门：棕灰色实心门，没有亮窗。
班牌不写班级，门禁键盘从简。红色标牌、海报、开关不做。位置和尺寸在 teaching_plan_0_1_2.py。
"""
import json
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_1_1 as N                                    # 先导入，平面数据换成 0.1.1 的，并提供「重算后相同就保留」的 make
import teaching_plan_0_1_2 as D                               # 再换成 0.1.2 的
import teaching_0_1_0 as B
from stream_v6 import TURN
from stream_v6_9_2 import Build
from teaching_0_1_0 import DARK, F, GLASS, JX, LIFT_STEEL, MAUVE, PLAN, SKIN, STEEL, SW, SWING, TILE, TILE_H, WHITE, YARD
from teaching_plan_0_1_2 import CELLAR, CLASS, HEAD, KEY, NARROW, SHAFT, SIGN, STAIR, STORE, WC

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Teaching_0_1_1.blend', ROOT/'models/blender/Teaching_0_1_2.blend'
PREV = ROOT/'previews/Teaching_0_1_2'
VERSION, REVIEW = '0.1.2', '教学楼 0.1.2 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, B.TAG = REVIEW, TAG
_sill = B.sill
B.sill = lambda kind, k: D.sill(kind, k, _sill)

SNOW = '抖音雪景视频 references/export_1798181436318.MP4'
TAUPE, PALE, BROWN, BLACK, REDS = 'JX_涂料_教室门米灰棕', 'JX_涂料_厕所门浅灰', 'JX_涂料_管井门棕灰', 'JX_涂料_黑色门框', 'JX_涂料_班牌红'
MATS = {TAUPE: ((.36, .30, .25), .45, JX(21, 26, 27, 28)), PALE: ((.47, .48, .48), .45, YARD), BROWN: ((.19, .145, .125), .5, YARD),
        BLACK: ((.012, .012, .014), .4, YARD), REDS: ((.30, .012, .022), .4, JX(1, 21))}


def materials():
    for name, (colour, rough, source) in MATS.items():
        m = bpy.data.materials.new(name)
        assert m.name == name
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*colour, 1), rough
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = source, '颜色由照片目测，没有引擎贴图'


# ---------------------------------------------------------------- 门扇和门框，局部坐标：x 沿墙，y 指向开启侧
def leaf(P, w, hand, mat, top, foot=.008, vision=False, lever=True, lock=None, metal=STEEL, drop=0.):
    """铰链在原点，hand=1 向 +x 伸。关闭时板面在 y = -0.045…0，朝 +y 开。drop：门扇底离楼面的高，执手按离地高度放。"""
    X = lambda m, a, b, c, d, z0, z1: P.box(m, *sorted((hand*a, hand*b)), c, d, z0, z1)
    t = .045
    a, b = .003, w-.002
    if vision:                                                # 观察窗在门扇中间略偏执手一侧，带凸出的边框
        c = .55*w
        g0, g1, z0, z1, e = c-.065, c+.065, 1.26, 1.84, .03
        for q in ((a, g0, foot, top), (g1, b, foot, top), (g0, g1, foot, z0), (g0, g1, z1, top)):
            X(mat, *q[:2], -t, 0, *q[2:])
        X(GLASS, g0, g1, -t+.018, -.018, z0, z1)
        for c0, c1 in ((0, .010), (-t-.010, -t)):
            for q in ((g0-e, g0, z0-e, z1+e), (g1, g1+e, z0-e, z1+e), (g0, g1, z0-e, z0), (g0, g1, z1, z1+e)):
                X(mat, *q[:2], c0, c1, *q[2:])
    else:
        X(mat, a, b, -t, 0, foot, top)
    if lever:
        g = w-.065
        for c, n in ((0, 1), (-t, -1)):
            Y = lambda u, v: sorted((c+n*u, c+n*v))
            X(metal, g-.02, g+.02, *Y(0, .008), .93-drop, 1.15-drop)
            X(metal, g-.009, g+.009, *Y(.008, .038), 1.031-drop, 1.049-drop)
            X(metal, g-.115, g+.009, *Y(.038, .052), 1.031-drop, 1.049-drop)
    if lock:                                                  # 磁力锁的吸板，在朝走廊一面的上角
        X(LIFT_STEEL, w-.23, w-.06, -t-.0038, -t, top-.075, top-.03)
    for z in (.15, .95, 1.65, 1.95):
        if z+.05 < top:
            X(BLACK, -.010, .012, -.001, .013, z-.05, z+.05)


def casing(P, w, h, deep, f, mat, head=None, d0=None, foot=0., cap=None):
    """门框。d0：框的厚度（从开启一侧算起），None 时包满墙厚。head：横档下沿，上面是亮窗。foot：有下框时的高。cap：上框高，默认同 f。"""
    a, y1, t = w/2, .017, cap or f
    y0 = -deep-.017 if d0 is None else y1-d0
    for u, v in ((-a+.0012, -a+f), (a-f, a-.0012)):
        P.box(mat, u, v, y0, y1, 0, h-t)
    P.box(mat, -a+.0012, a-.0012, y0, y1, h-t, h-.0012)
    if foot:
        P.box(mat, -a+f, a-f, y0, y1, .0012, foot)
    if head:
        P.box(mat, -a+f, a-f, y0+.01, y1-.01, head+.004, head+f)
        P.box(GLASS, -a+f, a-f, -.045, -.033, head+f, h-f)
    if d0 is not None:                                        # 框外侧露出的洞口侧面：下段墙砖，上段涂料
        b, y = -deep-.017, y0-.0005
        for u, v in ((-a+.0012, -a+.013), (a-.013, a-.0012)):
            P.box(TILE, u, v, b, y, 0, TILE_H)
            P.box(MAUVE, u, v, b, y, TILE_H, h-.0012)
        P.box(MAUVE, -a+.013, a-.013, b, y, h-.013, h-.0012)


SHARED, MADE = {}, set()


def place(key, build, name, origin, turn, sure, unknown, source, why):
    """同规格的共用一份网格。"""
    if key not in SHARED:
        P = Build()
        build(P)
        o = N._make(P, name, '门', (0, 0, 0), sure, unknown, source)
        o.data.name = 'ME_门_'+key
        SHARED[key] = o.data
    else:
        o = bpy.data.objects.new(name, SHARED[key])
        B.COLL['门'].objects.link(o)
        o['依据'], o['可信度'], o['未核实'], o['版本'] = source, sure, unknown, TAG
    assert o.name == name, (o.name, name)
    o[REVIEW] = why
    o.matrix_world = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0))+Vector(origin))@Matrix.Rotation(turn, 4, 'Z')
    MADE.add(name)
    return o


SURE = {CLASS: '位置和洞宽按一层平面；样式、分扇和开启方向按照片，分扇尺寸误差约 0.05 m', STORE: '洞宽和分扇按一层平面，样式按照片', WC: '位置按一层平面；中楼和长廊一层有照片，框顶由照片量得',
        SHAFT: '位置和合页侧按一层平面；长廊中段两樘有照片，离地和门顶由照片量得', STAIR: '位置按一层平面，没有照片', CELLAR: '位置、扇数和开向按一层平面，没有照片'}
OPENQ = {CLASS: '一层没有 2022 年以后拍到门开着的照片，开向按 2024、2025 年其他教室；五金为简化件', STORE: '小扇平时是否固定未知；五金为简化件', WC: '南楼、北楼的同类门没有照片，样式照推；五金为简化件',
         SHAFT: '其余三处没有照片，样式照推；五金为简化件', STAIR: '二至五层有没有这樘门未核实；样式和颜色照教室门推定', CELLAR: '样式和颜色为推定'}
SRC = {CLASS: f'{PLAN}；{SW}；{JX(2, 21, 26, 27, 28)}', STORE: f'{PLAN}；{SW}；{JX(21)}；{SNOW}', WC: f'{PLAN}；{YARD}', SHAFT: f'{PLAN}；{YARD}', STAIR: PLAN, CELLAR: PLAN}
WHY = {CLASS: '两扇等宽改为一大一小，改往教室里开，框改成与门扇同色', STORE: '洞宽 1.01 改 1.48 m，单扇改为一大一小两扇', WC: '去掉亮窗，改黑框浅灰门扇，框顶 2.30 m，黑框盖出洞口两侧', SHAFT: '两小扇改单扇，去掉亮窗，离地 0.22 m',
       STAIR: '只改颜色和五金，位置和开向不变', CELLAR: '去掉亮窗，改棕灰色实心门'}


def doors(k):
    for no, b, kind, axis, r, p in D.doors(k):
        c = p['cls']
        s0, s1 = r[:2] if axis == 'x' else r[2:]
        d0, d1 = r[2:] if axis == 'x' else r[:2]
        lo, hi = B.sill(kind, k)
        w, h, deep = round(s1-s0, 3), round(hi-lo, 3), round(d1-d0, 3)
        out = p['swing']
        face, mid = d1 if out > 0 else d0, (s0+s1)/2
        turn = {('x', 1): 0, ('x', -1): pi, ('y', 1): -pi/2, ('y', -1): pi/2}[axis, out]
        flip = {0: 1, pi: -1, -pi/2: -1, pi/2: 1}[turn]       # 局部 +x 对应的墙向坐标正负
        org = (mid, face, F[k]+lo) if axis == 'x' else (face, mid, F[k]+lo)
        name = f'JX_{B.FLOORS[k]}_{no}'
        rest = (SURE[c] if k == 0 else f'{B.COPY}；{SURE[c]}', OPENQ[c], SRC[c], WHY[c])
        glazed = c in (CLASS, STORE, STAIR)
        f, cap = {WC: (.055, .07), SHAFT: (.03, .03)}.get(c, (.05, .05))
        side = out if (b, no[-3:]) == ('南楼', 'M17') else -out      # 走廊在墙的哪一面
        trim = D.trims(r, axis, side) if c == WC else (0., 0.)
        trim = trim if flip > 0 else trim[::-1]               # 换到局部 x 的小、大两侧
        mat, skin = {WC: (BLACK, PALE), SHAFT: (BROWN, BROWN), CELLAR: (BROWN, BROWN)}.get(c, (TAUPE, TAUPE))
        a, free = w/2, w-2*f
        top = HEAD if glazed else h-cap-.004
        big = p['main']*flip if c in NARROW else 0            # 大扇合页在局部哪一侧
        small = NARROW.get(c, 0)
        if p['leaves'] == 1:
            hg = p['hinge']*flip
            sides = [(hg*(a-f), -hg, free, True, '')]
        else:
            wide = lambda s: free/2 if not big else free-small if s == big else small
            sides = [(s*(a-f), -s, wide(s), not big or s == big, 'L' if s < 0 else 'R') for s in (-1, 1)]

        def frame(P):
            casing(P, w, h, deep, f, mat, HEAD if glazed else None, .12 if glazed else None, f if c == SHAFT else 0., cap)
            if c == WC:                                       # 黑框盖在走廊一面的墙上
                y = (.0155, .037) if side == out else (-deep-.037, -deep-.0155)
                for u, v in ((-a-trim[0], -a), (a, a+trim[1])):
                    if v-u > .02:
                        P.box(BLACK, u, v, *y, 0, h)
            if c == CLASS:                                    # 磁力锁，挂在横档下、大扇靠执手一侧、朝走廊一面
                e = -big
                x = big*(a-f)+e*(free-small)
                P.box(LIFT_STEEL, *sorted((x-e*.035, x-e*.255)), -.083, -.0492, HEAD-.045, HEAD+.0035)
        o = place(f'{D.NAMES[c]}框_{w:.3f}_{h:.2f}_{deep:.3f}_{big}_{trim[0]}_{trim[1]}_{side == out}', frame, name+'_门框', org, turn, *rest)
        o['类别'], o['开度'] = D.NAMES[c], 0.
        o.id_properties_ui('开度').update(min=0., max=1., description='0 关闭，1 开 85 度')
        for x, hand, wide, main, tail in sides:
            wide = round(wide, 3)
            q = Matrix.Rotation(turn, 4, 'Z')@Vector((x, 0, 0))
            sash = lambda P: leaf(P, wide, hand, skin, top, f+.003 if c == SHAFT else .008, glazed and main, main, c == CLASS and main, BLACK if c == WC else STEEL, lo)
            e = place(f'{D.NAMES[c]}扇_{wide:.3f}_{top:.3f}_{hand}_{"大" if main else "小"}', sash, name+'_门扇'+tail, (org[0]+q.x, org[1]+q.y, org[2]), turn, *rest)
            e['类别'] = D.NAMES[c]
            base = e.matrix_world.to_euler('XYZ').z
            e.rotation_mode = 'XYZ'
            dr = e.driver_add('rotation_euler', 2).driver
            v = dr.variables.new()
            v.name, v.type = 'a', 'SINGLE_PROP'
            v.targets[0].id, v.targets[0].data_path = o, '["开度"]'
            dr.expression = f'{base:.7f}{"+" if hand > 0 else "-"}{SWING:.7f}*min(1,max(0,a))'
        if p.get('fit'):
            fit(k, name, p['fit'])


# ---------------------------------------------------------------- 班牌和门禁键盘，局部坐标：墙面在 y = 0，朝 +y 挑出
def rounded(y0, y1, z0, z1, r):
    """靠外两角倒圆的牌面轮廓，(y, z)。"""
    arc = lambda c, d, a0: [(c+r*cos(a0+pi/2*i/6), d+r*sin(a0+pi/2*i/6)) for i in range(7)]
    return [(y0, z0), *arc(y1-r, z0+r, -pi/2), *arc(y1-r, z1-r, 0), (y0, z1)]


def sign(P):
    z0, z1, reach = SIGN['z0'], SIGN['z1'], SIGN['out']
    P.box(REDS, -.012, .012, 0, .025, z0, z1)
    a, b = z0+.04, z1-.04
    plate = lambda m, ring, x0, x1: P.solid(m, [(x0, y, z) for y, z in ring], [(x1, y, z) for y, z in ring])
    plate(REDS, rounded(.025, reach, a, b, .06), -.008, .008)
    n = 4
    pitch = (b-a-.02)/n
    for s in (-1, 1):
        x0, x1 = sorted((s*.008, s*.0095))
        plate(WHITE, rounded(.098, reach-.012, a+.012, b-.012, .05), x0, x1)
        for i in range(n):                                    # 回纹
            y0, y1, u, v, t = .032, .090, a+.010+pitch*i+.008, a+.010+pitch*(i+1)-.008, .008
            m = (u+v)/2
            for q in ((y0, y1, v-t, v), (y1-t, y1, u+t, v-t), (y0+.018, y1, u, u+t), (y0+.018, y0+.018+t, u+t, m+t/2), (y0+.018+t, y1-.018, m-t/2, m+t/2)):
                P.box(WHITE, x0, x1, *q)


def keypad(P):
    w, h, t, z = KEY['w'], KEY['h'], KEY['t'], KEY['z']
    P.box(BLACK, -w/2, w/2, 0, t, z-h/2, z+h/2)
    P.box(GLASS, -.028, .028, t, t+.001, z+.045, z+.070)
    for i in range(4):
        for j in (-1, 0, 1):
            P.box(LIFT_STEEL, j*.022-.007, j*.022+.007, t, t+.002, z-.062+i*.024, z-.048+i*.024)


def fit(k, name, q):
    turn = 0 if q['out'] > 0 else pi
    y = q['y']+q['out']*SKIN
    if q['sign']:
        place('班牌', sign, name+'_班牌', (q['x']+q['to']*SIGN['d'], y, F[k]), turn, '样式和高度按照片，尺寸误差约 0.05 m', '按用户要求不写班级；只在南面前门拍到，北面后门没有放', JX(1, 21), '新增，牌面空白')
    place('门禁键盘', keypad, name+'_门禁键盘', (q['x']+q['to']*KEY['d'], y, F[k]), turn, '位置按照片', '按用户要求从简，按键为示意', f'{JX(1, 21)}；{SNOW}', '新增，简化件')


# ---------------------------------------------------------------- 长廊厕所高窗
class Turned:
    """把沿 x 的窗画成沿 y。"""

    def __init__(self, P):
        self.P = P

    def box(self, mat, s0, s1, d0, d1, z0, z1):
        self.P.box(mat, d0, d1, s0, s1, z0, z1)


def vents(k):
    P, n = Build(), 0
    lo, hi = (F[k]+v for v in B.sill('vent', k))
    for b, kind, axis, r, p in B.T.OPEN:
        if kind == 'vent':
            B.pane(Turned(P), r[2], r[3], r[0]+.05, r[0]+.12, lo, hi, 2, hi-.22 if k == 0 else 0)
            n += 1
    assert n == 2
    N.WHY['now'] = '新增，0.1.1 漏做'
    B.make(P, f'JX_{B.FLOORS[k]}_长廊_厕所高窗', '窗', (-16, 58.7, F[k]), '位置和高度由照片量得' if k == 0 else B.COPY, '北边一扇只拍到一小段，宽度按南边一扇；分格目测'+('' if k == 0 else '；窗顶按吊顶高度降到 2.60 m'), f'{YARD}；{PLAN}')


# ---------------------------------------------------------------- 文件
WALLS = {f'JX_{f}_{b}_{n}' for f in B.FLOORS for b in ('南楼', '中楼', '北楼', '长廊') for n in ('墙体与柱', '外廊墙砖与涂料')}
isdoor = lambda n: '_M' in n and n.rsplit('_', 1)[1] in ('门框', '门扇', '门扇L', '门扇R', '班牌', '门禁键盘')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for c in bpy.data.collections['教学楼'].children:
        B.COLL[c.name[3:]] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    old = {n for n in before if isdoor(n)}
    assert old == {o.name for o in B.COLL['门'].objects}, len(old)
    for n in old:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if not me.users:
            bpy.data.meshes.remove(me)
    materials()
    N.WHY['now'] = '门洞和高窗洞口变了，墙和饰面跟着重做'
    for k in range(5):
        B.walls(k, {})
        doors(k)
        vents(k)
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert set(N.CHANGED) <= WALLS, sorted(set(N.CHANGED)-WALLS)
    assert not N.REMOVED and len(N.ADDED) == 5, (N.REMOVED, N.ADDED)
    assert not [n for n in now if n.startswith('OLD_')]
    kinds = {}
    for n in now:
        if isdoor(n):
            t = n.rsplit('_', 1)[1][:2]
            kinds[t] = kinds.get(t, 0)+1
    log = dict(重做的墙=sorted(N.CHANGED), 新增高窗=sorted(N.ADDED), 门类对象=kinds, 新名字=len(now-before), 去掉的名字=len(before-now), 重算后相同=len(N.SAME), 网格份数=len(SHARED))
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    s['版本'] = f'{VERSION} | 三栋楼、东侧长廊、转角平台和地下楼梯口、二层平台、电梯、五座连桥；门、班牌和门禁键盘按实景'
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    print('COUNT', len(now), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
