"""Mesh batches for the timber frame, tiles, ceramic sculpture and iron fittings."""

from math import cos, sin, tau, sqrt

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


PALETTE = {}


def _rgb(value):
    return tuple((int(value[k:k + 2], 16) / 255) ** 2.2 for k in (0, 2, 4)) + (1,)


def _finish(key, name, category, shades, roughness, metallic=0.0):
    """Pigment loss, firing marks and frost are evaluated in metres."""
    material = bpy.data.materials.new("宣德 · " + name)
    PALETTE[key] = material
    material.diffuse_color = _rgb(shades[2])
    material.use_nodes = True
    node_tree = material.node_tree
    add = node_tree.nodes.new
    connect = node_tree.links.new
    surface = node_tree.nodes.get("Principled BSDF")
    surface.location = (667, 150)
    surface.inputs["Metallic"].default_value = metallic
    node_tree.nodes.get("Material Output").location = (975, 110)
    geometry = add("ShaderNodeNewGeometry")
    geometry.location = (-1400, -20)
    position = geometry.outputs["Position"]
    timber = category in {"column", "wood"}
    ceramic = category in {"tile", "dragon"}
    if timber:
        texco = add("ShaderNodeTexCoord")
        texco.location = (-1410, 440)
        grain = add("ShaderNodeVectorMath")
        grain.operation = 'MULTIPLY'
        grain.inputs[1].default_value = ((4.4, 4.4, 0.48) if category == "column"
                                         else (0.64, 3.5, 4.3))
        connect(texco.outputs["Object"], grain.inputs[0])
        grain.location = (-1180, 480)
        position = grain.outputs[0]
    weather = add("ShaderNodeTexNoise")
    weather.location = (-940, 380)
    weather.inputs["Scale"].default_value = 3.1 if timber else 5.5
    weather.inputs["Detail"].default_value = 5.2
    weather.inputs["Roughness"].default_value = 0.73
    weather.inputs["Distortion"].default_value = 0.31 if timber else 0.16
    connect(position, weather.inputs["Vector"])
    pore = add("ShaderNodeTexNoise")
    pore.location = (-955, -30)
    pore.inputs["Scale"].default_value = 34.0 if timber else 117.0
    pore.inputs["Detail"].default_value = 2.5
    pore.inputs["Roughness"].default_value = 0.63
    connect(position, pore.inputs["Vector"])
    mix = add("ShaderNodeMixRGB")
    mix.location = (-678, 390)
    mix.inputs[0].default_value = 0.20
    connect(weather.outputs["Fac"], mix.inputs[1])
    connect(pore.outputs["Fac"], mix.inputs[2])
    mask = mix.outputs[0]
    if ceramic:
        tilt = add("ShaderNodeSeparateXYZ")
        tilt.location = (-1170, -150)
        connect(geometry.outputs["Normal"], tilt.inputs[0])
        slope = add("ShaderNodeMapRange")
        slope.location = (-730, -250)
        slope.inputs["From Min"].default_value = 0.46
        slope.inputs["To Max"].default_value = 0.081 if category == "tile" else 0.061
        connect(tilt.outputs["Z"], slope.inputs["Value"])
        deposit = add("ShaderNodeMath")
        deposit.operation = 'ADD'
        deposit.location = (-435, 315)
        connect(mask, deposit.inputs[0])
        connect(slope.outputs[0], deposit.inputs[1])
        mask = deposit.outputs[0]
    color = add("ShaderNodeValToRGB")
    color.location = (-164, 355)
    ramp = color.color_ramp
    ramp.elements.remove(ramp.elements[1])
    ramp.elements[0].position = 0.25
    ramp.elements[0].color = _rgb(shades[0])
    stops = (0.355, 0.515, 0.665, 0.701) if ceramic else (0.37, 0.49, 0.628, 0.711)
    for stop, shade in zip(stops, shades[1:]):
        ramp.elements.new(stop).color = _rgb(shade)
    if timber or ceramic:
        # The dry clay or timber core, a pale chip edge and a narrow dark glaze line.
        flake = .339 if ceramic else .356
        ramp.elements.new(flake-.012).color = _rgb(shades[0])
        ramp.elements.new(flake).color = _rgb("85613c" if ceramic else "906748")
        ramp.elements.new(flake+.004).color = _rgb("32291f" if ceramic else "412b1d")
    if category == "metal":
        ramp.elements.new(.344).color = _rgb(shades[0])
    connect(mask, color.inputs[0])
    if timber or category in {"dragon", "metal"}:
        cavity = add("ShaderNodeAttribute")
        cavity.attribute_name = "檐下积尘"
        cavity.location = (161, 488)
        tone = add("ShaderNodeMixRGB")
        tone.location = (405, 392)
        tone.blend_type = 'MULTIPLY'
        tone.inputs[2].default_value = (.223,.189,.147,1)
        connect(cavity.outputs["Fac"], tone.inputs[0])
        connect(color.outputs[0], tone.inputs[1])
        connect(tone.outputs[0], surface.inputs["Base Color"])
    else:
        connect(color.outputs[0], surface.inputs["Base Color"])
    variation = add("ShaderNodeMapRange")
    variation.location = (-145, 40)
    variation.inputs["From Min"].default_value = 0.26
    variation.inputs["From Max"].default_value = 0.73
    variation.inputs["To Min"].default_value = roughness - 0.12
    variation.inputs["To Max"].default_value = roughness + 0.17
    connect(mask, variation.inputs["Value"])
    connect(variation.outputs[0], surface.inputs["Roughness"])
    bump = add("ShaderNodeBump")
    bump.location = (-115, -235)
    bump.inputs["Strength"].default_value = 0.37 if category != "paper" else 0.09
    bump.inputs["Distance"].default_value = 0.0027 if timber else 0.0032
    connect(pore.outputs["Fac"], bump.inputs["Height"])
    normal = bump.outputs["Normal"]
    if category == "dragon":
        craze = add("ShaderNodeTexVoronoi")
        craze.location = (-957, -585)
        craze.feature = "DISTANCE_TO_EDGE"
        craze.inputs["Scale"].default_value = 32.0
        connect(position, craze.inputs["Vector"])
        fissure = add("ShaderNodeMapRange")
        fissure.location = (-698, -580)
        fissure.inputs["From Max"].default_value = 0.022
        connect(craze.outputs["Distance"], fissure.inputs["Value"])
        emboss = add("ShaderNodeBump")
        emboss.location = (111, -311)
        emboss.inputs["Strength"].default_value = 0.14
        emboss.inputs["Distance"].default_value = 0.001
        connect(normal, emboss.inputs["Normal"])
        connect(fissure.outputs[0], emboss.inputs["Height"])
        normal = emboss.outputs["Normal"]
        surface.inputs["Coat Weight"].default_value = 0.19
        surface.inputs["Coat Roughness"].default_value = 0.31
    connect(normal, surface.inputs["Normal"])
    if category == "paper":
        connect(color.outputs[0], surface.inputs["Emission Color"])
        surface.inputs["Emission Strength"].default_value = 0.22


