"""Render V6.9.2 from fixed cameras, before (V6.9.1) and after. Options after --: draft, only KEY..., old | new, gpu.
Exterior views follow the photographs named in stream_v6_9_2.py. Same sun, sky and exposure in both versions. Models are not saved."""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_4 import camera, render_setup
from stream_v6_8_1 import read
from stream_v6_9_2 import NEW, OLD, OUT

# Building frame, metres: eye, target, lens in mm, lamp in watts (0 outdoors).
SHOTS = {
    'Front': ((14.5, -46, 5.8), (24, 2, 14.0), 24, 0),        # photograph 48 on the source page
    'Corner': ((-14, -31, 6.4), (20, 0, 14.0), 22, 0),        # photograph 32, references/stream_39
    'Box': ((11, -24, 6.5), (18.5, 0, 16.3), 32, 0),
    'Bay': ((34, -30, 5.8), (34, 0, 18.6), 30, 0),            # photograph 33
    'Eave': ((27, -24, 5.8), (47, 3, 18.4), 24, 0),           # photograph 34, references/stream_53
    'Gable': ((-20, -14, 13), (0, 17, 17.0), 22, 0),
    'Terrace': ((24.2, 2.8, 15.25), (12, -1.5, 15.0), 18, 60),
    'Upper': ((12.2, 2.9, 19.75), (23, -1.5, 19.6), 18, 0),
    'Room': ((15.5, 10.4, 15.25), (15.6, 2, 15.2), 18, 60),   # third floor hall towards the terrace
    'Lobby': ((43.6, 14.5, 5.75), (43.6, 4, 6.6), 18, 90)}


def outdoors(s):
    """Clear sky and one sun from the south-west, the direction in photograph 32."""
    for o in s.objects:
        if o.type == 'LIGHT':
            o.hide_render = o.data.type != 'SUN'
            if o.data.type == 'SUN':
                o.data.energy, o.data.angle = 3.2, radians(.6)
                o.rotation_euler = (radians(48), 0, radians(-28))
        elif not o.name.startswith('ST_') and o.type == 'MESH' and ('树' in o.name or '种植' in o.name):
            o.hide_render = True
    for n in s.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value, n.inputs[1].default_value = (.42, .62, 1, 1), .55


def shoot(s, key, name, scale=1.):
    eye, target, lens, power = SHOTS[key]
    s.camera = camera('692 '+key, eye, target, lens)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = int(1440*scale), int(900*scale), 100
    lamp = None
    if power:
        data = bpy.data.lights.new('692', 'POINT')
        data.energy, data.shadow_soft_size = power, .4
        lamp = bpy.data.objects.new('692', data)
        s.collection.objects.link(lamp)
        lamp.location = TURN@Vector((eye[0]-70, eye[1]+50, eye[2]+.35))
    s.view_settings.exposure = .3 if power else -.35
    s.render.filepath = str(name)
    bpy.ops.render.render(write_still=True)
    if lamp:
        bpy.data.objects.remove(lamp)


def prepare(s, samples):
    s.render.engine = 'CYCLES'
    render_setup(s)
    outdoors(s)
    s.cycles.samples, s.cycles.seed = samples, 692
    s.render.image_settings.file_format = 'PNG'


def main():
    draft = 'draft' in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    for version, word in ((OLD, 'old'), (NEW, 'new')):
        if {'old', 'new'} & set(sys.argv) and word not in sys.argv:
            continue
        s = read('STREAM', version)
        prepare(s, 24 if draft else 160)
        for key in SHOTS:
            if 'only' in sys.argv and key not in sys.argv:
                continue
            shoot(s, key, OUT/(('draft_' if draft else '')+key+'_'+('before' if version == OLD else 'after')+'.png'), .5 if draft else 1.)
        print('RENDERED', version, flush=True)


if __name__ == '__main__':
    main()
