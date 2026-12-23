"""Render V6.9.1 from fixed cameras, before (V6.9) and after. Options after --: draft, only KEY..., old | new, gpu.
Same daylight, exposure and temporary lamp in both, all doors fully open. Nothing is saved to the models."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_4 import camera, daylight, render_setup
from stream_v6_8_1 import read
from stream_v6_9_1 import NEW, OLD, OUT
from tidy_v6_9 import legacy

# Building frame, metres: eye, target, lens in mm, lamp in watts.
SHOTS = {
    'Door': ((9.0, 47.0, 10.75), (9.25, 50.6, 10.3), 24, 90),        # 2F D32 and D33, side by side
    'Rear': ((62.6, 45.9, 10.75), (67.4, 45.1, 9.75), 20, 90),       # 2F stepped classroom, steps to the rear door
    'West': ((14.0, 35.2, 5.8), (9.0, 34.5, 5.35), 20, 90),          # 1F west stepped classroom, from the corridor
    'WestRoom': ((5.6, 36.6, 6.25), (9.4, 34.6, 5.6), 20, 60),       # the same door from the back row
    'Stair': ((31.2, 49.9, 5.75), (30.3, 56.5, 6.6), 18, 90)}        # 1F north stair, treads and soffit


def main():
    draft = 'draft' in sys.argv
    legacy()
    OUT.mkdir(parents=True, exist_ok=True)
    for version, word in ((OLD, 'old'), (NEW, 'new')):
        if {'old', 'new'} & set(sys.argv) and word not in sys.argv:
            continue
        s = read('STREAM', version)
        for o in s.objects:
            if '开度' in o.keys() and o.name.endswith('门套') and '电梯' not in o.name:
                o['开度'] = 1.
                o.update_tag()
        for o in s.objects:                                   # a changed property alone does not always wake the drivers
            for d in o.animation_data.drivers if o.animation_data else ():
                d.driver.expression = d.driver.expression
        bpy.context.view_layer.update()
        s.render.engine = 'CYCLES'
        render_setup(s)
        daylight(s, True)
        s.cycles.samples = 24 if draft else 160
        s.cycles.seed = 691
        s.view_settings.exposure = .5
        s.render.resolution_x, s.render.resolution_y = (720, 450) if draft else (1440, 900)
        s.render.resolution_percentage = 100
        s.render.image_settings.file_format = 'PNG'
        for key, (eye, target, lens, power) in SHOTS.items():
            if 'only' in sys.argv and key not in sys.argv:
                continue
            s.camera = camera('691 '+key, eye, target, lens)
            data = bpy.data.lights.new('691', 'POINT')
            data.energy, data.shadow_soft_size = power, .4
            lamp = bpy.data.objects.new('691', data)
            s.collection.objects.link(lamp)
            lamp.location = TURN@Vector((eye[0]-70, eye[1]+50, eye[2]+.35))
            s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+('before' if version == OLD else 'after')+'.png'))
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(lamp)
        print('RENDERED', version, flush=True)


if __name__ == '__main__':
    main()
