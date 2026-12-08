import bpy
import sys
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
arm = next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for track in arm.animation_data.nla_tracks:
    track.mute=True
def select(name,frame):
    action=bpy.data.actions[name]
    arm.animation_data.action=action
    arm.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
def point(name):
    return arm.matrix_world @ arm.pose.bones['mixamorig:'+name].head
def snapshot():
    return {b.name:arm.matrix_world @ b.head for b in arm.pose.bones}
assert set(a.name for a in bpy.data.actions)=={'待機動作','雙手向前抬舉','手肘彎曲伸直','手掌張開與握拳','伏地挺身','完成慶祝'}
for name in ('雙手向前抬舉','手肘彎曲伸直','手掌張開與握拳'):
    select(name,1); start=snapshot()
    if name=='雙手向前抬舉':
        max_bend=0
        for frame in range(1,145):
            select(name,frame)
            for side in ('Left','Right'):
                upper=(point(side+'ForeArm')-point(side+'Arm')).normalized()
                lower=(point(side+'Hand')-point(side+'ForeArm')).normalized()
                max_bend=max(max_bend,upper.angle(lower))
        print('MAX ELBOW BEND DEGREES',round(max_bend*180/3.14159265,2))
        assert max_bend<8*3.14159265/180,'front raise bends elbows too far'
    select(name,74); peak=snapshot()
    select(name,144); end=snapshot()
    for side in ('Left','Right'):
        hand='mixamorig:'+side+'Hand'
        shoulder='mixamorig:'+side+'Arm'
        assert (start[hand]-end[hand]).length<.005, (name,'loop hand position')
        if name=='雙手向前抬舉':
            assert peak[hand].y < peak[shoulder].y-.25
        elif name=='手肘彎曲伸直':
            assert (peak[hand]-peak[shoulder]).length < (start[hand]-start[shoulder]).length*.65
        else:
            for finger in ('Index','Middle','Ring','Pinky'):
                tip='mixamorig:'+side+'Hand'+finger+'4'
                opened=(start[tip]-start[hand]).length
                closed=(peak[tip]-peak[hand]).length
                print('CURL',side,finger,round(opened,3),round(closed,3))
                assert closed < opened*.8,(side,finger,'did not close toward palm')
    print('PASS',name)
print('PASS all lessons')
