"""atb_stream：STREAM 学习中心整楼。只有出生点、导航起点和灯光，不设包点。"""
import json
from collections import defaultdict

from vmaplib import HERE, Map

G = "materials/atb_grey/{}.vmat".format
PUBLIC = 310                          # 走廊和中庭灯具的基础流明
SIZE, GROUND, SKY = 2300, -6.4, 1300   # 室外地面对应首层楼板底（建筑标高 4.0 m）


def build():
    m = Map()
    data = json.loads((HERE / "stream_cells.json").read_text(encoding="utf-8"))
    cells = data["cells"]
    parts = json.loads((HERE / "stream_parts.json").read_text(encoding="utf-8"))
    m.box((-SIZE, -SIZE, GROUND - 16), (SIZE, SIZE, GROUND), G("floor"))
    solid = {c["model"]: 0 if c["physics"] == "none" else 6 for c in cells + parts["models"]}

    def prop(model, origin, angles=(0, 0, 0), lightmap=0):
        m.entity(122, origin, angles, classname="prop_static", model=f"models/stream/{model}.vmdl", solid=solid[model],
                 disableshadows=0, rendercolor="255 255 255",
                 bakelighting=lightmap, baketoworld=1)

    for c in cells:
        prop(c["model"], (0, 0, 0), lightmap=c["lightmap"])
    for name, x, y, z, pitch, yaw, roll in parts["props"]:
        prop(name, (x, y, z), (pitch, yaw, roll))
    # 灯具按类型和 4.3 m 网格分组，光源放在组内最居中的那盏灯下面，不会落进墙里
    kinds = {"长条平板吊灯": (140, 45, 460), "平板灯": (140, 45, 460),            # 教室、辅助用房：基数、每盏、射程
             "嵌装小筒灯": (PUBLIC, PUBLIC * .3, 640), "顶部_筒灯": (PUBLIC, PUBLIC * .3, 640),   # 走廊、回廊
             "钟形灯": (PUBLIC * 3, PUBLIC * .6, 1150)}                           # 通高中庭，要照到首层
    mesh = {p["model"]: p["mesh"] for p in parts["models"]}
    lamps = defaultdict(list)
    for name, x, y, z, *_ in parts["props"]:
        kind = next((k for k in kinds if k in mesh[name]), None)
        if kind:
            lamps[kind, int(x // 170), int(y // 170), int((z + 40) // 190)].append((x, y, z))
    lights = []
    for (kind, *_), group in lamps.items():
        c = [sum(v) / len(group) for v in zip(*group)]
        x, y, z = min(group, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, c)))
        base, each, reach = kinds[kind]
        if "筒灯" in kind and z > 600:      # 四层走廊灯少、层高大
            base, each = base * 2.5, each * 2.5
        lights.append((x, y, z - (20 if kind == "钟形灯" else 14), min(4000, base + each * len(group)), reach))
    lights += [(x, y, top - 24, 320, 460) for x, y, _, top in data["stairs"]]   # 楼梯间没有灯具，补光
    for x, y, z, lumens, reach in lights:
        m.entity(122, (x, y, z), classname="light_omni2", brightness_units=1, brightness_lumens=lumens, directlight=1,
                 bouncelight=1, colormode=0, color="255 246 232", range=reach, skirt=0.1, shape=3, outer_angle=180,
                 inner_angle=180, castshadows=1, enabled=1, bouncescale=1)
    for i in range(10):
        x = -288 + 64 * i
        m.entity(19, (x, 1750, 4), (0, -90, 0))
        m.entity(5, (x, -1500, 4), (0, 90, 0))
    route = json.loads((HERE / "stream_route.json").read_text())
    m.entity(122, (*route[0][:2], route[0][2] + 4))
    m.entity(86, (*route[0][:2], route[0][2] + 16))
    m.entity(86, (0, 1750, 16))
    m.shell((-SIZE, -SIZE, GROUND - 16), (SIZE, SIZE, SKY), SKY - 8)
    print("STREAM", len(cells), "切块", len(parts["props"]), "构件", len(lights), "光源")
    return m


if __name__ == "__main__":
    build().write(HERE / "content/maps/atb_stream.vmap", (0, -2200, 900), (0, 0, 300))
