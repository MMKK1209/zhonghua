"""Build the V6.3.2 pair from V6.3.1 and the standalone classroom library."""
from pathlib import Path
import math
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import ROOT, MODELS, world, material, DRAFT
from stream_v6_2 import Kit, sub
from stream_v6_3 import X, Y, FFL
from stream_v6_3_1 import ray

OUT = ROOT/'previews/V6_3_2'
HALL = 'V6.3.2 | 首层中庭'
ROOM = 'V6.3.2 | 二层排座教室'
PRESENT = 'V5 | 中庭相机与展示补光'
PLAN = '二层平面 stream_68.jpg，3-8 至 3-9 轴。校区教室资产 Classroom_Assets.blend'
PHOTO = '灵感LAB 30、31、33，侯博文摄。中庭回廊底可辨认筒灯与条形风口'
REVIEW = '梯下直墙旧洞后方仍有实心梯体，剖透视 stream_41.jpg 无该处详细剖切及净高。保留原状，不作通道。'
ROWS = (41.05, 42.25, 43.45, 44.65)
BANKS = (50.35, 53.55, 56.75)
SOFFIT = 8.790
RUNS = [(19.8, 30.8, 7), (40.72, 39.45, 3), (44.36, 30.8, 7)]
JAMB = X(1049)


def tag(o, source, confidence, unknown):
    o['依据'], o['可信度'], o['未核实'] = source, confidence, unknown


def place(o, x, y, z, angle=0):
    o.location = world(Vector((x, y, z)))
    o.rotation_euler.z = math.radians(angle-15)


def grille():
    k = Kit()
    b = k.box
    b('dark', -.481,.481,-.064,.064,-.004,0)
    for l in (-.5,.481):
        b('white', l,l+.019,-.08,.08,-.014,0)
    for y in (-.08,.064):
        b('white', -.481,.481,y,y+.016,-.014,0)
    for i in range(5):
        y = -.05+i*.024
        b('metal', -.481,.481,y,y+.004,-.012,-.004)
    for x in (-.246,0,.246):
        b('metal', x-.003,x+.003,-.064,.064,-.014,-.012)
    return k


def cabinet():
    # Shallow trim over the finished timber fins. No invented wall recess or services.
    k = Kit()
    b = k.box
    b('dark', -.40,.40,-.022,0,0,1.1)
    for x in (-.40,.355):
        b('white', x,x+.045,-.065,-.022,0,1.1)
    for z in (0,1.055):
        b('white', -.355,.355,-.065,-.022,z,z+.045)
    b('red', -.349,.349,-.057,-.022,.051,1.049)
    for x in (-.336,.276):
        b('red', x,x+.06,-.062,-.057,.061,1.039)
    for z in (.061,.957):
        b('red', -.276,.276,-.062,-.057,z,z+.082)
    b('inset', -.276,.276,-.058,-.057,.143,.957)
    for z in (.185,.877):
        k.rod('metal',(-.35,-.064,z),(-.35,-.064,z+.056),.007)
    k.rod('metal',(.308,-.057,.55),(.308,-.07,.55),.024,24)
    b('dark', .306,.310,-.071,-.07,.538,.562)
    # Fit the clear timber bay between the return and the first step.
    for v in k.verts:
        v.x -= math.copysign(.12,v.x)
        v.z *= .84
    return k


