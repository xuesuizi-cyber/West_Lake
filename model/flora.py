"""West Lake foreground planting. Template coordinates are metres, Z up."""
from itertools import count as serial
from math import atan2, cos, floor, sin, sqrt, tau
from random import Random

from geo import ball, crown as canopy, group, instance, mapped_mesh, mesh, path, ring, rod, strip


_placement = Random(1163)
_birds = serial(1)
_turn = 2.39996322973


def _offset(p, a, d, h=0):
    return (p[0] + d*cos(a), p[1] + d*sin(a), p[2] + h)


def _along(p, q, t):
    return tuple(x + (y-x)*t for x, y in zip(p, q))


def _stem(points, radii, sides=5, snow=False):
    path('bark', points, radii, n=sides)
    if not snow:
        return
    # A broken, narrowing ridge along the load-bearing side, not a white cylinder.
    verts = []
    faces = []
    for i, ((x,y,z), r) in enumerate(zip(points, radii)):
        prev, nxt = points[max(0, i-1)], points[min(i+1, len(points)-1)]
        dx, dy, dz = (b-a for a,b in zip(prev, nxt))
        run = sqrt(dx*dx + dy*dy)
        slope = run / sqrt(run*run + dz*dz)
        w = min(.115, 1.3*r) * slope
        u, v = -dy/run*w, dx/run*w
        h = z + slope*r*.66
        verts.extend(((x-u,y-v,h), (x,y,h+w*.83), (x+u,y+v,h)))
        if i:
            k = 3*i
            faces.extend(((k-3,k,k+1,k-2), (k-2,k+1,k+2,k-1)))
    mesh('snow', verts, faces, smooth=True)


def _trunk(rng, height, radius, bend, snow=False):
    # Fluted buttress roots running into a crooked, slowly twisting bole.
    u = rng.uniform
    points = [(0,0,-radius)]
    for t, angle in ((.08,0),(.31,.3),(.64,-.96),(1,.42)):
        lean = bend*u(.09,.37)*min(1,t*3)
        points.append(_offset(points[-1], angle+u(-.68,.68), lean, height*t-points[-1][2]))
    rows = []
    scales = (1.72,1.23,.96,.81,.57)
    for i, scale in enumerate(scales):
        for t in ((0,.5) if i<4 else (0,)):
            center = points[i]
            if t:
                center = _offset(_along(center,points[i+1],t),i*_turn,radius*.09)
                scale = (scale+scales[i+1])*.5
            row = []
            for j in range(21):
                a = tau*j/21 + .09*(i+t)
                flute = (.26/(1+i+t))*cos(7*a-i*.5)+.049*sin(3*a)
                row.append(_offset(center,a,radius*(scale+flute)))
            rows.append(row)
    strip('bark',rows,21,caps=True)
    for i in range(7):
        a = i*tau/7+u(-.13,.13)
        foot = _offset(_along(points[1],points[2],u(.28,.94)), a, radius*.69)
        ankle = _offset((0,0,0), a, radius*u(1.24,1.81), radius*u(.09,.29))
        toe = _offset(ankle,a+u(-.44,.44),radius*u(.68,1.63),-ankle[2])
        tip = _offset(toe,a+u(-.83,.83),radius*u(.55,1.42),-radius*.68)
        _stem([foot,ankle,toe,tip],[radius*.47,radius*.39,radius*.17,.008],6,snow)
        if i%2:
            _stem([ankle,_offset(toe,a+1.34,radius*.68,-radius*.28)],
                  [radius*.21,.009],5,snow)
    return points


def _blade(mat, root, tip, a, width, lift):
    # A curved midrib and asymmetric fold keep hanging blades from reading as diamonds.
    mid = _offset(_along(root,tip,.42),a,lift,.38*lift)
    right = _offset(mid,a-tau/4,width,-.31*width)
    left = _offset(mid,a+tau/4,width*.84,.58*width)
    mesh(mat,(root,right,mid,left,tip),((0,1,2),(0,2,3),(2,1,4),(3,2,4)),smooth=True)


# Stalk positions in the botanical cutouts, measured from the growing end.
_stalk = {'willow':(.50,.01),'peach':(.40,.055),'petal':(.40,.055),'needles':(.44,.03)}


