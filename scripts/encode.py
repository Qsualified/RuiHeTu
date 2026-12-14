"""Encode 1440 native 1280 × 720 frames and the 60-second stereo master."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'/'packages'))
from imageio_ffmpeg import get_ffmpeg_exe

parser=argparse.ArgumentParser()
parser.add_argument('--main10',action='store_true',help='Write the 10-bit HEVC master')
args=parser.parse_args()

# The image2 reader treats a gap as end of stream. Reject incomplete inputs.
for i in range(1,1441):
    path=ROOT/'frames'/f'{i:04d}.png'
    with path.open('rb') as image:
        image.seek(16)
        width,height=struct.unpack('>II',image.read(8))
    if (width,height)!=(1280,720):
        raise ValueError(f'{path} is {width}x{height}, expected 1280x720')

credits=(
    'Crane calls adapted from recordings of Grus japonensis by '
    'Jono (https://www.inaturalist.org/observations/307816776) and '
    'Jennifer Rycenga (https://www.inaturalist.org/observations/197351938). '
    'Both CC BY https://creativecommons.org/licenses/by/4.0/. '
    'Trimmed, retimed, filtered and mixed in stereo.'
)
color='colorprim=bt709:transfer=bt709:colormatrix=bt709'
if args.main10:
    output=ROOT/'RuiHeTu_1K_10bit.mp4'
    pixel='yuv420p10le'
    codec=['-c:v','libx265','-profile:v','main10','-tag:v','hvc1',
           '-preset','slow','-crf','14','-x265-params',color+':aq-mode=3']
else:
    output=ROOT/'RuiHeTu_1K.mp4'
    pixel='yuv420p'
    codec=['-c:v','libx264','-profile:v','high','-level:v','3.1',
           '-preset','slow','-crf','14','-x264-params',color+':aq-mode=3']

# Preserve the AgX display rendering. Convert full-range RGB to studio-range BT.709.
filters=(
    'scale=in_range=full:out_color_matrix=bt709:out_range=tv:'
    'flags=lanczos+accurate_rnd+full_chroma_int:sws_dither=ed,'
    f'format={pixel},'
    'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
)
if output.exists():
    raise FileExistsError(output)
partial = output.with_suffix('.partial.mp4')
subprocess.run([
    get_ffmpeg_exe(),'-hide_banner','-nostdin','-y','-xerror',
    '-framerate','24','-start_number','1','-i',str(ROOT/'frames'/'%04d.png'),
    '-i',str(ROOT/'assets'/'Qingxiao.wav'),
    '-map','0:v:0','-map','1:a:0','-t','60',
    '-vf',filters,'-pix_fmt',pixel,*codec,
    '-g','72','-force_key_frames','0,5,9.25,12.5,16.5,22.5,28,34,40,48,53',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
    '-c:a','aac','-b:a','320k','-ar','48000',
    '-movflags','+faststart+write_colr','-video_track_timescale','24000',
    '-metadata','title=瑞鹤图 · 清晓 ｜ 1280×720 · 24 fps','-metadata','comment='+credits,str(partial)
],check=True)
partial.rename(output)
print(output,output.stat().st_size)