def atrium():
    col = sub(bpy.data.collections['V5 | 1F 中庭实景细化'], HALL)
    mats = {k:bpy.data.materials[n] for k,n in [
        ('white','V6.3.1 | 白色喷涂铝'), ('metal','V6.2 | 深灰铝型材'), ('dark','V6.2 | 密封条')]}
    for key, label, color in [('red','箱门烤漆',(.42,.025,.018)), ('inset','暗红内板',(.27,.016,.011))]:
        m = material(label,color,.36,.22)
        m.name = 'V6.3.2 | '+label
        mats[key] = m
    prototype = bpy.data.objects['GEO-V6.3.1 顶部 | 筒灯 00']
    vent = grille().make(col,'风口',mats,bevel=.0007)
    vent.data.name = 'SM_V632_条形风口'
    for kind, proto, offset in [('筒灯',prototype,0),('条形风口',vent,.5)]:
        i = 0
        for y,x0,count in RUNS:
            for j in range(count-int(offset>0)):
                x = x0+2.7*(j+offset)
                h = ray((x,y,SOFFIT-.2),(0,0,1),.21)
                assert h and '2F | 主楼板' in h[0] and abs(h[1].z-SOFFIT)<.0001, (x,y,h)
                o = proto if not i and proto == vent else proto.copy()
                if o != proto:
                    col.objects.link(o)
                i += 1
                o.name = f'SM_V632_首层{kind}_{i:02}'
                place(o,x,y,SOFFIT)
                tag(o,PHOTO,'形式可见，沿板底布置为推定','位置、尺寸、间距与设备型号')
    box = cabinet().make(col,'梯侧箱体',mats,bevel=.001)
    box.data.name = box.name = 'SM_V632_梯侧白框红芯箱体'
    place(box,X(1043)-.202,24.59,4.34,-90)
    tag(box,'灵感LAB 29、31，首层木格栅下部可见白框红芯箱体','外观占位，具体位置推定',
        '可能为消防箱，类型、安装方式与尺寸均待核。仅作外观。')
    bpy.data.objects['GEO-V4 1F | 东侧及东内区隔墙']['V6.3.2 复核'] = REVIEW


def lining():
    # Stretch the existing three outer finish solids to the next rough opening.
    o = bpy.data.objects['GEO-V6.3 北廊 | 展示橱窗与墙脚']
    h = ray((49,Y(565),10),(-1,0,0),.8)
    assert h and abs(h[1].x-JAMB)<.0001
    moved = 0
    for v in o.data.vertices:
        if abs(v.co.x-X(1043))<.0001 and Y(565)-.118<v.co.y<Y(565)-.094:
            v.co.x = JAMB
            moved += 1
    assert moved == 12, moved
    o.data.update()
    o['V6.3.2'] = 'D22 东侧正面涂层、踢脚及金属收边连续延伸至下一洞口。'


