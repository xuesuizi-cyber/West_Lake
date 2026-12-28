"""Registered, clothed historical characters. All coordinates in head space, in metres."""
from pathlib import Path
from math import sin, cos, exp, pi, tau
from random import Random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geo import mesh, path, ball, rod, ring, strip, mapped_mesh

CAST=Path(__file__).resolve().parents[1]/'art/cast'


# Cheek projection, gonial breadth, chin projection, under-eye fullness
# (millimetres), and brow fibre pigmentation. The base scan keeps its own
# proportions; these soft-tissue adjustments don't move the neck or eye rig.
_RELIEF={
    'monk':(2.2,.19,2.0,1.23,('#453932','#60554b','#776e62','#948679')),
    'guest':(-.8,.6,1.8,1.39,('#776e62','#948679','#b2a99c','#4e4943')),
    'su':(1.2,1.3,1.4,.92,('#322821','#453932','#63564b')),
    'boatman':(-1.3,1.6,2.2,1.08,('#342d26','#453932','#60554b')),
    'bai':(.86,-.43,.32,.32,('#453932','#60554b','#362f2a')),
    'scholar':(-.68,.75,.93,.56,('#342d26','#362f2a','#453932')),
    'xu':(.23,-.2,1.05,.44,('#24201f','#342d26','#362f2a')),
}


def _relief(role,pts):
    cheek,jaw,chin,lid,_=_RELIEF[role]
    x,y,z=pts.T*1000
    a=np.abs(x)
    front=np.clip((-y-8)/44,0,1)
    def pad(u,v,w,h):
        return np.exp(-((a-u)/w)**2-((z-v)/h)**2)*front
    eye=113.6 if role=='bai' else 121.5
    # Let the lower lid turn out to the light and roll back into the
    # orbital furrow. Keep the canthi seated against the eye shell.
    curve=eye+.009*(a-30)**2+.055*(a-30)+.24*np.sign(x)
    orbit=np.exp(-((a-31)/15)**2)*front
    def band(drop,width):
        return orbit*np.exp(-((z-curve+drop)/width)**2)
    projection=lid*(band(8.6,3.6)-.51*band(13.5,2.8))
    projection+=.45*band(5,1.35)-.42*band(-8.8,1.6)
    projection+=(.72+lid*.54)*pad(33,eye+20,20,8)
    projection+=cheek*pad(44,83,20,22)+chin*pad(0,19,21,14)
    if role=='monk':
        # Soft jowl, cheek-to-lip fold and relaxed corners of a closed mouth.
        projection+=1.32*pad(41,45,14,20)-.89*pad(23+.41*(68-z),58,3.7,16)
        projection-=.76*pad(58,149,13,22)
        pts[:,2]+=.001*(.95+.23*np.sign(x))*pad(24,49,8,8)
    # Paired alar grooves, the columella, cupid's bow and the hollow below
    # the everted lower lip. The mouth line follows the actual fitted cast.
    mouth={'bai':41,'guest':52,'su':51,'boatman':46,'monk':48}.get(role,48)
    nose=mouth+29
    projection+=.74*pad(13,nose+1,5,5)-.72*pad(18,nose+2,2.3,6)
    projection+=.64*pad(0,nose-1,3,5)-.58*pad(9,nose-2,3.6,2.2)
    projection+=.52*pad(4,mouth+10,2.2,5)-.34*pad(0,mouth+10,2.2,6)
    projection+=.68*pad(6,mouth+4,7,2.7)+.8*pad(0,mouth-5,14,3.6)
    projection-=.66*pad(0,mouth-12,13,4)+.81*pad(23,mouth+2,3.3,3)
    # Unilateral levator tension, lateral cheek compression and a slight
    # nasal deviation keep the nose and lips from reading as a mirrored mask.
    lift,side={'bai':(1.58,-1),'guest':(1.22,1),'xu':(1.28,1),'scholar':(.38,-1),
               'monk':(.46,1),'boatman':(.66,-1),'su':(1.37,-1)}[role]
    smile=lift*(.73+.37*side*np.sign(x))
    projection+=smile*(.84*pad(34,mouth+24,12,12)-.51*pad(22+.37*(nose-z),mouth+15,3,15))
    pts[:,2]+=.001*smile*(pad(22,mouth+2,10,9)+.58*pad(35,eye-9,16,7))
    pts[:,0]+=.001*(jaw*np.sign(x)*pad(56,43,16,27)+.76*side*pad(0,nose+4,13,15))
    # Expose the concha from the front, projecting the helix and rolling
    # the lobule back into the jaw instead of making a straight cut-off.
    ear=np.clip((a-70)/9,0,1)**2*np.exp(-((z-104)/37)**4-((y-9)/25)**4)
    angle=.24 if role in ('monk','guest','xu') else .15
    pts[:,0]+=.001*ear*np.sign(x)*(angle*y+.96-1.8*np.exp(-((z-77)/9)**2))
    pts[:,1]-=.001*ear*(angle*(a-70)+1.7)
    pts[:,2]+=.001*ear*(.08*(z-104)+.74*np.sign(x))
    if role=='monk':
        pts[:,0]-=.0036*np.sign(x)*np.exp(-((a-66)/13)**2-((z-40)/21)**2-((y+27)/45)**2)
    # Ease the upper lid down over the limbus; vary the palpebral aperture
    # with cheek tension rather than uniformly scaling the whole eye socket.
    droop={'monk':.45,'bai':.88,'xu':.66,'scholar':.74,'boatman':.54,'su':.31,'guest':.26}[role]
    pts[:,2]-=.001*droop*band(-3.75,4.1)
    # Neck: mastoid to sternum, with a muted thyroid cartilage and two
    # horizontal flexion folds. Fade out above the existing collar boundary.
    neck=np.clip((z+83)/30,0,1)*np.clip((32-z)/36,0,1)*np.clip((y+63)/18,0,1)
    column=np.exp(-((a-36-.31*z)/8)**2)*neck
    projection+=2.65*column+neck*(2.9*pad(0,-21,10,11)-.56*pad(0,-32,30,2.7)-.43*pad(0,-42,33,2.6))
    pts[:,0]+=.001*np.sign(x)*(1.7*column-3.8*neck*np.clip((a-29)/17,0,1))
    pts[:,1]-=.001*projection
    if role in ('bai','xu'):
        _bridge_features(role,pts)


