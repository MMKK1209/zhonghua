"""写教学楼 0.2.4 的前后对照页。普通 Python：python scripts/compare_teaching_0_2_4.py。只用渲染图，照片不入库。"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_2_4'
SHOTS = [('PhotoYardWest', '南院西半边', '机位与 jx30 相同，站在南楼二层平台往北看。水渠、小路石板、踏步石和灯柱的位置都由这张照片量。'),
         ('PhotoSnowS', '南院东半边', '机位与雪景视频相同。平台、坐凳、长椅、两块立石和灯柱与视频对得上。'),
         ('PhotoSnowN', '北院西半边', '机位与 jx24、jx35 相同。平台、长椅和灯柱按这张照片，轮廓按卫星影像。'),
         ('PhotoYardEast', '北院东半边', '机位与 jx36 相同。石面坐凳、指示牌和灯柱按这张照片。'),
         ('SouthTop', '南院俯看', '上方是中楼。水面从西边一直连到平台。'), ('NorthTop', '北院俯看', '上方是北楼。水面从西边环形小路里连到平台。'),
         ('SouthWalk', '南院主铺装', '条石 0.25 × 0.75 m，长边朝南北。'), ('Channel', '水渠弯曲处', '外沿到外沿约 1.4 m。'), ('Bridge', '小路跨水', '石板搭过去，水从下面连通；北端是一条条隔开的条石。'),
         ('Deck', '水池和平台', '临水一侧是黑色石材侧面和木色栏杆。'), ('NorthWalk', '北院主路', '左边是二层斜柱平台。'), ('NorthDeck', '北院水池和两个平台', '种植区只有土面，植物先不建。')]
STYLE = 'body{font:16px/1.6 "Microsoft YaHei",sans-serif;margin:24px;max-width:1500px}.p{display:grid;grid-template-columns:1fr 1fr;gap:10px}img{width:100%}h2{margin:28px 0 6px;font-size:18px}p{margin:4px 0}'


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.2.3 与 0.2.4</title><style>{STYLE}</style><h1>教学楼：0.2.3 与 0.2.4 南北两个院子</h1><p>左为 0.2.3，右为 0.2.4，机位相同；只有一张的是 0.2.4。0.2.3 单体里没有院子地面。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.2.3'), ('after', '0.2.4')) if (OUT/f'{t}_{k}.jpg').exists()]
        assert pics and pics[-1][0].startswith('after'), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
