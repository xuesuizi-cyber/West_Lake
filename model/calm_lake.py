"""Pinghu Qiuyue, on the edge of Gushan. Dimensions in metres, Z up.

Photographic plates (cropped, rectified and colour balanced):
  moon_north, moon_south: 钉钉, CC BY-SA 4.0
  https://commons.wikimedia.org/wiki/File:Autumn_Moon_Over_the_Calm_Lake.jpg
  moon_stele, moon_cap: Nekitarc © CrB. @CrB_Nekit, CC BY-SA 4.0
  https://commons.wikimedia.org/wiki/File:平湖秋月御碑亭.JPG
  https://creativecommons.org/licenses/by-sa/4.0/
  moon_name, moon_west, moon_east: 空之境界, CC BY 3.0
  https://commons.wikimedia.org/wiki/File:平湖秋月_-_panoramio_(1).jpg
  https://creativecommons.org/licenses/by/3.0/
  moon_plum, moon_bamboo, moon_rider: The Metropolitan Museum of Art,
  Open Access, public domain, collection/search/73161, 44620, 40003.
"""
from math import cos, pi, sin, tau
from random import Random

from flora import _whip, tree
from geo import ball, beam, box, copy_mesh, crown, group, instance, mapped_mesh, mesh, path, ring, rod
from life import person, sculler
from waters import _bank


# The front of the library looks out across the water, oblique to the bank.
_YAW = -.31
_DECK = 1.08
_WOOD = 'lacquer'
_TRIM = 'plumWood'
_IRON = '#39403e'
_BOTH = (-1, 1)


def _world(x, y, z):
    return x*cos(_YAW)-y*sin(_YAW), y*cos(_YAW)+x*sin(_YAW), z


def _shot(eye, target, lens):
    return _world(*eye), _world(*target), lens


def _print(name, x, y, z, w, h, left=0, right=1):
    mapped_mesh('plate:moon_'+name,
                [(x+w*u, y, z+h*v) for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],
                [(0,1,2,3)], [(left,0),(right,0),(right,1),(left,1)])


def _panel(mat, rows, reverse=False):
    n = len(rows[0])
    faces = [(i,i+1,i+n+1,i+n) for j in range(len(rows)-1) for i in range(j*n,(j+1)*n-1)]
    if reverse:
        faces = [f[::-1] for f in faces]
    mesh(mat, [p for row in rows for p in row], faces, True)


def _column(x, y, h, r):
    ring('mistStone', (x,y,0), [(r*1.37,0),(r*1.42,.046),(r*1.35,.142),
                               (r*1.13,.188),(r*1.18,.227),(r,.247)], 16)
    rod(_WOOD,(x,y,.227),(x,y,h),r,.93*r,18)
    for z in (.247,h-.21):
        rod('patina',(x,y,z),(x,y,z+.045),r*1.038,n=16)


def _bracket(x, y, z, yaw):
    with instance('YushuCorbel',(x,y,z),yaw) as new:
        if not new:
            return
        for i,(width,reach) in enumerate(((.27,.35),(.43,.54),(.59,.78),(.89,.94))):
            h = .116*i
            box(_WOOD,(0,.10-.5*reach,h),(width,reach,.104))
            box(_TRIM,(0,.09-reach,h),(.18,.07,.127))
        for s in _BOTH:
            path(_TRIM,[(s*.13,-.08,-.24),(s*.13,-.12,-.13),(s*.13,-.33,.066),
                        (s*.13,-.51,.103),(s*.13,-.54,.165)],.056,7)
        beam(_WOOD,(0,.12,.18),(0,-1.12,.52),.154,.107)