def _bridge_features(role,pts):
    # The two sitters share almost identical widths across the chin and jaw
    # in the source retarget. Sculpt around the bone before dressing the
    # overlying soft tissue. Keep the pinna, neck seam and eye rims fixed.
    x,y,z=pts.T*1000
    a=np.abs(x)
    side=np.sign(x)
    face=np.clip((-y+12)/46,0,1)
    jaw=face*np.clip((-y+z+8)/55,0,1)
    def pad(u,v,w,h):
        return np.exp(-((a-u)/w)**2-((z-v)/h)**2)
    if role=='xu':
        # Broad, low gonial angle and a squared, slightly bifid mental pad.
        dx=side*jaw*(6.1*pad(52,38,23,30)+4.5*pad(25,16,16,18))
        dx+=face*(1.45*pad(0,21,31,17)+.74*side*pad(13,78,9,10))
        dz=jaw*(1.86*pad(0,8,17,14)-2.1*pad(42,28,18,20))
        forward=jaw*(3.9*pad(8,19,19,13)-1.25*pad(0,17,3.7,5))
        # A leaner cheek plane and a firmer dorsal line. Ease off the
        # bilateral smile with one small residual pull on the +X corner.
        forward+=face*(1.92*pad(42,92,17,15)-2.41*pad(45,65,15,16)
                       +2.42*pad(1,99,8,18)+1.32*pad(15,138,19,6))
        dz+=face*((-2.59+.83*side)*pad(24,49,15,12)+.19*pad(0,49,8,7))
        dx+=face*(.83*pad(21,49,12,9)-1.12*pad(0,79,12,16))
        forward-=face*(1.16*pad(22,49,6,6)+.53*pad(9,54,13,5))
    else:
        # High full cheeks flowing into a shorter, rounder jaw. A slight
        # turn at the lower lip and a single dimple on the listening side.
        dx=side*jaw*(3.95*pad(39,36,24,24)+2.24*pad(53,74,17,22))
        dx-=face*(.86*pad(0,21,23,18)+.92*side*pad(12,70,7,9))
        dz=jaw*(4.26*pad(0,9,28,17)+.96*pad(23,27,23,18))
        forward=face*(3.12*pad(33,82,21,19)+1.53*pad(44,59,18,22)
                      -.93*pad(0,16,19,11)-1.1*pad(0,91,11,17))
        forward+=face*(.85*pad(0,37,13,4)-1.12*pad(27,44,3.3,4.8)*(x<0))
        dz+=face*((-1.49-1.06*side)*pad(23,42,14,11)+.54*pad(6,36,12,5))
        dx-=face*.74*pad(22,42,12,9)
    lobule=pad(81,78,8,8)*np.exp(-((y-5)/19)**2)
    pts[:,0]+=.001*(dx-1.94*side*lobule)
    pts[:,1]-=.001*forward
    pts[:,2]+=.001*(dz+1.82*lobule)


