"""atb_gb01：虚构双包点灰盒。平面为原创，不对应真实校区的任何楼层或动线。"""
from vmaplib import HERE, Map

G = "materials/atb_grey/{}.vmat".format
CELL, BASE, TOP, EDGE = 32, -16, 320, 1696
OPEN = 9999
# 名称: (x0, y0, x1, y1, 地面, 顶面)。OPEN 为露天；同一平面位置可以叠多层
ROOMS = {
    "t_spawn": (-480, -1664, 480, -1216, 0, OPEN),
    "t_west": (-1664, -1472, -512, -1280, 0, 160), "t_east": (512, -1472, 1664, -1280, 0, 160),
    "d_t_west": (-512, -1440, -480, -1312, 0, 128), "d_t_east": (480, -1440, 512, -1312, 0, 128),
    "a_long": (-1664, -1248, -1344, 32, 0, OPEN), "d_a_long": (-1632, -1280, -1376, -1248, 0, 128),
    "b_lane": (1344, -1248, 1664, 32, 0, 160), "d_b_lane": (1376, -1280, 1632, -1248, 0, 128),
    "t_mid": (-192, -1184, 192, -576, 0, 160), "d_t_mid": (-160, -1216, -32, -1184, 0, 128),
    "mid": (-448, -544, 448, 544, 0, OPEN), "d_mid_s": (-128, -576, 128, -544, 0, 128),
    "a_hall": (-1664, 64, -768, 1024, 0, 288), "d_a_hall": (-1600, 32, -1408, 64, 0, 128),
    "a_conn": (-736, 64, -480, 256, 0, 160), "d_a_conn_e": (-480, 96, -448, 224, 0, 128),
    "d_a_conn_w": (-768, 96, -736, 224, 0, 128),
    "b_hall": (768, 64, 1664, 1024, 0, 288), "d_b_hall": (1408, 32, 1600, 64, 0, 128),
    "b_conn": (480, 256, 736, 448, 0, 160), "d_b_conn_w": (448, 288, 480, 416, 0, 128),
    "d_b_conn_e": (736, 288, 768, 416, 0, 128),
    "upper": (448, 64, 768, 192, 160, 288),
    "ct_spawn": (-480, 1216, 480, 1664, 0, OPEN),
    "ct_mid": (-192, 576, 192, 1184, 0, 160), "d_ct_mid_s": (-96, 544, 96, 576, 0, 128),
    "d_ct_mid_n": (32, 1184, 160, 1216, 0, 128),
    "ct_a": (-1280, 1056, -512, 1344, 0, 160), "d_ct_a": (-512, 1248, -480, 1344, 0, 128),
    "d_a_ct": (-1248, 1024, -1120, 1056, 0, 128),
    "ct_b": (512, 1056, 1408, 1344, 0, 160), "d_ct_b": (480, 1248, 512, 1344, 0, 128),
    "d_b_ct": (1152, 1024, 1312, 1056, 0, 128),
    # 天窗：给室内采光，同时标出包点
    "sky_a": (-1408, 416, -1024, 800, 200, OPEN), "sky_b": (1120, 384, 1504, 768, 200, OPEN),
    "sky_tw": (-1184, -1408, -992, -1344, 150, OPEN), "sky_te": (992, -1408, 1184, -1344, 150, OPEN),
    "sky_tm": (-32, -960, 32, -800, 150, OPEN), "sky_cm": (-32, 800, 32, 960, 150, OPEN),
    "sky_ca": (-960, 1152, -832, 1248, 150, OPEN), "sky_cb": (832, 1152, 960, 1248, 150, OPEN),
    "sky_bl1": (1440, -960, 1568, -864, 150, OPEN), "sky_bl2": (1440, -384, 1568, -288, 150, OPEN),
    "sky_ac": (-672, 128, -544, 192, 150, OPEN), "sky_bc": (544, 320, 672, 384, 150, OPEN),
    # 首测发现夹层和厅角全黑，补这一组
    "sky_bm": (800, 192, 928, 640, 280, OPEN), "sky_up": (544, 96, 672, 160, 280, OPEN),
    "sky_b2": (1184, 128, 1504, 256, 280, OPEN), "sky_b3": (1184, 864, 1504, 960, 280, OPEN),
    "sky_a2": (-1408, 160, -1024, 288, 280, OPEN), "sky_a3": (-1600, 832, -1248, 960, 280, OPEN),
    "sky_tw2": (-1536, -1408, -1344, -1344, 150, OPEN), "sky_te2": (1344, -1408, 1536, -1344, 150, OPEN),
    "sky_tw3": (-832, -1408, -640, -1344, 150, OPEN), "sky_te3": (640, -1408, 832, -1344, 150, OPEN),
    "sky_bl3": (1440, -1184, 1568, -1088, 150, OPEN), "sky_bl4": (1440, -672, 1568, -576, 150, OPEN),
    "sky_bl5": (1440, -128, 1568, -32, 150, OPEN),
}