def _roof(w, d, z, rise, curl, cut, gable=False):
    """Swept lower hip, two straight gable ends and a pierced tile crest.

    cut is the plan run of the diagonal ridge. A skirt stops at that line;
    on the library the two long slopes continue past it to the main ridge.
    """
    def fall(r):
        u = r/d
        return z+rise*(.41*u+.59*u*u)

    for corner in range(4):
        side = corner % 2
        half, depth = (d,w) if side else (w,d)
        reach = d if gable and not side else cut
        rows = [cut*i/6 for i in range(7)]
        if reach > cut:
            rows.extend(cut+(d-cut)*i/5 for i in range(1,6))

        def point(u, t, dz=0):
            x = u*(half-min(cut,t))
            uplift = curl*max(0,1-t/cut)**2*max(0,1-(half-t-abs(x))/min(half,2.6))**2.8
            return x, t-depth, fall(t)+uplift+dz

        with group(None,yaw=corner*pi/2):
            n = round(half/.108)
            grid = [i/n for i in range(-n,n+1)]
            for mat,delta in (('slate',0),(_WOOD,-.131)):
                _panel(mat,[[point(u,t,delta) for u in grid] for t in rows],delta<0)
            _panel(_TRIM,[[point(u,0,h) for u in grid] for h in (-.14,0)])
            for k,u in enumerate(grid):
                # Cover tiles converge into the hip rather than crossing it.
                path('slate',[point(u,t,.014) for t in rows],.053,7)
                front = point(u,0,.012)
                rod('darkStone',front,point(u,-.055,.014),.069,.066,10)
                rod('slate',point(u,-.057,.014),point(u,-.068,.014),.045,n=8)
                if k%2 == 0:
                    path(_WOOD,[point(u,t,-.16) for t in rows],.055,6)
            for dz,mat,radius in ((-.145,_TRIM,.065),(-.075,_WOOD,.064)):
                path(mat,[point(u,0,dz) for u in grid],radius,7)
            # One corner per face. The edges share exactly the same swept line.
            ridge = [point(1,t,.107) for t in rows[:7]]
            path('slate',ridge,.118,9)
            path('mistStone',[(x,y,h+.09) for x,y,h in ridge],.033,7)
            a,b,c = ridge[0]
            path('slate',[(a,b,c),(a+.10,b-.10,c+.122),(a+.21,b-.21,c+.34),
                          (a+.32,b-.32,c+.409)],[.118,.092,.043,.012],8)
            if side and gable:
                run = d-cut
                end = cut-w
                for s in _BOTH:
                    pts = [(s*run*(1-i/8),end,fall(cut+run*i/8)) for i in range(9)]
                    _panel('plaster',[[(x,y,h) for x,y,h in pts],
                                      [(x,y,fall(cut)-.11) for x,y,h in pts]],s<0)
                    path(_WOOD,[(x,y-.065,h-.085) for x,y,h in pts],.094,8)
                    path('slate',[(x,y-.071,h+.052) for x,y,h in pts],.083,8)
                box(_WOOD,(0,end-.033,fall(cut)),(2*run+.18,.18,.17))
                box(_WOOD,(0,end-.035,(fall(d)+fall(cut))/2),(.16,.16,fall(d)-fall(cut)))
    if not gable:
        return
    top = fall(d)
    span = w-cut
    for h,r in ((.04,.134),(.47,.076)):
        rod('slate',(-span-.14,0,top+h),(span+.14,0,top+h),r,n=10)
    for i in range(5):
        a = span*(2*i/5-1)
        width = span*.4
        box('slate',(a,0,top+.24),(.093,.18,.44))
        if not i%2:
            box('mistStone',(a+.5*width,0,top+.26),(width-.08,.105,.30))
        else:
            for j in range(6):
                u = a+width*j/6
                for s in _BOTH:
                    beam('slate',(u,0,top+.25+s*.17),(u+width/6,0,top+.25-s*.17),.044)
    box('slate',(span,0,top+.24),(.093,.18,.44))


def _leaf(x, y, yaw, upper=False):
    # Glazed folding leaves with clipped-corner lights and a raised lower field.
    with instance('YushuClerestory' if upper else 'YushuDoor',(x,y,0),yaw) as new:
        if not new:
            return
        h = 1.94 if upper else 2.94
        foot = .07 if upper else .91
        for s in _BOTH:
            box(_TRIM,(s*.282,0,h*.5),(.058,.091,h))
        if not upper:
            box(_WOOD,(0,0,.46),(.514,.054,.92))
            for s in _BOTH:
                box(_TRIM,(0,s*.036,.435),(.403,.031,.707))
                box(_WOOD,(0,s*.055,.435),(.335,.021,.632))
            rod('bronze',(.214,-.075,.82),(.214,.075,.82),.028,n=8)
        height = (h-foot)/3
        box('window',(0,0,(h+foot)*.5),(.524,.018,h-foot))
        for k in range(4):
            box(_TRIM,(0,0,foot+k*height),(.536,.08,.058))
        for k in range(3):
            z = foot+(k+.5)*height
            for s in _BOTH:
                box(_WOOD,(s*.136,0,z),(.023,.043,height-.198))
                for t in _BOTH:
                    v = z+t*(.5*height-.123)
                    for q in _BOTH:
                        a = (s*.136,0,v+.083*q)
                        beam(_WOOD,a,(s*.222,0,v),.021,.039)
                        beam(_WOOD,a,(s*.05,0,v),.021,.039)
                    box(_WOOD,(0,0,v),(.112,.041,.019))
                    box(_WOOD,(s*.24,0,v),(.05,.041,.019))


