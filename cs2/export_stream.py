"""STREAM V6.9.1 远景版 → CS2 FBX。只读打开模型，不保存。
blender -b --factory-startup --disable-autoexec stream_light.blend --python-exit-code 1 -P cs2/export_stream.py -- cells|parts|route
坐标：去掉 15° 转角的建筑坐标系，原点移到楼中心、首层完成面，1 m = 39.37 单位。
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from stream_v6 import TURN  # noqa: E402

U = 39.37007874
CENTER = np.array([39.0, 30.0, 4.162])
OUT = ROOT / "cs2/content/models/stream"
JOB, _, SHARE = sys.argv[-1].partition(":")      # cells:0/3 表示三个进程中的第一个
K, N = map(int, (SHARE or "0/1").split("/"))
LEVELS = [8.9, 13.35, 17.85]
SOLID = ("课椅", "课桌", "联排椅", "实验台", "讲台_围板", "白板_固定板", "水槽柜")       # 凸包碰撞
MESHY = ("电梯", "高窗")                                                      # 逐面碰撞
LAMPS = ("长条平板吊灯", "平板灯", "筒灯", "钟形灯")
turn = np.array(TURN.transposed().to_3x3() if len(TURN) == 4 else TURN.transposed())
mats = json.loads((ROOT / "models/textures/V6_9_1/materials.json").read_text(encoding="utf-8"))["materials"]
BUILDING, EMPTY = bpy.context.scene, bpy.data.scenes.new("export")
order = {n: f"m{i:03d}" for i, n in enumerate(sorted(mats))}


def frame(m):
    """世界矩阵 → 建筑坐标系下的 3×3 与平移（米）。"""
    m = np.array(m)
    return turn @ m[:3, :3], turn @ m[:3, 3] + np.array([70, -50, 0]) - CENTER


def soup(o):
    """对象网格的三角面：顶点、法线、已按材质比例缩放的 UV、材质号。"""
    me = o.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        return None
    li, vi, mi = np.empty(n * 3, int), np.empty(n * 3, int), np.empty(n, int)
    me.loop_triangles.foreach_get("loops", li)
    me.loop_triangles.foreach_get("vertices", vi)
    me.loop_triangles.foreach_get("material_index", mi)
    co, no = np.empty(len(me.vertices) * 3), np.empty(len(me.loops) * 3)
    me.vertices.foreach_get("co", co)
    me.corner_normals.foreach_get("vector", no)
    names = [s.material.name if s.material else None for s in o.material_slots] or [None]
    mi = np.minimum(mi, len(names) - 1)
    uv = np.zeros((n * 3, 2))
    layers = {}
    for k, name in enumerate(names):
        spec = mats.get(name, {})
        want = spec.get("uv", "V64_Surface")
        layer = me.uv_layers.get(want) or me.uv_layers.get("V64_Surface")
        pick = np.repeat(mi == k, 3)
        if layer is None or not pick.any():
            continue
        if layer.name not in layers:
            a = np.empty(len(me.loops) * 2)
            layer.data.foreach_get("uv", a)
            layers[layer.name] = a.reshape(-1, 2)[li]
        uv[pick] = layers[layer.name][pick] * spec.get("base_scale", spec.get("scale", 1))
    ids = np.array([order.get(name, "m999") for name in names])[mi]
    return co.reshape(-1, 3)[vi].reshape(-1, 3, 3), no.reshape(-1, 3)[li].reshape(-1, 3, 3), uv.reshape(-1, 3, 2), ids


def fine(co):
    """按连通块判断是否细碎：第二长边不足 0.16 m（格栅条、扶手、五金）。这些不进光照贴图。"""
    n = len(co)
    _, inv = np.unique(np.round(co.reshape(-1, 3), 4), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    label = np.arange(tri.max() + 1)
    while True:
        low = label[tri].min(1)
        new = label.copy()
        np.minimum.at(new, tri.ravel(), np.repeat(low, 3))
        new = new[new]
        if (new == label).all():
            break
        label = new
    who = label[tri[:, 0]]
    ids, who = np.unique(who, return_inverse=True)
    lo, hi = np.full((len(ids), 3), 1e9), np.full((len(ids), 3), -1e9)
    np.minimum.at(lo, who, co.min(1))
    np.maximum.at(hi, who, co.max(1))
    return (np.sort(hi - lo, axis=1)[:, 1] < .16)[who]


def write(name, co, no, uv, ids):
    """co 为建筑坐标（米）。先转 −90°，抵消 Source 导入 FBX 时的 +90°。"""
    area = np.linalg.norm(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]), axis=1)
    keep = area > 2e-7
    co, no, uv, ids = co[keep], no[keep], uv[keep], ids[keep]
    n = len(co)
    if not n:
        return 0
    spin = lambda a: np.stack([a[..., 1], -a[..., 0], a[..., 2]], -1)
    flat = spin(co).reshape(-1, 3)
    uniq, inv = np.unique(np.round(flat, 5), axis=0, return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(uniq))
    me.vertices.foreach_set("co", uniq.ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set("vertex_index", inv.ravel().astype(np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    used = sorted(set(ids))
    for u in used:
        me.materials.append(bpy.data.materials.get(u) or bpy.data.materials.new(u))
    me.polygons.foreach_set("material_index", np.searchsorted(used, ids).astype(np.int32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1, 2).ravel())
    me.update(calc_edges=True)
    me.normals_split_custom_set(spin(no).reshape(-1, 3))
    ob = bpy.data.objects.new(name, me)
    bpy.context.window.scene = EMPTY      # 在空场景里导出，不必每次刷新整楼
    EMPTY.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=str(OUT / f"{name}.fbx"), use_selection=True, object_types={"MESH"},
                             global_scale=0.3937007874015748, apply_unit_scale=False, axis_forward="-Y", axis_up="Z",
                             bake_anim=False, mesh_smooth_type="OFF", use_mesh_modifiers=False)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return n


def doorway(o):
    """门套和装在门套上的零件（电梯除外）。只留外观，不做碰撞，净宽由墙洞和门扇碰撞板决定。"""
    while o:
        if o.name.endswith("门套"):
            return "电梯" not in o.name
        o = o.parent
    return False


def plate(o):
    """门扇碰撞板：门扇坐标系里，门板远离门洞那一面往里 12 mm。门扇开 90° 后几乎不占净宽。"""
    p = np.array([v.co for v in o.data.vertices])
    p = p[np.abs(p[:, 1] + .008) < .002]
    assert len(p) >= 4, o.name
    lo, hi = p.min(0), p.max(0)
    lo[1], hi[1] = -.020, -.008
    v = np.array([(x, y, z) for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))])
    quads = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    return v[[i for a, b, c, d in quads for i in (a, b, c, a, c, d)]].reshape(-1, 3, 3)


def write_plate(name, co):
    n = np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0])
    n = np.repeat((n / np.linalg.norm(n, axis=1, keepdims=True))[:, None], 3, 1)
    write(f"{name}_phys", co, n, np.zeros((len(co), 3, 2)), np.full(len(co), "m999"))


def swinging(o):
    """随门扇转动的对象：门扇、门牌、闭门器导轨、连杆、滑块。"""
    return doorway(o) and any(k in o.name for k in ("门扇", "闭门器", "连杆", "滑块"))


def pose(o):
    """prop 的位置（游戏单位）和 pitch yaw roll。"""
    r, t = frame(o.matrix_world)
    pitch = math.degrees(math.atan2(-r[2, 0], math.hypot(r[0, 0], r[1, 0])))
    yaw, roll = math.degrees(math.atan2(r[1, 0], r[0, 0])), math.degrees(math.atan2(r[2, 1], r[2, 2]))
    return [*(t * U).round(3).tolist(), round(pitch, 3), round(yaw, 3), round(roll, 3)]


def swing(opening):
    """把所有普通门转到同一开度。"""
    bpy.context.window.scene = BUILDING
    for o in bpy.data.objects:
        if "开度" in o.keys() and o.name.endswith("门套") and "电梯" not in o.name:
            o["开度"] = opening
            o.update_tag()
    # 单改自定义属性不一定触发驱动器，逐个重挂表达式强制刷新
    for o in bpy.data.objects:
        if o.animation_data:
            for d in o.animation_data.drivers:
                d.driver.expression = d.driver.expression
    bpy.context.scene.frame_set(2 if opening else 1)
    bpy.context.view_layer.update()


def gather():
    swing(1.0)
    leaves = [o for o in bpy.data.objects if o.name.endswith("门扇") and "电梯" not in o.name]
    turned = sum(abs(o.rotation_euler.z) > 1.5 for o in leaves)
    print("门扇已开", turned, "/", len(leaves))
    assert turned > .9 * len(leaves)
    stage = {o.name for o in bpy.data.collections["14 | 摄影台 · 灯光与镜头"].all_objects}
    groups = defaultdict(list)
    for o in BUILDING.objects:
        if o.type == "MESH" and o.name not in stage and "图示" not in o.name and len(o.data.polygons):
            groups[o.data.name, tuple(s.material.name if s.material else "" for s in o.material_slots)].append(o)
    parts, single = {}, []
    for key, obs in sorted(groups.items()):
        unit = all(np.allclose(np.linalg.det(np.array(o.matrix_world)[:3, :3]), 1, atol=2e-3) for o in obs)
        assert unit or not swinging(obs[0]), key
        if unit and (len(obs) >= 3 or swinging(obs[0])):
            parts[key] = obs
        else:
            single += obs
    return parts, single


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if JOB == "route":
        from walk_v6_9 import Route
        r = Route()
        step = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r.p[:, :2], axis=0), axis=1))])
        at = np.arange(0, step[-1], .1)
        pts = np.stack([np.interp(at, step, v) for v in (r.p[:, 0], r.p[:, 1], r.g)], 1) - CENTER
        (ROOT / "cs2/stream_route.json").write_text(json.dumps((pts * U).round(2).tolist()))
        print("ROUTE_OK", len(pts), "点", round(step[-1], 1), "m")
        return
    parts, single = gather()
    if JOB == "cells":
        cells = defaultdict(list)
        for o in single:
            s = soup(o)
            if s is None:
                continue
            co, no, uv, ids = s
            r, t = frame(o.matrix_world)
            co, no = co @ r.T + t, no @ np.linalg.inv(r)
            if np.linalg.det(r) < 0:
                co, no, uv = co[:, ::-1], no[:, ::-1], uv[:, ::-1]
            c = co.mean(1) + CENTER
            if "铺装" in o.name:   # 地砖只留朝上的面，侧缝和底面看不见却各占一块光照贴图
                up = np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0])[:, 2] > 0
                up &= no[:, :, 2].min(1) > .5
                co, no, uv, ids, c = co[up], no[up], uv[up], ids[up], c[up]
            # 0 主体，1 细碎，2 门套。门扇都走 parts。逐块拼的地砖和踏步各占一块光照贴图会一砖一色，也归细碎
            tiled = any(k in o.name for k in ("铺装", "地坪", "大阶梯", "水磨石与嵌条", "石材踏面", "_地面", "面层"))
            small = np.full(len(co), 2) if doorway(o) else np.ones(len(co), int) if tiled else fine(co).astype(int)
            key = np.stack([small, np.digitize(c[:, 2], LEVELS), np.floor(c[:, 0] / 16), np.floor(c[:, 1] / 16)], 1).astype(int)
            for k in np.unique(key, axis=0):
                pick = (key == k).all(1)
                cells[tuple(int(v) for v in k)].append((co[pick], no[pick], uv[pick], ids[pick]))
        out = []
        for i, ((kind, f, x, y), items) in enumerate(sorted(cells.items())):
            if i % N != K:
                continue
            name = f"cell_{f + 1}f_{x + 2}_{y + 3}".replace("-", "n") + ("", "_fine", "_frame")[kind]
            n = write(name, *(np.concatenate(a) for a in zip(*items)))
            if n:
                out.append({"model": name, "triangles": n, "physics": "none" if kind == 2 else "mesh", "lightmap": int(kind == 0)})
        stairs = []
        for o in BUILDING.objects:   # 楼梯间没有灯具对象，按墙面包围盒给补光位置
            if o.type == "MESH" and "楼梯间" in o.name and "_墙面" in o.name:
                r, t = frame(o.matrix_world)
                box = np.array([r @ np.array(b) + t for b in o.bound_box])
                stairs.append(((box.min(0) + box.max(0)) / 2 * U).round(1).tolist() + [round(float(box[:, 2].max()) * U, 1)])
        result = {"cells": out, "stairs": stairs}
    else:
        models, props, lamps, doors = [], [], [], []
        for i, ((mesh, _), obs) in enumerate(parts.items()):
            s = soup(obs[0])
            if s is None:
                continue
            name = f"part_{i:03d}"
            phys = "mesh" if any(k in mesh for k in MESHY) else "hull" if any(k in mesh for k in SOLID) else "none"
            n = write(name, *s)
            if not n:
                continue
            if obs[0].name.endswith("门扇") and doorway(obs[0]):
                phys = "door"
                write_plate(name, plate(obs[0]))
            models.append({"model": name, "mesh": mesh, "triangles": n, "count": len(obs), "physics": phys})
            if phys == "hull":                   # 桌椅包围盒，给 check_play.py 查通行
                models[-1]["box"] = [s[0].min((0, 1)).round(4).tolist(), s[0].max((0, 1)).round(4).tolist()]
            if phys == "door":
                box = plate(obs[0]).reshape(-1, 3)
                models[-1]["plate"] = [box.min(0).round(4).tolist(), box.max(0).round(4).tolist()]
            for o in obs:
                props.append([name, *pose(o)])
                if swinging(o):                  # 后面再补上所属的门和关门姿态
                    doors.append((len(props) - 1, o))
                if any(k in mesh for k in LAMPS):
                    lamps.append(props[-1][1:4])
        swing(0.0)
        for i, o in doors:
            top = o
            while not top.name.endswith("门套"):
                top = top.parent
            props[i] += [top.name.removesuffix("_门套"), pose(o)]
        result = {"models": models, "props": props, "lamps": lamps}
    (ROOT / f"cs2/stream_{JOB}{K if N > 1 else str()}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    first = result.get("cells") or result["models"]
    print("EXPORT_OK", JOB, len(first), "个模型", sum(m["triangles"] for m in first), "面", len(result.get("props", [])), "处摆放", len(result.get("lamps", [])), "盏灯")


if __name__ == "__main__":
    main()
