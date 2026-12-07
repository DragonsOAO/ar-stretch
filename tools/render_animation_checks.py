import bpy
import math
import os
import sys
from mathutils import Vector

source, out_dir = sys.argv[sys.argv.index('--') + 1:sys.argv.index('--') + 3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
scene = bpy.context.scene
arm = next(obj for obj in scene.objects if obj.type == 'ARMATURE')
arm.animation_data_create()
for track in arm.animation_data.nla_tracks:
    track.mute = True

bpy.ops.object.camera_add(location=(4.6,0,1.25) if '--side' in sys.argv else (3, -4.6, 1.25) if '--angled' in sys.argv else (0, -4.6, 1.25))
camera = bpy.context.object
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 2.6
if '--close' in sys.argv:
    camera.data.ortho_scale = 1.05
direction = Vector((0, 0, 1.35 if '--close' in sys.argv else 1.05)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
scene.camera = camera

bpy.ops.object.light_add(type='AREA', location=(-2.5, -3, 4))
bpy.context.object.data.energy = 900
bpy.context.object.data.shape = 'DISK'
bpy.context.object.data.size = 4
bpy.ops.object.light_add(type='AREA', location=(2.5, -1, 2))
bpy.context.object.data.energy = 450
bpy.context.object.data.size = 3

scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 480
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new('Check World')
scene.world.color = (0.025, 0.08, 0.09)
os.makedirs(out_dir, exist_ok=True)

for name in ('雙手向前抬舉', '手肘彎曲伸直', '手掌張開與握拳'):
    arm.animation_data.action = bpy.data.actions[name]
    arm.animation_data.action_slot = bpy.data.actions[name].slots[0]
    for frame in ((74,) if '--quick' in sys.argv else (1, 40, 74, 120, 144)):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(out_dir, name + '-' + str(frame) + '.png')
        bpy.ops.render.render(write_still=True)
        print('RENDERED', scene.render.filepath)
