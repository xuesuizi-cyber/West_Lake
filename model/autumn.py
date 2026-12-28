"""Xizhao Hill from the lake and the encounter in the legend of the White Snake."""
from math import cos, sin, tau, pi, hypot
from random import Random

from geo import crown, instance, mesh, rod
from architecture import pagoda
from flora import tree
from life import boat
import sunset, shuangtou, xiying


def _ramp(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


def _land(nx, ny, point, mat='grassDark'):
    verts = [point(i/nx, j/ny) for j in range(ny+1) for i in range(nx+1)]
    faces = []
    for j in range(ny):
        for i in range(nx):
            k = j*(nx+1)+i
            faces.append((k, k+1, k+nx+2, k+nx+1))
    mesh(mat, verts, faces, True)


def _mass(rng, mat, center, axes, profile, n, smooth):
    # Uneven strata; the same angular fractures continue over neighbouring levels.
    x, y, z = center
    a, b, c = axes
    radii = [rng.uniform(.74, 1.15) for _ in range(n)]
    verts, faces = [], []
    for j, (h, r) in enumerate(profile):
        for i in range(n):
            t = tau*(i+rng.uniform(-.1,.1))/n
            s = r*radii[i]*rng.uniform(.89, 1.12)
            verts.append((x+a*(cos(t)*s+.14*h), y+b*sin(t)*s, z+c*(h+rng.uniform(-.09,.09))))
            if j:
                k, m = j*n+i, j*n+(i+1)%n
                faces.append((k-n, m-n, m, k))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(verts)-n,len(verts)))))
    mesh(mat, verts, faces, smooth)


def _rock(rng, x, y, z, radius, tall=False, wet=False):
    variant = rng.randrange(4)
    with instance(f'Scree_{variant}_{tall}_{wet}', (x,y,z), rng.random()*tau, radius) as make:
        if make:
            height = rng.uniform(1.35,2.1) if tall else rng.uniform(.4,.8)
            mat = 'wetStone' if wet else ('stone','darkStone','stone','darkStone')[variant]
            _mass(rng, mat, (0,0,0), (1,.72,height),
                  [(-.92,.66),(-.22,1),(.53,.92),(.85,.62),(1,.3)], 8, False)


def _grove(rng, x, y, z, size, warm):
    # Distant stands share compound crowns rather than repeating near-field leaf geometry.
    variant = rng.randrange(4)
    with instance(f'XizhaoGrove_{warm}_{variant}', (x,y,z), rng.random()*tau, size) as make:
        if not make:
            return
        palette = (('maple','#ad602b','#cf8a38'), ('#a87831','mapleGold','#b24c24')) if warm else (
            ('leafDark','leaf','#657039'), ('#384b2d','#455736','#767633'))
        dark, middle, light = palette[variant%2]
        rod('bark', (0,0,-.22), (.04,0,.68), .044,.021,5)
        for i in range(9):
            t = i*2.4
            height = .42+.058*i
            spread = rng.uniform(.22,.35)*(1-.09*i)
            center = spread*cos(t), spread*sin(t), height
            if i < 4:
                rod('bark', (0,0,.21), center, .022,.009,4)
            r = rng.uniform(.22,.33)
            mat = dark if i < 3 else middle if i < 7 else light
            crown(mat,center,r*1.48,r*1.33,t,tilt=.52)


def _reeds(rng, x, y, scale):
    with instance('ReedSpikes'+str(rng.randrange(3)), (x,y,-.09), rng.random()*tau, scale) as make:
        if not make:
            return
        for i in range(32):
            u, v = rng.uniform(-.32,.32), rng.uniform(-.33,.33)
            t, h = rng.random()*tau, rng.uniform(.53,1.27)
            dx, dy = .22*cos(t), .22*sin(t)
            if i%5 == 0:
                top = u+dx,v+dy,h+.2
                rod('reed',(u,v,0),top,.009,.005,4)
                rod('#905328',top,(u+dx*1.16,v+dy*1.16,h+.39),.023,.012,5)
            else:
                verts = [(u,v,0),(u+dx*.32-dy*.1,v+dy*.32+dx*.1,h*.7),
                         (u+dx*1.75,v+dy*1.75,h),(u+dx*.32+dy*.1,v+dy*.32-dx*.1,h*.7)]
                mesh(rng.choice(('reed','grassLight','#ae843c')), verts, [(0,1,3),(1,2,3)])


