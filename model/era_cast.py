"""Two troupes sharing the crown of Su Causeway. Independent world-space pivots."""
from contextlib import contextmanager
from math import atan2, cos, sin, pi, tau
from random import Random

from mathutils import Matrix, Vector as V

import causeways
from geo import ball, batches, beam, box, group, mesh, path, ring, rod, strip
from era_costume import LOOKS, drape, face, hand, leg, shoe, sleeve, torso, tube


def _height(y):
    d=abs(y)
    slope=3.66/16.75
    return .009+(4.06-slope*d*d/17 if d<8.5 else .4+slope*max(0,21-d))


@contextmanager
def _part(actor,part,pivot):
    # Write absolute bind matrices, never nested GLTF objects. Draw in actor space.
    with group(actor+'_'+part,pivot), group(None,tuple(-v for v in pivot)):
        yield


# Incline the upper block *above* the sash. The skirt and walking tunic
# retain their original hip frame, as do the rider's thighs and stirrups.
# The sleeve pattern is cut between the displaced shoulder and the actual
# elbow, not rotated with the chest: its lower edge still hangs vertically.
_CUT = {
    'fan': (1.105, .054, -.184),
    'shade': (1.054, .243, .218),
    'carry': (1.035, .049, .145),
    'ride': (1.036, .174, -.088),
}


def _incline(action):
    waist,pitch,bank=_CUT[action]
    pivot=V((0,0,waist))
    rotation=Matrix.Rotation(pitch,3,'X') @ Matrix.Rotation(-bank,3,'Y')
    return lambda point: pivot+rotation@(V(point)-pivot)


def _shape_chest(actor,part,action):
    bend=_incline(action)
    waist=_CUT[action][0]
    hip=V((0,0,.9))
    points=batches[actor+'_'+part].vertices
    for i,point in enumerate(points):
        z=point[2]+.9
        if z<=waist: continue
        u=min(1,(z-waist)/.158)
        points[i]=tuple(V(point).lerp(bend(hip+V(point))-hip,u*u*(3-2*u)))


def _webbing(mat,points,width):
    """Flat tape, with the long edge kept parallel as it turns over a shoulder."""
    pts=list(map(V,points))
    across=V((1,0,0))
    rows=[]
    for i,p in enumerate(pts):
        along=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        normal=across.cross(along).normalized()
        across=along.cross(normal)
        rows.append([p+across*(u*width)+normal*v for u,v in
                     ((-.5,.002),(.5,.002),(.5,-.002),(-.5,-.002))])
    strip(mat,rows,4,False,True)
    for i in (0,1):
        path(mat,[row[i] for row in rows],.0016,5)


def _pack(cloth,edge):
    for s in (-1,1):
        _webbing(edge,[(s*.13,.165,1.05),(s*.136,.132,1.32),(s*.115,.076,1.398),
                       (s*.105,0,1.428),(s*.117,-.081,1.391),(s*.123,-.119,1.338),
                       (s*.135,-.14,1.253),(s*.158,-.122,1.165),(s*.19,-.065,1.075),
                       (s*.201,.033,1.043),(s*.12,.184,.975)],.046)
        box('#353330',(s*.144,-.138,1.211),(.049,.014,.026),s*.32)
        box(edge,(s*.144,-.145,1.211),(.032,.009,.01),s*.32)
    with group(None,(0,.217,0)):
        drape(cloth,[(.913,.117,.052,0),(.942,.153,.091,0),(1.032,.157,.102,0),(1.234,.151,.085,0),(1.296,.135,.063,0),(1.318,.094,.044,0)],7,.003)
        ball(edge,(0,.09,1.016),(.132,.042,.087),20,9)
        path(edge,[(-.132,0,1.174),(-.116,.029,1.295),(0,.046,1.333),(.116,.029,1.295),(.132,0,1.174)],.005,7)
        path('#3a3532',[(-.048,0,1.304),(-.025,0,1.362),(.025,0,1.362),(.048,0,1.304)],.009,7)
        for s in (-1,1):
            path('#363537',[(s*.114,.065,.987),(s*.115,.09,1.043),(s*.082,.113,1.072),
                            (s*.048,.121,1.08),(0,.122,1.082)],.004,6)
        path('#be9964',[(.049,.123,1.08),(.06,.137,1.061),(.059,.14,1.043)],.004,6)
        box('#986f47',(0,.094,1.209),(.06,.008,.032))
        for x in (-.023,.023):
            rod('#e9c88a',(x,.098,1.21),(x,.1,1.21),.0026,n=8)
        ball('jade',(.156,.021,1.048),(.041,.038,.099),12,8)
        rod('white',(.156,.021,1.112),(.156,.021,1.162),.027,n=10)


def _sling(cloth,edge):
    _webbing(edge,[(.108,.099,1.351),(.109,.046,1.417),(.102,0,1.426),
                   (.087,-.093,1.38),(.041,-.145,1.298),(0,-.166,1.236),
                   (-.055,-.154,1.155),(-.111,-.117,1.074),(-.176,-.059,1.004)],.037)
    _webbing(edge,[(.108,.099,1.351),(.052,.144,1.243),(-.04,.147,1.131),
                   (-.128,.113,1.044),(-.193,.041,.976)],.037)
    with group(None,(-.137,-.103,0),-.68):
        drape(cloth,[(.837,.094,.036,0),(.858,.122,.051,0),(.951,.13,.06,0),
                     (.996,.119,.053,0),(1.016,.073,.036,0)],5,.002)
        path(edge,[(-.112,-.023,.957),(-.083,-.052,.94),(0,-.063,.926),
                   (.083,-.052,.94),(.112,-.023,.957)],.004,6)
        box('#b99868',(0,-.065,.94),(.025,.008,.033))


