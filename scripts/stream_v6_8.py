"""V6.8: replace the old shallow visual proxy without changing either V6.7 source."""
from pathlib import Path
import sys
from math import cos, sin, tau, pi
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import material, MODELS, ROOT
from stream_v6_2 import Kit, sub
from stream_v6_4 import unwrap, UV, render_setup

OUT = ROOT/'previews'/'V6_8'
STEMS = ('STREAM','Zhonghua_Yuhua')
GROUP = 'V6.8 | 通用室内消火栓箱'
BODY = 'SM_V68_消火栓箱体'
DOOR = 'SM_V68_消火栓箱门'
NOTE = '室内消火栓箱通用外观示意。沿用原白框红芯箱体位置与正面轮廓，箱深、内部器具、标识与开向为创作推定。'
HINGE = Vector((-.256,-.209,0))
FINISH = {
    'red': ('消防红烤漆',(.61,.016,.012),.30,.10),
    'ivory': ('瓷白粉末涂层',(.79,.805,.80),.38,0),
    'dark': ('石墨橡胶',(.017,.021,.026),.59,0),
    'brass': ('阀体黄铜',(.60,.30,.075),.32,1),
    'hose': ('米白织物水带',(.73,.67,.51),.83,0),
    'ink': ('白色丝印',(.95,.95,.93),.46,0),
}


def palette():
    mats = {}
    for key,(label,col,r,metal) in FINISH.items():
        m = material(label,col,r,metal)
        m.name = 'MAT_V68_'+label
        m.roughness, m.metallic = r,metal
        m['依据'] = NOTE
        mats[key] = m
    for key,suffix in [('steel','银灰栏杆五金'),('glass','通透栏板')]:
        mats[key] = next(m for m in bpy.data.materials if m.name.startswith('MAT_V64_') and suffix in m.name)
    return mats


