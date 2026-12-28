"""A dark fork in an old flowering tree on the Changqiao shore.

The tower is over half a kilometre behind this tree. The first camera passes
through the fork; the foreground has no camera-facing masks or flat borders.
"""
from math import cos, sin, tau
from random import Random

from mathutils import Vector
from geo import ball, box, group, instance, mesh, path, rod, strip
from flora import grass, tree


def _limb(points, widths, seed):
    # Fluted bark with a consistent radial frame along each crooked branch.
    rng=Random(seed)
    pts=[Vector(v) for v in points]
    rows=[]
    for k,p in enumerate(pts[:-1]):
        a,b,c,d=pts[max(k-1,0)],p,pts[k+1],pts[min(k+2,len(pts)-1)]
        for j in range(7 if k+2==len(pts) else 6):
            t=j/6
            center=.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
            axis=((c-a)+2*(2*a-5*b+4*c-d)*t+3*(-a+3*b-3*c+d)*t*t).normalized()
            u=axis.cross(Vector((0,1,0))).normalized()
            v=axis.cross(u)
            r=widths[k]+(widths[k+1]-widths[k])*t
            row=[]
            for i in range(40):
                w=tau*i/40
                flute=.075*cos(w*6+k*.72+t*.72)+.032*sin(w*14-k*.35)+rng.uniform(-.031,.031)
                row.append(center+(u*cos(w)+v*sin(w))*(r*(1+flute)))
            rows.append(row)
    strip('bark',rows,40,True,True)
    for k in range(0,40,2):
        for _ in range(3):
            first=rng.randrange(len(rows)-6)
            run=min(rng.randrange(3,9),len(rows)-first)
            pigment=rng.choice(('#2b2521','#463a31','#423329','#312920'))
            path(pigment,[rows[first+i][k] for i in range(run)],
                 [.001+.004*sin(i*3.14159/(run-1)) for i in range(run)],4)


def _cluster(point,rng):
    kind=rng.randrange(7)
    with instance('PlumSpur'+str(kind),point,rng.uniform(0,tau),rng.uniform(.64,.91)) as first:
        if not first:return
        rng=Random(kind+6665)
        for j in range(rng.randint(2,4)):
            a=j*2.4
            p=Vector((.022*cos(a),.022*sin(a),rng.uniform(-.027,.018)))
            rod('darkWood',(0,0,0),p,.0018,.0012,5)
            ball('#841f26',p,(.007,.006,.007),10,7)
            if j==3 or rng.random()<.18:
                ball('plum',p+Vector((0,0,.006)),(.009,.008,.012),12,8)
                continue
            axis=Vector((.7*cos(a),.7*sin(a),rng.uniform(-.72,.93))).normalized()
            u=axis.cross(Vector((0,0,1))).normalized()
            v=axis.cross(u)
            for layer in range(2):
                for k in range(5):
                    t=tau*k/5+.56*layer
                    l=u*cos(t)+v*sin(t);w=v*cos(t)-u*sin(t)
                    r=rng.uniform(.014,.022)*(1-.22*layer)
                    petals=[]
                    for i in range(6):
                        f=.02+.97*i/5
                        for q in (-1,-.5,0,.5,1):
                            side=q*.57*r*sin(2.87*f)**.65
                            up=(f*f*(.27+.36*layer)+.18*q*q*f)*r
                            petals.append(p+l*(f*r-.001*q*q)+w*side+axis*up)
                    mesh(rng.choice(('plum','plum','#e25465','plum','#ec8190')),petals,
                         [(i,i+1,i+6,i+5) for i in range(25) if i%5<4],True)
            for k in range(9):
                t=k*2.4
                tip=p+axis*rng.uniform(.008,.013)+.005*(cos(t)*u+sin(t)*v)
                rod('#f8c993',p,tip,.00029,.00018,4)
                ball('#ffd576',tip,(.00067,.00075,.00067),6,4)


def _spur(rng,points,width):
    chain=list(map(Vector,points))
    wood=[]
    widths=[]
    for j,(b,c) in enumerate(zip(chain,chain[1:])):
        a=chain[max(0,j-1)]
        d=chain[min(len(chain)-1,j+2)]
        for k in range(8):
            t=k/8
            p=.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
            u=(j+t)/(len(chain)-1)
            p.z+=.0028*sin(18.3*u)+.0013*sin(32.8*u)
            wood.append(p)
            widths.append(.00055+width*(1-u)**1.37*(.77+.09*cos(t*6.28)))
    wood.append(chain[-1])
    widths.append(.00044)
    path('bark',wood,widths,9)
    for j in range(1,len(wood)-1):
        if rng.random()>.28:continue
        p=wood[j]
        s=1 if rng.random()>.48 else -1
        leant=(wood[j+1]-wood[j-1]).normalized()
        q=p+Vector((rng.uniform(-.022,.019),rng.uniform(-.026,.035),s*rng.uniform(.011,.04)))
        mid=q+leant*rng.uniform(.006,.035)+Vector((0,0,s*.015))
        tip=mid+Vector((rng.uniform(-.007,.018),.004,s*rng.uniform(.01,.026)))
        path('bark',[p,q,mid,tip],[.0017,.0011,.00078,.00034],6)
        if rng.random()<.42:_cluster(q,rng)
        if rng.random()<.64:_cluster(tip,rng)


