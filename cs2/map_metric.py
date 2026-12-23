"""atb_metric：尺度标定场。每条跑道测一项通行尺寸，另有构件对照区。"""
import json

from vmaplib import HERE, Map

U = 39.37007874
G = "materials/atb_grey/{}.vmat".format
START, OBST, END, PITCH = -320, 0, 300, 128
# 名称, 说明, 不按键直走时是否应当通过
LANES = [
    ("control", "OPEN", True), ("curb16", "STEP 16", True), ("curb18", "STEP 18", True),
    ("curb19", "STEP 19", False), ("stair6", "STAIR 6/12", True), ("stair8", "STAIR 8/12", True),
    ("stair12", "STAIR 12/12", True), ("gap34", "GAP 34", True), ("gap30", "GAP 30", False),
    ("head73", "HEAD 73", True), ("head70", "HEAD 70", False), ("rail42", "RAIL 42", False),
    ("cover64", "COVER 64", False), ("desk", "DESK", False), ("door", "DOOR 56x100", False),
]


def lane_y(i):
    return round((i - (len(LANES) - 1) / 2) * PITCH)


def build():
    m = Map()
    half = len(LANES) * PITCH / 2
    x0, x1, y0, y1 = -448, 832, -half - 32, half + 32
    m.box((x0, y0, -16), (x1, y1, 0), G("floor"))
    for lo, hi in (((x0 - 16, y0 - 16, -16), (x0, y1 + 16, 256)), ((x1, y0 - 16, -16), (x1 + 16, y1 + 16, 256)),
                   ((x0, y0 - 16, -16), (x1, y0, 256)), ((x0, y1, -16), (x1, y1 + 16, 256))):
        m.box(lo, hi, G("wall"))
    kit = json.loads((HERE / "kit.json").read_text(encoding="utf-8"))
    for i, (name, label, _) in enumerate(LANES):
        y = lane_y(i)
        a, b = y - 56, y + 56
        m.text(label, (OBST + 40, y + 40, 150), -90, 0.3)
        if name.startswith("curb"):
            m.box((OBST, a, 0), (OBST + 64, b, int(name[4:])), G("stair"))
        elif name.startswith("stair"):
            r = int(name[5:])
            n = 96 // r
            for s in range(n):
                m.box((OBST + 12 * s, a, r * s), (OBST + 12 * n + 32, b, r * (s + 1)), G("stair"))
        elif name.startswith("gap"):
            w = int(name[3:]) / 2
            m.box((OBST, a, 0), (OBST + 16, y - w, 112), G("wall"))
            m.box((OBST, y + w, 0), (OBST + 16, b, 112), G("wall"))
        elif name.startswith("head"):
            m.box((OBST, a, int(name[4:])), (OBST + 64, b, 112), G("wall"))
        elif name == "rail42":
            m.box((OBST, a, 0), (OBST + 4, b, 42), G("rail"))
        elif name == "cover64":
            m.box((OBST, a, 0), (OBST + 64, b, 64), G("cover"))
        elif name == "desk":
            m.prop("desk", (OBST, y, 0), 90)
        elif name == "door":
            m.box((OBST - 4, a, 0), (OBST + 4, y - 28, 128), G("wall"))
            m.box((OBST - 4, y + 28, 0), (OBST + 4, b, 128), G("wall"))
            m.box((OBST - 4, y - 28, 100), (OBST + 4, y + 28, 128), G("wall"))
            m.prop("doorleaf", (OBST, y - 27, 0), 0, classname="prop_door_rotating", targetname="metric_door",
                   distance=90, speed=200, hardware=0, spawnflags=8192, returndelay=-1, spawnpos=0,
                   opendir=0, health=0, dmg=0)
    # 构件对照区：每件前方放一个按清单尺寸做的黄色盒子
    y = -half + 96
    for name, info in kit.items():
        if name == "doorleaf":
            continue
        lo, hi = ([v * U for v in info[k]] for k in ("min_m", "max_m"))
        w = hi[0] - lo[0]
        m.prop(name, (640, y + hi[0], 0), -90)
        m.box((560, y, 0), (560 + hi[1] - lo[1], y + w, hi[2]), G("ref"))
        m.text(name.upper(), (600, y + w / 2 + 24, hi[2] + 24), -90, 0.25)
        y += w + 72
    for k in range(5):
        m.entity(19, (-416, -128 + 64 * k, 8), (0, 0, 0))
        m.entity(5, (-376, -128 + 64 * k, 8), (0, 0, 0))
    m.entity(122, (-400, 0, 8))
    m.entity(86, (-300, 0, 16))
    m.shell((x0 - 16, y0 - 16, -16), (x1 + 16, y1 + 16, 320), 312)
    return m


if __name__ == "__main__":
    build().write(HERE / "content/maps/atb_metric.vmap", (-430, 0, 220), (0, 0, 60))