def _soften(pts,faces):
    # Relax only the low-density silhouette of the helix, lobule and neck;
    # leave the eyelids, nostrils and oral contact edges at their fitted depth.
    x,y,z=pts.T*1000
    ear=np.clip((abs(x)-72)/9,0,1)*np.exp(-((y-8)/26)**4-((z-104)/37)**6)
    neck=np.clip((-z-1)/21,0,1)*np.clip((z+86)/29,0,1)
    weight=.56*ear+.66*neck
    a,b=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
    active=weight[a]>.002
    a,b=a[active],b[active]
    selected,n=np.unique(a,return_counts=True)
    factor=(weight[selected]/n)[:,None]
    for _ in range(3):
        delta=pts[b]-pts[a]
        total=np.column_stack([np.bincount(a,weights=c)[selected] for c in delta.T])
        pts[selected]+=factor*total


def _eyes(role,data,pts):
    uv=data['iris_uv']
    if role in ('bai','xu'):
        # Small conjugate bias toward the other sitter on the bridge.
        # Each socket uses a 36 mm gate in half of a two-eye atlas.
        dx,dz=(1.2,.55) if role=='bai' else (-.54,-.57)
        uv-=(dx/72,dz/36)
    mapped_mesh('eye_'+role,data['iris'],data['iris_faces'],uv)
    mapped_mesh('cornea',data['cornea'],data['cornea_faces'],data['cornea_uv'])
    rng=Random('lashes-'+role)
    lady=role=='bai'
    for side,s in enumerate((-1,1)):
        for upper,key in ((True,'upper'),(False,'lower')):
            controls=pts[data[key][side]]
            # Chord-length Hermite interpolation keeps short corner edges
            # from bunching. Lashes and wetline use the same blink envelope.
            knots=np.r_[0,np.linalg.norm(np.diff(controls,axis=0),axis=1).cumsum()]
            knots/=knots[-1]
            tangent=np.gradient(controls,knots,axis=0)
            def rim(t):
                k=min(len(knots)-2,np.searchsorted(knots,t,side='right')-1)
                h=knots[k+1]-knots[k]
                f=(t-knots[k])/h
                p=controls[k]+(controls[k+1]-controls[k])*(f*f*(3-2*f))
                p+=h*f*(1-f)*((1-f)*tangent[k]-f*tangent[k+1])
                return Vector(p)
            wet=[rim(.018+.958*j/47) for j in range(48)]
            for p in wet:p.y-=.00009
            radius=.00024 if upper else .00019
            path('#50302a' if upper else '#b87868',wet,[radius*(.2+.8*sin(pi*j/47)) for j in range(48)],5)
            if not upper:
                # Fleshy caruncle contained in the medial commissure.
                root=rim(.052)
                ball('#a75d52',root,(.00137,.00065,.00068),14,8)
                path('#d39886',[p+Vector((0,-.00014,.00008)) for p in wet[3:38]],.000078,4)
            count=(97 if lady else 69) if upper else (44 if lady else 29)
            for j in range(count):
                t=.108+.84*(j+rng.random())/count
                root=rim(t)
                fan=(t-.42)*1.33+.09*sin(78*t)+rng.uniform(-.115,.115)
                length=(.0066 if lady else .0048)*rng.uniform(.68,1.16)*sin(pi*t)**.43
                if not upper:length*=.54
                curl=rng.uniform(.36,.8) if upper else -.85
                hair=[root+length*Vector((s*fan*f,-f*(1-.28*f),f*(curl*f-.2))) for f in (0,.4,.74,1)]
                thickness=rng.uniform(.000042,.000077)*(1 if upper else .64)
                path(rng.choice(_RELIEF[role][-1]) if not upper else '#302220',hair,
                     [thickness*.73,thickness,thickness*.65,.000011],3)


def _brows(role,surface):
    # Interpolate each sitter's arch from the same landmarks as the plate.
    # The inner fibres grow upward, then lie outwards and taper at the tail.
    rng=Random('brow-'+role)
    shades=_RELIEF[role][-1]
    with np.load(CAST/(role+'-anchors.npz')) as marks:
        base,target=marks['base'],marks['target']
    def frame(m):
        center=m[[468,473],:2].mean(axis=0)
        return center,np.array([m[473,0]-m[468,0],m[152,1]-center[1]])
    center,span=frame(base)
    origin,size=frame(target)
    aligned=(target[:,:2]-origin)*span/size+center
    points=(base[:,:2]*.14+aligned*.86-512)*[.00028125,-.00028125]+[0,.118]
    for s,ids in ((-1,[[70,63,105,66,107],[46,53,52,65,55]]),
                   (1,[[336,296,334,293,300],[285,295,282,283,276]])):
        arch=points[ids].mean(axis=0)
        root=arch[0 if s==1 else -1,0]
        span=s*np.ptp(arch[:,0])
        for _ in range(129 if role=='bai' else 181):
            t=rng.uniform(.035,.89)
            x=root+t*span
            wild=role in ('monk','guest','boatman','su') and rng.random()<.09
            rise=rng.uniform(.001,.0043)*(1-1.7*t)+(.0018 if wild else 0)
            length=rng.uniform(.0024,.0058)*(.5+t)*(1.52 if wild else 1)
            offset=rng.gauss(0,.00133)*(1.12-.52*t)
            strand=[]
            for f in (0,.48,1):
                u=x+s*f*length
                z=np.interp(u,*arch.T)+offset+rise*f
                p=surface.ray_cast((u,-.17,z),(0,1,0))[0]
                if p is None:break
                p.y-=.00009+.00045*sin(f*pi)+(.0014*f if wild else 0)
                strand.append(p)
            if len(strand)==3:
                path(rng.choice(shades),strand,[.000043,.000083,.000014],3)


