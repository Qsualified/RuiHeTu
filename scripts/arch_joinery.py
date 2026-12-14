"""柱、阑额、铺作与隔扇。The bracket templates are laid out in 材分 (vol. IV)."""

from math import cos, sin, pi, tau, sqrt
from mathutils import Vector

from arch_geometry import Mesh, repeat, blossom


def _vine(g, project, span, size):
    """A green scrolled stem, drawn along a painted beam face."""
    branch = []
    for i in range(27):
        t = i/26
        x = t*span
        v = .044*size*sin(tau*t)
        r = (.002+.006*sin(pi*t))*size
        branch.append((project(x, v-r, 0), project(x, v+r, 0)))
    g.polygon([a for a,b in branch]+[b for a,b in reversed(branch)], "ocher")
    for i in range(6):
        t = .09+.155*i
        x = t*span
        v = .044*size*sin(tau*t)
        side = (-1 if i%2 else 1)
        length = .111*size-side*v
        outline = []
        for j in range(13):
            f = j/12
            dx = (.083*f+.043*sin(pi*f))*span
            dz = side*length*(1-cos(pi*f))*.5
            r = span*(.016*sin(pi*f)+.008*sin(2*pi*f))
            outline.append((project(x+dx-r, v+dz, .001), project(x+dx+r, v+dz, .001)))
        g.polygon([a for a,b in outline] + [b for a,b in reversed(outline)], "teal")
    for i,side in ((.27,1),(.73,-1)):
        center = project(i*span, side*.052*size, .003)
        right = Vector(project(i*span+.056*size, side*.052*size,.003))-Vector(center)
        if right.x*(project(i*span,0,.004)[1]-center[1]) > 0:
            right.negate()
        blossom(g, center, right, (0,0,.055*size), ("ocher","blue","line"), 6)


def _dou(g, x, r, z, kind):
    # width, depth, height, bevel run.  Raised cheeks flank the timber mortises.
    w, d, h, cut = {"lu": (32, 32, 20, 4), "corner": (36, 36, 20, 4),
                    "cross": (16, 18, 10, 2), "san": (16, 14, 10, 2),
                    "qi": (16, 16, 10, 2)}[kind]
    axial = kind in {"cross", "lu", "corner"}
    wood = "red" if kind in {"corner", "lu"} else "jade"
    layers = ((0, cut), (h*.09, cut*.65), (h*.40, 0), (h*.60, 0))
    rings = []
    for a, k in layers:
        dx, dy = w/2-k, d/2-k
        cutback = .34 if axial else .23
        rings.append([(x+u, -r+v, z+a) for u,v in (
            (-dx+cutback,-dy),(dx-cutback,-dy),(dx,-dy+cutback),(dx,dy-cutback),
            (dx-cutback,dy),(-dx+cutback,dy),(-dx,dy-cutback),(-dx,-dy+cutback))])
    g.loft(rings, wood)
    for side in (-1, 1):
        if axial:
            for s in (-1, 1):
                g.box((x+s*(w+10)/4, -r+side*(d+10)/4, z+0.8*h),
                      ((w-10)/2, (d-10)/2, h*.4), wood)
        else:
            g.box((x, -r+side*(d+10)/4, z+0.8*h), (w, (d-10)/2, h*.4), wood)
    mat = "teal" if wood == "jade" else "ocher"
    g.box((x, -r, z+.46*h), (w+.067, d+.067, h*.065), mat)


def _carved(g, bottom, top, offset, z, material, radial=False, trim=True, half=5):
    """Profile with faceted 卷杀, a coloured 叠晕 band and slim raised 粉线."""
    shape = bottom + list(reversed(top))
    def surface(axis, path):
        if radial:
            return [(axis, -a, z+b) for a, b in path]
        return [(a, -offset+axis, z+b) for a, b in path]

    # A narrow chamfer follows the axe-cut end and presents a glint to grazing light.
    low = min(a for a,b in shape)
    high = max(a for a,b in shape)
    offset_path = [(a+(.29 if a==low else -.29 if a==high else 0), b+.28) for a,b in bottom]
    offset_path.extend((a+(.29 if a==low else -.29 if a==high else 0), b-.28)
                       for a,b in reversed(top))
    g.loft([surface(half, offset_path), surface(half-.30, shape),
            surface(.30-half, shape), surface(-half, offset_path)], material)
    if not trim:
        return
    edge = "blue" if material == "red" else "jade"
    for side in (-1, 1):
        for start, end, pigment in ((.38, 1.84, edge), (1.84, 2.38, "teal"), (2.38, 2.72, "line")):
            lip = [(a+(.35 if a==low else -.35 if a==high else 0), b) for a,b in bottom]
            lo = surface(side*(half+.027), [(a, b+start) for a, b in lip])
            hi = surface(side*(half+.027), [(a, b+end) for a, b in lip])
            for a, b, c, d in zip(lo, lo[1:], hi, hi[1:]):
                g.polygon((a, b, d, c) if side < 0 else (a, c, d, b), pigment)


