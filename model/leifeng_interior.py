"""Leifeng: the brick remains, galleries, carved screens and gold lotus vault.

Measurements, plaque and relief details: Jing Leifengta, 新塔风貌 / 文化陈设.
The open winding stair replaces the lift in the present-day exhibition halls.
"""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np

from geo import ball, beam, box, group, instance, mapped_mesh, mesh, path, ring, rod


_C = cos(pi/8)
_S = sin(pi/8)
_O = (0,0,0)
_STEP = pi/4
_IN, _OUT = 2.46, 4.38


def plaque():
    # Qigong's blue tablet, cropped from the site's first gallery photograph.
    with group(None,(0,-13.37,14.66)):
        box('lacquer',_O,(3.58,.21,1.19))
        for s in (-1,1):
            box('gold',(0,-.13,s*.499),(3.42,.11,.099))
            box('bronze',(s*1.67,-.145,0),(.128,.12,1.12))
            for t in (-1,1):
                ball('gold',(s*1.665,-.202,t*.493),(.069,.04,.069),8,4)
        mapped_mesh('plate:leifeng',[(x,-.133,z) for x,z in
                    ((-1.62,-.47),(1.62,-.47),(1.62,.47),(-1.62,.47))],
                    [(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])


def terrace(door):
    """Shell only: the foundation is accessible through the rear stone portal."""
    d,w = 28.9*_C,28.9*_S
    for s in (-1,1):
        cut = 1.58 if door else 0
        box('mistStone',(s*(w+cut)/2,-d,2.57),(w-cut,.87,4.79))
    box('mistStone',(0,-d,7.04),(2*w,.87,4.31))
    for j in range(-3,4):
        x = j*3.15
        if not j and door:
            for s in (-1,1):
                box('darkStone',(1.61*s,-d-.18,2.55),(.28,1.39,4.7))
            box('darkStone',(0,-d-.21,4.92),(3.55,1.43,.41))
        else:
            box('stone',(x,-d-.41,4.56),(2.74,.28,7.72))
            box('mistStone',(x,-d-.556,4.59),(2.39,.105,6.38))
            box('#a59580',(x,-d-.618,4.59),(1.87,.065,4.69))
    box('paleStone',(0,-d-.26,8.93),(2*w,.81,.58))
    rod('stone',(-w,-d,.16),(-w,-d,9.29),.66,n=8)


def _door_leaf(sign,width,height):
    # Leaves have swung inwards at their pins, not painted over an opaque wall.
    with group(None,yaw=-sign*1.31):
        x = -sign*width/2
        box('plumWood',(x,0,.49),(width,.113,.86))
        for u in (-1,1):
            box('lacquer',(x+u*(width/2-.048),0,height/2),(.106,.161,height-.055))
            box('bronze',(x,0,.51+u*.274),(width*.78,.13,.042))
        for z in (.92,height-.11):
            box('plumWood',(x,0,z),(width,.134,.14))
        for j in range(1,6):
            box('plumWood',(-sign*j*width/6,0,(height+.84)/2),(.034,.057,height-1))
        for t in (.11,.22,.76,.87):
            box('lacquer',(x,0,.93+t*(height-1)),(width,.073,.043))
        for z in (.42,height-.43):
            rod('bronze',(0,0,z-.12),(0,0,z+.12),.104,n=8)
        ball('gold',(-sign*width*.88,-.096,1.08),(.069,.06,.069),8,5)


def facade(level,radius,top):
    w,d = radius*_S,radius*_C
    opening = 1.41 if not level else .91
    height = 3.79 if not level else 2.47
    # Below the eaves: exposed jambs and white lime panels. Beyond the eaves
    # this same wall closes the tall spaces that carry the carved friezes.
    box('plaster',(0,-d,(height+top)/2),(2*w,.29,top-height))
    rod('plumWood',(-w,-d,-.045),(-w,-d,top+.04),.245,.19,12)
    for s in (-1,1):
        center = s*(w+opening)/2
        span = w-opening
        box('plaster',(center,-d,(height-.042)/2),(span,.29,height+.042))
        box('plumWood',(s*opening,-d,height*.5),(.226,.51,height+.15))
        box('lacquer',(center,-d,.28),(span,.391,.33))
        if level <= 1:
            ww = span*.641
            h = height*.53
            z = height*.536
            for side in (-1,1):
                y = -d+side*.176
                box('amberPaper',(center,y,z),(ww,.045,h))
                for j in range(9):
                    box('plumWood',(center+ww*(j/8-.5),y+side*.037,z),
                        (.068 if j%4 == 0 else .033,.067,h+.07))
                for k in (-.5,-.34,0,.34,.5):
                    box('lacquer',(center,y+side*.044,z+k*h),(ww+.092,.083,.057))
        with group(None,(s*(opening-.082),-d+.16,0)):
            _door_leaf(s,opening-.12,height-.105)
        # Scrolled haunch beneath the lintel.
        beam('plumWood',(s*opening,-d,height-.4),(s*(opening-.38),-d,height),.39,.14)
    box('plumWood',(0,-d,height+.089),(2*w,.52,.23))
    box('bronze',(0,-d-.259,height+.15),(2*w-.19,.05,.04))
    box('lacquer',(0,-d,top-.47),(2*w,.425,.26))
    if level < 4:
        # Narrow vent band in the shadow storey beneath each upper gallery.
        box('lacquer',(0,-d-.155,top-1.11),(2*w-.19,.108,.83))
        for j in range(1,33):
            box('plumWood',(w*(j/17-1),-d-.234,top-1.11),(.065,.108,.84))


def _point(t,r,z):
    """Interpolate along an octagon in units of one face, starting at SW jamb."""
    i = int(t)
    a = i*_STEP
    x,y = (2*(t-i)-1)*r*_S,-r*_C
    return x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z


def _slab(mat,r1,r2,z,thick,start=0,end=8):
    # No radial end caps between adjacent sectors. Each floor has a single skin.
    for i in range(start,end):
        corners = [(i,r2),(i+1,r2),(i+1,r1),(i,r1)]
        verts = [_point(t,r,h) for h in (z-thick,z) for t,r in corners]
        faces = [(4,5,6,7),(3,2,1,0),(0,1,5,4),(2,3,7,6)]
        if start or end!=8:
            faces.extend(((1,2,6,5),(3,0,4,7)))
        mesh(mat,verts,faces)


def _disk(mat,r,z,h):
    mesh(mat,[_point(i,r,k) for k in (z-h,z) for i in range(8)],
         [tuple(reversed(range(8))),tuple(range(8,16))]+
         [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)])


