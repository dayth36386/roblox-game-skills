import bpy,sys
for o in bpy.data.objects:
    if o.name.endswith('.001'):o.name=o.name[:-4]
d=sys.argv[-1]
for o in bpy.data.objects:o.select_set(o.name.startswith('CatOnesie'))
bpy.ops.wm.save_as_mainfile(filepath=d+'/CatOnesie.blend')
bpy.ops.export_scene.fbx(filepath=d+'/CatOnesie.fbx',use_selection=True,path_mode='COPY',embed_textures=True,mesh_smooth_type='FACE',add_leaf_bones=False)
for o in bpy.data.objects:o.select_set(o.name=='CatTail')
bpy.ops.export_scene.fbx(filepath=d+'/CatTail.fbx',use_selection=True,path_mode='COPY',embed_textures=True,mesh_smooth_type='FACE',add_leaf_bones=False)
