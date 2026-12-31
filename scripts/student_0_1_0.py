# Blender 后台，米制。几何计算先用 cm，+X 为人物左侧，面朝 -Y。
import bpy, bmesh, sys, random
from math import *
from mathutils import Vector as V, Matrix, Quaternion
from pathlib import Path
import struct
def source(name='SKM_Manny_Simple'):
    folder = Path('D:/UEProjects/ZhonghuaCampus/Content/Characters/Mannequins/Meshes')
    d = (folder/(name+'.uasset')).read_bytes()
    i = d.index(b'\xff\xff\xff\xff\x05\0\0\0root\0')-12
    n, = struct.unpack_from('<i',d,i)
    i += 4
    rows=[]
    for k in range(n):
        p,size=struct.unpack_from('<ii',d,i+8)
        i+=16
        bone=d[i:i+size-1].decode()
        i+=size
        assert -1<=p<k and size>1
        rows.append((bone,p))
    assert struct.unpack_from('<i',d,i)[0]==n
    i+=4
    return [(b,rows[p][0] if p>=0 else None,struct.unpack_from('<10d',d,i+80*k)) for k,(b,p) in enumerate(rows)]

def skeleton():
    # 本机 UE 5.9 两个原始资产的 FReferenceSkeleton。只读骨名、父索引和参考变换。
    simple=source()
    base={k:(p,t) for k,p,t in source('SK_Mannequin')}
    assert len(simple)==89 and len(base)==161
    frames={}
    for b,p,t in simple:
        x,y,z,w,a,c,d,*s=t
        assert base[b][0]==p and abs(sum(q*q for q in t[:4])-1)<1e-5 and max(abs(v-1) for v in s)<1e-4
        m=Quaternion((w,x,y,z)).to_matrix().to_4x4()
        m.translation=V((a,c,d))
        frames[b]=frames[p]@m if p else m
    S=Matrix.Diagonal((1,-1,1,1))
    result={}
    for b,p,t in simple:
        m=S@frames[b]@S
        children=[frames[k].translation-frames[b].translation for k,q,_ in simple if q==b and 'twist' not in k]
        sign=-1 if (children and children[0].dot(frames[b].col[0].xyz)<0) or (not children and b.endswith('_r')) else 1
        # Blender 沿局部 Y 显示骨长，Manny 长骨沿局部 ±X。
        m=m@Matrix.Rotation(-sign*pi/2,4,'Z')
        result[b]=(p,m,t,sign)
    return result

