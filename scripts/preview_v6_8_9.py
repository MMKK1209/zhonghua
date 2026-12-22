"""Render the V6.8.9 stairs from fixed cameras, before (V6.8.8) and after.

Options after --: draft (480 x 300, 24 samples), only KEY..., old | new (one version), gpu.
Stairwells get almost no daylight, so each view has one temporary lamp near the camera. Nothing is saved.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_4 import camera, daylight, render_setup
from stream_v6_8_9 import NEW, OLD, OUT, TURN, read

# Building frame, metres: eye, target, lens in mm, lamp in watts.
SHOTS = {
    'Soffit': ((7.9, 23.9, 5.8), (2.6, 22.6, 7.6), 18, 250),       # west, 1F, under the upper flight
    'Entry': ((10.8, 22.2, 5.8), (3.5, 22.6, 7.3), 18, 350),       # west, 1F, from the corridor door
    'Floor2': ((9.8, 24.3, 10.8), (3.2, 22.4, 10.6), 17, 350),     # west, 2F
    'Landing': ((1.0, 24.3, 13.0), (6.5, 21.8, 12.2), 16, 300),    # west, landing between 2F and 3F
    'Guard': ((9.9, 21.6, 19.8), (4.0, 22.9, 18.4), 17, 350),      # west, 4F, open edge
    'North': ((32.6, 50.2, 5.8), (31.2, 56.5, 6.4), 17, 350),      # north, 1F, partition beside the first flight
    'East': ((69.6, 19.8, 10.8), (76.8, 18.0, 11.6), 16, 350),     # east, 2F
}


def render(version, draft):
    s = read('STREAM', version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    s.cycles.samples = 24 if draft else 160
    s.cycles.use_denoising = True
    s.cycles.seed = 689
    s.view_settings.exposure = 0
    s.render.resolution_x, s.render.resolution_y = (480, 300) if draft else (1440, 900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    for key, (eye, target, lens, power) in SHOTS.items():
        if 'only' in sys.argv and key not in sys.argv:
            continue
        s.camera = camera('689 '+key, eye, target, lens)
        data = bpy.data.lights.new('689', 'POINT')
        data.energy, data.shadow_soft_size = power, .4
        lamp = bpy.data.objects.new('689', data)
        s.collection.objects.link(lamp)
        lamp.location = TURN @ Vector((eye[0]-70, eye[1]+50, eye[2]+.35))
        s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+('before' if version == OLD else 'after')+'.png'))
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(lamp)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for version, word in ((OLD, 'old'), (NEW, 'new')):
        if word in sys.argv or not {'old', 'new'} & set(sys.argv):
            render(version, 'draft' in sys.argv)
