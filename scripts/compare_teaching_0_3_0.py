"""写教学楼 0.3.0 的前后对照页。普通 Python：python scripts/compare_teaching_0_3_0.py。只用渲染图，视频画面不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_3_0'
SHOTS = [('PhotoN', '二层北院，与 2026-09 视频 219.68 秒相同的机位', '绿墙灰裙换成整面浅色墙；两门之间加横屏和两个呼梯盒；南边一樘门南移 0.15 m。'), ('PhotoS', '二层南院，与视频 217.22 秒相同的机位', '横屏在门南侧，呼梯盒在门北侧；墙面退到边梁外侧，栏板从它前面过。'),
         ('North', '北院正面', ''), ('South', '南院正面', '门中线北移 0.40 m，净宽由 0.90 改为 1.05 m。')]
ONLY = [('Open', '开着门看轿厢', '左右和背面是玻璃，外面是原有的蓝玻璃井道。'), ('Car', '轿厢里看门', '门和门所在的一面是不锈钢。'), ('Ride', '轿厢停在二、三层之间', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.9 与 0.3.0</title><style>{STYLE}</style><h1>教学楼：0.2.9 与 0.3.0 活动电梯和电梯厅墙面</h1><p>左为 0.2.9，右为 0.3.0。灯光和曝光只用于预览。</p>'
    for k, name, note in SHOTS:
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'
        for t, v in (('before', '0.2.9'), ('after', '0.3.0')):
            assert (OUT/f'{t}_{k}.jpg').exists(), (t, k)
            h += f'<img src="{t}_{k}.jpg" alt="{name}，{v}">'
        h += '</div>'
    for k, name, note in ONLY:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p"><img src="after_{k}.jpg" alt="{name}，0.3.0"></div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
