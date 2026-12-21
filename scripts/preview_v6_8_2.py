"""Matched daylight inspections. Cameras and sun directions are temporary."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_4 import daylight, render_setup, camera, TURN
from stream_v6_8_2 import NEW, OLD, OUT, read

SHOTS = {
    'South': ((42.18, 1.07, 13.05), (43.68, 2.41, 12.08), 27, .3, (.55,-.85,.93)),
    'North': ((55.6, 71.2, 19.3), (48.05, 59.84, 19.3), 31, -.45, (-.66,.62,.82)),
    'D22': ((46.54,45.22,10.78), (47.98,48.13,10.42), 22, 4.6, (.073,-.175,1)),
    'Trim': ((47.68,47.19,9.95), (48.22,48.1,9.36), 38, 4.5, (.073,-.175,1)),
}


def render(version, tag):
    s = read('STREAM', version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    draft = 'draft' in sys.argv
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 682
    s.render.resolution_x, s.render.resolution_y = (560,350) if draft else (1440,900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    for key,(eye,target,lens,ev,sun) in SHOTS.items():
        if 'only' in sys.argv and key not in sys.argv:
            continue
        if tag == 'before' and key == 'Trim':
            continue
        bpy.data.objects['SUN-西南'].rotation_euler = (TURN@Vector(sun)).to_track_quat('Z','Y').to_euler()
        s.camera = camera(key,eye,target,lens)
        s.view_settings.exposure = ev
        s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+tag+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if 'after' not in sys.argv:
        render(OLD, 'before')
    if 'before' not in sys.argv:
        render(NEW, 'after')
