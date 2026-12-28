"""Record garment courses before geo.flush, then attach compact two-joint weights.

The cast is batched by material, not by limb. Capture the original cutting order
rather than guessing which overlapping sleeve, hand or beard a point belongs to.
"""
from contextlib import contextmanager
from functools import wraps

import numpy as np
from mathutils import Vector

import geo
import life
import sleeves
import tailor


_cast = {}


@contextmanager
def _track(module, name, callback):
    original = getattr(module, name)

    @wraps(original)
    def record(*args, **kwargs):
        return callback(original, *args, **kwargs)

    setattr(module, name, record)
    try:
        yield
    finally:
        setattr(module, name, original)


def _handle(original, role, s, seated):
    # The horizontal crossbar on JingciStriker is 270 mm in front of the
    # monk. Convert from the bell platform to the pattern's unscaled mm.
    center = Vector((108*s, -270, 1245)) / .987
    elbow = Vector((239*s, -71, 1118))
    grip = center, Vector((-s, 0, 0)), Vector((0, 0, 1)), 23/.987, False
    wrist = center + Vector((0, 65, grip[3]+18))
    return elbow, wrist, grip, None


class _Actor:
    def __init__(self, key, role, seated):
        self.key = key
        self.role = role
        self.seated = seated
        self.batch = geo.batches[key]
        self.start = self.cursor()
        self.cuffs = {}
        self.hands = {}
        self.courses = {}

    def cursor(self):
        return len(self.batch.vertices)

    def sleeve(self, make, role, side, *args, **kwargs):
        start = self.cursor()
        rows = make(role, side, *args, **kwargs)
        self.cuffs[side] = slice(start, self.cursor())
        # _sew shares row zero with the armhole, emitting all other courses
        # at the end of the same mapped panel, left first and then right.
        self.courses[side] = len(rows)-1, len(rows[0])
        return rows

    def panel(self, make, *args, **kwargs):
        make(*args, **kwargs)
        self.panel_end = self.cursor()

    def hand(self, make, role, side, *args, **kwargs):
        start = self.cursor()
        make(role, side, *args, **kwargs)
        self.hands[side] = slice(start, self.cursor())

    def head(self, make, *args, **kwargs):
        self.neck = geo.frames[-1][0].copy()
        start = self.cursor()
        make(*args, **kwargs)
        self.face = slice(start, self.cursor())

    def build(self, make):
        with (_track(tailor, 'sleeve', self.sleeve), _track(tailor, '_sew', self.panel),
              _track(life, 'arm', self.hand), _track(life, 'head', self.head)):
            if self.role == 'monk' and geo.objects[self.key].translation.z > 8:
                with _track(sleeves, '_pose', _handle):
                    make(self.role, self.seated)
            else:
                make(self.role, self.seated)
        self.end = self.cursor()
        del self.batch

    def weights(self, mesh):
        count = len(mesh.vertices)
        p = np.empty((count, 3), np.float32)
        mesh.vertices.foreach_get('co', p.ravel())
        weights = np.zeros(count, np.float32)
        # Three's glTF loader lowercases _GESTURE. One exact integer in a
        # FLOAT scalar avoids vector-axis conversion and leaves UVs untouched.
        def blend(a, b, w=0):
            return (a*16+b)*256 + np.rint(255*np.clip(w, 0, 1))

        def ease(v):
            t = np.clip(v, 0, 1)
            return t*t*(3-2*t)

        body = slice(self.start, self.hands[-1].start)
        h = p[body, 2] + (.457 if self.seated else -.260 if self.role == 'boatman' else 0)
        weights[body] = blend(0, 1, ease((h-.895)/.305))
        if not self.seated and self.role != 'boatman':
            skirt = h < .895
            weights[body][skirt] = blend(0, 10, ease((.895-h[skirt])/.65)*ease((h[skirt]-.065)/.125))

        end = self.panel_end
        for side, upper in ((1, 6), (-1, 3)):
            rows, width = self.courses[side]
            # Separate wrist rotation from forearm flexion. The welt, lining
            # and last warp course share precisely the same cuff transform.
            t = np.arange(1, rows+1)/rows
            course = np.where(t < .43, blend(1, upper, ease(t/.43)),
                              np.where(t < .77, blend(upper, upper+1, ease((t-.43)/.34)),
                                       blend(upper+1, upper+2, ease((t-.77)/.23))))
            weights[end-rows*width:end] = np.repeat(course, width)
            end -= rows*width
            weights[self.cuffs[side]] = weights[self.hands[side]] = blend(upper+2, upper+2)

        # Convert only the head to its original portrait space. The neck
        # blends into the collar; hair below the jaw follows its own roots.
        inv = np.asarray(self.neck.inverted(), dtype=np.float32)
        local = np.einsum('ij,nj->ni', inv[:3, :3], p[self.face]) + inv[:3, 3]
        if not np.isfinite(local).all():
            raise ValueError(f'Non-finite facial coordinates on {self.key}')
        x, y, z = local.T
        neck = (x*x+y*y < .0064) & (z < .006)
        face = weights[self.face]
        face[:] = blend(2, 2)
        face[neck] = blend(1, 2, ease((z[neck]+.057)/.063))
        eye = {'bai': .113, 'guest': .120, 'monk': .121}.get(self.role, .1205)
        lid = ease((.020-abs(z-eye))/.014)*ease((.023-abs(abs(x)-.030))/.009)*ease((-y-.060)/.014)
        blink = lid > 0
        face[blink] = blend(2, 11, lid[blink])
        if self.role == 'xu':
            weights[self.face.stop:self.end] = blend(8, 8)
        if self.role == 'boatman':
            # life.boat finishes with the nine-sided sweep (two rings +
            # duplicated cap vertices), fixed pin and four eight-point ribs.
            weights[self.end:self.end+36] = blend(9, 9)
            weights[-32:] = blend(9, 9)
        if self.seated:
            weights = -1-weights
        attr = mesh.attributes.new('_gesture', 'FLOAT', 'POINT')
        attr.data.foreach_set('value', weights)


def bind():
    """Install before building the region; only life actors enter the rig."""
    original = life._figure

    @wraps(original)
    def figure(role, seated):
        key = geo.frames[-1][1]
        if role == 'su' or not key.startswith(('Person_', 'Boat_')):
            return original(role, seated)
        actor = _Actor(key, role, seated)
        actor.build(original)
        _cast[key] = actor

    life._figure = figure


def rig(scene, key):
    """Finish after geo.flush. Export glTF with export_attributes=True."""
    life._figure = life._figure.__wrapped__
    for name, actor in _cast.items():
        actor.weights(scene.objects[name].data)
    _cast.clear()