def pigments():
    _finish("pillar", "朱髹梭柱", "column",
            ("75513b", "68211a", "9c3323", "b14831", "81543d"), 0.44)
    _finish("red", "土朱地", "wood",
            ("896149", "632322", "902f21", "a9482a", "73503a"), 0.52)
    _finish("cinnabar", "丹砂", "wood",
            ("826042", "932f1b", "be4a31", "ce6540", "956e45"), 0.49)
    _finish("brown", "熟桐油", "wood",
            ("633f30", "341c17", "532923", "693c29", "7d5638"), 0.56)
    _finish("blue", "大青", "wood",
            ("745034", "162834", "23465a", "38586c", "6e5135"), 0.54)
    _finish("jade", "合绿", "wood",
            ("7b583c", "173930", "336052", "4c7967", "816347"), 0.54)
    _finish("teal", "二绿", "wood",
            ("967852", "3e675b", "669380", "80ab90", "a5825c"), 0.54)
    _finish("line", "压粉线", "wood",
            ("ae8464", "b7a581", "d4c5a5", "e2d0af", "b69667"), 0.61)
    _finish("ocher", "雌黄", "wood",
            ("926443", "a16d36", "c79753", "d2ae72", "a07b49"), 0.55)
    _finish("dark", "乌漆", "wood",
            ("533c29", "201817", "302321", "3e2c22", "563925"), 0.41)
    _finish("window", "纱隔", "paper",
            ("554231", "79603c", "997046", "a5784a", "bb925d"), 0.68)
    _finish("dusk", "背光纱隔", "paper",
            ("19191c", "28252a", "433539", "63473b", "88664d"), 0.68)
    _finish("limestone", "莲华柱础", "stone",
            ("514f44", "736e64", "9c998a", "c0b59d", "e6d8bd"), 0.72)
    _finish("iron", "锻铁", "metal",
            ("825030", "322c27", "4f4b40", "7c6248", "875333"), 0.55, 0.65)
    _finish("bronze", "鎏金铁件", "metal",
            ("42655d", "886839", "b68a44", "d6b06d", "9d7343"), 0.36, 0.74)
    _finish("gilt", "鎏金 · 氧化皮", "metal",
            ("45675b", "57442c", "886739", "be9e65", "a78458"), 0.43, 0.74)
    _finish("rime", "夜霜 · 瓦唇", "stone",
            ("564a39", "6b6b64", "a0aaa9", "cbd0d2", "e4e2d6"), 0.51)
    _finish("tile", "青掍筒瓦", "tile",
            ("584839", "293434", "414d4f", "60686a", "b8bfc1"), 0.48)
    _finish("pale", "青掍 · 浅火", "tile",
            ("594d40", "384647", "4b595b", "6b7474", "c2c9ca"), 0.52)
    _finish("darktile", "青掍 · 深火", "tile",
            ("554739", "232d30", "394346", "536061", "a4adb2"), 0.49)
    _finish("bed", "瓦背油灰", "stone",
            ("373533", "414143", "585858", "676764", "7c7872"), 0.73)
    _finish("white", "白道", "stone",
            ("766853", "897f6e", "a79d88", "c0b8a3", "d0c8b5"), 0.67)
    _finish("ridge", "脊瓦", "tile",
            ("66513b", "20292b", "323e42", "505a5d", "a6b0b2"), 0.49)
    _finish("dragon", "鸱尾 · 青黛釉", "dragon",
            ("895d3a", "223432", "35534c", "567168", "acb8ab"), 0.34)
    _finish("relief", "鸱尾 · 釉凸棱", "dragon",
            ("916b40", "324e45", "60786a", "88937e", "c0c7b9"), 0.39)
    _finish("shadow", "鸱尾 · 釉积", "dragon",
            ("643d24", "172422", "1e3532", "30413c", "65736e"), 0.32)
    _finish("horn", "鸱尾 · 赭釉", "dragon",
            ("80623c", "655842", "968461", "ba9f73", "d5c8a4"), 0.38)


