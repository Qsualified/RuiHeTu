"""上元余韵。以米为单位，吊件原点在吊点，其余在足底，前方为 −Y。

build() 返回未挂入场景的集合，以便在整座宫城中复用。动画直接存入
Blender 的变形键、驱动和材质。所有灯架、灯笼、衣帛与器皿均可环视。
"""

from math import cos, exp, pi, sin, sqrt, tau
from random import Random

import bpy
from mathutils import Vector
from mathutils.noise import noise


def _node(graph, kind, x, y):
    node = graph.nodes.new("ShaderNode" + kind)
    node.location = (x, y)
    return node


def _pigment(name, dark, light, roughness, *, metal=0, scale=14, silk=False, grain=None):
    material = bpy.data.materials.new("上元 · " + name)
    material.diffuse_color = (*light, 1.0)
    graph = material.node_tree
    shader = graph.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    if silk:
        shader.inputs["Sheen Weight"].default_value = 0.18
        shader.inputs["Sheen Roughness"].default_value = 0.68
        shader.inputs["Specular IOR Level"].default_value = .19
        shader.inputs["Roughness"].default_value = .63
        shader.inputs["Thin Wall"].default_value = True
    coords = _node(graph, "TexCoord", -1120, 100)
    vector = coords.outputs["Object"]
    if grain:
        stretch = _node(graph, "VectorMath", -930, 100)
        stretch.operation = "MULTIPLY"
        graph.links.new(vector, stretch.inputs[0])
        stretch.inputs[1].default_value = grain
        vector = stretch.outputs[0]
    weather = _node(graph, "TexNoise", -700, 120)
    weather.inputs["Scale"].default_value = scale
    weather.inputs["Detail"].default_value = 4
    weather.inputs["Roughness"].default_value = 0.62
    graph.links.new(vector, weather.inputs["Vector"])
    mix = _node(graph, "ValToRGB", -400, 160)
    mix.color_ramp.elements[0].position = 0.31
    mix.color_ramp.elements[0].color = (*dark, 1)
    mix.color_ramp.elements[1].position = 0.71
    mix.color_ramp.elements[1].color = (*light, 1)
    graph.links.new(weather.outputs[0], mix.inputs[0])
    graph.links.new(mix.outputs[0], shader.inputs["Base Color"])
    grain_noise = _node(graph, "TexNoise", -700, -240)
    grain_noise.inputs["Scale"].default_value = 630 if silk else 172
    grain_noise.inputs["Detail"].default_value = 1
    graph.links.new(vector, grain_noise.inputs["Vector"])
    bump = _node(graph, "Bump", -385, -210)
    bump.inputs["Strength"].default_value = 0.18 if silk else 0.32
    bump.inputs["Distance"].default_value = 0.0005 if silk else 0.0018
    graph.links.new(grain_noise.outputs[0], bump.inputs["Height"])
    graph.links.new(bump.outputs[0], shader.inputs["Normal"])
    return material


def _burnished_lamp(name, base, tint, strength, phase):
    """The silk is brighter opposite the flame. Cage and filament are separate meshes."""
    material = _pigment(name, tuple(v * 0.64 for v in base), base, 0.65, scale=26, silk=True)
    graph = material.node_tree
    shader = graph.nodes["Principled BSDF"]
    coords = graph.nodes["Texture Coordinate"]
    vertical = _node(graph, "SeparateXYZ", -880, -670)
    graph.links.new(coords.outputs["Generated"], vertical.inputs[0])
    ramp = _node(graph, "ValToRGB", -644, -640)
    ramp.color_ramp.interpolation = 'B_SPLINE'
    ramp.color_ramp.elements[0].color = (.003, .0002, .0001, 1)
    ramp.color_ramp.elements[1].color = (.002, .0001, 0, 1)
    for position, intensity in [(.13, .10), (.29, .49), (.43, 1), (.53, .87), (.73, .21), (.87, .06)]:
        stop = ramp.color_ramp.elements.new(position)
        stop.color = (intensity, tint[0] * intensity ** 1.65, tint[1] * intensity ** 2, 1)
    graph.links.new(vertical.outputs[2], ramp.inputs[0])
    ribs = _node(graph, "Attribute", -1090, -980)
    ribs.attribute_name = "灯骨"
    variability = _node(graph, "ObjectInfo", -1090, -1220)
    brightness = _node(graph, "MapRange", -865, -1220)
    graph.links.new(variability.outputs["Random"], brightness.inputs[0])
    brightness.inputs["To Min"].default_value = .68
    brightness.inputs["To Max"].default_value = 1.09
    # Each instanced lamp flickers independently, including adjacent lights of one type.
    beat = _node(graph, "Math", -863, -1500)
    beat.operation = 'MULTIPLY_ADD'
    graph.links.new(variability.outputs["Random"], beat.inputs[0])
    beat.inputs[1].default_value = tau
    beat.inputs[2].driver_add('default_value').driver.expression = ".391*frame+.41*sin(.289*frame)"
    wave = _node(graph, "Math", -657, -1500)
    wave.operation = 'SINE'
    graph.links.new(beat.outputs[0], wave.inputs[0])
    ember = _node(graph, "Math", -455, -1460)
    ember.operation = 'MULTIPLY_ADD'
    graph.links.new(wave.outputs[0], ember.inputs[0])
    ember.inputs[1].default_value = .082
    graph.links.new(brightness.outputs[0], ember.inputs[2])
    gauze = _node(graph, "ValToRGB", -850, -915)
    gauze.color_ramp.elements[0].position = .33
    gauze.color_ramp.elements[0].color = (.69, .59, .47, 1)
    gauze.color_ramp.elements[1].position = .70
    graph.links.new(graph.nodes["Noise Texture"].outputs[0], gauze.inputs[0])
    color = _node(graph, "MixRGB", -325, -628)
    color.blend_type = 'MULTIPLY'
    color.inputs[0].default_value = 1
    graph.links.new(ramp.outputs[0], color.inputs[1])
    graph.links.new(gauze.outputs[0], color.inputs[2])
    graph.links.new(color.outputs[0], shader.inputs["Emission Color"])
    shadows = _node(graph, "Math", -551, -1002)
    shadows.operation = 'MULTIPLY'
    graph.links.new(ribs.outputs["Factor"], shadows.inputs[0])
    graph.links.new(ember.outputs[0], shadows.inputs[1])
    power = _node(graph, "Math", -304, -967)
    power.operation = 'MULTIPLY'
    graph.links.new(shadows.outputs[0], power.inputs[0])
    graph.links.new(power.outputs[0], shader.inputs["Emission Strength"])
    flicker = power.inputs[1].driver_add("default_value")
    flicker.driver.expression = (
        f"{strength}*(.93+.029*sin(.69*frame+{phase})+.036*cos(.26*frame)"
        f"+.049*sin(.149*frame+{3*phase})*cos(.039*frame))"
    )
    return material


def _palette():
    mats = {
        "wood": _pigment("松木 · 细劈", (.069, .028, .012), (.29, .128, .049), .63,
                         scale=8, grain=(3.7, 3.2, .21)),
        "timber": _pigment("枋木 · 风干", (.044, .018, .009), (.198, .092, .045), .72,
                           scale=7, grain=(.2, 2.9, 4.2)),
        "rope": _pigment("缚棚麻", (.112, .056, .023), (.41, .256, .124), .83, scale=85),
        "red": _pigment("绛髹竹骨", (.08, .012, .007), (.31, .042, .015), .43,
                        scale=12, grain=(1, 1, .21)),
        "dark": _pigment("乌漆槅架", (.006, .004, .003), (.052, .024, .014), .38, scale=31),
        "gold": _pigment("箔金 · 微黯", (.232, .081, .021), (.79, .48, .142), .34, metal=.84, scale=41),
        "bronze": _pigment("铜胎 · 绿斑", (.008, .066, .058), (.251, .104, .036), .47,
                           metal=.76, scale=10),
        "stone": _pigment("方石 · 砻纹", (.095, .091, .082), (.30, .292, .255), .72, scale=10),
        "ash": _pigment("细香灰", (.072, .057, .032), (.435, .379, .317), .98, scale=126),
        "silk": _pigment("绯罗", (.17, .010, .008), (.39, .029, .013), .49, silk=True, scale=11),
        "turq": _pigment("青幕", (.008, .045, .048), (.033, .139, .123), .55, silk=True, scale=10),
        "ochre": _pigment("黄罗", (.377, .154, .025), (.687, .423, .103), .48, silk=True, scale=10),
        "border": _pigment("缕金织缘", (.356, .154, .039), (.816, .514, .177), .44,
                           metal=.34, silk=True, scale=69),
        "warm": _burnished_lamp("红纱燃烛", (.50, .039, .015), (.206, .027), 4.6, .5),
        "cool": _burnished_lamp("素绢残灯", (.66, .413, .20), (.39, .079), 2.45, 3.2),
        "dusk": _burnished_lamp("绯纱将熄", (.404, .049, .020), (.18, .005), .063, 5.1),
    }
    ember = bpy.data.materials.new("上元 · 乌芯余火")
    ember.diffuse_color = (1, .12, .018, 1)
    shader = ember.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (.255, .026, .004, 1)
    shader.inputs["Emission Color"].default_value = (1, .14, .016, 1)
    shader.inputs["Emission Strength"].driver_add("default_value").driver.expression = (
        "5.2+.7*sin(.18*frame)+.58*cos(.75*frame)"
    )
    mats["ember"] = ember
    for key, label, tint, strength in (("orange", "棚灯 · 绛", (1, .147, .031), 1.12),
                                       ("honey", "棚灯 · 缃", (1, .369, .091), 1.87)):
        lamp = _pigment(label, tuple(c*.17 for c in tint), tuple(c*.43 for c in tint), .62, silk=True)
        graph = lamp.node_tree
        shader = graph.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (*tint, 1.)
        gauze = _node(graph, "Attribute", -700, -624)
        gauze.attribute_name = "焰幅"
        brightness = _node(graph, "Math", -424, -622)
        brightness.operation = 'MULTIPLY'
        graph.links.new(gauze.outputs["Factor"], brightness.inputs[0])
        graph.links.new(brightness.outputs[0], shader.inputs["Emission Strength"])
        flame = brightness.inputs[1].driver_add("default_value")
        flame.driver.expression = f"{strength}*(.94+.04*sin(.38*frame)+.027*cos(.87*frame))"
        mats[key] = lamp
    return mats


