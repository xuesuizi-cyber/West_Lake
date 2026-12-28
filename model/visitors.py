"""HSRD-100 photogrammetry at Yingbo. Register the posed, clothed scans in
metres, then move the hands WITH the phones (one rigid grip for both hands).
The same 24 Hz deformation matrices drive the editable rig and WebGL skin.
"""
from math import cos, sin, pi, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import causeways
import puppetry
import procession
from era_cast import _height
from materials import material


# Bridge mark and facing, nape, eye centres (x, y per eye and common z),
# grip pivot. These measurements are in the individual registered rest scans.
_MARKS = {
    'HSR0028': ((-2.44, -2.09, .61), (-.038, .015, 1.416),
                (-.100, -.098, -.051, -.129, 1.490), (-.153, -.088, 1.102)),
    'HSR0102': ((-1.34, -2.438, 2.39), (-.123, .119, 1.463),
                (-.142, .015, -.083, .048, 1.560), (-.096, .06, 1.367)),
    'HSR0081': ((2.291, -.983, -.86), (.046, .149, 1.476),
                (.055, .036, .114, .047, 1.628), (-.085, .08, 1.426)),
    'HSR0040': ((-2.37, 4.53, .83), (0, -.006, 1.595),
                (-.036, -.133, .030, -.138, 1.723), None),
    'HSR0161': ((2.41, 2.973, -.861), (-.021, .013, 1.533),
                (-.052, -.089, .017, -.087, 1.661), None),
}
_JOINTS = (1, 2, 5, 11)  # torso, head, paired grip, eyelids
_FPS = 24
_PERIOD = 300  # one uncut loop of CMU 18_08 listener motion
_GEOMETRY = Path(__file__).resolve().parents[1]/'art/visitors'


def _ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def _grade(xyz, y, angle):
    # Fit each sole directly to the curved crown of the bridge. Do not tip
    # the actor's standing vertical. The small grade eases out by the knees.
    x, v, h = xyz.T
    longitudinal = x*sin(angle)+v*cos(angle)
    s = np.abs(longitudinal+y)
    slope = 3.66/16.75
    pavement = .009+np.where(s<8.5, 4.06-slope*s*s/17, .4+slope*np.maximum(0, 21-s))
    h += (pavement-_height(y)-.005)*_ease((.41-h)/.32)


def _skin(subject, xyz):
    _, (nx, ny, nz), (lx, ly, rx, ry, ez), pivot = _MARKS[subject]
    x, y, z = xyz.T

    def joints(a, b, weight):
        return (a*16+b)*256+np.rint(255*weight)

    # Contact is immutable up to the ankle. Distribute the tracking data
    # over the legs, with the full translation reached at the pelvic girdle.
    packed = joints(0, 1, _ease((z-.148)/.738))
    head = _ease((z-nz+.052)/.108)*_ease((.168-np.abs(x-nx))/.044)*_ease((.203-np.abs(y-ny))/.055)
    active = head>0
    packed[active] = joints(1, 2, head[active])
    if pivot:
        if subject=='HSR0028':
            hand = _ease((-.090-y)/.108)*_ease((1.35-z)/.095)*_ease((z-.998)/.127)*_ease((-x+.015)/.075)
        else:
            hand = _ease((-.045-y)/.168)*_ease((z-1.09)/.23)
        active = hand>0
        packed[active] = joints(1, 5, hand[active])
    for ex, ey in ((lx,ly),(rx,ry)):
        lids = _ease((.024-abs(x-ex))/.011)*_ease((.017-abs(z-ez))/.011)*_ease((.03-abs(y-ey))/.015)
        active = lids>0
        packed[active] = joints(2, 11, lids[active])
    return packed.astype(np.float32)


def _glass(subject):
    # Reflective glass was not reconstructed in the two raised phones. Seat
    # a rounded case between their actual captured edges and fingertips.
    if subject=='HSR0081':
        centre, sx, sz, lean, slope, tilt = (.104,-.512,1.544), .049, .081, .224, .080, .129
    else:
        centre, sx, sz, lean, slope, tilt = (.085,-.25,1.544), .039, .077, -.044, .675, .107
    u = Vector((1,slope,-lean)).normalized()
    v = Vector((lean,tilt,1)).normalized()
    n = u.cross(v).normalized()
    u = v.cross(n).normalized()
    c = Vector(centre)
    corners = []
    for i in range(4):
        for j in range(6):
            a = (i+j/5)*pi/2
            corners.append(((sx-.008)*(1 if i in (0,3) else -1)+.008*cos(a),
                            (sz-.008)*(1 if i<2 else -1)+.008*sin(a)))
    points = [c+n*d+x*u+z*v for d in (-.006,.006) for x,z in corners]
    count = len(corners)
    faces = []
    for i in range(count):
        k = (i+1)%count
        faces.extend([(i,k,k+count),(i,k+count,i+count)])
    for i in range(1,count-1):
        faces.extend([(0,i+1,i),(count,i+count,i+1+count)])
    return np.array(points,np.float32), np.array(faces,np.int32)


