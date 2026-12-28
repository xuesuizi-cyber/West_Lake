"""Bake short-range contact shading for the disposable web export only."""
from collections import defaultdict
from ctypes import CDLL, c_int
from functools import cache
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import bpy
import numpy as np


@cache
def _integrator():
    source = Path(__file__).with_suffix('.cpp')
    with TemporaryDirectory() as directory:
        library = Path(directory) / 'occlusion.so'
        run(['clang++', '-O3', '-ffast-math', '-std=c++17', '-shared', '-fPIC', '-pthread',
             str(source), '-o', str(library)], check=True)
        integrate = CDLL(str(library)).integrate
    floats = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    integers = np.ctypeslib.ndpointer(np.int32, flags='C_CONTIGUOUS')
    integrate.argtypes = [c_int, floats, floats, integers, c_int, integers, floats, c_int]
    integrate.restype = None
    return integrate


def _actors(scene):
    parts = defaultdict(dict)
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.get('runtime'):
            continue
        name = obj.name
        if name.startswith(('Person_monk_', 'Person_bai_', 'Person_xu_', 'Person_guest_',
                            'Person_scholar_', 'Song_Person_su_')):
            yield [obj]
        elif name.startswith(('Today_', 'Song_')) and not name.startswith(('Today_Scan', 'Song_Person_')):
            actor, _, part = name.rpartition('_')
            parts[actor][part] = obj
    for actor, group in parts.items():
        if 'head' not in group:
            continue
        if actor == 'Song_Bay':
            yield [obj for part, obj in group.items() if part.startswith(('rider', 'head', 'arm', 'wrist'))]
        elif 'body' in group:
            yield list(group.values())


def _joint_ids(mesh, ids, part):
    gesture = mesh.attributes.get('_gesture')
    if gesture is None:
        ids.fill(part)
        return
    packed = np.empty(len(ids), np.float32)
    gesture.data.foreach_get('value', packed)
    # Seated flag, then two four-bit joints and an eight-bit blend weight.
    code = np.where(packed < 0, -1-packed, packed).astype(np.int32)
    ids[:] = np.where((code & 255) < 128, code >> 12, (code >> 8) & 15)


def _bake_actor(objects):
    count = sum(len(obj.data.vertices) for obj in objects)
    positions = np.empty((count, 3), np.float32)
    normals = np.empty_like(positions)
    joints = np.empty(count, np.int32)
    faces = np.empty((sum(len(obj.data.loop_triangles) for obj in objects), 3), np.int32)
    origin = objects[0].matrix_world.translation
    offset = start = 0
    eyes = []
    for part, obj in enumerate(objects):
        mesh = obj.data
        span = slice(offset, offset+len(mesh.vertices))
        # All actor transforms are rigid with uniform scale. Keep coordinates
        # near the actor, not the lake origin, to resolve sub-mm contacts.
        matrix = obj.matrix_world
        basis = np.asarray(matrix.to_3x3(), np.float32)
        mesh.vertices.foreach_get('co', positions[span].ravel())
        mesh.vertices.foreach_get('normal', normals[span].ravel())
        positions[span] = np.einsum('ij,nj->ni', basis, positions[span])
        positions[span] += np.asarray(matrix.translation-origin, np.float32)
        normals[span] = np.einsum('ij,nj->ni', basis / matrix.to_scale().x, normals[span])
        _joint_ids(mesh, joints[span], part)

        tris = faces[start:start+len(mesh.loop_triangles)]
        mesh.loop_triangles.foreach_get('vertices', tris.ravel())
        tris += offset
        # The transparent corneal shell must not occlude the iris or eyelids.
        if any(mat.name.startswith(('cornea', 'eye_')) for mat in mesh.materials):
            slots = np.empty(len(tris), np.int32)
            mesh.loop_triangles.foreach_get('material_index', slots)
            cornea = np.array([mat.name.startswith('cornea') for mat in mesh.materials])[slots]
            iris = np.array([mat.name.startswith('eye_') for mat in mesh.materials])[slots]
            eyes.append(tris[cornea | iris])
            keep = tris[~cornea]
            tris[:len(keep)] = keep
            tris = tris[:len(keep)]
        start += len(tris)
        offset = span.stop

    shade = np.empty(count, np.float32)
    _integrator()(count, positions, normals, joints, start, faces, shade, False)
    for indices in eyes:
        shade[indices] *= .18
    offset = 0
    for obj in objects:
        mesh = obj.data
        end = offset+len(mesh.vertices)
        _store(mesh, shade[offset:end])
        offset = end


def _store(mesh, shade):
    field = mesh.attributes.get('_cavity') or mesh.attributes.new('_cavity', 'FLOAT', 'POINT')
    field.data.foreach_set('value', shade)


