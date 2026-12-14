"""黎明 · physical sky, height-dependent winter haze and advected cloud banks."""
import bpy
from math import radians, sin, cos
from mathutils import Vector
from pathlib import Path
import random

from flight import world_time

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def daylight(scene, coll):
    world = bpy.data.worlds.new('天光｜清晓')
    scene.world = world
    tree = world.node_tree
    tree.nodes.clear()
    def node(name, x, y):
        n = tree.nodes.new(name)
        n.location = x, y
        return n

    az = radians(-110)
    elevation = radians(6.0)
    sky = node('ShaderNodeTexSky', -594, 600)
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_rotation = -az
    sky.sun_elevation = elevation
    sky.air_density = 1.08
    sky.aerosol_density = .72
    sky.ozone_density = 1.33
    sky.altitude = 78
    sky.sun_disc = False
    sky.label = '汴梁 · 冬末 · 破晓'
    bg = node('ShaderNodeBackground', 30, 416)
    direction = node('ShaderNodeTexCoord', -1584, 220)
    altitude = node('ShaderNodeSeparateXYZ', -1340, 250)
    tree.links.new(direction.outputs['Generated'],altitude.inputs[0])
    # Smooth the transition at grazing angles where the model ends at sea level.
    horizon = node('ShaderNodeMath', -1080, 585)
    horizon.operation = 'SMOOTH_MAX'
    horizon.inputs[1].default_value = .006
    horizon.inputs[2].default_value = .038
    tree.links.new(altitude.outputs['Z'], horizon.inputs[0])
    sight = node('ShaderNodeCombineXYZ', -846, 590)
    for axis in ('X','Y'):
        tree.links.new(altitude.outputs[axis], sight.inputs[axis])
    tree.links.new(horizon.outputs[0], sight.inputs['Z'])
    tree.links.new(sight.outputs[0], sky.inputs['Vector'])
    blue = node('ShaderNodeValToRGB', -626, -33)
    blue.label = '石青 · 高空吸收'
    blue.color_ramp.elements[0].color = (1.161,.854,.898,1)
    blue.color_ramp.elements[1].position = .426
    blue.color_ramp.elements[1].color = (.097,.463,.864,1)
    blue.color_ramp.elements.new(.143).color = (.187,.622,1.01,1)
    tree.links.new(altitude.outputs[2], blue.inputs[0])
    pigment = node('ShaderNodeMixRGB', -245, 430)
    pigment.blend_type = 'MULTIPLY'
    pigment.inputs[0].default_value = 1
    tree.links.new(sky.outputs[0], pigment.inputs[1])
    tree.links.new(blue.outputs[0], pigment.inputs[2])
    tree.links.new(pigment.outputs[0], bg.inputs[0])
    ground = node('ShaderNodeMapRange',-335,-298)
    ground.label = '地平以下 · 环境衰减'
    ground.interpolation_type = 'SMOOTHSTEP'
    ground.inputs['From Min'].default_value = -.133
    ground.inputs['From Max'].default_value = -.001
    ground.inputs['To Min'].default_value = .0028
    ground.inputs['To Max'].default_value = .07
    tree.links.new(altitude.outputs['Z'],ground.inputs[0])
    tree.links.new(ground.outputs[0],bg.inputs['Strength'])
    out = node('ShaderNodeOutputWorld', 273, 416)
    tree.links.new(bg.outputs[0], out.inputs['Surface'])
    world.sun_threshold = 0

    sun = bpy.data.lights.new('东方 · 金边', 'SUN')
    sun.color = (1., .538, .267)
    sun.energy = 4.32
    sun.angle = radians(1.31)
    sun.use_shadow_jitter = True
    sun.shadow_jitter_overblur = 1.8
    sun.shadow_filter_radius = 1.25
    sun.volume_factor = 1.0
    obj = bpy.data.objects.new(sun.name, sun)
    coll.objects.link(obj)
    east = Vector((-sin(az)*cos(elevation), cos(az)*cos(elevation), sin(elevation)))
    obj.location = east * 65
    obj.rotation_euler = east.to_track_quat('Z','Y').to_euler()

    fill=bpy.data.lights.new('御庭反照','SUN')
    fill.color=(.672,.824,1)
    fill.energy=1.198
    fill.angle=radians(87.5)
    fill.volume_factor=0
    fill.specular_factor=.07
    fill.use_shadow=False
    obj=bpy.data.objects.new(fill.name,fill)
    coll.objects.link(obj)
    obj.location=(-5,-45,9)
    obj.rotation_euler=Vector((-.13,-.409,-1)).to_track_quat('Z','Y').to_euler()
    # The large open square and the cloud deck return diffuse light to the birds.
    for y,energy,size,tilt in [(-77,3110,39,0),(-32,985,19,-.32)]:
        bounce=bpy.data.lights.new('御沟 · 晨光返照','AREA')
        bounce.energy=energy
        bounce.shape='DISK'
        bounce.volume_factor=0
        bounce.size=size
        bounce.color=(.829,.896,1.)
        bounce.specular_factor=.071
        obj=bpy.data.objects.new(bounce.name,bounce)
        coll.objects.link(obj)
        obj.location=(0,y,3.9)
        obj.rotation_euler=Vector((0,tilt,-1.)).to_track_quat('Z','Y').to_euler()
    for side in (-1,1):
        rim=bpy.data.lights.new('天顶柔光 · 羽缘','AREA')
        rim.energy=69
        rim.shape='DISK'
        rim.size=2.48
        rim.color=(.672,.839,1)
        rim.volume_factor=0
        obj=bpy.data.objects.new(rim.name,rim)
        coll.objects.link(obj)
        obj.location=(12.36*side-2.31,-3.56,42.85)
        obj.rotation_euler=Vector((-2.31,-3.56,2.4)).to_track_quat('Z','Y').to_euler()


