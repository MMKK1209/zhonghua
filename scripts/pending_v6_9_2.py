"""Write previews/V6_9_2/pending.csv: the V6.9 list with what V6.9.2 found. Plain Python.

Old numbers stay. P28 onwards are new. The state column says whether a source already shows how it should be.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://www.archiposition.com/items/20230106084609'
CHANGED = {
    'P12': ('平面有门，模型为实墙', '未改', '有平面依据，可直接按图改'),
    'P14': (None, None, '有平面依据，牵涉整座转梯，需先定范围'),
    'P15': ('实景有连续的细长采光带；窗台、分格和收口未知', '保留封闭屋面', f'照片能证明存在（{SITE}「天窗之下交错的天桥」），尺寸待定'),
    'P23': ('照片没有；二至四层平面画了隔间、便器和洗手台', '只做墙、地、顶', '布局有平面依据，样式待定')}
NEW = [  # floor, object, x, y, z, open question, present state, evidence
    ('外立面', '北面二至四层窗墙与竖片', 40.0, 59.8, 15.0, '实景竖片之间有浅色实墙和窄长窗，三层平面竖片为斜向、成组；模型为等距直片加整面玻璃', '底层已补灰砖，上部未改',
     f'有照片和平面，会牵动楼梯间、卫生间和教室外窗（{SITE}「活泼的出挑界面」）'),
    ('外立面', '东、北两面檐口断面', 78.5, 30.0, 25.5, '没有这两面的立面图和近照', '沿用南面断面', '东、北立面图或近照'),
    ('外立面', '南面东侧两跨竖片', 62.0, 0.5, 18.0, '照片被树遮挡，片数和间距看不全', '按西侧两跨的规律排 18 片和 21 片', '无遮挡的正面照片'),
    ('3F', '露台地面、栏板孔径和筒灯', 17.0, 0.5, 13.66, '照片看不到地面，孔径和灯位看不清', '石材铺地，孔径 12 mm、孔距 20 mm，16 盏筒灯', '露台近照'),
    ('1F', '南门厅前段平顶', 43.6, 7.0, 8.4, '没有南门厅室内照片', '走廊同款白色平顶，无灯具', '南门厅照片'),
    ('外立面', '藕红色铝板颜色', 17.0, -3.0, 15.0, '实景比模型更灰、更浅', '用户 2026-12-24 决定保持现状，涉及红框、转窗和外梯', '无需资料，除非用户改变决定'),
    ('外立面', '挑出体块底面标高', 5.0, 2.0, 13.12, '南立面图标 8.400，模型约 8.96', '未改', '有立面图依据，需核对二层窗高后定'),
    ('全楼', '中庭大阶梯东侧木格栅、天窗横梁、南缘木色窗框', 48.0, 28.0, 14.0, '与实景有出入', '未改', f'有照片，建议下一批处理（{SITE}「STREAM学习中心中庭」）')]


def main():
    old = list(csv.DictReader((ROOT/'previews/V6_9/pending.csv').open(encoding='utf-8-sig')))
    out = ROOT/'previews/V6_9_2'
    out.mkdir(parents=True, exist_ok=True)
    for r in old:
        what, now, need = CHANGED.get(r['编号'], (None, None, None))
        r['待核内容'], r['现状'], r['需要的资料'] = what or r['待核内容'], now or r['现状'], need or r['需要的资料']
    for i, (fl, name, x, y, z, what, now, need) in enumerate(NEW, len(old)+1):
        px, py = round(394.5+(x-.48)*130.4/9.6), round(938.5-(y-20.70)*130.4/9.6)
        old.append(dict(zip(old[0], (f'P{i:02}', fl, name, x, y, z, px, py, what, now, need))))
    with (out/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, list(old[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(old)
    print('PENDING', len(old), 'items')


if __name__ == '__main__':
    main()
