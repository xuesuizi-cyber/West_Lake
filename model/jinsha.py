"""Jinsha branch of Su Di, in the local frame of the Yudai parapet.

Metres, +X to Dongpu, +Y to Yue Lake. Survey: © OpenStreetMap contributors
(ODbL), projected with causeways._project. Water margins from art/water.geojson;
walks 590630495, 62124938, 230602339, 975869921, 51714396, 975869924.
The finger pond, verge widths, tree placement and grades are interpretations.
See Xia Chenggang, 《玉带桥诗意图》·玉带·桥（上）, figs 2–5 and the quotation
from 西湖志纂: http://iqh.ruc.edu.cn/old/qdhjylyjzx/xszl/lswh/2800d9a79c4742289f90e2cf515faf94.htm
"""
from math import atan2, ceil, cos, hypot, pi, sin, tau
from random import Random

import causeways as dike
from flora import grass, tree
from geo import beam, box, crown, group, instance, mesh, path, rod


# The channel between the cutwaters stays open all the way from Xili to
# Yue. Both outer ends extend UNDER the adjoining landscape, not to its edge.
_EAST = [(10, -5.1), (13.4, -7.6), (17, -9.6), (34.8, -16.2), (48.8, -25.6),
         (70.8, -52.2), (78, -67.4), (83.2, -84), (87, -87), (87, -12),
         (90, -6), (95.5, 7), (95.8, 10.1), (84, 11.3), (55, 11.5),
         (30.1, 11.3), (20, 8), (14.4, 7.1), (10, 5.3)]
_WEST = [(-10, -5), (-10, 5.2), (-14, 7.2), (-24, 8.5), (-58, 13.2),
         (-87.5, 20.7), (-96.2, 41.5), (-89.2, 61.1), (-85.1, 84.4),
         (-77.8, 100.1), (-72.2, 110.1), (-58.7, 147.4), (-54.9, 156.3),
         (-52.3, 177.4), (-51.4, 204), (-58.3, 221.1), (-83.7, 242.7),
         (-106.6, 244.8), (-121.4, 250.2), (-182.9, 285.8), (-192.3, 302),
         (-192, 310), (-245, 315), (-270, 295), (-265, 244), (-259, 222),
         (-254, 193), (-250, 169), (-245, 152), (-267.5, 137.3), (-272.7, 153),
         (-274, 182), (-291, 200), (-309, 213), (-310, -35), (-293.5, -33.6),
         (-282.6, -30.3), (-275, -20), (-268.3, -7.6), (-258.5, -10.1),
         (-256.5, -20.2), (-238.8, -17.4), (-240, -8), (-238, -4.7),
         (-212, -1.2), (-207.6, -4), (-125.3, -23.1), (-103, -17.3),
         (-87, -11.3), (-78.4, -8.7), (-51.1, -4.3), (-35, -3.6), (-17, -6.9)]
_POND = [(-172, 103), (-177, 115), (-162, 121), (-148, 117), (-134, 125),
         (-119, 120), (-103, 123), (-95, 115), (-100, 102), (-118, 99),
         (-128, 105), (-140, 101), (-156, 108)]

# Junction projected on the Su centreline: (96.037,-10.513). Set back the
# bend slightly to pass south of the two existing Dongpu approach trees.
_EAST_WALK = [(16, 0), (26, .2), (47, .2), (65, 0), (71, -1.1), (77, -6.1),
              (81, -8.5), (86, -9.3), (90.3, -10.1), (93.1, -10.4)]
_WEST_WALK = [(-16, 0), (-20, .1), (-28.2, 3.2), (-43, 7), (-51, 6.8),
              (-56, 2.2), (-61, -1.6), (-68.5, -4.9), (-76.7, -5), (-82, .1),
              (-84.7, 11.9), (-92, 15.5), (-105, 16.4), (-110, 19.4), (-112.4, 24.5)]
_FORK = (-112.4, 24.5)
_NORTH_WALK = [_FORK, (-106.5, 29), (-101.4, 53.9), (-95.7, 64.6), (-91, 76.7),
               (-86, 94), (-88, 102), (-88.4, 112), (-87, 121.5), (-82.5, 129),
               (-70.8, 128.1), (-68, 130), (-63.9, 141), (-63.6, 149), (-58.8, 174),
               (-58.4, 196), (-62, 204), (-68, 208), (-84.8, 210), (-100, 210),
               (-105, 214), (-109, 224), (-114, 226), (-118, 226), (-122.6, 223.3)]
