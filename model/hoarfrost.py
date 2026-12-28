"""The deciduous avenue and the snow-bearing evergreen layer of Bai Di."""
from math import cos, sin, sqrt, tau
from random import Random

from geo import instance, mesh, path, strip

_BARK = ('#39332f', 'bark', '#343534')


def branch(p,a,r,h):
    return p[0]+r*cos(a),p[1]+r*sin(a),p[2]+h


def drift(rng, center, rx, ry, h, n=12, mat='snow'):
    # A sagging, scalloped edge turning back under the snow, with a softer
    # crown. The basal ring sinks into the support rather than hovering.
    x,y,z = center
    rim = []
    phase = rng.random()*tau
    for i in range(n):
        a = tau*i/n
        d = rng.uniform(.81,1.1)+.11*sin(3*a+phase)
        rim.append((rx*d*cos(a),ry*d*sin(a),rng.uniform(-.35,.24)))
    rows = [[(x,y,z-h*.7)]]
    for w,dz in ((.96,-.37),(1,.22),(.69,.79)):
        rows.append([(x+w*dx,y+w*dy,z+h*(dz+b*w)) for dx,dy,b in rim])
    strip(mat,rows+[[(x,y,z+h)]],n)


def _curve(pts, sizes):
    # Keep each attachment point on the parent limb, easing the straight
    # spans into each fork with cubic midpoints.
    points, radii = [], []
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        before, after = pts[max(0,i-1)],pts[min(i+2,len(pts)-1)]
        mid = tuple((9*(u+v)-p-q)/16 for p,u,v,q in zip(before,a,b,after))
        points.extend((a,mid))
        radii.extend((sizes[i],.5*(sizes[i]+sizes[i+1])))
    points.append(pts[-1])
    radii.append(sizes[-1])
    return points,radii


def _rime(rng, pts, sizes):
    pts,sizes = _curve(pts,sizes)
    path(rng.choice(_BARK),pts,sizes,7)
    # Project gravity onto each cross-section, including at bends. A steep
    # leader sheds most of its load; a lateral branch carries a deep ridge.
    snow, width = [], []
    for i, (p,r) in enumerate(zip(pts,sizes)):
        a,b = pts[max(0,i-1)],pts[min(len(pts)-1,i+1)]
        dx,dy,dz = (v-u for u,v in zip(a,b))
        d = sqrt(dx*dx+dy*dy)
        length = sqrt(d*d+dz*dz)
        f = .86*r/length
        snow.append((p[0]-f*dz*dx/d,p[1]-f*dz*dy/d,p[2]+f*d))
        width.append((r+.009)*rng.uniform(.83,1.26)*(.27+.77*d/length))
    path('snow',snow,width,6)


