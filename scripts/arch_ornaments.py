"""Glazed dragon-tailed ridge terminals, iron crowns and hip creatures."""

from math import cos, sin, pi, tau, sqrt, copysign

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from arch_geometry import Mesh, repeat


def _path(points, steps):
    """Interpolating profile for carved relief and the fired ceramic body."""
    path = [tuple(points[0])]
    for i in range(len(points)-1):
        p = points[max(0, i-1)]
        a, b = points[i:i+2]
        q = points[min(len(points)-1, i+2)]
        for j in range(1, steps+1):
            t = j/steps
            path.append(tuple(x + .5*t*((y-w)+t*((2*w-5*x+4*y-z)+t*(3*x-w-3*y+z)))
                              for w,x,y,z in zip(p,a,b,q)))
    return path


def _stroke(g, control, mat, detail):
    path = _path(control, 4 if detail else 2)
    pts = [Vector(p[:3]) for p in path]
    sizes = [max(.0015,p[3]) for p in path]
    if detail:
        # Clay slips blend back into the fired body at both ends.
        for _ in range(2):
            direction = (pts[-1]-pts[-2]).normalized()
            end = pts[-1]
            r = sizes[-1]
            for a in (.45, .88, 1.23, 1.54):
                pts.append(end + direction*(r*sin(a)))
                sizes.append(r*cos(a))
            pts.reverse()
            sizes.reverse()
    g.tube(pts, sizes, mat, 12 if detail else 6)


