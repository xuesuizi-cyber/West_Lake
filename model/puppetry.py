"""Editable Blender performances for the packed garment weights in gestures.py."""
from math import cos, exp, pi, sin, sqrt, tau

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector


_NAMES = ('Anchor', 'Torso', 'Head', 'Upper.L', 'Forearm.L', 'Hand.L',
          'Upper.R', 'Forearm.R', 'Hand.R', 'Sweep', 'Hem', 'Eyelids')
_WAIST = Vector((0, 0, .93))
_NECK = Vector((0, -.018, 1.47))
_PIN = Vector((.51, -.53914, .772))
_SHAFT = Vector((1, -.314, -.8)).normalized()


def _ease(t, a, b):
    u = min(1, max(0, (t-a)/(b-a)))
    return u*u*(3-2*u)


def _hold(t, a, b, c, d):
    return _ease(t, a, b)*(1-_ease(t, c, d))


def _strike(t):
    # Contact on frame 109, then every 288 frames.
    u = (t+7.5) % 12
    if u < 7:
        return .020*exp(-1.67*u)*cos(6.6*u)
    if u < 10.92:
        return -.072*_ease(u, 8.35, 10.92)
    return -.072+.092*(1-cos((u-10.92)*pi/2.16))


def _pivot(rotation, point, offset=(0, 0, 0)):
    point = Vector(point)
    rotation.translation = point + Vector(offset) - rotation @ point
    return rotation


def _hinge(x, y, z, point, offset=(0, 0, 0)):
    return _pivot(Euler((x, y, z), 'XYZ').to_matrix().to_4x4(), point, offset)


def _bind(obj):
    # Blender normalizes weights. Partially fixed seams therefore need an
    # explicit identity influence, but wholly fixed vertices (hull, deck,
    # oarlock, furniture, feet) must not enter any deform group.
    values = np.empty(len(obj.data.vertices), np.float32)
    obj.data.attributes['_gesture'].data.foreach_get('value', values)
    seated = values[0] < 0
    if seated:
        values = -1-values
    indices = np.flatnonzero(values)
    packed = values[indices].astype(np.int32)
    groups = {}
    for joint, weight in ((packed >> 12, 255-(packed & 255)),
                          ((packed >> 8) & 15, packed & 255)):
        valid = (weight > 0) & ((joint != 0) | (weight != 255))
        codes = (joint[valid] << 8) | weight[valid]
        if not codes.size:
            continue
        order = codes.argsort()
        verts = indices[valid][order]
        ordered = codes[order]
        start = 0
        for end in np.append(np.flatnonzero(np.diff(ordered))+1, len(ordered)):
            code = int(ordered[start])
            bone = code >> 8
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=_NAMES[bone])
            groups[bone].add(verts[start:end].tolist(), (code & 255)/255, 'REPLACE')
            start = end
    return seated, groups.keys()


class _Take:
    """One slotted action; bulk-write complete scalar channels, not frame changes."""
    def __init__(self, obj):
        action = bpy.data.actions.new(obj.name + ' • Performance')
        slot = action.slots.new(id_type='OBJECT', name=obj.name)
        layer = action.layers.new('Performance')
        strip = layer.strips.new(type='KEYFRAME')
        self.channels = strip.channelbag(slot, ensure=True)
        anim = obj.animation_data_create()
        anim.action = action
        anim.action_slot = slot

    def curve(self, path, axis, frames, values, group):
        curve = self.channels.fcurves.new(path, index=axis, group_name=group)
        points = curve.keyframe_points
        points.add(len(frames))
        coords = np.empty((len(frames), 2), np.float32)
        coords[:, 0] = frames
        coords[:, 1] = values
        points.foreach_set('co', coords.ravel())
        for key in points:
            key.interpolation = 'BEZIER'
            key.handle_left_type = key.handle_right_type = 'AUTO_CLAMPED'
        curve.update()

    def pose(self, bone, frames, samples):
        values = np.asarray(samples, dtype=np.float32)
        for i, col in enumerate(values.T):
            if abs(col).max() < 1e-6 and i < 3:
                continue
            prop = 'location' if i < 3 else 'rotation_quaternion'
            self.curve(bone.path_from_id(prop), i if i < 3 else i-3, frames, col, bone.name)


