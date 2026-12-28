"""One physical gore of an oil-paper lamp. Top pole at the top of the image."""
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter


def paper():
    shape = (1536, 256)
    rng = np.random.default_rng(827)
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    x, y = (x+.5)/shape[1], (y+.5)/shape[0]
    # Mulberry fibres lie in the direction in which the sheet was lifted.
    # A smaller amount of pulp crosses the long grain at random angles.
    flecks = np.zeros(shape)
    for j in range(15700):
        p = rng.uniform((0,0),shape[::-1])
        tilt = rng.normal(0,.28 if j % 4 else 1.9)
        q = p+rng.uniform(2,19)*np.array([np.sin(tilt),np.cos(tilt)])
        cv2.line(flecks,p.astype(int),q.astype(int),float(rng.uniform(-.04,.064)),1)
    fibre = gaussian_filter(flecks,.56)+rng.normal(0,.008,shape)
    for sigma, amplitude in [(3,.017), (11,.015), (34,.012)]:
        a = gaussian_filter(rng.standard_normal(shape),(sigma*2,sigma),mode='wrap')
        fibre += a*(amplitude/a.std())
    centre = np.exp(-((y-.561)/.314)**2)
    overlap = np.exp(-(np.minimum(x,1-x)/.048)**2)
    waist = 1-.196*overlap-.18*(np.abs(y-.5)*2)**5
    # The wick shines through fewer layers around the middle. A glued
    # overlap above each splint is darker than the rest of the panel.
    warm = np.stack([.88+.12*centre,.56+.29*centre,.242+.28*centre],axis=2)
    return np.uint8(np.clip(warm*(waist+fibre)[...,None],0,1)*255+.5)


if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1]/'textures/moonPaper.jpg'
    if not cv2.imwrite(str(target),paper()[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,99]):
        raise OSError(target)
