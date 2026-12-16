"""UE 5 breakdown passes with Movie Render Queue. UNTESTED: written while the editor was busy.

Runs inside the Unreal Editor (Python Editor Script Plugin + Movie Render Queue enabled):

  Editor Output Log (Python):
    py "<repo>/tools/breakdown/ue_mrq_passes.py" --map /Game/Meadow/L_Meadow --sequence /Game/Meadow/SEQ_Meadow --out <abs dir> --render
  Headless (builds assets, prints command lines; no rendering):
    UnrealEditor-Cmd <project>.uproject -run=pythonscript -script="<repo>/tools/breakdown/ue_mrq_passes.py --map ... --sequence ... --out ... --save-wire-level"

Passes (folders under --out, PNG frames):
  lit    MoviePipelineDeferredPassBase           the final look, for reference
  clay   MoviePipelineDeferredPass_LightingOnly  lighting on neutral albedo = clay with the shot's lights
  unlit  MoviePipelineDeferredPass_Unlit         base color without lighting
  wire   Unlit render of the level with every mesh overridden by M_Breakdown_Wire (white
         wireframe on black; sky, fog and clouds hidden). Composite over clay with
           node tools/breakdown/overlay.mjs clay.mp4 wire.mp4 clay-wire.mp4
         Mesh/landscape overrides are applied either in memory for an in-editor --render
         (restored when the queue finishes) or saved as /Game/Breakdown/<Level>_Wire with
         --save-wire-level for command-line rendering.

Options: --passes lit,clay,unlit,wire  --res 1280x720  --range START END (sequence frames)
         --clay material  (use M_Breakdown_Clay override instead of the LightingOnly pass)
Nothing in the source level is saved, except the separate *_Wire copy with --save-wire-level.
"""

import argparse
import os
import shlex
import sys

import unreal

BREAKDOWN_DIR = '/Game/Breakdown'
WIRE_MATERIAL = 'M_Breakdown_Wire'
CLAY_MATERIAL = 'M_Breakdown_Clay'
CLAY_LINEAR = (0.33, 0.33, 0.36)   # ≈ TOKENS.pass.clay (#9b9ba1) in linear
WIRE_LINEAR = (1.0, 1.0, 1.0)      # mask: white lines, composited dark over clay later
CLAY_ROUGHNESS = 0.85
HIDE_IN_WIRE = ('SkyAtmosphere', 'ExponentialHeightFog', 'VolumetricCloud', 'SkyLight')
PASS_CLASSES = {
    'lit': 'MoviePipelineDeferredPassBase',
    'clay': 'MoviePipelineDeferredPass_LightingOnly',
    'unlit': 'MoviePipelineDeferredPass_Unlit',
    'wire': 'MoviePipelineDeferredPass_Unlit',
}

ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
_keep_alive = {}  # executor + restore data must outlive this script for --render


def log(*parts):
    unreal.log('[breakdown] ' + ' '.join(str(p) for p in parts))


def parse_args():
    argv = sys.argv[1:]
    if len(argv) == 1 and ' ' in argv[0]:  # -script="file args" sometimes arrives as one string
        argv = shlex.split(argv[0])
    parser = argparse.ArgumentParser(prog='ue_mrq_passes.py')
    parser.add_argument('--map', required=True, help='/Game/... level asset')
    parser.add_argument('--sequence', required=True, help='/Game/... LevelSequence asset')
    parser.add_argument('--out', required=True, help='absolute output folder')
    parser.add_argument('--passes', default='lit,clay,wire')
    parser.add_argument('--res', default='1280x720')
    parser.add_argument('--range', nargs=2, type=int, metavar=('START', 'END'))
    parser.add_argument('--clay', choices=('lighting-only', 'material'), default='lighting-only')
    parser.add_argument('--render', action='store_true', help='render now in this editor session (PIE executor)')
    parser.add_argument('--save-wire-level', action='store_true', help='save /Game/Breakdown/<Level>_Wire for CLI renders')
    return parser.parse_args(argv)


def object_path(asset_path):
    name = asset_path.rsplit('/', 1)[-1]
    return f'{asset_path}.{name}'


