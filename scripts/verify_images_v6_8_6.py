"""Check the local viewer, render pairs, coverage plot and measurements (Pillow)."""
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageChops

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_6'
doc = (OUT/'compare.html').read_text(encoding='utf8')
keys = re.findall(r'^ \["(\w+)"',doc,re.M)
assert keys==['Corner','F2','F3','F4W','F4C','F4E','North']
for key in keys:
    pair=[]
    for state in ('before','after'):
        with Image.open(OUT/f'{key}_{state}.png') as im:
            assert im.format=='PNG' and im.size==(1440,900)
            pair.append(im.convert('L'))
    assert ImageChops.difference(*pair).getbbox()
report = json.loads((OUT/'audit.json').read_text(encoding='utf8'))
r = report['STREAM']
assert r==report['Zhonghua_Yuhua'] and r['contact_checks']==37 and r['worst_error_mm']<.1
with (OUT/'edges.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
assert len(rows)==10
groups = [g for g in ET.parse(OUT/'coverage.svg').iter('{http://www.w3.org/2000/svg}g') if 'transform' in g.attrib]
assert len(groups)==10
for row,chart in zip(rows,groups):
    for field,color in zip(('slab','bridge_extra','fascia_extra','uncovered'),('#9ed4c9','#90b4eb','#edbe70','#f57762')):
        assert int(row[field])==sum(int(seg.attrib['width']) for seg in chart if seg.attrib['fill']==color)
for a,b in zip(r['before'],r['after']):
    assert a['slab']==b['slab'] and not b['uncovered']
    assert str(a['metal_triangles']+a['glass_triangles'])+' → 0' in doc
    assert b['metal_triangles']==b['glass_triangles']==0
print('PASS 14 PNGs, seven pairs, two buildings, ten projection maps and five joints')
