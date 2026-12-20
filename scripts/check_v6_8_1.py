"""Run Blender's full V6.8 acceptance on the V6.8.1 pair and the new kit."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_8 as old
import check_v6_2_1 as heads
import modules_v6_8 as modules
from stream_v6_8_1 import KIT, NEW, path


def full(frames, ray):
    old.run(frames, ray)
    heads.heads(frames, ray)


def regression():
    base = old.prev.previous.previous.previous.baseline
    base.compare(version=NEW, south=list(base.south_doors()), test_heads=full)
    assert len(old.pairs) == 2 and old.pairs[0] == old.pairs[1]
    assert len(old.prev.signatures) == 2 and old.prev.signatures[0] == old.prev.signatures[1]
    print('PASS V6.8.1 pair', flush=True)


def kit():
    modules.DEST = path(KIT, NEW)
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(modules.DEST), use_scripts=False)
    assert len(bpy.data.texts['V6.8.1 | 材质索引'].as_string().splitlines()) == 23
    door = bpy.data.collections['V64 | D21 平开门']
    frame = next(o for o in door.objects if o.name.endswith('门套'))
    arm = next(o for o in door.objects if o.name.endswith('连杆'))
    board = next(o for o in bpy.context.scene.objects if '横移书写板' in o.name)
    for i in range(13):
        frame['开度'] = i/12
        frame.update_tag()
        board.location.x = -2.13*i/12
        bpy.context.view_layer.update()
        assert abs(board.matrix_local.translation.x+2.13*i/12)<1.e-5
        assert ((arm.matrix_world@Vector((0,.315,0)))-arm.constraints[0].target.matrix_world.translation).length<1.e-4
    print('PASS kit index, D21 link and sliding board at 13 positions', flush=True)
    import check_modules_v6_8
    assert check_modules_v6_8.DEST == path(KIT, NEW)
    print('PASS V6.8.1 assets', flush=True)


if __name__ == '__main__':
    if 'kit' not in sys.argv:
        regression()
    kit()
