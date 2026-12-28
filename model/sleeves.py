"""Sleeves and hands in the figure's seated-offset frame. Pattern dimensions in mm."""
from math import atan2, cos, exp, pi, sin, tau
from mathutils import Vector as V
from geo import mesh, path, strip

_Z = V((0, 0, 1))


def _loft(mat, rows, n, caps=False):
    strip(mat, [[p * .001 for p in row] for row in rows], n, caps=caps)


def sleeve(role, side, fabric, trim, seated, armhole):
    # Build in the vertical plane of the forearm. A fixed weft direction keeps
    # the hanging edge below the arm even when the elbow turns sharply inward.
    boat = role == 'boatman'
    width = .81 if boat else .84 if role == 'bai' else .93
    train = {'boatman': 22, 'bai': 314, 'monk': 261, 'xu': 211}.get(role, 190)
    elbow, wrist, grip, _ = _pose(role, side, seated)
    praying = role == 'monk' and grip is None
    # Draft from the actual armscye; each side has a different pitch.
    shoulder = armhole[0] + V((side*9, -10, -29))
    train *= 1 + side*(.139 if role == 'bai' else -.084 if praying else .079)
    hanging = role in ('monk','bai','xu')
    axis = (wrist - elbow).normalized()
    across = _Z.cross(axis).normalized()
    front = across.cross(_Z)
    up = axis.cross(across)
    n = len(armhole)
    phase = side * .84 + axis.z
    rows = [armhole]
    # Start at the acromion, moving towards the front on the left arm.
    # Rotate into the plane of the raised forearm without twisting the cloth.
    start = atan2(side*front.x, side*across.x)
    # More picks along the steep sides of the train than across the flat
    # dome of the wrist. Preserve the circular order at the armhole.
    arc = []
    for i in range(n):
        a = start+tau*i/n
        a += .24*cos(a)+.10*sin(2*a)
        arc.append((a,cos(a),sin(a)))

    def section(center, vertical, radius, drop, t, fullness, roll=0):
        row = []
        for a, x, y in arc:
            weight = (.5 * (1-y))**(2.15 if hanging else 3)
            # Long flutes under tension, diagonal compression ridges at the
            # crook, and a quieter, gathered selvedge around the wrist.
            flute = sin(5*a + t*3 + phase) + .58*sin(8*a - t*5) + .35*cos(11*a + t*7)
            # Tension across the upper arm, then nested oblique troughs that
            # gather into the elbow. Their spacing widens below the crook.
            valley = t-.98+.22*x+.11*sin(2*a+phase)
            pleat = sin(28*valley+2*sin(5*valley))*exp(-(valley/.32)**2)
            fold = fullness * (flute * (4.6 + 3*weight) + roll * (1 + .72*sin(3*a + t*9))
                               + (9-4*weight)*pleat)
            # A gusset pulls the elbow fullness into two long crushed folds.
            # The warp near the wrist is supported by the forearm; below that
            # the two walls hang nearly together rather than inflating a tube.
            draw = t - 1.06 + .34*x - .12*y + .07*sin(3*a+phase)
            fold += fullness*(9*sin(31*draw) - 3*cos(51*draw))*exp(-(draw/.29)**2)
            fold += fullness*(2*sin(74*draw) + 1.7*cos(14*a-9*t))*exp(-(draw/.39)**2)
            fold *= .96+.24*sin(3*a+4*t)
            r = radius * width + fold
            if hanging:
                r -= 6*exp(-((t-.77)/.28)**2)
            close = min(1,max(0,(t-.89)/.58))**2
            gather = min(1,max(0,(weight-.153)*2.25))
            narrow = .94 if role == 'monk' else .69 if not boat else .23
            r *= 1 - gather*(.18*drop + (narrow-.18)*close)
            p = center + across * (x * r)
            p += vertical * (y * (radius*width + .62*fold))
            # The long free corner lies below and slightly outside the elbow.
            p -= _Z * (drop * train * weight * (1 + .031*sin(3*a+phase)))
            sweep = 22+9*sin(6*t+phase) if hanging else 8 if boat else 40+17*sin(6*t+phase)
            p.x += side*drop*weight*sweep
            if hanging:
                # The long sides hang from two separate supports. Narrow
                # the bell under the crook; the wrist carries a second fall
                # with a low catenary between. Vary the lengths on the bias.
                span = max(0,min(1,(t-.88)/.68))
                sag = sin(pi*span)
                p.z -= drop*weight*(34*sag+12*side*cos(pi*span))
                p -= across*(x*r*.32*min(1,weight*4)*drop*(1-close))
                # Each fold has a different root, length and return. Carry
                # the ridge down the sleeve rather than around the forearm.
                cascade = 0
                for root,slope,scale,length in ((.85,.17,12,.83),(1.01,-.11,16,.97),
                                                (1.26,.094,15,.82),(1.43,-.08,10,.96)):
                    d = (t-root+slope*weight+.031*side*sin(phase+root*7))/.062
                    ridge = exp(-d*d)-.74*exp(-((d-.96)/.62)**2)
                    cascade += scale*ridge*max(0,1-(weight/length)**5)
                cascade *= min(1,weight*9)*min(1,(1-close)*3)
                crimp = 4*sin(10*weight+phase)+2*sin(20*weight-3*t)
            else:
                tension = 3.6*t+1.68*weight+.30*sin(4*t+phase)
                cascade = (9*sin(6*tension+phase)+4*sin(11*tension))*sin(pi*weight)
                crimp = 6*sin(10*weight+phase)+4*sin(20*weight-3*t)
            p += across*drop*(cascade*x+gather*crimp)
            # A raised forearm pulls the bottom of the opening back toward
            # the elbow rather than carrying the whole bell up with the hand.
            p -= front * (weight * drop * (14 + 20*axis.z))
            if praying:
                # Two draped openings meet below the palms. Compress the
                # inward side of the fold instead of letting the cuffs cross.
                inset = 31-side*p.x
                if inset > 0:
                    p.x = side*(31-inset/(1+inset/29))
                p.x += side*drop*weight*11
            row.append(p)
        return row

    # Cloth runs continuously from the neck over the sloping shoulder.
    # The underarm stays pinched while the outer warp has room to fall.
    a = shoulder.lerp(elbow,.42)
    upper_radius = 72 if hanging else 85
    neutral = section(a,front,upper_radius,0,.42,1)
    upper = section(a,front,upper_radius,0,.42,.72)
    for i,p in enumerate(upper):
        angle = tau*i/n
        inner = max(0,-cos(angle))
        p.x += side*inner*max(0,168*width-side*p.x)
        p.z += 17*cos(angle) - 29*inner*inner
    for j in range(1,23):
        t = j/22
        u = 1-t
        row = []
        for i,(root, end) in enumerate(zip(armhole,upper)):
            angle = tau*i/n
            c, s = cos(angle), sin(angle)
            outer = .5+.5*c
            # Long, oblique folds converge on the crook, rather than forming
            # radial ripples around a ball-shaped sleeve cap.
            crease = (4.7*sin(7*angle+3*t+phase)+2.6*sin(12*angle-4*t)
                      + 2.1*sin(17*angle+5*t))*sin(pi*t)*(.92-.63*outer)
            fan = angle*side + .48*t + .19*sin(3*t+phase)
            crease += (8*sin(9*fan)+3.5*cos(16*fan+3*t))*sin(pi*t)**1.6*s*s
            crease += 4*cos(12*t+2*angle+phase)*outer*sin(pi*t)
            control = root + V((side*(7+57*outer**2)*width,
                                -side*s*(7+8*outer), -7-16*outer))
            fall = end + V((-side*8*outer, 11*outer, 65*outer+5))
            p = root*u**3 + control*(3*t*u*u) + fall*(3*u*t*t) + end*t**3
            p += V((side*c,-side*s,.35*c))*crease
            row.append(p)
        rows.append(row)

    # Sweep the bend as a cubic, with extra cloth on the outer elbow and
    # compressed cross sections where the inside of the arm doubles back.
    b = shoulder.lerp(elbow,.91)
    c, d = elbow.lerp(wrist,.14), elbow.lerp(wrist,.65)
    compression = max(0,1-(elbow-shoulder).normalized().dot(axis))
    for j in range(1,31):
        t = j/30
        roll = (3*sin(19*t+phase)+2*cos(27*t))*sin(t*pi)
        u = 1-t
        center = a*u**3 + b*(3*t*u*u) + c*(3*u*t*t) + d*t**3
        vertical = (front*u*u + _Z*(2*t*u) + up*t*t).normalized()
        radius = upper_radius+(78-upper_radius)*t+(1 if hanging else 11)*sin(pi*t)
        row = section(center,vertical,radius,t*t*(2.55-1.7*t),.42+.93*t,1,roll)
        pinch = sin(t*pi) * (22+19*axis.z+8*compression)
        for i,(p, (_, x, y)) in enumerate(zip(row,arc)):
            p -= vertical * (max(0,y)**2 * pinch)
            if hanging:
                # A bent elbow packs the inner selvage into nested, inclined
                # ridges, but the outer warp remains taut across the joint.
                q = t-.49-.13*x*side
                crease = (sin(59*q)-.41*cos(103*q))*exp(-16*q*q)*sin(t*pi)**2
                p += (vertical*y+across*x)*(crease*(4.2+3.6*compression)*max(0,y+.16))
            p += (upper[i]-neutral[i])*max(0,1-2*t)**2
        rows.append(row)

    # Turn the facing back into a deep, lined opening. Its back wall sits
    # behind the wrist so the visible lining never cuts across the palm.
    def cuff(distance, radius, drop, fullness):
        return section(wrist-axis*distance,up,radius,drop,1.35+.004*(92-distance),fullness)

    reach = (wrist-elbow).length
    for j in range(1,9):
        t = j/8
        rows.append(cuff(31+(.35*reach-31)*(1-t),78-9*t+3*sin(3*pi*t),.85+.15*t,1-.23*t))
    # Press the felled seam into the low warp itself: each stitch must bend
    # with its own sleeve course, not with the rigid cuff and lining.
    seam = min(range(n),key=lambda i: rows[-1][i].z)
    for j in range(22,len(rows)):
        row = rows[j]
        row[seam] -= _Z*(4.8*min(1,(j-22)/5))
        row[seam-1] += _Z*1.5
    welt = [rows[-1],cuff(30,70,1,.76),cuff(28,70,1,.75),cuff(27,68,1,.73)]
    _loft(trim,welt,n)
    border = [welt[-1],cuff(23,68,1,.70)]
    _loft(fabric,border,n)
    edge = [border[-1],cuff(21,69,1,.67),cuff(9,68,1,.60),cuff(6,66,1,.55),cuff(7,63,1,.53),cuff(14,62,.99,.53)]
    _loft(trim,edge,n)
    # Turn the robe back on itself. The lower two edges of a haiqing are
    # sewn together; a secular sleeve opens onto a long, loose cloth lining.
    inner = [edge[-1]]
    for j in range(1,10):
        t = j/9
        row = []
        for p,(a,x,y) in zip(edge[-1],arc):
            q = wrist-axis*(61+4*sin(4*a))+across*(x*34)+up*(y*31-5)
            gather = (1-y)*.5
            tuck = (9*sin(7*a+t*3)+6*sin(14*t+phase))*sin(pi*t)
            p = p.lerp(q,t*t) - axis*(29*sin(pi*t))
            p += across*(tuck*x)+up*(tuck*y)
            if role == 'monk':
                p += axis*(min(1,gather*2)*25*sin(pi*t))
            row.append(p)
        inner.append(row)
    _loft(fabric,inner,n)
    facing = {'bai':'damask:#e8ece7','monk':'ramie:#a19780',
              'boatman':'ramie:#756e5d'}.get(role,'cloth:silk')
    inner_band = [inner[-1]]
    for d,r in ((51,35),(43,36),(35,34),(25,35),
                (20,36),(17,35),(10,35),(8,34),(10,32),(19,31),(31,28)):
        course = []
        for a,x,y in arc:
            crease = (2.6*sin(a*5+d*.031)+1.8*cos(a*8-d*.024))*min(1,d/33)
            w = r+crease
            p = wrist-axis*(d+4*x-3*y+crease)+across*(w*x)+up*((w-5)*y-2)
            if praying and side*p.x<9:
                p.x = side*9/(10-side*p.x)
            course.append(p)
        inner_band.append(course)
    _loft(facing,inner_band,n)
    if role in ('bai','xu','monk'):
        thread = {'bai':'silk','xu':'damask:#799f99','monk':'cloth:#66594c'}[role]
        for course in (welt[2],edge[2]):
            path(thread,[p*.001 for p in course+course[:1]],.00125,6)
        if role == 'bai':
            # Paired jade-green cord and couching around the silk facing.
            path('damask:#659892',[p*.001 for p in edge[3]+edge[3][:1]],.0015,6)
            for i in range(0,n-2,3):
                stem = edge[2][i].lerp(welt[2][i],.55)
                leaf = edge[2][i+1].lerp(welt[2][i+1],.35)
                end = edge[2][i+2].lerp(welt[2][i+2],.7)
                path('silk',[(p+axis*1.25)*.001 for p in (stem,leaf,end)],[.0005,.0017,.0005],5)
    return rows


