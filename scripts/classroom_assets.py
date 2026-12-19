"""Build the self-contained classroom library from the delivered desk/chair file.
Blender 5.3 background mode. Geometry below is in mm, converted to metres on output.
"""
import math
import sys
from pathlib import Path

import blf
import bmesh
import imbuf
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_set as seats
import stream_v6

PACK = seats.BLEND.with_name('Classroom_Assets.blend')
OUT = seats.OUT.with_name('Classroom_Assets')
DRAFT = 'draft' in sys.argv
TILT = math.radians(15)
SCREEN = Vector((334, -128, 967))
SLOPE = Matrix.Rotation(-TILT, 3, 'X')
BOARD_Z = 1.00
TRAVEL = 2.13
LECTERN = '多媒体讲台'
BOARD = '组合白板'
SOURCE = '雨花校区 2022 启用报道、使用者教室实拍与操作面描述'
NOTES = {
    LECTERN: ('木纹围板、浅色柜身、黑色底座。教师左上角斜玻璃下嵌显示器。',
              '尺寸、15°倾角、键鼠、控制区、检修门与五金按同类讲台估算。'),
    BOARD: ('左侧希沃屏、米白书写板、金属外框与下托槽。',
            '尺寸、轨道剖面、活动板行程和背面安装件为推定。屏显为示意。'),
}


