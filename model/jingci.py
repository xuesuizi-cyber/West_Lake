"""Jingci, looking south into the court. All levels are metres above West Lake."""
from math import cos, pi, sin, tau
from random import Random

from architecture import _roof_facet
from flora import grass, tree
from geo import ball, beam, box, crown, group, instance, mapped_mesh, mesh, path, ring, rod, strip
from life import person


WOOD = 'lacquer'
RED = 'plumWood'
STONE = 'mistStone'
YELLOW = 'templeOchre'
BRASS = '#c99a51'
DECK = 1.55


def _plate(label, x, y, z, w, h, trim='bronze'):
    """A photographed rubbing, facing the court (-Y), on its own backing."""
    box(WOOD, (x,y+.058,z), (w+.055,.098,h+.055))
    mapped_mesh('plate:jingci_'+label,
                [(x+s*w/2,y,z+t*h/2) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))],
                [(0,1,2,3)], [(0,0),(1,0),(1,1),(0,1)])
    for s in (-1,1):
        if trim:
            box(trim, (x+s*(w/2+.024),y,z), (.057,.072,h+.085))
            box(trim, (x,y-.004,z+s*(h/2+.024)), (w+.07,.074,.055))
        else:
            rod(WOOD, (x-w/2-.072,y,z+s*h/2), (x+w/2+.072,y,z+s*h/2), .037)


def _flags(x, y, z, w, d, bottom, step=1.36, material=STONE):
    # Mortar is recessed. Each flag owns just its own top, not a duplicate slab.
    box('darkStone',(x,y,(z+bottom-.025)/2),(w,d,z-bottom-.025))
    nx,ny = round(w/step),round(d/(step*.72))
    dx,dy = w/nx,d/ny
    for i in range(nx):
        for j in range(ny):
            box(material,(x-w/2+(i+.5)*dx,y-d/2+(j+.5)*dy,z-.015),
                (dx-.012,dy-.012,.03))


def _stairs(x, y, z, w, h, n, tread=.352):
    for j in range(n):
        rise = h*(j+1)/n
        box(STONE,(x,y-tread*(n-j-.5),z+rise/2),(w,tread-.006,rise))
    for s in (-1,1):
        a=x+s*(w/2+.117)
        beam('stone',(a,y-tread*n,z+.115),(a,y,z+.115+h),.225,.27)


def _post(x, y, z, h, r, mat=RED):
    with instance(f'JC_post_{mat}_{r}_{h}',(x,y,z)) as new:
        if not new:
            return
        ring(STONE,(0,0,0),[(0,0),(1.48*r,0),(1.48*r,.09),(1.32*r,.14),
             (1.43*r,.25),(1.36*r,.35),(1.12*r,.43),(0,.43)],20)
        rod(mat,(0,0,.41),(0,0,h),r,r*.934,24)
        for a in (.45,h-.57):
            rod('bronze',(0,0,a),(0,0,a+.039),r*1.018,n=24)


def _dougong(x, y, z, angle, size):
    with instance('JC_corbel',(x,y,z),angle,size) as new:
        if not new:
            return
        for j in range(3):
            w=.45+j*.24
            q=-j*.24
            box(WOOD,(0,q,.255*j),(.38,.52,.197))
            box(RED,(0,q,.255*j+.135),(2*w,.195,.124))
            for s in (-1,1):
                box('#354b40',(s*(w-.12),q,.255*j+.238),(.19,.24,.093))
                beam(WOOD,(s*(w-.26),q,.255*j+.04),(s*w,q,.255*j+.21),.178,.098)
        beam(RED,(0,.15,-.13),(0,-1.27,.58),.206,.175)
        box(BRASS,(0,-1.26,.565),(.194,.039,.138))


def _roof(w,d,z,iw,id_,rise,curl,gold=False,top=False):
    # A broken hip: four swept lower fields and two straight upper gable fields.
    pitch=.242 if gold else .202
    edge='#cf9036' if gold else 'slate'
    for j in range(4):
        dims=(w,d,iw,id_) if not j%2 else (d,w,id_,iw)
        with instance(f'JC_roof_{dims}_{rise}_{gold}_{curl}',(0,0,z),j*pi/2) as new:
            if new:
                _roof_facet(*dims,rise,curl,pitch,glazed=gold,rafters=True)
    if not top:
        return
    z+=rise
    peak=id_*.82
    for s in (-1,1):
        with group(None,(0,0,z),0 if s==1 else pi):
            _roof_facet(iw,id_,iw,0,peak,0,pitch,glazed=gold,gable=True)
        x=s*(iw-.044)
        profile=[(id_*i/10,z+peak*(1-abs(i)/10)*(1-.041*abs(i))) for i in range(-10,11)]
        verts=[(x+t*.06,u,q) for t in (-1,1) for u,h in profile for q in (z-.15,h)]
        mesh(RED,verts,[(i,i+1,i+3,i+2) for i in range(0,40,2)]+
             [(i,i+2,i+3,i+1) for i in range(42,82,2)])
        for t in (-1,1):
            path(edge,[(s*iw,t*id_*u,z+peak*(1-u)*(1-.41*u)+.072)
                       for u in (1,.8,.6,.4,.2,0)],.113)
        path(edge,[(s*(iw-.64),0,z+peak+.2),(s*(iw-.25),0,z+peak+.26),
                   (s*iw,0,z+peak+.62),(s*(iw+.115),0,z+peak+1)], [.19,.24,.17,.023])
    box(edge,(0,0,z+peak+.134),(iw*2,.32,.39))
    for h in (.01,.345):
        rod(edge,(-iw,0,z+peak+h),(iw,0,z+peak+h),.091)
    for j in range(-int(iw),int(iw)+1):
        rod(BRASS,(j,-.177,z+peak+.175),(j,-.159,z+peak+.175),.073,n=8)