def _instance(parent, collection, point, scale=1.0, angle=0.0):
    obj = bpy.data.objects.new(collection.name, None)
    obj.instance_type = 'COLLECTION'
    obj.instance_collection = collection
    obj.location = point
    obj.scale = (scale,) * 3
    obj.rotation_euler.z = angle
    obj.empty_display_size = 0.08
    parent.objects.link(obj)
    return obj


class _Surface:
    """Combine many pieces of the same moving assembly into one editable mesh."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.slots = {}
        self.indices = []
        self.smooth = []
        self.firelight = {}

    def face(self, key, verts, smooth=False):
        self.faces.append(verts)
        self.indices.append(self.slots.setdefault(key, len(self.slots)))
        self.smooth.append(smooth)

    def row(self, points):
        base = len(self.verts)
        self.verts.extend(points)
        return tuple(range(base, len(self.verts)))

    def join(self, key, a, b, smooth=True, close=True):
        for i in range(0 if close else 1, len(a)):
            self.face(key, (a[i-1], a[i], b[i], b[i-1]), smooth)

    def box(self, key, center, size):
        x, y, z = center
        dx, dy, dz = (s / 2 for s in size)
        a, b = [self.row([(x-dx, y-dy, h), (x+dx, y-dy, h),
                          (x+dx, y+dy, h), (x-dx, y+dy, h)]) for h in (z-dz, z+dz)]
        self.join(key, a, b, False)
        self.face(key, a[::-1])
        self.face(key, b)

    def lathe(self, key, center, profile, sides=24, angle=0.0, smooth=True, caps=False):
        x, y, z = center
        directions = [(cos(angle + tau*i/sides), sin(angle + tau*i/sides)) for i in range(sides)]
        rows = [self.row((x+r*cx, y+r*cy, z+h) for cx, cy in directions) for r, h in profile]
        for a, b in zip(rows, rows[1:]):
            self.join(key, a, b, smooth)
        if caps:
            self.face(key, rows[0][::-1])
            self.face(key, rows[-1])

    def ball(self, key, center, radius, sides=10, rings=6, height=None):
        if height is None:
            height = radius
        self.lathe(key, center, [(radius*cos(v), height*sin(v)) for v in
                    (-1.51+3.02*i/rings for i in range(rings+1))], sides, caps=True)

    def tube(self, key, points, radius, sides=7, closed=False, caps=True):
        """Sweep a tube along a polyline with a transported cross section."""
        path = [Vector(p) for p in points]
        directions = [(cos(tau*i/sides), sin(tau*i/sides)) for i in range(sides)]
        rows = []
        for i, p in enumerate(path):
            a = path[i-1] if closed or i else p
            b = path[(i+1) % len(path)] if closed or i+1 < len(path) else p
            tangent = (b-a).normalized()
            if not i:
                axis = tangent.orthogonal().normalized()
            else:
                axis = (axis - axis.dot(tangent)*tangent).normalized()
            cross = tangent.cross(axis)
            r = radius[i] if isinstance(radius, (list, tuple)) else radius
            rows.append(self.row(tuple(p + axis*(r*c) + cross*(r*s)) for c, s in directions))
        for a, b in zip(rows, rows[1:]):
            self.join(key, a, b)
        if closed:
            self.join(key, rows[-1], rows[0])
        elif caps:
            self.face(key, rows[0][::-1])
            self.face(key, rows[-1])

    def ring(self, key, center, r, wire, sides=32, cross=6):
        x, y, z = center
        self.tube(key, [(x+r*cos(tau*i/sides), y+r*sin(tau*i/sides), z) for i in range(sides)],
                  wire, cross, closed=True)

    def finish(self, collection, mats, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for key in self.slots:
            mesh.materials.append(mats[key])
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        if self.firelight:
            glow = mesh.attributes.new("焰幅", 'FLOAT', 'POINT')
            values = [0.]*len(self.verts)
            for first, factors in self.firelight.items():
                values[first:first+len(factors)] = factors
            glow.data.foreach_set('value', values)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def _pendulum(obj, phase, long=False):
    # Pivot at the suspension eye. The larger installation sways more slowly.
    period = .071 if long else .145
    amount = .019 if long else .057
    for i, factor in enumerate((.46, 1, .62)):
        driver = obj.driver_add("rotation_euler", i).driver
        driver.expression = (
            f"{amount*factor}*(sin({period*(1+.08*i)}*frame+{phase+i})"
            f"*(.64+.29*sin(.035*frame+{phase}))+.34*cos(.049*frame+{i}))"
        )


def _fringe(frame, x, y, z, length, radius, color, strands, seed):
    rng = Random(seed)
    frame.ball("gold", (x, y, z), radius*.52, 10, 4)
    frame.lathe(color, (x, y, z), [(radius*.44, -length*.22), (radius*.34, -length*.17),
                                  (radius*.66, -length*.094), (radius*.38, -length*.036)],
                14, caps=True)
    for knot in (.148, .173, .198):
        frame.ring("border", (x, y, z-length*knot), radius*.47, radius*.095, 12, 5)
    for i in range(strands*3):
        a = tau*i/(strands*3)
        dx, dy = radius*cos(a), radius*sin(a)
        tip = length*rng.uniform(.896, 1.056)
        flare = rng.uniform(.1, .86) if i%7 else rng.uniform(.93, 1.36)
        strand = []
        for u in (0, .24, .5, .76, 1.0):
            width = .31 + (flare-.31)*u
            breeze = radius*(.54*u*u + (.25+u)*.165*sin(5*u+a))
            strand.append((x+dx*width+breeze, y+dy*width+.06*radius*sin(a+4*u),
                           z-.171*length-u*(tip-.171*length)))
        r = radius*(.088 if i%7 else .044)
        frame.tube(color if i%9 else "border", strand, (r, r, r*.85, r*.73, r*.15),
                   4, caps=False)


def _mount_silk(cover, mats, frame, collection, name, ribs):
    obj = cover.finish(collection, mats, name)
    light = obj.data.attributes.new("灯骨", 'FLOAT', 'POINT')
    light.data.foreach_set("value", ribs)
    obj.parent = frame


def _lantern(mats, silk, phase):
    title = {"warm": "绯纱 · 灯火", "cool": "缃绢 · 残烛", "dusk": "绯纱 · 灰芯"}[silk]
    collection = bpy.data.collections.new("烛笼｜" + title)
    cage = _Surface()
    skin = _Surface()
    sides = 8
    theta = pi / sides
    # Two short shoulders, a slightly barrelled middle and a small, open top vent.
    profile = [(.179, -1.037), (.203, -1.013), (.248, -.97), (.268, -.929),
               (.277, -.882), (.282, -.682), (.272, -.485),
               (.258, -.445), (.217, -.403), (.177, -.378)]
    shadows = []
    rows = []
    for r, z in profile:
        vertices = []
        for i in range(sides):
            a = tau*(i+1)/sides
            for j in range(8):
                u = j/8
                depth = r*cos(theta) + .003*sin(pi*u)
                width = r*sin(theta)*(2*u-1)
                vertices.append((depth*cos(a)-width*sin(a), depth*sin(a)+width*cos(a), z))
                shadows.append(.37 + .63*sin(u*pi)**.42)
        rows.append(skin.row(vertices))
    for a, b in zip(rows, rows[1:]):
        skin.join(silk, a, b, smooth=False)
    for z, r, material in [(-1.063, .166, "dark"), (-1.032, .205, "red"),
                           (-.381, .193, "red"), (-.351, .181, "dark")]:
        vent = .125 if material == "red" else .117
        rim = [(vent, -.016), (r*.9, -.016), (r, -.013), (r, .013),
               (r*.93, .018), (vent, .018), (vent, -.016)]
        cage.lathe(material, (0, 0, z), rim, sides, theta, smooth=False)
        cage.lathe("gold", (0, 0, z), [(r+.001, -.006), (r+.001, .002)], sides, theta, False)
    # An open crown and a pierced drip tray allow the candle to draw air.
    cage.lathe("bronze", (0, 0, -1.054),
               [(.042, -.014), (.059, -.008), (.076, .003), (.077, .011),
                (.072, .013), (.067, .006), (.042, -.001), (.031, .002)], 24, caps=True)
    cage.lathe("gold", (0, 0, -1.049), [(.037, -.007), (.044, .019), (.036, .025)], 12)
    for i in range(sides):
        a = tau*i/sides+theta
        cage.tube("bronze", [(r*cos(a), r*sin(a), -1.057) for r in (.052, .137)], .006, 7)
    for r, z in [(.273, -.917), (.265, -.457), (.278, -.887), (.273, -.482)]:
        cage.lathe("gold", (0, 0, z), [(r+.004, -.004), (r+.004, .004)], sides, theta, False)
    for i in range(sides):
        a = tau*i/sides + theta
        cx, cy = cos(a), sin(a)
        cage.tube("dark", [(r*cx, r*cy, z) for r, z in profile], .008, 5)
        for z, r in [(-.928, .27), (-.456, .26)]:
            cage.ball("gold", (r*cx, r*cy, z), .014, 6, 3)
        if i % 2 == 0:
            cage.tube("rope", [(cx*.156, cy*.156, -.346), (cx*.014, cy*.014, -.137)],
                      .006, 5)
            cage.tube("red", [(cx*.171, cy*.171, -1.039), (cx*.014, cy*.014, -1.169)],
                      .006, 5)
        # Slim gilt flower, applied to the outside of each silk panel.
        a -= theta
        for radius, undulation in [(.065, .014), (.038, -.011)]:
            petals = []
            for j in range(40):
                p = tau*j/40
                r = radius + undulation*sin(p*5)
                u, v = r*cos(p), r*sin(p)
                d = .265 - .032*abs(v)
                petals.append((d*cos(a)-u*sin(a), d*sin(a)+u*cos(a), -.676+v))
            cage.tube("gold", petals, .0026, 4, closed=True)
        cage.ball("gold", (.264*cos(a), .264*sin(a), -.676), .011, 8, 4)
    cage.tube("rope", [(0, 0, 0), (0, 0, -.142)], .009, 6)
    cage.ball("gold", (0, 0, -.139), .024, 8, 4)
    cage.lathe("ochre", (0, 0, 0), [(.032, -1.047), (.032, -.81),
                                    (.030, -.78), (.014, -.786)], 12, caps=True)
    cage.tube("dark", [(0, 0, -.78), (.008, 0, -.75)], .004)
    if silk != "dusk":
        cage.lathe("ember", (.008, 0, -.751), [(.004, 0), (.012, .012), (.003, .05)],
                   9, caps=True)
    cage.ball("turq", (0, 0, -1.174), .031, 10, 5, .042)
    _fringe(cage, 0, 0, -1.23, .297, .041, "silk" if silk == "cool" else "ochre",
            16, int(100*phase))
    obj = cage.finish(collection, mats, "竹骨珠络 · " + title)
    _mount_silk(skin, mats, obj, collection, "蒙绢 · " + title, shadows)
    _pendulum(obj, phase)
    return collection


def _great_ball(mats):
    collection = bpy.data.collections.new("朵楼｜绯纱贴金大灯球")
    frame = _Surface()
    silk = _Surface()
    sectors = 12
    center = -2.10
    radius = 1.557
    heights = [-1.327 + 2.654*j/32 for j in range(33)]
    silk.lathe("warm", (0, 0, center), [(radius*cos(phi), 1.451*sin(phi)) for phi in heights],
               120, pi/sectors)
    shadows = [(.31+.69*sin(pi*(i%10)/10)**.42) * (1-.36*abs(cos(3*pi*j/32))**23)
               for j in range(33) for i in range(120)]
    frame.tube("dark", [(0, 0, 0), (0, 0, -.215)], .038, 10)
    frame.lathe("gold", (0, 0, -.222), [(.115, -.12), (.167, -.072), (.167, -.036),
                                      (.109, .003), (.08, .067), (.041, .085)], 24, caps=True)
    for i in range(sectors):
        a = tau*i/sectors + pi/sectors
        cx, cy = cos(a), sin(a)
        frame.tube("red", [((radius+.010)*cos(phi)*cx, (radius+.010)*cos(phi)*cy,
                            center + 1.451*sin(phi)) for phi in heights], .029, 6)
        frame.tube("rope", [(.056*cx, .056*cy, -.215), (.67*cx, .67*cy, -.557)], .015, 6)
        for dz in (-.52, .52):
            r = 1.572*sqrt(1-(dz/1.451)**2)
            frame.ball("gold", (r*cx, r*cy, center+dz), .065, 8, 4)
        # Roundels follow the sphere in both axes, leaving the gauze visible.
        a -= pi/sectors
        for r, material, wire in [(.365, "red", .027), (.337, "gold", .014),
                                  (.212, "gold", .012), (.116, "gold", .012)]:
            points = []
            for j in range(60):
                t = tau*j/60
                line = r
                if r < .3:
                    line += (.046 if r > .2 else -.043) * sin(5*t)
                phi = line*sin(t) / 1.451
                alpha = a + line*cos(t)/radius
                rho = (radius+.014)*cos(phi)
                points.append((rho*cos(alpha), rho*sin(alpha), center+1.451*sin(phi)))
            frame.tube(material, points, wire, 5, closed=True)
        frame.ball("gold", (1.572*cos(a), 1.572*sin(a), center), .046, 8, 4)
        _fringe(frame, .746*cx, .746*cy, -3.50, .44, .053, "ochre", 9, i)
    for dz in [-.91, -.54, -.463, .463, .54, .91]:
        r = 1.561*sqrt(1-(dz/1.451)**2)
        material = "red" if abs(dz) == .54 else "gold"
        frame.ring(material, (0, 0, center+dz), r, .029 if material == "red" else .016, 56)
    for z in [-.658, -3.518]:
        frame.lathe("red", (0, 0, z), [(.40, -.079), (.478, -.056), (.478, .062),
                                         (.414, .093)], 24, caps=True)
        frame.ring("gold", (0, 0, z+.019), .483, .022)
    frame.lathe("turq", (0, 0, -.632), [(.71, -.079), (.72, .058), (.32, .19),
                                        (.143, .299)], 24, caps=True)
    frame.ring("gold", (0, 0, -.599), .725, .024)
    frame.lathe("red", (0, 0, -3.501), [(.295, -.16), (.788, -.028),
                                        (.794, .116), (.591, .158)], 24, caps=True)
    frame.ring("gold", (0, 0, -3.49), .791, .031)
    frame.ball("turq", (0, 0, -3.746), .136, 20, 8, .186)
    _fringe(frame, 0, 0, -3.902, .656, .131, "ochre", 34, 71)
    frame.lathe("ochre", (0, 0, 0), [(.12, -3.55), (.109, -2.45)], 24, caps=True)
    frame.tube("dark", [(0, 0, -2.458), (0, 0, -2.369)], .018)
    frame.ball("ember", (0, 0, -2.334), .035, 9, 5, .085)
    obj = frame.finish(collection, mats, "朱骨金圈 · 朵楼")
    _mount_silk(silk, mats, obj, collection, "灯球 · 红纱", shadows)
    _pendulum(obj, 2.8, long=True)
    return collection


class _Silk(_Surface):
    """Pinned cloth. Two pairs of relative shape keys transport ripples along the cut."""

    def __init__(self):
        super().__init__()
        self.flutter = []

    def weave(self, shape, color, nx, ny):
        for j in range(ny+1):
            row = []
            for i in range(nx+1):
                point, direction, phase = shape(i/nx, j/ny)
                row.append(point)
                self.flutter.append((direction, phase))
            current = self.row(row)
            if j:
                for i in range(nx):
                    key = color((i+.5)/nx, (j-.5)/ny) if callable(color) else color
                    self.face(key, (previous[i], current[i], current[i+1], previous[i+1]), True)
            previous = current

    def fly(self, collection, mats, name, phase, speed=1.):
        obj = self.finish(collection, mats, name)
        obj.shape_key_add(name="原褶")
        for frequency, strength, wave, label in [(1, 1, sin, "主浪 · 正"),
                                                (1, 1, cos, "主浪 · 余"),
                                                (2.27, .23, sin, "丝颤 · 正"),
                                                (2.27, .23, cos, "丝颤 · 余")]:
            key = obj.shape_key_add(name=label)
            key.slider_min = -1.2
            key.slider_max = 1.2
            coords = []
            for point, (d, k) in zip(self.verts, self.flutter):
                m = wave(frequency*k)*strength
                coords.extend((point[0]+d[0]*m, point[1]+d[1]*m, point[2]+d[2]*m))
            key.data.foreach_set('co', coords)
            driver = key.driver_add("value").driver
            component = "cos" if wave == sin else "sin"
            driver.expression = (f"(.78+.21*sin(.035*frame+{phase}))*"
                                 f"{component}({phase}-{.087*speed*frequency**.8}*frame)")
        return obj

    def streamer(self, origin, span, width, color, phase, sway=.21):
        x, y, z = origin
        dx, dy, dz = span
        length = sqrt(dx*dx+dz*dz)

        def shape(u, v):
            a = 9.1*v + phase
            angle = sin(6*v+phase)*.66*v + .41*sin(phase)
            cross = width*(u-.5)*(.24+.76*sin(pi*v*.6))
            tail = (1-abs(u-.5)*2)*width*.65*v**14
            p = (x + dx*v**1.31 - cross*dz*cos(angle)/length + .11*v*sin(a),
                 y + dy*v + cross*sin(angle) + .062*v*cos(a*.86),
                 z + dz*v + tail + .044*v*cos(a) + cross*dx*cos(angle)/length)
            return p, (sway*.53*v, sway*v, sway*.28*v*v), a+.4*u

        self.weave(shape, lambda u, v: "border" if min(u, 1-u) < .09 else color, 8, 34)


def _banner(mats):
    collection = bpy.data.collections.new("仪仗｜绛旌 · 盘花")
    staff = _Surface()
    staff.lathe("stone", (0, 0, 0), [(.383, 0), (.383, .086), (.343, .125), (.328, .152),
                                     (.328, .185), (.243, .224), (.191, .332), (.186, .358)],
                8, pi/8, smooth=False, caps=True)
    staff.lathe("bronze", (0, 0, .34), [(.166, 0), (.163, .086), (.119, .111), (.085, .171),
                                         (.081, .374), (.099, .411), (.096, .448)], caps=True)
    staff.lathe("red", (0, 0, 0), [(.078, .702), (.064, 3.28), (.055, 6.131)], 18, caps=True)
    for h in (.791, .826, 1.078, 5.662, 5.978, 6.085):
        staff.ring("gold", (0, 0, h), .08 if h < 2 else .06, .012, 18)
    staff.lathe("gold", (0, 0, 6.101), [(.073, 0), (.137, .031), (.131, .061), (.098, .084),
                                          (.064, .141), (.086, .172), (.079, .214), (.032, .258),
                                          (.061, .296), (.042, .337), (.009, .385)], 20, caps=True)
    for i in range(10):
        a = tau*i/10
        staff.tube("gold", [(r*cos(a), r*sin(a), z) for r, z in
                            [(.058, 6.19), (.107, 6.229), (.156, 6.288)]],
                   (.034, .027, .004), 6)
    staff.tube("dark", [(-.15, 0, 5.858), (1.365, 0, 5.858)], .036, 12)
    for x in (-.163, 1.391):
        staff.ball("gold", (x, 0, 5.858), .061, 12, 6)
    staff.tube("rope", [(.01, 0, 6.101), (1.27, 0, 5.855)], .009, 5)
    for i in range(11):
        x = .127 + 1.121*i/10
        staff.tube("ochre", [(x, .049*cos(tau*j/12), 5.839+.070*sin(tau*j/12)) for j in range(12)],
                   .011, 5, closed=True)
    _fringe(staff, -.162, 0, 5.826, .482, .093, "silk", 14, 7)
    staff.finish(collection, mats, "八棱柱础 · 髹杆铜顶")
    cloth = _Silk()

    def face(u, v):
        a = 7.35*v - u*.82
        pleat = sin(18*u + 1.7*v)*(.011+.035*v)
        position = (.116+1.149*u+.317*v**1.61+.072*v*sin(a),
                    -.022 + pleat + v*.097*cos(a),
                    5.77-2.367*v+.094*v*sin(a+u)+.081*sin(3*pi*u)*v**8)
        return position, (.073*v*v, .168*v, .037*v**1.4), a

    def field(u, v):
        margin = min(u, 1-u, 2*v, 2*(1-v))
        if margin < .024 or .072 < margin < .095:
            return "border"
        if margin < .072:
            return "turq"
        return "silk"

    cloth.weave(face, field, 46, 84)
    # Gold thread on the moving flag. The reverse carries the same embroidery.
    def thread(u, v):
        if v < .27 or .49 < v < .58 or v > .905:
            return "border"
        if v < .49 or v > .82:
            return "turq"
        return "ochre"

    for side in (-1, 1):
        def rosette(u, v):
            a = u*tau
            r = (.289 + .055*cos(8*a)) * (.01+.99*v)
            point, direction, phase = face(.5+r*cos(a), .386+.483*r*sin(a))
            return (point[0], point[1]+side*.004, point[2]), direction, phase
        cloth.weave(rosette, thread, 96, 15)

    for i in range(4):
        def tail(u, v):
            (x, y, z), (dx, dy, dz), k = face((i+.5 + .51*(u-.5))/4, 1.)
            a = k + (4.1+.78*i)*v
            p = (x+(.23+.04*i)*v+.074*v*cos(a), y+.09*v*sin(a),
                 z-v*(1.06+.18*sin(i+1))+.105*v**8*(1-abs(2*u-1)))
            return p, (dx+.06*v, dy+.08*v, dz+.03*v), a
        cloth.weave(tail, "ochre" if i%2 else "silk", 8, 21)
    cloth.streamer((.012, -.065, 6.089), (1.866, -.533, -1.332), .156, "silk", .37, .185)
    cloth.fly(collection, mats, "旌面与分尾 · 风褶", .86, 1.28)
    return collection


def _drape(mats):
    collection = bpy.data.collections.new("临轩｜黄缘帷幔")
    pole = _Surface()
    pole.tube("dark", [(-2.346, 0, -.041), (2.346, 0, -.041)], .043, 14)
    folds = _Silk()
    for side in (-1, 1):
        pole.ball("gold", (2.347*side, 0, -.041), .056, 10, 5)
        peak = side*1.953
        for j in range(14):
            x = side*(.101+2.15*j/13)
            pole.tube("gold", [(x, .066*cos(tau*i/12), -.057+.069*sin(tau*i/12)) for i in range(12)],
                      .011, 5, closed=True)
        for z in (-1.554, -1.593, -1.632):
            pole.ring("silk", (peak, 0, z), .172, .027, 22)
        _fringe(pole, peak, -.162, -1.603, .363, .056, "ochre", 14, 23)

        def panel(u, v):
            upper = max(0, 1-v/.69)
            lower = max(0, (v-.69)/.31)
            span = .27 + 1.94*upper**1.45 + .62*lower**1.5
            crease = 11*pi*u + .9*sin(5*v+side) + .51*cos(16*u+side)
            free = .84*upper*(1-upper) + lower
            pos = (peak + side*((u-.5)*span-.767*upper**1.27-.063*lower),
                   .019-.067*cos(crease) - .169*upper*(1-upper) + .053*lower*sin(7*u),
                   -.117-2.186*v-.102*lower*cos(3.7*u+.41*side))
            return pos, (.049*free, .13*free, .042*free), 5.9*v-2.7*u+side

        def hem(u, v):
            gap = min(u, 1-u, 1-v)
            if gap < .021 or .052 < gap < .064:
                return "border"
            if gap < .054:
                return "turq"
            return "ochre"

        folds.weave(panel, hem, 66, 44)
        folds.streamer((peak, -.158, -1.599), (.182, -.284, -.63), .09, "silk", 3+side, .095)

    def pelmet(u, v):
        height = .36 + .343*sin(pi*u) + .047*sin(3*pi*u)
        p = ((u-.5)*4.578, -.114-.081*v-.043*sin(28*pi*u+.5*v+.65*cos(19*u)),
             -.069-v*height-.027*v*cos(23*pi*u))
        return p, (.009*v, .057*v, .026*v), 11*u+2*v

    def band(u, v):
        if .68 < v < .742 or v > .93:
            return "border"
        return "turq" if v > .74 else "ochre"

    folds.weave(pelmet, band, 112, 15)
    pole.finish(collection, mats, "横楣 · 金环与绛结")
    folds.fly(collection, mats, "黄罗 · 系幔", .49, .72)
    return collection


def _smoke():
    """A rising, spreading plume advected through a three-dimensional noise field."""
    material = bpy.data.materials.new("上元 · 沉烟")
    graph = material.node_tree
    graph.nodes.clear()
    link = graph.links.new
    coords = _node(graph, "TexCoord", -1870, 70)
    separate = _node(graph, "SeparateXYZ", -1660, 70)
    link(coords.outputs["Generated"], separate.inputs[0])
    height = separate.outputs[2]

    def scalar(op, a, b, x, y):
        math = _node(graph, "Math", x, y)
        math.operation = op
        link(a, math.inputs[0])
        if isinstance(b, bpy.types.NodeSocket):
            link(b, math.inputs[1])
        else:
            math.inputs[1].default_value = b
        return math.outputs[0]

    def vector(op, a, b, x, y):
        math = _node(graph, "VectorMath", x, y)
        math.operation = op
        link(a, math.inputs[0])
        target = math.inputs[3] if op == 'SCALE' else math.inputs[1]
        if isinstance(b, bpy.types.NodeSocket):
            link(b, target)
        else:
            target.default_value = b
        return math

    # Move fine turbulence up through the plume, and bend its axis downwind.
    instance = _node(graph, "ObjectInfo", -2270, 461)
    seed = scalar("MULTIPLY", instance.outputs["Random"], tau, -2065, 515)
    spatial = vector("ADD", coords.outputs["Generated"], seed, -1810, 674)
    shift = vector("ADD", spatial.outputs[0], (0, 0, 0), -1590, 670)
    shift.inputs[1].driver_add('default_value', 2).driver.expression = "-frame*.0067"
    noise = _node(graph, "TexNoise", -1380, 660)
    noise.inputs["Scale"].default_value = 6.35
    noise.inputs["Detail"].default_value = 3.1
    noise.inputs["Roughness"].default_value = .49
    link(shift.outputs[0], noise.inputs[0])
    offset = vector("SUBTRACT", noise.outputs["Color"], (.5, .5, .5), -1140, 634)
    amplitude = scalar("MULTIPLY", height, .88, -1300, 334)
    amplitude = scalar("ADD", amplitude, .072, -1110, 334)
    eddies = vector("SCALE", offset.outputs[0], amplitude, -911, 568)
    drift = scalar("POWER", height, 1.29, -1400, -98)
    drift = scalar("MULTIPLY", drift, .426, -1210, -98)
    drift = scalar("ADD", drift, .2821, -1029, -98)
    phase = scalar("MULTIPLY", height, 42.6, -1940, -340)
    phase = scalar("ADD", phase, seed, -1730, -340)
    phase = scalar("ADD", phase, 0., -1550, -340)
    phase.node.inputs[1].driver_add('default_value').driver.expression = "-.269*frame+.42*sin(.045*frame)"
    axis = _node(graph, "CombineXYZ", -593, 80)
    expansion = scalar("POWER", height, .745, -1370, -779)
    for i, (op, amount) in enumerate((('SINE', .153), ('COSINE', .108))):
        yy = -330-i*246
        bend = scalar(op, phase, 0, -1350, yy)
        bend = scalar("MULTIPLY", bend, expansion, -1160, yy)
        bend = scalar("MULTIPLY", bend, amount, -964, yy)
        bend = scalar("ADD", bend, drift if i == 0 else .49, -776, yy)
        link(bend, axis.inputs[i])
    link(height, axis.inputs[2])
    distance = vector("SUBTRACT", coords.outputs[0], axis.outputs[0], -596, 320)
    curl = vector("ADD", distance.outputs[0], eddies.outputs[0], -402, 327)
    flattened = vector("MULTIPLY", curl.outputs[0], (1.31, .96, 0), -218, 286)
    radius = vector("LENGTH", flattened.outputs[0], (0, 0, 0), -17, 285)
    width = scalar("MULTIPLY", height, .21, -391, -65)
    width = scalar("ADD", width, .038, -184, -65)
    taper = _node(graph, "MapRange", 172, 332)
    taper.interpolation_type = 'SMOOTHSTEP'
    link(radius.outputs[1], taper.inputs[0])
    link(width, taper.inputs["From Max"])
    taper.inputs["To Min"].default_value = 1.
    taper.inputs["To Max"].default_value = 0.
    fade = _node(graph, "MapRange", 136, -36)
    link(height, fade.inputs[0])
    fade.inputs["To Min"].default_value = 5.7
    fade.inputs["To Max"].default_value = 0
    curve = scalar("POWER", taper.outputs[0], 1.52, 390, 323)
    density = scalar("MULTIPLY", curve, fade.outputs[0], 587, 316)
    pulse = _node(graph, "MapRange", 180, 650)
    link(noise.outputs[0], pulse.inputs[0])
    pulse.inputs["From Min"].default_value = .275
    pulse.inputs["From Max"].default_value = .725
    pulse.inputs["To Min"].default_value = .59
    pulse.inputs["To Max"].default_value = 1.32
    density = scalar("MULTIPLY", density, pulse.outputs[0], 797, 391)
    volume = _node(graph, "VolumePrincipled", 1067, 321)
    volume.inputs["Color"].default_value = (.85, .876, .92, 1)
    volume.inputs["Anisotropy"].default_value = .23
    volume.inputs["Density Attribute"].default_value = ""
    link(density, volume.inputs["Density"])
    lift = scalar("MULTIPLY", density, .284, 801, 99)
    link(lift, volume.inputs["Emission Strength"])
    volume.inputs["Emission Color"].default_value = (.69, .76, .89, 1)
    out = _node(graph, "OutputMaterial", 1310, 331)
    link(volume.outputs[0], out.inputs["Volume"])
    return material


def _charcoal():
    """Ash darkens the grain, exposing red heat only inside warped shrinkage cracks."""
    material = _pigment("炭皮 · 红隙", (.004, .002, .001), (.47, .429, .374), .92,
                         scale=119, grain=(.83, 1.28, 1.51))
    graph = material.node_tree
    link = graph.links.new
    shader = graph.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value = .19
    ash = shader.inputs["Base Color"].links[0].from_node.color_ramp.elements
    ash.new(.481).color = (.016, .011, .008, 1)
    ash.new(.546).color = (.053, .046, .036, 1)
    ash.new(.592).color = (.361, .321, .275, 1)
    grain = graph.nodes["Noise Texture"]
    warp = _node(graph, "VectorMath", -1390, -612)
    warp.operation = 'SCALE'
    link(grain.outputs["Color"], warp.inputs[0])
    warp.inputs["Scale"].default_value = .012
    warped = _node(graph, "VectorMath", -1160, -633)
    warped.operation = 'ADD'
    link(warp.outputs[0], warped.inputs[0])
    link(grain.inputs["Vector"].links[0].from_socket, warped.inputs[1])
    cracks = _node(graph, "TexVoronoi", -934, -605)
    cracks.feature = 'DISTANCE_TO_EDGE'
    cracks.inputs['Scale'].default_value = 82.
    link(warped.outputs[0], cracks.inputs["Vector"])
    fracture = _node(graph, "Bump", -150, -383)
    fracture.inputs["Strength"].default_value = .73
    fracture.inputs["Distance"].default_value = .0032
    link(cracks.outputs["Distance"], fracture.inputs["Height"])
    link(graph.nodes["Bump"].outputs[0], fracture.inputs["Normal"])
    link(fracture.outputs[0], shader.inputs["Normal"])
    thermal = _node(graph, "ValToRGB", -679, -679)
    stops = thermal.color_ramp.elements
    stops[0].color = (1., .177, .009, 1)
    stops[1].position = .275
    stops[1].color = (.001, 0, 0, 1)
    for position, color in [(.031, (.86, .073, .003)), (.067, (.32, .013, .001)),
                            (.12, (.059, .001, .0001)), (.165, (.014, .0002, 0))]:
        stops.new(position).color = (*color, 1)
    link(cracks.outputs["Distance"], thermal.inputs[0])
    link(thermal.outputs[0], shader.inputs["Emission Color"])

    breath = _node(graph, "TexNoise", -931, -1081)
    breath.noise_dimensions = '4D'
    breath.inputs["Scale"].default_value = 45.
    breath.inputs["Detail"].default_value = 2.3
    breath.inputs["W"].driver_add("default_value").driver.expression = ".0053*frame"
    link(warped.outputs[0], breath.inputs["Vector"])
    intensity = _node(graph, "MapRange", -690, -1073)
    link(breath.outputs[0], intensity.inputs[0])
    intensity.inputs["From Min"].default_value = .405
    intensity.inputs["From Max"].default_value = .67
    intensity.inputs["To Min"].default_value = .016
    intensity.inputs["To Max"].default_value = 2.05
    patch = _node(graph, "Attribute", -698, -1390)
    patch.attribute_name = "焰幅"
    heat = _node(graph, "Math", -452, -1050)
    heat.operation = 'MULTIPLY'
    link(intensity.outputs[0], heat.inputs[0])
    link(patch.outputs["Factor"], heat.inputs[1])
    # White ash lodged in the cracks masks the bright coal beneath.
    dust = _node(graph, "MapRange", -443, -1320)
    link(grain.outputs[0], dust.inputs[0])
    dust.inputs["From Min"].default_value = .504
    dust.inputs["From Max"].default_value = .609
    dust.inputs["To Min"].default_value = 1.
    dust.inputs["To Max"].default_value = .03
    cooled = _node(graph, "Math", -228, -1103)
    cooled.operation = 'MULTIPLY'
    link(heat.outputs[0], cooled.inputs[0])
    link(dust.outputs[0], cooled.inputs[1])
    link(cooled.outputs[0], shader.inputs["Emission Strength"])
    return material


def _ash_bed(collection, mats):
    """Packed powder, broken grey flakes and fuel partly buried in the powder."""
    rng = Random(1112)
    ash = _Surface()

    def level(x, y):
        return (1.239 + .017*exp(-78*(x*x+y*y)) + .008*noise((x*27, y*27, 5.2))
                + .004*noise((x*105, y*105, .41)) + .0016*noise((x*247, y*247, 8.6)))

    angles = [(cos(tau*i/172), sin(tau*i/172)) for i in range(172)]
    for j in range(64, 0, -1):
        r = .322*j/64
        row = ash.row((x*r, y*r, level(x*r, y*r)) for x,y in angles)
        if j < 64:
            ash.join("ash", previous, row)
        previous = row
    ash.face("ash", row)
    for i in range(1520):
        theta = rng.random()*tau
        dist = .313*rng.random()**.68
        x, y = cos(theta)*dist, sin(theta)*dist
        a = rng.random()*tau
        size = .00086+.0056*rng.random()**3
        width = size*rng.uniform(.25, .87)
        z = level(x, y)-size*.27
        depth = size*rng.uniform(.39, .99)
        corners = []
        for j in range(5):
            t = tau*(j+rng.uniform(-.13,.13))/5
            dx = size*cos(t)
            dy = width*sin(t)
            corners.append((x+dx*cos(a)-dy*sin(a), y+dx*sin(a)+dy*cos(a),
                            z+depth*rng.uniform(-.38, .57)))
        ring = ash.row(corners)
        point = ash.row([(x, y, z+depth)])[0]
        key = "lime" if i%6 == 0 else ("coal" if i%5 == 0 else "ash")
        for j in range(5):
            ash.face(key, (ring[j-1], ring[j], point))
        ash.face(key, ring[::-1])

    # Split chunks with eroded ends. Each stick has its own residual heat.
    pieces = [(-.006,-.031, .21, .096,.017,.76), (.032,.016,-.43,.083,.014,.92),
              (-.042,.019, 1.2, .079,.019,.32), (.014,.001,1.31,.062,.016,1.),
              (.07,-.012, 2.32,.046,.013,.28), (-.074,-.032,1.86,.037,.012,.19)]
    for i in range(34):
        a = rng.random()*tau
        r = rng.uniform(.029, .139)
        pieces.append((r*cos(a),r*sin(a),rng.random()*tau,rng.uniform(.012,.034),
                       rng.uniform(.004,.011),rng.random()**2*.42))
    for x,y,a,length,radius,heat in pieces:
        z = level(x,y)+radius*(.54 if heat > .55 else .12)
        dx, dy = cos(a), sin(a)
        slope = radius*rng.uniform(-.46, .52)
        sides = 11
        profile = [rng.uniform(.69, 1.18) for _ in range(sides)]
        for j in range(11):
            u = .2*j-1
            section, values = [], []
            for i in range(sides):
                t = tau*(i+.11*u)/sides
                d = radius*profile[i]*rng.uniform(.83, 1.087)*(1-.29*u**8)
                along = length*(u*.5+rng.uniform(-.044, .044))
                across = d*cos(t)
                section.append((x+along*dx-across*dy, y+along*dy+across*dx,
                                z+d*sin(t)+slope*u))
                values.append(heat*rng.uniform(.04, 1.32))
            ash.firelight[len(ash.verts)] = values
            row = ash.row(section)
            if j:
                ash.join("coal", previous, row, smooth=False)
            else:
                ash.face("coal", row[::-1])
            previous = row
        ash.face("coal", row)
    ash.finish(collection, {
        "ash": mats["ash"], "coal": _charcoal(),
        "lime": _pigment("香炭 · 白灰", (.18,.159,.129), (.58,.531,.466), .94, scale=270)
    }, "沉香 · 白灰、碎炭与暗红余火")
    light = bpy.data.lights.new("炭隙 · 回暖", 'POINT')
    light.color = (1., .164, .019)
    light.shadow_soft_size = .045
    light.specular_factor = .19
    light.use_shadow = False
    light.volume_factor = .03
    light.driver_add("energy").driver.expression = ".368+.047*sin(.079*frame)+.029*cos(.118*frame)"
    bounce = bpy.data.objects.new("炉内 · 映炭", light)
    bounce.location = (0, 0, 1.286)
    collection.objects.link(bounce)


def _incense(mats):
    collection = bpy.data.collections.new("露台｜折沿荷瓣炉")
    base = _Surface()
    base.lathe("stone", (0, 0, 0), [
        (.454, 0), (.462, .017), (.462, .083), (.455, .089), (.422, .108),
        (.420, .131), (.402, .142), (.402, .167), (.356, .172),
        (.354, .209), (.321, .216), (.314, .224), (.296, .247),
        (.290, .271), (.290, .445), (.299, .475), (.337, .495), (.369, .507),
        (.371, .542), (.399, .549), (.421, .605), (.428, .618), (.427, .654),
        (.421, .662), (.449, .672), (.452, .682), (.451, .737), (.442, .745)],
        8, pi/8, smooth=False, caps=True)
    for i in range(8):
        a = tau*i/8
        x, y = cos(a), sin(a)
        base.tube("stone", [(.289*cos(a+pi/8), .289*sin(a+pi/8), h) for h in (.216, .303, .464, .501)],
                  (.039, .026, .026, .035), 8)
        for radius in (.067, .029):
            ribbon = []
            for j in range(48):
                t = tau*j/48
                r = radius*(1+.22*cos(6*t))
                ribbon.append((.268*x-r*cos(t)*y, .268*y+r*cos(t)*x, .36+r*sin(t)))
            base.tube("stone", ribbon, .007, 6, closed=True)
    plinth = base.finish(collection, mats, "八角束腰石座")
    bevel = plinth.modifiers.new("砻石棱线", 'BEVEL')
    bevel.width = .0034
    bevel.segments = 2
    bevel.limit_method = 'ANGLE'
    bevel.angle_limit = .65
    cup = _Surface()
    shell = [
        (.188, .744), (.205, .75), (.217, .757), (.217, .773), (.205, .783),
        (.188, .788), (.178, .801), (.156, .815), (.120, .836), (.100, .856),
        (.082, .883), (.074, .916), (.075, .936), (.089, .943), (.099, .955),
        (.099, .97), (.087, .981), (.081, .99), (.105, 1.001), (.174, 1.015),
        (.208, 1.026), (.24, 1.043), (.267, 1.061), (.297, 1.092), (.319, 1.13),
        (.335, 1.175), (.342, 1.221), (.336, 1.245), (.338, 1.263), (.355, 1.272),
        (.391, 1.284), (.40, 1.292), (.401, 1.3), (.396, 1.305), (.362, 1.298),
        (.331, 1.286), (.321, 1.268), (.319, 1.222), (.297, 1.164), (.252, 1.118),
        (.198, 1.075), (.091, 1.064)]
    cup.lathe("bronze", (0, 0, 0), shell, 168, caps=True)
    for h, r, wire in [(.766, .216, .0033), (.802, .18, .0032), (.959, .098, .0047),
                       (1.224, .342, .004), (1.248, .337, .004), (1.295, .399, .0044)]:
        cup.ring("gold", (0, 0, h), r, wire, 154)
    # Match each turn of the cup so the cast petal relief returns into the metal.
    for count, bottom, top, relief in [(24, 1.005, 1.211, .021), (18, .803, .918, .011)]:
        heights = {bottom+(top-bottom)*j/16 for j in range(17)}
        heights.update(h for _,h in shell if bottom < h < top)
        outline = []
        for h in sorted(heights):
            f = (h-bottom)/(top-bottom)
            radius = next(r0+(r1-r0)*(h-z0)/(z1-z0)
                          for (r0,z0), (r1,z1) in zip(shell, shell[1:]) if z0 <= h <= z1)
            outline.append((radius, h, .016+.95*sin(pi*f)**.64, relief*(1.27-.59*f)))
        for i in range(count):
            rows = []
            for base_r, h, width, peak in outline:
                row = []
                for k in range(17):
                    a = (i+.5+(k-8)*.062*width)*tau/count
                    rise = peak*sin(k*pi/16)**.70
                    if k == 8:
                        rise += .0021
                    elif k in (2,14):
                        rise -= .0012
                    depth = base_r-.0011 + rise*width
                    row.append((depth*cos(a), depth*sin(a), h))
                rows.append(cup.row(row))
            for previous, current in zip(rows, rows[1:]):
                cup.join("bronze", previous, current, close=False)
    for i in range(72):
        a = tau*i/72
        cup.ball("gold", (.34*cos(a), .34*sin(a), 1.236), .0062, 10, 5)
    cup.finish(collection, mats, "铜胎 · 莲瓣与鎏金线")
    _ash_bed(collection, mats)
    plume = _Surface()
    plume.box("smoke", (.295, 0, 2.341), (1.31, .96, 2.166))
    smoke = plume.finish(collection, {"smoke": _smoke()}, "余烟 · 随风")
    smoke.display_type = 'WIRE'
    return collection


def _upright(frame, x, y, height, radius, collars):
    frame.lathe("wood", (x, y, 0), [(radius*1.1, 0), (radius*.79, height)], 12, caps=True)
    frame.lathe("dark", (x, y, 0), [(radius*1.23, .049), (radius*1.195, .31)], 12, caps=True)
    for z in collars:
        # Wind several lengths of coarse binding around each timber junction.
        r = radius*(1.16-.31*z/height)
        points = [(x+r*cos(.522*i), y+r*sin(.522*i), z+radius*(i/27-.85)) for i in range(49)]
        frame.tube("rope", points, radius*.135, 5)
    frame.lathe("red", (x, y, height), [(radius*.9, -radius*2), (radius*.95, radius*.45)],
                10, caps=True)
    frame.ring("gold", (x, y, height), radius*.932, radius*.085, 12)


def _small_lamp(frame, point, radius, skin):
    x, y, z = point
    profile = [(.44, -1.1), (.87, -.72), (1, -.27), (1, .27), (.87, .72), (.44, 1.1)]
    brightness = .771+.219*sin(11*x+3.1*y+6.8*z)
    frame.firelight[len(frame.verts)] = [brightness*s for s in (.13, .56, 1, .88, .35, .08) for _ in range(8)]
    frame.lathe(skin, point, [(radius*r, radius*h) for r, h in profile], 8, smooth=False)
    for i in range(4):
        a = i*pi/2
        line = [(x+radius*r*cos(a), y+radius*r*sin(a), z+radius*h) for r, h in profile]
        frame.tube("red", line, radius*.04, 4, caps=False)
    for dz in (-1.1, 1.1):
        frame.lathe("dark", (x, y, z+dz*radius), [(.54*radius, -.084*radius), (.54*radius, .084*radius)],
                    8, caps=True)
    frame.tube("ochre", [(x, y, z-1.15*radius), (x+.17*radius, y, z-1.83*radius)],
               (.061*radius, .124*radius), 5)


def _light_line(frame, left, right, count, sag, radius, seed):
    rng = Random(seed)
    path = []
    for i in range(count+2):
        u = i/(count+1)
        x, y, z = (a+u*(b-a) for a, b in zip(left, right))
        z -= 4*sag*u*(1-u)
        path.append((x, y, z))
        if i in (0, count+1):
            continue
        r = radius*rng.uniform(.89, 1.09)
        drop = rng.uniform(.91, 1.52)*r
        frame.tube("rope", [(x, y, z), (x, y, z-drop)], .009, 4)
        skin = rng.choice(["silk", "ochre", "orange", "orange", "honey", "silk", "ochre"])
        _small_lamp(frame, (x, y, z-drop-1.1*r), r, skin)
    frame.tube("rope", path, .017, 6)


def _swag(folds, start, end, sag, color):
    x, y, h = start
    dx, dy, dz = (a-b for a, b in zip(end, start))
    length = sqrt(dx*dx + dy*dy)
    nx, ny = dy/length, -dx/length
    depth = min(1., .276*length)

    def cut(u, v):
        bow = sin(pi*u)
        pulse = 7*u + 2*v + x
        width = .035+.176*bow*length**.44
        billow = (.06*sin(3*pi*v+.4*sin(16*u))+.048*sin(5*u))*bow*depth
        point = (x+dx*u+nx*billow, y+dy*u+ny*billow,
                 h+dz*u-sag*bow+.009*sin(17*u)+width*(.5-v))
        return point, (.046*nx*bow*depth, .046*ny*bow*depth, .015*bow), pulse

    folds.weave(cut, lambda u, v: "border" if min(v, 1-v)<.085 else color, 36, 12)


def _knot(mats):
    """One 2.64 m span. Place its origin at the centre of the top handrail."""
    group = bpy.data.collections.new("彩结｜缠枝帛花与绛罗")
    frame, folds = _Surface(), _Silk()
    # A continuous length tied just inside the posts. The centre hangs by two cords.
    for side in (-1, 1):
        frame.tube("ochre", [(1.32*side, 0, 0), (1.194*side, -.061, -.012),
                             (1.222*side, -.112, -.023), (1.237*side, -.186, -.072)], .029)
        frame.tube("silk", [(side*1.161, .081*cos(tau*i/18), .081*sin(tau*i/18))
                            for i in range(18)], .019, 7, closed=True)
        frame.tube("border", [(.055*side, 0, .054), (.058*side, -.113, .043),
                              (.025*side, -.211, -.218)], .014)
        a, b = (1.228*side, -.207, -.058), (0, -.253, -.215)
        _swag(folds, a, b, .296+.015*side, "silk")
        _swag(folds, (a[0], -.165, -.075), (0, -.196, -.228), .382, "ochre")
        folds.streamer((.033*side, -.239, -.258), (.197*side+.083, -.183, -.544+.057*side),
                       .108, "ochre" if side>0 else "silk", 1.86*side, .07)
    # Wound satin petals, with a raised centre and a small pendant.
    for i in range(9):
        angle = tau*i/9
        loop = []
        for j in range(22):
            t = tau*j/22
            r = .089+.076*cos(t)
            u = .041*sin(t)
            loop.append((r*cos(angle)-u*sin(angle), -.238-.034*cos(t)+.018*sin(t),
                         -.217+r*sin(angle)+u*cos(angle)))
        frame.tube("silk", loop, .026, 6, closed=True)
    frame.ball("gold", (0, -.297, -.217), .042, 10, 6)
    _fringe(frame, 0, -.244, -.363, .188, .026, "ochre", 7, 29)
    frame.finish(group, mats, "缠花 · 金心")
    folds.fly(group, mats, "栏前彩帛", 1.24, 1.16)
    return group


def _canopy(frame, folds, cx, rx, ry, height, rise, cloth):
    """A hip of stretched silk over a real ridge pole, rafters and a scalloped hem."""
    peak = height + rise
    frame.tube("wood", [(cx-rx*.38, 0, peak), (cx+rx*.38, 0, peak)], .062, 9)
    for side in (-1, 1):
        x = cx+side*rx*.335
        frame.tube("wood", [(x, 0, height-.15), (x, 0, peak+.26)], .059, 10)
        frame.ball("gold", (x, 0, peak+.282), .094, 12, 6, .133)
        frame.tube("timber", [(x, .88*-ry, height-.087), (x, .88*ry, height-.087)], .076, 10)
    row = [(cx-rx, -ry), (cx+rx, -ry), (cx+rx, ry), (cx-rx, ry)]
    for k in range(4):
        left = row[k]
        right = row[(k+1)%4]
        dx, dy = right[0]-left[0], right[1]-left[1]

        def canopy_point(u, v):
            strength = 1.-v
            x, y = left[0]+u*dx, left[1]+u*dy
            crease = .016*sin(pi*u)*sin(22*pi*u+.5*v)*strength
            h = height + rise*v**1.64 + .194*(2*u-1)**2*strength**1.54
            return (cx+(x-cx)*(1-v*.665), y*strength, h+crease)

        surface = []
        for j in range(17):
            v = .998*j/16
            surface.append(frame.row(canopy_point(i/48, v) for i in range(49)))
        for j, (a, b) in enumerate(zip(surface, surface[1:])):
            frame.join("border" if j in (0, 2) else cloth, a, b, close=False)
        for u in (0, 1/3, 2/3):
            beam = [canopy_point(u, j/12) for j in range(13)]
            frame.tube("border" if u == 0 else cloth, beam, .031 if u == 0 else .013, 6)
        eave = [canopy_point(i/16, 0) for i in range(17)]
        frame.tube("red", eave, .056, 8)

        def valance(u, v):
            x, y, z = canopy_point(u, 0)
            a = sin(23*pi*u)
            p = (x+.016*dy*a, y-.016*dx*a, z-.041-(.347-.022*cos(13*pi*u))*v)
            weight = sin(pi*u)*v
            return p, (.011*dy*weight, -.011*dx*weight, .031*weight), 13*u+.9*v+k

        folds.weave(valance, lambda u, v: "border" if v>.83 else "turq", 69, 6)
        frame.ball("gold", (left[0], left[1], height+.2), .074, 10, 4)


def _stage(mats, assets):
    """A flanking lantern frame with an empty musicians' platform."""
    group = bpy.data.collections.new("御街｜绞缚彩棚 · 乐架")
    frame, deck, folds = _Surface(), _Surface(), _Silk()
    columns = (-5.37, -2.02, 2.02, 5.37)
    # Real joists, split boards and three low steps. Leave room around the centre.
    for i in range(15):
        x = (i-7)*.764
        deck.box("wood", (x, 0, .391), (.166, 3.56, .204))
        for y in (-1.46, 0, 1.46):
            deck.box("wood", (x, y, .145), (.17, .22, .29))
    for i in range(16):
        deck.box("timber", (0, (i-7.5)*.226, .531), (11.06, .221, .08))
    for y in (-1.734, 1.734):
        deck.box("red", (0, y, .294), (11.135, .175, .383))
        deck.box("gold", (0, y*1.052, .434), (11.16, .019, .025))
    for i in range(3):
        y, z = -2.336+.22*i, .143*(i+1)
        deck.box("timber", (0, y, z/2), (2.66, .218, z))
        deck.box("wood", (0, y-.102, z-.019), (2.72, .07, .039))
    for x in columns:
        high = abs(x) < 3
        height = 7.82 if high else 6.163
        for y in (-1.59, 1.59):
            collars = [.803, 4.241, 5.991]
            if high:
                collars.append(7.57)
            _upright(frame, x, y, height, .129, collars)
            for z in [1.10, 1.245, 3.94, 4.538]:
                frame.ring("red", (x, y, z), .137 if z<2 else .128, .026, 12)
            frame.tube("wood", [(x, y, height-1.74), (x, 0, height-.17)], .061)
        for z in (.86, 4.205, height-.135):
            reach = 1.736 if z > 5 else 2.113
            frame.tube("timber", [(x, -reach, z), (x, reach, z)], .09, 9)
    for y in (-1.59, 1.59):
        frame.tube("timber", [(-5.72, y, 4.214), (5.72, y, 4.214)], .104, 10)
        for side in (-1, 1):
            frame.tube("timber", [(side*1.905, y, 6.034), (side*5.521, y, 6.034)], .104, 10)
        frame.tube("timber", [(-2.382, y, 7.644), (2.382, y, 7.644)], .112, 10)
        for a, b in zip(columns, columns[1:]):
            for x in (a, b):
                frame.tube("wood", [(x, y, 3.404), (x*.63+.185*(a+b), y, 4.19)], .073, 8)
    for side in (-1, 1):
        x = 5.37*side
        for y in (-1.59, 1.59):
            frame.tube("timber", [(x, y, .664), (x, -y, 4.136)], .057)
            frame.tube("wood", [(x, y, 4.221), (x+side*.499, y*1.31, .02)], .058)
            frame.tube("rope", [(x, y, 5.97), (x+side*.515, y*1.313, .236)], .017)
            frame.tube("wood", [(x+side*.515, y*1.313, .001), (x+side*.539, y*1.322, .472)], .063)
        _canopy(frame, folds, 3.757*side, 1.804, 1.96, 6.092, 1.025,
                 "silk" if side < 0 else "ochre")
        _light_line(frame, (x, -1.59, 5.94), (x, 1.59, 5.94), 6, .37, .159, 11+side)
        _swag(folds, (x, -1.69, 4.14), (x, 1.69, 4.14), .575, "ochre")
        frame.tube("wood", [(x, 1.58, .77), (side*2.03, 1.58, 4.116)], .068)
        _instance(group, assets["drape"], (3.704*side, 1.409, 4.232), .708)
        _instance(group, assets["lamp" if side > 0 else "silk"], (3.743*side, -1.59, 4.211), 1.04)
        for i in range(2):
            a = (2.766+i*1.885)*side
            _instance(group, assets["silk" if i == 1 else "dim"], (a, -1.59, 4.211), .788)
        # The tall centre hangs above the two smaller frames.
        _light_line(frame, (side*5.34, -1.59, 5.95), (side*2.056, -1.59, 5.95),
                    6, .449, .162, 36+side)
        _light_line(frame, (side*5.34, 1.59, 5.95), (side*2.056, 1.59, 5.95),
                    6, .52, .162, 56+side)
        _light_line(frame, (side*2.01, -1.59, 7.65), (side*2.01, 1.59, 7.65),
                    5, .41, .172, 166+side)
        _swag(folds, (side*5.38, -1.987, 4.254), (side*2.02, -1.987, 4.254), .563, "silk")
        _swag(folds, (side*5.38, -1.726, 1.167), (side*2.02, -1.726, 1.167), .38, "turq")
        for x in (2.022*side, 5.363*side):
            for j in range(2):
                edge = 1-2*j
                folds.streamer((x+.064*edge, -1.796, 4.171),
                               (.244*edge+.078, -.25, -1.756+.236*j), .174,
                               "silk" if j else "ochre", x+.98*j, .114)
            # Loop knots at the four gathering points.
            for i in range(8):
                a = tau*i/8
                path = []
                for j in range(18):
                    t = tau*j/18
                    r = .119+.101*cos(t)
                    lateral = .064*sin(t)
                    path.append((x+r*cos(a)-lateral*sin(a), -1.87-.06*cos(t),
                                 4.178+r*sin(a)+lateral*cos(a)))
                frame.tube("silk", path, .036, 6, closed=True)
            frame.ball("gold", (x, -1.956, 4.178), .066, 10, 6)
        folds.streamer((2.01*side, -1.676, 7.606),
                       (.35*side, -.21, -2.532), .25, "ochre", side, .157)
    _canopy(frame, folds, 0, 2.296, 2.203, 7.772, 1.437, "silk")
    _swag(folds, (-2.061, -1.722, 7.683), (2.061, -1.722, 7.683), .604, "turq")
    _swag(folds, (-2.061, -1.984, 4.248), (2.061, -1.984, 4.248), .504, "ochre")
    frame.tube("timber", [(-2.079, -.313, 7.646), (2.079, -.313, 7.646)], .094, 12)
    for x in (-5.19, -2.26, -1.874, 1.874, 2.26, 5.19):
        frame.tube("rope", [(x, 1.368, 4.12), (x, 1.56, 4.302), (x, 1.709, 4.228)], .016)
    _instance(group, assets["ball"], (0, -.313, 7.597), .633)
    _instance(group, assets["drape"], (0, 1.369, 4.182), .835)
    for side in (-1, 1):
        frame.tube("rope", [(1.38*side, -1.59, 6.031), (1.38*side, -1.59, 7.619)], .011)
        _instance(group, assets["dim"], (1.38*side, -1.59, 6.032), .943)
        _instance(group, assets["silk"], (1.423*side, -1.59, 4.136), .809)
    # Rear ladder and rope coil from the lamplighter.
    for x in (3.68, 4.15):
        frame.tube("wood", [(x, .164, .573), (x, 1.558, 4.471)], .049, 9)
    for i in range(11):
        y, h = .244+.12*i, .794+.336*i
        frame.tube("timber", [(3.601, y, h), (4.235, y, h)], .029, 7)
    coil = []
    for i in range(117):
        r, a = .147+.00147*i, .31*i
        coil.append((3.273+r*cos(a), -.383+r*sin(a), .593))
    frame.tube("rope", coil+[(3.693, -.626, .598), (4.101, -.57, .592)], .013, 6)
    # A red performance drum remains on its scaffold after the musicians have left.
    for x in (-4.026, -2.834):
        for sy in (-.603, .603):
            frame.tube("wood", [(x, sy, .574), (x, -.037, 1.526)], .037, 8)
        frame.tube("gold", [(x, -.321, 1.456), (x, .225, 1.456)], .042)
    drum = _Surface()
    drum.lathe("red", (0, 0, 0), [(.417, -.38), (.456, -.329), (.507, -.211),
                                   (.539, 0), (.507, .211), (.456, .329), (.417, .38)], 32)
    for side in (-1, 1):
        drum.ring("dark", (0, 0, side*.376), .424, .019, 32)
        drum.lathe("rope", (0, 0, side*.379), [(.428, -.005), (.428, .005)], 32, caps=True)
        for i in range(30):
            a = tau*i/30
            drum.ball("gold", (.446*cos(a), .446*sin(a), side*.35), .014, 6, 3)
        drum.tube("bronze", [(side*.47, 0, 0), (side*.637, 0, 0)], .037)
    drum_obj = drum.finish(group, mats, "乐棚 · 髹漆鼓")
    drum_obj.location = (-3.43, -.072, 1.48)
    drum_obj.rotation_euler.x = pi/2
    deck.finish(group, mats, "乐棚 · 铺板与登阶")
    frame.finish(group, mats, "乐棚 · 缚木、彩架、灯络")
    folds.fly(group, mats, "乐棚 · 悬彩与长帛", 3.194, .9)
    return group