def _limbs(role, seated, keeper):
    # Read the very same millimetre draft that cut these sleeves and hands.
    import gestures
    import sleeves
    limbs = {}
    for side, base in ((-1, 3), (1, 6)):
        shoulder = Vector(((.166 if role == 'bai' else .178)*side, .002, 1.355))
        if keeper:
            elbow, wrist = gestures._handle(None, role, side, seated)[:2]
        else:
            elbow, wrist = sleeves._pose(role, side, seated)[:2]
        limbs[base] = shoulder, elbow*.001, wrist*.001
    return limbs


def _armature(obj, role, seated, limbs, used, eyes, pivot):
    # Parent the skeleton to the *object transform* (not the evaluated mesh).
    # Existing vessel drivers carry both deck and skeleton through the water.
    data = bpy.data.armatures.new('Rig_' + obj.name)
    arm = bpy.data.objects.new(data.name, data)
    obj.users_collection[0].objects.link(arm)
    arm.parent = obj
    if role == 'boatman':
        arm.location = (-1.88, 0, .260)
        arm.rotation_euler.z = -pi/2
    elif seated:
        arm.location.z = -.457
    arm['puppetry'] = True
    data.display_type = 'STICK'
    arm.hide_render = True
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bones = {}

        def bone(index, head, tail, parent=0):
            edit = data.edit_bones.new(_NAMES[index] if isinstance(index, int) else index)
            edit.head, edit.tail = head, tail
            if parent is not None:
                edit.parent = bones[parent]
            edit.use_deform = index in used
            bones[index] = edit

        bone(0, (0, 0, .69), _WAIST, None)
        bone(1, _WAIST, _NECK)
        bone(2, _NECK, (0, -.018, 1.69), 1)
        if 11 in used:
            bone(11, (0, -.095, eyes), (0, -.095, eyes+.035), 2)
        if 10 in used:
            bone(10, _WAIST, (0, 0, .26))
        if 9 in used:
            bone(9, _PIN, _PIN+_SHAFT*.9)
        if pivot is not None:
            bone('Beam', pivot, pivot+Vector((0, .28, 0)))
        for base, (shoulder, elbow, wrist) in limbs.items():
            bone(base, shoulder, elbow, 1)
            bone(base+1, elbow, wrist, base)
            # Independent hand controls prevent elbow motion from dislodging
            # a grasp. Both grips ride one rigid prop, even between samples.
            parent = 9 if 9 in used else 'Beam' if pivot is not None else 1
            if base == 6 and role == 'monk' and pivot is None:
                parent = 5
            bone(base+2, wrist, wrist+Vector((0, -.095, 0)), parent)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
        arm.select_set(False)
    mod = obj.modifiers.new('Performance', 'ARMATURE')
    mod.object = arm
    mod.use_bone_envelopes = False
    mod.use_vertex_groups = True
    return arm


def _solve(poses, base, limb, hand):
    shoulder, elbow, wrist = limb
    body = poses[1]
    root, end = body @ shoulder, hand @ wrist
    axis = end-root
    distance = axis.length
    axis.normalize()
    upper, lower = elbow-shoulder, wrist-elbow
    along = (upper.length_squared-lower.length_squared+distance*distance)/(2*distance)
    pole = body @ elbow-root
    pole -= axis*pole.dot(axis)
    pole.normalize()
    bend = root+axis*along+pole*sqrt(max(0, upper.length_squared-along*along))
    for index, rest, direction, start, finish in (
            (base, shoulder, upper, root, bend), (base+1, elbow, lower, bend, end)):
        rotation = direction.rotation_difference(finish-start).to_matrix().to_4x4()
        rotation.translation = start-rotation @ rest
        poses[index] = rotation


