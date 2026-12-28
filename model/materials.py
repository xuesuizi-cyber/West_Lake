"""Shared West Lake materials. Project UVs in metres divided by tile_size(name)."""
from functools import cache
from pathlib import Path

import bpy


_TEXTURES = Path(__file__).resolve().parents[1] / 'textures'
_METRES = {'stone': 1.5, 'pathStone': 1.8, 'bark': 2.15, 'wood': 0.5, 'grass': 2.0, 'soil': 3.15,
           'karst': .85, 'liverwort': .32,
           'cloth': .2655, 'damask': .34, 'ramie': .22, 'tile': 3.0, 'plaster': 2.0}
_FABRICS=('cloth:','damask:','ramie:')

# sRGB base color (or multiplier on the diffuse scan), roughness, metallic.
_FINISH = {
    'stone': ('bab8b2', .82, 0),
    'paleStone': ('fffaf1', .75, 0),
    'darkStone': ('767f82', .79, 0),
    'wetStone': ('5c696b', .41, 0),
    'silt': ('386354', .95, 0),
    'karst': ('eff8fa', .73, 0),
    'liverwort': ('ffffff', .86, 0),
    'pathStone': ('ffffff', .78, 0),
    'soil': ('ffffff', .94, 0),
    'grass': ('d4dfba', .91, 0),
    'grassLight': ('fff6cf', .89, 0),
    'grassDark': ('86a78a', .93, 0),
    'bark': ('b2aba0', .91, 0),
    'leaf': ('506b37', .74, 0),
    'leafLight': ('879b4c', .71, 0),
    'leafDark': ('254a36', .81, 0),
    'willow': ('809e58', .78, 0),
    'needles': ('52704b', .94, 0),
    'plum': ('db3852', .76, 0),
    'peach': ('e795a4', .68, 0),
    'petal': ('ffe1df', .62, 0),
    'lotus': ('ee94af', .57, 0),
    'lotusLeaf': ('477e57', .48, 0),
    'reed': ('a59c57', .77, 0),
    'maple': ('b4371c', .71, 0),
    'mapleGold': ('e49a2e', .73, 0),
    'snow': ('edf3f8', .84, 0),
    'wood': ('c4936b', .67, 0),
    'darkWood': ('734c39', .59, 0),
    'redWood': ('de4b36', .43, 0),
    'tile': ('d0dff0', .52, 0),
    'tileEdge': ('ecf4ff', .42, 0),
    'plaster': ('fffef9', .9, 0),
    'gold': ('ebbd6b', .34, .91),
    'bronze': ('87704a', .49, .78),
    'paper': ('f1dfba', .88, 0),
    'glow': ('ffdb91', .68, 0),
    'lantern': ('c0381e', .72, 0),
    'black': ('191b20', .72, 0),
    'white': ('eeece1', .75, 0),
    'skin': ('c98f69', .62, 0),
    'silk': ('e6dac0', .38, 0),
    'indigo': ('2c4560', .7, 0),
    'jade': ('55887e', .45, 0),
    'saffron': ('cc7727', .78, 0),
    'wine': ('772839', .58, 0),
    'hair': ('211c1a', .61, 0),
    'cornea': ('fff9e9', .035, 0),
    'lacquer': ('52382c', .39, 0),
    'plumWood': ('733e32', .46, 0),
    'templeOchre': ('e7ac4a', .86, 0),
    'mistStone': ('e5e3d9', .76, 0),
    'patina': ('537168', .59, .68),
    'slate': ('757e81', .46, .06),
    'amberPaper': ('ffce78', .75, 0),
    'moonPaper': ('ffc773', .8, 0),
    'vermilion': ('c9382e', .61, 0),
    'lotusDew': ('f6fcfc', .026, 0),
    'candle': ('ffd184', .63, 0),
    'galleryLamp': ('ffbf65', .62, 0),
    'window': ('b2c9bd', .19, .06),
}