def _screen(x,y,z,w,h,frames=4):
    """Through-carved square return pattern. No luminous paper across openings."""
    with instance(f'JC_openwork_{w}_{h}_{frames}',(x,y,z)) as new:
        if not new:
            return
        nx=max(1,round(w/frames/.35))*frames
        ny=max(1,round(h/(w/nx)))
        a,b=w/nx,h/ny
        for i in range(nx+1):
            thick=.061 if i%(nx//frames)==0 else .029
            box(WOOD,(i*a-w/2,0,h/2),(thick,.084,h))
        for j in range(ny+1):
            box(WOOD,(0,0,j*b),(w,.067,.036))
        for i in range(nx):
            for j in range(ny):
                u,v=-w/2+(i+.5)*a,(j+.5)*b
                k=1 if (i+j)%2 else -1
                box(RED,(u+k*a*.25,0,v),(a*.5,.047,.025))
                box(RED,(u,0,v-k*b*.25),(.025,.052,b*.5))


def _moon_wall(x,y,w,h,r,cz):
    # Fill up to a true circular reveal rather than painting a disk on plaster.
    with instance(f'JC_oculus_{w}_{h}_{r}_{cz}',(x,y,0)) as new:
        if not new:
            return
        for s in (-1,1):
            box(YELLOW,(s*(w/4+r/2),0,h/2),(w/2-r,.34,h))
            for i in range(32):
                a,b=pi*i/32,pi*(i+1)/32
                p=[(r*cos(t),cz+s*r*sin(t)) for t in (a,b)]
                far=h if s==1 else 0
                verts=[(u,v,q) for v in (-.17,.17) for u,q in (p[0],p[1],(p[1][0],far),(p[0][0],far))]
                faces=[(0,1,2,3),(7,6,5,4),(0,4,5,1)]
                mesh(YELLOW,verts,faces if s==-1 else [f[::-1] for f in faces])
            for t,rad,mat in ((1,.098,'slate'),(.88,.043,STONE),(.75,.032,WOOD)):
                path(mat,[(r*t*cos(j*tau/48),s*.174,cz+r*t*sin(j*tau/48)) for j in range(49)],rad,9)
        for i in range(16):
            a=i*pi/8
            path(WOOD,[(r*k*cos(a+t),0,cz+r*k*sin(a+t)) for k,t in
                       ((.09,0),(.39,-.17),(.75,0),(.39,.17),(.09,0))],.031)
            rod(WOOD,(.75*r*cos(a),0,cz+.75*r*sin(a)),(r*cos(a),0,cz+r*sin(a)),.033)
        rod('bronze',(0,-.081,cz),(0,.081,cz),.119)


def _balcony(w,d,z):
    for j in range(4):
        a,b=(w,d) if not j%2 else (d,w)
        with instance(f'JC_balcony_{a}_{b}',(0,0,z),j*pi/2) as new:
            if not new:
                continue
            for h in (.095,.889):
                box(WOOD,(0,-b,h),(2*a,.148,.144))
                box(STONE,(0,-b-.078,h),(2*a,.027,.04))
            n=round(2*a/2.3)
            for k in range(n+1):
                u=a*(2*k/n-1)
                box(RED,(u,-b,.467),(.142,.148,.94))
                if k==n:
                    continue
                span=2*a/n
                if k in (0,n-1) or k==n//2:
                    box('#3a5463',(u+span/2,-b,.48),(span-.135,.081,.64))
                    for t in (-1,1):
                        for i in range(5):
                            ball(BRASS,(u+span/2+t*.125*i,-b-.058,.48+.1*sin(i*1.3)),(.09,.02,.06),7,4)
                else:
                    for i in range(7):
                        v=u+.065+(span-.13)*i/7
                        for s in (-1,1):
                            beam(WOOD,(v,-b,.48+s*.328),(v+(span-.13)/7,-b,.48-s*.328),.04)


def _light(x,y,z,drop):
    rod(WOOD,(x,y,z+.52),(x,y,z+drop),.024)
    with instance('JC_silk_lamp',(x,y,z)) as new:
        if not new:
            return
        ring('amberPaper',(0,0,0),[(.186,-.41),(.287,-.296),(.287,.296),(.186,.41)],8)
        for s in (-1,1):
            rod('bronze',(0,0,s*.39),(0,0,s*.5),.223,.18,8)
            ring(WOOD,(0,0,s*.293),[(.28,-.019),(.305,0),(.28,.019)],8)
        for i in range(8):
            a=i*pi/4
            rod(WOOD,(.288*cos(a),.288*sin(a),-.29),(.288*cos(a),.288*sin(a),.29),.014,n=5)
        path('#a32618',[(0,0,-.49),(0,0,-.65),(0,0,-.91)],[.025,.045,.092])


def _blade(mat,base,a,profile):
    """Cupped lamina: distance from stem, rise, half width and curl at each station."""
    x,y,z=base
    u,v=cos(a),sin(a)
    rows=[]
    for reach,h,w,curl in profile:
        row=[]
        for j in range(6):
            t=cos(j*pi/3)
            d=reach-curl*t*t-.004*sin(j*pi/3)
            row.append((x+u*d-v*w*t,y+v*d+u*w*t,z+h+curl*t*t+.004*sin(j*pi/3)))
        rows.append(row)
    strip(mat,rows,6,caps=True)


def _flowers(x,y,z,scale=1):
    with instance('JC_magnolias',(x,y,z),x+y,scale) as new:
        if not new:
            return
        ring('jade',(0,0,0),[(0,0),(.128,0),(.133,.018),(.129,.04),(.172,.075),
             (.193,.12),(.207,.192),(.202,.252),(.183,.293),(.13,.346),(.113,.385),
             (.116,.423),(.137,.44),(.138,.454),(.13,.461),(.115,.459),(.105,.435),
             (.101,.392),(.118,.337),(0,.296)],32)
        for h,r in ((.035,.132),(.329,.151),(.419,.119)):
            ring('bronze',(0,0,h),[(r-.006,-.006),(r+.004,-.003),(r+.004,.004),(r-.007,.007)])
        for i in range(13):
            a=i*2.39996
            r=.065+.02*i
            h=.903-.018*i+.026*sin(i*4)
            p=(r*cos(a),r*sin(a),h)
            base=(.077*cos(a),.077*sin(a),.446)
            path('leafDark',[(0,0,.32),base,p],[.008,.007,.005],5)
            _blade('leafDark' if i%3 else 'leaf',base,a+.38,
                   [(0,0,.005,0),(.079,.14,.038,.006),(.167,.194,.046,.016),
                    (.225,.207,.027,.007),(.295,.169,.002,0)])
            _blade('leaf',base,a-.47,[(0,0,.004,0),(.051,.122,.027,.009),
                    (.106,.239,.032,.011),(.114,.31,.002,0)])
            # Outer tepals turn back; the heart remains tightly furled.
            for layer,(count,width,rise) in enumerate(((6,.097,.044),(5,.061,.077),(4,.026,.082))):
                for j in range(count):
                    b=a+j*tau/count+layer*.58
                    w=.038-.007*layer
                    d=width*(1+.089*sin(7*b))
                    top=rise+.011*cos(3*b)
                    _blade(('#b21920','#e33027','#9a161a')[layer] if i%4==1 else
                           ('#f6e6ce','#fff8eb','#f5dcb1')[layer],p,b,
                           [(0,0,.005,0),(.37*d,.14*top,.7*w,.011),(.73*d,.68*top,w,.012),
                            (d,top,.64*w,.004),(1.04*d,top+.007,.009,0)])
            ball('#e0a435',(p[0],p[1],h+.067),(.021,.021,.017),8,4)


def _ribbon(label, profile, a=-pi, span=tau, repeat=1, segments=96):
    # The actual photographed lettering wraps the bronze profiles. Keep a UV
    # discontinuity at the seam without splitting the geometric normal there.
    verts=[]
    faces=[]
    uv=[]
    full=span==tau
    stride=segments if full else segments+1
    for j,(r,z) in enumerate(profile):
        for i in range(stride):
            theta=a+span*i/segments
            verts.append((r*sin(theta),-r*cos(theta),z))
            if not j or i==segments:
                continue
            k=(j-1)*stride
            t=(i+1)%stride
            faces.append((k+i,k+t,k+t+stride,k+i+stride))
            u,v=repeat*i/segments,repeat*(i+1)/segments
            bottom=(j-1)/(len(profile)-1)
            top=j/(len(profile)-1)
            uv.extend(((u,bottom),(v,bottom),(v,top),(u,top)))
    mapped_mesh('plate:jingci_'+label,verts,faces,uv)


def _casting():
    # The mouth rolls back into the dark inside surface. Eight crests carry
    # individual seed syllables and the valleys are edged in rubbed bronze.
    def lip(r,z,amp):
        return [(r*sin(a),-r*cos(a),z+amp*cos(8*a)) for a in (i*tau/144 for i in range(144))]
    strip('patina',[lip(*p) for p in ((.76,2.73,0),(.956,2.22,0),(1.104,.34,0),
          (1.145,.072,.079),(1.206,.026,.079),(1.242,.059,.079),
          (1.242,.095,.079),(1.204,.235,.027),(1.189,.375,0))],144)
    strip('bronze',[lip(1.243,.054,.079),lip(1.245,.065,.079),lip(1.245,.08,.079)],144)
    ring('patina',(0,0,0),[(.764,2.73),(0,2.73)],72)
    profile=[(1.19,.37),(1.119,.98),(1.064,1.54),(1.028,2.04),(.945,2.52),(.856,2.763)]
    for j,(p,q) in enumerate(zip(profile,profile[1:])):
        _ribbon('sutra',[p,q],repeat=(12,12,12,11,15)[j])
        r,h=q
        ring('patina',(0,0,h),[(r-.009,-.027),(r+.012,-.012),(r+.016,.001),
                                (r+.009,.013),(r-.012,.023)],96)
    ring('patina',(0,0,0),[(.854,2.75),(.818,2.82),(.721,2.874),(.525,2.919),(0,2.923)],72)
    ring('bronze',(0,0,0),[(1.182,.357),(1.202,.366),(1.198,.385),(1.187,.39)],96)
    for i in range(8):
        a=i*pi/4
        _ribbon('fret',[(1.209,.272),(1.2,.36)],a+.078,pi/4-.156,segments=14)
        _ribbon('seal' if i%2 else 'seal2',[(1.225,.191),(1.199,.354)],a-.061,.122,segments=6)
        with group(None,(0,0,0),a):
            path('bronze',[(.087*sin(t),-1.211+.014*cos(t),.27+.102*cos(t))
                           for t in (j*pi/10 for j in range(21))],.009)
    for a,name in ((-.27,'ci'),(1.30,'si')):
        _ribbon(name,[(1.038,2.082),(.968,2.481)],a-.206,.412,segments=16)
        _ribbon('dedication',[(1.131,1.021),(1.081,1.494)],a-.21,.42,segments=16)
        for s in (-1,1):
            with group(None,(0,0,0),a+s*.208):
                rod('patina',(0,-1.038,2.067),(0,-.97,2.49),.014)
                rod('patina',(0,-1.132,1.013),(0,-1.083,1.51),.013)
    for s in (-1,1):
        path('patina',[(s*.61,0,2.887),(s*.46,0,2.996),(s*.34,0,3.137),
                        (s*.135,0,3.27),(0,0,3.28)],[.114,.129,.09,.087,.08],12)
        ball('patina',(s*.523,0,2.982),(.174,.152,.099))
        for t in (-1,1):
            path('bronze',[(s*.55,t*.065,3),(s*.51,t*.096,3.14),(s*.36,t*.08,3.192)], [.045,.032,.007])
    path('bronze',[(0,-.23,5.08),(0,-.23,3.283),(0,0,3.13),
                   (0,.23,3.283),(0,.23,5.08)],.054,10)


def _silk_knot():
    # Pleated silk fans spring forward from a gathered centre, then fold back
    # under the next tier. The gathering conceals the tie around the post.
    with group(None,(-.58,-1.458,.805),-pi/8):
        for s in (-1,1):
            rows=[]
            for k in range(14):
                t=k/13
                row=[]
                for j in range(16):
                    u=cos(tau*j/16)
                    x=s*(.116*t+.026*sin(8*t))+u*(.029+.031*t)
                    y=-.025-.039*sin(pi*t)-.016*sin(5*u+3*t)+.003*sin(tau*j/16)
                    row.append((x,y,-(.415+s*.039)*t+.052*t**8*abs(u)))
                rows.append(row[::-1])
            strip('cloth:#b20c19',rows,16,caps=True)
        for k,(r,depth,folds,mat) in enumerate(((.188,.072,16,'#b50b16'),(.155,.119,13,'#dc101b'),
                                                (.108,.157,11,'#c20811'),(.062,.177,7,'#e21e24'))):
            rows=[]
            n=folds*7
            for size,forward,amp in ((.12,-.06,.1),(.66,-.032,.55),(.95,-.014,.89),
                                     (1,0,1),(.93,.009,.93),(.62,.018,.56),(.22,.019,.21),(.04,.011,.03)):
                row=[]
                for j in range(n):
                    a=j*tau/n
                    phase=a*folds+2.12*k+1.88*size+.55*sin(3*a+k)
                    d=r*size*(1+.087*cos(phase)+.058*sin(5*a))
                    y=-depth-forward+amp*(.029*sin(phase)+.012*cos(phase*2+.64)+.012*sin(4*a))
                    row.append((d*cos(a),y,d*sin(a)))
                rows.append(row)
            strip('cloth:'+mat,rows,n,caps=True)


def _enclosure():
    # Eight mitred carved panels, festooned with gathered red silk rosettes.
    for j in range(8):
        with instance('JC_railing',(0,0,0),j*pi/4) as new:
            if not new:
                continue
            box(RED,(-.58,-1.4,.436),(.088,.096,.871))
            for h in (.093,.575,.804):
                box(RED,(0,-1.4,h),(1.159,.096,.075))
            for i in range(4):
                x=(i-1.5)*.267
                for s in (-1,1):
                    u=x+s*.101
                    box(RED,(u,-1.4,.341),(.035,.05,.422))
                    box(RED,(x+s*.047,-1.4,.332+s*.12),(.112,.06,.043))
                    box(RED,(x,-1.4,.327+s*.148),(.035,.05,.077))
                box(RED,(x,-1.4,.697),(.036,.057,.226))
            _silk_knot()
    for i in range(7):
        _flowers(.77*sin(i*tau/7),.77*cos(i*tau/7),.012,.93)
    ring('jade',(0,0,0),[(0,0),(.355,.013),(.32,.19),(.137,.414),(.196,.63),
          (.083,.789),(.112,.98),(0,1.041)],24)


def _striker():
    with group('JingciStriker',(0,0,6.1)):
        for x in (1.78,4.12):
            for s in (-1,1):
                path('#b89765',[(x,s*.156,0),(x,s*.084,-4.074),(x,s*.127,-4.805)],.017)
                path('#b31918',[(x,s*.084,-4.071),(x,s*.143,-4.807),(x,0,-4.929)],.026)
            for j in range(6):
                rod('#97101c',(x,0,-4.035-j*.036),(x,0,-4.065-j*.036),.053)
        rod('vermilion',(1.313,0,-4.8),(4.4,0,-4.8),.143,n=56)
        rod('darkWood',(1.304,0,-4.8),(1.317,0,-4.8),.134,n=48)
        # The bindings bear on rubbed wood, not against a uniform red cylinder.
        for x in (1.412,4.31):
            rod('bronze',(x,0,-4.8),(x+.043,0,-4.8),.146,n=48)
            for v in (x+.003,x+.04):
                rod('patina',(v,0,-4.8),(v+.003,0,-4.8),.147,n=48)
        for x in (1.78,4.12):
            for j in range(9):
                strand=[(x+.009*(j-4)+a*.00143,.148*sin(a),-4.8+.148*cos(a)) for a in (tau*i/36 for i in range(37))]
                path('ramie:#9e3929' if j%3 else 'ramie:#7e2618',strand,.0046,7)
        rng=Random(4398)
        for j in range(94):
            start=rng.uniform(1.47,4.26)
            angle=rng.uniform(0,tau)
            length=min(rng.uniform(.016,.234),4.28-start)
            grain=[]
            for k in range(8):
                a=angle+.009*sin(k*1.53+j)+.012*k
                grain.append((start+k*length/7,.1431*sin(a),-4.8+.1431*cos(a)))
            path('#784029' if j%5 else '#b66840',grain,[.00008,.00044,.00073,.0011,.00098,.00083,.00042,.00009],4)
        for x in (3.65,4.09):
            rod(RED,(x,.068,-4.691),(x,.1,-4.405),.024)
        rod(RED,(3.634,.1,-4.405),(4.106,.1,-4.405),.023)
    box(RED,(3.734,0,.224),(2.334,1.803,.448))
    for j in range(3):
        box(RED,(3.73,-1.715+j*.327,.0745*(j+1)),(2.328,.324,.149*(j+1)))
    for j in range(11):
        box('#633324',(3.732,-.814+j*.162,.45),(2.319,.157,.009))
    person(3.87,.37,.455,'monk',0)


def _bell_room():
    # Datum is the balcony floor. White lime panels separate two window tiers.
    for j in range(4):
        a,d=(5.72,4.64) if not j%2 else (4.64,5.72)
        with group(None,(0,0,0),j*pi/2):
            for h,thick in ((2.52,.326),(4.48,.21),(5.637,.406)):
                box(WOOD,(0,-d,h),(2*a,.287,thick))
            box('plaster',(0,-d,3.546),(2*a,.178,1.732))
            for i in range(6):
                x=a*(2*i-5)/6
                w=a/3
                _screen(x,-d,4.59,w,.873,2)
                if j==0 and i in (2,3):
                    continue
                box('plaster',(x,-d,.325),(w-.008,.168,.65))
                box(RED,(x,-d,.68),(w,.205,.094))
                if j!=2 or i in (0,5):
                    _screen(x,-d,.73,w,1.636,2)
            for i in range(7):
                if j==0 and i==3:
                    continue
                box(RED,(a*(i/3-1),-d,2.837),(.184,.237,5.68))
    for s in (-1,1):
        for t in (-1,1):
            _post(s*3.21,t*2.775,0,6.37,.228)
        box(RED,(s*3.21,0,5.831),(.379,9.44,.472))
        box(RED,(0,s*2.775,5.841),(11.62,.43,.514))
        for t in (-1,1):
            beam(WOOD,(s*3.21,t*2.775,4.89),(s*3.21,t*1.552,5.846),.22,.275)
    for i in range(-12,13):
        box(WOOD,(i*.437,0,6.49),(.127,9.62,.183))
    box(RED,(0,0,6.093),(11.7,.504,.62))
    box(WOOD,(0,0,6.69),(11.56,9.58,.284))
    with group(None,(0,0,.971)):
        _casting()
    _enclosure()
    _striker()


def _ovals(mat,rows,n=32):
    strip(mat,[[(w*cos(i*tau/n),y+d*sin(i*tau/n),z) for i in range(n)]
               for z,w,d,y in rows],n,caps=True)


def _gilded_head(crowned):
    """A single chased face, slightly inclined towards the worshipper."""
    from math import exp, sqrt

    # Jaw, malar plane and temples. Add both the recessed and the burnished
    # parts of the features to this surface, including the bridge of the nose.
    profile=[(1.565,.048,.066,-.152),(1.581,.113,.133,-.101),(1.61,.178,.184,-.073),
             (1.659,.235,.222,-.04),(1.718,.268,.247,-.019),(1.801,.298,.27,-.004),
             (1.86,.306,.268,.002),(1.924,.307,.273,.002),(2.02,.303,.272,.003),
             (2.114,.283,.247,.009),(2.21,.217,.2,.018),(2.269,.118,.111,.024),
             (2.286,.023,.023,.026)]
    def section(z):
        for lo,hi in zip(profile,profile[1:]):
            if z<=hi[0]:
                f=(z-lo[0])/(hi[0]-lo[0])
                return tuple(a+(b-a)*f for a,b in zip(lo[1:],hi[1:]))

    def incline(x,y,z):
        return (x,y-.15*(z-1.8),z+.15*y)

    def relief(x,z):
        x=abs(x)
        def hill(cx,h,w,d):
            return exp(-((x-cx)/w)**2-((z-h)/d)**2)
        smile=1.683+.012*(x/.086)**2
        return (.025*hill(.153,1.797,.094,.072)-.017*hill(.124,1.876,.094,.038)
                +.018*hill(.122,1.933,.105,.034)+.043*hill(0,1.862,.039,.108)
                +.071*hill(0,1.777,.044,.04)+.043*hill(.047,1.764,.026,.024)
                +.009*hill(.018,1.727,.012,.03)+.021*hill(0,1.697,.105,.067)
                +.024*hill(.025,smile+.012,.047,.012)+.025*hill(0,smile-.014,.061,.013)
                +.018*hill(0,1.611,.092,.033)-.008*hill(.095,1.696,.018,.02))

    def feature(x,z,offset=0):
        w,d,y=section(z)
        return incline(x,y-d*sqrt(1-(x/w)**2)-relief(x,z)-offset,z)

    n=100 if crowned else 56
    rows=[]
    for lo,hi in zip(profile,profile[1:]):
        steps=max(1,round((hi[0]-lo[0])/(.008 if crowned and lo[0]<1.925 else .019)))
        for k in range(steps):
            z=lo[0]+(hi[0]-lo[0])*k/steps
            w,d,y=section(z)
            row=[]
            for i in range(n):
                # Concentrate samples around the central ridge and lips.
                a=(i/n-.5)*tau
                a-=.58*sin(a)
                x=w*sin(a)
                row.append(incline(x,y-d*cos(a)-(relief(x,z) if cos(a)>0 else 0),z))
            rows.append(row)
    strip('gold',rows,n,caps=True)
    for s in (-1,1):
        # Low, sweeping willow brows; a very narrow strip of dark enamel
        # remains below each heavy lid. The outer canthus rolls upwards.
        brow=[]
        lid=[]
        crease=[]
        for i in range(17):
            t=i/16
            x=s*(.05+.155*t)
            z=1.872+.015*t-.016*sin(pi*t)
            lid.append(feature(x,z,.007))
            crease.append(feature(x,z+.013+.014*sin(pi*t),.006))
            brow.append(feature(s*(.035+.205*t),1.925+.036*sin(pi*t*.95)+.006*t,.003))
        path('#492a1a',brow,[.002+.009*sin(pi*i/16)**.6 for i in range(17)])
        path('gold',crease,[.003+.017*sin(pi*i/16) for i in range(17)],10)
        path('#321d15',lid,[.002+.005*sin(pi*i/16) for i in range(17)])
        path('bronze',[feature(s*x,z,.003) for x,z in
             ((.017,1.747),(.028,1.752),(.039,1.753),(.052,1.75))],[.002,.005,.005,.002])
        # Drawn-out lobes with the fold of the helix returning into the bowl.
        with group(None,(s*.299,.003,0)):
            _ovals('gold',[(1.579,.016,.022,-.019),(1.593,.038,.042,-.018),
                   (1.642,.043,.049,-.013),(1.741,.047,.061,.009),(1.859,.073,.072,.012),
                   (1.924,.066,.066,.008),(1.948,.032,.037,.009)],16)
            path('bronze',[(s*.012,-.043,1.637),(s*.022,-.05,1.763),
                 (s*.047,-.049,1.87),(s*.031,-.05,1.905),(0,-.053,1.873)],
                 [.006,.014,.024,.019,.006])
            path('gold',[(s*.023,-.044,1.62),(s*.043,-.039,1.756),
                 (s*.068,-.032,1.849),(s*.058,-.038,1.91),(s*.034,-.039,1.932),
                 (0,-.052,1.915)],[.006,.013,.017,.016,.013,.007])
    mouth=[]
    for j in range(-12,13):
        t=j/12
        mouth.append(feature(.091*t,1.683+.012*t*t+.002*cos(t*2*pi),.002))
    path('#73351e',mouth,[.001+.004*sin(pi*i/24) for i in range(25)])
    ball('silk',feature(0,1.98,.003),(.012,.009,.012),12,6)


def _diadem():
    # Dark cast-metal diadem. Five larger aureoles span the front, with a
    # smaller figure seated on a lotus within each pierced flame.
    with group(None,(0,-.045,0)):
        ring('bronze',(0,0,0),[(.278,2.003),(.323,2.011),(.339,2.066),(.349,2.137),
             (.372,2.253),(.341,2.253),(.317,2.17),(0,2.151)],48)
        for h,r in ((2.02,.328),(2.074,.343),(2.139,.355)):
            ring('gold',(0,0,h),[(r-.012,-.009),(r+.005,-.005),(r+.006,.004),(r-.009,.009)],48)
        for j in range(36):
            a=j*tau/36
            ball('gold' if j%3 else '#883724',(.339*sin(a),-.339*cos(a),2.049),(.017,)*3,7,4)
        for j in range(10):
            with group(None,(0,0,0),j*tau/10):
                top=2.505+.061*cos(j*2.31)
                for s in (-1,1):
                    path('bronze',[(s*.072,-.339,2.096),(s*.116,-.364,2.202),
                         (s*.126,-.396,2.296),(s*.106,-.427,2.37),(s*.049,-.449,2.434),
                         (0,-.473,top)],[.022,.026,.021,.019,.025,.005],9)
                    path('gold',[(s*.034,-.383,2.161),(s*.073,-.401,2.229),
                         (s*.08,-.42,2.305),(s*.058,-.438,2.366),(0,-.453,2.424)],
                         [.009,.011,.008,.009,.004])
                    path('bronze',[(s*.084,-.388,2.192),(s*.124,-.414,2.246),
                         (s*.122,-.456,2.282),(s*.106,-.461,2.27),(s*.101,-.449,2.255)],
                         [.013,.017,.015,.013,.006])
                ball('gold',(0,-.399,2.204),(.073,.036,.023),10,5)
                ball('gold',(0,-.401,2.252),(.045,.032,.055),10,6)
                ball('gold',(0,-.415,2.324),(.032,.031,.038),10,6)
                ball('bronze',(0,-.412,2.358),(.019,.02,.018),8,4)
                ball('#8d351d',(0,-.378,2.12),(.024,.02,.031),8,5)
        for s in (-1,1):
            for j in range(3):
                x=s*(.347+.032*j)
                z=1.712+.052*j
                path('bronze',[(s*.317,.014,2.166),(x,.038,2.052),(x,.082,z)],.008,5)
                for i in range(7):
                    ball('gold',(x,.082-.044*i/7,z+(2.052-z)*i/7),(.017,)*3,7,4)
                ball('#873523',(x,.082,z-.028),(.017,.017,.031),8,5)


def _folded_robe(mat,crowned):
    # Continuous folds run over both bent knees. A scalloped hem hangs lower
    # at the centre; the compressed waves relax as they approach the waist.
    rows=[]
    n=112 if crowned else 64
    for k in range(26):
        t=k/25
        row=[]
        for i in range(n):
            a=i*tau/n
            knee=sin(a)**2
            phase=6*pi*t+4*knee+1.2*sin(3*a+t)
            fold=(.027*sin(phase)+.008*sin(phase*2))*(1-.54*knee)
            w=.968+.17*sin(pi*t)-.365*t**5
            d=.717+.106*sin(pi*t)-.22*t**4
            row.append(((w+fold)*sin(a),-(d+fold)*cos(a),.005+.541*t+.056*knee*sin(pi*t)))
        rows.append(row)
    strip(mat,rows,n,caps=True)
    # A wide slung kāṣāya panel crosses the lap, rolling back at its hem.
    for s in (-1,1):
        rows=[]
        for i in range(24):
            t=i/23
            row=[]
            for j in range(36):
                b=tau*j/36
                u=cos(b)
                x=s*(.016+.977*t)
                y=-.79+.394*t**2-.045*sin(pi*t)-.052*sin(b)
                y-=(.017*sin(10*u+3*t)+.009*sin(17*u-2*t))*sin(b)
                z=.307+.116*sin(2.57*t)+.138*u*(1-.37*t)+.023*s*sin(pi*t)
                row.append((x,y,z))
            rows.append(row if s>0 else row[::-1])
        strip(mat,rows,36,caps=True)
    for s in (-1,1):
        # Full, hollow-edged sleeves; the gold arm emerges inside the cuff.
        rows=[]
        for h,w,d,x,y,amp in ((1.024,.19,.21,.65,-.173,1),(1.012,.225,.242,.651,-.174,1),
               (1.039,.259,.262,.649,-.165,.98),(1.124,.263,.264,.64,-.152,.76),
               (1.244,.264,.279,.608,-.12,.57),(1.368,.263,.284,.555,-.095,.34),
               (1.47,.23,.274,.477,-.061,.18),(1.527,.211,.219,.372,-.04,.09),
               (1.542,.173,.169,.26,-.031,0)):
            row=[]
            for j in range(40):
                a=tau*j/40
                dr=amp*(.031*cos(6*a+s*h*4)+.014*sin(3*a))
                row.append((s*x+(w+dr)*cos(a),y+(d+dr)*sin(a),h+.064*amp*sin(5*a+s)))
            rows.append(row)
        strip(mat,rows,40,caps=True)
        path('gold' if crowned else 'bronze',rows[1]+rows[1][:1],.007,5)
        # Heavy lapels sweep from behind the neck across the chest.
        rows=[]
        for i in range(29):
            t=i/28
            row=[]
            for j in range(36):
                a=tau*j/36
                u=cos(a)
                x=s*(.378-.793*t**1.64+(.133+.027*sin(5*t))*u)
                y=-.089-.35*sin(t*pi*.72)-.072*sin(a)-.049*s*t
                y-=.021*sin(u*8+t*3)*sin(a)
                z=1.515-.956*t+.075*u*sin(pi*t)
                row.append((x,y,z))
            rows.append(row if s>0 else row[::-1])
        strip(mat,rows,36,caps=True)
        path('gold' if crowned else 'bronze',[r[1] for r in rows],.008,6)


def _votive_hand(s,h):
    # The heel of each palm narrows into the wrist. Offset knuckles and
    # successively shorter phalanges leave a legible seam between the palms.
    rows=[]
    for z,x,w,d in ((-.051,.119,.074,.079),(.002,.081,.073,.086),(.056,.057,.057,.103),
                    (.118,.049,.048,.101),(.157,.043,.041,.092),(.177,.037,.033,.079)):
        rows.append([(s*x+w*cos(a),-.636+d*sin(a),h+z) for a in (i*tau/20 for i in range(20))])
    strip('gold',rows,20,caps=True)
    for j,length in enumerate((.132,.159,.17,.149)):
        y=-.707+.047*j
        top=h+.14+length
        r=.021+.002*(j!=0)
        path('gold',[(s*.037,y,h+.123),(s*.039,y,h+.164),
             (s*.032,y+.005,h+.14+.5*length),(s*.022,y+.012,top-.031),
             (s*.019,y+.017,top-.009),(s*.018,y+.018,top)],
             [r,r+.003,r,r*.89,r*.73,0],10)
        ball(BRASS,(s*.037,y+.014,top-.026),(.004,.012,.016),8,4)
    path('gold',[(s*.075,-.592,h+.013),(s*.073,-.555,h+.059),
         (s*.054,-.53,h+.112),(s*.033,-.528,h+.149),(s*.025,-.525,h+.159)],
         [.042,.039,.031,.023,.009],10)
    for j in range(16):
        a=j*tau/16
        ball('bronze',(s*(.171+.06*sin(a)),-.585+.102*cos(a)+.025*sin(a),
             h-.046+.085*sin(a)-.019*cos(a)),(.021,)*3,8,5)


def _image(crowned=True,pose=0):
    """Seated bronze Vairocana with joined palms; smaller disciples wear no crown."""
    robe='bronze' if crowned else '#92602e'
    _ovals('gold' if crowned else robe,[(.39,.597,.455,.011),(.51,.612,.507,.012),
            (.655,.59,.48,.016),(.836,.57,.441,.016),(1.019,.6,.415,.017),
            (1.191,.668,.431,.048),(1.302,.7,.412,.055),(1.428,.63,.358,.061),
            (1.498,.452,.29,.05),(1.533,.286,.234,.021),(1.566,.212,.203,.017),
            (1.608,.206,.198,.015),(1.687,.218,.213,.017)],44)
    _folded_robe(robe,crowned)
    for s in (-1,1):
        wrist=.94 if crowned or pose==0 else .549+.183*(s==1 and pose==1)
        path('gold',[(s*.64,-.137,1.207),(s*.664,-.189,1.032),(s*.667,-.237,.911),
             (s*.648,-.304,.791),(s*.613,-.364,.743),(s*.547,-.417,.725),
             (s*.454,-.473,.746 if wrist>.9 else .674),(s*.33,-.526,.799 if wrist>.9 else .621),
             (s*.218,-.572,wrist-.065),(s*.12,-.614,wrist-.016),(s*.085,-.63,wrist+.022)],
             [.155,.15,.139,.132,.127,.137,.144,.127,.098,.081,.067],22)
        _votive_hand(s,wrist)
    _gilded_head(crowned)
    if crowned:
        _diadem()


def _lotus_relief():
    # Low relief, not freestanding figurines: sculpt only the exposed half.
    # Each petal rolls forward at the lip, returning into the bronze drum.
    for mat,profile in (
        ('bronze',[(-.056,.009,-.006,.011),(-.031,.039,-.002,.015),
                   (.007,.044,.004,.024),(.034,.031,.004,.024),(.054,.005,.003,.009)]),
        ('bronze',[(-.034,.021,-.011,.017),(-.026,.034,-.009,.028),
                   (-.017,.031,-.012,.029),(-.014,.02,-.011,.026),
                   (.006,.022,-.008,.025),(.011,.013,-.009,.021)]),
        ('gold',[(.009,.008,-.019,.012),(.019,.012,-.016,.017),
                 (.028,.01,-.016,.015),(.034,.005,-.015,.009)])):
        verts=[]
        faces=[]
        for z,w,y,d in profile:
            for j in range(6):
                a=(j/5-.5)*pi
                verts.append((w*sin(a),y-d*cos(a),z))
                k=len(verts)-1
                if j and k>6:
                    faces.append((k-7,k-6,k,k-1))
        mesh(mat,verts,faces,True)


def _baldachin():
    # Gilt pendants hang from an octagonal canopy above the crown.
    rod(WOOD,(0,0,2.802),(0,0,2.914),.092,n=12)
    ring(WOOD,(0,0,0),[(0,2.659),(.623,2.659),(.683,2.682),(.697,2.735),
                       (.649,2.756),(.639,2.811),(0,2.811)],8)
    for z,r in ((2.655,.622),(2.694,.69),(2.751,.677)):
        ring('gold',(0,0,z),[(r-.047,-.009),(r+.008,-.004),(r+.009,.007),(r-.035,.012)],8)
    for j in range(8):
        with group(None,(0,0,0),(j+.5)*pi/4):
            for i in range(-3,4):
                x=.072*i
                z=2.592+.047*(i/3)**2
                ball('gold',(x,-.609,z),(.021,.021,.026),8,5)
                rod('bronze',(x,-.609,2.669),(x,-.609,z),.006,n=5)
                if not i and j not in (0,7):
                    rod('#7d301b',(0,-.609,z),(0,-.609,2.172),.009,n=6)
                    for k in range(5):
                        h=2.505-k*.069
                        ring('gold',(0,-.609,h),[(0,-.031),(.048,-.025),(.032,-.008),(.016,.016),(0,.018)],10)
                    ring('damask:#892b1a',(0,-.609,2.171),[(0,-.109),(.031,-.104),(.013,.003),(0,.011)],10)


def _shrine(x,y,z,size):
    with group(None,(x,y,z),scale=size):
        # Thousand-leaf throne: the number of castings increases with the
        # circumference of the bowl. Alternate rows overlap like fish scales.
        rows=[(.166,1.002,74),(.245,1.036,76),(.324,1.071,78),(.403,1.105,80),
              (.482,1.138,82),(.561,1.167,84),(.64,1.192,86),(.719,1.211,86),
              (.798,1.225,88),(.877,1.234,88),(.956,1.238,89),(1.035,1.236,89)]
        ring('bronze',(0,0,0),[(0,0),(1.198,0),(1.203,.035),(1.165,.072),(.981,.112)]
             +[(r,h) for h,r,count in rows]+[(1.233,1.077),(1.178,1.108),(0,1.108)],80)
        for j,(h,r,count) in enumerate(rows):
            for i in range(count):
                a=(i+j*.5)*tau/count
                with instance('JC_lotus_relief',(r*sin(a),-r*cos(a),h),a) as new:
                    if new:
                        _lotus_relief()
        for h,r in ((.042,1.2),(.111,1.006),(1.081,1.234)):
            ring('gold',(0,0,h),[(r-.035,-.014),(r+.009,-.006),(r+.011,.003),(r-.032,.017)],80)
        with instance('JC_Vairocana',(0,0,1.104)) as new:
            if new:
                _image()
        if size>2:
            with group(None,(0,0,1.104)):
                _baldachin()
            # The low white marble balustrade encircling the central throne.
            box(STONE,(0,0,-.048),(2.752,2.754,.094))
            for i in range(4):
                with group(None,(0,0,0),i*pi/2):
                    for j in range(-3,3):
                        u=j*.444
                        box(STONE,(u,-1.332,.089),(.055,.055,.18))
                        box(STONE,(u,-1.332,.179),(.066,.066,.025))
                        ball(STONE,(u,-1.332,.203),(.029,.029,.028),8,5)
                        box(STONE,(u+.222,-1.332,.078),(.042,.039,.09))
                    for h in (.029,.127):
                        box(STONE,(0,-1.332,h),(2.663,.042,.035))


def _altar(x,y,z,size):
    with group(None,(x,y,z),scale=size):
        for s in (-1,1):
            for t in (-1,1):
                path(RED,[(s*2.155,t*.334,0),(s*2.063,t*.348,.223),(s*2.105,t*.335,.974)],
                     [.102,.081,.098],8)
            path('bronze',[(s*1.493,0,1.042),(s*2.293,0,1.068),(s*2.466,0,1.413)],.104)
            _flowers(s*1.514,0,1.101)
            ring('patina',(s*.947,0,1.101),[(0,0),(.173,0),(.178,.034),(.15,.047),
                 (.14,.081),(.071,.113),(.054,.155),(.051,.248),(.081,.269),(.084,.291),
                 (.061,.311),(.086,.327),(.156,.358),(.164,.384),(.162,.402),
                 (.147,.406),(.128,.38),(0,.379)],24)
            ring('gold',(s*.947,0,1.49),[(.155,-.009),(.168,-.007),(.167,.002),(.159,.004)],24)
            ring('#b12719',(s*.947,0,1.477),[(0,0),(.06,0),(.059,.55),(.051,.562),(.029,.545),(0,.548)],24)
            for j in range(7):
                a=j*tau/7
                path('#c53621',[(s*.947+.055*sin(a),-.055*cos(a),2.03),
                      (s*.947+.059*sin(a),-.059*cos(a),1.999-.032*cos(3*j)),
                      (s*.947+.059*sin(a),-.059*cos(a),1.97-.053*cos(3*j))],[.009,.006,.009])
            path('candle',[(s*.947,0,2.031),(s*.947,0,2.067),(s*.947-.004,0,2.093),
                 (s*.947-.012,0,2.121),(s*.947-.008,0,2.158)],[.009,.032,.027,.015,0],12)
        box(WOOD,(0,0,1.019),(4.651,.905,.159))
        box(RED,(0,0,.759),(4.226,.693,.397))
        for i in range(-4,5):
            box('bronze',(i*.45,-.367,.767),(.419,.052,.337))
            for j in range(8):
                a=j*pi/4
                path('gold',[(i*.45+.043*sin(a),-.413,.767+.043*cos(a)),
                     (i*.45+.085*sin(a),-.407,.767+.085*cos(a)),
                     (i*.45+.133*sin(a),-.396,.767+.133*cos(a))],[.014,.026,.004])
            ball(BRASS,(i*.45,-.403,.767),(.044,.021,.044))
        ring('patina',(0,0,1.101),[(.224,0),(.16,.08),(.263,.132),(.276,.237),(.284,.271),(.244,.272),(.201,.162),(0,.16)])
        for j in range(5):
            rod('wood',(j*.038-.077,0,1.27),(j*.044-.089,0,1.659+.033*sin(j)),.006,n=5)
        for s in (-1,1):
            for i in range(5):
                p=(s*(.539+.111*sin(i*pi/2)*(i!=4)),.111*cos(i*pi/2)*(i!=4),1.201+.108*(i==4))
                ring('mapleGold',p,[(0,-.061),(.044,-.068),(.072,-.049),(.082,-.012),
                     (.079,.029),(.064,.055),(.031,.069),(0,.058)],14)
                ball('leafDark',(p[0],p[1],p[2]+.065),(.013,.015,.008),7,4)
            ring('bronze',(s*.539,0,1.1),[(0,0),(.111,.002),(.112,.021),(.208,.039),
                 (.209,.051),(.189,.048),(.121,.033),(0,.032)],24)


def _cushion(x,y,z):
    with instance('JC_prayer_mat',(x,y,z)) as new:
        if new:
            ring('cloth:#95341e',(0,0,0),[(0,0),(.309,0),(.368,.052),(.367,.115),(.328,.16),(0,.172)])
            ring('#daa556',(0,0,0),[(.363,.105),(.374,.117),(.358,.131)])
            ring('cloth:#db9128',(0,0,0),[(.327,.162),(.301,.182),(.14,.185),(0,.173)])


def _tower():
    with group(None,(10,1,2.35)):
        _flags(0,0,0,13.3,11.9,-.822)
        _stairs(0,-5.95,-.8,5.82,.8,5)
        # Ksitigarbha shrine below the bell; windows and the twin staircase
        # make the lower level traversable from the front doors to the balcony.
        for s in (-1,1):
            _moon_wall(s*4.38,-5,3.24,5.33,.79,2.945)
            _plate('left' if s==-1 else 'right',s*3.74,-5.32,2.636,1.246,4.924,None)
            for x in (2.74,5.91):
                box(RED,(s*x,-5,2.704),(.357,.483,5.407))
            box(RED,(s*.932,-5,2.311),(.128,.221,4.621))
            box(YELLOW,(s*5.96,0,.523),(.27,9.893,1.046))
            with group(None,(s*5.96,0,0),s*pi/2):
                _screen(0,0,1.044,9.925,3.58,8)
                for x in (-2.5,0,2.5):
                    box(RED,(x,0,2.579),(.22,.301,5.16))
            _post(s*2.671,-2.471,0,5.72,.241)
            _post(s*2.671,2.916,0,5.72,.241)
            _light(s*2.019,-1.982,3.899,1.88)
        box('plaster',(0,5,2.72),(12,.305,5.44))
        for j in range(4):
            a,d=(6,5) if not j%2 else (5,6)
            with group(None,(0,0,0),j*pi/2):
                box(WOOD,(0,-d,5.036),(2*a,.444,.946))
                for i in range(5):
                    _dougong(a*(i-2)/2,-d,4.67,0,.97)
        box(RED,(0,2.28,2.163),(5.122,.272,4.326))
        box('#d69e53',(0,2.101,2.419),(3.141,.116,3.209))
        box(STONE,(0,.911,.303),(4.353,2.43,.606))
        _shrine(0,1.084,.606,.875)
        _altar(0,-.836,0,.863)
        for x in (-.85,0,.85):
            _cushion(x,-2.253,.008)
        for k in range(2):
            x=-4.921+1.318*k
            s=1-2*k
            for i in range(17):
                y=s*(-2.4+i*.3)
                z=3*k+3*(i+1)/17
                box(WOOD,(x,y,z-.074),(1.288,.306,.146))
                if i%4==0:
                    box(RED,(x+.59,y,z+.415),(.068,.068,.891))
            for t in (-1,1):
                beam(WOOD,(x+t*.46,-2.55*s,3*k-.091),(x+t*.46,2.55*s,3*k+2.909),.136,.211)
            beam(RED,(x+.59,-2.4*s,3*k+1.03),(x+.59,2.4*s,3*k+3.85),.09,.09)
        box(WOOD,(-4.269,3.22,2.912),(2.63,1.34,.176))
        # Deck perimeter and trimmer joists leave a real stair opening.
        for x,y,w,d in ((1.849,0,10.601,11.78),(-6.467,0,1.363,11.78),
                        (-4.618,-4.221,2.332,3.338),(-4.618,4.908,2.332,1.962)):
            box(WOOD,(x,y,5.819),(w,d,.362))
        for i in range(-6,7):
            x=i*.949
            if -5.8<x<-3.45:
                continue
            box(RED,(x,0,5.53),(.195,10.34,.26))
        for x in (-5.728,-3.441):
            box(RED,(x,.689,6.827),(.099,6.481,.104))
            for i in range(9):
                box(WOOD,(x,-2.497+.8*i,6.398),(.065,.065,.841))
        _roof(8.04,6.86,5.408,6.728,5.586,.534,.988)
        _balcony(6.991,5.77,6)
        with group(None,(0,0,6)):
            _bell_room()
        _roof(7.523,6.441,11.643,5.043,4.003,1.189,1.31)
        for j in range(4):
            a,d=(5.011,3.968) if not j%2 else (3.968,5.011)
            with group(None,(0,0,0),j*pi/2):
                _screen(0,-d,12.755,2*a,2.42,8)
                for i in range(5):
                    x=a*(i-2)/2
                    box(RED,(x,-d,14.021),(.286,.32,2.751))
                    _dougong(x,-d,14.613,0,.959)
                box(WOOD,(0,-d,15.13),(2*a,.369,.432))
        # Closes the roof void above the upper lattice, not the bell chamber.
        box(WOOD,(0,0,12.774),(10.13,8.043,.145))
        _plate('tower',0,-4.343,14.008,1.091,2.011,BRASS)
        _roof(6.343,5.213,15.372,2.924,1.814,1.422,1.32,top=True)


def _arhats():
    for s in (-1,1):
        with group(None,(s*14.93,0,0),-s*pi/2):
            box(STONE,(0,0,.74),(18.555,1.89,1.48))
            box(WOOD,(0,0,1.514),(18.819,1.982,.121))
            box('paper',(0,.809,2.927),(18.653,.127,2.805))
            box(WOOD,(0,0,4.361),(18.897,1.921,.162))
            for i in range(9):
                u=2.041*(i-4)
                with instance('JC_arhat_'+str(i%3),(u,0,1.586),.148*sin(i*3.73),.711+.029*sin(i*4.84)) as new:
                    if new:
                        _image(False,i%3)
                _screen(u,-.981,3.826,2.041,.436,3)
            for j in range(10):
                box(RED,(2.041*(j-4.5),-.887,2.911),(.083,.095,2.726))
            for j in range(85):
                rod('slate',((j-42)*.219,-1.164,4.28),((j-42)*.219,.91,4.879),.101,n=7)


def _hall():
    with group(None,(-9,24,3.05)):
        _flags(0,-.73,0,34.633,23.54,-1.525,1.69)
        _stairs(0,-12.5,-1.5,7.999,1.5,9)
        for j in range(4):
            a,b=(16,10.5) if not j%2 else (10.5,16)
            n=7 if not j%2 else 5
            w=2*a/n
            with group(None,(0,0,0),j*pi/2):
                box(WOOD,(0,-b,7.212),(2*a,.389,1.251))
                for i in range(n+1):
                    x=i*w-a
                    if i<n:
                        box(STONE,(x,-b,3.796),(.421,.44,7.591))
                        _dougong(x,-b,6.828,0,1.275)
                    if i==n:
                        continue
                    mid=x+w/2
                    if j%2:
                        box('plaster',(mid,-b,2.67),(w-.006,.336,5.34))
                        _screen(mid,-b,5.341,w,1.314,4)
                    elif i!=3:
                        for k in range(4):
                            u=mid+w*(k-1.5)/4
                            box(RED,(u,-b,.988),(w*.249,.19,1.976))
                            box(WOOD,(u,-b-.107,1.07),(w*.207,.054,1.403))
                            box(RED,(u,-b-.146,1.07),(w*.183,.047,1.24))
                            box(RED,(u,-b,4.762),(w*.249,.196,.503))
                            for t in (-1,1):
                                box(RED,(u+t*w*.118,-b,3.304),(.071,.213,6.608))
                        _screen(mid,-b,1.97,w,2.55)
                        _screen(mid,-b,5.006,w,1.657)
                    else:
                        _screen(mid,-b,5.334,w,1.307)
                        box(RED,(mid,-b,5.239),(w,.256,.214))
                        for s in (-1,1):
                            box(RED,(s*2.063,-b+1.041,2.541),(.162,2.137,5.082))
                # Supported upper clerestory and double ring of purlins.
                c,d=(12,6.5) if not j%2 else (6.5,12)
                _screen(0,-d,9.551,c*2,3.542,12)
                for i in range(9):
                    u=c*(i/4-1)
                    box(RED,(u,-d,11.316),(.261,.311,4.256))
                    _dougong(u,-d,12.832,0,1.117)
                box(WOOD,(0,-d,13.323),(2*c,.417,.64))
                box('#36534b',(0,-d,9.864),(2*c,.452,.439))
        _roof(18.732,13.232,7.992,11.898,6.398,1.908,1.242,True)
        _roof(14.468,8.968,13.859,8.219,2.719,2.983,1.556,True,True)
        _plate('hall',0,-10.917,6.436,6.678,1.87,BRASS)
        _plate('equal',0,-6.855,11.479,5.239,1.781,BRASS)
        for x in (-12,-8,-4.59,4.59,8,12):
            for y in (-6.5,-2.75,3.798,6.5):
                _post(x,y,0,13.611,.319)
            box(RED,(x,0,13.39),(.453,13.375,.563))
            for s in (-1,1):
                beam(RED,(x,s*6.5,12.058),(x,s*4.907,13.291),.333,.411)
                beam(WOOD,(x,s*6.5,13.644),(x,0,18.017),.256,.286)
        for y in (-6.5,-2.75,3.798,6.5):
            box(RED,(0,y,13.217),(24.416,.483,.559))
        for j in range(-9,10):
            box(WOOD,(j*1.327,0,13.925),(.116,13.215,.153))
        for j in range(-5,6):
            box(RED,(0,j*1.266,13.873),(24.216,.163,.18))
        for s in (-1,1):
            _light(5*s,-3,4.95,8.13)
            _light(9.866*s,4.283,5.154,8.726)
            _shrine(8.21*s,1.809,.037,1.104)
            _altar(8.21*s,-.647,0,1.033)
            for j in range(7):
                # Suspended strips of embroidered brocade, as in the side aisles.
                x=s*(6.33+j*.489)
                box('damask:#d18e37',(x,-4.441,8.427),(.435,.028,9.542))
                for h in (3.826,6.111,12.612):
                    box('damask:#952614',(x,-4.463,h),(.43,.035,.264))
                    ball('gold',(x,-4.483,h),(.071,.016,.083))
            for i in range(3):
                for j in range(3):
                    _cushion(s*(1.897+1.192*i),-4.761-j*1.431,0)
        _arhats()
        for i in range(4):
            box(STONE,(0,1.919,.24+i*.486),(9.012-i*.24,7.907-i*.331,.484))
        _shrine(0,2,1.947,2.818)
        _altar(0,-2.721,0,1.482)
        person(-5.829,-5.288,0,'monk',2.729)


def _lion_plinth():
    # Incised cloud spandrels behind the triangular brocade hanging.
    for z,w,h in ((.076,1.571,.152),(.185,1.478,.066),(.256,1.389,.076),
                  (.557,1.294,.526),(.827,1.363,.063),(.887,1.472,.057),(.975,1.546,.127)):
        box('stone',(0,0,z),(w,w*1.134,h))
    for i in range(4):
        with group(None,(0,0,0),i*pi/2):
            y=-.734 if i%2==0 else -.647
            width=.604 if i%2==0 else .694
            for z in (.335,.762):
                rod(STONE,(-width,y,z),(width,y,z),.023,n=8)
            for s in (-1,1):
                rod(STONE,(s*width,y,.335),(s*width,y,.762),.023,n=8)
                for k in range(3):
                    u=width-.103-.18*k
                    v=.456+.109*(k%2)
                    pts=[]
                    for j in range(18):
                        a=j*.499
                        r=.119-.006*j
                        pts.append((s*(u+r*cos(a)),y-.009,v+r*sin(a)))
                    path('stone',pts,[.026-.0008*j for j in range(18)],6)
            if i==0:
                rows=[]
                for z,w,d in ((.182,.013,.024),(.244,.092,.046),(.771,.569,.044),
                              (.839,.589,.092),(.931,.598,.145),(1.019,.609,.15)):
                    rows.append([(-w,y-d,z),(w,y-d,z),(w,y+.014,z),(-w,y+.014,z)])
                strip('stone',rows,4,smooth=False,caps=True)
                for s in (-1,1):
                    path(STONE,[(0,y-.027,.185),(s*.082,y-.049,.244),
                         (s*.566,y-.048,.77),(s*.589,y-.094,.836),(s*.603,y-.152,.933),
                         (s*.601,y-.151,1.014)],.015)
                for j in range(8):
                    a=j*pi/4
                    path(STONE,[(r*sin(a),y-.048,.625+r*cos(a))
                                for r in (.043,.103,.162)],[.012,.032,.005])


def _lion(s):
    """Crouching guardians, turned slightly inward, one paw on the brocade ball."""
    with instance('JC_guardian_base',(0,0,0)) as new:
        if new:
            _lion_plinth()
    m='stone'
    with group(None,(0,0,1.029),-s*.118):
        ball(m,(0,.224,.539),(.463,.455,.487),18,11)
        ball(m,(0,.021,.903),(.433,.394,.533),16,10)
        path(m,[(0,.521,.513),(s*.261,.658,.726),(s*.289,.607,1.103),
                (s*.179,.524,1.342)],[.104,.103,.083,.044])
        ball(m,(s*.166,.512,1.253),(.186,.157,.241))
        for t in (-1,1):
            ball(m,(t*.354,.228,.392),(.235,.395,.353))
            ball(m,(t*.4,.103,.083),(.191,.318,.083))
            h=.45 if s==t else .09
            path(m,[(t*.316,-.077,.961),(t*.364,-.157,.829),(t*.368,-.259,.678),
                 (t*.347,-.353,.54),(t*.325,-.396,(h+.54)/2),(t*.314,-.443,h+.054),
                 (t*.31,-.512,h)],[.152,.204,.18,.152,.126,.135,.129],16)
            ball(m,(t*.306,-.513,h),(.183,.173,.107),14)
            for k in range(4):
                x=t*.302+.084*(k-1.5)
                y=-.683+.023*abs(1.5-k)
                ball(m,(x,y,h),(.053,.097,.078),10,6)
                path(STONE,[(x,y-.058,h+.039),(x,y-.088,h+.026),
                     (x,y-.109,h-.009),(x,y-.112,h-.046)],[.028,.027,.019,.004])
            for j in range(3):
                path(STONE,[(t*(.383+.035*j),-.253,.88),(t*(.441+.023*j),-.32,.797),
                     (t*(.431+.023*j),-.389,.721),(t*(.405+.02*j),-.413,.674)],
                     [.008,.025,.021,.004])
        ball(m,(s*.311,-.516,.214),(.215,.215,.215),14)
        for j in range(3):
            a=j*pi/3
            path(STONE,[(s*.311+.219*cos(t)*cos(a),-.516+.219*cos(t)*sin(a),.214+.219*sin(t))
                        for t in (k*pi/12 for k in range(25))],.016)
        ball(m,(0,-.131,1.297),(.479,.462,.462),24,15)
        # Spirals taper along the dome rather than sitting as rings on it.
        for j,(r,z,count) in enumerate(((.432,1.145,12),(.472,1.335,13),
                                         (.414,1.522,12),(.295,1.674,10),(.134,1.741,5))):
            for k in range(count):
                a=(k+.43*j)*tau/count
                if sin(a)<-.49 and j<3:
                    continue
                with group(None,(r*cos(a),r*sin(a)-.121,z),a-pi/2):
                    ball(m,(0,0,0),(.136,.115,.132),10,7)
                    pts=[]
                    for l in range(19):
                        b=l*.541+.51*k
                        d=.115-.0054*l
                        pts.append((d*cos(b),.051+.0039*l,d*sin(b)))
                    path(m,pts,[.034-.001*l for l in range(19)],6)
        ball('darkStone',(0,-.529,1.135),(.276,.142,.146),16)
        ball(m,(0,-.498,1.019),(.271,.196,.095),18)
        ball(m,(0,-.615,1.076),(.152,.082,.047),14)
        for t in (-1,1):
            # Scrolled ears, brow ridges and the incised rims of the pupils.
            path(m,[(t*.313,-.149,1.53),(t*.491,-.191,1.632),
                    (t*.566,-.263,1.525),(t*.525,-.324,1.42)],[.103,.123,.095,.038],12)
            path('darkStone',[(t*.412,-.257,1.542),(t*.491,-.298,1.566),
                 (t*.515,-.347,1.494)],[.019,.042,.013])
            ball('darkStone',(t*.19,-.53,1.422),(.121,.087,.11),14)
            ball(STONE,(t*.181,-.578,1.414),(.084,.069,.08),14)
            ball('darkStone',(t*.169,-.638,1.411),(.037,.015,.045),10)
            path(m,[(t*.074,-.58,1.414),(t*.112,-.58,1.493),(t*.202,-.553,1.535),
                 (t*.302,-.515,1.516),(t*.367,-.461,1.56),(t*.389,-.432,1.627)],
                 [.044,.058,.067,.054,.031,.009],10)
            path(m,[(t*.099,-.616,1.39),(t*.173,-.621,1.342),(t*.253,-.591,1.359),
                 (t*.325,-.548,1.424)],[.013,.026,.028,.007])
            ball(m,(t*.123,-.593,1.265),(.176,.134,.095),16)
            ball(m,(t*.294,-.431,1.232),(.131,.154,.157),12)
            for j in range(3):
                path(STONE,[(t*.042,-.723,1.29-j*.034),(t*.144,-.724,1.289-j*.034),
                     (t*.257,-.662,1.284-j*.034),(t*.339,-.582,1.309-j*.024),
                     (t*.376,-.514,1.367-j*.027)],[.006,.015,.021,.016,.004])
            path(STONE,[(t*.154,-.651,1.224),(t*.158,-.673,1.163),
                 (t*.149,-.688,1.119),(t*.127,-.692,1.094)],[.039,.036,.021,.004],9)
            path(m,[(t*.205,-.629,1.06),(t*.246,-.624,1.119),
                 (t*.254,-.609,1.165)],[.039,.024,.004])
            for j in range(2):
                ball(STONE,(t*(.029+.055*j),-.686,1.181),(.033,.027,.038),9,5)
            path(m,[(0,-.697,1.32),(t*.068,-.703,1.37),(t*.124,-.683,1.351),
                 (t*.1,-.676,1.322)],[.048,.057,.043,.027],10)
            ball('darkStone',(t*.083,-.743,1.343),(.034,.013,.019),9,5)
            for j in range(3):
                x=t*(.042+.063*j)
                path(m,[(x,-.652+.016*j,1.024),(x*1.17,-.654+.019*j,.982),
                     (x*1.26,-.611+.021*j,.906),(x*1.13,-.577+.025*j,.876+.021*j)],
                     [.037,.038,.021,.004])
        for j in range(15):
            a=(j-7)*.221
            ball(STONE,(.418*sin(a),-.066-.429*cos(a),.904-.09*cos(a)),(.054,)*3,9,6)
        ring(m,(0,-.507,.68),[(0,-.137),(.089,-.113),(.126,-.074),(.135,-.022),
             (.136,.021),(.117,.081),(.063,.123),(0,.133)],18)
        ring(STONE,(0,-.507,.68),[(.129,-.021),(.149,-.013),(.149,.009),(.128,.022)],18)
        path('darkStone',[(-.081,-.594,.607),(0,-.618,.591),(.081,-.594,.607)],.013)


def _gate():
    with group(None,(-9,-15,2.15)):
        _flags(0,0,0,24.702,7.211,-.639)
        _stairs(0,-3.605,-.6,6.629,.6,4)
        with group(None,(0,0,0),pi):
            _stairs(0,-3.605,-.6,6.629,.6,4)
            _plate('court',0,-3.393,5.108,4.333,1.79,BRASS)
        for s in (-1,1):
            with group(None,(s*5.383,-5.213,-.6)):
                _lion(s)
            for t in (-1,1):
                for k in (5.461,9.819):
                    _moon_wall(s*k,t*3,4.355,5.977,1.011,2.721)
                box(RED,(s*3.21,t*3,3.109),(.32,.493,6.217))
                box(WOOD,(s*2.313,t*3,2.039),(1.525,.338,4.078))
                for j in range(3):
                    box(RED,(s*2.307,t*3.172,.728+j*1.311),(1.319,.108,1.142))
                _post(s*7.65,t*2.961,0,6.09,.162,WOOD)
                _post(s*11.948,t*2.967,0,6.09,.186,WOOD)
                _post(s*3.179,t*1.708,0,6.432,.214)
                box(WOOD,(s*1.587,t*1.671,1.966),(.172,2.61,3.931))
            with group(None,(s*12,0,0),s*pi/2):
                _moon_wall(0,0,6.01,5.964,.956,2.711)
            box(WOOD,(0,s*3,5.961),(24.348,.47,.592))
            box(WOOD,(0,s*3,4.946),(6.513,.416,1.928))
            for j in range(7):
                _dougong((j-3)*3.867,s*3,5.54,pi if s==1 else 0,.963)
            # Small devotional bays flank the passage, leaving its axis open.
            with group(None,(s*8.727,0,0),-s*pi/2):
                box(RED,(0,1.344,2.938),(5.526,.318,5.876))
                box(STONE,(0,0,.383),(4.599,2.411,.768))
                _shrine(0,0,.771,1.068)
                _altar(0,-1.817,0,.78)
                _cushion(0,-3.013,.003)
                _light(-1.908,-.539,3.864,2.592)
                _light(1.908,-.539,3.864,2.592)
        for i in range(-6,7):
            box(RED,(i*1.958,0,6.244),(.174,6.948,.362))
        _roof(13.656,4.653,6.402,10.516,1.513,1.419,.864,top=True)
        _plate('gate',0,-3.394,5.091,1.036,2.051,BRASS)


def _boundary(x,y,w,turn):
    with group(None,(x,y,DECK-.042),turn):
        box('stone',(0,0,.291),(w,.49,.631))
        box(YELLOW,(0,0,1.728),(w,.392,2.287))
        box('slate',(0,0,2.851),(w+.119,.781,.175))
        for i in range(round(w/.223)):
            u=.223*(i+.5)-w/2
            for s in (-1,1):
                rod('slate',(u,0,3.064),(u,s*.483,2.842),.083,n=6)
        for j in range(round(w/4)+1):
            box('#b28346',((j/round(w/4)-.5)*w,0,1.528),(.227,.469,2.632))


def _grove(rng):
    def height(x,y):
        q=max(0,min(1,max((y-38)/82,(abs(x+6)-31)/79)))
        return 1.14+q*q*(3-2*q)*(47+8*sin(x*.133+y*.037)+4*sin(y*.169)+7*cos(x*.062))
    verts=[]
    faces=[]
    for j in range(49):
        y=j*3.875-39
        for i in range(73):
            x=(i-36)*3.5
            verts.append((x,y,min(height(x,y),.92*(y+39))))
            k=j*73+i
            if i*j:
                faces.append((k-74,k-73,k,k-1))
    mesh('grassDark',verts,faces,True)
    for j in range(17):
        for i in range(31):
            x=(i-15)*7+rng.uniform(-3,3)
            y=j*8-13+rng.uniform(-4,4)
            if -39<x<25 and y<45:
                continue
            m=rng.choice(('leaf','leafDark','leaf','leafDark','mapleGold'))
            with instance(f'JC_hill_{m}_{i%3}',(x,y,height(x,y)-.772),rng.random()*tau,rng.uniform(.73,1.42)) as new:
                if new:
                    rod('bark',(0,0,0),(.47,0,6.553),.254,.119,6)
                    for k in range(7):
                        a=k*2.4
                        r=3-k*.37
                        crown(m,(r*sin(a),r*cos(a),4.832+k*.846),3.752,3.286,a,1.123)


def _courtyard():
    rng=Random(954)
    _grove(rng)
    _flags(-7,2,DECK,55.528,75.74,1.108,2.039,'stone')
    _boundary(-34,10.5,51,pi/2)
    _boundary(20,10.5,51,pi/2)
    _boundary(-7,36,54,0)
    _boundary(-27.5,-15,13,0)
    _boundary(11.5,-15,17,0)
    # Two old sal trees frame the tower approach. Green and rust tones are
    # interspersed rather than alternating the entire length of the wall.
    for x,y,kind,size in ((-22,-24,'pine',1.874),(-16.81,-22.6,'pine',1.323),
          (1.901,-22.111,'maple',1.439),(5.334,-18.27,'pine',1.977),
          (-26,1.12,'pine',2.388),(-19.72,5.842,'maple',1.371),(-2.3,5.37,'pine',1.463),
          (1.331,-9.551,'maple',1.139),(17.964,-7.313,'pine',1.964),(14.866,11.712,'maple',1.596),
          (-29.467,20.164,'pine',1.935),(-28.71,26.1,'maple',1.116),(16.55,26.91,'pine',2.117)):
        box(STONE,(x,y,1.673),(2.673,2.57,.262))
        box('soil',(x,y,1.804),(2.453,2.339,.093))
        tree(x,y,1.757,kind,size)
        grass(x,y,1.841,1.121,106)
        for _ in range(77):
            a=rng.random()*tau
            r=rng.uniform(1.625,4.813)
            u,v=x+r*sin(a),y+r*cos(a)
            z=DECK+.005
            mesh(rng.choice(('mapleGold','maple','leaf')),
                 [(u-.059,v,z),(u,v-.036,z+.005),(u+.072,v+.03,z),(u,v+.042,z+.023)],[(0,1,2),(2,3,0)])
    # A bronze incense tripod, stone lanterns and the open route up to the hall.
    for s in (-1,1):
        with group(None,(-9+s*6.15,6.671,DECK)):
            ring(STONE,(0,0,0),[(0,0),(.497,0),(.462,.166),(.222,.304),(.143,1.122),
                     (.331,1.183),(.366,1.296),(.241,1.375),(0,1.375)],8)
            for a in range(6):
                rod(STONE,(.235*cos(a*pi/3),.235*sin(a*pi/3),1.314),
                    (.235*cos(a*pi/3),.235*sin(a*pi/3),1.83),.049,n=6)
            ring('slate',(0,0,0),[(0,1.827),(.498,1.817),(.506,1.88),(.22,2.041),(.074,2.192),(0,2.368)],6)
            ball('amberPaper',(0,0,1.56),(.151,.151,.191))
    with group(None,(-9,3.861,DECK)):
        ring('patina',(0,0,0),[(0,.54),(.55,.54),(.817,.787),(.832,1.07),
                       (.718,1.261),(.833,1.296),(.824,1.366),(.687,1.36),(.628,1.143),(0,1.14)],36)
        for i in range(3):
            with group(None,(0,0,0),i*tau/3):
                path('patina',[(0,-.61,.026),(0,-.508,.22),(0,-.494,.646)],[.109,.074,.134])
        for s in (-1,1):
            path('patina',[(s*.724,0,1.083),(s*1.017,0,1.21),(s*1.011,0,1.636),(s*1.16,0,1.744)],.066)
        for i in range(21):
            u,v=rng.uniform(-.447,.447),rng.uniform(-.314,.314)
            rod('wood',(u,v,1.133),(u+.077*sin(i),v,1.625+.116*cos(i)),.009,n=5)
    person(-11.124,2.697,DECK,'monk',2.279)
    person(-6.847,5.717,DECK,'monk',-2.838)
    person(-11.985,12.385,3.05,'monk',-.116)


# A straight threshold and a quiet traverse. Cut from the lifted gaze outside
# to the upper chamber at frame index 8; do not fly through the lattice.
def build():
    _courtyard()
    _gate()
    _hall()
    _tower()
    return [
        ((-11.72,-34.024,3.265),(-9,-17.91,6.012),43),
        ((-9.855,-28.142,3.009),(-9,-17.872,5.337),48),
        ((-9.121,-22.418,3.435),(-9,-15.808,4.166),53),
        ((-9,-15.853,3.708),(-9,13.56,7.165),50),
        ((-8.631,-10.57,3.601),(-8.224,15.876,7.79),53),
        ((-5.851,-9.92,3.633),(-2.396,12.612,7.248),56),
        ((-3.17,-8.518,3.322),(7.836,1.337,8.324),62),
        ((.156,-7.63,3.239),(10.028,1.221,8.021),66),
        ((8.736,-13.721,3.124),(10.051,1.027,8.116),67),
        ((9.68,-12.929,3.181),(10.005,1.064,8.193),68),
        ((10.938,-3.526,10.056),(11.192,1,10.422),62),
        ((11.311,-3.573,9.899),(11.228,1,10.395),62),
        ((11.672,-3.629,9.849),(11.275,.991,10.391),61),
    ]


def angles():
    return [
        ('山門','Jingci gate',((-12.65,-32.361,3.091),(-9.263,-17.555,5.652),46)),
        ('大雄寶殿','Hall of the Great Hero',((-8.453,-10.866,3.474),(-9,16.452,7.818),52)),
        ('千葉寶蓮','The lotus throne',((-9,15.65,5.15),(-9,25,9.2),64)),
        ('梵音弘徹','The bell tower',((9.336,-12.95,3.11),(10.024,.38,7.77),66)),
        ('鐘聲','The bronze bell',((11.341,-3.623,9.884),(11.226,1,10.404),62)),
        ('殿中仰望','Inside the great hall',((-11.2,18.31,5.13),(-8.98,26.2,9.747),79)),
        ('檐下合十','A bow beneath the eaves',((-13.762,8.035,4.342),(-11.988,12.37,3.895),36.5)),
        ('入殿','Crossing the threshold',((-9,15.891,4.64),(-8.84,20.65,3.44),59)),
    ]
