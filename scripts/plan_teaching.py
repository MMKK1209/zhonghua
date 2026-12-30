"""从教学楼模型剖切出各层平面图。先在 Blender 里剖切，再用普通 Python（要 Pillow）画图，中间数据放临时文件。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/plan_teaching.py -- cut 临时文件
python scripts/plan_teaching.py draw 临时文件 输出目录 版本 楼层序号（0 起）...

剖切高度是楼面以上 1.40 m。黑为墙柱，红为门，蓝为窗，灰为剖切面以下的家具和踏步。
"""
import pickle
import sys

import numpy as np

args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
TMP = args[1]
if args[0] == 'cut':
    from pathlib import Path
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import teaching_0_2_0 as W, teaching_plan as P
    inv=np.array(W.WORLD.inverted())
    out={0:[],1:[],2:[],3:[],4:[]}; cache={}
    SKIP=('筒灯','吊顶','窗帘','长条灯','面板_','音箱','国旗','标语','电子钟','话筒','空调_','墙报','班牌','键盘','摄像头','纸盒','皂液','镜子','挂屏','白板')
    for o in bpy.data.objects:
        if o.type!='MESH' or o.hide_render or any(s in o.name for s in SKIP): continue
        m=o.data
        if not len(m.polygons): continue
        if m.name not in cache:
            co=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',co)
            m.calc_loop_triangles(); t=np.empty(len(m.loop_triangles)*3,int); m.loop_triangles.foreach_get('vertices',t)
            tp=np.empty(len(m.loop_triangles),int); m.loop_triangles.foreach_get('polygon_index',tp)
            n=np.empty(len(m.polygons)*3); m.polygons.foreach_get('normal',n); n=n.reshape(-1,3)
            ek={}
            for p in m.polygons:
                for k in p.edge_keys: ek.setdefault(k,[]).append(p.index)
            sharp=[k for k,f in ek.items() if len(f)!=2 or n[f[0]]@n[f[1]]<.85]
            cache[m.name]=(co.reshape(-1,3),t.reshape(-1,3),np.array(sharp,int).reshape(-1,2))
        co,t,e=cache[m.name]
        M=inv@np.array(o.matrix_world); v=co@M[:3,:3].T+M[:3,3]
        lo,hi=v[:,2].min(),v[:,2].max()
        for k in out:
            c=P.F[k]+1.40+.0007
            segs=[];keys=[];low=[]
            if lo<c<hi:
                q=v[t]; d=q[:,:,2]-c; s=d>0
                for tri,vi,dd in zip(q[(s.any(1))&(~s.all(1))],t[(s.any(1))&(~s.all(1))],d[(s.any(1))&(~s.all(1))]):
                    pts=[];ks=[]
                    for i in range(3):
                        j=(i+1)%3
                        if (dd[i]>0)!=(dd[j]>0):
                            f=dd[i]/(dd[i]-dd[j]); pts.append(tuple((tri[i]+f*(tri[j]-tri[i]))[:2])); ks.append((min(vi[i],vi[j]),max(vi[i],vi[j])))
                    segs.append(pts); keys.append(ks)
            a,b=v[e[:,0]],v[e[:,1]]
            ok=(np.maximum(a[:,2],b[:,2])<c)&(np.minimum(a[:,2],b[:,2])>P.F[k]-.25)&(np.linalg.norm((a-b)[:,:2],axis=1)>.04)
            low=np.concatenate([a[ok][:,:2],b[ok][:,:2]],1)
            if segs or len(low): out[k].append((o.name,np.array(segs),low,keys))
    pickle.dump(out, open(TMP, 'wb'))
else:
    from PIL import Image, ImageDraw, ImageFont
    OUT, VER = args[2], args[3]
    D = pickle.load(open(TMP, 'rb'))
    X0,X1,Y0,Y1=-96,-9,1,111; R=40; L,T=110,210; w,h=int((X1-X0)*R)+L+40,int((Y1-Y0)*R)+T+90
    f=lambda s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
    P=lambda x,y:(L+(x-X0)*R,T+(Y1-y)*R)
    for k in map(int, sys.argv[5:]):
        im=Image.new('RGB',(w,h),'white'); d=ImageDraw.Draw(im)
        # 10 m 参考格
        for i,x in enumerate(range(X0,X1,10)):
            d.line([P(x,Y0),P(x,Y1)],fill='#cfe0f2',width=2)
            d.text((P(min(x+5,X1),0)[0],T-32),'ABCDEFGHIJ'[i],font=f(46),fill='#2a6cb0',anchor='mm')
        for i,y in enumerate(range(Y1,Y0,-10)):
            d.line([P(X0,y),P(X1,y)],fill='#cfe0f2',width=2)
            d.text((L-45,P(0,max(y-5,Y0))[1]),str(i+1),font=f(46),fill='#2a6cb0',anchor='mm')
        for n,s,low,ks in D[k]:
            for a in low: d.line([P(*a[:2]),P(*a[2:])],fill='#a9a9a9',width=1)
        for n,s,low,ks in D[k]:
            if not len(s): continue
            nb={}
            pos={}
            for (a,b),(p,q) in zip(s,ks):
                pos[p]=a;pos[q]=b
                nb.setdefault(p,[]).append(q); nb.setdefault(q,[]).append(p)
            solid=not any(q in n for q in('窗','玻璃','门扇','门框','隔间','百叶'))
            seen=set()
            for st in nb:
                if st in seen: continue
                loop=[st];seen.add(st)
                while True:
                    z=[q for q in nb[loop[-1]] if q not in seen]
                    if not z: break
                    loop.append(z[0]);seen.add(z[0])
                if solid and len(loop)>2: d.polygon([P(*pos[q]) for q in loop],fill='#222222')
            c='#222222' if solid else '#c0392b' if '门' in n and '隔间' not in n else '#1f7fbf' if '隔间' not in n else '#666666'
            for a,b in s: d.line([P(*a),P(*b)],fill=c,width=3)
        B={}
        for n,s,low,ks in D[k]:
            if n.endswith('_讲台') and len(low): B[n.split('_')[2]]=(low[:,[0,2]].min(),low[:,[1,3]].mean())
        for n,(x,y) in B.items():
            t=n[2:] if '教室' in n else n
            d.text(P(x-4.2,13.4 if y<30 else 57.5 if y<75 else 94.7),t,font=f(38),fill='#7a3db8',anchor='mm',stroke_width=8,stroke_fill='white')
        for t,x,y in (('南楼',-94.2,13.4),('中楼',-87.2,57.5),('北楼',-84.3,94.7),('长廊',-18.6,40),('南院',-55,35),('北院',-46,76)):
            d.text(P(x,y),t,font=f(54),fill='#7a3db8',anchor='mm',stroke_width=8,stroke_fill='white')
        d.text((L,30),f'教学楼{"一二三四五"[k]}层平面　模型 {VER}',font=f(64),fill='black')
        d.text((L,112),'上为北。在楼面以上 1.40 m 剖切。黑＝墙柱，红＝门，蓝＝窗，灰＝剖切面以下的家具、踏步等。浅蓝格 10 m',font=f(36),fill='#555')
        im.save(f'{OUT}/plan_{k+1}F_{VER}.png')
