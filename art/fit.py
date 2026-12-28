"""Retarget original cast photographs to the hm08 topology and bake a 4K skin atlas.
Each .npz contains reference and target landmarks in their own camera coordinates.
No image generation or inference is needed at runtime.
"""
from pathlib import Path
from functools import cache
import sys
import cv2 as cv
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Delaunay

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'art/actors'
CAST=ROOT/'art/cast'
sys.path.insert(0,str(ROOT/'model'))
from skin import refine
sys.path.insert(0,str(ROOT))
from art.complexion import optical_atlas, skin_maps, undertone

_HEROES=('su','guest','bai','xu','boatman','monk','scholar')


@cache
def obj(name):
    vertices,uv,groups=[],[],{}
    group='main'
    for row in (ASSETS/name).read_text().splitlines():
        part=row.split()
        if not part:continue
        if part[0]=='v':vertices.append(list(map(float,part[1:4])))
        if part[0]=='vt':uv.append(list(map(float,part[1:3])))
        if part[0]=='g':group=part[1]
        if part[0]=='f':groups.setdefault(group,[]).append([[int(i)-1 for i in v.split('/')[:2]] for v in part[1:]])
    return np.array(vertices),np.array(uv),{g:np.array(f) for g,f in groups.items()}


@cache
def morph(name):
    vertices=obj('base.obj')[0].copy()
    target=np.loadtxt(ASSETS/(name+'.target'))
    vertices[target[:,0].astype(int)]+=target[:,1:]
    return vertices


traits={
    'su':(.51,.00,1.02,'mature'), 'guest':(.76,.03,1,'elder'),
    'bai':(.00,1,.97,'lady'), 'xu':(.05,.08,.99,'youth'),
    'boatman':(.64,.00,1.03,'mature'), 'monk':(.67,.00,1.04,'mature'),
    'scholar':(.15,.01,.98,'youth'),
    # Use the exact reference camera and morph for the bai and xu anchors.
    'mei2':(.00,1,.97,'lady'), 'girl':(.00,1,.97,'lady'), 'boy':(.05,.08,.99,'youth')
}


def basic(role):
    age,female,width,skin=traits[role]
    _,uv,g=obj('base.obj')
    v=morph('male-young')*(1-age-female)+morph('male-old')*age+morph('female-young')*female
    eye=v[np.unique(g['joint-l-eye'][:,:,0])].mean(axis=0)
    factor=.103+.008*female
    eye_z=.123-.009*female
    def space(vertices):
        x,h,d=vertices.T
        return np.column_stack((x*factor*width,(eye[2]-d)*factor-.072,(h-eye[1])*factor+eye_z))
    f=g['body']
    cutoff=eye[1]-(eye_z+.039)/factor
    f=f[v[f[:,:,0],1].min(axis=1)>=cutoff]
    selected,remap=np.unique(f[:,:,0],return_inverse=True)
    pts=space(v[selected])
    # Follow the sternocleidomastoid under the jaw; the chin is in front of this
    # envelope and must not be pulled down with the open neck boundary.
    neck=smooth((.011-pts[:,2])/.039)*smooth((pts[:,1]+.063)/.026)
    angle=np.arctan2(pts[:,0],pts[:,1]-.018)
    lower=smooth(-pts[:,2]/.033)
    neck_radius=.046-.003*female+.008*lower
    pts[:,0]+=neck*(np.sin(angle)*neck_radius-pts[:,0])
    pts[:,1]+=neck*(.017+np.cos(angle)*neck_radius*1.13-pts[:,1])
    pts[:,2]-=lower*.063*smooth((pts[:,1]+.062)/.023)
    face=refine(pts,remap.reshape(-1,4),uv[f[:,:,1]])
    # hm08 eyelid rims, ordered from lacrimal caruncle to temporal canthus.
    # The two halves share the same topology. Preserve these control vertices
    # through subdivision so the lash roots remain seated after fitting.
    rims=([63,60,57,54,1,0,6,9,12,15,18,21],
          [63,66,69,72,53,50,47,44,41,36,33,30,27,24,21])
    lids={k:np.searchsorted(selected,np.array(r)[None,:]+np.array([[0],[6784]]))
          for k,r in zip(('upper','lower'),rims)}
    # Barycentric eye fitting according to the original proxy's scale references.
    data=np.loadtxt(ASSETS/'high-poly.mhclo',skiprows=28)
    scale=np.abs((v[[5399,791,962]]-v[[11998,881,5320]]).diagonal())/[1.6482,2.7213,2.2795]
    pupil=np.sum(v[data[:,:3].astype(int)]*data[:,3:6,None],axis=1)+data[:,6:]*scale
    _,uv,g=obj('high-poly.obj')
    eyes=g['main']
    shell=(uv[eyes[:,:,1],0]>.86).all(axis=1)&(uv[eyes[:,:,1],1]<.15).all(axis=1)
    parts={'face':face}
    # The principals use the fitted cornea to construct both optical layers.
    for mask,name in ((shell,'cornea'),(~shell,'iris')):
        if name=='iris' and role in _HEROES:continue
        sub=eyes[mask]
        used,indices=np.unique(sub[:,:,0],return_inverse=True)
        parts[name]=refine(space(pupil[used]),indices.reshape(-1,4),uv[sub[:,:,1]])
    return parts,skin,lids


