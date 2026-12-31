# 从 0.1.0 增量建模，外部几何仅采用 MakeHuman/MPFB 的 CC0 数据。
from pathlib import Path
import gzip, zipfile, re, math, sys, random
import numpy as np
def parse(data):
    vs=[];uv=[];fs=[];gs={};g=''
    for l in data.decode('utf8').splitlines():
        if l.startswith('v '):vs.append([float(i) for i in l.split()[1:4]])
        if l.startswith('vt '):uv.append([float(i) for i in l.split()[1:3]])
        if l.startswith('g '):g=l.split()[1]
        if l.startswith('f '):
            ids=[v.split('/') for v in l.split()[1:]]
            geo=[int(v[0])-1 for v in ids]
            gs.setdefault(g,set()).update(geo)
            fs.append((geo,[int(v[1])-1 for v in ids],g))
    return np.array(vs),np.array(uv),fs,gs
def person(M):
    prefix='mpfb2-master/src/mpfb/data/'
    v,uv,f,g=parse(M.read(prefix+'3dobjs/base.obj'))
    for age,frac in [('young',.63),('child',.37)]:
        for fn,fac in [('asian-male-'+age,1),('universal-male-'+age+'-averagemuscle-averageweight',.83),('universal-male-'+age+'-averagemuscle-minweight',.17)]:
            rows=gzip.decompress(M.read(prefix+'targets/macrodetails/'+fn+'.target.gz')).decode().splitlines()
            for l in rows:
                if l and l[0].isdigit():
                    j,x,y,z=l.split()
                    v[int(j)]+=np.array([x,y,z],float)*frac*fac
    shape={'mouth/mouth-angles-up':.36,'mouth/mouth-scale-vert-decr':.15,'nose/nose-scale-depth-incr':.12,'nose/nose-scale-horiz-decr':.19}
    for a in 'lr':
        for prop,fac in [('height2-incr',.27),('height1-incr',.16),('height3-incr',.15),('scale-incr',.11),('eyefold-up',.13)]:shape['eyes/'+a+'-eye-'+prop]=fac
    for name,fac in shape.items():
        for l in gzip.decompress(M.read(prefix+'targets/'+name+'.target.gz')).decode().splitlines():
            if l and l[0].isdigit():
                i,x,y,z=l.split()
                v[int(i)]+=np.array([x,y,z],float)*fac
    return v,uv,[i for i in f if i[2]=='body'],{k:v[list(a)].mean(axis=0) for k,a in g.items() if k.startswith('joint')},g

import bpy, json
from mathutils import Vector as V, Matrix
from math import sin, cos, pi, exp
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import student_0_1_0 as old
assets=root.parent/'references/学生'
prev=root/'previews/Student_0_2_0'
path=root/'models/students/Zhonghua_Autumn_0_2_0.blend'
def fit(S,k,v):
    name=k+'/'+k.split('/')[-1]
    data=S.read(name+'.mhclo').decode()
    pos,uv,f,_=parse(S.read(name+'.obj'))
    scales=np.ones(3)
    for a,i,j,d in re.findall(r'^([xyz])_scale (\d+) (\d+) ([.\d]+)',data,re.M):
        n='xyz'.index(a)
        scales[n]=abs(v[int(i),n]-v[int(j),n])/float(d)
    rows=[l.split() for l in data.split('verts 0')[1].strip().splitlines() if l.strip() and l.strip()[0].isdigit()][:len(pos)]
    assert len(rows)==len(pos)
    for i,r in enumerate(rows):
        if len(r)==1:pos[i]=v[int(r[0])]
        else:pos[i]=np.array(r[3:6],float)@v[np.array(r[:3],int)]+np.array(r[6:9],float)*scales
    return pos,uv,f
