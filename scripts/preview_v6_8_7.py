"""Render the V6.8.7 stair fixes from fixed cameras, before and after, in identical daylight.

Options after --: draft (480 x 300, 5 samples, new version only), only KEY..., gpu.
Temporary cameras and light settings are not saved.
"""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_7 import OLD, NEW, OUT, read
from stream_v6_4 import camera, daylight, render_setup

# Building frame, metres. Eye heights are 1.6 m above the floor or landing that is stood on.
SHOTS = {
    'W1': ((10.9, 21.75, 5.75), (1.2, 23.3, 6.85), 15, 4.6),
    'W2': ((10.9, 24.55, 10.75), (0.9, 22.3, 8.0), 15, 3.4),
    'W3': ((0.75, 21.75, 13.0), (6.2, 23.8, 14.6), 14, 2.6),
    'E1': ((67.9, 17.3, 5.75), (77.3, 19.4, 6.45), 16, 6.4),
    'N1': ((31.55, 49.9, 10.75), (31.5, 59.0, 11.9), 15, 3.0),
}


def render(version, draft):
    s = read('STREAM', version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    for mat in bpy.data.materials:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                assert not n.inputs['Emission Strength'].is_linked
                n.inputs['Emission Strength'].default_value = 0
            assert n.type != 'EMISSION'
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 687
    s.render.resolution_x, s.render.resolution_y = (480, 300) if draft else (1440, 900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    state = 'before' if version == OLD else 'after'
    for key, (eye, target, lens, ev) in SHOTS.items():
        if 'only' in sys.argv and key not in sys.argv:
            continue
        s.camera = camera('687 '+key, eye, target, lens)
        s.view_settings.exposure = ev
        s.render.filepath = str(OUT/(('draft_' if draft else '')+key+'_'+state+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    draft = 'draft' in sys.argv
    if draft and 'old' in sys.argv:
        render(OLD, True)
    if not draft:
        render(OLD, False)
    render(NEW, draft)