def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)


def _child_profile(points,role):
    # Shape the registered skin and globes together. Shorten the lower face
    # relative to the eyes without lifting the collar seam or moving the crown.
    x,y,z=points.T
    front=smooth((.012-y)/.063)
    cheek=np.exp(-((np.abs(x)-.042)/.026)**2-((z-.077)/.032)**2)*front
    tip=np.exp(-(x/.019)**2-((z-.077)/.025)**2)*front
    jaw=smooth((.123-z)/.116)*smooth((z+.046-y)/.096)*smooth((.048-y)/.075)
    z+=(.013 if role=='girl' else .012)*jaw+.002*cheek
    x*=1+(.067 if role=='girl' else .051)*cheek+.028*jaw
    y+=.0045*tip-.004*cheek


def warp(role):
    anchors=np.load(CAST/(role+'-anchors.npz'))
    base,target=anchors['base'],anchors['target']
    def center(a):return a[[468,473]].mean(axis=0)
    def spans(a):return np.array([a[473,0]-a[468,0],a[152,1]-center(a)[1],a[473,0]-a[468,0]])
    # Orthographic registration: .288-m film gate at 1024 pixels. Match interpupillary
    # distance and jaw height independently, preserve profile and posterior skull volume.
    s=.288/1024
    size=spans(target)/spans(base)
    aligned=(target-center(target))/size+center(base)
    ridge=RBFInterpolator(base[:,:2],aligned-base,smoothing=96)
    def map_points(pts):
        source=np.stack((512+pts[:,0]/s,512+(.118-pts[:,2])/s),axis=1)
        offset=ridge(source)
        weight=smooth((-pts[:,1]+.017)/.062)*smooth((pts[:,2]+.02)/.036)*smooth((.228-pts[:,2])/.055)
        fitted=pts.copy()
        fitted+=np.stack([offset[:,0]*.86,offset[:,2]*.36,-offset[:,1]*.86],axis=1)*s*weight[:,None]
        if role in ('boy','girl'):
            _child_profile(fitted,role)
        pixels=(source+offset[:,:2]-center(base)[:2])*size[:2]+center(target)[:2]
        return fitted,pixels
    return map_points,target


def rebalance(uv):
    # Expand the head island across the atlas; keep discontinuous ear, oral and neck islands.
    xy=uv.copy()
    core=(xy[:,:,0].mean(axis=1)>.635)&(xy[:,:,1].mean(axis=1)>.14)
    xy[core,:,0]=.28+(xy[core,:,0]-.635)*1.96
    xy[~core,:,0]*=.275
    return xy,core


