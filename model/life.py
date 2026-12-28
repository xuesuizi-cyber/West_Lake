"""West Lake figures, wine service and covered sculls. Coordinates in metres."""
from itertools import count
from math import sin, cos, exp, pi
from geo import mesh, box, beam, rod, ball, path, ring, group, strip
from portrait import head
from tailor import robe
from sleeves import arm

_ids = count()
_tau = 2*pi
_cloud = '#e6ded0'
_celadon = '#9fbdb1'


def _surface(mat, rows, closed=True, caps=False, smooth=True):
    # Rows go from base to crown; within each row points run counterclockwise.
    n = len(rows[0])
    faces = []
    for j in range(len(rows)-1):
        k = j*n
        for i in range(n if closed else n-1):
            a, b = k+i, k+(i+1)%n
            faces.append((a, b, b+n, a+n))
    if caps:
        faces.extend((tuple(reversed(range(n))), tuple(range(k+n, k+2*n))))
    mesh(mat, [v for r in rows for v in r], faces, smooth=smooth)


def _line(mat, points, radii):
    path(mat, points, radii, n=5)


def _cup(p):
    ring(_celadon,p,[(0,0),(.020,0),(.019,.012),(.034,.029),(.042,.059),(.038,.059),(.033,.038),(0,.033)],16)
    ring('#884b26',p,[(0,.047),(.035,.047),(.035,.048),(0,.048)],16)


def _umbrella():
    rod('wood',(0,0,1.034),(0,0,2.151),.013,n=10)
    ring('darkWood',(0,0,1.009),[(0,0),(.021,0),(.017,.17),(.021,.18),(0,.186)],10)
    ring('wood',(0,0,1.863),[(0,0),(.031,0),(.031,.062),(0,.062)],12)
    n = 28
    # Oiled paper panels, bound rim, folding spreaders and lacquered ferrule.
    rows = []
    for r,z in ((.760,1.875),(.548,1.961),(.282,2.054),(.020,2.113)):
        rows.append([(r*sin(i*pi/n),-r*cos(i*pi/n),z-(i%2)*r*.013) for i in range(2*n)])
    _surface('ramie:#f1d4a0',rows,smooth=False)
    _line('plumWood',rows[0]+[rows[0][0]],.0042)
    for r,z in ((.727,1.889),(.717,1.893),(.164,2.082)):
        _line('#9d572d',[(r*sin(i*pi/n),-r*cos(i*pi/n),z-(i%2)*r*.013+.0017)
                         for i in range(2*n+1)],.0016)
    for i in range(0,2*n,2):
        _line('wood',[(r[i][0],r[i][1],r[i][2]-.005) for r in rows],.004)
        rod('wood',(0,0,1.898),rows[2][i],.004,n=4)
    ring('redWood',(0,0,2.103),[(0,0),(.047,0),(.026,.022),(.013,.069),(0,.073)],14)


_costumes = {
    'su': ('#b3b0a2','indigo','#514539'),
    'monk': ('#73685d','#ba7135','#945029'),
    'bai': ('white','#a1c7be','#618f89'),
    'xu': ('#659399','#344c59','#435769'),
    'scholar': ('#445569',_cloud,'#773e30'),
    'guest': ('#8b5044','#442e2a','#392e26'),
    'boatman': ('#555c59','#3e3d34','#342f28'),
}


