"""Unfold the scanned shape of each anatomical plate onto the petal/leaf parameterization."""
from pathlib import Path
import cv2 as cv
import numpy as np

root=Path(__file__).resolve().parents[1]
for key in ('pad','petal'):
    bgr=cv.imread(str(root/'art'/f'lotus-{key}.png'))
    h,w=bgr.shape[:2]
    if key=='petal':
        fg=np.max(bgr,axis=2)>68
        first=np.argmax(fg,axis=1)
        last=w-1-np.argmax(fg[:,::-1],axis=1)
        rows=np.flatnonzero(fg.sum(axis=1)>31)
        yy=np.linspace(rows[0]+4,rows[-1]-5,h)
        left=np.interp(yy,np.arange(h),first)+6
        right=np.interp(yy,np.arange(h),last)-6
        xx=left[:,None]+np.linspace(0,1,w)*(right-left)[:,None]
        bgr=cv.remap(bgr,xx.astype('f'),np.broadcast_to(yy.astype('f')[:,None],(h,w)),cv.INTER_CUBIC)
        cv.imwrite(str(root/'textures/lotus-pale.png'),cv.addWeighted(bgr,.47,np.full_like(bgr,248),.53,0))
    height=cv.cvtColor(bgr,cv.COLOR_BGR2GRAY).astype('f')/255
    gy,gx=np.gradient(cv.GaussianBlur(height,(3,3),.55))
    slope=13 if key=='petal' else 7
    normal=np.stack((np.ones_like(gy),gy*slope,-gx*slope),axis=2)
    normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    cv.imwrite(str(root/'textures'/f'lotus-{key}.png'),bgr)
    cv.imwrite(str(root/'textures'/f'lotus-{key}_normal.png'),np.uint8((normal+1)*127.5))
