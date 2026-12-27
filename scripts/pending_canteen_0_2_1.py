"""写食堂体育馆 0.2.1 的待核清单，编号沿用 0.2.0。普通 Python：python scripts/pending_canteen_0_2_1.py"""
import csv
from pathlib import Path

import pending_canteen_0_2_0 as old

ROOT = Path(__file__).resolve().parents[1]
ROWS = [list(r) for r in old.ROWS]
at = {r[0]: r for r in ROWS}
at['一层平面'][3:] = ['没有一层平面。用户 2026-12-26 说和二层基本一样；2026-12-27 说明二层门廊下面是室外平台，入口在二层主入口正下方', '隔墙、桌椅、窗口都照二层；新风机房的门按 2026-10 照片朝北', '一层平面或疏散图']
ROWS += [['一层北入口', 51, -67.8, '位置是用户说明；没有正对入口的照片', '四樘双开玻璃门、两边和西侧落地玻璃，都照二层', '站在平台上正对入口拍一张'],
         ['门前台阶', 55, -61.7, '用户说有几级台阶；总高 0.385 m 由约 2022 年照片反算，误差约 0.1 m', '三级，级高 0.128 m，沿整条边', '数一下几级，是整条边还是只有门前一段'],
         ['平台的灯', 55.5, -65, '用户要求装灯，没有照片', '十盏吸顶圆灯，样式照东北楼梯', '抬头拍一张'],
         ['北面的窗', 34, -60.5, '二层三扇的宽度由约 2022 年照片反算，整体偏东约 0.7 m，按方柱收回；一层只有 3 至 4 轴看得到是落地玻璃', '误差约 0.5 m；一层西边两扇照二层', '从 STREAM 前广场正对北面拍一张']]


def main():
    o = ROOT/'previews/Canteen_0_2_1/pending.csv'
    o.parent.mkdir(parents=True, exist_ok=True)
    with o.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([old.old.HEAD, *[(f'C{i:02}', *r) for i, r in enumerate(ROWS, 1)]])
    print('食堂', len(ROWS), '项')


if __name__ == '__main__':
    main()
