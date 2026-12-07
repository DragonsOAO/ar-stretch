import bpy
import os
import sys

source, output=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3]
bpy.ops.wm.open_mainfile(filepath=source)
for image in bpy.data.images:
    if image.size[0] > 1024 or image.size[1] > 1024:
        scale=1024/max(image.size)
        image.scale(round(image.size[0]*scale),round(image.size[1]*scale))
        print('RESIZED',image.name,tuple(image.size))
bpy.ops.export_scene.gltf(filepath=output,export_format='GLB',export_animation_mode='ACTIONS',
    export_force_sampling=True,export_image_format='JPEG',export_jpeg_quality=85)
print('OPTIMIZED',os.path.getsize(output))
