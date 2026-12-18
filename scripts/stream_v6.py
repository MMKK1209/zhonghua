"""Blender 5.3 background build. Run with -- draft for a preview only."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / 'models/blender'
STEMS = ['STREAM', 'Zhonghua_Yuhua']
DRAFT = 'draft' in sys.argv
TURN = Matrix.Rotation(math.radians(-15), 3, 'Z')
FLIGHTS = [(0, .40), (.57, 1)]
Z = 4.15
UP = Vector((0, 0, 1))


def edge(f, w, z=0):
    # Same plan interpolation and grid as the existing V4 stair core.
    x = (897 + 60*f)*(1-w) + 1043*w
    y = (819 - 139*f)*(1-w) + (882 - 161*f)*w
    k = 9.6 / 130.4
    return Vector((.48 + (x-394.5)*k, 20.70 + (938.5-y)*k, z))


def world(p):
    return TURN @ (p + Vector((-70, 50, 0)))


def texture(wood):
    rng = np.random.default_rng(912 if wood else 91)
    n = 1024
    y, x = np.mgrid[:n, :n]/n
    # Wrapped bilinear noise makes repeatable tiles with no file dependencies.
    def noise(rows, cols):
        a = rng.standard_normal((rows, cols))
        u, v = x*cols, y*rows
        i, j = u.astype(int), v.astype(int)
        def row(r):
            return a[r % rows, i % cols]*(1-(u-i)) + a[r % rows, (i+1) % cols]*(u-i)
        return row(j)*(1-(v-j)) + row(j+1)*(v-j)
    if wood:
        y = y + .008*noise(6, 3) + .002*noise(21, 5)
        grain = np.sin(2*math.pi*(y*46 + .35*noise(12, 5)))
        tone = 10*noise(22, 4) + 8*noise(260, 10) + 5*grain + 6*noise(760, 50)
        rgb = [189, 140, 96]
    else:
        chips = noise(410, 410)
        tone = 4*noise(9, 9) + 5*noise(96, 96) + 10*chips + 18*np.sign(chips)*(abs(chips)>1)
        rgb = [204, 198, 187]
    pixels = np.ones((n, n, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip((tone[:, :, None] + rgb)/255, 0, 1)
    name = 'V6_Oak' if wood else 'V6_Stone'
    im = bpy.data.images.new(name, width=n, height=n, alpha=False)
    im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.pack()
    return im


def material(name, color, roughness, metal=0, image=None):
    m = bpy.data.materials.new('V6 | '+name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    tree = m.node_tree
    bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metal
    if image:
        t = tree.nodes.new('ShaderNodeTexImage')
        t.image = image
        t.location = (-750, 200)
        tree.links.new(t.outputs[0], bs.inputs['Base Color'])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-380, -80)
        bump.inputs['Distance'].default_value = .00065
        bump.inputs['Strength'].default_value = .32
        tree.links.new(t.outputs[0], bump.inputs['Height'])
        tree.links.new(bump.outputs[0], bs.inputs['Normal'])
    return m


class Parts:
    def __init__(self):
        self.verts, self.faces, self.coords = [], [], []

    def solid(self, bottom, top, axis):
        i = len(self.verts)
        n = len(bottom)
        self.verts.extend(bottom+top)
        for indices in [list(reversed(range(n))), list(range(n, 2*n))] + [
                [j, (j+1)%n, n+(j+1)%n, n+j] for j in range(n)]:
            face = [i+j for j in indices]
            self.faces.append(face)
            p = [self.verts[j] for j in face]
            normal = (p[1]-p[0]).cross(p[2]-p[0]).normalized()
            u = axis if abs(normal.z)>.9 else (p[1]-p[0]).normalized()
            v = normal.cross(u).normalized()
            self.coords.extend([(q.dot(u)/1.6, q.dot(v)/1.6) for q in p])

    def slab(self, a, b, left, right, low, high, gap=0):
        p = [edge(f, w, low) for f,w in [(a,left),(a,right),(b,right),(b,left)]]
        axis = (p[1]-p[0]).normalized()
        for j, sign in enumerate((1,-1,-1,1)):
            p[j] += axis*gap*sign
        self.solid(p, [q+UP*(high-low) for q in p], axis)

    def cylinder(self, a, b, r, n=16):
        d = (b-a).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        ring = [r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n)) for i in range(n)]
        self.solid([a+p for p in ring], [b+p for p in ring], u)

    def create(self, col, label, mat, bevel):
        name = 'GEO-V6 1F | '+label
        mesh = bpy.data.meshes.new(name)
        origin = sum(self.verts, Vector())/len(self.verts)
        mesh.from_pydata([v-origin for v in self.verts], [], self.faces)
        mesh.update()
        mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name='UVMap')
        for loop, coord in zip(uv.data, self.coords, strict=True):
            loop.uv = coord
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.location = world(origin)
        obj.rotation_euler.z = math.radians(-15)
        obj['依据'] = 'V5 中庭大阶梯，两段均为 15 级踏步、5 级座阶'
        obj['未核实'] = '面层材质、分缝、五金和尺寸为近景设计，待实景核实'
        mod = obj.modifiers.new('边缘倒角', 'BEVEL')
        mod.width, mod.segments, mod.harden_normals = bevel, 2, True
        return obj


def finish_rails(parent, wood):
    # V5 tubes store both end faces, then one quad for each radial segment.
    for obj in parent.objects:
        if '扶手' not in obj.name:
            continue
        mesh = obj.data
        slot = mesh.materials.find('V5 | 木色扶手')
        assert slot >= 0
        mesh.materials[slot] = wood
        uv = mesh.uv_layers.new(name='UVMap')
        for cap in mesh.polygons:
            n = len(cap.vertices)
            if n < 8:
                continue
            end = mesh.polygons[cap.index+1]
            if len(end.vertices) != n:
                continue
            length = (end.center-cap.center).length
            radius = (mesh.vertices[cap.vertices[0]].co-cap.center).length
            for face in (cap,end):
                for i, loop in enumerate(face.loop_indices):
                    angle = math.tau*i/n
                    uv.data[loop].uv = (.5+radius*math.cos(angle), .5+radius*math.sin(angle))
            for i in range(n):
                quad = mesh.polygons[cap.index+2+i]
                quad.use_smooth = True
                for loop,x,y in zip(quad.loop_indices,(0,0,length,length),(i,i+1,i+1,i),strict=True):
                    uv.data[loop].uv = (x/1.6, y*math.tau*radius/(1.6*n))
        mesh.update()


def staircase(col, parent):
    stone = material('细粒石材', (.60,.56,.50), .57, image=texture(False))
    wood = material('橡木座面', (.52,.26,.12), .43, image=texture(True))
    finish_rails(parent, wood)
    steel = material('缎面不锈钢', (.47,.49,.51), .28, .83)
    rubber = material('防滑嵌条', (.13,.12,.10), .76)
    joint = material('深色基层', (.085,.060,.04), .78)
    steps, seats, backing, strips, trims, fittings = [Parts() for _ in range(6)]
    for j,(a,b) in enumerate(FLIGHTS):
        for i in range(15):
            f, g = a+(b-a)*i/15, a+(b-a)*(i+1)/15
            h = Z + 2.5*(j+(i+1)/15)
            backing.slab(f-.001, g-.0004, .001, .48, h-.005, h+.010)
            for l,r in zip([.001,.115,.23,.355],[.115,.23,.355,.48]):
                steps.slab(f-.0014, g-.0002, l, r, h+.009, h+.018, .0012)
            for offset in (.002,.004):
                strips.slab(f+offset, f+offset+.0011, .009, .472, h+.017, h+.019)
            trims.slab(f-.0016, f-.001, .001, .48, h-.009, h+.014)
        for i in range(5):
            f, g = a+(b-a)*i/5, a+(b-a)*(i+1)/5
            h = Z + 2.5*(j+(i+1)/5)
            backing.slab(f-.0006, g-.0005, .48, .985, h-.003, h+.014)
            for part in range(4):
                l = .48 + .505*part/4
                seats.slab(f-.0018, g-.0002, l, l+.505/4, h+.013, h+.043, .002)
            trims.slab(f-.0009, f-.0004, .48, .985, h+.003, h+.009)
        start, end = edge(a,.23,Z+j*2.5+1.02), edge(b,.23,Z+j*2.5+3.52)
        d = (end-start).normalized()
        for tip, direction in [(start,-d),(end,d)]:
            fittings.cylinder(tip-direction*.012, tip+direction*.004, .0385, 24)
        for i in [0,3,6,9,12,14]:
            p = edge(a+(b-a)*(i+.5)/15, .23, Z+2.5*(j+(i+1)/15)+.039)
            fittings.cylinder(p-UP*.003, p+UP*.019, .029)
            for k in range(4):
                q = p+Vector((math.cos(k*math.pi/2)*.047, math.sin(k*math.pi/2)*.047, 0))
                fittings.cylinder(q-UP*.002,q+UP*.005,.007,6)
    h = Z+2.5
    backing.slab(.4,.57,.001,.985,h-.005,h+.009)
    for row in range(3):
        for i in range(9):
            steps.slab(.4+.17*row/3+.0001,.4+.17*(row+1)/3-.0001,
                       .001+i*.984/9,.001+(i+1)*.984/9,h+.008,h+.018,.0013)
    for parts,name,m,r in [(steps,'石材踏面和平台',stone,.0009),(seats,'木座面',wood,.003),
                           (strips,'双道防滑条',rubber,.0004),(backing,'面层基层',joint,.0005),
                           (trims,'压边',steel,.0006),(fittings,'端盖与底座五金',steel,.0008)]:
        parts.create(col,name,m,r)


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V5.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    parent = bpy.data.collections['V5 | 1F 中庭实景细化']
    old = next(o for o in parent.objects if '座阶压边与踏步鼻口' in o.name)
    bpy.data.objects.remove(old, do_unlink=True)
    col = bpy.data.collections.new('V6 | 1F 大阶梯近景')
    parent.children.link(col)
    staircase(col, parent)
    s.name = stem+' V6'
    s['版本'] = 'V6 | 中庭大阶梯近景样板'
    bpy.data.texts.new('关于模型 | V6').write(
        '保留 V5 柱网、楼板、梯体与扶手，重新制作大阶梯面层。新增贴图已打包。\n'
        '材质、分缝与五金为设计推测。展示补光沿用 V5。模型不含引擎专用内容。')
    cams = []
    for label, pos, target, lens in [
        ('Steps', edge(-.26,.19,Z+1.62),edge(.23,.44,Z+1.85),23),
        ('Rail',edge(-.075,.31,Z+1.62),edge(.05,.225,Z+1.15),36),
        ('Detail',edge(.046,.35,Z+1.62+2.5*2/15),edge(.16,.48,Z+1.04),32)]:
        cam = bpy.data.objects.new('V6 | '+label,bpy.data.cameras.new(label))
        bpy.data.collections['V5 | 中庭相机与展示补光'].objects.link(cam)
        cam.location = world(pos)
        cam.rotation_euler = (world(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = lens
        cam.data.clip_start = .02
        cams.append(cam)
    if stem=='STREAM':
        s.camera = cams[0]
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.camera = s.camera
        s.render.resolution_x, s.render.resolution_y = 1600, 1000
    s.render.filepath = '//../../previews/V6/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6.blend')),compress=True)
    if stem=='STREAM':
        s.cycles.samples = 3 if DRAFT else 12
        s.render.resolution_percentage = 46 if DRAFT else 90
        for cam in cams:
            s.camera = cam
            path = ROOT/'previews/V6'/((('draft_' if DRAFT else '')+cam.data.name)+'.png')
            s.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    assert bpy.app.background
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
