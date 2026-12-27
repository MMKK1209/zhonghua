"""校园围墙的可复用零件：标准柱、宽柱、普通跨、圆徽跨，另拼一段三跨样板。不改全校模型。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/fence_set.py             生成 models/blender/Fence_Set.blend
blender -b ... -P scripts/fence_set.py -- preview                                                        出预览和照片对照图

尺寸由 references/操场/dy05（2024-12 航拍）按 photo_field_0_4_2.py 的机位反算后取整，不是实测。
坐标：x 沿围墙，y 垂直围墙，z=0 是校内一侧地面。每个零件的原点在自己长度的正中。
校徽描线引用 gate_plan_0_7_0.py（西大门南墩，xd05），网格工具引用 gate_parts_0_7_0.py。
"""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
BLEND = ROOT/'models/blender/Fence_Set.blend'
OUT = ROOT/'previews/Fence_Set'

import gate_parts_0_7_0 as P
import gate_plan_0_7_0 as G
from laolao_parts_0_6_0 import Shape

# ---------------------------------------------------------------- 尺寸（米）
STD, WIDE, THICK, BAY = .5, 1., .6, 4.5                       # 柱宽、宽柱宽、柱厚、跨净宽。柱中距 5.0
COL_TOP, DEEP = 2.65, -.6                                    # 柱顶；地面以下多伸 0.6
GROOVE = (.015, .010)                                        # 凹槽宽、深
WALL, COPING = (.10, .60), (.13, .59, .65)                   # 基座半厚、顶；压顶半厚、底、顶
RAIL_TOP, RAIL_BOTTOM = (2.26, 2.30), (.76, .80)
POST, POST_TOP = (.05, .03), 2.38                            # 跨中立柱半宽、半厚、顶
GAP_POST, GAP_COL, SPACES = .03, .03, 16                     # 栏片到立柱、到石柱的缝；每片 16 格
PITCH = (BAY/2-GAP_COL-POST[0]-GAP_POST-.04)/SPACES        # 竖杆间距
CLIPS = (.85, 2.02)                                          # 连接件高度
BADGE_Z, BADGE_R, BADGE_D = 1.52, .25, .045                  # 圆牌中心高、半径、半厚
STONE, CAP, RAIL, BLACK, LENS, MAROON, WHITE = ('WQ_石材_围墙浅色', 'WQ_石材_围墙压顶', 'WQ_金属_围墙深灰', 'WQ_金属_柱灯黑',
                                                'WQ_玻璃_柱灯磨砂', 'WQ_涂料_校徽深红', 'WQ_涂料_校徽白')
LENGTH = {'标准柱': STD, '宽柱': WIDE, '普通跨': BAY, '圆徽跨': BAY}
PATTERN = ('宽柱', '圆徽跨', '标准柱', '普通跨', '标准柱', '普通跨')      # 样板段，长 15.5，可首尾相接
NOTE = {'标准柱': '宽按 dy05 反算；厚 0.6、侧面不开槽为推定', '宽柱': '宽按 dy05 反算；三道凹槽照 jx05；厚 0.6 为推定；多久出现一根没有核实',
        '普通跨': '竖杆间距约 130 由 dy05 量得；杆件粗细、连接件形状为推定', '圆徽跨': '圆牌直径和高度按 dy05 反算；内容按西大门校徽，照片里只看得出色块；两面相同为推定'}