def _digit(skin, nail, points, back, radius):
    # The last two joints have a shallow waist, a bony ridge and a softer
    # terminal pad. Round the bends rather than joining separate cylinders.
    root, knuckle, middle, end, tip = points
    # Station spacing tightens at the folds of the flexion joints. Keep
    # the nail and the pad on a common moving frame even in a closed grip.
    stations = [(root,1.16,0),(root.lerp(knuckle,.64),1.09,0),(knuckle,1.045,.04)]
    for a,b,c,r in ((knuckle,middle,end,1.02),(middle,end,tip,.88)):
        stations.append((a.lerp(b,.46),r-.024,0))
        incoming, outgoing = (b-a).normalized(), (c-b).normalized()
        half = min(10,.44*(b-a).length,.44*(c-b).length)
        for d,size,ridge in ((-3.7,-.03,.02),(-2.4,.005,.075),(-1.8,-.017,.035),
                             (-1.1,.015,.094),(-.38,.032,.102),(0,.015,.042),
                             (.62,.024,.095),(1.4,.011,.079),(1.94,-.02,.013),
                             (2.65,-.009,.046),(3.6,-.042,.012)):
            # Ease through the bend, spreading the rotation over a joint's
            # full width so a tight grasp does not fold the pad into itself.
            t = .5+.5*d/max(half,3.7)
            p = b + (outgoing*t*t-incoming*(1-t)**2)*half
            stations.append((p,r+size*.45,ridge*.64))
    nail_start = len(stations)
    stations.extend((end.lerp(tip,t),size,0) for t,size in
                    ((.30,.816),(.38,.81),(.53,.796),(.71,.757),
                     (.81,.70),(.885,.61),(.94,.46),(.98,.29)))
    rows, plate = [[root-(knuckle-root).normalized()*radius]], []
    n = 24
    for j,(p,size,ridge) in enumerate(stations):
        following = stations[j+1][0] if j+1<len(stations) else tip
        tangent = (following-stations[max(j-1,0)][0]).normalized()
        lateral = tangent.cross(back).normalized()
        back = lateral.cross(tangent)
        r = radius*size
        row = []
        for i in range(n):
            x, y = cos(tau*i/n), -sin(tau*i/n)
            # Broad paired condyles with recessed transverse wrinkles,
            # a flat nail bed, and pulp that swells on the palmar side.
            if y > 0:
                depth = .925+ridge*(.86+1.7*x*x)+.036*x
            else:
                depth = 1.055+(.10 if j>=nail_start else 0)+.8*ridge
            row.append(p+lateral*(r*x)+back*(r*y*depth))
        rows.append(row)
        k = j-nail_start
        if 0 <= k < 6:
            span = (.32,.59,.68,.72,.69,.54)[k]
            for q in range(-4,5):
                x = q*.25*span
                plate.append((p + lateral*(r*x)+back*(r*(.944-.48*x*x)+.21))*.001)
    _loft(skin,rows+[[tip]],n)
    mesh(nail,plate,[(i,i+1,i+10,i+9) for i in range(45) if i%9 != 8],smooth=True)