def boxes():
    """附加体块：(下角, 上角, 材质)。"""
    out = []

    def add(x0, y0, z0, x1, y1, z1, mat):
        out.append(((x0, y0, z0), (x1, y1, z1), mat))

    # 中庭东侧单跑梯上二层廊道，经上层通道进 B 厅夹层
    for i in range(20):
        add(320, -416 + 12 * i, 8 * i, 448, -176, 8 * (i + 1), "stair")
    add(320, -176, 144, 448, 256, 160, "floor")
    add(320, -176, 160, 324, -64, 202, "rail")
    add(320, 32, 160, 324, 256, 202, "rail")
    add(324, 252, 160, 448, 256, 202, "rail")
    # B 厅夹层与下行梯
    add(768, 64, 144, 992, 704, 160, "floor")
    for i in range(20):
        add(768, 704, 8 * i, 896, 944 - 12 * i, 8 * (i + 1), "stair")
    add(988, 64, 160, 992, 352, 202, "rail")
    add(988, 448, 160, 992, 704, 202, "rail")
    add(896, 700, 160, 988, 704, 202, "rail")
    # A 厅讲台
    add(-1664, 736, 0, -1440, 1024, 48, "floor")
    for i in range(5):
        add(-1440, 832, 0, -1440 + 12 * (5 - i), 960, 8 * (i + 1), "stair")
    cover = [
        (-1312, 640, 64, 128, 64), (-1248, 640, 64, 64, 128), (-1120, 416, 128, 64, 56), (-960, 768, 64, 128, 64),
        (-1088, 160, 64, 64, 96), (-1536, 416, 128, 64, 56), (-928, 416, 64, 64, 64),
        (1184, 640, 128, 64, 64), (1184, 704, 64, 64, 128), (1376, 448, 64, 128, 56), (1088, 256, 128, 64, 64),
        (1536, 832, 64, 128, 64), (1472, 192, 128, 48, 56),
        (-1664, -704, 128, 64, 128), (-1472, -320, 128, 64, 64), (1344, -640, 128, 64, 128),
        (1536, -160, 128, 64, 56),
        (-64, -64, 128, 128, 128), (160, 160, 64, 160, 128), (-416, 256, 64, 128, 64), (128, -352, 64, 96, 56),
        (-32, -1472, 64, 192, 128), (-32, 1248, 64, 96, 128), (-192, 832, 96, 64, 128), (96, -896, 96, 64, 128),
        (-896, 1056, 64, 128, 64), (960, 1216, 64, 128, 64),
    ]
    for x, y, w, d, h in cover:
        add(x, y, 0, x + w, y + d, h, "cover")
    return out


SITES = {"A": ((-1376, 448, 0), (-1024, 800, 96)), "B": ((1120, 416, 0), (1504, 768, 96))}
T_SPAWNS = [(-256 + 128 * i, -1600 + 80 * j) for j in range(2) for i in range(5)]
CT_SPAWNS = [(-256 + 128 * i, 1600 - 80 * j) for j in range(2) for i in range(5)]


