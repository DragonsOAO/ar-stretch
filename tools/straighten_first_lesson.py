import bpy
import math
import sys
from mathutils import Vector

source,output=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3]
bpy.ops.wm.open_mainfile(filepath=source)
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for track in arm.animation_data.nla_tracks:
    track.mute=True
action=bpy.data.actions['雙手向前抬舉']
arm.animation_data.action=action
arm.animation_data.action_slot=action.slots[0]
scene=bpy.context.scene
inverse=arm.matrix_world.inverted().to_3x3()

def aim(bone,direction):
    target=(inverse @ Vector(direction)).normalized()
    rest=(bone.bone.tail_local-bone.bone.head_local).normalized()
    rotation=rest.rotation_difference(target) @ bone.bone.matrix_local.to_quaternion()
    matrix=rotation.to_matrix().to_4x4()
    matrix.translation=bone.head
    bone.matrix=matrix
    bpy.context.view_layer.update()

for frame in range(1,181):
    scene.frame_set(frame)
    t=min(1,max(0,(frame-18)/74)) if frame<=108 else max(0,(180-frame)/72)
    t=t*t*(3-2*t)
    angle=math.radians(82)*t
    for side,sign in (('Left',1),('Right',-1)):
        upper=arm.pose.bones[f'mixamorig:{side}Arm']
        fore=arm.pose.bones[f'mixamorig:{side}ForeArm']
        hand=arm.pose.bones[f'mixamorig:{side}Hand']
        aim(upper,(sign*.16,-math.sin(angle),-math.cos(angle)))
        fore_angle=angle+math.radians(4)
        direction=(sign*.16,-math.sin(fore_angle),-math.cos(fore_angle))
        aim(fore,direction)
        aim(hand,direction)
        for bone in (upper,fore,hand):
            bone.rotation_mode='QUATERNION'
            bone.keyframe_insert('rotation_quaternion',frame=frame,group=bone.name)
            bone.keyframe_insert('location',frame=frame,group=bone.name)
            bone.keyframe_insert('scale',frame=frame,group=bone.name)

arm.animation_data.action=None
for bone in arm.pose.bones:
    bone.rotation_quaternion=(1,0,0,0)
    bone.location=(0,0,0)
    bone.scale=(1,1,1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=source)
for image in bpy.data.images:
    if max(image.size)>1024:
        factor=1024/max(image.size)
        image.scale(round(image.size[0]*factor),round(image.size[1]*factor))
bpy.ops.export_scene.gltf(filepath=output,export_format='GLB',export_animation_mode='ACTIONS',
    export_force_sampling=True,export_image_format='JPEG',export_jpeg_quality=85)
print('EXPORTED STRAIGHT FIRST LESSON',output)