def _palm(skin, elbow, wrist, knuckles, thumbward, dorsal, joined=0):
    # Keep the wrist continuous with the forearm. The hand flattens and
    # widens across the metacarpals, with an arched row of knuckles.
    rows = []
    forearm = (wrist-elbow).normalized()
    forward = (knuckles-wrist).normalized()
    reach = (knuckles-wrist).length
    reverse = thumbward.cross(dorsal).dot(forward) < 0
    n = 64
    for t, breadth, depth in ((-1.6,34,29),(-.7,29,23),(-.16,27,20),(-.084,28,20),
                              (-.049,28,19.6),(-.032,28,19),(-.016,28,19.6),(0,28,19.7),
                              (.013,28,19),(.032,28,19.6),(.09,29,20),(.18,31,20),
                              (.28,33,21),(.37,35,22),(.49,36,21),(.58,37,20),
                              (.64,38,20),(.71,38,19),(.78,39,17),(.83,39,16),
                              (.87,39,15),(.92,38,14),(.96,38,13),(.99,37,12),
                              (1.04,34,9),(1.09,26,6)):
        # Use the same curve for both the palm centre and the cross-section
        # normal. A hard change of tangent exposes a disc at a flexed wrist.
        d = t*(reach if t>=0 else 66)
        q = min(1,max(0,.5+d/60))
        tangent = forearm.lerp(forward,q).normalized()
        if q == 0 or q == 1:
            center = wrist+tangent*d
        else:
            center = wrist + (forward*q*q-forearm*(1-q)**2)*30
        rotation = forward.rotation_difference(tangent)
        radial, back = rotation @ thumbward, rotation @ dorsal
        row = []
        for i in range(n):
            a = tau*i/n
            x, y = cos(a), sin(a)
            pad = max(0,1-abs(t-.42)*2.8) * max(0,x) * max(0,-y)
            # Fan the dorsal tendons from the carpus to the four staggered
            # heads of the metacarpals; shape the knuckles into the surface.
            relief = 0
            if y>0 and t>.09:
                for h,apex in ((27,.94),(9,.968),(-9,.921),(-25,.846)):
                    dx = breadth*x-h*(.51+.51*t)
                    relief += 4.3*exp(-((t-apex)/.105)**2-(dx/7.7)**2)
                    relief += 1.58*exp(-((t-.61)/.31)**2-(dx/3.5)**2)
            # Webbing rolls down to the little finger sooner than the index.
            web = max(0,(t-.78)/.31)
            # A shallow hollow between the extensor tendons, softer mounds
            # below the thumb and pinky, and the crease across the palm.
            if y < 0 and t > 0:
                life = t-.62+.27*x-.10*x*x
                relief += 1.6*exp(-(life/.023)**2)+1.15*exp(-((t-.81-.10*x)/.021)**2)
                relief -= 4.2*exp(-((t-.41)/.30)**2-((x+.68)/.33)**2)
            p = center + radial*(breadth*x) + back*(depth*y - 9*pad - max(t,0)*4*x*x + relief)
            p -= forward*(web*web*(7*x*x-4*x))
            if joined:
                # Cup the space beneath the palms while keeping the heels,
                # knuckle pads and fingertips in contact.
                p.x += joined*5.8*exp(-((t-.49)/.30)**2)*(1-.57*x*x)
            if joined and joined*p.x<4:
                # Flatten the thenar pads where they press against one another.
                p.x = joined*4/(5-joined*p.x)
            row.append(p)
        # The radial edge is mirrored between the left and right hands.
        if reverse:
            row.reverse()
        rows.append(row)
    _loft(skin,rows,n,caps=True)


