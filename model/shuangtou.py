"""双投桥 — low granite causeway, stepped hump and lake-side encounter."""
from cmath import phase, rect
from math import ceil

from geo import box, group, instance, strip
from life import person


# Plan points are complex east/screen-right and lakeward coordinates. At a bend
# the lateral vector reaches the mitre of both banks, not a unit-length normal.
_WEST = complex(-37.36, -321.66)
_EAST = complex(-4.44, -317.33)
_AXIS = (_EAST - _WEST) / abs(_EAST - _WEST)
_CENTRE = _WEST + _AXIS * ((-20 - _WEST.real) / _AXIS.real)
_HALF = 5.34
_DECK = .48
_CREST = 1.73
_HALF_WIDTH = 1.27
_RAIL = 1.146


def _point(frame, y, z):
    p, lateral = frame
    v = p + lateral * y
    return v.real, v.imag, z


def _between(a, b, t):
    return a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t


def _frames(points):
    tangents = [(b-a)/abs(b-a) for a,b in zip(points, points[1:])]
    yield points[0], 1j*tangents[0]
    for p, a, b in zip(points[1:], tangents, tangents[1:]):
        bisector = (a+b)/2
        yield p, 1j/bisector.conjugate()
    yield points[-1], 1j*tangents[-1]


def _flag(a, b, za, zb, north=1.082):
    # One transverse granite slab. Break both nosings; a narrow recessed bed
    # remains visible between successive stones, even on the steepest steps.
    d = abs(b[0]-a[0])
    l, r = .004/d, 1-.004/d
    edge = .009/d
    profile = ((l,-.205),(l,-.010),(l+edge,0),(r-edge,0),(r,-.010),(r,-.205))
    rows = [[_point(_between(a,b,t), side, za+(zb-za)*t+h) for t,h in profile]
            for side in (-1.082,north)]
    strip('stone', rows, len(profile), smooth=False, caps=True)


def _masonry(sections):
    # One uninterrupted soffit, with a deeper segmental ring over open water.
    # Keep both side fascias continuous through the mitres of the flat spans.
    body = []
    for f,z,depth in sections:
        body.append([_point(f,y,z+h) for y,h in (
            (-1.213,-depth),(1.213,-depth),(1.243,-depth+.03),
            (1.243,-.115),(-1.243,-.115),(-1.243,-depth+.03))])
    strip('wetStone',body,6,smooth=False,caps=True)
    for side in (-1,1):
        band = []
        for f,z,depth in sections:
            # The north curb opens for the last 1.28 m at Xiying Pavilion.
            p = f[0]
            if side == 1 and p == _END:
                break
            y = side*_RAIL
            bottom = -.30 - (depth-.345)*.32
            band.append([_point(f,y+w,z+h) for w,h in (
                (-.124,bottom),(.124,bottom),(.124,.007),(.110,.021),
                (-.110,.021),(-.124,.007))])
        strip('darkStone',band,6,smooth=False,caps=True)


def _handrail(sections, side):
    rows = []
    for f,z,_ in sections:
        y = side*_RAIL
        rows.append([_point(f,y+w,z+h) for w,h in (
            (-.088,.390),(.088,.390),(.103,.405),(.103,.533),
            (.086,.550),(-.086,.550),(-.103,.533),(-.103,.405))])
    strip('darkStone',rows,8,smooth=False,caps=True)


