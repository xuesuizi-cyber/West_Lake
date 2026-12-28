"""Spring layers of Su Di, above and below the paired peach and willow rows."""
from math import cos, pi, sin, tau
from random import Random

from flora import _along, _blade, _offset, _spray
from geo import beam, box, crown, instance, path


def _standard(rng, plane):
    # The lake-side camphors in reference 24 fork low, with a heavy lateral
    # leader seeking the light over the water. Planes keep a higher, pale bole.
    u = rng.uniform
    wood = '#938773' if plane else 'bark'
    shade, middle, flush = (('leaf', '#799547', '#aec365') if plane else
                            ('leafDark', '#446937', '#80984c'))
    lean = u(.18, .57) if plane else u(.68, 1.27)
    height = u(4.1, 5.1) if plane else u(2.63, 3.34)
    base = (0, 0, -.33)
    bole = [base, (.06, .03, .46), (.18, -.08, height*.53), (lean*.47, .14, height),
            (lean, -.08, height+1.25), (lean-.32, .28, height+2.51),
            (lean-.75, .49, height+4.17)]
    path(wood, bole, [.82, .57, .47, .41, .33, .25, .15], 11)
    for i in range(6):
        a = i*tau/6+u(-.33, .33)
        path(wood, [bole[2], _offset(base, a, .53, .73), _offset(base, a+.19, u(1, 1.75), .17)],
             [.17, .25, .054], 6)
    for i in range(11):
        a = 2.4*i+u(-.2, .2)
        rank = i//3
        root = bole[3+rank]
        # Crooks, then a widening fan of finer secondary limbs. Upper tiers
        # turn upwards, leaving irregular windows through the lower skirt.
        span = u(4.45, 5.79)-rank*.79
        rise = u(1.94, 3.01)+.45*rank
        if i == 0 and not plane:
            span, rise = 6.63, .93
        elbow = _offset(root, a, .36*span, rise*.53)
        bend = _offset(elbow, a+u(-.64, .64), span*.34, rise*.08)
        end = _offset(bend, a, span*.3, rise*.39)
        path(wood, [root, elbow, bend, end], [.25-.034*rank, .153, .106, .056], 7)
        crown(shade, bend, 1.84, 1.24, a, .98)
        for j, origin in enumerate((elbow, bend, end, end)):
            b = a+(-1 if j%2 else 1)*u(.38, 1.34)
            joint = _offset(origin, b, u(.48, 1.13), u(.43, .96))
            tip = _offset(joint, b+.38, u(.35, .96), u(.25, 1.09))
            path(wood, [origin, joint, tip], [.081, .052, .016], 5)
            crown(shade if j < 2 else middle, joint, 1.72, 1.37, b, .82)
            crown(middle, tip, u(1.34, 1.94), 1.21, b+.7, 1.32)
            for k in range(4):
                angle = b+1.72*k
                twig = _offset(tip, angle, u(.73, 1.86), u(-.27, 1.49))
                color = flush if twig[2] > tip[2]+.57 else middle
                _spray(color, tip, twig, angle+pi/2, u(.58, 1.05), u(-.68, .68))
                _blade(color, twig, _offset(twig, angle, .21, u(-.07, .12)), angle, .079, .044)


def _thicket(rng, shore):
    # Multiple stools in one patch; cool silver reverses on water-side leaves.
    u = rng.uniform
    dark, light = ('#41675a', '#889d73') if shore else ('leafDark', '#648347')
    for i in range(6):
        a = i*2.4
        foot = _offset((0, 0, -.14), a, u(.11, .78))
        mid = _offset(foot, a, u(.09, .26), u(.25, .48))
        end = _offset(mid, a+.41, .29, u(.18, .68))
        path('bark', (foot, mid, end), [.035, .019, .005], 4)
        crown(dark, mid, .77, .46, a, .97)
        crown(light if i%3 == 0 else dark, end, .71, .49, a+.7, 1.09)
        for j in range(5):
            b = a+1.37*j
            tip = _offset(end, b, u(.34, .79), u(-.14, .38))
            _spray(light if j%2 else dark, end, tip, b+pi/2, .31, u(-.6, .6))
            _blade(light, tip, _offset(tip, b, .145, .074), b, .036, .029)


