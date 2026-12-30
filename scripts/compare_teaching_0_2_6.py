"""写教学楼 0.2.6 的前后对照页。普通 Python：python scripts/compare_teaching_0_2_6.py。只用渲染图，照片不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_6'
SHOTS = [('Gallery', '长廊二层饮水机间', '一台，靠东墙居中。五层相同。'), ('GalleryDoor', '从长廊看饮水机间', '为看清室内，门扇藏起来了。'), ('South', '南楼一层饮水间', '一台，靠北墙居中，正对门。'),
         ('SouthDoor', '从南外廊看饮水间', '为看清室内，门扇藏起来了。'), ('PlanGallery', '长廊二层饮水机间，剖切俯看', '北在上。'), ('PlanSouth', '南楼一层饮水间，剖切俯看', '北在上。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.5 与 0.2.6</title><style>{STYLE}</style><h1>教学楼：0.2.5 与 0.2.6 饮水机</h1><p>左为 0.2.5，右为 0.2.6，机位和灯光相同。灯光只为预览加的。</p>'
    for k, name, note in SHOTS:
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'
        for t, v in (('before', '0.2.5'), ('after', '0.2.6')):
            assert (OUT/f'{t}_{k}.jpg').exists(), (t, k)
            h += f'<img src="{t}_{k}.jpg" alt="{name}，{v}">'
        h += '</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
