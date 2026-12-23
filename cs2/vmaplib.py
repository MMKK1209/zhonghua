"""把盒子和实体写成 Hammer 可编辑的文本 vmap。template.vmap 由 Hammer 的 template_defuse 导出。"""
import copy
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
_header, _body = (HERE / "template.vmap").read_text(encoding="utf-8").split("\n", 1)
_tokens = iter(m.group(1) if m.group(1) is not None else m.group(2)
               for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([{}\[\],])', _body))


def _read():
    assert next(_tokens) == "{"
    fields = {}
    for key in _tokens:
        if key == "}":
            return fields
        kind = next(_tokens)
        if kind.endswith("_array"):
            assert next(_tokens) == "["
            value = []
            for v in _tokens:
                if v == "]":
                    break
                if v == ",":
                    continue
                if kind == "element_array":
                    v = (v, next(_tokens) if v == "element" else _read())
                value.append(v)
        else:
            value = _read() if kind.startswith(("C", "D", "Edit")) else next(_tokens)
        fields[key] = (kind, value)
    raise ValueError("DMX 未闭合")


_doc = [(kind, _read()) for kind in _tokens]
_ids = {f["id"][1]: (k, f) for k, f in _doc if "id" in f}
_root = next(f for k, f in _doc if k == "CMapRootElement")
_children = [_ids[v] if k == "element" else (k, v) for k, v in _root["world"][1]["children"][1]]
_by_node = {int(f["nodeID"][1]): (k, f) for k, f in _children}
SKY = "materials/tools/toolsskybox.vmat"
LIGHTMAP_RES = "materials/tools/toolslightmapres.vmat"


def fmt(values):
    return " ".join(f"{v:.6g}" for v in values)


def _dump(fields, depth):
    pad = "\t" * depth
    out = [pad + "{"]
    for key, (kind, value) in fields.items():
        if kind.endswith("_array"):
            out.append(f'{pad}\t"{key}" "{kind}"\n{pad}\t[')
            if kind == "element_array":
                items = [f'{pad}\t\t"{k}"\n{_dump(v, depth + 2)}' if isinstance(v, dict)
                         else f'{pad}\t\t"{k}" "{v}"' for k, v in value]
            else:
                items = [f'{pad}\t\t"{v}"' for v in value]
            out.append(",\n".join(items))
            out.append(pad + "\t]")
        elif isinstance(value, dict):
            out.append(f'{pad}\t"{key}" "{kind}"\n{_dump(value, depth + 1)}')
        else:
            out.append(f'{pad}\t"{key}" "{kind}" "{value}"')
    out.append(pad + "}")
    return "\n".join(out)


def _fresh_ids(fields):
    if "id" in fields:
        fields["id"] = ("elementid", str(uuid.uuid4()))
    for key, (kind, value) in list(fields.items()):
        if isinstance(value, dict):
            _fresh_ids(value)
        elif kind == "element_array":
            fields[key] = (kind, [(k, v) for k, v in value if isinstance(v, dict)])
            for _, v in fields[key][1]:
                _fresh_ids(v)


def _stream(mesh, array, name):
    return next(s for _, s in mesh[array][1]["streams"][1] if s["standardAttributeName"][1] == name)


class Map:
    def __init__(self):
        self.items, self.node, self.solids = [], 1, []

    def _new(self, template):
        kind, fields = copy.deepcopy(_by_node[template])
        self.node += 1
        fields["nodeID"] = ("int", str(self.node))
        fields["referenceID"] = ("uint64", "0x0")
        return kind, fields

    def _box(self, lo, hi, material, origin=(0, 0, 0)):
        assert all(a < b for a, b in zip(lo, hi)), (lo, hi)
        kind, fields = self._new(79)
        fields["origin"] = ("vector3", fmt(origin))
        fields["meshData"] = copy.deepcopy(fields["meshData"])
        mesh = fields["meshData"][1]
        mesh["materials"] = ("string_array", [material])
        pos = _stream(mesh, "vertexData", "position")
        old = [tuple(map(float, p.split())) for p in pos["data"][1]]
        mid = [(min(a) + max(a)) / 2 for a in zip(*old)]
        new = [tuple((hi if v[i] > mid[i] else lo)[i] - origin[i] for i in range(3)) for v in old]
        pos["data"] = ("vector3_array", [fmt(v) for v in new])
        # 贴图按世界坐标平铺，128 单位一格，便于目测尺寸
        normals = [tuple(map(float, n.split())) for n in _stream(mesh, "faceVertexData", "normal")["data"][1]]
        uv = [None] * len(normals)
        for edge, corner in enumerate(mesh["edgeVertexDataIndices"][1]):
            v = int(mesh["edgeVertexIndices"][1][edge])
            n, p = normals[int(corner)], new[v]
            axis = max(range(3), key=lambda i: abs(n[i]))
            assert (old[v][axis] > mid[axis]) == (n[axis] > 0)
            w = [p[i] + origin[i] for i in range(3)]
            uv[int(corner)] = (w[1] if axis == 0 else w[0], -w[1] if axis == 2 else -w[2])
        _stream(mesh, "faceVertexData", "texcoord")["data"] = (
            "vector2_array", [fmt((a / 128, b / 128)) for a, b in uv])
        return kind, fields

    def box(self, lo, hi, material, solid=True):
        self.items.append(self._box(lo, hi, material))
        if solid:
            self.solids.append((tuple(lo), tuple(hi)))

    def entity(self, template, origin, angles=(0, 0, 0), **props):
        kind, fields = self._new(template)
        fields["origin"], fields["angles"] = ("vector3", fmt(origin)), ("qangle", fmt(angles))
        old = fields["entity_properties"][1]
        if "classname" in props:
            old = {"id": old["id"]}
        old.update({k: ("string", str(v)) for k, v in props.items()})
        fields["entity_properties"] = ("EditGameClassProps", old)
        self.items.append((kind, fields))
        return fields

    def volume(self, template, lo, hi, **props):
        center = tuple((a + b) / 2 for a, b in zip(lo, hi))
        material = _by_node[template][1]["children"][1][0][1]["meshData"][1]["materials"][1][0]
        fields = self.entity(template, center, **props)
        fields["children"] = ("element_array", [self._box(lo, hi, material, center)])

    def prop(self, model, origin, yaw=0, **props):
        """yaw 按 Blender 构件坐标给。FBX 导入后 Blender −Y（正面）变成引擎 +X，这里减去该 90°。"""
        self.entity(122, origin, (0, yaw - 90, 0), **{
            "classname": "prop_static", "model": f"models/atb_kit/{model}.vmdl", "solid": 6,
            "disableshadows": 0, "rendercolor": "255 255 255", **props})

    def text(self, message, origin, yaw=0, size=0.25):
        """竖直文字，从 yaw 方向看过去可读。"""
        self.entity(36, origin, (0, yaw, 90), message=message, world_units_per_pixel=size,
                    fullbright=1, color="20 20 20 255")

    def shell(self, lo, hi, probe_top, probe=True):
        """天空盒外壳、环境光、光照贴图体积和导航。"""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        t = 16
        for a, b in (((x0 - t, y0 - t, z1), (x1 + t, y1 + t, z1 + t)),
                     ((x0 - t, y0 - t, z0 - t), (x1 + t, y1 + t, z0)),
                     ((x0 - t, y0 - t, z0), (x0, y1 + t, z1)), ((x1, y0 - t, z0), (x1 + t, y1 + t, z1)),
                     ((x0, y0 - t, z0), (x1, y0, z1)), ((x0, y1, z0), (x1, y1 + t, z1))):
            self.box(a, b, SKY, solid=False)
        self.box((x0 + 4, y0 + 4, z0 + 4), (x1 - 4, y1 - 4, probe_top), LIGHTMAP_RES, solid=False)
        self.entity(76, (0, 0, probe_top))
        self.entity(77, (0, 0, probe_top + 16), (58, 35, 0), skyintensity=2.5)
        if probe:
            self.entity(82, (0, 0, 0), targetname="atb_probe",
                        box_mins=fmt((x0 + 8, y0 + 8, z0 + 8)), box_maxs=fmt((x1 - 8, y1 - 8, probe_top)))
        self.items.append(self._new(85))

    def write(self, path, camera, lookat):
        root = copy.deepcopy(_root)
        root["world"][1]["children"] = ("element_array", self.items)
        root["defaultcamera"][1]["position"] = ("vector3", fmt(camera))
        root["defaultcamera"][1]["lookat"] = ("vector3", fmt(lookat))
        root["visbility"][1]["hiddenFlags"] = ("int_array", [])
        for key in ("nodeInstanceData", "m_ReferencedMeshSnapshots"):
            root[key] = ("element_array", [])
        root["rootSelectionSet"][1]["children"] = ("element_array", [])
        _fresh_ids(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_header + '\n\n"CMapRootElement"\n' + _dump(root, 0) + "\n", encoding="utf-8")
