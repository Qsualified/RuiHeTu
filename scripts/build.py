"""Build the animated master from local assets. Run with Blender 5.3 --background."""
from pathlib import Path
import os
import sys
import time

import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import architecture
import cinema
import city
import cranes
import district
import festival
import flight
import masonry
import sky


def assemble():
    t0=time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='瑞鹤图 ｜ 政和壬辰'
    s.unit_settings.system='METRIC'
    sky.settings(s)
    sky.atmosphere(s)
    arc=architecture.build()
    masonry.build(s)
    print('Main hall',time.perf_counter()-t0,flush=True)
    district.build(s,arc)
    festival.stagger(s)
    city.build(s,arc)
    print('Palace',time.perf_counter()-t0,flush=True)
    birds=cranes.build(arc['perches'],1440,24)
    flight.animate(birds)
    flight.falling_feathers(s)
    cinema.create(s)
    cinema.optics(s)
    sound=s.sequence_editor_create().strips.new_sound('清晓 · 立体声',str(ROOT/'assets'/'Qingxiao.wav'),1,1)
    sound.sound.name='清晓 · 风过端门'
    s.render.use_sequencer=False
    s.sync_mode='AUDIO_SYNC'
    # Open on the completed composition. Rendering still starts at frame one.
    s.frame_set(1440)
    s.world.color=(.056,.154,.254)
    print('Animation',time.perf_counter()-t0,'Objects',len(bpy.data.objects),flush=True)
    return s


if __name__=='__main__':
    scene=assemble()
    outfile=ROOT/os.environ.get('MASTER','RuiHeTu.blend')
    bpy.context.preferences.filepaths.save_version=0
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.clip_end=1900
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO'
            space.shading.background_type='WORLD'
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_distance=88.
    guide=bpy.data.texts.new('开卷 ｜ 场景与录音署名')
    guide.write((ROOT/'notes'/'开卷.txt').read_text(encoding='utf-8-sig'))
    bpy.ops.file.pack_all()
    for file in list(bpy.data.images)+list(bpy.data.volumes)+list(bpy.data.sounds):
        if file.filepath and not file.filepath.startswith('//'):
            file.filepath='//'+os.path.relpath(file.filepath,outfile.parent).replace('\\','/')
    for image in bpy.data.images:
        for packed in image.packed_files:
            packed.filepath=image.filepath
    bpy.ops.wm.save_as_mainfile(filepath=str(outfile),relative_remap=False,compress=True)
    print('MASTER',outfile,outfile.stat().st_size)

