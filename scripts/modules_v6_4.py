"""Extract editable, anchored modules without bringing the campus or its animation into the kit."""
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_4 import MODELS, RECIPES, UV, render_setup, ROOT

SOURCE = MODELS/'STREAM_V6_4.blend'
DEST = MODELS/'STREAM_Modules_V6_4.blend'
# Each asset has an insertion point independent of its location in the overview.
GROUPS = [
    ('D21 平开门','V6.3 | D21',(-4,0,0),'门洞底中，门套或门扇的开度为 0–1。开向沿用样板。'),
    ('多媒体讲台','多媒体讲台 | LOD0',(0,-2,0),'底面中心，校区同款推定，教师站在 +Y 侧。'),
    ('组合白板','组合白板 | LOD0',(0,0,1),'贴墙底中，横移书写板的局部 X 为 0 至 −2.13 m。')]
SINGLES = [
    ('W02 北入口固定玻璃','GEO-V6.2 W02 北入口固定玻璃与上亮',(0,5,0),'入口中轴处楼面，固定边窗、上亮与嵌条。'),
    ('明装筒灯','SM_V632_首层筒灯_01',(3,-2,2.7),'安装面中心，照片 30、31、33 同类外观，规格推定。'),
    ('条形风口','SM_V632_首层条形风口_01',(4.1,-2,2.7),'安装面中心，照片可见条形风口，百叶与尺寸推定。'),
    ('课桌','SM_V632_课桌_01',(-2,-4,0),'底面中心，朝 +Y，校区样式 LOD1。'),
    ('课椅','SM_V632_课椅_01',(-2,-4.45,0),'底面中心，朝 +Y，校区样式 LOD1。'),
    ('梯中扶手','GEO-V5 1F | 大阶梯 · 梯中分段扶手',(7,-6,0),'整体包围盒底中。按原梯坡度使用，照片 33。'),
    ('吊顶单板','GEO-V6.3.1 教室 | 吊顶、边角线与窗头封板',(2,-2,2.7),'天花可见面中心，提取第一块板。教室模数待核。'),
    ('灰褐座板','GEO-V6 1F | 木座面',(0,-4,.48),'板底中心，截取首级第一片，形状随梯段变化。')]


def bounds(group):
    pts = [o.matrix_world@Vector(p) for o in group.objects for p in o.bound_box]
    return [Vector(fn([v[i] for v in pts]) for i in range(3)) for fn in (min,max)]


def register(group,name,pos,note):
    group.name = 'V64 | '+name
    bpy.context.scene.collection.children.link(group)
    group.instance_offset = pos
    group.asset_mark()
    group.asset_data.description = note
    group['插入点与用途'] = note
    group['来源'] = SOURCE.name
    bpy.context.view_layer.update()
    a,b = bounds(group)
    group['尺寸 m'] = [round(x,5) for x in b-a]
    print(group.name,tuple(round(x,4) for x in b-a))


def isolate(o,start):
    # The selected source panel is a complete closed box with eight consecutive vertices.
    mesh = o.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not start<=v.index<start+8],context='VERTS')
    assert len(bm.faces)==6 and len({f.material_index for f in bm.faces})==1
    idx = next(iter(bm.faces)).material_index
    mat = mesh.materials[idx]
    for f in bm.faces:
        f.material_index = 0
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.clear()
    mesh.materials.append(mat)
    mesh.update()


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'STREAM | V6.4 构件库'
    scene.unit_settings.system = 'METRIC'
    with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dst):
        dst.collections = [r[1] for r in GROUPS]
        dst.objects = [r[1] for r in SINGLES]
        dst.materials = [m for m in src.materials if m.startswith('MAT_V64_')]
    for m in dst.materials:
        if not m.asset_data:
            m.asset_mark()
        m.use_fake_user = True
    for group,(name,_,pos,note) in zip(dst.collections,GROUPS,strict=True):
        if group.asset_data:
            group.asset_clear()
        if name.startswith('D21'):
            # Retain the original local door and arm drivers, removing the scene demo input.
            frame = next(o for o in group.objects if o.name.endswith('门套'))
            for o in group.objects:
                if o.animation_data:
                    for f in o.animation_data.drivers:
                        d = f.driver
                        assert 't*e' in d.expression
                        d.expression = d.expression.replace('t*e','0')
                        for v in list(d.variables):
                            if v.name in ('t','e'):
                                d.variables.remove(v)
            root = frame
        else:
            root = next(o for o in group.objects if not o.parent)
        transform = Matrix.Translation(Vector(pos)) @ root.matrix_basis.inverted()
        for o in group.objects:
            if not o.parent:
                o.matrix_world = transform @ o.matrix_basis
        register(group,name,pos,note)
    for o,(name,_,pos,note) in zip(dst.objects,SINGLES,strict=True):
        assert o and not o.parent
        if o.asset_data:
            o.asset_clear()
        group = bpy.data.collections.new('module')
        group.objects.link(o)
        o.rotation_euler = (0,0,0)
        if name in ('吊顶单板','灰褐座板','梯中扶手'):
            if name!='梯中扶手':
                isolate(o,8 if name=='吊顶单板' else 0)
            verts = [v.co.copy() for v in o.data.vertices]
            pivot = Vector([(min(v[i] for v in verts)+max(v[i] for v in verts))/2 for i in range(3)])
            pivot.z = min(v.z for v in verts)
            o.data.transform(Matrix.Translation(-pivot))
            o.data.update()
        o.name = 'SM_V64_'+name
        o.location = pos
        register(group,name,pos,note)
    bpy.data.texts.new('使用说明').write(
        '资产浏览器选择当前文件。使用追加方式插入集合，关闭实例化以编辑部件。\n'
        '集合的实例偏移量为安装基准点，选中集合可查尺寸和来源。\n'
        '门套与门扇的开度为 0–1，组合白板的横移书写板沿局部 X 移动。\n'
        '部分资产沿用校区通用款式与推定尺寸。详见集合说明和各材质的照片属性。')
    bpy.context.preferences.filepaths.save_version = 0
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance = 23
            area.spaces.active.region_3d.view_location = (1,0,2)
            area.spaces.active.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)


