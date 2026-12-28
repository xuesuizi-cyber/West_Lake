"""Offline: python art/shore.py /tmp/lake.osm (OSM full relation 2308774).

Requires NumPy, SciPy and Shapely 2. Only metric geometry is retained. The
OSM attribution for this derived data is shared with the lake map.
"""
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial import Delaunay, cKDTree
import shapely as shp


ORIGIN = (120.1386832, 30.2329551)
SCALE = (111320 * math.cos(math.radians(ORIGIN[1])), 110900)
SUMMITS = [(120.1175872, 30.2240207, 257), (120.0920867, 30.2479298, 313)]


def shoreline(source):
    root = ET.parse(source).getroot()
    relation = root.find("relation[@id='2308774']")
    nodes = {n.get('id'): ((float(n.get('lon')) - ORIGIN[0]) * SCALE[0],
                           (float(n.get('lat')) - ORIGIN[1]) * SCALE[1])
             for n in root.iter('node')}
    ways = {w.get('id'): w for w in root.iter('way')}
    rings = []
    for role in ('outer', 'inner'):
        lines = [shp.LineString([nodes[n.get('ref')] for n in ways[m.get('ref')].iter('nd')])
                 for m in relation.findall(f"member[@role='{role}']")]
        polygons, cuts, dangles, invalid = shp.polygonize_full(lines)
        if not all(edge.is_empty for edge in (cuts, dangles, invalid)):
            raise ValueError('Incomplete lake boundary')
        rings.extend(shp.Polygon(p.exterior) for p in polygons.geoms)
    # Little Yingzhou contains a second water polygon, itself containing
    # another island. A single outer-minus-inners operation fills its ponds.
    water = shp.Polygon()
    for ring in rings:
        water = water.symmetric_difference(ring)
    return water.simplify(.35)


def terrain(water):
    rng = np.random.default_rng(4082)
    shp.prepare(water)
    boundary = water.boundary.segmentize(5)
    tree = cKDTree(shp.get_coordinates(boundary))
    rows = []

    def append(xy, distance):
        rows.append(np.column_stack((xy, np.broadcast_to(distance, len(xy)))))

    # Negative distances lie under water. Retain submerged triangles too:
    # shared vertices at the banks avoid cracks even at narrow bridge gaps.
    append(shp.get_coordinates(boundary), 0)
    for depth, spacing in ((-1.5, 6), (2, 6), (8, 9), (19, 14)):
        # A positive bank elevation belongs OUTSIDE the water polygon. The
        # innermost Delaunay edges must all be below the lake plane.
        contour = water.buffer(depth, quad_segs=3).simplify(.45)
        append(shp.get_coordinates(contour.boundary.segmentize(spacing)), depth)

    # An irregular Delaunay net follows the DEM spacing in the west; reduce
    # density on the flat eastern plain and far beyond the visible ridges.
    peaks = (np.asarray(SUMMITS)[:, :2] - ORIGIN) * SCALE
    append(peaks, tree.query(peaks)[0])
    for step, extent, lower in ((15, 2450, 25), (32, 5600, 95), (66, 7300, 95)):
        grid = np.arange(-extent, extent + 1, step)
        xy = np.stack(np.meshgrid(grid, grid), axis=-1).reshape(-1, 2)
        xy = xy + rng.uniform(-.33, .33, xy.shape) * step + [0, 1250]
        if step != 15:
            dense = (xy[:, 0] < 2450) & (np.hypot(xy[:, 0], xy[:, 1]-1250) < 5500)
            xy = xy[dense if step == 32 else ~dense]
        distance = tree.query(xy, distance_upper_bound=121)[0]
        keep = (distance >= lower) & ~shp.contains_xy(water, *xy.T)
        if step == 15:
            keep &= distance < 95
        append(xy[keep], np.minimum(distance[keep], 120))
    # Sub-metre coordinates, without metadata or any Blender dependencies.
    samples = np.vstack(rows)
    en, indices = np.unique(np.rint(samples[:, :2] * 100).astype(np.int32),
                            axis=0, return_index=True)
    depth = np.rint(samples[indices, 2] * 10).astype(np.int32)
    net = Delaunay(en)
    return dict(origin=ORIGIN, summits=SUMMITS, en_cm=en.tolist(),
                shore_dm=depth.tolist(), faces=net.simplices.tolist())


if __name__ == '__main__':
    outline=Path(__file__).with_name('water.geojson')
    if len(sys.argv)>1:
        water=shoreline(sys.argv[1])
        outline.write_text(shp.to_geojson(water))
    else:
        water=shp.from_geojson(outline.read_text())
    data = terrain(water)
    with Path(__file__).with_suffix('.json').open('w') as out:
        json.dump(data, out, separators=(',', ':'))
    print(f"{len(data['en_cm']):,} sites; {len(data['faces']):,} triangles")
