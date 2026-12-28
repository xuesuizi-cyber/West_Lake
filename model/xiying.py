"""夕影亭 and the garden approach at the north end of Changqiao.

Timberwork, ridge profiles and foundation after the 2023 and 2025 Hangzhou
photos: hznews.hangzhou.com.cn/chengshi/content/2025-02/25/content_8867532.htm
and pic.hangzhou.com.cn/hzyx/content/content_8988709.html.
"""
from math import cos, pi, sin, tan, tau
from random import Random

from mathutils import Vector

from flora import grass, tree
from geo import beam, box, crown, group, instance, mesh, path, ring, rod, strip


_A = pi / 8
_YAW = -.11355
_JOINT = (29.29, -324.35, 0)
_WOOD = '#432E25'
_DARK = '#291F1A'
_EDGE = '#674330'
_TILE = '#3C3D3C'
_GLAZE = '#50514D'
_STONE = '#929086'
_DAMP = '#555750'


def _wing(upper):
    # One open-sided octant. Keep cylindrical covers parallel, cutting them
    # short where they meet the swept hip, rather than pinching them to a fan.
    outer, inner, z, rise, kick, count = ((2.88, .19, 6.08, 1.61, .54, 13)
                                          if upper else (3.64, 1.59, 4.19, .87, .62, 17))
    width = outer*tan(_A)
    pitch = 2*width / count
    depth = outer-inner

    def point(s, t, h=0):
        d = outer-depth*t
        lift = kick*(abs(s)**3.3)*(1-t)**3
        return Vector((s*d*tan(_A), -d, z+h+rise*(.19*t+.81*t*t)+lift))

    def panel(mat, rows):
        n = len(rows[0])
        faces = [(k,k+1,k+1+n,k+n) for j in range(len(rows)-1)
                 for k in range(j*n,j*n+n-1)]
        mesh(mat, [p for row in rows for p in row], faces, True)

    spans = [2*i/(count*2)-1 for i in range(count*2+1)]
    steps = [j/12 for j in range(13)]
    for mat, h, ts in ((_TILE,0,steps), (_DARK,-.145,steps[::-1])):
        panel(mat, [[point(s,t,h) for s in spans] for t in ts])
    panel(_EDGE, [[point(s,0,h) for s in spans] for h in (-.145,0)])
    panel(_DARK, [[point(s,1,h) for s in spans] for h in (0,-.145)])
    for h, r, mat in ((-.132,.032,_WOOD),(-.024,.026,_DARK)):
        path(mat, [point(s,0,h) for s in spans], r, 6)

    for i in range(count):
        x = (i-(count-1)/2)*pitch
        stop = min(1, (outer-abs(x)/tan(_A))/depth)
        segments = max(2,round(stop*depth/.207))
        def tile(t, h=0):
            return point(x/((outer-depth*t)*tan(_A)),t,h)
        # Overlapping half-round covers with raised joint collars and a drip tile.
        centers = [tile(0,.017)+Vector((0,-.063,0))]
        radii = [.077]
        for j in range(segments):
            centers.extend((tile(stop*j/segments,.017),tile(stop*(j+.87)/segments,.017)))
            radii.extend((.078,.063))
        centers.append(tile(stop,.017))
        path(_GLAZE if i%4 else _TILE, centers, radii+[.073], 8)
        end = centers[0]
        rod(_TILE,end+Vector((0,.016,0)),end+Vector((0,-.019,0)),.081,n=12)
        rod(_GLAZE,end+Vector((0,-.015,0)),end+Vector((0,-.026,0)),.043,n=8)
        path(_WOOD,[tile(t*stop,-.155) for t in (0,.25,.5,.75,1)],.042,6)
        tip = tile(0,-.159)
        rod(_EDGE,tip,tip+Vector((0,-.052,0)),.046,.041,8)
        if i < count-1:
            p = point((x+pitch*.5)/width,0,-.028)
            mesh('#777368',[p+Vector((dx,dy,dz)) for dx,dy,dz in
                 ((-.071,-.057,0),(.071,-.057,0),(0,-.079,-.086),(0,-.094,-.028))],
                 [(0,3,1),(1,3,2),(2,3,0)])

    # Share a single ridge at each seam. Three ledges run on into the narrow
    # swept blade; the underside terminates in a pair of little scroll hooks.
    out = Vector((sin(_A),-cos(_A),0))
    def nose(d, h):
        return point(1,0,h)+out*d
    for h, r, mat, length in ((.049,.136,_TILE,.12),(.178,.094,_DARK,.21),(.254,.073,_GLAZE,.30)):
        curve = [point(1,t,h) for t in reversed(steps)]
        curve.extend(nose(d,h+1.32*d+1.4*d*d) for d in (.06,length))
        path(mat,curve,[r]*len(steps)+[r*.85,r*.49],8)
    path(_WOOD,[point(1,t,-.167) for t in steps],.102,8)
    for s in (-1,1):
        path(_TILE,[nose(d,h)+Vector((s*.065,0,0)) for d,h in
             ((-.075,-.11),(.05,-.075),(.132,-.103),(.16,-.166),(.15,-.224))],
             [.043,.038,.028,.019,.004],5)


