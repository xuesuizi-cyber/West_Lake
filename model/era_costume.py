"""Clothes cut in actor space, with -Y forward. Moving seams overlap at the pivots."""
from functools import cache
from math import cos, exp, sin, pi, tau
from random import Random

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import portrait
from geo import ball, mapped_mesh, mesh, path, ring, rod, strip
from materials import tile_size
from sleeves import _digit, _grasp, _open_hand, _palm


# Face scan, exposed skin, characteristic mass of hair, jaw width, nose projection.
LOOKS = {
    'mei': ('bai', '#e9bba3', 'hair', .98, 0),
    'lin': ('scholar', '#d7a37d', 'hair', .98, .001),
    'elder': ('guest', '#c59276', '#59514b', 1.03, .003),
    'chen': ('xu', '#d4a17f', 'hair', 1.04, 0),
    'river': ('boatman', '#b77f5e', '#2a211e', 1.05, -.002),
    'girl': ('girl', '#edbea5', '#2a211e', 1, 0),
    'boy': ('boy', '#d7a37d', 'hair', 1, 0),
    'ada': ('bai', '#804c38', '#261c1b', 1.12, -.002),
    'dev': ('xu', '#a36b4d', '#30231f', 1.08, .006),
    'eva': ('bai', '#ecc4af', '#ac7750', 1.03, .007),
    'wei': ('xu', '#deae8e', 'hair', .94, -.001),
}


@cache
def _scan(role):
    with np.load(portrait.CAST/(role+'.npz')) as source:
        return {key: source[key] for key in ('face','face_faces','face_uv','iris','iris_faces','iris_uv')}


@cache
def _features(look, role):
    _, _, _, width, nose = LOOKS[look]
    source = _scan(role)
    def shape(name):
        if width == 1 and nose == 0:
            return source[name]
        vertices = source[name].copy()
        x, y, z = vertices.T
        cheeks = np.exp(-((z-.075)/.054)**2)
        x *= 1+(width-1)*cheeks
        y -= nose*np.exp(-(x/.019)**2-((z-.083)/.026)**2)*np.clip(-y*14,0,1)
        return vertices
    pts = shape('face')
    return pts, shape('iris'), BVHTree.FromPolygons(pts.tolist(),source['face_faces'].tolist())


def _locks(look, style, surface):
    hair = LOOKS[look][2]
    rng = Random(look+style)
    bush = style == 'curls'
    long = style in ('loose','pony','pearls')
    covered=style in ('cap','visor','straw','scarf','futou')
    def strand(t, f, extra=0):
        start = .46-.82*(1-cos(t))+.045*cos(t*5)+.017*sin(13*t)
        if style == 'crop': start += .023+.081*cos(3*t+.6)
        if long: start-=.055*cos(4*t+.85)
        a = start+(pi/2-start)*f
        ray = V((sin(t)*cos(a),-cos(t)*cos(a),sin(a)))
        origin = V((0,.017,.14))
        hit = surface.ray_cast(origin+ray*.22,-ray)[0]
        if hit is None: hit = origin+ray*.088
        hit.x = max(-.077,min(.077,hit.x))
        drape = .006+(.031 if bush else .012)*sin(pi*f)+.002*cos(21*t+4*f)
        if covered:
            # Keep the hair tucked up under the brim, clear of the hat.
            p=hit+ray*(.002+extra)
            p.y=max(-.069,min(.096,p.y))
            p.z=min(.227,p.z)
            p.x=max(-.08,min(.08,p.x))
            return p
        return hit+ray*(drape+extra)+V((.012*f*f,.013*f,.009*f))
    # Comb guides follow the registered skull instead of assuming a spherical cap.
    n = 64
    rows = [[strand(tau*j/n,k/12) for j in range(n)] for k in range(13)]
    strip(hair, rows, n)
    accent = {'eva':'#c79b67','elder':'#948778','ada':'#43302a'}.get(look,'#3f332b')
    for j in range(67):
        t = tau*(j+rng.random())/67
        sweep=.52 if style=='crop' else .21
        path(accent if j%5==0 else hair,[strand(t+sweep*f,f,.0009) for f in (0,.08,.18,.29,.4,.55,.7,.85,1)], [.0006,.002,.002,.002,.002,.002,.002,.001,.0005],4)
    if bush:
        # Dense coils spring off the skin in the local scalp frame. Give
        # each lock its own pitch, radius and length, with finer tips.
        for i in range(224):
            t=i*2.4
            p=strand(t,rng.uniform(.01,.87))
            normal=(p-V((0,.017,.134))).normalized()
            u=V((cos(t),sin(t),0))
            v=normal.cross(u).normalized()
            size=rng.uniform(.006,.013)
            length=rng.uniform(.021,.046)
            curl=[]
            for j in range(16):
                f=j/15
                q=t+f*10.2
                curl.append(p+normal*(length*f-.009)+(u*cos(q)+v*sin(q))*size-V((.008,0,.013))*f*f)
            path(accent if i%8==0 else hair,curl,[size*(1.06-.89*(j/15)**3) for j in range(16)],5)
    if long:
        pony=style=='pony'
        if pony:
            ring('hair',(0,.104,.135),[(.027,-.016),(.03,-.006),(.028,.008),(.025,.013)],22)
        for j in range(65):
            q=j*2.4
            x=.077*cos(q)
            y=.017*sin(q)
            end=rng.uniform(-.34,-.205)-(.186 if style=='pearls' else 0)
            root=(x*.62,.073,.19)
            tie=(x*(.23 if pony else .94),.103+y,.135 if pony else .095)
            fall=[]
            for k in range(14):
                f=k/13
                width=.52 if pony else .98
                sway=.023*sin(6*f+.38*sin(q))+.008*cos(q+9*f)
                fall.append((x*width+sway,.128+y+.097*f+.014*sin(7*f+q*.23),.07+(end-.07)*f))
            path(accent if j%7==0 else hair,[root,tie,*fall],[.012,.012]+[.012*(1-.965*(j/13)**3) for j in range(14)],6)
        for s in (-1,1):
            for i in range(7):
                t=.92+.037*i
                p=strand(s*t,0)
                path(hair,[p,p+V((s*.01,.004,-.021)),(s*.074,-.041,.108),
                           (s*(.077-.002*i),-.046,.072-.008*i)], [.003,.003,.002,.00025],5)
    if style in ('knot','pearls','twins','bun'):
        for s in ((-1,1) if style=='twins' else (0,)):
            center = V((s*.069,.046,.205 if s else .25))
            r = .035 if s else .046
            ball(hair,center,(r,r*.89,r*1.12),20,12)
            for k in range(10):
                path(hair,[center+V((r*sin(a),r*.87*cos(a),.014*cos(a+k*.11)+.003*k-.015)) for a in (tau*i/20 for i in range(21))],.004,5)
            if s or style=='bun':
                ring('wine',center,[(r,-.012),(r+.003,-.005),(r,.002)],24)
                path('wine',[center,center+V((s*.021,.035,-.06)),center+V((s*.043,.056,-.14))],.005,5)
            else:
                rod('jade',(-.085,.056,.254),(.082,.056,.268),.004,n=8)
    if style in ('scarf','futou'):
        high = .137 if style=='futou' else .093
        turban='ramie:#29282b'
        rows=drape(turban,[(.147,.093,.115,.007),(.154,.099,.12,.007),(.174,.096,.119,.007),
                   (.201,.093,.111,.011),(.122+high,.081,.099,.016),(.147+high,.062,.065,.02),
                   (.159+high,.028,.038,.025)],7,.0028,48)
        for i in range(3):
            fold=[]
            for j,p in enumerate(rows[1]):
                a=tau*j/48
                fold.append((p[0],p[1],p[2]+.012*i+.013*sin(a+.53*i)))
            _welt(turban,fold,.006)
        for s in (-1,1):
            path('ramie:#363335',[(0,.107,.18),(.046*s,.137,.14),(.051*s,.158,.053),(.043*s,.178,-.031)], [.024,.019,.015,.009],8)
    if style == 'straw':
        ring('#b8874e',(0,.01,.148),[(0,.084),(.246,0),(.249,.007),(.062,.104),(0,.116)],58)
        for j in range(8):
            r = .05+j*.027
            ring('#86613c',(0,.01,.155+(.249-r)*.515),[(r,.001),(r+.004,0),(r+.004,.002),(r,.003)],48)
        for s in (-1,1): path('#664b39',[(s*.099,.001,.19),(s*.078,-.044,.045),(0,-.07,-.004)],.0025,5)
    if style in ('cap','visor'):
        cap='cloth:#343e4b'
        crown=drape(cap,[(.145,.092,.115,.006),(.156,.096,.117,.006),(.181,.098,.117,.006),
                    (.207,.093,.111,.008),(.231,.081,.091,.014),(.248,.06,.07,.015),
                    (.258,.031,.036,.015),(.261,.008,.01,.015)],6,.0014,48)
        for k in range(4,48,8):
            path(cap,[row[k] for row in crown],.0016,5)
        ball(cap,(0,.015,.261),(.009,.009,.005),10,5)
        brim=[]
        for j in range(8):
            f=j/7
            brim.append([(.089*s,-.088-.088*f+(.049+.009*f)*s*s,.16-.029*s*s-.008*f)
                         for s in (k/15 for k in range(-15,16))])
        _panel(cap,brim[::-1])
        path(cap,brim[-1],.0034,6)
        ball('white',(0,-.109,.192),(.012,.003,.009),10,5)
    if style == 'visor' or look=='dev':
        for s in (-1,1):
            ball('#292628',(s*.035,-.09,.121),(.031,.009,.022),16,8)
            path('#423531',[(s*.057,-.09,.133),(s*.076,-.048,.133),(s*.076,.029,.117)],.003,5)
        rod('#423531',(-.025,-.09,.13),(.025,-.09,.13),.003,n=6)


