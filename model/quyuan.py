"""Quyuan · a summer morning on the lotus walk, in metres above the lake."""
from math import cos, hypot, pi, sin, sqrt, tau
from random import Random

from mathutils import Vector

from architecture import _drum
from flora import _pad, grass, lotus, tree
from fragrant import first_light
from geo import ball, beam, box, group, instance, mapped_mesh, mesh, path, ring, rod
from life import boat
from waters import _bank, _stone, _walk


_DECK = .90
_PAVILION = (1.6, 12, _DECK)
_GALLERY = (-12.65, 7.3, _DECK)
_HERO = (0, -.032, .747)


def _wing(w, d, iw, id_, rise, lift, *, hip=True):
    """One swept tile field, measured at eave and at its upper purlin."""
    steps = (0, .055, .12, .20, .31, .44, .59, .76, .9, 1)
    tiles = round(2*w/.169)

    def at(u, t, h=0):
        return (u*(w+(iw-w)*t), -d+(d-id_)*t,
                rise*t*(.28+.72*t) + lift*abs(u)**3.4*(1-t)**3 + h)

    # The half-round cover tiles taper as the hips converge. The dark timber
    # underbelly and the fascias follow the very same curve as the tile edge.
    cols = [(2*(i+q)/tiles-1, h) for i in range(tiles)
            for q,h in ((0,0),(.22,.004),(.32,.037),(.5,.053),(.68,.037),(.78,.004))]+[(1,0)]
    n = len(cols)
    v = [at(u,t,h*(1-t*(1-iw/w))) for t in steps for u,h in cols]
    mesh('tile', v, [(i,i+1,i+n+1,i+n) for j in range(len(steps)-1)
                      for i in range(j*n,(j+1)*n-1)])
    mesh('slate', v[:n]+[at(u,0,-.115) for u,_ in cols],
         [(i+n,i+n+1,i+1,i) for i in range(n-1)])
    us = [2*i/tiles-1 for i in range(tiles+1)]
    n = len(us)
    mesh('darkWood', [at(u,t,-.115) for t in steps for u in us],
         [(i,i+n,i+n+1,i+1) for j in range(len(steps)-1) for i in range(j*n,(j+1)*n-1)])
    path('darkWood',[at(u,0,-.135) for u in us],.049)
    path('wood',[at(u,0,-.181) for u in us],.014,6)
    for i in range(tiles):
        u = 2*(i+.5)/tiles-1
        x,y,z = at(u,0,-.007)
        rod('slate',(x,y+.015,z),(x,y-.055,z),.065,n=12)
        rod('tileEdge',(x,y-.055,z),(x,y-.061,z),.043,n=10)
        rod('slate',(x,y-.061,z),(x,y-.067,z),.027,n=8)
        if hip:
            path('darkWood',[at(u,t,-.143) for t in steps[:7]],.034,6)
    if not hip:
        return
    # A second, rolled crest stands proud of each upturned corner.
    x,y,z = at(1,0)
    length = hypot(w-iw,d-id_)
    a,b = (w-iw)/length,(id_-d)/length
    ridge = [at(1,t,.069) for t in reversed(steps)]
    ridge += [(x+a*q,y+b*q,z+h) for q,h in ((.135,.23),(.242,.46),(.32,.62),(.397,.67))]
    path('slate',ridge,[.085]*len(steps)+[.075,.047,.024,.007],9)
    path('tileEdge',[(x,y,z+.071) for x,y,z in ridge[:-3]],.018,5)
    path('lacquer',[at(1,t,-.128) for t in steps],.086,8)


def _corbel(x,y,z):
    with instance('QuyuanCarvedArm',(x,y,z)) as new:
        if not new:
            return
        for h,w,d in ((0,.32,.32),(.115,.73,.185),(.225,.45,.46),(.355,1.11,.235)):
            box('lacquer',(0,0,h),(w,d,.124))
        for s in (-1,1):
            path('plumWood',[(s*x,0,z) for x,z in ((.12,-.41),(.27,-.24),(.44,-.19),
                 (.49,-.09),(.42,-.035),(.35,-.105),(.39,-.145))],.041,7)
            beam('lacquer',(s*.07,0,-.28),(s*.41,0,.08),.073)
            box('plumWood',(s*.28,0,.229),(.14,.22,.11))
        beam('lacquer',(0,.26,.26),(0,-.554,.44),.145,.133)
        box('plumWood',(0,-.46,.526),(.26,.18,.134))


