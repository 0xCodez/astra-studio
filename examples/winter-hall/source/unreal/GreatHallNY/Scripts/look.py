"""Editable UE materials. Each family has a graph, each finish is an instance."""
from hall_io import *

MATS = HALL + '/Finishes'
CLOCK = 'MPC_Winter'
LUMINOUS = {'WINDOW','FLAME','LIGHT','LANTERN'}
GROUPS = sorted(set(d['group'] for d in SCENE['surfaces'].values()))
OUTPUTS = {'GlowOut':3, 'NormalOut':3, 'RoughOut':1, 'MetalOut':1, 'ShadeOut':1, 'MaskOut':1}
M = ue.MaterialProperty
KIND = {1:ue.CustomMaterialOutputType.CMOT_FLOAT1, 3:ue.CustomMaterialOutputType.CMOT_FLOAT3}
def clock():
    coll = create(MATS, CLOCK, ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew)
    if not coll.get_editor_property('scalar_parameters'):
        seconds = props(ue.CollectionScalarParameter(), parameter_name='Seconds', default_value=0.)
        props(coll, scalar_parameters=[seconds])
        save(coll)
    return coll

def source(name):
    with open(os.path.join(PROJECT,'Scripts','Shaders',name+'.ush')) as stream:
        return stream.read()+'\n'

def header(group):
    lines = ['#define HALL_'+group+' 1']
    for name, colour in SCENE['palette'].items():
        lines.append('const float3 '+name+'=float3('+','.join('%.8f'%v for v in colour)+');')
    return '\n'.join(lines)+'\n'+source('Cycle')

class Graph:
    def __init__(self, material):
        self.material = material
        self.row = 0
        EDIT.delete_all_material_expressions(material)
    def expr(self,cls,**values):
        node = EDIT.create_material_expression(self.material,cls,-1230,self.row*156-560)
        self.row+=1
        return props(node,**values)
    def uv(self,idx):
        return self.expr(ue.MaterialExpressionTextureCoordinate,coordinate_index=idx)
    def scalar(self,name,value):
        return self.expr(ue.MaterialExpressionScalarParameter,parameter_name=name,default_value=value)
    def custom(self,label,code,inputs,outputs=None,y=0):
        node = EDIT.create_material_expression(self.material,ue.MaterialExpressionCustom,-540,y)
        pins = [props(ue.CustomInput(),input_name=name) for name in inputs]
        extras = [props(ue.CustomOutput(),output_name=name,output_type=KIND[dim]) for name,dim in (outputs or {}).items()]
        props(node,code=code,description=label,output_type=KIND[3],inputs=pins,additional_outputs=extras)
        for name,src in inputs.items():
            if not EDIT.connect_material_expressions(src,'',node,name):
                raise RuntimeError('Missing '+label+' input '+name)
        return node
    def output(self,node,prop,pin=''):
        if not EDIT.connect_material_property(node,pin,prop):
            raise RuntimeError('Cannot wire '+str(prop)+' to '+pin)