def face(look,style):
    if style == 'phoenix':
        portrait.head('bai')
    else:
        role = 'mei2' if look == 'mei' and style in ('pearls','knot','visor') else LOOKS[look][0]
        source = _scan(role)
        pts, eyes, surface = _features(look, role)
        atlas = look if look in ('ada','dev','eva','wei') else role
        mapped_mesh('portrait_'+atlas,pts,source['face_faces'],source['face_uv'])
        mapped_mesh('eye_'+role,eyes,source['iris_faces'],source['iris_uv'])
        _locks(look,style,surface)
    if style == 'pearls':
        # Loop of black hair around the jade comb, with a single spray at the ear.
        path('hair',[(.052*cos(t),.042+.018*sin(t),.247+.041*sin(t)) for t in
                     (j*tau/24 for j in range(25))],.016,10)
        ball('jade',(.004,.001,.254),(.027,.012,.023),18,10)
        for j in range(3):
            x,y,z=.079+.006*j,.011+.013*j,.181-.01*j
            rod('gold',(x,y,z),(x+.004,y,z-.074),.001,n=5)
            for k in range(4):
                ball('silk',(x+.001*k,y,z-.018*k),(.005,.005,.006),8,5)
            ball('jade',(x+.004,y,z-.076),(.005,.005,.01),10,6)
    if style == 'phoenix':
        for j in range(7):
            a = .47*j-1.41
            x,y,z = .084*sin(a),.04-.064*cos(a),.225+.034*cos(a)
            for k in range(5):
                b = tau*k/5
                ball('petal' if j%2 else 'paper',(x+.01*sin(b),y-.004,z+.01*cos(b)),(.008,.005,.008),8,5)
            ball('gold',(x,y-.011,z),(.006,.005,.006),8,5)
        for s in (-1,1):
            path('gold',[(s*.078,.023,.224),(s*.091,.012,.18),(s*.09,-.007,.088)],.001,5)
            for j in range(5): ball('silk',(s*.09,-.007,.09+j*.013),(.0035,.004,.005),8,4)
            ball('jade',(s*.09,-.007,.079),(.006,.006,.011),10,6)


def drape(mat, profile, folds=9, depth=.004, n=40, bias=0):
    """Courses (height, half width, half depth, fore/aft displacement)."""
    rows = []
    for j,(z,x,y,d) in enumerate(profile):
        p = j/(len(profile)-1)
        row = []
        for k in range(n):
            a = tau*k/n
            b = a*folds+bias+.64*sin(3*a+2*p)+.36*cos(5*p+a)
            tuck = depth*(sin(b)+.37*cos(b*2)+.45*cos(3*a+8*p))
            row.append(((x+tuck)*sin(a),d-(y+tuck)*cos(a),z+depth*.48*sin(3*a+5*p)))
        rows.append(row)
    strip(mat,rows,n,caps=True)
    return rows


# The two photo costumes have different patterns as well as different dyes.
_BLUE = 'damask:#315e73'
_IVORY = 'damask:#f2e4cf'
_MOSS = 'damask:#69814d'
_CELADON = 'damask:#b7c698'
_TEA = 'damask:#583b34'
_REED = 'damask:#c2b58a'
_JADE = 'damask:#344e3a'


def _panel(mat,rows):
    """Open cloth, measured along the warp and weft, without a closing face."""
    grid=np.asarray(rows,dtype=np.float32)
    m,n=grid.shape[:2]
    uv=np.zeros((m,n,2),dtype=np.float32)
    for axis in (0,1):
        step=np.linalg.norm(np.diff(grid,axis=axis),axis=2).mean(axis=1-axis)
        uv.swapaxes(0,axis)[1:,:,1-axis]=(np.cumsum(step)/tile_size(mat))[:,None]
    k=(np.arange(m-1)[:,None]*n+np.arange(n-1)).ravel()
    faces=k[:,None]+np.array([0,1,n+1,n])
    mapped_mesh(mat,grid.reshape(-1,3),faces,uv.reshape(-1,2)[faces])


def _welt(mat,row,r=.002):
    path(mat,row+row[:1],r,5)