_LOOP = [_FORK, (-125, 2), (-136, -11), (-144, -15), (-199, 5), (-214, 13),
         (-242.6, 42.1), (-219, 34), (-193, 33), (-171, 37), (-158, 35), (-134, 27), _FORK]
_GARDEN = [(-242.6, 42.1), (-225, 71), (-207, 91), (-194, 123), (-188, 157),
           (-185, 194), (-176, 201), (-158, 211), (-122.6, 223.3)]
_BRIDGE = [(-115.7, 240.2), (-101.2, 284.2), (-80.3, 277.9), (-75.9, 276.6),
           (-73.6, 282.7), (-68.4, 281.4), (-63.7, 296.3), (-59.9, 295.1),
           (-58.4, 302), (-52.4, 301), (-50.6, 310.2), (-52.1, 315.5),
           (-44.4, 331.5), (-35.2, 352.6)]
_WALKS = [_EAST_WALK, _WEST_WALK, _NORTH_WALK, _LOOP, _GARDEN,
          [(-207, 91), (-182, 89), (-140, 70), (-127, 66), (-124, 74), (-107, 69), (-95.7, 64.6)],
          [(-124, 74), (-121, 84), (-105, 79), (-91, 76.7)],
          [(-194, 123), (-177, 135), (-170, 139), (-125, 127), (-88.4, 112)],
          [(-122.6, 223.3), (-128, 234), _BRIDGE[0]],
          [(-114, 226), (-102, 233), (-85.7, 239.9)],
          [(-68, 208), (-61, 223.3)]]

# Surveyed roof footprints along the path and around the lotus court. Span
# along the ridge first. The east lodge sits back from the walk, not on it.
_HALLS = [(61.2, -11.1, 15.2, 9.5, .06), (-76.5, 120, 8.5, 8.1, -.30),
          (-110.7, 87.5, 15.4, 10.3, -.30), (-116.8, 65.9, 15.7, 10.5, -.30),
          (-135, 171.2, 23.8, 13.7, -.30), (-152.3, 162, 9.4, 9.8, -.30),
          (-125.5, 152.8, 9.1, 9.7, -.30), (-143.7, 146.8, 14.9, 10, -.30)]


