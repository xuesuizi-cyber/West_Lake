"""A mature, leaning Nelumbo. Measurements in the flower frame are millimetres."""
from math import cos, pi, radians, sin, sqrt, tau
from random import Random

from mathutils import Matrix, Vector

from geo import ball, mapped_mesh, mesh, path, strip


# A low gap between the two nearest tepals lets the filaments show, even
# in a grazing view across the pool.
_BASE = Vector((0, 0, .702))
_AXIS = Matrix.Rotation(.48, 3, 'X') @ Matrix.Rotation(-.105, 3, 'Y')


def _polar(a, r, h):
    return _BASE + _AXIS @ Vector((r*cos(a)*.001, r*sin(a)*.001, h*.001))


def _heart(rng):
    def lathe(mat, profile):
        strip(mat, [[_polar(i*tau/48, r, h) for i in range(48)] if r else [_polar(0, 0, h)]
                    for r, h in profile], 48)

    # Continuous shoulder for the four staggered rings of attachments.
    lathe('#929446', [(7,-14), (13,-10), (16,-6), (17,1), (16,8), (15,13), (12,17)])
    lathe('#ef9f27', [(12,17), (17,31), (23,44), (27.5,52), (28,55)])
    lathe('#ffe359', [(28,55), (27,57), (23,57.8), (15,58.8), (0,59.4)])
    for i in range(21):
        a, r = i*2.39996, sqrt(i)*5
        h = 59.4-.0032*r*r
        ball('#f4b423', _polar(a,r,h), (.00295,.00295,.0015), 12,6)
        ball('#984c1d', _polar(a,r,h+1.15), (.00132,.00132,.00086), 10,5)

    # Filaments spring from the collar INSIDE the innermost petal. The
    # shorter outer ones arch away from the disc before curling upright.
    for i in range(142):
        a = i*2.39996
        s = (i+rng.random())/142
        r = 30+11*s+rng.uniform(-.7,1.2)
        h = 54-15*s+rng.uniform(-3,3)+2*sin(3*a)
        lean = rng.uniform(-.115,.11)
        foot = _polar(a,12.4+s,15)
        head = _polar(a+lean,r,h)
        filament = [foot]
        for j in range(1,6):
            t = j/6
            filament.append(_polar(a+lean*t,12.4+s+(r-12.4-s)*t-.72*sin(pi*t),15+(h-15)*t))
        path('#ffdf77',filament+[head],[.00089,.0008,.00074,.0007,.00064,.00057,.0005],6)
        length = rng.uniform(4,8)
        tip = _polar(a+1.22*lean,r+2.2,h+length)
        path(rng.choice(('#ffb521','#ffcf30','#f2981c')),
             [head,_polar(a+1.1*lean,r+1,h+.51*length),tip],[.00071,.00142,.00083],8)
        ball('#fff2ac',tip,(.00097,.00097,.0014),8,4)


