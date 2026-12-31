import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2],use_scripts=False)
for o in bpy.data.objects:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=sys.argv[-1],use_selection=True,apply_scale_options='FBX_SCALE_UNITS',path_mode='COPY',embed_textures=True,bake_anim=False,mesh_smooth_type='FACE')
