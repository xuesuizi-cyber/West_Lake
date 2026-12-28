"""Build continuous dyed silk and ramie maps from the original Codex fabric plates."""
from pathlib import Path
import numpy as np
import cv2 as cv

root=Path(__file__).resolve().parents[1]
out=root/'textures'
for name,size,amplitude in [('damask',.34,.3),('ramie',.22,.39)]:
    cloth=cv.imread(str(root/f'art/{name}.png')).astype('f')/255
    n=cloth.shape[0]
    # Remove lens falloff, then blend opposite edges in the interior of each tile.
    luminance=cloth.mean(axis=2)
    base=cv.GaussianBlur(luminance,(0,0),54)
    height=(luminance-base)
    for axis in (0,1):
        height=np.roll(height,n//2,axis=axis)
        mix=(1-np.minimum(1,np.abs(np.arange(n)-n//2)/66))**.55
        height=height+(np.roll(height,n//3,axis=axis)-height)*mix.astype('f').reshape((-1,1) if axis==0 else (1,-1))
    height/=height.std()
    down=(np.roll(height,1,axis=0)-np.roll(height,-1,axis=0))*.5
    across=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*.5
    normal=np.dstack((np.ones_like(across),-amplitude*down,-amplitude*across))
    normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    tint=np.clip((.862+height*.075)[:,:,None]*[.97,1,1.025],0,1)
    rough=np.clip((.57 if name=='damask' else .84)-height*.066,.24,.97)
    for suffix,arr in [('',tint),('_normal',(normal+1)*.5),('_rough',rough)]:
        cv.imwrite(str(out/(name+suffix+'.png')),np.uint8(arr*255))
