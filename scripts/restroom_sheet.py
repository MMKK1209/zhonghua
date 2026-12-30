"""把单件预览拼成一览图。普通 Python 加 Pillow 运行:python scripts/restroom_sheet.py [draft]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'previews/Restroom_Set'
SRC = OUT/('draft_items' if 'draft' in sys.argv else 'items')
NAMES = [('Urinal', '小便器'), ('SquatPan', '蹲便器'), ('FootValve', '脚踏冲水阀'), ('Toilet', '坐便器'), ('MopSink', '拖把池'),
         ('FloorDrain', '地漏'), ('CounterRound1', '圆盆 ×1'), ('CounterRound2', '圆盆 ×2'), ('CounterRound3', '圆盆 ×3'), ('CounterSquare1', '方盆 ×1'),
         ('CounterSquare2', '方盆 ×2'), ('CounterSquare3', '方盆 ×3'), ('Stall', '隔间单元'), ('StallEnd', '隔间收尾板'), ('Platform', '地台'),
         ('UrinalScreen', '小便器隔板'), ('Mirror', '镜子'), ('PaperBox', '大卷纸盒'), ('SoapDispenser', '皂液器'), ('Bin', '垃圾桶'),
         ('GrabBarL', '无障碍扶手 L 形'), ('GrabBarFold', '无障碍扶手 上翻'), ('SignMen', '标识牌 男'), ('SignWomen', '标识牌 女'), ('SignAccessible', '标识牌 无障碍')]
N, S, T = 5, 400, 44
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 24)
im = Image.new('RGB', (N*S, -(-len(NAMES)//N)*(S+T)), 'white')
d = ImageDraw.Draw(im)
for i, (en, zh) in enumerate(NAMES):
    x, y = i % N*S, i//N*(S+T)
    im.paste(Image.open(SRC/f'{en}.jpg').resize((S-6, S-6), Image.LANCZOS), (x+3, y+3))
    d.text((x+10, y+S+2), zh, (30, 30, 30), font)
im.save(OUT/('draft_Overview.jpg' if 'draft' in sys.argv else 'Overview.jpg'), quality=90)
