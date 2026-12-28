"""Run in a disposable Blender process: blender -b -t 3 --factory-startup
--python-exit-code 1 --python art/silk_solve.py

Each cache is in the standing figure's waist-relative XY frame, Z up from
floor, metres. Frames exclude the repeated loop endpoint. The first course
is the hem; column zero is the front. No UV seam duplicates in the solve.
"""
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


DEST = Path(__file__).with_name('simulation')
FPS, PERIOD, SETTLE, OVERLAP = 24, 72, 60, 24
ROWS, COLS = 32, 104
CUTS = {
    # Ground clearance, hem radii, waist elevation & radii, gores, bias
    'silk': (.055, .317, .250, 1.110, .151, .128, 17, .76),
    'ramie': (.116, .291, .230, 1.018, .158, .128, 11, 1.65),
}


def pattern(style):
    """Press unequal tucks into the gored cut before releasing it to gravity."""
    z, x, y, top, u, v, count, bias = CUTS[style]
    a = np.arange(COLS)*tau/COLS
    h = np.linspace(1, 0, ROWS)[:, None]
    silk = style == 'silk'
    spread = h**1.52+.135*np.sin(pi*h)**2 if silk else h*(2-h)
    hip = 1-(1-h)**22
    rx = u+(.191-u)*hip+(x-.191)*spread+.012*np.sin(pi*h)
    ry = v+(.155-v)*hip+(y-.155)*spread+.013*np.sin(pi*h)
    # Break up the fluting: each fold has its own grain bias, width and
    # taper, a convex shoulder and a narrower valley on the return.
    phase = (count*a+.71*np.sin(3*a+bias)+.37*np.cos(5*a-h)
             +1.18*h*np.sin(2*a+bias)+.61*np.sin(3*a+3.7*h)+h*bias)
    depth = (.006+.012*h) if silk else (.009+.015*h)
    depth = depth*(.86+.22*np.cos(4*a-3*h)+.14*np.sin(3*a+bias))*hip
    crease = depth*(np.sin(phase)-.24*np.cos(2*phase+.73)+.42*np.sin(6*a-2.7*h+bias))
    rise = h**3*((.013 if silk else .009)*np.cos(a)+.007*np.sin(3*a+bias)
                 +.004*np.cos(7*a)-.16*crease)
    return np.stack(((rx+crease)*np.sin(a), -(ry+crease)*np.cos(a),
                     top-(top-z)*h+rise), axis=-1).astype('f4')


def grid(rows, cols):
    return [(k, k1, k1+cols, k+cols) for r in range(rows-1)
            for i in range(cols) for k, k1 in [(r*cols+i, r*cols+(i+1)%cols)]]


