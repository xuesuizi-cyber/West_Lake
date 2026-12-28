"""Surveyed causeway, west-bank carp garden, and the stonework of the crossings."""
from math import atan2, cos, hypot, pi, radians, sin, sqrt, tau
from random import Random

from flora import grass, tree
from geo import ball, beam, box, crown, group, instance, mesh, path, ring, rod
from life import person


# In each bridge's frame the road runs along Y and the channel along X.
# Length, width and clear span: Hangzhou West Lake Scenic Area Committee,
# https://www.thepaper.cn/newsDetail_forward_19443734 . WGS84 centres and
# northern ends of the pedestrian crossings: © OpenStreetMap contributors.
_SU = (
    ((120.1386832, 30.2329551), (120.1386288, 30.2330775), 17, 7, 7.4),
    ((120.1363570, 30.2369192), (120.1362799, 30.2370809), 16.9, 6.4, 6.2),
    ((120.1348050, 30.2413980), (120.1347547, 30.2415626), 16.9, 7, 4.7),
    ((120.1333581, 30.2463764), (120.1333265, 30.2464797), 16.9, 4, 6.3),
    ((120.1319182, 30.2506121), (120.1318732, 30.2507598), 16.8, 4.3, 5.9),
    ((120.1312718, 30.2527813), (120.1312361, 30.2528974), 21.1, 4.3, 8.1),
)
# Intermediate vertices of the seven connecting pedestrian ways, south to
# north. Omit redundant collinear nodes and nodes inside the masonry returns.
_WAYS = (
    ((120.139428, 30.2315145),),
    ((120.1381474, 30.2339311), (120.137887, 30.2344147),
     (120.1375265, 30.2349381), (120.1373635, 30.235185)),
    ((120.1361884, 30.2373223), (120.1355258, 30.2390695),
     (120.1353346, 30.2396864), (120.1348936, 30.2411096)),
    ((120.1346155, 30.2420425),),
    ((120.1332304, 30.2467729), (120.132711, 30.2483573),
     (120.1322976, 30.249516)),
    (),
    ((120.1310747, 30.2533656), (120.1308621, 30.2539615)),
)
_RETURN = 21
_LEVEL = .40
_SPRING = -.42  # estimated height of the axis of the vault relative to the lake


def _project(lon, lat):
    lon0, lat0 = _SU[0][0]
    e = (lon-lon0)*111320*cos(radians(lat0))
    n = (lat-lat0)*110900
    return e*cos(pi/10)+n*sin(pi/10), n*cos(pi/10)-e*sin(pi/10)


def _advance(frame, distance):
    x, y, a = frame
    return x-distance*sin(a), y+distance*cos(a), a


def _alignment():
    """Straight bridge returns joined by tangent-continuous reaches.

    Stations are metres of centreline chord, with Yingbo at 0. Extend the
    landfalls along their approach bearings to retain the 2,797 m walk.
    """
    bridges = []
    for centre, north, *_ in _SU:
        x, y = _project(*centre)
        u, v = _project(*north)
        bridges.append((x, y, atan2(x-u, v-y)))
    reaches = []
    station = -180
    for i, way in enumerate(_WAYS):
        south = _advance(bridges[i-1], _RETURN) if i else None
        north = _advance(bridges[i], -_RETURN) if i < len(_SU) else None
        points = [_project(*p) for p in way]
        if south:
            points.insert(0, south[:2])
        if north:
            points.append(north[:2])
        frames = []
        for j, (x, y) in enumerate(points):
            ax, ay = points[max(0, j-1)]
            bx, by = points[min(j+1, len(points)-1)]
            frames.append((x, y, atan2(ax-bx, by-ay)))
        if south:
            frames[0] = south
        if north:
            frames[-1] = north
        def distance(a, b):
            return hypot(b[0]-a[0], b[1]-a[1])
        length = sum(distance(a, b) for a, b in zip(frames, frames[1:]))
        if not south:
            frames.insert(0, _advance(frames[0], station+_RETURN+length))
        if not north:
            frames.append(_advance(frames[-1], 2797-180-station-length))
        knots = [(station, *frames[0])]
        for a, b in zip(frames, frames[1:]):
            station += distance(a, b)
            knots.append((station, *b))
        reaches.append(knots)
        station += 2*_RETURN
    return bridges, reaches


def _frame(knots, s):
    # Cubic Hermite centreline, with unit tangent at each surveyed vertex.
    for (start, x, y, a), (stop, u, v, b) in zip(knots, knots[1:]):
        if s <= stop:
            break
    d = stop-start
    t = (s-start)/d
    def component(p, q, m, n):
        delta = (q-p)/d
        c, k = 3*delta-2*m-n, m+n-2*delta
        return p+d*t*(m+t*(c+t*k)), m+t*(2*c+3*t*k)
    x, dx = component(x, u, -sin(a), -sin(b))
    y, dy = component(y, v, cos(a), cos(b))
    return x, y, atan2(-dx, dy)


def _strip(mat, rows, smooth=False):
    """Successive cross sections; columns run left to right."""
    n = len(rows[0])
    mesh(mat, [v for row in rows for v in row],
         [(i, i+1, i+n+1, i+n) for j in range(len(rows)-1)
          for i in range(j*n, j*n+n-1)], smooth)


def _boulder(rng, x, y, z, size, snowy=False):
    # Irregular, bedded lake stone with a narrower upper face and a dark tide line.
    key = ('frostRock' if snowy else 'lakeRock') + str(rng.randrange(13))
    with instance(key, (x, y, z), rng.random()*tau, size) as create:
        if not create:
            return
        n = rng.randrange(10, 16)
        height, width = rng.uniform(.18, .43), rng.uniform(.27, .56)
        base = []
        for i in range(n):
            t = (i+rng.uniform(-.25, .25))*tau/n
            k = rng.uniform(.84, 1.12)
            base.append((.62*k*cos(t), width*k*sin(t), rng.uniform(-.041, .041)+.063*cos(t)))
        def layer(k, h, dx):
            return [(a*k+dx+rng.uniform(-.023, .023), b*k, h+c) for a, b, c in base]
        a, b = layer(.86, -.41, -.06), layer(1, .017, 0)
        c, d = layer(.94, height*.69, .017), layer(.68, height, .058)
        mat = rng.choice(('stone', 'darkStone', 'stone'))
        for color, low, high in (('wetStone', a, b), (mat, b, c), (mat, c, d)):
            _strip(color, [low+[low[0]], high+[high[0]]])
        cap = mat
        if snowy and rng.random() < .86:
            e = layer(.61, height+.064, .058)
            _strip('snow', [d+[d[0]], e+[e[0]]], True)
            d = e
            cap = 'snow'
        elif not snowy and rng.random() < .56:
            for _ in range(14):
                x0, y0, z0 = rng.choice(d)
                r = rng.uniform(.025, .096)
                ball('grassDark', (x0, y0, z0), (r*1.14, r, r*.49), 7, 4)
        mesh(cap, d+[(.06, 0, height+(.098 if cap == 'snow' else .043))],
             [(i, (i+1)%n, n) for i in range(n)], True)


