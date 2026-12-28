"""Retarget CMU Vicon captures. Run with python3 art/mocap.py (NumPy, SciPy).

Source: https://mocap.cs.cmu.edu/subjects/SS/SS_TT.amc and SS.asf
Carnegie Mellon University Graphics Lab Motion Capture Database, NSF EIA-0196217.
07_04 slow walk; 09_01 run; 18_08 and 19_08 conversation (listener and speaker).
The original 120 Hz AMC files are losslessly gzipped; no network at bake time.
"""
from collections import defaultdict
import gzip
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

DIRECTORY = Path(__file__).resolve().parent / 'motion'
UNIT = .0254 / .45


def capture(take):
    """Reconstruct global joint frames and endpoints in CMU metres (+Y up, +Z front)."""
    asf = (DIRECTORY / (take[:2] + '.asf')).read_text()
    bones, tree = asf.split(':bonedata')[1].split(':hierarchy')
    joints = {}
    for block in bones.split('begin')[1:]:
        fields = {line.split()[0]: line.split()[1:] for line in block.splitlines() if line.strip()}
        joints[fields['name'][0]] = fields
    motion = defaultdict(list)
    with gzip.open(DIRECTORY / (take + '.amc.gz'), 'rt') as amc:
        for line in amc:
            if line[0].isalpha():
                name, *channels = line.split()
                motion[name].append(channels)
    root = np.array(motion['root'], float)
    frames = {'root': Rotation.from_euler('xyz', root[:, 3:], degrees=True).as_matrix()}
    positions = {'root': root[:, :3] * UNIT}
    for line in tree.splitlines():
        if not line.strip():
            continue
        parent, *children = line.split()
        for child in children:
            bone = joints[child]
            frame = frames[parent]
            if 'dof' in bone:
                # Acclaim's animated DOFs act in the bone's own (fixed) axis frame.
                basis = Rotation.from_euler('xyz', bone['axis'][:3], degrees=True).as_matrix()
                angles = np.zeros((len(root), 3))
                axes = ['xyz'.index(axis[1]) for axis in bone['dof']]
                angles[:, axes] = motion[child]
                local = Rotation.from_euler('xyz', angles, degrees=True).as_matrix()
                frame = frame @ basis @ local @ basis.T
            frames[child] = frame
            offset = np.array(bone['direction'], float) * float(bone['length'][0]) * UNIT
            positions[child] = positions[parent] + frame @ offset
    return positions, frames


def periodic(data, start, stop, overlap, fps):
    """Blend homologous poses over the cut, not a hold or a reversed replay."""
    block = gaussian_filter1d(data, 2.4, axis=0)[start:stop+overlap].copy()
    ramp = np.arange(overlap) / overlap
    block[:overlap] += (block[-overlap:] - block[:overlap]) * (1-ramp*ramp*(3-2*ramp))[:, None]
    return block[:-overlap:120//fps]


def retarget(take, start, stop, overlap, fps, contacts=None):
    positions, frames = capture(take)
    window = slice(start, stop)
    moving = contacts is not None
    speaking = take == '19_08'
    running = take == '09_01'
    root = frames['root']
    facing = root[window, :, 2].mean(axis=0)
    basis = Rotation.from_euler('y', -np.arctan2(facing[0], facing[2])).as_matrix()
    trunk = frames['thorax']
    inv = trunk.transpose(0, 2, 1)
    origin = positions['root'] @ basis.T
    if moving:
        # Remove linear travel and room calibration drift, not the pelvis rhythm.
        travel = origin[stop] - origin[start]
        origin -= np.outer(np.arange(len(root)) / (stop-start), travel)

    def angles(r):
        return Rotation.from_matrix(r).as_euler('XYZ')

    def channel(data, gain, limit):
        samples = periodic(data, start, stop, overlap, fps)
        samples -= samples.mean(axis=0)
        samples = np.tanh(samples * gain / limit) * limit
        return samples - samples.mean(axis=0)

    tracks = [
        channel(origin, [1.1, 1, .76] if moving else [.87, .9, .55], [.059, .055, .033]),
        channel(angles(basis @ trunk), [.35, .32, .19] if speaking else [.72, .94, .68], [.12, .255, .083]),
        channel(angles(inv @ frames['head']), [.52, .77, .66], [.195, .34, .129]),
    ]
    # The historical mesh names refer to picture left/right, the opposite of
    # CMU's anatomical L/R. Use segment directions, not raw ASF Euler channels:
    # shoulder axes differ between actors, and a lifted arm crosses gimbal lock.
    for side in 'rl':
        arm = positions[side+'humerus'] - positions[side+'clavicle']
        fore = positions[side+'radius'] - positions[side+'humerus']
        arm /= np.linalg.norm(arm, axis=1, keepdims=True)
        fore /= np.linalg.norm(fore, axis=1, keepdims=True)
        local = (inv @ arm[:, :, None])[:, :, 0]
        wrist = (inv @ fore[:, :, None])[:, :, 0]
        bend = -np.arccos(np.clip((arm * fore).sum(1), -1, 1))
        # Elevation around X; axial rotation follows the plane of the forearm.
        shoulder = np.column_stack((-local[:, 2], wrist[:, 0]-local[:, 0], local[:, 0]))
        hand = np.column_stack((bend, wrist[:, 2], wrist[:, 0]-local[:, 0]))
        if moving:
            gain = [1.37 if running else 1.45, .33, .72]
            limit = [.68 if running else .43, .18, .092]
        else:
            gain = [.56, .22, .29] if speaking else [.38, .23, .19]
            limit = [.249, .167, .183] if speaking else [.114, .086, .075]
        tracks.append(channel(shoulder, gain, limit))
        tracks.append(channel(hand, [.71 if moving else .39, .26, .39],
                              [.31 if moving or speaking else .138, .137, .177]))
    tracks.append(channel(angles(basis @ root), [.64, .48 if speaking else .91, .8], [.091, .161, .09]))
    if moving:
        for side, contact in zip('rl', contacts):
            ankle = positions[side+'tibia']
            foot = positions[side+'foot'] - ankle
            angle = np.arctan2(-foot[:, 1], foot[:, 2])
            height = ankle[:, 1] - (positions['root'][:, 1] - origin[:, 1])
            # Fit a neutral shoe to each actor's own flat mid-stance.
            mid = int(contact + (.135 if running else .255)*(stop-start))
            pitch = angle - angle[mid-3:mid+4].mean()
            rise = height - height[mid-3:mid+4].mean()
            sideways = (ankle @ basis.T)[:, 0] - np.arange(len(root))*travel[0]/(stop-start)
            data = np.column_stack((pitch, rise, sideways - sideways[mid]))
            tracks.append(periodic(data, start, stop, overlap, fps))
    result = {'source': take, 'fps': fps}
    if moving:
        result['opposite'] = (contacts[1]-start)/(stop-start)
    result['frames'] = np.column_stack(tracks).round(7).tolist()
    return result


if __name__ == '__main__':
    # Zero-based strike events determined from ankle/forefoot velocity and height.
    clips = {
        'idle': retarget('18_08', 330, 1830, 160, 24),
        'gesture': retarget('19_08', 295, 1815, 160, 24),
        'walk': retarget('07_04', 138, 312, 18, 60, (138, 222)),
        'run': retarget('09_01', 36, 126, 16, 60, (36, 80)),
    }
    (DIRECTORY / 'cast.json').write_text(json.dumps(clips, separators=(',', ':')) + '\n')