# ---------------------------------------------------------------- 材质
def materials():
    def new(name, rgb, rough, metal=0., spots=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (*rgb, 1)
        p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rough, metal
        m.diffuse_color, m.roughness, m.metallic = (*rgb, 1), rough, metal
        m['依据'], m['未核实'] = '照片目测', '颜色由照片目测，没有引擎贴图'
        if spots:
            uv, s, t, r = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexNoise', 'ValToRGB'))
            uv.uv_map = P.UV
            s.inputs['Scale'].default_value = (P.PITCH,)*3
            t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 1/.03, 3
            for e, q, k in zip(r.color_ramp.elements, (.32, .70), (1-spots, 1+spots)):
                e.position, e.color = q, (*(c*k for c in rgb), 1)
            for a, b in ((uv.outputs[0], s.inputs[0]), (s.outputs[0], t.inputs['Vector']), (t.outputs[0], r.inputs[0]), (r.outputs[0], p.inputs['Base Color'])):
                nt.links.new(a, b)

    new(STONE, (.56, .54, .49), .75, spots=.09)
    new(CAP, (.63, .62, .58), .7, spots=.06)
    new(RAIL, (.075, .080, .086), .42, .3)
    new(BLACK, (.035, .036, .038), .45, .3)
    new(LENS, (.72, .71, .66), .35)
    new(MAROON, (.155, .016, .024), .45)
    new(WHITE, (.80, .80, .78), .5)


# ---------------------------------------------------------------- 零件
def block(S, mat, x, y, z):
    S.slab(mat, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], *z)


def lamp(S, z):
    """六角柱灯：窄颈、上大下小的磨砂灯罩、宽檐钟形顶、顶珠。照 cc08、jx05。"""
    hexa = lambda r, h: [(r*cos(pi*k/3), r*sin(pi*k/3), z+h) for k in range(6)]
    S.lathe(BLACK, (0, 0, z), [(.075, -.01), (.075, .014), (.034, .03), (.026, .05), (.034, .068)], 12)
    S.rings(BLACK, [hexa(.045, .062), hexa(.092, .076), hexa(.092, .088)])
    S.rings(LENS, [hexa(.082, .084), hexa(.132, .268)])
    for a, b in zip(hexa(.084, .080), hexa(.135, .270)):
        S.beam(BLACK, a, b, .013, .013)
    S.rings(BLACK, [hexa(.182, .262), hexa(.185, .270), hexa(.182, .280), hexa(.128, .312), hexa(.092, .350), hexa(.066, .395), hexa(.030, .435), hexa(.020, .448)])
    S.lathe(BLACK, (0, 0, z), [(.004, .440), (.016, .448), (.020, .462), (.014, .476), (.003, .482)], 10)


def column(width):
    S = Shape()
    a, b, (g, d) = width/2, THICK/2, GROOVE
    xs = [-a+width*k/round(width/.25) for k in range(1, round(width/.25))]      # 每 250 一道槽
    ring = [(-a, -b)]
    for x in xs:
        ring += [(x-g/2, -b), (x-g/2, -b+d), (x+g/2, -b+d), (x+g/2, -b)]
    ring += [(a, -b), (a, b)]
    for x in xs[::-1]:
        ring += [(x+g/2, b), (x+g/2, b-d), (x-g/2, b-d), (x-g/2, b)]
    S.slab(STONE, ring+[(-a, b)], DEEP, COL_TOP)
    lamp(S, COL_TOP)
    return S


def slim(e):
    """返回一个先简化轮廓再做薄片的 plate，e 是轮廓单位下的允许偏差。圆牌只有 0.5 m，用不着西大门那么密的点。"""
    import numpy as np

    def plate(S, mat, loops, place, d0, d1):
        l = [P.simplify(np.array(q, float), e) for q in loops]
        PLATE(S, mat, [q for q in l if len(q) > 2], place, d0, d1)
    return plate


PLATE = P.plate