def _marsh(rng, x, y, scale):
    with instance('sedgeFan'+str(rng.randrange(4)), (x, y, -.055), rng.random()*tau, scale) as create:
        if not create:
            return
        for j in range(34):
            a = rng.random()*tau
            dx, dy = cos(a), sin(a)
            r, length = rng.uniform(.02, .38), rng.uniform(.27, .86)
            w = rng.uniform(.009, .023)
            lean = rng.uniform(.12, .52)
            rows = []
            for t in (0, .45, .8, 1):
                u, v = (r+lean*t*t)*dx, (r+lean*t*t)*dy
                h = length*t - lean*t**3*.43
                rows.append([(u-s*dy*w*(1.01-t), v+s*dx*w*(1.01-t), h) for s in (-1, 1)])
            _strip(rng.choice(('reed', 'grassLight', 'grassDark', 'grass')), rows, True)
            if j % 8 == 0:
                tip = ((r+.18)*dx, (r+.18)*dy, length+.24)
                rod('reed', (r*dx, r*dy, 0), tip, .008, .004, 4)
                rod('#99734B', tip, (tip[0]+.03*dx, tip[1]+.03*dy, tip[2]+.12), .015, .008, 5)


def _weathered_face(rng, mat, polygon, point, depth, bevel):
    """Raised bed with a worn arris. point(u,v,d) maps CCW face coordinates to world."""
    n = len(polygon)
    verts = [point(u, v, 0) for u, v in polygon]
    verts.extend(point(u, v, depth-bevel) for u, v in polygon)
    for i, (u, v) in enumerate(polygon):
        # Each corner recedes along both adjacent edges, including on wedge stones.
        du = dv = 0
        for a, b in (polygon[i-1], polygon[(i+1)%n]):
            t = min(.22, rng.uniform(.57, 1.59)*bevel/max(.001, hypot(u-a, v-b)))
            du += (a-u)*t
            dv += (b-v)*t
        verts.append(point(u+du, v+dv, depth))
    faces = [(i+k, j+k, j+n+k, i+n+k) for k in (0, n)
             for i in range(n) for j in ((i+1)%n,)]
    mesh(mat, verts, faces+[tuple(range(2*n, 3*n))])


def _clip(profile, distance):
    """Keep points inside a half plane; introduce a corner at each bed intersection."""
    result = []
    for i, p in enumerate(profile):
        q = profile[i-1]
        a, b = distance(*q), distance(*p)
        if a*b < 0:
            t = a/(a-b)
            result.append((q[0]+t*(p[0]-q[0]), q[1]+t*(p[1]-q[1])))
        if b >= 0:
            result.append(p)
    return result


def _crevice(rng, x, y, z, scale, snowy=False):
    # Bryophytes form cushions along joints; only some carry fern-like wall rue.
    key = ('dormantMoss' if snowy else 'wallMoss')+str(rng.randrange(5))
    with instance(key, (x, y, z), 0, scale) as create:
        if not create:
            return
        for _ in range(16):
            r = rng.uniform(.015, .062)
            mat = rng.choice(('grassDark', 'soil') if snowy else ('grassDark', 'grass', 'grassLight'))
            ball(mat, (0, rng.gauss(0, .135), rng.gauss(0, .027)), (.53*r, 1.6*r, r), 7, 4)
        if not snowy and rng.random() < .68:
            for _ in range(9):
                a = rng.random()*tau
                u, v = rng.uniform(.06, .22)*cos(a), rng.uniform(.08, .24)*sin(a)
                h = rng.uniform(.08, .32)
                _strip(rng.choice(('leaf', 'leafLight', 'grassDark')),
                       [[(t*u-s*v*k, t*v+s*u*k, h*t*(1.3-t)) for s in (-1, 1)]
                        for t, k in ((0, .019), (.41, .105), (.8, .061), (1, .003))], True)


def _ashlar(rng, half, w, outer, grade, side, snowy):
    # The final bed meets the top of the outer ring exactly. Cut each course
    # against its own chord, so even narrow haunch blocks bear on the arch.
    beds = round(outer/.31)
    step = outer/beds
    def point(u, v, d):
        return (side*(w+d), side*u, v)
    def cut(z):
        return sqrt(max(0, outer**2-(z-_SPRING)**2))
    for row in range(beds+2):
        z = _SPRING+step*row+.005
        top = z+step-.011
        inner, foot = cut(top), cut(z)
        for sign in (-1, 1):
            start = inner
            while start < half and grade(start) > z:
                end = start+rng.uniform(.65, 1.31)
                if end > half-.31:
                    end = half
                lo, hi = start+.005, end-.005
                if hi <= lo:
                    break
                profile = [(lo, z), (hi, z), (hi, top), (lo, top)]
                profile = _clip(profile, lambda u, v: u-foot+(foot-inner)*(v-z)/(top-z))
                profile = _clip(profile, lambda u, v: grade(u)-v)
                if len(profile) >= 3:
                    depth = rng.uniform(.024, .043)
                    shade = sin(start*1.8+row*.57)+.7*cos(start*3.2-row*.49)
                    mat = 'wetStone' if top < .3 else 'darkStone' if shade < -1.35 else 'stone'
                    _weathered_face(rng, mat, [(sign*u, v) for u, v in profile[::sign]],
                                    point, depth, .012)
                    mid = (lo+hi)/2
                    if mid > foot+.17 and z < grade(mid)-.2 and rng.random() < (.76 if z < .6 else .13):
                        _crevice(rng, *point(sign*mid, z, depth), rng.uniform(.4, 1.28), snowy)
                start = end


