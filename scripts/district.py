"""宣德门外 · 斜廊、朵楼与阙、御沟、上元余饰。"""
from math import sin,cos,atan2,hypot,pi,tau,radians
from pathlib import Path
import random

import bpy
from mathutils import Vector
from arch_geometry import PALETTE, Mesh, repeat
from masonry import plinth, instance, railing
import festival


def foundation(coll,name,x,y,w,d,h,theta=0):
    wall=Mesh()
    # Lime footing, grey brick on a rammed core, alternating courses and fascia.
    fl=1.78*h/12.
    plinth(wall,0,0,(w+fl,d+fl),(w,d),-.025,h-.38,'brick')
    for height,extra,thickness,mat in [
        (.21,.45,.46,'slab'),(.522,.376,.15,'trim'),(.711,.184,.194,'limestone'),
        (h-1.291,.171,.12,'trim'),(h-1.145,.254,.145,'slab'),
        (h-.942,.221,.194,'limestone'),(h-.678,.414,.315,'slab'),
        (h-.422,.574,.174,'trim'),(h-.245,.432,.194,'limestone'),
        (h-.08,.296,.16,'court')]:
        ext=extra+fl*(1-height/h)
        wall.box((0,0,height),(w+ext,d+ext,thickness),mat)
    for sx in (-1,1):
        for sy in (-1,1):
            for j in range(round((h-2.13)/.52)):
                v=.802+j*.52
                t=fl*(1-(v+.26)/h)*.50
                wall.box((sx*(w*.5+t-.298),sy*(d*.5+t-.192),v+.26),
                         (.795 if j%2 else .904,.533 if j%2 else .459,.507),'limestone')
    obj=wall.object(coll,name,.016)
    obj.location=(x,y,0)
    obj.rotation_euler[2]=theta
    return obj


def return_stairs(coll):
    steps=Mesh()
    for sign in (-1,1):
        x=31.25*sign
        for j in range(80):
            y=18.46+j*.495
            high=12-.15*j
            steps.box((x,y+.25,high*.5-.006),(6.13,.5,high-.008),'slab')
            steps.box((x,y+.291,high-.044),(6.12,.488,.085),'trim')
        for s in (-1,1):
            u=x+2.98*s
            steps.beam((u,18.421,12.06),(u,58.04,.1),.387,.315,'limestone')
            steps.beam((u,18.421,12.93),(u,58.04,.97),.115,.106,'red')
            steps.beam((u,18.421,12.476),(u,58.04,.516),.086,.144,'jade')
            for j in range(17):
                y=18.55+2.46*j
                z=12-.743*j
                steps.box((u,y,z+.552),(.172,.172,1.123),'pillar')
                steps.egg((u,y,z+1.16),(.116,.116,.154),'bronze',10,5)
    steps.object(coll,'陛道 · 自宫内登楼',.008)


def passage(coll,arc,festival_assets,start,end,z):
    x0,y0=start
    x1,y1=end
    a=atan2(y1-y0,x1-x0)
    distance=hypot(x1-x0,y1-y0)
    n=round(distance/5)
    w=distance/n
    for j in range(n):
        x=x0+w*(j+.5)*cos(a)
        y=y0+w*(j+.5)*sin(a)
        instance(coll,arc['corridor'],(x,y,z),a,(w/5,1,1))
        for side in (-1,1):
            typ=('lamp','dim','silk','dim')[(j+(side==1)*2)%4]
            instance(coll,festival_assets[typ],(x-2.21*side*sin(a),y+2.21*side*cos(a),z+3.157),a,(.81,)*3)