def _gong(g, length, r, z, kind, decorated):
    # 宋式面宽十五、厚十。栱端自上留六，下杀九。泥道/瓜子/慢/令/华栱。
    n, step = {"ni": (4, 3.5), "gua": (4, 4), "man": (4, 3),
               "ling": (5, 4), "hua": (4, 4)}[kind]
    h = length/2
    right = [(h-step*(n-j), 9*(j/n)**2) for j in range(n+1)]
    bottom = [(-x, v) for x, v in reversed(right)] + right
    top = [(-h, 15), (6-h, 15), (7-h, 12.6), (-5, 12.6), (-4, 15),
           (4, 15), (5, 12.6), (h-7, 12.6), (h-6, 15), (h, 15)]
    if kind == "hua":
        _carved(g, bottom, [(-h, 15), (h, 15)], 0, z, "red", True, decorated)
    else:
        _carved(g, bottom, top, r, z, "red" if kind != "man" else "blue", False, decorated)
        if decorated:
            for direction in (-1,1):
                x = h*.571*direction
                petal = 4 if kind=="man" else 8 if kind=="ling" else 6
                size = 2.84 if kind=="man" else 3.68
                hue = {"ni":"jade", "gua":"blue", "ling":"jade", "man":"cinnabar"}[kind]
                blossom(g, (x,-r-5.078,z+7.59), (size,0,0), (0,0,size*.811),
                        ("teal" if kind=="man" else "ocher", hue, "line"), petal)
                for sign in (-1,1):
                    leaf = [(.2,.45),(.39,1.23),(.56,1.05),(.76,1.66),
                            (.61,.23),(.46,.15),(.39,.76)]
                    g.polygon([(direction*(7+12.7*a),-r-5.061,z+7.56+sign*2.07*b)
                               for a,b in leaf], "teal")
        for x in (6.5-h, h-6.5):
            _dou(g, x, r, z+15, "san")
        _dou(g, 0, r, z+15, "qi" if kind == "ling" else "cross")


def _branch(g, n, decorated, secondary=False):
    for j in range(n+1):
        z = 12 + 21*j
        r = j * 30
        if not (secondary and j == 0):
            if j == n:
                _gong(g, 72, r, z, "ling", decorated)
                # 耍头的鹊台只露出撩檐方外侧。
                bottom = [(r-21, -5.8), (r+18, -5.8), (r+25, -3.8)]
                top = [(r-21, 15), (r+12, 15), (r+19, 11), (r+25, 10)]
                _carved(g, bottom, top, 0, z, "blue", True, decorated)
            else:
                _gong(g, 62, r, z, "ni" if j == 0 else "gua", decorated)
                _gong(g, 92, r, z+21, "man", decorated)
        if j == n:
            break
        if j < max(n-2, 1):
            _gong(g, (r+36)*2, 0, z, "hua", decorated)
            if j == 0 and not secondary:
                _dou(g, 0, -30, z+15, "cross")
                _gong(g, 72, -30, z+21, "ling", False)
                g.box((0, 30, z+49.5), (72, 10, 15), "brown")
        else:
            # Double down-ang, inclining into the roof; the chamfered beak
            # projects 23 fen past the next seat. The first sits on 华头子.
            end = r+30
            bottom = [(r-76, 40), (r-5, 6), (end+22.8, -9)]
            top = [(r-76, 57), (r+2, 20), (end-11, 15.1), (end+6, 15),
                   (end+15, 5), (end+22.8, -6.2)]
            _carved(g, bottom, top, 0, z, "red", True, decorated)
            if decorated:
                for s in (-1,1):
                    blossom(g,(s*5.08,-end-6,z+4), (0,s*4.8,0), (0,0,4.35),
                            ("ocher","jade","line"), 6)
                    g.polygon([(s*5.075,-end-a,z+b) for a,b in
                               ((8,9),(11,8),(17,.55),(15.75,.22),(11,6.3))], "teal")
            if j == n-2:
                _carved(g, [(r-13, -2), (r+1, -2), (r+5, 0), (r+9, 4)],
                        [(r-13, 13), (r+9, 8)], 0, z, "blue", True, False, 4.79)
        _dou(g, 0, r+30, z+15, "cross")