def _globe(size):
    # One paper gore per pair of split-bamboo ribs. The skin bows a few mm
    # between them; each gore takes the full paper texture, foot to crown.
    ribs, steps = 14, 4
    n = ribs*steps
    profile = []
    for k in range(21):
        a = .204+(pi-.408)*k/20
        profile.append((.451*size*sin(a)**.91, -.5*size*cos(a)/cos(.204)))
    arc = []
    for j in range(n):
        swell = 1+.016*sin(pi*(j%steps)/steps)
        arc.append((swell*cos(tau*j/n), swell*sin(tau*j/n)))
    verts = [(r*u,r*v,z) for r,z in profile for u,v in arc]
    faces, uv = [], []
    for k, (_,z) in enumerate(profile[:-1]):
        bottom, top = .5+z/size, .5+profile[k+1][1]/size
        for j in range(n):
            p, q = k*n+j, k*n+(j+1)%n
            faces.append((p,q,q+n,p+n))
            u = (j%steps)/steps
            uv.extend(((u,bottom),(u+1/steps,bottom),(u+1/steps,top),(u,top)))
    mapped_mesh('moonPaper',verts,faces,uv)
    for j in range(0,n,steps):
        path('#ba8d51',verts[j::n],.0032,5)
    for s in _BOTH:
        rod('bronze',(0,0,s*.495*size),(0,0,s*.509*size),.124*size,n=28)
        rod('wood',(0,0,s*.509*size),(0,0,s*.516*size),.102*size,n=28)
    ball('bronze',(0,0,.516*size),(.014,.014,.016),10,6)


def _ceiling_lamp(x, y, z):
    with instance('LibraryPendant',(x,y,z)) as new:
        if not new:
            return
        rod(_WOOD,(0,0,-.36),(0,0,0),.012,n=6)
        ring('amberPaper',(0,0,-.9),[(0,0),(.205,.029),(.225,.09),(.225,.492),(.188,.531),(0,.55)],8)
        for i in range(8):
            a = i*pi/4
            rod(_WOOD,(.226*cos(a),.226*sin(a),-.84),(.226*cos(a),.226*sin(a),-.4),.008,n=5)
        for h in (-.875,-.381):
            rod('bronze',(0,0,h-.023),(0,0,h+.023),.232,n=8)


def _chair(x,y,yaw):
    with instance('MoonHorseshoe',(x,y,0),yaw) as new:
        if not new:
            return
        for s in _BOTH:
            for t in _BOTH:
                beam(_WOOD,(s*.263,t*.225,0),(s*.225,t*.193,.456),.044)
            beam(_TRIM,(s*.25,-.211,.215),(s*.25,.211,.215),.028)
            beam(_WOOD,(s*.215,.188,.47),(s*.235,.205,.835),.035)
            beam(_WOOD,(s*.205,-.153,.47),(s*.281,-.133,.703),.028)
        box(_WOOD,(0,0,.451),(.553,.486,.067))
        box('#99734a',(0,0,.49),(.472,.42,.016))
        beam(_TRIM,(0,.188,.485),(0,.27,.934),.143,.052)
        path(_TRIM,[(.308*sin(i*.15),.265*cos(i*.15),.808+.147*cos(i*.15)) for i in range(-15,16)],.031,8)


def _table(x, y, width, depth):
    with group(None,(x,y,0)):
        box(_TRIM,(0,0,.809),(width,depth,.072))
        box(_WOOD,(0,0,.753),(width-.043,depth-.048,.05))
        for s in _BOTH:
            box(_TRIM,(0,s*(depth*.5-.081),.699),(width-.18,.048,.076))
            u = s*(width*.5-.104)
            for t in _BOTH:
                box(_WOOD,(u,t*(depth*.5-.086),.373),(.077,.083,.746))
            box(_TRIM,(u,0,.253),(.053,depth-.16,.056))


def _tea(x,y):
    with instance('QiuyueTea',(x,y,.845)) as new:
        if not new:
            return
        box(_WOOD,(0,0,.022),(.645,.36,.044))
        for i in range(12):
            box('wood',(i*.05-.275,0,.048),(.031,.325,.009))
        glaze = '#94b4a2'
        for u in (-.21,-.08,.05):
            ring(glaze,(u,-.068,.052),[(0,0),(.032,0),(.032,.011),(.052,.04),(.055,.065),(.049,.065),(.046,.054),(0,.054)],14)
            rod('#a07031',(u,-.068,.105),(u,-.068,.108),.046,n=14)
        with group(None,(.141,.044,.052)):
            ring(glaze,(0,0,0),[(0,0),(.069,0),(.094,.042),(.101,.096),(.071,.133),(.075,.148),(.024,.165),(.022,.184),(0,.19)],18)
            path(glaze,[(-.07,0,.05),(-.121,0,.073),(-.153,0,.128),(-.178,0,.14)],[.036,.024,.015,.016],8)
            path(glaze,[(.07+.078*sin(i*pi/9),0,.088+.049*cos(i*pi/9)) for i in range(10)],.012,7)


