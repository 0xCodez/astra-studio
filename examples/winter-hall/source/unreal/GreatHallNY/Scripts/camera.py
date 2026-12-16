"""One continuous take, a short look test and native Movie Render Queue presets."""
from hall_io import *
from look import clock
from lighting import LEVEL, rotation

PATH = read(os.path.join(ROOT,'assets','great-hall-ny','camera_path_smooth.json'))
FPS = PATH['fps']
TAKE = PATH['frames']
TIMES = [0., 2., 3.3, 5.5, 7.5, 8., 8.55, 9.1, 9.5, 10., 11.4, 12.8, 14.6, 16.4, 18., 19.65,
         21., 22.6, 23.65, 24.5, 25.65, 26.8, 27.8, 28.125, 29.4, 31.5, 33.16, 34.2, (len(TAKE)-1)/FPS]
DISPLAY = ue.MovieSceneTimeUnit.DISPLAY_RATE
LINEAR = ue.MovieSceneKeyInterpolation.LINEAR
PREFIX = os.environ.get('HALL_VERSION','')
SAMPLES = int(os.environ.get('HALL_SAMPLES','6'))
STAMPS = [round(time_s*FPS) for time_s in TIMES]
def add_number(channel,frame,value):
    channel.add_key(ue.FrameNumber(frame),float(value),0.,DISPLAY,LINEAR)

def section(track,count):
    obj=track.add_section()
    obj.set_range_seconds(-1.0,count/FPS+1.0)
    return obj

def prop(binding,name,path,count):
    track=binding.add_track(ue.MovieSceneFloatTrack)
    track.set_property_name_and_path(name,path)
    return section(track,count).get_all_channels()[0]

def make_sequence(name,frames,review=False):
    seq=create(HALL,name+PREFIX,ue.LevelSequence,ue.LevelSequenceFactoryNew)
    if seq.get_bindings() or seq.get_tracks():
        log('Using saved sequence',name+PREFIX)
        return
    count=len(frames)
    seq.set_display_rate(ue.FrameRate(FPS,1))
    seq.set_playback_start(0)
    seq.set_playback_end(count)
    first=TAKE[frames[0]]
    actor=ACTORS.spawn_actor_from_class(ue.CineCameraActor,ue.Vector(*[v*100 for v in first['position']]),
                                       rotation(first['pitch'],first['yaw']))
    actor.set_actor_label('Solstice dolly')
    camera=actor.get_cine_camera_component()
    film=camera.get_editor_property('filmback')
    width=PATH['sensor_width_mm']
    props(film,sensor_width=width,sensor_height=width/PATH['aspect'])
    focus=camera.get_editor_property('focus_settings')
    props(focus,focus_method=ue.CameraFocusMethod.MANUAL, manual_focus_distance=first['focus_distance_m']*100.,
          smooth_focus_changes=False)
    lens=camera.get_editor_property('lens_settings')
    props(lens,min_focal_length=8.,max_focal_length=60.,min_f_stop=1.8,max_f_stop=16.)
    props(camera,filmback=film,lens_settings=lens,focus_settings=focus,current_aperture=first['aperture'],
          current_focal_length=first['focal_length_mm'],constrain_aspect_ratio=True)
    settings=camera.get_editor_property('post_process_settings')
    props(settings,override_motion_blur_amount=True,motion_blur_amount=0. if review else .45,
          override_motion_blur_max=True,motion_blur_max=2.4)
    props(camera,post_process_settings=settings)
    binding=seq.add_spawnable_from_instance(actor)
    binding.set_display_name('Winter flight')
    lens_binding=seq.add_possessable(camera)
    lens_binding.set_parent(binding)
    ACTORS.destroy_actor(actor)
    transform=section(binding.add_track(ue.MovieScene3DTransformTrack),count).get_all_channels()
    focal=prop(lens_binding,'CurrentFocalLength','CurrentFocalLength',count)
    distance=prop(lens_binding,'ManualFocusDistance','FocusSettings.ManualFocusDistance',count)
    aperture=prop(lens_binding,'CurrentAperture','CurrentAperture',count)
    weather=seq.add_track(ue.MovieSceneMaterialParameterCollectionTrack)
    props(weather,mpc=clock())
    weather_section=section(weather,count)
    resolution=seq.get_tick_resolution()
    ticks=resolution.numerator/resolution.denominator/FPS
    log('Sequencer',name,'samples',count,'ticks per frame',ticks,'at',FPS)
    for frame in range(-1,count+1):
        i=frames[max(0,min(count-1,frame))]
        row=TAKE[i]
        position=[v*100 for v in row['position']]
        for channel,value in zip(transform,position+[0.,row['pitch'],row['yaw']]):
            add_number(channel,frame,value)
        add_number(focal,frame,row['focal_length_mm'])
        add_number(distance,frame,row['focus_distance_m']*100.)
        add_number(aperture,frame,row['aperture'])
        if review or frame in (-1,0,count-1,count):
            weather_section.add_scalar_parameter_key('Seconds',ue.FrameNumber(round(ticks*frame)),i/FPS,LINEAR)
    for channel in transform[6:9]:
        add_number(channel,0,1.)
    cut=seq.add_track(ue.MovieSceneCameraCutTrack).add_section()
    cut.set_range_seconds(0.,count/FPS)
    cut.set_camera_binding_id(seq.get_binding_id(binding))
    save(seq)
    log('Saved sequence',name+PREFIX)

