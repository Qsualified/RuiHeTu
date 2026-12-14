"""3D flight planner. Positions refer to the breast, in metres, Z up, local Y forward."""
from math import cos,sin,atan2,pi,radians
import numpy as np

# Bird centres measured in the 2668 × 1822 painting. Sign indicates the apparent
# direction of the head. Positive angles turn to the north in the horizontal plane.
ORIGINAL = [
    (844,560,1), (1009,406,1), (633,253,1), (1177,259,1),
    (1377,188,1), (1618,264,-1), (2087,263,-1), (1420,410,1),
    (1764,370,-1), (2085,490,-1), (492,637,1), (1110,554,1),
    (1803,661,-1), (2150,656,-1), (892,775,-1), (1253,824,-1),
    (1990,811,1), (2357,807,-1)
]
FINAL_EYE=(0.,-106.,32.15)
FINAL_AIM=(0.,0.,46.115)
FINAL_MM=43.5
WIDTH=36.
PITCH=atan2(FINAL_AIM[2]-FINAL_EYE[2],-FINAL_EYE[1])


def elapsed(seconds_before_end):
    """Time relative to the last frame, including a smooth seven-second deceleration."""
    t=seconds_before_end
    return np.where(t < -7,t+3.01,.57*t-.43*7/pi*np.sin(pi*t/7))


def world_time(seconds):
    """Shared slow motion during the last seven seconds of the film."""
    return 56.99+elapsed(seconds-60.)


def goal(index,depth):
    px,py,sign=ORIGINAL[index]
    u=(px-35)/2668.
    v=py/1822.*1.032+.008
    h=depth*WIDTH/FINAL_MM
    up=(.5-v)*h*9/16
    return np.array([(u-.5)*h,FINAL_EYE[1]+depth*cos(PITCH)-up*sin(PITCH),
                     FINAL_EYE[2]+depth*sin(PITCH)+up*cos(PITCH)])


def positions(i,t,params):
    depth,bearing,radius,speed,ceiling,phase=params
    end=goal(i,depth)
    direction=ORIGINAL[i][2]
    heading=radians(bearing) if direction==1 else pi-radians(bearing)
    a=speed*direction/radius
    theta=heading+a*t+.037*(np.sin(t*.336+phase)-np.sin(phase))
    x=end[0]+direction*radius*(np.sin(theta)-sin(heading))
    y=end[1]-direction*radius*(np.cos(theta)-cos(heading))
    # A descending spiral with gentle vertical variations on the earlier circuits.
    u=np.clip(-t/37,0.,1.)
    z=end[2]+(ceiling-end[2])*(u*u*(3.-2.*u))
    z+=1.31*(np.sin(.217*t+phase)-sin(phase))+.3*(np.sin(.73*t-phase)+sin(phase))
    return np.stack([x,y,z],axis=-1)


def orientation(i,t,params):
    depth,bearing,radius,speed,ceiling,phase=params
    sign=ORIGINAL[i][2]
    heading=radians(bearing) if sign==1 else pi-radians(bearing)
    theta=heading+speed*sign/radius*t+.037*(np.sin(t*.336+phase)-sin(phase))
    velocity=(positions(i,t+.01,params)-positions(i,t-.01,params))*50
    pitch=np.arctan2(velocity[...,2],np.linalg.norm(velocity[...,:2],axis=-1))
    # 72 fps -> 24 fps, so the physical speed is three times the stage speed.
    bank=-sign*np.arctan(9*np.linalg.norm(velocity[...,:2],axis=-1)**2/(9.81*radius))
    bank+=.078*np.sin(.87*t+phase)+.041*np.sin(1.43*t-phase)
    return np.stack((pitch,bank,theta-pi/2),axis=-1)


def animate(roots):
    from cranes import movement
    frames=np.arange(0,1444,3)
    t=elapsed((frames-1440)/24.)
    for i,root in enumerate(roots):
        channels={}
        for prop,func in (('location',positions),('rotation_euler',orientation)):
            values=func(i,t,ROUTES[i])
            for k in range(3):
                channels[prop,k]=values[:,k]
        movement(root,frames,channels)
        root['画心坐标 / px']=ORIGINAL[i][:2]
        root['巡航速度 m/s']=ROUTES[i][3]*3