def tex(S,name,file,col,rough,alpha=False,gain=None,skin=False):
    m=bpy.data.materials.new('ST_写实_'+name)
    m.diffuse_color=(*col,1)
    m.use_nodes=True
    nodes=m.node_tree.nodes;link=m.node_tree.links.new
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Specular IOR Level'].default_value=.26
    im=nodes.new('ShaderNodeTexImage')
    fn=assets/Path(file).name
    fn.write_bytes(S.read(file))
    im.image=bpy.data.images.load(str(fn))
    im.image.pack()
    im.location=(-680,360)
    color=im.outputs[0]
    if gain:
        mix=nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        mix.inputs[2].default_value=(*gain,1)
        link(color,mix.inputs[1])
        color=mix.outputs[0]
        mix.location=(-340,340)
    link(color,bs.inputs['Base Color'])
    if alpha or name=='眼球':link(im.outputs['Alpha'],bs.inputs['Alpha'])
    if skin:
        bs.inputs['Subsurface Weight'].default_value=.14
        bs.inputs['Subsurface Scale'].default_value=.0028
        bs.inputs['Subsurface Radius'].default_value=(1,.44,.23)
        noise=nodes.new('ShaderNodeTexNoise')
        noise.location=(-685,-200)
        noise.inputs['Scale'].default_value=1500
        noise.inputs['Detail'].default_value=3.5
        link(nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs[0])
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-290,-100)
        bump.inputs['Strength'].default_value=.19
        bump.inputs['Distance'].default_value=.000095
        link(noise.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
    return m
def build():
    prev.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(old.path))
    sc=bpy.context.scene
    ar=next(o for o in sc.objects if o.type=='ARMATURE')
    c=next(k for k in bpy.data.collections if k.name.startswith('01 '))
    for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
    old.pose(ar,'bind')
    J={b.name:np.array(b.head_local)*100 for b in ar.data.bones}
    M=zipfile.ZipFile(assets/'mpfb2.zip')
    S=zipfile.ZipFile(assets/'system.zip')
    assert M.comment==b'33c2ef9af463d4e3c245026dfb5e27902584102c'
    v,uv,f,j,g=person(M)
    def geom(name,xyz,uv,faces,mat,weight,sub=1):
        idx=sorted({i for a,b,k in faces for i in a})
        remap={i:k for k,i in enumerate(idx)}
        me=bpy.data.meshes.new('ME_'+name)
        me.from_pydata((xyz[idx]/100).tolist(),[],[tuple(remap[i] for i in a) for a,b,k in faces])
        me.update()
        u=me.uv_layers.new(name='UVMap')
        u.data.foreach_set('uv',np.array([uv[i] for _,b,_ in faces for i in b],np.float32).ravel())
        me.materials.append(mat)
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
        o=bpy.data.objects.new('ST_学生_'+name,me);c.objects.link(o)
        o['依据']='MakeHuman System + MPFB 33c2ef9，CC0；Manny Simple 参考姿势'
        o['可信度']='原创角色'
        o['未核实']='身材与五官按虚构人物设计；未在 UE 中验证'
        o.parent=ar
        groups={}
        for k,i in enumerate(idx):
            for b,w in weight(i).items():
                if w<1e-7:continue
                if b not in groups:groups[b]=o.vertex_groups.new(name=b)
                groups[b].add([k],float(w),'REPLACE')
        if sub:
            m=o.modifiers.new('细分','SUBSURF')
            m.levels=1;m.render_levels=sub
        o.modifiers.new('Manny','ARMATURE').object=ar
        return o
    skin=tex(S,'皮肤','skins/young_asian_male/young_lightskinned_male_diffuse3.png',(.7,.39,.26),.51,gain=(1,.95,.88),skin=True)
    def cranial(p):
        x,y,z=p.T
        # 校准耳根、颈围和发顶；领口以下收进夹克。
        low=np.clip((4.89-y)/.51,0,1)
        xx=x*11.03*(1-.20*low)
        yy=(.31-z)*10.8*(1-.28*low)-low*1.2
        zz=(y-j['joint-l-eye'][1])*10.76+169.14
        r=np.sqrt(xx*xx+yy*yy)
        cap=np.maximum(0,r-(5.72+.15*np.maximum(0,zz-153)))*np.clip((158-zz)/3,0,1)
        return np.stack((xx*(1-cap/(r+.001)),yy*(1-cap/(r+.001)),zz),axis=1)
    face=cranial(v)
    def neck(i):
        z=face[i,2]
        a=np.clip((z-153)/5,0,1);b=np.clip((z-158)/4,0,1)
        if v[i,2]>.84:return {'head':1}
        return {'head':b,'neck_02':a-b,'neck_01':1-a}
    geom('头颈',face,uv,[t for t in f if min(v[t[0],1])>4.04 and max(abs(v[t[0],0]))<1.24],skin,neck,2)
    for k,n,file,sub,alpha,gain in [
      ('eyes/high-poly','眼球','eyes/materials/brown_eye.png',1,True,(.74,.79,.79)),
      ('eyebrows/eyebrow012','眉毛','eyebrows/eyebrow012/eyebrow012.png',1,True,(.32,.27,.25)),
      ('eyelashes/eyelashes01','睫毛','eyelashes/eyelashes01/eyelashes01.png',1,True,(.15,.13,.11)),
      ('hair/short02','黑色短发','hair/short02/short02_diffuse.png',1,True,(.097,.095,.104))]:
        a,u,t=fit(S,k,v)
        ma=tex(S,n,file,(.022,.015,.013) if n!='眼球' else (.48,.36,.23),.65 if n!='眼球' else .205,alpha,gain)
        p=cranial(a)
        if n=='黑色短发':
            side=np.clip((abs(p[:,0])-4)/5,0,1)
            p[:,0]*=1-.117*side
            p[:,2]-=np.clip((-p[:,1]-6)/4,0,1)*(.72+.24*np.sin(.7*p[:,0]))
            p[:,1]+=.66*np.clip((-p[:,1]-7)/3,0,1)
        if n=='眼球':
            bs=ma.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Coat Weight'].default_value=.19
            bs.inputs['Coat Roughness'].default_value=.095
        geom(n,p,u,t,ma,lambda i:{'head':1},sub)
        if n=='黑色短发':groom(c,ar,p,t)
    hands(M,v,uv,f,j,J,geom,skin)
    tailor(sc)
    old.pose(ar,'stand')
    sc.cycles.transparent_max_bounces=24
    sc.cycles.samples=16
    sc.view_settings.exposure=-.67
    for o in sc.objects:
        if o.type=='LIGHT':
            if o.location.x<0:o.data.energy=430;o.data.size=1.85
            elif o.location.y<0:o.data.energy=59
    # 小面积补光在角膜上形成反光。
    l=bpy.data.lights.new('眼神光','AREA');l.size=.078;l.energy=2.9
    o=bpy.data.objects.new('眼神光',l)
    next(k for k in bpy.data.collections if k.name.startswith('05 ')).objects.link(o)
    o.location=(-.4,-1.28,1.97)
    o.rotation_euler=(V((0,-.12,1.685))-o.location).to_track_quat('-Z','Y').to_euler()
    o.hide_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.shading.type='MATERIAL'
                sp.shading.color_type='TEXTURE'
                sp.shading.show_object_outline=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)