def _trunk(g, detail):
    # z, x of leading and trailing edges, half width. Flat inner fin at z=3.95
    # takes the feet. Its outer end curves down to the iron crown.
    sections = [(0, -.37, .64, .405), (.14, -.44, .69, .445),
                (.38, -.44, .71, .468), (.95, -.42, .73, .475),
                (1.54, -.38, .73, .485), (1.96, -.42, .73, .488),
                (2.36, -.48, .74, .46), (2.78, -.54, .72, .457),
                (2.97, -.60, .70, .45), (3.14, -.84, .65, .446),
                (3.30, -1.16, .58, .432), (3.46, -1.36, .48, .41),
                (3.62, -1.47, .36, .376), (3.73, -1.50, .23, .346),
                (3.82, -1.50, -.12, .312), (3.88, -1.49, -.34, .304),
                (3.922, -1.445, -.40, .288), (3.945, -1.338, -.44, .256),
                (3.95, -1.26, -.469, .239)]
    if detail:
        sections = _path(sections, 6)
    count = 96 if detail else 24
    rings = []
    for z, left, right, width in sections:
        ring = []
        for i in range(count):
            a = tau*i/count
            x = (left+right)/2+(right-left)*.5*copysign(abs(cos(a))**.63, cos(a))
            y = width*copysign(abs(sin(a))**.63, sin(a))
            ring.append((x, y, z))
        rings.append(ring)
    # At the junction of three slopes the footing beds down over the curved
    # tiles. A flat base would leave light visible underneath the outer corners.
    foot = [(x*1.055,y*1.087,-.102-1.117*max(x,abs(y))) for x,y,z in rings[0]]
    rings.insert(0, foot)
    g.loft(rings, "dragon", True)
    _stroke(g, [(-1.13,0,3.65,.151),(-1.303,0,3.805,.159),(-1.45,0,3.972,.084),
                (-1.515,0,4.151,.009)], "dragon", detail)

    def relief_y(x, z):
        for row, nxt in zip(sections, sections[1:]):
            if z <= nxt[0]:
                t = (z-row[0])/(nxt[0]-row[0])
                l,r,d = (a+(b-a)*t for a,b in zip(row[1:],nxt[1:]))
                f = min(1, abs(2*x-l-r)/(r-l))
                return d*(1-f**(2/.63))**(.63/2)

    def plume(f):
        return _path([(-.411+1.047*f, 2.742+.068*sin(pi*f)),
                      (-.461+1.05*f, 3.002+.093*f),
                      (-.664+1.09*f, 3.245+.121*f),
                      (-.991+1.21*f, 3.495+.068*f),
                      (-1.307+1.304*f, 3.694-.011*f),
                      (-1.414+1.168*f, 3.832-.047*f)], 6 if detail else 2)

    for side in (-1,1):
        for boundary in (1,2):
            pts = [(p[boundary]+(.057 if boundary==1 else -.057), p[0])
                   for p in sections if .35 < p[0] < 3.935]
            g.tube([(x, side*(relief_y(x,z)-.009), z) for x,z in pts],
                   [.006+.033*sin(pi*i/(len(pts)-1))**.31 for i in range(len(pts))],
                   "relief", 16 if detail else 8)
        # Fanlike curved flutes, visible above the scaled drum in the painting.
        for i in range(9):
            strips = [plume((i+p)/9) for p in (0, .10, .25, .39, .52, .77, 1)]
            channels = (-.014, .011, .051, .056, .038, .018, -.012)
            rings = []
            for j, row in enumerate(zip(*strips)):
                t = j/(len(strips[0])-1)
                power = sin(pi*t)**.74
                ring = []
                for (x,z),v in zip(row,channels):
                    x += (row[3][0]-x)*(.95*t**12+.43*(1-t)**8)
                    z += .017*sin(4.26*i)*t**8
                    ring.append((x,side*(relief_y(x,z)+v*power-.004),z))
                rings.append(ring if side<0 else ring[::-1])
            g.loft(rings, "dragon" if i%4 else "relief", True, False, False)
            if detail:
                g.tube([r[2 if side<0 else 4] for r in rings],
                       [.003+.009*sin(pi*j/(len(rings)-1)) for j in range(len(rings))],
                       "relief", 7)
        if detail:
            for i in range(10):
                z0 = 1.48+.124*i
                for j in range(5):
                    x0 = -.25+j*.18+.085*(i%2)
                    for scale, r, material in ((1,.015,"relief"),(.65,.010,"dragon"),
                                                (.38,.0065,"relief")):
                        pts = []
                        for k in range(11):
                            x = x0+.092*scale*cos(k*pi/10)
                            z = z0+.105*scale*sin(k*pi/10)
                            pts.append((x, side*(relief_y(x,z)+.001), z))
                        g.tube(pts, r, material, 6)
            for z in (2.695, 2.741):
                pts = [(-.415+1.07*i/24, z+.035*sin(pi*i/24)) for i in range(25)]
                g.tube([(x,side*relief_y(x,v),v) for x,v in pts], .019, "horn", 8)
            for z in (3.861,3.893):
                pts = [(-1.337+.975*i/32, z+.017*sin(pi*i/32)) for i in range(33)]
                g.tube([(x,side*(relief_y(x,v)-.004),v) for x,v in pts],
                       [.003+.012*sin(pi*i/32)**.45 for i in range(33)], "relief", 8)
            # Overlapping scorings where separate sections of the ornament were fired.
            for z in (.68, 2.716):
                pts = [(-.417+1.141*i/32,z+.003*sin(.90*i)) for i in range(33)]
                g.tube([(x,side*(relief_y(x,v)+.001),v) for x,v in pts], .006, "shadow", 6)