def _phone(center,live,direct):
    x,y,z=center
    if live:
        # Offset monopod with a pivoting shoe: the display faces the performer's
        # eyes, not straight back along the pole. The fist closes on the grip.
        top=V((x+.047,y-.264,z+.231))
        center=V(center)
        axis=(top-center).normalized()
        rod('#343434',center-axis*.108,center+axis*.06,.018,n=16)
        rod('#313238',center+axis*.06,top,.009,n=12)
        rod('#82888a',center+axis*.063,center+axis*.213,.012,n=12)
        for t in (-.104,.054,.204):
            rod('#17191b',center+axis*t,center+axis*(t+.012),.019 if t<.1 else .014,n=14)
        ball('#24252a',top,(.026,.024,.023),16,9)
        x,y,z=top
        z+=.114
        yaw=atan2(x,-y)
    else:
        z+=.043
        y-=.01
        yaw=-.123 if direct else 0
    with group(None,(x,y,z),yaw):
        if live:
            for mat,d,r in (('#292d30',-.008,.013),('white',.001,.01)):
                path(mat,[(.12*sin(j*tau/56),d,.12*cos(j*tau/56)) for j in range(57)],r,10)
            beam('#353638',(0,-.016,-.112),(0,-.016,-.025),.016)
            box('#303135',(0,-.016,-.026),(.099,.016,.019))
            for s in (-1,1):
                box('#303135',(s*.042,-.002,-.026),(.009,.023,.024))
            rod('#626260',(.084,0,.085),(.112,0,.111),.007,n=10)
            ball('#413d3c',(.117,0,.116),(.023,.034,.025),14,8)
            path('#242529',[(.105,-.01,.105),(.074,-.024,.052),(.064,-.022,-.069),
                            (.032,-.013,-.093),(0,0,-.077)],.0022,6)
        box('#252a31',(0,0,0),(.078,.012,.155))
        box('#7f9898',(0,.0065,0),(.071,.002,.145))
        box('#51565e',(-.014,-.007,.052),(.042,.004,.044))
        for u,v in ((-.024,.062),(-.024,.042),(-.005,.051)):
            for mat,d,r in (('#b2b6b3',-.011,.009),('#151927',-.012,.007),('#365772',-.013,.004)):
                rod(mat,(u,d+.002,v),(u,d,v),r,n=14)
        rod('paper',(-.005,-.009,.066),(-.005,-.011,.066),.003,n=10)
        rod('white',(0,.007,-.052),(0,.009,-.052),.01,n=12)
        if live: rod('#e44232',(0,.009,-.052),(0,.01,-.052),.008,n=12)


def _fan(p,axis):
    # The handle rises inwards, with the silk oblique to the sitter. Only
    # the silk and handle share the inclination; the tassel hangs free.
    center,up=V(p),V(axis).normalized()
    normal=up.cross(V((.52,-.85,0))).cross(up).normalized()
    across=up.cross(normal)
    def point(x,z,d=0):
        return center+across*x+up*z+normal*d
    rod('darkWood',point(0,-.065),point(0,.177),.006,n=8)
    tip=point(0,-.065)
    path('gold',[tip,tip+V((-.01,0,-.025)),tip+V((-.015,0,-.078))],.002,5)
    path('wine',[tip+V((-.015,0,-.077)),tip+V((-.024,0,-.15))],[.008,.012],9)
    arc=[point(.128*cos(tau*j/48),.233+.128*sin(tau*j/48)) for j in range(48)]
    mesh('silk',arc,[tuple(range(48))])
    path('gold',arc+arc[:1],.005,7)
    path('darkWood',[point(x,z,.003) for x,z in ((-.099,.177),(-.041,.194),(-.008,.25),(.063,.306))],[.005,.003,.002,.001],5)
    for j in range(8):
        a=2.4*j
        ball('peach',point(.025+.047*sin(a),.26+.039*cos(a),.005),(.011,.007,.009),8,4)


def _parasol(p):
    x,y,z=p
    top=z+.73
    rod('darkWood',(x,y,z-.184),(x,y,top+.046),.009,n=10)
    ring('gold',(x,y,top),[(.028,0),(.023,.04),(.008,.06),(0,.062)],18)
    for i in range(32):
        a=i*tau/32
        def point(u,r):
            return (x+r*sin(u),y+r*cos(u),top-.33*r-.18*r*r)
        rows=[]
        for r in (.013,.176,.392,.526,.55):
            rows.append([point(a+k*tau/96,r) for k in range(4)])
        faces=[(j,j+1,j+5,j+4) for j in range(16) if j%4!=3]
        mesh('paper' if i%2 else 'silk',[q for row in rows for q in row],faces,True)
        tip=point(a,.55)
        path('#a06f42',[point(a,r) for r in (.016,.176,.392,.526,.554)],.0035,5)
        rod('#a06f42',(x,y,top-.23),point(a,.296),.0028,n=5)
        path('wine',rows[-1],.003,5)
        if i%8==0: path('wine',[tip,(tip[0]+.014,tip[1],tip[2]-.089)],[.003,.005],6)


