"""Index complete dialogue frames by the advance glyph and the black text mask."""
from pathlib import Path
from argparse import ArgumentParser
import hashlib
import json
import numpy as np
from PIL import Image
from kbo import require

def masks(p):
    with Image.open(p) as img:
        require(img.size == (960,544), "Unsupported capture dimensions")
        a = np.asarray(img)
    glyph = (a[495:518,884:913,:3].min(2) > 242).sum()
    mask = a[436:539,188:875,:3].max(2) < 37
    return glyph, mask

def index(run):
    last = None
    rows = []
    for p in [run/'0020.png', *sorted(run.glob('auto-*/*.png'))]:
        glyph, mask = masks(p)
        if glyph < 190 or mask.sum() < 35:
            continue
        if last is not None and np.count_nonzero(mask ^ last) <= 12:
            continue
        last = mask
        rows.append(dict(frame=p.relative_to(run).as_posix(), fingerprint=hashlib.sha256(
            np.packbits(mask).tobytes()).hexdigest()))
    return rows

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    rows=index(args.run)
    print(len(rows), rows[:2], rows[-1:])
    if args.write:
        (args.run/'pages.json').write_text(json.dumps(rows,indent=2),encoding="utf-8")
    else:
        print('Dry run. Inspect the candidate pages for skips and transitions.')