def _bell(mat,a,b,axis,u,v,forearm,facing,n):
    """Hang both sides from the arm, turning the selvedge back inside the cuff."""
    moss=mat in (_MOSS,_CELADON)
    blue=mat in (_BLUE,_IVORY)
    if moss:
        mat=_REED if facing else _MOSS
    elif blue and facing:
        mat=_TEA
    phase=1.2 if a.x<0 else -.5
    train=(.445 if moss else .337) if forearm else (.126 if moss else .115)
    front=u.cross(V((0,0,1)))
    # Each facing shares its first course with the outer sleeve. Cloth hanging
    # below an elevated wrist is drawn back, not extruded along the arm axis.
    def course(t,inset=0):
        if forearm:
            radius=.084+.018*sin(pi*t)-.031*t
            # Silk gathers below the crook, with a lifted corner at the wrist.
            drop=.49+.46*t+.295*sin(pi*t)
        else:
            radius=.065+.029*t+.012*sin(pi*t)
            drop=max(0,t)**1.35
        center=a.lerp(b,t)
        if not forearm:
            shoulder=max(0,-t/.29)
            # Sink the sleeve head into the armhole instead of projecting
            # the full tube up past the clavicle on dropped shoulders.
            center.x-=.045*shoulder*(1 if a.x>0 else -1)*max(0,-axis.z)
            center.z-=.036*shoulder
            radius-=.047*shoulder**1.7
        elif t<0:
            # Round the elbow beneath the over-sleeve, including its underside.
            cap=-t/.245
            radius*=1-.8*cap**2
            drop*=1-.95*cap
        row=[]
        for k in range(n):
            q=tau*k/n
            x,y=cos(q),sin(q)
            w=(1-y)*.5
            trough=t+.17*x+.076*sin(2*q+phase)
            pleat=sin(25*trough+phase)*exp(-((trough-(.23 if forearm else .8))/.38)**2)
            cascade=sin(18*w+phase-4*t+.8*sin(8*t))
            fold=(.004+.006*w)*(sin(5*q+phase+2*t)+.58*sin(9*q-4*t)+1.15*pleat)
            r=radius+fold-inset
            p=center+u*(x*r*(1-.31*w*drop))+v*(y*r)
            p.z-=train*drop*w*(1+.046*cos(4*q+phase+t))
            p-=front*(w*drop*(.024+.095*axis.z))
            p+=u*((.018*cascade+.011*sin(10*t+phase))*drop*w)
            if forearm:
                p.z-=.019*x*x*drop*sin(12*t+phase+2*y)
                p+=front*(.038*w*w*sin(4*t+phase))
            row.append(p)
        return row

    join=.852 if forearm else .845
    if facing:
        rows=[course(join),course(join+.021),course(.925),course(.958),course(.952,.005),
              course(.889,.008)]
        strip(mat,rows,n)
        _welt('silk' if blue else 'gold',rows[1],.0026)
        _welt('gold',rows[3])
        if blue:
            # Silk scallops at the edge of the dark facing.
            lace=[]
            for j in range(n*2):
                f=.48+.385*cos(tau*j/8)
                i=j//2
                p=rows[1][i].lerp(rows[3][i],f)
                if j%2:
                    k=(i+1)%n
                    p=p.lerp(rows[1][k].lerp(rows[3][k],f),.5)
                lace.append(p+(u*cos(pi*j/n)+v*sin(pi*j/n))*.002)
            _welt(_IVORY,lace,.003)
        if forearm:
            lining=_JADE if moss else _IVORY if blue else mat
            recess=course(.49,.017)
            strip(lining,[rows[-1],course(.71,.012),recess],n)
            strip(_JADE if moss else _TEA,[recess,[a.lerp(b,.29)]],n)
            # A second, close-fitting cuff covers the wrist inside the bell.
            inner='damask:#8c3730' if moss else lining
            rings=[[a.lerp(b,t)+(u*cos(tau*k/n)+v*sin(tau*k/n))*r for k in range(n)]
                   for t,r in ((.31,.051),(.72,.042),(.87,.043),(.94,.039),(.93,.034),(.84,.033))]
            strip(inner,rings,n)
        return rows
    start=-.245 if forearm else -.29
    rows=[course(start+(join-start)*j/32) for j in range(33)]
    strip(mat,rows,n)
    strip(mat,[[sum(rows[0],V((0,0,0)))/n],rows[0]],n)
    return rows


def _arm_frame(a,b):
    axis=(b-a).normalized()
    u=V((0,0,1)).cross(axis)
    if u.length<.001: u=V((1,0,0))
    u.normalize()
    return axis,u,axis.cross(u)


def tube(mat,a,b,profile,n=24,fold=.003):
    a,b=V(a),V(b)
    _,u,v=_arm_frame(a,b)
    rows=[]
    for t,r in profile:
        center=a.lerp(b,t)
        row=[]
        for k in range(n):
            q=tau*k/n
            h=r+fold*(sin(q*7+4*t)+.5*cos(5*q-14*t))
            row.append(center+(u*cos(q)+v*sin(q))*h)
        rows.append(row)
    strip(mat,rows,n,caps=True)


def _ridge(d):
    # A turned fold has a rounded crown and an adjacent seam of contact.
    return exp(-d*d)-.66*exp(-((d-1.44)/.75)**2)


