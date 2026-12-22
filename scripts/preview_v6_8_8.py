"""Render the V6.8.8 library from fixed cameras, in the daylight study used since V6.8.4.

Options after --: draft (480 x 300, 24 samples), only KEY..., old (also render V6.8.7), gpu.
Temporary cameras and light settings are not saved. The room has no lamps, so its views are north light only.
Corridor and Plan add temporary fill panels under the ceiling, because no daylight reaches them.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_8 import OLD, NEW, OUT, TURN, read
from stream_v6_4 import camera, daylight, render_setup

# Building frame, metres. Eye heights are 1.6 m above the floor. Last value is exposure in stops.
SHOTS = {
    'Entry': ((63.75, 54.9, 10.75), (63.4, 74.0, 10.7), 17, 5.0),
    'South': ((56.6, 48.9, 10.75), (54.0, 74.0, 10.7), 17, 6.2),
    'North': ((76.2, 73.6, 10.75), (54.0, 56.0, 10.6), 17, 4.2),
    'West': ((76.4, 60.4, 10.75), (54.0, 72.5, 10.7), 17, 4.2),
    'Window': ((63.2, 58.6, 10.75), (68.6, 54.8, 10.6), 15, 5.4),
    'Corridor': ((55.4, 43.9, 10.75), (53.0, 48.2, 10.6), 18, 0.0),
    'Outside': ((62.0, 101.0, 7.2), (66.5, 74.0, 11.0), 32, 1.4),
}


def plan(s):
    """Cut 1.5 m above the floor, seen from above."""
    data = bpy.data.cameras.new('688 Plan')
    data.type, data.ortho_scale = 'ORTHO', 37
    data.clip_start, data.clip_end = 39.35, 60
    o = bpy.data.objects.new('688 Plan', data)
    s.collection.objects.link(o)
    o.location = TURN @ Vector((63-70, 61.5+50, 50))
    o.rotation_euler = (0, 0, TURN.to_euler().z)
    return o


def fill(s, panels, power):
    """Downward panels, building-frame centre and size in metres, power in watts per square metre."""
    for x, y, z, w, d in panels:
        data = bpy.data.lights.new('688 Fill', 'AREA')
        data.shape, data.size, data.size_y, data.energy = 'RECTANGLE', w, d, power*w*d
        o = bpy.data.objects.new('688 Fill', data)
        s.collection.objects.link(o)
        o.location = TURN @ Vector((x-70, y+50, z))
        o.rotation_euler = (0, 0, TURN.to_euler().z)
        o.visible_camera = False
        yield o


def render(version, draft):
    s = read('STREAM', version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    for mat in bpy.data.materials:
        for n in mat.node_tree.nodes if mat.node_tree else ():
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Emission Strength'].default_value = 0
    s.cycles.samples = 24 if draft else 160
    s.cycles.use_denoising = True
    s.cycles.seed = 688
    s.render.resolution_x, s.render.resolution_y = (480, 300) if draft else (1440, 900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    state = 'before' if version == OLD else 'after'
    for key in [*SHOTS, 'Plan']:
        if 'only' in sys.argv and key not in sys.argv:
            continue
        if key == 'Plan':
            s.camera, s.view_settings.exposure = plan(s), 0.0
            s.render.resolution_x = s.render.resolution_y = 600 if draft else 1200
        else:
            eye, target, lens, ev = SHOTS[key]
            s.camera = camera('688 '+key, eye, target, lens)
            s.view_settings.exposure = ev
        lamps = list(fill(s, {'Corridor': [(53.25, 45.6, 13.0, 9, 2.4)], 'Plan': [(63, 61, 12.6, 36, 40)]}.get(key, ()), 12))
        s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+state+'.png'))
        bpy.ops.render.render(write_still=True)
        for o in lamps:
            bpy.data.objects.remove(o)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    draft = 'draft' in sys.argv
    if 'old' in sys.argv:
        render(OLD, draft)
    render(NEW, draft)