def _face(g, detail):
    # The two jaws clasp the upright white-edged ridge. The eye and brow are
    # raised clay relief, separate from the darker pools of glaze beneath.
    n = 28 if detail else 14
    for controls in (
            [(-1.607,1.60,.011,.012),(-1.57,1.612,.135,.085),(-1.47,1.67,.299,.19),(-1.32,1.74,.36,.245),
             (-1.10,1.70,.372,.222),(-.88,1.66,.426,.219),(-.61,1.696,.56,.30),
             (-.31,1.66,.596,.411),(.07,1.63,.542,.421),(.37,1.65,.326,.33)],
            [(-1.407,.183,.016,.016),(-1.35,.175,.205,.111),(-1.21,.242,.318,.185),(-.91,.255,.36,.182),
             (-.59,.333,.398,.24),(-.32,.514,.468,.345),(.18,.71,.506,.56),(.53,.78,.29,.33)]):
        rings = []
        for x,z,ry,rz in _path(controls, 4 if detail else 2):
            rings.append([(x, ry*cos(i*tau/n), z+rz*sin(i*tau/n)) for i in range(n)])
        g.loft(rings, "dragon", True)
    g.egg((-.128,0,1.18), (.592,.581,.87), "dragon", n, 15 if detail else 8, -.19)
    g.egg((-1.39,0,1.84), (.205,.337,.184), "dragon", n, 12 if detail else 7, -.24)
    for s in (-1,1):
        y = .325*s
        g.egg((-1.379,y,1.862), (.107,.034,.076), "shadow", n, 9 if detail else 5, -.25)
        _stroke(g, [(-1.514,y*.87,1.79,.023), (-1.469,y*1.03,1.907,.049),
                    (-1.337,y*.98,1.966,.052),(-1.187,y*1.02,1.835,.011)], "relief", detail)
        # Broad cheek. The modelled lip rolls into the gill, so that the
        # standing-on-end calligraphic scrolls sit in relief rather than in air.
        _stroke(g, [(-1.528,.221*s,1.616,.072),(-1.327,.327*s,1.609,.091),
                    (-1.081,.388*s,1.567,.102),(-.767,.472*s,1.499,.149),
                    (-.48,.519*s,1.419,.203),(-.336,.51*s,1.203,.236),
                    (-.32,.502*s,.96,.244),(-.417,.457*s,.716,.232),
                    (-.626,.392*s,.505,.168),(-.958,.326*s,.287,.114),
                    (-1.234,.278*s,.242,.089),(-1.367,.153*s,.307,.033)], "dragon", detail)
        _stroke(g, [(-1.541,.207*s,1.566,.031),(-1.28,.389*s,1.519,.037),
                    (-.916,.494*s,1.475,.045), (-.672,.539*s,1.359,.042),
                    (-.593,.494*s,1.011,.041), (-.724,.436*s,.632,.048),
                    (-1.023,.369*s,.392,.039), (-1.344,.282*s,.287,.021)], "relief", detail)
        for j in range(3):
            x = -1.342+.195*j
            y0 = (.29+.044*j)*s
            h = (.218,.156,.140)[j]
            _stroke(g, [(x,y0,1.532,.062), (x+.029,y0,1.488,.059),
                        (x+.036,y0,1.465-.39*h,.042), (x+.009,y0*.964,1.465-h,.006)],
                    "relief", detail)
            v = .352+.078*j
            _stroke(g, [(x+.075,y0,v-.042,.055),(x+.081,y0,v+.053,.061),
                        (x+.061,y0,v+.105,.037), (x+.011,y0,v+.157,.005)], "relief", detail)
        # Horns, brows, ear and a returning whisker.
        _stroke(g, [(-.224,.39*s,1.881,.121),(-.299,.435*s,2.125,.132),
                    (-.484,.447*s,2.281,.109),(-.646,.441*s,2.497,.062),
                    (-.589,.412*s,2.696,.006)], "relief", detail)
        _stroke(g, [(-.447,.44*s,2.244,.064),(-.38,.497*s,2.418,.043),
                    (-.404,.502*s,2.589,.006)], "relief", detail)
        g.egg((-.533,.558*s,1.764), (.228,.112,.202), "shadow", n, 12 if detail else 7, .31)
        g.egg((-.552,.613*s,1.76), (.169,.09,.148), "relief", n, 12 if detail else 7, .24)
        g.egg((-.611,.656*s,1.765), (.111,.059,.115), "dragon", n, 12 if detail else 7)
        _stroke(g, [(-.894,.411*s,1.743,.021),(-.753,.586*s,1.791,.059),
                    (-.522,.646*s,1.889,.088),(-.274,.541*s,2.002,.104),
                    (-.107,.477*s,2.073,.067),(-.023,.471*s,2.019,.044),
                    (-.109,.495*s,1.96,.01)], "dragon", detail)
        _stroke(g, [(-.759,.535*s,1.724,.009),(-.68,.613*s,1.623,.029),
                    (-.505,.648*s,1.607,.028),(-.331,.606*s,1.715,.036),
                    (-.279,.566*s,1.884,.006)], "relief", detail)
        _stroke(g, [(-1.227,.359*s,1.727,.03),(-1.458,.374*s,1.662,.043),
                    (-1.663,.35*s,1.756,.054),(-1.699,.31*s,1.936,.046),
                    (-1.628,.297*s,2.017,.028),(-1.584,.314*s,1.961,.009)], "dragon", detail)
        _stroke(g, [(-1.213,.356*s,1.775,.049),(-1.024,.398*s,1.862,.088),
                    (-.915,.402*s,2.025,.067),(-.975,.335*s,2.189,.054),
                    (-1.114,.275*s,2.251,.007)], "dragon", detail)
        for j in range(5):
            z = 1.489-.214*j
            _stroke(g, [(-.202-.019*j,.478*s,z-.023,.041), (-.024,.561*s,z-.073,.094),
                        (.222,.516*s,z+.073,.111),(.441,.414*s,z+.10,.062),
                        (.61,.256*s,z+.188,.008)], "dragon", detail)
        if detail:
            # Iron ring hangs through a fired clay eye on each shoulder.
            g.egg((.465,.475*s,1.977), (.10,.069,.104), "shadow", 16, 8)
            g.egg((.465,.536*s,1.977), (.052,.047,.055), "iron", 14, 7)
            ring = [(.465+.078*cos(i*tau/28), .568*s, 1.859+.119*sin(i*tau/28)) for i in range(29)]
            g.tube(ring, .018, "gilt", 9, caps=False)
    for s in (-1,1):
        _stroke(g, [(.526,.229*s,.872,.17),(.812,.251*s,1.06,.115),
                    (.874,.235*s,1.351,.082), (1.011,.179*s,1.501,.011)], "dragon", detail)
    if detail:
        # Conform the slip decoration to both cheeks and the gill fan. This
        # preserves their local relief when the camera goes around the terminal.
        body = BVHTree.FromPolygons(g.verts, g.faces)
        for s in (-1, 1):
            def skin(x, z, offset):
                pt = body.ray_cast((x, 1.4*s, z), (0, -s, 0), 2.8)[0]
                return (x, pt.y + offset*s, z)

            for xc,zc,r in ((-.381,1.314,.136),(-.272,1.035,.109),(-.471,.763,.122),
                            (-.116,1.714,.163),(.202,1.517,.129),(.252,1.273,.131),
                            (.209,1.044,.123),(.233,.779,.128),(.278,.536,.129)):
                for f, mat in ((1,"relief"), (.79,"shadow")):
                    pts = []
                    for i in range(35):
                        a = i*.267
                        d = r*f*(1-i/39)
                        pts.append(skin(xc+d*cos(a),zc+d*sin(a),-.002))
                    g.tube(pts, [.012-.008*i/34 for i in range(35)], mat, 7)
            for k in range(3):
                path = _path([(-.754-.014*k,1.777+.018*k),(-.566-.011*k,1.865+.019*k),
                              (-.323-.019*k,1.978+.021*k),(-.179-.026*k,2.027+.025*k)], 9)
                g.tube([skin(x,z,-.002) for x,z in path],
                       [.002+.011*sin(pi*i/(len(path)-1)) for i in range(len(path))], "relief", 7)
            # Hand-impressed dots along the two lip borders.
            trace = _path([(-.825,1.526),(-.599,1.423),(-.521,1.245),
                           (-.521,.925),(-.603,.682),(-.754,.487)],5)
            for j in range(3):
                for i,(u,v) in enumerate(trace):
                    x = u+.041*j
                    z = v-.009*j
                    pt = skin(x,z,.003)
                    g.egg(pt, (.011,.007,.011), "shadow", 7, 4)