def _interior():
    # A clear line from the open central leaves to the scholar's writing desk.
    for s in _BOTH:
        _table(3.38*s,-1.5,1.58,.846)
        _tea(3.38*s,-1.5)
        for t in _BOTH:
            _chair(3.38*s+t*1.132,-1.47,-t*pi/2)
        _ceiling_lamp(3.38*s,-1.5,3.28)
        _ceiling_lamp(s*1.44,1.16,3.28)
    _table(0,1.88,3.04,.895)
    _chair(.15,2.64,0)
    box('paper',(-.087,1.89,.849),(1.343,.532,.008))
    for s in _BOTH:
        u = -.087+s*.66
        rod('paper',(u,1.615,.893),(u,2.16,.893),.046,n=18)
        rod(_WOOD,(u,1.578,.893),(u,2.202,.893),.017,n=10)
    with group(None,(1.13,2,.846)):
        ring('patina',(0,0,0),[(0,0),(.087,0),(.086,.188),(.091,.20),(.074,.20),(.073,.098),(0,.098)],16)
        for j in range(6):
            u,v = .107*cos(j*2.4),.098*sin(j*2.4)
            rod('wood',(0,0,.108),(u,v,.37+.015*j),.008,n=6)
            rod('black',(u,v,.37+.015*j),(1.13*u,1.13*v,.421+.015*j),.011,.001,n=7)
    box(_IRON,(.865,1.79,.87),(.145,.239,.05),.18)
    # The landscape is framed over low cabinets, as in the entrance photograph.
    for s in _BOTH:
        box(_WOOD,(s*3.79,3.09,.49),(2.39,.622,.98))
        box(_TRIM,(s*3.79,3.09,.998),(2.48,.683,.069))
        for i in range(4):
            x = 3.79*s+(i-1.5)*.58
            box(_TRIM,(x,2.763,.494),(.553,.047,.816))
            box('darkWood',(x,2.729,.494),(.477,.028,.715))
            ball('bronze',(x-(-1)**i*.197,2.7,.643),(.023,.026,.023),8,5)
        for j in range(3):
            ring(('#809893','paper','patina')[j],(s*(3.22+j*.49),3.09,1.033),
                 [(0,0),(.102,0),(.178,.18),(.143,.294),(.066,.344),(.061,.488-j*.063),
                  (.079,.514-j*.063),(.063,.515-j*.063),(.051,.456-j*.063)],16)
    box(_WOOD,(0,3.48,1.87),(2.95,.082,2.22))
    box('#bba378',(0,3.424,1.87),(2.824,.04,2.115))
    _print('rider',0,3.399,1.87,2.56,1.91)
    _print('plum',-3.71,3.409,2.045,.548,1.821)
    for z in (1.126,2.965):
        rod(_WOOD,(-4.04,3.411,z),(-3.38,3.411,z),.021,n=10)
    for k in range(4):
        x = 3.78+(k-1.5)*.535
        box(_WOOD,(x,3.49,2.03),(.532,.055,1.862))
        _print('bamboo',x,3.457,2.03,.524,1.836,k/4,(k+1)/4)


def _library():
    # Floorboards run across a recessed bed, never over another finish at grade.
    for i in range(36):
        box('darkWood',(0,-3.5+i*.2,.092),(11.16,.197,.184))
    for i in range(3):
        box('mistStone',(0,-3.95-i*.7,.092),(11.16,.696,.184))
    box('mistStone',(0,-5.89,.052),(4.04,.417,.104))
    with group(None,(0,0,.184)):
        # Upper room is a tall clerestory over an open reading hall.
        for s in _BOTH:
            box('plaster',(s*5.566,0,2.762),(.171,7.238,5.524))
            for y in (-3.56,0,3.56):
                _column(s*5.461,y,5.65,.167)
            for z in (.17,3.22,5.36):
                box(_WOOD,(s*5.56,0,z),(.304,7.32,.19))
        box('plaster',(0,3.596,2.762),(10.998,.151,5.524))
        for x in (-5.58,-1.86,1.86,5.58):
            _column(x,-5.38,3.129,.15)
            _bracket(x,-5.38,2.706,0)
            for y in (-3.6,3.6):
                _column(x,y,5.647,.177)
                _bracket(x,y,5.026,0 if y<0 else pi)
            box(_WOOD,(x,0,5.351),(.209,8.54,.235))
            box(_WOOD,(x,-.93,3.127),(.217,9.471,.232))
        for side in _BOTH:
            for z in (3.102,3.449,5.321):
                box(_WOOD,(0,side*3.6,z),(11.35,.263,.287))
            box(_WOOD,(0,side*5.374,3.065),(11.96,.239,.228))
            box('plaster',(side*5.568,0,5.628),(.171,7.2,.289))
            box(_WOOD,(0,side*3.6,5.562),(11.34,.247,.267))
            box(_WOOD,(side*5.57,0,5.605),(.278,7.417,.183))
        for x in (-3.59,0,3.59):
            _ceiling_lamp(x,-4.392,3.18)
        for x in (-5.58,-1.86,1.86,5.58):
            _column(x,5.38,3.122,.15)
            _bracket(x,5.38,2.704,pi)
        for i in range(18):
            x = (i-8.5)*.62
            if abs(x)>1.8:
                _leaf(x,-3.593,0)
            with group(None,(0,0,3.484)):
                _leaf(x,-3.593,0,True)
        for s in _BOTH:
            for k in range(3):
                _leaf(s*(1.635-k*.112),-3.284,pi/2)
            box(_WOOD,(s*1.86,-5.537,1.563),(.231,.048,2.45))
            _print('west' if s<0 else 'east',s*1.86,-5.565,1.563,.227,2.41)
        box(_WOOD,(0,-3.759,4.46),(2.865,.152,.82))
        _print('name',0,-3.84,4.46,2.689,.697)
        for z in (4.084,4.832):
            box(_TRIM,(0,-3.848,z),(2.881,.064,.053))
        for y in (-2.64,-1.32,0,1.32,2.64):
            t = 1-abs(y)/4.79
            h = 5.581+1.864*(.41*t+.59*t*t)-.274
            box(_WOOD,(0,y,h),(9.36,.19,.221))
            for s in _BOTH:
                box(_WOOD,(s*1.86,y,(h+5.351)*.5),(.148,.15,h-5.351))
        for y in (-1.5,1.16):
            box(_WOOD,(0,y,3.256),(11.144,.125,.145))
        _interior()
        _roof(7.708,5.696,3.304,.876,.47,2.104)
        _roof(6.767,4.79,5.581,1.864,.816,2.018,True)


