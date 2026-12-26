"""写全校 0.5.0 的前后对照页。普通 Python：python scripts/compare_campus_0_5_0.py。只用渲染图，照片和视频截图不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_5_0'
SHOTS = [('CanteenAir', '东北俯看', '原来是橙色的预留块。'), ('CanteenSW', '西南俯看', '食堂、训练馆、西侧走道和重做的主席台。'), ('CanteenNW', '从行政楼前看食堂西面', '台阶改到平面上的位置，往东移约 0.8 至 1.1 m。'),
         ('NWStair', '西北台阶', '三跑 10、9、8 级，外侧有花槽。'), ('WestWalk', '西侧二层走道', '花槽里只有土面，垂挂的植物先不建。'), ('Arcade', '走道下的柱廊', '柱间是石座木面坐凳。'), ('Lockers', '走道下敞开处', '储物柜和两个消火栓按 2026-05 照片。'),
         ('GymWest', '训练馆西面', '深红百叶、卷帘、门套和馆牌。'), ('SouthStair', '走道南端楼梯', '2022 年还没有，按 2024 年以后的照片做。'), ('GymSouth', '训练馆南面', '斜墙、两处凹廊和独立柱。'), ('Loggia', '西南凹廊', '草坡标高为推定。'),
         ('EastRoad', '东侧路', '七个凸窗、后勤平台和坡道。'), ('EastYard', '后勤入口', '台阶原来伸进了墙里，按平面移到墙外。'), ('Porch', '食堂主入口', '从广场 29.60 上四级。'), ('Deck3F', '34.60 走道', '走道通到三层。'), ('DeckJoin', '走道西南角', '补上了原来敞开的缺口。'),
         ('Stage', '主席台，从北三片球场看', '七级台阶，三根斜柱撑膜顶。'), ('StageWest', '主席台，从足球场看', '西边是弧形，外面一圈花带。'), ('StageTop', '主席台俯看（上为南）', '不再和走道相连。'), ('Roof', '屋面', '八道梁之间是朝北的竖窗。'),
         ('DyCourts', '南三片球场，与视频 20.6 秒同机位', ''), ('DyAll', '全场，与视频 30.0 秒同机位', ''), ('Aerial', '从西南看全场', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.4.2 与 0.5.0</title><style>{C.STYLE}</style><h1>全校：0.4.2 与 0.5.0 食堂体育馆和主席台</h1><p>左为 0.4.2，右为 0.5.0，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.4.2'), ('after', '0.5.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
