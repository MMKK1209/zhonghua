"""中华中学储物柜资产两款:教学楼储物间的蓝白柜、体育馆外走道的白柜。Blender 5.3 后台生成。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/lockers.py
参数:-- save 只写模型,沿用已有预览图;-- shots 只出图;-- draft 出低采样草图,不写模型。
再写机位名只渲染那几张,如 -- shots Hero Lock,可以分两个进程并行。
单位米。原点在墙根地面、柜子中线,墙面为 y=0,朝 -Y 伸出。柜门在每扇门的右前竖棱上转,绕 Z 转正角打开。
尺寸由照片反算,脚本在仓库外 references/储物柜/反算脚本。
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_set as C
import restroom_set as S
from restroom_set import X, Y, Z

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT/'models/lockers'
ASSETS, GLB = HOME/'assets', HOME/'glb'
OUT = ROOT/'previews/Lockers'
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
DRAFT, SAVE, SHOOT = 'draft' in ARGS, 'save' in ARGS, 'shots' in ARGS
S.DRAFT = DRAFT
SHOTS = {k for k in ARGS if k[:1].isupper()}
CATALOG = '8e4a7c52-1d3f-4b96-a0c7-5f92b61d7e34'
T = .018                                   # 门厚
OPEN = 110                                 # 开门角度上限

# 每组:列数、列距、深、高(排放间距)、门的下沿和上沿、材质代号
SPEC = {
    '蓝白': dict(en='LockerBlueWhite', n=3, pitch=.32, d=.36, h=.75, z0=.030, z1=.721, body='shell', kinds=('A', 'B')),
    '白': dict(en='LockerWhite', n=2, pitch=.42, d=.42, h=1.45, z0=.062, z1=1.418, body='steel', kinds=('',)),
}
CLIP = '抖音“华雨视界”《高二期中答疑进行中》2024-11-06(references/储物柜 cw01 至 cw10),教学楼储物间'
SRC = {
    '蓝白': (CLIP+';锁、空白名牌、不写号码、柜门可开由用户 2026-12-30 确定',
             '直接可见:一组 3 列 2 层、两组叠成 4 层、蓝白逐格交替、顶盖和槽、名牌框、四位拨轮锁和旋钮。'
             '照片反算:列宽 0.32(±0.03)、叠放总高 1.50(±0.06)、深 0.36(±0.05)m。'
             '推定:塑料材质、柜内、柜背、合页、锁舌、开门角度。'),
    '白': ('抖音高一篮球联赛 2026-05(references/食堂体育馆 ex02);用户 2026-12-30 确认运动场是这一款',
           '直接可见:白色、上下两层、门左侧竖拉手、上层门左上有一道深色短缝。'
           '照片估算:总高 1.45(±0.12)、列宽 0.42(±0.04)m。'
           '推定:两列一组、钢板材质、深 0.42 m、底座、短缝的用途、柜内、柜背、合页。'),
}
OPENISSUE = {'蓝白': '厂家、型号、材质、实测尺寸;锁的品牌;各层各间是否同款;2024-11 以后有没有更换。',
             '白': '厂家、型号、材质、实测尺寸;有没有锁;照片较模糊,细部看不清。'}
srgb = C.srgb
PALETTE = {
    'shell': ('柜体 · 白塑料(可换色)', srgb(226, 223, 216), .46, 0), 'white': ('柜门 · 白(可换色)', srgb(222, 219, 212), .42, 0),
    'blue': ('柜门 · 蓝(可换色)', srgb(92, 130, 140), .42, 0), 'trim': ('名牌框和锁 · 白塑料', srgb(240, 240, 238), .32, 0),
    'card': ('名牌空白卡', srgb(226, 226, 224), .7, 0), 'dark': ('拨轮和孔 · 黑', srgb(20, 20, 22), .4, 0),
    'metal': ('锁芯 · 银色', srgb(190, 191, 192), .28, 1.), 'steel': ('白柜 · 白喷塑钢板(可换色)', srgb(218, 217, 210), .40, 0),
    'handle': ('白柜拉手 · 灰', srgb(112, 114, 113), .38, .3),
}


def materials():
    mats = {}
    for k, (name, color, rough, metal) in PALETTE.items():
        m = bpy.data.materials.new('储物柜 | '+name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        mats[k] = m
    return mats


class Build(S.Build):
    def mesh(self, name, mats):
        me = bpy.data.meshes.new('ME_'+name)
        self.bm.to_mesh(me)
        self.bm.free()
        for k in self.keys:
            me.materials.append(mats[k])
        me.set_sharp_from_angle(angle=math.radians(38))
        for f in me.polygons:
            if f.area > .004:
                f.use_smooth = False       # 大平面不参与平滑
        return me

    def box(self, key, x0, x1, y0, y1, z0, z1, r=.0015):
        """近景带小圆角,远景是六面体。y0、y1 任意先后。"""
        y0, y1 = sorted((y0, y1))
        if self.low:
            self.rings(key, [[Vector((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (z0, z1)])
        else:
            self.block(key, x0, x1, y0, y1, z0, z1, r)

    def pad(self, key, outline, y0, y1, r):
        """x-z 面里的轮廓,从 y0(里)凸到 y1(外,更小),外沿倒角。"""
        P = [Vector((p[0], p[1])) for p in outline]
        c = sum(P, Vector((0, 0)))/len(P)
        w, h = (max(abs(p[i]-c[i]) for p in P) for i in (0, 1))
        ring = lambda y, s: [Vector((c.x+(p.x-c.x)*(1-s/w), y, c.y+(p.y-c.y)*(1-s/h))) for p in P]
        self.rings(key, [ring(y0, 0), ring(y1, 0)] if self.low else [ring(y0, 0), ring(y1+r, 0), ring(y1, r)])

    def frame(self, key, x0, x1, z0, z1, t, y0, y1):
        """矩形框,截面是矩形,中间真的空。"""
        R = lambda i, y: [Vector((x, y, z)) for x, z in ((x0+i, z0+i), (x1-i, z0+i), (x1-i, z1-i), (x0+i, z1-i))]
        c = .0008
        L = [R(0, y0), R(0, y1), R(t, y1), R(t, y0)] if self.low else [R(0, y0), R(0, y1+c), R(c, y1), R(t-c, y1), R(t, y1+c), R(t, y0)]
        m = len(L)
        self.part(key, [v for q in L for v in q], [(i*4+j, i*4+(j+1) % 4, (i+1) % m*4+(j+1) % 4, (i+1) % m*4+j) for i in range(m) for j in range(4)])


def rows(s):
    """两层门的下沿和高度,中间留 3 mm 缝。"""
    h = (s['z1']-s['z0']-.003)/2
    return [(s['z0'], h), (s['z0']+h+.003, h)]


def leaves(s):
    """每扇门:(层, 列, 转轴位置, 宽, 高)。"""
    half = s['n']*s['pitch']/2-.0005
    w = 2*half/s['n']
    return [(r, i, Vector((-half+(i+1)*w-.0012, -s['d']+.0015, z)), w-.0024, h)
            for r, (z, h) in enumerate(rows(s)) for i in range(s['n'])]


def body(b, s):
    """柜体。实体板拼成,里面是空格子;比排放间距各小 1 mm,叠放和并排都留 1 mm 细缝,没有重合面。"""
    k, half, H, D = s['body'], s['n']*s['pitch']/2-.0005, s['h']-.001, s['d']
    front = -D+.0015+T+.001                # 柜体前沿,门背后留 1 mm
    top, base = s['z1']+.0015, s['z0']-.0015
    t = .010
    white = k == 'steel'
    b.box(k, -half, half, -.0005, -D, H-.014, H, .002)                                # 顶盖
    b.box(k, -half+.001, half-.001, front, -D+.003, top, H-.0148, .0012)         # 顶盖下的横条,和顶盖之间是一道槽
    if white:                                                                         # 底横条,白柜往里收在两块侧板之间
        b.box(k, -half+.009, half-.009, -D+.045, -D+.030, 0, base-.001, .0015)
    else:
        b.box(k, -half+.001, half-.001, front, -D+.002, 0, base, .0015)
    for q in (-1, 1):                                                                 # 侧板
        x = sorted((q*(half-.001), q*(half-.001-t)))
        b.box(k, *x, -.0005, front, .0003, H-.0135, .0008)
    b.box(k, -half+.006, half-.006, -.0015, -.0085, .004, H-.012, .0008)              # 背板
    b.box(k, -half+.0066, half-.0066, -.004, front+.0006, base-.010, base+.0015, .0008) # 底板
    if b.low:
        return
    (z0, h), (z1, _) = rows(s)
    mid = (z0+h+z1)/2
    for i in range(1, s['n']):                                                        # 竖隔板
        x = -half+2*half*i/s['n']
        b.box(k, x-t/2, x+t/2, -.0045, front+.0012, base-.005, H-.0125, .0008)
    b.box(k, -half+.0055, half-.0055, -.005, front+.0018, mid-t/2, mid+t/2, .0008)      # 层板


def lock(b, x, z):
    """四位拨轮锁。x 为中线,z 为锁板上沿。"""
    w, h, t = .030, .086, .011
    b.pad('trim', [(p.x+x, p.y+z-h/2) for p in C.rounded(-w/2, w/2, -h/2, h/2, .004, b.n(4, 1))], .0005, -t, .0015)
    for i in range(4):
        c = z-.015-i*.0112
        if b.low:
            continue
        b.box('dark', x-.0060, x+.0060, -t+.002, -t-.0003, c-.0046, c+.0046, .0002)       # 窗口
        b.tube('dark', [(x-.0042, -t+.0035, c), (x+.0042, -t+.0035, c)], Z, .0052, .0052, 14)  # 拨轮,露出 1.7 mm
    if b.low:
        b.box('dark', x-.0055, x+.0055, -t+.002, -t-.0008, z-.055, z-.010)
    c = Vector((x, -t+.001, z-.070))
    b.lathe('trim', c, -Y, [(.0125, 0), (.0125, .005), (.0108, .007), (.0108, .0165), (.0095, .018)] if not b.low else [(.0115, 0), (.0115, .018)], b.n(28, 8))
    if not b.low:
        b.disc('metal', c-Y*.0175, -Y, .0066, .0015, .0004, 22)
        b.box('dark', x-.0008, x+.0008, c.y-.0185, c.y-.01925, c.z-.0036, c.z+.0036, .0001)    # 钥匙孔


def leaf(b, style, color, w, h, upper=True):
    """一扇门。转轴在右前竖棱:x 从 -w 到 0,y 从 0(正面)到 T(背面)。"""
    key = color if style == '蓝白' else 'steel'
    b.box(key, -w, 0, 0, T, 0, h, .0025)
    if style == '蓝白':
        x, z, W, H = -w+.030, h-.016, .130, .047
        b.frame('trim', x, x+W, z-H, z, .0075, .0005, -.0045)
        b.box('card', x+.0070, x+W-.0070, .0005, -.0012, z-H+.0070, z-.0070, .0002)
        lock(b, -w+.056, h-.134)
    else:
        x, L = -w+.045, .26
        z = h*.5-L/2+(-.01 if upper else .03)
        b.box('handle', x-.0065, x+.0065, -.020, -.028, z, z+L, .002)
        for q in (z+.020, z+L-.020):
            b.box('handle', x-.0045, x+.0045, .0005, -.0205, q-.006, q+.006, .001)
        if upper:
            b.box('dark', -w+.035, -w+.125, .001, -.0004, h-.042, h-.035, .0001)
    if b.low:
        return
    for q in (.22, .78):                                                              # 门背的合页座
        b.box(key, -.046, -.018, T-.001, T+.003, h*q-.018, h*q+.018, .0008)
    lx, lz = (-w+.056, h-.204) if style == '蓝白' else (-w+.045, h*.5)
    b.box('metal', lx-.024, lx+.007, T-.001, T+.0035, lz-.006, lz+.006, .0006)        # 锁舌


def is_blue(kind, r, i):
    """A 型上排蓝白蓝,B 型上排白蓝白。r 为 1 是上排。"""
    return ((r+i) % 2 == 1) == (kind == 'A')


def tag(o, style, text):
    o['依据'], o['可信度'] = SRC[style]
    o['未核实'] = OPENISSUE[style]
    o['说明'] = text


def asset(mats, style, kind, lod, cache):
    """一组柜子放在一个集合里。近景柜门是单独对象,远景全部合并。"""
    s, tagname = SPEC[style], style+kind
    c = S.collection(f'储物柜_{tagname}_LOD{lod}')
    if lod:
        b = Build(low=True)
        body(b, s)
        for r, i, p, w, h in leaves(s):
            n = len(b.bm.verts)
            leaf(b, style, 'blue' if is_blue(kind, r, i) else 'white', w, h, r == 1)
            b.bm.verts.ensure_lookup_table()
            for v in b.bm.verts[n:]:
                v.co += p
        o = bpy.data.objects.new(f'SM_储物柜_{tagname}_LOD1', b.mesh(f'储物柜_{tagname}_LOD1', mats))
        c.objects.link(o)
        tag(o, style, '远景版,柜门合并,打不开。')
        return c, [o]
    if style not in cache:
        b = Build()
        body(b, s)
        cache[style] = b.mesh(f'储物柜_{style}_柜体_LOD0', mats)
    o = bpy.data.objects.new(f'SM_储物柜_{tagname}_柜体_LOD0', cache[style])
    c.objects.link(o)
    tag(o, style, f'两组叠放时上面一组抬高 {s["h"]:.2f} m;并排间距 {s["n"]*s["pitch"]:.2f} m。' if style == '蓝白' else f'并排间距 {s["n"]*s["pitch"]:.2f} m,不叠放。')
    parts = [o]
    for r, i, p, w, h in leaves(s):
        color = ('blue' if is_blue(kind, r, i) else 'white') if style == '蓝白' else '上' if r else '下'
        if (style, color) not in cache:
            b = Build()
            leaf(b, style, color, w, h, r == 1)
            cache[style, color] = b.mesh(f'储物柜_{style}_柜门{dict(blue="蓝", white="白").get(color, color)}_LOD0', mats)
        d = bpy.data.objects.new(f'SM_储物柜_{tagname}_柜门_{"下上"[r]}{i+1}_LOD0', cache[style, color])
        c.objects.link(d)
        d.parent = o
        d.location = p
        d.lock_location = True, True, True
        d.lock_rotation = True, True, False
        tag(d, style, f'绕 Z 转 0 到 {OPEN}° 打开。')
        parts.append(d)
    return c, parts


def make(style):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mats, cache = materials(), {}
    made = {(k, lod): asset(mats, style, k, lod, cache) for k in SPEC[style]['kinds'] for lod in (0, 1)}
    S.purge()
    bpy.context.view_layer.update()
    for (k, lod), (_, parts) in made.items():
        print(f'{style}{k} LOD{lod}: {len(parts)} 个对象,{S.tris(parts)} 三角面')
    return mats, made


# ── 出图 ─────────────────────────────────────────────

# 照片 14.2 秒的机位(references/储物柜/反算脚本/cw01_定尺寸后机位.py),房间坐标。
MATCH = dict(f=1329.7, yaw=-.533, pitch=-.1008, roll=-.038, p=(1.3555, -9.0409, 1.3232), x=.038, y=-6.9747)
VIEWS = {  # 款、摆法、机位、目标、焦距、尺寸、曝光
    'Hero': ('蓝白', 'row', (-2.1, -3.7, 1.55), (.05, -.15, .74), 50, (1500, 1100), .1),
    'Front': ('蓝白', 'pair', (0, -6, .75), (0, 0, .75), 110, (1300, 1000), .1),
    'Lock': ('蓝白', 'one', (-.62, -.98, .74), (-.35, -.36, .60), 60, (1300, 1000), .1),
    'Inside': ('蓝白', 'open', (-.35, -1.75, 1.05), (.03, -.2, .42), 42, (1300, 1000), .25),
    'Back': ('蓝白', 'back', (1.7, 2.3, 1.5), (0, -.18, .7), 50, (1200, 1000), .1),
    'LOD1': ('蓝白', 'far', (-2.1, -3.7, 1.55), (.05, -.15, .74), 50, (1500, 1100), .1),
    'Match': ('蓝白', 'match', None, None, None, (1920, 1080), .35),
    'White': ('白', 'row', (-1.9, -4.0, 1.5), (.05, -.15, .72), 50, (1500, 1100), .1),
    'WhiteInside': ('白', 'open', (-.5, -2.3, 1.5), (.05, -.2, .72), 42, (1100, 1100), .25),
    'WhiteLOD1': ('白', 'far', (-1.9, -4.0, 1.5), (.05, -.15, .72), 50, (1500, 1100), .1),
}


def layout(style, how):
    """返回 (型, 远近, 变换, {门序号: 角度})。"""
    s = SPEC[style]
    w, h, blue = s['n']*s['pitch'], s['h'], style == '蓝白'
    at = lambda i, lv=0: Matrix.Translation((i*w, 0, lv*h))
    if how == 'one':
        return [(s['kinds'][0], 0, at(0), {})]
    if how == 'open':
        return [(s['kinds'][0], 0, at(0), {1: 100, 2: 70, 5: 95} if blue else {1: 80, 4: 100})]
    if how == 'pair':
        return [('A', 0, at(0), {}), ('B', 0, at(0, 1), {})]
    if how == 'back':
        return [('A', 0, at(0), {}), ('A', 0, at(0, 1), {})]
    if how == 'match':
        base = Matrix.Translation((MATCH['x']-s['d'], MATCH['y'], 0)) @ Matrix.Rotation(math.pi/2, 4, 'Z')
        return [(k, 0, base @ at(i+.5, lv), {}) for lv, row in enumerate(('BBAA', 'ABBA')) for i, k in enumerate(row)]
    lod = int(how == 'far')
    if not blue:
        return [('', lod, at(i-1), {} if lod or i != 1 else {3: 60}) for i in range(3)]
    return [(k, lod, at(i-1, lv), {} if lod or (i, lv) != (1, 1) else {2: 65}) for lv, row in enumerate(('BAA', 'ABA')) for i, k in enumerate(row)]


def shots(style, made):
    """临时场景里摆好拍照,拍完全部删掉。"""
    S.OUT = OUT
    keep = {o for _, parts in made.values() for o in parts}
    for name, (st, how, p, q, lens, size, ev) in VIEWS.items():
        if st != style or (SHOTS and name not in SHOTS):
            continue
        sc = bpy.data.scenes.new('棚')
        S.cycles(sc, 160).inputs[1].default_value = .6
        cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
        cam.data.clip_start = .02
        sc.collection.objects.link(cam)
        sc.camera = cam
        for kind, lod, M, turn in layout(style, how):
            _, parts = made[kind, lod]
            for i, o in enumerate(parts):
                d = bpy.data.objects.new('摆放', o.data)
                sc.collection.objects.link(d)
                d.matrix_world = M @ (Matrix.Translation(o.location) if i else Matrix()) @ Matrix.Rotation(math.radians(turn.get(i, 0)), 4, 'Z')
        def sheet(pts, rgb):
            m = bpy.data.materials.new('棚底')
            m.use_nodes = True
            bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            bs.inputs['Base Color'].default_value = (*srgb(*rgb), 1)
            bs.inputs['Roughness'].default_value = .7
            me = bpy.data.meshes.new('棚')
            me.from_pydata(pts, [], [tuple(range(len(pts)))])
            me.materials.append(m)
            sc.collection.objects.link(bpy.data.objects.new('棚', me))
        if how == 'match':
            x = MATCH['x']-SPEC[style]['d']-.002
            sheet([(-3, -12, 0), (4, -12, 0), (4, 0, 0), (-3, 0, 0)], (196, 190, 178))
            sheet([(x, -12, 0), (x, 0, 0), (x, 0, 3.3), (x, -12, 3.3)], (222, 222, 218))
            sheet([(-3, 0, 0), (4, 0, 0), (4, 0, 3.3), (-3, 0, 3.3)], (222, 222, 218))
            sheet([(0, -.01, 0), (1.48, -.01, 0), (1.48, -.01, 2.12), (0, -.01, 2.12)], (128, 116, 108))
            for y in (-7.5, -4.2, -1.5):
                S.lamp(sc.collection, (1.0, y, 3.2), (1.0, y, 0), 1.0, 36)
            c = MATCH
            F = Vector((math.sin(c['yaw'])*math.cos(c['pitch']), math.cos(c['yaw'])*math.cos(c['pitch']), math.sin(c['pitch'])))
            R = F.cross(Z).normalized()
            U = R.cross(F)
            R, U = R*math.cos(c['roll'])+U*math.sin(c['roll']), U*math.cos(c['roll'])-R*math.sin(c['roll'])
            cam.matrix_world = Matrix.Translation(c['p']) @ Matrix((R, U, -F)).transposed().to_4x4()
            cam.data.lens = c['f']/1920*36
            sc.view_settings.exposure = ev
            sc.render.resolution_x, sc.render.resolution_y = size
            sc.render.image_settings.file_format = 'JPEG'
            sc.render.image_settings.quality = 92
            sc.render.filepath = str(OUT/'Match.jpg')
            bpy.ops.render.render(write_still=True, scene=sc.name)
        else:
            sheet([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], (150, 153, 156))
            if how != 'back':
                sheet([(-30, .001, 0), (30, .001, 0), (30, .001, 12), (-30, .001, 12)], (176, 179, 182))
            f = -1 if how == 'back' else 1
            t = Vector((0, -.2, .7))
            S.lamp(sc.collection, (-2.4*f, -3.2*f, 3.0), t, 1.8, 120, True)
            S.lamp(sc.collection, (3.0*f, -2.6*f, 1.9), t, 1.6, 60, True)
            S.shoot(sc, cam, name+'.jpg', p, q, lens, size, ev)
        bpy.data.scenes.remove(sc)
        for o in [o for o in bpy.data.objects if o not in keep]:
            bpy.data.objects.remove(o)
        for w in list(bpy.data.worlds):
            bpy.data.worlds.remove(w)
        S.purge()
        print('出图', name)
    bpy.context.view_layer.update()


def save(style, made):
    s = SPEC[style]
    names = {'A': 'A 型,上排蓝白蓝。', 'B': 'B 型,上排白蓝白。', '': '两列一组。'}
    icon = {('蓝白', 0): 'Hero', ('蓝白', 1): 'LOD1', ('白', 0): 'White', ('白', 1): 'WhiteLOD1'}
    for (k, lod), (c, parts) in made.items():
        c.asset_mark()
        c.asset_data.description = ('近景,柜门能打开。' if not lod else '远景,柜门合并。')+names[k]
        c.asset_data.catalog_id = CATALOG
        for t in ('储物柜', '中华中学'):
            c.asset_data.tags.new(t)
        png = OUT/(icon[style, lod]+'.jpg')
        if png.exists():
            with bpy.context.temp_override(id=c):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=str(png))
        hide = lod == 1 or k == 'B'        # 打开文件时只显示一组近景
        S.layer(c.name).hide_viewport = hide
        c.hide_render = hide
    S.purge()
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{s["en"]}.blend'), compress=True)
    for (k, lod), (c, parts) in made.items():
        S.layer(c.name).hide_viewport = False
    bpy.context.view_layer.update()
    for (k, lod), (c, parts) in made.items():
        for q in bpy.context.scene.objects:
            q.select_set(q in parts)
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'{s["en"]}{"_"+k if k else ""}_LOD{lod}.glb'), use_selection=True, export_extras=True, export_animations=False)


def main():
    for p in (ASSETS, GLB, OUT):
        p.mkdir(parents=True, exist_ok=True)
    for style in SPEC:
        if SHOTS and not any(VIEWS[k][0] == style for k in SHOTS):
            continue
        _, made = make(style)
        if not SAVE:
            shots(style, made)
        if not (DRAFT or SHOOT):
            save(style, made)
    if not (DRAFT or SHOOT):
        (HOME/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CATALOG}:储物柜:储物柜\n', encoding='utf-8')


if __name__ == '__main__':
    main()
