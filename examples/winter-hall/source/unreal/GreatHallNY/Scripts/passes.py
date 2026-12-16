"""Three matching UE passes. Separate packages keep L_Solstice unchanged."""
import os
import sys
import traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hall_io import *
import lighting
import camera
from look import Graph, M, MATS

# Four two-second cuts in the inspection reel. The master itself is one take.
FIRST = (0, 336, 978, 1308)
VIEW_STEP = 2
COUNT = camera.FPS
SKIP_FOR_GEOMETRY = set(SCENE['particles']) | {'fireVolume'}
def finish(label, emissive, power, wire=False, occluder=False):
    mat = create(MATS,'M_Inspect'+label,ue.Material,ue.MaterialFactoryNew)
    shading = ue.MaterialShadingModel.MSM_UNLIT if emissive else ue.MaterialShadingModel.MSM_DEFAULT_LIT
    props(mat, shading_model=shading, blend_mode=ue.BlendMode.BLEND_OPAQUE, two_sided=True, wireframe=wire)
    graph = Graph(mat)
    tint = graph.expr(ue.MaterialExpressionConstant3Vector,constant=ue.LinearColor(power,power,power,1.))
    graph.output(tint,M.MP_EMISSIVE_COLOR if emissive else M.MP_BASE_COLOR)
    if not emissive:
        graph.output(graph.expr(ue.MaterialExpressionConstant,r=.88),M.MP_ROUGHNESS)
    if occluder:
        # A slightly recessed solid surface hides the edges on the opposite side.
        graph.output(graph.expr(ue.MaterialExpressionConstant,r=.32),M.MP_PIXEL_DEPTH_OFFSET)
    EDIT.recompile_material(mat)
    save(mat)
    return mat

def geometry(materials):
    index = read(INDEX)
    count = 0
    for batch in SCENE['meshes']:
        key = batch['material']
        if key in SKIP_FOR_GEOMETRY:
            continue
        name = batch['name']
        mesh = load(index[name])
        for instance,row in enumerate(batch['actors']):
            for layer,mat in enumerate(materials):
                label = '%s_%03d_%d' % (name[3:],instance,layer)
                actor = lighting.spawn(ue.StaticMeshActor,label,'Inspection/'+key,row['pos'],ue.Quat(*row['rotation']).rotator())
                actor.set_actor_scale3d(ue.Vector(*row['scale']))
                component = actor.static_mesh_component
                component.set_static_mesh(mesh)
                component.set_material(0,mat)
                component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
                component.set_cast_shadow(len(materials)==1 and key not in ['flame','lights','ember','glass','amber','wax'])
                count += 1
    log('Geometry actors', count)

def make_level(kind, mats):
    level=HALL+'/L_'+kind+camera.PREFIX
    if LIB.does_asset_exist(level):
        LEVELS.load_level(level)
        old = [actor for actor in ACTORS.get_all_level_actors() if str(actor.get_folder_path()).startswith('Solstice/')]
        if old: ACTORS.destroy_actors(old)
    else:
        LEVELS.new_level(level,False)
    geometry(mats)
    if kind=='Clay':
        lighting.practicals()
    grade=lighting.spawn(ue.PostProcessVolume,'Geometry exposure','Inspection',(0,0,0))
    props(grade,unbound=True)
    post=grade.get_editor_property('settings')
    for key,value in dict(auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,
       auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=1.05 if kind=='Clay' else 0.,
       vignette_intensity=.12 if kind=='Clay' else 0., bloom_intensity=0.,ambient_occlusion_intensity=1.2,
       color_saturation=ue.Vector4(1.,1.,1.,.12),lens_flare_intensity=0.,motion_blur_amount=0.).items():
        props(post,**{'override_'+key:True,key:value})
    props(grade,settings=post)
    if not LEVELS.save_current_level(): raise RuntimeError('Could not save inspection level')
    camera.preset('MRQ_'+kind,'inspection/'+kind.lower(),1280,720,3,1,8,review=True)
    log('Saved level',level)

try:
    LEVELS.load_level(lighting.LEVEL)
    frames=[base+index*VIEW_STEP for base in FIRST for index in range(COUNT)]
    camera.make_sequence('LS_Inspect',frames,True)
    write(os.path.join(OUTPUT,'qa','inspect'+camera.PREFIX+'.json'),frames)
    make_level('Clay',[finish('Clay',False,.59)])
    make_level('Wire',[finish('Hidden',True,0.,occluder=True),finish('Edges',True,2.,wire=True)])
    log('Breakdown ready',len(frames))
except Exception:
    log(traceback.format_exc())
    raise