def _shoe(role, side):
    # Last in millimetres: rounded broad toe, pronounced inside arch and
    # narrower heel. The layered cloth sole bends up just under the toes.
    lady = role == 'bai'
    boat = role == 'boatman'
    toe = .88 if lady else 1
    upper = {'bai':'damask:#97b1a9','monk':'ramie:#433930',
             'boatman':'ramie:#594e41'}.get(role,'cloth:#28292d')
    n = 48
    def course(z, scale, opening=0):
        row = []
        for i in range(n):
            a = i*_tau/n
            s,c = sin(a),cos(a)
            length = 128-68*opening
            y = -35*(1-opening)-length*c*scale
            arch = max(0,-s*side)*max(0,1-abs(c+.32)*2.5)
            x = s*(49+6*c+6*c*c-9*arch-9*opening)*scale
            x -= side*6*max(0,c)**2*(1-opening)
            roll = (15 if lady else 9)*max(0,c)**6*(1-opening)
            vamp = opening*(1-opening)*36*(1-c)
            row.append((x*toe*.001,y*toe*.001,(z+roll+vamp)*.001))
        return row
    bottom = [course(h,r) for h,r in ((1,.97),(3,1.03),(7,1.045),(12,1.04),(16,1.025))]
    strip('ramie:#75634d' if boat else 'cloth:#c3ad8c',bottom,n,caps=True)
    for edge in bottom[1:4:2]:
        path('#998265',edge+edge[:1],.0011,5)
    shoe = [course(z,r,t) for z,r,t in ((15,1,0),(19,1.03,0),(35,1.03,.01),
            (45,1,.04),(53,.97,.16),(61,.97,.31),(68,.98,.5),(75,1,.71),
            (83,1,.88),(90,1.035,.97),(94,1.065,1),(94,.98,1),(83,.96,1))]
    strip(upper,shoe,n)
    path('cloth:#e3dac2' if lady else upper,shoe[-3]+shoe[-3][:1],.002,6)
    if lady or role=='monk':
        for sign in (-1,1):
            points = [row[sign*j] for j,row in enumerate(shoe[2:10])]
            path('silk' if lady else 'cloth:#6c6050',points,.00155,6)