def _wicker(reed):
    # Split bamboo bends alternately in front of and behind the standing stakes.
    # The fine dark gaps open onto the inside lining rather than solid bands.
    n=32
    def wall(a,h,offset):
        r=.178+.049*h+.008*sin(pi*h)+offset
        return (r*cos(a),r*sin(a),-.8+.221*h)
    ring('#82552d',(0,0,-.824),[(0,0),(.159,0),(.171,.025),(.227,.249),
                                 (.212,.254),(.15,.038),(0,.038)],48)
    for i in range(n):
        a=tau*i/n
        path('#a47139',[wall(a,j/8,0) for j in range(9)],.0042,6)
    for j in range(18):
        rows=[]
        for h,lift in ((.03,-.001),(.12,.0006),(.8,.001),(.95,-.001)):
            rows.append([wall(tau*i/(4*n),(j+h)/18,.0055*cos(pi*(i/4+j))+lift)
                         for i in range(4*n)])
        dyes=('#926136','#947043','#b2864d','#a47139') if reed else ('#c99450','#d0a163','#bf894a','#cc9754')
        strip(dyes[j%4],rows,4*n)
    for z,r in ((-.801,.18),(-.578,.23),(-.564,.23)):
        ring('#946236',(0,0,z),[(r+.009*cos(a),.009*sin(a)) for a in
                                (tau*k/10 for k in range(11))],64)
    for i in range(n):
        a=tau*i/n
        for d in (-.013,.013):
            path('#d0a163',[(r*cos(a+d),r*sin(a+d),z) for r,z in
                            ((.22,-.581),(.222,-.558),(.231,-.553),(.24,-.562),
                             (.24,-.58),(.232,-.589),(.221,-.584))],.0025,5)


def _market_leaf(base,a,length,width,rise,colour):
    """Folded leaf with arched midrib, wavy margin and a hanging point."""
    along,across,up=V((cos(a),sin(a),0)),V((-sin(a),cos(a),0)),V((0,0,1))
    rows=[]
    for j in range(12):
        f=j/11
        center=base+along*(length*f)+up*(rise*f+.034*sin(pi*f))
        w=width*(.028+sin(pi*f)**.76)
        rows.append([center+across*(w*x)+up*(w*(.4*x*x+x*sin(a+5*f)*.53+.13*sin(21*f+x)))
                     for x in (1,.5,0,-.5,-1)])
    strip_rows=[p for row in rows for p in row]
    mesh(colour,strip_rows,[(i,i+1,i+6,i+5) for i in range(55) if i%5!=4],True)
    path('leafLight',[row[2] for row in rows],.00085,4)


def _citrus():
    rng=Random(309)
    # Flattened, uneven mandarins; the calyx sits inside a ring of
    # dimples. Two offset courses of fruit support the loose top layer.
    for layer,(count,r,z) in enumerate(((12,.169,-.562),(8,.11,-.522),(3,.047,-.479))):
        for j in range(count):
            a=tau*j/count+layer*.65
            center=V((r*cos(a),r*sin(a),z+rng.uniform(-.006,.006)))
            radius=rng.uniform(.042,.049)
            twist=rng.uniform(-.53,.53)
            axis=V((sin(twist)*cos(a),sin(twist)*sin(a),cos(twist)))
            u=V((-sin(a),cos(a),0))
            v=axis.cross(u)
            rows=[]
            for h,w in ((-.79,.015),(-.83,.32),(-.75,.61),(-.56,.82),(-.33,.97),
                        (-.1,1),(.16,.99),(.39,.91),(.57,.78),(.72,.57),(.765,.34),(.66,.11),(.63,.03)):
                row=[]
                for k in range(24):
                    q=tau*k/24
                    lobe=.017*sin(9*q+j)+.028*cos(3*q+2*h)+.011*sin(11*q+15*h)
                    row.append(center+radius*(axis*h+(u*cos(q)+v*sin(q))*(w+lobe*w)))
                rows.append(row)
            strip(rng.choice(('saffron','saffron','#b44626','mapleGold')),rows,24,caps=True)
            base=center+axis*(radius*.655)
            path('darkWood',[base,base+axis*.009,base+axis*.015+u*.004],[.0032,.0025,.0016],5)
            for k in range(5):
                q=k*tau/5
                tip=base+axis*.006+(u*cos(q)+v*sin(q))*.009
                path('leaf',[base,tip],[.003,.0006],4)
            if j%3==0:
                _market_leaf(base+axis*.012,a+1.8,.086,.019,-.024,'leafDark')
            # Small irregular russet lenticels interrupt the glossy silhouette.
            for k in range(14):
                q=rng.uniform(0,tau)
                h=rng.uniform(-.26,.33)
                w=1-.51*h*h+.017*sin(9*q+j)+.028*cos(3*q+2*h)+.011*sin(11*q+15*h)
                p=center+radius*(axis*h+(u*cos(q)+v*sin(q))*w)
                ball('#b2864d',p,(.0012,.0012,.0012),5,3)
    for i in range(13):
        q=tau*i/13
        _market_leaf(V((.145*cos(q),.145*sin(q),-.566)),q,.113,.03,-.028,'leaf')


