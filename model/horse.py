"""Su Causeway's bay. All measurements in the facing -Y actor frame."""
from math import cos, exp, hypot, pi, sin, tau
from random import Random

from geo import ball, group, mapped_mesh, mesh, path, strip


_HIDE = 'plate:horse_bay'
_LEATHER = '#402620'
# Atlas boxes in pixels, measured from the top left, and longitudinal spans.
_HEAD = (0,0,512,512,1.3,1.95)
_NECK = (512,0,512,512,1,1.95)
_BARREL = (0,512,512,512,-.9,.8)
_UPPER = (512,512,256,512,-.57,.35)
_CANNON = (768,512,128,512,-.56,.1)
_SOCK = (896,512,128,512,-.56,.1)


def _skin(atlas,sections,n,shape):
    # A single welded circumference; only the UVs split at the dorsal seam.
    x,y,w,h,low,high=atlas
    verts=[]
    polys=[]
    uv=[]
    u=[(x+7.5+(w-15)*i/n)/1024 for i in range(n+1)]
    for j,row in enumerate(sections):
        v=1-(y+7.5+(h-15)*(high-row[0])/(high-low))/1024
        for i in range(n):
            verts.append(shape(*row,tau*i/n-pi))
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                polys.append((a,b,b+n,a+n))
                uv.extend(((u[i],prev),(u[i+1],prev),(u[i+1],v),(u[i],v)))
        prev=v
    for ids,end in ((tuple(reversed(range(n))),sections[0]),(tuple(range(len(verts)-n,len(verts))),sections[-1])):
        polys.append(ids)
        v=1-(y+7.5+(h-15)*(high-end[0])/(high-low))/1024
        uv.extend((u[i%n],v) for i in ids)
    mapped_mesh(_HIDE,verts,polys,uv)


def _fall(d,width):
    return exp(-(d/width)**2)


def _barrel(d,z,w,h,a):
    # Undercut flank, flat rib wall and the paired pectorals at the sternum.
    b=abs(a)
    chest=_fall(d-.66,.168)
    bulge=1+.09*cos(a)+.055*_fall(b-1.13,.43)
    bulge+=.14*chest*_fall(b-1.26,.43)-.10*_fall(d+.27,.12)*_fall(b-1.34,.42)
    y=-d+chest*(.027*_fall(b-1.57,.32)-.026*_fall(b-1.02,.26))
    return w*sin(a)*bulge,y,z-h*cos(a)


def _saddle(sections):
    rows=[]
    for d,z,w,h in sections:
        edge=.28-.17*(abs(d)/.45)**4
        row=[]
        for i in range(33):
            a=pi+(.5-i/32)*(pi+2*edge)
            x,y,height=_barrel(d,z,w,h,a)
            row.append((x+.023*sin(a),y,height-.025*cos(a)))
        rows.append(row)
    faces=[(i,i+33,i+34,i+1) for i in range(33*(len(rows)-1)) if i%33!=32]
    mesh('damask:#772f29',[p for row in rows for p in row],faces,True)
    for edge in (rows[0],rows[-1],[r[0] for r in rows],[r[-1] for r in rows]):
        path('#ca9959',edge,.010,7)
    for i in (2,-3): path('indigo',[r[i] for r in rows],.012,7)
    path(_LEATHER,[(.325*sin(a),-.222,1.122-.401*cos(a)) for a in (tau*i/44 for i in range(-17,18))],.029,9)
    # A low dished tree with upright flared bows, bound in brass.
    ball(_LEATHER,(0,.01,1.511),(.24,.308,.068),26,10)
    for sign in (-1,1):
        rows=[]
        for z,w,l,offset in ((1.433,.216,.044,.221),(1.526,.221,.049,.245),
                             (1.604,.181,.037,.262),(1.657,.124,.026,.285),(1.68,.062,.02,.301)):
            rows.append([(w*cos(a),sign*offset+l*sin(a),z) for a in (tau*i/24 for i in range(24))])
        strip('lacquer',rows,24,caps=True)
        path('bronze',[(.199*t,sign*(.301-.052*t*t),1.68-.122*t*t) for t in (i/10 for i in range(-10,11))],.01,7)
        # Breast strap crosses the point of each shoulder, below the neck.
        path(_LEATHER,[(sign*.245,-.19,1.389),(sign*.299,-.36,1.309),
                        (sign*.307,-.537,1.221),(sign*.247,-.708,1.14),
                        (sign*.152,-.797,1.099),(0,-.828,1.072)],.02,8)
        for x,y,z in ((.31,-.548,1.22),(.254,-.715,1.14),(.155,-.811,1.098)):
            ball('bronze',(sign*x,y,z),(.026,.024,.026),10,7)
    ball('bronze',(0,-.844,1.071),(.047,.016,.047),18,9)
    ball('jade',(0,-.858,1.071),(.023,.008,.023),14,7)


