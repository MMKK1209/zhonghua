"""STREAM surface profiles. Distances in metres, linear colour, no external textures."""
import bpy

UV = 'V64_Surface'
PITCH = 1.6
# Original asset names and picture-specific variants are part of the older scripts' API.
PROFILES = {
    '木饰面': ('座板灰褐', '扶手暖木', '格栅浅蜜', '橡木座面', '浅木围板'),
    '玻璃': ('玻璃', '通透栏板', '夹层栏板', '雾面栏板', '天窗透光面', '抽气罩透明罩'),
    '混凝土': ('主楼板 · 白模', '桥梯 · 白模'),
    '水磨石': ('水磨石', '中庭细粒地坪'),
    '石材': ('细粒踏面', '石材', '花岗岩', '石板', '墙砖', '面砖', '灰砖'),
    '涂料': ('涂料', '白色分缝饰面', '白色平整饰面', '石膏', '哑光平板', '门套', '涂层',
           '喷涂', '喷粉', '喷塑', '烤漆', '氟碳', '白模', '深灰铝型材', '窗框', '檐底',
           '分缝面板', '暗玫瑰', '折边与侧板', '搪瓷板', '藏蓝', '赭黄', '屏框深灰', '石墨灰'),
    '金属': ('铝', '拉丝', '不锈钢', '金属', '银灰', '黄铜', '五金', '钢丝', '螺钉'),
}
KEEP_UV = {'课堂屏显 · 远山', '键盘 · 键帽', '课桌椅_孔纹'}
SPLIT = {'石膏 | 暖白', '石膏 | 背衬', '灰砖 | 深灰', '金属 | 折板', '石材 | 铺地'}
# Only merge equivalent finishes, never merge separately marked assets.
ALIASES = {'V5 | 拉丝金属': '南立面 | 拉丝不锈钢',
           'V6.2.1 | 阴缝': 'V6.1 | 内凹阴缝',
           'V5 | 阴缝': 'V6.1 | 内凹阴缝'}


