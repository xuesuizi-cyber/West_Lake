"""Timber structures in metres. Facets are built looking out along local -Y."""
from math import cos, pi, sin, tau

from geo import ball, beam, box, group, instance, mesh, path, ring, rod


_O = (0, 0, 0)
_LACQUER = '#803623'
_OXBLOOD = '#62291e'
_VERDIGRIS = '#44625a'
_OCHRE = '#b67530'
_GLAZE = '#d69845'


def _drum(mat, sides, profile):
    """Sharp arrises on the stone courses; profile given as circumradius, level."""
    arc = [(sin((i-.5)*tau/sides), -cos((i-.5)*tau/sides)) for i in range(sides)]
    verts = [(r*a, r*b, z) for r,z in profile for a,b in arc]
    faces = [(j+i, j+(i+1)%sides, j+(i+1)%sides+sides, j+i+sides)
             for j in range(0, len(verts)-sides, sides) for i in range(sides)]
    faces.extend((tuple(reversed(range(sides))), tuple(range(len(verts)-sides, len(verts)))))
    mesh(mat, verts, faces)


def _brackets(scale):
    """Stacked bearing blocks, transverse arms, cantilever and a sloping ang."""
    with group(None, scale=scale):
        box('darkWood', (0,0,.08), (.39,.4,.16))
        for level in range(2):
            z = .2 + .28*level
            y = -.18*level
            reach = .37 + .24*level
            box(_LACQUER, (0,y,z), (2*reach,.18,.14))
            box('redWood', (0,y-.15,z+.11), (.18,.84,.14))
            for s in (-1,1):
                beam('redWood', (s*(reach-.14),y,z), (s*(reach+.07),y,z+.11), .18,.11)
                box(_VERDIGRIS, (s*reach,y,z+.17), (.21,.23,.12))
        beam('darkWood', (0,.37,.65), (0,-.88,.36), .16,.15)
        box(_OCHRE, (0,-.88,.36), (.165,.04,.14))
        box(_OXBLOOD, (0,-.43,.75), (1.55,.21,.16))


def _lantern(x, y, z, scale=1):
    with group(None, (x,y,z), scale=scale):
        rod('darkWood', _O, (0,0,-.3), .015, n=5)
        ring('amberPaper', _O, [(0,-.85),(.145,-.85),(.218,-.78),(.25,-.67),
                             (.25,-.5),(.216,-.4),(.15,-.33),(0,-.33)], 16)
        for i in range(8):
            a = i*pi/4
            path('wine', [(r*cos(a),r*sin(a),h) for r,h in
                          ((.15,-.85),(.223,-.78),(.255,-.67),(.255,-.5),(.22,-.4),(.15,-.33))], .008, 4)
        for h in (-.88,-.33):
            rod('bronze', (0,0,h), (0,0,h+.044), .151, n=12)
            rod('gold', (0,0,h+.009), (0,0,h+.022), .155, n=12)
        rod('gold', (0,0,-.88), (0,0,-.97), .024, n=6)
        rod('wine', (0,0,-.96), (0,0,-1.18), .034, .07, 8)