def _unit(a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = hypot(dx, dy)
    return dx/length, dy/length


def _corners(points, loop=False):
    # Right-hand mitre, so adjacent sections share the exact same joint.
    for i, (x, y) in enumerate(points):
        u, v = _unit(points[i-1], (x, y)) if loop or i else _unit(points[0], points[1])
        p, q = _unit((x, y), points[(i+1)%len(points)]) if loop or i+1<len(points) else (u, v)
        scale = 1/(1+u*p+v*q)
        yield x, y, (v+q)*scale, -(u+p)*scale


def _margin(rng, edge, pond=False):
    rows = []
    for i, (x, y, dx, dy) in enumerate(_corners(edge, True)):
        a, b = edge[(i+1)%len(edge)]
        run = hypot(a-x, b-y)
        n = ceil(run/1.45)
        for j in range(n):
            u, v = (a-x)/run, (b-y)/run
            px, py = x+(a-x)*j/n, y+(b-y)*j/n
            nx, ny = (v, -u) if j else (dx, dy)
            width = rng.uniform(.33, .62)
            rows.append([(px+nx*r, py+ny*r, z) for r, z in
                         ((0, .38), (width, rng.uniform(.15, .33)), (width+.23, .035), (width+.86, -.64))])
            # Omit the buried edges where the terrace intersects the DEM,
            # Su road or the approach steps. Leave the stairs themselves dry.
            if px > 80 or px < -279 or py > 268 or (abs(px)<16.1 and abs(py)<5.2):
                continue
            near = abs(px)<48 and abs(py)<18
            if near or rng.random()<.46:
                dike._boulder(rng, px+v*.57, py-u*.57, .075, rng.uniform(.58, 1.51))
            if (near or pond or sin(.24*px+.41*py)>.27) and rng.random()<.66:
                dike._marsh(rng, px+v*1.14, py-u*1.14, rng.uniform(.61, 1.28))
            if near:
                grass(px-.33*v, py+.33*u, .368, rng.uniform(.5, 1.19), 38)
    rows.append(rows[0])
    for k, mat in enumerate(('grassDark', 'soil', 'wetStone')):
        dike._strip(mat, [row[k:k+2] for row in rows], True)


def _terrace(rng, *edges):
    from mathutils.geometry import tessellate_polygon
    vertices = [(x, y, .38) for edge in edges for x, y in edge]
    mesh('grassDark', vertices, tessellate_polygon(edges))
    for i, edge in enumerate(edges):
        _margin(rng, edge, i>0)


def _round(points):
    yield points[0]
    for a, b, c in zip(points, points[1:], points[2:]):
        u, v = _unit(a, b)
        p, q = _unit(b, c)
        length = min(4, .42*hypot(b[0]-a[0], b[1]-a[1]), .42*hypot(c[0]-b[0], c[1]-b[1]))
        for t in (0, .25, .5, .75, 1):
            yield b[0]+length*(p*t*t-u*(1-t)**2), b[1]+length*(q*t*t-v*(1-t)**2)
    yield points[-1]


def _walk(points, level, width):
    # Flaring stone aprons continue the outermost step before easing down
    # to a four-metre pedestrian lane and, on the east, the Su road surface.
    rows = []
    for x, y, dx, dy in _corners(list(_round(points))):
        flare = max(0, (24-abs(x))/8) if abs(y)<10 else 0
        w = width+flare*(4.63-width)
        z = level+flare*(.835-level)
        if x>72:
            z += max(0, 1-abs(x-80)/8)*.086-.061*max(0, (x-87)/6.1)
        rows.append([(x+r*dx, y+r*dy, h) for r, h in
                     ((-w-.12, .333), (-w, z), (-w+.17, z+.004),
                      (w-.17, z+.004), (w, z), (w+.12, .333))])
    for i, mat in enumerate(('stone', 'mistStone', 'pathStone', 'mistStone', 'stone')):
        dike._strip(mat, [row[i:i+2] for row in rows])


def _gallery(points, width):
    # The other OSM Jade Belt is a long zigzag footbridge. Each run stands
    # on pairs of piles and meets the next run in a flush mitred corner.
    rows = []
    for x, y, dx, dy in _corners(points):
        rows.append([(x+r*dx, y+r*dy, z) for r, z in
                     ((-width, .44), (-width, .77), (width, .77), (width, .44))])
    dike._strip('pathStone', rows)
    for a, b in zip(points, points[1:]):
        dx, dy = _unit(a, b)
        count = ceil(hypot(b[0]-a[0], b[1]-a[1])/3.6)
        for i in range(count):
            t = i/count
            x, y = a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])
            for s in (-1, 1):
                px, py = x+s*dy*(width-.32), y-s*dx*(width-.32)
                rod('wetStone', (px, py, -.71), (px, py, .47), .16, n=8)
        for s in (-1, 1):
            x, y = a[0]+s*dy*(width-.08), a[1]-s*dx*(width-.08)
            beam('stone', (x, y, .81), (x+b[0]-a[0], y+b[1]-a[1], .81), .16, .12)
    for i in (0, -1):
        x, y = points[i]
        u, v = _unit(points[1 if i==0 else -2], points[i])
        for j in range(2):
            d = .24+j*.42
            box('stone', (x+u*d, y+v*d, .575-j*.11), (.52, width*2, .175), atan2(v, u))


def _hall(x, y, length, depth, yaw):
    # Low white halls take their scale from the surveyed eaves. Separate
    # the shadow of the soffit, lattice bays, tile skirts and hip ridges.
    with group(None, (x, y, .38), yaw):
        w, d = length/2, depth/2
        h = 3.55+depth*.08
        box('stone', (0, 0, .19), (length-.35, depth-.32, .38))
        box('plaster', (0, 0, h*.5), (length-2.5, depth-2.44, h))
        box('darkWood', (0, 0, h-.087), (length-.25, depth-.25, .192))
        span = max(.4, w-d*.69)
        for side in (-1, 1):
            with group(None, yaw=pi if side<0 else 0):
                n = round((length-2)/1.76)
                step = (length-2)/n
                for j in range(n+1):
                    u = 1-w+j*step
                    rod('plumWood', (u, 1-d, .32), (u, 1-d, h), .103, n=8)
                    if j<n:
                        box('darkWood', (u+.5*step, 1.21-d, h*.5+.34), (step-.18, .12, h-.96))
                        for k in (1, 2, 3):
                            box('wood', (u+.25*step*k, 1.14-d, h*.57), (.061, .064, h-.95))
                for i in (0, 1):
                    rows = []
                    for t in ((0, .23, .51, .78) if i else (0, .23, .51, .78, 1)):
                        row = []
                        for j in range(-5, 6):
                            a = j/5
                            z = h+1.98*t**1.58+.47*a**6*(1-t)**2
                            u, v = (a*(w+(span-w)*t), d*(t-1)) if not i else (w+(span-w)*t, a*d*(1-t))
                            row.append((u, v, z))
                        rows.append(row)
                    dike._strip('slate', rows, True)
                    path('darkWood', rows[0], .16, 6)
                    if i:
                        tip = (span, 0, h+1.98)
                        mesh('slate', rows[-1]+[tip], [(j, j+1, 11) for j in range(10)], True)
                        for k in (0, -1):
                            path('slate', [row[k] for row in rows]+[tip], .113, 6)
        beam('slate', (-span, 0, h+2), (span, 0, h+2), .24, .26)


