"""Render the vegetation pack from models/vegetation/plants. blender -b --factory-startup ... -P this -- <output folder> [samples] [name ...]"""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vegetation_assets as V
import vegetation_files as F

args = sys.argv[sys.argv.index('--')+1:]
out = Path(args[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
samples = int(args[1]) if len(args) > 1 else 48
only = args[2:]
sc = bpy.data.scenes.new('预览'); bpy.context.window.scene = sc
sc.render.engine = 'CYCLES'; print(V.gpu(sc)); sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 32
sc.view_settings.view_transform = 'AgX'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
sc.world = bpy.data.worlds.new('预览'); sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .74, .9, 1); bg.inputs['Strength'].default_value = 1.3
sun = bpy.data.objects.new('太阳', bpy.data.lights.new('太阳', 'SUN')); sun.data.energy = 4; sun.data.angle = .02; sun.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(sun)
gm = bpy.data.materials.new('预览地面'); gm.use_nodes = True
next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.42, .41, .39, 1)
me = bpy.data.meshes.new('地面'); me.from_pydata([(-60, -60, -.01), (60, -60, -.01), (60, 60, -.01), (-60, 60, -.01)], [], [(0, 1, 2, 3)]); me.materials.append(gm)
sc.collection.objects.link(bpy.data.objects.new('地面', me))
cam = bpy.data.objects.new('相机', bpy.data.cameras.new('相机')); sc.collection.objects.link(cam); sc.camera = cam


FILES = {r['name']: r['file'] for r in json.loads((F.PACK/'index.json').read_text(encoding='utf-8'))}


def plant(name):
    """The asset collection, read from its own file the first time it is needed."""
    return bpy.data.collections.get('ZB_'+name) or F.load(F.PLANTS/f'{FILES[name[:-5]]}.blend', ['ZB_'+name])[0]


def put(name, loc, turn=0., scale=1.):
    e = bpy.data.objects.new('摆_'+name, None); e.instance_type = 'COLLECTION'; e.instance_collection = plant(name)
    e.location = loc; e.rotation_euler.z = turn; e.scale = (scale,)*3; sc.collection.objects.link(e); return e


def shoot(file, eye, target, lens, w, h):
    cam.location = eye; cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = str(out/file); bpy.ops.render.render(write_still=True, scene=sc.name)


def clear():
    for o in [o for o in sc.collection.objects if o.name.startswith('摆_')]:
        bpy.data.objects.remove(o)


def pair(name):
    """LOD0 on the left, LOD1 on the right, from eye level."""
    cols = [plant(f'{name}_LOD{i}') for i in (0, 1)]
    pts = [v.co for o in cols[0].objects for v in o.data.vertices]
    w = max(max(abs(p.x), abs(p.y)) for p in pts)*2; h = max(p.z for p in pts)
    d = max(w*1.12, .9); lift = 1.3 if name.startswith('垂枝') else 0; h += lift
    wall = {'垂枝_花槽1m': (.3, 1.3), '爬藤_墙面': (.1, 2.9)}.get(name)      # these two hang on something
    if wall:
        me = bpy.data.meshes.new('摆_墙'); y, top = wall; me.from_pydata([(x, b, c) for x in (-1.6, 1.6) for b in (0, y) for c in (0, top)], [], [(0, 4, 5, 1), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5)])
        sc.collection.objects.link(bpy.data.objects.new('摆_墙', me))
    for i in (0, 1):
        put(f'{name}_LOD{i}', ((i-.5)*d, 0, lift), 0 if wall else .35)
    r = max(2*d, h*1.55)*1.12
    shoot(f'{FILES[name]}.jpg', (r*.12, -r*1.5, max(1.2, h*.45+r*.18)), (0, 0, h*.47), 50, 960, 620); clear()


def bed():
    """A planting like photo jx02, to judge the pieces together. Not a survey of the courtyard."""
    r = V.rng('组合')
    for x in range(-7, 8):
        for y in range(-3, 9):
            put('草坪_1m_LOD0', (x, y, 0), math.pi/2*r.integers(4))
    for i in range(5):
        put('绿篱_直段1m_LOD0', (1.1+i, .6, 0))
    put('绿篱_圆头_LOD0', (.6, .6, 0), math.pi)
    for i in range(4):
        put('绿篱_直段1m_LOD0', (-6.5+i, 4, 0))
    put('绿篱_圆头_LOD0', (-3, 4, 0))
    for i in range(46):
        put('观赏草_芒草_LOD0', (r.uniform(.6, 5.5), r.uniform(3, 5.6), 0), r.uniform(0, 6.28), r.uniform(.8, 1.1))
    for i in range(42):
        put('观赏草_粉黛乱子草_LOD0', (r.uniform(-1.6, 4), r.uniform(1.7, 2.8), 0), r.uniform(0, 6.28), r.uniform(.7, 1))
    for i in range(16):
        put('地被_条叶草_LOD0', (r.uniform(-4.6, -2), r.uniform(2.5, 3.2), 0), r.uniform(0, 6.28), r.uniform(.8, 1.2))
    put('乔木_羽叶树_LOD0', (-.4, 3.2, 0), 1.); put('灌木_圆冠多干_LOD0', (2.2, 7.4, 0)); put('乔木_低分枝树_LOD0', (-4.6, 6.4, 0), 2.)
    put('乔木_红枫_LOD0', (6.6, 7, 0)); put('灌木_圆球金边_LOD0', (-1.9, 6, 0)); put('灌木_圆球绿_LOD0', (-6.3, 5.8, 0))
    shoot('Scene_Bed.jpg', (-.6, -5.6, 1.75), (0, 3, 1.75), 26, 1440, 960); clear()