def badge(S):
    """跨中圆牌：深红外圈、白环、白底、深红校徽，两面都做。"""
    k = BADGE_R/G.BADGE['r']
    disc = lambda r, n=48: [(r*cos(2*pi*i/n), r*sin(2*pi*i/n)) for i in range(n)]
    S.rings(MAROON, [[(x*q, d, BADGE_Z+y*q) for x, y in disc(BADGE_R)] for d, q in ((-BADGE_D, .985), (-BADGE_D+.005, 1.), (BADGE_D-.005, 1.), (BADGE_D, .985))])
    for s in (-1, 1):
        put = lambda x, y, d, s=s: (-s*x, s*d, BADGE_Z+y)      # 从外面看过去 x 都朝右
        f = BADGE_D
        for a, b in (G.BADGE_RINGS['白外圈'], G.BADGE_RINGS['白内圈']):
            n = 48
            r = [[put(x, y, d) for x, y in disc(BADGE_R*q, n)] for q, d in ((a, f-.002), (b, f-.002), (b, f+.003), (a, f+.003))]
            S.add(WHITE, [p for q in r for p in q], [(i*n+j, i*n+(j+1) % n, ((i+1) % 4)*n+(j+1) % n, ((i+1) % 4)*n+j) for i in range(4) for j in range(n)])
        S.rings(WHITE, [[put(x, y, d) for x, y in disc(BADGE_R*G.BADGE_RINGS['白底'])] for d in (f-.002, f+.0025)])
        q = lambda x, y, d: put((x-610)/1244*k, -(y-697)/1244*k, d)
        for p in G.GLYPH_RED:
            P.plate(S, MAROON, [p], q, f+.001, f+.006)
        for l in P.contour_groups(G.GLYPH_WHITE):
            slim(2.)(S, WHITE, l, q, f+.004, f+.009)
        P.plate = slim(.0004)                                 # P.word 里面调用的也是它
        for ch, a, out in [(c, a, 1) for c, a in G.BADGE_TEXT]+[(c, a, -1) for c, a in G.BADGE_YEAR]:
            t = radians(a)
            u, v = (sin(t)*out, -cos(t)*out), (cos(t)*out, sin(t)*out)
            r = BADGE_R*(.822 if out > 0 else .815)
            P.word(S, WHITE, ch, 'STXINGKA.TTF', (.185 if not ch.isdigit() else .165)*k, lambda x, y, d: put(r*cos(t)+u[0]*x+v[0]*y, r*sin(t)+u[1]*x+v[1]*y, d), f-.002, f+.003)
        P.plate = PLATE
        for a in G.STARS:
            t = radians(a)
            P.plate(S, WHITE, [[(BADGE_R*.815*cos(t)+x*k, BADGE_R*.815*sin(t)+y*k) for x, y in G.sstar(.066)]], put, f-.002, f+.003)


def bay(emblem, length=BAY, over=0.):
    """length 是两柱之间的净长，短跨只减竖杆根数，间距不变。over 用在转角：两端多插进柱子的长度。"""
    S = Shape()
    h = length/2
    block(S, STONE, (-h-.02-over, h+.02+over), (-WALL[0], WALL[0]), (DEEP+.02, WALL[1]))          # 两端插进柱子 2 cm
    block(S, CAP, (-h-.015-over, h+.015+over), (-COPING[0], COPING[0]), COPING[1:])
    px, py = POST
    block(S, RAIL, (-px, px), (-py, py), (COPING[2]-.01, POST_TOP))
    block(S, RAIL, (-px-.006, px+.006), (-py-.006, py+.006), (POST_TOP-.005, POST_TOP+.01))
    block(S, RAIL, (-.08, .08), (-.055, .055), (COPING[2]-.005, COPING[2]+.01))
    for z in CLIPS:
        for y in ((-.036, -.017), (.017, .036)):              # 夹住立柱两边栏片的扁铁
            block(S, RAIL, (-.15, .15), y, (z-.015, z+.015))
    for s in (-1, 1):
        a, b = px+GAP_POST, h-GAP_COL
        n = SPACES if length == BAY else max(2, round((b-a-.04)/PITCH))
        X = lambda u, v: tuple(sorted((s*u, s*v)))
        for z in (RAIL_BOTTOM, RAIL_TOP):
            block(S, RAIL, X(a-.002, b+.002), (-.021, .021), z)
        for j in range(n+1):
            w = .02 if j in (0, n) else .016 if j == n//2 else .009
            c = a+.02+(b-a-.04)*j/n
            y = .019 if w > .01 else .009
            block(S, RAIL, X(c-w, c+w), (-y, y), (RAIL_BOTTOM[0]+.01, RAIL_TOP[1]-.01))
        for z in CLIPS:                                       # 栏片到石柱
            block(S, RAIL, X(b-.01, h+.005+over), (-.015, .015), (z-.02, z+.02))
            block(S, RAIL, X(h-.008, h+.006+over), (-.04, .04), (z-.04, z+.04))
    if emblem:
        badge(S)
    return S