def mesh(name, coords, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(coords, [], faces)
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def collision(ob):
    ob.modifiers.new('Contact', 'COLLISION')
    ob.collision.thickness_outer = .006
    ob.collision.cloth_friction = 4


def mannequin(top):
    # Cross-sections in ascending Z: z, cx, cy, rx, ry. Offset the lead
    # knee and shoe. The seat widens below the fitted waist.
    yield [(top-.43, 0, .014, .071, .061), (top-.36, 0, .014, .146, .112),
           (top-.27, 0, .011, .177, .142), (top-.19, 0, .008, .183, .145),
           (top-.13, 0, .005, .176, .140), (top-.07, 0, 0, .163, .130),
           (top, 0, 0, .137, .112), (top+.12, 0, 0, .130, .106)]
    for side in (-1, 1):
        yield [(z, side*x, y-side*lead, rx, ry) for z, x, y, lead, rx, ry in (
            (.002, .118, -.058, .060, .056, .133), (.056, .118, -.058, .060, .058, .136),
            (.107, .118, -.027, .060, .053, .093), (.155, .117, 0, .060, .045, .055),
            (.335, .112, .008, .048, .066, .076), (.48, .102, -.026, .039, .066, .071),
            (.575, .095, -.015, .030, .075, .084), (.745, .086, .002, .012, .086, .101),
            (.860, .075, .005, .004, .082, .096))]


def shift(z):
    # Ankles planted while the hips travel over the supporting foot.
    return np.clip((z-.105)/.73, 0., 1.)


def body(sections):
    collision(mesh('Floor', [(-2,-2,0), (2,-2,0), (2,2,0), (-2,2,0)], [(0,1,2,3)]))
    keys = []
    n = 40
    for label, section in zip(('Hips', 'Trailing leg', 'Forward leg'), sections):
        pts = [(x+rx*sin(a), y-ry*cos(a), z) for z, x, y, rx, ry in section
               for a in np.arange(n)*tau/n]
        faces = grid(len(section), n)
        faces.extend([tuple(reversed(range(n))), tuple(range(len(pts)-n, len(pts)))])
        ob = mesh(label, pts, faces)
        ob.shape_key_add(name='Rest')
        for axis in (0, 1):
            key = ob.shape_key_add(name=('Lateral', 'Fore-aft')[axis])
            key.slider_min = -1
            for point in key.data:
                point.co[axis] += .05*shift(point.co.z)
            keys.append((axis, key))
        collision(ob)
    return keys


def garment(style, rest, end):
    silk = style == 'silk'
    ob = mesh(style, rest.reshape(-1,3).tolist(), grid(ROWS, COLS))
    band = ob.vertex_groups.new(name='Waist seam')
    band.add(list(range((ROWS-1)*COLS, ROWS*COLS)), 1., 'REPLACE')
    cloth = ob.modifiers.new('Drape', 'CLOTH')
    cfg = cloth.settings
    cfg.vertex_group_mass = band.name
    cfg.quality = 7
    cfg.mass = .12 if silk else .21
    cfg.air_damping = 1.3 if silk else 1.7
    cfg.tension_stiffness = cfg.compression_stiffness = 55 if silk else 80
    cfg.shear_stiffness = 7 if silk else 12
    cfg.bending_stiffness = .16 if silk else .58
    cfg.bending_damping = .65
    contact = cloth.collision_settings
    contact.use_collision = contact.use_self_collision = True
    contact.collision_quality = 3
    contact.distance_min = .004
    contact.self_distance_min = .003
    contact.self_friction = 4
    cloth.point_cache.frame_end = end
    return ob


def simulate(style, rest, sections):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    end = scene.frame_end = SETTLE+PERIOD+OVERLAP
    keys = body(sections)
    cloth = garment(style, rest, end)
    # Blender 5's animated effector dependency graph expects a world.
    bpy.ops.rigidbody.world_add()
    bpy.ops.object.effector_add(type='WIND', rotation=(.32, 1.42, -.25))
    wind = bpy.context.object.field
    offsets = []
    for frame in range(1, end+1):
        p = tau*(frame-SETTLE-1)/PERIOD
        fade = min(1, (frame-1)/36)**2
        offset = np.array([.013*sin(p)+.003*sin(2*p+.43), .006*sin(p*2-.76), 0])*fade
        offsets.append(offset)
        cloth.location = offset
        cloth.keyframe_insert('location', frame=frame)
        for axis, key in keys:
            key.value = offset[axis]/.05
            key.keyframe_insert('value', frame=frame)
        wind.strength = (6+3*sin(p-.4)+1.7*cos(3*p))*fade
        wind.keyframe_insert('strength', frame=frame)

    samples = np.empty((PERIOD+OVERLAP, *rest.shape), dtype='f4')
    for f in range(1, end+1):
        scene.frame_set(f)
        if f <= SETTLE:
            continue
        target = samples[f-SETTLE-1]
        evaluated = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get())
        # Blender gives coordinates in the animated pin object's space,
        # so the world translation of the shifting waist is already removed.
        evaluated.data.vertices.foreach_get('co', target.reshape(-1))
    # At frame zero keep the continuation of the last frame. Ease back to
    # the earlier pass at matching phases, with zero slope at both ends.
    weight = (.5+.5*np.cos(np.linspace(0, pi, OVERLAP)))[:, None, None, None]
    samples[:OVERLAP] += weight*(samples[PERIOD:]-samples[:OVERLAP])
    return samples[:PERIOD], np.asarray(offsets[SETTLE:SETTLE+PERIOD])


def check(style, rest, frames, sections, offsets):
    norm = lambda a: np.linalg.norm(a, axis=-1)
    drift = norm(frames[:, -1]-rest[-1]).max()
    low = frames[..., 2].min()
    motion = norm(frames[:, 0]-frames[:, 0].mean(axis=0))
    step = norm(np.diff(frames, axis=0))
    seam = norm(frames[0]-frames[-1])
    print(style, 'mm: pin drift %.4f, ground %.2f, hem RMS %.2f peak %.2f, '
          'step mean %.2f max %.2f, seam mean %.2f max %.2f' % tuple(1000*v for v in
          (drift, low, np.mean(motion**2)**.5, motion.max(), step.mean(), step.max(),
           seam.mean(), seam.max())), flush=True)
    x, y, z = frames.transpose(3, 0, 1, 2)
    dx, dy = offsets[:, :2].T[:, :, None, None]*(1-shift(z))
    # Signed lower estimate of radial clearance to continuous (not faceted)
    # elliptical body sections; the shoe at the floor is included.
    for section in sections:
        levels, *columns = np.asarray(section).T
        cx, cy, rx, ry = (np.interp(z, levels, column) for column in columns)
        d = (np.hypot((x+dx-cx)/rx, (y+dy-cy)/ry)-1)*np.minimum(rx, ry)
        clearance = d[(z >= levels[0]) & (z <= levels[-1])].min()
        print('body radial clearance %.3f mm' % (clearance*1000), flush=True)
        if clearance < 0:
            raise ValueError('Collider penetration')
    faces = grid(ROWS, COLS)
    for t, frame in enumerate(frames):
        tree = BVHTree.FromPolygons(frame.reshape(-1, 3).tolist(), faces)
        if any(set(faces[i]).isdisjoint(faces[j]) for i, j in tree.overlap(tree)):
            raise ValueError(f'Self intersection at {t}')
    if not (drift < .0001 and low > 0 and step.max() < .018 and
            seam.max() < 1.25*step.max() and .012 < motion.max() < .06):
        raise ValueError('Unstable drape or loop')


def main():
    DEST.mkdir(exist_ok=True)
    for style, cut in CUTS.items():
        rest = pattern(style)
        sections = list(mannequin(cut[3]))
        frames, offsets = simulate(style, rest, sections)
        check(style, rest, frames, sections, offsets)
        np.savez_compressed(DEST/f'{style}.npz', rest=rest, frames=frames, fps=float(FPS))


if __name__ == '__main__':
    main()