def _facial_hair(role,surface,rng):
    # Moustache and sideburn roots are already on the cast skin atlas. Only add
    # dimensional flyaways, then grow the tapered beard below the actual jawline.
    if role not in ('su','guest','boatman'):return
    u=rng.uniform
    colors=['#1f1b17','#342d26','#453932','#362f2a','#24201f']
    if role=='guest':colors+=['#948679','#b2a99c','#d2cab6','#ad9e8b']
    elif role=='su':colors+=['#60554b','#63564b']
    # Bridge the transition from pigment to free hairs at the corners
    # of the lip and over the mental eminence. Keep the boatman's short.
    for side in (-1,1):
        for j in range(430):
            t=u(0,1)
            if j<155:
                x=side*(.002+t*.029)
                z=u(.055,.066)-.011*t**1.7
                length=u(.0018,.0066)
                spread=side*(.31+.56*t)
            else:
                x=side*.041*t
                z=u(.009,.031)+.005*t
                length=u(.001,.0068) if role=='boatman' else u(.003,.014)
                spread=side*u(-.31,.07)
            root=surface.ray_cast((x,-.18,z),(0,1,0))[0]
            if root is None or root.y>-.064:continue
            root.y+=.00006
            mid=root+length*Vector((spread*.51,-.39,-.41))
            end=root+length*Vector((spread,-.44,-1))
            path(rng.choice(colors),[root,mid,end],[.000048,u(.000068,.000105),.000016],3)
        if role=='boatman':continue
        for _ in range(740):
            t=u(.001,1)
            x=side*(.0005+.037*t)
            z=u(.005,.026)+.005*t*t+max(0,1-5*t)*.007
            start=surface.ray_cast((x,-.212,z),(0,1,0))[0]
            if start is None or start.y>-.058:continue
            drop=u(.019,.084)*(1-.66*t*t)*(.81 if role=='su' else 1.04)
            if z>.018:drop*=u(.23,.81)
            end=Vector((x*u(.18,.86)+.004,-.092+u(-.01,.012)+.017*t*t,-drop))
            wave=u(0,tau)
            strand=[start]
            for j in range(1,9):
                f=j/8
                strand.append(start.lerp(end,f)+Vector((.0018*sin(wave+f*5),-.005*sin(pi*f)+.0014*cos(wave+6*f),.001*sin(f*3+wave))))
            path(rng.choice(colors),strand,[.000067,.000135,.00014,.000135,.000117,.000105,.000085,.000052,.000019],3)
        for _ in range(51):
            f=u(.01,1)
            start=surface.ray_cast((side*(.003+.027*f),-.205,.055+u(0,.005)-.004*f),(0,1,0))[0]
            if start is None:continue
            stride=u(.002,.006)
            path(rng.choice(colors),[start,start+Vector((side*stride,-.003,-.005)),start+Vector((side*stride*2,-.002,-.009-.011*f))],[.00012,.00019,.00005],3)


def _tonsure(surface,rng):
    # Tangent-leaning salt-and-pepper cut ends. One triangular cone per
    # follicle; no tubes, transparency, cards or additional texture seams.
    shades=_RELIEF['monk'][-1]
    clusters={name:[] for name in shades}
    origin=Vector((0,.011,.139))
    for _ in range(5600):
        t=rng.uniform(-pi,pi)
        h=rng.uniform(-.63,1)
        r=(1-h*h)**.5
        ray=Vector((r*sin(t),-r*cos(t),h))
        p,n,_,_=surface.ray_cast(origin+ray*.19,-ray)
        if p is None:continue
        line=np.interp(p.y,[-.09,-.065,-.052,-.029,-.01,.015,.046,.09],
                       [.192,.199,.193,.156,.146,.143,.097,.078])
        if p.z<line+rng.gauss(0,.003) or abs(p.x)>.081:continue
        width=rng.uniform(.000044,.000087)
        along=Vector((cos(t),sin(t),0))*width
        across=n.cross(along)
        tip=p+n*rng.uniform(.00025,.00087)+Vector((.00005,.00015,-.00009))
        p-=n*.000047
        clusters[rng.choice(shades)].extend((p+along,p-along*.5+across,p-along*.5-across,tip))
    for shade,roots in clusters.items():
        faces=[(k+j,k+(j+1)%3,k+3) for k in range(0,len(roots),4) for j in range(3)]
        mesh(shade,roots,faces,True)


