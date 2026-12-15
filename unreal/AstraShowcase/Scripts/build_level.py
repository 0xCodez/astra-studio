"""Build /Game/Astra/L_NeonRun: a night corridor of neon monoliths on a wet floor.

Re-runnable and deterministic: materials are rebuilt in place, the level is
cleared and repopulated from the constants below (PRNG seed fixed).

Run headless (no GPU needed):
  UnrealEditor-Cmd <uproject> -run=pythonscript -script=<abs path to this file> -nullrhi -unattended
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import unreal  # noqa: E402

from astra_ue import (  # noqa: E402
    ensure_directory, log, mulberry32, set_props, token_color, token_linear,
)

# --- Asset paths --------------------------------------------------------------
ASTRA_DIR = "/Game/Astra"
MATERIAL_DIR = ASTRA_DIR + "/Materials"
LEVEL_PATH = ASTRA_DIR + "/L_NeonRun"
CUBE_MESH = "/Engine/BasicShapes/Cube"   # 100 cm cube, pivot at centre
CUBE_SIZE_CM = 100.0
SEED = 20261215

# --- Layout (cm). Corridor runs along +X, centred on Y = 0, floor top at Z = 0.
CORRIDOR = {
    "floor_start_x": -2400.0,
    "floor_end_x": 7600.0,
    "floor_half_width": 1100.0,
    "floor_thickness": 20.0,
    "inner_half_width": 500.0,     # inner faces of the monolith rows
    "first_monolith_x": -800.0,
    "monolith_pitch": 400.0,
    "monolith_count": 14,          # last row at x = 4400, before the portal
    "monolith_width": 140.0,       # along X
    "monolith_depth": 120.0,       # along Y
    "monolith_min_height": 650.0,
    "monolith_extra_height": 450.0,
    "arch_every": 3,               # every 3rd pair is joined into an arch
    "arch_phase": 1,
    "arch_height": 1050.0,
    "lintel_thickness": 80.0,
    "lintel_overhang": 120.0,
    "strip_width": 10.0,
    "strip_proud": 2.0,            # how far a strip sticks out of the face
    "strip_margin": 60.0,          # gap between strip ends and monolith ends
    "runway_offset_y": 260.0,      # floor guide lines
    "runway_width": 5.0,
    "portal_x": 5000.0,
    "portal_half_opening": 360.0,
    "portal_pillar_size": 160.0,
    "portal_height": 1400.0,
    "membrane_thickness": 10.0,
    "membrane_band_count": 9,        # the portal is a stack of glowing slats, not a flat wall
    "membrane_band_fill": 0.34,      # fraction of each band pitch that glows
    "portal_back_light_offset": 260.0,
    "player_start": (-700.0, 0.0, 100.0),
}

# Strip colours: each side alternates its accent with the main violet.
LEFT_STRIP_TOKENS = ("cyan", "main")       # y < 0
RIGHT_STRIP_TOKENS = ("magenta", "main")   # y > 0
ARCH_SPOT_TOKENS = ("main", "magenta", "cyan")

# --- Look (all intensities in physical units; exposure is fixed in the post volume)
LOOK = {
    "exposure_bias": 0.0,            # manual exposure, EV100 = 0
    "strip_emissive": 3.0,           # nits-ish multiplier on a normalised token colour
    "runway_emissive": 1.6,
    "lintel_strip_emissive": 3.5,
    "portal_frame_emissive": 1.2,
    "portal_membrane_emissive": 0.9,
    "floor_roughness_min": 0.04,
    "floor_roughness_max": 0.32,
    "floor_noise_scale": 0.0025,     # 1 / feature size in cm
    "monolith_roughness": 0.35,
    "monolith_metallic": 0.6,
    "moon_lux": 0.5,
    "moon_pitch": -24.0,
    "moon_yaw": -140.0,              # light travels toward -X/-Y: back-lights the fog for the camera
    "moon_volumetric": 1.5,
    "arch_spot_candela": 1800.0,
    "arch_spot_cone": 22.0,
    "arch_spot_volumetric": 3.0,
    "portal_spot_candela": 1200.0,
    "portal_spot_cone": 50.0,
    "portal_spot_volumetric": 2.0,
    "portal_back_candela": 4000.0,   # behind the slats: shafts through the gaps toward the camera
    "portal_back_cone": 40.0,
    "portal_back_volumetric": 5.0,
    "skylight_intensity": 0.25,
    "fog_albedo_gray": 150,          # volumetric fog albedo (0..255), < 255 keeps the outside dark
    "fog_density": 0.035,
    "fog_height_falloff": 0.12,
    "fog_inscatter_gain": 1.0,       # multiplier on the bg token for distant (non-volumetric) fog
    "volumetric_scattering_distribution": 0.55,
    "volumetric_extinction_scale": 1.2,
    "volumetric_distance": 7000.0,
    "bloom_intensity": 0.55,
    "vignette": 0.45,
}

MEL = unreal.MaterialEditingLibrary
ASSET_TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


# =============================================================================
# Materials
# =============================================================================
def load_or_create(name, path, asset_class, factory):
    full = path + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        return unreal.load_asset(full)
    return ASSET_TOOLS.create_asset(name, path, asset_class, factory)


def vector_param(material, name, default, x, y):
    node = MEL.create_material_expression(material, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", default)
    return node


def scalar_param(material, name, default, x, y):
    node = MEL.create_material_expression(material, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", default)
    return node


def build_surface_master():
    """Opaque lit surface: BaseColor / Roughness / Metallic parameters."""
    material = load_or_create("M_AstraSurface", MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(material)
    base = vector_param(material, "BaseColor", token_linear("bg"), -400, -100)
    rough = scalar_param(material, "Roughness", 0.4, -400, 50)
    metal = scalar_param(material, "Metallic", 0.0, -400, 150)
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    MEL.recompile_material(material)
    return material


def build_wet_floor_master():
    """Wet asphalt look: world-space noise drives roughness between puddle and damp."""
    material = load_or_create("M_AstraWetFloor", MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(material)
    base = vector_param(material, "BaseColor", token_linear("bg"), -600, -200)
    rough_min = scalar_param(material, "RoughnessMin", LOOK["floor_roughness_min"], -600, 0)
    rough_max = scalar_param(material, "RoughnessMax", LOOK["floor_roughness_max"], -600, 100)
    noise = MEL.create_material_expression(material, unreal.MaterialExpressionNoise, -600, 220)
    # Noise samples absolute world position; Scale = 1 / feature size.
    set_props(noise, scale=LOOK["floor_noise_scale"], levels=4, output_min=0.0, output_max=1.0,
              quality=1, turbulence=False)
    lerp = MEL.create_material_expression(material, unreal.MaterialExpressionLinearInterpolate, -250, 60)
    MEL.connect_material_expressions(rough_min, "", lerp, "A")
    MEL.connect_material_expressions(rough_max, "", lerp, "B")
    MEL.connect_material_expressions(noise, "", lerp, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(material)
    return material


def build_emissive_master():
    """Unlit neon: EmissiveColor (linear, normalised) x EmissiveStrength."""
    material = load_or_create("M_AstraEmissive", MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(material)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    color = vector_param(material, "EmissiveColor", token_linear("main"), -500, 0)
    strength = scalar_param(material, "EmissiveStrength", 1.0, -500, 150)
    multiply = MEL.create_material_expression(material, unreal.MaterialExpressionMultiply, -250, 50)
    MEL.connect_material_expressions(color, "", multiply, "A")
    MEL.connect_material_expressions(strength, "", multiply, "B")
    MEL.connect_material_property(multiply, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(material)
    return material


def material_instance(name, parent, vectors=None, scalars=None):
    instance = load_or_create(name, MATERIAL_DIR, unreal.MaterialInstanceConstant,
                              unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(instance, parent)
    for key, value in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(instance, key, value)
    for key, value in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(instance, key, value)
    MEL.update_material_instance(instance)
    return instance


def build_materials():
    ensure_directory(MATERIAL_DIR)
    surface = build_surface_master()
    floor = build_wet_floor_master()
    emissive = build_emissive_master()
    mats = {
        "floor": material_instance("MI_WetFloor", floor, {"BaseColor": token_linear("bg")}),
        "monolith": material_instance(
            "MI_Monolith", surface, {"BaseColor": token_linear("bg")},
            {"Roughness": LOOK["monolith_roughness"], "Metallic": LOOK["monolith_metallic"]}),
    }
    for token in ("main", "magenta", "cyan"):
        mats["strip_" + token] = material_instance(
            "MI_Strip_" + token.capitalize(), emissive,
            {"EmissiveColor": token_linear(token)}, {"EmissiveStrength": LOOK["strip_emissive"]})
    mats["lintel_strip"] = material_instance(
        "MI_LintelStrip", emissive, {"EmissiveColor": token_linear("main")},
        {"EmissiveStrength": LOOK["lintel_strip_emissive"]})
    mats["runway"] = material_instance(
        "MI_Runway", emissive, {"EmissiveColor": token_linear("cyan")},
        {"EmissiveStrength": LOOK["runway_emissive"]})
    mats["portal_frame"] = material_instance(
        "MI_PortalFrame", emissive, {"EmissiveColor": token_linear("title")},
        {"EmissiveStrength": LOOK["portal_frame_emissive"]})
    mats["portal_membrane"] = material_instance(
        "MI_PortalMembrane", emissive, {"EmissiveColor": token_linear("main")},
        {"EmissiveStrength": LOOK["portal_membrane_emissive"]})
    unreal.EditorAssetLibrary.save_directory(MATERIAL_DIR)
    log("materials ready:", ", ".join(sorted(mats)))
    return mats


# =============================================================================
# Level
# =============================================================================
def open_clean_level():
    ensure_directory(ASTRA_DIR)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL_PATH):
        LEVELS.load_level(LEVEL_PATH)
        # Exact-class match: volumes (PostProcessVolume) derive from Brush and must be removed too.
        keep = (unreal.WorldSettings, unreal.Brush)
        doomed = [a for a in ACTORS.get_all_level_actors() if type(a) not in keep]
        ACTORS.destroy_actors(doomed)
        log("cleared existing level, removed actors:", len(doomed))
    else:
        LEVELS.new_level(LEVEL_PATH)
        log("created level", LEVEL_PATH)


def box(label, folder, center, size, material, collide=True, shadows=True):
    """Scaled engine cube. center/size in cm (x, y, z)."""
    # spawn_actor_from_object returns None in commandlets (no actor factories), so spawn by class.
    actor = ACTORS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*center),
                                          unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    actor.set_actor_scale3d(unreal.Vector(*(s / CUBE_SIZE_CM for s in size)))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.load_asset(CUBE_MESH))
    component.set_material(0, material)
    if not collide:
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_cast_shadow(shadows)
    return actor


def spot_light(label, location, pitch, yaw, token, candela, cone_deg, volumetric, radius=2400.0):
    # NB: unreal.Rotator positional order is (roll, pitch, yaw) - always use keywords.
    actor = ACTORS.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(*location),
                                          unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    actor.set_actor_label(label)
    actor.set_folder_path("Astra/Lights")
    light = actor.get_component_by_class(unreal.SpotLightComponent)
    set_props(light, intensity_units=unreal.LightUnits.CANDELAS, intensity=candela,
              light_color=token_color(token), outer_cone_angle=cone_deg, inner_cone_angle=cone_deg * 0.6,
              attenuation_radius=radius, volumetric_scattering_intensity=volumetric,
              source_radius=8.0, cast_shadows=True)
    return actor


def build_floor(mats):
    c = CORRIDOR
    length = c["floor_end_x"] - c["floor_start_x"]
    center_x = (c["floor_start_x"] + c["floor_end_x"]) * 0.5
    box("Floor", "Astra/Floor", (center_x, 0.0, -c["floor_thickness"] * 0.5),
        (length, c["floor_half_width"] * 2.0, c["floor_thickness"]), mats["floor"])
    runway_length = c["portal_x"] - c["floor_start_x"]
    runway_center = (c["portal_x"] + c["floor_start_x"]) * 0.5
    for side in (-1.0, 1.0):
        box("Runway_%s" % ("L" if side < 0 else "R"), "Astra/Floor",
            (runway_center, side * c["runway_offset_y"], 0.25),
            (runway_length, c["runway_width"], 0.5), mats["runway"], collide=False, shadows=False)


def build_monoliths(mats):
    c = CORRIDOR
    rand = mulberry32(SEED)
    arch_count = 0
    for index in range(c["monolith_count"]):
        x = c["first_monolith_x"] + index * c["monolith_pitch"]
        is_arch = index % c["arch_every"] == c["arch_phase"]
        for side, tokens in ((-1.0, LEFT_STRIP_TOKENS), (1.0, RIGHT_STRIP_TOKENS)):
            jitter = rand()  # always consume, so arch placement never shifts the sequence
            height = c["arch_height"] if is_arch else c["monolith_min_height"] + jitter * c["monolith_extra_height"]
            side_name = "L" if side < 0 else "R"
            center_y = side * (c["inner_half_width"] + c["monolith_depth"] * 0.5)
            box("Monolith_%02d_%s" % (index, side_name), "Astra/Monoliths",
                (x, center_y, height * 0.5), (c["monolith_width"], c["monolith_depth"], height), mats["monolith"])
            strip_height = height - 2.0 * c["strip_margin"]
            strip_y = side * (c["inner_half_width"] - c["strip_proud"] * 0.5)
            token = tokens[index % len(tokens)]
            box("Strip_%02d_%s" % (index, side_name), "Astra/Strips",
                (x, strip_y, height * 0.5), (c["strip_width"], c["strip_proud"] * 2.0, strip_height),
                mats["strip_" + token], collide=False, shadows=False)
        if is_arch:
            span = 2.0 * (c["inner_half_width"] + c["monolith_depth"]) + c["lintel_overhang"]
            box("Lintel_%02d" % index, "Astra/Monoliths",
                (x, 0.0, c["arch_height"] + c["lintel_thickness"] * 0.5),
                (c["monolith_width"], span, c["lintel_thickness"]), mats["monolith"])
            box("LintelStrip_%02d" % index, "Astra/Strips",
                (x, 0.0, c["arch_height"] - c["strip_proud"] * 0.5),
                (c["strip_width"] * 2.0, c["inner_half_width"] * 2.0, c["strip_proud"] * 2.0),
                mats["lintel_strip"], collide=False, shadows=False)
            token = ARCH_SPOT_TOKENS[arch_count % len(ARCH_SPOT_TOKENS)]
            # Hang just under the lintel, aimed straight down: a visible cone in the volumetric fog.
            spot_light("ArchSpot_%02d" % index, (x, 0.0, c["arch_height"] - 40.0), -90.0, 0.0,
                       token, LOOK["arch_spot_candela"], LOOK["arch_spot_cone"], LOOK["arch_spot_volumetric"])
            arch_count += 1
    log("monoliths:", c["monolith_count"] * 2, "arches:", arch_count)


def build_portal(mats):
    c = CORRIDOR
    x = c["portal_x"]
    pillar = c["portal_pillar_size"]
    for side in (-1.0, 1.0):
        side_name = "L" if side < 0 else "R"
        pillar_y = side * (c["portal_half_opening"] + pillar * 0.5)
        box("PortalPillar_" + side_name, "Astra/Portal", (x, pillar_y, c["portal_height"] * 0.5),
            (pillar, pillar, c["portal_height"]), mats["monolith"])
        box("PortalEdge_" + side_name, "Astra/Portal",
            (x - pillar * 0.5 - c["strip_proud"] * 0.5, side * (c["portal_half_opening"] + c["strip_width"]),
             c["portal_height"] * 0.5),
            (c["strip_proud"] * 2.0, c["strip_width"] * 2.0, c["portal_height"]),
            mats["portal_frame"], collide=False, shadows=False)
    span = 2.0 * (c["portal_half_opening"] + pillar)
    box("PortalLintel", "Astra/Portal", (x, 0.0, c["portal_height"] + pillar * 0.5),
        (pillar, span, pillar), mats["monolith"])
    box("PortalEdge_Top", "Astra/Portal",
        (x - pillar * 0.5 - c["strip_proud"] * 0.5, 0.0, c["portal_height"] - c["strip_width"]),
        (c["strip_proud"] * 2.0, c["portal_half_opening"] * 2.0, c["strip_width"] * 2.0),
        mats["portal_frame"], collide=False, shadows=False)
    band_pitch = c["portal_height"] / c["membrane_band_count"]
    band_height = band_pitch * c["membrane_band_fill"]
    for band in range(c["membrane_band_count"]):
        box("PortalSlat_%02d" % band, "Astra/Portal", (x, 0.0, band_pitch * (band + 0.5)),
            (c["membrane_thickness"], c["portal_half_opening"] * 2.0, band_height),
            mats["portal_membrane"], collide=True, shadows=True)
    spot_light("PortalBackLight", (x + c["portal_back_light_offset"], 0.0, c["portal_height"] * 0.5), -4.0, 180.0,
               "main", LOOK["portal_back_candela"], LOOK["portal_back_cone"], LOOK["portal_back_volumetric"],
               radius=9000.0)
    # Light spilling out of the portal toward the corridor: rims the runner, lights the fog.
    spot_light("PortalSpill", (x - 80.0, 0.0, c["portal_height"] * 0.55), -8.0, 180.0, "main",
               LOOK["portal_spot_candela"], LOOK["portal_spot_cone"], LOOK["portal_spot_volumetric"],
               radius=6000.0)


def build_atmosphere():
    moon = ACTORS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 2000),
                                         unreal.Rotator(roll=0.0, pitch=LOOK["moon_pitch"], yaw=LOOK["moon_yaw"]))
    moon.set_actor_label("Moon")
    moon.set_folder_path("Astra/Atmosphere")
    set_props(moon.get_component_by_class(unreal.DirectionalLightComponent), intensity=LOOK["moon_lux"], light_color=token_color("cyan"),
              atmosphere_sun_light=True, volumetric_scattering_intensity=LOOK["moon_volumetric"],
              cast_shadows=True)

    sky = ACTORS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky.set_actor_label("SkyAtmosphere")
    sky.set_folder_path("Astra/Atmosphere")

    sky_light = ACTORS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky_light.set_actor_label("SkyLight")
    sky_light.set_folder_path("Astra/Atmosphere")
    set_props(sky_light.get_component_by_class(unreal.SkyLightComponent), real_time_capture=True, intensity=LOOK["skylight_intensity"],
              lower_hemisphere_color=token_linear("bg"))
    sky_light.get_component_by_class(unreal.SkyLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)

    fog = ACTORS.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label("HeightFog")
    fog.set_folder_path("Astra/Atmosphere")
    bg = token_linear("bg")
    gain = LOOK["fog_inscatter_gain"]
    inscatter = unreal.LinearColor(bg.r * gain, bg.g * gain, bg.b * gain, 1.0)
    set_props(fog.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=LOOK["fog_density"], fog_height_falloff=LOOK["fog_height_falloff"],
              fog_inscattering_luminance=inscatter, enable_volumetric_fog=True,
              volumetric_fog_scattering_distribution=LOOK["volumetric_scattering_distribution"],
              volumetric_fog_extinction_scale=LOOK["volumetric_extinction_scale"],
              volumetric_fog_distance=LOOK["volumetric_distance"],
              volumetric_fog_albedo=unreal.Color(r=LOOK["fog_albedo_gray"], g=LOOK["fog_albedo_gray"],
                                                  b=LOOK["fog_albedo_gray"], a=255))


def build_post_process():
    volume = ACTORS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    volume.set_actor_label("PostProcess_Global")
    volume.set_folder_path("Astra/Atmosphere")
    volume.set_editor_property("unbound", True)
    settings = volume.get_editor_property("settings")
    set_props(settings,
              override_auto_exposure_method=True, auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
              override_auto_exposure_bias=True, auto_exposure_bias=LOOK["exposure_bias"],
              override_auto_exposure_apply_physical_camera_exposure=True,
              auto_exposure_apply_physical_camera_exposure=False,
              override_bloom_intensity=True, bloom_intensity=LOOK["bloom_intensity"],
              override_vignette_intensity=True, vignette_intensity=LOOK["vignette"],
              override_lumen_scene_lighting_quality=True, lumen_scene_lighting_quality=2.0,
              override_lumen_final_gather_quality=True, lumen_final_gather_quality=2.0,
              override_lumen_reflection_quality=True, lumen_reflection_quality=2.0,
              override_lumen_max_roughness_to_trace_reflections=True, lumen_max_roughness_to_trace_reflections=0.6)
    volume.set_editor_property("settings", settings)


def build_player_start():
    start = ACTORS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(*CORRIDOR["player_start"]),
                                          unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    start.set_actor_label("PlayerStart")
    start.set_folder_path("Astra/Gameplay")


def main():
    log("=== build_level start")
    mats = build_materials()
    open_clean_level()
    build_floor(mats)
    build_monoliths(mats)
    build_portal(mats)
    build_atmosphere()
    build_post_process()
    build_player_start()
    LEVELS.save_current_level()
    log("=== build_level done, actors:", len(ACTORS.get_all_level_actors()))


main()
