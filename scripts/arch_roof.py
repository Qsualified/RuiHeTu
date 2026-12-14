"""Physical rolls, pan tiles, flower ends, flying rafters and laminated ridges."""

from math import ceil, cos, copysign, pi, sin, sqrt, tau
from random import Random

from mathutils import Vector

from arch_geometry import Mesh, repeat, blossom


def _pair(g, tier, group, name, side):
    obj = g.object(group, tier.name+" · "+name)
    angle = pi/2 if side else 0
    obj.rotation_euler[2] = angle
    repeat(obj, group, (0, 0, 0), pi+angle)


def _deck(g, tier, span, side):
    u = tier.scale
    n = ceil(span*2 / .51)
    rows = ceil(tier.run / .44)
    rings = []
    for j in range(rows+1):
        t = tier.run*j/rows
        radius = span if tier.walk else max(.004, span-t)
        xs = [radius*(2*i/n - 1) for i in range(n+1)]
        top = [tier.point(x, t, -.024*u, side) for x in xs]
        bottom = [tier.point(x, t, -.176*u, side) for x in reversed(xs)]
        rings.append(top+bottom)
    g.loft(rings, "brown")
    # Thin jointed plaster key between boards and the ceramic beds.
    for j in range(rows):
        g.loft([[tuple((x, y, z+.012*u)) for x, y, z in ring[:n+1]]
                for ring in rings[j:j+2]], "bed", caps=False, closed=False)


def _cornice(g, tier, span, side):
    u = tier.scale
    n = ceil(span*2/.31)
    # 燕颔版、狼牙版、大小连檐 and the outer bearing over 橑檐方.
    for t, z, d, h, mat in ((.037, -.090, .104, .143, "brown"),
                            (.01, -.094, .098, .032, "ocher"),
                            (.015, -.163, .121, .046, "jade"),
                            (.035, -.198, .047, .028, "line"),
                            (.572, -.334, .131, .154, "cinnabar"),
                            (.538, -.364, .085, .036, "ocher"),
                            (tier.inset/u, -.60, .30, .085, "red")):
        r = span if tier.walk else span - max(0, t*u)
        g.loft([[tier.point(r*(2*i/n-1), (t+v*d)*u, (z+w*h)*u, side)
                 for v, w in ((-.5,-.5), (.5,-.5), (.5,.5), (-.5,.5))]
                for i in range(n+1)], mat)
    # Wedges over the outer bearing follow the upward sweep of the corner rafters.
    rings = []
    extent = tier.ycols[-1] if side else tier.xcols[-1]
    r = span if tier.walk else span - tier.inset
    for i in range(n+1):
        x = r*(2*i/n-1)
        px, py, top = tier.point(x, tier.inset, -.53*u, side)
        bottom = tier.fang + tier.spring*min(1,abs(x)/extent)**2 - .046*u
        rings.append([(px, py+v*.127*u, z) for v,z in
                      ((-1,bottom), (1,bottom), (1,top), (-1,top))])
    g.loft(rings, "brown")


def _rafters(g, tier, span, side):
    u = tier.scale
    n = round(2*span/(.285*u))
    for i in range(n):
        x = span*(2*(i+.5)/n - 1)
        corner = 1.18*(tier.overhang+.30*u)
        fan = 0 if tier.walk else copysign(max(0, 1-(span-abs(x))/corner), x)
        fly = [tier.point(x-t*fan, t, -.259*u, side) for t in (0.05*u, .755*u, 1.6*u)]
        for a, b in zip(fly, fly[1:]):
            g.beam(a, b, .147*u, .176*u, "jade" if i % 2 else "blue")
        # Square flying rafter with a pale painted end in front of round common rafter.
        xy, yz, zz = fly[0]
        g.box((xy, yz-.015*u, zz), (.145*u,.034*u,.163*u), "red")
        g.box((xy, yz-.038*u, zz), (.104*u,.016*u,.109*u), "ocher")
        g.box((xy, yz-.048*u, zz), (.077*u,.014*u,.08*u), "blue")
        if tier.hall:
            blossom(g,(xy,yz-.056*u,zz),(.034*u,0,0),(0,0,.035*u),("teal","line"),4)
        path = [tier.point(x-t*fan, t, -.464*u, side)
                for t in (.632*u, tier.inset, (tier.inset+tier.overhang)/2, tier.overhang+.30*u)]
        g.tube(path, .096*u, "jade" if i%2 else "red", 10)
        start, forward = Vector(path[0]), (Vector(path[1])-Vector(path[0])).normalized()
        g.tube([start-.009*u*forward, start-.033*u*forward], [.090*u, .081*u], "line", 12)
        g.tube([start-.033*u*forward, start-.040*u*forward], .067*u, "blue", 10)
        xaxis = forward.cross(Vector((0,0,1))).normalized()
        zaxis = xaxis.cross(forward)
        blossom(g,start-.042*u*forward,xaxis*.057*u,zaxis*.057*u,("ocher","cinnabar","line"),6)