def _hair(role,surface,rng):
    if role=='monk':
        _tonsure(surface,rng)
        return
    u=rng.uniform
    lady=role=='bai'
    # Guide roots trace the temple line, then follow interleaved locks drawn back to the crown.
    eye=.116 if lady else .122
    origin=Vector((0,.017,eye+.022))
    recession={'bai':.415,'xu':.445,'scholar':.49,'guest':.57,'boatman':.53,'su':.55}[role]
    part={'bai':-.115,'xu':.16,'scholar':-.085,'guest':.13,'boatman':.04,'su':.06}[role]
    def guide(t,f,extra=0):
        start=recession-(.78 if lady else .85)*(1-cos(t))+.012*sin(4*t)+.016*cos(9*t+.42)
        # Slight widow's peak, temporal recesses and a narrow preauricular
        # point. The root line varies independently of the longer locks.
        start+=.008*cos(19*t)+.008*sin(27*t)+.005*cos(66*t)
        a=abs((t+pi)%tau-pi)
        start-=.047*exp(-(a/.16)**2)
        start+=(.045 if lady else .072)*exp(-((a-.77)/.32)**2)
        start-=.084*exp(-((a-1.26)/.13)**2)
        if role in ('bai','xu'):
            signed=(t+pi)%tau-pi
            if lady:
                # Uneven rolls broken by an off-centre part and fine
                # scallops over the brow rather than a barbered band.
                start+=.031*exp(-((signed+.21)/.19)**2)-.059*exp(-((signed-.26)/.24)**2)
                start-=.076*exp(-((a-.91)/.16)**2)
            else:
                start+=.081*exp(-((a-.69)/.25)**2)-.036*exp(-((signed+.09)/.19)**2)
                start+=.026*sin(5*t+.5)
            start+=.006*sin(32*t+.82)+.004*cos(53*t)+.003*sin(86*t)
        angle=start+(pi/2-start)*f
        # Sweep away from the off-centre part into two broad rolls.
        bank=sin(t-part)
        roll=exp(-(a/1.4)**2)
        t+=(.35 if lady else .21)*bank/(.22+abs(bank))*roll*sin(pi*f)
        t+=.09*sin(t*3+f*3)*sin(pi*f)
        direction=Vector((sin(t)*cos(angle),-cos(t)*cos(angle),sin(angle)))
        hit=surface.ray_cast(origin+direction*.22,-direction)[0]
        p=hit if hit is not None else origin+direction*.085
        # The upper ear is not the scalp; ease temple ridges inwards.
        if p.z<.151 and abs(p.x)>.075:
            p.x=max(-.075,min(.075,p.x))
        if f<0:return p
        volume=(.014 if lady else .008)*max(0,sin(pi*f))**.87
        volume+=(.008 if lady else .0045)*roll*exp(-((f-.2)/.16)**2)*(1-exp(-(bank/.2)**2))
        strand=.00092*sin(25*t+5*f)+.0008*cos(13*t-3*f)+.00042*sin(59*t+f*4)
        if role in ('bai','xu'):
            volume+=roll*exp(-((f-.23)/.18)**2)*(.0051*sin(5*t+.67)+.0024*cos(11*t))
            strand+=.00126*sin(16*t+6*f+.8)*sin(pi*f)
        p+=direction*(.0012+volume+.007*f+extra+strand-.0047*max(0,1-16*f))
        # Close the gathering point at the crown and keep the scholar's
        # rear hair within the actual folded linen band, not through it.
        p.y+=.019*f*f
        if f>.91:p=p.lerp(Vector((0,.041,eye+.116)),((f-.91)/.09)**2)
        if role=='su':
            under=min(1,max(0,(p.z-.124)/.05))*min(1,max(0,(p.y-.023)/.057))
            p.y-=.019*under
            p.x*=1-.08*under
        return p
    n=192;rows=32
    vertices=[guide(tau*i/n,j/rows) for j in range(rows) for i in range(n)]
    vertices.append(guide(0,1))
    top=n*rows
    faces=[(k+i,k+(i+1)%n,k+(i+1)%n+n,k+i+n) for k in range(0,top-n,n) for i in range(n)]
    faces.extend((top-n+i,top-n+(i+1)%n,top) for i in range(n))
    mesh('hair',vertices,faces,True)
    shades=['#1b1616','#211c1b','#322821','#161414','#291e19','#3c312b']
    if role=='guest':shades+=['#4e4943','#776e62','#8f8376']
    for i in range(740 if lady else 520):
        t=(i+rng.random())*tau/(740 if lady else 520)
        f0=u(-.028,.018)
        shift=u(.083,.26)*sin(t)+u(-.052,.052)+.073*sin(t*8)
        fly=u(.001,.0047) if rng.random()<.11 else u(.00024,.00087)
        strand=[guide(t+shift*sin(j*pi/22),f0+j/22,.00037+fly*sin(j*pi/22)+.00047*cos(t*48+j*.52)) for j in range(22)]
        radius=u(.000075,.00021)
        path(rng.choice(shades),strand,[radius*.32]+[radius]*20+[radius*.24],3)
    # Tapered short new growth breaks up the transition to skin at the temples.
    for _ in range(1420):
        t=u(-1.54,1.54)
        # Start the baby hairs on skin rather than translating a floating
        # point down the slope of the forehead.
        start=guide(t,-u(.003,.049))
        bend=u(-.042,.052)+.035*sin(t*6)
        mid=guide(t+bend,.029,u(.00074,.0026))
        end=guide(t+bend*1.5,u(.062,.166),.00032)
        path(rng.choice(shades),[start,mid,end],[.000026,u(.000063,.000113),.000034],3)
    # Short staggered root groups fill in between the finer stray hairs
    # and the gathered mass. Their lengths vary by tuft as well as by fibre.
    root_rng=Random('roots-'+role)
    for j in range(154):
        t=(j/153-.5)*2.68
        setback=root_rng.uniform(.005,.031)
        drift=.042*sin(6*t)+.021*sin(13*t)
        for _ in range(7):
            a=t+root_rng.uniform(-.013,.013)
            b=drift+root_rng.uniform(-.017,.017)
            start=guide(a,-setback*root_rng.uniform(.46,1.27))
            mid=guide(a+b*.43,.031,root_rng.uniform(.00122,.00197))
            end=guide(a+b,.075,.00077)
            path(root_rng.choice(shades),[start,mid,end],[.000042,.000155,.000062],3)
    for side in (-1,1):
        for _ in range(112):
            t=side*u(1.01,1.21)
            length=u(.11,.38)
            root=guide(t,.055,.0016)
            strand=[root]
            for j in range(1,8):
                f=j/7
                q=guide(t+side*.038*f,-length*f*.47)
                q.x+=side*(.0012+.0015*sin(pi*f))
                q.y-=.0022*f
                strand.append(q)
            path(rng.choice(shades),strand,[.000085]*7+[.000014],3)
    if role in ('bai','xu'):_temple_wisps(role,guide,shades)
    if role in ('su','boatman'):return
    # A loop of coiled hair with striations following the twist, not a sphere or a helmet.
    scale=1.15 if lady else .78
    x0,y0,z0=(.002,.046,.253 if lady else .248)
    def lock(a,t,offset=0):
        b=.032+.016*cos(t)+.0017*cos(8*t+3*a)+offset
        return (x0+scale*(b*sin(a)+.014*sin(t)),y0+scale*(b*cos(a)+.007*cos(t)),
                z0+scale*(.036*sin(t)+.006*sin(3*a+.67)+.009*cos(a)))
    n,m=80,36
    pts=[lock(i*tau/n,j*tau/m) for j in range(m) for i in range(n)]
    quads=[(j*n+i,j*n+(i+1)%n,(j+1)%m*n+(i+1)%n,(j+1)%m*n+i) for i in range(n) for j in range(m)]
    mesh('hair',pts,quads,True)
    for i in range(182):
        t=tau*(i+rng.random())/182
        phase=u(-.37,.37)
        fly=u(.00022,.00149)
        path(rng.choice(shades),[lock(tau*j/34,t+.67*sin(j*tau/34+phase),fly+.00068*sin(.54*j+t*7)) for j in range(35)],u(.00009,.00029),3)
    if not lady:
        rod('wood',(-.073,.046,.259),(.079,.046,.259),.0034,n=12)
        ring('indigo',(0,.048,.222),[(.038,0),(.04,.011),(.038,.015)],32)
        return
    for side in (-1,1):
        # Temple wisps and a fall of loose hair behind the shoulders.
        for k in range(23):
            t=u(1.04,1.34)*side
            start=guide(t,.17,.001)
            fall=u(.07,.145)
            strand=[start+Vector((side*.006*sin(1.92*f)+.003*sin(f*6+k),-.015*sin(pi*f),-fall*f)) for f in [i/13 for i in range(14)]]
            path(rng.choice(shades),strand,[.000093]*13+[.000025],3)
        # Coherent falling locks, heavy at the nape, following the back
        # as they clear the collar. Finer ends separate under gravity.
        for k in range(88):
            phase=u(0,tau)
            width=u(.00039,.00168)
            start=guide((2.72+u(-.41,.36))*side,.47)
            length=u(.42,.585)
            spread=side*u(.004,.056)
            depth=u(-.009,.011)
            strand=[];radii=[]
            for j in range(19):
                f=j/18
                sweep=1-exp(-6*f)
                x=start.x+(spread-start.x)*sweep+.007*sin(9*f+phase)*sweep
                y=start.y+(.111+depth-start.y)*sweep+.062*(1-exp(-3*f*f))+.005*sin(12*f+phase)*sweep
                strand.append((x,y,start.z-length*f))
                radii.append(width*(1.25-.4*f)*max(.035,1-f**5))
            path(rng.choice(shades),strand,radii,4)
    for i in (0,1):
        z=.259+i*.014
        rod('silk',(-.063,.04,z),(.116,.04,z+.012),.0021,.0041,16)
        ball('#d2dfca',(.118,.04,z+.012),(.012,.0048,.005),16,8)
        rod('gold',(.102,.04,z+.011),(.11,.04,z+.012),.0046,n=16)
    # Carved hairpin: two staggered rings of concave petals, central
    # granulation, paired seed pearls and a pendant suspended on fine links.
    center=Vector((.071,.027,.249))
    path('gold',[(.074,.04,.267),(.076,.029,.257),center,(.071,.021,.249)],.0016,7)
    path('gold',[center,(.077,.028,.244)],.00082,5)
    for tier in range(2):
        for i in range(6):
            t=(i+.42*tier)*tau/6
            normal=Vector((sin(t),0,cos(t)))
            side=Vector((cos(t),0,-sin(t)))
            rows=[]
            for k in range(11):
                f=k/10
                mid=center+normal*(.001+f*(.015-.005*tier))
                mid.y-=.004*tier+.005*f*f
                width=.0058*(.78 if tier else 1)*(.12+sin(pi*f)**.65)
                rows.append([mid+side*(cos(q)*width)+Vector((0,.00136*sin(q)-.00165*cos(q)**2,0))
                             for q in (tau*j/10 for j in range(10))])
            strip('#f2e9d7' if tier else '#cedad0',rows,10,caps=True)
            ball('gold',center+normal*.0042+Vector((0,-.008,0)),(.00082,)*3,8,5)
    ball('gold',center+Vector((0,-.007,0)),(.0038,)*3,12,6)
    for y in range(2):
        chain=[]
        for k in range(13):
            f=k/12
            p=(.077+(.025-.008*y)*f,.028-.01*sin(pi*f),.244-(.062-.018*y)*f)
            chain.append(p)
            if k%2==1:ball('gold',p,(.00082,)*3,8,4)
        path('gold',chain,.00043,5)
        x,depth,z=chain[-1]
        ball('white',(x,depth,z-.002),(.0022,)*3,12,6)
        ball('jade',(x,depth,z-.011),(.0035,.0035,.0075),14,8)


