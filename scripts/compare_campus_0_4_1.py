"""写全校 0.4.1 操场的前后对照页。普通 Python：python scripts/compare_campus_0_4_1.py。只用渲染图，照片和视频截图不入库。"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_4_1'
SHOTS = [('HoopEastSide', '东侧篮球架，侧面', '鹅颈式，箱形底座，两根后拉杆。按 2024-12-15 的侧面照片做。底座前沿贴着端线。'),
         ('HoopEast', '东侧篮球架，正面', '透明篮板、白色内框，下沿和立柱包深绿软垫。'),
         ('HoopWest', '西侧篮球架', '式样不变，改成一根粗下臂加交叉弯管。'),
         ('Courts', '南三片篮球场', '两侧篮球架式样不同；灯杆下段加了软垫。'),
         ('GardenTop', '小花园俯看（上为西）', '轮廓、种植池、树池和三色弧带重描。0.4.0 西边的缺口其实是树冠，已取消。'),
         ('GardenIn', '花园里看台阶', '10 级，每级高 0.15 m。级数按 1.5 m 高差推算，没有核实。'),
         ('Stairs', '从跑道边看花园', '坡道换成砖石台阶，两侧斜面边石。'),
         ('GardenWall', '小花园南边矮墙', '视频里只看到白色端头和墙身，做法照西侧步道的坐凳墙。'),
         ('DyGarden', '小花园与全场，与视频 27.0 秒同机位', '没有加镜头畸变，画面边缘差几个像素。顶棚是 2025 年加的，视频里还没有。'),
         ('DyGym', '器械区，与视频 4.8 秒同机位', '七组器械、两片肋木、三色地面、紫色步道和坐凳墙。'),
         ('GymIn', '器械区里', '每根立柱的位置由视频反算。'),
         ('DyPath', '西侧步道，与视频 13.5 秒同机位', '步道重描，加坐凳墙和步道灯。'),
         ('Path', '西侧步道', '坐凳墙高 0.46 m。'),
         ('DyStart', '东南角起跑区，与视频 10.8 秒同机位', '八条直道画到南端，端线、两条起跑线、道次数字。'),
         ('Garden', '西南角', '北端小路接上西侧步道，南侧小路接到跑道边。'),
         ('Aerial', '从西南看全场', '')]
STYLE = 'body{font:16px/1.6 "Microsoft YaHei",sans-serif;margin:24px;max-width:1500px}.p{display:grid;grid-template-columns:1fr 1fr;gap:10px}img{width:100%}h2{margin:28px 0 6px;font-size:18px}p{margin:4px 0}'


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.4.0 与 0.4.1</title><style>{STYLE}</style><h1>全校：0.4.0 与 0.4.1 操场</h1><p>左为 0.4.0，右为 0.4.1，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.4.0'), ('after', '0.4.1')) if (OUT/f'{t}_{k}.jpg').exists()]
        assert pics and pics[-1][0].startswith('after'), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
