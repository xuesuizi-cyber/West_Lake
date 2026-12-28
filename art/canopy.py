"""Key botanical plates into lightly tinted, straight-alpha crown textures."""
from pathlib import Path

import cv2 as cv
import numpy as np


ART = Path(__file__).resolve().parent
SIZE = 1024


def bleed(rgb, alpha):
    """Extend nearby leaf colour into holes at every mip scale, not just the rim."""
    # Pull premultiplied colours down the pyramid, then push the coarser
    # averages back into empty pixels. Keep the original coverage throughout.
    levels = []
    while alpha.shape[0] > 1:
        levels.append((rgb, alpha))
        size = alpha.shape[0] // 2
        rgb = cv.resize(rgb, (size, size), interpolation=cv.INTER_AREA)
        alpha = cv.resize(alpha, (size, size), interpolation=cv.INTER_AREA)
    rgb /= alpha[0, 0]
    for colour, coverage in reversed(levels):
        rgb = cv.resize(rgb, coverage.shape[::-1])
        rgb *= (1 - coverage)[:, :, None]
        rgb += colour
    return rgb


def canopy(species):
    bgr = cv.imread(str(ART / f'canopy-{species}.png')).astype(np.float32)
    b, g, r = cv.split(bgr)
    # Pink and white petals were photographed against blue. Use the red
    # channel rather than green to avoid cutting out deep crimson buds.
    if species == 'peach':
        screen = (255, 0, 0)
        contrast = 255 - b + np.maximum(r, g)
    else:
        screen = (255, 255, 255)
        contrast = 255 - np.minimum(np.minimum(b, g), r)

    # Estimate full coverage from neighbouring leaf interiors. The floor
    # rejects minor screen variations in the gaps between fine needles.
    solid = cv.dilate(contrast, np.ones((5, 5), np.uint8))
    alpha = np.clip((contrast - 16) / np.clip(solid - 36, 115, 185), 0, 1)
    a = alpha[:, :, None]
    bgr -= (1 - a) * np.float32(screen)
    bgr /= np.maximum(a, .01)
    np.clip(bgr, 0, 255, out=bgr)

    # Leave most of the hue to the material, but retain leaf-to-leaf
    # variation and darker veins, needles and stems beneath its tint.
    luma = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
    value = 118 + .59 * luma
    bgr *= .12
    bgr += (value - .12 * luma)[:, :, None]
    np.minimum(bgr, 255, out=bgr)
    alpha *= np.minimum(.99, 1.04 - .00055 * luma)

    # Resample premultiplied so partial pixels never mix with the screen.
    bgr = cv.resize(bgr * a, (SIZE, SIZE), interpolation=cv.INTER_AREA)
    alpha = cv.resize(alpha, (SIZE, SIZE), interpolation=cv.INTER_AREA)
    bgr = bleed(bgr, alpha)
    return np.dstack((bgr, alpha * 255)).round().astype(np.uint8)


if __name__ == '__main__':
    output = ART.parent / 'textures'
    output.mkdir(exist_ok=True)
    for species in ('maple', 'pine', 'willow', 'peach'):
        filename = 'canopy.png' if species == 'maple' else f'canopy-{species}.png'
        if not cv.imwrite(str(output / filename), canopy(species), [cv.IMWRITE_PNG_COMPRESSION, 6]):
            raise OSError(f'Could not write {filename}')