def _temple_wisps(role,guide,shades):
    # Loose pieces curve over the forehead, then peel away from the
    # temple under their own weight. Trace the scalp, not the ear surface.
    rng=Random('bridge-wisps-'+role)
    u=rng.uniform
    lady=role=='bai'
    for s in (-1,1):
        for i in range(36):
            t=s*u(.45,1.09)
            drift=s*u(.13,.28)
            bend=u(.029,.112)*(1 if lady else .69)
            rise=u(.00075,.0035)
            strand=[]
            for j in range(13):
                f=j/12
                q=guide(t+drift*f,.085-.108*f-bend*sin(pi*f))
                q+=Vector((s*.61,-.83,.16))*(rise*sin(pi*f))
                strand.append(q)
            r=u(.000048,.000093)
            path(rng.choice(shades),strand,[r*(1-.88*(j/12)**3) for j in range(13)],3)
        for lock in range(5 if lady else 3):
            t=s*(.84+.052*lock+u(-.036,.036))
            root=guide(t,.092,.0013)
            fall=u(.067,.129) if lady else u(.045,.077)
            sweep=u(.008,.016)
            phase=u(.2,2.7)
            for _ in range(8 if lady else 5):
                drift=u(-.003,.003)
                length=fall*u(.84,1.13)
                p=root+Vector((drift,drift*.49,u(-.0016,.0016)))
                strand=[]
                for j in range(17):
                    f=j/16
                    curl=sin(pi*f)
                    x=s*(.004*curl+(.004+drift)*sin(f*5+phase)*f-.003*f*f)
                    y=-sweep*curl+(.006+drift)*f*f
                    strand.append(p+Vector((x,y,-length*f)))
                r=u(.000055,.00011)
                path(rng.choice(shades),strand,[r*(1-.9*(j/16)**2) for j in range(17)],3)