def deck(level,floor,r):
    edge = r+.78 if level else 29.66
    _slab('stone',_OUT,edge,floor,.49)
    _slab('darkWood',_IN+.009,_OUT-.009,floor,.33,0,1)
    _disk('darkWood',_IN,floor,.43)
    for radius in (_IN-.08,_OUT+.08):
        for i in range(1,8):
            beam('plumWood',_point(i,radius,floor+.99),_point(i+1,radius,floor+.99),.095,.105)
            beam('bronze',_point(i,radius,floor+.28),_point(i+1,radius,floor+.28),.062,.071)
            n = 4 if radius>3 else 2
            for j in range(n+(i==7)):
                x,y,_ = _point(i+j/n,radius,floor)
                box('lacquer',(x,y,floor+.491),(.091,.091,1.084),i*_STEP)
                if not j or j==n:
                    ball('gold',(x,y,floor+1.053),(.078,.078,.092),8,4)


def _stairs(z1,z2):
    # Seven facets to a flight, with the eighth reserved as a full-width landing.
    steps = 49
    riser = (z2-z1)/(steps+1)
    for j in range(steps):
        z = z1+(j+1)*riser
        corners = [(1+j/7, _OUT-.024),(1+(j+1)/7,_OUT-.024),
                   (1+(j+1)/7,_IN+.024),(1+j/7,_IN+.024)]
        verts = [_point(t,r,h) for h in (z-riser-.039,z) for t,r in corners]
        mesh('darkWood',verts,[(4,5,6,7),(3,2,1,0),(0,1,5,4),(2,3,7,6),(3,0,4,7)])
        beam('bronze',_point(1+j/7,_IN+.033,z-.01),_point(1+j/7,_OUT-.033,z-.01),.051,.042)
    for r in (_IN+.094,_OUT-.094):
        for i in range(7):
            a,b = z1+(z2-z1)*i/7,z1+(z2-z1)*(i+1)/7
            beam('plumWood',_point(i+1,r,a+.94),_point(i+2,r,b+.94),.099,.119)
            for f in (0,.5):
                x,y,z = _point(i+1+f,r,a+(b-a)*f)
                rod('bronze',(x,y,z-.089),(x,y,z+.987),.044,n=6)


