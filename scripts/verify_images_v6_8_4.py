"""Verify offline comparison assets and the low-angle stripe. Requires Pillow."""
import csv
import json
from pathlib import Path
import re
from PIL import Image

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_4'
html = (OUT/'compare.html').read_text(encoding='utf8')
pairs = re.findall(r'^ \["[^"]+","[^"]+","(\w+)","(\w+)"',html,re.M)
assert len(pairs)==9
images = set()
for a,b in pairs:
    assert sum(i!=j for i,j in zip(a.split('_'),b.split('_'),strict=True))==1
    images.update((a,b))
assert len(images)==12
bright = {}
for name in sorted(images):
    with Image.open(OUT/(name+'.png')) as im:
        assert im.format=='PNG' and im.size==(1440,900)
        gray = im.convert('L')
        assert gray.getextrema()[1]-gray.getextrema()[0]>50
        if name.startswith('North'):
            bright[name] = sum(gray.crop((300,330,660,501)).histogram()[210:])
            print(name,bright[name])
for top in ('cap','glass'):
    assert bright['North_low_trial_'+top]>2500
    assert bright['North_low_closed_'+top]<100
for side in ('trial','closed'):
    assert bright['North_high_'+side+'_glass']>20000
    assert bright['North_high_'+side+'_cap']<100
audit = json.loads((OUT/'audit.json').read_text(encoding='utf8'))
p = audit['STREAM']['paths']
assert p==audit['Zhonghua_Yuhua']['paths']
for side in ('trial','closed'):
    wall = p[side]['wall']
    assert wall['high']['top']==1923 and not wall['low'].get('top')
    assert wall['low'].get('west',0)==(277 if side=='trial' else 0)
assert p['trial']['sight']['west']==90 and p['trial']['roof_z'][1]==25.52
with (OUT/'west.csv').open(encoding='utf-8-sig') as f:
    assert len(list(csv.DictReader(f)))==248
print('PASS 12 PNGs, 9 single-variable pairs, north wall crop and west sightlines')
