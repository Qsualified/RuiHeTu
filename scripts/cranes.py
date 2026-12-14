"""Red-crowned cranes. Metres, +Y towards the beak, +Z up.

The flock's world-space paths are authored by the cinematography script.
All feather geometry, rigs, material graphs and animation are stored in Blender.
"""

from math import cos, sin, pi, radians, sqrt, exp
from random import Random

import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler


X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
Z = Vector((0, 0, 1))
WHITE = (0.790, 0.801, 0.824)
INK = (0.0120, 0.0114, 0.0150)
QUILL = (0.019, 0.018, 0.024)
SLATE = (0.028, 0.036, 0.039)
RED = (0.52, 0.009, 0.007)
PLUME, HORN, SKIN, EYE, SCUTE, VANE = range(6)


def tint(color, factor):
    return tuple(c * factor for c in color)


def mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def smooth(x):
    u = min(max(x, 0.0), 1.0)
    return u*u*(3 - 2*u)


def crane_materials():
    mats = []
    for label, base, rough, frequency, bump in (
        ("蓬羽与飞羽", WHITE, 0.59, 1430.0, 0.00034),
        ("角质喙", (0.29, 0.26, 0.17), 0.44, 1690.0, 0.00038),
        ("裸冠与眼睑", RED, 0.52, 1110.0, 0.00065),
        ("角膜与虹膜", INK, 0.105, 0.0, 0.0),
        ("跗跖与趾鳞", SLATE, 0.61, 980.0, 0.00066),
    ):
        mat = bpy.data.materials.new("丹顶鹤 · " + label)
        mat.diffuse_color = (*base, 1)
        mats.append(mat)
        nodes = mat.node_tree.nodes
        link = mat.node_tree.links.new
        bsdf = nodes["Principled BSDF"]
        bsdf.location = (180, 220)
        bsdf.inputs["Roughness"].default_value = rough
        nodes["Material Output"].location = (530, 220)
        vertex = nodes.new("ShaderNodeVertexColor")
        vertex.layer_name = "Pattern"
        vertex.location = (-470, 300)
        if len(mats) == EYE + 1:
            link(vertex.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["IOR"].default_value = 1.41
            bsdf.inputs["Coat Weight"].default_value = 0.86
            bsdf.inputs["Coat Roughness"].default_value = 0.07
            continue
        uv = nodes.new("ShaderNodeTexCoord")
        uv.location = (-940, -80)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "2D"
        noise.inputs["Scale"].default_value = frequency
        noise.inputs["Detail"].default_value = 2.0
        noise.location = (-700, -100)
        link(uv.outputs["UV"], noise.inputs["Vector"])
        shade = nodes.new("ShaderNodeMapRange")
        shade.location = (-450, -100)
        shade.inputs["To Min"].default_value = 0.69
        shade.inputs["To Max"].default_value = 1.23
        link(noise.outputs["Fac"], shade.inputs["Value"])
        multiply = nodes.new("ShaderNodeVectorMath")
        multiply.operation = "SCALE"
        multiply.location = (-100, 250)
        link(vertex.outputs["Color"], multiply.inputs[0])
        link(shade.outputs["Result"], multiply.inputs["Scale"])
        link(multiply.outputs["Vector"], bsdf.inputs["Base Color"])
        relief = nodes.new("ShaderNodeBump")
        relief.location = (-90, -90)
        relief.inputs["Strength"].default_value = 0.28
        relief.inputs["Distance"].default_value = bump
        link(noise.outputs["Fac"], relief.inputs["Height"])
        link(relief.outputs["Normal"], bsdf.inputs["Normal"])
        if len(mats) == PLUME + 1:
            bsdf.inputs["IOR"].default_value = 1.38
            bsdf.inputs["Specular IOR Level"].default_value = 0.31
            bsdf.inputs["Subsurface Weight"].default_value = 0.095
            bsdf.inputs["Subsurface Scale"].default_value = 0.0017
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.89, 0.73)
            bsdf.inputs["Sheen Weight"].default_value = 0.16
            bsdf.inputs["Sheen Roughness"].default_value = 0.52
        elif len(mats) == SKIN + 1:
            bsdf.inputs["Subsurface Weight"].default_value = 0.055
            bsdf.inputs["Subsurface Scale"].default_value = 0.0012
        elif len(mats) in (SCUTE+1, HORN+1):
            horn = len(mats) == HORN+1
            scales = nodes.new("ShaderNodeTexVoronoi")
            scales.location = (-700, -470)
            scales.voronoi_dimensions = "2D"
            scales.feature = "DISTANCE_TO_EDGE"
            scales.inputs["Scale"].default_value = 323.0 if horn else 482.0
            scales.inputs["Randomness"].default_value = 0.97 if horn else 0.69
            link(uv.outputs["UV"], scales.inputs["Vector"])
            ridges = nodes.new("ShaderNodeMapRange")
            ridges.location = (-466, -445)
            ridges.interpolation_type = "SMOOTHSTEP"
            ridges.inputs["From Max"].default_value = 0.067 if horn else 0.154
            ridges.inputs["To Min"].default_value = 0.79 if horn else 0.46
            ridges.inputs["To Max"].default_value = 1.04 if horn else 1.13
            link(scales.outputs["Distance"], ridges.inputs[0])
            plates = nodes.new("ShaderNodeMath")
            plates.location = (-238, -341)
            plates.operation = "MULTIPLY"
            link(shade.outputs[0], plates.inputs[0])
            link(ridges.outputs[0], plates.inputs[1])
            link(plates.outputs[0], relief.inputs["Height"])
            link(plates.outputs[0], multiply.inputs["Scale"])
            relief.inputs["Strength"].default_value = 0.37 if horn else 0.61
            bsdf.inputs["Specular IOR Level"].default_value = 0.36
    vane = mats[PLUME].copy()
    vane.name = "丹顶鹤 · 飞羽透光"
    nodes = vane.node_tree.nodes
    link = vane.node_tree.links.new
    bsdf = nodes["Principled BSDF"]
    through = nodes.new("ShaderNodeBsdfTranslucent")
    through.location = (180, -270)
    link(bsdf.inputs["Base Color"].links[0].from_socket, through.inputs["Color"])
    link(bsdf.inputs["Normal"].links[0].from_socket, through.inputs["Normal"])
    blend = nodes.new("ShaderNodeMixShader")
    blend.location = (520, 235)
    blend.inputs[0].default_value = 0.19
    link(bsdf.outputs[0], blend.inputs[1])
    link(through.outputs[0], blend.inputs[2])
    output = nodes["Material Output"]
    output.location = (760, 235)
    link(blend.outputs[0], output.inputs["Surface"])
    mats.append(vane)
    return mats


def sample_curve(controls, subdivisions):
    """Interpolate centre, width and height together at each ring."""
    pts = np.asarray(controls, dtype=float)
    path = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[max(0, i - 1)], pts[i]
        p2, p3 = pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(subdivisions):
            u = j / subdivisions
            path.append(p1 + 0.5*u*((p2-p0) + u*((2*p0-5*p1+4*p2-p3)
                        + u*(3*(p1-p2)+p3-p0))))
    path.append(pts[-1])
    return np.asarray(path).tolist()