def _spray(mat, base, tip, angle, width, skew):
    # The willow cutout hangs from its upper edge. Flowering fans grow upwards.
    # Wrap the image around a curved shoot rather than crossing flat cards.
    hanging = mat=='willow'
    anchor,root = _stalk.get(mat,(.44,.115))
    mirror = skew<0
    if mirror:
        anchor = 1-anchor
    verts = []
    for t,scale in ((.34,1),(.69,.94),(1,.78)):
        bow = 4*t*(1-t)
        center = _offset(_along(base,tip,t),angle,skew*width*bow*.45)
        center = _offset(center,angle-tau/4,width*bow*(.46 if hanging else .21),width*.18*bow)
        twist = angle+skew*(t-.5)
        verts.extend((_offset(center,twist,-width*scale),_offset(center,twist,width*scale)))
    # Pull the blank margin behind the joint so the visible stalk meets wood.
    axis = _along(verts[0],verts[1],anchor)
    origin = _along(base,axis,-root/(1/3-root))
    verts[:0] = (_offset(origin,angle-skew*.5,-1.74*width*anchor),
                 _offset(origin,angle-skew*.5,1.74*width*(1-anchor)))
    faces = ((0,1,3,2),(2,3,5,4),(4,5,7,6))
    uv = [((i+mirror)%2,1-(i//2)/3 if hanging else (i//2)/3) for f in faces for i in f]
    mapped_mesh('crown'+mat,verts,faces,uv)


def _whip(rng, base, a, length):
    # An arched switch straightens under its own weight. A light curtain of
    # finer laterals ends above the individual leaves at the free tip.
    u = rng.uniform
    drift, bow = u(-.18,.23), u(.13,.46)*min(1,length)
    curve = u(-.17,.17)
    # Flexible new growth blows further sideways than a mature, heavy switch.
    fall = length*(1-8*curve*curve)
    wind = .19+.14*sin(base[0]+.7*base[1])
    points = []
    for t in (0,.10,.25,.47,.73,1):
        p = _offset(base,a,bow*(1-(1-t)**5)+drift*t,-fall*t*(.72+.28*t))
        p = _offset(p,a+tau/4,curve*sin(t*5)*t)
        points.append(_offset(p,.42,wind*length*t*t))
    path('leaf',points,[.007,.005,.004,.003,.002,0],n=3)
    width = min(.44,fall*.32)*u(.39,1)
    _spray('willow',base,_along(points[3],points[5],u(.14,.82)),
           a+tau/4+u(-.84,.84),width,u(-.71,.71))
    if length>2.48:
        # A short fork at the shoulder rather than a second layer down the tail.
        side = a+u(-1.4,1.4)
        tip = _offset(points[2],side,.28+bow,-fall*(.22+drift*.47))
        _spray('willow',points[1],tip,side+tau/4,width*.77,u(-.55,.55))
    base_color = rng.choice(('leaf','willow','leafDark','leafLight'))
    n = int(7+3.6*length)
    for k in range(n):
        t = (k+rng.random())/n
        f = 5*t**.78
        p = _along(points[int(f)],points[int(f)+1],f%1)
        angle = a+k*_turn+u(-.27,.27)
        reach = u(.047,.158)*(1.14-.48*t)
        tip = _offset(p,angle,reach,-u(.047,.21)*(.62+.47*t))
        color = base_color if rng.random()<.72 else ('leaf' if t<.4 else 'leafLight')
        _blade(color,p,tip,angle,u(.007,.018),u(.012,.031))


def _willow(rng):
    u = rng.uniform
    trunk = _trunk(rng,u(2.12,2.69),.36,u(.75,1.12))
    def arch(root, control, tip, radius, end_radius, sides, segments):
        # Sample wood and attachment sites from the same quadratic.
        spine, radii = [], []
        for j in range(segments+1):
            t = j/segments
            spine.append(_along(_along(root,control,t),_along(control,tip,t),t))
            radii.append(end_radius+(radius-end_radius)*(1-t)**1.3)
        _stem(spine,radii,sides)
        return spine

    for i in range(7):
        a = i*_turn+u(-.37,.37)
        rise = i/6
        start = _along(trunk[3],trunk[4],rise)
        elbow = _offset(start,a,u(.55,.95)-.32*rise,u(.46,.84)+.51*rise)
        shoulder = _offset(elbow,a+u(-.71,.71),u(.46,.98)-.24*rise,u(.37,.83)+.47*rise)
        crown = _offset(shoulder,a+u(-.86,.86),u(.23,.68),u(.42,.83))
        crook = _offset(_along(start,elbow,.47),a+tau/4,u(-.16,.16),.12)
        arch(start,crook,elbow,.161,.115,8,4)
        leader = arch(elbow,shoulder,crown,.118,.033,7,6)
        spur_angle = a+rng.choice((-1,1))*u(.72,1.43)
        spur = _offset(elbow,spur_angle,u(.56,.89),u(.25,.61))
        arch(elbow,_offset(elbow,spur_angle+.21,.29,.41),spur,.057,.021,5,4)
        for j in (-1,1):
            b = spur_angle+j*u(.34,.86)
            base = _offset(spur,b,u(.32,.72),u(-.18,.29))
            arch(spur,_offset(spur,b,.29,.29),base,.021,.005,4,4)
            _whip(rng,base,b,u(1.09,min(2.86,base[2]-.24)))
        for k in range(3):
            b = a+(k-1)*.98+u(-.39,.39)
            p = leader[(2,6,5)[k]]
            reach = u(.74,1.48)-.21*rise
            control = _offset(p,b,reach*.45,u(.77,1.36))
            end = _offset(p,b+u(-.29,.29),reach,u(-.24,.5))
            arm = arch(p,control,end,.041,.005,5,8)
            # Short upright fork and fine leaf fans along the sunlit crest.
            for j in (2,4):
                q = arm[j]
                side = b+(-1 if j==2 else 1)*u(.79,1.74)
                bud = _offset(q,side,u(.19,.54),u(.04,.29))
                twig = arch(q,_offset(q,side,.16,.32),bud,.013,.003,3,4)
                _whip(rng,bud,side,u(.4,1.43))
                _whip(rng,twig[2],side+.91,u(.31,.74))
            cascade = u(1.67,4.47)
            for j in range(5):
                angle = b+(-1)**j*u(.39,1.48)
                joint = arm[3+j]
                base = _offset(joint,angle,u(.19,.59),u(-.24,.09))
                arch(joint,_offset(joint,angle+.19,.21,u(.11,.31)),base,.014,.004,3,4)
                length = min(base[2]-u(.24,.74),cascade*u(.39,1.21))
                _whip(rng,base,angle,length)
            _whip(rng,end,b,min(end[2]-.24,cascade))


def _needles(rng, center, a, size):
    # Fan-shaped sprays overlap in strata, with lighter, upturned new growth.
    u = rng.uniform
    canopy('needles',center,size*.94,size*.43,a,1.36)
    for j in range(9):
        b = a+j*_turn
        reach = size*u(.42,1.02)
        tip = _offset(center,b,reach,(size-reach)*.53+u(-.055,.13))
        tip = _offset(tip,a,size*.24)
        _spray('needles',center,tip,b+tau/4,size*u(.16,.29),u(-.36,.36))
        mid = _along(center,tip,.58)
        path('leafDark',[center,mid,tip],[.012,.007,0],n=3)
        for k in range(6):
            angle = b+k*_turn
            p = _along(mid,tip,k/5)
            top = _offset(p,angle,u(.055,.13),u(.064,.14))
            mesh('leaf' if j%3 else '#66804C',(_offset(p,angle-1.57,.007),top,
                 _offset(p,angle+1.57,.007)),[(0,1,2)])


def _pine(rng):
    u = rng.uniform
    trunk = _trunk(rng, 3.43, .36, 1.48)
    high = _offset(trunk[-1],2.57,.7,1.5)
    peak = _offset(high,.48,.46,1.27)
    _stem([trunk[-1],high,peak],[.214,.133,.062],9)
    spine = trunk[3:]+[high,peak]
    for i in range(10):
        t = i/3
        p = _along(spine[int(t)],spine[min(3,int(t)+1)],t%1)
        a = i*_turn+u(-.37,.37)
        reach = (2.93-i*.214)*u(.79,1.18)
        knee = _offset(p,a,reach*.36,u(-.53,.16))
        bend = _offset(knee,a+u(-.61,.61),reach*.44,u(.06,.55))
        end = _offset(bend,a,reach*.22,u(.18,.44))
        _stem([p,knee,bend,end],[.129-i*.008,.087-i*.004,.049,.021],7)
        for j in range(5):
            q = bend if j<2 else end
            b = a+j*_turn
            twig = _offset(q,b,u(.18,.65),u(.07,.4))
            _stem([q,twig],[.028,.009],4)
            _needles(rng,twig,b,u(.48,.95))
    _needles(rng,peak,1,.86)


def _flower(rng, p, a):
    # Five cupped petals and a deep carmine throat. Tilt the whole corolla
    # around its lateral axis to show both profiles and open faces.
    r = rng.uniform(.023,.042)
    pitch = rng.uniform(.29,1.97)
    def point(t, d, lift):
        x, y = d*cos(t), d*sin(t)
        q = _offset(p, a, x*cos(pitch)+lift*sin(pitch), lift*cos(pitch)-x*sin(pitch))
        return _offset(q,a+tau/4,y)
    color = rng.choice(('peach','petal','petal','#F3B5B5'))
    edge = [p]
    faces = []
    for i in range(5):
        t = i*tau/5
        d = r*rng.uniform(.89,1.08)
        lip = d*rng.uniform(.33,.67)
        edge.extend((point(t-.67,d*.62,d*.32),point(t-.28,d,lip),
                     point(t,d*.94,lip*.86),point(t+.28,d,lip),point(t+.67,d*.62,d*.29)))
        j = 1+5*i
        faces.extend((0,j+k,j+k+1) for k in range(4))
    mesh(color,edge,faces,smooth=True)
    throat = [point(t*tau/5,r*.34,r*.22) for t in range(5)]
    mesh('#C95F6F',[p,*throat],[(0,i+1,(i+1)%5+1) for i in range(5)],smooth=True)
    mesh('#F2CE79',[point(t*tau/3,r*.16,r*.29) for t in range(3)],[(0,1,2)])


def _bud(rng,p,a):
    # Closed rosy bud with a pointed tip and darker clasping sepals.
    r = rng.uniform(.009,.016)
    center = _offset(p,a,r*.91,r)
    row = [_offset(center,a+tau/4,r*cos(t),r*sin(t)) for t in (0,tau/5,2*tau/5,3*tau/5,4*tau/5)]
    strip('#9E5053',[[p],row],5)
    strip('peach',[row,[_offset(p,a,r*1.72,r*2.26)]],5)


def _maple_leaf(rng, p, a, hue):
    r = rng.uniform(.114,.208)
    tilt, twist = rng.uniform(-.85,.47),rng.uniform(-.5,.5)
    hub = _offset(p,a,.32*r,.038)
    verts = [hub]
    # Five acuminate palmate lobes with deep sinuses on a short red petiole.
    for i in range(-2,3):
        angle = a+i*.93
        for da,f in ((-.465,.35),(0,1-.105*i*i),(.21,.6-.06*i*i)):
            d = f*r
            z = d*(tilt*cos(angle-a)+twist*sin(angle-a))-.025*f*f
            verts.append(_offset(hub,angle+da,d,z))
    verts.append(_offset(hub,a+2.325,.35*r,.008))
    mesh(hue,verts,[(0,i,i+1) for i in range(1,len(verts)-1)],smooth=True)
    mesh('maple',(p,_offset(hub,a-1.57,.006),_offset(hub,a+1.57,.006)),[(0,1,2)])


def _deciduous(rng, kind):
    snow = kind=='bare'
    u = rng.uniform
    peach = kind=='peach'
    trunk = _trunk(rng,2.12,.26 if peach else .31,.77,snow)
    blush = u(.14,.53)
    for i in range(6):
        a = i*_turn+u(-.39,.39)
        base = _along(trunk[3],trunk[4],(i/5)**.7)
        knee = _offset(base,a,u(.45,1.04),u(.39,1.18))
        fork = _offset(knee,a+u(-.84,.84),u(.38,.89),u(.52,1.24))
        top = _offset(fork,a+.43,u(.18,.63),u(.52,1.14))
        crook = _offset(_along(base,knee,.48),a+1.57,u(-.19,.19),u(-.14,.16))
        _stem([base,crook,knee,fork,top],[.144,.121,.092,.064,.033],8,snow)
        for j in range(4):
            # Alternate lateral fruiting wood, an upright leader, and a lower tier.
            p = (fork,top,_along(fork,top,.46),knee)[j]
            direction = a+(-1.13,0,1.13,1.84)[j]+u(-.52,.52)
            bend = _offset(p,direction,u(.39,.86),u(.19,.71))
            end = _offset(bend,direction+u(-.65,.65),u(.31,.72),u(-.18,.43) if j==3 else u(.21,.93))
            _stem([p,bend,end],[.047,.029,.011],5,snow)
            hue = rng.choice(('maple','maple','mapleGold'))
            if not snow and not peach:
                canopy(hue,_along(bend,end,.31),u(.55,.92),u(.29,.53),direction,u(.83,1.41))
            shoots = rng.randint(2,4) if j==3 else rng.randint(3,5)
            for k in range(shoots):
                b = direction+k*_turn+u(-.36,.36)
                start = _along(bend,end,k/(shoots-1))
                twig = _offset(start,b,u(.27,.65),u(-.12,.46))
                tip = _offset(twig,b+u(-.67,.67),u(.21,.52),u(.13,.67))
                _stem([start,twig,tip],[.018,.01,.002],4,snow)
                if snow:
                    for m in range(4):
                        q = _along(twig,tip,m/3)
                        angle = b+m*_turn
                        joint = _offset(q,angle,u(.12,.32),u(.08,.33))
                        last = _offset(joint,angle+.61,u(.09,.28),u(.09,.36))
                        _stem([q,joint,last],[.007,.004,.001],3)
                        if m%2:
                            _stem([joint,_offset(joint,angle-.91,u(.1,.23),u(.04,.23))],[.004,.001],3)
                    continue
                # Long sprays following each branch replace spherical clumps. Allow
                # thin extensions of the leader to show through the open margins.
                tint = ('petal' if rng.random()<blush else 'peach') if peach else hue
                width = u(.29,.49) if peach else u(.42,.67)
                _spray(tint,start,_along(twig,tip,u(.91,1.11)),b+1.57,width,u(-.42,.42))
                side = _offset(twig,b+1.22,u(.26,.53),u(.11,.48))
                _stem([twig,side],[.007,.001],3)
                _spray('peach' if peach else hue,twig,side,b-.26,width*.77,.18)
                if peach:
                    for root,last in ((start,twig),(twig,tip),(twig,side)):
                        node = _along(root,last,u(.38,.83))
                        angle = b+u(-1.3,1.3)
                        _flower(rng,node,angle)
                        if rng.random()<.55:
                            _flower(rng,_along(node,last,.21),angle+_turn)
                        _bud(rng,_along(node,last,.67),angle-_turn)
                        _blade('leafLight',node,_offset(node,angle+.83,.097,.05),angle+.83,.014,.017)
                    continue
                accent = rng.choice(('mapleGold','#A33A23','#CE5927'))
                for m in range(10):
                    q = (_along(start,twig,m/3) if m<3 else _along(twig,tip,(m-3)/4)
                         if m<8 else _along(twig,side,(m-7)/2))
                    _maple_leaf(rng,q,b+m*_turn,hue if m<7 else accent)


def tree(x,y,z,kind,size=1):
    variant = _placement.randrange(3)
    key = kind+str(variant)
    with instance(key,(x,y,z),_placement.random()*tau,size*_placement.uniform(.93,1.08)) as create:
        if create:
            rng = Random(key)
            if kind=='willow':
                _willow(rng)
            elif kind=='pine':
                _pine(rng)
            else:
                _deciduous(rng,kind)


def _disk(x,y,radius):
    a = _placement.random()*tau
    d = radius*sqrt(_placement.random())
    return x+d*cos(a),y+d*sin(a)


def grass(x,y,z,radius,count=80):
    for _ in range(count):
        key = 'grass'+str(_placement.randrange(4))
        px,py = _disk(x,y,radius)
        with instance(key,(px,py,z),_placement.random()*tau,_placement.uniform(.63,1.35)) as create:
            if not create:
                continue
            rng = Random(key)
            for j in range(10):
                a = _turn*j
                root = _offset((0,0,-.047),a,rng.uniform(0,.084))
                h = rng.uniform(.135,.41)
                w = rng.uniform(.007,.018)
                mid = _offset(root,a,h*.19,h*.69)
                tip = _offset(mid,a,h*.43,h*rng.uniform(.021,.42))
                mat = rng.choice(('grass','grassLight','grassDark'))
                lower = _offset(root,a,h*.036,h*.34)
                verts = [_offset(root,a-1.57,w),_offset(root,a+1.57,w),
                         _offset(lower,a-1.57,w),_offset(lower,a+1.57,w),
                         _offset(mid,a-1.39,w*.7),_offset(mid,a+1.75,w*.7),tip]
                mesh(mat,verts,[(0,2,3,1),(2,4,5,3),(4,6,5)],smooth=True)


def _pad(variant,rng,*,close=False):
    # Lotus leaves are peltate, with an unbroken, rippled margin and a
    # depressed central attachment. Some rise on long, inclined petioles.
    h = (.048,.182,.346,.528)[variant]
    r = rng.uniform(.273,.372)
    hub = (0,0,h)
    if variant and close:
        stem,radii = [],[]
        for i in range(25):
            t = i/24
            stem.append(((1-t)*(.08+.09*t),(1-t)*(.164*t-.04),h*t-.08*(1-t)))
            radii.append(.008-.004*t+.0018*t**8)
        path('reed',stem,radii,n=16)
    elif variant:
        path('reed',[(.08,-.04,-.08),(.065,.021,h*.5),hub],[.008,.006,.005],n=6)
    verts,faces = [hub],[]
    coords=[(.5,.5)]
    n = 288 if close else 80
    rings = (tuple(i/24 for i in range(1,23)) + (.945,.965,.978,.986,.992,.996,.999,1)
             if close else (.09,.26,.52,.72,.88,.975,1))
    slope = .033 if not variant else rng.uniform(.14,.42 if variant==1 else .53)
    fold = rng.uniform(.4,2.2)
    for i in range(n):
        a = i*tau/n
        if close:
            d = r*(1+.054*sin(3*a+fold)+.016*cos(6*a+fold)+.006*sin(11*a))
            curl = .076*sin(4*a+fold)+.038*sin(7*a)+.019*cos(12*a+fold)
            roll = .011+.005*sin(4*a+fold)+.003*cos(9*a)
        else:
            d = r*(1+.055*sin(3*a+fold)+.029*cos(7*a)+.014*sin(13*a))
            curl = .09*sin(5*a)+.05*sin(9*a+fold)+.026*cos(14*a)
        # Carry the slope around the lip. Turning the last few millimetres
        # back under the blade avoids a sawtooth silhouette at grazing angles.
        for j,t in enumerate(rings):
            radius = d*t
            rise = (.08+.12*t+t*t*curl)*radius+.003*t*cos(17*a)
            if close:
                rim = t**45
                radius -= roll*rim*rim
                rise += (.0017*t*cos(18*a)+.0011*t*t*sin(36*a+fold)
                         + t**7*(.0036*sin(23*a+fold)+.0016*cos(41*a)) - roll*rim)
            p=_offset(hub,a,radius,max(.022-h,rise+radius*slope*cos(a)))
            verts.append(p)
            coords.append((.5+.47*t*cos(a),.5+.47*t*sin(a)))
            b=1+len(rings)*i+j
            c=1+len(rings)*((i+1)%n)+j
            faces.append((0,b,c) if j==0 else (b-1,b,c,c-1))
    mapped_mesh('lotus-pad',verts,faces,[coords[k] for f in faces for k in f])
    if close:
        for _ in range(9):
            i = rng.randrange(n)
            j = rng.randrange(5,21)
            size = rng.uniform(.0013,.0043)
            p = verts[1+i*len(rings)+j]
            ball('lotusDew',(*p[:2],p[2]+size*.62),(size,size,size*.89),12,7)


def _lotus_flower(variant,rng):
    h = (.70,.87,.79,.73,.94)[variant]
    bud = variant==2
    pale = variant==3
    hub = (0,0,h)
    u = rng.uniform
    path('reed',[(.046,-.04,-.12),(-.018,.027,h*.52),(-.015,.018,h*.86),hub],
         [.008,.007,.006,.009],n=7)
    if not bud:
        # Flat-topped receptacle with individual embedded nutlets and a fringe
        # of recurving, pollen-bearing filaments.
        ring('#F9BC32',hub,[(.009,0),(.018,.023),(.031,.053),(.029,.057),(0,.058)],n=20)
        for i in range(14):
            p = _offset(hub,i*_turn,.006*sqrt(i),.058)
            ball('#BF8220',p,(.0029,.0029,.0016),6,3)
        for i in range(36):
            a = i*_turn
            end = _offset(hub,a,u(.035,.052),u(.043,.066))
            rod('#FFCB40',_offset(hub,a,.014,.011),end,.0016,.001,n=3)
            ball('#FFDB55',end,(.0023,.0023,.0042),5,3)
    # Overlapping whorls curl inwards about a sloping midrib. The margins
    # turn towards the axis as the petal goes from horizontal to upright.
    layers = ((7,.041,.153,.022),) if bud else (
        (9,.173,.048,.055),(8,.142,.092,.052),(7,.099,.125,.045),(5,.061,.135,.033))
    for layer,(count,reach,rise,width) in enumerate(layers):
        for i in range(count):
            a = i*tau/count+layer*_turn+u(-.076,.076)
            d = reach*u(.94,1.07)
            z = rise*u(.88,1.12)
            if variant==4:
                d *= .86
                z *= 1.11
            elif variant==1:
                d*=1.06
                z*=.79
            length = sqrt(d*d+z*z)
            curl = u(.011,.025)
            root = _offset(hub,a,.007)
            verts,coords,faces=[],[],[]
            # A continuous cup, with a furled rim, rather than three flat colour bands.
            segments=14
            across=9
            bend=u(-.013,.013)
            for j in range(segments+1):
                t=.003+.994*j/segments
                spread=sin(tau*.5*t)**.79
                radial=d*(sin(t*3.04) if bud else t*(1+.12*sin(t*tau*.5)))
                mid=_offset(root,a,radial,z*t-curl*sin(t*tau*.5))
                for k in range(across):
                    q=k/(across-1)
                    s=2*q-1
                    lip=width*spread*s*s*.31
                    edge=_offset(mid,a,-lip*z/length,lip*d/length+.0017*sin(s*8+a)*t*t)
                    p=_offset(edge,a+tau/4,width*spread*s+bend*t*t)
                    if j and k:
                        ix=len(verts)
                        faces.append((ix-across-1,ix-1,ix,ix-across))
                    verts.append(p)
                    coords.append((q,.01+.98*t))
            mat='lotus-pale' if pale or (layer>1 and variant==1) else 'lotus-petal'
            mapped_mesh(mat,verts,faces,[coords[v] for f in faces for v in f])
    for i in range(5):
        a = i*tau/5
        tip = _offset(hub,a,.046 if bud else .085,.075 if bud else .004)
        _blade('#86A151',_offset(hub,a,.004,-.012),tip,a,.023,.014)


# One spatial hash spans neighbouring beds. Compare the actual leaf strata,
# not just root positions, so a taller leaf can shade a floating one.
_lotus_sites = {}


def _reserve(x,y,layer,footprint):
    i,j=floor(x),floor(y)
    for a in range(i-1,i+2):
        for b in range(j-1,j+2):
            for u,v,h,r in _lotus_sites.get((a,b),()):
                distance=footprint+r
                if layer!=h:
                    distance*=.72 if abs(layer-h)==1 else .46
                if (x-u)**2+(y-v)**2 < distance*distance:
                    return False
    _lotus_sites.setdefault((i,j),[]).append((x,y,layer,footprint))
    return True


def lotus(x,y,radius,count=35):
    for i in range(count):
        for _ in range(36):
            px,py=_disk(x,y,radius)
            variant=_placement.randrange(4)
            key='lotus'+str(variant)
            size=_placement.uniform(.73,1.17)
            if _reserve(px,py,variant,.41*size):
                break
        else:
            continue
        with instance(key,(px,py,0),_placement.random()*tau,size) as create:
            if create:
                _pad(variant,Random(key))
        if i%5==0:
            variant=(i//5)%5
            key='lotusBloom'+str(variant)
            for _ in range(14):
                a=_placement.random()*tau
                u,v=px+.39*cos(a),py+.39*sin(a)
                if _reserve(u,v,4,.237):
                    with instance(key,(u,v,0),a,_placement.uniform(.91,1.15)) as create:
                        if create:
                            _lotus_flower(variant,Random(key))
                    break


def _feather(mat,root,tip,width,camber,fringe=None):
    # Asymmetric vanes folded down on either side of the shaft.
    angle = atan2(tip[1]-root[1],tip[0]-root[0])
    verts = [root]
    faces = [(0,1,2),(0,2,3)]
    for i,(t,f) in enumerate(((.22,.68),(.54,1),(.82,.83),(.94,.5))):
        p = _along(root,tip,t)
        ridge = _offset(p,angle+1.57,width*.15*f,camber*sin(t*tau*.5))
        verts.extend((_offset(ridge,angle-1.57,width*f,-.25*width*f),ridge,
                      _offset(ridge,angle+1.57,width*f*.72,-.21*width*f)))
        if i:
            j = 3*i+1
            faces.extend(((j-3,j,j+1,j-2),(j-2,j+1,j+2,j-1)))
    mesh(mat,verts,faces,smooth=True)
    mesh(fringe or mat,verts[-3:]+[tip],[(0,3,1),(1,3,2)],smooth=True)


def oriole(x,y,z,yaw=0):
    # Neutral glide. Local X points billward; only the wings exceed |Y|=.034.
    number = next(_birds)
    yellow = '#F5C321'
    lemon = '#FFDC38'
    ink = '#202024'
    slate = '#39383B'
    with group(f'BirdOriole{number:04}',(x,y,z),yaw,1.18):
        # Tapered rump, full breast and a continuous shoulder into the neck.
        rows = []
        for x0,w,h,z0 in ((-.088,.007,.008,.001),(-.069,.016,.017,.003),
                           (-.033,.028,.028,.004),(.006,.033,.035,.002),
                           (.038,.031,.033,.004),(.057,.025,.023,.011),(.073,.011,.012,.017)):
            rows.append([(x0,w*cos(i*tau/20),z0+h*sin(i*tau/20)) for i in range(20)])
        strip(yellow,rows,20,caps=True)
        ball(lemon,(.057,0,.021),(.035,.029,.029),20,12)
        path('#CD7963',[(.081,0,.02),(.103,0,.02),(.117,0,.015)],[.009,.005,.0008],n=9)
        rod('#AB5649',(.084,0,.014),(.116,0,.015),.005,.0006,n=7)
        for side in (-1,1):
            path(ink,[(.028,0,.039),(.037,.018*side,.037),(.049,.027*side,.029),
                      (.068,.026*side,.025),(.086,.012*side,.02)],[.008,.007,.006,.005,.003],n=7)
            ball('#AB5649',(.068,.028*side,.026),(.0046,.003,.0046),12,6)
            ball('black',(.069,.03*side,.026),(.0032,.002,.0032),10,6)
            ball('white',(.07,.0318*side,.027),(.0009,.0007,.0009),6,4)
            for i in range(5):
                root = (-.061,side*(.002+i*.002),-.001)
                tip = (-.148+i*.003,side*(.003+i*.0057),-.007-i*.001)
                _feather(ink if i<4 else yellow,root,tip,.006,.002,lemon if i>1 else ink)
            shoulder = (.028,.018*side,.015)
            wrist = (.032,.106*side,.029)
            elbow = (-.034,.079*side,.022)
            back = (-.056,.016*side,.008)
            wing = [shoulder,wrist,elbow,back,(-.004,.057*side,.035)]
            faces = [(i,(i+1)%4,4) for i in range(4)]
            mesh(yellow,wing,faces if side>0 else [f[::-1] for f in faces],smooth=True)
            # Long outer primaries fan back at the wrist; shorter secondaries
            # round out the trailing edge all the way into the flank.
            for i in range(10):
                t = i/9
                root = _along(wrist,elbow,t*.75)
                tip = (.012-.116*t,side*(.206+.018*sin(t*4.2)-.063*t),.016-.028*t)
                _feather(ink if i%2 else slate,root,tip,.011,.008,yellow if i>6 else ink)
            for i in range(8):
                t = i/7
                root = _along(elbow,back,t)
                tip = (-.106+.014*t,side*(.119-.09*t),-.009+.011*t)
                _feather(ink,root,tip,.012,.009,lemon)
            for i in range(13):
                t = i/12
                root = _along(shoulder,wrist,t)
                tip = (-.073+.083*t,side*(.035+.109*t),.012+.017*t)
                _feather(yellow if i<9 else ink,root,tip,.011,.012,lemon)