def _place(scene, subject, bridge):
    (x, y, yaw), _, _, _ = _MARKS[subject]
    with np.load(_GEOMETRY/(subject+'.npz')) as archive:
        xyz, faces = archive['xyz'], archive['faces']
        uv = archive['uv'][archive['corners']].reshape(-1,2)
    _grade(xyz, y, yaw)
    packed = _skin(subject,xyz)
    n = len(faces)
    if subject in ('HSR0081','HSR0102'):
        case, triangles = _glass(subject)
        faces = np.vstack((faces,triangles+len(xyz)))
        xyz = np.vstack((xyz,case))
        uv = np.vstack((uv,np.zeros((triangles.size,2),np.float32)))
        packed = np.append(packed, np.full(len(case),5*4096,np.float32))

    name = 'Today_Scan'+subject[3:]
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(xyz))
    data.vertices.foreach_set('co',xyz.ravel())
    data.loops.add(faces.size)
    data.loops.foreach_set('vertex_index',np.ascontiguousarray(faces,dtype=np.int32).ravel())
    data.polygons.add(len(faces))
    data.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
    data.polygons.foreach_set('use_smooth',np.arange(len(faces))<n)
    data.materials.append(material(subject))
    if len(faces)>n:
        data.materials.append(material('black'))
        data.polygons.foreach_set('material_index',(np.arange(len(faces))>=n).astype(np.int32))
    data.update(calc_edges=True)
    data.uv_layers.new().data.foreach_set('uv',uv.ravel())
    data.attributes.new('_gesture','FLOAT','POINT').data.foreach_set('value',packed)
    actor = bpy.data.objects.new(name,data)
    scene.collection.objects.link(actor)
    actor.matrix_world = Matrix.Rotation(bridge,4,'Z') @ Matrix.Translation((x,y,_height(y))) @ Matrix.Rotation(yaw,4,'Z')
    actor['Scan'] = 'Digital Reality Lab · HSRD-100 · '+subject
    return actor


def _clip(subject):
    _, neck, eyes, grip = _MARKS[subject]
    phase = list(_MARKS).index(subject)*2.43
    for frame in range(_PERIOD):
        t = (frame/_FPS + phase) % (_PERIOD/_FPS)
        pose = procession.sample_motion('idle',t)
        moving = puppetry._hold(t,1.24,2.54,4.52,6.39)
        glance = puppetry._hold(t,6.41,7.89,9.78,11.48)
        gain = .77 if grip else 1.06
        body = puppetry._hinge(pose[3]*gain,-pose[5]*gain,pose[4]*gain,(0,0,.936),
                                (pose[0]*1.37,-pose[2],pose[1]+.003*sin(4*tau*t/12.5)))
        pitch = pose[6]*(.28 if grip else .98)
        yaw = pose[7]*(.34 if grip else 1.12)
        if subject=='HSR0028':
            pitch -= .218*glance
            yaw += .173*glance
        elif not grip:
            yaw += (.213 if subject=='HSR0040' else -.162)*moving
        head = body @ puppetry._hinge(pitch,-.51*pose[8],yaw,neck)
        if grip:
            # Raise the phone for the picture, hold, lower to look at the
            # result. The flex is at the shoulder or elbow, never the glass.
            swing = .117 if subject=='HSR0028' else .089
            hand = body @ puppetry._hinge(swing*(moving-.57)+pose[9]*.17,pose[11]*.12,
                                          .055*glance+.14*pose[10],grip)
        else:
            hand = body
        blink = max(puppetry._hold(t,a,a+.079,a+.115,a+.254) for a in (1.42,5.97,9.32))
        lid = Matrix.Identity(4)
        lid[2][2] = 1-.89*blink
        lid[2][3] = (eyes[-1]-.0015)*.89*blink
        yield body, head, hand, head@lid


def _animate(obj, subject, scene):
    _, nape, eyes, grip = _MARKS[subject]
    _, used = puppetry._bind(obj)
    limbs = {3:(Vector(nape),Vector(grip)+Vector((0,.075,-.11)),Vector(grip))} if grip else {}
    arm = puppetry._armature(obj,'visitor',False,limbs,used,eyes[-1]-.0015,None)
    take = puppetry._Take(arm)
    bones = arm.pose.bones
    frames = np.arange(1,scene.frame_end+1)
    clip = list(_clip(subject))
    indices = (frames-1)%_PERIOD
    for joint, i in ((1,0),(2,1),(5,2)):
        if joint not in used:
            continue
        bone = bones[puppetry._NAMES[joint]]
        rest = bone.bone.matrix_local
        inv = rest.inverted()
        samples = []
        for pose in clip:
            delta = pose[i] if i==0 else pose[0].inverted()@pose[i]
            matrix = inv@delta@rest
            samples.append((*matrix.translation, *matrix.to_quaternion()))
        take.pose(bone,frames,np.asarray(samples)[indices])
    values = np.array([(p[1].inverted()@p[3])[2][2] for p in clip])[indices]
    take.curve(bones['Eyelids'].path_from_id('scale'),1,frames,values,'Eyelids')


def populate(scene):
    bridge = causeways._alignment()[0][0][2]
    previous = bpy.context.view_layer.objects.active
    for subject in _MARKS:
        actor = _place(scene,subject,bridge)
        _animate(actor,subject,scene)
    bpy.context.view_layer.objects.active = previous
    scene.frame_set(1)


def palette(out):
    # Column-major 4x4 matrices in Three's Y-up coordinates. Only store the
    # joints used by the rigid phones, gaze, blink and planted standing pose.
    basis = Matrix.Rotation(-pi/2,4,'X')
    inverse = basis.inverted()
    data = np.empty((len(_MARKS),_PERIOD,len(_JOINTS),4,4),dtype='<f4')
    for i, subject in enumerate(_MARKS):
        for f, pose in enumerate(_clip(subject)):
            for j, matrix in enumerate(pose):
                data[i,f,j] = (basis@matrix@inverse).transposed()
    data.tofile(out/'visitors.bin')
    return dict(fps=_FPS, frames=_PERIOD, joints=_JOINTS,
                cast=['Today_Scan'+subject[3:] for subject in _MARKS])
