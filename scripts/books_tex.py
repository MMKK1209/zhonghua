"""书本资产的贴图集:封面、试卷、内页、书页边、纯色块。用系统 Python 加 Pillow 运行,不用 Blender。

python scripts/books_tex.py
输出 models/books/textures/Books_Atlas.jpg(4096 × 4096)。books.py 从这里读 TILES 等布局。
封面都是自己设计的,只有科目名和通用词,不含出版社、真实书名和校名。
"""
import math
import random
from pathlib import Path

SIZE = 4096
TW, TH = 1024, 700                         # 一格:左半封底、中间书脊、右半封面
OUT = Path(__file__).resolve().parents[1]/'models/books/textures/Books_Atlas.jpg'
NAMES = ['语文', '数学', '英语', '物理', '化学', '生物', '历史', '政治',
         '教辅红', '教辅黄', '教辅紫', '练习册蓝', '练习册青', '练习册绿', '词典', '练习本蓝',
         '练习本牛皮', '试卷甲', '试卷乙', '内页']
TILES = {n: (i % 4*TW, i//4*TH) for i, n in enumerate(NAMES)}
DIM = {'课本': (210, 297, 10), '教辅': (210, 285, 25), '练习册': (210, 285, 8), '词典': (150, 210, 50), '练习本': (185, 260, 5), '页': (210, 297, 0)}
EDGE_Y, EDGE_H = 3500, 256                 # 书页边,每条 300 × 52 mm
EDGES = ('白', '米', '灰', '旧')
SWATCH_Y, SWATCH = 3772, 128
SWATCHES = {'白卡': (238, 237, 232), '绿': (66, 170, 74), '橙': (232, 150, 120), '蓝': (48, 104, 178), '棕': (120, 92, 80), '黑': (34, 33, 34),
            '红': (176, 30, 38), '夹蓝': (62, 142, 206), '袋扣': (242, 178, 40), '灰': (150, 154, 158)}


def kind(name):
    for k in ('教辅', '练习册', '练习本', '词典'):
        if name.startswith(k):
            return k
    return '页' if name[:2] in ('试卷', '内页') else '课本'


def main():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    P = 6                                  # 画布每毫米像素
    F = 'C:/Windows/Fonts/'
    fonts = {'hei': 'msyhbd.ttc', 'thin': 'msyh.ttc', 'song': 'simsun.ttc', 'en': 'arialbd.ttf', 'kai': 'simkai.ttf'}
    rnd = random.Random(20261231)

    def canvas(k, bg):
        w, h, t = DIM[k]
        im = Image.new('RGB', ((2*w+t)*P, h*P), bg)
        return im, ImageDraw.Draw(im), w+t, w, h, t

    def text(d, x, y, s, size, fill, f='hei', anchor='lm'):
        d.text((x*P, y*P), s, fill=fill, font=ImageFont.truetype(F+fonts[f], int(size*P)), anchor=anchor)

    def rect(d, x0, y0, x1, y1, fill):
        d.rectangle((x0*P, y0*P, x1*P, y1*P), fill=fill)

    def line(d, pts, fill, w):
        d.line([(x*P, y*P) for x, y in pts], fill=fill, width=max(1, int(w*P)), joint='curve')

    def ring(d, x, y, r, fill, w):
        d.ellipse(((x-r)*P, (y-r)*P, (x+r)*P, (y+r)*P), outline=fill, width=int(w*P))

    def spine(d, w, t, h, s, fill):
        size = min(t*.62, 11)
        for i, ch in enumerate(s):
            text(d, w+t/2, h*.16+i*size*1.25, ch, size, fill, 'hei', 'mm')

    def barcode(d, x, y):
        rect(d, x, y, x+36, y+20, (250, 250, 250))
        u = x+3
        while u < x+33:
            q = rnd.choice((.4, .6, 1.))
            rect(d, u, y+2.5, u+q, y+16, (30, 30, 30))
            u += q+rnd.choice((.5, .8, 1.1))

    def mix(a, b, t):
        return tuple(int(p+(q-p)*t) for p, q in zip(a, b))

    def motif(d, name, x0, w, h, a, b):
        cx, cy = x0+w*.5, h*.66
        if name == '语文':                 # 远山
            for k in range(4):
                ph = k*1.7
                top = [(x0+w*i/60, h*(.56+.09*k)-14*math.sin(i*.11+ph)-7*math.sin(i*.27+ph*2)) for i in range(61)]
                d.polygon([(x*P, y*P) for x, y in top+[(x0+w, h), (x0, h)]], fill=mix(b, a, .25+.22*k))
            d.ellipse(((x0+w*.70)*P, h*.40*P, (x0+w*.70+20)*P, (h*.40+20)*P), fill=(198, 84, 62))
        elif name == '数学':
            for i in range(0, 211, 10):
                line(d, [(x0+i, h*.42), (x0+i, h)], mix(b, a, .18), .25)
                line(d, [(x0, h*.42+i), (x0+w, h*.42+i)], mix(b, a, .18), .25)
            for k in range(3):
                line(d, [(x0+w*i/90, cy+(16+9*k)*math.sin(i*.10+k*.8)) for i in range(91)], mix(b, a, .5+.25*k), 1.4)
            ring(d, cx+30, cy, 38, a, 1.2)
        elif name == '英语':
            for k, (dx, dy, r) in enumerate(((-48, -6, 34), (10, 20, 46), (58, -22, 26))):
                d.ellipse(((cx+dx-r)*P, (cy+dy-r)*P, (cx+dx+r)*P, (cy+dy+r)*P), fill=mix(b, a, .35+.22*k))
                text(d, cx+dx, cy+dy, 'Aeo'[k], r*1.1, b, 'en', 'mm')
        elif name == '物理':
            for k in range(9):
                ring(d, cx-30, cy, 9+9*k, mix(b, a, .85-.08*k), .9)
                ring(d, cx+36, cy, 9+9*k, mix(b, a, .85-.08*k), .9)
        elif name == '化学':
            for i in range(6):
                for j in range(4):
                    x, y = x0+18+i*34, h*.50+j*39+(i % 2)*19.5
                    q = [(x+19*math.cos(math.pi/3*k), y+19*math.sin(math.pi/3*k)) for k in range(7)]
                    if (i*3+j*5) % 4 == 0:
                        d.polygon([(u*P, v*P) for u, v in q], fill=mix(b, a, .45))
                    line(d, q, mix(b, a, .75), 1.)
        elif name == '生物':
            for i in range(46):
                x = x0+w*i/45
                y0, y1 = cy+26*math.sin(i*.30), cy-26*math.sin(i*.30)
                line(d, [(x, y0), (x, y1)], mix(b, a, .4), .8)
                for y, c in ((y0, a), (y1, mix(b, a, .7))):
                    d.ellipse(((x-3)*P, (y-3)*P, (x+3)*P, (y+3)*P), fill=c)
        elif name == '历史':
            for k in range(8):
                rect(d, x0+16+k*23, h*.92-18-(k*37 % 60), x0+32+k*23, h*.92, mix(b, a, .35+.08*(k % 4)))
            rect(d, x0, h*.92, x0+w, h*.935, a)
        else:
            for k in range(7):
                line(d, [(x0+w*i/50, h*.95-k*13-18*math.sin(i/50*math.pi+k*.12)) for i in range(51)], mix(b, a, .25+.11*k), 3.2)

    def textbook(name, a, b, en):
        im, d, x0, w, h, t = canvas('课本', b)
        motif(d, name, x0, w, h, a, b)
        rect(d, x0, 0, x0+w, 10, a)
        text(d, x0+20, 40, '高中', 11, a, 'thin')
        text(d, x0+18, 72, name, 40, a, 'song' if name in ('语文', '历史') else 'hei')
        text(d, x0+20, 102, en, 8.5, mix(a, b, .25), 'en')
        text(d, x0+w-18, 40, '第一册', 9, a, 'thin', 'rm')
        rect(d, 0, h-26, x0-t, h, mix(b, a, .5))
        barcode(d, 22, h-60)
        rect(d, w, 0, w+t, h, a)
        spine(d, w, t, h, '高中'+name, b)
        return im

    def guide(name, a, b, sub, big):
        im, d, x0, w, h, t = canvas('教辅', a)
        d.polygon([(x*P, y*P) for x, y in ((x0, h*.62), (x0+w, h*.55), (x0+w, h), (x0, h))], fill=b)
        text(d, x0+16, 34, '高考', 15, b)
        rect(d, x0+54, 26, x0+w-16, 42, b)
        text(d, x0+w/2+19, 34, '一轮二轮通用', 10, a, 'hei', 'mm')
        text(d, x0+w/2, 92, sub, 50, (255, 255, 255), 'hei', 'mm')
        text(d, x0+w/2, 140, big, 24, (255, 255, 255), 'hei', 'mm')
        for i, s in enumerate(('考点精讲', '真题演练', '错题整理')):
            y = h*.66+i*24
            rect(d, x0+24, y-8, x0+34, y+2, a)
            text(d, x0+42, y-3, s, 12, a)
        d.ellipse(((x0+w-72)*P, (h-86)*P, (x0+w-18)*P, (h-32)*P), fill=a)
        text(d, x0+w-45, h-59, '精练', 18, b, 'hei', 'mm')
        rect(d, 0, 0, w, h, mix(a, (255, 255, 255), .12))
        rect(d, 18, 24, w-18, 60, b)
        barcode(d, 22, h-50)
        rect(d, w, 0, w+t, h, mix(a, (0, 0, 0), .15))
        spine(d, w, t, h, sub+big, (255, 255, 255))
        return im

    def workbook(a, b, title, en):
        im, d, x0, w, h, t = canvas('练习册', a)
        for k in range(26):                # 斜向渐变光带
            y = h*(.25+.032*k)
            d.polygon([(p*P, q*P) for p, q in ((x0, y+26), (x0+w, y-18), (x0+w, y-8), (x0, y+36))], fill=mix(a, b, .5+.45*math.sin(k*.33)))
        text(d, x0+w/2, 48, en, 27, (255, 255, 255), 'en', 'mm')
        text(d, x0+w/2, 78, title, 15, (255, 255, 255), 'hei', 'mm')
        rect(d, x0+w-92, h-44, x0+w-16, h-42.6, a)
        rect(d, x0+w-92, h-28, x0+w-16, h-26.6, a)
        text(d, x0+w-94, h-47, '班级', 7, a, 'thin', 'rm')
        text(d, x0+w-94, h-31, '姓名', 7, a, 'thin', 'rm')
        barcode(d, 20, h-46)
        return im

    def dictionary():
        a, g = (168, 24, 34), (232, 196, 120)
        im, d, x0, w, h, t = canvas('词典', a)
        for m, q in ((8, 1.2), (11, .5)):
            line(d, [(x0+m, m), (x0+w-m, m), (x0+w-m, h-m), (x0+m, h-m), (x0+m, m)], g, q)
        text(d, x0+w/2, 62, '英汉词典', 25, g, 'hei', 'mm')
        text(d, x0+w/2, 86, 'ENGLISH-CHINESE', 9, g, 'en', 'mm')
        text(d, x0+w/2, 98, 'DICTIONARY', 9, g, 'en', 'mm')
        ring(d, x0+w/2, 142, 20, g, 1.2)
        text(d, x0+w/2, 142, 'Aa', 18, g, 'en', 'mm')
        rect(d, w, 36, w+t, 38, g)
        rect(d, w, h-38, w+t, h-36, g)
        rect(d, w, 128, w+t, 160, (240, 236, 228))
        text(d, w+t/2, 144, 'A–Z', 14, a, 'en', 'mm')
        for i, ch in enumerate('英汉词典'):
            text(d, w+t/2, 54+i*19, ch, 17, g, 'hei', 'mm')
        return im

    def notebook(a, b):
        im, d, x0, w, h, t = canvas('练习本', a)
        rect(d, x0+34, 58, x0+w-34, 126, b)
        text(d, x0+w/2, 78, '练习本', 19, a if sum(a) < 480 else (90, 60, 40), 'hei', 'mm')
        for i, s in enumerate(('班级', '姓名')):
            text(d, x0+48, 102+i*12, s, 6.5, (80, 80, 80), 'thin')
            line(d, [(x0+64, 105+i*12), (x0+w-48, 105+i*12)], (120, 120, 120), .4)
        rect(d, x0+34, h-30, x0+w-34, h-29, b)
        return im

    def paper(seed, inner=False):
        """试卷和内页:只有示意的横条和题块,没有真内容。"""
        r = random.Random(seed)
        bg = (243, 239, 228) if inner else (247, 247, 245)
        im, d, _, w, h, _ = canvas('页', bg)
        ink = (104, 104, 108)
        for page in (0, 1):
            x0 = page*w
            y = 20
            if not inner and page:
                rect(d, x0+62, 17, x0+w-62, 23, (60, 60, 64))
                rect(d, x0+78, 29, x0+w-78, 31.4, ink)
                y = 42
            while y < h-20:
                if r.random() < .16 and y < h-70:           # 图或表
                    u, v = r.uniform(44, 74), r.uniform(26, 38)
                    x = x0+w-20-u
                    line(d, [(x, y), (x+u, y), (x+u, y+v), (x, y+v), (x, y)], ink, .45)
                    if r.random() < .5:
                        line(d, [(x+u*i/20, y+v/2+v*.33*math.sin(i*.6)) for i in range(21)], ink, .6)
                    else:
                        for i in range(1, 4):
                            line(d, [(x, y+v*i/4), (x+u, y+v*i/4)], ink, .35)
                    for _ in range(int(v/6.4)):
                        rect(d, x0+20, y+1, x-6-r.uniform(0, 14), y+2.6, mix(ink, bg, .38))
                        y += 6.4
                    y += 5
                    continue
                n = r.randint(2, 5)
                rect(d, x0+18, y, x0+22, y+2.4, (50, 50, 54))
                for i in range(n):
                    x, end = x0+25, x0+w-20-(r.uniform(20, 110) if i == n-1 else r.uniform(0, 4))
                    while x < end:
                        q = min(r.uniform(6, 26), end-x)
                        rect(d, x, y+.3, x+q, y+1.9, mix(ink, bg, r.uniform(.25, .5)))
                        x += q+1.6
                    y += 6.2
                y += 0 if inner else r.choice((3, 5, 22))
        return im

    art = {
        '语文': textbook('语文', (52, 74, 82), (232, 229, 216), 'CHINESE'), '数学': textbook('数学', (30, 84, 150), (224, 233, 242), 'MATHEMATICS'),
        '英语': textbook('英语', (206, 104, 38), (247, 236, 216), 'ENGLISH'), '物理': textbook('物理', (40, 62, 128), (214, 222, 238), 'PHYSICS'),
        '化学': textbook('化学', (22, 124, 122), (220, 238, 234), 'CHEMISTRY'), '生物': textbook('生物', (56, 128, 62), (230, 240, 218), 'BIOLOGY'),
        '历史': textbook('历史', (138, 84, 46), (240, 230, 212), 'HISTORY'), '政治': textbook('政治', (172, 44, 44), (246, 228, 220), 'POLITICS'),
        '教辅红': guide('红', (196, 36, 38), (252, 232, 120), '数学', '总复习'), '教辅黄': guide('黄', (226, 160, 24), (250, 246, 232), '英语', '总复习'),
        '教辅紫': guide('紫', (102, 58, 148), (240, 226, 248), '物理', '总复习'),
        '练习册蓝': workbook((44, 126, 206), (188, 220, 244), '英语同步练习', 'ENGLISH'), '练习册青': workbook((20, 150, 168), (206, 238, 238), '数学同步练习', 'MATH'),
        '练习册绿': workbook((78, 158, 88), (222, 240, 206), '生物同步练习', 'BIOLOGY'),
        '词典': dictionary(), '练习本蓝': notebook((70, 112, 168), (238, 240, 240)), '练习本牛皮': notebook((196, 164, 122), (240, 230, 210)),
        '试卷甲': paper(3), '试卷乙': paper(8), '内页': paper(21, True),
    }
    A = Image.new('RGB', (SIZE, SIZE), (238, 236, 230))
    for n, (x, y) in TILES.items():
        A.paste(art[n].resize((TW, TH), Image.LANCZOS), (x, y))
    base = {'白': (233, 232, 228), '米': (226, 214, 188), '灰': (212, 211, 209), '旧': (206, 190, 160)}
    for i, n in enumerate(EDGES):          # 横向细线是一叠叠纸,明暗沿长度缓慢变化
        im = Image.new('RGB', (TW, EDGE_H), base[n])
        px = im.load()
        off = 0
        for y in range(EDGE_H):
            if rnd.random() < .30:
                off = rnd.choice((-30, -20, -12, -8, 0, 0, 4, 8, 10))
            q = off+rnd.uniform(-7, 7)
            ph, am = rnd.uniform(0, 6), rnd.uniform(1, 5)
            for x in range(TW):
                k = q+am*math.sin(x*.012+ph)+rnd.uniform(-2, 2)
                px[x, y] = tuple(max(0, min(255, int(c+k))) for c in base[n])
        A.paste(im, (i*TW, EDGE_Y))
    d = ImageDraw.Draw(A)
    for i, c in enumerate(SWATCHES.values()):
        d.rectangle((i*SWATCH, SWATCH_Y, (i+1)*SWATCH-1, SWATCH_Y+SWATCH-1), fill=c)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    A.save(OUT, quality=88)
    print(OUT, OUT.stat().st_size)


if __name__ == '__main__':
    main()
