"""写全校 0.8.3 的前后对照页。普通 Python：python scripts/compare_campus_0_8_3.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_3'
SHOTS = [('WestAir', '从西门上方看', '17、18、19 号路原来是铺装和坡地，照片里是沥青路；花坛只有土面。'), ('WestLoop', '进西门往里看', ''), ('Road17', '行政楼北面往东看', '南边原来按总平面留了停车位的位置，照影像改成花坛。'), ('Steps', '教学楼西南角台阶', '四个踏面，级高 0.17 是按标高推的。'),
         ('Road19', '地库坡道和行政楼之间', ''), ('Paver', '镂空植草砖', '砖型按常见尺寸推定。'), ('Box', '黄框', '“车道”“占用”由照片认出，其余按常见写法补。'), ('Road1', '教学楼西面往北看', ''), ('CornerNW', '西北转角', ''),
         ('Road3', '北门里面往北看', ''), ('Road4', '教学楼和 STREAM 之间往北看', '右边花坛是用户说明的；左边铺地为推定。'), ('Road4South', '4 号路往南看，接 17 号路', '转角处净宽约 2.9 m。'), ('Road6', 'STREAM 东面', '只有卫星影像，误差约 1.5 m。'), ('CanteenAir', '食堂东门上方', ''),
         ('Road7', '食堂东路往北看', ''), ('Grid', '食堂东门外网格线', '中间的字看不清，没有写。'), ('Kerb', '路缘石和平石', '尺寸按近照估。'), ('PhotoDWest', '与约 2022 年南面航拍同机位', '照片在这一带比模型偏东约 0.2 m。'),
         ('PhotoDEast', '与约 2022 年食堂东航拍同机位', '这副机位在这里偏 3 至 5 m，只比样子。'), ('PhotoDNorth', '与约 2022 年北面航拍同机位', '偏约 1 m，只比样子。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.8.2 与 0.8.3</title><style>{C.STYLE}</style><h1>全校：0.8.2 与 0.8.3 教学区内部道路</h1><p>左为 0.8.2，右为 0.8.3，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.8.2'), ('after', '0.8.3'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