# Scan, tangent normal strength. Polished or damp finishes retain less relief.
_SCANS = {
    'stone': ('stone', .83), 'paleStone': ('stone', .44),
    'karst': ('karst', .82), 'liverwort': ('liverwort', .77),
    'darkStone': ('stone', .77), 'wetStone': ('stone', .56),
    'pathStone': ('pathStone', .94), 'soil': ('soil', .69), 'silt': ('soil', .62),
    'grass': ('grass', .52), 'grassLight': ('grass', .52), 'grassDark': ('grass', .52),
    'bark': ('bark', .8), 'wood': ('wood', .57),
    'darkWood': ('wood', .42), 'redWood': ('wood', .23),
    'tile': ('tile', .49), 'tileEdge': ('tile', .28), 'plaster': ('plaster', .64),
    'mistStone': ('stone', .52), 'slate': ('tile', .53), 'templeOchre': ('plaster', .45),
    'plumWood': ('wood', .38), 'lacquer': ('wood', .27), 'vermilion': ('wood', .36),
}
_EMISSION = {'glow': 2.4, 'lantern': .55, 'amberPaper': 1.38, 'candle': 3.9, 'galleryLamp': 3.4,
             'plum': .18}
_CANOPY = {'willow':'canopy-willow', 'peach':'canopy-peach', 'petal':'canopy-peach', 'needles':'canopy-pine'}


def tile_size(name):
    if name.startswith('woodland-'):
        return 87.
    if name.startswith(_FABRICS):
        return _METRES[name.split(':')[0]]
    return _METRES[_SCANS[name][0]] if name in _SCANS else 1.0


def _linear(channel):
    c = channel / 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def _texture(tree, stem, y, normal=False):
    node = tree.nodes.new('ShaderNodeTexImage')
    node.location = (-880, y)
    ext='.png' if stem.startswith(('damask','ramie','plates/','portraits/','visitors/')) else '.jpg'
    image = bpy.data.images.load(str(_TEXTURES / (stem + ext)), check_existing=True)
    if normal:
        image.colorspace_settings.name = 'Non-Color'
    node.image = image
    return node.outputs['Color']


