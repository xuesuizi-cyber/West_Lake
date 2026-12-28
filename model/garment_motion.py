"""Contact correctives on the moving street performers, in the pelvis frame."""
from math import atan2
import numpy as np


def _ease(t):
    t = np.clip(t,0,1)
    return t*t*(3-2*t)


def _points(mesh):
    p = np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',p.ravel())
    return p


class Tunic:
    """Side vents let the front and back laps ride separately over each leg.

    The load is measured from the IK solution, including crouches and slopes,
    rather than inferred from a particular frame or a repeated walking phase.
    """
    def __init__(self, body):
        obj = body.obj
        mesh = obj.data
        p = _points(mesh)
        x, y, z = p.T
        # The vent lies on the outseam. Share the centre seam over the two
        # knees so rear and front folds never crack when the feet exchange.
        below = _ease((.082-z)/.24)
        side = np.clip(.5+x/.204,0,1)
        self.tracks = []
        obj.shape_key_add(name='Basis')
        for label,share in (('L',1-side),('R',side)):
            panel = below*(.22+.78*share)*np.where(y<0,1.,-1.).astype('f')
            mesh.attributes.new('_panel'+label.lower(),'FLOAT','POINT').data.foreach_set('value',panel)
            pair = []
            for sign,part in ((1,'Front'),(-1,'Back')):
                key = obj.shape_key_add(name=part+'.'+label,from_mix=False)
                fall = np.maximum(0,panel*sign)
                points = p.copy()
                points[:,0] += x*.18*fall
                points[:,1] -= .146*sign*fall
                points[:,2] += .136*fall
                key.data.foreach_set('co',points.ravel())
                values = []
                body.shapes.append((key.path_from_id('value'),None,values))
                pair.append(values)
            self.tracks.append(pair)

    def follow(self, frame, i, knee):
        # Express the knee relative to the tilted ribcage. A small standing
        # bend consumes slack before it lifts the facing at all.
        angle = atan2(-knee.y,-knee.z)
        for sign, track in zip((1,-1), self.tracks[i]):
            amount = min(1,max(0,(sign*angle-.10)/.92))
            track.extend((frame,amount))


def fit_hem(obj, planes):
    """Fit a continuous rolled hem to the full range of performed poses.

    Each plane is the bridge tangent in the garment frame. On the convex
    arch this conservatively bounds the true surface including at the heels.
    Carry the clearance up the seams, keeping the motion of the cloth solve.
    """
    mesh = obj.data
    p = _points(mesh)
    u = np.empty(len(p),'f')
    mesh.attributes['_weft'].data.foreach_get('value',u)
    active = (u>=0)&(p[:,2]<-.57)
    edge = active&(p[:,2]<-.81)
    columns = 104
    bins = np.floor(u[edge]).astype(int)%columns
    limits = np.asarray(planes,'f')
    tips = p[edge]
    # Bound the contact envelope at the cut edge; distribute load through
    # every course of the border so the folded layers retain their separation.
    distance = np.einsum('ij,kj->ik',tips,limits[:,:3])+limits[:,3]
    deficit = np.zeros(columns,'f')
    np.maximum.at(deficit,bins,.028-distance.min(axis=1))
    lift = np.maximum.reduce([np.roll(deficit,i)-.0017*abs(i) for i in range(-12,13)])
    raise_z = np.interp(u[active],np.arange(columns)+.5,lift,period=columns)
    p[active,2] += raise_z*_ease((-.57-p[active,2])/.215)
    mesh.vertices.foreach_set('co',p.ravel())
    mesh.update()