def _xizhao(rng):
    def coast(x):
        return 103+9*sin(x*.049)+5*sin(x*.092)-.103*abs(x)

    def height(x, y):
        d = hypot((x+25)*.79,y-208)
        undulation = sin(.048*x+.038*y)+.62*sin(.14*x-.071*y)+.3*sin(.24*y+.082*x)
        lower = 4+.026*(y-120)+1.9*undulation
        slope = _ramp((d-36)/(77+7*undulation))
        return min(26.5+(lower-26.5)*slope, (y-coast(x))*.53)

    def point(u,v):
        x = 640*u-320
        y = coast(x)-9+v*278
        return x,y,height(x,y)

    _land(96,44,point)
    pagoda(-25,208,26.5,lit=True)
    for j in range(15):
        for i in range(56):
            x = (i-28)*10+rng.uniform(-4,4)
            y = coast(x)+4+j*8+rng.uniform(-2.6,2.6)
            if hypot((x+25)*.79,y-208) < 36 or (j>5 and abs(x)>165):
                continue
            if -92<x<98 and j==0 and i%3 == 1:
                tree(x,y,height(x,y)-.14,'pine' if i%2 else 'maple',rng.uniform(1.1,1.7))
            else:
                warm = .65*sin(.042*x+.07*y)+.4*cos(.1*x)+rng.random() > .9
                _grove(rng,x,y,height(x,y)-.4,rng.uniform(6.4,12.7),warm)
    for _ in range(120):
        x = rng.uniform(-156,147)
        _rock(rng,x,coast(x)+rng.uniform(-1.4,1),-.12,rng.uniform(.8,3.5),wet=True)


# Long Bridge Park, looking back towards the west-southwest. The two long
# lenses share the line of the spire, separated by the sill of the little bay.
FORK=((-14,-346.96,2.24),(-25,208,56.57),15.8)
BRIDGE=((-22.13,-342,4.27),(-25,208,25.5),28)
UMBRELLA=((-18.803,-326.179,5.29),(-20.063,-318.901,2.78),28)
EAVES=((20.38,-344.48,2.24),(21.83,-314,5.614),22.7)
GLOW=((-22.3,-228.4,2.87),(-23.8,208,38),17.1)
LAKE=((-47.9,-284,1.63),(-5.3,208,20.6),44.1)


def leifeng():
    rng=Random(976)
    _xizhao(rng)
    sunset.garden()
    shuangtou.build()
    xiying.build()
    for x,size in ((-57,.62),(-47,.73),(-31,1.19),(-5,.92),(8,.62)):
        for i in range(12):
            _reeds(rng,x+rng.uniform(-1.45,1.51),rng.uniform(-343.24,-342.66),size*rng.uniform(.62,1.21))
    for x,y,yaw in ((-58.7,-156.1,1.3),(-36.28,-258.7,-.24),(-8.24,-177.4,-1.06),
                    (-2.13,-93.6,.31),(35.3,-34,-.63),(-49.7,36,.27)):
        boat(x,y,yaw)
    return [
        FORK,
        ((-13.986,-346.805,2.261),(-25,208,56.79),15.87),
        ((-14.011,-346.438,2.285),(-25,208,55.71),16.22),
        ((-14.042,-345.64,2.347),(-25,208,54.74),16.49),
        ((-14.065,-344.452,2.486),(-24.5,208,54.26),16.81),
        ((-19.742,-328.9,5.18),(-20.39,-318.8,2.87),31.15),
        UMBRELLA,
        ((-17.343,-326.48,5.061),(-20.024,-318.78,2.859),28.2),
        ((-23.46,-341.05,3.59),(-24.8,208,25.8),26.5),
        BRIDGE,
        ((-21.48,-342.54,4.45),(-24,208,27.7),27.1),
        EAVES,
        ((22.147,-344.11,2.20),(22.67,-314,5.57),24.1),
        ((-18.1,-230.2,2.91),(-23.1,208,37.76),17.49),
        GLOW,
        ((-28.61,-230.11,2.68),(-25,208,36.97),17.46),
        ((-43.9,-252.53,2.13),(-20.93,208,29.07),28.6),
        LAKE,
        ((-49.23,-287.49,1.5),(-3.43,208,18.36),45.42),
    ]
