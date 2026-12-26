"""写全校 0.5.1 的前后对照页。普通 Python：python scripts/compare_campus_0_5_1.py。只用渲染图，照片和视频截图不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_5_1'
SHOTS = [('PhotoCRun', '食堂西北角，与 2026-11-26 视频同机位', '电梯的位置、宽度和高度由这一帧反算。'), ('LiftSW', '新电梯，从西南看', '蓝色玻璃井道，灰白色顶帽。'), ('LiftGround', '电梯一层门口', '门朝北，朝 STREAM 中心。'), ('LiftSecond', '电梯二层小平台', '接 29.60 平台，照片里看不到，为推定。'), ('LiftThird', '电梯三层门口', '花槽断开一段，上面是横条雨棚。'),
         ('PhotoCFront', '红色楼梯，与 2026-05-09 照片同机位', '样式和分格按照片；尺寸按标高差收回约 9%，所以比照片略短。'), ('RedStair', '红色楼梯，从球场看', ''), ('RedFoot', '楼梯脚下', '石台、毛石挡墙和花坛土面，花没有建。'), ('SouthStair', '楼梯南面', ''), ('CanteenNW', '从行政楼前看食堂西面', ''), ('NightHall', '柱廊外看一层餐厅', ''), ('CanteenSW', '西南俯看', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.5.0 与 0.5.1</title><style>{C.STYLE}</style><h1>全校：0.5.0 与 0.5.1 新电梯和红色楼梯</h1><p>左为 0.5.0，右为 0.5.1，机位相同。餐厅室内见 <a href="../Canteen_0_2_0/compare.html">食堂 0.2.0</a>。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.5.0'), ('after', '0.5.1'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