def fog_material(name, extinction, air=False, cloud=False):
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    def node(name, x, y):
        n = tree.nodes.new(name)
        n.location = x, y
        return n
    if air:
        coord = node('ShaderNodeNewGeometry', -1220, 50)
        z = node('ShaderNodeSeparateXYZ', -1020, 50)
        tree.links.new(coord.outputs['Position'], z.inputs[0])
        strat = node('ShaderNodeMapRange', -805, 50)
        strat.interpolation_type = 'SMOOTHSTEP'
        strat.inputs['From Min'].default_value = 0
        strat.inputs['From Max'].default_value = 99
        strat.inputs['To Min'].default_value = 1.
        strat.inputs['To Max'].default_value = 0.
        tree.links.new(z.outputs[2], strat.inputs[0])
        length=node('ShaderNodeVectorMath',-975,520)
        length.operation='LENGTH'
        tree.links.new(coord.outputs['Position'],length.inputs[0])
        distance=node('ShaderNodeMapRange',-730,530)
        distance.interpolation_type='SMOOTHSTEP'
        distance.inputs['From Min'].default_value=150
        distance.inputs['From Max'].default_value=354
        distance.inputs['To Min'].default_value=1
        distance.inputs['To Max'].default_value=18.41
        tree.links.new(length.outputs['Value'],distance.inputs[0])
        stratified=node('ShaderNodeMath',-496,404)
        stratified.operation='MULTIPLY'
        tree.links.new(strat.outputs[0],stratified.inputs[0])
        tree.links.new(distance.outputs[0],stratified.inputs[1])
        inversion=node('ShaderNodeMapRange',-776,-295)
        inversion.interpolation_type='SMOOTHSTEP'
        inversion.inputs['From Min'].default_value=-1.3
        inversion.inputs['From Max'].default_value=4.7
        inversion.inputs['To Min'].default_value=2.57
        inversion.inputs['To Max'].default_value=0
        tree.links.new(z.outputs[2],inversion.inputs[0])
        combined=node('ShaderNodeMath',-532,-162)
        combined.operation='ADD'
        tree.links.new(stratified.outputs[0],combined.inputs[0])
        tree.links.new(inversion.outputs[0],combined.inputs[1])
        value=combined.outputs[0]
    else:
        info = node('ShaderNodeVolumeInfo', -820, 50)
        value = info.outputs['Density']
        if not name.endswith('veil'):
            # Evaporation and shear on the margins of the moving density fields.
            geometry = node('ShaderNodeNewGeometry',-1670,524)
            advect = node('ShaderNodeVectorMath',-1442,476)
            advect.operation='ADD'
            tree.links.new(geometry.outputs['Position'],advect.inputs[0])
            for frame in (1, *range(1272,1441,12)):
                time=world_time(frame/24)-30
                advect.inputs[1].default_value=(-.281*time,-.045*time,-.036*time)
                advect.inputs[1].keyframe_insert('default_value',frame=frame)
            turbulence = node('ShaderNodeTexNoise',-1227,531)
            turbulence.inputs['Scale'].default_value=.362 if cloud else .553
            turbulence.inputs['Detail'].default_value=3.54
            turbulence.inputs['Roughness'].default_value=.66
            tree.links.new(advect.outputs[0],turbulence.inputs[0])
            edge=node('ShaderNodeMapRange',-980,488)
            edge.interpolation_type='SMOOTHSTEP'
            edge.inputs['From Min'].default_value=.276
            edge.inputs['From Max'].default_value=.709
            edge.inputs['To Min'].default_value=.26
            edge.inputs['To Max'].default_value=1.64
            tree.links.new(turbulence.outputs[0],edge.inputs[0])
            drops=node('ShaderNodeMath',-737,319)
            drops.operation='MULTIPLY'
            tree.links.new(value,drops.inputs[0])
            tree.links.new(edge.outputs[0],drops.inputs[1])
            value=drops.outputs[0]
    scale = node('ShaderNodeMath', -570, 90)
    scale.operation = 'MULTIPLY'
    tree.links.new(value, scale.inputs[0])
    scale.inputs[1].default_value = extinction
    medium = node('ShaderNodeVolumePrincipled', -135, 160)
    medium.inputs['Color'].default_value = (.54,.71,.99,1) if air else (.98,.977,.96,1)
    medium.inputs['Anisotropy'].default_value = .45 if air else .43
    medium.inputs['Density Attribute'].default_value = ''
    tree.links.new(scale.outputs[0], medium.inputs['Density'])
    fill = node('ShaderNodeMath', -365, -142)
    fill.operation = 'MULTIPLY'
    fill.inputs[1].default_value = .178 if air else .199
    tree.links.new(scale.outputs[0], fill.inputs[0])
    tree.links.new(fill.outputs[0],medium.inputs['Emission Strength'])
    medium.inputs['Emission Color'].default_value = (.438,.737,1.,1.)
    if name.endswith('veil'):
        medium.inputs['Emission Color'].default_value = (.901,.718,.763,1.)
        fill.inputs[1].default_value = .47
    if cloud:
        illumination = node('ShaderNodeAttribute',-840,-315)
        illumination.attribute_name = 'irradiance'
        illumination.label = '云滴透射量'
        ramp = node('ShaderNodeValToRGB',-589,-326)
        ramp.color_ramp.elements[0].color = (.1,.19,.31,1)
        ramp.color_ramp.elements[1].color = (1.133,.65,.43,1)
        ramp.color_ramp.elements.new(.43).color = (.257,.312,.41,1)
        tree.links.new(illumination.outputs['Fac'],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],medium.inputs['Emission Color'])
        tree.links.new(ramp.outputs[0],medium.inputs['Color'])
        fill.inputs[1].default_value = .762
    out = node('ShaderNodeOutputMaterial', 190, 120)
    tree.links.new(medium.outputs[0],out.inputs['Volume'])
    return mat