def _pose(t, role, seated, seed, limbs, pivot):
    beat = t*(1.36+.035*seed)+seed
    breath = sin(beat)+.19*sin(beat*2-.5)
    drift, glance = sin(.52*t+seed), sin(.73*t+seed*.79)
    pitch, lean, yaw = .012+.009*breath, .016*drift, .032*glance
    nod, look, roll = .026*breath, .128*glance+.046*sin(1.29*t+seed), .019*drift
    shift, rise = .008*drift, .005*breath
    if pivot is not None:
        angle = _strike(t)
        lean -= angle*2.69
        shift -= angle*.72
        yaw -= angle*1.32
        pitch += .064
        look, nod = -.39+.05*glance, .133+angle*1.4
        rise += angle*.21
    elif role == 'monk':
        cycle = (t+seed*1.5) % 14
        bow = _hold(cycle, 2.1, 4.78, 6.64, 10.27)
        settle = _hold(cycle, .44, 2.24, 8.7, 11.91)
        pitch += .405*bow
        lean = .51*lean+.031*(1-settle)
        yaw = .46*yaw+.061*(1-settle)-.019*bow
        shift = .4*shift-.022+.018*settle
        nod += .128+.172*_hold(cycle, 1.72, 4.1, 7.42, 10.83)
        look = .29*look+.139*(1-settle)
        roll += .034*(1-bow)
    elif role == 'boatman':
        stroke = t*1.69+seed+.085*sin(t*.7+seed)
        pitch, lean = .064+.116*sin(stroke+.24), .047*cos(stroke+.14)
        shift += .024*cos(stroke)
        yaw = .138*sin(stroke-.44)
        nod -= .085*sin(stroke)
        look += .23*_hold((t+seed) % 12, 5, 6.9, 8, 10)
        rise -= .022*(.5+.5*cos(2*stroke))
    elif seated:
        cycle = (t+(0 if role == 'scholar' else 6.4)) % 13
        sip = _hold(cycle, 1.32, 3.06, 4.49, 6.39)
        tip = _hold(cycle, 3.06, 3.78, 4.02, 4.49)
        pitch += .042+.065*sip-.08*tip
        lean -= .019*sip
        look = look*(1-sip)+(-.07 if role == 'scholar' else .16)*sip
        nod = (1-sip)*(.055+.066*glance)+sip*(.046-.14*tip)
        roll *= 1-sip
    elif role in ('xu', 'bai'):
        # In the 58 s cut the hand extends just as we come onto the bridge.
        court = max(0, min(12.98, (t-13.28)*1.23))
        offer = _hold(court, 1.25, 3.55, 7.45, 10.8)
        if role == 'xu':
            pitch += .028+.105*offer
            lean += .032-.084*offer
            yaw -= .022+.166*offer
            shift -= .024*offer
            look = -.245+.31*offer+.024*glance
            nod += .061-.102*offer+.164*_hold(court, 1.51, 3.11, 4.72, 6.22)
            roll -= .055*offer
        else:
            pause = _hold(court, 2.72, 4.18, 5.69, 7.1)
            reach = _hold(court, 3.1, 5.54, 7.28, 9.76)
            pitch += .001+.064*pause
            lean += .049-.069*offer
            yaw += .072+.12*offer
            shift += .017-.037*pause
            roll += .074*offer
            look = .369+.041*offer+.046*glance-.158*pause
            nod += .298*pause+.029*offer-.108
    else:
        scan = _hold((t+seed) % 15, 2, 4, 7, 11)
        look += .36*scan
        yaw += .15*scan
        nod += .085*scan

    if not seated and role!='boatman' and pivot is None:
        from procession import sample_motion
        captured = sample_motion('idle',t+seed)
        f = .43 if role=='monk' else .67
        pitch += f*captured[3]
        lean -= f*captured[5]
        yaw += f*captured[4]
        shift += f*captured[0]
        rise += f*captured[1]
        nod += f*captured[6]*.47
        look += f*captured[7]*.65
        roll -= f*captured[8]
    body = _hinge(pitch, lean, yaw, _WAIST, (shift, 0, rise))
    head = _hinge(nod, roll, look, _NECK)
    poses = {1: body, 2: body @ head}
    if not seated and role != 'boatman':
        poses[10] = _hinge(.013*drift, .021*sin(t*1.62+seed), .013*glance, _WAIST)
    if role == 'boatman':
        rotation = Matrix.Rotation(.206*sin(stroke), 4, 'Z') @ Matrix.Rotation(.36*cos(stroke), 4, _SHAFT)
        left = right = poses[9] = _pivot(rotation, _PIN)
    elif pivot is not None:
        left = right = _hinge(0, angle, 0, pivot)
    elif role == 'monk':
        lift = _hold(cycle, .42, 2.94, 8.2, 11.7)
        left = right = poses[5] = body @ _hinge(-.149*lift, .044-.021*lift, -.056+.042*lift,
                                                (0, -.295, 1.228), (.013-.012*lift, -.028*lift, .087*lift))
    elif role == 'bai':
        left = poses[5] = body @ _hinge(-.176*pause, -.108+.094*reach, -.055+.032*drift,
                                         (-.096,-.257,1.151), (-.014*reach, .018*pause, .04*pause+.006*breath))
        right = poses[8] = body @ _hinge(.26-.403*reach, .057*glance, -.23+.165*reach,
                                          (.17,-.406,1.18), (-.029*reach, .049-.157*reach, -.061+.085*reach))
    elif seated:
        toast = _hold(cycle, .24, 1.32, 1.58, 2.89)
        left = poses[5] = body @ _hinge(-.087*toast, .04*toast, 0, (-.18, 0, 1.355),
                                      (-.022*toast, 0, .011*breath))
        edge = Vector((.086, -.334, 1.436 if role == 'scholar' else 1.317))
        delta = (head @ Vector((0, -.119, 1.522))-edge)*sip
        delta += Vector((-.029*toast, -.057*toast, .054*toast+.063*sin(pi*sip)))
        right = poses[8] = body @ _hinge(-.035-.12*sip-.266*tip, .038*glance*(1-sip),
                                       .047*drift*(1-sip), edge, delta)
    else:
        if role == 'xu':
            left = poses[5] = body @ _hinge(.09-.13*offer, -.072*offer, .04*glance,
                                              (-.116,-.221,1.024), (-.017*offer, .014, .021*offer))
            right = poses[8] = body @ _hinge(.13*offer+.019*breath, -.071*offer+.024*drift, .092*offer,
                                               (.23, -.33, 1.341), (-.047*offer, -.082*offer, .097*offer))
        else:
            left = poses[5] = body @ _hinge(-.061*glance, .023*breath, .05*drift, (-.18, 0, 1.355))
            point = _hold((t+seed) % 15, 2.47, 4.09, 6.41, 8.23)
            right = poses[8] = body @ _hinge(-.68*point-.048*drift, -.065*point, .16*point, (.18, 0, 1.355))
    _solve(poses, 3, limbs[3], left)
    _solve(poses, 6, limbs[6], right)
    return poses