@cache
def material(name: str) -> bpy.types.Material:
    textile=name.startswith(_FABRICS)
    key=name.split(':',1)[1] if textile else name.removeprefix('crown')
    eye=key.startswith('eye_')
    portrait=key.startswith('portrait_') or eye
    if name.startswith('HSR'):
        color,roughness,metallic='ffffff',.76,0
    elif name.startswith('plate:'):
        color,roughness,metallic='ffffff',.61,0
    elif name.startswith('lotus-'):
        color,roughness,metallic='ffffff',.56 if name=='lotus-pad' else .59,0
    elif portrait or name.startswith('woodland-'):
        color,roughness,metallic='ffffff',(.18 if eye else .53) if portrait else .92,0
    else:
        color, roughness, metallic = (key[1:], .76, 0) if key.startswith('#') else _FINISH[key]
    rgba = (*map(_linear, bytes.fromhex(color)), 1.0)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgba
    tree = mat.node_tree
    bsdf = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    inputs = bsdf.inputs
    inputs['Base Color'].default_value = rgba
    inputs['Roughness'].default_value = roughness
    inputs['Metallic'].default_value = metallic
    if name=='hair':
        inputs['Specular IOR Level'].default_value=.25
    if name.startswith('HSR'):
        # Registered 112-camera albedo, full-resolution even when inspected
        # outside the film. The web renderer pages the same captured pixels.
        tree.links.new(_texture(tree,'visitors/'+name,350),inputs['Base Color'])
        inputs['IOR'].default_value=1.415
        return mat
    if name.startswith('plate:'):
        diffuse=_texture(tree,'plates/'+name.split(':',1)[1],350)
        tree.links.new(diffuse,inputs['Base Color'])
        return mat
    if name=='moonPaper':
        paper=_texture(tree,'moonPaper',350)
        tree.links.new(paper,inputs['Base Color'])
        tree.links.new(paper,inputs['Emission Color'])
        inputs['Emission Strength'].default_value=.85
        return mat
    if name=='lotusDew':
        inputs['IOR'].default_value=1.333
        inputs['Transmission Weight'].default_value=.986
        inputs['Coat Weight'].default_value=.39
        inputs['Coat Roughness'].default_value=.031
        inputs['Coat IOR'].default_value=1.333
        return mat
    if name=='window':
        inputs['IOR'].default_value=1.50
        inputs['Alpha'].default_value=.27
        inputs['Coat Weight'].default_value=.4
        mat.surface_render_method='BLENDED'
        return mat
    if name=='patina':
        pos=tree.nodes.new('ShaderNodeTexCoord')
        pores=tree.nodes.new('ShaderNodeTexNoise')
        pores.inputs['Scale'].default_value=94
        pores.inputs['Detail'].default_value=4.8
        tree.links.new(pos.outputs['Object'],pores.inputs['Vector'])
        relief=tree.nodes.new('ShaderNodeBump')
        relief.inputs['Strength'].default_value=.28
        relief.inputs['Distance'].default_value=.0017
        tree.links.new(pores.outputs['Fac'],relief.inputs['Height'])
        tree.links.new(relief.outputs['Normal'],inputs['Normal'])
        return mat
    if name.startswith('lotus-'):
        diffuse=tree.nodes.new('ShaderNodeTexImage')
        diffuse.image=bpy.data.images.load(str(_TEXTURES/(name+'.png')), check_existing=True)
        tree.links.new(diffuse.outputs['Color'],inputs['Base Color'])
        normal=tree.nodes.new('ShaderNodeTexImage')
        base='lotus-petal' if name=='lotus-pale' else name
        normal.image=bpy.data.images.load(str(_TEXTURES/(base+'_normal.png')),check_existing=True)
        normal.image.colorspace_settings.name='Non-Color'
        bump=tree.nodes.new('ShaderNodeNormalMap')
        bump.inputs['Strength'].default_value=.39
        tree.links.new(normal.outputs['Color'],bump.inputs['Color'])
        tree.links.new(bump.outputs['Normal'],inputs['Normal'])
        inputs['Subsurface Weight'].default_value=.115 if name=='lotus-pad' else .24
        inputs['Subsurface Scale'].default_value=.00064 if name=='lotus-pad' else .00175
        return mat
    if name.startswith('woodland-'):
        image=tree.nodes.new('ShaderNodeTexImage')
        image.image=bpy.data.images.load(str(_TEXTURES.parent/'art'/(name+'.png')),check_existing=True)
        tree.links.new(image.outputs['Color'],inputs['Base Color'])
        return mat
    if name=='cornea':
        inputs['Alpha'].default_value=.029
        inputs['IOR'].default_value=1.376
        inputs['Coat Weight'].default_value=.82
        inputs['Coat Roughness'].default_value=.04
        mat.surface_render_method='BLENDED'
        return mat
    if portrait:
        image=tree.nodes.new('ShaderNodeTexImage')
        role=key.split('_',1)[1]
        principal=role in {'monk','bai','xu','scholar','boatman','su','guest'}
        file=role+('-face.png' if not eye else '-eye.png' if principal else '.png')
        image.image=bpy.data.images.load(str(_TEXTURES.parent/'art/cast'/file), check_existing=True)
        tree.links.new(image.outputs['Color'],inputs['Base Color'])
        if eye:
            inputs['Roughness'].default_value=.14
            inputs['IOR'].default_value=1.37
            inputs['Coat Weight'].default_value=.18
            inputs['Coat Roughness'].default_value=.065
            tree.links.new(image.outputs['Color'],inputs['Emission Color'])
            inputs['Emission Strength'].default_value=.055
        elif principal:
            inputs['Subsurface Weight'].default_value=.10
            inputs['Subsurface Scale'].default_value=.00078
            inputs['IOR'].default_value=1.395
            stem='portraits/'+role
            normal=tree.nodes.new('ShaderNodeNormalMap')
            normal.location=(-515,-80)
            tree.links.new(_texture(tree,stem+'_normal',-80,True),normal.inputs['Color'])
            tree.links.new(normal.outputs['Normal'],inputs['Normal'])
            channels=tree.nodes.new('ShaderNodeSeparateColor')
            channels.location=(-515,-420)
            tree.links.new(_texture(tree,stem+'_rough',-420,True),channels.inputs['Color'])
            tree.links.new(channels.outputs['Green'],inputs['Roughness'])
        else:
            inputs['Subsurface Weight'].default_value=.12
            inputs['Subsurface Scale'].default_value=.00095
            pore=tree.nodes.new('ShaderNodeTexNoise')
            pore.inputs['Scale'].default_value=1900
            pore.inputs['Detail'].default_value=3
            pos=tree.nodes.new('ShaderNodeTexCoord')
            tree.links.new(pos.outputs['Object'],pore.inputs['Vector'])
            bump=tree.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.21
            bump.inputs['Distance'].default_value=.000145
            tree.links.new(pore.outputs['Fac'],bump.inputs['Height'])
            tree.links.new(bump.outputs[0],inputs['Normal'])
        return mat
    if name in _EMISSION:
        inputs['Emission Color'].default_value = rgba
        inputs['Emission Strength'].default_value = _EMISSION[name]

    if name in _SCANS or name.startswith('crown') or textile:
        if name.startswith('crown'):
            node=tree.nodes.new('ShaderNodeTexImage')
            node.image=bpy.data.images.load(str(_TEXTURES/(_CANOPY.get(key,'canopy')+'.png')),check_existing=True)
            inputs['Specular IOR Level'].default_value=.016
            inputs['Roughness'].default_value=.98
            diffuse=node.outputs['Color']
            tree.links.new(node.outputs['Alpha'],inputs['Alpha'])
            mat.surface_render_method='DITHERED'
        else:
            scan, strength = (name.split(':')[0],.61) if textile else _SCANS[name]
            diffuse = _texture(tree, scan, 350)
            if textile:
                inputs['Sheen Weight'].default_value=.09 if scan=='ramie' else .18
                inputs['Sheen Roughness'].default_value=.52
            channels=tree.nodes.new('ShaderNodeSeparateColor')
            channels.location=(-530,-400)
            tree.links.new(_texture(tree,scan+'_rough',-400,True),channels.inputs['Color'])
            factor=tree.nodes.new('ShaderNodeMath')
            factor.operation='MULTIPLY'
            factor.location=(-325,-370)
            factor.inputs[1].default_value=min(1.0,roughness/.76)
            tree.links.new(channels.outputs['Green'],factor.inputs[0])
            tree.links.new(factor.outputs[0],inputs['Roughness'])
        if color != 'ffffff':
            # glTF recognizes a full-factor color multiply as baseColorFactor,
            # so all finishes share the same image rather than baking variants.
            tint = tree.nodes.new('ShaderNodeMix')
            tint.location = (-510, 350)
            tint.data_type = 'RGBA'
            tint.blend_type = 'MULTIPLY'
            tint.inputs['Factor'].default_value = 1.0
            sockets = {s.identifier: s for s in tint.inputs}
            tree.links.new(diffuse, sockets['A_Color'])
            sockets['B_Color'].default_value = rgba
            diffuse = next(s for s in tint.outputs if s.type == 'RGBA')
        tree.links.new(diffuse, inputs['Base Color'])
        if name.startswith('crown'):
            return mat
        normal = tree.nodes.new('ShaderNodeNormalMap')
        normal.location = (-510, -50)
        normal.inputs['Strength'].default_value = strength
        tree.links.new(_texture(tree, scan + '_normal', -50, normal=True), normal.inputs['Color'])
        tree.links.new(normal.outputs['Normal'], inputs['Normal'])
    return mat