def _tablet():
    # Kangxi stone, seal, margins of smaller writing, and carved cloud capital.
    box('darkStone',(0,0,.056),(1.34,.734,.112))
    box('mistStone',(0,0,.149),(1.155,.641,.084))
    box('stone',(0,0,1.151),(.961,.476,1.921))
    _print('stele',0,-.241,1.151,.955,1.915)
    box('stone',(0,0,2.499),(1.067,.537,.775))
    _print('cap',0,-.271,2.499,1.062,.77)
    for i in range(4):
        with group(None,yaw=i*pi/2):
            x, y = (.825,.758) if i%2 else (.758,.825)
            box(_TRIM,(0,-y,.531),(2*x,.052,.054))
            box(_WOOD,(0,-y,.128),(2*x,.053,.065))
            for j in range(5):
                u = x*(j*.4-1)
                h = .613 if not j else .52
                box(_WOOD,(u,-y,h/2),(.048,.051,h))
            box(_WOOD,(0,-1.781,2.905),(3.984,.21,.255))
            box(_TRIM,(0,-1.781,3.344),(4.26,.19,.151))
            _column(-1.781,-1.781,3.321,.134)
            for x in (-1.781,-.716,.716,1.781):
                _bracket(x,-1.781,2.93,0)
    for s in _BOTH:
        box(_WOOD,(s*1.781,-1.91,1.519),(.235,.06,2.21))
        _print('north' if s<0 else 'south',s*1.781,-1.943,1.519,.231,2.202)
    _roof(3.117,3.117,3.592,1.04,.938,3.055)
    ring('slate',(0,0,4.59),[(.222,0),(.216,.114),(.135,.166),(.12,.275),
                            (.162,.336),(.141,.404),(.042,.473),(0,.484)],16)


def _fret():
    # Interlocking double coins cut through the apron below the parapet rail.
    for z in (.082,.526,.831):
        box('darkStone',(.9,0,z),(1.81,.135,.094))
    for x in (.45,1.35):
        box('darkStone',(x,0,.678),(.083,.099,.241))
        for s in _BOTH:
            beam('darkStone',(x,0,.659),(x+s*.177,0,.799),.055)
            for h in (.217,.393):
                box('darkStone',(x+s*.123,0,h),(.371,.081,.048))
            for dx in (.061,.299):
                box('darkStone',(x+s*dx,0,.305),(.046,.085,.177))
            box('darkStone',(x+s*.377,0,.305),(.153,.084,.05))
            box('darkStone',(x+s*.151,0,.441),(.047,.086,.106))
            box('darkStone',(x+s*.151,0,.168),(.047,.086,.106))


def _balustrade(x, y, yaw, bays, lamps=()):
    with group(None,(x,y,_DECK),yaw):
        for j in range(bays+1):
            u = j*1.8
            if j<bays:
                with instance('QiuyueCoins',(u,0,0)) as new:
                    if new:
                        _fret()
            with instance('QiuyuePost',(u,0,0)) as new:
                if new:
                    box('darkStone',(0,0,.465),(.16,.16,.93))
                    box('darkStone',(0,0,.09),(.215,.214,.18))
                    box('darkStone',(0,0,.907),(.203,.203,.067))
                    box('darkStone',(0,0,1.053),(.223,.223,.188))
                    for i in range(4):
                        with group(None,yaw=i*pi/2):
                            rod('stone',(0,-.11,1.052),(0,-.119,1.052),.079,n=8)
                            rod('darkStone',(0,-.118,1.052),(0,-.125,1.052),.062,n=8)
            if j in lamps:
                ring('patina',(u,0,1.14),[(.097,0),(.112,.064),(.078,.123),(.062,1.17),
                                          (.083,1.204),(.078,1.253),(.115,1.299)],14)
                ball('amberPaper',(u,0,2.56),(.148,.148,.154),16,10)