class Mesh:
    """Accumulate parts in one editable mesh with a local material palette."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.materials = {}
        self.indices = []
        self.smooth = []

    def face(self, vertices, material, smooth=False):
        i = self.materials.setdefault(material, len(self.materials))
        self.faces.append(vertices)
        self.indices.append(i)
        self.smooth.append(smooth)

    def polygon(self, points, material):
        k = len(self.verts)
        self.verts.extend(points)
        self.face(tuple(range(k, len(self.verts))), material)

    def loft(self, rings, material, smooth=False, caps=True, closed=True):
        """Each section runs anticlockwise as seen from the end of the extrusion."""
        n = len(rings[0])
        k = len(self.verts)
        if caps:
            self.face(tuple(range(k + n - 1, k - 1, -1)), material)
        self.verts.extend(rings[0])
        for ring in rings[1:]:
            self.verts.extend(ring)
            for j in range(n if closed else n - 1):
                a, b = k + j, k + (j + 1) % n
                self.face((a, b, b + n, a + n), material, smooth)
            k += n
        if caps:
            self.face(tuple(range(k, k + n)), material)

    def box(self, pos, size, material):
        x, y, z = pos
        w, d, h = (v * 0.5 for v in size)
        self.loft([[(x-w, y-d, v), (x+w, y-d, v), (x+w, y+d, v), (x-w, y+d, v)]
                   for v in (z-h, z+h)], material)

    def beam(self, start, end, width, height, material):
        a = Vector(start)
        b = Vector(end)
        direction = (b - a).normalized()
        side = Vector((-direction.y, direction.x, 0)).normalized() * (0.5 * width)
        up = direction.cross(side).normalized() * (0.5 * height)
        self.loft([[p-side-up, p+side-up, p+side+up, p-side+up]
                   for p in (a, b)], material)

    def lathe(self, profile, material, count=20):
        rings = [[(x + r*cos(j*tau/count), y + r*sin(j*tau/count), z)
                  for j in range(count)] for x, y, z, r in profile]
        self.loft(rings, material, True)

    def tube(self, points, radii, material, count=10, smooth=True, caps=True):
        pts = [Vector(p) for p in points]
        if isinstance(radii, (int, float)):
            radii = [radii] * len(points)
        axis = (pts[1] - pts[0]).normalized().orthogonal().normalized()
        circles = [(cos(j*tau/count), sin(j*tau/count)) for j in range(count)]
        rings = []
        for i, (point, radius) in enumerate(zip(pts, radii)):
            tangent = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
            v = tangent.cross(axis).normalized()
            axis = v.cross(tangent)
            rings.append([point + (axis*u + v*w) * radius for u, w in circles])
        self.loft(rings, material, smooth, caps)

    def egg(self, pos, size, material, count=14, rows=8, tilt=0):
        x, y, z = pos
        rx, ry, rz = size
        rings = []
        for i in range(rows+1):
            a = (i / rows - 0.5) * 3.126
            ring = []
            for j in range(count):
                b = tau * j / count
                u, v, w = cos(a)*cos(b)*rx, cos(a)*sin(b)*ry, sin(a)*rz
                ring.append((x + u*cos(tilt) - w*sin(tilt), y + v, z + u*sin(tilt) + w*cos(tilt)))
            rings.append(ring)
        self.loft(rings, material, True)

    def object(self, collection, name, bevel=0, dust=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.verts, [], self.faces)
        for key in self.materials:
            data.materials.append(PALETTE[key])
        data.polygons.foreach_set("material_index", self.indices)
        data.polygons.foreach_set("use_smooth", self.smooth)
        data.update()
        if dust:
            # Evaluate the local unoccluded hemisphere once per linked template.
            # The point attribute travels with each instance and its shadows
            # stay stable between frames, including at glancing angles.
            tree = BVHTree.FromPolygons(self.verts, self.faces)
            directions = []
            for j in range(12):
                r = sqrt((j+.5)/12)
                a = 2.39996323*j
                directions.append((r*cos(a), r*sin(a), sqrt(1-r*r)))
            values = []
            for v in data.vertices:
                n = v.normal
                u = n.orthogonal().normalized()
                w = n.cross(u)
                origin = v.co + n*.0017
                amount = 0
                for a,b,c in directions:
                    hit = tree.ray_cast(origin, u*a+w*b+n*c, dust)[3]
                    if hit is not None:
                        amount += 1-hit/dust
                values.append(min(1, amount/8.4))
            data.attributes.new("檐下积尘", "FLOAT", "POINT").data.foreach_set("value", values)
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
        if bevel:
            edge = obj.modifiers.new("斫棱", "BEVEL")
            edge.width = bevel
            edge.segments = 1
            edge.angle_limit = 0.64
            edge.use_clamp_overlap = False
            edge.harden_normals = True
        return obj


def repeat(obj, collection, location, angle, scale=(1, 1, 1)):
    instance = obj.copy()
    collection.objects.link(instance)
    instance.location = location
    instance.rotation_euler[2] = angle
    instance.scale = scale
    return instance


def blossom(g, pos, right, up, colors, petals):
    """A small painted 团华, built in the plane of the actual member."""
    center = Vector(pos)
    u, v = Vector(right), Vector(up)
    n = u.cross(v).normalized()
    for mat, radius, lift in zip(colors, (1, .77, .36), (0, .012, .024)):
        ring = []
        for i in range(4*petals):
            a = tau*i/(4*petals)
            r = radius * (.836+.164*cos(petals*a)) if radius>.4 else radius
            ring.append(center+(cos(a)*u+sin(a)*v)*r + n*(lift*u.length))
        g.polygon(ring, mat)
