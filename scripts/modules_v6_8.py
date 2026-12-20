"""Extend the packed V6.4 kit with isolated assets from the V6.8 building."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
import modules_v6_4 as old
from stream_v6_8 import GROUP, BODY, NOTE, MODELS, OUT, ROOT, UV, unwrap, render_setup
from stream_v6_6 import LIFT

DEST = MODELS/'STREAM_Modules_V6_8.blend'
SRC = MODELS/'STREAM_V6_8.blend'
TEMP = ROOT.parent/'build'/'v68_thumbs'
BOX = 'V68 | 通用室内消火栓箱'
SINGLES = [
    ('深框高窗','GEO-V6.5 北廊 686 | 深框高窗',(-4,3,1.6),'窗框底中'),
    ('回廊筒灯','GEO-V6.6 回廊 | 筒灯 01',(-5,-2,2.7),'顶面中心'),
    ('双人实验台','SM_V67_1F_C1_实验台_001',(-4,-4,0),'落地中心，使用者朝 +Y'),
    ('水槽柜','SM_V67_1F_N1_水槽柜_004',(-3.15,-4,0),'落地中心，龙头朝 −Y'),
    ('阶梯教室联排椅','SM_V67_1F_E 阶梯教室_联排椅_001',(-4,-4.7,0),'底面中心，面向 +Y'),
    ('万向抽气罩','SM_V67_1F_N1_万向抽气罩_004',(-4,-4,2.7),'吊杆顶中'),
    ('长条平板吊灯','SM_V67_1F_C1_长条灯_01',(-4,-2,2.7),'格栅下沿中心'),
    ('黑板灯','SM_V67_1F_C1_黑板灯_1',(-2.5,-2,2.7),'格栅下沿中心'),
    ('四向嵌顶空调面板','SM_V67_1F_C1_嵌顶空调_13',(-1,-2,2.7),'吊顶面中心'),
    ('平板灯','SM_V67_1F_卫生间 13_平板灯_01',(1,-2,2.7),'顶面中心'),
    ('深色方形风口','SM_V67_1F_走廊_深色风口_02',(1,-3,2.7),'顶面中心'),
    ('嵌装小筒灯','SM_V67_1F_走廊_小筒灯_001',(2,-3,2.7),'顶面中心'),
    ('钟形灯','SM_V67_3F_回廊_钟形灯_01',(3,-3,2.7),'顶面中心')]
EXTRA = ['V6.7 | 灰色横贴墙砖','V6.7 | 门凹口青蓝涂料','V6.7 | 门凹口黄色涂料',
         'V6.2 | 厅门拉丝板','V6.2 | 深灰铝型材','V6.2 | 密封条']


def register(g,name,pos,note):
    g.name = 'V68 | '+name
    bpy.context.scene.collection.children.link(g)
    g.instance_offset = pos
    g.asset_mark()
    g.asset_data.description = note
    if g.name==BOX:
        for tag in ('消防栓','消火栓','消防箱','fire hydrant'):
            g.asset_data.tags.new(tag)
    g['插入点与用途'],g['来源'] = note,SRC.name
    bpy.context.view_layer.update()
    lo,hi = old.bounds(g)
    g['尺寸 m'] = [round(v,5) for v in hi-lo]
    for o in g.objects:
        if UV not in o.data.uv_layers:
            unwrap(o,'plain')


def build():
    bpy.ops.wm.open_mainfile(filepath=str(old.DEST),use_scripts=False)
    s = bpy.context.scene
    s.name = 'STREAM | V6.8 构件库'
    with bpy.data.libraries.load(str(SRC),link=False) as (src,dst):
        dst.collections = [GROUP,'V6.6 | D31','V6.6 | 二层电梯厅']
        dst.objects = [row[1] for row in SINGLES]
        dst.materials = EXTRA.copy()
    box,door,lift = dst.collections
    box.objects[BODY].matrix_world = Matrix.Translation((2,0,.65))
    register(box,'通用室内消火栓箱',(2,0,.65),'背面底中，正面朝 −Y。箱体开度 0–1。'+NOTE)
    for g,name,base,pos in [(door,'D31 双扇门','GEO-V6.6 D31 门套',(-6,0,0)),
                            (lift,'E02 电梯厅门',LIFT,(4,0,0))]:
        root = g.objects[base]
        transform = Matrix.Translation(pos) @ root.matrix_basis.inverted()
        for o in list(g.objects):
            if g==lift and not o.name.startswith('GEO-V6.6 E02'):
                g.objects.unlink(o)
                continue
            if not o.parent:
                o.matrix_world = transform @ o.matrix_basis
            if o.animation_data:
                for f in o.animation_data.drivers:
                    d = f.driver
                    d.expression = d.expression.replace('t*e','0').replace('u>=1','True')
                    for v in list(d.variables):
                        if v.name in ('t','e','u'):
                            d.variables.remove(v)
        if g==lift:
            del root['二层位置']
        register(g,name,pos,'门洞底中，门套开度 0–1。仅保留本地驱动。')
    for o,(name,_,pos,note) in zip(dst.objects,SINGLES,strict=True):
        assert o and not o.parent,name
        g = bpy.data.collections.new(name)
        g.objects.link(o)
        o.rotation_euler = (0,0,0)
        if name=='深框高窗':
            lo,hi = Vector(o.bound_box[0]),Vector(o.bound_box[6])
            pivot = (lo+hi)*.5
            pivot.z = lo.z
            o.data.transform(Matrix.Translation(-pivot))
        o.location = pos
        o.name = 'SM_V68_'+name
        register(g,name,pos,note)
    # Resolve identical source materials inherited from the earlier kit.
    for m in list(bpy.data.materials):
        if m.name.endswith('.001') and m.name[:-4] in bpy.data.materials:
            m.user_remap(bpy.data.materials[m.name[:-4]])
            bpy.data.materials.remove(m)
    index = bpy.data.texts.new('V6.8 | 材质索引')
    index.write('资产名 / 粗糙度 / 金属度 / 映射说明\n')
    for m in bpy.data.materials:
        if m.name.startswith('MAT_V68_') or m.name in EXTRA:
            m.asset_mark()
            m.use_fake_user = True
        if not m.asset_data:
            continue
        bs = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        rough,metal = bs.inputs['Roughness'],bs.inputs['Metallic']
        m.roughness,m.metallic = rough.default_value,metal.default_value
        mapping = '常量'
        if m.name==EXTRA[0]:
            mapping = '活动 UV 每 1.2 m 重复，砖面 300 × 100 mm'
        elif any(n.type=='UVMAP' for n in m.node_tree.nodes):
            mapping = UV+' 每 1.6 m 重复'
        m['映射说明'] = mapping
        def display(socket):
            return '节点控制' if socket.is_linked else f'{socket.default_value:.3f}'
        index.write(f'{m.name} / {display(rough)} / {display(metal)} / {mapping}\n')
    bpy.data.texts['使用说明'].write('\nV6.8 新增实验室、顶面、门窗和通用消火栓箱。选择箱体调节「开度」。\n'+NOTE)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)


def studio():
    bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
    TEMP.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    render_setup(s)
    s.render.resolution_percentage = 100
    s.world = bpy.data.worlds.new('Studio')
    s.world.color = (.26,.28,.31)
    cam = bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.type = 'ORTHO'
    lamps = []
    for v,w,size in [((-2,-3,4),390,3),((4,2,3),460,3),((1,-2,-2),110,2)]:
        lamp = bpy.data.objects.new('Studio',bpy.data.lights.new('Studio','AREA'))
        s.collection.objects.link(lamp)
        lamp.data.energy,lamp.data.size = w,size
        lamp.rotation_euler = Vector(v).to_track_quat('Z','Y').to_euler()
        lamps.append((lamp,Vector(v)))
    def shot(objs,axis,path,res=256):
        bpy.context.view_layer.update()
        axis = Vector(axis).normalized()
        rot = axis.to_track_quat('Z','Y')
        pts = [rot.inverted()@(o.matrix_world@v.co) for o in objs for v in o.data.vertices]
        lo,hi = [Vector(fn(p[i] for p in pts) for i in range(3)) for fn in (min,max)]
        center = rot@((hi+lo)*.5)
        cam.location,cam.rotation_euler = center+axis*12,rot.to_euler()
        cam.data.ortho_scale = max((hi-lo).xy)*1.16
        for lamp,v in lamps:
            lamp.location = center+v
        s.render.resolution_x = s.render.resolution_y = res
        s.render.film_transparent = res==256
        s.cycles.samples = 32 if res==256 else 48
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
    groups = [g for g in bpy.data.collections if g.asset_data]
    paths = {}
    for g in groups:
        if not g.name.startswith('V68 |'):
            continue
        for c in groups:
            c.hide_render = c!=g
        axis = (.48,-1,-.8 if any(k in g.name for k in ('灯','风口','空调')) else .38)
        if '电梯' in g.name:
            axis = (.3,1,.22)
        paths[g.name] = TEMP/f'{len(paths)}.png'
        shot(g.objects,axis,paths[g.name])
        if g.name==BOX:
            for a,label in [(0,'Cabinet'),(.81,'Interior')]:
                g.objects[BODY]['开度'] = float(a)
                g.objects[BODY].update_tag()
                shot(g.objects,(.35,-1,.19),OUT/(label+'.png'),960)
    for g in groups:
        g.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.43)
    ball = bpy.context.object
    ball.data.uv_layers.active.name = UV
    bpy.ops.object.shade_smooth()
    for m in bpy.data.materials:
        if m.asset_data and (m.name in EXTRA or m.name.startswith('MAT_V68_')):
            ball.data.materials.clear()
            ball.data.materials.append(m)
            paths[m.name] = TEMP/f'{len(paths)}.png'
            shot([ball],(.35,-1,.18),paths[m.name])
    bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
    for name,path in paths.items():
        item = bpy.data.collections.get(name) or bpy.data.materials[name]
        with bpy.context.temp_override(id=item):
            assert bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))=={'FINISHED'}
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)


if __name__=='__main__':
    assert bpy.app.background
    if 'renderonly' not in sys.argv:
        build()
    if 'saveonly' not in sys.argv:
        studio()
