"""Save the V6.8.3 pair with matching inspection cameras and evidence notes only."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_3 import ROOT, STEMS, NEW as OLD, read, path
from stream_v6_4 import camera

NEW = 'V6_8_4'
OUT = ROOT/'previews'/NEW
SKY = 'GEO-STREAM · 天窗 · 双坡采光槽'
ROOF = 'GEO-STREAM · 折板屋面 · 斜脊与双层檐口'
WELL = 'GEO-V5 4F | 天窗 · 回廊顶面与采光井下口'
RIB = 'GEO-V5 4F | 天窗 · 斜脊和横肋'
PREFIX = 'V6.8.4 | '
SHOTS = {
    'North': ((41.8,20,19.78), (41.8,46,24.35),19),
    'West': ((36.5,29.5,19.78), (29.25,34.5,25.4),24),
    'Eaves': ((23.6,23,29.4), (29.25,29.4,25.65),28),
}
NOTES = {
    SKY: '按南侧向北对景，照片左侧有分格亮带。模型西侧 X=29.25 m 为 31 段实板。位置和尺寸待详图，侧窗仅作独立渲染试验。',
    ROOF: '西侧折板向北升高。核对侧窗时须同时检查外侧板面和凸起接缝。屋面模型图 60 未给出窗台标高。',
    WELL: 'V5 井下口与上部采光槽分属两个对象。左侧带窗见剖透视 41，不能据此确定净高或窗扇数量。',
    RIB: '两坡玻璃之间有斜脊，横肋可截断直射光。与西侧亮带分开核对。'
}
PHOTO = 'https://s.lingganlb.com/db/eda15e5776aab0ea502a0d5cc8f524.jpg'
SECTION = 'https://s.lingganlb.com/8c/609859c4f3087ab89828ad1d76b854.jpg'
MODEL = 'https://s.lingganlb.com/e5/7ca268d48fe3d73d8a629e99cf7392.jpg'


def build(stem):
    s = read(stem, OLD)
    assert s.unit_settings.system == 'METRIC' and s.unit_settings.scale_length == 1
    for label, args in SHOTS.items():
        cam = camera(label+'684', *args)
        cam.name = cam.data.name = PREFIX+label
        cam['用途'] = '四层采光井复查。模型内沿用原始照明，受控对照见 previews/V6_8_4。'
    for name, note in NOTES.items():
        s.objects[name]['V6.8.4 采光复查'] = note
    s.name = stem+' V6.8.4'
    s['版本'] = PREFIX+'四层采光井及西侧遮挡复查'
    bpy.data.texts.new('关于模型 | V6.8.4').write(
        '整楼视图层，North 向北对景，West 仰看西侧，Eaves 查看外侧折板。\n'
        '保留 V6.8.3 全部几何和照明。试验侧窗不作为实测构造写入模型。\n'
        +'\n'.join(NOTES.values())+'\n侯博文摄 34 '+PHOTO+'\n剖透视 41 '+SECTION+'\n屋面模型 60 '+MODEL)
    s.render.filepath = '//../../previews/V6_8_4/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in STEMS:
        build(stem)