_FINGERS = ((27,75,9.4),(9,82,9.7),(-9,77,9),(-25,61,7.9))


def _grasp(skin, nail, elbow, wrist, side, center, thumbward, dorsal, radius, cup=False, *, umbrella=False):
    # Cylindrical grip in the prop's frame, not world-space finger offsets.
    # The cup has a flared lip, foot and a little finger tucked underneath.
    forward = dorsal.cross(thumbward)*side
    knuckles = center + dorsal*(radius+14) + forward*10
    _palm(skin,elbow,wrist,knuckles,thumbward,dorsal)

    def contact(r, angle, h):
        return center + thumbward*h + (dorsal*cos(angle) + forward*sin(angle))*r

    for j,(h,length,size) in enumerate(_FINGERS):
        r = ((37,28,18,14)[j] if cup else radius) + size*.93
        arc = min(3.48, length/r)
        root = knuckles + thumbward*h - forward*14
        # The four metacarpals do not end on a straight line. The little
        # finger reaches the object farther back and rolls underneath it.
        begin = (.29,.39,.26,.095)[j]
        rake = (3.4,1,-1.7,-4)[j]
        if umbrella:
            begin = (.16,.48,.26,-.12)[j]
            rake = (6,1,-2.5,-5)[j]
            arc *= (.88,.99,.94,.79)[j]
        points = [root,contact(r+4,begin,h),contact(r+2,begin+arc*.40,h+rake*.48),
                  contact(r+1,begin+arc*.72,h+rake),contact(r,begin+arc,h+rake-2)]
        _digit(skin,nail,points,dorsal,size)
    r = (35 if cup else radius)+10
    thumb = [wrist.lerp(knuckles,.29)+thumbward*15,
             contact(r+8,-.90,24),contact(r+4,-1.55,32),
             contact(r+1,-2.18,35),contact(r,-2.78,32)]
    if umbrella:
        thumb[1:] = [contact(r+9,-.80,26),contact(r+5,-1.84,41),
                     contact(r+2,-2.92,47),contact(r,-3.95,44)]
    _digit(skin,nail,thumb,thumbward,11.7)