def _arch(rng, half, w, radius, grade, snowy):
    outer = radius+.38
    count = 2*round(pi*radius/.72)+1
    angles = [pi*(i/count-.5) for i in range(count+1)]
    def arc(a, r):
        return r*sin(a), _SPRING+r*cos(a)
    # Soffit is one continuous barrel, recessed behind the two projecting rings.
    _strip('darkStone', [[(x, *arc(a, radius)) for x in (w, -w)] for a in angles], True)
    # Radial joints continue inside the vault; water-darkened springers.
    for i, (a, b) in enumerate(zip(angles, angles[1:])):
        start = -w
        while start < w:
            end = start+rng.uniform(.82, 1.37)
            if end > w-.31:
                end = w
            r = radius-rng.uniform(.009, .019)
            mat = 'wetStone' if arc((a+b)/2, r)[1] < .45 else 'darkStone' if i%5 else 'stone'
            _strip(mat, [[(x, *arc(t, r)) for x in (end-.006, start+.006)]
                         for t in (a+.0016, b-.0016)])
            start = end
    edge = [(-half, _SPRING)] + [arc(a, outer) for a in angles] + [(half, _SPRING)]
    for side in (-1, 1):
        x = side*w
        def fascia(mat, profile):
            mesh(mat, [(x, y, z) for y, z in profile],
                 [tuple(range(len(profile)))[::side]])
        for (y0, z0), (y1, z1) in zip(edge, edge[1:]):
            fascia('darkStone', [(y0, z0), (y1, z1), (y1, grade(y1)), (y0, grade(y0))])
        _ashlar(rng, half, w, outer, grade, side, snowy)
        for i, (a, b) in enumerate(zip(angles, angles[1:])):
            fascia('darkStone', [arc(a, radius), arc(b, radius), arc(b, outer), arc(a, outer)])
            a, b = a+.0016, b-.0016
            key = i == count//2
            rim = outer+(.055 if key else 0)
            profile = [arc(a, radius), arc(b, radius), arc(b, rim), arc(a, rim)]
            mat = 'paleStone' if key or rng.random() < .14 else 'stone'
            if profile[0][1] < .22 and profile[1][1] < .22:
                mat = 'wetStone'
            thick = .119 if key else rng.uniform(.075, .094)
            _weathered_face(rng, mat, [(side*y, z) for y, z in profile[::side]],
                            lambda u, v, d: (x+side*d, side*u, v), thick, .014)


def _railing(w, half, grade, snowy):
    # Open stone rails with waisted supports, lotus-bud finials and a central tablet.
    bays = 11 if half > 10 else 9
    corners = [(1, .83), (.83, 1), (-.83, 1), (-1, .83),
               (-1, -.83), (-.83, -1), (.83, -1), (1, -.83)]
    extent = half+3 if snowy else half
    ys = [(2*i/bays-1)*extent for i in range(bays+1)]
    for side in (-1, 1):
        x = side*(w-.145)
        for y in ys:
            z = grade(y)
            # Chamfered square shaft, flared foot and a double collar.
            _strip('stone', [[(x+r*u, y+r*v, z+h) for u, v in corners+[corners[0]]]
                             for h, r in ((-.07, .148), (.16, .148), (.21, .13), (.23, .13),
                                          (.27, .108), (.91, .108), (.94, .123), (.97, .123),
                                          (.984, .116), (1.01, .121))])
            box('paleStone', (x, y, z+1.02), (.265, .265, .085))
            ring('stone', (x, y, z+1.06), [(.105, 0), (.078, .036), (.11, .086),
                 (.092, .151), (.049, .182), (0, .23)], 20)
            for j in range(8):
                u, v = cos(j*pi/4), sin(j*pi/4)
                path('stone', [(x+u*r, y+v*r, z+h) for r, h in
                               ((.078, 1.098), (.11, 1.15), (.089, 1.205), (.038, 1.254))],
                     [.007, .014, .011, .002], 6)
            if snowy:
                ball('snow', (x, y, z+1.237), (.101, .1, .059), 8, 4)
        for i, (a, b) in enumerate(zip(ys, ys[1:])):
            def rail(mat, height, width, depth):
                beam(mat, (x, a, grade(a)+height), (x, b, grade(b)+height), width, depth)
            rail('darkStone', -.048, .39, .19)
            rail('stone', .109, .185, .203)
            rail('paleStone', .87, .164, .146)
            rail('stone', .779, .134, .041)
            rail('paleStone', .942, .131, .025)
            if snowy:
                rail('snow', .973, .172, .059)
            if i == bays//2:
                rail('stone', .5, .117, .62)
                for s in (-1, 1):
                    for j in (-1, 0, 1):
                        cy, cz = j*(b-a)*.236, grade(a)+.51
                        path('paleStone', [(x+.063*s, cy+(.111+.026*cos(8*t))*sin(t),
                             cz+(.111+.026*cos(8*t))*cos(t)) for t in (k*tau/32 for k in range(33))], .012, 5)
                        rod('paleStone', (x+.057*s, cy, cz), (x+.076*s, cy, cz), .048, .041, 8)
            else:
                for t in (.32, .68):
                    y = a+(b-a)*t
                    h = grade(a)*(1-t)+grade(b)*t
                    box('stone', (x, y, h+.5), (.108, .125, .605))
                    for z, width in ((.235, .239), (.72, .25), (.775, .375)):
                        box('stone', (x, y, h+z), (.13, width, .087))


def _shore_tuft(rng, x, y, z, size, snowy):
    """Folded blades rooted together on a slope; winter stems lose their tips."""
    key = ('stubble' if snowy else 'bankTuft')+str(rng.randrange(6))
    with instance(key, (x, y, z), rng.random()*tau, size) as create:
        if not create:
            return
        for _ in range(37):
            angle = rng.random()*tau
            u, v = cos(angle), sin(angle)
            reach, h = rng.uniform(.06, .36), rng.uniform(.13, .53)
            mat = rng.choice(('#96754f', '#b79a70', '#746443') if snowy else
                             ('grassDark', 'grass', 'grassLight', 'reed'))
            width = rng.uniform(.005, .014)
            _strip(mat, [[(u*r-v*s, v*r+u*s, h*t-.16*t**3-.026) for s in (-k, k)]
                         for t, r, k in ((-.3, .008, width), (.37, .24*reach, width),
                                         (.8, .63*reach, width*.67), (1, reach, .0006))], True)


def _road_width(w, snowy, t):
    return w+((4.3 if snowy else 3.5)-w)*t*t*(3-2*t)


def _revetment(rng, sections, sign, side):
    # Return courses follow the sloping wing wall, dying out under the turf.
    for a, b in zip(sections, sections[1:]):
        xa, ya, ha = a[4]
        xb, yb, hb = b[4]
        if max(ha, hb) < .44:
            break
        length = hypot(xb-xa, yb-ya)
        def face(u, z, d):
            t = u/length
            h = ha+t*(hb-ha)
            toe = (a[6][0]-xa)*(1-t)+(b[6][0]-xb)*t
            return (xa+t*(xb-xa)+toe*(h-z)/(h+.5)+sign*d, ya+t*(yb-ya), z)
        z = -.11
        while z < max(ha, hb):
            block = [(0, z), (length, z), (length, z+.292), (0, z+.292)]
            block = _clip(block, lambda u, v: ha+(hb-ha)*u/length-v)
            if len(block) >= 3:
                _weathered_face(rng, 'wetStone' if z < .3 else 'stone', block[::sign*side],
                                face, rng.uniform(.045, .068), .011)
            z += .302


