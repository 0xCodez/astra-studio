"""World-space lighting for the winter hall, exposed at manual EV 0."""
import math
from hall_io import *
from look import finishes, reflection_target

LEVEL = HALL + '/L_Solstice'
WARM,MOON,IVORY,FIRE = [SCENE['palette'][name] for name in ('warm','cold','glint','fireTone')]
def blend(a,b,fraction):
    return tuple(x+(y-x)*fraction for x,y in zip(a,b))
def color(rgb):
    def convert(value):
        return round(255*(value*12.92 if value<.0031308 else 1.055*value**(1/2.4)-.055))
    return ue.Color(r=convert(rgb[0]),g=convert(rgb[1]),b=convert(rgb[2]),a=255)
def rotation(pitch=0.,yaw=0.):
    return ue.Rotator(roll=0.,pitch=pitch,yaw=yaw)
def spawn(kind,label,folder,pos,rot=None):
    actor=ACTORS.spawn_actor_from_class(kind,ue.Vector(*pos),rot or rotation())
    if not actor: raise RuntimeError('Spawn failed '+label)
    actor.set_actor_label(label)
    actor.set_folder_path('Solstice/'+folder)
    return actor

def architecture():
    assets=read(INDEX)
    materials=finishes()
    count=0
    for batch in SCENE['meshes']:
        name,key=batch['name'],batch['material']
        mesh=load(assets[name])
        fx=key in SCENE['particles'] or key=='fireVolume'
        folder='Elements/'+key if not fx else 'Atmosphere/Effects'
        for index,row in enumerate(batch['actors']):
            label=name[3:]+'_%03d'%index
            actor=spawn(ue.StaticMeshActor,label,folder,row['pos'],ue.Quat(*row['rotation']).rotator())
            actor.set_actor_scale3d(ue.Vector(*row['scale']))
            component=actor.static_mesh_component
            component.set_static_mesh(mesh)
            component.set_material(0,materials[key])
            component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
            component.set_cast_shadow(not fx and key not in ['flame','lights','ember','glass','amber','wax'])
            if fx:
                # The two rising trails and crown travel beyond the resting bounds.
                props(component,bounds_scale=65. if key in ('TRAIL','CROWN','STAR') else 4.)
                optional(component,translucency_sort_priority=1 if key=='fireVolume' else 3)
            count+=1
    log('Static mesh actors',count)

def light(name,pos,cd,reach,tint,source=.08,haze=.15,shadows=False,aim=None,cone=50.):
    # Source and falloff in metres, luminous intensity in candelas.
    spot=aim is not None
    rot=rotation(*aim) if spot else rotation()
    actor=spawn(ue.SpotLight if spot else ue.PointLight,name,'Practical lights/'+name.split('_')[0],
                [x*100. for x in pos],rot)
    comp=actor.get_component_by_class(ue.SpotLightComponent if spot else ue.PointLightComponent)
    comp.set_mobility(ue.ComponentMobility.MOVABLE)
    props(comp,intensity_units=ue.LightUnits.CANDELAS,intensity=cd,light_color=color(tint),
          attenuation_radius=reach*100.,volumetric_scattering_intensity=haze,
          source_radius=source*100.,cast_shadows=shadows)
    if spot:
        props(comp,outer_cone_angle=cone,inner_cone_angle=cone*.52)
    if shadows:
        optional(comp,shadow_bias=.32,shadow_resolution_scale=1.0,cast_volumetric_shadow=True)
    return actor

