"""A compressed spring garden walk from Qingbo Gate to the open lake."""
from math import cos, pi, sin, sqrt, tau
from random import Random

import flora
from architecture import _roof_facet
from geo import ball, beam, box, crown, group, instance, mapped_mesh, mesh, path, ring, rod, strip
from lakefauna import _bill, _eye, _feather, _grip, _plumage, _skin, mallard
from life import sculler


# Distances from the stream axis to each bank. After the moon bridge the
# left bank retreats into the red-carp garden, then opens to the lake.
_BANKS = ((-6, 4.9, 4.2), (-3, 5.6, 4.7), (1, 4.8, 5.5), (5, 4.1, 3.9),
          (8, 3.8, 3.8), (11, 4.9, 4.6), (14, 9.3, 4.2), (18, 10.9, 5.7),
          (21, 9.7, 6.2), (24, 8.4, 10.4), (28, 14, 17), (34, 19, 19),
          (40, 17, 16), (44, 15, 13), (48, 10, 10), (51, 2, 4))


def _edge(side, y):
    k = 1 if side < 0 else 2
    for a, b in zip(_BANKS, _BANKS[1:]):
        if y <= b[0]:
            t = (y-a[0])/(b[0]-a[0])
            return side*(a[k]+(b[k]-a[k])*t+.27*sin(1.3*y+side)+.14*cos(2.2*y))