def _dongpo():
    # Soft folded linen, raised seams and a crossed lower band with small gathering folds.
    sides=116
    levels=[(.186,.082,.102,.003),(.19,.088,.108,.006),(.204,.093,.111,.008),(.219,.095,.109,.011),
            (.238,.087,.099,.016),(.251,.089,.096,.023),(.278,.084,.085,.027),(.293,.076,.079,.028),
            (.305,.064,.066,.029),(.31,.036,.041,.03)]
    def point(i,t,delta=0):
        h,rx,ry,y=levels[i]
        f=i/(len(levels)-1)
        r=delta+.0034*sin(7*t+.79*i)+.002*sin(13*t-.42*i)
        rear=max(0,-cos(t))*(1-f)**2
        return ((rx+r+.008*rear)*sin(t),y-(ry+r)*cos(t)+.017*rear,
                h+.009*cos(t)*f+.005*sin(t*4+.36*i)-.020*(1-cos(t))*(1-f))
    rows=[[point(j,i*tau/sides) for i in range(sides)] for j in range(len(levels))]
    strip('ramie:#3c3936',rows,sides,caps=True)
    for j in (1,3):
        path('cloth:#38332d',[point(j,i*tau/sides,.0018) for i in range(sides+1)],.0019,5)
    for s in (-1,1):
        path('cloth:#2a2622',[point(k,s*(.38+.033*k),.001) for k in range(3,10)],.0023,6)
        points=[]
        for j in range(21):
            f=j/20
            for k in (-1,0,1):
                points.append((s*(.054-.016*sin(pi*f)+.012*k),.105+.041*f+.005*sin(11*f+k),.23-.30*f+.003*k))
        mesh('ramie:#373532',points,[(i,i+1,i+4,i+3) for i in range(60) if i%3!=2],True)


