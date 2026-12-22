"""Draw the two V6.9 sign pictures. Plain Python with Pillow. Wording follows the plan's use of each room."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1]/'previews'/'V6_9'
LABELS = ('专业教室', '实验室', '阶梯教室', '图书馆', '辅助用房', '卫生间', '楼梯间')
W, H = 442, 256                      # one plate, 190 x 110 mm


def plates():
    im = Image.new('RGB', (W, H*8), (236, 236, 232))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 78)
    for i, text in enumerate(LABELS):
        y = i*H
        d.rectangle((0, y, W, y+H-1), fill=(236, 236, 232))
        d.rectangle((0, y+H-30, W, y+H-1), fill=(122, 34, 40))
        d.text((W/2, y+(H-30)/2), text, font=font, fill=(52, 50, 50), anchor='mm')
    im.save(OUT/'ST_房间标识.png', optimize=True)


def low_sign():
    k = 4
    im = Image.new('RGB', (660*k, 260*k), (12, 120, 62))
    d = ImageDraw.Draw(im)
    p = lambda *q: [(x*k, y*k) for x, y in q]
    white = (238, 248, 240)
    d.line(p((60, 130), (300, 130)), fill=white, width=34*k)                                     # arrow to the left
    d.polygon(p((28, 130), (120, 52), (120, 208)), fill=white)
    d.ellipse([v*k for v in (470, 24, 514, 68)], fill=white)                                     # running figure
    for a in (((482, 82), (456, 148)), ((478, 88), (430, 108)), ((430, 108), (406, 144)), ((484, 92), (532, 122)), ((532, 122), (560, 96)),
              ((456, 148), (420, 176)), ((420, 176), (424, 236)), ((460, 148), (506, 182)), ((506, 182), (548, 226))):
        d.line(p(*a), fill=white, width=22*k)
        for x, y in a:
            d.ellipse([(x-11)*k, (y-11)*k, (x+11)*k, (y+11)*k], fill=white)
    im.resize((660, 260), Image.LANCZOS).save(OUT/'ST_低位疏散标志.png', optimize=True)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    plates()
    low_sign()
