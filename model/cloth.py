"""Transfer Blender's simulated skirt courses to cut panels, trim and knots.

The loom stores only the solved offsets, not a second copy of the characters.
A frame is one block of rows. Each row repeats its first column at its seam,
so bilinear interpolation can follow the warp through zero degrees. The same
float32 field, indices and phase are delivered to the vertex shader.
"""
from math import tau
from pathlib import Path

import bpy
import numpy as np

from tailor import _CUT


_SKIRTS = {
    'Today_Fan_body': (1.106, .043), 'Today_Shade_body': (1.054, .043),
    'Song_Mother_body': (1.054, .043), 'Song_Sister_body': (1.054, .043),
}


def _cache(name):
    source = Path(__file__).resolve().parents[1]/'art/simulation'/(name+'.npz')
    with np.load(source) as archive:
        frames = archive['frames']
        settled = frames.mean(axis=0)
        # Both costumes already have tailored pleats. Transfer the part of
        # the fall not already sculpted, plus the entire moving residual.
        frames -= settled
        frames += (settled-archive['rest'])*(.19 if name=='silk' else .071)
        fps = int(archive['fps'])
    count, rows, columns, _ = frames.shape
    # A pinned seam must vanish smoothly where sleeve and belt take over.
    k = np.clip(np.arange(rows,0,-1,dtype=np.float32)/8-.125,0,1)
    frames *= (k*k*(3-2*k))[None,:,None,None]
    frames = np.concatenate((frames,frames[:,:,:1]),axis=2)
    label = 'Loom · '+name
    mesh = bpy.data.meshes.new(label)
    mesh.vertices.add(frames.size//3)
    mesh.vertices.foreach_set('co',frames.ravel())
    source = bpy.data.objects.new(label,mesh)
    bpy.context.scene.collection.objects.link(source)
    source['runtime'] = 'cloth'
    source.hide_render = True
    source.hide_set(True)
    return source, dict(count=count,rows=rows,columns=columns+1,fps=fps,actors=[])


def _loom(source, meta):
    """One shared Geometry Nodes group per textile. Run before skinning."""
    tree = bpy.data.node_groups.new(source.name,'GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    link = tree.links.new

    def node(kind, x, y):
        item = tree.nodes.new(kind)
        item.location = (x*195,y*160)
        return item

    def wire(value, socket):
        if isinstance(value,bpy.types.NodeSocket):
            link(value,socket)
        else:
            socket.default_value=value

    def op(action, a, b, x, y):
        math = node('ShaderNodeMath',x,y)
        math.operation = action
        wire(a,math.inputs[0])
        if b is not None:
            wire(b,math.inputs[1])
        return math.outputs[0]

    def attribute(name,x,y):
        attr = node('GeometryNodeInputNamedAttribute',x,y)
        attr.data_type = 'FLOAT'
        attr.inputs['Name'].default_value = name
        return attr.outputs['Attribute']

    cols, length = meta['columns'], meta['count']*meta['rows']
    samples = node('GeometryNodeObjectInfo',4,6)
    samples.inputs['Object'].default_value = source
    position = node('GeometryNodeInputPosition',4,3).outputs[0]
    incoming = node('NodeGroupInput',8,7)
    frame = node('GeometryNodeInputSceneTime',-4,3).outputs['Frame']
    elapsed = op('SUBTRACT',frame,1,-3,3)
    block = op('MULTIPLY',op('FLOOR',elapsed,None,-2,3),meta['rows'],-1,3)
    u = attribute('_weft',0,-1)
    course = attribute('_warp',-2,1)
    # Adding a large frame offset to a fractional latitude first can round
    # 0.9999957 into the next row. Separate the integer part in actor space.
    row = op('FLOOR',course,None,-1,1)
    v = op('MODULO',op('ADD',row,block,0,2),length,1,2)
    base = op('ADD',op('MULTIPLY',v,cols,3,2),op('FLOOR',u,None,2,0),4,1)
    fx = op('FRACT',u,None,5,-4)
    fy = op('FRACT',course,None,7,-5)

    def read(n):
        sample = node('GeometryNodeSampleIndex',6,5-n*2.3)
        sample.data_type = 'FLOAT_VECTOR'
        sample.domain = 'POINT'
        link(samples.outputs['Geometry'],sample.inputs['Geometry'])
        link(position,sample.inputs['Value'])
        offset = (n//2)*cols+n%2
        link(op('ADD',base,offset,5,4-n*1.6) if n else base,sample.inputs['Index'])
        return sample.outputs['Value']

    def interpolate(t, a, b, x, y):
        mix = node('ShaderNodeMix',x,y)
        mix.data_type = 'VECTOR'
        ins = {s.identifier:s for s in mix.inputs}
        link(t,ins['Factor_Float'])
        link(a,ins['A_Vector'])
        link(b,ins['B_Vector'])
        return next(s for s in mix.outputs if s.type=='VECTOR')
    first = interpolate(fx,read(0),read(1),7,4)
    second = interpolate(fx,read(2),read(3),7,-1)
    move = node('GeometryNodeSetPosition',10,5)
    link(incoming.outputs[0],move.inputs['Geometry'])
    link(op('GREATER_THAN',u,-.5,8,-2),move.inputs['Selection'])
    link(interpolate(fy,first,second,8,3),move.inputs['Offset'])
    link(move.outputs[0],node('NodeGroupOutput',11,5).inputs[0])
    return tree


def _bind(obj, waist, hem, meta):
    mesh = obj.data
    p = np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',p.ravel())
    x, y, z = p.T
    if obj.name in _SKIRTS:
        # Procession pivots at the pelvis. Limbs are independent meshes.
        z += .9
        used = z<waist
    else:
        # Exclude legs and shoes, wrists and the umbrella. Only the garment
        # and edge bindings share the warp. The armhole has its own weights.
        ids = np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get('material_index',ids)
        slots = np.asarray([m.name.startswith(('ramie:','cloth:','damask:')) for m in mesh.materials])
        corners = np.empty(len(mesh.loops),np.int32)
        mesh.loops.foreach_get('vertex_index',corners)
        lengths = np.empty(len(ids),np.int32)
        mesh.polygons.foreach_get('loop_total',lengths)
        used = np.zeros(len(p),bool)
        used[corners[np.repeat(slots[ids],lengths)]] = True
        weights = np.empty(len(p),'f')
        mesh.attributes['_gesture'].data.foreach_get('value',weights)
        used &= (z<waist) & (weights<4096)
    start = (17*len(meta['actors']))%meta['count']
    u = np.full(len(x),-1,'f')
    v = np.zeros(len(x),'f')
    # Parameterize all co-located seam copies the same way. Y radius on
    # these patterns is shorter than the width measured at the hip.
    u[used] = (np.arctan2(.8*x[used],-y[used])/tau%1)*(meta['columns']-1)
    v[used] = np.clip((z[used]-hem)/(waist-hem),0,.9999)*(meta['rows']-1)+start*meta['rows']
    for label, column in (('_weft',u),('_warp',v)):
        mesh.attributes.new(label,'FLOAT','POINT').data.foreach_set('value',column)
    meta['actors'].append(obj.name)


def install(scene):
    looms, metadata = {}, {}
    for obj in list(scene.objects):
        if obj.name in _SKIRTS:
            waist, hem = _SKIRTS[obj.name]
            fabric = 'silk'
        elif obj.name.startswith(('Person_monk_', 'Person_xu_', 'Person_bai_')):
            role = obj.name.split('_')[1]
            hem, _, waist = _CUT[role][:3]
            fabric = 'silk' if role=='bai' else 'ramie'
        else:
            continue
        if fabric not in looms:
            source, meta = _cache(fabric)
            looms[fabric] = _loom(source,meta)
            metadata[fabric] = meta
        _bind(obj,waist,hem,metadata[fabric])
        obj.modifiers.new('Simulated fall','NODES').node_group = looms[fabric]
    return metadata


def export(scene, cloth, out):
    for fabric, meta in cloth.items():
        vertices = scene.objects['Loom · '+fabric].data.vertices
        field = np.empty((len(vertices),3),dtype='<f4')
        vertices.foreach_get('co',field.ravel())
        field.tofile(out/(fabric+'.bin'))
        for actor in meta['actors']:
            obj = scene.objects[actor]
            obj.modifiers.remove(obj.modifiers['Simulated fall'])