def _iron(g, detail):
    x = .157
    spokes = 64 if detail else 24
    edge = 14 if detail else 7
    g.lathe([(x,0,z,r) for z,r in ((3.575,.261),(3.67,.276),(3.718,.29),(3.769,.29))],
            "iron", spokes)
    for j in range(10 if detail else 7):
        a = tau*j/(10 if detail else 7)
        g.tube([(x+r*cos(a),r*sin(a),z) for z,r in ((3.689,.24),(4.002,.296),(4.343,.365))],
               [.024,.021,.018], "gilt", edge)
    for z,r in ((3.756,.256), (4.019,.302), (4.338,.366)):
        g.tube([(x+r*cos(i*tau/spokes),r*sin(i*tau/spokes),z) for i in range(spokes+1)],
               .024, "gilt", edge, caps=False)
    for j in range(5):
        a = tau*j/5
        g.tube([(x+.31*cos(a),.31*sin(a),4.036), (x+.36*cos(a),.36*sin(a),4.338),
                (x+.382*cos(a),.382*sin(a),4.431)], [.024,.022,.004], "gilt", edge)
    if detail:
        for z,r in ((3.717,.286), (3.778,.279), (4.0,.311), (4.321,.382), (4.356,.384)):
            g.tube([(x+r*cos(i*tau/spokes),r*sin(i*tau/spokes),z) for i in range(spokes+1)],
                   .007, "iron", 10, caps=False)
        for j in range(10):
            a = tau*j/10
            for z,r in ((3.724,.288),(4.019,.323),(4.338,.386)):
                g.egg((x+r*cos(a),r*sin(a),z), (.017,.017,.018), "bronze", 13, 8)


