import bpy, bmesh, numpy as np
from math import sin, cos, pi, sqrt, radians, atan
from mathutils import Vector, Matrix
from pathlib import Path

base = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene['detail_seed']=23338
variation=np.random.default_rng(23338)
scene.name = 'TERN 07 | Survey Systems'
scene.unit_settings.system = 'METRIC'
scene.frame_end = 240
scene.render.fps = 24
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure=-.45
scene.render.filepath = '//frames/'
groups = {}
for name in 'Airframe ControlSurfaces Propulsion LandingGear Details Rig Lighting'.split():
    groups[name] = bpy.data.collections.new(name)
    scene.collection.children.link(groups[name])

def finish(name, rgb, metal=0, rough=.32, glass=0, light=0, grain=0, fine_finish=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb,1)
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    for socket, value in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Transmission Weight',glass),('Coat Weight',.33 if rough<.4 else .03),('Emission Color',(*rgb,1)),('Emission Strength',light)]:
        shader.inputs[socket].default_value = value
    if grain:
        def node(kind, pos):
            item = tree.nodes.new('ShaderNode'+kind)
            item.location = pos
            return item
        coord = node('TexCoord',(-1130,240))
        tex = node('TexChecker' if grain<0 else 'TexNoise',(-890,240))
        tex.inputs['Scale'].default_value = abs(grain)
        tree.links.new(coord.outputs['Object'],tex.inputs[0])
        if grain<0:
            rotate=node('VectorRotate',(-1120,-220))
            rotate.inputs['Axis'].default_value=(0,1,0)
            rotate.inputs['Angle'].default_value=pi/4
            tree.links.new(coord.outputs['Object'],rotate.inputs[0])
            tree.links.new(rotate.outputs[0],tex.inputs[0])
            yarn=node('TexWave',(-870,-290))
            yarn.inputs['Scale'].default_value=220
            tree.links.new(rotate.outputs[0],yarn.inputs[0])
            tree.links.new(yarn.outputs[0],tex.inputs[1])
            yarn.bands_direction='Z'
            warp=node('TexWave',(-620,-420))
            warp.inputs['Scale'].default_value=220
            tree.links.new(rotate.outputs[0],warp.inputs[0])
            tree.links.new(warp.outputs[0],tex.inputs[2])
        ramp = node('ValToRGB',(-630,270))
        factors = (.45,1.065) if grain<0 else ((.985,1.015) if fine_finish else (.805,1.065))
        for elem,factor in zip(ramp.color_ramp.elements,factors):
            elem.color = (*[value*factor for value in rgb],1)
        pattern=tex.outputs[0] if grain<0 else tex.outputs['Fac']
        tree.links.new(pattern,ramp.inputs[0])
        roughness=node('MapRange',(-340,420))
        roughness.inputs[3].default_value=rough-(.014 if fine_finish else .12)
        roughness.inputs[4].default_value=rough+(.018 if fine_finish else .13)
        tree.links.new(pattern,roughness.inputs[0])
        tree.links.new(roughness.outputs[0],shader.inputs['Roughness'])
        if grain<0: tree.links.new(ramp.outputs[0],shader.inputs[0])
        bump = node('Bump',(-360,-45))
        bump.inputs['Strength'].default_value = .045
        bump.inputs['Distance'].default_value = .00008
        tree.links.new(pattern,bump.inputs['Height'])
        if fine_finish or grain<0 or grain>100:
            tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    if fine_finish:
        def node(kind, pos):
            item = tree.nodes.new('ShaderNode'+kind)
            item.location = pos
            return item
        coord = node('TexCoord',(-1040,520))
        micro = node('TexNoise',(-810,520))
        micro.inputs['Scale'].default_value=90
        micro.inputs['Detail'].default_value=2
        micro.inputs['Roughness'].default_value=.48
        tree.links.new(coord.outputs['Object'],micro.inputs['Vector'])
        bump = node('Bump',(-570,520))
        bump.inputs['Strength'].default_value=.12
        bump.inputs['Distance'].default_value=.000025
        tree.links.new(micro.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    if metal>.65 and not glass:
        shader.inputs['Anisotropic'].default_value=.32 if metal>.8 else .18
    if fine_finish:
        shader.inputs['Coat Weight'].default_value=.16
        shader.inputs['Coat Roughness'].default_value=.31
    return mat

white = finish('Ash | clean matte gray paint',(.235,.259,.278),.035,.79,grain=4,fine_finish=1)
blue = finish('Dove | clean gray underside',(.192,.216,.235),.055,.82,grain=6,fine_finish=1)
alloy = finish('Store | satin alloy',(.405,.432,.44),.24,.48,grain=19)
shell = finish('Store | phosphate',(.158,.196,.205),.43,.52,grain=21)
ochre = finish('Store | identification',(.64,.357,.066),.16,.55,grain=30)
oxide = finish('Hot end | temper',(.155,.101,.078),.68,.45,grain=24)
orange = finish('Pewter | edge protection',(.18,.213,.245),.24,.43)
ink = finish('Panel seal',(.008,.015,.022),.15,.44)
steel = finish('Machined titanium',(.42,.49,.56),.88,.22)
dark = finish('Graphite anodized',(.054,.078,.099),.74,.29)
gold = finish('Bronze oxide',(.64,.29,.07),.77,.27)
portglass = finish('SWIR filter',(.009,.036,.068),.52,.105,.21)
cover = finish('Clear position lens',(.82,.91,.97),0,.085,.94)
ceramic = finish('RF transparent ceramic',(.317,.339,.35),.04,.71,grain=7)
optic = finish('Sapphire AR',(.012,.018,.047),.48,.085,.28)
filterglass=finish('Dichroic EO',(.027,.036,.073),.56,.12,.22)
thermal=finish('Germanium IR',(.044,.035,.064),.65,.15,.18)
rubber = finish('Vulcanized rubber',(.013,.016,.02),0,.86,grain=140)
compound=finish('Shoulder compound',(.022,.026,.031),0,.74)
for material in (rubber,compound):
    material.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.17
panels=[finish('Ash | '+label,tuple(value*factor for value in (.235,.259,.278)),.035,rough,fine_finish=1) for label,factor,rough in [('access',1.038,.55),('structural',.964,.68)]]
carbon = finish('Carbon | woven',(.051,.066,.081),.48,.29,grain=-180)
red = finish('Port LED',(1,.008,.003),light=5)
green = finish('Starboard LED',(.005,1,.21),light=4)
ice = finish('Beacon LED',(.8,.94,1),light=6)
floor_mat = finish('Studio slate',(.075,.098,.129),0,.86)
root = None
group = 'Rig'
zero = (0,0,0)

def put(name,data,pos=zero,parent=None,collection=None):
    obj = bpy.data.objects.new(name,data)
    groups[collection or group].objects.link(obj)
    obj.parent = parent or (root if group!='Lighting' else None)
    obj.location = pos
    return obj

def pivot(name,pos,parent=None):
    obj = put(name,None,pos,parent,'Rig')
    obj.empty_display_size = .105
    return obj

root = pivot('CTRL.Aircraft',zero)
def key(obj,axis,poses,limit=None):
    for frame,angle in poses:
        obj.rotation_euler[axis] = radians(angle)
        obj.keyframe_insert('rotation_euler',index=axis,frame=frame)
    action = obj.animation_data.action
    action.name = 'Check | '+obj.name
    for point in action.fcurves[0].keyframe_points:
        point.interpolation = 'BEZIER' if limit else 'LINEAR'
        point.handle_left_type = point.handle_right_type = 'AUTO_CLAMPED'
    if limit:
        constraint = obj.constraints.new('LIMIT_ROTATION')
        constraint.owner_space = 'LOCAL'
        for index,letter in enumerate('xyz'):
            setattr(constraint,'use_limit_'+letter,True)
            for bound,factor in [('min',-1),('max',1)]:
                setattr(constraint,bound+'_'+letter,radians(limit*factor) if index==axis else 0)
    return obj

def mesh(name,verts,faces,mat,parent=None,pos=zero,smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    edit = bmesh.new()
    edit.from_mesh(data)
    bmesh.ops.recalc_face_normals(edit,faces=list(edit.faces))
    edit.to_mesh(data)
    edit.free()
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth and len(face.vertices)==4
    return put(name,data,pos,parent)

def bevel(obj,width):
    mod = obj.modifiers.new('Edge highlights','BEVEL')
    mod.width,mod.segments,mod.harden_normals = width,3,True
    return obj

def loft(name,rings,mat,parent=None,pos=zero,sub=0,paint=None):
    count = len(rings[0])
    total = len(rings)*count
    faces = []
    for start in range(0,total-count,count):
        for index in range(count):
            here,nxt = start+index,start+(index+1)%count
            faces.append((here,nxt,nxt+count,here+count))
    faces.extend([tuple(range(count)),tuple(range(total-count,total))])
    obj = mesh(name,sum(rings,[]),faces,mat,parent,pos)
    if name.startswith(('Fuselage','MainWing','Aileron','Fin','Stabilizer')):
        layout=obj.data.uv_layers.new(name='Skin | longitudinal')
        for face in obj.data.polygons:
            for loop in face.loop_indices:
                row,col=divmod(obj.data.loops[loop].vertex_index,count)
                if face.index>=total-count:
                    center=.25 if row==0 else .75
                    uv=(center+.08*cos(2*pi*col/count),.09+.08*sin(2*pi*col/count))
                else:
                    if col==0 and face.index%count==count-1: col=count
                    uv=(.01+.98*col/count,.19+.80*row/(len(rings)-1))
                layout.data[loop].uv=uv
    if paint:
        for face in obj.data.polygons[:-2]:
            color = paint(face.index//count,face.index%count)
            if color.name not in obj.data.materials:
                obj.data.materials.append(color)
            face.material_index = obj.data.materials.find(color.name)
    if sub:
        mod = obj.modifiers.new('Fairing continuity','SUBSURF')
        mod.levels = mod.render_levels = sub
    return obj

angles = [pi*index/24 for index in range(48)]
def hull(name,rows,mat,parent=None,pos=zero,paint=None):
    return loft(name,[[(width*cos(angle),station,height+depth*sin(angle)) for angle in angles] for station,width,depth,height in rows],mat,parent,pos,2,paint)

def ball(name,pos,size,mat,parent=None):
    data = bpy.data.meshes.new(name)
    edit = bmesh.new()
    bmesh.ops.create_uvsphere(edit,u_segments=40,v_segments=24,radius=1)
    bmesh.ops.scale(edit,vec=size,verts=list(edit.verts))
    edit.to_mesh(data)
    edit.free()
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = True
    return put(name,data,pos,parent)

def rod(name,start,end,radius,mat,parent=None,edge=.002,sides=36):
    delta = Vector(end)-Vector(start)
    rings = [[(radius*cos(2*pi*idx/sides),radius*sin(2*pi*idx/sides),height) for idx in range(sides)] for height in (0,delta.length)]
    obj = loft(name,rings,mat,parent,start)
    obj.rotation_euler = delta.to_track_quat('Z','Y').to_euler()
    return bevel(obj,edge) if edge else obj

def box(name,pos,size,mat,parent=None,edge=.006):
    rings = [[(signx*size[0]/2,signy*size[1]/2,signz*size[2]/2) for signx,signy in [(-1,-1),(1,-1),(1,1),(-1,1)]] for signz in (-1,1)]
    obj = loft(name,rings,mat,parent,pos)
    for face in obj.data.polygons:
        face.use_smooth = False
    return bevel(obj,edge)

def line(name,points,width,mat,parent=None,closed=False):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth,data.bevel_resolution = width,2
    spline = data.splines.new('POLY')
    spline.points.add(len(points)-1)
    for point,coord in zip(spline.points,points):
        point.co = (*coord,1)
    spline.use_cyclic_u = closed
    data.materials.append(mat)
    return put(name,data,zero,parent)

def repeat(obj,count,offset):
    mod = obj.modifiers.new('Pitch','ARRAY')
    mod.use_relative_offset,mod.use_constant_offset = False,True
    mod.constant_offset_displace,mod.count = offset,count

group = 'Airframe'
body=[(-3.12,.027,.026,1.43),(-3.105,.111,.099,1.45),(-3.035,.21,.195,1.492),
      (-2.89,.293,.312,1.555),(-2.68,.346,.402,1.593),(-2.43,.359,.433,1.604),
      (-2.15,.363,.425,1.584),(-1.88,.357,.385,1.54),(-1.55,.354,.339,1.50),
      (-1.22,.355,.307,1.475),(-.94,.351,.29,1.465),(-.45,.344,.281,1.465),
      (.05,.332,.272,1.47),(.55,.32,.264,1.48),(1,.305,.253,1.49),
      (1.45,.282,.241,1.502),(1.84,.259,.227,1.51),(2.15,.239,.219,1.52),
      (2.47,.216,.196,1.529),(2.68,.191,.173,1.535),(2.79,.155,.145,1.54),
      (2.84,.116,.112,1.54),(2.85,.104,.102,1.54)]
def livery(row,index):
    if index>23: return blue
    return ceramic if row<9 else (panels[0] if row in (10,14,15,19) else panels[1] if row in (12,17,18) else white)
skin=hull('Fuselage',body,white,paint=livery)
for vertex in skin.data.vertices:
    row,col=divmod(vertex.index,48)
    delta=col-36
    if 6<=row<=12 and abs(delta)<=4:
        vertex.co.x=delta*.042 if abs(delta)<4 else .138*(1 if delta>0 else -1)
        vertex.co.z=1.567 if abs(delta)<4 else 1.214
skin.modifiers.new('Skin normals','WEIGHTED_NORMAL').weight=12
mask=skin.vertex_groups.new(name='SATCOM.Radome')
mask.add([row*48+idx for row in range(10) for idx in range(25)],1,'REPLACE')
line('SATCOM.Radome',[(.354*cos(angle),-1.22,1.475+.309*sin(angle)) for angle in angles[:25]],.003,dark)
for idx,(start,end,width,mat) in enumerate([(-3.08,-3.19,.027,blue),(-3.19,-3.32,.014,steel),(-3.32,-3.54,.007,steel)]):
    rod('Pitot.'+str(idx),(0,start,1.43),(0,end,1.43),width,mat)
rod('GPS.Pedestal',(0,-.86,1.72),(0,-.86,1.768),.068,dark)
ball('GPS.Puck',(0,-.86,1.775),(.079,.101,.031),white)
loft('DataLink.Blade',[[(width*cos(angle),station+length*sin(angle),height) for angle in angles] for height,width,length,station in [(1.71,.024,.115,.42),(1.77,.021,.098,.44),(1.966,.011,.056,.54),(1.972,.009,.053,.546)]],blue,sub=1)

def foil(frac):
    return 5*.135*(.2969*sqrt(frac)-.126*frac-.3516*frac**2+.2843*frac**3-.1015*frac**4)

def wingpoint(dist,frac,upper,side,kind):
    tail=kind=='Stabilizer'
    chord=.93-.346*dist if tail else 1.15-.128*dist
    hinge=2.38+.155*dist if tail else .46+.018*dist
    thickness=upper*foil(frac)*chord
    if tail:
        return (side*(.122+dist*.766-thickness*.643),hinge+(frac-.72)*chord,1.536+dist*.643+thickness*.766)
    return (side*dist,hinge+(frac-.72)*chord,1.592+.026*dist+thickness+chord*.042*frac*(.72-frac))

def panel(name,stations,front,rear,side,kind,mat,parent=None,transform=None):
    samples = [front+(rear-front)*(.5-.5*cos(pi*idx/36)) for idx in range(37)]
    profile = [(frac,1) for frac in samples]+[(frac,-1) for frac in reversed(samples[int(front==0):])]
    rings = [[wingpoint(dist,frac,upper,side,kind) for frac,upper in profile] for dist in stations]
    if transform:
        rings = [[transform @ Vector(coord) for coord in ring] for ring in rings]
    def bands(row,index):
        if front==0 and profile[index][0]<.022: return blue
        return panels[row%2] if name.startswith('MainWing.') and row in (1,3,5) else mat
    return loft(name,rings,mat,parent,paint=bands)

def store(name,pos,scale):
    carrier=pivot('Station'+name,pos)
    carrier.scale=(scale,)*3
    loft('Pylon'+name,[[(width*cos(angle),station+length*sin(angle),level) for angle in angles] for width,length,station,level in [(.041,.336,.02,.174),(.047,.329,.02,.213),(.052,.254,.063,.27/scale),(.069,.31,.052,.36/scale)]],blue,carrier)
    box('Carrier rail'+name,(0,0,.172),(.132,.787,.042),orange,carrier)
    box('Track'+name,(0,0,.15),(.086,.741,.017),dark,carrier,.003)
    rows=[(-.753,.062),(-.746,.065),(-.678,.099),(-.605,.116),(-.561,.12),(-.55,.12),(-.325,.12),(-.313,.12),(-.29,.12),(-.28,.12),(.284,.12),(.30,.12),(.32,.12),(.51,.118),(.63,.114),(.714,.086),(.728,.085)]
    colors=[dark,shell,shell,shell,steel,white,dark,ochre,steel,alloy,dark,orange,blue,blue,shell,dark]
    hull('SurveyPod'+name,[(station,width,width,0) for station,width in rows],alloy,carrier,paint=lambda row,index: colors[row])
    ball('Seek glass'+name,(0,-.744,0),(.063,.055,.063),optic,carrier)
    for depth,radius,mat in [(-.75,.064,steel),(-.69,.095,dark),(-.559,.121,dark),(-.531,.121,orange),(-.098,.121,orange),(.497,.119,dark),(.72,.088,steel)]:
        line('Section seal'+name,[(radius*cos(angle),depth,radius*sin(angle)) for angle in angles],.0025,mat,carrier,True)
    for depth,radius,mat in [(.733,.081,oxide),(.737,.066,steel),(.74,.059,ink),(.743,.034,dark)]:
        rod('Rear insert'+name,(0,.726,0),(0,depth,0),radius,mat,carrier,.001)
    for index in range(4):
        angle=pi/4+index*pi/2
        for label,outline,mat in [('Vane',[(-.226,.112),(.205,.112),(.193,.206),(.108,.206)],white),('Fin',[(.391,.108),(.653,.096),(.701,.247),(.585,.247)],blue),('Tab',[(.664,.096),(.731,.095),(.757,.247),(.709,.247)],shell)]:
            blade=loft(label+name,[[(radius,depth,offset) for depth,radius in outline] for offset in [-.005,.005]],mat,carrier)
            blade.rotation_euler.y=angle
            for face in blade.data.polygons: face.use_smooth=False
            bevel(blade,.002)
        rod('Tab pivot'+name,(.117*cos(angle),.655,-.117*sin(angle)),(.218*cos(angle),.69,-.218*sin(angle)),.007,steel,carrier)
    for face in [-1,1]:
        box('Rail lip'+name,(face*.064,0,.186),(.013,.76,.016),steel,carrier,.002)
        for depth in [-.213,.202]:
            box('Saddle'+name,(face*.047,depth,.134),(.029,.085,.051),shell,carrier,.007)
            line('Hook'+name,[(face*.062,depth-.025,.158),(face*.08,depth-.018,.099),(face*.075,depth+.015,.089),(face*.058,depth+.024,.105)],.009,steel,carrier)
            rod('Catch'+name,(face*.057,depth,.146),(face*.074,depth,.146),.013,dark,carrier,.001,6)
        for depth in [-.32,-.14,0,.14,.32]:
            rod('Rail lock'+name,(face*.064,depth,.17),(face*.069,depth,.17),.006,ink,carrier,.001,8)
        for depth,level in [(.172,.226),(.266,.098)]:
            rod('Socket'+name,(0,depth,level),(face*.094,depth,level),.016,steel,carrier,.002,8)
            rod('Socket boot'+name,(face*.094,depth,level),(face*.106,depth,level),.011,ink,carrier,.001)
        line('Umbilical'+name,[(face*(.104+.035*sin(angle)),.219-.047*cos(angle),.162+.064*cos(angle)) for angle in angles[:25]],.006,ink,carrier)
        box('Rack access'+name,(face*.044,-.051,.229),(.009,.185,.051),orange,carrier,.004)
        for offset in (-.12,.018):
            rod('Rack lock'+name,(face*.047,offset,.229),(face*.056,offset,.229),.012,steel,carrier,.001,6)
        for depth in [-.127,-.067,-.007,.023]:
            rod('Rack pin'+name,(face*.047,depth,.229),(face*.051,depth,.229),.005,steel,carrier,.001,8)
        for depth in [-.544,.31]:
            for angle in [-.48,-.24,0,.24,.48]:
                ball('Store lock'+name,(face*.12*cos(angle),depth,.12*sin(angle)),(.0035,)*3,steel,carrier)

for side,suffix in [(-1,'.L'),(1,'.R')]:
    for kind,control,stations in [('MainWing','Aileron',[.19,.61,1.8,3.16,4.2,5.18,5.72]),('Stabilizer','Ruddervator',[0,.2,.54,1.08,1.54])]:
        group='Airframe'
        tail=kind=='Stabilizer'
        split=1 if tail else 3
        panel(kind+suffix,stations,0,.709,side,kind,white)
        panel(kind+'FixedTE'+suffix,stations[:split+1],.719,1,side,kind,white)
        origin=Vector(wingpoint(stations[split],.72,0,side,kind))
        axis=side*(Vector(wingpoint(stations[-1],.72,0,side,kind))-origin)
        mount=pivot('Axis.'+control+suffix,origin)
        mount.rotation_euler=axis.to_track_quat('X','Z').to_euler()
        poses=[(1,0),(111,0),(122,19),(132,0),(143,side*23),(154,-side*16),(160,0),(240,0)] if tail else [(1,0),(82,0),(93,side*21),(103,-side*18),(110,0),(240,0)]
        joint=key(pivot('CTRL.'+control+suffix,zero,mount),0,poses,28)
        group='ControlSurfaces'
        panel(control+suffix,[stations[split]+(.023 if tail else .012)]+stations[split+1:],.732,1,side,kind,panels[0],joint,mount.rotation_euler.to_matrix().inverted().to_4x4() @ Matrix.Translation(-origin))
        for idx in range(3):
            dist=stations[split]+(.12+.38*idx)*(stations[-1]-stations[split])
            rod(control+'Pin'+suffix+str(idx),wingpoint(dist-.042,.72,0,side,kind),wingpoint(dist+.042,.72,0,side,kind),.016,dark)
            for offset in (-.033,.033):
                rod(control+' Bearing'+suffix,wingpoint(dist+offset-.007,.72,0,side,kind),wingpoint(dist+offset+.007,.72,0,side,kind),.019,steel,edge=.001)
    group='Airframe'
    rings=[]
    for span,rise,sweep,chord,tilt in [(5.715,1.741,0,.35,0),(5.792,1.746,.028,.31,.35),(5.85,1.79,.058,.26,1.06),(5.925,1.962,.131,.15,1.29),(5.968,2.091,.205,.068,1.33),(5.97,2.10,.209,.062,1.33)]:
        rings.append([(side*(span-.06*chord*sin(angle)*sin(tilt)),.563+sweep+chord*(.5-.5*cos(angle)-.72),rise+.06*chord*sin(angle)*cos(tilt)) for angle in angles])
    loft('Winglet'+suffix,rings,white,sub=1,paint=lambda row,index: blue if row==4 else white)
    ball('BeaconBase'+suffix,(side*5.839,.385,1.792),(.026,.064,.027),dark)
    ball('PositionLight'+suffix,(side*5.84,.348,1.792),(.019,.038,.018),green if side>0 else red)
    ball('LensCover'+suffix,(side*5.84,.348,1.792),(.023,.043,.022),cover)
    ball('WingFillet'+suffix,(side*.292,.19,1.574),(.205,.731,.117),white)
    ball('SensorSocket'+suffix,(side*.348,-2.04,1.618),(.029,.09,.049),dark)
    ball('SensorWindow'+suffix,(side*.36,-2.04,1.618),(.022,.074,.036),portglass)
    for number,dist in enumerate([1.56,2.61]):
        name=suffix+str(number+1)
        height=1.592+.026*dist
        pos=(side*dist,.127,height-.366)
        store(name,pos,1-.22*number)
ball('TailBeacon',(0,2.597,1.716),(.029,.039,.027),ice)
ball('TailLens',(0,2.597,1.716),(.036,.045,.033),cover)
group='Propulsion'
drive=key(pivot('CTRL.Propeller',(0,2.926,1.54)),1,[(1,12),(240,12+239*22)])
rod('Hub',(0,-.124,0),(0,.034,0),.098,steel,drive)
for index in range(12):
    angle=pi*index/6
    ball('Spinner bolt',(.123*cos(angle),.019,.123*sin(angle)),(.005,.005,.005),dark,drive)
for station,radius in [(2.756,.159),(2.801,.135),(2.834,.114)]:
    line('Gearbox rim',[(radius*cos(angle),station,1.54+.947*radius*sin(angle)) for angle in angles],.006,steel,closed=True)
hull('Spinner',[(depth,size,size,0) for depth,size in [(-.054,.112),(-.042,.123),(.029,.128),(.073,.117),(.169,.082),(.251,.018),(.256,.005)]],white,drive,paint=lambda row,index: orange if row==1 else white)

for idx in range(3):
    rotation = Matrix.Rotation(idx*2*pi/3,3,'Y')
    rotation=rotation @ Matrix.Scale(.68,3)
    rod('BladeCollar'+str(idx),rotation@Vector((0,0,.155)),rotation@Vector((0,0,.254)),.036,dark,drive)
    sections = []
    for radius,width,twist,sweep in [(.21,.045,48,0),(.29,.06,43,0),(.43,.095,35,.014),(.63,.097,24,.023),(.83,.075,17,.005),(.9,.063,14,-.013),(.93,.058,13,-.023),(1.01,.04,10,-.056),(1.03,.008,10,-.074)]:
        sections.append([rotation@(Vector((sweep,0,radius))+Matrix.Rotation(radians(twist),3,'Z')@Vector((width*cos(angle),width*.145*sin(angle),0))) for angle in angles])
    loft('Scimitar'+str(idx),sections,carbon,drive,sub=1,paint=lambda row,index: orange if row>=6 else white if row==4 else carbon)

group = 'LandingGear'
for side,suffix in [(0,'.Nose'),(-1,'.L'),(1,'.R')]:
    radius = .177 if side else .14
    height = 1.46 if side else 1.342
    station = .425 if side else -1.78
    span = side*.715
    drop = height-radius
    if side:
        profile=[(-1.37,.012),(-1.27,.135),(-1.16,.192),(-1.08,.197),(-.85,.197),(-.61,.197),(-.49,.19),(-.33,.18),(.51,.171),(.61,.165),(.76,.086),(.9,.012)]
        rings=[]
        for depth,width in profile:
            ring=[(width*cos(angle),depth,.018+width*1.31*sin(angle)) for angle in angles]
            if -1.16<=depth<=.61:
                roof=.208 if depth<-.49 else .128
                for index in range(-9,10):
                    lateral=abs(index)
                    reach= min(lateral*.024,.134) if lateral<=6 else [.138,.14,.145][lateral-7]
                    level=roof if lateral<=6 else [roof-.035,-.086,-.097][lateral-7]
                    ring[36+index]=((1 if index>0 else -1)*reach,depth,level)
            rings.append(ring)
        loft('WheelBay'+suffix,rings,white,pos=(span,0,height),sub=2,paint=lambda row,index: dark if 2<=row<=8 and 28<=index<44 else white)
    leg = key(pivot('CTRL.Gear'+suffix,(span,station,height)),0,[(1,0),(37,0),(90,-90 if side else 90),(161,-90 if side else 90),(216,0),(240,0)],92)
    rod('Trunnion'+suffix,(-.12,0,0),(.12,0,0),.068,steel,leg)
    anchor=-.279 if side else .29
    folding=pivot('CTRL.Brace'+suffix,zero,leg)
    for frame,ratio in [(1,1),(37,1),(72,.32),(90,.32),(161,.32),(181,.32),(216,1),(240,1)]:
        folding.scale.y=ratio
        folding.keyframe_insert('scale',index=1,frame=frame)
    rod('Drag brace'+suffix,(0,anchor,0),(0,anchor*.41,-.321),.023,blue,folding)
    rod('Brace piston'+suffix,(0,anchor*.43,-.31),(0,0,-.542),.014,steel,folding)
    rod('Link pin'+suffix,(-.054,anchor*.41,-.321),(.054,anchor*.41,-.321),.026,dark,folding)
    for sign in (-1,1):
        rod('Brace locknut'+suffix,(sign*.053,anchor*.41,-.321),(sign*.065,anchor*.41,-.321),.021,steel,folding,.001,6)
    for ratio in (.625,.651):
        rod('Oleo wiper'+suffix,(0,0,-drop*ratio),(0,0,-drop*ratio-.012),.038,gold if ratio==.625 else dark,leg,.001)
    rod('Oleo'+suffix,zero,(0,0,-drop*.62),.045,white,leg)
    rod('Piston'+suffix,(0,0,-drop*.59),(0,0,-drop+radius),.031,steel,leg)
    for idx,ratio in enumerate([.33,.58,.77]):
        rod('Cuff'+str(idx)+suffix,(0,0,-drop*ratio),(0,0,-drop*ratio-.035),.052,dark,leg)
    for fork in [-1,1]:
        rod('Yoke'+str(fork)+suffix,(0,0,-drop+radius+.06),(.081*fork,0,-drop+radius),.026,steel,leg)
        rod('Fork'+str(fork)+suffix,(.081*fork,0,-drop+radius),(.081*fork,0,-drop),.023,steel,leg)
    for offset,mat in [(.041,ink),(.019,steel)]:
        line('Hydraulics'+suffix,[(offset,.031,-.08),(offset,.031,-.434)]+[(offset,.031+.065*sin(angle)**2,-.434-.398*angle/pi) for angle in angles[:25]]+[(offset,.031,-drop+.13)],.006,mat,leg)
        for level in [-.414,-.832]:
            rod('Compression nut'+suffix,(offset,.031,level),(offset,.031,level+.024),.011,orange,leg,.001,6)
    for idx,(width,extent,mat) in enumerate([(radius*.62,.059,steel),(radius*.46,.063,dark),(radius*.32,.065,steel),(.029,.105,gold)]):
        rod('HubLayer'+str(idx)+suffix,(-extent,0,-drop),(extent,0,-drop),width,mat,leg)
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=24,major_radius=radius*.765,minor_radius=radius*.235)
    wheel = bpy.context.object
    wheel.name = 'Tire'+suffix
    for coll in list(wheel.users_collection): coll.objects.unlink(wheel)
    groups[group].objects.link(wheel)
    wheel.parent,wheel.location,wheel.rotation_euler.y,wheel.scale.z = leg,(0,0,-drop),pi/2,1.48
    wheel.data.materials.append(rubber)
    for sign in (-1,1):
        for band in (.71,.82):
            reach=sign*1.48*radius*sqrt(.235**2-(band-.765)**2)
            line('Sidewall rib'+suffix,[(reach,radius*band*cos(angle),-drop+radius*band*sin(angle)) for angle in np.linspace(0,2*pi,96,endpoint=False)],.0018,compound,leg,True)
    for face in wheel.data.polygons: face.use_smooth=True
    panel_side = side or -1
    setback = .040 if side else 0
    door = mesh('Door'+suffix,[(panel_side*.108,depth+setback,-drop*ratio) for depth,ratio in [(-.09,.12),(.09,.12),(.078,.64),(-.035,.74),(-.089,.68)]],[(0,1,2,3,4)],white,leg)
    gauge=door.modifiers.new('Skin gauge','SOLIDIFY')
    gauge.thickness,gauge.offset=.018,0
    bevel(door,.006)
    for ratio in [.195,.48]:
        rod('Door hinge'+suffix,(panel_side*.109,setback-.085,-drop*ratio),(panel_side*.109,setback-.085,-drop*ratio-.087),.014,steel,leg)
        box('Hinge leaf'+suffix,(panel_side*.118,setback-.06,-drop*ratio-.043),(.006,.049,.065),blue,leg,.002)
    inset = [(-.030,.144),(.066,.144),(.056,.63),(-.021,.707),(-.030,.662)] if side else [(-.066,.144),(.066,.144),(.056,.63),(-.031,.707),(-.066,.662)]
    line('Door inset'+suffix,[(panel_side*.118,depth+setback,-drop*ratio) for depth,ratio in inset],.002,orange,leg,True)
    box('DoorBrace'+suffix,(panel_side*.054,0,-.39),(.118,.035,.038),dark,leg)
    for ratio in [.32,.36,.6]:
        box('DoorBand'+suffix,(panel_side*.116,.054 if side else 0,-drop*ratio),(.003,.074 if side else .158,.017 if ratio!=.36 else .036),orange if ratio!=.6 else blue,leg,.001)
    for offset in ([.025,.083] if side else [-.058,.058]):
        for ratio in [.27,.55]:
            rod('DoorScrew'+suffix,(panel_side*.105,offset,-drop*ratio),(panel_side*.123,offset,-drop*ratio),.007,dark,leg,.001,12)
    joints=[(0,.041,-drop*.55),(0,.144,-drop*.68),(0,.03,-drop*.793)]
    for index,coord in enumerate(joints):
        rod('ScissorPin'+suffix,(-.034,*coord[1:]),(.034,*coord[1:]),.015,gold,leg)
        if index:
            for offset in [-.021,.021]:
                rod('TorqueLink'+suffix,(offset,*joints[index-1][1:]),(offset,*coord[1:]),.012,steel,leg)
    for face in [-1,1]:
        for spoke in range(9):
            angle=2*pi*spoke/9
            rib=box('WheelSpoke'+suffix,(face*.066,radius*.398*cos(angle),-drop+radius*.398*sin(angle)),(.009,radius*.34,.012),steel,leg,.002)
            rib.rotation_euler.x=angle
            rod('WheelNut'+suffix,(face*.063,radius*.25*cos(angle),-drop+radius*.25*sin(angle)),(face*.074,radius*.25*cos(angle),-drop+radius*.25*sin(angle)),.005,dark,leg,.0006,6)
    tread=pivot('TreadAxis'+suffix,(0,0,-drop),leg)
    tread.rotation_euler.x=2*pi/72
    treadmesh=mesh('Tread'+suffix,[(lateral,depth+.14*lateral,high) for high in (radius-.006,radius+.0004) for lateral,depth in [(-.022,-.004),(.022,-.004),(.022,.004),(-.022,.004)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],rubber,leg,(0,0,-drop),False)
    treadmesh.data.materials[0]=compound
    bevel(treadmesh,.0016)
    array=treadmesh.modifiers.new('72 tread blocks','ARRAY')
    array.use_relative_offset=False
    array.use_object_offset=True
    array.offset_object=tread
    array.count=72

group = 'Details'
for station,width,depth,height in body[3:21]:
    if station in (-1.22,-2.36,-1.88,-1.55,.05,2.68): continue
    seam=line('Bulkhead | %.2f'%station,[(width*cos(angle),station,height+depth*sin(angle)) for angle in np.linspace(0,2*pi,144,endpoint=False)],.0022,dark,closed=True)
    wrap=seam.modifiers.new('Flush to shell','SHRINKWRAP')
    wrap.target=skin
    wrap.wrap_mode='ABOVE_SURFACE'
    wrap.offset=.001
for side in [-1,1]:
    for angle in [-.82,-.49,.42,.82]:
        samples=np.linspace(body[3][0],body[20][0],161)
        widths,depths,heights=[np.interp(samples,np.array(body)[:,0],values) for values in np.array(body).T[1:]]
        seam=line('Longeron',[(side*width*cos(angle),station,height+depth*sin(angle)) for station,width,depth,height in zip(samples,widths,depths,heights)],.0016,orange)
        wrap=seam.modifiers.new('Flush to shell','SHRINKWRAP')
        wrap.target,wrap.wrap_mode,wrap.offset=skin,'ABOVE_SURFACE',.0009
rod('GimbalFlange',(0,-2.414,1.08),(0,-2.414,1.23),.184,dark)
rod('Turret fairing',(0,-2.414,1.138),(0,-2.414,1.214),.199,blue)
rod('Azimuth race',(0,-2.414,1.125),(0,-2.414,1.138),.19,steel)
yaw = key(pivot('CTRL.Scan',(0,-2.414,.964)),2,[(1,32),(62,65),(120,-59),(187,51),(240,32)],72)
pitch = key(pivot('CTRL.Tilt',zero,yaw),0,[(1,6),(70,33),(143,5),(201,24),(240,6)],40)
ball('Turret',zero,(.197,.197,.197),white,pitch)
for level in [.058,-.104]:
    radius=sqrt(.197**2-level**2)
    line('Turret seal',[(radius*cos(angle),radius*sin(angle),level) for angle in angles],.0018,orange,pitch,True)
for index in range(16):
    angle=pi*index/8
    ball('Azimuth stud',(.184*cos(angle),.184*sin(angle),.153),(.004,.004,.004),steel,yaw)
for side in [-1,1]:
    box('Cradle'+str(side),(.196*side,0,.081),(.047,.134,.21),blue,yaw,.02)
    rod('Bearing'+str(side),(.165*side,0,0),(.225*side,0,0),.066,steel,yaw)
    rod('Cap'+str(side),(.223*side,0,0),(.231*side,0,0),.049,dark,yaw)
    for step in range(8):
        angle=pi*step/4
        ball('Trunnion stud',(.23*side,.038*cos(angle),.038*sin(angle)),(.004,.005,.005),steel,yaw)
for idx,(offset,width) in enumerate([(-.046,.102),(.092,.047)]):
    for layer,(depth,factor,mat) in enumerate([(.195,1,ink),(.2,.88,orange),(.207,.82,dark)]):
        rod('LensBarrel'+str(idx)+'_'+str(layer),(offset,-.12,0),(offset,-depth,0),width*factor,mat,pitch)
    ball('Objective'+str(idx),(offset,-.212,0),(width*.74,.019,width*.74),optic,pitch)
    for tier,ratio in enumerate([.83,.71,.53]):
        line('Focus ring %d.%d'%(idx,tier),[(offset+width*ratio*cos(angle),-.217-tier*.006,width*ratio*sin(angle)) for angle in angles],.0035,dark if tier!=1 else steel,pitch,True)
    ball('Iris'+str(idx),(offset,-.229,0),(width*.41,.008,width*.41),portglass,pitch)
    ball('Coating'+str(idx),(offset,-.238,0),(width*.26,.003,width*.26),optic,pitch)
    ball('Optical shield'+str(idx),(offset,-.242,0),(width*.82,.009,width*.82),thermal if idx else filterglass,pitch)
    ball('Entrance pupil'+str(idx),(offset,-.249,0),(width*.49,.005,width*.49),portglass,pitch)
    line('AR ring'+str(idx),[(offset+width*.55*cos(angle),-.249,width*.55*sin(angle)) for angle in angles],.0016,steel,pitch,True)
    ball('Lens core'+str(idx),(offset,-.254,0),(width*.31,.006,width*.31),optic,pitch)
    loft('Objective sleeve'+str(idx),[[(offset+width*.87*cos(angle),depth,width*.87*sin(angle)) for angle in angles] for depth in [-.199,-.239]],dark,pitch)
    line('Shield rim'+str(idx),[(offset+width*.84*cos(angle),-.24,width*.84*sin(angle)) for angle in angles],.005,ink,pitch,True)
    for step in range(6):
        angle=step*pi/3
        rod('Retainer.%d.%d'%(idx,step),(offset+width*.93*cos(angle),-.193,width*.93*sin(angle)),(offset+width*.93*cos(angle),-.2,width*.93*sin(angle)),.003,steel,pitch,.0005,12)
    for depth in [-.222,-.232]:
        line('Knurl'+str(idx),[(offset+width*.87*cos(angle),depth,width*.87*sin(angle)) for angle in angles],.005,dark,pitch,True)
for side,suffix in [(-1,'.L'),(1,'.R')]:
    ball('IntakeLip'+suffix,(side*.241,1.74,1.532),(.103,.323,.097),blue)
    rod('IntakeThroat'+suffix,(side*.292,1.487,1.543),(side*.292,1.599,1.543),.063,ink)
    line('Intake rim'+suffix,[(side*.292+.063*cos(angle),1.485,1.543+.063*sin(angle)) for angle in angles],.006,steel,closed=True)
    for idx in range(-2,3):
        rod('Grille'+suffix,(side*.292-.049,1.482,1.543+idx*.019),(side*.292+.049,1.482,1.543+idx*.019),.003,dark,edge=.0005)
    rod('Exhaust'+suffix,(side*.19,1.89,1.427),(side*.326,2.249,1.383),.059,oxide)
    rod('ExhaustLiner'+suffix,(side*.326,2.249,1.383),(side*.327,2.253,1.382),.052,ink)
    for idx in range(3):
        delta=Vector((side*.136,.359,-.044))
        point=Vector((side*.19,1.89,1.427))+delta*(.55+.19*idx)
        rod('Exhaust clamp'+suffix,point,point+delta*.038,.062,dark if idx==2 else steel)
        box('Band buckle'+suffix,point+Vector((side*.055,-.018,0)),(.017,.031,.027),steel,edge=.003)
    for depth,mat in [(.66,orange),(.72,oxide),(.83,dark),(.88,oxide)]:
        point=Vector((side*.19,1.89,1.427))+delta*depth
        rod('Temper ring'+suffix,point,point+delta*.045,.0596,mat,edge=.0005)
    lip=box('Vent surround'+suffix,(side*.285,1.23,1.49),(.026,.342,.163),orange,edge=.012)
    lip.rotation_euler.z=side*.052
    box('Vent recess'+suffix,(side*.298,1.23,1.49),(.01,.312,.131),ink,edge=.004).rotation_euler.z=side*.052
    for index in range(7):
        box('Vent vane'+suffix,(side*(.312-index*.0023),1.099+.044*index+variation.uniform(-.002,.002),1.49),(.025,.009,variation.uniform(.116,.127)),blue,edge=.003).rotation_euler.z=side*variation.uniform(.54,.65)
    ball('Tail root'+suffix,(side*.176,2.196,1.585),(.122,.476,.104),white)
    for idx in range(12):
        point=wingpoint(.245+idx*.108,.675,1,side,'Stabilizer')
        ball('V-tail fastener'+suffix,point,(.004,.006,.004),orange)
    for dist in [1.73,2.38,3.34,3.79,5.09,5.53]:
        line('ServiceSeam'+str(dist)+suffix,[wingpoint(dist,idx*.01,1,side,'MainWing') for idx in range(1,72)],.0032,dark)
    for frac in [.14,.65]:
        line('Spar'+str(frac)+suffix,[wingpoint(dist,frac,1,side,'MainWing') for dist in [.44,5.718]],.0023,orange)
    for dist in [1.742,2.392,3.352,3.802,5.102,5.542]:
        path=line('GN.Fasteners'+suffix+str(dist),[wingpoint(dist,idx/100,1,side,'MainWing') for idx in range(3,71)],0,dark)
        if 'Skin | Rivets along seam' not in bpy.data.node_groups:
            rivets=bpy.data.node_groups.new('Skin | Rivets along seam','GeometryNodeTree')
            for direction in ['INPUT','OUTPUT']:
                rivets.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
            def gn(kind,left,top):
                item=rivets.nodes.new(kind)
                item.location=(left,top)
                return item
            source=gn('NodeGroupInput',-620,150)
            points=gn('GeometryNodeCurveToPoints',-400,150)
            points.mode='LENGTH'
            points.inputs['Length'].default_value=.043
            head=gn('GeometryNodeMeshIcoSphere',-620,-170)
            head.inputs['Radius'].default_value=.005
            coat=gn('GeometryNodeSetMaterial',-380,-170)
            coat.inputs['Material'].default_value=dark
            instances=gn('GeometryNodeInstanceOnPoints',-90,120)
            instances.inputs['Scale'].default_value=(1,1,.45)
            output=gn('NodeGroupOutput',180,120)
            for start,end,socket in [(source,points,0),(points,instances,0),(head,coat,0),(coat,instances,2),(instances,output,0)]:
                rivets.links.new(start.outputs[0],end.inputs[socket])
        path.modifiers.new('Flush heads | 43 mm','NODES').node_group=rivets
    for station,width,depth,height in [body[index] for index in [4,9,11,13,16]]:
        path=line('GN.Fasteners.Frame'+suffix,[(side*width*cos(angle),station+.016,height+depth*sin(angle)) for angle in np.linspace(-1.27,1.27,21)],0,dark)
        wrap=path.modifiers.new('Shell seats','SHRINKWRAP')
        wrap.target,wrap.wrap_mode,wrap.offset=skin,'ABOVE_SURFACE',.001
        path.modifiers.new('Frame locks','NODES').node_group=rivets
    for station,level,length,rise in [(-2.555,1.675,.168,.104),(-1.072,1.467,.203,.137),(-.693,1.438,.32,.135),(.293,1.426,.315,.121),(.777,1.471,.29,.158),(1.632,1.389,.246,.105)]:
        outline=[]
        for corner in range(4):
            for angle in np.linspace(corner*pi/2,(corner+1)*pi/2,10):
                outline.append((side*.41,station+(1 if corner in [0,3] else -1)*(length/2-.024)+.024*cos(angle),level+(1 if corner<2 else -1)*(rise/2-.024)+.024*sin(angle)))
        samples=[Vector(start).lerp(Vector(end),step/12) for start,end in zip(outline,outline[1:]+outline[:1]) for step in range(12)]
        gasket=line('Service panel'+suffix,samples,.002,dark,closed=True)
        locks=line('GN.Fasteners.Lid'+suffix,[(side*.41,station+offset*(length/2-.019),level+sign*(rise/2-.017)) for offset in [-1,0,1] for sign in [-1,1]],0,dark,closed=True)
        for item in [gasket,locks]:
            wrap=item.modifiers.new('Skin projection','SHRINKWRAP')
            wrap.target,wrap.wrap_method,wrap.use_project_x=skin,'PROJECT',True
            wrap.use_negative_direction,wrap.use_positive_direction=side>0,side<0
            wrap.offset=.0016
        locks.modifiers.new('Lid fasteners','NODES').node_group=rivets
    ball('Datalink root'+suffix,(side*.095,.78,1.242),(.045,.119,.031),orange)
    loft('Ventral blade'+suffix,[[(side*.095+width*cos(angle),station+length*sin(angle),height) for angle in angles] for height,width,length,station in [(1.258,.018,.087,.78),(1.193,.016,.073,.81),(1.096,.008,.039,.862),(1.09,.007,.037,.866)]],blue,sub=1)
ball('Blade shoe',(0,.427,1.738),(.055,.151,.022),orange)
ball('Belly GPS mount',(0,-.69,1.191),(.089,.126,.038),dark)
ball('Belly GPS cover',(0,-.69,1.172),(.078,.115,.032),ceramic)
rod('Whip ferrule',(0,1.23,1.751),(0,1.248,1.804),.017,steel)
vent=box('CoolingLouvre',(.281,1.097,1.491),(.048,.025,.119),dark,edge=.008)
repeat(vent,7,(-.002,.044,0))
vent.modifiers.new('Port bank','MIRROR').mirror_object=root
ball('AerialFoot',(0,1.23,1.734),(.044,.093,.033),dark)
rod('Aerial0',(0,1.23,1.745),(0,1.329,2.028),.007,orange)
loft('Ventral skeg',[[(.027*cos(angle),station+length*sin(angle),height) for angle in angles] for height,station,length in [(1.4,2.26,.29),(.993,2.369,.171),(.977,2.373,.151)]],blue,sub=1)

glyphs={
    'T':['00 60','30 38'],'E':['60 00 08 68','04 54'],
    'R':['08 00 40 51 52 43 03','33 68'],'N':['08 00 68 60'],
    'O':['10 50 61 67 58 18 07 01 10'],'7':['00 60 28'],'/':['60 08'],
    'S':['60 10 01 03 14 54 65 67 58 08'],'P':['08 00 50 61 63 54 04'],
    'C':['60 10 01 07 18 68'],'U':['00 07 18 58 67 60'],' ':[],
    '!':['30 35','38 38']}
glyphs['0']=glyphs['O']
texture_dir=base/'textures'
texture_dir.mkdir(exist_ok=True)
def graphic(name,text,color):
    mask=np.zeros((144,108*len(text)+24),dtype=np.float32)
    vertical,horizontal=np.indices((144,108))
    for index,char in enumerate(text):
        tile=mask[:,12+108*index:120+108*index]
        for stroke in glyphs[char]:
            points=[(18+int(pair[0])*12,24+int(pair[1])*12) for pair in stroke.split()]
            for (left,top),(right,bottom) in zip(points,points[1:]):
                delta_x,delta_y=right-left,bottom-top
                factor=np.clip(((horizontal-left)*delta_x+(vertical-top)*delta_y)/max(1,delta_x**2+delta_y**2),0,1)
                distance=np.hypot(horizontal-left-factor*delta_x,vertical-top-factor*delta_y)
                np.maximum(tile,np.clip(8-distance,0,1),out=tile)
    vertical,horizontal=np.indices(mask.shape)
    if name=='RESCUE':
        mask=(horizontal>abs(vertical-72)*3)&((horizontal<210)|(abs(vertical-72)<63))&(mask==0)
    if name=='WARNING':
        edge=abs(horizontal-66)-vertical*.46
        mask=(np.roll(mask,10,axis=0)>0)|((vertical>4)&(vertical<141)&(edge<0)&(edge>-6))|((vertical>134)&(vertical<141)&(edge<0))
    if name=='PanelSeal':
        mask=((abs(vertical-72)>68)|(abs(horizontal-mask.shape[1]/2)>mask.shape[1]/2-7))
    pixels=np.ones((*mask.shape,4),dtype=np.float32)
    pixels[:,:,:3]=color
    pixels[:,:,3]=mask[::-1]
    image=bpy.data.images.new(name,width=mask.shape[1],height=mask.shape[0],alpha=True)
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw=str(texture_dir/(name+'.png'))
    image.file_format='PNG'
    image.save()
    image.pack()
    image.filepath='//textures/'+name+'.png'
    mat=finish('Stencil | '+name,color,.1,.42)
    tree=mat.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=image
    tex.location=(-480,250)
    shader=tree.nodes['Principled BSDF']
    tree.links.new(tex.outputs[0],shader.inputs['Base Color'])
    tree.links.new(tex.outputs[1],shader.inputs['Alpha'])
    return mat
registry=graphic('TERN-07','TERN/07',(.084,.101,.12))
walk=graphic('NO-STEP','NO STEP',(.08,.17,.23))
rescue=graphic('RESCUE','        RESCUE ',(.21,.23,.24))
caution=graphic('WARNING','!',(.39,.176,.092))
seal=graphic('PanelSeal','    ',(.13,.21,.26))
def stencil(name,center,width,height,mat,target,rotation=zero,offset=.002):
    grid=[(col/32,row/10) for row in range(11) for col in range(33)]
    faces=[(idx,idx+1,idx+34,idx+33) for idx in range(330) if idx%33!=32]
    obj=mesh(name,[((col-.5)*width,(row-.5)*height,0) for col,row in grid],faces,mat,pos=center)
    layout=obj.data.uv_layers.new()
    for loop in obj.data.loops: layout.data[loop.index].uv=grid[loop.vertex_index]
    obj.rotation_euler=rotation
    wrap=obj.modifiers.new('Paint projection','SHRINKWRAP')
    wrap.wrap_method='PROJECT'
    wrap.use_project_z=True
    wrap.use_negative_direction=True
    wrap.use_positive_direction=False
    wrap.target=scene.objects[target]
    wrap.offset=offset
    return obj
stencil('Registration',(4.38,.282,1.95),1.07,.18,registry,'MainWing.R')
for side,suffix in [(-1,'.L'),(1,'.R')]:
    target='MainWing'+suffix
    for station in [1.41,2.09,3.57,4.94]:
        stencil('Keep clear'+suffix,(side*station,.39,1.95),.274,.063,walk,target)
    stencil('Inspection border'+suffix,(side*.94,.051,1.95),.49,.31,seal,target)
    stencil('Hot surface'+suffix,(side*.94,.051,1.95),.122,.143,caution,target,offset=.003)
    stencil('Recovery'+suffix,(side*.65,-1.57,1.421),.353,.059,rescue,'Fuselage',(pi/2,0,side*pi/2))
    stencil('Flank code'+suffix,(side*.69,-1.575,1.57),.461,.091,registry,'Fuselage',(pi/2,0,side*pi/2))
    for number in [1,2]:
        station=suffix+str(number)
        for label,depth,width,height,material in [('Store code',.069,.222,.045,registry),('Handling',-.432,.068,.067,caution),('Store panel',.23,.096,.057,seal)]:
            mark=stencil(label+station,(side*.18,depth,0),width,height,material,'SurveyPod'+station,(pi/2,0,side*pi/2),.0012)
            mark.parent=scene.objects['Station'+station]
    stencil('Danger'+suffix,(side*.56,-2.303,1.493),.101,.103,caution,'Fuselage',(pi/2,0,side*pi/2))
    for station in [1.95,2.19,3.566]:
        center=Vector(wingpoint(station,.32,1,side,'MainWing'))
        lid=rod('Access hatch'+suffix,center-Vector((0,0,.009)),center+Vector((0,0,.005)),.098,ceramic,edge=.002)
        lid.rotation_euler.y=-side*.05
        phase=variation.uniform(-.22,.22)
        line('Hatch gasket'+suffix,[center+Vector((.099*cos(angle),.099*sin(angle),.003+side*.005*cos(angle))) for angle in angles],.002,dark,closed=True)
        for index in range(8):
            angle=pi*index/4+phase
            point=center+Vector((.083*cos(angle),.083*sin(angle),.005+side*.004*cos(angle)))
            rod('Hatch screw'+suffix,point-Vector((0,0,.002)),point+Vector((0,0,.0015)),.005,dark,edge=.0005,sides=12)
            box('Slot'+suffix,point+Vector((0,0,.0016)),(.007,.0016,.0005),steel,edge=.0001).rotation_euler.z=angle

    for station in [.43,1.05,1.289]:
        line('Tail rib'+suffix,[wingpoint(station,step/100,1,side,'Stabilizer') for step in range(2,72)],.0024,dark)

group = 'Lighting'
mesh('Ground',[(-200,-200,0),(200,-200,0),(200,200,0),(-200,200,0)],[(0,1,2,3)],floor_mat,smooth=False)
scene.world = bpy.data.worlds.new('Marine haze')
scene.world.use_nodes = True
tree = scene.world.node_tree
sky = tree.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'NISHITA'
sky.sun_disc = False
sky.sun_elevation = radians(28)
sky.location = (-530,20)
tree.links.new(sky.outputs[0],tree.nodes['Background'].inputs[0])
tree.nodes['Background'].inputs[1].default_value = .125

def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for name,pos,power,size,color in [('Key',(4,-4,8),1100,5,(1,.88,.74)),('Fill',(-5,-2,5),700,4,(.68,.82,1)),('Rim',(1,5,6),1450,4,(.86,.94,1))]:
    lamp = bpy.data.lights.new(name,'AREA')
    lamp.energy,lamp.shape,lamp.size,lamp.size_y,lamp.color = power,'RECTANGLE',size,size*.58,color
    aim(put(name,lamp,pos),(0,0,1))
def camera(name,pos,target,width):
    data = bpy.data.cameras.new(name)
    data.type,data.ortho_scale = 'ORTHO',width
    obj = put(name,data,pos)
    aim(obj,target)
    return obj
scene.camera=camera('Hero',(10,-9,6.3),(0,.22,1.53),9.62)
camera('Side',(24,-.15,2.53),(0,-.15,1.25),7.65)
camera('Plan',(0,-.16,14),(0,-.16,1),13.57)
camera('Detail',(5,-5.5,2.27),(0,-2.12,1.385),3.02)
camera('Stores',(4.205,-.475,.7815),(2.61,.14,1.343),1.52)
camera('Rack',(3.1,-.97,.93),(1.56,.14,1.32),1.94)
camera('Gear',(7,-3,1.56),(0,-.54,.99),4.96)
camera('Trailing',(4,9,5),(4.31,.25,1.54),4.74)
camera('Empennage',(3,8,3.57),(0,2.24,1.768),3.87)
for frame,name in [(1,'Run up'),(37,'Retract'),(90,'Roll'),(116,'Pitch'),(138,'Yaw'),(161,'Extend'),(217,'Park')]:
    scene.timeline_markers.new(name,frame=frame)
scene.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=8
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'drone_gt.blend'),compress=True)
