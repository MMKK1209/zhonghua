"""atb_stream：STREAM 学习中心整楼。只有出生点、导航起点和灯光，不设包点。
atb_play（参数 play）：只开放一、二层的试玩版，分区数据在 play_area.py。"""
import json
import sys

import play_area as A
from vmaplib import HERE, Map, fmt

G = "materials/atb_grey/{}.vmat".format
EXPOSURE = 1.0                        # 固定曝光，整体亮度在这里微调；各处均匀度由 light_stream.py 保证
U = 39.37007874
SIZE, GROUND, SKY = 2300, -6.4, 1300   # 室外地面对应首层楼板底（建筑标高 4.0 m）


def build(play=False):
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
    chairs = {p["model"] for p in parts["models"] if p["physics"] == "hull"}
    for name, x, y, z, pitch, yaw, roll, *door in parts["props"]:
        if play and door and door[0] not in A.OPEN:
            x, y, z, pitch, yaw, roll = door[1]
        if play and name in chairs and z > 361:       # 三、四层进不去，桌椅不放
            continue
        if play and name in chairs and A.removed(x / U, y / U, z / U):
            continue
        prop(name, (x, y, z), (pitch, yaw, roll))
    if play:
        for _, lo, hi, material in A.boxes():
            m.box([v * U for v in lo], [v * U for v in hi], f"materials/{material}.vmat")
    light = json.loads((HERE / "stream_lights.json").read_text(encoding="utf-8"))
    extra = [["补光", *(v * U for v in p), lumens, 460] for p, lumens in A.LAMPS] if play else []
    for _, x, y, z, lumens, reach in light["lights"] + extra:
        m.entity(122, (x, y, z), classname="light_omni2", brightness_units=1, brightness_lumens=lumens, directlight=1,
                 bouncelight=1, colormode=0, color="255 246 232", range=reach, skirt=0.1, shape=3, outer_angle=180,
                 inner_angle=180, castshadows=1, enabled=1, bouncescale=1)

    def probe(name, eye, lo, hi, voxel, level):
        """env_combined_light_probe_volume：反射从 eye 拍摄，盒子尺寸相对 eye。
        水平方向不淡出，否则相邻体积之间露暗缝；上下要淡出，否则贴着楼板的灯具和顶棚会取到黑探针。"""
        m.entity(82, eye, targetname=name, voxel_size=voxel, indoor_outdoor_level=level, edge_fade_dists="0 0 8",
                 box_mins=fmt([a - b for a, b in zip(lo, eye)]), box_maxs=fmt([a - b for a, b in zip(hi, eye)]))

    for i, (eye, lo, hi) in enumerate(light["probes"]):
        probe(f"probe_{i:02d}", eye, lo, hi, 24 if lo[2] < 300 else 48, 1)
    probe("probe_out", (0, 1750, 90), (-SIZE + 8, -SIZE + 8, GROUND - 8), (SIZE - 8, SIZE - 8, SKY - 8), 108, 0)
    m.entity(87, (0, 0, 64), postprocessing="postprocess/after_the_bell.vpost", master=1, enableexposure=1,
             minexposure=EXPOSURE, maxexposure=EXPOSURE)
    if play:
        for (x, y, z), node, yaw in [(p, 19, -90) for p in A.T_SPAWNS] + [(p, 5, 90) for p in A.CT_SPAWNS]:
            m.entity(node, (x * U, y * U, z * U + 4), (0, yaw, 0))
        seeds = [A.T_SPAWNS[2], A.CT_SPAWNS[2]]
    else:
        for i in range(10):
            x = -288 + 64 * i
            m.entity(19, (x, 1750, 4), (0, -90, 0))
            m.entity(5, (x, -1500, 4), (0, 90, 0))
        seeds = [[v / U for v in json.loads((HERE / "stream_route.json").read_text())[0]], (0, 1750 / U, 0)]
    m.entity(122, (seeds[0][0] * U, seeds[0][1] * U, seeds[0][2] * U + 4))
    for x, y, z in seeds:
        m.entity(86, (x * U, y * U, z * U + 16))
    m.shell((-SIZE, -SIZE, GROUND - 16), (SIZE, SIZE, SKY), SKY - 8, probe=False)
    print("PLAY" if play else "STREAM", len(cells), "切块", len(parts["props"]), "构件", len(light["lights"]), "光源", len(light["probes"]) + 1, "探针区")
    return m


if __name__ == "__main__":
    play = sys.argv[1:] == ["play"]
    build(play).write(HERE / f"content/maps/{'atb_play' if play else 'atb_stream'}.vmap", (0, -2200, 900), (0, 0, 300))