def _bay():
    # Turned stone plinth and exposed dark round post at the right jamb.
    d = 2.29
    w = d*tan(_A)
    p = (w,-d,0)
    ring('mistStone',p,[(.226,.49),(.227,.57),(.19,.61),(.205,.66),(.218,.76),
                        (.208,.827),(.156,.909),(.177,.929),(.177,.993),(0,.993)],16)
    ring(_WOOD,p,[(.144,.978),(.144,1.06),(.126,1.084),(.116,3.63),(.13,3.878)],16)
    for h, width, thick, mat in ((3.52,.162,.214,_WOOD),(3.663,.221,.084,_EDGE),
                                  (3.817,.24,.195,_DARK),(3.949,.273,.086,_WOOD)):
        box(mat,(0,-d,h),(2*w,width,thick))
    with group(None,(w,-d,3.7),_A):
        box(_EDGE,(0,0,.094),(.352,.355,.216))
        beam(_WOOD,(0,.18,.095),(0,-.805,.427),.186,.197)
        for sign in (-1,1):
            beam(_WOOD,(0,-.26,.227),(.385*sign,-.28,.391),.122,.138)
        box(_EDGE,(0,-.725,.54),(.229,.238,.194))
        box(_DARK,(0,-.725,.646),(.345,.282,.069))

    # Open clerestory: the fretwork reads against the sky between the roofs.
    d = 1.55
    w = d*tan(_A)
    box(_EDGE,(w,-d,5.46),(.171,.195,1.074),_A)
    for h, mat in ((5.077,_WOOD),(5.188,_EDGE),(5.741,_EDGE),(5.867,_WOOD)):
        box(mat,(0,-d,h),(2*w,.178,.114))
    for side in (-1,1):
        box(_WOOD,(side*.522,-d,5.46),(.043,.084,.468))
        box(_WOOD,(0,-d,5.46+side*.074),(1.05,.049,.032))
        for x in (-.26,.26):
            beam(_EDGE,(x-.233,-d,5.46+side*.228),(x+.233,-d,5.46-side*.228),.032,.033)
    box(_WOOD,(0,-d,5.46),(.038,.063,.467))
    beam(_WOOD,(w,-d,5.71),(w+.227,-d-.56,5.988),.14,.146)


def _bench():
    # Curved reclining rail (美人靠), splayed slats above a continuous seat.
    box(_WOOD,(0,-2.29,1.31),(1.894,.452,.097))
    box(_EDGE,(0,-2.29,1.37),(1.887,.473,.046))
    for x in (-.7,.7):
        box(_DARK,(x,-2.31,1.107),(.085,.323,.348))
    for h,d,w in ((1.448,2.415,1.754),(1.691,2.542,1.932),(1.843,2.556,2.09)):
        beam(_EDGE,(-w/2,-d,h),(w/2,-d,h),.061,.053)
    for i in range(-6,7):
        x = i*.128
        path(_WOOD,[(x,-2.407,1.383),(x,-2.46,1.56),(x,-2.526,1.67),
                    (x,-2.558,1.723),(x,-2.551,1.851)],.021,5)