def _blade(rng, tier, angle, length, breadth, lift, sweep, mat, drops=()):
    """Shingle neighbouring petals on one rising shell per whorl."""
    a = radians(angle)
    phase = rng.random()*tau
    blush = rng.uniform(.79,.965) if mat == 'lotus-petal' else rng.uniform(.91,.98)
    root = (-6,0,6,12)[tier] if tier >= 0 else 0
    rows, spans = 48, 40
    verts, uv, faces = [], [], []
    for j in range(rows+1):
        t = .5-.5*cos(pi*j/rows)
        d = length*t
        # The maximum breadth is just past midrib centre. A long, pinched
        # point turns back independently from the cupped shoulders.
        spread = sin(pi*t)**.75 * (.78+.46*t)
        centre = a+sweep*t*t+.025*sin(phase+5*t)*spread+.043*sin(phase)*t**8
        # Measure opening at the actual azimuth, not at the petal centre:
        # adjacent edges then follow the same change of slope around the cup.
        opening = d*d/(d*d+42*42)
        width = min(breadth*spread,(14+d)*.66)
        for k in range(spans+1) if 0 < j < rows else (spans//2,):
            u = 2*k/spans-1
            az = centre+width*u/(14+d)*(1+.045*u*sin(phase+3*t))
            back = .5+.5*sin(az)
            elevation = .03*t
            if tier >= 0:
                slope = (-34,-15+28*back,4+38*back,22+42*back)[tier]
                elevation = radians(slope*opening + lift*t*t - (8+4*back)*sin(pi*t)
                                    + (4*sin(phase)-5)*t**10)
            r = 14+d*cos(elevation)
            # Positive margin laps over the next negative margin. Fine
            # longitudinal pleats follow the same fan as the texture veins.
            vein = .26*sin(44*u+phase+2*t)+.13*sin(81*u+3*t+phase)
            cup = width*((.25*u*u-.115*u**8)*opening + (.185+.11*sin(phase)*t)*u)
            lip = opening*spread*(vein+u*u*(1.64*sin(14*t+phase+u)+.88*sin(27*t+4*u+phase)))
            radius = r-(cup+lip)*sin(elevation)
            z = root+d*sin(elevation)+(cup+lip)*cos(elevation)
            if tier < 0:
                p = Vector((-.184+.001*radius*cos(az),.195+.001*radius*sin(az),.005+.001*z))
            else:
                p = _polar(az,radius,z)
            verts.append(p)
            uv.append((.5+.47*u*(.69+.31*spread)+.018*spread*sin(5*t+phase),.012+blush*t))
            v = len(verts)-1
            if j == rows:
                faces.extend((v-spans-1+k,v,v-spans+k) for k in range(spans))
            elif j and k:
                faces.append((0,v-1,v) if j == 1 else (v-spans-2,v-1,v,v-spans-1))
    if mat.startswith('lotus-'):
        mapped_mesh(mat,verts,faces,[uv[k] for face in faces for k in face])
    else:
        mesh(mat,verts,faces,True)
    for row,col,radius in drops:
        i = 1+(row-1)*(spans+1)+col
        n = (verts[i+spans+1]-verts[i-spans-1]).cross(verts[i+1]-verts[i-1]).normalized()
        ball('lotusDew',verts[i]+n*(radius*.00054),(radius*.001,)*3,20,12)


def first_light():
    rng = Random(4072)
    stem, radii = [], []
    for j in range(49):
        t = j/48
        stem.append((.068*(1-t)-.021*sin(pi*t)+.005*sin(tau*t)+.005*sin(pi*t**6),
                     .053*(1-t)+.032*sin(pi*t)+.016*sin(pi*t**6),.702-.872*(1-t)))
        radii.append(.009-.004*t+.006*t**24)
    path('reed',stem,radii,20)
    _heart(rng)
    for i in range(4):
        _blade(rng,0,18+i*90,65,23,3,-.15,'#8e9c50')
    # Azimuth, length, half-width, individual tip lift and lateral sweep.
    skirt = ((-116,113,37,-12,-.13),(-58,146,51,10,.09),
             (1,151,50,7,-.08),(63,133,52,8,.11),
             (124,139,55,13,-.08),(185,151,54,6,.06))
    bowl = ((-148,144,54,10,.11),(-91,124,51,7,.03),
            (-36,149,57,14,-.08),(21,152,51,10,.14),
            (71,155,52,16,-.12),(120,151,54,12,.13),(166,143,56,7,-.08))
    inner = ((-137,105,40,18,.08),(-44,103,42,21,-.11),(5,130,45,11,.09),
             (56,137,43,15,-.12),(105,127,43,10,.11),(154,126,46,14,-.08))
    dew = {(1,1): ((32,17,3.4),(36,20,1.5)), (2,1): ((28,25,4.1),(30,30,1.7)),
           (2,0): ((34,15,2.9),), (3,1): ((26,22,2.2),)}
    for tier,whorl in enumerate((skirt,bowl,inner),1):
        for i,params in enumerate(whorl):
            mat = 'lotus-petal' if tier == 1 or (i+tier)%4 == 2 else 'lotus-pale'
            _blade(rng,tier,*params,mat,dew.get((tier,i),()))
    _blade(rng,-1,23,133,42,4,-.13,'lotus-pale')