def _lamp():
    ring('bronze',_O,[(.23,-.033),(.229,.075),(.164,.106),(.079,.162),(.051,.42),
                       (.114,.48),(.068,.557),(.055,1.048),(.253,1.161),(.267,1.22),(0,1.22)],12)
    for j in range(8):
        a = j*_STEP
        ball('gold',(.19*cos(a),.19*sin(a),1.19),(.079,.079,.154),6,4)
    ring('candle',_O,[(0,1.212),(.068,1.242),(.071,1.336),(.033,1.443),(0,1.532)],9)


def _altar():
    # A small gilt votive tower on a lotus pedestal under the central stairwell.
    ring('lacquer',_O,[(1.19,-.04),(1.19,.14),(.91,.21),(.83,.67),(1.08,.76),(1.08,.9),(0,.9)],8)
    for j in range(16):
        a = pi*j/8
        ball('gold',(.87*cos(a),.87*sin(a),.55),(.156,.156,.224),8,5)
    rod('bronze',(0,0,.874),(0,0,2.87),.37,.155,8)
    for i in range(5):
        r = .79-i*.089
        ring('gold',(0,0,1.19+.36*i),[(r*.5,-.07),(r,-.02),(r,.046),(r*.71,.105),(.139,.29)],8)
    ring('gold',(0,0,2.775),[(.171,0),(.24,.15),(.094,.245),(.072,.534),(0,.688)],12)
    for s in (-1,1):
        with instance('LeifengLotusLamp',(1.44*s,-.55,0)) as create:
            if create:
                _lamp()


def _foundations():
    # The old rammed octagon measured 38 m across the corners. Its outer
    # brick core was 26 m, the passages 2.2 m wide. Leave all eight doors open.
    rng = Random(977)
    _disk('soil',19,2.18,2.04)
    _disk('#9e704d',18.86,3.55,1.41)
    for i in range(8):
        with group(None,yaw=i*_STEP):
            box('stone',(0,-17.54,1.14),(14.53,.39,1.88))
            box('mistStone',(0,-17.58,2.049),(14.59,.43,.184))
            # Individually stepped broken arrises on the masonry, with a solid
            # recessed clay core. Projecting bricks sit clear of the mortar.
            for s in (-1,1):
                for depth in range(5):
                    y = 11.54-depth*.95
                    n = 8-depth
                    cut = .98+(.24 if i%2 else 0)
                    span = (y*.414-cut)/n
                    for j in range(n):
                        x = s*(cut+span*(j+.5))
                        courses = int(9+4*sin(i*1.7+depth*.47+j*.53)+j*.59+rng.randrange(3))
                        box('#83593d',(x,-y,3.499+.114*courses),(span*.991,.926,.228*courses))
                        for k in range(courses):
                            if depth in (0,4) or not j or k==courses-1:
                                mat = rng.choice(('#b58c64','#967250','#bb9263','#93684d','#b1835c'))
                                box(mat,(x,-y+rng.uniform(-.023,.023),3.634+.228*k),
                                    (span-.013,.948,.211),rng.uniform(-.048,.048))
            if i%2==0:
                for s in (-1,1):
                    for j in range(6):
                        h = rng.uniform(1.18,2.83)
                        box('#9d7151',(s*(1.33+.64*j),-3.75,3.49+h/2),(.63,3.13,h))
            for j in range(33):
                x = rng.choice((-1,1))*rng.uniform(1.43,4.92)
                box('#ab8966',(x,-rng.uniform(12.18,14.28),3.61),(.48,.251,.185),rng.uniform(-pi,pi))
            # Suspended timber frame over the remains, clear of the broken walls.
            rod('plumWood',(-8.4,-20.28,.21),(-8.4,-20.28,9.34),.352,n=12)
            beam('lacquer',(-8.4,-20.28,8.82),(8.4,-20.28,8.82),.51,.86)
            beam('plumWood',(0,-26.38,8.89),(0,-4.1,8.89),.42,.72)
            for x in (-1.91,1.91):
                with instance('LeifengLotusLamp',(x,-14.51,3.55),scale=1.24) as create:
                    if create:
                        _lamp()
    box('darkStone',(0,0,3.72),(2.04,2.04,.44))
    box('bronze',(0,0,4.155),(1.15,1.15,.48))
    box('gold',(0,0,4.401),(1.227,1.227,.124))
    # Stone access up from the rear portal to the original brick pavement.
    for i in range(19):
        h = .24+(i+1)*3.31/19
        box('stone',(0,23.276-i*.316,(h+.18)/2),(3.03,.315,h-.18))