def _lid_plate(plate,target):
    # The eyeballs have their own image and move independently. Continue the
    # upper and lower lash lines into the socket instead of baking a second
    # pupil onto the skin as the opening contracts.
    for ring in ([33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7],
                 [362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]):
        points=target[ring,:2].astype('f')
        x,y,w,h=cv.boundingRect(points)
        xx=np.arange(x,x+w)
        top=np.interp(xx,*points[:9].T)
        bottom=np.interp(xx,*points[[0,15,14,13,12,11,10,9,8]].T)
        yy=np.arange(y,y+h)[:,None]
        inside=(yy>=top)&(yy<=bottom)
        rim=np.where(yy<(top+bottom)*.5,top-2,bottom+2)
        tile=plate[y:y+h,x:x+w]
        tile[inside]=plate[np.rint(rim[inside]).astype(int),np.broadcast_to(xx,inside.shape)[inside]]


def _tonsure(tile,xyz,grain):
    # Work in head space so the receding temples continue behind the ears
    # and over the UV cut. Keep the donor's real follicles, but give very
    # short, greying growth a cooler, less saturated value than bare skin.
    x,y,z=xyz.transpose(2,0,1)
    temple=np.abs(x)
    limit=np.interp(y,[-.09,-.065,-.052,-.029,-.01,.015,.046,.09],
                     [.192,.199,.193,.156,.146,.143,.097,.078])
    limit-=.019*np.exp(-((y+.027)/.008)**2)*smooth((temple-.051)/.014)
    limit+=.002*np.sin(168*x+92*y)+.0014*np.cos(273*y)
    weight=smooth(.5+(z-limit)/.017)*smooth((.084-temple)/.01)
    stubble=tile.astype('f')
    luma=cv.cvtColor(stubble,cv.COLOR_BGR2GRAY)
    stubble*=.32
    stubble+=.55*luma[:,:,None]
    stubble+=np.array([0,-6,-12],dtype='f')
    stubble+=(5.5*grain+32*np.minimum(grain+.97,0))[:,:,None]
    tile[:]=np.clip(tile+(stubble-tile)*weight[:,:,None],0,255)