def cabinet(col):
    mats = palette()
    def part(k,name,parent=None):
        o = k.make(col,name,mats,parent,bevel=.0014)
        o.name = o.data.name = name
        return o

    k = Kit()
    k.box('ivory',-.28,.28,-.008,0,0,.924)
    for x in (-.28,.26):
        k.box('ivory',x,x+.02,-.185,-.008,0,.924)
    for z in (0,.904):
        k.box('ivory',-.26,.26,-.185,-.008,z,z+.02)
    for z in (.132,.792):
        k.rod('steel',(-.256,-.209,z-.036),(-.256,-.209,z+.036),.006)
        k.box('steel',-.271,-.257,-.209,-.185,z-.026,z+.026)
    body = part(k,BODY)
    body['开度'] = 0.
    body.id_properties_ui('开度').update(min=0.,max=1.,description='箱门外开 0–90°')

    k = Kit()
    for x in (-.254,.211):
        k.box('red',x,x+.043,-.209,-.187,.024,.900)
    for a,b in [(.024,.090),(.770,.900)]:
        k.box('red',-.211,.211,-.209,-.187,a,b)
    for x in (-.211,.204):
        k.box('dark',x,x+.007,-.204,-.191,.090,.770)
    for z in (.090,.763):
        k.box('dark',-.204,.204,-.204,-.191,z,z+.007)
    k.box('glass',-.204,.204,-.201,-.197,.097,.763)
    for z in (.414,.536):
        k.rod('steel',(.232,-.209,z),(.232,-.237,z),.007)
    k.rod('steel',(.232,-.237,.407),(.232,-.237,.543),.008)
    k.rod('steel',(.232,-.209,.356),(.232,-.213,.356),.013,32)
    k.box('dark',.231,.233,-.214,-.213,.350,.362)
    door = part(k,DOOR,body)
    door.data.transform(Matrix.Translation(-HINGE))
    door.location = HINGE
    d = door.driver_add('rotation_euler',2).driver
    var = d.variables.new()
    var.name,var.type = 'a','SINGLE_PROP'
    var.targets[0].id,var.targets[0].data_path = body,'["开度"]'
    d.expression = '-pi/2*min(1,max(0,a))'

    # Convert lettering to editable outlines so the saved files need no installed font.
    font = bpy.data.fonts.load('C:/Windows/Fonts/msyhbd.ttc')
    for line,width,z in [('消  火  栓',.29,.850),('F I R E   H Y D R A N T',.245,.792)]:
        curve = bpy.data.curves.new(line,'FONT')
        curve.font,curve.body,curve.align_x,curve.align_y = font,line,'CENTER','CENTER'
        curve.extrude = .002
        ob = bpy.data.objects.new(line,curve)
        col.objects.link(ob)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        scale = width/ob.dimensions.x
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.curves.remove(curve)
        mesh.transform(Matrix.Rotation(pi/2,4,'X') @ Matrix.Scale(scale,4))
        mesh.materials.append(mats['ink'])
        label = bpy.data.objects.new('SM_V68_丝印_'+line,mesh)
        col.objects.link(label)
        label.parent,label.location = door,Vector((0,-.210,z))-HINGE
    bpy.data.fonts.remove(font)

    # Rolled textile with concentric windings and contrasting edge stripes.
    def ring(name,x,y,z,r,dr,half_depth,key):
        verts,faces = [],[]
        for i in range(64):
            a = tau*i/64
            for j in range(8):
                t = tau*j/8
                radius = r+dr*cos(t)
                verts.append((x+radius*cos(a),y-half_depth*sin(t),z+radius*sin(a)))
                idx = lambda u,v: (u%64)*8+v%8
                faces.append((idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(mats[key])
        for p in mesh.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new('SM_V68_'+name,mesh)
        col.objects.link(o)
        o.parent = body

    x,z = -.028,.547
    k = Kit()
    k.rod('dark',(x,-.009,z),(x,-.15,z),.035,32)
    k.rod('steel',(x,-.15,z),(x,-.158,z),.028,32)
    k.rod('brass',(x,-.158,z),(x,-.165,z),.011,6)
    for i in range(10):
        ring('水带卷_%02d'%i,x,-.094,z,.044+i*.014,.007,.046,'hose')
    for r in (.070,.171):
        ring('水带色边',x,-.14,z,r,.003,.002,'red')
    k.box('steel',-.17,.12,-.149,-.018,.356,.368)
    # Brass coupling, red cast valve and hand wheel
    k.rod('red',(-.111,-.089,.02),(-.111,-.089,.21),.043,32)
    for h in (.042,.168,.205):
        k.rod('brass',(-.111,-.089,h),(-.111,-.089,h+.015),.051,12)
    k.rod('red',(-.111,-.089,.174),(.012,-.089,.174),.034,32)
    for a,b,r,key in [(.012,.032,.042,'brass'),(.032,.084,.036,'steel'),(.084,.098,.043,'steel'),(.098,.100,.031,'dark')]:
        k.rod(key,(a,-.089,.174),(b,-.089,.174),r,24)
    k.rod('brass',(-.111,-.089,.220),(-.111,-.089,.304),.012)
    for i in range(5):
        a = tau*i/5
        k.rod('red',(-.111,-.089,.294),(-.111+.069*cos(a),-.089+.069*sin(a),.294),.005)
    k.rod('steel',(-.111,-.089,.302),(-.111,-.089,.311),.012,6)
    part(k,'SM_V68_阀体与托架',body)
    bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=10,major_radius=.069,minor_radius=.008)
    wheel = bpy.context.object
    for c in list(wheel.users_collection):
        c.objects.unlink(wheel)
    col.objects.link(wheel)
    wheel.name = wheel.data.name = 'SM_V68_手轮'
    wheel.parent,wheel.location = body,(-.111,-.089,.294)
    wheel.data.materials.append(mats['red'])
    k = Kit()
    for a,b,r,key in [(.069,.105,.041,'steel'),(.105,.162,.032,'steel'),(.162,.287,.027,'dark'),
                      (.287,.315,.027,'steel'),(.315,.363,.021,'steel'),(.363,.392,.016,'brass')]:
        k.rod(key,(.202,-.104,a),(.202,-.104,b),r,32)
    for i in range(7):
        a = .168+i*.017
        k.rod('dark',(.202,-.104,a),(.202,-.104,a+.007),.030,24)
    for h in (.129,.298):
        k.box('red',.178,.226,-.082,-.008,h,h+.014)
    part(k,'SM_V68_水枪',body)
    for o in col.objects:
        o['依据'],o['未核实'] = NOTE,'通用模型，非现场设备记录。'
        unwrap(o,'plain')
        o.data.uv_layers.active = o.data.uv_layers[UV]
    return body


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_7.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    old = bpy.data.objects['SM_V632_梯侧白框红芯箱体']
    anchor = old.matrix_world.copy()
    col = sub(old.users_collection[0],GROUP)
    bpy.data.objects.remove(old,do_unlink=True)
    root = cabinet(col)
    root.matrix_world = anchor
    s.name = stem+' V6.8'
    s['版本'] = 'V6.8 | 构件库更新与通用室内消火栓箱'
    bpy.data.texts.new('关于模型 | V6.8').write(NOTE+'\n选择 '+BODY+'，调节自定义属性「开度」。')
    s.render.filepath = '//../../previews/V6_8/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_8.blend')),compress=True)


if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    for stem in STEMS:
        build(stem)
