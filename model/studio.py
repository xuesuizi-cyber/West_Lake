"""Photographic exposure, atmospheric scattering and cinematography for metric Cycles sets."""
import bpy
from math import atan2, radians, tan, sin, cos, pi
from mathutils import Vector
from pathlib import Path
from materials import material
from director import sample
from practicals import fixtures

ROOT=Path(__file__).resolve().parents[1]
# Captured equirectangular skies. The azimuth and elevation describe the dominant source.
SKIES={
    'su':('kloofendal_misty_morning_puresky',37.18,47,.516,.00117),
    'willow':('kloofendal_misty_morning_puresky',37.18,47,.61,.0031),
    'lotus':('sky',34.1,48,.584,.00125),
    'pools':('qwantani_night_puresky',20.83,50,.096,.00136),
    'leifeng':('xizhao',36,6.15,.58,.00067),
    'nanping':('qwantani_sunset_puresky',35.95,6.15,.36,.0015),
    'moon':('qwantani_night_puresky',20.83,50,.071,.00167),
    'snow':('snow_field_2_puresky',42,7.47,1.15,.0027),
}


def frame(scene,movie):
    bpy.ops.object.camera_add()
    camera=scene.camera=bpy.context.object
    camera.name=f"Lake dolly · {movie['duration']} s"
    camera.data.clip_end=8000
    camera.data.clip_start=.045
    camera.data.sensor_fit='VERTICAL'
    camera.data.dof.use_dof=True
    camera.data.dof.aperture_fstop=5.6
    camera.data.dof.aperture_blades=9
    scene.render.fps=24
    scene.frame_end=movie['duration']*scene.render.fps+1
    for at in range(1,scene.frame_end+1):
        values=sample(movie['track'],(at-1)/(scene.frame_end-1))
        camera.location=values[:3]
        sight=Vector(values[3:6])-camera.location
        fov=values[6]
        camera.rotation_euler=sight.to_track_quat('-Z','Y').to_euler('XYZ',camera.rotation_euler)
        camera.data.lens=camera.data.sensor_height/(2*tan(radians(fov/2)))
        camera.data.dof.focus_distance=sight.length
        for attr in ('location','rotation_euler'):
            camera.keyframe_insert(data_path=attr,frame=at)
        camera.data.keyframe_insert(data_path='lens',frame=at)
        camera.data.dof.keyframe_insert(data_path='focus_distance',frame=at)
    scene.frame_set(1)


def point(name,pos,rgb,watts,radius):
    lamp=bpy.data.lights.new(name,'POINT')
    lamp.energy=watts
    lamp.color=tuple((((rgb>>shift)&255)/255)**2.2 for shift in (16,8,0))
    lamp.shadow_soft_size=radius
    obj=bpy.data.objects.new(name,lamp)
    bpy.context.collection.objects.link(obj)
    obj.location=pos


def skylight(eye,aim,power,size):
    light=bpy.data.lights.new('Sky through the branches','AREA')
    light.shape='DISK'
    light.energy=power
    light.size=size
    light.color=(.91,.977,1)
    bounce=bpy.data.objects.new(light.name,light)
    bpy.context.collection.objects.link(bounce)
    bounce.location=eye
    bounce.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()