class Mesh:
    """Batch plumage into one editable mesh per articulated part."""

    def __init__(self, rng, detail):
        self.rng = rng
        self.detail = detail
        self.verts = []
        self.colors = []
        self.uv = []
        self.faces = []
        self.slots = []
        self.plumes = []

    def vertex(self, position, color, uv):
        idx = len(self.verts)
        self.verts.append(position)
        self.colors.append(color)
        self.uv.append(uv)
        return idx

    def bridge(self, a, b, mat, closed=True):
        for i in range(0 if closed else 1, len(a)):
            self.faces.append((a[i-1], b[i-1], b[i], a[i]))
            self.slots.append(mat)

    def make(self, name, mats):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces, shade_flat=False)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", np.asarray(self.slots, dtype=np.int32))
        pattern = mesh.color_attributes.new(name="Pattern", type="FLOAT_COLOR", domain="POINT")
        rgba = np.ones((len(self.colors), 4), dtype=np.float32)
        rgba[:, :3] = self.colors
        pattern.data.foreach_set("color", rgba.ravel())
        uv = mesh.uv_layers.new(name="Barbs")
        loops = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loops)
        uv.uv.foreach_set("vector", np.asarray(self.uv, dtype=np.float32)[loops].ravel())
        mesh.update()
        return mesh

    def loft(self, controls, color, sides, steps=1, mat=PLUME, axis=X,
             vertical=None, twist=0.0, scale=(0.15, 1.0)):
        """Loft elliptical cross-sections with a transported, twistable frame."""
        path = sample_curve(controls, steps)
        rings = []
        along = 0
        lateral = axis
        for i, p in enumerate(path):
            pos = Vector(p[:3])
            t = i / (len(path) - 1)
            if i:
                along += (pos - Vector(path[i-1][:3])).length
            if vertical is None:
                ahead = Vector(path[min(i+1, len(path)-1)][:3])
                tangent = (ahead - Vector(path[max(0, i-1)][:3])).normalized()
                normal = lateral.cross(tangent).normalized()
                lateral = tangent.cross(normal).normalized()
                angle = twist * smooth((t - 0.28) / 0.67)
                u_axis = cos(angle)*lateral - sin(angle)*normal
                v_axis = sin(angle)*lateral + cos(angle)*normal
            else:
                u_axis, v_axis = axis, vertical
            ring = []
            for j in range(sides):
                angle = 2*pi*j/sides
                point = pos + p[3]*cos(angle)*u_axis + p[4]*sin(angle)*v_axis
                rgb = color(t, angle, point) if callable(color) else color
                uv = (along * scale[0], angle * (0.008 if mat == SCUTE else p[3]) * scale[1])
                ring.append(self.vertex(point, rgb, uv))
            if i:
                self.bridge(rings[-1], ring, mat)
            rings.append(ring)
        return rings

    def blend(self, lower, upper, count):
        """Join two contour lofts with a tangent-continuous strip."""
        n = len(lower[-1])
        start = lower[-1]
        finish = upper[0]
        offset = min(range(n), key=lambda k: sum(
            (self.verts[start[j]]-self.verts[finish[(j+k)%n]]).length_squared
            for j in range(0, n, 3)))
        # Signed distances avoid a hard step where the white nape widens.
        distance = []
        for ring in (start, finish):
            white = [self.colors[p][0] > 0.39 for p in ring]
            edges = [j-0.5 for j in range(n) if white[j] != white[j-1]]
            distance.append([
                (1 if white[j] else -1) *
                min((abs((j-edge+n/2)%n-n/2) for edge in edges), default=n)
                for j in range(n)])
        rings = []
        prior = start
        for step in range(1, count+1):
            u = step/(count+1)
            ring = []
            for j in range(n):
                k = (j+offset)%n
                a, b = self.verts[start[j]], self.verts[finish[k]]
                tangent_a = (a-self.verts[lower[-2][j]]).normalized()
                tangent_b = (self.verts[upper[1][k]]-b).normalized()
                m = (b-a).length * u*(1-u)
                pt = a.lerp(b, smooth(u)) + m*((1-u)*tangent_a-u*tangent_b)
                d = (1-u)*distance[0][j]+u*distance[1][k]
                color = mix(INK, WHITE, smooth(0.5 + d*0.57 + self.rng.uniform(-0.13, 0.13)))
                ring.append(self.vertex(pt, color, (u*0.011, j*0.0048)))
            self.bridge(prior, ring, PLUME)
            rings.append(ring)
            prior = ring
        last = finish[offset:]+finish[:offset]
        self.bridge(prior, last, PLUME)
        return [start, *rings, last]

    def down(self, rings, amount, length, width, lift, direction=-1, start=0, end=1, arc=(0, 1)):
        """Tapered filaments grow along the local contour and break its silhouette."""
        rnd = self.rng.uniform
        count = len(rings[0])
        for _ in range(amount):
            along = rnd(start, end) * (len(rings)-1)
            around = rnd(*arc) * count
            i, j = int(along), int(around)
            a = rings[i][j]
            b = rings[i][(j+1) % count]
            c = rings[i+1][j]
            d = rings[i+1][(j+1) % count]
            pos0 = self.verts[a].lerp(self.verts[b], around-j)
            pos1 = self.verts[c].lerp(self.verts[d], around-j)
            pos = pos0.lerp(pos1, along-i)
            tangent = (pos1 - pos0).normalized()
            normal = tangent.cross(self.verts[b] - self.verts[a]).normalized()
            side = normal.cross(tangent)
            line = direction*tangent + rnd(-0.34, 0.34)*side
            size = length * rnd(0.45, 1.3)
            root = pos - normal*lift*0.16
            across = side * width * rnd(0.35, 0.95)
            tip = pos + size*line + normal*lift*rnd(0.4, 1.35)
            color = tint(self.colors[a], rnd(0.7, 1.35))
            offset = self.rng.random()
            left = self.vertex(root-across, color, (offset, 0))
            center = self.vertex(tip, color, (offset, size))
            right = self.vertex(root+across, color, (offset+width, 0))
            self.faces.append((left, center, right) if direction > 0 else (right, center, left))
            self.slots.append(PLUME)

    def mantle(self, rings, layers, count, width, length, lower, upper, arc=(0, 1)):
        """Overlap the contour feathers along an elliptical loft."""
        rnd = self.rng.uniform
        sectors = len(rings[0])
        for layer in range(layers):
            for k in range(count):
                fraction = (k + 0.5*(layer % 2)+rnd(-0.24, 0.24))/count
                turn = (arc[0] + (arc[1]-arc[0])*fraction)*sectors
                end = lower + (upper-lower)*(layer+rnd(0.06, 0.95))/layers
                start = end + rnd(0.87, 1.14)*length
                centers = []
                normals = []
                curl = rnd(-0.018, 0.018)
                for i in range(4):
                    along = (start+(end-start)*i/3)*(len(rings)-1)
                    around = (turn+sectors*curl*i/3)%sectors
                    a, b = int(along), int(around)
                    p00 = self.verts[rings[a][b]]
                    p01 = self.verts[rings[a][(b+1)%sectors]]
                    p10 = self.verts[rings[a+1][b]]
                    p11 = self.verts[rings[a+1][(b+1)%sectors]]
                    p0 = p00.lerp(p01, around-b)
                    p1 = p10.lerp(p11, around-b)
                    normal = (p1-p0).cross(p01-p00).normalized()
                    offset = (-0.17, -0.055, 0.027, rnd(0.002, 0.078))[i]
                    centers.append(p0.lerp(p1, along-a) + normal*width*offset)
                    normals.append(normal)
                self.feather(centers, normals[0], width*rnd(0.82, 1.22),
                             tint(WHITE, rnd(0.91, 1.04)), tip_normal=normals[-1],
                             fray=4 if self.detail else 0)

    def feather(self, controls, normal, width, color, kind="cover", tip_normal=None,
                shaft=False, fray=0):
        """Cambered, asymmetric vane. UVs follow the two fans of barbs."""
        p0, p1, p2, p3 = map(Vector, controls)
        normal = Vector(normal).normalized()
        tip_normal = Vector(tip_normal).normalized() if tip_normal is not None else normal
        rnd = self.rng.uniform
        primary = kind == "finger"
        drape = kind == "plume"
        cover = kind == "cover"
        steps = (9 if self.detail else 5) if cover else (17 if self.detail else 9)
        bands = (10 if primary else 8) if self.detail and not cover else 4
        end_notch = self.rng.randrange(steps//2, steps)
        notch = self.rng.choice((-1, 1))
        slant = rnd(-0.21, 0.21)
        edge_warp = rnd(0.021, 0.047)
        offset = self.rng.random()
        bend = (offset-0.5)*(0.24 if primary else 0.14)
        dark = color[0] < 0.2
        rows = []
        along = 0
        for i in range(steps+1):
            t = 1 - (1-i/steps)**1.52
            s = 1-t
            center = p0*(s**3) + p1*(3*s*s*t) + p2*(3*s*t*t) + p3*(t**3)
            if i:
                along += (center-prev_center).length
            prev_center = center
            direction = ((p1-p0)*s*s + (p2-p1)*2*s*t + (p3-p2)*t*t).normalized()
            transverse = normal.lerp(tip_normal, t).cross(direction).normalized()
            out = direction.cross(transverse)
            if primary:
                notch_start = 0.41+0.12*offset
                profile = (0.15 + 0.85*smooth(t/0.37)) * (1-0.44*smooth((t-notch_start)/0.29))
                profile *= (1-t**(7+8*offset))**(0.37+0.29*offset)
            elif drape:
                profile = (0.14 + 0.86*smooth(t/0.40)) * (1-t**(3.4+2.9*offset))**0.66
            else:
                profile = (0.2+0.8*smooth(t/0.5)) * (1-t**(5 if cover else 11))**0.39
            radius = width * 0.5 * max(profile, 0.024)
            row = []
            for j in range(bands+1):
                u = j * 2 / bands - 1
                half = radius*u*(1+slant*u)
                if abs(u) == 1:
                    half *= rnd(0.956, 1.024)
                    if i == end_notch and u == notch:
                        half *= rnd(0.58, 0.97)
                camber = (0.114*(1-abs(u)**1.52) + edge_warp*u*sin(6*t+offset))*radius
                point = center + transverse*(half + width*bend*t**4) + out*camber
                if not cover:
                    # Rachis, rounded vane and imperfect tip carry a shared, slight curl.
                    point += direction*(half*slant*1.74*smooth((t-0.75)/0.21))
                    point += out*(width*bend*t**3*(1.35 if drape else 0.67))
                if dark:
                    pigment = tint(color, (0.68+0.42*t)*(1-0.19*abs(u)))
                    wear = 0.128*t**6 + 0.056*abs(u)**6
                    rgb = mix(pigment, (0.111, 0.095, 0.079), wear)
                else:
                    rgb = tint(color, (0.89+0.12*t) * (1-0.083*abs(u)))
                uv = (half*0.14+offset, along - abs(half)*1.68)
                row.append(self.vertex(point, rgb, uv))
            if i:
                self.bridge(rows[-1], row, PLUME if cover else VANE, closed=False)
            rows.append(row)
        if shaft:
            rachis = []
            for i, row in enumerate(rows):
                middle = bands//2
                pt = self.verts[row[middle]]
                right = self.verts[row[middle+1]] - self.verts[row[middle-1]]
                out = normal.lerp(tip_normal, i/steps).normalized()
                radius = width*(0.014 - 0.010*i/steps)
                pt = pt + out*radius*0.42
                half = right.normalized()*radius
                pigment = tint(color, (1.55 if drape else 2.53) if dark else 0.78)
                rail = [self.vertex(pt+half*s, pigment, (0, i*0.001)) for s in (-1, 1)]
                if i:
                    self.bridge(rachis[-1], rail, PLUME, closed=False)
                rachis.append(rail)
        for _ in range(fray):
            i = self.rng.randrange(steps//2, steps)
            j = self.rng.choice((0, bands))
            a, b = self.verts[rows[i][j]], self.verts[rows[i+1][j]]
            pos = a.lerp(b, rnd(0.0, 0.94))
            edge = (b-a).normalized()
            lateral = (a - self.verts[rows[i][bands//2]]).normalized()
            tip = pos + edge*width*rnd(0.05, 0.28) + lateral*width*rnd(0.008, 0.105 if dark else 0.06)
            left = self.vertex(pos-lateral*0.0006, color, (0, 0))
            mid = self.vertex(tip, color, (0.001, 0.005))
            right = self.vertex(pos-lateral*0.0003+edge*0.00095, color, (0.002, 0))
            self.faces.append((left, mid, right))
            self.slots.append(PLUME)
        if self.detail and not cover:
            self.plumes.append((rows[0][0], len(self.verts), rows[0][bands//2],
                                rows[-1][bands//2], kind))


def bill(mesh, lower):
    # y, tomium, half breadth, upper depth, lower depth
    stations = [
        (0.027, -0.0104, 0.0180, 0.0140, 0.0110),
        (0.042, -0.0115, 0.0218, 0.0213, 0.0168),
        (0.057, -0.0118, 0.0201, 0.0225, 0.0157),
        (0.074, -0.0112, 0.0173, 0.0201, 0.0144),
        (0.100, -0.0101, 0.0131, 0.0160, 0.0126),
        (0.136, -0.0086, 0.0098, 0.0125, 0.0103),
        (0.180, -0.0072, 0.0069, 0.0099, 0.0084),
        (0.199, -0.0070, 0.0042, 0.0079, 0.0064),
        (0.208, -0.0072, 0.0022, 0.0051, 0.0038),
        (0.213, -0.0080, 0.0002, 0.0005, 0.0003),
    ]
    path = sample_curve(stations, 8 if mesh.detail else 1)
    count = 48 if mesh.detail else 14
    rings = []
    base = (0.069, 0.078, 0.077)
    tip = (0.333, 0.355, 0.291)
    for i, (y, z0, breadth, top, bottom) in enumerate(path):
        t = (y-0.027)/0.186
        ring = []
        for j in range(count):
            angle = 2*pi*j/count
            side = cos(angle)
            h = -sin(angle) if lower else sin(angle)
            depth = -bottom if lower else top
            # Shallow palate and interlocking tomia. Keep the tongue under the rim.
            surface = max(h, 0)**0.82 + 0.105*min(h, 0)
            z = z0 + depth*(surface-0.021)
            x = breadth * side * (0.986 if lower else 1)
            if not lower:
                groove = ((y-0.084)/0.022)**2 + ((h-0.47)/0.18)**2
                x -= 0.00176*side*exp(-groove)
            color = mix(base, tip, smooth(t))
            color = mix(color, (0.514, 0.486, 0.396), smooth((t-0.78)/0.19))
            lore = 0.131 + 0.023*sin(4*angle+0.79*sin(17*angle))
            color = mix(INK, color, smooth((t-lore)/0.101))
            if h < -0.05:
                color = mix((0.186, 0.045, 0.032), (0.056, 0.038, 0.019), t)
            elif abs(h) < 0.075:
                color = tint(color, 0.28)
            elif not lower and h < 0.73:
                color = tint(color, 0.81+0.21*cos(h*18+sin(t*11)*0.39))
            else:
                color = tint(color, 0.94+0.24*h)
            if mesh.detail:
                chip = sin(38*t+angle*6)+0.68*cos(t*121+angle*4)
                rim = exp(-((h-0.38)/0.24)**2)
                stain = (0.16 if lower else 0.25)*rim*smooth(chip-0.27)
                color = mix(color, (0.40, 0.324, 0.241), stain*(1-t))
                color = tint(color, mesh.rng.uniform(0.71, 1.24))
            pt = Vector((x, y-(0.0022*smooth((t-0.76)/0.24) if lower else 0), z))
            ring.append(mesh.vertex(pt, color, (y*0.111, (z-z0)*1.21+0.0004*sin(84*y))))
        if i:
            mesh.bridge(rings[-1], ring, HORN)
        rings.append(ring)
    if mesh.detail:
        arc = (0.53, 0.97) if lower else (0.03, 0.47)
        mesh.down(rings, 1410, 0.0049, 0.00021, 0.00105, direction=1,
                  start=0.129, end=0.221, arc=arc)
    if lower:
        if mesh.detail:
            mesh.loft([
                (0, 0.032, -0.012, 0.007, 0.003),
                (0, 0.055, -0.011, 0.011, 0.003),
                (0, 0.093, -0.010, 0.007, 0.0017),
                (0, 0.132, -0.009, 0.0004, 0.0003),
            ], (0.29, 0.088, 0.069), 12, 3, SKIN)
        return
    # The nares are narrow slits within a long shallow groove on each side.
    data = np.asarray(path)
    for sign in (-1, 1):
        rings = []
        for radius, color in (
            (0.018, (0.002, 0.0016, 0.0011)),
            (0.69, (0.007, 0.005, 0.004)),
            (0.80, (0.046, 0.036, 0.02)),
            (1.0, (0.24, 0.18, 0.105)),
        ):
            ring = []
            for j in range(18):
                a = 2*pi*j/18
                y = 0.084 + 0.0162*radius*cos(a)
                h = 0.47 + sign*0.091*radius*sin(a)
                z0, width, height = [np.interp(y, data[:, 0], data[:, k]) for k in (1, 2, 3)]
                groove = ((y-0.084)/0.022)**2 + ((h-0.47)/0.18)**2
                x = sign*((width-0.00176*exp(-groove))*sqrt(1-h*h)+0.00032)
                z = z0 + height*(h**0.82-0.021) + 0.00018
                ring.append(mesh.vertex(Vector((x, y, z)), color, (y, z)))
            if rings:
                mesh.bridge(rings[-1], ring, HORN)
            rings.append(ring)


def eyes(mesh, lids):
    closed_positions = []
    for side in (-1, 1):
        center = Vector((side*0.0329, 0.0155, 0.0080))
        normal = Vector((side, 0.18, 0.09)).normalized()
        across = Z.cross(normal).normalized()
        up = normal.cross(across)

        def surface(u, v, height):
            corner = smooth((side*u-0.38)/0.84)
            return (center + normal*(0.00316*(1-u*u-v*v)+height)
                    + across*(0.00825*u*(1+0.09*corner))
                    + up*(0.00693*v*(1-0.15*corner)-0.00022*side*u))

        count = 48 if mesh.detail else 16
        rings = []
        for radius, color in (
            (0.01, (0.001, 0.0013, 0.0015)),
            (0.34, (0.001, 0.0013, 0.0015)),
            (0.38, (0.006, 0.0033, 0.0026)),
            (0.59, (0.024, 0.0091, 0.0055)),
            (0.76, (0.016, 0.007, 0.004)),
            (0.83, (0.0035, 0.0023, 0.0015)),
            (0.97, (0.066, 0.026, 0.008)),
            (1.05, (0.13, 0.052, 0.009)),
            (1.23, (0.041, 0.02, 0.012)),
        ):
            ring = []
            for j in range(count):
                angle = 2*pi*j/count
                u, v = radius*cos(angle), radius*sin(angle)
                pt = surface(u, v, 0.0)
                rgb = tint(color, mesh.rng.uniform(0.66, 1.5))
                ring.append(mesh.vertex(pt, rgb, (u*0.00825, v*0.00697)))
            if rings:
                mesh.bridge(rings[-1], ring, EYE if radius < 1 else SKIN)
            rings.append(ring)
        if mesh.detail:
            prev = []
            for radius, relief, color in (
                (0.89, 0.00136, (0.138, 0.080, 0.024)),
                (1.01, 0.00191, (0.086, 0.053, 0.015)),
                (1.17, 0.00219, (0.041, 0.030, 0.018)),
                (1.35, 0.00213, INK),
                (1.77, 0.00115, INK),
            ):
                row = []
                for i in range(count):
                    a = 2*pi*i/count
                    u, v = radius*cos(a), radius*sin(a)
                    h = relief + 0.0021*max(0.0, radius-1) + 0.00031*sin(4*a)
                    pt = surface(u, v, h)
                    shade = mix(color, face_pattern(pt), smooth((radius-1.12)/0.34))
                    row.append(mesh.vertex(pt, tint(shade, mesh.rng.uniform(0.81, 1.27)), (a*0.008, radius*0.007)))
                if prev:
                    mesh.bridge(prev, row, SKIN)
                prev = row
            for _ in range(340):
                a = mesh.rng.random()*2*pi
                r = mesh.rng.uniform(1.08, 1.39)
                pt = surface(r*cos(a), r*sin(a), 0.0020+0.0023*(r-1))
                comb = -side*across*0.62 + up*sin(a) + across*cos(a)*0.43
                tip = pt + comb*mesh.rng.uniform(0.0011, 0.0027) + normal*0.00029
                width = normal.cross(comb)*mesh.rng.uniform(0.00008, 0.00021)
                color = tint(face_pattern(pt), mesh.rng.uniform(0.63, 1.26))
                row = [mesh.vertex(p, color, (p.y, p.z)) for p in (pt-width, tip, pt+width)]
                mesh.faces.append(tuple(row))
                mesh.slots.append(PLUME)
        if lids is None:
            continue
        for sign in (-1, 1):
            prev = []
            for i in range(25):
                u = sign*(-0.999 + 1.998*i/24)
                half = sqrt(1-u*u)
                row = []
                for j in range(10):
                    f = j/9
                    v = sign*half*(0.876+0.43*f)
                    closure = half*(sign*1.306*f - 0.176*(1-f))
                    thickness = 0.00112 - f*0.00056 - 0.00018*(1-smooth(f/0.11))
                    skin = mix((0.092, 0.064, 0.037), INK, smooth((f-0.10)/0.64))
                    color = mix((0.012, 0.007, 0.006), skin, smooth(f/0.133))
                    pt = surface(u, v, thickness)
                    row.append(lids.vertex(pt, color, (u*0.01, f*0.01)))
                    closed_positions.append(surface(u, closure, thickness))
                if prev:
                    lids.bridge(prev, row, SKIN, closed=False)
                prev = row
    return closed_positions


def cranial_section(u):
    forehead = max(0, u)**2
    z = 0.001 - 0.014*forehead - 0.004*min(0, u)**2
    return z, 0.036*(1-0.22*forehead), 0.043*(1-0.20*forehead)


def face_pattern(p):
    edge = -0.014 + 0.0043*sin(p.y*76+0.35)+0.0008*sin(296*p.y)
    stripe = smooth((p.z-edge)/0.008)*smooth((0.023-p.y-p.z*0.32)/0.010)
    orbit = smooth((((p.y-0.0155)/0.012)**2 + ((p.z-0.008)/0.012)**2 - 0.52)/0.63)
    dark = tint(INK, 1.0+0.83*smooth((p.y-0.006)/0.028))
    return mix(dark, WHITE, stripe*orbit)


def head_parts(mats, detail, blinking):
    rng = Random(112)
    mesh = Mesh(rng, detail)
    # No feather cap: a small patch of textured, bare red skin.
    def crown_pos(angle, r):
        x = cos(angle)*0.0272*r
        y = -0.0006 + sin(angle)*0.036*r
        u = (y+0.004)/0.064
        z, w, h = cranial_section(u)
        return Vector((x, y, z+h*sqrt(1-u*u-(x/w)**2)+0.0016))

    rings = []
    sides = 40 if detail else 20
    for i in range(10):
        r = 0.018 + 0.98*i/9
        ring = []
        for j in range(sides):
            a = 2*pi*j/sides
            pt = crown_pos(a, r*rng.uniform(0.976, 1.025))
            if i == 9:
                pt.z -= 0.0018
            rgb = tint(RED, rng.uniform(0.72, 1.2)*(1-0.68*r**8))
            ring.append(mesh.vertex(pt, rgb, (pt.x, pt.y)))
        if rings:
            mesh.bridge(rings[-1], ring, SKIN)
        rings.append(ring)
    if detail:
        for _ in range(570):
            pt = crown_pos(rng.random()*2*pi, 0.97*sqrt(rng.random()))
            radius = rng.uniform(0.00042, 0.00124)
            color = tint(RED, rng.uniform(0.58, 1.37))
            normal = Vector((pt.x*1.43, pt.y*0.52, pt.z)).normalized()
            tangent = Y.cross(normal).normalized()
            across = normal.cross(tangent)
            prev = []
            for z, r in [(-0.31, 1.0), (0.39, 0.79), (0.69, 0.04)]:
                row = []
                for j in range(6):
                    a = pi*j/3
                    p = pt + radius*(z*normal+r*(cos(a)*tangent+sin(a)*across))
                    row.append(mesh.vertex(p, tint(color, 1-0.24*r), (p.x, p.y)))
                if prev:
                    mesh.bridge(row, prev, SKIN)
                prev = row
    lids = Mesh(rng, detail) if blinking else None
    closed_positions = eyes(mesh, lids)
    bill(mesh, lower=False)
    mandible = Mesh(rng, detail)
    bill(mandible, lower=True)
    pivot = Vector((0, 0.031, -0.011))
    mandible.verts = [pt-pivot for pt in mandible.verts]
    return (
        mesh.make("鹤首 · 裸冠、虹膜与上喙", mats),
        mandible.make("下喙 · 舌", mats),
        pivot,
        lids.make("眼睑", mats) if blinking else None,
        closed_positions,
    )


def chest(mesh, pose, sides):
    # On the standing bird, the throat turns upward at the sternum.
    # Paired breast/back profile points let this bend stay smoothly rounded.
    neck_shift = 0.026 if pose == "turn" else 0
    if pose == "flight":
        sections = [
            (-0.325, -0.043, -0.325, -0.039, 0.005),
            (-0.289, -0.080, -0.286, 0.036, 0.076),
            (-0.199, -0.122, -0.199, 0.091, 0.110),
            (-0.105, -0.139, -0.105, 0.124, 0.124),
            (-0.012, -0.145, -0.012, 0.146, 0.130),
            (0.075, -0.133, 0.075, 0.145, 0.124),
            (0.142, -0.100, 0.142, 0.137, 0.109),
            (0.191, -0.061, 0.191, 0.122, 0.088),
            (0.236, -0.030, 0.236, 0.111, 0.066),
        ]
    else:
        sections = [
            (-0.323, -0.082, -0.323, -0.076, 0.005),
            (-0.289, -0.129, -0.271, 0.020, 0.066),
            (-0.198, -0.158, -0.199, 0.097, 0.112),
            (-0.107, -0.173, -0.134, 0.145, 0.136),
            (0.022, -0.168, -0.061, 0.175, 0.143),
            (0.128, -0.143, 0.002, 0.187, 0.137),
            (0.204, -0.085, 0.050, 0.190, 0.116),
            (0.247, 0.008, 0.084, 0.194, 0.092),
            (0.262+0.45*neck_shift, 0.095, 0.109, 0.203, 0.075),
            (0.257+neck_shift, 0.181, 0.132+0.47*neck_shift, 0.220, 0.059),
        ]
    rings = []
    path = sample_curve(sections, 8 if mesh.detail else 2)
    for i, (y0, z0, y1, z1, radius) in enumerate(path):
        ring = []
        for j in range(sides):
            angle = 2*pi*j/sides
            v = 0.5+0.5*sin(angle)
            pt = Vector((radius*cos(angle), y0+v*(y1-y0), z0+v*(z1-z0)))
            if pose != "flight":
                pocket = ((abs(pt.x)-0.052)/0.049)**2 + ((pt.y+0.039)/0.080)**2
                pt.z -= 0.058*exp(-pocket)*smooth((-0.084-pt.z)/0.055)
            ring.append(mesh.vertex(pt, WHITE, (0.14*i/len(path), angle*0.115)))
        if i:
            mesh.bridge(rings[-1], ring, PLUME)
        rings.append(ring)
    if mesh.detail:
        mesh.mantle(rings, 9, 35, 0.031, 0.163, 0.121, 0.789)
        mesh.down(rings, 14300 if pose != "flight" else 5500, 0.0135, 0.00066,
                  0.00455, start=0.10, end=0.98)
    else:
        mesh.mantle(rings, 4, 15, 0.056, 0.224, 0.12, 0.71)
    return rings


def rectrices(mats, detail, flight):
    mesh = Mesh(Random(295), detail)
    drop = -0.054 if flight else -0.095
    spread = 0.143 if flight else 0.088
    # White rectrices under the trailing black feathers of the folded wing.
    for i in range(12):
        u = i/5.5-1
        end = (-0.235 if flight else -0.181) + 0.053*u*u + mesh.rng.uniform(-0.007, 0.007)
        mesh.feather([
            (0.024*u, 0.045, 0.0),
            (0.064*u, -0.027, 0.006),
            (spread*0.81*u, end*0.77, drop*0.67),
            (spread*u, end, drop+0.017*u*u),
        ], Z, 0.048, tint(WHITE, mesh.rng.uniform(0.88, 1.04)),
            kind="remige", shaft=detail, fray=10 if detail else 0)
    for side in (-1, 1):
        for i in range(14 if detail else 7):
            u = i/(6.5 if detail else 3)-1
            mesh.feather([
                (0.036*u, 0.061, 0.025*side),
                (0.068*u, -0.008, 0.029*side),
                (0.091*u, -0.084, drop*0.25+0.023*side),
                (0.098*u, -0.144+u*u*0.04, drop*0.47+0.015*side),
            ], side*Z, 0.035 if detail else 0.049, WHITE)
    return mesh.make("白色尾羽", mats)


def rear_mantle(mesh):
    """The inner tertials stay next to the white tail when the wrist opens."""
    rnd = mesh.rng.uniform
    sections = [
        (0, -0.382, -0.131, 0.020, 0.021),
        (0, -0.354, -0.080, 0.086, 0.059),
        (0, -0.309, -0.050, 0.114, 0.099),
        (0, -0.256, -0.029, 0.126, 0.111),
        (0, -0.198, -0.027, 0.111, 0.113),
        (0, -0.150, 0.001, 0.081, 0.073),
    ]
    mesh.loft(sections, INK, 23, 3, vertical=Z)
    for side in (-1, 1):
        for row in range(2):
            for i in range(19):
                u = (i+rnd(-0.1, 0.2))/18
                a = 1.57*u
                x = side*cos(a)
                y = sin(a)
                tip = Vector((0.139*x+rnd(-0.011, 0.013),
                              -0.226-0.184*y+rnd(-0.023, 0.019)+row*0.017,
                              -0.133-0.042*u+rnd(-0.029, 0.034)+row*0.049))
                tip.y -= 0.026
                tip.z += 0.022*row
                mesh.feather([
                    (0.09*x, -0.142-0.043*y, 0.057),
                    (0.184*x, -0.167-0.146*y, 0.094+row*0.027),
                    tip+Vector((0.013*x, 0.029*y, 0.143-row*0.033)),
                    tip,
                ], (x, -y, 0.58), rnd(0.054, 0.077), tint(QUILL, rnd(0.73, 1.35)),
                    kind="plume", tip_normal=(x, -y, 0.06), shaft=True, fray=24)
        for i in range(19):
            a = 1.57*i/18
            x = side*cos(a)
            y = sin(a)
            mesh.feather([
                (0.061*x, -0.066, 0.093),
                (0.132*x, -0.104-0.022*y, 0.158),
                (0.153*x, -0.133-0.085*y, 0.126),
                (0.156*x, -0.183-0.083*y, 0.087+rnd(-0.022, 0.019)),
            ], (x, -y, 0.70), 0.049, tint(WHITE, rnd(0.93, 1.05)), fray=25)


def plumage(mats, pose, detail):
    """One continuous surface from breast to crown, following the throat and head."""
    if pose == "flight":
        stations = [
            (0, 0.282, 0.042, 0.052, 0.056),
            (0, 0.339, 0.043, 0.041, 0.045),
            (0, 0.411, 0.036, 0.035, 0.038),
            (0, 0.488, 0.025, 0.031, 0.032),
            (0, 0.562, 0.015, 0.029, 0.030),
            (0, 0.623, 0.012, 0.029, 0.031),
            (0, 0.662, 0.014, 0.030, 0.032),
        ]
        turn, pitch, slope = 0, radians(-4), pi/2
        head = Vector((0, 0.745, 0.036))
        base = Vector((0, 0.115, 0.026))
    elif pose == "call":
        stations = [
            (0, 0.204, 0.264, 0.048, 0.052),
            (0, 0.206, 0.305, 0.040, 0.043),
            (-0.003, 0.211, 0.360, 0.034, 0.036),
            (-0.006, 0.216, 0.416, 0.031, 0.034),
            (-0.008, 0.219, 0.470, 0.030, 0.032),
            (-0.012, 0.215, 0.516, 0.031, 0.033),
            (-0.016, 0.208, 0.554, 0.032, 0.034),
        ]
        turn, pitch, slope = radians(-129), radians(33), radians(36)
        head = Vector((-0.025, 0.183, 0.629))
        base = Vector((0, 0.148, 0.097))
    else:
        stations = [
            (-0.001, 0.231, 0.264, 0.048, 0.052),
            (-0.011, 0.229, 0.303, 0.040, 0.043),
            (-0.032, 0.208, 0.342, 0.034, 0.037),
            (-0.058, 0.171, 0.386, 0.031, 0.034),
            (-0.076, 0.142, 0.433, 0.030, 0.033),
            (-0.084, 0.131, 0.475, 0.031, 0.033),
            (-0.086, 0.128, 0.503, 0.032, 0.035),
        ]
        turn, pitch, slope = radians(131), radians(21), radians(29)
        head = Vector((-0.093, 0.122, 0.575))
        base = Vector((0, 0.157, 0.098))

    def pattern(t, a, p):
        if pose == "flight":
            stripe = 0.90 - 0.32*smooth((t-0.65)/0.35)
        else:
            stripe = 1.038 - 0.458*smooth((t-0.44)/0.56)
        nape = smooth((sin(a)-stripe)/0.079)
        collar = 0.209 + 0.151*sin(a) + 0.006*sin(a*13)
        black = smooth((t-collar)*22)
        return mix(WHITE, INK, black*(1-nape))

    mesh = Mesh(Random(769), detail)
    sides = 74 if detail else 20
    body = chest(mesh, pose, sides)
    throat = mesh.loft(stations, pattern, sides, 5 if detail else 2, twist=turn)
    breast = mesh.blend(body, throat, 5 if detail else 2)
    skull = []
    rotation = Euler((pitch, 0, turn)).to_matrix()
    axis = Vector((0, sin(slope), cos(slope)))
    rear = X.cross(axis)
    steps = 64 if detail else 12
    for i in range(steps+1):
        latitude = -0.39 + (pi/2 + 0.389)*i/steps
        ring = []
        for j in range(sides):
            angle = 2*pi*j/sides
            u = sin(latitude)*axis + cos(latitude)*(cos(angle)*X+sin(angle)*rear)
            z, width, depth = cranial_section(u.y)
            pt = Vector((u.x*width, 0.064*u.y-0.004, z+depth*u.z))
            color = face_pattern(pt)
            ring.append(mesh.vertex(head+rotation@pt, color, (latitude*0.009, angle*0.034)))
        if i:
            mesh.bridge(skull[-1], ring, PLUME)
        skull.append(ring)
    nape = mesh.blend(throat, skull, 9 if detail else 3)
    if detail:
        mesh.down(breast, 2600, 0.012, 0.00058, 0.00287)
        mesh.down(throat, 9200 if pose == "flight" else 19500, 0.011,
                  0.00053, 0.00212)
        mesh.down(nape, 5560, 0.006, 0.00046, 0.0016)
        mesh.down(skull, 11900, 0.0044, 0.00026, 0.00092, end=0.91)
    if pose == "turn":
        rear_mantle(mesh)
    mesh.verts = [pt-base for pt in mesh.verts]
    return mesh.make("胸背、喉、颊与白枕", mats), base, head-base, turn, pitch


def plumage_controls(throat, head, turn, pitch, flying):
    coords = np.empty(len(throat.data.vertices)*3, dtype=np.float32)
    throat.data.vertices.foreach_get("co", coords)
    points = coords.reshape(-1, 3)
    below = (0.23-points[:, 1 if flying else 2])/0.195
    near = (0.148-np.linalg.norm(points-np.asarray(head.location), axis=1))/0.078
    for name, u, target, inverse in [
        ("胸腹", below, throat.parent, Matrix.Translation(throat.location)),
        ("转首", near, head, Matrix.LocRotScale(head.location, Euler((pitch, 0, turn)), None).inverted()),
    ]:
        group = throat.vertex_groups.new(name=name)
        x = np.clip(u, 0, 1)
        bins = np.rint(x*x*(3-2*x)*128)
        for k in np.unique(bins):
            if k > 0:
                group.add(np.flatnonzero(bins == k).tolist(), float(k)/128, "REPLACE")
        hook = throat.modifiers.new(name, "HOOK")
        hook.object = target
        hook.vertex_group = name
        hook.matrix_inverse = inverse
        hook.falloff_type = "NONE"


def legs(mats, pose, detail):
    mesh = Mesh(Random(731), detail)
    flying = pose == "flight"
    for side in (-1, 1):
        if flying:
            thigh = Vector((side*0.057, -0.093, -0.056))
            hock = Vector((side*0.047, -0.421, -0.097))
            ankle = Vector((side*0.029, -0.719+side*0.007, -0.113))
            ahead = Vector((side*0.044, -1, -0.084))
            across = Vector((1, side*0.044, 0))
            up = Z
        else:
            crouch = pose == "turn"
            thigh = Vector((side*0.043, 0.016 if crouch else -0.023, 0.651 if crouch else 0.756))
            ankle = Vector((side*0.052, side*(0.026 if crouch else -0.017)-0.02, 0.0162))
            if crouch:
                # Keep both 302 mm tarsometatarsi the same length over staggered feet.
                hock = Vector((side*0.057, -0.164+side*0.010, 0.281-side*0.0087))
            else:
                hock = Vector((side*0.057, -0.043-side*0.009, 0.318+side*0.004))
            ahead = Vector((side*0.104, 1, 0))
            across = Vector((1, -side*0.104, 0))
            up = Z
        knee = []
        for u, r in [(0.04, 0.049), (0.14, 0.047), (0.22, 0.041), (0.28, 0.035),
                     (0.35, 0.030), (0.42, 0.024), (0.46, 0.018), (0.49, 0.010)]:
            if flying:
                r *= 0.81
                u *= 1.18
            pt = thigh.lerp(hock, u)
            knee.append((*pt, r, r*1.16))
        rings = mesh.loft(knee, WHITE, 16 if detail else 9, 3 if detail else 1)
        if detail:
            mesh.mantle([ring[::-1] for ring in rings[::-1]], 4, 15, 0.016, 0.246, 0.036, 0.557)
            mesh.down(rings, 3980, 0.013, 0.00061, 0.0038, direction=1, start=0.28, end=0.98)
        shank = []
        for u, r in [(0.43, 0.011), (0.64, 0.0087), (0.81, 0.0082), (0.91, 0.010),
                     (0.97, 0.0141), (0.985, 0.0153), (1.0, 0.0155)]:
            shank.append((*thigh.lerp(hock, u), r, 1.07*r))
        for u, r in [(0.029, 0.0146), (0.091, 0.011), (0.22, 0.008),
                     (0.69, 0.0077), (0.90, 0.0089), (0.97, 0.012), (1.0, 0.016)]:
            shank.append((*hock.lerp(ankle, u), r, 1.07*r))
        def scales(t, angle, _):
            grain = 0.94 + 0.16*sin(2*angle+4.7*t) + 0.11*sin(3*angle-t*132)
            if detail:
                grain *= mesh.rng.uniform(0.79, 1.22)
            return tint(SLATE, grain)

        mesh.loft(shank, scales, 20 if detail else 8, 8 if detail else 1, SCUTE, scale=(1, 0.95))
        palm = [(*ankle.lerp(hock, u), r, r) for u, r in
                [(-0.042, 0.002), (-0.021, 0.015), (0.0, 0.016), (0.045, 0.011)]]
        mesh.loft(palm, scales, 16 if detail else 8, 3 if detail else 1, SCUTE, scale=(1, 0.89))
        for digit, length in [(-1, 0.079), (0, 0.112), (1, 0.084), (2, -0.026)]:
            lateral = (0.009 if flying else 0.055)*digit
            if digit == 2:
                lateral = -side*0.007
            toe = ahead*length + across*lateral
            origin = ankle + up*(0.013 if digit == 2 else 0)
            controls = []
            for u, r in [(0, 0.0098), (0.18, 0.0071), (0.38, 0.0076), (0.51, 0.0063),
                         (0.65, 0.0069), (0.82, 0.0054), (0.94, 0.0057), (1, 0.0049)]:
                bend = 0
                if flying:
                    height = 0.012*sin(pi*u) - 0.015*abs(digit)*u
                elif digit == 2:
                    height = -0.011*u + 0.0017*sin(pi*u)
                else:
                    bend = 0.0071*sin(pi*u)*(digit+0.37*side)-0.0019*sin(2*pi*u)*side
                    height = (r*1.04+0.00032-ankle.z)*smooth(u*5.2)
                    height += 0.0026*smooth((u-0.81)/0.19)
                pt = origin + toe*u + across*bend + up*height
                controls.append((*pt, r, 1.02*r))
            mesh.loft(controls, scales, 14 if detail else 6, 5 if detail else 1,
                      SCUTE, scale=(1.18, 0.48))
            tip = Vector(controls[-1][:3])
            line = (tip-Vector(controls[-3][:3])).normalized()
            line -= up*line.dot(up)
            line = line.normalized()*(0.0155 if digit != 2 else 0.008)
            nail = [(*(tip+line*u-up*drop-across*(0.0012*side*u*u)), r, r*1.09) for u, drop, r in [
                (0, 0, 0.0045), (0.37, -0.00051, 0.0034), (0.78, 0.0022, 0.0022),
                (0.94, 0.0051, 0.0014), (1, 0.0082, 0.00032)]]
            mesh.loft(nail, lambda t, a, p: mix((0.022, 0.021, 0.020), (0.062, 0.050, 0.040), t),
                      10 if detail else 5, 3 if detail else 1, HORN)
    return mesh.make("跗跖、后趾与爪", mats)


def folded_wing(mats, pose, side):
    """Two distinct shoulder configurations, folded and part-way unfolded."""
    mesh = Mesh(Random(577+side), True)
    rnd = mesh.rng.uniform
    pivot = Vector((0.084*side, 0.103, 0.060))
    raised = pose == "turn"
    if raised:
        sections = [
            (0.031, 0.012, 0.041, 0.141, 0.097),
            (0.106, 0.016, 0.070, 0.137, 0.079),
            (0.167, 0.018, 0.097, 0.132, 0.060),
            (0.218, 0.027, 0.117, 0.120, 0.050),
            (0.278, 0.039, 0.139, 0.108, 0.047),
            (0.315, 0.053, 0.151, 0.085, 0.041),
            (0.343, 0.061, 0.164, 0.044, 0.026),
            (0.354, 0.061, 0.167, 0.002, 0.002),
        ]
        rings = mesh.loft(sections, WHITE, 28, 4, axis=-Y, vertical=Z)
        mesh.mantle([ring[::-1] for ring in rings[::-1]], 8, 27, 0.028, 0.208, 0.063, 0.745)
        mesh.down(rings, 5200, 0.017, 0.00082, 0.0065, direction=1, start=0.21, end=0.95)
        for i in range(11):
            u = i/10
            root = Vector((0.263+0.064*u, 0.049+0.047*u, 0.128+0.042*u))
            tip = Vector((0.326+0.162*u, -0.342-0.122*u+0.043*u**5+rnd(-0.010, 0.010),
                          -0.011+0.235*u+rnd(-0.019, 0.012)))
            tip.y += 0.0085*sin(1.74*i+0.36*side)
            mesh.feather([
                root,
                root + Vector((0.069, -0.155, 0.030)),
                tip + Vector((-0.018, 0.161, 0.017)),
                tip,
            ], (0.80, 0.18, -0.62), 0.072, tint(WHITE, rnd(0.87, 1.06)),
                kind="remige" if i < 6 else "finger",
                tip_normal=(0.95, 0.08, -0.23), shaft=True, fray=45)
        # The folded forearm points toward the wrist, with secondaries trailing.
        for i in range(20):
            u = i/19
            tip = Vector((0.07+0.264*u, -0.409+0.065*u+rnd(-0.020, 0.013),
                          -0.19+0.16*u+rnd(-0.026, 0.020)))
            mesh.feather([
                (0.059+0.222*u, -0.029+0.069*u, 0.069+0.09*u),
                (0.087+0.223*u, -0.167, 0.096+0.064*u),
                tip+Vector((0.014, 0.104, 0.140)),
                tip,
            ], (0.8, 0.04, -0.6), 0.076, tint(QUILL, rnd(0.76, 1.27)),
                kind="plume", tip_normal=(0.97, -0.17, -0.3), shaft=True, fray=51)
        for face in (-1, 1):
            for row in range(4):
                for i in range(18):
                    u = (i+rnd(-0.19, 0.19))/17
                    end = -0.271+0.067*row+rnd(-0.017, 0.017)
                    outer = 0.090+0.302*u + face*0.041
                    elevation = -0.055+0.199*u+row*0.016 - face*0.018
                    mesh.feather([
                        (0.070+0.233*u, 0.035+0.048*u, 0.056+0.098*u),
                        (0.079+0.264*u+face*0.062, 0.026, 0.041+0.112*u-face*0.039),
                        (outer, end+0.077, elevation+0.060),
                        (outer+rnd(-0.016, 0.015), end, elevation+rnd(-0.018, 0.012)),
                    ], (face*0.8, 0, -face*0.81), 0.059,
                        tint(WHITE, rnd(0.90, 1.065)), fray=17)
        if side > 0:
            for pt in mesh.verts:
                pt.x = pivot.x + 0.72*(pt.x-pivot.x)
                pt.y -= 0.043
                pt.z -= 0.031
    else:
        sections = [
            (0.064, -0.209, -0.040, 0.021, 0.032),
            (0.082, -0.165, -0.014, 0.059, 0.106),
            (0.097, -0.089, 0.008, 0.057, 0.121),
            (0.101, -0.015, 0.024, 0.053, 0.133),
            (0.103, 0.066, 0.040, 0.042, 0.107),
            (0.082, 0.136, 0.063, 0.032, 0.060),
            (0.068, 0.166, 0.058, 0.002, 0.002),
        ]
        rings = mesh.loft(sections, WHITE, 32, 6, vertical=Z)
        mesh.mantle(rings, 9, 26, 0.040, 0.255, 0.135, 0.679)
        mesh.down(rings, 7900, 0.016, 0.00091, 0.0044, start=0.11, end=0.91)
        for i in range(11):
            u = i/10
            mesh.feather([
                (0.117, 0.042, 0.006+0.084*u),
                (0.127, -0.079, -0.016+0.063*u),
                (0.111-0.032*u, -0.223, -0.093+0.071*u),
                (0.094-0.061*u, -0.274-0.098*u, -0.135+0.061*u),
            ], (0.92, 0, 0.44), 0.042, tint(WHITE, rnd(0.87, 1.07)),
                kind="remige", shaft=True, fray=12)

        # The long black feathers form an irregular hood over the white tail.
        for row, count in enumerate((25, 21, 14)):
            for i in range(count):
                u = (i+rnd(-0.22, 0.22))/(count-1)
                a = 1.54*u
                x = cos(a)
                y = sin(a)
                start = Vector((0.109*x, -0.063-0.122*y, 0.029+0.010*y))
                tip = Vector(((0.146+0.003*row)*x+rnd(-0.012, 0.014),
                              -0.204-0.228*y+0.027*row+rnd(-0.017, 0.017),
                              -0.111+0.044*row-0.084*u-0.029*sin(pi*u)+rnd(-0.027, 0.028)))
                mesh.feather([
                    start,
                    ((0.162+0.003*row)*x, start.lerp(tip, 0.48).y, 0.046+0.039*y+0.009*row),
                    (tip.x+0.017*x, start.lerp(tip, 0.84).y, tip.z+0.102-0.017*row),
                    tip,
                ], (x, -y, 0.45), rnd(0.035, 0.057)+0.016*y,
                    tint((0.031, 0.036, 0.047), rnd(0.73, 1.34)), kind="plume",
                    tip_normal=(x, -y, -0.16), shaft=True, fray=84)
        # Short, curled outer tertial coverts break up the dark hood.
        for i in range(24):
            u = (i+rnd(0.07, 0.92))/24
            x, y = cos(u*1.54), sin(u*1.54)
            tip = Vector((0.166*x+rnd(-0.008, 0.011), -0.178-0.174*y+rnd(-0.018, 0.015),
                          -0.051-0.032*u+rnd(-0.023, 0.034)))
            mesh.feather([
                (0.127*x, -0.074-0.098*y, 0.039),
                (0.158*x, -0.123-0.130*y, 0.039+0.039*y),
                tip+Vector((0.021*x, 0.038, 0.051)),
                tip,
            ], (x, -y, 0.45), rnd(0.027, 0.043),
                tint((0.035, 0.042, 0.053), rnd(0.68, 1.48)), kind="plume",
                tip_normal=(x, -y, -0.22), shaft=True, fray=59)
        for row in range(3):
            for i in range(26):
                u = (i+rnd(0, 0.82))/26
                a = 1.53*u
                tip = Vector((0.163*cos(a), -0.132-0.133*sin(a)+0.013*row+rnd(-0.013, 0.014),
                              0.011+0.066*u+0.016*row+rnd(-0.015, 0.018)))
                mesh.feather([
                    (0.106*cos(a), 0.032-0.144*sin(a), 0.076),
                    (0.155*cos(a), -0.044-0.121*sin(a), 0.103+0.041*u),
                    tip+Vector((0.013*cos(a), 0.051, 0.041)),
                    tip,
                ], (cos(a), -sin(a), 0.62), rnd(0.025, 0.043),
                    tint(WHITE, rnd(0.88, 1.05)), fray=45)
    for pt in mesh.verts:
        pt.x *= side
        pt -= pivot
    if side < 0:
        mesh.faces = [face[::-1] for face in mesh.faces]
    return mesh.make("欲稳 · 半展" if raised else "收翅 · 三级飞羽", mats), pivot, mesh.plumes


def flight_wings(mats, detail, leader):
    """Spanning airfoil and three feather tracts on each face of the wing."""
    mesh = Mesh(Random(480), detail)
    rnd = mesh.rng.uniform
    primaries = [
        (0.738, -0.202, 0.027), (0.797, -0.197, 0.032),
        (0.853, -0.202, 0.036), (0.919, -0.196, 0.043),
        (0.974, -0.181, 0.046), (1.028, -0.157, 0.045),
        (1.085, -0.113, 0.052), (1.161, -0.048, 0.068),
        (1.199, 0.028, 0.081), (1.206, 0.127, 0.088),
        (1.112, 0.203, 0.071),
    ]
    widths = (0.077, 0.081, 0.083, 0.081, 0.078, 0.082, 0.084, 0.080, 0.068, 0.071, 0.063)
    for side in (-1, 1):
        sections = [
            (0.048, 0.031, 0.038, 0.164, 0.079),
            (0.128, 0.045, 0.048, 0.144, 0.055),
            (0.265, 0.059, 0.060, 0.104, 0.036),
            (0.406, 0.071, 0.063, 0.097, 0.030),
            (0.535, 0.091, 0.062, 0.105, 0.028),
            (0.629, 0.110, 0.060, 0.107, 0.028),
            (0.711, 0.116, 0.057, 0.085, 0.023),
            (0.805, 0.115, 0.057, 0.055, 0.016),
            (0.858, 0.115, 0.056, 0.002, 0.002),
        ]
        sections = [(side*x, y, z, w, h) for x, y, z, w, h in sections]
        rings = mesh.loft(sections, WHITE, 24 if detail else 14, 3 if detail else 2,
                          axis=-side*Y, vertical=Z)
        if detail:
            arc = (0.196, 0.796) if side > 0 else (-0.304, 0.296)
            mesh.mantle([ring[::-1] for ring in rings[::-1]], 13, 16, 0.015, 0.102, 0.080, 0.815, arc)
            mesh.down(rings, 5100, 0.014, 0.00085, 0.0029, direction=1, start=0.08, end=0.96)
            # Scapulars bridge the shoulder onto the moving humerus.
            for face in (-1, 1):
                for row in range(2):
                    for i in range(17):
                        u = (i+rnd(-0.22, 0.22))/16
                        y = 0.152 - 0.211*u
                        root_z = 0.040 + face*(0.058-0.018*(2*u-1)**2)
                        tip_z = 0.049 + 0.009*u + face*(0.046-0.015*(2*u-1)**2)
                        mesh.feather([
                            (side*0.032, y, root_z),
                            (side*0.096, y-0.007, root_z+face*0.014),
                            (side*(0.144+row*0.021), y-0.024, tip_z+face*0.011),
                            (side*(0.172+row*0.037+rnd(-0.024, 0.018)), y-0.045+rnd(-0.012, 0.013), tip_z),
                        ], face*Z, 0.030, tint(WHITE, rnd(0.92, 1.05)), fray=12)
        for i in range(21):
            u = i/20
            span = 0.099 + 0.551*u
            # Fade the stagger out where the wrist closes against the primaries.
            stagger = smooth((15-i)/2) if leader else 0
            rise = 0.005-0.0025*stagger
            tip = Vector((side*(0.072+0.622*u), -0.306+0.109*u-0.016*sin(u*pi)+rnd(-0.008, 0.009),
                          0.007+0.024*u+rnd(-rise, rise)))
            shaft = tip+Vector((side*0.006, 0.135, 0.028))
            tip.y += stagger*(0.0086*sin(1.43*i+0.47*side)+0.001*sin(1.14*i))
            mesh.feather([
                (side*span, 0.077+0.037*u, 0.054),
                (side*(span+0.010), -0.033, 0.074),
                shaft,
                tip,
            ], Z, 0.068+0.0105*stagger+rnd(-0.006, 0.005), tint(QUILL, rnd(0.72, 1.36)),
                kind="remige", shaft=detail, fray=42 if detail else 0)
        for i, tip in enumerate(primaries):
            u = i/10
            start = Vector((side*(0.624+0.165*u), 0.093+0.067*u, 0.057))
            end = Vector((side*(tip[0]+rnd(-0.007, 0.006)), tip[1]+rnd(-0.008, 0.007),
                          tip[2]+rnd(-0.006, 0.007)))
            mesh.feather([
                start,
                start.lerp(end, 0.33)+Vector((side*0.021, 0.024, 0.014)),
                start.lerp(end, 0.72)+Vector((side*0.006, -0.017, -0.007)),
                end,
            ], Z, widths[i], tint(WHITE, rnd(0.88, 1.05)),
                kind="finger" if i >= 5 else "remige", shaft=detail, fray=46 if detail else 0)
        for face in (-1, 1):
            for row in range(3 if detail else 2):
                count = (24, 27, 35)[row] if detail else (21, 17)[row]
                for i in range(count):
                    u = (i+rnd(-0.19, 0.19))/(count-1)
                    x = 0.101+0.564*u
                    depth = 0.028+0.027*(1-u)**5
                    end_y = -0.180+0.108*u+0.078*row-0.012*sin(pi*u)+rnd(-0.018, 0.018)
                    if row == 0:
                        end_y += 0.007*sin(34*u) - 0.022*(1-u)**3
                    end_z = 0.042+0.011*u+0.005*row+face*(0.011+0.008*row)
                    end_z += face*row*0.007*(1-u)**4
                    mesh.feather([
                        (side*x, 0.137+0.037*u, 0.060+face*depth*0.24),
                        (side*x, 0.086+0.027*u, 0.059+face*(depth+0.011)),
                        (side*(x+0.023*u), end_y+0.073, 0.060+face*(0.022+0.005*row)),
                        (side*(x+0.034*u+rnd(-0.005, 0.005)), end_y, end_z+rnd(-0.003, 0.003)),
                    ], face*Z, 0.056*(24/count), tint(WHITE, rnd(0.88, 1.08)),
                        fray=14 if detail else 0)
            for i in range(13):
                u = i/12
                mesh.feather([
                    (side*(0.613+0.137*u), 0.140+0.022*u, 0.063),
                    (side*(0.698+0.157*u), 0.098+0.071*u, 0.061+face*0.032),
                    (side*(0.706+0.225*u), 0.021+0.122*u, 0.057+face*0.024),
                    (side*(0.713+0.275*u+rnd(-0.007, 0.007)), -0.078+0.234*u*u+rnd(-0.012, 0.012),
                     0.054+face*0.012),
                ], face*Z, 0.061, tint(WHITE, rnd(0.88, 1.06)), fray=8 if detail else 0)
    return mesh.make("翅 · 初级、次级与大小覆羽", mats), mesh.plumes


def part(collection, name, data=None, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    if data is None:
        obj.empty_display_size = 0.13
    return obj


def movement(obj, frames, channels):
    """Bake smooth editable F-curves, with no Python callbacks on playback."""
    action = bpy.data.actions.new(obj.name)
    slot = action.slots.new(obj.id_type, obj.name)
    track = obj.animation_data_create()
    track.action = action
    track.action_slot = slot
    layer = action.layers.new("动势")
    bag = layer.strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
    for (path, index), values in channels.items():
        curve = bag.fcurves.new(data_path=path, index=index)
        curve.keyframe_points.add(len(frames))
        points = np.column_stack((frames, values)).astype(np.float32)
        curve.keyframe_points.foreach_set("co", points.ravel())
        curve.update()


def feather_flow(wing, plumes, keys, wave, wake, flying, spread=None):
    """Two bending modes with distinct phases at each trailing edge."""
    xyz = np.empty(len(wing.data.vertices)*3, dtype=np.float32)
    wing.data.vertices.foreach_get("co", xyz)
    xyz = xyz.reshape(-1, 3)
    modes = [("羽端弹性", wave), ("尾流", wake)]
    if spread is not None:
        modes.append(("分指", spread))
    deflection = np.zeros((len(modes), len(xyz), 3), dtype=np.float32)
    for i, (start, stop, root, tip, kind) in enumerate(plumes):
        shaft = xyz[tip]-xyz[root]
        fraction = (xyz[start:stop]-xyz[root])@shaft / (shaft@shaft)
        bending = np.clip(fraction, 0, 1)**2.7
        if flying:
            amplitude = 0.027 if kind == "finger" else 0.008
            direction = np.array((0.0, -0.15, 1.0))
        else:
            amplitude = 0.0069 if kind == "plume" else 0.015
            direction = np.array((0.54, 0.89, -0.18) if kind == "plume" else (0.21, 0.01, 1.0))
        phase = 0.68*i + 0.51*sin(i*1.96)
        for mode, gain in enumerate((sin(phase), cos(phase))):
            deflection[mode, start:stop] = (bending*amplitude*gain)[:, None]*direction
        if spread is not None and kind != "plume":
            u = i/10-0.45
            fan = np.array((np.sign(xyz[tip, 0])*0.043*u, 0.019*u, 0.065*u))
            deflection[2, start:stop] = np.clip(fraction, 0, 1)[:, None]**1.67 * fan
    wing.shape_key_add(name="静羽")
    channels = {}
    for mode, (key, values) in enumerate(modes):
        shape = wing.shape_key_add(name=key)
        shape.slider_min = -1
        shape.data.foreach_set("co", (xyz+deflection[mode]).ravel())
        channels[shape.path_from_id("value"), 0] = values
    movement(wing.data.shape_keys, keys, channels)


def mount_head(collection, parent, location, parts, name, blink_times=()):
    head_data, jaw_data, pivot, lids_data, closed = parts
    head = part(collection, name+" · 首", head_data, parent, location)
    jaw = part(collection, name+" · 下喙", jaw_data, head, pivot)
    if blink_times:
        lids = part(collection, name+" · 眼睑", lids_data, head)
        lids.shape_key_add(name="张目")
        blink = lids.shape_key_add(name="瞬目")
        blink.data.foreach_set("co", np.asarray(closed, dtype=np.float32).ravel())
        for times in blink_times:
            for frame, value in zip(times, (0.0, 1.0, 1.0, 0.0)):
                blink.value = value
                blink.keyframe_insert("value", frame=frame)
    return head, jaw


def call_condensation(collection, head, calls, frames, fps):
    """Short-lived clouds of mixed cold air and exhaled vapour at the open bill."""
    from flight import world_time

    mat = bpy.data.materials.new("右鹤 · 冬息")
    nodes = mat.node_tree.nodes
    nodes.clear()
    link = mat.node_tree.links.new

    def node(kind, x, y):
        n = nodes.new(kind)
        n.location = (x, y)
        return n

    uvw = node("ShaderNodeTexCoord", -1250, 380)
    info = node("ShaderNodeObjectInfo", -1250, 85)
    radial = node("ShaderNodeVectorMath", -1000, 500)
    radial.operation = "LENGTH"
    link(uvw.outputs["Object"], radial.inputs[0])
    profile = node("ShaderNodeMapRange", -704, 540)
    profile.interpolation_type = "SMOOTHERSTEP"
    profile.inputs["From Min"].default_value = 0.11
    profile.inputs["From Max"].default_value = 0.985
    profile.inputs["To Min"].default_value = 1
    profile.inputs["To Max"].default_value = 0
    link(radial.outputs["Value"], profile.inputs["Value"])
    noise = node("ShaderNodeTexNoise", -990, 239)
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 1.31
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.61
    noise.inputs["Distortion"].default_value = 0.27
    link(uvw.outputs["Object"], noise.inputs["Vector"])
    link(info.outputs["Color"], noise.inputs["W"])
    billow = node("ShaderNodeMapRange", -705, 160)
    billow.interpolation_type = "SMOOTHSTEP"
    billow.inputs["From Min"].default_value = 0.342
    billow.inputs["From Max"].default_value = 0.649
    billow.inputs["To Max"].default_value = 10.7
    link(noise.outputs["Fac"], billow.inputs[0])
    local = node("ShaderNodeMath", -462, 369)
    local.operation = "MULTIPLY"
    link(billow.outputs[0], local.inputs[0])
    link(profile.outputs[0], local.inputs[1])
    density = node("ShaderNodeMath", -226, 326)
    density.operation = "MULTIPLY"
    link(local.outputs[0], density.inputs[0])
    link(info.outputs["Alpha"], density.inputs[1])
    vapour = node("ShaderNodeVolumePrincipled", 183, 360)
    vapour.inputs["Color"].default_value = (0.93, 0.97, 1.0, 1.0)
    vapour.inputs["Anisotropy"].default_value = 0.27
    vapour.inputs["Density Attribute"].default_value = ""
    link(density.outputs[0], vapour.inputs["Density"])
    skylight = node("ShaderNodeMath", -19, 10)
    skylight.operation = "MULTIPLY"
    skylight.inputs[1].default_value = 0.56
    link(density.outputs[0], skylight.inputs[0])
    vapour.inputs["Emission Color"].default_value = (0.75, 0.87, 1.0, 1.0)
    link(skylight.outputs[0], vapour.inputs["Emission Strength"])
    output = node("ShaderNodeOutputMaterial", 481, 312)
    link(vapour.outputs[0], output.inputs["Volume"])
    cloud = bpy.data.meshes.new("冬息 · 体积范围")
    cloud.from_pydata([(x, y, z) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)],
                      [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                           (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)])
    cloud.materials.append(mat)
    keys = np.arange(0, frames+2)
    t = world_time(keys/fps)
    near = t[:, None]-calls
    visible = np.any((near > -0.30) & (near < 0.90), axis=1)
    t, keys = t[visible], keys[visible]
    for i in range(3):
        puff = part(collection, f"右 · 呼气 {i+1}", cloud, head)
        puff.display_type = "WIRE"
        ages = t[:, None]-calls+0.193-i*0.087
        u = np.sum(np.where((ages > 0) & (ages < 0.702), ages/0.702, 0), axis=1)
        expansion = 1-np.exp(-4.3*u)
        radius = 0.026 + 0.151*u
        phase = (0.132*i+0.59*u)
        alpha = (1-np.exp(-16*u))*np.exp(-2.31*u)*(1-u)
        movement(puff, keys, {
            ("location", 0): 0.016*np.sin(t*6.1+i*2)*expansion-0.041*u**2,
            ("location", 1): 0.209+0.116*expansion+0.104*u,
            ("location", 2): -0.029-0.022*expansion+0.121*u**2,
            ("scale", 0): radius*1.43,
            ("scale", 1): radius*1.80,
            ("scale", 2): radius,
            ("rotation_euler", 0): -0.16+0.73*u,
            ("rotation_euler", 1): 0.34*i+0.82*expansion,
            ("color", 0): phase,
            ("color", 1): phase,
            ("color", 2): phase,
            ("color", 3): alpha,
        })


def perched(collection, mats, point, pose, frames, fps):
    from flight import world_time

    caller = pose == "call"
    label = "右 · 引颈" if caller else "左 · 回眸"
    root = part(collection, label, location=point)
    root.rotation_euler.z = radians(-121 if caller else 124)
    part(collection, label+" · 足", legs(mats, pose, True), root)
    body = part(collection, label+" · 胸腹", parent=root)
    tail = part(collection, label+" · 尾", rectrices(mats, True, False), body, (0, -0.175, -0.023))
    neck_data, base, endpoint, turn, original_pitch = plumage(mats, pose, True)
    throat = part(collection, label+" · 颈", neck_data, body, base)
    rng = Random(812 if caller else 724)
    film = np.arange(frames+1)
    clock = world_time(film/fps)
    blinks = []
    blink = 1.0
    while blink < clock[-1]-0.5:
        if not (caller and 36.0 < blink < 38.2):
            times = round(blink*fps)+np.array([-2, 0, 0.8, 3])
            blinks.append(np.interp(times, clock*fps, film))
        blink += rng.uniform(2.8, 5.7)
    head, jaw = mount_head(collection, throat, endpoint, head_parts(mats, True, True), label, blinks)
    plumage_controls(throat, head, turn, original_pitch, False)
    keys = np.arange(0, frames+3, 2)
    t = world_time(keys/fps)
    breath = np.sin((1.62 if caller else 1.78)*t + 0.29*np.sin(t))
    breeze = np.sin(4.1*t + 0.73*np.sin(2.11*t))
    # The bird turns in short, uneven bouts to follow a passing neighbour.
    gaze = np.zeros_like(t)
    for start, end, degrees in ([(35.02, 35.68, -3.4), (38.31, 39.44, 4.7)] if caller else
                                [(29.16, 29.74, 3.9), (31.64, 32.54, -5.4), (33.18, 33.97, 2.7)]):
        gaze += 0.5*radians(degrees)*(np.tanh((t-start)/0.068)-np.tanh((t-end)/0.124))
    spread = None
    if caller:
        # A long call and a short reply during the right-hand portrait.
        calls = world_time(np.array([5.6, 14.1, 26.8, 36.79, 37.61, 46.4, 54.9, 60.0]))
        call_condensation(collection, head, calls, frames, fps)
        gape = np.zeros_like(t)
        lift = np.zeros_like(t)
        for center in calls:
            width = 0.205 if center == 37.61 else 0.325
            gape += np.exp(-((t-center)/width)**4)
            lift += np.exp(-((t-center+0.12)/(width*1.92))**2)
        lift = np.minimum(lift, 1.0)
        movement(jaw, keys, {
            ("rotation_euler", 0): -gape*(0.335+0.028*np.sin(27*t)),
        })
        throat.shape_key_add(name="静息")
        voice = throat.shape_key_add(name="鸣声 · 喉部起伏")
        points = np.empty(len(throat.data.vertices)*3, dtype=np.float32)
        throat.data.vertices.foreach_get("co", points)
        xyz = points.reshape(-1, 3)
        factor = np.exp(-((xyz[:, 2]+base.z-0.452)/0.101)**2)
        xyz[:, 0] += factor*0.060*(xyz[:, 0]+0.008)
        xyz[:, 1] += factor*0.082*(xyz[:, 1]+base.y-0.204)
        voice.data.foreach_set("co", points)
        movement(throat.data.shape_keys, keys, {
            (voice.path_from_id("value"), 0): 0.16*lift + gape*(0.72+0.10*np.cos(28*t)),
        })
        pitch = np.deg2rad(22 + 4*np.sin(t*0.95) + 20*lift)
        yaw = turn + np.deg2rad(5*np.sin(t*0.55) + 2*np.sin(t*1.49))
        neck_tilt = 0.016*np.sin(t*0.63) - 0.034*lift
        wing_lift = 0.017*lift
        wing_open = 0.022*lift
        height = 0.815 + 0.007*lift
    else:
        settling = np.exp(-((t-world_time(59.98))/0.91)**2)
        balance = settling + sum(np.exp(-((t-center)/0.91)**2) for center in (6.3, 17.2, 30.92, 42.2))
        flutter = 0.36*np.sin(7.45*t+1.9)*balance*(1-0.76*settling)
        spread = 0.72*balance+0.69*flutter
        pitch = np.deg2rad(17 + 3*np.sin(t*1.25) + 6*balance)
        yaw = turn + np.deg2rad(5*np.sin(t*0.86) + 4*np.sin(t*1.4) + 7*balance)
        neck_tilt = 0.031*np.sin(t*0.95) - 0.033*balance
        wing_lift = 0.046*breeze + 0.111*(balance+flutter) - 0.062
        wing_open = -0.074+0.028*np.sin(3.34*t)+0.231*(balance+flutter)
        height = 0.727-0.008*balance
    movement(body, keys, {
        ("location", 0): 0.0023*np.sin(1.13*t) if caller else 0.0076*np.sin(2.31*t)*balance,
        ("location", 2): height + breath*0.0025,
        ("scale", 2): 1+breath*0.0043,
        ("rotation_euler", 0): 0.0087*breath,
        ("rotation_euler", 1): 0.006*np.sin(1.36*t),
    })
    movement(tail, keys, {
        ("rotation_euler", 0): 0.025*breeze-0.021*breath,
        ("rotation_euler", 2): 0.024*np.sin(t*0.73),
    })
    movement(throat, keys, {
        ("rotation_euler", 0): neck_tilt,
        ("rotation_euler", 1): 0.022*np.sin(t*0.56+1.3),
        ("rotation_euler", 2): 0.047*np.sin(t*0.86),
    })
    movement(head, keys, {
        ("rotation_euler", 0): pitch-0.38*gaze,
        ("rotation_euler", 1): 0.017*np.sin(t*1.21+0.63)+0.23*gaze,
        ("rotation_euler", 2): yaw+gaze,
    })
    for side, suffix in [(-1, "左翼"), (1, "右翼")]:
        wing_data, pivot, plumes = folded_wing(mats, pose, side)
        wing = part(collection, label+" · "+suffix, wing_data, body, pivot)
        wave = 0.74*np.sin(3.8*t+side) + 0.22*np.sin(10.27*t)
        wake = 0.7*np.cos(3.8*t+side) + 0.25*np.sin(9.7*t+side)
        feather_flow(wing, plumes, keys, wave, wake, False, spread)
        movement(wing, keys, {
            ("rotation_euler", 0): -wing_lift+0.007*np.sin(3.14*t+side),
            ("rotation_euler", 1): -side*0.73*wing_lift+0.003*breeze,
            ("rotation_euler", 2): side*wing_open+0.006*np.sin(2.9*t+side),
        })


SEGMENTS = ("肱骨", "尺桡骨", "腕掌", "指羽")
SPAN = (0.069, 0.303, 0.615, 0.854, 1.212)
SIDES = ((-1, ".L"), (1, ".R"))


def flight_skeleton(collection):
    """Four serial bends per wing; local X lifts, Y twists and Z sweeps."""
    old_active = bpy.context.view_layer.objects.active
    data = bpy.data.armatures.new("鹤翼 · 肩肘腕指")
    arm = part(collection, "展翼", data)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for sign, suffix in SIDES:
        chain = []
        for i, name in enumerate(SEGMENTS):
            bone = data.edit_bones.new(name+suffix)
            bone.head = (sign*SPAN[i], 0.102, 0.054)
            bone.tail = (sign*SPAN[i+1], 0.102, 0.054)
            bone.align_roll(Z)
            if chain:
                bone.parent = chain[-1]
                bone.use_connect = True
            chain.append(bone)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.objects.active = old_active
    return arm


def weight_wing(wing):
    points = np.empty(len(wing.data.vertices)*3, dtype=np.float32)
    wing.data.vertices.foreach_get("co", points)
    for sign, suffix in SIDES:
        x = points[::3]*sign
        # Broad overlaps keep the trailing edges continuous through a stroke.
        prior = (x > 0).astype(np.float32)
        for i, name in enumerate(SEGMENTS):
            group = wing.vertex_groups.new(name=name+suffix)
            width = (0.15, 0.13, 0.146, 0.0)[i]
            if width > 0:
                u = np.clip((x-SPAN[i+1])/(2*width)+0.5, 0, 1)
                after = u*u*(3-2*u)
            else:
                after = np.zeros_like(x)
            bins = np.rint((prior-after)*128)
            for k in np.unique(bins):
                if k > 0:
                    group.add(np.flatnonzero(bins == k).tolist(), float(k)/128, "REPLACE")
            prior = after
    modifier = wing.modifiers.new("展翼", "ARMATURE")
    modifier.use_deform_preserve_volume = True
    root = wing.vertex_groups.new(name="肩带")
    u = np.clip((np.abs(points[::3])-0.047)/0.133, 0, 1)
    bins = np.rint(u*u*(3-2*u)*128)
    for k in np.unique(bins):
        if k > 0:
            root.add(np.flatnonzero(bins == k).tolist(), float(k)/128, "REPLACE")
    modifier.vertex_group = root.name


def flying_action(index, frames, fps, body, rig, throat, head, feet, tail, wing, plumes):
    """Wingbeat shot at 72 fps, projected at 24. Feather tips lag the wrist."""
    from flight import elapsed

    keys = np.arange(0, frames+3, 2)
    t = elapsed((keys-frames)/fps)
    rng = Random(207+index)
    separation = {7: 0.239, 11: 0.153}.get(index, 0.0)
    offset = 2*pi*((index*0.618033989 + 0.18 + separation) % 1)
    frequency = rng.uniform(0.691, 0.828)
    phase = offset + 2*pi*frequency*t + 0.196*np.sin(0.89*t)
    glide = np.cos(2*pi*t/rng.uniform(4.6, 8.1) + 2*pi*((index*0.277+0.2) % 1))
    u = np.clip((glide+0.65)/0.91, 0, 1)
    amplitude = 0.041 + 0.959*u*u*(3-2*u)
    gust = np.sin(2.75*t+offset) + 0.36*np.sin(5.41*t-offset)
    dip = np.exp(-((t+0.05)/1.07)**2) if index == 7 else 0
    if plumes:
        wave = 0.66*amplitude*np.sin(phase-0.51) + 0.30*np.sin(11.84*t+offset)
        wake = 0.67*amplitude*np.cos(phase-0.51) + 0.28*np.cos(10.47*t-offset)
        feather_flow(wing, plumes, keys, wave, wake, True)
    movement(body, keys, {
        ("location", 2): -0.026*amplitude*np.sin(phase-0.25)+0.0042*gust,
        ("rotation_euler", 0): 0.021*amplitude*np.cos(phase)+0.009*gust,
        ("rotation_euler", 1): 0.017*np.sin(t*1.86+offset),
    })
    movement(throat, keys, {
        ("rotation_euler", 0): 0.037*amplitude*np.sin(phase)-0.010*gust-0.075*dip,
        ("rotation_euler", 2): 0.044*np.sin(0.66*t+offset),
    })
    movement(head, keys, {
        ("rotation_euler", 0): -0.076+0.061*np.sin(t*1.41+offset)-0.015*amplitude*np.sin(phase)-0.052*dip,
        ("rotation_euler", 2): 0.094*np.sin(t*0.85+offset*2),
    })
    movement(feet, keys, {
        ("rotation_euler", 0): 0.021*amplitude*np.sin(phase-0.49)+0.008*gust,
        ("rotation_euler", 2): 0.023*np.sin(t*0.93-offset),
    })
    movement(tail, keys, {
        ("rotation_euler", 0): 0.061*amplitude*np.sin(phase-0.63)+0.029*gust,
        ("rotation_euler", 2): 0.057*np.sin(t*1.09+offset),
    })
    channels = {}
    for sign, suffix in SIDES:
        p = phase+sign*(0.018+0.026*np.sin(t*1.94+offset))
        lift = amplitude*np.maximum(0, np.cos(p))
        tremor = np.sin(10.3*t + sign*offset) + 0.54*np.sin(15.8*t+offset)
        flap = (
            4 + amplitude*(33*np.sin(p)+2.6*np.sin(2*p)) + sign*1.75*gust,
            2 + amplitude*40*np.sin(p-0.28) + 1.33*gust,
            -1 + amplitude*47*np.sin(p-0.59) - 8*lift + 1.65*gust,
            4 + amplitude*54*np.sin(p-1.00) - 12*lift + 2.25*gust + 1.33*tremor,
        )
        twist = (
            amplitude*2*np.cos(p),
            amplitude*4*np.cos(p-0.12),
            amplitude*11*np.cos(p-0.33),
            amplitude*16*np.cos(p-0.56)+1.48*tremor,
        )
        sweep = (
            -5*lift,
            9*lift + amplitude*1.4*np.sin(p),
            -11*lift,
            -13*lift + 1.09*tremor,
        )
        for i, name in enumerate(SEGMENTS):
            bone = rig.pose.bones[name+suffix]
            bone.rotation_mode = "XYZ"
            path = bone.path_from_id("rotation_euler")
            for axis, (angles, mirror) in enumerate(((flap, 1), (twist, sign), (sweep, sign))):
                relative = angles[i] - (angles[i-1] if i else 0)
                channels[path, axis] = np.deg2rad(relative*mirror)
    movement(rig, keys, channels)


def build(perches, frames, fps):
    """Place the two standing birds and return the eighteen moving flock roots."""
    flock = bpy.data.collections.new("08  瑞鹤 ｜ 二立 · 十八翔")
    bpy.context.scene.collection.children.link(flock)
    mats = crane_materials()
    for pose, point in zip(("turn", "call"), perches):
        perched(flock, mats, point, pose, frames, fps)
    first_rig = flight_skeleton(flock)
    roots = []
    for index in range(18):
        detail = index < 2
        if index in (0, 2):
            tail_mesh = rectrices(mats, detail, True)
            leg_mesh = legs(mats, "flight", detail)
            neck_mesh, base, endpoint, turn, pitch = plumage(mats, "flight", detail)
            skull = head_parts(mats, detail, False)
        if index <= 2:
            wing_mesh, plumes = flight_wings(mats, detail, index == 0)
            wing_template = part(flock, "展翼", wing_mesh)
            weight_wing(wing_template)
        label = f"飞鹤 {index+1:02d}"
        root = part(flock, label)
        roots.append(root)
        body = part(flock, label+" · 胸腹", parent=root)
        size = 1.0+0.032*sin(index*1.785)
        body.scale = (size,)*3
        feet = part(flock, label+" · 足", leg_mesh, body)
        feet.scale.x = 1+0.19*sin(index*1.49)
        tail = part(flock, label+" · 尾", tail_mesh, body, (0, -0.175, -0.023))
        tail.scale.x = 1+0.14*sin(index*0.89)
        throat = part(flock, label+" · 颈", neck_mesh, body, base)
        head, _ = mount_head(flock, throat, endpoint, skull, label)
        plumage_controls(throat, head, turn, pitch, True)
        rig = first_rig if index == 0 else first_rig.copy()
        if index:
            flock.objects.link(rig)
        rig.name = label+" · 骨骼"
        rig.parent = body
        rig.display_type = "WIRE"
        wing = wing_template if index <= 2 else wing_template.copy()
        if wing != wing_template:
            flock.objects.link(wing)
        wing.name = label+" · 双翼"
        wing.parent = body
        wing.modifiers["展翼"].object = rig
        flying_action(index, frames, fps, body, rig, throat, head, feet, tail, wing, plumes)
    return roots