def _apothecary():
    # The second itinerant vendor carries bundles of dried roots and
    # tightly corded bundles of cut herbs, not the fruit seller's wares.
    rng=Random(829)
    for j in range(7):
        a=j*tau/6
        r=.145 if j<6 else 0
        start=V((r*cos(a),r*sin(a),-.634))
        direction=V((.31*cos(a),.31*sin(a),1)).normalized()
        u=V((-sin(a),cos(a),0))
        v=direction.cross(u)
        if j%2:
            for k in range(19):
                angle=k*2.4
                base=start+(u*cos(angle)+v*sin(angle))*(.012*k**.5)
                end=base+direction*rng.uniform(.189,.235)
                path(('#a47139','#d0a163','#b2864d')[k%3],
                     [base,base.lerp(end,.58),end+u*.009,end+u*.004+v*.007],
                     [.007,.012,.008,.005],6)
            for h in (.104,.113,.121):
                path('wine',[start+direction*h+(u*cos(q)+v*sin(q))*.058
                             for q in (tau*i/24 for i in range(25))],.0036,5)
        else:
            for k in range(14):
                angle=k*2.4
                base=start+(u*cos(angle)+v*sin(angle))*(.012*k**.5)
                end=base+direction*rng.uniform(.123,.216)
                path('reed',[base,end],.003,5)
                _market_leaf(end,angle,rng.uniform(.048,.114),rng.uniform(.014,.027),
                             rng.uniform(.008,.093),('leaf','leafDark','willow')[k%3])
            for h in (.09,.1):
                path('#d0a163',[start+direction*h+(u*cos(q)+v*sin(q))*.049
                                for q in (tau*i/24 for i in range(25))],.004,5)


def _basket(actor,s):
    pivot=(.148,s*.838,1.327)
    with _part(actor,'load'+('F' if s<0 else 'B'),pivot),group(None,pivot):
        for k in range(4):
            a=tau*(k+.5)/4
            path('#947043',[(0,0,0),(.076*sin(a),.076*cos(a),-.178),(.231*sin(a),.231*cos(a),-.567)],.006,6)
        merchant=actor=='Song_Herbs'
        _wicker(merchant)
        if s<0:
            if merchant: _apothecary()
            else: _citrus()
            return
        # Li Song's itinerant merchant: a tall rack of smallwares above the
        # carrying basket, the wares tied to its crossbars rather than free-floating.
        if merchant:
            for x in (-.156,.156):
                for y in (-.146,.146):
                    rod('#926136',(x,y,-.62),(x,y,.308),.009,n=7)
            for z in (-.526,-.268,.016,.233):
                for s0 in (-1,1):
                    rod('#b2864d',(-.18,.146*s0,z),(.18,.146*s0,z),.009,n=7)
                    rod('#b2864d',(.156*s0,-.173,z),(.156*s0,.173,z),.009,n=7)
                for i in range(8):
                    rod('#ad824b',(-.159,-.144+i*.041,z),(.159,-.144+i*.041,z),.013,n=6)
            for j,col in enumerate(('jade','#a54e31','#d2bb92')):
                for k in (-1,1):
                    p=((j-1)*.097,.069*k,-.515)
                    ring(col,p,[(0,0),(.034,0),(.046,.034),(.042,.103),(.028,.132),(.019,.138),(.018,.157),(.023,.16),(.023,.169),(.014,.17),(.012,.149)],16)
                rod(('wine','ramie:#c6ab7a','indigo')[j],(-.142,-.082+.079*j,-.204),(.142,-.082+.079*j,-.204),.04,n=16)
                for s0 in (-1,1):
                    rod('#93724e',(s0*.102-.009,-.082+.079*j,-.204),(s0*.102+.009,-.082+.079*j,-.204),.043,n=12)
            for x in (-.075,.075):
                for j in range(4):
                    ring('paper',(x,0,.034+j*.027),[(.025,0),(.036,.01),(.069,.068),(.068,.072),(.063,.071),(.028,.019),(0,.019)],20)
            for j in range(5):
                x=.058*(j-2)
                path('wine',[(x,-.163,.237),(x,-.199,.18),(x,-.203,.144)],.003,5)
                ring('bronze',(x,-.203,.107),[(.02,0),(.025,.012),(.014,.047),(0,.048)],12)
            return
        for j in range(9):
            a=j*2.4
            r=.054*j**.5
            p=V((r*sin(a),r*cos(a),-.614))
            for i in range(8):
                q=a+i*2.4
                base=p+V((.031*cos(q),.031*sin(q),0))
                tip=base+V((.018*cos(q),.018*sin(q),.103+.021*sin(7*q)))
                path('paper',[base,tip],[.015,.009],7)
                _market_leaf(tip,q,.046+.032*cos(q),.026,.079+.048*sin(q*5),
                             ('leaf','willow','leafDark')[i%3])


def _pole(actor):
    with _part(actor,'pole',(.148,0,1.43)):
        path('#ae7941',[(.148,.042*i,1.43-.103*(i/20)**2) for i in range(-21,22)],.021,10)
        for s in (-1,1):
            for j in range(4):
                y=s*(.807+.014*j)
                rod('#59422c',(.148,y,1.329),(.148,y+s*.009,1.328),.026,n=10)
    for s in (-1,1): _basket(actor,s)