def suspend(scene, coll, assets):
    """Tie every lamp and curtain rod to its own eave, including rising corner bays."""
    graph = bpy.context.evaluated_depsgraph_get()
    cords = Mesh()
    lamps = (assets['lamp'], assets['silk'], assets['dim'], assets['ball'])
    for obj in coll.objects:
        if obj.instance_collection in lamps:
            attachments = [obj.location]
            radius = .032 if obj.instance_collection == assets['ball'] else .012
        elif obj.instance_collection == assets['drape']:
            attachments = [obj.matrix_world @ Vector((x, 0, -.04)) for x in (-2.21, 2.21)]
            radius = .019
        else:
            continue
        for x, y, z in attachments:
            hit, point, *_ = scene.ray_cast(graph, (x, y, z+.06), (0, 0, 1), distance=5)
            if not hit:
                raise ValueError(f"灯帷上方未找到承托木件 {obj.name} @ {(x, y, z)}")
            top = point.z
            cords.tube([(x, y, z-.013), (x, y, top+.013)], radius, 'brown', 7)
            cords.egg((x, y, top), (radius*2.1, radius*2.1, radius*1.7), 'bronze', 8, 4)
            cords.egg((x, y, z), (radius*1.5, radius*1.5, radius*2.0), 'bronze', 8, 4)
    cords.object(coll, '承绳 · 灯络与帘钩')


def wings(scene,arc,assets):
    coll=bpy.data.collections.new('02  五凤 ｜ 斜廊 · 曲尺朵楼 · 东西阙')
    scene.collection.children.link(coll)
    return_stairs(coll)
    for s in (-1,1):
        x=63*s
        foundation(coll,'转角楼台',x,-9,26.92,19.703,12)
        instance(coll,arc['wing'],(x,-9,12))
        # The axial bay carries the return corridor. Use the adjoining inner bay.
        instance(coll,assets['ball'],(57*s,-15.735,17.47))
        instance(coll,assets['silk'],(69*s,-14.75,16.76))
        for side in (-1,1):
            instance(coll,assets['dim'],(x+6*side,-3.25,16.76))
        for a,b in [((-13,-9.45),(-4.2,-9.45)),((4.2,-9.45),(13,-9.45)),
                    ((13,-9.45),(13,9.45)),((13,9.45),(-13,9.45)),
                    ((-13,9.45),(-13,6.6)),((-13,-3.31),(-13,-9.45))]:
            railing(coll,'朱阑',(x+a[0]*s,-9+a[1]),(x+b[0]*s,-9+b[1]),12)
        theta=atan2(-6.908,26.9*s)
        foundation(coll,'斜廊墩台',45.38*s,-6.21,11.56,9.3,11.992,theta)
        passage(coll,arc,assets,(27.46*s,-1.68),(54.36*s,-8.588),12)
        for diff in (-4.16,4.18):
            railing(coll,'朱阑',(40.9*s,-5.13+diff),(49.6*s,-7.36+diff),11.999)
        foundation(coll,'行廊垣',x,-31.66,8.98,27.95,11.989)
        passage(coll,arc,assets,(x,-14.2),(x,-47.14),12)
        for side in (-1,1):
            railing(coll,'朱阑',(x+side*4.17,-18.66),(x+side*4.17,-43.96),11.995)
        for y,z,w,d,scale,kind in [
            (-53.39,12,15.91,20.21,1.,'tower'),
            (-68.32,9.53,10.71,10.32,1.,'child'),
            (-77.76,7.28,9.66,8.92,.84,'child')]:
            angle=-s*pi/2
            foundation(coll,'母阙' if kind=='tower' else '子阙',x,y,w,d,z)
            instance(coll,arc[kind],(x,y,z),angle,(scale,)*3)
            for side in (-1,1):
                u=x+side*(w/2-.29)
                railing(coll,'朱阑',(u,y-d/2+.28),(u,y+d/2-.28),z,True)
                if kind=='tower':
                    for i in (-1,0,1):
                        instance(coll,assets['dim' if i==side else 'lamp'],(x+side*4.063,y+4.22*i,z+3.88),angle)
                else:
                    instance(coll,assets['silk' if side==-s else 'dim'],
                             (x+side*1.985*scale,y,z+2.81*scale),angle,(.81,)*3)
            railing(coll,'朱阑',(x-w/2+.28,y-d/2+.28),(x+w/2-.28,y-d/2+.28),z)
        for side in (-1,1):
            instance(coll,assets['banner'],(x-6.03*s,-53.41+side*7.81,12),-s*.49,(.79,)*3)
    suspend(scene, coll, assets)
    return coll