def make_material(name, color, unlit, wireframe):
    path = f'{BREAKDOWN_DIR}/{name}'
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    material = ASSET_TOOLS.create_asset(name, BREAKDOWN_DIR, unreal.Material, unreal.MaterialFactoryNew())
    material.set_editor_property('shading_model',
                                 unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property('wireframe', wireframe)
    constant = MEL.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    constant.set_editor_property('constant', unreal.LinearColor(*color, 1.0))
    MEL.connect_material_property(constant, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR if unlit
                                  else unreal.MaterialProperty.MP_BASE_COLOR)
    if not unlit:
        rough = MEL.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
        rough.set_editor_property('r', CLAY_ROUGHNESS)
        MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(material)
    EAL.save_loaded_asset(material)
    log('created', path)
    return material


def override_level(material, hide_atmosphere):
    """Point every mesh/landscape at `material`. Returns a restore() closure."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    saved_materials, saved_landscapes, saved_hidden = [], [], []
    for actor in actors:
        if hide_atmosphere and actor.get_class().get_name() in HIDE_IN_WIRE:
            saved_hidden.append((actor, actor.get_editor_property('hidden')))
            actor.set_actor_hidden_in_game(True)
            continue
        if isinstance(actor, unreal.LandscapeProxy):
            saved_landscapes.append((actor, actor.get_editor_property('landscape_material')))
            actor.set_editor_property('landscape_material', material)
        for component in actor.get_components_by_class(unreal.MeshComponent):
            for index in range(component.get_num_materials()):
                saved_materials.append((component, index, component.get_material(index)))
                component.set_material(index, material)
    log(f'override: {len(saved_materials)} material slots, {len(saved_landscapes)} landscapes, '
        f'{len(saved_hidden)} atmosphere actors hidden')

    def restore():
        for component, index, original in saved_materials:
            component.set_material(index, original)
        for actor, original in saved_landscapes:
            actor.set_editor_property('landscape_material', original)
        for actor, hidden in saved_hidden:
            actor.set_actor_hidden_in_game(hidden)
        log('override restored')
    return restore


def configure(config, pass_name, out_dir, size, frame_range):
    output = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    output.set_editor_property('output_directory', unreal.DirectoryPath(os.path.join(out_dir, pass_name)))
    output.set_editor_property('file_name_format', pass_name + '.{frame_number}')
    output.set_editor_property('output_resolution', unreal.IntPoint(*size))
    output.set_editor_property('zero_pad_frame_numbers', 4)
    output.set_editor_property('override_existing_output', True)
    if frame_range:
        output.set_editor_property('use_custom_playback_range', True)
        output.set_editor_property('custom_start_frame', frame_range[0])
        output.set_editor_property('custom_end_frame', frame_range[1])
    config.find_or_add_setting_by_class(getattr(unreal, PASS_CLASSES[pass_name]))
    config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    config.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    if pass_name in ('clay', 'wire', 'unlit'):
        cvars = config.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
        for cvar, value in {'r.MotionBlurQuality': 0, 'r.DepthOfFieldQuality': 0, 'r.SceneColorFringeQuality': 0,
                            'r.BloomQuality': 0}.items():
            cvars.add_or_update_console_variable(cvar, float(value))


def save_config(name, pass_name, out_dir, size, frame_range):
    path = f'{BREAKDOWN_DIR}/{name}'
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    config = ASSET_TOOLS.create_asset(name, BREAKDOWN_DIR, unreal.MoviePipelinePrimaryConfig,
                                      unreal.MoviePipelinePrimaryConfigFactory())
    configure(config, pass_name, out_dir, size, frame_range)
    EAL.save_loaded_asset(config)
    return path


def save_wire_level(map_path, wire_material):
    level_name = map_path.rsplit('/', 1)[-1]
    copy_path = f'{BREAKDOWN_DIR}/{level_name}_Wire'
    if EAL.does_asset_exist(copy_path):
        EAL.delete_asset(copy_path)
    EAL.duplicate_asset(map_path, copy_path)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    levels.load_level(copy_path)
    override_level(wire_material, hide_atmosphere=True)  # kept: this copy exists only for the wire pass
    levels.save_current_level()
    levels.load_level(map_path)
    log('saved wire level', copy_path)
    return copy_path


def main():
    args = parse_args()
    passes = [p.strip() for p in args.passes.split(',') if p.strip()]
    unknown = set(passes) - set(PASS_CLASSES)
    if unknown:
        raise SystemExit(f'unknown passes {unknown}; use {list(PASS_CLASSES)}')
    size = tuple(int(v) for v in args.res.lower().split('x'))
    out_dir = os.path.abspath(args.out)
    wire_material = make_material(WIRE_MATERIAL, WIRE_LINEAR, unlit=True, wireframe=True)
    clay_material = make_material(CLAY_MATERIAL, CLAY_LINEAR, unlit=False, wireframe=False) if args.clay == 'material' else None

    if args.render:
        # One queue, one job per pass, rendered by the PIE executor in this session. A pass that
        # needs a material override gets it right before the queue starts; PIE copies the world,
        # so the override reaches the render, and it is restored when the queue finishes.
        subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
        queue = subsystem.get_queue()
        queue.delete_all_jobs()
        for pass_name in passes:
            job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.set_editor_property('job_name', f'breakdown_{pass_name}')
            job.set_editor_property('sequence', unreal.SoftObjectPath(object_path(args.sequence)))
            job.set_editor_property('map', unreal.SoftObjectPath(object_path(args.map)))
            configure(job.get_configuration(), pass_name, out_dir, size, args.range)
        override = wire_material if 'wire' in passes else clay_material if 'clay' in passes else None
        if override and len(passes) > 1:
            raise SystemExit('--render: a material override reaches every job in the queue; '
                             'render it alone (--passes wire), then the rest (--passes lit,clay)')
        restore = override_level(override, hide_atmosphere=override is wire_material) if override else None
        executor = subsystem.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)

        def finished(executor_ref, success):
            if restore:
                restore()
            log('queue finished, success =', success, '->', out_dir)
        executor.on_executor_finished_delegate.add_callable_unique(finished)
        _keep_alive['executor'] = executor
        _keep_alive['finished'] = finished
        log('rendering', passes, '->', out_dir)
        return

    # No --render: save configs (+ wire level) and print command lines for a headless render.
    wire_map = save_wire_level(args.map, wire_material) if 'wire' in passes and args.save_wire_level else None
    project = unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())
    log('command lines (run with the editor closed; UnrealEditor on Windows is UnrealEditor-Cmd.exe):')
    for pass_name in passes:
        config_path = save_config(f'MRQ_Breakdown_{pass_name.capitalize()}', pass_name, out_dir, size, args.range)
        level = wire_map if pass_name == 'wire' else args.map
        if pass_name == 'wire' and not wire_map:
            log('  wire: rerun with --save-wire-level to create the override level')
            continue
        print(f'"<UnrealEditor>" "{project}" {level} -game -LevelSequence={args.sequence} '
              f'-MoviePipelineConfig={config_path} -windowed -ResX={size[0] // 2} -ResY={size[1] // 2} '
              f'-log -unattended -nosplash -NoLoadingScreen')


main()
