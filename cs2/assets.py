"""写出灰盒网格贴图、构件材质和 vmdl。"""
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTENT = HERE / "content"
GREY = {  # 名称: RGB
    "floor": (118, 120, 122), "wall": (176, 178, 180), "ceil": (150, 152, 156),
    "stair": (112, 158, 120), "cover": (206, 146, 78), "rail": (94, 132, 172),
    "site_a": (186, 92, 84), "site_b": (84, 112, 190), "ref": (214, 196, 92),
}


def tga(path, size, pixel):
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = b"".join(bytes(c for x in range(size) for c in reversed(pixel(x, y))) for y in range(size))
    path.write_bytes(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, size, size, 24, 32) + rows)


def vmat(path, texture, rough=None):
    path.write_text(f'Layer0\n{{\n\tshader "csgo_complex.vfx"\n\tTextureColor "{texture}"\n}}\n', encoding="utf-8")


def grid(rgb):
    def pixel(x, y):  # 256 px = 128 单位；粗线 64 单位，细线 16 单位
        k = 0.62 if min(x % 128, y % 128) < 2 else 0.86 if min(x % 32, y % 32) < 1 else 1.0
        return tuple(int(c * k) for c in rgb)
    return pixel


def main():
    for name, rgb in GREY.items():
        rel = f"materials/atb_grey/{name}"
        tga(CONTENT / f"{rel}_color.tga", 256, grid(rgb))
        vmat(CONTENT / f"{rel}.vmat", f"{rel}_color.tga")
    kit = json.loads((HERE / "kit.json").read_text(encoding="utf-8"))
    for name, info in kit.items():
        remaps = []
        for m in info["materials"]:
            rel = f"materials/atb_kit/{m['slot']}"
            tga(CONTENT / f"{rel}_color.tga", 8, lambda x, y, c=tuple(m["rgb"]): c)
            vmat(CONTENT / f"{rel}.vmat", f"{rel}_color.tga")
            remaps.append(f'{{ from = "{m["slot"]}.vmat" to = "{rel}.vmat" }},')
        text = f"""<!-- kv3 encoding:text:version{{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d}} format:modeldoc36:version{{972dada4-b828-45a4-bb93-7795cf0585da}} -->
{{
	rootNode =
	{{
		_class = "RootNode"
		children =
		[
			{{ _class = "RenderMeshList" children = [ {{ _class = "RenderMeshFile" name = "{name}" filename = "models/atb_kit/{name}.fbx" import_scale = 1.0 }}, ] }},
			{{ _class = "PhysicsShapeList" children = [ {{ _class = "PhysicsHullFromRender" surface_prop = "default" collision_prop = "default" }}, ] }},
			{{ _class = "MaterialGroupList" children = [ {{ _class = "DefaultMaterialGroup" remaps = [ {" ".join(remaps)} ] use_global_default = false }}, ] }},
		]
		model_archetype = "{'' if name == 'doorleaf' else 'static_prop_model'}"
	}}
}}
"""
        (CONTENT / f"models/atb_kit/{name}.vmdl").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