def palace_wall_sector():
    group=bpy.data.collections.new('禁垣 · 夹道')
    wall=Mesh()
    plinth(wall,0,0,(20,8.82),(20,6.46),0,8.99,'brick')
    for z,w,h,mat in [(.216,9.05,.44,'slab'),(.563,8.93,.195,'trim'),
                      (8.437,6.837,.196,'limestone'),(8.65,7.024,.228,'trim'),(8.878,6.943,.207,'slab')]:
        wall.box((0,0,z),(20,w,h),mat)
    for sign in (-1,1):
        y=sign*2.799
        wall.box((0,y,9.465),(20,.763,1.012),'red')
        wall.box((0,y,9.954),(20,.926,.106),'line')
        for j in range(8):
            x=-8.75+j*2.5
            wall.box((x,y,9.453),(.177,.806,.982),'pillar')
        wall.box((0,y,10.325),(20,.18,.13),'ridge')
        for side in (-1,1):
            wall.beam((-10,y+side*.29,10.121),(10,y+side*.29,10.121),.68,.119,'tile')
            for k in range(79):
                x=(k+.5)*20/79-10
                wall.tube([(x,y,10.318),(x,y+side*.683,10.111)],.072,'pale' if k%3 else 'ridge',6)
    wall.object(group,'宫墙 · 筒瓦压顶')
    return group


