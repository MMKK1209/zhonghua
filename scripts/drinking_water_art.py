"""画饮水机的触摸屏和防烫标识贴图。普通 Python 加 Pillow 运行:python scripts/drinking_water_art.py

不画品牌字和二维码。屏幕布局参照厂家参数页,文字重新排版。
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1]/'models/drinking_water/textures'
S = 3                                      # 先放大画,再缩小去锯齿
font = lambda n, bold=False: ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'), n*S)
WHITE, RED, DIM = (232, 238, 242), (240, 52, 48), (150, 156, 162)


def cup(d, x, y, r, c):
    d.ellipse([x-r, y-r, x+r, y+r], outline=c, width=2*S)
    w, h = r*.42, r*.44
    d.line([(x-w, y-h*.5), (x-w*.72, y+h), (x+w*.72, y+h), (x+w, y-h*.5)], fill=c, width=2*S, joint='curve')
    d.ellipse([x-3*S, y-h*1.1, x+3*S, y-h*.1], fill=c)


def lock(d, x, y, r, c):
    d.ellipse([x-r, y-r, x+r, y+r], outline=c, width=2*S)
    w = r*.34
    d.rectangle([x-w, y-r*.06, x+w, y+r*.45], fill=c)
    d.arc([x-w*.72, y-r*.50, x+w*.72, y+r*.18], 180, 360, fill=c, width=2*S)


def digit(d, x, y, w, h, n, c):
    """七段数码。"""
    t, g = h*.11, h*.02
    on = {'9': 'abcdfg', '8': 'abcdefg'}[n]
    k = .10*w                              # 字形右倾
    def bar(x0, y0, x1, y1):
        dx, dy = x1-x0, y1-y0
        q = math.hypot(dx, dy)
        ux, uy = dx/q, dy/q
        a, e = (x0+ux*g, y0+uy*g), (x1-ux*g, y1-uy*g)
        s = t/2
        P = [a, (a[0]+ux*s-uy*s, a[1]+uy*s+ux*s), (e[0]-ux*s-uy*s, e[1]-uy*s+ux*s), e, (e[0]-ux*s+uy*s, e[1]-uy*s-ux*s), (a[0]+ux*s+uy*s, a[1]+uy*s-ux*s)]
        d.polygon([(px+k*(1-(py-y)/h*2), py) for px, py in P], fill=c)
    m = y+h/2
    for s, q in {'a': (x, y, x+w, y), 'b': (x+w, y, x+w, m), 'c': (x+w, m, x+w, y+h), 'd': (x, y+h, x+w, y+h), 'e': (x, m, x, y+h), 'f': (x, y, x, m), 'g': (x, m, x+w, m)}.items():
        if s in on:
            bar(*q)


def screen():
    """410 × 59 mm,2048 × 295 像素。"""
    W, H = 2048*S, 295*S
    im = Image.new('RGB', (W, H), (6, 7, 9))
    d = ImageDraw.Draw(im)
    text = lambda x, y, s, n, c=WHITE: d.text((x*S, y*S), s, font=font(n), fill=c, anchor='mm')
    for x, kind, en, zh, c in ((262, lock, 'UNLOCK', '解锁', WHITE), (452, cup, 'AMBIENT', '常温水', WHITE), (1596, cup, 'HOT', '热水', RED), (1786, lock, 'UNLOCK', '解锁', WHITE)):
        text(x, 44, en, 24, DIM)
        kind(d, x*S, 146*S, (56 if kind is cup else 42)*S, c)
        text(x, 248, zh, 30)
    for i, s in enumerate(('缺水', 'UV', '加热', '滤芯')):
        x = 850+i*116
        d.rounded_rectangle([(x-42)*S, 24*S, (x+42)*S, 68*S], 20*S, outline=DIM, width=2*S)
        text(x, 45, s, 24, WHITE if s == '加热' else DIM)
    text(800, 180, '温度', 32, DIM)
    for i, n in enumerate('98'):
        digit(d, (922+i*112)*S, 106*S, 72*S, 146*S, n, (190, 236, 255))
    text(1196, 180, '℃', 58, (190, 236, 255))
    im.resize((W//S, H//S), Image.LANCZOS).save(OUT/'screen.png')


def label():
    """防烫标识,130 × 78 mm,1040 × 624 像素。"""
    W, H = 1040*S, 624*S
    im = Image.new('RGB', (W, H), (214, 216, 217))
    d = ImageDraw.Draw(im)
    cx, top, h = 520*S, 34*S, 310*S
    w = h/math.sqrt(3)
    tri = lambda k: [(cx, top+h*2/3-h*2/3*k), (cx+w*k, top+h*2/3+h/3*k), (cx-w*k, top+h*2/3+h/3*k)]
    d.polygon(tri(1), fill=(18, 18, 18))
    d.polygon(tri(.86), fill=(246, 190, 22))
    for i in (-1, 0, 1):                   # 三道热气
        x0 = cx+i*46*S
        P = [(x0+math.sin(t/20*math.tau)*11*S, (276-t*6.6)*S) for t in range(21)]
        d.line(P, fill=(18, 18, 18), width=13*S, joint='curve')
    d.rounded_rectangle([cx-98*S, 292*S, cx+98*S, 306*S], 7*S, fill=(18, 18, 18))
    d.text((cx, 438*S), '小心烫伤', font=font(106, True), fill=(24, 24, 26), anchor='mm')
    d.text((cx, 552*S), 'CAUTION: HOT WATER', font=font(50), fill=(24, 24, 26), anchor='mm')
    im.resize((W//S, H//S), Image.LANCZOS).save(OUT/'label.png')


OUT.mkdir(parents=True, exist_ok=True)
screen()
label()
