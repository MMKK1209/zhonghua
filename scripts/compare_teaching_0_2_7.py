"""写教学楼 0.2.7 的前后对照页。普通 Python：python scripts/compare_teaching_0_2_7.py。只用渲染图，照片不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_7'
SHOTS = [('Photo', '储物间，与 2024-11 实景相近的机位', '拆墙处的地面、墙砖、平顶、灯和空调照实景做。储物柜还没有做。'), ('Store', '南楼二层教室 1、2 之间的储物间', '从南门往北看。中间隔墙整道拆掉。'), ('StoreBack', '南楼二层教室 3、4 之间的储物间', '从北门往南看。'),
         ('PassSouth', '南楼二层楼梯间，从南走廊往北看', '通北面走廊的门和门边的墙打开。'), ('PassNorth', '南楼二层楼梯间，从北走廊往南看', '墙砖、涂料和吊顶接平。'), ('PassMiddle', '中楼二层楼梯间，从北走廊往南看', '三栋楼二至五层做法相同，一层不动。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.6 与 0.2.7</title><style>{STYLE}</style><h1>教学楼：0.2.6 与 0.2.7 储物间打通、楼梯间北侧打开</h1><p>左为 0.2.6，右为 0.2.7，机位和灯光相同。灯光只为预览加的。</p>'
    for k, name, note in SHOTS:
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'
        for t, v in (('before', '0.2.6'), ('after', '0.2.7')):
            assert (OUT/f'{t}_{k}.jpg').exists(), (t, k)
            h += f'<img src="{t}_{k}.jpg" alt="{name}，{v}">'
        h += '</div>'
    h += '<h2>二层平面</h2><p>从模型剖切，上为北。</p><div class="p">'+''.join(f'<img src="plan_2F_{v}.png" alt="二层平面，{v}">' for v in ('0.2.6', '0.2.7'))+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
