"""Refresh all 49 custom previews in a temporary studio, derived from modules_v6_4."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_4 import UV, ROOT, render_setup
from stream_v6_8_1 import path, KIT, NEW

DEST = path(KIT, NEW)


def thumbnails():
    # Temporary studio isolated from the saved asset file.
    temp = ROOT.parent/'build'/'v681_thumbs'
    temp.mkdir(exist_ok=True,parents=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    render_setup(s)
    s.cycles.samples = 12
    s.render.resolution_x = s.render.resolution_y = 256
    s.render.resolution_percentage = 100
    s.render.film_transparent = True
    s.world = bpy.data.worlds.new('Preview')
    s.world.color = (.30,.31,.33)
    cam = bpy.data.objects.new('Preview',bpy.data.cameras.new('Preview'))
    s.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    s.camera = cam
    lamps = []
    for v,w in [((-2,-4,6),700),((4,3,4),500),((1,-2,-3),180)]:
        lamp = bpy.data.objects.new('Softbox',bpy.data.lights.new('Softbox','AREA'))
        s.collection.objects.link(lamp)
        lamp.data.energy,lamp.data.size = w,4
        lamp.rotation_euler = Vector(v).to_track_quat('Z','Y').to_euler()
        lamps.append((lamp,Vector(v)))
    paths = []
    def shot(item,pts,angle):
        axis = Vector(angle).normalized()
        rot = axis.to_track_quat('Z','Y')
        coords = [rot.inverted()@p for p in pts]
        lo,hi = [Vector(fn(v[i] for v in coords) for i in range(3)) for fn in (min,max)]
        pivot = rot@((lo+hi)*.5)
        cam.data.ortho_scale = max((hi-lo).xy)*1.14
        cam.location = pivot+axis*14
        cam.rotation_euler = rot.to_euler()
        for lamp,v in lamps:
            lamp.location = pivot+v
        path = temp/f'{len(paths):02d}.png'
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        paths.append((item.name,str(path)))
    groups = [g for g in bpy.data.collections if g.asset_data]
    for g in groups:
        for other in groups:
            other.hide_render = other!=g
        pts = [o.matrix_world@v.co for o in g.objects for v in o.data.vertices]
        angle = (.48,-1,.41)
        if any(k in g.name for k in ('灯','风口','吊顶','空调')):
            angle = (.35,-1,-.9)
        if '讲台' in g.name:
            angle = (-.56,1,.77)
        if '扶手' in g.name:
            angle = (1,-.22,.27)
        if '电梯' in g.name:
            angle = (.3,1,.22)
        shot(g,pts,angle)
    for g in groups:
        g.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.43)
    ball = bpy.context.object
    ball.data.uv_layers.active.name = UV
    bpy.ops.object.shade_smooth()
    for m in bpy.data.materials:
        if not m.asset_data:
            continue
        ball.data.materials.clear()
        ball.data.materials.append(m)
        shot(m,[v.co for v in ball.data.vertices],(.35,-1,.18))
    bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
    assert len(paths)==49
    for name,path in paths:
        data = bpy.data.materials if name in bpy.data.materials else bpy.data.collections
        with bpy.context.temp_override(id=data[name]):
            assert bpy.ops.ed.lib_id_load_custom_preview(filepath=path)=={'FINISHED'}
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)


if __name__ == '__main__':
    assert bpy.app.background
    bpy.ops.wm.open_mainfile(filepath=str(DEST), use_scripts=False)
    thumbnails()