def _bracket(tier, corner):
    g = Mesh()
    _dou(g, 0, 0, 0, "corner" if corner else "lu")
    _branch(g, tier.jumps, tier.hall)
    if corner:
        for angle, stretch in ((pi/2, 1.0), (pi/4, sqrt(2))):
            k = len(g.verts)
            _branch(g, tier.jumps, tier.hall, True)
            if stretch > 1:
                r = tier.jumps * 30
                _carved(g, [(r-42, 23), (r+25, 0)], [(r-42, 38), (r, 26), (r+25, 5)],
                        0, tier.top-33, "red", True, tier.hall)
            for i in range(k, len(g.verts)):
                x, y, z = g.verts[i]
                g.verts[i] = (x*cos(angle)-y*stretch*sin(angle),
                              x*sin(angle)+y*stretch*cos(angle), z)
    g.verts[:] = [tuple(v*tier.fen for v in p) for p in g.verts]
    return g


def _rise(tier, x, extent):
    return tier.spring * (abs(x) / extent)**2


def _columns(tier, group):
    g = Mesh()
    for x in tier.xcols:
        for y in tier.ycols:
            if abs(x) != tier.xcols[-1] and abs(y) != tier.ycols[-1]:
                continue
            if tier.walk and x > 0:
                continue
            r = tier.radius
            floor = tier.floor
            rise = _rise(tier, x, tier.xcols[-1]) if abs(y) == tier.ycols[-1] else _rise(tier, y, tier.ycols[-1])
            h = tier.column + rise - floor
            lean = min(0.06, h*.01)
            dx = -lean * x / tier.xcols[-1] if not tier.walk and abs(x)==tier.xcols[-1] else 0
            dy = -lean * y / tier.ycols[-1] if abs(y)==tier.ycols[-1] else 0
            g.box((x, y, floor+.11*r), (3.06*r, 3.06*r, .22*r), "limestone")
            g.lathe([(x, y, floor+a*r, b*r) for a, b in (
                (.20, 1.48), (.27, 1.48), (.33, 1.37), (.39, 1.35), (.49, 1.23),
                (.51, 1.15), (.60, 1.20), (.65, 1.19), (.69, 1.12))], "limestone", 24)
            g.lathe([(x, y, floor+a*r, b*r) for a, b in (
                (.69, 1.14), (.79, 1.14), (.83, 1.08), (.92, 1.02))], "brown", 24)
            levels = [(r*.89, 1), (h*.56, 1), (h*.76, .992), (h*.88, .971),
                      (h-.3*r, .916), (h-.20*r, .906)]
            g.lathe([(x+dx*a/h, y+dy*a/h, floor+a, b*r) for a, b in levels], "pillar",
                    40 if tier.hall else 20)
            # Column head, foot and fine painted encircling bands.
            for a, b, lo, hi, mat in (
                (.89*r, 1.04*r, 1.028, 1.028, "red"),
                (1.02*r, 1.075*r, 1.032, 1.032, "ocher"),
                (h-2.44*r, h-2.33*r, 1.022, 1.027, "blue"),
                (h-2.33*r, h-2.28*r, 1.027, 1.027, "line"),
                (h-2.28*r, h-1.87*r, 1.024, 1.048, "jade"),
                (h-1.87*r, h-1.78*r, 1.048, 1.06, "ocher")):
                g.lathe([(x+dx*c/h, y+dy*c/h, floor+c, m*r) for c, m in ((a, lo), (b, hi))],
                        mat, 24)
            if tier.hall:
                for j in range(16):
                    a, b = j*tau/16, (j+1)*tau/16
                    pts = []
                    for ang, t in ((a, 2.08), ((a+b)/2, 2.27), (b, 2.08), ((a+b)/2, 1.91)):
                        pts.append((x+dx*(h-t*r)/h+r*1.053*cos(ang),
                                    y+dy*(h-t*r)/h+r*1.053*sin(ang), floor+h-t*r))
                    g.polygon(pts, "teal")
    g.object(group, tier.name+" · 梭柱侧脚与柱础")


