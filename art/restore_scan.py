"""Restore HSR0161's absent u1_v0 from its registered 5M-face camera scan.

Run python3 art/restore_scan.py <HSR0161-Body-015-Scan.zip> with the LOD0
archive beside it. Requires numpy, opencv-python and libigl 2.6.3.
"""
from heapq import heappop, heappush
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import cv2
import igl
import numpy as np

SIZE = 8192
KEY = 'HSR0161-Body-015'


def diffuse(source, name):
    data = source.read(name + '_diffuse.png')
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image.shape != (SIZE, SIZE, 3):
        raise ValueError('Unexpected scan resolution')
    return image


def reference(obj, origin, height):
    # The dense OBJ has normals and three indices per corner, unlike LOD0.
    start = obj.index(b'\nv ')
    xyz = np.fromstring(obj[start:obj.index(b'\nvn ')].replace(b'v ', b''),
                        dtype=np.float64, sep=' ').reshape(-1, 3)
    xyz[:, :2] = origin - xyz[:, :2]
    charts, faces = [], []
    blocks = re.compile(rb'(?:vt [^\n]+\n)+|(?:f [^\n]+\n)+')
    for block in blocks.finditer(obj, obj.index(b'\nvt ')):
        lines = block[0]
        if lines.startswith(b'vt '):
            charts.append(np.fromstring(lines.replace(b'vt ', b''), dtype='f', sep=' ').reshape(-1, 2))
        else:
            indices = np.fromstring(lines.replace(b'f ', b'').replace(b'/', b' '),
                                    dtype='i', sep=' ').reshape(-1, 3, 3) - 1
            # Only retain the region containing the missing material, plus
            # a centimetre above it so no nearest point hits a cropped edge.
            keep = xyz[indices[:, :, 0], 2].min(axis=1) <= height + .01
            if keep.any():
                faces.append(indices[keep, :, :2])
    ids = np.concatenate(faces)
    uv = np.concatenate(charts)
    uv[:, 1] = 1 - uv[:, 1]
    return xyz, ids[:, :, 0].astype(np.int64), uv[ids[:, :, 1]] * SIZE - .5


def texels(triangles, positions):
    """Rasterize the missing tile at pixel centres in its original UV frame."""
    for start in range(0, len(triangles), 1024):
        t = triangles[start:start + 1024] - .5
        low = np.ceil(t.min(axis=1)).astype(int)
        high = np.floor(t.max(axis=1)).astype(int) + 1
        width, height = (high - low).T
        count = width * height
        face = np.repeat(np.arange(len(t)), count)
        offset = np.arange(len(face)) - np.repeat(count.cumsum() - count, count)
        x = low[face, 0] + offset % width[face]
        y = low[face, 1] + offset // width[face]
        a, b, c = t.transpose(1, 0, 2)
        u, v = (b - a)[face], (c - a)[face]
        dx, dy = x - a[face, 0], y - a[face, 1]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        i = (dx * v[:, 1] - dy * v[:, 0]) / det
        j = (dy * u[:, 0] - dx * u[:, 1]) / det
        inside = (i >= 0) & (j >= 0) & (i + j <= 1)
        weights = np.stack((1 - i[inside] - j[inside], i[inside], j[inside]), axis=1)
        yield y[inside], x[inside], np.einsum('ij,ijk->ik', weights, positions[start + face[inside]])