def _gaiter(role, side, foot, seated):
    # Crushed cotton hose at the instep. Draw the boatman's baggy trousers
    # over the calf bindings with the heel braced behind the bent knee.
    x,y = foot
    boat = role=='boatman'
    n = 40
    rows = []
    for j in range(20):
        t = j/19
        row = []
        for i in range(n):
            a = _tau*i/n
            f = .003*sin(24*t+3*a+side)+.002*sin(39*t-2*a)
            row.append((x+(.031+.029*t+f)*sin(a),
                        y-(.040+.028*t+f)*cos(a),.056+.204*t+.005*sin(3*a+9*t)))
        rows.append(row)
    strip('ramie:#837563' if boat else 'cloth:#d7cfbb',rows,n)
    if not boat:
        return
    for j in (7,11,14):
        cuff = [[(u+(u-x)*.072,v+(v-y)*.072,z+.011*side*sin(i*_tau/n))
                 for i,(u,v,z) in enumerate(row)] for row in rows[j:j+4]]
        strip('cloth:#4e473d',cuff,n)
    legs = []
    for j in range(46):
        t = j/45
        z = .213+.67*t
        cx = x*(1-.51*t)
        cy = y*(1-t)-(.090-.033*side)*sin(pi*t)
        r = .055+.056*(1-exp(-14*t))-.020*exp(-((t-.37)/.105)**2)-.019*t**3
        row = []
        for i in range(n):
            a = _tau*i/n
            s,c = sin(a),cos(a)
            pull = t-.36+.058*s-.033*cos(2*a+side)
            wrinkle = .014*sin(51*pull)*exp(-(pull/.17)**2)*(.67-.37*c)
            wrinkle += .012*sin(74*t+3*s)*exp(-((t-.087)/.085)**2)
            wrinkle += (.008*sin(6*a+6*t)+.004*sin(11*a-4*t))*min(1,t*14)
            row.append((cx+(r+wrinkle)*s,cy-(r+.012+wrinkle)*c,
                        z+.012*s+.006*cos(3*a+t*9)))
        legs.append(row)
    strip('ramie:#424f53',legs,n)
    path('ramie:#535f60',[row[side*(n//4)] for row in legs],.0023,6)
    # A second layer, patched over the working knee with a turned edge.
    if side<0:
        patch = [[(u+(u-x)*.027,v-.004,z) for u,v,z in row[-4:]+row[:6]]
                 for row in legs[13:22]]
        _surface('ramie:#555f5c',patch,closed=False)
        for j in (0,-1):
            path('#92866f',patch[j],.00085,5)


def _figure(role, seated):
    cloth,trim,sash=_costumes[role]
    fabric='damask:' if role in ('bai','xu','guest','scholar') else 'ramie:'
    cloth=fabric+cloth
    trim=('ramie:' if role=='monk' else 'cloth:' if role=='boatman' else 'damask:')+trim
    sash=('ramie:' if role=='monk' else 'cloth:')+sash
    skin={'guest':'#b28869','boatman':'#9b6951','scholar':'#b59081','xu':'#b88d73',
          'monk':'#b17d62','su':'#b1826a','bai':'#b28f82'}[role]
    dz = -.457 if seated else 0
    if seated:
        box('darkWood',(0,0,.404),(.404,.362,.05))
        for i in (-1,1):
            for j in (-1,1):
                beam('wood',(i*.183,j*.161,.003),(i*.158,j*.139,.389),.041)
            beam('darkWood',(i*.174,-.149,.146),(i*.174,.149,.146),.027)
    for s in (-1,1):
        wide = role == 'boatman'
        x = s*{'boatman':.184,'bai':.062,'monk':.092}.get(role,.104)
        y = -.336+s*.021 if seated else {'boatman':.092,'monk':.031,'bai':.074}.get(role,.085)*s
        with group(None,(x,y,0),s*(.077 if role=='bai' else .18)+.081):
            _shoe(role,s)
        _gaiter(role,s,(x,y),seated)
    robe(role,cloth,trim,sash,dz)
    with group(None,(0,0,dz)):
        for side in (-1,1):
            arm(role,side,cloth,trim,skin,dz)
        turn = {'su':-.08,'bai':-.15,'xu':.15,'monk':-.09,'guest':-.16,'boatman':-.24}.get(role,.07)
        with group(None,(0,-.018,1.470),turn):
            head(role)
        if role == 'xu':
            with group(None,(.23,-.33,0)):
                _umbrella()


def person(x,y,z,role,yaw=0,seated=False):
    scale = {'bai':.945,'guest':.973,'monk':.987,'su':1.024}.get(role,1)
    era='Song_' if role=='su' else ''
    with group(f'{era}Person_{role}_{next(_ids)}',(x,y,z),yaw,scale):
        _figure(role,seated)


def feast(x,y,z):
    with group(None,(x,y,z)):
        # Recessed apron, pegged rails and splayed legs beneath the tea board.
        box('darkWood',(0,0,.606),(.854,.773,.058))
        box('wood',(0,0,.639),(.801,.719,.012))
        for s in (-1,1):
            box('redWood',(0,s*.339,.539),(.766,.034,.089))
            box('redWood',(s*.383,0,.539),(.034,.711,.089))
            for t in (-1,1):
                beam('darkWood',(s*.393,t*.352,.004),(s*.368,t*.322,.592),.051)
                beam('wood',(s*.368,t*.326,.379),(s*.235,t*.326,.549),.031)
            beam('wood',(s*.384,-.340,.202),(s*.384,.340,.202),.028)
        with group(None,(.019,.132,.645),-.61):
            ring(_celadon,(0,0,0),[(0,0),(.051,0),(.051,.016),(.065,.046),(.075,.104),(.072,.144),
                                    (.059,.171),(.032,.197),(.028,.237),(.042,.250),(.042,.258),(0,.258)],24)
            ring(_celadon,(0,0,.258),[(0,0),(.047,0),(.044,.008),(.014,.020),(.011,.033),(0,.039)],20)
            path(_celadon,[(.053,0,.089),(.089,0,.122),(.104,0,.182),(.122,0,.229),(.147,0,.243)],
                 [.025,.018,.012,.010,.012],9)
            path(_celadon,[(-.029,0,.228),(-.085,0,.237),(-.117,0,.218),(-.119,0,.164),(-.064,0,.109)],
                 [.013,.010,.010,.010,.014],8)
        ring(_celadon,(-.046,-.161,.645),[(0,0),(.061,0),(.110,.026),(.109,.031),(.056,.012),(0,.012)],20)
        for i in range(5):
            t = i*_tau/5
            ball('#b55e27',(-.046+.055*sin(t),-.161+.055*cos(t),.692),(.031,.031,.026),9,6)
        _cup((.267,.115,.645))
        for i in range(2):
            rod('wood',(-.222+i*.018,-.213,.650),(-.259+i*.018,.070,.650),.003,.005,n=6)
        # Small vented charcoal warmer for the winter wine.
        ring('bronze',(.224,-.172,.645),[(0,0),(.052,0),(.071,.027),(.075,.097),(.081,.101),
                                         (.081,.113),(.067,.113),(.064,.086),(0,.086)],18)
        for i in range(7):
            t = _tau*i/7
            ball('redWood' if i%2 else 'black',(.224+.036*cos(t),-.172+.036*sin(t),.741),(.021,.018,.013),7,4)
    person(x-.863,y,z,'scholar',pi/2,True)
    person(x+.863,y+.043,z,'guest',-pi/2-.065,True)


def _canopy(snow):
    # Split-bamboo ribs carry three overlapping rolls of tarred matting.
    def arch(x, r, start=0, end=18):
        return [(x,r*cos(i*pi/18),.759+r*sin(i*pi/18)) for i in range(start,end+1)]
    for s in (-1,1):
        beam('wood',(-1.27,.646*s,.750),(1.39,.646*s,.750),.045)
        beam('darkWood',(-1.27,.648*s,.430),(1.39,.648*s,.430),.042)
    for i in range(7):
        x = -1.258+i*.438
        rib = arch(x,.646)
        path('#95704b',[(x,.646,.370),*rib,(x,-.646,.370)],.021,6)
    for i in range(3):
        a = -1.27+.876*i
        b = a+.892
        r = .654+.006*i
        _surface('#3d3930' if i != 1 else '#494335',[arch(a,r),arch(b,r)],closed=False)
        for k in range(1,6):
            _line('#615442',arch(a+k*.146,r+.002),.004)
        for x in (a,b-.039):
            path('#926a42',arch(x,r+.006),.013,6)
        if snow:
            _surface('snow',[arch(a,r+.013,3,15),arch(a+.06,r+.038,3,15),
                             arch(b-.06,r+.039,3,15),arch(b,r+.012,3,15)],closed=False)
    for j in (2,6,9,12,16):
        y,z = arch(0,.620)[j][1:]
        rod('wood',(-1.29,y,z),(1.396,y,z),.012,n=6)
    for s in (-1,1):
        box('wood',(.05,s*.463,.447),(2.40,.254,.042))
        for x in (-1,0,1):
            box('darkWood',(x,s*.463,.337),(.08,.221,.197))
    # Suspended lamp beneath the bow hoop.
    rod('black',(1.332,.249,1.316),(1.332,.249,1.108),.005,n=5)
    ring('amberPaper',(1.332,.249,.878),[(.054,0),(.086,.026),(.099,.072),(.099,.148),(.086,.194),(.054,.22)],24)
    for z in (.867,1.094):
        rod('black',(1.332,.249,z),(1.332,.249,z+.018),.059,n=10)
    _line('wine',[(1.332,.249,.88),(1.33,.247,.771)],[.006,.016])


def boat(x,y,yaw=0,snow=False,*,name=None):
    with group(name or f'Boat_{next(_ids)}',(x,y,0),yaw):
        # Width, sheer and the raised ends are independent along the keel.
        stations = [(-3,.276,.555),(-2.82,.385,.475),(-2.44,.543,.407),(-1.92,.654,.374),
                    (-1.27,.726,.361),(-.64,.747,.353),(0,.750,.353),(.74,.731,.355),
                    (1.36,.687,.373),(1.94,.582,.410),(2.43,.430,.498),(2.83,.246,.628),(3,.099,.733)]
        sections = []
        for a,w,h in stations:
            rise = (abs(a)/3)**4
            keel = -.273+.409*rise
            sections.append([(a,side*w,keel+(h-keel)*f) for side,f in
                             ((1,1),(.969,.70),(.880,.38),(.691,.106),(.466,0),
                              (-.466,0),(-.691,.106),(-.880,.38),(-.969,.70),(-1,1))])
        # Return the upper planks inboard to leave a recessed, open deck.
        outer = [r[::-1] for r in sections]
        _surface('darkWood',outer,closed=False,smooth=False)
        for edge in (0,-1):
            lips = []
            for section in outer:
                a,b,h = section[edge]
                lip = [(a,b,h),(a,b*.929,h),(a,b*.822,.194)]
                lips.append(lip[::-1] if edge == 0 else lip)
            _surface('darkWood',lips,closed=False,smooth=False)
        for end in (0,-1):
            section = outer[end]
            face = tuple(range(len(section)))
            mesh('darkWood',section,[face[::-1] if end == 0 else face])
        for s in (-1,1):
            gunwale = [(a,s*w,h) for a,w,h in stations]
            path('wood',gunwale,.039,7)
            path('#94623d',[(a,s*w*.982,h-.094) for a,w,h in stations],.017,6)
            if snow:
                path('snow',[(a,s*w,h+.039) for a,w,h in stations],.023,6)
        for j in (0,-1):
            a,w,h = stations[j]
            beam('wood',(a,-w,h),(a,w,h),.071)
        # Continuous bilge boards beneath the planking seal the caulking gaps.
        _surface('darkWood', [[(a,s*w*.87,.204) for s in (-1,1)] for a,w,h in stations], closed=False)
        # Open footwell inset below bulwarks; transverse planks follow beam.
        for i in range(27):
            a = -2.60+.2*i
            w = next(w0+(w1-w0)*(a-a0)/(a1-a0) for (a0,w0,_),(a1,w1,_) in zip(stations,stations[1:]) if a0<=a<=a1)
            box('wood' if i%4 else '#74503b',(a,0,.237),(.198,w*1.83,.046))
            if snow and a>1.44:
                box('snow',(a,0,.272),(.2,w*1.792,.024))
        for indices in ((0,1),(10,11,12)):
            _surface('wood', [[(stations[i][0],s*stations[i][1],stations[i][2]-.018)
                                for s in (1,-1)] for i in indices],closed=False)
        for i,a in ((1,-2.689),(10,2.431)):
            xend,w,h = stations[i]
            sides = (-1,1) if i == 1 else (1,-1)
            _surface('darkWood', [[(a,s*w*.94,.211) for s in sides],
                                  [(xend,s*w,h-.017) for s in sides]],closed=False)
        for a,w,h in ((-2.77,.414,.461),(2.444,.426,.483)):
            beam('darkWood',(a,-w,h),(a,w,h),.060)
        _canopy(snow)
        sculler()


def sculler():
    """A single long sweep: both hands, swivel and blade share one axis."""
    with group(None,(-1.88,0,.260),-pi/2):
        _figure('boatman',False)
        def shaft(t):
            return (t,-.379-.314*t,1.180-.80*t)
        rod('wood',shaft(-.246),shaft(1.417),.017,.031,n=9)
        rod('darkWood',(.51,-.539,.055),shaft(.51),.035,.027,n=8)
        ball('bronze',shaft(.51),(.044,.044,.039),8,5)
        blade = []
        for t,width in ((1.30,.023),(1.47,.073),(1.84,.087),(1.91,.059)):
            a,b,c = shaft(t)
            blade.append([(a+.30*width*cos(u),b+.954*width*cos(u),c+.018*sin(u)) for u in (i*pi/4 for i in range(8))])
        _surface('darkWood',blade,caps=True)