def columns():
    """每个格子的实体区间。房间外一圈补满，形成封闭墙体。"""
    free = {}
    for name, (x0, y0, x1, y1, z0, z1) in ROOMS.items():
        assert not any(v % CELL for v in (x0, y0, x1, y1)), name
        for x in range(x0, x1, CELL):
            for y in range(y0, y1, CELL):
                free.setdefault((x, y), []).append((z0, min(z1, TOP)))
    solids = {}
    for (x, y), spans in free.items():
        z, out = BASE, []
        for a, b in sorted(spans):
            if a > z:
                out.append((z, a))
            z = max(z, b)
        if z < TOP:
            out.append((z, TOP))
        solids[x, y] = out
        for dx in (-CELL, 0, CELL):
            for dy in (-CELL, 0, CELL):
                if (x + dx, y + dy) not in free:
                    solids[x + dx, y + dy] = [(BASE, TOP)]
    # 房间之间全部填实：封闭空腔会让可见性编译的耗时暴涨
    for x in range(-EDGE, EDGE, CELL):
        for y in range(-EDGE, EDGE, CELL):
            solids.setdefault((x, y), [(BASE, TOP)])
    return solids


def merged():
    layers = {}
    for cell, spans in columns().items():
        for span in spans:
            layers.setdefault(span, set()).add(cell)
    for (z0, z1), cells in sorted(layers.items()):
        while cells:
            x, y = min(cells, key=lambda c: (c[1], c[0]))
            x1 = x
            while (x1, y) in cells:
                x1 += CELL
            y1 = y + CELL
            while all((a, y1) in cells for a in range(x, x1, CELL)):
                y1 += CELL
            cells -= {(a, b) for a in range(x, x1, CELL) for b in range(y, y1, CELL)}
            yield (x, y, z0), (x1, y1, z1), "ceil" if z0 > 100 else "floor" if z1 <= 0 else "wall"


def build():
    m = Map()
    for lo, hi, mat in merged():
        m.box(lo, hi, G(mat))
    for lo, hi, mat in boxes():
        m.box(lo, hi, G(mat))
    for i, (name, (lo, hi)) in enumerate(SITES.items()):
        m.volume(33, lo, hi, bomb_site_designation=i)
        # 包点地面标色
        m.box((lo[0], lo[1], 0), (hi[0], hi[1], 1), G(f"site_{name.lower()}"), solid=False)
    m.volume(67, (-480, -1664, 0), (480, -1216, 128), TeamNum=2)
    m.volume(67, (-480, 1216, 0), (480, 1664, 128), TeamNum=3)
    for x, y in T_SPAWNS:
        m.entity(19, (x, y, 8), (0, 90, 0))
    for x, y in CT_SPAWNS:
        m.entity(5, (x, y, 8), (0, -90, 0))
    m.entity(30, (0, 0, 32), bombradius=500, buying=0)
    m.entity(122, (0, -1500, 8), (0, 90, 0))
    m.entity(86, (0, -1500, 16))
    # 通用构件试摆：讲台放 A 厅台上，实验台和课桌椅放 B 厅角落
    m.prop("lectern", (-1552, 900, 48), 90)
    m.prop("whiteboard", (-1662, 880, 84), 90)
    for i in range(3):
        m.prop("labbench", (1632, 256 + 72 * i, 0), 90)
    for i in range(2):
        m.prop("desk", (1072 + 56 * i, 960, 0))
        m.prop("chair", (1072 + 56 * i, 932, 0))
    for x, y, z in ((-1696, -1696, -32), (1696, 1696, 448)):
        m.entity(118, (x, y, z))
    m.shell((-EDGE, -EDGE, BASE), (EDGE, EDGE, 448), 440)
    return m


if __name__ == "__main__":
    m = build()
    m.write(HERE / "content/maps/atb_gb01.vmap", (0, -2100, 1500), (0, 0, 0))
    print("GB01", len(m.solids), "solids", len(m.items), "items")
