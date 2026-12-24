"""Engine maps for V6.9.2: brick and perforated sheet. All other maps are referenced in ../V6_9 and ../V6_9_1.

blender -b ... -P scripts/textures_v6_9_2.py

Brick: 8 stretchers x 16 courses = 1.960 x 1.072 m, so the manifest gives a scale for each direction (scale, scale_v).
Perforated sheet: 0.16 m, holes in the alpha channel, for alpha test.
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textures_v6_9 as base
from stream_v6_8_1 import read
from stream_v6_9_2 import BEIGE, BRICK, MESH, NEW, PALE, PITCH, WHITE

SOURCE = base.OUT.parent/'V6_9_1'
base.OUT = SOURCE.parent/NEW
LONG, ROW = 8, 16


def save(name, rgba, colour):
    h, w = rgba.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(rgba.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(base.OUT/(name+'.png')), 'PNG'
    im.save()
    bpy.data.images.remove(im)
    return name+'.png'


def brick(m):
    n = next(n for n in m.node_tree.nodes if n.type == 'TEX_BRICK').inputs
    a, b, joint = (np.array(n[k].default_value[:3]) for k in ('Color1', 'Color2', 'Mortar'))
    w, h, gap = (n[k].default_value for k in ('Brick Width', 'Row Height', 'Mortar Size'))
    nx, ny = 2048, 1024
    x, y = (np.arange(nx)+.5)/nx*LONG*w, (np.arange(ny)+.5)/ny*ROW*h
    row = np.floor(y/h).astype(int)
    u = x[None, :]+(row % 2)[:, None]*w/2
    col = np.floor(u/w).astype(int) % LONG
    edge = np.minimum(np.minimum(u % w, w-u % w), np.minimum(y % h, h-y % h)[:, None])
    face = np.clip((edge-gap)/.002+.5, 0, 1)                  # 1 on the brick, 0 in the joint
    tint = np.random.default_rng(692).random((ROW, LONG))[row[:, None], col][..., None]
    colour = (a+(b-a)*tint)*face[..., None]+joint*(1-face[..., None])
    one = np.ones((ny, nx, 1))
    dx = (np.roll(face, -1, 1)-np.roll(face, 1, 1))*.004*nx/(LONG*w)/2
    dy = (np.roll(face, -1, 0)-np.roll(face, 1, 0))*.004*ny/(ROW*h)/2
    v = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    v = v/np.linalg.norm(v, axis=-1, keepdims=True)*.5+.5
    return dict(color=[1, 1, 1], roughness=1, uv=base.UV, scale=round(PITCH/(LONG*w), 5), scale_v=round(PITCH/(ROW*h), 5),
                base_map=save('T_gable_brick_BC', np.concatenate([base.srgb(colour), one], -1), True),
                orm_map=save('T_gable_brick_ORM', np.concatenate([one, np.where(face[..., None] > .5, .76, .88), 0*one, one], -1), False),
                normal_map=save('T_gable_brick_N', np.concatenate([v, one], -1), False),
                note='横向和竖向重复尺寸不同：u 用 scale，v 用 scale_v。砖格 245 × 67 mm 为推定')


def main():
    base.OUT.mkdir(parents=True, exist_ok=True)
    book = json.loads((SOURCE/'materials.json').read_text(encoding='utf8'))
    table = book['materials']
    for row in table.values():
        for k in ('base_map', 'orm_map', 'normal_map'):
            if k in row and not row[k].startswith('../'):
                row[k] = '../V6_9_1/'+row[k]
    read('STREAM', NEW)
    for k in ('note', 'procedural'):
        table[BRICK].pop(k, None)
    table[BRICK].update(brick(bpy.data.materials[BRICK]))
    for name in (BEIGE, PALE):
        m = bpy.data.materials[name]
        table[name] = dict(table[WHITE], old=m['旧名'], color=[round(v, 5) for v in m.diffuse_color[:3]])
    m = bpy.data.materials[MESH]
    im = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE').image
    a = np.empty(im.size[0]*im.size[1]*4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[..., :1]
    c = np.array(m.diffuse_color[:3])
    table[MESH] = dict(old=m['旧名'], kind='金属', color=[1, 1, 1], roughness=.42, metallic=0, ior=1.5, uv=base.UV, scale=round(PITCH/.16, 5),
                       base_map=save('T_perforated_BC', np.concatenate([np.broadcast_to(base.srgb(c), a.shape[:2]+(3,)), a], -1), True),
                       blend='mask', alpha_cutoff=.5, note='孔在 base_map 的 alpha 通道。孔径 12 mm、孔距 20 mm 为推定')
    used = {m.name for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ST_') for m in o.data.materials if m}
    missing = sorted(n for n in used if n.startswith('ST_') and n not in table)
    assert not missing, missing
    unused = sorted(n for n in table if n not in used)
    for n in unused:                                          # finishes that left with the glass box
        del table[n]
    for n, row in table.items():
        for k in ('base_map', 'orm_map', 'normal_map'):
            assert k not in row or (base.OUT/row[k]).exists(), (n, row[k])
    (base.OUT/'materials.json').write_text(json.dumps(book, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('TEXTURES', len(table), 'materials, removed', unused, sorted(p.name for p in base.OUT.glob('*.png')), flush=True)


if __name__ == '__main__':
    main()
