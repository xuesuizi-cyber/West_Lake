"""Bathymetric lip, wooded lake banks and the ridges behind West Lake."""
from math import cos, pi, radians, sin, tau
from pathlib import Path
from random import Random
import json

import numpy as np

import geo


ART = Path(__file__).resolve().parents[1] / 'art'
LAKE = 10.0  # Terrarium datum on the open water


def _ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def _weights(t):
    # Cardinal cubic through the pixel centres, not the Terrarium tile corners.
    return (-.5*t*(1-t)**2, 1-t*t*(2.5-1.5*t),
            .5*t*(1+t*(4-3*t)), -.5*t*t*(1-t))


def _elevation(lon, lat, peaks):
    dem = np.load(ART/'elevation.npy')
    x = ((lon+180)/360*4096-3414)*256-.5
    y = ((1-np.arcsinh(np.tan(np.radians(lat)))/pi)*2048-1685)*256-.5
    # Nan Gaofeng's highest DEM pixel is just north of the survey point.
    # Locally register the raster to the two summits, retaining the flanks.
    corrections = []
    summit = np.zeros_like(x)
    for east, north, level in peaks:
        p = np.argmin((lon-east)**2+(lat-north)**2)
        i, j = round(x[p]), round(y[p])
        patch = dem[j-3:j+4, i-3:i+4]
        v, u = np.unravel_index(patch.argmax(), patch.shape)
        d2 = (x-x[p])**2+(y-y[p])**2
        weight = np.exp(-d2/32)
        summit += weight
        x += (i+u-3-x[p])*weight
        y += (j+v-3-y[p])*weight
        corrections.append((level-patch[v,u])*weight)
    i, j = x.astype(int), y.astype(int)
    wx, wy = _weights(x-i), _weights(y-j)
    height = sum(corrections)
    for dv, b in enumerate(wy, -1):
        for du, a in enumerate(wx, -1):
            height += a*b*dem[j+dv,i+du]
    return height-LAKE, summit


def _clearance(key, x, y, east, north):
    """Signed distance from authored water and foundations, in local metres."""
    if key == 'su':
        # Leave a clear bed along the full curved route; the period dike has
        # its own retaining walls, surfaces and crossing approaches.
        edge = np.interp(y, [-180, 0, 180, 310, 800, 1580, 2170, 2430],
                         [-58, -47, -51, -79, -123, -112, -52, -47])
        avenue = np.maximum.reduce([edge-x, x-48, -174-y, y-2597])
        harbour = np.hypot((x+24)*.88, (y+157)*.87)-34
        return np.minimum(avenue, harbour)
    if key == 'pools':
        # The authored Xiao Yingzhou includes its own embankments, ponds and
        # crossings. Remove the measured island in map space, before rotation.
        return np.hypot(east-174, north-919)-246
    if key == 'snow':
        bai = np.maximum.reduce([-x-965, x-140, y-23, np.maximum(-115,.19*x-32)-y])
        bay = np.maximum.reduce([-x-155, x-150, -y-265, y-24])
        return np.minimum.reduce([bai, np.hypot(x, y)-63, bay])
    if key == 'leifeng':
        # Let the unbuilt rear and side margins meet the foot of Xizhao Hill.
        sunset = np.maximum.reduce([abs(x+5)-263+23*np.sin(.017*y),
                                    y-281-21*np.cos(.027*x), -y-87+.0006*x*x])
        changqiao = np.maximum.reduce([abs(x+5)-105, -y-374, y-40])
        return np.minimum(sunset,changqiao)
    if key == 'nanping':
        return np.hypot(x*.83, (y-53)*1.13)-99
    if key == 'willow':
        return np.hypot((x-48)*.76, y-28)-92
    if key == 'moon':
        return np.hypot(x+2, (y-9)*.83)-41
    if key == 'lotus':
        # Leave a navigable channel to the south-east, below the line of
        # sight from the lotus basin past the nearer bank towards Leifeng.
        channel = np.maximum(abs(y-1.6-.216*x)-22, np.maximum(-x, x-323))
        return np.minimum(np.hypot(x*.83, y-8)-50,channel)
    raise ValueError(key)


def _grove(site, variant, palette, snow, angle, scale):
    """Linked clumps for nearer shores: branch forks, understorey and scree."""
    with geo.instance(f'BankGrove{variant}', site, angle, scale) as first:
        if not first:
            return
        rng = Random(1701+variant)
        h = rng.uniform(5.4, 9.8)
        lean = rng.uniform(-1.1, 1.1)
        wood = '#433e34'
        fork = (lean, 0, h*.42)
        geo.rod(wood, (0,0,-1.2), fork, .32, .19, 6)
        for side in (-1, 1):
            tip = (lean+side*rng.uniform(1.2,2.6), rng.uniform(-1,1), h*rng.uniform(.72,1))
            geo.rod(wood, fork, tip, .18, .055, 5)
            geo.crown(rng.choice(palette), tip, rng.uniform(3.3,5.2), h*.54, side)
        geo.crown(rng.choice(palette), (lean,0,h*1.1), 4.6, h*.5, .6)
        geo.crown(palette[0], (-.8,.9,1.35), 3.7, 2.5, 1.3)
        for _ in range(3):
            r = rng.uniform(.55,1.4)
            geo.ball('#c4ced0' if snow else '#555945',
                     (rng.uniform(-2,2), rng.uniform(-2,2), -.3), (r, .84*r, .76*r), 6, 4)


