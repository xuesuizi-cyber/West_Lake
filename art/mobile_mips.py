"""Bake mobile texture ladders after packing: python3 art/mobile_mips.py."""

from hashlib import sha256
import json
from pathlib import Path
import re

import cv2 as cv
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MODEL = re.compile(r'[0-9a-f]{20}\.gltf')
MIP = re.compile(r'[0-9a-f]{20}\.(png|hdr)')

s = np.arange(65536) / 65535
LINEAR = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4).astype(np.float32)
LINEAR8 = LINEAR[::257].copy()
ENCODED = np.where(s <= .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055)
SRGB = {dtype: np.rint(ENCODED * np.iinfo(dtype).max).astype(dtype) for dtype in (np.uint8, np.uint16)}


def sources(root):
    views = root / 'public/views'
    roles = {}
    for model in sorted(views.glob('*.gltf')):
        if not MODEL.fullmatch(model.name):
            continue
        gltf = json.loads(model.read_bytes())
        images = gltf.get('images', [])
        for image in images:
            name = image['uri']
            if not re.fullmatch(r'[0-9a-f]{20}\.(png|jpe?g)', name):
                raise ValueError(f'Unexpected packed texture: {name}')
            roles.setdefault(name, ('color', None))
        for material in gltf.get('materials', []):
            pbr = material.get('pbrMetallicRoughness', {})
            for key, info in [('normalTexture', material), ('occlusionTexture', material),
                              ('metallicRoughnessTexture', pbr), ('baseColorTexture', pbr)]:
                if key not in info:
                    continue
                texture = gltf['textures'][info[key]['index']]
                name = images[texture['source']]['uri']
                if key == 'baseColorTexture':
                    # environment.js converts the BLEND crowns to alpha-tested foliage.
                    if material.get('name', '').startswith('crown'):
                        cutoff = .32
                    elif material.get('alphaMode') == 'MASK':
                        cutoff = material.get('alphaCutoff', .5)
                    else:
                        continue
                    opacity = pbr.get('baseColorFactor', [1] * 4)[3]
                    if 0 < cutoff <= opacity:
                        roles[name] = ('color', int(np.ceil(255 * cutoff / opacity)))
                else:
                    roles[name] = ('normal' if key == 'normalTexture' else 'data', None)
    for name, role in sorted(roles.items()):
        yield views / name, *role
    scenes = json.loads((root / 'src/views.json').read_bytes())
    for sky in sorted({scene['sky'] for scene in scenes.values() if scene.get('sky')}):
        if not re.fullmatch(r'[\w.-]+\.hdr', sky):
            raise ValueError(f'Unexpected sky: {sky}')
        yield root / 'public' / sky, 'sky', None


def area(image, size):
    return cv.resize(image, size, interpolation=cv.INTER_AREA)


def normal_mip(image, size):
    # Average signed tangent vectors before normalizing, not quantized RGB.
    vector = np.empty((*size[::-1], 3), np.float32)
    for i in range(3):
        vector[:, :, i] = area(cv.extractChannel(image, i).astype(np.float32), size)
    peak = np.iinfo(image.dtype).max
    vector -= peak / 2
    length = np.sqrt(np.einsum('ijk,ijk->ij', vector, vector))
    zero = length == 0
    vector[zero] = (1, 0, 0)  # +Z in OpenCV's BGR order
    length[zero] = 1
    vector /= length[:, :, None]
    vector *= peak / 2
    vector += peak / 2
    result = np.rint(vector).clip(0, peak).astype(image.dtype)
    if image.shape[2] == 4:
        result = cv.merge((*cv.split(result), area(image[:, :, 3], size)))
    return result


def color_mip(image, size):
    # Work a channel at a time so a 4K map never needs a float RGBA copy.
    result = np.empty((*size[::-1], *image.shape[2:]), image.dtype)
    encode = SRGB[image.dtype.type]
    if image.ndim == 2:
        image, result = image[:, :, None], result[:, :, None]
    alpha = None
    if image.shape[2] == 4:
        alpha = image[:, :, 3].astype(np.float32)
        weight = area(alpha, size)
        result[:, :, 3] = np.rint(weight)
        clear = weight == 0
        weight[clear] = 1
    for i in range(min(3, image.shape[2])):
        source = cv.extractChannel(image, i)
        channel = cv.LUT(source, LINEAR8) if image.dtype == np.uint8 else LINEAR[source]
        if alpha is None:
            reduced = area(channel, size)
        else:
            # Retain the plates' color bleed in fully transparent texels for
            # bilinear sampling, but never mix it into visible straight RGB.
            bleed = area(channel, size)
            channel *= alpha
            reduced = area(channel, size)
            reduced /= weight
            reduced[clear] = bleed[clear]
        reduced *= 65535
        result[:, :, i] = encode[np.rint(reduced).clip(0, 65535).astype(np.uint16)]
        del channel
    return result[:, :, 0] if result.shape[2] == 1 else result


