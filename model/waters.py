"""Xiaoyingzhou and three carved lake lanterns; shorelines and sight lines in metres."""
from math import atan2, ceil, cos, hypot, pi, sin, tau
from random import Random

from architecture import pavilion
from flora import grass, lotus, tree
from geo import ball, beam, box, group, instance, mesh, path, ring, rod
from life import boat


def _connect(mat, rows, smooth=True):
    n = len(rows[0])
    faces = []
    for j in range(len(rows)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.append((a, b, b+n, a+n))
    mesh(mat, [p for row in rows for p in row], faces, smooth)


def _stone(rng, x, y, z, size):
    variant = rng.randrange(5)
    with instance(f'LakeCrag{variant}', (x, y, z), rng.random()*tau, size) as new:
        if not new:
            return
        noise = Random(403+variant)
        outline = [(cos(i*tau/8)*noise.uniform(.8, 1.25), sin(i*tau/8)*noise.uniform(.46, .8)) for i in range(8)]
        rows = [[(u*r+.23*h, v*r, h+noise.uniform(-.10, .10)) for u, v in outline]
                for r, h in ((.87, -.51), (1, .09), (.76, .43), (.43, .57))]
        mat = ('wetStone', 'stone', 'wetStone', 'darkStone', 'stone')[variant]
        _connect(mat, rows, False)
        mesh(mat, rows[-1], [tuple(range(8))])


def _bank(rng, x, y, rx, ry, height, species=(), count=0):
    n = max(36, int(3*(rx+ry)))
    phase = rng.random()*tau
    rim = []
    for i in range(n):
        a = i*tau/n
        k = 1+.052*cos(a*5+phase)+.026*sin(a*11-phase)+rng.uniform(-.024, .024)
        rim.append((k*rx*cos(a), k*ry*sin(a)))
    def contour(scale, z, noise):
        return [(x+u*scale, y+v*scale, z+noise*rng.uniform(-1, 1)) for u, v in rim]
    edge = contour(.94, height*.48, .07)
    flat = contour(.75, height, 0)
    _connect('soil', [contour(1.03, -.55, .18), contour(.99, .11, .08), edge])
    _connect('grass', [edge, contour(.86, height*.87, .04), flat])
    mesh('grass', flat+[(x, y, height)], [(i, (i+1)%n, n) for i in range(n)])
    for i, (u, v) in enumerate(rim):
        if sin(i*.31+phase) > rng.uniform(-1.3, 1.4):
            _stone(rng, x+u*.98, y+v*.98, .08, rng.uniform(.34, 1.21))
        if i % 6 == 1:
            grass(x+u*.77, y+v*.77, height*.95, .67, 23)
    for i in range(count):
        u, v = rim[int((i+rng.random())*n/count)]
        k = rng.uniform(.33, .73)
        tree(x+u*k, y+v*k, height-.03, rng.choice(species), rng.uniform(.79, 1.54))


def _walk(points, z, width=1.85, rail=True):
    # Offset the whole centreline, so the paving and handrails share a mitre.
    angles = [atan2(b[1]-a[1], b[0]-a[0]) for a, b in zip(points, points[1:])]
    joints = []
    for a, b in zip([angles[0]]+angles, angles+[angles[-1]]):
        k = width*.5/(1+cos(b-a))
        joints.append((-(sin(a)+sin(b))*k, (cos(a)+cos(b))*k))
    for i, (a, b) in enumerate(zip(points, points[1:])):
        length = hypot(b[0]-a[0], b[1]-a[1])
        def at(t, side, h):
            return tuple((1-t)*(a[j]+side*joints[i][j])+t*(b[j]+side*joints[i+1][j]) for j in range(2))+(z+h,)
        num = ceil(length/1.42)
        for j in range(num):
            lo, hi = j/num+.005/length, (j+1)/num-.005/length
            mesh('pathStone' if j%4 else 'stone', [at(t,s,h) for h in (-.23, 0) for t,s in ((lo,-1),(hi,-1),(hi,1),(lo,1))],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        for side in (-.79, .79):
            beam('darkStone', at(0, side, -.3), at(1, side, -.3), .26, .18)
        spans = ceil(length/3.9)
        for j in range(spans+int(i == len(points)-2)):
            for side in (-.67, .67):
                x,y,_ = at(j/spans, side, 0)
                box('wetStone', (x,y,z*.5-.29), (.35,.36,z+.20), angles[i])
            beam('stone', at(j/spans,-.93,-.42), at(j/spans,.93,-.42), .44, .20)
        if not rail:
            continue
        bays = ceil(length/1.94)
        for side in (-.91, .91):
            for h,w in ((.2,.11),(.71,.12)):
                beam('stone', at(0,side,h), at(1,side,h), w, .13)
            for j in range(bays+int(i == len(points)-2)):
                x,y,_ = at(j/bays, side, 0)
                with group(None, (x,y,z), angles[i]):
                    box('paleStone', (0,0,.42), (.165,.165,.84))
                    box('stone', (0,0,.09), (.24,.24,.18))
                    box('paleStone', (0,0,.86), (.22,.22,.075))
                    ring('stone', (0,0,.89), [(.088,0),(.097,.045),(.074,.11),(0,.166)], 8)
                if j < bays:
                    beam('paleStone', at((j+.5)/bays,side,.22), at((j+.5)/bays,side,.7), .095)


def _pavilion(x,y,z,r):
    for i in range(6):
        a = i*pi/3
        u,v = x+r*cos(a),y+r*sin(a)
        rod('wetStone',(u,v,-.43),(u,v,z-.26),.31,.247,10)
    pavilion(x,y,z,r,6)


def _moon_shell():
    # Five equal spherical sectors. Interpolate from a round, slightly cusped
    # aperture to each sector boundary, leaving real recessed openings.
    for k in range(5):
        az = k*tau/5+.13
        def surface(a, v, offset=0):
            r = (.46+offset)*cos(v)
            return r*sin(az+a),-r*cos(az+a),.903+(.434+offset)*sin(v)
        inner, outer = [], []
        for j in range(32):
            x,y = cos(tau*j/32),sin(tau*j/32)
            s = max(abs(x),abs(y))
            inner.append((x*.29,.338*y+.067*max(y,0)**24))
            outer.append((x/s*pi/5,1.032*y/s))
        shell = []
        for j in range(7):
            t = j/6
            shell.append([surface(a+(b-a)*t,c+(d-c)*t) for (a,c),(b,d) in zip(inner,outer)])
        _connect('stone', shell[::-1])
        lip = [[surface(a*r,b*r,h) for a,b in inner] for r,h in ((1.16,.001),(1.10,.012),(1,.012),(.935,-.003),(.935,-.045))]
        _connect('paleStone',lip)
        mesh('candle', lip[-1]+[surface(0,0,-.077)], [(32,i,(i+1)%32) for i in range(32)],True)
        for side in (-1,1):
            for index in range(6):
                a=side*(.346+.027*sin(index*1.28))
                v=.173-index*.072
                path('mistStone',[surface(a,v,.004),surface(a+side*.032,v-.022,.006),
                                  surface(a+side*.064,v+.019,.004)],.0045,5)


def _moon_tower():
    origin = (0,0,0)
    ring('wetStone',origin,[(.56,-.64),(.57,.017),(.66,.04),(.685,.084),(.68,.103),(.631,.128),(.44,.134)],48)
    ring('stone',origin,[(.51,.127),(.526,.156),(.511,.198),(.482,.212),(.462,.264),(.418,.35),(.351,.411),
                         (.315,.43),(.315,.467),(.332,.48),(.334,.504),(.311,.522),(.235,.532)],48)
    # Raised lobes of a lotus throne around the socket.
    for i in range(16):
        with group(None,origin,tau*i/16):
            path('paleStone',[(-.072,-.474,.232),(-.057,-.428,.334),(0,-.376,.39),(.057,-.428,.334),(.072,-.474,.232)],.012,5)
    _moon_shell()
    ring('stone',origin,[(.229,1.27),(.316,1.278),(.346,1.302),(.351,1.326),(.396,1.35),(.405,1.374),
                         (.401,1.399),(.37,1.415),(.276,1.443),(.218,1.498),(.204,1.546),(0,1.546)],48)
    ring('paleStone',origin,[(.22,1.541),(.24,1.561),(.24,1.596),(0,1.596)],6)
    for i in range(6):
        with group(None,origin,tau*i/6):
            for side in (-1,1):
                box('stone',(side*.079,-.154,1.704),(.062,.063,.238))
            for h in (1.611,1.795):
                box('stone',(0,-.153,h),(.12,.063,.048))
    ring('stone',origin,[(0,1.811),(.232,1.812),(.282,1.847),(.298,1.885),(.214,1.914),(.15,1.956),(.111,1.96)],24)
    ring('stone',origin,[(.109,1.95),(.158,1.984),(.164,2.031),(.152,2.066),(.085,2.119),(.122,2.155),
                         (.122,2.203),(.096,2.242),(.041,2.278),(0,2.32)],24)


def _little_yingzhou(rng):
    # A peripheral embankment and two crossings, rather than a solid island:
    # four separate internal ponds at the same water datum as the lake.
    with group(None,(-46,269,0)):
        n = 180
        rim = []
        for i in range(n):
            a = i*tau/n
            f = 1+.044*sin(3*a)+.031*cos(5*a)+rng.uniform(-.007,.007)
            rim.append((168*f*cos(a),133*f*sin(a)))
        def contour(f,h):
            return [(x*f,y*f,h) for x,y in rim]
        _connect('soil',[contour(1.02,-.45),contour(.991,.62)])
        _connect('grass',[contour(.991,.62),contour(.973,1.26),contour(.91,1.26),contour(.893,.53)])
        _connect('soil',[contour(.893,.53),contour(.88,-.4)])
        for i,(x,y) in enumerate(rim):
            if i%2==0 and abs(x)>9:
                tree(.943*x,.943*y,1.21, 'willow' if i%6 else 'pine',rng.uniform(.98,1.81))
            if y<0:
                _stone(rng,x,y,.22,rng.uniform(.84,2.15))
        _bank(rng,0,0,165,7,1.26)
        for x in range(-132,133,16):
            if abs(x)>10:
                tree(x,-2,1.25,'willow',rng.uniform(.95,1.37))
        _walk([(0,-131),(0,-97),(-10,-86),(-10,-65),(4,-52),(4,-27),(0,-23),(0,2),
               (0,27),(9,36),(9,67),(-6,81),(-6,105),(0,110),(0,124)],1.32,2.65,True)
        _pavilion(0,-132,1.375,3.36)
        _pavilion(-10,-65,1.375,2.29)
        for x,y in ((-28,-94),(33,-43),(-68,-22),(84,53),(33,84)):
            lotus(x,y,5,29)


# The three 2.32 m towers keep their dimensions. Compress the 62 m triangle
# explicitly for the banknote sight line: near left, far centre, middle right.
TOWERS=((-2.20,0),(.22,8.95),(2.38,3.65))
MONEY_SHOT=((0,-7.45,1.95),(0,1.65,1.26),32)


def _borrowed_bridge():
    # A low arch through the far willow bank, on the sight line of the engraving.
    with group(None,(14.1,112,0),scale=.66):
        for s in (-1,1):
            rng=Random(411+s)
            _bank(rng,31*s,2,24.6,11,1.48,('willow','pine'),10)
            for i in range(14):
                x=s*(7.9+i*1.52)
                _stone(rng,x,-4.92,.19,rng.uniform(.8,1.52))
        for i in range(39):
            a,b=i*pi/39,(i+1)*pi/39
            for side in (-1,1):
                vs=[(r*cos(t),side*1.92,r*sin(t)-1) for r,t in ((6.84,a),(6.84,b),(7.44,b),(7.44,a))]
                mesh('stone',vs,[(0,1,2,3)])
            vs=[(6.84*cos(t),y,6.84*sin(t)-1) for t in (a,b) for y in (-1.92,1.92)]
            mesh('darkStone',vs,[(0,1,3,2)])
        def rise(x):
            return 7.05-4.97*(x/13.5)**2
        for i in range(24):
            x=-13.5+i*1.125
            for s in (-1,1):
                vs=[(p,s*1.87,z) for p in (x,x+1.125) for z in
                    ((max(0,7.41**2-p*p))**.5-1,rise(p))]
                mesh('darkStone',vs,[(0,1,3,2)])
                y=s*1.78
                beam('mistStone',(x,y,rise(x)+.77),(x+1.125,y,rise(x+1.125)+.77),.14)
                box('mistStone',(x,y,rise(x)+.43),(.18,.18,1.04))
            beam('stone',(x,0,rise(x)),(x+1.125,0,rise(x+1.125)),3.83,.21)


def pools():
    for x,y in TOWERS:
        with instance('ThreePoolsStoneLantern',(x,y,0)) as new:
            if new:
                _moon_tower()
    _little_yingzhou(Random(1090))
    _borrowed_bridge()
    boat(12.7,24,-.28)
    boat(-19.5,37,.44)
    boat(25,58,-.19)
    return [((-3.8,-13.5,2.76),(0,3,1.73),30),
            ((-2.6,-10.9,1.72),(-.39,2,1.56),33),
            ((-.68,-8.2,1.09),(-.45,2,1.58),37),
            ((1.55,-7.21,.91),(-.65,2.2,1.51),39),
            ((2.15,-6.2,1.43),(-.31,2.8,1.45),39),
            ((1.02,-6.7,2.04),(-.18,2.34,1.29),36),
            MONEY_SHOT,MONEY_SHOT]