def _approach(rng, side, half, end, w, grade, snowy):
    # A short stone return supports the last rail. Beyond, the bank spreads
    # into a convex turf shoulder, an eroding scarp and a drowned gravel toe.
    for sign in (-1, 1):
        sections = []
        count = 54
        for i in range(count+1):
            t = i/count
            d = half+(end-half)*t
            y, h = side*d, grade(d)
            eased = t*t*(3-2*t)
            road = _road_width(w, snowy, t)
            irregular = sin(pi*t)*(.39*sin(1.23*d+sign)+.22*cos(2.1*y)+rng.uniform(-.085, .085))
            run = max(.26*t, (16-road)*eased+irregular)
            edge = road+run
            shoulder = edge-min(run*.83, (h-.35)*1.28)
            crest = h-.05*eased
            lip = crest-min(crest-.35, run*.92)
            toe = edge+.96*eased
            row = [(road, h), (shoulder, crest), (shoulder+(edge-shoulder)*.35, .82*crest+.18*lip),
                   (shoulder+(edge-shoulder)*.8, .27*crest+.73*lip), (edge, lip),
                   (edge+.33*(toe-edge), .08+(lip-.35)*.31), (toe, -.5)]
            sections.append([(sign*x, y, z) for x, z in row])
            if not i:
                continue
            if i%2 == 0 or rng.random() < .28:
                x = sign*(edge+.27*eased+rng.uniform(.04, .31))
                _boulder(rng, x, y, rng.uniform(-.065, .12), rng.uniform(.47, 1.53), snowy)
                for _ in range(rng.randrange(5)):
                    _boulder(rng, x+sign*rng.uniform(.14, .71), y+rng.uniform(-.29, .3),
                             rng.uniform(-.03, .057), rng.uniform(.12, .52), snowy)
                if not snowy and sin(.87*d+sign) > -.3 and t > .23:
                    _marsh(rng, x+sign*.53, y, rng.uniform(.46, 1.09))
            if run > .19:
                for _ in range(rng.randrange(3 if snowy else 4, 6 if snowy else 11)):
                    j = rng.randrange(1, 5)
                    (x0, z0), (x1, z1) = row[j:j+2]
                    f = rng.random()
                    if not snowy or (j >= 3 and rng.random() < .36):
                        _shore_tuft(rng, sign*(x0+f*(x1-x0)), y, z0+f*(z1-z0),
                                    rng.uniform(.46, 1.42), snowy)
        for k, mat in enumerate(('grass', 'grass', 'grassDark', 'soil', 'darkStone', 'wetStone')):
            if snowy and k < 3:
                mat = 'snow'
            _strip(mat, [row[k:k+2] for row in sections[::side*sign]], True)
        _revetment(rng, sections[::2], sign, side)
        for i, (d, x) in enumerate(((14.6, 5.18), (18.6, 10.8))):
            tree(sign*x, side*d, grade(d)-.105, 'bare' if snowy else ('peach', 'willow')[i],
                 rng.uniform(.85, 1.13))
            if not snowy:
                for _ in range(48):
                    dx, dy = rng.uniform(-1, 1), rng.uniform(-.82, .82)
                    _shore_tuft(rng, sign*(x+dx), side*(d+dy), grade(d+dy)-.047,
                                rng.uniform(.45, 1.21), False)
    # Vertical end below the masonry.
    mesh('stone', [(-w, side*half, -.52), (w, side*half, -.52),
                   (w, side*half, grade(half)), (-w, side*half, grade(half))],
         [(0, 1, 2, 3)[::side]])


def _grit(rng, w, half, grade):
    # Sand and broken flakes settle at rail feet and in the cross joints.
    for sign in (-1, 1):
        for _ in range(57):
            y = rng.uniform(-half, half)
            x = sign*(w-.29-rng.expovariate(4.7))
            for _ in range(rng.randrange(6, 21)):
                u, v = x+rng.gauss(0, .058), y+rng.gauss(0, .14)
                if abs(u) > w-.26:
                    continue
                r = rng.uniform(.003, .019)
                mat = rng.choice(('soil', 'darkStone', 'paleStone', 'stone'))
                ball(mat, (u, v, grade(v)+.011), (r, r*.72, r*.46), 5, 3)
            if abs(x) > w-.38:
                _crevice(rng, sign*(w-.264), y, grade(y)+.018, rng.uniform(.49, .97))


def _thaw(rng, w, end, grade):
    # Shadowed (-X) half remains white. A blue-grey granular fringe, little
    # melt channels and islands of firn separate fresh snow from wet flags.
    rows = []
    for i in range(481):
        y = (i/240-1)*end
        sun = min(1, max(0, (17-abs(y))/10))
        sun = sun*sun*(3-2*sun)
        scallop = .58*cos(.91*y)+.25*sin(2.24*y)+.112*sin(6.1*y)+rng.uniform(-.061, .061)
        edge = w-sun*(w+scallop)
        z = grade(y)
        depth = min(1, (end-abs(y))/.87)
        def drift(x, h):
            return (x, y, z+h*depth)
        rows.append([drift(-w, .024), drift(-w+.19, .107+.016*sin(2*y)),
                     drift(-w*.71, .083+.016*cos(1.83*y)), drift(-w*.52, .069+.011*sin(3*y)),
                     drift(edge-.41, rng.uniform(.063, .077)), drift(edge-.18, rng.uniform(.045, .067)),
                     drift(edge-.061, rng.uniform(.027, .041)), drift(edge, .014), drift(edge+.003, .003)])
        if sun > .16:
            for _ in range(rng.randrange(4)):
                x = edge+rng.expovariate(2.8)
                if x < w-.25:
                    size = rng.uniform(.024, .15)
                    ball(rng.choice(('snow', '#bccacc')), (x, y, z+.011),
                         (size, size*rng.uniform(.53, 1.36), size*.24), 9, 4)
    _strip('snow', [r[:6] for r in rows], True)
    _strip('#d9e3e8', [r[5:7] for r in rows], True)
    _strip('#b1bfc2', [r[6:] for r in rows], True)


