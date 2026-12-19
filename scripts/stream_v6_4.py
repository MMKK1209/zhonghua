"""Photo-led material pass for the atrium. Read only V6.3.2, save a new pair."""
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_3_2 import MODELS, ROOT, DRAFT, camera, render_setup
from stream_v6 import world, TURN

OUT = ROOT/'previews/V6_4'
UV = 'V64_Surface'
PITCH = 1.6
DEPTH = .60
SOURCES = {
    29:'af/6d9fb69e978ba05c1027287c4da432',
    30:'ce/bb03f3cdaca2291da77f561d70e610',
    31:'29/218b03b37d0e25b8d8d6a3989e80e3',
    33:'f9/24071acb80e4c776c9c5d7193f9243',
    34:'db/eda15e5776aab0ea502a0d5cc8f524',
    35:'80/3b07f0733566d70946a62d7cf38df7'}
# Albedo in linear RGB. The photographs indicate relative tone, not optical measurements.
# (label, colour, roughness, metallic, photos, observable finish, texture, contrast, relief mm)
RECIPES = {
    'seat': ('座板灰褐长纹',(.168,.151,.151),.53,0,[33,29],'顺座阶长边的灰褐纹理，前沿偏深','V64_LongGrain',.35,.16),
    'rail': ('扶手暖木色',(.52,.246,.095),.36,0,[29,33],'暖木色圆扶手，与座面色调不同','V6_Oak',.14,.055),
    'fin': ('格栅浅蜜色',(.524,.332,.164),.52,0,[29,30,31,33],'浅暖色竖向窄片，明暗随方向变化','V6_Oak',.085,.07),
    'step': ('浅灰细粒踏面',(.672,.669,.65),.53,0,[33,29],'近白踏面和浅灰细点立面','V6_Stone',.17,.19),
    'field': ('中庭细粒地坪',(.46,.459,.452),.47,0,[31,33,29],'中灰连续地面，宽泛柔和反光','V61_Atrium_Aggregate',.15,.18),
    'panel': ('白色分缝饰面',(.792,.801,.80),.35,0,[29,30,31,35],'桥侧有细竖向接缝，微反光',None,0,0),
    'plain': ('白色平整饰面',(.787,.793,.79),.41,0,[29,31,33],'白色柱面、楼梯侧墙和侧边',None,0,0),
    'metal': ('银灰栏杆五金',(.59,.605,.62),.28,1,[33,34,35],'高光可见的银色细立柱、扶手和夹具',None,0,0),
    'edge': ('青灰玻璃端面',(.147,.245,.224),.18,0,[29,34,35],'端面略深且偏青',None,0,0),
    'glass': ('通透栏板',(.91,.975,.963),.055,0,[29,34,35],'可透视，斜视反光，端面单独处理',None,0,0)
}


