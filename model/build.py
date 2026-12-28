"""Blender background entry point, one invocation per view."""
import sys, json
from pathlib import Path
from math import sin,cos,radians
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'model'))
import geo, autumn, waters, calm_lake, jingci, oriole_garden, quyuan, snowfield, spring_dike
import studio, motion, angles, relief, gestures, director, puppetry, cloth, expressions

# Vector towards the light, north bearing (clockwise from local +Y), colour and intensity.
views={
    'su':(spring_dike.build,(.895,.186,.159),18,(1,.868,.686),2.15),
    'willow':(oriole_garden.build,(-.78,.553,.42),180,(1,.922,.739),2.85),
    'lotus':(quyuan.build,(-.16,1,.24),-70,(1,.84,.67),2.81),
    'pools':(waters.pools,(.13,1,.148),-31,(.87,.87,1),1.17),
    'leifeng':(autumn.leifeng,(.034,1,.176),106,(1,.54,.27),3.75),
    'nanping':(jingci.build,(-.811,-.57,.345),180,(1,.69,.428),3.34),
    'moon':(calm_lake.build,calm_lake._world(1,-.398,.176),-28,(.73,.81,1),.74),
    'snow':(snowfield.build,(-.37,-.8,.34),44,(1,.967,.919),1.03)
}
key=sys.argv[-1]
region,light,north,color,strength=views[key]
sites={s['id']:s for s in json.loads((ROOT/'src/stories.json').read_text())}
record=sites[key].copy()
# The published pin is on the landmark; the origin may instead be on the landing.
x,y={'leifeng':(-25,208),'nanping':(-9,24),'moon':calm_lake._world(-14.71,6.863,0)[:2]}.get(key,(0,0))
angle=radians(north)
record['lon']-=(x*cos(angle)-y*sin(angle))/(111320*cos(radians(record['lat'])))
record['lat']-=(x*sin(angle)+y*cos(angle))/110900

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene['Latitude']=record['lat']
scene['Longitude']=record['lon']
scene['North clockwise degrees']=north
gestures.bind()
shots=region()
if key=='su':
    import era_cast
    era_cast.populate()
# Reuse the very same tower and interiors on every sight line, not a
# camera-facing substitute. The published location stays fixed in WGS84.
tower=None
if key in ('su','lotus','moon'):
    import architecture
    landmark=sites['leifeng']
    east=(landmark['lon']-record['lon'])*111320*cos(radians(record['lat']))
    upwards=(landmark['lat']-record['lat'])*110900
    tower=(east*cos(angle)+upwards*sin(angle),upwards*cos(angle)-east*sin(angle))
    with geo.group('DistantXizhao',(*tower,26.5),angle-radians(views['leifeng'][2])):
        architecture.pagoda(0,0,0,lit=key=='moon')
with geo.group('Hills'):
    relief.horizon(key,record,north,tower)
geo.flush()
gestures.rig(scene,key)
movie=director.sequence(key,shots)
meta=studio.setup(scene,key,movie,light,color,strength)
drapes=cloth.install(scene)
motion.performance(scene)
puppetry.rig(scene)
if key=='su':
    import procession, visitors
    procession.animate(scene)
    visitors.populate(scene)
    motion.crossing(scene)
meta['expressions']=expressions.install(scene)
scene['Director']=json.dumps(dict(**movie,sun=light,angles=angles.positions(key),cloth=drapes,solids=geo.solids,**meta))
scene.frame_set(1)
for image in bpy.data.images:
    if image.source=='FILE' and image.filepath:
        image.filepath_raw=bpy.path.relpath(image.filepath,start=str(ROOT/'models'))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/f'{key}.blend'),compress=True,relative_remap=False)
