"""写全校 0.4.0 操场的前后对照页。普通 Python：python scripts/compare_campus_0_4_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_4_0'
SHOTS = [('Aerial', '从西南看全场', '右下是顶棚网球场，左下角外是小花园的坡道。橙色是还没建的食堂体育馆预留位置。'),
         ('AerialEast', '从东北看全场', '六片篮球场对齐，中间的主席台这一版没有动。'),
         ('PhotoStairs', '平台往南', '机位与照片 cc03 相同（2025-11）。跑道外圈、篮球架、草坪角、球门、顶棚都由这张照片核对。'),
         ('PhotoStairsWest', '平台往西南', '机位与照片 cc04 相同（2025-11）。球网、西侧球门、沙坑和西侧高杆灯由这张照片量。前面的栏杆属于行政楼平台。'),
         ('Courts', '南三片篮球场', '绿色场地、红色禁区。左边是主席台原有的台阶。'),
         ('Garden', '西南角小花园（粗略）', '比操场低 1.5 m，从跑道边走坡道下去。只有卫星影像，只做了铺地、种植池土面和高差。'),
         ('Track', '东直道', '八道，内侧有排水缝。'), ('Pitch', '草坪往南', '深浅条带东西向，每条约 4.1 m。'), ('Tennis', '顶棚网球场', '桁架、膜顶、4 m 高围网。'), ('TennisIn', '网球场里', '标准场地尺寸。'),
         ('CourtsTop', '篮球场俯看', '六片的端线在同一条直线上。'), ('Hoop', '篮球架', '立柱高 3.9 m，由照片反算。'), ('Nets', '北半圆的球网', '两副排球网、两副羽毛球网。'), ('Gym', '西北角器械', '种类和颜色按照片，件数和间距为推定。')]
STYLE = 'body{font:16px/1.6 "Microsoft YaHei",sans-serif;margin:24px;max-width:1500px}.p{display:grid;grid-template-columns:1fr 1fr;gap:10px}img{width:100%}h2{margin:28px 0 6px;font-size:18px}p{margin:4px 0}'


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.3.5 与 0.4.0</title><style>{STYLE}</style><h1>全校：0.3.5 与 0.4.0 操场</h1><p>左为 0.3.5，右为 0.4.0，机位相同；只有一张的是 0.4.0。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.3.5'), ('after', '0.4.0')) if (OUT/f'{t}_{k}.jpg').exists()]
        assert pics and pics[-1][0].startswith('after'), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
