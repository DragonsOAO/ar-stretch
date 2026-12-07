import bpy
import os
import sys
import math
from mathutils import Matrix, Vector

source, idle_source, output = sys.argv[sys.argv.index('--') + 1:sys.argv.index('--') + 4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=source)
arm = next(obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE')
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
if arm.animation_data:
    arm.animation_data_clear()
for action in list(bpy.data.actions):
    bpy.data.actions.remove(action)

bpy.ops.import_scene.fbx(filepath=idle_source)
idle_arm = next(obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE' and obj != arm)
idle_action = idle_arm.animation_data.action
idle_action.name = '待機動作'
bpy.data.objects.remove(idle_arm, do_unlink=True)

scene = bpy.context.scene
scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 180
arm.animation_data_create()

def reset_pose():
    for bone in arm.pose.bones:
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)

def empty(name, location):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = 'SPHERE'
    obj.location = location
    return obj

def world(local_location):
    return arm.matrix_world @ Vector(local_location)

def arm_length(side):
    upper = arm.data.bones[f'mixamorig:{side}Arm'].length
    fore = arm.data.bones[f'mixamorig:{side}ForeArm'].length
    return upper + fore

def make_action(name, lift_left, lift_right):
    arm.animation_data.action = None
    reset_pose()
    bpy.context.view_layer.update()
    action = bpy.data.actions.new(name=name)
    arm.animation_data.action = action
    left_arm = arm.pose.bones['mixamorig:LeftArm']
    right_arm = arm.pose.bones['mixamorig:RightArm']
    left_fore = arm.pose.bones['mixamorig:LeftForeArm']
    right_fore = arm.pose.bones['mixamorig:RightForeArm']
    left_shoulder = world(left_arm.head)
    right_shoulder = world(right_arm.head)
    left_len = arm_length('Left') * .0097
    right_len = arm_length('Right') * .0097

    left_target = empty(f'{name}-L-target', left_shoulder)
    right_target = empty(f'{name}-R-target', right_shoulder)
    left_pole = empty(f'{name}-L-pole', left_shoulder + Vector((.45, .2, -.1)))
    right_pole = empty(f'{name}-R-pole', right_shoulder + Vector((-.45, .2, -.1)))

    for bone, target, pole in ((left_fore, left_target, left_pole), (right_fore, right_target, right_pole)):
        constraint = bone.constraints.new('IK')
        constraint.target = target
        constraint.pole_target = pole
        constraint.chain_count = 2
        constraint.use_tail = True

    down_left = left_shoulder + Vector((.10, -.025, -left_len))
    down_right = right_shoulder + Vector((-.10, -.025, -right_len))
    high_left = left_shoulder + Vector(lift_left).normalized() * left_len
    high_right = right_shoulder + Vector(lift_right).normalized() * right_len
    for frame in range(1, 181):
        if frame <= 18:
            t = 0.0
        elif frame <= 92:
            t = (frame - 18) / 74
        elif frame <= 108:
            t = 1.0
        else:
            t = (180 - frame) / 72
        t = t * t * (3 - 2 * t)
        left_dir = (down_left-left_shoulder).normalized().slerp((high_left-left_shoulder).normalized(), t)
        right_dir = (down_right-right_shoulder).normalized().slerp((high_right-right_shoulder).normalized(), t)
        if name == '雙手向上延伸':
            # Shoulder flexion: trace the sagittal arc in front of the body.
            # Keep lateral separation nearly fixed instead of abducting sideways.
            angle = math.radians(160) * t
            left_dir = Vector((.14, -math.sin(angle), -math.cos(angle))).normalized()
            right_dir = Vector((-.14, -math.sin(angle), -math.cos(angle))).normalized()
        left_pos = left_shoulder + left_dir * left_len
        right_pos = right_shoulder + right_dir * right_len
        left_target.location = left_pos
        right_target.location = right_pos
        left_target.keyframe_insert('location', frame=frame)
        right_target.keyframe_insert('location', frame=frame)

    for obj in (left_target, right_target):
        if obj.animation_data and obj.animation_data.action:
            for slot in obj.animation_data.action.slots:
                for layer in obj.animation_data.action.layers:
                    for strip in layer.strips:
                        if hasattr(strip, 'channelbags'):
                            for bag in strip.channelbags:
                                for curve in bag.fcurves:
                                    for key in curve.keyframe_points:
                                        key.interpolation = 'BEZIER'

    scene.frame_set(1)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.nla.bake(frame_start=1, frame_end=180, step=1, only_selected=False,
                     visual_keying=True, clear_constraints=True,
                     clear_parents=False, use_current_action=True,
                     bake_types={'POSE'})
    baked = arm.animation_data.action
    baked.name = name
    # IK pole roll can rotate the humerus around its length by almost 180 degrees,
    # collapsing the shoulder under linear skinning. Keep the solved elbow position
    # but use the shortest swing from the bind pose for the upper arm.
    right_chain = [bone for bone in arm.pose.bones if 'Right' in bone.name
                   and any(token in bone.name for token in ('Arm', 'Hand'))]
    corrected = []
    for frame in range(1, 181):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        matrices = [(bone.name, bone.matrix.copy()) for bone in right_chain]
        upper = arm.pose.bones['mixamorig:RightArm']
        rest_dir = (upper.bone.tail_local - upper.bone.head_local).normalized()
        posed_dir = (upper.tail - upper.head).normalized()
        swing = rest_dir.rotation_difference(posed_dir)
        rotation = swing @ upper.bone.matrix_local.to_quaternion()
        safe_matrix = rotation.to_matrix().to_4x4()
        safe_matrix.translation = upper.head
        fore = arm.pose.bones['mixamorig:RightForeArm']
        fore_rest_dir = (fore.bone.tail_local - fore.bone.head_local).normalized()
        fore_posed_dir = (fore.tail - fore.head).normalized()
        fore_rotation = fore_rest_dir.rotation_difference(fore_posed_dir) @ fore.bone.matrix_local.to_quaternion()
        fore_matrix = fore_rotation.to_matrix().to_4x4()
        fore_matrix.translation = fore.head
        hand = arm.pose.bones['mixamorig:RightHand']
        hand_rest_dir = (hand.bone.tail_local - hand.bone.head_local).normalized()
        hand_posed_dir = (hand.tail - hand.head).normalized()
        hand_rotation = hand_rest_dir.rotation_difference(hand_posed_dir) @ hand.bone.matrix_local.to_quaternion()
        hand_matrix = hand_rotation.to_matrix().to_4x4()
        hand_matrix.translation = hand.head
        hand_delta = hand_matrix @ hand.matrix.inverted()
        matrices = [(n, safe_matrix if n == upper.name else fore_matrix if n == fore.name
                     else hand_delta @ m if 'Hand' in n else m) for n, m in matrices]
        corrected.append((frame, matrices))
    for frame, matrices in corrected:
        scene.frame_set(frame)
        for bone_name, matrix in matrices:
            bone = arm.pose.bones[bone_name]
            bone.matrix = matrix
            bpy.context.view_layer.update()
            bone.keyframe_insert('rotation_quaternion', frame=frame, group=bone_name)
            bone.keyframe_insert('location', frame=frame, group=bone_name)
            bone.keyframe_insert('scale', frame=frame, group=bone_name)
    # Reflect the accepted right-side deformation through the rig's symmetry plane.
    # Using rest matrices keeps the left joint axes and wrist roll consistent.
    reflection = Matrix.Diagonal((-1, 1, 1, 1))
    pairs = [(bone, arm.pose.bones[bone.name.replace('Left', 'Right')])
             for bone in arm.pose.bones if 'Left' in bone.name
             and any(token in bone.name for token in ('Shoulder', 'Arm', 'Hand'))
             and bone.name.replace('Left', 'Right') in arm.pose.bones]
    samples = []
    for frame in range(1, 181):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        samples.append((frame, [(left.name, reflection @ right.matrix @ right.bone.matrix_local.inverted()
                                @ reflection @ left.bone.matrix_local) for left, right in pairs]))
    for frame, matrices in samples:
        scene.frame_set(frame)
        for bone_name, matrix in matrices:
            bone = arm.pose.bones[bone_name]
            bone.matrix = matrix
            bpy.context.view_layer.update()
            bone.keyframe_insert('rotation_quaternion', frame=frame, group=bone_name)
            bone.keyframe_insert('location', frame=frame, group=bone_name)
            bone.keyframe_insert('scale', frame=frame, group=bone_name)
    for obj in (left_target, right_target, left_pole, right_pole):
        bpy.data.objects.remove(obj, do_unlink=True)
    return baked

actions = [
    make_action('雙手向前抬舉', (.12, -1, -.12), (-.12, -1, -.12)),
    make_action('雙手側向伸展', (1, 0, -.12), (-1, 0, -.12)),
    make_action('雙手向上延伸', (.28, -.12, 1), (-.28, -.12, 1)),
]

arm.animation_data.action = idle_action
all_actions = [idle_action] + actions
for action in all_actions:
    track = arm.animation_data.nla_tracks.new()
    track.name = action.name
    strip = track.strips.new(action.name, 1, action)
    track.mute = True
arm.animation_data.action = None
reset_pose()
bpy.context.view_layer.update()
arm.data.pose_position = 'POSE'
bpy.context.view_layer.update()

os.makedirs(os.path.dirname(output), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(output), 'coach-editable.blend'))
bpy.ops.export_scene.gltf(filepath=output, export_format='GLB', export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True,
                          export_skins=True, export_morph=True, export_apply=False)
print('EXPORTED', output, os.path.getsize(output))
