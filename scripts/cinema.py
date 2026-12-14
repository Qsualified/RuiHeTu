"""Camera blocking, optical breathing and focus tracks. All shots use the same world."""
import math
from math import pi,sin,cos,radians
import numpy as np
import bpy
from mathutils import Vector,Quaternion
import flight

SHOTS=[
    (1,120,'01 御沟 · 余光'),
    (121,222,'02 五凤 · 斜廊'),
    (223,300,'03 端门 · 金钉'),
    (301,396,'04 残篆 · 将息'),
    (397,540,'05 丹楹 · 七铺作'),
    (541,672,'06 觚棱 · 沿瓦而上'),
    (673,816,'07 左吻 · 回眸'),
    (817,960,'08 右吻 · 引颈'),
    (961,1152,'09 翔羽 · 相随'),
    (1153,1272,'10 回旋 · 云外'),
    (1273,1440,'11 清晓 · 瑞鹤图'),
]


def pose(shot,frame):
    begin,end,name=SHOTS[shot]
    u=(frame-begin)/(end-begin)
    t=frame/24
    smooth=u*u*(3-2*u)
    ramp=.46*u+.54*smooth
    roll=0.
    focus=None
    def glide(start,end,weight=ramp):
        return Vector(start).lerp(Vector(end),weight)
    if shot==0:
        eye=glide((-16.268,-103.55,.179),(-14.918,-83.25,5.09))
        eye.x-=1.15*sin(pi*u)
        eye.z-=.57*sin(pi*u)
        aim=glide((-21.04,-77.,-4.87),(-18.62,0,17.41),smooth)
        aim.x-=10.32*sin(pi*u)**2
        mm=24.4+2.6*ramp
        focus=3.48+47.1*smooth
        stop=4
    elif shot==1:
        eye=glide((-.21,-194.42,6.33),(.14,-139.622,14.2))
        aim=glide((0,0,17.23),(0,0,15.444))
        mm=23.98+9.75*smooth
        stop=5.6
    elif shot==2:
        eye=glide((-8.27,-34.717,1.118),(-3.716,-33.824,6.143))
        aim=glide((-2.371,-17.21,3.682),(.667,-21.738,10.952),.23*u+.77*smooth)
        mm=31.41+2.93*ramp
        stop=5.6
    elif shot==3:
        eye=glide((8.46,-22.851,13.539),(6.374,-22.621,13.669))
        eye.y-=.218*sin(pi*u)
        eye.z+=.095*sin(pi*u)
        aim=glide((6.919,-21.164,13.149),(6.966,-21.165,13.459))
        mm=41.1+1.56*ramp
        stop=3.6
        focus=(Vector((6.91,-21.162,13.262))-eye).length
    elif shot==4:
        eye=glide((-2.4,-20.866,15.127),(-12.077,-19.534,18.424))
        eye.y+=.522*sin(pi*u)
        aim=glide((-6.173,-13.641,16.81),(-16.73,-14.172,19.631))
        mm=30.3+4.12*u
        stop=4
        focus=7.47-2.034*ramp
        roll=-1.39*sin(pi*u)
    elif shot==5:
        eye=glide((-7.65,-13.736,27.389),(-11.723,-8.981,37.861))
        eye.z-=1.674*sin(pi*u)
        aim=glide((-9.14,-3.2,32.53),(-12.341,0,38.153))
        mm=28.14+.71*u
        rack=min(1.,1.38*u)
        focus=3.45+5.27*rack*rack*(3.-2.*rack)
        stop=6.3
        roll=1.2*sin(pi*u)
    elif shot==6:
        eye=glide((-10.894,-5.054,39.029),(-11.012,-3.985,40.269))
        eye.x+=.153*sin(pi*u)
        aim=glide((-12.414,0,39.708),(-12.448,0,39.832))
        mm=47.31+3.78*smooth
        stop=5
    elif shot==7:
        eye=glide((10.471,-4.84,39.771),(13.055,-2.63,40.881))
        aim=glide((12.3,-.013,40.132),(12.381,-.061,40.542),smooth)
        reach=min(1.,max(0.,(frame-827)/56.))
        perch=1.-reach*reach*(3.-2.*reach)
        eye.y-=1.92*perch
        aim.z-=.208*perch
        mm=61.58+13.18*ramp
        stop=5.6
    elif shot==8:
        phase=flight.elapsed(t-60)
        target=Vector(flight.positions(0,phase,flight.ROUTES[0]))
        yaw=flight.orientation(0,phase,flight.ROUTES[0])[2]+pi/2
        forward=Vector((cos(yaw),sin(yaw),0))
        left=Vector((-sin(yaw),cos(yaw),0))
        # Begin behind the right shoulder so the distant ridge clears the head.
        step=min(1.,(frame-begin)/70.)
        behind=1-step*step*(3.-2.*step)
        eye=target+left*(5.342-.86*ramp+.426*sin(pi*u))+forward*(-2.135+4.081*ramp-1.89*behind)
        eye.z+=1.765-3.275*ramp+.764*behind
        aim=target+forward*(.236-.044*u)
        aim.z-=.071*(1-smooth)
        mm=(45.83-3.22*smooth)*(1+.183*behind)
        stop=4.34
        focus=(target-eye).length-.04
        roll=-3.195*sin(pi*u)
    elif shot==9:
        eye=glide((26.223,-71.255,57.782),(10.382,-90.683,44.53))
        aim=glide((-4.11,-37.272,35.67),(-1.521,-56.309,37.724))
        mm=34.436+4.522*ramp
        stop=5.6
        roll=-2.135*(1-smooth)
    else:
        # Settle on the original relationship between ridge, sky and moving centres.
        ease=1-(1-u)**2.53 if u<1 else 1.
        eye=glide((8.651,-124.684,34.93),flight.FINAL_EYE,ease)
        aim=glide((1.856,0.,40.75),flight.FINAL_AIM,ease)
        mm=34.47+(flight.FINAL_MM-34.47)*ease
        stop=8
        focus=67.33-16.55*ease
    # Breathing in the lens and sub-millimetric vibration in the support.
    if focus is None:
        focus=(aim-eye).length
    damp=1-smooth if shot==10 else 1.
    mm*=1+damp*(.00127*sin(1.14*t)+.0041/(focus+.06))
    up=Vector((.0028*sin(2.43*t),.00255*cos(3.08*t),.00256*sin(2.967*t)))
    eye+=up*damp
    roll+=damp*(.048*sin(.8*t)+.024*sin(1.941*t+.5))
    q=(aim-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    return eye,q,mm,focus,stop


def create(scene):
    collection=bpy.data.collections.new('10  摄影 ｜ 十一镜 · 24 fps')
    scene.collection.children.link(collection)
    for i,(begin,end,name) in enumerate(SHOTS):
        body=bpy.data.cameras.new(name)
        camera=bpy.data.objects.new(name,body)
        collection.objects.link(camera)
        body.clip_end={2:76.,3:40.,4:150.}.get(i,460.)
        body.clip_start=.061
        body.sensor_width=36.
        body.display_size=.534
        camera.rotation_mode='QUATERNION'
        body.dof.use_dof=True
        body.dof.aperture_blades=9
        body.dof.aperture_ratio=1.064
        body.passepartout_alpha=1.
        previous=None
        for frame in sorted(set(range(begin-2,end+4,2))|{begin,end}):
            eye,q,mm,focus,stop=pose(i,frame)
            if previous and q.dot(previous)<0:
                q.negate()
            camera.location=eye
            camera.rotation_quaternion=q
            previous=q
            body.lens=mm
            body.dof.aperture_fstop=stop
            body.dof.focus_distance=focus
            camera.keyframe_insert('location',frame=frame)
            camera.keyframe_insert('rotation_quaternion',frame=frame)
            body.keyframe_insert('lens',frame=frame)
            body.dof.keyframe_insert('focus_distance',frame=frame)
        # Use the same froxel budget over the visible depth of each set.
        scene.render.motion_blur_shutter=.178 if i==4 else .278
        for frame in (begin,end):
            scene.render.keyframe_insert('motion_blur_shutter',frame=frame)
        marker=scene.timeline_markers.new(name,frame=begin)
        marker.camera=camera
        if i==0:
            scene.camera=camera
    return collection


def optics(scene):
    """Post-lens colour and diffusion only; the image comes from the one 3D render."""
    comp=bpy.data.node_groups.new('镜头 · 霞光','CompositorNodeTree')
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    effect=scene.compositor_effects.new('清晓 · 漫射柔光')
    effect.node_group=comp
    scene.render.use_compositing=True
    raw=comp.nodes.new('CompositorNodeRLayers')
    raw.location=(-740,0)
    sat=comp.nodes.new('CompositorNodeHueSat')
    sat.location=(-420,0)
    sat.inputs['Saturation'].default_value=.954
    sat.inputs['Value'].default_value=1.037
    glow=comp.nodes.new('CompositorNodeGlare')
    glow.location=(-165,0)
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Quality'].default_value='High'
    glow.inputs['Threshold'].default_value=.634
    glow.inputs['Saturation'].default_value=.882
    glow.inputs['Smoothness'].default_value=.31
    glow.inputs['Strength'].default_value=.144
    glow.inputs['Size'].default_value=.43
    lens=comp.nodes.new('CompositorNodeLensdist')
    lens.location=(115,0)
    lens.inputs['Distortion'].default_value=.0014
    lens.inputs['Dispersion'].default_value=.0017
    lens.inputs['Fit'].default_value=True
    out=comp.nodes.new('NodeGroupOutput')
    out.location=(394,0)
    for a,b in zip((raw,sat,glow,lens),(sat,glow,lens,out)):
        comp.links.new(a.outputs['Image'],b.inputs['Image'])

