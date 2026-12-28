"""Offline sound edit. Run with Python 3, NumPy, SciPy, curl and ffmpeg (libmp3lame).
Optional first argument is a directory of cached Freesound MP3 previews.
"""
from pathlib import Path
from subprocess import run, PIPE
from tempfile import TemporaryDirectory
import sys

import numpy as np
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve

# CC0 1.0 sources (https://creativecommons.org/publicdomain/zero/1.0/).
# Each recording's details and declaration: https://freesound.org/s/<number>/
credits = {
    637945: (612689, 'kyles / lake at boats'),
    637555: (612689, 'kyles / shoes on stone'),
    733549: (12098105, 'propmade / willow leaves'),
    865323: (5828667, 'newlocknew / rain on undergrowth'),
    321994: (2485845, 'chrisfurby / golden oriole'),
    668647: (1431924, 'tec_studio / bronze bell'),
    549882: (8234803, 'guynoland / horses on cobblestones'),
    521984: (8956746, 'C-V / children playing'),
    335192: (2773137, 'ShrimpPizza / tofu vendor, Chengdu'),
    479579: (2524442, 'craigsmith / Mandarin market voices'),
    482822: (2524442, 'craigsmith / young women speaking Mandarin'),
    401906: (1441734, 'Lenguaverde / Jingshan Park crowd'),
    401908: (1441734, 'Lenguaverde / Beijing conversation'),
    440205: (623488, 'blaukreuz / multilingual pedestrian crowd'),
    764348: (11744683, 'ShangusBurger / American English walla'),
}

rate = 32000
out = Path(__file__).parent


def frames(seconds):
    return round(seconds * rate)


def gain(db):
    return 10 ** (db / 20)


def level(x, db):
    return x * (gain(db) / np.sqrt(np.mean(x * x)))


def take(number, start, seconds, lo=90, hi=11500, speed=1):
    path = cache / f'{number}.mp3'
    if not path.exists():
        author, _ = credits[number]
        url = f'https://cdn.freesound.org/previews/{number // 1000}/{number}_{author}-hq.mp3'
        run(['curl', '-fsSL', url, '-o', path], check=True)
    data = run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', path,
                '-t', str(seconds), '-ar', str(rate), '-ac', '2', '-f', 'f32le', '-'],
               check=True, stdout=PIPE).stdout
    x = np.frombuffer(data, np.float32).reshape(-1, 2)
    if len(x) < frames(seconds - .04):
        raise ValueError(f'Short take from {number}: {len(x)/rate}s')
    if speed != 1:
        x = resample_poly(x, 100, round(speed * 100), axis=0)
    return sosfilt(butter(3, [lo, hi], 'bandpass', fs=rate, output='sos'), x, axis=0)


def soften(x, seconds):
    ramp = np.sin(np.linspace(0, np.pi / 2, frames(seconds))) ** 2
    if x.ndim == 2:
        ramp = ramp[:, None]
    x[:len(ramp)] *= ramp
    x[-len(ramp):] *= ramp[::-1]
    return x


def bed(number, start, length, db, lo=90, hi=11500):
    # Overlap the last second onto the first, with the splice in continuous audio.
    x = take(number, start, length + 1, lo, hi)
    angle = np.linspace(0, np.pi / 2, rate)[:, None]
    x[:rate] = x[:rate] * np.sin(angle) + x[-rate:] * np.cos(angle)
    return level(x[:-rate], db)


def place(mix, at, x, db, left, right, fade=.35):
    # Equal power pan along the walk; sound is closest on the centre line.
    dry = level(x.mean(axis=1), db) if x.ndim == 2 else level(x, db)
    location = np.linspace(left, right, len(dry))
    dry *= 1 - .43 * location ** 2
    angle = (location + 1) * np.pi / 4
    stereo = dry[:, None] * np.column_stack([np.cos(angle), np.sin(angle)])
    # Subtle, decorrelated returns from paving and the far bank.
    for channel, ms in enumerate([31, 43]):
        lag = frames(ms / 1000)
        stereo[lag:, channel] += .14 * dry[:-lag]
        stereo[lag*4:, channel] += .06 * dry[:-lag*4]
    mix[frames(at):frames(at)+len(dry)] += soften(stereo, fade)


def save(name, x, db, sources, kbps=112):
    x = level(x, db)
    # Gentle saturation catches isolated shoe and raindrop peaks only.
    x = .82 * np.tanh(x / .82)
    comment = '; '.join(f'{credits[i][1]} freesound.org/s/{i}' for i in sources)
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(rate), '-ac', str(1 if x.ndim == 1 else 2),
         '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-metadata', f'comment=Adapted CC0: {comment}',
         out / f'{name}.mp3'], input=x.astype('<f4').tobytes(), check=True)


