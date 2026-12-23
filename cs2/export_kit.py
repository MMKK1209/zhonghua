"""把 V6.9 通用构件导出成 CS2 用的 FBX，另做一扇铰链门。
blender -b --factory-startup --python-exit-code 1 -P cs2/export_kit.py
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "models/export/V6_9"
OUT = ROOT / "cs2/content/models/atb_kit"
OUT.mkdir(parents=True, exist_ok=True)

KIT = {
    "desk": "ST_课桌_LOD2",
    "chair": "ST_课椅_LOD2",
    "lectern": "ST_多媒体讲台_LOD2",
    "whiteboard": "ST_组合白板_LOD2",
    "doorset": "ST_D21平开门_LOD2",
    "labbench": "ST_双人实验台",
}


def srgb(c):
    return round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def export(name, obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # 与 stream_test 相同：Source 导入器自带 FBX 厘米系数，乘 0.3937 后 1 m = 39.37 单位
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / f"{name}.fbx"), use_selection=True, object_types={"MESH"},
        global_scale=0.3937007874015748, apply_unit_scale=False,
        axis_forward="-Y", axis_up="Z", bake_anim=False)


def slots(name, obj):
    out = []
    for i, slot in enumerate(obj.material_slots):
        old = slot.material
        bsdf = next(n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        base = bsdf.inputs["Base Color"]
        color = list(base.default_value)[:3] if not base.is_linked else [0.45, 0.33, 0.2]
        new = bpy.data.materials.new(f"{name}_{i:02d}")
        slot.material = new
        out.append({"slot": new.name, "source": old.name, "rgb": [srgb(c) for c in color]})
    return out


manifest = {}
for name, src in KIT.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC / f"{src}.gltf"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    mats = slots(name, obj)
    co = [v.co for v in obj.data.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    export(name, obj)
    obj.data.calc_loop_triangles()
    manifest[name] = {"source": src, "min_m": lo, "max_m": hi,
                      "triangles": len(obj.data.loop_triangles), "materials": mats}

# 门扇：铰链在原点，沿 +Y 展开，厚度居中；洞口 56 × 100 单位留 1 单位缝
bpy.ops.wm.read_factory_settings(use_empty=True)
U = 1 / 39.37007874
lo, hi = Vector((-1 * U, 0, 0.5 * U)), Vector((1 * U, 54 * U, 99 * U))
boxes = [(lo, hi), (Vector((-3 * U, 47 * U, 38 * U)), Vector((3 * U, 51 * U, 42 * U)))]
verts, faces = [], []
for a, b in boxes:
    n = len(verts)
    verts += [(x, y, z) for x in (a.x, b.x) for y in (a.y, b.y) for z in (a.z, b.z)]
    faces += [tuple(n + i for i in f) for f in
              ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
mesh = bpy.data.meshes.new("doorleaf")
mesh.from_pydata(verts, [], faces)
mesh.uv_layers.new(name="UVMap")
for i in range(2):
    mesh.materials.append(bpy.data.materials.new(f"doorleaf_{i:02d}"))
for i, poly in enumerate(mesh.polygons):
    poly.material_index = i // 6
obj = bpy.data.objects.new("doorleaf", mesh)
bpy.context.scene.collection.objects.link(obj)
export("doorleaf", obj)
manifest["doorleaf"] = {
    "source": "灰盒自制", "triangles": 24,
    "min_m": [-3 * U, 0, 0.5 * U], "max_m": [3 * U, 54 * U, 99 * U],
    "materials": [{"slot": "doorleaf_00", "source": "门扇", "rgb": [150, 104, 62]},
                  {"slot": "doorleaf_01", "source": "把手", "rgb": [60, 62, 66]}]}
(ROOT / "cs2/kit.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("KIT_OK", {k: v["triangles"] for k, v in manifest.items()})