def _post(f,z,side,small=False):
    yaw = phase(-1j*f[1])
    with instance('ShuangtouSeat' if small else 'ShuangtouPierPost',
                  _point(f,side*_RAIL,z), yaw) as make:
        if not make:
            return
        if small:
            box('darkStone',(0,0,.194),(.198,.174,.444))
        else:
            # Slightly wider square terminal, with a dressed arris at the top.
            rows = [[(x*r,y*r,h) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
                    for r,h in ((.146,-.084),(.146,.668),(.134,.680))]
            strip('darkStone',rows,4,smooth=False,caps=True)


def _pier(f,z):
    with instance('ShuangtouBent',_point(f,0,z),phase(-1j*f[1])) as make:
        if make:
            box('wetStone',(0,0,-.428),(.468,2.413,.204))
            for y in (-.89,.89):
                box('wetStone',(0,y,-1.116),(.328,.408,1.244))


_END = complex(29.29,-324.35)
_EXIT = rect(1,phase(_END-complex(21.31,-323.44)))
_BRANCH = _END - 1.28*_EXIT


def _approach(points, west):
    frames = list(_frames(points))
    sections = []
    for index,(a,b) in enumerate(zip(frames,frames[1:])):
        length = abs(b[0]-a[0])
        bays = max(1,round(length/3.52))
        # A 1:20 incline up to the western bank, otherwise almost at water level.
        za = 1.03 if west and index == 0 else _DECK
        branch = b[0] == _END
        for i in range(bays):
            f = _between(a,b,i/bays) if i else a
            z = za+(_DECK-za)*i/bays
            sections.append((f,z,.345))
            _pier(f,z)
            for s in (-1,1):
                # Inset the terminal posts so their full width stays inside
                # the footprint, clear of the turn to the pavilion.
                post = (f[0]-.15*_EXIT,f[1]) if branch and s == 1 else f
                _post(post,z,s)
                if length/bays > 2.8:
                    _post(_between(a,b,(i+.5)/bays),za+(_DECK-za)*(i+.5)/bays,s,True)
        count = ceil(length/.73)
        for i in range(count):
            u,v = i/count,(i+1)/count
            _flag(_between(a,b,u),_between(a,b,v),za+(_DECK-za)*u,
                  za+(_DECK-za)*v,_HALF_WIDTH if branch else 1.082)
    end = frames[-1]
    sections.append((end,_DECK,.345))
    if west:
        _pier(end,_DECK)
        for s in (-1,1):
            _post(end,_DECK,s)
    else:
        _pier((_END-.25*_EXIT,end[1]),_DECK)
        _post((_END-.15*_EXIT,end[1]),_DECK,-1)
    return sections


def _arch():
    # Eleven fine steps each way; shorter rises at the transitions. The rail
    # and the intrados interpolate tread centres rather than following nosings.
    edges = [1.24+.36*i for i in range(11)] + [_HALF]
    levels = [_CREST]
    for rise in (.071,.093,.108,.128,.138,.146,.142,.138,.120,.098,.068):
        levels.append(levels[-1]-rise)

    def frame(x):
        return _CENTRE+_AXIS*x, 1j*_AXIS

    for i in range(-2,2):
        _flag(frame(.62*i),frame(.62*(i+1)),_CREST,_CREST)
    for i,(l,r) in enumerate(zip(edges,edges[1:])):
        z = levels[i+1]
        _flag(frame(l),frame(r),z,z)
        _flag(frame(-r),frame(-l),z,z)

    knots = [(0,_CREST),(.91,_CREST)]
    knots.extend(((l+r)/2,z) for l,r,z in zip(edges,edges[1:],levels[1:]))
    knots.append((_HALF,_DECK))
    slopes = [0] + [(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(knots,knots[2:])] + [0]
    samples = []
    for i,((l,lo),(r,hi)) in enumerate(zip(knots,knots[1:])):
        for t in (0,.25,.5,.75):
            x = l+(r-l)*t
            z = lo+(hi-lo)*t*t*(3-2*t)+(r-l)*t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1])
            # Roll down the soffit into the two springings, leaving a single
            # clear, shallow arch for its reflected ellipse on the lake.
            depth = .47+.34*(x/_HALF)**4
            samples.append((x,z,depth))
            if i == 3 and t == 0:
                for s in (-1,1):
                    _post(frame(-x),z,s)
                    _post(frame(x),z,s)
    return [(frame(-x),z,d) for x,z,d in reversed(samples[1:])] + [
        (frame(x),z,d) for x,z,d in samples]


def build():
    west = _approach([complex(-61.6,-343.5),complex(-61.6,-332.5),
                      complex(-61.66,-312.7),complex(-59.47,-311),
                      complex(-45.22,-317.3),complex(-42.83,-319.4),
                      _WEST,_CENTRE-_HALF*_AXIS],True)
    east = _approach([_CENTRE+_HALF*_AXIS,_EAST,complex(6.8,-327.74),
                      complex(10.93,-325.97),complex(13.59,-323.53),
                      complex(21.31,-323.44),_BRANCH,_END],False)
    # The ends of the arch spring from submerged imposts. Return to the
    # thinner flat-span soffit just outside each supporting bent.
    for run,sign,index in ((west,-1,-1),(east,1,0)):
        f,z,_ = run[index]
        run[index] = (f,z,.81)
        run.insert(-1 if sign < 0 else 1, ((f[0]+sign*.56*_AXIS,f[1]),z,.345))
    sections = west + _arch() + east
    _masonry(sections)
    _handrail(sections,-1)
    _handrail(sections[:-1],1)

    with group(None,(_CENTRE.real,_CENTRE.imag,0),phase(_AXIS)):
        # Leave a hand's breadth between her reaching fingers and the
        # handle at full extension. Neither heel crosses the near handrail.
        person(-.54,.43,_CREST,'bai',1.19)
        person(.54,.53,_CREST,'xu',-1.33)
        person(-8.15,.15,_DECK,'scholar',1.89)
        person(14.14,.25,_DECK,'guest',-2.07)
        person(15.14,-.14,_DECK,'scholar',-1.37)