def _gate():
    clay = '#BE9C76'
    # Twin transverse frames, light through the open upper lintel. The board
    # is perspective-rectified from the visitor's photograph (12).
    with group(None, (0,-13,.51)):
        for side in (-1,1):
            for y in (-.66,.66):
                x = side*2.9
                box(clay,(x,y,2.59),(.42,.43,5.18))
                box('mistStone',(x,y,.118),(.47,.48,.236))
                box(clay,(x,y,4.82),(.68,.7,.36))
                box(clay,(x,y,5.45),(.38,.41,1.02))
            box(clay,(side*2.9,0,5.17),(.51,2.31,.33))
            box(clay,(side*2.9,0,5.94),(.37,1.73,.31))
            for x in (side*1.11,side*4.87):
                box(clay,(x,0,5.23),(.2,2.27,.26))
        for x in (-5.8,5.8):
            box(clay,(x,0,2.58),(.39,1.71,5.16))
        box(clay,(0,0,6.04),(12.6,.48,.44))
        for y in (-.66,.66):
            box(clay,(0,y,4.19),(12.38,.41,.53))
            box('plaster',(0,y,4.8),(11.7,.24,.69))
            box(clay,(0,y,5.2),(12.55,.53,.23))
        box(clay,(0,0,5.41),(12.72,2.48,.16))
        for s in (-1,1):
            for i in range(65):
                x = (i-32)*.196
                rod('slate',(x,0,5.81),(x,s*1.32,5.54),.063,n=8)
                rod('patina',(x,s*1.32,5.54),(x,s*1.35,5.54),.05,n=8)
            mesh('slate',[(-6.34,0,5.79),(6.34,0,5.79),(6.34,s*1.32,5.51),(-6.34,s*1.32,5.51)],
                 [(0,1,2,3) if s>0 else (3,2,1,0)])
        rod('slate',(-6.4,0,5.83),(6.4,0,5.83),.085)
        box('black',(0,-.934,4.54),(3.66,.145,1.08))
        mapped_mesh('plate:willow_gate', [(-1.82,-1.009,4.01),(1.82,-1.009,4.01),
                                          (1.82,-1.009,5.07),(-1.82,-1.009,5.07)],
                    [(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])


def _stone_skin(points, faces, growth, r):
    # Cut the liverwort boundary into the actual limestone triangles. Adjacent
    # facets share the same cut, even where the mat turns under a ledge.
    cuts = {}
    surfaces = {'karst': [], 'liverwort': []}
    shoots = []
    for face in faces:
        dry, moss = [], []
        for i,b in enumerate(face):
            a = face[i-1]
            if (growth[a]>0) != (growth[b]>0):
                edge = (min(a,b),max(a,b))
                if edge not in cuts:
                    cuts[edge] = len(points)
                    t = growth[a]/(growth[a]-growth[b])
                    points.append(flora._along(points[a],points[b],t))
                dry.append(cuts[edge])
                moss.append(cuts[edge])
            (moss if growth[b]>0 else dry).append(b)
        if dry:
            surfaces['karst'].append(dry)
        if moss:
            surfaces['liverwort'].append(moss)
            if r.random()<.075:
                shoots.append(points[moss[0]])
    for mat,polys in surfaces.items():
        if polys:
            ids = {}
            local = [tuple(ids.setdefault(i,len(ids)) for i in f) for f in polys]
            mesh(mat,[points[i] for i in ids],local,True)
    # Small plants rooting in joints, not isolated spherical mounds.
    for p in shoots:
        for j in range(r.randrange(3,7)):
            a = j*2.4+r.uniform(-.25,.25)
            d = r.uniform(.022,.061)
            mid = flora._offset(p,a,.58*d,.56*d)
            tip = flora._offset(p,a,d,r.uniform(.25,1.12)*d)
            mesh('leafDark' if j%3 else 'leaf',
                 [p,flora._offset(mid,a-1.57,.2*d),tip,flora._offset(mid,a+1.57,.2*d)],
                 [(0,1,2),(0,2,3)],True)


def _rock(rng, x, y, z, size):
    # Bin by immersion as well as silhouette: a high abutment needs a deep
    # foot whereas a low shelf has only a narrow exposed shoulder.
    variant = rng.randrange(8)
    depth = z/size
    band = round(depth*10) if depth<.55 else round(depth*5)*2
    key = f'LakeLimestone{band}_{variant%3}'
    with instance(key,(x,y,z),rng.random()*tau,size) as make:
        if not make:
            return
        r = Random(key)
        u = r.uniform
        n = 32
        phase,bed,split = (u(0,tau) for _ in range(3))
        aspect = u(.59,.9)
        height = u(.79,1.15)
        tilt = u(-.14,.14)
        seam = u(.08,.21)
        # The re-entrant bed pinches out around the back of the stone.
        profile = ((0, .94),(.34,.99),(.78,1.02),(1,.98),(1.12,.99),
                   (1.6,.96),(2,.86),(2.32,.71),(2.53,.49),(2.65,.25))
        rows = [[] for _ in profile]
        cover = [[] for _ in profile]
        foot = []
        for i in range(n):
            a = (i+u(-.18,.18))*tau/n
            c,s = cos(a),sin(a)
            joint = max(0,cos(4*a+split+.65*sin(3*a)))**14
            rim = .91+.105*sin(3*a+phase)+.073*cos(5*a+bed)+u(-.052,.052)
            rim -= joint*u(.115,.24)
            ledge = .5+.5*sin(2*a+bed)
            wet = -.1*band+u(.035,.07)
            # Tall stones break into a lower, undercut supporting shelf.
            shelf = seam+.036*sin(3*a+bed)+tilt*c*.45
            shelf = max(wet+.048,shelf)
            foot.append((.71*c*rim,.71*s*aspect*rim,wet-.54))
            for k,(t,w) in enumerate(profile):
                notch = ledge if k==3 else 0
                radius = rim*w*(1-.175*notch+u(-.04,.04))
                if t<=1:
                    h = wet+(shelf-wet)*t
                else:
                    top = .48*height+tilt*c*w+.045*cos(2*a+phase)*w
                    h = shelf+(top-shelf)*(t-1)/1.65
                if k:
                    h += u(-.018,.018)*w
                px = c*radius+.18*(h-wet)/(1+abs(wet))
                py = s*radius*aspect+.044*sin(phase+t)
                rows[k].append((px,py,h))
                stain = .4*cos(9*px+3*py+phase)+.29*sin(13*py+split)+u(-.33,.33)
                cover[k].append(stain+.64*notch+.34*joint-.69 if k>1 else -1)
        strip('wetStone',[[(0,0,-.1*band-.57)],foot,rows[0]],n)
        points = [p for row in rows for p in row]
        growth = [v for row in cover for v in row]
        peak = len(points)
        points.append((.18*(.48*height+.1*band)/(1+.1*band),.044*sin(phase+2.65),.48*height))
        growth.append(-.5)
        faces = []
        for k in range(len(rows)):
            for i in range(n):
                a,b = k*n+i,k*n+(i+1)%n
                if k==len(rows)-1:
                    faces.append((a,b,peak))
                elif r.random()<.5:
                    faces.extend(((a,b,b+n),(a,b+n,a+n)))
                else:
                    faces.extend(((a,b,a+n),(b,b+n,a+n)))
        _stone_skin(points,faces,growth,r)


def _camphor(rng, x, y, z, size, yaw):
    key = 'OldCamphor'+str(rng.randrange(4))
    with instance(key,(x,y,z),yaw,size) as make:
        if not make:
            return
        r = Random(key)
        u = r.uniform
        trunk = flora._trunk(r,3.85,.49,1.55)
        for i in range(9):
            a = i*2.4+u(-.41,.41)
            base = flora._along(trunk[3],trunk[4],i/8)
            crook = flora._offset(base,a,u(.64,1.55),u(.44,1.43))
            fork = flora._offset(crook,a+u(-.7,.7),u(.63,1.42),u(.54,1.42))
            path('bark',[base,crook,fork],[.22,.143,.087],9)
            for j in range(4):
                b = a+1.13*(j-1.5)+u(-.27,.27)
                bend = flora._offset(fork,b,u(.53,1.33),u(.08,1.2))
                tip = flora._offset(bend,b+.51,u(.44,1.19),u(.16,1.11))
                path('bark',[fork,bend,tip],[.085,.047,.014],6)
                crown('leafDark',bend,1.1,.68,b,.98)
                for k in range(4):
                    direction = b+k*2.4
                    p = flora._offset(tip,direction,u(.39,.98),u(-.29,.57))
                    rod('bark',tip,p,.023,.003,4)
                    crown(r.choice(('leafLight','leaf','leaf','leafDark')),p,u(.81,1.35),u(.45,1),direction,1.11)


def _fold(mat,base,a,profile,twist):
    """Ridged blade or petal; longitudinal sections (reach, rise, half-width, fold)."""
    verts = []
    faces = []
    for i,(d,h,w,f) in enumerate(profile):
        p = flora._offset(base,a,d,h)
        angle = a+pi/2+twist*i/(len(profile)-1)
        verts.extend((flora._offset(p,angle,-w,f),p,flora._offset(p,angle,w,f)))
        if i:
            for k in (3*i-3,3*i-2):
                faces.append((k,k+3,k+4,k+1))
    mesh(mat,verts,faces,True)


def _iris(rng,x,y,z):
    key = 'YellowFlag'+str(rng.randrange(4))
    with instance(key,(x,y,z),rng.random()*tau,rng.uniform(.64,1.25)) as make:
        if not make:
            return
        r = Random(key)
        u = r.uniform
        for i in range(3):
            axis = i*2.4
            root = flora._offset((0,0,-.1),axis,u(.03,.19))
            # Equitant fans: outer leaves bow outward, young central swords stand upright.
            for j in range(-3,4):
                a = axis+(pi if j<0 else 0)+u(-.39,.39)
                h = u(.62,.89)-.082*abs(j)
                d = u(.02,.11)+.076*abs(j)
                w = u(.009,.018)
                _fold(r.choice(('#3F6849','#567C55','#648455')),root,a,
                      ((0,0,.006,.002),(.19*d,.39*h,w,.004),(.42*d,.71*h,w,.005),
                       (.71*d,.93*h,.65*w,.003),(d,h,.0006,0)),u(-.96,.96))
            a = axis+u(-.51,.51)
            p = flora._offset(root,a,u(.07,.23),u(.57,.89))
            neck = flora._along(root,p,.88)
            path('#567C55',[root,neck,p],[.007,.004,.003],5)
            _fold('#648455',neck,a,((0,0,.004,0),(.015,.042,.011,.004),(.023,.089,.001,0)),.5)
            if i==2 and r.random()<.55:
                ball('#C1AE54',p,(.012,.011,.026),7,5)
                continue
            for j in range(3):
                t = a+j*tau/3+u(-.13,.13)
                # Narrow upright standards between rounded, recurved falls.
                _fold('#EAD183',p,t+1,((0,0,.003,0),(.012,.022,.01,.003),
                      (.021,.043,.013,.005),(.029,.055,.006,.002),(.033,.056,.001,0)),u(-.62,.62))
                _fold('#DCB54C',p,t,((0,0,.004,0),(.018,.014,.008,.003),
                      (.038,.016,.019,.004),(.052,.005,.024,-.002),
                      (.057,-.013,.018,-.004),(.055,-.021,.008,0)),u(-.42,.42))
                _fold('#B7782F',p,t,((0,0,.002,0),(.017,.016,.004,.001),
                      (.031,.019,.001,0)),.08)


def _sedge(side,y):
    # Loose hummocks spilling from the stone joints between yellow flags.
    r = Random(y)
    for j in range(6):
        v = y+r.uniform(-.52,.52)
        x = _edge(side,v)-side*r.uniform(.61,.98)
        key = 'StreamSedge'+str(j%3)
        with instance(key,(x,v,-.025),r.uniform(0,tau),r.uniform(.63,1.23)) as make:
            if not make:
                continue
            blade = Random(key)
            u = blade.uniform
            for k in range(48):
                a = k*flora._turn
                reach = u(.04,.28)
                h = u(.22,.34)-.41*reach
                w = u(.004,.009)
                root = flora._offset((0,0,0),a,.27*reach)
                _fold(blade.choice(('#416548','#567C55','#759055')),root,a,
                      ((0,0,.6*w,.001),(.08*reach,.51*h,w,.002),
                       (.32*reach,.88*h,w,.002),(.58*reach,h,.84*w,.001),
                       (.84*reach,h-.12*reach,.46*w,.001),(reach,h-.39*reach,.0002,0)),
                      u(-.9,.9))


def _bank(rng, side):
    u = rng.uniform
    rows = []
    for i in range(115):
        y = -6+i*.5
        x = _edge(side,y)
        row = [(x+side*d,y,z) for d,z in ((-.56,-.64),(-.19,-.01),(.31,.29),(1.4,.52))]
        row.extend((x+side*d,y,.56+min(1,d*.085)*(.64+.56*sin(.36*y+d)+u(-.17,.17))) for d in (3,5,8,12,17,25,36))
        rows.extend(row if side==1 else row[::-1])
        amount = 3 if y<24 else 1
        for j in range(amount):
            _rock(rng,x+side*u(-.45,.59),y+u(-.31,.31),u(.03,.29),u(.27,1.06))
        if i%3==0:
            flora.grass(x+side*1.32,y,.46,.72,10)
        if sin(y*1.23+side)+.6*cos(2.5*y)>.6:
            for j in range(5):
                _iris(rng,x-side*u(.33,.78),y+u(-.3,.3),-.01)
        if i%2==0:
            for j in range(3):
                crown(rng.choice(('leaf','leafDark','leafLight')),(x+side*u(1.8,3.4),y+u(-.6,.6),u(.79,1.41)),u(.7,1.43),u(.61,1.15),u(0,tau),.73)
    mesh('grassDark',rows,[(i,i+1,i+12,i+11) for i in range(len(rows)-11) if i%11!=10],True)
    y = -5.8
    while y < 50:
        x = _edge(side,y)
        if not 5.1<y<10.8 and not (side>0 and 36<y<44):
            kind = 'peach' if rng.random()<.27 else 'willow'
            # Keep the broad canopy templates back from the low approach;
            # the near curtain here is made of individual curved leaves.
            setback = 1.35 if kind=='willow' and -6<y<1 else 0
            flora.tree(x+side*(u(1.3,2)+setback),y,.49,kind,u(.89,1.5))
        if not 4<y<12:
            _camphor(rng,x+side*u(3.4,6.2),y,.54,u(.83,1.54),u(0,tau))
        y += u(2.9,4.8)
    for i in range(25):
        y = u(-5,51)
        _camphor(rng,_edge(side,y)+side*u(8,21),y,.64,u(.94,1.92),u(0,tau))


def _garden(rng):
    box('grassDark',(0,-18,-.1),(73,24,1.09))
    box('grassDark',(0,59,-.12),(85,16,1.31))
    for i in range(30):
        _camphor(rng,rng.uniform(-25,25),rng.uniform(51.2,65),.53,rng.uniform(.8,1.68),rng.random()*tau)
    for i in range(26):
        y = -26.4+i*.8
        n = 8 if i<18 else 5
        for j in range(-n,n):
            box('pathStone',((j+.5)*.83,y,.472),(.826,.796,.075))
    for s in (-1,1):
        _bank(rng,s)
        for y in ((-.9,2.6,5.45,13.4,18.6) if s<0 else (-2.2,.63,4.78,11.65,15.34)):
            _sedge(s,y)
        for j in range(22):
            x = s*rng.uniform(7.4,24)
            y = rng.uniform(-27,-7)
            _camphor(rng,x,y,.43,rng.uniform(.85,1.45),rng.random()*tau)
        for j in range(4):
            flora.tree(s*(4.65+.12*j*j+rng.random()),-11.15+j*1.63,.44,'willow',1.23+rng.random()*.24)
            flora.grass(s*3.4,-10.85+j*1.42,.44,.96,20)
        flora.tree(s*6.7,-16.7,.44,'peach',1.24)
    for i in range(28):
        _rock(rng,rng.uniform(-5,5),-6,.16,rng.uniform(.34,.84))
    # Two roughly cut stone end blocks supporting dark rain-polished slats.
    with group(None,(3.59,-7.99,.46),1.22):
        box('wetStone',(0,0,.014),(2.85,1.48,.073))
        for s in (-1,1):
            box('darkStone',(s*.79,0,.325),(.45,.55,.56),s*.042)
            box('grassDark',(s*.85,0,.606),(.31,.54,.015))
            box('lacquer',(0,s*.107,.548),(1.58,.196,.103))
    _gate()


def _ivy(rng, x, y, h, length):
    u = rng.uniform
    r = Random(x)
    phase = r.uniform(0,tau)
    drift = r.uniform(-.19,.19)
    points = [(x,-1.34,h+.008),(x,y,h+.021)]
    n = int(length/.075)
    for i in range(1,n+1):
        t = i/n
        p = (x+drift*t+.078*(sin(i*.36+phase)-sin(phase))+u(-.019,.019),
             y-.023*sin(i*.61+phase),h-i*length/n)
        points.append(p)
        side = 1 if i%2 else -1
        a = side*u(.34,1.48)
        w = u(.033,.072)*(1-.45*t**4)
        mat = rng.choice(('leafDark','#315640','#456644','#274E39'))
        # A short petiole, cupped heart-shaped base and unequal pointed lobes.
        base = (p[0]+side*w*.34,p[1]-.021,p[2]-w*.1)
        rod('leafDark',p,base,.002,.001,3)
        verts = [base]
        roll = r.uniform(-.38,.38)
        for angle,f in ((-2.71,.39),(-2.19,.65),(-1.68,.56),(-1.12,.94),(-.88,.78),
                        (-.57,.65),(-.28,.94),(0,1.35),(.31,.92),(.56,.68),(.84,.76),
                        (1.16,.98),(1.54,.61),(1.96,.63),(2.36,.59),(2.78,.33)):
            d = w*f*r.uniform(.88,1.09)
            verts.append((base[0]+sin(angle+a)*d,base[1]-d*(.37+.27*cos(angle)+roll*sin(angle)),
                          base[2]-cos(angle+a)*d))
        mesh(mat,verts,[(0,k,k+1) for k in range(1,len(verts)-1)],True)
    path('leafDark',points,[.005*(1-.7*i/(n+1)) for i in range(n+2)],4)


def _bridge(rng):
    # Radial voussoirs, a recessed barrel and two raised concentric archivolts.
    # The spring line lies on the water to close the circle in reflection.
    def arch(r,a,y):
        return (r*cos(a),y,r*sin(a))

    def voussoir(mat,a,b,r,R,y0,y1):
        mesh(mat,[arch(d,t,y) for y in (y0,y1) for d,t in ((r,a),(R,a),(R,b),(r,b))],
             [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])

    def ashlar(mat,outline,depth):
        n = len(outline)
        faces = [tuple(range(n)),tuple(reversed(range(n,2*n)))]
        faces.extend((i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n))
        mesh(mat,[(x,y,z) for y in (-depth,depth) for x,z in outline],faces)

    with group(None,(0,8,0)):
        for i in range(35):
            a,b = i*pi/35,(i+1)*pi/35
            for j in range(4):
                voussoir('wetStone' if (i+j)%4 else 'darkStone',a,b,2.59,2.97,-1.36+.68*j,-.68+.68*j)
            if i==17:
                # One radial key reaches the bed of the deck, not two triangular spandrels.
                dx = cos(a+.0015)
                dz = sin(a+.0015)
                ashlar('stone',[(-2.63*dx,2.63*dz),(2.63*dx,2.63*dz),
                                (3.095*dx/dz,3.095),(-3.095*dx/dz,3.095)],1.435)
            for s in (-1,1):
                for r,R,d,mat in ((2.57,2.63,1.47,'darkStone'),(2.63,2.93,1.42,'stone'),(2.93,2.99,1.46,'darkStone')):
                    if i!=17 or r==2.57:
                        voussoir(mat,a+.0015,b-.0015,r,R,*sorted((s*1.35,s*d)))
        for s in (-1,1):
            with group(None,(0,0,0),pi if s<0 else 0):
                # Each horizontal ashlar course meets the curved arch at its own height.
                for j in range(10):
                    z = .31*j
                    left = sqrt(max(0,2.96**2-z*z))
                    upper = sqrt(max(0,2.96**2-(z+.31)**2))
                    right = 7.28-j*.365
                    count = round((right-left)/.83)
                    for k in range(count):
                        x0 = left+(right-left)*k/count
                        x1 = left+(right-left)*(k+1)/count
                        y0 = rng.uniform(1.34,1.37)
                        outline = [(x0,z),(x1,z),(x1,z+.305)]
                        if j==9 and k==0:
                            # The top course follows the extrados up to each side of the key.
                            outline.extend(((.139,z+.305),(.133,2.957)))
                            outline.extend((2.96*sin(t),2.96*cos(t)) for t in (.13,.22,.31))
                        else:
                            outline.append((upper if not k else x0,z+.305))
                        ashlar(rng.choice(('stone','darkStone','stone')),outline,y0)
                for j in range(7):
                    box('pathStone',((j+.5)*.59,0,3.16),(.586,2.83,.14))
                for j in range(15):
                    x,z = 4.31+j*.34,3.12-.181*j
                    box('stone',(x,0,z-.105),(.352,2.77,.21))
                    box('darkStone',(x,0,(z-.18)/2),(.34,2.65,z-.18))
                for y in (-1.32,1.32):
                    for j in range(5):
                        x = (j+.5)*.827
                        box('stone',(x,y,3.47),(.823,.21,.51))
                        box('mistStone',(x,y,3.763),(.825,.28,.092))
                    beam('stone',(4.12,y,3.48),(9.3,y,.72),.212,.52)
                    beam('mistStone',(4.12,y,3.77),(9.3,y,1.01),.28,.09)
            for i in range(26):
                _rock(rng,s*rng.uniform(3.49,6.14),rng.choice((-1,1))*rng.uniform(1.54,2.52),rng.uniform(.01,1.23),rng.uniform(.64,1.63))
            _camphor(rng,s*5.7,-2.53,1.04,1.3,pi if s>0 else 0)
        for x,h,n in ((-2.61,3.8,66),(2.98,3.8,36),(-.98,3.8,18)):
            for i in range(n):
                a = rng.uniform(-.76,.76)
                _ivy(rng,x+a,-rng.uniform(1.5,1.61),h,rng.uniform(.58,3.68 if x<-2 else 1.81)*(1-.68*abs(a)))
        for i in range(36):
            crown('leafDark',(-2.65+rng.uniform(-1.62,1.69),-1.3,3.81),.43,.24,rng.random()*tau,.85)
        # A low lateral branch on the approach breaks the hard skyline of the coping.
        bough = [(5.7,-2.53,1.05),(5.24,-2.8,3.53),(4.11,-2.88,4.52),(2.44,-2.7,4.42),(.42,-2.81,4.07)]
        path('bark',bough,[.29,.21,.123,.071,.019],9)
        for i in range(24):
            p = flora._along(bough[2+i%2],bough[3+i%2],rng.random())
            q = flora._offset(p,rng.random()*tau,rng.uniform(.51,1.27),rng.uniform(-.46,.64))
            rod('bark',p,q,.022,.004,5)
            crown('leafLight' if i%3 else 'leaf',q,.8,.48,i,.84)


def _ting(x,y,scale=1,double=True):
    # Six open bays and a second, smaller skirt separated by a clerestory.
    with group(None,(x,y,0),scale=scale):
        ring('darkStone',(0,0,0),[(2.86,-.63),(2.86,.34),(3.02,.4),(3.02,.54),(0,.54)],6)
        ring('mistStone',(0,0,.54),[(3.06,0),(3.06,.1),(0,.1)],6)
        for i in range(6):
            with instance('ListeningTing'+str(double),(0,0,0),i*pi/3) as make:
                if not make:
                    continue
                x0,y0 = 1.22,-1.22*sqrt(3)
                ring('stone',(x0,y0,.64),[(.226,0),(.226,.09),(.18,.15),(.175,.28),(.13,.32)],12)
                rod('plumWood',(x0,y0,.93),(x0,y0,3.57),.139,.121,12)
                for z,w,h in ((1.12,.37,.115),(3.01,.13,.14),(3.41,.24,.24)):
                    box('lacquer',(0,y0,z),(2.44,w,h))
                for j in range(6):
                    x1 = (j-2.5)*.384
                    box('plumWood',(x1,y0,3.2),(.041,.06,.32))
                    for h in (3.13,3.28):
                        box('plumWood',(x1,y0,h),(.24,.058,.032))
                        box('plumWood',(x1+.12,y0,3.205),(.031,.055,.18))
                for s in (-1,1):
                    beam('lacquer',(s*1.22,y0,2.72),(s*.67,y0,3.26),.108)
                    box('darkWood',(s*.87,y0,.86),(.115,.24,.45))
                with group(None,(0,0,3.51)):
                    _roof_facet(1.91,1.91*sqrt(3),.74 if double else .013,
                                (.74 if double else .013)*sqrt(3),1.08 if double else 2.22,.56,.19,rafters=True)
                if double:
                    box('lacquer',(0,-1.27,4.76),(1.51,.18,.8))
                    for j in range(8):
                        box('wood',((j-3.5)*.175,-1.37,4.79),(.031,.03,.53))
                    with group(None,(0,0,5.17)):
                        _roof_facet(1.55,1.55*sqrt(3),.013,.013*sqrt(3),1.98,.51,.19)
        ring('patina',(0,0,7.15 if double else 5.73),[(.26,-.12),(.28,0),(.19,.1),(.23,.24),(.13,.37),(.14,.53),(0,.77)],16)


def _gallery(x,y,bays,yaw,scale=1):
    with group(None,(x,y,0),yaw,scale):
        for i in range(bays):
            with instance('RainGallery',(i*3.24,0,0)) as make:
                if not make:
                    continue
                box('wetStone',(1.62,0,.36),(3.24,2.95,.4))
                box('pathStone',(1.62,0,.605),(3.24,3.09,.09))
                rod('slate',(0,0,3.94),(3.24,0,3.94),.11)
                for s in (-1,1):
                    y0 = s*1.18
                    rod('darkStone',(0,y0,-.81),(0,y0,.35),.19)
                    ring('stone',(0,y0,.65),[(.21,0),(.22,.12),(.16,.21),(.15,.33)],12)
                    rod('plumWood',(0,y0,.94),(0,y0,3.32),.122,.11,12)
                    for z,w,h in ((1.12,.37,.096),(2.91,.148,.12),(3.18,.22,.23)):
                        box('lacquer',(1.62,y0,z),(3.24,w,h))
                    for j in range(4):
                        box('stone',((j+.5)*.81,y0,.86),(.12,.23,.42))
                        box('plumWood',((j+.5)*.81,y0,3.012),(.07,.11,.19))
                    for j in range(2):
                        beam('plumWood',(j*3.24,y0,2.48),(.6+2.04*j,y0,3.09),.122)
                    with group(None,(1.62,0,3.22),pi if s>0 else 0):
                        _roof_facet(1.62,1.77,1.62,0,.71,0,.18,gable=True)


def _waterside():
    _ting(-4,40)
    _gallery(-1.65,40,3,-.17)
    _gallery(7.89,38.36,4,.31)
    _ting(7.89,38.36,.89,False)
    # A smaller rain shelter brought down to the pool's edge.
    _ting(-10.69,19.59,.71,False)
    _gallery(-10.7,18.22,2,-pi/2,.67)


def _perch(number, foot, yaw, scale):
    with group(f'Perch{number}',foot,yaw,scale):
        with group(None,scale=.001):
            _grip(number,scale)
            # A long sloping mantle from nape to rump, with the throat drawn
            # back under the lower jaw. The eye band climbs up the hindneck.
            _plumage('oriole',[(31,-15,6,8),(34,-31,26,19),(40,-56,44,29),
                (49,-72,55,36),(59,-76,63,40),(71,-70,68,42),(82,-57,70,41),
                (92,-42,70,38),(102,-23,69,34),(111,-8,69,31),(118,5,74,30),
                (126,13,83,31),(135,19,89,32),(143,23,90,31),(150,28,88,28),
                (156,34,83,24),(161,41,76,18),(164,48,69,11),(165,54,63,5)],36)
            _eye(70,28,138,5.3,'#ae451e')
            gape = (1,6,3,5,1)[number-1]
            _bill('#dc7660',[(79,137,11,7),(90,139,9,6),(103,141,6,4.8),
                             (114,141,3.3,3.1),(121,139,1.6,1.5),(123,137,.4,.4)])
            _bill('#66272a',[(81,132,10,4),(91,133,8,2),(104,136,5,.8),(120,137,1,.5)])
            _bill('#b95540',[(79,131,10,5),(91,130,8.5,4),(106,133-.6*gape,5,2.8),
                             (116,135-gape,2.5,1.6),(122,136-gape,.5,.45)])
            for s in (-1,1):
                ball('#72382d',(91,s*8.4,140),(2.4,.74,1.1),9,5)
                for j in range(6):
                    _feather(1 if j>2 else 0,(-43,s*(2+j*2),54-j),
                             (-171+j*j*.85,s*(2.9+4.3*j),9+j*1.25),6,(0,0,1),5-j*.65)
                # Oblique yellow tips on black primaries. The mantle overlaps
                # the leading edge, leaving the folded secondaries exposed.
                for j in range(9):
                    _feather(1 if j in (3,6) else 0,
                             (14-j*2,s*(33-j*2),69+j*3.6),
                             (-115+j*5,s*(13+j*2.2),39+j*3.2),
                             7,(0,s,.18+j*.12),16-j*.49)
                for j in range(7):
                    _feather(1 if j==4 else 0,(24,s*(36-j*2.2),74+j*4.4),
                             (-85+j*4,s*(26+j),47+j*5.4),8,(0,s,.2+j*.15),14-j*.55)
                for j in range(7):
                    _feather(2,(31,s*(30-j*2.5),80+j*3.8),
                             (-40+j*3,s*(40-j*2.1),58+j*6.9),8,(0,s,.22+j*.16),14-j*.53)


def _switch(base,a,length,variant):
    """Flexible pendants with alternate, rolled lanceolate leaves."""
    key = 'QingboSwitch'+str(variant)
    with instance(key,base,a,length) as make:
        if not make:
            return
        r = Random(key)
        u = r.uniform
        drift,bow = u(-.13,.23),u(.16,.33)
        points = []
        for j in range(13):
            t = j/12
            points.append((bow*(1-(1-t)**5)+drift*t*t,.057*t*sin(t*5+variant),-t*(.67+.33*t)))
        path('#626536',points,[.0038-.0032*j/12 for j in range(13)],5)
        flora._spray('willow',base=points[0],tip=points[8],angle=pi/2,width=.19,skew=drift)
        for j in range(26):
            f = (j+u(.12,.95))*12/26
            p = flora._along(points[int(f)],points[int(f)+1],f%1)
            b = j*flora._turn+u(-.27,.27)
            d = u(.042,.113)*(1-.017*j)
            h = u(.053,.123)
            width = u(.005,.009)
            twist = u(-1.28,1.28)
            bend = u(-.025,.025)
            color = r.choice(('#638238','#89A448','#496F37','#739244')) if j<21 else '#97B452'
            verts,faces = [],[]
            for k,(t,w) in enumerate(((0,.04),(.12,.57),(.31,1),(.53,.91),(.75,.62),(.91,.28),(1,.012))):
                q = flora._offset(p,b,d*t*(1.65-.65*t),-h*t*(.53+.47*t))
                q = flora._offset(q,b+pi/2,bend*t*t)
                roll = twist*(t-.27)
                for side in (-1,0,1):
                    reach = width*w*side
                    verts.append(flora._offset(q,b+pi/2,reach*cos(roll),reach*sin(roll)-.32*abs(reach)))
                if k:
                    for m in (3*k-3,3*k-2):
                        faces.append((m,m+3,m+4,m+1))
            mesh(color,verts,faces,True)
            path('#A2AF5B',verts[1:15:3],[.00048,.00042,.00033,.00021,.00007],3)


def _overhangs(rng):
    # Model low, storm-bent leaders separately to place the singers on real wood.
    for i,(s,y,x,z,size) in enumerate(((-1,-3.4,-1.69,1.86,1.84),(1,2.51,1.91,1.54,1.95),
                                      (-1,11.78,-2.36,1.23,1.51),(1,16.6,2.65,1.77,1.64),
                                      (-1,23,-5.29,2.12,1.43)),1):
        bank = _edge(s,y)
        limb = [(bank+s*1.42,y-.53,.39),(bank+s*.49,y-.29,.95),(bank-s*.44,y+.18,1.16),
                ((bank+x)*.5,y+.48,z+.035),(x,y,z),(x-s*.43,y+.26,z+.15)]
        radii = [.415,.31,.19,.091,.036,.009]
        path('bark',limb,radii,11)
        for k in range(20):
            j = 1+k%2
            t = rng.random()
            radius = radii[j]+(radii[j+1]-radii[j])*t
            p = flora._along(limb[j],limb[j+1],t)
            # Thin broken cushions sunk into the upper bark of the leaning leader.
            p = (p[0],p[1]+radius*.32*sin(k*2.4),p[2]+radius*.86)
            ball('liverwort',p,(radius*(.46+.27*cos(k)),radius*.39,radius*.19),8,4)
        for k in range(7):
            p = flora._along(limb[2],limb[3],k/6)
            tip = flora._offset(p,k*2.4,rng.uniform(.48,1.12),rng.uniform(.63,1.4))
            path('bark',[p,flora._offset(p,k*2.4,.43,.28),tip],[.053,.027,.006],6)
            crown('leaf',tip,.52,.36,k,.8)
            for j in range(3):
                length = rng.uniform(.71,1.86)
                # Dense short laterals at the shoulder, with longer individual
                # switches hanging free below them. Keep the original tree seed.
                with group(None,tip,scale=.48):
                    flora._whip(rng,(0,0,0),k+j,length)
                _switch(tip,k+j*2.1,length*.94,(i+3*k+j)%9)
        _perch(i,(x,y,z+.033),pi+.28 if s>0 else -.33,size)
    for x,y,z,a in ((-.9,3,3.33,.78),(1.38,12.9,2.47,2.83),(-2.7,26.8,3.45,-.21)):
        flora.oriole(x,y,z,a)


def _shallows():
    """Graded pond bottom beneath the carp, beyond the clear-water margin."""
    from causeways import _drift
    rng=Random(418)
    def depth(x,y):
        return -.76+.08*cos(x*1.8+.77*y)+.043*sin(y*5.1-x)+.038*cos(6*x-y)
    size=63
    verts=[]
    for j in range(size):
        for i in range(size):
            x,y=-4+(i-31)*.3,18+(j-31)*.3
            verts.append((x,y,depth(x,y)))
    mesh('silt',verts,[(k,k+1,k+size+1,k+size) for k in range(size*(size-1)) if k%size<size-1],True)
    for _ in range(104):
        x,y=rng.uniform(-9,2),rng.uniform(13,24)
        for j in range(rng.randint(3,15)):
            u,v=x+rng.gauss(0,.34),y+rng.gauss(0,.27)
            r=rng.uniform(.03,.125)
            ball(rng.choice(('#48574b','#394d48','#746f59','#293f38')), (u,v,depth(u,v)+.005),
                 (1.53*r,r,.69*r),9,5)
        if rng.random()<.23:
            _drift(rng,x,y,.006,'peach' if rng.random()<.43 else 'petal',rng.randrange(3,8))


def _duckling(index,look,lift,pitch):
    # Millimetres. Blend the head turn through the neck; the cap, eye stripe
    # and bill turn as one while the shoulders remain square to the wake.
    r = Random(index)
    chin = r.uniform(67,73)
    profile = ((-32,-22,33,21),(-21,-72,72,43),(0,-99,96,55),
               (20,-112,105,59),(35,-113,108,58),(48,-105,108,54),
               (60,-91,105,49),(70,-66,101,43),(78,-32,98,37),
               (84,9,97,33),(91,26,102,32),(101,26,112,36),
               (113,24,119,41),(125,26,120,43),(136,30,117,40),
               (145,37,110,35),(152,48,101,27),(156,58,91,18),
               (158,68,81,7))
    arc = [(cos(tau*j/32),sin(tau*j/32)) for j in range(32)]
    rings = []
    for z,back,front,w in profile:
        t = max(0,min(1,(z-68)/35))
        t *= t*(3-2*t)
        c,s = cos(t*look),sin(t*look)
        ring = []
        for u,v in arc:
            x = (back+front+(front-back)*u)*.5-chin
            y = w*v
            ring.append((chin+c*x-s*y,s*x+c*y,z+t*lift))
        rings.append(ring)
    # More buff on the cheeks and throat, narrower paired flank patches.
    # Anchor the dark line to the eye even in a crouching chick.
    patch = r.uniform(.93,1.13)
    def down(i,j):
        z = profile[i][0]
        u = j/32
        if z<78:
            u += .014*sin(3*tau*u)*patch
            v = .29+(z-32)*.0069*patch+.027*sin(4*tau*u)
        elif z<113:
            v = .656+(z-78)*.00255
        else:
            v = .792+(z-125)*.0056
        # Carry the dark mantle up the nape, not across the buff cheeks.
        if 70<z<113:
            v -= max(0,1-abs(.5-u)*6)*(113-z)*.004
        return u,v
    _skin('chick',rings,down)
    reach = r.uniform(.88,1.04)
    lower,upper = r.choice((('#b38459','#554343'),('#aa7650','#473c38'),('#9c7658','#514949')))
    with group(None,(chin,0,lift),look):
        with group(None,(-chin,0,0)):
            _eye(90,40,125,6,'#724828')
            def bill(mat,sections):
                _bill(mat,[(108+(x-108)*reach,z+(x-108)*pitch,w,h) for x,z,w,h in sections])
            bill(lower,((104,111,16,6),(121,104,13,5),(139,100,14,4),
                        (150,100,12,3.2),(155,101,5,1.3)))
            bill(upper,((103,116,16,9),(119,112,13,6),(132,107,13,5),
                        (144,105,15,4),(153,104,11,3),(156,102,4,1.3)))
            for s in (-1,1):
                ball('#251f20',(108+18*reach,8*s,113+18*pitch),(3,2,1.5),8,5)
    for s in (-1,1):
        for j in range(5):
            _feather(7,(-72,s*6*j,46),(-124+j*j,s*6*j,49-j*3),7,(0,0,1),2)
        # Short, overlapping down rather than developed adult flight feathers.
        for j in range(12):
            x,z = r.uniform(-49,6),r.uniform(35,58)
            w = 55-.36*(z-35)-.002*x*x
            _feather(7,(x,s*w,z),(x-26,s*(w-1+.1*x),z-9),5,(0,s,.42),3.6)


def _duck(index,x,y,a,pose=None):
    with group(f'Duck{index}',(x,y,0),a):
        if pose is None:
            mallard(index,True)
        else:
            size,look,lift,pitch = pose
            with group(None,scale=.001*size):
                _duckling(index,look,lift,pitch)


def _families():
    for start,x,y,a,trail in (
        # Along, across, heading adjustment, then size, glance, neck lift and bill slope.
        (1,.93,-.4,.22,((-.54,.13,-.19,(1.04,-.24,5,.06)),
                        (-.91,-.19,.2,(.91,.19,-11,-.15)),
                        (-1.13,.06,-.13,(.98,-.54,1,-.04)),
                        (-1.46,.31,-.28,(.88,.17,8,.21)),
                        (-1.87,-.03,.18,(1.01,-.09,-7,-.24)))),
        (7,-.77,14.25,2.93,((-.54,-.07,.22,(.93,.51,-8,-.13)),
                            (-.88,.16,-.21,(1.05,-.28,6,.1)),
                            (-1.23,-.24,.32,(.89,.04,1,-.19)),
                            (-1.6,-.03,-.12,(.99,.39,-5,.06))))):
        _duck(start,x,y,a)
        for i,(dx,dy,heading,pose) in enumerate(trail,1):
            _duck(start+i,x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),a+heading,pose)


