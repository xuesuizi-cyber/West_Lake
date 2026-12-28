"""Face-space correctives shared by the Blender keys and WebGL vertex pass."""
from functools import cache
from math import cos, sin, tau
from random import Random

import numpy as np

from director import CROSSING
from portrait import CAST, _RELIEF
from procession import _bake


@cache
def _rims(role):
    # The three alternate plates retain the topology of their source portrait.
    base = {'girl': 'bai', 'mei2': 'bai', 'boy': 'xu'}.get(role, role)
    with np.load(CAST / (base+'.npz')) as scan:
        return scan['upper'], scan['lower']


def _ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def _weights(obj, principal, lead):
    mesh = obj.data
    names = [m.get('Original finish', m).name for m in mesh.materials]
    role = next(name[4:] for name in names if name.startswith('eye_'))
    # geo.mesh emits disjoint vertices for each piece, even when their colours
    # coincide. Only skin, the optical shells and portrait fibres participate.
    fibres = set()
    if 'cornea' in names:
        fibres.update(('#50302a', '#b87868', '#a75d52', '#d39886', '#302220', *_RELIEF[role][-1]))
    kinds = np.array([1 if m.startswith('portrait_') else 2 if m in ('eye_'+role, 'cornea')
                      else 3 if m in fibres else 0 for m in names], np.uint8)
    slots = np.empty(len(mesh.polygons), np.int32)
    lengths = np.empty_like(slots)
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.polygons.foreach_get('material_index', slots)
    mesh.polygons.foreach_get('loop_total', lengths)
    mesh.loops.foreach_get('vertex_index', corners)
    kind = np.zeros(len(mesh.vertices), np.uint8)
    kind[corners] = np.repeat(kinds[slots], lengths)
    points = np.empty((len(kind), 3), np.float32)
    mesh.vertices.foreach_get('co', points.ravel())
    ids = np.flatnonzero((kind == 1) | (kind == 3))
    x, y, z = points[ids].T*1000
    if principal:
        y += 18
        z -= 1470
    yaw = {'bai': -.15, 'xu': .15, 'monk': -.09}[role] if principal else .343 if obj.name=='Today_Live_head' else 0
    c, s = cos(yaw), sin(yaw)
    x, y = c*x+s*y, c*y-s*x
    a = abs(x)
    side = np.sign(x)
    front = _ease((-y-43)/25)
    skin = kind[ids] == 1
    upper, lower = _rims(role)
    plate = np.flatnonzero(skin)
    blink = np.zeros_like(z)
    eye = np.empty_like(z)
    for i, sign in enumerate((-1, 1)):
        mask = x < 0 if sign < 0 else x >= 0
        up, low = plate[upper[i]], plate[lower[i]]
        # Work on the *finished* plate: the width, relief and eyelid shape
        # may be different even for actors using the very same source scan.
        u, v = a[mask], z[mask]
        top = np.interp(u, a[up], z[up])
        # The lacrimal duct curls slightly back towards the nose.
        ordered = low[np.argsort(a[low])]
        bottom = np.interp(u, a[ordered], z[ordered])
        eye[mask] = (z[up[4]]+z[low[7]])*.5
        if principal:
            continue  # Existing Eyelids bone, including the monk's lowered gaze.
        inner, outer = a[up[0]], a[up[-1]]
        t = np.clip((u-inner)/(outer-inner), 0, 1)
        # A descending upper lid and short lower roll meet on the same bowed
        # seam. A tenth of a millimetre of overlap hides unequal rim tessellation.
        seam = z[up[0]]*(1-t)+z[up[-1]]*t-8*t*(1-t)
        height = np.minimum(top, np.maximum(bottom, v))
        roll = seam-height-.12*np.sign(height-(top+bottom)*.5)
        spread = _ease(1-np.abs(v-height)/12)*_ease((u-inner+5)/5)*_ease((outer+5-u)/5)
        blink[mask] = roll*spread*front[mask]

    mouth = {'bai': 41, 'girl': 42, 'mei2': 42, 'guest': 52, 'boatman': 46}.get(role, 48)
    def pad(center, level, width, height):
        return np.exp(-((a-center)/width)**2-((z-level)/height)**2)

    # Pull one commissure first. The cheek curls up into the lower orbit but
    # falls away before the wetline; no secondary blink or lifted eyeball.
    prayer = role == 'monk'
    corner = pad(23, mouth+1, 12, 10)
    cheek = .94*pad(39, eye-27, 18, 21)+.51*pad(34, eye-10, 14, 5)
    pull = (-.57*corner+.45*cheek if prayer else 1.92*corner+cheek)
    pull *= front*skin*(.91+.16*lead*side)*_ease((eye-z-5)/5)
    # Fit the soft tissue and brow hairs together. Keep the forehead and
    # hairline still, even on the clean-shaven tonsure.
    brow = pad(24, eye+19+.13*(a-24), 22, 10)*front*_ease((z-eye-7)/7)
    brow *= (-1.04 if prayer else 1.35)*(.87-.19*lead*side)

    # Signed 10/7/7-bit fields fit exactly in one glTF FLOAT. Quantise before
    # making the keys so WebGL and Blender use identical displacements.
    close = np.rint(blink*40).astype(np.int32)
    lift = np.rint(pull*25).astype(np.int32)
    arch = np.rint(brow*40).astype(np.int32)
    packed = np.zeros(len(kind), np.float32)
    packed[ids] = (close & 1023) | ((lift & 127) << 10) | ((arch & 127) << 17)
    shells = kind == 2
    if not principal:
        # Tuck the paired shells just behind the closing rim without scaling
        # the pupil or distorting the highlights on the curved cornea.
        packed[shells] = 512
    mesh.attributes.new('_expression', 'FLOAT', 'POINT').data.foreach_set('value', packed)
    obj.shape_key_add(name='Basis')
    paths = []
    for name, field, unit in (('Lid sweep', close, .000025), ('Cheek and lip', lift, .00004), ('Brow', arch, .000025)):
        if principal and field is close:
            continue
        key = obj.shape_key_add(name=name, from_mix=False)
        coords = points.copy()
        dz = field*unit
        coords[ids, 2] += dz
        if field is close:
            coords[shells, 0] -= s*.0026
            coords[shells, 1] += c*.0026
        elif field is lift:
            coords[ids, 0] += dz*(.34*side*c+.17*s)
            coords[ids, 1] += dz*(.34*side*s-.17*c)
        key.data.foreach_set('co', coords.ravel())
        paths.append(key.path_from_id('value'))
    # Signed distance to the sagittal plane needs the embedded neck offset.
    return paths, (c, s, .018*s if principal else 0)