def _open_hand(role, side, skin, nail, elbow, wrist, direction, radial, curl):
    forward = V(direction).normalized()
    dorsal = V(radial).cross(forward).normalized()*side
    thumbward = forward.cross(dorsal)*side
    praying = role == 'monk'
    knuckles = wrist + forward*(78 if role == 'bai' else 83)
    _palm(skin,elbow,wrist,knuckles,thumbward,dorsal,side if praying else 0)
    for j,(h,length,size) in enumerate(_FINGERS):
        base = knuckles + thumbward*h - forward*(2,0,4,11)[j] - dorsal*(3,0,1,4)[j]
        points = [base - forward*16,base]
        bend = curl*((.52,.79,1.17,1.48)[j] if role in ('bai','xu') else .79+.15*j)
        spread = (.086,.024,-.024,-.11)[j] * (.18 if praying else 1)
        if role=='bai' and side>0:
            spread += (.064,.014,-.029,-.088)[j]
        for fraction, angle in ((.45,.25),(.31,.92),(.24,1.37)):
            step = forward*cos(bend*angle) - dorsal*sin(bend*angle) + thumbward*spread
            points.append(points[-1]+step*(length*fraction))
        if praying:
            # Anjali: palms touching, not a fist. The pads nest slightly
            # between the opposite fingers, with a relaxed, staggered crest.
            for k,(p,offset) in enumerate(zip(points[1:],(1.49,1.33,1.02,.88)),1):
                p.x = side*size*offset + .53*j + (k-1)*.66
                p.y += side*k*.78 + (.7-j)*.53*k + (0,1,1,-1)[k-1]*(1+j*.43)
                p.z += side*k*.88 - (0,0,2,5)[j]*k*.25
        _digit(skin,nail,points,dorsal,size)
    thumb = [wrist + forward*f + thumbward*h - dorsal*d for f,h,d in
             ((14,14,4),(30,28,9),(51,40,15),(70,44,20),(88,42,26))]
    if praying:
        for k,(p,offset) in enumerate(zip(thumb,(24,23,21,15,10))):
            p.x = side*offset
            p.y += side*2 + (0,4,9,11,8)[k]
            p.z += side*3-1.5*k
    elif role == 'bai':
        for k,p in enumerate(thumb):
            p.y += side*(k*4)
            p.z -= side*k
    _digit(skin,nail,thumb,thumbward,11.5)