def _crossing(rng, length, width, span, snowy=False):
    half, w, radius = length/2, width/2, span/2
    end = _RETURN
    crown = radius+_SPRING+.78
    slope = (crown-_LEVEL)/(end-half/2)
    def grade(y):
        d = abs(y)
        return crown-slope*d*d/(2*half) if d < half else _LEVEL+slope*max(0, end-d)
    _arch(rng, half, w, radius, grade, snowy)
    _railing(w, half, grade, snowy)
    for side in (-1, 1):
        _approach(rng, side, half, end, w, grade, snowy)
    # Widen the laid courses with the bank, including the narrow northern decks.
    def paved_x(x, y):
        return x*_road_width(w, snowy, max(0, (abs(y)-half)/(end-half)))/w
    ys = [-end]
    while ys[-1] < end:
        b = ys[-1]+rng.uniform(.38, .64)
        ys.append(end if b > end-.31 else b)
    _strip('darkStone', [[(paved_x(x, y), y, grade(y)-.004) for x in (-w, w)] for y in ys])
    def paving(x, y, d):
        return (paved_x(x, y), y, grade(y)-.005+d)
    for a, b in zip(ys, ys[1:]):
        x = -w
        while x < w:
            next_x = x+rng.uniform(.69, 1.32)
            if next_x > w-.32:
                next_x = w
            mat = rng.choice(('wetStone', 'darkStone', 'wetStone')) if snowy else 'pathStone'
            if not snowy and rng.random() < .13:
                mat = 'stone'
            tile = [(x+.004, a+.004), (next_x-.004, a+.004),
                    (next_x-.004, b-.004), (x+.004, b-.004)]
            _weathered_face(rng, mat, tile, paving, rng.uniform(.013, .017), .007)
            x = next_x
    if snowy:
        _thaw(rng, w, end, grade)
    else:
        _grit(rng, w, half, grade)
        for _ in range(24):
            _drift(rng, rng.choice((-1, 1))*rng.uniform(w-1.45, w-.39),
                   rng.uniform(-half, half), .014, rng.choice(('petal', 'peach')),
                   rng.randrange(6, 23), grade, w-.08)
    return crown+.009


def _distant_tree(rng, x, y, z, kind, growth=1):
    # Share crooked trunks and forked limbs across the long, open reaches.
    # Several small sprays per limb leave gaps against the sky; the trailing
    # shoots extend below the leaf mass, not down to a common horizontal cut.
    with instance('far'+kind+str(rng.randrange(5)), (x, y, z), rng.random()*tau,
                  growth*rng.uniform(.78, 1.25)) as create:
        if not create:
            return
        u = rng.uniform
        bole = [(0, 0, -.18), (.14, .04, .56), (.09, -.12, 1.23),
                (.36, -.14, 1.83), (.48, .04, 2.49)]
        path('bark', bole, [.37, .28, .24, .19, .13], 9)
        for i in range(7):
            a = i*2.39996+u(-.31, .31)
            root = bole[2+i%3]
            elbow = (root[0]+.86*cos(a), root[1]+.86*sin(a), root[2]+u(.64, 1.18))
            fork = (elbow[0]+.84*cos(a+.38), elbow[1]+.84*sin(a+.38), elbow[2]+u(.74, 1.62))
            path('bark', (root, elbow, fork), [.155, .097, .046], 6)
            for j in range(4):
                b = a+j*1.17-1.63+u(-.28, .28)
                p = fork if j else elbow
                mid = (p[0]+.59*cos(b), p[1]+.59*sin(b), p[2]+u(.16, .66))
                tip = (mid[0]+.56*cos(b-.3), mid[1]+.56*sin(b-.3), mid[2]+u(.12, .79))
                path('bark', (p, mid, tip), [.05, .027, .007], 4)
                if kind == 'bare':
                    for k in (-1, 1):
                        rod('bark', tip, (tip[0]+.44*cos(b+k), tip[1]+.44*sin(b+k),
                                         tip[2]+u(.13, .72)), .012, .002, 3)
                elif kind == 'peach':
                    crown(rng.choice(('peach', 'petal')), mid, u(.62, .98), u(.32, .61), b, .91)
                    crown('peach', tip, u(.49, .76), u(.29, .46), b+.64, 1.14)
                else:
                    crown('leafDark' if not j else 'leaf', mid, .98, .81, b, .91)
                    crown('willow', tip, .86, .67, b+.58, .77)
                    for k in (-1, 1):
                        length = min(tip[2]-.24, u(1.23, 3.78))
                        dx, dy = cos(b+.63*k), sin(b+.63*k)
                        points = [(tip[0]+dx*r, tip[1]+dy*r, tip[2]-t*length)
                                  for r, t in ((0, 0), (.47, .16), (.64, .59), (.51, 1))]
                        _strip('crownwillow', [[(px-dy*w, py+dx*w, pz),
                                                 (px+dy*w, py-dx*w, pz)]
                                                for (px, py, pz), w in
                                                zip(points, (.25, .41, .29, .07))], True)
                        path('willow', points, [.015, .011, .008, .002], 3)