def _verge(rng):
    # Ribbons of lilyturf break at the edges of the foot-worn grass.
    u = rng.uniform
    for i in range(9):
        foot = (u(-.23, .23), u(-1.32, 1.32), -.043)
        for j in range(10):
            a = 2.4*j
            length = u(.19, .53)
            _blade('grassDark' if j%3 else 'grassLight', foot,
                   _offset(foot, a, length*.61, length*.59), a, .018, length*.42)


def _seat():
    # A low timber plank carried on paired stone trestles, facing the lake.
    for y in (-.73, .73):
        box('darkStone', (0, y, .03), (.57, .28, .23))
        box('stone', (0, y, .25), (.39, .21, .28))
        box('darkStone', (0, y, .37), (.55, .25, .09))
    for x in (-.123, .123):
        beam('wood', (x, -1.12, .448), (x, 1.12, .448), .238, .076)


def plant(rng, start, stop, frame, relief, samples):
    # The openings on the west bank continue all the way across the verge.
    # Keep the mouth of the fork visible on the westward camera turn, and
    # leave the measured portico and the path up to its first step intact.
    def clear(side, s):
        return (s > 175 and start+4 < s < stop-4 and
                not (side < 0 and 2020 < s < 2056) and
                not (side > 0 and abs(s-2210.255) < 11))

    u = rng.uniform
    for side in (-1, 1):
        yaw = pi if side < 0 else 0
        seats = []
        s = max(175, start)+u(5, 14)
        while s < stop-6:
            if clear(side, s):
                cx, cy, a = frame(s)
                widening, rise = relief(s)
                # Concentrate old trees in runs as in the northern orthophoto;
                # offset the runs across the lane, with occasional open glades.
                plane = sin(.036*s+side*1.7)+u(-.72, .72) > .27
                offset = side*(u(7.6, 9.3) if plane else u(8.32, 10.97)+.5*widening)
                pos = (cx+offset*cos(a), cy+offset*sin(a), .32+rise)
                age = .13*sin(.071*s+side)+.095*cos(.033*s)
                size = u(.88, 1.2)+age
                key = ('SuDiPlane' if plane else 'SuDiCamphor')+str(rng.randrange(5))
                with instance(key, pos, a+yaw+u(-.81, .81), size) as create:
                    if create:
                        _standard(Random(key), plane)
                if rng.random() < .071:
                    seat = (pos[0]-2.21*sin(a), pos[1]+2.21*cos(a), .38+rise)
                    seats.append(s+2.21)
                    with instance('SuDiSeat', seat, a+yaw) as create:
                        if create:
                            _seat()
            s += u(7.16, 11.9) + (u(6, 17) if rng.random() < .16 else 0)

        # Follow the *built* bank cross sections including their wave and
        # vertical ripple, not a theoretical constant width at water level.
        for s, a, banks in samples:
            if not clear(side, s):
                continue
            shoulder, turf, lip = banks[side > 0][:3]
            pocket = sin(.21*s+side)+.56*cos(.47*s)
            if pocket > -.27 and rng.random() < .61:
                pos = _along(turf, lip, u(.13, .82))
                key = 'SuDiRiparian'+str(rng.randrange(4))
                with instance(key, pos, u(0, tau), u(.54, 1.38)) as create:
                    if create:
                        _thicket(Random(key), True)
            if (cos(.12*s-side) > -.37 and rng.random() < .31 and
                    all(abs(s-seat) > 3.4 for seat in seats)):
                pos = _along(shoulder, turf, u(.28, .52))
                key = 'SuDiUnderwood'+str(rng.randrange(4))
                with instance(key, pos, u(0, tau), u(.68, 1.49)) as create:
                    if create:
                        _thicket(Random(key), False)
            if pocket < .39 and rng.random() < .61:
                pos = _along(shoulder, turf, .068)
                key = 'SuDiLilyturf'+str(rng.randrange(3))
                with instance(key, pos, a, u(.63, 1.22)) as create:
                    if create:
                        _verge(Random(key))
