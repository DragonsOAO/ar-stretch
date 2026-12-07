import bpy
import os
import sys

source, dance_path, output = sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+4]
clip_name = sys.argv[sys.argv.index('--')+4] if len(sys.argv)>sys.argv.index('--')+4 else '完成慶祝'
bpy.ops.wm.open_mainfile(filepath=source)
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
arm.animation_data.action=None
for track in list(arm.animation_data.nla_tracks):
    if track.name==clip_name:
        arm.animation_data.nla_tracks.remove(track)
if clip_name in bpy.data.actions:
    bpy.data.actions.remove(bpy.data.actions[clip_name])
bpy.ops.import_scene.fbx(filepath=dance_path)
ref=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE' and o!=arm)
action=ref.animation_data.action
action.name=clip_name
action.use_fake_user=True
start,end=(int(v) for v in action.frame_range)
poses=[]
for frame in range(start,end+1):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    poses.append((frame,{b.name:(b.matrix_basis.to_quaternion().copy(),b.location.copy(),b.scale.copy()) for b in ref.pose.bones}))
bpy.data.objects.remove(ref,do_unlink=True)
arm.animation_data.action=action
arm.animation_data.action_slot=action.slots[0]
for frame,pose in poses:
    bpy.context.scene.frame_set(frame)
    for name,(rotation,location,scale) in pose.items():
        bone=arm.pose.bones.get(name)
        if bone is None:
            continue
        if name.endswith(':Hips'):
            location.x=poses[0][1][name][1].x
            location.z=poses[0][1][name][1].z
        bone.rotation_mode='QUATERNION'
        bone.rotation_quaternion=rotation
        bone.location=location
        bone.scale=scale
        bone.keyframe_insert('rotation_quaternion',frame=frame,group=name)
        bone.keyframe_insert('location',frame=frame,group=name)
        bone.keyframe_insert('scale',frame=frame,group=name)
track=arm.animation_data.nla_tracks.new()
track.name=clip_name
track.strips.new(clip_name,start,action)
track.mute=True
arm.animation_data.action=None
for bone in arm.pose.bones:
    bone.rotation_quaternion=(1,0,0,0)
    bone.location=(0,0,0)
    bone.scale=(1,1,1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=source)
bpy.ops.export_scene.gltf(filepath=output,export_format='GLB',export_animation_mode='ACTIONS',export_force_sampling=True)
print('CELEBRATION',start,end,'EXPORTED',output)
