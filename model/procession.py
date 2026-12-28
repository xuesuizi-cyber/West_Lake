"""Bake Su's two casts onto independent Blender pivots; no runtime hierarchy."""
import json
from math import acos, atan2, cos, floor, fmod, hypot, pi, sin, tau
from pathlib import Path
import re

import bpy
import numpy as np
from mathutils import Euler, Vector

from era_cast import _height
from director import CROSSING
import garment_motion


# Same crossing marks as src/eraCast.js: speed, approach, departure, cue, step.
_PASSES = {
    'Bay': (1.09, 12, 5.45, .412, .81),
    'Fly': (1.72, 13.9, 5.65, .472, .515),
    'Chase': (1.75, 13.9, 6.19, .474, .497),
    'Peel': (.81, 11, 4.12, .403, .491),
    'Herbs': (.83, 11, 5.23, .421, .482),
    'Guest': (.79, 7.42, 10.8, .391, .513),
    'Errand': (.89, 7.46, 6.12, .416, .57),
    'Leaf': (.85, 6.25, 6.47, .456, .483),
    'Dana': (.69, 2.82, 3.83, .625, .49),
    'Raj': (.68, 2.82, 2.81, .623, .517),
    'Guide': (.66, 9.61, 4.08, .619, .484),
    'Theo': (.64, 9.61, 4.31, .622, .507),
    'Ria': (.62, 9.61, 4.69, .625, .478),
    'Jun': (.93, 5.8, 8.68, .622, .568),
    'Liz': (.93, 4.25, 9.55, .625, .556),
    'Yi': (.9, 4.57, 7.86, .624, .537),
}
_UP = Vector((0, 0, 1))
_FORWARD = Vector((0, -1, 0))
_CLIPS = json.loads((Path(__file__).resolve().parents[1] / 'art/motion/cast.json').read_text())


def sample_motion(clip_name, seconds):
    """Loop CMU from any signed time. Channels in Three space, as in eraCast.js."""
    clip = _CLIPS[clip_name]
    frames = clip['frames']
    f = seconds * clip['fps']
    index = floor(f)
    u = f - index
    a, b = frames[index % len(frames)], frames[(index + 1) % len(frames)]
    return [x + (y - x)*u for x, y in zip(a, b)]


def _positive(x, radius):
    if x < -radius:
        return 0
    if x > radius:
        return x
    return (x + radius)**2 / (4 * radius)


def _smooth(x):
    x = min(1, max(0, x))
    return x*x*(3 - 2*x)


def _sole_support(n):
    """Outsole support in shoe space for the flat-to-ramp transition."""
    return .08*n.z + .053*n.y + hypot(.052*n.x, .133*n.y)


def _turn(pitch=0, yaw=0, roll=0):
    # Three's intrinsic XYZ, with Web (x,y,z) -> Blender (x,-z,y).
    return Euler((pitch, -roll, yaw), 'YZX').to_quaternion()


