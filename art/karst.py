"""Grade CC0 2K scans for the garden bank. Run directly to fetch, or pass a
folder of downloaded Poly Haven JPEGs and the original ambientCG ZIP.

https://polyhaven.com/a/rock_pitted_mossy (Dimitrios Savva, Rico Cilliers)
https://ambientcg.com/a/Moss001 (ambientCG)
"""
from io import BytesIO
from pathlib import Path
import sys
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from PIL import Image


OUT = Path(__file__).resolve().parents[1] / 'textures'
ROCK = 'rock_pitted_mossy'
MOSS = 'Moss001_2K-JPG'


def pixels(data, mode='RGB'):
    with Image.open(data) as image:
        return np.asarray(image.convert(mode), dtype=np.float32)


def save(name, pixels):
    image = Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
    image.save(OUT / (name + '.jpg'), quality=96, subsampling=0)


def normal(name, rgb):
    # Remove scan tilt with one rigid rotation, preserving slopes and GL +Y.
    rgb -= 127.5
    axis = rgb.mean(axis=(0, 1), dtype=np.float64)
    x, y, z = axis / np.linalg.norm(axis)
    u, v = x / (1 + z), y / (1 + z)
    rotation = np.array([[1 - x*u, -x*v, -x], [-y*u, 1 - y*v, -y], [x, y, z]], dtype='f')
    vectors = rgb @ rotation.T
    vectors *= (127.5 / np.linalg.norm(vectors, axis=2))[:, :, None]
    save(name + '_normal', vectors + 127.5)


def prepare(folder=None):
    def source(filename, base):
        if folder is not None:
            return folder / filename
        with urlopen(base + filename, timeout=90) as response:
            return BytesIO(response.read())

    def stone(channel, mode='RGB'):
        return pixels(source(f'{ROCK}_{channel}_2k.jpg',
                             f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{ROCK}/'), mode)

    # 0.85 m repeat. Suppress the sandstone's rusty cast, retaining pale mineral
    # flecks and the original lichen. Use sheltered pits as a moisture mask.
    r, g, b = stone('diff').transpose(2, 0, 1)
    damp = np.clip((236 - stone('ao', 'L')) / 70, 0, 1)
    mineral = (.22*r + .68*g + .10*b - 48) * (.96 - .22*damp)
    lichen = np.clip((g - r + 31) / 36, 0, 1)
    save('karst', np.dstack((mineral - 6*lichen, mineral + 4 + 5*lichen,
                            mineral + 1 - 13*lichen - 4*damp)))
    save('karst_rough', np.clip(1.12*stone('rough', 'L') - 68 - 34*damp, 54, 190))
    normal('karst', stone('nor_gl'))

    # 0.32 m repeat. Deep green live pads with muted fallen needles between.
    with ZipFile(source(MOSS + '.zip', 'https://ambientcg.com/get?file=')) as archive:
        def moss(channel, mode='RGB'):
            with archive.open(f'{MOSS}_{channel}.jpg') as data:
                return pixels(data, mode)

        r, g, b = moss('Color').transpose(2, 0, 1)
        save('liverwort', np.dstack((.40*r + .05*g, .64*g, .32*b + .10*g)))
        save('liverwort_rough', np.clip(moss('Roughness', 'L') + 30, 95, 222))
        normal('liverwort', moss('NormalGL'))


if __name__ == '__main__':
    prepare(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
