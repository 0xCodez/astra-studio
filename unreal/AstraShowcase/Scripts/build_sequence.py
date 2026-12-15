"""Build /Game/Astra/SEQ_NeonRun (8 s @ 30 fps) and the MRQ preset /Game/Astra/MRQ_NeonRun.

The runner (Quinn mannequin, template jog) moves along +X at exactly the jog's
root-motion speed so the feet stay planted. A CineCamera tracks it: low behind ->
side -> 3/4 front -> lets the runner pass and ends wide on the portal.
Camera path, aim, lens and focus are computed here and keyed every frame, so
the shot is fully deterministic and focus always sits on the runner's chest.

Run after build_level.py:
  UnrealEditor-Cmd <uproject> -run=pythonscript -script=<abs path> -AllowCommandletRendering -unattended
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import unreal  # noqa: E402

from astra_ue import REPO_DIR, ensure_directory, log, set_props, token_color  # noqa: E402

ASTRA_DIR = "/Game/Astra"
LEVEL_PATH = ASTRA_DIR + "/L_NeonRun"
SEQUENCE_NAME = "SEQ_NeonRun"
CONFIG_NAME = "MRQ_NeonRun"
RUNNER_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"
RUN_ANIM = "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd"

FPS = 30
DURATION_S = 8.0
FRAME_COUNT = int(FPS * DURATION_S)
OUTPUT_RESOLUTION = (1920, 1080)
OUTPUT_DIR = os.path.join(REPO_DIR, "renders", "unreal-showcase", "neon-run", "frames")

# Root motion of MF_Unarmed_Jog_Fwd: 1060.6 cm over 1.7667 s (measured with
# AnimationLibrary.get_bone_pose_for_time on the root bone). The asset forces
# root lock, so the actor must supply this translation itself.
RUN_SPEED_CM_S = 600.3
RUNNER_START_X = 0.0
MESH_FORWARD_YAW = -90.0   # mannequin faces +Y in mesh space; -90 yaw faces +X
CHEST_HEIGHT = 128.0       # focus / aim target above the feet

# Camera beats: (time s, camera position cm (x, y, z), aim offset from runner chest (x, y, z), focal mm)
# Positions are absolute so the camera can decelerate and let the runner pass.
CAMERA_BEATS = (
    (0.0, (-420.0, -60.0, 50.0), (170.0, 0.0, -10.0), 24.0),    # low, right behind
    (1.5, (420.0, -210.0, 70.0), (100.0, 0.0, -5.0), 24.0),     # still behind, starting to swing
    (3.0, (1760.0, -420.0, 105.0), (0.0, 0.0, -10.0), 24.0),    # pure side, full body
    (4.5, (3060.0, -400.0, 135.0), (0.0, 0.0, -10.0), 27.0),    # 3/4 front
    (6.0, (3480.0, -380.0, 210.0), (80.0, 0.0, 10.0), 26.0),    # runner passes the camera
    (8.0, (3900.0, -190.0, 250.0), (300.0, 0.0, 90.0), 19.0),   # lens opens wide: runner + whole portal
)
APERTURE_F = 2.0           # shallow depth of field
SENSOR_MM = (23.76, 13.365)  # 16:9 digital film back
MOTION_BLUR_AMOUNT = 0.6
MOTION_BLUR_MAX_PERCENT = 4.0

# Small key light riding with the runner so the face/torso always read.
KEY_LIGHT_OFFSET = (140.0, -170.0, 230.0)
KEY_LIGHT_CANDELA = 14.0
KEY_LIGHT_RADIUS = 650.0

ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
DISPLAY_RATE = unreal.MovieSceneTimeUnit.DISPLAY_RATE
KEY_AUTO = unreal.MovieSceneKeyInterpolation.AUTO
KEY_LINEAR = unreal.MovieSceneKeyInterpolation.LINEAR


# =============================================================================
# Path maths
# =============================================================================
def runner_x(time_s):
    return RUNNER_START_X + RUN_SPEED_CM_S * time_s


def catmull_rom(p0, p1, p2, p3, u):
    """Uniform Catmull-Rom between p1 and p2, u in [0, 1]."""
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * u + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
                  + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3)


def sample_beats(time_s, field):
    """Smoothly interpolate a beat field (1 = position, 2 = aim offset, 3 = focal) at time_s."""
    beats = CAMERA_BEATS
    times = [beat[0] for beat in beats]
    segment = max(i for i in range(len(beats) - 1) if times[i] <= time_s) if time_s < times[-1] else len(beats) - 2
    u = (time_s - times[segment]) / (times[segment + 1] - times[segment])
    indices = [max(segment - 1, 0), segment, segment + 1, min(segment + 2, len(beats) - 1)]
    values = [beats[i][field] for i in indices]
    if isinstance(values[0], tuple):
        return tuple(catmull_rom(*(v[axis] for v in values), u) for axis in range(3))
    return catmull_rom(*values, u)


def look_at_rotation(eye, target):
    dx, dy, dz = (target[i] - eye[i] for i in range(3))
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return pitch, yaw


# =============================================================================
# Sequencer helpers
# =============================================================================
TRANSFORM_CHANNEL_ORDER = ("Location.X", "Location.Y", "Location.Z", "Rotation.X", "Rotation.Y", "Rotation.Z",
                           "Scale.X", "Scale.Y", "Scale.Z")


def channels_by_name(section):
    """3D transform section channels keyed as Location.X ... Scale.Z.
    Scripting channel names vary between versions, so map by the fixed channel order."""
    channels = section.get_all_channels()
    log("transform channels:", [channel.get_name() for channel in channels])
    return dict(zip(TRANSFORM_CHANNEL_ORDER, channels))


def add_transform_track(binding):
    track = binding.add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range_seconds(0.0, DURATION_S)
    return channels_by_name(section)


def key(channel, frame, value, interpolation=KEY_AUTO):
    channel.add_key(unreal.FrameNumber(frame), value, 0.0, DISPLAY_RATE, interpolation)


def float_property_track(binding, name, path):
    track = binding.add_track(unreal.MovieSceneFloatTrack)
    track.set_property_name_and_path(name, path)
    section = track.add_section()
    section.set_range_seconds(0.0, DURATION_S)
    return section.get_all_channels()[0]


def recreate_sequence():
    full = ASTRA_DIR + "/" + SEQUENCE_NAME
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        unreal.EditorAssetLibrary.delete_asset(full)
    sequence = ASSET_TOOLS.create_asset(SEQUENCE_NAME, ASTRA_DIR, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    sequence.set_display_rate(unreal.FrameRate(FPS, 1))
    sequence.set_playback_start(0)
    sequence.set_playback_end(FRAME_COUNT)
    return sequence


# =============================================================================
# Bindings
# =============================================================================
def add_runner(sequence):
    mesh = unreal.load_asset(RUNNER_MESH)
    anim = unreal.load_asset(RUN_ANIM)
    actor = ACTORS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(RUNNER_START_X, 0, 0),
                                          unreal.Rotator(roll=0.0, pitch=0.0, yaw=MESH_FORWARD_YAW))
    actor.get_component_by_class(unreal.SkeletalMeshComponent).set_skeletal_mesh_asset(mesh)
    actor.set_actor_label("Runner")
    binding = sequence.add_spawnable_from_instance(actor)
    ACTORS.destroy_actor(actor)
    binding.set_display_name("Runner")

    anim_track = binding.add_track(unreal.MovieSceneSkeletalAnimationTrack)
    anim_section = anim_track.add_section()
    anim_section.set_range_seconds(0.0, DURATION_S)   # longer than the clip -> it loops
    params = anim_section.get_editor_property("params")
    params.set_editor_property("animation", anim)
    anim_section.set_editor_property("params", params)

    channels = add_transform_track(binding)
    # Constant speed: two linear keys keep the feet locked to the floor.
    key(channels["Location.X"], 0, runner_x(0.0), KEY_LINEAR)
    key(channels["Location.X"], FRAME_COUNT, runner_x(DURATION_S), KEY_LINEAR)
    key(channels["Location.Y"], 0, 0.0)
    key(channels["Location.Z"], 0, 0.0)
    key(channels["Rotation.Z"], 0, MESH_FORWARD_YAW)
    log("runner: x %.0f -> %.0f cm" % (runner_x(0.0), runner_x(DURATION_S)))
    return binding


def add_key_light(sequence):
    actor = ACTORS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(0, 0, 0))
    actor.set_actor_label("RunnerKeyLight")
    set_props(actor.get_component_by_class(unreal.PointLightComponent), intensity_units=unreal.LightUnits.CANDELAS, intensity=KEY_LIGHT_CANDELA,
              light_color=token_color("title"), attenuation_radius=KEY_LIGHT_RADIUS, source_radius=30.0,
              volumetric_scattering_intensity=0.0, cast_shadows=False)
    binding = sequence.add_spawnable_from_instance(actor)
    ACTORS.destroy_actor(actor)
    binding.set_display_name("RunnerKeyLight")
    channels = add_transform_track(binding)
    for frame in (0, FRAME_COUNT):
        time_s = frame / FPS
        key(channels["Location.X"], frame, runner_x(time_s) + KEY_LIGHT_OFFSET[0], KEY_LINEAR)
    key(channels["Location.Y"], 0, KEY_LIGHT_OFFSET[1])
    key(channels["Location.Z"], 0, KEY_LIGHT_OFFSET[2])


def add_camera(sequence):
    actor = ACTORS.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(0, 0, 0))
    actor.set_actor_label("ShotCamera")
    camera = actor.get_cine_camera_component()
    filmback = camera.get_editor_property("filmback")
    set_props(filmback, sensor_width=SENSOR_MM[0], sensor_height=SENSOR_MM[1])
    camera.set_editor_property("filmback", filmback)
    focus = camera.get_editor_property("focus_settings")
    set_props(focus, focus_method=unreal.CameraFocusMethod.MANUAL)
    camera.set_editor_property("focus_settings", focus)
    set_props(camera, current_aperture=APERTURE_F)
    post = camera.get_editor_property("post_process_settings")
    set_props(post, override_motion_blur_amount=True, motion_blur_amount=MOTION_BLUR_AMOUNT,
              override_motion_blur_max=True, motion_blur_max=MOTION_BLUR_MAX_PERCENT)
    camera.set_editor_property("post_process_settings", post)

    binding = sequence.add_spawnable_from_instance(actor)
    binding.set_display_name("ShotCamera")
    component_binding = sequence.add_possessable(camera)
    component_binding.set_parent(binding)
    ACTORS.destroy_actor(actor)

    transform = add_transform_track(binding)
    focal = float_property_track(component_binding, "CurrentFocalLength", "CurrentFocalLength")
    focus_distance = float_property_track(component_binding, "ManualFocusDistance", "FocusSettings.ManualFocusDistance")
    aperture = float_property_track(component_binding, "CurrentAperture", "CurrentAperture")
    key(aperture, 0, APERTURE_F)

    previous_yaw = None
    for frame in range(FRAME_COUNT + 1):
        time_s = frame / FPS
        eye = sample_beats(time_s, 1)
        aim_offset = sample_beats(time_s, 2)
        chest = (runner_x(time_s), 0.0, CHEST_HEIGHT)
        target = tuple(chest[i] + aim_offset[i] for i in range(3))
        pitch, yaw = look_at_rotation(eye, target)
        if previous_yaw is not None:  # unwrap so the curve never spins through 360
            yaw = previous_yaw + ((yaw - previous_yaw + 180.0) % 360.0 - 180.0)
        previous_yaw = yaw
        key(transform["Location.X"], frame, eye[0])
        key(transform["Location.Y"], frame, eye[1])
        key(transform["Location.Z"], frame, eye[2])
        key(transform["Rotation.Y"], frame, pitch)
        key(transform["Rotation.Z"], frame, yaw)
        key(focal, frame, sample_beats(time_s, 3))
        key(focus_distance, frame, math.dist(eye, chest))
    key(transform["Rotation.X"], 0, 0.0)

    cut_track = sequence.add_track(unreal.MovieSceneCameraCutTrack)
    cut_section = cut_track.add_section()
    cut_section.set_range_seconds(0.0, DURATION_S)
    cut_section.set_camera_binding_id(sequence.get_binding_id(binding))
    log("camera keyed:", FRAME_COUNT + 1, "frames")
    return binding


# =============================================================================
# Movie Render Queue preset
# =============================================================================
def build_mrq_config():
    full = ASTRA_DIR + "/" + CONFIG_NAME
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        unreal.EditorAssetLibrary.delete_asset(full)
    config = ASSET_TOOLS.create_asset(CONFIG_NAME, ASTRA_DIR, unreal.MoviePipelinePrimaryConfig,
                                      unreal.MoviePipelinePrimaryConfigFactory())
    output = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    set_props(output, output_directory=unreal.DirectoryPath(OUTPUT_DIR),
              file_name_format="neon-run.{frame_number}",
              output_resolution=unreal.IntPoint(*OUTPUT_RESOLUTION),
              zero_pad_frame_numbers=4, override_existing_output=True)
    config.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    config.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    anti_aliasing = config.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    # One sample per frame with TSR; motion blur comes from the camera post settings.
    # Warm-up frames let Lumen, TSR history and volumetric fog converge before frame 0.
    set_props(anti_aliasing, spatial_sample_count=1, temporal_sample_count=1,
              engine_warm_up_count=64, render_warm_up_frames=True)
    cvars = config.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    console_values = {
        "r.VolumetricFog.GridPixelSize": 4,   # finer froxels -> crisper light shafts
        "r.VolumetricFog.GridSizeZ": 128,
        "r.MotionBlurQuality": 4,
        "r.DepthOfFieldQuality": 4,
        "r.Lumen.Reflections.DownsampleFactor": 1,
    }
    for name, value in console_values.items():
        try:
            cvars.add_or_update_console_variable(name, float(value))
        except Exception as error:  # noqa: BLE001
            log("WARN cvar", name, error)
    unreal.EditorAssetLibrary.save_loaded_asset(config)
    log("mrq config saved ->", OUTPUT_DIR)


def main():
    log("=== build_sequence start")
    ensure_directory(ASTRA_DIR)
    LEVELS.load_level(LEVEL_PATH)
    sequence = recreate_sequence()
    add_runner(sequence)
    add_key_light(sequence)
    add_camera(sequence)
    unreal.EditorAssetLibrary.save_loaded_asset(sequence)
    build_mrq_config()
    log("=== build_sequence done")


main()
