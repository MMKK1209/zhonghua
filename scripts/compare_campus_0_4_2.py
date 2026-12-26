"""写全校 0.4.2 操场的前后对照页。普通 Python：python scripts/compare_campus_0_4_2.py。只用渲染图，照片和视频截图不入库。"""
from pathlib import Path

import compare_campus_0_4_1 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_4_2'
SHOTS = [('DyCourts', '南三片球场，与视频 20.6 秒同机位', '场地 24.7 × 14 改成 27.4 × 15.1 m，绿色只铺到边线，间隔和四周是红色。球场灯跟着航拍改了位置。'),
         ('CourtsTop', '南三片球场俯看（左为东）', '东端线外留 1.5 m 红色塑胶，再往东离食堂预留还有 2.3 m。'),
         ('CourtsNorth', '北三片球场', '航拍只拍到一部分，尺寸照南三片。'),
         ('CourtEnd', '东端线', '篮球架底座前沿仍贴着端线。'),
         ('CourtSE', '东南角', '球场一角伸进南环路旁的斜坡，矮挡墙往外移，最高 0.85 m。'),
         ('Courts', '从主席台边看南三片', ''),
         ('HoopEastSide', '东侧篮球架', '篮球架没有改，只往东移 2.7 m。同一机位，所以看着远了。'),
         ('EdgeWest', '跑道西侧外缘', '最外道线以外补 1.1 m 红边和 0.15 m 浅色路缘。'),
         ('EdgeNorth', '西北弯道外缘', '后面是新补的高杆灯。'),
         ('EdgeSouth', '南弯道外缘', '总平面的红线离得很近，坡比实际陡。'),
         ('TrackN', '北弯道俯看（上为南）', '整条跑道往南 1.0 m，排球、羽毛球场线、球网和沙坑跟着移。'),
         ('DyStart', '东南角起跑区，与视频 10.8 秒同机位', '与跑道的相对位置没有变，机位也跟着南移 1.0 m，所以 0.4.1 那张看着偏。'),
         ('MastNW', '西北高杆灯', '新补，柱脚由视频 4.8 秒反算。'),
         ('MastW', '西侧高杆灯', '从跑道西侧移到小花园西北角外，差二十多米。'),
         ('DyGym', '器械区，与视频 4.8 秒同机位', '左边是新补的高杆灯。'),
         ('DyPath', '西侧步道，与视频 13.5 秒同机位', '道线和路缘之间现在有一条红边。'),
         ('DyGarden', '小花园与全场，与视频 27.0 秒同机位', ''),
         ('DyAll', '全场，与视频 30.0 秒同机位', ''),
         ('Stairs', '从跑道边看花园', '台阶没有改，平台被红边盖住一截，边石跟着收短。'),
         ('Aerial', '从西南看全场', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.4.1 与 0.4.2</title><style>{C.STYLE}</style><h1>全校：0.4.1 与 0.4.2 操场</h1><p>左为 0.4.1，右为 0.4.2，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.4.1'), ('after', '0.4.2'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