def clear_study():
    old = bpy.data.collections['V6.3 | 六组桌椅']
    assert len(old.objects)==48
    for o in list(old.objects)+[bpy.data.objects['GEO-V6.3 波形 字面']]:
        bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(old)
    o = bpy.data.objects['GEO-V6.3 教学墙 | 三联板与讲台、窗下柜']
    # Retain complete islands of the oak wall and sill cabinet, including their UVs.
    bm = bmesh.new()
    bm.from_mesh(o.data)
    pending = set(bm.verts)
    discard = []
    while pending:
        stack = [pending.pop()]
        island = []
        while stack:
            v = stack.pop()
            island.append(v)
            for e in v.link_edges:
                nxt = e.other_vert(v)
                if nxt in pending:
                    pending.remove(nxt)
                    stack.append(nxt)
        if min(v.co.y for v in island)<58.5 and min(v.co.x for v in island)<X(1043)-.1441:
            discard.extend(island)
    bmesh.ops.delete(bm,geom=discard,context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.name = o.data.name = 'GEO-V6.3.2 教学墙 | 木饰面与窗下柜'
    tag(o, '沿用 V6.3 北窗与东墙做法','推定','饰面、储物柜及窗台做法')


def classroom():
    clear_study()
    col = sub(bpy.data.collections['V5 | 2F 中庭实景细化'], ROOM)
    seats = sub(col,'V6.3.2 | 48 席课桌椅')
    names = ['多媒体讲台 | LOD0','组合白板 | LOD0']
    with bpy.data.libraries.load(str(MODELS/'Classroom_Assets.blend'),link=False) as (src,dst):
        dst.collections = names[:]
        dst.objects = ['SM_中华中学课桌_LOD1','SM_中华中学课椅_LOD1']
    for group,x,z in zip(dst.collections,(46.54,X(1043)-.144),(FFL,FFL+1)):
        col.children.link(group)
        group.hide_render = group.hide_viewport = False
        for o in group.objects:
            if not o.parent:
                place(o,x,53.55,z,-90)
            o['布置依据'] = PLAN
            o['可信度'] = o.get('可信度','')+' 教学方向按图，设备沿用校区样式。'
            o['未核实'] = o.get('未核实','')+' 安装高度与具体房间用途待核。'
    for proto,kind,dx in zip(dst.objects,('课桌','课椅'),(0,-.45)):
        if proto.asset_data:
            proto.asset_clear()
        for i,(x,y) in enumerate((x,y0+d*.61) for x in ROWS for y0 in BANKS for d in (-1.5,-.5,.5,1.5)):
            o = proto if i==0 else proto.copy()
            seats.objects.link(o)
            o.name = f'SM_V632_{kind}_{i+1:02}'
            place(o,x+dx,y,FFL,-90)
            tag(o,PLAN,'平面可辨 4 排 × 3 组 × 4 席。按图分组，采用校区单桌椅','现状用途与排距、桌椅尺寸')
    bpy.context.view_layer.update()


def camera(label,eye,target,lens):
    o = bpy.data.objects.new('V6.3.2 | '+label,bpy.data.cameras.new('V632_'+label))
    bpy.data.collections[PRESENT].objects.link(o)
    o.location = world(Vector(eye))
    o.rotation_euler = (world(Vector(target))-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.lens, o.data.clip_start = lens,.025
    return o


def cameras():
    return {label:camera(label,eye,target,lens) for label,eye,target,lens in [
        ('Atrium',(35.3,25.8,5.78),(43.4,40.4,8.5),19),
        ('Soffit',(35.2,25.1,5.78),(40.3,20.1,8.42),21),
        ('Cabinet',(45.94,23.91,5.48),(48.02,24.69,4.92),29),
        ('D22',(45.8,45.0,10.78),(47.67,48.13,10.53),23),
        ('Classroom',(39.54,49.31,10.8),(45.62,53.92,10.41),18),
        ('Teaching',(42.15,54.94,10.78),(47.66,53.42,10.56),23),
        ('Console',(47.58,54.04,10.76),(46.55,53.51,10.04),24)]}


def render_setup(s):
    if 'gpu' in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
        if any(d.use for d in prefs.devices):
            s.cycles.device = 'GPU'
            s.cycles.denoiser = 'OPTIX'
    s.render.use_persistent_data = True
    s.cycles.use_denoising = True


def build(stem):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_3_1.blend')),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    s.frame_set(1)
    atrium()
    lining()
    classroom()
    cams = cameras()
    s.name = stem+' V6.3.2'
    s['版本'] = 'V6.3.2 | 首层中庭与二层排座教室'
    bpy.data.texts.new('关于模型 | V6.3.2').write(
        PHOTO+'。尺寸和位置推定。梯侧白框红芯箱体为外观占位。\n'+REVIEW+'\n'+PLAN+
        '。图上可见四排，每排三组四席。具体用途未核实。保留木饰面和北窗柜。\n'
        '讲台与组合白板为 LOD0。沿局部 X 移动横移书写板，0 至 -2.13 米。桌椅共用 LOD1。\n'
        '门控第 1 帧关闭，46 帧全开。检查相机 '+', '.join(cams))
    if stem=='STREAM':
        s.camera = cams['Classroom']
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.camera = s.camera
    s.render.filepath = '//../../previews/V6_3_2/'+stem+'_custom.png'
    if not DRAFT:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(stem+'_V6_3_2.blend')),compress=True)
    if stem!='STREAM' or 'saveonly' in sys.argv:
        return
    render_setup(s)
    s.cycles.samples = 5 if DRAFT else 32
    s.render.resolution_percentage = 45 if DRAFT else 100
    for name,cam in cams.items():
        if 'only' in sys.argv and name not in sys.argv:
            continue
        s.camera = cam
        s.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    if not DRAFT:
        build('Zhonghua_Yuhua')
    build('STREAM')
