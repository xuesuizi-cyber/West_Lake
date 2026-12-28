"""From Yingbo north along Su Di to the western fork south of Dongpu.

The two eras share every stone and a single camera on the central crossing.
The water study and the boats are artistic insertions, not surveyed buildings.
"""
from math import atan2, cos, pi, sin, tau
from random import Random

import causeways as dike
import jinsha
from architecture import _roof_facet
from flora import _flower, _spray, _whip, grass, tree
from geo import ball, beam, box, copy_mesh, group, instance, mapped_mesh, mesh, path, ring, rod


# OSM way 590630494, a straight crossing on the branch immediately SOUTH
# of Dongpu. Not 51714396 (a zigzag walk on Yue Lake) or the unroofed
# crossing near Wangshan. X along parapet to Su Di; Y into Yue Lake.
_west = dike._project(120.1308220, 30.2501750)
_east = dike._project(120.1311782, 30.2502713)
_JINSHA = (*dike._project(120.1310001, 30.25022315),
           atan2(_east[1]-_west[1], _east[0]-_west[0]))
_STUDY = (-19.25, -27.8, -pi/2)
_APPROACH = [
    ((-46, 12.5, 3.65), (0, 1.9, 5.46), 23),
    ((-40, 9.3, 3.12), (0, 1.1, 4.88), 23.8),
    ((-34, 6.8, 2.72), (0, .6, 4.34), 25.5),
]
_WALK = [
    ((0, -12, 6.15), (0, 1, 5.12), 36),
    ((0, -11.54, 6.1), (0, 1, 5.12), 36),
    ((0, -10.52, 6), (0, 1, 5.12), 36),
    ((0, -10, 5.95), (0, 1, 5.12), 36),
]
# Stay over the central lane until above the two canopy rows. A rising
# horizon opens the long causeway; the fork appears before the turn west.
_ASCENT = [
    ((0,-9.85,7.93), (0,1.82,4.93), 39),
    ((.51,-7.84,23), (0,13,3.2), 48),
]
_REACHES = [
    ((17,45,117), (-74,206,2.9), 47),
    ((23,314,218), (-92,655,2.4), 44),
    ((-24,953,249), (-65,1340,1.2), 44),
    ((-31,1574,196), (-42,1842,1.5), 43),
    ((-12,1884,104), (-40,2022,2.3), 43),
]
_FORK = [
    ((106,-86,73), (58,-4,1.7), 42),
    ((70,-79,43), (29,-2,2.28), 39),
    ((26,-72,15), (1.76,-.31,3.11), 30),
]
_INLET = [
    ((5.3,-65,5.36), (.29,0,4.01), 24),
    ((.22,-56.1,2.31), (0,0,4.32), 21.7),
    ((0,-55.2,2.14), (0,0,4.38), 21.6),
]
# Reverse telephoto across Yue Lake, looking south down the channel.
_YUE = [
    ((26.4,337,2.35), (-.3,0,7.95), 8.54),
    ((27.6,337,2.28), (0,0,7.81), 8.13),
]


def _renfeng_frame(reach):
    # Perpendicular foot of OSM node 4427428606 on the Dongpu–Kuahong
    # Hermite reach: station 2210.2554, 10.417 m east of the centreline.
    a = dike._frame(reach, reach[0][0]+117.48201)[2]
    return (*dike._project(120.1316645, 30.2518445), a-pi/2)