def bake(source, origin, triangles, positions):
    xyz, faces, uv = reference(source.read(KEY + '.obj'), origin, positions[:, :, 2].max())
    image = diffuse(source, KEY + '_u0_v0')
    tree = igl.AABB()
    tree.init(xyz, faces)
    shape = (int(np.ceil(triangles[:, :, 1].max())), SIZE)
    empty = np.ones(shape, np.uint8)
    result = np.empty((*shape, 3), np.uint8)
    for y, x, points in texels(triangles, positions):
        _, ids, closest = tree.squared_distance(xyz, faces, points)
        a, b, c = xyz[faces[ids]].transpose(1, 0, 2)
        weights = igl.barycentric_coordinates(closest, a, b, c)
        pixels = np.einsum('ij,ijk->ik', weights, uv[ids]).astype('f')
        # OpenCV's remap dimensions are signed shorts.
        grid = np.pad(pixels, ((0, -len(pixels) % 512), (0, 0))).reshape(-1, 512, 2)
        result[y, x] = cv2.remap(image, grid, None, cv2.INTER_CUBIC).reshape(-1, 3)[:len(y)]
        empty[y, x] = 0
    # Extrude the camera colour into chart margins before cutting any patches.
    _, labels = cv2.distanceTransformWithLabels(empty, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    return result[empty == 0][labels - 1]


def patches(occupied, triangles):
    # Split only as required to fit unoccupied space. Integer translations
    # divisible by four keep identical sample footprints through the 2K mip.
    padded = cv2.dilate(occupied, np.ones((13, 13), np.uint8))
    free = (cv2.resize(padded, (SIZE // 4, SIZE // 4), interpolation=cv2.INTER_AREA) == 0).astype('B')
    free[[0, -1], :] = free[:, [0, -1]] = 0
    pending = []
    centers = triangles.mean(axis=1)

    def queue(rows):
        uv = triangles[rows]
        low = np.floor(uv.min(axis=(0, 1)) / 4).astype(int) - 1
        high = np.ceil(uv.max(axis=(0, 1)) / 4).astype(int) + 1
        w, h = high - low
        heappush(pending, (-w * h, rows[0], low, w, h, rows))

    queue(np.arange(len(triangles)))
    while pending:
        _, _, low, w, h, rows = heappop(pending)
        if max(w, h) <= len(free) - 2:
            fits = cv2.erode(free, np.ones((h, w), np.uint8), anchor=(0, 0),
                             borderType=cv2.BORDER_CONSTANT, borderValue=0)
            _, ok, _, (x, y) = cv2.minMaxLoc(fits)
            if ok:
                free[y:y + h, x:x + w] = 0
                yield rows, low * 4, np.array((x, y)) * 4, w * 4, h * 4
                continue
        values = centers[rows, int(h > w)]
        split = values < (values.max() + values.min()) / 2
        if not split.any():
            raise ValueError('Cannot pack missing scan tile at native density')
        queue(rows[split])
        queue(rows[~split])


def restore(archive, source, obj, mesh, image, origin):
    # Both OBJ materials use local [0,1] UVs. Painting the shin in place would
    # overwrite the sweater, coat and hat on the only supplied LOD0 plate.
    switch = obj.index(b'\nusemtl HSR0161-Body-015_LOD0_u1_v0')
    first = obj.count(b'\nf ', 0, switch)
    uv, corners = mesh['uv'], mesh['corners']
    missing = corners[first:]
    if np.intersect1d(corners[:first], missing).size:
        raise ValueError('Unexpected UV sharing between materials')
    triangles = uv[missing] * SIZE
    with ZipFile(archive) as dense:
        tile = bake(dense, origin, triangles, mesh['xyz'][mesh['faces'][first:]])
    atlas = diffuse(source, KEY + '_LOD0_u0_v0')
    occupied = np.zeros((SIZE, SIZE), np.uint8)
    for face in np.rint((uv[corners[:first]] * SIZE - .5) * 16).astype('i'):
        cv2.fillConvexPoly(occupied, face, 255, shift=4)
    tile = cv2.copyMakeBorder(tile, 4, 8, 4, 8, cv2.BORDER_REPLICATE)
    assigned = np.zeros(len(uv), bool)
    extra = []
    next_id = len(uv)
    for rows, low, dest, w, h in patches(occupied, triangles):
        u, v = low + 4
        x, y = dest
        atlas[::-1][y:y + h, x:x + w] = tile[v:v + h, u:u + w]
        # Only duplicate UV entries across cuts. Geometry indices never change.
        ids, indices, inverse = np.unique(missing[rows].ravel(), return_index=True, return_inverse=True)
        values = triangles[rows].reshape(-1, 2)[indices]
        values += dest - low
        values /= SIZE
        reused = assigned[ids]
        uv[ids[~reused]] = values[~reused]
        assigned[ids] = True
        extra.append(values[reused])
        ids[reused] = np.arange(next_id, next_id + len(extra[-1]))
        next_id += len(extra[-1])
        missing[rows] = ids[inverse].reshape(-1, 3)
    mesh['uv'] = np.concatenate([uv, *extra])
    if not cv2.imwrite(str(image), atlas, [cv2.IMWRITE_PNG_COMPRESSION, 6]):
        raise OSError(f'Cannot write {image}')


if __name__ == '__main__':
    from capture import SUBJECTS, geometry

    archive = Path(sys.argv[1])
    root = Path(__file__).resolve().parents[1]
    _, x, y = SUBJECTS['HSR0161']
    with ZipFile(archive.with_name(KEY + '-Scan-LOD0.zip')) as source:
        obj = source.read(KEY + '_LOD0.obj')
        mesh = geometry(obj, x, y)
        restore(archive, source, obj, mesh, root/'textures/visitors/HSR0161.png', (x, y))
        np.savez_compressed(root/'art/visitors/HSR0161.npz', **mesh)
