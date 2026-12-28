"""Su Di's western parks, from the water's edge to the wooded skyline."""
from math import cos, floor, sin, tau
from random import Random

import numpy as np

import geo


def junction(x, y, z, clearance):
    # Match the buried returns of jinsha._margin in the actual parapet frame.
    # The western apron extends to -310 m and the northern one to +315 m.
    from spring_dike import _JINSHA
    cx, cy, a = _JINSHA
    near = (abs(x-cx) < 400) & (abs(y-cy) < 400)
    dx, dy = x[near]-cx, y[near]-cy
    u, v = dx*cos(a)+dy*sin(a), dy*cos(a)-dx*sin(a)
    gap = np.maximum.reduce([-310-u, u-96, -40-v, v-315])
    # Submerge the entire replacement including its finger pond. Keep a low
    # shoulder tucked just under the turf at the two landward joins, so the
    # coarse triangulation cannot open a channel along the back of the garden.
    t = np.clip((gap+32)/32, 0, 1)
    blend = np.clip(gap/37, 0, 1)
    shoulder = -.88+1.04*t
    z[near] = np.minimum(z[near], shoulder+blend*blend*(3-2*blend)*(z[near]-shoulder))
    clearance[near] = np.minimum(clearance[near], gap)


# Evergreen camphors, lighter spring flush and occasional spreading planes.
_PALETTE = (('leafDark', '#41663e', '#66834a'),
            ('#264935', '#51733f', '#91a557'),
            ('#254b40', '#3a6046', '#658452'),
            ('#364f32', '#607b40', '#9aaa58'))


def _stand(site, variant, yaw, size, edge):
    """An asymmetric overstorey with satellite stools, not a vertical card row."""
    with geo.instance(('SuFringe' if edge else 'SuCopse')+str(variant), site, yaw, size) as first:
        if not first:
            return
        rng = Random(7421+variant+100*edge)
        u = rng.uniform
        dark, mid, sun = _PALETTE[variant % len(_PALETTE)]
        fork = (u(-.7, .7), u(-.6, .6), u(2.3, 3.6))
        geo.rod('#494332', (0, 0, -.83), fork, .39, .24, 7)
        h = u(8, 10.5)
        spread = u(3.1, 4.4)
        for i in range(9):
            angle = 2.4*i+u(-.31, .31)
            reach = spread*(1-i*.085)*u(.79, 1.23)
            tip = (reach*cos(angle), reach*sin(angle), h-3.5+i*.48+u(-.6, .65))
            if i < 4:
                geo.rod('#494332', fork, tip, .155, .042, 5)
            # Steep skirts, flatter sprays on top: leaves remain legible from
            # the rising camera, including the near-vertical part of the arc.
            geo.crown(dark if i < 4 else mid, tip, u(2.62, 3.44), u(1.75, 2.52), angle, .71)
            bud = (tip[0]+.61*cos(angle), tip[1]+.61*sin(angle), tip[2]+1.54)
            geo.crown(mid if i < 5 else sun, bud, u(1.9, 2.64), 1.18, angle+.53, 1.58)
        for i in range(3):
            angle = i*2.1+u(-.61, .61)
            r = u(1.2, 2.6) if edge else u(3.5, 5.8)
            dx, dy = r*cos(angle), r*sin(angle)
            height = u(1, 1.85) if edge else u(2.4, 4.5)
            geo.crown(dark, (dx, dy, height*.84), height+1.04, height, angle, .75)
            geo.crown(mid, (dx+.42, dy, height*1.57), height+.54, .69*height, angle-.6, 1.26)
            if edge:
                rock = u(.45, 1.13)
                geo.ball('#555947', (.74*dx, .74*dy, -.32), (rock, .81*rock, .63*rock), 6, 4)