def _paving(x, y, nx, ny):
    # Setts, narrow bedding joints, dark splash course and projecting coping.
    w,d = nx*.9,ny*.6
    box('wetStone',(x+w*.5,y+d*.5,.238),(w-.07,d-.07,1.276))
    for i in range(nx):
        for j in range(ny):
            with instance('QiuyueSetts',(x+.45+i*.9,y+.3+j*.6,.975),pi*((i+j)%2)) as new:
                if new:
                    box('pathStone',(0,0,0),(.895,.595,.21))
        for k in range(2):
            box('stone',(x+.45+.9*i,y+.176,.261+k*.411),(.893,.383,.397))


def _pier():
    # A narrow causeway with recessed lights under the outer coping.
    with group(None,(4.64,4.56,0)):
        for j in range(12):
            u = (j+.5)*1.8
            with instance('QiuyueJetty',(u,0,0)) as new:
                if new:
                    for s in _BOTH:
                        box('darkStone',(0,s*.835,.259),(.385,.374,1.13))
                        box('stone',(0,s*.986,.861),(1.798,.248,.235))
                        box('amberPaper',(0,s*1.119,.871),(1.746,.025,.032))
                    for i in range(3):
                        box('pathStone',((i-1)*.6,0,1.017),(.595,2.341,.126))
            if j%3==0:
                for s in _BOTH:
                    box('patina',(u,s*.976,1.32),(.195,.195,.48))
                    box('amberPaper',(u,s*.976,1.597),(.164,.164,.169))
                    box('patina',(u,s*.976,1.71),(.256,.256,.065))
        with group(None,(21.6,-2.4,0)):
            _paving(0,0,5,8)
            _balustrade(4.27,.6,pi/2,2,(0,2))
        person(17.49,-.21,_DECK,'scholar',.286)
        person(22.725,-1.5,_DECK,'guest',.638)


def _terrace_trees():
    # Two pruned crowns just inside the rail. Leave the entrance axis open.
    rng = Random(793)
    for x,y,yaw,scale in ((-10.41,2.44,.02,1.0),(3.574,2.56,1.398,.913)):
        with group(None,(x,y,_DECK),yaw,scale):
            box('soil',(0,0,.054),(1.323,1.327,.108))
            for i in range(4):
                with group(None,yaw=i*pi/2):
                    box('darkStone',(0,-.716,.074),(1.537,.097,.148))
            path('bark',[(0,0,.06),(-.155,0,.68),(-.258,.034,2.435),
                         (-.091,.065,3.249),(-.168,.112,4.143)],[.307,.229,.176,.134,.078],10)
            for j in range(6):
                a = j*2.4
                u,v = cos(a),sin(a)
                z = 2.314+j*.245
                tip = (1.362*u,.97*v,z+.891)
                path('bark',[(-.186,.057,z),(.534*u,.422*v,z+.446),(.936*u,.717*v,z+.475),tip],
                     [.12,.077,.056,.029],7)
                for side in _BOTH:
                    end = (tip[0]-.602*v*side,tip[1]+.487*u*side,tip[2]+rng.uniform(.215,.824))
                    rod('bark',tip,end,.038,.009,6)
                    crown('leafDark' if j%2 else 'leaf',end,rng.uniform(.679,.926),.688,a)


