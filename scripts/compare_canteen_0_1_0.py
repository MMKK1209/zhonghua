"""写食堂体育馆 0.1.0 的预览页。普通 Python：python scripts/compare_canteen_0_1_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Canteen_0_1_0'
SHOTS = [('PhotoCAir', '东北角，与航拍同机位', '七个凸窗、两排长窗、白框和锯齿屋面的位置由这张照片量。'),
         ('PhotoCExt', '西北角，与外观照片同机位', '挡在前面的走道和大楼梯在全校文件里。'),
         ('PhotoCNorthWest', '西面北段，与底层照片同机位', '横缝、色条、藕红窗框和竖片间距 0.60 m 由这张照片量。'),
         ('PhotoCSouth', '南面，与全景同机位', '斜墙三扇窗、两处凹廊、光伏板和天窗的位置由这张照片量。'),
         ('PhotoCCourtS', '训练馆西面，与球场侧照片同机位', '门套、窗、色条和走道下的百叶按 2026-05 的照片。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>食堂体育馆 0.1.0</title><style>{C.STYLE}</style><h1>食堂体育馆 0.1.0</h1><p>第一版单体，没有上一版可比。机位由照片反算，照片不入库。放进全校以后的前后对照见 <a href="../Campus_0_5_0/compare.html">全校 0.5.0</a>。</p>'
    for k, name, note in SHOTS:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '张')


if __name__ == '__main__':
    main()