def atmosphere(scene):
    coll = bpy.data.collections.new('07  天象 ｜ 晨光 · 云 · 霭')
    scene.collection.children.link(coll)
    daylight(scene, coll)
    haze = fog_material("霭 · 高度衰减", .00155, True)
    mesh = bpy.data.meshes.new("霭界")
    mesh.from_pydata([(x,y,z) for z in (-6,590) for y in (-620,700) for x in (-680,680)],[],
                     [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
    obj = bpy.data.objects.new('随高度转清的冬霭',mesh)
    obj.display_type = 'WIRE'
    coll.objects.link(obj)
    mesh.materials.append(haze)
    rng = random.Random(1112)
    volumes = {}
    for i,(name, density) in enumerate([('mist_01',.024),('mist_02',.062),('cloud_01',.135),('cloud_02',.095),('cloud_03',.19),('veil',.00336)]):
        data = bpy.data.volumes.new(name)
        data.filepath = str(ASSETS / (name + '.vdb'))
        data.materials.append(fog_material('云滴 · '+name,density,cloud=2<=i<=4))
        data.display.density = .014
        volumes[i] = data

    # Centre coordinates are at the middle of the film. Each bank crosses space in +X.
    def bank(kind, loc, size, turn=0, wind=.18):
        label = '拂檐' if kind<2 else ('层云' if kind<5 else '薄晕')
        obj = bpy.data.objects.new(label, volumes[kind])
        coll.objects.link(obj)
        base = (192,116,68) if kind<2 else ((256,144,96) if kind<5 else (320,184,80))
        obj.scale = tuple(a / b for a,b in zip(size,base))
        obj.rotation_euler[2] = radians(turn*(.32 if kind>1 else 1))
        drift = Vector((wind,wind*rng.uniform(-.15,.26),rng.uniform(-.009,.009)))
        for frame in (1, *range(1272,1441,12)):
            obj.location = Vector(loc) + drift * (world_time(frame/24)-30)
            obj.keyframe_insert('location',frame=frame)
        keys=obj.animation_data
        for curve in keys.action.layers[0].strips[0].channelbag(keys.action_slot).fcurves:
            for point in curve.keyframe_points:
                point.interpolation='LINEAR'
        return obj

    # Street inversion, deck, roof, inner courts.
    for k,p,d,a in [
        (1,(-36,-49,1.74),(46,25,12),55),
        (0,(-12,-43,.73),(62,22,6.84),-16),
        (0,(24,-71,-.6),(45,31,9.19),-42),
        (0,(36,-28,2.),(56,22,13),34),
        (0,(7,-28,.76),(47,39,7.34),2),
        (0,(-15.6,-16.,1.24),(41,22,9),83),
        (0,(-17,-89.,.16),(26,12,5),-30),
        (0,(18,-117.,-.42),(69,22,7),24),
        (0,(-38,-20,12),(47,19,13),-36),
        (0,(30,-12,17),(50,15,11),16),
        (1,(-29,8,23),(58,29,20),5),
        (1,(5,-14,23),(53,11,13),-21),
        (0,(21,5,28),(39,16,9),12),
        (0,(-21,-7,29),(40,22,8),-5),
        (2,(-57,0,24),(63,33,18),17),
        (2,(66,-17,19),(57,32,18),-39),
        (3,(5,34,19),(82,24,18),8),
        (3,(49,19,26),(73,26,24),-8),
        (3,(-55,-17,19),(77,21,17),-16),
        (2,(46,-10,26),(49,18,28),-10),
        (0,(13,-18,24),(42,12,10),12),
        (1,(-14,-14,22),(36,21,17),-2),
        (1,(-9,-19,13),(36,12,8),6),
    ]:
        bank(k,p,d,a,rng.uniform(.11,.29))
    bank(1,(-15,-31,16.3),(78,16,8.1),9,.279)
    bank(0,(-11,-33,18.49),(52,10,9.7),-12,.239)
    for i in range(21):
        sector = i*1.6
        r = rng.uniform(153,329)
        p = (r*cos(sector), r*sin(sector), rng.uniform(15,36))
        bank(2+i%3, p, (rng.uniform(112,256),rng.uniform(48,78),rng.uniform(28,55)),
             rng.uniform(-58,58), rng.uniform(.32,.81))
    for i in range(11):
        sector = i * 2.41
        r = rng.uniform(260,383)
        bank(2+i%3, (r*cos(sector), r*sin(sector), rng.uniform(32,59)),
             (rng.uniform(134,290),rng.uniform(65,121),rng.uniform(24,61)), rng.uniform(-56,61),.65)

    # Connected, low-lying water clouds rise behind the eaves. Wisps move
    # more quickly above the inversion, with a different prevailing azimuth.
    bank(4,(-52.49,20,35.31),(68,17,15),11,.306)
    bank(2,(31,20.7,34.84),(51.7,24,19),-24,.23)
    bank(3,(-14.83,-28.31,24.641),(45.42,16.5,10.03),-19,.277)
    for loc,size,turn in [
        ((19,164,132),(491,257,94),-23),
        ((-172,53,128),(451,238,74),147),
        ((158,-95,109),(382,264,91),229),
        ((-52,-190,123),(443,188,84),33),
    ]:
        bank(5,loc,size,turn,.634)


def settings(scene):
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x = 1280
    r.resolution_y = 720
    r.resolution_percentage = 100
    r.fps = 24
    scene.frame_start = 1
    scene.frame_end = 1440
    r.use_motion_blur = True
    r.motion_blur_shutter = .278
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 12
    r.image_settings.color_depth = '16'
    r.filepath = '//frames/'
    r.dither_intensity = 1.0
    ee = scene.eevee
    ee.taa_render_samples = 128
    ee.motion_blur_steps = 2
    ee.volumetric_tile_size = '8'
    ee.use_volume_custom_range = False
    ee.volumetric_start = .13
    ee.volumetric_end = 460.
    ee.volumetric_sample_distribution = .81
    ee.volumetric_samples = 128
    ee.use_volumetric_shadows = True
    ee.volumetric_shadow_samples = 18
    ee.shadow_pool_size = '256'
    ee.shadow_ray_count = 1
    ee.shadow_step_count = 10
    ee.use_raytracing = True
    ee.ray_tracing_options.screen_trace_quality=.52
    ee.ray_tracing_options.screen_trace_thickness=.064
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

