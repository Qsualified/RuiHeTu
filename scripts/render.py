"""Blender worker. render_cool.py supplies only the missing frames of one batch."""
from itertools import groupby
from pathlib import Path
import os
import sys

import bpy

if '--' not in sys.argv or sys.argv[-1] == '--':
    raise SystemExit('Start with python scripts/render_cool.py or the project .bat file.')

frames = [int(n) for n in sys.argv[sys.argv.index('--') + 1:]]
root = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root / 'RuiHeTu.blend'))
scene = bpy.context.scene
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.filepath = str(root / 'frames') + os.sep
scene.render.use_overwrite = True  # The controller also sends damaged frames for repair.
scene.render.use_placeholder = False

# Keep consecutive frames together without crossing gaps occupied by valid PNGs.
for _, group in groupby(enumerate(frames), key=lambda pair: pair[1] - pair[0]):
    run = [number for _, number in group]
    scene.frame_end = run[-1]
    scene.frame_start = run[0]
    if 'FINISHED' not in bpy.ops.render.render(animation=True):
        raise RuntimeError(f'Render cancelled at frames {run[0]}..{run[-1]}')

