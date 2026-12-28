"""Draped garments in the figure's local frame. The seam at angle zero faces -Y."""
from math import asin, cos, dist, exp, pi, sin, tau

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geo import ball, group, mapped_mesh, mesh, path, strip
from materials import tile_size
from sleeves import sleeve


# Hem height, hem spread, waist elevation, pleat count and bias of the cut.
_CUT = {
    'su':      (.094, .304, 1.021, 10,  .41),
    'xu':      (.110, .238, 1.046, 12, -.87),
    'bai':     (.041, .287, 1.117, 16,  .76),
    'monk':    (.094, .239, 1.018, 13, 1.65),
    'boatman': (.743, .252, 1.008,  8, -.32),
    'scholar': (.097, .266, 1.045, 10,  .98),
    'guest':   (.118, .256, 1.025,  9, -.61),
}


def _panel(mat, rows):
    """Open sheet ordered from lower to upper edge, left to right."""
    n = len(rows[0])
    faces = [(k, k+1, k+n+1, k+n) for i in range(len(rows)-1)
             for k in range(i*n, i*n+n-1)]
    verts = [p for row in rows for p in row]
    if ':' not in mat:
        mesh(mat,verts,faces,smooth=True)
        return
    # Measure along the cut rather than switching projection plane at each
    # fold. One set of loom coordinates spans both the crease and its return.
    scale = 1/tile_size(mat)
    u,v = [0],[0]
    middle = rows[len(rows)//2]
    for a,b in zip(middle,middle[1:]):
        u.append(u[-1]+dist(a,b)*scale)
    for a,b in zip(rows,rows[1:]):
        v.append(v[-1]+dist(a[n//2],b[n//2])*scale)
    mapped_mesh(mat,verts,faces,[(u[i%n],v[i//n]) for face in faces for i in face])


def _sample(row, angle, lift=0):
    # Work on the actual folds rather than projecting trim on an ideal cylinder.
    index = angle % tau * len(row) / tau
    j = int(index)
    f = index-j
    a, b = row[j % len(row)], row[(j+1) % len(row)]
    x, y, z = (u+(v-u)*f for u, v in zip(a, b))
    return x+lift*sin(angle), y-lift*cos(angle), z


# Transfer weight onto the rear foot without moving a grip, a head pivot or
# the seat. The shoulder girdle counter-rotates above the displaced pelvis.
_HIP = {'monk':.012,'bai':.026,'xu':.030,'boatman':.020}
_SHOULDER = {'monk':-.010,'bai':.013,'xu':.019,'boatman':-.021,'scholar':.014}


def _skirt(role, cloth, trim, waist, width, seated, n):
    hem, spread, _, count, bias = _CUT[role]
    short = role == 'boatman'
    lady = role == 'bai'
    # Warp threads turn over the knees, then hang vertically to the ankle.
    if seated:
        levels = [(hem,spread,.213,-.300), (.167,.247,.211,-.296),
                  (.230,.237,.204,-.293), (.315,.231,.202,-.287),
                  (.370,.232,.217,-.274), (.406,.237,.244,-.249),
                  (.428,.241,.285,-.214), (.455,.241,.321,-.173),
                  (.474,.238,.339,-.146), (.493,.235,.332,-.137),
                  (.505,.229,.303,-.113), (.512,.213,.255,-.085),
                  (waist-.050,.205,.195,-.039), (waist-.040,.184,.157,-.011)]
    elif short:
        levels = [(hem,spread,.205,0), (.796,.239,.193,0), (.835,.230,.184,0),
                  (.872,.222,.181,0), (.909,.209,.173,0), (.94,.192,.161,0)]
    else:
        levels = []
        for f in (0,.054,.111,.171,.224,.278,.321,.339,.361,.414,.49,.56,.637,.71,.78,.85,.89,.916,.935):
            # The front clears the advancing leg; excess cloth trails behind.
            fullness = (1-f)**1.52
            if role == 'monk':
                # Unbelted haiqing hangs nearly plumb below the hips.
                fullness = 1-f*f
            elif lady:
                fullness += .135*sin(pi*f)**2
            rx = .191*width + (spread-.191*width)*fullness + .012*sin(f*pi)
            ry = .155 + (.79*spread-.155)*fullness + .013*sin(f*pi)
            levels.append((hem+(waist-hem)*f,rx,ry,(.051 if lady else .022)*fullness))
    if not seated:
        levels.append((waist-.047,.177*width,.145,0))
    levels.extend([(waist-.028,.164*width,.134,0), (waist,.158*width,.128,0)])
    # Add intermediate courses where gravity changes direction over the lap.
    refined = []
    for i, level in enumerate(levels):
        if i and (i > 1 or seated):
            prev = levels[i-1]
            refined.append(tuple((a+b)*.5 for a,b in zip(prev, level)))
        refined.append(level)
    levels = refined
    rows = []
    for z, rx, ry, cy in levels:
        h = (waist-z)/(waist-hem)
        row = []
        for i in range(n):
            a = tau*i/n
            s, c = sin(a), cos(a)
            # Broad, moving ridge with a pinched return. Secondary creases fade
            # independently; avoid equally spaced flutes or rigid radial fans.
            twist = .12*h*sin(2*a+bias)+.061*sin(4*h+3*a)+.085*h*bias
            phase = count*(a+twist)+.67*sin(3*a+bias)+.43*cos(5*a-h)
            fold = sin(phase)-.31*cos(2*phase+.87)+.39*sin(6*a-2.7*h+bias)
            depth = (.009+.014*h)*(.78+.26*cos(4*a-3*h)+.15*sin(3*a+bias))
            if lady:
                depth *= .95
                fold += .14*sin(phase*2+2*h)
            if role == 'monk':
                # Stacked pleats spring open as they clear the forward knee.
                depth *= 1.13+.21*sin(3*a+5*h)
                fold += .43*sin(4*a+.7*h)*exp(-((h-.64)/.31)**2)
            if seated:
                depth *= .88-.54*exp(-((z-.503)/.048)**2)
            # A pressed-over pleat has a rounded arris beside a deep, thin tuck.
            tuck = exp(-((sin(.5*(phase+1.46))/.221)**2))
            ripple = (fold-.72*tuck)*depth*min(1,h*21)
            if not seated and not short:
                # Below the shin the tucked warp relaxes. Alternate panels
                # run out at different heights, merging into broad, shallow
                # flutes along the bias instead of a star-shaped cut edge.
                shin = min(1,max(0,(h-.43+.14*sin(4*a+bias)+.05*cos(7*a))/.48))
                release = shin*shin*(3-2*shin)
                ripple *= 1-.62*release
                swing = 7*a+.64*sin(3*a+bias)+3.3*h+.75*sin(2*a-4*h)
                ripple += release*(.014*sin(swing)+.006*cos(3*a-.75*bias+2*h))
                if role == 'xu':
                    # The rear leg carries the weight; the other shin draws
                    # a diagonal return into the hanging side panel.
                    ripple += .012*sin(6*a+5*h)*sin(pi*h)**2
                    ripple -= .012*s*s*exp(-((h-.74)/.24)**2)
            if not seated:
                # Drag radiates from the load-bearing hip. Alternate long
                # knife pleats with shorter crushed folds above the knee.
                span = h-.24-.10*s+.035*sin(3*a+bias)
                ripple += .009*sin(60*span)*exp(-(span/.19)**2)*(.82+.38*c)
                slash = phase+.51*sin(5*a+4*h)+4*h
                ripple += .006*sin(slash+8*a+3*h)*sin(pi*h)**2*cos(3*a+2*h)**2
                drag = z-waist+.082+.043*s-.018*cos(a*3+bias)
                ripple += .006*sin(91*drag)*exp(-(drag/.052)**2)
            rise = (.009*sin(3*a+bias)+.004*cos(7*a)-.0015*fold)*h**3
            if seated:
                rise += .009*cos(5*a+bias)*exp(-((z-.445)/.079)**2)
            elif not short:
                rise += (.017 if lady else .013)*c*h**3
                if lady:
                    rise = max(-.015,rise)
            x = (rx+ripple)*s + .016*h*h*sin(bias) + _HIP.get(role,0)*(1-h*h)
            y = cy-(ry+ripple)*c + (.022 if short else .034)*s*h
            if short:
                # Ease the tunic over each flexed thigh before tucking into
                # the sash. The forward knee needs more space than the rear.
                x += .028*s*min(1,h*2.7)
                y -= h*(.046-.023*s)*max(0,c)
            if not seated and not short:
                # The front shoe is advanced on the wearer's right.
                knee = exp(-(sin(.5*(a+.48))/.23)**2-((h-.62)/.234)**2)
                advance = .017 if role == 'monk' else .035 if lady else .045
                y -= advance*knee
                rise += .32*advance*knee + .010*s*sin(pi*h)
                # Lean the return of each pleat toward its free edge.
                knife = .34*depth*cos(phase-.57)*min(1,h*14)*(1-.90*release)
                x += knife*c
                y += knife*s
            row.append((x,y,z+rise))
        rows.append(row)
    # Folded facing under the hem, with an eased bead on the outer turn.
    edge = .011 if short else (.033 if role == 'su' else .019)
    hem_rows = [[(x+r*sin(i*tau/n), y-r*cos(i*tau/n), z+dz)
                 for i,(x,y,z) in enumerate(rows[0])]
                for r,dz in ((-.008,.012),(-.005,.001),(0,0),(.001,edge*.82),(0,edge))]
    strip(trim,hem_rows,n)
    path(trim,hem_rows[3]+hem_rows[3][:1],.00165,6)
    rows[0] = hem_rows[-1]
    if not short:
        # Offset the lining behind the hem and roll it under; a change of
        # pleat phase keeps the petticoat from tracing the same scallops.
        facing = 'cloth:silk' if role=='bai' else 'ramie:#928775' if role=='monk' else cloth
        underskirt = []
        for up,r in ((.008,-.042),(.002,-.038),(.003,-.035),(.021,-.034),(.065,-.045)):
            course = []
            for j,(x,y,z) in enumerate(hem_rows[2]):
                a = j*tau/n
                depth = r+.004*sin(8*a+bias)
                course.append((x+sin(a)*depth,y-cos(a)*depth,z+up-.018+.006*cos(5*a)))
            underskirt.append(course)
        strip(facing,underskirt,n)
    if role == 'xu' and not seated:
        # Lanshan: a transverse piecing band above the lower skirt panel.
        strip(cloth,rows[:14],n)
        strip(trim,rows[13:16],n)
        strip(cloth,rows[15:],n)
    else:
        strip(cloth,rows,n)
    # Down the back the two loom widths are joined with a raised felled seam.
    # The overlapping front panel pulls across the wearer's right hip.
    if role != 'bai':
        for front in (False,True):
            welt = []
            for row in rows:
                h = (waist-row[0][2])/(waist-hem)
                a = -1.12+.64*h+.056*sin(h*4+bias) if front else pi+.055*sin(4*h)
                if seated and front:
                    a += .23*sin(h*pi)
                welt.append([_sample(row,a+d,r) for d,r in
                             ((-.037,-.002),(-.028,.003),(-.010,.004),(.018,.002),(.054,-.002))])
            _panel(cloth,welt)
    return rows


def _sew(role, cloth, trim, rows, low, high, m, dz, support):
    """One continuous cloth surface; only the warp changes at the sleeve seam."""
    n = len(rows[0])
    verts, faces, uv = [], [], []
    scale = 1/tile_size(cloth)

    def attach(row, before, v, travel, step, skip=None):
        indices = []
        for j,p in enumerate(row):
            if skip and skip(j):
                indices.append(None)
            else:
                indices.append(len(verts))
                verts.append(p)
        if before:
            for j,b in enumerate(indices):
                k = (j+1)%len(row)
                quad = before[j],before[k],indices[k],b
                if None in quad:
                    continue
                if (low <= v < high and len(row)==n and
                        abs((j+.5)%(n//2)-n//4)<m):
                    continue
                faces.append(quad)
                u = ((j+len(row)//2)%len(row))*step
                uv.extend(((u,travel[0]),(u+step,travel[0]),
                           (u+step,travel[1]),(u,travel[1])))
        return indices

    def cut(j):
        return abs(j%(n//2)-n//4)<m

    ids = []
    for i,row in enumerate(rows):
        v = (row[0][2]-dz)*scale
        ids.append(attach(row,ids[-1] if ids else None,i-1,
                          (last if i else v,v),1.075*scale/n,cut if low<i<high else None))
        last = v
    for side in (-1,1):
        c = n//4 if side==1 else 3*n//4
        seam = ([ids[high][c-j] for j in range(m)]
                + [ids[i][c-m] for i in range(high,low,-1)]
                + [ids[low][j] for j in range(c-m,c+m)]
                + [ids[i][c+m] for i in range(low,high)]
                + [ids[high][c+j] for j in range(m,0,-1)])
        origin = Vector((0,0,dz))
        rim = [(Vector(verts[j])-origin)*1000 for j in seam]
        with group(None,origin):
            courses = sleeve(role,side,cloth,trim,bool(dz),rim)
        travel = 0
        for i in range(1,len(courses)):
            row = courses[i]
            v = travel+sum((a-b).length for a,b in zip(row,courses[i-1]))*.001*scale/len(row)
            seam = attach([origin+p*.001 for p in row],seam,-1,(travel,v),.65*scale/len(row))
            travel = v
    if role == 'monk':
        support.append(BVHTree.FromPolygons(verts,faces))
    mapped_mesh(cloth,verts,faces,uv)


def _bodice(role, cloth, trim, waist, width, dz, n):
    # Spiral drag lines run from the armpit into the secured waist. Fullness
    # pools above the tie and eases off toward the shoulder yoke.
    bias = _CUT[role][-1]
    padded = role in ('guest','scholar')
    levels = [(waist,.158*width,.128), (waist+.027,.163*width,.132),
              (waist+.042,.174*width,.139), (waist+.054,.182*width,.145)]
    for i in range(1,13):
        f = i/12
        levels.append((waist+.054+(1.235+dz-waist-.054)*f,
                       (.181+.010*f-.005*sin(pi*f))*width,.144+.012*f))
    low = len(levels)-1
    for i in range(1,21):
        f = i/20
        levels.append((1.235+dz+.147*f,
                       (.191-.024*f*f+.004*sin(pi*f))*width,.156-.039*f*f))
    high = len(levels)-1
    m = round(n*.077)
    levels.extend([(z+dz,x*width,y) for z,x,y in (
        (1.390,.151,.109),(1.399,.134,.101),(1.408,.115,.092),
        (1.417,.094,.080),(1.425,.073,.065),(1.432,.055,.050),
        (1.437,.040,.038),(1.439,.031,.031))])
    rows = []
    for k,(z, rx, ry) in enumerate(levels):
        h = z-waist
        ease = min(1,h/.061,max(0,(1.427+dz-z)/.086))
        row = []
        for i in range(n):
            a = tau*i/n
            s, c = sin(a), cos(a)
            drag = h-.067+.057*s+.021*sin(2*a+bias)
            # The diagonal overlap is pressed flat across the sternum.
            # Wrinkles fan into the two side seams instead of ringing the body.
            crease = .006*sin(8*a+5*h+bias)+.003*sin(13*a-9*h)
            crease += .011*sin(77*drag)*exp(-((drag-.029)/.080)**2)
            crease += .005*sin(38*h+5*s+1.5*c)*c
            crease *= .55+.57*s*s
            fan = 1.337+dz-z-.137*abs(s)+.018*sin(3*a+bias)
            crease += (.009*sin(80*fan)-.004*cos(132*fan))*exp(-(fan/.098)**2)*s*s
            # Fanned tension creases below the lifted sleeve.
            arm = h-.173+.084*s-.033*c
            crease += .005*sin(87*arm)*exp(-(arm/.065)**2)*s*s
            dr = ease*(crease+(.008 if padded else 0))
            # Round the four corners of the cut and ease the chest out
            # towards the folds drawn from the front of the armhole.
            f = min(1,max(0,(k-low)/(high-low)))
            arc = abs(i%(n//2)-n//4)/m
            arch = max(0,1-arc*arc)
            rise = .010*arch*exp(-((k-high)/5)**2)-.018*arch*exp(-((k-low)/5)**2)
            pull = sin(pi*f)*exp(-((arc-1)/.56)**2)
            load = max(0,1-h/(1.400+dz-waist))
            shoulder = min(1,max(0,(z-dz-1.13)/.21))
            rise += _SHOULDER.get(role,-.009)*s*shoulder*min(1,rx/.122)
            x = (rx+dr-.012*pull)*s + _HIP.get(role,0)*load
            y = -(ry+dr+.049*pull)*c - .009*ease
            y -= .017*s*shoulder*min(1,rx/.135)
            if role == 'bai':
                y += .020*c*ease
                y -= .015*max(c,0)*exp(-((z-dz-1.259)/.077)**2)
            row.append((x,y,z+rise))
        rows.append(row)
    support = []
    _sew(role,cloth,trim,rows,low,high,m,dz,support)
    return rows,support


def _round_collar(rows, cloth, trim):
    # Yuanling robe: the folded circular neckline closes at the wearer's
    # right collarbone. The linen under-shirt is visible at the throat.
    n = len(rows[0])
    band = []
    for f,lift in ((0,0),(.04,.004),(.09,.007),(.15,.007),(.21,.006),
                   (.37,.007),(.61,.007),(.84,.007),(.94,.008),(1,.006),(1,.001)):
        course = []
        for j in range(n):
            a = tau*j/n
            s,c = sin(a),cos(a)
            # Develop the band directly on the garment. The front drops
            # lower than the back, leaving the inner collar peeking above.
            station = -6.3-3.8*max(0,c)**2 + .30*s + f*(2.0+2.6*max(0,c)**2)
            k = int(station)
            p = Vector(rows[k][j]).lerp(Vector(rows[k-1][j]),k-station)
            course.append(p+Vector((lift*.69*s,-lift*.69*c,lift*.46)))
        band.append(course)
    strip(trim,band,n)
    path('damask:#7b9d94',band[3]+band[3][:1],.0015,6)
    # The facing falls over the chest, fastened with a short cloth loop.
    front = []
    for row in rows[-19:-8]:
        t = len(front)/10
        front.append([_sample(row,-1.28+.56*t+d,.005+v)
                      for d,v in ((-.089,0),(-.061,.002),(.045,.001),(.063,0))])
    _panel(cloth,front)
    p = Vector(front[-2][2])
    ball('bronze',p,(.006,.005,.006),14,7)
    path(trim,[p+Vector((-.013,0,h)) for h in (-.005,.005)]+[p],.0028,7)
    inset = []
    for z,x,y in ((1.397,.095,.097),(1.405,.090,.091),(1.419,.083,.085),
                  (1.431,.073,.079),(1.441,.064,.070),(1.445,.059,.065),
                  (1.447,.057,.063),(1.444,.053,.060)):
        row = []
        for j in range(n):
            a = tau*j/n
            s,c = sin(a),cos(a)
            row.append((x*s,-y*c-.015,z+.009*(1-c)+.004*s-.009*max(c,0)**5))
        inset.append(row)
    strip('cloth:silk',inset,n)
    path('cloth:#c4b397',inset[-3]+inset[-3][:1],.0012,6)


def _collar(role, rows, trim, dz):
    # Jiaoling youren. Carry the same folded strip from the hidden right
    # front, around the nape and down to the tie on the wearer's right hip.
    broad = role in ('su','guest','scholar')
    breadth = .052 if role == 'monk' else .049 if broad else (.030 if role == 'boatman' else .038)
    facing = 'cloth:'+('#b5a791' if role == 'monk' else '#d6c8aa' if role == 'boatman' else 'silk')
    crossing = 1.342 if role == 'monk' else 1.329 if broad else 1.318
    # Measured from the inside edge of the under-collar to the rolled lip.
    profile = ((0,-.002),(.018,.0005),(.045,.001),(.15,.001),(.175,.0003),
               (.185,.002),(.22,.003),(.36,.0035),(.55,.004),(.75,.0035),
               (.93,.003),(.978,.002),(1,-.001),(1,-.006))
    fronts = {}
    for side in (-1,1):
        courses = []
        for row in rows[1:]:
            z = row[0][2]-dz
            if z > 1.3821:
                break
            if side < 0 and z < crossing-.013:
                continue
            offset = (z-crossing)*.73
            radius = abs(row[len(row)//4][0]-row[0][0])
            # Curve the lower tail onto the flank; tuck the underlap into
            # the upper one instead of leaving a square-cut end exposed.
            if offset < 0:
                offset /= (1+(offset/.148)**4)**.25
            lift = (.004+.007*(side>0))*min(1,(row[0][2]-rows[0][0][2])/.061)
            if side<0:
                lift -= .012*max(0,1-(z-crossing+.013)/.034)
            course = []
            for f,roll in profile:
                # Wrap the full width around the hip rather than truncating
                # the outer edge where a projected strip reaches the flank.
                a = side*(asin(max(-.93,min(.93,offset/radius)))+(f-.5)*(breadth+.011)/radius)
                course.append(Vector(_sample(row,a,lift+roll)))
            courses.append(course)
        # Bias-cut collar tape cannot turn into each individual wrinkle.
        # Distribute the tension across several picks, pressing it flat.
        for _ in range(4):
            courses = [courses[0],*[[q.lerp((p+r)*.5,.67) for p,q,r in zip(a,b,c)]
                                    for a,b,c in zip(courses,courses[1:],courses[2:])],courses[-1]]
        # Roll onto the trapezius on a tangent to the front edge. The facing
        # flares inward under the throat and follows the band around the back.
        front = courses[-1]
        for j in range(1,19):
            t = j/18
            u = 1-t
            course = []
            for i,(f,roll) in enumerate(profile):
                root = front[i]
                edge = .048+(.052 if broad else .046)*f
                end = Vector((side*(edge+roll*.6),-.017,
                              1.458-.040*f+dz+roll*.8+side*.004))
                a = root + Vector((side*.022,.020,.030))
                b = end + Vector((side*.003,-.055,-.002))
                p = root*u**3+a*(3*t*u*u)+b*(3*u*t*t)+end*t**3
                p.x -= side*.011*sin(t*pi)*(1-f)**3
                course.append(p)
            courses.append(course)
        # The under-robe closes higher than the outer wrap. Keep its folded
        # edge on the breast until it slips under the actual neck, avoiding a
        # round patch of bodice showing through the V in the outer garment.
        inset = []
        for course in courses:
            p = course[0]
            h = p.z-dz
            if h < crossing+.012:
                continue
            tuck = min(1,(h-crossing-.012)/.02)
            turn = min(1,max(0,(h-1.421)/.032))
            turn = turn*turn*(3-2*turn)
            # Stagger the undershirt overlap above the outer V, roll the
            # linen edge into a narrow welt and ease it onto the throat.
            x = side*(max(-.012,(h-1.413)*.74)*(1-turn)+.040*turn)
            x = p.x+(x-p.x)*tuck
            y = p.y+min(.019,max(0,h-1.398)*.53)-.005-.002*side
            q = Vector((x,y,p.z))
            inset.append([q.lerp(p,t)+Vector((0,-lift*tuck,0))
                          for t,lift in ((0,-.002),(.035,.001),(.11,.002),(.19,.001),
                                         (.23,-.0003),(.28,.001),(.53,.002),(.78,.001),(1,0))])
        if side<0:
            inset = [list(reversed(row)) for row in inset]
        _panel(facing,inset)
        fronts[side] = courses
    # The under-shirt continues behind the crossing to the neck itself.
    # No sliver of dark over-robe should show inside a white collar.
    facing_rows = []
    for row in rows:
        z = row[0][2]-dz
        if z >= crossing+.019:
            span = min(.63,.09+4*(z-crossing))
            facing_rows.append([_sample(row,span*(i/8-1),.004) for i in range(17)])
    _panel(facing,facing_rows)
    band = fronts[1]
    shoulder = band[-1]
    for j in range(1,40):
        a = pi*j/40
        band.append([Vector((p.x*cos(a),p.y+(.055+.057*f)*sin(a),
                             p.z+(.012-.020*f)*sin(a)**2))
                     for p,(f,_) in zip(shoulder,profile)])
    band.extend(reversed(fronts[-1]))
    # Continuous selvages and grain along the bend, including the inner turn.
    for mat,lo,hi in ((facing,0,4),(trim,4,len(profile)-1)):
        width = hi-lo+1
        verts,faces,uv = [],[],[]
        travel = 0
        for i,row in enumerate(band):
            verts.extend(row[lo:hi+1])
            if not i:
                continue
            v = travel+dist(row[8],band[i-1][8])/tile_size(mat)
            for j in range(width-1):
                k = (i-1)*width+j
                faces.append((k,k+1,k+1+width,k+width))
                u,w = (profile[q][0]*(breadth+.011)/tile_size(mat) for q in (lo+j,lo+j+1))
                uv.extend(((u,travel),(w,travel),(w,v),(u,v)))
            travel = v
        mapped_mesh(mat,verts,faces,uv)
    path(trim,[r[-3] for r in band],.00145,7)
    if role == 'monk':
        # The sanbaoling is built up from three turned layers; dense parallel
        # rows of thread reinforce its front where the outer garment rubs.
        for j in (6,8):
            lip = [[row[j].lerp(row[j+1],u)+Vector((0,-v,0))
                    for u,v in ((0,0),(.08,.0016),(.21,.0018),(.35,0))]
                   for row in band]
            _panel(trim,lip)
        for j in (6,7,8,9,10):
            path('cloth:#66594c',[row[j] for row in band],.0008,6)
    if role == 'bai':
        for row in band[4::6]:
            p = row[8]
            if p.y > -.095:
                continue
            for k in range(5):
                a = k*tau/5
                ball('silk',(p.x+.005*cos(a),p.y-.002,p.z+.005*sin(a)),(.003,.0017,.0035),8,5)
            ball('gold',(p.x,p.y-.003,p.z),(.002,.0015,.002),8,4)
    return band


def _belt(role, sash, waist, width, n):
    broad = role == 'bai'
    rows = []
    for h,r in ((-.034,.001),(-.032,.008),(-.023,.009),(-.015,.006),
                (-.010,.009),(.009,.006),(.014,.010),(.029,.010),(.033,.004)):
        row = []
        for j in range(n):
            a = j*tau/n
            pull = .005*sin(a+.63)+.003*cos(3*a-14*h)
            row.append((((.169+r)*width)*sin(a)+_HIP.get(role,0),-(.138+r)*cos(a),
                        waist+h*(1.31 if broad else 1)+pull+.010*sin(a)))
        rows.append(row)
    strip(sash,rows,n)
    # A second, narrower winding rides diagonally over the first.
    winding = []
    for h,r in ((-.012,.009),(-.010,.013),(.006,.015),(.009,.012),(.010,.009)):
        row = []
        for j in range(n):
            a = j*tau/n
            row.append((((.169+r)*width)*sin(a)+_HIP.get(role,0),-(.138+r)*cos(a),
                        waist+h+.012*sin(2*a+.85)-.004*cos(3*a)+.010*sin(a)))
        winding.append(row)
    strip(sash,winding,n)
    return rows


def _ties(role, sash, belt, skirt, seated):
    # Flattened knot and two bias-cut tie ends, in contact even on a bent lap.
    angle = -.54 if role != 'bai' else -.30
    x,y,z = _sample(belt[4],angle,.009)
    ball(sash,(x,y,z),(.029,.018,.022),14,8)
    for turn in (-1,1):
        path(sash,[(x+.021*turn,y,z-.019),(x+.012*turn,y-.016,z-.010),
                   (x-.005*turn,y-.020,z+.011),(x-.020*turn,y-.005,z+.021)],.006,7)
    for side in (-1,1):
        rows = []
        length = {'boatman':.143,'bai':.566,'xu':.395}.get(role,.299)
        for row in reversed(skirt):
            drop = z-row[0][2]
            if drop > length:
                break
            a = angle+side*(.042+.49*drop)+.078*sin(drop*10)
            if role == 'bai':
                a += side*.126*sin(7*drop)+.17*sin(11*drop)*drop
            if seated:
                a *= .76
            rows.append([_sample(row,a+u,.021+v) for u,v in
                         ((-.078,0),(-.059,.003),(.023,.005),(.078,0))])
        rows.insert(0,[_sample(belt[4],angle+u,.014) for u in (-.081,-.032,.032,.081)])
        rows.reverse()
        # Under tension a tie skips the hollows of the pleats underneath.
        for _ in range(3):
            rows = [rows[0],*[[Vector(q).lerp((Vector(p)+Vector(r))*.5,.60)
                              for p,q,r in zip(a,b,c)]
                             for a,b,c in zip(rows,rows[1:],rows[2:])],rows[-1]]
        _panel(sash,rows)
        if role == 'bai':
            path('silk',[row[1] for row in rows],.0014,5)
            p = Vector(rows[0][1])
            ball('jade',p,(.008,.005,.011),14,8)
            for j in range(-4,5):
                tip = p+Vector((.002*j-.024*side,-.018,-.113-.003*cos(j)))
                mid = p.lerp(tip,.42)+Vector((.012*side,-.005,0))
                path(sash,[p,mid,tip],[.001,.0017,.0012],6)
    if role in ('bai','xu','su'):
        stone = 'jade' if role != 'su' else 'bronze'
        ball(stone,(x-.004,y-.017,z),(.019,.006,.016),12,6)
        ball(sash,(x-.004,y-.023,z),(.005,.002,.005),8,4)


def _beizi(cloth, trim, skirt, waist, chest):
    # Loose blue-green bindings outline an open white jacket. Its shorter
    # skirts part at the front, leaving the fine pleating underneath exposed.
    # Two straight front facings lie over the cross-collared under-robe,
    # disappear under the sash and pick up again below its lower edge.
    cord = 'damask:#659892'
    for side in (-1,1):
        lapel,front = [],[]
        for row in chest:
            z = row[0][2]
            if z>1.398:
                break
            t = (z-waist)/(1.398-waist)
            angle = side*(.39+.16*t)
            ease = min(1,t*7,(1-t)*10)
            lapel.append([_sample(row,angle+side*d,lift*ease)
                          for d,lift in ((-.065,.005),(-.048,.014),(-.029,.016),(.086,.015),
                                         (.159,.014),(.180,.016),(.196,.009))])
            course = [lapel[-1][-1]]
            for j in range(1,13):
                u = j/12
                a = angle+side*(.196+.42*u)
                lift = (.009+.004*sin(8*u+4*t))*ease*(1-u)
                course.append(_sample(row,a,lift))
            front.append(course)
        if side < 0:
            for row in front+lapel:
                row.reverse()
        _panel(cloth,front)
        _panel(trim,lapel)
        path(cord,[row[1 if side>0 else -2] for row in lapel],.00165,6)
        path('silk',[row[-2 if side>0 else 1] for row in lapel],.0018,6)
    coat = []
    for row in skirt:
        z = row[0][2]
        if z < .297:
            continue
        h = (waist-z)/(waist-.297)
        left, right = .34+.49*h+.086*sin(6*h), tau-.34-.32*h+.056*sin(8*h)
        course = []
        for j in range(101):
            a = left+(right-left)*j/100
            lift = .026+.010*sin(8*a+2*h)+.011*h*h*cos(5*a)
            # Loose silk opens out to the rear, drawn taut in scallops along
            # the two front bindings. Leave the fine inner pleats visible.
            lift += .045*h*h*(1-cos(a))*.5
            lift += .012*sin(14*h+4*a)*sin(pi*h)**2
            x,y,z0 = _sample(row,a,lift*min(1,24*h))
            course.append((x,y,z0+h**3*(.061*cos(a)+.027*sin(3*a))))
        coat.append(course)
    # A fine over-robe bridges the sharp knife pleats of the under-skirt.
    # Preserve the two open facings and relax the cloth between them.
    for _ in range(3):
        coat = [[row[0],*[Vector(q).lerp((Vector(p)+Vector(r))*.5,.56)
                          for p,q,r in zip(row,row[1:],row[2:])],row[-1]] for row in coat]
    _panel(cloth,coat)
    for side in (0,-1):
        facing = []
        for row in coat:
            cut = row[:5] if side == 0 else row[-5:]
            facing.append([(x*1.019,y*1.019,z) for x,y,z in cut])
        _panel(trim,facing)
        path('silk',[r[side] for r in facing],.002,6)
        path('damask:#659892',[r[-1-side] for r in facing],.0024,6)
        # Silk vine with alternately couched leaves on the broad facing.
        vine = []
        for i,row in enumerate(facing):
            base = Vector(row[2])
            tangent = (Vector(row[4])-Vector(row[0])).normalized()
            outward = Vector((base.x,base.y,0)).normalized()
            p = base+outward*.003+tangent*(.005*sin(i*1.21))
            vine.append(p)
            if i%2 or i==0:
                continue
            sign = 1 if i%4 else -1
            end = p+tangent*(.009*sign)+Vector((0,0,.011))
            path('silk',[p,p.lerp(end,.6)+outward*.001,end],[.0008,.003,.0006],6)
        path('silk',vine,.0011,6)
    _panel(trim,[[(x*1.016,y*1.016,z) for x,y,z in row] for row in coat[:3]])
    path('damask:#659892',coat[0],.003,7)


def _mala(chest, robe, collar, dz):
    """Drape the strand on the actual folds, with uniform spacing along the cord."""
    verts, faces = [], []
    for sheet,closed in ((chest,True),(robe,True),(collar,False)):
        n = len(sheet[0])
        for i,row in enumerate(sheet):
            base = len(verts)
            verts.extend(row)
            if i:
                for j in range(n if closed else n-1):
                    k = (j+1)%n
                    faces.append((base+j-n,base+k-n,base+k,base+j))
    cloth = BVHTree.FromPolygons(verts,faces)

    def against(x,z):
        hit = cloth.ray_cast((x,-.38,z+dz),(0,1,0))[0]
        return hit + Vector((0,-.006,0))

    # Follow the front until it turns sharply onto the shoulders. The last
    # beads ride over the binding, then meet behind the nape.
    points = []
    for i in range(121):
        a = .155+(pi-.31)*i/120
        points.append(against(.090*cos(a),1.426-.282*sin(a)))
    def shoulder(s):
        for j in range(1,25):
            y = -.092+.162*j/24
            x = s*(.089-.012*(j/24)**2)
            hit = cloth.ray_cast((x,y,1.55+dz),(0,0,-1))[0]
            yield hit+Vector((0,0,.006))

    root = points[60]
    strand = [root,*points[61:],*shoulder(-1),
              *(Vector((-.077*cos(a),.070+.023*sin(a),1.421+dz+.009*sin(a)))
                for a in (pi*j/32 for j in range(1,32))),
              *reversed(list(shoulder(1))),*points[:61]]
    # Tension bridges narrow valleys between pleats.
    for _ in range(3):
        strand = [strand[0],*((a+2*b+c)*.25 for a,b,c in zip(strand,strand[1:],strand[2:])),strand[-1]]
    lengths = [0]
    for a,b in zip(strand,strand[1:]):
        lengths.append(lengths[-1]+dist(a,b))
    count = 108
    radius = lengths[-1]*.477/count
    beads = []
    j = 1
    for i in range(count):
        target = lengths[-1]*i/count
        while lengths[j]<target:
            j += 1
        p = strand[j-1].lerp(strand[j],(target-lengths[j-1])/(lengths[j]-lengths[j-1]))
        beads.append(p)
        r = radius*(1.48 if i==0 else 1.12 if i%27==0 else 1)
        ball('darkWood' if i%27 else '#864328',p,(r,r,r),18,12)
    path('wine',beads+[root],.00125,9)
    knot = root-Vector((0,.002,.014))
    drape = [knot]+[against(.003*t,1.13-.064*t)+Vector((0,-.006,0))
                   for t in (j/9 for j in range(1,10))]
    path('wine',[root,*drape],[.0018,.003]+[.005]*9,9)
    ball('wine',knot,(.004,.004,.006),12,8)
    for i in range(8):
        a = i*tau/8
        offset = Vector((cos(a),sin(a),0))
        path('wine',[p+offset*(.007*j/9) for j,p in enumerate(drape)],.00125,5)


def _kasaya(trim, sash, skirt, chest, collar, dz, n, shoulders):
    # Seven pieced columns. The upper edge climbs over the left shoulder and
    # drops under the right arm; the back is as articulated as the front.
    support = skirt+chest[1:]
    # The rectangular cloth is caught high at the left clavicle. The free
    # lower corner hangs below the knee and the field seams sag with it.
    rows = [[] for _ in range(61)]
    for j in range(n):
        a = tau*j/n
        s,c = sin(a),cos(a)
        high = 1.245+.146*s-.021*c+.026*c*c+dz
        low = max(.345+.106*sin(a-.65)+.044*sin(2*a+.5)+dz,skirt[0][j][2]+.043)
        k = 0
        for i,row in enumerate(rows):
            t = i/60
            z = low+(high-low)*t
            z -= .044*sin(pi*t)*cos(a+.56*t)**2
            # Bridge the pinched waist and carry the top over the shoulder
            # instead of tapering to the neckline of the underlying garment.
            sample_z = min(z,1.371+dz)
            while support[k+1][j][2] < sample_z:
                k += 1
            x,y,z0 = support[k][j]
            u,v,z1 = support[k+1][j]
            f = (sample_z-z0)/(z1-z0)
            take_up = exp(-((z-1.02-dz)/.104)**2)
            # Tension arcs rise toward the ring. Below the waist the warp
            # hangs freely in long pleats, not concentric rolling ripples.
            diagonal = 43*(high-z)+1.7*sin(3*a-5*t)+7*t*s
            sag = (sin(diagonal)-.39*cos(2*diagonal))*(.001+.009*t**3)
            ease = .026+.028*take_up+.006*cos(7*a+3*t)+sag
            ease += .011*sin(11*a+4*t)*sin(pi*t)**2
            ridge = 17*a+5*t+.8*sin(4*a-3*t)
            ease += (.009*cos(ridge)-.004*sin(2*ridge))*(1-t)**1.4
            shoulder = s**4*t**7 if s>0 else 0
            # Rotate the end of the panel inward over the acromion and
            # allow a soft dart where the clasp carries both turned edges.
            pinch = exp(-((sin(.5*(a-.68))/.23)**2)-((t-.98)/.14)**2)
            ease += .009*pinch*sin(29*a+14*t)-.029*shoulder
            # Tuck the field beneath the moving armhole below the clasp.
            ease -= .018*exp(-((a-1.11)/.26)**2-((t-.92)/.08)**2)
            row.append((x+(u-x)*f+ease*s,y+(v-y)*f-ease*c,z+.008*pinch))
    # The broad suspended rectangle spans short creases of the under-robe.
    # Blend individual warp threads across the back of the cinched sash.
    for j in range(n):
        for _ in range(3):
            warp = [Vector(row[j]) for row in rows]
            for i in range(1,60):
                p = warp[i]
                w = .68*exp(-((p.z-dz-1.026)/.164)**2)
                rows[i][j] = p.lerp((warp[i-1]+warp[i+1])*.5,w)
    # Bring the two edges over the actual left shoulder. The cloth travels
    # across the convex shoulder rather than clipping into the sleeve cap.
    for column in range(n//2):
        a = tau*min(column,n//2-column)/n
        x,y,z = rows[-1][column]
        overlap = min(1,max(0,(a-.52)/.65))
        if not overlap:
            continue
        target_x = x+(.118-x)*overlap
        hit = shoulders.ray_cast((target_x,y,1.53+dz),(0,0,-1),.24)[0]
        if hit is None:
            continue
        for i in range(48,61):
            t = (i-48)/12
            u,v,w = rows[i][column]
            pull = t*t*overlap
            top = hit.z+.008
            rows[i][column] = (u+(.118-x)*pull+.018*sin(pi*t)*overlap,
                               v,w+(top-z)*pull)
    def folded(row,lift,dz):
        return [(x+lift*sin(tau*j/n),y-lift*cos(tau*j/n),z+dz)
                for j,(x,y,z) in enumerate(row)]
    strip(sash,[folded(rows[0],-.024,.009),folded(rows[0],-.004,-.002),*rows[:3]],n)
    strip(trim,rows[2:-2],n)
    # Return the upper binding towards the neck across the trapezius, with
    # the opposite edge tucked down between the chest and the right sleeve.
    turn = []
    for j,(x,y,z) in enumerate(rows[-1]):
        a = tau*j/n
        shoulder = max(0,sin(a))**4
        turn.append((x-(.032+.034*shoulder)*sin(a),y+.032*cos(a),
                     z-.021+.026*shoulder))
    strip(sash,[*rows[-3:],folded(rows[-1],-.004,.002),turn],n)
    for row in (rows[2],rows[-3]):
        path('cloth:#d99a52',row+row[:1],.0016,6)
    # Three long, one short patch per column. Use the actual warped ridges
    # for both sides of the overlapping seams rather than a painted grid.
    for j in range(7):
        start = (j+.48)*tau/7
        stop = start+tau/7
        _panel(sash,[[_sample(row,start+d,lift) for d,lift in
                       ((-.044,.001),(-.037,.004),(.038,.004),(.045,.001))]
                     for row in rows[2:-2]])
        for k in ((10,26,42) if j%2==0 else (18,34,50)):
            edge = []
            for h,lift in ((-.006,.001),(-.005,.003),(.004,.003),(.006,.001)):
                course = []
                for i in range(25):
                    a = start+(stop-start)*i/24
                    x,y,z = _sample(rows[k],a,lift)
                    course.append((x,y,z+h))
                edge.append(course)
            _panel(sash,edge)
    # The brass ring and cloth toggle tie the two selvages together.
    center = Vector(_sample(rows[-2],.68,.011))
    ring = [center+Vector((.016*cos(a),.007*cos(a),.017*sin(a)))
            for a in (tau*i/32 for i in range(33))]
    path('bronze',ring,.0028,8)
    for sign in (-1,1):
        tab = _sample(rows[-2],.68+.23*sign,.002)
        path(sash,[tab,center+Vector((.016*sign,0,.004*sign)),center],
             [.009,.005,.004],8)
    ball('darkWood',center,(.009,.007,.007),16,8)
    _mala(chest,rows,collar,dz)


def robe(role, cloth, trim, sash, dz):
    """Dress the figure without modifying the independently posed limbs."""
    waist = _CUT[role][2]+dz
    width = .837 if role == 'bai' else .968 if role in ('monk','xu') else 1
    n = 144 if role == 'monk' else (192 if role == 'bai' else 120)
    binding = 'ramie:#544e48' if role == 'monk' else trim
    skirt = _skirt(role,cloth,binding,waist,width,bool(dz),n)
    chest,support = _bodice(role,cloth,binding,waist,width,dz,n)
    if role == 'xu':
        _round_collar(chest,cloth,binding)
    else:
        collar = _collar(role,chest,binding,dz)
    belt = _belt(role,binding if role == 'monk' else sash,waist,width,n)
    if role == 'monk':
        _kasaya(trim,sash,skirt,chest,collar,dz,n,support[0])
    else:
        if role == 'bai':
            _beizi('damask:#e2eeeb',trim,skirt,waist,chest)
        _ties(role,sash,belt,skirt,bool(dz))