root=Path(__file__).resolve().parents[1]
out=root/'models/students'
prev=root/'previews/Student_0_1_0'
path=out/'Zhonghua_Autumn_0_1_0.blend'
def build():
    out.mkdir(parents=True,exist_ok=True)
    prev.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.render.engine='CYCLES'
    sc.cycles.samples=12
    sc.view_settings.exposure=-.56
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.world=bpy.data.worlds.new('柔光')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.57,.64,.78,1)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.6
    refs=skeleton()
    J={b:m.translation.copy() for b,(_,m,_,_) in refs.items()}
    def coll(n):
        c=bpy.data.collections.new(n)
        sc.collection.children.link(c)
        return c
    body=coll('01 人物 · 短发男生')
    clothes=coll('02 秋季校服 · 雨花')
    shoes=coll('03 运动鞋')
    rig=coll('04 Manny Simple · 89')
    studio=coll('05 预览摄影棚')
    def note(o,src):
        o['依据']='美食节 rs02 / rs03，发布 2026-10-30，拍摄日未知' if src==clothes else ('UE 5.9 / ZhonghuaCampus / SKM_Manny_Simple' if src==rig else '原创，按 Manny 关节尺度')
        o['可信度']='参考骨骼原值' if src==rig else ('中' if src==clothes else '设计值')
        o['未核实']='胸字、口袋、扣件、面料及尺寸为推定' if src==clothes else ('未导入 UE5' if src==rig else '虚构造型')
    arm=bpy.data.armatures.new('Manny_Simple')
    ar=bpy.data.objects.new('ST_学生_骨架_Manny',arm)
    rig.objects.link(ar)
    note(ar,rig)
    arm.display_type='STICK'
    bpy.context.view_layer.objects.active=ar
    bpy.ops.object.mode_set(mode='EDIT')
    for b,(p,m,t,sign) in refs.items():
        e=arm.edit_bones.new(b)
        if p:e.parent=arm.edit_bones[p]
        mm=m.copy()
        mm.translation*=.01
        e.tail=(0,.05,0)
        e.matrix=mm
        dist=[(J[k]-J[b]).length for k,(q,*_) in refs.items() if q==b and 'twist' not in k]
        e.length=.01*(max(1.2,min(45,dist[0])) if dist and b!='root' else (2 if '0' in b else 5))
        e['UE局部_xyzw_xyz_cm_s']=t
        e['UE轴向']=sign
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.bones:
        if b.name.startswith('ik_') or b.name in ('center_of_mass','interaction'): b.hide=True
    def mat(n,h,r=.62,metal=0,cloth=False):
        m=bpy.data.materials.new('ST_学生_'+n)
        col=tuple(((i/255+.055)/1.055)**2.4 if i>10 else i/3294.6 for i in bytes.fromhex(h))+(1,)
        m.diffuse_color=col
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=col
        bs.inputs['Roughness'].default_value=r
        bs.inputs['Metallic'].default_value=metal
        if cloth:
            bs.inputs['Sheen Weight'].default_value=.12
            ns=m.node_tree.nodes
            noise=ns.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=610
            noise.inputs['Detail'].default_value=2
            bump=ns.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.26
            bump.inputs['Distance'].default_value=.00028
            links=m.node_tree.links
            links.new(ns.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
            links.new(noise.outputs[0],bump.inputs['Height'])
            links.new(bump.outputs[0],bs.inputs['Normal'])
        return m
    red=mat('酒红','9e2042',cloth=True)
    dark=mat('滚边','711634',cloth=True)
    white=mat('象牙白','f4f3ef',cloth=True)
    rib=mat('针织','dfdfdf',cloth=True)
    navy=mat('藏青','233551',cloth=True)
    seam=mat('深蓝线','15223b')
    ink=mat('墨色','241927')
    black=mat('黑发','211c21',.55)
    gloss=mat('发丝','30272b',.56)
    skin=mat('肤色','ecad87',.54)
    blush=mat('耳廓','cb8068')
    lip=mat('唇色','be6559')
    line=mat('口线','6c3633')
    eye=mat('眼白','fff5eb',.61)
    iris=mat('虹膜','583425',.65)
    pupil=mat('瞳孔','180e13',.63)
    glint=mat('高光','ffffff',.13)
    for mt in [pupil,iris,eye,ink,black,gloss]:
        mt.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.18
    nickel=mat('暗银','504b53',.29,.68)
    sole=mat('鞋底','deded6')
    leather=mat('鞋面','f8f6ed',.43)
    suede=mat('麂皮','b7bbc0')
    def clamp(x):return max(0,min(1,x))
    def smooth(x):
        x=clamp(x)
        return x*x*(3-2*x)
    def mix(a,b,t):return a+(b-a)*t
    def grad(v,keys):
        if v<=keys[0][0]:return {keys[0][1]:1}
        for (x,a),(y,b) in zip(keys,keys[1:]):
            if v<=y:
                if a==b:return {a:1}
                t=smooth((v-x)/(y-x))
                return {a:1-t,b:t}
        return {keys[-1][1]:1}
    def trunk(p):
        if p.z<100:
            w=.5*smooth((100-p.z)/10)*(.33+.67*smooth((2-p.y)/10))
            left=smooth(.5+p.x/15)
            spine=smooth((p.z-95)/5)
            return {'pelvis':(1-spine)*(1-w),'spine_01':spine*(1-w),'thigh_l':w*left,'thigh_r':w*(1-left)}
        return grad(p.z,[(95,'pelvis'),(100,'spine_01'),(107,'spine_02'),(114,'spine_03'),(126,'spine_04'),(141,'spine_05'),(150,'spine_05'),(155,'neck_01'),(159,'neck_02'),(164,'head')])
    def mesh(n,vs,fs,ma,w='head',c=None,sub=0,indices=None):
        c=c or body
        m=bpy.data.meshes.new('ME_'+n)
        m.from_pydata([V(v)*.01 for v in vs],[],fs)
        m.update()
        o=bpy.data.objects.new('ST_学生_'+n,m)
        c.objects.link(o)
        note(o,c)
        for a in ma if isinstance(ma,list) else [ma]:m.materials.append(a)
        for f in m.polygons:
            f.use_smooth=True
            if indices:f.material_index=indices[f.index]
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m)
        bm.free()
        if sub:
            mod=o.modifiers.new('细分','SUBSURF')
            mod.levels=mod.render_levels=sub
        if w:
            o.parent=ar
            groups={}
            for i,v in enumerate(vs):
                weights=w(V(v)) if callable(w) else (w[i] if isinstance(w,list) else w)
                if isinstance(weights,str):weights={weights:1}
                for k,t in weights.items():
                    if t<1e-7:continue
                    if k not in groups:groups[k]=o.vertex_groups.new(name=k)
                    groups[k].add([i],t,'REPLACE')
            o.modifiers.new('Manny','ARMATURE').object=ar
        return o
    def rings(n,rows,ma,w='head',c=None,sub=1,idx=None,cap=True,loop=True):
        N=len(rows[0])
        vs=sum(rows,[])
        fs=[];mi=[]
        for j in range(len(rows)-1):
            for k in range(N if loop else N-1):
                a=j*N+k;b=j*N+(k+1)%N
                fs.append((a,b,b+N,a+N))
                mi.append(idx(j,k) if idx else 0)
        if cap:
            fs.extend([tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))])
            mi.extend([0,0])
        return mesh(n,vs,fs,ma,w,c,sub,mi)
    def ang(N):return [2*pi*i/N for i in range(N)]
    def oval(n,loc,rad,ma,w='head',c=None,N=20,rot=None):
        rows=[]
        for j in range(13):
            a=mix(-1.55,1.55,j/12)
            row=[]
            for t in ang(N):
                v=V((rad[0]*sin(t)*cos(a),-rad[1]*cos(t)*cos(a),rad[2]*sin(a)))
                row.append(V(loc)+(rot@v if rot else v))
            rows.append(row)
        return rings(n,rows,ma,w,c,0)
    def cord(n,pts,r,ma,w='head',c=None,sub=1,N=8):
        pts=list(map(V,pts))
        rows=[];u=None
        for j,v in enumerate(pts):
            d=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
            if u is None:u=d.orthogonal().normalized()
            f=d.cross(u).normalized();u=f.cross(d).normalized()
            a=r[j] if isinstance(r,list) else r
            rows.append([v+a*(u*cos(t)+f*sin(t)) for t in ang(N)])
        return rings(n,rows,ma,w,c,sub)
    def loft(n,pars,ma,w,c,N=48,sub=1,idx=None):
        return rings(n,[[V((x+r*sin(t),y-s*cos(t),z)) for t in ang(N)] for z,x,y,r,s in pars],ma,w,c,sub,idx)

    # 上衣，腰、腋下的收褶，弧面贴合的门襟和嵌线口袋。
    pars=[(89.8,-1,20.85,14.25),(90.3,-1,21,14.45),(94,-1,21.1,14.48),(94.4,-1,21.1,14.5),(95,-1,22,15.4),(97,-1,22.25,15.2),(100,-1,21.2,14.2),(103,-1.5,20.6,13.8),(106,-1.8,20.9,14.1),(110,-2,20.4,13.5),(114,-2,20.1,13.4),(121,-1.6,20.2,13.8),(128,-1.1,20.9,14.3),(136,-.7,21.8,14.4),(142,.4,22.6,13.2),(146,1,22.7,12),(149,1,20.1,10.6),(151,1,14.2,8.6),(152,1,9.1,7.2),(152.4,1,6,5.8)]
    def jacket(z,t):
        for a,b in zip(pars,pars[1:]):
            if z<=b[0]:break
        y,r,s=[mix(i,j,clamp((z-a[0])/(b[0]-a[0]))) for i,j in zip(a[1:],b[1:])]
        f=sin(t*9+.04*z)+.55*sin(t*17-.06*z)+.27*cos(t*27+z*.16)
        q=clamp((z-94)/2)*clamp((151-z)/6)
        v=q*(.25+.38*exp(-((z-97)/6)**2))*f*(.5+.5*abs(sin(t)))
        return V(((r+v)*sin(t),y-(s+v)*cos(t),z+q*(.54*sin(3*t+.2*z)+.29*sin(6*t-z*.31))))
    rings('秋装_衣身',[[jacket(z,t) for t in ang(80)] for z,*_ in pars],[white,rib],trunk,clothes,1,lambda j,k:int(j<3))
    for i,z in enumerate([90.4,93.9,94.6]):
        cord('下摆织边'+str(i),[jacket(z,t)+V((sin(t),-cos(t),0))*.12 for t in ang(80)+[2*pi]],.105,rib,trunk,clothes)
    def front(z,x,b=.25):
        t=asin(x/21)
        for _ in range(4):t+=(x-jacket(z,t).x)/21
        return jacket(z,t)+V((0,-b,0))
    zs=[p[0] for p in pars]
    rings('秋装_门襟',[[front(z,x,d) for x,d in [(-1.6,-.4),(-1.6,.42),(-1.45,.48),(1.45,.48),(1.6,.42),(1.6,-.4)]] for z in zs],white,trunk,clothes)
    for s in (-1,1):
        cord('门襟明线'+str(s),[front(z,s*1.35,.47) for z in zs],.052,rib,trunk,clothes)
        pts=[front(99+12*i/12,s*(10.8+5.8*i/12),.25) for i in range(13)]
        cord('口袋嵌线'+str(s),pts,.48,dark,trunk,clothes)
        cord('口袋翻边'+str(s),[p+V((.47*s,-.06,-.13)) for p in pts],.5,white,trunk,clothes)
    for i,z in enumerate([92,100.4,109,117.4,126,134.5,143,149]):
        a=front(z,0,.55)
        oval('暗扣'+str(i),a,(.66,.23,.66),nickel,trunk,clothes)
        oval('扣芯'+str(i),a+V((0,-.15,0)),(.47,.13,.47),ink,trunk,clothes)
    loft('脖颈',[(145,0,1,7,7),(151,0,.7,6,6),(156,0,.1,5.25,5.1),(161,0,-.1,5.3,5.4),(166,0,-.3,6.5,6.4)],skin,trunk,body)
    def collar(z,r,t):return V((r*sin(t),.6-(r-.55)*cos(t),z-3.3*max(0,cos(t))**7))
    cs=[(150.9,9.6),(152,9.2),(152.6,9),(153.15,8.8),(154.1,8.45),(154.65,8.2),(155.45,8),(155.6,7.95),(155.6,7.3),(154,7),(151,7.5)]
    rings('秋装_罗纹领',[[collar(z,r,t) for t in ang(64)] for z,r in cs],[white,red],trunk,clothes,1,lambda j,k:int(j in (2,4)),False)
    # 胸前校名字样转为网格，不引用外置字体。
    font=bpy.data.curves.new('字稿','FONT')
    font.font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf')
    font.body='中华中学'
    font.align_x='CENTER';font.align_y='CENTER'
    font.size=2.05;font.extrude=.074;font.resolution_u=3
    tmp=bpy.data.objects.new('字稿',font)
    clothes.objects.link(tmp)
    bpy.context.view_layer.update()
    textmesh=bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh('秋装_左胸校名',[front(137+v.co.y,10+v.co.x,.21+v.co.z) for v in textmesh.vertices],[tuple(f.vertices) for f in textmesh.polygons],red,trunk,clothes)
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.meshes.remove(textmesh)
    bpy.data.curves.remove(font)
    for ft in list(bpy.data.fonts):
        if 'simkai' in ft.filepath.lower():bpy.data.fonts.remove(ft,do_unlink=True)
    for s,tag in [(1,'_l'),(-1,'_r')]:
        A,B,C=[J[k+tag] for k in ('upperarm','lowerarm','hand')]
        U=(B-A).normalized();F=(C-B).normalized()
        # 由肩到腕，肘部等距插环。沿手臂外侧分配双白带。
        sr=[(-8,1.6),(-6,4.6),(-3,6.85),(0,7.95),(2,8.3),(6,8.5),(10,8.2),(17,7.8),(21,7.3),(23,7.5),(25,7.8),(27,7.2),(29,7.4),(31,7.8),(33,7.1),(36,7.3),(41,6.8),(46,6.15),(49,6.25),(50,6.55),(51.3,6.3),(52,5),(52.4,4.85),(53.3,4.7),(54,4.6),(55,4.43),(55.7,4.35),(56.6,4.24),(56.9,4.19)]
        rows=[];ww=[]
        for d,r in sr:
            h=smooth((d-20)/15)
            cen=(A+U*d if d<28 else B+F*(d-28))
            if 21<d<35:cen=mix(A+U*d,B+F*(d-28),h)
            axis=mix(U,F,h).normalized()
            side=V((s,0,0))
            u=(side-axis*axis.dot(side)).normalized()
            v=axis.cross(u).normalized()
            row=[]
            for t in ang(64):
                f=0 if d>52 else (.18+.21*exp(-((d-28)/8)**2))*(sin(5*t+d*.32)+.46*sin(9*t-d*.31))
                cen2=cen+V((-s*1.05,0,-1.36))*clamp((12-d)/13)
                row.append(cen2+(r+f)*(u*cos(t)+v*sin(t))+axis*(.54*sin(3*t+d*.28) if 5<d<52 else 0))
                ww.append(grad(d,[(-8,'spine_05'),(-3,'clavicle'+tag),(6,'upperarm'+tag),(21,'upperarm'+tag),(35,'lowerarm'+tag),(53,'lowerarm'+tag),(60,'hand'+tag)]))
            rows.append(row)
        def stripe(j,k):
            if sr[j][0]>=52:return int(j in (23,25))
            return int(j>=3 and (1<=k<=2 or 61<=k<=62))
        rings('秋装_双条袖'+tag,rows,[red,white],ww,clothes,1,stripe)
        # 手掌和五指根据参考手骨旋转，保留指间独立权重。
        fingers=['index','middle','ring','pinky']
        K=[J[f+'_01'+tag] for f in fingers]
        mid=sum(K,V())/4
        across=(K[0]-K[-1]).normalized()
        normal=across.cross(mid-C).normalized()
        palm=[]
        for a,w,h in [(-.32,2.7,2.1),(0,3.3,2.4),(.33,4.1,2.6),(.66,4.4,2.35),(.93,4.2,1.9),(1.08,3.65,1.3),(1.16,2.8,.7)]:
            palm.append([mix(C,mid,a)+across*w*sin(t)+normal*h*cos(t) for t in ang(24)])
        rings('手掌'+tag,palm,skin,'hand'+tag)
        for f,r in zip(fingers+['thumb'],[1.04,1.06,.99,.87,1.31]):
            bones=[f+'_0'+str(i)+tag for i in [1,2,3]]
            a,b,d=[J[k] for k in bones]
            e=d+(d-b).normalized()*(2.65 if f=='thumb' else 2.18)
            pts=[mix(a,b,-.3),a,mix(a,b,.27),mix(a,b,.76),b,mix(b,d,.35),d,mix(d,e,.55),mix(d,e,.87),e]
            def wt(p):
                u=[(p-x).length for x in (a,b,d)]
                return grad((p-a).dot((d-a).normalized()),[(-1.25,'hand'+tag),(.95,bones[0]),(min(2.7,(b-a).length-1),bones[0]),((b-a).length+.8,bones[1]),((d-a).length+.55,bones[2])])
            cord('手指_'+f+tag,pts,[v*r for v in (1.12,1.11,1.05,1,.99,.91,.88,.82,.66,.32)],skin,wt,body,1,12)
        # 裤腿随膝部与踝部位置，脚口堆褶。
        hip,knee,ankle=[J[k+tag] for k in ('thigh','calf','foot')]
        def leg(p):
            return grad(p.z,[(5,'foot'+tag),(15,'calf'+tag),(42,'calf'+tag),(58,'thigh'+tag),(75,'thigh'+tag),(92,'pelvis')])
        rows=[]
        for z,r,h in [(8.3,6.5,7.3),(8.7,6.7,7.3),(10,6.8,7.5),(11.2,7.6,8.4),(13,7.8,8),(14,7.15,7.6),(16,7.62,8.32),(18,7.45,8),(21,7.18,7.8),(30,7.5,8.3),(39,7.7,8.25),(44,8,8.35),(46,8.6,9),(48,8.1,8.35),(50,8.25,8.8),(52,8.7,9),(54,8.2,8.6),(57,8.55,9.3),(65,9,10),(75,9.45,10.7),(80,9.9,11.55),(84,9.85,11.4),(89,9.1,10.65),(94,8.65,10.3),(100,8.3,10)]:
            cen=mix(ankle,knee,(z-8)/42) if z<50 else mix(knee,hip,(z-50)/44)
            cen.z=z
            cen.y+=1.35*smooth((z-80)/10)
            cen.x-=s*1.55*smooth((z-80)/10)
            row=[]
            for t in ang(48):
                q=.28*(sin(t*7+z*.068)+.6*cos(t*11-z*.16))+.24*sin(t*4+.4*z)
                v=V(((r+q)*sin(t),-(h+q)*cos(t),.76*sin(2*t+z*.33)+.36*sin(t*4)))
                v.z*=smooth((z-8)/4)
                row.append(cen+v)
            rows.append(row)
        rings('秋装_长裤'+tag,rows,navy,leg,clothes)
        cord('裤侧缝'+tag,[row[12 if s==1 else 36] for row in rows],.11,seam,leg,clothes)
        # 鞋楦局部坐标，前掌朝脚趾方向。
        def shoe(x,y,z):
            return V((ankle.x+s*(x+.115*y),ankle.y-y+.115*x,z))
        def foot(p):return grad(ankle.y-p.y,[(11,'foot'+tag),(18,'ball'+tag)])
        def outsole(t,g,z):
            y=6.4+13.8*copysign(abs(cos(t))**.75,cos(t))
            x=6*copysign(abs(sin(t))**.68,sin(t))*(1+.085*cos(t)-.145*exp(-((y-3)/4)**2))
            return shoe(g*x,y,z+max(0,y-15)**2*.042)
        rings('跑鞋_底'+tag,[[outsole(t,g,z) for t in ang(48)] for z,g in [(0,.9),(0,.99),(.45,1.01),(.75,1.015),(.95,1.01),(2.9,1),(3.25,.97)]],[sole,navy,leather],foot,shoes,1,lambda j,k:1 if j<2 else (0 if j==2 else 2))
        rows=[]
        for z,g,back,frontY in [(2.4,.96,-7,20),(3.3,1,-7,20),(4,.99,-7,19.5),(5.3,.97,-7,18.5),(6.5,.92,-6.7,16.5),(7.3,.9,-6.65,11),(9,.87,-6.4,8.7),(11,.77,-5.5,6),(12,.7,-5,5.5)]:
            rows.append([shoe(5.94*g*copysign(abs(sin(t))**.71,sin(t)),mix(back,frontY,.5+.5*cos(t)),z) for t in ang(48)])
        rings('跑鞋_面'+tag,rows,[leather,suede],foot,shoes,1,lambda j,k:int(j<2 or (j<6 and 19<k<29)))
        for i in range(5):
            y=7.1+i*1.42;z=9.95-i*.56
            cord('鞋带'+str(i)+tag,[shoe(x,y+.15*x,z-.13*x*x) for x in [-3.4,-2,0,2,3.4]],.235,leather,foot,shoes)
        for h in (-1,1):
            cord('鞋面嵌条'+str(h)+tag,[shoe(h*x,y,z) for x,y,z in [(4.3,-4,7),(5.38,1,6),(5.6,5,4.95),(5.8,10,4.5)]],.41,navy,foot,shoes)
    oval('秋装_裤腰',(0,-1.3,92),(17.95,11.5,10.2),navy,'pelvis',clothes,40)

    # 面部截面及局部曲面。鼻梁、眉弓、眼窝和颧骨连续过渡。
    profile=[(157.4,1.1,-8.4,-4.5),(157.8,2.65,-9.45,-2.3),(158.7,4.15,-9.9,1),(160.5,5.98,-10,4.4),(162.6,7.14,-10.5,6.5),(165.4,7.79,-10.74,8),(167,7.96,-10.69,8.45),(169.4,8.1,-10.5,8.8),(172,8.28,-10.62,9),(175,8.02,-10,8.65),(178,7.06,-8.3,7.95),(180,4.6,-5.9,5.6),(181.3,1,-2,2)]
    def shape(z):
        for a,b in zip(profile,profile[1:]):
            if z<=b[0]:break
        return [mix(i,j,clamp((z-a[0])/(b[0]-a[0]))) for i,j in zip(a[1:],b[1:])]
    def sculpt(x,z):
        x=abs(x)
        def g(a,b,u,v):return exp(-((x-a)/u)**2-((z-b)/v)**2)
        return (.71*g(3.4,168.5,2.2,1.43)-.42*g(3.2,170.2,2.8,.76)-.39*g(4.35,166.1,2,1.5)
            -1.02*g(0,167.35,1.02,2.5)-1.34*g(0,165.28,1.17,.98)-.82*g(1.04,165, .6,.49)
            -.44*g(0,162.3,2.8,.96)-.31*g(0,159,2,1)+.19*g(0,160.44,2,.42))
    def face(x,z,b=.0):
        r,f,k=shape(z)
        return V((x,f+(k-f)*.5*(1-max(0,1-(x/r)**2)**.375)+sculpt(x,z)-b,z))
    rows=[]
    for j in range(102):
        z=mix(157.4,181.3,j/101)
        r,f,k=shape(z)
        rows.append([face(r*sin(t),z) if cos(t)>0 else V((r*sin(t),.5*(k+f)-.5*(k-f)*cos(t),z)) for t in ang(152)])
    rings('面部',rows,skin)
    for s in (-1,1):
        tag=str(s)
        oval('耳'+tag,(s*8,-.4,165.86),(1.34,1.45,2.65),skin)
        oval('耳内'+tag,(s*8.42,-1.44,166.1),(.69,.44,1.73),blush)
        cord('耳轮'+tag,[(s*(8.33+.64*cos(t)),-1.73,166+1.54*sin(t)) for t in [-.7,0,.8,1.6,2.4,3.4,4.1]],.19,skin)
        cord('鼻翼'+tag,[face(s*x,z,.055) for x,z in [(.4,164.7),(.65,164.73),(.92,164.79),(1.23,164.74)]],[.018,.087,.079,.015],line)
        def eyep(u,v):
            x=3.38+u*1.77
            z=168.22+.17*u+v
            return face(s*x,z,.17+.43*max(0,1-u*u-(v/1.4)**2))
        us=[-.999+i*1.998/32 for i in range(33)]
        def lid(u,up):return (.755 if up else -.51)*(1-u*u)**.73
        rings('眼白'+tag,[[eyep(u,mix(lid(u,False),lid(u,True),j/10)) for u in us] for j in range(11)],eye,'head',body,1,None,False,False)
        for j,(ma,r) in enumerate([(ink,.675),(iris,.58),(pupil,.41)]):
            rows=[]
            for d in [.01,.48,.95,1]:
                row=[]
                for t in ang(40):
                    u=(r*d*sin(t)-.11)/1.77
                    v=max(lid(u,False)+.018,min(lid(u,True)-.02,.142+r*d*cos(t)))
                    row.append(eyep(u,v)+V((0,-.036*(j+1),0)))
                rows.append(row)
            rings('眼珠'+tag+'_'+str(j),rows,ma,'head',body,1,None,False)
        oval('瞳光'+tag,eyep(-.05-.14*s,.42)+V((0,-.15,0)),(.116,.08,.116),glint)
        for j,(up,offset,ma,rad) in enumerate([(True,0,ink,.138),(False,0,line,.054),(True,.33,blush,.062)]):
            pts=[eyep(u,lid(u,up))+V((0,-.053,offset)) for u in us]
            cord('眼睑'+tag+str(j),pts,[.01+rad*(1-u*u)**.47 for u in us],ma)
        cord('眉'+tag,[face(s*(3.59+2.35*u),170.54+.34*(1-u*u)-.16*u,.1) for u in us],[.024+.225*(1-u*u)**.52*(1-.43*u) for u in us],black)
    def mouth(u):return 162.13+.28*u*u+.043*cos(2*pi*u)
    cord('唇线',[face(2.25*u,mouth(u),.106) for u in us],[.018+.068*(1-u*u) for u in us],line)
    for j in [-1,1]:
        rows=[]
        for v in [0,.15,.53,.86,1]:
            rows.append([face(2.23*u,mouth(u)+j*(.038+v*(1-u*u)*(.37 if j<0 else .22+.1*sin(pi*abs(u)))),.034+.107*(1-v*v)*(1-u*u)) for u in us])
        rings('唇'+str(j),rows,lip,'head',body,1,None,False,False)
    # 分层短发，沿头型布置收尖的弧形发束。
    random.seed(128)
    def hair(t,a,l=0):
        return V(((9.13+l)*sin(a)*sin(t),-.68-(11.48+l-.64*max(0,cos(t)))*sin(a)*cos(t),171.1+(11.25+l)*cos(a)))
    def stop(t):return 1.37+.96*smooth((.82-cos(t))/1.46)-.36*exp(-((abs(sin(t))-1)/.07)**2)
    rows=[[hair(t,mix(.018,stop(t),j/32)) for t in ang(84)] for j in range(33)]
    rows.append([hair(t,stop(t)+.02,-1.2) for t in ang(84)])
    rings('黑发_底',rows,black,'head',body,1,None,False)
    for tier,(num,end,depth) in enumerate([(36,0,.3),(31,-.18,.7),(22,-.53,.93)]):
        for i in range(num):
            t=2*pi*(i+random.uniform(-.28,.28))/num
            a1=stop(t)+end+random.uniform(-.115,.085)
            if cos(t)>.55:a1+=.135
            a0=.1+.21*sin(t)**2 if tier==2 else a1-random.uniform(.61,1.08)
            curl=.33+.22*sin(t*3)+random.uniform(-.15,.17)
            width=random.uniform(.88,1.67)
            rows=[]
            for v in [0,.18,.37,.55,.71,.83,.93,.996]:
                a=mix(a0,a1,v)
                theta=t+curl*(1-v)**1.5
                h=depth+.45*sin(v*pi)-.18*v
                cen=hair(theta,a,h)
                lateral=V((cos(theta),sin(theta),0))
                norm=(hair(theta,a,1)-hair(theta,a)).normalized()
                rows.append([cen+((.023+sin(pi*v)**.68)*width*cos(b))*lateral+(.015+.52*sin(pi*v)**.65)*sin(b)*norm for b in ang(10)])
            rings('发束%d_%02d'%(tier,i),rows,gloss if i%7==0 else black)
    # 摄影棚仅用于预览。参考姿势与展示姿势分离。
    floor=mat('背景','bcc6d2')
    mesh('地面',[(-6000,-6000,-.05),(6000,-6000,-.05),(6000,6000,-.05),(-6000,6000,-.05)],[(0,1,2,3)],floor,None,studio)
    def aim(o,pos,target):
        o.location=pos
        o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
    for i,(pos,energy,size,col) in enumerate([((-2.4,-3.4,3.8),360,3.1,(1,.87,.78)),((3,-1.8,2.2),145,2.7,(.78,.88,1)),((.8,1.7,3.2),370,2,(1,.94,.86))]):
        l=bpy.data.lights.new('柔光'+str(i),'AREA')
        l.energy=energy;l.shape='DISK';l.size=size;l.color=col
        o=bpy.data.objects.new(l.name,l);studio.objects.link(o)
        aim(o,pos,(0,0,1.12))
    cam=bpy.data.cameras.new('展示')
    obj=bpy.data.objects.new('学生_相机',cam);studio.objects.link(obj)
    sc.camera=obj
    camera(sc,'front')
    pose(ar,'stand')
    for o in studio.objects:o.hide_set(True)
    ar.hide_set(False)
    ar.select_set(True)
    bpy.context.view_layer.objects.active=ar
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.region_3d.view_location=(0,0,.935)
                sp.region_3d.view_distance=2.86
                sp.region_3d.view_rotation=V((-.28,1,-.07)).to_track_quat('-Z','Y')
                sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False
                sp.overlay.show_bones=True
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)

