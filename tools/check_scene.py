"""Check a paused English test, then advance only at completed pages."""
import argparse
from io import BytesIO
import json
import time
import numpy as np
from pages import masks
from test_english import Vita3K, TITLE, WORK, require
from scene import ids, build

ap=argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('pid',type=int)
ap.add_argument('--start',type=int,default=1)
ap.add_argument('--end',type=int,default=102)
ap.add_argument('--run',action='store_true')
args=ap.parse_args()
dest=WORK/'ui'/('PCSG00829-EN-'+args.name)
require(args.name.isalnum() and dest.is_dir(),'Missing test folder')
v=Vita3K(18767,20)
state=v.status()
require(state['title_id']==TITLE and state['pid']==args.pid and state['paused'],'Wrong session')
table=build()
extra=json.loads((WORK/'translation/en/apr04_end.en.json').read_text())['rows']
order=ids+[r['slot'] for r in extra]
print('First page expected',args.start,table[order[args.start-1]])
last=None
for index in range(args.start,args.end+1):
    path=dest/f'page-{index:03}.png'
    require(not path.exists(),f'Already captured {path}')
    start=time.monotonic()
    while True:
        raw=v.screenshot()
        glyph,mask=masks(BytesIO(raw))
        if glyph>=190 and mask.sum()>=8 and (last is None or np.count_nonzero(last ^ mask)>12):
            break
        if time.monotonic()-start>7 or not args.run or v.status()['paused']:
            if args.run:
                v.pause()
                (dest/'inspect.png').write_bytes(raw)
            raise RuntimeError(f'Check page {index}, glyph pixels {glyph}, mask {mask.sum()}')
        time.sleep(.08)
    if not args.run:
        print('Would capture',path,glyph,mask.sum())
        break
    path.write_bytes(raw)
    last=mask
    print(index,int(mask.sum()),int(np.where(mask)[1].max())+188,flush=True)
    if index==args.end:
        if not v.status()['paused']: v.pause()
        break
    if v.status()['paused']: v.resume()
    v.press('CIRCLE',ms=90)
    v.wait_frames(14)