# Landscape mixes buildings and distant terrain. Keep only built finishes in
# the walkable foreground. The two northern Su boxes cover Yudai and Renfeng.
_SITES = {
    'nanping': (('JC_',), ((-37, -28, 23, 39),)),
    'moon': (('Yushu', 'LibraryPendant', 'MoonHorseshoe', 'Qiuyue'), ((-32, -8, 26, 34),)),
    'leifeng': (('Shuangtou', 'XiyingBay', 'XiyingSeat'), ((-65, -350, 44, -277),)),
    'su': (('YudaiPost', 'Renfeng', 'JinshaBearing'),
           ((-45, -49, 34, 39), (-159, 2010, -41, 2105), (-18, 2174, 34, 2220))),
}
_FINISHES = set('''stone paleStone darkStone wetStone pathStone mistStone wood darkWood redWood
                   lacquer plumWood tile tileEdge plaster templeOchre slate bronze patina gold
                   jade paper black white silk wine saffron indigo'''.split())
# Individually tinted bark ridges and metasequoia roots in Long Bridge Park.
_BARK = {'#2b2521', '#463a31', '#423329', '#312920', '#493E33', '#594A3E', '#403E2C'}


def _static_geometry(mesh, boxes):
    vertices = np.empty((len(mesh.vertices), 3), np.float32)
    normals = np.empty_like(vertices)
    mesh.vertices.foreach_get('co', vertices.ravel())
    mesh.vertices.foreach_get('normal', normals.ravel())
    faces = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get('vertices', faces.ravel())
    if mesh.name != 'Landscape':
        return vertices, normals, faces, None

    slots = np.empty(len(faces), np.int32)
    mesh.loop_triangles.foreach_get('material_index', slots)
    built = np.array([m.name in _FINISHES or (m.name not in _BARK and
                      m.name.startswith(('#', 'damask:', 'cloth:', 'plate:'))) for m in mesh.materials])
    x, y = vertices[:, 0], vertices[:, 1]
    near = np.zeros(len(x), bool)
    for left, bottom, right, top in boxes:
        near |= (x >= left) & (x <= right) & (y >= bottom) & (y <= top)
    faces = faces[built[slots] & near[faces].all(axis=1)]
    used = np.zeros(len(x), bool)
    used[faces] = True
    remap = np.cumsum(used, dtype=np.int32)-1
    return vertices[used], normals[used], remap[faces], used


def _architecture(scene, site):
    prefixes, boxes = _SITES[site]
    groups = defaultdict(list)
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.get('runtime'):
            continue
        name = obj.data.name
        if name.startswith(('JC_hill_', 'JC_magnolias')):
            continue
        if name == 'Landscape' or name.startswith(prefixes):
            groups[obj.data].append(obj)

    # Keep one field per linked mesh. A middle placement samples typical
    # contacts, while other copies remain in the BVH as physical occluders.
    receivers, blockers, targets = [], [], []
    for mesh, copies in groups.items():
        vertices, normals, faces, mask = _static_geometry(mesh, boxes)
        if not len(faces):
            continue
        middle = len(copies)//2
        for i, obj in enumerate(copies):
            matrix = obj.matrix_world
            basis = np.asarray(matrix.to_3x3(), np.float32)
            points = np.einsum('ij,nj->ni', basis, vertices)
            points += np.asarray(matrix.translation, np.float32)
            # A paving tile repeated over the whole court should ground the
            # posts but must not repeat one post's shadow across the court.
            if i == middle and mesh.name != 'QiuyueSetts':
                directions = np.einsum('ij,nj->ni', basis / matrix.to_scale().x, normals)
                targets.append((mesh, mask, len(points)))
                receivers.append((points, faces, directions))
            else:
                blockers.append((points, faces))
    if not receivers:
        return
    normals = np.concatenate([entry[2] for entry in receivers])
    parts = receivers + blockers
    vertices = np.concatenate([entry[0] for entry in parts])
    faces = np.empty((sum(len(entry[1]) for entry in parts), 3), np.int32)
    start = offset = 0
    for points, tris, *_ in parts:
        np.add(tris, offset, out=faces[start:start+len(tris)])
        start += len(tris)
        offset += len(points)
    del receivers, blockers, parts
    shade = np.empty(len(normals), np.float32)
    _integrator()(len(normals), vertices, normals, np.empty(0, np.int32), len(faces), faces, shade, True)
    offset = 0
    for mesh, mask, count in targets:
        values = shade[offset:offset+count]
        if mask is not None:
            full = np.zeros(len(mask), np.float32)
            full[mask] = values
            values = full
        _store(mesh, values)
        offset += count


def bake(scene):
    scene.view_layers[0].update()
    site = Path(bpy.data.filepath).stem
    if site in _SITES:
        _architecture(scene, site)
    for objects in _actors(scene):
        _bake_actor(objects)
