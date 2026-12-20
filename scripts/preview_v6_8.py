"""Temporary close-up in the building with existing daylight and no studio lamps."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_8 import OUT, MODELS, BODY, render_setup
from stream_v6_4 import daylight

bpy.ops.wm.open_mainfile(filepath=str(MODELS/'STREAM_V6_8.blend'),use_scripts=False)
s = bpy.context.scene
bpy.context.window.view_layer = s.view_layers['整楼']
render_setup(s)
daylight(s,True)
s.cycles.samples = 32
s.render.resolution_x,s.render.resolution_y = 1280,960
s.render.resolution_percentage = 100
s.view_settings.exposure = 2.05
frame = bpy.data.objects[BODY].matrix_world
cam = bpy.data.objects.new('Detail',bpy.data.cameras.new('Detail'))
s.collection.objects.link(cam)
s.camera = cam
cam.data.lens = 46
cam.location = frame@Vector((-.95,-2.48,1.24))
cam.rotation_euler = (frame@Vector((0,-.1,.48))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath = str(OUT/'Installed.png')
bpy.ops.render.render(write_still=True)
