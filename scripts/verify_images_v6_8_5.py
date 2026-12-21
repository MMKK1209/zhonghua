"""Read back the three render pairs, measurements, and comparison links with Pillow."""
from pathlib import Path
import csv
import json
from PIL import Image, ImageChops, ImageStat

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_5'
html = (OUT/'compare.html').read_text(encoding='utf8')
for key, bounds in {'North':(1220,755,1250,840), 'Detail':(670,180,760,540),
                    'Landing':(690,390,770,650)}.items():
    assert f'["{key}",' in html
    pair = []
    for state in ('before','after'):
        with Image.open(OUT/f'{key}_{state}.png') as im:
            assert im.size==(1440,900) and im.format=='PNG'
            im.load()
            pair.append(im.convert('L'))
    diff = ImageChops.difference(*pair)
    area = ImageStat.Stat(diff.crop(bounds)).mean[0]
    assert area>8 and area>ImageStat.Stat(diff).mean[0]*2, (key,area)
    print(key, 'mean absolute grayscale change in former column area', round(area,2))
audit = json.loads((OUT/'audit.json').read_text(encoding='utf8'))
assert audit['STREAM']==audit['Zhonghua_Yuhua']
assert audit['STREAM']['after']==dict(clear=90, floor_hits=483, rail_hits=78)
with (OUT/'columns.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
    assert len(rows)==210 and sum(r['state']=='removed' for r in rows)==1
    assert all(int(r['hits_of_9'])>0 for r in rows if r['state']=='retained')
print('PASS 6 renders, 3 pairs, corner measurements and grid records')
