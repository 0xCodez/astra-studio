"""Import material-sorted glTF batches into content-addressed folders."""
import os
import sys
import traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hall_io import *

def import_once(path, folder, wanted):
    ensure(folder)
    def found():
        for name in LIB.list_assets(folder, recursive=True, include_folder=False):
            result = ue.load_asset(name.split('.')[0])
            if isinstance(result, wanted):
                return result
        return None
    existing = found()
    if existing:
        return existing
    task = props(ue.AssetImportTask(), filename=path, destination_path=folder,
                  automated=True, replace_existing=False, save=True)
    TOOLS.import_asset_tasks([task])
    obj = found()
    if not obj:
        raise RuntimeError('No ' + wanted.__name__ + ' in ' + folder + ' after importing ' + path)
    return obj

def prepare(mesh):
    lib = ue.EditorStaticMeshLibrary
    settings = lib.get_lod_build_settings(mesh, 0)
    changed = False
    for key, value in {'recompute_normals':False,'use_high_precision_tangent_basis':True,
                       'generate_lightmap_u_vs':False,'use_full_precision_u_vs':True}.items():
        if settings.get_editor_property(key) != value:
            settings.set_editor_property(key,value)
            changed = True
    nanite = mesh.get_editor_property('nanite_settings')
    if nanite.get_editor_property('enabled'):
        nanite.set_editor_property('enabled', False)
        mesh.set_editor_property('nanite_settings',nanite)
        changed = True
    if changed:
        lib.set_lod_build_settings(mesh,0,settings)
        save(mesh)

def run():
    log('Import start', len(SCENE['meshes']))
    assets = {}
    for item in SCENE['meshes']:
        name = item['name']
        folder = HALL + '/Objects/' + name + '_' + item['digest'][:8]
        mesh = import_once(os.path.join(BUILD,'meshes',name+'.glb'),folder,ue.StaticMesh)
        prepare(mesh)
        assets[name] = mesh.get_path_name()
        lib = ue.EditorStaticMeshLibrary
        channels = lib.get_num_uv_channels(mesh,0)
        log('import',name,'UVs',channels,'tris',item['triangles'])
        if channels > 0 and channels < 6:
            raise RuntimeError('Missing local coordinates in ' + name)
        write(INDEX,assets)
    texture = import_once(os.path.join(BUILD,'T_Weather.png'),HALL+'/Maps',ue.Texture2D)
    props(texture,srgb=False, compression_settings=ue.TextureCompressionSettings.TC_MASKS)
    save(texture)
    assets['noise'] = texture.get_path_name()
    write(INDEX,assets)
    log('Import complete',len(assets))

try:
    run()
except Exception:
    log(traceback.format_exc())
    raise
