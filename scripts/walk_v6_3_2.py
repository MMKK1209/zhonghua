"""Continuous atrium-to-classroom camera. Render PNG frames, keeping saved door animation intact."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6 import edge
from stream_v6_3_2 import ROOT, MODELS, FFL, X, world, camera, render_setup

FPS = 20
SECONDS = 22
COUNT = FPS*SECONDS
FRAMES = ROOT.parent/'build'/'walk632'
DOOR = X(931.5)
Z1 = 4.162+1.62
Z2 = FFL+1.62


def poses():
    # Seconds, eye position, clockwise yaw from local north, elevation.
    # Sample both flights on the open lane between the handrails.
    controls = [
        (0,35.2,23.0,Z1,32,12),
        (1.5,36.45,25.05,Z1,29,9),
        (3,37.94,27.27,Z1,23,13),
        (4,*edge(0,.12,Z1+.065),20,16),
        (5.6,*edge(.20,.12,Z1+1.33),20,16),
        (7.2,*edge(.40,.12,Z1+2.5),20,12),
        (8.5,*edge(.57,.12,Z1+2.56),20,14),
        (10.2,*edge(.785,.12,Z1+3.84),20,15),
        (11.9,*edge(1,.12,Z2),14,8),
        (13,42.82,40.99,Z2,-9,3),
        (14.5,42.12,43.18,Z2,-24,1),
        (16,40.59,45.10,Z2,-14,1),
        (17,DOOR,46.48,Z2,-3,0),
        (18.3,DOOR,48.28,Z2,6,-2),
        (19.4,39.88,49.56,Z2,34,-6),
        (21,39.83,51.24,Z2,62,-6),
        (22,39.83,51.70,Z2,72,-5)]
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
    scene.frame_set(46)
    dep = bpy.context.evaluated_depsgraph_get()
    last = None
    for i,(p,_) in enumerate(poses()):
        center = world(p)
        if last is not None:
            delta = center-last
            assert delta.length<.12
            for dz in (-1.24,-.65,0,.26):
                for dx in (-.19,0,.19):
                    start = last+Vector((dx,0,dz))
                    hit,loc,_,_,o,_ = scene.ray_cast(dep,start,delta.normalized(),distance=delta.length)
                    assert not hit,(i,p,dz,dx,o.name,loc)
        hit,loc,_,_,o,_ = scene.ray_cast(dep,center,Vector((0,0,-1)),distance=2)
        assert hit and 1.38<center.z-loc.z<1.85,(i,p,o,loc)
        last = center
    print('PASS: continuous camera clearance and floor support',COUNT,'positions')
    scene.frame_set(1)


def render():
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/'STREAM_V6_3_2.blend'),use_scripts=False)
    s = bpy.context.scene
    bpy.context.window.view_layer = s.view_layers['整楼']
    check_path(s)
    if 'check' in sys.argv:
        return
    FRAMES.mkdir(parents=True,exist_ok=True)
    s.frame_set(46)
    s.camera = camera('Walk',(35,23,6),(39,31,7),18)
    render_setup(s)
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 960,540,100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 12
    s.cycles.samples = 6
    s.cycles.max_bounces = 5
    for i,(eye,target) in enumerate(poses()):
        if 'sample' in sys.argv and i not in (0,80,134,196,255,310,355,386,439):
            continue
        path = FRAMES/f'{i:04}.png'
        if 'resume' in sys.argv and path.exists():
            continue
        s.camera.location = world(eye)
        s.camera.rotation_euler = (world(target)-world(eye)).to_track_quat('-Z','Y').to_euler()
        s.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    render()
