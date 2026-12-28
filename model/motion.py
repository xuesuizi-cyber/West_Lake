"""Simple-expression Blender drivers. No add-on or trusted-script execution required."""
import math
from director import CROSSING


def _move(obj,attr,index,expr):
    curve=obj.driver_add(attr,index)
    value=getattr(obj,attr)[index]
    curve.driver.expression=f'{value:.10g}+({expr})'


def performance(scene):
    time='((frame-1)/24)'
    for obj in scene.objects:
        if not obj.name.startswith(('Boat_','BirdOriole','Duck','Carp','Perch')):
            continue
        obj['Base pose']=[*obj.location,*obj.rotation_euler]
        x,y,z=obj.location
        if obj.name.startswith('Boat_'):
            travel=13.42 if obj.name.startswith(('Boat_Reach','Boat_Barge')) else 3.87 if obj.name in ('Boat_Willow','Boat_SuPainted') else 1.13
            yaw=obj.rotation_euler.z
            for axis,bearing in enumerate((math.cos(yaw),math.sin(yaw))):
                _move(obj,'location',axis,f'{travel*bearing}*sin({time}*.09-{y})')
            _move(obj,'location',2,f'.012*sin({time}*1.25+{x})')
            _move(obj,'rotation_euler',0,f'.006*sin({time}*1.29)')
            _move(obj,'rotation_euler',2,f'.008*sin({time}*.51+{x*.81-y*.73})')
        elif obj.name.startswith('Duck'):
            number=int(obj.name[4:])
            lead=7 if number>=7 else 1
            theta=f'(({time}-.16*{number-lead})*.179)'
            # The ducks follow a west-to-east trail in the inlet frame, not
            # the scene axes (the inlet on Su is rotated a quarter turn).
            a = round(obj.rotation_euler.z/(math.pi/2))*math.pi/2
            d=number*2.39996
            cross=f'(.16*sin({theta})+.061*sin({time}*.719+{d}))'
            _move(obj,'location',0,f'{1.29*math.cos(a)}*sin({theta})-{math.sin(a)}*{cross}')
            _move(obj,'location',1,f'{1.29*math.sin(a)}*sin({theta})+{math.cos(a)}*{cross}')
            _move(obj,'location',2,f'.0034*sin({time}*2.42+{d})')
            _move(obj,'rotation_euler',0,f'.049*sin({time}*3.13+{d})')
            _move(obj,'rotation_euler',1,f'.032*sin({time}*2.21+{d})')
            _move(obj,'rotation_euler',2,f'.168*sin({time}*.781+{d})+pi*smoothstep(-.18,.18,-cos({theta}))')
        elif obj.name.startswith('Perch'):
            phase=f'(({time}+{abs(x)})%5.8)'
            _move(obj,'location',2,f'max(0,1-(({phase}-.18)/.18)**2)*.128')
            _move(obj,'rotation_euler',1,f'.117*sin({time}*4.2+{x})')
            _move(obj,'rotation_euler',2,f'.247*sin({time}*1.53+{y})')
        elif obj.name.startswith('Carp'):
            phase=f'({time}*.47+{abs(x+y)})'
            _move(obj,'location',0,f'.79*cos({phase})')
            _move(obj,'location',1,f'.79*sin({phase})')
            _move(obj,'rotation_euler',2,f'{phase}+pi/2-{obj.rotation_euler.z}')
        else:
            theta=f'({time}*1.13-{y})'
            _move(obj,'location',0,f'.91*sin({theta})')
            _move(obj,'location',1,f'-.84*cos({theta})')
            _move(obj,'location',2,f'.31*sin(2*{theta})')
            _move(obj,'rotation_euler',2,theta)
            obj.shape_key_add(name='Glide')
            for sign in (-1,1):
                wing=obj.shape_key_add(name='Upstroke' if sign>0 else 'Downstroke')
                for pt in wing.data:
                    p=pt.co
                    span=abs(p.y)
                    if span<.034:continue
                    k=min(1,(span-.034)/.018)
                    direction=1 if p.y>0 else -1
                    a=sign*.84*k*k*(3-2*k)
                    reach=span-.028
                    height=p.z-.012
                    p.y=direction*(.028+reach*math.cos(a)-height*math.sin(a))
                    p.z=.012+reach*math.sin(a)+height*math.cos(a)
                wing.driver_add('value').driver.expression=f'max(0,{sign}*sin({time}*42+{x}))'
    scene.frame_set(1)


def crossing(scene):
    """Feather the two casts in camera space; the architecture never dissolves."""
    materials={}
    duration=CROSSING*scene.render.fps
    for obj in scene.objects:
        if obj.type!='MESH' or not obj.name.startswith(('Today_', 'Song_')):
            continue
        modern=obj.name.startswith('Today_')
        # An invisible actor can have hundreds of hair and lash crossings.
        # Outside the wipe, remove it from ray traversal altogether rather
        # than exhausting the transparent bounce budget and casting black flecks.
        threshold=(.39 if modern else .66)*duration+1
        condition='<=' if modern else '>='
        obj.driver_add('hide_render').driver.expression=f'frame {condition} {threshold}'
        for slot in obj.material_slots:
            original=slot.material
            key=original,modern
            if key not in materials:
                variant=original.copy()
                variant['Original finish']=original
                variant.name=('Today · ' if modern else 'Song · ')+original.name
                tree=variant.node_tree
                n=tree.nodes.new
                link=tree.links.new
                output=next(node for node in tree.nodes if node.type=='OUTPUT_MATERIAL')
                shader=output.inputs['Surface'].links[0].from_socket
                coord=n('ShaderNodeTexCoord')
                split=n('ShaderNodeSeparateXYZ')
                link(coord.outputs['Window'],split.inputs[0])
                mask=n('ShaderNodeMapRange')
                mask.interpolation_type='SMOOTHSTEP'
                mask.clamp=True
                link(split.outputs['X'],mask.inputs[0])
                for side,offset in ((1,-.08),(2,.08)):
                    edge=mask.inputs[side]
                    edge.driver_add('default_value').driver.expression=(
                        f'1.16*smoothstep(.39,.66,(frame-1)/{duration})-.08+({offset})')
                dissolve=n('ShaderNodeMixShader')
                link(mask.outputs['Result'],dissolve.inputs[0])
                link(shader,dissolve.inputs[1 if modern else 2])
                link(n('ShaderNodeBsdfTransparent').outputs[0],dissolve.inputs[2 if modern else 1])
                link(dissolve.outputs[0],output.inputs['Surface'])
                materials[key]=variant
            slot.material=materials[key]
