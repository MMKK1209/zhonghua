"""写全校 0.8.11 与行政楼 0.2.2 的前后对照页。普通 Python：python scripts/compare_campus_0_8_11.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

ROOT = Path(__file__).resolve().parents[1]
OUT, VEG = ROOT/'previews/Campus_0_8_11', ROOT/'previews/Campus_Vegetation_0_3_8'
SHOTS = [('Photo', '北面，与正面照片同机位', '左边是东。原照片在仓库外 references/行政楼/xz01。'), ('Path', '小路正对新门', ''), ('Door', '北面中间的门', '双扇玻璃门由用户确认；两侧固定玻璃和台阶为推定。'),
         ('Air', '俯看小路和花坛', '小路对准新门，路口带圆角。'), ('Windows', '三、四层窗和竖片', '竖片加宽到 0.21 m；窗改为 3:4:3，中间两扇推拉，下格后面有栏杆。'), ('Second', '二层窗', '加深灰窗套，开启扇都在东侧。')]
PLANTS = [('Photo', '带植被，与照片同机位', ''), ('Air', '带植被，俯看', '小路两侧地被重新裁边，一棵香樟往东让 1 m。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>行政楼北面：0.2.1 与 0.2.2</title><style>{C.STYLE}</style><h1>行政楼北面：0.2.1 与 0.2.2（全校 0.8.10 与 0.8.11）</h1><p>左为改前，右为改后，机位相同。北面背光，曝光比其他对照图高 1.5 档。</p>'
    for root, shots, rel in ((OUT, SHOTS, ''), (VEG, PLANTS, '../Campus_Vegetation_0_3_8/')):
        for k, name, note in shots:
            pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '改前'), ('after', '改后'))]
            assert all((root/p).exists() for p, _ in pics), k
            h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{rel}{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS)+len(PLANTS), '组')


if __name__ == '__main__':
    main()