def _plant(xyz, faces, depth, clearance, park):
    rng = Random(1951)
    x, y, z = xyz.T
    land = (park > 0) & (clearance > 8) & (z > .12)
    # Short, broken edge growth. The mapped 2 m contour is interleaved with
    # the taller trees set back on the 8 m contour and the inland stands.
    for k in np.flatnonzero(land & (depth == 2) & (park >= .5)):
        if rng.random() < .44:
            _stand(tuple(xyz[k]), rng.randrange(16), rng.random()*tau, rng.uniform(.47, .96), True)
        else:
            geo.crown('#344e34', (x[k], y[k], z[k]+1), rng.uniform(1.8, 3.1), 1.57, rng.random()*tau, .86)

    # A random area sample of the actual triangles, not the DEM's staggered
    # vertex lattice. Roots follow each interpolated grade exactly. The small
    # rejection grid keeps the largest neighbours from growing in lockstep.
    # Sample the dry portions of mixed triangles too. In particular, the
    # avenue clearance cuts across the original 19 m and inland contours.
    tri = faces[(land & (depth >= 2))[faces].any(axis=1)]
    a, b, c = xyz[tri].transpose(1, 0, 2)
    ab, ac = b-a, c-a
    area = .5*abs(ab[:, 0]*ac[:, 1]-ab[:, 1]*ac[:, 0])
    sample = np.random.default_rng(3148)
    total = area.sum()
    sampled = tri[sample.choice(len(tri), int(total/16), p=area/total)]
    uv = sample.random((len(sampled), 2))
    flip = uv.sum(axis=1) > 1
    uv[flip] = 1-uv[flip]
    weights = np.column_stack((1-uv.sum(axis=1), uv))
    sites = np.einsum('ij,ijk->ik', weights, xyz[sampled])
    density = np.einsum('ij,ij->i', weights, park[sampled])
    keep = ((sites[:, 2] > .11) & (np.einsum('ij,ij->i', weights, depth[sampled]) > 2)
            & (np.einsum('ij,ij->i', weights, clearance[sampled]) > 6)
            & (sample.random(len(sites)) < density))
    cells = {}
    for k in np.flatnonzero(keep):
        px, py, pz = sites[k]
        cover = density[k]
        i, j = floor(px/8), floor(py/8)
        if any((px-u)**2+(py-v)**2 < 64 for m in range(i-1, i+2) for n in range(j-1, j+2)
               for u, v in cells.get((m, n), ())):
            continue
        cells.setdefault((i, j), []).append((px, py))
        growth = 1.07+.12*sin(.052*px+.021*py)+.09*cos(.089*py-.017*px)
        scale = rng.uniform(.83, 1.23)*growth*(.59+.41*cover)
        _stand((px, py, pz), rng.randrange(32), rng.random()*tau, scale, False)


def landscape(xyz, faces, depth, clearance, park):
    # Only one skin. Below the near trees it is the shaded woodland floor,
    # not another sunlit forest painted over the roots. Ease out under cover.
    near = park[faces].mean(axis=1) > .77
    for mat, selection in (('#314a35', near), ('woodland-spring', ~near)):
        ids, local = np.unique(faces[selection], return_inverse=True)
        points = xyz[ids]
        local = local.reshape(-1, 3)
        if mat.startswith('#'):
            geo.mesh(mat, points.tolist(), local.tolist(), True)
        else:
            # Continuous map projection through steep slopes: no box-projection
            # seams. Vary the footprint with elevation and long contour bends.
            x, y, z = points.T
            uv = np.column_stack((x+.33*z+11*np.sin(y*.019), y+.52*z+13*np.cos(x*.016)))/64
            geo.mapped_mesh(mat, points.tolist(), local.tolist(), uv[local])
    _plant(xyz, faces, depth, clearance, park)


def ridges(xyz, faces, exposed):
    # Keep Xizhao's silhouette below the pagoda. South of the lake the
    # telephoto sees two more crests not exposed from the first crossing.
    rng = Random(8720)
    x, y, z = xyz.T
    south = (y < -650) & (y > -2050) & (abs(x+450) < 630) & (z > 102)
    for k in exposed[~south[exposed]]:
        h = rng.uniform(2.1, 4.4)
        geo.crown('#385448', (x[k], y[k], z[k]+.18*h), rng.uniform(5.1, 9.6), h, rng.random()*tau, .67)
    # The southern mesh spans ~32 m between samples. Break that rhythm with
    # smaller crowns planted on each sloping facet, not at a common height.
    for a, b, c in xyz[faces[south[faces].all(axis=1)]]:
        for j in range(5):
            u, v = rng.random(), rng.random()
            if u+v > 1:
                u, v = 1-u, 1-v
            site = a+u*(b-a)+v*(c-a)
            geo.crown(rng.choice(('#304f46', '#405b50', '#52684e')), site,
                      rng.uniform(6.2, 9.3), rng.uniform(3.1, 5.4), j*2.4, .78)
