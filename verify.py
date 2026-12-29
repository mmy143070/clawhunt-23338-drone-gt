import bpy
from mathutils import Vector
from collections import Counter
from math import degrees, isfinite
from pathlib import Path
import numpy as np

base = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base/'drone_gt.blend'))
scene = bpy.context.scene
objects = scene.objects
materials = bpy.data.materials
types = Counter(obj.type for obj in objects)
mods = Counter(mod.type for obj in objects for mod in obj.modifiers if mod.show_viewport and mod.show_render)
checks = []

def check(label, passed):
    print('PASS' if passed else 'FAIL',label)
    checks.append(bool(passed))

print('Blender',bpy.app.version_string,'Objects',len(objects),dict(types))
print('Materials',len(materials),list(materials.keys()))
print('Modifiers',dict(mods))
print('Actions',len(bpy.data.actions),'Frames',scene.frame_start,scene.frame_end,'FPS',scene.render.fps)
print('Collections',{coll.name:len(coll.objects) for coll in scene.collection.children})
check('version',bpy.app.version[:3]==(4,2,9))
check('collections',all(name in scene.collection.children and scene.collection.children[name].objects for name in 'Rig ControlSurfaces Airframe Propulsion LandingGear Lighting Details'.split()))
required = 'Fuselage SATCOM.Radome DataLink.Blade GPS.Puck SensorWindow.L SensorWindow.R Aerial0 MainWing.L MainWing.R Winglet.L Winglet.R WingFillet.L WingFillet.R Stabilizer.L Stabilizer.R Aileron.L Aileron.R Ruddervator.L Ruddervator.R Spinner Hub Scimitar0 Scimitar1 Scimitar2 Turret Objective0 Objective1 Pitot.0 Pitot.2 PositionLight.L PositionLight.R TailBeacon CoolingLouvre Ground Hero Side Plan Detail Empennage'.split()
required.extend(prefix+suffix for prefix in ['SurveyPod','Pylon'] for suffix in ['.L1','.R1','.L2','.R2'])
missing = set(required)-set(objects.keys())
check('key objects '+str(required)+' missing='+str(sorted(missing)),not missing)
check('live modifiers',all(mods[name] for name in ['SUBSURF','MIRROR','BEVEL','SOLIDIFY','ARRAY','SHRINKWRAP']))
check('detail budget',len(objects)>=400 and types['MESH']>=300)
check('assigned node materials',len(materials)>=15 and all(mat.use_nodes and mat.users and any(node.type=='BSDF_PRINCIPLED' for node in mat.node_tree.nodes) for mat in materials) and all(obj.active_material for obj in objects if obj.type in {'MESH','CURVE','FONT'}))
check('opaque SATCOM, no flight deck',not any(any(word in obj.name.lower() for word in ['canopy','cockpit']) for obj in objects) and objects['SATCOM.Radome'].active_material.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value==0)
skin=objects['Fuselage']
check('23 hull sections + live normals',len(skin.data.vertices)==23*48 and [mod.type for mod in skin.modifiers]==['SUBSURF','WEIGHTED_NORMAL'])
check('radome skin',skin.vertex_groups.get('SATCOM.Radome') and any(slot.material.name=='RF transparent ceramic' and slot.material.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value==0 for slot in skin.material_slots))
span=max(vertex.co.x for vertex in objects['Winglet.R'].data.vertices)*2
length=objects['CTRL.Propeller'].location.y+max(vertex.co.y for vertex in objects['Spinner'].data.vertices)-min(vertex.co.y for vertex in skin.data.vertices)
check(f'span={span:.3f} length={length:.3f} ratio={span/length:.3f}',1.8<span/length<2)
check('aft pusher',objects['CTRL.Propeller'].location.y>max(vertex.co.y for vertex in skin.data.vertices) and sum(obj.name.startswith('Scimitar') for obj in objects['CTRL.Propeller'].children)==3)
check('V tail',all(max(vertex.co.z for vertex in objects['Stabilizer.'+side].data.vertices)>2.48 for side in 'LR'))
for name in ['Fuselage','MainWing.L','MainWing.R']:
    data=objects[name].data
    coords=np.array([item.uv[:] for item in data.uv_layers.active.data])
    check('UV '+name,np.isfinite(coords).all() and np.ptp(coords,axis=0).min()>.7 and coords.min()>=0 and coords.max()<=1)
systems=[mod.node_group for obj in objects for mod in obj.modifiers if mod.type=='NODES' and mod.show_render and mod.show_viewport]
print('GN',len(systems),'modifiers',set(tree.name for tree in systems))
check('connected rivet instances',len(systems)==34 and len(set(systems))==1 and all(any(node.type==kind and node.inputs[0].is_linked for node in systems[0].nodes) for kind in ['CURVE_TO_POINTS','INSTANCE_ON_POINTS','GROUP_OUTPUT']))
for suffix in ['.L1','.R1','.L2','.R2']:
    station=objects['Station'+suffix]
    check('complete display rack '+suffix,all(objects[label+suffix].parent==station for label in ['Pylon','SurveyPod','Seek glass','Carrier rail','Hook','Umbilical','Socket','Store code','Handling','Store panel','Rear insert']) and all(sum(item.name.startswith(label+suffix) for item in station.children)==4 for label in ['Vane','Fin','Tab','Hook']))