def _lantern_dragon(frame, side):
    """The Qing-mu covering and bound lamps of the two grass dragons."""
    path = []
    radii = []
    for i in range(85):
        t = i/84
        a = t*5.7*pi-.321
        x, y = side*(5.46+10.42*t), -3.027-.119*cos(a)
        z = 11.45-4.591*t+.877*sin(a)
        r = .423*(1-t**2.8)+.041
        path.append((x, y, z))
        radii.append(r)
        if i%3 == 0:
            _small_lamp(frame, (x, y-.047, z+r+.131), .104, "honey" if i%9 else "orange")
            frame.tube("rope", [(x, y, z), (x, y, z+r+.142)], .023, 5)
        if i%7 == 0:
            frame.tube("timber", [(x, y, z), (x, -2.39, z)], .051, 8)
    frame.tube("turq", path, radii, 14)
    frame.tube("wood", [(x, -2.39, z) for x, y, z in path], .047, 6)
    frame.tube("border", [(x, y-.016, z-r) for (x, y, z), r in zip(path, radii)], .056, 6)
    # Small, overlapping scallops under a narrow line of gold-foil binding.
    for i in range(1, len(path)-2):
        c = Vector(path[i])
        along = (Vector(path[i+1])-Vector(path[i-1])).normalized()
        up = Vector((-along.z*side, 0, along.x*side)).normalized()
        front = along.cross(up)*side
        r = radii[i]
        if i < 73:
            for k in range(10):
                seam = []
                for j in range(7):
                    angle = tau*(k+.5*(i%2)+j/6)/10
                    depth = up*cos(angle)+front*sin(angle)
                    seam.append(c+depth*r*1.014+along*r*(.246*sin(pi*j/6)-.081))
                frame.tube("bronze" if i%4 else "border", seam, .019*r, 4, caps=False)
        if i%5 != 1:
            continue
        frame.tube("gold", [c+(up*cos(tau*j/16)+front*sin(tau*j/16))*r*1.02
                            for j in range(16)], .016, 5, closed=True)
        a = c+up*radii[i]*.77
        frame.tube("silk", [a, a+up*.247+along*.112, a+up*.331+along*.202], (.105, .048, .005), 6)

    def point(x, z, y=0):
        return (side*(5.45+x), -3.032+y, 11.235+z)

    frame.ball("turq", point(-.16, .21), .632, 15, 8, .573)
    frame.tube("turq", [point(-.05, .27), point(-.715, .063), point(-1.208, .116)],
               (.457, .257, .247), 12)
    frame.tube("silk", [point(-.08, -.041), point(-.77, -.202), point(-1.124, -.181)],
               (.313, .201, .175), 10)
    frame.tube("turq", [point(-.21, -.152), point(-.768, -.415), point(-1.139, -.391)],
               (.214, .136, .106), 9)
    for sign in (-1, 1):
        y = sign*.45
        frame.ball("gold", point(-.509, .354, y), .219, 12, 6)
        frame.ball("dark", point(-.562, .369, y*1.265), .123, 10, 5)
        frame.ball("ember", point(-.611, .401, y*1.46), .038, 7, 4)
        frame.ball("gold", point(-1.197, .225, y*.461), .082, 8, 4)
        frame.tube("gold", [point(-.785, .406, y), point(-.521, .62, y*1.19), point(-.14, .573, y)],
                   (.031, .089, .037), 7)
        frame.tube("wood", [point(-.16, .66, y*.5), point(.032, 1.148, y*.81),
                            point(.366, 1.305, y), point(.441, 1.546, y)],
                   (.134, .094, .048, .014), 8)
        frame.tube("gold", [point(.063, 1.107, y*.839), point(-.031, 1.343, y*.9),
                            point(.012, 1.568, y*.922)], (.081, .047, .013), 7)
        for i in range(4):
            frame.tube("ochre", [point(-1.045+i*.181, -.28, y*.419),
                                 point(-1.068+i*.181, -.124, y*.422)], (.033, .003), 6)
    for i in range(6):
        frame.tube("silk", [point(.099, .634-.119*i, -.32),
                            point(.49, .836-.168*i, -.443), point(.96+.14*sin(i), .81-.15*i, -.36)],
                   (.116, .13, .015), 7)
    for i in range(7):
        line = [point(-1.117+.063*i+(.163+.021*i)*t+.131*sin(5*t+.14*i),
                      -.422-(.918+.16*sin(2*i))*t, (i-3)*.053-.103*t)
                for t in (0, .28, .51, .72, .92)]
        frame.tube("border", line, (.034, .031, .027, .019, .008), 5)
    for sign in (-1, 1):
        whisker = [point(-1.29-.83*t, .099+sign*(.164+.24*sin(4.63*t)), -.17-.333*t)
                   for t in (i/26 for i in range(27))]
        frame.tube("gold", whisker, .024, 6)