def _beast(g, variant, detail):
    """Small sculpted creatures. Their local +X points down a hip toward the tip."""
    n = 12 if detail else 8
    g.egg((0,0,.066), (.243,.103,.074), "ridge", n, 5)
    g.egg((-.025,0,.195), (.173,.097,.111), "dragon", n, 6, .14)
    g.egg((.103,0,.294), (.088,.103,.093), "dragon", n, 6)
    g.egg((.184,0,.271), (.073,.076,.05), "relief", n, 5)
    for s in (-1,1):
        g.egg((-.104,.069*s,.148), (.091,.051,.081), "relief", n, 5, -.59)
        g.tube([(.068,.057*s,.223),(.08,.062*s,.133),(.125,.069*s,.087)],
               [.04,.029,.033], "dragon", 6)
        g.egg((.134,.087*s,.313), (.020,.016,.021), "horn", n, 5)
        if variant % 2:
            g.tube([(.098,.039*s,.349),(.10,.057*s,.404),(.063,.069*s,.435)],
                   [.035,.022,.004], "relief", 6)
        else:
            g.egg((.033,.061*s,.318), (.092,.035,.058), "relief", n, 5, -.76)
        if variant % 3 == 0:
            for j in range(3):
                g.egg((-.079-.011*j,.097*s,.242+.037*j), (.126,.029,.035),
                      "relief", n, 5, -.37-.04*j)
    _stroke(g, [(-.104,0,.193,.041),(-.204,0,.218,.037),(-.245,0,.316,.033),
                (-.20,0,.369,.019),(-.147,0,.352,.006)], "dragon", detail)


def _bird(g, detail):
    n = 14 if detail else 9
    g.egg((0,0,.064), (.205,.101,.068), "ridge", n, 6)
    g.egg((0,0,.229), (.139,.10,.169), "dragon", n, 7, -.41)
    g.egg((.13,0,.401), (.083,.079,.089), "relief", n, 7)
    g.tube([(.177,0,.402),(.265,0,.376)], [.039,.004], "horn", 7)
    for s in (-1,1):
        g.egg((.157,.067*s,.417), (.015,.017,.014), "shadow", n, 5)
        for j in range(4):
            g.egg((-.068-.013*j,.099*s,.285+.052*j), (.158,.031,.041),
                  "relief" if j%2 else "dragon", n, 6, -.65-.044*j)
        _stroke(g, [(-.077,.031*s,.157,.057),(-.243,.053*s,.246,.05),
                    (-.317,.063*s,.429,.036),(-.306,.063*s,.54,.006)], "relief", detail)