def _blink(t, seed, role, seated, keeper):
    u = (t+seed) % 10.7
    close = max(_hold(u, 1, 1.075, 1.099, 1.236), _hold(u, 5.82, 5.913, 5.95, 6.12))
    if role == 'monk' and not keeper:
        close = max(close, .74*_hold((t+seed*1.5) % 14, 2.1, 4.78, 6.64, 10.27))
    elif seated:
        cycle = (t+(0 if role == 'scholar' else 6.4)) % 13
        close = max(close, .46*_hold(cycle, 3.06, 3.78, 4.02, 4.49))
    return 1-.986*close


def _animate(arm, frames, role, seated, seed, limbs, pivot, swing):
    take = _Take(arm)
    bones = arm.pose.bones
    if pivot is not None:
        bones['Beam'].rotation_mode = 'XYZ'
        take.curve(bones['Beam'].path_from_id('rotation_euler'), 1, frames, swing, 'Beam')
    if 'Eyelids' in bones:
        # Only lids need frame-rate sampling. Drop the interiors of flat holds.
        lids = [_blink(i/24, seed, role, seated, pivot is not None) for i in range(frames[-1])]
        keys = [i for i, v in enumerate(lids) if i == 0 or i == len(lids)-1 or not lids[i-1] == v == lids[i+1]]
        take.curve(bones['Eyelids'].path_from_id('scale'), 1, [i+1 for i in keys], [lids[i] for i in keys], 'Eyelids')

    # Pose matrices are garment-space deformations D, not raw pose channels.
    # With rest matrix R and parent deformation P, basis = R^-1 P^-1 D R.
    rest = {i: bones[name].bone.matrix_local.copy() for i, name in enumerate(_NAMES) if name in bones}
    inverse = {i: matrix.inverted() for i, matrix in rest.items()}
    parents = {i: _NAMES.index(bones[_NAMES[i]].parent.name) for i in rest if i and
               bones[_NAMES[i]].parent.name in _NAMES}
    samples = {}
    for frame in frames:
        poses = _pose((frame-1)/24, role, seated, seed, limbs, pivot)
        parent_inverse = {i: poses[i].inverted() for i in (1, 3, 6)}
        for i, matrix in poses.items():
            if i not in rest:
                continue
            parent = parents[i]
            if parent:
                matrix = parent_inverse[parent] @ matrix
            basis = inverse[i] @ matrix @ rest[i]
            q = basis.to_quaternion()
            if q.w < 0:
                q.negate()
            samples.setdefault(i, []).append((*basis.translation, *q))
    for i, rows in samples.items():
        take.pose(bones[_NAMES[i]], frames, rows)