def _relief(index,width,height,pixels):
    """Sample the exhibition detail into a carved, gilded bas-relief, facing +Y."""
    # Rows are measured from the top of the atlas; the first contains two
    # panoramas of the White Snake story, one above the other.
    lo,hi = (0,1) if index<10 else ((0,.475) if index==10 else (.525,1))
    tile = index if index<10 else 0
    u = np.linspace(.005,.995,89)
    v = np.linspace(1-(tile+hi-.01)/10,1-(tile+lo+.01)/10,29)
    sample = pixels[np.ix_((v*(pixels.shape[0]-1)).astype(int),(u*(pixels.shape[1]-1)).astype(int))]
    depth = .041*sample[:,:,1]+.017*sample[:,:,0]
    vertices = [(width*(.5-a),.064+float(depth[j,i]),height*(j/28-.5))
                for j in range(29) for i,a in enumerate(u)]
    faces = [(k,k+1,k+90,k+89) for j in range(28) for k in range(89*j,89*j+88)]
    uv = [(a,b) for b in v for a in u]
    mapped_mesh('plate:leifeng_reliefs',vertices,faces,[uv[k] for f in faces for k in f])
    box('lacquer',_O,(width+.19,.093,height+.19))
    for s in (-1,1):
        box('plumWood',(s*(width/2+.051),.042,0),(.138,.182,height+.232))
        box('bronze',(s*(width/2+.011),.114,0),(.063,.086,height+.056))
        box('plumWood',(0,.049,s*(height/2+.06)),(width+.139,.161,.135))
        box('gold',(0,.101,s*(height/2+.009)),(width+.042,.064,.052))


def _gallery(index,radius,base,ceiling,pixels):
    w,d = radius*_S,radius*_C
    # A hidden gallery for the White Snake cycle; then Wuyue construction,
    # poetic inscriptions, lake panoramas and the life of the Buddha.
    scenes = ((10,11),(11,10),(1,2),(3,4),(5,6,7),(8,9))[index]
    height = (1.39,1.29,1.97,1.51,1.71,1.12)[index]
    width = min((6.28,6.08,5.29,5.07,4.87,4.38)[index],2*w-.76)
    h = (4.99,1.96,4.09,3.87,3.89,3.435)[index]
    for i in range(8):
        with group(None,(0,0,base),i*_STEP):
            plate = scenes[i%len(scenes)]
            with instance(f'LeifengCarving{index}_{plate}',(0,-d+.226,h)) as create:
                if create:
                    _relief(plate,width,height,pixels)
            with instance(f'LeifengBeams{index}',_O) as create:
                if create:
                    upper = ceiling-base
                    x,y = -w+.247,-d+.526
                    rod('plumWood',(x,y,-.039),(x,y,upper+.067),.213,.187,12)
                    for z in (.189,upper-.69):
                        ring('bronze',(x,y,z),[(.202,-.109),(.263,-.081),(.266,.071),(.191,.127)],12)
                    box('lacquer',(0,y,upper-.187),(2*w-.35,.347,.395))
                    box('gold',(0,y+.191,upper-.223),(2*w-.508,.061,.063))
                    for s in (-1,1):
                        beam('plumWood',(s*(w-.294),y,upper-.817),
                             (s*(w-1.065),y,upper-.248),.165,.205)
                    if index!=5:
                        # Radial floor joists stop at the stair opening.
                        for j in (-1,0,1):
                            beam('plumWood',(j*(w-.56),y,upper-.133),
                                 (j*1.37,-4.104,upper-.133),.176,.255)
                    if index==1:
                        for j in range(13):
                            box('plumWood',((j-6)*w/7,-d+.174,upper-.905),(.097,.192,1.14))
                    else:
                        for s in (-1,1):
                            with group(None,(s*(w-.81),-d+.683,0),scale=.79):
                                _lamp()


