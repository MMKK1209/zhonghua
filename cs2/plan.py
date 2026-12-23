"""俯视图：房间、掩体、包点、路线和机器人击杀连线。"""
import json
from PIL import Image, ImageDraw
from map_gb01 import ROOMS, SITES, T_SPAWNS, CT_SPAWNS, boxes
from vmaplib import HERE
K,E=0.4,1728
def main():
    W=int(2*E*K); im=Image.new('RGB',(W,W),(38,42,48)); d=ImageDraw.Draw(im,'RGBA')
    r=lambda a,b:[(a[0]+E)*K,(E-b[1])*K,(b[0]+E)*K,(E-a[1])*K]
    for n,(x0,y0,x1,y1,z0,z1) in ROOMS.items():
        if n.startswith('sky'): continue
        d.rectangle(r((x0,y0),(x1,y1)),fill=(150,190,220,120) if z0 else (205,208,212) if z1>1000 else (165,168,174))
    for s,(lo,hi) in SITES.items(): d.rectangle(r(lo,hi),fill=(200,80,70,150) if s=='A' else (70,100,200,150))
    col={'cover':(206,146,78),'stair':(112,170,125),'rail':(60,110,170),'floor':(130,170,205,130)}
    for lo,hi,m in boxes(): d.rectangle(r(lo,hi),fill=col[m])
    for ps,c in ((T_SPAWNS,(220,170,40)),(CT_SPAWNS,(60,120,220))):
        for x,y in ps: X,Y=(x+E)*K,(E-y)*K; d.ellipse([X-4,Y-4,X+4,Y+4],fill=c)
    f=HERE/'result_bots.json'
    if f.exists():
        for t,x,y,z,a,b,c in json.loads(f.read_text(encoding='utf-8'))['交火']:
            p=((x+E)*K,(E-y)*K); q=((a+E)*K,(E-b)*K); c=(190,120,0,170) if t=='TERRORIST' else (20,70,200,170)
            d.line([p,q],fill=c,width=2); d.ellipse([q[0]-4,q[1]-4,q[0]+4,q[1]+4],fill=(200,20,20,220))
    im.save(HERE/'previews/gb01_plan.png'); print(im.size)
main()
