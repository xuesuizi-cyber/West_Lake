"""Export the saved model. WebGL evaluates the water plane and atmosphere analytically."""
import bpy, json, sys
import numpy as np
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'model'))
import puppetry, cloth, occlusion
key=Path(bpy.data.filepath).stem
out=root/'work'/key
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
view=json.loads(scene['Director'])
solids=view.pop('solids')
if solids:
    np.asarray(solids,dtype='<f4').tofile(out/'clearance.bin')
    view['clearance']={'boxes':len(solids)}
puppetry.strip(scene)
cloth.export(scene,view['cloth'],out)
if key=='su':
    import visitors
    view['visitors']=visitors.palette(out)
    # Use the low-frequency end of the same mip tree in glTF. All remaining
    # texels are published as registered, independently cached pages.
    for name in view['visitors']['cast']:
        subject='HSR'+name.removeprefix('Today_Scan')
        original=bpy.data.materials[subject]
        node=next(n for n in original.node_tree.nodes if n.type=='TEX_IMAGE')
        node.image=bpy.data.images.load(str(root/'textures/visitors'/(subject+'-mip.png')))
(out/'shots.json').write_text(json.dumps(view))
for mat in bpy.data.materials:
    if mat.get('Thin leaf'):
        tree=mat.node_tree
        tree.links.new(tree.nodes['Principled BSDF'].outputs[0],tree.nodes['Material Output'].inputs['Surface'])
triangles=0
for obj in scene.objects:
    export=obj.type=='MESH' and not obj.get('runtime')
    obj.select_set(export)
    if export:
        triangles+=len(obj.data.loop_triangles)
        if obj.name.startswith(('Song_','Today_')):
            for slot in obj.material_slots:
                slot.material=slot.material['Original finish']
        if 'Base pose' in obj:
            # Real-time motion uses the same local pivots and starts from the rig's rest pose.
            obj.animation_data_clear()
            obj.hide_render=False
            obj.location=obj['Base pose'][:3]
            obj.rotation_euler=obj['Base pose'][3:]
            if obj.data.shape_keys:
                obj.data.shape_keys.animation_data_clear()
                for shape in obj.data.shape_keys.key_blocks:shape.value=0
occlusion.bake(scene)
for image in bpy.data.images:
    if image.source=='FILE' and image.filepath and not Path(bpy.path.abspath(image.filepath)).exists():
        raise FileNotFoundError(image.filepath)
bpy.ops.export_scene.gltf(filepath=str(out/'lake.gltf'),export_format='GLTF_SEPARATE',use_selection=True,
                          export_animations=False,export_morph=False,export_yup=True,export_extras=False,
                          export_attributes=True,
                          export_image_format='AUTO',export_materials='EXPORT',export_normals=True)
doc=json.loads((out/'lake.gltf').read_text())
sent=sum(doc['accessors'][p['indices']]['count']//3 for obj in doc['nodes'] if 'mesh' in obj
         for p in doc['meshes'][obj['mesh']]['primitives'])
print(key,triangles,'Blender triangles,',sent,'exported triangles')
if sent!=triangles:
    raise RuntimeError(f'Triangle parity failed: {sent} / {triangles}')
(out/'triangles').write_text(str(triangles))