def thumbnails():
    # Temporary studio isolated from the saved asset file.
    temp = ROOT.parent/'build'/'v64_thumbs'
    temp.mkdir(exist_ok=True,parents=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    render_setup(s)
    s.cycles.samples = 12
    s.render.resolution_x = s.render.resolution_y = 320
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
        if any(k in g.name for k in ('筒灯','风口','吊顶')):
            angle = (.35,-1,-.9)
        if '讲台' in g.name:
            angle = (-.56,1,.77)
        if '扶手' in g.name:
            angle = (1,-.22,.27)
        shot(g,pts,angle)
    for g in groups:
        g.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.43)
    ball = bpy.context.object
    ball.data.uv_layers.active.name = UV
    bpy.ops.object.shade_smooth()
    for m in bpy.data.materials:
        if not m.name.startswith('MAT_V64_'):
            continue
        ball.data.materials.clear()
        ball.data.materials.append(m)
        shot(m,[v.co for v in ball.data.vertices],(.35,-1,.18))
    bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
    for name,path in paths:
        data = bpy.data.materials if name.startswith('MAT_') else bpy.data.collections
        with bpy.context.temp_override(id=data[name]):
            assert bpy.ops.ed.lib_id_load_custom_preview(filepath=path)=={'FINISHED'}
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)


def verify():
    bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
    assert not bpy.data.libraries
    groups = [g for g in bpy.data.collections if g.asset_data]
    assert len(groups)==len(GROUPS)+len(SINGLES)
    assert len([m for m in bpy.data.materials if m.asset_data and m.name.startswith('MAT_V64_')])==len(RECIPES)
    for item in groups+[m for m in bpy.data.materials if m.name.startswith('MAT_V64_')]:
        assert item.preview and min(item.preview.image_size)>0,item.name
    for group in groups:
        a,b = bounds(group)
        assert (b-a-Vector(group['尺寸 m'])).length<.00002
        for o in group.objects:
            assert o.data.uv_layers.active and not o.hide_render
            for m in o.data.materials:
                for node in m.node_tree.nodes:
                    if node.type=='TEX_IMAGE':
                        assert node.image.packed_file
                    if node.type=='UVMAP':
                        assert node.uv_map in o.data.uv_layers
    door = bpy.data.collections['V64 | D21 平开门']
    frame = next(o for o in door.objects if o.name.endswith('门套'))
    leaf = next(o for o in door.objects if o.name.endswith('门扇'))
    arm = next(o for o in door.objects if o.name.endswith('连杆'))
    board = next(o for o in bpy.context.scene.objects if '横移书写板' in o.name)
    for i in range(13):
        t = i/12
        frame['开度'] = t
        frame.update_tag()
        board.location.x = -2.13*t
        bpy.context.view_layer.update()
        assert abs(leaf.rotation_euler.z-1.57079633*t)<.00001
        assert ((arm.matrix_world@Vector((0,.315,0)))-arm.constraints[0].target.matrix_world.translation).length<.0001
        assert abs(board.matrix_local.translation.x+2.13*t)<.00001
    print('PASS: 11 editable modules, 10 materials, packed textures, door and board at 13 positions')


if __name__=='__main__':
    assert bpy.app.background
    build()
    thumbnails()
    verify()
