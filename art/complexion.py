"""Photographic detail layers for the registered hm08 cast. Distances in mm."""
import cv2 as cv
import numpy as np


def _ramp(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


def _blur(a,r):
    return cv.GaussianBlur(a,(0,0),r)


def undertone(tile,xyz,role,grain):
    x,y,z=xyz.transpose(2,0,1)*1000
    a=np.abs(x)
    front=_ramp((-y-4)/40)
    ear=_ramp((a-71)/9)*_ramp((z-55)/17)*_ramp((141-z)/15)
    cheek=np.exp(-((a-40)/24)**2-((z-84)/20)**2)*front
    nose=np.exp(-(a/16)**2-((z-80)/13)**2)*front
    flush=ear*.84+cheek*(1.14 if role=='bai' else .83)+nose*.8
    # Deeper colour as the dermis rolls beneath the zygoma and jaw, not
    # a baked directional shadow. Carry capillary colour around the helix.
    hollow=np.exp(-((a-54)/17)**2-((z-54)/24)**2)*front
    mottling=_blur(grain,1.15)*6+_blur(grain,3.65)*16
    freckles=np.minimum(grain+_blur(grain,1)*1.4+1.72,0)
    pores=(1.19*grain+freckles*8+mottling)*(1+.46*cheek)*_ramp((a+abs(y)+abs(z))/55)
    if role in ('bai','xu','scholar'):pores*=.77
    shade=pores-7*hollow-3*ear
    tint=tile.astype('f')
    tint[:,:,0]+=shade-5*flush
    tint[:,:,1]+=shade-7*flush
    tint[:,:,2]+=shade+2*flush
    tile[:]=np.clip(tint,0,255)


def skin_maps(folder,role,atlas,space,rng):
    folder.mkdir(parents=True,exist_ok=True)
    n=len(space)
    x,y,z=space.transpose(2,0,1)*1000
    a=np.abs(x)
    front=_ramp((-y-8)/39)
    nose=np.exp(-(a/16)**2-((z-88)/32)**2)*front
    cheek=np.exp(-((a-34)/26)**2-((z-87)/24)**2)*front
    brow=np.exp(-(a/50)**2-((z-158)/25)**2)*front
    mouth=np.exp(-(a/22)**4-((z-(40 if role=='bai' else 48))/6.8)**4)*front
    socket=np.exp(-((a-30)/17)**4-((z-(113 if role=='bai' else 121))/6)**4)*front
    age=1.23 if role in ('monk','guest','boatman') else .84 if role=='bai' else 1
    # Recover skin detail in two bands. Limit the influence of hair, moles
    # and the contrast edges of the features; the dark creases stay recessed.
    luma=cv.resize(cv.cvtColor(atlas,cv.COLOR_BGR2GRAY),(n,n),interpolation=cv.INTER_AREA).astype('f')
    soft=_blur(luma,1.35)
    tooth=np.clip(luma-soft,-12,10)
    creases=np.clip(soft-_blur(luma,4.1),-14,7)
    grain=rng.standard_normal(luma.shape,dtype='f')
    pores=_blur(np.minimum(grain+.92,0),.48)
    thickness=(.66+.35*cheek+.44*nose+.14*brow-.42*mouth)*age
    relief=(.019*tooth+.011*creases)*(.58+.42*front)+(.21*pores+.023*grain)*thickness
    # Tangent +V runs up the atlas, OpenCV +row runs down.
    u=-cv.Sobel(relief,cv.CV_32F,1,0,scale=.125)
    v=cv.Sobel(relief,cv.CV_32F,0,1,scale=.125)
    nz=1/np.sqrt(1+u*u+v*v)
    normal=np.stack([nz,nz*v,nz*u],axis=-1)
    normal=np.rint(127.5+127.5*normal).astype('uint8')
    # Lip vermilion, limbal margin, sebum on the bridge and brow reflect
    # the sky differently from the powdered cheeks and the beard shadow.
    gloss=.14*nose+.073*brow+.044*cheek+.165*mouth+.11*socket
    rough=.595-gloss-.003*tooth-.0023*creases+.026*grain+.065*_blur(grain,1.4)
    packed=np.zeros_like(normal)
    packed[:,:,2]=255
    packed[:,:,1]=np.rint(np.clip(rough,.27,.81)*255).astype('uint8')
    for name,image in (('normal',normal),('rough',packed)):
        cv.imwrite(str(folder/(role+'_'+name+'.png')),image,[cv.IMWRITE_PNG_COMPRESSION,5])


def optical_atlas(folder,role,data,target,photo):
    # Reuse the fitted shell's aspheric curvature at a shallow optical
    # depth. The original proxy has an iris bowl several mm behind it.
    iris=data['cornea'].copy()
    iris[:,1]+=.00042
    faces=data['cornea_faces']
    uv=np.empty((len(iris),2),'f')
    n=512
    rows,cols=np.mgrid[:n,:n].astype('f')
    x=(cols+.5-n/2)*36/n
    z=(n/2-rows-.5)*36/n
    r=np.hypot(x,z)
    angle=np.arctan2(z,x)
    layers=[]
    rng=np.random.default_rng(759+sum(map(ord,role)))
    for side,mark in enumerate((468,473)):
        # Derive aim separately for each socket from anatomical rim points.
        high=data['face'][data['upper'][side,4]]
        low=data['face'][data['lower'][side,7]]
        center=(high+low)*500
        direction=2*side-1
        center[0]-=direction*(.43 if role=='bai' else .27)
        center[2]+={'monk':.23,'bai':.68,'scholar':.82,'boatman':.61}.get(role,.78)
        mask=iris[:,0]*direction>0
        uv[mask,0]=(side+.5+(iris[mask,0]*1000-center[0])/36)/2
        uv[mask,1]=.5+(iris[mask,2]*1000-center[2])/36
        cx,cy=target[mark,:2]
        radius=(target[mark+1,0]-target[mark+3,0])*.46
        width=5.66 if role!='bai' else 5.85
        photo_x=(cx+radius*x/width).astype('f')
        photo_y=(cy-radius*z/width).astype('f')
        donor=cv.remap(photo,photo_x,photo_y,cv.INTER_CUBIC).astype('f')
        # Keep the source eye's actual crypts and soft box reflections;
        # extrapolate brown pigment only under the occluded upper/lower lid.
        warm=np.array([36,47,63],dtype='f')
        spokes=np.zeros_like(r)
        for f in (37,51,93,149,172):
            spokes+=np.cos(f*angle+1.5*np.cos(angle*9)+rng.uniform(-3,3)+r*.93)
        mid=_ramp((r-1.7)/1.25)*_ramp((width-r)/.85)
        falloff=_ramp((np.abs(z)-1.51)/1.74)*_ramp((r-2.53)/1.11)
        falloff=np.maximum(falloff,_ramp((donor[:,:,2]-78)/39)*_ramp((r-3.34)/.96))
        donor+=(warm-donor)*falloff[:,:,None]
        donor+=(3.6*mid*spokes)[:,:,None]
        pupil=_ramp((2.55-r)/.61)*_ramp((125-donor[:,:,1])/62)
        donor+=(np.array([13,12,11],'f')-donor)*pupil[:,:,None]*.89
        limbus=_ramp((r-width+.92)/.76)
        donor+=(np.array([30,29,31],'f')-donor)*limbus[:,:,None]*.9
        sclera=np.full_like(donor,[159,167,180])
        corners=_ramp((abs(x)-6)/6.5)
        sclera-=corners[:,:,None]*np.array([64,69,43],'f')
        for _ in range(16):
            # Small branching vessels attenuate toward the limbus.
            origin=rng.uniform(-6,6)
            line=origin+.33*np.sin(x*1.25+origin)+.115*np.sin(x*4+origin)+x*rng.uniform(-.24,.24)
            sclera-=(corners*np.exp(-((z-line)/.085)**2))[:,:,None]*np.array([18,24,4],'f')
        layer=donor+(sclera-donor)*_ramp((r-width+.14)/.54)[:,:,None]
        layer*=1-.24*_ramp((z-.4)/3.3)[:,:,None]
        layers.append(np.clip(layer,0,255).astype('uint8'))
    data.update(iris=iris,iris_faces=faces,iris_uv=uv[faces])
    cv.imwrite(str(folder/(role+'-eye.png')),np.hstack(layers))