# ---------------------------------------------------------------- 拼接
def run(col, parts, start=(0, 0, 0), angle=0., pattern=PATTERN, tag='段'):
    """从 start 起沿 angle（弧度）方向依次排零件，返回末端位置。共用网格，不复制。"""
    x, y, z = start
    for i, k in enumerate(pattern):
        q = LENGTH[k]
        o = bpy.data.objects.new(f'WQ_{tag}_{i+1:02d}_{k}', parts[k].data)
        o.location, o.rotation_euler = (x+cos(angle)*q/2, y+sin(angle)*q/2, z), (0, 0, angle)
        o['依据'] = parts[k]['依据']
        o['可信度'], o['未核实'] = parts[k]['可信度'], parts[k]['未核实']
        col.objects.link(o)
        x, y = x+cos(angle)*q, y+sin(angle)*q
    return x, y, z


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1.
    materials()
    kit, seg = bpy.data.collections.new('WQ_零件'), bpy.data.collections.new('WQ_样板段')
    sc.collection.children.link(kit)
    sc.collection.children.link(seg)
    parts, x = {}, 0.
    for k in LENGTH:
        S = column(LENGTH[k]) if '柱' in k else bay(k == '圆徽跨')
        o = bpy.data.objects.new('WQ_'+k, S.mesh('ME_围墙_'+k))
        kit.objects.link(o)
        o.location = (x+LENGTH[k]/2, 4., 0)
        x += LENGTH[k]+1.
        o['依据'] = 'dy05（2024-12 航拍）反算；jx05（2024-10）、cc08（2026-11）、ref_00（约 2022）对照；校徽照西大门 xd05'
        o['可信度'], o['未核实'], o['长度'] = '照片反算后取整，非实测', NOTE[k], LENGTH[k]
        o.asset_mark()
        o.asset_data.description = f'沿 x 长 {LENGTH[k]} m，原点在正中，z=0 是校内地面。{NOTE[k]}'
        o.asset_data.tags.new('围墙')
        parts[k] = o
    run(seg, parts)
    seg['长度'] = sum(LENGTH[k] for k in PATTERN)
    seg.asset_mark()
    seg.asset_data.description = '三跨样板段，长 15.5 m，沿 x 首尾相接；最后一段末端补一根标准柱。原点在宽柱左边。'
    seg.asset_data.tags.new('围墙')
    for c in list(bpy.data.scenes):
        if c is not sc:                                       # 写字用的临时场景
            bpy.data.scenes.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    sc.render.engine = 'CYCLES'
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    for k, o in parts.items():
        o.data.calc_loop_triangles()
        print(k, len(o.data.loop_triangles), '三角面', tuple(round(v, 3) for v in o.dimensions))