def _neck(z,y,w,h,a):
    b=abs(a)
    scale=1+.14*cos(a)-.102*_fall(b-.94,.179)+.075*_fall(b-1.58,.23)
    return w*sin(a)*scale,y-h*cos(a),z


def _skull(z,y,w,h,a):
    b=abs(a)
    # Maxillary crest and the broad masseter run behind the hollow of the eye.
    cheek=.021*_fall(b-1.86,.54)*_fall(z-1.687,.094)
    cheek+=.012*_fall(b-1.12-(z-1.68)*1.8,.2)*_fall(z-1.67,.086)
    bridge=.008*_fall(b,.29)*_fall(z-1.65,.135)
    orbit=.014*_fall(b-1.04,.38)*(_fall(z-1.806,.019)-.6*_fall(z-1.776,.02))
    # The flared alar rim encloses a recessed, oblique nostril, not a dark bead.
    r=hypot((b-.82-3*(z-1.42))/.25,(z-1.42)/.031)
    flare=.011*_fall(r-1.16,.29)-.023*_fall(r,.78)
    lip=-.006*_fall(z-1.354-.017*b*b,.005)*_fall(b,1.42)
    d=cheek+orbit+flare+lip+bridge
    return (w+d)*sin(a),y-(h+d)*cos(a),z


def _head():
    sections=[(1.302,-1.333,.029,.032),(1.312,-1.342,.055,.064),
              (1.328,-1.354,.074,.092),(1.346,-1.36,.084,.104),
              (1.354,-1.36,.085,.107),(1.362,-1.358,.088,.115),
              (1.374,-1.353,.093,.119),(1.386,-1.346,.098,.119),
              (1.397,-1.34,.101,.118),(1.407,-1.334,.102,.117),
              (1.417,-1.328,.102,.116),(1.427,-1.322,.101,.114),
              (1.437,-1.316,.099,.113),(1.447,-1.31,.096,.112),
              (1.458,-1.304,.092,.111),(1.472,-1.296,.087,.109),
              (1.495,-1.281,.081,.108),(1.526,-1.262,.079,.113),
              (1.569,-1.227,.081,.127),(1.609,-1.18,.088,.156),
              (1.645,-1.135,.096,.18),(1.682,-1.105,.107,.192),
              (1.718,-1.089,.118,.188),(1.751,-1.079,.128,.179),
              (1.774,-1.074,.135,.17),(1.79,-1.07,.134,.164),
              (1.806,-1.068,.129,.16),(1.828,-1.062,.119,.153),
              (1.856,-1.053,.11,.138),(1.892,-1.039,.1,.117),
              (1.922,-1.027,.077,.084),(1.937,-1.02,.047,.045),
              (1.943,-1.02,.016,.015)]
    _skin(_HEAD,sections,72,_skull)
    for s in (-1,1):
        # Set the eye outside the orbit, between two tapered lids.
        ball('#160f0b',(s*.112,-1.17,1.778),(.017,.032,.019),18,10)
        ball('#dfd7c8',(s*.12,-1.191,1.785),(.003,.003,.003),8,5)
        for sign in (-1,1):
            path('hair',[(s*.094,-1.203,1.771),(s*.112,-1.188,1.775+sign*.016),
                         (s*.13,-1.163,1.78+sign*.018),(s*.133,-1.137,1.784)],
                         [.002,.005,.005,.0015],7)
        path('#271816',[(0,-1.466,1.354),(s*.044,-1.452,1.357),
                         (s*.077,-1.411,1.364),(s*.093,-1.35,1.39),
                         (s*.089,-1.289,1.414)],[.003,.003,.004,.004,.002],6)
        # Forward-cupped ears, dark at their tips and along the inner cartilage.
        ear=[]
        for z,x,y,w,d in ((1.87,.063,-1.025,.036,.035),(1.937,.072,-1.036,.043,.042),
                          (1.986,.082,-1.041,.041,.036),(2.026,.097,-1.05,.03,.023),
                          (2.068,.108,-1.06,.011,.012),(2.08,.109,-1.062,.002,.002)):
            ear.append([(s*x+w*sin(a),y-d*cos(a)+d*.9*_fall(a,.71),z) for a in (tau*i/20-pi for i in range(20))])
        strip('#57301e',ear,20,caps=True)
        path('hair',[(s*.069,-1.047,1.934),(s*.082,-1.055,1.994),
                     (s*.099,-1.064,2.032),(s*.109,-1.065,2.078)],[.013,.019,.012,.002],8)
        path(_LEATHER,[(s*.097,-1.019,1.92),(s*.132,-1.086,1.825),
                       (s*.142,-1.109,1.723),(s*.114,-1.18,1.625),
                       (s*.086,-1.263,1.526),(s*.096,-1.301,1.407)],.011,8)
        path(_LEATHER,[(s*.085,-1.246,1.505),(s*.081,-1.319,1.518),
                       (s*.052,-1.364,1.533),(0,-1.385,1.539)],.014,8)
        path('lacquer',[(s*.13,-1.086,1.825),(s*.103,-1.156,1.836),
                        (s*.059,-1.2,1.844),(0,-1.21,1.846)],.012,8)
        for x,y,z in ((.133,-1.093,1.824),(.086,-1.269,1.514)):
            ball('bronze',(s*x,y,z),(.013,.023,.023),12,7)
        links=[]
        for i in range(18):
            a=tau*i/18
            links.append([(s*.1-.006*sin(b),-1.3+(.033+.006*cos(b))*cos(a),
                           1.407+(.033+.006*cos(b))*sin(a)) for b in (tau*j/7 for j in range(7))])
        strip('bronze',links+[links[0]],7)
        path(_LEATHER,[(s*.1,-1.267,1.407),(s*.181,-1.065,1.398),
                       (s*.228,-.914,1.426),(s*.249,-.735,1.485),
                       (s*.218,-.568,1.583),(s*.125,-.378,1.766),(s*.109,-.344,1.792)],.008,7)