def _pavilion():
    # Column drums emerge through a stepped granite octagon over deep water.
    for mat,r,z,h in ((_DAMP,2.47,-.82,.232),('#72736C',2.611,.221,.406),
                      (_STONE,2.69,.397,.512),('#86857B',2.614,.503,.844),
                      ('mistStone',2.69,.837,.96)):
        strip(mat, [[(r*sin(a)/cos(_A),-r*cos(a)/cos(_A),level)
                     for a in ((2*i+1)*_A for i in range(8))] for level in (z,h)],
              8,False,True)
    for i in range(8):
        with instance('XiyingBay',(0,0,0),i*pi/4) as create:
            if create:
                _bay()
                _wing(False)
                _wing(True)
        if i:
            with instance('XiyingSeat',(0,0,0),i*pi/4) as create:
                if create:
                    _bench()
    rod(_DARK,(0,0,5.846),(0,0,5.95),1.77,n=8)
    ring(_TILE,(0,0,7.55),[(0,0),(.307,.012),(.356,.157),(.353,.234),(.278,.299),
          (.231,.434),(.31,.483),(.283,.568),(.202,.627),(.186,.686),(.24,.841),
          (.262,1.124),(.226,1.19),(.117,1.232),(.06,1.28),(0,1.31)],24)
    for z,r in ((7.784,.353),(8.059,.309),(8.701,.245)):
        ring('#66665A',(0,0,z),[(r-.012,-.035),(r+.025,0),(r-.018,.026)],24)


def _approach():
    # u follows the bridge tangent; v is the perpendicular jetty. Its west
    # parapet starts in the 1.28 m opening left by Shuangtou's final rail.
    box(_DAMP,(.658,0,-.055),(1.325,2.51,.796))
    box(_STONE,(.66,0,.409),(1.32,2.54,.142))
    box(_DAMP,(0,3.278,-.021),(2.51,4.076,.69))
    profile = [(1.27,.48),(3.84,.48)]
    for i in range(4):
        h = .60+i*.12
        profile.extend(((3.84+i*.344,h),(3.84+(i+1)*.344,h)))
    _stairs(profile,1.28,.29)
    for s in (-1,1):
        x = s*1.16
        for v,h in ((1.39,.48),(3.606,.48),(5.076,.96)):
            box(_DAMP,(x,v,h+.123),(.233,.222,.663))
            box(_STONE,(x,v,h+.445),(.262,.243,.069))
        beam(_STONE,(x,1.396,.833),(x,3.618,.833),.183,.143)
        beam(_STONE,(x,3.618,.833),(x,5.087,1.318),.181,.153)
    beam(_STONE,(0,-1.154,.832),(1.325,-1.154,.832),.187,.143)

    # Shallow arched stone return from the flat bridge to the garden walk.
    # Miter the meeting edges in plan, leaving the walking surface continuous.
    turn = -.711
    bend = 1.32
    def section(d,side,z):
        x = bend+d*cos(turn)-side*sin(turn)
        y = d*sin(turn)+side*cos(turn)
        return (x,y,z)
    start = [(bend,s,0) for s in (-1.27,1.27)]
    end = [section(1.47,s,0) for s in (-1.27,1.27)]
    heights = [.48]+[.48+.14*i for i in range(1,9)]+[1.60]+[1.60-.133*i for i in range(1,6)]
    edges = [start,end]+[[section(d,s,0) for s in (-1.27,1.27)]
                        for d in (1.83,2.19,2.55,2.91,3.27,3.63,3.99,4.35,5.68,6.04,6.40,6.76,7.12,7.48)]
    def edge(i,h):
        return [(x,y,h) for x,y,_ in edges[i]]
    for i,h in enumerate(heights):
        a,b = edge(i,h),edge(i+1,h)
        mesh(_STONE,a+b,[(0,2,3,1)])
        if i and heights[i-1] != h:
            face = (0,1,3,2) if h < heights[i-1] else (0,2,3,1)
            mesh('#77786F',edge(i,heights[i-1])+a,[face])
        for j in (0,1):
            mesh(_DAMP,[a[j],b[j],edge(i,-.48)[j],edge(i+1,-.48)[j]],
                 [(0,1,3,2) if j else (0,2,3,1)])
    for s in (-1,1):
        rail = [(1.32,1.154*s,.833)]+[section(d,s*1.154,h+.353) for d,h in
                  ((1.47,.48),(2.91,1.04),(4.35,1.6),(5.68,1.6),(7.48,.935))]
        for x,y,z in rail:
            box(_STONE,(x,y,z-.146),(.246,.226,.511),turn)
        for a,b in zip(rail,rail[1:]):
            beam(_STONE,a,b,.184,.147)
    with group(None,section(7.48,0,0),turn):
        box(_DAMP,(9.49,0,.247),(19.01,2.73,1.128))
        box('#98978D',(9.48,0,.866),(18.96,2.69,.138))
        for i in range(1,28):
            box('#72756E',(i*.673,0,.935),(.012,2.68,.004))
        for s in (-1,1):
            for x in (.37,1.98,3.59):
                box(_DAMP,(x,s*1.24,1.113),(.224,.226,.439))
            box(_STONE,(1.917,s*1.24,1.296),(3.42,.163,.121))


