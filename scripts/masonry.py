"""宣德门下部 · 排叉门道、彩楼平坐、刻石、金铺门扉。 All dimensions in metres."""
from pathlib import Path
from types import SimpleNamespace
from arch_joinery import _bracket
from math import pi, tau, sin, cos, radians, atan2, hypot, exp
import random

import bpy
from mathutils import Vector

from arch_geometry import Mesh, PALETTE, repeat

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
GATES = [(-20.6, 6.36, 6.86), (-10.73, 6.84, 7.4), (0., 7.98, 8.14),
         (10.73, 6.84, 7.4), (20.6, 6.36, 6.86)]


def surfaces():
    # Measured contrast and relief amplitudes differ between photogrammetry scans.
    for key, name, texture, size, tint, relief, rough in [
        ('brick', '包砖 · 青砖间甃', 'brick_wall_11', (6.5,6.5,5.2), (1.06,1.15,1.2),.165,.78),
        ('slab', '道石 · 凝露', 'worn_rock_natural_01', (2.3,2.3,2.3), (.58,.625,.675),.019,.6),
        ('trim', '白石 · 风蚀', 'worn_rock_natural_01', (1.74,1.74,1.74), (1.27,1.18,1.0),.017,.83),
        ('court', '御庭 · 方砖', 'square_brick_floor', (5.,5.,5.), (1.58,1.63,1.65),.058,.65),
        ('planks', '杉木 · 桐油', 'japanese_cedar_planks', (3.4,3.4,3.4), (.67,.355,.23),.006,.79),
        ('door', '宫门 · 朱髹', 'japanese_cedar_planks', (5.2,5.2,5.2), (2.45,.183,.092),.0026,.59),
    ]:
        mat = bpy.data.materials.new('京阙 · '+name)
        mat.diffuse_color = tuple(.18*c for c in tint)+(1.,)
        PALETTE[key] = mat
        tree = mat.node_tree
        link = tree.links.new
        def node(kind,x,y):
            n=tree.nodes.new('ShaderNode'+kind)
            n.location = x,y
            return n

        bsdf=tree.nodes['Principled BSDF']
        bsdf.location=(635,170)
        tree.nodes['Material Output'].location=(935,170)
        co=node('TexCoord',-1560,230)
        uv=node('VectorMath',-1340,230)
        uv.operation='DIVIDE'
        uv.inputs[1].default_value=size
        link(co.outputs['Object'],uv.inputs[0])
        channels=[]
        for j,channel in enumerate(('Diffuse_2k','Rough_1k','Displacement_2k')):
            image=bpy.data.images.load(str(ASSETS/(texture+'_'+channel+'.jpg')),check_existing=True)
            if j>0:
                image.colorspace_settings.name='Non-Color'
            n=node('TexImage',-1090,450-j*322)
            n.image=image
            n.projection='BOX'
            n.projection_blend=.05
            link(uv.outputs[0],n.inputs[0])
            channels.append(n.outputs['Color'])
        mono=node('RGBToBW',-730,430)
        link(channels[0],mono.inputs[0])
        pigment=node('MixRGB',-518,472)
        pigment.blend_type='MULTIPLY'
        pigment.inputs[0].default_value=1.
        pigment.inputs[2].default_value=tuple(tint)+(1.,)
        link(mono.outputs[0],pigment.inputs[1])
        scale=node('VectorMath',-1320,824)
        scale.operation='MULTIPLY'
        if key in ('brick','trim'):
            scale.inputs[1].default_value=(1.3,1.3,.18)
        elif key in ('planks','door'):
            scale.inputs[1].default_value=(22,3,1)
        else:
            scale.inputs[1].default_value=(.56,.56,1.2)
        link(co.outputs['Object'],scale.inputs[0])
        weather=node('TexNoise',-1020,830)
        link(scale.outputs[0],weather.inputs['Vector'])
        weather.inputs['Scale'].default_value=.72
        weather.inputs['Detail'].default_value=7.
        weather.inputs['Roughness'].default_value=.7
        weather.inputs['Distortion'].default_value=.38
        wear=node('ValToRGB',-688,788)
        link(weather.outputs['Fac'],wear.inputs[0])
        r=wear.color_ramp
        r.elements[0].position=.28
        r.elements[0].color=(.28,.25,.19,1.)
        r.elements[1].position=.69
        r.elements[1].color=(1.53,1.53,1.49,1.)
        r.elements.new(.49).color=(.97,.99,1.,1.)
        if key=='door':
            r.elements.new(.652).color=(.65,3.1,2.2,1.)
            r.elements.new(.695).color=(.3,1.9,1.45,1.)
        paint=node('MixRGB',-128,614)
        paint.blend_type='MULTIPLY'
        paint.inputs[0].default_value=.77
        link(pigment.outputs[0],paint.inputs[1])
        link(wear.outputs[0],paint.inputs[2])
        surface=paint.outputs[0]
        if key=='brick':
            # An irregular tide mark just above the channel at Z = −0.335 m.
            position=node('NewGeometry',-1101,1240)
            xyz=node('SeparateXYZ',-875,1240)
            link(position.outputs['Position'],xyz.inputs[0])
            moisture=node('Math',-669,1190)
            moisture.operation='MULTIPLY_ADD'
            link(weather.outputs['Fac'],moisture.inputs[0])
            moisture.inputs[1].default_value=.19
            link(xyz.outputs['Z'],moisture.inputs[2])
            band=node('MapRange',-435,1190)
            band.inputs['From Min'].default_value=-.212
            band.inputs['From Max'].default_value=-.133
            band.inputs['To Min'].default_value=1
            band.inputs['To Max'].default_value=0
            link(moisture.outputs['Value'],band.inputs['Value'])
            patina=node('MixRGB',164,921)
            patina.blend_type='MULTIPLY'
            patina.inputs[2].default_value=(.28,.342,.214,1)
            link(band.outputs[0],patina.inputs[0])
            link(surface,patina.inputs[1])
            surface=patina.outputs[0]
        link(surface,bsdf.inputs['Base Color'])
        roughening=node('Math',-391,79)
        roughening.operation='MULTIPLY'
        link(channels[1],roughening.inputs[0])
        roughening.inputs[1].default_value=rough
        link(roughening.outputs[0],bsdf.inputs['Roughness'])
        if key in ('court','slab'):
            wet=node('MapRange',-157,280)
            link(weather.outputs['Fac'],wet.inputs[0])
            wet.interpolation_type='SMOOTHERSTEP'
            for v,k in zip((.325,.535,.14,1.12),('From Min','From Max','To Min','To Max')):
                wet.inputs[k].default_value=v
            mix=node('Math',144,169)
            mix.operation='MULTIPLY'
            link(wet.outputs[0],mix.inputs[1])
            link(roughening.outputs[0],mix.inputs[0])
            link(mix.outputs[0],bsdf.inputs['Roughness'])
        if key=='door':
            bsdf.inputs['Coat Weight'].default_value=.24
            bsdf.inputs['Coat Roughness'].default_value=.36
        pores=node('TexNoise',-685,-397)
        link(co.outputs['Object'],pores.inputs[0])
        pores.inputs['Scale'].default_value=122
        pores.inputs['Detail'].default_value=2.
        pores.inputs['Roughness'].default_value=.65
        fine=node('Bump',-416,-309)
        fine.inputs['Strength'].default_value=.25
        fine.inputs['Distance'].default_value=.0016
        link(pores.outputs[0],fine.inputs['Height'])
        bump=node('Bump',-116,-124)
        bump.inputs['Strength'].default_value=.64
        bump.inputs['Distance'].default_value=relief
        link(fine.outputs[0],bump.inputs['Normal'])
        link(channels[2],bump.inputs['Height'])
        link(bump.outputs[0],bsdf.inputs['Normal'])

    brass=PALETTE['bronze'].copy()
    brass.name='金钉 · 鎏金'
    PALETTE['gilt']=brass
    bsdf=brass.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Metallic'].default_value=.716
    polish=next(n for n in brass.node_tree.nodes if n.type=='MAP_RANGE')
    polish.inputs['To Min'].default_value=.163
    polish.inputs['To Max'].default_value=.421
    bsdf.inputs['Coat Weight'].default_value=.24
    bsdf.inputs['Coat Roughness'].default_value=.22
    bsdf.inputs['Emission Color'].default_value=(.9,.43,.085,1)
    bsdf.inputs['Emission Strength'].default_value=.042