ROUTES = [
    (33.4, -48, 31.85, 3.793, 55.7, 0.26),
    (39.75, -49.4, 34.1, 3.8, 58.8, 0.31),
    (37.27, -47.464, 39.677, 3.267, 49.47, 0.378),
    (35.282, 45.746, 32.597, 3.329, 46.673, -1.986),
    (42.685, -14.587, 30.71, 3.96, 56.167, 3.04),
    (30.998, -56.177, 32.212, 3.158, 59.141, -1.082),
    (40.174, -64.885, 44.741, 4.21, 58.185, -2.085),
    (39.291, -46.615, 27.147, 3.891, 57.292, -1.138),
    (37.661, -24.512, 36.167, 4.298, 58.266, -0.101),
    (31.494, 47.971, 31.334, 4.188, 51.69, -0.855),
    (28.592, -49.263, 27.867, 3.373, 51.495, -3.054),
    (37.308, 28.761, 32.293, 3.023, 49.185, -2.992),
    (40.505, -39.317, 43.298, 3.188, 56.049, 2.947),
    (43.189, -26.036, 42.085, 4.13, 54.689, -0.138),
    (40.113, 43.947, 37.141, 3.105, 55.027, 0.038),
    (44.331, 9.094, 38.145, 3.296, 58.191, -1.079),
    (35.006, -30.863, 46.804, 3.091, 53.668, -1.072),
    (36.418, 54.34, 33.285, 3.268, 58.893, -0.708),
]

def falling_feathers(scene):
    """Loose contour feathers share the cranes' asymmetric vanes and barb material."""
    from random import Random
    import bpy
    from cranes import Mesh, WHITE, Z, part, movement

    coll=bpy.data.collections.new('08  随风 ｜ 落羽')
    scene.collection.children.link(coll)
    rng=Random(105)
    mats=bpy.data.meshes['白色尾羽'].materials
    # Frame of passage, position in metres, local resting height, size, sink rate.
    paths=[
        (23,(-16.53,-93.77,.662),-.329,1.04,.226),
        (258,(-5.69,-28.295,4.033),-.021,.816,.233),
        (348,(6.112,-20.438,13.765),12.018,.648,.298),
        (438,(-7.274,-17.675,17.509),12.009,1.12,.224),
        (757,(-11.234,-1.825,39.628),0.,.715,.158),
        (813,(-13.368,-4.724,38.594),0.,.942,.164),
    ]
    for _ in range(28):
        paths.append((720,(rng.uniform(-28,28),rng.uniform(-61,-29),
                            rng.uniform(12.25,36.53)),0.,rng.uniform(.52,1.),rng.uniform(.154,.325)))
    frames=np.arange(0,1444,3)
    for i,(when,(x,y,z),floor,size,rate) in enumerate(paths):
        mesh=Mesh(rng, True)
        mesh.feather([(0.,-.061,.006),(.003,-.017,-.011),
                      (.012,.043,-.004),(.002,.053,.013)],
                     Z,.035,WHITE,'plume',tip_normal=(.51,.12,.93),shaft=True,fray=87)
        feather=part(coll,'落羽 %02d'%(i+1),mesh.make('羽枝与羽轴',mats))
        feather.scale=(size,)*3
        time=world_time(frames/24)-when/24
        t=np.minimum(time,(z-floor)/rate)
        phase=rng.uniform(0,2*pi)
        beat=t*rng.uniform(3.1,5.19)+phase
        floatation=np.clip((z-floor-rate*t)*8,0,1)
        sway=np.sin(beat+.374*np.sin(1.95*t))
        movement(feather,frames,{
            ('location',0): x+rng.uniform(.146,.352)*t+.09*sway,
            ('location',1): y+.067*np.cos(.78*beat)+.096*np.sin(.72*t),
            ('location',2): z-rate*t+.031*np.sin(beat*2)*floatation,
            ('rotation_euler',0): (.356*sway+.085*np.cos(6*t))*floatation,
            ('rotation_euler',1): (.82*np.cos(beat)-.221)*floatation,
            ('rotation_euler',2): phase+.46*t+.286*sway,
        })

    # A moulted white feather caught on the surface of the western channel.
    down=Mesh(rng,True)
    down.feather([(0,-.104,.006),(.002,-.054,-.007),(.016,.06,.003),(.006,.099,.017)],
                 Z,.059,WHITE,'plume',tip_normal=(.4,.06,.92),shaft=True,fray=166)
    floating=part(coll,'御沟 · 浮羽',down.make('沾水的白羽',mats))
    t=world_time(frames/24)
    movement(floating,frames,{
        ('location',0): -16.49+.009*t+.016*np.sin(1.86*t),
        ('location',1): -100.547+.018*t+.022*np.sin(1.051*t),
        ('location',2): -.3305+.0016*np.sin(6.234*t),
        ('rotation_euler',0): .039*np.sin(4.18*t),
        ('rotation_euler',1): -.365+.087*np.sin(2.99*t),
        ('rotation_euler',2): 1.161+.35*np.sin(.728*t),
    })