def _stairs(profile,half,base):
    # Continuous tread/riser strip; no coincident end caps between courses.
    for (a,h),(b,k) in zip(profile,profile[1:]):
        mesh(_DAMP if a==b else _STONE,[(-half,a,h),(half,a,h),(half,b,k),(-half,b,k)],
             [(0,1,2,3)])
        if a != b:
            for s in (-half,half):
                mesh('#73756D',[(s,a,base),(s,b,base),(s,b,k),(s,a,h)],
                     [(0,1,2,3) if s>0 else (3,2,1,0)])


def _boulder(rng,pos,size):
    variant = rng.randrange(7)
    with instance(f'XiyingLime{variant}',pos,rng.random()*tau,size) as create:
        if not create:
            return
        u = Random(384+variant).uniform
        rim = [(cos(a)*u(.75,1.23),sin(a)*u(.56,.87))
               for a in (i*tau/9+u(-.16,.16) for i in range(9))]
        rows = []
        for scale,h,shift in ((.63,-.62,-.09),(1,-.18,0),(.96,.106,.08),
                              (.764,.419,.16),(.37,.537,.24)):
            rows.append([(x*scale+shift+u(-.08,.08),y*scale+u(-.067,.067),
                          h+.134*x+u(-.084,.084)) for x,y in rim])
        strip(_DAMP,rows[:3],9,False)
        strip(('#85867F','#9C9B90','#747771')[variant%3],rows[2:]+[[(.28,.04,.59)]],9,False)