def lighting(scene,key,light,color,strength):
    sky,heading,elevation,power,density=SKIES[key]
    direction=Vector(light).normalized()
    bpy.ops.object.light_add(type='SUN',location=(8,-3,30))
    sun=bpy.context.object
    sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    sun.data.color=color
    sun.data.energy=strength
    sun.data.angle=radians({'snow':11,'su':6.7,'willow':6,'lotus':9.3}.get(key,1.35))
    scene.world=bpy.data.worlds.new('Lake atmosphere')
    scene.world.use_nodes=True
    tree=scene.world.node_tree
    n=tree.nodes.new; connect=tree.links.new
    background=tree.nodes.get('Background')
    env=n('ShaderNodeTexEnvironment')
    env.image=bpy.data.images.load(str(ROOT/'public'/f'{sky}.hdr'))
    normal=n('ShaderNodeTexCoord')
    turn=n('ShaderNodeVectorRotate')
    turn.inputs['Axis'].default_value=(0,0,1)
    turn.inputs['Angle'].default_value=-radians(heading)-atan2(direction.y,direction.x)
    connect(normal.outputs['Generated'],turn.inputs['Vector'])
    connect(turn.outputs[0],env.inputs['Vector'])
    tint=n('ShaderNodeMixRGB')
    tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1
    tint.inputs[2].default_value=(.77,.82,1,1) if key=='pools' else (.53,.73,1,1) if key=='moon' else (1,.92,.84,1) if key in ('leifeng','nanping','su') else (1,1,1,1)
    connect(env.outputs[0],tint.inputs[1])
    connect(tint.outputs[0],background.inputs['Color'])
    background.inputs['Strength'].default_value=power
    # Local participating medium keeps the environment outside the fog and in the reflections.
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,68))
    mist=bpy.context.object
    mist.name='Air · valley mist'
    if key=='su':
        mist.location=(0,1170,105)
        mist.scale=(690,1740,117)
    else:
        mist.scale=(380,380,75)
    mist.display_type='WIRE'
    mist['runtime']='atmosphere'
    air=bpy.data.materials.new('Water vapour')
    air.use_nodes=True
    at=air.node_tree
    out=at.nodes.get('Material Output')
    at.nodes.remove(at.nodes.get('Principled BSDF'))
    scattering=at.nodes.new('ShaderNodeVolumeScatter')
    scattering.inputs['Density'].default_value=density
    scattering.inputs['Anisotropy'].default_value=.43
    scattering.inputs['Color'].default_value=(.90,.94,1,1)
    at.links.new(scattering.outputs[0],out.inputs['Volume'])
    mist.data.materials.append(air)
    # A broad soft bounce from the lake and limestone under the eyes.
    for actor in tuple(scene.objects):
        if not actor.name.startswith(('Person_','Song_Person_')):
            continue
        fill=bpy.data.lights.new('Water bounce','AREA')
        fill.shape='DISK'
        fill.size=2.3
        fill.color=(.8,.88,1)
        fill.energy=4 if key=='moon' else 24 if key in ('snow','leifeng') else 26
        obj=bpy.data.objects.new(fill.name,fill)
        bpy.context.collection.objects.link(obj)
        target=actor.matrix_world @ Vector((0,0,1.1 if key=='snow' else 1.55))
        obj.location=target+actor.matrix_world.to_3x3() @ Vector((-.65,-1.84,.66))
        obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    if key=='su':
        from causeways import _alignment, _shots
        eye,aim,_=_shots(_alignment()[0][0],[((2,-5,12),(0,1,4),50)])[0]
        skylight(eye,aim,970,9)
    if key=='willow':
        # Soft sky spill through the four small gaps above the stream.
        for x,y,h,w,size in ((.43,-10,5.9,685,9),(-1.12,1.84,5.04,1180,7.6),
                             (2.72,14.1,5.3,1540,9),(-2,26,5.7,1860,11),(1.72,35,6.3,1480,9)):
            skylight((x,y,h),(-.5*x,y+3.88,.32),w,size)
    if key=='lotus':
        skylight((-3,-.8,6.57),(1.6,12,3.6),1150,12)
        skylight((1,-1.42,1.81),(0,0,.72),11,1.18)
    if key=='moon':
        for boat in tuple(scene.objects):
            if not boat.name.startswith('Boat_moon'):continue
            for x,y,energy in ((-1.13,-.11,21),(1.651,.11,14)):
                lamp=bpy.data.lights.new('Silk shade','POINT')
                lamp.color=(1,.49,.17)
                lamp.energy=energy
                lamp.shadow_soft_size=.35
                obj=bpy.data.objects.new(lamp.name,lamp)
                bpy.context.collection.objects.link(obj)
                obj.parent=boat
                obj.location=(x,y,1.47)
    lamps=fixtures(key)
    for pos,rgb,watts,_,_,radius in lamps:
        point(key+' · practical',pos,rgb,watts,radius)
    if key in ('pools','moon','leifeng','su'):
        disc=local_disc(direction,key in ('moon','pools'))
    if key=='leifeng':
        # Time-lapse the last solar arc, with the evening lamps lit only at dusk.
        paper=material('galleryLamp').node_tree.nodes.get('Principled BSDF')
        lamp=paper.inputs['Emission Strength']
        for t,dx,dz,warm,light in ((0,.034,.176,1,.006),(.47,.028,.13,.78,.02),
                                   (.72,.021,.108,.61,.055),(.87,.015,.084,.48,1.72),(1,.01,.051,.41,4.1)):
            frame=1+round((scene.frame_end-1)*t)
            ray=Vector((dx,1,dz)).normalized()
            disc.location=ray*5500+Vector((-14,-300,0))
            disc.keyframe_insert(data_path='location',frame=frame)
            sun.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
            sun.keyframe_insert(data_path='rotation_euler',frame=frame)
            sun.data.energy=strength*warm
            sun.data.keyframe_insert(data_path='energy',frame=frame)
            tint.inputs[2].default_value=(1,.58+.32*warm,.28+.43*warm,1)
            tint.inputs[2].keyframe_insert(data_path='default_value',frame=frame)
            lamp.default_value=light
            lamp.keyframe_insert(data_path='default_value',frame=frame)
    return dict(sky=sky+'.hdr',heading=heading,elevation=elevation,power=power,
                lights=[(pos,rgb,intensity,reach) for pos,rgb,_,intensity,reach,_ in lamps])


def local_disc(direction,night):
    # The luminous orb lies beyond the mist volume. Its direction matches the key light.
    distance=3600
    radius=distance*(.022 if night else .014)
    bpy.ops.mesh.primitive_circle_add(vertices=128,radius=radius,fill_type='NGON',location=direction*distance)
    disc=bpy.context.object
    disc.name='Lunar orb' if night else 'Solar disc'
    disc['runtime']='atmosphere'
    disc.rotation_euler=(-direction).to_track_quat('Z','Y').to_euler()
    disc.visible_shadow=False
    disc.visible_diffuse=False
    mat=bpy.data.materials.new(disc.name)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Strength'].default_value=23 if night else 32
    if night:
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(ROOT/'public/lunar.jpg'))
        coords=tree.nodes.new('ShaderNodeTexCoord')
        tree.links.new(coords.outputs['Generated'],tex.inputs['Vector'])
        tree.links.new(tex.outputs[0],shader.inputs['Emission Color'])
    else:
        shader.inputs['Emission Color'].default_value=(1,.73,.32,1)
    disc.data.materials.append(mat)
    return disc