def wallpaper():
    """Original landscape for both replaceable screen surfaces."""
    width, height = 1280, 720
    y, x = np.mgrid[0:height, 0:width] / np.array([height, width])[:, None, None]
    rng = np.random.default_rng(47)
    sky = np.clip((y-.41)*1.9, 0, 1)[..., None]
    rgb = np.array([255., 209., 151.]) + sky * [-190, -89, 16]
    radius = np.hypot((x-.635)*16/9, y-.608)
    rgb += (28*np.exp(-radius*6))[..., None]
    rgb[radius < .062] = [255, 250, 216]
    for i in range(6):
        # Layered ridges, with atmospheric falloff towards each shoreline.
        u = x[0]
        ridge = .51 - .061*i + .13*np.abs(u-.64) + .054*np.cos(9*u+2*i)
        for scale in (8, 20, 50, 135, 420, 900):
            ridge += np.interp(u, np.linspace(0, 1, scale), rng.normal(0, .18/scale**.8, scale))
        mask = y < ridge
        color = np.array([168, 160, 151])-np.array([31, 17, 10])*i
        haze = np.clip((ridge-y)*7, 0, 1)[..., None]*[42, 43, 48]
        rgb[mask] = (color+haze)[mask]
    rgb += rng.normal(0, 1, (height, width, 1))
    rgba = np.ones((height, width, 4), np.float32)
    rgba[:, :, :3] = np.clip(rgb/255, 0, 1)
    im = bpy.data.images.new('课堂屏显 · 远山', width, height, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    return im


def keycaps():
    """One planar atlas shared by the keycaps, oriented towards +Y."""
    bitmap = imbuf.new((1024, 512))
    with bitmap.with_buffer(write=True) as buf:
        np.asarray(buf)[:] = (42, 45, 48, 255)
    def label(text, x, y):
        blf.size(0, 12 if len(text) > 1 else 16)
        w, h = blf.dimensions(0, text)
        blf.position(0, (590-x)*2-w/2, (297-y)*2-h/2, 0)
        blf.draw_buffer(0, text)
    with blf.bind_imbuf(0, bitmap):
        blf.color(0,.86,.87,.86,1)
        for i in range(13):
            label('Esc' if not i else f'F{i}', 540-i*27-(i//4)*6, 106)
        rows = [['`', *'1234567890-=', 'Back'],
                ['Tab', *'QWERTYUIOP[]', '|'],
                ['Caps', *"ASDFGHJKL;'", 'Enter'],
                ['Shift', *'ZXCVBNM,./', 'Shift'],
                ['Ctrl','Win','Alt','','Alt','Fn','Menu','Ctrl']]
        for i,(row,widths) in enumerate(zip(rows, KEY_WIDTHS, strict=True)):
            x = 553
            for text, size in zip(row,widths,strict=True):
                if text:
                    label(text,x-size*12+1,137+i*24)
                x -= size*24
        for i,row in enumerate((('Ins','Del','←'),('Home','End','↓'),('PgUp','PgDn','→'))):
            for j,text in zip((0,1,5),row):
                label(text,119+i*24,113+j*24)
        label('↑',143,209)
    im = bpy.data.images.new('键盘 · 键帽',1024,512,alpha=False)
    with bitmap.with_buffer() as buf:
        im.pixels.foreach_set((np.asarray(buf).astype(np.float32)/255).ravel())
    im.update()
    im.pack()
    return im


def materials():
    mats = {}

    def finish(key, name, color, rough=.42, metal=0):
        mat = bpy.data.materials.new('教室 | '+name)
        mat.use_nodes = True
        mat.diffuse_color = (*seats.srgb(*color), 1)
        shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Metallic'].default_value = metal
        shader.inputs['Roughness'].default_value = rough
        mats[key] = mat
        return shader

    finish('case', '暖白喷粉', (210, 210, 203), .39)
    finish('charcoal', '石墨灰', (40, 43, 46), .44)
    finish('rim', '屏框深灰', (22, 25, 29), .26)
    finish('felt', '黑色毛毡与密封条', (16, 19, 21), .81)
    finish('silver', '拉丝铝', (183, 185, 182), .30, .65)
    finish('rail', '香槟氧化铝', (176, 157, 125), .34, .67)
    finish('enamel', '象牙白烤漆板', (239, 236, 218), .29)
    finish('blue', '蓝色笔帽', (29, 71, 139))
    finish('red', '红色笔帽', (170, 40, 37))
    finish('led', '指示灯', (54, 181, 191), .24).inputs['Emission Strength'].default_value = .35
    glass = finish('glass', '斜面保护玻璃', (248, 253, 255), .055)
    glass.inputs['Transmission Weight'].default_value = 1
    glass.inputs['IOR'].default_value = 1.5
    mats['glass'].diffuse_color = (.30, .45, .56, .18)
    wood = stream_v6.texture(True)
    wood.name = '浅木纹 · 横向'
    pixels = np.empty(len(wood.pixels), dtype=np.float32)
    wood.pixels.foreach_get(pixels)
    rgb = pixels.reshape(-1, 4)[:, :3]
    rgb[:] = np.clip((rgb - [189/255, 140/255, 96/255])*.79 + [201/255, 157/255, 102/255], 0, 1)
    wood.pixels.foreach_set(pixels)
    wood.update()
    wood.pack()
    for key, name, color, im in [('oak', '浅木围板', (201, 157, 102), wood),
                                 ('key', '键帽丝印', (42,45,48), keycaps()),
                                 ('lcd', '屏显 · 可换图', (63, 112, 147), wallpaper())]:
        bs = finish(key, name, color, .2 if key == 'lcd' else .4)
        tree = mats[key].node_tree
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = im
        tex.location = (-460, 230)
        tree.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        if key == 'lcd':
            bs.inputs['Emission Strength'].default_value = .62
            tree.links.new(tex.outputs['Color'], bs.inputs['Emission Color'])
    return mats


class Parts(seats.Build):
    """Bevel closed components before joining them into independently reusable meshes."""

    def prism(self, key, bottom, top, radius=0, slope=False):
        # BMesh can reuse freed indices after a bevel. Work on an isolated solid
        # so a later slope transform can never move vertices of earlier parts.
        piece = seats.Build()
        piece.rings(key, [bottom, top])
        bm = piece.bm
        if radius and (not self.low or radius >= 4):
            segments = 1 if self.low or radius < 1.6 else 2
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=radius, segments=segments,
                            affect='EDGES', clamp_overlap=True)
        bm.verts.index_update()
        bm.normal_update()
        faces, uvs = [], []
        for face in bm.faces:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][axis]
            faces.append([v.index for v in face.verts])
            if key == 'key' and axis == 2:
                uvs.append([((590-v.co.x)/512, (297-v.co.y)/256) for v in face.verts])
            else:
                uvs.append([(v.co[a]/1250, v.co[b]/670) for v in face.verts])
        points = [SCREEN + SLOPE @ v.co if slope else v.co for v in bm.verts]
        self.part(key, points, faces, uvs)
        bm.free()

    def box(self, key, x0, x1, y0, y1, z0, z1, radius=0, slope=False):
        assert x0 < x1 and y0 < y1 and z0 < z1, (key, x0, x1, y0, y1, z0, z1)
        def ring(z):
            return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        self.prism(key, ring(z0), ring(z1), radius, slope)

    def disc(self, key, x, y, z, radius, depth, axis='Y'):
        d = Vector((0, depth, 0) if axis == 'Y' else (0, 0, depth))
        p = Vector((x, y, z))
        self.tube(key, [p, p+d], (1, 0, 0), radius, radius, self.n(20, 8))

    def finish(self, col, label, kind, mats):
        name = 'GEO-'+label+('_LOD1' if self.low else '_LOD0')
        mesh = bpy.data.meshes.new(name)
        self.bm.transform(Matrix.Scale(.001, 4))
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for key in self.keys:
            mesh.materials.append(mats[key])
        mesh.set_sharp_from_angle(angle=math.radians(33))
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj['依据'] = SOURCE
        obj['可信度'], obj['未核实'] = NOTES[kind]
        return obj


def display(parts, cx, cy, width, height, tilted=False):
    """Separate image surface with 0–1 UV. Board faces -Y, console faces the teacher at +Y."""
    def corner(u, v, depth):
        x, y = (u-.5)*width, (v-.5)*height
        if tilted:
            return SCREEN + SLOPE @ Vector((-x, y, depth))
        return (cx+x, -depth, cy+y)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    depth = -14 if tilted else 76
    points = [corner(u, v, z) for z in (depth-1, depth) for u, v in uv]
    faces = [(0,1,2,3), (4,5,6,7)]
    faces += [(i, (i+1)%4, (i+1)%4+4, i+4) for i in range(4)]
    coords = [(u, 1-v if tilted else v) for u,v in uv]
    parts.part('lcd', points, faces, [coords, coords]+[uv]*4)


def console(parts):
    # Glass, gasket and LCD are three separate layers. Local +Y runs downhill.
    b = parts.box
    b('charcoal', -272, 272, -161, 161, -61, -16, 3, True)
    b('rim', -267, 267, -157, 157, -16, -15, 0, True)
    display(parts, 0, 0, 488, 274.5, True)
    b('glass', -264, 264, -154, 154, -6, -1, .6, True)
    for s in (-1, 1):
        x, y = s*273, s*161
        b('case', x-8, x+8, -168, 168, -32, 1, 1.6, True)
        b('case', -265, 265, y-6, y+6, -31, 1, 1.4, True)
        b('felt', s*264.5-.5, s*264.5+.5, -155, 155, -16, -.7, 0, True)
        b('felt', -264, 264, s*154.5-.5, s*154.5+.5, -16, -.7, 0, True)
    # Side cheeks cut to the same slope. Rear bulkhead closes the student edge.
    for x in (53, 598):
        section = [(-288, 910), (34, 910), (34, 920), (-288, 1006)]
        parts.prism('case', [(x,y,z) for y,z in section], [(x+17,y,z) for y,z in section], 1)
    b('case', 53, 615, -310, -285, 907, 1006, 1.5)
    b('case', 53, 615, -322, -309, 907, 993, 1)


KEY_WIDTHS = [[1]*13+[2], [1.5]+[1]*12+[1.5], [1.8]+[1]*11+[2.2],
              [2.25]+[1]*10+[2.75], [1.25]*3+[6.25]+[1.25]*4]


def controls(parts):
    b = parts.box
    # Compact keyboard. Stepped row lengths, wider modifiers, space bar and arrow cluster.
    b('charcoal', 92, 577, 80, 258, 926, 938, 4)
    b('felt', 99, 570, 87, 251, 937, 939, .65)
    if not parts.low:
        for i, row in enumerate(KEY_WIDTHS):
            x, y = 553, 127+i*24
            for size in row:
                b('key', x-size*24+2, x, y, y+21, 938, 946, 1.4)
                x -= size*24
        for i in range(13):
            x = 529-i*27-(i//4)*6
            b('key', x, x+22, 98, 115, 938, 945, 1)
        for i in range(3):
            for j in (0, 1, 5) if i != 1 else (0, 1, 4, 5):
                x, y = 109+i*24, 103+j*24
                b('key', x, x+21, y, y+20, 938, 946, 1)
    else:
        for i in range(6):
            y = 101+i*24
            b('charcoal', 110, 554, y, y+21, 938, 946)
    # Mouse and thin fabric pad on the teacher's right.
    b('charcoal', -190, 52, 54, 286, 926, 929, 1.2)
    rings = []
    for z, scale, dy in [(929,.88,0), (934,1,0), (949,.98,0), (961,.75,10), (966,.36,18)]:
        rings.append([(-52+34*scale*math.cos(a), 170+dy+56*scale*math.sin(a), z)
                      for a in np.linspace(0, math.tau, parts.n(24, 10), endpoint=False)])
    parts.rings('rim', rings)
    parts.tube('silver', [(-56,144,958), (-48,144,958)], (0,1,0), 10, 9, parts.n(18,8))
    if not parts.low:
        b('felt', -53, -51, 119, 142, 948, 959, .7)
    # Recessed control panel and two USB sockets, positions estimated.
    b('silver', -256, -15, -276, -152, 926, 931, 2)
    b('charcoal', -251, -20, -271, -157, 930, 932, .8)
    for x in (-218, -182, -146, -110):
        for y in (-240, -196):
            b('rim', x-14, x+14, y-14, y+14, 932, 934, .9)
            b('led' if x == -110 and y == -240 else 'case', x-7, x+7, y-1, y+1, 934, 934.2)
    parts.disc('silver', -57, -218, 932, 21, 11, 'Z')
    parts.disc('charcoal', -57, -218, 943, 18, 1, 'Z')
    b('case', -58, -56, -234, -225, 944, 944.2)
    for x in (-242, -215):
        b('silver', x-10, x+10, -125, -114, 926, 928, .7)
        b('felt', x-8, x+8, -123, -116, 928, 928.3)
        b('blue', x-6, x+6, -122, -120, 928.3, 928.5)


def lectern(col, mats, low):
    p = Parts(low)
    b = p.box
    b('charcoal', -657,657,-313,311,0,78,3)
    b('felt', -666,666,-320,318,74,86,1.5)
    b('case', -686,686,-335,304,84,832,4)
    # Flat student-facing doors and teacher-facing equipment cabinet.
    b('charcoal', -681,681,304,312,90,812,1)
    for left, right in [(-679,-158),(-155,260),(263,679)]:
        b('case', left,right,312,332,94,808,2)
        center = (left+right)/2
        x = right-52 if left < 0 else left+52
        b('silver', x-12,x+12,332,336,545,674,1.5)
        b('charcoal', x-8,x+8,336,337,551,668,.4)
        b('silver', x-6,x+6,337,341,565,652,1.7)
        p.disc('silver', x,332,710,10,4)
        b('rim', x-1.1,x+1.1,336,337,705,715)
        if not low:
            for i in range(-7, 8):
                vent = center+18*i
                b('charcoal', vent-2.8,vent+2.8,332,332.6,137,198,.26)
    b('felt', -665,665,-336,-335,111,795)
    for side in (-1,1):
        x = 332*side
        b('case', x-330,x+330,-340,-336,114,792,1.5)
    if not low:
        for x in (-642,642):
            for z in (141,765):
                p.disc('silver', x,-341,z,4,1.1)
                b('charcoal', x-2,x+2,-341.3,-341,z-.5,z+.5)
    # Mitred silhouette at the top: oak surround with a step down towards the teacher.
    b('felt', -688,688,-337,333,810,820,2)
    b('case', -695,695,-341,344,818,893,3)
    b('oak', -700,700,-360,-335,815,1068,3)
    b('oak', -678,678,-335,-316,888,1064,2)
    for x in (-700,678):
        section = [(-335,815),(360,815),(360,953),(278,953),(237,970),
                   (-178,970),(-219,984),(-255,1068),(-335,1068)]
        p.prism('oak', [(x,y,z) for y,z in section], [(x+22,y,z) for y,z in section], 3)
    b('case', -678,678,36,359,893,926,3)
    b('case', -678,53,-316,36,893,926,1)
    b('case', 615,678,-316,36,893,926,1)
    b('case', 53,615,28,36,893,926,1)
    b('silver', -672,672,344,347,871,875,1)
    p.finish(col, '讲台 · 围板与柜体', LECTERN, mats)
    p = Parts(low)
    console(p)
    p.finish(col, '讲台 · 斜玻璃与内嵌屏', LECTERN, mats)
    p = Parts(low)
    controls(p)
    p.finish(col, '讲台 · 键鼠与控制区', LECTERN, mats)


def brand(col, mats):
    # Small raised lettering from the reference photograph.
    curve = bpy.data.curves.new('下框铭牌', 'FONT')
    curve.body = 'seewo'
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.size = .032
    curve.extrude = .00025
    curve.resolution_u = 5
    label = bpy.data.objects.new('GEO-屏幕下框铭牌', curve)
    col.objects.link(label)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(label)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000001)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for loop in f.loops:
            loop[uv].uv = loop.vert.co.xy
    bm.to_mesh(mesh)
    bm.free()
    bpy.data.objects.remove(label, do_unlink=True)
    bpy.data.curves.remove(curve)
    mesh.materials.append(mats['charcoal'])
    mesh.transform(Matrix.Translation((-1.19, -.0812, .088)) @ Matrix.Rotation(math.pi/2,4,'X'))
    obj = bpy.data.objects.new('GEO-希沃下框铭牌_LOD0', mesh)
    col.objects.link(obj)
    obj['依据'] = '使用者提供的电子屏特写'
    obj['可信度'] = '位置可见，字形近似。'


def panel(p, x0, x1, z0, z1, front, back, trim):
    b = p.box
    b('enamel', x0+trim,x1-trim,front,back,z0+trim,z1-trim,1.4)
    for x in (x0,x1-trim):
        b('rail', x,x+trim,front-2,back,z0,z1,1.5)
    for z in (z0,z1-trim):
        b('rail', x0+trim,x1-trim,front-2,back,z,z+trim,1.3)


def interactive_screen(p):
    b = p.box
    b('charcoal', -2190,-190,-69,-18,60,1230,5)
    b('rim', -2187,-193,-75,-69,62,1228,2)
    display(p, -1190, 655, 1910, 1074.375)
    b('silver', -2186,-194,-81,-74,61,114,2)
    b('silver', -2186,-194,-80,-74,1202,1229,2)
    for x in (-2190,-201):
        b('silver', x,x+11,-80,-55,60,1230,1.6)
    b('rim', -1211,-1169,-82,-80,1203,1227,.9)
    p.disc('charcoal', -1190,-83,1215,8,1.3)
    p.disc('rim', -1190,-84,1215,5,1.3)
    for i in range(7):
        x = -520+20*i
        p.disc('rim', x,-82.4,88,7.3,1.6)
        p.disc('charcoal', x,-83,88,5.8,1.1)
        if not p.low:
            b('silver', x-2.6,x+2.6,-83.2,-83,87.5,88.5)
            if i == 3:
                b('silver', x-.5,x+.5,-83.2,-83,85.4,90.6)
    p.disc('led', -539,-82.2,88,2.2,1.5)
    b('charcoal', -333,-218,-82.5,-81,71,104,.6)
    for x in (-309,-276,-243):
        b('silver', x-10,x+10,-83,-82,82,94,.4)
        b('felt', x-8,x+8,-83.2,-83,84,92)
        b('blue', x-6,x+6,-83.4,-83.2,85,87)
    if not p.low:
        for i in range(24):
            x = -2166+3.8*i
            b('charcoal', x,x+1.3,-81.2,-81,80,96)


def tray_accessories(p):
    for i, ink in enumerate(('blue','charcoal','red')):
        x = 440 + i*168
        p.tube('case', [(x,-142,35),(x+126,-142,35)], (0,1,0), 9,9,soft=1.8)
        p.tube(ink, [(x+99,-142,35),(x+140,-142,35)], (0,1,0),10,10,soft=2)
        p.tube(ink, [(x-2,-142,35),(x+7,-142,35)], (0,1,0),9.3,9.3)
        p.box(ink,x+95,x+135,-144,-140,44,47,1)
    p.box('felt',1040,1176,-160,-122,25,34,2)
    p.box('blue',1038,1178,-161,-121,34,53,4)
    p.box('charcoal',1049,1167,-156,-126,52,56,1.8)


def whiteboard(col, mats, low):
    p = Parts(low)
    b = p.box
    b('charcoal',-2680,2680,-18,0,22,1268,3)
    for x in (-2700,2665):
        b('rail',x,x+35,-119,0,0,1290,3)
    for z in (0,1248):
        b('rail',-2665,2665,-119,0,z,z+42,2)
        b('silver',-2665,2665,-121,-119,z+12,z+15,.6)
        b('charcoal',-2665,2665,-120,-119,z+31,z+34)
    panel(p,-2665,-2194,45,1245,-74,-18,13)
    panel(p,-186,2665,45,1245,-74,-18,13)
    # Rear returns and two rails leave a clear channel for the sliding leaf.
    for z in (42,1242):
        for y in (-117,-88):
            b('rail',-2665,2665,y,y+6,z,z+6,1)
    b('rail',-2690,2690,-174,-119,15,25,2)
    b('rail',-2690,2690,-178,-170,13,41,2.5)
    for x in (-2697,2689):
        b('charcoal',x,x+8,-178,-118,13,41,2)
    p.finish(col, '白板 · 固定板与轨道', BOARD, mats)
    p = Parts(low)
    interactive_screen(p)
    p.finish(col, '白板 · 希沃交互屏', BOARD, mats)
    if not low:
        brand(col, mats)
    p = Parts(low)
    panel(p, -170,2220,50,1240,-108,-90,20)
    for x in (-160,2210):
        p.box('charcoal',x-5,x+5,-112,-110,504,783,.9)
        p.box('silver',x-2,x+2,-113,-112,518,769,.4)
    for x in (-96,2146):
        for z in (48,1242):
            p.box('charcoal',x-25,x+25,-104,-93,z-2,z+2,1)
    leaf = p.finish(col, '白板 · 横移书写板', BOARD, mats)
    leaf['操作'] = '沿局部 X 移动，0 展示屏幕，-2.13 m 遮住屏幕。'
    lock = leaf.constraints.new('LIMIT_LOCATION')
    lock.name = '白板滑轨'
    lock.owner_space = 'LOCAL'
    lock.use_transform_limit = True
    for axis in 'xyz':
        setattr(lock, 'use_min_'+axis, True)
        setattr(lock, 'use_max_'+axis, True)
    lock.min_x = -TRAVEL
    p = Parts(low)
    tray_accessories(p)
    p.finish(col, '白板 · 板擦与白板笔', BOARD, mats)


def mark(data, description):
    data.asset_mark()
    data.asset_data.description = description
    for tag in ('中华中学', '教室'):
        data.asset_data.tags.new(tag)


def build():
    bpy.ops.wm.open_mainfile(filepath=str(seats.BLEND))
    sc = bpy.context.scene
    sc.name = '中华中学 · 教室资产'
    sc.render.engine = 'CYCLES'
    sc.unit_settings.system = 'METRIC'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    mats = materials()
    library = {}
    for low in (False, True):
        for name, fn, en in ((LECTERN, lectern, 'Lectern'), (BOARD, whiteboard, 'Whiteboard')):
            col = seats.collection(f'{name} | LOD{int(low)}')
            fn(col, mats, low)
            mark(col, NOTES[name][0]+NOTES[name][1])
            library[en, int(low)] = col
    for key, col in library.items():
        for o in col.objects:
            print(o.name, 'triangles', len(o.data.loop_triangles))
        if DRAFT:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in col.objects:
            o.select_set(True)
        en, lod = key
        bpy.ops.export_scene.gltf(filepath=str(seats.GLB/f'Classroom_{en}_LOD{lod}.glb'),
                                  use_selection=True, export_extras=True, export_animations=False)
    # Parent each assembly so the slider stays on its local track when the board moves.
    for (en, lod), col in library.items():
        base = col.objects[0]
        for child in list(col.objects)[1:]:
            child.parent = base
        base.location = (-.59,-1.32,0) if en == 'Lectern' else (0,0,BOARD_Z)
        col.instance_offset = base.location
        if lod:
            sc.view_layers[0].layer_collection.children[col.name].exclude = True
    pair = bpy.data.collections['课桌椅 | 双人组']
    pair.hide_render = False
    sc.view_layers[0].layer_collection.children[pair.name].hide_viewport = False
    pair.instance_offset = (1.08,-2.85,0)
    for obj in pair.objects:
        obj.location += pair.instance_offset
    for label, y in [('课桌',-2.85),('课椅',-3.3)]:
        for lod in (0,1):
            obj = bpy.data.objects[f'SM_中华中学{label}_LOD{lod}']
            obj.location = (-1.08,y,0)
            if lod:
                mark(obj, '中远景 · '+label)
    low = bpy.data.collections['课桌椅 | LOD1']
    low.hide_render = False
    sc.view_layers[0].layer_collection.children[low.name].hide_viewport = False
    sc.view_layers[0].layer_collection.children[low.name].exclude = True
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = None
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.color_type = 'MATERIAL'
            space.overlay.show_extras = False
            region = space.region_3d
            region.view_distance = 7.4
            region.view_location = (0,-1.46,1)
            region.view_rotation = Vector((-2,8,-3)).to_track_quat('-Z','Y')
    bpy.context.view_layer.update()


def render():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 8 if DRAFT else 56
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX','CUDA'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for device in prefs.devices:
                device.use = device.type == kind
            sc.cycles.device = 'GPU'
            break
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new('棚光')
    world.use_nodes = True
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.76,.84,1,1)
    bg.inputs[1].default_value = .42
    stage = seats.collection('预览棚')
    cam = bpy.data.objects.new('预览镜头', bpy.data.cameras.new('预览镜头'))
    stage.objects.link(cam)
    sc.camera = cam
    def light(pos, power, size, color, target=(0,-1,1)):
        data = bpy.data.lights.new('柔光箱','AREA')
        data.energy, data.size, data.color = power, size, color
        data.shape = 'DISK'
        obj = bpy.data.objects.new('柔光箱',data)
        stage.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    light((-3.6,-3.6,4.7),390,3.3,(1,.91,.81))
    light((4,-2.5,3.8),210,3.8,(.81,.91,1))
    light((.8,-.6,4.6),185,2.8,(1,.98,.93))
    light((-2,2.5,3.4),235,3.5,(1,.95,.86))
    def slab(name, pos, dims, rgb):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        obj = bpy.context.object
        obj.name = 'GEO-棚拍'+name
        obj.dimensions = dims
        obj.data.materials.append(stream_v6.material(name,seats.srgb(*rgb),.66))
        return obj
    slab('地面',(0,0,-.051),(90,90,.102),(164,164,160))
    wall = slab('墙面',(0,.061,2.3),(16,.12,5),(233,232,225))
    dado = slab('墙裙',(0,.016,.55),(16,.03,1.1),(131,134,135))
    joints = []
    for i in range(1,11):
        joints.append(slab('横缝',(0,0,i*.1),(16,.002,.003),(181,181,179)))
    for i in range(-11,12):
        joints.append(slab('竖缝',(i*.4,0,.55),(.003,.002,1.1),(181,181,179)))
    plinth = slab('踢脚线',(0,-.006,.046),(16,.022,.092),(83,83,82))
    OUT.mkdir(parents=True, exist_ok=True)
    def shot(name, eye, target, lens, width=1600, height=1100):
        cam.location = eye
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = lens
        sc.render.resolution_x, sc.render.resolution_y = width,height
        sc.render.resolution_percentage = 50 if DRAFT else 100
        sc.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)
    podium = bpy.data.collections['多媒体讲台 | LOD0']
    board = bpy.data.collections['组合白板 | LOD0']
    shot('Classroom', (1.08,-8.39,2.10), (0,-.78,.80), 41, 1856,1120)
    for name in ('课桌椅 | 单体','课桌椅 | 双人组'):
        bpy.data.collections[name].hide_render = True
    podium.hide_render = True
    shot('Whiteboard', (.25,-6.55,1.73), (0,0,1.64), 39,1920,800)
    shot('Panel', (-.02,-2.52,1.51), (-1.00,0,1.60), 42)
    leaf = bpy.data.objects['GEO-白板 · 横移书写板_LOD0']
    leaf.location.x = -TRAVEL
    shot('Closed', (.25,-6.55,1.73), (0,0,1.64), 39,1920,800)
    leaf.location.x = 0
    for obj in [wall,dado,plinth,*joints,board]:
        obj.hide_render = True
    podium.hide_render = False
    podium.objects[0].location = (0,0,0)
    for obj in stage.objects:
        if obj.type == 'LIGHT':
            obj.visible_glossy = False
    light((-2.1,-3.5,2.45), 38, 1.8, (1,.97,.91), (0,0,.93))
    strip = stage.objects[-1].data
    strip.shape = 'RECTANGLE'
    strip.size_y = .45
    shot('Lectern', (1.81,-2.75,1.80), (0,0,.54), 53)
    shot('Teacher', (-1.39,2.78,2.00), (0,0,.53), 50)
    shot('Console', (.33,1.69,2.34), (0,0,.92), 46,1700,1080)
    shot('Glass', (.94,.75,1.46), (.316,-.10,.968), 58)
    podium.hide_render = True
    bpy.data.collections['课桌椅 | 双人组'].hide_render = False
    shot('Pair', (2.70,-5.3,1.45), (1.08,-3.05,.40), 57)


def add_previews():
    bpy.ops.wm.open_mainfile(filepath=str(PACK))
    thumbs = {bpy.data.collections['课桌椅 | 双人组']:OUT/'Pair.png'}
    for lod in (0,1):
        for label, image in [(LECTERN,'Teacher'), (BOARD,'Whiteboard')]:
            thumbs[bpy.data.collections[f'{label} | LOD{lod}']] = OUT/(image+'.png')
        for key, image in [('课椅','Chair_Front'),('课桌','Desk_Student')]:
            thumbs[bpy.data.objects[f'SM_中华中学{key}_LOD{lod}']] = seats.OUT/(image+'.png')
    for item, path in thumbs.items():
        with bpy.context.temp_override(id=item):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
    bpy.ops.wm.save_as_mainfile(filepath=str(PACK), compress=True)


if __name__ == '__main__':
    build()
    if not DRAFT:
        bpy.ops.wm.save_as_mainfile(filepath=str(PACK), compress=True)
    if 'saveonly' not in sys.argv:
        render()
    if not DRAFT and (OUT/'Pair.png').exists():
        add_previews()