def family(group,coll,texture):
    material = create(MATS,'M_'+group,ue.Material,ue.MaterialFactoryNew)
    air = group in SCENE['particles']
    fire = group=='fireVolume'
    glowing = group in LUMINOUS
    lit = not (air or fire or glowing)
    blend = ue.BlendMode.BLEND_OPAQUE
    if group=='NEEDLES':
        blend=ue.BlendMode.BLEND_MASKED
    if air:
        blend=ue.BlendMode.BLEND_ADDITIVE
    if fire:
        blend=ue.BlendMode.BLEND_ALPHA_COMPOSITE
    shade=ue.MaterialShadingModel.MSM_DEFAULT_LIT if lit else ue.MaterialShadingModel.MSM_UNLIT
    props(material,blend_mode=blend,shading_model=shade,two_sided=not fire,tangent_space_normal=False)
    if air or fire:
        optional(material,translucency_pass=ue.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    g=Graph(material)
    world=g.expr(ue.MaterialExpressionWorldPosition,world_position_shader_offset=ue.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    seconds=g.expr(ue.MaterialExpressionCollectionParameter,collection=coll,parameter_name='Seconds')
    inputs=dict(WorldCM=world, EyeCM=g.expr(ue.MaterialExpressionCameraPositionWS),
                Seconds=seconds,Pattern=g.uv(0),ObjectXY=g.uv(2),ObjectZSeed=g.uv(3),WearRG=g.uv(4),WearExtra=g.uv(5))
    prefix=header(group)
    if air:
        inputs['HomeZ']=g.uv(6)
        shader=source('Air')
        g.output(g.custom('Trajectory '+group,'#define VERTEX_OFFSET 1\n'+prefix+shader,inputs,y=500),M.MP_WORLD_POSITION_OFFSET)
        g.output(g.custom('Radiance '+group,prefix+shader,inputs,y=-260),M.MP_EMISSIVE_COLOR)
        g.output(g.expr(ue.MaterialExpressionConstant,r=1.),M.MP_OPACITY)
    else:
        inputs['Weather']=g.expr(ue.MaterialExpressionTextureObject,texture=texture,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
        if fire:
            node=g.custom('Advected fire',prefix+source('Fire'),inputs,{'DensityOut':1})
            g.output(node,M.MP_EMISSIVE_COLOR)
            g.output(node,M.MP_OPACITY,'DensityOut')
        else:
            inputs['Pigment']=g.expr(ue.MaterialExpressionVectorParameter,parameter_name='Pigment',
                                     default_value=ue.LinearColor(.35,.24,.17,1.))
            if glowing:
                inputs['Power']=g.scalar('Power',1.0)
                g.output(g.custom('Practical '+group,prefix+source('Common')+source('Luminous'),inputs),M.MP_EMISSIVE_COLOR)
            else:
                inputs['Rough']=g.scalar('Rough',.63)
                inputs['Conductivity']=g.scalar('Conductivity',.0)
                if group=='LACQUER':
                    inputs['RoomMap']=g.expr(ue.MaterialExpressionTextureObject,texture=reflection_target(),
                                              sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
                node=g.custom('Surface '+group,prefix+source('Common')+source('Solid'),inputs,OUTPUTS)
                g.output(node,M.MP_BASE_COLOR)
                for pin,prop in [('GlowOut',M.MP_EMISSIVE_COLOR),('NormalOut',M.MP_NORMAL),('RoughOut',M.MP_ROUGHNESS),
                                 ('MetalOut',M.MP_METALLIC),('ShadeOut',M.MP_AMBIENT_OCCLUSION)]:
                    g.output(node,prop,pin)
                if group=='NEEDLES':
                    g.output(node,M.MP_OPACITY_MASK,'MaskOut')
            if group in ('FLAME','CLOTH'):
                move={name:inputs[name] for name in ('WorldCM','Seconds','ObjectXY','ObjectZSeed')}
                code="""float phase=dot(WorldCM*.01,float3(7.87,4.32,1.96));
float motion=sin(phase+Seconds*12.1)+.46*cos(phase*.73+Seconds*24.2);
float bend=pow(max(ObjectZSeed.x/.038,0.),1.97);
return float3(.5*motion,.3*cos(phase+Seconds*7.1),.31*motion)*bend;""" if group=='FLAME' else """
float fall=smoothstep(.58,3.85,-ObjectZSeed.x)*step(627.,abs(WorldCM.y));
return float3(0.,2.1*fall*sin(ObjectXY.x*7.6+ObjectZSeed.x*2.56+Seconds*2.31),0.);"""
                g.output(g.custom('Draught',code,move,y=860),M.MP_WORLD_POSITION_OFFSET)
    EDIT.recompile_material(material)
    save(material)
    log('material',group)
    return material

def reflection_target():
    rt=create(HALL+'/Maps','RT_Mercury',ue.TextureRenderTargetCube,ue.TextureRenderTargetCubeFactoryNew)
    optional(rt,size_x=512)
    save(rt)
    return rt

def build_finishes():
    coll=clock()
    texture=load(read(INDEX)['noise'])
    chosen=os.environ.get('HALL_GROUPS','').split(',')
    for group in GROUPS+['fireVolume']+list(SCENE['particles']):
        if chosen[0] and group not in chosen: continue
        parent=family(group,coll,texture)
        for name, desc in SCENE['surfaces'].items():
            if desc['group']!=group: continue
            mi=create(MATS,'MI_'+name,ue.MaterialInstanceConstant,ue.MaterialInstanceConstantFactoryNew)
            EDIT.set_material_instance_parent(mi,parent)
            EDIT.set_material_instance_vector_parameter_value(mi,'Pigment',ue.LinearColor(*desc['pigment'],1.))
            if group in LUMINOUS:
                EDIT.set_material_instance_scalar_parameter_value(mi,'Power',desc['glow'])
            else:
                EDIT.set_material_instance_scalar_parameter_value(mi,'Conductivity',desc['metal'])
                EDIT.set_material_instance_scalar_parameter_value(mi,'Rough',desc['rough'])
            EDIT.update_material_instance(mi)
            save(mi)
    log('Materials complete')
def finishes():
    names={entry['material'] for entry in SCENE['meshes']}
    return {name:load(MATS+('/MI_' if name in SCENE['surfaces'] else '/M_')+name) for name in names}