def _swallow():
    # The towing knot is at the pivot. All dye bands follow the same bowed
    # silk surface; the pale flight feathers fan out below a dark leading edge.
    ink,cream,red,teal,ochre='#182731','#fff0c9','#cf402e','#267c77','#f4b350'
    def silk(x,z,paint=0):
        return (x,.135+.36*x*x+.109*z*z-paint,z)
    def panel(mat,rows):
        n=len(rows[0])
        mesh(mat,[p for row in rows for p in row],
             [(i,i+1,i+1+n,i+n) for j in range(len(rows)-1)
              for i in range(j*n,j*n+n-1)],True)
    def oval(mat,x,z,w,h,angle,depth):
        points=[silk(x,z,depth)]
        for i in range(24):
            u,v=w*cos(i*tau/24),h*sin(i*tau/24)
            points.append(silk(x+u*cos(angle)-v*sin(angle),z+v*cos(angle)+u*sin(angle),depth))
        mesh(mat,points,[(0,i+1,(i+1)%24+1) for i in range(24)],True)

    tips=[]
    for s in (-1,1):
        def wing(u,v,paint=0):
            # The upper spar sweeps up and then rounds down into the wingtip.
            x=.102+.624*sin(u*pi*.5)
            top=.233+.091*sin(u*pi*.77)-.086*u**6
            bottom=-.105+.026*u+.269*u**3-.009*sin(12*pi*u)**2
            return silk(s*x,bottom+(top-bottom)*v,paint)
        stations=range(49) if s>0 else range(48,-1,-1)
        for mat,lo,hi in ((ink,0,.035),(cream,.035,.42),(ochre,.42,.466),
                          (teal,.466,.55),(ink,.55,.95),(red,.95,1)):
            panel(mat,[[wing(i/48,v) for i in stations] for v in (lo,hi)])
        for j in range(13):
            path(ink,[wing(j/12*(1-v*.27),v,.002) for v in (0,.23,.44,.57)],
                 [.0028,.004,.006,.009],6)
        for v in (0,1):
            path(ink,[wing(i/48,v) for i in stations],.006,7)
            path('#be8b4e',[wing(i/48,v,-.006) for i in stations],.004,6)
        # Paired red carp and golden rice ears, the Hangzhou fish-and-rice motif.
        oval(ochre,s*.35,.157,.16,.085,s*.17,.005)
        oval(red,s*.35,.157,.151,.075,s*.17,.007)
        for d in (-1,1):
            oval(red,s*.536,.19+d*.033,.078,.025,s*(.15+d*.49),.006)
        for j in range(4):
            for k in range(3):
                oval(ochre,s*(.336+.036*j),.118+.034*k+.006*j,.012,.005,s*.16,.009)
        oval(cream,s*.253,.158,.023,.024,0,.01)
        oval(ink,s*.249,.161,.013,.014,0,.012)
        for j in range(7):
            oval(ochre,s*(.24+j*.044),.249+.031*sin(.36*j),.018,.006,s*.47,.005)

        def fork(u,v):
            x=u*(.116+.387*v)
            z=-.086-.022*u-v*(.199+.203*u)
            return silk(s*x,z)
        columns=range(17) if s>0 else range(16,-1,-1)
        for mat,lo,hi in ((red,0,.2),(ochre,.2,.26),(teal,.26,.49),
                          (ink,.49,.54),(cream,.54,.64),(red,.64,.94),(ink,.94,1)):
            panel(mat,[[fork(i/16,v) for i in columns] for v in (hi,lo)])
        for u in (.25,.5,.75,1):
            path(ink,[fork(u,j/12) for j in range(13)],.005 if u in (0,1) else .002,6)
        tips.append(fork(1,1))
        path('#c39257',[fork(1,j/12) for j in range(13)],.004,6)
        rod('#b59567',(0,0,0),wing(0,.83),.002,n=5)

    oval(ink,0,.143,.151,.295,0,.009)
    oval(cream,0,.059,.123,.181,0,.012)
    oval(red,0,.187,.106,.065,0,.016)
    for s in (-1,1):
        oval(ochre,.063*s,.314,.06,.071,-s*.44,.013)
        oval(cream,.064*s,.308,.049,.056,0,.016)
        oval(ink,.058*s,.308,.034,.042,0,.018)
        oval(cream,.047*s,.323,.009,.012,0,.02)
        for j in range(3):
            oval(teal,.058*s,.063-.039*j,.04,.013,s*.58,.017)
    mesh(ochre,[silk(x,z,.02) for x,z in ((0,.225),(.039,.283),(-.039,.283))],[(0,1,2)])
    path('#c39257',[silk(0,.43-.71*i/20,-.005) for i in range(21)],.005,6)
    rod('#b59567',(0,0,0),silk(0,-.207),.002,n=5)
    return tips