def lake(key):
    night=key in ('moon','pools')
    bpy.ops.mesh.primitive_plane_add(size=11000)
    water=bpy.context.object
    water.name='West Lake · 0 m'
    water['runtime']='lake'
    mat=material('#152133' if night else '#23443e')
    tree=mat.node_tree
    bsdf=tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value=.104 if key=='leifeng' else .089 if key=='moon' else .072
    bsdf.inputs['IOR'].default_value=1.333
    bsdf.inputs['Coat Weight'].default_value=.26
    bsdf.inputs['Coat Roughness'].default_value=.055
    bsdf.inputs['Metallic'].default_value=.24
    pos=tree.nodes.new('ShaderNodeTexCoord')
    if key in ('su','willow'):
        from causeways import carp_shots
        distance=tree.nodes.new('ShaderNodeVectorMath')
        distance.operation='DISTANCE'
        distance.inputs[1].default_value=(-4,18,0) if key=='willow' else carp_shots()[-2][1]
        tree.links.new(pos.outputs['Object'],distance.inputs[0])
        shallow=tree.nodes.new('ShaderNodeMapRange')
        shallow.inputs['From Min'].default_value=3.25
        shallow.inputs['From Max'].default_value=7.25
        shallow.inputs['To Min'].default_value=.82
        shallow.inputs['To Max'].default_value=0
        tree.links.new(distance.outputs['Value'],shallow.inputs['Value'])
        tree.links.new(shallow.outputs[0],bsdf.inputs['Transmission Weight'])
    fine=None
    for freq,strength,dist,speed in ((1.08,.41,.062,.0008),(6.4,.23,.016,.005)):
        tex=tree.nodes.new('ShaderNodeTexNoise')
        tex.noise_dimensions='4D'
        tex.inputs['Scale'].default_value=freq
        tex.inputs['Detail'].default_value=4.1
        tex.inputs['W'].driver_add('default_value').driver.expression=f'frame*{speed}'
        tree.links.new(pos.outputs['Object'],tex.inputs['Vector'])
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=strength*(1.62 if key=='leifeng' else 1.36 if key=='moon' else 1)
        bump.inputs['Distance'].default_value=dist
        tree.links.new(tex.outputs[0],bump.inputs['Height'])
        if fine is not None:tree.links.new(fine,bump.inputs['Normal'])
        fine=bump.outputs['Normal']
    tree.links.new(fine,bsdf.inputs['Normal'])
    tree.links.new(fine,bsdf.inputs['Coat Normal'])
    water.data.materials.append(mat)


def translucent_foliage(scene):
    # Keep the glTF-readable Principled surface intact. The native thin-leaf
    # backscatter is an additional Cycles-only surface, not a transparent layer.
    for mat in bpy.data.materials:
        is_lotus=mat.name in ('lotus-pad','lotus-petal','lotus-pale')
        if not mat.name.startswith('crown') and not is_lotus:continue
        tree=mat.node_tree
        principled=tree.nodes.get('Principled BSDF')
        base=principled.inputs['Base Color'].links[0].from_socket
        through=tree.nodes.new('ShaderNodeBsdfTranslucent')
        tree.links.new(base,through.inputs['Color'])
        mix=tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.47 if is_lotus and mat.name!='lotus-pad' else .24 if is_lotus else .21
        tree.links.new(principled.outputs[0],mix.inputs[1])
        tree.links.new(through.outputs[0],mix.inputs[2])
        if not is_lotus:
            # Reapply the exact leaf cutout to the transmitting lobe.
            cut=tree.nodes.new('ShaderNodeMixShader')
            tree.links.new(principled.inputs['Alpha'].links[0].from_socket,cut.inputs[0])
            tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],cut.inputs[1])
            tree.links.new(through.outputs[0],cut.inputs[2])
            tree.links.new(cut.outputs[0],mix.inputs[2])
        out=tree.nodes.get('Material Output')
        tree.links.new(mix.outputs[0],out.inputs['Surface'])
        mat['Thin leaf']=True


def setup(scene,key,movie,light,color,strength):
    frame(scene,movie)
    meta=lighting(scene,key,light,color,strength)
    lake(key)
    translucent_foliage(scene)
    scene.render.engine='CYCLES'
    scene.render.resolution_x=3840
    scene.render.resolution_y=2160
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_depth='16'
    scene.render.film_transparent=False
    scene.cycles.samples=256
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.008
    scene.cycles.transparent_max_bounces=112
    scene.cycles.max_bounces=10
    scene.cycles.volume_bounces=2
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.clip_end=8000
            area.spaces.active.region_3d.view_perspective='CAMERA'
    return meta