def _mask(g, detail):
    n = 18 if detail else 10
    g.egg((-.119,0,.403), (.32,.346,.422), "dragon", n, 10)
    g.egg((.142,0,.275), (.182,.235,.094), "dragon", n, 7)
    for s in (-1,1):
        g.egg((.169,.153*s,.461), (.063,.076,.064), "relief", n, 7)
        g.egg((.212,.158*s,.469), (.031,.042,.037), "dragon", n, 5)
        g.egg((.303,.086*s,.309), (.023,.044,.028), "shadow", n, 5)
        _stroke(g, [(.218,.09*s,.227,.052),(.249,.159*s,.184,.04),
                    (.23,.176*s,.064,.009)], "relief", detail)
        _stroke(g, [(.231,.048*s,.523,.051),(.187,.205*s,.609,.082),
                    (.084,.347*s,.706,.053),(-.066,.313*s,.789,.012)], "dragon", detail)
        _stroke(g, [(-.106,.179*s,.649,.081),(-.118,.265*s,.818,.071),
                    (-.331,.223*s,1.002,.009)], "dragon", detail)
        _stroke(g, [(-.04,.066*s,.701,.105),(-.128,.047*s,.871,.096),
                    (-.243,.055*s,1.055,.074),(-.097,.026*s,1.177,.048),
                    (.03,.033*s,1.119,.041),(-.007,.017*s,1.026,.009)], "relief", detail)
        for j in range(3):
            z = .086+j*.093
            _stroke(g, [(.152,.141*s,z,.076),(.108,.284*s,z+.023,.063),
                        (-.044,.35*s,z+.18,.05),(-.13,.315*s,z+.228,.011)], "relief", detail)


def _sleeve(g, detail):
    """套兽. The projecting corner timber enters the open back of a ceramic mask."""
    n = 24 if detail else 12
    ring_profile = [(-.425,-.321,.328,.47), (-.28,-.246,.365,.499), (-.102,-.193,.38,.537),
                    (.09,-.156,.381,.552), (.231,-.114,.328,.45),
                    (.319,-.134,.263,.322), (.353,-.193,.169,.211), (.37,-.195,.025,.037)]
    g.loft([[(x, w*cos(tau*i/n), z+h*sin(tau*i/n)) for i in range(n)]
            for x,z,w,h in ring_profile], "dragon", True)
    g.egg((.351,0,-.227), (.172,.256,.116), "dragon", n, 9, .14)
    g.egg((.268,0,-.463), (.134,.247,.133), "shadow", n, 9)
    g.egg((.194,0,-.593), (.152,.195,.129), "dragon", n, 8, .14)
    for side in (-1,1):
        g.egg((.322,side*.171,-.024), (.069,.108,.072), "shadow", n, 6)
        g.egg((.367,side*.155,-.019), (.059,.065,.059), "dragon", n, 6)
        g.egg((.495,side*.089,-.202), (.027,.055,.036), "shadow", n, 6)
        _stroke(g, [(.43,.013*side,-.146,.031),(.492,.086*side,-.15,.035),
                    (.458,.145*side,-.19,.018)], "relief", detail)
        _stroke(g, [(.357,.009*side,.028,.038),(.364,.173*side,.069,.046),
                    (.266,.294*side,.128,.052),(.118,.342*side,.263,.008)], "dragon", detail)
        _stroke(g, [(.015,.17*side,.148,.102),(-.132,.254*side,.281,.069),
                    (-.236,.276*side,.459,.028),(-.214,.266*side,.576,.005)], "dragon", detail)
        _stroke(g, [(.105,.211*side,-.495,.041),(.249,.266*side,-.356,.064),
                    (.147,.339*side,-.175,.081),(-.081,.367*side,-.113,.049),
                    (-.218,.321*side,.065,.012)], "relief", detail)
        for j in range(2):
            z = -.442+.117*j
            _stroke(g, [(.037,.288*side,z,.06),(-.102,.343*side,z-.013,.068),
                        (-.278,.326*side,z+.157,.048),(-.391,.272*side,z+.221,.006)],
                    "dragon", detail)
        for j in range(2):
            r = (.053+.098*j)*side
            _stroke(g, [(.426,r,-.278,.039),(.447,r,-.331,.034),
                        (.407,r,-.372-.039*j,.004)], "dragon", detail)
        _stroke(g, [(.304,.054*side,-.561,.064),(.339,.148*side,-.513,.061),
                    (.288,.204*side,-.45,.046)], "dragon", detail)
        if detail:
            for j in range(3):
                pts = [(.147+.086*cos(a*.235)*(1-a/31),
                        (.301+.018*j)*side, -.364+.157*j+.08*sin(a*.235)*(1-a/31))
                       for a in range(29)]
                g.tube(pts,.011,"relief",6)
    for j in range(3):
        _stroke(g, [(.266,0,.116,.048),(.223,(j-1)*.074,.273,.055),
                    (.152,(j-1)*.112,.407,.011)], "dragon", detail)


