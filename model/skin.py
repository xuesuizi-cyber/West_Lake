"""One Catmull-Clark level for connected facial quads, with face-varying UV seams."""
import numpy as np


def refine(vertices,faces,uv):
    count=len(vertices)
    center=vertices[faces].mean(axis=1)
    # First visitation order matters for deterministic indexing, not for the limit surface.
    pairs=np.stack((faces,np.roll(faces,-1,axis=1)),axis=-1)
    edge,ids,uses=np.unique(np.sort(pairs.reshape(-1,2),axis=1),axis=0,return_inverse=True,return_counts=True)
    ids=ids.reshape(-1,4)
    midpoint=vertices[edge].mean(axis=1)
    edge_points=midpoint*2
    np.add.at(edge_points,ids.ravel(),np.repeat(center,4,axis=0))
    inside=uses==2
    edge_points[inside]/=4
    edge_points[~inside]=midpoint[~inside]
    n=np.bincount(faces.ravel(),minlength=count)[:,None]
    adjusted=np.zeros_like(vertices)
    np.add.at(adjusted,faces.ravel(),np.repeat(center,4,axis=0))
    np.add.at(adjusted,edge.ravel(),2*np.repeat(midpoint,2,axis=0))
    adjusted=(adjusted/n+(n-3)*vertices)/n
    boundary=np.unique(edge[~inside])
    adjusted[boundary]=vertices[boundary]
    new_vertices=np.concatenate((adjusted,edge_points,center))
    center_id=np.repeat(np.arange(len(faces))[:,None]+count+len(edge),4,axis=1)
    new_faces=np.stack((faces,ids+count,center_id,np.roll(ids,1,axis=1)+count),axis=2)
    edges_uv=(uv+np.roll(uv,-1,axis=1))*.5
    center_uv=np.repeat(uv.mean(axis=1,keepdims=True),4,axis=1)
    new_uv=np.stack((uv,edges_uv,center_uv,np.roll(edges_uv,1,axis=1)),axis=2)
    return new_vertices,new_faces.reshape(-1,4),new_uv.reshape(-1,4,2)