def _pulse(track, start, attack, stay, release, strength=1):
    # Short, asymmetric piecewise-linear approximation of eased motion. Times
    # are seconds relative to frame one and may include subframe lid contact.
    peak = start+attack
    end = peak+stay
    for t, w in ((start, 0), (start+.22*attack, .12), (start+.78*attack, .88),
                 (peak, 1), (end, 1), (end+.22*release, .88), (end+.78*release, .12), (end+release, 0)):
        track.extend((round(t, 5), round(w*strength, 4)))


def _score(obj, role, rng):
    lift, brow = [], []
    if role in ('bai', 'xu'):
        # The umbrella is offered at 14.3 s. Her acknowledgement follows the
        # dip of her chin, then he relaxes as she looks back up.
        if role == 'xu':
            _pulse(brow, 14.07, .49, .48, 1.46, .83)
            _pulse(lift, 14.6, 1.3, 1.62, 1.23, .56)
            _pulse(brow, 18.83, .58, .29, 1.06, .47)
            _pulse(lift, 18.93, .91, .71, 2.88, .87)
        else:
            _pulse(brow, 15.41, .43, .35, 1.05, .86)
            _pulse(lift, 16.39, 1.13, 1.09, 1.02, .67)
            _pulse(lift, 19.72, .92, .85, 2.43, .96)
            _pulse(brow, 20.26, .41, .18, 1.57, .57)
        return 58, 0, [lift, brow]
    if role == 'monk':
        x, y, z = obj.location
        if z > 8:
            _pulse(brow, 3.03, .83, .61, .94, .83)
            _pulse(lift, 3.47, .89, .27, 1.92, .92)
            return 12, 0, [lift, brow]
        phase = abs(x*1.073-y*.527+z*.87)%1*tau*1.5
        _pulse(brow, 1.74, 1.8, 2.02, 3.16, .71)
        _pulse(lift, 2.33, 2.37, 2.16, 3.51, .83)
        return 14, phase, [lift, brow]

    blink = []
    at = rng.uniform(.6, 4.5)
    while at < CROSSING-.85:
        _pulse(blink, at, rng.uniform(.071, .096), rng.uniform(.042, .065), rng.uniform(.12, .183))
        if rng.random() < .12:
            at += rng.uniform(.39, .48)
            _pulse(blink, at, .074, .046, .124, .87)
        at += rng.uniform(2.54, 6.42)
    actor = obj.name.split('_')[1]
    # The children pass the kite; the two friends answer the photographer.
    accents = {'Fly': 25.6, 'Chase': 26.3, 'Mother': 27.54, 'Sister': 28.13,
               'Photo': 34.2, 'Fan': 35.1, 'Shade': 35.62, 'Live': 36.45, 'Guide': 37.2}
    cue = accents.get(actor, rng.uniform(21, 28) if obj.name.startswith('Song_') else rng.uniform(34, 42))
    for at in (rng.uniform(3, 7), rng.uniform(12, 15), cue, rng.uniform(47, 49), rng.uniform(54, 57)):
        emphasis = at == cue and actor in accents
        _pulse(brow, at, rng.uniform(.29, .63), .24, rng.uniform(.68, 1.23), .78 if emphasis else rng.uniform(.28, .59))
        _pulse(lift, at+rng.uniform(.15, .57), .84, rng.uniform(.59, 1.46), 1.43, .96 if emphasis else rng.uniform(.24, .51))
    return CROSSING, 0, [blink, lift, brow]


def install(scene):
    clips = {}
    fps = scene.render.fps
    duration = (scene.frame_end-1)/fps
    for obj in scene.objects:
        name = obj.name
        if obj.type != 'MESH':
            continue
        if name.startswith(('Person_bai_', 'Person_xu_', 'Person_monk_')):
            role = name.split('_')[1]
        elif name.startswith(('Song_', 'Today_')) and name.endswith('_head') and not name.startswith(('Today_Scan', 'Song_Person_')):
            role = None
        else:
            continue
        if 'Base pose' not in obj:
            obj['Base pose'] = [*obj.location, *obj.rotation_euler]
        rng = Random('Expression '+name)
        lead = {'bai': -1, 'xu': 1}.get(role, rng.choice((-1, 1)))
        paths, axis = _weights(obj, role is not None, lead)
        period, phase, tracks = _score(obj, role, rng)
        clips[name] = dict(period=period, phase=phase, axis=axis, tracks=tracks)
        curves = []
        for path, track in zip(paths, tracks):
            samples = []
            offset = -phase
            while offset < duration:
                for t, value in zip(track[::2], track[1::2]):
                    samples.extend((1+(offset+t)*fps, value))
                offset += period
            curves.append((path, None, samples))
        _bake(obj.data.shape_keys, curves)
    return clips
