"""Portable texture set for the V6.9 materials: base colour, ORM (occlusion, roughness, metal) and normal maps.

blender -b ... -P scripts/textures_v6_9.py          reads STREAM_V6_9, writes models/textures/V6_9 and materials.json

The .blend files keep their node materials, so nothing changes in Blender. Engines read the maps with the UV layer
V64_Surface (1 unit = 1.6 m), multiplied by `scale` from the manifest.
Two routes. Noise finishes (paint, metal, stone, concrete) share one tileable pair per class, because Blender's noise does not
repeat. Picture finishes are baked in Cycles from the actual node graph on one repeat.
"""
import json
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_1 import read
from stream_v6_9 import NEW, ROOT
from surfaces_v6_8_1 import PITCH, UV, bsdf

OUT = ROOT/'models'/'textures'/NEW
SIZE = 1024
# class: repeat in metres, noise length in metres (x, y), relief in metres, roughness swing. Same figures as surfaces_v6_8_1.
NOISE = {'涂料': (.4, (.006, .006), .065e-3, .035), '金属': (.2, (.004, .004), .026e-3, .048), '石材': (.8, (.012, .012), .32e-3, .06),
         '混凝土': (1.6, (.052, .052), .65e-3, .095), '拉丝金属': (.2, (.004/2.8, .004/.046), .026e-3, .048)}
STRENGTH = .33
SLUG = {'涂料': 'paint', '金属': 'metal', '石材': 'stone', '混凝土': 'concrete', '拉丝金属': 'brushed'}


def noise(cells, seed):
    """Periodic gradient noise, three octaves, 0..1 with the spread of Blender's fractal noise."""
    rng = np.random.default_rng(seed)
    out, weight, total = np.zeros((SIZE, SIZE)), 1., 0.
    for o in range(3):
        nx, ny = (max(1, round(c*2**o)) for c in cells)
        if max(nx, ny) > SIZE/2:
            break
        a = rng.random((ny, nx))*2*pi
        gx, gy = np.cos(a), np.sin(a)
        x, y = np.arange(SIZE)/SIZE*nx, np.arange(SIZE)/SIZE*ny
        ix, iy = x.astype(int), y.astype(int)
        fx, fy = (x-ix)[None, :], (y-iy)[:, None]
        ease = lambda t: t*t*t*(t*(t*6-15)+10)
        def corner(dx, dy):
            i, j = np.meshgrid((ix+dx) % nx, (iy+dy) % ny)
            return gx[j, i]*(fx-dx)+gy[j, i]*(fy-dy)
        u, v = ease(fx), ease(fy)
        out += weight*((corner(0, 0)*(1-u)+corner(1, 0)*u)*(1-v)+(corner(0, 1)*(1-u)+corner(1, 1)*u)*v)
        total += weight
        weight *= .5
    return np.clip(.5+out/total*.98, 0, 1)


def normals(h, metres, depth, strength):
    k = depth*strength*SIZE/metres/2
    dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*k
    dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*k
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    return n/np.linalg.norm(n, axis=-1, keepdims=True)*.5+.5


def save(name, rgb, colour=False):
    """rgb rows start at the bottom, as in Blender. Relief too shallow for eight bits gives no file."""
    if name.endswith('_N') and np.round(rgb*255)[..., :2].std((0, 1)).max() < .6:
        return None
    im = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    px = np.ones((SIZE, SIZE, 4), np.float32)
    px[..., :3] = rgb
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = str(OUT/(name+'.png')), 'PNG'
    im.save()
    bpy.data.images.remove(im)
    return name+'.png'


def shared():
    maps = {}
    for i, (kind, (metres, length, depth, swing)) in enumerate(NOISE.items()):
        h = noise([metres/v for v in length], 690+i)
        t = np.clip((h-.24)/.52, 0, 1)
        g = 1-swing*2*t                                     # roughness = factor * G, factor = rough + swing
        orm = np.stack([np.ones_like(g), g, np.ones_like(g)], -1)
        maps[kind] = dict(orm=save('T_'+SLUG[kind]+'_ORM', orm), normal=save('T_'+SLUG[kind]+'_N', normals(h, metres, depth, STRENGTH)),
                          scale=PITCH/metres, swing=swing, height=h)
    return maps


def baker():
    """A unit plane whose V64_Surface layer covers one repeat."""
    s = bpy.data.scenes.new('bake')
    bpy.context.window.scene = s
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising = 1, False
    s.render.bake.margin = 0
    s.view_settings.view_transform = 'Standard'
    m = bpy.data.meshes.new('bake')
    m.from_pydata([(0, 0, 0), (1.6, 0, 0), (1.6, 1.6, 0), (0, 1.6, 0)], [], [(0, 1, 2, 3)])
    for name in (UV, 'bake'):
        m.uv_layers.new(name=name).data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m.uv_layers.active = m.uv_layers['bake']
    o = bpy.data.objects.new('bake', m)
    s.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    return o


