from pathlib import Path
import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter

art=Path(__file__).resolve().parent
out=art.parent/'public'
# AWS Terrain Tiles, Terrarium RGB, 12/3414..3415/1685..1687
rgb=np.vstack([np.hstack([cv.imread(str(art/f'terrain/{x}-{y}.png')) for x in (3414,3415)]) for y in (1685,1686,1687)]).astype(np.float32)
np.save(art/'elevation.npy',rgb[:,:,2]*256+rgb[:,:,1]+rgb[:,:,0]/256-32768)
# Periodic anisotropic slope maps, superimposed at three drift velocities in WebGL.
rng=np.random.default_rng(1632)
surface=np.zeros((512,512))
for d in (1.3,3,7,16):
    noise=gaussian_filter(rng.normal(size=surface.shape),(d,d*2.4),mode='wrap')
    surface+=noise/noise.std()*d**.74
v,u=np.gradient(surface)
n=np.stack([-u,-v,np.ones_like(v)*v.std()*2.5],axis=2)
n/=np.linalg.norm(n,axis=2,keepdims=True)
cv.imwrite(str(out/'ripples.webp'),np.uint8((n[:,:,::-1]+1)*127.5),[cv.IMWRITE_WEBP_QUALITY,94])