def _pavilion():
    with group(None, _PAVILION):
        _drum('wetStone',6,[(2.27,-1.34),(2.27,-.41),(2.17,-.19)])
        _drum('mistStone',6,[(2.22,-.19),(2.22,-.037),(2.19,0)])
        for i in range(6):
            a = i*pi/3
            # The open south-west bay faces the last dogleg of the walk.
            with group(None,(0,0,0),a):
                _corbel(.9,-1.559,2.44)
                with instance('QuyuanPostBay',(0,0,0)) as new:
                    if new:
                        p = (.9,-1.559,0)
                        ring('mistStone',p,[(.188,0),(.188,.106),(.174,.132),(.159,.221),(.137,.232),(0,.232)],16)
                        rod('darkWood',(.9,-1.559,.23),(.9,-1.559,2.64),.121,.107,n=16)
                        box('lacquer',(0,-1.559,2.58),(1.81,.196,.244))
                        box('darkWood',(0,-1.559,2.895),(1.81,.155,.126))
                        box('wood',(0,-1.655,2.50),(1.79,.026,.028))
                        for k in range(-7,8):
                            box('lacquer',(.106*k,-1.559,2.768),(.033,.042,.152))
                        beam('lacquer',(.9,-1.559,2.88),(.52,-.901,3.78),.12,.146)
                        rod('lacquer',(.55,-.953,3.75),(.55,-.953,4.89),.095,n=12)
                        for h in (3.832,4.058,4.56):
                            box('lacquer',(0,-.953,h),(1.1,.147,.164))
                        for k in range(-4,5):
                            box('darkWood',(.108*k,-.953,4.3),(.028,.056,.48))
                        beam('lacquer',(.55,-.953,4.56),(0,0,5.66),.118)
                if i != 5:
                    with instance('QuyuanBentSeat',(0,-1.559,0)) as new:
                        if new:
                            box('plaster',(0,0,.18),(1.59,.16,.36))
                            box('darkWood',(0,.06,.405),(1.61,.384,.09))
                            box('plumWood',(0,-.147,.823),(1.64,.097,.081))
                            for j in range(-6,7):
                                x = j*.116
                                path('lacquer',[(x,.025,.445),(x,-.071,.543),(x,-.118,.697),(x,-.147,.81)],.021,6)
                            box('plumWood',(0,-.092,.618),(1.62,.051,.045))
                for key,r,inner,z,h,lift in (('Lower',3.04,1.1,3.04,.86,.68),('Upper',2.28,.109,4.76,1.35,.59)):
                    with instance('Quyuan'+key+'Eave',(0,0,z)) as new:
                        if new:
                            _wing(r*.5,r*sqrt(3)/2,inner*.5,inner*sqrt(3)/2,h,lift)
        ring('patina',(0,0,6.02),[(.18,0),(.196,.102),(.145,.17),(.122,.26),(.168,.29),
            (.119,.361),(.089,.41),(.122,.476),(.074,.532),(.083,.62),(0,.73)],24)
        ball('bronze',(0,0,6.79),(.092,.092,.151),16,8)
        # The drum is open between tiers, with a recessed lotus ceiling.
        _drum('darkWood',6,[(1.102,3.741),(1.102,3.791)])
        ring('patina',(0,0,3.737),[(0,-.085),(.201,-.058),(.39,-.033),(.418,0)],24)
        for j in range(12):
            with group(None,(0,0,3.73),j*tau/12):
                path('bronze',[(0,0,-.093),(-.07,-.169,-.08),(0,-.364,-.042),(.07,-.169,-.08),(0,0,-.093)],.013)