def _kite(actor):
    origin=(1.78,3.6,3.44)
    with group(actor+'_kite',origin):
        tips=_swallow()
    for s,label,tip in zip((-1,1),('L','R'),tips):
        with group(actor+'_tail'+label,V(origin)+V(tip)):
            ball('#c9974d',(0,0,0),(.015,.012,.014),10,6)
            # The silk turns edge-on and opens out again as it trails downwind.
            rows=[]
            for i in range(49):
                t=i/48
                a=6.4*t+.48*s
                x=s*(.162*t+.076*sin(8*t))+.07*sin(11*t)
                y=.62*t*t+.06*sin(8*t)
                z=-.889*t+.035*sin(7*t)
                rows.append([(x+d*cos(a),y+d*sin(a),z+.008*sin(a)*k)
                             for k,d in enumerate((-.024,-.016,.016,.024))])
            for j,color in enumerate(('saffron','#da452e' if s<0 else '#1f9591','paper')):
                mesh(color,[p for row in rows for p in row[j:j+2]],
                     [(k,k+2,k+3,k+1) for k in range(0,96,2)],True)
    # The runtime bends this unit-length line between reel and flying bridle.
    with group(actor+'_line',(.252,-.437,1.595)):
        path('#77624a',[(0,0,i/32) for i in range(33)],.004,5)


def _arm(actor,s,action,kind,cloth,edge,skin,build):
    shoulder=(s*.18*build,0,1.334)
    if action in _CUT:
        shoulder=_incline(action)(shoulder)
    elbow=(s*.217*build,.025,1.039)
    wrist=(s*.227*build,-.068,.799)
    grip=reach=None
    axis=(0,0,1)
    prop=action if s>0 else ''
    if action=='fan':
        if s>0:
            elbow,wrist,reach=(.493,-.073,1.192),(.729,-.172,1.15),(.83,-.26,-.5)
        else:
            elbow,wrist,grip=(-.36,-.149,1.294),(-.418,-.296,1.49),(-.405,-.349,1.547)
            axis=(.579,-.214,.787)
        prop='fan' if s<0 else ''
    elif action=='shade':
        if s>0:
            elbow,wrist,grip=(.212,-.222,1.139),(.157,-.385,1.327),(.135,-.431,1.382)
        else:
            elbow,wrist,reach=(-.299,-.161,1.025),(-.452,-.359,.967),(-.795,-.577,.19)
            prop='rain'
    elif prop=='live':
        elbow,wrist,grip=(.273,-.247,1.227),(.249,-.465,1.273),(.238,-.533,1.298)
        axis=(.047,-.264,.231)
    elif prop=='snap':
        elbow,wrist,grip=(.251,-.246,1.229),(.14,-.413,1.402),(.11,-.462,1.459)
        if actor=='Today_Photo':
            elbow,wrist,grip=(.326,-.215,1.352),(.312,-.391,1.533),(.293,-.451,1.579)
    elif actor=='Today_Photo':
        # Palm out, guiding the two sitters inward with the free hand.
        elbow,wrist,reach=(-.433,-.106,1.317),(-.542,-.246,1.493),(-.38,-.59,.72)
    elif s<0 and action=='snap':
        elbow,wrist,reach=(-.168,-.232,1.174),(-.018,-.388,1.33),(.69,-.45,.68)
    elif s<0 and action=='watch' and kind=='hanfu':
        elbow,wrist,reach=(-.239,-.1,1.075),(-.126,-.297,1.152),(.773,-.261,.149)
    elif s<0 and action in ('live','wave'):
        elbow,wrist,reach=(-.394,-.088,1.184),(-.472,-.214,1.399),(-.128,-.16,1)
    elif prop=='carry':
        offset=_incline(action)((.148,0,1.43))-V((.148,0,1.43))
        elbow,wrist,grip=(.267,-.254,1.237),offset+V((.199,-.334,1.385)),offset+V((.148,-.382,1.409))
        axis=(0,-1,0)
    elif action=='carry':
        elbow,wrist=(-.29*build,.036,1.024),(-.318*build,-.093,.805)
    elif prop=='fly':
        elbow,wrist,grip=(.347,-.208,1.382),(.282,-.392,1.534),(.252,-.437,1.595)
    elif action=='ride':
        elbow,wrist,grip=(s*.234+.02,-.096+.031*s,1.067-.014*s),(s*.142,-.311,1.097),(s*.125,-.378,1.101)
        axis=(-s*.093,.19,.183)
    elif action in ('fly','chase'):
        elbow,wrist=(s*.224,.132,1.072),(s*.243,-.104,.972)
    label='R' if s>0 else 'L'
    with _part(actor,'arm'+label,shoulder):
        sleeve(kind,cloth,edge,shoulder,elbow,wrist,False)
    with _part(actor,'wrist'+label,elbow):
        sleeve(kind,cloth,edge,shoulder,elbow,wrist,True)
        hand(skin,s,elbow,wrist,grip,axis,reach,action if action in ('fly','chase') else prop)
        if prop=='fan':
            _fan(grip,axis)
            tube('jade',elbow,wrist,[(.96,.042),(.982,.045),(1.01,.042)],24,0)
        if prop=='shade': _parasol(grip)
        if prop in ('snap','live'): _phone(grip,prop=='live',actor=='Today_Photo')
        if action=='live' and s<0:
            tube('#a55c47',elbow,wrist,[(.906,.057),(.928,.057),(.984,.051)],24,.0006)
            p=V(elbow).lerp(V(wrist),.945)
            rod('#d2af77',p+V((0,-.048,0)),p+V((0,-.058,0)),.022,n=20)
            rod('#273033',p+V((0,-.058,0)),p+V((0,-.06,0)),.018,n=20)
        if prop=='fly':
            rod('darkWood',(grip[0],grip[1],grip[2]-.081),(grip[0],grip[1],grip[2]+.082),.013,n=10)
            ring('paper',grip,[(.038,.036),(.038,.066)],20)
            for z in (.035,.066): ring('darkWood',grip,[(0,z),(.055,z),(.055,z+.006),(0,z+.006)],20)


