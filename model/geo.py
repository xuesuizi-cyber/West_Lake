"""Batched Blender geometry. Local frames use metres, with +Z up."""
import math
from collections import defaultdict
from contextlib import contextmanager
from math import cos, sin, tau, pi
import bpy
import numpy as np
from mathutils import Vector, Matrix
from materials import material, tile_size


class Batch:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.smooth = []
        self.slots = {}
        self.indices = []
        self.uv_segments = []

    def data(self, name):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        data.polygons.foreach_set('use_smooth', np.asarray(self.smooth, dtype=bool))
        for mat in self.slots:
            data.materials.append(material(mat))
        data.polygons.foreach_set('material_index', np.asarray(self.indices, dtype=np.int32))
        data.update()
        # Dominant-axis box projection. Work in metres so that separate stones share texel density.
        sizes = np.array([tile_size(m) for m in self.slots], dtype=np.float32)
        if any(data.materials[i].node_tree and any(n.type == 'TEX_IMAGE' for n in data.materials[i].node_tree.nodes) for i in range(len(sizes))):
            normals = np.empty(len(data.polygons)*3, dtype=np.float32)
            data.polygons.foreach_get('normal', normals)
            major = np.abs(normals.reshape(-1,3)).argmax(axis=1)
            lengths = np.fromiter(map(len, self.faces), dtype=np.int32)
            axes = np.repeat(np.array([[1,2],[0,2],[0,1]])[major], lengths, axis=0)
            idx = np.empty(len(data.loops), dtype=np.int32)
            data.loops.foreach_get('vertex_index', idx)
            pts = np.asarray(self.vertices, dtype=np.float32)
            uv = pts[idx[:,None], axes] / np.repeat(sizes[self.indices], lengths)[:,None]
            for i,mat in enumerate(self.slots):
                if mat.startswith('crown'):
                    mask=np.repeat(np.asarray(self.indices)==i,lengths)
                    uv[mask]=np.tile([(0,0),(1,0),(1,1),(0,1)],(mask.sum()//4,1))
            for start,coords in self.uv_segments:
                first=data.polygons[start].loop_start
                uv[first:first+len(coords)] = coords
            data.uv_layers.new().data.foreach_set('uv', uv.ravel())
        return data


frames = [(Matrix.Identity(4), 'Landscape')]
batches = defaultdict(Batch)
objects = {'Landscape': Matrix.Identity(4)}
instances = defaultdict(list)
linked = {}
# The same timber and masonry volumes constrain the lens in free flight.
solids = []


def transform(pos, yaw, scale):
    return Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(scale, 4)


@contextmanager
def group(name, pos=(0,0,0), yaw=0, scale=1):
    outer, key = frames[-1]
    mat = outer @ transform(pos, yaw, scale)
    if name:
        if name in objects:
            name += f'_{len(objects)}'
        objects[name] = mat
        mat, key = Matrix.Identity(4), name
    frames.append((mat, key))
    try:
        yield
    finally:
        frames.pop()


@contextmanager
def instance(key, pos, yaw=0, scale=1):
    outer, parent = frames[-1]
    key = str(key)
    instances[key].append(objects[parent] @ outer @ transform(pos, yaw, scale))
    frames.append((Matrix.Identity(4), key))
    try:
        yield len(instances[key]) == 1
    finally:
        frames.pop()


def copy_mesh(source, name, pos, yaw=0):
    """Link the mesh but keep each object's own actor rig and animated pivot."""
    outer, parent = frames[-1]
    linked[name] = source, objects[parent] @ outer @ transform(pos,yaw,1)


def flush():
    for key, batch in batches.items():
        data = batch.data(key)
        for matrix in instances[key] if key in instances else [objects[key]]:
            obj = bpy.data.objects.new(key, data)
            bpy.context.collection.objects.link(obj)
            obj.matrix_world = matrix
    for key,(source,matrix) in linked.items():
        obj = bpy.data.objects.new(key,bpy.data.objects[source].data)
        bpy.context.collection.objects.link(obj)
        obj.matrix_world=matrix
    batches.clear()
    instances.clear()
    linked.clear()


def mesh(mat, verts, faces, smooth=False):
    matrix, key = frames[-1]
    batch = batches[key]
    start = len(batch.vertices)
    if matrix.is_identity:
        batch.vertices.extend(map(tuple, verts))
    else:
        batch.vertices.extend(tuple(matrix @ Vector(v)) for v in verts)
    slot = batch.slots.setdefault(mat,len(batch.slots))
    before = len(batch.faces)
    batch.faces.extend(tuple(i+start for i in face) for face in faces)
    count = len(batch.faces)-before
    batch.smooth.extend([smooth]*count)
    batch.indices.extend([slot]*count)


def mapped_mesh(mat, verts, faces, loop_uv):
    batch=batches[frames[-1][1]]
    batch.uv_segments.append((len(batch.faces),np.asarray(loop_uv).reshape(-1,2)))
    mesh(mat,verts,faces,True)


CUBE = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def block(mat,c,u,v,w):
    corners=[c+u*a+v*b+w*d for d in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    if mat not in ('stone','paleStone','darkStone','wetStone','wood','darkWood','redWood','plaster','pathStone',
                   'mistStone','lacquer','plumWood','templeOchre','slate','patina'):
        mesh(mat,corners,CUBE)
        return
    # Chamfer exposed arrises in metres so specular highlights wrap each beam and stone.
    radius=min(.006 if 'tone' in mat else .003, min(u.length,v.length,w.length)*.1)
    if radius<.0015:
        mesh(mat,corners,CUBE)
        return
    verts=[]; polys=[]; edges={}; caps=[[] for p in corners]
    for face in CUBE:
        start=len(verts)
        for i,k in enumerate(face):
            p=corners[k]
            a,b=face[i-1],face[(i+1)%4]
            caps[k].append(len(verts))
            verts.append(p+radius*((corners[a]-p).normalized()+(corners[b]-p).normalized()))
            if (b,k) in edges:
                first,second=edges[b,k]
                polys.append((start+(i+1)%4,start+i,second,first))
            else:
                edges[k,b]=(start+i,start+(i+1)%4)
        polys.append(tuple(range(start,start+4)))
    for ids in caps:
        a,b,d=(verts[i] for i in ids)
        if (b-a).cross(d-a).dot(a-c)<0:
            ids.reverse()
        polys.append(tuple(ids))
    mesh(mat,verts,polys)


def box(mat, center, size, yaw=0):
    x,y,z = size
    a,b = cos(yaw)*.5, sin(yaw)*.5
    block(mat,Vector(center),Vector((a*x,b*x,0)),Vector((-b*y,a*y,0)),Vector((0,0,z*.5)))
    frame, owner = frames[-1]
    if owner == 'Landscape' and min(x,y,z) >= .07 and max(x,y,z) >= 1.16 and max(x*y,y*z,z*x) > .74:
        origin = frame @ Vector(center)
        direction = frame.to_3x3() @ Vector((a,b,0))
        half_scale = direction.length
        direction.normalize()
        solids.append([round(v,6) for v in (*origin, direction.x, direction.y, x*half_scale, y*half_scale, z*half_scale)])


def basis(t):
    u = Vector((0,0,1) if abs(t.z)<.9999 else (0,1,0)).cross(t).normalized()
    return u,t.cross(u)


def beam(mat,a,b,width,depth=None):
    a,b=Vector(a),Vector(b)
    u,v=basis((b-a).normalized())
    block(mat,(a+b)*.5,u*(width*.5),v*((depth or width)*.5),(b-a)*.5)


def strip(mat, rows, n, smooth=True, caps=False):
    faces=[]
    verts=[]
    prev=None
    for row in rows:
        base=len(verts)
        verts.extend(row)
        if prev is not None:
            for i in range(n):
                j=(i+1)%n
                if base-prev == 1:
                    if len(row)>1:
                        faces.append((prev,base+j,base+i))
                elif len(row)==1:
                    faces.append((prev+i,prev+j,base))
                else:
                    faces.append((prev+i,prev+j,base+j,base+i))
        prev=base
    if ':' in mat and all(len(row)==n for row in rows):
        # Follow the cut panel, not world axes. UVs wrap behind the wearer.
        grid=np.asarray(rows,dtype=np.float32).reshape(len(rows),n,3)
        step=np.linalg.norm(np.roll(grid,-1,axis=1)-grid,axis=2)
        u=np.r_[0,np.cumsum(np.mean(step,axis=0))]/tile_size(mat)
        travel=np.linalg.norm(np.diff(grid,axis=0),axis=2)
        v=np.r_[0,np.cumsum(np.mean(travel,axis=1))]/tile_size(mat)
        i,j=np.indices((len(rows)-1,n))
        j=(j+n//2)%n
        coords=np.stack([np.stack([u[j+du],v[i+dv]],axis=-1) for du,dv in ((0,0),(1,0),(1,1),(0,1))],axis=2)
        mapped_mesh(mat,verts,faces,coords)
    else:
        mesh(mat,verts,faces,smooth)
    if caps:
        if len(rows[0])>1:
            mesh(mat,rows[0],[tuple(reversed(range(n)))])
        if len(rows[-1])>1:
            mesh(mat,rows[-1],[tuple(range(n))])


def crown(mat,center,radius,height,angle,tilt=.18):
    # Crossed clusters above and below the horizon, on the local branch frame.
    p=Vector(center)
    for k in range(3):
        t=angle+k*pi/3
        u=Vector((cos(t),sin(t),0))*radius
        v=Vector((-sin(t)*tilt,cos(t)*tilt,1))*height
        mesh('crown'+mat,[p-u-v,p+u-v,p+u+v,p-u+v],[(0,1,2,3)])


def circle(n):
    return [(cos(i*tau/n),sin(i*tau/n)) for i in range(n)]


def rod(mat,a,b,r,r2=None,n=10):
    a,b=Vector(a),Vector(b)
    u,v=basis((b-a).normalized())
    arc = [x*u+y*v for x,y in circle(n)]
    strip(mat,[[p+d*s for d in arc] if s else [p] for p,s in ((a,r),(b,r if r2 is None else r2))],n,caps=True)


def ring(mat,center,profile,n=32):
    x,y,z=center
    arc=circle(n)
    strip(mat,[[(x+r*u,y+r*v,z+h) for u,v in arc] if abs(r)>1e-7 else [(x,y,z+h)] for r,h in profile],n)


def ball(mat,center,radii,n=12,rings=8):
    x,y,z=center
    rx,ry,rz=radii
    arc=circle(n)
    rows=[[(x,y,z-rz)]]
    for j in range(1,rings):
        t=pi*j/rings
        a,b=sin(t),-cos(t)
        rows.append([(x+rx*a*u,y+ry*a*v,z+rz*b) for u,v in arc])
    strip(mat,rows+[[(x,y,z+rz)]],n)


def path(mat,points,r,n=7):
    pts=list(map(Vector,points))
    arc=circle(n)
    rows=[]
    u=None
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if u is None or abs(t.dot(u))>.999:
            u,v=basis(t)
        else:
            v=t.cross(u).normalized()
            u=v.cross(t)
        size=r[i] if hasattr(r,'__getitem__') else r
        rows.append([p+size*(x*u+y*v) for x,y in arc] if size else [p])
    strip(mat,rows,n,caps=True)