def _bank():
    # The leftmost section butts onto the shore apron; the shallow pocket at
    # the foot of the garden bridge stays below the tread right up to land.
    contour = [(20,-342.43),(21,-342.15),(22.3,-341.56),(24.4,-341.56),(25.9,-339.7),
               (27.1,-337.2),(28.7,-335.1),(31.1,-334.4),(32.8,-335.1),(34,-334.9),
               (36,-333.4),(38.8,-331.3),(41.7,-328.7),(43,-328.4),(46,-324),
               (48,-319.2),(52,-316.8),(54.9,-317.1),(58.5,-315.6),(62,-311.8),
               (68,-310.4),(72,-306.2),(78,-307.1),(86,-305.8),(90,-305)]
    rows = []
    for x,y in contour:
        z = 1.03 if x==20 else .89
        rows.append([(x,-347,z),(x,y-1.07,z),(x,y,z-.146),
                     (x,y+.25,.301),(x,y+.41,-.024),(x,y+.77,-.79)])
    for j,mat in enumerate(('#686748','#53583C','#635C4E',_DAMP,'#41473F')):
        verts = [point for row in rows for point in row[j:j+2]]
        mesh(mat,verts,[(i,i+2,i+3,i+1) for i in range(0,len(verts)-2,2)])
    rng = Random(911)
    u = rng.uniform
    for (x,y),(xx,yy) in zip(contour,contour[1:]):
        length = ((xx-x)**2+(yy-y)**2)**.5
        t = .14
        while t<length:
            p,q = x+t*(xx-x)/length,y+t*(yy-y)/length
            if not (22.1<p<24.65 or 37.4<p<40.9):
                size = u(.48,1.04)
                _boulder(rng,(p,q+u(-.22,.29),u(.18,.45)),size)
                _boulder(rng,(p,q+u(.41,.82),u(-.12,.23)),size*u(.42,.91))
                if rng.random()<.42:
                    grass(p,q-1.34,.881,.29,7)
            t += u(.52,.96)
    with group(None,(23.35,-340.42,0)):
        profile = [(-1.14,.901)]
        for i in range(7):
            v = -.71+i*.367
            profile.extend(((v,.901-.151*i),(v,.901-.151*(i+1))))
        profile.append((1.89,-.156))
        _stairs(profile,.929,-.56)
        for s in (-1,1):
            beam(_DAMP,(s*.956,-.878,.965),(s*.956,1.88,-.108),.166,.242)
    # Dressed stone lakeside promenade, set back from the scalloped wet edge.
    for i in range(30):
        x = 20+i*1.134
        h = 1.03-.088*min(i/6,1)
        for j in range(4):
            box(rng.choice((_STONE,'#888A82','#96968B')),(x+.567,-346.55+j*.895,h-.085),
                (1.128,.888,.17))


def _sprig(rng,p,yaw,scale):
    # Each hanging switch is furnished with opposite rows of two-ranked
    # needles. The spaces between the pinnae show the sunset through them.
    kind = rng.randrange(4)
    with instance(f'XiyingSpray{kind}',p,yaw,scale) as create:
        if not create:
            return
        u = Random(818+kind).uniform
        verts,faces = [],[]
        def leaf(a,b,width):
            m = a.lerp(b,.46)
            j = len(verts)
            verts.extend((a,m+width,b,m-width))
            faces.append((j,j+1,j+2,j+3))
        stem = [Vector((.19*t,.067*sin(5*t),-.72*t*t-.23*t)) for t in (0,.22,.46,.73,1)]
        path('bark',stem,[.009,.007,.005,.003,.001],4)
        for i in range(12):
            idx = i//3
            a = stem[idx].lerp(stem[idx+1],(i%3+1)/3)
            s = 1 if i%2 else -1
            b = a+Vector((u(-.13,.16),s*u(.068,.192),u(-.316,-.168)))
            sideways = Vector((s*.69,.74,0))
            leaf(a,b,sideways*.004)
            for j in range(12):
                t = j/12
                start = a.lerp(b,t)
                for sign in (-1,1):
                    tip = start+sideways*sign*(.045-.028*t*t)+Vector((.008,.006,-.023))
                    leaf(start,tip,Vector((.001,.001,.0055)))
        mesh(('#414B2E','#313C2E','#4A5735','#485238')[kind],verts,faces,True)