def _avenue(rng, start, stop, snowy=False, knots=None):
    def frame(s):
        return _frame(knots, s) if knots else (0, s, 0)
    def relief(s):
        if snowy:
            return 0, 0
        f = min(1, (s-start)/32, (stop-s)/32)
        f = f*f*(3-2*f)
        return f*(.98*sin(.035*s)+.44*sin(.089*s)), f*(.064*sin(.043*s)+.035*cos(.092*s))
    def near(s):
        return min(s-start, stop-s) < 46 or abs(s) < 107 or (not snowy and s < -145)
    road = 4.3 if snowy else 3.5
    # Separate planting stream: neither prototype creation nor orchard age
    # should change the next bridge's masonry, trees or near-camera details.
    grove = Random(f'Su Di {start}') if knots and not snowy and stop > 175 else None
    samples = []
    sections = []
    s = start
    while True:
        cx, cy, a = frame(s)
        dx, dy = cos(a), sin(a)
        widening, rise = relief(s)
        ends = s in (start, stop)
        banks = []
        for sign in (-1, 1):
            wave = .52*sin(.46*s+sign)+.33*cos(.91*s)+rng.uniform(-.18, .18)
            landing = not snowy and sign == -1 and abs(s+171.3) < 2.7
            edge = 16 if ends or landing else 16+widening+wave
            ripple = 0 if ends or landing else .093*sin(s*.34+sign)+rng.uniform(-.044, .044)
            shoulder = road if ends else road+rng.uniform(.05, .39)
            h = .35+rise+ripple
            profile = ((shoulder, _LEVEL+rise), (edge-1.46, .35+rise+ripple*.63),
                       (edge, h), (edge+.317, .08), (edge+.96, -.5))
            banks.append([(cx+sign*x*dx, cy+sign*x*dy, z) for x, z in profile])
            # The garden landing and the western fork at Dongpu
            # are walkable; keep their mouths free of revetment rocks.
            if ends or landing or (not snowy and sign < 0 and 2040 < s < 2051):
                continue
            close = near(s)
            with group(None, (cx, cy, 0), a):
                if sin(s*.74)+cos(s*1.09+sign) > -.47:
                    _boulder(rng, sign*(edge+.28), 0, rng.uniform(-.07, .096), rng.uniform(.53, 1.68), snowy)
                    if close:
                        for _ in range(rng.randrange(4)):
                            _boulder(rng, sign*(edge+rng.uniform(.49, 1.1)), rng.uniform(-.3, .31),
                                     .018, rng.uniform(.13, .58), snowy)
                if not snowy and sin(s*.58+sign) > .21:
                    _marsh(rng, sign*(edge+rng.uniform(.77, 1.34)), 0, rng.uniform(.54, 1.36))
                if close and (not snowy or sin(.76*s+sign) > .42):
                    for _ in range(rng.randrange(2, 6)):
                        f = rng.random()
                        _shore_tuft(rng, sign*(edge+.31*f), 0, h+(.08-h)*f, rng.uniform(.51, 1.38), snowy)
                if close and not snowy and rng.random() < .63:
                    _shore_tuft(rng, sign*(shoulder+.11), 0, .382+rise, rng.uniform(.37, .81), False)
        sections.append(banks[0][::-1]+banks[1])
        if grove:
            samples.append((s, a, banks))
        if s >= stop:
            break
        s = min(stop, s+(rng.uniform(.41, .88) if near(s) else rng.uniform(1.48, 2.87)))
    materials = ('wetStone', 'soil', 'grassDark', 'grass', 'pathStone',
                 'grass', 'grassDark', 'soil', 'wetStone')
    for i, mat in enumerate(materials):
        if snowy and 2 <= i <= 6:
            mat = 'snow' if i != 4 else '#dee7ed'
        _strip(mat, [row[i:i+2] for row in sections], True)
    for side in (-1, 1):
        for row, x in enumerate((road+1.65, 14.12)):
            s = start+1.9+row*2.8
            j = row
            while s < stop-1.2:
                species = 'bare' if snowy else ('peach' if j%2 else 'willow')
                station, setback, growth = s, 0, 1
                if grove and s > 175 and not near(s) and abs(s-2210.255) > 43:
                    # Preserve the historic paired planting, but vary tree age
                    # and stagger stems. The taller switches fall over water.
                    station += grove.uniform(-1.86, 1.86)
                    setback = grove.uniform(-1.39, .13) if row else grove.uniform(1.07, 1.92)
                    if species == 'willow':
                        growth = grove.uniform(1.37, 1.98) if row else grove.uniform(.74, .99)
                    else:
                        growth = grove.uniform(.68, 1.03)+.11*sin(.082*s+side)
                cx, cy, a = frame(station)
                widening, rise = relief(station)
                offset = side*(x+setback+row*widening+rng.uniform(-.57, .57))
                tx, ty = cx+offset*cos(a), cy+offset*sin(a)
                # Leave the paired rows unbroken except at measured paths
                # to the two side embankments and the Renfeng portico.
                if not snowy and ((side < 0 and ((row and abs(s+171.3) < 3.9) or 2043.6 < s <= 2050.8))
                                  or (side > 0 and abs(s-2210.255) < (3.9 if row else 2.15))):
                    s += 5.8
                    continue
                if near(s) or (not snowy and abs(s-2210.255)<41):
                    tree(tx, ty, .29+rise, species, rng.uniform(.79, 1.24))
                    if not snowy:
                        grass(tx, ty, .36+rise, 1.23, 64)
                else:
                    _distant_tree(rng, tx, ty, .29+rise, species, growth)
                j += 1
                s += rng.uniform(5.35, 7.45) if near(s) else rng.uniform(6.25, 8.46)
    if grove:
        from sudi_groves import plant
        plant(grove, start, stop, frame, relief, samples)


def _drift(rng, x, y, z, mat, count, grade=None, limit=None):
    # Windrows of asymmetric, slightly cupped petals on paving or calm shallows.
    verts, faces = [], []
    for _ in range(count):
        a = rng.random()*tau
        d = rng.uniform(.016, .029)
        u, v = d*cos(a), d*sin(a)
        cx, cy = x+rng.gauss(0, .38), y+rng.gauss(0, .18)
        n = len(verts)
        if limit is not None and abs(cx) > limit:
            continue
        # Heart-shaped petal with a cleft at the wide end and a shallow keel.
        for f,w,h in ((0,0,.001),(-1,0,0),(-.56,-.36,.002),(.16,-.61,.003),
                      (.79,-.54,.004),(1,-.24,.005),(.83,.02,.003),(.96,.28,.005),
                      (.67,.52,.004),(.18,.58,.005),(-.49,.39,.002)):
            b = cy+f*v+w*u
            verts.append((cx+f*u-w*v, b, z+h+(grade(b) if grade else 0)))
        faces.extend((n, n+j, n+1+j%10) for j in range(1,11))
    if faces:
        mesh(mat, verts, faces)


def _moored_skiff():
    # Unoccupied punt tied up below the east bank. It shares the bank's frame
    # rather than the bobbing, travelling frame used by the manned sculls.
    with group(None, (11.6, 13.52, 0), .59):
        def breadth(x):
            return .635-.42*(abs(x)/2.36)**2.38
        def sheer(x):
            return .309+.235*(abs(x)/2.36)**3+.022*x
        stations = [i*2.36/16 for i in range(-16, 17)]
        sections = []
        for x in stations:
            w, h = breadth(x), sheer(x)
            k = -.21+.24*(x/2.36)**4
            sections.append([(x, y*w, z) for y, z in
                             ((-.68, .115), (-.92, h), (-1, h), (-.95, .113), (-.69, k),
                              (.69, k), (.95, .113), (1, h), (.92, h), (.68, .115))])
        # A sealed inner skin is distinct from the keel, which is below the waterline.
        _strip('darkWood', [[row[0], row[-1]] for row in sections])
        for j in range(9):
            _strip('wood' if j in (1, 7) else 'darkWood', [r[j:j+2] for r in sections], True)
        for s in (-1, 1):
            x = s*2.36
            w, h = breadth(x), sheer(x)
            mesh('darkWood', [(x, -w, h), (x, -.69*w, .03), (x, .69*w, .03), (x, w, h)],
                 [(0, 1, 2, 3)[::s]])
            beam('wood', (x, -w, h), (x, w, h), .062)
            path('wood', [(x, s*breadth(x), sheer(x)) for x in stations], .031, 8)
            path('darkWood', [(x, s*breadth(x)*.99, sheer(x)-.072) for x in stations], .018, 6)
        for i in range(-13, 14):
            x = i*.174
            box('wood', (x, 0, .133), (.171, 1.442*breadth(x), .031))
            for sign in (-1,1):
                y = sign*.53*breadth(x)
                rod('patina',(x,y,.146),(x,y,.151),.007,n=8)
        for x in (-1.58, -.45, .87, 1.72):
            box('wood', (x, 0, sheer(x)-.091), (.232, breadth(x)*1.82, .049))
        # A split-bamboo creel and an oar resting across two thwarts.
        with group(None, (.27, .11, .148)):
            ring('#906338', (0, 0, 0), [(.15, 0), (.213, .16), (.17, .278), (.128, .31),
                                        (.115, .31), (.119, .23), (0, .157)], 24)
            for i in range(15):
                z = .016+.019*i
                r = .15+.406*z if z < .16 else .215-.407*(z-.16)
                ring('wood', (0, 0, z), [(r, -.006), (r+.006, 0), (r, .006)], 24)
            path('wood', [(.129*cos(t*pi/16), 0, .31+.155*sin(t*pi/16)) for t in range(17)], .011, 6)
        rod('wood', (-1.66, -.26, .306), (1.26, -.37, .292), .026, .021, 10)
        box('darkWood', (-1.46, -.27, .306), (.62, .11, .036), -.038)
        rod('darkWood', (2.36, 1.24, -.49), (2.36, 1.24, .92), .089, .078, 12)
        for h in (.595, .616, .637):
            ring('#b59564', (2.36, 1.24, h), [(.079, -.011), (.096, 0), (.079, .011)], 18)
        path('#b59564', [(2.36, .15+1.01*t, .59+.025*t-.79*t*(1-t))
                         for t in (j/16 for j in range(17))], .013, 7)