def _fish(rng):
    from lakefauna import carp
    for i in range(24):
        x,y = ((-4.65,17.41),(-2.8,18.83),(-5.6,19.74))[i//8]
        a = (.38,2.1,-1.26)[i//8]+rng.uniform(-.38,.38)
        dx,dy = (i%4-1.5)*.71+rng.uniform(-.1,.1),(.5 if i%8>3 else -.5)*.49
        p = (x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),rng.uniform(-.24,-.13))
        with group(f'Carp{i+1}',p,a,rng.uniform(.69,1.11)):
            carp(i,rng.randrange(5))


def _skiff():
    # Tarred bamboo matting in overlapping hoops over a varnished open hull.
    with group('Boat_Willow',(5,30,0),-.17):
        stations = [(-3,.24,.63),(-2.69,.44,.49),(-1.95,.64,.39),(-.91,.74,.35),
                    (0,.77,.35),(.94,.73,.36),(1.91,.61,.42),(2.65,.37,.58),(3.13,.069,.82)]
        for s in (-1,1):
            verts = []
            for x,w,z in stations:
                verts.extend([(x,s*w,z),(x,s*.92*w,.16),(x,s*.67*w,-.22),(x,0,-.24)])
            mesh('darkWood',verts,[(k,k+4,k+5,k+1) if s>0 else (k,k+1,k+5,k+4)
                                    for k in range(len(verts)-4) if k%4!=3])
            path('wood',[(x,s*w,z) for x,w,z in stations],.04,8)
            path('lacquer',[(x,s*w*.97,z-.096) for x,w,z in stations],.032,7)
            box('wood',(0,s*.45,.45),(2.4,.28,.073))
            for j in (-1,0,1):
                box('darkWood',(j,s*.45,.336),(.11,.24,.21))
        for j in range(1,len(stations)):
            x0,w0,h0 = stations[j-1]
            x1,w1,h1 = stations[j]
            mesh('wood',[(x0,-w0*.96,.260),(x1,-w1*.96,.260),(x1,w1*.96,.260),(x0,w0*.96,.260)],[(0,1,2,3)])
        for x,w,z in (stations[0],stations[-1]):
            box('darkWood',(x,0,(z-.19)*.5),(.044,2*w,z+.19))
        def hoop(x,r):
            return [(x,r*cos(j*pi/22),.37+r*1.84*sin(j*pi/22)) for j in range(23)]
        for i in range(3):
            x = -.47+i*.87
            r = .691+.013*i
            mesh('lacquer',hoop(x-.49,r)+hoop(x+.49,r),[(k,k+1,k+24,k+23) for k in range(22)],True)
            for dx in (-.49,-.21,.1,.39,.49):
                path('wood' if abs(dx)>.4 else 'darkWood',hoop(x+dx,r+.012),.018,6)
        for j in (3,7,11,15,19):
            _,y,z = hoop(0,.675)[j]
            rod('wood',(-.97,y,z),(1.78,y,z),.022,n=6)
        sculler()


def build():
    rng = Random(68452)
    _garden(rng)
    _bridge(rng)
    _waterside()
    _overhangs(rng)
    _families()
    _shallows()
    _fish(rng)
    _skiff()
    # Keep the optical axis forward at the lintel, then dip under the boughs.
    # The near-water pause leaves room below the bridge for its reflected arc.
    return [
        ((-.58,-24.4,2.15),(0,-13.8,3.88),38),
        ((.03,-22.3,2.42),(0,-13.8,4.69),44),
        ((.25,-15.35,2.11),(-.28,-6.35,2.32),47),
        ((.46,-9.42,1.94),(-1.46,-3.07,1.97),38),
        ((-.16,-5.08,1.39),(.37,-.32,.52),42),
        ((-.65,-2.26,.81),(.28,7.8,.45),47),
        ((.02,.15,1.26),(.74,6.51,1.53),43),
        ((.27,4.73,1.08),(-.21,10.46,1.14),49),
        ((-.17,8.47,1.12),(-.88,14.3,.55),43),
        ((-.72,12.36,1.83),(-3.93,18.16,.18),42),
        ((-2.4,15.49,3.02),(-4.39,18.3,-.08),42),
        ((-3.48,18.75,2.29),(-4.19,36.2,2.06),38),
        ((-3.25,21,1.68),(4.6,30.4,1.3),38),
        ((-2.9,23.05,1.14),(-2.67,38.8,2.68),36),
    ]


def angles():
    return [
        ('新横河桥','A circle in the stream',((-.75,-1.47,.69),(.29,7.94,.39),49)),
        ('柳梢闻莺','A call in the willows',((.28,-.75,1.42),(1.77,2.48,1.69),32)),
        ('花港观鱼','Viewing Fish at Flowery Pond',((-2.63,15.99,3.68),(-4.38,18.44,-.15),45)),
        ('水榭听雨','Rain on the gallery',((-1.4,25.22,1.57),(-3.03,39.2,2.64),39)),
    ]