def _procession(tier, group):
    g = Mesh()
    count = {"upper": 6, "lower": 6, "wing": 4, "tower": 4, "child": 2}[tier.kind]
    u = tier.scale
    positions = [.16*u]+[tier.hip_break*(i+1)/(count+.9) for i in range(count)]
    for i,t in enumerate(positions+[tier.hip_break+.036*u,0]):
        x,y,z = tier.point(tier.w-t, t)
        k = len(g.verts)
        z += tier.hip_height(t) * .913 + .056*u
        if i == 0:
            _bird(g, tier.hall)
            scale = 1.10*u
        elif i == len(positions):
            _mask(g, tier.hall)
            scale = tier.hip_max*.94
            z -= .088*scale
        elif i == len(positions)+1:
            _sleeve(g, tier.hall)
            scale = .904*u
            z = tier.point(tier.w,0)[2]
        else:
            _beast(g, i, tier.hall)
            scale = .87*u
        for j in range(k, len(g.verts)):
            a,b,c = g.verts[j]
            g.verts[j] = (x+(a+b)*scale/sqrt(2), y+(b-a)*scale/sqrt(2), z+scale*c)
    obj = g.object(group, tier.name+" · 嫔伽蹲兽与垂兽")
    for sx,sy in ((-1,1),(1,-1),(-1,-1)):
        repeat(obj, group, (0, 0, 0), 0, (sx,sy,1))


def crown(tier, group, terminals):
    if tier.tail:
        detail = tier.kind == "upper"
        if detail not in terminals:
            g = Mesh()
            _trunk(g, detail)
            _face(g, detail)
            k = len(g.verts)
            _mask(g, False)
            for i in range(k, len(g.verts)):
                x, y, z = g.verts[i]
                g.verts[i] = (.765+.55*x,.55*y,.941+.55*z)
            _iron(g, detail)
            obj = g.object(group, tier.name+" · 龙口鸱尾与抢铁拒鹊", dust=.124 if detail else 0)
            terminals[detail] = obj
        else:
            obj = repeat(terminals[detail], group, (0, 0, 0), 0)
            obj.name = tier.name+" · 龙口鸱尾与抢铁拒鹊"
        x = tier.w-tier.d
        z = tier.eave+tier.rise
        s = tier.tail/3.95
        obj.location = (x, 0, z)
        obj.scale = (s,s,s)
        repeat(obj, group, (-x, 0, z), pi, (s,s,s))
    if not tier.walk:
        _procession(tier, group)