def _carp(rng, x, y, yaw, feeding):
    # Fish at the steps rise with mouths above the surface; the outer
    # shoals cruise lower. Keep every fin, eye and scale on the fish instance.
    variant = rng.randrange(4) + (0 if feeding else 4)
    z = rng.uniform(-.146, -.084) if feeding else rng.uniform(-.24, -.12)
    with instance('huagangCarp'+str(variant), (x, y, z), yaw, rng.uniform(.81, 1.26)) as create:
        if not create:
            return
        mat, highlight = (('#b93417', '#f69044'), ('#dc501e', '#ffb657'),
                          ('#992717', '#e75e28'), ('#d97b23', '#ffcf78'))[variant%4]
        bend = rng.uniform(-.068, .068)
        pitch = .14 if feeding else .064
        def line(x):
            return bend*(min(0, x)/.22)**2, pitch*x+.012*cos(13*x)
        def flank(x, r, angle):
            y, h = line(x)
            return x, y+r*cos(angle), h+1.18*r*sin(angle)
        profile = ((-.227, .009), (-.21, .018), (-.16, .026), (-.12, .041),
                   (-.065, .057), (-.016, .065), (.042, .066), (.083, .061),
                   (.109, .054), (.139, .041), (.167, .023), (.181, .012))
        n = 32 if feeding else 18
        rows = [[flank(x, r, tau*i/n) for i in range(n+1)] for x, r in profile]
        _strip(mat, rows, True)
        # Forked translucent-looking caudal and swept dorsal membranes, with
        # progressively shorter rays. Paired pectorals spread as the head rises.
        def fan(rows):
            _strip('#c23e1b', rows, True)
            for row in rows[::2]:
                path(highlight, row, [.0021, .0014, .0004], 4)
        tail = []
        for i in range(-10, 11):
            t = i/10
            dx = .05+.053*abs(t)**1.6
            tail.append([(-.212-dx*f, bend*(.93+.62*f), line(-.212)[1]+t*(.014+.078*f))
                         for f in (0, .51, 1)])
        fan(tail)
        dorsal = []
        for i in range(17):
            t = i/16
            x = -.139+.213*t
            r = .034+.042*sin(2.18*t)
            dorsal.append([(x-.033*f, line(x)[0]+.008*f, line(x)[1]+r+f*(.021+.025*t**3))
                           for f in (0, .55, 1)])
        fan(dorsal)
        for s in (-1, 1):
            fan([[(.088-.037*t-f*(.038+.051*t), s*(.043+.068*f-.017*f*t),
                   line(.073)[1]-.014+f*(.012-.043*t)) for f in (0, .52, 1)]
                 for t in (i/8 for i in range(9))])
            # Amber iris, dark pupil and corneal catch light above the gill.
            h = line(.13)[1]+.024
            ball(highlight, (.13, s*.039, h), (.012, .009, .012), 12, 7)
            ball('black', (.132, s*.044, h+.003), (.008, .006, .008), 12, 7)
            ball('white', (.135, s*.047, h+.008), (.0024, .0021, .0024), 7, 4)
            if feeding:
                path(highlight, [flank(.103-.008*sin(t), .059, t if s>0 else pi-t)
                                 for t in (j*.16-.54 for j in range(12))], .0024, 5)
                path('#db8237', [(.17, .02*s, .047), (.186, .032*s, .041),
                                 (.191, .041*s, .028)], [.0023, .0016, .0004], 5)
        if feeding:
            # Stagger small crescent highlights over the rounded upper flanks.
            for (x0, r0), (x1, r1) in zip(profile[2:8], profile[3:9]):
                for i in range(13):
                    a = .12+i*.24
                    for j in range(3):
                        t = (j+.48+.38*(i%2))/3
                        x, r = x0+t*(x1-x0), r0+t*(r1-r0)
                        _strip(highlight, [[flank(x-.004*cos(k)+d, r+.001, a+.105*k)
                                            for d in (0, .0011)] for k in (-1, 0, 1)], True)
        lip = line(.181)[1]
        ball('#691d16', (.182, 0, lip), (.004, .012, .014), 14, 8)
        path(highlight, [(.183-.006*sin(t), .012*cos(t), lip+.014*sin(t))
                         for t in (i*tau/20 for i in range(21))], .003, 6)