def _gallery_roof():
    # Xieshan: hipped skirt, then two straight upper slopes and white gables.
    for a in (0,pi):
        with instance('QuyuanGalleryLongWing',(0,0,3.29),a) as new:
            if new:
                _wing(4.25,3.8,2.14,1.69,.71,.428)
        with instance('QuyuanGalleryShortWing',(0,0,3.29),a+pi/2) as new:
            if new:
                _wing(3.8,4.25,1.69,2.14,.71,.428)
        with instance('QuyuanUpperGable',(0,0,4),a) as new:
            if new:
                _wing(2.14,1.69,2.14,0,1.02,0,hip=False)
                for side in (-1,1):
                    edge = [(side*1.69*(1-t),1.02*t*(.28+.72*t)-.083)
                            for t in (0,.055,.12,.20,.31,.44,.59,.76,.9,1)]
                    path('lacquer',[(2.135,y,z) for y,z in edge],.095,8)
                    if side>0:
                        edge.reverse()
                    mesh('plaster',[(2.013,y,h) for y,z in edge for h in (-.14,z)],
                         [(j,j+2,j+3,j+1) for j in range(0,2*len(edge)-2,2)])
                box('lacquer',(2.059,0,.344),(.099,.117,1.06))
                path('slate',[(1.74,0,5.08-4),(2.03,0,1.11),(2.191,0,1.207),(2.258,0,1.36)],
                     [.129,.127,.079,.021],10)
    rod('slate',(-1.775,0,5.082),(1.775,0,5.082),.132,n=12)


def _window(x,width):
    with instance(f'QuyuanWindow{width}',(x,0,0)) as new:
        if not new:
            return
        box('plaster',(0,0,.388),(width,.17,.776))
        for z,h,d in ((.074,.148,.202),(.811,.119,.214),(2.43,.101,.19),(2.812,.16,.187)):
            box('lacquer',(0,0,z),(width,d,h))
        # Narrow fixed lights border a clear opening. The upper lattice has a
        # continuous turned-square motif; lower rails are at seated eye level.
        n = 4 if width>2 else 3
        w = width/n
        for j in range(n):
            c = w*(j+.5)-width/2
            box('window',(c,0,1.626),(w-.046,.014,1.507))
            for s in (-1,1):
                box('plumWood',(c+s*(w-.026)*.5,0,1.643),(.025,.093,1.58))
                box('lacquer',(c+s*(w*.5-.094),0,1.637),(.019,.047,1.531))
            for h in (1.014,2.234):
                box('lacquer',(c,0,h),(w-.061,.056,.021))
            for u in (-1,1):
                beam('plumWood',(c,0,2.47),(c+u*w*.45,0,2.6),.034)
                beam('plumWood',(c,0,2.73),(c+u*w*.45,0,2.6),.034)
        box('lacquer',(0,0,3.039),(width,.217,.311))


