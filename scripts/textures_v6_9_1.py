"""Engine maps for V6.9.1. Only the concrete changed, so this folder holds the new concrete maps and a manifest;
all other maps are referenced in ../V6_9.

blender -b ... -P scripts/textures_v6_9_1.py
"""
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textures_v6_9 as base
from stream_v6_9_1 import CONCRETE, NEW, PITCH

SOURCE = base.OUT
base.OUT = SOURCE.parent/NEW
METRES, SWING = .8, .095


def main():
    base.OUT.mkdir(parents=True, exist_ok=True)
    book = json.loads((SOURCE/'materials.json').read_text(encoding='utf8'))
    h = base.noise([METRES/CONCRETE['period']]*2, 693)
    t = np.clip((h-.24)/.52, 0, 1)
    g = 1-SWING*2*t
    orm = base.save('T_concrete_ORM', np.stack([np.ones_like(g), g, np.ones_like(g)], -1))
    normal = base.save('T_concrete_N', base.normals(h, METRES, CONCRETE['depth'], base.STRENGTH))
    c = CONCRETE['dark']+(CONCRETE['light']-CONCRETE['dark'])*h
    colour = base.save('T_concrete_BC', base.srgb(np.stack([c, c*.985, c*.96], -1)), True)
    assert normal
    n = 0
    for row in book['materials'].values():
        if row['kind'] == '混凝土':
            row.update(base_map=colour, orm_map=orm, normal_map=normal, scale=PITCH/METRES)
            row.pop('note', None)
            n += 1
        else:
            row.update({k: '../V6_9/'+row[k] for k in ('base_map', 'orm_map', 'normal_map') if k in row})
    for row in book['materials'].values():
        for k in ('base_map', 'orm_map', 'normal_map'):
            assert k not in row or (base.OUT/row[k]).exists(), row[k]
    (base.OUT/'materials.json').write_text(json.dumps(book, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('TEXTURES', n, 'concrete materials,', len(book['materials']), 'in the manifest', flush=True)


if __name__ == '__main__':
    main()