def preset(name,subdir,width,height,spatial,temporal,warmup,frame_range=None,review=False):
    config=create(HALL,name+PREFIX,ue.MoviePipelinePrimaryConfig,ue.MoviePipelinePrimaryConfigFactory)
    add=config.find_or_add_setting_by_class
    output=add(ue.MoviePipelineOutputSetting)
    folder=os.path.join(OUTPUT,subdir+PREFIX)
    os.makedirs(folder,exist_ok=True)
    props(output,output_directory=ue.DirectoryPath(folder),file_name_format='hall.{frame_number}',
          output_resolution=ue.IntPoint(width,height),zero_pad_frame_numbers=4,override_existing_output=True)
    if frame_range:
        props(output,use_custom_playback_range=True,custom_start_frame=frame_range[0],custom_end_frame=frame_range[1])
    add(ue.MoviePipelineDeferredPassBase)
    add(ue.MoviePipelineImageSequenceOutput_PNG)
    add(ue.MoviePipelineGameOverrideSetting)
    aa=add(ue.MoviePipelineAntiAliasingSetting)
    props(aa,spatial_sample_count=spatial,temporal_sample_count=temporal,override_anti_aliasing=True,
          anti_aliasing_method=ue.AntiAliasingMethod.AAM_NONE,engine_warm_up_count=warmup,render_warm_up_frames=True)
    cvars=add(ue.MoviePipelineConsoleVariableSetting)
    overrides={'r.EyeAdaptation.PreExposureOverride':1, 'r.MotionBlurQuality':0 if review else 4,
               'r.DepthOfFieldQuality':2,'r.SceneColorFringeQuality':0,'r.Tonemapper.Sharpen':.29,
               'r.VolumetricFog.GridPixelSize':6,'r.VolumetricFog.GridSizeZ':112,
               'r.VolumetricFog.TemporalReprojection':0 if review else 1,
               'r.Shadow.MaxResolution':1536,'r.Shadow.MaxCSMResolution':1536,'r.Shadow.RadiusThreshold':.012,
               'r.ScreenPercentage':100,'r.SSR.Quality':2,'r.SSR.Temporal':0,
               'r.SSS.Quality':0,'r.BloomQuality':5,'r.AmbientOcclusionLevels':2}
    for key,value in overrides.items(): cvars.add_or_update_console_variable(key,float(value))
    save(config)
    log('Saved preset',name+PREFIX,folder)

def build_sequences():
    LEVELS.load_level(LEVEL)
    make_sequence('LS_Flight',list(range(len(TAKE))))
    make_sequence('LS_Study',STAMPS,True)
    write(os.path.join(OUTPUT,'qa','study'+PREFIX+'.json'),STAMPS)
    preset('MRQ_Study','qa/study',1280,720,4,1,7,review=True)
    preset('MRQ_Turn','qa/turn',1920,1080,1,SAMPLES,12,(350,425))
    preset('MRQ_Sweep','qa/sweep',1920,1080,1,SAMPLES,12,(1110,1194))
    preset('MRQ_Flight','frames',1920,1080,1,SAMPLES,18)
