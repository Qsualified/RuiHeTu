"""Resume 1K rendering in short Blender runs, then encode the full film."""
import argparse
from io import BytesIO
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import zlib

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.getenv('BLENDER', r'E:\Steam\steamapps\common\Blender\blender.exe')
TOTAL = 1440


def valid_frame(number):
    path = ROOT / 'frames' / f'{number:04d}.png'
    if not path.is_file():
        return False
    data = path.read_bytes()
    if not data.endswith(bytes.fromhex('0000000049454e44ae426082')):
        print(f'Incomplete PNG: {path.name}', flush=True)
        return False
    try:
        with Image.open(BytesIO(data), formats=['PNG']) as image:
            if image.size != (1280, 720):
                print(f'Wrong dimensions: {path.name} {image.size}', flush=True)
                return False
            image.verify()  # Check chunk CRCs, then decode the pixels separately.
        with Image.open(BytesIO(data), formats=['PNG']) as image:
            image.load()
    except (OSError, SyntaxError, ValueError, struct.error, zlib.error) as error:
        print(f'Invalid PNG: {path.name} ({error})', flush=True)
        return False
    return True


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--first', type=int, default=os.getenv('FIRST', '1'))
parser.add_argument('--last', type=int, default=os.getenv('LAST', str(TOTAL)))
parser.add_argument('--batch-size', type=int, default=os.getenv('BATCH_SIZE', '5'))
parser.add_argument('--cooldown', type=int, default=os.getenv('COOLDOWN', '20'),
                    help='Seconds between Blender runs (default 20)')
parser.add_argument('--dry-run', action='store_true', help='Check PNGs and display the plan only')
args = parser.parse_args()
if not 1 <= args.first <= args.last <= TOTAL:
    parser.error('Expected 1 <= first <= last <= 1440')
if args.batch_size < 1 or args.cooldown < 0:
    parser.error('Batch size must be positive and cooldown must be nonnegative')

missing = [n for n in range(1, TOTAL + 1) if not valid_frame(n)]
pending = [n for n in missing if args.first <= n <= args.last]
outside = len(missing) - len(pending)
print(f'1280x720 | valid {TOTAL - len(missing)}/{TOTAL} | range {args.first}..{args.last} '
      f'| to render {len(pending)} | missing outside range {outside}', flush=True)
size = args.batch_size
if pending:
    print(f'First batch: {pending[:size]} | {size} frames per batch | '
          f'cooldown {args.cooldown}s between batches', flush=True)
output = ROOT / 'RuiHeTu_1K.mp4'
if args.dry_run:
    print('Dry run: no rendering, waiting or encoding.')
    if not outside and not output.exists():
        print('Would run scripts/encode.py once all 1440 frames are valid.')
    sys.exit(0)

for index in range(0, len(pending), size):
    batch = pending[index:index + size]
    print(f'Rendering {batch}', flush=True)
    subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
                    '--python', str(ROOT / 'scripts' / 'render.py'), '--', *map(str, batch)],
                   cwd=ROOT, check=True)
    for n in batch:
        if not valid_frame(n):
            raise RuntimeError(f'Blender did not produce a valid frame {n:04d}.png')
    if index + size < len(pending) and args.cooldown:
        print(f'Blender closed. Cooling for {args.cooldown}s.', flush=True)
        time.sleep(args.cooldown)

if outside:
    print(f'Range complete. {outside} frames remain outside this range. Encoding deferred.')
elif output.exists():
    print(f'All frames complete. Keeping existing {output.name}.')
else:
    subprocess.run([sys.executable, str(ROOT / 'scripts' / 'encode.py')], cwd=ROOT, check=True)