def _camphor(rng, x, y, scale):
    with instance('JinshaCamphor'+str(rng.randrange(7)), (x, y, .36), rng.random()*tau, scale) as create:
        if not create:
            return
        trunk = [(0, 0, -.33), (.18, .09, .83), (-.13, .26, 2.9), (.32, .46, 4.13), (.48, .13, 6.11)]
        path('bark', trunk, [.52, .35, .28, .21, .076], 9)
        for i in range(11):
            a = i*2.4+rng.uniform(-.17, .17)
            p = trunk[2+i%3]
            reach = rng.uniform(1.67, 3.43)
            b = (reach*cos(a), reach*sin(a), p[2]+rng.uniform(1.22, 2.47))
            mid = (.59*b[0], .52*b[1], p[2]+.48)
            path('bark', [p, mid, b], [.16, .1, .027], 6)
            crown('leafDark', b, 2.09, 1.96, a, .65)
            for s in (-1, 1):
                v = a+s*.87
                tip = (b[0]+.93*cos(v), b[1]+.93*sin(v), b[2]+rng.uniform(.48, 1.69))
                rod('bark', mid, tip, .084, .018, 5)
                crown('leaf' if i%3 else 'leafDark', tip, 1.76, 1.48, v, .88)


def _thicket(rng, x, y, yaw, scale):
    # Layered privet and azalea thickets on the scarp. The hanging tips
    # extend out past the stones while their woody runners remain on land.
    with instance('JinshaPrivet'+str(rng.randrange(8)), (x, y, .326), yaw, scale) as create:
        if not create:
            return
        u = rng.uniform
        crown('#16352c', (.26, 0, .73), 1.66, .94, 0, .65)
        for j in range(7):
            a = j*2.4+u(-.25, .25)
            b = (.54*cos(a), .63*sin(a), u(.38, .82))
            h = u(.42, 1.04) if cos(a)>.24 else u(.81, 1.72)
            tip = (.48+1.02*cos(a), 1.17*sin(a), h)
            path('bark', [(0, 0, -.09), b, tip], [.062, .039, .009], 5)
            crown('leafDark', tip, u(.76, 1.14), .68, a, .84)
            p = (tip[0]+.29*cos(a), tip[1]+.38*sin(a), h+u(-.35, .39))
            crown(rng.choice(('#355940', '#415f40', '#586d42')), p, .65, .47, a+.38, 1.08)


def _overhang(rng, x, y, yaw, scale):
    # Old trees trained over open water grow their lowest scaffold nearly
    # sideways. At the channel the last dark sprays frame, not cover, the piers.
    with instance('JinshaLakeside'+str(rng.randrange(6)), (x, y, .34), yaw, scale) as create:
        if not create:
            return
        u = rng.uniform
        trunk = [(0, 0, -.29), (.41, -.18, 1.27), (.93, .27, 2.58),
                 (.76, .61, 3.94), (1.73, .62, 5.71), (2.24, .2, 7.44)]
        path('bark', trunk, [.51, .35, .314, .26, .185, .053], 9)
        for i in range(13):
            a = i*2.4
            root = trunk[1+i%5]
            reach = u(1.56, 2.41)
            elbow = (root[0]+.86*cos(a), root[1]+1.12*sin(a), root[2]+u(.23, 1.23))
            fork = (root[0]+.42+reach*cos(a), root[1]+1.27*reach*sin(a), root[2]+u(.85, 2.11))
            path('bark', [root, elbow, fork], [.196, .117, .039], 6)
            crown('#19382f', elbow, 1.74, 1.51, a, .8)
            crown('leafDark', fork, 1.9, 1.62, a+.42, 1.14)
            for s in (-1, 1):
                v = a+s*u(.46, 1.25)
                h = u(-.85, .34) if i%5<2 else u(.41, 1.54)
                tip = (fork[0]+.79*cos(v), fork[1]+1.02*sin(v), fork[2]+h)
                rod('bark', fork, tip, .059, .017, 5)
                tint = '#274739' if h<.32 else rng.choice(('#3d6245', '#536f45', '#365a43'))
                crown(tint, tip, u(1.14, 1.66), u(.83, 1.42), v, .95)
                spray = (tip[0]+.61*cos(v), tip[1]+.46*sin(v), tip[2]-.57)
                crown('leafDark', spray, .88, .82, v+.9, .74)


