"""Write previews/V6_9_3/pending.csv: the V6.9.2 list with what V6.9.3 found. Plain Python. Old numbers stay, P36 onwards are new."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEW = [  # floor, object, x, y, z, open question, present state, needed
    ('外立面', '南平台东端', 77.8, 0.5, 9.0, '图上接天桥，天桥未建，约 10 m 宽的平台边没有护栏', '用户 2026-12-24 决定保持原样，不加临时护栏', '建天桥时一并处理'),
    ('2F', '通往南平台的四樘双开门', 41.4, 9.4, 9.0, '室内 34.75，平台 34.60，图上没画怎么过渡', '门外直接下一级 0.15 m，石材踢面', '门口近照'),
    ('外立面', '转梯底部', 44.7, 7.9, 9.0, '平台降低后与首级差 0.31 m', '底部补一级 0.15 m', '转梯近照或剖面'),
    ('外立面', '南平台花槽', 15.0, -5.0, 9.4, '平面只有宽度，照片看不到槽深和内沿高度', '内沿高 0.45 m，土面低 0.07 m，绿篱未建', '平台上的照片或节点图'),
    ('外立面', '南平台排水带', 15.0, -4.2, 9.0, '二层平面在花槽内侧画了约 0.63 m 宽、带地漏的一条', '未建，按平地铺石材', '平台地面照片'),
    ('外立面', '南平台铺地', 30.0, 1.0, 9.0, '没有平台地面照片', '沿用三层露台石材，1.2 × 0.6 m', '平台地面照片'),
    ('外立面', '南平台台上柱', 10.06, 4.44, 11.0, '七根柱位有平面，外包尺寸看不准', '0.90 m 方柱，与红框下方柱相同', '柱子近照或尺寸'),
    ('外立面', '西侧大楼梯花槽南段', -1.1, -15.8, 5.6, '平面上花槽在 31.05 平台上继续向南约 4 m，平台边另有花槽和栏杆', '花槽止于第一级，平台边敞开', '有平面和照片，建报告厅屋面时一并做')]


def main():
    old = list(csv.DictReader((ROOT/'previews/V6_9_2/pending.csv').open(encoding='utf-8-sig')))
    out = ROOT/'previews/V6_9_3'
    out.mkdir(parents=True, exist_ok=True)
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