def path():
    """Trees, stakes and shrubs like photos 560B and xhs_07. Not a survey either."""
    r = V.rng('步道')
    for x in range(-9, 10):
        for y in range(-3, 15):
            put('草坪_1m_LOD0', (x, y, 0), math.pi/2*r.integers(4))
    for x, y, turn in ((-4.2, 3, 0.), (-4.9, 8.5, 2.)):
        put('乔木_香樟_LOD0', (x, y, 0), turn); put('配件_树撑四脚_LOD0', (x, y, 0), .4); put('配件_树干绑带_LOD0', (x, y, 0))
    put('乔木_操场绿荫树_LOD0', (3.2, 5.5, 0), 1.); put('乔木_操场绿荫树秋色_LOD0', (6.8, 11, 0), 3.); put('乔木_银杏_LOD0', (.4, 12.5, 0))
    for i in range(3):
        for j in range(5):
            put('地被_红叶1m_LOD0', (-6.6+i, 1+j, 0), math.pi/2*r.integers(4)) if i < 2 else None
    for i in range(6):
        put('地被_黄花1m_LOD0', (2.2+i, 8.2, 0), math.pi/2*r.integers(4))
    for i in range(8):
        put('绿篱_高篱1m_LOD0', (-8+i, 13.5, 0))
    put('灌木_芭蕉_LOD0', (-1.7, 6.5, 0)); put('灌木_芭蕉_LOD0', (-.8, 7.4, 0), 2., .8); put('灌木_红叶丛_LOD0', (4.9, 2.6, 0))
    for x, y in ((1.7, 1.4), (2.6, 1.9), (2.2, 2.6)):
        put('灌木_月季红花_LOD0', (x, y, 0), x*3)
    put('灌木_大叶丛_LOD0', (-2.4, 1.6, 0)); put('灌木_大叶丛_LOD0', (-3.1, .9, 0), 2.)
    shoot('Scene_Path.jpg', (-.4, -5.2, 1.7), (-.2, 4, 2.1), 25, 1440, 960); clear()


def garden():
    """The 13 plants added last, grouped like photo jx03 with tiles of the new covers in front. Not a survey."""
    r = V.rng('院子')
    for x in range(-10, 11):
        for y in range(-3, 15):
            put('草坪_1m_LOD0', (x, y, 0), math.pi/2*r.integers(4))
    put('乔木_乌桕红叶_LOD0', (.2, 7, 0), .6); put('乔木_枇杷_LOD0', (-4, 6.2, 0)); put('乔木_黄果树_LOD0', (4.2, 6.6, 0), 1.); put('乔木_银杏秋色_LOD0', (8.2, 12, 0))
    put('乔木_垂柳_LOD0', (-8.6, 12.5, 0)); put('乔木_紫薇_LOD0', (7, 6.4, 0)); put('灌木_散枝丛_LOD0', (-7, 5, 0)); put('灌木_苏铁_LOD0', (2.5, 3.4, 0), 1.)
    for x, y in ((-2.4, 3.1), (-1.5, 3.5), (-3.3, 3.4)):
        put('灌木_杜鹃_LOD0', (x, y, 0), x*5)
    for i, name in enumerate(('地被_窄叶常绿1m', '地被_草花1m', '地被_大吴风草1m', '地被_金叶1m')):
        for x in range(2):
            for y in range(2):
                put(name+'_LOD0', (-3.6+2.1*i+x, .4+y, 0), math.pi/2*r.integers(4))
    shoot('Scene_Garden.jpg', (-.3, -5.4, 1.9), (0, 4, 2.2), 25, 1440, 960); clear()


LAWNS = ('草坪_1m', '草坪_长草1m', '草坪_半黄1m', '草坪_圆叶1m', '草坪_稀疏1m', '草坪_落叶1m', '草坪_厚落叶1m')


def lawns():
    """3 x 3 m of each lawn side by side; the worn and leafy ones are mixed into plain lawn as they would be used."""
    r = V.rng('草坪组合')
    for i, name in enumerate(LAWNS):
        for x in range(3):
            for y in range(3):
                mixed = name in ('草坪_稀疏1m', '草坪_落叶1m') and (x+2*y) % 3 == 1
                put(('草坪_1m' if mixed else name)+'_LOD0', ((i % 4)*3.4-5.1+(i//4)*1.7+x-1, (i//4)*3.6+y, 0), math.pi/2*r.integers(4))
    shoot('Scene_Lawns.jpg', (0, -8.6, 5.6), (0, 1.9, 0), 27, 1440, 560); clear()


if __name__ == '__main__':
    names = list(FILES)
    # "1/2" and "2/2" split the work between two Blenders.
    if only and '/' in only[0]:
        k, n = map(int, only[0].split('/')); only = names[k-1::n]+(['组合', '步道', '院子', '草坪们'] if k == n else [])
    for name in only or names+['组合', '步道', '院子', '草坪们']:
        {'组合': bed, '步道': path, '院子': garden, '草坪们': lawns}.get(name, lambda: pair(name))()
