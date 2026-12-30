"""写教学楼 0.2.8 的前后对照页。普通 Python：python scripts/compare_teaching_0_2_8.py。只用渲染图，照片不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_8'
SHOTS = [('Photo', '储物间，与 2024-11 实景相近的机位', '左墙四组并排，隔开再一组；右墙四组。照片里的桌椅和水杯架按用户决定没有放。'), ('Store', '南楼二层，高三(4)班和高三(5)班之间', '从南门往北看。这一间的柜门可以单独打开。'), ('StoreBack', '南楼二层，教室 3、4 之间', '从北门往南看。这一间和其余 28 间的柜门是关闭的。'), ('Near', '关闭的一间，近看', '外观与可打开的相同。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.7 与 0.2.8</title><style>{STYLE}</style><h1>教学楼：0.2.7 与 0.2.8 储物间的储物柜</h1><p>左为 0.2.7，右为 0.2.8，机位和灯光相同。灯光只为预览加的。</p>'
    for k, name, note in SHOTS:
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'
        for t, v in (('before', '0.2.7'), ('after', '0.2.8')):
            assert (OUT/f'{t}_{k}.jpg').exists(), (t, k)
            h += f'<img src="{t}_{k}.jpg" alt="{name}，{v}">'
        h += '</div>'
    assert (OUT/'after_Doors.jpg').exists()
    h += '<h2>可打开的一间，转开几扇柜门</h2><p>只在预览里转开，文件里都关着。</p><div class="p"><img src="after_Doors.jpg" alt="转开几扇柜门，0.2.8"></div>'
    h += '<h2>二层平面</h2><p>从模型剖切，上为北。</p><div class="p"><img src="../Teaching_0_2_7/plan_2F_0.2.7.png" alt="二层平面，0.2.7"><img src="plan_2F_0.2.8.png" alt="二层平面，0.2.8"></div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
