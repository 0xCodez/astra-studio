"""Paths and build primitives for the Solstice level. Run with Unreal Python."""
import json
import os
import time
import unreal as ue

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PROJECT))
OUTPUT = os.path.join(ROOT, 'renders', 'great-hall-ny', 'hall')
BUILD = os.path.join(OUTPUT, 'build')
SAVE = os.path.join(PROJECT, 'Saved')
HALL = '/Game/Hall'
LIB = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
EDIT = ue.MaterialEditingLibrary
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)

def log(*parts):
    line = time.strftime('%H:%M:%S') + ' ' + ' '.join(map(str, parts))
    ue.log('[solstice] ' + line)
    with open(os.path.join(SAVE, 'hall.log'), 'a') as handle:
        print(line, file=handle, flush=True)

def read(path):
    with open(path) as stream:
        return json.load(stream)

def write(path, data):
    with open(path, 'w') as stream:
        json.dump(data, stream, indent=2)

def props(target, **settings):
    for key, value in settings.items():
        target.set_editor_property(key, value)
    return target

def optional(target, **settings):
    for key, value in settings.items():
        try:
            props(target, **{key: value})
        except Exception as exc:
            log('optional', key, exc)
    return target

def ensure(folder):
    if not LIB.does_directory_exist(folder):
        LIB.make_directory(folder)

def create(folder, name, kind, factory):
    ensure(folder)
    path = folder + '/' + name
    result = ue.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name, folder, kind, factory())
    if not isinstance(result, kind):
        raise RuntimeError('Cannot load or create ' + path)
    return result

def save(obj):
    if not LIB.save_loaded_asset(obj, only_if_is_dirty=False):
        raise RuntimeError('Cannot save ' + obj.get_path_name())

def load(path):
    result = ue.load_asset(path)
    if not result:
        raise RuntimeError('Cannot find ' + path)
    return result

SCENE = read(os.path.join(BUILD, 'scene.json'))
INDEX = os.path.join(BUILD, 'imports.json')