def _mountain(mats, assets):
    """A separate three-opening structure. Rotate by π to face the Xuande Gate."""
    group = bpy.data.collections.new("御街｜鳌山 · 三门戏龙")
    frame, folds = _Surface(), _Silk()
    posts = [(-16.29, 7.87), (-13.62, 9.78), (-7.54, 12.876), (-4.16, 14.53),
             (4.16, 14.53), (7.54, 12.876), (13.62, 9.78), (16.29, 7.87)]
    for x, h in posts:
        for y in (-2.42, 2.42):
            collars = (.41, 5.382, 6.013, h-.233)
            _upright(frame, x, y, h, .19, collars)
        for z in (.19, 3.23, 5.852, h-.186):
            frame.tube("timber", [(x, -2.794, z), (x, 2.794, z)], .124, 9)
        for sign in (-1, 1):
            frame.tube("timber", [(x, sign*2.42, .362), (x, -sign*2.42, 5.871)], .112, 8)
            frame.tube("timber", [(x, sign*2.42, 5.873), (x, -sign*2.42, h-.205)], .098, 8)
            frame.tube("wood", [(x, sign*2.42, 5.727), (x, sign*3.475, .049)], .092, 8)
        for side in (-1, 1):
            folds.streamer((x, -2.657, 5.711), (.323*side, -.232, -3.617-.37*side),
                           .268, "silk" if side < 0 else "ochre", .55*x+side)
    for k, ((a, ha), (b, hb)) in enumerate(zip(posts, posts[1:])):
        span = b-a
        if k != 3:
            # Each cloth panel hangs behind its own row of timber and lamps.
            def screen(u, v):
                edge = sin(pi*u)
                crown = ha-.275+(hb-ha)*u-.14*edge
                bottom = 6.174 + .753*edge**1.82 + .157*sin(4*pi*u)
                crease = .079*sin(round(span)*tau*u+1.34*v)
                x = a+u*span
                y = -2.046+crease+.097*v*sin(13*u)
                return (x, y, crown+(bottom-crown)*v), (.014*v, .088*v*edge, .043*v), 8*u+4*v+a

            def hem(u, v):
                if v > .961 or .823 < v < .857 or u < .024 or u>.976:
                    return "border"
                return "silk" if v>.857 else "turq"
            folds.weave(screen, hem, 66, 28)
        if span < 4:
            for y in (-2.42, 2.42):
                for z in (.457, 2.91, 4.05):
                    frame.tube("wood", [(a, y, z), (b, y, z)], .092, 8)
                for left, right in ((a, b), (b, a)):
                    frame.tube("wood", [(left, y, .561), (right, y, 5.734)], .091, 8)
            frame.tube("wood", [(a, -2.39, .431), (b, 2.39, .431)], .11)
            for j in range(3):
                _light_line(frame, (a, -2.61, 2.83+1.377*j), (b, -2.61, 2.83+1.377*j),
                            4, .313, .195, k*21+j)
        else:
            _instance(group, assets["drape"], ((a+b)*.5, -2.342, 5.673), span/4.8)
            for x in (a+.629, b-.629):
                _instance(group, assets["lamp" if x < 0 else "silk"], (x, -3.137, 5.517), 1.6)
                frame.tube("red", [(x, -2.436, 5.517), (x, -3.37, 5.517)], .079)
        for y in (-2.42, 2.42):
            frame.tube("red", [(a-.207, y, 5.636), (b+.207, y, 5.636)], .172, 10)
            frame.tube("gold", [(a-.15, y, 6.04), (b+.15, y, 6.04)], .096, 10)
            frame.tube("wood", [(a, y, ha-.199), (b, y, hb-.199)], .131, 10)
            for level in (.28, .59, .86):
                if k == 3 and y < 0 and level > .28:
                    continue
                za, zb = (5.72+(h-5.92)*level for h in (ha, hb))
                frame.tube("timber", [(a, y, za), (b, y, zb)], .088)
                _light_line(frame, (a, y-.049, za), (b, y-.049, zb),
                            round(span*1.72), .076*span, .173, 181+int(39*level)+k)
            if k != 3:
                frame.tube("wood", [(a, y, 5.791), (b, y, hb-.227)], .084)
                frame.tube("wood", [(b, y, 5.791), (a, y, ha-.227)], .084)
        _swag(folds, (a, -2.643, 6.042), (b, -2.643, 6.042), .11*span,
              "ochre" if span > 4 else "silk")
        if k != 3:
            _swag(folds, (a, -2.659, ha-.157), (b, -2.659, hb-.157), .41, "turq")
            _light_line(frame, (a, -2.42, ha-.177), (b, -2.42, hb-.177),
                        round(span*2.41), .056*span, .127, 72+k)
    for side in (-1, 1):
        _lantern_dragon(frame, side)
        for i in (1, 2, 3):
            x, height = posts[3+i] if side > 0 else posts[4-i]
            _light_line(frame, (x, -2.42, height-.211), (x, 2.42, height-.211),
                        8, .302, .139, 67+i)
    _canopy(frame, folds, 0, 4.589, 3.012, 14.487, 2.739, "silk")
    frame.tube("timber", [(-4.19, 0, 14.25), (4.19, 0, 14.25)], .145, 10)
    _instance(group, assets["ball"], (0, 0, 14.19), .918)
    _swag(folds, (-4.17, -2.579, 14.266), (4.17, -2.579, 14.266), .921, "ochre")
    frame.finish(group, mats, "鳌山 · 竹木、灯列与青幕戏龙")
    folds.fly(group, mats, "鳌山 · 绞彩缠帛", 4.767, .843)
    return group


