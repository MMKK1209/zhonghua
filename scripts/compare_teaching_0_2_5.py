"""写教学楼 0.2.5 的前后对照页。普通 Python：python scripts/compare_teaching_0_2_5.py。只用渲染图，照片不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_5'
SHOTS = [('PlanSouth', '南楼二层，剖切俯看', '北在上。上面是女厕，下面是男厕，中间小间是清洁间。'), ('PlanMiddle', '中楼二层，剖切俯看', '东边的柱子占去墙角，靠北一排的末间加宽。'),
         ('PlanNorth', '北楼二层，剖切俯看', '没有平面图，布置为推定。'), ('PlanGallery', '长廊二层，剖切俯看', '女厕做一个蹲位，由用户说明。'),
         ('SouthWomen', '南楼女厕', '两排各五个蹲位，两级台阶。'), ('SouthMen', '南楼男厕', '南墙五个小便器，西墙两个，相邻之间有隔板。'), ('SouthWash', '南楼女厕前室', '黑色石材台面，白色洗手盆。'),
         ('Stall', '隔间里面', '第二级台阶到门边，脚踏冲水。'), ('MiddleWomen', '中楼女厕', ''), ('MiddleMen', '中楼男厕', ''), ('NorthMen', '北楼男厕', ''), ('GalleryWomen', '长廊女厕', ''), ('GalleryMen', '长廊男厕', ''),
         ('Clean', '清洁间', '只贴墙砖、放拖把池。'), ('Entry', '南楼女厕门口', '标识牌的样式和位置为推定。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.4 与 0.2.5</title><style>{STYLE}</style><h1>教学楼：0.2.4 与 0.2.5 五层厕所</h1><p>左为 0.2.4，右为 0.2.5，机位和灯光相同；只有一张的是 0.2.5。灯光只为预览加的。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.2.4'), ('after', '0.2.5')) if (OUT/f'{t}_{k}.jpg').exists()]
        assert pics and pics[-1][0].startswith('after'), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
