"""Reopen the two V6.4 models, run V6.3.2 tests, then check the photo-led surfaces."""
from pathlib import Path
import sys
from hashlib import sha256
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v6_3_2 as baseline
from stream_v6_4 import RECIPES, PITCH, UV, SHOTS
from stream_v6 import FLIGHTS, edge
from stream_v6_3_2 import MODELS

new = []


def material_state(m):
    def values(v):
        return tuple(v) if hasattr(v,'__len__') and not isinstance(v,str) else v
    state = [m.name,m['照片'],m['可见特征'],m['参数说明']]
    for node in m.node_tree.nodes:
        state.append((node.name,node.type,getattr(node,'operation',None),
                      [values(s.default_value) for s in node.inputs if hasattr(s,'default_value')]))
        if node.type=='TEX_IMAGE':
            im = node.image
            assert im.packed_file and im.size[0]==im.size[1]
            assert im.size[0]/PITCH==m['纹理密度 px/m']
            state.append((im.name,sha256(im.packed_file.data).hexdigest()))
        if node.type=='UVMAP':
            assert node.uv_map==UV
    state += sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                    for l in m.node_tree.links)
    return sha256(repr(state).encode()).hexdigest()


def inspect(s):
    mats = [m for m in bpy.data.materials if m.name.startswith('MAT_V64_')]
    assert len(mats)==len(RECIPES) and all(m.asset_data for m in mats)
    assert {m['类型'] for m in mats}==set(RECIPES)
    sig = {m.name:material_state(m) for m in mats}
    assert len({o.name for o in s.objects if o.type=='CAMERA' and o.name.startswith('V6.4 |')})==len(SHOTS)
    touched = [o for o in s.objects if 'V6.4 表面' in o]
    assert len(touched)==41
    uses = set()
    checked = 0
    for o in touched:
        mesh = o.data
        layer = mesh.uv_layers[UV]
        h = sha256(repr([tuple(row) for row in o.matrix_world]).encode())
        h.update(repr([m.name for m in mesh.materials]).encode())
        for seq,name,k,dtype in [(mesh.vertices,'co',3,np.float32),(mesh.loops,'vertex_index',1,np.int32),
                                 (mesh.polygons,'material_index',1,np.int32),(layer.data,'uv',2,np.float32)]:
            arr = np.empty(len(seq)*k,dtype=dtype)
            seq.foreach_get(name,arr)
            assert np.isfinite(arr).all()
            h.update(arr.tobytes())
        sig[o.name] = h.hexdigest()
        for face in mesh.polygons:
            mat = mesh.materials[face.material_index]
            if '类型' not in mat:
                continue
            uses.add(mat['类型'])
            if mat['类型'] not in ('seat','rail','fin','field','step','panel'):
                continue
            ids = list(face.loop_indices)
            for i,j in zip(ids,ids[1:]+ids[:1]):
                a,b = (mesh.vertices[mesh.loops[t].vertex_index].co for t in (i,j))
                dist = (a-b).length
                uv = (layer.data[i].uv-layer.data[j].uv).length*PITCH
                assert abs(dist-uv)<max(.000025,dist*.004),(o.name,face.index,dist,uv)
                checked += 1
            if mat['类型']=='seat' and face.normal.z>.99:
                assert abs(layer.data[ids[0]].uv.y-layer.data[ids[1]].uv.y)<1e-5
            if mat['类型']=='fin' and abs(face.normal.z)<.01:
                for i in ids:
                    dz = mesh.vertices[mesh.loops[i].vertex_index].co.z-mesh.vertices[mesh.loops[ids[0]].vertex_index].co.z
                    assert abs((layer.data[i].uv.x-layer.data[ids[0]].uv.x)*PITCH-dz)<1e-5
    assert uses==set(RECIPES)
    for flight,(start,end) in enumerate(FLIGHTS):
        for row in range(5):
            z = 4.15+2.5*flight+.5*(row+1)
            for j in range(4):
                for frac,dz,key in [(.31,.043,'木座面'),(.83,.014,'面层基层')]:
                    p = edge(start+(end-start)*(row+frac)/5,.48+.505*(j+.5)/4,z+.08)
                    obj,hit = baseline.probe(p,(0,0,-1),.1)
                    assert key in obj.name and abs(hit.z-z-dz)<.0001,(obj.name,hit,z)
    print('PASS: all 10 finishes, 41 meshes,',checked,'UV edge checks, 80 board/rear strip probes')
    new.append(sig)


def test(frames,ray):
    baseline.test(frames,ray)
    inspect(bpy.context.scene)


if __name__=='__main__':
    baseline.compare(version='V6_4',south=list(baseline.south_doors()),test_heads=test)
    for pair in (baseline.check_v6_3.signatures,baseline.overhead.signatures,baseline.signatures,new):
        assert len(pair)==2 and pair[0]==pair[1],[k for k,v in pair[0].items() if pair[1].get(k)!=v]
    print('PASS: V6.4 matches in both models, material graphs, packed textures, UV and V6.3.2 regressions')
