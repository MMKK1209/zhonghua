"""Controlled daylight study. All geometry and light experiments are in memory only."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_4 import NEW, OUT, SKY, PREFIX, read
from stream_v6_8_1 import project, unfold, UV
from stream_v6_4 import render_setup, daylight, TURN, world
from check_v6_3_1 import local

SUN = {'high': (.073,-.175,1), 'low': (-1,-.46,.365)}
SILL, HEAD = 25.66, 26.04
GLASS = 'V5 | 天窗透光面'
TRIAL = 'GEO-V6.8.4 | 西侧试窗（仅对照）'


def trial(s):
    """Lower only the 31 west closure panels, keeping all folds and roof ribs."""
    o = s.objects[SKY]
    m = o.data
    assert m.users == 1 and len(m.polygons) == 1428
    ids = {v for i in range(1056,1242) for v in m.polygons[i].vertices}
    assert len(ids) == 31*8
    assert not ids.intersection(v for p in m.polygons if not 1056 <= p.index < 1242 for v in p.vertices)
    lowered = 0
    for i in ids:
        v = m.vertices[i]
        x,y,z = local(o.matrix_world@v.co)
        assert abs(abs(x-29.25)-.10)<.0001 and 20.599<y<40.201
        if abs(z-26.25)<.0001:
            v.co.z += SILL-z
            lowered += 1
    assert lowered == 124
    m.update()
    m.uv_layers.remove(m.uv_layers[UV])
    project(m)
    unfold(m)
    verts, faces, slots = [], [], []
    def box(x0,x1,y0,y1,z0,z1,glass=False):
        n = len(verts)
        verts.extend((x-29.25,y-30.4,z-26) for z in (z0,z1)
                     for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)))
        for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            faces.append(tuple(i+n for i in f))
            slots.append(int(glass))
    # Clear of the folded end panels. End jambs close against their inner faces.
    a, b = 20.67, 40.13
    box(29.15,29.35,a,b,HEAD,26.08)
    for i in range(17):
        y = a+.04+i*(b-a-.08)/16
        box(29.15,29.35,y-.04,y+.04,SILL,HEAD)
        if i < 16:
            box(29.238,29.262,y+.04,y+(b-a-.08)/16-.04,SILL,HEAD,True)
    mesh = bpy.data.meshes.new(TRIAL)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(m.materials[1])
    mesh.materials.append(bpy.data.materials[GLASS])
    for p, slot in zip(mesh.polygons,slots):
        p.material_index = slot
    mesh.update()
    project(mesh)
    obj = bpy.data.objects.new(TRIAL, mesh)
    o.users_collection[0].objects.link(obj)
    obj.location = world(Vector((29.25,30.4,26)))
    obj.rotation_euler = TURN.to_euler()
    bevel = obj.modifiers.new('边缘','BEVEL')
    bevel.width, bevel.segments = .003, 2
    bpy.context.view_layer.update()


def render():
    assert bpy.app.background
    s = read('STREAM',NEW)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s,True)
    for mat in bpy.data.materials:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                assert not n.inputs['Emission Strength'].is_linked
                n.inputs['Emission Strength'].default_value = 0
            assert n.type != 'EMISSION'
    draft = 'draft' in sys.argv
    s.cycles.samples = 5 if draft else 48
    s.cycles.seed = 683
    s.render.resolution_x, s.render.resolution_y = (480,300) if draft else (1440,900)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    target = OUT.parent.parent.parent/'build' if draft else OUT
    target.mkdir(parents=True,exist_ok=True)
    sky = s.objects[SKY].data
    assert sky.materials[2].name == GLASS
    cap = bpy.data.materials.new('试验 | 不透光盖板')
    if cap.node_tree is None:
        cap.use_nodes = True
    bs = next(n for n in cap.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (.68,.68,.68,1)
    for side in ('closed','trial'):
        if side == 'trial':
            trial(s)
        for sun, direction in SUN.items():
            s.objects['SUN-西南'].rotation_euler = (TURN@Vector(direction)).to_track_quat('Z','Y').to_euler()
            for top in ('glass','cap'):
                sky.materials[2] = bpy.data.materials[GLASS] if top=='glass' else cap
                views = ['North']
                if top == 'glass' and sun == 'low':
                    views += ['West','Eaves']
                for view in views:
                    key = '_'.join((view,sun,side,top))
                    if 'only' in sys.argv and key not in sys.argv:
                        continue
                    s.camera = s.objects[PREFIX+view]
                    s.view_settings.exposure = {'North':1.25, 'West':1.0, 'Eaves':-1.5}[view]
                    s.render.filepath = str(target/(key+'.png'))
                    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    render()