def family(name):
    return next((key for key, words in PROFILES.items() if any(w in name for w in words)), '专项')


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def finish(m):
    name = m.name
    kind = m['V681 类别'] = family(name)
    nt = m.node_tree
    bs = bsdf(m)
    inp = bs.inputs
    rough = inp['Roughness'].default_value
    metal = inp['Metallic'].default_value
    link = nt.links.new

    def node(key, x, y):
        n = nt.nodes.new('ShaderNode'+key)
        n.location = (x, y)
        return n

    def uv():
        n = node('UVMap', -1380, -240)
        n.uv_map = UV
        return n.outputs[0]

    def variation(source, low, high, amplitude):
        remap = node('MapRange', -370, -100)
        link(source, remap.inputs[0])
        for i, value in enumerate((low, high, rough+amplitude, rough-amplitude), 1):
            remap.inputs[i].default_value = value
        link(remap.outputs[0], inp['Roughness'])

    def bump(source, depth, strength):
        b = node('Bump', -120, -360)
        b.inputs['Distance'].default_value = depth
        b.inputs['Strength'].default_value = strength
        link(source, b.inputs['Height'])
        link(b.outputs[0], inp['Normal'])

    mapping = '常量'
    if kind == '专项':
        if any(n.type == 'TEX_IMAGE' for n in nt.nodes):
            mapping = '图案专用原 UV'
    else:
        metal = float(kind == '金属')
        inp['IOR'].default_value = 1.5
        inp['Specular IOR Level'].default_value = .5
    if kind == '玻璃':
        # Thin panes keep a straight-through shadow ray. Preserve tinted edge faces.
        edge = '端面' in name
        rough = .18 if edge else .32 if '雾面' in name else .095 if '罩' in name else .045
        inp['IOR'].default_value = 1.52
        inp['Transmission Weight'].default_value = .28 if edge else 1.
        if not edge and '玻璃泡' not in name:
            inp['Base Color'].default_value = (.966, .987, .991, 1)
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            for n in list(nt.nodes):
                if n not in (bs, out):
                    nt.nodes.remove(n)
            bs.location, out.location = (0, 0), (650, 80)
            path = node('LightPath', -360, 550)
            clear = node('BsdfTransparent', 20, 210)
            clear.inputs[0].default_value = (.973, .989, .993, 1)
            mix = node('MixShader', 380, 130)
            link(path.outputs['Is Shadow Ray'], mix.inputs[0])
            link(bs.outputs[0], mix.inputs[1])
            link(clear.outputs[0], mix.inputs[2])
            link(mix.outputs[0], out.inputs['Surface'])
            if '天窗' in name:
                inp['Emission Strength'].default_value = 0
    elif kind == '涂料':
        rough = .64 if any(k in name for k in ('涂料', '白模', '石膏')) else max(.32, min(.52, rough))
    elif kind == '金属':
        rough = .39 if '拉丝' in name else max(.27, min(.45, rough))
    elif kind == '混凝土':
        rough = .83
        inp['Base Color'].default_value = (.50, .495, .48, 1)
    elif kind == '水磨石':
        rough = .44
    elif kind == '木饰面':
        inp['Coat Weight'].default_value = .14 if '扶手' in name else .065
        inp['Coat Roughness'].default_value = .31
    elif kind == '石材':
        rough = .36 if '墙砖' in name else max(.42, min(.76, rough))

    tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None)
    if tex and tex.image.name not in KEEP_UV:
        tile = '墙砖' in name
        repeat = 1.2 if tile else PITCH
        mapping = f'{UV} · {repeat:g} m'
        m['纹理密度 px/m'] = round(tex.image.size[0]/repeat, 3)
        if not tex.inputs[0].is_linked:
            src = uv()
            if tile:
                scale = node('VectorMath', -1160, -215)
                scale.operation = 'SCALE'
                scale.inputs['Scale'].default_value = PITCH/repeat
                link(src, scale.inputs[0])
                src = scale.outputs[0]
            tex.location = (-925, 355)
            link(src, tex.inputs[0])
        # Retain the photograph-led colour remaps and axis-aware grain in the atrium.
        if inp['Roughness'].is_linked:
            remap = inp['Roughness'].links[0].from_node
            remap.inputs[3].default_value = rough+.055
            remap.inputs[4].default_value = rough-.055
        else:
            lum = node('RGBToBW', -590, -120)
            link(tex.outputs[0], lum.inputs[0])
            h = lum.outputs[0]
            variation(h, .45 if tile else .2, .72 if tile else .85, .065 if tile else .055)
            if not inp['Normal'].is_linked:
                bump(h, .002 if tile else .00028, .42)
                inp['Normal'].links[0].from_node.invert = tile
        for n in nt.nodes:
            if n.type == 'BUMP' and not tile:
                n.inputs['Strength'].default_value = .44
                n.inputs['Distance'].default_value = .00016 if kind == '木饰面' else .00032
    elif kind in ('混凝土', '涂料', '石材', '金属'):
        if any(n.type == 'TEX_BRICK' for n in nt.nodes):
            mapping = '保留原建筑砖缝方向与模数'
        else:
            mapping = UV+' · 1.6 m'
            if '矿物涂料' in name:
                for n in list(nt.nodes):
                    if n.type in ('BUMP', 'TEX_NOISE', 'TEX_COORD'):
                        nt.nodes.remove(n)
            # Noise length scale, relief (mm), roughness modulation.
            period, depth, amp = {'涂料': (.006, .065, .035), '混凝土': (.052, .65, .095),
                                  '金属': (.004, .026, .048), '石材': (.012, .32, .06)}[kind]
            src = uv()
            if '拉丝' in name:
                stretch = node('VectorMath', -1140, -240)
                stretch.operation = 'MULTIPLY'
                stretch.inputs[1].default_value = (2.8, .046, 1)
                link(src, stretch.inputs[0])
                src = stretch.outputs[0]
            noise = node('TexNoise', -860, -230)
            noise.noise_dimensions = '2D'
            noise.inputs['Scale'].default_value = PITCH/period
            noise.inputs['Detail'].default_value = 2
            link(src, noise.inputs[0])
            variation(noise.outputs[0], .24, .76, amp)
            bump(noise.outputs[0], depth*.001, .33)
            if kind == '混凝土':
                tint = node('ValToRGB', -400, 240)
                for i, c in enumerate((.37, .61)):
                    tint.color_ramp.elements[i].color = (c, c*.985, c*.96, 1)
                link(noise.outputs[0], tint.inputs[0])
                link(tint.outputs[0], inp['Base Color'])
    m['映射说明'] = mapping
    m['V681 依据'] = '沿用 V6.4、V6.7 可见色调与分格。光学参数、纹理尺度和基层材种为视觉估算。'
    m.roughness = inp['Roughness'].default_value = rough
    m.metallic = inp['Metallic'].default_value = metal
    if not inp['Base Color'].is_linked:
        m.diffuse_color = inp['Base Color'].default_value
