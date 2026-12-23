"""STREAM 材质（vmat）与模型（vmdl）。贴图来自 models/textures/V6_9_1，改成英文文件名。"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from assets import tga

HERE = Path(__file__).resolve().parent
TEX = HERE.parent / "models/textures/V6_9_1"
CONTENT = HERE / "content"
MAT = "materials/stream"
srgb = lambda c: round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055))


def main():
    (CONTENT / MAT).mkdir(parents=True, exist_ok=True)
    mats = json.loads((TEX / "materials.json").read_text(encoding="utf-8"))["materials"]
    names, images = {}, {}

    def image(src, kind):
        """返回英文名贴图；粗糙度取 ORM 的 G 通道。"""
        key = src, kind
        if key not in images:
            rel = f"{MAT}/t{len(images):02d}_{kind}.png"
            im = Image.open(TEX / src)
            (im.convert("RGB").split()[1] if kind == "rough" else im.convert("RGB")).save(CONTENT / rel)
            images[key] = rel
        return images[key]

    for i, (name, m) in enumerate(sorted(mats.items())):
        mid = names[name] = f"m{i:03d}"
        lines = ['\tshader "csgo_complex.vfx"']
        if m.get("base_map"):
            color = image(m["base_map"], "color")
        else:
            color = f"{MAT}/{mid}_color.tga"
            tga(CONTENT / color, 4, lambda x, y, c=tuple(srgb(v) for v in m["color"]): c)
        lines.append(f'\tTextureColor "{color}"')
        rough = m["roughness"]
        if m.get("orm_map") and rough == 1:
            lines.append(f'\tTextureRoughness "{image(m["orm_map"], "rough")}"')
        else:  # 通用微噪声贴图取均值，按清单系数给常数
            if m.get("orm_map"):
                rough *= float(np.asarray(Image.open(TEX / m["orm_map"]).convert("RGB"))[..., 1].mean()) / 255
            lines.append('\tTextureRoughness "[{0:.3f} {0:.3f} {0:.3f} 0.000]"'.format(rough))
        if m.get("normal_map"):   # OpenGL（+Y）原图即为正确方向，map_normal.py 在游戏里核对过
            lines.append(f'\tTextureNormal "{image(m["normal_map"], "normal")}"')
        if m["metallic"] > .5:
            lines.append('\tg_flMetalness "1.000"')
        if m.get("blend") == "glass":
            lines += ["\tF_TRANSLUCENT 1", '\tTextureTranslucency "[{0} {0} {0} 0.000]"'.format(m["alpha"])]
        if m.get("emission"):
            lines += ["\tF_SELF_ILLUM 1", '\tTextureSelfIllumMask "[1.000 1.000 1.000 0.000]"',
                      '\tg_flSelfIllumScale "{:.3f}"'.format(min(4, m["emission_strength"]))]
        (CONTENT / f"{MAT}/{mid}.vmat").write_text("Layer0\n{\n" + "\n".join(lines) + "\n}\n", encoding="utf-8")
    tga(CONTENT / f"{MAT}/m999_color.tga", 4, lambda x, y: (150, 150, 150))
    (CONTENT / f"{MAT}/m999.vmat").write_text(f'Layer0\n{{\n\tshader "csgo_complex.vfx"\n\tTextureColor "{MAT}/m999_color.tga"\n}}\n')
    (HERE / "stream_materials.json").write_text(json.dumps(names, ensure_ascii=False, indent=1), encoding="utf-8")

    remap = " ".join(f'{{ from = "{m}.vmat" to = "{MAT}/{m}.vmat" }},' for m in [*names.values(), "m999"])
    models = json.loads((HERE / "stream_cells.json").read_text(encoding="utf-8"))["cells"] + \
        json.loads((HERE / "stream_parts.json").read_text(encoding="utf-8"))["models"]
    for m in models:
        shape = {"none": "", "hull": '_class = "PhysicsHullFromRender" surface_prop = "default"', "mesh": '_class = "PhysicsMeshFromRender" surface_prop = "default"',
                 "door": f'_class = "PhysicsMeshFile" filename = "models/stream/{m["model"]}_phys.fbx" import_scale = 1.0 surface_prop = "wood"'}[m["physics"]]
        phys = f'{{ _class = "PhysicsShapeList" children = [ {{ {shape} collision_prop = "default" }}, ] }},' if shape else ""
        (CONTENT / f"models/stream/{m['model']}.vmdl").write_text(f"""<!-- kv3 encoding:text:version{{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d}} format:modeldoc36:version{{972dada4-b828-45a4-bb93-7795cf0585da}} -->
{{
	rootNode =
	{{
		_class = "RootNode"
		children =
		[
			{{ _class = "RenderMeshList" children = [ {{ _class = "RenderMeshFile" name = "{m['model']}" filename = "models/stream/{m['model']}.fbx" import_scale = 1.0 }}, ] }},
			{phys}
			{{ _class = "MaterialGroupList" children = [ {{ _class = "DefaultMaterialGroup" remaps = [ {remap} ] use_global_default = false }}, ] }},
		]
		model_archetype = "static_prop_model"
	}}
}}
""", encoding="utf-8")
    print("ASSETS", len(names), "材质", len(images), "贴图", len(models), "模型")


if __name__ == "__main__":
    main()