def _flower(g, tier, side, x, pitch):
    """Lotus roundel with eight lobes pressed into the eaves tile."""
    center = Vector(tier.point(x, -.112*tier.scale, .056*tier.scale, side))
    radius = .299*pitch
    n = 40 if tier.hall else 20
    angles = [tau*j/n for j in range(n)]
    rings = []
    for scale, relief, height in ((.94, -1.34, 0), (1, -.33, 0), (1, .09, 0), (.95, .15, 0),
                                  (.82, .15, 0), (.79, .041, 0), (.666, .038, .094),
                                  (.512, .084, .146), (.36, .037, .086), (.269, .172, 0),
                                  (.219, .201, 0), (.17, .127, 0), (.085, .174, 0)):
        ring = []
        for a in angles:
            lobe = .5+.5*cos(8*a)
            r = radius*(scale+height*lobe)
            ring.append((center.x+r*cos(a), center.y-radius*(relief+height*lobe),
                         center.z+r*sin(a)+.036*tier.scale*max(0,-relief)))
        rings.append(ring)
    g.loft(rings[:6], "ridge", True, False)
    g.loft(rings[5:10], "tile", True, False)
    g.loft(rings[9:], "ridge", True, False)
    g.polygon(rings[0][::-1], "ridge")
    g.polygon(rings[-1], "tile")
    if tier.hall:
        # Small moulded beads on the broad outer rim.
        for j in range(16):
            a = tau*j/16
            u0 = center.x+.887*radius*cos(a)
            v0 = center.z+.887*radius*sin(a)
            g.loft([[(u0+r*radius*cos(k*tau/6),center.y-d*radius,v0+r*radius*sin(k*tau/6))
                     for k in range(6)] for r,d in ((.047,.143),(.028,.181))],
                   "tile", True)


def _courses(tier, spacing):
    t = 0.0
    steps = [t]
    while t < tier.run:
        slope = (tier.z(t+spacing)-tier.z(t))/spacing
        t = min(tier.run, t+spacing/sqrt(1+slope*slope))
        steps.append(t)
    return steps


def _ceramics(tier, group, span, side):
    # Main rolls are ~6.5 cun across. The flanking gap is the width of one roll.
    count = round(2*span / (.402 if tier.hall else .318))
    pitch = 2*span/count
    radius = .25*pitch
    t_roll = _courses(tier, .402 if tier.hall else .348)
    t_pan = _courses(tier, .299 if tier.hall else .268)
    g = Mesh()
    drips = Mesh()
    rime = Mesh()
    cold = Random(1126+count)
    rng = Random(318+count)
    palette = ("tile", "tile", "tile", "tile", "pale", "darktile")
    arcs = 8 if tier.hall else 5
    arc = [(-cos(pi*j/arcs), sin(pi*j/arcs)) for j in range(arcs+1)]
    for i in range(count):
        x = -span+(i+.5)*pitch
        limit = tier.run if tier.walk else min(tier.run, span-abs(x)+.032)
        _flower(drips, tier, side, x, pitch)
        joints = [v+rng.uniform(-.011,.011) for v in t_roll[1:-1]]
        for a, b in zip([0]+joints, joints+[tier.run]):
            if a >= limit:
                break
            end = min(limit, b+.012)
            lip = min(.016, .31*(end-a))
            r = radius*rng.uniform(.980, 1.020)
            rings = []
            for t, q in ((a-.004, .907), (a+lip*.5, 1.065), (a+lip*1.55, 1.046), (end, .932)):
                ring = [tier.point(x+dx*q*r, t, .045*tier.scale+dz*q*r, side)
                        for dx, dz in arc]
                rings.append(ring)
            g.loft(rings, rng.choice(palette), True, False, False)
            if tier.hall and cold.random()<.24 and end-a>.09:
                # Fine crystals collect in broken bands just behind a raised lip.
                j = cold.randint(1,5)
                p = Vector(rings[1][j])
                edge = Vector(rings[1][j+1])-p
                up = Vector(rings[2][j])-p
                normal = edge.cross(up).normalized()
                for _ in range(cold.randint(6,19)):
                    center = p+edge*cold.uniform(.01,.97)+up*cold.uniform(.02,.54)
                    w = cold.uniform(.0016,.0063)
                    pair = edge.normalized()*w
                    axis = up.normalized()*w*.53
                    top = center+normal*(.42*w)
                    ring = [center-pair,center-axis,center+pair,center+axis]
                    for k in range(4):
                        rime.polygon([ring[k],ring[(k+1)%4],top],"rime")
    if tier.hall:
        _pair(rime, tier, group, "凝霜", side)
    _pair(g, tier, group, "分陇筒瓦", side)
    _pair(drips, tier, group, "八出莲华当", side)
    g = Mesh()
    for i in range(0 if tier.walk else 1, count+1 if tier.walk else count):
        x = -span+i*pitch
        limit = tier.run if tier.walk else min(tier.run, span-abs(x)+.035)
        profile = [(-.386, .072), (-.23, .023), (0, 0), (.23,.023), (.386,.072)]
        if tier.walk and i == 0:
            profile = profile[2:]
        elif tier.walk and i == count:
            profile = profile[:3]
        for a, b in zip(t_pan, t_pan[1:]):
            if a >= limit:
                break
            end = min(limit, b+.018)
            t0 = -.092*tier.scale if a == 0 else a-.001
            lip = min(.009, .33*(end-t0))
            rings = [[tier.point(x+dx*pitch, t, (h+dz)*tier.scale, side) for dx,h in profile]
                     for t, dz in ((t0, -.013), (t0+lip, .016), (end, -.006))]
            g.loft(rings, rng.choice(palette), True, False, False)
            if a == 0:
                g.loft([[tier.point(x+dx*pitch, t0+dt, (h+dz)*tier.scale, side)
                         for dx,h in profile] for dt,dz in ((.047,-.054),(-.003,-.047),(.001,-.012))],
                       "ridge", True, False, False)
    _pair(g, tier, group, "仰瓪瓦与重唇", side)
    return pitch