def _lakeside(rng):
    # Distinct silhouettes at the two landfalls, seen from both sides.
    # X positive is the taller, densely shaded bank at left in photo 35.
    for x, y, yaw, size in ((12.3, 5.64, 2.55, 1.02), (13.5, -5.56, -2.45, .91),
                            (19.1, 7.21, 2.19, 1.28), (24.1, -9.4, -1.85, 1.1),
                            (-12.7, 5.62, .51, .87), (-13.15, -5.62, -.73, .96),
                            (-20.2, 6.48, .95, 1.19), (-25.7, -4.49, -1.03, 1.18)):
        _overhang(rng, x, y, yaw, size)
    for x, y, size in ((18.1, -5.09, 1.51), (23.2, 4.6, 1.44), (32.8, -6.8, 1.28),
                       (-16.4, -5.25, 1.04), (-24.2, 5.65, 1.34), (-34.6, 8.4, 1.48),
                       (44, 7.4, 1.02), (55.76, 6, 1.31), (68.2, 6.92, 1.15),
                       (74.9, -16.4, 1.23), (78.3, 1.84, .89), (80.2, -21, .99)):
        _camphor(rng, x, y, size)
    # Follow actual bank normals, omitting the deck, paved apron and merge
    # into Su Di. Undergrowth changes depth instead of tracing a hedge.
    for edge in (_EAST, _WEST):
        for a, b in zip(edge, edge[1:]+edge[:1]):
            u, v = _unit(a, b)
            n = ceil(hypot(b[0]-a[0], b[1]-a[1])/2.21)
            for i in range(n):
                t = (i+rng.uniform(.14, .86))/n
                x, y = a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])
                if not (-101<x<79 and -63<y<22) or abs(y)<5.23 and abs(x)<18:
                    continue
                if abs(x)>31 and sin(x*.35-y*.41)<-.43:
                    continue
                depth = rng.uniform(.19, .59)
                _thicket(rng, x-v*depth, y+u*depth, atan2(-u, v), rng.uniform(.58, 1.25))
    for x, y in ((11, 5.31), (11, -5.23), (-11.3, 5.45), (-11.2, -5.29)):
        _thicket(rng, x, y, atan2(y, -x), rng.uniform(1.15, 1.54))


def _boom(rng, points):
    # Short weathered floating spars lashed between driven stakes. Each
    # section sags and slews independently in the wind, with a pale wet edge.
    for a, b in zip(points, points[1:]):
        u, v = _unit(a, b)
        distance = hypot(b[0]-a[0], b[1]-a[1])
        n = ceil(distance/4.45)
        last = (*a, .045)
        for i in range(n+1):
            t = i/n
            drift = sin(pi*t)*(.59*sin(t*7)+rng.uniform(-.13, .13))
            x, y = a[0]+u*t*distance+v*drift, a[1]+v*t*distance-u*drift
            p = (x, y, rng.uniform(.031, .093))
            if i:
                rod(rng.choice(('#817965', '#726d60', '#767467')), last, p, .116, .105, 8)
            if i<n or b==points[-1]:
                h = rng.uniform(.27, .57)
                rod('darkWood', (x, y, -.43), (x, y, h), .104, .089, 8)
                rod('#ac9e80', (x, y, .116), (x, y, .188), .119, n=9)
                rod('wood', (x, y, h-.023), (x, y, h+.006), .09, n=8)
            last = p


