"""Bake the visitor scans' glTF fallback and finer virtual texture levels."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'textures/visitors'
OUTPUT = ROOT / 'public/visitors'
MANIFEST = ROOT / 'src/visitorPages.json'
ACTORS = ('HSR0028', 'HSR0040', 'HSR0081', 'HSR0102', 'HSR0161')
BASE = 2048
PAGE = 512
GUTTER = 1  # one full bilinear footprint, even at a four-way corner

# Sum four linear-light samples in uint16, then quantize just once. Process
# strips so the working set doesn't include a 16K float RGB image.
s = np.arange(256) / 255
linear = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
DECODE = np.rint(linear * 16383).astype(np.uint16)
l = np.arange(65533) / 65532
ENCODE = np.rint(np.where(l <= .0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - .055) * 255).astype(np.uint8)


def halve(image):
    size = len(image) // 2
    result = np.empty((size, size, 3), np.uint8)
    for y in range(0, size, 32):
        strip = DECODE[image[y * 2:y * 2 + 64]]
        pairs = strip[::2] + strip[1::2]
        result[y:y + 32] = ENCODE[pairs[:, ::2] + pairs[:, 1::2]]
    return result


def encode(tile):
    ok, png = cv2.imencode('.png', tile, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    if not ok:
        raise ValueError('Cannot encode visitor tile')
    digest = sha256(png).hexdigest()[:20]
    path = OUTPUT / f'{digest}.png'
    if not path.exists():
        path.write_bytes(png)
    return digest


def encode_level(image, pool):
    # Source PNG rows are glTF UV rows (flipY=false). Match glTF REPEAT at
    # the outer edge too. Copy only a single page row for the wrap borders.
    size = len(image)
    for y in range(0, size, PAGE):
        rows = image[np.arange(y - GUTTER, y + PAGE + GUTTER) % size]
        strip = cv2.copyMakeBorder(rows, 0, 0, GUTTER, GUTTER, cv2.BORDER_WRAP)
        tiles = (strip[:, x:x + PAGE + 2 * GUTTER] for x in range(0, size, PAGE))
        yield from pool.map(encode, tiles)


def bake(name, pool):
    image = cv2.imread(str(SOURCES / f'{name}.png'), cv2.IMREAD_UNCHANGED)
    if image is None or image.shape not in ((8192, 8192, 3), (16384, 16384, 3)) or image.dtype != np.uint8:
        raise ValueError(f'Expected an 8-bit RGB scan for {name}')
    levels = []
    while len(image) > BASE:
        print(name, len(image), flush=True)
        levels.append(list(encode_level(image, pool)))
        image = halve(image)
    if not cv2.imwrite(str(SOURCES / f'{name}-mip.png'), image):
        raise OSError(f'Cannot write glTF mip for {name}')
    return levels[::-1]


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        actors = {name: bake(name, pool) for name in ACTORS}
    data = dict(base=BASE, page=PAGE, gutter=GUTTER, actors=actors)
    MANIFEST.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    live = {digest for levels in actors.values() for level in levels for digest in level}
    for path in OUTPUT.glob('*.png'):
        if path.stem not in live:
            path.unlink()


if __name__ == '__main__':
    main()