def _bake(target, tracks):
    """Bulk-write a Blender 5 action. Leave untouched channels at bind values."""
    bag = None
    for path, index, points in tracks:
        if all(points[i] == points[1] for i in range(3, len(points), 2)):
            initial = target.path_resolve(path)
            if points[1] == (initial if index is None else initial[index]):
                continue
            points = points[:2]
        if bag is None:
            action = bpy.data.actions.new(target.name + ' • Su')
            kind = 'KEY' if isinstance(target, bpy.types.Key) else 'OBJECT'
            slot = action.slots.new(id_type=kind, name=target.name)
            strip = action.layers.new('Procession').strips.new(type='KEYFRAME')
            bag = strip.channelbags.new(slot)
            anim = target.animation_data_create()
            anim.action = action
            anim.action_slot = slot
        curve = bag.fcurves.new(data_path=path, index=index or 0)
        keys = curve.keyframe_points
        keys.add(len(points)//2)
        keys.foreach_set('co', points)
        # Linear samples keep planted soles stationary between consecutive frames.
        for key in keys:
            key.interpolation = 'LINEAR'
        curve.update()


class _Pivot:
    def __init__(self, obj, origin, inverse, scale):
        self.obj = obj
        self.rest = (inverse @ (obj.location - origin)) / scale
        self.euler = obj.rotation_euler.copy()
        self.channels = [[] for _ in range(6)]
        self.shapes = []

    def shape(self, name, axis, delta):
        # Stretch along the link rather than changing object scale: the exporter
        # restores the bind transforms and zeros these keys before writing glTF.
        if not self.shapes:
            self.obj.shape_key_add(name='Basis')
        key = self.obj.shape_key_add(name=name, from_mix=False)
        # One RNA update for the entire key. Updating individual points
        # repeatedly walks every object linked into the 2.8 km scene.
        coords = np.empty((len(key.data),3),np.float32)
        key.data.foreach_get('co',coords.ravel())
        coords[:,axis] += delta(coords[:,2])
        key.data.foreach_set('co',coords.ravel())
        samples = []
        self.shapes.append((key.path_from_id('value'), None, samples))
        return samples

    def record(self, frame, position, rotation):
        self.euler = rotation.to_euler('XYZ', self.euler)
        for channel, value in zip(self.channels, (*position, *self.euler)):
            channel.extend((frame, value))

    def bake(self):
        _bake(self.obj, (('location' if i < 3 else 'rotation_euler', i % 3, samples)
                         for i, samples in enumerate(self.channels)))
        if self.shapes:
            _bake(self.obj.data.shape_keys, self.shapes)


def _perform(name, objects, bridge, end):
    horse = name == 'Bay'
    running = name in ('Fly', 'Chase')
    posing = name in ('Fan', 'Shade')
    camera = name in ('Photo', 'Jian', 'Lu')
    live = name == 'Live'
    carrying = 'pole' in objects
    flying = 'kite' in objects
    crossing = _PASSES.get(name)
    body = objects['body']
    hip = 1.05 if horse else .9
    scale = body.scale.x
    origin = body.location - _UP * (scale * hip)
    basis = body.rotation_euler.to_quaternion()
    forward = basis @ _FORWARD
    y = origin.dot(bridge)
    direction = forward.dot(bridge)
    seed = fmod(origin.x * 8.7 - origin.y * 3.43, tau)
    inverse = basis.inverted()
    parts = {key: _Pivot(obj, origin, inverse, scale) for key, obj in objects.items()}
    long = body.data.attributes.get('_weft') is not None
    tunic = garment_motion.Tunic(parts['body']) if name in ('Fly','Chase','Herbs','Peel','Guest','Errand','Sage','Pupil','Leaf') else None
    planes = []
    legs = ('BL', 'FL', 'BR', 'FR') if horse else ('L', 'R')
    length = .513 if horse else .414 if posing else .418
    gait = 'run' if running else 'walk'
    clip = _CLIPS[gait]
    talking = live or name in ('Photo', 'Guide')
    fan = name == 'Fan'
    lead_side = (1 if fan else -1) if posing else (-1 if sin(seed*1.71) < 0 else 1)
    rest_width = -.012 if posing else .065 if camera else .039 + .013*cos(seed)
    stagger = .046 if crossing else .078 if posing else .115 if camera else .081 + .022*sin(seed)
    local_bridge = inverse @ bridge
    action = [0.] * 30
    bind_length = .484 if horse else .41
    stance = .336 if running else .638 if horse else .594
    toe, heel = (.098, .06) if horse else (.186, .08)
    extension = {}
    for side in legs:
        for link in ('thigh', 'shin'):
            key = link + side
            extension[key] = parts[key].shape('Reach', 2, lambda z: .5*z)
    if flying:
        span = parts['line'].shape('Span', 2, lambda z: 8*z)
        bow = parts['line'].shape('Wind', 0, lambda z: z*(1-z))
    if crossing:
        speed, approach, departure, cue, step = crossing
        stride = 2*step
        # Include a stationary sample on either side so interpolation never
        # spreads the first or last foot movement across the whole waiting time.
        first = cue*CROSSING - approach/speed - .75 - 1/24
        last = cue*CROSSING + departure/speed + .75 + 1/24

    # Compose a virtual hierarchy in actor space. Each sample is written out as
    # world translation and a compatible XYZ Euler, including the rider's hands.
    pose = {}

    def place(key, parent=None, rotation=None, position=None):
        pivot = parts[key]
        if position is None:
            position = pivot.rest
        if parent:
            p, q = pose[parent]
            position = p + q @ (position - parts[parent].rest)
            rotation = q if rotation is None else q @ rotation
        pose[key] = position, rotation
        pivot.record(frame, root + basis @ (position * scale), basis @ rotation)

    for frame in range(1, end+1):
        time = (frame-1)/24
        moving = crossing and first <= time <= last
        t = time + seed
        phase = weight = lift = distance = cycle = 0
        if crossing:
            d = (time-cue*CROSSING)*speed
            radius = speed*.75
            travel = _positive(d+approach, radius) - _positive(d-departure, radius)
            distance = travel-approach
            remaining = departure-distance
            weight = _smooth(min(travel, remaining)/step)
            cycle = travel/stride + .098*seed
            phase = tau*cycle
            # Shorten the launch and settling steps without moving planted feet.
            power = 2 if horse else 5
            lead = stride*(1 if horse else 1-.5*stance)*(
                max(0, 1-remaining/step)**power - max(0, 1-travel/step)**power)
            cycle += lead/stride
            if horse:
                lift = weight*(-.017 + .018*sin(2*phase))
        if not horse:
            still = sample_motion('idle', t*(.91+.098*cos(seed)))
            if talking or posing:
                gesture = sample_motion('gesture', (t+2.7)*(1 if live else .64 if posing else .81))
                for i in range(24):
                    mix = .34 if posing else .94 if 9 <= i < 15 else .64
                    still[i] += mix*(gesture[i]-still[i])
            if weight > 0:
                action = sample_motion(gait, cycle*len(clip['frames'])/clip['fps'])
                for i in range(24):
                    residual = .57 if 6 <= i < 9 else .19 if 3 <= i < 6 else 0
                    still[i] += weight*(action[i] - (1-residual)*still[i])
            rest = 1-weight
            station = y+direction*distance
            incline = abs(_height(station+.5)-_height(station-.5))
            lift = .52*still[1]+.004 if posing else still[1] - weight*((.003 if running else .013)+.083*incline) - rest*.005
            shift = still[0] - rest*lead_side*(.049 if posing else .028)
            centre_body = Vector((shift, -still[2], hip+lift))
            if posing:
                # Shared beat, not the two independent mocap clocks. She lowers
                # the fan to exchange a look, then turns back to HSR0102.
                beat = (time-34) % 12
                exchange = _smooth(beat/1.22)*_smooth((3.3-beat)/1.16)
                prepare = _smooth(beat/.85)*_smooth((3.54-beat)/.91)
                yaw = .54+.61*exchange if fan else -.164-.45*exchange
                torso = _turn(.35*still[3], yaw+.29*still[4], .43*still[5])
                if fan:
                    yaw = -.047+2.076*exchange
                    nod = .036-.031*exchange
                    roll = -.218+.155*exchange
                else:
                    yaw = -.338-.538*exchange
                    nod = .412-.421*exchange
                    roll = .133-.063*exchange
                aim = _turn(0,yaw+.18*still[7]) @ _turn(nod+.23*still[6],0,roll+.42*still[8])
                head = torso.inverted() @ aim
            else:
                tilt = (.145 if running else .074 if carrying else .037)*weight + (.056 if camera else .009)*rest
                torso = _turn(tilt+still[3], still[4]+rest*lead_side*.048, still[5]-rest*lead_side*.032)
                head = _turn(still[6]*(.32 if camera else .81)-(.33 if running else 0),
                             still[7]*(.32 if camera or live else 1)-rest*lead_side*.028,
                             still[8]+rest*lead_side*.019+(.098 if carrying else 0))
            pelvis = _turn(0, still[22]+rest*lead_side*.081, still[23]+rest*lead_side*.039)
        root = origin + forward*distance
        mark = y + distance*direction
        root.z = _height(mark)
        if long:
            station = mark+scale*centre_body.dot(local_bridge)
            tangent = (_height(station+.02)-_height(station-.02))/.04
            normal = torso.inverted() @ (_UP-local_bridge*tangent)
            planes.append((*normal,centre_body.z+(root.z-_height(station))/scale))

        # Solve each foot against its own point on the arch, including the
        # lateral separation of spectators facing across the sloping deck.
        if not horse or frame == 1 or moving:
            for i, side in enumerate(legs):
                thigh, shin, foot = 'thigh'+side, 'shin'+side, 'foot'+side
                bind = parts[thigh].rest
                sign = 1 if i else -1
                channel = 24 + 3*i
                offset = swing = extent = 0
                planted = 1
                u = (cycle + (i/4 if horse else -i*clip['opposite'])) % 1
                if crossing:
                    centre = (.5*stance-u)*stride + lead
                    a = min(remaining, max(-travel, centre))
                    b = min(remaining, max(-travel, centre+stride))
                    if running:
                        if a < remaining:
                            a -= .23*step*max(0, 1-(remaining-a)/step)**2
                        if b < remaining:
                            b -= .23*step*max(0, 1-(remaining-b)/step)**2
                    if b > a:
                        swing = max(0, (u-stance)/(1-stance))
                    blend = _smooth(swing)
                    offset = a + (b-a)*blend
                    start_mark = 1-_smooth(min(a+travel, remaining-a)/step)
                    end_mark = 1-_smooth(min(b+travel, remaining-b)/step)
                    planted = start_mark + (end_mark-start_mark)*blend
                    if not horse:
                        # Uphill bias at fixed marks, independent of the root.
                        rear, nxt = mark+direction*a, mark+direction*b
                        rear_slope = _height(rear+.5)-_height(rear-.5)
                        next_slope = _height(nxt+.5)-_height(nxt-.5)
                        offset += .31*scale*direction*((1-blend)*(1-start_mark)*rear_slope + blend*(1-end_mark)*next_slope)
                        extent = min(1, (b-a)/(.3*stride))
                arc = sin(pi*swing)
                air = arc**2*(weight if horse else extent)
                spread = 0
                if not horse:
                    spread = sign*(planted*rest_width - (1-planted)*.023)
                    spread += air*action[channel+2]*(.38 if running else .64)
                    offset += sign*lead_side*stagger*planted*scale
                ankle = Vector((bind.x+spread, bind.y-offset/scale, 0))
                foot_y = mark + ankle.dot(local_bridge)*scale
                hill = (_height(foot_y)-root.z)/scale
                yaw = 0 if horse else sign*(.068+planted*(.125+.055*cos(seed+sign)))
                at_join = not horse and abs(abs(foot_y)-21) < .5
                grade = 0 if abs(foot_y) >= 21 else -3.66/16.75*max(-1, min(1, foot_y/8.5))
                if horse:
                    grade = (_height(foot_y+.09)-_height(foot_y-.09))/.18
                if at_join:
                    along = scale*(direction*cos(yaw)+local_bridge.x*sin(yaw))
                    if abs(along) > .001:
                        grade = (_height(foot_y+toe*along)-_height(foot_y-heel*along))/((toe+heel)*along)
                normal = _UP - local_bridge*grade
                slope = _UP.rotation_difference(normal.normalized()) @ _turn(0, yaw)
                gate = _smooth(max(.137-u, u-stance+.133)/.127)
                roll = (weight*sin(tau*swing)*.165 if horse else
                        weight*gate*action[channel]*(.54 if running else .59))
                edge = toe if roll > 0 else -heel
                rise = .08*(cos(roll)-1) + edge*sin(roll)
                if horse:
                    ankle.z = hill + (.08+max(rise, .116*air))*normal.length
                    start = bind.copy()
                    start.z = hip+lift
                else:
                    clearance = max(.061*extent*arc, (weight*action[channel+1]*(.77 if running else .93)-rise)*min(1, 3*air))
                    ankle.z = hill + .08*normal.length
                    # Rock the shoe around its contacting edge, in the deck frame.
                    ankle += slope @ Vector((0, -edge*(1-cos(roll))-.08*sin(roll), rise+clearance))
                    start = centre_body + pelvis @ Vector((bind.x, bind.y, 0))
                shoe = slope @ _turn(roll)
                if at_join:
                    station = mark + ankle.dot(local_bridge)*scale
                    inv_shoe = shoe.inverted()
                    level = _sole_support(inv_shoe @ _UP)
                    incline = _sole_support(inv_shoe @ (_UP + local_bridge*((1 if station > 0 else -1)*3.66/16.75)))
                    surface = (.409-root.z)/scale + clearance*normal.length
                    ankle.z = max(ankle.z, surface+level, surface+incline+(21-abs(station))*3.66/(16.75*scale))
                dx, drop, reach = ankle.x-start.x, start.z-ankle.z, start.y-ankle.y
                radius = hypot(drop, reach, dx)
                tension = radius*.5-length
                ext = max(length, radius*.5) if horse else length+.5*(tension+hypot(tension, .007))
                flex = acos(min(1, radius/(2*ext)))
                if side.startswith('B'):
                    flex = -flex
                angle = atan2(reach, hypot(drop, dx))
                bank = _turn(0, 0, atan2(dx, drop))
                turn = _turn(0, yaw*.56)
                thigh_rot = bank @ _turn(-angle-flex) @ turn
                knee = start - thigh_rot @ (_UP*ext)
                if tunic:
                    tunic.follow(frame,i,torso.inverted()@(knee-start))
                place(thigh, rotation=thigh_rot, position=start)
                place(shin, rotation=bank @ _turn(-angle+flex) @ turn, position=knee)
                if frame == 1 or moving:
                    place(foot, rotation=shoe, position=ankle)
                for link in (thigh, shin):
                    extension[link].extend((frame, 2*(ext/bind_length-1)))

        if horse:
            sway = .005*sin(t*.91) - weight*.018*sin(phase-.28)
            tilt = .026*weight + .004*cos(t*1.32)
            yaw = .46*(.024*sin(t*.743) + .061*weight*sin(phase))
            gaze = .116*sin(t*.707) + .029*sin(t*1.739) - .053*weight*sin(phase)
            nod = .018*cos(t*1.51) - .025*weight*cos(2*phase)
            head = _turn(nod+.096, gaze+.124, -.066)
            place('body', rotation=_turn(tilt, yaw), position=Vector((sway, 0, hip+lift+.004*sin(t*1.92))))
            place('neck', 'body', _turn(.043*sin(2*phase+1.2)*weight + .024*sin(t*1.11), .036*sin(t*.84)))
            place('tail', 'body', _turn(.041*sin(t*2.6), 0, .188*sin(t*2.13) + .092*cos(t*3.19)))
            place('rider', 'body', _turn(-.024*cos(2*phase)*weight, 0, .025*sin(phase)*weight))
        else:
            place('body', rotation=torso, position=centre_body)
        upper = 'rider' if horse else 'body'
        place('head', upper, head)
        if carrying:
            rock = .039*sin(2*phase-.89)*weight + .011*cos(t*1.64)
            # Counter the walking pitch at the fulcrum; keep the load
            # pendulums in the same gravity frame on both sides.
            balance = _turn(rock-.074*weight-still[3])
            place('pole', 'body', balance)
            front = -rock + .092*weight*sin(2*phase-1.48) + .022*sin(t*2.6)
            back = -rock + .072*weight*sin(2*phase-1.99) - .019*sin(t*2.27)
            place('loadF', 'pole', _turn(front, 0, .043*weight*sin(phase)))
            place('loadB', 'pole', _turn(back, 0, .041*weight*sin(phase-.64)))
        for side, sign in (('L', -1), ('R', 1)):
            shoulder = None
            if horse:
                # The rein ends move with the bridle. Follow their frame
                # exactly and close the chain back towards each shoulder.
                wrist = 'wrist'+side
                place(wrist, 'neck')
                p,q = pose['rider']
                bind = parts['arm'+side].rest
                reach = q.inverted() @ (pose[wrist][0]-p) + parts['rider'].rest-bind
                arm = (parts[wrist].rest-bind).rotation_difference(reach)
                place('arm'+side,upper,arm)
                continue
            elif carrying and sign > 0:
                arm, hand = balance, _turn()
                anchor = parts['pole'].rest
                shoulder = anchor + arm @ (parts['armR'].rest-anchor)
            elif posing:
                i = 9 if sign < 0 else 15
                if fan and sign < 0:
                    arm = _turn(.28*prepare+.41*still[i], .39*still[i+1], .48*prepare)
                    hand = _turn(.34*prepare+.54*still[i+3], .096*sin(t*1.59), -.31*prepare+.07*cos(t*1.72))
                elif fan:
                    arm = _turn(.48*still[i], .28-.44*prepare, -.278-.21*prepare+.54*still[i+2])
                    hand = _turn(.57*still[i+3], .16, .205+.095*sin(t*1.66)-.34*prepare)
                elif sign < 0:
                    offer = .5+.5*sin(t*1.58)
                    arm = _turn(-.148*offer+.5*still[i], .095*prepare, -.116*offer)
                    hand = _turn(-.19*offer+.56*still[i+3], .11*offer, -.081*prepare)
                else:
                    arm = _turn(.36*still[i], .036*sin(t*1.42), .042*exchange)
                    hand = _turn(-.18-.35*still[i]+.026*cos(t*1.73), 0, .075-.042*exchange)
            elif flying and sign > 0:
                arm = _turn(.162*sin(t*2.14) + .068*weight*sin(phase))
                hand = _turn(-.137*cos(t*2.14))
            elif (camera and (sign > 0 or name != 'Photo')) or (live and sign > 0):
                framing = .29*still[15]+.11*still[18]
                arm, hand = _turn(framing), _turn(-.81*framing)
            elif sign < 0 and name == 'Guide':
                arm = _turn(.64*gesture[9], gesture[10], gesture[11])
                hand = _turn(gesture[12], gesture[13], 1.47*gesture[14])
            else:
                i = 9 if sign < 0 else 15
                arm = _turn(still[i], still[i+1], still[i+2] + (0 if talking else sign*.043))
                hand = _turn(still[i+3] - (0 if talking else .056), still[i+4], still[i+5])
            place('arm'+side, upper, arm, shoulder)
            place('wrist'+side, 'arm'+side, hand)
        if flying:
            gust = sin(time*1.17) + .36*sin(time*2.41+.27)
            kite = parts['kite'].rest + Vector((.52*gust, -.41*cos(time*1.17)-.076*sin(time*3.97),
                                                .244*sin(time*1.64)-.089*gust**2))
            wing = _turn(-.27+.102*sin(time*2.22), .26*gust, -.236*cos(time*1.17))
            place('kite', rotation=wing, position=kite)
            place('tailL', 'kite', _turn(.231*cos(time*3.87-.79), 0, .22*sin(time*4.46)+.15*sin(time*2.91)))
            place('tailR', 'kite', _turn(.184*cos(time*3.87), 0, .23*sin(time*4.46-.71)+.154*sin(time*2.91)))
            wrist, q = pose['wristR']
            reel = wrist + q @ (parts['line'].rest - parts['wristR'].rest)
            cord = kite-reel
            place('line', rotation=_UP.rotation_difference(cord.normalized()), position=reel)
            span.extend((frame, (cord.length-1)/8))
            bow.extend((frame, .373+.171*sin(time*1.17-.62)))
    if long:
        garment_motion.fit_hem(body,planes)
    for pivot in parts.values():
        pivot.bake()


def animate(scene):
    actors = {}
    for obj in scene.objects:
        match = re.fullmatch(r'(Song|Today)_([A-Za-z]+)_([A-Za-z]+)', obj.name)
        if match and match[2] != 'Person' and obj.type == 'MESH':
            actors.setdefault((match[1], match[2]), {})[match[3]] = obj
    if not actors:
        return
    bridge = actors['Song', 'Bay']['body'].rotation_euler.to_quaternion() @ (-_FORWARD)
    for (_, name), objects in actors.items():
        if 'body' in objects and 'head' in objects:
            for obj in objects.values():
                obj['Base pose'] = [*obj.location, *obj.rotation_euler]
            _perform(name, objects, bridge, scene.frame_end)
    scene.frame_set(1)
