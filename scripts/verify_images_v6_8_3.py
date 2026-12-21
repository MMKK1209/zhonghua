"""Verify saved comparison assets and their displayed medians. Run with Python + Pillow."""
from pathlib import Path
import statistics
from PIL import Image

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_3'
html = (OUT/'compare.html').read_text(encoding='utf8')


def gray(path):
    with Image.open(path) as im:
        assert im.size == (1440,900) and im.format == 'PNG'
        # x 20–80%, y 40–90% from the top. Includes foreground objects and the floor.
        data = im.crop((288,360,1152,810)).convert('L').tobytes()
    return statistics.median_high(data)


for key in ('1F_N2','2F_W1','3F_N2','4F_E1','4F_Atrium','Sky'):
    values = [gray(OUT/f'{key}_{mode}.png') for mode in ('day','lit')]
    line, = (s for s in html.splitlines() if s.startswith(' ["'+key+'"'))
    assert ' → '.join(map(str,values)) in line and values[1] >= values[0]
    print(key, *values)
for key in ('D03','D50'):
    for mode in ('before','after'):
        assert gray(OUT/f'{key}_{mode}.png') > 0
print('PASS 16 PNGs and 6 pairs of image medians')
