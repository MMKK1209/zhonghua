"""同机位预览。blender -b 模型.blend -P scripts/preview_campus_0_1_0.py -- 前缀 [输出目录] [镜头名...]"""
import bpy, sys
from math import radians
from pathlib import Path
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index('--')+1:]
tag = args[0]; out = Path(args[1]) if len(args) > 1 else Path(__file__).resolve().parents[1]/'previews/Campus_0_1_0'; only = args[2:]
out.mkdir(parents=True, exist_ok=True)
turn = Matrix.Rotation(radians(-15), 4, 'Z'); M = Matrix.Translation(turn@Vector((-70, 50, 0)))@turn
# 名称: (机位, 目标, 正交宽度或 None, 焦距)，局部坐标，z 为相对 25.60 的高度
VIEWS = {
 'Plan': ((78,-67,400), (78,-67,0), 460, 0), 'Aerial': ((-120,-430,260), (78,-60,0), None, 40),
 'WestSteps': ((-34,-62,22), (6,-22,2), None, 28), 'Lane': ((-8,-22,7), (-7,60,3), None, 24), 'Canteen': ((108,-150,30), (70,-95,1), None, 30),
 'TowerSteps': ((140,-62,16), (188,-26,5), None, 28), 'Dorm': ((285,-130,45), (222,-40,8), None, 32), 'Intl': ((205,-20,38), (152,26,4), None, 30), 'Stand': ((-34,-175,14), (2,-138,1), None, 30),
 'North': ((-40,150,45), (20,70,3), None, 30)}
sc = bpy.context.scene; r = sc.render
r.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = .35
sc.display.render_aa = '8'; sc.display.light_direction = (-.4, .5, .75)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 1.1
if sc.world: sc.world.color = (.35,.42,.5)
r.film_transparent = False; r.resolution_percentage = 100; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 88
for o in sc.objects:
    if '背景' in o.name or o.type == 'EMPTY': o.hide_render = True
for n, (e, t, w, f) in VIEWS.items():
    if only and n not in only: continue
    d = bpy.data.cameras.new(n); c = bpy.data.objects.new('预览_'+n, d); sc.collection.objects.link(c); d.clip_end = 3000; d.clip_start = .1
    a, b = M@Vector(e), M@Vector(t); c.location = a
    if w: d.type = 'ORTHO'; d.ortho_scale = w; c.rotation_euler = (0, 0, radians(-15)); r.resolution_x, r.resolution_y = 2200, 1840
    else: d.lens = f; c.rotation_euler = (b-a).to_track_quat('-Z', 'Y').to_euler(); r.resolution_x, r.resolution_y = 1600, 1000
    sc.camera = c; r.filepath = str(out/f'{tag}_{n}.jpg'); bpy.ops.render.render(write_still=True); print('DONE', n)
