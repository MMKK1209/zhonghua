"""Reproduce the reported North shot and inspect the corner from above and at 3F eye level."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_8_5 import OLD, NEW, OUT, X, Y, read
from stream_v6_8_4 import PREFIX
from preview_v6_8_4 import SUN, TURN, trial, daylight, render_setup
from stream_v6_4 import camera

VIEWS = {
    'Landing': ((51.5,34.5,15.28),(X,Y,14.88),26,2.0),
    'Detail': ((40.0,23.0,19.78),(X,Y,15.82),45,1.5)
}


def render(version):
    s = read('STREAM',version)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s,True)
    for mat in bpy.data.materials:
        for n in mat.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                assert not n.inputs['Emission Strength'].is_linked
                n.inputs['Emission Strength'].default_value = 0
            assert n.type != 'EMISSION'
    draft = 'draft' in sys.argv
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 683
    s.render.resolution_x, s.render.resolution_y = (480,300) if draft else (1440,900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    suffix = 'before' if version==OLD else 'after'
    for name in ('Landing','Detail','North'):
        if name=='North':
            # Only this view uses the V6.8.4 temporary test window, matching the screenshot.
            trial(s)
            sun = s.objects['SUN-西南']
            sun.rotation_euler = (TURN@Vector(SUN['low'])).to_track_quat('Z','Y').to_euler()
            s.camera = s.objects[PREFIX+'North']
            ev = 1.25
        else:
            eye,target,lens,ev = VIEWS[name]
            s.camera = camera('685 '+name,eye,target,lens)
        s.view_settings.exposure = ev
        s.render.filepath = str(OUT/(('draft_' if draft else '')+name+'_'+suffix+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True,exist_ok=True)
    if 'draft' not in sys.argv:
        render(OLD)
    render(NEW)