def _frieze(g, x0, x1, y, z0, z1, u, detail):
    width = x1 - x0
    # 阑额, 普拍方. The polychrome border follows the slope of the beam.
    def level(x):
        return z0 + (z1-z0) * (x-x0) / width
    for z, d, h, mat in ((-.56, .42, .60, "red"), (-.128, .61, .256, "brown"),
                          (-.21, .623, .042, "cinnabar"), (-.042, .629, .041, "jade"),
                          (-.856, .45, .055, "brown")):
        g.beam((x0, y, z0+z*u), (x1, y, z1+z*u), d*u, h*u, mat)
    for sign in (-1, 1):
        yy = y + sign*.211*u
        for z, h, mat in ((-.324, .10, "blue"), (-.350, .037, "teal"),
                          (-.377, .015, "line"), (-.782, .102, "blue"),
                          (-.751, .042, "teal"), (-.721, .013, "line")):
            g.beam((x0, yy, z0+z*u), (x1, yy, z1+z*u), .005*u, h*u, mat)
        if detail:
            for x, direction in ((x0, 1), (x1, -1)):
                for margin, material in ((0, "line"), (.029, "jade"), (.083, "teal")):
                    pts = []
                    for a, b in ((.30, -.15), (.71, -.15), (.93, -.115), (.98, -.058),
                                 (1.13, 0), (.98, .058), (.93, .115), (.71, .15), (.3, .15)):
                        xx = x + direction * u * (a - margin)
                        pts.append((xx, yy+sign*u*(.005+margin*.022), level(xx)+u*(-.548+b*(1-margin*4))))
                    g.polygon(pts if sign*direction < 0 else pts[::-1], material)
                def project(a, b, depth):
                    xx = x+direction*(1.18*u+a)
                    return (xx, yy+sign*u*(.004+depth), level(xx)-.547*u+b)
                _vine(g, project, width*.5-1.41*u, u)
            xx = (x0+x1)*.5
            blossom(g, (xx, yy+sign*.005*u, level(xx)-.55*u), (-sign*.158*u,0,0),
                    (0,0,.152*u), ("ocher","teal","blue"), 8)


def _facade(tier, group, side):
    g = Mesh()
    scale = tier.scale
    columns = tier.ycols if side else tier.xcols
    extent = columns[-1]
    y = -(tier.xcols if side else tier.ycols)[-1] + .05
    for a, b in zip(columns, columns[1:]):
        za = tier.column + _rise(tier, a, extent)
        zb = tier.column + _rise(tier, b, extent)
        _frieze(g, a, b, y, za, zb, scale, tier.hall)
        soffit = []
        for j in range(tier.jumps+1):
            r = tier.pitch*j
            start = a - (r+.16 if not tier.walk and a == -extent else 0)
            end = b + (r+.16 if not tier.walk and b == extent else 0)
            h = (12+21*j+(21 if j==tier.jumps else 42))*tier.fen
            width = (19 if j==tier.jumps else 10)*tier.fen
            height = 15*tier.fen
            g.beam((start, y-r, za+h+height/2), (end, y-r, zb+h+height/2),
                   width, height, "red" if j == tier.jumps else "blue")
            g.beam((start, y-r, za+h+.035*scale), (end, y-r, zb+h+.035*scale),
                   width+.006, .026*scale, "ocher" if j==tier.jumps else "teal")
            soffit.append([(start,y-r,za+h+height), (end,y-r,zb+h+height),
                           (end,y-r,zb+h+height+.045), (start,y-r,za+h+height+.045)])
        g.loft(soffit, "brown")
        # The inclined boarding above the column line separates the hidden roof
        # frame from the projecting brackets without flattening their shadows.
        fill = (tier.top+5)*tier.fen
        g.beam((a, y+.117, za+fill/2), (b, y+.117, zb+fill/2), .105, fill+.014, "brown")
    rot = pi/2 if side else 0
    obj = g.object(group, tier.name+" · 阑额与罗汉方", bevel=.0015)
    obj.rotation_euler[2] = rot
    repeat(obj, group, (0, 0, 0), rot+pi)