def _feeding_steps(rng):
    for i in range(6):
        x = -16.13-i*.46
        for j in range(-1, 2):
            box('stone' if i < 4 else 'wetStone', (x, -171.3+j*1.035, .15-i*.053),
                (.456, 1.029, .52))
        for side in (-1, 1):
            _crevice(rng, x, -171.3+side*1.53, .41-i*.053, rng.uniform(.51, .94))
    # A silk-robed visitor pauses beside an open bamboo grain hamper.
    person(-17.96, -171.62, .198, 'guest', yaw=-1.46)
    with group(None, (-17.5, -170.98, .251)):
        ring('#986334', (0, 0, 0), [(0, 0), (.12, 0), (.153, .165),
                                    (.139, .17), (.11, .021), (0, .02)], 32)
        for i in range(13):
            r = .122+i*.0026
            ring('#c28c4c', (0, 0, .011+i*.0126), [(r, -.005), (r+.005, 0), (r, .005)], 32)
        for i in range(19):
            a = tau*i/19
            rod('wood', (.12*cos(a), .12*sin(a), .004),
                (.156*cos(a), .156*sin(a), .17), .004, n=5)
        path('wood', [(0, .15*cos(t), .15+.21*sin(t)) for t in
                      (i*pi/24 for i in range(25))], .008, 7)
        ball('#bf873b', (0, 0, .107), (.137, .137, .027), 24, 8)
        for _ in range(134):
            a, r = tau*rng.random(), .13*sqrt(rng.random())
            ball(rng.choice(('#d6ae6b', '#e7c489')), (r*cos(a), r*sin(a), .135-r*r),
                 (.008, .005, .005), 6, 4)
    for _ in range(61):
        x, y = rng.gauss(-19.79, .38), rng.gauss(-171.37, .29)
        ball('#dfb56f', (x, y, .008), (.011, .008, .006), 7, 4)
    for side in (-1, 1):
        for i in range(14):
            x = rng.uniform(-18.3, -16.49)
            y = -171.3+side*rng.uniform(1.68, 2.54)
            _boulder(rng, x, y, .021, rng.uniform(.38, .85))
            _marsh(rng, x, y, rng.uniform(.6, 1.15))
        _wildflowers(rng, -16.03, -171.3+side*2.21, .311)
        grass(-15.46, -171.3+side*2.14, .345, .67, 88)


def _huagang(rng):
    # Flower Harbour: a sheltered pool opening west of the southern landfall,
    # framed by a peach grove, a willow-covered spit and low viewing steps.
    rows = []
    for i in range(81):
        y = -192+i*.5
        neck = min(1, max(0, (y+181)/7))
        neck = neck*neck*(3-2*neck)
        shore = 20-52*neck+1.25*sin(y*.65)+.69*cos(y*1.48)
        back = -49+1.87*cos(.36*y)
        taper = min(1, i/6, (80-i)/9)
        h = -.56+taper*1.02
        rows.append([(back-.87, y, -.53), (back, y, h-.22), (back+4, y, h+.06),
                     (shore-4, y, h), (shore-.63, y, h-.14), (shore+.56, y, -.51)])
        if neck == 1 and taper == 1:
            _boulder(rng, shore-.15, y, .034, rng.uniform(.61, 1.51))
            if rng.random() < .59:
                _marsh(rng, shore+.39, y, rng.uniform(.76, 1.17))
            if i%3 == 0:
                _wildflowers(rng, shore-1.3, y, .33)
            if i%10 == 0:
                tree(shore-2.13, y, .31, 'willow' if i%20 else 'peach', 1.04)
    for i, mat in enumerate(('wetStone', 'grassDark', 'grass', 'grassDark', 'wetStone')):
        _strip(mat, [r[i:i+2] for r in rows], True)
    for x in range(-43, 18, 6):
        if abs(x) > 4:
            tree(x, -185+rng.uniform(-1, 1), .36, rng.choice(('peach', 'willow')), rng.uniform(.8, 1.19))
    # Silt visible between the moving fish under the shallow margin.
    box('wetStone',(-24,-170,-.67),(16,18,.25))
    for _ in range(145):
        x,y=rng.uniform(-30,-18),rng.uniform(-177,-164)
        r=rng.uniform(.038,.17)
        ball(rng.choice(('stone','darkStone','wetStone')), (x,y,-.52), (r*1.27,r,r*.59),9,5)
    _feeding_steps(rng)
    for x, y, yaw, count in ((-20.12, -171.4, .16, 17), (-22.4, -169.1, -.61, 14),
                             (-26.4, -173.1, 1.13, 12), (-24.9, -166.3, -.89, 9)):
        for i in range(count):
            angle = 2.39996*i+yaw+rng.uniform(-.09, .09)
            r = .32*sqrt(i)
            _carp(rng, x+1.11*r*cos(angle), y+r*sin(angle), yaw+rng.uniform(-.63, .63), x > -23)
        _drift(rng, x-.44, y+.68, .008, 'petal', 25)


def _shots(frame, shots):
    x, y, a = frame
    def world(point):
        u, v, z = point
        return x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), z
    return [(world(eye), world(target), lens) for eye, target, lens in shots]


def _pool_frame(south):
    # Mount the whole garden on the tangent through the viewing steps.
    return _advance(_frame(south, -171.3), 171.3)


def carp_shots():
    """Alternate Su scene camera: follow the shoals in to the feeding steps."""
    _, reaches = _alignment()
    return _shots(_pool_frame(reaches[0]), [
        ((-27.4, -156.2, 8.4), (-22.8, -170.3, .65), 35),
        ((-25.6, -164.28, 3.56), (-20.3, -171.04, .52), 38),
        ((-22.86, -168.41, 1.49), (-18.47, -171.49, .77), 35),
        ((-20.91, -169.62, 1.68), (-19.98, -171.37, .02), 39),
        ((-19.37, -170.72, .48), (-20.14, -171.4, .021), 42),
    ])


def su():
    rng = Random(1090)
    bridges, reaches = _alignment()
    for i, knots in enumerate(reaches):
        _avenue(rng, knots[0][0], knots[-1][0], knots=knots)
        if i == len(bridges):
            break
        x, y, a = bridges[i]
        with group(None, (x, y, 0), a):
            z = _crossing(rng, *_SU[i][2:])
            if i == 0:
                person(2.43, 0, z, 'su', yaw=.79)
                _moored_skiff()
    x, y, a = _pool_frame(reaches[0])
    with group(None, (x, y, 0), a):
        _huagang(rng)
    for _ in range(26):
        _drift(rng, rng.uniform(5.5, 15), rng.uniform(-7.8, 7.8), .014,
               rng.choice(('petal', 'peach')), rng.randrange(8, 28))


def _wildflowers(rng, x, y, z):
    with instance('wildIris'+str(rng.randrange(3)), (x, y, z), rng.random()*tau, rng.uniform(.68, 1.32)) as create:
        if not create:
            return
        for _ in range(7):
            a, b = rng.uniform(-.45, .45), rng.uniform(-.36, .36)
            h = rng.uniform(.21, .56)
            rod('grassDark', (a, b, -.063), (a+.035, b, h), .004, .003, 4)
            for j in range(3):
                t = tau*j/3
                u, v = cos(t)*.046, sin(t)*.046
                mesh('#9D91C1', [(a+.035, b, h), (a+.035+u-v*.52, b+v+u*.52, h+.014),
                     (a+.035+u*1.41, b+v*1.41, h-.026), (a+.035+u+v*.52, b+v-u*.52, h+.012)], [(0, 3, 2, 1)])
            ball('saffron', (a+.035, b, h+.009), (.016, .015, .018), 5, 3)