def _roof_facet(w, d, inner_w, inner_d, rise, curl, pitch, *, snow=False, glazed=False,
                gable=False, rafters=False):
    """One wing. The roof and the soffit follow the same swept corner.

    The tile crowns are folded into the surface rather than separate cylinders.
    With a half-hip (xieshan) the upper gable starts at the back of this wing.
    """
    tile, edge = (_OCHRE, _GLAZE) if glazed else ('tile', 'tileEdge')
    size = pitch/.22
    depth = .155*size
    count = max(8, round(2*w/pitch))
    steps = (0,.13,.31,.52,.75,1)

    def point(u,t,h=0):
        span = w + (inner_w-w)*t
        z = rise*t*(.59+.41*t if gable else .22+.78*t) + curl*abs(u)**3.6*(1-t)**3
        return (span*u, -d+(d-inner_d)*t, z+h)

    # The eave turns up at the ends; at the apex of a pointed roof the ribs die out.
    rib = ((0,0),(.29,.004),(.5,.061),(.71,.004))
    cols = [(2*(i+a)/count-1, h*size) for i in range(count) for a,h in rib] + [(1,0)]
    verts = [point(u,t,h*(1-t*(1-inner_w/w))) for t in steps for u,h in cols]
    n = len(cols)
    faces = [(i,i+1,i+n+1,i+n) for row in range(len(steps)-1) for i in range(row*n,(row+1)*n-1)]
    mesh(tile, verts, faces)
    mesh(edge, verts[:n]+[point(u,0,-depth) for u,_ in cols],
         [(i+n,i+n+1,i+1,i) for i in range(n-1)])
    if snow:
        # Drifts soften the ribs and stop short of the projecting tile ends.
        mesh('snow', [point(u,.018+.982*t,.072+.3*h+.018*cos(9*u+4*t))
                      for t in steps for u,h in cols], faces, True)
        path('snow', [point(-1+2*i/count,.018,.046) for i in range(count+1)], .064, 6)
    soffit_n = max(10, count//2)
    mesh('darkWood', [point(2*i/soffit_n-1,t,-depth) for t in steps for i in range(soffit_n+1)],
         [(i,i+soffit_n+1,i+soffit_n+2,i+1) for j in range(len(steps)-1)
          for i in range(j*(soffit_n+1), j*(soffit_n+1)+soffit_n)])
    if gable:
        return
    path(_OXBLOOD, [point(2*i/soffit_n-1,0,-depth) for i in range(soffit_n+1)], .069*size, 6)
    for i in range(count):
        u = 2*(i+.5)/count-1
        x,y,z = point(u,0,-.014*size)
        # Shallow round wadang at the ends of the barrel tiles.
        rod(edge, (x,y+.012,z), (x,y-.045*size,z), .067*size, n=7)
        if rafters:
            beam('wood', point(u,.025,-depth-.028), point(u,.39,-depth-.062), .077,.094)
            box('plaster', point(u,.021,-depth-.028), (.068,.037,.078))
    # Each wing owns its right-hand hip. A raised ridge rolls past the eave
    # into a tapering tip rather than terminating at the last tile.
    x,y,z = point(1,0)
    dx,dy = w-inner_w, inner_d-d
    length = (dx*dx+dy*dy)**.5
    ridge = [point(1,t,.07*size) for t in reversed(steps)]
    ridge.extend((x+dx*a*size/length,y+dy*a*size/length,z+h*size)
                 for a,h in ((.22,.28),(.38,.58),(.41,.78)))
    path(edge, ridge, [.107*size]*len(steps)+[.105*size,.067*size,.012*size], 8)
    if snow:
        path('snow', [(a,b,c+.087) for a,b,c in ridge[:-1]], .082, 6)
    path('redWood', [point(1,t,-depth) for t in steps], .112*size, 6)


def pavilion(x,y,z,radius=3,sides=6,yaw=0,snow=False):
    a = pi/sides
    deck = radius+.42
    height = 1.14*radius
    top = 1.68*radius
    eave = radius*1.35
    w,d = radius*sin(a), radius*cos(a)
    post = .055*radius
    with group(None, (x,y,z), yaw):
        _drum('stone', sides, [(deck-.07,-.38),(deck-.07,-.16),(deck,-.12),(deck,-.06)])
        _drum('paleStone', sides, [(deck,-.06),(deck-.025,0)])
        for i in range(sides):
            if not snow and i in (0,sides//2):
                with group(None,yaw=i*2*a):
                    beam('plumWood', (w-.14,-d,height-.23), (w-.14,-d-.52,height-.11), .093)
                    _lantern(w-.14,-d-.38,height-.15,.51)
            with instance(f'Ting{sides}-{radius}-{snow}', _O, i*2*a) as create:
                if not create:
                    continue
                if snow:
                    beam('snow', (-deck*sin(a),-deck*cos(a),.017),
                         (deck*sin(a),-deck*cos(a),.017), .28,.046)
                ring('stone', (w,-d,0), [(0,0),(post*1.6,0),(post*1.6,.08),
                     (post*1.27,.115),(post*1.44,.19),(post*1.18,.27),(0,.27)], 14)
                rod('plumWood', (w,-d,.24), (w,-d,height-.36), post, post*.87, 16)
                for h in (.26,height-.59):
                    rod('bronze', (w,-d,h), (w,-d,h+.058), post*1.04, n=16)
                box(_LACQUER, (0,-d,height-.45), (2*w,.24,.25))
                box('darkWood', (0,-d,height-.625), (2*w,.19,.09))
                box(_VERDIGRIS, (0,-d-.122,height-.442), (2*w,.022,.09))
                for s in (-1,1):
                    path('darkWood', [(s*(w-.03),-d,height-1.03), (s*(w-.17),-d,height-.93),
                         (s*(w-.31),-d,height-.766),(s*(w-.78),-d,height-.625)], [.092,.1,.079,.045], 7)
                    ball('bronze', (s*(w-.26),-d-.058,height-.74), (.124,.039,.09), 8,4)
                with group(None, (w,-d,height-.36), a):
                    _brackets(.6)
                # Lash the two projecting purlins to the diagonal hip rafter.
                beam('darkWood', (w,-d,height-.05), (w*.7,-d*.7,height+.15*radius), .2,.24)
                with group(None, (0,0,height)):
                    _roof_facet(eave*sin(a),eave*cos(a),.09*sin(a),.09*cos(a),top-height,
                                .21*radius,.207,snow=snow,rafters=True)
        ring('tileEdge', (0,0,top-.12), [(0,0),(.24,0),(.24,.1),(.155,.17),(.19,.23),(.13,.3),(0,.3)],16)
        ring('bronze', (0,0,top), [(.105,.15),(.15,.246),(.118,.342),(.055,.395),(.072,.45),(0,.59)],16)
        if snow:
            ball('snow', (0,0,top+.15), (.223,.223,.09), 12,5)


def _balustrade(w,d,z,stone=False):
    mat = 'paleStone' if stone else 'darkWood'
    posts = max(3,round(2*w/1.78))
    for i in range(posts):
        x = w*(2*i/posts-1)
        box(mat, (x,-d,z+.59), (.16,.16,1.18))
        box(mat, (x,-d,z+1.21), (.214,.214,.09))
        if stone:
            ball(mat, (x,-d,z+1.32), (.117,.117,.147), 7,4)
        for k in range(1,4):
            box(mat, (x+2*w*k/(posts*4),-d,z+.54), (.061,.077,.72))
    for h,b in ((.19,.16),(.72,.065),(.98,.106)):
        box(mat, (0,-d,z+h), (2*w,.13,b))


def _bronze_wing(eave, inner, rise, curl):
    """Tin-bronze pan and cover tiles, swept along the hip, with pendant bells."""
    w,d = eave*sin(pi/8),eave*cos(pi/8)
    count = round(2*w/.248)
    rows = (0,.1,.24,.43,.65,.84,1)

    def point(u,t,h=0):
        scale = 1-t*(1-inner/eave)
        return (u*w*scale,-d*scale,rise*t*(.22+.78*t)+curl*abs(u)**3.6*(1-t)**3+h)

    # Tile crowns and pans share the same surface (including at the narrow top).
    section = ((0,0),(.23,.009),(.32,.072),(.5,.095),(.68,.072),(.77,.009))
    ribs = [(2*(j+a)/count-1,h) for j in range(count) for a,h in section]+[(1,0)]
    n = len(ribs)
    skin = [point(u,t,h*(1-.49*t)) for t in rows for u,h in ribs]
    mesh('patina',skin,[(j,j+1,j+n+1,j+n) for i in range(len(rows)-1)
                        for j in range(i*n,(i+1)*n-1)])
    mesh('bronze',skin[:n]+[point(u,0,-.155) for u,_ in ribs],
         [(i+n,i+n+1,i+1,i) for i in range(n-1)])
    m = count+1
    soffit = [point(2*j/count-1,t,-.155) for t in rows for j in range(m)]
    mesh('lacquer',soffit,[(j,j+m,j+m+1,j+1) for i in range(len(rows)-1)
                            for j in range(i*m,(i+1)*m-1)])
    path(_OXBLOOD,soffit[:m],.078,6)
    for j in range(count):
        u = 2*(j+.5)/count-1
        x,y,z = point(u,0)
        rod('bronze',(x,y+.025,z),(x,y-.064,z),.087,n=8)
        rod(_OCHRE,(x,y-.059,z),(x,y-.078,z),.045,n=6)
        beam('plumWood',point(u,.018,-.19),point(u,.39,-.23),.106,.113)
    ridge = [point(1,t,.08) for t in reversed(rows)]
    ridge.extend((w+sin(pi/8)*a,-d-cos(pi/8)*a,curl+b)
                 for a,b in ((.19,.24),(.35,.47),(.42,.72)))
    path('bronze',ridge,[.151]*len(rows)+[.125,.084,.014],8)
    path('plumWood',[point(1,t,-.155) for t in rows],.136,7)
    with group(None,(w,-d,curl)):
        rod('bronze',(0,0,-.12),(0,0,-.55),.024,n=6)
        ring('gold',_O,[(.13,-.83),(.156,-.8),(.104,-.71),(.089,-.55),(.04,-.51),(0,-.51)],10)
        rod('bronze',(0,0,-.69),(0,0,-.96),.017,n=5)
        ball('gold',(0,0,-.94),(.05,.05,.079),7,4)


def _tower_wing(level, r, floor, roof, crown, inner, lintel_top):
    from leifeng_interior import facade
    a = pi/8
    w,d = r*sin(a),r*cos(a)
    wall = r-(3.3 if not level else 1.68)
    with group(None,(0,0,floor)):
        facade(level,wall,lintel_top-floor)
    bays = 3
    for j in range(bays):
        x = (j*2/bays-1)*w
        with group(None,(x,-d,floor)):
            ring('mistStone',_O,[(.407,-.04),(.407,.1),(.33,.17),(.326,.25),(.22,.28)],12)
            rod('plumWood',(0,0,.19),(0,0,roof-floor-.66),.245,.196,12)
            for h in (.28,roof-floor-.96):
                rod('bronze',(0,0,h),(0,0,h+.096),.25,n=12)
            if not level and not j:
                beam('mistStone',(-.35,-.84,.03),(.24,.58,4.23),.76,1.02)
        for x1 in (x,x+w/bays):
            with group(None,(x1,-d,roof-1.11)):
                _brackets(1.06)
    for z,mat,b,t in ((-1.08,'plumWood',.31,.27),(-.41,_OXBLOOD,.57,.21),(-.27,'lacquer',1.18,.14)):
        box(mat,(0,-d-.18,roof+z),(2*w,b,t))
    if level:
        _balustrade(w+.18,d+.43,floor)
        for j in range(5):
            x = w*(.4*j-.8)
            beam('plumWood',(x,-d+.99,floor-1.12),(x,-d-.22,floor-.38),.21,.22)
            box('lacquer',(x,-d+.27,floor-.56),(.38,1.46,.22))
    with group(None,(0,0,roof)):
        _bronze_wing(r+(2.4 if level else 3),inner,crown-roof,.72 if level else .97)
    if level == 4:
        eave = r+2.4
        rod('bronze',(eave*sin(a),-eave*cos(a),roof+.77),(1.17,-2.83,60.5),.026,n=5)


def _spire():
    # Octagonal lotus seat, nine diminishing chatra, openwork flaming jewel.
    _drum('darkWood',8,[(2.03,-.36),(2.03,.28),(1.79,.52),(1.79,1.12)])
    _drum('gold',8,[(1.87,1.05),(1.87,2.1),(2.03,2.16),(1.63,2.42),(1.55,2.86),(1.06,3.14)])
    rod('bronze', (0,0,3), (0,0,11.24), .48,.205,16)
    for k in range(9):
        r = 1.43-.079*k
        ring('gold',(0,0,3.24+k*.725),[(.26,0),(r*.76,.075),(r,.164),(r,.25),
             (r*.72,.34),(.31,.49),(.27,.55)],20)
    ring('gold', (0,0,9.86), [(.21,0),(1.23,.31),(1.23,.43),(.78,.52),(.22,.77),
                              (.19,1.03),(.39,1.22),(.29,1.43),(.13,1.5)],20)
    for k in range(8):
        with group(None, yaw=k*pi/4):
            path('gold', [(0,-.24,11.19),(0,-.84,12.01),(0,-.92,12.76),
                          (0,-.65,13.32),(0,-.12,13.96)], .057,5)
    rod('gold', (0,0,11), (0,0,16.1), .145,.016,10)
    for h,r in ((12.63,.41),(13.96,.24),(14.63,.15),(15.22,.104)):
        ball('gold', (0,0,h), (r,r,1.26*r),12,6)


def _podium_stairs():
    # Returning flights either side of a central landing. One top per tread.
    for s in (-1,1):
        for j in range(28):
            run = .3*(j+.5)
            for x,y,h in ((run,-30.78,(j+1)*4.85/28),(8.4-run,-28.53,4.85+(j+1)*4.85/28)):
                box('mistStone',(s*x,y,(h-.21)/2),(.298,2.246,h+.21))
        box('stone',(s*9.54,-29.655,2.35),(2.28,4.5,5))
        for y,base,rise in ((-31.85,0,4.85),(-29.65,9.7,-4.85)):
            beam('paleStone',(0,y,base+.94),(s*8.4,y,base+rise+.94),.19,.18)
            for j in range(9):
                box('paleStone',(s*(j+.5)*8.4/9,y,base+rise*(j+.5)/9+.46),(.14,.14,1.21))


def pagoda(x,y,z,lit=False):
    """Five galleries over the Xizhao ruins."""
    from leifeng_interior import deck, interior, plaque, terrace
    # floor, post radius, eave, crown, inner roof radius
    tiers = ((9.7,14,16.74,21.53,10.62),(23.7,10.55,27.84,30.03,8.79),
             (31.58,9.91,35.47,37.58,8.15),(39.04,9.3,42.78,44.84,7.54),
             (46.21,8.73,49.91,55.579,1.94))
    with group(None,(x,y,z)):
        _drum('stone',8,[(30,-.52),(30,.24)])
        for i in range(8):
            key = 'LeifengEntry' if not i else 'LeifengCrypt' if i == 4 else 'LeifengTerrace'
            with instance(key,_O,i*pi/4) as create:
                if create:
                    w,d = 29.1*sin(pi/8),29.1*cos(pi/8)
                    terrace(i == 4)
                    if i:
                        _balustrade(w,d,9.7,True)
                    else:
                        _podium_stairs()
                        for s in (-1,1):
                            with group(None,(s*(w+1.8)/2,0,0)):
                                _balustrade((w-1.8)/2,d,9.7,True)
        plaque()
        for level,(floor,r,roof,crown,inner) in enumerate(tiers):
            top = tiers[level+1][0]-.18 if level<4 else 51.06
            deck(level,floor,r)
            for i in range(8):
                with instance(f'Leifeng{level}',_O,i*pi/4) as create:
                    if create:
                        _tower_wing(level,r,floor,roof,crown,inner,top)
                        if lit:
                            reach=r*cos(pi/8)+.33
                            width=r*sin(pi/8)
                            box('galleryLamp',(0,-reach,roof-.67),(2*width,.116,.18))
                            box('galleryLamp',(0,-reach,floor+.23),(2*width,.08,.11))
                            for j in range(9):
                                box('galleryLamp',((j-4)*width*.218,-reach+.24,roof-.97),(.35,.19,.18))
        interior(tiers)
        with group(None,(0,0,55.579)):
            _spire()
