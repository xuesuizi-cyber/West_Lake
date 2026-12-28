"""Rebuild the Su Di visitors: python3 art/capture.py <directory of HSRD-100 zips>.

Digital Reality Lab, HSRD-100 (CC BY 4.0), production LOD0, not web proxies.
https://huggingface.co/datasets/digitalrealitylab/HSRD-100/tree/d4d8029fd97e4823573555a5812743d21553693a/data
OBJ has independent position and UV indexing. Keep all faces and texture seams;
rotating 180° about Z brings the captures into the local -Y facing frame.
"""
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

import numpy as np


# Pose and registration point between shoes in the metric capture volume.
SUBJECTS = {
    'HSR0028': ('021', .000, -.020),
    'HSR0040': ('023', .000, -.142),
    'HSR0081': ('010', .052, -.032),
    'HSR0102': ('022', -.070, -.078),
    'HSR0161': ('015', .074, -.102),
}


def geometry(obj, x, y):
    positions = obj.index(b'\nv ')+1
    coords = obj.index(b'\nvt ')+1
    # RealityCapture writes unreferenced RGB samples beside XYZ. The full
    # 16K camera atlas replaces these low-density reconstruction colours.
    p = np.fromstring(obj[positions:coords].replace(b'v ', b''), 'f', sep=' ').reshape(-1, 6)[:, :3].copy()
    p[:, :2] = (x, y)-p[:, :2]
    # The file alternates between UV and face blocks for successive charts.
    # Indices are global, including across the group and material boundaries.
    texcoords, triangles = bytearray(), bytearray()
    for line in obj[coords:].splitlines(keepends=True):
        if line.startswith(b'vt '):
            texcoords.extend(line[3:])
        elif line.startswith(b'f '):
            triangles.extend(line[2:])
    uv = np.fromstring(bytes(texcoords), 'f', sep=' ').reshape(-1, 2)
    raw = bytes(triangles).replace(b'/', b' ')
    idx = np.fromstring(raw, 'i', sep=' ').reshape(-1, 3, 2)-1
    if not (len(idx) == obj.count(b'\nf ') and idx.min() >= 0 and
            idx[:,:,0].max() < len(p) and idx[:,:,1].max() < len(uv)):
        raise ValueError('Invalid scan topology')
    return dict(xyz=p, faces=idx[:,:,0], uv=uv, corners=idx[:,:,1])


def extract(directory):
    root = Path(__file__).resolve().parents[1]
    destination = root/'art/visitors'
    plates = root/'textures/visitors'
    destination.mkdir(exist_ok=True)
    plates.mkdir(exist_ok=True)
    for subject, (pose, x, y) in SUBJECTS.items():
        key = subject+'-Body-'+pose
        with ZipFile(directory/(key+'-Scan-LOD0.zip')) as source:
            obj = source.read(key+'_LOD0.obj')
            arrays = geometry(obj, x, y)
            image = plates/(subject+'.png')
            if subject == 'HSR0161':
                from restore_scan import restore
                restore(directory/(key+'-Scan.zip'), source, obj, arrays, image, (x, y))
            else:
                member = source.getinfo(key+'_LOD0_u0_v0_diffuse.png')
                if not image.exists() or image.stat().st_size != member.file_size:
                    with source.open(member) as data, image.open('wb') as dst:
                        shutil.copyfileobj(data, dst)
            np.savez_compressed(destination/(subject+'.npz'), **arrays)
            print(key, len(arrays['xyz']), 'vertices,', len(arrays['faces']), 'faces', flush=True)


if __name__ == '__main__':
    extract(Path(sys.argv[1]))
