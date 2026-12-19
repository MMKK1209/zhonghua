"""STREAM 6.3.1. Overhead pass for the 6.3 sample: stair head, north gallery and study.

Reads the checked-in V6.3 pair and writes a new V6.3.1 pair. Run with Blender 5.3:
  -- draft     draft previews only, no models saved
  -- saveonly  save both models, skip previews
  -- gpu       render with OptiX
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import DRAFT, ROOT, MODELS, TURN, world, material
from stream_v6_2 import Kit, sub
from stream_v6_3 import FFL, LEVEL, X, Y, DOORS

OUT = ROOT/'previews/V6_3_1'
GROUP = 'V6.3.1 | 2F 顶部与可见设备'
CEIL = 13.29            # underside of the V4 3F slab over the 2F gallery
DROP = CEIL-FFL         # 4.128 m from the 2F finish floor
PANEL = 3.491           # underside of the V6.3 study ceiling, above FFL
L, R = X(918)+.109, X(1043)-.109
S0, S1 = 48.32, 59.18
COLS = [27.5+3.2*k for k in range(9)]   # the V6.3 line-light columns
PHOTO = 'http://s.lingganlb.com/'
SRC = {
    'down': ('灵感LAB 30、31、33、35：中庭回廊底面成排明装筒灯',
             '类型照片直接可见。直径、高度、间距与位置为推定',
             '北廊和梯顶回廊无实景。沿 V6.3 线灯列位改为筒灯，V6.3 线灯无照片依据'),
    'fire': ('无。现有照片分辨率无法辨认喷淋头与烟感',
             '通用占位',
             '型号、间距、保护范围与系统均未核实，未按规范布置，只表现可见外观'),
    'exit': ('灵感LAB 29：远处 2F 走廊可见绿色疏散指示。样式沿用 V6.2 W01',
             '类型照片可见，位置为推定',
             '朝向、文字和图形为示意'),
    'emer': ('无', '通用占位', '应急照明的形式、位置和数量均未核实'),
    'gap': ('沿用 V6.1 首层墙顶暗缝做法', '推定', '顶墙交接的实际节点未核实'),
    'bridge': ('灵感LAB 29：3F 斜桥底为分块饰板，缝可见', '分块直接可见，1.2 m 模数为推定',
               '板材、缝宽与起止未核实'),
    'study': ('沿用 V6.3 研讨教室分格吊顶。V6.3.1 将吊灯对缝、风口居板，补边角线与窗头封板',
              '推定', '教室无实景。吊顶模数、灯具、风口与 V6.3 一样均为推定'),
}


def tag(o, key):
    o['依据'], o['可信度'], o['未核实'] = SRC[key]
    o['楼面 Z'] = LEVEL
    o['版本'] = 'V6.3.1'


def palette():
    mats = {}
    for key, name in [('light', 'V6.3 | 线灯扩散面'), ('steel', 'V6.2 | 亚光不锈钢'),
                      ('green', 'V6.2 | 疏散标志底板'), ('led', 'V6.2 | 指示灯'),
                      ('gap', 'V6.1 | 内凹阴缝'), ('paint', 'V6.1 | 矿物涂料 · 暖白'),
                      ('grid', 'V6.1 | 灰色填缝'), ('cream', 'V6.3 | 象牙白层压板'),
                      ('al', 'V6.2 | 深灰铝型材'), ('seam', 'V5 | 顶面板缝')]:
        mats[key] = bpy.data.materials[name]
    for key, name, color, rough, metal in [
            ('white', '白色喷涂铝', (.83, .83, .8), .38, .25),
            ('plastic', '白色阻燃塑料', (.86, .86, .83), .46, 0),
            ('bulb', '喷淋玻璃泡', (.62, .03, .02), .12, 0),
            ('status', '状态指示红', (.4, .01, .01), .3, 0)]:
        m = material(name, color, rough, metal)
        m.name = 'V6.3.1 | '+name
        mats[key] = m
    st = next(n for n in mats['status'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    st.inputs['Emission Color'].default_value = (1., .05, .03, 1.)
    st.inputs['Emission Strength'].default_value = 1.5
    return mats


def ray(p, d, dist):
    bpy.context.view_layer.update()
    s = bpy.context.scene
    dep = bpy.context.evaluated_depsgraph_get()
    hit, loc, n, _, o, _ = s.ray_cast(dep, world(Vector(p)), (TURN@Vector(d)).normalized(), distance=dist)
    if not hit:
        return None
    return o.name, TURN.transposed()@loc+Vector((70, -50, 0))


def emit(k, col, label, mats, key, x=0, y=0, z=FFL, angle=0, bevel=0):
    o = k.make(col, label, mats, bevel=bevel)
    o.name = o.data.name = 'GEO-V6.3.1 '+label
    o.location = world(Vector((x, y, z)))
    o.rotation_euler.z = math.radians(angle-15)
    tag(o, key)
    return o


def instances(proto, col, points, key, angle=0):
    """One shared mesh for every repeat. Points are (x, y, z) in site metres."""
    out = []
    for i, (x, y, z) in enumerate(points):
        o = proto if i == 0 else bpy.data.objects.new(f'{proto.name} {i:02d}', proto.data)
        if i:
            col.objects.link(o)
            tag(o, key)
        else:
            o.name = f'{proto.name} {i:02d}'
        o.location = world(Vector((x, y, z)))
        o.rotation_euler.z = math.radians(angle-15)
        out.append(o)
    return out


def strip_lines():
    """Keep the V6.3 dado. Drop the 18 unsupported line lights above 3 m."""
    o = bpy.data.objects['GEO-V6.3 北廊 | 线灯与墙裙']
    bm = bmesh.new()
    bm.from_mesh(o.data)
    top = [v for v in bm.verts if (o.matrix_world@v.co).z > FFL+3]
    assert len(top) == 18*16, len(top)
    bmesh.ops.delete(bm, geom=top, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o.name = o.data.name = 'GEO-V6.3 北廊 | 墙裙'
    o['V6.3.1'] = '18 条线灯无照片依据，已移除。改为明装筒灯，见「'+GROUP+'」'
    bpy.context.view_layer.update()


def ceiling_points():
    """Downlight, sprinkler and detector grid under the 3F slab, probed against the model."""
    # Stair-head gallery: west of the full-height V4 east partition at x 48.13, south of y 43.2.
    zone_a = lambda x: 39.3 <= x <= 48.0
    rows = {'down': [(x, y) for y in (44.95, 47.02) for x in COLS] +
                    [(x, y) for y in (40.9, 42.95) for x in COLS if zone_a(x)],
            'spr': [(x+1.6, 46.0) for x in COLS[:-1]] +
                   [(x+1.6, 41.9) for x in COLS if zone_a(x+1.6)],
            'smoke': [(x, 46.0) for x in COLS[::2]] + [(x, 41.9) for x in COLS[::2] if zone_a(x)]}
    for kind, pts in rows.items():
        for x, y in pts:
            up = ray((x, y, FFL+2.5), (0, 0, 1), 3)
            assert up and '3F | 主楼板' in up[0] and abs(up[1].z-CEIL) < .0005, (kind, x, y, up)
            down = ray((x, y, FFL+1), (0, 0, -1), 1.2)
            # Finished terrazzo or, beyond the V6.3 paving, the bare structural slab.
            assert down and LEVEL-.002 < down[1].z < FFL+.002, (kind, x, y, down)
    return rows


def downlight():
    k = Kit()
    k.rod('white', (0, 0, -.004), (0, 0, 0), .056, 32)
    k.rod('white', (0, 0, -.12), (0, 0, -.004), .05, 32)
    k.rod('light', (0, 0, -.1205), (0, 0, -.11), .041, 32)
    return k


def sprinkler():
    k = Kit()
    k.rod('steel', (0, 0, -.007), (0, 0, 0), .032, 24)
    k.rod('steel', (0, 0, -.016), (0, 0, -.007), .011, 16)
    for sx in (-1, 1):
        a, b = sorted((sx*.0075, sx*.0115))
        k.box('steel', a, b, -.003, .003, -.046, -.012)
    k.rod('bulb', (0, 0, -.041), (0, 0, -.017), .0026, 12)
    k.rod('steel', (0, 0, -.046), (0, 0, -.041), .004, 12)
    k.rod('steel', (0, 0, -.0485), (0, 0, -.0465), .016, 24)
    return k


def detector():
    k = Kit()
    k.rod('plastic', (0, 0, -.012), (0, 0, 0), .051, 32)
    k.rod('plastic', (0, 0, -.044), (0, 0, -.012), .046, 32)
    k.rod('plastic', (0, 0, -.0475), (0, 0, -.044), .03, 24)
    k.rod('status', (.034, 0, -.0448), (.034, 0, -.0438), .0028, 8)
    return k


def glyph(k, plane, side, z0):
    """Running figure and arrow from V6.2 W01, drawn in a sign plane."""
    def p(u, z):
        return plane(u, z)
    for a, c in [((.019, .1), (.04, .067)), ((.04, .067), (.075, .047)),
                 ((.04, .067), (.008, .042)), ((.028, .093), (-.008, .084)),
                 ((.028, .093), (.059, .098)), ((-.09, .08), (-.15, .08)),
                 ((-.15, .08), (-.127, .1)), ((-.15, .08), (-.127, .06))]:
        k.rod('led', p(a[0], z0+a[1]), p(c[0], z0+c[1]), .005, 8)
    k.rod('led', p(.019, z0+.114), side(p(.019, z0+.114)), .011)


def wall_sign():
    """W01 profile: housing proud of the wall on local -y, face at -0.048."""
    k = Kit()
    k.box('al', -.188, .188, -.045, -.008, 2.56, 2.72)
    k.box('green', -.18, .18, -.048, -.045, 2.567, 2.713)
    k.box('led', -.049, -.012, -.05, -.048, 2.59, 2.69)
    glyph(k, lambda u, z: (u, -.051, z), lambda q: (q[0], q[1]-.002, q[2]), 2.56)
    return k


def hanging_sign():
    """Double faced, hung on two rods, faces along the gallery (local x)."""
    k = Kit()
    k.box('al', -.016, .016, -.188, .188, 2.56, 2.72)
    for sx in (-1, 1):
        a, b = sorted((sx*.016, sx*.019))
        k.box('green', a, b, -.18, .18, 2.567, 2.713)
        a, b = sorted((sx*.019, sx*.021))
        k.box('led', a, b, .012, .049, 2.59, 2.69)
        glyph(k, lambda u, z, sx=sx: (sx*.022, -sx*u, z), lambda q, sx=sx: (q[0]+sx*.002, q[1], q[2]), 2.56)
    for y in (-.13, .13):
        k.rod('steel', (0, y, 2.72), (0, y, DROP-.006), .004, 12)
        k.rod('steel', (0, y, DROP-.006), (0, y, DROP), .018, 16)
    return k


def emergency():
    """Twin-spot wall unit, proud of the wall on local -y."""
    k = Kit()
    k.box('plastic', -.15, .15, -.07, 0, 2.6, 2.7)
    k.box('light', -.11, .11, -.0715, -.07, 2.62, 2.68)
    for sx in (-1, 1):
        k.rod('plastic', (sx*.09, -.07, 2.6), (sx*.09, -.1, 2.555), .026, 20)
        k.rod('light', (sx*.09, -.1, 2.555), (sx*.09, -.102, 2.552), .021, 20)
    k.rod('status', (0, -.0712, 2.612), (0, -.0722, 2.612), .003, 8)
    return k


def wall_runs(x0, x1, y0, step=.025):
    """Corridor-facing wall at ceiling height, sampled on +y from the gallery."""
    hits = []
    x = x0
    while x <= x1+1e-9:
        # Sample just below the 4.12 m paint skins so the strip sits on the finished face.
        h = ray((x, y0, FFL+DROP-.016), (0, 1, 0), 3.2)
        ok = h and ('V6.3.1' not in h[0] or '面层' in h[0]) and h[1].y < 49.25
        hits.append((x, round(h[1].y, 4) if ok else None))
        x += step
    runs = []
    for x, y in hits:
        if runs and runs[-1][2] == y and y is not None and abs(x-runs[-1][1]-step) < 1e-6:
            runs[-1][1] = x
        elif y is not None:
            runs.append([x, x, y])
    return runs


def shadow_gaps(col, mats):
    k = Kit()
    z0, z1 = DROP-.02, DROP
    count = 0
    runs = wall_runs(26.3, 54.2, 46.2)
    for i, (a, b, y) in enumerate(runs):
        # Refine each end against the wall return or opening jamb.
        def edge(xs, sign):
            h = ray((xs, y-.03, FFL+DROP-.01), (sign, 0, 0), .1)
            return h[1].x if h else xs+sign*.0125
        l, r = edge(a+.0125, -1), edge(b-.0125, 1)
        if r-l < .05:
            continue
        k.box('gap', l, r, y-.012, y, z0, z1)
        count += 1
        if i+1 < len(runs) and abs(runs[i+1][0]-b-.025) < 1e-6 and abs(runs[i+1][2]-y) > .02:
            # Return face between two wall planes, facing the deeper run.
            ya, yb = sorted((y, runs[i+1][2]))
            deeper_left = y > runs[i+1][2]
            xb = r if deeper_left else edge(runs[i+1][0]+.0125, -1)
            a2, b2 = (xb-.012, xb) if deeper_left else (xb, xb+.012)
            k.box('gap', a2, b2, ya-.012, yb-.012, z0, z1)
            count += 1
    # East partition of the stair-head gallery (V4 2F east wall, face at x 48.13).
    h = ray((46.0, 42.3, FFL+DROP-.016), (1, 0, 0), 3)
    assert h and abs(h[1].x-48.127) < .01, h
    xe = h[1].x
    ys = [y/40 for y in range(int(39.75*40), int(44.85*40)) if (lambda q: q and abs(q[1].x-xe) < .002)(
        ray((46.0, y/40, FFL+DROP-.016), (1, 0, 0), 3))]
    k.box('gap', xe-.012, xe, min(ys), max(ys), z0, z1)
    count += 1
    o = emit(k, col, '北廊 | 墙顶阴缝', mats, 'gap')
    return count, o


def door_heads(col, mats):
    """V6.3 left the 3 mm paint skin off above D21 and D22, so each head showed a
    vertical step. Carry the skin across both faces from the architrave to 4.12 m."""
    k = Kit()
    for _, a, b in DOORS:
        for sg in (-1, 1):
            face = Y(565)+sg*.095
            lo, hi = sorted([face, face+sg*.003])
            k.box('paint', X(a)-.045, X(b)+.045, lo, hi, 2.405, 4.12)
    o = emit(k, col, '教室门头 | 涂料面层补齐', mats, 'gap')
    o['依据'] = '与 V6.3 门侧墙面涂料面层同厚、同标高'
    return o


def bridge_seams(col, mats):
    """1.2 m joints across the flat soffit of the 3F and 4F diagonal bridges."""
    k = Kit()
    total = 0
    for name in ['GEO-V5 3F | 斜桥 · 箱梁与面层', 'GEO-V5 4F | 斜桥 · 箱梁与面层']:
        o = bpy.data.objects[name]
        mw = o.matrix_world
        to_local = lambda p: TURN.transposed()@(mw@p)+Vector((70, -50, 0))
        bottoms = [f for f in o.data.polygons
                   if (mw.to_3x3()@f.normal).normalized().z < -.999 and f.area > 4]
        assert bottoms, name
        for f in bottoms:
            poly = [to_local(o.data.vertices[i].co) for i in f.vertices]
            z = poly[0].z
            assert all(abs(p.z-z) < .001 for p in poly), name
            n = len(poly)
            # Convex outline check, then joints perpendicular to the longest edge.
            cross = [((poly[(i+1) % n]-poly[i]).cross(poly[(i+2) % n]-poly[(i+1) % n])).z for i in range(n)]
            assert all(c > -1e-6 for c in cross) or all(c < 1e-6 for c in cross), (name, cross)
            e = max(range(n), key=lambda i: (poly[(i+1) % n]-poly[i]).length)
            axis = (poly[(e+1) % n]-poly[e]).normalized()
            axis.z = 0
            axis.normalize()
            perp = Vector((-axis.y, axis.x, 0))
            ts = [p.dot(axis) for p in poly]
            lo, hi = min(ts), max(ts)
            t = lo+((hi-lo) % 1.2)/2+1.2
            while t < hi-.3:
                # Clip the line {q: q·axis = t} to the outline.
                pts = []
                for i in range(n):
                    a, b = poly[i], poly[(i+1) % n]
                    da, db = a.dot(axis)-t, b.dot(axis)-t
                    if da*db < 0:
                        pts.append(a+(b-a)*(da/(da-db)))
                if len(pts) == 2:
                    p0, p1 = sorted(pts, key=lambda q: q.dot(perp))
                    p0, p1 = p0+perp*.02, p1-perp*.02
                    w = axis*.004
                    ring = [Vector((q.x, q.y, z-.002)) for q in (p0-w, p1-w, p1+w, p0+w)]
                    if (ring[1]-ring[0]).cross(ring[2]-ring[1]).z < 0:
                        ring.reverse()
                    k.solid(ring, [q+Vector((0, 0, .0015)) for q in ring], axis)
                    k.ids.extend(['seam']*6)
                    total += 1
                t += 1.2
    o = emit(k, col, '斜桥底 | 分块缝', mats, 'bridge', z=0)
    return total, o


def study_ceiling(col, mats):
    """Rebuild the V6.3 study ceiling: same grid, lights on joints, grilles in panels."""
    old = bpy.data.objects['GEO-V6.3 教室 | 吊顶、风口与线灯']
    data = old.data
    bpy.data.objects.remove(old)
    bpy.data.meshes.remove(data)
    k = Kit()
    b = k.box
    b('grid', L, R, S0, S1, PANEL+.018, PANEL+.059)
    px, py = (R-L)/10, (S1-S0)/12
    for i in range(10):
        for j in range(12):
            x, y = L+px*i, S0+py*j
            b('paint', x+.004, x+px-.004, y+.004, y+py-.004, PANEL, PANEL+.018)
    # Perimeter L angle on the three walls and the new window head closure.
    faces = {'w': X(918)+.104, 'e': X(1043)-.104, 's': Y(565)+.098}
    b('white', faces['w'], L+.018, S0-.024, S1, PANEL-.007, PANEL)
    b('white', faces['w'], faces['w']+.003, S0-.024, S1, PANEL-.007, PANEL+.024)
    b('white', R-.018, faces['e'], S0-.024, S1, PANEL-.007, PANEL)
    b('white', faces['e']-.003, faces['e'], S0-.024, S1, PANEL-.007, PANEL+.024)
    b('white', faces['w']+.003, faces['e']-.003, faces['s'], S0+.018, PANEL-.007, PANEL)
    b('white', faces['w']+.003, faces['e']-.003, faces['s'], faces['s']+.003, PANEL-.007, PANEL+.024)
    b('paint', faces['w']+.003, faces['e']-.003, S1, 59.211, PANEL-.007, DROP)
    b('white', faces['w']+.003, faces['e']-.003, S1-.018, S1, PANEL-.007, PANEL)
    lamp_x = [L+px*i for i in (2, 5, 8)]
    for x in lamp_x:
        for y in [49.69, 52.405, 55.12, 57.835]:
            for s in (-1, 1):
                k.rod('al', (x, y+s*.747, 3.105), (x, y+s*.747, PANEL+.005), .005, 8)
                k.rod('cream', (x, y+s*.747, PANEL-.029), (x, y+s*.747, PANEL), .036)
            b('cream', x-.092, x+.092, y-1.01, y+1.01, 3.043, 3.109)
            b('light', x-.081, x+.081, y-.99, y+.99, 3.036, 3.043)
    vents = [(L+px*(i+.5), S0+py*(j+.5)) for i in (3, 6) for j in (3, 8)]
    for x, y in vents:
        b('al', x-.24, x+.24, y-.31, y+.31, PANEL-.019, PANEL)
        for i in range(19):
            t = y-.301+i*.032
            b('cream', x-.245, x+.245, t, t+.02, PANEL-.030, PANEL-.014)
    o = emit(k, col, '教室 | 吊顶、边角线与窗头封板', mats, 'study', bevel=.001)
    spr = [(L+px*(i+.5), S0+py*(j+.5)) for i in (1, 5, 8) for j in (1, 4, 7, 10)]
    smoke = [(L+px*4.5, S0+py*3.5), (L+px*4.5, S0+py*8.5)]
    return o, lamp_x, vents, spr, smoke


def devices(col, mats, study_spr, study_smoke):
    rows = ceiling_points()
    made = {}
    for key, kit, pts, src in [
            ('筒灯', downlight(), [(x, y, CEIL) for x, y in rows['down']], 'down'),
            ('喷淋头', sprinkler(), [(x, y, CEIL) for x, y in rows['spr']] +
                                   [(x, y, FFL+PANEL) for x, y in study_spr], 'fire'),
            ('感烟探测器', detector(), [(x, y, CEIL) for x, y in rows['smoke']] +
                                     [(x, y, FFL+PANEL) for x, y in study_smoke], 'fire')]:
        proto = emit(kit, col, '顶部 | '+key, mats, src, z=0)
        made[key] = instances(proto, col, pts, src)
    # Exit signs: above the two study doors inside, and two hung in the gallery.
    face = Y(565)+.098
    sign = emit(wall_sign(), col, '疏散指示 | 教室门内', mats, 'exit')
    pts = [(X((a+b)/2), face-.008, FFL) for _, a, b in DOORS]
    made['门内疏散'] = instances(sign, col, pts, 'exit', angle=180)
    hung = emit(hanging_sign(), col, '疏散指示 | 北廊吊挂', mats, 'exit')
    made['吊挂疏散'] = instances(hung, col, [(31.5, 46.0, FFL), (49.5, 46.0, FFL)], 'exit')
    # Emergency lights: study south wall between the doors, gallery north wall.
    unit = emit(emergency(), col, '应急照明 | 壁装', mats, 'emer')
    h = ray((36.0, 47.5, FFL+2.65), (0, 1, 0), 3)
    assert h and abs(h[1].y-49.206) < .01, h
    em = instances(unit, col, [(43.6, face, FFL)], 'emer', angle=180)
    twin = bpy.data.objects.new(unit.name.replace(' 00', ' 01'), unit.data)
    col.objects.link(twin)
    twin.location = world(Vector((36.0, h[1].y, FFL)))
    twin.rotation_euler.z = math.radians(-15)
    tag(twin, 'emer')
    made['应急照明'] = em+[twin]
    return made


def studio():
    col = bpy.data.collections['V5 | 中庭相机与展示补光']
    cams = {}
    for label, eye, target, lens in [
            ('Corridor', (29.6, 45.95, 10.78), (40.5, 46.35, 12.75), 20),
            ('Soffit', (43.4, 40.3, 10.75), (47.6, 45.2, 13.25), 17),
            ('Ceiling', (40.0, 49.25, 10.7), (45.6, 56.6, 12.62), 17),
            ('Junction', (45.95, 56.85, 11.86), (47.7, 58.85, 12.63), 26),
            ('Doorhead', (47.25, 44.1, 10.72), (47.1, 48.05, 13.05), 19)]:
        o = bpy.data.objects.new('V6.3.1 | '+label, bpy.data.cameras.new('V631_'+label))
        col.objects.link(o)
        o.location = world(Vector(eye))
        o.rotation_euler = (world(Vector(target))-o.location).to_track_quat('-Z', 'Y').to_euler()
        o.data.lens, o.data.clip_start = lens, .015
        cams[label] = o
    return cams


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_3.blend')), use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    parent = bpy.data.collections['V5 | 2F 中庭实景细化']
    group = sub(parent, GROUP)
    mats = palette()
    strip_lines()
    door_heads(group, mats)
    gaps, _ = shadow_gaps(group, mats)
    seams, _ = bridge_seams(group, mats)
    _, lamp_x, vents, spr, smoke = study_ceiling(bpy.data.collections['V6.3 | 北侧教室样板'], mats)
    made = devices(group, mats, spr, smoke)
    cams = studio()
    counts = {k: len(v) for k, v in made.items()}
    print('V6.3.1', stem, 'gap strips', gaps, 'bridge seams', seams, counts)
    s.name = stem+' V6.3.1'
    s['版本'] = 'V6.3.1 | 二层样板顶部与可见设备'
    note = ('V6.3.1 在 V6.3 样板内补齐顶部：北廊和梯顶回廊的明装筒灯、喷淋头、感烟探测器、'
            '疏散指示、应急照明与墙顶阴缝，斜桥底分块缝，教室吊顶对缝、边角线与窗头封板。\n'
            'V6.3 北廊 18 条线灯无照片依据，已改为筒灯。喷淋、烟感、应急照明为通用占位，'
            '未按规范布置。依据与可信度写在各对象的自定义属性中。\n'
            '照片：灵感LAB 项目页 29–35（侯博文摄）。1F 中庭顶面留待后续版本。\n'
            '选择 V6.3.1 | Corridor、Soffit、Ceiling、Junction、Doorhead 检查。'
            'V5 | 中庭相机与展示补光 内的面光为展示补光，可关闭以检查材质。')
    bpy.data.texts.new('关于模型 | V6.3.1').write(note)
    if stem == 'STREAM':
        s.camera = cams['Corridor']
        for a in bpy.context.screen.areas:
            if a.type == 'VIEW_3D':
                a.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_3_1/'+stem+'_custom.png'
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_3_1.blend')), compress=True)
    if stem != 'STREAM' or 'saveonly' in sys.argv:
        return
    if 'gpu' in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
        s.cycles.device = 'GPU'
    s.render.use_persistent_data = True
    s.cycles.samples = 6 if DRAFT else 32
    s.render.resolution_percentage = 48 if DRAFT else 100
    fills = [o for o in bpy.data.collections['V5 | 中庭相机与展示补光'].objects if o.type == 'LIGHT']
    shots = [(n, c, False) for n, c in cams.items()] + [('Corridor_NoFill', cams['Corridor'], True)]
    for name, cam, nofill in shots:
        if 'only' in sys.argv and name not in sys.argv:
            continue
        for o in fills:
            o.hide_render = nofill and 'V6.3' in o.name
        s.camera = cam
        s.frame_set(1)
        s.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)
    for o in fills:
        o.hide_render = False


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True, parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
