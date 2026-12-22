"""Render V6.9 from fixed cameras, before (V6.8.9) and after. Options after --: draft, only KEY..., old | new, gpu.
Same daylight, exposure and temporary lamp in both. Nothing is saved to the models."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_4 import camera, daylight, render_setup
from stream_v6_8_1 import read
from stream_v6_9 import NEW, OLD, OUT
from tidy_v6_9 import legacy

# Building frame, metres: eye, target, lens in mm, lamp in watts.
SHOTS = {
    'Soffit': ((39.0, 46.0, 5.8), (31.0, 41.5, 8.6), 22, 150),        # 1F gallery underside
    'Platform': ((40.2, 5.4, 15.25), (46.0, 8.5, 15.4), 16, 90),      # 3F landing of the south stair
    'Bridge': ((33.0, 33.6, 19.85), (36.6, 28.4, 18.2), 20, 60),      # 4F bridge deck
    'Classroom': ((12.4, 52.2, 6.0), (19.7, 57.0, 6.0), 17, 60),       # 1F N2, front wall and side display
    'Front': ((43.6, 50.8, 10.95), (48.0, 54.2, 11.2), 19, 50),       # 2F N4, board seen from the seats
    'Corridor': ((36.6, 43.0, 19.85), (40.6, 48.4, 19.5), 19, 220),   # 4F north corridor
    'Slogan': ((5.6, 6.2, 15.3), (1.6, 11.2, 15.25), 19, 50),         # 3F S1, slogan board on the side wall
    'Exit': ((33.4, 45.2, 15.3), (31.4, 49.3, 15.1), 24, 130)}         # 3F north stair door


def main():
    draft = 'draft' in sys.argv
    legacy()
    for version, word in ((OLD, 'old'), (NEW, 'new')):
        if {'old', 'new'} & set(sys.argv) and word not in sys.argv:
            continue
        s = read('STREAM', version)
        s.render.engine = 'CYCLES'
        render_setup(s)
        daylight(s, True)
        s.cycles.samples = 24 if draft else 160
        s.cycles.seed = 690
        s.view_settings.exposure = .5
        s.render.resolution_x, s.render.resolution_y = (480, 300) if draft else (1440, 900)
        s.render.resolution_percentage = 100
        s.render.image_settings.file_format = 'PNG'
        for key, (eye, target, lens, power) in SHOTS.items():
            if 'only' in sys.argv and key not in sys.argv:
                continue
            s.camera = camera('69 '+key, eye, target, lens)
            data = bpy.data.lights.new('69', 'POINT')
            data.energy, data.shadow_soft_size = power, .4
            lamp = bpy.data.objects.new('69', data)
            s.collection.objects.link(lamp)
            lamp.location = TURN@Vector((eye[0]-70, eye[1]+50, eye[2]+.35))
            s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+('before' if version == OLD else 'after')+'.png'))
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(lamp)
        print('RENDERED', version, flush=True)


if __name__ == '__main__':
    main()