def coverage_lut(alpha, cutoff, target):
    # Choose the threshold with the nearest passing fraction. Prefer the
    # original threshold on ties and never turn zero alpha into coverage.
    hist = cv.calcHist([alpha], [0], None, [256], [0, 256]).ravel()
    passing = hist[::-1].cumsum(dtype=np.float64)[::-1]
    error = abs(passing - target * alpha.size)
    candidates = np.flatnonzero(error[1:] == error[1:].min()) + 1
    threshold = candidates[np.argmin(abs(candidates - cutoff))]
    scale = (cutoff - .5) / (threshold - .5)
    return np.rint(np.arange(256) * scale).clip(0, 255).astype(np.uint8)


def save_level(output, image, ext):
    params = [cv.IMWRITE_PNG_COMPRESSION, 3] if ext == '.png' else []
    ok, data = cv.imencode(ext, image, params)
    if not ok:
        raise ValueError(f'Cannot encode {ext} mip')
    name = sha256(data).hexdigest()[:20] + ext
    path = output / name
    if not path.exists() or path.stat().st_size != data.nbytes:
        temp = path.with_suffix('.tmp')
        temp.write_bytes(data)
        temp.replace(path)
    return [name, data.nbytes, image.shape[1], image.shape[0]]


def bake(path, role, cutoff, output):
    if role == 'sky':
        image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
        if image is None or image.dtype != np.float32:
            raise ValueError(f'Cannot read HDR {path}')
        height, width = image.shape[:2]
        sizes = [(w, max(1, round(height * w / width))) for w in (2048, 1024) if w < width]
    else:
        with Image.open(path) as source:
            width, height = source.size
        sizes = []
        w, h = width, height
        while max(w, h) > 384:
            w, h = max(1, w // 2), max(1, h // 2)
            sizes.append((w, h))
        if sizes:
            image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
            if image is None or image.dtype not in (np.uint8, np.uint16):
                raise ValueError(f'Cannot decode integer texture: {path}')
            if cutoff and image.ndim == 3 and image.shape[2] == 4:
                target = np.mean(image[:, :, 3] >= cutoff * (np.iinfo(image.dtype).max // 255))
            else:
                cutoff = None
    levels = [[path.name, path.stat().st_size, width, height]]
    reduce = {'normal': normal_mip, 'color': color_mip, 'data': area, 'sky': area}[role]
    for size in sizes:
        image = reduce(image, size)
        if cutoff:
            # Scale only the exported alpha, not the input to the next filter.
            alpha = cv.extractChannel(image, 3)
            byte_alpha = alpha if alpha.dtype == np.uint8 else np.uint8(alpha / 257)
            image[:, :, 3] = cv.LUT(byte_alpha, coverage_lut(byte_alpha, cutoff, target)).astype(image.dtype) * (np.iinfo(image.dtype).max // 255)
        levels.append(save_level(output, image, '.hdr' if role == 'sky' else '.png'))
        if cutoff:
            image[:, :, 3] = alpha
    return levels[::-1]


def write_json(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    temp.replace(path)


def main(root=ROOT):
    output = root / 'public/mips'
    output.mkdir(parents=True, exist_ok=True)
    manifest = root / 'src/mobileMips.json'
    cache = root / 'work/mobilemips/recipes.json'
    cache.parent.mkdir(parents=True, exist_ok=True)
    previous = json.loads(manifest.read_bytes()) if manifest.exists() else {}
    cached = json.loads(cache.read_bytes()) if cache.exists() else {}
    version = sha256(Path(__file__).read_bytes()).hexdigest()
    recipes, result = {}, {}
    for path, role, cutoff in sources(root):
        # Packed filenames are immutable content IDs. Sky filenames are not.
        digest = path.name
        if role == 'sky':
            with path.open('rb') as stream:
                h = sha256()
                while chunk := stream.read(1024 * 1024):
                    h.update(chunk)
                digest = h.hexdigest()
        recipe = [version, digest, role, cutoff, path.stat().st_size]
        recipes[path.name] = recipe
        levels = previous.get(path.name)
        if not (levels and cached.get(path.name) == recipe and all(
                MIP.fullmatch(name) and (output / name).is_file() and (output / name).stat().st_size == size
                for name, size, _, _ in levels[:-1])):
            levels = bake(path, role, cutoff, output)
        result[path.name] = levels
    write_json(manifest, result)
    write_json(cache, recipes)
    # A file is ours to retire only if it was a generated level in the last
    # successful manifest, not merely because it lives under public/mips.
    live = {row[0] for levels in result.values() for row in levels[:-1]}
    for levels in previous.values():
        for name, *_ in levels[:-1]:
            if name not in live and MIP.fullmatch(name):
                (output / name).unlink(missing_ok=True)
    print(f'{len(result)} texture ladders, {len(live)} shared mobile mips')


if __name__ == '__main__':
    main()
