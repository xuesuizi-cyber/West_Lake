"""Bai Di in thaw. The white line breaks, not the masonry beneath it."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from architecture import _roof_facet
from geo import ball, beam, box, group, instance, mesh, path, ring, rod
from hoarfrost import branch as _branch, drift, understory as _understory, winter_tree as _winter_tree
from life import boat, feast


# The 8.8 × 8.6 m bridge proper has one 6.1 m clear opening. The much
# longer approaches and the low curb are what give it its horizontal line.
_RADIUS = 3.05
_HALF = 4.30
_RUN = 36
_STONE = ('wetStone', 'darkStone', 'wetStone', '#444841', '#393b38', '#4b4943')


def _sheet(mat, rows, reverse=False, smooth=True):
    n = len(rows[0])
    faces = []
    for j in range(len(rows)-1):
        for k in range(j*n, j*n+n-1):
            f = (k, k+n, k+n+1, k+1)
            faces.append(f[::-1] if reverse else f)
    mesh(mat, [p for row in rows for p in row], faces, smooth)


def _grade(x):
    # Round the change of pitch above the keystone.
    return 3.81 - (2.78/_RUN)*(3+x*x/12 if abs(x)<6 else abs(x))


def _arch(rng):
    # Spring lines are just underwater. Continue each joint through the
    # intrados; from an oblique camera the opening is an actual tunnel.
    def point(i, y, r):
        a = pi*i/33
        return r*cos(a), y, r*sin(a)-.06

    for i in range(33):
        _sheet(rng.choice(('#252422', '#302f2b', 'wetStone')),
               [[point(k,y,_RADIUS) for y in (-_HALF-.09, _HALF+.09)] for k in (i,i+1)])
        for side in (-1, 1):
            y = side*(_HALF+.09)
            r = _RADIUS + (.43 if i == 16 else .34)
            rows = [[point(k,y,_RADIUS), point(k,y,r), point(k,side*4.21,r)] for k in (i,i+1)]
            _sheet(rng.choice(('darkStone', 'stone', '#67675f')), rows, side < 0, False)
    for sx in (-1,1):
        # Dark mortar backs the dressed faces, including the spandrel above the arch.
        section = [(abs(point(i,0,_RADIUS)[0]),point(i,0,_RADIUS)[2]) for i in range(17)]
        section += [(0,_RADIUS-.06)]
        section = list(reversed(section)) + [(4,-.06),(5,-.06),(6,-.06),(_RUN,-.06)]
        for sy in (-1,1):
            _sheet('#262726', [[(sx*x,sy*4.21,z),(sx*x,sy*4.21,_grade(x))]
                               for x,z in section], sx*sy > 0)
            # Clip horizontal courses to both the circular arch and the pitched cap.
            for j in range(11):
                z = -.16+.35*j
                x = sqrt(max(0,3.36**2-(z+.06)**2))
                spring = sqrt(max(0,3.36**2-(z+.394)**2))
                end = min(_RUN, (3.81-z)/2.78*_RUN)
                first = True
                while x < end-.04:
                    b = min(end, x+rng.uniform(.79,1.65))
                    y = sy*rng.uniform(4.26,4.32)
                    row = []
                    for t in (x+.009,b-.009):
                        upper = spring if first else t
                        first = False
                        top = min(z+.334,_grade(upper))
                        row.append([(sx*t,sy*4.21,z), (sx*t,y,z), (sx*upper,y,top), (sx*upper,sy*4.21,top)])
                    mat = rng.choice(_STONE) if j>1 else rng.choice(('wetStone','#282d2b','#313631'))
                    _sheet(mat,row,sx*sy > 0,False)
                    x = b


def _paving(rng):
    # Recessed grout and a narrow worn bevel on the wet flags. The bedding
    # continues underneath the snow so even the thinnest edges meet stone.
    _sheet('#252829', [[(x,y,_grade(x)-.025) for y in (-4.21,4.21)]
                        for x in (-36,*range(-6,7),36)])
    for j in range(14):
        y = (j-6.5)*.58
        x = -13
        while x < 13:
            b = min(13,x+rng.uniform(.79,1.47))
            h = rng.uniform(.006,.021)
            rows = []
            for inset,dz in ((.006,-.04),(.006,h-.013),(.022,h)):
                corners = ((x+inset,-1),(b-inset,-1),(b-inset,1),(x+inset,1))
                rows.append([(t,y+dy*(.29-inset),_grade(t)+dz) for t,dy in corners])
            mat = rng.choice(('wetStone','wetStone','darkStone','#343938','#3c403d'))
            _sheet(mat,[r+[r[0]] for r in rows],True,False)
            mesh(mat,rows[-1],[(0,1,2,3)])
            x = b
            if 13-x < .06:
                break


def _powder(x,y):
    return (.019*sin(.66*x+1.4*y)+.014*cos(.63*x-2*y)+.009*sin(2.77*x+3.24*y)
            -.033*max(0,1-abs(abs(y)-1.26-.28*sin(.33*x))))


def _tracks(side,sy):
    # Meandering lines of compressed slush, with occasional prints buried
    # by fresh snow. Leave the dark bridge crown entirely clear.
    r = Random(641+side+3*sy)
    x = r.uniform(13,17)
    stride = r.uniform(.57,.71)
    foot = 1
    while x<107:
        t = x*side
        y = sy*(1.21+.31*sin(.33*t)+.17*cos(.67*t)+.103*foot+r.uniform(-.04,.04))
        if r.random()<.79:
            z = (_grade(t)+.16 if x<_RUN else 1.19)+_powder(t,y)
            with group(None,(t,y,z),r.uniform(-.19,.16)+.1*foot):
                for dx,rx in ((-.075,.055),(.046,.092)):
                    drift(r,(dx,0,-.011),rx,r.uniform(.045,.072),.022,8,'#c6cbca')
        foot = -foot
        x += stride+r.uniform(-.054,.061)


def _thaw(rng):
    _paving(rng)
    melt = Random(378)
    for s in (-1,1):
        slush, white = [], []
        for i in range(73):
            y = -4.19 + 8.38*i/72
            edge = 7.3-.52*y+.93*sin(1.32*y+s)+.4*cos(3.6*y)+rng.uniform(-.35,.35)
            def p(x, h):
                return s*x, y, _grade(x)+h
            lip = edge+rng.uniform(.17,.52)
            h = melt.uniform(.043,.083)
            slush.append([p(edge,-.017),p(edge+.41*(lip-edge),melt.uniform(.019,.038)),p(lip,h)])
            row = [p(lip,h),p(lip+.48,rng.uniform(.103,.146))]
            for a,b in ((12,13),(13,15),(15,18),(18,22),(22,27),(27,32),(32,36)):
                ripple = rng.uniform(-.009,.009)
                for k in range(2*(b-a)):
                    x = a+.5*k
                    row.append(p(x,.16+_powder(s*x,y)+ripple*cos(k*.97)))
            white.append(row+[p(_RUN,.16)])
            if melt.random()<.57:
                # Dark, curling water stains just downhill of the last
                # exposed seams. Sink them into the individual paving tops.
                t = s*(edge-melt.uniform(.32,2.3))
                drift(melt,(t,y,_grade(t)-.018),melt.uniform(.14,.45),melt.uniform(.08,.21),
                      .034,12,'#272f32')
        _sheet('#acb4b4',slush,s>0)
        _sheet('snow',white,s>0)
        for row in slush[2:-2:2]:
            x,y,_ = row[0]
            for _ in range(rng.randrange(1,5)):
                t = x-s*rng.uniform(.08,2.83)
                mat = rng.choice(('snow','#c6cbca'))
                q = y+rng.uniform(-.17,.17)
                dx,dy,h = rng.uniform(.041,.32),rng.uniform(.024,.139),rng.uniform(.031,.06)
                drift(melt,(t,q,_grade(t)-.005),dx,dy,h,11,mat)
                for _ in range(melt.randrange(2,6)):
                    tx = t+melt.uniform(-dx,dx)
                    drift(melt,(tx,q+melt.uniform(-dy,dy),_grade(tx)+.009),
                          melt.uniform(.027,.101),melt.uniform(.022,.083),h*.51,7,'#acb4b4')
        for sy in (-1,1):
            y = sy*4.2
            stop = 7.6-2.1*sy+.67*s
            for j in range(24):
                a,b = 1.5*j+.012,1.5*(j+1)-.012
                for mat,h,w,d in (('wetStone',-.047,.54,.16),('darkStone',.115,.344,.18),
                                  (rng.choice(('darkStone','wetStone')),.245,.432,.098)):
                    beam(mat,(s*a,y,_grade(a)+h),(s*b,y,_grade(b)+h),w,d)
                if a < stop:
                    if a > stop-3 or rng.random()<.22:
                        t = rng.uniform(a+.3,b-.3)
                        ball('snow',(s*t,y,_grade(t)+.294),(.29,.13,.062),8,4)
                    continue
                # Snow rolls over the outer lip, leaving the lower fascia exposed.
                length = b-a+.017
                t = .5*(a+b)
                with instance('SnowCoping'+str(j%4),(s*t,y,_grade(t)+.295),0 if s==1 else pi) as make:
                    if make:
                        rows = []
                        for k in range(5):
                            x = (k/4-.5)*length
                            z = -.07722*x
                            rows.append([(x,dy,z+dz+rng.uniform(-.013,.013)) for dy,dz in
                                         ((-.17,-.13),(-.247,-.054),(-.234,.055),(-.16,.117),
                                          (.08,.135),(.218,.09),(.249,-.035),(.148,-.12))])
                        _sheet('snow',rows)
                        mesh('snow',rows[0]+rows[-1],[tuple(range(8)),tuple(range(15,7,-1))])


def _rock(rng,x,y,scale):
    kind = rng.randrange(8)
    r = Random(892+kind)
    with instance('IcedShore'+str(kind),(x,y,r.uniform(-.19,.053)),rng.random()*tau,scale) as make:
        if make:
            pts = [(cos(i*tau/8)*rng.uniform(.5,.79), sin(i*tau/8)*rng.uniform(.35,.61)) for i in range(8)]
            pts.append(pts[0])
            rows = [[(x*r,y*r,h+.069*sin(x*6+y*3)) for x,y in pts]
                    for r,h in ((.8,-.33),(1,.15),(.72,.42))]
            stone = rng.choice(_STONE)
            _sheet(stone,rows,True,False)
            mesh(stone,rows[-1][:-1],[tuple(range(8))])
            drift(r,(0,0,.431),.54,.39,r.uniform(.085,.195),15)
            for i in range(kind%4):
                drift(r,_branch((0,0,.39),2.4*i,.34,.01),.23,.18,r.uniform(.07,.17),9)


def _bank_width(x,sy):
    t = min(1,(x-_RUN)/17)
    spread = t*t*(3-2*t)
    waves = (.73*sin(.25*x+sy)+.32*sin(.91*x-2*sy)+.16*cos(2.4*x+sy)
             +.087*sin(6*x-3*sy))
    return _HALF+spread*(12.2+waves)


def _causeway(rng,side,length):
    # Start narrow, then flare into the planted, 33 m wide causeway.
    for sy in (-1,1):
        rows = []
        x = _RUN
        while True:
            w = _bank_width(x,sy)
            spread = min(1,(w-_HALF)/11)
            rim = .07*sin(2.81*x+sy)+.042*cos(4.73*x-sy)+.081*sin(.59*x)
            row = [(side*x,sy*y,1.19+_powder(side*x,sy*y)*min(1,x-_RUN))
                   for y in (0,.68,1.27,1.91,2.51,3.33,4.02)]
            for t in (.21,.48,.73,.89,.98,1):
                y = 4.02+(w-4.02)*t
                z = 1.19+spread*(.067*sin(1.69*y+.7*x)+.046*cos(1.6*x-.58*y)
                                  +.09*sin(4*t)-.51*t*t+rim*t)
                row.append((side*x,sy*y,z))
            row.extend(((side*x,sy*(w+.18),.98-.66*spread+rim),(side*x,sy*(w+.54),-.33)))
            rows.append(row)
            if x == length:
                break
            x = min(length,x+(.375 if x<155 else 3.5))
        _sheet('snow',[row[:-1] for row in rows],side*sy<0)
        _sheet('wetStone',[row[-2:] for row in rows],side*sy<0)
        _tracks(side,sy)
        x = 39
        shore_end = 67 if side==1 and sy==-1 else min(218,length)
        while x < shore_end:
            w = _bank_width(x,sy)
            _rock(rng,side*x,sy*(w+.21+.26*cos(1.84*x)),rng.uniform(.93,1.86))
            x += rng.uniform(.57,1.28)
        for lane in (0,1):
            x = 44+lane*10+rng.uniform(0,3)
            while x < length:
                far = x>146
                y = rng.uniform(6.3+5*lane,8.3+5*lane)
                _winter_tree(rng,side*x,sy*y,1.06-lane*.29,
                             rng.uniform(.82,1.55) if lane else rng.uniform(.73,1.13),far)
                if lane and not far and rng.random()<.67:
                    _understory(rng,side*(x-2.8),sy*10,.86,rng.uniform(.48,1.23))
                x += rng.uniform(5.4,9.6) if not far else rng.uniform(11,20)


def _pier():
    # Double eaves floating on slender dark columns, as in the lake study.
    # Keep the bay facing the camera unobstructed for the two wine guests.
    with group(None,(44,-48,0)):
        box('wetStone',(0,0,.046),(7.86,6.5,.77))
        box('stone',(0,0,.468),(8.12,6.72,.153))
        for sy in (-1,1):
            y = sy*3.27
            beam('darkStone',(-4.11,y,.406),(4.11,y,.406),.26,.144)
            for j in range(8):
                x = j-3.5
                box('wetStone',(x,y,.546),(.994,.285,.13))
                ball('snow',(x,y,.607),(.606,.245,.069+.023*cos(3*j)),10,4)
            for sx in (-1,1):
                beam('snow',(sx*3.88,sy*1.17,.57),(sx*3.88,sy*3.16,.57),.34,.099)
        # Dark rear bench and a low open balustrade, leaving the front
        # opening free so the two figures remain readable against water.
        for i in (2,3,4):
            with group(None,yaw=i*pi/3):
                box('darkWood',(0,-2.34,.919),(2.59,.41,.134))
                for t in (-1,1):
                    box('lacquer',(t*.91,-2.34,.712),(.14,.24,.36))
                for j in range(-4,5):
                    beam('lacquer',(.24*j,-2.47,.95),(.24*j,-2.62,1.32),.056)
                box('plumWood',(0,-2.62,1.35),(2.92,.126,.097))
        for i in range(6):
            with group(None,yaw=i*pi/3):
                x,y = 1.36,-sqrt(3)*1.36
                ring('stone',(x,y,.54),[(.26,0),(.26,.11),(.22,.18),(.19,.32),(.14,.35)],12)
                rod('lacquer',(x,y,.88),(x,y,4.07),.116,.098,12)
                for z,w,h in ((3.55,2.81,.15),(3.85,3.02,.24),(4.08,3.46,.16)):
                    box('lacquer',(0,y,z),(w,.19,h))
                for s in (-1,1):
                    beam('lacquer',(s*1.34,y,3.15),(s*.91,y,3.62),.096,.158)
                    beam('lacquer',(x,y,3.87),(x+s*.39,y-.47,4.22),.138,.157)
                for t in (-1,1):
                    for j in range(3):
                        box('darkWood',(t*1.21,y-.08*j,3.689+.189*j),
                            (.29+.172*j,.243,.121))
                    beam('lacquer',(t*1.24,y,3.71),(t*.61,y,3.71),.066,.077)
                for j in range(-5,6):
                    box('darkWood',(.19*j,y,3.69),(.038,.1,.164))
                box('plumWood',(0,-1.49,5.31),(1.76,.14,.94))
                for j in range(-4,5):
                    box('lacquer',(.19*j,-1.59,5.38),(.059,.09,.65))
                for z,r,inner,rise,curl in ((4.33,4.17,1.68,.96,.54),(5.89,3.39,.09,2.26,.61)):
                    with group(None,(0,0,z)):
                        _roof_facet(.5*r,.8660254*r,.5*inner,.8660254*inner,rise,curl,.2,
                                    snow=True,rafters=True)
        ring('patina',(0,0,8.07),[(.33,0),(.32,.18),(.17,.27),(.21,.44),(.13,.54),(.11,.72),(0,1.08)],16)
        feast(0,-.66,.545)
    for i in range(12):
        x = 49.06+2*i
        with instance('SnowLanding'+str(i%3),(x,-48,0)) as make:
            if make:
                for sy in (-1,1):
                    rod('wetStone',(0,sy*.77,-.48),(0,sy*.77,.32),.135,n=8)
                    box('wetStone',(0,sy*.8,.265),(1.998,.27,.25))
                    box('darkStone',(0,sy*.968,.535),(1.994,.22,.17))
                    for k in range(4):
                        ball('snow',(-.75+.5*k,sy*.957,.62),(.32,.166,.058+.023*sin(k+2*i)),8,4)
                for j in range(4):
                    box('darkStone',(-.75+j*.5,0,.443),(.493,1.84,.19))
    for k in range(3):
        box('stone',(70.24+.39*k,-48,.442+.109*k),(.388,2.18,.4))


def _shore(y):
    return 74+.131*(-y-64)+2.3*sin(.058*y)


def _east_bank(rng):
    rows, walk, slush, ice = [], [], [], []
    r = Random(2357)
    for i in range(-236*16,-11*16+1):
        close = -133*16<=i<=-107*16
        if not close and i%4:
            continue
        y = i/16
        x = _shore(y)
        # Tuck the end into the causeway rather than exposing a vertical
        # cut through the walk and its planted bank from the north.
        sink = max(0,y+18)*.25
        edge = (.19*sin(1.52*y)+.11*sin(3.4*y)+r.uniform(-.054,.054))*min(1,abs(y+48)/2)
        lip = .042*cos(5.66*y)+.043*sin(1.01*y)
        row = [(x+edge+dx,y,z-sink) for dx,z in ((-.55,-.43),(0,.51+lip),(.18,.747+lip),(.39,.865+lip))]
        # The wet walk appears through churned snow, especially around the
        # empty bench. One continuous underlying surface avoids decal seams.
        wear = max(0,1-abs(y+120)/17)
        if close:
            walk.append([(x+dx,y,.806) for dx in (.69,4.96)])
            slush.append([])
            ice.append([])
        steps = 64 if close else 16
        for j in range(steps+1):
            dx = .71+4.18*j/steps
            tread = min(1,(dx-.71)*2,(4.89-dx)*2)
            churn = (.009*sin(6.1*y+7*dx)+.007*cos(9.3*y-3*dx)+r.uniform(-.014,.014)
                     +.012*cos(3*dx-.76*y)+.007*cos(13*dx+2*sin(3.2*y)))
            z = .87+churn-.042*wear*tread
            row.append((x+dx,y,z-sink))
            if close:
                ice[-1].append((x+dx,y,z-.035+.044*tread*wear+r.uniform(-.014,.014)))
                slush[-1].append((x+dx,y,.818+.37*churn+r.uniform(-.006,.006)))
        row.extend((x+dx,y,z-sink) for dx,z in ((5.5,.93+lip),(7,.99),(48,1.36),(127,1.86)))
        if rows and len(row)!=len(rows[-1]):
            # Join the finer crushed snow to the coarser planted verge.
            coarse,fine = (rows[-1],row) if close else (row,rows[-1])
            for j in range(16):
                a = 4+j
                b = 4+4*j
                verts = coarse[a:a+2]+fine[b:b+5]
                faces = [(0,1,4),(0,4,3),(0,3,2),(1,5,4),(1,6,5)]
                mesh('snow',verts,faces if close else [f[::-1] for f in faces],True)
            _sheet('snow',[entry[1:5] for entry in (rows[-1],row)],True)
            _sheet('snow',[entry[-5:] for entry in (rows[-1],row)],True)
            _sheet('wetStone',[entry[:2] for entry in (rows[-1],row)],True)
            _sheet('wetStone',[entry[:2] for entry in rows],True)
            _sheet('snow',[entry[1:] for entry in rows],True)
            rows = []
        rows.append(row)
        if y%2==0 and abs(y+48)>2 and y<=-16:
            _rock(rng,x+edge-.21,y,rng.uniform(.89,1.56))
        if i%4==0 and r.random()<.32:
            drift(r,(x+edge+.24,y,.81+lip-sink),r.uniform(.19,.35),r.uniform(.2,.47),r.uniform(.064,.158))
    _sheet('wetStone',walk,True)
    _sheet('#acb4b4',slush,True)
    _sheet('#c6cbca',ice,True)
    _sheet('wetStone',[row[:2] for row in rows],True)
    _sheet('snow',[row[1:] for row in rows],True)
    for lane in range(4):
        y = -230
        while y < -19:
            if not (-148<y<-107 and lane<2):
                x = _shore(y)+rng.uniform(6,10)+lane*7
                _winter_tree(rng,x,y,.99,rng.uniform(.88,1.65)+.24*lane,lane>1)
                if lane==1 or (lane==0 and y>-105 and abs(y+48)>4):
                    _understory(rng,x-2.7,y+1,.89,rng.uniform(.83,2.18))
            y += rng.uniform(5.8,11.6)
    # The empty, snow-laden seat on the waterside walk is a scale cue,
    # never an occupied foreground portrait.
    with group(None,(_shore(-120)+1.33,-120,.84),-pi/2-.13):
        for s in (-1,1):
            x = s*.78
            for t in (-1,1):
                drift(r,(x,t*.31,-.008),.136,.094,.032,11,'#acb4b4')
                path('patina',[(x,t*.31,-.031),(x,t*.17,.24),(x,t*.19,.45)],.039)
            path('patina',[(x,-.22,.43),(x,.22,.43),(x,.34,.72),(x,.46,1.04)],.044)
            path('patina',[(x,-.21,.44),(x,-.25,.6),(x,-.16,.69),(x,.31,.69)],.034)
        for j in range(5):
            box('lacquer',(0,-.185+j*.094,.461),(1.96,.085,.049))
            box('lacquer',(0,.238+.039*j,.598+.097*j),(1.96,.056,.086))
        box('snow',(0,.014,.518),(1.958,.45,.093))
        for i in range(13):
            drift(r,(-.91+.15*i,r.uniform(-.029,.036),.564),.152,.242,r.uniform(.038,.079))
        path('snow',[(-.98,.396,1.04),(-.15,.407,1.07),(.98,.393,1.05)],.076)
        for i in range(10):
            drift(r,(-.9+.2*i,.401,1.095),.155,.082,r.uniform(.023,.054),9)


def _lotus_clump(rng):
    # Folded blades, empty receptacles, and broken petioles at different
    # stages of collapse. The snapped ends gather little saddles of snow.
    u = rng.uniform
    for _ in range(19):
        mat = rng.choice(('#73573e','#514135','#90704c','#44362b','#957452'))
        a = u(0,tau)
        p = (u(-1.28,1.28),u(-1.36,1.36),-.16)
        knee = _branch(p,a,u(.05,.54),u(.49,1.57))
        q = _branch(knee,a+u(-1,1),u(.09,.42),u(-.66,.42))
        path(mat,[p,knee,q],[.013,.009,.006],4)
        if rng.random()<.28:
            path('snow',[(knee[0],knee[1],knee[2]+.015),q],[.025,.006],4)
        if q[2]<.14:
            continue
        kind = rng.random()
        if kind<.15:
            rod('#514033',q,_branch(q,a,.052,.062),.016,.066,7)
            ball('snow',_branch(q,a,.055,.083),(.061,.058,.027),6,3)
        elif kind<.39:
            # The brittle blade caves in along its midrib and splits at
            # the margin. Only the high ridge holds a patch of fresh snow.
            for side in (-1,1):
                angle = a+pi*(side>0)
                rib = _branch(q,angle,.136,.027)
                tip = _branch(rib,angle,.103,-.125)
                path(mat,[q,rib,tip],[.015,.011,.004],4)
                for sign in (-1,1):
                    rows = []
                    for k,root in enumerate((q,rib,tip)):
                        b = angle+sign*(1.57-.31*k)
                        rows.append([root,_branch(root,b,u(.039,.083),u(-.092,-.032)),
                                     _branch(root,b,u(.09,.17),u(-.36,-.17))])
                    _sheet(mat,rows,sign<0,False)
                if rng.random()<.65:
                    path('snow',[(x,y,z+.016) for x,y,z in (q,rib,tip)],[.026,.036,.008],5)


def _lotus(rng):
    for cx,cy,rx,ry,count in ((-22,-189,54,17,298),(43,-114,25,13,118),(65,-65,7,15,57)):
        for _ in range(count):
            a = rng.random()*tau
            r = sqrt(rng.random())
            x,y = cx+rx*r*cos(a),cy+ry*r*sin(a)
            with instance('IceLotus'+str(rng.randrange(13)),(x,y,0),rng.random()*tau,rng.uniform(.71,1.21)) as make:
                if make:
                    _lotus_clump(rng)


def _waylights():
    # Snow-capped iron posts, unlit in daylight. No lamps on the exposed
    # crown: from above the only mark between the white shoulders is thaw.
    for x in (-27.6,-11.4,11.4,27.6):
        for y in (-4.19,4.19):
            with instance('DuanqiaoStandard',(x,y,_grade(x)+.27)) as new:
                if not new:
                    continue
                iron='#384141'
                ring(iron,(0,0,0),[(0,0),(.119,0),(.126,.074),(.086,.135),
                     (.073,.41),(.055,.499),(.041,2.32),(.113,2.391),(.137,2.46)],16)
                ring('mistStone',(0,0,2.46),[(.093,0),(.16,.329)],8)
                for i in range(8):
                    a=i*tau/8
                    rod(iron,(.106*cos(a),.106*sin(a),2.46),(.175*cos(a),.175*sin(a),2.813),.012,n=5)
                ring(iron,(0,0,2.793),[(.211,0),(.218,.049),(.063,.16),(0,.18)],8)
                ring('snow',(0,0,2.838),[(.221,0),(.196,.067),(.059,.153),(0,.172)],16)
                rod(iron,(0,0,2.923),(0,0,3.088),.024,.011,8)


# The crane clears the lotus bed, rises to reveal the missing length of
# white, then follows the ink stroke of the shore to the drinking pavilion.
_WHITE_LINE = ((47,-164,72),(4,-16,1.9),32)
_WINE = ((47,-135,7.2),(44,-48,3.33),15.5)


def build():
    rng = Random(1697)
    _arch(rng)
    _thaw(rng)
    _waylights()
    _causeway(rng,-1,987)
    _causeway(rng,1,185)
    _east_bank(rng)
    _lotus(rng)
    _pier()
    boat(-17,-34,yaw=.28,snow=True)
    return [((-27,-232,3.46),(-4,0,3.65),25),
            ((-21,-212,5.13),(-3,-3,3.03),22),
            ((-12,-193,6.67),(-1,-4,2.41),18.2),
            ((13,-179,31),(3,-13,2.2),28.5),
            _WHITE_LINE,
            ((63,-157,64),(6,-17,1.95),33),
            ((68,-151,42),(10,-19,2.16),34),
            ((63,-145,19),(24,-30,2.75),31),
            ((54,-139,9.4),(40,-44,3.35),22),
            _WINE]


def angles():
    return [('白练中断','Where the snow breaks',_WHITE_LINE),
            ('堤外斜望','Along the stone ramp',((-116,-59,7.8),(1,0,2.7),20)),
            ('湖岸空椅','The empty lakeside seat',((95,-136,3.12),(-4,0,2.6),23)),
            ('亭中温酒','Winter wine',_WINE)]
