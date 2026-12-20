"""One continuous 2F take from the public stair to the arriving elevator."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_6 import ROOT, MODELS, FFL, X, TURN, world, camera, lighting, set_lift

FPS = 20
SECONDS = 20
COUNT = FPS*SECONDS
FRAMES = ROOT.parent/'build'/'walk66'
DOOR = X(749.5)


def poses():
    z = FFL+1.62
    controls = [
        (0,42.55,39.86,z,8,5),
        (2,42.28,42.19,z,-6,3),
        (3.8,41.11,44.39,z,-50,0),
        (5.7,38.54,45.34,z,-92,-3),
        (7.3,36.0,45.53,z,-115,-7),
        (9.1,33.14,45.6,z,-88,0),
        (10.4,31.13,45.84,z,-49,1),
        (11.9,29.02,45.97,z,-77,1),
        (13.3,27.29,45.47,z,-133,-3),
        (14.8,DOOR,44.06,z,-179,-4),
        (16.4,DOOR,42.20,z,-180,-4),
        (17.7,DOOR,41.55,z,-180,-4),
        (19.2,DOOR,39.89,z,-180,-5),
        (20,DOOR,39.20,z,-180,-6)]
    for frame in range(COUNT):
        t = frame*SECONDS/(COUNT-1)
        i = next(j for j in range(len(controls)-1) if controls[j+1][0]>=t)
        a,b,c,d = [controls[max(0,min(len(controls)-1,j))] for j in (i-1,i,i+1,i+2)]
        dt = c[0]-b[0]
        u = (t-b[0])/dt
        def interp(k):
            left = (c[k]-a[k])*dt/(c[0]-a[0])
            right = (d[k]-b[k])*dt/(d[0]-b[0])
            if b[k] == c[k]:
                return b[k]
            return b[k]+(c[k]-b[k])*u*u*(3-2*u)+u*(1-u)*((1-u)*left-u*right)
        x,y,z,yaw,pitch = map(interp,range(1,6))
        h = math.radians(yaw)
        eye = Vector((x,y,z))
        yield eye,eye+Vector((math.sin(h),math.cos(h),math.tan(math.radians(pitch))))


def check_path(scene):
    set_lift(scene,1,1)
    dep = bpy.context.evaluated_depsgraph_get()
    last = None
    for i,(p,_) in enumerate(poses()):
        center = world(p)
        if last is not None:
            delta = center-last
            assert delta.length<.12
            for dz in (-1.24,-.65,0,.26):
                for dx in (-.19,0,.19):
                    start = last+TURN@Vector((dx,0,dz))
                    hit,loc,_,_,o,_ = scene.ray_cast(dep,start,delta.normalized(),distance=delta.length)
                    assert not hit,(i,p,dz,dx,o.name,loc)
        hit,loc,_,_,o,_ = scene.ray_cast(dep,center,Vector((0,0,-1)),distance=2)
        assert hit and 1.38<center.z-loc.z<1.85,(i,p,o,loc)
        last = center
    print('PASS: continuous camera clearance and floor support',COUNT,'positions')
    set_lift(scene,0)


def render():
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/'STREAM_V6_6.blend'),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    check_path(s)
    if 'check' in sys.argv:
        return
    FRAMES.mkdir(parents=True,exist_ok=True)
    set_lift(s,1,0)
    s.camera = camera('Walk66',(42,40,10.78),(43,47,11),20)
    lighting(s)
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 960,540,100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 12
    s.cycles.samples = 6
    s.cycles.max_bounces = 5
    for i,(eye,target) in enumerate(poses()):
        if 'sample' in sys.argv and i not in (0,80,144,212,255,310,355,386,399):
            continue
        path = FRAMES/f'{i:04}.png'
        if i>=315:
            u = min(1.,(i-315)/30)
            if i<=345 or 'sample' in sys.argv:
                set_lift(s,1,u*u*(3-2*u))
        if 'resume' in sys.argv and path.exists():
            continue
        s.camera.location = world(eye)
        s.camera.rotation_euler = (world(target)-world(eye)).to_track_quat('-Z','Y').to_euler()
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    render()