def _woods(key, xyz, depth, clearance, park=None):
    snow = key == 'snow'
    palette = (('#788986','#9cabab','#bac6c9','#d6dede') if snow else
               ('#294433','#41583c','#50633e','#637044'))
    x, y, z = xyz.T
    # Also cover the western Su panorama and the full authored promenade.
    if key == 'su':
        distance = np.hypot(x, y-np.clip(y, 0, 2617))
    else:
        distance = np.hypot(x, y)
    land = (z > .15) & (clearance > 8)
    if park is not None:
        # The western grove includes its own waterline and understorey.
        land &= park < .5
    if key=='lotus':
        land &= ~((x>18)&(x<510)&(abs(y-1.6-.216*x)<8+.089*x))
    rng = Random(8933)
    shrubs = palette[:2]
    # Rows at different offsets follow the bank's own geometry. Staggered
    # heights expose occasional bare stone at the foot of the taller wood.
    for k in np.flatnonzero(land & (depth <= 19)):
        d = depth[k]
        if d == 2 and distance[k] < 435 and rng.random() < .57:
            _grove(tuple(xyz[k]), rng.randrange(16), palette, snow,
                   rng.random()*tau, rng.uniform(.69,1.2))
            continue
        if rng.random() < (.57 if d == 2 else .22):
            continue
        h = rng.uniform(1.6,3.8) if d == 2 else rng.uniform(4.4,8.3)
        w = h*rng.uniform(.69,1.32)
        center = (x[k]+rng.uniform(-1,1), y[k]+rng.uniform(-1,1), z[k]+.72*h)
        geo.crown(rng.choice(shrubs if d == 2 else palette), center, w, h, rng.random()*tau)

    # Accumulate the projected skyline in successive depth bands. Include
    # intermediate crests, not just the highest mountain on each sight line.
    dx, dy = (x+125, y-460) if key == 'su' else (x,y)
    radius = np.hypot(dx,dy)
    hills = np.flatnonzero(land & (depth > 19) & (z > 14) & (radius < 6700))
    sector = ((np.arctan2(dy[hills], dx[hills])/tau+.5)*720).astype(int) % 720
    band = (radius[hills]/120).astype(int)
    skyline = np.zeros((56,720))
    slope = z[hills]/radius[hills]
    np.maximum.at(skyline, (band,sector), slope)
    skyline = np.maximum.accumulate(skyline, axis=0)
    exposed = slope >= skyline[band,sector]*.94
    if key == 'su':
        return hills[exposed]
    for k in hills[exposed]:
        h = rng.uniform(3.1,6.9)
        geo.crown(rng.choice(palette), (x[k],y[k],z[k]+.19*h),
                  rng.uniform(6,12), h, rng.random()*tau)


def horizon(key, record, north, tower):
    data = json.loads((ART/'shore.json').read_text())
    east, northing = (np.asarray(data.pop('en_cm'), dtype=float)*.01).T
    depth = np.asarray(data.pop('shore_dm'))*.1
    faces = np.asarray(data.pop('faces'), dtype=np.int32)
    lon0, lat0 = data['origin']
    lon = lon0+east/(111320*cos(radians(lat0)))
    lat = lat0+northing/110900
    level, summit = _elevation(lon, lat, data['summits'])
    u = (lon-record['lon'])*111320*cos(radians(record['lat']))
    v = (lat-record['lat'])*110900
    a = radians(north)
    x, y = cos(a)*u+sin(a)*v, cos(a)*v-sin(a)*u
    clearance = _clearance(key, x, y, east, northing)
    # Bench the bank above the water and grade the noisy DEM into it before
    # adding the continuous crown layer. Keep the two summit elevations intact.
    rng = np.random.default_rng(2347)
    rough = rng.uniform(-1,1,len(x))
    lip = np.interp(depth, [-1.5,0,2,8,19], [-1.25,-.04,.61,1.09,1.52])
    canopy = 6.4+1.8*np.sin(east*.047)*np.cos(northing*.038)+2.1*rough
    z = lip+.14*rough*_ease(depth/2)
    z += _ease((depth-5)/74)*(np.maximum(0,level-1.5)+canopy)
    park = None
    if key == 'su':
        import backwoods
        # The flight sees both the top and the edge of these trees. Remove
        # their surrogate canopy from the DEM as individual crowns take over.
        radius = np.hypot(x, 2*(y-np.clip(y, 90, 2350)))
        park = _ease(-x/85)*_ease((665-radius)/265)
        floor = np.minimum(lip, .95)+.09*rough*_ease(depth/2)
        floor += _ease((depth-12)/116)*np.maximum(0, level-3)
        z += park*(floor-z)
    z += summit*(level-z)
    z = -1.25+(z+1.25)*_ease(clearance/47)
    if key == 'su':
        backwoods.junction(x, y, z, clearance)
    if tower:
        reach=np.hypot(x-tower[0],y-tower[1])
        z=26.5+(z-26.5)*_ease((reach-40)/46)
        clearance=np.minimum(clearance,reach-31)
    xyz = np.column_stack((x,y,z))
    # Only the submerged interior is redundant. Retain every crossing face
    # and its complete below-water edge at the lake and the local cutaways.
    faces = faces[(z[faces] > -.25).any(axis=1)]
    season='winter' if key=='snow' else 'autumn' if key in ('leifeng','nanping','moon') else 'spring'
    if key == 'su':
        backwoods.landscape(xyz, faces, depth, clearance, park)
    else:
        geo.mesh('woodland-'+season, xyz.tolist(), faces.tolist(), True)
    exposed = _woods(key, xyz, depth, clearance, park)
    if key == 'su':
        backwoods.ridges(xyz, faces, exposed)