def plinth(m, x, y, bottom, top, z0, z1, mat):
    """A battered rectangular masonry body with distinct lower and upper footprints."""
    m.loft([[(x+dx*w/2,y+dy*d/2,z) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for (w,d),z in ((bottom,z0),(top,z1))],mat)


def knocker(m,x,y,z,size):
    # Lion mask gripping a heavy swinging ring. The nose, brow and mane stand proud.
    def at(a,b,c):
        return (x+a*size,y-b*size,z+c*size)
    m.egg(at(0,0,0),(.33*size,.068*size,.35*size),'bronze',24,10)
    for radius,depth,width in [(.32,.028,.011),(.269,.052,.008)]:
        m.tube([at(radius*sin(a*tau/48),depth,radius*1.04*cos(a*tau/48)) for a in range(49)],
               width*size,'gilt',7)
    m.egg(at(0,.064,.035),(.232*size,.126*size,.248*size),'gilt',22,11)
    for i in range(11):
        a=pi*(i-5)/6.6
        m.egg(at(.236*sin(a),.073,.248*cos(a)),(.069*size,.061*size,.065*size),'gilt',11,7)
        curl=[at((.18+.12*u)*sin(a+.199*u),.121+.032*sin(u*pi),(.198+.134*u)*cos(a+.199*u))
              for u in (0,.29,.65,.82,1.)]
        m.tube(curl,[r*size for r in (.025,.033,.025,.015,.0015)],'bronze',7)
    for side in (-1,1):
        m.egg(at(.105*side,.174,.052),(.061*size,.033*size,.051*size),'dark',12,6)
        m.egg(at(.092*side,.202,.05),(.036*size,.026*size,.036*size),'gilt',12,6)
        m.egg(at(.075*side,.16,-.065),(.091*size,.068*size,.07*size),'gilt',12,6)
        m.tube([at(side*u,.19,v) for u,v in [(.024,.071),(.09,.135),(.179,.147),(.21,.17)]],
               [size*r for r in (.026,.041,.028,.004)],'gilt',8)
        m.tube([at(side*.06,.206,-.1),at(side*.072,.226,-.147),at(side*.057,.22,-.193)],
               [.023*size,.018*size,.002*size],'gilt',8)
        for row in range(3):
            j=row*.028
            m.tube([at(u*side,.208-.056*u-j*.24,v-j) for u,v in
                    ((.039,-.036),(.098,-.024),(.171,.011),(.216,.056))],
                   [s*size for s in (.01,.014,.012,.002)],'bronze',7)
        m.egg(at(.044*side,.249,-.022),(.019*size,.013*size,.013*size),'dark',9,4)
    m.egg(at(0,.207,-.02),(.09*size,.054*size,.052*size),'bronze',14,7)
    m.tube([at(.182*sin(i*tau/56),.204,-.297+.182*cos(i*tau/56)) for i in range(57)],
           size*.026,'gilt',14)
    for i in range(-4,5):
        a=pi+i*pi/5
        m.tube([at(.182*sin(a+b),.204,-.297+.182*cos(a+b)) for b in (-.047,.047)],
               .029*size,'bronze',10)


def leaves(parent, x, width, height, index):
    radius=width*.5-.39
    h=height-.57
    for side in (-1,1):
        hinge=x+side*radius
        board=Mesh()
        fittings=Mesh()
        center=-side*radius*.5
        board.box((center,.099,h*.5+.117),(radius-.001,.035,h-.024),'red')
        for j in range(7):
            u=-side*radius*(j+.5)/7
            board.box((u,0,h*.5+.117),(radius/7-.006,.176,h-.012),'door')
        for j in range(7):
            z=.117+h*(.083+j*.139)
            board.box((center,.154,z),(radius-.028,.162,.215),'red')
            for col in range(7):
                u=-side*radius*(col+.5)/7
                r=.083 if index==2 else .072
                fittings.tube([(u,-.082,z),(u,-.11,z)],[r*1.24,r*1.06],'bronze',14)
                fittings.egg((u,-.102,z),(r,r*.815,r),'gilt',14,6)
        board.box((center,-.099,.25),(radius-.03,.048,.244),'bronze')
        board.box((center,-.099,h+.017),(radius-.03,.048,.151),'bronze')
        for k in range(14):
            u=-side*radius*(k+.5)/14
            fittings.egg((u,-.131,.245),(.033,.026,.033),'gilt',8,4)
        u=-side*(radius-radius/7)
        knocker(fittings,u,-.108,h*.449,1.02 if index==2 else .84)
        board.lathe([(0,0,.03,.127),(0,0,height-.17,.127)],'brown',16)
        for j in range(4):
            z=.235+(h-.35)*j/3
            fittings.lathe([(0,0,z-.105,.152),(0,0,z+.105,.152)],'bronze',14)
            board.box((-side*.4,.132,z),(.86,.075,.11),'bronze')
        angle = 0.
        if index in (0,4):
            angle = -side*radians(26 if index==4 else 47)
        leaf=board.object(parent,'第%d门 · 槅扇'% (index+1),.009)
        leaf.location=(hinge,-16.82,0)
        leaf.rotation_euler.z=angle
        metal=fittings.object(parent,'七路浮枢 · 铺首衔环')
        metal.parent=leaf


def doors(parent):
    shaft=Mesh()
    jamb=Mesh()
    detail=Mesh()
    for i,(x,w,h) in enumerate(GATES):
        leaves(parent,x,w,h,i)
        for side in (-1,1):
            u=x+side*(w/2-.17)
            shaft.box((u,0,.202),(.37,36.85,.405),'trim')
            shaft.box((u,0,h-.325),(.45,36.85,.41),'brown')
            for j in range(27):
                y=-18.14+1.394*j
                shaft.box((u,y,h*.5),(.335,.39,h-.48),'pillar' if j in (0,1,25,26) else 'brown')
                shaft.box((u,y,h-.686),(.513,.625,.25),'red')
                shaft.box((u,y,.48),(.4,.46,.253),'bronze')
            jamb.box((u,-18.795,h*.49),(.485,.58,h-.28),'pillar')
            jamb.box((u,-18.795,.497),(.628,.78,.982),'trim')
            jamb.box((u,-18.795,h-.44),(.697,.69,.41),'cinnabar')
            jamb.box((u,-18.795,h-.7),(.568,.65,.086),'ocher')
            jamb.box((u,-18.795,h-.816),(.55,.612,.146),'jade')
            for z in (1.2,h-1.07):
                jamb.box((u,-18.795,z),(.517,.607,.128),'bronze')
            for z in (.41,h-.32):
                shaft.box((u-side*.16,-16.82,z),(.5,.77,.27),'limestone')
        for j in range(27):
            shaft.box((x,-18.14+j*1.394,h-.197),(w,.487,.388),'red' if j<2 else 'brown')
        shaft.box((x,-16.82,.078),(w,.475,.155),'slab')
        jamb.box((x,-18.71,h-.052),(w+.24,.92,.647),'red')
        jamb.box((x,-18.688,h+.363),(w+.52,.919,.255),'jade')
        jamb.box((x,-18.715,h+.535),(w+.82,1.152,.132),'trim')
        jamb.box((x,-19.172,h+.35),(w+.482,.041,.043),'line')
        jamb.box((x,-19.178,h-.274),(w+.24,.047,.071),'cinnabar')
        for t in (-.32,-.184,.184,.32):
            u=x+w*t
            detail.tube([(u,-19.13,h-.026),(u,-19.344,h-.026)],.163,'cinnabar',8,False)
            detail.tube([(u,-19.341,h-.026),(u,-19.365,h-.026)],.131,'bronze',8,False)
            detail.egg((u,-19.37,h-.026),(.067,.035,.067),'gilt',10,5)
        for s in (-1,1):
            for j in range(8):
                u=x+s*w*(.025+j*.053)
                detail.egg((u,-19.17,h+.353),(.033,.023,.033),'gilt',8,4)
    shaft.object(parent,'排叉柱 · 地栿 · 过梁',.015)
    jamb.object(parent,'连楹 · 门砧 · 横额',.015)
    detail.object(parent,'朱绘门簪 · 金饰')



def scroll(m, origin, radius, turn, handed, mat='trim'):
    x,y,z=origin
    pts=[]
    widths=[]
    for j in range(26):
        t=j/25
        a=turn+t*handed*7.1
        r=radius*(1.06-.95*t)
        pts.append((x+r*cos(a),y,z+r*sin(a)))
        widths.append(radius*(.034+.16*sin(t*pi)**.65))
    m.tube(pts,widths,mat,7)


def panels():
    """Carve the pier reliefs into stone using the height master, with geometric shadows."""
    import numpy as np
    source = bpy.data.images.load(str(ASSETS/'relief.png'))
    source.colorspace_settings.name='Non-Color'
    pixels=np.empty(1254*1254*4,'f')
    source.pixels.foreach_get(pixels)
    heights=pixels.reshape(627,2,3,209,2,4)[:,:,:,:,:,0].mean(axis=(1,4))
    bpy.data.images.remove(source)
    rows,cols=627,209
    xx,zz=np.meshgrid(np.linspace(-1.014,1.014,cols),np.linspace(-2.40,2.40,rows))
    ids=np.arange(rows*cols,dtype='i').reshape(rows,cols)[:-1,:-1].flatten()
    faces=(ids[:,None]+np.array([0,1,cols+1,cols],dtype='i')).tolist()
    stone=PALETTE['trim'].copy()
    stone.name='石作 · 剔地起突'
    tree=stone.node_tree
    color=tree.nodes['Principled BSDF'].inputs['Base Color']
    albedo=color.links[0].from_socket
    tint=tree.nodes.new('ShaderNodeMixRGB')
    tint.location=231,611
    tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1
    attr=tree.nodes.new('ShaderNodeAttribute')
    attr.location=-13,899
    attr.attribute_name='石槽'
    tree.links.new(albedo,tint.inputs[1])
    tree.links.new(attr.outputs['Fac'],tint.inputs[2])
    tree.links.new(tint.outputs[0],color)
    carved=[]
    for index,name in enumerate(('飞云升龙','飞云翔凤','宝相缠枝')):
        group=bpy.data.collections.new(name)
        m=Mesh()
        m.box((0,0,0),(2.31,.22,5.03),'slab')
        for side in (-1,1):
            m.box((side*1.14,-.105,0),(.143,.114,5.22),'limestone')
            m.box((side*1.01,-.132,0),(.052,.086,4.8),'trim')
            m.box((0,-.105,side*2.51),(2.24,.114,.167),'limestone')
            m.box((0,-.121,side*2.382),(2.04,.086,.053),'trim')
        m.object(group,'束边',.011)
        h=heights[:,index,:]
        y=-.112-.143*h
        coords=np.column_stack((xx.ravel(),y.ravel(),zz.ravel()))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(coords.tolist(),[],faces,shade_flat=False)
        mesh.materials.append(stone)
        occlusion=np.zeros_like(h)
        for distance in (1,3,7,12):
            for axis in (0,1):
                for sign in (-1,1):
                    occlusion+=np.maximum(0,np.roll(h,distance*sign,axis=axis)-h)
        cover=np.clip(.64+.24*h-.052*occlusion,.31,.91).astype('f')
        mesh.attributes.new('石槽','FLOAT','POINT').data.foreach_set('value',cover.ravel())
        mesh.update()
        obj=bpy.data.objects.new(name+' · 减地雕',mesh)
        group.objects.link(obj)
        carved.append(group)
    return carved


def inscription(coll):
    # Sculpted four-character gate name, cast to mesh so reopening needs no system font.
    plate=Mesh()
    plate.box((0,-19.08,9.525),(6.05,.297,1.46),'dark')
    for s in (-1,1):
        plate.box((0,-19.184,9.525+s*.738),(6.236,.255,.157),'cinnabar')
        plate.box((0,-19.229,9.525+s*.631),(5.944,.139,.053),'bronze')
        plate.box((s*3.052,-19.184,9.525),(.143,.255,1.343),'cinnabar')
        plate.box((s*2.954,-19.229,9.525),(.055,.139,1.249),'bronze')
        for a in (-1,1):
            scroll(plate,(s*2.738,-19.242,9.525+.422*a),.167,0,a*s,'bronze')
    for x in (-2.53,-1.04,1.04,2.53):
        plate.box((x,-18.767,9.748),(.204,.445,.79),'red')
    plate.object(coll,'匾额 · 乌漆金边',.012).location=(0,-4.235,1.559)
    font=bpy.data.fonts.load(r'C:\Windows\Fonts\STKAITI.TTF')
    curve=bpy.data.curves.new('宣德之門','FONT')
    curve.body='門 之 德 宣'
    curve.font=font
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.extrude=.021
    curve.bevel_depth=.005
    curve.bevel_resolution=2
    curve.resolution_u=7
    curve.materials.append(PALETTE['gilt'])
    text=bpy.data.objects.new('宣德之門',curve)
    coll.objects.link(text)
    text.location=(0,-23.484,11.078)
    text.rotation_euler.x=pi/2
    bpy.context.view_layer.update()
    text.scale=(4.704/text.dimensions.x,.956/text.dimensions.y,1)
    bpy.context.view_layer.update()
    glyphs=bpy.data.meshes.new_from_object(text.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj=bpy.data.objects.new('宣德之門 · 楷书金字',glyphs)
    coll.objects.link(obj)
    obj.matrix_world=text.matrix_world
    bpy.data.objects.remove(text,do_unlink=True)
    bpy.data.curves.remove(curve)
    bpy.data.fonts.remove(font)


def instance(coll, asset, loc, angle=0., scale=(1,1,1), name=None):
    obj=bpy.data.objects.new(name or asset.name,None)
    obj.instance_type='COLLECTION'
    obj.instance_collection=asset
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=.26
    obj.location=loc
    obj.rotation_euler.z=angle
    obj.scale=scale
    coll.objects.link(obj)
    return obj


def gate_base(parent):
    wall=Mesh()
    stone=Mesh()
    stonecaps=Mesh()
    carved=panels()
    boundaries=[-41]+[v for x,w,h in GATES for v in (x-w/2,x+w/2)]+[41]
    for i in range(6):
        a,b=boundaries[i*2:i*2+2]
        expand_l=1.25 if i==0 else 0
        expand_r=1.25 if i==5 else 0
        wall.loft([[(a-expand_l,-19.43,0),(b+expand_r,-19.43,0),
                    (b+expand_r,19.43,0),(a-expand_l,19.43,0)],
                   [(a,-18.53,11.53),(b,-18.53,11.53),
                    (b,18.53,11.53),(a,18.53,11.53)]],'brick')
        middle=(a+b)/2
        for side in (-1,1):
            for z,d,h in [(.206,.546,.41),(.591,.459,.345),(.83,.49,.112),(.913,.315,.053)]:
                n=round((b-a)/1.32)
                for j in range(n):
                    stone.box((a+(b-a)*(j+.5)/n,side*(19.4-.079*z),z),
                              ((b-a)/n-.014,d,h),'slab' if z<.7 else 'trim')
            for u in (a+.205,b-.205):
                for j in range(15):
                    z=1.116+j*.426
                    stone.box((u,side*(19.31-.078*z),z),(.43+.126*(j%2),.384,.417),'trim')
        if i in (0,5):
            s=1 if i==5 else -1
            for j,pos in enumerate([27.2,32.72,38.24]):
                instance(parent,carved[(2,1,2)[j]],(pos*s,-19.134,4.561),scale=(s*1.075,1,1.255)).rotation_euler.x=-.078
        else:
            instance(parent,carved[int(i in (1,4))],(middle,-19.163,4.191),
                     scale=((1 if i>=3 else -1)*(b-a-.95)/2.44,1.,1.132)).rotation_euler.x=-.078
    for x,w,h in GATES:
        plinth(wall,x,0,(w,38.86-.1561*h),(w,37.06),h,11.53,'brick')
        stone.box((x,0,h+.026),(w-.014,36.64,.281),'planks')
    for side in (-1,1):
        for z,d,h in [(10.015,.41,.131),(10.23,.52,.222),(10.407,.643,.10),(11.249,.688,.175),(11.428,.928,.165)]:
            stonecaps.box((0,side*(19.43-z*.078),z),(82.41,d,h),'trim' if z!=10.23 else 'slab')
    stonecaps.box((0,0,11.653),(82.47,37.435,.508),'trim')
    stonecaps.box((0,0,11.935),(82.23,37.22,.13),'court')
    p=Mesh()
    for i in range(40):
        x=(i-19.5)*2.03
        for d in (-1,1):
            p.box((x,18.566*d,10.789),(1.976,.214,.713),'limestone')
            p.box((x,18.713*d,10.812),(1.83,.147,.521),'slab')
            for side in (-1,1):
                scroll(p,(x+side*.451,18.819*d,10.827),.21,0,side)
            p.egg((x,18.791*d,10.832),(.207,.098,.207),'trim',10,6)
    p.object(parent,'云气 · 束腰')
    wall.object(parent,'五道门墩 · 夯土包砖',.012)
    stone.object(parent,'条石角柱 · 叠涩压脚',.012)
    stonecaps.object(parent,'平坐石作 · 压顶',.008)
    doors(parent)
    inscription(parent)



def rail_template(kind):
    # One bay. Vertical posts are shared where two bays meet.
    m=Mesh()
    if kind=='朱阑':
        m.box((1.32,0,.076),(2.64,.203,.148),'red')
        m.box((1.32,0,.183),(2.64,.142,.072),'blue')
        m.box((1.32,0,.48),(2.64,.167,.09),'cinnabar')
        m.box((1.32,0,.539),(2.64,.12,.031),'ocher')
        m.box((1.32,0,.379),(2.64,.065,.095),'jade')
        m.box((1.32,0,.316),(2.64,.076,.034),'line')
        m.box((1.32,0,.26),(2.64,.081,.078),'red')
        for j in range(4):
            x=.33+.66*j
            m.box((x,0,.365),(.127,.13,.306),'red')
            m.box((x,0,.736),(.087,.085,.406),'cinnabar')
            m.box((x,0,.586),(.129,.139,.078),'red')
            m.box((x,0,.878),(.136,.123,.078),'jade')
            m.box((x,0,.956),(.293,.122,.058),'red')
            for side in (-1,1):
                m.beam((x,0,.852),(x+side*.185,0,.958),.084,.062,'red')
                m.box((x+side*.185,0,.976),(.095,.106,.053),'teal')
        m.tube([(0,0,1.04),(2.64,0,1.04)],.067,'cinnabar',12)
        m.box((0,0,.531),(.181,.177,1.061),'pillar')
        m.box((0,0,.173),(.228,.237,.21),'red')
        m.box((0,0,.269),(.229,.236,.042),'jade')
        m.box((0,0,.916),(.221,.229,.141),'jade')
        m.box((0,0,1.009),(.261,.249,.055),'red')
        m.box((0,0,1.107),(.219,.204,.14),'cinnabar')
        m.lathe([(0,0,z,r) for z,r in [(1.17,.11),(1.197,.128),(1.21,.082),(1.251,.086),
                                         (1.28,.109),(1.352,.085),(1.413,.018)]],'bronze',10)
    else:
        dark=kind=='黑杈'
        upright='dark' if dark else 'pillar'
        rail='dark' if dark else 'red'
        for i in range(13):
            x=(i+.5)*2.64/13
            m.box((x,0,.652),(.072,.077,1.162),upright)
            plinth(m,x,0,(.072,.077),(.008,.01),1.232,1.316,upright)
            m.box((x,0,1.137),(.075,.081,.025),'bronze')
            m.box((x,0,.143),(.077,.082,.041),'iron')
        for z in (.245,1.01):
            m.box((1.32,.07,z),(2.63,.078,.102),rail)
            for i in (1,6,11):
                m.egg(((i+.5)*2.64/13,-.042,z),(.026,.014,.026),'iron' if dark else 'bronze',7,4)
        for x in (.31,2.33):
            m.box((x,0,.06),(.139,.613,.12),'dark' if dark else 'brown')
            for sign in (-1,1):
                m.box((x,.271*sign,.064),(.144,.059,.126),'iron')
                m.egg((x,.271*sign,.125),(.016,.016,.007),'bronze',8,4)
            m.beam((x,.261,.11),(x,.118,.783),.074,.075,rail)
            m.beam((x,-.261,.11),(x,-.048,.783),.074,.075,upright)
    return m


def railing(coll, kind, a, b, z, close=False):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    dist=hypot(dx,dy)
    count=max(1,round(dist/2.64))
    if kind not in RAILS:
        obj=rail_template(kind).object(coll,kind+' · 寻杖' if kind=='朱阑' else kind+' · 行马',.004)
        RAILS[kind]=obj
    else:
        obj=repeat(RAILS[kind],coll,(x,y,z),0)
        obj.modifiers.remove(obj.modifiers['通长'])
    obj.location=(x,y,z)
    obj.rotation_euler.z=atan2(dy,dx)
    obj.scale.x=dist/(count*2.64)
    arr=obj.modifiers.new('通长','ARRAY')
    arr.use_relative_offset=False
    arr.use_constant_offset=True
    arr.constant_offset_displace=(2.64,0,0)
    arr.count=count
    if close:
        end=Mesh()
        end.box((b[0],b[1],z+.56),(.18,.18,1.131),'pillar')
        end.lathe([(b[0],b[1],z+h,r) for h,r in [(1.12,.11),(1.19,.114),(1.27,.096),(1.37,.016)]],
                  'bronze',10)
        end.object(coll,'阑端')


RAILS={}


def terrace(coll):
    deck=Mesh()
    supports=Mesh()
    deck.box((0,-20.751,11.764),(57.73,4.524,.239),'red')
    for i in range(18):
        deck.box((0,-18.68-.247*i,11.94),(57.76,.242,.12),'planks')
    for z,h,d,mat in [(11.067,.22,4.37,'blue'),(11.257,.172,4.43,'cinnabar'),
                      (11.396,.111,4.55,'ocher'),(11.50,.091,4.61,'jade'),(11.658,.132,4.68,'red')]:
        deck.box((0,-20.715,z),(57.55,d,h),mat)
    supports.box((0,-19.116,9.185),(57.54,.705,.268),'red')
    supports.box((0,-19.113,9.018),(57.69,.735,.085),'jade')
    supports.box((0,-19.12,8.961),(57.61,.71,.051),'ocher')
    supports.box((0,-20.122,10.441),(57.53,.404,.251),'red')
    supports.box((0,-20.122,10.362),(57.54,.416,.042),'line')
    station=_bracket(SimpleNamespace(jumps=3,fen=.0111,hall=False),False).object(coll,'平坐 · 三跳铺作',dust=.13)
    station.location=(-28.05,-19.143,9.317)
    for j in range(21):
        x=(j-10)*2.805
        if j:
            repeat(station,coll,(x,-19.143,9.317),0)
        supports.box((x,-20.627,10.737),(.384,4.794,.386),'pillar')
        supports.box((x,-22.781,10.896),(.59,.65,.242),'teal')
        supports.box((x,-23.02,10.786),(.455,.19,.299),'blue')
        supports.box((x,-23.136,10.791),(.356,.055,.192),'jade')
        supports.egg((x,-23.19,10.791),(.091,.033,.09),'ocher',9,5)
        for side in (-1,1):
            supports.beam((x,-22.478,10.68),(x+side*.646,-22.478,10.909),.257,.176,'red')
            supports.box((x+.679*side,-22.478,10.942),(.266,.299,.131),'teal')
        supports.box((x,-20.748,10.431),(.286,2.572,.26),'jade')
        supports.box((x,-21.02,10.369),(.297,2.145,.038),'line')
        supports.beam((x,-20.094,10.334),(x,-22.19,10.603),.227,.223,'red')
    for j in range(127):
        x=(j-63)*.45
        supports.box((x,-20.882,11.576),(.299,4.612,.123),'cinnabar')
        supports.box((x,-23.199,11.576),(.242,.029,.117),'jade')
    deck.object(coll,'枋木露台 · 御座之前',.01)
    supports.object(coll,'平坐 · 出跳承托',.009)
    front=[(-40.81,-18.324),(-28.53,-18.324),(-28.53,-22.699),
           (28.53,-22.699),(28.53,-18.324),(40.81,-18.324)]
    back=[(40.81,18.32),(34.48,18.32),(28.,18.32),(-28.,18.32),(-34.48,18.32),(-40.81,18.32)]
    for a,b in zip(front,front[1:]):
        railing(coll,'朱阑',a,b,12)
    for j in (0,2,4):
        railing(coll,'朱阑',back[j],back[j+1],12,True)
    for side in (-1,1):
        x=side*40.8
        for y0,y1 in [(-18.23,-10.14),(-.82,18.22)]:
            railing(coll,'朱阑',(x,y0),(x,y1),12,True)


def build(scene):
    coll=bpy.data.collections.new('01  端门 ｜ 五道 · 平坐 · 露台')
    scene.collection.children.link(coll)
    RAILS.clear()
    surfaces()
    gate_base(coll)
    terrace(coll)
    return coll