def causeway():
    old = bed(479579, 5, 36, -33, 180, 2900)
    # A hawker carries across the stalls, a carriage passes, children run back.
    place(old, .65, take(335192, .4, 4.72, 220, 3650, .92), -25, -.38, -.81)
    place(old, 2.8, take(549882, 12, 19, 115, 7200), -26, .98, -.99, 3.2)
    place(old, 5.9, take(521984, 79, 11, 440, 7000), -27, -.86, .91, 1.25)
    place(old, 14.6, take(479579, 42, 6, 165, 4700), -26, .72, .29)
    place(old, 20.1, take(335192, 5.25, 4.45, 180, 3000, .89), -25, .35, .86)
    place(old, 22.2, take(521984, 171, 12, 450, 6100), -28, .75, -.98, 1.45)
    place(old, 27, take(549882, 38, 8, 100, 5100, .96), -31, -.6, -.95, 1.5)
    save('market', old, -26, [479579, 335192, 549882, 521984])

    new = bed(401906, 2, 37, -31, 130, 6800) + bed(440205, 71, 37, -34, 175, 6800)[:, ::-1]
    place(new, 1, take(764348, 9, 12, 165, 4200), -28, .92, -.79, 1.8)
    place(new, 16, take(440205, 7, 9, 170, 5800), -27, -.91, .75, 1.5)
    for at, speed, start, end in [(1.3, 1, -.9, .86), (11.2, 1.08, .8, -.98), (20.9, .94, .95, .12), (29, 1.03, -.45, -.95)]:
        place(new, at, take(637555, 0, 6.6, 80, 9500, speed), -30, start, end, .48)
    # A live phone exchange: the nearby speaker against a narrow, compressed
    # return channel. A quiet two-note join cue follows the moving handset.
    for at, girl, man, side in [(5, 4, 12, -1), (24, 38, 20, 1)]:
        place(new, at, take(482822, girl, 6.9, 160, 6600, 1.02), -25, side*.24, side*.89)
        remote = take(401908, man, 4.8, 590, 3200)
        place(new, at+4.6, np.tanh(level(remote, -6)), -29, side*.32, side*.92)
        t = np.arange(frames(.31)) / rate
        cue = sum(np.sin(t*2*np.pi*hz) * np.exp(-np.maximum(t-delay, 0)*22) * (t >= delay)
                  for hz, delay in [(1170, 0), (1560, .1)])
        place(new, at+3.7, cue, -39, side*.52, side*.55, .006)
    save('visitors', new, -26, [401906, 440205, 764348, 637555, 482822, 401908])


def shore():
    save('shore', bed(637945, 4, 24, -32, 85, 8400), -32, [637945], 96)
    rain = bed(865323, 29, 22, -35, 380) + bed(733549, 2, 22, -32, 135, 8100)
    save('spring', rain, -33, [865323, 733549], 112)
    # Six isolated, unwarped oriole calls, two seconds each for Web Audio.
    calls = []
    for start in [1.8, 19.3, 31.4, 39.65, 48.45, 95.55]:
        call = take(321994, start, 2, 760, 6200).mean(axis=1)
        calls.append(level(soften(call, .29), -32))
    save('oriole', np.concatenate(calls), -32, [321994], 64)


def bronze():
    # Lower the small bronze field recording into the range of a great bell.
    # Extend the measured 145 / 318 Hz modes, with a slow beating doublet.
    hit = take(668647, 0, 7.8, 78, 7600, .60).mean(axis=1)
    t = np.arange(len(hit)) / rate
    tone = sum(a * np.sin(hz * 2*np.pi*t) * np.exp(-t/tau) for hz, a, tau in [
        (87, 1, 3.5), (87.43, .45, 3.1), (190.8, .46, 2.7), (191.53, .19, 2.4), (274.2, .14, 1.5)])
    dry = level(hit, -29) + level(tone * (1-np.exp(-t*12)), -30)
    rng = np.random.default_rng(913)
    stereo = []
    for reflections in [[(.022, .23), (.41, .19), (.88, .08)], [(.037, .21), (.28, .23), (.71, .09)]]:
        u = np.arange(frames(3)) / rate
        ir = rng.normal(size=len(u)) * np.exp(-u * 2.4) * np.minimum(1, u*13) * .004
        ir[0] = 1
        for lag, amplitude in reflections:
            ir[frames(lag)] += amplitude
        stereo.append(fftconvolve(dry, ir))
    bell = np.column_stack(stereo)
    bell[-rate:] *= np.linspace(1, 0, rate)[:, None]
    save('bronze', bell, -26, [668647], 96)


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        cache = Path(sys.argv[1] if len(sys.argv) > 1 else folder)
        causeway()
        shore()
        bronze()