def _plate(key, width, height, y, z):
    box('lacquer', (0, y+.046, z), (width+.05, .09, height+.05))
    mapped_mesh('plate:sudi_'+key,
                [(u*width, y-.005, z+v*height) for u, v in
                 ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))],
                [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def _bearing(x, y, z, scale=1):
    with instance('JinshaBearing', (x, y, z), scale=scale) as create:
        if not create:
            return
        box('lacquer', (0, 0, .081), (.32, .35, .162))
        for k, (span, depth) in enumerate(((.59, .4), (.88, .66), (1.14, .96))):
            h = .21+.18*k
            box('plumWood', (0, -.12*k, h), (span, .154, .105))
            box('lacquer', (0, -.15*k, h+.076), (.147, depth, .09))
            for side in (-1, 1):
                box('patina', (side*(span/2-.078), -.12*k, h+.086), (.145, .193, .083))
        beam('plumWood', (0, .1, .18), (0, -.85, .63), .104, .134)


def _lantern(x, y, z):
    # Small hexagonal glazed palace lights, with openwork timber caps.
    rod('patina', (x, y, z+.24), (x, y, z+.55), .014, n=6)
    ring('amberPaper', (x, y, z), [(.11, -.235), (.163, -.17), (.163, .17), (.11, .236)], 6)
    for i in range(6):
        a = tau*i/6
        p, q = x+.163*cos(a), y+.163*sin(a)
        rod('lacquer', (p, q, z-.19), (p, q, z+.19), .012, n=5)
    for sign in (-1, 1):
        ring('plumWood', (x, y, z), [(0, sign*.167), (.188, sign*.171),
             (.19, sign*.201), (.116, sign*.244), (.08, sign*.266), (0, sign*.269)][::sign], 6)
    rod('#ab6531', (x, y, z-.24), (x, y, z-.414), .013, .035, 7)


def _renfeng_walk(t):
    # Ease away from the axis of the threshold out to the Su Di shoulder.
    return -.54*t*t*(3-2*t), -3.26-3.976*t, .469-.039*t


def _renfeng_canopy(rng, spine):
    from flora import _along, _blade, _offset
    from geo import crown

    # Alternate fans of glossy camphor leaves along the elbow of each limb.
    # Leave the crooks exposed, with the newest flush above the older wood.
    u = rng.uniform
    branch = _wood(spine, [.205, .153, .105, .062, .017], 8)
    for j in range(4, 17):
        a = j*2.4+u(-.39, .39)
        start = branch[j]
        fork = _offset(start, a, u(.38, .89), u(.11, .55))
        end = _offset(fork, a+u(-.68, .68), u(.27, .85), u(-.22, .51))
        _wood([start, fork, end], [.049, .026, .006])
        with instance('RenfengSprig'+str(j%4), end, a, u(.78, 1.32)) as create:
            if not create:
                continue
            crown('leafDark', (0, 0, .09), .89, .55, .37, 1.19)
            for k in range(9):
                b = k*2.4
                tip = _offset((0, 0, 0), b, u(.4, .94), u(-.22, .49))
                mid = _offset(_along((0, 0, 0), tip, .51), b+.97, .085, .096)
                path('bark', [(0, 0, 0), mid, tip], [.009, .004, .001], 4)
                tint = 'leaf' if tip[2] < .25 else 'leafLight'
                _spray(tint, mid, tip, b+pi/2, .26, u(-.44, .44))
                for m in range(8):
                    p = _along(mid, tip, m/7)
                    c = b+(-1 if m%2 else 1)*u(.49, 1.31)
                    _blade(tint, p, _offset(p, c, u(.085, .164), u(-.048, .093)), c, .031, .02)


def _renfeng_garden():
    from sudi_groves import _thicket

    rng = Random('Renfeng garden')
    u = rng.uniform
    for side in (-1, 1):
        # The two trunks are outside the drip line. A lower limb follows
        # the edge of the walk; the high leaders meet beyond the finial.
        x, y = (-5.13, -.24) if side < 0 else (5.56, -2.28)
        bole = [(x, y, .12), (x+.17, y, 1.21), (x+.29, y+.14, 2.1 if side < 0 else 3.03),
                (x+.28*side, y-.21, 4.23), (x+.31, y+.28, 5.82)]
        _wood(bole, [.64, .428, .35, .29, .17], 12)
        for i in range(5):
            a = tau*i/5
            _wood([bole[1], (x+.44*cos(a), y+.44*sin(a), .53),
                   (x+1.41*cos(a+.28), y+1.41*sin(a+.28), .28)], [.135, .18, .043], 7)
        h = .41 if side > 0 else 0
        _renfeng_canopy(rng, [bole[2], (side*6.18, y-1.06, 3.01+h),
                             (side*5.83, -3.83, 4.12+h), (side*4.56, -4.64, 4.82+h),
                             (side*3.49, -5.01, 5.54+h)])
        _renfeng_canopy(rng, [bole[3], (side*4.41, -2.63, 5.71+h),
                             (side*3.19, -3.38, 6.51+h), (side*1.92, -3.83, 6.87+h),
                             (side*.37, -3.64, 7.13+h)])
        _renfeng_canopy(rng, [bole[4], (side*5.48, 1.31, 7.47),
                             (side*4.72, 3.37, 8.76-h), (side*3.51, 4.1, 9.45-h),
                             (side*1.34, 4.56, 9.91-h)])

        # Taller shrubs on the flanks, low stools just outside the stone
        # plinth, and an open slot between the cheeks of the water landing.
        for x, y, scale in ((2.48, -3.36, .65), (3.43, -3.65, .99), (4.73, -4.72, .94),
                            (4.47, -1.64, 1.29), (6.63, -2.88, 1.62), (7.18, .89, 1.84),
                            (4.63, 1.68, 1.12), (3.19, 3.48, .89), (2.08, 4.18, .49)):
            key = ('RenfengBank' if y > 0 else 'RenfengShrub')+str(rng.randrange(4))
            with instance(key, (side*x, y+u(-.24, .24), .35), u(0, tau), scale*u(.87, 1.19)) as create:
                if create:
                    _thicket(Random(key), y > 0)
        for j in range(23):
            t = j/25
            x, y, z = _renfeng_walk(t)
            for k in range(3):
                size = u(.67, 1.12)
                foot = (x+side*(1.38+.47*k+u(-.06, .06)), y+u(-.13, .13), z-.084)
                key = 'RenfengMoss'+str(rng.randrange(3))
                with instance(key, foot, u(0, tau), size) as create:
                    if create:
                        moss = Random(key)
                        for _ in range(8):
                            ball('liverwort', (moss.uniform(-.18, .18), moss.uniform(-.16, .16), 0),
                                 (.23, .19, moss.uniform(.077, .137)), 8, 5)
        for j in range(9):
            x, y, z = _renfeng_walk(.38+.063*j)
            key = 'RenfengShrub'+str(j%4)
            with instance(key, (x+side*u(2.03, 3.3), y, z-.045), u(0, tau), u(.39, .69)) as create:
                if create:
                    _thicket(Random(key), False)


def _renfeng(rng):
    # West Lake Museum: https://westlake.hangzhou.gov.cn/art/2025/7/2/art_1639430_59053094.html
    # Dong Shiliang's 1980 board and the two curved 2021 calligraphy panels.
    a = pi/8
    w, d = 2.63*sin(a), 2.63*cos(a)
    with group(None, (0, 0, 0), a):
        ring('mistStone', (0, 0, 0), [(0, -.14), (2.99, -.14), (2.99, .54),
             (3.045, .56), (3.045, .66), (3.01, .692), (0, .692)], 8)
    # Two open facets, six benches. The road at this station is +.423 m.
    # A threshold and two rows of laid flags meet its variable turf margin.
    for side, count in ((-1, 8), (1, 4)):
        box('mistStone', (0, side*3.015, .475), (2.23, .49, .18))
        for j in range(count):
            if side > 0:
                for i in (-1, 1):
                    box('pathStone', (i*.523, 3.51+.497*j, .379-.005*j), (1.041, .492, .174))
                continue
            # Shared course lines keep the joints tight through the bend.
            course = [_renfeng_walk((j+t)/count) for t in (.005, .995)]
            for i in (-1, 1):
                top = [(x+i*.523+dx, y, z) for (x, y, z), dx in
                       ((course[0], -.52), (course[1], -.52), (course[1], .52), (course[0], .52))]
                mesh('pathStone', top+[(x, y, z-.174) for x, y, z in top],
                     [(0, 1, 2, 3), (7, 6, 5, 4)]+[(k, k+4, (k+1)%4+4, (k+1)%4) for k in range(4)])
    for i in range(8):
        with group(None, (0, 0, 0), i*pi/4):
            with instance('RenfengWing', (0, 0, 0)) as create:
                if create:
                    ring('darkStone', (w, -d, .68), [(0, 0), (.218, 0), (.215, .145),
                         (.172, .189), (.174, .232), (0, .232)], 12)
                    rod('lacquer', (w, -d, .89), (w, -d, 3.98), .139, .125, 16)
                    box('lacquer', (0, -d, 3.64), (2*w, .197, .205))
                    box('plumWood', (0, -d, 3.5), (2*w, .151, .078))
                    for side in (-1, 1):
                        beam('lacquer', (side*(w-.39), -d, 3.49), (side*w, -d, 3.07), .107)
                    with group(None, (0, 0, 4.07)):
                        _roof_facet(3.85*sin(a), 3.85*cos(a), .048, .116, 1.69, .58, .194, rafters=True)
            _bearing(w, -d, 3.56, .72)
            if i not in (0, 4):
                with instance('RenfengBench', (0, -d, .69)) as create:
                    if create:
                        box('plumWood', (0, .132, .45), (2*w-.19, .433, .083))
                        box('lacquer', (0, -.145, .941), (2*w, .146, .099))
                        for j in range(-4, 5):
                            x = j*.195
                            beam('lacquer', (x, .009, .45), (x, -.145, .93), .041)
                        for x in (-.66, .66):
                            box('lacquer', (x, .09, .205), (.079, .22, .418))
    ring('slate', (0, 0, 5.67), [(0, 0), (.28, 0), (.211, .108), (.142, .131),
         (.204, .246), (.184, .347), (.079, .429), (.051, .659), (.086, .71), (0, .85)], 16)
    _plate('renfeng', 1.57, .56, -d-.154, 3.47)
    # 松窗 is on the inner face of the same lintel, seen from the benches.
    with group(None, (0, 0, 0), pi):
        _plate('songchuang', 1.56, .55, d-.16, 3.465)
    for side, key in ((-1, 'lake'), (1, 'sky')):
        verts, uv = [], []
        for k in range(13):
            t = k/12
            angle = 2.51*(t-.5)
            for v in (0, 1):
                verts.append((side*w+.148*sin(angle), -d-.148*cos(angle), 1.15+1.94*v))
                uv.append((t, v))
        faces = [(k, k+2, k+3, k+1) for k in range(0, 24, 2)]
        mapped_mesh('plate:sudi_'+key, verts, faces, [uv[j] for f in faces for j in f])
        for j in range(7):
            x, y, z = _renfeng_walk(j/7)
            grass(x+side*rng.uniform(1.31, 1.46), y, z+.005, .34, 42)
    _renfeng_garden()
    # Two low stone cheeks terminate the opposite landing above the lake.
    for side in (-1, 1):
        box('mistStone', (side*1.12, 4.16, .448), (.144, 2.06, .189))


def _hip(w, d, iw, idepth, h, rise, curl, pitch):
    # Four joined concave wings; the upper half-hip ends at a gabled ridge.
    for i in range(4):
        with group(None, (0, 0, h), i*pi/2):
            sizes = (d, w, idepth, iw) if i%2 else (w, d, iw, idepth)
            _roof_facet(*sizes, rise, curl, pitch, rafters=True)


def _gable(w, d, z, rise, pitch):
    for i in (0, 1):
        with group(None, (0, 0, z), i*pi):
            _roof_facet(w, d, w, 0, rise, 0, pitch, gable=True)
            x = w-.085
            mesh('lacquer', [(x, -d, -.1), (x, d, -.1), (x, 0, rise-.07)], [(0, 1, 2)])
            for side in (-1, 1):
                beam('slate', (x+.09, 0, rise), (x+.09, side*d, 0), .112)
            path('slate', [(w-.27, 0, rise+.06), (w+.047, 0, rise+.13),
                           (w+.221, 0, rise+.28), (w+.241, 0, rise+.46)], [.117, .134, .078, .009])
    box('slate', (0, 0, z+rise+.032), (2*w+.073, .19, .177))


def _bridge_hall():
    for yaw in (0, pi):
        with group(None, (0, 0, 0), yaw):
            for x in (-2.92, -1.52, 1.52, 2.92):
                ring('stone', (x, -3.63, 4.07), [(0, 0), (.212, 0), (.212, .148),
                     (.174, .205), (.187, .264), (0, .264)], 12)
                rod('plumWood', (x, -3.63, 4.31), (x, -3.63, 7.23), .135, .121, 14)
                _bearing(x, -3.63, 6.76)
            for y in (-1.51, 1.51):
                rod('plumWood', (2.92, y, 4.078), (2.92, y, 7.28), .135, .121, 14)
            box('lacquer', (0, -3.63, 6.86), (6.35, .223, .26))
            box('lacquer', (2.92, 0, 6.91), (.24, 7.25, .293))
            box('plumWood', (0, -3.63, 6.554), (5.91, .125, .077))
            box('patina', (0, -3.749, 6.844), (5.78, .032, .084))
            for j in range(-15, 16):
                box('lacquer', (j*.183, -3.63, 6.653), (.041, .084, .176))
            # Deep-set springing boards and carved spandrels, not daylight
            # through the brackets. Keep the three lower bays open to the lake.
            box('#302929', (0, -3.65, 7.119), (6.32, .3, .31))
            for left, right in ((-2.92, -1.52), (-1.52, 1.52), (1.52, 2.92)):
                for x, step in ((left, 1), (right, -1)):
                    path('darkWood', [(x, -3.63, 6.12), (x+.12*step, -3.63, 6.34),
                         (x+.29*step, -3.63, 6.47), (x+.59*step, -3.63, 6.55)],
                         [.111, .088, .062, .046], 7)
                    beam('#342b29', (x, -3.58, 6.28), (x+.36*step, -3.58, 6.65), .12)
            for x in (-1.92, 1.92):
                rod('lacquer', (x, -2.6, 8.04), (x, -2.6, 8.96), .12, n=10)
            box('lacquer', (0, -2.6, 8.79), (4.49, .169, .202))
            box('plumWood', (0, -2.6, 8.3), (4.23, .113, .113))
            for j in range(-14, 15):
                box('lacquer', (j*.141, -2.6, 8.498), (.05, .103, .396))
            box('lacquer', (1.92, 0, 8.51), (.181, 5.16, .78))
    box('lacquer', (0, 0, 7.277), (6.23, 7.5, .15))
    # The dark double fascia follows the same swept eave as the ceramic
    # covers. Narrow the shoulder beneath the ridge as in the north elevation.
    for w, d, iw, inner, level, rise, curl, pitch in (
            (4.81, 5.22, 1.83, 2.47, 7.43, .827, .587, .19),
            (3.69, 4.18, 1.66, 1.78, 9.08, .91, .554, .179)):
        _hip(w, d, iw, inner, level, rise, curl, pitch)
        for k in range(4):
            span, reach = (d, w) if k%2 else (w, d)
            with group(None, (0, 0, level), k*pi/2):
                for inset, height, radius, mat in ((.043, -.184, .097, '#24272a'),
                                                   (.262, -.21, .086, 'darkWood')):
                    path(mat, [(span*u, inset-reach, height+curl*abs(u)**3.6)
                               for u in (j/15 for j in range(-15, 16))], radius, 7)
    _gable(1.66, 1.78, 9.99, .79, .179)
    box('#313437', (0, 0, 10.944), (3.42, .287, .276))
    for side in (-1, 1):
        for x in (-1.37, -.69, .69, 1.37):
            box('mistStone', (x, side*.146, 10.952), (.206, .031, .118))
        path('tileEdge', [(side*1.42, 0, 11.036), (side*1.72, 0, 11.099),
                          (side*1.87, 0, 11.24)], [.103, .078, .024], 7)


def _parapet():
    # Stone screens pierced between the stiles, oval lotus bosses in relief.
    for a, b, za, zb in ((-16, -3.25, .83, 4.09), (-3.25, 3.25, 4.09, 4.09),
                         (3.25, 16, 4.09, .83)):
        count = 4 if za == zb else 8
        for j in range(count):
            x, h = a+(b-a)*j/count, za+(zb-za)*j/count
            dx, dz = (b-a)/count, (zb-za)/count
            with instance('YudaiPost', (x, -4.53, h)) as create:
                if create:
                    box('mistStone', (0, 0, .393), (.199, .228, 1.021))
                    ring('mistStone', (0, 0, .887), [(.132, 0), (.094, .073), (.123, .111),
                         (.098, .177), (.04, .207), (0, .248)], 8)
            for level, width, depth in ((.06, .195, .19), (.358, .11, .113), (.778, .174, .126)):
                beam('mistStone', (x, -4.53, h+level), (x+dx, -4.53, h+level+dz), width, depth)
            for t in (.21, .79):
                box('stone', (x+t*dx, -4.53, h+t*dz+.248), (.103, .117, .237))
            for t in (.245, .755):
                box('mistStone', (x+t*dx, -4.53, h+t*dz+.557), (.115, .127, .381))
            xm, hm = x+.5*dx, h+.5*dz+.568
            for s in (-1, 1):
                beam('stone', (xm-.3, -4.53, hm+s*.11), (xm+.3, -4.53, hm-s*.11), .085)
            ball('mistStone', (xm, -4.55, hm), (.152, .087, .151), 10, 5)
    box('mistStone', (16, -4.53, 1.23), (.224, .245, 1.047))


def _abutment():
    # Cut the uppermost bed into a wedge against the sloping stringer.
    def end(z):
        return min(16, 3.24+(3.59-z)*12.76/3.26)
    for j in range(7):
        bottom = -.39+.49*j
        top = bottom+.486
        section = [(6.45, bottom), (end(bottom), bottom)]
        if j == 6:
            section.append((6.45, 2.77))
        else:
            section.extend(((end(top), top), (6.45, top)))
        n = len(section)
        mesh('wetStone' if j == 0 else 'stone',
             [(x, y, z) for y in (-4.57, 4.57) for x, z in section],
             [tuple(range(n)), tuple(reversed(range(n, 2*n)))]+[
                 (k, k+n, (k+1)%n+n, (k+1)%n) for k in range(n)])


def _yudai(rng):
    # https://www.westlakemuseum.com/index.php/gcjp/wwzs/776-2019-12-19-13-49-50.html
    # Not a round vault: three lintels rise like a bow over pointed cutwaters.
    # 32 x 9.4 m, clear spans 3.2 / 4.6 / 3.2 m.
    from life import person
    jinsha.banks()
    box('stone', (0, 0, 3.827), (6.5, 9.4, .526))
    for sign in (-1, 1):
        with group(None, (0, 0, 0), pi if sign == -1 else 0):
            _parapet()
            # One grey limestone, slight batter, narrow recessed joints.
            # The damp line wanders around each cutwater independently of
            # the bedding; its green-grey stains stop well below the cap.
            def contour(w):
                return [(-w, -4.42), (0, -4.93), (w, -4.42), (w, 4.42), (0, 4.93), (-w, 4.42)]
            beds = (-.32, .206, .732, 1.276, 1.752, 2.305, 2.848, 3.403)
            for bottom, top in zip(beds, beds[1:]):
                w0, w1 = .553-.024*bottom, .553-.024*top
                rows = [[(2.775+x, y, h) for x, y in contour(r)]
                        for r, h in ((w0-.014, bottom), (w0, bottom+.014),
                                     (w1, top-.011), (w1-.014, top))]
                mesh('stone', [p for row in rows for p in row],
                     [(i+j, i+(j+1)%6, i+6+(j+1)%6, i+6+j) for i in (0, 6, 12) for j in range(6)])
            rows = []
            corners = contour(.567)
            for a, b in zip(corners, corners[1:]+corners[:1]):
                count = 74 if a[0]==b[0] else 9
                for j in range(count):
                    x, y = (u+(v-u)*j/count for u, v in zip(a, b))
                    line = .209+.044*sin(6.2*y+sign)+.061*cos(9*x-3.9*y)+rng.uniform(-.029, .035)
                    rows.append([(2.775+x*r, y*r, z) for r, z in
                                 ((1.005, -.23), (1.004, .56*line), (1.003, line), (.947, line+.128))])
            rows.append(rows[0])
            for i, mat in enumerate(('wetStone', '#526052', 'darkStone')):
                dike._strip(mat, [row[i:i+2] for row in reversed(rows)], True)
            box('mistStone', (2.775, 0, 3.462), (1.307, 9.54, .218))
            # Continuous sloping stringer supports separately bedded stair treads.
            beam('stone', (3.24, 0, 3.783), (16, 0, .523), 9.38, .423)
            # Two stairways flank the continuous central incline.
            beam('pathStone', (3.25, 0, 4.001), (16, 0, .741), 1.52, .172)
            run = 12.75/24
            for j in range(24):
                for side in (-1, 1):
                    box('mistStone', (3.25+run*(j+.5), side*2.7, 3.964-3.26*(j+1)/24),
                        (run-.004, 3.872, .253))
            _abutment()
    _bridge_hall()
    # Different silhouettes and sightlines; leave the central incline and
    # the two outer column lines clear, including the width of their sleeves.
    person(-2.09, 2.77, 4.09, 'scholar', yaw=2.17)
    person(2.13, 2.36, 4.09, 'guest', yaw=-2.72)


def _painted_boat():
    from oriole_garden import _duck
    _duck(1,5.24,-30.4,.125)
    for index,(dx,dy,pose) in enumerate(((-.62,.11,(.93,-.32,4,-.1)),(-.95,-.28,(.98,.11,-6,.03)),
                                        (-1.37,.19,(.87,.47,5,.17)),(-1.71,-.03,(1.03,-.28,-4,-.18))),2):
        _duck(index,5.24+dx,-30.4+dy,.09+.035*index,pose)
    # Dash of ink below the bridge. Closed hull and raised cabin floor, no
    # transparent water mask or open bottom, even while the vessel rocks.
    with group('Boat_SuPainted', (-4.7, -15.4, 0), -.135):
        sections = []
        for j in range(33):
            t = j/16-1
            w = .938*(1-.872*abs(t)**3.2)
            up = .345*abs(t)**4
            sections.append([(4.17*t, w*y, z+up) for y, z in
                             ((-.99, .34), (-1, .116), (-.83, -.17), (-.49, -.29),
                              (.49, -.29), (.83, -.17), (1, .116), (.99, .34))])
        dike._strip('lacquer', sections, True)
        dike._strip('darkWood', [[row[-1], row[0]] for row in sections])
        for row, face in ((sections[0], tuple(range(8))[::-1]), (sections[-1], tuple(range(8)))):
            mesh('lacquer', row, [face])
        for k in (0, -1):
            path('plumWood', [row[k] for row in sections], .059, 7)
            path('#94784f', [(r[k][0], r[k][1], r[k][2]-.075) for r in sections], .014, 5)
        for side in (-1, 1):
            y = side*.714
            for j in range(6):
                x = -2.35+.94*j
                box('plumWood', (x, y, 1.14), (.071, .071, 1.595))
                if j < 5:
                    box('lacquer', (x+.47, y, .606), (.875, .064, .45))
                    box('#77654a', (x+.47, y+side*.036, .608), (.737, .02, .332))
                    box('darkWood', (x+.47, y+side*.05, .619), (.643, .016, .233))
                    if j != 2:
                        for k in range(1, 7):
                            box('plumWood', (x+k*.134, y, 1.331), (.021, .034, .971))
            for z in (.862, 1.614, 1.837):
                box('plumWood', (0, y, z), (4.78, .088, .067))
            # Daylight filters through the partly rolled curtains of
            # hanging split bamboo while the central passenger bay stays open.
            for j in (0, 1, 3, 4):
                x = -1.88+j*.94
                h = 1.54+.067*side-.08*sin(7*j+side)
                rod('#907957', (x-.426, y+side*.071, h), (x+.426, y+side*.071, h), .046, n=9)
                for k in range(12):
                    z = h+(1.805-h)*k/12
                    beam('#97886a', (x-.423, y+side*.044, z), (x+.423, y+side*.044, z), .017, .016)
                for end in (-1, 1):
                    u = x+end*.313
                    rod('darkWood', (u, y+side*.094, h-.031), (u, y+side*.094, 1.834), .01, n=5)
            with group(None, (side*2.57, y, 1.43), scale=.67):
                ring('ramie:#d4b27b', (0, 0, 0), [(.122, -.206), (.17, -.133), (.17, .135), (.122, .206)], 8)
                for z in (-.223, .223):
                    rod('darkWood', (0, 0, z-.029), (0, 0, z+.029), .155, n=8)
                rod('bronze', (0, 0, .235), (0, 0, 1.075), .015, n=6)
        rows = []
        for j in range(25):
            x = j/12-1
            rows.append([(2.956*x, k*.126, 2.29-.0062*k*k+.16*x**6) for k in range(-8, 9)])
        dike._strip('ramie:#a09575', rows[::-1], True)
        for row in rows[::2]:
            path('#70634c', row, .019, 6)
        for k in (0, -1):
            path('lacquer', [row[k] for row in rows], .054, 7)


def _study_screen():
    # Fan Kuan, Travelers Among Mountains and Streams, National Palace Museum.
    # A portable landscape screen; the door and both side passages stay clear.
    with group(None, (-1.58, 1.07, .9), .47):
        for side in (-1, 1):
            x = side*.564
            box('lacquer', (x, 0, .063), (.119, .74, .126))
            box('darkWood', (x, 0, 1.09), (.074, .093, 2.08))
            for end in (-1, 1):
                beam('lacquer', (x, end*.308, .11), (x, end*.036, .443), .05, .062)
            for z in (.289, 2.046):
                box('bronze', (x, -.048, z), (.064, .012, .088))
        for z in (.288, 2.04):
            box('lacquer', (0, 0, z), (1.079, .078, .089))
        box('damask:#947e56', (0, 0, 1.164), (1.065, .039, 1.68))
        box('silk', (0, -.021, 1.155), (.799, .007, 1.527))
        mapped_mesh('plate:study_travelers',
                    [(-.369, -.027, .417), (.369, -.027, .417),
                     (.369, -.027, 1.893), (-.369, -.027, 1.893)],
                    [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def _study_table(w, d, h, seat=False):
    # Recessed apron, splayed legs with paired end stretchers and a framed top.
    box('lacquer', (0, 0, h-.048), (w, d, .042))
    box('darkWood', (0, 0, h-.018), (w+.024, d+.018, .032))
    box('ramie:#c49a59' if seat else 'wood', (0, 0, h-.003), (w-.073, d-.079, .006))
    for s in (-1, 1):
        x = s*(w/2-.104)
        y = d/2-.073
        for j in (-1, 1):
            beam('lacquer', (x+s*.029, j*(y+.021), 0), (x, j*y, h-.063), .063, .063)
            if not seat:
                beam('darkWood', (x-s*.016, j*y, h-.276), (x-s*.198, j*y, h-.114), .033, .044)
        for z in (.105, h-.108):
            box('lacquer', (x+s*(.025 if z < .18 else .004), 0, z), (.041, 2*y, .054))
        box('darkWood', (0, s*y, h-.106), (w-.205, .047, .084))
        box('plumWood', (0, s*(y+.023), h-.137), (w-.241, .014, .016))


def _study_tea():
    # Lobed Qingbai covered ewer (Berlin Museum of Asian Art), two dark
    # Jian bowls, one with the thin pale foam of whisked powdered tea.
    ring('lacquer', (0, 0, 0), [(0, .003), (.285, .003), (.314, .022),
                                (.314, .039), (.308, .04), (.29, .022), (0, .022)])
    ring('#b68147', (0, 0, 0), [(.3142, .03), (.3142, .035)])
    with group(None, (.008, -.099, .022), .18):
        glaze = '#c5ded6'
        shoulders = [(.046, .013), (.068, .026), (.087, .052), (.095, .087),
                     (.094, .126), (.084, .153), (.067, .177), (.046, .188)]
        ring(glaze, (0, 0, 0), [(0, 0), (.047, 0), (.049, .01), *shoulders,
                                (.029, .191), (.028, .212), (0, .212)])
        for j in range(8):
            a = j*pi/4+.34
            path('#daece4', [(r*cos(a), r*sin(a), z) for r, z in shoulders], .0021, 5)
        path(glaze, [(.063, 0, .112), (.091, 0, .142), (.093, 0, .177),
                     (.106, 0, .211), (.129, 0, .238), (.145, 0, .246)],
             [.026, .018, .014, .012, .009, .01], 12)
        ball('#435852', (.146, 0, .249), (.008, .006, .002), 10, 4)
        path(glaze, [(-.084, 0, .116), (-.11, 0, .194), (-.107, 0, .217),
                     (-.093, 0, .235), (-.071, 0, .239), (-.05, 0, .228), (-.034, 0, .196)], .0075, 9)
        ring(glaze, (0, 0, 0), [(0, .201), (.034, .201), (.034, .24), (.038, .246),
                                 (.03, .251), (.013, .261), (.008, .271),
                                 (.014, .276), (.009, .288), (0, .304)], 24)
        for i in range(6):
            a = i*tau/6
            ball(glaze, (.018*cos(a), .018*sin(a), .258), (.011, .011, .012), 7, 4)
    for x in (-.139, .139):
        p = (x, .106, .022)
        ring('#35251f', p, [(0, 0), (.026, 0), (.027, .009), (.046, .027),
                             (.066, .06), (.071, .079), (.07, .085), (.065, .083),
                             (.061, .063), (.04, .031), (.024, .017), (0, .017)], 24)
        ring('#b68a53', p, [(.0712, .079), (.0704, .085), (.065, .0855)], 24)
        if x > 0:
            ring('#ced396', p, [(.062, .066), (.057, .067), (0, .066)], 24)
            ring('#f4e9c6', p, [(.062, .067), (.058, .069), (.052, .067)], 24)


def _study_album():
    # Su Shi, Cold Food Observance, National Palace Museum. The edges of
    # the butterfly-bound album lift on either side of an unprinted fold.
    box('cloth:#374943', (0, 0, .006), (.528, .311, .012))
    for s in (-1, 1):
        box('#c3a674', (s*.128, 0, .019), (.251, .294, .016))
        box('paper', (s*.128, 0, .03), (.249, .292, .008))
    profile = [(-.253, .034), (-.232, .043), (-.149, .048), (-.067, .055),
               (-.024, .051), (0, .036), (.024, .051), (.071, .055),
               (.162, .047), (.232, .041), (.253, .034)]
    vertices = [(x, y, z) for x, z in profile for y in (-.144, .144)]
    faces = [(k, k+2, k+3, k+1) for k in range(0, len(vertices)-2, 2)]
    # Reader sits on the north (+Y) side; fold falls between columns.
    uv = [(.46-x*(.54 if x < 0 else .46)/.253, .5-y/.288) for x, y, z in vertices]
    mapped_mesh('plate:study_hanshi', vertices, faces, [uv[i] for f in faces for i in f])
    for side in (0, 1):
        edge = vertices[side::2]
        verts = [v for x, y, z in edge for v in ((x, y, .033), (x, y, z))]
        mesh('paper', verts, [f[::-1] if side else f for f in faces])
    # A loose, faded textile marker emerging from the spine.
    beam('wine', (0, .141, .017), (.003, .163, .003), .016, .004)
    beam('wine', (.003, .162, .003), (.009, .226, .002), .016, .004)


def _study_tools():
    # Dark Duan stone with a hollowed well and a wet pool, solid ink stick.
    box('lacquer', (0, 0, .013), (.163, .243, .026))
    box('#3f3b40', (0, 0, .028), (.149, .229, .019))
    ring('#4a4549', (0, -.046, .037), [(.068, 0), (.063, .012), (.057, .014),
                                        (.051, .012), (.044, 0)], 24)
    ring('#14181c', (0, -.046, .038), [(.048, .004), (0, .004)], 24)
    box('black', (-.018, .067, .047), (.103, .021, .019), -.19)
    # Long writing brush resting across a three-peaked celadon brush rest.
    for y, height in ((-.042, .04), (0, .048), (.042, .036)):
        ring('jade', (.218, y, 0), [(0, 0), (.029, 0), (.024, .015),
                                    (.012, height), (0, height+.003)], 12)
    rod('#b98243', (.176, -.021, .041), (.432, -.021, .006), .006, .006, 10)
    rod('lacquer', (.153, -.021, .044), (.181, -.021, .04), .008, n=10)
    path('#54392b', [(.153, -.021, .044), (.137, -.021, .046), (.103, -.018, .05)],
         [.007, .008, 0], 9)
    # Three silk-wrapped scrolls on bamboo rollers with dark horn tips.
    for x, z, cloth in ((.23, .039, 'damask:#747855'), (.316, .039, 'damask:#956338'),
                        (.273, .105, 'damask:#7d997f')):
        y = -.26
        rod(cloth, (x-.151, y, z), (x+.151, y, z), .039, n=16)
        for s in (-1, 1):
            rod('paper', (x+s*.15, y, z), (x+s*.155, y, z), .035, n=16)
            rod('#c29552', (x+s*.154, y, z), (x+s*.184, y, z), .012, n=10)
            rod('lacquer', (x+s*.182, y, z), (x+s*.191, y, z), .015, n=10)
        rod('wine', (x-.009, y, z), (x+.009, y, z), .0405, n=16)


def _study_plum():
    ring('#82a89b', (0, 0, 0), [(0, 0), (.074, 0), (.076, .016), (.069, .03),
                               (.086, .102), (.109, .209), (.111, .26), (.099, .291),
                               (.075, .314), (.036, .331), (.033, .358), (.047, .371),
                               (.047, .379), (.038, .379), (.028, .358), (.026, .326), (0, .312)])
    rng = Random(238)
    branches = [
        [(0, 0, .326), (.005, .009, .44), (-.09, .045, .627), (-.105, .032, .732),
         (-.29, .011, .94), (-.317, .006, 1.103), (-.396, -.012, 1.231)],
        [(-.09, .045, .627), (-.034, .11, .773), (.103, .139, .882), (.14, .18, 1.018)],
        [(-.29, .011, .94), (-.457, -.067, 1.005), (-.606, -.095, 1.004)],
        [(0, 0, .332), (.012, -.012, .41), (.135, -.13, .527),
         (.241, -.158, .56), (.394, -.21, .691), (.542, -.198, .735)],
        [(.135, -.13, .527), (.192, -.201, .693), (.175, -.23, .76)],
        [(-.105, .032, .732), (-.246, .11, .759), (-.335, .171, .844)]]
    for twig in branches:
        path('bark', twig, [.002+.0017*i for i in reversed(range(len(twig)))], 7)
        for p in twig[-2:]:
            for i in range(3):
                a = rng.uniform(0, tau)
                end = (p[0]+.069*cos(a), p[1]+.069*sin(a), p[2]+rng.uniform(-.021, .086))
                rod('bark', p, end, .0027, .0014, 5)
                if i == 2:
                    ball('peach', end, (.011, .01, .014), 6, 4)
                else:
                    with group(None, end, a, rng.uniform(.31, .53)):
                        _flower(rng, (0, 0, 0), 0)


def _study_room():
    _study_screen()
    with group(None, (0, -.66, .9), -.11):
        _study_table(.596, .437, .455, True)
    with group(None, (0, -1.63, .9)):
        _study_table(2.56, .966, .83)
    with group(None, (0, -1.63, 1.73)):
        with group(None, (-1.057, -.257, 0)):
            _study_plum()
        with group(None, (-.63, .057, 0), -.104):
            _study_tea()
        with group(None, (.012, .137, 0), -.084):
            _study_album()
        with group(None, (.421, .107, 0), -.037):
            _study_tools()
        # A bronze oil lamp, shallow dish, curved wick and warm flame.
        p = (1.038, -.238, 0)
        ring('patina', p, [(0, 0), (.104, 0), (.106, .014), (.085, .027),
                           (.032, .056), (.016, .091), (.013, .248), (.032, .267),
                           (.04, .292), (.087, .317), (.103, .341), (.102, .353),
                           (.094, .353), (.081, .325), (.031, .304), (0, .304)], 24)
        ring('#725228', p, [(.089, .339), (0, .339)], 24)
        path('black', [(1.038, -.238, .336), (1.047, -.238, .354), (1.045, -.238, .365)], .004, 6)
        path('candle', [(1.045, -.238, .362), (1.045, -.238, .379),
                        (1.041, -.237, .396), (1.052, -.24, .426)], [.004, .013, .008, 0], 9)


def _study():
    # White skirt and tea-coloured folding windows on piles as in photo 24.
    for x in (-2.48, 0, 2.48):
        for y in (-2.78, -.2, 2.49):
            box('wetStone', (x, y, .091), (.285, .291, 1.076))
    box('mistStone', (0, 0, .588), (5.96, 6.53, .435))
    box('darkWood', (0, 0, .834), (5.852, 6.415, .061))
    for i in range(25):
        box('wood', (0, (i-12)*.255, .881), (5.694, .253, .038))
    _study_room()
    for side in (-1, 1):
        box('darkWood', (side*1.69, 0, 3.802), (.165, 6.685, .209))
        box('lacquer', (0, side*1.665, 3.975), (5.999, .146, .156))
        for end in (-1, 1):
            beam('darkWood', (side*1.69, end*2.629, 3.902),
                 (side*1.69, end*1.665, 4.29), .113, .132)
    for j in range(4):
        with group(None, (0, 0, 0), j*pi/2):
            w, d = (2.78, 3.09) if not j%2 else (3.09, 2.78)
            box('lacquer', (w, -d, 2.35), (.173, .173, 3.19))
            box('lacquer', (0, -d, 3.699), (2*w, .165, .251))
            box('wood', (0, -d, 3.524), (2*w-.149, .136, .107))
            for side in (-1, 1):
                beam('darkWood', (side*(w-.067), -d, 3.052),
                     (side*(w-.57), -d, 3.57), .112, .094)
                # Narrow limewashed bays with a continuous timber sill; the
                # two middle bays on the land side open onto the stone steps.
                span = w*.5 if j == 2 else w
                x = side*(w-span/2)
                box('plaster', (x, -d, 1.218), (span-.004, .156, .65))
                box('wood', (x, -d, 1.573), (span-.005, .208, .066))
                box('darkWood', (x, -d, .931), (span-.007, .189, .082))
                # Paired leaves hinged out from the jamb, not through the
                # central view of the lake. Only end bays have silk backing.
                leaf = (w-.119)/4
                hinge = w-.101
                for k in range(2 if j == 2 else 4):
                    angle = side*((.08 if k == 0 else -.08) if k < 2 else
                                  (1.365 if k == 2 else -1.365))
                    dx = leaf*cos(angle)
                    reach = leaf*abs(sin(angle))
                    if k >= 2:
                        # Allow the folded pair its full thickness at the pivot.
                        gap = .074 if k == 3 else .041
                        pin = (side*(hinge-gap/2), -d-(reach-.03 if k == 3 else .022))
                        for z in (1.926, 3.151):
                            rod('bronze', (*pin, z-.048), (*pin, z+.048), .022, n=8)
                        hinge -= gap
                    with group(None, (side*(hinge-dx/2), -d-reach/2, 2.538), angle):
                        for p in (-1, 1):
                            box('wood', (p*(leaf/2-.033), 0, 0), (.046, .069, 1.852))
                        for z in (-.888, -.611, .614, .888):
                            box('wood', (0, 0, z), (leaf-.091, .061, .073))
                        for p in range(-2, 3):
                            if k < 2 or p == 0:
                                box('darkWood', (p*leaf*.143, 0, 0), (.019, .036, 1.732))
                            else:
                                for z in (-.75, .751):
                                    box('darkWood', (p*leaf*.143, 0, z), (.019, .036, .226))
                        if k == 0:
                            box('silk', (0, .023, .001), (leaf-.102, .008, 1.729))
                        for z in (-.612, .613):
                            box('bronze', (side*(leaf/2-.031), -.036, z), (.037, .009, .099))
                    hinge -= dx
    _hip(3.71, 4.05, 1.16, 1.25, 4.049, 1, .31, .184)
    _gable(1.16, 1.25, 5.049, .706, .184)
    for i in range(3):
        box('mistStone', (0, 3.47+i*.356, .668-i*.14), (2.61, .353, .23))


def _wood(nodes, sizes, sides=5):
    # Interpolate through the forks, not past them: the child shoots and
    # the texture's stalk can then both attach exactly to the sapwood.
    spine, radii = [], []
    for i in range(len(nodes)-1):
        a, b = nodes[max(0, i-1)], nodes[i]
        c, d = nodes[i+1], nodes[min(i+2, len(nodes)-1)]
        for t in (0, .25, .5, .75):
            s = 1-t
            spine.append(tuple(y+(z-y)*t*t*(1+2*s)+.5*t*s*((z-x)*s-(w-y)*t)
                               for x, y, z, w in zip(a, b, c, d)))
            radii.append(s*sizes[i]+t*sizes[i+1])
    spine.append(nodes[-1])
    radii.append(sizes[-1])
    path('bark', spine, radii, sides)
    return spine


def _blossom_arc(rng, root):
    from flora import _along, _blade, _bud, _offset

    # A second leader rises steeply out of the crotch before sweeping over
    # the walk. The darker, older wood shows between pale flowering spurs.
    u = rng.uniform
    stem = _wood([root, (.52, .66, 3.11), (.57, .93, 4.22), (1.24, 1.04, 5.29),
                  (2.52, .81, 6.01), (3.36, .28, 6.83), (4.65, -.06, 7.27),
                  (5.66, -.42, 7.31), (6.38, -.76, 7.14)],
                 [.175, .149, .122, .098, .072, .047, .031, .016, .003], 8)
    for i, root in enumerate((*stem[9::2], stem[-1])):
        angle = (-1 if i%2 else 1)*u(.56, 1.98)
        reach = u(1.06, 2.05)*(1-.042*i)
        knee = _offset(root, angle, reach*.41, u(.3, .78))
        end = _offset(knee, angle+u(-.53, .53), reach*.64, u(-.21, .46))
        wood = _wood([root, knee, end], [.049-.0036*i, .018-.0012*i, .002])
        for j in range(2, 9):
            p = wood[j]
            a = angle+(-1 if j%2 else 1)*u(.27, 1.34)
            joint = _offset(p, a, u(.19, .43), u(.08, .31))
            tip = _offset(joint, a+u(-.59, .59), u(.17, .43), u(.08, .49))
            spur = _wood([p, joint, tip], [.009, .005, .001], 3)
            tint = 'petal' if rng.random() < .67 else 'peach'
            _spray(tint, p, tip, a+pi/2, u(.23, .43), u(-.45, .45))
            side = _offset(joint, a+1.27, u(.24, .49), u(.14, .41))
            _spray('peach', joint, side, a, u(.18, .32), -.24)
            for n in (1, 3, 5, 6):
                q = _along(spur[n], spur[n+1], rng.random())
                _flower(rng, q, a+n*2.4)
                _bud(rng, spur[n+1], a-n*2.4)
            _blade('leafLight', tip, _offset(tip, a, .093, .062), a, .014, .022)


def _bough(rng, peach=False):
    from flora import _along, _bud, _offset

    # Use a separate stream for fine growth so it cannot shift the stones,
    # reed beds or later plantings along the bank.
    shoots = Random('Yingbo peach' if peach else 'Yingbo willow')
    u = shoots.uniform
    points = [(0, 0, -.33), (.15, .2, .93), (.04, .33, 1.82), (.76, .2, 2.51),
              (1.54, .18, 3.09), (2.9, -.14, 3.61), (4.08, -.24, 3.89), (5.33, .03, 4.24)]
    _wood(points, [.415, .327, .273, .234, .18, .12, .078, .041], 10)
    if peach:
        _blossom_arc(shoots, points[2])
    for j in range(22):
        angle = j*2.39996
        start = points[2+j%6]
        p = (start[0]+.92*cos(angle), start[1]+1.13*sin(angle), start[2]+rng.uniform(.28, 1.25))
        end = (p[0]+.8*cos(angle+.45), p[1]+.8*sin(angle+.45), p[2]+rng.uniform(-.14, .65))
        rise = _offset(_along(start, p, .48), angle+pi/2, u(-.17, .17), u(.06, .21))
        limb = _wood([start, rise, p, end], [.071-.007*(j%6), .046-.004*(j%6), .025, .007], 6)
        for k in (-1, 0, 1):
            a = angle+k*1.12
            base = limb[12 if not k else 8+k]
            q = (end[0]+.49*cos(a), end[1]+.49*sin(a), end[2]+rng.uniform(-.28, .37))
            bend = _offset(_along(base, q, .49), a+pi/2, u(-.12, .12), u(.08, .23))
            twig = _wood([base, bend, q], [.013 if k else .007, .006, .002], 4)
            if peach:
                _spray('peach' if k else 'petal', base, q, a+pi/2, u(.24, .43), u(-.47, .47))
                for n in range(6):
                    _flower(rng, _along(twig[n+1], twig[n+2], rng.random()), n*2.4)
                    _bud(shoots, twig[n+2], a+n*2.4)
            else:
                _whip(rng, q, a, min(q[2]-.52, rng.uniform(1.28, 4.92)))
                _whip(shoots, bend, a+.76, u(.34, 1.23))
        # Alternate high, wind-combed sprays and shorter shaded laterals.
        for n in (4, 6, 9):
            base = limb[n]
            a = angle+(-1 if n==6 else 1)*u(.62, 1.62)
            joint = _offset(base, a, u(.21, .54), u(.21, .56))
            tip = _offset(joint, a+.31, u(.18, .46), u(-.17, .29))
            _wood([base, joint, tip], [.016, .008, .002], 4)
            if peach:
                _spray('petal', base, tip, a+pi/2, u(.24, .39), u(-.41, .41))
                _flower(shoots, joint, a)
                _bud(shoots, tip, a+.91)
            else:
                _whip(shoots, joint, a-.82, u(.31, .83))
                _whip(shoots, tip, a, u(.62, 1.74))


def _shore(rng):
    with group(None, (*_STUDY[:2], 0), _STUDY[2]):
        _study()
    with group(None, (-15.32, -32.21, .32), pi-.21, 1.51):
        _bough(rng)
    for sign in (-1, 1):
        for j in range(19):
            x = -16.77-rng.uniform(.17, 1.37)
            y = -27.8+sign*(3.27+j*.487)
            dike._boulder(rng, x, y, rng.uniform(.03, .22), rng.uniform(.68, 1.45))
            if j%2:
                dike._marsh(rng, x-.31, y, rng.uniform(.64, 1.28))
        # Keep the limbs away from the playing area and from the camera's
        # rail. Offset the blooms against the taller green crowns opposite.
        for x in (-1, 1):
            peach = sign == x
            with instance('YingboBloom' if peach else 'YingboSwitch',
                          (x*5.37, sign*14.82, 1.53), atan2(-sign*.88, -x*.46 if sign > 0 else x*.29),
                          .96 if peach else 1.39) as create:
                if create:
                    _bough(rng, peach)
            tree(x*10.52, sign*17.82, .91, 'willow' if peach else 'peach', 1.32 if peach else 1.18)
            if sign > 0 and x < 0:
                # The far peach has a co-dominant trunk trained over the
                # willow on the left, away from the gap framing Leifeng.
                with group(None, (x*10.52, sign*17.82, .91), -.61, 1.12):
                    root = (.34, .19, 1.82)
                    _wood([(0, 0, -.19), (.24, -.03, .94), root], [.23, .2, .175], 8)
                    _blossom_arc(Random('Yingbo west peach'), root)
            grass(x*5.37, sign*14.82, 1.692, .72, 45)
        for j in range(18):
            dike._drift(rng, rng.uniform(-16.9, -5.2), sign*rng.uniform(3.41, 9.9),
                        .017, 'peach' if j%2 else 'petal', rng.randrange(7, 21))


def _passage():
    # Both basins of Su Di. Each route lies inside the water polygon eroded
    # by the boat's half length and the full amplitude of the scull.
    sculls = [(43,192,2.17), (-109,275,-1.86), (-164,338,1.22), (78,456,2.05),
              (-179,531,-2.28), (-206,698,1.29), (98,738,.94), (83,840,-1.23),
              (-184,891,.95), (172,1053,2.06), (-135,1095,-1.34), (-231,1210,1.48),
              (64,1396,-1.41), (159,1430,.81), (-126,1511,1.76), (-189,1569,.33),
              (105,1714,-.89), (-144,1801,1.3), (97,1862,1.67)]
    for i,(x,y,a) in enumerate(sculls):
        copy_mesh('Boat_Yue',f'Boat_Reach{i}',(x,y,0),a)
    for i,(x,y,a) in enumerate(((-232,456,1.36),(129,891,-1.42),(53,1210,1.81),
                                (-158,1396,1.53),(56,1801,-1.46))):
        copy_mesh('Boat_SuPainted',f'Boat_Barge{i}',(x,y,0),a)


def build():
    dike.su()
    rng = Random(1089)
    bridges, reaches = dike._alignment()
    with group(None, (0, 0, 0), bridges[0][2]):
        _shore(rng)
    x, y, a = _renfeng_frame(reaches[5])
    with group(None, (x, y, 0), a):
        _renfeng(rng)
    with group(None, (*_JINSHA[:2], 0), _JINSHA[2]):
        _yudai(rng)
        _painted_boat()
        from life import boat
        # The scull passes through the 4.6 m central channel, perpendicular
        # to the painted boat. Keep its sweep clear of both cutwaters.
        boat(.14, .68, pi/2, name='Boat_Yue')
    _passage()
    return (dike._shots(bridges[0], _APPROACH+_WALK+_ASCENT)+_REACHES+
            dike._shots(_JINSHA, _FORK+_INLET+_YUE))


def study_view(eye, target, lens):
    study_x, study_y, study_yaw = _STUDY
    a = dike._alignment()[0][0][2]
    study = (study_x*cos(a)-study_y*sin(a), study_x*sin(a)+study_y*cos(a), a+study_yaw)
    return dike._shots(study, [(eye,target,lens)])[0]


def angles():
    bridges, reaches = dike._alignment()
    return [
        ('桃柳映波', 'Peach and willow at Yingbo', dike._shots(bridges[0], _APPROACH)[1]),
        ('千年同路', 'One road, two eras', dike._shots(bridges[0], _WALK)[1]),
        ('仁风亭', 'Renfeng Pavilion', dike._shots(_renfeng_frame(reaches[5]),
            [((.52, -13.42, 2.02), (0, 0, 3.14), 38.8)])[0]),
        ('树下水榭', 'A study over water', study_view((6.44, -14.2, 1.38), (0, 0, 2.26), 31)),
        ('玉带晴虹', 'Jade Belt Bridge', dike._shots(_JINSHA, _INLET)[2]),
    ]


def landmarks():
    return [
        ('东浦分堤','The fork by Dongpu Bridge',dike._shots(_JINSHA,_FORK)[0]),
        ('岳湖望亭','Looking south across Yue Lake',dike._shots(_JINSHA,_YUE)[1]),
        ('桥上留影','A photograph on Yingbo Bridge',dike._shots(dike._alignment()[0][0],[
            ((-.42,-7.06,5.05),(-.14,-.92,4.86),39.6)])[0]),
    ]