def practicals():
    amber=blend(WARM,IVORY,.13)
    for idx,fire in enumerate(SCENE['fires']):
        x,y,z=fire['origin']
        cd,reach,radius=(25.,5.6,.52) if idx==12 else ((3.,3.3,.18) if idx==11 else (10.5,4.9,.28))
        light('Fire_%02d'%idx,(x,y*.985,z-.06),cd,reach,blend(WARM,FIRE,.41),radius,1.0)
    for i in range(1,8):
        x=i*5.25
        for sign in [-1,1]:
            name='%d_%s'%(i,'east' if sign>0 else 'west')
            light('Lantern_'+name,(x,sign*4.15,8.64),8.6,4.7,amber,.25,.46)
            light('CarvedOak_'+name,(x+.77,sign*4.73,6.62),6.1,3.9,amber,.22,.26,
                  aim=(43.,sign*121.),cone=55.)
        light('Ceiling_%d'%i,(x,.25,6.21),17.2,8.4,amber,.86,.06)
        light('Feast_%d'%i,(x+.37,-.14,5.24),28.,7.95,blend(WARM,IVORY,.28),.68,.18,
              shadows=i in (2,3,5),aim=(-85.,4.),cone=63.)
    for y in [-4.5,-1.5,1.5,4.5]:
        for i in range(10):
            x=6.78+2.73*i
            light('Candle_%d_%02d'%(int(2*y),i),(x,y,1.36),1.42,2.57,amber,.098,.05)
    for sign in [-1,1]:
        light('Mantel_'+str(sign),(24.+sign*1.32,5.67,2.59),3.62,2.98,amber,.118,.41)
        light('Tree_'+str(sign),(35.33,sign*1.41,3.75),12.6,6.7,amber,.49,.46)
        light('TreeCanopy_'+str(sign),(36.12,sign*.65,6.55),6.35,4.36,WARM,.23,.39)
    for i,(x,y) in enumerate([(9,-5.78),(14,5.78),(30,5.78),(30,-5.78)]):
        light('Fir_%d'%i,(x-.25,y*.84,2.64),1.86,3.52,amber,.17,.11)
    light('Mercury_left',(13.79,5.24,2.535),.042,.84,amber,.034,.0)
    light('Mercury_right',(14.15,5.29,2.49),.019,.73,amber,.030,.0)
    # Window-facing blue shafts crossing the warm pools under the trusses.
    for i,(x,y) in enumerate([(7.875,6.32),(7.875,-6.32),(23.625,-6.32),(28.875,-6.32),(39.375,6.3),(39.375,-6.3)]):
        light('Moon_%d'%i,(x,y,7.24),48.,12.8,MOON,.43,2.56,shadows=i in (0,3),
              aim=(-33.,-118. if y>0. else 118.),cone=36.)
    light('Moon_rose',(41.14,-.21,9.74),338.,23.,MOON,.75,3.2,shadows=True,aim=(-30.,178.),cone=33.)
    light('Moon_fill',(39.6,.3,5.2),29.,12.,MOON,.4,.53)
    light('Bells_side',(14.48,5.81,2.9),.46,1.8,amber,.072,.0)
    light('Bells_fill',(15.06,5.69,2.89),.25,1.9,blend(IVORY,MOON,.55),.09,.0)
    light('Crest_relief',(23.3,4.84,3.67),2.23,2.83,amber,.24,.18,shadows=True,aim=(-22.,58.),cone=47.)

def silver_probe():
    # Keep a single native cube capture just off the mercury glass, looking
    # into the real room. It captures on registration and stays fixed.
    rig=spawn(ue.SceneCaptureCube,'Ornament reflections','Atmosphere',(1395.2,521.8,234.7))
    component=rig.get_component_by_class(ue.SceneCaptureComponentCube)
    props(component,texture_target=reflection_target(),capture_every_frame=False,capture_on_movement=True)
    optional(component,hidden_actors=[a for a in ACTORS.get_all_level_actors() if
        'lacquer' in a.get_actor_label() or a.get_actor_label().startswith('FX_')])
    log('SceneCaptureCube registered')
def air_and_film():
    fog=spawn(ue.ExponentialHeightFog,'Candle smoke','Atmosphere',(0,0,548))
    grey=178
    props(fog.get_component_by_class(ue.ExponentialHeightFogComponent),fog_density=.032,fog_height_falloff=.106,
          fog_inscattering_luminance=ue.LinearColor(*[c*.32 for c in MOON],1.),
          enable_volumetric_fog=True,volumetric_fog_scattering_distribution=.35,
          volumetric_fog_extinction_scale=1.72,volumetric_fog_distance=5200.,
          volumetric_fog_albedo=ue.Color(r=grey,g=grey,b=grey,a=255))
    grade=spawn(ue.PostProcessVolume,'Fixed exposure','Atmosphere',(0,0,0))
    props(grade,unbound=True)
    post=grade.get_editor_property('settings')
    settings={'auto_exposure_method':ue.AutoExposureMethod.AEM_MANUAL,
              'auto_exposure_apply_physical_camera_exposure':False,'auto_exposure_bias':.0,
              'bloom_intensity':.62,'bloom_threshold':.39,'vignette_intensity':.275,'scene_fringe_intensity':0.,
              'color_saturation':ue.Vector4(1.,1.,1.,.87),'color_contrast':ue.Vector4(1.,1.,1.,.958),
              'film_toe':.43,'ambient_occlusion_intensity':1.04,'ambient_occlusion_radius':58.,
              'motion_blur_amount':.45,'motion_blur_max':2.4,
              'lens_flare_intensity':0.,'film_grain_intensity':.075,
              'screen_space_reflection_intensity':44.,'screen_space_reflection_quality':75.}
    for key,value in settings.items():
        optional(post,**{'override_'+key:True,key:value})
    props(grade,settings=post)

def build_level():
    if LIB.does_asset_exist(LEVEL):
        LEVELS.load_level(LEVEL)
        existing=[a for a in ACTORS.get_all_level_actors() if str(a.get_folder_path()).startswith('Solstice/')]
        if existing: ACTORS.destroy_actors(existing)
    else:
        LEVELS.new_level(LEVEL,False)
    architecture()
    practicals()
    air_and_film()
    silver_probe()
    if not LEVELS.save_current_level(): raise RuntimeError('Level not saved')
    log('Level saved',LEVEL,len(ACTORS.get_all_level_actors()))