def _mane(rng):
    for i in range(50):
        t=(i+.5)/50
        z=1.5+.46*sin(t*1.49)
        y=-.346-.69*t
        w=.161-.044*t
        drop=rng.uniform(.16,.266)
        path('hair' if i%4 else '#35231d',[(0,y-.046,z-.066),(.012,y,z+.006),
             (.068,y+.019,z-.025),(w*.87,y+.037,z-.106),
             (w+.031,y+.055,z-drop*.82),(w+.019,y+.082,z-drop)],
             [.013,.024,.021,.018,.01,.001],6)
    for i in range(17):
        x=(i-8)*.006
        path('hair' if i%3 else '#30221d',[(x,-1.008,1.921),(x,-1.087,1.963),
             (x-.009,-1.159,1.922),(x-.013,-1.208,1.867),
             (x-.044,-1.241,rng.uniform(1.78,1.85))],[.011,.014,.012,.008,.001],6)


def _leg(z,y,w,d,a):
    # A flattish cannon with separate flexor and extensor ridges.
    tendon=1-.16*_fall(abs(a)-1.98,.23)*_fall(z+.232,.176)
    return w*sin(a)*tendon,y-d*cos(a),z


def _legs(actor):
    for s in (-1,1):
        for fore in (False,True):
            label=('F' if fore else 'B')+('R' if s>0 else 'L')
            x,y=s*.169,(-.483 if fore else .538)
            with group(actor+'_thigh'+label,(x,y,1.05)):
                knee=[(-.554,0,.022,.026),(-.531,.002,.044,.051),(-.502,.002,.052,.063),
                      (-.469,.009,.051,.061),(-.433,.013,.044,.056)]
                if fore:
                    limb=[(-.38,.022,.05,.064),(-.317,.037,.061,.08),(-.244,.057,.08,.101),
                          (-.176,.059,.087,.123),(-.119,.038,.097,.131),(-.052,-.006,.119,.161),
                          (.036,-.036,.134,.183),(.11,-.033,.127,.176),(.209,.012,.089,.132),(.28,.04,.045,.057)]
                else:
                    limb=[(-.378,.006,.054,.073),(-.318,-.017,.071,.104),(-.254,-.064,.088,.13),
                          (-.184,-.073,.111,.171),(-.081,-.034,.135,.213),(.023,.002,.149,.243),
                          (.127,.029,.151,.242),(.228,.037,.126,.208),(.301,.031,.085,.144),(.344,.023,.029,.064)]
                _skin(_UPPER,knee+limb,24,_leg)
            with group(actor+'_shin'+label,(x,y,.566)):
                sock=(s<0)==fore
                _skin(_SOCK if sock else _CANNON,
                      [(-.548,-.014,.029,.033),(-.505,-.01,.043,.048),(-.473,-.002,.041,.044),
                       (-.438,.016,.037,.043),(-.404,.03,.045,.058),(-.378,.03,.049,.063),
                       (-.353,.023,.045,.054),(-.307,.014,.033,.042),(-.215,.008,.029,.038),
                       (-.116,.005,.031,.043),(-.061,.004,.039,.054),(-.019,.008,.049,.062),
                       (.012,.011,.054,.066 if fore else .084),(.046,.007,.043,.05),(.07,0,.024,.031)],20,_leg)
            with group(actor+'_foot'+label,(x,y,.082)):
                hoof=[]
                for z,w,d,offset in ((-.08,.06,.079,-.019),(-.069,.063,.08,-.019),
                                     (-.021,.057,.068,-.009),(.013,.051,.055,.001),(.03,.044,.05,.004)):
                    hoof.append([(w*sin(a),offset-d*cos(a),z) for a in (tau*i/22 for i in range(22))])
                strip('#706052' if sock else '#342f2b',hoof,22,caps=True)