def pose(ar,mode):
    for pb in ar.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    if mode=='bind':return
    def swing(b,t,dest):
        pb=ar.pose.bones[b]
        v=ar.pose.bones[t].head-pb.head
        m=pb.matrix.copy()
        p=m.translation.copy()
        m=v.rotation_difference(V(dest)).to_matrix().to_4x4()@m
        m.translation=p
        pb.matrix=m
        bpy.context.view_layer.update()
    for s,tag in [(1,'_l'),(-1,'_r')]:
        test=mode=='test' and s==1
        swing('upperarm'+tag,'lowerarm'+tag,(s*.24,.058,-1))
        swing('lowerarm'+tag,'hand'+tag,(s*.065,-1,.22) if test else (s*.053,-.24,-1))
        swing('hand'+tag,'middle_01'+tag,(s*.055,-1,.12) if test else (-s*.09,-.15,-1))
        if test:
            swing('thigh_l','calf_l',(.08,-.77,-.66))
            swing('calf_l','foot_l',(.04,.56,-.86))

def camera(sc,key):
    cam=sc.camera
    theta,z,h={'front':(.28,.925,2.09),'back':(pi+.34,.925,2.09),'side':(1.57,.925,2.09),'detail':(.19,1.532,.73),'test':(1.13,.925,2.09),'bind':(0,.925,2.09)}[key]
    cam.data.type='ORTHO';cam.data.ortho_scale=h
    cam.location=(4*sin(theta),-4*cos(theta),z+(.16 if key=='detail' else .38))
    cam.rotation_euler=(V((0,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x=960 if key=='detail' else 840
    sc.render.resolution_y=1040 if key=='detail' else 1320

def render(key,size):
    sc=bpy.context.scene
    ar=next(o for o in sc.objects if o.type=='ARMATURE')
    pose(ar,key if key in ('bind','test') else 'stand')
    camera(sc,key)
    sc.render.resolution_percentage=size
    sc.render.filepath=str(prev/(key+'.png'))
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'build' in args:build()
    for key in args:
        if key!='build':render(key,55 if 'build' in args else 100)

