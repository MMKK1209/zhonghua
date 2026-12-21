"""Render five rail joints and an atrium overview in identical natural lighting."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_8_6 import OLD, NEW, OUT, read
from stream_v6_4 import camera, daylight, render_setup

SHOTS = {
    'Corner': ((37.42,38.57,9.31),(38.6,39.69,8.99),39,2.2),
    'F2': ((39.98,41.29,10.78),(38.93,39.82,9.99),25,2.15),
    'F3': ((39.91,38.39,15.28),(38.91,39.75,14.59),26,1.45),
    'F4W': ((30.22,41.55,19.78),(29.32,39.77,18.97),27,1.65),
    'F4C': ((38.02,41.49,19.78),(38.78,39.79,19.0),27,1.35),
    'F4E': ((49.67,38.28,19.28),(48.46,39.75,18.98),27,1.85),
    'North': ((40.45,25.6,15.9),(39.4,40.0,14.95),21,1.45),
}


def render(version,draft):
    s = read('STREAM',version)
    s.render.engine='CYCLES'
    render_setup(s)
    daylight(s,True)
    for mat in bpy.data.materials:
        for n in mat.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                assert not n.inputs['Emission Strength'].is_linked
                n.inputs['Emission Strength'].default_value = 0
            assert n.type!='EMISSION'
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 686
    s.render.resolution_x, s.render.resolution_y = (480,300) if draft else (1440,900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    state = 'before' if version==OLD else 'after'
    for key,(eye,target,lens,ev) in SHOTS.items():
        if 'only' in sys.argv and key not in sys.argv:
            continue
        s.camera = camera('686 '+key,eye,target,lens)
        s.view_settings.exposure=ev
        s.render.filepath=str(OUT/(('draft_' if draft else '')+key+'_'+state+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True,exist_ok=True)
    draft = 'draft' in sys.argv
    if not draft:
        render(OLD,False)
    render(NEW,draft)