def face_atlas(role,photo,target,skin,pts,faces,uv,pixels):
    original=cv.imread(str(ASSETS/(skin+'.png')))
    if role in ('boy','girl'):
        # Suppress adult creases and beard grain on the donor at the temples
        # and jaw. The actual complexion, dimples and freckles come from the plate.
        original=cv.addWeighted(original,.25,cv.GaussianBlur(original,(0,0),3.2),.75,0)
    # Fade out just inside the silhouette to avoid casting the backdrop onto the ears.
    outline=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
    mask=np.zeros(photo.shape[:2],np.uint8)
    ring=target[outline,:2].copy()
    center=target[[468,473],:2].mean(axis=0)
    ring[:,1]-=np.maximum(0,center[1]-ring[:,1])*.21
    cv.fillPoly(mask,[ring.astype(np.int32)],255)
    weight=smooth((cv.distanceTransform(mask,cv.DIST_L2,5)-1)/(mask.shape[0]*.070))
    # Lightly de-light the photographic plate without blurring pores, wrinkles or stubble.
    illumination=cv.GaussianBlur(photo.astype(np.float32),(0,0),photo.shape[1]*.039)
    gain=np.percentile(photo[weight>.98],66,axis=0)
    plate=np.clip(photo*(1+.23*(gain/(illumination+12)-1)),0,255).astype(np.uint8)
    monk=role=='monk'
    _lid_plate(plate,target)
    hero=role in _HEROES
    if hero:
        # Retain fine pore detail under mip filtering without sharpening
        # the whole backdrop or making the edges of the eyes ring.
        micro=plate.astype('f')-cv.GaussianBlur(plate,(5,5),1.1)
        plate=np.clip(plate+.48*np.clip(micro,-14,14),0,255).astype(np.uint8)
        grain=np.random.default_rng(289+sum(map(ord,role)))
    n=4096
    packed,main=rebalance(uv)
    x=np.arange(n,dtype='f')/n
    src=np.where(x<.28,x/.275,(x-.28)/1.96+.635)
    atlas=cv.remap(original,np.broadcast_to(src*n/2,(n,n)),np.broadcast_to((x*n/2)[:,None],(n,n)),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    # Rasterize the source-to-cast displacement in unfolded UV space. Delaunay interpolation
    # is only used within the continuous facial island; mouth cavity and neck stay separate.
    coords=packed[main].reshape(-1,2)*[n,-n]+[0,n]
    coords,indices=np.unique(coords,axis=0,return_index=True)
    vertex=faces[main].ravel()[indices]
    vertex_field=np.column_stack((pixels[vertex],smooth((-.001-pts[vertex,1])/.038)*smooth((pts[vertex,2]+.009)/.024)))
    if hero:
        vertex_field=np.column_stack((vertex_field,pts[vertex]))
    tri=Delaunay(coords)
    start,top=np.floor(coords.min(0)).astype(int)
    end,bottom=np.ceil(coords.max(0)).astype(int)
    # Match the hue of the neck/ears to the subject.
    average=np.median(original[original.shape[0]//2-80:original.shape[0]//2+65,1670:1770],axis=(0,1))
    atlas=cv.multiply(atlas,tuple(float(v) for v in np.clip(gain/(average+1),.76,1.18)))
    if hero:
        # Keep a half-resolution subject-space field for the registered
        # relief and oil maps. The UV island is not axis-aligned on the head.
        space=np.zeros((n//2,n//2,3),'f')
    for row in range(top,bottom,64):
        h=min(64,bottom-row)
        yy,xx=np.mgrid[row:row+h,start:end]
        samples=np.column_stack((xx.ravel(),yy.ravel()))
        faces_idx=tri.find_simplex(samples)
        transform=tri.transform[faces_idx]
        bary=np.einsum('nij,nj->ni',transform[:,:2,:],samples-transform[:,2,:])
        bary=np.column_stack((bary,1-bary.sum(axis=1)))
        lookup=np.einsum('ni,nij->nj',bary,vertex_field[tri.simplices[faces_idx]])
        lookup[faces_idx<0]=0
        lookup=lookup.reshape(h,-1,vertex_field.shape[1]).astype('f')
        photo_uv=lookup[:,:,:2]
        projected=cv.remap(plate,photo_uv,None,cv.INTER_CUBIC)
        fade=cv.remap(weight,photo_uv,None,cv.INTER_LINEAR)*lookup[:,:,2]
        tile=atlas[row:row+h,start:end]
        tile[:]=tile*(1-fade[:,:,None])+projected*fade[:,:,None]
        if hero:
            xyz=lookup[:,:,3:]
            grain_tile=grain.standard_normal(tile.shape[:2],dtype='f')
            if monk:_tonsure(tile,xyz,grain_tile)
            undertone(tile,xyz,role,grain_tile)
            space[(row+1)//2:(row+h+1)//2,(start+1)//2:(end+1)//2]=xyz[row%2::2,start%2::2]
    if hero:
        skin_maps(ROOT/'textures/portraits',role,atlas,space,grain)
    cv.imwrite(str(CAST/(role+'-face.png')),atlas,[cv.IMWRITE_PNG_COMPRESSION,5])
    return packed


def fit(role):
    parts,skin,lids=basic(role)
    project,target=warp(role)
    photo=cv.imread(str(CAST/(role+'.png')))
    result={}
    for name,(pts,faces,uv) in parts.items():
        fitted,pixels=project(pts)
        if name=='face':uv=face_atlas(role,photo,target,skin,pts,faces,uv,pixels)
        if name=='iris':
            # Preserve the character's actual wet eye and gaze on an independent globe.
            uv=pixels[faces]/[photo.shape[1],photo.shape[0]]
            uv[:,:,1]=1-uv[:,:,1]
        result[name]=fitted.astype('f')
        result[name+'_uv']=uv.astype('f')
        result[name+'_faces']=faces.astype('i')
    if role in _HEROES:
        result.update(lids)
        optical_atlas(CAST,role,result,target,photo)
    np.savez_compressed(CAST/(role+'.npz'),**result)
    print(role,len(result['face']),'head vertices')


if __name__=='__main__':
    for role in sys.argv[1:] or traits:fit(role)