def _cypress():
    # Water-side metasequoia. The low, lakeward scaffold carries the close
    # sprays; higher limbs grow back above the walk, leaving the view open.
    rng = Random(1821)
    u = rng.uniform
    base = Vector((29.31,-336.87,.874))
    bole = [(0,0,-.32),(0,0,.20),(-.076,.103,.59),(-.11,.16,1.71),
            (-.31,.26,3.91),(-.44,.26,5.49),(-.36,.37,7.03),(-.31,.39,9.45),
            (-.61,.58,11.64),(-.63,.63,13.41)]
    trunk = [base+Vector(p) for p in bole]
    path('bark',trunk,[.77,.57,.49,.393,.332,.279,.212,.163,.094,.028],15)
    for i in range(15):
        a = i*tau/15+u(-.11,.11)
        v = Vector((cos(a),sin(a),0))
        w = Vector((-sin(a),cos(a),0))
        def root(r,h,j=0):
            return base+v*r+Vector((0,0,h))+w*j
        path('#493E33' if i%3 else '#594A3E',
             [root(.315,u(.77,1.74)),root(.452,.41),root(.685,.115),
              root(.94,.044,u(-.2,.2)),root(u(1.12,1.49),-.18,u(-.28,.28))],
             [.068,.152,.136,.075,.012],7)
    # Broken outline and pools of shade between the root buttresses.
    ring('#403E2C',base,[(1.09,.004),(.851,.046),(.533,.079)],19)
    for i in range(24):
        t = i/6
        j = int(t)+5
        p = trunk[j].lerp(trunk[j+1],t%1)
        a = i*2.39996+.29
        length = u(2.22,3.32)*(1-.64*i/24)
        v = Vector((cos(a),sin(a),0))*length
        q = p+v*.49+Vector((0,0,u(.11,.49)))
        r = p+v+Vector((0,0,u(.33,1.19)))
        path('bark',[p,q,r],[.101,.059,.012],6)
        for side in (-1,1):
            end = r+Vector((-.193*v.y*side,.193*v.x*side,u(-.22,.24)))
            path('bark',[q,end],[.036,.007],5)
            crown('leafDark' if i%3 else 'leaf',end,.97,.74,a,.54)
            _sprig(rng,end,a,u(.62,1.19))
    arm = [trunk[4],Vector((28.09,-336.04,5.61)),Vector((27.38,-335.46,6.19)),
           Vector((26.24,-334.74,6.38)),Vector((25.48,-334.32,6.66)),Vector((24.72,-333.88,6.59))]
    path('bark',arm,[.181,.154,.115,.081,.049,.011],9)
    for j in range(2,6):
        for k in range(4):
            p = arm[j-1].lerp(arm[j],.36+k*.21)
            tip = p+Vector((u(-.42,.07),u(.24,1.21),u(-.22,.32)))
            q = p.lerp(tip,.61)+Vector((-.07,0,.13))
            path('bark',[p,q,tip],[.038,.026,.006],5)
            for i in range(5):
                a = q.lerp(tip,i*.25)
                b = a+Vector((u(-.225,.207),u(-.17,.24),u(-.262,.13)))
                rod('bark',a,b,.009,.004,4)
                _sprig(rng,b,u(0,tau),u(.76,1.46) if j<5 else u(.55,.98))


def _woodland():
    rng = Random(9373)
    u = rng.uniform
    _cypress()
    for x,y,s in ((33.7,-338.51,.96),(36.64,-341.71,1.29),(44.4,-329.73,1.22),
                  (46.1,-325.61,.93),(48.44,-327.67,1.53),(51.1,-323.7,1.64)):
        tree(x,y,.86,'pine',s)
    for i in range(8):
        for j in range(5+(i+1)//3):
            x = 51.7+i*4.94+u(-1.14,1.14)
            y = -342+j*4.55+u(-.96,.96)
            if x<54 and y>-327 or x<55 and y<-339:
                continue
            tree(x,y,.865,'pine',u(.78,2.56))
    for x,y,s in ((27.8,-337.7,.49),(31.18,-336.1,1.08),(32.2,-337.1,.94),
                  (35.3,-336,1.48),(38,-337.4,1.36),(43,-330.6,.86),(47,-324,1.42)):
        grass(x,y,.89,.71*s,24)
        for i in range(7):
            a = i*2.39996
            p = (x+cos(a)*s*.43,y+sin(a)*s*.43,.91+s*u(.22,.51))
            crown('leafDark' if i%2 else 'leaf',p,.65*s,.54*s,a,.86)
    # Garden stone with broken ledges beside the landward bridge end.
    for z,s,dx in ((1.19,.75,0),(1.68,.67,.16),(2.17,.523,.09),(2.53,.405,.21)):
        _boulder(rng,(42.4+dx,-332.58,z),s)


def build():
    _bank()
    _woodland()
    with group(None,_JOINT,_YAW):
        _approach()
        with group(None,(0,7.88,0)):
            _pavilion()