def hands(M,v,uv,f,j,J,geom,skin):
    weights=json.loads(M.read('mpfb2-master/src/mpfb/data/rigs/standard/weights.default.json'))['weights']
    for side in 'lr':
        tag='_'+side
        def src(k):
            x,y,z=j['joint-'+side+'-'+k]
            return np.array([x,-z,y])*10
        wrist=src('hand')
        a=J['hand'+tag]
        # 先拟合掌平面，再以每节指骨的旋转和关节点重定手型。
        keys=['thumb','index','middle','ring','pinky']
        sp=np.array([src(f'finger-{h}-1')-wrist for h in range(2,6)])
        tp=np.array([J[k+'_01'+tag]-a for k in keys[1:]])
        P,_,Q=np.linalg.svd(tp.T@sp)
        rot=P@np.diag([1,1,np.linalg.det(P@Q)])@Q
        scale=np.linalg.norm(tp)/np.linalg.norm(sp)
        base=v[:,[0,2,1]]*[10,-10,10]
        palm=(base-wrist)@rot.T*scale+a
        # 只截取袖口内部至指尖。
        axis=wrist-src('elbow')
        along=(base-wrist)@(axis/np.linalg.norm(axis))
        mask=(along>-4.8)&(np.linalg.norm(base-wrist,axis=1)<25)
        faces=[t for t in f if mask[t[0]].all()]
        disp=np.zeros_like(palm)
        groups={}
        for h,key in enumerate(keys,1):
            for l in range(1,4):
                name=key+'_0'+str(l)+tag
                start=J[name]
                end=J[key+'_0'+str(l+1)+tag] if l<3 else start+(start-J[key+'_02'+tag])*.86
                u=src(f'finger-{h}-{l}');w=src(f'finger-{h}-{l+1}')
                vec=rot@(w-u)
                R=np.array(V(vec).rotation_difference(V(end-start)).to_matrix())@rot
                factor=np.linalg.norm(end-start)/np.linalg.norm(vec)
                for i,t in weights[f'finger{h}-{l}.'+side.upper()]:
                    if not mask[i]:continue
                    d=base[i]-u
                    alongfinger=(w-u)*np.dot(d,w-u)/np.dot(w-u,w-u)
                    q=start+R@(alongfinger*factor+(d-alongfinger)*scale)
                    disp[i]+=(q-palm[i])*t
                    groups.setdefault(i,{})[name]=t
        def wt(i):
            row=groups.get(i,{}).copy()
            row['hand'+tag]=max(0,1-sum(row.values()))
            row=dict(sorted(row.items(),key=lambda p:-p[1])[:4])
            return {k:w/sum(row.values()) for k,w in row.items()}
        geom('手掌'+tag,palm+disp,uv,faces,skin,wt,2)