def _round_collar(cloth,edge,belt,build,skin,rider=False):
    # A closed round-necked tunic with a side fastening instead of a wrap.
    # Use the plain torso block, keeping the same armholes and neck joint.
    torso('round',cloth,edge,belt,build,skin)
    path(cloth,[(-.077,-.061,1.411),(-.108,-.082,1.365),(-.129,-.101,1.336),
                (-.147,-.12,1.251),(-.152,-.094,1.167),(-.155,-.063,1.044)],.003,6)
    for x,y,z in ((-.077,-.062,1.411),(-.129,-.102,1.336)):
        ball('bronze' if rider else belt,(x,y,z),(.008,.006,.007),10,6)
    drape(belt,[(.988,.19*build,.152,0),(.999,.191*build,.153,0),
                (1.027,.184*build,.148,0),(1.039,.181*build,.144,0)],7,.001)
    if rider:
        for j in range(16):
            a=tau*j/16
            box('#b99660',(.19*sin(a),-.152*cos(a),1.014),(.036,.009,.03),a)
    else:
        path(belt,[(.082,-.132,1.025),(.104,-.144,.989),(.095,-.158,.932),
                   (.128,-.148,.853)],[.017,.021,.014,.009],8)


def _person(actor,x,y,yaw,scale,build,look,hair,kind,action,palette,pack=False):
    child=look in ('boy','girl')
    modern=actor.startswith('Today') and kind!='hanfu'
    cloth,edge,belt,trousers=palette
    if kind=='coat':
        # Faded indigo, madder and ochre; the same undyed ramie lining
        # is visible at the turned cuffs and the bound neck.
        cloth={'Song_Fly':'ramie:#ae5944','Song_Chase':'ramie:#779083',
               'Song_Peel':'ramie:#607984','Song_Herbs':'ramie:#957959'}.get(actor,cloth)
        edge='ramie:#cbb998' if child else 'ramie:#b3a791'
    skin=LOOKS[look][1]
    with group(None,(x,y,_height(y)),yaw,scale):
        with _part(actor,'body',(0,0,.9)):
            if actor in ('Song_Chase','Song_Guest','Song_Sage','Song_Errand'):
                _round_collar(cloth,edge,belt,build,skin)
            else:
                torso(kind,cloth,edge,belt,build,skin,action)
            if pack: _pack(belt,edge)
            if actor in ('Today_Raj','Today_Ria','Today_Liz'): _sling(belt,edge)
        neck=(0,0,1.468 if child else 1.49)
        if action in _CUT:
            _shape_chest(actor,'body',action)
            neck=_incline(action)(neck)
        with group(actor+'_head',neck,0,1.194 if child else 1):
            with group(None,yaw=.343 if action=='live' else 0):
                face(look,hair)
        for s in (-1,1):
            _arm(actor,s,action,kind,cloth,edge,skin,build)
            label='R' if s>0 else 'L'
            for part,z in (('thigh',.9),('shin',.49),('foot',.08)):
                with group(actor+'_'+part+label,(s*.092*build,0,z)):
                    if part=='foot': shoe(modern,edge,s)
                    else: leg(part,trousers,edge,kind,build,s)
        if action=='carry':
            anchor=V((.148,0,1.43))
            with group(None,_incline(action)(anchor)-anchor): _pole(actor)
        if action=='fly': _kite(actor)


def _horse():
    from horse import mount
    actor='Song_Bay'
    mount(actor,_part)
    # Seat the rider between the pommels; feet remain braced in oval stirrups.
    with group(None,(0,0,.665)):
        cloth,edge='ramie:#4d6873','ramie:#d4c3a6'
        with _part(actor,'rider',(0,0,.9)):
            _round_collar(cloth,edge,'#453332',1,LOOKS['lin'][1],True)
            for s in (-1,1):
                hip=(s*.132,.027,.93)
                knee=(s*.35,-.226,.666)
                boot=(s*.362,-.12,.281)
                tube(cloth,hip,knee,[(0,.108),(.28,.135),(.83,.117),(1.08,.093)],24,.005)
                tube('#362b27',knee,boot,[(-.13,.081),(.28,.088),(.72,.063),(1,.054)],20)
                with group(None,boot): shoe(False,'black')
                # Broad tread under the ball of the foot, arched bow and leathers.
                box('bronze',(s*.362,-.223,.192),(.159,.083,.018))
                path('bronze',[(s*(.362+.076*cos(a)),-.223,.196+.193*sin(a)) for a in (pi*i/18 for i in range(19))],.009,7)
                path('#402620',[(s*.224,.017,.851),(s*.332,-.004,.7),
                                (s*.403,-.085,.553),(s*.362,-.223,.388)],.015,7)
        _shape_chest(actor,'rider','ride')
        with group(actor+'_head',_incline('ride')((0,0,1.49))): face('lin','futou')
        for s in (-1,1): _arm(actor,s,'ride','coat',cloth,edge,'skin',1)