def _stations(tier, group):
    modules = {}
    for side in ([False] if tier.walk else [False, True]):
        grid = tier.ycols if side else tier.xcols
        y = -(tier.xcols if side else tier.ycols)[-1] + .05
        places = []
        for a, b in zip(grid, grid[1:]):
            divisions = 3 if b-a > 5.35 else 2
            for j in range(divisions):
                x = a + j*(b-a)/divisions
                corner = a == -grid[-1] and j == 0 and not tier.walk
                if corner:
                    x += .05
                places.append((x, corner))
        for turn in (0, pi):
            angle = turn + (pi/2 if side else 0)
            for x, corner in places:
                if tier.walk and turn == pi:
                    x = -x
                loc = (x*cos(angle)-y*sin(angle), x*sin(angle)+y*cos(angle),
                       tier.column+_rise(tier, x, grid[-1]))
                theta = angle-pi/2 if corner else angle
                if corner not in modules:
                    name = tier.name+" · "+("转角" if corner else "檐下")+"铺作"
                    obj = _bracket(tier, corner).object(group, name, dust=.147 if tier.hall else 0)
                    obj.location = loc
                    obj.rotation_euler[2] = theta
                    modules[corner] = obj
                else:
                    repeat(modules[corner], group, loc, theta)


def _screens(tier, group, side):
    scale = tier.scale
    columns = tier.ycols if side else tier.xcols
    setback = {"upper": 0.12, "wing": 1.58, "tower": 1.1, "child": 0.6}[tier.kind]
    y = -(tier.xcols if side else tier.ycols)[-1] + setback
    g = Mesh()
    bottom = tier.floor + .13*scale
    levels = ([(bottom, 16.2, True), (21.70, 23.68, False)] if tier.kind=="upper"
              else [(bottom, tier.column - .89*scale, True)])
    for i, (a, b) in enumerate(zip(columns, columns[1:])):
        left = a + (setback if i==0 else 0)
        right = b - (setback if i==len(columns)-2 else 0)
        w = right - left
        mid = (left+right)/2
        g.box((mid, y+.14, (bottom+tier.column)/2), (w,.24,tier.column-bottom+.12), "brown")
        for floor, top, lower in levels:
            h = top - floor
            n = max(2, round(w / (.92*scale)))
            width = w/n
            for j in range(n):
                x = left+(j+.5)*width
                inset = floor + (.38 if lower else .13)*h
                end = top - .1*scale
                paper = "window" if abs(mid)<.1 or (i+j)%5==1 else "dusk"
                g.box((x, y-.021, (inset+end)/2), (width, .068, end-inset), paper)
                g.box((x-width*.5, y-.084, (floor+top)/2), (.09*scale,.15,h), "red")
                if lower:
                    g.box((x, y-.043, floor+.19*h), (width-.055,.119,.38*h), "red")
                    g.box((x, y-.108, floor+.183*h), (width-.184*scale,.028,.265*h), "brown")
                    g.box((x, y-.125, floor+.183*h), (width-.23*scale,.018,.24*h), "red")
                for z in (floor, inset, top):
                    g.box((x, y-.091, z), (width,.15,.125*scale), "cinnabar" if z==inset else "red")
                    g.box((x, y-.168, z-.026*scale), (width,.012,.014*scale), "ocher")
                for k in range(1, 6):
                    g.box((x+(k/6-.5)*width, y-.069, (inset+end)/2),
                          (.027*scale,.035,end-inset), "brown")
                for k in range(1, 6 if lower else 4):
                    z = inset+(end-inset)*k/(6 if lower else 4)
                    g.box((x, y-.085, z), (width,.034,.033*scale), "brown")
                if tier.hall:
                    for z in (inset+.20*scale, end-.13*scale):
                        for k in (1, 3, 5):
                            u = x+(k/6-.5)*width
                            g.tube([(u+.13*width*cos(t*pi/2),y-.102,z+.12*width*sin(t*pi/2))
                                    for t in range(5)], .014, "red", 5)
    obj = g.object(group, tier.name+" · 朱格子纱障")
    rot = pi/2 if side else 0
    obj.rotation_euler[2] = rot
    repeat(obj, group, (0, 0, 0), rot+pi)


def frame(tier, group):
    _columns(tier, group)
    _stations(tier, group)
    for side in ([False] if tier.walk else [False, True]):
        _facade(tier, group, side)
        if tier.kind not in {"lower", "walk"}:
            _screens(tier, group, side)
    g = Mesh()
    for x in tier.xcols[:-1] if tier.walk else tier.xcols:
        g.box((x, 0, tier.column+.38*tier.scale),
              (.33*tier.scale, 2*tier.ycols[-1]+.08, .59*tier.scale), "red")
    if tier.kind == "lower":
        g.box((0, 0, tier.fang+.06), (2*tier.xcols[-1], 2*tier.ycols[-1], .12), "brown")
    elif not tier.walk:
        g.box((0, 0, tier.fang+.03), (2*tier.xcols[-1], 2*tier.ycols[-1], .13), "brown")
    g.object(group, tier.name+" · 梁栿平棊")