left,right=[np.array([vertex.co[:] for vertex in objects['Stabilizer.'+side].data.vertices]) for side in 'LR']
axis=right[-73:].mean(axis=0)-right[:73].mean(axis=0)
angle=np.degrees(np.arctan2(axis[2],axis[0]))
check(f'mirrored tail {angle:.3f} degrees',np.allclose(left*[-1,1,1],right) and 35<=angle<=40.1)
images=[image for image in bpy.data.images if image.source=='FILE']
check('decal inventory',{image.name for image in images}=={'TERN-07','NO-STEP','RESCUE','WARNING','PanelSeal'})
for image in images:
    path=Path(bpy.path.abspath(image.filepath))
    check('packed, linked and matches PNG: '+image.name,image.packed_file and image.users and min(image.size)>0 and path.is_file() and image.packed_file.data==path.read_bytes())
check('render preset',scene.render.engine=='CYCLES' and scene.cycles.use_denoising and scene.render.resolution_x>=1920 and scene.render.resolution_y>=1080 and scene.render.resolution_percentage==100)
check('no external dependencies',not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True))
check('studio',types['CAMERA']>=3 and types['LIGHT']==3 and any(node.type=='TEX_SKY' for node in scene.world.node_tree.nodes))
check('timeline',(scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(1,240,24,1))
check('source meshes',all(obj.data.polygons and all(isfinite(value) for vertex in obj.data.vertices for value in vertex.co) for obj in objects if obj.type=='MESH'))
controls = 'Aileron.L Aileron.R Ruddervator.L Ruddervator.R Propeller Gear.L Gear.R Gear.Nose Scan Tilt'.split()
for name in controls:
    joint = objects['CTRL.'+name]
    action = joint.animation_data.action
    curve = action.fcurves[0]
    values = [degrees(curve.evaluate(frame)) for frame in range(1,241)]
    valid = len(curve.keyframe_points)>=2 and max(values)-min(values)>10 and joint.children
    if name=='Propeller':
        valid = valid and all(abs(after-before-22)<.002 for before,after in zip(values,values[1:]))
    else:
        valid = valid and any(con.type=='LIMIT_ROTATION' and con.owner_space=='LOCAL' for con in joint.constraints)
    check(f'{name} keys={len(curve.keyframe_points)} range={min(values):.1f}..{max(values):.1f} deg',valid)
for frame in [1,90,143,161,216,240]:
    scene.frame_set(frame)
    for suffix in ['.L','.R','.Nose']:
        tire = objects['Tire'+suffix]
        height = tire.matrix_world.translation.z
        stowed=frame in [90,143,161]
        target = (1.342 if suffix=='.Nose' else 1.46) if stowed else (.14 if suffix=='.Nose' else .177)
        brace=objects['CTRL.Brace'+suffix]
        peak=max((obj.matrix_world@Vector(corner)).z for obj in brace.children for corner in obj.bound_box)
        check(f'brace{suffix} f{frame} top={peak:.4f}',abs(brace.scale.y-(.32 if stowed else 1))<.001 and (not stowed or peak<1.58))
        check(f'wheel{suffix} f{frame} z={height:.4f}',abs(height-target)<.001 and tire.parent==objects['Door'+suffix].parent==objects['CTRL.Gear'+suffix])
for frame,name,axis,angle in [(93,'Aileron.L',0,-21),(93,'Aileron.R',0,21),(122,'Ruddervator.L',0,19),(122,'Ruddervator.R',0,19),(143,'Ruddervator.L',0,-23),(143,'Ruddervator.R',0,23)]:
    scene.frame_set(frame)
    obj = objects[name]
    check(f'{name} evaluated pose f{frame}',obj.parent==objects['CTRL.'+name] and abs(degrees(obj.parent.matrix_local.to_euler()[axis])-angle)<.01)
scene.frame_set(1)
graph = bpy.context.evaluated_depsgraph_get()
heads=[instance.matrix_world.translation.copy() for instance in graph.object_instances if instance.is_instance and instance.parent and instance.parent.name.startswith('GN.Fasteners')]
check('evaluated GN rivets '+str(len(heads)),len(heads)>=400)
geometry = [obj.evaluated_get(graph) for obj in objects if obj.type in {'MESH','FONT','CURVE'} and obj.name!='Ground']
print('Evaluated triangles',sum(len(obj.data.loop_triangles) for obj in geometry if obj.type=='MESH'))
for camera in ['Hero','Plan','Side']:
    view = objects[camera]
    projection = view.calc_matrix_camera(graph,x=scene.render.resolution_x,y=scene.render.resolution_y) @ view.matrix_world.inverted()
    projected = []
    projected.extend([np.array([[.5+.5*value for value in (projection @ point)[:2]]]) for point in heads])
    for obj in geometry:
        evaluated = obj.to_mesh()
        if evaluated is None and obj.name.startswith('GN.Fasteners'):
            continue
        vertices = np.empty(len(evaluated.vertices)*3,dtype=np.float32)
        evaluated.vertices.foreach_get('co',vertices)
        matrix = np.asarray(projection @ obj.matrix_world)
        projected.append(.5+.5*(vertices.reshape(-1,3) @ matrix[:2,:3].T+matrix[:2,3]))
        obj.to_mesh_clear()
    points = np.concatenate(projected)
    bounds = [points[:,0].min(),points[:,0].max(),points[:,1].min(),points[:,1].max()]
    check(camera+' projected bounds '+str([round(value,3) for value in bounds]),min(bounds)>0 and max(bounds)<1)
from mathutils.bvhtree import BVHTree
check('editable inventory',len(objects)==1219 and types['MESH']==992 and types['CURVE']==190 and sum(mods.values())==878 and mods['BEVEL']==732)
check('exact rivet count 4.2.9',len(heads)==416)
check('mechanical detail',all(sum(obj.name.startswith(prefix) for obj in objects)==count for prefix,count in [('Oleo wiper',6),('Brace locknut',6),('Rack lock',16),('Aileron Bearing',12),('Ruddervator Bearing',12)]))
check('seed and vane variation',scene.get('detail_seed')==23338 and len(set(round(obj.rotation_euler.z,5) for obj in objects if obj.name.startswith('Vent vane')))==14)
paint=[materials['Ash | '+label].node_tree.nodes['Principled BSDF'].inputs for label in ('access','structural','clean matte gray paint')]
check('clean coat and panel zones',len(materials)==31 and all(not inputs['Base Color'].is_linked and inputs['Coat Weight'].default_value>.1 for inputs in paint) and len({inputs['Roughness'].default_value for inputs in paint})==3)
check('machined finish and rubber',materials['Machined titanium'].node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value>.3 and materials['Vulcanized rubber'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value<.2)

def world_tree(name):
    obj=objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    data=obj.to_mesh()
    try:
        data.transform(obj.matrix_world)
        data.calc_loop_triangles()
        assert data.loop_triangles
        return BVHTree.FromPolygons([vert.co[:] for vert in data.vertices], [tri.vertices[:] for tri in data.loop_triangles],all_triangles=True,epsilon=.0001)
    finally:
        obj.to_mesh_clear()

fixed_names=['Fuselage','WheelBay.L','WheelBay.R']+[kind+side for side in ['.L','.R'] for kind in ['MainWing','MainWingFixedTE','Stabilizer','StabilizerFixedTE','Winglet']]
fixed={name:world_tree(name) for name in fixed_names}
gear_frames=range(37,217) if globals().get('full_scan') else (37,60,72,79,85,90,161,174,190,216)
for frame in gear_frames:
    scene.frame_set(frame)
    targets={name:fixed[name] for name in fixed_names[:3]+['MainWing.L','MainWing.R']}
    targets.update({name:world_tree(name) for name in ('Door.L','Door.R','Door.Nose')})
    hits=[]
    for suffix in ('.L','.R','.Nose'):
        parts=['Tire'+suffix,'Tread'+suffix]+[obj.name for obj in objects['CTRL.Gear'+suffix].children if obj.name.startswith('Sidewall rib')]
        assert len(parts)==6
        for part in parts:
            tree=world_tree(part)
            hits.extend((part,name) for name,target in targets.items() if tree.overlap(target))
    check(f'gear BVH f{frame} 18x8 hits={hits}',not hits)
for frame in (1,82,93,103,110,111,122,132,143,154,160,240):
    scene.frame_set(frame)
    for suffix in ('.L','.R'):
        for control,wing in [('Aileron','MainWing'),('Ruddervator','Stabilizer')]:
            tree=world_tree(control+suffix)
            names=[wing+suffix,wing+'FixedTE'+suffix]+(['Winglet'+suffix] if control=='Aileron' else [])
            hits=[name for name in names if tree.overlap(fixed[name])]
            check(f'{control}{suffix} BVH f{frame} hits={hits}',not hits)
door_parts=[pattern.format(side) for side in ('L','R') for pattern in ('Door.{}','Door hinge.{}','Door hinge.{}.001')]
wing_targets=('MainWing.L','MainWing.R')
door_hits={(part,wing):[] for part in door_parts for wing in wing_targets}
door_frames=range(1,241)
for frame in door_frames:
    scene.frame_set(frame)
    for part in door_parts:
        tree=world_tree(part)
        for wing in wing_targets:
            if tree.overlap(fixed[wing]):
                door_hits[part,wing].append(frame)
for (part,wing),frames in door_hits.items():
    check(f'{part} vs {wing} BVH frames={len(door_frames)} hits={len(frames)} hit_frames={frames}',not frames)
scene.frame_set(1)
if not all(checks):
    raise RuntimeError(f'{len(checks)-sum(checks)} checks failed')
print(f'ALL PASS {len(checks)}/{len(checks)}')
