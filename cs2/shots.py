import sys
import capture, driver
from PIL import Image
SETS={
 'gb01':{'t_spawn':((-300,-1640,70),(2,55)),'mid':((-420,-520,120),(8,50)),'stairs_upper':((60,-430,90),(-4,35)),'a_site':((-800,120,90),(8,140)),
         'b_site':((1640,100,120),(10,130)),'b_mezz':((800,80,224),(14,50)),'a_long':((-1500,-1220,64),(0,90)),'ct_spawn':((420,1640,90),(6,-140))},
 'metric':{'overview':((-440,0,230),(24,0)),'kit':((380,-560,110),(18,-15)),'kit2':((380,0,110),(18,-10)),'door':((-170,876,64),(4,8))}}
SETS['stream']={'way0': ((-150, -335, 64), (3, 71)), 'way1': ((65, 157, 163), (3, 70)), 'way2': ((-314, 841, 261), (3, 104)), 'way3': ((37, 456, 438), (3, -99)), 'way4': ((-444, -453, 438), (3, -180)), 'way5': ((-1262, -325, 438), (3, 180)), 'way6': ((-455, -453, 615), (3, 0)), 'way7': ((-218, 476, 615), (3, 59)), 'north': ((-300, 1900, 170), (2, -80)), 'south': ((-900, -1900, 420), (4, 62))}
def main(which):
    t=driver.run('hide',['r_always_render_all_windows 1','cl_drawhud 0','r_drawviewmodel 0','noclip','sleep 200'],8)
    if 'noclip OFF' in t: driver.run('hide2',['noclip'],8)
    ims=[]
    for n,(p,a) in SETS[which].items():
        driver.run('cam',[f'setpos {p[0]} {p[1]} {p[2]-64+64}',f'setang {a[0]} {a[1]} 0','sleep 700'],8)
        f=f'previews/{which}_{n}.png'; capture.shot(f); ims.append(Image.open(f))
    driver.run('show',['noclip','cl_drawhud 1','r_drawviewmodel 1'],8)
    c=2; w,h=960,540
    s=Image.new('RGB',(w*c,h*((len(ims)+1)//c)))
    for k,im in enumerate(ims): s.paste(im.resize((w,h)),((k%c)*w,(k//c)*h))
    s.save(f'previews/{which}_sheet.jpg',quality=86); print(which,len(ims))
if __name__=='__main__': main(sys.argv[1])