def _ridge(tier, group):
    g = Mesh()
    w = tier.w if tier.walk else tier.w-tier.d+.13
    u = tier.scale
    n = {"upper": 37, "wing": 29, "tower": 23, "child": 13, "walk": 9}[tier.kind]
    length = max(8, ceil(2*w/.56))
    xs = [w*(2*i/length-1) for i in range(length+1)]
    h = tier.ridge_height
    base = tier.eave+tier.rise
    heights = [base+(0 if tier.walk else .125*h*(x/w)**4) for x in xs]
    mortar = tier.z(tier.run-.277*u)-.028*u
    g.loft([[(x, -.267*u, mortar), (x, .267*u, mortar),
             (x, .252*u, z+.10*h), (x, -.252*u, z+.10*h)]
            for x,z in zip(xs,heights)], "ridge")
    for dz, height, width, material in ((-.07, .205, .286, "ridge"),
                                         (.135, .046, .304, "white"),
                                         (.181, .048, .28, "pale"),
                                         (.797, .047, .205, "white"),
                                         (.844, .046, .218, "ridge")):
        g.loft([[(x, sy*width*u, z+h*(dz+height*high)) for sy,high in
                  ((-1,0),(1,0),(1,1),(-1,1))]
                 for x, z in zip(xs, heights)], material)
    g.loft([[(x, s*u*w0, z+v*h) for s,w0,v in
             ((-1,.212,.22), (1,.212,.22), (1,.169,.81), (-1,.169,.81))]
            for x,z in zip(xs,heights)], "bed")
    firing = Random(372)
    for j in range(n):
        dz = .229 + .568*j/n
        thickness = .568*h/n
        width = (.228 - .043*j/n + (.008 if j%4==1 else 0))*u
        cuts = xs
        if tier.hall:
            # Short flat ridge tiles laid in staggered bonds.
            course = ceil(w*2/.412)
            cuts = [-w] + [w*(2*(i+.47*(j%2))/course-1) for i in range(1,course)] + [w]
        for a,b in zip(cuts,cuts[1:]):
            face = width+firing.uniform(-.003,.003)
            rings = []
            for x, inset in ((a,.004), (a+.004,0), (b-.004,0), (b,.004)):
                z = base + dz*h + (0 if tier.walk else .125*h*(x/w)**4)
                y = face-inset
                section = ((-y+.006, 0), (y-.006, 0), (y, .15), (y, .79),
                           (y-.006, 1), (-y+.006, 1), (-y, .79), (-y, .15))
                rings.append([(x, v, z+q*thickness) for v,q in section])
            material = firing.choice(("ridge","ridge","ridge","ridge","darktile"))
            g.loft(rings, material, caps=False)
    for i in range(length):
        a, b = xs[i:i+2]
        za, zb = heights[i:i+2]
        r = .125*u
        g.tube([(a, 0, za+.906*h), (a+.018, 0, za+.906*h), (b, 0, zb+.906*h)],
               [r*.99, r*1.06, r*.97], "darktile", 14)
    g.object(group, tier.name+" · 当沟白道与合脊")