def _reed_hat(rng):
    # Split bamboo crown, dark willow rim, tied chin cord. Radius is the
    # course coordinate, so all the woven layers follow the same warped brim.
    def brim(r,t,h=0):
        rise=.118-.318*r-.37*r*r
        ripple=(.0029*sin(4*t+.7)+.0024*cos(7*t)+.0012*sin(12*t))*(r/.265)**2
        return (r*sin(t),.013-r*cos(t),.149+rise+ripple+h+.025*r*cos(t))
    n=128
    profile=[(.002,-.007),(.064,-.007),(.159,-.007),(.262,-.007),
             (.266,-.004),(.266,.001),(.164,.001),(.068,.001),(.002,.001)]
    strip('ramie:#b99562',[[brim(r,tau*i/n,h) for i in range(n)] for r,h in profile],n,caps=True)
    colors=('#ac8249','#cfa870','#bb965c','#93703f','#d4ad73')
    for j in range(112):
        t=tau*j/112
        # Individual ribs go over and under alternate horizontal weavers.
        pts=[brim(.018+.0082*k,t+.042*k/30,.0018+.00072*(-1)**(j+k)) for k in range(31)]
        path(rng.choice(colors),pts,.00087,4)
        if j%4==0:
            path('#926f49',[brim(.073+.019*k,t,-.0071) for k in range(11)],.00128,5)
    for j in range(30):
        r=.018+.0082*j
        path(rng.choice(colors),[brim(r,tau*i/n,.00168) for i in range(n+1)],rng.uniform(.00071,.00112),4)
    for r,h in ((.266,-.0028),(.263,.0012),(.026,.0022)):
        path('#805e38',[brim(r,tau*i/n,h) for i in range(n+1)],.0022,6)
    for j in range(148):
        t=tau*j/148
        path('#cbab76',[brim(r,t+dt,h) for r,dt,h in ((.26,0,.001),(.266,.004,.003),(.268,.007,-.003),(.264,.011,-.008),(.26,.013,-.007))],.00073,4)
    for s in (-1,1):
        for j in range(2):
            cord=[]
            for k in range(51):
                f=k/50
                a=k*1.71+j*pi
                cord.append((s*(.111*(1-f**1.93)+.0012*cos(a)),-.022-.055*f+.0012*sin(a),
                             .222-.237*f-.02*sin(pi*f)))
            path(('#705638','#96714b')[j],cord,.00165,5)
    ball('#795c3d',(0,-.077,-.015),(.005,.004,.006),12,7)


def head(role):
    rng=Random(role)
    with np.load(CAST/(role+'.npz')) as data:
        pts,faces=data['face'],data['face_faces']
        _relief(role,pts)
        _soften(pts,faces)
        mapped_mesh('portrait_'+role,pts,faces,data['face_uv'])
        _eyes(role,data,pts)
    surface=BVHTree.FromPolygons(pts.tolist(),faces.tolist())
    _brows(role,surface)
    _hair(role,surface,rng)
    _facial_hair(role,surface,rng)
    if role=='su':_dongpo()
    if role=='boatman':_reed_hat(rng)