def tailor(sc):
    # 以参考姿势在未变形网格上加入拉力褶和压缩褶，靠近装饰时平滑收束。
    ar=next(o for o in sc.objects if o.type=='ARMATURE')
    def ease(x):
        x=max(0,min(x,1))
        return x*x*(3-2*x)
    def fold(x,w):
        a=x/w
        return exp(-a*a)-.54*exp(-((a-1.42)/1.13)**2)
    for o in list(sc.objects):
        name=o.name
        if not name.startswith('ST_学生_'):continue
        leg='长裤' in name or '裤侧缝' in name
        sleeve='双条袖' in name
        jacket=any(k in name for k in ['衣身','门襟','扣芯','暗扣','口袋','左胸'])
        if not (leg or sleeve or jacket):continue
        o['写实版复核']='腰侧、腋下、肘、膝和裤口作局部布褶，非模拟'
        sign=1 if name.endswith('_l') else -1
        if sleeve:
            A,B,C=[ar.data.bones[n+name[-2:]].head_local*100 for n in ['upperarm','lowerarm','hand']]
            U=(B-A).normalized();F=(C-B).normalized()
        # 细分到可以刻画布褶的间距，保留原来的骨架修改器。
        if (sleeve or leg or '衣身' in name) and o.modifiers[0].type=='SUBSURF':
            m=o.modifiers[0];m.levels=2
            bpy.context.view_layer.objects.active=o
            bpy.ops.object.modifier_apply(modifier=m.name)
        for vert in o.data.vertices:
            p=vert.co*100
            x,y,z=p
            if leg:
                cx=sign*(14.5-.046*z)
                cy=1.8-.086*z if z<50 else -2.5
                n=V((x-cx,y-cy,0)).normalized()
                q=n.x*sign;r=n.y
                f=sum(h*fold(z-pos-d*q-e*r-.51*sin(3*q+pos),w) for pos,d,e,h,w in [
                 (11,1,1,.68,.94),(14,-1.7,1.3,.72,1),(18,2.4,.6,.67,1.2),(24,-3,2,.36,1.52),
                 (44,3,1,.49,1.5),(49,-2.6,1,.82,1.21),(53,1.6,-1,.63,1.3),(58,3,2.4,.45,1.91),(75,4,1,.39,1.8),(80,-4,-1,.53,1.7)])
                f*=ease((z-9)/3)*ease((87-z)/6)
                p+=n*f*.69
                p.x+=sign*.59*ease((z-25)/22)*ease((84-z)/6)*q
            elif sleeve:
                d=(p-B).dot((U+F).normalized())
                axis=U.lerp(F,ease((d+8)/16)).normalized()
                n=p-B;n=(n-axis*n.dot(axis)).normalized()
                q=n.x*sign;r=n.y
                v=(p-B).dot(F if d>0 else U)
                f=sum(h*fold(v-pos-da*q-db*r-.36*sin(4*q+.7*pos),w) for pos,da,db,h,w in [
                    (-16,3,1,.28,1.55),(-9,-3,2,.44,1.4),(-5,2,-1,.64,1.25),(-1.4,-2.1,-1.7,.64,1.16),
                    (3,2.3,-2,.66,1.05),(7,-1.9,-1,.43,1.44),(14,-2,1,.33,1.54),(18,1.6,-1,.35,1.1),(21,-1.4,.94,.44,.91)])
                p+=n*f*.67*ease((v+23)/6)*ease((23-v)/3)
            else:
                u=abs(x)
                n=V((x*.63,y+1,0)).normalized()
                f=0
                for pos,d,h,w in [(97,.13,.58,1.05),(100.5,-.18,.78,1.25),(105,.28,.64,1.93),(112,-.29,.56,1.75),(128,.45,.64,1.88),(132,.73,.5,1.22),(138,-.53,.33,1.74)]:
                    f+=h*fold(z-pos-d*(u-12)-.85*sin(.28*x+pos)-.085*y,w)
                f+=.38*sin(x*.98+z*.1)*exp(-((z-99)/8)**2)
                f*=ease((z-94)/3)*ease((149-z)/7)*ease((u-1)/10)*.77
                p+=n*f
            vert.co=p*.01
        # 细分会将相邻环的稀疏权重合并。只保留最强四项并重新归一化。
        for pt in o.data.vertices:
            if len(pt.groups)>4:
                w=sorted(((v.weight,v.group) for v in pt.groups),reverse=True)
                for _,i in w[4:]:o.vertex_groups[i].remove([pt.index])
                total=sum(v for v,_ in w[:4])
                for val,i in w[:4]:o.vertex_groups[i].add([pt.index],val/total,'REPLACE')
        o.data.update()
    bpy.context.view_layer.objects.active=ar
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        for n in m.node_tree.nodes:
            if n.type=='BUMP' and 'ST_学生_' in m.name:
                n.inputs['Distance'].default_value=.00047
                n.inputs['Strength'].default_value=.38