# ---------------------------------------------------------------- 预览
def preview():
    import numpy as np
    import photo_field_0_4_2 as F
    from mathutils import Matrix, Vector
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    OUT.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    parts = {k: bpy.data.objects['WQ_'+k] for k in LENGTH}
    kit, seg = bpy.data.collections['WQ_零件'], bpy.data.collections['WQ_样板段']
    end = bpy.data.collections.new('收尾')
    sc.collection.children.link(end)
    run(end, parts, (seg['长度'], 0, 0), pattern=('标准柱',), tag='收尾')
    grass = bpy.data.materials.new('预览地面')
    grass.use_nodes = True
    p = next(n for n in grass.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (.16, .18, .11, 1), 1.
    me = bpy.data.meshes.new('预览地面')
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(grass)
    sc.collection.objects.link(bpy.data.objects.new('预览地面', me))
    w = sc.world = bpy.data.worlds.new('天光')
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    b.inputs[0].default_value, b.inputs[1].default_value = (.62, .74, .92, 1), .75
    sun = bpy.data.objects.new('太阳', bpy.data.lights.new('太阳', 'SUN'))
    sun.data.energy, sun.data.angle = 3.2, .01
    sc.collection.objects.link(sun)
    cam = sc.camera = bpy.data.objects.new('相机', bpy.data.cameras.new('相机'))
    sc.collection.objects.link(cam)
    sc.cycles.samples, sc.cycles.use_denoising = 32, True
    sc.view_settings.view_transform, sc.view_settings.exposure = 'AgX', .55
    sc.render.image_settings.file_format, sc.render.image_settings.quality = 'JPEG', 90

    def shot(name, at, to, lens, light, size=(1600, 900), ortho=0):
        cam.data.type, cam.data.sensor_fit = 'ORTHO' if ortho else 'PERSP', 'HORIZONTAL'
        cam.data.lens = lens
        if ortho:
            cam.data.ortho_scale = ortho
        cam.location = at
        cam.rotation_euler = (Vector(to)-Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        sun.rotation_euler = (-Vector(light)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.filepath = str(OUT/name)
        bpy.ops.render.render(write_still=True)

    kit.hide_render = True
    L = (-.5, -.8, .9)
    shot('Segment_Front.jpg', (8, -30, 1.72), (8, 0, 1.72), 50, L, (2000, 410), 16.6)
    shot('Segment_View.jpg', (-1.6, -6.4, 1.65), (5.6, 0, 1.35), 24, L)
    shot('Badge_Close.jpg', (3.05, -2.0, 1.6), (3.25, 0, 1.52), 50, L, (1200, 1000))
    shot('Lamp_Close.jpg', (5.0, -1.9, 2.75), (5.75, 0, 2.72), 50, L, (1200, 1000))
    shot('Clip_Close.jpg', (8.6, -1.1, 1.75), (8.22, 0, 2.0), 35, L, (1200, 1000))
    seg.hide_render = end.hide_render = True
    kit.hide_render = False
    shot('Kit.jpg', (6.5, -9.5, 3.4), (6.5, 4, 1.2), 32, L, (1800, 700))
    # 照片机位：按 dy05 反算的围墙线排 P0 至 P7，焦距和机位不变，镜头畸变在照片一侧消除
    kit.hide_render = True
    line = bpy.data.collections.new('照片段')
    sc.collection.children.link(line)
    a, d = np.array([-16.91, -216.32]), np.array([-.93596, -.35210])
    s = a-d*5.                                                # P0 东边缘
    run(line, parts, (*s, 0), float(np.arctan2(d[1], d[0])), ('标准柱', '圆徽跨', '标准柱', '普通跨', '标准柱', '普通跨', '宽柱', '圆徽跨', '标准柱', '普通跨', '标准柱', '普通跨', '标准柱'), '照片')
    c, ang, f = F.CAMERAS['dy05']
    r, dn, fw = F.axes(ang)
    cam.data.type, cam.data.sensor_width = 'PERSP', 36.
    cam.data.lens = f/F.W*36.
    cam.matrix_world = Matrix.Translation(c) @ Matrix((r, -dn, -fw)).transposed().to_4x4()
    sun.rotation_euler = (-Vector((.75, -.55, .55))).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = F.W*2, F.H*2
    sc.render.use_border = sc.render.use_crop_to_border = True      # 只渲染有围墙的上半幅
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = 0, .75, .55, 1
    sc.render.filepath = str(OUT/'Photo_dy05_Model.jpg')
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    preview() if 'preview' in sys.argv[sys.argv.index('--')+1 if '--' in sys.argv else len(sys.argv):] else build()