def populate():
    yaw=causeways._alignment()[0][0][2]
    with group(None,(0,0,0),yaw):
        with group(None,(-1.876,3.19,_height(3.19))): _horse()
        # y is the actor's mark at the centre of their pass. Each lane has a single
        # direction of travel, with a clear sight line to Su at the eastern parapet.
        old=(
            ('Fly',.72,1.24,0,.716,.91,'girl','twins','coat','fly',('#b44e36','#f4d6a1','#623b32','#594847')),
            ('Chase',1.494,2.22,0,.663,.95,'boy','bun','coat','chase',('#759682','#f9e5be','#924631','#3e6472')),
            ('Peel',-.405,.38,0,1.004,1.04,'river','scarf','coat','carry',('#526f7c','#b9b09b','#554132','#474951')),
            ('Herbs',-.438,6.8,0,.963,1.1,'elder','straw','coat','carry',('#997955','#e1c795','#493a2e','#4e5b54')),
            ('Guest',-1.061,4.817,pi,.988,.974,'chen','knot','coat','stroll',('#969879','#efdfbe','#653e39','#725343')),
            ('Errand',.079,10.4,0,1.023,.992,'lin','scarf','coat','stroll',('#7d5747','#e5c6a2','#574631','#5c564b')),
            ('Mother',2.273,4.075,-.74,.944,.92,'mei','knot','hanfu','watch',('#879781','#f1debd','#94423a','#564635')),
            ('Sister',2.246,5.183,-1.54,.92,.929,'mei','bun','hanfu','watch',('#af735b','#deb69d','#6a4544','#4a413a')),
            ('Sage',-2.393,9.51,1.37,1.057,.957,'elder','futou','coat','watch',('#624f48','#c3b49a','#403127','#665c56')),
            ('Pupil',-2.407,8.47,2.22,.864,.925,'boy','bun','coat','watch',('#738b85','#d4caac','#48443a','#525651')),
            ('Leaf',1.335,12.22,0,.954,1.035,'chen','straw','coat','stroll',('#98774f','#d7c9a8','#59382f','#615e55')),
        )
        for name,x,y,a,scale,build,look,hair,kind,pose,colors in old:
            _person('Song_'+name,x,y,a,scale,build,look,hair,kind,pose,
                    tuple(('damask:' if kind=='hanfu' else 'ramie:')+c for c in colors))
        now=(
            ('Fan',-.545,1.04,-.191,.978,.922,'mei','phoenix','hanfu','fan',('#315e73','#f2e4cf','#a45236','#ebe0c9'),False),
            ('Shade',.873,1.453,-.463,.993,.937,'mei','pearls','hanfu','shade',('#69814d','#b7c698','#962e26','#788c5d'),False),
            ('Photo',-2.453,6.201,1.14,1.005,.984,'wei','cap','shell','snap',('#9d4e35','#302d2c','#566170','#373b3d'),True),
            ('Live',2.082,5.38,.72,.958,.95,'ada','curls','hood','live',('#e2bf99','#fff6eb','#955744','#3b5262'),False),
            ('Dana',-1.873,25.167,.02,1.012,.955,'eva','pony','puffer','stroll',('#dd9e9c','#efdbca','#727477','#434751'),True),
            ('Raj',-1.132,24.123,.02,1.083,1.125,'dev','crop','knit','stroll',('#2c4959','#dabe89','#303132','#afa28c'),False),
            ('Jian',2.356,10.433,-1.247,.989,1.019,'elder','crop','shell','snap',('#854f39','#514336','#5b4943','#48464a'),False),
            ('Min',2.193,11.698,-1.72,.947,.946,'mei','visor','puffer','watch',('#f4efe4','#826b65','#c0a385','#45616a'),True),
            ('Guide',-.317,6.824,0,1.061,1.065,'wei','crop','shell','wave',('#bf763e','#433628','#35525a','#41423e'),True),
            ('Theo',.489,7.391,0,1.036,.971,'dev','cap','hood','stroll',('#63816f','#d6d1bb','#3a3532','#333735'),True),
            ('Ria',1.23,8.109,0,.965,1.007,'ada','loose','knit','stroll',('#e8ddc4','#af5541','#302f2e','#786a57'),False),
            ('Lu',-2.538,12.241,1.148,.926,.914,'mei','pony','shell','snap',('#bd4343','#f5dbbc','#d0bc97','#4c5556'),False),
            ('Wei',-2.472,13.527,1.944,1.01,.95,'chen','visor','hood','watch',('#c4cfd1','#76705f','#50575e','#494b51'),True),
            ('Jun',-.93,9.4,pi,1.013,1.037,'lin','crop','shell','stroll',('#525443','#e0ddd1','#544235','#6a6961'),True),
            ('Liz',-1.53,9.71,pi,.969,.94,'eva','loose','puffer','stroll',('#e9dfc8','#964b3c','#936950','#55535c'),False),
            ('Yi',1.207,23.614,0,.927,.947,'mei','cap','knit','stroll',('#e3b781','#f8ddc1','#3e5141','#4d5c68'),False),
        )
        for name,x,y,a,scale,build,look,hair,kind,pose,colors,pack in now:
            _person('Today_'+name,x,y,a,scale,build,look,hair,kind,pose,
                    tuple(('damask:' if kind=='hanfu' else 'cloth:')+c for c in colors),pack)
