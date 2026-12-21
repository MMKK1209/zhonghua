"""Render the same camera with and without artificial emission. No source edits."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_4 import daylight, render_setup, camera
from stream_v6_8_2 import NEW as OLD, ROOT, read

OUT = ROOT/'previews/V6_8_3'
SHOTS = {'1F_N2':2.55, '2F_W1':2.85, '3F_N2':2.55, '4F_E1':2.85, '4F_Atrium':3.65}
DETAILS = {
    'D03': ((21.35,30.94,5.76),(20.72,33.17,5.53),18,6.0),
    'D50': ((9.47,42.42,10.78),(10.43,44.86,11.18),23,5.35)
}


def render(version, details):
    s = read('STREAM',version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s,True)
    assert [o.name for o in s.objects if o.type=='LIGHT' and not o.hide_render]==['SUN-西南']
    draft = 'draft' in sys.argv
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 683
    s.render.resolution_x, s.render.resolution_y = (480,300) if draft else (1440,900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    cams = {name:(camera(name,eye,target,lens),ev) for name,(eye,target,lens,ev) in DETAILS.items()} if details else {
            name:(s.objects['V6.7 | '+name],ev) for name,ev in SHOTS.items()}
    if not details:
        cams['Sky'] = (camera('Sky',(41.8,20.0,19.78),(41.8,46.0,24.35),19),1.25)
    for state in (['before' if version==OLD else 'after'] if details else ['lit','day']):
        if state!='lit':
            for mat in bpy.data.materials:
                for n in mat.node_tree.nodes:
                    if n.type=='BSDF_PRINCIPLED':
                        assert not n.inputs['Emission Strength'].is_linked
                        n.inputs['Emission Strength'].default_value = 0.
                    assert n.type!='EMISSION'
        for name,(cam,ev) in cams.items():
            if 'only' in sys.argv and name not in sys.argv:
                continue
            s.camera = cam
            s.view_settings.exposure = ev
            s.render.filepath = str(OUT/(('draft_' if draft else '')+name+'_'+state+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    if 'details' in sys.argv:
        render(OLD if 'before' in sys.argv else 'V6_8_3',True)
    else:
        render(OLD if 'base' in sys.argv else 'V6_8_3',False)