def moat_material():
    water=bpy.data.materials.new('御沟 · 风过水面')
    PALETTE['water']=water
    water.diffuse_color=(.063,.152,.159,1.)
    tree=water.node_tree
    bsdf=tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value=(.022,.061,.065,1)
    bsdf.inputs['Metallic'].default_value=.31
    bsdf.inputs['Roughness'].default_value=.14
    bsdf.inputs['IOR'].default_value=1.333
    bsdf.inputs['Coat Weight'].default_value=.76
    bsdf.inputs['Coat Roughness'].default_value=.079
    co=tree.nodes.new('ShaderNodeTexCoord')
    co.location=(-1440,250)
    prev=None
    for j in range(2):
        m=tree.nodes.new('ShaderNodeMapping')
        m.location=(-1136,454-j*591)
        m.inputs['Scale'].default_value=[(1.13,3.64,1),(9.9,2.39,1.)][j]
        tree.links.new(co.outputs['Object'],m.inputs[0])
        m.inputs['Rotation'].default_value[2]=radians(12.3 if j else -3.5)
        for frame in (1,1440):
            m.inputs['Location'].default_value=(frame*(-.0023-j*.002),.003*frame,0.)
            m.inputs['Location'].keyframe_insert('default_value',frame=frame)
        n=tree.nodes.new('ShaderNodeTexNoise')
        n.location=(-832,454-j*591)
        n.inputs['Scale'].default_value=3.
        n.inputs['Detail'].default_value=3.2
        n.inputs['Roughness'].default_value=.44
        n.inputs['Distortion'].default_value=.1 if j==0 else .04
        tree.links.new(m.outputs[0],n.inputs[0])
        b=tree.nodes.new('ShaderNodeBump')
        b.location=(-575+j*245,345-j*409)
        b.inputs['Distance'].default_value=.029 if j==0 else .008
        b.inputs['Strength'].default_value=.28 if j==0 else .21
        tree.links.new(n.outputs[0],b.inputs['Height'])
        if prev:
            tree.links.new(prev,b.inputs['Normal'])
        prev=b.outputs['Normal']
    tree.links.new(prev,bsdf.inputs['Normal'])
    keys=tree.animation_data
    for curve in keys.action.layers[0].strips[0].channelbag(keys.action_slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation='LINEAR'


def imperial_way(scene):
    coll=bpy.data.collections.new('03  御街 ｜ 甃沟 · 行马 · 广庭')
    scene.collection.children.link(coll)
    moat_material()
    floor=Mesh()
    water=Mesh()
    curbs=Mesh()
    path=Mesh()
    pavers=Mesh()
    rng=random.Random(1951)
    floor.box((0,40,-1.591),(1500,1500,1.62),'bed')
    floor.box((0,291.5,-.395),(1410,733,.79),'court')
    floor.box((0,-215,-.4075),(27.65,280,.815),'court')
    floor.box((0,-493,-.395),(1330,276,.79),'court')
    for s in (-1,1):
        floor.box((s*356.75,-215,-.426),(677,280,.852),'court')
        water.box((16*s,-215,-.658),(4.52,280,.646),'water')
        for u in (13.858*s,18.142*s):
            floor.box((u,-215,-.477),(.503,280,.918),'brick')
            for j in range(160):
                y=-75-(j+.5)*1.75
                curbs.box((u,y,.072+rng.uniform(-.006,.006)),(.621,1.739,.202),'trim')
                curbs.box((u,y,-.113),(.55,1.739,.155),'slab')
        for y in (-75.14,-354.94):
            floor.box((s*16,y,-.452),(4.533,.377,.911),'brick')
            curbs.box((s*16,y,.067),(3.67,.451,.198),'trim')
        for lo,hi in [(-76,-104),(-110,-148),(-154,-196),(-202,-267),(-273,-333)]:
            railing(coll,'朱杈',(19.243*s,lo),(19.243*s,hi),0)
            railing(coll,'黑杈',(41.09*s,lo),(41.09*s,hi),0)
        for y in (-107,-151,-199,-270):
            path.box((16*s,y,.238),(5.84,4.78,.202),'slab')
            path.box((16*s,y,.041),(5.13,4.53,.213),'trim')
            for side in (-1,1):
                railing(coll,'朱阑',(s*13.224,y+side*2.2),(s*18.776,y+side*2.2),.354,True)
                for j in range(2):
                    path.box((s*16+side*(3.04+.31*j),y,.092-.059*j),
                             (.346,4.73,.256-.116*j),'trim')
        for y in (-22.2,-73.4):
            for x in (25.22,47.51):
                railing(coll,'朱杈',(s*x,y),(s*(x+7.05),y),-.026)
        for x in (5.18,6.38):
            for j in range(144):
                y=-18-(j+.5)*1.815
                path.box((s*x,y,.012),(.292,1.798,.129),'trim')
        for block in range(54):
            y=-18.32-(block+.5)*2.855
            path.box((s*5.782,y,.019),(.893,2.839,.152),'slab')
    for j in range(190):
        y=-18.35-(j+.5)*.821
        n=7+j%2
        breaks=[-5.041]+[-5.041+10.082*k/n+rng.uniform(-.185,.185) for k in range(1,n)]+[5.041]
        for k in range(n):
            a,b=breaks[k:k+2]
            z=rng.uniform(-.004,.004)-.049
            pavers.box(((a+b)*.5,y,z),(b-a-.011,.811,.177),'slab')
    for i in range(12):
        for s in (-1,1):
            x=s*(6.835+i*.557)
            for j in range(134):
                y=-18.68-1.362*j
                pavers.box((x,y,-.062+rng.uniform(-.009,.009)),(.55,1.349,.141),
                           'slab' if i in (0,11) else 'court')
    floor.object(coll,'御道外街 · 御沟砖岸')
    water.object(coll,'两道清渠').hide_probe_plane=True
    for x in (-16.,16.):
        reflection=bpy.data.lightprobes.new('御沟 · 水面反射','PLANE')
        reflection.clip_start=.03
        reflection.influence_distance=.071
        reflection.parallax_distance=145.
        obj=bpy.data.objects.new(reflection.name,reflection)
        coll.objects.link(obj)
        obj.location=(x,-95.6,-.315)
        obj.scale=(2.223,20.2,1.)
    # Moist stone catches old foliage. A few scraps of dyed binding float free.
    rng=random.Random(217)
    edges=Mesh()
    for s in (-1,1):
        for j in range(124):
            y=rng.uniform(-335,-75.56)
            x=s*(16+rng.choice((-1,1))*rng.uniform(1.41,1.846))
            for _ in range(rng.randint(1,5)):
                angle=rng.uniform(0,tau)
                reach=rng.uniform(.036,.095)
                start=Vector((x+rng.uniform(-.047,.047),y+rng.uniform(-.05,.05),-.334))
                axis=Vector((cos(angle),sin(angle),0))
                cross=Vector((-axis.y,axis.x,0))
                material=rng.choice(['brown','dark','brown','ocher'])
                rings=[]
                for t in (0,.17,.41,.7,1):
                    mid=start+reach*t*axis+Vector((0,0,.002+.139*reach*t**3))
                    width=.247*reach*(sin(pi*t)+.041)
                    rings.append([mid+cross*width,mid-Vector((0,0,.0033)),mid-cross*width])
                edges.loft(rings,material,True,False,False)
        for i in range(18):
            y=rng.uniform(-237,-76)
            x=s*rng.uniform(14.37,17.60)
            if i==0:
                x,y=16.837*s,-99.26
            litter=Mesh()
            angle=rng.uniform(0,tau)
            length=rng.uniform(.092,.231)
            ribbons=[]
            for k in range(15):
                t=k/14
                u=length*(t-.5)
                v=.019*sin(8.*t+angle)
                z=.002+.006*cos(11.15*t+angle)
                ribbons.append([(u,v+.013,z+.001),(u,v-.013,z-.001)])
            litter.loft(ribbons,'red' if i%3==0 else 'ocher',False,False,False)
            scrap=litter.object(coll,'水上残彩')
            for f in range(0,1441,36):
                t=f/24
                scrap.location=(x+.046*sin(t*1.2+angle),y+.016*t,-.334)
                scrap.rotation_euler.z=angle-.32*cos(t*.817)
                scrap.keyframe_insert('location',frame=f)
                scrap.keyframe_insert('rotation_euler',frame=f)
    edges.object(coll,'沟边 · 冬叶')
    curbs.object(coll,'甃石 · 覆顶',.019)
    path.object(coll,'石梁与缘石',.012)
    pavers.object(coll,'御道 · 手凿板石',.009)
    return coll



def dressing(scene, assets):
    coll=bpy.data.collections.new('04  上元 ｜ 绡灯 · 幡帷 · 结彩 · 香烟')
    scene.collection.children.link(coll)
    rng=random.Random(133)
    # The two outer pairs of posts stand on paving beyond the ends of both canals.
    instance(coll,assets['mountain'],(0,-362.34,0),pi)
    stage=Mesh()
    for s in (-1,1):
        # The front gate retains its clear ceremonial approach.
        x=s*32.15
        y=-39.43
        stage.box((x,y,.98),(13.92,7.68,.26),'brown')
        stage.box((x,y,1.135),(14.,7.825,.133),'planks')
        for j in range(28):
            u=x+(j-13.5)*.497
            stage.box((u,y,1.207),(.486,7.797,.087),'planks')
        for k in range(7):
            u=x+(k-3)*2.211
            for v in (-3.632,0,3.632):
                stage.box((u,y+v,.445),(.289,.318,.981),'red')
                stage.box((u,y+v,.119),(.445,.515,.253),'trim')
            stage.box((u,y,.848),(.229,7.758,.179),'brown')
            for side in (-1,1):
                stage.beam((u,y+side*3.621,.445),(u+side*.721,y+side*3.621,.855),.162,.139,'pillar')
        for v in (-3.70,3.70):
            stage.box((x,y+v,.719),(13.785,.171,.163),'red')
            stage.box((x,y+v,.589),(13.785,.135,.081),'jade')
        for i in range(7):
            h=1.23-i*.175
            stage.box((x,y-4.-i*.313,h*.5-.017),(3.61,.321,h+.027),'planks')
            stage.box((x,y-4.15-i*.313,h-.058),(3.65,.075,.106),'red')
        for sx in (-1,1):
            railing(coll,'朱阑',(x+sx*6.815,y-3.691),(x+sx*6.815,y+3.691),1.25,True)
            railing(coll,'朱阑',(x+sx*1.974,y-3.691),(x+sx*6.815,y-3.691),1.25,True)
            for j in (0,1):
                instance(coll,assets['knot'],(x+sx*(3.185+j*2.42),y-3.691,2.29),0,(.916,1,1))
        railing(coll,'朱阑',(x-6.81,y+3.69),(x+6.81,y+3.69),1.25)
        instance(coll,assets['incense'],(x-s*5.57,y-.95,1.251))
        instance(coll,assets['incense'],(x+s*4.22,y+.52,1.251),pi*.16,(.84,)*3)
        instance(coll,assets['banner'],(x-s*5.39,y+2.74,1.2505),-.18*s,(.858,)*3)
        for yy in (-58.6,-91.24,-132.421):
            offset={-58.6:39.8,-91.24:26.13,-132.421:31.95}[yy]
            ang=-s*pi/2+rng.uniform(-.1,.1)
            instance(coll,assets['stage'],(s*offset,yy,-.01),ang)
            for k in (-1,1):
                instance(coll,assets['banner'],(s*(offset-2.63),yy+6.71*k,-.023),ang+.348,(.814,)*3)
        for yy in (-27.7,-46.11,-63.91):
            instance(coll,assets['banner'],(s*24.15,yy,-.025),s*.567)
        for yy in (-81.25,-99.32,-118.86,-140.05,-167.3,-186.61):
            instance(coll,assets['banner'],(s*21.91,yy,-.022),s*.431,(.764,)*3)
        for u in (6.91,15.67,26.19):
            instance(coll,assets['incense'],(u*s,-21.162,12.),s*.72)
        for u in (13.9,26.699):
            instance(coll,assets['banner'],(s*u,-20.842,12),.319*s,(.897,)*3)
        for k,xcol in enumerate((3.75,10.65,17.05,22.5,26.3)):
            for ysign in (-1,1):
                key='dim' if ysign>0 else ('lamp','silk','dim','lamp','silk')[k]
                instance(coll,assets[key],(s*xcol,ysign*15.112,17.349),rng.uniform(-.25,.25))
        for xmid,width in [(7.2,6.01),(13.85,5.563),(19.775,4.583)]:
            instance(coll,assets['drape'],(s*xmid,-13.27,16.527),0,(width/4.8,1,1))
        for xmid in (5.801,15.658,25.847):
            instance(coll,assets['dim' if xmid>20 else 'lamp'],(s*xmid,-21.701,10.267),.21*s)
        for xmid in (7.2,13.85,19.775):
            instance(coll,assets['silk' if s>0 else 'dim'],(s*xmid,-11.4,24.77),.112*s,(.818,)*3)
    for j in range(22):
        if j not in (1,4,8,10,11,13,17,20):
            continue
        x=-28.53+57.06*(j+.5)/22
        instance(coll,assets['knot'],(x,-22.699,13.04),0,(57.06/22/2.64,1,1))
    stage.object(coll,'露台 · 枋木与朱栏',.009)
    suspend(scene, coll, assets)

    # Amber bounce on the stone at the two doors and the silk folds at the eave.
    for i,(x,y,z,power) in enumerate([
        (5.801,-21.525,9.60,127.), (15.658,-21.525,9.60,116.),
        (3.75,-15.02,16.66,96.), (22.5,-15.02,16.66,96.),
        (57.,-15.735,15.37,562.), (25.82,-91.24,6.26,208.)]):
        light=bpy.data.lights.new('纱灯反光 %02d'%(i+1),'POINT')
        light.color=(1.,.324,.0735)
        light.energy=power
        light.shadow_soft_size=.65
        light.volume_factor=.285
        light.use_shadow=False
        for s in (-1,1):
            obj=bpy.data.objects.new(light.name,light)
            obj.location=(x*s,y,z)
            coll.objects.link(obj)
    return coll


def build(scene,arc):
    assets=festival.build()
    wings_group=wings(scene,arc,assets)
    wall=palace_wall_sector()
    for sign in (-1,1):
        for j in range(12):
            instance(wings_group,wall,((51.03+20*j)*sign,6,.0))
        for j in range(25):
            instance(wings_group,wall,(sign*287.011,16+20*j,0),pi/2)
    imperial_way(scene)
    dressing(scene, assets)

