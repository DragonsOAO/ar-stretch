import bpy, sys, os
from mathutils import Vector
root=sys.argv[sys.argv.index('--')+1]
source=os.path.join(root,'assets/lessons-editable.blend')
bpy.ops.wm.open_mainfile(filepath=source)
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH' and not any(m.type=='ARMATURE' and m.object==arm for m in obj.modifiers):
        bpy.data.objects.remove(obj,do_unlink=True)
action=bpy.data.actions['伏地挺身']
print('PUSHUP_DURATION', (action.frame_range[1]-action.frame_range[0])/bpy.context.scene.render.fps)
bpy.ops.wm.save_as_mainfile(filepath=source)
for image in bpy.data.images:
    if max(image.size)>1024:
        ratio=1024/max(image.size);image.scale(round(image.size[0]*ratio),round(image.size[1]*ratio))
bpy.ops.export_scene.gltf(filepath=os.path.join(root,'assets/stretch-coach.glb'),export_format='GLB',export_animation_mode='ACTIONS',export_force_sampling=True,export_image_format='JPEG',export_jpeg_quality=85)
arm.animation_data.action=action
arm.animation_data.action_slot=action.slots[0]
for track in arm.animation_data.nla_tracks: track.mute=True
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(3,-4,2.3))
camera=bpy.context.object;camera.rotation_euler=(Vector((0,0,.5))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=2.8;scene.camera=camera
bpy.ops.object.light_add(type='AREA', location=(1,-3,4));bpy.context.object.data.energy=900;bpy.context.object.data.size=4
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=600;scene.render.resolution_y=600;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Review');scene.world.color=(.08,.08,.08)
for frame in [1,24,47]:
    scene.frame_set(frame)
    print('POSE',frame,[(b.name,tuple(round(v,3) for v in arm.matrix_world@b.head)) for b in arm.pose.bones if b.name.endswith((':Hips',':Head',':LeftHand',':LeftFoot'))])
    scene.render.filepath=os.path.join(root,'tmp','pushup-'+str(frame)+'.png');bpy.ops.render.render(write_still=True)