def _pose(role, s, seated):
    """The garment and hand are drafted from the same articulated skeleton."""
    elbow = V((251*s,-66,1092))
    if role == 'boatman':
        # Same sloping sweep and tapered radius as the boat's oar.
        t = 140*s
        center = V((t,-379-.314*t,1180-.80*t))
        thumbward = V((1,-.314,-.80)).normalized()*(-s)
        dorsal = (_Z-thumbward*thumbward.z).normalized()
        elbow = V((235*s,-114,1128-53*s))
        grip = center,thumbward,dorsal,17+14*(t+246)/1663,False
    elif role == 'xu' and s == 1:
        elbow = V((265,-106,1108))
        grip = V((230,-330,1341)),_Z,V((1,0,0)),13,False
    elif seated and s == 1:
        foot = V((86,-376,1377 if role == 'scholar' else 1258))
        elbow = V((251,-143,1146))
        grip = foot+_Z*12,_Z,V((.96,-.28,0)),29,True
    else:
        if role == 'monk':
            elbow = V((218*s,-122+15*s,1092-15*s))
            wrist = V((27*s,-295,1228))
            direction, radial, curl = (-.16*s,-.20,1),(0,1,0),.035
        elif role == 'bai' and s>0:
            elbow = V((220,-164,1106))
            wrist = V((170,-406,1180))
            direction, radial, curl = (-.38,-.93,.061),(.904,.036,.32),.47
        elif role == 'bai':
            elbow = V((-221,-94,1090))
            wrist = V((-96,-257,1151))
            direction, radial, curl = (.86,-.22,.21),(-.05,-.56,.83),.63
        elif role == 'xu':
            elbow = V((-246,-32,1074))
            wrist = V((-116,-221,1024))
            direction, radial, curl = (.91,-.077,-.373),(.334,-.28,.88),.73
        elif seated:
            elbow = V((245*s,-37,1105))
            wrist = V((185*s,-249,1036))
            direction, radial, curl = (-.48*s,-1,-.21),(-s,.1,.33),.35
        elif role == 'su' and s == 1:
            wrist = V((154,-247,1108))
            direction, radial, curl = (-.8,-.55,.18),(-.35,.52,.8),.68
        else:
            elbow = V((240*s,9,1084))
            wrist = V((233*s,-174,906))
            direction, radial, curl = (-.16*s,-.63,-1),(0,-1,.3),.72
        return elbow,wrist,None,(direction,radial,curl)
    center,thumbward,dorsal,radius,_ = grip
    wrist = center + dorsal*(radius+18) - dorsal.cross(thumbward)*(65*s)
    return elbow,wrist,grip,None


def arm(role, side, fabric, trim, skin, dz):
    """The sleeve is sewn into the robe; add the exposed forearm and hand."""
    elbow,wrist,grip,gesture = _pose(role,side,bool(dz))
    nail = {'boatman':'#b27b6a','bai':'#ceaaa2','scholar':'#c39b94',
            'guest':'#c1957f','monk':'#bd8877','su':'#be907c','xu':'#c79986'}[role]
    if grip:
        if grip[-1]:
            from life import _cup
            _cup((grip[0]-_Z*12)*.001)
        _grasp(skin,nail,elbow,wrist,side,*grip,umbrella=role=='xu')
    else:
        _open_hand(role,side,skin,nail,elbow,wrist,*gesture)