def _garden():
    rng = Random(1699)
    _bank(rng,-23,32,30,24,1.007,('pine','maple'),15)
    _bank(rng,-48,44,32,28,2.64,('pine','maple'),11)
    _bank(rng,-28,63,27,42,3.52,('pine','maple'),9)
    _bank(rng,1,31,12,18,1.01,('maple','pine'),6)
    _paving(-11.56,1,18,34)
    _paving(-18.76,1,8,3)
    _paving(-16.96,4.6,6,10)
    _paving(-16.96,10.6,6,9)
    for i in range(3):
        box('pathStone',(-15.31+i*.6,3.7,.965),(.596,1.795,.23))
    _terrace_trees()
    for s in _BOTH:
        x = -14.71+s*.852
        for y in (2.88,4.51):
            box('patina',(x,y,1.426),(.065,.072,.692))
        for z in (1.361,1.716):
            rod('patina',(x,2.87,z),(x,4.52,z),.028,n=8)
    _balustrade(-11.38,1.18,0,6,(0,))
    _balustrade(4.41,1.18,pi/2,1,(0,))
    _balustrade(4.41,5.97,pi/2,7,(4,))
    # Keep the western post out of the moon's reflection as the camera settles.
    _balustrade(-18.56,1.18,0,1,(1,))
    for i in range(7):
        box('stone',(1.915,.81-.38*i,.978-.169*i),(4.841,.383,.198))
    # A low enclosing wall with two openwork windows behind the stele.
    box('darkStone',(-16.66,11.624,.35),(12.194,.45,1.478))
    for x,w in ((-20.9,3.3),(-15.04,5.1),(-11.184,.796)):
        box('plaster',(x,11.624,2.36),(w,.26,2.61))
    for x in (-18.418,-11.996):
        for z,h in ((1.508,.899),(3.246,.844)):
            box('plaster',(x,11.624,z),(1.71,.272,h))
        for i in range(8):
            for s in _BOTH:
                beam(_WOOD,(x-.848+i*.212,11.61,2.391+s*.431),
                     (x-.636+i*.212,11.61,2.391-s*.431),.041)
    box('slate',(-16.66,11.624,3.721),(12.194,.72,.138))
    for j in range(61):
        x = -22.66+.2*j
        for s in _BOTH:
            rod('slate',(x,11.624,3.926),(x,11.624+s*.405,3.772),.075,n=7)
    with group(None,(-4,13.50,_DECK)):
        _library()
    with group(None,(-14.71,6.863,_DECK)):
        _tablet()
    _pier()
    for x,y,kind,size in ((-20.44,13.4,'maple',1.54),(-23.27,15.7,'pine',1.73),
                           (-10,22.44,'pine',1.62),(3.24,19.91,'willow',1.12),
                           (5.58,24.99,'maple',1.44),(-30.15,18.45,'willow',1.25)):
        tree(x,y,1.014,kind,size)
    person(-7.46,2.24,_DECK,'guest',-.36)
    person(-8.37,2.76,_DECK,'scholar',.428)
    person(3.24,6.92,_DECK,'guest',1.38)


def _willow():
    # Grow the over-water limb out to the edge of the final camera cone.
    rng = Random(515)
    limb = [(-23,12.72,.69),(-23.62,12.03,2.52),(-23.45,11.93,3.83),
            (-23.63,10.62,5.476),(-22.72,9.18,6.16),(-22.37,6.498,6.508),
            (-21.875,5.233,6.367),(-22.075,4.66,6.732),(-21.54,3.78,7.25)]
    path('bark',limb,[.497,.357,.291,.243,.188,.145,.113,.069,.023],11)
    for j in range(4,9):
        x,y,z = limb[j]
        for k in _BOTH:
            u = k*rng.uniform(1.24,2.95)
            v = rng.uniform(-2.73,-1.08)
            shoot = [(x,y,z),(x+.33*u,y+.27*v,z+.306),(x+.48*u,y+.64*v,z+.653),
                     (x+.86*u,y+.72*v,z+.781),(x+u,y+v,z+.617)]
            path('bark',shoot,[.069,.051,.029,.015,.005],7)
            for i,(a,b,c) in enumerate(shoot[1:]):
                for sign in _BOTH:
                    tip = (a+.56*sign,b-rng.uniform(.376,.936),c+rng.uniform(-.154,.687))
                    path('bark',[(a,b,c),(a+.32*sign,b-.317,c+.18),tip],[.026,.015,.004],5)
                    if j<7 or i%2:
                        _whip(rng,tip,rng.random()*tau,rng.uniform(1.19,2.97))
                    else:
                        for t in _BOTH:
                            rod('bark',tip,(tip[0]+.29*t,tip[1]-.34,tip[2]+.15*t),.006,.001,5)