def mount(actor,part):
    rng=Random(21)
    # Longitudinal sections from dock to brisket: -Y, centre Z, width, depth.
    sections=[(-.895,1.157,.027,.072),(-.872,1.171,.105,.178),(-.816,1.169,.183,.254),
              (-.729,1.165,.243,.307),(-.622,1.147,.289,.352),(-.523,1.144,.291,.355),
              (-.426,1.138,.283,.34),(-.33,1.127,.271,.326),(-.235,1.12,.268,.32),
              (-.124,1.109,.279,.33),(0,1.103,.295,.343),(.108,1.111,.304,.359),
              (.216,1.12,.303,.378),(.316,1.141,.294,.391),(.411,1.164,.272,.394),
              (.51,1.17,.253,.389),(.621,1.16,.237,.343),(.707,1.131,.197,.265),
              (.773,1.122,.135,.199),(.808,1.131,.067,.122),(.817,1.148,.027,.053)]
    with part(actor,'body',(0,0,1.05)):
        _skin(_BARREL,sections,40,_barrel)
        _saddle(sections[6:14])
    with part(actor,'neck',(0,-.504,1.33)):
        _skin(_NECK,[(1.056,-.58,.084,.091),(1.131,-.601,.146,.174),(1.206,-.607,.186,.228),
                    (1.285,-.615,.21,.261),(1.362,-.631,.207,.282),(1.439,-.66,.181,.295),
                    (1.523,-.701,.158,.288),(1.607,-.744,.142,.268),(1.683,-.792,.128,.239),
                    (1.75,-.837,.115,.206),(1.809,-.881,.103,.177),(1.859,-.931,.094,.148),
                    (1.902,-.984,.083,.117),(1.933,-1.022,.056,.074)],40,_neck)
        _head()
        _mane(rng)
    with part(actor,'tail',(0,.772,1.414)):
        for i in range(38):
            x=rng.uniform(-.076,.076)
            y=rng.uniform(-.036,.036)
            path('hair' if i%4 else '#34241f',[(x*.36,.745,1.377),(x,.862+y,1.343),
                 (x,.938+y,1.221),(x*1.18,.963+y,1.014),(x*1.33,.973+y,.817),
                 (x*1.4+.044,.987+y,.548),(x*1.66+.078,1.027+y,rng.uniform(.163,.414))],
                 [.014,.021,.021,.019,.017,.011,.001],6)
    _legs(actor)