def groom(c,ar,p,t):
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromPolygons(p.tolist(),[x[0] for x in t])
    origin=V((0,-1.15,171.65))
    rng=random.Random(103)
    vs=[];faces=[];idx=[]
    pal=[]
    for i,b in enumerate([.011,.017,.024,.036]):
        m=bpy.data.materials.new('ST_黑发_发丝'+str(i))
        m.diffuse_color=(b,b*.82,b*.74,1)
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=m.diffuse_color
        bs.inputs['Roughness'].default_value=.62
        bs.inputs['Specular IOR Level'].default_value=.085
        pal.append(m)
    # 顺头顶分区向发际梳理。采样帽体表面，再沿末端切线引出鬓角和碎刘海。
    for h in range(205):
        a=2*pi*(h+rng.random())/205
        a=(a+pi)%(2*pi)-pi
        front=max(0,cos(a))**3
        end=1.64-.45*front+.67*max(0,-cos(a))**2+rng.uniform(-.13,.04)
        start=rng.uniform(.06,.68)
        drift=.44*sin(a+.48)+.13
        guide=[]
        for i in range(17):
            u=i/16
            theta=a-drift*(1-u)**1.45
            polar=start+(end-start)*u
            n=V((sin(theta)*sin(polar),-cos(theta)*sin(polar),cos(polar)))
            pt=tree.ray_cast(origin+n*28,-n,26)[0]
            if pt is None:break
            if guide and (pt-guide[-1]).length>3:break
            guide.append(pt)
        if len(guide)<9:continue
        for _ in range(2):
            guide=[guide[0]]+[(guide[i-1]+guide[i]*2+guide[i+1])/4 for i in range(1,len(guide)-1)]+[guide[-1]]
        trail=front*(3.03+.91*sin(a*13)+rng.uniform(-.57,.43))+.46
        for i in range(1,5):
            q=guide[-1]+V((.41*cos(a*4)+.15*sin(a),.045,-1))*trail*.25
            guide.append(q)
        tuft=rng.uniform(.08,.34)
        for strand in range(18 if front>.2 else 12):
            w=rng.gauss(0,.245)
            lift=rng.uniform(-.1,.29)+tuft
            phase=rng.random()*6
            rad=rng.uniform(.006,.014)
            col=rng.choices(range(4),[5,4,2,1])[0]
            count=len(guide)-rng.choice([0,0,1,2,3])
            for i,q in enumerate(guide[:count]):
                u=i/(count-1)
                normal=(q-origin).normalized()
                tangent=(guide[min(i+1,len(guide)-1)]-guide[max(0,i-1)]).normalized()
                cross=normal.cross(tangent).normalized()
                outward=tangent.cross(cross).normalized()
                v=q+cross*(w*(1-.58*u)+.07*sin(u*7+phase))+normal*(lift*sin(pi*u)**.6+.05*sin(10*u+phase)-.13*(1-u)**4)
                if i>len(guide)-5:v.z+=rng.uniform(-.025,.025)+w*(i-len(guide)+5)*.35
                k=len(vs)
                for b in [0,2*pi/3,4*pi/3]:
                    vs.append((v+rad*(1-.93*u**5)*(cross*cos(b)+outward*sin(b)))*.01)
                if i:
                    for l in range(3):
                        x=k+l;y=k+(l+1)%3
                        faces.append((x-3,y-3,y,x));idx.append(col)
    # 额前碎发。沿可见外壳向下梳，用真实发丝打破整齐的贴图边界。
    for h in range(61):
        x0=-7.1+14.2*(h+rng.random())/61
        curl=.65+1.08*sin(x0*.68+.47)
        tip=172.71+.038*x0*x0+.49*cos(x0*2)+rng.uniform(-.94,.75)
        guide=[]
        rootz=rng.uniform(176.6,179.3)
        slope=rng.uniform(.8,1.6)
        for i in range(15):
            u=i/14
            x=x0*(.72+.28*u)+curl*(u-1)*slope+.22*sin(u*5)
            z=rootz+(tip-rootz)*u
            hit=tree.ray_cast(V((x,-24,z)),V((0,1,0)),24)[0]
            y=-13.16+.092*x*x
            if hit:
                y=min(y,hit.y-.09)
            if i>0:y=min(y,guide[-1].y+.13)
            guide.append(V((x,y,z)))
        for _ in range(3):
            guide=[guide[0]]+[(guide[i-1]+2*guide[i]+guide[i+1])/4 for i in range(1,14)]+[guide[-1]]
        for a in range(21):
            dx=rng.gauss(0,.18)
            dy=rng.uniform(-.14,.10)
            dz=rng.gauss(0,.38)
            r=rng.uniform(.006,.014)
            col=rng.choices([0,1,2,3],[6,4,2,1])[0]
            for i,q in enumerate(guide):
                u=i/14
                v=q+V((dx*(1-.5*u)+.08*sin(6*u+dx*4),dy+7.8*(1-u)**3.35,dz*u*u))
                k=len(vs)
                for b in [0,2*pi/3,4*pi/3]:
                    vs.append((v+r*(1-.958*u**4)*V((cos(b),sin(b),0)))*.01)
                if i:
                    for l in range(3):
                        n=k+l;o=k+(l+1)%3
                        faces.append((n-3,o-3,o,n));idx.append(col)
    me=bpy.data.meshes.new('ME_短发_梳理')
    me.from_pydata(vs,[],faces)
    for m in pal:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(idx,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(len(idx),dtype=bool))
    o=bpy.data.objects.new('ST_学生_发丝',me);c.objects.link(o)
    o.parent=ar
    o.vertex_groups.new(name='head').add(list(range(len(vs))),1,'REPLACE')
    o.modifiers.new('Manny','ARMATURE').object=ar
    o['依据']='按 short02 外轮廓梳理，原创发束'
    o['可信度']='设计值'
    o['未核实']='Blender 近景用，未做引擎减面'

def render(k,percent):
    sc=bpy.context.scene
    ar=next(o for o in sc.objects if o.type=='ARMATURE')
    old.pose(ar,k if k in ('test','bind') else 'stand')
    old.camera(sc,k if k!='portrait' else 'detail')
    if k=='portrait':
        cam=sc.camera
        cam.data.ortho_scale=.365
        cam.location.z+=.131
    sc.cycles.samples=6 if percent<100 else 16
    sc.render.resolution_percentage=percent
    sc.render.filepath=str(prev/(k+'.png'))
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'build' in args:build()
    else:bpy.ops.wm.open_mainfile(filepath=str(path))
    for key in args:
        if key!='build':render(key,54 if 'build' in args else 100)