def winter_tree(rng,x,y,z,scale,far=False):
    kind = rng.randrange(4 if far else 9)
    with instance(f'Rime{kind}-{far}',(x,y,z),rng.random()*tau,scale) as make:
        if not make:
            return
        r = Random(8240+kind)
        u = r.uniform
        willow = kind%3 == 0
        reach = (.98,.78,1.17,1.13,.91,.76,1.06,1.25,.83)[kind]
        rise = u(.8,1.11)/sqrt(reach)
        lean = u(.15,1.33)
        crotch = u(1.86,3.42)
        base = [(0,0,-.65),(.03,.05,.47),(.28*lean,.17,.59*crotch),
                (.61*lean,u(-.13,.2),.81*crotch),(lean,.29,crotch)]
        path(r.choice(_BARK),*_curve(base,[.39,.262,.213,.178,.154]),9)
        if not far:
            for i in range(5):
                a = i*tau/5+u(-.31,.31)
                path('bark',[base[1],branch(base[1],a,.29,-.28),
                             branch(base[1],a,.87,-.64)],[.123,.105,.031],5)
            drift(r,(.03,.04,-.026),.72,.51,.135,16,'#b2bfc7')
            for i in range(4):
                drift(r,branch(base[0],1.6*i,.39,.7),u(.23,.44),u(.27,.49),u(.09,.26))
        # Offset attachments along the trunk, and vary both the number of
        # scaffold limbs and the balance of upright shoots vs. lateral fans.
        for j in range(5 if far else 6+kind%3):
            a = j*2.4+u(-.56,.56)
            foot = base[2 if j==0 else 3 if j<=2 else 4]
            bend = u(-.83,.83)
            height = rise*(.78 if j<2 else 1.09)
            elbow = branch(foot,a,u(.36,1.14)*reach,u(.84,1.85)*height)
            fork = branch(elbow,a+bend,u(.69,1.57)*reach,u(.63,1.72)*height)
            end = branch(fork,a+1.4*bend,u(.54,1.47)*reach,u(-.38,.34) if willow else u(.26,1.26)*height)
            knee = branch(foot,a-bend*.39,.41*reach,(elbow[2]-foot[2])*.49)
            _rime(r,[foot,knee,elbow,fork,end],[.129,.114,.092,.055,.021])
            if not far:
                drift(r,(fork[0],fork[1],fork[2]+.045),.126,.137,.098,8)
            for k,p in enumerate((elbow,fork,end) if far else (knee,elbow,fork,fork,end,end)):
                angle = a+(-1 if k%2 else 1)*u(.31,1.96)
                tip = branch(p,angle,u(.33,.87),u(.19,.78))
                bud = branch(tip,angle+u(-.7,.7),u(.27,.69),u(-.38,.41) if willow else u(.11,.87))
                _rime(r,[p,tip,bud],[.047,.029,.012])
                if far:
                    continue
                for m in range(r.randrange(3,6)):
                    q = tip if m==0 else bud
                    b = angle+u(-1.66,1.66)
                    mid = branch(q,b,u(.19,.55),u(-.28,.24) if willow else u(.14,.55))
                    if willow:
                        drop = min(mid[2]-.45,u(.87,2.92))
                        lower = branch(mid,b+u(-.47,.61),u(.08,.31),-drop*.48)
                        tail = branch(lower,u(-1.11,.92),u(.03,.19)+drop*.082,-drop*.41)
                        last = branch(tail,b+u(-.82,.56),u(.02,.096),-drop*.11)
                        path('#706252',*_curve([q,mid,lower,tail,last],[.018,.013,.009,.006,.002]),4)
                    else:
                        last = branch(mid,b+.49,u(.13,.53),u(.08,.66))
                        path('#514a43',[q,mid,last],[.019,.012,.004],4)
                    twig = branch(mid,b-1.1,u(.09,.32),u(-.87,-.3) if willow else u(.08,.48))
                    path('snow' if m%3==1 else '#60584f',[mid,twig],[.014,.004],3)
                    if m%2:
                        shoot = branch(twig,b+.83,u(.13,.29),-.39 if willow else u(.11,.28))
                        path('#514a43',[twig,shoot],[.007,.002],3)


def _spray(rng,p,a):
    # Folded, pointed laminas projecting from beneath the load. Open gaps
    # between whorls let the lower twigs show through against the lake.
    verts, faces = [], []
    u = rng.uniform
    for i in range(9):
        b = a+2.4*i+u(-.42,.42)
        length = u(.108,.236)
        tip = branch(p,b,length,u(-.157,.042))
        rib = branch(p,b,length*.54,.032+.38*(tip[2]-p[2]))
        j = len(verts)
        verts.extend((p,branch(rib,b-1.57,.035,-.022),rib,
                      branch(rib,b+1.57,.035,-.018),tip))
        faces.extend(((j,j+1,j+4,j+2),(j,j+2,j+4,j+3)))
    mesh(rng.choice(('#26352f','#455249','#596055')),verts,faces)


def understory(rng,x,y,z,scale):
    kind = rng.randrange(6)
    with instance(f'SnowLaurel{kind}',(x,y,z),rng.random()*tau,scale) as make:
        if not make:
            return
        r = Random(392+kind)
        u = r.uniform
        drift(r,(0,0,-.058),.61,.53,.13,14,'#c6cbca')
        for j in range(12):
            a = j*2.4+u(-.27,.27)
            d = u(.34,1.49) if j<8 else u(.66,1.26)
            height = 2.44-.87*d+u(-.33,.27) if j<8 else u(.34,.76)
            tip = branch((0,0,0),a,d,height)
            knee = branch((0,0,0),a+u(-.46,.46),.56*d,height*.73)
            path('bark',[(0,0,-.39),knee,tip],[.065,.039,.017],5)
            for k in range(6):
                b = a+k*2.4
                foot = tip if k<4 else knee
                q = branch(foot,b,u(.18,.48),u(-.16,.26))
                path('bark',[foot,q],[.021,.009],4)
                _spray(r,branch(foot,b,.084,.016),b)
                for t in (-1,0,1):
                    c = b+t*1.37
                    end = branch(q,c,u(.129,.244),u(-.089,.082))
                    path('bark',[q,end],[.011,.004],3)
                    _spray(r,end,c)
                    if r.random()<.55:
                        drift(r,(end[0],end[1],end[2]+.047),u(.093,.16),u(.11,.17),u(.056,.123),8)
                if k<4 or r.random()<.43:
                    drift(r,(q[0],q[1],q[2]+.08),u(.18,.31),u(.157,.29),u(.089,.19))