def _hips(tier, group):
    g = Mesh()
    u = tier.scale
    shoulder = tier.hip_break
    points = [shoulder*i/12 for i in range(13)]
    n = ceil((tier.run-shoulder)/.29)
    points += [shoulder+.12*u+(tier.run-shoulder-.12*u)*i/n for i in range(n+1)]
    centers = [tier.point(tier.w-t, t) for t in points]
    heights = [tier.hip_height(t) for t in points]
    for a, b in zip(centers, centers[1:]):
        for z0, width, depth, mat in ((-.33, .48, .43, "red"), (-.59,.37,.18,"brown"),
                                       (-.684,.28,.048,"ocher")):
            g.beam((a[0], a[1], a[2]+z0*u), (b[0], b[1], b[2]+z0*u), width*u, depth*u, mat)
    # The lower hip rises behind the 嫔伽 and 蹲兽, ending with a vertical
    # beast face where the upper run begins.
    for dz, depth, width, mat in ((-.18, .40, .257, "ridge"), (.22, .047, .26, "white"),
                                  (.268, .56, .193, "ridge"), (.828, .051, .216, "white"),
                                  (.879, .045, .20, "darktile")):
        g.loft([[(x-s*width*u/sqrt(2), y-s*width*u/sqrt(2), z+(dz+depth*v)*h)
                 for s,v in ((-1,0), (1,0), (1,1), (-1,1))]
                for (x,y,z), h in zip(centers, heights)], mat)
    for j in range(16 if tier.hall else 7):
        f = .27 + .54*(j+.5)/(16 if tier.hall else 7)
        g.loft([[(x-s*d/sqrt(2), y-s*d/sqrt(2), z+f*h+v*.013*u)
                 for s,v,d in ((-1,-1,.188*u), (1,-1,.188*u), (1,0,.204*u),
                               (1,1,.188*u), (-1,1,.188*u), (-1,0,.204*u))]
                for (x,y,z), h in zip(centers, heights)], "darktile")
    for i in range(len(points)-1):
        x0,y0,z0 = centers[i]
        x1,y1,z1 = centers[i+1]
        r = .094*u
        g.tube([(x0,y0,z0+.915*heights[i]), (x1,y1,z1+.915*heights[i+1])],
               [r*1.06, r*.96], "ridge", 12)
    obj = g.object(group, tier.name+" · 四隅角梁与垂脊")
    for sx, sy in ((1,-1), (-1,1), (-1,-1)):
        repeat(obj, group, (0, 0, 0), 0, (sx, sy, 1))


def _ridge_iron(tier, group, pitch):
    g = Mesh()
    # Twelve pairs, approximately five chi per free end, draped on roll crests.
    offset = tier.w-pitch/2
    for j in range(12):
        x = round((offset+(j-5.5)*2.08)/pitch)*pitch-offset
        tangent = Vector((0, .72, .694))
        for k in range(16):
            y = .255+.068*k
            center = Vector((x, -y, tier.z(tier.run-y)+.176))
            across = Vector((1, 0, 0)) if k%2 else Vector((0,-.694,.72))
            pts = [center + .057*cos(i*tau/12)*tangent + .026*sin(i*tau/12)*across
                   for i in range(13)]
            g.tube(pts, .0067, "iron", 6, caps=False)
    obj = g.object(group, "正脊 · 系棚铁索十二道")
    repeat(obj, group, (0, 0, 0), pi)


def roof(tier, group):
    for side in ([False] if tier.walk else [False, True]):
        span = tier.d if side else tier.w
        g = Mesh()
        _deck(g, tier, span, side)
        _cornice(g, tier, span, side)
        _pair(g, tier, group, "栈板与连檐", side)
        g = Mesh()
        _rafters(g, tier, span, side)
        _pair(g, tier, group, "檐椽与飞子", side)
        pitch = _ceramics(tier, group, span, side)
        if not side and tier.kind == "upper":
            _ridge_iron(tier, group, pitch)
    if not tier.walk:
        _hips(tier, group)
    if tier.kind != "lower":
        _ridge(tier, group)