def rig(scene):
    """Install after motion.performance; leave the existing object drivers intact."""
    actors = [obj for obj in scene.objects if obj.type == 'MESH' and '_gesture' in obj.data.attributes]
    beam = scene.objects.get('JingciStriker')
    active = bpy.context.view_layer.objects.active
    frames = list(range(1, scene.frame_end, 4)) + [scene.frame_end]
    if beam is not None:
        beam['Base pose'] = [*beam.location, *beam.rotation_euler]
        # Denser samples only around the strike and first rebounds.
        attacks = range(109, scene.frame_end+27, 288)
        strikes = sorted(set(frames).union(*(range(f-26, min(scene.frame_end, f+49)+1) for f in attacks)))
        swing = [_strike((f-1)/24) for f in strikes]
        _Take(beam).curve('rotation_euler', 1, strikes, swing, 'Suspension')
    for obj in actors:
        role = 'boatman' if obj.name.startswith('Boat_') else obj.name.split('_')[1]
        seated, used = _bind(obj)
        x, y, z = obj.get('Base pose', obj.location)[:3]
        seed = (abs(x*1.073-y*.527+z*.87) % 1)*tau
        keeper = role == 'monk' and beam is not None and z > 8
        pivot = obj.matrix_world.inverted() @ beam.matrix_world.translation if keeper else None
        limbs = _limbs(role, seated, keeper)
        eyes = 1.47+{'bai': .113, 'guest': .120, 'monk': .121}.get(role, .1205)-.0015
        arm = _armature(obj, role, seated, limbs, used, eyes, pivot)
        _animate(arm, strikes if keeper else frames, role, seated, seed, limbs, pivot, swing if keeper else None)
    bpy.context.view_layer.objects.active = active
    scene.frame_set(1)


def strip(scene):
    """In the disposable export session, expose the untouched rest meshes and weights."""
    for arm in [o for o in scene.objects if o.type == 'ARMATURE' and o.get('puppetry')]:
        obj = arm.parent
        for mod in list(obj.modifiers):
            if mod.type == 'ARMATURE' and mod.object == arm:
                obj.modifiers.remove(mod)
        for name in _NAMES:
            group = obj.vertex_groups.get(name)
            if group is not None:
                obj.vertex_groups.remove(group)
        data = arm.data
        bpy.data.objects.remove(arm, do_unlink=True)
        bpy.data.armatures.remove(data)
    beam = scene.objects.get('JingciStriker')
    if beam is not None and 'Base pose' in beam:
        beam.animation_data_clear()
        beam.location = beam['Base pose'][:3]
        beam.rotation_euler = beam['Base pose'][3:]