def grain():
    # Periodic noise in UV. Long slow bands and finer, slightly wandering fibres.
    rng = np.random.default_rng(640)
    n = 1024
    y,x = np.mgrid[:n,:n]/n
    def sample(nx,ny,v):
        grid = rng.standard_normal((ny,nx))
        a,b = x*nx,v*ny
        i,j = np.floor(a).astype(int),np.floor(b).astype(int)
        f,g = a-i,b-j
        f,g = f*f*(3-2*f),g*g*(3-2*g)
        def row(j):
            return grid[j%ny,i]*(1-f)+grid[j%ny,(i+1)%nx]*f
        return row(j)*(1-g)+row(j+1)*g
    v = y+.0026*sample(3,8,y)+.0007*sample(9,30,y)
    field = (sample(3,16,v)*.085+sample(12,92,v)*.047+
             sample(31,520,v)*.065+sample(165,790,v)*.04)
    rgba = np.ones((n,n,4),dtype=np.float32)
    rgba[:,:,:3] = np.clip(.5+field,.03,.97)[:,:,None]
    im = bpy.data.images.new('V64_LongGrain',width=n,height=n,alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()


def surface(key):
    label,c,r,metal,refs,note,image,contrast,relief = RECIPES[key]
    m = bpy.data.materials.new('MAT_V64_'+label)
    if m.node_tree is None:
        m.use_nodes = True
    m.diffuse_color = (*c,1)
    m.roughness,m.metallic = r,metal
    m['照片'] = ' '.join('https://s.lingganlb.com/'+SOURCES[i]+'.jpg' for i in refs)
    m['可见特征'] = note
    m['参数说明'] = '色值、粗糙度、纹理尺寸和光学参数按图拟合，非实测。具体材种待核。'
    m['类型'] = key
    m.asset_mark()
    m.asset_data.description = note+'。'+m['参数说明']
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    bs.location = (140,260)
    out.location = (540,260)
    bs.inputs['Base Color'].default_value = (*c,1)
    bs.inputs['Roughness'].default_value = r
    bs.inputs['Metallic'].default_value = metal
    link = nt.links.new
    def node(kind,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n
    def map_range(socket,a,b,l,h,x,y):
        n = node('MapRange',x,y)
        for j,val in enumerate((a,b,l,h),1):
            n.inputs[j].default_value = val
        link(socket,n.inputs[0])
        return n.outputs[0]
    if image or key=='panel':
        uv = node('UVMap',-1290,100)
        uv.uv_map = UV
    if image:
        tex = node('TexImage',-1060,100)
        tex.image = bpy.data.images[image]
        link(uv.outputs[0],tex.inputs[0])
        bw = node('RGBToBW',-735,100)
        link(tex.outputs[0],bw.inputs[0])
        v = bw.outputs[0]
        lo,hi = {'seat':(.22,.78),'fin':(.16,.48),'rail':(.16,.48)}.get(key,(.31,.83))
        fac = map_range(v,lo,hi,1-contrast,1+contrast,-470,410)
        color = node('VectorMath',-195,400)
        color.operation = 'SCALE'
        color.inputs[0].default_value = c
        link(fac,color.inputs['Scale'])
        link(color.outputs[0],bs.inputs['Base Color'])
        link(map_range(v,lo,hi,r+.045,r-.045,-465,75),bs.inputs['Roughness'])
        bump = node('Bump',-190,-135)
        bump.inputs['Strength'].default_value = .35
        bump.inputs['Distance'].default_value = relief*.001
        link(v,bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
        m['纹理密度 px/m'] = int(tex.image.size[0]/PITCH)
    if key=='panel':
        # Vertical joints on fascia only. Keep undersides and existing bridge seams independent.
        sep = node('SeparateXYZ',-1060,140)
        link(uv.outputs[0],sep.inputs[0])
        wave = node('Math',-845,140)
        wave.operation = 'PINGPONG'
        wave.inputs[1].default_value = .6/PITCH
        link(sep.outputs[0],wave.inputs[0])
        fac = map_range(wave.outputs[0],.0006/PITCH,.0026/PITCH,.58,1,-615,160)
        tint = node('VectorMath',-335,230)
        tint.operation = 'SCALE'
        tint.inputs[0].default_value = c
        link(fac,tint.inputs['Scale'])
        link(tint.outputs[0],bs.inputs['Base Color'])
        m['分缝'] = '可见细竖缝。1.2 m 为视觉估值，沿用桥底做法。'
    if key=='glass':
        # Thin clear panes with transparent shadows. Reflectance follows view angle.
        bs.inputs['Transmission Weight'].default_value = 1
        bs.inputs['IOR'].default_value = 1.50
        bs.inputs['Base Color'].default_value = (.965,.993,.991,1)
        trans = node('BsdfTransparent',125,485)
        trans.inputs[0].default_value = (.985,.996,.995,1)
        path = node('LightPath',120,880)
        mix = node('MixShader',530,480)
        out.location = (785,400)
        link(path.outputs['Is Shadow Ray'],mix.inputs[0])
        link(bs.outputs[0],mix.inputs[1])
        link(trans.outputs[0],mix.inputs[2])
        link(mix.outputs[0],out.inputs['Surface'])
    return m


def unwrap(o,kind):
    # Non-unique repeating surface layer. Preserve source UVs, including any artwork.
    mesh = o.data
    layer = mesh.uv_layers.new(name=UV,do_init=False)
    for p in mesh.polygons:
        n = p.normal.normalized()
        u = Vector((-n.y,n.x,0))
        if u.length<.00001:
            u = Vector((1,0,0))
        u.normalize()
        if kind=='seat' and abs(n.z)>.99:
            start = p.index//6*8
            u = (mesh.vertices[start+1].co-mesh.vertices[start].co).normalized()
        v = n.cross(u).normalized()
        if kind=='fin' and abs(n.z)<.1:
            u,v = v,-u
        offset = (p.index//6*.618034)%1 if kind in ('seat','fin') else 0
        for i in p.loop_indices:
            q = mesh.vertices[mesh.loops[i].vertex_index].co
            layer.data[i].uv = (q.dot(u)/PITCH+offset,q.dot(v)/PITCH+offset)
    if kind=='rail':
        # Cylinders are pairs of n-gons followed by n radial quads. Follow the rail axis.
        for cap in mesh.polygons:
            count = len(cap.vertices)
            if count<8 or cap.index+count+1>=len(mesh.polygons):
                continue
            other = mesh.polygons[cap.index+1]
            if len(other.vertices)!=count:
                continue
            axis = (other.center-cap.center).normalized()
            arc = 0.
            for k in range(count):
                p = mesh.polygons[cap.index+2+k]
                assert len(p.vertices)==4
                vs = [mesh.vertices[j].co for j in p.vertices]
                width = (vs[1]-vs[0]).length
                for i,q,t in zip(p.loop_indices,vs,(0,1,1,0)):
                    layer.data[i].uv = ((q-cap.center).dot(axis)/PITCH,(arc+t*width)/PITCH)
                arc += width
    mesh.update()


def finish():
    grain()
    mats = {k:surface(k) for k in RECIPES}
    def assign(o,keys,kind='plain'):
        mesh = o.data
        assert mesh.users==1 and len(mesh.materials)==len(keys),o.name
        for i,k in enumerate(keys):
            if k:
                mesh.materials[i] = mats[k]
        unwrap(o,kind)
        o['V6.4 表面'] = kind
        o['V6.4 依据'] = '各 MAT_V64 材质内列有实景原图和视觉特征，参数为估算。'
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH':
            continue
        label = o.name.split(' | ')[-1]
        if o.name.startswith('GEO-V5 '):
            if '木色竖格栅' in label:
                assign(o,[None]+['fin']*4,'fin')
            elif '大阶梯' in label:
                keys = ['rail' if '木' in m.name else 'metal' if '金属' in m.name else 'plain'
                        for m in o.data.materials]
                assign(o,keys,'rail')
            elif '分格立柱' in label:
                assign(o,['metal'],'metal')
            elif '分片玻璃' in label:
                assign(o,['glass','edge'],'glass')
            elif '白色封边' in label or '箱梁与面层' in label:
                assign(o,['plain']+[None]*(len(o.data.materials)-1),'panel')
                o.data.materials.append(mats['panel'])
                for p in o.data.polygons:
                    if p.material_index==0 and abs(p.normal.z)<.01 and p.area>1.3:
                        p.material_index = len(o.data.materials)-1
            elif '斜脊和横肋' in label or '回廊顶面与采光井下口' in label:
                assign(o,['plain'])
        elif label=='木座面' and o.name.startswith('GEO-V6 1F'):
            # Photo 33 shows a pale strip behind each grey board. Shorten along
            # both sides of each tapered slab, leaving the backing and nosing in place.
            verts = o.data.vertices
            assert len(verts)==320
            for j in range(0,len(verts),4):
                for a,b in ((0,3),(1,2)):
                    verts[j+b].co = verts[j+a].co.lerp(verts[j+b].co,DEPTH)
            o.data.update()
            assign(o,['seat'],'seat')
            o['V6.4 进深'] = '照片 33 可见后部浅色台面。座板覆盖率 60% 为估算。'
        elif o.name.startswith('GEO-V6 1F') and label in ('石材踏面和平台','面层基层'):
            assign(o,['step'],'step')
        elif o.name.startswith('GEO-V6 1F') and label in ('压边','端盖与底座五金'):
            assign(o,['metal'],'metal')
        elif o.name=='GEO-V4 1F | 待核 · 中庭大阶梯':
            assign(o,['step'],'step')
        elif o.name.startswith('GEO-V6.1 1F'):
            if label in ('中庭主铺装','地坪金属嵌条','深色地坪分带','回廊铺装','填缝层'):
                assign(o,['field'],'field')
            elif label in ('方柱涂层','方柱石材护脚','方柱金属收边','柱脚阴缝','矿物涂料墙面',
                           '石材墙裙','墙裙护角','墙裙压顶','门洞上墙','梯侧踢脚','梯侧压边'):
                assign(o,['plain'])
    bpy.context.view_layer.update()


SHOTS = [
    ('Forum',(35.3,25.8,5.78),(43.4,40.4,8.5),19),
    ('Steps',(44.03,22.25,10.97),(41.97,31.44,7.48),20),
    ('Seat',(41.08,26.19,5.73),(43.86,27.79,4.77),30),
    ('Gallery',(43.9,40.98,10.782),(33.51,33.7,9.47),20),
    ('Screen',(33.2,32.74,5.78),(29.44,29.8,5.85),30),
    ('Rail',(41.61,32.65,8.1),(40.39,34.9,7.43),32),
    ('Daylight',(36.20,23.12,5.8),(40.65,35.18,9.3),16),
    ('Skylight',(44.03,22.25,10.91),(41.09,36.44,11.08),13)]


def daylight(s, no_fill):
    # Temporary daylight study. No edits to the source lighting in either saved file.
    for o in s.objects:
        if o.type=='LIGHT' and o.data.type!='SUN':
            o.hide_render = no_fill
    sun = bpy.data.objects['SUN-西南']
    sun.rotation_euler = (TURN@Vector((.073,-.175,1))).to_track_quat('Z','Y').to_euler()
    sun.data.angle = .014
    sun.data.energy = 9
    s.view_settings.exposure = 1.4
    s.cycles.max_bounces = 10
    s.cycles.diffuse_bounces = 7


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_3_2.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    finish()
    print('V6.4',stem,'surfaces',sum('V6.4 表面' in o for o in s.objects))
    cams = {}
    for key,eye,target,lens in SHOTS:
        cam = camera(key,eye,target,lens)
        cam.name = cam.data.name = 'V6.4 | '+key
        cams[key] = cam
    s.name = stem+' V6.4'
    s['版本'] = 'V6.4 | 中庭实景材质样板'
    bpy.data.texts.new('关于模型 | V6.4').write(
        '实景索引为灵感LAB 项目图 29、30、31、33、34、35。原图地址及判断写入 MAT_V64 材质。\n'
        '按照片 33 将灰褐座板与暖木色扶手分离，后部浅色台面露出比例为估算。\n'
        '首层地坪取消视觉分带，侧墙和立柱统一白色。保留旧几何边线及对象名以便回归。\n'
        'V64_Surface 用于平铺，1 UV 单位对应 1.6 米。保留已有 UV。未制作引擎光照图。\n'
        '色值、光学参数、材种和分缝间距无实测。未据此推断教室或其他楼栋的饰面。')
    if stem=='STREAM':
        s.camera = cams['Steps']
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_4/'+stem+'_custom.png'
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_4.blend')),compress=True)
    if stem!='STREAM' or 'saveonly' in sys.argv:
        return
    render_setup(s)
    for o in s.objects:
        if o.type=='LIGHT' and o.data.type!='SUN':
            o.data.energy *= .035
    s.cycles.samples = 7 if DRAFT else 48
    s.render.resolution_percentage = 48 if DRAFT else 100
    for name in [*cams,'Forum_NoFill','Seat_NoFill','Steps_NoFill']:
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cams[name.split('_')[0]]
        portrait = name=='Skylight'
        s.render.resolution_x,s.render.resolution_y = (1350,1600) if portrait else (1600,1000)
        daylight(s,name.endswith('NoFill') or name=='Daylight' or portrait)
        s.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
