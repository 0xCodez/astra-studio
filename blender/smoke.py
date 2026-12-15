import bpy, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "renders", "blender-smoke.png")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_monkey_add(location=(0,0,0))
m = bpy.context.object
bpy.ops.object.shade_smooth()
bpy.ops.object.camera_add(location=(0,-4,1.2), rotation=(1.35,0,0))
bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type='AREA', location=(2,-2,3)); bpy.context.object.data.energy = 400
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 640, 360
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("ENGINE", sc.render.engine)
