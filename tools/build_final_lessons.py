import bpy
import math
import os
import sys
from mathutils import Matrix, Vector, Quaternion

source, output = sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3]
bpy.ops.wm.open_mainfile(filepath=source)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
scene = bpy.context.scene
reference_path = sys.argv[sys.argv.index('--')+3] if len(sys.argv)>sys.argv.index('--')+3 else None
reference_fingers = {}
if reference_path:
    bpy.ops.import_scene.fbx(filepath=reference_path)
    reference = next(o for o in scene.objects if o.type=='ARMATURE' and o != arm)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    reference_fingers = {b.name:b.matrix_basis.to_quaternion().copy() for b in reference.pose.bones
                         if 'Hand' in b.name and b.name[-1].isdigit()}
    reference_action = reference.animation_data.action
    bpy.data.objects.remove(reference, do_unlink=True)
    bpy.data.actions.remove(reference_action)
    print('REFERENCE FINGERS',len(reference_fingers))
for track in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(track)
front = bpy.data.actions['雙手向前抬舉']
arm.animation_data.action = front
arm.animation_data.action_slot = front.slots[0]
scene.frame_set(1)
bpy.context.view_layer.update()
base = {b.name: b.matrix.copy() for b in arm.pose.bones}
base_quat = {b.name: b.rotation_quaternion.copy() for b in arm.pose.bones}
base_loc = {b.name: b.location.copy() for b in arm.pose.bones}
for name in ('雙手側向伸展', '雙手向上延伸'):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])

def amount(frame):
    t = min(1, max(0, (frame-18)/74)) if frame <= 108 else max(0, (180-frame)/72)
    return t*t*(3-2*t)

def key_all(frame):
    for bone in arm.pose.bones:
        bone.keyframe_insert('rotation_quaternion', frame=frame, group=bone.name)
        bone.keyframe_insert('location', frame=frame, group=bone.name)
        bone.keyframe_insert('scale', frame=frame, group=bone.name)

for name in ('手肘彎曲伸直', '手掌張開與握拳'):
    action = bpy.data.actions.new(name)
    arm.animation_data.action = action
    for frame in range(1, 181):
        scene.frame_set(frame)
        for bone in arm.pose.bones:
            bone.rotation_mode = 'QUATERNION'
            bone.rotation_quaternion = base_quat[bone.name]
            bone.location = base_loc[bone.name]
            bone.scale = (1,1,1)
        bpy.context.view_layer.update()
        t = amount(frame)
        for side, sign in (('Right', -1), ('Left', 1)):
            fore_name = 'mixamorig:'+side+'ForeArm'
            fore = arm.pose.bones[fore_name]
            old = base[fore_name]
            if name == '手肘彎曲伸直':
                angle = math.radians(135)*t
            else:
                # Hold the forearms in front so the hand demonstration is visible.
                ready = min(1, max(0,(frame-1)/24), max(0,(180-frame)/24))
                ready = ready*ready*(3-2*ready)
                angle = math.radians(85)*ready
            desired_world = Vector((sign*.14, -math.sin(angle), -math.cos(angle))).normalized()
            desired_local = (arm.matrix_world.inverted().to_3x3() @ desired_world).normalized()
            current_local = old.to_3x3() @ Vector((0,1,0))
            delta = current_local.normalized().rotation_difference(desired_local)
            target = (delta @ old.to_quaternion()).to_matrix().to_4x4()
            target.translation = old.translation
            change = target @ old.inverted()
            for bone in arm.pose.bones:
                if bone.name == fore_name or (side+'Hand') in bone.name:
                    bone.matrix = change @ base[bone.name]
                    bpy.context.view_layer.update()
            if name == '手掌張開與握拳':
                hand = arm.pose.bones['mixamorig:'+side+'Hand']
                # Palm normal from the hand's rest frame; curl each finger toward palm.
                hand_world = arm.matrix_world @ hand.matrix
                curl_axis_world = hand_world.to_3x3() @ Vector((1,0,0))
                for finger in ('Index','Middle','Ring','Pinky','Thumb'):
                    for joint in (1,2,3):
                        bone = arm.pose.bones.get(f'mixamorig:{side}Hand{finger}{joint}')
                        if not bone:
                            continue
                        if bone.name in reference_fingers:
                            bone.rotation_quaternion = base_quat[bone.name].slerp(reference_fingers[bone.name],t)
                        else:
                            axis = ((arm.matrix_world @ bone.matrix).to_3x3().inverted() @ curl_axis_world).normalized()
                            bend = (55 if joint == 1 else 75) if finger != 'Thumb' else (40 if joint == 1 else 50)
                            bone.rotation_quaternion = bone.rotation_quaternion @ Quaternion(axis, math.radians(bend)*t)
                        bpy.context.view_layer.update()
        reflection = Matrix.Diagonal((-1,1,1,1))
        mirrored = [(b.name, reflection @ arm.pose.bones[b.name.replace('Left','Right')].matrix
                     @ arm.pose.bones[b.name.replace('Left','Right')].bone.matrix_local.inverted()
                     @ reflection @ b.bone.matrix_local)
                    for b in arm.pose.bones if 'Left' in b.name
                    and any(token in b.name for token in ('Shoulder','Arm','Hand'))]
        for bone_name, matrix in mirrored:
            arm.pose.bones[bone_name].matrix = matrix
            bpy.context.view_layer.update()
        key_all(frame)
    action.use_fake_user = True

idle = bpy.data.actions['待機動作']
for action in (idle, front, bpy.data.actions['手肘彎曲伸直'], bpy.data.actions['手掌張開與握拳']):
    track = arm.animation_data.nla_tracks.new()
    track.name = action.name
    track.strips.new(action.name, 1, action)
    track.mute = True
arm.animation_data.action = None
for bone in arm.pose.bones:
    bone.rotation_quaternion = (1,0,0,0)
    bone.location = (0,0,0)
    bone.scale = (1,1,1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(output), 'lessons-editable.blend'))
bpy.ops.export_scene.gltf(filepath=output, export_format='GLB', export_animation_mode='ACTIONS', export_force_sampling=True)
print('EXPORTED', output)