def _frame(rng):
    with group(None,(-14.067,-343.75,2.55)):
        _limb([(-.52,-.02,-1.96),(-.63,.03,-1.15),(-.75,.04,-.64),(-.707,.026,-.19),
               (-.561,.017,.124),(-.242,.028,.439),(.08,.034,.673),(.51,.082,.91),(.87,.287,1.75)],
              [.537,.484,.43,.338,.264,.227,.212,.227,.128],211)
        _limb([(.196,0,-1.98),(.118,.082,-1.235),(.284,.034,-.705),(.508,0,-.306),
               (.545,-.038,.059),(.508,-.04,.475),(.451,.036,.706),(.503,.09,1.08),(.363,.19,1.726)],
              [.579,.531,.397,.277,.204,.16,.178,.141,.103],406)
        _limb([(.374,-.04,-.714),(-.042,-.088,-.712),(-.336,-.081,-.57),(-.63,-.046,-.414)],
              [.31,.262,.181,.127],88)
        _limb([(.42,.12,-.372),(.182,.226,-.284),(.076,.296,-.158),(-.067,.357,-.268),(-.35,.412,-.354)],
              [.098,.052,.026,.021,.01],501)
        _spur(rng,[(.52,.28,.236),(.337,.38,.155),(.235,.404,.098),(.173,.54,.141),(.128,.64,.173),(.098,.71,.205)],.008)
        _spur(rng,[(.544,.201,.261),(.297,.31,.348),(.18,.396,.447),(.092,.51,.447),(-.114,.612,.421)],.007)
        _spur(rng,[(-.53,.002,-.277),(-.39,.082,-.198),(-.302,.205,-.122),(-.267,.236,-.014),(-.222,.312,.035)],.008)
        _spur(rng,[(-.47,.27,-.413),(-.322,.29,-.325),(-.11,.453,-.293),(.054,.487,-.257),(.162,.501,-.219)],.013)
        _spur(rng,[(.212,.217,-.286),(.059,.36,-.327),(-.148,.594,-.354),(-.269,.687,-.369)],.012)
        _spur(rng,[(.424,.161,-.362),(.29,.247,-.217),(.188,.286,-.145),(.084,.408,-.136),(-.032,.502,-.095)],.007)
        _spur(rng,[(-.445,.026,.199),(-.292,.01,.363),(-.202,.21,.41),(-.043,.268,.383)],.011)
        # Complete the crown and root flare for reverse angles in free flight.
        for side in (-1,1):
            for i in range(7):
                a=tau*i/7
                path('bark',[(side*.52,.03,-1.18),(side*.49+.58*cos(a),.26*sin(a),-1.436),
                             (side*.43+1.07*cos(a),.49*sin(a),-1.719)], [.175,.113,.037],8)
            for j in range(8):
                x=side*(2.3+rng.random()*2.11)
                p=(.87 if side==1 else .36,.2,1.7)
                mid=Vector((x*.6,rng.uniform(-1,1),rng.uniform(1.83,2.9)))
                end=Vector((x,rng.uniform(-1.82,1.92),rng.uniform(2.27,3.92)))
                path('bark',[p,mid,end],[.124,.053,.01],9)
                for k in range(5):
                    q=mid.lerp(end,k/5)
                    tip=q+Vector((rng.uniform(-.49,.77),rng.uniform(-.6,.53),rng.uniform(.3,.81)))
                    path('bark',[q,tip],[.031,.006],7)
                    _cluster(tip,rng)


def garden():
    rng=Random(1924)
    # The back of Long Bridge Park, off the western edge of Xiying's apron.
    box('soil',(-27.5,-372.75,.123),(95,58.5,1.66))
    box('wetStone',(-27.5,-343.682,.24),(95,.364,1.434))
    for j in range(47):
        x=-75+(j+.5)*95/47
        box('stone',(x,-343.765,.985),(95/47-.009,.531,.09))
        for i in range(5):
            box('mistStone' if (j+i)%4 else 'stone',(x,-344.36-i*.66,.978),(95/47-.009,.655,.104))
    for i in range(76):
        x=rng.uniform(-73,18)
        if abs(x+15)<5 or abs(x+26)<4:continue
        y=rng.uniform(-381,-349.76)
        tree(x,y,.91,rng.choice(('maple','maple','pine')),rng.uniform(.88,1.52))
        grass(x,y,.93,1.9,45)
    for x in (-67.5,-42.2,-36.56,-4.36,10.61):
        tree(x,-344.3,.91,'pine' if x>0 else 'maple',1.29)
    _frame(rng)