def _vault_face(extra):
    """A sloping octagonal coffer with staggered rows of miniature shrine niches."""
    lower,upper = 6.94,1.64
    rise = 3.6
    run = (lower-upper)*_C
    length = (run*run+rise*rise)**.5

    def pos(x,t,h):
        return (x,-lower*_C+run*t+h*rise/length,rise*t-h*run/length)

    mesh('#d58a2a',[pos(s*r*_S,t,0) for t,r in ((0,lower),(1,upper)) for s in (-1,1)],
         [(0,2,3,1)])
    beam('gold',pos(-lower*_S,0,.024),pos(-upper*_S,1,.024),.052,.064)
    # 20 staggered rows summing to 250 per facet, plus one niche on each
    # of the two axial faces: 2,002 in all, as on the 2002 reconstruction.
    for row in range(20):
        t = (row+.5)/20
        count = 21-round(row*17/19)+(1 if extra and not row else 0)
        span = ((1-t)*lower+t*upper)*_S-.087
        half = min(.109,.87*span/count)
        for j in range(count):
            x = span*((2*j+1)/count-1)
            def relief(mat,outline,depth):
                verts = [pos(x+a*half,t+b*.021,depth) for a,b in outline]
                mesh(mat,verts,[tuple(reversed(range(len(verts))))])
            # Flared shoulders, recessed dark seat, three projected parasols.
            arch = ((-1,-1),(1,-1),(1,.55),(.71,.89),(0,1),(-.71,.89),(-1,.55))
            relief('gold',arch,.021)
            relief('#8d471c',[(a*.79,b*.841) for a,b in arch],.042)
            relief('#ffbf4b',((-.45,-.69),(.45,-.69),(.39,-.22),(.56,-.22),(.26,.044),
                               (.46,.044),(.19,.293),(.341,.293),(0,.691),(-.341,.293),
                               (-.19,.293),(-.46,.044),(-.26,.044),(-.56,-.22),(-.39,-.22)),.062)
            # A folded gilt roof casts a shadow on the miniature tower.
            mesh('gold',[pos(x+a*half,t+b*.021,h) for a,b,h in
                         ((-.61,-.18,.075),(.61,-.18,.075),(0,.082,.126),(0,-.31,.084))],
                 [(0,2,1),(0,1,3)])


def _lotus():
    # The central boss has sixteen ribbed, pointed petals, sixteen bead seats,
    # concentric seed pearls and a continuous wave of cloud scrolls.
    _disk('bronze',1.69,.121,.19)
    ring('gold',_O,[(0,-.197),(.392,-.18),(.458,-.182),(.482,-.226),(.51,-.18),(.51,-.063)],48)
    for radius,n in ((.124,5),(.244,11),(.361,17)):
        for i in range(n):
            a = tau*i/n
            ball('amberPaper',(radius*cos(a),radius*sin(a),-.194),(.038,.038,.041),7,4)
    for i in range(16):
        with group(None,yaw=i*pi/8):
            ball('gold',(0,-.601,-.14),(.119,.119,.136),12,6)
            ring('amberPaper',(0,-.601,-.214),[(.108,0),(.11,-.015),(.085,-.023)],12)
            outline = ((.689,.051),(.86,.115),(1.08,.179),(1.219,.172),(1.304,.079),(1.395,.003))
            verts = [(s*w,-r,-.137-.144*(1-s*s)) for r,w in outline for s in (-1,-.56,0,.56,1)]
            mesh('gold',verts,[(i,i+1,i+6,i+5) for j in range(5) for i in range(j*5,j*5+4)],True)
            for s in (-1,1):
                path('amberPaper',[(s*w,-r,-.155) for r,w in outline],.017,6)
                path('gold',[(s*w*.63,-r,-.241) for r,w in outline],.023,6)
                path('gold',[(s*(.151+.108*cos(t)*r),-1.478+.097*sin(t)*r,-.116)
                             for t,r in ((0,1),(.84,1),(1.72,1),(2.6,1),(3.56,.84),
                                         (4.49,.68),(5.42,.51),(6.47,.38),(7.4,.25))],.019,5)
    for r in (.487,1.607):
        ring('amberPaper',_O,[(r+.017,-.087),(r+.019,-.128),(r-.012,-.143),(r-.017,-.096)],64)


def _cupola():
    for i in range(8):
        axial = i in (0,4)
        with instance('LeifengVaultAxial' if axial else 'LeifengVault',_O,i*_STEP) as create:
            if create:
                _vault_face(axial)
    with group(None,(0,0,3.6)):
        _lotus()


def interior(tiers):
    _foundations()
    with group(None,(0,0,9.7)):
        _altar()
    levels = [(z,r-(1.68 if i else 3.3)) for i,(z,r,*_) in enumerate(tiers)]
    levels.insert(1,(17.34,levels[0][1]))
    deck(1,17.34,levels[1][1]-.79)
    image = bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'textures/plates/leifeng_reliefs.png'),
                                 check_existing=True)
    pixels = np.empty(len(image.pixels),dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(image.size[1],image.size[0],4)
    for i,(z,r) in enumerate(levels):
        if i+1<len(levels):
            above = levels[i+1][0]
            _stairs(z,above)
            ceiling = above-.49
        else:
            ceiling = 50.55
        _gallery(i,r,z,ceiling,pixels)
    with group(None,(0,0,50.55)):
        _cupola()