def bake(o, m, part, repeat):
    """One socket of the principled node, or the shading normal, over one repeat."""
    k = repeat/PITCH
    o.data.uv_layers[UV].data.foreach_set('uv', [0, 0, k, 0, k, k, 0, k])
    m = m.copy()
    nt = m.node_tree
    b, out = bsdf(m), next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    im = bpy.data.images.new('bake', SIZE, SIZE, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = im
    nt.nodes.active = tex
    if part != 'Normal':
        e = nt.nodes.new('ShaderNodeEmission')
        nt.links.new(b.inputs[part].links[0].from_socket, e.inputs[0])
        nt.links.new(e.outputs[0], out.inputs['Surface'])
    o.data.materials.clear()
    o.data.materials.append(m)
    bpy.ops.object.bake(type='NORMAL' if part == 'Normal' else 'EMIT')
    px = np.empty(SIZE*SIZE*4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    bpy.data.materials.remove(m)
    return px.reshape(SIZE, SIZE, 4)[..., :3]


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob('T_*.png'):
        f.unlink()
    s = read('STREAM', NEW)
    used = sorted({m for o in s.objects if o.type == 'MESH' for m in o.data.materials if m and m.name.startswith('ST_')}, key=lambda m: m.name)
    maps = shared()
    plane = baker()
    table, count = {}, 0
    for m in used:
        b = bsdf(m)
        i = b.inputs
        nodes = m.node_tree.nodes
        kind = m.get('V681 类别', '专项')
        row = dict(old=m.get('旧名', ''), kind=kind, color=[round(v, 5) for v in i['Base Color'].default_value[:3]],
                   roughness=round(m.roughness, 4), metallic=round(m.metallic, 3), ior=round(i['IOR'].default_value, 3))
        if i['Transmission Weight'].default_value > .5:
            row.update(blend='glass', alpha=.18)
        if i['Emission Strength'].default_value > 0:
            row['emission'] = [round(v, 4) for v in i['Emission Color'].default_value[:3]]
            row['emission_strength'] = round(i['Emission Strength'].default_value, 3)
        pictures = [n for n in nodes if n.type == 'TEX_IMAGE']
        types = {n.type for n in nodes}
        name = 'T_'+m.name[3:]
        if pictures and not any(n.uv_map == UV for n in nodes if n.type == 'UVMAP'):
            im = pictures[0].image
            file = 'T_'+im.name.replace(' · ', '_').removeprefix('ST_')+'.png'
            copy = im.copy()
            copy.filepath_raw, copy.file_format = str(OUT/file), 'PNG'
            copy.save()
            bpy.data.images.remove(copy)
            row.update(base_map=file, uv='Label' if 'UVMAP' in types else 'UVMap', scale=1, color=[1, 1, 1])
        elif pictures:
            repeat = 1.2 if '墙砖' in m.name else PITCH
            row.update(uv=UV, scale=round(PITCH/repeat, 5))
            if i['Base Color'].is_linked:
                row['base_map'] = save(name+'_BC', srgb(bake(plane, m, 'Base Color', repeat)), True)
                row['color'] = [1, 1, 1]
            if i['Roughness'].is_linked:
                g = bake(plane, m, 'Roughness', repeat)[..., 0]
                row['orm_map'] = save(name+'_ORM', np.stack([np.ones_like(g), g, np.ones_like(g)], -1))
                row['roughness'] = 1
            if i['Normal'].is_linked:
                row['normal_map'] = save(name+'_N', bake(plane, m, 'Normal', repeat))
            count += 1
        elif 'TEX_BRICK' in types:
            n = next(n for n in nodes if n.type == 'TEX_BRICK')
            row['procedural'] = {k: (list(n.inputs[k].default_value)[:3] if 'Color' in k or k == 'Mortar' else n.inputs[k].default_value)
                                 for k in ('Color1', 'Color2', 'Mortar', 'Mortar Size', 'Brick Width', 'Row Height')}
            row['note'] = '砖缝按物体坐标生成，单位米，引擎中用同参数的砖墙材质'
        elif 'TEX_NOISE' in types:
            key = '拉丝金属' if '拉丝' in m.name else kind
            q = maps[key]
            row.update(uv=UV, scale=q['scale'], orm_map=q['orm'], normal_map=q['normal'], roughness=round(m.roughness+q['swing'], 4))
            if i['Base Color'].is_linked:
                if kind == '混凝土':
                    ramp = next(n for n in nodes if n.type == 'VALTORGB').color_ramp
                    c = np.array([[ramp.evaluate(v)[k] for k in range(3)] for v in np.linspace(0, 1, 256)])
                    row['base_map'] = save('T_concrete_BC', srgb(c[(q['height']*255).astype(int)]), True)
                else:                                        # joint lines only: baked on the 1.6 m repeat, own scale
                    row['base_map'], row['base_scale'] = save(name+'_BC', srgb(bake(plane, m, 'Base Color', PITCH)), True), 1
                row['color'] = [1, 1, 1]
        if row.get('normal_map', '') is None:
            del row['normal_map']
            row['note'] = '起伏小于 8 位法线贴图的一级，未输出'
        table[m.name] = row
    first = {}                                               # several stones share one relief: keep a single file
    for f in sorted(OUT.glob('*.png')):
        first.setdefault(f.read_bytes(), f.name)
    for row in table.values():
        for k in ('base_map', 'orm_map', 'normal_map'):
            if k in row:
                row[k] = first[(OUT/row[k]).read_bytes()]
    for f in OUT.glob('*.png'):
        if f.name not in first.values():
            f.unlink()
    (OUT/'materials.json').write_text(json.dumps(dict(
        uv_layer=UV, metres_per_unit=PITCH, normal='OpenGL (+Y)', orm='R 环境光遮蔽（恒为 1），G 粗糙度，B 金属度，均乘以清单中的系数',
        materials=table), ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    size = sum(f.stat().st_size for f in OUT.iterdir())
    print('TEXTURES', len(table), 'materials', len(list(OUT.glob('*.png'))), 'maps', round(size/1e6, 1), 'MB;', count, 'baked from pictures', flush=True)


if __name__ == '__main__':
    main()