def build():
    mats = _palette()
    assets = {
        "lamp": _lantern(mats, "warm", .4),
        "dim": _lantern(mats, "dusk", 4.0),
        "silk": _lantern(mats, "cool", 1.8),
        "ball": _great_ball(mats),
        "drape": _drape(mats),
        "knot": _knot(mats),
        "banner": _banner(mats),
        "incense": _incense(mats),
    }
    assets["stage"] = _stage(mats, assets)
    assets["mountain"] = _mountain(mats, assets)
    for key, source in assets.items():
        source["上元器物"] = key
    return assets


def stagger(scene):
    """Run once after placement. A gust reaches the eastern bays a moment later."""
    fixtures = [o for o in scene.objects if o.instance_collection]
    sets = {o.instance_collection for o in fixtures
            if o.instance_collection.get("上元器物") in ("stage", "mountain")}
    for group in sets:
        fixtures.extend(o for o in group.objects if o.instance_collection)

    variants = {}
    for fixture in fixtures:
        source = fixture.instance_collection
        kind = source.get("上元器物")
        hanging = kind in ("lamp", "dim", "silk", "ball")
        if not hanging and kind not in ("banner", "drape", "knot"):
            continue
        x, y, z = fixture.location
        delay = 4 * (round(.33*x + .27*y + .26*z) % 7)
        if not delay:
            continue
        key = source, delay
        if key not in variants:
            variant = bpy.data.collections.new(f"{source.name} · 风迟 {delay} 帧")
            if hanging:
                frame = next(o for o in source.objects if not o.parent).copy()
                skin = next(o for o in source.objects if o.parent).copy()
                skin.parent = frame
                drivers = frame.animation_data.drivers
            else:
                frame = next(o for o in source.objects if not o.data.shape_keys)
                skin = next(o for o in source.objects if o.data.shape_keys).copy()
                # Shape keys belong to mesh data. Only the moving silk needs a copy.
                skin.data = skin.data.copy()
                drivers = skin.data.shape_keys.animation_data.drivers
            for curve in drivers:
                curve.driver.expression = curve.driver.expression.replace("frame", f"(frame-{delay})")
            variant.objects.link(frame)
            variant.objects.link(skin)
            variants[key] = variant
        fixture.instance_collection = variants[key]
