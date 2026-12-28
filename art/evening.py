"""Blend the photographic Changqiao cloud strip into the captured sky dome.

A weather plate, never a rendered landscape: the foreground, pagoda, ridges,
boats and reflected images are all separate geometry. Angles are radians.
"""
from pathlib import Path
import cv2 as cv
import numpy as np

source=Path(__file__).resolve().parent
out=source.parent/'public'
sky=cv.imread(str(out/'qwantani_sunset_puresky.hdr'),cv.IMREAD_UNCHANGED)
cloud=cv.imread(str(source/'xizhao-clouds.jpg')).astype(np.float32)/255
cloud=np.power(cloud,2.22)
h,w=sky.shape[:2]
longitude=(np.arange(w,dtype='f')+.5)/w
relative=((longitude-.6+.5)%1-.5)*(2*np.pi)


def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


# The native source disc must not survive separately from the animated sun.
for top in range(0,h,96):
    part=sky[top:top+96]
    elev=(.5-(np.arange(top,top+len(part),dtype='f')+.5)/h)[:,None]*np.pi
    y=np.abs(elev)
    # A continuous azimuthal mapping, not a rectangular patch on a dome.
    # Stretch the same bank of clouds toward both sides of the lake.
    u=(.5+.49*np.tanh(1.5*relative-.11))*(cloud.shape[1]-1)
    v=(1-(y-.011)/.384)*(cloud.shape[0]-1)
    a,b=np.broadcast_arrays(u,v)
    band=cv.remap(cloud,a,b,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
    # Warm glancing light through the cloud, cooler as the zenith comes in.
    tint=np.array([.68,.84,1.29],dtype='f')
    band=np.maximum(0,band)**1.22*tint
    part*=np.minimum(1.,2.3/np.maximum(part.max(axis=2,keepdims=True),.001))
    part*=np.array([.28,.29,.34],dtype='f')
    mask=ease((.66-y)/.39)*ease((2.4-np.abs(relative)) / 1.62)
    part+=(band-part)*mask[:,:,None]
    attenuation=np.exp(-12.6*y)[:,:,None]
    part[:]=part*(1-.77*attenuation)+np.array([.036,.346,1.08],dtype='f')*attenuation
    halo=np.exp(-10*np.hypot(relative-.021,y-.083))[:,:,None]
    part+=halo*np.array([.063,.37,1.22],dtype='f')
if not cv.imwrite(str(out/'xizhao.hdr'),sky):raise IOError('Saving Xizhao weather plate failed')