def _tea_room():
    # Leave the central east-west passage clear, even with the stools out.
    for x in (-1.73,1.73):
        with instance('QuyuanTeaTable',(x,-1.758,0)) as new:
            if new:
                box('darkWood',(0,0,.77),(1.223,.662,.071))
                box('lacquer',(0,0,.686),(1.107,.573,.092))
                for s in (-1,1):
                    for t in (-1,1):
                        box('lacquer',(s*.491,t*.228,.333),(.071,.072,.664))
                    box('darkWood',(0,s*.228,.198),(1,.047,.062))
                # A celadon pot, bamboo tray and two white cups of tea.
                box('wood',(0,0,.825),(.71,.317,.039))
                ring('#86aba0',(0,0,.843),[(.061,0),(.093,.035),(.101,.098),(.076,.135),(.069,.155),(0,.155)],24)
                ball('#9bbeb0',(0,0,1.002),(.03,.03,.025),12,5)
                path('#86aba0',[(.073,0,.899),(.128,0,.915),(.156,0,.99),(.182,0,1.003)],[.033,.031,.019,.016])
                path('#86aba0',[(-.086,0,.896),(-.146,0,.899),(-.163,0,.956),(-.135,0,.985),(-.078,0,.964)],.012)
                for s in (-1,1):
                    ring('white',(s*.253,.027,.844),[(.026,0),(.048,.05),(.045,.052),(.025,.009),(0,.009)],16)
                    rod('#b67e31',(s*.253,.027,.874),(s*.253,.027,.884),.039,n=16)
        for s in (-1,1):
            with instance('QuyuanStool',(x+s*.857,-1.75,0)) as new:
                if new:
                    ring('darkWood',(0,0,0),[(0,.382),(.21,.382),(.224,.404),(.213,.436),(0,.436)],20)
                    for j in range(4):
                        with group(None,(0,0,0),j*pi/2):
                            beam('lacquer',(.127,.127,0),(.104,.104,.399),.049)
                            box('lacquer',(0,.117,.135),(.223,.032,.031))
    # Silk-mounted photographic study on the rear wall, between two windows.
    box('plaster',(0,2.7,1.51),(2.1,.17,3.02))
    box('lacquer',(0,2.598,.132),(2.1,.067,.264))
    box('paper',(0,2.586,1.604),(1.32,.029,2.12))
    mapped_mesh('plate:quyuan_lotus',[(-.568,2.569,.848),(.568,2.569,.848),(.568,2.569,2.36),(-.568,2.569,2.36)],
                [(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])
    for h in (.54,2.665):
        rod('darkWood',(-.733,2.579,h),(.733,2.579,h),.039,n=12)
    for x in (-1.76,1.76):
        with instance('QuyuanSilkLamp',(x,-1.758,2.476)) as new:
            if new:
                rod('bronze',(0,0,.21),(0,0,.66),.012)
                ring('amberPaper',(0,0,0),[(.117,-.216),(.164,-.182),(.164,.176),(.117,.215)],8)
                for h in (-.23,.2):
                    rod('lacquer',(0,0,h),(0,0,h+.033),.129,n=8)
                for j in range(8):
                    a = j*pi/4
                    rod('lacquer',(.164*cos(a),.164*sin(a),-.184),(.164*cos(a),.164*sin(a),.182),.007,n=5)


def _gallery():
    with group(None,_GALLERY):
        box('darkStone',(0,0,-.216),(6.32,5.53,.224))
        for j in range(24):
            box('darkWood',(0,(j-11.5)*.23,-.052),(6.3,.227,.104))
        for s in (-1,1):
            for x in (-3.15,-1.05,1.05,3.15):
                box('wetStone',(x,s*2.65,-.754),(.288,.281,.899))
                box('mistStone',(x,s*2.65,-.434),(.364,.351,.21))
                box('lacquer',(x,s*2.7,1.55),(.182,.226,3.1))
            for y in (-.9,.9):
                box('lacquer',(s*3.15,y,1.55),(.208,.185,3.10))
            box('lacquer',(s*3.15,0,2.811),(.212,1.8,.766))
            with group(None,(s*3.15,0,0),s*pi/2):
                for u in (-1.8,1.8):
                    _window(u,1.8)
            with group(None,(0,s*2.7,0),pi if s>0 else 0):
                for u in (-2.1,0,2.1):
                    if s<0 or u:
                        _window(u,2.1)
        for x in (-3.15,-1.05,1.05,3.15):
            box('lacquer',(x,0,3.069),(.198,6.243,.231))
            for side in (-1,1):
                with group(None,(x,side*2.7,0),pi if side>0 else 0):
                    _corbel(0,0,2.717)
        for j in range(11):
            box('darkWood',(0,(j-5)*.51,3.206),(6.62,.508,.08))
        _gallery_roof()
        _tea_room()


def _bridge():
    # Stone segment work follows the inner arch instead of a flat slab across
    # the aperture. The waterline falls just above the springing of the vault.
    def level(x):
        return .90+1.96*(1-(x/6.2)**2)

    def masonry(mat,profile,depth):
        n = len(profile)
        mesh(mat,[(x,y,z) for y in (-depth,depth) for x,z in profile],
             [tuple(range(n)),tuple(reversed(range(n,2*n)))]+
             [(k,k+n,n+(k+1)%n,(k+1)%n) for k in range(n)])

    with group(None,(-22,7.3,0)):
        r = 2.25
        for j in range(25):
            a,b = (j*pi/25,(j+1)*pi/25)
            left,right = r*cos(b),r*cos(a)
            masonry('wetStone',[(left,r*sin(b)),(right,r*sin(a)),(right,level(right)-.109),(left,level(left)-.109)],1.147)
            a += .0016
            b -= .0016
            masonry('darkStone' if j%4 else 'stone',[(2.217*cos(b),2.217*sin(b)),(2.217*cos(a),2.217*sin(a)),
                    (2.53*cos(a),2.53*sin(a)),(2.53*cos(b),2.53*sin(b))],1.191)
        for side in (-1,1):
            for j in range(7):
                x0,x1 = sorted((side*(r+j*(6.2-r)/7),side*(r+(j+1)*(6.2-r)/7)))
                masonry('darkStone',[(x0,-.57),(x1,-.57),(x1,level(x1)-.109),(x0,level(x0)-.109)],1.149)
        for j in range(40):
            a,b = -6.2+j*.31+.002,-6.2+(j+1)*.31-.002
            h = level((a+b)/2)
            box('stone',((a+b)/2,0,h-.109),(.306,2.458,.218))
        for s in (-1,1):
            y = s*1.09
            for j in range(11):
                x = (j-5)*1.24
                h = level(x)
                box('stone',(x,y,h+.366),(.182,.191,.958))
                box('darkStone',(x,y,h+.067),(.249,.247,.223))
                box('mistStone',(x,y,h+.827),(.22,.22,.072))
                ring('stone',(x,y,h+.855),[(.08,0),(.074,.06),(.109,.11),(.081,.181),(0,.21)],8)
                if j<10:
                    for z,w,d in ((.144,.143,.11),(.42,.102,.443),(.685,.157,.109)):
                        beam('stone' if d<.2 else 'darkStone',(x,y,h+z),(x+1.24,y,level(x+1.24)+z),w,d)


def _sprig(rng,p,a,size):
    variant = rng.randrange(4)
    with instance(f'QuyuanCherrySprig{variant}',p,a,size) as new:
        if not new:
            return
        r = Random(480+variant)
        for j in range(7):
            b = j*2.4
            centre = Vector((.085*cos(b),.085*sin(b),r.uniform(-.086,.093)))
            rod('bark',(0,0,0),centre,.003,.002,4)
            u = Vector((cos(b),sin(b),0))
            v = Vector((-sin(b)*.53,cos(b)*.53,.848))
            for k in range(5):
                t = k*tau/5+.1*j
                m,n = cos(t)*u+sin(t)*v,cos(t)*v-sin(t)*u
                verts = [centre+m*x+n*y+u.cross(v)*z for x,y,z in
                         ((0,0,0),(.021,-.014,.005),(.035,-.009,.011),(.032,0,.015),(.035,.009,.011),(.021,.014,.005),(.02,0,.002))]
                mesh(r.choice(('#f5ced2','#ffece6','#f8dfe0')),verts,[(k,(k+1)%6,6) for k in range(6)],True)
            ball('#c48375',centre,(.008,.008,.008),6,3)


def _canopy(rng):
    # The old leader reaches across the entire inlet. Forks at different
    # depths trail back down over the reflection, leaving the gable clear.
    leader = [Vector(p) for p in ((.48,.39,1.98), (1.14,.71,2.58), (1.93,1.13,2.76),
              (2.91,1.27,3.26), (4.26,1.32,3.52), (5.42,1.04,3.87), (7.01,1.21,3.72),
              (7.89,1.39,3.88), (9.38,1.64,3.59), (10.21,1.94,3.29), (11.37,2.34,3.34))]
    path('bark', leader, [.172,.16,.144,.117,.096,.083,.079,.064,.051,.037,.012], 10)
    for j,dx,dy,dz in ((3,2.58,-1.55,.39),(4,3.57,1.56,.04),(5,3.26,-1.25,-.15),
                       (6,3.94,.47,-.86),(7,2.13,1.31,.60),(8,-2.11,.82,-1.18),
                       (8,1.92,-1.74,-.15),(9,-1.13,.79,-1.75),(10,.52,-1.06,-1.2)):
        limb = [leader[j]]
        for k in range(1,7):
            f = k/6
            limb.append(leader[j]+Vector((dx*f,dy*f,dz*f+.23*sin(f*pi)))+
                        Vector(tuple(rng.uniform(-.118,.118) for _ in range(3))))
        path('bark',limb,[.042,.034,.026,.019,.016,.011,.004],7)
        for k,p in enumerate(limb[1:]):
            for sign in (-1,1):
                a = sign*rng.uniform(.49,1.52) + (pi if dx<0 else 0)
                length = rng.uniform(.37,.83)
                end = p+Vector((cos(a)*length,sin(a)*length,rng.uniform(-.36,.29)))
                middle = p.lerp(end,.54)+Vector((.068,-.039,-.091))
                path('bark',[p,middle,end],[.014,.008,.002],5)
                for i in range(6):
                    q = middle.lerp(end,i*.2)
                    spur = q + Vector((rng.uniform(-.15,.15),rng.uniform(-.16,.16),rng.uniform(-.17,.19)))
                    rod('bark',q,spur,.004,.002,4)
                    _sprig(rng,spur,a+i*2.4,rng.uniform(.83,1.54))
                    if i%2 == k%2:
                        _sprig(rng,q,a+i,rng.uniform(.69,1.19))


def _cherry(rng):
    with group(None,(-17.74,-1.23,.81)):
        path('bark',[(0,0,-.24),(-.34,.18,.78),(.08,.37,1.66),(.48,.39,1.98),(.79,.54,2.97)],
             [.34,.268,.214,.183,.086],10)
        for i,(a,d,z) in enumerate(((.34,5.63,2.42),(.88,3.95,3.79),(-.082,4.51,4.34),
                                      (-.87,3.72,2.72),(1.95,3.43,3.16),(.28,4.62,1.24))):
            start = Vector((.48,.39,1.98) if i%2 else (.08,.37,1.66))
            limb = [start]
            for j in range(1,7):
                t = j/6
                limb.append(start+Vector((d*t*cos(a)+rng.uniform(-.12,.12),d*t*sin(a)+rng.uniform(-.14,.14),
                                         (z-start.z)*t+.163*sin(7*t)+rng.uniform(-.09,.09))))
            path('bark',limb,[.129,.097,.074,.057,.039,.026,.006],8)
            for j in range(2,7):
                for s in (-1,1):
                    b = a+s*rng.uniform(.49,1.38)
                    d1 = rng.uniform(.46,1.16)
                    q = limb[j]+Vector((cos(b)*d1*.55,sin(b)*d1*.55,rng.uniform(-.21,.22)))
                    tip = q+Vector((cos(b+.26)*d1*.45,sin(b+.26)*d1*.45,rng.uniform(.08,.37)))
                    path('bark',[limb[j],q,tip],[.022,.013,.003],5)
                    for k in range(5):
                        p = q.lerp(tip,k*.25)
                        shoot = p+Vector((rng.uniform(-.15,.15),rng.uniform(-.16,.16),rng.uniform(-.12,.24)))
                        rod('bark',p,shoot,.005,.002,4)
                        _sprig(rng,shoot,b+2.4*k,rng.uniform(.79,1.38))
                        _sprig(rng,p,b+k,rng.uniform(.62,1.06))
        _canopy(rng)


def _shore(rng):
    _bank(rng,-38,7,13.7,23,.84)
    _bank(rng,-22,28,15,9,1.05,('willow','pine'),9)
    _bank(rng,-17.74,-1.23,3.4,3.5,.85)
    _bank(rng,-17,-13,6.1,6.8,1.02,('willow','pine'),5)
    _bank(rng,-30,-4,5.78,9,.78)
    _bank(rng,1.6,12,2.64,2.57,.524)
    for x,y,z,k,s in ((-28.56,4.62,.65,'willow',1.37),(-29.93,9.34,.81,'pine',1.63),
                      (-33,2.6,.80,'pine',1.26),(-32,-3,.8,'willow',1.51),(-26.02,-1.26,.72,'pine',1.1),
                      (-27.8,1.15,.65,'willow',1),(-26,22,.81,'willow',1.23),(-13,24,.91,'pine',1.32)):
        tree(x,y,z,k,s)
    for j in range(14):
        a = j*2.4
        x,y = -17.74+2.59*cos(a),-1.23+2.59*sin(a)
        _stone(rng,x,y,.38,rng.uniform(.41,.89))
        grass(x,y,.66,.47,28)
    _cherry(rng)
    # Low, dark rails like the walk in front of Zhanbi Lou: no stone fence
    # between the seated eye and the flowers. The mitred slabs stop at the sill.
    pts = [(-9.5,7.3),(-6.25,7.3),(-6.25,9.57),(-2.61,9.57),(-.046,11.05)]
    _walk(pts,_DECK,1.57,False)
    for s in (-1,1):
        corners = [(-9.5,7.3+s*.69),(-6.25-s*.69,7.3+s*.69),(-6.25-s*.69,9.57+s*.69),
                   (-2.61-s*.185,9.57+s*.69),(-.046-s*.345,11.05+s*.598)]
        for p,q in zip(corners,corners[1:]):
            path('darkWood',[(*p,1.347),(*q,1.347)],.044,8)
            for j in range(2):
                x,y = ((p[k]+q[k])/2 for k in (0,1)) if j else p
                rod('darkWood',(x,y,.896),(x,y,1.359),.049,.043,n=8)
    _walk([(-28.2,7.3),(-32,7.3),(-35.8,6.3)],.902,2.38,False)


def _flowers():
    # Open water follows a reversed S, widening in front of the gallery and
    # again behind the flower. Tight clusters interrupt both receding edges.
    beds = ((-7.38,-8.2,2.46),(-3.62,-9.02,1.74),(.06,-9.55,2.09),(5.2,-8.12,2.54),
            (-6.77,-3.51,1.84),(-4.9,-.62,1.45),(-2.95,-2.87,1.07),(-2.33,-.14,.69),
            (-2.56,2.77,1.57),(-5.39,3.64,1.35),(-8.51,4.26,.96),(-9.56,.88,.73),
            (2.83,-3.55,2.26),(2.89,.28,1.22),(5.85,-.33,1.46),(8.47,-4.55,2.27),
            (11.73,-.65,2.16),(7.62,3.74,2.35),(4.62,5.62,1.07),(2.26,7.11,1.19),
            (-.22,6.03,1.25),(-3.36,6.65,1.21),(7.26,9.44,2.38),(11.42,11.21,1.75),
            (14.64,10.34,1.41),(8.38,14.39,2.15),(4.41,16.64,2.13),(-.69,17.91,2.67),
            (-3.52,13.59,1.69),(-6.98,13.05,1.58),(-6.57,17.59,2.58),(-11.21,14.11,1.74),
            (11.57,18.71,2.47),(15.57,14.83,1.99),(-17.5,11.23,1.31),(-20.23,1.54,.75),
            (10.84,4.39,1.8),(14.36,4.63,2.09),(18.06,5.74,1.82),(19.32,8.16,1.27),
            (8.59,6.48,1.44),(11.61,8.03,1.78),(6.88,11.81,1.54),(5.85,8.34,1.08),
            (2.51,3.68,1.41),(-1.41,4.38,1.02),(1.9,5.77,.79),(-4.75,1.23,.91),
            (-8.15,-1.52,1.04),(-11.94,2.37,.89),(-14.06,1.52,.76))
    for x,y,r in beds:
        lotus(x,y,r,round(6.22*r*r))
    with group('lotusQuyuanHero'):
        first_light()
    for i,(x,y,v,s,a) in enumerate(((-.544,-.296,3,.92,.74),(.59,-.18,3,.98,2.6),
                                    (-.216,.661,1,.86,4.7),(.43,.667,2,.82,5.73),
                                    (-.904,.51,2,.83,.36),(.93,-.926,1,.82,2.61))):
        with group(f'lotusQuyuanLeaf{i}',(x,y,0),a,s):
            _pad(v,Random(f'Quyuan leaf {i}'),close=True)


def build():
    _shore(Random(9632))
    _bridge()
    _gallery()
    _pavilion()
    _flowers()
    # A wooded spit on the far side of the walk masks the bright bare
    # approach to the ridge without closing the eastward tower channel.
    _bank(Random(8213),-11.2,47,14,6.5,.93,('willow','pine','pine'),13)
    boat(59,9.16,-1.01)
    return [((-10.18,-8.04,1.36),(-12.54,7.3,2.57),40),
            ((-6.03,-6.32,1.93),(-5.36,8.63,2.07),42),
            ((-2.18,-4.95,1.61),(.19,4.41,1.54),42),
            ((-.45,-2.73,1.11),(0,.55,.786),35),
            ((-.21,-1.29,.81),_HERO,31),
            ((-.104,-1.106,.744),_HERO,30),
            ((.061,-1.137,.715),_HERO,30),
            ((.45,-2.64,1.48),(.167,2.44,2.04),42),
            ((1.67,-3.21,2.02),(1.6,11.96,3.39),44),
            ((6.54,-2.86,3.23),(1.6,12,3.37),43),
            ((12.28,.88,4.09),(1.49,12,3.27),44),
            ((16.97,7.93,3.34),(1.6,12,3.22),43)]


def angles():
    return [('金波穿洞','Gold beneath the arch',((-22.61,-4.67,.82),(-22,7.3,.83),34)),
            ('花影映窗','Blossom at the windows',((-8.92,-8.91,1.13),(-13.21,7.3,2.52),39)),
            ('一盏清茶','Tea above the lake',((-14.5,7.57,2.43),(-13.56,5.39,1.98),58)),
            ('荷间一塔','Leifeng beyond the lotus',((.42,1.6,1.46),(2514,547,1.46),7.2)),
            ('初绽','First light on a lotus',((-.26,-.755,1.44),_HERO,34))]