def _skiff():
    # Wide, flat-bottomed Hangzhou hand scull with tiered gunwales, a bamboo
    # summer canopy and the two large ivory moon lamps over its outer beam.
    stations = [(-3.18,.262,.562),(-2.77,.477,.441),(-2.19,.628,.391),
                (-1.18,.726,.354),(-.33,.754,.347),(.54,.747,.35),(1.43,.693,.372),
                (2.16,.579,.438),(2.759,.39,.534),(3.16,.121,.746)]
    rows = []
    for x, w, z in stations:
        keel = -.251+.307*(abs(x)/3.18)**4
        rows.append([(x,w*u,keel+(z-keel)*v) for u,v in
                     ((-.926,.957),(-1,1),(-.94,.54),(-.72,.13),(-.5,0),
                      (.5,0),(.72,.13),(.94,.54),(1,1),(.926,.957))])
    _panel('darkWood',rows)
    for row in (rows[0],rows[-1]):
        mesh(_WOOD,row,[tuple(range(10)) if row[0][0]>0 else tuple(reversed(range(10)))])
    for s in _BOTH:
        for mat,h,r in ((_TRIM,.006,.049),('wood',-.088,.017),(_WOOD,-.174,.022)):
            path(mat,[(x,s*w,z+h) for x,w,z in stations],r,7)
        _panel(_WOOD,[[(x,s*.923*w,z),(x,s*.869*w,.206)] for x,w,z in stations],s<0)
    # Continuous lining below the transverse planks, following the inner chines.
    _panel(_WOOD,[[(x,s*.875*w,.206) for s in (1,-1)] for x,w,_ in stations])
    for (x,w,_),(u,v,_) in zip(stations,stations[1:]):
        for i in range(3):
            a = x+(u-x)*(i+.5)/3
            b = w+(v-w)*(i+.5)/3
            box('wood',(a,0,.236),((u-x)/3-.005,1.79*b,.048))
    for x,w,h in (stations[0],stations[-1]):
        beam(_TRIM,(x,-w,h),(x,w,h),.076)
    for s in _BOTH:
        box(_TRIM,(.26,s*.47,.496),(2.821,.29,.093))
        for x in (-.927,.231,1.394):
            box(_WOOD,(x,s*.47,.378),(.078,.224,.238))
        for x in (-1.11,1.633):
            beam(_WOOD,(x,s*.592,.34),(x,s*.661,1.673),.054)
            beam(_TRIM,(x,s*.65,1.30),(x-.32*(x-.26),s*.65,1.665),.044)
    for x in (-1.11,1.633):
        beam(_WOOD,(x,-.771,1.696),(x,.771,1.696),.076)
    for y in (-.748,0,.748):
        box(_TRIM,(.26,y,1.737-.072*abs(y)),(3.55,.066,.093))
    for i in range(18):
        x = -1.424+i*.193
        path('#886c4b',[(x,.127*j,1.82-.098*(j/6)**2) for j in range(-6,7)],.018,5)
    _panel('#655138',[[(x,.13*j,1.811-.096*(j/6)**2) for j in range(6,-7,-1)]
                      for x in (-1.513,2.032)])
    # Stagger the brass saddles across the two crossbeams so the lights
    # separate even looking almost down the length of the canopy.
    for x,y,size in ((-1.13,-.11,.641),(1.651,.11,.617)):
        box(_TRIM,(x,0,1.858),(.102,1.666,.074))
        for s in _BOTH:
            box('bronze',(x+s*.059,y,1.891),(.016,.044,.123))
            rod('bronze',(x+s*.066,y,1.855),(x+s*.074,y,1.855),.012,n=8)
        box('bronze',(x,y,1.958),(.155,.093,.016))
        with group(None,(x,y,1.966+.516*size)):
            _globe(size)
    sculler()


def _flotilla():
    # Separate the strokes of the moving boats from the stone landing and from
    # one another, including the sweep extending past the port quarter.
    for i,(x,y,yaw) in enumerate(((-8.92,-8.81,-.24),(.84,-23.57,-.184),
                                 (6.15,-5.02,-.65),(15.29,-3.72,.108),
                                 (26.498,-1.47,-.536),(19.237,-17.173,.277),
                                 (29.38,-61.25,-.321),(40.77,-51.58,-.212),
                                 (42.04,-38.85,-.164),(67.24,-19.65,-.623))):
        if i:
            copy_mesh('Boat_moon000',f'Boat_moon{i:03d}',(x,y,0),yaw)
        else:
            with group('Boat_moon000',(x,y,0),yaw):
                _skiff()


def build():
    with group(None,yaw=_YAW):
        _garden()
        _willow()
        _flotilla()
    # A slow bow round the west edge; increasing negative space between the
    # eave and its reflection opens to the line of the floating moon lamps.
    return [_shot(*s) for s in (
        ((-17.8,-22.6,2.116),(-8.26,7.81,3.19),28),
        ((-18.9,-19.5,1.73),(-8.73,7.27,3.139),28),
        ((-20.07,-15.29,1.33),(-9.914,6.751,3.046),30),
        ((-21.17,-10.84,1.451),(-11.331,6.469,2.978),33),
        ((-22.42,-6.873,1.892),(-12.94,6.171,2.875),36),
        ((-23.71,-3.23,2.528),(-13.217,5.819,3.019),37),
        ((-25.282,-.243,3.128),(-13.148,4.48,3.673),37),
        ((-26.77,2.24,3.376),(-13.04,2.08,4.592),36),
        ((-27.82,3.79,3.267),(-12.92,.542,4.81),35),
        ((-28.463,4.838,3.11),(-12.8,-.284,4.741),34),
        ((-28.67,5.17,3.054),(-12.68,-.633,4.58),34),
        ((-28.713,5.23,3.041),(-12.66,-.679,4.567),34))]


def angles():
    return [
        ('御碑亭','The Emperor’s inscription',_shot((-14.75,.56,3.63),(-14.704,6.628,2.49),38)),
        ('御书楼','The imperial library',_shot((-4.35,6.129,2.801),(-4,11.63,3.211),43)),
        ('浸月','Drenched in Moonlight',_shot((-4.17,10.399,2.924),(-6.065,16.746,3.069),39)),
        ('灯舟望塔','Leifeng beyond the lantern boats',_shot((-25.62,-.923,2.42),(8.69,-20.38,2.823),23)),
        ('檐角邀月','Moon at the eaves',_shot((-28.795,5.178,3.29),(-13.95,1.97,5.873),25)),
    ]