def _inside(x, y, edge):
    inside = False
    a, b = edge[-1]
    for u, v in edge:
        if (b>y)!=(v>y) and x<a+(u-a)*(y-b)/(v-b):
            inside = not inside
        a, b = u, v
    return inside


def _groves(rng):
    # Reserve the paths before planting. The trees nearest the opening are
    # individual specimens rather than continuations of the distant canopy.
    segments = [(a, b, c-a, d-b, (c-a)**2+(d-b)**2)
                for way in _WALKS for (a, b), (c, d) in zip(way, way[1:])]
    def clear(x, y, gap=3.9):
        if 58.6<x<63.6 and -7<y<-.8:
            return False
        for a, b, dx, dy, length2 in segments:
            t = max(0, min(1, ((x-a)*dx+(y-b)*dy)/length2))
            if (x-a-t*dx)**2+(y-b-t*dy)**2<gap**2:
                return False
        return all(abs(x-u)>w*.5+2 or abs(y-v)>d*.5+2 for u, v, w, d, _ in _HALLS)
    for x, y, kind, size in ((20, 6, 'peach', 1.39), (24, -8, 'willow', 1.52),
                             (-21, -4.7, 'peach', 1.22), (-26, 7.5, 'willow', 1.36)):
        tree(x, y, .34, kind, size)
    for x, y in ((17, -6.56), (28, 7.27), (-18, 6.1), (-33, -2.27), (-51, 11.3), (41, -11)):
        _camphor(rng, x, y, rng.uniform(.97, 1.38))
    for j in range(-10, 36):
        for i in range(-35, 10):
            x, y = i*8.32+rng.uniform(-3.6, 3.6), j*8.16+rng.uniform(-3.53, 3.53)
            if x>77 or -29<x<30 or not _inside(x, y, _EAST if x>0 else _WEST):
                continue
            if _inside(x, y, _POND) or not clear(x, y):
                continue
            if rng.random()<.76:
                _camphor(rng, x, y, rng.uniform(.69, 1.38))
            else:
                dike._distant_tree(rng, x, y, .32, rng.choice(('peach', 'willow')))
            if rng.random()<.47:
                crown('leafDark', (x+.78, y, 1.35), rng.uniform(1.2, 2.5), 1.13, rng.random()*tau)
    _lakeside(Random(914))
    # Low scrub in the gaps; the nearest trees still leave the through lane
    # readable, especially at the eastern turn from the Dongpu approach.
    for i in range(520):
        x, y = rng.uniform(-84, 79), rng.uniform(-39, 19)
        if abs(x)<19 or not _inside(x, y, _EAST if x>0 else _WEST) or not clear(x, y, 4.1):
            continue
        _thicket(rng, x, y, rng.random()*tau, rng.uniform(.38, 1.03))
        if i%4==0:
            grass(x, y, .37, rng.uniform(1.13, 1.88), 57)


def banks():
    rng = Random(1731)
    _terrace(rng, _EAST)
    _terrace(rng, _WEST, _POND)
    for i, way in enumerate(_WALKS):
        _walk(way, .464-i*.006, 2.04 if i<2 else 1.44 if i<5 else 1.08)
    for hall in _HALLS:
        _hall(*hall)
    # Shared landing between the eastern walk and the low lodge, beneath
    # its north overhang. Finish just inside the paving, without a turf gap.
    for j in range(9):
        box('pathStone', (61.1, -2.11-.525*j, .369), (3.26, .519, .159))
    box('mistStone', (61.1, -6.64, .471), (3.48, .59, .264), .06)
    _groves(rng)
    _gallery(_BRIDGE, 1.73)
    _gallery([(-85.7, 239.9), _BRIDGE[2]], 1.32)
    _gallery([(-61, 223.3), (-56.5, 223.5), (-43.3, 242.3)], 1.52)
    with group(None, (-39.8, 254.6, 0), -.24):
        box('wetStone', (0, 0, .22), (9.24, 26.7, 1.1))
        box('pathStone', (0, 0, .783), (9.44, 26.9, .088))
    # Projecting lotus-bed booms in Yue Lake. Low enough to see over from
    # the banks and discontinuous so sculls can still pass through the inlet.
    for points in ([(-57, 190), (-47, 150), (-15, 147), (-15, 55)],
                   [(77, 211), (76, 115)], [(42, -62), (44, -154), (55, -174), (76, -181)]):
        _boom(rng, points)
