"""Check the V6.9 viewer, its render pairs, the walkthrough and the quoted figures (Pillow and ffprobe, no Blender)."""
import csv
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'previews/V6_9'
load = lambda name: json.loads((OUT/name).read_text(encoding='utf8'))
doc = (OUT/'compare.html').read_text(encoding='utf8')
keys = re.findall(r'^ \["(\w+)"', doc, re.M)
assert keys == ['Classroom', 'Front', 'Slogan', 'Corridor', 'Exit', 'Soffit', 'Platform', 'Bridge'], keys
for key in keys:
    pair = []
    for state in ('before', 'after'):
        with Image.open(OUT/f'{key}_{state}.png') as im:
            assert im.format == 'PNG' and im.size == (1440, 900)
            pair.append(im.convert('L'))
    change = ImageStat.Stat(ImageChops.difference(*pair)).mean[0]
    print(key, 'mean absolute grayscale change', round(change, 2))
    assert change > .3, (key, change)
assert not list(OUT.glob('draft_*.png'))
assert (OUT/'audit_STREAM.json').read_bytes() == (OUT/'audit_Zhonghua_Yuhua.json').read_bytes()
a, d = load('audit_STREAM.json'), load('diff.json')
assert not a['problems'] and not a['names_off_scheme'] and a['plates'] == a['plates_moving'] == 211
assert a['opening_guard']['widest_gap_m'] <= .11 and a['opening_guard']['lowest_top_m'] >= 1.095
assert max(a['worst_gap_mm'].values()) <= .02 and sum(a['fittings'].values()) == 611
assert d['STREAM']['added'] == d['Zhonghua_Yuhua']['added'] and d['STREAM']['finish_changed'] == d['Zhonghua_Yuhua']['finish_changed']
assert len(list(csv.reader((OUT/'pending.csv').open(encoding='utf-8-sig')))) == 28
info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', str(OUT/'Walk.mp4')],
                                 capture_output=True, text=True, check=True).stdout)['streams'][0]
assert (info['width'], info['height'], info['r_frame_rate']) == (960, 540, '15/1')
print('walk', info['nb_read_frames'], 'frames', info['duration'], 's')
for page in (OUT/'compare.html',):
    for path in re.findall(r'href="([^"#:]+)"', page.read_text(encoding='utf8')):
        assert (OUT/path).exists(), path
text = (ROOT/'PREVIOUS_VERSIONS.md').read_text(encoding='utf8')
section = text[text.index('## STREAM V6.9 '):text.index('## STREAM V6.8.9 ')]
for path in re.findall(r'\]\(([^)#:]+)\)', section):
    assert (ROOT/path).exists(), path
print('PASS', 2*len(keys), 'PNGs, walkthrough, viewer and PREVIOUS_VERSIONS.md links')