def sleeve(kind,cloth,edge,shoulder,elbow,wrist,forearm):
    shoulder,elbow,wrist=map(V,(shoulder,elbow,wrist))
    a,b=(elbow,wrist) if forearm else (shoulder,elbow)
    axis,u,v=_arm_frame(a,b)
    if kind=='hanfu':
        outer,trim=(edge,cloth) if forearm else (cloth,edge)
        n=72 if forearm else 56
        for facing,mat in enumerate((outer,trim)):
            _bell(mat,a,b,axis,u,v,forearm,facing,n)
        return

    # Resolve the inside bend on each sleeve in its own bind frame. Keep the
    # elbow cap full while the cloth concertinas on the short side of the arm.
    crook=((shoulder if forearm else wrist)-elbow).normalized()
    inside=(crook-axis*axis.dot(crook)).normalized()
    side=1 if shoulder.x>0 else -1
    quilt=kind=='puffer'
    linen=kind=='coat'
    ease={'puffer':.013,'hood':.004,'coat':.005,'knit':-.006}.get(kind,0)
    stations=([(-.206,.029),(-.17,.049),(-.116,.059),(-.066,.065),(0,.066),
               (.13,.065),(.31,.066),(.53,.057),(.72,.051),(.836,.052),(.906,.05),(.94,.038)]
              if forearm else
              [(-.256,.025),(-.225,.047),(-.168,.064),(-.09,.073),(.034,.078),
               (.17,.077),(.31,.073),(.51,.069),(.76,.063),(.91,.062),(1.018,.062),
               (1.086,.055),(1.151,.037),(1.176,.019)])
    if linen and not forearm:
        # Rounded sleeve head, its oblique seam buried inside the shoulder.
        stations=[(-.279,.014),(-.259,.033),(-.222,.048),(-.174,.059),
                  (-.113,.069),(-.042,.074),(.046,.076),(.154,.075),(.26,.073),
                  (.43,.069),(.58,.066),(.79,.063),(.919,.064),(1.021,.06),
                  (1.094,.051),(1.151,.034),(1.176,.018)]
    n=40 if linen else 36
    rows=[]
    for t,r in _courses(stations,.023 if linen else .029):
        center=a.lerp(b,t)
        if not forearm and linen:
            center.x-=side*.036*exp(-((t+.29)/.295)**2)
            center.z-=.012*exp(-((t+.28)/.26)**2)
        elif not forearm and t<0:
            center.x+=side*.16*t*max(0,-axis.z)
            center.z+=.069*t
        center.z-=(.007+ease*.5)*sin(pi*t)
        row=[]
        for k in range(n):
            q=tau*k/n
            normal=u*cos(q)+v*sin(q)
            pressure=.5+.5*normal.dot(inside)
            f=t if forearm else 1-t
            # Tension lines fan away from the elbow and from the cinched cuff.
            p=f+.115*sin(q+side*.52)+.044*cos(2*q+f*4)
            volume=.0036*sin(q*4+side*4*t)+.0024*cos(q*7-6*t)
            volume+=pressure*(.013*_ridge((p-.13)/.056)+.009*_ridge((p-.319)/.076))
            if forearm:
                volume+=.009*_ridge((t-.761+.088*cos(q*2+side))/.061)
                volume+=.007*_ridge((t-.863+.036*sin(q*3))/.048)
            else:
                volume+=.008*_ridge((t-.29+.18*cos(q-.46*side))/.09)
            if linen:
                # Long grain over the deltoid. Folds open toward the underside
                # of the elbow and turn obliquely into the gathered cuff.
                volume*=.37+.25*pressure
                volume+=.004*sin(5*q+2.6*t+side)*exp(-((t-.56)/.51)**2)
                if forearm:
                    volume+=.011*_ridge((t-.72+.127*sin(q+.68*side)+.021*cos(q*4))/.07)
                    volume+=.006*_ridge((t-.84+.051*cos(q*2+side))/.043)
                else:
                    volume+=.007*pressure*_ridge((t-.51+.2*cos(q+.77*side))/.093)
                    volume*=min(1,max(0,(t+.056)*3.2))
            if quilt:
                volume=.53*volume-.009*exp(-(sin(pi*(3*t+.08*cos(q+side)))/.31)**2)
            end=min(1,max(0,(.94-t if forearm else t+.22)*6))
            h=r+end*(ease+volume)
            p=center+normal*h
            if linen:
                p.z-=.009*max(0,-normal.z)*sin(pi*t)**2
            row.append(p)
        rows.append(row)
    strip(cloth,rows,n,caps=True)
    seam=min(range(n),key=lambda k:side*rows[len(rows)//2][k].x)
    path(cloth,[row[seam] for row in rows],.0014,4)
    if forearm and linen:
        # The outer sleeve folds over a narrower, visible undercuff.
        tube(cloth,a,b,[(.885,.051),(.907,.051),(.939,.045),(.959,.045),(.961,.04)],32,.0011)
        tube(edge,a,b,[(.934,.04),(.968,.039),(.982,.039),(.99,.036),(.973,.029)],32,.0007)
    elif forearm:
        cuff=cloth if kind in ('puffer','hood') else edge
        tube(cuff,a,b,[(.893,.049),(.905,.05),(.934,.045),(.976,.041),(.983,.037),(.967,.03)],32,.0013)


def _courses(stations,spacing):
    """Retain every cut station, refining long spans to resolve local folds."""
    yield stations[0]
    for a,b in zip(stations,stations[1:]):
        count=max(1,round((b[0]-a[0])/spacing))
        for i in range(1,count):
            yield tuple(x+(y-x)*i/count for x,y in zip(a,b))
        yield b


def _sprigs(rows,count,thread):
    """Pairs of satin-stitched leaves, following the pleats of a border."""
    verts,faces=[],[]
    n=len(rows[0])-1
    for j in range(count):
        for side in (-1,1):
            for i in range(6):
                f=i/5
                row=rows[i]
                for d in (-1,1):
                    u=(j+.5+side*(.035+.31*f)+d*(.012+.083*sin(pi*f)))/count*n
                    k=int(u)
                    p=V(row[k]).lerp(V(row[k+1]),u-k)
                    p+=V((p.x,p.y,0)).normalized()*.002
                    verts.append(p)
                if i:
                    k=len(verts)-4
                    faces.append((k,k+1,k+3,k+2))
    mesh(thread,verts,faces,True)


def _skirt(cloth,edge,belt,waist,build):
    blue,moss=cloth==_BLUE,cloth==_MOSS
    # A pale pleated skirt with a narrow embroidered apron, versus a long
    # wrapping green robe. Both hang farther behind than in front.
    ground='damask:#b6c7ce' if blue else cloth if moss else edge
    border=_TEA if blue else _JADE if moss else cloth
    n=216
    def row(z):
        t=(waist-z)/(waist-.04)
        width=.141*build+.11*t+(.124 if blue else .062)*t*t+.038*sin(pi*t)
        release=t*(1-t) if blue or moss else 0
        trail=(.024 if blue or moss else .085)*t*t
        sweep=(-.044 if moss else .057)*t*t
        pts=[]
        for k in range(n):
            a=tau*k/n
            # The weight-bearing leg straightens its pleats. Cloth catches
            # on the other knee, opening a fan of diagonal folds to the hem.
            knee=exp(-((t-.55)/.185)**2-12*(1-cos(a+.31)))
            p=(24 if blue else 15)*a+1.14*sin(4*a+2*t)+.9*sin(3*a-t)+1.32*t+.82*knee
            tension=.5+.5*cos(5*a+3*t)
            fold=(.005+.017*t)*(.84+.43*tension)*(sin(p)+.41*sin(2*p+.8)+.55*cos(7*a+3*t))
            r=width+fold+t*(.024*sin(3*a+2*t)+.038*knee+.009*sin(10*t+4*a))
            # The forward knee travels around the garment as the sitter
            # turns above planted feet. Release a broad gore from the sash,
            # narrowing towards the train rather than stretching the pleats.
            if release:
                r+=release*(.127+.185*max(0,cos(a+.26))**2)
            pts.append((r*sin(a)+sweep,trail-(.85*r+.009)*cos(a),
                        z+t**3*(.02*cos(a)+.009*sin(5*a)+.006*cos(9*a+1.3))))
        return pts

    hem=[row(z) for z in (.043,.052,.081,.094)]
    band=[hem[-1]]+[row(.094+.014*i) for i in range(1,6)]
    skirt=[band[-1]]+[row(.164+(waist-.164)*j/25) for j in range(1,26)]
    strip(_IVORY if blue else ground,hem,n)
    strip(border,band,n)
    if blue or moss:
        # Progressively darker dye at the foot, with the deepest shade
        # concentrated immediately above the woven border.
        tones=(('damask:#91a7b2','damask:#a0b5bf','damask:#adc0c8') if blue else
               ('damask:#465f41','damask:#536c46','damask:#60784a'))
        for mat,lo,hi in zip((*tones,ground),(0,2,5,9),(2,5,9,25)):
            strip(mat,skirt[lo:hi+1],n)
    else:
        strip(ground,skirt,n)
    _welt('gold',band[0])
    _welt('gold',band[-1],.003)
    _sprigs([r+r[:1] for r in band],32,'#d3bc88' if not blue else '#dcb99d')
    panel=[]
    for j,course in enumerate(skirt):
        f=j/(len(skirt)-1)
        start=(-8+2*f) if blue else (-21+26*f) if moss else (-20+12*f)
        span=15 if blue else 96 if moss else 42
        line=[]
        for i in range(span+1):
            q=start+i
            k=int(q//1)
            x,y,z=V(course[k%n]).lerp(V(course[(k+1)%n]),q-k)
            line.append((x*1.057,y*1.057-.008,z+.006+.009*sin(.1*i+3*f)))
        panel.append(line)
    _panel(belt if blue else cloth,panel)
    for i in (0,-1):
        path('gold' if blue else _REED if moss else edge,[r[i] for r in panel],.004,6)
    if blue:
        for j in range(0,24,5):
            _sprigs(panel[j:j+6],1,'#e6c69a')


def _vented_hem(cloth,top):
    """Two open skirts under the sash. Both slit edges turn back inside."""
    n=len(top)
    half=n//2
    for sign in (1,-1):
        start=-n//4 if sign==1 else n//4
        panel=[]
        for j in range(26):
            t=j/25
            row=[]
            for i in range(half+1):
                a=(i-half/2)*tau/n
                x,c=sin(a),cos(a)
                p=V(top[(start+i)%n])
                # Hang from the hip instead of drawing the fabric back in
                # below the seat. Travel ease is greatest over each thigh.
                part=max(0,(t-.29)/.71)
                gather=sin(10*a+sign*.42+1.6*t+.7*sin(3*a))
                fold=(.009*gather+.004*cos(17*a-1.4*t)+.005*sin(5*a+.8))*min(1,4*t)
                side=sign*x*(.035*sin(t*pi/2)+fold*c)
                reach=(.043*sin(pi*t*.61)+.016*t+fold)*c
                slit=.021*part**1.4*x**10
                z=.742+.008*sin(3*a+.5*sign)+.008*cos(5*a+1.7)+.025*x**8
                pos=V((p.x+side,p.y-sign*(reach+slit),p.z*(1-t)+z*t))
                row.append(pos)
            panel.append(row)
        _panel(cloth,panel[::-1])
        # A narrow self-facing, visible from below. No cap floating between
        # the legs, no front-to-back polygon bridging the vents.
        def inside(p):
            return p-V((p.x,p.y,0)).normalized()*.005
        bottom=panel[-1]
        _panel(cloth,[[inside(p)+V((0,0,.018)) for p in bottom],
                      [inside(p) for p in bottom],bottom])
        path(cloth,panel[-2],.0014,5)
        for i in (0,-1):
            rim=[row[i] for row in panel[7:]]
            path(cloth,rim,.0024,5)
            facing=[[p,inside(p),inside(p)+V((0,-sign*.014,0))] for p in rim]
            _panel(cloth,facing if i==0 else facing[::-1])
            path(cloth,[row[1 if i==0 else -2] for row in panel[7:]],.0013,5)


def _wrap(rows,waist,cloth,edge,belt,formal):
    blue,moss=cloth==_BLUE,cloth==_MOSS
    n=len(rows[0])
    # Surface coordinates on the front of the bodice. The underlap stops at
    # the crossing; the outer lapel continues around the wearer's right side.
    for side in (-1,1):
        lapel=[]
        for row in rows:
            z=row[0][2]
            if z<waist-.015 or (side<0 and z<1.257): continue
            a=side*(4.85*(z-1.253)+max(0,z-1.344)**2*55)
            if not formal:
                # Curve around the neck rather than projecting a straight
                # stripe over the slope from shoulder to sternum.
                a=side*(4.4*(z-1.248)+.45*max(0,(z-1.348)/.072)**2)
            radius=max(.069,-row[0][1])
            band=[]
            for k in range(9):
                q=(a+(k-4)*(.0068 if formal else .0039)/radius)*n/tau
                i=int(q//1)
                p=V(row[i%n]).lerp(V(row[(i+1)%n]),q-i)
                lift=(.006+.004*sin(pi*k/8)+.004*side if formal else
                      .0035+.0015*sin(pi*k/8)+.002*side)
                p+=V((p.x,p.y,0)).normalized()*lift
                band.append(p)
            lapel.append(band)
        _panel(belt if moss else edge,lapel)
        for i in (0,8):
            path(_REED if moss else _TEA if blue else edge,[r[i] for r in lapel],.006 if formal else .0018,6)
        if not formal:
            path(cloth,[r[1] for r in lapel],.001,4)
        if formal:
            path('gold',[r[1] for r in lapel],.0018,5)
            if blue:
                # Scalloped cutwork framing the white placket, with tiny
                # four-petal knotted flowers rather than painted dots.
                path(_TEA,[row[6 if i%4 in (1,2) else 7] for i,row in enumerate(lapel)],.0018,5)
                for p in lapel[1::3]:
                    center=p[4]+V((0,-.003,0))
                    for k in range(4):
                        a=k*pi*.5+.37
                        ball('silk',center+V((.007*sin(a),0,.007*cos(a))),(.005,.004,.005),8,5)
                    ball('gold',center+V((0,-.004,0)),(.004,.003,.004),8,5)

    w=max(max(p[0] for p in row) for row in rows if abs(row[0][2]-waist)<.041)+(.013 if formal else .007)
    d=max(-row[0][1] for row in rows if abs(row[0][2]-waist)<.041)+.016
    sash=drape(_IVORY if blue else belt,[(waist+h,w+r,d+r,0) for h,r in
               ((-.034,0),(-.028,.004),(-.018,.002),(-.009,.005),(.005,0),(.018,.003),(.031,.001))],8,.0018)
    if formal: _welt('gold',sash[1])
    x0=.075 if blue else -.055
    knot=V((x0,-d+.003,waist))
    if not formal:
        # A flat reef knot with doubled-back ends rather than tubular bows.
        for side in (-1,1):
            path(belt,[knot+V((.021*side*cos(a),-.018*sin(a),.011*sin(a+.5)))
                       for a in (pi*i/12 for i in range(13))],.009,7)
            tail=[]
            for j in range(23):
                t=j/22
                x=x0+side*(.01+.038*t)+.016*sin(5*t+side)*t
                y=-d-.012-.039*sin(2*t)-.032*t
                z=waist-.196*t*(1+.16*side)
                twist=.94*sin(4*t+.71*side)
                tail.append([(x+k*.003*cos(twist),y+.003*k*sin(twist)+.0003*k*k,
                              z+k*.0015*t) for k in range(-4,5)])
            _panel(belt,tail[::-1])
            for i in (0,-1):
                path(belt,[row[i] for row in tail],.0011,4)
        return
    ball(belt,knot,(.024,.019,.021),14,8)
    for s in (-1,1):
        loop=[knot+V((s*.058*sin(pi*f),-.018*sin(pi*f),.018*sin(tau*f))) for f in (j/10 for j in range(11))]
        path(belt,loop,.008,7)
        tail=[]
        length=.41 if blue else .67 if moss else .49
        for j in range(19):
            f=j/18
            z=waist-f*length*(1+.14*s)
            x=x0+s*(.024+.025*sin(pi*f))+.027*sin(5*f+s)*f
            y=-d-.021-.125*f-.024*sin(4*f)**2
            if blue or moss:
                t=(waist-z)/(waist-.04)
                y-=.247*t*(1-t)+(.114 if moss else .04)*t*t
            tail.append([(x+k*.007,y+.003*k*sin(6*f)+.003*k*k,z+.004*k*f) for k in range(-2,3)])
        _panel(belt,tail[::-1])
        path('gold',[r[0] for r in tail],.0017,5)


def _bodice(kind,cloth,levels,waist,build,action):
    """Grade the cut to a back, a rib cage and a compressed waist, not a lathe."""
    rows=[]
    quilt=kind=='puffer'
    short=kind in ('coat','round')
    tied=short or kind=='hanfu'
    pull={'fan':-.074,'shade':.026,'snap':.054,'live':-.038,'carry':.072,'fly':.083}.get(action,.012)
    low=levels[0][0]
    n=72
    for z,w,d,y in _courses(levels,.011):
        row=[]
        hip=exp(-((z-.925)/.085)**2)
        waistline=exp(-((z-waist)/.068)**2)
        chest=exp(-((z-1.246)/.082)**2)
        shoulder=exp(-((z-1.359)/.056)**2)
        for k in range(n):
            a=tau*k/n
            x,c=sin(a),cos(a)
            # The shoulders pull diagonally on the bias; folds flatten
            # beneath the sash and gather immediately above it.
            h=z-x*pull*(.28+shoulder*.29)
            p=8*a+1.2*sin(3*a+build*9)+4*(z-1)
            v=.005*sin(p)+.002*cos(2*p+2*z)
            v+=.009*_ridge((h-1.086-.041*sin(3*a+1.1))/.024)
            v+=.008*_ridge((h-1.145+.054*sin(2*a-.8))/.027)
            v+=.011*abs(x)*_ridge((h-1.25+.104*c)/.031)
            v+=.012*hip*_ridge((h-.936-.06*cos(a+2))/.024)
            if tied:
                v*=1-.8*waistline
            if short:
                v*=.64
                v+=.006*exp(-((z-1.128)/.074)**2)*sin(11*a+6*z+pull*32)
            if quilt:
                v*=.48
            # Broader through the upper back, hollower between the clavicles.
            v*=min(1,(1.45-z)*11)
            width=w+v+.017*shoulder-.005*waistline+.009*hip
            depth=d+v+.018*x*x+.008*hip
            # Leave ease over the nape and throat so the raised neckline
            # can turn over the edge of the undershirt without breaking it.
            depth+=.011*max(0,z-1.36)/.073
            depth+=chest*max(0,c)*(.01-.014*exp(-(x/.24)**2))
            seam=0 if tied else exp(-((z-low)/.14)**2)
            lift=seam*(.013*sin(3*a+.7)+.009*sin(a+build*11)+.017*x*x)
            if quilt:
                lift+=.018*x*x-.012*c+.007*sin(3*a+z*6)
            lift+=(max(0,z-1.315)/.118)**1.8*(.016-.04*max(c,0)**2)
            if short:
                width-=.013*shoulder
                lift-=.01*x*x*shoulder
                lift+=.012*max(0,(z-1.35)/.08)**2
            row.append((width*x+.006*chest,y-depth*c,z+lift))
        rows.append(row)
    strip(cloth,rows,n,caps=not short)
    if short:
        _vented_hem(cloth,rows[0])
        # Raised self-facing closes over the undershirt at the nape.
        lip=rows[-1]
        binding=[lip,[(x*.975,y*.975,z+.003) for x,y,z in lip],
                 [(x*.81,y*.81,z+.002) for x,y,z in lip],
                 [(x*.79,y*.79,z-.016) for x,y,z in lip]]
        strip(cloth,binding,n)
    return rows


def torso(kind, cloth, edge, belt, build, skin, action=''):
    formal=kind=='hanfu'
    modern=kind in ('hood','shell','knit','tee','puffer')
    waist=1.106 if cloth==_BLUE else 1.054 if formal else 1.021
    drape(skin,[(1.312,.121,.092,0),(1.372,.093,.076,.003),(1.405,.069,.06,.006),
                (1.429,.059,.055,.008),(1.462,.053,.052,.009),
                (1.502,.055,.057,.011),(1.543,.063,.065,.009)],0,0,40)
    if formal:
        _skirt(cloth,edge,belt,waist,build)
    low={'hood':.846,'knit':.852,'puffer':.795,'shell':.815,'tee':.84}.get(kind,.742)
    if kind=='puffer':
        levels=[]
        for i in range(6):
            for t in (0,.08,.24,.49,.72,.92):
                z=low+.092*(i+t)
                r=.182+.018*sin(t*pi)**.65+.019*cos((z-low)*11)
                levels.append((z,r*build,r*.785+.004,-.004))
    else:
        levels=[] if formal else [(low,.195*build,.147,.005),(low+.013,.199*build,.15,.005),
                (low+.044,.202*build,.149,.002),(.943,.193*build,.143,.004),
                (.968,.187*build,.14,.003),(.994,.18*build,.136,0),(1.01,.176*build,.132,0)]
        levels.extend([(1.023,.17*build,.129,0),(1.048,.164*build,.123,0),(1.075,.168*build,.124,0),
                (1.096,.172*build,.128,0),(1.116,.17*build,.124,-.003),(1.145,.179*build,.132,-.005),
                (1.177,.181*build,.137,-.007),(1.21,.187*build,.143,-.009),(1.237,.189*build,.145,-.009),
                (1.262,.192*build,.142,-.006),(1.287,.193*build,.135,-.002),(1.313,.194*build,.127,0),
                (1.338,.19*build,.12,.005)])
        if formal:
            levels=[(z,r-.012,d-.008,y) for z,r,d,y in levels if z>=waist-.035]
    levels.extend([(1.356,.183*build,.112,.005),(1.373,.169*build,.103,.006),
                   (1.389,.143*build,.094,.007),(1.403,.114*build,.084,.007),
                   (1.417,.09,.077,.008),(1.433,.067,.065,.008)])
    if kind in ('coat','round'):
        levels=[level for level in levels if level[0]>=.994]
    rows=_bodice(kind,cloth,levels,waist,build,action)
    if kind=='round':
        band=[]
        for row in rows[-4:]:
            band.append([(x*1.024,y*1.038,z+.002) for x,y,z in row])
        band.append([(x*.892,y*.884,z+.003) for x,y,z in band[-1]])
        strip(edge,band,len(rows[0]))
        _welt(edge,band[0],.002)
        _welt(cloth,band[1],.0011)
        return
    if not modern:
        _wrap(rows,waist,cloth,edge,belt,formal)
        return
    if kind in ('shell','hood','puffer'):
        opening=[V(row[0]) for row in rows]
        path(edge,opening,.003,6)
        for s in (-1,1):
            facing=[(row[0],row[s]) if s>0 else (row[s],row[0]) for row in rows]
            _panel(cloth,[[V(p)+V((0,-.002,0)) for p in band] for band in facing])
            path(cloth,[row[s] for row in rows],.0021,5)
        ziptop=opening[-4]
        path('#655951',[ziptop,ziptop+V((.005,-.01,-.028))],.006,6)
        for s in (-1,1):
            pocket=[]
            for row in rows:
                z=row[0][2]
                if .899<z<1.045:
                    u=5+41*(z-.899)
                    i=int(u)
                    pocket.append(V(row[s*i]).lerp(V(row[s*(i+1)]),u-i))
            path(cloth if kind=='puffer' else edge,pocket,.004,5)
            path(cloth,[p+V((s*.005,-.004,.005)) for p in pocket],.006,6)
        if kind=='puffer':
            drape(cloth,[(1.379,.121,.105,.007),(1.417,.114,.098,.01),
                         (1.448,.1,.084,.013),(1.451,.069,.072,.013)],7,.003)
        else:
            path(cloth,[(-.087,-.067,1.392),(-.121,.025,1.405),(-.109,.105,1.374),
                  (-.075,.143,1.322),(0,.164,1.279),(.075,.143,1.322),(.109,.105,1.374),
                  (.121,.025,1.405),(.087,-.067,1.392)], [.023,.039,.052,.059,.063,.059,.052,.039,.023],18)
        if kind=='hood':
            for s in (-1,1):
                path(edge,[(s*.08,-.078,1.414),(s*.073,-.129,1.333),(s*.061,-.16,1.226)],.003,5)
            _welt(cloth,rows[2],.004)
    if kind!='puffer':
        binding=[]
        for row in rows[-2:]:
            binding.append([(x*1.038,y*1.047,z+.002) for x,y,z in row])
        binding.append([(x*.956,y*.958,z+.006) for x,y,z in binding[-1]])
        binding.append([(x*.86,y*.86,z-.003) for x,y,z in binding[-1]])
        strip(edge if kind=='knit' else cloth,binding,len(rows[0]))
        _welt(cloth,binding[0],.002)
    _welt(cloth,rows[0],.003)
    if kind=='knit':
        for i in (2,4):
            _welt(edge,rows[i],.002)


def leg(part,cloth,edge,kind,build,side):
    # Each patella is split over two overlapping pieces. The upper edge
    # of the boot gaiter catches the fullness of the Song trousers.
    thigh=part=='thigh'
    modern=kind not in ('coat','hanfu')
    if thigh:
        levels=[(-.452,.035,.047,.002),(-.44,.052,.056,-.004),(-.416,.063,.069,-.008),
                (-.396,.065,.075,-.008),(-.364,.064,.073,-.004),(-.326,.068,.078,0),
                (-.285,.071,.086,.005),(-.219,.078,.098,.008),(-.148,.086,.108,.01),
                (-.084,.094,.114,.012),(-.035,.098,.121,.014),(.012,.096,.123,.017),
                (.056,.087,.104,.017),(.081,.074,.081,.013)]
    else:
        levels=[(-.426,.053,.057,-.008),(-.413,.053,.06,-.005),(-.393,.056,.062,.001),
                (-.354,.05,.056,.005),(-.302,.048,.056,.008),(-.258,.052,.061,.012),
                (-.205,.061,.072,.016),(-.147,.068,.081,.021),(-.116,.068,.079,.018),
                (-.089,.065,.071,.014),(-.054,.063,.068,.005),(-.025,.061,.065,-.004),
                (0,.061,.069,-.007),(.025,.054,.058,-.007),(.047,.04,.046,-.003)]
    rows=[]
    n=36
    for z,w,d,y in _courses(levels,.01):
        row=[]
        h=z+.41 if thigh else z
        for i in range(n):
            q=tau*i/n
            s,c=sin(q),cos(q)
            outside=s*side
            inner=exp(-((outside+.72)/.44)**2)
            # Inner quadriceps runs lower than the outside head. The inside
            # calf bulge sits just below the knee, opposite the shin ridge.
            muscle=.006*inner*exp(-((h-.093)/.06)**2)+.005*inner*exp(-((h+.135)/.05)**2)
            muscle+=.005*max(c,0)**12*exp(-((h+.189)/.12)**2)
            fold=.0022*sin(5*q+7*z+side)+.0016*cos(8*q-4*z)
            crease=h+.022*outside+.013*cos(2*q+side)
            fold+=(1-.54*c)*(.008*_ridge((crease+.049)/.019)+.007*_ridge((crease-.056)/.02))
            if thigh:
                fold+=.006*_ridge((z+.143+.035*sin(q*2+side))/.021)
                fold+=.005*_ridge((z+.093+.042*outside)/.024)
            else:
                fold+=.009*_ridge((z+.36+.017*sin(3*q+side))/.017)
                fold+=.007*_ridge((z+.396+.01*outside)/.015)
            if not modern:
                fold*=.83
                fold+=.009*(1-exp(-((h+.39)/.105)**2))
                fold+=.005*sin(7*q+side*h*5)*exp(-((h-.036)/.24)**2)
                fold+=.008*_ridge((h+.276+.024*sin(2*q+side))/.023)
            # Fullness ends under the hem. Take the outseam in toward the
            # seat so the lifted leg can rotate inside the overgarment.
            tuck=min(1,max(0,(h-(.135 if not modern else .29))/.123))
            take=(.067 if kind=='hanfu' else .046 if not modern else .023)*tuck
            bend=-.009*exp(-(h/.18)**2)+.004*exp(-((h+.219)/.108)**2)
            x=(w*(1+.65*(build-1))+muscle+fold-take*.6)*s+side*(bend-take*.45)
            row.append((x,y-(d+muscle+fold-take)*c,z))
        rows.append(row)
    strip(cloth,rows,n,caps=True)
    if modern:
        for i in (n//4,-n//4):
            path(cloth,[row[i] for row in rows],.0015,5)
        if not thigh:
            _welt(cloth,rows[1],.0025)
    elif not thigh:
        # Bias-cut puttees overlap like shingles. Tie them on the outer
        # calf, where neither the loose ends nor the knot rub the instep.
        wraps=[]
        for z,r in ((-.414,.058),(-.404,.062),(-.379,.064),(-.345,.065),
                    (-.313,.069),(-.294,.074),(-.288,.071)):
            wraps.append([(r*sin(a),-r*1.08*cos(a)+.003,z+.005*sin(a)) for a in (tau*i/n for i in range(n))])
        strip(cloth,wraps,n)
        bind=[]
        for j in range(127):
            f=j/126
            a=tau*3.5*f-pi/2
            r=.062+.011*f+.0018*sin(4*a+side)
            bind.append([(side*(r+dr)*sin(a),-(r+dr)*1.08*cos(a)+.003,
                          -.408+.108*f+.009*cos(a)+dz) for dr,dz in
                          ((.001,-.012),(.003,-.009),(.002,.002),(.001,.013))])
        _panel(cloth,bind[::-1] if side>0 else bind)
        path(cloth,[r[0] for r in bind],.002,5)
        path(edge,[r[-1] for r in bind[-36:]],.0017,5)
        path(cloth,[bind[-1][2],(side*.078,.009,-.31),(side*.084,.024,-.343),
                    (side*.08,.021,-.361)],[.009,.011,.006,.003],6)


def shoe(modern,edge,side=0):
    # A lasted shoe has a short narrow heel, medial arch and broad toe.
    # Roll the tread up under the toes, keeping the heel and ball grounded.
    outsole='white' if modern else '#574636'
    upper=edge if modern else '#292528'
    n=40
    def course(z,w,d,offset):
        row=[]
        for i in range(n):
            a=tau*i/n
            s,c=sin(a),cos(a)
            y=offset-d*c
            arch=exp(-((y+.023)/.046)**2)
            r=w*(1-.2*arch-.065*arch*max(0,-side*s)+.083*c)
            x=r*s*(1+.41*c*c)-side*y*.113
            lift=.013*max(0,(-y-.121)/.07)**2+.008*arch*max(0,-s*side)
            row.append((x,y,z+lift))
        return row
    sole=[course(*level) for level in ((-.08,.049,.131,-.054),(-.077,.054,.136,-.054),
          (-.071,.055,.137,-.054),(-.06,.055,.137,-.054),(-.057,.054,.136,-.054))]
    strip(outsole,sole,n,caps=True)
    _welt(upper,sole[2],.0015)
    rows=[sole[-1]]+[course(*level) for level in ((-.046,.055,.132,-.054),
          (-.034,.054,.127,-.053),(-.023,.052,.111,-.04),(-.011,.05,.091,-.022),
          (.001,.049,.079,-.012),(.019,.048,.067,-.004),(.037,.046,.056,0))]
    strip(upper,rows,n,caps=True)
    _welt(upper,rows[-1],.003)
    if modern:
        for s in (-1,1):
            path(outsole,[rows[j][s*i] for j,i in ((3,0),(3,2),(3,4),(2,6),(1,8))],.0018,5)
            path(upper,[row[s*4] for row in rows[3:]],.004,5)
        for i in range(3,6):
            for s in (-1,1):
                a=V(rows[i][s*4])
                b=V(rows[i+1][-s*4])
                m=V(rows[i][0]).lerp(V(rows[i+1][0]),.5)+V((0,-.004,.004))
                path(outsole,[a,m,b],.0023,5)
    else:
        path('#574636',[row[0] for row in rows[1:]],.002,5)


def _resting_hand(skin,nail,side,e,w,running):
    # A slightly ulnar wrist with progressive flexion. The index stays loose;
    # the ring and little fingers close farther into the palm on each swing.
    forward=(w-e).normalized()
    forward=(forward+V((-.12*side,-.06,-.23 if running else .04))).normalized()
    back=V((side,-.37,.04))
    back=(back-forward*back.dot(forward)).normalized()
    radial=forward.cross(back)*side
    knuckles=w+forward*78
    _palm(skin,e,w,knuckles,radial,back)
    for j,(h,length,size,bend) in enumerate(((27,75,9.4,.67),(9,82,9.7,.89),
                                            (-9,77,9,1.04),(-25,61,7.9,1.16))):
        base=knuckles+radial*h-forward*(2,0,4,11)[j]-back*(3,0,1,4)[j]
        pts=[base-forward*16,base]
        for fraction,a in ((.44,.32),(.32,1.13),(.24,1.65)):
            q=a*bend*(1.34 if running else 1)
            pts.append(pts[-1]+(forward*cos(q)-back*sin(q)+radial*(.059-.035*j))*(length*fraction))
        _digit(skin,nail,pts,back,size)
    thumb=[w+forward*f+radial*h-back*d for f,h,d in
           ((14,14,4),(30,28,9),(51,37,19),(67,39,29),(82,34,39))]
    _digit(skin,nail,thumb,radial,11.5)


def _phone_hand(skin,nail,elbow,wrist,center):
    # Right-hand camera grip. Four fingertips rest on the back plate
    # below the camera island; the thumb is free to tap the screen.
    up=V((0,0,1))
    back=V((1,0,0))
    knuckles=center+V((47,3,1))
    _palm(skin,elbow,wrist,knuckles,up,back)
    for i,(h,size,end) in enumerate(((32,9.3,-13),(12,9.6,-20),(-7,9,-15),(-25,7.8,1))):
        points=[(43,18,h),(47,1,h),(41,-20,h+2),(21,-25,h+3),(end,-25,h+4-i)]
        _digit(skin,nail,[center+V(p) for p in points],back,size)
    _digit(skin,nail,[wrist+up*9,center+V((33,43,2)),center+V((20,26,22)),
                      center+V((4,13,28)),center+V((-13,8,24))],up,11)


def hand(skin,side,elbow,wrist,grip=None,axis=(0,0,1),reach=None,prop=''):
    e,w=V(elbow)*1000,V(wrist)*1000
    nail={'#804c38':'#b77f5e','#a36b4d':'#c59276','#b77f5e':'#d4a17f',
          '#e9bba3':'#ecc4af','#ecc4af':'#edbea5'}.get(skin,'#e9bba3')
    if prop=='snap':
        _phone_hand(skin,nail,e,w,V(grip)*1000)
    elif grip is not None:
        up=V(axis).normalized()
        dorsal=up.cross(V((side,0,0))).cross(up).normalized()
        radius={'fan':7,'live':18,'shade':9,'fly':13,'carry':16}.get(prop,12)
        _grasp(skin,nail,e,w,side,V(grip)*1000,up,dorsal,radius,cup=False,umbrella=prop=='shade')
    elif prop=='rain':
        # Supinate the wrist to catch drops, fingers slightly cupped.
        _open_hand('walker',side,skin,nail,e,w,V(reach),(-.49,.856,.12),.29)
    elif reach:
        direction=V(reach)
        radial=(side*.86,-.26,.08) if direction.z>.55 else (-side*.21,-1,.13)
        _open_hand('walker',side,skin,nail,e,w,direction,radial,.23)
    else:
        _resting_hand(skin,nail,side,e,w,prop in ('fly','chase'))
