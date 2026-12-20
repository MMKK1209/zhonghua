"""Matched Cycles studies, no area lights, luminous screens or artificial sky panels."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_4 import daylight, render_setup, ROOT, MODELS

OUT = ROOT/'previews/V6_8_1'
SHOTS = [('6.4', 'Forum', 1.65), ('6.4', 'Seat', 1.2),
         ('6.7', '1F_N2', 3.0), ('6.7', '4F_Atrium', 4.65),
         ('6.6', 'Lift', 4.95)]


def render(version, tag):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/f'STREAM_{version}.blend'), use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    for m in bpy.data.materials:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                assert not n.inputs['Emission Strength'].is_linked
                n.inputs['Emission Strength'].default_value = 0
            assert n.type != 'EMISSION'
    assert [o.name for o in s.objects if o.type == 'LIGHT' and not o.hide_render] == ['SUN-西南']
    s.cycles.samples = 48
    s.cycles.seed = 681
    s.render.resolution_x, s.render.resolution_y = 1440, 900
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    for v, name, ev in SHOTS:
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = bpy.data.objects[f'V{v} | {name}']
        s.view_settings.exposure = ev
        s.render.filepath = str(OUT/f'{name}_{tag}.png')
        print(tag, name, ev, s.camera.data.lens, s.camera.matrix_world, flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True, parents=True)
    if 'after' not in sys.argv:
        render('V6_8', 'before')
    if 'before' not in sys.argv:
        render('V6_8_1', 'after')
